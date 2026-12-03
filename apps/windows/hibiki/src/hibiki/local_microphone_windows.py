"""模式2：把本機麥克風當成語音輸入源。

模式1 用遙控器自帶的麥克風，而那只遙控器只在麥克風鍵被按住時才送音訊，
所以"按一下開始、再按一下結束"在那條路上永遠拿不到聲音。模式2 把輸入源
換成插在這台電腦上的錄音裝置：本機麥克風本來就是一直開着的，放開之後
音訊不會斷，短按鎖存才真正成立。
"""

from __future__ import annotations

import math
import threading
from typing import Callable, List, Optional, Sequence

# 遙控器的音訊是 16 kHz 單聲道。本機麥克風也按同一規格采，後面那條
# 重取樣 / 寫出的鏈路就完全不用改，兩種模式共用同一條播放路徑。
CAPTURE_SAMPLE_RATE_HZ = 16000
# 30 ms 一塊：小到延遲可忽略，大到大多數音效卡都能接受。
_FRAME_SAMPLES = 480
# 驅動程式卡住時 open/close 會無限期不返回。這兩步跑在按鍵分發執行緒上，
# 所以只等這麼久；超時就把這條流當作廢棄，下一輪重新建。
_OPEN_TIMEOUT_SECONDS = 3.0
_CLOSE_TIMEOUT_SECONDS = 1.5


def _discard_stream(stream) -> None:
    """丢弃一条流：先 abort 不等缓冲排空，再 close 释放句柄。"""

    abort = getattr(stream, "abort", None)
    try:
        if callable(abort):
            abort()
        else:
            stream.stop()
    except BaseException:  # noqa: BLE001 - 驅動程式已失效，只能放棄
        pass
    try:
        stream.close()
    except BaseException:  # noqa: BLE001
        pass


class LocalMicrophoneUnavailableError(RuntimeError):
    """选定的录音设备打不开（被占用、已拔出、名字对不上）。"""


def _sounddevice():
    try:
        import sounddevice as sd  # type: ignore
    except Exception as exc:  # noqa: BLE001 - 缺依賴時降級為"沒有可選裝置"
        raise LocalMicrophoneUnavailableError(
            f"录音设备支持不可用: {exc}"
        ) from exc
    return sd


def list_input_devices() -> List[str]:
    """所有能录音的设备名，去重并保持驱动枚举顺序。"""

    try:
        sd = _sounddevice()
        devices = sd.query_devices()
    except Exception:  # noqa: BLE001 - 枚舉失敗只意味着清單為空
        return []
    names: List[str] = []
    for device in devices:
        if device.get("max_input_channels", 0) <= 0:
            continue
        name = str(device.get("name", "")).strip()
        if name and name not in names:
            names.append(name)
    return names


def resolve_input_device_index(device_name: str) -> int:
    """把用户选中的设备名解析成 sounddevice 的索引。"""

    sd = _sounddevice()
    wanted = device_name.strip()
    if not wanted:
        raise LocalMicrophoneUnavailableError("尚未选择本机麦克风")
    for index, device in enumerate(sd.query_devices()):
        if device.get("max_input_channels", 0) <= 0:
            continue
        if str(device.get("name", "")).strip() == wanted:
            return index
    raise LocalMicrophoneUnavailableError(f"选定的录音设备当前不可用: {wanted!r}")


def default_input_device_name() -> str:
    """系统默认录音设备的名字；拿不到时返回空串。"""

    try:
        sd = _sounddevice()
        default = sd.default.device
    except Exception:  # noqa: BLE001 - 沒有預設裝置就等於沒有音量
        return ""
    try:
        index = (
            int(default[0])
            if isinstance(default, (tuple, list))
            else int(default)
        )
    except (TypeError, ValueError, IndexError):
        return ""
    if index < 0:
        return ""
    try:
        info = sd.query_devices(index)
    except Exception:  # noqa: BLE001 - 預設裝置失效時不發生錯誤
        return ""
    if int(info.get("max_input_channels", 0)) <= 0:
        return ""
    return str(info.get("name", "")).strip()


