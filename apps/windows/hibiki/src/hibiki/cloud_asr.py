"""Cloud AI speech-to-text client for direct Traditional Chinese dictation.

Supports:
- Google Gemini API (``gemini-2.5-flash`` default) via ``generateContent``
- Groq Whisper API (``whisper-large-v3-turbo`` default)
- OpenAI Transcription API (``gpt-4o-mini-transcribe`` default)
- Any custom OpenAI-compatible ``/audio/transcriptions`` endpoint

Pure Python standard library (``urllib.request``, ``wave``, ``json``,
``base64``) — zero extra third-party runtime dependencies. API keys are kept
in a dedicated local secret file under ``config_root`` (protected by Windows
DPAPI when available), never persisted in ``config.json``, never logged, and
never bundled by ``log_export.py``.
"""

from __future__ import annotations

import base64
import ctypes
import io
import json
import logging
import os
import queue
import re
import ssl
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
import uuid
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from . import __version__, i18n, voice_dictionary, voice_edit, zh_tw_converter

_LOGGER = logging.getLogger(__name__)

SAMPLE_RATE = 16000
REQUEST_TIMEOUT_SECONDS = 30.0
SECRET_FILENAME = "cloud_asr_secret.json"
_USER_AGENT = f"MoteDeck/{__version__}"


def _ssl_context() -> Optional[ssl.SSLContext]:
    """Use the Windows OS certificate store via truststore when available.

    Python 3.13 / OpenSSL 3 enforces strict X.509 checks that reject some
    Windows enterprise/proxy root CAs when using the bundled cert store.
    """

    try:
        import truststore  # type: ignore[import-not-found]

        return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    except Exception:  # noqa: BLE001 - fall back to stdlib SSL context
        return None

PROVIDER_GEMINI = "gemini"
PROVIDER_GROQ = "groq"
PROVIDER_OPENAI = "openai"
PROVIDER_CUSTOM = "custom"
VALID_PROVIDERS: Tuple[str, ...] = (
    PROVIDER_GEMINI,
    PROVIDER_GROQ,
    PROVIDER_OPENAI,
    PROVIDER_CUSTOM,
)
DEFAULT_PROVIDER = PROVIDER_GEMINI

OUTPUT_SCRIPT_ZH_TW = "zh-TW"
OUTPUT_SCRIPT_ZH_CN = "zh-CN"
OUTPUT_SCRIPT_EN = "en"
OUTPUT_SCRIPT_JA = "ja"
OUTPUT_SCRIPT_RAW = "raw"
VALID_OUTPUT_SCRIPTS: Tuple[str, ...] = (
    OUTPUT_SCRIPT_ZH_TW,
    OUTPUT_SCRIPT_ZH_CN,
    OUTPUT_SCRIPT_EN,
    OUTPUT_SCRIPT_JA,
    OUTPUT_SCRIPT_RAW,
)
DEFAULT_OUTPUT_SCRIPT = OUTPUT_SCRIPT_ZH_TW

OUTPUT_SCRIPT_BADGES: Dict[str, str] = {
    OUTPUT_SCRIPT_ZH_TW: "繁中",
    OUTPUT_SCRIPT_ZH_CN: "简中",
    OUTPUT_SCRIPT_EN: "EN",
    OUTPUT_SCRIPT_JA: "日本語",
    OUTPUT_SCRIPT_RAW: "原文",
}

OUTPUT_SCRIPT_LABELS: Dict[str, str] = {
    OUTPUT_SCRIPT_ZH_TW: "繁體中文",
    OUTPUT_SCRIPT_ZH_CN: "简体中文",
    OUTPUT_SCRIPT_EN: "English",
    OUTPUT_SCRIPT_JA: "日本語",
    OUTPUT_SCRIPT_RAW: "原文",
}

DEFAULT_OUTPUT_CYCLE_ENABLED: Tuple[str, ...] = (
    OUTPUT_SCRIPT_ZH_TW,
    OUTPUT_SCRIPT_ZH_CN,
    OUTPUT_SCRIPT_EN,
    OUTPUT_SCRIPT_JA,
)


def output_script_label(script: object) -> str:
    """Return full display label for an ASR output script."""

    code = normalize_output_script(script)
    if code == OUTPUT_SCRIPT_RAW:
        return i18n.t("原文")
    return OUTPUT_SCRIPT_LABELS.get(code, "繁體中文")


def default_output_cycle() -> List[Dict[str, object]]:
    """Return the default ordered output-language cycle configuration.

    Default enabled rotation is strictly: 繁中 → 简中 → 英文 → 日文;
    ``raw`` (原文) is available in the list so users can opt into it.
    """

    return [
        {"code": code, "enabled": code in DEFAULT_OUTPUT_CYCLE_ENABLED}
        for code in VALID_OUTPUT_SCRIPTS
    ]


def normalize_output_cycle(raw: object) -> List[Dict[str, object]]:
    """Normalize a user-configured output-language cycle list.

    - Preserves valid user ordering and enabled flags.
    - Deduplicates codes and appends any missing valid scripts at the end.
    - Guarantees at least one script remains enabled.
    """

    items: List[Dict[str, object]] = []
    seen = set()
    if isinstance(raw, (list, tuple)):
        for entry in raw:
            if isinstance(entry, dict):
                raw_code = entry.get("code")
                if not isinstance(raw_code, str) or not raw_code.strip():
                    continue
                code = normalize_output_script(raw_code)
                # Guard against unknown strings collapsing to default zh-TW twice.
                cleaned = raw_code.strip().replace("_", "-").casefold()
                if cleaned not in {
                    "zh-tw", "tw", "hant", "zh-hant",
                    "zh-cn", "cn", "hans", "zh-hans",
                    "en", "en-us", "en-gb", "english",
                    "ja", "ja-jp", "jp", "japanese",
                    "raw", "auto", "none",
                }:
                    continue
                enabled = bool(entry.get("enabled", True))
            elif isinstance(entry, str) and entry.strip():
                cleaned = entry.strip().replace("_", "-").casefold()
                if cleaned not in {
                    "zh-tw", "tw", "hant", "zh-hant",
                    "zh-cn", "cn", "hans", "zh-hans",
                    "en", "en-us", "en-gb", "english",
                    "ja", "ja-jp", "jp", "japanese",
                    "raw", "auto", "none",
                }:
                    continue
                code = normalize_output_script(entry)
                enabled = True
            else:
                continue
            if code in seen:
                continue
            seen.add(code)
            items.append({"code": code, "enabled": enabled})

    for code in VALID_OUTPUT_SCRIPTS:
        if code not in seen:
            seen.add(code)
            items.append(
                {
                    "code": code,
                    "enabled": code in DEFAULT_OUTPUT_CYCLE_ENABLED if not raw else False,
                }
            )

    if not any(bool(item["enabled"]) for item in items):
        items[0]["enabled"] = True
    return items


def enabled_output_cycle_scripts(raw: object) -> List[str]:
    """Return the ordered list of enabled output scripts for cycling."""

    normalized = normalize_output_cycle(raw)
    enabled = [str(item["code"]) for item in normalized if bool(item["enabled"])]
    return enabled or [DEFAULT_OUTPUT_SCRIPT]


def next_output_script(current: object, cycle_raw: object) -> str:
    """Return the next enabled output script in the configured cycle order."""

    enabled = enabled_output_cycle_scripts(cycle_raw)
    active = normalize_output_script(current)
    try:
        idx = enabled.index(active)
    except ValueError:
        return enabled[0]
    return enabled[(idx + 1) % len(enabled)]

