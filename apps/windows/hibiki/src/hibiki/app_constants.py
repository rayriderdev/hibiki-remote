"""Module-level constants, the cleanup-incomplete exception and the runtime voice hotkey text helper for app.py, mechanically split from app.py's module body (verbatim definitions, zero behavior change); app.py re-exports everything defined here."""

from __future__ import annotations

from .chromecast_voice import TAP_MAX_SECONDS
from . import key_mapping
from .voice_shortcut_session import _VOICE_HOTKEY_BACKEND_MARKED


class CleanupIncompleteError(RuntimeError):
    """Raised when an owned BLE/audio or process-input resource stays live."""

_BUTTON_ACTION_MOUSE_BUTTONS = {
    key_mapping.ActionKind.MOUSE_LEFT_CLICK: "left",
    key_mapping.ActionKind.MOUSE_RIGHT_CLICK: "right",
    key_mapping.ActionKind.MOUSE_MIDDLE_CLICK: "middle",
    key_mapping.ActionKind.MOUSE_X1_CLICK: "x1",
    key_mapping.ActionKind.MOUSE_X2_CLICK: "x2",
}

# Semantic tap mappings only. RC003 physical-edge correlation is separate.
_BUTTON_ACTION_NAVIGATION_VKS = {
    key_mapping.ActionKind.ARROW_UP: 0x26,
    key_mapping.ActionKind.ARROW_DOWN: 0x28,
    key_mapping.ActionKind.ARROW_LEFT: 0x25,
    key_mapping.ActionKind.ARROW_RIGHT: 0x27,
    key_mapping.ActionKind.RETURN: 0x0D,
    key_mapping.ActionKind.ESCAPE: 0x1B,
    key_mapping.ActionKind.CONTEXT_MENU: 0x5D,
    key_mapping.ActionKind.SYSTEM_VOLUME_UP: 0xAF,
    key_mapping.ActionKind.SYSTEM_VOLUME_DOWN: 0xAE,
}

# The remote has no dedicated parent/child actions. A user-mapped, unmodified
# PageUp/PageDown tap keeps those navigation steps available without claiming
# the computer keyboard or changing multi-key shortcut semantics.
_BUTTON_NAVIGATION_SINGLE_KEYS = {
    ("pageup",): 0x21,
    ("page_up",): 0x21,
    ("pagedown",): 0x22,
    ("page_down",): 0x22,
}

# Direction, backspace and volume keys keep the original "連擊" behaviour under
# SendInput: a hold replays the whole click (down+up) at the machine's keyboard
# repeat rate, because SendInput cannot emulate the sustained key press a real
# Windows hold produces - an injected key-down that is never released would
# just look like one short press, so holding backspace could not keep deleting
# text.  The driver-level backends (WinUHid and Interception) do emulate that
# hold, so the same buttons stay sustained there (see
# ``_begin_button_key_hold``).
_SENDINPUT_CLICK_REPEAT_KINDS = frozenset(
    {
        key_mapping.ActionKind.ARROW_UP,
        key_mapping.ActionKind.ARROW_DOWN,
        key_mapping.ActionKind.ARROW_LEFT,
        key_mapping.ActionKind.ARROW_RIGHT,
        key_mapping.ActionKind.DELETE_BACKWARD,
        key_mapping.ActionKind.SYSTEM_VOLUME_UP,
        key_mapping.ActionKind.SYSTEM_VOLUME_DOWN,
        key_mapping.ActionKind.SYSTEM_VOLUME_MUTE,
    }
)

# An OpenMexia control has no key to hold down: a held button repeats the whole
# action instead.  The bridge request is queued on its own thread, so the repeat
# follows a human-paced interval rather than the machine's keyboard repeat rate
# (30 ms would flood the bridge and leave a long backlog after release).
_OPENMEXIA_HOLD_REPEAT_SECONDS = 0.2

_RAW_FALLBACK_KEY_TOKENS = {
    "mic": "f5",
    "right": "right",
    "left": "left",
    "down": "down",
    "up": "up",
    "ok": "enter",
    "home": "home",
    "menu": "apps",
    "tv": "backtick",
    "power": "vk_5f",
    "volume_mute": "volume_mute",
    "volume_up": "volume_up",
    "volume_down": "volume_down",
    "back": "browser_back",
}

_KEY_DETECTION_MIC_RELEASE_GRACE_SECONDS = 1.0

_KEY_DETECTION_MIC_MAX_SECONDS = 10.0

_ORDINARY_MIC_RELEASE_GUARD_SECONDS = 0.12

_ORDINARY_MIC_SOURCE_STALE_SECONDS = 2.0

_ORDINARY_MIC_MAX_SECONDS = 10.0

