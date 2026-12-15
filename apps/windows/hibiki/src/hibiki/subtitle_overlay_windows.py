"""TV-style floating voice subtitle overlay and active text-cursor detection (Windows).

When 「開啟字幕」 is enabled (especially when no editable text cursor is active),
spoken or translated voice output renders as large, broadcast-style captions on
the current monitor with customizable:
- Position (bottom / center / top) & vertical margin
- Font size & font family (including bundled WD-XL Lubrifont TC via FR_PRIVATE)
- Semi-transparent rounded black box backdrop (toggle + opacity)
- Drop shadow (toggle)
- Crisp circular text outline / stroke (toggle + thickness + outline color)
- Subtitle text color & auto-hide duration

Runs on its own Win32 message-pump thread using ``UpdateLayeredWindow`` with
``WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_TRANSPARENT |
WS_EX_NOACTIVATE`` so captions never steal focus or block clicks.
"""

from __future__ import annotations

import ctypes
import json
import logging
import math
import os
import re
import sys
import tempfile
import threading
import time
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from . import resources

_LOGGER = logging.getLogger(__name__)

# Trigger modes when subtitle feature is enabled
SUBTITLE_TRIGGER_AUTO_NO_CURSOR = "auto_no_cursor"
SUBTITLE_TRIGGER_ALWAYS = "always"
VALID_SUBTITLE_TRIGGER_MODES: Tuple[str, ...] = (
    SUBTITLE_TRIGGER_AUTO_NO_CURSOR,
    SUBTITLE_TRIGGER_ALWAYS,
)

# Position anchors
SUBTITLE_POSITION_BOTTOM = "bottom"
SUBTITLE_POSITION_CENTER = "center"
SUBTITLE_POSITION_TOP = "top"
VALID_SUBTITLE_POSITIONS: Tuple[str, ...] = (
    SUBTITLE_POSITION_BOTTOM,
    SUBTITLE_POSITION_CENTER,
    SUBTITLE_POSITION_TOP,
)

SUBTITLE_FONT_OPTIONS: Tuple[str, ...] = (
    "WDXL Lubrifont TC",
    "Microsoft JhengHei UI",
    "Microsoft YaHei UI",
    "Yu Gothic UI",
    "Segoe UI",
    "DFKai-SB",
)

_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


@dataclass(frozen=True)
class SubtitleStyle:
    enabled: bool = False
    trigger_mode: str = SUBTITLE_TRIGGER_AUTO_NO_CURSOR
    position: str = SUBTITLE_POSITION_BOTTOM
    margin_px: int = 56
    height_percent: int = 10
    font_size: int = 42
    font_family: str = "WDXL Lubrifont TC"
    text_color: str = "#FFFFFF"
    box_enabled: bool = True
    box_color: str = "#000000"
    box_opacity: int = 72
    shadow_enabled: bool = True
    outline_enabled: bool = True
    outline_color: str = "#000000"
    outline_width: int = 3
    duration_ms: int = 6000
    show_comparison: bool = True


def _clamp_int(value: Any, lo: int, hi: int, default: int) -> int:
    try:
        num = int(round(float(value)))
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, num))


def _normalize_hex_color(value: Any, default: str) -> str:
    if isinstance(value, str):
        cleaned = value.strip()
        if _HEX_COLOR_RE.fullmatch(cleaned):
            return cleaned.upper()
    return default.upper()


def _parse_hex_rgb(value: str, fallback: Tuple[int, int, int]) -> Tuple[int, int, int]:
    cleaned = str(value or "").strip()
    if _HEX_COLOR_RE.fullmatch(cleaned):
        return (
            int(cleaned[1:3], 16),
            int(cleaned[3:5], 16),
            int(cleaned[5:7], 16),
        )
    return fallback


def default_subtitle_settings() -> Dict[str, Any]:
    s = SubtitleStyle()
    return {
        "enabled": s.enabled,
        "trigger_mode": s.trigger_mode,
        "position": s.position,
        "margin_px": s.margin_px,
        "height_percent": s.height_percent,
        "font_size": s.font_size,
        "font_family": s.font_family,
        "text_color": s.text_color,
        "box_enabled": s.box_enabled,
        "box_color": s.box_color,
        "box_opacity": s.box_opacity,
        "shadow_enabled": s.shadow_enabled,
        "outline_enabled": s.outline_enabled,
        "outline_color": s.outline_color,
        "outline_width": s.outline_width,
        "duration_ms": s.duration_ms,
        "show_comparison": s.show_comparison,
    }


def snap_height_percent(value: Any, default: int = 10) -> int:
    """Clamp vertical screen height percentage to [0, 100] in 5% increments."""

    pct = _clamp_int(value, 0, 100, default)
    snapped = int(round(pct / 5.0) * 5)
    return max(0, min(100, snapped))


def compute_subtitle_y(
    work_top: int,
    work_bottom: int,
    box_height: int,
    height_percent: int,
    *,
    scale: float = 1.0,
) -> int:
    """Compute top-left Y from screen height ratio (0% = bottom, 50% = center, 100% = top)."""

    work_h = max(1, int(work_bottom) - int(work_top))
    edge_pad = max(12, int(round(16 * scale)))
    travel = max(0, work_h - int(box_height) - 2 * edge_pad)
    pct = snap_height_percent(height_percent)
    bottom_y = int(work_bottom) - int(box_height) - edge_pad
    y_pos = int(round(bottom_y - (pct / 100.0) * travel))
    return max(int(work_top), min(int(work_bottom) - int(box_height), y_pos))


