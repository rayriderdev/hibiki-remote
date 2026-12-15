"""PySide6-Essentials + Qt Quick/QML settings window (XRBM-030/XRBM-031),
replacing the previous Tk view. Every validation/save/launch/log-status
decision still goes straight through the same pure functions in
``settings_ui.py`` - the QML bridge classes (``ButtonMappingModel`` and the
two ``QObject`` controllers, plus the shared PySide6 imports and key/token
tables) now live at module level in qt_settings_qml_tokens /
qt_settings_mapping_model / qt_settings_controller /
qt_settings_diagnostics_panel, imported only inside ``_load_qt_classes()``
below; nothing here duplicates that logic.

This module deliberately does NOT import PySide6 at module import time.
``_load_qt_classes()`` performs that import lazily (and caches the result),
so merely importing ``hibiki.qt_settings_app`` - e.g. transitively via
``settings_ui`` in a ``--dry-run`` smoke check, or from a pure test that
only needs ``remote_layout``/``shell_targets`` - never requires PySide6 to
be installed. ``run_settings_window()`` is the only real entry point, and
raises ``QtUnavailableError`` with an actionable message if PySide6-
Essentials is missing (source/dev runs only: the frozen build always bundles
the Qt runtime itself - see build/Hibiki.spec - so end users
never need to separately install Python or Qt).

``DiagnosticsController`` (XRBM-031's "检查与修复" fourth page) runs every
``windows_diagnostics.run_diagnostics()`` check on a plain background
``threading.Thread`` - never on the Qt GUI thread, so a slow WinRT/PortAudio
call can never freeze the window - and delivers the result back via a
cross-thread Qt signal (``Signal(object)``), which Qt automatically queues
onto the GUI thread because the receiving ``QObject`` was constructed there;
this is the standard, documented way to marshal a background-thread result
back to a Qt object living on a different thread, and needs no ``QThread``
subclass or extra locking. An ``_is_refreshing`` guard refuses to start a
second worker while one is already running (repeated "重新检测" clicks never
overlap).

Thread lifecycle at window close / process exit (XRBM-035, hardened again in
RETRY 1 - a real Windows CI crash, not merely a theoretical race,
superseded the previous "best-effort atexit join + daemon=True is good
enough" contract described here before): every background thread this
controller starts is tracked in ``_diagnostics_threads``, and
``_shutdown_diagnostics_workers()`` signals shutdown and makes a BOUNDED
join attempt on each (``_DIAGNOSTICS_THREAD_JOIN_TIMEOUT_SECONDS`` per
thread - DERIVED from ``windows_diagnostics.BLE_DISCOVERY_MAX_CANCELLATION_
SECONDS`` plus a safety margin, not an independently-guessed value - see
that constant's own definition below). The critical fix is WHEN this runs:
``run_settings_window()`` now calls it EXPLICITLY, synchronously, from a
``try/finally`` that starts right after ``DiagnosticsController`` is
constructed (i.e. right after its background worker could first exist) and
covers every exit path through ``app.exec()`` returning, ``engine.load()``
raising, or ``rootObjects()`` coming back empty - while every Qt/Python
object it built is still fully alive - not only via this module's
``atexit`` hook (``_shutdown_qt_settings_app_at_exit()``, still registered
as a defense-in-depth safety net for callers that bypass
``run_settings_window()``). A real Windows CI faulthandler dump proved the
old atexit-only timing insufficient: a background BLE-discovery worker was
still deep inside a native WinRT await when the interpreter itself began
finalizing, producing an ``0xC0000005`` access violation - daemon=True only
guarantees CPython does not block exit on a surviving thread, it says
nothing about whether that thread's native call can safely keep running
concurrently with interpreter teardown.

RETRY 1's independent review found the round-1 fix for the discovery side
itself - cancelling the asyncio Task awaiting ``discover_candidates()`` -
was ALSO insufficient: the locked pywinrt wrapper's own post-cancel wait is
itself unbounded (see ``windows_diagnostics.py``'s "-- BLE candidate --"
section for the exact source citation), so an in-process asyncio
cancellation request could never give a real hard bound either. BLE
candidate discovery therefore now runs in a genuinely separate, disposable
OS PROCESS (``windows_diagnostics._run_ble_diagnostics_subprocess()``) that
the parent can forcibly terminate/kill and CONFIRM dead within a real,
OS-enforced bound - the shutdown event doubles as that cancellation signal
(not just an emit-skip flag - see below), so a discovery attempt in flight
when shutdown begins is actually asked to stop and confirmed to have
stopped, giving the bounded join here a realistic chance to succeed instead
of only ever timing out. Every one of these threads is still created with
``daemon=True`` too, as a last-resort backstop if a future failure mode
ever defeats the process-level isolation above.

Shutdown-vs-teardown ordering (XRBM-031 RETRY 2, still true under XRBM-035):
a diagnostics worker still finishing around shutdown time must never emit
its result INTO a ``DiagnosticsController``/Qt runtime that
``_release_qt_classes_cache()`` may already have started tearing down. Two
things make this safe: ``_diagnostics_shutdown_event`` (a module-level
``threading.Event``) is set FIRST, before anything else, by
``_shutdown_diagnostics_workers()`` - ``refreshDiagnostics()`` refuses to
start a new worker once it is set, and a worker already running checks it
immediately before emitting and skips the emit entirely if it is set (any
exception the emit call raises anyway - the receiver could still be
mid-teardown despite the check - is caught and discarded, never crashing
the worker thread); and every worker's ``finally`` block unconditionally
calls ``_forget_diagnostics_thread()``, so the registry is cleaned up even
on that path. ``_shutdown_qt_settings_app_at_exit()`` still runs all three
shutdown steps (flag the shutdown, join outstanding workers, release the Qt
classes cache) in that explicit order, in one function - never relying on
Python's ``atexit`` LIFO-ordered execution of separately registered
functions (see that function's docstring for the full story).
"""

from __future__ import annotations

import atexit
from dataclasses import dataclass
import gc
import json
import os
import sys
import threading
import time
from pathlib import Path
from typing import Callable, Dict, List, Optional