class LocalMicrophoneCapture:
    """把一個錄音裝置按 16 kHz 單聲道讀出來，逐塊交給回呼。

    回呼在音效卡執行緒上執行，因此它必須像 BLE 那條路一樣只做入隊，不做
    任何可能阻塞的事情。
    """

    def __init__(
        self,
        *,
        device_name: str,
        on_frame: Callable[[Sequence[int]], None],
        logger,
        sample_rate: int = CAPTURE_SAMPLE_RATE_HZ,
    ) -> None:
        self._device_name = device_name
        self._on_frame = on_frame
        self._logger = logger
        self._sample_rate = sample_rate
        self._stream: Optional[object] = None
        self._lock = threading.Lock()
        self._frames = 0

    @property
    def device_name(self) -> str:
        return self._device_name

    @property
    def running(self) -> bool:
        with self._lock:
            return self._stream is not None

    @property
    def frames(self) -> int:
        with self._lock:
            return self._frames

    def start(self) -> bool:
        with self._lock:
            if self._stream is not None:
                return True

        # 開啟裝置可能卡在驅動程式裡，不能占着按鍵分發執行緒一直等。
        opened: dict = {}
        finished = threading.Event()
        abandoned = threading.Event()

        def open_device() -> None:
            try:
                sd = _sounddevice()
                index = resolve_input_device_index(self._device_name)
                stream = sd.RawInputStream(
                    samplerate=self._sample_rate,
                    blocksize=_FRAME_SAMPLES,
                    device=index,
                    channels=1,
                    dtype="int16",
                    callback=self._handle_indata,
                )
                opened["stream"] = stream
                if abandoned.is_set():
                    _discard_stream(opened.pop("stream"))
                    return
                stream.start()
            except BaseException as exc:  # noqa: BLE001 - 打不開就是"模式2 靜默"
                opened["error"] = exc
            finally:
                finished.set()
                if abandoned.is_set():
                    _discard_stream(opened.pop("stream", None))

        threading.Thread(target=open_device, name="local-mic-open", daemon=True).start()
        if not finished.wait(_OPEN_TIMEOUT_SECONDS):
            abandoned.set()
            if finished.is_set():
                _discard_stream(opened.pop("stream", None))
            self._logger.warning(
                "local voice microphone open did not return within %.1fs: device=%s",
                _OPEN_TIMEOUT_SECONDS,
                self._device_name,
            )
            return False
        stream = opened.get("stream")
        error = opened.get("error")
        if error is not None or stream is None:
            self._logger.warning(
                "local voice microphone open failed: device=%s error=%s",
                self._device_name,
                error,
            )
            return False
        with self._lock:
            self._stream = stream
            self._frames = 0
        self._logger.info(
            "local voice microphone opened: device=%s rate=%s",
            self._device_name,
            self._sample_rate,
        )
        return True

    def _handle_indata(self, indata, _frames, _time_info, status) -> None:
        if status:
            self._logger.debug("local voice microphone status: %s", status)
        with self._lock:
            if self._stream is None:
                return
            self._frames += 1
        try:
            samples = memoryview(indata).cast("h").tolist()
        except Exception as exc:  # noqa: BLE001 - 認不出的緩衝直接丟掉
            self._logger.debug(
                "local voice microphone buffer rejected: error_type=%s",
                type(exc).__name__,
            )
            return
        try:
            self._on_frame(samples)
        except BaseException as exc:  # noqa: BLE001 - 音效卡執行緒絕不能死
            self._logger.warning(
                "local voice frame delivery failed: error_type=%s",
                type(exc).__name__,
            )

    def stop(self) -> None:
        with self._lock:
            stream = self._stream
            self._stream = None
        if stream is None:
            return
        # close 同樣可能卡在驅動程式裡：放到輔助執行緒上等固定時間，超時就放棄句柄。
        finished = threading.Event()

        def close_device() -> None:
            try:
                _discard_stream(stream)
            finally:
                finished.set()

        threading.Thread(target=close_device, name="local-mic-close", daemon=True).start()
        if not finished.wait(_CLOSE_TIMEOUT_SECONDS):
            self._logger.warning(
                "local voice microphone close did not return within %.1fs: device=%s",
                _CLOSE_TIMEOUT_SECONDS,
                self._device_name,
            )
            return
        self._logger.info("local voice microphone closed")


