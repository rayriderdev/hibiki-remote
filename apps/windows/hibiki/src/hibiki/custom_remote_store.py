"""Persistent store for custom / experimental BLE & HID remote profiles.

Stores learned button fingerprints and standard HiBiKi ``ButtonAction`` dicts
in ``<config_root>/custom_remotes.json`` using atomic writes. Never persists
raw Bluetooth addresses or machine-local WinRT/HID device paths.
"""

from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from . import atomic_files, atvv_protocol, key_mapping

CUSTOM_REMOTES_FILENAME = "custom_remotes.json"
SCHEMA_VERSION = 1
MAX_PROFILES = 32
MAX_BUTTONS_PER_PROFILE = 64

_SAFE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_SAFE_VID_PID_RE = re.compile(r"^[0-9A-Fa-f]{4}:[0-9A-Fa-f]{4}(?::[0-9A-Fa-f]{4})?$")
_SAFE_FINGERPRINT_RE = re.compile(r"^[a-z0-9_:-]{3,96}$")


def custom_remotes_path(root: Path) -> Path:
    return Path(root) / CUSTOM_REMOTES_FILENAME


@dataclass
class CustomButtonBinding:
    fingerprint: str
    label: str
    action: Dict[str, Any] = field(
        default_factory=lambda: key_mapping.ButtonAction(
            key_mapping.ActionKind.DISABLED
        ).to_dict()
    )
    sample_hex: str = ""
    report_length: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "fingerprint": self.fingerprint,
            "label": self.label,
            "action": dict(self.action),
            "sample_hex": self.sample_hex,
            "report_length": int(self.report_length),
        }

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> Optional["CustomButtonBinding"]:
        if not isinstance(raw, Mapping):
            return None
        fp = str(raw.get("fingerprint") or "").strip().lower()
        if not _SAFE_FINGERPRINT_RE.fullmatch(fp):
            return None
        label = str(raw.get("label") or fp).strip()[:48] or fp
        action_raw = raw.get("action")
        if isinstance(action_raw, Mapping):
            try:
                action = key_mapping.ButtonAction.from_dict(dict(action_raw)).to_dict()
            except Exception:
                action = key_mapping.ButtonAction(
                    key_mapping.ActionKind.DISABLED
                ).to_dict()
        else:
            action = key_mapping.ButtonAction(
                key_mapping.ActionKind.DISABLED
            ).to_dict()
        sample_hex = re.sub(r"[^0-9a-f]", "", str(raw.get("sample_hex") or "").lower())[:64]
        try:
            report_length = max(0, min(512, int(raw.get("report_length", 0))))
        except (TypeError, ValueError):
            report_length = 0
        return cls(
            fingerprint=fp,
            label=label,
            action=action,
            sample_hex=sample_hex,
            report_length=report_length,
        )


