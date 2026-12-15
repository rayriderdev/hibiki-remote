"""Voice capture, ASR/plugin voice pipelines, TSF switching and toast methods of RC003App, mechanically split from app.py's RC003App class body (verbatim bodies, zero behavior change); RC003App inherits this mixin."""

from __future__ import annotations

from typing import List
from typing import Optional
from pathlib import Path
from typing import Tuple
from .voice_shortcut_session import _VOICE_HOTKEY_BACKEND_MARKED
import array
from . import bridge_runtime_status
from . import cloud_asr
from . import config
from . import diagnostic_trace
from . import i18n
from . import key_mapping
from . import local_asr
from . import local_microphone_windows
from . import text_injector_windows
import math
import os
import threading
import time
from . import tsf_input_windows
from . import voice_dictionary
from . import voice_interaction_diagnostics_windows
from . import vokie_bridge
from . import win32_input
from . import win32_keys
from typing import List, Optional, Tuple
from .app_constants import (
    _OPENMEXIA_ASR_HOLD_SECONDS,
    _OPENMEXIA_ASR_LEVEL_BARS,
    _OPENMEXIA_ASR_MAX_SECONDS,
    _OPENMEXIA_ASR_TAIL_SECONDS,
    _PLUGIN_VOICE_HOLD_SECONDS,
    _PLUGIN_VOICE_PREROLL_SECONDS,
)


