"""本機離線語音辨識：faster-whisper (CTranslate2) + MediaTek Breeze-ASR-26 INT8。

遙控器錄到的 16 kHz 單聲道 PCM 直接交給本機 Breeze-ASR-26 模型轉成文字（支援國語、
台語及中英夾雜，不需連網與 API 金鑰）。模型載入與辨識皆於背景執行緒完成，
不會阻塞 Raw Input / BLE 回呼。
"""

from __future__ import annotations

import array
import logging
import os
import queue
import ssl
import threading
import urllib.error
import urllib.request
import wave
from pathlib import Path
from typing import Callable, Optional, Tuple

from . import i18n, voice_dictionary, voice_edit, zh_tw_converter

_LOGGER = logging.getLogger(__name__)

MODEL_DISPLAY_NAME = "Breeze-ASR-26"
MODEL_DIR_NAME = "breeze-asr-26"
MODEL_FILE = "model.bin"
CONFIG_FILE = "config.json"
VOCABULARY_FILE = "vocabulary.json"
PREPROCESSOR_FILE = "preprocessor_config.json"
TOKENIZER_FILE = "tokenizer.json"

_PRIMARY_MODEL_FILES: Tuple[str, ...] = (
    MODEL_FILE,
    CONFIG_FILE,
    VOCABULARY_FILE,
    PREPROCESSOR_FILE,
)
MODEL_FILES: Tuple[str, ...] = (*_PRIMARY_MODEL_FILES, TOKENIZER_FILE)

SAMPLE_RATE = 16000
# Whisper pads inputs to 30 s; splitting longer audio into <=29 s clips avoids
# slower single-pass decoding and keeps latency consistent.
MAX_CHUNK_SECONDS = 29

_HUGGINGFACE_MODEL_URL = (
    "https://huggingface.co/weemed/Breeze-ASR-26-ct2/resolve/main"
)
_HF_MIRROR_MODEL_URL = (
    "https://hf-mirror.com/weemed/Breeze-ASR-26-ct2/resolve/main"
)

_HUGGINGFACE_TOKENIZER_URL = (
    "https://huggingface.co/openai/whisper-large-v2/resolve/main"
)
_HF_MIRROR_TOKENIZER_URL = (
    "https://hf-mirror.com/openai/whisper-large-v2/resolve/main"
)

# Taiwan default prioritizes Hugging Face official CDN, with mirror as fallback.
MODEL_BASE_URLS: Tuple[str, ...] = (
    _HUGGINGFACE_MODEL_URL,
    _HF_MIRROR_MODEL_URL,
)
MODEL_BASE_URLS_ZH_CN: Tuple[str, ...] = (
    _HF_MIRROR_MODEL_URL,
    _HUGGINGFACE_MODEL_URL,
)

TOKENIZER_BASE_URLS: Tuple[str, ...] = (
    _HUGGINGFACE_TOKENIZER_URL,
    _HF_MIRROR_TOKENIZER_URL,
)
TOKENIZER_BASE_URLS_ZH_CN: Tuple[str, ...] = (
    _HF_MIRROR_TOKENIZER_URL,
    _HUGGINGFACE_TOKENIZER_URL,
)

DOWNLOAD_TIMEOUT_SECONDS = 60.0


def model_base_urls_for_locale(locale: Optional[str] = None) -> Tuple[str, ...]:
    """Return ordered Breeze-ASR-26 CTranslate2 model URLs for the locale."""

    active = (
        i18n.normalize_locale(locale) if locale is not None else i18n.current_locale()
    )
    if active == i18n.LOCALE_ZH_CN:
        return MODEL_BASE_URLS_ZH_CN
    return MODEL_BASE_URLS


def tokenizer_base_urls_for_locale(locale: Optional[str] = None) -> Tuple[str, ...]:
    """Return ordered Whisper large-v2 tokenizer.json URLs for offline use."""

    active = (
        i18n.normalize_locale(locale) if locale is not None else i18n.current_locale()
    )
    if active == i18n.LOCALE_ZH_CN:
        return TOKENIZER_BASE_URLS_ZH_CN
    return TOKENIZER_BASE_URLS


