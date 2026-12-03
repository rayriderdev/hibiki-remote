"""Direct Unicode text injection for Windows voice-to-text typing.

Used by built-in direct voice typing modes (offline Breeze-ASR-26 and cloud AI
transcription) so users can dictate Traditional Chinese directly into the
active window without configuring a virtual audio cable (VB-CABLE) or a
third-party IME shortcut.

Supports two delivery strategies:
- ``unicode`` (default): sends UTF-16 code units through Win32 ``SendInput``
  with ``KEYEVENTF_UNICODE``. Never touches the user's clipboard.
- ``clipboard``: temporarily copies the recognized text to the Windows
  clipboard, injects ``Ctrl+V``, and restores the prior clipboard text after
  a short settle delay. Useful for long paragraphs or apps that drop fast
  synthetic Unicode keystrokes.
"""

from __future__ import annotations

import ctypes
import logging
import sys
import threading
import time
from ctypes import wintypes
from typing import Callable, List, Optional, Sequence, Tuple

from . import voice_edit, win32_input

_LOGGER = logging.getLogger(__name__)

INPUT_MODE_UNICODE = "unicode"
INPUT_MODE_CLIPBOARD = "clipboard"
VALID_INPUT_MODES: Tuple[str, ...] = (INPUT_MODE_UNICODE, INPUT_MODE_CLIPBOARD)
DEFAULT_INPUT_MODE = INPUT_MODE_UNICODE

_VK_BACK = 0x08
_REPLACE_SETTLE_DELAY_SECONDS = 0.03
_CF_UNICODETEXT = 13
_GMEM_MOVEABLE = 0x0002
_CLIPBOARD_PASTE_SETTLE_DELAY_SECONDS = 0.025
_CLIPBOARD_RESTORE_DELAY_SECONDS = 0.45
_CLIPBOARD_OPEN_RETRIES = 6
_CLIPBOARD_OPEN_RETRY_DELAY = 0.015


def normalize_input_mode(value: object) -> str:
    if isinstance(value, str):
        cleaned = value.strip().casefold()
        if cleaned in VALID_INPUT_MODES:
            return cleaned
    return DEFAULT_INPUT_MODE


def utf16_code_units(text: str) -> List[int]:
    """Encode ``text`` into a sequence of 16-bit UTF-16LE code units.

    Normalizes ``\\r\\n`` and ``\\r`` to ``\\n`` so each newline produces one
    Enter press rather than two.
    """

    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    raw = normalized.encode("utf-16-le")
    return [
        int.from_bytes(raw[i : i + 2], "little")
        for i in range(0, len(raw), 2)
    ]


def build_unicode_input_events(text: str) -> List[win32_input.INPUT]:
    """Build Win32 ``INPUT`` structs for typing ``text`` via ``SendInput``."""

    events: List[win32_input.INPUT] = []
    for unit in utf16_code_units(text):
        if unit == 0x000A:  # newline -> VK_RETURN
            down = win32_input.INPUT(type=win32_input._INPUT_KEYBOARD)
            down.union.ki = win32_input.KEYBDINPUT(
                wVk=0x0D,
                wScan=0,
                dwFlags=0,
                time=0,
                dwExtraInfo=win32_input._INPUT_EVENT_EXTRA_INFO,
            )
            up = win32_input.INPUT(type=win32_input._INPUT_KEYBOARD)
            up.union.ki = win32_input.KEYBDINPUT(
                wVk=0x0D,
                wScan=0,
                dwFlags=win32_input._KEYEVENTF_KEYUP,
                time=0,
                dwExtraInfo=win32_input._INPUT_EVENT_EXTRA_INFO,
            )
            events.append(down)
            events.append(up)
            continue

        down = win32_input.INPUT(type=win32_input._INPUT_KEYBOARD)
        down.union.ki = win32_input.KEYBDINPUT(
            wVk=0,
            wScan=unit,
            dwFlags=win32_input._KEYEVENTF_UNICODE,
            time=0,
            dwExtraInfo=win32_input._INPUT_EVENT_EXTRA_INFO,
        )
        up = win32_input.INPUT(type=win32_input._INPUT_KEYBOARD)
        up.union.ki = win32_input.KEYBDINPUT(
            wVk=0,
            wScan=unit,
            dwFlags=win32_input._KEYEVENTF_UNICODE | win32_input._KEYEVENTF_KEYUP,
            time=0,
            dwExtraInfo=win32_input._INPUT_EVENT_EXTRA_INFO,
        )
        events.append(down)
        events.append(up)
    return events


