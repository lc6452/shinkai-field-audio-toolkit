"""Scene preview mixer."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf


class MixerError(Exception):
    pass


def _to_mono(data: np.ndarray) -> np.ndarray:
    if data.ndim == 1:
        return data.astype(np.float32, copy=False)
    return data.mean(axis=1).astype(np.float32)


def mix_layers(
    layers: list[dict[str, Any]],
) -> tuple[np.ndarray, int, list[str]]:
    """Mix layers that share the same sample rate. Returns audio, rate, skip notes."""
    if not layers:
        raise MixerError("No layers to mix")

    active: list[tuple[np.ndarray, float]] = []
    skips: list[str] = []
    target_rate: int | None = None

    for layer in layers:
        if layer.get("mute"):
            continue
        path = Path(layer["path"])
        name = layer.get("filename") or path.name
        if not path.is_file():
            skips.append(f"Skipped: missing file ({name})")
            continue
        try:
            data, rate = sf.read(str(path), always_2d=True, dtype="float32")
        except Exception:  # noqa: BLE001
            skips.append(f"Skipped: unreadable file ({name})")
            continue

        rate = int(rate)
        if target_rate is None:
            target_rate = rate
        elif rate != target_rate:
            skips.append(f"Skipped: sample rate mismatch ({name})")
            continue

        mono = _to_mono(data)
        volume = float(layer.get("volume", 1.0))
        active.append((mono * volume, volume))

    if target_rate is None or not active:
        raise MixerError("No compatible layers available for preview")

    max_len = max(len(audio) for audio, _ in active)
    mix = np.zeros(max_len, dtype=np.float32)
    for audio, _ in active:
        mix[: len(audio)] += audio

    peak = float(np.max(np.abs(mix))) if mix.size else 0.0
    if peak > 1.0:
        mix /= peak

    return mix, target_rate, skips
