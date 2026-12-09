"""Unit tests for Taiwan localization, direct offline/cloud ASR, and Win+H toggle mode."""

from __future__ import annotations

import io
import json
import logging
import tempfile
import unittest
import urllib.error
import wave
from pathlib import Path

from hibiki import (
    cloud_asr,
    config,
    i18n,
    local_asr,
    text_injector_windows,
    voice_controller,
    voice_shortcut_session,
    zh_tw_converter,
)


class _DummyTrace:
    def current_context(self):
        return {"attempt_id": "", "session_id": "", "gesture_id": ""}

    def current_gesture(self, *_args, **_kwargs):
        return ""

    def emit(self, *_args, **_kwargs):
        pass


class TaiwanLocalizationTests(unittest.TestCase):
    def tearDown(self) -> None:
        i18n.set_locale(i18n.DEFAULT_LOCALE)

    def test_phrase_protection_and_taiwan_terminology(self) -> None:
        self.assertEqual(
            zh_tw_converter.to_zh_tw(
                "开源免费的蓝牙遥控器驱动，用电视遥控器控制电脑。",
                use_opencc=False,
            ),
            "開源免費的藍牙遙控器驅動程式，用電視遙控器控制電腦。",
        )
        self.assertEqual(
            zh_tw_converter.to_zh_tw("未设置", use_opencc=False),
            "未設定",
        )
        self.assertEqual(
            zh_tw_converter.to_zh_tw("全局布局与虚拟声卡", use_opencc=False),
            "全域版面配置與虛擬音效卡",
        )
        self.assertEqual(
            zh_tw_converter.to_zh_tw(
                "点击访问官网 https://example.com/a/b 下载 %1",
                use_opencc=False,
            ),
            "點擊造訪官網 https://example.com/a/b 下載 %1",
        )

    def test_speech_idioms_conversion(self) -> None:
        converted = zh_tw_converter.to_zh_tw(
            "我用鼠标点击屏幕里的视频，顺便查一下地铁和宽带。",
            speech_mode=True,
            use_opencc=False,
        )
        self.assertIn("滑鼠", converted)
        self.assertIn("螢幕", converted)
        self.assertIn("影片", converted)
        self.assertIn("捷運", converted)
        self.assertIn("寬頻", converted)

    def test_locale_switching_and_font_fallbacks(self) -> None:
        self.assertEqual(i18n.DEFAULT_LOCALE, i18n.LOCALE_ZH_TW)
        i18n.set_locale(i18n.LOCALE_ZH_TW)
        self.assertEqual(i18n.t("快速配置"), "快速設定")
        self.assertEqual(i18n.cjk_font_fallbacks()[0], "Microsoft JhengHei UI")

        i18n.set_locale(i18n.LOCALE_ZH_CN)
        self.assertEqual(i18n.t("快速配置"), "快速配置")
        self.assertEqual(i18n.cjk_font_fallbacks()[0], "Microsoft YaHei UI")


class LocalAsrTaiwanTests(unittest.TestCase):
    def test_model_mirrors_prioritize_huggingface_for_taiwan(self) -> None:
        tw_urls = local_asr.model_base_urls_for_locale(i18n.LOCALE_ZH_TW)
        cn_urls = local_asr.model_base_urls_for_locale(i18n.LOCALE_ZH_CN)
        self.assertTrue(tw_urls[0].startswith("https://huggingface.co/weemed/Breeze-ASR-26-ct2"))
        self.assertTrue(cn_urls[0].startswith("https://hf-mirror.com/weemed/Breeze-ASR-26-ct2"))

        tw_tok = local_asr.tokenizer_base_urls_for_locale(i18n.LOCALE_ZH_TW)
        cn_tok = local_asr.tokenizer_base_urls_for_locale(i18n.LOCALE_ZH_CN)
        self.assertTrue(tw_tok[0].startswith("https://huggingface.co/openai/whisper-large-v2"))
        self.assertTrue(cn_tok[0].startswith("https://hf-mirror.com/openai/whisper-large-v2"))

    def test_install_and_remove_breeze_asr_26_files(self) -> None:
        from unittest import mock

        downloaded = []

        def _fake_download(url: str, destination: Path) -> None:
            downloaded.append((url, destination.name))
            destination.write_bytes(b"ok")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertFalse(local_asr.model_available(root))
            with mock.patch.object(local_asr, "_download", side_effect=_fake_download):
                local_asr.install_model(root, locale=i18n.LOCALE_ZH_TW)

            self.assertTrue(local_asr.model_available(root))
            self.assertEqual(
                [name for _url, name in downloaded],
                list(local_asr.MODEL_FILES),
            )
            self.assertIn("weemed/Breeze-ASR-26-ct2", downloaded[0][0])
            self.assertIn("openai/whisper-large-v2", downloaded[-1][0])

            local_asr.remove_model(root)
            self.assertFalse(local_asr.model_available(root))

    def test_local_speech_client_converts_output_to_zh_tw_and_chunks_long_audio(self) -> None:
        class _FakeSegment:
            def __init__(self, text: str) -> None:
                self.text = text

        class _FakeWhisperModel:
            def __init__(self) -> None:
                self.calls = []

            def transcribe(self, audio, **kwargs):
                self.calls.append((len(audio), kwargs))
                return ([_FakeSegment("打开软件并检查网络配置")], None)

        client = local_asr.LocalSpeechClient(Path(tempfile.gettempdir()))
        fake_model = _FakeWhisperModel()
        client._model = fake_model
        pcm = b"\x00\x01" * 160

        tw_text = client.transcribe(pcm, output_script="zh-TW")
        cn_text = client.transcribe(pcm, output_script="zh-CN")
        self.assertEqual(tw_text, "開啟軟體並檢查網路設定")
        self.assertEqual(cn_text, "打开软件并检查网络配置")
        self.assertEqual(fake_model.calls[0][1]["language"], "zh")
        self.assertEqual(fake_model.calls[0][1]["beam_size"], 1)

        # >29s audio should split into multiple <=29s chunks
        fake_model.calls.clear()
        long_pcm = b"\x00\x01" * (local_asr.SAMPLE_RATE * 35)
        client.transcribe(long_pcm, output_script="zh-TW")
        self.assertEqual(len(fake_model.calls), 2)
        self.assertEqual(fake_model.calls[0][0], local_asr.MAX_CHUNK_SECONDS * local_asr.SAMPLE_RATE)
        self.assertEqual(fake_model.calls[1][0], 6 * local_asr.SAMPLE_RATE)


