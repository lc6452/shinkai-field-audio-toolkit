"""New / edit session."""

from __future__ import annotations

from typing import Any

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QTextEdit,
    QVBoxLayout,
)


class SessionEditorDialog(QDialog):
    def __init__(self, session: dict[str, Any] | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Edit Session" if session else "New Session")
        self.setMinimumWidth(440)
        session = session or {}

        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.name = QLineEdit(session.get("name") or "")
        self.date = QLineEdit(session.get("date") or "")
        self.date.setPlaceholderText("YYYY-MM-DD")
        self.region = QLineEdit(session.get("region") or "")
        self.location = QLineEdit(session.get("location") or "")
        self.description = QTextEdit()
        self.description.setPlainText(session.get("description") or "")
        self.description.setMaximumHeight(80)
        self.weather = QLineEdit(session.get("weather") or "")
        self.notes = QTextEdit()
        self.notes.setPlainText(session.get("notes") or "")
        self.notes.setMaximumHeight(80)

        form.addRow("Name:", self.name)
        form.addRow("Date:", self.date)
        form.addRow("Region:", self.region)
        form.addRow("General Location:", self.location)
        form.addRow("Description:", self.description)
        form.addRow("Weather:", self.weather)
        form.addRow("Notes:", self.notes)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Save
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self) -> dict[str, Any]:
        return {
            "name": self.name.text().strip(),
            "date": self.date.text().strip() or None,
            "region": self.region.text().strip() or None,
            "location": self.location.text().strip() or None,
            "description": self.description.toPlainText().strip() or None,
            "weather": self.weather.text().strip() or None,
            "notes": self.notes.toPlainText().strip() or None,
        }
