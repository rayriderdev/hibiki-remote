"""Voice-command text editing for correcting the most recently dictated sentence.

Supports natural Taiwanese Mandarin / Mandarin edit commands completely offline
(e.g. for Breeze-ASR-26 and fast-path Groq/OpenAI) while allowing Cloud LLMs
(Gemini / Groq / OpenAI) to handle open-ended rewrites when no deterministic
rule matches.

Examples handled locally:
- ``把A改成B`` / ``將A改為B`` / ``把A換成B`` / ``A改成B`` / ``不是A是B``
- ``刪掉A`` / ``把A刪掉`` / ``去掉A`` / ``不要A``
- ``全部刪掉`` / ``清空`` / ``撤銷`` / ``刪掉上一句``
- ``刪掉最後兩個字`` / ``刪掉最後3個字``
- ``加上驚嘆號`` / ``後面加上謝謝``
- ``整句改成B`` / ``改成B``
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional, Tuple

from . import zh_tw_converter


@dataclass(frozen=True)
class EditResult:
    matched: bool
    new_text: str
    action: str = ""  # "replace", "delete", "clear", "append", "rewrite", ""


_TRAILING_PUNCT_RE = re.compile(r"^[，,。\.！!？?、；;：:\s]+|[，,。\.！!？?、；;：:\s]+$")
_LEADING_FILLER_RE = re.compile(
    r"^(?:請幫我|幫我|請把|請將|請|麻煩幫我|麻煩|不好意思|對不起|我想|我要|把剛才(?:的)?|把上一句(?:的)?|剛才(?:那句|的)?|上一句(?:的)?)+"
)

_CLEAR_COMMANDS = frozenset(
    {
        "全部刪掉",
        "全部刪除",
        "全都刪掉",
        "全都刪除",
        "通通刪掉",
        "統統刪掉",
        "整個刪掉",
        "整句刪掉",
        "整句刪除",
        "刪掉整句",
        "刪除整句",
        "刪掉剛才那句",
        "刪除剛才那句",
        "刪掉上一句",
        "刪除上一句",
        "清空",
        "清除",
        "撤銷",
        "復原",
        "重來",
        "不要了",
        "算了刪掉",
    }
)

_PUNCTUATION_WORDS = {
    "句號": "。",
    "句點": "。",
    "逗號": "，",
    "頓號": "、",
    "問號": "？",
    "驚嘆號": "！",
    "感嘆號": "！",
    "冒號": "：",
    "分號": "；",
    "刪節號": "……",
    "省略號": "……",
    "破折號": "——",
    "換行": "\n",
    "空一格": " ",
    "空格": " ",
}

_CN_DIGITS = {
    "一": 1,
    "二": 2,
    "兩": 2,
    "两": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "七": 7,
    "八": 8,
    "九": 9,
    "十": 10,
}

# Patterns checked in priority order.
_REPLACE_PATTERNS = (
    # 把 A 改成/改為/換成/改做/改作 B (allow optional 字/詞 after A or B only if not in original)
    re.compile(
        r"^(?:把|將)(.+?)(?:改成|改為|換成|換為|替換成|替換為|改做|改作|改成是|改)(.+)$"
    ),
    # 不是 A 是 B / 不是 A，是 B / 不要 A 要 B
    re.compile(r"^不是(.+?)[，,\s]*(?:而是|是|要)(.+)$"),
    # A 改成 B / A 改為 B / A 換成 B
    re.compile(r"^(.+?)(?:改成|改為|換成|換為|替換成|替換為)(.+)$"),
)

_DELETE_LAST_N_RE = re.compile(
    r"^(?:刪掉|刪除|去掉|移除|退掉)(?:最後|後面|尾巴)(?:的)?(\d+|[一二兩两三四五六七八九十]+)(?:個)?字?$"
)

_DELETE_TARGET_PATTERNS = (
    re.compile(r"^(?:把|將)(.+?)(?:刪掉|刪除|去掉|移除|拿掉|消掉)$"),
    re.compile(r"^(?:刪掉|刪除|去掉|移除|拿掉|不要)(.+)$"),
)

_APPEND_PATTERNS = (
    re.compile(r"^(?:在)?(?:最後|後面|結尾|末尾)?(?:加上|補上|加一個|加個|加)(.+)$"),
)

_REWRITE_ALL_PATTERNS = (
    re.compile(r"^(?:整句|全部)?(?:改成|改為|換成|重寫成)(.+)$"),
)


def _strip_quotes_and_spaces(text: str) -> str:
    cleaned = text.strip()
    pairs = (("「", "」"), ("『", "』"), ("“", "”"), ('"', '"'), ("'", "'"))
    for left, right in pairs:
        if len(cleaned) >= 2 and cleaned.startswith(left) and cleaned.endswith(right):
            cleaned = cleaned[1:-1].strip()
    return cleaned


def _parse_small_number(token: str) -> Optional[int]:
    token = token.strip()
    if token.isdigit():
        value = int(token)
        return value if 1 <= value <= 99 else None
    if token in _CN_DIGITS:
        return _CN_DIGITS[token]
    if token.startswith("十") and len(token) == 2 and token[1] in _CN_DIGITS:
        return 10 + _CN_DIGITS[token[1]]
    if len(token) == 2 and token[0] in _CN_DIGITS and token[1] == "十":
        return _CN_DIGITS[token[0]] * 10
    if (
        len(token) == 3
        and token[0] in _CN_DIGITS
        and token[1] == "十"
        and token[2] in _CN_DIGITS
    ):
        return _CN_DIGITS[token[0]] * 10 + _CN_DIGITS[token[2]]
    return None


def _trim_optional_zi_suffix(original: str, target: str) -> str:
    """When user says '把A字改成B字', strip trailing '字'/'這字' if A itself is in original."""

    cleaned = _strip_quotes_and_spaces(target)
    if cleaned and cleaned in original:
        return cleaned
    for suffix in ("這個字", "這兩個字", "這字", "這詞", "字"):
        if cleaned.endswith(suffix) and len(cleaned) > len(suffix):
            candidate = cleaned[: -len(suffix)].strip()
            if candidate and candidate in original:
                return candidate
    return cleaned


def _clean_replacement_target(original: str, old_part: str, new_part: str) -> Tuple[str, str]:
    target = _trim_optional_zi_suffix(original, old_part)
    replacement = _strip_quotes_and_spaces(new_part)
    # If the user said "把A字改成B字" and we stripped "字" from A, also strip
    # matching trailing "字" from B when len(replacement) > 1.
    if (
        old_part.strip().endswith("字")
        and not target.endswith("字")
        and replacement.endswith("字")
        and len(replacement) > 1
    ):
        replacement = replacement[:-1].strip()
    if replacement in _PUNCTUATION_WORDS:
        replacement = _PUNCTUATION_WORDS[replacement]
    return target, replacement


def _replace_in_text(original: str, target: str, replacement: str) -> Optional[str]:
    if not target:
        return None
    if target in original:
        return original.replace(target, replacement)
    # Case-insensitive fallback for ASCII/English targets.
    if all(ord(ch) < 128 for ch in target):
        pattern = re.compile(re.escape(target), re.IGNORECASE)
        if pattern.search(original):
            return pattern.sub(lambda _m: replacement, original)
    return None


def apply_local_edit_command(original: str, instruction: str) -> EditResult:
    """Apply a deterministic voice edit command to ``original``.

    Returns ``EditResult(matched=False, new_text=original)`` when the spoken
    instruction does not match a known local edit rule (allowing Cloud AI to
    attempt an open-ended rewrite, or keeping the original untouched offline).
    """

    base = str(original or "")
    raw_cmd = str(instruction or "").strip()
    if not base or not raw_cmd:
        return EditResult(matched=False, new_text=base)

    # Normalize instruction to Traditional Chinese for consistent rule matching.
    cmd = zh_tw_converter.to_zh_tw(raw_cmd, convert_idioms=False, speech_mode=False)
    cmd = _TRAILING_PUNCT_RE.sub("", cmd).strip()
    cmd = _LEADING_FILLER_RE.sub("", cmd).strip()
    cmd = _TRAILING_PUNCT_RE.sub("", cmd).strip()
    if not cmd:
        return EditResult(matched=False, new_text=base)

    # 1. Clear / undo entire previous sentence
    if cmd in _CLEAR_COMMANDS:
        return EditResult(matched=True, new_text="", action="clear")

    # 2. Delete last N characters
    m_last = _DELETE_LAST_N_RE.match(cmd)
    if m_last:
        count = _parse_small_number(m_last.group(1))
        if count is not None:
            new_text = base[:-count] if count < len(base) else ""
            return EditResult(matched=True, new_text=new_text, action="delete")

    # 3. Replace A -> B (must check BEFORE generic rewrite-all "改成B")
    for pattern in _REPLACE_PATTERNS:
        match = pattern.match(cmd)
        if not match:
            continue
        raw_old, raw_new = match.group(1).strip(), match.group(2).strip()
        if not raw_old:
            continue
        # Guard: if pattern 3 matched "改成B" with empty left side, skip here.
        target, replacement = _clean_replacement_target(base, raw_old, raw_new)
        replaced = _replace_in_text(base, target, replacement)
        if replaced is not None:
            return EditResult(matched=True, new_text=replaced, action="replace")

    # 4. Delete specific substring A
    for pattern in _DELETE_TARGET_PATTERNS:
        match = pattern.match(cmd)
        if not match:
            continue
        raw_target = match.group(1).strip()
        target = _trim_optional_zi_suffix(base, raw_target)
        deleted = _replace_in_text(base, target, "")
        if deleted is not None:
            return EditResult(matched=True, new_text=deleted, action="delete")

    # 5. Append text or punctuation at end
    for pattern in _APPEND_PATTERNS:
        match = pattern.match(cmd)
        if not match:
            continue
        addition = _strip_quotes_and_spaces(match.group(1))
        if addition in _PUNCTUATION_WORDS:
            addition = _PUNCTUATION_WORDS[addition]
        if addition:
            return EditResult(matched=True, new_text=base + addition, action="append")

    # 6. Explicit full-sentence rewrite ("整句改成X" or "改成X")
    for pattern in _REWRITE_ALL_PATTERNS:
        match = pattern.match(cmd)
        if not match:
            continue
        rewritten = _strip_quotes_and_spaces(match.group(1))
        if rewritten:
            return EditResult(matched=True, new_text=rewritten, action="rewrite")

    return EditResult(matched=False, new_text=base)


def common_prefix_diff(old_text: str, new_text: str) -> Tuple[int, str]:
    """Return ``(backspace_count, text_to_insert)`` to transform ``old_text`` into ``new_text``."""

    old_norm = str(old_text or "").replace("\r\n", "\n").replace("\r", "\n")
    new_norm = str(new_text or "").replace("\r\n", "\n").replace("\r", "\n")
    prefix = 0
    limit = min(len(old_norm), len(new_norm))
    while prefix < limit and old_norm[prefix] == new_norm[prefix]:
        prefix += 1
    return (len(old_norm) - prefix, new_norm[prefix:])