class CloudAsrTests(unittest.TestCase):
    def test_pcm_to_wav_bytes_produces_valid_wav(self) -> None:
        pcm = b"\x01\x00\x02\x00" * 100
        wav_data = cloud_asr.pcm_to_wav_bytes(pcm, sample_rate=16000)
        with wave.open(io.BytesIO(wav_data), "rb") as handle:
            self.assertEqual(handle.getnchannels(), 1)
            self.assertEqual(handle.getsampwidth(), 2)
            self.assertEqual(handle.getframerate(), 16000)
            self.assertEqual(handle.readframes(handle.getnframes()), pcm)

    def test_gemini_request_uses_header_key_and_converts_zh_tw(self) -> None:
        captured = {}

        def _fake_opener(req, timeout):
            captured["url"] = req.full_url
            captured["headers"] = dict(req.header_items())
            captured["timeout"] = timeout
            return json.dumps(
                {
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {"thought": True, "text": "internal reasoning"},
                                    {"text": "请帮我打开软件和视频"},
                                ]
                            }
                        }
                    ]
                }
            ).encode("utf-8")

        settings = cloud_asr.CloudAsrSettings(
            provider=cloud_asr.PROVIDER_GEMINI,
            api_key="test-gemini-secret",
            output_script=cloud_asr.OUTPUT_SCRIPT_ZH_TW,
        )
        text = cloud_asr.transcribe_pcm(
            b"\x01\x00" * 80, settings, _opener=_fake_opener
        )
        self.assertNotIn("test-gemini-secret", captured["url"])
        self.assertEqual(
            captured["headers"].get("X-goog-api-key"), "test-gemini-secret"
        )
        self.assertTrue(
            str(captured["headers"].get("User-agent", "")).startswith("MoteDeck/")
        )
        self.assertNotIn("internal reasoning", text)
        self.assertIn("軟體", text)
        self.assertIn("影片", text)

    def test_groq_whisper_multipart_request(self) -> None:
        captured = {}

        def _fake_opener(req, _timeout):
            captured["url"] = req.full_url
            captured["headers"] = dict(req.header_items())
            captured["body"] = req.data
            return json.dumps({"text": "使用鼠标和键盘"}).encode("utf-8")

        settings = cloud_asr.CloudAsrSettings(
            provider=cloud_asr.PROVIDER_GROQ,
            api_key="gsk_test",
            output_script=cloud_asr.OUTPUT_SCRIPT_ZH_TW,
        )
        text = cloud_asr.transcribe_pcm(
            b"\x01\x00" * 80, settings, _opener=_fake_opener
        )
        self.assertEqual(
            captured["url"], "https://api.groq.com/openai/v1/audio/transcriptions"
        )
        self.assertEqual(captured["headers"].get("Authorization"), "Bearer gsk_test")
        # Cloudflare blocks default Python-urllib User-Agent with HTTP 403/1010.
        self.assertTrue(
            str(captured["headers"].get("User-agent", "")).startswith("MoteDeck/")
        )
        self.assertIn(b"whisper-large-v3-turbo", captured["body"])
        self.assertEqual(text, "使用滑鼠和鍵盤")

    def test_http_errors_and_missing_key(self) -> None:
        settings = cloud_asr.CloudAsrSettings(provider=cloud_asr.PROVIDER_GEMINI)
        with self.assertRaises(cloud_asr.CloudAsrError):
            cloud_asr.transcribe_pcm(b"\x01\x00" * 40, settings)

        def _unauthorized(req, _timeout):
            raise urllib.error.HTTPError(
                req.full_url, 401, "Unauthorized", {}, None
            )

        settings_with_key = cloud_asr.CloudAsrSettings(
            provider=cloud_asr.PROVIDER_OPENAI, api_key="bad-key"
        )
        with self.assertRaises(cloud_asr.CloudAsrError):
            cloud_asr.transcribe_pcm(
                b"\x01\x00" * 40, settings_with_key, _opener=_unauthorized
            )

    def test_secret_roundtrip_and_clear(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertFalse(cloud_asr.api_key_configured(root))
            cloud_asr.save_api_key(root, "secret-key-123")
            self.assertTrue(cloud_asr.api_key_configured(root))
            self.assertEqual(cloud_asr.load_api_key(root), "secret-key-123")
            cloud_asr.save_api_key(root, "")
            self.assertFalse(cloud_asr.api_key_configured(root))
            self.assertEqual(cloud_asr.load_api_key(root), "")

    def test_per_provider_api_key_isolation_and_legacy_migration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Saving Groq key must NOT mark Gemini or OpenAI as configured.
            cloud_asr.save_api_key(root, "gsk_groq_only", provider=cloud_asr.PROVIDER_GROQ)
            self.assertTrue(cloud_asr.api_key_configured(root, provider=cloud_asr.PROVIDER_GROQ))
            self.assertFalse(cloud_asr.api_key_configured(root, provider=cloud_asr.PROVIDER_GEMINI))
            self.assertFalse(cloud_asr.api_key_configured(root, provider=cloud_asr.PROVIDER_OPENAI))

            # Saving Gemini key keeps Groq intact and OpenAI still unset.
            cloud_asr.save_api_key(root, "AIza_gemini_key", provider=cloud_asr.PROVIDER_GEMINI)
            self.assertEqual(
                cloud_asr.load_api_key(root, provider=cloud_asr.PROVIDER_GROQ),
                "gsk_groq_only",
            )
            self.assertEqual(
                cloud_asr.load_api_key(root, provider=cloud_asr.PROVIDER_GEMINI),
                "AIza_gemini_key",
            )
            self.assertFalse(cloud_asr.api_key_configured(root, provider=cloud_asr.PROVIDER_OPENAI))

            # Clearing Gemini leaves Groq untouched.
            cloud_asr.save_api_key(root, "", provider=cloud_asr.PROVIDER_GEMINI)
            self.assertFalse(cloud_asr.api_key_configured(root, provider=cloud_asr.PROVIDER_GEMINI))
            self.assertTrue(cloud_asr.api_key_configured(root, provider=cloud_asr.PROVIDER_GROQ))

            # Legacy v1 single-key file with gsk_ prefix only attributes to Groq.
            cloud_asr.secret_path(root).write_text(
                json.dumps({"encoding": "plain", "data": "gsk_legacy_key"}),
                encoding="utf-8",
            )
            self.assertTrue(cloud_asr.api_key_configured(root, provider=cloud_asr.PROVIDER_GROQ))
            self.assertFalse(cloud_asr.api_key_configured(root, provider=cloud_asr.PROVIDER_GEMINI))
            self.assertFalse(cloud_asr.api_key_configured(root, provider=cloud_asr.PROVIDER_OPENAI))

    def test_gemini_dedicated_transcribe_payload_audio_transcription_and_translation(self) -> None:
        calls = []

        def _fake_opener(req, _timeout):
            body = json.loads(req.data.decode("utf-8"))
            calls.append((req.full_url, body))
            if "gemini-3.5-transcribe:generateContent" in req.full_url:
                return json.dumps(
                    {
                        "candidates": [
                            {
                                "content": {
                                    "parts": [
                                        {
                                            "audioTranscription": {
                                                "text": "今日はいい天気ですね"
                                            }
                                        }
                                    ]
                                }
                            }
                        ]
                    }
                ).encode("utf-8")
            # Translation call via Gemini flash text model
            return json.dumps(
                {
                    "candidates": [
                        {
                            "content": {
                                "parts": [{"text": "今天天氣真好"}]
                            }
                        }
                    ]
                }
            ).encode("utf-8")

        settings = cloud_asr.CloudAsrSettings(
            provider=cloud_asr.PROVIDER_GEMINI,
            api_key="AIza_test",
            output_script=cloud_asr.OUTPUT_SCRIPT_ZH_TW,
        )
        self.assertEqual(settings.resolved_model(), "gemini-3.5-transcribe")
        result = cloud_asr.transcribe_pcm_detailed(
            b"\x01\x00" * 80,
            settings,
            include_original=True,
            _opener=_fake_opener,
        )
        self.assertEqual(len(calls), 2)
        tx_url, tx_body = calls[0]
        self.assertIn("gemini-3.5-transcribe:generateContent", tx_url)
        self.assertNotIn("generationConfig", tx_body)
        self.assertIn("inlineData", tx_body["contents"][0]["parts"][0])
        self.assertEqual(result.original_text, "今日はいい天気ですね")
        self.assertEqual(result.text, "今天天氣真好")

    def test_per_provider_model_presets_and_config_isolation(self) -> None:
        self.assertIn("gemini-3.5-transcribe", cloud_asr.provider_model_presets("gemini"))
        self.assertIn("whisper-large-v3-turbo", cloud_asr.provider_model_presets("groq"))
        self.assertIn("whisper-large-v3", cloud_asr.provider_model_presets("groq"))
        cfg = config.default_config()
        cfg["cloud_asr_provider"] = "gemini"
        cfg["cloud_asr_model"] = "gemini-3.5-transcribe"
        cfg["cloud_asr_models"] = {"gemini": "gemini-3.5-transcribe"}
        self.assertEqual(config.cloud_asr_model(cfg, provider="gemini"), "gemini-3.5-transcribe")
        self.assertEqual(config.cloud_asr_model(cfg, provider="groq"), "")


class DirectTextInjectorTests(unittest.TestCase):
    def test_utf16_code_units_handles_cjk_newlines_and_emoji(self) -> None:
        units = text_injector_windows.utf16_code_units("台灣\r\n😀")
        # 2 BMP chars + 1 LF + 2 UTF-16 surrogate units for emoji
        self.assertEqual(len(units), 5)
        self.assertEqual(units[2], 0x000A)

    def test_build_unicode_events_and_send(self) -> None:
        sent_batches = []
        ok = text_injector_windows.inject_text(
            "你好\n世界",
            mode=text_injector_windows.INPUT_MODE_UNICODE,
            _unicode_sender=lambda evs: (sent_batches.append(evs), len(evs))[1],
        )
        self.assertTrue(ok)
        self.assertEqual(len(sent_batches), 1)
        # 5 chars * (down + up) = 10 INPUT events
        self.assertEqual(len(sent_batches[0]), 10)
        # Middle newline should emit VK_RETURN (0x0D)
        self.assertEqual(sent_batches[0][4].union.ki.wVk, 0x0D)

    def test_clipboard_mode_dispatch(self) -> None:
        pasted = []
        ok = text_injector_windows.inject_text(
            "測試貼上",
            mode=text_injector_windows.INPUT_MODE_CLIPBOARD,
            _paste_trigger=lambda: pasted.append(True),
        )
        self.assertTrue(ok)
        self.assertEqual(pasted, [True])

    def test_clipboard_paste_calls_win32_send_key_combo_tap_and_unicode_falls_back(self) -> None:
        from unittest import mock

        from hibiki import win32_input

        written = []
        tapped = []
        with mock.patch.object(
            text_injector_windows, "_read_clipboard_text_windows", return_value="old"
        ), mock.patch.object(
            text_injector_windows,
            "_write_clipboard_text_windows",
            side_effect=lambda txt: (written.append(txt), True)[1],
        ), mock.patch.object(
            win32_input,
            "send_key_combo_tap",
            side_effect=lambda tokens: tapped.append(tuple(tokens)),
        ), mock.patch.object(text_injector_windows.time, "sleep", return_value=None):
            ok = text_injector_windows.paste_text_via_clipboard(
                "台灣繁體貼上", restore_previous=False
            )
            self.assertTrue(ok)
            self.assertEqual(written, ["台灣繁體貼上"])
            self.assertEqual(tapped, [("ctrl", "v")])

            # Unicode SendInput failure should fall back to clipboard paste.
            written.clear()
            tapped.clear()
            with mock.patch.object(
                text_injector_windows, "send_unicode_text", return_value=False
            ):
                ok_fallback = text_injector_windows.inject_text(
                    "自動回退貼上", mode=text_injector_windows.INPUT_MODE_UNICODE
                )
            self.assertTrue(ok_fallback)
            self.assertEqual(written, ["自動回退貼上"])
            self.assertEqual(tapped, [("ctrl", "v")])


class ToggleModeShortcutSessionTests(unittest.TestCase):
    def test_toggle_mode_taps_on_press_and_release_without_repeat(self) -> None:
        events = []
        services = voice_shortcut_session.ShortcutServices(
            configured_backend=lambda: "test",
            resume_tracking=lambda: None,
            set_result=lambda _r: None,
            current_state=lambda: None,
            request_cleanup=lambda _r: None,
            prepare_mute_guard=lambda: None,
        )
        session = voice_shortcut_session.VoiceShortcutSession(
            hotkey_text="win+h",
            logger=logging.getLogger("test.toggle"),
            trace=_DummyTrace(),
            services=services,
        )
        session.send_action = lambda action, tokens, inject_mode=None, require_tracked_hold=True: events.append(
            (action, tokens)
        )

        self.assertTrue(
            session.apply(
                voice_controller.VoiceHostAction.KEY_DOWN,
                toggle_mode=True,
            )
        )
        self.assertTrue(session.pending_toggle_mode)
        self.assertIsNone(session.repeat_timer)
        self.assertEqual(
            events,
            [
                (voice_controller.VoiceHostAction.KEY_DOWN, ("win", "h")),
                (voice_controller.VoiceHostAction.KEY_UP, ("win", "h")),
            ],
        )

        self.assertTrue(session.apply(voice_controller.VoiceHostAction.KEY_UP))
        self.assertFalse(session.pending_toggle_mode)
        self.assertEqual(
            events,
            [
                (voice_controller.VoiceHostAction.KEY_DOWN, ("win", "h")),
                (voice_controller.VoiceHostAction.KEY_UP, ("win", "h")),
                (voice_controller.VoiceHostAction.KEY_DOWN, ("win", "h")),
                (voice_controller.VoiceHostAction.KEY_UP, ("win", "h")),
            ],
        )


class TaiwanConfigAndInstallerTests(unittest.TestCase):
    def test_default_config_and_direct_asr_voice_keys(self) -> None:
        cfg = config.default_config()
        self.assertEqual(cfg["selected_device_profile"], "chromecast-remote")
        self.assertEqual(config.ui_language(cfg), "zh_TW")
        self.assertEqual(config.asr_output_script(cfg), "zh-TW")
        self.assertEqual(config.direct_text_input_mode(cfg), "unicode")
        self.assertEqual(config.cloud_asr_provider(cfg), "gemini")

        cfg, local_slot = config.ensure_local_asr_voice_key(cfg)
        self.assertIsNotNone(local_slot)
        # Idempotent
        cfg2, local_slot_2 = config.ensure_local_asr_voice_key(cfg)
        self.assertEqual(local_slot, local_slot_2)

        cfg, cloud_slot = config.ensure_cloud_asr_voice_key(cfg2)
        self.assertIsNotNone(cloud_slot)
        entry = config.voice_key_config(cfg, local_slot)
        assert entry is not None
        self.assertFalse(config.is_locked_plugin_id(entry["plugin"]))
        self.assertTrue(config.is_shortcut_managed_plugin_id(entry["plugin"]))

        # User can delete direct ASR keys
        cfg_removed = config.remove_voice_key_config(cfg, local_slot)
        self.assertIsNone(config.local_asr_voice_key_slot(cfg_removed))

    def test_toggle_mode_persists_through_save_and_load(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            cfg = config.default_config()
            cfg = config.update_voice_key_config(
                cfg, 1, name="Windows 語音輸入", hotkey="win+h", toggle_mode=True
            )
            cfg["ui_language"] = "zh_CN"
            cfg["cloud_asr_provider"] = "groq"
            loaded = config.save_config_and_load(path, cfg)
            self.assertTrue(config.voice_key_toggle_mode(loaded, 1))
            self.assertEqual(config.ui_language(loaded), "zh_CN")
            self.assertEqual(config.cloud_asr_provider(loaded), "groq")

    def test_power_saving_modes_tray_offline_badge_and_dialect_notes(self) -> None:
        from PySide6.QtGui import QImage
        from hibiki import resources

        cfg = config.default_config()
        self.assertEqual(config.power_saving_mode(cfg), config.POWER_SAVING_NORMAL)

        p_none = config.power_saving_profile(config.POWER_SAVING_NONE)
        p_norm = config.power_saving_profile(config.POWER_SAVING_NORMAL)
        p_aggr = config.power_saving_profile(config.POWER_SAVING_AGGRESSIVE)
        self.assertTrue(p_none["prevent_system_sleep"])
        self.assertFalse(p_norm["prevent_system_sleep"])
        self.assertFalse(p_aggr["prevent_system_sleep"])
        self.assertLess(p_none["voice_retry_delays"][0], p_norm["voice_retry_delays"][0])
        self.assertLess(p_norm["voice_retry_delays"][0], p_aggr["voice_retry_delays"][0])

        # Verify 4-language labels for power-saving modes
        prev = i18n.current_locale()
        try:
            i18n.set_locale(i18n.LOCALE_ZH_TW)
            self.assertEqual(config.power_saving_mode_label("none"), "不節能")
            self.assertEqual(config.power_saving_mode_label("aggressive"), "積極")
            i18n.set_locale(i18n.LOCALE_EN)
            self.assertEqual(config.power_saving_mode_label("none"), "Off")
            self.assertEqual(config.power_saving_mode_label("aggressive"), "Aggressive")
            i18n.set_locale(i18n.LOCALE_JA)
            self.assertEqual(config.power_saving_mode_label("none"), "オフ")
            self.assertEqual(config.power_saving_mode_label("normal"), "標準")
        finally:
            i18n.set_locale(prev)

        # Verify offline tray icon contains unmistakable red badge pixels in bottom-right
        stopped_path = resources.find_tray_icon("off")
        self.assertIsNotNone(stopped_path)
        img = QImage(str(stopped_path))
        self.assertFalse(img.isNull())
        red_pixels = 0
        for y in range(img.height() // 2, img.height()):
            for x in range(img.width() // 2, img.width()):
                c = img.pixelColor(x, y)
                if c.alpha() > 200 and c.red() > 200 and c.green() < 100 and c.blue() < 100:
                    red_pixels += 1
        self.assertGreater(red_pixels, 20)

    def test_portable_config_root_uses_sibling_data_dir_when_frozen(self) -> None:
        import os
        import sys
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            portable_root = Path(tmp) / "MoteDeck-Portable"
            data_dir = portable_root / "data"
            app_dir = portable_root / "app"
            data_dir.mkdir(parents=True)
            app_dir.mkdir(parents=True)

            # Main executable at <portable>/MoteDeck.exe
            with mock.patch.object(sys, "frozen", True, create=True), mock.patch.object(
                sys, "executable", str(portable_root / "MoteDeck.exe")
            ), mock.patch.dict(os.environ, {"MOTEDECK_PORTABLE_DIR": ""}):
                self.assertEqual(config.config_root().resolve(), data_dir.resolve())

            # Helper executable at <portable>/app/MoteDeckHidHelper.exe shares the same data/
            with mock.patch.object(sys, "frozen", True, create=True), mock.patch.object(
                sys, "executable", str(app_dir / "MoteDeckHidHelper.exe")
            ), mock.patch.dict(os.environ, {"MOTEDECK_PORTABLE_DIR": ""}):
                self.assertEqual(config.config_root().resolve(), data_dir.resolve())

    def test_installer_includes_traditional_chinese_default(self) -> None:
        installer_dir = Path(__file__).resolve().parents[1] / "installer"
        isl = (installer_dir / "ChineseTraditional.isl").read_text(encoding="utf-8-sig")
        self.assertIn("LanguageID=$0404", isl)
        self.assertIn("LanguageCodePage=950", isl)

        for iss_name in ("HibikiSetup.iss", "HibikiSetupUniversal.iss"):
            iss = (installer_dir / iss_name).read_text(encoding="utf-8")
            trad_pos = iss.find('Name: "chinesetrad"')
            simp_pos = iss.find('Name: "chinesesimp"')
            self.assertGreater(trad_pos, -1, iss_name)
            self.assertGreater(simp_pos, trad_pos, iss_name)


class TaiwanQtQmlSmokeTests(unittest.TestCase):
    def test_qml_pages_compile_and_live_retranslate_between_zh_tw_and_zh_cn(self) -> None:
        try:
            import PySide6  # noqa: F401
        except ImportError:
            self.skipTest("PySide6-Essentials not installed in this environment")

        import os
        import subprocess
        import sys

        repo_pkg_dir = Path(__file__).resolve().parents[1]
        script = """
import os, tempfile
from pathlib import Path
tmp = tempfile.mkdtemp(prefix="motedeck-tw-qml-")
os.environ["LOCALAPPDATA"] = tmp
os.environ["APPDATA"] = tmp

from PySide6.QtCore import QObject, QUrl
from PySide6.QtQml import QQmlComponent
from PySide6.QtQuickControls2 import QQuickStyle
QQuickStyle.setStyle("FluentWinUI3")

from hibiki import i18n, qt_settings_app

classes = qt_settings_app._load_qt_classes()
app = classes["QGuiApplication"].instance() or classes["QGuiApplication"]([])
qt_settings_app._apply_application_identity(app)
model = classes["ButtonMappingModel"]()
controller = classes["SettingsController"](model)
diagnostics = classes["DiagnosticsController"](controller, Path(tmp), auto_refresh=False)

i18n.set_locale(controller.uiLanguage)
qt_settings_app._apply_ui_font_fallbacks(app, controller.uiLanguage)
translator = i18n.create_qt_translator(app)
assert translator is not None
app.installTranslator(translator)

classes["qmlRegisterSingletonInstance"](classes["SettingsController"], "HibikiSettings", 1, 0, "SettingsController", controller)
classes["qmlRegisterSingletonInstance"](classes["ButtonMappingModel"], "HibikiSettings", 1, 0, "ButtonMappingModel", model)
classes["qmlRegisterSingletonInstance"](classes["DiagnosticsController"], "HibikiSettings", 1, 0, "DiagnosticsController", diagnostics)

engine = classes["QQmlApplicationEngine"]()
warnings = []
engine.warnings.connect(lambda items: warnings.extend(str(w.toString()) for w in items))
qml_dir = qt_settings_app._qml_directory()
engine.addImportPath(str(qml_dir))
engine.load(QUrl.fromLocalFile(str(qml_dir / "main.qml")))
roots = engine.rootObjects()
assert roots, f"main.qml failed to load: {warnings}"
root = roots[0]
app.processEvents()

lang_row = root.findChild(QObject, "languageRow")
assert lang_row is not None
assert lang_row.property("titleText") == "語言", lang_row.property("titleText")

qs_dialog = root.findChild(QObject, "quickSetupDialog")
assert qs_dialog is not None
assert qs_dialog.property("title") == "快速設定", qs_dialog.property("title")
assert qs_dialog.property("showAdvancedTargets") is False

controller.setUiLanguageIndex(1)
engine.retranslate()
app.processEvents()
assert lang_row.property("titleText") == "语言", lang_row.property("titleText")
assert qs_dialog.property("title") == "快速配置", qs_dialog.property("title")

controller.setUiLanguageIndex(0)
engine.retranslate()
app.processEvents()
assert lang_row.property("titleText") == "語言"

# Show window offscreen so all layouts & Repeater cards have real geometry
root.show()
for _ in range(10):
    app.processEvents()

# Load ALL pages (Device=0, Buttons=1, Voice=2) and verify ZERO Simplified
# Chinese leftovers across rendered QML labels, cards, action editor, and combos!
for idx in (0, 1, 2):
    root.requestPage(idx)
    for _ in range(15):
        app.processEvents()

root.requestPage(1)
for _ in range(15):
    app.processEvents()

buttons_loader = root.findChild(QObject, "buttonsPageLoader")
voice_loader = root.findChild(QObject, "voicePageLoader")
assert buttons_loader is not None and buttons_loader.property("item") is not None, "ButtonsPage did not load"
assert voice_loader is not None and voice_loader.property("item") is not None, "VoicePage did not load"
buttons_page = buttons_loader.property("item")
voice_page = voice_loader.property("item")

def _walk_objects(root_obj):
    seen = set()
    stack = [root_obj]
    while stack:
        obj = stack.pop()
        if obj is None or id(obj) in seen:
            continue
        seen.add(id(obj))
        try:
            _ = obj.objectName()
        except RuntimeError:
            continue
        yield obj
        for prop in ("item", "contentItem", "header", "footer", "background"):
            try:
                sub = obj.property(prop)
            except Exception:
                sub = None
            if isinstance(sub, QObject):
                stack.append(sub)
        if hasattr(obj, "childItems"):
            try:
                for child in obj.childItems():
                    stack.append(child)
            except Exception:
                pass
        if hasattr(obj, "findChildren"):
            try:
                for child in obj.findChildren(QObject):
                    stack.append(child)
            except Exception:
                pass
        try:
            for child in obj.children():
                stack.append(child)
        except Exception:
            pass

all_buttons_objs = list(_walk_objects(buttons_page))
mapping_texts = {}
edit_cards = []
for obj in all_buttons_objs:
    try:
        name = obj.objectName()
    except RuntimeError:
        continue
    if name.startswith("mappingSinglePrimaryText_") or name.startswith("mappingDoublePrimaryText_"):
        mapping_texts[name] = str(obj.property("text"))
    elif name.startswith("editMapping_") and obj.property("visible") is True:
        edit_cards.append(obj)

# Verify G9N9N (chromecast-remote) is the default remote with 15 buttons
assert controller.isRc003Device is False
assert "Chromecast-remote-photo.png" in controller.photoSource, controller.photoSource
assert model.rowCount() == 15, model.rowCount()
hero_label = root.findChild(QObject, "currentDeviceNameLabel")
assert hero_label is not None
assert hero_label.property("text") == "Google TV 遙控器（G9N9N）", hero_label.property("text")

assert mapping_texts, "No mapping card labels found"
assert "顯示桌面" in mapping_texts.values(), mapping_texts
assert "系統靜音" in mapping_texts.values(), mapping_texts
assert "語音1" in mapping_texts.values(), mapping_texts
assert "—" in mapping_texts.values(), mapping_texts
assert "未設定" not in mapping_texts.values(), mapping_texts
assert "未设置" not in mapping_texts.values(), mapping_texts
assert "系统静音" not in mapping_texts.values(), mapping_texts

# Open the action editor for an editable mapping card so sections & InjectModeCombo render
assert edit_cards, "No visible editMapping_ cards found"
edit_cards[0].clicked.emit()
for _ in range(15):
    app.processEvents()

action_editor = buttons_page.findChild(QObject, "actionEditorDialog")
assert action_editor is not None
editor_texts = set()
for obj in _walk_objects(action_editor):
    try:
        txt = obj.property("text")
        disp = obj.property("displayText")
    except RuntimeError:
        continue
    if isinstance(txt, str) and txt.strip():
        editor_texts.add(txt.strip())
    if isinstance(disp, str) and disp.strip():
        editor_texts.add(disp.strip())
assert "滑鼠操作" in editor_texts, editor_texts
assert "系統與媒體" in editor_texts, editor_texts
assert "應用程式" in editor_texts, editor_texts
assert any("預設" in t for t in editor_texts), editor_texts

# Strictly Simplified-only Han characters that never appear in Traditional Chinese
SIMPLIFIED_ONLY = set(
    "设语键标驱动认应单双长显录声软网连线选项页启关闭删导进缓诊断蓝遥与体备暂换击旧编辑"
    "机电脑视个们为从会来时无发开经过还这实产号资听说话请确调节点链转译简统数据务权员装级贴"
)
ALLOWED_EXACT = {"简体中文", "简体中文（原样）"}

leaks = []
for container in (root, buttons_page, voice_page, action_editor, qs_dialog):
    for obj in _walk_objects(container):
        try:
            meta = obj.metaObject()
            cls = meta.className() if meta else ""
            obj_name = obj.objectName() or cls
        except RuntimeError:
            continue
        if any(k in cls for k in ("Label", "Text", "Button", "ComboBox")):
            for prop in ("text", "displayText", "title", "placeholderText"):
                try:
                    val = obj.property(prop)
                except RuntimeError:
                    continue
                if isinstance(val, str) and val.strip():
                    stripped = val.strip()
                    if stripped in ALLOWED_EXACT or "简体中文" in stripped:
                        continue
                    bad = [ch for ch in stripped if ch in SIMPLIFIED_ONLY]
                    if bad:
                        leaks.append((obj_name, prop, stripped, "".join(sorted(set(bad)))))

assert not leaks, f"Found Simplified Chinese leftovers in zh_TW UI: {leaks[:20]}"

assert controller.createWindowsVoiceTypingKey() is True
assert controller.windowsVoiceTypingHotkeyText != ""
assert controller.createLocalAsrVoiceKey() is True
assert controller.localAsrVoiceKeyCreated is True
assert controller.saveCloudAsrApiKey("demo-key-xyz") is True
assert controller.cloudAsrKeyConfigured is True
assert controller.createCloudAsrVoiceKey() is True
assert controller.cloudAsrVoiceKeyCreated is True

# Exercise keyboard macro & voice dictionary controller APIs live
import json as _json
saved_macro_id = controller.saveKeyboardMacro(
    "",
    "複製貼上測試",
    _json.dumps([
        {"type": "key", "hotkey": "ctrl+c"},
        {"type": "delay", "ms": 80},
        {"type": "text", "text": "台灣測試"},
    ]),
)
assert saved_macro_id != ""
assert controller.keyboardMacroCount == 1
assert controller.isKeyboardMacroText(controller.keyboardMacroText(saved_macro_id))
assert controller.deleteKeyboardMacro(saved_macro_id) is True
assert controller.keyboardMacroCount == 0

assert controller.upsertVoiceDictionaryEntry("", "MoteDeck", "摩特碟克, 莫特戴克", True) is True
assert controller.voiceDictionaryCount == 1
assert controller.importVoiceDictionaryBulk("聯發科 = 連發科\\nBreeze-ASR") == 2
assert controller.voiceDictionaryCount == 3
assert controller.removeVoiceDictionaryEntry("MoteDeck") is True
assert controller.voiceDictionaryCount == 2

assert controller.voiceEditLastEnabled is True
controller.setVoiceEditLastEnabled(False)
assert controller.voiceEditLastEnabled is False
controller.setVoiceEditLastEnabled(True)
assert controller.voiceEditLastEnabled is True
assert "语音修改上一句" in controller.primaryActionOptionsFor("volume_mute")
assert "语音修改上一句" not in controller.primaryActionOptionsFor("mic")
assert controller.isVoiceModeCycleText("语音修改上一句") is True
assert "语种输出切换" in controller.primaryActionOptionsFor("volume_mute")
assert "语种输出切换" not in controller.primaryActionOptionsFor("mic")
assert controller.isVoiceModeCycleText("语种输出切换") is True
assert controller.asrOutputCycleSummary == "繁中 → 簡中 → EN → 日本語"
assert controller.moveAsrOutputCycleItem("ja", -1) is True
assert controller.asrOutputCycleSummary == "繁中 → 簡中 → 日本語 → EN"
assert controller.setAsrOutputCycleEnabled("zh-CN", False) is True
assert controller.asrOutputCycleSummary == "繁中 → 日本語 → EN"
assert controller.resetAsrOutputCycle() is True
assert controller.asrOutputCycleSummary == "繁中 → 簡中 → EN → 日本語"
assert "文字选取模式" in controller.primaryActionOptionsFor("youtube")
assert controller.isVoiceModeCycleText("文字选取模式") is True

# Verify horizontal hero remote & sidebar integrated status+battery widget
root.requestPage(0)
for _ in range(10):
    app.processEvents()
hero_photo = root.findChild(QObject, "deviceHeroPhoto")
hero_img = root.findChild(QObject, "deviceHeroPhotoImage")
hero_right = root.findChild(QObject, "deviceHeroRightColumn")
sidebar_status = root.findChild(QObject, "sidebarRemoteStatus")
sidebar_conn_label = root.findChild(QObject, "sidebarConnectionStateLabel")
assert hero_photo is not None and hero_img is not None and hero_right is not None
assert sidebar_status is not None and sidebar_conn_label is not None
assert hero_photo.property("useShaderEffects") is False
assert hero_img.property("visible") is True
assert float(hero_img.property("rotation")) == -90.0
assert root.findChild(QObject, "deviceHeroPhotoSoftwareFade") is None
assert float(hero_img.property("height")) >= 340.0
assert hero_img.property("source").toString().endswith("Chromecast-remote-photo.png")
assert float(hero_right.property("x")) > float(hero_photo.property("x"))

# Verify WD-XL Lubrifont TC loaded and applied to rendered UI labels
name_label = root.findChild(QObject, "currentDeviceNameLabel")
assert name_label is not None
assert name_label.property("font").family() == "WDXL Lubrifont TC", name_label.property("font").family()

# Verify First-Run sidebar page loads cleanly
root.requestPage(3)
for _ in range(15):
    app.processEvents()
first_run_loader = root.findChild(QObject, "firstRunPageLoader")
assert first_run_loader is not None and first_run_loader.property("item") is not None
first_run_page = first_run_loader.property("item")
assert first_run_page.findChild(QObject, "firstRunApiGuideCard") is not None

# Verify subtitle controller API & VoicePage subtitle controls
assert controller.subtitleEnabled is False
controller.setSubtitleEnabled(True)
assert controller.subtitleEnabled is True
controller.setSubtitleFontSize(54)
assert controller.subtitleFontSize == 54
controller.setSubtitlePositionIndex(2)
assert controller.subtitlePositionIndex == 2
controller.setSubtitleOutlineColor("#581C87")
assert controller.subtitleOutlineColor == "#581C87"
controller.resetSubtitleSettings()
assert controller.subtitleFontSize == 42
controller.setSubtitleEnabled(False)
assert "开启/关闭字幕" in controller.primaryActionOptionsFor("volume_mute")
assert "开启/关闭字幕" not in controller.primaryActionOptionsFor("mic")
assert controller.isVoiceModeCycleText("开启/关闭字幕") is True

for page_name in (
    "DevicePage.qml",
    "ButtonsPage.qml",
    "VoicePage.qml",
    "FirstRunPage.qml",
    "QuickSetupDialog.qml",
    "MacroEditorDialog.qml",
    "VoiceDictionaryDialog.qml",
):
    comp = QQmlComponent(engine, QUrl.fromLocalFile(str(qml_dir / page_name)))
    assert comp.status() == QQmlComponent.Status.Ready, f"{page_name}: {comp.errorString()}"

assert not warnings, f"QML warnings: {warnings}"
print("OK")
"""
        env = dict(os.environ)
        env["PYTHONPATH"] = str(repo_pkg_dir / "src")
        env["QT_QPA_PLATFORM"] = "offscreen"
        result = subprocess.run(
            [sys.executable, "-c", script],
            cwd=str(repo_pkg_dir),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(
            result.returncode,
            0,
            f"QML smoke subprocess failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}",
        )


class TaiwanVoiceManualTests(unittest.TestCase):
    def test_taiwan_voice_manual_files_exist_and_have_no_simplified_leftovers(self) -> None:
        from hibiki import resources

        html_path = resources.find_local_voice_help_html()
        self.assertIsNotNone(html_path)
        assert html_path is not None
        self.assertTrue(html_path.is_file())
        md_path = html_path.with_name("README.md")
        self.assertTrue(md_path.is_file())

        # Characters in _S2T_CHARS that are also valid Traditional Chinese in
        # specific words (e.g. "制" in "機制" / "控制").
        valid_traditional_dual_use = {"制"}
        simplified_only = {
            k for k, v in zh_tw_converter._S2T_CHARS.items()
            if k != v and k not in valid_traditional_dual_use
        }
        # Only allow the exact literal UI chip label "简体中文".
        for doc_path in (html_path, md_path):
            content = doc_path.read_text(encoding="utf-8")
            for required in (
                "Breeze-ASR-26",
                "G9N9N",
                "CABLE Input",
                "CABLE Output",
                "切換模式",
                "拖曳提示氣泡",
            ):
                self.assertIn(required, content, f"{doc_path.name} missing {required}")
            scrubbed = content.replace("简体中文", "")
            leaks = sorted({ch for ch in scrubbed if ch in simplified_only})
            self.assertEqual(
                leaks,
                [],
                f"{doc_path.name} contains Simplified-only characters: {''.join(leaks)}",
            )

    def test_open_voice_key_tutorial_uses_local_html_in_zh_tw_and_url_in_zh_cn(self) -> None:
        from unittest import mock

        from hibiki import qt_settings_app, resources, shell_targets

        local_guide = resources.find_local_voice_help_html()
        self.assertIsNotNone(local_guide)
        assert local_guide is not None

        try:
            classes = qt_settings_app._load_qt_classes()
        except Exception as exc:
            self.skipTest(f"Qt classes unavailable: {exc}")

        SettingsController = classes["SettingsController"]
        opened: list[str] = []

        class _FakeController:
            _VOICE_PAGE_INDEX = 2

            def _report_external_target(self, result, page_index):
                pass

        def _fake_open(target: str):
            opened.append(target)
            return shell_targets.ExternalTargetResult(
                outcome=shell_targets.ExternalTargetOutcome.OPENED,
                target=target,
            )

        prev_locale = i18n.current_locale()
        try:
            with mock.patch.object(shell_targets, "open_external_target", side_effect=_fake_open):
                i18n.set_locale(i18n.LOCALE_ZH_TW)
                self.assertTrue(SettingsController.openVoiceKeyTutorial(_FakeController()))
                self.assertEqual(opened[-1], str(local_guide))

                i18n.set_locale(i18n.LOCALE_ZH_CN)
                self.assertTrue(SettingsController.openVoiceKeyTutorial(_FakeController()))
                self.assertEqual(opened[-1], qt_settings_app.VOICE_KEY_TUTORIAL_URL)

                i18n.set_locale(i18n.LOCALE_ZH_TW)
                with mock.patch.object(resources, "find_local_voice_help_html", return_value=None):
                    self.assertTrue(SettingsController.openVoiceKeyTutorial(_FakeController()))
                    self.assertEqual(opened[-1], qt_settings_app.VOICE_KEY_TUTORIAL_URL)
        finally:
            i18n.set_locale(prev_locale)


class KeyboardMacroTests(unittest.TestCase):
    def test_macro_storage_playback_and_button_action_roundtrip(self) -> None:
        from hibiki import key_mapping, keyboard_macro, mapping_presets, settings_ui

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            macro = keyboard_macro.normalize_macro(
                {
                    "id": "macro_demo",
                    "name": "複製並貼上",
                    "steps": [
                        {"type": "key", "hotkey": "Ctrl+C"},
                        {"type": "delay", "ms": 120},
                        {"type": "text", "text": "台灣測試"},
                        {"type": "key", "hotkey": "enter"},
                    ],
                }
            )
            saved = keyboard_macro.save_macros(root, [macro])
            self.assertEqual(len(saved), 1)
            loaded = keyboard_macro.load_macros(root)
            self.assertEqual(loaded, saved)

            # Reject Ctrl+Alt+Delete for Windows safety
            with self.assertRaises(ValueError):
                keyboard_macro.normalize_key_step_hotkey("ctrl+alt+delete")

            # Playback executes key/delay/text in exact order
            timeline = []
            ok = keyboard_macro.play_macro(
                loaded[0],
                text_mode="unicode",
                inter_step_delay=0.0,
                _key_tap=lambda tokens: timeline.append(("key", tokens)),
                _text_sender=lambda text, mode: (timeline.append(("text", text, mode)), True)[1],
                _sleep=lambda secs: timeline.append(("sleep", round(secs, 3))),
            )
            self.assertTrue(ok)
            self.assertEqual(
                timeline,
                [
                    ("key", ("ctrl", "c")),
                    ("sleep", 0.12),
                    ("text", "台灣測試", "unicode"),
                    ("key", ("enter",)),
                ],
            )

            # ButtonAction & settings_ui & mapping_presets round-trip
            settings_ui.set_keyboard_macro_labels({"macro_demo": "複製並貼上"})
            action = key_mapping.ButtonAction(
                key_mapping.ActionKind.KEYBOARD_MACRO, macro="macro_demo"
            )
            raw = action.to_dict()
            self.assertEqual(raw, {"kind": "keyboard_macro", "keys": [], "macro": "macro_demo"})
            restored = key_mapping.ButtonAction.from_dict(raw)
            self.assertEqual(restored, action)
            display = settings_ui._action_to_display(action)
            self.assertEqual(display, "键盘宏：複製並貼上")
            parsed = settings_ui._display_to_action(display)
            self.assertEqual(parsed, action)
            validated = mapping_presets._validate_action(raw, "ok", "single_click", "chromecast-remote")
            self.assertEqual(validated, action)

    def test_chromecast_voice_accepts_stream_ids_above_128(self) -> None:
        from hibiki import chromecast_voice

        for stream_id in (1, 128, 144, 255):
            rec = chromecast_voice.Recording()
            rec.control(bytes([0x04, 0x03, 0x02, stream_id]), 1.0)
            self.assertEqual(
                rec.control_result,
                "accepted_start",
                f"stream_id={stream_id} should be accepted",
            )


class VoiceDictionaryTests(unittest.TestCase):
    def test_dictionary_storage_bulk_import_and_asr_integration(self) -> None:
        from hibiki import voice_dictionary

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bulk = voice_dictionary.parse_bulk_lines(
                "MoteDeck = 摩特碟克, 莫特戴克\n"
                "聯發科 = 連發科\n"
                "Breeze-ASR\n"
                "OpenAI = open ai\n"
            )
            saved = voice_dictionary.save_entries(root, bulk)
            self.assertEqual(len(saved), 4)
            loaded = voice_dictionary.load_entries(root)
            self.assertEqual(len(loaded), 4)

            prompt_terms = voice_dictionary.build_prompt_terms(loaded)
            self.assertIn("MoteDeck", prompt_terms)
            self.assertIn("聯發科", prompt_terms)
            self.assertIn("Breeze-ASR", prompt_terms)

            corrected = voice_dictionary.apply_replacements(
                "我用摩特碟克搭配連發科模型和 open ai 測試", loaded
            )
            self.assertEqual(corrected, "我用MoteDeck搭配聯發科模型和 OpenAI 測試")

            # LocalSpeechClient passes initial_prompt and applies replacements
            class _FakeSegment:
                def __init__(self, text: str) -> None:
                    self.text = text

            class _FakeWhisperModel:
                def __init__(self) -> None:
                    self.kwargs = None

                def transcribe(self, audio, **kwargs):
                    self.kwargs = kwargs
                    return [_FakeSegment("使用摩特碟克连接连发科")], None

            fake_model = _FakeWhisperModel()
            client = local_asr.LocalSpeechClient(root)
            client._model = fake_model
            local_text = client.transcribe(b"\x00\x01" * 1600, output_script="zh-TW")
            self.assertIn("MoteDeck", fake_model.kwargs.get("initial_prompt", ""))
            self.assertEqual(local_text, "使用MoteDeck連線聯發科")

            # Cloud ASR (Gemini & Groq) receives prompt hints and applies replacements
            captured_gemini = {}

            def _fake_gemini(req, _timeout):
                captured_gemini["body"] = req.data.decode("utf-8")
                return json.dumps(
                    {"candidates": [{"content": {"parts": [{"text": "测试莫特戴克和连发科"}]}}]}
                ).encode("utf-8")

            gemini_text = cloud_asr.transcribe_pcm(
                b"\x01\x00" * 80,
                cloud_asr.CloudAsrSettings(
                    provider=cloud_asr.PROVIDER_GEMINI,
                    model="gemini-3.5-flash-lite",
                    api_key="demo",
                    output_script=cloud_asr.OUTPUT_SCRIPT_ZH_TW,
                    dictionary_entries=tuple(loaded),
                ),
                _opener=_fake_gemini,
            )
            self.assertIn("MoteDeck", captured_gemini["body"])
            self.assertEqual(gemini_text, "測試MoteDeck和聯發科")

            captured_groq = {}

            def _fake_groq(req, _timeout):
                captured_groq["body"] = req.data.decode("utf-8", "ignore")
                return json.dumps({"text": "摩特碟克 open ai"}).encode("utf-8")

            groq_text = cloud_asr.transcribe_pcm(
                b"\x01\x00" * 80,
                cloud_asr.CloudAsrSettings(
                    provider=cloud_asr.PROVIDER_GROQ,
                    api_key="demo",
                    output_script=cloud_asr.OUTPUT_SCRIPT_ZH_TW,
                    dictionary_entries=tuple(loaded),
                ),
                _opener=_fake_groq,
            )
            self.assertIn("MoteDeck", captured_groq["body"])
            self.assertEqual(groq_text, "MoteDeck OpenAI")


class VoiceEditTests(unittest.TestCase):
    def test_local_edit_rules_cover_replace_delete_clear_append_and_rewrite(self) -> None:
        from hibiki import voice_edit

        cases = [
            ("今天天氣很好", "把好改成壞", True, "今天天氣很壞", "replace"),
            ("今天天氣很好", "把好字改成壞字", True, "今天天氣很壞", "replace"),
            ("請把檔案寄給王先生", "將王改為李", True, "請把檔案寄給李先生", "replace"),
            ("明天去台北", "不是台北是台中", True, "明天去台中", "replace"),
            ("明天去台北", "台北改成高雄", True, "明天去高雄", "replace"),
            ("使用 hello 測試", "把HELLO改成Hi", True, "使用 Hi 測試", "replace"),
            ("今天真的很開心", "把真的刪掉", True, "今天很開心", "delete"),
            ("今天真的很開心", "刪掉真的", True, "今天很開心", "delete"),
            ("今天天氣很好喔", "刪掉最後兩個字", True, "今天天氣很", "delete"),
            ("今天天氣很好喔", "刪掉最後3個字", True, "今天天氣", "delete"),
            ("今天天氣很好", "全部刪掉", True, "", "clear"),
            ("今天天氣很好", "清空", True, "", "clear"),
            ("今天天氣很好", "撤銷", True, "", "clear"),
            ("今天天氣很好", "加上驚嘆號", True, "今天天氣很好！", "append"),
            ("今天天氣很好", "後面加上謝謝", True, "今天天氣很好謝謝", "append"),
            ("今天天氣很好", "整句改成明天見", True, "明天見", "rewrite"),
            ("今天天氣很好", "請幫我改得更禮貌一點", False, "今天天氣很好", ""),
        ]
        for original, cmd, expected_matched, expected_text, expected_action in cases:
            result = voice_edit.apply_local_edit_command(original, cmd)
            self.assertEqual(result.matched, expected_matched, f"cmd={cmd}")
            self.assertEqual(result.new_text, expected_text, f"cmd={cmd}")
            self.assertEqual(result.action, expected_action, f"cmd={cmd}")

    def test_common_prefix_diff_and_replace_previous_text_minimal_backspaces(self) -> None:
        from hibiki import voice_edit

        self.assertEqual(voice_edit.common_prefix_diff("今天去台北玩", "今天去台中玩"), (2, "中玩"))
        self.assertEqual(voice_edit.common_prefix_diff("今天天氣很好", ""), (6, ""))
        self.assertEqual(voice_edit.common_prefix_diff("今天天氣很好", "今天天氣很好！"), (0, "！"))

        bs_events = []
        uni_events = []
        ok = text_injector_windows.replace_previous_text(
            "今天去台北玩",
            "今天去台中玩",
            mode=text_injector_windows.INPUT_MODE_UNICODE,
            _backspace_sender=lambda evs: (bs_events.extend(evs), len(evs))[1],
            _unicode_sender=lambda evs: (uni_events.extend(evs), len(evs))[1],
        )
        self.assertTrue(ok)
        # 2 backspaces -> 4 keyboard events (down+up each)
        self.assertEqual(len(bs_events), 4)
        # 2 chars "中玩" -> 4 unicode events (down+up each)
        self.assertEqual(len(uni_events), 4)

        # Clear entire previous sentence sends backspaces only, no Unicode events
        bs_events.clear()
        uni_events.clear()
        ok_clear = text_injector_windows.replace_previous_text(
            "刪除這句",
            "",
            mode=text_injector_windows.INPUT_MODE_UNICODE,
            _backspace_sender=lambda evs: (bs_events.extend(evs), len(evs))[1],
            _unicode_sender=lambda evs: (uni_events.extend(evs), len(evs))[1],
        )
        self.assertTrue(ok_clear)
        self.assertEqual(len(bs_events), 8)
        self.assertEqual(len(uni_events), 0)

    def test_cloud_asr_edit_gemini_and_groq_fast_and_llm_fallback(self) -> None:
        # 1. Gemini direct audio edit + thought filtering + <EMPTY> clear
        gemini_requests = []

        def _fake_gemini(req, _timeout):
            gemini_requests.append(req.data.decode("utf-8"))
            if "清空測試" in gemini_requests[-1]:
                return json.dumps(
                    {"candidates": [{"content": {"parts": [{"text": "<EMPTY>"}]}}]}
                ).encode("utf-8")
            return json.dumps(
                {
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {"text": "thinking...", "thought": True},
                                    {"text": "明天去台中开会"},
                                ]
                            }
                        }
                    ]
                }
            ).encode("utf-8")

        gemini_settings = cloud_asr.CloudAsrSettings(
            provider=cloud_asr.PROVIDER_GEMINI,
            model="gemini-3.5-flash-lite",
            api_key="demo-gemini",
            output_script=cloud_asr.OUTPUT_SCRIPT_ZH_TW,
        )
        edited = cloud_asr.edit_text_with_audio(
            b"\x01\x00" * 80,
            "明天去台北開會",
            gemini_settings,
            _opener=_fake_gemini,
        )
        self.assertEqual(edited, "明天去台中開會")
        self.assertIn("明天去台北開會", gemini_requests[0])

        cleared = cloud_asr.edit_text_with_audio(
            b"\x01\x00" * 80,
            "清空測試",
            gemini_settings,
            _opener=_fake_gemini,
        )
        self.assertEqual(cleared, "")

        # 2. Groq fast local-rule path: only 1 request (Whisper), no chat LLM round-trip
        groq_urls = []

        def _fake_groq_fast(req, _timeout):
            groq_urls.append(req.full_url)
            return json.dumps({"text": "把台北改成高雄"}).encode("utf-8")

        groq_settings = cloud_asr.CloudAsrSettings(
            provider=cloud_asr.PROVIDER_GROQ,
            api_key="demo-groq",
            output_script=cloud_asr.OUTPUT_SCRIPT_ZH_TW,
        )
        groq_fast = cloud_asr.edit_text_with_audio(
            b"\x01\x00" * 80,
            "明天去台北",
            groq_settings,
            _opener=_fake_groq_fast,
        )
        self.assertEqual(groq_fast, "明天去高雄")
        self.assertEqual(len(groq_urls), 1)
        self.assertIn("/audio/transcriptions", groq_urls[0])

        # 3. Groq open-ended rewrite falls back to /chat/completions, handles 404 model fallback & strips <think>
        groq_fallback_reqs = []

        def _fake_groq_llm(req, _timeout):
            groq_fallback_reqs.append((req.full_url, dict(req.header_items())))
            if "/audio/transcriptions" in req.full_url:
                return json.dumps({"text": "幫我改得更客氣一點"}).encode("utf-8")
            body = json.loads(req.data.decode("utf-8"))
            if body["model"] == cloud_asr.DEFAULT_CHAT_MODEL_CANDIDATES[cloud_asr.PROVIDER_GROQ][0]:
                raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, None)
            return json.dumps(
                {
                    "choices": [
                        {
                            "message": {
                                "content": "<think>rewrite politely</think>麻煩您盡快協助處理，謝謝！"
                            }
                        }
                    ]
                }
            ).encode("utf-8")

        groq_llm = cloud_asr.edit_text_with_audio(
            b"\x01\x00" * 80,
            "快點處理",
            groq_settings,
            _opener=_fake_groq_llm,
        )
        self.assertEqual(groq_llm, "麻煩您盡快協助處理，謝謝！")
        self.assertEqual(len(groq_fallback_reqs), 3)
        self.assertIn("/chat/completions", groq_fallback_reqs[2][0])

    def test_local_asr_runner_submit_edit_and_config_persistence(self) -> None:
        import threading as _threading

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg_file = config.config_path(root)
            cfg = config.default_config()
            self.assertTrue(config.voice_edit_last_enabled(cfg))
            cfg["voice_edit_last_enabled"] = False
            config.save_config(cfg_file, cfg)
            reloaded = config.load_config(cfg_file)
            self.assertFalse(config.voice_edit_last_enabled(reloaded))

            class _FakeClient:
                def __init__(self, reply: str) -> None:
                    self.reply = reply

                def transcribe(self, pcm: bytes, *, output_script: str = "zh-TW") -> str:
                    return self.reply

            done = _threading.Event()
            out = {}
            runner = local_asr.LocalAsrRunner(root, client=_FakeClient("把A改成B"))
            try:
                runner.submit_edit(
                    b"\x01\x00" * 80,
                    "這是A測試",
                    on_result=lambda txt, err: (out.update(txt=txt, err=err), done.set()),
                )
                self.assertTrue(done.wait(3.0))
                self.assertIsNone(out["err"])
                self.assertEqual(out["txt"], "這是B測試")
            finally:
                runner.close()

    def test_voice_edit_double_tap_and_tap_then_hold_state_machine(self) -> None:
        import logging as _logging
        import threading as _threading
        import time as _time
        from hibiki.app_voice_capture import VoiceCaptureMixin
        from hibiki.app_voice_config import VoiceConfigMixin

        class _DummyShortcut:
            def __init__(self) -> None:
                self.lock = _threading.RLock()

        class _Harness(VoiceConfigMixin, VoiceCaptureMixin):
            def __init__(self) -> None:
                self._config = config.default_config()
                self._config["voice_edit_last_enabled"] = True
                self._config["voice_cycle_short_press"] = True
                self._config["voice_key_configs"] = [
                    config._default_voice_key_config(
                        slot=1, name="輸入法", hotkey="win+h", enabled=True
                    ),
                    config._default_voice_key_config(
                        slot=2, name="雲端AI", plugin=config.VOICE_KEY_PLUGIN_CLOUD_ASR, enabled=True
                    ),
                ]
                self._voice_shortcut = _DummyShortcut()
                self._voice_cycle_slot = 2
                self._logger = _logging.getLogger("test.voice_edit")
                self._last_direct_asr_text = "今天去台北"
                self._last_direct_asr_at = _time.monotonic()
                self._last_direct_asr_slot = 2
                self._last_voice_short_tap_at = 0.0
                self._last_voice_short_tap_prev_slot = None
                self._voice_edit_armed_until = 0.0
                self._asr_edit_pending = False
                self._asr_edit_target_text = ""
                self._asr_active = False
                self._asr_capture_armed = False
                self._asr_slot = None
                self._asr_mode = ""
                self._asr_hold_timer = None
                self._asr_hold_token = None
                self._asr_frames = []
                self._asr_samples = 0
                self._asr_recent_peaks = []
                self._asr_pending_sum = 0.0
                self._asr_pending_count = 0
                self._plugin_voice_started_this_press = False
                self._voice_pcm_forwarding_enabled = False
                self.notices = []
                self.active_slots = []

            def _voice_cycle_enabled(self) -> bool:
                return True

            def _active_voice_slot(self) -> int:
                return self._voice_cycle_slot

            def _end_latched_voice_session_for_cycle_locked(self) -> None:
                pass

            def _advance_voice_cycle_slot_locked(self) -> int:
                self._voice_cycle_slot = 1 if self._voice_cycle_slot == 2 else 2
                return self._voice_cycle_slot

            def _show_voice_mode_toast(self, slot: int) -> None:
                pass

            def _set_runtime_voice_active_slot(self, slot: int) -> None:
                self.active_slots.append(slot)

            def _set_runtime_voice_active(self, active: bool) -> None:
                pass

            def _set_runtime_voice_result(self, result: str) -> None:
                pass

            def _schedule_openmexia_profile_for_slot(self, slot: int) -> None:
                pass

            def _show_voice_level_capsule(self) -> None:
                pass

            def _show_direct_asr_notice(self, message: str, **kwargs) -> None:
                self.notices.append((message, kwargs))

            def _openmexia_asr_ready(self, slot) -> bool:
                return slot == 2

            def _arm_asr_hold_timer_locked(self, slot: int) -> bool:
                self._asr_capture_armed = True
                return True

        # Gesture A: Tap #1 (cycles 2 -> 1), then immediate hold restores slot 2 & locks edit target
        h = _Harness()
        h._handle_voice_short_tap_locked("tap1")
        self.assertEqual(h._voice_cycle_slot, 1)
        self.assertTrue(h._begin_chromecast_openmexia_voice())
        self.assertEqual(h._asr_slot, 2)
        self.assertTrue(h._asr_edit_pending)
        h._start_openmexia_asr_locked(2)
        self.assertEqual(h._voice_cycle_slot, 2)
        self.assertEqual(h._asr_edit_target_text, "今天去台北")

        # Gesture B: Double-tap arms voice edit, restores slot 2, shows toast, then later hold locks edit target
        h2 = _Harness()
        h2._handle_voice_short_tap_locked("tap1")
        self.assertEqual(h2._voice_cycle_slot, 1)
        h2._handle_voice_short_tap_locked("tap2")
        self.assertEqual(h2._voice_cycle_slot, 2)
        self.assertGreater(h2._voice_edit_armed_until, _time.monotonic())
        self.assertTrue(
            any("修正" in msg and "今天去台北" in msg and kw.get("duration_ms") == 30000 for msg, kw in h2.notices)
        )
        # Simulate 3 seconds later -> still within 30s armed window
        h2._last_voice_short_tap_at = 0.0
        self.assertTrue(h2._begin_chromecast_openmexia_voice())
        h2._start_openmexia_asr_locked(2)
        self.assertEqual(h2._asr_edit_target_text, "今天去台北")
        self.assertEqual(h2._voice_edit_armed_until, 0.0)

        # Dedicated button (e.g. volume_mute -> VOICE_EDIT_LAST) works even when double-tap switch is off
        from hibiki import button_gesture, key_mapping, mapping_presets, settings_ui

        action = key_mapping.ButtonAction(key_mapping.ActionKind.VOICE_EDIT_LAST)
        self.assertEqual(
            key_mapping.ButtonAction.from_dict(action.to_dict()),
            action,
        )
        display = settings_ui._action_to_display(action)
        self.assertEqual(display, "语音修改上一句")
        self.assertEqual(settings_ui._display_to_action(display), action)
        self.assertEqual(
            mapping_presets._validate_action(
                action.to_dict(), "volume_mute", "single_click", "chromecast-remote"
            ),
            action,
        )

        h3 = _Harness()
        h3._config["voice_edit_last_enabled"] = False
        h3._voice_cycle_slot = 1  # currently on non-ASR slot
        h3._arm_voice_edit_by_button("volume_mute", button_gesture.ButtonTrigger.SINGLE_CLICK)
        self.assertEqual(h3._voice_cycle_slot, 2)
        self.assertGreater(h3._voice_edit_armed_until, _time.monotonic())
        self.assertTrue(h3._begin_chromecast_openmexia_voice())
        h3._start_openmexia_asr_locked(2)
        self.assertEqual(h3._asr_edit_target_text, "今天去台北")
        self.assertEqual(h3._voice_edit_armed_until, 0.0)

        # Pressing the assigned button a second time while armed cancels it cleanly
        h3._arm_voice_edit_by_button("volume_mute", button_gesture.ButtonTrigger.SINGLE_CLICK)
        self.assertGreater(h3._voice_edit_armed_until, _time.monotonic())
        h3._arm_voice_edit_by_button("volume_mute", button_gesture.ButtonTrigger.SINGLE_CLICK)
        self.assertEqual(h3._voice_edit_armed_until, 0.0)
        self.assertTrue(any("取消" in msg for msg, _kw in h3.notices))

        # Verify VoicePage.qml no longer mounts the ambient microphone WaveRipple
        voice_qml = (
            Path(__file__).resolve().parents[1]
            / "src"
            / "hibiki"
            / "qml"
            / "VoicePage.qml"
        ).read_text(encoding="utf-8")
        self.assertNotIn("voiceLevelRipple", voice_qml)
        self.assertNotIn("startMicrophoneLevelMonitor", voice_qml)

    def test_text_selection_mode_shift_lock_and_auto_exit(self) -> None:
        import logging as _logging
        import threading as _threading
        from hibiki import button_gesture, key_mapping, mapping_presets, settings_ui
        from hibiki.app_button_routing import ButtonRoutingMixin

        action = key_mapping.ButtonAction(key_mapping.ActionKind.TEXT_SELECTION_TOGGLE)
        self.assertEqual(key_mapping.ButtonAction.from_dict(action.to_dict()), action)
        display = settings_ui._action_to_display(action)
        self.assertEqual(display, "文字选取模式")
        self.assertEqual(settings_ui._display_to_action(display), action)
        self.assertEqual(
            mapping_presets._validate_action(
                action.to_dict(), "youtube", "single_click", "chromecast-remote"
            ),
            action,
        )

        class _ToastSpy:
            def __init__(self) -> None:
                self.hidden = 0

            def hide(self) -> None:
                self.hidden += 1

        class _DummyTrace:
            def emit(self, *args, **kwargs) -> None:
                pass

            def current_gesture(self, button_id: str) -> str:
                return ""

            def current_context(self) -> dict:
                return {"attempt_id": "", "session_id": "", "gesture_id": ""}

        class _SelHarness(ButtonRoutingMixin):
            def __init__(self) -> None:
                self._diagnostic_trace = _DummyTrace()
                self._bindings = {
                    "bindings": {
                        "youtube": action.to_dict(),
                        "left": {"kind": "arrow_left", "keys": []},
                        "right": {"kind": "arrow_right", "keys": []},
                        "back": {"kind": "delete_backward", "keys": []},
                        "netflix": {"kind": "keyboard_macro", "keys": [], "macro": "m1"},
                    },
                    "secondary_bindings": {},
                }
                self._removed_voice_bindings = set()
                self._button_action_lock = _threading.RLock()
                self._button_tap_hold_actions = {}
                self._button_key_holds = {}
                self._accept_input_events = True
                self._text_selection_active = False
                self._text_selection_active_since = 0.0
                self._logger = _logging.getLogger("test.text_selection")
                self._voice_mode_toast = _ToastSpy()
                self.notices = []
                self.applied = []

            def _release_pending_button_inputs(self) -> bool:
                return True

            def _show_direct_asr_notice(self, message: str, **kwargs) -> None:
                self.notices.append((message, kwargs))

            def _apply_button_action_locked(self, act) -> None:
                self.applied.append(act)

            def _apply_button_action(self, act) -> None:
                self.applied.append(act)

        h = _SelHarness()
        # 1. Toggle ON via YT button -> persistent dark-purple notice
        h._on_button_trigger("youtube", button_gesture.ButtonTrigger.SINGLE_CLICK)
        self.assertTrue(h._text_selection_is_active())
        self.assertTrue(any("選字" in m or "选字" in m for m, _ in h.notices))

        # 2. Holding Left arrow delivers Shift+Left AND stores Shift+Left for repeat!
        owner = object()
        h._begin_button_key_hold(owner, "left")
        self.assertEqual(h.applied[-1].kind, key_mapping.ActionKind.KEY_COMBO)
        self.assertEqual(h.applied[-1].keys, ("shift", "left"))
        self.assertEqual(h._button_tap_hold_actions[owner].keys, ("shift", "left"))
        self.assertTrue(h._text_selection_is_active())

        # 3. Single-click Right arrow delivers Shift+Right and keeps selection active
        h._on_button_trigger("right", button_gesture.ButtonTrigger.SINGLE_CLICK)
        self.assertEqual(h.applied[-1].keys, ("shift", "right"))
        self.assertTrue(h._text_selection_is_active())

        # 4. Pressing Backspace (Del) executes delete AND auto-exits selection mode + hides toast
        h._begin_button_key_hold(object(), "back")
        self.assertEqual(h.applied[-1].kind, key_mapping.ActionKind.DELETE_BACKWARD)
        self.assertFalse(h._text_selection_is_active())
        self.assertEqual(h._voice_mode_toast.hidden, 1)

        # 5. Re-enable and press a Keyboard Macro (e.g. Copy) -> executes macro & auto-exits
        h._on_button_trigger("youtube", button_gesture.ButtonTrigger.SINGLE_CLICK)
        self.assertTrue(h._text_selection_is_active())
        h._on_button_trigger("netflix", button_gesture.ButtonTrigger.SINGLE_CLICK)
        self.assertEqual(h.applied[-1].kind, key_mapping.ActionKind.KEYBOARD_MACRO)
        self.assertFalse(h._text_selection_is_active())

        # 6. Manual toggle off shows exit toast
        h._on_button_trigger("youtube", button_gesture.ButtonTrigger.SINGLE_CLICK)
        h._on_button_trigger("youtube", button_gesture.ButtonTrigger.SINGLE_CLICK)
        self.assertFalse(h._text_selection_is_active())
        self.assertTrue(any("结束" in m or "結束" in m for m, _ in h.notices))


