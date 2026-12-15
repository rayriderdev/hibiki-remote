"""Tests for G9N9N (VID 0x18D1, PID 0x9450, REV 0x0110 / FW 26.5) protocol support:
- 1B, 2B, 3B, and 8B BLE HID (0x1812) key reports
- Google ATVV compact start signals (04 03 / 04 03 02 / 04 03 02 00) & 0x08->MIC_OPEN fallback
- FW 26.5 ~15s hardware-initiated AUDIO_STOP (00 02) & ineffective MIC_EXTEND (0x0E) failsafe
"""

from __future__ import annotations

import logging
import threading
import unittest
from types import SimpleNamespace

from hibiki.chromecast_buttons import HidButtonReceiver, decode_key_report
from hibiki.chromecast_voice import (
    EXTEND_SECONDS,
    SEARCH_OPEN_DELAY,
    Recording,
    is_voice_press_control,
    parse_audio_start,
)
from hibiki.chromecast_voice_host import VoiceHost, VoiceHostServices


class G9N9NHidReportTests(unittest.TestCase):
    def test_1byte_press_and_release(self):
        rx = HidButtonReceiver("e" * 64, "g" * 64)
        rx.confirm_source()
        edges = rx.feed(b"\x07", 1.0)
        self.assertEqual([(e.button, e.action) for e in edges], [("ok", "down")])
        edges = rx.feed(b"\x00", 1.1)
        self.assertEqual([(e.button, e.action) for e in edges], [("ok", "up")])
        self.assertFalse(rx.stopped)

    def test_3byte_keycode_padded_and_release(self):
        rx = HidButtonReceiver("e" * 64, "g" * 64)
        rx.confirm_source()
        edges = rx.feed(b"\x03\x00\x00", 1.0)
        self.assertEqual([(e.button, e.action) for e in edges], [("up", "down")])
        edges = rx.feed(b"\x00\x00\x00", 1.1)
        self.assertEqual([(e.button, e.action) for e in edges], [("up", "up")])
        self.assertFalse(rx.stopped)

    def test_3byte_consumer_usage_with_report_id_and_release(self):
        rx = HidButtonReceiver("e" * 64, "g" * 64)
        rx.confirm_source()
        # Report ID 0x02 + Consumer Usage 0x0041 (OK) LE -> 0x02 0x41 0x00
        edges = rx.feed(b"\x02\x41\x00", 1.0)
        self.assertEqual([(e.button, e.action) for e in edges], [("ok", "down")])
        # Report ID 0x02 + release 0x0000 -> 0x02 0x00 0x00
        edges = rx.feed(b"\x02\x00\x00", 1.1)
        self.assertEqual([(e.button, e.action) for e in edges], [("ok", "up")])
        self.assertFalse(rx.stopped)

    def test_3byte_consumer_usage_zero_padded(self):
        # Consumer Usage 0x0042 (Up) LE + 0x00 pad -> 0x42 0x00 0x00
        self.assertEqual(decode_key_report(b"\x42\x00\x00"), 0x03)

    def test_2byte_and_8byte_reports_remain_compatible(self):
        self.assertEqual(decode_key_report(b"\x42\x00"), 0x03)
        self.assertEqual(decode_key_report(b"\x00\x00"), 0)
        self.assertEqual(decode_key_report(b"\x0b" + b"\x00" * 7), 0x0B)
        self.assertEqual(decode_key_report(b"\x00" * 8), 0)
        self.assertIsNone(decode_key_report(b"\xff"))
        self.assertIsNone(decode_key_report(b"\x01\x02\x03\x04"))