from . import (
    __version__,
    remote_selection,
    app_icons,
    application_update,
    audio_playback,
    audio_output,
    bridge_control_windows,
    bridge_launcher,
    bridge_runtime_status,
    config,
    device_catalog,
    element_navigation_control_windows,
    element_navigation_runtime,
    frida_compat,
    hid_elevation_windows,
    hotkey,
    hotkey_capture_windows,
    i18n,
    key_detection_bridge,
    key_mapping,
    local_asr,
    local_microphone_windows,
    app_profiles,
    openmexia_client,
    log_export,
    logging_setup,
    product_identity,
    dev_session,
    remote_layout,
    raw_input_windows,
    resources,
    running_apps_windows,
    settings_ui,
    quick_setup_windows,
    shell_targets,
    single_instance,
    startup_windows,
    tsf_input_windows,
    vb_cable_bundle,
    vokie_bridge,
    win32_keys,
    window_chrome_windows,
    windows_diagnostics,
)

# 連網更新檢查已開啟：應用程式會按需存取 GitHub 查詢新版本，啟動後每天最多
# 靜默檢查一次；下載仍需用戶手動觸發，不會自動執行或覆蓋目前安裝。
APPLICATION_UPDATE_CHECK_ENABLED = True

# Vokie 外掛程式使用最新正式發布的固定資產入口；每個 Latest 發布都需上傳
# 名為 MoteDeck2Vokie.zip 的外掛程式包，實際版本號碼保留在包內。
VOKIE_WEBSITE_URL = "https://www.vokie.com"
VOKIE_PLUGIN_URL = (
    f"https://github.com/{application_update.REPOSITORY_SLUG}"
    "/releases/latest/download/MoteDeck2Vokie.zip"
)
OPENMEXIA_WEBSITE_URL = "https://hzdavy.github.io/OpenMexia/"
OPENMEXIA_DOWNLOAD_URL = "https://github.com/HZDavy/OpenMexia/releases"
# 快速設定裡「沒安裝時點擊造訪官網下載安裝軟體」的三個輸入法官網。
WETYPE_WEBSITE_URL = "https://z.weixin.qq.com/"
DOUBAO_WEBSITE_URL = "https://shurufa.doubao.com/pc"
CHATTERFLY_WEBSITE_URL = "https://chatterfly.tencent.com/"
WISPR_FLOW_WEBSITE_URL = "https://wisprflow.ai/"
# 語音頁「語音鍵設定教學」入口，指向說明站點的語音輸入頁。
VOICE_KEY_TUTORIAL_URL = f"{application_update.WEBSITE_URL}help/voice/"
# 裝置頁「軟體協助」裡的說明入口，指向說明站點首頁。
HELP_CENTER_URL = f"{application_update.WEBSITE_URL}help/"


# Only the physical microphone button can own RC003 audio. Other buttons use
# ordinary actions; secondary gestures are ordinary actions for every button.
_ORDINARY_PRIMARY_ACTION_OPTIONS: List[str] = list(
    dict.fromkeys(
        settings_ui._PRESET_KEY_COMBOS
    )
)
_SECONDARY_ACTION_OPTIONS: List[str] = list(
    dict.fromkeys(
        (settings_ui.SECONDARY_UNCONFIGURED_DISPLAY,)
        + tuple(
            option
            for option in settings_ui._PRESET_KEY_COMBOS
            if option != "禁用"
        )
    )
)

# 只有「使用其他按鍵切換模式」開啟後，動作下拉選單選單裡才出現這一項。
_VOICE_MODE_CYCLE_LABEL = settings_ui._REFERENCE_ACTION_LABELS[
    key_mapping.ActionKind.VOICE_MODE_CYCLE
]
_VOICE_EDIT_LAST_LABEL = settings_ui._REFERENCE_ACTION_LABELS[
    key_mapping.ActionKind.VOICE_EDIT_LAST
]
_VOICE_OUTPUT_LANGUAGE_CYCLE_LABEL = settings_ui._REFERENCE_ACTION_LABELS[
    key_mapping.ActionKind.VOICE_OUTPUT_LANGUAGE_CYCLE
]
_VOICE_SUBTITLE_TOGGLE_LABEL = settings_ui._REFERENCE_ACTION_LABELS[
    key_mapping.ActionKind.VOICE_SUBTITLE_TOGGLE
]
_VOICE_LONG_SPEECH_TOGGLE_LABEL = settings_ui._REFERENCE_ACTION_LABELS[
    key_mapping.ActionKind.VOICE_LONG_SPEECH_TOGGLE
]


def _with_openmexia_options(options: List[str]) -> List[str]:
    """Append the connected OpenMexia actions to one dropdown's options."""

    labels = settings_ui.openmexia_action_labels()
    if not labels:
        return options
    return options + [label for label in labels if label not in options]

_COMBO_MODIFIER_LABELS = {
    "tv": "TV",
    "menu": "菜单",
    "home": "主页",
}

class QtUnavailableError(RuntimeError):
    """Raised by run_settings_window() when PySide6-Essentials is not
    importable. See module docstring.
    """


def _apply_application_icon(app, window, icon_type, icon_path: Path) -> None:
    """Applies one state icon to Qt's default and the loaded native window."""

    icon = icon_type(str(icon_path))
    set_application_icon = getattr(app, "setWindowIcon", None)
    if callable(set_application_icon):
        set_application_icon(icon)
    set_window_icon = getattr(window, "setIcon", None)
    if callable(set_window_icon):
        set_window_icon(icon)


def _apply_application_identity(app) -> None:
    """Applies the shared user-visible name to Qt's process identity."""

    set_application_name = getattr(app, "setApplicationName", None)
    if callable(set_application_name):
        set_application_name(product_identity.DISPLAY_NAME)
    set_org_name = getattr(app, "setOrganizationName", None)
    if callable(set_org_name):
        set_org_name(product_identity.WINDOWS_INTERNAL_NAME)
    set_org_domain = getattr(app, "setOrganizationDomain", None)
    if callable(set_org_domain):
        set_org_domain("hibiki.local")


_UI_PRIMARY_FONT_FAMILY = "WDXL Lubrifont TC"
_UI_FONT_LOADED = False
_UI_LATIN_FAMILIES = (
    "Segoe UI Variable Text",
    "Segoe UI Variable Display",
    "Segoe UI",
    "Cascadia Mono",
    "Consolas",
)
_UI_CJK_FALLBACKS = ["Microsoft JhengHei UI", "Microsoft JhengHei", "Microsoft YaHei UI", "Microsoft YaHei"]


