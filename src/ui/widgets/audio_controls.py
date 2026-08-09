"""Play / pause / stop / volume."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from utils.files import format_duration


class AudioControls(QWidget):
    play_clicked = Signal()
    pause_clicked = Signal()
    stop_clicked = Signal()
    seek_requested = Signal(float)
    volume_changed = Signal(float)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._duration = 0.0
        self._seeking = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        self.position_slider = QSlider(Qt.Orientation.Horizontal)
        self.position_slider.setRange(0, 1000)
        self.position_slider.sliderPressed.connect(self._on_seek_start)
        self.position_slider.sliderReleased.connect(self._on_seek_end)
        root.addWidget(self.position_slider)

        row = QHBoxLayout()
        self.time_label = QLabel("0:00 / 0:00")
        row.addWidget(self.time_label)

        self.play_btn = QPushButton("Play")
        self.pause_btn = QPushButton("Pause")
        self.stop_btn = QPushButton("Stop")
        self.play_btn.clicked.connect(self.play_clicked.emit)
        self.pause_btn.clicked.connect(self.pause_clicked.emit)
        self.stop_btn.clicked.connect(self.stop_clicked.emit)
        row.addWidget(self.play_btn)
        row.addWidget(self.pause_btn)
        row.addWidget(self.stop_btn)
        row.addStretch(1)

        row.addWidget(QLabel("Volume"))
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(80)
        self.volume_slider.setFixedWidth(120)
        self.volume_slider.valueChanged.connect(lambda v: self.volume_changed.emit(v / 100.0))
        row.addWidget(self.volume_slider)
        root.addLayout(row)

    def set_duration(self, seconds: float) -> None:
        self._duration = max(0.0, float(seconds or 0))
        self.set_position(0.0)

    def set_position(self, seconds: float) -> None:
        if self._seeking:
            return
        seconds = max(0.0, float(seconds or 0))
        if self._duration > 0:
            self.position_slider.setValue(int((seconds / self._duration) * 1000))
        else:
            self.position_slider.setValue(0)
        self.time_label.setText(
            f"{format_duration(seconds)} / {format_duration(self._duration)}"
        )

    def volume(self) -> float:
        return self.volume_slider.value() / 100.0

    def _on_seek_start(self) -> None:
        self._seeking = True

    def _on_seek_end(self) -> None:
        self._seeking = False
        if self._duration <= 0:
            return
        seconds = (self.position_slider.value() / 1000.0) * self._duration
        self.seek_requested.emit(seconds)