def send_unicode_text(
    text: str,
    *,
    _sender: Optional[Callable[[Sequence[win32_input.INPUT]], int]] = None,
) -> bool:
    """Type ``text`` into the focused window using ``KEYEVENTF_UNICODE``."""

    if not text:
        return False
    events = build_unicode_input_events(text)
    if not events:
        return False

    if _sender is not None:
        sent = int(_sender(events))
        return sent == len(events)

    if sys.platform != "win32":
        raise win32_input.Win32InputUnavailableError(
            "Unicode text injection requires Windows."
        )

    user32 = ctypes.windll.user32  # type: ignore[attr-defined]
    user32.SendInput.argtypes = (
        wintypes.UINT,
        ctypes.POINTER(win32_input.INPUT),
        ctypes.c_int,
    )
    user32.SendInput.restype = wintypes.UINT

    # Send in moderate chunks so long dictations do not overflow a target's
    # message queue while still remaining atomic per chunk.
    chunk_size = 128  # 64 UTF-16 units per batch
    for offset in range(0, len(events), chunk_size):
        batch = events[offset : offset + chunk_size]
        array_type = win32_input.INPUT * len(batch)
        payload = array_type(*batch)
        sent = int(user32.SendInput(len(batch), payload, ctypes.sizeof(win32_input.INPUT)))
        if sent != len(batch):
            _LOGGER.warning(
                "unicode text SendInput short write: sent=%s expected=%s",
                sent,
                len(batch),
            )
            return False
    return True


def _open_clipboard_with_retry(user32) -> bool:
    for _ in range(_CLIPBOARD_OPEN_RETRIES):
        if user32.OpenClipboard(None):
            return True
        time.sleep(_CLIPBOARD_OPEN_RETRY_DELAY)
    return False


def _read_clipboard_text_windows() -> Optional[str]:
    user32 = ctypes.windll.user32  # type: ignore[attr-defined]
    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    user32.OpenClipboard.argtypes = (wintypes.HWND,)
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.CloseClipboard.argtypes = ()
    user32.CloseClipboard.restype = wintypes.BOOL
    user32.IsClipboardFormatAvailable.argtypes = (wintypes.UINT,)
    user32.IsClipboardFormatAvailable.restype = wintypes.BOOL
    user32.GetClipboardData.argtypes = (wintypes.UINT,)
    user32.GetClipboardData.restype = wintypes.HANDLE
    kernel32.GlobalLock.argtypes = (wintypes.HGLOBAL,)
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = (wintypes.HGLOBAL,)
    kernel32.GlobalUnlock.restype = wintypes.BOOL

    if not user32.IsClipboardFormatAvailable(_CF_UNICODETEXT):
        return None
    if not _open_clipboard_with_retry(user32):
        return None
    try:
        handle = user32.GetClipboardData(_CF_UNICODETEXT)
        if not handle:
            return None
        ptr = kernel32.GlobalLock(handle)
        if not ptr:
            return None
        try:
            return ctypes.wstring_at(ptr)
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()


def _write_clipboard_text_windows(text: str) -> bool:
    user32 = ctypes.windll.user32  # type: ignore[attr-defined]
    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    user32.OpenClipboard.argtypes = (wintypes.HWND,)
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.EmptyClipboard.argtypes = ()
    user32.EmptyClipboard.restype = wintypes.BOOL
    user32.SetClipboardData.argtypes = (wintypes.UINT, wintypes.HANDLE)
    user32.SetClipboardData.restype = wintypes.HANDLE
    user32.CloseClipboard.argtypes = ()
    user32.CloseClipboard.restype = wintypes.BOOL
    kernel32.GlobalAlloc.argtypes = (wintypes.UINT, ctypes.c_size_t)
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalLock.argtypes = (wintypes.HGLOBAL,)
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = (wintypes.HGLOBAL,)
    kernel32.GlobalUnlock.restype = wintypes.BOOL
    kernel32.GlobalFree.argtypes = (wintypes.HGLOBAL,)
    kernel32.GlobalFree.restype = wintypes.HGLOBAL

    encoded = (text + "\x00").encode("utf-16-le")
    if not _open_clipboard_with_retry(user32):
        return False
    try:
        if not user32.EmptyClipboard():
            return False
        hglobal = kernel32.GlobalAlloc(_GMEM_MOVEABLE, len(encoded))
        if not hglobal:
            return False
        ptr = kernel32.GlobalLock(hglobal)
        if not ptr:
            kernel32.GlobalFree(hglobal)
            return False
        try:
            ctypes.memmove(ptr, encoded, len(encoded))
        finally:
            kernel32.GlobalUnlock(hglobal)
        if not user32.SetClipboardData(_CF_UNICODETEXT, hglobal):
            kernel32.GlobalFree(hglobal)
            return False
        return True
    finally:
        user32.CloseClipboard()


def paste_text_via_clipboard(
    text: str,
    *,
    restore_previous: bool = True,
    _paste_trigger: Optional[Callable[[], None]] = None,
) -> bool:
    """Paste ``text`` via clipboard + ``Ctrl+V``, restoring prior text."""

    if not text:
        return False
    if _paste_trigger is not None:
        _paste_trigger()
        return True

    if sys.platform != "win32":
        raise win32_input.Win32InputUnavailableError(
            "Clipboard paste injection requires Windows."
        )

    previous = _read_clipboard_text_windows() if restore_previous else None
    if not _write_clipboard_text_windows(text):
        _LOGGER.warning("clipboard text injection failed: write clipboard returned False")
        return False
    # Brief settle window so clipboard listeners/Electron apps observe the update
    # before Ctrl+V lands.
    time.sleep(_CLIPBOARD_PASTE_SETTLE_DELAY_SECONDS)
    try:
        win32_input.send_key_combo_tap(("ctrl", "v"))
    except BaseException as exc:  # noqa: BLE001 - report paste failure cleanly
        _LOGGER.warning(
            "clipboard text paste Ctrl+V failed: error_type=%s",
            type(exc).__name__,
        )
        return False

    if restore_previous and previous is not None:
        def _restore() -> None:
            try:
                _write_clipboard_text_windows(previous)
            except BaseException:  # noqa: BLE001 - best-effort restore
                pass

        timer = threading.Timer(_CLIPBOARD_RESTORE_DELAY_SECONDS, _restore)
        timer.daemon = True
        timer.start()
    return True