DEFAULT_MODELS: Dict[str, str] = {
    PROVIDER_GEMINI: "gemini-3.5-transcribe",
    PROVIDER_GROQ: "whisper-large-v3-turbo",
    PROVIDER_OPENAI: "gpt-4o-mini-transcribe",
    PROVIDER_CUSTOM: "whisper-1",
}

PROVIDER_MODELS: Dict[str, Tuple[str, ...]] = {
    PROVIDER_GEMINI: (
        "gemini-3.5-transcribe",
        "gemini-3.5-flash-lite",
        "gemini-2.5-flash-lite",
        "gemini-2.5-flash",
    ),
    PROVIDER_GROQ: (
        "whisper-large-v3-turbo",
        "whisper-large-v3",
    ),
    PROVIDER_OPENAI: (
        "gpt-4o-mini-transcribe",
        "gpt-4o-transcribe",
        "whisper-1",
    ),
    PROVIDER_CUSTOM: (
        "whisper-1",
    ),
}

DEFAULT_ENDPOINTS: Dict[str, str] = {
    PROVIDER_GEMINI: "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
    PROVIDER_GROQ: "https://api.groq.com/openai/v1/audio/transcriptions",
    PROVIDER_OPENAI: "https://api.openai.com/v1/audio/transcriptions",
    PROVIDER_CUSTOM: "",
}

DEFAULT_CHAT_MODELS: Dict[str, str] = {
    PROVIDER_GEMINI: "gemini-3.5-flash-lite",
    PROVIDER_GROQ: "qwen/qwen3.8-27b",
    PROVIDER_OPENAI: "gpt-4o-mini",
}

DEFAULT_CHAT_MODEL_CANDIDATES: Dict[str, Tuple[str, ...]] = {
    PROVIDER_GEMINI: (
        "gemini-3.5-flash-lite",
        "gemini-2.5-flash-lite",
    ),
    PROVIDER_GROQ: (
        "qwen/qwen3.8-27b",
        "openai/gpt-oss-20b",
        "openai/gpt-oss-120b",
    ),
    PROVIDER_OPENAI: (
        "gpt-4o-mini",
        "gpt-4.1-mini",
    ),
}


def provider_model_presets(provider: object) -> Tuple[str, ...]:
    """Return recommended model IDs for one cloud ASR provider."""

    return PROVIDER_MODELS.get(
        normalize_provider(provider), PROVIDER_MODELS[DEFAULT_PROVIDER]
    )


def is_gemini_transcribe_model(model: str) -> bool:
    """Return True when ``model`` is a dedicated Gemini transcription model."""

    return "transcribe" in str(model or "").strip().casefold()

DEFAULT_CHAT_ENDPOINTS: Dict[str, str] = {
    PROVIDER_GROQ: "https://api.groq.com/openai/v1/chat/completions",
    PROVIDER_OPENAI: "https://api.openai.com/openai/v1/chat/completions",
}

_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>\s*", re.DOTALL | re.IGNORECASE)
_EDIT_EMPTY_MARKER = "<EMPTY>"

_GEMINI_ZH_TW_PROMPT = (
    "請聆聽這段語音（不論講的是中文、台語、日文或英文），精準轉錄並直接以自然流暢的台灣繁體中文輸出"
    "（若語音為外語請直接翻譯為台灣繁體中文）。請使用台灣常用詞彙與全形標點符號，保留專有名詞與數字，"
    "只輸出最終文字本身，不要加上任何解釋、引號或前綴。"
)
_GEMINI_ZH_CN_PROMPT = (
    "请聆听这段语音（不论讲的是中文、日文或英文），精准转录并直接以自然流畅的简体中文输出"
    "（若语音为外语请直接翻译为简体中文）。保留专有名词与数字，"
    "只输出最终文字本身，不要加任何解释、引号或前缀。"
)
_GEMINI_EN_PROMPT = (
    "Listen to this audio (whether spoken in Chinese, Japanese, English, or another language). "
    "If it is already in English, transcribe it accurately; otherwise translate it directly into "
    "natural, fluent English with proper punctuation. Output ONLY the final English text without "
    "any quotes, labels, or commentary."
)
_GEMINI_JA_PROMPT = (
    "この音声を聞き取り（中国語・英語・日本語などどの言語であっても）、"
    "日本語であれば正確に文字起こしし、他の言語であれば自然で丁寧な日本語に翻訳して出力してください。"
    "句読点を適切に付け、最終的な日本語テキストのみを出力し、説明・引用符・前置きは一切含めないでください。"
)
_GEMINI_RAW_PROMPT = (
    "Transcribe the audio accurately in its original language. "
    "Return only the transcribed text without commentary or quotes."
)

_WHISPER_ZH_TW_PROMPT = (
    "以下是台灣繁體中文的語音輸入，請使用繁體中文、台灣常用詞彙與標點符號。"
)
_WHISPER_ZH_CN_PROMPT = "以下是简体中文的语音输入，请使用简体中文与常见标点符号。"

_KANA_RE = re.compile(r"[\u3040-\u30ff]")
_HAN_RE = re.compile(r"[\u4e00-\u9fff]")
_LATIN_RE = re.compile(r"[A-Za-z]")


class CloudAsrError(RuntimeError):
    """Raised when cloud transcription cannot complete."""


@dataclass(frozen=True)
class TranscriptionResult:
    """Final output text paired with verbatim spoken original text when available."""

    text: str
    original_text: str = ""


@dataclass(frozen=True)
class CloudAsrSettings:
    provider: str = DEFAULT_PROVIDER
    model: str = ""
    endpoint: str = ""
    output_script: str = DEFAULT_OUTPUT_SCRIPT
    api_key: str = ""
    dictionary_entries: Tuple[voice_dictionary.DictionaryEntry, ...] = ()

    def resolved_model(self) -> str:
        provider = normalize_provider(self.provider)
        custom = self.model.strip()
        return custom or DEFAULT_MODELS.get(provider, DEFAULT_MODELS[DEFAULT_PROVIDER])

    def resolved_endpoint(self) -> str:
        provider = normalize_provider(self.provider)
        if provider == PROVIDER_CUSTOM:
            return self.endpoint.strip()
        template = DEFAULT_ENDPOINTS[provider]
        if "{model}" in template:
            return template.format(
                model=urllib.parse.quote(self.resolved_model(), safe=".-_:")
            )
        return template


def normalize_provider(value: object) -> str:
    if isinstance(value, str):
        cleaned = value.strip().casefold()
        if cleaned in VALID_PROVIDERS:
            return cleaned
    return DEFAULT_PROVIDER


def normalize_output_script(value: object) -> str:
    if isinstance(value, str):
        cleaned = value.strip()
        lowered = cleaned.casefold().replace("_", "-")
        if lowered in {"zh-tw", "tw", "hant"}:
            return OUTPUT_SCRIPT_ZH_TW
        if lowered in {"zh-cn", "cn", "hans"}:
            return OUTPUT_SCRIPT_ZH_CN
        if lowered in {"en", "en-us", "en-gb", "english"}:
            return OUTPUT_SCRIPT_EN
        if lowered in {"ja", "ja-jp", "jp", "japanese"}:
            return OUTPUT_SCRIPT_JA
        if lowered == "raw":
            return OUTPUT_SCRIPT_RAW
    return DEFAULT_OUTPUT_SCRIPT


def output_script_badge(value: object) -> str:
    """Return a short visual badge label for the active voice output language."""

    script = normalize_output_script(value)
    if script == OUTPUT_SCRIPT_ZH_CN:
        return i18n.t("简中")
    if script == OUTPUT_SCRIPT_RAW:
        return i18n.t("原文")
    return OUTPUT_SCRIPT_BADGES.get(script, OUTPUT_SCRIPT_BADGES[DEFAULT_OUTPUT_SCRIPT])