def normalize_subtitle_settings(raw: Any) -> Dict[str, Any]:
    defaults = default_subtitle_settings()
    if not isinstance(raw, dict):
        return defaults
    trigger_mode = str(raw.get("trigger_mode", defaults["trigger_mode"])).strip().lower()
    if trigger_mode not in VALID_SUBTITLE_TRIGGER_MODES:
        trigger_mode = SUBTITLE_TRIGGER_AUTO_NO_CURSOR
    position = str(raw.get("position", defaults["position"])).strip().lower()
    if position not in VALID_SUBTITLE_POSITIONS:
        position = SUBTITLE_POSITION_BOTTOM
    if "height_percent" in raw and raw.get("height_percent") is not None:
        height_percent = snap_height_percent(raw.get("height_percent"), defaults["height_percent"])
    else:
        if position == SUBTITLE_POSITION_TOP:
            height_percent = 95
        elif position == SUBTITLE_POSITION_CENTER:
            height_percent = 50
        else:
            height_percent = defaults["height_percent"]
    font_family = str(raw.get("font_family", defaults["font_family"])).strip()
    if not font_family or len(font_family) > 80:
        font_family = defaults["font_family"]
    raw_duration = raw.get("duration_ms", defaults["duration_ms"])
    try:
        duration_ms = int(round(float(raw_duration)))
    except (TypeError, ValueError):
        duration_ms = defaults["duration_ms"]
    if duration_ms != 0:
        duration_ms = max(2000, min(30000, duration_ms))
    return {
        "enabled": bool(raw.get("enabled", defaults["enabled"])),
        "trigger_mode": trigger_mode,
        "position": position,
        "margin_px": _clamp_int(raw.get("margin_px"), 0, 400, defaults["margin_px"]),
        "height_percent": height_percent,
        "font_size": _clamp_int(raw.get("font_size"), 20, 144, defaults["font_size"]),
        "font_family": font_family,
        "text_color": _normalize_hex_color(raw.get("text_color"), defaults["text_color"]),
        "box_enabled": bool(raw.get("box_enabled", defaults["box_enabled"])),
        "box_color": _normalize_hex_color(raw.get("box_color"), defaults["box_color"]),
        "box_opacity": _clamp_int(raw.get("box_opacity"), 0, 100, defaults["box_opacity"]),
        "shadow_enabled": bool(raw.get("shadow_enabled", defaults["shadow_enabled"])),
        "outline_enabled": bool(raw.get("outline_enabled", defaults["outline_enabled"])),
        "outline_color": _normalize_hex_color(
            raw.get("outline_color"), defaults["outline_color"]
        ),
        "outline_width": _clamp_int(
            raw.get("outline_width"), 1, 8, defaults["outline_width"]
        ),
        "duration_ms": duration_ms,
        "show_comparison": bool(raw.get("show_comparison", defaults["show_comparison"])),
    }


# ---------------------------------------------------------------------------
# Volatile Session Original <-> Output Subtitle Comparison Table Store
# ---------------------------------------------------------------------------

_HISTORY_LOCK = threading.Lock()
_MAX_HISTORY_ROWS = 50


def subtitle_comparison_history_path() -> Path:
    """Return volatile per-user temp file path for recent original/output subtitle pairs."""

    user_tag = re.sub(r"[^A-Za-z0-9_-]+", "_", os.environ.get("USERNAME", "user") or "user")
    return Path(tempfile.gettempdir()) / f"hibiki_subtitle_comparison_{user_tag}.json"


def load_subtitle_comparison_history(path: Optional[Path] = None) -> List[Dict[str, str]]:
    target = path or subtitle_comparison_history_path()
    with _HISTORY_LOCK:
        try:
            raw = target.read_text(encoding="utf-8")
            data = json.loads(raw)
        except Exception:  # noqa: BLE001
            return []
    if not isinstance(data, list):
        return []
    rows: List[Dict[str, str]] = []
    for item in data[:_MAX_HISTORY_ROWS]:
        if not isinstance(item, dict):
            continue
        output_text = str(item.get("output", "") or "").strip()
        original_text = str(item.get("original", "") or "").strip() or output_text
        if not output_text:
            continue
        rows.append(
            {
                "timestamp": str(item.get("timestamp", "") or "").strip(),
                "language": str(item.get("language", "") or "").strip(),
                "original": original_text,
                "output": output_text,
            }
        )
    return rows


def record_subtitle_comparison(
    output_text: str,
    original_text: str = "",
    *,
    language: str = "",
    path: Optional[Path] = None,
) -> List[Dict[str, str]]:
    out = str(output_text or "").strip()
    if not out:
        return load_subtitle_comparison_history(path=path)
    orig = str(original_text or "").strip() or out
    entry = {
        "timestamp": time.strftime("%H:%M:%S"),
        "language": str(language or "").strip(),
        "original": orig,
        "output": out,
    }
    target = path or subtitle_comparison_history_path()
    with _HISTORY_LOCK:
        existing: List[Dict[str, str]] = []
        try:
            loaded = json.loads(target.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                existing = [r for r in loaded if isinstance(r, dict)]
        except Exception:  # noqa: BLE001
            existing = []
        updated = [entry] + existing[: _MAX_HISTORY_ROWS - 1]
        try:
            tmp = target.with_suffix(".tmp")
            tmp.write_text(json.dumps(updated, ensure_ascii=False), encoding="utf-8")
            tmp.replace(target)
        except Exception:  # noqa: BLE001
            pass
    return updated


def clear_subtitle_comparison_history(path: Optional[Path] = None) -> None:
    target = path or subtitle_comparison_history_path()
    with _HISTORY_LOCK:
        try:
            if target.exists():
                target.unlink()
        except Exception:  # noqa: BLE001
            pass


def style_from_dict(raw: Any) -> SubtitleStyle:
    d = normalize_subtitle_settings(raw)
    return SubtitleStyle(**d)


# ---------------------------------------------------------------------------
# Fast Windows Active Text-Cursor Detection
# ---------------------------------------------------------------------------

_GUI_CARETBLINKING = 0x00000001
_CLASSIC_EDIT_CLASSES = frozenset(
    {
        "edit",
        "richedit",
        "richedit20a",
        "richedit20w",
        "richedit50w",
        "richeditd2dpt",
        "scintilla",
        "consolewindowclass",
        "cascadia_hosting_window_class",
        "mintty",
    }
)


class _GUITHREADINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("hwndActive", wintypes.HWND),
        ("hwndFocus", wintypes.HWND),
        ("hwndCapture", wintypes.HWND),
        ("hwndMenuOwner", wintypes.HWND),
        ("hwndMoveSize", wintypes.HWND),
        ("hwndCaret", wintypes.HWND),
        ("rcCaret", wintypes.RECT),
    ]