def inject_text(
    text: str,
    *,
    mode: str = DEFAULT_INPUT_MODE,
    _unicode_sender: Optional[Callable[[Sequence[win32_input.INPUT]], int]] = None,
    _paste_trigger: Optional[Callable[[], None]] = None,
) -> bool:
    """Deliver recognized speech text into the active foreground input field."""

    if not text:
        return False
    resolved = normalize_input_mode(mode)
    if resolved == INPUT_MODE_CLIPBOARD:
        return paste_text_via_clipboard(text, _paste_trigger=_paste_trigger)
    if send_unicode_text(text, _sender=_unicode_sender):
        return True
    # When Unicode SendInput fails (e.g., partial write), fall back to
    # clipboard paste on real Windows if no test unicode sender was injected.
    if _unicode_sender is None and sys.platform == "win32":
        _LOGGER.info("unicode text injection failed; falling back to clipboard paste")
        return paste_text_via_clipboard(text, _paste_trigger=_paste_trigger)
    return False


def build_backspace_input_events(count: int) -> List[win32_input.INPUT]:
    """Build Win32 ``INPUT`` structs for pressing Backspace ``count`` times."""

    n = max(0, int(count))
    events: List[win32_input.INPUT] = []
    for _ in range(n):
        down = win32_input.INPUT(type=win32_input._INPUT_KEYBOARD)
        down.union.ki = win32_input.KEYBDINPUT(
            wVk=_VK_BACK,
            wScan=0,
            dwFlags=0,
            time=0,
            dwExtraInfo=win32_input._INPUT_EVENT_EXTRA_INFO,
        )
        up = win32_input.INPUT(type=win32_input._INPUT_KEYBOARD)
        up.union.ki = win32_input.KEYBDINPUT(
            wVk=_VK_BACK,
            wScan=0,
            dwFlags=win32_input._KEYEVENTF_KEYUP,
            time=0,
            dwExtraInfo=win32_input._INPUT_EVENT_EXTRA_INFO,
        )
        events.append(down)
        events.append(up)
    return events


def send_backspaces(
    count: int,
    *,
    _sender: Optional[Callable[[Sequence[win32_input.INPUT]], int]] = None,
) -> bool:
    """Send ``count`` Backspace key taps to the focused window."""

    n = max(0, int(count))
    if n == 0:
        return True
    events = build_backspace_input_events(n)
    if _sender is not None:
        return int(_sender(events)) == len(events)

    if sys.platform != "win32":
        raise win32_input.Win32InputUnavailableError(
            "Backspace injection requires Windows."
        )

    user32 = ctypes.windll.user32  # type: ignore[attr-defined]
    user32.SendInput.argtypes = (
        wintypes.UINT,
        ctypes.POINTER(win32_input.INPUT),
        ctypes.c_int,
    )
    user32.SendInput.restype = wintypes.UINT

    chunk_size = 128
    for offset in range(0, len(events), chunk_size):
        batch = events[offset : offset + chunk_size]
        array_type = win32_input.INPUT * len(batch)
        payload = array_type(*batch)
        sent = int(
            user32.SendInput(len(batch), payload, ctypes.sizeof(win32_input.INPUT))
        )
        if sent != len(batch):
            _LOGGER.warning(
                "backspace SendInput short write: sent=%s expected=%s",
                sent,
                len(batch),
            )
            return False
    return True


def replace_previous_text(
    old_text: str,
    new_text: str,
    *,
    mode: str = DEFAULT_INPUT_MODE,
    _backspace_sender: Optional[Callable[[Sequence[win32_input.INPUT]], int]] = None,
    _unicode_sender: Optional[Callable[[Sequence[win32_input.INPUT]], int]] = None,
    _paste_trigger: Optional[Callable[[], None]] = None,
) -> bool:
    """Replace ``old_text`` at the cursor with ``new_text`` using minimal Backspaces."""

    delete_count, suffix = voice_edit.common_prefix_diff(old_text, new_text)
    if delete_count == 0 and not suffix:
        return True
    if delete_count > 0:
        if not send_backspaces(delete_count, _sender=_backspace_sender):
            return False
        if (
            suffix
            and _backspace_sender is None
            and _unicode_sender is None
            and _paste_trigger is None
        ):
            time.sleep(_REPLACE_SETTLE_DELAY_SECONDS)
    if suffix:
        return inject_text(
            suffix,
            mode=mode,
            _unicode_sender=_unicode_sender,
            _paste_trigger=_paste_trigger,
        )
    return True