def needs_translation(text: str, output_script: str) -> bool:
    """Return True when ``text`` appears to be in a different language than ``output_script``."""

    cleaned = str(text or "").strip()
    if not cleaned:
        return False
    script = normalize_output_script(output_script)
    if script == OUTPUT_SCRIPT_RAW:
        return False
    has_kana = bool(_KANA_RE.search(cleaned))
    has_han = bool(_HAN_RE.search(cleaned))
    has_latin = bool(_LATIN_RE.search(cleaned))
    if script == OUTPUT_SCRIPT_EN:
        return has_kana or has_han
    if script == OUTPUT_SCRIPT_JA:
        # Japanese speech almost always contains kana; pure Chinese or English needs translation.
        return not has_kana
    if script in {OUTPUT_SCRIPT_ZH_TW, OUTPUT_SCRIPT_ZH_CN}:
        if has_kana:
            return True
        if has_latin and not has_han:
            return True
        return False
    return False


def pcm_to_wav_bytes(pcm: bytes, *, sample_rate: int = SAMPLE_RATE) -> bytes:
    """Wrap 16-bit mono little-endian PCM into an in-memory WAV buffer."""

    buf = io.BytesIO()
    with wave.open(buf, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        handle.writeframes(pcm)
    return buf.getvalue()


def _dpapi_protect(plaintext: bytes) -> Optional[bytes]:
    if sys.platform != "win32":
        return None
    try:
        class _DATA_BLOB(ctypes.Structure):
            _fields_ = [
                ("cbData", ctypes.c_uint32),
                ("pbData", ctypes.POINTER(ctypes.c_ubyte)),
            ]

        crypt32 = ctypes.windll.crypt32  # type: ignore[attr-defined]
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        buf = (ctypes.c_ubyte * len(plaintext)).from_buffer_copy(plaintext)
        blob_in = _DATA_BLOB(len(plaintext), buf)
        blob_out = _DATA_BLOB()
        if not crypt32.CryptProtectData(
            ctypes.byref(blob_in),
            "MoteDeckCloudASR",
            None,
            None,
            None,
            0,
            ctypes.byref(blob_out),
        ):
            return None
        try:
            return bytes(ctypes.string_at(blob_out.pbData, blob_out.cbData))
        finally:
            kernel32.LocalFree(blob_out.pbData)
    except Exception:  # noqa: BLE001
        return None


def _dpapi_unprotect(ciphertext: bytes) -> Optional[bytes]:
    if sys.platform != "win32":
        return None
    try:
        class _DATA_BLOB(ctypes.Structure):
            _fields_ = [
                ("cbData", ctypes.c_uint32),
                ("pbData", ctypes.POINTER(ctypes.c_ubyte)),
            ]

        crypt32 = ctypes.windll.crypt32  # type: ignore[attr-defined]
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        buf = (ctypes.c_ubyte * len(ciphertext)).from_buffer_copy(ciphertext)
        blob_in = _DATA_BLOB(len(ciphertext), buf)
        blob_out = _DATA_BLOB()
        if not crypt32.CryptUnprotectData(
            ctypes.byref(blob_in),
            None,
            None,
            None,
            None,
            0,
            ctypes.byref(blob_out),
        ):
            return None
        try:
            return bytes(ctypes.string_at(blob_out.pbData, blob_out.cbData))
        finally:
            kernel32.LocalFree(blob_out.pbData)
    except Exception:  # noqa: BLE001
        return None


_LEGACY_DEFAULT_KEY_SLOT = "_default"


def secret_path(config_root: Path) -> Path:
    return Path(config_root) / SECRET_FILENAME


def _encode_secret_entry(plaintext: str) -> Dict[str, str]:
    raw = plaintext.encode("utf-8")
    protected = _dpapi_protect(raw)
    if protected is not None:
        return {
            "encoding": "dpapi",
            "data": base64.b64encode(protected).decode("ascii"),
        }
    return {
        "encoding": "plain",
        "data": plaintext,
    }


def _decode_secret_entry(entry: object) -> str:
    if not isinstance(entry, dict):
        return ""
    encoding = str(entry.get("encoding", "")).strip().lower()
    data = str(entry.get("data", "")).strip()
    if not data:
        return ""
    if encoding == "dpapi":
        try:
            raw = base64.b64decode(data.encode("ascii"))
        except ValueError:
            return ""
        decrypted = _dpapi_unprotect(raw)
        if decrypted is None:
            return ""
        try:
            return decrypted.decode("utf-8").strip()
        except UnicodeDecodeError:
            return ""
    if encoding == "plain":
        return data
    return ""


def _infer_legacy_key_provider(api_key: str) -> Optional[str]:
    """Infer provider for legacy single-key files so keys do not bleed across providers."""

    cleaned = str(api_key or "").strip()
    if not cleaned:
        return None
    if cleaned.startswith("AIza"):
        return PROVIDER_GEMINI
    if cleaned.startswith("gsk_"):
        return PROVIDER_GROQ
    if cleaned.startswith("sk-"):
        return PROVIDER_OPENAI
    return None


def _read_secret_map(config_root: Path) -> Dict[str, Dict[str, str]]:
    """Read raw secret entries keyed by provider (migrating v1 single-key layout in memory)."""

    path = secret_path(config_root)
    if not path.is_file():
        return {}
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(doc, dict):
        return {}
    raw_providers = doc.get("providers")
    if isinstance(raw_providers, dict):
        result: Dict[str, Dict[str, str]] = {}
        for key, entry in raw_providers.items():
            if isinstance(key, str) and isinstance(entry, dict):
                result[key] = dict(entry)
        return result
    # Legacy v1 single-key payload: attribute by known key prefix when possible.
    legacy_value = _decode_secret_entry(doc)
    if not legacy_value:
        return {}
    inferred = _infer_legacy_key_provider(legacy_value) or _LEGACY_DEFAULT_KEY_SLOT
    return {
        inferred: {
            "encoding": str(doc.get("encoding", "")),
            "data": str(doc.get("data", "")),
        }
    }


def save_api_key(
    config_root: Path, api_key: str, *, provider: Optional[str] = None
) -> None:
    """Persist the user's cloud ASR API key locally per provider (DPAPI-protected on Windows)."""

    path = secret_path(config_root)
    cleaned = str(api_key or "").strip()

    if provider is None:
        if not cleaned:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
            return
        providers_map = _read_secret_map(config_root)
        slot = _infer_legacy_key_provider(cleaned) or _LEGACY_DEFAULT_KEY_SLOT
        providers_map[slot] = _encode_secret_entry(cleaned)
    else:
        slot = normalize_provider(provider)
        providers_map = _read_secret_map(config_root)
        if not cleaned:
            providers_map.pop(slot, None)
            if not providers_map:
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    pass
                return
        else:
            providers_map[slot] = _encode_secret_entry(cleaned)

    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": 2,
        "providers": providers_map,
    }
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=True), encoding="utf-8")
    os.replace(temp, path)


def load_api_key(config_root: Path, *, provider: Optional[str] = None) -> str:
    """Load the locally persisted cloud ASR API key for ``provider``, or ``""`` when unset."""

    providers_map = _read_secret_map(config_root)
    if not providers_map:
        return ""
    if provider is not None:
        target = normalize_provider(provider)
        value = _decode_secret_entry(providers_map.get(target))
        if value:
            return value
        # For custom endpoints only, allow an unprefixed legacy default key.
        if target == PROVIDER_CUSTOM:
            return _decode_secret_entry(providers_map.get(_LEGACY_DEFAULT_KEY_SLOT))
        return ""
    # Legacy caller without provider: check _default first, then any configured provider.
    default_val = _decode_secret_entry(providers_map.get(_LEGACY_DEFAULT_KEY_SLOT))
    if default_val:
        return default_val
    for slot in VALID_PROVIDERS:
        val = _decode_secret_entry(providers_map.get(slot))
        if val:
            return val
    return ""