def _win32_window_class(user32, hwnd) -> str:
    if not hwnd:
        return ""
    buf = ctypes.create_unicode_buffer(128)
    length = user32.GetClassNameW(hwnd, buf, len(buf))
    return buf.value[:length].strip().lower() if length > 0 else ""


def _bind_cursor_user32():
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.GetForegroundWindow.argtypes = []
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.GetGUIThreadInfo.argtypes = [wintypes.DWORD, ctypes.POINTER(_GUITHREADINFO)]
    user32.GetGUIThreadInfo.restype = wintypes.BOOL
    user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetClassNameW.restype = ctypes.c_int
    return user32


def _uia_focused_is_editable() -> Optional[bool]:
    """Ask Windows UI Automation whether the focused control accepts text input."""

    try:
        import uiautomation as auto  # type: ignore[import-not-found]
    except Exception:  # noqa: BLE001
        return None
    try:
        with auto.UIAutomationInitializerInThread(debug=False):
            ctrl = auto.GetFocusedControl()
            if ctrl is None:
                return False
            ctype = int(getattr(ctrl, "ControlType", 0) or 0)
            # 50004 = EditControl, 50030 = DocumentControl, 50003 = ComboBoxControl
            if ctype == 50004:
                try:
                    vp = ctrl.GetValuePattern()
                    if vp is not None and bool(vp.IsReadOnly):
                        return False
                except Exception:  # noqa: BLE001
                    pass
                return True
            if ctype == 50030:
                # Browsers expose the entire web page as a DocumentControl!
                # Treat DocumentControl as editable ONLY if it exposes a writable
                # ValuePattern (e.g., contentEditable/Word/Notepad) rather than a
                # read-only web page or video player tab.
                try:
                    vp = ctrl.GetValuePattern()
                    if vp is not None:
                        return not bool(vp.IsReadOnly)
                except Exception:  # noqa: BLE001
                    pass
                # Check if native Win32/WPF editor exposes IsKeyboardFocusable + TextEdit
                cls = str(getattr(ctrl, "ClassName", "") or "").lower()
                if any(tok in cls for tok in ("richedit", "word", "notepad", "_wwg")):
                    return True
                return False
            if ctype == 50003:
                try:
                    vp = ctrl.GetValuePattern()
                    if vp is not None and not bool(vp.IsReadOnly):
                        return True
                except Exception:  # noqa: BLE001
                    pass
                return False
            return False
    except Exception:  # noqa: BLE001
        return None


def has_active_text_cursor() -> bool:
    """Return True when the foreground Windows control has an active text input caret."""

    if sys.platform != "win32":
        return True
    try:
        user32 = _bind_cursor_user32()
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return False
        pid = wintypes.DWORD(0)
        tid = user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if tid:
            info = _GUITHREADINFO()
            info.cbSize = ctypes.sizeof(_GUITHREADINFO)
            if user32.GetGUIThreadInfo(tid, ctypes.byref(info)):
                if info.hwndCaret or (info.flags & _GUI_CARETBLINKING):
                    return True
                focus_cls = _win32_window_class(user32, info.hwndFocus)
                if focus_cls in _CLASSIC_EDIT_CLASSES:
                    return True
        fg_cls = _win32_window_class(user32, hwnd)
        if fg_cls in {"progman", "workerw", "shell_traywnd", "shell_secondarytraywnd"}:
            return False
        if fg_cls in _CLASSIC_EDIT_CLASSES:
            return True
    except Exception:  # noqa: BLE001
        pass

    uia_result = _uia_focused_is_editable()
    if uia_result is not None:
        return uia_result
    return False


# ---------------------------------------------------------------------------
# Vectorized Broadcast-TV Compositor (pure NumPy + BGRA premultiplied)
# ---------------------------------------------------------------------------

def _dilate_disk(alpha: np.ndarray, radius: int) -> np.ndarray:
    """Fast morphological disk dilation of a 2D float32 alpha mask [0..1]."""

    r = max(1, int(radius))
    h, w = alpha.shape
    padded = np.pad(alpha, r, mode="constant", constant_values=0.0)
    out = np.zeros_like(alpha)
    r_sq = (r + 0.35) ** 2
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r_sq:
                view = padded[r + dy : r + dy + h, r + dx : r + dx + w]
                np.maximum(out, view, out=out)
    return out


def _rounded_box_alpha(width: int, height: int, radius: float) -> np.ndarray:
    """Anti-aliased 2D SDF rounded rectangle mask [0..1] (top-down row order)."""

    rad = min(float(radius), width / 2.0, height / 2.0)
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    x = xx + 0.5 - width / 2.0
    y = yy + 0.5 - height / 2.0
    hx = width / 2.0 - rad
    hy = height / 2.0 - rad
    qx = np.abs(x) - hx
    qy = np.abs(y) - hy
    outside = np.hypot(np.maximum(qx, 0.0), np.maximum(qy, 0.0))
    inside = np.minimum(np.maximum(qx, qy), 0.0)
    dist = outside + inside - rad
    return np.clip(0.5 - dist, 0.0, 1.0)


