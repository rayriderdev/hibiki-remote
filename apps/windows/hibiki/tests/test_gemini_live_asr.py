"""Unit tests for Gemini Live WebSocket ASR, Live config persistence, and full-PCM fallback."""

from __future__ import annotations

import array
import base64
import json
import queue
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from typing import List, Optional, Tuple
from unittest import mock

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from hibiki import cloud_asr, config, local_asr, voice_dictionary
from hibiki.app_voice_capture import VoiceCaptureMixin


class FakeWebSocket:
    """In-memory synchronous WebSocket double matching ``websockets.sync.client``."""

    def __init__(
        self,
        *,
        auto_setup: bool = True,
        on_send=None,
    ) -> None:
        self.sent_messages: List[dict] = []
        self._incoming: "queue.Queue[object]" = queue.Queue()
        self.closed = False
        self._auto_setup = auto_setup
        self._on_send = on_send

    def push_server_json(self, doc: dict) -> None:
        self._incoming.put(json.dumps(doc, ensure_ascii=False))

    def push_exception(self, exc: BaseException) -> None:
        self._incoming.put(exc)

    def send(self, data: str) -> None:
        if self.closed:
            raise ConnectionError("socket closed")
        doc = json.loads(data)
        self.sent_messages.append(doc)
        if self._auto_setup and "setup" in doc:
            self.push_server_json({"setupComplete": {}})
        if self._on_send is not None:
            self._on_send(self, doc)

    def recv(self, timeout: Optional[float] = None):
        if self.closed and self._incoming.empty():
            raise ConnectionError("socket closed")
        try:
            item = self._incoming.get(timeout=timeout)
        except queue.Empty as exc:
            raise TimeoutError("recv timeout") from exc
        if isinstance(item, BaseException):
            raise item
        return item

    def close(self) -> None:
        self.closed = True


def _make_pcm(value: int, samples: int = 1600) -> bytes:
    return array.array("h", [value] * samples).tobytes()


class _FakeVoiceShortcut:
    def __init__(self) -> None:
        self.lock = threading.RLock()


class _FakeLogger:
    def __init__(self) -> None:
        self.messages: List[str] = []

    def info(self, msg, *args) -> None:
        self.messages.append(msg % args if args else str(msg))

    def warning(self, msg, *args) -> None:
        self.messages.append(msg % args if args else str(msg))


class _FakeToast:
    def __init__(self) -> None:
        self.levels: List[list] = []

    def show_level(self, *args, **kwargs) -> bool:
        return True

    def update_level(self, levels) -> None:
        self.levels.append(list(levels))

    def hide_level(self) -> None:
        pass


class _FakeLocalAsrRunner:
    def __init__(self) -> None:
        self.submitted: List[Tuple[bytes, str]] = []

    def submit(self, pcm: bytes, *, on_result, output_script: str = "zh-TW") -> None:
        self.submitted.append((pcm, output_script))
        on_result("本機 Breeze 備援輸出", None)


class _HarnessCapture(VoiceCaptureMixin):
    """Minimal harness exercising dual-track PCM capture + Live + fallback takeover."""

    def __init__(
        self,
        config_root: Path,
        cfg: dict,
        *,
        ws_connect,
        fallback_handler,
    ) -> None:
        self._config_root = config_root
        self._config = cfg
        self._ws_connect = ws_connect
        self._fallback_handler = fallback_handler
        self._voice_shortcut = _FakeVoiceShortcut()
        self._logger = _FakeLogger()
        self._voice_mode_toast = _FakeToast()
        self._asr_runner = _FakeLocalAsrRunner()
        self._ble_session = None
        self._asr_active = False
        self._asr_capture_armed = False
        self._asr_finalize_pending = False
        self._asr_tail_timer = None
        self._asr_hold_timer = None
        self._asr_hold_token = None
        self._asr_slot = None
        self._asr_mode = ""
        self._asr_edit_pending = False
        self._asr_edit_target_text = ""
        self._asr_frames = []
        self._asr_samples = 0
        self._asr_recent_peaks = []
        self._asr_pending_sum = 0.0
        self._asr_pending_count = 0
        self._asr_level_sent_at = 0.0
        self._voice_auto_gain = {}
        self._voice_cycle_slot = 1
        self._last_voice_short_tap_at = 0.0
        self._plugin_voice_started_this_press = False
        self._voice_pcm_forwarding_enabled = False
        self._live_asr_session = None

        self.subtitles: List[str] = []
        self.notices: List[str] = []
        self.direct_results: List[Tuple[str, Optional[str], str]] = []
        self.result_event = threading.Event()
        self.fallback_calls: List[Tuple[bytes, cloud_asr.CloudAsrSettings]] = []

    def _set_runtime_voice_active(self, _active: bool) -> None:
        pass

    def _set_runtime_voice_result(self, _result: str) -> None:
        pass

    def _set_runtime_voice_active_slot(self, _slot: int) -> None:
        pass

    def _show_subtitle(self, text: str, *, original_text: str = "") -> None:
        self.subtitles.append(text)

    def _show_direct_asr_notice(self, message: str, **_kwargs) -> None:
        self.notices.append(message)

    def _on_direct_asr_result(
        self,
        text: str,
        error: Optional[str],
        *,
        slot: Optional[int] = None,
        original_text: str = "",
    ) -> None:
        self.direct_results.append((text, error, original_text))
        self.result_event.set()

    def _create_live_asr_session(
        self, settings: cloud_asr.CloudAsrSettings
    ) -> cloud_asr.GeminiLiveSession:
        return cloud_asr.GeminiLiveSession(
            settings,
            on_interim=self._on_live_asr_interim,
            open_timeout=0.4,
            setup_timeout=0.4,
            finalize_timeout=0.4,
            chunk_bytes=1600,
            ws_connect=self._ws_connect,
        )

    def _transcribe_fallback_pcm(
        self,
        pcm: bytes,
        settings: cloud_asr.CloudAsrSettings,
        *,
        include_original: bool = False,
    ) -> cloud_asr.TranscriptionResult:
        self.fallback_calls.append((pcm, settings))
        return self._fallback_handler(pcm, settings, include_original)