class SettingsBackupTests(unittest.TestCase):
    def test_full_backup_roundtrip_includes_macros_dictionary_bindings_and_api_key(self):
        from hibiki import cloud_asr, config, keyboard_macro, settings_backup, voice_dictionary

        with tempfile.TemporaryDirectory() as tmp:
            src_root = Path(tmp) / "old_app"
            dst_root = Path(tmp) / "new_portable" / "data"
            src_root.mkdir(parents=True)

            # Populate config, bindings, macros, dictionary, ui.ini, and cloud API key
            cfg = config.load_config(config.config_path(src_root))
            cfg["cloud_asr_provider"] = cloud_asr.PROVIDER_GROQ
            cfg["cloud_asr_model"] = "whisper-large-v3-turbo"
            config.save_config(config.config_path(src_root), cfg)

            bindings_file = config.key_bindings_path(src_root)
            bindings_file.write_text(
                json.dumps({"version": 1, "buttons": {"volume_mute": {"single_click": {"kind": "voice_edit_last"}}}}),
                encoding="utf-8",
            )
            keyboard_macro.save_macros(
                src_root,
                [
                    keyboard_macro.KeyboardMacro(
                        id="copy-all",
                        name="全選複製",
                        steps=(
                            keyboard_macro.MacroStep(type="key", hotkey="ctrl+a"),
                            keyboard_macro.MacroStep(type="delay", ms=50),
                            keyboard_macro.MacroStep(type="key", hotkey="ctrl+c"),
                        ),
                    )
                ],
            )
            voice_dictionary.save_entries(
                src_root,
                [voice_dictionary.DictionaryEntry(word="Hibiki-Remote", aliases=("響遠端",))],
            )
            (src_root / "ui.ini").write_text("[appearance]\nthemeMode=2\n", encoding="utf-8")
            cloud_asr.save_api_key(src_root, "test-groq-secret-key-987654")

            # 1. Export WITHOUT API key
            no_key_path = Path(tmp) / "shareable.json"
            s_no_key = settings_backup.export_full_backup(src_root, no_key_path, include_api_key=False)
            self.assertFalse(s_no_key.has_api_key)
            self.assertEqual(s_no_key.macro_count, 1)
            self.assertEqual(s_no_key.dictionary_count, 1)
            raw_no_key = json.loads(no_key_path.read_text(encoding="utf-8"))
            self.assertNotIn("cloud_asr_api_key", raw_no_key)

            # 2. Export WITH API key as drop-in hibiki-backup.json beside new Portable EXE
            exe_dir = Path(tmp) / "new_portable"
            exe_dir.mkdir(parents=True, exist_ok=True)
            backup_path = exe_dir / "hibiki-backup.json"
            s_full = settings_backup.export_full_backup(src_root, backup_path, include_api_key=True)
            self.assertTrue(s_full.has_api_key)
            self.assertTrue(settings_backup.is_full_backup_file(backup_path))

            # 3. Drop-in auto-import into brand-new Portable data/
            imported = settings_backup.auto_import_dropin_backup(
                dst_root, search_dirs=[dst_root, exe_dir]
            )
            self.assertIsNotNone(imported)
            self.assertEqual(imported.macro_count, 1)
            self.assertEqual(imported.dictionary_count, 1)
            self.assertTrue(imported.has_api_key)

            self.assertEqual(cloud_asr.load_api_key(dst_root), "test-groq-secret-key-987654")
            self.assertEqual(len(keyboard_macro.load_macros(dst_root)), 1)
            self.assertEqual(keyboard_macro.load_macros(dst_root)[0].name, "全選複製")
            self.assertEqual(voice_dictionary.load_entries(dst_root)[0].word, "Hibiki-Remote")
            self.assertEqual(
                config.load_config(config.config_path(dst_root))["cloud_asr_provider"],
                cloud_asr.PROVIDER_GROQ,
            )
            self.assertIn("themeMode=2", (dst_root / "ui.ini").read_text(encoding="utf-8"))

            # 4. Subsequent launch does NOT overwrite user's later edits
            cloud_asr.save_api_key(dst_root, "user-updated-key-111111")
            second_run = settings_backup.auto_import_dropin_backup(
                dst_root, search_dirs=[dst_root, exe_dir]
            )
            self.assertIsNone(second_run)
            self.assertEqual(cloud_asr.load_api_key(dst_root), "user-updated-key-111111")


