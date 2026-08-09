"""Small file helpers."""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path


SUPPORTED_EXTENSIONS = {".wav", ".WAV"}


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def is_wav_file(path: Path) -> bool:
    return path.is_file() and path.suffix in SUPPORTED_EXTENSIONS


def collect_wav_files(paths: list[Path], recursive: bool = True) -> list[Path]:
    found: list[Path] = []
    for path in paths:
        if path.is_file() and is_wav_file(path):
            found.append(path.resolve())
        elif path.is_dir():
            pattern = "**/*" if recursive else "*"
            for candidate in sorted(path.glob(pattern)):
                if is_wav_file(candidate):
                    found.append(candidate.resolve())
    # same file can show up twice if they pick overlapping paths
    seen: set[str] = set()
    unique: list[Path] = []
    for item in found:
        key = str(item).lower()
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def normalize_tags(raw: str | None) -> str:
    if not raw:
        return ""
    parts = [part.strip() for part in raw.split(",")]
    cleaned = [part for part in parts if part]
    # keep first spelling, ignore "Wind" vs "wind"
    seen: set[str] = set()
    result: list[str] = []
    for part in cleaned:
        key = part.lower()
        if key not in seen:
            seen.add(key)
            result.append(part)
    return ",".join(result)


def format_duration(seconds: float | None) -> str:
    if seconds is None:
        return "—"
    total = max(0, int(round(seconds)))
    minutes, secs = divmod(total, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def format_file_size(size: int | None) -> str:
    if size is None:
        return "—"
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            if unit == "B":
                return f"{int(value)} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{size} B"


def reveal_in_file_manager(path: Path) -> None:
    """Show the file in Explorer / Finder if we can."""
    path = path.resolve()
    if not path.exists():
        raise FileNotFoundError(str(path))
    if sys.platform.startswith("win"):
        subprocess.run(["explorer", "/select,", str(path)], check=False)
    elif sys.platform == "darwin":
        subprocess.run(["open", "-R", str(path)], check=False)
    else:
        subprocess.run(["xdg-open", str(path.parent)], check=False)


def open_containing_folder(path: Path) -> None:
    folder = path.resolve().parent
    if not folder.exists():
        raise FileNotFoundError(str(folder))
    if sys.platform.startswith("win"):
        os.startfile(folder)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.run(["open", str(folder)], check=False)
    else:
        subprocess.run(["xdg-open", str(folder)], check=False)
