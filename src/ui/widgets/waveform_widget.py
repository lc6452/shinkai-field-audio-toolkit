"""Waveform plot."""

from __future__ import annotations

from pathlib import Path

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from audio.waveform import WaveformError, load_waveform


class WaveformWidget(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._duration = 0.0
        self._position = 0.0
        self._playhead = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._status = QLabel("")
        self._status.setStyleSheet("color: #8a95a8;")
        layout.addWidget(self._status)

        self._figure = Figure(figsize=(5, 1.6), dpi=100)
        self._figure.patch.set_facecolor("#171b23")
        self._ax = self._figure.add_subplot(111)
        self._style_axes()
        self._canvas = FigureCanvasQTAgg(self._figure)
        self._canvas.setMinimumHeight(140)
        layout.addWidget(self._canvas)
        self.clear()

    def _style_axes(self) -> None:
        self._ax.set_facecolor("#12161d")
        self._ax.tick_params(colors="#8a95a8", labelsize=8)
        for spine in self._ax.spines.values():
            spine.set_color("#2f3745")
        self._ax.set_xlabel("Time (s)", color="#8a95a8", fontsize=8)

    def clear(self) -> None:
        self._ax.clear()
        self._style_axes()
        self._ax.set_xlim(0, 1)
        self._ax.set_ylim(-1, 1)
        self._playhead = None
        self._duration = 0.0
        self._position = 0.0
        self._status.setText("No waveform")
        self._canvas.draw_idle()

    def load_file(self, path: Path) -> None:
        try:
            times, amplitudes, duration = load_waveform(path)
        except WaveformError as exc:
            self.clear()
            self._status.setText(str(exc))
            return
        self._duration = duration
        self._ax.clear()
        self._style_axes()
        self._ax.plot(times, amplitudes, color="#6ea0d4", linewidth=0.8)
        peak = float(max(abs(amplitudes.min()), abs(amplitudes.max()), 0.1))
        self._ax.set_ylim(-peak * 1.1, peak * 1.1)
        self._ax.set_xlim(0, max(duration, 0.01))
        self._playhead = self._ax.axvline(0.0, color="#e8c27a", linewidth=1.2)
        self._status.setText(f"Duration {duration:.1f}s")
        self._figure.tight_layout(pad=0.4)
        self._canvas.draw_idle()

    def set_position(self, seconds: float) -> None:
        self._position = max(0.0, seconds)
        if self._playhead is not None:
            self._playhead.set_xdata([self._position, self._position])
            self._canvas.draw_idle()
