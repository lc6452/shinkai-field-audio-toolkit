"""Recording table."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidget, QTableWidgetItem

from utils.files import format_duration


COLUMNS = [
    ("Filename", "filename"),
    ("Region", "region"),
    ("Location", "location"),
    ("Environment", "environment"),
    ("Duration", "duration"),
    ("Recorded", "recording_date"),
    ("Tags", "tags"),
]


class RecordingTable(QTableWidget):
    selection_changed = Signal(list)  # selected rows

    def __init__(self, parent=None) -> None:
        super().__init__(0, len(COLUMNS), parent)
        self.setHorizontalHeaderLabels([c[0] for c in COLUMNS])
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setAlternatingRowColors(True)
        self.setSortingEnabled(True)
        self.verticalHeader().setVisible(False)
        self.horizontalHeader().setStretchLastSection(True)
        self.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self._rows: list[dict[str, Any]] = []
        self.itemSelectionChanged.connect(self._emit_selection)

    def set_recordings(self, rows: list[dict[str, Any]]) -> None:
        self.setSortingEnabled(False)
        self._rows = rows
        self.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, (_, key) in enumerate(COLUMNS):
                value = row.get(key)
                if key == "duration":
                    text = format_duration(value)
                    item = QTableWidgetItem(text)
                    item.setData(Qt.ItemDataRole.UserRole + 1, float(value or 0))
                else:
                    text = "" if value is None else str(value)
                    item = QTableWidgetItem(text)
                item.setData(Qt.ItemDataRole.UserRole, row.get("id"))
                self.setItem(r, c, item)
        self.setSortingEnabled(True)
        self.clearSelection()

    def selected_recordings(self) -> list[dict[str, Any]]:
        ids: list[int] = []
        for index in self.selectionModel().selectedRows():
            item = self.item(index.row(), 0)
            if item is None:
                continue
            rid = item.data(Qt.ItemDataRole.UserRole)
            if rid is not None:
                ids.append(int(rid))
        by_id = {int(r["id"]): r for r in self._rows}
        return [by_id[i] for i in ids if i in by_id]

    def select_by_id(self, recording_id: int) -> None:
        for row in range(self.rowCount()):
            item = self.item(row, 0)
            if item and int(item.data(Qt.ItemDataRole.UserRole)) == recording_id:
                self.selectRow(row)
                return

    def _emit_selection(self) -> None:
        self.selection_changed.emit(self.selected_recordings())