def _ensure_bundled_ui_font_loaded() -> Optional[str]:
    """Load the bundled WD-XL Lubrifont TC font into Qt once per process."""

    global _UI_FONT_LOADED
    try:
        from PySide6.QtGui import QFontDatabase
    except ImportError:
        return None
    if not _UI_FONT_LOADED:
        font_path = resources.find_ui_font()
        if font_path is not None:
            font_id = QFontDatabase.addApplicationFont(str(font_path))
            if font_id >= 0:
                _UI_FONT_LOADED = True
                families = QFontDatabase.applicationFontFamilies(font_id)
                if families:
                    return str(families[0])
    if _UI_PRIMARY_FONT_FAMILY in QFontDatabase.families():
        return _UI_PRIMARY_FONT_FAMILY
    return None


def _apply_ui_font_fallbacks(app, locale: Optional[str] = None) -> None:
    """Register WD-XL Lubrifont TC as the primary UI font with locale fallbacks."""

    try:
        from PySide6.QtGui import QFont
    except ImportError:
        return
    primary_family = _ensure_bundled_ui_font_loaded()
    fallbacks = i18n.cjk_font_fallbacks(locale)
    effective_fallbacks = (
        [primary_family, *fallbacks] if primary_family else list(fallbacks)
    )
    for family in _UI_LATIN_FAMILIES:
        QFont.removeSubstitutions(family)
        QFont.insertSubstitutions(family, effective_fallbacks)
    if primary_family:
        QFont.removeSubstitutions(primary_family)
        QFont.insertSubstitutions(primary_family, fallbacks)
    get_font = getattr(app, "font", None)
    set_font = getattr(app, "setFont", None)
    if not (callable(get_font) and callable(set_font)):
        return
    font = QFont(get_font())
    if primary_family:
        font.setFamilies([primary_family, *fallbacks])
    else:
        font.setFamilies(["Segoe UI Variable Text", "Segoe UI", *fallbacks])
    set_font(font)


def _connect_application_exit(app, controller) -> None:
    """Make full exit a host responsibility instead of relying only on QML."""

    controller.applicationExitReady.connect(app.quit)


def _qml_directory() -> Path:
    """Locates the ``qml/`` directory this module's QML files live in,
    mirroring resources.py's frozen-vs-source-checkout lookup: in a frozen
    (PyInstaller) build, ``build/Hibiki.spec`` collects the
    qml sources under ``hibiki_qml`` inside the COLLECT output, which the
    bootloader exposes via ``sys._MEIPASS`` at runtime (see resources.py's
    module docstring for why ``sys._MEIPASS`` - not the exe's own directory
    - is the correct base path for bundled, non-Python data in a one-dir
    build). In an unfrozen (source checkout or ``pip install``) run, the
    qml/ directory is simply this module's own sibling directory.
    """

    frozen_root = getattr(sys, "_MEIPASS", None)
    if frozen_root:
        return Path(frozen_root) / "hibiki_qml"
    return Path(__file__).resolve().parent / "qml"


def _settings_window_handle(window: object) -> int:
    if sys.platform != "win32":
        return 0
    try:
        hwnd = int(window.winId())  # type: ignore[attr-defined]
    except (AttributeError, TypeError, ValueError):
        return 0
    return hwnd if hwnd > 0 else 0


def _mark_settings_window_for_activation(
    window: object,
    *,
    hwnd: Optional[int] = None,
) -> bool:
    """Mark the real native QML window for duplicate-launch reactivation."""

    resolved_hwnd = _settings_window_handle(window) if hwnd is None else int(hwnd)
    if not resolved_hwnd:
        return False
    return single_instance.mark_settings_window(resolved_hwnd)


_qt_classes_cache: Optional[dict] = None

# Every background diagnostics worker thread DiagnosticsController.
# refreshDiagnostics() starts is appended here (and discarded once it
# finishes - see _forget_diagnostics_thread()), purely so tests/diagnostics
# can observe how many are currently tracked. This is NOT what makes thread
# cleanup safe - see module docstring's "Thread lifecycle at process exit"
# section (XRBM-031 RETRY 1 item 6): _join_diagnostics_threads_at_exit()
# below only ever makes a bounded, best-effort join attempt; the actual
# safety property (process exit is never blocked indefinitely) comes from
# every one of these threads being created with daemon=True.
_diagnostics_threads: "list[threading.Thread]" = []
_diagnostics_threads_lock = threading.Lock()

# Set exactly once, by _begin_diagnostics_shutdown() (only ever called from
# _shutdown_qt_settings_app_at_exit() in production - see that function's
# docstring), BEFORE anything else happens at process exit (XRBM-031 RETRY
# 2). refreshDiagnostics() refuses to start a new worker once this is set;
# a worker already running checks it immediately before emitting its result
# and skips the emit entirely if it is set, so a diagnostics result can
# never be delivered into a DiagnosticsController/Qt runtime that may
# already be mid-teardown. Tests that set this directly (rather than via
# _shutdown_qt_settings_app_at_exit()) MUST .clear() it afterward - it is
# process-global, persistent state, not per-test.
_diagnostics_shutdown_event = threading.Event()

# Cross-controller gate for the explicit active audio test. It prevents the
# connection page from saving a different endpoint or launching the bridge
# while the synthetic signal is in flight.
_vb_cable_test_active_event = threading.Event()

# Tracks the multi-step "detect and save CABLE Input" workflow across the
# DiagnosticsController and SettingsController. Full application exit waits
# for this event to clear so a late enumeration/preflight result cannot race
# Qt teardown or persist settings after exit has begun.
_driver_action_active_event = threading.Event()

# Safety margin on top of the longest diagnostics-child cancellation bound
# below. It covers the worker thread's own small amount of Python cleanup
# after the BLE or active-audio subprocess has been confirmed stopped.
_DIAGNOSTICS_THREAD_JOIN_SAFETY_MARGIN_SECONDS = 2.0

