"""谷歌遥控器 ATVV v1.0 CAPS 回包的能力判定與語音連線自動重試。"""
import asyncio
import time
import unittest

from hibiki.chromecast_voice import GET_CAPABILITIES, supported_capabilities
from hibiki.chromecast_voice_receiver import VoiceReceiver


class _FakeWakeDevice:
    def __init__(self, *, fail_times: int = 1):
        self.fail_times = fail_times
        self.open_calls = 0
        self.close_calls = 0
        self.voice_attributes = {}
        self.voice_evidence = {}
        self.receiver = None

    async def open_voice(self, *, direct=False):
        self.open_calls += 1
        if self.open_calls <= self.fail_times:
            self.voice_evidence = {"step": "service", "status": -1}
            raise TimeoutError("remote sleeping")
        self.voice_attributes = {0x3C: "audio", 0x3F: "control"}
        self.voice_evidence = {"step": "ready", "status": 0}

    async def write_voice(self, command):
        assert command == GET_CAPABILITIES
        if self.receiver is not None:
            self.receiver.notification(
                0x3F,
                bytes.fromhex("0b0100020300f001001a"),
                time.monotonic(),
            )

    async def close_voice(self):
        self.close_calls += 1


class SupportedCapabilitiesTests(unittest.TestCase):
    def test_nine_byte_reply_is_supported(self):
        self.assertTrue(supported_capabilities(bytes.fromhex("0b0100020300a00100")))

    def test_rev_0110_reply_with_trailing_byte_is_supported(self):
        # 18D1:9450 REV 0110 實測回 10 位元組：前 9 位元組字段合規，末尾多一個位元組。
        self.assertTrue(supported_capabilities(bytes.fromhex("0b0100020300f001001a")))

    def test_trailing_byte_does_not_hide_invalid_leading_fields(self):
        for payload in (
            bytes.fromhex("0b0100020000f001001a"),  # interaction 不是 3
            bytes.fromhex("0b0100010300f001001a"),  # 不支援 16 kHz ADPCM
            bytes.fromhex("0b0001020300f001001a"),  # 版本不是 v1.0
            bytes.fromhex("0b01000203020101001a"),  # 幀長超過 512
            bytes.fromhex("0b0100020300f001"),  # 不足 9 位元組
        ):
            with self.subTest(payload=payload.hex()):
                self.assertFalse(supported_capabilities(payload))

    def test_voice_receiver_recovers_on_retry_after_sleep_timeout(self):
        emitted = []
        device = _FakeWakeDevice(fail_times=2)
        receiver = VoiceReceiver(
            device,
            lambda kind, attempt, data, stamp: emitted.append((kind, data)),
            direct_notifications=True,
        )
        device.receiver = receiver

        async def _scenario():
            await receiver.open()
            self.assertFalse(receiver.available)
            # Second failure while remote is still asleep should not spam duplicate unavailable events
            await receiver.open()
            self.assertFalse(receiver.available)
            # Third attempt after remote wakes up succeeds cleanly
            await receiver.open()
            self.assertTrue(receiver.available)

        asyncio.run(_scenario())
        self.assertEqual(device.open_calls, 3)
        self.assertEqual(device.close_calls, 2)
        avail_events = [data for kind, data in emitted if kind == "available"]
        self.assertEqual(avail_events, ["unavailable", "ready"])
        self.assertIn(("probe", "layout/003c/003f"), emitted)


if __name__ == "__main__":
    unittest.main()