def api_key_configured(config_root: Path, *, provider: Optional[str] = None) -> bool:
    return bool(load_api_key(config_root, provider=provider))


def postprocess_text(text: str, output_script: str) -> str:
    cleaned = str(text or "").strip()
    if not cleaned:
        return ""
    script = normalize_output_script(output_script)
    if script == OUTPUT_SCRIPT_ZH_TW:
        return zh_tw_converter.to_zh_tw(
            cleaned, convert_idioms=True, speech_mode=True
        )
    return cleaned


def _build_multipart_whisper_request(
    wav_bytes: bytes,
    *,
    model: str,
    output_script: str,
    prompt_terms: str = "",
) -> Tuple[bytes, str]:
    boundary = f"----MoteDeckBoundary{uuid.uuid4().hex}"
    parts = []

    def _add_field(name: str, value: str) -> None:
        parts.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{value}\r\n".encode("utf-8")
        )

    _add_field("model", model)
    _add_field("response_format", "json")
    script = normalize_output_script(output_script)
    hint_suffix = f" 常用詞彙：{prompt_terms}" if prompt_terms else ""
    if script == OUTPUT_SCRIPT_ZH_TW:
        # Leave ``language`` unset so Whisper auto-detects spoken Chinese,
        # Japanese, or English; cross-language translation runs afterward when
        # the transcribed text is not already Chinese.
        _add_field("prompt", _WHISPER_ZH_TW_PROMPT + hint_suffix)
    elif script == OUTPUT_SCRIPT_ZH_CN:
        _add_field("prompt", _WHISPER_ZH_CN_PROMPT + hint_suffix)
    elif prompt_terms:
        _add_field("prompt", f"Vocabulary hints: {prompt_terms}")

    parts.append(
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="file"; filename="audio.wav"\r\n'
        "Content-Type: audio/wav\r\n\r\n".encode("utf-8")
    )
    parts.append(wav_bytes)
    parts.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def _build_gemini_payload(
    wav_bytes: bytes,
    *,
    output_script: str,
    prompt_terms: str = "",
    include_original: bool = False,
) -> bytes:
    script = normalize_output_script(output_script)
    if script == OUTPUT_SCRIPT_ZH_TW:
        prompt = _GEMINI_ZH_TW_PROMPT
    elif script == OUTPUT_SCRIPT_ZH_CN:
        prompt = _GEMINI_ZH_CN_PROMPT
    elif script == OUTPUT_SCRIPT_EN:
        prompt = _GEMINI_EN_PROMPT
    elif script == OUTPUT_SCRIPT_JA:
        prompt = _GEMINI_JA_PROMPT
    else:
        prompt = _GEMINI_RAW_PROMPT
    if prompt_terms:
        prompt = f"{prompt}\nPreferred terminology / proper nouns: {prompt_terms}."
    want_json = bool(include_original and script != OUTPUT_SCRIPT_RAW)
    if want_json:
        prompt = (
            f"{prompt}\n"
            "Return ONLY a valid JSON object with exactly two string fields: "
            '{"original": "<verbatim transcript in the original spoken language>", '
            '"output": "<final translated/formatted text in the target language>"}.'
        )
    gen_cfg: Dict[str, object] = {"temperature": 0.0}
    if want_json:
        gen_cfg["responseMimeType"] = "application/json"
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {
                        "inline_data": {
                            "mime_type": "audio/wav",
                            "data": base64.b64encode(wav_bytes).decode("ascii"),
                        }
                    },
                ]
            }
        ],
        "generationConfig": gen_cfg,
    }
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def _parse_gemini_bilingual_output(raw_text: str) -> Tuple[str, str]:
    """Parse ``{"original": ..., "output": ...}`` from Gemini JSON response with safe fallback."""

    cleaned = str(raw_text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            orig = str(parsed.get("original", "") or "").strip()
            out = str(parsed.get("output", "") or "").strip()
            if out:
                return orig, out
    except ValueError:
        pass
    return "", str(raw_text or "").strip()


def _build_gemini_transcribe_payload(wav_bytes: bytes) -> bytes:
    """Build a pure audio-only payload for dedicated Gemini transcription models."""

    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "inlineData": {
                            "mimeType": "audio/wav",
                            "data": base64.b64encode(wav_bytes).decode("ascii"),
                        }
                    }
                ]
            }
        ]
    }
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def _extract_gemini_text(response_doc: dict) -> str:
    candidates = response_doc.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        return ""
    content = candidates[0].get("content") if isinstance(candidates[0], dict) else None
    parts = content.get("parts") if isinstance(content, dict) else None
    if not isinstance(parts, list):
        return ""
    texts: List[str] = []
    for part in parts:
        if not isinstance(part, dict) or part.get("thought"):
            continue
        audio_tx = part.get("audioTranscription") or part.get("audio_transcription")
        if audio_tx is not None:
            if isinstance(audio_tx, str) and audio_tx.strip():
                texts.append(audio_tx)
                continue
            if isinstance(audio_tx, dict):
                tx_text = audio_tx.get("text") or audio_tx.get("transcript")
                if isinstance(tx_text, str) and tx_text.strip():
                    texts.append(tx_text)
                    continue
                segments = audio_tx.get("segments")
                if isinstance(segments, list):
                    seg_texts = [
                        str(seg.get("text", "")).strip()
                        for seg in segments
                        if isinstance(seg, dict) and str(seg.get("text", "")).strip()
                    ]
                    if seg_texts:
                        texts.append(" ".join(seg_texts))
                        continue
            elif isinstance(audio_tx, list):
                seg_texts = [
                    str(seg.get("text", "")).strip()
                    for seg in audio_tx
                    if isinstance(seg, dict) and str(seg.get("text", "")).strip()
                ]
                if seg_texts:
                    texts.append(" ".join(seg_texts))
                    continue
        if part.get("text"):
            texts.append(str(part.get("text", "")))
    return "".join(texts).strip()


