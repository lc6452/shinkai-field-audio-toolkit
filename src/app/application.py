"""App startup + dark theme."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication, QMessageBox

from database.database import initialize_database
from database.repository import Repository
from services.library_service import LibraryService
from services.scene_service import SceneService
from ui.main_window import MainWindow
from utils.files import ensure_dir
from utils.logging import setup_logging

DARK_STYLE = """
QWidget {
    background-color: #1b1f27;
    color: #d7dde8;
    font-size: 13px;
}
QMainWindow, QDialog {
    background-color: #1b1f27;
}
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox, QDoubleSpinBox {
    background-color: #12161d;
    border: 1px solid #2f3745;
    border-radius: 4px;
    padding: 5px 8px;
    selection-background-color: #3a6ea5;
}
QComboBox::drop-down {
    border: none;
    width: 20px;
}
QPushButton {
    background-color: #2a3342;
    border: 1px solid #3a4558;
    border-radius: 4px;
    padding: 6px 12px;
}
QPushButton:hover {
    background-color: #344054;
}
QPushButton:pressed {
    background-color: #243041;
}
QPushButton:disabled {
    color: #7a8494;
    background-color: #222833;
}
QPushButton#primaryButton {
    background-color: #3a6ea5;
    border: 1px solid #4a82bc;
}
QPushButton#primaryButton:hover {
    background-color: #4580ba;
}
QListWidget, QTableWidget, QTreeWidget {
    background-color: #12161d;
    border: 1px solid #2f3745;
    border-radius: 4px;
    gridline-color: #2a3140;
    alternate-background-color: #161b24;
}
QHeaderView::section {
    background-color: #222833;
    border: none;
    border-right: 1px solid #2f3745;
    border-bottom: 1px solid #2f3745;
    padding: 6px;
}
QTabWidget::pane {
    border: 1px solid #2f3745;
}
QSplitter::handle {
    background-color: #2a3140;
}
QScrollBar:vertical {
    background: #12161d;
    width: 10px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: #3a4558;
    border-radius: 4px;
    min-height: 24px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
QLabel#navTitle {
    color: #9eb0c8;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 1px;
}
QListWidget#navList {
    background-color: #151922;
    border: none;
    border-right: 1px solid #2f3745;
    outline: none;
    padding-top: 8px;
}
QListWidget#navList::item {
    padding: 10px 14px;
    margin: 2px 8px;
    border-radius: 4px;
}
QListWidget#navList::item:selected {
    background-color: #2c4a6e;
    color: #e8eef7;
}
QFrame#detailsFrame, QFrame#panelFrame {
    background-color: #171b23;
    border: 1px solid #2f3745;
    border-radius: 6px;
}
QSlider::groove:horizontal {
    height: 4px;
    background: #2f3745;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    width: 12px;
    margin: -5px 0;
    background: #6ea0d4;
    border-radius: 6px;
}
QStatusBar {
    background-color: #151922;
    border-top: 1px solid #2f3745;
}
QToolTip {
    background-color: #222833;
    color: #d7dde8;
    border: 1px solid #3a4558;
}
"""


def run(project_root: Path) -> int:
    logger = setup_logging(project_root)
    ensure_dir(project_root / "data" / "demo_audio")
    ensure_dir(project_root / "data" / "exports" / "scenes")
    ensure_dir(project_root / "logs")

    db_path = project_root / "data" / "library.db"
    try:
        conn = initialize_database(db_path)
        logger.info("Database initialization: %s", db_path)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Database initialization failed")
        app = QApplication(sys.argv)
        QMessageBox.critical(None, "Database Error", f"Unable to open database:\n{exc}")
        return 1

    repo = Repository(conn)
    library = LibraryService(repo, project_root)
    scenes = SceneService(repo, project_root / "data" / "exports" / "scenes")

    app = QApplication(sys.argv)
    app.setApplicationName("Shinkai Field Audio Toolkit")
    app.setOrganizationName("Shinkai Engine")
    app.setApplicationDisplayName("Shinkai Engine — Field Audio Toolkit")
    app.setStyle("Fusion")
    app.setStyleSheet(DARK_STYLE)
    # Segoe UI looks fine on Windows
    font = QFont("Segoe UI", 10)
    app.setFont(font)

    window = MainWindow(project_root, repo, library, scenes, conn)
    window.show()
    code = app.exec()
    conn.close()
    return code