def _over(dst_rgb: np.ndarray, dst_a: np.ndarray, src_rgb: Tuple[int, int, int], src_a: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Porter-Duff source-over compositing in premultiplied float32 space."""

    inv = 1.0 - src_a
    out_a = src_a + dst_a * inv
    out_rgb = np.empty_like(dst_rgb)
    out_rgb[:, :, 0] = src_rgb[0] * src_a + dst_rgb[:, :, 0] * inv
    out_rgb[:, :, 1] = src_rgb[1] * src_a + dst_rgb[:, :, 1] * inv
    out_rgb[:, :, 2] = src_rgb[2] * src_a + dst_rgb[:, :, 2] * inv
    return out_rgb, out_a


def compose_subtitle_pixels(
    width: int,
    height: int,
    text_mask_bgra_bottom_up: bytes,
    style: SubtitleStyle,
    *,
    scale: float = 1.0,
    original_mask_bgra_bottom_up: Optional[bytes] = None,
    divider_y: Optional[int] = None,
) -> bytes:
    """Compose optional black box + shadow + outline + (optional original row) + main text."""

    # Unpack GDI DIB (bottom-up BGRA) into top-down float32 text coverage [0..1]
    raw = np.frombuffer(text_mask_bgra_bottom_up, dtype=np.uint8).reshape((height, width, 4))
    text_cov = raw[::-1, :, 0].astype(np.float32) / 255.0
    if original_mask_bgra_bottom_up is not None:
        orig_raw = np.frombuffer(original_mask_bgra_bottom_up, dtype=np.uint8).reshape(
            (height, width, 4)
        )
        orig_cov = orig_raw[::-1, :, 0].astype(np.float32) / 255.0
        combined_cov = np.maximum(text_cov, orig_cov)
    else:
        orig_cov = None
        combined_cov = text_cov

    rgb = np.zeros((height, width, 3), dtype=np.float32)
    alpha = np.zeros((height, width), dtype=np.float32)

    # 1. Optional semi-transparent rounded black box
    if style.box_enabled and style.box_opacity > 0:
        box_rgb = _parse_hex_rgb(style.box_color, (0, 0, 0))
        box_mask = _rounded_box_alpha(width, height, radius=max(8.0, 14.0 * scale))
        box_a = box_mask * (style.box_opacity / 100.0)
        rgb, alpha = _over(rgb, alpha, box_rgb, box_a)

    # Optional subtle divider line between Original (top) and Output (bottom)
    if orig_cov is not None and divider_y is not None and 2 <= divider_y < height - 2:
        line_h = max(1, int(round(scale)))
        inset = max(16, int(round(28 * scale)))
        if width > 2 * inset:
            div_a = np.zeros((height, width), dtype=np.float32)
            div_a[divider_y : min(height, divider_y + line_h), inset : width - inset] = 0.28
            rgb, alpha = _over(rgb, alpha, (226, 232, 240), div_a)

    # 2. Optional drop shadow (offset down-right + soft spread)
    if style.shadow_enabled:
        dx = max(2, int(round(3.0 * scale)))
        dy = max(2, int(round(4.0 * scale)))
        base_for_shadow = (
            _dilate_disk(combined_cov, max(1, int(round(style.outline_width * scale))))
            if style.outline_enabled
            else combined_cov
        )
        shifted = np.zeros_like(base_for_shadow)
        if dy < height and dx < width:
            shifted[dy:, dx:] = base_for_shadow[: height - dy, : width - dx]
        shadow_a = np.clip(shifted * 0.72, 0.0, 1.0)
        rgb, alpha = _over(rgb, alpha, (0, 0, 0), shadow_a)

    # 3. Optional circular text outline / stroke
    if style.outline_enabled and style.outline_width > 0:
        outline_rgb = _parse_hex_rgb(style.outline_color, (0, 0, 0))
        outline_radius = max(1, int(round(style.outline_width * scale)))
        outline_a = _dilate_disk(combined_cov, outline_radius)
        rgb, alpha = _over(rgb, alpha, outline_rgb, outline_a)

    # 4a. Original spoken text row (soft silver-cyan tint so output stands out cleanly)
    if orig_cov is not None:
        rgb, alpha = _over(rgb, alpha, (214, 228, 255), orig_cov)

    # 4b. Main subtitle output text
    text_rgb = _parse_hex_rgb(style.text_color, (255, 255, 255))
    rgb, alpha = _over(rgb, alpha, text_rgb, text_cov)

    # Pack back into bottom-up premultiplied BGRA bytes for Win32 UpdateLayeredWindow
    out = np.empty((height, width, 4), dtype=np.uint8)
    out[:, :, 0] = np.clip(rgb[::-1, :, 2] + 0.5, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip(rgb[::-1, :, 1] + 0.5, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip(rgb[::-1, :, 0] + 0.5, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.clip(alpha[::-1] * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return out.tobytes()


# ---------------------------------------------------------------------------
# Win32 Layered Window Overlay Host
# ---------------------------------------------------------------------------

WM_APP = 0x8000
WM_SUBTITLE_SHOW = WM_APP + 11
WM_SUBTITLE_HIDE = WM_APP + 12
WM_TIMER = 0x0113
WM_QUIT = 0x0012
PM_NOREMOVE = 0x0000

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
FW_NORMAL = 400
FW_BOLD = 700
DT_CENTER = 0x00000001
DT_WORDBREAK = 0x00000010
DT_CALCRECT = 0x00000400
DT_NOPREFIX = 0x00000800
FR_PRIVATE = 0x10

TIMER_HIDE_ID = 101
TIMER_RAISE_ID = 102
UINT_PTR = ctypes.c_size_t
_SUBTITLE_CLASS_NAME = "HibikiTvSubtitleOverlay"
_ACTIVE_SUBTITLE_RECT: Optional[Tuple[int, int, int, int]] = None


def get_active_subtitle_rect() -> Optional[Tuple[int, int, int, int]]:
    """Return ``(left, top, right, bottom)`` screen rect of the visible subtitle, or None."""

    return _ACTIVE_SUBTITLE_RECT


def _set_active_subtitle_rect(rect: Optional[Tuple[int, int, int, int]]) -> None:
    global _ACTIVE_SUBTITLE_RECT
    if rect == _ACTIVE_SUBTITLE_RECT:
        return
    _ACTIVE_SUBTITLE_RECT = rect
    try:
        from . import voice_mode_toast_windows

        voice_mode_toast_windows.notify_subtitle_rect_changed()
    except Exception:
        pass


def _place_subtitle_zorder(user32, hwnd, *, show: bool) -> None:
    """Place subtitle atomically BELOW any visible voice bubble (zero flicker), or TOPMOST otherwise."""

    flags = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE
    if show:
        flags |= SWP_SHOWWINDOW
    insert_after = HWND_TOPMOST
    try:
        from . import voice_mode_toast_windows

        anchor = voice_mode_toast_windows.lowest_active_overlay_hwnd()
        if anchor:
            insert_after = anchor
    except Exception:
        pass
    user32.SetWindowPos(hwnd, insert_after, 0, 0, 0, 0, flags)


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
        ("BlendOp", ctypes.c_ubyte),
        ("BlendFlags", ctypes.c_ubyte),
        ("SourceConstantAlpha", ctypes.c_ubyte),
        ("AlphaFormat", ctypes.c_ubyte),
    ]


LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(
    LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
)


class _WNDCLASSEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HICON),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
        ("hIconSm", wintypes.HICON),
    ]


_PRIVATE_FONT_REGISTERED = False
_PRIVATE_FONT_LOCK = threading.Lock()


def _bind_win32_subtitle_apis():
    """Bind private user32/gdi32/kernel32 DLL instances with strict 64-bit safe signatures."""

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
    kernel32.GetModuleHandleW.restype = wintypes.HMODULE
    kernel32.GetCurrentThreadId.argtypes = []
    kernel32.GetCurrentThreadId.restype = wintypes.DWORD

    user32.RegisterClassExW.argtypes = [ctypes.POINTER(_WNDCLASSEXW)]
    user32.RegisterClassExW.restype = wintypes.ATOM
    user32.DefWindowProcW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
    ]
    user32.DefWindowProcW.restype = LRESULT
    user32.CreateWindowExW.argtypes = [
        wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
    ]
    user32.CreateWindowExW.restype = wintypes.HWND
    user32.DestroyWindow.argtypes = [wintypes.HWND]
    user32.DestroyWindow.restype = wintypes.BOOL
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.ShowWindow.restype = wintypes.BOOL
    user32.UpdateLayeredWindow.argtypes = [
        wintypes.HWND, wintypes.HDC, ctypes.POINTER(wintypes.POINT),
        ctypes.POINTER(wintypes.SIZE), wintypes.HDC,
        ctypes.POINTER(wintypes.POINT), wintypes.COLORREF,
        ctypes.POINTER(_BLENDFUNCTION), wintypes.DWORD,
    ]
    user32.UpdateLayeredWindow.restype = wintypes.BOOL
    user32.SetWindowPos.argtypes = [
        wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, wintypes.UINT,
    ]
    user32.SetWindowPos.restype = wintypes.BOOL
    user32.SetTimer.argtypes = [wintypes.HWND, UINT_PTR, wintypes.UINT, wintypes.LPVOID]
    user32.SetTimer.restype = UINT_PTR
    user32.KillTimer.argtypes = [wintypes.HWND, UINT_PTR]
    user32.KillTimer.restype = wintypes.BOOL
    user32.PeekMessageW.argtypes = [
        ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT
    ]
    user32.PeekMessageW.restype = wintypes.BOOL
    user32.GetMessageW.argtypes = [
        ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT
    ]
    user32.GetMessageW.restype = ctypes.c_int
    user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
    user32.TranslateMessage.restype = wintypes.BOOL
    user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
    user32.DispatchMessageW.restype = LRESULT
    user32.PostThreadMessageW.argtypes = [
        wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
    ]
    user32.PostThreadMessageW.restype = wintypes.BOOL
    user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
    user32.GetCursorPos.restype = wintypes.BOOL
    user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
    user32.MonitorFromPoint.restype = wintypes.HMONITOR
    user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(_MONITORINFOEXW)]
    user32.GetMonitorInfoW.restype = wintypes.BOOL
    user32.GetDC.argtypes = [wintypes.HWND]
    user32.GetDC.restype = wintypes.HDC
    user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    user32.ReleaseDC.restype = ctypes.c_int
    user32.DrawTextW.argtypes = [
        wintypes.HDC, wintypes.LPCWSTR, ctypes.c_int, ctypes.POINTER(wintypes.RECT), wintypes.UINT
    ]
    user32.DrawTextW.restype = ctypes.c_int

    gdi32.AddFontResourceExW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.LPVOID]
    gdi32.AddFontResourceExW.restype = ctypes.c_int
    gdi32.CreateDIBSection.argtypes = [
        wintypes.HDC, ctypes.POINTER(_BITMAPINFOHEADER), wintypes.UINT,
        ctypes.POINTER(wintypes.LPVOID), wintypes.HANDLE, wintypes.DWORD,
    ]
    gdi32.CreateDIBSection.restype = wintypes.HBITMAP
    gdi32.CreateFontW.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
        wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
        wintypes.LPCWSTR,
    ]
    gdi32.CreateFontW.restype = wintypes.HFONT
    gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
    gdi32.SelectObject.restype = wintypes.HGDIOBJ
    gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    gdi32.DeleteObject.restype = wintypes.BOOL
    gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
    gdi32.CreateCompatibleDC.restype = wintypes.HDC
    gdi32.DeleteDC.argtypes = [wintypes.HDC]
    gdi32.DeleteDC.restype = wintypes.BOOL
    gdi32.CreateDCW.argtypes = [
        wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPVOID
    ]
    gdi32.CreateDCW.restype = wintypes.HDC
    gdi32.GetDeviceCaps.argtypes = [wintypes.HDC, ctypes.c_int]
    gdi32.GetDeviceCaps.restype = ctypes.c_int
    gdi32.SetBkMode.argtypes = [wintypes.HDC, ctypes.c_int]
    gdi32.SetBkMode.restype = ctypes.c_int
    gdi32.SetTextColor.argtypes = [wintypes.HDC, wintypes.COLORREF]
    gdi32.SetTextColor.restype = wintypes.COLORREF

    return user32, gdi32, kernel32


def _ensure_private_gdi_font(gdi32) -> None:
    """Register bundled WD-XL Lubrifont TC privately in GDI so Win32 DrawTextW renders it."""

    global _PRIVATE_FONT_REGISTERED
    with _PRIVATE_FONT_LOCK:
        if _PRIVATE_FONT_REGISTERED:
            return
        font_path = resources.find_ui_font()
        if font_path is not None:
            try:
                if gdi32.AddFontResourceExW(str(font_path), FR_PRIVATE, None) > 0:
                    _PRIVATE_FONT_REGISTERED = True
            except Exception:  # noqa: BLE001
                pass


class SubtitleOverlay:
    """Thread-safe, click-through TV-style subtitle overlay window on Windows."""

    def __init__(self, *, logger: Optional[logging.Logger] = None) -> None:
        self._logger = logger or _LOGGER
        self._lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._thread_id: Optional[int] = None
        self._ready = threading.Event()
        self._closed = False
        self._pending: Optional[Tuple[str, str, SubtitleStyle]] = None
        self._wndproc = None
        self._user32 = None
        self._last_draw_ok = False

    def show(self, text: str, style: Any, *, original_text: str = "") -> bool:
        cleaned = str(text or "").strip()
        if not cleaned or sys.platform != "win32":
            return False
        orig_cleaned = str(original_text or "").strip()
        resolved = style if isinstance(style, SubtitleStyle) else style_from_dict(style)
        need_wait = False
        with self._lock:
            if self._closed:
                return False
            self._pending = (cleaned, orig_cleaned, resolved)
            need_wait = self._start_thread_locked()
            tid = self._thread_id
        # Wait OUTSIDE self._lock so _run_loop can acquire self._lock to store _thread_id!
        if need_wait:
            self._ready.wait(timeout=2.0)
            with self._lock:
                tid = self._thread_id
        if tid:
            try:
                user32 = self._user32 or _bind_win32_subtitle_apis()[0]
                return bool(user32.PostThreadMessageW(tid, WM_SUBTITLE_SHOW, 0, 0))
            except Exception as exc:  # noqa: BLE001
                self._logger.warning(
                    "subtitle overlay post show failed: error_type=%s",
                    type(exc).__name__,
                )
        return False

    def hide(self) -> None:
        if sys.platform != "win32":
            return
        with self._lock:
            self._pending = None
            tid = self._thread_id
        if tid:
            try:
                user32 = self._user32 or _bind_win32_subtitle_apis()[0]
                user32.PostThreadMessageW(tid, WM_SUBTITLE_HIDE, 0, 0)
            except Exception:  # noqa: BLE001
                pass

    def close(self) -> None:
        with self._lock:
            self._closed = True
            tid = self._thread_id
            thread = self._thread
        if tid and sys.platform == "win32":
            try:
                user32 = self._user32 or _bind_win32_subtitle_apis()[0]
                user32.PostThreadMessageW(tid, WM_QUIT, 0, 0)
            except Exception:  # noqa: BLE001
                pass
        if thread is not None and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=1.0)

    def _start_thread_locked(self) -> bool:
        """Start the Win32 overlay thread if not running. Returns True when caller must wait on _ready."""

        if self._thread is not None and self._thread.is_alive():
            return not self._ready.is_set()
        self._ready.clear()
        self._thread_id = None
        thread = threading.Thread(
            target=self._run_loop, name="hibiki-subtitle-overlay", daemon=True
        )
        self._thread = thread
        thread.start()
        return True

    def _run_loop(self) -> None:
        hwnd = None
        user32 = gdi32 = kernel32 = None
        try:
            user32, gdi32, kernel32 = _bind_win32_subtitle_apis()
            self._user32 = user32
            _ensure_private_gdi_font(gdi32)

            def wndproc(cb_hwnd, msg_id, wparam, lparam):
                if msg_id == WM_TIMER:
                    if wparam == TIMER_HIDE_ID:
                        user32.KillTimer(cb_hwnd, TIMER_HIDE_ID)
                        user32.KillTimer(cb_hwnd, TIMER_RAISE_ID)
                        user32.ShowWindow(cb_hwnd, SW_HIDE)
                        _set_active_subtitle_rect(None)
                        return 0
                    if wparam == TIMER_RAISE_ID:
                        _place_subtitle_zorder(user32, cb_hwnd, show=False)
                        return 0
                return user32.DefWindowProcW(cb_hwnd, msg_id, wparam, lparam)

            self._wndproc = WNDPROC(wndproc)
            hinstance = kernel32.GetModuleHandleW(None)
            wc = _WNDCLASSEXW()
            wc.cbSize = ctypes.sizeof(_WNDCLASSEXW)
            wc.lpfnWndProc = self._wndproc
            wc.hInstance = hinstance
            wc.lpszClassName = _SUBTITLE_CLASS_NAME
            user32.RegisterClassExW(ctypes.byref(wc))

            ex_style = (
                WS_EX_LAYERED
                | WS_EX_TOOLWINDOW
                | WS_EX_TOPMOST
                | WS_EX_TRANSPARENT
                | WS_EX_NOACTIVATE
            )
            hwnd = user32.CreateWindowExW(
                ex_style, _SUBTITLE_CLASS_NAME, "", WS_POPUP,
                0, 0, 1, 1, None, None, hinstance, None,
            )

            msg = wintypes.MSG()
            user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, PM_NOREMOVE)
            with self._lock:
                self._thread_id = int(kernel32.GetCurrentThreadId())
        except BaseException as exc:  # noqa: BLE001 - never hang caller on _ready
            self._logger.warning(
                "subtitle overlay thread init failed: error_type=%s",
                type(exc).__name__,
            )
            self._ready.set()
            return

        self._ready.set()

        try:
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == WM_SUBTITLE_SHOW:
                    with self._lock:
                        pending = self._pending
                    if pending is not None and hwnd:
                        try:
                            self._last_draw_ok = self._draw_subtitle(
                                user32, gdi32, hwnd, pending[0], pending[2],
                                original_text=pending[1],
                            )
                        except BaseException as exc:  # noqa: BLE001 - keep loop alive
                            self._last_draw_ok = False
                            self._logger.warning(
                                "subtitle overlay draw failed: error_type=%s",
                                type(exc).__name__,
                            )
                    continue
                if msg.message == WM_SUBTITLE_HIDE:
                    if hwnd:
                        user32.KillTimer(hwnd, TIMER_HIDE_ID)
                        user32.KillTimer(hwnd, TIMER_RAISE_ID)
                        user32.ShowWindow(hwnd, SW_HIDE)
                        _set_active_subtitle_rect(None)
                    continue
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        finally:
            _set_active_subtitle_rect(None)
            if hwnd and user32 is not None:
                try:
                    user32.DestroyWindow(hwnd)
                except Exception:  # noqa: BLE001
                    pass
            with self._lock:
                self._thread_id = None

    def _draw_subtitle(
        self,
        user32,
        gdi32,
        hwnd,
        text: str,
        style: SubtitleStyle,
        *,
        original_text: str = "",
    ) -> bool:
        pt = wintypes.POINT(0, 0)
        user32.GetCursorPos(ctypes.byref(pt))
        monitor = user32.MonitorFromPoint(pt, MONITOR_DEFAULTTONEAREST)
        info = _MONITORINFOEXW()
        info.cbSize = ctypes.sizeof(_MONITORINFOEXW)
        if not monitor or not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
            return False
        work = info.rcWork
        work_w = max(320, int(work.right) - int(work.left))
        work_h = max(240, int(work.bottom) - int(work.top))

        monitor_dc = gdi32.CreateDCW(info.szDevice, None, None, None) if info.szDevice else None
        owns_screen_dc = False
        if not monitor_dc:
            monitor_dc = user32.GetDC(None)
            owns_screen_dc = True
        if not monitor_dc:
            return False

        show_orig = bool(
            style.show_comparison
            and original_text
            and original_text.strip().casefold() != text.strip().casefold()
        )

        font = orig_font = mask_dc = mask_bmp = orig_mask_dc = orig_mask_bmp = mem_dc = bmp = dest_dc = None
        try:
            dpi = int(gdi32.GetDeviceCaps(monitor_dc, LOGPIXELSY)) or 96
            scale = max(0.75, min(3.5, dpi / 96.0))
            font_px = max(18, int(round(style.font_size * scale)))
            orig_font_px = max(16, min(int(round(78 * scale)), int(round(font_px * 0.56))))
            pad_x = max(20, int(round(28 * scale)))
            pad_y = max(14, int(round(16 * scale)))
            stroke_pad = max(6, int(round((style.outline_width + 4) * scale)))
            row_gap = max(12, int(round(16 * scale))) if show_orig else 0

            font_weight = (
                FW_NORMAL
                if style.font_family.strip().lower() == "wdxl lubrifont tc"
                else FW_BOLD
            )
            font = gdi32.CreateFontW(
                -font_px, 0, 0, 0, font_weight, 0, 0, 0,
                DEFAULT_CHARSET, OUT_TT_PRECIS, CLIP_DEFAULT_PRECIS,
                ANTIALIASED_QUALITY, DEFAULT_PITCH_AND_FAMILY,
                style.font_family,
            )
            max_text_w = max(240, int(round(work_w * 0.90)) - 2 * (pad_x + stroke_pad))
            calc_rect = wintypes.RECT(0, 0, max_text_w, 0)
            prev_font = gdi32.SelectObject(monitor_dc, font)
            user32.DrawTextW(
                monitor_dc, text, len(text), ctypes.byref(calc_rect),
                DT_CENTER | DT_WORDBREAK | DT_NOPREFIX | DT_CALCRECT,
            )
            gdi32.SelectObject(monitor_dc, prev_font)
            main_w = max(40, min(max_text_w, int(calc_rect.right - calc_rect.left)))
            main_h = max(font_px, min(int(work_h * 0.72), int(calc_rect.bottom - calc_rect.top)))

            orig_w = 0
            orig_h = 0
            if show_orig:
                orig_font = gdi32.CreateFontW(
                    -orig_font_px, 0, 0, 0, FW_NORMAL, 0, 0, 0,
                    DEFAULT_CHARSET, OUT_TT_PRECIS, CLIP_DEFAULT_PRECIS,
                    ANTIALIASED_QUALITY, DEFAULT_PITCH_AND_FAMILY,
                    style.font_family,
                )
                orig_rect = wintypes.RECT(0, 0, max_text_w, 0)
                prev_of = gdi32.SelectObject(monitor_dc, orig_font)
                user32.DrawTextW(
                    monitor_dc, original_text, len(original_text), ctypes.byref(orig_rect),
                    DT_CENTER | DT_WORDBREAK | DT_NOPREFIX | DT_CALCRECT,
                )
                gdi32.SelectObject(monitor_dc, prev_of)
                orig_w = max(40, min(max_text_w, int(orig_rect.right - orig_rect.left)))
                orig_h = max(
                    orig_font_px, min(int(work_h * 0.30), int(orig_rect.bottom - orig_rect.top))
                )

            text_w = max(main_w, orig_w)
            total_text_h = (orig_h + row_gap + main_h) if show_orig else main_h
            width = min(work_w - 24, text_w + 2 * (pad_x + stroke_pad))
            height = min(work_h - 24, total_text_h + 2 * (pad_y + stroke_pad))

            hdr = _BITMAPINFOHEADER()
            hdr.biSize = ctypes.sizeof(_BITMAPINFOHEADER)
            hdr.biWidth = width
            hdr.biHeight = height
            hdr.biPlanes = 1
            hdr.biBitCount = 32
            hdr.biCompression = BI_RGB

            # Render main output text mask
            mask_dc = gdi32.CreateCompatibleDC(monitor_dc)
            mask_bits = wintypes.LPVOID()
            mask_bmp = gdi32.CreateDIBSection(
                mask_dc, ctypes.byref(hdr), DIB_RGB_COLORS, ctypes.byref(mask_bits), None, 0
            )
            if not mask_bmp or not mask_bits.value:
                return False
            prev_m_bmp = gdi32.SelectObject(mask_dc, mask_bmp)
            prev_m_font = gdi32.SelectObject(mask_dc, font)
            gdi32.SetBkMode(mask_dc, TRANSPARENT_BKMODE)
            gdi32.SetTextColor(mask_dc, 0x00FFFFFF)
            main_top = (pad_y + stroke_pad + orig_h + row_gap) if show_orig else (pad_y + stroke_pad)
            draw_rect = wintypes.RECT(
                pad_x + stroke_pad,
                main_top,
                width - (pad_x + stroke_pad),
                height - (pad_y + stroke_pad),
            )
            user32.DrawTextW(
                mask_dc, text, len(text), ctypes.byref(draw_rect),
                DT_CENTER | DT_WORDBREAK | DT_NOPREFIX,
            )
            mask_bytes = ctypes.string_at(mask_bits.value, width * height * 4)
            gdi32.SelectObject(mask_dc, prev_m_font)
            gdi32.SelectObject(mask_dc, prev_m_bmp)

            # Render optional original text mask on top tier
            orig_mask_bytes: Optional[bytes] = None
            divider_y: Optional[int] = None
            if show_orig and orig_font:
                orig_mask_dc = gdi32.CreateCompatibleDC(monitor_dc)
                orig_bits = wintypes.LPVOID()
                orig_mask_bmp = gdi32.CreateDIBSection(
                    orig_mask_dc, ctypes.byref(hdr), DIB_RGB_COLORS, ctypes.byref(orig_bits), None, 0
                )
                if orig_mask_bmp and orig_bits.value:
                    prev_ob = gdi32.SelectObject(orig_mask_dc, orig_mask_bmp)
                    prev_of2 = gdi32.SelectObject(orig_mask_dc, orig_font)
                    gdi32.SetBkMode(orig_mask_dc, TRANSPARENT_BKMODE)
                    gdi32.SetTextColor(orig_mask_dc, 0x00FFFFFF)
                    orig_draw_rect = wintypes.RECT(
                        pad_x + stroke_pad,
                        pad_y + stroke_pad,
                        width - (pad_x + stroke_pad),
                        pad_y + stroke_pad + orig_h + 4,
                    )
                    user32.DrawTextW(
                        orig_mask_dc, original_text, len(original_text), ctypes.byref(orig_draw_rect),
                        DT_CENTER | DT_WORDBREAK | DT_NOPREFIX,
                    )
                    orig_mask_bytes = ctypes.string_at(orig_bits.value, width * height * 4)
                    divider_y = pad_y + stroke_pad + orig_h + (row_gap // 2)
                    gdi32.SelectObject(orig_mask_dc, prev_of2)
                    gdi32.SelectObject(orig_mask_dc, prev_ob)

            pixels = compose_subtitle_pixels(
                width,
                height,
                mask_bytes,
                style,
                scale=scale,
                original_mask_bgra_bottom_up=orig_mask_bytes,
                divider_y=divider_y,
            )

            mem_dc = gdi32.CreateCompatibleDC(monitor_dc)
            bits = wintypes.LPVOID()
            bmp = gdi32.CreateDIBSection(
                mem_dc, ctypes.byref(hdr), DIB_RGB_COLORS, ctypes.byref(bits), None, 0
            )
            if not bmp or not bits.value:
                return False
            ctypes.memmove(bits.value, pixels, len(pixels))
            prev_bmp = gdi32.SelectObject(mem_dc, bmp)

            x_pos = int(work.left) + (work_w - width) // 2
            y_pos = compute_subtitle_y(
                int(work.top),
                int(work.bottom),
                height,
                style.height_percent,
                scale=scale,
            )

            pos = wintypes.POINT(x_pos, y_pos)
            sz = wintypes.SIZE(width, height)
            src_origin = wintypes.POINT(0, 0)
            blend = _BLENDFUNCTION(AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)
            dest_dc = user32.GetDC(None)
            ok = bool(
                user32.UpdateLayeredWindow(
                    hwnd, dest_dc or None, ctypes.byref(pos), ctypes.byref(sz),
                    mem_dc, ctypes.byref(src_origin), 0, ctypes.byref(blend), ULW_ALPHA,
                )
            )
            gdi32.SelectObject(mem_dc, prev_bmp)
            if not ok:
                return False
            already_visible = _ACTIVE_SUBTITLE_RECT is not None
            _set_active_subtitle_rect((x_pos, y_pos, x_pos + width, y_pos + height))
            _place_subtitle_zorder(user32, hwnd, show=not already_visible)
            user32.SetTimer(hwnd, TIMER_RAISE_ID, 180, None)
            if style.duration_ms > 0:
                user32.SetTimer(hwnd, TIMER_HIDE_ID, int(style.duration_ms), None)
            else:
                user32.KillTimer(hwnd, TIMER_HIDE_ID)
            return True
        finally:
            if dest_dc:
                user32.ReleaseDC(None, dest_dc)
            if bmp:
                gdi32.DeleteObject(bmp)
            if mem_dc:
                gdi32.DeleteDC(mem_dc)
            if orig_mask_bmp:
                gdi32.DeleteObject(orig_mask_bmp)
            if orig_mask_dc:
                gdi32.DeleteDC(orig_mask_dc)
            if mask_bmp:
                gdi32.DeleteObject(mask_bmp)
            if mask_dc:
                gdi32.DeleteDC(mask_dc)
            if orig_font:
                gdi32.DeleteObject(orig_font)
            if font:
                gdi32.DeleteObject(font)
            if monitor_dc:
                if owns_screen_dc:
                    user32.ReleaseDC(None, monitor_dc)
                else:
                    gdi32.DeleteDC(monitor_dc)
