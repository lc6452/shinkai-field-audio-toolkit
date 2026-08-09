"""Library tab."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from audio.player import AudioPlayer
from database.repository import Repository
from services.library_service import LibraryService
from ui.dialogs.import_dialog import ImportDialog
from ui.dialogs.recording_editor import BulkRecordingEditorDialog, RecordingEditorDialog
from ui.widgets.recording_details import RecordingDetails
from ui.widgets.recording_table import RecordingTable


class LibraryPage(QWidget):
    status_message = Signal(str)

    def __init__(
        self,
        repo: Repository,
        library: LibraryService,
        player: AudioPlayer,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.repo = repo
        self.library = library
        self.player = player

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        demo_note = QLabel("Demo audio is fake/generated — just for trying the UI.")
        demo_note.setStyleSheet("color: #8a95a8; font-size: 11px;")
        root.addWidget(demo_note)

        filters = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search filename, tags, environment, notes...")
        self.search.textChanged.connect(self.refresh)
        filters.addWidget(self.search, 2)

        self.region = QComboBox()
        self.location = QComboBox()
        self.environment = QComboBox()
        self.tags = QLineEdit()
        self.tags.setPlaceholderText("Tags filter")
        for box in (self.region, self.location, self.environment):
            box.currentIndexChanged.connect(self.refresh)
        self.tags.textChanged.connect(self.refresh)

        filters.addWidget(QLabel("Region"))
        filters.addWidget(self.region)
        filters.addWidget(QLabel("Location"))
        filters.addWidget(self.location)
        filters.addWidget(QLabel("Environment"))
        filters.addWidget(self.environment)
        filters.addWidget(QLabel("Tags"))
        filters.addWidget(self.tags)
        root.addLayout(filters)

        buttons = QHBoxLayout()
        self.import_files_btn = QPushButton("Import Files")
        self.import_folder_btn = QPushButton("Import Folder")
        self.edit_btn = QPushButton("Edit Metadata")
        self.export_btn = QPushButton("Export Metadata")
        self.demo_btn = QPushButton("Load Demo Library")
        self.import_files_btn.setObjectName("primaryButton")
        self.import_files_btn.clicked.connect(self._import_files)
        self.import_folder_btn.clicked.connect(self._import_folder)
        self.edit_btn.clicked.connect(self._edit_metadata)
        self.export_btn.clicked.connect(self._export_metadata)
        self.demo_btn.clicked.connect(self._load_demo)
        for btn in (
            self.import_files_btn,
            self.import_folder_btn,
            self.edit_btn,
            self.export_btn,
            self.demo_btn,
        ):
            buttons.addWidget(btn)
        buttons.addStretch(1)
        root.addLayout(buttons)

        splitter = QSplitter()
        self.table = RecordingTable()
        self.details = RecordingDetails(player)
        splitter.addWidget(self.table)
        splitter.addWidget(self.details)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        root.addWidget(splitter, 1)

        self.table.selection_changed.connect(self._on_selection)
        self._updating_filters = False
        self.refresh()

    def refresh(self) -> None:
        selected_ids = [r["id"] for r in self.table.selected_recordings()]
        rows = self.library.search(
            query=self.search.text(),
            region=self._combo_value(self.region),
            location=self._combo_value(self.location),
            environment=self._combo_value(self.environment),
            tags=self.tags.text(),
        )
        self.table.set_recordings(rows)
        self._reload_filter_options()
        if selected_ids:
            self.table.select_by_id(int(selected_ids[0]))
        self.status_message.emit(f"{len(rows)} recordings")

    def _combo_value(self, box: QComboBox) -> str:
        text = box.currentText().strip()
        return "" if text in ("", "All") else text

    def _reload_filter_options(self) -> None:
        options = self.library.filter_options()
        self._updating_filters = True
        self._fill_combo(self.region, options["region"])
        self._fill_combo(self.location, options["location"])
        self._fill_combo(self.environment, options["environment"])
        self._updating_filters = False

    def _fill_combo(self, box: QComboBox, values: list[str]) -> None:
        current = box.currentText()
        box.blockSignals(True)
        box.clear()
        box.addItem("All")
        box.addItems(values)
        idx = box.findText(current)
        box.setCurrentIndex(idx if idx >= 0 else 0)
        box.blockSignals(False)

    def _on_selection(self, rows: list[dict[str, Any]]) -> None:
        if len(rows) == 1:
            full = self.repo.get_recording(int(rows[0]["id"]))
            self.details.set_recording(full)
        elif not rows:
            self.details.clear()

    def _import_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Import WAV Files", "", "WAV files (*.wav *.WAV)"
        )
        if paths:
            self._run_import([Path(p) for p in paths], recursive=False)

    def _import_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Import Folder")
        if folder:
            self._run_import([Path(folder)], recursive=True)

    def _run_import(self, paths: list[Path], *, recursive: bool) -> None:
        from utils.files import collect_wav_files

        files = collect_wav_files(paths, recursive=recursive)
        if not files:
            QMessageBox.information(self, "Import", "No WAV files found.")
            return
        sessions = self.repo.list_sessions()
        dialog = ImportDialog(len(files), sessions, self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return
        common = dialog.values()

        def on_duplicate(meta: dict[str, Any], existing: list[dict[str, Any]]) -> str:
            if getattr(self, "_dup_policy", None):
                return self._dup_policy
            answer = QMessageBox.question(
                self,
                "Duplicate Recording",
                (
                    f"Recording already exists in library.\n\n"
                    f"File: {meta['filename']}\n"
                    f"Existing entries: {len(existing)}\n\n"
                    "Import Anyway?"
                ),
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No
                | QMessageBox.StandardButton.YesToAll
                | QMessageBox.StandardButton.NoToAll,
                QMessageBox.StandardButton.No,
            )
            if answer == QMessageBox.StandardButton.YesToAll:
                self._dup_policy = "import"
                return "import"
            if answer == QMessageBox.StandardButton.NoToAll:
                self._dup_policy = "skip"
                return "skip"
            return "import" if answer == QMessageBox.StandardButton.Yes else "skip"

        self._dup_policy = None
        result = self.library.import_paths(
            paths, common=common, recursive=recursive, on_duplicate=on_duplicate
        )
        self._dup_policy = None
        self.refresh()
        msg = (
            f"Imported {result['imported']} of {result['total']}. "
            f"Skipped {result['skipped']}."
        )
        if result["failed"]:
            msg += f" Failed {len(result['failed'])}."
        self.status_message.emit(msg)
        QMessageBox.information(self, "Import Complete", msg)

    def _edit_metadata(self) -> None:
        selected = self.table.selected_recordings()
        if not selected:
            QMessageBox.information(self, "Edit Metadata", "Select one or more recordings.")
            return
        sessions = self.repo.list_sessions()
        if len(selected) == 1:
            full = self.repo.get_recording(int(selected[0]["id"]))
            if not full:
                return
            dialog = RecordingEditorDialog(full, sessions, self)
            if dialog.exec() == dialog.DialogCode.Accepted:
                self.repo.update_recording(int(full["id"]), dialog.values())
                self.refresh()
                self.table.select_by_id(int(full["id"]))
        else:
            dialog = BulkRecordingEditorDialog(len(selected), sessions, self)
            if dialog.exec() == dialog.DialogCode.Accepted:
                values = dialog.values()
                self.repo.bulk_update_recordings(
                    [int(r["id"]) for r in selected],
                    region=values["region"],
                    location=values["location"],
                    session_id=values["session_id"],
                    tags=values["tags"],
                    apply_region=values["apply_region"],
                    apply_location=values["apply_location"],
                    apply_session=values["apply_session"],
                    apply_tags=values["apply_tags"],
                )
                self.refresh()

    def _export_metadata(self) -> None:
        path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Export Metadata",
            str(self.library.exports_dir / "library_export.csv"),
            "CSV (*.csv);;JSON (*.json)",
        )
        if not path:
            return
        destination = Path(path)
        try:
            if selected_filter.startswith("JSON") or destination.suffix.lower() == ".json":
                if destination.suffix.lower() != ".json":
                    destination = destination.with_suffix(".json")
                self.library.export_json(destination)
            else:
                if destination.suffix.lower() != ".csv":
                    destination = destination.with_suffix(".csv")
                self.library.export_csv(destination)
        except OSError as exc:
            QMessageBox.warning(self, "Export Failed", str(exc))
            return
        self.status_message.emit(f"Exported metadata to {destination}")
        QMessageBox.information(self, "Export", f"Saved:\n{destination}")

    def _load_demo(self) -> None:
        result = self.library.ensure_demo_library()
        self.refresh()
        msg = (
            f"Demo library ready. "
            f"Sessions added: {result['sessions_created']}, "
            f"recordings added: {result['recordings_created']}."
        )
        self.status_message.emit(msg)
        QMessageBox.information(self, "Demo Library", msg)
