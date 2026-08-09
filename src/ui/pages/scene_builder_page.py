"""Scene preview tab. Kept small."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QThread, Signal, Slot
from PySide6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from audio.mixer import MixerError
from audio.player import AudioPlayer
from database.repository import Repository
from services.library_service import LibraryService
from services.scene_service import SceneService


class MixWorker(QObject):
    finished = Signal(object, int, list)
    failed = Signal(str)

    def __init__(self, scene_service: SceneService) -> None:
        super().__init__()
        self.scene_service = scene_service

    @Slot(list)
    def mix(self, layers: list) -> None:
        try:
            audio, rate, messages = self.scene_service.build_preview(layers)
            self.finished.emit(audio, rate, messages)
        except MixerError as exc:
            self.failed.emit(str(exc))
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(f"Mix failed: {exc}")


class SceneBuilderPage(QWidget):
    status_message = Signal(str)
    _mix_request = Signal(list)

    def __init__(
        self,
        repo: Repository,
        library: LibraryService,
        scenes: SceneService,
        player: AudioPlayer,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.repo = repo
        self.library = library
        self.scenes = scenes
        self.player = player
        self._layers: list[dict[str, Any]] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        note = QLabel(
            "Just volume + mute for now. "
            "If sample rates don't match, that layer gets skipped."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color: #8a95a8; font-size: 11px;")
        root.addWidget(note)

        name_row = QHBoxLayout()
        name_row.addWidget(QLabel("Scene name"))
        self.name_edit = QLineEdit("Untitled Scene")
        name_row.addWidget(self.name_edit, 1)
        root.addLayout(name_row)

        buttons = QHBoxLayout()
        self.add_btn = QPushButton("Add Recording")
        self.remove_btn = QPushButton("Remove")
        self.preview_btn = QPushButton("Preview")
        self.stop_btn = QPushButton("Stop")
        self.save_btn = QPushButton("Save Scene")
        self.load_btn = QPushButton("Load Scene")
        self.preview_btn.setObjectName("primaryButton")
        self.add_btn.clicked.connect(self._add_recording)
        self.remove_btn.clicked.connect(self._remove_layer)
        self.preview_btn.clicked.connect(self._preview)
        self.stop_btn.clicked.connect(self._stop)
        self.save_btn.clicked.connect(self._save)
        self.load_btn.clicked.connect(self._load)
        for btn in (
            self.add_btn,
            self.remove_btn,
            self.preview_btn,
            self.stop_btn,
            self.save_btn,
            self.load_btn,
        ):
            buttons.addWidget(btn)
        buttons.addStretch(1)
        root.addLayout(buttons)

        self.layer_list = QListWidget()
        root.addWidget(self.layer_list, 1)

        self.message = QLabel("")
        self.message.setStyleSheet("color: #c9a45c;")
        self.message.setWordWrap(True)
        root.addWidget(self.message)

        self.player.error.connect(self._on_player_error)

        self._mix_thread = QThread(self)
        self._mix_worker = MixWorker(scenes)
        self._mix_worker.moveToThread(self._mix_thread)
        self._mix_request.connect(self._mix_worker.mix)
        self._mix_worker.finished.connect(self._on_mix_ready)
        self._mix_worker.failed.connect(self._on_mix_failed)
        self._mix_thread.start()

    def shutdown(self) -> None:
        self._stop()
        self._mix_thread.quit()
        self._mix_thread.wait(2000)

    def _refresh_list(self) -> None:
        self.layer_list.clear()
        for index, layer in enumerate(self._layers):
            item = QListWidgetItem()
            host = QWidget()
            row = QHBoxLayout(host)
            row.setContentsMargins(6, 4, 6, 4)
            name = QLabel(layer["filename"])
            name.setMinimumWidth(220)
            vol = QDoubleSpinBox()
            vol.setRange(0.0, 2.0)
            vol.setSingleStep(0.05)
            vol.setValue(float(layer.get("volume", 1.0)))
            vol.valueChanged.connect(lambda v, i=index: self._set_volume(i, v))
            mute = QCheckBox("Mute")
            mute.setChecked(bool(layer.get("mute", False)))
            mute.toggled.connect(lambda checked, i=index: self._set_mute(i, checked))
            row.addWidget(name, 1)
            row.addWidget(QLabel("Volume"))
            row.addWidget(vol)
            row.addWidget(mute)
            item.setSizeHint(host.sizeHint())
            self.layer_list.addItem(item)
            self.layer_list.setItemWidget(item, host)

    def _set_volume(self, index: int, value: float) -> None:
        if 0 <= index < len(self._layers):
            self._layers[index]["volume"] = float(value)

    def _set_mute(self, index: int, muted: bool) -> None:
        if 0 <= index < len(self._layers):
            self._layers[index]["mute"] = bool(muted)

    def _add_recording(self) -> None:
        rows = self.library.search()
        if not rows:
            QMessageBox.information(self, "Add Recording", "Library is empty.")
            return
        labels = [
            f"{r['filename']}  [{r.get('location') or '—'} / {r.get('region') or '—'}]"
            for r in rows
        ]
        choice, ok = QInputDialog.getItem(
            self, "Add Recording", "Choose a recording:", labels, 0, False
        )
        if not ok:
            return
        recording = rows[labels.index(choice)]
        self._layers.append(
            {
                "recording_id": int(recording["id"]),
                "filename": recording["filename"],
                "volume": 1.0,
                "mute": False,
            }
        )
        self._refresh_list()

    def _remove_layer(self) -> None:
        row = self.layer_list.currentRow()
        if row < 0:
            return
        del self._layers[row]
        self._refresh_list()

    def _preview(self) -> None:
        if not self._layers:
            QMessageBox.information(self, "Preview", "Add at least one recording.")
            return
        self.message.setText("Mixing...")
        self.preview_btn.setEnabled(False)
        self._mix_request.emit([dict(layer) for layer in self._layers])

    @Slot(object, int, list)
    def _on_mix_ready(self, audio, rate: int, messages: list) -> None:
        self.preview_btn.setEnabled(True)
        self.message.setText("\n".join(str(m) for m in messages) if messages else "")
        self.player.load_array(audio, rate)
        self.player.set_volume(0.9)
        self.player.play()
        self.status_message.emit("Scene preview playing")

    @Slot(str)
    def _on_mix_failed(self, message: str) -> None:
        self.preview_btn.setEnabled(True)
        self.message.setText(message)
        QMessageBox.warning(self, "Preview", message)

    def _stop(self) -> None:
        self.player.stop()

    def _save(self) -> None:
        name = self.name_edit.text().strip() or "Untitled Scene"
        if not self._layers:
            QMessageBox.information(self, "Save Scene", "Add at least one recording.")
            return
        path = self.scenes.save_scene(name, self._layers)
        self.status_message.emit(f"Saved scene {path.name}")
        QMessageBox.information(self, "Save Scene", f"Saved:\n{path}")

    def _load(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Load Scene",
            str(self.scenes.scenes_dir),
            "Scene JSON (*.json)",
        )
        if not path:
            return
        try:
            data = self.scenes.load_scene(Path(path))
        except ValueError as exc:
            QMessageBox.warning(self, "Load Scene", str(exc))
            return
        self.name_edit.setText(data.get("name") or "Untitled Scene")
        self._layers = []
        for layer in data.get("layers", []):
            self._layers.append(
                {
                    "recording_id": layer.get("recording_id"),
                    "filename": layer.get("filename") or "unknown",
                    "volume": float(layer.get("volume", 1.0)),
                    "mute": bool(layer.get("mute", False)),
                }
            )
        self._refresh_list()
        self.status_message.emit(f"Loaded scene {path}")

    def _on_player_error(self, message: str) -> None:
        QMessageBox.warning(self, "Playback Error", message)