@dataclass
class CustomRemoteProfile:
    profile_id: str
    name: str
    vid_pid_rev: str = ""
    transport: str = "raw_hid"
    voice_service_uuid: str = atvv_protocol.VOICE_SERVICE_UUID
    voice_tx_uuid: str = atvv_protocol.VOICE_TX_UUID
    voice_audio_uuid: str = atvv_protocol.VOICE_AUDIO_UUID
    voice_control_uuid: str = atvv_protocol.VOICE_CONTROL_UUID
    notes: str = ""
    buttons: List[CustomButtonBinding] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.profile_id,
            "name": self.name,
            "vid_pid_rev": self.vid_pid_rev,
            "transport": self.transport,
            "voice_service_uuid": self.voice_service_uuid,
            "voice_tx_uuid": self.voice_tx_uuid,
            "voice_audio_uuid": self.voice_audio_uuid,
            "voice_control_uuid": self.voice_control_uuid,
            "notes": self.notes,
            "buttons": [btn.to_dict() for btn in self.buttons[:MAX_BUTTONS_PER_PROFILE]],
        }

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> Optional["CustomRemoteProfile"]:
        if not isinstance(raw, Mapping):
            return None
        pid = str(raw.get("id") or "").strip().lower()
        if not _SAFE_ID_RE.fullmatch(pid):
            pid = f"remote-{uuid.uuid4().hex[:8]}"
        name = str(raw.get("name") or "Custom Remote").strip()[:64] or "Custom Remote"
        vpr = str(raw.get("vid_pid_rev") or "").strip().upper()
        if vpr and not _SAFE_VID_PID_RE.fullmatch(vpr):
            vpr = ""
        transport = str(raw.get("transport") or "raw_hid").strip().lower()
        if transport not in ("raw_hid", "ble_gatt", "hybrid"):
            transport = "raw_hid"
        buttons: List[CustomButtonBinding] = []
        seen_fp = set()
        for item in raw.get("buttons") or ():
            parsed = CustomButtonBinding.from_dict(item)
            if parsed is not None and parsed.fingerprint not in seen_fp:
                seen_fp.add(parsed.fingerprint)
                buttons.append(parsed)
            if len(buttons) >= MAX_BUTTONS_PER_PROFILE:
                break
        return cls(
            profile_id=pid,
            name=name,
            vid_pid_rev=vpr,
            transport=transport,
            voice_service_uuid=str(
                raw.get("voice_service_uuid") or atvv_protocol.VOICE_SERVICE_UUID
            ).strip()[:64],
            voice_tx_uuid=str(
                raw.get("voice_tx_uuid") or atvv_protocol.VOICE_TX_UUID
            ).strip()[:64],
            voice_audio_uuid=str(
                raw.get("voice_audio_uuid") or atvv_protocol.VOICE_AUDIO_UUID
            ).strip()[:64],
            voice_control_uuid=str(
                raw.get("voice_control_uuid") or atvv_protocol.VOICE_CONTROL_UUID
            ).strip()[:64],
            notes=str(raw.get("notes") or "").strip()[:240],
            buttons=buttons,
        )

    def find_button(self, fingerprint: str) -> Optional[CustomButtonBinding]:
        target = str(fingerprint or "").strip().lower()
        for btn in self.buttons:
            if btn.fingerprint == target:
                return btn
        return None


@dataclass
class CustomRemoteStoreData:
    enabled: bool = False
    active_profile_id: str = ""
    profiles: List[CustomRemoteProfile] = field(default_factory=list)

    def active_profile(self) -> Optional[CustomRemoteProfile]:
        for profile in self.profiles:
            if profile.profile_id == self.active_profile_id:
                return profile
        return self.profiles[0] if self.profiles else None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "enabled": bool(self.enabled),
            "active_profile_id": self.active_profile_id,
            "profiles": [p.to_dict() for p in self.profiles[:MAX_PROFILES]],
        }


def default_store() -> CustomRemoteStoreData:
    return CustomRemoteStoreData(enabled=False, active_profile_id="", profiles=[])


def load_store(root: Path) -> CustomRemoteStoreData:
    path = custom_remotes_path(root)
    if not path.is_file():
        return default_store()
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default_store()
    if not isinstance(raw, Mapping):
        return default_store()
    profiles: List[CustomRemoteProfile] = []
    seen_ids = set()
    for entry in raw.get("profiles") or ():
        parsed = CustomRemoteProfile.from_dict(entry)
        if parsed is not None and parsed.profile_id not in seen_ids:
            seen_ids.add(parsed.profile_id)
            profiles.append(parsed)
        if len(profiles) >= MAX_PROFILES:
            break
    active_id = str(raw.get("active_profile_id") or "").strip().lower()
    if active_id not in seen_ids:
        active_id = profiles[0].profile_id if profiles else ""
    return CustomRemoteStoreData(
        enabled=bool(raw.get("enabled", False)),
        active_profile_id=active_id,
        profiles=profiles,
    )


def save_store(root: Path, data: CustomRemoteStoreData) -> CustomRemoteStoreData:
    path = custom_remotes_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data.to_dict(), ensure_ascii=False, indent=2) + "\n"
    atomic_files.write_text_atomic(path, payload)
    return load_store(root)