# Per-thread bound for the best-effort atexit join below - a module-level
# constant (rather than a literal inline) specifically so a test can lower
# it and prove the join is genuinely bounded/non-hanging without waiting
# out the real default (see tests/test_qt_settings_app.py).
#
# XRBM-035 RETRY 1 P1 #2: derive this from the subprocess layer's own
# cancellation constants, rather than an independent flat guess. The max()
# keeps both BLE discovery and the explicit VB-CABLE child inside the same
# bounded shutdown contract if either implementation changes later.
_VB_CABLE_BRIDGE_RECOVERY_SECONDS = (
    bridge_control_windows.DEFAULT_EXIT_TIMEOUT_SECONDS
    + bridge_launcher.DEFAULT_GRACE_CHECKS
    * bridge_launcher.DEFAULT_POLL_INTERVAL_SECONDS
)
_DIAGNOSTICS_THREAD_JOIN_TIMEOUT_SECONDS = (
    max(
        windows_diagnostics.BLE_DISCOVERY_MAX_CANCELLATION_SECONDS,
        windows_diagnostics.VB_CABLE_LOOPBACK_MAX_CANCELLATION_SECONDS
        + _VB_CABLE_BRIDGE_RECOVERY_SECONDS,
        windows_diagnostics.OUTPUT_ENDPOINT_PREFLIGHT_MAX_CANCELLATION_SECONDS,
    )
    + _DIAGNOSTICS_THREAD_JOIN_SAFETY_MARGIN_SECONDS
)

# A cancelled input start can spend up to five seconds waiting for its native
# hook/window to become ready, then another five seconds stopping the Raw
# Input listener and HID tap. Endpoint preflight has its own process-level
# cancellation bound. Derive the shared join ceiling from the longer path and
# leave a small margin for Python cleanup before Qt objects are released.
_INPUT_WORKER_MAX_START_SECONDS = 5.0
_INPUT_WORKER_MAX_STOP_SECONDS = 5.0
_SETTINGS_BACKGROUND_JOIN_SAFETY_MARGIN_SECONDS = 2.0
_SETTINGS_BACKGROUND_JOIN_TIMEOUT_SECONDS = (
    max(
        _INPUT_WORKER_MAX_START_SECONDS + _INPUT_WORKER_MAX_STOP_SECONDS,
        windows_diagnostics.OUTPUT_ENDPOINT_PREFLIGHT_MAX_CANCELLATION_SECONDS,
    )
    + _SETTINGS_BACKGROUND_JOIN_SAFETY_MARGIN_SECONDS
)
_APPLICATION_EXIT_WAIT_SAFETY_MARGIN_SECONDS = 2.0
_APPLICATION_EXIT_WAIT_TIMEOUT_SECONDS = (
    _SETTINGS_BACKGROUND_JOIN_TIMEOUT_SECONDS
    + bridge_control_windows.DEFAULT_EXIT_TIMEOUT_SECONDS
    + _APPLICATION_EXIT_WAIT_SAFETY_MARGIN_SECONDS
)

_APPLICATION_EXIT_SAVE_WAIT_TIMEOUT_SECONDS = (
    windows_diagnostics.OUTPUT_ENDPOINT_PREFLIGHT_PROCESS_TIMEOUT_SECONDS
    + windows_diagnostics.OUTPUT_ENDPOINT_PREFLIGHT_MAX_CANCELLATION_SECONDS
    + _SETTINGS_BACKGROUND_JOIN_SAFETY_MARGIN_SECONDS
)
_APPLICATION_EXIT_POLL_INTERVAL_MS = 100
_BRIDGE_STATUS_STALE_AFTER_SECONDS = 20.0
_BRIDGE_STATUS_MISSING_AFTER_SECONDS = _BRIDGE_STATUS_STALE_AFTER_SECONDS
_BRIDGE_RECONNECT_BUSY_TIMEOUT_MS = 10_000

# 快速設定裡「創建微信輸入法語音鍵」用的語音鍵名字，也是幂等判斷的依據。
WETYPE_VOICE_KEY_NAME = "微信输入法语音"
# 豆包輸入法同理；它走驅動程式層級注入，建鍵時會一並把麥克風鍵切成已裝的驅動程式。
DOUBAO_VOICE_KEY_NAME = "豆包输入法语音"
# Chatterfly 的三個語音功能各建一個語音鍵，名字是應用程式名 + 介面上的功能名。
CHATTERFLY_VOICE_KEY_NAMES = (
    "Chatterfly语音输入",
    "Chatterfly指令模式",
    "Chatterfly翻译",
)
# 台灣快速設定預設語音鍵名稱。
WINDOWS_VOICE_TYPING_KEY_NAME = "Windows 語音輸入"
LOCAL_ASR_VOICE_KEY_NAME = "離線繁中語音"
CLOUD_ASR_VOICE_KEY_NAME = "雲端AI繁中語音"
WISPR_FLOW_VOICE_KEY_NAME = "Wispr Flow 語音"


@dataclass(frozen=True)
class _VbCableTestWorkflowResult:
    loopback_result: object = None
    bridge_was_running: bool = False
    stop_error: str = ""
    restart_result: object = None
    restart_skipped_for_exit: bool = False


@dataclass(frozen=True)
class _InputStartResult:
    kind: str
    ok: bool
    message: str = ""
    hotkey_capture: object = None
    bridge_request: object = None
    listener: object = None
    tap: object = None
    failures: tuple[str, ...] = ()


@dataclass(frozen=True)
class _InputStopResult:
    kind: str
    ok: bool
    message: str = ""
    hotkey_capture: object = None
    bridge_request: object = None
    listener: object = None
    tap: object = None


class _AnyEvent:
    """Read-only event view that is set when any source event is set."""

    def __init__(self, *events: threading.Event) -> None:
        self._events = events

    def is_set(self) -> bool:
        return any(event.is_set() for event in self._events)


def _remember_diagnostics_thread(thread: "threading.Thread") -> None:
    with _diagnostics_threads_lock:
        _diagnostics_threads.append(thread)


def _forget_diagnostics_thread(thread: "threading.Thread") -> None:
    with _diagnostics_threads_lock:
        if thread in _diagnostics_threads:
            _diagnostics_threads.remove(thread)


def _begin_diagnostics_shutdown() -> None:
    """Flags that process shutdown has begun - see
    ``_diagnostics_shutdown_event``'s own comment above and
    ``_shutdown_qt_settings_app_at_exit()``'s docstring below for the full
    ordering contract this is one step of. Idempotent (``Event.set()`` is
    always safe to call more than once); kept as its own tiny function
    purely so a test can call/assert on this ONE step in isolation from the
    join/cache-release steps that follow it.
    """

    _diagnostics_shutdown_event.set()


def _join_diagnostics_threads_at_exit() -> None:
    """Best-effort courtesy only - see module docstring's "Thread lifecycle
    at process exit" section. Never treat this function returning as proof
    every thread it attempted to join has actually stopped. Deliberately
    does NOT itself touch ``_diagnostics_shutdown_event`` (that is
    ``_begin_diagnostics_shutdown()``'s job, called separately, first, by
    ``_shutdown_qt_settings_app_at_exit()``) - kept orthogonal so tests can
    still call this function alone (as XRBM-031 RETRY 1's tests already do)
    without it leaving global shutdown state behind for later tests.
    """

    with _diagnostics_threads_lock:
        threads = list(_diagnostics_threads)
    for thread in threads:
        thread.join(timeout=_DIAGNOSTICS_THREAD_JOIN_TIMEOUT_SECONDS)


