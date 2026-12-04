"""Modular Offline ASR Engine Add-on manager (Lite → Full upgrade).

Lets a slim Lite Portable build download the offline speech-recognition
engine pack (``Hibiki-Offline-ASR-Addon-*-win64.zip`` containing
``faster_whisper``, ``ctranslate2``, ``tokenizers``, ``onnxruntime``, etc.)
from GitHub Releases, verify its SHA-256 digest, extract it safely under
``<config_root>/addons/offline-asr/``, and activate it dynamically on
``sys.path`` + Windows DLL search paths without reinstalling the app.
"""

from __future__ import annotations

import hashlib
import importlib
import importlib.util
import json
import logging
import os
import shutil
import sys
import tempfile
import threading
import zipfile
from pathlib import Path
from typing import Any, Callable, Optional

from . import application_update, i18n

_LOGGER = logging.getLogger(__name__)

ADDON_SUBDIR = Path("addons") / "offline-asr"
MANIFEST_FILENAME = "addon-manifest.json"
REQUIRED_MODULES = ("faster_whisper", "ctranslate2")
_DLL_SUBDIRS = (
    "",
    "ctranslate2",
    "onnxruntime/capi",
    "tokenizers",
    "av.libs",
    "numpy.libs",
)

_STATE_LOCK = threading.RLock()
_ACTIVE_PATHS: set[str] = set()
_DLL_HANDLES: dict[str, list[Any]] = {}


class OfflineAsrAddonError(RuntimeError):
    """Sanitized, user-facing failure while installing or loading the add-on."""


def addon_dir(config_root: Path) -> Path:
    """Return ``<config_root>/addons/offline-asr`` (portable ``data/addons/...``)."""

    return Path(config_root) / ADDON_SUBDIR


def is_bundled_engine_available() -> bool:
    """Return True when the base runtime already bundles faster-whisper + ctranslate2.

    Excludes paths activated dynamically by this module so Lite builds with an
    installed add-on are still accurately distinguished from bundled Full builds.
    """

    with _STATE_LOCK:
        active_snapshot = set(_ACTIVE_PATHS)
    for mod_name in REQUIRED_MODULES:
        spec = importlib.util.find_spec(mod_name)
        if spec is None:
            return False
        origin = getattr(spec, "origin", None) or ""
        locations = list(getattr(spec, "submodule_search_locations", None) or ())
        candidates = [origin, *locations]
        if active_snapshot and candidates:
            if all(
                any(
                    os.path.normcase(os.path.abspath(str(c))).startswith(
                        os.path.normcase(os.path.abspath(p))
                    )
                    for p in active_snapshot
                )
                for c in candidates
                if c
            ):
                return False
    return True


def is_addon_installed(config_root: Path) -> bool:
    """Return True when a valid extracted add-on exists under ``config_root``."""

    root = addon_dir(config_root)
    if not root.is_dir():
        return False
    has_fw = (root / "faster_whisper").is_dir() or (root / "faster_whisper.py").is_file()
    has_ct2 = (root / "ctranslate2").is_dir() or any(root.glob("ctranslate2*.pyd"))
    return has_fw and has_ct2


def read_addon_manifest(config_root: Path) -> dict[str, Any]:
    path = addon_dir(config_root) / MANIFEST_FILENAME
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def activate_addon(config_root: Path) -> bool:
    """Register the extracted add-on on ``sys.path`` and Windows DLL search paths."""

    root = addon_dir(config_root)
    if not is_addon_installed(config_root):
        return False
    key = os.path.normcase(os.path.abspath(str(root)))
    root_str = str(root.resolve())
    with _STATE_LOCK:
        if root_str not in sys.path:
            sys.path.insert(0, root_str)
        _ACTIVE_PATHS.add(root_str)
        if sys.platform == "win32" and hasattr(os, "add_dll_directory"):
            if key not in _DLL_HANDLES:
                handles: list[Any] = []
                for rel in _DLL_SUBDIRS:
                    candidate = (root / rel) if rel else root
                    if candidate.is_dir():
                        try:
                            handles.append(os.add_dll_directory(str(candidate)))
                        except OSError:
                            pass
                _DLL_HANDLES[key] = handles
        importlib.invalidate_caches()
    return True


def deactivate_addon(config_root: Path) -> None:
    """Remove the add-on path from ``sys.path`` and close DLL directory handles."""

    root = addon_dir(config_root)
    root_str = str(root.resolve())
    key = os.path.normcase(os.path.abspath(str(root)))
    with _STATE_LOCK:
        sys.path[:] = [
            p for p in sys.path
            if os.path.normcase(os.path.abspath(p)) != key
        ]
        _ACTIVE_PATHS.discard(root_str)
        handles = _DLL_HANDLES.pop(key, [])
        for handle in handles:
            try:
                handle.close()
            except Exception:  # noqa: BLE001
                pass
        importlib.invalidate_caches()


def is_offline_engine_ready(config_root: Path, *, enabled: bool = True) -> bool:
    """Return True if offline ASR can run (either bundled Full or active Add-on)."""

    if is_bundled_engine_available():
        return True
    if not enabled:
        return False
    return activate_addon(config_root)


