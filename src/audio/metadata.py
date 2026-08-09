"""Pull basic info out of a WAV + hash it."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import soundfile as sf

from utils.files import sha256_file


class MetadataError(Exception):
    """Couldn't read the wav."""


def extract_wav_metadata(path: Path) -> dict[str, Any]:
    path = Path(path)
    if not path.is_file():
        raise MetadataError(f"File not found: {path}")
    try:
        info = sf.info(str(path))
    except Exception as exc:  # noqa: BLE001
        raise MetadataError(f"Unable to read WAV metadata: {path}") from exc

    try:
        file_hash = sha256_file(path)
    except OSError as exc:
        raise MetadataError(f"Unable to hash file: {path}") from exc

    return {
        "filename": path.name,
        "original_path": str(path.resolve()),
        "file_hash": file_hash,
        "duration": float(info.duration),
        "sample_rate": int(info.samplerate),
        "channels": int(info.channels),
        "file_size": path.stat().st_size,
    }
