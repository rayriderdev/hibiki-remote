"""Experimental BLE GATT & Win32 Raw Input tester + runtime custom-remote mapper.

Lets users inspect arbitrary paired Bluetooth / HID remotes (any VID/PID/REV or
firmware), view GATT services & ATVV voice packets, learn physical button
fingerprints, and execute mapped HiBiKi actions via ``custom_remotes.json``.

Privacy contract: raw WinRT/HID device identifiers stay strictly in memory
indexed by opaque SHA-256 references and are never written to config or logs.
"""

from __future__ import annotations

import asyncio
import ctypes
from ctypes import wintypes
import hashlib
import logging
import re
import sys
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import atvv_protocol, atvv_session, custom_remote_store, key_mapping

_logger = logging.getLogger("hibiki.custom_remote")

_HID_SERVICE_UUID = "00001812-0000-1000-8000-00805f9b34fb"
_DIS_SERVICE_UUID = "0000180a-0000-1000-8000-00805f9b34fb"
_BATTERY_SERVICE_UUID = "0000180f-0000-1000-8000-00805f9b34fb"
_GAP_SERVICE_UUID = "00001800-0000-1000-8000-00805f9b34fb"
_GATT_SERVICE_UUID = "00001801-0000-1000-8000-00805f9b34fb"
_XIAOMI_VOICE_SERVICE_UUIDS = frozenset({
    "0000fe8f-0000-1000-8000-00805f9b34fb",
    "00000001-0000-1000-8000-00805f9b34fb",
})
_MODEL_NUMBER_UUID = "00002a24-0000-1000-8000-00805f9b34fb"
_FIRMWARE_REV_UUID = "00002a26-0000-1000-8000-00805f9b34fb"
_HARDWARE_REV_UUID = "00002a27-0000-1000-8000-00805f9b34fb"
_SOFTWARE_REV_UUID = "00002a28-0000-1000-8000-00805f9b34fb"
_MANUFACTURER_UUID = "00002a29-0000-1000-8000-00805f9b34fb"
_PNP_ID_UUID = "00002a50-0000-1000-8000-00805f9b34fb"
_BATTERY_LEVEL_UUID = "00002a19-0000-1000-8000-00805f9b34fb"
_LAST_SCAN_ERROR: str = ""

_PNP_RE = re.compile(
    r"(?:dev_vid&[0-9a-f]{2}|vid_)([0-9a-f]{4})"
    r"(?:_pid&|&pid_)([0-9a-f]{4})"
    r"(?:(?:_rev&|&rev_)([0-9a-f]{4}))?",
    re.I,
)

# In-memory map: opaque ref -> WinRT DeviceInformation.id (never persisted).
_BLE_REF_LOCK = threading.Lock()
_BLE_REF_MAP: Dict[str, str] = {}


def _opaque_ref(raw_id: str) -> str:
    return hashlib.sha256(b"hibiki-custom-remote-ref\0" + raw_id.encode("utf-8")).hexdigest()[:16]


def parse_vid_pid_rev(device_path: str) -> str:
    """Extract normalized ``VID:PID`` or ``VID:PID:REV`` from a Windows device path."""

    match = _PNP_RE.search(str(device_path or ""))
    if not match:
        return ""
    vid, pid, rev = match.group(1).upper(), match.group(2).upper(), match.group(3)
    if rev:
        return f"{vid}:{pid}:{rev.upper()}"
    return f"{vid}:{pid}"


def is_neutral_hid_report(payload: bytes) -> bool:
    """Whether a raw HID input report represents 'all keys released'."""

    if not payload:
        return True
    if all(b == 0 for b in payload):
        return True
    # Common Windows Raw Input Consumer / Keyboard report: [report_id, 0, 0, ...]
    if len(payload) >= 2 and all(b == 0 for b in payload[1:]):
        # Single-byte report [code] has len == 1 so it won't enter this branch;
        # for >=2 bytes, if byte 0 is a small report ID (1..15) and rest are zero,
        # treat as neutral release UNLESS it is a 2-byte [code, 0] vendor keycode.
        if len(payload) >= 3 and payload[0] in (1, 2, 3, 4):
            return True
    return False


def make_hid_fingerprint(usage_page: int, usage: int, payload: bytes) -> str:
    """Build a deterministic button fingerprint for a non-neutral HID report."""

    raw_hex = payload.hex()
    return f"hid:{int(usage_page) & 0xFFFF:04x}:{int(usage) & 0xFFFF:04x}:{raw_hex}"


def make_vk_fingerprint(vkey: int) -> str:
    """Build a deterministic button fingerprint for a raw keyboard virtual key."""

    return f"vk:{int(vkey) & 0xFF:02x}"


@dataclass(frozen=True)
class CapturedRemoteEvent:
    timestamp: float
    kind: str  # "hid" | "keyboard"
    vid_pid_rev: str
    usage_page: int
    usage: int
    fingerprint: str
    raw_hex: str
    report_length: int
    pressed: bool


def _format_gatt_props(props_int: int) -> str:
    flags = []
    bits = (
        (0x02, "Read"),
        (0x04, "WriteNoResp"),
        (0x08, "Write"),
        (0x10, "Notify"),
        (0x20, "Indicate"),
    )
    for mask, name in bits:
        if props_int & mask:
            flags.append(name)
    return "/".join(flags) or f"0x{props_int:02x}"


def last_scan_error() -> str:
    return _LAST_SCAN_ERROR


def _read_winrt_buffer(buf: Any) -> bytes:
    """Safely extract bytes from a WinRT IBuffer across winrt 3.x builds."""

    if buf is None:
        return b""
    try:
        from winrt.windows.storage.streams import DataReader

        length = int(getattr(buf, "length", 0) or 0)
        if length <= 0:
            return b""
        reader = DataReader.from_buffer(buf)
        try:
            data = bytearray(length)
            reader.read_bytes(data)
            return bytes(data)
        finally:
            try:
                reader.close()
            except Exception:
                pass
    except Exception:
        try:
            return bytes(buf)
        except Exception:
            return b""


