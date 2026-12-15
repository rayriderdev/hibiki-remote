"""Small on-screen bubble announcing the voice mode a short press switched to.

開啟"短按切換模式"後，每次短按會在已設定的語音鍵之間循環，並在**滑鼠目前
所在螢幕**的工作區底部彈出一個提示氣泡顯示模式名稱。橋接處理程序沒有 Qt，所以提示氣泡
用 Win32 分層視窗直接畫：``UpdateLayeredWindow`` + 32bpp DIB，跑道圆角与描边
逐像素用 SDF 算，文字先用 GDI 画进一张灰度蒙版再合成，这样抗锯齿边缘的
alpha 才正确（GDI 只写 RGB、不动 alpha）。

窗口样式带 ``WS_EX_LAYERED|TOOLWINDOW|TOPMOST|TRANSPARENT|NOACTIVATE``，
所以它不抢焦点、不进任务栏、也不挡鼠标；显示后由 ``WM_TIMER`` 自动隐藏。
输入法候选气泡同样是 TOPMOST 窗口，单次置顶会被它盖住，所以在气泡可见期间
用一个高频定时器反复重申 HWND_TOPMOST，把气泡压回所有 TOPMOST 窗口之上。
消息泵跑在自己的线程上，``show()`` 只是投递一条 ``WM_TOAST_SHOW``，不會阻塞
輸入處理。
"""

from __future__ import annotations

import ctypes
import math
import sys
import threading
import time
from ctypes import wintypes
from typing import Optional, Tuple

try:
    import numpy as _np
except Exception:  # noqa: BLE001 - optional fallback
    _np = None

WM_APP = 0x8000
WM_TOAST_SHOW = WM_APP + 1
WM_TOAST_HIDE = WM_APP + 2
# 長按 OpenMexia 語音鍵時的音量膠囊：和模式提示氣泡同一個視窗、同一個位置。
WM_LEVEL_SHOW = WM_APP + 3
WM_LEVEL_UPDATE = WM_APP + 4
WM_LEVEL_HIDE = WM_APP + 5
WM_SUBTITLE_MOVED = WM_APP + 6
WM_TIMER = 0x0113
WM_QUIT = 0x0012
PM_NOREMOVE = 0x0000

CS_VREDRAW = 0x0001
CS_HREDRAW = 0x0002
WS_POPUP = 0x80000000
WS_EX_TOPMOST = 0x00000008
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000
HWND_TOPMOST = -1
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040
SW_HIDE = 0
ULW_ALPHA = 0x00000002
AC_SRC_OVER = 0x00
AC_SRC_ALPHA = 0x01
BI_RGB = 0
DIB_RGB_COLORS = 0
MONITOR_DEFAULTTONEAREST = 0x00000002
LOGPIXELSY = 90
TRANSPARENT_BKMODE = 1
ANTIALIASED_QUALITY = 4
DEFAULT_CHARSET = 1
OUT_TT_PRECIS = 4
CLIP_DEFAULT_PRECIS = 0
DEFAULT_PITCH_AND_FAMILY = 0
FW_SEMIBOLD = 600
DT_LEFT = 0x00000000
DT_CENTER = 0x00000001
DT_VCENTER = 0x00000004
DT_SINGLELINE = 0x00000020
DT_NOPREFIX = 0x00000800
DT_END_ELLIPSIS = 0x00008000

TIMER_ID = 1
# 提示氣泡可見期間的中途重申置頂定時器：輸入法候選視窗也是 TOPMOST，
# 只有不斷把提示氣泡重新壓到 TOPMOST 組最前面，它才不會被候選提示氣泡蓋住。
TIMER_RAISE_ID = 2
# 角落圓形倒數讀秒定時器：錄音期間平滑縮短逆時針進度弧並更新中央秒數。
TIMER_COUNTDOWN_ID = 3
# wintypes 裡沒有 UINT_PTR，SetTimer/KillTimer 的定時器 id 按指針寬度傳。
UINT_PTR = ctypes.c_size_t
_TOAST_DURATION_MS = 1400
_TOAST_RAISE_INTERVAL_MS = 120
_COUNTDOWN_TICK_MS = 60
FW_BOLD = 700
# 音量膠囊在 96dpi 下的寬度（高度跟模式提示氣泡一致），比模式提示氣泡窄一些。
_LEVEL_CAPSULE_WIDTH = 88
# 波形柱子的數量：每根柱子對應一小段錄音，看起來像一段波形。
_LEVEL_BAR_COUNT = 9
_TOAST_CLASS_NAME = "MoteDeckVoiceModeToast"
_FONT_FACE_PRIMARY = "Microsoft YaHei UI"
_FONT_FACE_FALLBACK = "Microsoft YaHei"
_TOAST_THEMES = {
    "dark": {"fill": (18, 10, 38), "border": (168, 85, 247), "text": (248, 244, 255)},
    "light": {
        "fill": (252, 250, 255),
        "border": (196, 181, 253),
        "text": (30, 27, 46),
    },
}


class _MONITORINFOEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
        ("szDevice", wintypes.WCHAR * 32),
    ]


class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class _BLENDFUNCTION(ctypes.Structure):
    _fields_ = [
        ("BlendOp", wintypes.BYTE),
        ("BlendFlags", wintypes.BYTE),
        ("SourceConstantAlpha", wintypes.BYTE),
        ("AlphaFormat", wintypes.BYTE),
    ]


_WNDPROC = ctypes.WINFUNCTYPE(
    ctypes.c_ssize_t,
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM,
)

# 視窗類名固定且處理程式內只註冊一次，所以 lpfnWndProc 必須指向處理程式生命周期的
# 同一個 trampoline。橋重新啟動（切換遙控器）會換掉 VoiceModeToast 實例，如果類裡
# 存的是實例自己的閉包，舊閉包被回收後消息仍會跳進那塊已釋放的堆記憶體，
# 表現為概率性閃退（0xc000001d / 0xc0000005，RIP 落在模組外）。
# 這裡用一個模組級共享 trampoline，把消息轉發給目前實例。
_active_target = None
_shared_proc = None
_active_toast_hwnd = 0
_active_countdown_hwnd = 0


def lowest_active_overlay_hwnd() -> int:
    """回傳目前可見的氣泡（或倒數圓環）視窗句柄，供字幕層原子插入在其正下方以消除閃爍。"""

    if sys.platform != "win32":
        return 0
    hwnds = (_active_toast_hwnd, _active_countdown_hwnd)
    if not any(hwnds):
        return 0
    try:
        user32 = ctypes.windll.user32  # type: ignore[attr-defined]
        user32.IsWindowVisible.argtypes = (wintypes.HWND,)
        user32.IsWindowVisible.restype = wintypes.BOOL
        for handle in hwnds:
            if handle and user32.IsWindowVisible(handle):
                return int(handle)
    except Exception:  # noqa: BLE001 - best effort z-order guard
        pass
    return 0


def notify_subtitle_rect_changed() -> None:
    """字幕出現、更新或隱藏時通知氣泡重新計算位置以自動避開字幕區域。"""

    if sys.platform != "win32":
        return
    target = _active_target
    if target is None:
        return
    try:
        with target._lock:
            thread_id = target._thread_id
            active = target._level_visible or target._toast_visible
        if thread_id and active:
            VoiceModeToast._post_message(thread_id, WM_SUBTITLE_MOVED)
    except Exception:  # noqa: BLE001 - best effort reposition
        pass


def _dodge_subtitle_y(
    x: int, y: int, width: int, height: int, work, scale: float
) -> int:
    """若氣泡位置與目前可見的電視字幕重疊，自動上移至字幕正上方（空間不足則下移至正下方）。"""

    try:
        from . import subtitle_overlay_windows

        sub_rect = subtitle_overlay_windows.get_active_subtitle_rect()
    except Exception:
        sub_rect = None
    if sub_rect is None:
        return y
    sx1, sy1, sx2, sy2 = sub_rect
    gap = max(10, int(round(12 * scale)))
    # 檢查水平與垂直方向是否與字幕區重疊（含緩衝間距）。
    if x < sx2 + gap and (x + width) > sx1 - gap and y < sy2 + gap and (y + height) > sy1 - gap:
        above_y = sy1 - height - gap
        if above_y >= int(work.top) + 8:
            return above_y
        below_y = sy2 + gap
        max_y = int(work.bottom) - height - 6
        return min(below_y, max_y) if max_y >= int(work.top) + 8 else max(int(work.top) + 8, above_y)
    return y


def raise_active_overlays() -> None:
    """把目前可見的語音氣泡與角落倒數圓環重新壓回所有 TOPMOST 視窗（含字幕）之上。"""

    if sys.platform != "win32":
        return
    hwnds = (_active_toast_hwnd, _active_countdown_hwnd)
    if not any(hwnds):
        return
    try:
        user32 = ctypes.windll.user32  # type: ignore[attr-defined]
        user32.IsWindowVisible.argtypes = (wintypes.HWND,)
        user32.IsWindowVisible.restype = wintypes.BOOL
        user32.SetWindowPos.argtypes = (
            wintypes.HWND,
            wintypes.HWND,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            wintypes.UINT,
        )
        user32.SetWindowPos.restype = wintypes.BOOL
        for handle in hwnds:
            if handle and user32.IsWindowVisible(handle):
                user32.SetWindowPos(
                    handle,
                    HWND_TOPMOST,
                    0,
                    0,
                    0,
                    0,
                    SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
                )
    except Exception:  # noqa: BLE001 - best effort z-order guard
        pass


def _dispatch_window_proc(hwnd, message, wparam, lparam):  # noqa: ANN001 - ctypes
    target = _active_target
    if target is not None:
        return target._wndproc(hwnd, message, wparam, lparam)
    return ctypes.windll.user32.DefWindowProcW(  # type: ignore[attr-defined]
        hwnd, message, wparam, lparam
    )


def _window_proc():
    global _shared_proc
    if _shared_proc is None:
        _shared_proc = _WNDPROC(_dispatch_window_proc)
    return _shared_proc