class G9N9NAtvvFailsafeTests(unittest.TestCase):
    def test_compact_audio_start_formats_accepted(self):
        self.assertEqual(parse_audio_start(b"\x04\x03"), (0, 3))
        self.assertEqual(parse_audio_start(b"\x04\x03\x02"), (0, 3))
        self.assertEqual(parse_audio_start(b"\x04\x03\x02\x00"), (0, 3))
        self.assertEqual(parse_audio_start(b"\x04\x03\x02\x05"), (5, 3))
        self.assertEqual(parse_audio_start(b"\x04\x01\x02\x01"), (1, 1))
        self.assertIsNone(parse_audio_start(b"\x04\x03\x01\x01"))  # unsupported 8kHz codec
        self.assertTrue(is_voice_press_control(b"\x04\x03"))
        self.assertTrue(is_voice_press_control(b"\x08"))

    def test_fw265_15s_proactive_audio_stop_and_failed_mic_extend_finishes_cleanly(self):
        rec = Recording(mode="hold")
        # 1. Start via compact 04 03
        effects = rec.control(b"\x04\x03", 10.0)
        self.assertEqual(rec.state, "starting")
        self.assertIn("host_start", [e.kind for e in effects])

        # 2. Host ready -> recording
        effects = rec.host_result(1, True, 10.1)
        self.assertEqual(rec.state, "recording")

        # 3. Audio flows up to extend window; MIC_EXTEND (0x0E) fires and fails (FW 26.5)
        rec.audio(b"\x11" * 20, 10.0 + EXTEND_SECONDS - 0.2)
        ext_effects = rec.tick(10.0 + EXTEND_SECONDS + 0.1)
        self.assertEqual(len(ext_effects), 1)
        self.assertEqual(ext_effects[0].kind, "device")
        self.assertEqual(ext_effects[0].value[0], 0x0E)
        self.assertTrue(rec.command_submitted(ext_effects[0]))
        # FW 26.5 rejects / ignores MIC_EXTEND: must NOT abort recording
        self.assertEqual(rec.command_result(ext_effects[0], False, 10.0 + EXTEND_SECONDS + 0.2), [])
        self.assertEqual(rec.state, "recording")

        # 4. At ~15s, FW 26.5 proactively sends AUDIO_STOP (00 02) while button is still held
        stop_effects = rec.control(b"\x00\x02", 25.1)
        self.assertEqual(rec.state, "stopping")
        self.assertEqual(rec.reason, "device_ended")
        host_stops = [e for e in stop_effects if e.kind == "host_stop"]
        self.assertEqual(len(host_stops), 1)
        self.assertEqual(host_stops[0].value, "device_ended")

        # 5. Host confirms ASR stopped & quiet window passes -> cleanly returns to idle
        rec.host_stopped(1, True, 25.2)
        idle_effects = rec.tick(25.6)
        self.assertEqual(rec.state, "idle")
        self.assertIn("idle", [e.value for e in idle_effects if e.kind == "state"])

        # 6. Late physical release 00 02 after returning to idle is harmlessly ignored
        self.assertEqual(rec.control(b"\x00\x02", 26.5), [])
        self.assertEqual(rec.state, "idle")

    def test_mic_search_without_auto_start_falls_back_to_mic_open(self):
        rec = Recording(mode="hold")
        self.assertEqual(rec.control(b"\x08", 1.0), [])
        self.assertEqual(rec.state, "idle")
        effects = rec.tick(1.0 + SEARCH_OPEN_DELAY + 0.01)
        self.assertEqual(rec.state, "starting")
        self.assertIn("host_start", [e.kind for e in effects])
        ready_effects = rec.host_result(1, True, 1.3)
        device_cmds = [e.value for e in ready_effects if e.kind == "device"]
        self.assertEqual(device_cmds, [b"\x0c\x00"])

    def test_voice_host_flushes_asr_on_hardware_device_ended_without_short_tap(self):
        asr_started = []
        asr_pcm = []
        asr_ended = []
        short_taps = []
        client = SimpleNamespace(calls=[], cancel=threading.Event())
        client.voice_host = lambda attempt, result: client.calls.append((attempt, result))
        shortcut = SimpleNamespace(
            lock=threading.Lock(),
            controller=SimpleNamespace(
                active=False,
                reset=lambda: None,
                cancel_pending=lambda: None,
            ),
            recorded_tokens=lambda: None,
            pending_tokens=None,
            release_pending=lambda: True,
        )
        audio = SimpleNamespace(
            writer=None,
            sink=None,
            stats=SimpleNamespace(frames=0, reset=lambda: None),
            flush=lambda reason: SimpleNamespace(error=None, completed=True),
            stop_writer=lambda: True,
            close_sink=lambda: None,
        )
        host = VoiceHost(
            VoiceHostServices(
                audio=audio,
                shortcut=shortcut,
                settings=lambda: {"gain_db": 10.0},
                logger=logging.getLogger("test"),
                reload_settings=lambda: None,
                apply_pending_settings=lambda: None,
                begin_diagnostic=lambda **kwargs: None,
                finish_diagnostic=lambda *args, **kwargs: None,
                set_active=lambda state: None,
                set_result=lambda result: None,
                disable_forwarding=lambda: None,
                on_short_tap=lambda: short_taps.append(True),
                begin_asr_capture=lambda: (asr_started.append(True) or True),
                forward_asr_pcm=lambda samples: asr_pcm.extend(samples),
                end_asr_capture=lambda: (asr_ended.append(True) or True),
                needs_shortcut=lambda: False,
                mic_passthrough=lambda: False,
            )
        )
        host.client = client

        host._handle({"event": "host_start", "attempt": 1, "data": None})
        host._handle({"event": "control", "attempt": 1, "data": "0403"})
        host._handle({"event": "audio", "attempt": 1, "data": ("12" * 120)})
        # Hardware FW 26.5 proactively stops stream with 00 02 -> device_ended
        host._handle({"event": "control", "attempt": 1, "data": "0002"})
        host._handle({"event": "host_stop", "attempt": 1, "data": "device_ended"})

        self.assertEqual(len(asr_started), 1)
        self.assertGreater(len(asr_pcm), 0)
        self.assertEqual(len(asr_ended), 1)
        self.assertEqual(short_taps, [])
        self.assertIn((1, "released"), client.calls)
        self.assertTrue(host.closed)

    def test_audio_after_mic_open_without_audio_start_header_auto_activates(self):
        rec = Recording(mode="hold")
        rec.control(b"\x08", 1.0)
        rec.tick(1.0 + SEARCH_OPEN_DELAY + 0.01)
        ready_effects = rec.host_result(1, True, 1.3)
        cmd = [e for e in ready_effects if e.kind == "device"][0]
        self.assertTrue(rec.command_submitted(cmd))
        # Remote begins streaming ADPCM directly without sending 0x04 first
        audio_effects = rec.audio(b"\x34" * 20, 1.4)
        self.assertEqual(rec.state, "recording")
        self.assertEqual(rec.stream, (0, 0))
        self.assertEqual([e.kind for e in audio_effects], ["control", "state", "audio"])

    def test_direct_voice_receiver_falls_back_on_caps_timeout_and_accepts_voice(self):
        import time
        from unittest import mock
        from hibiki import chromecast_observation, chromecast_voice_receiver
        from hibiki.chromecast_voice import GET_CAPABILITIES, GET_CAPABILITIES_ALT

        def _drive(coro):
            try:
                while True:
                    coro.send(None)
            except StopIteration as stop:
                return stop.value

        class _NoCapsDevice:
            def __init__(self):
                self.voice_attributes = {93: "audio", 96: "control"}
                self.voice_evidence = {"step": "ready", "status": 0}
                self.written = []
                self.close_calls = 0

            async def open_voice(self, *, direct=False):
                assert direct is True

            async def write_voice(self, command):
                self.written.append(command)

            async def close_voice(self):
                self.close_calls += 1

        async def _timeout_wait_for(awaitable, timeout):
            awaitable.close()
            raise TimeoutError("caps timeout")

        emitted = []
        device = _NoCapsDevice()
        receiver = chromecast_voice_receiver.VoiceReceiver(
            device,
            lambda kind, attempt, data, stamp: emitted.append((kind, attempt, data)),
            direct_notifications=True,
        )
        with mock.patch.object(chromecast_voice_receiver.asyncio, "wait_for", _timeout_wait_for):
            _drive(receiver.open())

        self.assertTrue(receiver.available)
        self.assertEqual(device.close_calls, 0)
        self.assertEqual(device.written, [GET_CAPABILITIES, GET_CAPABILITIES_ALT])
        self.assertIn(("available", 0, "ready"), emitted)
        self.assertIn(("probe", 0, "layout/005d/0060"), emitted)

        # Pressing Voice button now triggers host_start immediately
        receiver.notification(96, b"\x04\x03", time.monotonic())
        self.assertTrue(any(kind == "host_start" and attempt == 1 for kind, attempt, _ in emitted))
        self.assertTrue(chromecast_observation.valid_record(
            {"kind": "stage", "elapsed_ms": 120, "stage": "voice_caps_fallback"}
        ))

    def test_duplicate_mic_search_preserves_open_timer(self):
        import time
        from hibiki.chromecast_voice_receiver import VoiceReceiver

        device = SimpleNamespace(voice_attributes={93: "audio", 96: "control"})
        receiver = VoiceReceiver(device, lambda *args: None, direct_notifications=True)
        receiver.available = True
        now = time.monotonic()
        receiver.notification(96, b"\x08", now)
        first_seen = receiver.gate._search_seen_at
        self.assertIsNotNone(first_seen)
        receiver.notification(96, b"\x08", now + 0.05)
        self.assertEqual(receiver.gate._search_seen_at, first_seen)

    def test_hid_tap_script_neutralizes_matched_press_reports(self):
        from hibiki import chromecast_hid_tap_windows

        script = chromecast_hid_tap_windows._SCRIPT
        self.assertIn("function neutralize(rawPtr, offset, count)", script)
        self.assertIn("neutralize(rawPtr, 0, 1)", script)
        self.assertIn("neutralize(rawPtr, 0, 2)", script)
        self.assertIn("neutralize(rawPtr, 0, 3)", script)
        self.assertIn("neutralize(rawPtr, 1, 2)", script)
        self.assertIn("neutralize(rawPtr, 0, 8)", script)
        self.assertIn("0x0221", script)

    def test_toggle_mode_15s_auto_reopen_stitches_multiple_segments(self):
        from hibiki.chromecast_voice import REOPEN_FALLBACK_DELAY, REOPEN_TIMEOUT

        rec = Recording(mode="toggle", limit=120)
        # 1. User taps Voice button in toggle long-speech mode -> activates immediately on host_ready
        effects = rec.control(b"\x04\x03", 10.0)
        self.assertEqual(rec.state, "starting")
        self.assertIn("host_start", [e.kind for e in effects])

        ready_effects = rec.host_result(1, True, 10.05)
        self.assertEqual(rec.state, "recording")
        self.assertIn("recording", [e.value for e in ready_effects if e.kind == "state"])
        seg1_audio = rec.audio(b"\x22" * 40, 20.0)
        self.assertEqual([e.kind for e in seg1_audio], ["audio"])

        # 2. FW 26.5 sends 00 02: first sends 0x0C 00; when 0x0C 00 gets no reply,
        # falls back to Remote Buddy's capture-mode 0x0C 01 (never invalid 0x0C 02).
        stitch_effects = rec.control(b"\x00\x02", 25.05)
        self.assertEqual(rec.state, "recording")
        self.assertEqual([e.kind for e in stitch_effects], ["device"])
        self.assertEqual(stitch_effects[0].value, b"\x0c\x00")
        self.assertTrue(rec.command_submitted(stitch_effects[0]))

        fallback_effects = rec.tick(25.05 + REOPEN_FALLBACK_DELAY + 0.01)
        self.assertEqual([e.value for e in fallback_effects], [b"\x0c\x01"])
        self.assertTrue(rec.command_submitted(fallback_effects[0]))

        # Remote replies 04 01 02 64 (reason=1 capture-mode ACK!) -> accepted as continuation
        # and remembered via prefer_capture_mode=True!
        start2 = rec.control(b"\x04\x01\x02\x64", 25.75)
        self.assertEqual(rec.state, "recording")
        self.assertTrue(rec.prefer_capture_mode)
        self.assertEqual([e.kind for e in start2], ["control"])
        seg2_audio = rec.audio(b"\x33" * 40, 32.0)
        self.assertEqual([e.kind for e in seg2_audio], ["audio"])

        # Next 00 02 immediately leads with 0x0C 01 (no 0.55s wait!)
        stitch2 = rec.control(b"\x00\x02", 40.75)
        self.assertEqual([e.value for e in stitch2], [b"\x0c\x01"])
        self.assertTrue(rec.command_submitted(stitch2[0]))
        rec.control(b"\x04\x01\x02\x65", 40.90)

        # 3. User presses Voice button a second time (physical 04 03) -> ends cleanly with second_press
        end_effects = rec.control(b"\x04\x03\x02\x66", 45.0)
        self.assertEqual(rec.state, "stopping")
        self.assertEqual(rec.reason, "second_press")
        host_stops = [e for e in end_effects if e.kind == "host_stop"]
        self.assertEqual(len(host_stops), 1)
        self.assertEqual(host_stops[0].value, "second_press")

        # 4. Failsafe check: if remote ignores both 0x0C 00 and 0x0C 01 ->
        # finishes cleanly with device_ended and returns to idle WITHOUT cleanup_unconfirmed!
        rec2 = Recording(mode="toggle", limit=120)
        rec2.control(b"\x04\x03", 1.0)
        rec2.host_result(1, True, 1.05)
        self.assertEqual(rec2.state, "recording")
        reopen1 = rec2.control(b"\x00\x02", 16.05)[0]
        self.assertEqual(reopen1.value, b"\x0c\x00")
        self.assertTrue(rec2.command_submitted(reopen1))
        retry2 = rec2.tick(16.05 + REOPEN_FALLBACK_DELAY + 0.01)
        self.assertEqual([e.value for e in retry2], [b"\x0c\x01"])
        self.assertTrue(rec2.command_submitted(retry2[0]))
        timeout_effects = rec2.tick(16.05 + REOPEN_TIMEOUT + 0.1)
        self.assertEqual(rec2.state, "stopping")
        self.assertEqual(rec2.reason, "device_ended")
        self.assertIn("host_stop", [e.kind for e in timeout_effects])
        self.assertFalse(rec2.possible_open)
        rec2.host_stopped(1, True, 16.05 + REOPEN_TIMEOUT + 0.2)
        idle_effects = rec2.tick(16.05 + REOPEN_TIMEOUT + 0.6)
        self.assertEqual(rec2.state, "idle")
        self.assertIn("idle", [e.value for e in idle_effects if e.kind == "state"])

    def test_custom_remote_store_and_runtime_mapper(self):
        import json
        import tempfile
        from pathlib import Path
        from hibiki import custom_remote_store, custom_remote_tester, key_mapping

        self.assertEqual(
            custom_remote_tester.parse_vid_pid_rev(
                r"\\?\HID#{00001812-0000-1000-8000-00805f9b34fb}_Dev_VID&0118d1_PID&9450_REV&0110#test"
            ),
            "18D1:9450:0110",
        )
        self.assertTrue(custom_remote_tester.is_neutral_hid_report(b"\x00\x00"))
        self.assertTrue(custom_remote_tester.is_neutral_hid_report(b"\x02\x00\x00"))
        self.assertFalse(custom_remote_tester.is_neutral_hid_report(b"\x02\x23\x02"))
        fp = custom_remote_tester.make_hid_fingerprint(0x0C, 0x01, b"\x02\x23\x02")
        self.assertEqual(fp, "hid:000c:0001:022302")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = custom_remote_store.upsert_profile(
                root, name="Test Remote", vid_pid_rev="18D1:9450:0110"
            )
            pid = store.active_profile_id
            custom_remote_store.upsert_button_binding(
                root,
                pid,
                fingerprint=fp,
                label="首頁鍵",
                action={"kind": "show_desktop", "keys": []},
                sample_hex="022302",
                report_length=3,
            )
            custom_remote_store.set_mapping_enabled(root, True, active_profile_id=pid)
            loaded = custom_remote_store.load_store(root)
            self.assertTrue(loaded.enabled)
            exported = json.loads(custom_remote_store.export_rust_profile_json(loaded.active_profile()))
            self.assertEqual(exported["schema"], "hibiki-custom-remote/v1")
            self.assertEqual(exported["buttons"][0]["fingerprint"], fp)

            executed = []
            mapper = custom_remote_tester.CustomRemoteMapperRuntime(
                root, on_action=lambda act: (executed.append(act.kind) or True)
            )
            mapper._on_event(
                custom_remote_tester.CapturedRemoteEvent(
                    timestamp=1.0,
                    kind="hid",
                    vid_pid_rev="18D1:9450:0110",
                    usage_page=0x0C,
                    usage=0x01,
                    fingerprint=fp,
                    raw_hex="022302",
                    report_length=3,
                    pressed=True,
                )
            )
            self.assertEqual(executed, [key_mapping.ActionKind.SHOW_DESKTOP])

    def test_rapid_repeated_presses_from_stopping_and_blocked_never_deadlock(self):
        # Reproduce real app.log lockup: toggle second_press enters stopping,
        # host releases, then next physical press arrives before quiet/idle
        # (or after STOP_TIMEOUT -> blocked). Gate must emit previous idle
        # before starting the new attempt and recover cleanly from blocked.
        rec = Recording(mode="toggle", limit=120)
        e1 = rec.control(bytes([0x04, 0x03, 0x02, 0x2D]), 1.0)
        self.assertEqual(rec.attempt, 1)
        rec.host_result(1, True, 1.05)
        self.assertEqual(rec.state, "recording")

        # Second press ends toggle recording; remote does not send 00 02 yet.
        rec.control(bytes([0x04, 0x03, 0x02, 0x2E]), 2.5)
        self.assertEqual(rec.state, "stopping")
        rec.host_stopped(1, True, 2.55)

        # New physical press arrives while still in stopping -> must emit
        # prior idle (attempt 1) before host_start (attempt 2).
        e2 = rec.control(bytes([0x04, 0x03, 0x02, 0x2F]), 4.0)
        self.assertEqual(rec.attempt, 2)
        self.assertEqual(rec.state, "starting")
        self.assertEqual((e2[0].kind, e2[0].attempt, e2[0].value), ("state", 1, "idle"))
        self.assertEqual((e2[1].kind, e2[1].attempt), ("host_start", 2))
        rec.host_result(2, True, 4.05)
        self.assertEqual(rec.state, "recording")

        # Now force attempt 2 into blocked via STOP_TIMEOUT with host_released=True
        rec.control(bytes([0x04, 0x03, 0x02, 0x30]), 5.0)
        rec.host_stopped(2, True, 5.05)
        rec.tick(11.0)
        self.assertEqual(rec.state, "blocked")

        # A fresh physical press recovers out of blocked cleanly!
        e3 = rec.control(bytes([0x04, 0x03, 0x02, 0x31]), 12.0)
        self.assertEqual(rec.attempt, 3)
        self.assertEqual(rec.state, "starting")
        self.assertEqual((e3[0].kind, e3[0].attempt, e3[0].value), ("state", 2, "idle"))
        self.assertEqual((e3[1].kind, e3[1].attempt), ("host_start", 3))


if __name__ == "__main__":
    unittest.main()