def _parse_pnp_id(raw: bytes) -> str:
    """Decode BLE DIS PnP ID (0x2A50, 7 bytes) into ``VID:PID:REV``."""

    if len(raw) < 7:
        return ""
    vid = int.from_bytes(raw[1:3], "little")
    pid = int.from_bytes(raw[3:5], "little")
    rev = int.from_bytes(raw[5:7], "little")
    return f"{vid:04X}:{pid:04X}:{rev:04X}"


def _extract_is_connected(props: Any) -> bool:
    """Read ``System.Devices.Aep.IsConnected`` from WinRT DeviceInformation.properties."""

    if props is None:
        return False
    val = None
    try:
        if hasattr(props, "get"):
            val = props.get("System.Devices.Aep.IsConnected")
        elif hasattr(props, "has_key") and props.has_key("System.Devices.Aep.IsConnected"):
            val = props.lookup("System.Devices.Aep.IsConnected")
    except Exception:
        return False
    if val is None:
        return False
    if isinstance(val, bool):
        return val
    try:
        from winrt.system import unbox_boolean

        return bool(unbox_boolean(val))
    except Exception:
        return bool(val)


def scan_paired_ble_devices() -> List[Dict[str, Any]]:
    """Enumerate all paired or connected Windows BLE devices without persisting raw IDs."""

    global _LAST_SCAN_ERROR
    _LAST_SCAN_ERROR = ""
    if sys.platform != "win32":
        return []

    async def _scan() -> List[Dict[str, Any]]:
        # XRBM-024: winrt 3.2.1 requires explicit foundation/collections imports before awaiting.
        import winrt.windows.foundation  # noqa: F401
        import winrt.windows.foundation.collections  # noqa: F401
        from winrt.windows.devices.bluetooth import (
            BluetoothConnectionStatus,
            BluetoothLEDevice,
        )
        from winrt.windows.devices.enumeration import DeviceInformation

        selectors = [
            BluetoothLEDevice.get_device_selector_from_pairing_state(True),
            BluetoothLEDevice.get_device_selector_from_connection_status(
                BluetoothConnectionStatus.CONNECTED
            ),
        ]
        seen_ids: Dict[str, Dict[str, Any]] = {}
        new_map: Dict[str, str] = {}
        for idx, selector in enumerate(selectors):
            try:
                infos = await asyncio.wait_for(
                    DeviceInformation.find_all_async_aqs_filter_and_additional_properties(
                        selector, ["System.Devices.Aep.IsConnected"]
                    ),
                    6.0,
                )
            except Exception:
                try:
                    infos = await asyncio.wait_for(
                        DeviceInformation.find_all_async_aqs_filter(selector),
                        6.0,
                    )
                except Exception:
                    continue
            for info in infos:
                dev_id = str(getattr(info, "id", "") or "")
                if not dev_id:
                    continue
                ref = _opaque_ref(dev_id)
                new_map[ref] = dev_id
                name = str(getattr(info, "name", "") or "").strip() or "Unnamed BLE Device"
                connected = (idx == 1) or _extract_is_connected(getattr(info, "properties", None))
                existing = seen_ids.get(dev_id)
                if existing is not None:
                    existing["connected"] = existing["connected"] or connected
                    continue
                seen_ids[dev_id] = {
                    "ref": ref,
                    "name": name,
                    "connected": connected,
                    "vid_pid_rev": parse_vid_pid_rev(dev_id),
                }
        with _BLE_REF_LOCK:
            _BLE_REF_MAP.update(new_map)
        results = list(seen_ids.values())
        results.sort(key=lambda r: (not r["connected"], r["name"].lower()))
        return results

    try:
        return asyncio.run(_scan())
    except Exception as exc:
        _LAST_SCAN_ERROR = f"{type(exc).__name__}: {exc}"
        _logger.warning("BLE scan failed: error_type=%s", type(exc).__name__)
        return []