class MicrophoneLevelMonitor:
    """持續開一路錄音裝置，只保留最新音量（0..1），給設定頁畫音量條。

    設定視窗和 resident 處理程序是兩個處理程序，這裡拿不到 resident 那條音訊流，
    所以語音頁的音量自己開啟"目前選擇的麥克風"來采。回呼在音效卡執行緒上，
    只做一次 RMS 計算就寫回字段；UI 側按幀率去讀。
    """

    # 低於 -60 dBFS 當作靜音，接近 -12 dBFS 就是滿格。
    _FLOOR_DB = -60.0
    _CEIL_DB = -12.0

    def __init__(
        self,
        *,
        logger,
        sample_rate: int = CAPTURE_SAMPLE_RATE_HZ,
    ) -> None:
        self._logger = logger
        self._sample_rate = sample_rate
        self._stream: Optional[object] = None
        self._device_name = ""
        self._level = 0.0
        self._lock = threading.Lock()

    @property
    def running(self) -> bool:
        with self._lock:
            return self._stream is not None

    @property
    def device_name(self) -> str:
        with self._lock:
            return self._device_name

    @property
    def level(self) -> float:
        with self._lock:
            return self._level

    def start(self, device_name: str) -> bool:
        self.stop()
        wanted = (device_name or "").strip()
        if not wanted:
            return False
        try:
            sd = _sounddevice()
            index = resolve_input_device_index(wanted)
            stream = sd.RawInputStream(
                samplerate=self._sample_rate,
                blocksize=_FRAME_SAMPLES,
                device=index,
                channels=1,
                dtype="int16",
                callback=self._handle_indata,
            )
            stream.start()
        except Exception as exc:  # noqa: BLE001 - 打不開就當作沒有音量
            self._logger.debug(
                "microphone level monitor open failed: device=%s error=%s",
                wanted,
                exc,
            )
            return False
        with self._lock:
            self._stream = stream
            self._device_name = wanted
            self._level = 0.0
        return True

    def _handle_indata(self, indata, _frames, _time_info, status) -> None:
        if status:
            self._logger.debug("microphone level monitor status: %s", status)
        try:
            samples = memoryview(indata).cast("h")
            total = 0
            for value in samples:
                total += value * value
            count = len(samples)
            if count == 0:
                return
            rms = math.sqrt(total / count) / 32768.0
        except Exception:  # noqa: BLE001 - 認不出的緩衝直接跳過
            return
        level = self._normalize(rms)
        with self._lock:
            if self._stream is None:
                return
            self._level = level

    def _normalize(self, rms: float) -> float:
        if rms <= 0.0:
            return 0.0
        span = self._CEIL_DB - self._FLOOR_DB
        if span <= 0:
            return 0.0
        db = 20.0 * math.log10(rms)
        return min(1.0, max(0.0, (db - self._FLOOR_DB) / span))

    def stop(self) -> None:
        with self._lock:
            stream = self._stream
            self._stream = None
            self._device_name = ""
            self._level = 0.0
        if stream is None:
            return
        try:
            stream.stop()
            stream.close()
        except BaseException as exc:  # noqa: BLE001 - 關閉失敗不再重試
            self._logger.debug(
                "microphone level monitor close failed: error_type=%s",
                type(exc).__name__,
            )