class VoiceCaptureMixin:
    """Voice capture, ASR/plugin voice pipelines, TSF switching and toast methods of RC003App."""


    def _force_release_plugin_voice_tokens_locked(self, reason: str) -> None:
        """Send the missing key-up for a plugin voice shortcut.

        The plugin path never opens the virtual audio device, so there is no
        audio-stop event that could complete the press. Everything here is
        best effort: a stray key-up is harmless, a stuck right Alt is not.
        """

        tokens = self._plugin_voice_injected_tokens
        self._cancel_plugin_voice_hold_pending_locked()
        self._end_plugin_voice_audio_locked(reason)
        self._cancel_plugin_voice_capture_locked(reason)
        self._end_openmexia_asr_locked(reason)
        if not tokens:
            return
        self._plugin_voice_injected_tokens = None
        try:
            win32_input.send_voice_key_combo_up(tokens)
            self._logger.info("plugin voice key force released on %s", reason)
        except BaseException as exc:  # noqa: BLE001 - never trap input
            self._logger.warning(
                "plugin voice key force release failed on %s: error_type=%s",
                reason,
                type(exc).__name__,
            )

    def _cancel_plugin_voice_hold_pending_locked(self) -> None:
        """Drop a plugin press that has not reached the long-press threshold."""

        timer = self._plugin_voice_press_timer
        self._plugin_voice_press_timer = None
        self._plugin_voice_press_token = None
        self._plugin_voice_press_slot = None
        if timer is not None:
            try:
                timer.stop()
            except BaseException:  # noqa: BLE001 - timer teardown is cosmetic
                pass

    def _schedule_plugin_voice_hold_locked(self, voice_slot: int) -> bool:
        """按滿長按閾值就開外掛程式工作階段；短按只切模式。

        按下先開麥克風、把 PCM 緩起來（見
        ``_arm_plugin_voice_capture_locked``），到點才通知 Vokie，並把緩衝
        一起補發，所以開口第一個字不會丟。沒到點就放開走短按，Vokie 完全
        不被驚動。
        """

        self._cancel_plugin_voice_hold_pending_locked()
        token = object()
        self._plugin_voice_press_token = token
        self._plugin_voice_press_slot = voice_slot
        delay_seconds = _PLUGIN_VOICE_HOLD_SECONDS
        try:
            timer = threading.Timer(
                delay_seconds,
                lambda pending=token: self._plugin_voice_hold_elapsed(pending),
            )
            timer.daemon = True
            self._plugin_voice_press_timer = timer
            timer.start()
        except BaseException as exc:  # noqa: BLE001
            self._cancel_plugin_voice_hold_pending_locked()
            self._logger.warning(
                "plugin voice hold timer unavailable: error_type=%s",
                type(exc).__name__,
            )
            return False
        self._logger.info(
            "plugin voice press armed: slot=%s hold_s=%s",
            voice_slot,
            delay_seconds,
        )
        return True

    def _arm_plugin_voice_capture_locked(self, slot: int) -> bool:
        """按下插件键就开遥控器话筒，把 PCM 先缓起来。"""

        self._reset_plugin_voice_capture_locked()
        self._plugin_voice_mic_opened = False
        bridge = vokie_bridge.active_bridge()
        if bridge is None or not bridge.connected():
            return False
        session = self._ble_session
        if session is None:
            return False
        self._plugin_voice_capture_pending = True
        self._plugin_voice_capture_slot = int(slot)
        try:
            session.send_mic_open_threadsafe()
        except BaseException as exc:  # noqa: BLE001 - never trap input
            self._reset_plugin_voice_capture_locked()
            self._logger.warning(
                "plugin voice capture MIC_OPEN failed: error_type=%s",
                type(exc).__name__,
            )
            return False
        self._plugin_voice_mic_opened = True
        self._logger.info("plugin voice capture armed: slot=%s", slot)
        return True

    def _cloud_asr_settings(self) -> cloud_asr.CloudAsrSettings:
        """Build the live cloud ASR settings from config + local secret store."""

        provider = config.cloud_asr_provider(self._config)
        return cloud_asr.CloudAsrSettings(
            provider=provider,
            model=config.cloud_asr_model(self._config, provider=provider),
            endpoint=config.cloud_asr_endpoint(self._config),
            output_script=config.asr_output_script(self._config),
            api_key=cloud_asr.load_api_key(self._config_root, provider=provider),
            dictionary_entries=tuple(voice_dictionary.load_entries(self._config_root)),
            live_mode=config.cloud_asr_live_mode(self._config),
            live_language_codes=config.cloud_asr_live_language_codes(self._config),
            live_interim_subtitle=config.cloud_asr_live_interim_subtitle(self._config),
            live_fallback_engine=config.cloud_asr_live_fallback_engine(self._config),
        )

    def _asr_slot_mode(self, slot: Optional[int]) -> str:
        """Return ``openmexia``, ``local_asr``, ``cloud_asr``, or ``""``."""

        if slot is None:
            return ""
        entry = config.voice_key_config(self._config, slot)
        if entry is None:
            return ""
        plugin = entry.get("plugin")
        if config.is_openmexia_plugin_id(plugin):
            return config.VOICE_KEY_PLUGIN_OPENMEXIA
        if config.is_local_asr_plugin_id(plugin):
            return config.VOICE_KEY_PLUGIN_LOCAL_ASR
        if config.is_cloud_asr_plugin_id(plugin):
            return config.VOICE_KEY_PLUGIN_CLOUD_ASR
        return ""

    def _openmexia_asr_ready(self, slot: Optional[int]) -> bool:
        """這條語音鍵是否走內建 ASR 管線（OpenMexia／離線打字／雲端打字）且已就緒。"""

        mode = self._asr_slot_mode(slot)
        if not mode:
            return False
        if mode in {
            config.VOICE_KEY_PLUGIN_OPENMEXIA,
            config.VOICE_KEY_PLUGIN_LOCAL_ASR,
        }:
            return local_asr.model_available(self._config_root)
        if mode == config.VOICE_KEY_PLUGIN_CLOUD_ASR:
            settings = self._cloud_asr_settings()
            if settings.provider == cloud_asr.PROVIDER_CUSTOM:
                return bool(settings.resolved_endpoint())
            return bool(settings.api_key)
        return False

    def _direct_asr_slot_ready(self, slot: Optional[int]) -> bool:
        """這條語音鍵是否為已就緒的直出語音打字槽（離線／雲端，不含 OpenMexia）。"""

        mode = self._asr_slot_mode(slot)
        if mode not in {
            config.VOICE_KEY_PLUGIN_LOCAL_ASR,
            config.VOICE_KEY_PLUGIN_CLOUD_ASR,
        }:
            return False
        return self._openmexia_asr_ready(slot)

    def _has_recent_direct_asr_text(self, now: Optional[float] = None) -> bool:
        text = str(getattr(self, "_last_direct_asr_text", "") or "")
        recorded_at = float(getattr(self, "_last_direct_asr_at", 0.0) or 0.0)
        if not text or recorded_at <= 0.0:
            return False
        current = time.monotonic() if now is None else float(now)
        return (current - recorded_at) <= 300.0

    def _resolve_voice_edit_slot_locked(
        self, active_slot: Optional[int]
    ) -> Optional[int]:
        """Pick the ready direct-ASR slot to use for a voice-edit command."""

        last_slot = getattr(self, "_last_direct_asr_slot", None)
        if self._direct_asr_slot_ready(last_slot):
            return int(last_slot)
        if self._direct_asr_slot_ready(active_slot):
            return int(active_slot)
        return None

    def _peek_voice_edit_slot_locked(
        self, active_slot: Optional[int]
    ) -> Optional[int]:
        """Check whether the upcoming hold should enter voice-edit mode without consuming tap state.

        Called on key-down BEFORE knowing whether this press is a long hold
        (Gesture A: tap + hold, or Gesture B: double-tap -> hold) or a second
        short tap (which completes Gesture B's double-tap arming).
        """

        now = time.monotonic()
        if not self._has_recent_direct_asr_text(now):
            return None
        armed_until = float(getattr(self, "_voice_edit_armed_until", 0.0) or 0.0)
        is_armed = armed_until > now
        if is_armed:
            # 透過專用按鍵（如靜音鍵）或雙擊進入待命時，一律允許接下來的語音鍵長按執行修改。
            return self._resolve_voice_edit_slot_locked(active_slot)
        if not config.voice_edit_last_enabled(self._config):
            return None
        last_tap_at = float(getattr(self, "_last_voice_short_tap_at", 0.0) or 0.0)
        is_tap_then_hold = last_tap_at > 0.0 and (now - last_tap_at) <= 1.0
        if not is_tap_then_hold:
            return None
        return self._resolve_voice_edit_slot_locked(active_slot)

    def _voice_key_gain_locked(self, slot: Optional[int]) -> float:
        """这条语音键的录音增益倍数（1.0 表示不调整）。"""

        if slot is None:
            return 1.0
        try:
            return config.voice_key_gain_scale(self._config, int(slot))
        except BaseException:  # noqa: BLE001 - 增益只是可選調整
            return 1.0

    def _voice_key_gain_auto_locked(self, slot: Optional[int]) -> bool:
        """这条语音键是不是选了「自动」增益。"""

        if slot is None:
            return False
        try:
            return config.voice_key_gain_auto(self._config, int(slot))
        except BaseException:  # noqa: BLE001 - 增益只是可選調整
            return False

    def _auto_gain_scale_locked(self, slot: Optional[int], frame) -> float:
        """自动增益：按这一帧的峰值把音量往 70% 拉，平滑避免忽大忽小。"""

        source = array.array("h", frame)
        peak = 0
        for value in source:
            magnitude = value if value >= 0 else -value
            if magnitude > peak:
                peak = magnitude
        if peak <= 0:
            return 1.0
        target = min(6.0, max(0.5, 0.7 * 32768.0 / peak))
        key = int(slot) if slot is not None else 0
        current = self._voice_auto_gain.get(key, target)
        value = current * 0.7 + target * 0.3
        self._voice_auto_gain[key] = value
        return value

    def _frame_gain_locked(self, slot: Optional[int], frame) -> float:
        """这一帧该乘的增益：自动档按峰值算，否则用手动档位。"""

        if self._voice_key_gain_auto_locked(slot):
            return self._auto_gain_scale_locked(slot, frame)
        return self._voice_key_gain_locked(slot)

    @staticmethod
    def _apply_voice_gain(samples, scale: float):
        """把一帧 PCM 整体放大/缩小，结果夹在 16bit 范围内。"""

        if scale == 1.0:
            return samples
        source = array.array("h", samples)
        if not source:
            return source
        return array.array(
            "h",
            [max(-32768, min(32767, int(value * scale))) for value in source],
        )

    def _reset_asr_capture_locked(self) -> None:
        self._asr_frames = []
        self._asr_samples = 0
        self._asr_recent_peaks = []
        self._asr_pending_sum = 0.0
        self._asr_pending_count = 0

    def _handle_asr_frame_locked(self, samples, generation: Optional[int]) -> None:
        """缓存一帧 PCM，留着松手后整段送去识别。"""

        if not self._accepts_ble_callback(generation):
            return
        self._store_asr_frame_locked(array.array("h", samples))

    def _store_asr_frame_locked(self, frame: "array.array") -> None:
        """缓存一帧已经确认来源的 PCM；若 Live 串流开启则同步实时送出（双轨缓冲保底）。"""

        if not frame:
            return
        self._asr_frames.append(frame)
        self._asr_samples += len(frame)
        self._update_asr_level_locked(frame)
        live_session = getattr(self, "_live_asr_session", None)
        if live_session is not None:
            try:
                live_session.send_pcm(frame.tobytes())
            except BaseException:  # noqa: BLE001 - local buffer remains intact for fallback
                pass
        max_seconds = _OPENMEXIA_ASR_MAX_SECONDS
        if live_session is not None or config.long_speech_toggle_mode(self._config):
            try:
                configured_limit = float(
                    self._config.get("remote_recording_limit_seconds", 120)
                )
            except (TypeError, ValueError):
                configured_limit = 120.0
            max_seconds = max(max_seconds, configured_limit, 120.0)
        limit = int(16000 * max_seconds)
        while self._asr_samples > limit and self._asr_frames:
            dropped = self._asr_frames.pop(0)
            self._asr_samples -= len(dropped)

    def _update_asr_level_locked(self, frame: "array.array") -> None:
        """按时间顺序滚动播报波形：每段取一个峰值，跟着录音往左走。"""

        if not frame:
            return
        peak = 0
        for value in frame:
            magnitude = value if value >= 0 else -value
            if magnitude > peak:
                peak = magnitude
        # 這一小段裡取平均峰值（而不是最大值），個別爆音不會直接頂滿。
        self._asr_pending_sum += peak
        self._asr_pending_count += 1
        now = time.monotonic()
        if now - self._asr_level_sent_at < 0.05:
            return
        self._asr_level_sent_at = now
        average = self._asr_pending_sum / max(1, self._asr_pending_count)
        self._asr_pending_sum = 0.0
        self._asr_pending_count = 0
        count = _OPENMEXIA_ASR_LEVEL_BARS
        self._asr_recent_peaks.append(average / 32768.0)
        if len(self._asr_recent_peaks) > count:
            del self._asr_recent_peaks[: len(self._asr_recent_peaks) - count]
        levels = [0.0] * (count - len(self._asr_recent_peaks))
        for value in self._asr_recent_peaks:
            # 放寬到 55dB、最高只到 0.9：聲音起伏依舊能看出來，但不會整天滿格。
            if value <= 0.0005:
                levels.append(0.0)
                continue
            dbfs = 20.0 * math.log10(value)
            levels.append(min(0.9, max(0.0, (dbfs + 60.0) / 55.0)))
        try:
            self._voice_mode_toast.update_level(levels)
        except BaseException as exc:  # noqa: BLE001 - the capsule is best effort
            self._logger.warning(
                "voice level capsule update failed: error_type=%s",
                type(exc).__name__,
            )

    def _arm_openmexia_asr_locked(
        self, slot: int, *, edit_pending: bool = False
    ) -> bool:
        """按下 OpenMexia 語音鍵：先開遙控器麥克風，PCM 攢着等長按閾值。

        不到 ``_OPENMEXIA_ASR_HOLD_SECONDS`` 就放開算短按：只切模式，不彈
        膠囊也不辨識。按滿了才進入辨識狀態，預錄的這段音訊一起用上，開口
        第一個字不會丟。
        """

        self._cancel_openmexia_asr_hold_locked()
        self._reset_asr_capture_locked()
        self._asr_slot = int(slot)
        self._asr_mode = self._asr_slot_mode(slot)
        self._asr_edit_pending = bool(edit_pending)
        self._asr_edit_target_text = ""
        session = self._ble_session
        if session is None:
            self._logger.info(
                "openmexia asr ignored: BLE voice session is not connected"
            )
            self._set_runtime_voice_result(
                bridge_runtime_status.VOICE_RUNTIME_HOST_START_FAILED
            )
            return False
        try:
            session.send_mic_open_threadsafe()
        except BaseException as exc:  # noqa: BLE001 - never trap input
            self._asr_slot = None
            self._logger.warning(
                "openmexia asr MIC_OPEN failed: error_type=%s",
                type(exc).__name__,
            )
            self._set_runtime_voice_result(
                bridge_runtime_status.VOICE_RUNTIME_HOST_START_FAILED
            )
            return False
        return self._arm_asr_hold_timer_locked(slot)

    def _arm_asr_hold_timer_locked(self, slot: int) -> bool:
        """Start the hold-threshold timer shared by both remote links."""

        self._asr_capture_armed = True
        token = object()
        self._asr_hold_token = token
        try:
            timer = threading.Timer(
                _OPENMEXIA_ASR_HOLD_SECONDS,
                lambda pending=token: self._openmexia_asr_hold_elapsed(pending),
            )
            timer.daemon = True
            self._asr_hold_timer = timer
            timer.start()
        except BaseException as exc:  # noqa: BLE001 - never trap input
            self._asr_capture_armed = False
            self._asr_slot = None
            self._logger.warning(
                "openmexia asr hold timer failed: error_type=%s",
                type(exc).__name__,
            )
            return False
        self._logger.info("openmexia asr capture armed: slot=%s", slot)
        return True

    def _cancel_openmexia_asr_hold_locked(self) -> None:
        timer = self._asr_hold_timer
        self._asr_hold_timer = None
        self._asr_hold_token = None
        if timer is not None:
            try:
                timer.cancel()
            except BaseException:  # noqa: BLE001 - token is already invalid
                pass

    def _openmexia_asr_hold_elapsed(self, token: object) -> None:
        """按满长按阈值：正式进入识别并弹出电平胶囊。"""

        with self._voice_shortcut.lock:
            if token is not self._asr_hold_token:
                return
            self._cancel_openmexia_asr_hold_locked()
            if not self._asr_capture_armed or self._asr_slot is None:
                return
            self._start_openmexia_asr_locked(self._asr_slot)

    def _start_openmexia_asr_locked(self, slot: int) -> bool:
        """长按确认：话筒已经开着，进入识别状态并弹出电平胶囊。"""

        self._asr_capture_armed = False
        self._asr_active = True
        if getattr(self, "_text_selection_active", False):
            exit_sel = getattr(self, "_exit_text_selection_mode", None)
            if callable(exit_sel):
                exit_sel(notify=False)
        # 這一下已經用於語音辨識，不能再被當成短按切模式。
        self._plugin_voice_started_this_press = True
        self._voice_pcm_forwarding_enabled = False
        now = time.monotonic()
        if getattr(self, "_asr_edit_pending", False) and self._has_recent_direct_asr_text(now):
            self._asr_edit_pending = False
            self._asr_edit_target_text = str(getattr(self, "_last_direct_asr_text", "") or "")
            self._voice_edit_armed_until = 0.0
            self._last_voice_short_tap_at = 0.0
            if self._voice_cycle_slot != slot:
                self._voice_cycle_slot = int(slot)
                self._set_runtime_voice_active_slot(int(slot))
            self._logger.info(
                "direct asr edit capture started: slot=%s orig_chars=%s",
                slot,
                len(self._asr_edit_target_text),
            )
        else:
            self._asr_edit_pending = False
            self._asr_edit_target_text = ""
            self._last_voice_short_tap_at = 0.0
        self._set_runtime_voice_active(True)
        self._set_runtime_voice_result(bridge_runtime_status.VOICE_RUNTIME_ACTIVE)
        # 長按期間的意見回饋：在模式提示氣泡的位置彈出音量膠囊，告訴用戶開始說話。
        self._show_voice_level_capsule()
        self._start_live_asr_if_configured_locked(slot)
        self._logger.info("openmexia asr started: slot=%s", slot)
        return True

    def _create_live_asr_session(
        self, settings: cloud_asr.CloudAsrSettings
    ) -> cloud_asr.GeminiLiveSession:
        """Create a Gemini Live WebSocket session (overridable in unit tests)."""

        return cloud_asr.GeminiLiveSession(
            settings,
            on_interim=self._on_live_asr_interim,
        )

    def _start_live_asr_if_configured_locked(self, slot: int) -> None:
        """Start Gemini Live streaming alongside local full-PCM buffering when active."""

        prev = getattr(self, "_live_asr_session", None)
        if prev is not None:
            self._live_asr_session = None
            try:
                prev.cancel()
            except BaseException:  # noqa: BLE001
                pass
        asr_mode = getattr(self, "_asr_mode", "") or self._asr_slot_mode(slot)
        if asr_mode != config.VOICE_KEY_PLUGIN_CLOUD_ASR:
            return
        # 「語音修改上一句」固定走非串流模型。
        if getattr(self, "_asr_edit_target_text", ""):
            return
        settings = self._cloud_asr_settings()
        if not settings.is_live_streaming():
            return
        try:
            session = self._create_live_asr_session(settings)
            self._live_asr_session = session
            session.start()
            # 把長按閾值期間已預錄的 PCM 一併送入 Live，開口第一個字不遺漏。
            if self._asr_frames:
                preroll = b"".join(frame.tobytes() for frame in self._asr_frames)
                if preroll:
                    session.send_pcm(preroll)
            self._logger.info(
                "gemini live session armed: slot=%s model=%s fallback=%s preroll_bytes=%s",
                slot,
                settings.resolved_model(),
                settings.live_fallback_engine,
                sum(len(f) * 2 for f in self._asr_frames),
            )
        except BaseException as exc:  # noqa: BLE001 - local recording must never stop
            self._live_asr_session = None
            self._logger.warning(
                "gemini live session create failed: error_type=%s",
                type(exc).__name__,
            )

    def _on_live_asr_interim(self, preview_text: str) -> None:
        """Display live interim transcript on TV subtitle overlay without touching the cursor."""

        text = str(preview_text or "").strip()
        if not text:
            return
        if not config.cloud_asr_live_interim_subtitle(self._config):
            return
        if not getattr(self, "_asr_active", False):
            return
        self._show_subtitle(text, original_text=text)

    def _end_openmexia_asr_locked(
        self, reason: str, *, close_mic: bool = True
    ) -> None:
        """松手（或设备停流）：把这段录音交给本地模型识别，文字交给 OpenMexia。"""

        was_active = self._asr_active
        if not (was_active or self._asr_capture_armed):
            return
        self._cancel_openmexia_asr_hold_locked()
        if was_active and close_mic and not self._asr_finalize_pending:
            # 放開瞬間最後一個字還在 BLE 鏈路上，立刻關麥克風會被切掉：
            # 再收 `_OPENMEXIA_ASR_TAIL_SECONDS` 秒，然後才真正送辨識。
            self._asr_finalize_pending = True
            self._hide_voice_level_capsule()
            timer = threading.Timer(
                _OPENMEXIA_ASR_TAIL_SECONDS, self._openmexia_asr_tail_elapsed
            )
            timer.daemon = True
            self._asr_tail_timer = timer
            timer.start()
            self._logger.info("openmexia asr tail capture on %s", reason)
            return
        self._finish_openmexia_asr_locked(reason, close_mic=close_mic)

    def _openmexia_asr_tail_elapsed(self) -> None:
        """尾音收够了：正式收尾并送识别。"""

        with self._voice_shortcut.lock:
            if not self._asr_finalize_pending:
                return
            self._finish_openmexia_asr_locked("release tail", close_mic=True)

    def _finish_openmexia_asr_locked(
        self, reason: str, *, close_mic: bool
    ) -> None:
        """真正结束这次录音：关话筒、把攒下的 PCM 交给识别线程。"""

        was_active = self._asr_active
        slot = self._asr_slot
        asr_mode = getattr(self, "_asr_mode", "") or self._asr_slot_mode(slot)
        edit_target = str(getattr(self, "_asr_edit_target_text", "") or "")
        self._asr_edit_target_text = ""
        self._asr_edit_pending = False
        self._asr_finalize_pending = False
        timer = self._asr_tail_timer
        self._asr_tail_timer = None
        if timer is not None:
            try:
                timer.cancel()
            except BaseException:  # noqa: BLE001 - token is already invalid
                pass
        self._asr_active = False
        self._asr_capture_armed = False
        self._asr_slot = None
        self._asr_mode = ""
        self._voice_pcm_forwarding_enabled = False
        self._set_runtime_voice_active(False)
        live_session = getattr(self, "_live_asr_session", None)
        self._live_asr_session = None
        frames = self._asr_frames
        self._reset_asr_capture_locked()
        self._hide_voice_level_capsule()
        if close_mic:
            session = self._ble_session
            if session is not None:
                try:
                    session.send_mic_close_threadsafe()
                except BaseException as exc:  # noqa: BLE001 - never trap input
                    self._logger.warning(
                        "openmexia asr MIC_CLOSE failed: error_type=%s",
                        type(exc).__name__,
                    )
        if not was_active:
            if live_session is not None:
                try:
                    live_session.cancel()
                except BaseException:  # noqa: BLE001
                    pass
            # 短按：這段預錄原樣丟掉，只當一次切模式。
            self._logger.info(
                "openmexia asr cancelled on %s: short press", reason
            )
            return
        pcm = b"".join(frame.tobytes() for frame in frames)
        if pcm:
            samples = array.array("h")
            samples.frombytes(pcm)
            if self._voice_key_gain_auto_locked(slot):
                # 自動：整段按峰值歸一化到 70%，最多放大 6 倍。
                peak = 0
                for value in samples:
                    magnitude = value if value >= 0 else -value
                    if magnitude > peak:
                        peak = magnitude
                gain = (
                    min(6.0, max(0.5, 0.7 * 32768.0 / peak)) if peak > 0 else 1.0
                )
            else:
                gain = self._voice_key_gain_locked(slot)
            if gain != 1.0:
                pcm = self._apply_voice_gain(samples, gain).tobytes()
        peak = 0
        for frame in frames:
            if not frame:
                continue
            local = max(max(frame), -min(frame))
            if local > peak:
                peak = local
        self._logger.info(
            "openmexia asr ended on %s: samples=%s peak=%s",
            reason,
            len(pcm) // 2,
            peak,
        )
        if not pcm:
            if live_session is not None:
                try:
                    live_session.cancel()
                except BaseException:  # noqa: BLE001
                    pass
            if asr_mode in {
                config.VOICE_KEY_PLUGIN_CLOUD_ASR,
                config.VOICE_KEY_PLUGIN_LOCAL_ASR,
            }:
                self._show_asr_empty_hint(garbled=False)
            return
        # 排解辨識問題時用：設了 MOTEDECK_ASR_DUMP 就把這段錄音存下來。
        dump_root = os.environ.get("MOTEDECK_ASR_DUMP", "").strip()
        if dump_root:
            try:
                local_asr.write_wav(
                    Path(dump_root) / f"asr-{int(time.time() * 1000)}.wav", pcm
                )
            except BaseException as exc:  # noqa: BLE001 - 除錯輸出不能影響辨識
                self._logger.warning(
                    "openmexia asr dump failed: error_type=%s",
                    type(exc).__name__,
                )
        try:
            if edit_target and asr_mode == config.VOICE_KEY_PLUGIN_CLOUD_ASR:
                self._logger.info(
                    "direct asr edit submit: mode=cloud_asr provider=%s samples=%s peak=%s orig_chars=%s",
                    config.cloud_asr_provider(self._config),
                    len(pcm) // 2,
                    peak,
                    len(edit_target),
                )
                self._show_direct_asr_notice(
                    i18n.t("正在修正上一句…"),
                    duration_ms=15000,
                    theme=config.VOICE_CYCLE_TOAST_DARK,
                    text_color="#38BDF8",
                )
                self._cloud_asr_runner.submit_edit(
                    pcm,
                    edit_target,
                    on_result=lambda edited, err, orig=edit_target, s=slot: (
                        self._on_direct_asr_edit_result(orig, edited, err, slot=s)
                    ),
                )
            elif edit_target and asr_mode == config.VOICE_KEY_PLUGIN_LOCAL_ASR:
                self._logger.info(
                    "direct asr edit submit: mode=local_asr samples=%s peak=%s orig_chars=%s",
                    len(pcm) // 2,
                    peak,
                    len(edit_target),
                )
                self._show_direct_asr_notice(
                    i18n.t("正在修正上一句…"),
                    duration_ms=15000,
                    theme=config.VOICE_CYCLE_TOAST_DARK,
                    text_color="#38BDF8",
                )
                self._asr_runner.submit_edit(
                    pcm,
                    edit_target,
                    on_result=lambda edited, err, orig=edit_target, s=slot: (
                        self._on_direct_asr_edit_result(orig, edited, err, slot=s)
                    ),
                    output_script=config.asr_output_script(self._config),
                )
            elif asr_mode == config.VOICE_KEY_PLUGIN_CLOUD_ASR:
                sub_cfg = config.subtitle_settings(self._config)
                want_orig = bool(sub_cfg.get("show_comparison", True))
                if live_session is not None:
                    self._logger.info(
                        "direct asr live finalize: samples=%s peak=%s",
                        len(pcm) // 2,
                        peak,
                    )
                    worker = threading.Thread(
                        target=self._complete_live_asr_session,
                        args=(live_session, pcm, slot, want_orig),
                        name="gemini-live-finalize",
                        daemon=True,
                    )
                    worker.start()
                else:
                    self._logger.info(
                        "direct asr submit: mode=cloud_asr provider=%s samples=%s peak=%s",
                        config.cloud_asr_provider(self._config),
                        len(pcm) // 2,
                        peak,
                    )
                    self._cloud_asr_runner.submit(
                        pcm,
                        include_original=want_orig,
                        on_result=(
                            (
                                lambda txt, err, orig="", s=slot: self._on_direct_asr_result(
                                    txt, err, slot=s, original_text=orig
                                )
                            )
                            if want_orig
                            else (
                                lambda txt, err, s=slot: self._on_direct_asr_result(
                                    txt, err, slot=s
                                )
                            )
                        ),
                    )
            elif asr_mode == config.VOICE_KEY_PLUGIN_LOCAL_ASR:
                self._logger.info(
                    "direct asr submit: mode=local_asr samples=%s peak=%s",
                    len(pcm) // 2,
                    peak,
                )
                self._asr_runner.submit(
                    pcm,
                    on_result=lambda txt, err, s=slot: self._on_direct_asr_result(
                        txt, err, slot=s
                    ),
                    output_script=config.asr_output_script(self._config),
                )
            else:
                self._asr_runner.submit(
                    pcm,
                    on_result=self._on_asr_result,
                    output_script="zh-CN",
                )
        except BaseException as exc:  # noqa: BLE001 - never trap input
            self._logger.warning(
                "asr submit failed (mode=%s): error_type=%s",
                asr_mode,
                type(exc).__name__,
            )

    def _begin_chromecast_openmexia_voice(self) -> bool:
        """Chromecast 按下麥克風：OpenMexia 或內建直出語音槽由 ASR 管線接管。

        Google TV 遙控器按下時會自己開麥，鏈路不需要 MIC_OPEN，也沒有快捷鍵可重放；
        這裡先把 PCM 攢起來，按滿長按閾值才算辨識，短按仍然只切模式。
        呼叫方（語音宿主）此時已持有語音快捷鍵鎖。
        """

        slot = self._active_voice_slot()
        edit_slot = self._peek_voice_edit_slot_locked(slot)
        edit_pending = edit_slot is not None
        if edit_pending:
            slot = edit_slot
        if not self._openmexia_asr_ready(slot):
            self._asr_edit_pending = False
            return False
        self._cancel_openmexia_asr_hold_locked()
        self._reset_asr_capture_locked()
        self._asr_slot = int(slot)
        self._asr_mode = self._asr_slot_mode(slot)
        self._asr_edit_pending = edit_pending
        self._asr_edit_target_text = ""
        if config.long_speech_toggle_mode(self._config):
            # 開關型長語音模式：按一下即進入錄音並立即彈出提示氣泡，再按一下結束。
            return self._start_openmexia_asr_locked(int(slot))
        return self._arm_asr_hold_timer_locked(int(slot))

    def _feed_chromecast_openmexia_pcm(self, samples) -> None:
        """把 Chromecast 链路解出来的 PCM 交给等待中的 OpenMexia 识别。"""

        with self._voice_shortcut.lock:
            if not (self._asr_active or self._asr_capture_armed):
                return
            self._store_asr_frame_locked(array.array("h", samples))

    def _end_chromecast_openmexia_voice(self) -> bool:
        """Chromecast 松开麦克风：返回这次按下是否已经算作识别。"""

        with self._voice_shortcut.lock:
            if not (self._asr_active or self._asr_capture_armed):
                return False
            committed = self._asr_active
            self._end_openmexia_asr_locked(
                "chromecast release", close_mic=False
            )
            return committed

    def _complete_live_asr_session(
        self,
        live_session: cloud_asr.GeminiLiveSession,
        full_pcm: bytes,
        slot: Optional[int],
        want_orig: bool,
    ) -> None:
        """Finalize Gemini Live stream; on any failure, fall back with the full local PCM."""

        result = None
        try:
            result = live_session.finish()
        except BaseException as exc:  # noqa: BLE001 - fallback handles all errors
            self._logger.warning(
                "gemini live finish raised: error_type=%s", type(exc).__name__
            )
            result = None

        if result is not None and result.text:
            self._on_direct_asr_result(
                result.text,
                None,
                slot=slot,
                original_text=result.original_text if want_orig else "",
            )
            return

        self._run_live_fallback_asr(
            full_pcm,
            slot=slot,
            want_orig=want_orig,
            failure_stage=live_session.failure_stage or "stream",
            failure_reason=live_session.failure_reason or "unknown",
        )

    def _build_live_fallback_cloud_settings(
        self, engine: str, *, secondary_gemini: bool = False
    ) -> Optional[cloud_asr.CloudAsrSettings]:
        """Construct ``CloudAsrSettings`` for the user's selected Live fallback engine."""

        output_script = config.asr_output_script(self._config)
        dictionary_entries = tuple(voice_dictionary.load_entries(self._config_root))
        if engine == cloud_asr.FALLBACK_GEMINI_REST:
            api_key = cloud_asr.load_api_key(
                self._config_root, provider=cloud_asr.PROVIDER_GEMINI
            )
            if not api_key:
                return None
            model = (
                "gemini-3.5-flash-lite"
                if secondary_gemini
                else cloud_asr.DEFAULT_GEMINI_REST_FALLBACK_MODEL
            )
            return cloud_asr.CloudAsrSettings(
                provider=cloud_asr.PROVIDER_GEMINI,
                model=model,
                output_script=output_script,
                api_key=api_key,
                dictionary_entries=dictionary_entries,
            )
        if engine in {
            cloud_asr.FALLBACK_GROQ,
            cloud_asr.FALLBACK_OPENAI,
            cloud_asr.FALLBACK_CUSTOM,
        }:
            provider = engine
            api_key = cloud_asr.load_api_key(self._config_root, provider=provider)
            endpoint = (
                config.cloud_asr_endpoint(self._config)
                if provider == cloud_asr.PROVIDER_CUSTOM
                else ""
            )
            if provider == cloud_asr.PROVIDER_CUSTOM:
                if not endpoint:
                    return None
            elif not api_key:
                return None
            return cloud_asr.CloudAsrSettings(
                provider=provider,
                model=config.cloud_asr_model(self._config, provider=provider),
                endpoint=endpoint,
                output_script=output_script,
                api_key=api_key,
                dictionary_entries=dictionary_entries,
            )
        return None

    def _run_live_fallback_asr(
        self,
        full_pcm: bytes,
        *,
        slot: Optional[int],
        want_orig: bool,
        failure_stage: str,
        failure_reason: str,
    ) -> None:
        """Take over with the configured backup engine using the complete local PCM buffer."""

        engine = config.cloud_asr_live_fallback_engine(self._config)
        self._logger.warning(
            "gemini live fallback triggered: stage=%s reason=%s engine=%s pcm_bytes=%s",
            failure_stage,
            failure_reason,
            engine,
            len(full_pcm),
        )
        if engine == cloud_asr.FALLBACK_NONE:
            self._show_direct_asr_notice(
                i18n.t("Live 语音连接异常（未启用备份引擎）"),
                duration_ms=3200,
                theme=config.VOICE_CYCLE_TOAST_DARK,
                text_color="#F87171",
            )
            return

        if engine == cloud_asr.FALLBACK_LOCAL_BREEZE:
            if not local_asr.model_available(self._config_root):
                self._show_direct_asr_notice(
                    i18n.t("Live 连接异常，且本地 Breeze 备份模型尚未安装"),
                    duration_ms=3400,
                    theme=config.VOICE_CYCLE_TOAST_DARK,
                    text_color="#F87171",
                )
                return
            self._show_direct_asr_notice(
                i18n.t("Live 连接异常，已改由备份引擎完成"),
                duration_ms=2600,
                theme=config.VOICE_CYCLE_TOAST_DARK,
                text_color="#FBBF24",
            )
            self._asr_runner.submit(
                full_pcm,
                on_result=lambda txt, err, s=slot: self._on_direct_asr_result(
                    txt, err, slot=s
                ),
                output_script=config.asr_output_script(self._config),
            )
            return

        fallback_settings = self._build_live_fallback_cloud_settings(engine)
        if fallback_settings is None:
            self._show_direct_asr_notice(
                i18n.t("Live 连接异常，且所选备份引擎尚未配置密钥或地址"),
                duration_ms=3400,
                theme=config.VOICE_CYCLE_TOAST_DARK,
                text_color="#F87171",
            )
            return

        self._show_direct_asr_notice(
            i18n.t("Live 连接异常，已改由备份引擎完成"),
            duration_ms=2600,
            theme=config.VOICE_CYCLE_TOAST_DARK,
            text_color="#FBBF24",
        )
        try:
            detailed = self._transcribe_fallback_pcm(
                full_pcm, fallback_settings, include_original=want_orig
            )
        except cloud_asr.CloudAsrError as primary_exc:
            # Gemini REST 備援若主模型失敗，自動改試 gemini-3.5-flash-lite 再救一次。
            if engine == cloud_asr.FALLBACK_GEMINI_REST:
                secondary = self._build_live_fallback_cloud_settings(
                    engine, secondary_gemini=True
                )
                if secondary is not None:
                    try:
                        detailed = self._transcribe_fallback_pcm(
                            full_pcm, secondary, include_original=want_orig
                        )
                    except cloud_asr.CloudAsrError as sec_exc:
                        self._on_direct_asr_result("", str(sec_exc), slot=slot)
                        return
                    self._on_direct_asr_result(
                        detailed.text,
                        None,
                        slot=slot,
                        original_text=detailed.original_text if want_orig else "",
                    )
                    return
            self._on_direct_asr_result("", str(primary_exc), slot=slot)
            return
        except BaseException as exc:  # noqa: BLE001
            self._logger.warning(
                "live fallback transcription error: engine=%s error_type=%s",
                engine,
                type(exc).__name__,
            )
            self._on_direct_asr_result(
                "", i18n.t("备份引擎语音识别出错"), slot=slot
            )
            return

        self._on_direct_asr_result(
            detailed.text,
            None,
            slot=slot,
            original_text=detailed.original_text if want_orig else "",
        )

    @staticmethod
    def _transcribe_fallback_pcm(
        pcm: bytes,
        settings: cloud_asr.CloudAsrSettings,
        *,
        include_original: bool = False,
    ) -> cloud_asr.TranscriptionResult:
        return cloud_asr.transcribe_pcm_detailed(
            pcm, settings, include_original=include_original
        )

    def _on_asr_result(self, text: str, error: Optional[str]) -> None:
        """识别线程回调：成功就把文字交给 OpenMexia 去执行。"""

        if error:
            self._logger.info("openmexia asr failed: %s", error)
            return
        value = str(text).strip()
        if not value:
            self._logger.info("openmexia asr returned no text")
            return
        self._logger.info("openmexia asr text: %s", value)
        self._openmexia_runner.submit_text(value)

    def _show_direct_asr_notice(
        self,
        message: str,
        *,
        duration_ms: Optional[int] = None,
        theme: Optional[str] = None,
        text_color: str = "",
    ) -> None:
        """Show an on-screen bubble for direct ASR / voice-edit status feedback."""

        text = str(message or "").strip()
        if not text:
            return
        resolved_theme = theme or config.voice_cycle_toast_theme(self._config)
        if resolved_theme == config.VOICE_CYCLE_TOAST_OFF:
            resolved_theme = config.VOICE_CYCLE_TOAST_DARK
        try:
            self._voice_mode_toast.show(
                text,
                resolved_theme,
                config.voice_cycle_toast_offset(self._config),
                text_color=text_color,
                duration_ms=duration_ms,
            )
        except BaseException as exc:  # noqa: BLE001 - toast is best effort
            self._logger.warning(
                "direct asr notice toast failed: error_type=%s",
                type(exc).__name__,
            )

    def _voice_edit_armed_notice_text(self) -> str:
        """Format a clear persistent prompt showing the sentence queued for editing."""

        raw = str(getattr(self, "_last_direct_asr_text", "") or "").replace("\n", " ").strip()
        if len(raw) > 14:
            preview = raw[:14] + "…"
        else:
            preview = raw
        if preview:
            return i18n.t(f"修正待命｜请按住语音键说修改指令（原句：{preview}）")
        return i18n.t("修正待命｜请按住语音键说修改指令")

    def _show_subtitle(self, text: str, *, original_text: str = "") -> None:
        """Display ``text`` (and optional ``original_text`` comparison) on TV subtitle overlay."""

        overlay = getattr(self, "_subtitle_overlay", None)
        if overlay is None:
            return
        try:
            overlay.show(
                text,
                config.subtitle_settings(self._config),
                original_text=original_text,
            )
        except BaseException as exc:  # noqa: BLE001 - subtitle is best effort
            self._logger.warning(
                "subtitle overlay show failed: error_type=%s",
                type(exc).__name__,
            )

    @staticmethod
    def _is_garbled_or_symbol_only_asr(text: str) -> bool:
        """True when ASR output contains only punctuation/symbols/noise without real speech text."""

        import unicodedata

        cleaned = str(text or "").strip()
        if not cleaned:
            return True
        meaningful = 0
        for ch in cleaned:
            cat = unicodedata.category(ch)
            if cat and cat[0] in ("L", "N"):
                meaningful += 1
        return meaningful == 0

    def _show_asr_empty_hint(self, *, garbled: bool = False) -> None:
        """在螢幕氣泡中給予友善提示，引導短按喚醒或開啟長語音模式，避免使用者不知所措。"""

        count = int(getattr(self, "_asr_consecutive_empty_count", 0)) + 1
        self._asr_consecutive_empty_count = count
        is_toggle = config.long_speech_toggle_mode(self._config)
        if garbled:
            if count >= 2 and not is_toggle:
                msg = i18n.t("仅识别到异常符号 · 可短按一下语音键唤醒，或开启「长语音模式」")
            else:
                msg = i18n.t("未识别到清晰语音 · 请靠近麦克风重试，或改用「长语音模式」")
        elif is_toggle:
            msg = i18n.t("未侦测到语音 · 请短按一下语音键结束或重新录音")
        elif count >= 2:
            msg = i18n.t("多次未侦测到语音 · 可短按一下唤醒，或设置「长语音开关」模式")
        else:
            msg = i18n.t("未侦测到语音 · 请按住说话，或尝试开启「长语音模式」")
        self._show_direct_asr_notice(
            msg,
            duration_ms=3400,
            theme=config.VOICE_CYCLE_TOAST_DARK,
            text_color="#FDE047",
        )

    def _on_direct_asr_result(
        self,
        text: str,
        error: Optional[str],
        *,
        slot: Optional[int] = None,
        original_text: str = "",
    ) -> None:
        """直出語音辨識回呼：依設定輸入前景視窗，或在開啟字幕／無游標時顯示電視風格大字字幕。"""

        from . import cloud_asr, subtitle_overlay_windows

        if error:
            self._logger.warning("direct asr failed: %s", error)
            self._show_direct_asr_notice(error)
            return
        value = str(text).strip()
        if not value:
            self._logger.info("direct asr returned no text")
            self._show_asr_empty_hint(garbled=False)
            return
        if self._is_garbled_or_symbol_only_asr(value):
            self._logger.info("direct asr returned symbol-only noise: chars=%s", len(value))
            self._show_asr_empty_hint(garbled=True)
            return
        self._asr_consecutive_empty_count = 0
        orig_clean = str(original_text or "").strip() or value

        try:
            lang_badge = cloud_asr.output_script_badge(
                config.asr_output_script(self._config)
            )
            subtitle_overlay_windows.record_subtitle_comparison(
                value, orig_clean, language=lang_badge
            )
        except BaseException:  # noqa: BLE001 - best effort comparison log
            pass

        sub_cfg = config.subtitle_settings(self._config)
        sub_enabled = bool(sub_cfg.get("enabled", False))
        sub_trigger = str(
            sub_cfg.get("trigger_mode", subtitle_overlay_windows.SUBTITLE_TRIGGER_AUTO_NO_CURSOR)
        )
        has_cursor = True
        if sub_enabled:
            has_cursor = subtitle_overlay_windows.has_active_text_cursor()

        # 1. 無游標且開啟字幕 → 不對非編輯視窗亂送按鍵，直接於螢幕顯示電視大字字幕！
        if sub_enabled and not has_cursor:
            self._show_subtitle(value, original_text=orig_clean)
            with self._voice_shortcut.lock:
                self._last_direct_asr_text = value
                self._last_direct_asr_at = time.monotonic()
                if slot is not None:
                    self._last_direct_asr_slot = int(slot)
            self._logger.info(
                "direct asr shown as TV subtitle (no active cursor): chars=%s",
                len(value),
            )
            return

        # 2. 有游標且設定「總是顯示字幕」→ 同時顯示電視字幕並正常打字。
        if sub_enabled and sub_trigger == subtitle_overlay_windows.SUBTITLE_TRIGGER_ALWAYS:
            self._show_subtitle(value, original_text=orig_clean)

        mode = config.direct_text_input_mode(self._config)
        try:
            delivered = text_injector_windows.inject_text(value, mode=mode)
            self._logger.info(
                "direct asr text injected: mode=%s chars=%s ok=%s",
                mode,
                len(value),
                delivered,
            )
            if delivered:
                with self._voice_shortcut.lock:
                    self._last_direct_asr_text = value
                    self._last_direct_asr_at = time.monotonic()
                    if slot is not None:
                        self._last_direct_asr_slot = int(slot)
            elif sub_enabled:
                # 游標實際無法送字時優雅回退為螢幕字幕，不漏掉剛才說的話。
                self._show_subtitle(value, original_text=orig_clean)
                with self._voice_shortcut.lock:
                    self._last_direct_asr_text = value
                    self._last_direct_asr_at = time.monotonic()
                    if slot is not None:
                        self._last_direct_asr_slot = int(slot)
            else:
                self._show_direct_asr_notice(
                    i18n.t("语音已识别，但无法输入到当前窗口（请确认游标位置或切换为剪贴板粘贴）")
                )
        except BaseException as exc:  # noqa: BLE001 - never crash worker
            self._logger.warning(
                "direct asr text injection failed: mode=%s error_type=%s",
                mode,
                type(exc).__name__,
            )
            if sub_enabled:
                self._show_subtitle(value, original_text=orig_clean)
            else:
                self._show_direct_asr_notice(i18n.t("语音已识别，但文字输出失败"))

    def _on_direct_asr_edit_result(
        self,
        original_text: str,
        edited_text: str,
        error: Optional[str],
        *,
        slot: Optional[int] = None,
    ) -> None:
        """語音修正回呼：以最小退格鍵數原地替換剛才輸出的上一句。"""

        if error:
            self._logger.warning("direct asr edit failed: %s", error)
            self._show_direct_asr_notice(
                error,
                duration_ms=3200,
                theme=config.VOICE_CYCLE_TOAST_DARK,
                text_color="#F87171",
            )
            return
        updated = str(edited_text or "")
        if updated == original_text:
            self._show_direct_asr_notice(
                i18n.t("内容未变更"),
                duration_ms=2400,
                theme=config.VOICE_CYCLE_TOAST_DARK,
                text_color="#FBBF24",
            )
            return
        mode = config.direct_text_input_mode(self._config)
        try:
            delivered = text_injector_windows.replace_previous_text(
                original_text, updated, mode=mode
            )
            self._logger.info(
                "direct asr edit applied: mode=%s orig_chars=%s new_chars=%s ok=%s",
                mode,
                len(original_text),
                len(updated),
                delivered,
            )
            if delivered:
                with self._voice_shortcut.lock:
                    self._last_direct_asr_text = updated
                    self._last_direct_asr_at = time.monotonic() if updated else 0.0
                    if slot is not None:
                        self._last_direct_asr_slot = int(slot)
                self._show_direct_asr_notice(
                    i18n.t("已删除上一句") if not updated else i18n.t("已修正上一句"),
                    duration_ms=2600,
                    theme=config.VOICE_CYCLE_TOAST_DARK,
                    text_color="#34D399",
                )
            else:
                self._show_direct_asr_notice(
                    i18n.t("修改结果已生成，但无法替换当前窗口文字"),
                    duration_ms=3200,
                    theme=config.VOICE_CYCLE_TOAST_DARK,
                    text_color="#F87171",
                )
        except BaseException as exc:  # noqa: BLE001 - never crash worker
            self._logger.warning(
                "direct asr edit replace failed: mode=%s error_type=%s",
                mode,
                type(exc).__name__,
            )
            self._show_direct_asr_notice(
                i18n.t("语音修改输出失败"),
                duration_ms=3200,
                theme=config.VOICE_CYCLE_TOAST_DARK,
                text_color="#F87171",
            )

    def _reset_plugin_voice_capture_locked(self) -> None:
        """清空预录缓冲与待定状态，不碰话筒与插件会话。"""

        self._plugin_voice_capture_pending = False
        self._plugin_voice_capture_slot = None
        self._plugin_voice_capture_frames = []
        self._plugin_voice_capture_samples = 0

    def _cancel_plugin_voice_capture_locked(
        self, reason: str, *, close_mic: bool = True
    ) -> None:
        """放弃这次预录：短按没到长按阈值时，Vokie 完全不该被惊动。"""

        if not self._plugin_voice_capture_pending:
            return
        self._reset_plugin_voice_capture_locked()
        # 放開了就把長按定時器一起撤掉，否則它到點還會把 Vokie 叫起來——
        # 連按切模式時每次都會在放開後冒出一個工作階段，就是這個原因。
        self._cancel_plugin_voice_hold_pending_locked()
        if self._plugin_voice_audio_active:
            return
        self._voice_pcm_forwarding_enabled = False
        opened = self._plugin_voice_mic_opened
        self._plugin_voice_mic_opened = False
        self._logger.info("plugin voice capture cancelled on %s", reason)
        if not close_mic or not opened:
            return
        session = self._ble_session
        if session is None:
            return
        try:
            session.send_mic_close_threadsafe()
        except BaseException as exc:  # noqa: BLE001 - never trap input
            self._logger.warning(
                "plugin voice capture MIC_CLOSE failed: error_type=%s",
                type(exc).__name__,
            )

    def _take_plugin_voice_capture_frames_locked(self) -> List[array.array]:
        """取走预录 PCM 并清空缓冲；调用方负责补发。"""

        frames = self._plugin_voice_capture_frames
        self._reset_plugin_voice_capture_locked()
        return frames

    def _handle_plugin_voice_capture_frame_locked(
        self, samples, generation: Optional[int]
    ) -> None:
        """缓存一帧 PCM，按满长按阈值后随会话一起补发。"""

        if not self._accepts_ble_callback(generation):
            return
        frame = array.array("h", samples)
        if not frame:
            return
        self._plugin_voice_capture_frames.append(frame)
        self._plugin_voice_capture_samples += len(frame)
        limit = int(16000 * _PLUGIN_VOICE_PREROLL_SECONDS)
        while (
            self._plugin_voice_capture_samples > limit
            and self._plugin_voice_capture_frames
        ):
            dropped = self._plugin_voice_capture_frames.pop(0)
            self._plugin_voice_capture_samples -= len(dropped)

    def _start_plugin_voice_session_locked(self, slot: Optional[int]) -> bool:
        """真正开始插件会话；说话起始与兜底定时器共用这条路径。"""

        if self._plugin_voice_audio_active:
            return True
        if slot is None or not self._voice_slot_is_plugin(slot):
            return False
        self._cancel_plugin_voice_hold_pending_locked()
        self._extra_voice_slot_active = None
        self._ensure_voice_diagnostic_attempt()
        if self._begin_plugin_voice_audio_locked(slot):
            # 外掛程式已連上：遙控器 PCM 直接經本機迴路橋送進 Vokie，不用模擬熱鍵。
            self._set_runtime_voice_active(True)
            self._set_runtime_voice_result(
                bridge_runtime_status.VOICE_RUNTIME_ACTIVE
            )
            self._logger.info("plugin voice audio hold started: slot=%s", slot)
            return True
        self._cancel_plugin_voice_capture_locked(
            "plugin audio unavailable", close_mic=True
        )
        # 回退注入必須用這條語音鍵自己的快捷鍵：工作階段裡的 hotkey 可能是上一次
        # 按壓留下的別的槽位（比如語音輸入），直接重放就會變成那個模式。
        tokens = self._voice_slot_tokens(slot)
        if not self._press_voice_shortcut_edge_locked(
            slot, tokens_override=tokens
        ):
            self._logger.warning("plugin voice hold replay failed: slot=%s", slot)
            self._finish_voice_diagnostic_attempt(
                "failed_before_send", reason="hotkey_delivery_failed"
            )
            self._set_runtime_voice_result(
                bridge_runtime_status.VOICE_RUNTIME_HOST_START_FAILED
            )
            self._set_runtime_voice_active(False)
            return False
        self._plugin_voice_injected_tokens = (
            self._voice_shortcut.pending_tokens or tokens
        )
        self._set_runtime_voice_active(True)
        self._set_runtime_voice_result(bridge_runtime_status.VOICE_RUNTIME_ACTIVE)
        self._hide_voice_mode_toast()
        self._logger.info("plugin voice hold started: slot=%s", slot)
        return True

    def _plugin_voice_hold_elapsed(self, token: object) -> None:
        """按满长按阈值就开插件会话；短按的定时器早已被撤掉。"""

        with self._voice_shortcut.lock:
            if self._plugin_voice_press_token is not token:
                return
            slot = self._plugin_voice_press_slot
            self._cancel_plugin_voice_hold_pending_locked()
            if slot is None or not self._voice_slot_is_plugin(slot):
                return
            self._start_plugin_voice_session_locked(slot)

    def _begin_plugin_voice_audio_locked(self, slot: int) -> bool:
        """Hand the remote microphone to the connected plugin.

        The plugin owns the transcription session, so MoteDeck only has to
        name the mode, open the remote microphone and then let
        ``_on_pcm_frame`` push samples across the loopback bridge. Returns
        False when no plugin is connected, which keeps the old hotkey replay
        as the fallback.
        """

        bridge = vokie_bridge.active_bridge()
        if bridge is None or not bridge.connected():
            return False
        self._watch_plugin_voice_input_box(bridge)
        entry = config.voice_key_config(self._config, int(slot))
        mode_name = config.voice_key_name(self._config, int(slot))
        # 外掛程式模式 id 是穩定標識，用戶改名字也不變；舊設定還沒回填 id 的
        # 時候退回按名字認。
        mode_id = str(entry.get("plugin_mode") or "") if entry else ""
        # 閃記工作階段在 Vokie 側不會自己退場，殘留時會占住外掛程式、導致其他模式
        # 都起不來。每次開新工作階段前先補一條 stop，把它收乾淨。
        bridge.send_audio_stop()
        if not bridge.send_audio_start(mode_name, mode_id):
            return False
        # 閃記在 Vokie 側沒有任何螢幕提示，復用 OpenMexia 長按的音量膠囊：
        # 工作階段一開始就顯示，波形由 _on_pcm_frame 逐幀喂進來。
        self._plugin_voice_mode_is_quick_note = (
            mode_id == "vokie-quick-note" or "闪记" in mode_name
        )
        if self._plugin_voice_mode_is_quick_note:
            self._reset_asr_capture_locked()
            # 短按切模式可能掛過「冒新視窗就收提示氣泡」的觀察器，先撤掉，
            # 別把音量膠囊誤收掉。
            try:
                self._voice_mode_toast_watch.cancel()
            except BaseException as exc:  # noqa: BLE001 - the capsule is best effort
                self._logger.warning(
                    "voice mode toast watch stop failed: error_type=%s",
                    type(exc).__name__,
                )
            self._show_voice_level_capsule()
        # 預錄的 PCM 一並補發：外掛程式在 session_accepted 之前會自己攢着，
        # 所以說話的第一個字不會被丟掉。
        buffered = self._take_plugin_voice_capture_frames_locked()
        self._plugin_voice_audio_active = True
        self._plugin_voice_started_this_press = True
        self._voice_pcm_forwarding_enabled = True
        for frame in buffered:
            frame = self._apply_voice_gain(
                frame, self._frame_gain_locked(slot, frame)
            )
            if not bridge.send_audio(frame.tobytes()):
                self._voice_pcm_forwarding_enabled = False
                break
        session = self._ble_session
        if session is not None and not self._plugin_voice_mic_opened:
            try:
                session.send_mic_open_threadsafe()
            except BaseException as exc:  # noqa: BLE001 - never trap input
                self._logger.warning(
                    "plugin voice MIC_OPEN failed: error_type=%s",
                    type(exc).__name__,
                )
        self._plugin_voice_mic_opened = True
        return True

    def _end_plugin_voice_audio_locked(self, reason: str) -> None:
        """Close a plugin voice session that this app started."""

        if not self._plugin_voice_audio_active:
            return
        self._plugin_voice_audio_active = False
        self._plugin_voice_audio_stream = False
        self._voice_pcm_forwarding_enabled = False
        # 遙控器放開自己會停流，不用再補 MIC_CLOSE。
        self._plugin_voice_mic_opened = False
        bridge = vokie_bridge.active_bridge()
        if bridge is not None:
            bridge.send_audio_stop()
        if self._plugin_voice_mode_is_quick_note:
            self._plugin_voice_mode_is_quick_note = False
            self._hide_voice_level_capsule()
        self._logger.info("plugin voice audio stopped on %s", reason)

    def _watch_plugin_voice_input_box(self, bridge) -> None:
        """等 Vokie 真正接下会话（输入框弹出）时再收掉模式气泡。"""

        if self._plugin_voice_toast_bridge is bridge:
            return
        try:
            bridge.sessionAccepted.connect(self._on_plugin_voice_session_accepted)
            # 鏈路斷掉的話沒人來收常駐膠囊，這邊自己收。
            bridge.pluginDisconnected.connect(self._on_plugin_voice_link_lost)
        except BaseException as exc:  # noqa: BLE001 - the bubble is best effort
            self._logger.warning(
                "voice mode toast watch failed: error_type=%s",
                type(exc).__name__,
            )
            return
        self._plugin_voice_toast_bridge = bridge

    def _on_plugin_voice_session_accepted(self) -> None:
        """Vokie 接下会话：闪记的电平胶囊保持显示，其它模式照旧收气泡。"""

        if self._plugin_voice_mode_is_quick_note:
            return
        self._hide_voice_mode_toast()

    def _on_plugin_voice_link_lost(self) -> None:
        """插件链路断了：电平胶囊没人来收，这边自己收掉。"""

        self._plugin_voice_mode_is_quick_note = False
        self._hide_voice_level_capsule()
        self._hide_voice_mode_toast()

    def _hide_voice_mode_toast(self) -> None:
        """收起模式气泡，别压在插件自己的输入框上。"""

        try:
            self._voice_mode_toast_watch.cancel()
        except BaseException as exc:  # noqa: BLE001 - the bubble is best effort
            self._logger.warning(
                "voice mode toast watch stop failed: error_type=%s",
                type(exc).__name__,
            )
        try:
            self._voice_mode_toast.hide()
        except BaseException as exc:  # noqa: BLE001 - the bubble is best effort
            self._logger.warning(
                "voice mode toast hide failed: error_type=%s",
                type(exc).__name__,
            )

    def _voice_slot_is_plugin(self, slot: Optional[int]) -> bool:
        """Whether this voice key belongs to an external plugin (Vokie).

        Plugin rows carry their own host shortcut and capture audio themselves,
        so the only thing MoteDeck has to do for them is replay that shortcut.
        """

        if slot is None:
            return False
        entry = config.voice_key_config(self._config, slot)
        return bool(entry and str(entry.get("plugin") or "").strip())

    def _switch_voice_tsf_locked(self, voice_slot: Optional[int]) -> None:
        """切到這條語音鍵設定的輸入法。

        部分輸入法只有成為目前 TSF 才會響應語音快捷鍵，所以注入之前先把
        系統輸入法切過去。沒有設定時（含外掛程式語音鍵）什麼也不做；切換失敗
        只記紀錄檔，不影響語音按鍵本身。
        """

        profile = config.voice_key_tsf_profile(self._config, voice_slot)
        if not profile:
            return
        try:
            switched = tsf_input_windows.activate(profile)
        except BaseException as exc:  # noqa: BLE001 - never break the hotkey
            self._logger.warning(
                "tsf switch failed: slot=%s error_type=%s",
                voice_slot,
                type(exc).__name__,
            )
            return
        if switched:
            time.sleep(self._VOICE_TSF_SWITCH_SETTLE_SECONDS)

    def _plugin_voice_session_active(self) -> bool:
        """True while a press belongs to a plugin-owned voice key."""

        return self._voice_slot_is_plugin(
            self._extra_voice_slot_active
        ) or self._voice_slot_is_plugin(self._active_voice_slot())

    def _voice_input_source(self) -> str:
        return config.voice_input_source(self._config, self._active_voice_slot())

    def _uses_local_voice_microphone(self) -> bool:
        """模式2: the audio comes from a microphone plugged into this PC."""

        return self._voice_input_source() == config.VOICE_INPUT_SOURCE_LOCAL

    def _show_voice_mode_toast(self, slot: int) -> None:
        """Pop the mode bubble under the monitor the cursor is on."""

        theme = config.voice_cycle_toast_theme(self._config)
        if theme == config.VOICE_CYCLE_TOAST_OFF:
            return
        name = config.voice_key_name(self._config, slot)
        if not name:
            return
        if self._asr_slot_mode(slot) in {
            config.VOICE_KEY_PLUGIN_CLOUD_ASR,
            config.VOICE_KEY_PLUGIN_LOCAL_ASR,
        }:
            lang_badge = cloud_asr.output_script_badge(
                config.asr_output_script(self._config)
            )
            name = f"{name} · {lang_badge}"
        # 切換提示氣泡的字色跟隨這條語音鍵的徽章顏色；未設顏色時用主題預設。
        badge = config.voice_key_badge(self._config, slot)
        try:
            self._voice_mode_toast.show(
                name,
                theme,
                config.voice_cycle_toast_offset(self._config),
                text_color=str(badge.get("color") or ""),
            )
        except BaseException as exc:  # noqa: BLE001 - the bubble is best effort
            self._logger.warning(
                "voice mode toast failed: error_type=%s",
                type(exc).__name__,
            )
            return
        # 第三方輸入法彈出面板時會冒出新視窗，看到了就提前收掉提示氣泡。
        try:
            self._voice_mode_toast_watch.watch(self._hide_voice_mode_toast)
        except BaseException as exc:  # noqa: BLE001 - the bubble is best effort
            self._logger.warning(
                "voice mode toast watch failed: error_type=%s",
                type(exc).__name__,
            )

    def _voice_level_capsule_label(self) -> str:
        """Build the compact output-language badge shown inside the recording bubble."""

        toggle_hint = (
            i18n.t("长语音模式 · 再按一下结束")
            if config.long_speech_toggle_mode(self._config)
            else ""
        )
        asr_mode = getattr(self, "_asr_mode", "") or self._asr_slot_mode(
            getattr(self, "_asr_slot", None)
        )
        if asr_mode not in {
            config.VOICE_KEY_PLUGIN_CLOUD_ASR,
            config.VOICE_KEY_PLUGIN_LOCAL_ASR,
        }:
            return toggle_hint
        lang_badge = cloud_asr.output_script_badge(
            config.asr_output_script(self._config)
        )
        if getattr(self, "_asr_edit_target_text", ""):
            base = f"{i18n.t('修正')}·{lang_badge}"
        else:
            base = lang_badge
        if toggle_hint:
            return f"{base} · {toggle_hint}" if base else toggle_hint
        return base

    def _active_remote_manufacturer_cached(self, profile: str) -> str:
        """Read cached BLE DIS manufacturer (launching a one-time background probe if unknown)."""

        from . import custom_remote_tester

        config_root = getattr(self, "_config_root", None)
        cached = custom_remote_tester.load_cached_remote_dis_info(config_root)
        mfr = str(cached.get("manufacturer") or "").strip()
        if mfr:
            return mfr
        if not getattr(self, "_remote_dis_probe_started", False):
            self._remote_dis_probe_started = True

            def _probe() -> None:
                try:
                    info = custom_remote_tester.read_active_remote_dis_info(profile)
                    if info:
                        custom_remote_tester.save_cached_remote_dis_info(
                            config_root, info
                        )
                except Exception:  # noqa: BLE001 - best effort UI display hint
                    pass

            threading.Thread(
                target=_probe, name="hibiki-voice-dis-hint", daemon=True
            ).start()
        return ""

    def _voice_countdown_seconds(self) -> float:
        """依遙控器型號、製造商與語音輸入模式回傳角落倒數讀秒計時器的總秒數。

        無硬體秒數限制的遙控器（小米遙控器 2 / 2 Pro、本機麥克風，或非原廠製造商的
        相容遙控器於短語音按住模式）回傳 0.0，介面不顯示倒數圓環。
        """

        from . import custom_remote_tester, remote_selection

        uses_local_mic = False
        try:
            uses_local_mic = bool(self._uses_local_voice_microphone())
        except Exception:  # noqa: BLE001 - best effort
            uses_local_mic = False
        if uses_local_mic:
            return 0.0

        # 各型號原廠遙控器的按住說話硬體單段秒數上限（None 表示無硬體秒數限制，不顯示倒數）。
        remote_hold_limits = {
            remote_selection.CHROMECAST_PROFILE: 15.0,
            remote_selection.RC003_PROFILE: None,
            remote_selection.RC001_PROFILE: None,
        }
        profile = ""
        try:
            profile = remote_selection.active_profile(self._config)
        except Exception:  # noqa: BLE001 - best effort
            profile = ""
        if not profile and getattr(self, "_chromecast_real", False):
            profile = remote_selection.CHROMECAST_PROFILE

        hold_limit = remote_hold_limits.get(profile)
        if hold_limit is None:
            return 0.0

        if config.long_speech_toggle_mode(self._config):
            try:
                limit = float(
                    self._config.get("remote_recording_limit_seconds", 120)
                )
            except (TypeError, ValueError):
                limit = 120.0
            return limit if limit > 0.0 else 0.0

        # 短語音（按住說話）模式：製造商非原廠（如非 Google 的副廠相容控）無 15 秒限制，不顯示倒數圓環。
        manufacturer = self._active_remote_manufacturer_cached(profile)
        if manufacturer and not custom_remote_tester.is_oem_manufacturer(
            profile, manufacturer
        ):
            return 0.0

        return float(hold_limit)

    def _show_voice_level_capsule(self) -> None:
        """長按語音鍵：在和模式氣泡同一位置彈出含輸出語種標籤的音量膠囊與角落倒數圓環。"""

        theme = config.voice_cycle_toast_theme(self._config)
        if theme == config.VOICE_CYCLE_TOAST_OFF:
            theme = config.VOICE_CYCLE_TOAST_DARK
        label = self._voice_level_capsule_label()
        countdown_seconds = self._voice_countdown_seconds()
        try:
            shown = self._voice_mode_toast.show_level(
                theme,
                config.voice_cycle_toast_offset(self._config),
                label=label,
                countdown_seconds=countdown_seconds,
            )
        except TypeError:
            # 測試替身若只接受較少參數，優雅降級。
            try:
                shown = self._voice_mode_toast.show_level(
                    theme,
                    config.voice_cycle_toast_offset(self._config),
                    label=label,
                )
            except TypeError:
                shown = self._voice_mode_toast.show_level(
                    theme, config.voice_cycle_toast_offset(self._config)
                )
        except BaseException as exc:  # noqa: BLE001 - the capsule is best effort
            self._logger.warning(
                "voice level capsule failed: error_type=%s",
                type(exc).__name__,
            )

    def _hide_voice_level_capsule(self) -> None:
        try:
            self._voice_mode_toast.hide_level()
        except BaseException as exc:  # noqa: BLE001 - the capsule is best effort
            self._logger.warning(
                "voice level capsule hide failed: error_type=%s",
                type(exc).__name__,
            )

    def _start_local_voice_capture_locked(self) -> bool:
        """模式2：工作階段開始時開啟本機麥克風。

        本機麥克風是常開的，所以短按鎖存期間音訊不會斷——這正是模式1
        拿不到的東西。
        """

        if not self._uses_local_voice_microphone():
            return False
        existing = self._local_voice_capture
        if existing is not None and getattr(existing, "running", False):
            return True
        device = config.voice_local_input_device(
            self._config, self._active_voice_slot()
        )
        if not device:
            self._logger.warning(
                "local voice microphone not started: no recording device selected"
            )
            self._set_runtime_voice_result(
                bridge_runtime_status.VOICE_RUNTIME_OUTPUT_OPEN_FAILED
            )
            return False
        capture = local_microphone_windows.LocalMicrophoneCapture(
            device_name=device,
            on_frame=self._on_pcm_frame,
            logger=self._logger,
        )
        if not capture.start():
            self._local_voice_capture = None
            self._set_runtime_voice_result(
                bridge_runtime_status.VOICE_RUNTIME_OUTPUT_OPEN_FAILED
            )
            return False
        self._local_voice_capture = capture
        return True

    def _stop_local_voice_capture_locked(self) -> None:
        capture = self._local_voice_capture
        self._local_voice_capture = None
        if capture is None:
            return
        try:
            capture.stop()
        except BaseException as exc:  # noqa: BLE001 - 關閉失敗不再重試
            self._logger.warning(
                "local voice microphone stop failed: error_type=%s",
                type(exc).__name__,
            )

    def _ensure_voice_diagnostic_attempt(
        self,
        *,
        effective_hotkey_tokens: Optional[Tuple[str, ...]] = None,
    ) -> None:
        if self._voice_attempt_id is not None:
            return
        self._voice_shortcut.ui_confirmation = "unknown"
        self._voice_text_observation = "unknown"
        if not self._diagnostic_trace.enabled:
            # Preserve the active-attempt sentinel without collecting diagnostics.
            self._voice_attempt_id = ""
            return
        backend = _VOICE_HOTKEY_BACKEND_MARKED
        tokens = effective_hotkey_tokens or self._voice_shortcut.recorded_tokens()
        shortcut_mode = "hold"
        physicalizer_generation = -1
        physicalizer_installation_epoch = -1
        physicalizer_observed_generation = -1
        physicalizer_observed_installation_epoch = -1
        physicalizer_binding = "not_required"
        physicalizer_observation = "not_required"
        try:
            uses_right_alt = (
                win32_keys.VK_CODES["ralt"]
                in win32_keys.resolve_vk_codes(tokens)
            )
        except win32_keys.UnknownKeyTokenError:
            uses_right_alt = False
        if uses_right_alt and backend in {_VOICE_HOTKEY_BACKEND_MARKED}:
            with self._voice_key_physicalizer_lifecycle_lock:
                physicalizer = self._voice_key_physicalizer
                if physicalizer is not None:
                    physicalizer_observed_generation = int(
                        getattr(physicalizer, "tracker_generation", -1)
                    )
                    physicalizer_observed_installation_epoch = int(
                        getattr(physicalizer, "installation_epoch", -1)
                    )
                    physicalizer_binding = "observed"
                    physicalizer_observation = (
                        "accepting"
                        if bool(getattr(physicalizer, "accepts_new_down", True))
                        else "degraded"
                    )
                else:
                    physicalizer_binding = "unbound"
                    physicalizer_observation = "missing"
        self._voice_attempt_id = self._diagnostic_trace.begin_attempt(
            self._diagnostic_trace.current_gesture("mic"),
            provider="recorded_hotkey",
        )
        self._diagnostic_trace.emit(
            "voice_attempt_context",
            **self._diagnostic_trace.current_context(),
            backend=str(backend),
            provider_shortcut_mode=shortcut_mode,
            hotkey_tokens=list(tokens),
            physicalizer_binding=physicalizer_binding,
            physicalizer_generation=physicalizer_generation,
            physicalizer_installation_epoch=physicalizer_installation_epoch,
            physicalizer_observation=physicalizer_observation,
            physicalizer_observed_generation=physicalizer_observed_generation,
            physicalizer_observed_installation_epoch=(
                physicalizer_observed_installation_epoch
            ),
            **diagnostic_trace.foreground_context(),
        )

    def _finish_voice_diagnostic_attempt(
        self, result: str, **fields: object
    ) -> None:
        payload = {
            "host_ui": getattr(self._voice_shortcut, "ui_confirmation", "") or "unknown",
            "text_state": self._voice_text_observation or "unknown",
        }
        payload.update(fields)
        self._diagnostic_trace.end_attempt(
            self._voice_attempt_id,
            str(result),
            **payload,
        )
        self._voice_attempt_id = None

    def _handle_mic_button_pressed(
        self,
        *,
        send_device_open: bool = True,
        voice_slot: Optional[int] = None,
    ) -> bool:
        """Resolve and open the user-selected output endpoint FIRST; only
        send the hotkey if that succeeds, and only send MIC_OPEN if the
        hotkey itself fully delivered. This is the fail-closed ordering
        XRBM-014 review RETRY P1 #3 (endpoint) and review round 2 P1 #6
        (hotkey) both require: a device streaming audio into Windows
        without the configured hotkey having actually engaged voice typing
        is exactly the "opens after host-trigger failure" defect - so
        failure at either step suppresses MIC_OPEN, not just a missing
        endpoint.

        ``voice_slot`` names the hold-to-talk slot this press belongs to;
        the physical microphone resolves it from its own binding when the
        caller (an extra voice key) does not supply one.
        """

        edit_pending = False
        if voice_slot is None:
            if self._voice_cycle_enabled():
                # 短按切換模式：麥克風鍵跟着循環游標走，而不是它自己綁的那一條。
                voice_slot = self._active_voice_slot()
            else:
                voice_slot = key_mapping.voice_slot_for_action(
                    self._primary_button_action("mic")
                )
            edit_slot = self._peek_voice_edit_slot_locked(voice_slot)
            if edit_slot is not None:
                voice_slot = edit_slot
                edit_pending = True

        if self._voice_slot_is_plugin(voice_slot):
            # 外掛程式模式（Vokie）：外掛程式已連線時長按會把遙控器的 PCM 直接推給
            # 它；外掛程式沒連上時退回只重放它的那條快捷鍵。兩種都不開虛擬音效卡。
            if self._openmexia_asr_ready(voice_slot):
                # OpenMexia 的語音鍵：錄音攢到放開，送百度辨識，文字交給
                # OpenMexia 執行，不走外掛程式工作階段。
                self._drop_voice_delayed_press_locked()
                self._force_release_plugin_voice_tokens_locked(
                    "openmexia asr press superseded"
                )
                self._plugin_voice_started_this_press = False
                return self._arm_openmexia_asr_locked(
                    voice_slot, edit_pending=edit_pending
                )
            self._drop_voice_delayed_press_locked()
            self._voice_pcm_forwarding_enabled = False
            if self._voice_shortcut.pending_tokens is not None:
                if not self._voice_shortcut.release_pending():
                    self._voice_shortcut.pending_tokens = None
            self._force_release_plugin_voice_tokens_locked(
                "plugin voice press superseded"
            )
            # 短按只切換模式，絕不驚動 Vokie：按下先開麥克風、把 PCM 緩起來，
            # 按滿長按閾值才開外掛程式工作階段並把緩衝補發過去。
            self._plugin_voice_started_this_press = False
            self._arm_plugin_voice_capture_locked(voice_slot)
            if not self._schedule_plugin_voice_hold_locked(voice_slot):
                self._set_runtime_voice_result(
                    bridge_runtime_status.VOICE_RUNTIME_HOST_START_FAILED
                )
                return False
            self._logger.info(
                "plugin voice key armed for long press: slot=%s", voice_slot
            )
            return True

        # 外掛程式那次按壓如果沒收乾淨（外掛程式中途中斷連線、放開事件丟了），
        # 殘留的工作階段會繼續吞普通語音，「這次跟 Vokie 說過話」的標記也會
        # 一直留着，讓短按切換永遠被跳過。沒有真正在進行的外掛程式按壓時，
        # 普通按下從這裡把外掛程式狀態清乾淨再繼續。
        bridge = vokie_bridge.active_bridge()
        plugin_press_pending = bool(
            bridge is not None
            and bridge.connected()
            and (
                self._plugin_voice_press_token is not None
                or self._plugin_voice_capture_pending
                or self._plugin_voice_audio_active
                or self._plugin_voice_injected_tokens is not None
            )
        )
        if not plugin_press_pending:
            self._force_release_plugin_voice_tokens_locked(
                "plugin state cleared before normal press"
            )
            self._plugin_voice_started_this_press = False

        # 用戶又按下了麥克風：還沒落地的延遲按下讓位給這次真實按下。
        self._drop_voice_delayed_press_locked()

        self._ensure_voice_diagnostic_attempt()
        if not self._accept_input_events or not self._accept_ble_events:
            self._voice_pcm_forwarding_enabled = False
            self._finish_voice_diagnostic_attempt(
                "failed_before_send", reason="input_unavailable"
            )
            return False

        if self._ble_session is None:
            self._voice_pcm_forwarding_enabled = False
            self._logger.info("voice ignored: BLE voice session is not connected")
            self._finish_voice_diagnostic_attempt(
                "failed_before_send", reason="ble_unavailable"
            )
            return False

        if self._voice_shortcut.pending_tokens is not None:
            if not self._voice_shortcut.release_pending():
                self._voice_pcm_forwarding_enabled = False
                self._set_runtime_voice_result(
                    bridge_runtime_status.VOICE_RUNTIME_HOST_STOP_FAILED
                )
                self._logger.info(
                    "voice failing closed: an earlier hotkey release is still pending"
                )
                self._finish_voice_diagnostic_attempt(
                    "failed_before_send", reason="previous_release_pending"
                )
                return False
            self._voice_shortcut.pending_tokens = None

        if not self._voice_audio.open():
            self._voice_pcm_forwarding_enabled = False
            self._set_runtime_voice_result(
                bridge_runtime_status.VOICE_RUNTIME_OUTPUT_OPEN_FAILED
            )
            self._logger.info(
                "voice failing closed: no usable output endpoint; hotkey/MIC_OPEN suppressed"
            )
            self._finish_voice_diagnostic_attempt(
                "failed_before_send", reason="output_open_failed"
            )
            return False

        self._capture_voice_focus_before()
        action = self._voice_shortcut.controller.on_mic_button_pressed()
        press_delayed = False
        if self._voice_shortcut_press_delay_enabled(voice_slot):
            # 短按開關開啟：這一次按鍵推遲下發，並且只發這一次。
            press_delayed = self._arm_voice_shortcut_press_delay_locked(
                action, voice_slot
            )
        action_delivered = True
        if not press_delayed:
            self._switch_voice_tsf_locked(voice_slot)
            action_delivered = self._voice_shortcut.apply(
                action,
                voice_slot=voice_slot,
                inject_mode=self._voice_slot_inject_mode(voice_slot),
                toggle_mode=config.voice_key_toggle_mode(self._config, voice_slot),
            )
        if not action_delivered:
            self._voice_focus_before = None
            self._voice_focus_provider = ""
            self._voice_focus_submit_method = ""
            self._voice_pcm_forwarding_enabled = False
            self._set_runtime_voice_result(
                bridge_runtime_status.VOICE_RUNTIME_HOST_START_FAILED
            )
            # Nothing physically landed (win32_input.py's own batching already
            # rolled back any partial key-down), so clear the logical hold
            # without attempting a second delivery.
            self._voice_shortcut.controller.cancel_pending()
            self._logger.info(
                "voice failing closed: host hotkey delivery failed; device command suppressed"
            )
            self._finish_voice_diagnostic_attempt(
                "failed_after_send", reason="hotkey_delivery_failed"
            )
            return False

        self._voice_pcm_forwarding_enabled = True
        if not press_delayed:
            self._diagnostic_trace.emit(
                "hotkey_sent",
                **self._diagnostic_trace.current_context(),
                backend=_VOICE_HOTKEY_BACKEND_MARKED,
            )
        self._set_runtime_voice_result(bridge_runtime_status.VOICE_RUNTIME_ACTIVE)
        self._set_runtime_voice_active(True)
        if not self._arm_voice_hold_watchdog_locked():
            self._force_voice_hold_release_locked(
                "voice hold safety timer unavailable"
            )
            return False
        if self._uses_local_voice_microphone():
            # 模式2：聲音來自插在這台電腦上的麥克風，遙控器那條流不需要
            # 開，也不該被轉發（否則兩路聲音會疊在一起）。
            if not self._start_local_voice_capture_locked():
                self._logger.info(
                    "voice failing closed: local microphone unavailable"
                )
                self._force_voice_hold_release_locked(
                    "local voice microphone unavailable"
                )
                return False
        elif send_device_open and self._ble_session is not None:
            self._ble_session.send_mic_open_threadsafe()
        return True

    def _abort_voice_audio_start_locked(self, reason: str) -> None:
        self._voice_audio_stream_active = False
        self._voice_audio_stop_processed = True
        self._voice_audio_start_fallback_pending = False
        self._voice_raw_input_trigger_pending = False
        self._voice_pcm_forwarding_enabled = False
        self._set_runtime_voice_active(False)
        flush_result = self._voice_audio.flush(reason)
        if flush_result.error is not None:
            self._logger.error(
                "voice audio start rollback flush failed: %s",
                flush_result.error,
            )
        if self._voice_mic_gesture_active:
            self._voice_mic_gesture_audio_started = False
            self._voice_mic_gesture_audio_stopped = True
            if not self._voice_mic_gesture_sources_down:
                self._finish_voice_mic_gesture()

    def _capture_voice_focus_before(self) -> None:
        self._voice_focus_provider = "recorded_hotkey"
        self._voice_focus_submit_method = "hotkey_hold"
        snapshot = voice_interaction_diagnostics_windows.capture_focus_snapshot()
        self._voice_focus_before = snapshot
        self._diagnostic_trace.emit(
            "voice_focus_snapshot",
            **self._diagnostic_trace.current_context(),
            phase="before",
            provider=self._voice_focus_provider,
            submit_method=self._voice_focus_submit_method,
            supported=bool(snapshot.supported),
            foreground_pid=int(snapshot.foreground_pid),
            foreground_class=snapshot.foreground_class or "unknown",
            focus_handle=int(snapshot.focus_handle),
            focus_class=snapshot.focus_class or "unknown",
            text_length=(
                int(snapshot.text_length)
                if snapshot.text_length is not None
                else -1
            ),
            diagnostic=snapshot.error or "captured",
            voice_ui="unknown",
            foreground_executable=snapshot.foreground_executable,
            process_query_status=snapshot.process_query_status,
            foreground_thread_id=snapshot.foreground_thread_id,
            foreground_handle=snapshot.foreground_handle,
            foreground_stable=snapshot.foreground_stable,
            keyboard_layout=snapshot.keyboard_layout,
        )
        self._logger.info(
            "voice interaction start: provider=%s method=%s foreground_pid=%s "
            "foreground_class=%s focus_class=%s text_length=%s diagnostic=%s program=%s keyboard_layout=%s",
            self._voice_focus_provider,
            self._voice_focus_submit_method,
            snapshot.foreground_pid,
            snapshot.foreground_class or "unknown",
            snapshot.focus_class or "unknown",
            snapshot.text_length if snapshot.text_length is not None else "unavailable",
            snapshot.error or "captured",
            snapshot.foreground_executable or "unknown",
            snapshot.keyboard_layout,
        )

    def _log_voice_submission_observation(self):
        before = self._voice_focus_before
        if before is None:
            return None
        after = voice_interaction_diagnostics_windows.capture_focus_snapshot()
        observation = voice_interaction_diagnostics_windows.compare_submission(
            before,
            after,
        )
        self._voice_text_observation = str(observation.text_state)
        self._diagnostic_trace.emit(
            "voice_submission_observation",
            **self._diagnostic_trace.current_context(),
            provider=self._voice_focus_provider or "unknown",
            submit_method=self._voice_focus_submit_method or "unknown",
            supported=bool(after.supported),
            foreground_pid=int(after.foreground_pid),
            foreground_class=after.foreground_class or "unknown",
            focus_handle=int(after.focus_handle),
            focus_class=after.focus_class or "unknown",
            text_length=(
                int(after.text_length) if after.text_length is not None else -1
            ),
            focus_state=str(observation.focus_state),
            text_state=str(observation.text_state),
            text_delta=(
                int(observation.text_delta)
                if observation.text_delta is not None
                else -1
            ),
            diagnostic=after.error or "captured",
            voice_ui=getattr(self._voice_shortcut, "ui_confirmation", "") or "unknown",
            foreground_executable=after.foreground_executable,
            process_query_status=after.process_query_status,
            foreground_thread_id=after.foreground_thread_id,
            foreground_handle=after.foreground_handle,
            foreground_stable=after.foreground_stable,
            keyboard_layout=after.keyboard_layout,
            keyboard_layout_change=(
                "changed" if before.keyboard_layout != after.keyboard_layout else "same"
            ) if before.keyboard_layout and after.keyboard_layout and before.foreground_stable and after.foreground_stable else "unknown",
        )
        self._logger.info(
            "voice interaction result: provider=%s method=%s focus=%s "
            "text_length=%s delta=%s; host control completion alone does not prove "
            "text insertion",
            self._voice_focus_provider or "unknown",
            self._voice_focus_submit_method or "unknown",
            observation.focus_state,
            observation.text_state,
            (
                observation.text_delta
                if observation.text_delta is not None
                else "unavailable"
            ),
        )
        self._voice_focus_before = None
        self._voice_focus_provider = ""
        self._voice_focus_submit_method = ""
        return observation

    def _on_pcm_frame(
        self,
        samples,
        *,
        _ble_generation: Optional[int] = None,
        _arrival_sequence: Optional[int] = None,
    ) -> None:
        """Queue one immutable PCM frame without blocking the BLE worker."""

        with self._voice_shortcut.lock:
            if self._asr_active or self._asr_capture_armed:
                # OpenMexia 語音辨識：先按原樣收流，放開後整段送辨識。
                self._handle_asr_frame_locked(samples, _ble_generation)
                return
            if self._plugin_voice_audio_active:
                # 外掛程式工作階段：遙控器的 PCM 直接經本機迴路橋交給 Vokie 的外掛程式，
                # 不碰虛擬音效卡。
                if (
                    not self._accepts_ble_callback(_ble_generation)
                    or not self._voice_pcm_forwarding_enabled
                ):
                    return
                bridge = vokie_bridge.active_bridge()
                if bridge is None:
                    self._voice_pcm_forwarding_enabled = False
                    return
                frame = self._apply_voice_gain(
                    samples,
                    self._frame_gain_locked(self._plugin_voice_press_slot, samples),
                )
                if self._plugin_voice_mode_is_quick_note:
                    # 閃記沒有 Vokie 自己的提示，波形直接畫在這邊的音量膠囊上。
                    self._update_asr_level_locked(frame)
                if not bridge.send_audio(array.array("h", frame).tobytes()):
                    self._voice_pcm_forwarding_enabled = False
                return
            if self._plugin_voice_capture_pending:
                # 還沒說話：先把 PCM 攢着，不驚動 Vokie。
                self._handle_plugin_voice_capture_frame_locked(
                    samples, _ble_generation
                )
                return
            sink = self._voice_audio.sink
            if (
                sink is None
                or not self._accepts_ble_callback(_ble_generation)
                or not self._voice_pcm_forwarding_enabled
            ):
                return
            if self._uses_local_voice_microphone() and _ble_generation is not None:
                # 模式2 的聲音只來自本機麥克風。遙控器如果因為麥克風鍵被按住
                # 也在送音訊，一律丟掉，避免兩路聲音疊在一起。
                return
            if not self._voice_audio.ensure_writer(sink):
                self._voice_pcm_forwarding_enabled = False
                return
            writer = self._voice_audio.writer
            scaled = self._apply_voice_gain(
                samples,
                self._frame_gain_locked(self._active_voice_slot(), samples),
            )
            if writer is None or not writer.submit(scaled):
                self._voice_pcm_forwarding_enabled = False