def probe_ble_gatt(ref: str) -> Dict[str, Any]:
    """Connect to any paired/connected BLE device by opaque ref and inspect its full GATT tree."""

    if sys.platform != "win32":
        return {"ok": False, "error": "windows_only", "services": []}
    with _BLE_REF_LOCK:
        dev_id = _BLE_REF_MAP.get(str(ref or "").strip())
    if not dev_id:
        return {"ok": False, "error": "device_ref_not_found", "services": []}

    async def _probe() -> Dict[str, Any]:
        # Load all WinRT projections required to await GATT operations & read IBuffer values.
        import winrt.windows.foundation  # noqa: F401
        import winrt.windows.foundation.collections  # noqa: F401
        import winrt.windows.storage.streams  # noqa: F401
        from winrt.windows.devices.bluetooth import (
            BluetoothCacheMode,
            BluetoothConnectionStatus,
            BluetoothLEDevice,
        )
        from winrt.windows.devices.bluetooth.genericattributeprofile import (  # noqa: F401
            GattCharacteristicProperties,
            GattCommunicationStatus,
        )

        device = await asyncio.wait_for(BluetoothLEDevice.from_id_async(dev_id), 6.0)
        if device is None:
            return {"ok": False, "error": "device_open_failed", "services": []}
        services_out: List[Dict[str, Any]] = []
        has_hid = False
        has_atvv = False
        has_xiaomi_voice = False
        model_number = ""
        firmware_rev = ""
        hardware_rev = ""
        software_rev = ""
        manufacturer = ""
        pnp_vid_pid_rev = ""
        battery_percent: Optional[int] = None
        notify_chars = 0
        cache_mode_used = "UNCACHED"
        try:
            conn_status = (
                "connected"
                if getattr(device, "connection_status", None) == BluetoothConnectionStatus.CONNECTED
                else "disconnected"
            )
            svc_res = None
            raw_services = []
            last_status = -1
            for mode_label, cache_mode, timeout_s in (
                ("UNCACHED", BluetoothCacheMode.UNCACHED, 6.0),
                ("CACHED", BluetoothCacheMode.CACHED, 4.0),
            ):
                try:
                    cand = await asyncio.wait_for(
                        device.get_gatt_services_with_cache_mode_async(cache_mode),
                        timeout_s,
                    )
                    last_status = int(cand.status)
                    cand_svcs = list(cand.services)
                    if last_status == 0 and cand_svcs:
                        svc_res = cand
                        raw_services = cand_svcs
                        cache_mode_used = mode_label
                        break
                    for s in cand_svcs:
                        try:
                            s.close()
                        except Exception:
                            pass
                except Exception:
                    continue

            if svc_res is None or not raw_services:
                return {
                    "ok": False,
                    "error": f"gatt_unavailable_status_{last_status} ({conn_status}，請先按一下遙控器任意鍵喚醒後再試)",
                    "services": [],
                }

            pref_cache = (
                BluetoothCacheMode.UNCACHED
                if cache_mode_used == "UNCACHED"
                else BluetoothCacheMode.CACHED
            )
            for service in raw_services:
                try:
                    suuid = str(service.uuid).lower()
                    if suuid == _HID_SERVICE_UUID:
                        has_hid = True
                    elif suuid == atvv_protocol.VOICE_SERVICE_UUID.lower():
                        has_atvv = True
                    elif suuid in _XIAOMI_VOICE_SERVICE_UUIDS:
                        has_xiaomi_voice = True

                    chars_out: List[Dict[str, Any]] = []
                    ch_list = []
                    for ch_mode in (
                        (pref_cache, BluetoothCacheMode.CACHED)
                        if pref_cache != BluetoothCacheMode.CACHED
                        else (BluetoothCacheMode.CACHED,)
                    ):
                        try:
                            ch_res = await asyncio.wait_for(
                                service.get_characteristics_with_cache_mode_async(ch_mode),
                                4.0,
                            )
                            if int(ch_res.status) == 0:
                                ch_list = list(ch_res.characteristics)
                                if ch_list:
                                    break
                        except Exception:
                            continue

                    for ch in ch_list:
                        cuuid = str(ch.uuid).lower()
                        props_val = int(ch.characteristic_properties)
                        if (
                            suuid not in (_GAP_SERVICE_UUID, _GATT_SERVICE_UUID, _DIS_SERVICE_UUID, _BATTERY_SERVICE_UUID)
                            and (props_val & 0x30)
                        ):
                            notify_chars += 1
                        chars_out.append(
                            {
                                "uuid": cuuid,
                                "handle": int(ch.attribute_handle),
                                "properties": _format_gatt_props(props_val),
                                "props_raw": props_val,
                            }
                        )
                        if suuid == _DIS_SERVICE_UUID and cuuid in (
                            _MODEL_NUMBER_UUID,
                            _FIRMWARE_REV_UUID,
                            _HARDWARE_REV_UUID,
                            _SOFTWARE_REV_UUID,
                            _MANUFACTURER_UUID,
                            _PNP_ID_UUID,
                        ):
                            try:
                                rd = await asyncio.wait_for(
                                    ch.read_value_with_cache_mode_async(BluetoothCacheMode.CACHED),
                                    2.5,
                                )
                                if int(rd.status) == 0:
                                    raw = _read_winrt_buffer(rd.value)
                                    if cuuid == _PNP_ID_UUID:
                                        pnp_vid_pid_rev = _parse_pnp_id(raw)
                                    else:
                                        txt = raw.decode("utf-8", errors="ignore").strip("\x00 ").strip()
                                        if cuuid == _MODEL_NUMBER_UUID:
                                            model_number = txt
                                        elif cuuid == _FIRMWARE_REV_UUID:
                                            firmware_rev = txt
                                        elif cuuid == _HARDWARE_REV_UUID:
                                            hardware_rev = txt
                                        elif cuuid == _SOFTWARE_REV_UUID:
                                            software_rev = txt
                                        elif cuuid == _MANUFACTURER_UUID:
                                            manufacturer = txt
                            except Exception:
                                pass
                        elif suuid == _BATTERY_SERVICE_UUID and cuuid == _BATTERY_LEVEL_UUID:
                            try:
                                rd = await asyncio.wait_for(
                                    ch.read_value_with_cache_mode_async(BluetoothCacheMode.CACHED),
                                    2.0,
                                )
                                if int(rd.status) == 0:
                                    raw = _read_winrt_buffer(rd.value)
                                    if raw:
                                        battery_percent = int(raw[0])
                            except Exception:
                                pass
                    services_out.append(
                        {
                            "uuid": suuid,
                            "handle": int(service.attribute_handle),
                            "characteristics": chars_out,
                        }
                    )
                finally:
                    try:
                        service.close()
                    except Exception:
                        pass
            return {
                "ok": True,
                "name": str(getattr(device, "name", "") or ""),
                "connection_status": conn_status,
                "cache_mode": cache_mode_used,
                "has_hid": has_hid,
                "has_atvv": has_atvv,
                "has_xiaomi_voice": has_xiaomi_voice,
                "notify_chars": notify_chars,
                "manufacturer": manufacturer,
                "model_number": model_number,
                "firmware_rev": firmware_rev,
                "hardware_rev": hardware_rev,
                "software_rev": software_rev,
                "pnp_vid_pid_rev": pnp_vid_pid_rev,
                "battery_percent": battery_percent,
                "services": services_out,
            }
        finally:
            try:
                device.close()
            except Exception:
                pass

    try:
        return asyncio.run(_probe())
    except Exception as exc:
        _logger.warning("BLE GATT probe failed: error_type=%s", type(exc).__name__)
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}", "services": []}


def read_active_remote_dis_info(profile_hint: str = "") -> Dict[str, str]:
    """Read cached BLE Device Information (manufacturer, model, firmware, PnP) for the active remote."""

    if sys.platform != "win32":
        return {}
    devices = scan_paired_ble_devices()
    if not devices:
        return {}
    hint = str(profile_hint or "").strip().lower()
    target = None
    for row in devices:
        name_l = str(row.get("name") or "").lower()
        if "chromecast" in hint and ("chromecast" in name_l or "google" in name_l):
            target = row
            break
        if "xiaomi" in hint and ("xiaomi" in name_l or "mi rc" in name_l or "rc00" in name_l or "小米" in name_l):
            target = row
            break
    if target is None:
        connected = [r for r in devices if r.get("connected")]
        target = connected[0] if connected else devices[0]
    ref = str(target.get("ref") or "")
    if not ref:
        return {}
    res = probe_ble_gatt(ref)
    if not isinstance(res, dict) or not res.get("ok"):
        return {}
    return {
        "name": str(res.get("name") or ""),
        "manufacturer": str(res.get("manufacturer") or ""),
        "model_number": str(res.get("model_number") or ""),
        "firmware_rev": str(res.get("firmware_rev") or ""),
        "hardware_rev": str(res.get("hardware_rev") or ""),
        "pnp_vid_pid_rev": str(res.get("pnp_vid_pid_rev") or ""),
    }