def _base_live_config(tmp_path: Path, fallback_engine: str = "gemini_rest") -> dict:
    cfg = config.default_config()
    cfg["cloud_asr_provider"] = cloud_asr.PROVIDER_GEMINI
    cfg["cloud_asr_model"] = cloud_asr.GEMINI_LIVE_MODEL
    cfg["cloud_asr_models"] = {
        cloud_asr.PROVIDER_GEMINI: cloud_asr.GEMINI_LIVE_MODEL,
        cloud_asr.PROVIDER_GROQ: "whisper-large-v3-turbo",
    }
    cfg["cloud_asr_live_fallback_engine"] = fallback_engine
    cfg["cloud_asr_live_interim_subtitle"] = True
    cfg["voice_keys"] = {
        "1": {
            "plugin": config.VOICE_KEY_PLUGIN_CLOUD_ASR,
            "gain_auto": False,
            "gain_db": 0,
        }
    }
    cloud_asr.save_api_key(
        tmp_path, "AIzaTestGeminiKey", provider=cloud_asr.PROVIDER_GEMINI
    )
    cloud_asr.save_api_key(
        tmp_path, "gsk_TestGroqKey", provider=cloud_asr.PROVIDER_GROQ
    )
    return cfg


class GeminiLiveAsrTests(unittest.TestCase):
    def test_live_model_detection_and_setup_payload(self) -> None:
        self.assertIn(
            cloud_asr.GEMINI_LIVE_MODEL,
            cloud_asr.PROVIDER_MODELS[cloud_asr.PROVIDER_GEMINI],
        )
        self.assertTrue(cloud_asr.is_gemini_live_model("gemini-transcribe-live-1"))
        self.assertFalse(cloud_asr.is_gemini_live_model("gemini-3.5-transcribe"))
        self.assertFalse(cloud_asr.is_gemini_live_model("gemini-3.5-flash-lite"))

        url = cloud_asr.build_gemini_live_ws_url("AIzaTestKey123")
        self.assertEqual(
            url,
            "wss://generativelanguage.googleapis.com/ws/"
            "google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"
            "?key=AIzaTestKey123",
        )

        # Verify dictionary injection (enabled only) and 1,000-term cap
        entries = (
            voice_dictionary.DictionaryEntry(word="DisabledTerm", enabled=False),
        ) + tuple(
            voice_dictionary.DictionaryEntry(word=f"Term{i}", aliases=(f"src{i}",))
            for i in range(1205)
        )
        settings = cloud_asr.CloudAsrSettings(
            provider=cloud_asr.PROVIDER_GEMINI,
            model=cloud_asr.GEMINI_LIVE_MODEL,
            api_key="AIzaTestKey",
            output_script=cloud_asr.OUTPUT_SCRIPT_ZH_TW,
            dictionary_entries=entries,
            live_mode="VERBATIM",
            live_language_codes="zh-TW, en-US",
        )
        payload = cloud_asr.build_gemini_live_setup_payload(settings)
        setup = payload["setup"]
        self.assertEqual(setup["model"], "models/gemini-transcribe-live-1")
        self.assertEqual(setup["generationConfig"], {"responseModalities": ["TEXT"]})
        tx = setup["inputAudioTranscription"]
        self.assertEqual(tx["mode"], "VERBATIM")
        self.assertEqual(tx["languageCodes"], ["zh-TW", "en-US"])
        self.assertEqual(len(tx["customVocabulary"]), 1000)
        self.assertEqual(tx["customVocabulary"][0], "Term0")
        self.assertEqual(tx["customVocabulary"][-1], "Term999")

    def test_live_streaming_normal_flow_interim_and_final(self) -> None:
        interims: List[str] = []
        audio_seen = bytearray()

        def _on_send(ws: FakeWebSocket, doc: dict) -> None:
            rt = doc.get("realtimeInput")
            if isinstance(rt, dict) and "audio" in rt:
                self.assertEqual(rt["audio"]["mimeType"], "audio/pcm;rate=16000")
                audio_seen.extend(base64.b64decode(rt["audio"]["data"]))
                if len(audio_seen) >= 3200:
                    ws.push_server_json(
                        {
                            "serverContent": {
                                "inputTranscription": {
                                    "text": "你好世界",
                                    "finished": False,
                                }
                            }
                        }
                    )
            elif isinstance(rt, dict) and rt.get("audioStreamEnd") is True:
                ws.push_server_json(
                    {
                        "serverContent": {
                            "inputTranscription": {
                                "text": "你好世界，这是测试。",
                                "finished": True,
                            },
                            "turnComplete": True,
                        }
                    }
                )

        fake_ws = FakeWebSocket(on_send=_on_send)
        settings = cloud_asr.CloudAsrSettings(
            provider=cloud_asr.PROVIDER_GEMINI,
            model=cloud_asr.GEMINI_LIVE_MODEL,
            api_key="AIzaDummyKey",
            output_script=cloud_asr.OUTPUT_SCRIPT_ZH_TW,
            dictionary_entries=(
                voice_dictionary.DictionaryEntry(word="HiBiKi測試", aliases=("測試",)),
            ),
        )

        session = cloud_asr.GeminiLiveSession(
            settings,
            on_interim=interims.append,
            chunk_bytes=3200,
            ws_connect=lambda url, **kw: fake_ws,
        )
        session.start()
        chunk1 = _make_pcm(1200, 1600)
        chunk2 = _make_pcm(1400, 800)
        self.assertTrue(session.send_pcm(chunk1))
        self.assertTrue(session.send_pcm(chunk2))
        result = session.finish(timeout=3.0)

        self.assertIsNotNone(result)
        assert result is not None
        self.assertFalse(session.failed)
        self.assertEqual(bytes(audio_seen), chunk1 + chunk2)
        self.assertTrue(any("你好世界" in item for item in interims))
        self.assertIn("HiBiKi測試", result.text)
        self.assertIn("這是", result.text)

    def test_live_streaming_cross_language_translation(self) -> None:
        def _on_send(ws: FakeWebSocket, doc: dict) -> None:
            rt = doc.get("realtimeInput")
            if isinstance(rt, dict) and rt.get("audioStreamEnd") is True:
                ws.push_server_json(
                    {
                        "serverContent": {
                            "inputTranscription": {
                                "text": "今天天氣很好",
                                "finished": True,
                            },
                            "turnComplete": True,
                        }
                    }
                )

        fake_ws = FakeWebSocket(on_send=_on_send)
        translate_urls: List[str] = []

        def _fake_opener(req, _timeout):
            translate_urls.append(req.full_url)
            return json.dumps(
                {
                    "candidates": [
                        {"content": {"parts": [{"text": "The weather is great today."}]}}
                    ]
                }
            ).encode("utf-8")

        settings = cloud_asr.CloudAsrSettings(
            provider=cloud_asr.PROVIDER_GEMINI,
            model=cloud_asr.GEMINI_LIVE_MODEL,
            api_key="AIzaDummyKey",
            output_script=cloud_asr.OUTPUT_SCRIPT_EN,
        )
        session = cloud_asr.GeminiLiveSession(
            settings,
            ws_connect=lambda url, **kw: fake_ws,
            _opener=_fake_opener,
        )
        session.start()
        session.send_pcm(_make_pcm(1000, 1600))
        result = session.finish(timeout=3.0)
        self.assertIsNotNone(result)
        assert result is not None
        self.assertEqual(result.text, "The weather is great today.")
        self.assertEqual(result.original_text, "今天天氣很好")
        self.assertEqual(len(translate_urls), 1)
        self.assertIn(":generateContent", translate_urls[0])

    def test_voice_edit_stays_non_streaming_for_live_model(self) -> None:
        requested_urls: List[str] = []

        def _fake_opener(req, _timeout):
            requested_urls.append(req.full_url)
            return json.dumps(
                {"candidates": [{"content": {"parts": [{"text": "下午四點開會"}]}}]}
            ).encode("utf-8")

        settings = cloud_asr.CloudAsrSettings(
            provider=cloud_asr.PROVIDER_GEMINI,
            model=cloud_asr.GEMINI_LIVE_MODEL,
            api_key="AIzaDummyKey",
            output_script=cloud_asr.OUTPUT_SCRIPT_ZH_TW,
        )
        edited = cloud_asr.edit_text_with_audio(
            _make_pcm(900, 1600),
            "下午三點開會",
            settings,
            _opener=_fake_opener,
        )
        self.assertEqual(edited, "下午四點開會")
        self.assertEqual(len(requested_urls), 1)
        self.assertNotIn("gemini-transcribe-live-1", requested_urls[0])
        self.assertIn(":generateContent", requested_urls[0])

    def test_startup_failure_preserves_recording_and_falls_back_with_full_pcm(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            def _failing_connect(url, **kw):
                raise ConnectionRefusedError("429 / network unreachable")

            cfg = _base_live_config(
                tmp_path, fallback_engine=cloud_asr.FALLBACK_GEMINI_REST
            )
            harness = _HarnessCapture(
                tmp_path,
                cfg,
                ws_connect=_failing_connect,
                fallback_handler=lambda pcm, settings, _inc: cloud_asr.TranscriptionResult(
                    text="備援完成整段內容", original_text="備援完成整段內容"
                ),
            )

            f1 = array.array("h", [500] * 800)
            f2 = array.array("h", [700] * 800)
            f3 = array.array("h", [900] * 800)
            expected_full_pcm = f1.tobytes() + f2.tobytes() + f3.tobytes()

            with harness._voice_shortcut.lock:
                harness._asr_slot = 1
                harness._asr_mode = config.VOICE_KEY_PLUGIN_CLOUD_ASR
                harness._store_asr_frame_locked(f1)
                harness._start_openmexia_asr_locked(1)
                time.sleep(0.08)
                harness._store_asr_frame_locked(f2)
                harness._store_asr_frame_locked(f3)
                harness._finish_openmexia_asr_locked("release", close_mic=False)

            self.assertTrue(harness.result_event.wait(timeout=3.0))
            self.assertEqual(len(harness.fallback_calls), 1)
            fallback_pcm, fallback_settings = harness.fallback_calls[0]
            self.assertEqual(fallback_pcm, expected_full_pcm)
            self.assertEqual(fallback_settings.provider, cloud_asr.PROVIDER_GEMINI)
            self.assertEqual(
                fallback_settings.resolved_model(),
                cloud_asr.DEFAULT_GEMINI_REST_FALLBACK_MODEL,
            )
            self.assertEqual(
                harness.direct_results,
                [("備援完成整段內容", None, "備援完成整段內容")],
            )
            self.assertTrue(
                any("备份引擎" in n or "備份引擎" in n for n in harness.notices)
            )

    def test_midstream_disconnect_falls_back_with_complete_pcm_to_groq(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sent_audio_count = 0

            def _on_send(ws: FakeWebSocket, doc: dict) -> None:
                nonlocal sent_audio_count
                rt = doc.get("realtimeInput")
                if isinstance(rt, dict) and "audio" in rt:
                    sent_audio_count += 1
                    if sent_audio_count == 1:
                        ws.push_server_json(
                            {
                                "serverContent": {
                                    "inputTranscription": {
                                        "text": "前半句",
                                        "finished": False,
                                    }
                                }
                            }
                        )
                    elif sent_audio_count == 2:
                        ws.push_exception(ConnectionResetError("mid-stream disconnect"))

            fake_ws = FakeWebSocket(on_send=_on_send)
            cfg = _base_live_config(tmp_path, fallback_engine=cloud_asr.FALLBACK_GROQ)
            harness = _HarnessCapture(
                tmp_path,
                cfg,
                ws_connect=lambda url, **kw: fake_ws,
                fallback_handler=lambda pcm, settings, _inc: cloud_asr.TranscriptionResult(
                    text="前半句加上後半句完整重轉", original_text="前半句加上後半句完整重轉"
                ),
            )

            f1 = array.array("h", [600] * 800)
            f2 = array.array("h", [800] * 800)
            f3 = array.array("h", [1100] * 800)
            expected_full_pcm = f1.tobytes() + f2.tobytes() + f3.tobytes()

            with harness._voice_shortcut.lock:
                harness._asr_slot = 1
                harness._asr_mode = config.VOICE_KEY_PLUGIN_CLOUD_ASR
                harness._start_openmexia_asr_locked(1)
                harness._store_asr_frame_locked(f1)
                time.sleep(0.12)
                harness._store_asr_frame_locked(f2)
                time.sleep(0.12)
                harness._store_asr_frame_locked(f3)
                harness._finish_openmexia_asr_locked("release", close_mic=False)

            self.assertTrue(harness.result_event.wait(timeout=3.0))
            self.assertTrue(any("前半句" in s for s in harness.subtitles))
            self.assertEqual(len(harness.fallback_calls), 1)
            fallback_pcm, fallback_settings = harness.fallback_calls[0]
            self.assertEqual(fallback_pcm, expected_full_pcm)
            self.assertEqual(fallback_settings.provider, cloud_asr.PROVIDER_GROQ)
            self.assertEqual(
                fallback_settings.resolved_model(), "whisper-large-v3-turbo"
            )
            self.assertEqual(
                harness.direct_results,
                [("前半句加上後半句完整重轉", None, "前半句加上後半句完整重轉")],
            )
            self.assertTrue(
                any("备份引擎" in n or "備份引擎" in n for n in harness.notices)
            )

    def test_finalize_timeout_falls_back_to_local_breeze(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            # Server acknowledges setup but never replies after audioStreamEnd
            silent_ws = FakeWebSocket(on_send=None)
            cfg = _base_live_config(
                tmp_path, fallback_engine=cloud_asr.FALLBACK_LOCAL_BREEZE
            )
            harness = _HarnessCapture(
                tmp_path,
                cfg,
                ws_connect=lambda url, **kw: silent_ws,
                fallback_handler=lambda pcm, settings, _inc: cloud_asr.TranscriptionResult(
                    text="unused"
                ),
            )

            f1 = array.array("h", [750] * 800)
            f2 = array.array("h", [850] * 800)
            expected_full_pcm = f1.tobytes() + f2.tobytes()

            with mock.patch.object(local_asr, "model_available", return_value=True):
                with harness._voice_shortcut.lock:
                    harness._asr_slot = 1
                    harness._asr_mode = config.VOICE_KEY_PLUGIN_CLOUD_ASR
                    harness._start_openmexia_asr_locked(1)
                    harness._store_asr_frame_locked(f1)
                    harness._store_asr_frame_locked(f2)
                    harness._finish_openmexia_asr_locked("release", close_mic=False)

                self.assertTrue(harness.result_event.wait(timeout=3.0))

            self.assertEqual(len(harness._asr_runner.submitted), 1)
            self.assertEqual(harness._asr_runner.submitted[0][0], expected_full_pcm)
            self.assertEqual(harness.direct_results, [("本機 Breeze 備援輸出", None, "")])

    def test_live_config_persistence_roundtrip_and_normalization(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            cfg = config.default_config()
            self.assertEqual(config.cloud_asr_live_mode(cfg), "SMART")
            self.assertEqual(config.cloud_asr_live_language_codes(cfg), "")
            self.assertTrue(config.cloud_asr_live_interim_subtitle(cfg))
            self.assertEqual(
                config.cloud_asr_live_fallback_engine(cfg), "gemini_rest"
            )

            cfg["cloud_asr_live_mode"] = "verbatim"
            cfg["cloud_asr_live_language_codes"] = "zh_TW; en-US, invalid$$"
            cfg["cloud_asr_live_interim_subtitle"] = False
            cfg["cloud_asr_live_fallback_engine"] = "groq"
            config.save_config(cfg_path, cfg)

            reloaded = config.load_config(cfg_path)
            self.assertEqual(config.cloud_asr_live_mode(reloaded), "VERBATIM")
            self.assertEqual(
                config.cloud_asr_live_language_codes(reloaded), "zh-TW,en-US"
            )
            self.assertFalse(config.cloud_asr_live_interim_subtitle(reloaded))
            self.assertEqual(config.cloud_asr_live_fallback_engine(reloaded), "groq")

            reloaded["cloud_asr_live_mode"] = "INVALID"
            reloaded["cloud_asr_live_fallback_engine"] = "unknown_engine"
            self.assertEqual(config.cloud_asr_live_mode(reloaded), "SMART")
            self.assertEqual(
                config.cloud_asr_live_fallback_engine(reloaded), "gemini_rest"
            )


if __name__ == "__main__":
    unittest.main()
