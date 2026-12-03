"""Editable keyboard macros stored per user/portable config_root.

Each macro has a stable ``id``, a user-facing ``name``, and an ordered list of
steps. Supported step types:

- ``key``: tap a key or modifier chord (e.g. ``ctrl+c``, ``alt+tab``, ``enter``)
- ``text``: type arbitrary Unicode / Traditional Chinese text via
  :mod:`text_injector_windows`
- ``delay``: pause for ``ms`` milliseconds (10..10000)

Macros are stored in ``<config_root>/macros.json`` and executed sequentially on
a background worker thread so delays never block Raw Input / BLE callbacks.
"""

from __future__ import annotations

import json
import logging
import os
import queue
import re
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from . import hotkey, text_injector_windows, win32_input, win32_keys

_LOGGER = logging.getLogger(__name__)

MACROS_FILENAME = "macros.json"
SCHEMA_VERSION = 1

STEP_TYPE_KEY = "key"
STEP_TYPE_TEXT = "text"
STEP_TYPE_DELAY = "delay"
VALID_STEP_TYPES = (STEP_TYPE_KEY, STEP_TYPE_TEXT, STEP_TYPE_DELAY)

MAX_MACROS = 99
MAX_MACRO_NAME_LENGTH = 40
MAX_MACRO_STEPS = 64
MAX_TEXT_STEP_LENGTH = 1000
MIN_DELAY_MS = 10
MAX_DELAY_MS = 10_000
DEFAULT_DELAY_MS = 100
DEFAULT_INTER_STEP_DELAY_SECONDS = 0.025

_MACRO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,48}$")
_CTRL_TOKENS = frozenset({"ctrl", "lctrl", "rctrl"})
_ALT_TOKENS = frozenset({"alt", "lalt", "ralt"})


@dataclass(frozen=True)
class MacroStep:
    type: str
    hotkey: str = ""
    text: str = ""
    ms: int = 0

    def to_dict(self) -> Dict[str, object]:
        if self.type == STEP_TYPE_KEY:
            return {"type": STEP_TYPE_KEY, "hotkey": self.hotkey}
        if self.type == STEP_TYPE_TEXT:
            return {"type": STEP_TYPE_TEXT, "text": self.text}
        if self.type == STEP_TYPE_DELAY:
            return {"type": STEP_TYPE_DELAY, "ms": int(self.ms)}
        raise ValueError(f"unsupported macro step type: {self.type}")


@dataclass(frozen=True)
class KeyboardMacro:
    id: str
    name: str
    steps: Tuple[MacroStep, ...] = ()

    def to_dict(self) -> Dict[str, object]:
        return {
            "id": self.id,
            "name": self.name,
            "steps": [step.to_dict() for step in self.steps],
        }


def macros_path(config_root: Path) -> Path:
    return Path(config_root) / MACROS_FILENAME


def normalize_macro_id(value: object) -> str:
    if not isinstance(value, str):
        raise TypeError("macro id must be text")
    cleaned = value.strip()
    if not cleaned or not _MACRO_ID_RE.fullmatch(cleaned):
        raise ValueError("invalid macro id")
    return cleaned


def new_macro_id(existing_ids: Iterable[str] = ()) -> str:
    taken = {str(item).strip() for item in existing_ids}
    for _ in range(32):
        candidate = f"macro_{uuid.uuid4().hex[:8]}"
        if candidate not in taken:
            return candidate
    return f"macro_{int(time.time() * 1000)}"