def transcribe_pcm_detailed(
    pcm: bytes,
    settings: CloudAsrSettings,
    *,
    sample_rate: int = SAMPLE_RATE,
    timeout: float = REQUEST_TIMEOUT_SECONDS,
    include_original: bool = False,
    _opener: Optional[Callable[[urllib.request.Request, float], bytes]] = None,
) -> TranscriptionResult:
    """Transcribe 16-bit mono PCM and return both final output and spoken original text."""

    if not pcm:
        raise CloudAsrError(i18n.t("没有录到声音"))
    provider = normalize_provider(settings.provider)
    api_key = settings.api_key.strip()
    if not api_key and provider != PROVIDER_CUSTOM:
        raise CloudAsrError(i18n.t("尚未设置云端语音 API 密钥"))

    endpoint = settings.resolved_endpoint()
    if not endpoint:
        raise CloudAsrError(i18n.t("尚未设置自定义语音识别 API 地址"))
    parsed = urllib.parse.urlparse(endpoint)
    if parsed.scheme not in {"https", "http"} or not parsed.netloc:
        raise CloudAsrError(i18n.t("云端语音 API 地址格式无效"))

    wav_bytes = pcm_to_wav_bytes(pcm, sample_rate=sample_rate)
    model = settings.resolved_model()
    prompt_terms = voice_dictionary.build_prompt_terms(settings.dictionary_entries)
    gemini_dedicated = provider == PROVIDER_GEMINI and is_gemini_transcribe_model(model)

    if provider == PROVIDER_GEMINI:
        if gemini_dedicated:
            body = _build_gemini_transcribe_payload(wav_bytes)
        else:
            body = _build_gemini_payload(
                wav_bytes,
                output_script=settings.output_script,
                prompt_terms=prompt_terms,
                include_original=include_original,
            )
        headers = {
            "Content-Type": "application/json",
            "User-Agent": _USER_AGENT,
            "x-goog-api-key": api_key,
        }
    else:
        body, content_type = _build_multipart_whisper_request(
            wav_bytes,
            model=model,
            output_script=settings.output_script,
            prompt_terms=prompt_terms,
        )
        headers = {
            "Content-Type": content_type,
            "User-Agent": _USER_AGENT,
        }
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

    request = urllib.request.Request(endpoint, data=body, headers=headers, method="POST")
    duration_ms = int((len(pcm) / 2.0) * 1000.0 / max(1, sample_rate))
    _LOGGER.info(
        "cloud asr request start: provider=%s model=%s wav_bytes=%s duration_ms=%s",
        provider,
        model,
        len(wav_bytes),
        duration_ms,
    )

    try:
        if _opener is not None:
            raw_response = _opener(request, timeout)
        else:
            context = _ssl_context()
            with urllib.request.urlopen(
                request, timeout=timeout, context=context
            ) as resp:
                raw_response = resp.read()
    except urllib.error.HTTPError as exc:
        status = getattr(exc, "code", 0)
        _LOGGER.warning(
            "cloud asr http error: provider=%s model=%s status=%s",
            provider,
            model,
            status,
        )
        if status in (401, 403):
            raise CloudAsrError(i18n.t("云端语音 API 密钥无效或无权限")) from exc
        if status == 429:
            raise CloudAsrError(i18n.t("云端语音 API 请求过于频繁，请稍后再试")) from exc
        raise CloudAsrError(
            i18n.t(f"云端语音识别失败（HTTP {status}）")
        ) from exc
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        reason_type = type(getattr(exc, "reason", exc)).__name__
        _LOGGER.warning(
            "cloud asr network error: provider=%s model=%s error_type=%s reason_type=%s",
            provider,
            model,
            type(exc).__name__,
            reason_type,
        )
        raise CloudAsrError(i18n.t("无法连接云端语音服务，请检查网络")) from exc

    try:
        doc = json.loads(raw_response.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        _LOGGER.warning(
            "cloud asr invalid json: provider=%s model=%s bytes=%s",
            provider,
            model,
            len(raw_response),
        )
        raise CloudAsrError(i18n.t("云端语音服务返回了无法解析的内容")) from exc

    if not isinstance(doc, dict):
        raise CloudAsrError(i18n.t("云端语音服务返回格式异常"))

    original_spoken = ""
    if provider == PROVIDER_GEMINI:
        gemini_raw = _extract_gemini_text(doc)
        if (
            not gemini_dedicated
            and include_original
            and normalize_output_script(settings.output_script) != OUTPUT_SCRIPT_RAW
        ):
            original_spoken, raw_text = _parse_gemini_bilingual_output(gemini_raw)
        else:
            raw_text = gemini_raw
            if gemini_dedicated:
                original_spoken = raw_text
    else:
        raw_text = str(doc.get("text", "")).strip()
        original_spoken = raw_text

    if (
        raw_text
        and (provider != PROVIDER_GEMINI or gemini_dedicated)
        and needs_translation(raw_text, settings.output_script)
    ):
        translated = (
            _translate_text_via_gemini(
                raw_text,
                settings,
                timeout=timeout,
                _opener=_opener,
            )
            if provider == PROVIDER_GEMINI
            else _translate_text_via_chat_api(
                raw_text,
                settings,
                timeout=timeout,
                _opener=_opener,
            )
        )
        if translated:
            raw_text = translated
    text = postprocess_text(raw_text, settings.output_script)
    if settings.dictionary_entries:
        text = voice_dictionary.apply_replacements(text, settings.dictionary_entries)
    _LOGGER.info(
        "cloud asr response ok: provider=%s model=%s chars=%s",
        provider,
        model,
        len(text),
    )
    if not text:
        raise CloudAsrError(i18n.t("没有听清内容"))
    return TranscriptionResult(text=text, original_text=original_spoken or text)


def transcribe_pcm(
    pcm: bytes,
    settings: CloudAsrSettings,
    *,
    sample_rate: int = SAMPLE_RATE,
    timeout: float = REQUEST_TIMEOUT_SECONDS,
    _opener: Optional[Callable[[urllib.request.Request, float], bytes]] = None,
) -> str:
    """Transcribe 16-bit mono PCM via the configured cloud AI provider."""

    return transcribe_pcm_detailed(
        pcm,
        settings,
        sample_rate=sample_rate,
        timeout=timeout,
        include_original=False,
        _opener=_opener,
    ).text


def _build_gemini_edit_payload(
    wav_bytes: bytes,
    original_text: str,
    *,
    output_script: str,
    prompt_terms: str = "",
) -> bytes:
    script = normalize_output_script(output_script)
    if script == OUTPUT_SCRIPT_ZH_CN:
        script_rule = "请使用简体中文输出修改后的完整句子。"
    elif script == OUTPUT_SCRIPT_EN:
        script_rule = "Output the revised complete sentence in natural English."
    elif script == OUTPUT_SCRIPT_JA:
        script_rule = "修正後の全文を自然な日本語で出力してください。"
    elif script == OUTPUT_SCRIPT_RAW:
        script_rule = "Preserve the original language and script of the sentence."
    else:
        script_rule = "請使用台灣繁體中文與台灣常用詞彙輸出修改後的完整句子。"
    prompt_lines = [
        "你是一個語音輸入文字修改助手。使用者剛剛用語音輸入了以下原句，現在這段語音是使用者說出的修改指令（例如「把A改成B」「刪掉最後兩個字」「加上問號」「把這句改得更禮貌」或「全部刪掉」）。",
        f"原句：{original_text}",
        script_rule,
        f"規則：只輸出修改後的最終完整文字，不要加任何解釋、引號或前綴。如果使用者要求全部刪掉／清空／撤銷原句，請只輸出 {_EDIT_EMPTY_MARKER}。如果語音不是有效的修改指令或無法辨識，請原樣輸出原句。",
    ]
    if prompt_terms:
        prompt_lines.append(
            f"常用詞彙與專有名詞參考（優先使用以下正確拼寫）：{prompt_terms}。"
        )
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": "\n".join(prompt_lines)},
                    {
                        "inline_data": {
                            "mime_type": "audio/wav",
                            "data": base64.b64encode(wav_bytes).decode("ascii"),
                        }
                    },
                ]
            }
        ],
        "generationConfig": {"temperature": 0.0},
    }
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def _extract_chat_completion_text(response_doc: dict) -> str:
    choices = response_doc.get("choices")
    if not isinstance(choices, list) or not choices:
        return ""
    first = choices[0]
    if not isinstance(first, dict):
        return ""
    message = first.get("message")
    if not isinstance(message, dict):
        return ""
    content = str(message.get("content", "") or "")
    content = _THINK_BLOCK_RE.sub("", content)
    return content.strip()


