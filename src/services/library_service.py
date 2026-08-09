"""Import / search / demo library / export."""

from __future__ import annotations

import csv
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from audio.metadata import MetadataError, extract_wav_metadata
from database.repository import Repository
from utils.files import collect_wav_files, normalize_tags

logger = logging.getLogger("shinkai")

_DEMO_NOTE = "Demo/synthetic audio — not a real field recording."
_SESSION_NOTE = "Demo session for trying the app."

DEMO_SESSIONS: list[dict[str, Any]] = [
    {
        "name": "Tokyo Urban Survey 01",
        "date": "2026-06-03",
        "region": "Kanto",
        "location": "Shibuya / Shinjuku",
        "description": "Busy city stuff around Shibuya/Shinjuku (demo)",
        "weather": "Clear",
        "notes": _SESSION_NOTE,
    },
    {
        "name": "Takao Natural Environment 01",
        "date": "2026-06-08",
        "region": "Kanto",
        "location": "Mt. Takao",
        "description": "Trails / forest around Takao (demo)",
        "weather": "Mild, breezy",
        "notes": _SESSION_NOTE,
    },
    {
        "name": "Yokohama Waterfront 01",
        "date": "2026-06-12",
        "region": "Kanto",
        "location": "Yokohama",
        "description": "Harbor / waterfront area (demo)",
        "weather": "Overcast",
        "notes": _SESSION_NOTE,
    },
    {
        "name": "Osaka Urban Survey 01",
        "date": "2026-06-18",
        "region": "Kansai",
        "location": "Osaka",
        "description": "Commercial streets / stations (demo)",
        "weather": "Warm",
        "notes": _SESSION_NOTE,
    },
    {
        "name": "Kyoto Environment Survey 01",
        "date": "2026-06-22",
        "region": "Kansai",
        "location": "Kyoto",
        "description": "Quieter streets + riverside (demo)",
        "weather": "Clear evening",
        "notes": _SESSION_NOTE,
    },
]

# cols: filename, session, region, location, environment, tags
_DEMO_ROWS = [
    ("tokyo_shibuya_crowd_demo.wav", "Tokyo Urban Survey 01", "Kanto", "Shibuya", "Dense urban", "urban,crowd,demo,synthetic"),
    ("tokyo_shibuya_traffic_demo.wav", "Tokyo Urban Survey 01", "Kanto", "Shibuya", "Dense urban", "urban,traffic,demo,synthetic"),
    ("tokyo_station_demo.wav", "Tokyo Urban Survey 01", "Kanto", "Tokyo Station", "Station", "station,urban,demo,synthetic"),
    ("takao_forest_wind_demo.wav", "Takao Natural Environment 01", "Kanto", "Mt. Takao", "Forest / Mountain", "forest,wind,outdoor,demo,synthetic"),
    ("takao_stream_demo.wav", "Takao Natural Environment 01", "Kanto", "Mt. Takao", "Forest / Mountain", "forest,stream,water,demo,synthetic"),
    ("takao_trail_demo.wav", "Takao Natural Environment 01", "Kanto", "Mt. Takao", "Forest / Mountain", "forest,trail,outdoor,demo,synthetic"),
    ("yokohama_waterfront_demo.wav", "Yokohama Waterfront 01", "Kanto", "Yokohama", "Urban / waterfront", "waterfront,harbor,demo,synthetic"),
    ("yokohama_station_demo.wav", "Yokohama Waterfront 01", "Kanto", "Yokohama", "Station", "station,urban,demo,synthetic"),
    ("yokohama_pedestrian_demo.wav", "Yokohama Waterfront 01", "Kanto", "Yokohama", "Pedestrian", "pedestrian,urban,demo,synthetic"),
    ("osaka_commercial_street_demo.wav", "Osaka Urban Survey 01", "Kansai", "Osaka", "Dense urban / commercial", "urban,commercial,demo,synthetic"),
    ("osaka_station_demo.wav", "Osaka Urban Survey 01", "Kansai", "Osaka", "Station", "station,urban,demo,synthetic"),
    ("osaka_side_street_demo.wav", "Osaka Urban Survey 01", "Kansai", "Osaka", "Side street", "urban,quiet,demo,synthetic"),
    ("kyoto_residential_evening_demo.wav", "Kyoto Environment Survey 01", "Kansai", "Kyoto", "Residential", "residential,evening,demo,synthetic"),
    ("kyoto_riverside_demo.wav", "Kyoto Environment Survey 01", "Kansai", "Kyoto", "Riverside", "riverside,quiet,demo,synthetic"),
    ("kyoto_station_demo.wav", "Kyoto Environment Survey 01", "Kansai", "Kyoto", "Station", "station,urban,demo,synthetic"),
]

DEMO_RECORDINGS: list[dict[str, Any]] = [
    {
        "filename": fn,
        "session": session,
        "region": region,
        "location": location,
        "environment": environment,
        "tags": tags,
        "notes": _DEMO_NOTE,
    }
    for fn, session, region, location, environment, tags in _DEMO_ROWS
]