def _release_qt_classes_cache() -> None:
    """Drops this module's cached dynamically-created
    ``QObject``/``QAbstractListModel`` subclasses and asks the cyclic
    garbage collector to reclaim them while the interpreter is still fully
    alive, rather than leaving that to CPython's own shutdown-time
    finalization pass. Only ever called from
    ``_shutdown_qt_settings_app_at_exit()`` below (see that function's
    docstring for why it must run LAST, after diagnostics shutdown/join).

    Root cause this works around: ``PySide6.QtCore.Property`` descriptors
    hold a reference cycle back to their owning class that shiboken's C
    extension type does not fully support ``tp_clear`` for - reproduced
    with a minimal, completely unrelated repro (a single trivial
    ``Property``-having ``QObject`` subclass, left referenced at module
    scope with no closures, no caching, nothing else from this project
    involved). ``gc.collect()`` called explicitly *before* shutdown resolves
    that same cycle cleanly; the identical cycle left for ``Py_FinalizeEx``'s
    own final collection pass instead prints
    ``ResourceWarning: gc: N uncollectable objects at shutdown`` - a
    substring this project's ``windows-motedeck-ci.yml`` test-suite step
    explicitly greps for and fails the build on (see
    tests/test_qt_lifecycle_cleanup.py for the subprocess-based regression
    proving this exact command stays clean).

    A deliberate no-op whenever ``_load_qt_classes()`` was never actually
    called in this process (the cache is still ``None``), which covers
    every non-Qt test process and ``--dry-run``.
    """

    global _qt_classes_cache
    if _qt_classes_cache is None:
        return
    _qt_classes_cache = None
    _package = sys.modules.get("hibiki")
    for _qml_module_name in ("hibiki.qt_settings_mapping_model",
                             "hibiki.qt_settings_controller",
                             "hibiki.qt_settings_diagnostics_panel"):
        _qml_module = sys.modules.pop(_qml_module_name, None)
        # The import machinery binds every submodule as an attribute of its
        # parent package (``from .qt_settings_controller import ...`` sets
        # ``hibiki.qt_settings_controller``), so popping ``sys.modules``
        # alone leaves the whole cluster reachable through the package dict.
        # Both bindings must go - and the module namespace must be emptied
        # BEFORE ``gc.collect()``: once the modules are dropped, the
        # module -> class -> ``Property`` -> fget -> module-dict cycle sits
        # entirely inside unreachable objects whose shiboken ``Property``
        # and ``Shiboken.ObjectType`` slots cannot be cleared, so the
        # collector can detect but never break it and reports it as
        # ``ResourceWarning: gc: N uncollectable objects at shutdown`` - the
        # exact substring this function exists to prevent (verified with a
        # minimal repro: a module-scope ``QObject`` + ``Property`` class
        # leaves 1 uncollectable when its module is merely dropped, and 0
        # when the module ``__dict__`` is cleared first). Emptying the
        # namespace removes the module-dict -> class edge, collapsing the
        # rest of the cluster by plain refcounting that the collector CAN
        # finish. (Pre-split there was no such edge to worry about: the
        # classes lived inside ``_load_qt_classes()`` and their ``__globals__``
        # pointed at THIS still-alive module, whose dict CPython empties
        # itself during finalization.) A later ``_load_qt_classes()`` call
        # simply re-imports the modules fresh - nothing here is cached
        # across a release.
        if _package is not None:
            _package.__dict__.pop(_qml_module_name.rpartition(".")[2], None)
        if _qml_module is not None:
            _qml_module.__dict__.clear()
    gc.collect()


def _shutdown_diagnostics_workers() -> None:
    """The ONE production shutdown contract for in-flight diagnostics
    workers (XRBM-035): flag shutdown, THEN bounded-wait for every tracked
    worker thread - steps 1+2 of ``_shutdown_qt_settings_app_at_exit()``'s
    three steps, factored out into their own function so both
    ``run_settings_window()`` (called explicitly right after ``app.exec()``
    returns, while every Qt/Python object it built is still fully alive -
    see that function) and the real QML load probe
    (``tests/test_qt_settings_app.py``'s ``_QML_LOAD_PROBE_SCRIPT``, which
    reproduces a settings window closing before a real background BLE
    discovery finishes) call the EXACT SAME helper, instead of each
    reimplementing shutdown or relying solely on this module's ``atexit``
    hook.

    Why this matters (XRBM-034 REPLAN, XRBM-035 red evidence): a Windows CI
    run's faulthandler dump showed the real crash thread still deep inside
    ``ble_transport_winrt.discover_candidates()``'s WinRT
    ``find_all_async_aqs_filter`` await, called from a
    ``DiagnosticsController`` background worker, well after this module's
    own ``atexit``-only join had already returned (its 2-second best-effort
    bound elapsing without the thread actually stopping) - by the time the
    interpreter itself began finalizing, that native WinRT call was still
    running concurrently with CPython/shiboken teardown, producing the
    observed ``0xC0000005`` access violation. Calling this function
    EXPLICITLY, synchronously, at the natural point the window is closing
    (not only via ``atexit``, which can fire arbitrarily late relative to
    Qt/native object teardown) gives every in-flight BLE discovery a real,
    bounded chance to be forcibly terminated and CONFIRMED dead at the OS
    process level (see
    ``windows_diagnostics._run_ble_diagnostics_subprocess()``) before that
    teardown ever begins - not merely a best-effort join on a thread nothing
    ever asked to stop.

    Idempotent - ``_begin_diagnostics_shutdown()`` is (``Event.set()`` is
    always safe to call more than once) and ``_join_diagnostics_threads_at_
    exit()`` is (an empty/already-finished registry joins instantly) - safe
    to call once here and again later via ``_shutdown_qt_settings_app_at_
    exit()`` as a defense-in-depth safety net for any path that does not go
    through ``run_settings_window()``.
    """

    _begin_diagnostics_shutdown()
    _join_diagnostics_threads_at_exit()