_DIS_CACHE_FILENAME = "remote_dis_cache.json"
_DIS_CACHE_LOCK = threading.Lock()
_DIS_MEM_CACHE: Dict[str, str] = {}


def is_oem_manufacturer(profile: str, manufacturer: str) -> bool:
    """Return True when ``manufacturer`` matches the OEM vendor for ``profile``."""

    mfr = str(manufacturer or "").strip().casefold()
    if not mfr:
        return True
    prof = str(profile or "").strip().casefold()
    if "chromecast" in prof:
        return "google" in mfr
    if "xiaomi" in prof:
        return "xiaomi" in mfr or mfr == "mi" or mfr.startswith("mi ")
    return False


def save_cached_remote_dis_info(config_root: Optional[Path], info: Dict[str, Any]) -> None:
    """Persist non-identifying DIS metadata (manufacturer & firmware) for cross-process UI display."""

    if not isinstance(info, dict):
        return
    clean = {
        "manufacturer": str(info.get("manufacturer") or "").strip()[:128],
        "firmware_rev": str(info.get("firmware_rev") or "").strip()[:128],
    }
    if not clean["manufacturer"] and not clean["firmware_rev"]:
        return
    with _DIS_CACHE_LOCK:
        _DIS_MEM_CACHE.update(clean)
    if config_root is None:
        return
    try:
        import json

        path = Path(config_root) / _DIS_CACHE_FILENAME
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(clean, ensure_ascii=False), encoding="utf-8")
    except Exception:  # noqa: BLE001 - best effort UI cache
        pass


def load_cached_remote_dis_info(config_root: Optional[Path]) -> Dict[str, str]:
    """Read cached DIS manufacturer/firmware metadata without touching BLE."""

    if config_root is not None:
        try:
            import json

            path = Path(config_root) / _DIS_CACHE_FILENAME
            if path.is_file():
                doc = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(doc, dict):
                    res = {
                        "manufacturer": str(doc.get("manufacturer") or "").strip(),
                        "firmware_rev": str(doc.get("firmware_rev") or "").strip(),
                    }
                    with _DIS_CACHE_LOCK:
                        _DIS_MEM_CACHE.update(res)
                    return res
        except Exception:  # noqa: BLE001 - best effort UI cache
            pass
    with _DIS_CACHE_LOCK:
        return dict(_DIS_MEM_CACHE)