def normalize_macro_name(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("巨集名稱必須是文字")
    cleaned = value.strip().replace("\r", " ").replace("\n", " ")
    if not cleaned:
        raise ValueError("巨集名稱不可為空")
    if len(cleaned) > MAX_MACRO_NAME_LENGTH:
        cleaned = cleaned[:MAX_MACRO_NAME_LENGTH].strip()
    if not cleaned:
        raise ValueError("巨集名稱不可為空")
    return cleaned


def normalize_key_step_hotkey(text: object) -> str:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("按鍵步驟不可為空")
    try:
        parsed = hotkey.HotkeySpec.from_user_text(text.strip(), mapping=True)
    except hotkey.HotkeyParseError as exc:
        raise ValueError(str(exc)) from exc
    resolved_tokens = tuple(parsed.modifiers) + (parsed.key,)
    if (
        win32_keys.resolve_vk_codes((parsed.key,)) == [win32_keys.VK_CODES["delete"]]
        and _CTRL_TOKENS.intersection(resolved_tokens)
        and _ALT_TOKENS.intersection(resolved_tokens)
    ):
        raise ValueError("Ctrl+Alt+Delete 是 Windows 安全按鍵，無法加入巨集。")
    try:
        win32_keys.resolve_vk_codes(resolved_tokens)
    except win32_keys.UnknownKeyTokenError as exc:
        raise ValueError(str(exc)) from exc
    return "+".join(resolved_tokens)


def normalize_step(raw: object) -> MacroStep:
    if isinstance(raw, MacroStep):
        raw = raw.to_dict()
    if not isinstance(raw, dict):
        raise ValueError("巨集步驟格式無效")
    step_type = str(raw.get("type", "")).strip().lower()
    if step_type == STEP_TYPE_KEY:
        normalized_hotkey = normalize_key_step_hotkey(raw.get("hotkey", ""))
        return MacroStep(type=STEP_TYPE_KEY, hotkey=normalized_hotkey)
    if step_type == STEP_TYPE_TEXT:
        raw_text = raw.get("text", "")
        if not isinstance(raw_text, str):
            raise ValueError("文字步驟內容必須是文字")
        if not raw_text:
            raise ValueError("文字步驟不可為空")
        if "\x00" in raw_text:
            raise ValueError("文字步驟不可包含空字元")
        if len(raw_text) > MAX_TEXT_STEP_LENGTH:
            raise ValueError(f"單筆文字步驟最多 {MAX_TEXT_STEP_LENGTH} 個字元")
        return MacroStep(type=STEP_TYPE_TEXT, text=raw_text)
    if step_type == STEP_TYPE_DELAY:
        try:
            ms = int(raw.get("ms", DEFAULT_DELAY_MS))
        except (TypeError, ValueError) as exc:
            raise ValueError("延遲時間必須是整數毫秒") from exc
        if ms < MIN_DELAY_MS or ms > MAX_DELAY_MS:
            raise ValueError(f"延遲時間需介於 {MIN_DELAY_MS} 到 {MAX_DELAY_MS} 毫秒之間")
        return MacroStep(type=STEP_TYPE_DELAY, ms=ms)
    raise ValueError(f"不支援的巨集步驟類型：{step_type}")


def normalize_macro(raw: object, *, fallback_id: str = "") -> KeyboardMacro:
    if isinstance(raw, KeyboardMacro):
        raw = raw.to_dict()
    if not isinstance(raw, dict):
        raise ValueError("巨集資料格式無效")
    raw_id = raw.get("id") or fallback_id
    macro_id = normalize_macro_id(raw_id) if raw_id else new_macro_id()
    name = normalize_macro_name(raw.get("name", ""))
    raw_steps = raw.get("steps", [])
    if not isinstance(raw_steps, (list, tuple)):
        raise ValueError("巨集步驟清單格式無效")
    if len(raw_steps) > MAX_MACRO_STEPS:
        raise ValueError(f"單一巨集最多可設定 {MAX_MACRO_STEPS} 個步驟")
    steps = tuple(normalize_step(item) for item in raw_steps)
    return KeyboardMacro(id=macro_id, name=name, steps=steps)


def load_macros(config_root: Path) -> List[KeyboardMacro]:
    """Load saved macros from ``<config_root>/macros.json`` (tolerating missing file)."""

    path = macros_path(config_root)
    if not path.is_file():
        return []
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(doc, dict):
        return []
    raw_items = doc.get("macros", [])
    if not isinstance(raw_items, list):
        return []
    result: List[KeyboardMacro] = []
    seen: set[str] = set()
    for item in raw_items:
        if len(result) >= MAX_MACROS:
            break
        try:
            macro = normalize_macro(item)
        except (TypeError, ValueError):
            continue
        if macro.id in seen:
            continue
        seen.add(macro.id)
        result.append(macro)
    return result


def save_macros(config_root: Path, macros: Sequence[KeyboardMacro]) -> List[KeyboardMacro]:
    """Validate and atomically persist ``macros`` to ``<config_root>/macros.json``."""

    normalized: List[KeyboardMacro] = []
    seen: set[str] = set()
    for item in macros:
        if len(normalized) >= MAX_MACROS:
            raise ValueError(f"最多可儲存 {MAX_MACROS} 組鍵盤巨集")
        macro = normalize_macro(item)
        if macro.id in seen:
            raise ValueError(f"重複的巨集識別碼：{macro.id}")
        seen.add(macro.id)
        normalized.append(macro)

    path = macros_path(config_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": SCHEMA_VERSION,
        "macros": [macro.to_dict() for macro in normalized],
    }
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    os.replace(temp, path)
    return normalized


def find_macro(config_root: Path, macro_id: str) -> Optional[KeyboardMacro]:
    try:
        wanted = normalize_macro_id(macro_id)
    except (TypeError, ValueError):
        return None
    for macro in load_macros(config_root):
        if macro.id == wanted:
            return macro
    return None


def macro_label_map(macros: Sequence[KeyboardMacro]) -> Dict[str, str]:
    return {macro.id: macro.name for macro in macros}


def summarize_macro(macro: KeyboardMacro) -> str:
    """Short human-readable summary of a macro's steps for list subtitles."""

    if not macro.steps:
        return "（尚未加入步驟）"
    parts: List[str] = []
    for step in macro.steps[:4]:
        if step.type == STEP_TYPE_KEY:
            parts.append(hotkey.format_hotkey_text(step.hotkey))
        elif step.type == STEP_TYPE_TEXT:
            preview = step.text.replace("\n", "↵")
            if len(preview) > 10:
                preview = preview[:10] + "…"
            parts.append(f"「{preview}」")
        elif step.type == STEP_TYPE_DELAY:
            parts.append(f"{step.ms}ms")
    suffix = f" …（共 {len(macro.steps)} 步）" if len(macro.steps) > 4 else ""
    return " → ".join(parts) + suffix


def play_macro(
    macro: KeyboardMacro,
    *,
    text_mode: str = text_injector_windows.DEFAULT_INPUT_MODE,
    inter_step_delay: float = DEFAULT_INTER_STEP_DELAY_SECONDS,
    _key_tap: Optional[Callable[[Tuple[str, ...]], None]] = None,
    _text_sender: Optional[Callable[[str, str], bool]] = None,
    _sleep: Callable[[float], None] = time.sleep,
) -> bool:
    """Execute every step of ``macro`` in order. Returns True when all steps ran."""

    if not macro.steps:
        return False
    tap_fn = _key_tap or (lambda tokens: win32_input.send_key_combo_tap(tokens))
    text_fn = _text_sender or (
        lambda value, mode: text_injector_windows.inject_text(value, mode=mode)
    )
    ok = True
    for idx, step in enumerate(macro.steps):
        if step.type == STEP_TYPE_DELAY:
            _sleep(step.ms / 1000.0)
            continue
        if step.type == STEP_TYPE_KEY:
            tokens = tuple(part for part in step.hotkey.split("+") if part)
            if tokens:
                tap_fn(tokens)
        elif step.type == STEP_TYPE_TEXT:
            if not text_fn(step.text, text_mode):
                ok = False
        if idx + 1 < len(macro.steps) and macro.steps[idx + 1].type != STEP_TYPE_DELAY:
            if inter_step_delay > 0:
                _sleep(inter_step_delay)
    return ok


class MacroRunner:
    """Background worker that plays keyboard macros without blocking button callbacks."""

    def __init__(
        self,
        config_root: Path,
        *,
        text_mode_provider: Callable[[], str] = lambda: text_injector_windows.DEFAULT_INPUT_MODE,
        player: Callable[..., bool] = play_macro,
    ) -> None:
        self._config_root = Path(config_root)
        self._text_mode_provider = text_mode_provider
        self._player = player
        self._queue: "queue.Queue[Optional[str]]" = queue.Queue(maxsize=16)
        self._thread = threading.Thread(
            target=self._run, name="keyboard-macro", daemon=True
        )
        self._thread.start()

    def submit(self, macro_id: str) -> bool:
        try:
            cleaned = normalize_macro_id(macro_id)
        except (TypeError, ValueError):
            return False
        try:
            self._queue.put_nowait(cleaned)
            return True
        except queue.Full:
            _LOGGER.warning("keyboard macro queue full; dropping trigger")
            return False

    def _run(self) -> None:
        while True:
            macro_id = self._queue.get()
            if macro_id is None:
                return
            try:
                macro = find_macro(self._config_root, macro_id)
                if macro is None:
                    _LOGGER.warning(
                        "keyboard macro not found: macro_id=%s", macro_id
                    )
                    continue
                mode = self._text_mode_provider()
                ok = self._player(macro, text_mode=mode)
                _LOGGER.info(
                    "keyboard macro played: macro_id=%s steps=%s ok=%s",
                    macro_id,
                    len(macro.steps),
                    ok,
                )
            except BaseException as exc:  # noqa: BLE001 - worker must stay alive
                _LOGGER.warning(
                    "keyboard macro playback failed: macro_id=%s error_type=%s",
                    macro_id,
                    type(exc).__name__,
                )

    def close(self) -> None:
        try:
            self._queue.put_nowait(None)
        except queue.Full:
            pass