def _finalize_edit_output(
    raw_text: str,
    settings: CloudAsrSettings,
) -> str:
    cleaned = str(raw_text or "").strip()
    if cleaned.upper() == _EDIT_EMPTY_MARKER:
        return ""
    # Strip wrapping quotes only if model echoed quotes around the whole line.
    for left, right in (("「", "」"), ("『", "』"), ('"', '"')):
        if len(cleaned) >= 2 and cleaned.startswith(left) and cleaned.endswith(right):
            cleaned = cleaned[1:-1].strip()
            break
    if cleaned.upper() == _EDIT_EMPTY_MARKER:
        return ""
    text = postprocess_text(cleaned, settings.output_script)
    if text and settings.dictionary_entries:
        text = voice_dictionary.apply_replacements(text, settings.dictionary_entries)
    return text


def _discover_chat_model(
    provider: str,
    api_key: str,
    *,
    timeout: float,
    _opener: Optional[Callable[[urllib.request.Request, float], bytes]] = None,
) -> Optional[str]:
    """Query OpenAI-compatible ``/models`` once if all static chat models returned 404."""

    endpoint = DEFAULT_CHAT_ENDPOINTS.get(provider, "")
    if not endpoint.endswith("/chat/completions"):
        return None
    models_url = endpoint[: -len("/chat/completions")] + "/models"
    request = urllib.request.Request(
        models_url,
        headers={
            "Authorization": f"Bearer {api_key}",
            "User-Agent": _USER_AGENT,
        },
        method="GET",
    )
    try:
        if _opener is not None:
            raw = _opener(request, timeout)
        else:
            with urllib.request.urlopen(
                request, timeout=timeout, context=_ssl_context()
            ) as resp:
                raw = resp.read()
        doc = json.loads(raw.decode("utf-8"))
    except Exception:  # noqa: BLE001 - best-effort fallback
        return None
    items = doc.get("data") if isinstance(doc, dict) else None
    if not isinstance(items, list):
        return None
    excluded = ("whisper", "guard", "safeguard", "orpheus", "tts", "embed", "moderation")
    ids = [
        str(item.get("id", "")).strip()
        for item in items
        if isinstance(item, dict) and str(item.get("id", "")).strip()
    ]
    candidates = [
        mid for mid in ids if not any(tok in mid.casefold() for tok in excluded)
    ]
    if not candidates:
        return None
    # Prefer Qwen / GPT / Llama chat models for Chinese editing quality.
    for preferred in ("qwen", "gpt", "llama"):
        for mid in candidates:
            if preferred in mid.casefold():
                return mid
    return candidates[0]


def _translate_text_via_gemini(
    source_text: str,
    settings: CloudAsrSettings,
    *,
    timeout: float = REQUEST_TIMEOUT_SECONDS,
    _opener: Optional[Callable[[urllib.request.Request, float], bytes]] = None,
) -> str:
    """Translate transcribed text into ``settings.output_script`` via Gemini flash text API."""

    api_key = settings.api_key.strip()
    candidates = list(DEFAULT_CHAT_MODEL_CANDIDATES.get(PROVIDER_GEMINI, ()))
    if not api_key or not candidates:
        return source_text
    script = normalize_output_script(settings.output_script)
    target_instruction = {
        OUTPUT_SCRIPT_ZH_TW: (
            "請將以下語音轉錄文字翻譯成自然流暢的台灣繁體中文（使用台灣慣用語與全形標點）。"
        ),
        OUTPUT_SCRIPT_ZH_CN: "请将以下语音转录文字翻译成自然流畅的简体中文。",
        OUTPUT_SCRIPT_EN: "Translate the following speech transcript into natural, fluent English with proper punctuation.",
        OUTPUT_SCRIPT_JA: "以下の音声文字起こしを自然で丁寧な日本語に翻訳してください。",
    }.get(script)
    if not target_instruction:
        return source_text
    prompt_terms = voice_dictionary.build_prompt_terms(settings.dictionary_entries)
    prompt = (
        f"{target_instruction} Output ONLY the translated text itself without quotes, labels, or explanations."
    )
    if prompt_terms:
        prompt += f" Preferred proper nouns/terms: {prompt_terms}."
    prompt += f"\n\n{source_text}"

    headers = {
        "Content-Type": "application/json",
        "User-Agent": _USER_AGENT,
        "x-goog-api-key": api_key,
    }
    body = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.0},
        },
        ensure_ascii=False,
    ).encode("utf-8")

    for model in candidates:
        endpoint = DEFAULT_ENDPOINTS[PROVIDER_GEMINI].format(
            model=urllib.parse.quote(model, safe=".-_:")
        )
        request = urllib.request.Request(
            endpoint, data=body, headers=headers, method="POST"
        )
        try:
            if _opener is not None:
                raw_response = _opener(request, timeout)
            else:
                with urllib.request.urlopen(
                    request, timeout=timeout, context=_ssl_context()
                ) as resp:
                    raw_response = resp.read()
            doc = json.loads(raw_response.decode("utf-8"))
            translated = _extract_gemini_text(doc) if isinstance(doc, dict) else ""
            if translated:
                for left, right in (("「", "」"), ("『", "』"), ('"', '"')):
                    if (
                        len(translated) >= 2
                        and translated.startswith(left)
                        and translated.endswith(right)
                    ):
                        translated = translated[1:-1].strip()
                        break
                return translated
            return source_text
        except urllib.error.HTTPError as exc:
            if getattr(exc, "code", 0) in (400, 404):
                continue
            return source_text
        except Exception:  # noqa: BLE001 - fall back to raw transcript cleanly
            return source_text
    return source_text


def _translate_text_via_chat_api(
    source_text: str,
    settings: CloudAsrSettings,
    *,
    timeout: float = REQUEST_TIMEOUT_SECONDS,
    _opener: Optional[Callable[[urllib.request.Request, float], bytes]] = None,
) -> str:
    """Translate transcribed text into ``settings.output_script`` via chat API."""

    provider = normalize_provider(settings.provider)
    endpoint = DEFAULT_CHAT_ENDPOINTS.get(provider, "")
    candidates = list(DEFAULT_CHAT_MODEL_CANDIDATES.get(provider, ()))
    if not candidates:
        default_model = DEFAULT_CHAT_MODELS.get(provider, "")
        if default_model:
            candidates = [default_model]
    api_key = settings.api_key.strip()
    if not endpoint or not candidates or not api_key:
        return source_text

    script = normalize_output_script(settings.output_script)
    target_instruction = {
        OUTPUT_SCRIPT_ZH_TW: (
            "請將使用者的語音轉錄文字翻譯成自然流暢的台灣繁體中文（使用台灣慣用語與全形標點）。"
        ),
        OUTPUT_SCRIPT_ZH_CN: "请将用户的语音转录文字翻译成自然流畅的简体中文。",
        OUTPUT_SCRIPT_EN: "Translate the user's speech transcript into natural, fluent English with proper punctuation.",
        OUTPUT_SCRIPT_JA: "ユーザーの音声文字起こしを自然で丁寧な日本語に翻訳してください。",
    }.get(script)
    if not target_instruction:
        return source_text

    prompt_terms = voice_dictionary.build_prompt_terms(settings.dictionary_entries)
    system_prompt = (
        target_instruction
        + " Output ONLY the translated text itself with no quotes, labels, or explanations."
    )
    if prompt_terms:
        system_prompt += f" Preferred proper nouns/terms: {prompt_terms}."

    headers = {
        "Content-Type": "application/json",
        "User-Agent": _USER_AGENT,
        "Authorization": f"Bearer {api_key}",
    }

    idx = 0
    discovered_tried = False
    while idx < len(candidates):
        model = candidates[idx]
        idx += 1
        payload = {
            "model": model,
            "temperature": 0.0,
            "max_tokens": 512,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": source_text},
            ],
        }
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            endpoint, data=body, headers=headers, method="POST"
        )
        try:
            if _opener is not None:
                raw_response = _opener(request, timeout)
            else:
                context = _ssl_context()
                with urllib.request.urlopen(
                    request, timeout=timeout, context=context
                ) as resp:
                    raw_response = resp.read()
            doc = json.loads(raw_response.decode("utf-8"))
            translated = _extract_chat_completion_text(doc) if isinstance(doc, dict) else ""
            if translated:
                for left, right in (("「", "」"), ("『", "』"), ('"', '"')):
                    if len(translated) >= 2 and translated.startswith(left) and translated.endswith(right):
                        translated = translated[1:-1].strip()
                        break
                _LOGGER.info(
                    "cloud asr translate ok: provider=%s model=%s target=%s out_chars=%s",
                    provider,
                    model,
                    script,
                    len(translated),
                )
                return translated
            return source_text
        except urllib.error.HTTPError as exc:
            status = getattr(exc, "code", 0)
            _LOGGER.warning(
                "cloud asr translate http error: provider=%s model=%s status=%s",
                provider,
                model,
                status,
            )
            if status in (400, 404):
                if idx < len(candidates):
                    continue
                if not discovered_tried:
                    discovered_tried = True
                    discovered = _discover_chat_model(
                        provider, api_key, timeout=timeout, _opener=_opener
                    )
                    if discovered and discovered not in candidates:
                        candidates.append(discovered)
                        continue
            return source_text
        except Exception as exc:  # noqa: BLE001 - fall back to raw transcript cleanly
            _LOGGER.warning(
                "cloud asr translate failed: provider=%s error_type=%s",
                provider,
                type(exc).__name__,
            )
            return source_text
    return source_text