class BleAtvvVoiceProbe:
    """Interactive live probe for a BLE device's ATVV (or custom) voice GATT service."""

    def __init__(self, on_log: Callable[[str], None]) -> None:
        self._on_log = on_log
        self._stop_event = threading.Event()
        self._cmd_queue: "queue.Queue[bytes]" = __import__("queue").Queue(maxsize=16)
        self._thread: Optional[threading.Thread] = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(
        self,
        ref: str,
        *,
        service_uuid: str = atvv_protocol.VOICE_SERVICE_UUID,
        tx_uuid: str = atvv_protocol.VOICE_TX_UUID,
        audio_uuid: str = atvv_protocol.VOICE_AUDIO_UUID,
        control_uuid: str = atvv_protocol.VOICE_CONTROL_UUID,
    ) -> bool:
        self.stop()
        with _BLE_REF_LOCK:
            dev_id = _BLE_REF_MAP.get(str(ref or "").strip())
        if not dev_id or sys.platform != "win32":
            self._on_log("找不到已掃描的 BLE 裝置參考，請先重新掃描。")
            return False
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._worker,
            args=(dev_id, service_uuid, tx_uuid, audio_uuid, control_uuid),
            name="hibiki-ble-voice-probe",
            daemon=True,
        )
        self._thread.start()
        return True

    def send_command(self, payload: bytes) -> bool:
        if not self.running:
            return False
        try:
            self._cmd_queue.put_nowait(bytes(payload))
            return True
        except Exception:
            return False

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=3.0)
        self._thread = None

    def _worker(
        self,
        dev_id: str,
        service_uuid: str,
        tx_uuid: str,
        audio_uuid: str,
        control_uuid: str,
    ) -> None:
        try:
            asyncio.run(self._run_async(dev_id, service_uuid, tx_uuid, audio_uuid, control_uuid))
        except Exception as exc:
            self._on_log(f"ATVV 探測結束：{type(exc).__name__}")

    async def _run_async(
        self,
        dev_id: str,
        service_uuid: str,
        tx_uuid: str,
        audio_uuid: str,
        control_uuid: str,
    ) -> None:
        import winrt.windows.foundation  # noqa: F401
        import winrt.windows.foundation.collections  # noqa: F401
        import winrt.windows.storage.streams  # noqa: F401
        from winrt.windows.devices.bluetooth import BluetoothCacheMode, BluetoothLEDevice
        from winrt.windows.devices.bluetooth.genericattributeprofile import (
            GattCharacteristicProperties,
            GattClientCharacteristicConfigurationDescriptorValue as CccdValue,
            GattWriteOption,
        )
        from winrt.windows.storage.streams import DataWriter

        device = await asyncio.wait_for(BluetoothLEDevice.from_id_async(dev_id), 6.0)
        if device is None:
            self._on_log("無法開啟 BLE 裝置。")
            return
        opened_services = []
        tokens = []
        subscribed = []
        decoder = atvv_session.ATVVSession(gain_db=10.0)
        audio_packets = 0
        audio_bytes = 0
        last_audio_log = 0.0
        tx = None
        write_opt = GattWriteOption.WRITE_WITHOUT_RESPONSE
        try:
            # 1) 優先尋找指定語音服務（預設 Google ATVV AB5E0001），支援 UNCACHED→CACHED 降級。
            atvv_service = None
            for cache_mode in (BluetoothCacheMode.UNCACHED, BluetoothCacheMode.CACHED):
                try:
                    res = await asyncio.wait_for(
                        device.get_gatt_services_for_uuid_with_cache_mode_async(
                            uuid.UUID(service_uuid), cache_mode
                        ),
                        5.0,
                    )
                    svcs = list(res.services)
                    if int(res.status) == 0 and svcs:
                        atvv_service = svcs[0]
                        for extra in svcs[1:]:
                            try:
                                extra.close()
                            except Exception:
                                pass
                        break
                except Exception:
                    continue

            if atvv_service is not None:
                opened_services.append(atvv_service)
                cmap = {}
                for cache_mode in (BluetoothCacheMode.UNCACHED, BluetoothCacheMode.CACHED):
                    try:
                        ch_res = await asyncio.wait_for(
                            atvv_service.get_characteristics_with_cache_mode_async(cache_mode),
                            5.0,
                        )
                        if int(ch_res.status) == 0 and ch_res.characteristics:
                            cmap = {str(c.uuid).lower(): c for c in ch_res.characteristics}
                            break
                    except Exception:
                        continue
                tx = cmap.get(tx_uuid.lower())
                audio_ch = cmap.get(audio_uuid.lower())
                ctl_ch = cmap.get(control_uuid.lower())
                if tx and audio_ch and ctl_ch:
                    write_opt = (
                        GattWriteOption.WRITE_WITH_RESPONSE
                        if (int(tx.characteristic_properties) & int(GattCharacteristicProperties.WRITE))
                        else GattWriteOption.WRITE_WITHOUT_RESPONSE
                    )

                    def _on_ctl(_s, args):
                        try:
                            raw = _read_winrt_buffer(args.characteristic_value)
                            ev = decoder.handle_control(raw)
                            self._on_log(
                                f"[CTL] {raw.hex(' ').upper()} ({len(raw)}B) -> {type(ev).__name__}"
                            )
                        except Exception as exc:
                            self._on_log(f"[CTL] 解析異常: {type(exc).__name__}")

                    def _on_aud(_s, args):
                        nonlocal audio_packets, audio_bytes, last_audio_log
                        try:
                            raw = _read_winrt_buffer(args.characteristic_value)
                            audio_packets += 1
                            audio_bytes += len(raw)
                            samples = decoder.handle_audio(raw)
                            now = time.monotonic()
                            if now - last_audio_log >= 0.5:
                                last_audio_log = now
                                peak = max((abs(v) for v in samples), default=0)
                                self._on_log(
                                    f"[AUD] 累計 {audio_packets} 幀 / {audio_bytes}B (本幀 {len(raw)}B, PCM峰值={peak})"
                                )
                        except Exception:
                            pass

                    tokens.append((ctl_ch, ctl_ch.add_value_changed(_on_ctl)))
                    tokens.append((audio_ch, audio_ch.add_value_changed(_on_aud)))
                    for label, ch in (("CTL", ctl_ch), ("AUD", audio_ch)):
                        st = await asyncio.wait_for(
                            ch.write_client_characteristic_configuration_descriptor_async(
                                CccdValue.NOTIFY
                            ),
                            5.0,
                        )
                        if int(st) == 0:
                            subscribed.append(ch)
                        self._on_log(
                            f"訂閱 ATVV {label} (h={int(ch.attribute_handle)}): status={int(st)}"
                        )
                    self._on_log("ATVV 語音探測已就緒！請按遙控器語音鍵，或點擊上方指令測試。")
                else:
                    atvv_service = None

            # 2) 若非 ATVV 遙控器（任何其他廠牌/韌體版本），自動進入通用 GATT 監聽模式：
            # 掃描全部非標準服務，訂閱所有 Notify / Indicate 特徵值並即時印出封包！
            if atvv_service is None:
                self._on_log("此裝置未暴露標準 Google ATVV (AB5E0001)，切換為「通用 GATT 封包監聽模式」…")
                all_svcs = []
                for cache_mode in (BluetoothCacheMode.UNCACHED, BluetoothCacheMode.CACHED):
                    try:
                        res = await asyncio.wait_for(
                            device.get_gatt_services_with_cache_mode_async(cache_mode),
                            6.0,
                        )
                        svcs = list(res.services)
                        if int(res.status) == 0 and svcs:
                            all_svcs = svcs
                            break
                        for s in svcs:
                            try:
                                s.close()
                            except Exception:
                                pass
                    except Exception:
                        continue
                if not all_svcs:
                    self._on_log("無法讀取此裝置的任何 GATT 服務，請按一下遙控器喚醒連線後重試。")
                    return
                opened_services.extend(all_svcs)
                skip_svcs = {
                    _GAP_SERVICE_UUID,
                    _GATT_SERVICE_UUID,
                    _DIS_SERVICE_UUID,
                    _BATTERY_SERVICE_UUID,
                }
                for svc in all_svcs:
                    suuid = str(svc.uuid).lower()
                    if suuid in skip_svcs:
                        continue
                    ch_list = []
                    for cache_mode in (BluetoothCacheMode.UNCACHED, BluetoothCacheMode.CACHED):
                        try:
                            ch_res = await asyncio.wait_for(
                                svc.get_characteristics_with_cache_mode_async(cache_mode),
                                4.0,
                            )
                            if int(ch_res.status) == 0 and ch_res.characteristics:
                                ch_list = list(ch_res.characteristics)
                                break
                        except Exception:
                            continue
                    for ch in ch_list:
                        props_val = int(ch.characteristic_properties)
                        cuuid = str(ch.uuid).lower()
                        short_id = cuuid[:8].upper()
                        handle = int(ch.attribute_handle)
                        if tx is None and (
                            props_val
                            & (
                                int(GattCharacteristicProperties.WRITE)
                                | int(GattCharacteristicProperties.WRITE_WITHOUT_RESPONSE)
                            )
                        ):
                            tx = ch
                            write_opt = (
                                GattWriteOption.WRITE_WITH_RESPONSE
                                if (props_val & int(GattCharacteristicProperties.WRITE))
                                else GattWriteOption.WRITE_WITHOUT_RESPONSE
                            )
                            self._on_log(f"已鎖定通用寫入通道 TX={short_id} (h={handle})")
                        if props_val & (
                            int(GattCharacteristicProperties.NOTIFY)
                            | int(GattCharacteristicProperties.INDICATE)
                        ):
                            cccd_val = (
                                CccdValue.NOTIFY
                                if (props_val & int(GattCharacteristicProperties.NOTIFY))
                                else CccdValue.INDICATE
                            )

                            def _make_cb(label_id: str, ch_handle: int):
                                def _cb(_s, args):
                                    raw = _read_winrt_buffer(args.characteristic_value)
                                    self._on_log(
                                        f"[GATT {label_id} h={ch_handle}] {raw.hex(' ').upper()} ({len(raw)}B)"
                                    )

                                return _cb

                            tokens.append((ch, ch.add_value_changed(_make_cb(short_id, handle))))
                            try:
                                st = await asyncio.wait_for(
                                    ch.write_client_characteristic_configuration_descriptor_async(
                                        cccd_val
                                    ),
                                    3.0,
                                )
                                if int(st) == 0:
                                    subscribed.append(ch)
                                self._on_log(f"訂閱通用特徵 {short_id} (h={handle}): status={int(st)}")
                            except Exception as exc:
                                self._on_log(f"訂閱 {short_id} 跳過: {type(exc).__name__}")
                if not subscribed:
                    self._on_log("未成功訂閱任何 Notify 特徵值（若為純 HID 遙控器，請使用下方「開始按鍵監聽」）。")
                    return
                self._on_log(f"通用 GATT 監聽已就緒（已訂閱 {len(subscribed)} 個通道）！請按遙控器任意鍵觀察封包。")

            while not self._stop_event.is_set():
                try:
                    cmd = self._cmd_queue.get_nowait()
                except Exception:
                    cmd = None
                if cmd is not None:
                    if tx is None:
                        self._on_log("[TX] 此裝置目前沒有可寫入的 GATT TX 特徵值。")
                    else:
                        writer = DataWriter()
                        try:
                            writer.write_bytes(cmd)
                            wr = await asyncio.wait_for(
                                tx.write_value_with_result_and_option_async(
                                    writer.detach_buffer(), write_opt
                                ),
                                3.0,
                            )
                            self._on_log(f"[TX] {cmd.hex(' ').upper()} -> status={int(wr.status)}")
                        finally:
                            writer.close()
                await asyncio.sleep(0.05)
        finally:
            for ch, tok in tokens:
                try:
                    ch.remove_value_changed(tok)
                except Exception:
                    pass
            for ch in subscribed:
                try:
                    await asyncio.wait_for(
                        ch.write_client_characteristic_configuration_descriptor_async(CccdValue.NONE),
                        2.0,
                    )
                except Exception:
                    pass
            for svc in opened_services:
                try:
                    svc.close()
                except Exception:
                    pass
            try:
                device.close()
            except Exception:
                pass