class LibraryService:
    def __init__(self, repo: Repository, project_root: Path) -> None:
        self.repo = repo
        self.project_root = project_root
        self.demo_audio_dir = project_root / "data" / "demo_audio"
        self.exports_dir = project_root / "data" / "exports"

    def search(
        self,
        *,
        query: str = "",
        region: str = "",
        location: str = "",
        environment: str = "",
        tags: str = "",
        session_id: int | None = None,
    ) -> list[dict[str, Any]]:
        return self.repo.search_recordings(
            query=query,
            region=region,
            location=location,
            environment=environment,
            tags=tags,
            session_id=session_id,
        )

    def filter_options(self) -> dict[str, list[str]]:
        return {
            "region": self.repo.distinct_values("region"),
            "location": self.repo.distinct_values("location"),
            "environment": self.repo.distinct_values("environment"),
        }

    def import_paths(
        self,
        paths: list[Path],
        *,
        common: dict[str, Any] | None = None,
        recursive: bool = True,
        on_duplicate: Callable[[dict[str, Any], list[dict[str, Any]]], str] | None = None,
    ) -> dict[str, Any]:
        files = collect_wav_files(paths, recursive=recursive)
        common = common or {}
        imported = 0
        skipped = 0
        failed: list[str] = []
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

        for path in files:
            try:
                meta = extract_wav_metadata(path)
            except MetadataError as exc:
                logger.warning("Failed import: %s", exc)
                failed.append(str(path))
                continue

            existing = self.repo.find_by_hash(meta["file_hash"])
            if existing:
                logger.info("Duplicate warning: %s", path.name)
                action = "skip"
                if on_duplicate:
                    action = on_duplicate(meta, existing)
                if action != "import":
                    skipped += 1
                    continue

            row = {
                **meta,
                "region": common.get("region") or None,
                "location": common.get("location") or None,
                "environment": common.get("environment") or None,
                "tags": normalize_tags(common.get("tags")),
                "notes": "",
                "session_id": common.get("session_id"),
                "recording_date": None,
                "recording_time": None,
                "date_imported": now,
            }
            self.repo.insert_recording(row)
            imported += 1
            logger.info("Recording import: %s", path.name)

        return {
            "imported": imported,
            "skipped": skipped,
            "failed": failed,
            "total": len(files),
        }

    def ensure_demo_library(self) -> dict[str, int]:
        """Make sure demo sessions/files are in the db. Safe to click more than once."""
        session_ids: dict[str, int] = {}
        sessions_created = 0
        recordings_created = 0

        for spec in DEMO_SESSIONS:
            existing = self.repo.get_session_by_name(spec["name"])
            if existing:
                session_ids[spec["name"]] = int(existing["id"])
                # refresh dates/notes if I changed the demo catalog
                self.repo.update_session(int(existing["id"]), spec)
            else:
                sid = self.repo.insert_session(spec)
                session_ids[spec["name"]] = sid
                sessions_created += 1

        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        for spec in DEMO_RECORDINGS:
            path = self.demo_audio_dir / spec["filename"]
            if not path.is_file():
                logger.warning("Missing demo audio: %s", path)
                continue
            if self.repo.find_by_original_path(str(path.resolve())):
                continue
            try:
                meta = extract_wav_metadata(path)
            except MetadataError as exc:
                logger.warning("Failed demo import: %s", exc)
                continue
            row = {
                **meta,
                "region": spec["region"],
                "location": spec["location"],
                "environment": spec["environment"],
                "tags": normalize_tags(spec["tags"]),
                "notes": spec["notes"],
                "session_id": session_ids.get(spec["session"]),
                "recording_date": None,
                "recording_time": None,
                "date_imported": now,
            }
            self.repo.insert_recording(row)
            recordings_created += 1

        logger.info(
            "Demo library ready (sessions+=%s recordings+=%s)",
            sessions_created,
            recordings_created,
        )
        return {
            "sessions_created": sessions_created,
            "recordings_created": recordings_created,
        }

    def export_csv(self, destination: Path) -> Path:
        rows = self.repo.search_recordings()
        destination.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = [
            "Filename",
            "Original Path",
            "Region",
            "Location",
            "Environment",
            "Recording Date",
            "Recording Time",
            "Duration",
            "Sample Rate",
            "Channels",
            "File Size",
            "Tags",
            "Session",
            "Date Imported",
        ]
        with destination.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            for row in rows:
                writer.writerow(
                    {
                        "Filename": row.get("filename"),
                        "Original Path": row.get("original_path"),
                        "Region": row.get("region") or "",
                        "Location": row.get("location") or "",
                        "Environment": row.get("environment") or "",
                        "Recording Date": row.get("recording_date") or "",
                        "Recording Time": row.get("recording_time") or "",
                        "Duration": row.get("duration") if row.get("duration") is not None else "",
                        "Sample Rate": row.get("sample_rate") or "",
                        "Channels": row.get("channels") or "",
                        "File Size": row.get("file_size") or "",
                        "Tags": row.get("tags") or "",
                        "Session": row.get("session_name") or "",
                        "Date Imported": row.get("date_imported") or "",
                    }
                )
        logger.info("Metadata export CSV: %s", destination)
        return destination

    def export_json(self, destination: Path) -> Path:
        rows = self.repo.search_recordings()
        payload = [
            {
                "Filename": row.get("filename"),
                "Region": row.get("region") or "",
                "Location": row.get("location") or "",
                "Environment": row.get("environment") or "",
                "Recording Date": row.get("recording_date") or "",
                "Tags": row.get("tags") or "",
                "Session": row.get("session_name") or "",
            }
            for row in rows
        ]
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        logger.info("Metadata export JSON: %s", destination)
        return destination