class _WNDCLASSEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("style", wintypes.UINT),
        ("lpfnWndProc", _WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
        ("hIconSm", wintypes.HICON),
    ]


def _clamp(value: float, low: float, high: float) -> float:
    return low if value < low else (high if value > high else value)


def _colorref(rgb: Tuple[int, int, int]) -> int:
    red, green, blue = rgb
    return int(red) | (int(green) << 8) | (int(blue) << 16)


def _parse_text_color(text: object) -> Optional[Tuple[int, int, int]]:
    """解析 "#RRGGBB" 字色；非法输入返回 None（沿用主题默认字色）。"""

    if not isinstance(text, str):
        return None
    value = text.strip().removeprefix("#")
    if len(value) != 6:
        return None
    try:
        rgb = (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))
    except ValueError:
        return None
    return rgb


def _capsule_coverage(
    x: float, y: float, half_x: float, radius: float, border_px: int
) -> Tuple[float, float]:
    """跑道形胶囊在 (x, y) 处的外沿覆盖率和内部（描边以内）覆盖率。"""

    qx = abs(x) - half_x
    qy = abs(y)
    far = qx if qx > qy else qy
    if far > 0.0:
        signed = (qx * qx + qy * qy) ** 0.5 if qx > 0.0 and qy > 0.0 else far
        distance = signed - radius
    else:
        distance = far - radius
    outer = _clamp(0.5 - distance, 0.0, 1.0)
    inner = _clamp(0.5 - (distance + border_px), 0.0, 1.0)
    return outer, inner


def _bar_coverage(
    x: float, y: float, cx: float, half_w: float, half_h: float, radius: float
) -> float:
    """圆头柱子（以 cx、0 为中心）在 (x, y) 处的覆盖率。"""

    dx = abs(x - cx) - max(half_w - radius, 0.0)
    dy = abs(y) - max(half_h - radius, 0.0)
    if dx > radius or dy > radius:
        return 0.0
    dx = max(dx, 0.0)
    dy = max(dy, 0.0)
    distance = (dx * dx + dy * dy) ** 0.5 - radius
    return _clamp(0.5 - distance, 0.0, 1.0)


