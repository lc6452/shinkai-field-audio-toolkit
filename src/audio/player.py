"""Playback on a background thread (sounddevice)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import sounddevice as sd
import soundfile as sf
from PySide6.QtCore import QObject, QThread, Signal, Slot


class PlaybackWorker(QObject):
    position_changed = Signal(float)
    playback_finished = Signal()
    error = Signal(str)
    started = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._audio: np.ndarray | None = None
        self._sample_rate = 44100
        self._position = 0
        self._playing = False
        self._paused = False
        self._volume = 1.0
        self._stream: sd.OutputStream | None = None

    @Slot(str)
    def load(self, path: str) -> None:
        self.stop()
        try:
            data, rate = sf.read(path, always_2d=True, dtype="float32")
        except Exception as exc:  # noqa: BLE001
            self.error.emit(f"Unable to load audio: {exc}")
            return
        self._set_audio(data, int(rate))

    @Slot(object, int)
    def load_array(self, audio: object, sample_rate: int) -> None:
        self.stop()
        arr = np.asarray(audio, dtype=np.float32)
        if arr.ndim == 1:
            arr = arr.reshape(-1, 1)
        elif arr.ndim != 2:
            self.error.emit("Invalid audio buffer shape")
            return
        self._set_audio(arr, int(sample_rate))

    def _set_audio(self, data: np.ndarray, rate: int) -> None:
        self._audio = data
        self._sample_rate = rate
        self._position = 0

    @Slot()
    def play(self) -> None:
        if self._audio is None:
            self.error.emit("No audio loaded")
            return
        if self._playing and not self._paused:
            return
        if self._paused and self._stream is not None:
            self._paused = False
            try:
                self._stream.start()
                self.started.emit()
            except Exception as exc:  # noqa: BLE001
                self.error.emit(f"Playback error: {exc}")
            return
        self._start_stream()

    def _start_stream(self) -> None:
        assert self._audio is not None
        channels = int(self._audio.shape[1])
        self._playing = True
        self._paused = False

        def callback(outdata, frames, time_info, status):  # noqa: ANN001, ARG001
            if self._audio is None or not self._playing or self._paused:
                outdata.fill(0)
                return
            end = self._position + frames
            chunk = self._audio[self._position:end]
            if len(chunk) < frames:
                outdata[: len(chunk)] = chunk * self._volume
                outdata[len(chunk):] = 0
                self._position = len(self._audio)
                self._playing = False
                raise sd.CallbackStop
            outdata[:] = chunk * self._volume
            self._position = end
            self.position_changed.emit(self._position / self._sample_rate)

        try:
            self._stream = sd.OutputStream(
                samplerate=self._sample_rate,
                channels=channels,
                dtype="float32",
                callback=callback,
                finished_callback=self._on_finished,
            )
            self._stream.start()
            self.started.emit()
        except Exception as exc:  # noqa: BLE001
            self._playing = False
            self.error.emit(f"Audio device error: {exc}")

    def _on_finished(self) -> None:
        self._playing = False
        self._paused = False
        self.position_changed.emit(self._position / max(self._sample_rate, 1))
        self.playback_finished.emit()

    @Slot()
    def pause(self) -> None:
        if self._stream is not None and self._playing and not self._paused:
            self._paused = True
            try:
                self._stream.stop()
            except Exception:  # noqa: BLE001
                pass

    @Slot()
    def stop(self) -> None:
        self._playing = False
        self._paused = False
        self._position = 0
        if self._stream is not None:
            try:
                self._stream.abort()
                self._stream.close()
            except Exception:  # noqa: BLE001
                pass
            self._stream = None
        self.position_changed.emit(0.0)

    @Slot(float)
    def seek(self, seconds: float) -> None:
        if self._audio is None:
            return
        index = int(max(0.0, seconds) * self._sample_rate)
        self._position = min(index, len(self._audio))
        self.position_changed.emit(self._position / self._sample_rate)

    @Slot(float)
    def set_volume(self, volume: float) -> None:
        self._volume = float(max(0.0, min(1.0, volume)))

    @Slot()
    def shutdown(self) -> None:
        self.stop()


class AudioPlayer(QObject):
    """Talks to the playback worker on its thread."""

    position_changed = Signal(float)
    playback_finished = Signal()
    error = Signal(str)
    started = Signal()
    _load_array = Signal(object, int)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._thread = QThread(self)
        self._worker = PlaybackWorker()
        self._worker.moveToThread(self._thread)

        self._worker.position_changed.connect(self.position_changed)
        self._worker.playback_finished.connect(self.playback_finished)
        self._worker.error.connect(self.error)
        self._worker.started.connect(self.started)
        self._load_array.connect(self._worker.load_array)

        self._thread.start()

    def load(self, path: Path | str) -> None:
        from PySide6.QtCore import QMetaObject, Qt, Q_ARG

        QMetaObject.invokeMethod(
            self._worker,
            "load",
            Qt.ConnectionType.QueuedConnection,
            Q_ARG(str, str(path)),
        )

    def load_array(self, audio: np.ndarray, sample_rate: int) -> None:
        self._load_array.emit(audio, int(sample_rate))

    def play(self) -> None:
        from PySide6.QtCore import QMetaObject, Qt

        QMetaObject.invokeMethod(self._worker, "play", Qt.ConnectionType.QueuedConnection)

    def pause(self) -> None:
        from PySide6.QtCore import QMetaObject, Qt

        QMetaObject.invokeMethod(self._worker, "pause", Qt.ConnectionType.QueuedConnection)

    def stop(self) -> None:
        from PySide6.QtCore import QMetaObject, Qt

        QMetaObject.invokeMethod(self._worker, "stop", Qt.ConnectionType.QueuedConnection)

    def seek(self, seconds: float) -> None:
        from PySide6.QtCore import QMetaObject, Qt, Q_ARG

        QMetaObject.invokeMethod(
            self._worker,
            "seek",
            Qt.ConnectionType.QueuedConnection,
            Q_ARG(float, float(seconds)),
        )

    def set_volume(self, volume: float) -> None:
        from PySide6.QtCore import QMetaObject, Qt, Q_ARG

        QMetaObject.invokeMethod(
            self._worker,
            "set_volume",
            Qt.ConnectionType.QueuedConnection,
            Q_ARG(float, float(volume)),
        )

    def shutdown(self) -> None:
        from PySide6.QtCore import QMetaObject, Qt

        QMetaObject.invokeMethod(
            self._worker, "shutdown", Qt.ConnectionType.BlockingQueuedConnection
        )
        self._thread.quit()
        self._thread.wait(3000)
