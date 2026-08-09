"""SQLite setup."""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    date TEXT,
    region TEXT,
    location TEXT,
    description TEXT,
    weather TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS recordings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    original_path TEXT NOT NULL,
    file_hash TEXT NOT NULL,
    duration REAL,
    sample_rate INTEGER,
    channels INTEGER,
    file_size INTEGER,
    region TEXT,
    location TEXT,
    environment TEXT,
    recording_date TEXT,
    recording_time TEXT,
    tags TEXT,
    notes TEXT,
    session_id INTEGER REFERENCES sessions(id) ON DELETE SET NULL,
    date_imported TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_recordings_region ON recordings(region);
CREATE INDEX IF NOT EXISTS idx_recordings_location ON recordings(location);
CREATE INDEX IF NOT EXISTS idx_recordings_environment ON recordings(environment);
CREATE INDEX IF NOT EXISTS idx_recordings_session_id ON recordings(session_id);
CREATE INDEX IF NOT EXISTS idx_recordings_file_hash ON recordings(file_hash);
"""


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database(db_path: Path) -> sqlite3.Connection:
    conn = connect(db_path)
    conn.executescript(SCHEMA_SQL)
    conn.commit()
    return conn