class VoiceModeToast:
    """Fire-and-forget bubble drawn at the bottom of the cursor's monitor."""

    def __init__(self, *, logger=None, duration_ms: int = _TOAST_DURATION_MS) -> None:
        self._logger = logger
        self._duration_ms = max(200, int(duration_ms))
        self._lock = threading.RLock()
        self._thread: Optional[threading.Thread] = None
        self._thread_id = 0
        self._ready_event = threading.Event()
        self._pending: Optional[Tuple[str, dict, int, int]] = None
        # 音量膠囊的狀態：樣式（調色板 + 上移像素 + 標籤）、每根柱子的音量、是否可見。
        self._level_style: Optional[Tuple[dict, int, str]] = None
        self._level_values: Tuple[float, ...] = ()
        self._level_visible = False
        self._toast_visible = False
        self._last_toast_args: Optional[Tuple[str, dict, int]] = None
        # 角落圓形倒數計時器狀態（與錄音膠囊同步顯示與隱藏）。
        self._countdown_total: float = 0.0
        self._countdown_started_at: float = 0.0
        self._countdown_palette: Optional[dict] = None
        self._countdown_is_light: bool = False
        self._countdown_visible = False
        self._hwnd = None
        self._countdown_hwnd = None
        self._stopped = False
        self._failed = False

    def show(
        self,
        text: str,
        theme: str = "dark",
        offset: int = 0,
        text_color: str = "",
        duration_ms: Optional[int] = None,
    ) -> None:
        """Request one bubble; never blocks and never raises.

        ``offset`` 是相对默认贴底位置的额外上移像素，由设置页的「调整位置」
        写入配置；负值按 0 处理。``text_color`` 是当前语音键徽章的 "#RRGGBB"
        颜色：只换字色，底色和描边仍按深浅主题。``duration_ms`` 可覆蓋預設
        自動隱藏時長（例如語音修正待命常駐提示）。
        """

        if sys.platform != "win32":
            return
        label = str(text or "").strip()
        if not label:
            return
        palette = dict(
            _TOAST_THEMES.get(
                str(theme or "dark").strip().lower(), _TOAST_THEMES["dark"]
            )
        )
        override = _parse_text_color(text_color)
        if override is not None:
            palette["text"] = override
        try:
            offset_px = max(0, int(offset))
        except (TypeError, ValueError):
            offset_px = 0
        try:
            resolved_duration = (
                self._duration_ms
                if duration_ms is None
                else max(200, int(duration_ms))
            )
        except (TypeError, ValueError):
            resolved_duration = self._duration_ms
        with self._lock:
            if self._stopped or self._failed:
                return
            if not self._ensure_thread_locked():
                return
            self._pending = (label, palette, offset_px, resolved_duration)
            thread_id = self._thread_id
        if thread_id:
            try:
                user32 = ctypes.windll.user32  # type: ignore[attr-defined]
                user32.PostThreadMessageW.argtypes = (
                    wintypes.DWORD,
                    wintypes.UINT,
                    wintypes.WPARAM,
                    wintypes.LPARAM,
                )
                user32.PostThreadMessageW.restype = wintypes.BOOL
                user32.PostThreadMessageW(thread_id, WM_TOAST_SHOW, 0, 0)
            except Exception:  # noqa: BLE001 - the bubble is best effort
                pass

    def hide(self) -> None:
        """收起提示氣泡，不等自動隱藏定時器。

        外掛程式（Vokie）接下語音工作階段、自己的輸入框真正彈出時呼叫：放開後用戶
        手快再按一次，常駐置頂的提示氣泡就會壓在外掛程式自己的輸入框上。
        """

        if sys.platform != "win32":
            return
        with self._lock:
            if self._stopped or self._failed:
                return
            thread_id = self._thread_id
            self._pending = None
        if not thread_id:
            return
        try:
            user32 = ctypes.windll.user32  # type: ignore[attr-defined]
            user32.PostThreadMessageW.argtypes = (
                wintypes.DWORD,
                wintypes.UINT,
                wintypes.WPARAM,
                wintypes.LPARAM,
            )
            user32.PostThreadMessageW.restype = wintypes.BOOL
            user32.PostThreadMessageW(thread_id, WM_TOAST_HIDE, 0, 0)
        except Exception:  # noqa: BLE001 - the bubble is best effort
            pass

    def show_level(
        self,
        theme: str = "dark",
        offset: int = 0,
        label: str = "",
        countdown_seconds: float = 0.0,
    ) -> bool:
        """開始錄音：在和模式提示氣泡相同的位置彈出音量膠囊（不帶自動隱藏）。

        ``offset`` 與模式提示氣泡共用同一份設定，位置完全對齊。``label`` 為選用的
        簡短輸出語種徽章（如「繁中」「EN」「日本語」），顯示在波形左側。
        ``countdown_seconds`` > 0 時，同時於螢幕角落顯示半徑等於氣泡高度（直徑兩倍）的
        逆時針讀秒圓環。返回 False 表示膠囊沒能顯示，True 表示顯示消息已投遞。
        """

        if sys.platform != "win32":
            return False
        theme_key = str(theme or "dark").strip().lower()
        palette = _TOAST_THEMES.get(theme_key, _TOAST_THEMES["dark"])
        is_light = theme_key == "light"
        try:
            offset_px = max(0, int(offset))
        except (TypeError, ValueError):
            offset_px = 0
        try:
            total_seconds = max(0.0, float(countdown_seconds))
        except (TypeError, ValueError):
            total_seconds = 0.0
        badge_text = str(label or "").strip()
        with self._lock:
            if self._stopped or self._failed:
                return False
            if not self._ensure_thread_locked():
                return False
            self._level_style = (palette, offset_px, badge_text)
            self._level_values = tuple(0.0 for _ in range(_LEVEL_BAR_COUNT))
            self._level_visible = True
            self._countdown_total = total_seconds
            self._countdown_started_at = time.monotonic() if total_seconds > 0.0 else 0.0
            self._countdown_palette = palette
            self._countdown_is_light = is_light
            self._countdown_visible = total_seconds > 0.0
            thread_id = self._thread_id
        return self._post_message(thread_id, WM_LEVEL_SHOW)

    def update_level(self, levels) -> None:
        """录音中每根柱子的电平（0~1，从左到右）。变化太小就跳过。"""

        if sys.platform != "win32":
            return
        try:
            values = tuple(_clamp(float(value), 0.0, 1.0) for value in levels)
        except (TypeError, ValueError):
            return
        if not values:
            return
        with self._lock:
            if not self._level_visible or self._stopped or self._failed:
                return
            previous = self._level_values
            if len(previous) == len(values) and all(
                abs(new - old) < 0.02 for new, old in zip(values, previous)
            ):
                return
            self._level_values = values
            thread_id = self._thread_id
        self._post_message(thread_id, WM_LEVEL_UPDATE)

    def hide_level(self) -> None:
        """松手：立刻收掉电平胶囊與角落倒數圓環。"""

        if sys.platform != "win32":
            return
        with self._lock:
            if not self._level_visible and not self._countdown_visible:
                return
            self._level_visible = False
            self._level_values = ()
            self._countdown_visible = False
            self._countdown_total = 0.0
            self._countdown_started_at = 0.0
            thread_id = self._thread_id
        self._post_message(thread_id, WM_LEVEL_HIDE)

    @staticmethod
    def _post_message(thread_id: int, message: int) -> bool:
        if not thread_id:
            return False
        try:
            user32 = ctypes.windll.user32  # type: ignore[attr-defined]
            user32.PostThreadMessageW.argtypes = (
                wintypes.DWORD,
                wintypes.UINT,
                wintypes.WPARAM,
                wintypes.LPARAM,
            )
            user32.PostThreadMessageW.restype = wintypes.BOOL
            return bool(user32.PostThreadMessageW(thread_id, message, 0, 0))
        except Exception:  # noqa: BLE001 - the capsule is best effort
            return False

    def stop(self) -> None:
        """Tear the pump down; safe to call more than once or before show()."""
        with self._lock:
            self._stopped = True
            self._pending = None
            thread = self._thread
            thread_id = self._thread_id
        if thread is None:
            return
        if sys.platform == "win32" and thread_id:
            try:
                user32 = ctypes.windll.user32  # type: ignore[attr-defined]
                user32.PostThreadMessageW.argtypes = (
                    wintypes.DWORD,
                    wintypes.UINT,
                    wintypes.WPARAM,
                    wintypes.LPARAM,
                )
                user32.PostThreadMessageW.restype = wintypes.BOOL
                user32.PostThreadMessageW(thread_id, WM_QUIT, 0, 0)
            except Exception:  # noqa: BLE001 - shutdown must not raise
                pass
        thread.join(timeout=1.5)
        with self._lock:
            self._thread = None
            self._thread_id = 0

    def _ensure_thread_locked(self) -> bool:
        if self._thread is not None and self._thread.is_alive():
            return True
        try:
            self._ready_event.clear()
            self._thread_id = 0
            thread = threading.Thread(
                target=self._run,
                name="remote-mic-voice-mode-toast",
                daemon=True,
            )
            self._thread = thread
            thread.start()
        except BaseException as exc:  # noqa: BLE001 - never break voice input
            self._failed = True
            self._thread = None
            self._warn("voice mode toast thread failed to start", exc)
            return False
        return True

    def _warn(self, message: str, exc: Optional[BaseException] = None) -> None:
        if self._logger is None:
            return
        try:
            if exc is None:
                self._logger.warning("%s", message)
            else:
                self._logger.warning(
                    "%s: error_type=%s", message, type(exc).__name__
                )
        except Exception:  # noqa: BLE001 - logging must not raise
            pass

    def _run(self) -> None:
        global _active_target, _active_toast_hwnd, _active_countdown_hwnd
        hwnd = None
        countdown_hwnd = None
        try:
            user32, _gdi32, kernel32 = self._bind_win32()
            proc = _window_proc()
            wnd_class = _WNDCLASSEXW()
            wnd_class.cbSize = ctypes.sizeof(_WNDCLASSEXW)
            wnd_class.style = CS_VREDRAW | CS_HREDRAW
            wnd_class.lpfnWndProc = proc
            wnd_class.hInstance = kernel32.GetModuleHandleW(None)
            wnd_class.lpszClassName = _TOAST_CLASS_NAME
            user32.RegisterClassExW(ctypes.byref(wnd_class))
            # 類可能已經被同處理程式的其它實例註冊過，這時繼續建視窗即可；
            # 消息由共享 trampoline 轉發到目前實例。
            _active_target = self
            ex_style = (
                WS_EX_LAYERED
                | WS_EX_TOOLWINDOW
                | WS_EX_TOPMOST
                | WS_EX_TRANSPARENT
                | WS_EX_NOACTIVATE
            )
            hwnd = user32.CreateWindowExW(
                ex_style,
                _TOAST_CLASS_NAME,
                "MoteDeck voice mode",
                WS_POPUP,
                0,
                0,
                0,
                0,
                None,
                None,
                wnd_class.hInstance,
                None,
            )
            if not hwnd:
                self._warn("voice mode toast window creation failed")
                with self._lock:
                    self._failed = True
                return
            countdown_hwnd = user32.CreateWindowExW(
                ex_style,
                _TOAST_CLASS_NAME,
                "MoteDeck voice countdown",
                WS_POPUP,
                0,
                0,
                0,
                0,
                None,
                None,
                wnd_class.hInstance,
                None,
            )
            self._hwnd = hwnd
            self._countdown_hwnd = countdown_hwnd
            _active_toast_hwnd = int(hwnd)
            _active_countdown_hwnd = int(countdown_hwnd) if countdown_hwnd else 0
            # 先讓消息隊列存在，再公布執行緒號；否則 show() 投遞的消息會丟。
            probe = wintypes.MSG()
            user32.PeekMessageW(ctypes.byref(probe), None, 0, 0, PM_NOREMOVE)
            with self._lock:
                self._thread_id = int(kernel32.GetCurrentThreadId())
                pending = self._pending
                self._pending = None
                initial_level = (
                    (self._level_style, self._level_values)
                    if self._level_visible and self._level_style is not None
                    else None
                )
            self._ready_event.set()
            if pending is not None:
                self._draw(hwnd, pending[0], pending[1], pending[2], pending[3])
            elif initial_level is not None:
                style, values = initial_level
                label = style[2] if len(style) > 2 else ""
                self._draw_level(hwnd, style[0], style[1], values, label)
                self._start_or_update_countdown(countdown_hwnd)

            message = wintypes.MSG()
            while True:
                result = user32.GetMessageW(ctypes.byref(message), None, 0, 0)
                if result <= 0:
                    break
                if message.message == WM_TOAST_SHOW:
                    with self._lock:
                        pending = self._pending
                        self._pending = None
                        level_active = self._level_visible
                    if not level_active:
                        self._hide_countdown(countdown_hwnd)
                    if pending is not None:
                        self._draw(
                            hwnd, pending[0], pending[1], pending[2], pending[3]
                        )
                    continue
                if message.message == WM_TOAST_HIDE:
                    self._hide(hwnd)
                    with self._lock:
                        level_active = self._level_visible
                    if not level_active:
                        self._hide_countdown(countdown_hwnd)
                    continue
                if message.message == WM_LEVEL_SHOW:
                    with self._lock:
                        style = self._level_style
                        values = self._level_values
                    if style is not None:
                        label = style[2] if len(style) > 2 else ""
                        self._draw_level(hwnd, style[0], style[1], values, label)
                    self._start_or_update_countdown(countdown_hwnd)
                    continue
                if message.message == WM_LEVEL_UPDATE:
                    with self._lock:
                        style = self._level_style
                        values = self._level_values
                    if style is not None:
                        label = style[2] if len(style) > 2 else ""
                        self._draw_level(hwnd, style[0], style[1], values, label)
                    continue
                if message.message == WM_LEVEL_HIDE:
                    self._hide(hwnd)
                    self._hide_countdown(countdown_hwnd)
                    continue
                if message.message == WM_SUBTITLE_MOVED:
                    with self._lock:
                        level_vis = self._level_visible
                        style = self._level_style
                        values = self._level_values
                        toast_vis = self._toast_visible
                        toast_args = self._last_toast_args
                    if level_vis and style is not None:
                        label = style[2] if len(style) > 2 else ""
                        self._draw_level(hwnd, style[0], style[1], values, label)
                    elif toast_vis and toast_args is not None:
                        self._draw(
                            hwnd,
                            toast_args[0],
                            toast_args[1],
                            toast_args[2],
                            reset_timer=False,
                        )
                    continue
                if message.message == WM_TIMER and (
                    message.hWnd == hwnd
                    or (countdown_hwnd and message.hWnd == countdown_hwnd)
                ):
                    self._handle_timer(message.hWnd, message.wParam)
                    continue
                user32.TranslateMessage(ctypes.byref(message))
                user32.DispatchMessageW(ctypes.byref(message))
        except BaseException as exc:  # noqa: BLE001 - the bubble is best effort
            self._warn("voice mode toast pump failed", exc)
            with self._lock:
                self._failed = True
            self._ready_event.set()
        finally:
            if _active_target is self:
                _active_target = None
            if hwnd and _active_toast_hwnd == int(hwnd):
                _active_toast_hwnd = 0
            if countdown_hwnd and _active_countdown_hwnd == int(countdown_hwnd):
                _active_countdown_hwnd = 0
            self._hwnd = None
            self._countdown_hwnd = None
            if countdown_hwnd:
                try:
                    ctypes.windll.user32.DestroyWindow(countdown_hwnd)  # type: ignore[attr-defined]
                except Exception:  # noqa: BLE001 - shutdown must not raise
                    pass
            if hwnd:
                try:
                    ctypes.windll.user32.DestroyWindow(hwnd)  # type: ignore[attr-defined]
                except Exception:  # noqa: BLE001 - shutdown must not raise
                    pass

    def _wndproc(self, hwnd, message, wparam, lparam):  # noqa: ANN001 - ctypes
        try:
            if message == WM_TIMER:
                self._handle_timer(hwnd, wparam)
                return 0
        except Exception:  # noqa: BLE001 - never break the window proc
            pass
        return ctypes.windll.user32.DefWindowProcW(  # type: ignore[attr-defined]
            hwnd, message, wparam, lparam
        )

    def _handle_timer(self, hwnd, timer_id) -> None:  # noqa: ANN001 - ctypes
        """重申置頂、倒數讀秒刷新或收尾隱藏。"""

        tid = int(timer_id)
        if tid == TIMER_RAISE_ID:
            self._raise(self._hwnd or hwnd, show=False)
            if self._countdown_hwnd:
                raise_active_overlays()
            return
        if tid == TIMER_COUNTDOWN_ID:
            self._tick_countdown(self._countdown_hwnd or hwnd)
            return
        self._hide(self._hwnd or hwnd)
        with self._lock:
            self._toast_visible = False
            level_active = self._level_visible
        if not level_active:
            self._hide_countdown(self._countdown_hwnd)

    def _hide(self, hwnd) -> None:  # noqa: ANN001 - ctypes
        """停掉兩個定時器並隱藏窗口。"""

        with self._lock:
            self._toast_visible = False
        if not hwnd:
            return
        user32 = ctypes.windll.user32  # type: ignore[attr-defined]
        user32.KillTimer(hwnd, TIMER_ID)
        user32.KillTimer(hwnd, TIMER_RAISE_ID)
        user32.ShowWindow(hwnd, SW_HIDE)

    @staticmethod
    def _hide_countdown(countdown_hwnd) -> None:  # noqa: ANN001 - ctypes
        """停掉倒數計時定時器並隱藏角落倒數圓環。"""

        if not countdown_hwnd:
            return
        try:
            user32 = ctypes.windll.user32  # type: ignore[attr-defined]
            user32.KillTimer(countdown_hwnd, TIMER_COUNTDOWN_ID)
            user32.ShowWindow(countdown_hwnd, SW_HIDE)
        except Exception:  # noqa: BLE001 - cleanup is best effort
            pass

    def _start_or_update_countdown(self, countdown_hwnd) -> None:  # noqa: ANN001
        if not countdown_hwnd:
            return
        with self._lock:
            visible = self._countdown_visible
            total = self._countdown_total
        if not visible or total <= 0.0:
            self._hide_countdown(countdown_hwnd)
            return
        self._tick_countdown(countdown_hwnd)
        try:
            user32 = ctypes.windll.user32  # type: ignore[attr-defined]
            user32.SetTimer(
                countdown_hwnd, TIMER_COUNTDOWN_ID, _COUNTDOWN_TICK_MS, None
            )
        except Exception:  # noqa: BLE001 - countdown timer is best effort
            pass

    def _tick_countdown(self, countdown_hwnd) -> None:  # noqa: ANN001
        if not countdown_hwnd:
            return
        with self._lock:
            visible = self._countdown_visible
            total = self._countdown_total
            started_at = self._countdown_started_at
            palette = self._countdown_palette or _TOAST_THEMES["dark"]
            is_light = self._countdown_is_light
        if not visible or total <= 0.0:
            self._hide_countdown(countdown_hwnd)
            return
        elapsed = max(0.0, time.monotonic() - started_at)
        remaining = max(0.0, total - elapsed)
        self._draw_countdown(
            countdown_hwnd,
            palette,
            is_light=is_light,
            remaining=remaining,
            total=total,
        )
        if remaining <= 0.0:
            try:
                user32 = ctypes.windll.user32  # type: ignore[attr-defined]
                user32.KillTimer(countdown_hwnd, TIMER_COUNTDOWN_ID)
            except Exception:  # noqa: BLE001 - best effort
                pass

    @staticmethod
    def _raise(hwnd, *, show: bool = False) -> None:  # noqa: ANN001 - ctypes
        """把氣泡壓到 TOPMOST 組最前面（已可見時不重複送 SWP_SHOWWINDOW 以避免閃爍）。"""

        if not hwnd:
            return
        try:
            user32 = ctypes.windll.user32  # type: ignore[attr-defined]
            flags = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE
            if show and not user32.IsWindowVisible(hwnd):
                flags |= SWP_SHOWWINDOW
            user32.SetWindowPos(
                hwnd,
                HWND_TOPMOST,
                0,
                0,
                0,
                0,
                flags,
            )
        except Exception:  # noqa: BLE001 - raising is best effort
            pass

    def _bind_win32(self):
        user32 = ctypes.windll.user32  # type: ignore[attr-defined]
        gdi32 = ctypes.windll.gdi32  # type: ignore[attr-defined]
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        kernel32.GetCurrentThreadId.argtypes = ()
        kernel32.GetCurrentThreadId.restype = wintypes.DWORD
        kernel32.GetModuleHandleW.argtypes = (wintypes.LPCWSTR,)
        kernel32.GetModuleHandleW.restype = wintypes.HMODULE
        user32.RegisterClassExW.argtypes = (ctypes.POINTER(_WNDCLASSEXW),)
        user32.RegisterClassExW.restype = wintypes.ATOM
        user32.DefWindowProcW.argtypes = (
            wintypes.HWND,
            wintypes.UINT,
            wintypes.WPARAM,
            wintypes.LPARAM,
        )
        user32.DefWindowProcW.restype = ctypes.c_ssize_t
        user32.CreateWindowExW.argtypes = (
            wintypes.DWORD,
            wintypes.LPCWSTR,
            wintypes.LPCWSTR,
            wintypes.DWORD,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            wintypes.HWND,
            wintypes.HMENU,
            wintypes.HINSTANCE,
            wintypes.LPVOID,
        )
        user32.CreateWindowExW.restype = wintypes.HWND
        user32.DestroyWindow.argtypes = (wintypes.HWND,)
        user32.DestroyWindow.restype = wintypes.BOOL
        user32.IsWindowVisible.argtypes = (wintypes.HWND,)
        user32.IsWindowVisible.restype = wintypes.BOOL
        user32.ShowWindow.argtypes = (wintypes.HWND, ctypes.c_int)
        user32.ShowWindow.restype = wintypes.BOOL
        user32.GetMessageW.argtypes = (
            ctypes.POINTER(wintypes.MSG),
            wintypes.HWND,
            wintypes.UINT,
            wintypes.UINT,
        )
        user32.GetMessageW.restype = ctypes.c_int
        user32.PeekMessageW.argtypes = (
            ctypes.POINTER(wintypes.MSG),
            wintypes.HWND,
            wintypes.UINT,
            wintypes.UINT,
            wintypes.UINT,
        )
        user32.PeekMessageW.restype = wintypes.BOOL
        user32.TranslateMessage.argtypes = (ctypes.POINTER(wintypes.MSG),)
        user32.TranslateMessage.restype = wintypes.BOOL
        user32.DispatchMessageW.argtypes = (ctypes.POINTER(wintypes.MSG),)
        user32.DispatchMessageW.restype = ctypes.c_ssize_t
        user32.PostThreadMessageW.argtypes = (
            wintypes.DWORD,
            wintypes.UINT,
            wintypes.WPARAM,
            wintypes.LPARAM,
        )
        user32.PostThreadMessageW.restype = wintypes.BOOL
        user32.SetTimer.argtypes = (
            wintypes.HWND,
            UINT_PTR,
            wintypes.UINT,
            wintypes.LPVOID,
        )
        user32.SetTimer.restype = UINT_PTR
        user32.KillTimer.argtypes = (wintypes.HWND, UINT_PTR)
        user32.KillTimer.restype = wintypes.BOOL
        user32.GetCursorPos.argtypes = (ctypes.POINTER(wintypes.POINT),)
        user32.GetCursorPos.restype = wintypes.BOOL
        user32.MonitorFromPoint.argtypes = (wintypes.POINT, wintypes.DWORD)
        user32.MonitorFromPoint.restype = wintypes.HANDLE
        user32.GetMonitorInfoW.argtypes = (
            wintypes.HANDLE,
            ctypes.POINTER(_MONITORINFOEXW),
        )
        user32.GetMonitorInfoW.restype = wintypes.BOOL
        user32.GetDC.argtypes = (wintypes.HWND,)
        user32.GetDC.restype = wintypes.HDC
        user32.ReleaseDC.argtypes = (wintypes.HWND, wintypes.HDC)
        user32.ReleaseDC.restype = ctypes.c_int
        user32.SetWindowPos.argtypes = (
            wintypes.HWND,
            wintypes.HWND,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            wintypes.UINT,
        )
        user32.SetWindowPos.restype = wintypes.BOOL
        user32.UpdateLayeredWindow.argtypes = (
            wintypes.HWND,
            wintypes.HDC,
            ctypes.POINTER(wintypes.POINT),
            ctypes.POINTER(wintypes.SIZE),
            wintypes.HDC,
            ctypes.POINTER(wintypes.POINT),
            wintypes.DWORD,
            ctypes.POINTER(_BLENDFUNCTION),
            wintypes.DWORD,
        )
        user32.UpdateLayeredWindow.restype = wintypes.BOOL
        gdi32.CreateDCW.argtypes = (
            wintypes.LPCWSTR,
            wintypes.LPCWSTR,
            wintypes.LPCWSTR,
            wintypes.LPVOID,
        )
        gdi32.CreateDCW.restype = wintypes.HDC
        gdi32.DeleteDC.argtypes = (wintypes.HDC,)
        gdi32.DeleteDC.restype = wintypes.BOOL
        gdi32.CreateCompatibleDC.argtypes = (wintypes.HDC,)
        gdi32.CreateCompatibleDC.restype = wintypes.HDC
        gdi32.GetDeviceCaps.argtypes = (wintypes.HDC, ctypes.c_int)
        gdi32.GetDeviceCaps.restype = ctypes.c_int
        gdi32.CreateFontW.argtypes = (
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.LPCWSTR,
        )
        gdi32.CreateFontW.restype = wintypes.HANDLE
        gdi32.DeleteObject.argtypes = (wintypes.HGDIOBJ,)
        gdi32.DeleteObject.restype = wintypes.BOOL
        gdi32.SelectObject.argtypes = (wintypes.HDC, wintypes.HGDIOBJ)
        gdi32.SelectObject.restype = wintypes.HGDIOBJ
        gdi32.SetBkMode.argtypes = (wintypes.HDC, ctypes.c_int)
        gdi32.SetBkMode.restype = ctypes.c_int
        gdi32.SetTextColor.argtypes = (wintypes.HDC, wintypes.COLORREF)
        gdi32.SetTextColor.restype = wintypes.COLORREF
        gdi32.GetTextExtentPoint32W.argtypes = (
            wintypes.HDC,
            wintypes.LPCWSTR,
            ctypes.c_int,
            ctypes.POINTER(wintypes.SIZE),
        )
        gdi32.GetTextExtentPoint32W.restype = wintypes.BOOL
        # DrawTextW 由 user32 匯出（gdi32 裡沒有這個符號）。
        user32.DrawTextW.argtypes = (
            wintypes.HDC,
            wintypes.LPCWSTR,
            ctypes.c_int,
            ctypes.POINTER(wintypes.RECT),
            wintypes.UINT,
        )
        user32.DrawTextW.restype = ctypes.c_int
        gdi32.CreateDIBSection.argtypes = (
            wintypes.HDC,
            ctypes.POINTER(_BITMAPINFOHEADER),
            wintypes.UINT,
            ctypes.POINTER(wintypes.LPVOID),
            wintypes.HANDLE,
            wintypes.DWORD,
        )
        gdi32.CreateDIBSection.restype = wintypes.HBITMAP
        return user32, gdi32, kernel32

    def _monitor_for_cursor(self, user32):
        point = wintypes.POINT(0, 0)
        user32.GetCursorPos(ctypes.byref(point))
        monitor = user32.MonitorFromPoint(
            point, MONITOR_DEFAULTTONEAREST
        )
        info = _MONITORINFOEXW()
        info.cbSize = ctypes.sizeof(_MONITORINFOEXW)
        if not monitor or not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
            return None, None
        return monitor, info

    def _draw(
        self,
        hwnd,
        text: str,
        palette: dict,
        offset: int = 0,
        duration_ms: Optional[int] = None,
        *,
        reset_timer: bool = True,
    ) -> None:
        user32, gdi32, _ = self._bind_win32()
        monitor, info = self._monitor_for_cursor(user32)
        if info is None:
            return
        work = info.rcWork
        work_width = max(1, int(work.right) - int(work.left))

        monitor_dc = None
        if info.szDevice:
            monitor_dc = gdi32.CreateDCW(info.szDevice, None, None, None)
        owns_screen_dc = False
        if not monitor_dc:
            monitor_dc = user32.GetDC(None)
            owns_screen_dc = True
        if not monitor_dc:
            return
        font = None
        mem_dc = None
        mask_dc = None
        bitmap = None
        mask_bitmap = None
        previous_bitmap = None
        destination_dc = None
        try:
            try:
                dpi = int(gdi32.GetDeviceCaps(monitor_dc, LOGPIXELSY)) or 96
            except Exception:  # noqa: BLE001 - fall back to 96 dpi
                dpi = 96
            scale = _clamp(dpi / 96.0, 0.75, 4.0)
            font_px = max(13, int(round(16 * scale)))
            pad_x = max(12, int(round(16 * scale)))
            pad_y = max(7, int(round(8 * scale)))
            # rcWork 已經扣掉工作列，留一點縫即可貼近工作列，和豆包輸入法一致。
            # 設定頁的「調整位置」再按用戶拖曳的像素把提示氣泡整體往上挪。
            bottom_margin = max(6, int(round(10 * scale))) + int(
                round(max(0, offset) * scale)
            )
            border_px = max(1, int(round(scale)))

            font = gdi32.CreateFontW(
                -font_px,
                0,
                0,
                0,
                FW_SEMIBOLD,
                0,
                0,
                0,
                DEFAULT_CHARSET,
                OUT_TT_PRECIS,
                CLIP_DEFAULT_PRECIS,
                ANTIALIASED_QUALITY,
                DEFAULT_PITCH_AND_FAMILY,
                _FONT_FACE_PRIMARY,
            )
            previous_font = gdi32.SelectObject(monitor_dc, font)
            extent = wintypes.SIZE(0, 0)
            gdi32.GetTextExtentPoint32W(
                monitor_dc, text, len(text), ctypes.byref(extent)
            )
            gdi32.SelectObject(monitor_dc, previous_font)
            text_width = max(1, int(extent.cx))

            width = max(
                int(96 * scale),
                text_width + 2 * pad_x,
            )
            width = min(width, max(1, work_width - int(80 * scale)))
            width = max(width, text_width + 2 * border_px + 2)
            height = font_px + 2 * pad_y
            pos_x = int(work.left) + (work_width - width) // 2
            pos_y = _dodge_subtitle_y(
                pos_x,
                int(work.bottom) - height - bottom_margin,
                width,
                height,
                work,
                scale,
            )
            position = wintypes.POINT(pos_x, pos_y)

            mask_dc = gdi32.CreateCompatibleDC(monitor_dc)
            mask_bitmap, mask_bits = self._create_dib(gdi32, mask_dc, width, height)
            if mask_bitmap is None:
                return
            previous_mask = gdi32.SelectObject(mask_dc, mask_bitmap)
            previous_mask_font = gdi32.SelectObject(mask_dc, font)
            gdi32.SetBkMode(mask_dc, TRANSPARENT_BKMODE)
            gdi32.SetTextColor(mask_dc, 0x00FFFFFF)
            text_rect = wintypes.RECT(0, 0, width, height)
            user32.DrawTextW(
                mask_dc,
                text,
                len(text),
                ctypes.byref(text_rect),
                DT_CENTER
                | DT_VCENTER
                | DT_SINGLELINE
                | DT_NOPREFIX
                | DT_END_ELLIPSIS,
            )
            mask_bytes = ctypes.string_at(mask_bits, width * height * 4)
            gdi32.SelectObject(mask_dc, previous_mask_font)
            gdi32.SelectObject(mask_dc, previous_mask)

            # DT_VCENTER 對齊的是字型行高，不是字形墨跡；中文字形的墨跡中心
            # 比行高中線略低（175% 縮放下低 1~2px），提示氣泡看上去上留白偏多。
            # 合成時把蒙版上移這段差值，文字的視覺中心才落在膠囊中線上。
            mask_offset = self._ink_vertical_offset(width, height, mask_bytes)
            pixels = self._compose_pixels(
                width,
                height,
                mask_bytes,
                palette,
                border_px,
                mask_offset,
            )

            mem_dc = gdi32.CreateCompatibleDC(monitor_dc)
            bitmap, bits = self._create_dib(gdi32, mem_dc, width, height)
            if bitmap is None:
                return
            ctypes.memmove(bits, bytes(pixels), len(pixels))
            previous_bitmap = gdi32.SelectObject(mem_dc, bitmap)
            size = wintypes.SIZE(width, height)
            source_origin = wintypes.POINT(0, 0)
            blend = _BLENDFUNCTION(AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)
            destination_dc = user32.GetDC(None)
            if not user32.UpdateLayeredWindow(
                hwnd,
                destination_dc or None,
                ctypes.byref(position),
                ctypes.byref(size),
                mem_dc,
                ctypes.byref(source_origin),
                0,
                ctypes.byref(blend),
                ULW_ALPHA,
            ):
                self._warn("voice mode toast UpdateLayeredWindow failed")
                return
            self._raise(hwnd, show=True)
            with self._lock:
                self._toast_visible = True
                self._last_toast_args = (text, palette, offset)
            # 提示氣泡可見期間持續重申置頂（防止被輸入法候選提示氣泡蓋住），到點再隱藏。
            user32.SetTimer(hwnd, TIMER_RAISE_ID, _TOAST_RAISE_INTERVAL_MS, None)
            if reset_timer:
                resolved_duration = (
                    self._duration_ms
                    if duration_ms is None
                    else max(200, int(duration_ms))
                )
                user32.SetTimer(hwnd, TIMER_ID, resolved_duration, None)
        finally:
            if destination_dc:
                try:
                    user32.ReleaseDC(None, destination_dc)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass
            if mem_dc and bitmap:
                try:
                    gdi32.SelectObject(mem_dc, previous_bitmap)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass
            if mask_dc and mask_bitmap:
                try:
                    gdi32.DeleteObject(mask_bitmap)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass
            if bitmap:
                try:
                    gdi32.DeleteObject(bitmap)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass
            for dc in (mem_dc, mask_dc):
                if dc:
                    try:
                        gdi32.DeleteDC(dc)
                    except Exception:  # noqa: BLE001 - cleanup is best effort
                        pass
            if font:
                try:
                    gdi32.DeleteObject(font)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass
            if monitor_dc:
                try:
                    if owns_screen_dc:
                        user32.ReleaseDC(None, monitor_dc)
                    else:
                        gdi32.DeleteDC(monitor_dc)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass

    def _draw_level(
        self, hwnd, palette: dict, offset: int, levels, label: str = ""
    ) -> None:
        """画电平胶囊：位置、高度与模式气泡一致，可選在左側顯示輸出語種標籤。"""

        user32, gdi32, _ = self._bind_win32()
        monitor, info = self._monitor_for_cursor(user32)
        if info is None:
            return
        work = info.rcWork
        work_width = max(1, int(work.right) - int(work.left))

        monitor_dc = None
        if info.szDevice:
            monitor_dc = gdi32.CreateDCW(info.szDevice, None, None, None)
        owns_screen_dc = False
        if not monitor_dc:
            monitor_dc = user32.GetDC(None)
            owns_screen_dc = True
        if not monitor_dc:
            return
        mem_dc = None
        mask_dc = None
        bitmap = None
        mask_bitmap = None
        font = None
        previous_bitmap = None
        destination_dc = None
        try:
            try:
                dpi = int(gdi32.GetDeviceCaps(monitor_dc, LOGPIXELSY)) or 96
            except Exception:  # noqa: BLE001 - fall back to 96 dpi
                dpi = 96
            scale = _clamp(dpi / 96.0, 0.75, 4.0)
            font_px = max(13, int(round(16 * scale)))
            badge_font_px = max(11, int(round(13 * scale)))
            pad_y = max(7, int(round(8 * scale)))
            pad_x = max(11, int(round(14 * scale)))
            label_gap = max(6, int(round(8 * scale)))
            # 與 _draw 使用同一套貼底位置，用戶調過的上移像素也一起生效。
            bottom_margin = max(6, int(round(10 * scale))) + int(
                round(max(0, offset) * scale)
            )
            border_px = max(1, int(round(scale)))
            height = font_px + 2 * pad_y

            # 細柱子 + 各自的音量，看起來才像一段跳動的波形。
            bar_w = max(2.0, 3.0 * scale)
            gap = max(1.5, 2.5 * scale)
            count = len(levels) if levels else _LEVEL_BAR_COUNT
            total = count * bar_w + (count - 1) * gap

            badge_text = str(label or "").strip()
            text_width = 0
            if badge_text:
                font = gdi32.CreateFontW(
                    -badge_font_px,
                    0,
                    0,
                    0,
                    FW_SEMIBOLD,
                    0,
                    0,
                    0,
                    DEFAULT_CHARSET,
                    OUT_TT_PRECIS,
                    CLIP_DEFAULT_PRECIS,
                    ANTIALIASED_QUALITY,
                    DEFAULT_PITCH_AND_FAMILY,
                    _FONT_FACE_PRIMARY,
                )
                previous_font = gdi32.SelectObject(monitor_dc, font)
                extent = wintypes.SIZE(0, 0)
                gdi32.GetTextExtentPoint32W(
                    monitor_dc, badge_text, len(badge_text), ctypes.byref(extent)
                )
                gdi32.SelectObject(monitor_dc, previous_font)
                text_width = max(1, int(extent.cx))

            base_width = max(2, int(round(_LEVEL_CAPSULE_WIDTH * scale)))
            if badge_text and text_width > 0:
                needed_width = int(round(pad_x * 2 + text_width + label_gap + total))
                width = max(base_width, needed_width)
            else:
                width = base_width
            width = min(width, max(1, work_width - int(80 * scale)))
            pos_x = int(work.left) + (work_width - width) // 2
            pos_y = _dodge_subtitle_y(
                pos_x,
                int(work.bottom) - height - bottom_margin,
                width,
                height,
                work,
                scale,
            )
            position = wintypes.POINT(pos_x, pos_y)

            mask_bytes = None
            mask_offset = 0
            if badge_text and font:
                mask_dc = gdi32.CreateCompatibleDC(monitor_dc)
                mask_bitmap, mask_bits = self._create_dib(
                    gdi32, mask_dc, width, height
                )
                if mask_bitmap is not None:
                    previous_mask = gdi32.SelectObject(mask_dc, mask_bitmap)
                    previous_mask_font = gdi32.SelectObject(mask_dc, font)
                    gdi32.SetBkMode(mask_dc, TRANSPARENT_BKMODE)
                    gdi32.SetTextColor(mask_dc, 0x00FFFFFF)
                    text_rect = wintypes.RECT(
                        pad_x,
                        0,
                        min(width - pad_x, pad_x + text_width + 4),
                        height,
                    )
                    user32.DrawTextW(
                        mask_dc,
                        badge_text,
                        len(badge_text),
                        ctypes.byref(text_rect),
                        DT_LEFT
                        | DT_VCENTER
                        | DT_SINGLELINE
                        | DT_NOPREFIX
                        | DT_END_ELLIPSIS,
                    )
                    mask_bytes = ctypes.string_at(mask_bits, width * height * 4)
                    gdi32.SelectObject(mask_dc, previous_mask_font)
                    gdi32.SelectObject(mask_dc, previous_mask)
                    mask_offset = self._ink_vertical_offset(
                        width, height, mask_bytes
                    )

            usable_half = max(2.0, (height - 2 * max(3.0, 7.0 * scale)) / 2.0)
            bars = []
            if badge_text and text_width > 0:
                # 語種標籤放在左側，波形柱群置於標籤右側。
                bars_left = pad_x + text_width + label_gap
                start = (bars_left - width / 2.0) + bar_w / 2.0
            else:
                start = -total / 2.0 + bar_w / 2.0
            for index in range(count):
                level = levels[index] if index < len(levels) else 0.0
                half_h = max(0.75, usable_half * max(0.1, level))
                bars.append(
                    (
                        start + index * (bar_w + gap),
                        bar_w / 2.0,
                        half_h,
                        bar_w / 2.0,
                    )
                )
            pixels = self._compose_level_pixels(
                width,
                height,
                palette,
                border_px,
                bars,
                mask_bytes=mask_bytes,
                mask_offset=mask_offset,
            )

            mem_dc = gdi32.CreateCompatibleDC(monitor_dc)
            bitmap, bits = self._create_dib(gdi32, mem_dc, width, height)
            if bitmap is None:
                return
            ctypes.memmove(bits, bytes(pixels), len(pixels))
            previous_bitmap = gdi32.SelectObject(mem_dc, bitmap)
            size = wintypes.SIZE(width, height)
            source_origin = wintypes.POINT(0, 0)
            blend = _BLENDFUNCTION(AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)
            destination_dc = user32.GetDC(None)
            if not user32.UpdateLayeredWindow(
                hwnd,
                destination_dc or None,
                ctypes.byref(position),
                ctypes.byref(size),
                mem_dc,
                ctypes.byref(source_origin),
                0,
                ctypes.byref(blend),
                ULW_ALPHA,
            ):
                self._warn("voice level capsule UpdateLayeredWindow failed")
                return
            self._raise(hwnd, show=True)
            # 膠囊常駐到放開為止：只重申置頂，不排自動隱藏。
            user32.SetTimer(hwnd, TIMER_RAISE_ID, _TOAST_RAISE_INTERVAL_MS, None)
            user32.KillTimer(hwnd, TIMER_ID)
        finally:
            if destination_dc:
                try:
                    user32.ReleaseDC(None, destination_dc)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass
            if mem_dc and bitmap:
                try:
                    gdi32.SelectObject(mem_dc, previous_bitmap)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass
            if bitmap:
                try:
                    gdi32.DeleteObject(bitmap)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass
            if mem_dc:
                try:
                    gdi32.DeleteDC(mem_dc)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass
            if mask_bitmap:
                try:
                    gdi32.DeleteObject(mask_bitmap)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass
            if mask_dc:
                try:
                    gdi32.DeleteDC(mask_dc)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass
            if font:
                try:
                    gdi32.DeleteObject(font)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass
            if monitor_dc:
                try:
                    if owns_screen_dc:
                        user32.ReleaseDC(None, monitor_dc)
                    else:
                        gdi32.DeleteDC(monitor_dc)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass

    @staticmethod
    def _compose_level_pixels(
        width: int,
        height: int,
        palette: dict,
        border_px: int,
        bars,
        *,
        mask_bytes: Optional[bytes] = None,
        mask_offset: int = 0,
    ) -> bytearray:
        """把膠囊底色、描邊、可選語種標籤與電平柱子合成成預乘 BGRA（自底向上）。"""

        fill = palette["fill"]
        border = palette["border"]
        bar_color = palette["text"]
        radius = height / 2.0
        half_x = width / 2.0 - radius
        center_x = width / 2.0
        center_y = height / 2.0
        pixels = bytearray(width * height * 4)
        stride = width * 4
        for row in range(height):
            y = row + 0.5 - center_y
            base = (height - 1 - row) * stride
            mask_row = row + mask_offset
            mask_base = (
                (height - 1 - mask_row) * stride
                if mask_bytes is not None and 0 <= mask_row < height
                else -1
            )
            for column in range(width):
                x = column + 0.5 - center_x
                outer, inner = _capsule_coverage(x, y, half_x, radius, border_px)
                if outer <= 0.0:
                    continue
                ring = outer - inner
                coverage = 0.0
                for cx, half_w, half_h, bar_radius in bars:
                    # 先按橫向範圍粗篩，省掉絕大多數無效的逐個像素判斷。
                    if x < cx - half_w - 1.0 or x > cx + half_w + 1.0:
                        continue
                    coverage = _bar_coverage(
                        x, y, cx, half_w, half_h, bar_radius
                    )
                    if coverage > 0.0:
                        break
                if mask_base >= 0:
                    text_cov = mask_bytes[mask_base + column * 4] / 255.0  # type: ignore[index]
                    if text_cov > coverage:
                        coverage = text_cov
                covered = coverage if inner > 0.0 else 0.0
                keep = 1.0 - covered
                red = bar_color[0] * covered + (
                    fill[0] * inner + border[0] * ring
                ) * keep
                green = bar_color[1] * covered + (
                    fill[1] * inner + border[1] * ring
                ) * keep
                blue = bar_color[2] * covered + (
                    fill[2] * inner + border[2] * ring
                ) * keep
                alpha = covered + outer * keep
                offset = base + column * 4
                pixels[offset] = int(_clamp(blue + 0.5, 0.0, 255.0))
                pixels[offset + 1] = int(_clamp(green + 0.5, 0.0, 255.0))
                pixels[offset + 2] = int(_clamp(red + 0.5, 0.0, 255.0))
                pixels[offset + 3] = int(
                    _clamp(alpha * 255.0 + 0.5, 0.0, 255.0)
                )
        return pixels

    @staticmethod
    def _create_dib(gdi32, dc, width: int, height: int):
        header = _BITMAPINFOHEADER()
        header.biSize = ctypes.sizeof(_BITMAPINFOHEADER)
        header.biWidth = width
        # 正的 biHeight 表示自底向上存儲：緩衝區第 0 行是圖像最下面一行。
        header.biHeight = height
        header.biPlanes = 1
        header.biBitCount = 32
        header.biCompression = BI_RGB
        bits = wintypes.LPVOID()
        bitmap = gdi32.CreateDIBSection(
            dc, ctypes.byref(header), DIB_RGB_COLORS, ctypes.byref(bits), None, 0
        )
        if not bitmap or not bits.value:
            if bitmap:
                gdi32.DeleteObject(bitmap)
            return None, None
        return bitmap, bits.value

    @staticmethod
    def _ink_vertical_offset(
        width: int,
        height: int,
        mask: bytes,
        threshold: int = 16,
    ) -> int:
        """Return how many pixels the mask ink has to move up to look centered."""

        first = None
        last = None
        for row in range(height):
            # 蒙版自底向上，視覺第 row 行在緩衝區的倒數第 row 行。
            base = (height - 1 - row) * width * 4
            for column in range(width):
                if mask[base + column * 4] > threshold:
                    if first is None:
                        first = row
                    last = row
                    break
        if first is None:
            return 0
        ink_center = (first + last + 1) / 2.0
        return int(round(ink_center - height / 2.0))

    @staticmethod
    def _compose_pixels(
        width: int,
        height: int,
        mask: bytes,
        palette: dict,
        border_px: int,
        mask_offset: int = 0,
    ) -> bytearray:
        """Composite fill + border + text into premultiplied BGRA, bottom-up."""

        fill = palette["fill"]
        border = palette["border"]
        text_color = palette["text"]
        radius = height / 2.0
        half_x = width / 2.0 - radius
        center_x = width / 2.0
        center_y = height / 2.0
        pixels = bytearray(width * height * 4)
        stride = width * 4
        for row in range(height):
            y = row + 0.5 - center_y
            # DIB 自底向上：圖像第 row 行存放在緩衝區的倒數第 row 行。
            base = (height - 1 - row) * stride
            for column in range(width):
                x = column + 0.5 - center_x
                qx = abs(x) - half_x
                qy = abs(y)
                far = qx if qx > qy else qy
                if far > 0.0:
                    signed = (qx * qx + qy * qy) ** 0.5 if qx > 0.0 and qy > 0.0 else far
                    distance = signed - radius
                else:
                    distance = far - radius
                outer = _clamp(0.5 - distance, 0.0, 1.0)
                if outer <= 0.0:
                    continue
                inner = _clamp(0.5 - (distance + border_px), 0.0, 1.0)
                ring = outer - inner
                alpha = _clamp(inner + ring, 0.0, 1.0)
                blue = fill[2] * inner + border[2] * ring
                green = fill[1] * inner + border[1] * ring
                red = fill[0] * inner + border[0] * ring
                premultiplied = alpha
                # 蒙版 DIB 也是自底向上：第 row 行對應緩衝區的倒數第 row 行。
                # mask_offset > 0 表示把文字整體上移（由 _ink_vertical_offset 得出）。
                mask_row = height - 1 - row - mask_offset
                coverage = (
                    mask[(mask_row * width + column) * 4] / 255.0
                    if 0 <= mask_row < height
                    else 0.0
                )
                if coverage > 0.0 and inner > 0.0:
                    text_alpha = coverage * inner
                    keep = 1.0 - text_alpha
                    alpha = _clamp(
                        text_alpha + premultiplied * keep, 0.0, 1.0
                    )
                    blue = text_color[2] * text_alpha + blue * keep
                    green = text_color[1] * text_alpha + green * keep
                    red = text_color[0] * text_alpha + red * keep
                    premultiplied = alpha
                offset = base + column * 4
                # 已經是預乘結果：每個通道天然 <= alpha*255，只需四捨五入夾到 0..255。
                pixels[offset] = int(_clamp(blue + 0.5, 0.0, 255.0))
                pixels[offset + 1] = int(_clamp(green + 0.5, 0.0, 255.0))
                pixels[offset + 2] = int(_clamp(red + 0.5, 0.0, 255.0))
                pixels[offset + 3] = int(
                    _clamp(premultiplied * 255.0 + 0.5, 0.0, 255.0)
                )
        return pixels

    def _draw_countdown(
        self,
        countdown_hwnd,
        palette: dict,
        *,
        is_light: bool,
        remaining: float,
        total: float,
    ) -> None:
        """在滑鼠所在螢幕右下角繪製圓形倒數讀秒計時器（半徑等於氣泡高度、直徑兩倍）。"""

        user32, gdi32, _ = self._bind_win32()
        _monitor, info = self._monitor_for_cursor(user32)
        if info is None:
            return
        work = info.rcWork

        monitor_dc = None
        if info.szDevice:
            monitor_dc = gdi32.CreateDCW(info.szDevice, None, None, None)
        owns_screen_dc = False
        if not monitor_dc:
            monitor_dc = user32.GetDC(None)
            owns_screen_dc = True
        if not monitor_dc:
            return

        font = None
        mem_dc = None
        mask_dc = None
        bitmap = None
        mask_bitmap = None
        previous_bitmap = None
        destination_dc = None
        try:
            try:
                dpi = int(gdi32.GetDeviceCaps(monitor_dc, LOGPIXELSY)) or 96
            except Exception:  # noqa: BLE001 - fall back to 96 dpi
                dpi = 96
            scale = _clamp(dpi / 96.0, 0.75, 4.0)
            # 與氣泡高度公式完全一致：半徑 = 氣泡高度，圓直徑 = 氣泡高度的兩倍。
            bubble_font_px = max(13, int(round(16 * scale)))
            bubble_pad_y = max(7, int(round(8 * scale)))
            bubble_height = bubble_font_px + 2 * bubble_pad_y
            radius = float(bubble_height)
            diameter = bubble_height * 2
            size = diameter + 4  # 四周預留 2px 抗鋸齒邊距
            border_px = max(1.0, float(round(scale)))
            stroke_w = max(3.5, round(4.5 * scale))

            corner_margin = max(14, int(round(20 * scale)))
            pos_x = int(work.right) - size - corner_margin
            pos_y = int(work.bottom) - size - corner_margin
            position = wintypes.POINT(pos_x, pos_y)

            fraction = _clamp(remaining / total, 0.0, 1.0) if total > 0.0 else 0.0
            display_seconds = max(0, int(math.ceil(remaining)))
            text = str(display_seconds)

            ring_outer_r = radius - border_px - max(1.5, 0.05 * radius)
            ring_inner_r = max(4.0, ring_outer_r - stroke_w)
            inner_d = 2.0 * ring_inner_r
            # 依數字位數調整字級，避免三位數（如 120 / 300 / 600）貼到進度圈。
            if len(text) >= 3:
                num_font_px = max(12, int(round(inner_d * 0.42)))
            else:
                num_font_px = max(14, int(round(inner_d * 0.56)))

            font = gdi32.CreateFontW(
                -num_font_px,
                0,
                0,
                0,
                FW_BOLD,
                0,
                0,
                0,
                DEFAULT_CHARSET,
                OUT_TT_PRECIS,
                CLIP_DEFAULT_PRECIS,
                ANTIALIASED_QUALITY,
                DEFAULT_PITCH_AND_FAMILY,
                _FONT_FACE_PRIMARY,
            )
            if font:
                previous_font = gdi32.SelectObject(monitor_dc, font)
                extent = wintypes.SIZE(0, 0)
                gdi32.GetTextExtentPoint32W(
                    monitor_dc, text, len(text), ctypes.byref(extent)
                )
                gdi32.SelectObject(monitor_dc, previous_font)
                max_text_w = max(8.0, inner_d * 0.82)
                if extent.cx > max_text_w and extent.cx > 0:
                    shrunk = max(
                        10, int(round(num_font_px * (max_text_w / float(extent.cx))))
                    )
                    gdi32.DeleteObject(font)
                    font = gdi32.CreateFontW(
                        -shrunk,
                        0,
                        0,
                        0,
                        FW_BOLD,
                        0,
                        0,
                        0,
                        DEFAULT_CHARSET,
                        OUT_TT_PRECIS,
                        CLIP_DEFAULT_PRECIS,
                        ANTIALIASED_QUALITY,
                        DEFAULT_PITCH_AND_FAMILY,
                        _FONT_FACE_PRIMARY,
                    )

            mask_bytes = None
            mask_offset = 0
            if font:
                mask_dc = gdi32.CreateCompatibleDC(monitor_dc)
                mask_bitmap, mask_bits = self._create_dib(gdi32, mask_dc, size, size)
                if mask_bitmap is not None:
                    previous_mask = gdi32.SelectObject(mask_dc, mask_bitmap)
                    previous_mask_font = gdi32.SelectObject(mask_dc, font)
                    gdi32.SetBkMode(mask_dc, TRANSPARENT_BKMODE)
                    gdi32.SetTextColor(mask_dc, 0x00FFFFFF)
                    text_rect = wintypes.RECT(0, 0, size, size)
                    user32.DrawTextW(
                        mask_dc,
                        text,
                        len(text),
                        ctypes.byref(text_rect),
                        DT_CENTER | DT_VCENTER | DT_SINGLELINE | DT_NOPREFIX,
                    )
                    mask_bytes = ctypes.string_at(mask_bits, size * size * 4)
                    gdi32.SelectObject(mask_dc, previous_mask_font)
                    gdi32.SelectObject(mask_dc, previous_mask)
                    mask_offset = self._ink_vertical_offset(size, size, mask_bytes)

            if remaining <= 3.0:
                arc_color = (220, 38, 38) if is_light else (239, 68, 68)
            elif remaining <= 5.0 and total > 5.0:
                arc_color = (217, 119, 6) if is_light else (245, 158, 11)
            else:
                arc_color = (124, 58, 237) if is_light else (168, 85, 247)

            pixels = self._compose_countdown_pixels(
                size,
                radius,
                border_px,
                stroke_w,
                fraction,
                palette,
                arc_color=arc_color,
                is_light=is_light,
                mask_bytes=mask_bytes,
                mask_offset=mask_offset,
            )

            mem_dc = gdi32.CreateCompatibleDC(monitor_dc)
            bitmap, bits = self._create_dib(gdi32, mem_dc, size, size)
            if bitmap is None:
                return
            ctypes.memmove(bits, bytes(pixels), len(pixels))
            previous_bitmap = gdi32.SelectObject(mem_dc, bitmap)
            win_size = wintypes.SIZE(size, size)
            source_origin = wintypes.POINT(0, 0)
            blend = _BLENDFUNCTION(AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)
            destination_dc = user32.GetDC(None)
            if not user32.UpdateLayeredWindow(
                countdown_hwnd,
                destination_dc or None,
                ctypes.byref(position),
                ctypes.byref(win_size),
                mem_dc,
                ctypes.byref(source_origin),
                0,
                ctypes.byref(blend),
                ULW_ALPHA,
            ):
                self._warn("voice countdown UpdateLayeredWindow failed")
                return
            self._raise(countdown_hwnd, show=True)
        finally:
            if destination_dc:
                try:
                    user32.ReleaseDC(None, destination_dc)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass
            if mem_dc and bitmap:
                try:
                    gdi32.SelectObject(mem_dc, previous_bitmap)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass
            if mask_bitmap:
                try:
                    gdi32.DeleteObject(mask_bitmap)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass
            if bitmap:
                try:
                    gdi32.DeleteObject(bitmap)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass
            for dc in (mem_dc, mask_dc):
                if dc:
                    try:
                        gdi32.DeleteDC(dc)
                    except Exception:  # noqa: BLE001 - cleanup is best effort
                        pass
            if font:
                try:
                    gdi32.DeleteObject(font)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass
            if monitor_dc:
                try:
                    if owns_screen_dc:
                        user32.ReleaseDC(None, monitor_dc)
                    else:
                        gdi32.DeleteDC(monitor_dc)
                except Exception:  # noqa: BLE001 - cleanup is best effort
                    pass

    @staticmethod
    def _compose_countdown_pixels(
        size: int,
        radius: float,
        border_px: float,
        stroke_w: float,
        fraction: float,
        palette: dict,
        *,
        arc_color: Tuple[int, int, int],
        is_light: bool = False,
        mask_bytes: Optional[bytes] = None,
        mask_offset: int = 0,
    ) -> bytes:
        """合成圓形倒數讀秒計時器的預乘 BGRA 圖像（自底向上 DIB）。

        外圈進度弧自滿圓 360° 開始，隨剩餘比例縮小而**逆時針**退縮至 12 點鐘方向。
        """

        fill = palette["fill"]
        border = palette["border"]
        text_color = palette["text"]
        fill_alpha = 0.94 if is_light else 0.90
        rim_alpha = 0.82 if is_light else 0.58
        track_rgb = (30, 27, 46) if is_light else (255, 255, 255)
        track_alpha = 0.12 if is_light else 0.15

        ring_outer_r = radius - border_px - max(1.5, 0.05 * radius)
        ring_inner_r = max(2.0, ring_outer_r - stroke_w)
        ring_mid_r = 0.5 * (ring_outer_r + ring_inner_r)
        ring_half_w = 0.5 * (ring_outer_r - ring_inner_r)
        frac = _clamp(fraction, 0.0, 1.0)

        if _np is not None:
            center = size / 2.0
            coords = _np.arange(size, dtype=_np.float32) + 0.5 - center
            y = coords[:, None]
            x = coords[None, :]
            dist = _np.hypot(x, y)

            disc_outer = _np.clip(0.5 - (dist - radius), 0.0, 1.0)
            disc_inner = _np.clip(0.5 - (dist - (radius - border_px)), 0.0, 1.0)
            outer_border = _np.clip(disc_outer - disc_inner, 0.0, 1.0)

            track_cov = _np.clip(
                0.5 - (_np.abs(dist - ring_mid_r) - ring_half_w), 0.0, 1.0
            )
            if frac <= 0.0005:
                arc_cov = _np.zeros_like(track_cov)
            elif frac >= 0.9995:
                arc_cov = track_cov
            else:
                # 12 點鐘 = 0 rad，順時針遞增至 2π；保留 [0, sweep_rad] 弧段，
                # 當 frac 從 1→0 遞減時，活動端點逆時針縮短回 12 點鐘方向。
                cw_rad = _np.mod(_np.arctan2(x, -y), 2.0 * math.pi)
                sweep_rad = frac * (2.0 * math.pi)
                in_arc = (cw_rad <= sweep_rad).astype(_np.float32)
                cap0 = _np.clip(
                    0.5 - (_np.hypot(x, y + ring_mid_r) - ring_half_w), 0.0, 1.0
                )
                end_x = ring_mid_r * math.sin(sweep_rad)
                end_y = -ring_mid_r * math.cos(sweep_rad)
                cap1 = _np.clip(
                    0.5 - (_np.hypot(x - end_x, y - end_y) - ring_half_w),
                    0.0,
                    1.0,
                )
                arc_cov = _np.maximum(track_cov * in_arc, _np.maximum(cap0, cap1))

            a_fill = disc_inner * fill_alpha
            a_rim = outer_border * rim_alpha
            out_a = a_fill + a_rim
            out_r = fill[0] * a_fill + border[0] * a_rim
            out_g = fill[1] * a_fill + border[1] * a_rim
            out_b = fill[2] * a_fill + border[2] * a_rim

            # 疊加背景軌道環
            t_a = track_cov * track_alpha
            t_keep = 1.0 - t_a
            out_r = track_rgb[0] * t_a + out_r * t_keep
            out_g = track_rgb[1] * t_a + out_g * t_keep
            out_b = track_rgb[2] * t_a + out_b * t_keep
            out_a = t_a + out_a * t_keep

            # 疊加剩餘倒數進度弧
            c_a = arc_cov
            c_keep = 1.0 - c_a
            out_r = arc_color[0] * c_a + out_r * c_keep
            out_g = arc_color[1] * c_a + out_g * c_keep
            out_b = arc_color[2] * c_a + out_b * c_keep
            out_a = c_a + out_a * c_keep

            # 疊加中央倒數秒數文字
            if mask_bytes is not None:
                mask_arr = _np.frombuffer(mask_bytes, dtype=_np.uint8).reshape(
                    size, size, 4
                )
                # DIB 自底向上，先翻轉為由上而下再套用垂直墨跡居中位移。
                mask_td = mask_arr[::-1, :, 0].astype(_np.float32) * (1.0 / 255.0)
                if mask_offset != 0:
                    shifted = _np.zeros_like(mask_td)
                    if mask_offset > 0 and mask_offset < size:
                        shifted[: size - mask_offset, :] = mask_td[mask_offset:, :]
                    elif mask_offset < 0 and -mask_offset < size:
                        shifted[-mask_offset:, :] = mask_td[: size + mask_offset, :]
                    mask_td = shifted
                txt_a = mask_td * disc_inner
                txt_keep = 1.0 - txt_a
                out_r = text_color[0] * txt_a + out_r * txt_keep
                out_g = text_color[1] * txt_a + out_g * txt_keep
                out_b = text_color[2] * txt_a + out_b * txt_keep
                out_a = txt_a + out_a * txt_keep

            bgra = _np.empty((size, size, 4), dtype=_np.uint8)
            bgra[:, :, 0] = _np.clip(out_b + 0.5, 0.0, 255.0).astype(_np.uint8)
            bgra[:, :, 1] = _np.clip(out_g + 0.5, 0.0, 255.0).astype(_np.uint8)
            bgra[:, :, 2] = _np.clip(out_r + 0.5, 0.0, 255.0).astype(_np.uint8)
            bgra[:, :, 3] = _np.clip(out_a * 255.0 + 0.5, 0.0, 255.0).astype(
                _np.uint8
            )
            return bgra[::-1].tobytes()

        # Pure-Python fallback (if numpy is unavailable)
        center = size / 2.0
        sweep_rad = frac * (2.0 * math.pi)
        end_x = ring_mid_r * math.sin(sweep_rad)
        end_y = -ring_mid_r * math.cos(sweep_rad)
        pixels = bytearray(size * size * 4)
        stride = size * 4
        for row in range(size):
            y = row + 0.5 - center
            base = (size - 1 - row) * stride
            mask_row = row + mask_offset
            mask_base = (
                (size - 1 - mask_row) * stride
                if mask_bytes is not None and 0 <= mask_row < size
                else -1
            )
            for col in range(size):
                x = col + 0.5 - center
                dist = math.hypot(x, y)
                disc_outer = _clamp(0.5 - (dist - radius), 0.0, 1.0)
                if disc_outer <= 0.0:
                    continue
                disc_inner = _clamp(0.5 - (dist - (radius - border_px)), 0.0, 1.0)
                outer_border = _clamp(disc_outer - disc_inner, 0.0, 1.0)
                track_cov = _clamp(
                    0.5 - (abs(dist - ring_mid_r) - ring_half_w), 0.0, 1.0
                )
                if frac <= 0.0005:
                    arc_cov = 0.0
                elif frac >= 0.9995:
                    arc_cov = track_cov
                else:
                    cw_rad = math.atan2(x, -y) % (2.0 * math.pi)
                    in_arc = 1.0 if cw_rad <= sweep_rad else 0.0
                    cap0 = _clamp(
                        0.5 - (math.hypot(x, y + ring_mid_r) - ring_half_w),
                        0.0,
                        1.0,
                    )
                    cap1 = _clamp(
                        0.5 - (math.hypot(x - end_x, y - end_y) - ring_half_w),
                        0.0,
                        1.0,
                    )
                    arc_cov = max(track_cov * in_arc, cap0, cap1)
                a_fill = disc_inner * fill_alpha
                a_rim = outer_border * rim_alpha
                out_a = a_fill + a_rim
                out_r = fill[0] * a_fill + border[0] * a_rim
                out_g = fill[1] * a_fill + border[1] * a_rim
                out_b = fill[2] * a_fill + border[2] * a_rim

                t_a = track_cov * track_alpha
                t_keep = 1.0 - t_a
                out_r = track_rgb[0] * t_a + out_r * t_keep
                out_g = track_rgb[1] * t_a + out_g * t_keep
                out_b = track_rgb[2] * t_a + out_b * t_keep
                out_a = t_a + out_a * t_keep

                c_keep = 1.0 - arc_cov
                out_r = arc_color[0] * arc_cov + out_r * c_keep
                out_g = arc_color[1] * arc_cov + out_g * c_keep
                out_b = arc_color[2] * arc_cov + out_b * c_keep
                out_a = arc_cov + out_a * c_keep

                if mask_base >= 0:
                    txt_cov = mask_bytes[mask_base + col * 4] / 255.0  # type: ignore[index]
                    txt_a = txt_cov * disc_inner
                    if txt_a > 0.0:
                        txt_keep = 1.0 - txt_a
                        out_r = text_color[0] * txt_a + out_r * txt_keep
                        out_g = text_color[1] * txt_a + out_g * txt_keep
                        out_b = text_color[2] * txt_a + out_b * txt_keep
                        out_a = txt_a + out_a * txt_keep

                offset = base + col * 4
                pixels[offset] = int(_clamp(out_b + 0.5, 0.0, 255.0))
                pixels[offset + 1] = int(_clamp(out_g + 0.5, 0.0, 255.0))
                pixels[offset + 2] = int(_clamp(out_r + 0.5, 0.0, 255.0))
                pixels[offset + 3] = int(
                    _clamp(out_a * 255.0 + 0.5, 0.0, 255.0)
                )
        return bytes(pixels)
