"""search / filter tests"""

from __future__ import annotations

from pathlib import Path

from database.database import initialize_database
from database.repository import Repository


def _seed(repo: Repository) -> None:
    samples = [
        ("tokyo_station_demo.wav", "Kanto", "Tokyo Station", "Station", "station,urban"),
        ("osaka_station_demo.wav", "Kansai", "Osaka", "Station", "station,urban"),
        ("kyoto_residential_evening_demo.wav", "Kansai", "Kyoto", "Residential", "residential,evening"),
        ("takao_forest_wind_demo.wav", "Kanto", "Mt. Takao", "Forest / Mountain", "forest,wind"),
        ("osaka_side_street_demo.wav", "Kansai", "Osaka", "Side street", "urban,quiet"),
    ]
    for filename, region, location, environment, tags in samples:
        repo.insert_recording(
            {
                "filename": filename,
                "original_path": f"/demo/{filename}",
                "file_hash": filename,
                "duration": 10.0,
                "sample_rate": 44100,
                "channels": 1,
                "file_size": 100,
                "region": region,
                "location": location,
                "environment": environment,
                "tags": tags,
                "notes": f"notes for {filename}",
                "session_id": None,
                "date_imported": "2026-06-01 00:00:00",
            }
        )


def test_filename_search(tmp_path: Path) -> None:
    conn = initialize_database(tmp_path / "lib.db")
    repo = Repository(conn)
    _seed(repo)
    rows = repo.search_recordings(query="station")
    names = {r["filename"] for r in rows}
    assert "tokyo_station_demo.wav" in names
    assert "osaka_station_demo.wav" in names
    assert "takao_forest_wind_demo.wav" not in names
    conn.close()


def test_tag_search(tmp_path: Path) -> None:
    conn = initialize_database(tmp_path / "lib.db")
    repo = Repository(conn)
    _seed(repo)
    rows = repo.search_recordings(query="forest")
    assert len(rows) == 1
    assert rows[0]["filename"] == "takao_forest_wind_demo.wav"
    conn.close()


def test_environment_search(tmp_path: Path) -> None:
    conn = initialize_database(tmp_path / "lib.db")
    repo = Repository(conn)
    _seed(repo)
    rows = repo.search_recordings(query="residential")
    assert len(rows) == 1
    assert rows[0]["environment"] == "Residential"
    conn.close()


def test_region_filter(tmp_path: Path) -> None:
    conn = initialize_database(tmp_path / "lib.db")
    repo = Repository(conn)
    _seed(repo)
    rows = repo.search_recordings(region="Kansai")
    locations = {r["location"] for r in rows}
    assert locations == {"Osaka", "Kyoto"}
    conn.close()


def test_combined_filters(tmp_path: Path) -> None:
    conn = initialize_database(tmp_path / "lib.db")
    repo = Repository(conn)
    _seed(repo)
    rows = repo.search_recordings(
        region="Kansai",
        location="Kyoto",
        environment="Residential",
    )
    assert len(rows) == 1
    assert rows[0]["filename"] == "kyoto_residential_evening_demo.wav"
    conn.close()
