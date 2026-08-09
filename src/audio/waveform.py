"""Load audio for the waveform view."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf


class WaveformError(Exception):
    pass


def load_waveform(path: Path, max_points: int = 4000) -> tuple[np.ndarray, np.ndarray, float]:
    """times, amplitudes, duration (downsampled)"""
    path = Path(path)
    if not path.is_file():
        raise WaveformError(f"File not found: {path}")
    try:
        data, sample_rate = sf.read(str(path), always_2d=True, dtype="float32")
    except Exception as exc:  # noqa: BLE001
        raise WaveformError(f"Unable to load waveform: {path}") from exc

    # stereo -> mono for the plot
    mono = data.mean(axis=1)
    duration = float(len(mono) / sample_rate) if sample_rate else 0.0
    if len(mono) == 0:
        return np.array([0.0]), np.array([0.0]), 0.0

    # don't plot every sample — long takes get huge
    if len(mono) > max_points:
        bucket = int(np.ceil(len(mono) / max_points))
        usable = (len(mono) // bucket) * bucket
        reshaped = mono[:usable].reshape(-1, bucket)
        # take peak in each chunk so short hits don't disappear
        peaks = reshaped[np.arange(reshaped.shape[0]), np.abs(reshaped).argmax(axis=1)]
        amplitudes = peaks
    else:
        amplitudes = mono

    times = np.linspace(0.0, duration, num=len(amplitudes), endpoint=False)
    return times, amplitudes.astype(np.float32), duration
