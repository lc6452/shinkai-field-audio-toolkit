"""metadata / hash tests"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf

from audio.metadata import extract_wav_metadata
from database.database import initialize_database
from database.repository import Repository
from utils.files import sha256_file


def _write_wav(path: Path, seconds: float = 1.0, rate: int = 44100) -> None:
    n = int(seconds * rate)
    audio = (np.sin(2 * np.pi * 440 * np.arange(n) / rate) * 0.2).astype(np.float32)
    sf.write(str(path), audio, rate, subtype="PCM_16")


def test_wav_metadata_extraction(tmp_path: Path) -> None:
    path = tmp_path / "tone.wav"
    _write_wav(path, seconds=1.5)
    meta = extract_wav_metadata(path)
    assert meta["filename"] == "tone.wav"
    assert meta["sample_rate"] == 44100
    assert meta["channels"] == 1
    assert abs(meta["duration"] - 1.5) < 0.05
    assert meta["file_size"] > 0
    assert len(meta["file_hash"]) == 64


def test_sha256_stable(tmp_path: Path) -> None:
    path = tmp_path / "tone.wav"
    _write_wav(path)
    assert sha256_file(path) == sha256_file(path)


def test_duplicate_detection(tmp_path: Path) -> None:
    path = tmp_path / "tone.wav"
    _write_wav(path)
    meta = extract_wav_metadata(path)
    conn = initialize_database(tmp_path / "lib.db")
    repo = Repository(conn)
    assert repo.find_by_hash(meta["file_hash"]) == []
    repo.insert_recording(
        {
            **meta,
            "region": None,
            "location": None,
            "environment": None,
            "tags": "",
            "notes": "",
            "session_id": None,
            "date_imported": "2026-06-01 00:00:00",
        }
    )
    found = repo.find_by_hash(meta["file_hash"])
    assert len(found) == 1
    assert found[0]["filename"] == "tone.wav"
    conn.close()