def _shutdown_qt_settings_app_at_exit() -> None:
    """The ONLY function this module registers via ``atexit`` (XRBM-031
    RETRY 2). Runs every shutdown step in one explicit, hard-coded order:

    1.-2. ``_shutdown_diagnostics_workers()`` - flags shutdown, then makes a
       bounded join attempt on every tracked worker thread (see that
       function's own docstring for why this is also called explicitly by
       ``run_settings_window()``, not only reached here);
    3. ``_release_qt_classes_cache()`` - only now, after every worker has
       either finished or had its bounded join time out, release the
       cached Qt classes.

    Why this is ONE function instead of separately ``atexit.register()``-ing
    each step (which is what the original XRBM-031 submission and its RETRY
    1 fix both did): ``atexit`` runs its registered functions in LIFO order
    (last registered, first executed) - registering the join hook first and
    the cache-release hook second, as before, meant the cache release
    actually ran FIRST at real process exit, the reverse of the order this
    module's own docstring already claimed. A diagnostics worker finishing
    right around that window could then emit its result into a
    ``DiagnosticsController``/Qt runtime whose cached classes were already
    being torn down. Collapsing every step into one function and
    registering that ONE function removes the dependency on ``atexit``'s
    LIFO ordering (and the silent-breakage risk of some future edit
    reordering two separate ``atexit.register()`` calls) entirely - the
    order is just ordinary, explicit Python statement order here.

    This remains registered as a defense-in-depth safety net (e.g. for a
    caller that never reaches ``run_settings_window()``'s own explicit
    call) - production windows must never depend on ``atexit`` alone; see
    ``_shutdown_diagnostics_workers()``'s docstring for why.
    """

    _shutdown_diagnostics_workers()
    _release_qt_classes_cache()


atexit.register(_shutdown_qt_settings_app_at_exit)


def _load_qt_classes() -> dict:
    """Returns the cached dict of Qt classes used by the settings
    window. The classes themselves now live at module level in
    qt_settings_qml_tokens / qt_settings_mapping_model /
    qt_settings_controller / qt_settings_diagnostics_panel, which are
    imported only here - lazily - so importing qt_settings_app itself
    still never requires PySide6. A successful load is cached for the
    process; a missing-PySide6 failure is never cached, so a caller
    that installs PySide6 into the same running process (unlikely in
    practice, but exercised by tests) would see a subsequent call
    succeed.
    """

    global _qt_classes_cache
    if _qt_classes_cache is not None:
        return _qt_classes_cache

    try:
        from . import qt_settings_qml_tokens as _qt_qml_tokens
    except ImportError as exc:
        raise QtUnavailableError(
            "PySide6-Essentials 未安装，无法打开 Qt 设置界面。源码运行请先在本项目"
            "的虚拟环境中执行 `pip install -r requirements.txt`（已包含 "
            f"PySide6-Essentials）；打包后的 {product_identity.windows_executable_name(__version__)} 自带 Qt 运行"
            "时，不需要终端用户单独安装 Python 或 Qt。"
        ) from exc

    from .qt_settings_qml_tokens import (
        QApplication,
        QIcon,
        QQmlApplicationEngine,
        QQuickStyle,
        QUrl,
        Qt,
        qmlRegisterSingletonInstance,
    )
    from .qt_settings_mapping_model import ButtonMappingModel
    from .qt_settings_diagnostics_panel import DiagnosticsController
    from .qt_settings_controller import SettingsController

    _qt_classes_cache = {
        # Keep the established cache key for tests/callers, but construct the
        # QWidget-capable application required by embedded element navigation.
        "QGuiApplication": QApplication,
        "QIcon": QIcon,
        "QQmlApplicationEngine": QQmlApplicationEngine,
        "QQuickStyle": QQuickStyle,
        "QUrl": QUrl,
        "Qt": Qt,
        "qmlRegisterSingletonInstance": qmlRegisterSingletonInstance,
        "ButtonMappingModel": ButtonMappingModel,
        "SettingsController": SettingsController,
        "DiagnosticsController": DiagnosticsController,
    }

    return _qt_classes_cache


# QML module/type names for the two QML singletons below - never
# "controller"/"model" (see run_settings_window()'s registration call for
# why).
_QML_MODULE_URI = "HibikiSettings"
_QML_CONTROLLER_TYPE_NAME = "SettingsController"
_QML_MAPPING_MODEL_TYPE_NAME = "ButtonMappingModel"
_QML_DIAGNOSTICS_TYPE_NAME = "DiagnosticsController"  # XRBM-031

_renderer_preference_applied = False


def _prefer_opengl_renderer() -> None:
    """Configure Qt Quick graphics backend on Windows.

    By default, use Qt Quick's CPU software renderer so opening or keeping the
    lightweight 2D settings window in the tray never wakes a discrete NVIDIA
    GPU or allocates VRAM. Set ``HIBIKI_GPU_RENDER=1`` to use Direct3D 11, or
    ``MOTEDECK_PREFER_OPENGL=1`` to opt in to OpenGL.
    """

    global _renderer_preference_applied
    if _renderer_preference_applied or sys.platform != "win32":
        return
    _renderer_preference_applied = True
    if os.environ.get("HIBIKI_GPU_RENDER", "").strip() == "1":
        return
    if os.environ.get("MOTEDECK_PREFER_OPENGL", "").strip() != "1":
        explicit_backend = os.environ.get("QT_QUICK_BACKEND", "").strip().lower()
        if explicit_backend in ("", "software"):
            try:
                from PySide6.QtQuick import QQuickWindow, QSGRendererInterface
                QQuickWindow.setGraphicsApi(QSGRendererInterface.GraphicsApi.Software)
            except (ImportError, AttributeError, RuntimeError, TypeError, ValueError):
                pass
        return
    try:
        from PySide6.QtGui import QOffscreenSurface, QOpenGLContext, QSurfaceFormat
        from PySide6.QtQuick import QQuickWindow, QSGRendererInterface
    except ImportError:
        return
    try:
        surface_format = QSurfaceFormat()
        surface_format.setVersion(3, 2)
        surface_format.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
        context = QOpenGLContext()
        context.setFormat(surface_format)
        if not context.create():
            return
        surface = QOffscreenSurface()
        surface.setFormat(context.format())
        surface.create()
        if not surface.isValid() or not context.makeCurrent(surface):
            return
        context.doneCurrent()
        QQuickWindow.setGraphicsApi(QSGRendererInterface.GraphicsApi.OpenGL)
    except (AttributeError, RuntimeError, TypeError, ValueError):
        return


