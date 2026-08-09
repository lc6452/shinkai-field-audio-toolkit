"""Main window."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from audio.player import AudioPlayer
from database.repository import Repository
from services.library_service import LibraryService
from services.scene_service import SceneService
from ui.pages.field_sessions_page import FieldSessionsPage
from ui.pages.library_page import LibraryPage
from ui.pages.scene_builder_page import SceneBuilderPage


class MainWindow(QMainWindow):
    def __init__(
        self,
        project_root: Path,
        repo: Repository,
        library: LibraryService,
        scenes: SceneService,
        conn: sqlite3.Connection,
    ) -> None:
        super().__init__()
        self.project_root = project_root
        self.repo = repo
        self.library = library
        self.scenes = scenes
        self.conn = conn

        self.setWindowTitle("Shinkai Engine — Field Audio Toolkit")
        self.resize(1400, 850)

        self.library_player = AudioPlayer(self)
        self.scene_player = AudioPlayer(self)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        nav = QWidget()
        nav.setFixedWidth(180)
        nav_layout = QVBoxLayout(nav)
        nav_layout.setContentsMargins(0, 12, 0, 12)
        title = QLabel("NAVIGATION")
        title.setObjectName("navTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        nav_layout.addWidget(title)

        self.nav_list = QListWidget()
        self.nav_list.setObjectName("navList")
        for label in ("LIBRARY", "FIELD SESSIONS", "SCENE BUILDER"):
            self.nav_list.addItem(QListWidgetItem(label))
        self.nav_list.setCurrentRow(0)
        self.nav_list.currentRowChanged.connect(self._on_nav)
        nav_layout.addWidget(self.nav_list, 1)

        brand = QLabel("Shinkai Engine\nField Audio Toolkit")
        brand.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        brand.setStyleSheet("color: #7f8ba0; font-size: 11px;")
        nav_layout.addWidget(brand)
        credit = QLabel("Lucas Chang")
        credit.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        credit.setStyleSheet("color: #5f6a7a; font-size: 10px; margin-top: 4px;")
        nav_layout.addWidget(credit)
        layout.addWidget(nav)

        self.stack = QStackedWidget()
        self.library_page = LibraryPage(repo, library, self.library_player)
        self.sessions_page = FieldSessionsPage(repo)
        self.scene_page = SceneBuilderPage(repo, library, scenes, self.scene_player)
        self.stack.addWidget(self.library_page)
        self.stack.addWidget(self.sessions_page)
        self.stack.addWidget(self.scene_page)
        layout.addWidget(self.stack, 1)

        status = QStatusBar()
        self.setStatusBar(status)
        self.library_page.status_message.connect(status.showMessage)
        self.sessions_page.status_message.connect(status.showMessage)
        self.scene_page.status_message.connect(status.showMessage)
        status.showMessage("Ready")

    def _on_nav(self, index: int) -> None:
        if index < 0:
            return
        # don't leave audio running in the background when switching tabs
        if index != 0:
            self.library_player.stop()
        if index != 2:
            self.scene_player.stop()
        if index == 1:
            self.sessions_page.refresh()
        if index == 0:
            self.library_page.refresh()
        self.stack.setCurrentIndex(index)

    def closeEvent(self, event) -> None:  # noqa: N802
        self.library_player.shutdown()
        self.scene_player.shutdown()
        self.scene_page.shutdown()
        super().closeEvent(event)