class LocalAsrError(RuntimeError):
    """辨識未完成：模型未安裝、未錄到聲音、或無法辨識內容。"""


def model_dir(config_root: Path) -> Path:
    """模型放在配置目錄下，與紀錄檔、更新快取共用同一根路徑。"""

    return Path(config_root) / "models" / MODEL_DIR_NAME


def model_available(config_root: Path) -> bool:
    base = model_dir(config_root)
    return all((base / name).is_file() for name in MODEL_FILES)


def _ssl_context() -> Optional[ssl.SSLContext]:
    """Use OS certificate store via truststore when installed (helps on Windows)."""

    try:
        import truststore  # type: ignore[import-not-found]

        return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    except Exception:  # noqa: BLE001 - fall back to stdlib SSL context
        return None


def _download(url: str, destination: Path) -> None:
    """先寫 .part，下載完成再原子更名，避免半截檔案被誤判為已安裝。"""

    part = destination.with_name(destination.name + ".part")
    context = _ssl_context()
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "MoteDeck-TW/0.3"},
    )
    try:
        with urllib.request.urlopen(
            request, timeout=DOWNLOAD_TIMEOUT_SECONDS, context=context
        ) as response:
            with part.open("wb") as handle:
                while True:
                    chunk = response.read(1024 * 512)
                    if not chunk:
                        break
                    handle.write(chunk)
        part.replace(destination)
    except (urllib.error.URLError, OSError) as exc:
        try:
            part.unlink()
        except OSError:
            pass
        raise LocalAsrError(
            i18n.t("下载语音识别模型失败，请检查网络后重试")
        ) from exc


def _download_with_mirrors(
    filename: str,
    target: Path,
    base_urls: Tuple[str, ...],
) -> None:
    error: Optional[LocalAsrError] = None
    for base_url in base_urls:
        try:
            _download(f"{base_url}/{filename}", target)
            return
        except LocalAsrError as exc:
            error = exc
    if error is not None:
        raise error


def runtime_available() -> bool:
    """Return True when offline Breeze-ASR-26 runtime (faster-whisper + ctranslate2) is bundled."""

    import importlib.util

    return (
        importlib.util.find_spec("faster_whisper") is not None
        and importlib.util.find_spec("ctranslate2") is not None
    )


def install_model(config_root: Path, *, locale: Optional[str] = None) -> None:
    """下載 Breeze-ASR-26 CTranslate2 模型與離線 tokenizer；已存在的檔案會自動跳過。"""

    if not runtime_available():
        raise LocalAsrError(
            "目前為純雲端精簡版（Lite），未內建本機離線 Breeze-ASR-26 引擎；"
            "如需離線辨識請改下載完整版（Full）。"
        )
    base = model_dir(config_root)
    base.mkdir(parents=True, exist_ok=True)
    model_urls = model_base_urls_for_locale(locale)
    tokenizer_urls = tokenizer_base_urls_for_locale(locale)

    for name in _PRIMARY_MODEL_FILES:
        target = base / name
        if target.is_file():
            continue
        _download_with_mirrors(name, target, model_urls)

    tokenizer_target = base / TOKENIZER_FILE
    if not tokenizer_target.is_file():
        _download_with_mirrors(TOKENIZER_FILE, tokenizer_target, tokenizer_urls)

    if not model_available(config_root):
        raise LocalAsrError(i18n.t("语音识别模型下载不完整，请重试"))
    _LOGGER.info("local asr model installed (Breeze-ASR-26): %s", base)


def remove_model(config_root: Path) -> None:
    """移除 Breeze-ASR-26 模型檔案；目錄清空後一併刪除。"""

    base = model_dir(config_root)
    for name in MODEL_FILES:
        for candidate in (base / name, base / f"{name}.part"):
            try:
                candidate.unlink(missing_ok=True)
            except OSError as exc:
                raise LocalAsrError(
                    i18n.t("模型文件正在被占用，请重启软件后再卸载")
                ) from exc
    try:
        base.rmdir()
    except OSError:
        pass
    _LOGGER.info("local asr model removed: %s", base)


