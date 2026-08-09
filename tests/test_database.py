"""db tests"""

from __future__ import annotations

from pathlib import Path

from database.database import initialize_database
from database.repository import Repository


def test_database_creation(tmp_path: Path) -> None:
    db = tmp_path / "test.db"
    conn = initialize_database(db)
    tables = {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    }
    assert "sessions" in tables
    assert "recordings" in tables
    # make sure FKs are actually on
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    conn.close()


def test_session_and_recording_insert(tmp_path: Path) -> None:
    conn = initialize_database(tmp_path / "test.db")
    repo = Repository(conn)
    sid = repo.insert_session(
        {
            "name": "Takao Natural Environment 01",
            "date": "2026-06-08",
            "region": "Kanto",
            "location": "Mt. Takao",
            "description": "demo",
            "weather": "Mild",
            "notes": "",
        }
    )
    rid = repo.insert_recording(
        {
            "filename": "takao_forest_wind_demo.wav",
            "original_path": str(tmp_path / "takao_forest_wind_demo.wav"),
            "file_hash": "abc123",
            "duration": 12.5,
            "sample_rate": 44100,
            "channels": 1,
            "file_size": 1000,
            "region": "Kanto",
            "location": "Mt. Takao",
            "environment": "Forest / Mountain",
            "tags": "forest,wind",
            "notes": "",
            "session_id": sid,
            "date_imported": "2026-06-01 00:00:00",
        }
    )
    recording = repo.get_recording(rid)
    assert recording is not None
    assert recording["session_id"] == sid
    assert recording["session_name"] == "Takao Natural Environment 01"
    conn.close()


def test_foreign_key_set_null_on_session_delete(tmp_path: Path) -> None:
    conn = initialize_database(tmp_path / "test.db")
    repo = Repository(conn)
    sid = repo.insert_session(
        {
            "name": "Temp Session",
            "date": None,
            "region": "Kanto",
            "location": "Shibuya",
            "description": None,
            "weather": None,
            "notes": None,
        }
    )
    rid = repo.insert_recording(
        {
            "filename": "a.wav",
            "original_path": "/tmp/a.wav",
            "file_hash": "hash",
            "duration": 1.0,
            "sample_rate": 44100,
            "channels": 1,
            "file_size": 10,
            "region": "Kanto",
            "location": "Shibuya",
            "environment": "Urban",
            "tags": "",
            "notes": "",
            "session_id": sid,
            "date_imported": "2026-06-01 00:00:00",
        }
    )
    repo.delete_session(sid)
    recording = repo.get_recording(rid)
    assert recording is not None
    assert recording["session_id"] is None
    conn.close()


def test_file_hash_not_unique(tmp_path: Path) -> None:
    conn = initialize_database(tmp_path / "test.db")
    repo = Repository(conn)
    for i in range(2):
        repo.insert_recording(
            {
                "filename": f"a{i}.wav",
                "original_path": f"/tmp/a{i}.wav",
                "file_hash": "samehash",
                "duration": 1.0,
                "sample_rate": 44100,
                "channels": 1,
                "file_size": 10,
                "region": None,
                "location": None,
                "environment": None,
                "tags": "",
                "notes": "",
                "session_id": None,
                "date_imported": "2026-06-01 00:00:00",
            }
        )
    assert len(repo.find_by_hash("samehash")) == 2
    conn.close()