# ---------------------------------------------------------------------------
# Win32 Raw Input HID + Keyboard Live Monitor (no elevation required)
# ---------------------------------------------------------------------------

_WM_INPUT = 0x00FF
_WM_DESTROY = 0x0002
_WM_QUIT = 0x0012
_HWND_MESSAGE = -3
_RIDEV_INPUTSINK = 0x00000100
_RID_INPUT = 0x10000003
_RIDI_DEVICENAME = 0x20000007
_RIDI_DEVICEINFO = 0x2000000B
_RIM_TYPEKEYBOARD = 1
_RIM_TYPEHID = 2
_RI_KEY_BREAK = 0x01


class _RAWINPUTDEVICE(ctypes.Structure):
    _fields_ = [
        ("usUsagePage", wintypes.USHORT),
        ("usUsage", wintypes.USHORT),
        ("dwFlags", wintypes.DWORD),
        ("hwndTarget", wintypes.HWND),
    ]


class _RAWINPUTHEADER(ctypes.Structure):
    _fields_ = [
        ("dwType", wintypes.DWORD),
        ("dwSize", wintypes.DWORD),
        ("hDevice", wintypes.HANDLE),
        ("wParam", wintypes.WPARAM),
    ]


class _RAWKEYBOARD(ctypes.Structure):
    _fields_ = [
        ("MakeCode", wintypes.USHORT),
        ("Flags", wintypes.USHORT),
        ("Reserved", wintypes.USHORT),
        ("VKey", wintypes.USHORT),
        ("Message", wintypes.UINT),
        ("ExtraInformation", wintypes.ULONG),
    ]


class _RID_DEVICE_INFO_HID(ctypes.Structure):
    _fields_ = [
        ("dwVendorId", wintypes.DWORD),
        ("dwProductId", wintypes.DWORD),
        ("dwVersionNumber", wintypes.DWORD),
        ("usUsagePage", wintypes.USHORT),
        ("usUsage", wintypes.USHORT),
    ]


class _RID_DEVICE_INFO_UNION(ctypes.Union):
    _fields_ = [
        ("hid", _RID_DEVICE_INFO_HID),
        ("pad", ctypes.c_byte * 32),
    ]


class _RID_DEVICE_INFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("dwType", wintypes.DWORD),
        ("u", _RID_DEVICE_INFO_UNION),
    ]


_WNDPROC_TYPE = ctypes.WINFUNCTYPE(
    ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
)


class _WNDCLASSEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("style", wintypes.UINT),
        ("lpfnWndProc", _WNDPROC_TYPE),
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