def _install_mapping_editor_hover_relay(window) -> None:
    """按鍵頁編輯面板開啟期間，把視窗滑鼠位置轉發給 QML 的旁路。

    編輯面板是非模態 Popup，但它一開啟，QQuickOverlay 的事件篩選器就會把
    HoverMove/MouseMove 重定向給 Popup 後吞掉，面板外頁面區域的任何 item
    （照片熱區的 HoverHandler、掛在 Overlay 上的 MouseArea 都試過）都收
    不到懸浮事件——QML 層無解。這個視窗級事件篩選器裝在視窗對象上，先於
    Overlay 的篩選器拿到原始事件：面板開啟期間把滑鼠位置寫進按鍵頁根
    item 的 editorHoverScenePos 屬性，頁面自己用熱區矩形算命中並點亮鍵形
    高亮。

    按鍵頁根 item 由 objectName（"buttonsPageRoot"）定位並快取；頁面
    Loader 解除安裝後 C++ 對象失效時，屬性讀取會抛 RuntimeError，此時清快取
    並放棄轉發。這裡的異常全部吞掉——它只是一個錦上添花的懸浮預覽，絕
    不能讓主視窗的任何事件處理因此發生錯誤。
    """

    from PySide6.QtCore import QEvent, QObject, QPointF

    class _Relay(QObject):
        def __init__(self, win):
            super().__init__(win)
            self._window = win
            self._page = None

        def _find_page(self):
            try:
                content = self._window.contentItem()
            except RuntimeError:
                return None
            if content is None:
                return None
            stack = list(content.childItems())
            while stack:
                item = stack.pop()
                try:
                    if item.objectName() == "buttonsPageRoot":
                        return item
                    stack.extend(item.childItems())
                except RuntimeError:
                    stack = []
            return None

        def _drop_page(self):
            self._page = None

        def eventFilter(self, watched, event):
            try:
                etype = event.type()
                if etype not in (
                    QEvent.Type.MouseMove,
                    QEvent.Type.HoverEnter,
                    QEvent.Type.HoverMove,
                    QEvent.Type.HoverLeave,
                ):
                    return False
                page = self._page
                if page is None:
                    page = self._find_page()
                    if page is None:
                        return False
                    self._page = page
                if not page.property("mappingPanelOpen"):
                    return False
                if etype == QEvent.Type.HoverLeave:
                    page.setProperty("editorHoverScenePos", QPointF(-1.0, -1.0))
                    return False
                pos = event.position()
                page.setProperty("editorHoverScenePos", QPointF(pos.x(), pos.y()))
            except RuntimeError:
                self._drop_page()
            return False

    relay = _Relay(window)
    window.installEventFilter(relay)
    # 返回值必須被呼叫方保活：沒有 Python 引用時 PySide 可能回收包裝對象，
    # 事件篩選器的 Python 覆寫會隨之失效。
    return relay


