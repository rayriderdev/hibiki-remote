"""User-editable custom voice vocabulary & error-correction dictionary.

Stored in ``<config_root>/voice_dictionary.json`` (so Portable ``data/``
preserves it automatically) and applied at two stages of direct voice typing:

1. **Pre-recognition prompt hints**: enabled dictionary ``word`` entries are
   injected into Breeze-ASR-26 (``initial_prompt``), Gemini prompts, and
   Groq/OpenAI Whisper ``prompt`` fields so specialized terminology, names, and
   mixed English/Chinese words are much less likely to be misheard.
2. **Post-recognition deterministic replacement**: enabled ``aliases``
   (commonly misrecognized homophones/typos) are replaced with the canonical
   ``word`` using longest-match-first ordering after zh-TW conversion.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

DICTIONARY_FILENAME = "voice_dictionary.json"
SCHEMA_VERSION = 1

MAX_ENTRIES = 500
MAX_WORD_LENGTH = 64
MAX_ALIASES_PER_ENTRY = 20
MAX_PROMPT_TERMS = 80
MAX_PROMPT_CHARS = 420

_ALIAS_SPLIT_RE = re.compile(r"[,，、;；\n]+")


@dataclass(frozen=True)
class DictionaryEntry:
    word: str
    aliases: Tuple[str, ...] = ()
    enabled: bool = True

    def to_dict(self) -> Dict[str, object]:
        return {
            "word": self.word,
            "aliases": list(self.aliases),
            "enabled": bool(self.enabled),
        }


def dictionary_path(config_root: Path) -> Path:
    return Path(config_root) / DICTIONARY_FILENAME


def parse_aliases_text(text: object) -> Tuple[str, ...]:
    """Split user-typed aliases separated by commas, semicolons, or newlines."""

    if isinstance(text, (list, tuple)):
        raw_items = [str(item) for item in text]
    elif isinstance(text, str):
        raw_items = _ALIAS_SPLIT_RE.split(text)
    else:
        return ()
    result: List[str] = []
    seen: set[str] = set()
    for item in raw_items:
        cleaned = item.strip().replace("\r", "").replace("\n", "")
        if not cleaned or len(cleaned) > MAX_WORD_LENGTH:
            continue
        key = cleaned.casefold()
        if key in seen:
            continue
        seen.add(key)
        result.append(cleaned)
        if len(result) >= MAX_ALIASES_PER_ENTRY:
            break
    return tuple(result)


def format_aliases_text(aliases: Sequence[str]) -> str:
    return ", ".join(str(item).strip() for item in aliases if str(item).strip())


def normalize_entry(raw: object) -> DictionaryEntry:
    if isinstance(raw, DictionaryEntry):
        raw = raw.to_dict()
    if not isinstance(raw, dict):
        raise ValueError("字典條目格式無效")
    word = str(raw.get("word", "")).strip().replace("\r", "").replace("\n", "")
    if not word:
        raise ValueError("常用字／正確詞彙不可為空")
    if len(word) > MAX_WORD_LENGTH:
        raise ValueError(f"單筆詞彙長度最多 {MAX_WORD_LENGTH} 個字元")
    raw_aliases = parse_aliases_text(raw.get("aliases", ()))
    word_folded = word.casefold()
    aliases = tuple(a for a in raw_aliases if a.casefold() != word_folded)
    enabled = bool(raw.get("enabled", True))
    return DictionaryEntry(word=word, aliases=aliases, enabled=enabled)


def load_entries(config_root: Path) -> List[DictionaryEntry]:
    """Load saved dictionary entries from ``<config_root>/voice_dictionary.json``."""

    path = dictionary_path(config_root)
    if not path.is_file():
        return []
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(doc, dict):
        return []
    raw_entries = doc.get("entries", [])
    if not isinstance(raw_entries, list):
        return []
    result: List[DictionaryEntry] = []
    seen: set[str] = set()
    for item in raw_entries:
        if len(result) >= MAX_ENTRIES:
            break
        try:
            entry = normalize_entry(item)
        except (TypeError, ValueError):
            continue
        key = entry.word.casefold()
        if key in seen:
            continue
        seen.add(key)
        result.append(entry)
    return result


def save_entries(
    config_root: Path, entries: Sequence[DictionaryEntry]
) -> List[DictionaryEntry]:
    """Validate and atomically write ``entries`` to ``voice_dictionary.json``."""

    normalized: List[DictionaryEntry] = []
    seen: set[str] = set()
    for item in entries:
        if len(normalized) >= MAX_ENTRIES:
            raise ValueError(f"常用字字典最多可儲存 {MAX_ENTRIES} 筆詞彙")
        entry = normalize_entry(item)
        key = entry.word.casefold()
        if key in seen:
            # Merge aliases if duplicate word exists during save/import.
            idx = next(
                i for i, existing in enumerate(normalized) if existing.word.casefold() == key
            )
            merged_aliases = parse_aliases_text(
                (*normalized[idx].aliases, *entry.aliases)
            )
            merged_aliases = tuple(
                a for a in merged_aliases if a.casefold() != entry.word.casefold()
            )
            normalized[idx] = DictionaryEntry(
                word=entry.word,
                aliases=merged_aliases,
                enabled=entry.enabled or normalized[idx].enabled,
            )
            continue
        seen.add(key)
        normalized.append(entry)

    path = dictionary_path(config_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": SCHEMA_VERSION,
        "entries": [entry.to_dict() for entry in normalized],
    }
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    os.replace(temp, path)
    return normalized


def parse_bulk_lines(text: str) -> List[DictionaryEntry]:
    """Parse bulk text lines into dictionary entries.

    Supports either:
    - ``正確詞`` (vocabulary hint only)
    - ``正確詞 = 誤辨1, 誤辨2`` or ``正確詞 -> 誤辨1, 誤辨2`` or ``正確詞：誤辨1, 誤辨2``
    """

    entries: List[DictionaryEntry] = []
    for raw_line in str(text or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        word_part = line
        alias_part = ""
        for sep in ("=", "=>", "->", "：", ":"):
            if sep in line:
                left, right = line.split(sep, 1)
                if left.strip():
                    word_part = left.strip()
                    alias_part = right.strip()
                break
        try:
            entries.append(
                normalize_entry(
                    {
                        "word": word_part,
                        "aliases": parse_aliases_text(alias_part),
                        "enabled": True,
                    }
                )
            )
        except ValueError:
            continue
    return entries


def build_prompt_terms(
    entries: Sequence[DictionaryEntry],
    *,
    max_terms: int = MAX_PROMPT_TERMS,
    max_chars: int = MAX_PROMPT_CHARS,
) -> str:
    """Build a compact comma-separated vocabulary hint string for ASR prompts."""

    chosen: List[str] = []
    total = 0
    for entry in entries:
        if not entry.enabled or not entry.word:
            continue
        addition = len(entry.word) + (1 if chosen else 0)
        if len(chosen) >= max_terms or (chosen and total + addition > max_chars):
            break
        chosen.append(entry.word)
        total += addition
    return "、".join(chosen)


def _is_ascii_word(value: str) -> bool:
    return bool(value) and all(ord(ch) < 128 for ch in value)


def apply_replacements(text: str, entries: Sequence[DictionaryEntry]) -> str:
    """Replace misrecognized aliases in ``text`` with their canonical ``word``."""

    if not text:
        return text
    rules: List[Tuple[str, str]] = []
    for entry in entries:
        if not entry.enabled or not entry.word:
            continue
        for alias in entry.aliases:
            if alias and alias.casefold() != entry.word.casefold():
                rules.append((alias, entry.word))
    if not rules:
        return text

    # Longest aliases first so multi-character phrases win over shorter substrings.
    rules.sort(key=lambda pair: len(pair[0]), reverse=True)
    result = text
    for alias, word in rules:
        if _is_ascii_word(alias):
            # Case-insensitive boundary-aware replacement for ASCII aliases.
            pattern = re.compile(
                rf"(?<![A-Za-z0-9]){re.escape(alias)}(?![A-Za-z0-9])",
                re.IGNORECASE,
            )
            result = pattern.sub(lambda _m, w=word: w, result)
        else:
            result = result.replace(alias, word)
    return result


def prompt_terms_for_root(config_root: Optional[Path]) -> str:
    if config_root is None:
        return ""
    return build_prompt_terms(load_entries(config_root))


def apply_dictionary_for_root(text: str, config_root: Optional[Path]) -> str:
    if not text or config_root is None:
        return text
    return apply_replacements(text, load_entries(config_root))