class RawHidMonitor:
    """Background Win32 Raw Input listener for generic HID / Consumer / Keyboard remotes."""

    def __init__(
        self,
        on_event: Callable[[CapturedRemoteEvent], None],
        *,
        include_keyboard: bool = False,
    ) -> None:
        self._on_event = on_event
        self._include_keyboard = bool(include_keyboard)
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._hwnd: Optional[int] = None
        self._device_meta_cache: Dict[int, Tuple[str, int, int]] = {}
        self._active_hid_fp: Dict[int, str] = {}
        self._wndproc_ref = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> bool:
        if sys.platform != "win32":
            return False
        if self.running:
            return True
        self._stop_event.clear()
        self._device_meta_cache.clear()
        self._active_hid_fp.clear()
        self._thread = threading.Thread(
            target=self._run_loop, name="hibiki-custom-raw-hid", daemon=True
        )
        self._thread.start()
        return True

    def stop(self) -> None:
        self._stop_event.set()
        hwnd = self._hwnd
        if hwnd and sys.platform == "win32":
            try:
                ctypes.windll.user32.PostMessageW(hwnd, _WM_QUIT, 0, 0)
            except Exception:
                pass
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2.5)
        self._thread = None
        self._hwnd = None

    def _device_meta(self, user32, hdevice: int) -> Tuple[str, int, int]:
        cached = self._device_meta_cache.get(hdevice)
        if cached is not None:
            return cached
        vpr = ""
        usage_page = 0
        usage = 0
        try:
            size = wintypes.UINT(0)
            user32.GetRawInputDeviceInfoW(hdevice, _RIDI_DEVICENAME, None, ctypes.byref(size))
            if 0 < size.value < 2048:
                buf = ctypes.create_unicode_buffer(size.value)
                if user32.GetRawInputDeviceInfoW(hdevice, _RIDI_DEVICENAME, buf, ctypes.byref(size)) > 0:
                    vpr = parse_vid_pid_rev(buf.value)
            info = _RID_DEVICE_INFO()
            info.cbSize = ctypes.sizeof(_RID_DEVICE_INFO)
            isize = wintypes.UINT(info.cbSize)
            if user32.GetRawInputDeviceInfoW(hdevice, _RIDI_DEVICEINFO, ctypes.byref(info), ctypes.byref(isize)) > 0:
                if info.dwType == _RIM_TYPEHID:
                    usage_page = int(info.u.hid.usUsagePage)
                    usage = int(info.u.hid.usUsage)
                    if not vpr and info.u.hid.dwVendorId:
                        vpr = (
                            f"{info.u.hid.dwVendorId & 0xFFFF:04X}:"
                            f"{info.u.hid.dwProductId & 0xFFFF:04X}:"
                            f"{info.u.hid.dwVersionNumber & 0xFFFF:04X}"
                        )
        except Exception:
            pass
        result = (vpr, usage_page, usage)
        self._device_meta_cache[hdevice] = result
        return result

    def _run_loop(self) -> None:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        user32.DefWindowProcW.argtypes = (
            wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
        )
        user32.DefWindowProcW.restype = ctypes.c_ssize_t
        user32.GetRawInputData.argtypes = (
            wintypes.HANDLE, wintypes.UINT, ctypes.c_void_p,
            ctypes.POINTER(wintypes.UINT), wintypes.UINT,
        )
        user32.GetRawInputData.restype = wintypes.UINT
        user32.GetRawInputDeviceInfoW.argtypes = (
            wintypes.HANDLE, wintypes.UINT, ctypes.c_void_p,
            ctypes.POINTER(wintypes.UINT),
        )
        user32.GetRawInputDeviceInfoW.restype = wintypes.UINT

        class_name = f"HibikiCustomRemoteRawHid_{threading.get_ident()}"

        def _wndproc(hwnd, msg, wparam, lparam):
            if msg == _WM_INPUT:
                self._handle_wm_input(user32, lparam)
                return 0
            if msg == _WM_DESTROY:
                user32.PostQuitMessage(0)
                return 0
            return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

        self._wndproc_ref = _WNDPROC_TYPE(_wndproc)
        hinstance = kernel32.GetModuleHandleW(None)
        wc = _WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(_WNDCLASSEXW)
        wc.lpfnWndProc = self._wndproc_ref
        wc.hInstance = hinstance
        wc.lpszClassName = class_name
        atom = user32.RegisterClassExW(ctypes.byref(wc))
        if not atom:
            return
        hwnd = user32.CreateWindowExW(
            0, class_name, "", 0, 0, 0, 0, 0,
            wintypes.HWND(_HWND_MESSAGE), None, hinstance, None,
        )
        if not hwnd:
            user32.UnregisterClassW(class_name, hinstance)
            return
        self._hwnd = int(hwnd)
        try:
            devices = [
                _RAWINPUTDEVICE(0x0C, 0x01, _RIDEV_INPUTSINK, hwnd),  # Consumer Control
                _RAWINPUTDEVICE(0x01, 0x80, _RIDEV_INPUTSINK, hwnd),  # System Control
            ]
            if self._include_keyboard:
                devices.append(_RAWINPUTDEVICE(0x01, 0x06, _RIDEV_INPUTSINK, hwnd))
            arr = (_RAWINPUTDEVICE * len(devices))(*devices)
            user32.RegisterRawInputDevices(arr, len(devices), ctypes.sizeof(_RAWINPUTDEVICE))

            msg = wintypes.MSG()
            while not self._stop_event.is_set():
                ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if ret <= 0:
                    break
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        finally:
            try:
                user32.DestroyWindow(hwnd)
            except Exception:
                pass
            try:
                user32.UnregisterClassW(class_name, hinstance)
            except Exception:
                pass
            self._hwnd = None

    def _handle_wm_input(self, user32, lparam: int) -> None:
        size = wintypes.UINT(0)
        hdr_size = ctypes.sizeof(_RAWINPUTHEADER)
        if user32.GetRawInputData(lparam, _RID_INPUT, None, ctypes.byref(size), hdr_size) != 0:
            return
        if size.value <= hdr_size or size.value > 4096:
            return
        raw_buf = (ctypes.c_ubyte * size.value)()
        if user32.GetRawInputData(lparam, _RID_INPUT, raw_buf, ctypes.byref(size), hdr_size) != size.value:
            return
        header = _RAWINPUTHEADER.from_buffer(raw_buf)
        hdev = int(header.hDevice or 0)
        if hdev == 0:
            return  # Skip software-injected input events.
        now = time.monotonic()
        if header.dwType == _RIM_TYPEHID:
            if size.value < hdr_size + 8:
                return
            dw_size_hid = int.from_bytes(bytes(raw_buf[hdr_size:hdr_size + 4]), "little")
            dw_count = int.from_bytes(bytes(raw_buf[hdr_size + 4:hdr_size + 8]), "little")
            if dw_size_hid <= 0 or dw_count <= 0:
                return
            vpr, usage_page, usage = self._device_meta(user32, hdev)
            offset = hdr_size + 8
            for _ in range(min(dw_count, 8)):
                if offset + dw_size_hid > size.value:
                    break
                payload = bytes(raw_buf[offset:offset + dw_size_hid])
                offset += dw_size_hid
                if is_neutral_hid_report(payload):
                    prev_fp = self._active_hid_fp.pop(hdev, None)
                    if prev_fp:
                        self._emit(
                            CapturedRemoteEvent(
                                timestamp=now,
                                kind="hid",
                                vid_pid_rev=vpr,
                                usage_page=usage_page,
                                usage=usage,
                                fingerprint=prev_fp,
                                raw_hex=payload.hex(),
                                report_length=len(payload),
                                pressed=False,
                            )
                        )
                    continue
                fp = make_hid_fingerprint(usage_page, usage, payload)
                if self._active_hid_fp.get(hdev) == fp:
                    continue  # Ignore hold repeats of the same report.
                self._active_hid_fp[hdev] = fp
                self._emit(
                    CapturedRemoteEvent(
                        timestamp=now,
                        kind="hid",
                        vid_pid_rev=vpr,
                        usage_page=usage_page,
                        usage=usage,
                        fingerprint=fp,
                        raw_hex=payload.hex(),
                        report_length=len(payload),
                        pressed=True,
                    )
                )
        elif header.dwType == _RIM_TYPEKEYBOARD and self._include_keyboard:
            if size.value < hdr_size + ctypes.sizeof(_RAWKEYBOARD):
                return
            kb = _RAWKEYBOARD.from_buffer(raw_buf, hdr_size)
            pressed = not bool(kb.Flags & _RI_KEY_BREAK)
            vpr, _, _ = self._device_meta(user32, hdev)
            fp = make_vk_fingerprint(kb.VKey)
            self._emit(
                CapturedRemoteEvent(
                    timestamp=now,
                    kind="keyboard",
                    vid_pid_rev=vpr,
                    usage_page=0x01,
                    usage=0x06,
                    fingerprint=fp,
                    raw_hex=f"{kb.VKey:02x}",
                    report_length=1,
                    pressed=pressed,
                )
            )

    def _emit(self, event: CapturedRemoteEvent) -> None:
        try:
            self._on_event(event)
        except Exception as exc:
            _logger.warning("custom remote event callback failed: error_type=%s", type(exc).__name__)