class MultilingualOutputAndUiTests(unittest.TestCase):
    def tearDown(self) -> None:
        i18n.set_locale(i18n.DEFAULT_LOCALE)

    def test_four_language_ui_switching_and_fonts(self) -> None:
        self.assertEqual(
            i18n.SUPPORTED_LOCALES,
            (i18n.LOCALE_ZH_TW, i18n.LOCALE_ZH_CN, i18n.LOCALE_EN, i18n.LOCALE_JA),
        )
        self.assertEqual(i18n.normalize_locale("en-US"), i18n.LOCALE_EN)
        self.assertEqual(i18n.normalize_locale("ja-JP"), i18n.LOCALE_JA)
        self.assertEqual(i18n.locale_index(i18n.LOCALE_EN), 2)
        self.assertEqual(i18n.locale_from_index(3), i18n.LOCALE_JA)

        i18n.set_locale(i18n.LOCALE_EN)
        self.assertEqual(i18n.t("输出语言"), "Output Language")
        self.assertEqual(i18n.t("设备"), "Device")
        self.assertEqual(
            i18n.t("云端语音识别失败（HTTP 429）"),
            "Cloud ASR failed (HTTP 429)",
        )
        self.assertIn("Segoe UI", i18n.cjk_font_fallbacks())

        i18n.set_locale(i18n.LOCALE_JA)
        self.assertEqual(i18n.t("输出语言"), "出力言語")
        self.assertEqual(i18n.t("设备"), "デバイス")
        self.assertEqual(
            i18n.t("云端语音识别失败（HTTP 429）"),
            "クラウド音声認識に失敗しました（HTTP 429）",
        )
        self.assertEqual(i18n.cjk_font_fallbacks()[0], "Yu Gothic UI")

    def test_cross_language_cloud_asr_gemini_and_groq(self) -> None:
        # Gemini: single-call prompt requests Japanese or English output directly
        gemini_payloads = []

        def _fake_gemini(req, _timeout):
            body = json.loads(req.data.decode("utf-8"))
            gemini_payloads.append(body)
            return json.dumps(
                {"candidates": [{"content": {"parts": [{"text": "こんにちは、世界！"}]}}]}
            ).encode("utf-8")

        ja_settings = cloud_asr.CloudAsrSettings(
            provider=cloud_asr.PROVIDER_GEMINI,
            model="gemini-3.5-flash-lite",
            api_key="test-key",
            output_script=cloud_asr.OUTPUT_SCRIPT_JA,
        )
        ja_out = cloud_asr.transcribe_pcm(
            b"\x01\x00" * 80, ja_settings, _opener=_fake_gemini
        )
        self.assertEqual(ja_out, "こんにちは、世界！")
        prompt_text = gemini_payloads[0]["contents"][0]["parts"][0]["text"]
        self.assertIn("日本語", prompt_text)

        # Groq: Japanese speech -> zh-TW triggers Whisper + Chat translation + TW conversion
        groq_urls = []

        def _fake_groq(req, _timeout):
            groq_urls.append(req.full_url)
            if "/audio/transcriptions" in req.full_url:
                return json.dumps({"text": "今日はいい天気ですね"}).encode("utf-8")
            return json.dumps(
                {"choices": [{"message": {"content": "今天天气真好，用鼠标点击屏幕"}}]}
            ).encode("utf-8")

        tw_from_ja = cloud_asr.CloudAsrSettings(
            provider=cloud_asr.PROVIDER_GROQ,
            api_key="gsk_test",
            output_script=cloud_asr.OUTPUT_SCRIPT_ZH_TW,
        )
        tw_out = cloud_asr.transcribe_pcm(
            b"\x01\x00" * 80, tw_from_ja, _opener=_fake_groq
        )
        self.assertEqual(len(groq_urls), 2)
        self.assertIn("/chat/completions", groq_urls[1])
        self.assertIn("滑鼠", tw_out)
        self.assertIn("螢幕", tw_out)

        # Groq: Chinese speech -> English triggers translation
        groq_en_urls = []

        def _fake_groq_en(req, _timeout):
            groq_en_urls.append(req.full_url)
            if "/audio/transcriptions" in req.full_url:
                return json.dumps({"text": "明天早上九點開會"}).encode("utf-8")
            return json.dumps(
                {"choices": [{"message": {"content": "Meeting at 9 AM tomorrow."}}]}
            ).encode("utf-8")

        en_from_zh = cloud_asr.CloudAsrSettings(
            provider=cloud_asr.PROVIDER_GROQ,
            api_key="gsk_test",
            output_script=cloud_asr.OUTPUT_SCRIPT_EN,
        )
        en_out = cloud_asr.transcribe_pcm(
            b"\x01\x00" * 80, en_from_zh, _opener=_fake_groq_en
        )
        self.assertEqual(len(groq_en_urls), 2)
        self.assertEqual(en_out, "Meeting at 9 AM tomorrow.")

    def test_local_asr_output_language_kwargs(self) -> None:
        class _Seg:
            def __init__(self, text: str) -> None:
                self.text = text

        class _FakeModel:
            def __init__(self) -> None:
                self.calls = []

            def transcribe(self, audio, **kwargs):
                self.calls.append(kwargs)
                return ([_Seg("Hello world")], None)

        client = local_asr.LocalSpeechClient(Path(tempfile.gettempdir()))
        fake = _FakeModel()
        client._model = fake
        pcm = b"\x00\x01" * 160

        client.transcribe(pcm, output_script="en")
        self.assertEqual(fake.calls[-1]["task"], "translate")
        self.assertNotIn("language", fake.calls[-1])

        client.transcribe(pcm, output_script="ja")
        self.assertEqual(fake.calls[-1]["task"], "transcribe")
        self.assertEqual(fake.calls[-1]["language"], "ja")

    def test_voice_level_capsule_badge_and_mask_composition(self) -> None:
        from hibiki import voice_mode_toast_windows

        self.assertEqual(cloud_asr.output_script_badge("zh-TW"), "繁中")
        self.assertEqual(cloud_asr.output_script_badge("zh-CN"), "簡中")
        i18n.set_locale(i18n.LOCALE_ZH_CN)
        self.assertEqual(cloud_asr.output_script_badge("zh-CN"), "简中")
        i18n.set_locale(i18n.LOCALE_ZH_TW)
        self.assertEqual(cloud_asr.output_script_badge("en"), "EN")
        self.assertEqual(cloud_asr.output_script_badge("ja"), "日本語")
        self.assertEqual(cloud_asr.output_script_badge("raw"), "原文")

        # _compose_level_pixels should composite non-empty text mask pixels onto capsule
        width, height = 140, 32
        palette = voice_mode_toast_windows._TOAST_THEMES["dark"]
        mask = bytearray(width * height * 4)
        # Paint a bright 6x6 block near left side (visual row 13..18, col 16..21)
        for row in range(13, 19):
            base = (height - 1 - row) * width * 4
            for col in range(16, 22):
                mask[base + col * 4] = 255
        bars = [(30.0, 1.5, 6.0, 1.5)]
        pixels_no_mask = voice_mode_toast_windows.VoiceModeToast._compose_level_pixels(
            width, height, palette, 1, bars
        )
        pixels_with_mask = voice_mode_toast_windows.VoiceModeToast._compose_level_pixels(
            width, height, palette, 1, bars, mask_bytes=bytes(mask), mask_offset=0
        )
        self.assertNotEqual(pixels_no_mask, pixels_with_mask)
        # Pixel at (row=15, col=18) should match text color (248, 244, 255) in BGRA
        idx = ((height - 1 - 15) * width + 18) * 4
        self.assertEqual(pixels_with_mask[idx + 2], palette["text"][0])
        self.assertEqual(pixels_with_mask[idx + 1], palette["text"][1])
        self.assertEqual(pixels_with_mask[idx], palette["text"][2])

    def test_output_language_cycle_order_and_customization(self) -> None:
        # Default order is strictly: zh-TW -> zh-CN -> en -> ja -> zh-TW
        default_cycle = cloud_asr.default_output_cycle()
        self.assertEqual(
            cloud_asr.enabled_output_cycle_scripts(default_cycle),
            ["zh-TW", "zh-CN", "en", "ja"],
        )
        cur = "zh-TW"
        visited = []
        for _ in range(4):
            cur = cloud_asr.next_output_script(cur, default_cycle)
            visited.append(cur)
        self.assertEqual(visited, ["zh-CN", "en", "ja", "zh-TW"])

        # Custom subset and custom order (e.g. ja -> en -> raw)
        custom_cycle = [
            {"code": "ja", "enabled": True},
            {"code": "en", "enabled": True},
            {"code": "raw", "enabled": True},
            {"code": "zh-TW", "enabled": False},
            {"code": "zh-CN", "enabled": False},
        ]
        self.assertEqual(
            cloud_asr.enabled_output_cycle_scripts(custom_cycle),
            ["ja", "en", "raw"],
        )
        # Current script not in enabled subset jumps to first enabled item ("ja")
        self.assertEqual(cloud_asr.next_output_script("zh-TW", custom_cycle), "ja")
        self.assertEqual(cloud_asr.next_output_script("ja", custom_cycle), "en")
        self.assertEqual(cloud_asr.next_output_script("en", custom_cycle), "raw")
        self.assertEqual(cloud_asr.next_output_script("raw", custom_cycle), "ja")

        # Disabling everything falls back to keeping first item enabled
        all_off = [{"code": "en", "enabled": False}, {"code": "ja", "enabled": False}]
        normalized = cloud_asr.normalize_output_cycle(all_off)
        self.assertTrue(any(item["enabled"] for item in normalized))
        self.assertEqual(cloud_asr.enabled_output_cycle_scripts(all_off), ["en"])

    def test_output_language_cycle_button_action_and_runtime_handler(self) -> None:
        import threading
        from hibiki import app_button_routing, app_voice_config, button_gesture, key_mapping, settings_ui

        # 1. Action label, group, display helper, and injection backend validation
        self.assertEqual(
            settings_ui.ACTION_OPTION_GROUP_BY_LABEL["语种输出切换"], "语音"
        )
        self.assertTrue(settings_ui.is_voice_output_language_cycle_display("语种输出切换"))
        action = key_mapping.ButtonAction(
            kind=key_mapping.ActionKind.VOICE_OUTPUT_LANGUAGE_CYCLE
        )
        # Must not raise for WinUHid or Interception
        settings_ui._ensure_winuhid_supports("volume_mute", "单击", action, key_mapping.INJECT_MODE_WINUHID)
        settings_ui._ensure_interception_supports("volume_mute", "单击", action, key_mapping.INJECT_MODE_INTERCEPTION)

        # 2. Runtime button trigger cycles through zh-TW -> zh-CN -> en -> ja,
        # persists to config.json, and emits toast feedback
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            initial_cfg = config.default_config()
            config.save_config(cfg_path, initial_cfg)

            class _DummyShortcut:
                def __init__(self) -> None:
                    self.lock = threading.RLock()

            class _CycleHarness(
                app_button_routing.ButtonRoutingMixin,
                app_voice_config.VoiceConfigMixin,
            ):
                def __init__(self) -> None:
                    self._diagnostic_trace = _DummyTrace()
                    self._config = config.load_config(cfg_path)
                    self._config_path = cfg_path
                    self._config_mtime_ns = 0
                    self._voice_shortcut = _DummyShortcut()
                    self._logger = logging.getLogger("test.cycle")
                    self._removed_voice_bindings = set()
                    self._bindings = {
                        "bindings": {
                            "volume_mute": action.to_dict(),
                        },
                        "secondary_bindings": {},
                    }
                    self.notices = []

                def _release_pending_button_inputs(self) -> bool:
                    return True

                def _resolve_active_bindings(self):
                    return self._bindings

                def _show_direct_asr_notice(self, message, **_kwargs):
                    self.notices.append(message)

                def _settings_file_mtime_ns(self, path):
                    return path.stat().st_mtime_ns

            h = _CycleHarness()
            # Trigger 4 times: zh-CN -> en -> ja -> zh-TW
            seq = []
            for _ in range(4):
                h._on_button_trigger("volume_mute", button_gesture.ButtonTrigger.SINGLE_CLICK)
                seq.append(h._config["asr_output_script"])
            self.assertEqual(seq, ["zh-CN", "en", "ja", "zh-TW"])
            self.assertEqual(len(h.notices), 4)
            self.assertIn("简体中文", h.notices[0])
            self.assertIn("English", h.notices[1])
            self.assertIn("日本語", h.notices[2])
            self.assertIn("繁體中文", h.notices[3])
            # Persisted to disk
            self.assertEqual(config.load_config(cfg_path)["asr_output_script"], "zh-TW")

            # Now customize cycle to [ja, en] only and verify
            h._config["asr_output_cycle"] = [
                {"code": "ja", "enabled": True},
                {"code": "en", "enabled": True},
                {"code": "zh-TW", "enabled": False},
                {"code": "zh-CN", "enabled": False},
                {"code": "raw", "enabled": False},
            ]
            h._on_button_trigger("volume_mute", button_gesture.ButtonTrigger.SINGLE_CLICK)
            self.assertEqual(h._config["asr_output_script"], "ja")
            h._on_button_trigger("volume_mute", button_gesture.ButtonTrigger.SINGLE_CLICK)
            self.assertEqual(h._config["asr_output_script"], "en")
            self.assertEqual(config.load_config(cfg_path)["asr_output_script"], "en")

    def test_github_latest_release_dual_portable_and_offline_asr_addon(self) -> None:
        import hashlib
        import zipfile
        from hibiki import application_update, offline_asr_addon

        self.assertEqual(
            application_update.LATEST_RELEASE_PAGE_URL,
            "https://github.com/rayriderdev/hibiki-remote/releases/latest",
        )

        # Build a valid synthetic add-on ZIP in memory
        addon_buf = io.BytesIO()
        with zipfile.ZipFile(addon_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("faster_whisper/__init__.py", "MARKER = 'addon_fw'\n")
            zf.writestr("ctranslate2/__init__.py", "MARKER = 'addon_ct2'\n")
        addon_bytes = addon_buf.getvalue()
        addon_sha = hashlib.sha256(addon_bytes).hexdigest()

        lite_bytes = b"lite-portable-zip"
        full_bytes = b"full-portable-zip"
        lite_name = "Hibiki-Remote-0.1.3-TW-Lite-Portable.zip"
        full_name = "Hibiki-Remote-0.1.3-TW-Full-Portable.zip"
        addon_name = "Hibiki-Offline-ASR-Addon-0.1.3-win64.zip"
        manifest_bytes = (
            f"{hashlib.sha256(lite_bytes).hexdigest()}  {lite_name}\n"
            f"{hashlib.sha256(full_bytes).hexdigest()}  {full_name}\n"
            f"{addon_sha}  {addon_name}\n"
        ).encode("utf-8")

        def _mk_asset(name: str, data: bytes) -> dict:
            return {
                "name": name,
                "size": len(data),
                "state": "uploaded",
                "browser_download_url": (
                    f"https://github.com/{application_update.REPOSITORY_SLUG}/"
                    f"releases/download/v0.1.3/{name}"
                ),
                "digest": f"sha256:{hashlib.sha256(data).hexdigest()}",
            }

        release_obj = {
            "id": 9001,
            "tag_name": "v0.1.3",
            "draft": False,
            "prerelease": False,
            "html_url": f"https://github.com/{application_update.REPOSITORY_SLUG}/releases/tag/v0.1.3",
            "body": "v0.1.3 release notes",
            "assets": [
                _mk_asset(lite_name, lite_bytes),
                _mk_asset(full_name, full_bytes),
                _mk_asset(addon_name, addon_bytes),
                _mk_asset("SHA256SUMS.txt", manifest_bytes),
            ],
        }

        class _FakeResp:
            def __init__(self, data: bytes, url: str) -> None:
                self._bio = io.BytesIO(data)
                self._url = url
                self.status = 200
                self.headers = {"Content-Length": str(len(data))}

            def read(self, n: int = -1) -> bytes:
                return self._bio.read(n)

            def geturl(self) -> str:
                return self._url

            def close(self) -> None:
                pass

        responses = {
            application_update.RELEASES_API_URL: json.dumps([release_obj]).encode("utf-8"),
            application_update.LATEST_RELEASE_API_URL: json.dumps(release_obj).encode("utf-8"),
            release_obj["assets"][2]["browser_download_url"]: addon_bytes,
            release_obj["assets"][3]["browser_download_url"]: manifest_bytes,
        }

        def _fake_opener(req, *, timeout):
            url = req.full_url
            return _FakeResp(responses[url], url)

        # 1. check_for_update must accept dual Lite+Full + Add-on release & verify SHA256SUMS.txt
        check = application_update.check_for_update("0.1.2", opener=_fake_opener)
        self.assertEqual(check.outcome, application_update.UpdateCheckOutcome.UPDATE_AVAILABLE)
        self.assertEqual(check.release.version.text, "0.1.3")
        self.assertEqual(check.release.portable.name, lite_name)
        parsed_manifest = application_update._parse_manifest(manifest_bytes, check.release)
        self.assertIn(lite_name, parsed_manifest)
        self.assertIn(addon_name, parsed_manifest)

        # 2. install_addon_from_github downloads, verifies SHA-256, extracts, activates & uninstalls cleanly
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertFalse(offline_asr_addon.is_addon_installed(root))
            manifest = offline_asr_addon.install_addon_from_github(
                root, opener=_fake_opener
            )
            self.assertEqual(manifest["version"], "0.1.3")
            self.assertEqual(manifest["sha256"], addon_sha)
            self.assertTrue(offline_asr_addon.is_addon_installed(root))
            self.assertTrue(
                str(offline_asr_addon.addon_dir(root).resolve()) in __import__("sys").path
            )
            # Zip-slip protection check
            bad_zip = root / "evil.zip"
            with zipfile.ZipFile(bad_zip, "w") as zf:
                zf.writestr("../escape.txt", "boom")
            with self.assertRaises(offline_asr_addon.OfflineAsrAddonError):
                offline_asr_addon._safe_extract_zip(bad_zip, root / "extract_test")

            self.assertTrue(offline_asr_addon.uninstall_addon(root))
            self.assertFalse(offline_asr_addon.is_addon_installed(root))

    def test_en_and_ja_complete_action_catalogs(self) -> None:
        from hibiki import settings_ui

        for label in settings_ui._PRESET_KEY_COMBOS:
            en = i18n.t(label, locale=i18n.LOCALE_EN)
            self.assertFalse(
                any("\u4e00" <= ch <= "\u9fff" for ch in en),
                f"EN translation still contains CJK for {label!r}: {en!r}",
            )
        for group in set(settings_ui.ACTION_OPTION_GROUP_BY_LABEL.values()):
            en_g = i18n.t(group, locale=i18n.LOCALE_EN)
            self.assertFalse(
                any("\u4e00" <= ch <= "\u9fff" for ch in en_g),
                f"EN group still contains CJK for {group!r}: {en_g!r}",
            )
        self.assertEqual(i18n.t("SendInput（默认）", locale=i18n.LOCALE_EN), "SendInput (Default)")
        self.assertEqual(i18n.t("SendInput（默认）", locale=i18n.LOCALE_JA), "SendInput（既定）")
        self.assertEqual(i18n.t("26-1012 自动保存", locale=i18n.LOCALE_EN), "26-1012 Auto-Save")
        self.assertEqual(i18n.t("26-1012 自动保存", locale=i18n.LOCALE_JA), "26-1012 自動保存")

    def test_tv_subtitle_compositor_and_no_cursor_routing(self) -> None:
        import threading
        from unittest import mock
        from hibiki import (
            app_button_routing,
            app_voice_capture,
            app_voice_config,
            button_gesture,
            key_mapping,
            subtitle_overlay_windows,
            text_injector_windows,
        )

        # 1. Compositor renders box + shadow + purple outline + yellow text
        width, height = 80, 48
        mask = bytearray(width * height * 4)
        # Paint a 6x6 text glyph in center (visual rows 21..26, cols 37..42)
        for row in range(21, 27):
            base = (height - 1 - row) * width * 4
            for col in range(37, 43):
                mask[base + col * 4] = 255
        style = subtitle_overlay_windows.SubtitleStyle(
            enabled=True,
            text_color="#FDE047",
            box_enabled=True,
            box_color="#000000",
            box_opacity=70,
            shadow_enabled=True,
            outline_enabled=True,
            outline_color="#581C87",
            outline_width=3,
        )
        pixels = subtitle_overlay_windows.compose_subtitle_pixels(
            width, height, bytes(mask), style, scale=1.0
        )
        self.assertEqual(len(pixels), width * height * 4)
        # Center text pixel (row=23, col=39) should be yellow (#FDE047 -> R=253, G=224, B=71)
        idx_text = ((height - 1 - 23) * width + 39) * 4
        self.assertEqual(pixels[idx_text + 2], 0xFD)
        self.assertEqual(pixels[idx_text + 1], 0xE0)
        self.assertEqual(pixels[idx_text], 0x47)
        # Outline pixel 2px left of glyph (row=23, col=35) should be purple (#581C87)
        idx_out = ((height - 1 - 23) * width + 35) * 4
        self.assertEqual(pixels[idx_out + 2], 0x58)
        self.assertEqual(pixels[idx_out + 1], 0x1C)
        self.assertEqual(pixels[idx_out], 0x87)
        # Corner box pixel (row=10, col=10) should be translucent black (~70% alpha)
        idx_box = ((height - 1 - 10) * width + 10) * 4
        self.assertGreater(pixels[idx_box + 3], 150)

        # 2. No-cursor routing shows TV subtitle without injecting keystrokes,
        # and remote button toggle flips subtitle mode cleanly.
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            cfg = config.default_config()
            config.save_config(cfg_path, cfg)

            class _DummyShortcut:
                def __init__(self) -> None:
                    self.lock = threading.RLock()

            class _OverlaySpy:
                def __init__(self) -> None:
                    self.shown = []
                    self.hidden = 0

                def show(self, text, style_cfg, *, original_text="") -> None:
                    self.shown.append((text, dict(style_cfg), original_text))

                def hide(self) -> None:
                    self.hidden += 1

            class _SubHarness(
                app_button_routing.ButtonRoutingMixin,
                app_voice_config.VoiceConfigMixin,
                app_voice_capture.VoiceCaptureMixin,
            ):
                def __init__(self) -> None:
                    self._diagnostic_trace = _DummyTrace()
                    self._config = config.load_config(cfg_path)
                    self._config_path = cfg_path
                    self._config_mtime_ns = 0
                    self._voice_shortcut = _DummyShortcut()
                    self._logger = logging.getLogger("test.subtitle")
                    self._removed_voice_bindings = set()
                    self._subtitle_overlay = _OverlaySpy()
                    self._bindings = {
                        "bindings": {
                            "volume_mute": key_mapping.ButtonAction(
                                kind=key_mapping.ActionKind.VOICE_SUBTITLE_TOGGLE
                            ).to_dict(),
                        },
                        "secondary_bindings": {},
                    }
                    self.notices = []

                def _release_pending_button_inputs(self) -> bool:
                    return True

                def _show_direct_asr_notice(self, message: str, **_kwargs) -> None:
                    self.notices.append(message)

                def _settings_file_mtime_ns(self, path):
                    return path.stat().st_mtime_ns

            h = _SubHarness()
            # Toggle subtitle ON via remote button
            h._on_button_trigger("volume_mute", button_gesture.ButtonTrigger.SINGLE_CLICK)
            self.assertTrue(config.subtitle_settings(h._config)["enabled"])
            self.assertIn("已開啟字幕", h.notices[-1])

            injected = []
            with mock.patch.object(
                subtitle_overlay_windows, "has_active_text_cursor", return_value=False
            ), mock.patch.object(
                text_injector_windows, "inject_text", side_effect=lambda t, **kw: (injected.append(t), True)[1]
            ):
                h._on_direct_asr_result(
                    "今日はいい天気ですね",
                    None,
                    slot=1,
                    original_text="今天天氣真好",
                )
            self.assertEqual(injected, [])
            self.assertEqual(len(h._subtitle_overlay.shown), 1)
            self.assertEqual(h._subtitle_overlay.shown[0][0], "今日はいい天気ですね")
            self.assertEqual(h._subtitle_overlay.shown[0][2], "今天天氣真好")

            # Toggle OFF hides active subtitle
            h._on_button_trigger("volume_mute", button_gesture.ButtonTrigger.SINGLE_CLICK)
            self.assertFalse(config.subtitle_settings(h._config)["enabled"])
            self.assertEqual(h._subtitle_overlay.hidden, 1)

            # 2b. Verify 144px font size, 0..100% height ratio (5% step), and comparison history
            norm = subtitle_overlay_windows.normalize_subtitle_settings(
                {"font_size": 144, "height_percent": 33, "show_comparison": True}
            )
            self.assertEqual(norm["font_size"], 144)
            self.assertEqual(norm["height_percent"], 35)
            self.assertTrue(norm["show_comparison"])
            clamped = subtitle_overlay_windows.normalize_subtitle_settings(
                {"font_size": 220, "height_percent": 108}
            )
            self.assertEqual(clamped["font_size"], 144)
            self.assertEqual(clamped["height_percent"], 100)

            y_bot = subtitle_overlay_windows.compute_subtitle_y(0, 1080, 120, 0)
            y_mid = subtitle_overlay_windows.compute_subtitle_y(0, 1080, 120, 50)
            y_top = subtitle_overlay_windows.compute_subtitle_y(0, 1080, 120, 100)
            self.assertGreater(y_bot, y_mid)
            self.assertGreater(y_mid, y_top)
            self.assertEqual(y_top, 16)
            self.assertEqual(y_bot, 1080 - 120 - 16)

            hist_path = Path(tmp) / "subtitle_history.json"
            subtitle_overlay_windows.record_subtitle_comparison(
                "Good morning!", "早安！", language="EN", path=hist_path
            )
            rows = subtitle_overlay_windows.load_subtitle_comparison_history(path=hist_path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["original"], "早安！")
            self.assertEqual(rows[0]["output"], "Good morning!")
            self.assertEqual(rows[0]["language"], "EN")
            subtitle_overlay_windows.clear_subtitle_comparison_history(path=hist_path)
            self.assertEqual(
                subtitle_overlay_windows.load_subtitle_comparison_history(path=hist_path), []
            )

            # 2c. Gemini bilingual JSON detailed transcription returns original + output
            pcm_sample = b"\x00\x01" * 1600
            gemini_cfg = cloud_asr.CloudAsrSettings(
                provider=cloud_asr.PROVIDER_GEMINI,
                model="gemini-3.5-flash-lite",
                output_script=cloud_asr.OUTPUT_SCRIPT_JA,
                api_key="test-key",
            )
            captured_bodies = []

            def _fake_gemini_bilingual(req, _timeout):
                captured_bodies.append(json.loads(req.data.decode("utf-8")))
                return json.dumps(
                    {
                        "candidates": [
                            {
                                "content": {
                                    "parts": [
                                        {
                                            "text": json.dumps(
                                                {
                                                    "original": "今天天氣真好",
                                                    "output": "今日はいい天気ですね",
                                                },
                                                ensure_ascii=False,
                                            )
                                        }
                                    ]
                                }
                            }
                        ]
                    }
                ).encode("utf-8")

            detailed = cloud_asr.transcribe_pcm_detailed(
                pcm_sample,
                gemini_cfg,
                include_original=True,
                _opener=_fake_gemini_bilingual,
            )
            self.assertEqual(detailed.original_text, "今天天氣真好")
            self.assertEqual(detailed.text, "今日はいい天気ですね")
            self.assertEqual(
                captured_bodies[0]["generationConfig"].get("responseMimeType"),
                "application/json",
            )

        # 3. Live Win32 SubtitleOverlay startup + bilingual 144px draw regression
        import sys
        import time

        if sys.platform == "win32":
            overlay = subtitle_overlay_windows.SubtitleOverlay()
            try:
                t0 = time.monotonic()
                posted = overlay.show(
                    "今日はいい天気ですね",
                    {
                        **subtitle_overlay_windows.default_subtitle_settings(),
                        "enabled": True,
                        "font_size": 144,
                        "height_percent": 20,
                        "show_comparison": True,
                        "box_enabled": True,
                        "outline_enabled": True,
                        "shadow_enabled": True,
                        "duration_ms": 0,
                    },
                    original_text="今天天氣真好",
                )
                elapsed = time.monotonic() - t0
                self.assertTrue(posted)
                self.assertLess(elapsed, 1.5)
                deadline = time.monotonic() + 1.5
                while not overlay._last_draw_ok and time.monotonic() < deadline:
                    time.sleep(0.02)
                self.assertTrue(overlay._last_draw_ok)
                self.assertIsNotNone(overlay._thread)
                self.assertTrue(overlay._thread.is_alive())
                overlay.hide()
            finally:
                overlay.close()


if __name__ == "__main__":
    unittest.main()