_KEY_DETECTION_SUPPRESSION_MAX_SECONDS = 2.0

_RUNTIME_STATUS_HEARTBEAT_SECONDS = 5.0

_PRESET_SWITCH_POLL_SECONDS = 1.0

_VOICE_HOLD_SAFETY_SECONDS = 120.0

# 語音鍵的短按閾值：按下不到這麼久就是短按（只切模式），越過才是長按（語音）。
# 這個值同時也是"延遲傳送"的等待視窗，所以它直接決定按下後語音多久才開。
# 0.35 太肉；再往下壓就會開始把正常的短按誤判成長按。實測 0.15 雖然開口
# 更快，但正常的輕點容易被誤判成長按，最終取 0.18。
_VOICE_TAP_MAX_SECONDS = 0.18

# 短按開關（介面上叫"延遲傳送"）開啟時：按下瞬間一個鍵都不發，先等滿這個
# 短按閾值。視窗內放開只切模式，宿主輸入法收不到任何按鍵，所以短按絕不會
# 變成一次語音輸入。只有一直按住、越過這個閾值才是長按，這時才下發那一記
# KEY_DOWN，放開再 KEY_UP。視窗與短按判定共用同一個閾值，兩邊不會打架。
_VOICE_SHORTCUT_PRESS_DELAY_SECONDS = _VOICE_TAP_MAX_SECONDS

# Google TV 遙控器的語音鍵要經 BLE 和接收端轉發，主機看到的按下→放開比小米實體鍵
# 長一截：實測正常輕點就有 0.18~0.25 秒，沿用 0.18 的視窗會把一半短按判成
# 長按（於是短按變成一次沒反應的語音觸發）。這裡單獨放寬到 0.35 秒，長按
# 實測在 1.2 秒以上，仍然分得乾淨。
_CHROMECAST_VOICE_TAP_MAX_SECONDS = TAP_MAX_SECONDS

# 外掛程式語音只按"按住多久"分岔，不看音量：按下就開遙控器麥克風並把 PCM 緩進
# 一個約 0.8s 的環形緩衝，按滿 ``_PLUGIN_VOICE_HOLD_SECONDS`` 才開外掛程式工作階段
# 並把緩衝一起補發（外掛程式在 session_accepted 之前會自己暫存），所以開口的
# 第一個字不會丟；不到閾值就放開等於短按，只切模式，Vokie 完全不被驚動。
# 用能量判斷"有沒有說話"會把開麥克風的爆音和按鍵噪聲當成人聲，連按切模式
# 每次都誤觸發，所以這裡只認時間。
_PLUGIN_VOICE_PREROLL_SECONDS = 0.8

_PLUGIN_VOICE_HOLD_SECONDS = 0.25

# OpenMexia 語音鍵走本機離線辨識：一次最多快取 55 秒錄音，超出的舊聲音
# 直接丟掉。和外掛程式鍵一樣，只有按滿 ``_OPENMEXIA_ASR_HOLD_SECONDS`` 才開始
# 辨識並彈出音量膠囊；不到閾值就放開算短按，照舊切模式。
_OPENMEXIA_ASR_MAX_SECONDS = 55.0

_OPENMEXIA_ASR_HOLD_SECONDS = 0.25

# 放開後繼續收這麼久的音訊：BLE 有傳輸延遲，立刻關麥克風會把最後一個字切掉
# （"調冷" 聽起來像 "調了"）。
_OPENMEXIA_ASR_TAIL_SECONDS = 0.3

# 音量膠囊上的波形柱子數：一幀 PCM 切成這麼多段，各算峰值。
_OPENMEXIA_ASR_LEVEL_BARS = 9

_VOICE_KEY_PHYSICALIZER_RETRY_SECONDS = 1.0

_VOICE_KEY_PHYSICALIZER_DEGRADED_RETRY_WINDOW_SECONDS = 10.0

_VOICE_KEY_PHYSICALIZER_FAILED_RETRY_SECONDS = 30.0

_RAW_INPUT_RETRY_INITIAL_SECONDS = 1.0

_RAW_INPUT_RETRY_MAX_SECONDS = 30.0

_BUTTON_INPUT_RELEASE_RETRY_INITIAL_SECONDS = 0.1

_BUTTON_INPUT_RELEASE_RETRY_MAX_SECONDS = 2.0

_DIRECTION_BUTTON_IDS = frozenset({"up", "down", "left", "right"})

def _runtime_voice_hotkey_text(config_data: dict) -> str:
    """Configured hold-to-talk shortcut, or "" when the user has not recorded one.

    RC003 no longer fabricates a wake shortcut: an empty value means the voice
    buttons stay inert until the user records 語音一/語音二 in settings.
    """

    return str(config_data.get("voice_hotkey", "")).strip()