def execute_custom_action(action: key_mapping.ButtonAction) -> bool:
    """Execute one mapped HiBiKi ``ButtonAction`` from a custom remote profile."""

    from . import action_executor, win32_input

    kind = action.kind
    if kind == key_mapping.ActionKind.DISABLED:
        return False
    direct_map = {
        key_mapping.ActionKind.ESCAPE: win32_input.send_escape,
        key_mapping.ActionKind.RETURN: win32_input.send_return,
        key_mapping.ActionKind.ARROW_UP: win32_input.send_arrow_up,
        key_mapping.ActionKind.ARROW_DOWN: win32_input.send_arrow_down,
        key_mapping.ActionKind.ARROW_LEFT: win32_input.send_arrow_left,
        key_mapping.ActionKind.ARROW_RIGHT: win32_input.send_arrow_right,
        key_mapping.ActionKind.DELETE_BACKWARD: win32_input.send_delete_backward,
        key_mapping.ActionKind.SHOW_DESKTOP: win32_input.send_show_desktop,
        key_mapping.ActionKind.CONTEXT_MENU: win32_input.send_context_menu,
        key_mapping.ActionKind.APP_SWITCHER: win32_input.send_app_switcher,
        key_mapping.ActionKind.SYSTEM_VOLUME_UP: win32_input.send_volume_up,
        key_mapping.ActionKind.SYSTEM_VOLUME_DOWN: win32_input.send_volume_down,
        key_mapping.ActionKind.SYSTEM_VOLUME_MUTE: win32_input.send_volume_mute,
        key_mapping.ActionKind.PLAY_PAUSE: win32_input.send_play_pause,
    }
    fn = direct_map.get(kind)
    if fn is not None:
        fn()
        return True
    if kind == key_mapping.ActionKind.KEY_COMBO and action.keys:
        win32_input.send_key_combo_tap(action.keys)
        return True
    if kind == key_mapping.ActionKind.MOUSE_LEFT_CLICK:
        win32_input.send_mouse_button_click("left")
        return True
    if kind == key_mapping.ActionKind.MOUSE_RIGHT_CLICK:
        win32_input.send_mouse_button_click("right")
        return True
    if kind == key_mapping.ActionKind.MOUSE_MIDDLE_CLICK:
        win32_input.send_mouse_button_click("middle")
        return True
    if action_executor.is_application_action(action):
        action_executor.open_configured_application(action)
        return True
    return False


class CustomRemoteMapperRuntime:
    """Executes learned ``custom_remotes.json`` button bindings live in the background."""

    def __init__(
        self,
        config_root: Path,
        *,
        on_action: Optional[Callable[[key_mapping.ButtonAction], bool]] = None,
    ) -> None:
        self._root = Path(config_root)
        self._lock = threading.RLock()
        self._store = custom_remote_store.load_store(self._root)
        self._monitor: Optional[RawHidMonitor] = None
        self._on_action = on_action or execute_custom_action

    def reload(self) -> bool:
        with self._lock:
            self._store = custom_remote_store.load_store(self._root)
            if self._store.enabled and self._store.active_profile() is not None:
                if self._monitor is None or not self._monitor.running:
                    self._monitor = RawHidMonitor(self._on_event, include_keyboard=False)
                    return self._monitor.start()
                return True
            self.stop()
            return False

    def stop(self) -> None:
        with self._lock:
            mon, self._monitor = self._monitor, None
        if mon is not None:
            mon.stop()

    def _on_event(self, event: CapturedRemoteEvent) -> None:
        if not event.pressed:
            return
        with self._lock:
            if not self._store.enabled:
                return
            profile = self._store.active_profile()
            if profile is None:
                return
            if profile.vid_pid_rev and event.vid_pid_rev:
                if not event.vid_pid_rev.startswith(profile.vid_pid_rev[:9]):
                    return
            binding = profile.find_button(event.fingerprint)
            if binding is None:
                return
            try:
                action = key_mapping.ButtonAction.from_dict(binding.action)
            except Exception:
                return
        if action.kind == key_mapping.ActionKind.DISABLED:
            return
        try:
            if self._on_action(action):
                _logger.info("custom remote mapped button executed: kind=%s", action.kind.value)
        except Exception as exc:
            _logger.warning("custom remote mapped action failed: error_type=%s", type(exc).__name__)