def run_settings_window(
    *, start_hidden: bool = False, start_bridge: bool = False
) -> int:
    """Builds and runs the Qt Quick/QML settings window. Blocks until the
    window is closed (``QGuiApplication.exec()``), then returns its exit
    code. Raises ``QtUnavailableError`` (via ``_load_qt_classes()``) if
    PySide6-Essentials is not installed, or if ``main.qml`` fails to load at
    all (e.g. a corrupted/incomplete frozen build missing its bundled qml/
    directory) - never silently opens a blank/broken window.
    """

    classes = _load_qt_classes()
    QGuiApplication = classes["QGuiApplication"]
    QIcon = classes["QIcon"]
    QQmlApplicationEngine = classes["QQmlApplicationEngine"]
    QQuickStyle = classes["QQuickStyle"]
    QUrl = classes["QUrl"]
    qmlRegisterSingletonInstance = classes["qmlRegisterSingletonInstance"]
    ButtonMappingModel = classes["ButtonMappingModel"]
    SettingsController = classes["SettingsController"]
    DiagnosticsController = classes["DiagnosticsController"]

    # Windows 11 Fluent look (In-scope item 7/DESIGN_VARIANCE): QQuickStyle
    # must be set before the QGuiApplication/engine is constructed. Qt 6.7+
    # ships "FluentWinUI3" specifically to emulate the Windows 11 Fluent
    # design language for Qt Quick Controls; it renders (as a software
    # fallback, not native WinUI3) on non-Windows hosts too, which is what
    # this candidate's offscreen render/screenshot step below relies on.
    QQuickStyle.setStyle("FluentWinUI3")

    if (
        sys.platform == "win32"
        and os.environ.get("QT_QPA_PLATFORM", "").strip().lower() != "offscreen"
        and not os.environ.get("QT_SCALE_FACTOR", "").strip()
    ):
        # 預設整體介面等比放大至 133%，讓 WD-XL Lubrifont 與各頁面文字、控制項更清晰易讀。
        os.environ["QT_SCALE_FACTOR"] = "1.33"

    if (
        sys.platform == "win32"
        and not os.environ.get("QT_QUICK_BACKEND", "").strip()
        and os.environ.get("HIBIKI_GPU_RENDER", "").strip() != "1"
        and os.environ.get("MOTEDECK_PREFER_OPENGL", "").strip() != "1"
    ):
        # 在建立 QGuiApplication 之前宣告 software 後端，避免 Qt 初始化時探測獨顯驅動。
        os.environ["QT_QUICK_BACKEND"] = "software"

    app = QGuiApplication.instance() or QGuiApplication(sys.argv)
    _apply_application_identity(app)
    _prefer_opengl_renderer()
    set_quit_on_last_window_closed = getattr(
        app, "setQuitOnLastWindowClosed", None
    )
    if callable(set_quit_on_last_window_closed):
        set_quit_on_last_window_closed(False)

    model = ButtonMappingModel()
    controller = SettingsController(
        model,
        start_hidden=start_hidden,
        start_bridge=start_bridge,
    )
    i18n.set_locale(controller.uiLanguage)
    _apply_ui_font_fallbacks(app, controller.uiLanguage)
    translator = i18n.create_qt_translator(app)
    if translator is not None:
        install_translator = getattr(app, "installTranslator", None)
        if callable(install_translator):
            install_translator(translator)
    _connect_application_exit(app, controller)

    root_window = None

    def update_application_icon() -> None:
        # The window's own icon (title bar + taskbar) follows the brand icon
        # mode (Milo vs. MoteDeck classic); only the tray icon additionally
        # reflects the service state (see SettingsController._tray_icon_source).
        path = resources.find_window_icon(classic=controller.brandIconMode == 1)
        if path is not None:
            _apply_application_icon(app, root_window, QIcon, path)

    update_application_icon()
    diagnostics_controller = DiagnosticsController(
        controller,
        config.config_root(),
        auto_refresh=False,
    )

    # SettingsController has already started its endpoint/program status
    # workers here. Diagnostics are intentionally deferred until QML reports
    # its first frame, but may also exist before app.exec() returns. Every exit
    # path from this point therefore shares the same cleanup chain, including
    # engine.load() failures and an empty rootObjects() result.
    try:
        # Exposed to QML as SINGLETONS (resolved through the type/import
        # system at document-compile time), not as engine.rootContext()
        # context properties: a root-context property is resolved
        # dynamically through each QML object's context chain, and -
        # empirically, reproduced with a minimal isolated repro during this
        # task - a context property can observe a transient/incorrectly-null
        # value the first time it is read from a binding evaluated during a
        # child component's own construction (e.g. a ListView's
        # currentIndex binding, or any property evaluated inside a
        # ScrollView's deferred content), before every containing component
        # has finished having its own externally-supplied properties
        # assigned. A qmlRegisterSingletonInstance()-registered type has no
        # such hazard: every file that `import`s this module gets the exact
        # same already-fully-constructed instance immediately, with no
        # per-context propagation/ordering involved at all.
        qmlRegisterSingletonInstance(
            SettingsController,
            _QML_MODULE_URI,
            1,
            0,
            _QML_CONTROLLER_TYPE_NAME,
            controller,
        )
        qmlRegisterSingletonInstance(
            ButtonMappingModel,
            _QML_MODULE_URI,
            1,
            0,
            _QML_MAPPING_MODEL_TYPE_NAME,
            model,
        )
        qmlRegisterSingletonInstance(
            DiagnosticsController,
            _QML_MODULE_URI,
            1,
            0,
            _QML_DIAGNOSTICS_TYPE_NAME,
            diagnostics_controller,
        )

        engine = QQmlApplicationEngine()
        qml_dir = _qml_directory()
        engine.addImportPath(str(qml_dir))

        def on_ui_language_changed() -> None:
            # Do NOT mutate QFont global substitutions while Qt Quick's GPU
            # glyph atlas is live (that causes cached glyph indices to map to
            # wrong characters in Labels without re-shaping). Retranslate only.
            retranslate = getattr(engine, "retranslate", None)
            if callable(retranslate):
                retranslate()

        controller.uiLanguageChanged.connect(on_ui_language_changed)

        main_qml = qml_dir / "main.qml"
        engine.load(QUrl.fromLocalFile(str(main_qml)))
        root_objects = engine.rootObjects()
        if not root_objects:
            raise QtUnavailableError(f"无法加载 QML 设置界面：{main_qml} 未能成功加载。")
        root_window = root_objects[0]
        update_application_icon()
        window_chrome_windows.apply_settings_window_chrome(root_window)
        window_chrome_windows.install_frameless_window(root_window, resizable=False)
        # 篩選器返回值必須保活到視窗關閉（見函數 docstring）：沒有 Python
        # 引用時 PySide 可能回收包裝對象，Python 覆寫的 eventFilter 隨之失效。
        mapping_editor_hover_relay = _install_mapping_editor_hover_relay(
            root_window
        )

        def update_native_window_icon(force: bool = False) -> None:
            path = resources.find_window_icon(
                classic=controller.brandIconMode == 1
            )
            if path is None:
                return
            window_chrome_windows.apply_native_window_icon(
                root_window,
                str(path),
            )
            # 安裝器捷徑的圖示固定指向 {app}\MoteDeck.ico，同步替換，
            # 桌面和開始功能表才會跟視窗/系統匣一起換（開發版自動跳過）。
            # 主動切換時強製重新整理一次，清掉檔案總管快取的歷史圖示。
            window_chrome_windows.sync_installed_shortcut_icon(
                sys.executable,
                str(path),
                force=force,
            )

        update_native_window_icon()
        controller.brandIconModeChanged.connect(update_application_icon)
        controller.brandIconModeChanged.connect(
            lambda: update_native_window_icon(force=True)
        )

        # The real QML window and full-exit signal are ready here. Publish the
        # capability before optional element navigation startup, whose bounded
        # native hook waits must not make another version misclassify this copy.
        settings_window_hwnd = _settings_window_handle(root_window)
        controller._settings_window_hwnd = settings_window_hwnd
        single_instance.register_settings_window_restore_event(settings_window_hwnd)
        _mark_settings_window_for_activation(
            root_window,
            hwnd=settings_window_hwnd,
        )

        if (
            sys.platform == "win32"
            and os.environ.get("MOTEDECK_DISABLE_LIVE_INPUT") != "1"
        ):
            try:
                navigation_runtime = (
                    element_navigation_runtime.start_embedded_element_navigation(
                        app
                    )
                )
            except Exception as exc:
                logging_setup.get_logger(config.config_root()).warning(
                    "element navigation unavailable in main process: %s",
                    type(exc).__name__,
                )
            else:
                element_navigation_control_windows.bind_embedded_element_navigation(
                    navigation_runtime
                )

        return app.exec()
    finally:
        try:
            single_instance.release_settings_window_restore_event(
                controller._settings_window_hwnd
            )
        except Exception:
            # Notification cleanup must not skip input/audio shutdown.
            pass
        try:
            background_settled = controller.shutdownForProcessExit()
            if not background_settled:
                logging_setup.get_logger(config.config_root()).error(
                    "settings background tasks did not settle before desktop shutdown"
                )
        finally:
            try:
                bridge_stopped = bridge_launcher.stop_in_process_bridge(reason="process_exit")
                if bridge_stopped is False:
                    logging_setup.get_logger(config.config_root()).error(
                        "in-process bridge did not stop before desktop shutdown"
                    )
            finally:
                try:
                    element_navigation_control_windows.shutdown_element_navigation()
                finally:
                    try:
                        # XRBM-035: called HERE, synchronously - whether
                        # app.exec() returned normally, engine.load() raised,
                        # rootObjects() was empty, input cleanup raised, or
                        # anything else in this block raised.
                        _shutdown_diagnostics_workers()
                    finally:
                        audio_playback.cleanup_retained_portaudio_test_resources(
                            blocking=False
                        )