def _rewrite_text_via_chat_api(
    original_text: str,
    instruction: str,
    settings: CloudAsrSettings,
    *,
    timeout: float = REQUEST_TIMEOUT_SECONDS,
    _opener: Optional[Callable[[urllib.request.Request, float], bytes]] = None,
) -> str:
    provider = normalize_provider(settings.provider)
    endpoint = DEFAULT_CHAT_ENDPOINTS.get(provider, "")
    candidates = list(DEFAULT_CHAT_MODEL_CANDIDATES.get(provider, ()))
    if not candidates:
        default_model = DEFAULT_CHAT_MODELS.get(provider, "")
        if default_model:
            candidates = [default_model]
    api_key = settings.api_key.strip()
    if not endpoint or not candidates or not api_key:
        raise CloudAsrError(i18n.t("未识别为修改指令，已保留原句"))

    script = normalize_output_script(settings.output_script)
    if script == OUTPUT_SCRIPT_ZH_CN:
        script_rule = "请使用简体中文输出修改后的完整句子。"
    elif script == OUTPUT_SCRIPT_EN:
        script_rule = "Output the revised complete sentence in natural English."
    elif script == OUTPUT_SCRIPT_JA:
        script_rule = "修正後の全文を自然な日本語で出力してください。"
    elif script == OUTPUT_SCRIPT_RAW:
        script_rule = "Preserve the original language and script."
    else:
        script_rule = "請使用台灣繁體中文與台灣常用詞彙輸出修改後的完整句子。"
    prompt_terms = voice_dictionary.build_prompt_terms(settings.dictionary_entries)
    system_prompt = (
        "你是一個語音輸入文字修改助手。"
        "使用者的修改指令由語音辨識轉成，可能含同音異字，請依讀音與上下文精準對應原句中的字詞進行修改。"
        + script_rule
        + f"只輸出修改後的最終完整文字，不要加上任何解釋、引號或前綴。"
        f"如果使用者要求全部刪掉、清空或撤銷原句，請只輸出 {_EDIT_EMPTY_MARKER}。"
    )
    if prompt_terms:
        system_prompt += f" 常用詞彙與專有名詞：{prompt_terms}。"

    headers = {
        "Content-Type": "application/json",
        "User-Agent": _USER_AGENT,
        "Authorization": f"Bearer {api_key}",
    }

    raw_response: Optional[bytes] = None
    used_model = candidates[0]
    discovered_tried = False
    idx = 0
    while idx < len(candidates):
        model = candidates[idx]
        idx += 1
        used_model = model
        payload = {
            "model": model,
            "temperature": 0.0,
            "max_tokens": 512,
            "messages": [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": f"原句：{original_text}\n修改指令：{instruction}",
                },
            ],
        }
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            endpoint, data=body, headers=headers, method="POST"
        )
        _LOGGER.info(
            "cloud asr edit chat start: provider=%s model=%s orig_chars=%s",
            provider,
            model,
            len(original_text),
        )
        try:
            if _opener is not None:
                raw_response = _opener(request, timeout)
            else:
                context = _ssl_context()
                with urllib.request.urlopen(
                    request, timeout=timeout, context=context
                ) as resp:
                    raw_response = resp.read()
            break
        except urllib.error.HTTPError as exc:
            status = getattr(exc, "code", 0)
            _LOGGER.warning(
                "cloud asr edit chat http error: provider=%s model=%s status=%s",
                provider,
                model,
                status,
            )
            if status in (401, 403):
                raise CloudAsrError(i18n.t("云端语音 API 密钥无效或无权限")) from exc
            if status == 429:
                raise CloudAsrError(
                    i18n.t("云端语音 API 请求过于频繁，请稍后再试")
                ) from exc
            if status in (400, 404):
                if idx < len(candidates):
                    continue
                if not discovered_tried:
                    discovered_tried = True
                    discovered = _discover_chat_model(
                        provider, api_key, timeout=timeout, _opener=_opener
                    )
                    if discovered and discovered not in candidates:
                        candidates.append(discovered)
                        continue
            raise CloudAsrError(i18n.t(f"云端语音修改失败（HTTP {status}）")) from exc
        except (urllib.error.URLError, OSError, TimeoutError) as exc:
            _LOGGER.warning(
                "cloud asr edit chat network error: provider=%s model=%s error_type=%s",
                provider,
                model,
                type(exc).__name__,
            )
            raise CloudAsrError(i18n.t("无法连接云端语音服务，请检查网络")) from exc

    if raw_response is None:
        raise CloudAsrError(i18n.t("云端语音修改失败"))

    try:
        doc = json.loads(raw_response.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise CloudAsrError(i18n.t("云端语音服务返回了无法解析的内容")) from exc
    if not isinstance(doc, dict):
        raise CloudAsrError(i18n.t("云端语音服务返回格式异常"))

    raw_text = _extract_chat_completion_text(doc)
    if not raw_text:
        raise CloudAsrError(i18n.t("未识别为修改指令，已保留原句"))
    edited = _finalize_edit_output(raw_text, settings)
    _LOGGER.info(
        "cloud asr edit chat ok: provider=%s model=%s out_chars=%s",
        provider,
        used_model,
        len(edited),
    )
    return edited


def edit_text_with_audio(
    pcm: bytes,
    original_text: str,
    settings: CloudAsrSettings,
    *,
    sample_rate: int = SAMPLE_RATE,
    timeout: float = REQUEST_TIMEOUT_SECONDS,
    _opener: Optional[Callable[[urllib.request.Request, float], bytes]] = None,
) -> str:
    """Apply a spoken voice-edit command (PCM) to ``original_text`` via cloud AI.

    - Gemini sends audio + ``original_text`` directly in one multimodal call so
      homophones and context-dependent edits resolve accurately.
    - Groq / OpenAI / Custom transcribe the spoken command first, run instant
      local edit rules (``把A改成B`` / ``刪掉...`` / etc.), and fall back to
      chat completions on Groq/OpenAI for open-ended rewrites.
    """

    base = str(original_text or "")
    if not base:
        raise CloudAsrError(i18n.t("尚无刚才输出的语音可修改"))
    if not pcm:
        raise CloudAsrError(i18n.t("没有录到声音"))

    provider = normalize_provider(settings.provider)
    if provider == PROVIDER_GEMINI:
        api_key = settings.api_key.strip()
        if not api_key:
            raise CloudAsrError(i18n.t("尚未设置云端语音 API 密钥"))
        model = settings.resolved_model()
        if is_gemini_transcribe_model(model):
            # Dedicated transcription models do not accept prompt instructions;
            # transcribe first, apply instant local edit rules, then fall back to Gemini flash.
            instruction = transcribe_pcm(
                pcm,
                settings,
                sample_rate=sample_rate,
                timeout=timeout,
                _opener=_opener,
            )
            local_result = voice_edit.apply_local_edit_command(base, instruction)
            if local_result.matched:
                return local_result.new_text
            fallback_model = DEFAULT_CHAT_MODELS.get(
                PROVIDER_GEMINI, "gemini-3.5-flash-lite"
            )
            fallback_settings = CloudAsrSettings(
                provider=PROVIDER_GEMINI,
                model=fallback_model,
                endpoint=settings.endpoint,
                output_script=settings.output_script,
                api_key=api_key,
                dictionary_entries=settings.dictionary_entries,
            )
            return edit_text_with_audio(
                pcm,
                base,
                fallback_settings,
                sample_rate=sample_rate,
                timeout=timeout,
                _opener=_opener,
            )
        endpoint = settings.resolved_endpoint()
        wav_bytes = pcm_to_wav_bytes(pcm, sample_rate=sample_rate)
        prompt_terms = voice_dictionary.build_prompt_terms(settings.dictionary_entries)
        body = _build_gemini_edit_payload(
            wav_bytes,
            base,
            output_script=settings.output_script,
            prompt_terms=prompt_terms,
        )
        headers = {
            "Content-Type": "application/json",
            "User-Agent": _USER_AGENT,
            "x-goog-api-key": api_key,
        }
        request = urllib.request.Request(
            endpoint, data=body, headers=headers, method="POST"
        )
        _LOGGER.info(
            "cloud asr edit request start: provider=%s model=%s wav_bytes=%s orig_chars=%s",
            provider,
            model,
            len(wav_bytes),
            len(base),
        )
        try:
            if _opener is not None:
                raw_response = _opener(request, timeout)
            else:
                context = _ssl_context()
                with urllib.request.urlopen(
                    request, timeout=timeout, context=context
                ) as resp:
                    raw_response = resp.read()
        except urllib.error.HTTPError as exc:
            status = getattr(exc, "code", 0)
            _LOGGER.warning(
                "cloud asr edit http error: provider=%s model=%s status=%s",
                provider,
                model,
                status,
            )
            if status in (401, 403):
                raise CloudAsrError(i18n.t("云端语音 API 密钥无效或无权限")) from exc
            if status == 429:
                raise CloudAsrError(
                    i18n.t("云端语音 API 请求过于频繁，请稍后再试")
                ) from exc
            raise CloudAsrError(i18n.t(f"云端语音修改失败（HTTP {status}）")) from exc
        except (urllib.error.URLError, OSError, TimeoutError) as exc:
            _LOGGER.warning(
                "cloud asr edit network error: provider=%s model=%s error_type=%s",
                provider,
                model,
                type(exc).__name__,
            )
            raise CloudAsrError(i18n.t("无法连接云端语音服务，请检查网络")) from exc

        try:
            doc = json.loads(raw_response.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise CloudAsrError(i18n.t("云端语音服务返回了无法解析的内容")) from exc
        if not isinstance(doc, dict):
            raise CloudAsrError(i18n.t("云端语音服务返回格式异常"))
        raw_text = _extract_gemini_text(doc)
        if not raw_text:
            raise CloudAsrError(i18n.t("没有听清内容"))
        edited = _finalize_edit_output(raw_text, settings)
        _LOGGER.info(
            "cloud asr edit response ok: provider=%s model=%s out_chars=%s",
            provider,
            model,
            len(edited),
        )
        return edited

    # Whisper-based providers (Groq / OpenAI / Custom): transcribe first, then
    # try deterministic local edit rules before falling back to chat LLM.
    instruction = transcribe_pcm(
        pcm,
        settings,
        sample_rate=sample_rate,
        timeout=timeout,
        _opener=_opener,
    )
    local_result = voice_edit.apply_local_edit_command(base, instruction)
    if local_result.matched:
        _LOGGER.info(
            "cloud asr edit matched local rule: provider=%s action=%s out_chars=%s",
            provider,
            local_result.action,
            len(local_result.new_text),
        )
        return local_result.new_text
    if provider in DEFAULT_CHAT_ENDPOINTS and settings.api_key.strip():
        return _rewrite_text_via_chat_api(
            base,
            instruction,
            settings,
            timeout=timeout,
            _opener=_opener,
        )
    raise CloudAsrError(i18n.t("未识别为修改指令，已保留原句"))


class CloudAsrRunner:
    """Background worker that transcribes or edits captured PCM via CloudAsrSettings."""

    def __init__(
        self,
        settings_provider: Callable[[], CloudAsrSettings],
        *,
        transcriber: Callable[[bytes, CloudAsrSettings], str] = transcribe_pcm,
        editor: Callable[[bytes, str, CloudAsrSettings], str] = edit_text_with_audio,
    ) -> None:
        self._settings_provider = settings_provider
        self._transcriber = transcriber
        self._editor = editor
        self._queue: "queue.Queue[Optional[Tuple[str, bytes, str, Callable, bool]]]" = (
            queue.Queue()
        )
        self._thread = threading.Thread(target=self._run, name="cloud-asr", daemon=True)
        self._thread.start()

    def submit(
        self,
        pcm: bytes,
        *,
        on_result: Callable,
        include_original: bool = False,
    ) -> None:
        self._queue.put(("transcribe", bytes(pcm), "", on_result, bool(include_original)))

    def submit_edit(
        self,
        pcm: bytes,
        original_text: str,
        *,
        on_result: Callable[[str, Optional[str]], None],
    ) -> None:
        self._queue.put(("edit", bytes(pcm), str(original_text or ""), on_result, False))

    def _run(self) -> None:
        while True:
            item = self._queue.get()
            if item is None:
                return
            kind, pcm, original_text, on_result, include_original = item
            text = ""
            spoken_original = ""
            error: Optional[str] = None
            try:
                settings = self._settings_provider()
                if kind == "edit":
                    text = self._editor(pcm, original_text, settings)
                elif include_original and self._transcriber is transcribe_pcm:
                    detailed = transcribe_pcm_detailed(
                        pcm, settings, include_original=True
                    )
                    text = detailed.text
                    spoken_original = detailed.original_text
                else:
                    res = self._transcriber(pcm, settings)
                    if isinstance(res, TranscriptionResult):
                        text = res.text
                        spoken_original = res.original_text
                    else:
                        text = str(res)
            except CloudAsrError as exc:
                error = str(exc)
            except BaseException as exc:  # noqa: BLE001
                error = (
                    i18n.t("云端语音修改出错")
                    if kind == "edit"
                    else i18n.t("云端语音识别出错")
                )
                _LOGGER.warning(
                    "cloud asr error (kind=%s): error_type=%s",
                    kind,
                    type(exc).__name__,
                )
            try:
                if include_original and kind != "edit":
                    on_result(text, error, spoken_original)
                else:
                    on_result(text, error)
            except BaseException as exc:  # noqa: BLE001
                _LOGGER.warning(
                    "cloud asr callback error: error_type=%s", type(exc).__name__
                )

    def close(self) -> None:
        self._queue.put(None)