def upsert_profile(
    root: Path,
    *,
    profile_id: str = "",
    name: str,
    vid_pid_rev: str = "",
    transport: str = "raw_hid",
    notes: str = "",
) -> CustomRemoteStoreData:
    store = load_store(root)
    clean_id = str(profile_id or "").strip().lower()
    if not _SAFE_ID_RE.fullmatch(clean_id):
        clean_id = f"remote-{uuid.uuid4().hex[:8]}"
    existing = next((p for p in store.profiles if p.profile_id == clean_id), None)
    clean_vpr = str(vid_pid_rev or "").strip().upper()
    if clean_vpr and not _SAFE_VID_PID_RE.fullmatch(clean_vpr):
        clean_vpr = ""
    if existing is not None:
        existing.name = str(name or existing.name).strip()[:64] or existing.name
        existing.vid_pid_rev = clean_vpr
        existing.transport = transport if transport in ("raw_hid", "ble_gatt", "hybrid") else existing.transport
        existing.notes = str(notes or "").strip()[:240]
    else:
        if len(store.profiles) >= MAX_PROFILES:
            raise ValueError("custom_remote_profile_limit_reached")
        store.profiles.append(
            CustomRemoteProfile(
                profile_id=clean_id,
                name=str(name or "Custom Remote").strip()[:64] or "Custom Remote",
                vid_pid_rev=clean_vpr,
                transport=transport if transport in ("raw_hid", "ble_gatt", "hybrid") else "raw_hid",
                notes=str(notes or "").strip()[:240],
            )
        )
    store.active_profile_id = clean_id
    return save_store(root, store)


def delete_profile(root: Path, profile_id: str) -> CustomRemoteStoreData:
    store = load_store(root)
    target = str(profile_id or "").strip().lower()
    store.profiles = [p for p in store.profiles if p.profile_id != target]
    if store.active_profile_id == target:
        store.active_profile_id = store.profiles[0].profile_id if store.profiles else ""
    if not store.profiles:
        store.enabled = False
    return save_store(root, store)


def upsert_button_binding(
    root: Path,
    profile_id: str,
    *,
    fingerprint: str,
    label: str,
    action: Mapping[str, Any],
    sample_hex: str = "",
    report_length: int = 0,
) -> CustomRemoteStoreData:
    store = load_store(root)
    profile = next((p for p in store.profiles if p.profile_id == str(profile_id).strip().lower()), None)
    if profile is None:
        raise ValueError("custom_remote_profile_not_found")
    binding = CustomButtonBinding.from_dict(
        {
            "fingerprint": fingerprint,
            "label": label,
            "action": dict(action),
            "sample_hex": sample_hex,
            "report_length": report_length,
        }
    )
    if binding is None:
        raise ValueError("invalid_button_fingerprint")
    replaced = False
    for idx, item in enumerate(profile.buttons):
        if item.fingerprint == binding.fingerprint:
            profile.buttons[idx] = binding
            replaced = True
            break
    if not replaced:
        if len(profile.buttons) >= MAX_BUTTONS_PER_PROFILE:
            raise ValueError("custom_remote_button_limit_reached")
        profile.buttons.append(binding)
    return save_store(root, store)


def remove_button_binding(
    root: Path, profile_id: str, fingerprint: str
) -> CustomRemoteStoreData:
    store = load_store(root)
    profile = next((p for p in store.profiles if p.profile_id == str(profile_id).strip().lower()), None)
    if profile is None:
        return store
    target = str(fingerprint or "").strip().lower()
    profile.buttons = [b for b in profile.buttons if b.fingerprint != target]
    return save_store(root, store)


def set_mapping_enabled(
    root: Path, enabled: bool, active_profile_id: Optional[str] = None
) -> CustomRemoteStoreData:
    store = load_store(root)
    if active_profile_id is not None:
        candidate = str(active_profile_id).strip().lower()
        if any(p.profile_id == candidate for p in store.profiles):
            store.active_profile_id = candidate
    store.enabled = bool(enabled) and bool(store.profiles)
    return save_store(root, store)


def export_rust_profile_json(profile: CustomRemoteProfile) -> str:
    """Export a clean Rust-ready JSON descriptor (no local identifiers)."""

    doc = {
        "schema": "hibiki-custom-remote/v1",
        "id": profile.profile_id,
        "name": profile.name,
        "vid_pid_rev": profile.vid_pid_rev,
        "transport": profile.transport,
        "atvv": {
            "service_uuid": profile.voice_service_uuid,
            "tx_uuid": profile.voice_tx_uuid,
            "audio_uuid": profile.voice_audio_uuid,
            "control_uuid": profile.voice_control_uuid,
        },
        "buttons": [
            {
                "fingerprint": b.fingerprint,
                "label": b.label,
                "report_length": b.report_length,
                "sample_hex": b.sample_hex,
                "action": b.action,
            }
            for b in profile.buttons
        ],
    }
    return json.dumps(doc, ensure_ascii=False, indent=2)
