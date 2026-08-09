"""Save/load scene JSON + get paths ready for mix."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from audio.mixer import MixerError, mix_layers
from database.repository import Repository

logger = logging.getLogger("shinkai")


class SceneService:
    def __init__(self, repo: Repository, scenes_dir: Path) -> None:
        self.repo = repo
        self.scenes_dir = scenes_dir
        self.scenes_dir.mkdir(parents=True, exist_ok=True)

    def list_scenes(self) -> list[Path]:
        return sorted(self.scenes_dir.glob("*.json"))

    def save_scene(self, name: str, layers: list[dict[str, Any]]) -> Path:
        safe = "".join(ch if ch.isalnum() or ch in ("-", "_", " ") else "_" for ch in name)
        safe = safe.strip().replace(" ", "_") or "scene"
        path = self.scenes_dir / f"{safe}.json"
        payload = {
            "name": name,
            "created": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "layers": [
                {
                    "recording_id": layer["recording_id"],
                    "filename": layer["filename"],
                    "volume": float(layer.get("volume", 1.0)),
                    "mute": bool(layer.get("mute", False)),
                }
                for layer in layers
            ],
        }
        path.write_text(json.dumps(payload, indent=4) + "\n", encoding="utf-8")
        logger.info("Scene save: %s", path)
        return path

    def load_scene(self, path: Path) -> dict[str, Any]:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"Invalid scene JSON: {path}") from exc
        if not isinstance(data, dict) or "layers" not in data:
            raise ValueError(f"Invalid scene structure: {path}")
        return data

    def resolve_layers_for_mix(self, layers: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
        resolved: list[dict[str, Any]] = []
        warnings: list[str] = []
        for layer in layers:
            recording_id = layer.get("recording_id")
            recording = self.repo.get_recording(int(recording_id)) if recording_id is not None else None
            if recording is None:
                warnings.append(f"Skipped: missing recording id {recording_id}")
                continue
            path = Path(recording["original_path"])
            if not path.is_file():
                warnings.append(f"Skipped: missing file ({recording['filename']})")
                continue
            resolved.append(
                {
                    "recording_id": recording["id"],
                    "filename": recording["filename"],
                    "path": path,
                    "volume": float(layer.get("volume", 1.0)),
                    "mute": bool(layer.get("mute", False)),
                }
            )
        return resolved, warnings

    def build_preview(
        self, layers: list[dict[str, Any]]
    ) -> tuple[Any, int, list[str]]:
        resolved, warnings = self.resolve_layers_for_mix(layers)
        if not resolved:
            raise MixerError("No playable layers in scene")
        audio, rate, skips = mix_layers(resolved)
        return audio, rate, warnings + skips