def _safe_extract_zip(archive_path: Path, destination: Path) -> None:
    """Extract ZIP archive into ``destination`` while blocking zip-slip paths."""

    dest_resolved = destination.resolve()
    with zipfile.ZipFile(archive_path, "r") as zf:
        for info in zf.infolist():
            member_name = info.filename
            if not member_name or member_name.endswith("/"):
                continue
            # Reject drive letters, absolute paths, and parent traversals.
            norm = member_name.replace("\\", "/")
            if norm.startswith("/") or ":" in norm.split("/", 1)[0]:
                raise OfflineAsrAddonError("插件压缩包包含非法路径，已中止解压。")
            target = (dest_resolved / norm).resolve()
            if not target.is_relative_to(dest_resolved):
                raise OfflineAsrAddonError("插件压缩包包含越界路径，已中止解压。")
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst, length=256 * 1024)


def _flatten_single_top_dir(stage_dir: Path) -> Path:
    """If archive wraps everything in one top-level folder, return that folder."""

    entries = [p for p in stage_dir.iterdir() if p.name != "__MACOSX"]
    if len(entries) == 1 and entries[0].is_dir():
        inner = entries[0]
        if (inner / "faster_whisper").is_dir() or (inner / "ctranslate2").is_dir():
            return inner
    return stage_dir


def install_addon_from_github(
    config_root: Path,
    *,
    opener: Callable[..., Any] = application_update._default_open,
    timeout: float = 60.0,
    on_progress: Optional[Callable[[int, int], None]] = None,
    on_stage: Optional[Callable[[str], None]] = None,
    cancel_event: Any = None,
) -> dict[str, Any]:
    """Download, verify, extract, and activate the Offline ASR Add-on from GitHub."""

    if on_stage is not None:
        on_stage(i18n.t("正在从 GitHub 下载离线语音引擎插件…"))

    try:
        asset = application_update.resolve_latest_offline_asr_addon(
            opener=opener, timeout=min(timeout, 20.0)
        )
    except application_update.ApplicationUpdateError as exc:
        raise OfflineAsrAddonError(str(exc)) from exc

    target_root = addon_dir(config_root)
    target_root.parent.mkdir(parents=True, exist_ok=True)

    tmp_dir = Path(tempfile.mkdtemp(prefix="hibiki-addon-", dir=str(target_root.parent)))
    archive_path = tmp_dir / asset.name
    stage_dir = tmp_dir / "extracted"
    try:
        req = application_update._request(asset.download_url, "application/octet-stream")
        response = application_update._open_response(req, opener=opener, timeout=timeout)
        hasher = hashlib.sha256()
        received = 0
        total = asset.size
        try:
            application_update._require_https_host(
                application_update._response_url(response, asset.download_url),
                application_update._ALLOWED_NETWORK_HOSTS,
            )
            with archive_path.open("wb") as out:
                while True:
                    if cancel_event is not None and cancel_event.is_set():
                        raise OfflineAsrAddonError(i18n.t("取消下载"))
                    chunk = response.read(application_update.DOWNLOAD_CHUNK_BYTES)
                    if not chunk:
                        break
                    received += len(chunk)
                    if received > application_update.MAX_OFFLINE_ASR_ADDON_BYTES:
                        raise OfflineAsrAddonError("插件压缩包大小超出限制，已停止下载。")
                    hasher.update(chunk)
                    out.write(chunk)
                    if on_progress is not None:
                        on_progress(received, total)
        finally:
            application_update._close_response(response)

        actual_sha256 = hasher.hexdigest()
        if asset.sha256 is not None and actual_sha256 != asset.sha256.lower():
            raise OfflineAsrAddonError("插件压缩包 SHA-256 校验失败，已自动清理。")

        if on_stage is not None:
            on_stage(i18n.t("正在解压并校验离线语音引擎插件…"))

        stage_dir.mkdir(parents=True, exist_ok=True)
        _safe_extract_zip(archive_path, stage_dir)
        payload_root = _flatten_single_top_dir(stage_dir)

        has_fw = (payload_root / "faster_whisper").is_dir() or (payload_root / "faster_whisper.py").is_file()
        has_ct2 = (payload_root / "ctranslate2").is_dir() or any(payload_root.glob("ctranslate2*.pyd"))
        if not (has_fw and has_ct2):
            raise OfflineAsrAddonError("插件包内容不完整（缺少 faster_whisper 或 ctranslate2）。")

        manifest = {
            "name": asset.name,
            "version": asset.version_text,
            "sha256": actual_sha256,
            "size": received,
            "release_url": asset.release_url,
        }
        (payload_root / MANIFEST_FILENAME).write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        deactivate_addon(config_root)
        if target_root.exists():
            shutil.rmtree(target_root)
        shutil.move(str(payload_root), str(target_root))
        activate_addon(config_root)
        _LOGGER.info(
            "offline ASR add-on installed: version=%s size=%s path=%s",
            asset.version_text,
            received,
            target_root,
        )
        return manifest
    except OfflineAsrAddonError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise OfflineAsrAddonError(
            i18n.t("下载离线引擎插件失败，请检查网络或前往 GitHub 发布页。")
        ) from exc
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def uninstall_addon(config_root: Path) -> bool:
    """Deactivate and remove the extracted Offline ASR Add-on directory."""

    deactivate_addon(config_root)
    root = addon_dir(config_root)
    if not root.exists():
        return False
    shutil.rmtree(root)
    _LOGGER.info("offline ASR add-on uninstalled: path=%s", root)
    return True
