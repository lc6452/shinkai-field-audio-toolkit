"""Edit recording metadata (one file or a few at once)."""

from __future__ import annotations

from typing import Any

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QTextEdit,
    QVBoxLayout,
)

from utils.files import normalize_tags


class RecordingEditorDialog(QDialog):
    def __init__(
        self,
        recording: dict[str, Any],
        sessions: list[dict[str, Any]],
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Edit Metadata")
        self.setMinimumWidth(440)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(recording.get("filename") or "Recording"))

        form = QFormLayout()
        self.region = QLineEdit(recording.get("region") or "")
        self.location = QLineEdit(recording.get("location") or "")
        self.environment = QLineEdit(recording.get("environment") or "")
        self.recording_date = QLineEdit(recording.get("recording_date") or "")
        self.recording_time = QLineEdit(recording.get("recording_time") or "")
        self.tags = QLineEdit(recording.get("tags") or "")
        self.notes = QTextEdit()
        self.notes.setPlainText(recording.get("notes") or "")
        self.notes.setMaximumHeight(100)
        self.session = QComboBox()
        self.session.addItem("(none)", None)
        for session in sessions:
            self.session.addItem(session["name"], session["id"])
        current = recording.get("session_id")
        if current is not None:
            idx = self.session.findData(int(current))
            if idx >= 0:
                self.session.setCurrentIndex(idx)

        form.addRow("Region:", self.region)
        form.addRow("Location:", self.location)
        form.addRow("Environment:", self.environment)
        form.addRow("Recording Date:", self.recording_date)
        form.addRow("Recording Time:", self.recording_time)
        form.addRow("Tags:", self.tags)
        form.addRow("Notes:", self.notes)
        form.addRow("Field Session:", self.session)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Save
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self) -> dict[str, Any]:
        return {
            "region": self.region.text().strip() or None,
            "location": self.location.text().strip() or None,
            "environment": self.environment.text().strip() or None,
            "recording_date": self.recording_date.text().strip() or None,
            "recording_time": self.recording_time.text().strip() or None,
            "tags": normalize_tags(self.tags.text()),
            "notes": self.notes.toPlainText().strip(),
            "session_id": self.session.currentData(),
        }


class BulkRecordingEditorDialog(QDialog):
    def __init__(self, count: int, sessions: list[dict[str, Any]], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Bulk Edit Metadata")
        self.setMinimumWidth(440)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"Edit {count} selected recordings"))
        layout.addWidget(
            QLabel("Only checked fields get updated. Leave environment/notes alone here.")
        )

        form = QFormLayout()
        self.apply_region = QCheckBox("Apply")
        self.region = QLineEdit()
        self.apply_location = QCheckBox("Apply")
        self.location = QLineEdit()
        self.apply_session = QCheckBox("Apply")
        self.session = QComboBox()
        self.session.addItem("(none)", None)
        for session in sessions:
            self.session.addItem(session["name"], session["id"])
        self.apply_tags = QCheckBox("Apply")
        self.tags = QLineEdit()

        form.addRow(self.apply_region, self._labeled("Region", self.region))
        form.addRow(self.apply_location, self._labeled("Location", self.location))
        form.addRow(self.apply_session, self._labeled("Field Session", self.session))
        form.addRow(self.apply_tags, self._labeled("Tags", self.tags))
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Save
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    @staticmethod
    def _labeled(text: str, widget):
        from PySide6.QtWidgets import QHBoxLayout, QWidget

        host = QWidget()
        row = QHBoxLayout(host)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(QLabel(text + ":"))
        row.addWidget(widget, 1)
        return host

    def values(self) -> dict[str, Any]:
        return {
            "apply_region": self.apply_region.isChecked(),
            "region": self.region.text().strip() or None,
            "apply_location": self.apply_location.isChecked(),
            "location": self.location.text().strip() or None,
            "apply_session": self.apply_session.isChecked(),
            "session_id": self.session.currentData(),
            "apply_tags": self.apply_tags.isChecked(),
            "tags": normalize_tags(self.tags.text()),
        }
