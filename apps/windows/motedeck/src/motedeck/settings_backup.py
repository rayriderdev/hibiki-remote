"""Full settings backup, restore, and drop-in auto-import for 響 (Hibiki-Remote).

Unlike the single-layout key-mapping export in :mod:`app_profiles`, a full
backup bundles everything a user needs when moving to a new Portable build or a
new PC:

- ``config.json`` (device selection, voice mode, cloud ASR provider/model,
  voice keys, language, toast preferences)
- ``key_bindings.json`` (global button bindings, gestures, notes)
- ``app_profiles.json`` (per-application custom layouts, when present)
- ``macros.json`` (editable keyboard macros)
- ``voice_dictionary.json`` (custom voice dictionary & alias corrections)
- ``ui.ini`` (light/dark appearance preference, when present)
- ``cloud_asr_api_key`` (optional; plaintext only inside the user's chosen
  backup file so it can move across Portable installs/PCs, then immediately
  re-encrypted with Windows DPAPI via :func:`cloud_asr.save_api_key` on import)

Drop-in auto-import:
    Placing ``hibiki-backup.json`` (or ``hibiki-settings.json``) beside
    ``Hibiki-Remote.exe`` or inside ``data/`` automatically imports all settings
    on startup once per file content (tracked by SHA-256 marker so subsequent
    launches never overwrite later user edits).
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from . import cloud_asr, config, keyboard_macro, voice_dictionary

_LOGGER = logging.getLogger(__name__)

BACKUP_FORMAT = "hibiki-remote-backup"
BACKUP_SCHEMA_VERSION = 1
DEFAULT_BACKUP_FILENAME = "hibiki-backup.json"
DROPIN_BACKUP_FILENAMES = ("hibiki-backup.json", "hibiki-settings.json")
IMPORTED_MARKER_FILENAME = ".hibiki-backup-imported.sha256"
APP_PROFILES_FILENAME = "app_profiles.json"
UI_INI_FILENAME = "ui.ini"
MAX_BACKUP_BYTES = 8 * 1024 * 1024


@dataclass(frozen=True)
class BackupSummary:
    path: Path
    macro_count: int = 0
    dictionary_count: int = 0
    has_api_key: bool = False
    has_app_profiles: bool = False
    has_ui_ini: bool = False

    def describe_export(self) -> str:
        parts = ["按鍵對應", "語音與裝置設定"]
        if self.macro_count:
            parts.append(f"{self.macro_count} 個鍵盤巨集")
        if self.dictionary_count:
            parts.append(f"{self.dictionary_count} 筆常用字字典")
        if self.has_api_key:
            parts.append("雲端 API 金鑰")
        return "已匯出完整設定備份（含" + "、".join(parts) + "）。"

    def describe_import(self) -> str:
        parts = ["按鍵對應", "語音與裝置設定"]
        if self.macro_count:
            parts.append(f"{self.macro_count} 個鍵盤巨集")
        if self.dictionary_count:
            parts.append(f"{self.dictionary_count} 筆常用字字典")
        if self.has_api_key:
            parts.append("雲端 API 金鑰（已重新以 DPAPI 加密儲存）")
        return "已匯入完整設定備份（含" + "、".join(parts) + "）。"


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _read_json_dict(path: Path) -> Optional[Dict[str, Any]]:
    if not path.is_file():
        return None
    try:
        if path.stat().st_size > MAX_BACKUP_BYTES:
            return None
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def is_full_backup_file(path: Path) -> bool:
    """Return True when ``path`` is a Hibiki-Remote full backup JSON file."""

    doc = _read_json_dict(Path(path))
    return bool(doc and doc.get("format") == BACKUP_FORMAT)


def export_full_backup(
    config_root: Path,
    output_path: Path,
    *,
    include_api_key: bool = True,
) -> BackupSummary:
    """Export all user settings, bindings, macros, dictionary, and optional API key."""

    root = Path(config_root)
    target = Path(output_path)

    cfg_data = config.load_config(config.config_path(root))
    bindings_raw = _read_json_dict(config.key_bindings_path(root))
    if bindings_raw is None:
        bindings_obj = config.load_key_bindings(config.key_bindings_path(root))
        bindings_raw = bindings_obj if isinstance(bindings_obj, dict) else {}

    macros = keyboard_macro.load_macros(root)
    dict_entries = voice_dictionary.load_entries(root)
    app_profiles_raw = _read_json_dict(root / APP_PROFILES_FILENAME)
    ui_ini_path = root / UI_INI_FILENAME
    ui_ini_text = ""
    if ui_ini_path.is_file():
        try:
            ui_ini_text = ui_ini_path.read_text(encoding="utf-8")
        except OSError:
            ui_ini_text = ""

    api_key = cloud_asr.load_api_key(root) if include_api_key else ""

    payload: Dict[str, Any] = {
        "format": BACKUP_FORMAT,
        "schema_version": BACKUP_SCHEMA_VERSION,
        "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "config": cfg_data,
        "key_bindings": bindings_raw,
        "macros": [m.to_dict() for m in macros],
        "voice_dictionary": [e.to_dict() for e in dict_entries],
    }
    if app_profiles_raw is not None:
        payload["app_profiles"] = app_profiles_raw
    if ui_ini_text.strip():
        payload["ui_ini"] = ui_ini_text
    if api_key:
        payload["cloud_asr_api_key"] = api_key

    _atomic_write_text(
        target,
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
    )
    return BackupSummary(
        path=target,
        macro_count=len(macros),
        dictionary_count=len(dict_entries),
        has_api_key=bool(api_key),
        has_app_profiles=app_profiles_raw is not None,
        has_ui_ini=bool(ui_ini_text.strip()),
    )


def import_full_backup(config_root: Path, input_path: Path) -> BackupSummary:
    """Restore a Hibiki-Remote full backup JSON into ``config_root``."""

    root = Path(config_root)
    source = Path(input_path)
    doc = _read_json_dict(source)
    if not doc or doc.get("format") != BACKUP_FORMAT:
        raise ValueError("這不是有效的「響（Hibiki-Remote）」完整設定備份檔。")
    version = doc.get("schema_version")
    if version != BACKUP_SCHEMA_VERSION:
        raise ValueError(f"不支援的備份檔版本：{version!r}")

    root.mkdir(parents=True, exist_ok=True)

    # 1. config.json
    cfg_raw = doc.get("config")
    if isinstance(cfg_raw, dict):
        cfg_file = config.config_path(root)
        merged = config.load_config(cfg_file)
        merged.update(cfg_raw)
        config.save_config(cfg_file, merged)

    # 2. key_bindings.json
    kb_raw = doc.get("key_bindings")
    if isinstance(kb_raw, dict):
        _atomic_write_text(
            config.key_bindings_path(root),
            json.dumps(kb_raw, ensure_ascii=False, indent=2) + "\n",
        )

    # 3. app_profiles.json (optional)
    has_app_profiles = False
    ap_raw = doc.get("app_profiles")
    if isinstance(ap_raw, dict):
        _atomic_write_text(
            root / APP_PROFILES_FILENAME,
            json.dumps(ap_raw, ensure_ascii=False, indent=2) + "\n",
        )
        has_app_profiles = True

    # 4. macros.json
    macro_count = 0
    raw_macros = doc.get("macros")
    if isinstance(raw_macros, list):
        parsed_macros: List[keyboard_macro.KeyboardMacro] = []
        for item in raw_macros:
            if isinstance(item, dict):
                try:
                    parsed_macros.append(keyboard_macro.normalize_macro(item))
                except (TypeError, ValueError):
                    continue
        keyboard_macro.save_macros(root, parsed_macros)
        macro_count = len(parsed_macros)

    # 5. voice_dictionary.json
    dict_count = 0
    raw_dict = doc.get("voice_dictionary")
    if isinstance(raw_dict, list):
        parsed_entries: List[voice_dictionary.DictionaryEntry] = []
        for item in raw_dict:
            if isinstance(item, dict):
                word = str(item.get("word") or "").strip()
                if not word:
                    continue
                aliases = tuple(
                    str(a).strip()
                    for a in (item.get("aliases") or ())
                    if str(a).strip()
                )
                enabled = bool(item.get("enabled", True))
                parsed_entries.append(
                    voice_dictionary.DictionaryEntry(
                        word=word,
                        aliases=aliases,
                        enabled=enabled,
                    )
                )
        voice_dictionary.save_entries(root, parsed_entries)
        dict_count = len(parsed_entries)

    # 6. ui.ini (appearance theme preference)
    has_ui_ini = False
    ui_ini_raw = doc.get("ui_ini")
    if isinstance(ui_ini_raw, str) and ui_ini_raw.strip():
        _atomic_write_text(root / UI_INI_FILENAME, ui_ini_raw)
        has_ui_ini = True

    # 7. cloud_asr_api_key (re-encrypted with DPAPI on Windows)
    has_api_key = False
    api_key_raw = doc.get("cloud_asr_api_key")
    if isinstance(api_key_raw, str) and api_key_raw.strip():
        cloud_asr.save_api_key(root, api_key_raw.strip())
        has_api_key = True

    return BackupSummary(
        path=source,
        macro_count=macro_count,
        dictionary_count=dict_count,
        has_api_key=has_api_key,
        has_app_profiles=has_app_profiles,
        has_ui_ini=has_ui_ini,
    )


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(256 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _dropin_candidate_dirs(
    config_root: Path,
    search_dirs: Optional[Sequence[Path]] = None,
) -> List[Path]:
    dirs: List[Path] = []
    if search_dirs is not None:
        dirs.extend(Path(d) for d in search_dirs)
    else:
        dirs.append(Path(config_root))
        if getattr(sys, "frozen", False):
            exe_dir = Path(sys.executable).resolve().parent
            dirs.append(exe_dir)
            dirs.append(exe_dir.parent)
    unique: List[Path] = []
    seen: set[str] = set()
    for d in dirs:
        key = str(d).casefold()
        if key not in seen:
            seen.add(key)
            unique.append(d)
    return unique


def auto_import_dropin_backup(
    config_root: Path,
    *,
    search_dirs: Optional[Sequence[Path]] = None,
) -> Optional[BackupSummary]:
    """Automatically import a drop-in ``hibiki-backup.json`` on startup.

    Searches ``config_root`` (e.g. Portable ``data/``) and, when frozen, the
    folder containing ``Hibiki-Remote.exe``. Each distinct backup content
    (identified by SHA-256) is imported at most once so later user edits are
    never overwritten on subsequent launches.
    """

    root = Path(config_root)
    marker_path = root / IMPORTED_MARKER_FILENAME
    previous_hash = ""
    if marker_path.is_file():
        try:
            previous_hash = marker_path.read_text(encoding="utf-8").strip()
        except OSError:
            previous_hash = ""

    candidate: Optional[Path] = None
    for directory in _dropin_candidate_dirs(root, search_dirs=search_dirs):
        for filename in DROPIN_BACKUP_FILENAMES:
            probe = directory / filename
            if probe.is_file() and is_full_backup_file(probe):
                candidate = probe
                break
        if candidate is not None:
            break

    if candidate is None:
        return None

    try:
        digest = _file_sha256(candidate)
    except OSError:
        return None
    if digest == previous_hash:
        return None

    try:
        summary = import_full_backup(root, candidate)
        _atomic_write_text(marker_path, digest + "\n")
        _LOGGER.info(
            "auto-imported drop-in backup: path=%s macros=%d dict=%d api_key=%s",
            candidate,
            summary.macro_count,
            summary.dictionary_count,
            summary.has_api_key,
        )
        return summary
    except Exception as exc:  # noqa: BLE001 - startup must never fail on bad drop-in
        _LOGGER.warning("drop-in backup auto-import skipped (%s): %s", candidate, exc)
        return None
