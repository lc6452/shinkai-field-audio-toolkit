"""Sessions tab."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from database.repository import Repository
from ui.dialogs.session_editor import SessionEditorDialog
from ui.widgets.recording_table import RecordingTable


class FieldSessionsPage(QWidget):
    status_message = Signal(str)

    def __init__(self, repo: Repository, parent=None) -> None:
        super().__init__(parent)
        self.repo = repo

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        buttons = QHBoxLayout()
        self.new_btn = QPushButton("New Session")
        self.edit_btn = QPushButton("Edit Session")
        self.delete_btn = QPushButton("Delete Session")
        self.new_btn.setObjectName("primaryButton")
        self.new_btn.clicked.connect(self._new_session)
        self.edit_btn.clicked.connect(self._edit_session)
        self.delete_btn.clicked.connect(self._delete_session)
        buttons.addWidget(self.new_btn)
        buttons.addWidget(self.edit_btn)
        buttons.addWidget(self.delete_btn)
        buttons.addStretch(1)
        root.addLayout(buttons)

        splitter = QSplitter()
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(QLabel("Sessions"))
        self.session_list = QListWidget()
        self.session_list.currentItemChanged.connect(self._on_session_selected)
        left_layout.addWidget(self.session_list)
        splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        self.session_info = QTextEdit()
        self.session_info.setReadOnly(True)
        self.session_info.setMaximumHeight(140)
        right_layout.addWidget(self.session_info)
        right_layout.addWidget(QLabel("Recordings in session"))
        self.table = RecordingTable()
        right_layout.addWidget(self.table)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        root.addWidget(splitter, 1)

        self.refresh()

    def refresh(self) -> None:
        current_id = self._current_session_id()
        self.session_list.clear()
        for session in self.repo.list_sessions():
            item = QListWidgetItem(session["name"])
            item.setData(Qt.ItemDataRole.UserRole, session)
            self.session_list.addItem(item)
        if current_id is not None:
            for i in range(self.session_list.count()):
                item = self.session_list.item(i)
                data = item.data(Qt.ItemDataRole.UserRole)
                if data and int(data["id"]) == current_id:
                    self.session_list.setCurrentItem(item)
                    break
        elif self.session_list.count():
            self.session_list.setCurrentRow(0)
        self.status_message.emit(f"{self.session_list.count()} sessions")

    def _current_session_id(self) -> int | None:
        item = self.session_list.currentItem()
        if not item:
            return None
        data = item.data(Qt.ItemDataRole.UserRole)
        return int(data["id"]) if data else None

    def _current_session(self) -> dict[str, Any] | None:
        item = self.session_list.currentItem()
        if not item:
            return None
        return item.data(Qt.ItemDataRole.UserRole)

    def _on_session_selected(self, current: QListWidgetItem | None, _previous) -> None:
        if current is None:
            self.session_info.clear()
            self.table.set_recordings([])
            return
        session = current.data(Qt.ItemDataRole.UserRole)
        lines = [
            f"Name: {session.get('name') or ''}",
            f"Date: {session.get('date') or '—'}",
            f"Region: {session.get('region') or '—'}",
            f"Location: {session.get('location') or '—'}",
            f"Weather: {session.get('weather') or '—'}",
            "",
            session.get("description") or "",
            "",
            session.get("notes") or "",
        ]
        self.session_info.setPlainText("\n".join(lines).strip())
        rows = self.repo.list_recordings_for_session(int(session["id"]))
        self.table.set_recordings(rows)

    def _new_session(self) -> None:
        dialog = SessionEditorDialog(parent=self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return
        values = dialog.values()
        if not values["name"]:
            QMessageBox.warning(self, "New Session", "Name is required.")
            return
        self.repo.insert_session(values)
        self.refresh()

    def _edit_session(self) -> None:
        session = self._current_session()
        if not session:
            return
        dialog = SessionEditorDialog(session, self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return
        values = dialog.values()
        if not values["name"]:
            QMessageBox.warning(self, "Edit Session", "Name is required.")
            return
        self.repo.update_session(int(session["id"]), values)
        self.refresh()

    def _delete_session(self) -> None:
        session = self._current_session()
        if not session:
            return
        answer = QMessageBox.question(
            self,
            "Delete Session",
            (
                f"Delete \"{session['name']}\"?\n\n"
                "Recordings stay in the library — they just won't be linked to this session."
            ),
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.repo.delete_session(int(session["id"]))
        self.refresh()
