"""Details panel for the selected recording."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from audio.player import AudioPlayer
from ui.widgets.audio_controls import AudioControls
from ui.widgets.waveform_widget import WaveformWidget
from utils.files import (
    format_duration,
    format_file_size,
    open_containing_folder,
    reveal_in_file_manager,
)


class RecordingDetails(QWidget):
    def __init__(self, player: AudioPlayer, parent=None) -> None:
        super().__init__(parent)
        self.player = player
        self._recording: dict[str, Any] | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        frame = QFrame()
        frame.setObjectName("detailsFrame")
        layout = QVBoxLayout(frame)

        title = QLabel("Recording Details")
        title.setStyleSheet("font-weight: 600; font-size: 14px;")
        layout.addWidget(title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        form_host = QWidget()
        self.form = QFormLayout(form_host)
        self.form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        self._fields: dict[str, QLabel] = {}
        for key, label in [
            ("filename", "Filename"),
            ("original_path", "Original path"),
            ("region", "Region"),
            ("location", "Location"),
            ("environment", "Environment"),
            ("recording_date", "Recording date"),
            ("recording_time", "Recording time"),
            ("duration", "Duration"),
            ("sample_rate", "Sample rate"),
            ("channels", "Channels"),
            ("file_size", "File size"),
            ("tags", "Tags"),
            ("session_name", "Field session"),
            ("date_imported", "Date imported"),
        ]:
            value = QLabel("—")
            value.setWordWrap(True)
            value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self._fields[key] = value
            self.form.addRow(f"{label}:", value)

        self.notes = QTextEdit()
        self.notes.setReadOnly(True)
        self.notes.setMaximumHeight(80)
        self.form.addRow("Notes:", self.notes)
        scroll.setWidget(form_host)
        layout.addWidget(scroll, 1)

        path_row = QHBoxLayout()
        self.copy_path_btn = QPushButton("Copy Path")
        self.open_folder_btn = QPushButton("Open Folder")
        self.reveal_btn = QPushButton("Reveal in Explorer")
        self.copy_path_btn.clicked.connect(self._copy_path)
        self.open_folder_btn.clicked.connect(self._open_folder)
        self.reveal_btn.clicked.connect(self._reveal)
        path_row.addWidget(self.copy_path_btn)
        path_row.addWidget(self.open_folder_btn)
        path_row.addWidget(self.reveal_btn)
        path_row.addStretch(1)
        layout.addLayout(path_row)

        self.waveform = WaveformWidget()
        layout.addWidget(self.waveform)

        self.controls = AudioControls()
        layout.addWidget(self.controls)
        outer.addWidget(frame)

        self.controls.play_clicked.connect(self._play)
        self.controls.pause_clicked.connect(self.player.pause)
        self.controls.stop_clicked.connect(self._stop)
        self.controls.seek_requested.connect(self.player.seek)
        self.controls.volume_changed.connect(self.player.set_volume)
        self.player.position_changed.connect(self._on_position)
        self.player.playback_finished.connect(self._on_finished)
        self.player.error.connect(self._on_error)
        self.player.set_volume(self.controls.volume())
        self.clear()

    def clear(self) -> None:
        self._recording = None
        for label in self._fields.values():
            label.setText("—")
        self.notes.clear()
        self.waveform.clear()
        self.controls.set_duration(0)
        self.player.stop()

    def set_recording(self, recording: dict[str, Any] | None) -> None:
        self.player.stop()
        if recording is None:
            self.clear()
            return
        self._recording = recording
        mapping = {
            "filename": recording.get("filename"),
            "original_path": recording.get("original_path"),
            "region": recording.get("region"),
            "location": recording.get("location"),
            "environment": recording.get("environment"),
            "recording_date": recording.get("recording_date"),
            "recording_time": recording.get("recording_time"),
            "duration": format_duration(recording.get("duration")),
            "sample_rate": (
                f"{recording.get('sample_rate')} Hz" if recording.get("sample_rate") else None
            ),
            "channels": recording.get("channels"),
            "file_size": format_file_size(recording.get("file_size")),
            "tags": recording.get("tags"),
            "session_name": recording.get("session_name"),
            "date_imported": recording.get("date_imported"),
        }
        for key, value in mapping.items():
            self._fields[key].setText("—" if value in (None, "") else str(value))
        self.notes.setPlainText(recording.get("notes") or "")
        path = Path(recording.get("original_path") or "")
        self.controls.set_duration(float(recording.get("duration") or 0))
        if path.is_file():
            self.waveform.load_file(path)
            self.player.load(path)
        else:
            self.waveform.clear()
            self.waveform._status.setText("Missing recording file")

    def _play(self) -> None:
        if not self._recording:
            return
        path = Path(self._recording.get("original_path") or "")
        if not path.is_file():
            QMessageBox.warning(self, "Missing File", f"Recording file not found:\n{path}")
            return
        self.player.play()

    def _stop(self) -> None:
        self.player.stop()
        self.controls.set_position(0)
        self.waveform.set_position(0)

    def _on_position(self, seconds: float) -> None:
        self.controls.set_position(seconds)
        self.waveform.set_position(seconds)

    def _on_finished(self) -> None:
        self.controls.set_position(self.controls._duration)
        self.waveform.set_position(self.controls._duration)

    def _on_error(self, message: str) -> None:
        QMessageBox.warning(self, "Playback Error", message)

    def _copy_path(self) -> None:
        if not self._recording:
            return
        QGuiApplication.clipboard().setText(str(self._recording.get("original_path") or ""))

    def _open_folder(self) -> None:
        if not self._recording:
            return
        try:
            open_containing_folder(Path(self._recording["original_path"]))
        except OSError as exc:
            QMessageBox.warning(self, "Open Folder", str(exc))

    def _reveal(self) -> None:
        if not self._recording:
            return
        try:
            reveal_in_file_manager(Path(self._recording["original_path"]))
        except OSError as exc:
            QMessageBox.warning(self, "Reveal", str(exc))