def pcm_to_samples(pcm: bytes) -> list:
    """16-bit 小端 PCM → [-1, 1] 浮點採樣串列。"""

    samples = array.array("h")
    samples.frombytes(pcm[: len(pcm) - (len(pcm) % 2)])
    return [value / 32768.0 for value in samples]


def pcm_to_float32_array(pcm: bytes, *, sample_rate: int = SAMPLE_RATE):
    """16-bit 小端 PCM → 16 kHz float32 1D numpy 陣列（faster-whisper 直接輸入）。"""

    import numpy as np

    usable = len(pcm) - (len(pcm) % 2)
    if usable <= 0:
        return np.zeros(0, dtype=np.float32)
    audio = np.frombuffer(pcm[:usable], dtype=np.int16).astype(np.float32) / 32768.0
    if sample_rate > 0 and sample_rate != SAMPLE_RATE and audio.size > 1:
        target_length = max(1, int(round(audio.size * SAMPLE_RATE / sample_rate)))
        old_idx = np.linspace(0.0, 1.0, num=audio.size, endpoint=True)
        new_idx = np.linspace(0.0, 1.0, num=target_length, endpoint=True)
        audio = np.interp(new_idx, old_idx, audio).astype(np.float32)
    return audio


def write_wav(path: Path, pcm: bytes, sample_rate: int = SAMPLE_RATE) -> None:
    """除錯用：把一段 PCM 存成 wav，方便重現辨識問題。"""

    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        handle.writeframes(pcm)


def _select_device_and_compute_type() -> Tuple[str, str]:
    """Use CUDA GPU automatically when available, otherwise CPU INT8."""

    try:
        import ctranslate2

        if ctranslate2.get_cuda_device_count() > 0:
            return ("cuda", "int8_float16")
    except Exception:  # noqa: BLE001 - CPU fallback
        pass
    return ("cpu", "int8")


class LocalSpeechClient:
    """懶載入 Breeze-ASR-26 (CTranslate2) 模型，之後重複使用同一實例。"""

    def __init__(self, config_root: Path) -> None:
        self._config_root = Path(config_root)
        self._model = None
        self._lock = threading.Lock()

    def transcribe(
        self,
        pcm: bytes,
        *,
        sample_rate: int = SAMPLE_RATE,
        output_script: str = "zh-TW",
    ) -> str:
        if not pcm:
            raise LocalAsrError(i18n.t("没有录到声音"))
        audio = pcm_to_float32_array(pcm, sample_rate=sample_rate)
        if audio.size == 0:
            raise LocalAsrError(i18n.t("没有录到声音"))
        model = self._ensure_model()
        dict_entries = voice_dictionary.load_entries(self._config_root)
        prompt_terms = voice_dictionary.build_prompt_terms(dict_entries)

        chunk_samples = MAX_CHUNK_SECONDS * SAMPLE_RATE
        pieces: list[str] = []
        offset = 0
        total = int(audio.size)
        norm_script = str(output_script or "zh-TW").strip().casefold().replace("_", "-")
        while offset < total:
            chunk = audio[offset : offset + chunk_samples]
            offset += chunk_samples
            transcribe_kwargs = {
                "task": "transcribe",
                "beam_size": 1,
                "vad_filter": False,
                "condition_on_previous_text": False,
            }
            if norm_script in {"zh-tw", "tw", "zh-cn", "cn"}:
                transcribe_kwargs["language"] = "zh"
            elif norm_script in {"en", "english"}:
                transcribe_kwargs["task"] = "translate"
            elif norm_script in {"ja", "jp", "japanese"}:
                transcribe_kwargs["language"] = "ja"
            if prompt_terms:
                transcribe_kwargs["initial_prompt"] = f"常用詞彙：{prompt_terms}"
            segments, _info = model.transcribe(chunk, **transcribe_kwargs)
            for seg in segments:
                seg_text = str(getattr(seg, "text", "") or "").strip()
                if seg_text:
                    pieces.append(seg_text)

        text = "".join(pieces).strip()
        if not text:
            raise LocalAsrError(i18n.t("没有听清内容"))
        if str(output_script).strip().casefold() in {"zh-tw", "zh_tw", "tw"}:
            text = zh_tw_converter.to_zh_tw(
                text, convert_idioms=True, speech_mode=True
            )
        if dict_entries:
            text = voice_dictionary.apply_replacements(text, dict_entries)
        return text

    def _ensure_model(self):
        with self._lock:
            if self._model is not None:
                return self._model
            base = model_dir(self._config_root)
            if not model_available(self._config_root):
                raise LocalAsrError(i18n.t("本地语音模型还没准备好"))
            from . import offline_asr_addon

            offline_asr_addon.activate_addon(self._config_root)
            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:
                raise LocalAsrError(
                    i18n.t(
                        "纯云端精简版（点击开关下载插件）"
                    )
                ) from exc

            cpu_threads = max(2, min(4, os.cpu_count() or 4))
            device, compute_type = _select_device_and_compute_type()
            try:
                self._model = WhisperModel(
                    str(base),
                    device=device,
                    compute_type=compute_type,
                    cpu_threads=cpu_threads,
                    local_files_only=True,
                )
            except Exception:  # noqa: BLE001 - fall back to CPU INT8 if CUDA fails
                if device == "cpu":
                    raise
                _LOGGER.info(
                    "CUDA initialization failed for Breeze-ASR-26; falling back to CPU INT8"
                )
                self._model = WhisperModel(
                    str(base),
                    device="cpu",
                    compute_type="int8",
                    cpu_threads=cpu_threads,
                    local_files_only=True,
                )
            _LOGGER.info(
                "local asr model loaded (Breeze-ASR-26, device=%s): %s",
                device,
                base,
            )
            return self._model


