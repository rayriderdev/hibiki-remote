"""Runtime status publishing and bridge status diagnostics methods of RC003App, mechanically split from app.py's RC003App class body (verbatim bodies, zero behavior change); RC003App inherits this mixin."""

from __future__ import annotations

from typing import Optional
from . import __version__
import asyncio
from . import bridge_runtime_status
from . import config
from . import element_navigation_runtime
import os
import sys
from . import remote_selection
import time
from . import voice_playback_session_windows
from typing import Optional
from .app_constants import (
    _RUNTIME_STATUS_HEARTBEAT_SECONDS,
)


class RuntimeStatusMixin:
    """Runtime status publishing and bridge status diagnostics methods of RC003App."""


    def _current_voice_runtime_state(self):
        with self._runtime_status_lock:
            return self._runtime_voice_state

    def _on_voice_audio_first_frame(self):
        with self._runtime_status_lock:
            voice_active = self._runtime_voice_active
        if voice_active:
            self._set_runtime_voice_result(bridge_runtime_status.VOICE_RUNTIME_RECEIVING_AUDIO)

    def _apply_power_saving_policy(self, *, release: bool = False) -> None:
        """Apply active power-saving profile (Windows sleep inhibition & retry backoff)."""

        mode = config.power_saving_mode(self._config)
        profile = config.power_saving_profile(mode)
        if hasattr(self, "_supervisor") and self._supervisor is not None:
            self._supervisor._retry_delay = float(profile["ble_retry_delay"])
            self._supervisor._max_retry_delay = float(profile["ble_max_retry_delay"])
            self._supervisor._next_retry_delay = min(
                self._supervisor._next_retry_delay,
                self._supervisor._max_retry_delay,
            )
        if sys.platform == "win32":
            try:
                import ctypes

                ES_CONTINUOUS = 0x80000000
                ES_SYSTEM_REQUIRED = 0x00000001
                flags = (
                    ES_CONTINUOUS
                    if release or not profile["prevent_system_sleep"]
                    else (ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
                )
                ctypes.windll.kernel32.SetThreadExecutionState(flags)
            except Exception:  # noqa: BLE001 - best-effort OS hint
                pass

    async def run_forever(self) -> None:
        # 啟動時讓麥克風鍵警告對齊目前生效的對應：綁着普通動作就直接置上，
        # 不必等第一次按鍵事件；綁着語音鍵則保持乾淨。
        self._publish_voice_mic_blocked_from_mapping()
        self._apply_power_saving_policy()
        # 啟動即上報目前語音鍵槽位：設定端系統匣徽章剛連上就有"目前模式"
        # 可顯示，不用等第一次切換；取值口徑與按鍵切換一致。
        self._set_runtime_voice_active_slot(self._active_voice_slot())
        heartbeat = self._event_loop.create_task(
            self._runtime_status_heartbeat()
        )
        try:
            if self._chromecast_real:
                self._chromecast_runtime = self._create_chromecast_runtime()
                # 軟體方案（按前景應用程式/切換快捷鍵覆蓋對應）在Google TV 遙控器鏈路
                # 同樣要生效；chromecast_runtime 自己不管 preset，循環必須在
                # 這裡啟動，否則切到該機型後永遠只用全域對應。
                self._start_preset_switching()
                await self._chromecast_runtime.run()
                return
            self._start_input_channels()
            self._start_preset_switching()
            await self._supervisor.run_forever()
        finally:
            try:
                self._apply_power_saving_policy(release=True)
                await self._stop_preset_switching()
                if not self._chromecast_real:
                    self._stop_input_channels()
                self._voice_mode_toast_watch.stop()
                self._voice_mode_toast.stop()
            finally:
                element_navigation_runtime.clear_diagnostic_trace(self._diagnostic_trace)
                self._diagnostic_trace.close()
                heartbeat.cancel()
                await asyncio.gather(heartbeat, return_exceptions=True)

    async def stop(self) -> None:
        if self._chromecast_real:
            if self._chromecast_runtime is not None:
                await self._chromecast_runtime.stop()
            return
        await self._supervisor.stop()

    def request_connection_retry_now(self) -> None:
        if self._chromecast_real:
            # The Chromecast receiver owns its own retry/stop cycle.
            return
        self._logger.info("manual reconnect requested; waking retry backoff")
        self._supervisor.request_retry_now()

    async def _runtime_status_heartbeat(self) -> None:
        while True:
            self._publish_runtime_status()
            await asyncio.sleep(_RUNTIME_STATUS_HEARTBEAT_SECONDS)

    def _publish_runtime_status(
        self,
        state: Optional[bridge_runtime_status.BridgeConnectionState] = None,
    ) -> None:
        with self._runtime_status_lock:
            if state is not None:
                self._runtime_connection_state = state
            if (
                self._runtime_connection_state
                is not bridge_runtime_status.BridgeConnectionState.CONNECTED
            ):
                self._runtime_battery_level = None
                self._runtime_remote_model = ""
            try:
                bridge_runtime_status.publish_status(
                    self._config_root,
                    self._runtime_connection_state,
                    identity=self._runtime_identity,
                    raw_input_state=self._runtime_raw_input_state,
                    hid_tap_state=self._runtime_hid_tap_state,
                    voice_key_physicalizer_state=(
                        self._runtime_voice_key_physicalizer_state
                    ),
                    last_button_at=self._runtime_last_button_at,
                    last_button_source=self._runtime_last_button_source,
                    voice_active=self._runtime_voice_active,
                    voice_active_slot=self._runtime_voice_active_slot,
                    voice_runtime_state=self._runtime_voice_state,
                    voice_runtime_provider=self._runtime_voice_provider,
                    voice_runtime_updated_at=self._runtime_voice_updated_at,
                    voice_mic_blocked_reason=self._runtime_voice_mic_blocked,
                    battery_level=self._runtime_battery_level,
                    remote_model=self._runtime_remote_model,
                )
            except (OSError, ValueError):
                self._logger.exception(
                    "bridge runtime status update failed: state=%s",
                    self._runtime_connection_state.value,
                )

    def _set_runtime_input_state(
        self,
        *,
        raw_input_state: Optional[str] = None,
        hid_tap_state: Optional[str] = None,
        voice_key_physicalizer_state: Optional[str] = None,
    ) -> None:
        with self._runtime_status_lock:
            if raw_input_state is not None:
                self._runtime_raw_input_state = str(raw_input_state)
            if hid_tap_state is not None:
                self._runtime_hid_tap_state = str(hid_tap_state)
            if voice_key_physicalizer_state is not None:
                self._runtime_voice_key_physicalizer_state = str(
                    voice_key_physicalizer_state
                )
        self._publish_runtime_status()

    def _set_runtime_voice_active(self, active: bool) -> None:
        active = bool(active)
        with self._runtime_status_lock:
            if active == self._runtime_voice_active:
                return
            self._runtime_voice_active = active
        self._publish_runtime_status()

    def _set_runtime_voice_active_slot(self, slot: object) -> None:
        """记录当前生效的语音键槽位，供设置端托盘徽章跟随。"""

        try:
            resolved = int(slot)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            resolved = -1
        with self._runtime_status_lock:
            if resolved == self._runtime_voice_active_slot:
                return
            self._runtime_voice_active_slot = resolved
        self._publish_runtime_status()
        # 處理程式內橋接：槽位一變就直推設定端，系統匣徽章切換不再等輪詢。
        bridge_runtime_status.notify_voice_active_slot_changed(resolved)

    def _set_runtime_voice_mic_blocked(self, reason: str) -> None:
        """Publish why unsolicited physical-mic audio is being dropped.

        An empty reason means the physical mic button is (or resolves to) a
        voice action, so audio flows normally. This mirrors the runtime
        status plumbing so the settings UI can surface the block instead of
        leaving the drop visible only in the log file.
        """
        reason = str(reason)
        with self._runtime_status_lock:
            if reason == self._runtime_voice_mic_blocked:
                return
            self._runtime_voice_mic_blocked = reason
        self._publish_runtime_status()

    def _publish_voice_mic_blocked_from_mapping(self) -> None:
        """讓麥克風鍵警告跟隨目前生效的對應，而不是只等音訊事件置位。

        對應每次變化（儲存重載、應用程式條覆蓋/恢復、啟動）都會呼叫這裡：
        麥克風鍵此刻解析成語音動作就清掉警告，綁成普通動作就置上——判定
        與 AudioStarted 仲裁點完全一致（_is_voice_primary_button）。
        """

        self._set_runtime_voice_mic_blocked(
            "" if self._is_voice_primary_button("mic") else "mic_ordinary_mapping"
        )

    def _set_runtime_battery_level(self, level: Optional[int]) -> None:
        resolved = None if level is None else int(level)
        if resolved is not None and not 0 <= resolved <= 100:
            return
        with self._runtime_status_lock:
            if (
                self._runtime_connection_state
                is not bridge_runtime_status.BridgeConnectionState.CONNECTED
            ):
                return
            if resolved == self._runtime_battery_level:
                return
            self._runtime_battery_level = resolved
        self._publish_runtime_status()

    def _set_runtime_voice_result(
        self,
        state: str,
        *,
        provider: Optional[str] = None,
    ) -> None:
        # RC003 no longer selects an input method: the recorded shortcut is the
        # only thing replayed, so there is no provider identity to publish.
        resolved_provider = str(provider) if provider else ""
        with self._runtime_status_lock:
            previous_state = getattr(self, '_runtime_voice_state', 'not_tested')
            previous_provider = getattr(self, '_runtime_voice_provider', '')
            self._runtime_voice_state = str(state)
            self._runtime_voice_provider = str(resolved_provider)
            self._runtime_voice_updated_at = time.time()
        self._publish_runtime_status()
        trace = getattr(self, '_diagnostic_trace', None)
        if ((previous_state, previous_provider) != (str(state), str(resolved_provider))
                and state in {bridge_runtime_status.VOICE_RUNTIME_HOST_START_FAILED,
                              bridge_runtime_status.VOICE_RUNTIME_HOST_STOP_FAILED,
                              bridge_runtime_status.VOICE_RUNTIME_OUTPUT_OPEN_FAILED}):
            self._logger.warning("Voice runtime failed: state=%s provider=%s", state, resolved_provider,
                                 extra={"failure_key": f"voice:{resolved_provider}:{state}"})
        if (state == bridge_runtime_status.VOICE_RUNTIME_HOST_UNCONFIRMED
                and (previous_state, previous_provider) != (str(state), str(resolved_provider))):
            self._logger.info("Voice runtime unconfirmed: state=%s provider=%s; audio received, host capture unknown",
                              state, resolved_provider)
        if trace is not None and (previous_state, previous_provider) != (str(state), str(resolved_provider)):
            try:
                trace.emit('voice_runtime_state', state=str(state), previous_state=previous_state,
                           provider=str(resolved_provider), **trace.current_context())
            except Exception:
                pass  # Diagnostic failures must never change voice state or cleanup.

    def _prepare_wetype_playback_mute_guard(self):
        sink = self._voice_audio.sink
        if sink is None or not getattr(sink, "ready", False):
            return None
        name = getattr(sink, "endpoint_name", "")
        if not isinstance(name, str) or not name:
            return None
        return voice_playback_session_windows.prepare_playback_mute_guard(name)

    def _record_runtime_button(self, event_source: str) -> None:
        now_wall = time.time()
        now_monotonic = time.monotonic()
        with self._runtime_status_lock:
            self._runtime_last_button_at = now_wall
            self._runtime_last_button_source = str(event_source)
            if now_monotonic - self._runtime_last_button_publish_monotonic < 0.5:
                return
            self._runtime_last_button_publish_monotonic = now_monotonic
        self._publish_runtime_status()

    def clear_runtime_status(self) -> None:
        try:
            bridge_runtime_status.clear_status(
                self._config_root,
                pid=os.getpid(),
            )
        except OSError:
            self._logger.exception("bridge runtime status cleanup failed")

    def _record_device_diagnostic_context(self) -> None:
        selected = remote_selection.normalize(self._config.get(remote_selection.KEY))
        self._diagnostic_trace.emit(
            "device_context", app_version=__version__,
            selected_ref=selected["active"][:12],
            registered=[{"device_ref": row["key"][:12], "profile": row["profile"]}
                        for row in selected["devices"]],
        )
