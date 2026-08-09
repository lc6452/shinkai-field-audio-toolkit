"""Import dialog (shared metadata for a batch)."""

from __future__ import annotations

from typing import Any

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
)


class ImportDialog(QDialog):
    def __init__(
        self,
        file_count: int,
        sessions: list[dict[str, Any]],
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Import Recordings")
        self.setMinimumWidth(420)

        layout = QVBoxLayout(self)
        heading = QLabel(f"Import {file_count} recordings")
        heading.setStyleSheet("font-weight: 600; font-size: 15px;")
        layout.addWidget(heading)
        layout.addWidget(
            QLabel("Same metadata gets applied to all of these:")
        )

        form = QFormLayout()
        self.session = QComboBox()
        self.session.addItem("(none)", None)
        for session in sessions:
            self.session.addItem(session["name"], session["id"])
        self.region = QLineEdit()
        self.location = QLineEdit()
        self.environment = QLineEdit()
        self.tags = QLineEdit()
        self.tags.setPlaceholderText("outdoor, forest")
        form.addRow("Field Session:", self.session)
        form.addRow("Region:", self.region)
        form.addRow("Location:", self.location)
        form.addRow("Environment:", self.environment)
        form.addRow("Common Tags:", self.tags)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Ok
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Import")
        buttons.button(QDialogButtonBox.StandardButton.Ok).setObjectName("primaryButton")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self) -> dict[str, Any]:
        return {
            "session_id": self.session.currentData(),
            "region": self.region.text().strip() or None,
            "location": self.location.text().strip() or None,
            "environment": self.environment.text().strip() or None,
            "tags": self.tags.text().strip(),
        }