class LocalAsrRunner:
    """背景執行緒做辨識，完成後將結果交給回呼（回呼在 worker 執行緒中執行）。"""

    def __init__(
        self, config_root: Path, client: Optional[LocalSpeechClient] = None
    ) -> None:
        self._client = client or LocalSpeechClient(config_root)
        self._queue: "queue.Queue[Optional[Tuple[str, bytes, str, Callable[[str, Optional[str]], None], str]]]" = (
            queue.Queue()
        )
        self._thread = threading.Thread(target=self._run, name="local-asr", daemon=True)
        self._thread.start()

    def submit(
        self,
        pcm: bytes,
        *,
        on_result: Callable[[str, Optional[str]], None],
        output_script: str = "zh-TW",
    ) -> None:
        """排隊辨識一段錄音；呼叫端立即返回。"""

        self._queue.put(
            ("transcribe", bytes(pcm), "", on_result, str(output_script or "zh-TW"))
        )

    def submit_edit(
        self,
        pcm: bytes,
        original_text: str,
        *,
        on_result: Callable[[str, Optional[str]], None],
        output_script: str = "zh-TW",
    ) -> None:
        """排隊辨識修改指令並套用本地規則修改 ``original_text``。"""

        self._queue.put(
            (
                "edit",
                bytes(pcm),
                str(original_text or ""),
                on_result,
                str(output_script or "zh-TW"),
            )
        )

    def _run(self) -> None:
        while True:
            item = self._queue.get()
            if item is None:
                return
            kind, pcm, original_text, on_result, output_script = item
            text = ""
            error: Optional[str] = None
            try:
                spoken = self._client.transcribe(pcm, output_script=output_script)
                if kind == "edit":
                    result = voice_edit.apply_local_edit_command(original_text, spoken)
                    if result.matched:
                        text = result.new_text
                    else:
                        error = i18n.t("未识别为修改指令，已保留原句")
                else:
                    text = spoken
            except LocalAsrError as exc:
                error = str(exc)
            except BaseException as exc:  # noqa: BLE001 - 不能拖垮背景執行緒
                error = i18n.t("语音识别出错")
                _LOGGER.warning("local asr error: error_type=%s", type(exc).__name__)
            try:
                on_result(text, error)
            except BaseException as exc:  # noqa: BLE001 - 回呼異常也不能結束執行緒
                _LOGGER.warning(
                    "local asr callback error: error_type=%s", type(exc).__name__
                )

    def close(self) -> None:
        self._queue.put(None)
