"""Fake demo WAVs for clicking around the UI.

Not real recordings. Run from project root:
    python scripts/generate_demo_audio.py
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "demo_audio"
SAMPLE_RATE = 44100


def _envelope(n: int, attack: float = 0.04, release: float = 0.12) -> np.ndarray:
    env = np.ones(n, dtype=np.float32)
    a = max(1, int(attack * n))
    r = max(1, int(release * n))
    env[:a] = np.linspace(0, 1, a, dtype=np.float32)
    env[-r:] = np.linspace(1, 0, r, dtype=np.float32)
    return env


def _one_pole_lp(signal: np.ndarray, alpha: float) -> np.ndarray:
    # basic lowpass, good enough here
    out = np.empty_like(signal, dtype=np.float32)
    acc = 0.0
    a = float(alpha)
    for i, sample in enumerate(signal):
        acc += a * (float(sample) - acc)
        out[i] = acc
    return out


def _highpass(signal: np.ndarray, alpha: float) -> np.ndarray:
    return (signal - _one_pole_lp(signal, alpha)).astype(np.float32)


def _band(signal: np.ndarray, low_alpha: float, high_alpha: float) -> np.ndarray:
    return _one_pole_lp(_highpass(signal, high_alpha), low_alpha)


def _normalize(audio: np.ndarray, peak: float = 0.85) -> np.ndarray:
    m = float(np.max(np.abs(audio))) or 1.0
    return (audio / m * peak).astype(np.float32)


def _place(dst: np.ndarray, start: int, chunk: np.ndarray) -> None:
    end = min(len(dst), start + len(chunk))
    if start >= len(dst) or end <= start:
        return
    dst[start:end] += chunk[: end - start]


def _tone(freq: float, dur: float, amp: float = 0.2, decay: float = 3.0) -> np.ndarray:
    n = max(1, int(dur * SAMPLE_RATE))
    t = np.arange(n) / SAMPLE_RATE
    return (amp * np.sin(2 * np.pi * freq * t) * np.exp(-decay * t)).astype(np.float32)


def _soft_noise(rng: np.random.Generator, n: int, scale: float = 1.0) -> np.ndarray:
    return (rng.normal(0, scale, n)).astype(np.float32)


# each of these just tries to sound vaguely like the label


def synth_crowd(rng: np.random.Generator, seconds: float) -> np.ndarray:
    n = int(seconds * SAMPLE_RATE)
    t = np.arange(n) / SAMPLE_RATE
    bed = _band(_soft_noise(rng, n, 0.55), low_alpha=0.12, high_alpha=0.015)
    # swell the crowd a bit so it isn't flat
    bed *= (0.55 + 0.45 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t))).astype(np.float32)
    voices = np.zeros(n, dtype=np.float32)
    for _ in range(int(seconds * 5)):
        pos = int(rng.integers(0, max(1, n - SAMPLE_RATE)))
        dur = float(rng.uniform(0.15, 0.45))
        f0 = float(rng.uniform(180, 420))
        burst = _tone(f0, dur, amp=0.08, decay=4.0)
        burst += 0.5 * _tone(f0 * 1.5, dur, amp=0.05, decay=5.0)
        burst *= _soft_noise(rng, len(burst), 0.35) + 0.7
        _place(voices, pos, burst.astype(np.float32))
    return _normalize((bed * 0.75 + voices) * _envelope(n))


def synth_traffic(rng: np.random.Generator, seconds: float) -> np.ndarray:
    n = int(seconds * SAMPLE_RATE)
    t = np.arange(n) / SAMPLE_RATE
    rumble = (
        0.22 * np.sin(2 * np.pi * 42 * t)
        + 0.12 * np.sin(2 * np.pi * 63 * t + 0.7)
        + 0.06 * np.sin(2 * np.pi * 95 * t + 1.2)
    ).astype(np.float32)
    rumble += _one_pole_lp(_soft_noise(rng, n, 0.25), 0.02) * 0.5
    passbys = np.zeros(n, dtype=np.float32)
    for start_s in np.linspace(1.5, max(2.0, seconds - 2.0), num=max(2, int(seconds // 4))):
        center = int(start_s * SAMPLE_RATE)
        width = int(1.8 * SAMPLE_RATE)
        i0 = max(0, center - width // 2)
        i1 = min(n, center + width // 2)
        tt = (np.arange(i1 - i0) - (center - i0)) / SAMPLE_RATE
        # kinda like a car going by
        freq = 220 + 180 * np.tanh(tt * 1.2)
        amp = 0.28 * np.exp(-((tt * 1.4) ** 2))
        whoosh = amp * np.sin(2 * np.pi * np.cumsum(freq) / SAMPLE_RATE)
        noise = _one_pole_lp(_soft_noise(rng, i1 - i0, 0.4), 0.08) * amp
        passbys[i0:i1] += (whoosh + noise).astype(np.float32)
    return _normalize((rumble * 0.55 + passbys) * _envelope(n))


def synth_station(rng: np.random.Generator, seconds: float) -> np.ndarray:
    n = int(seconds * SAMPLE_RATE)
    bed = _band(_soft_noise(rng, n, 0.35), low_alpha=0.06, high_alpha=0.01)
    # fake echo so it feels a bit like a hall
    echo = np.zeros(n, dtype=np.float32)
    for delay_ms, gain in ((45, 0.35), (95, 0.2), (160, 0.12)):
        d = int(delay_ms * SAMPLE_RATE / 1000)
        if d < n:
            echo[d:] += bed[:-d] * gain
    bed = bed * 0.7 + echo

    chime = np.zeros(n, dtype=np.float32)
    melody = [784.0, 988.0, 1175.0, 988.0]
    for announce_at in (0.8, max(1.5, seconds * 0.55)):
        t0 = int(announce_at * SAMPLE_RATE)
        for i, freq in enumerate(melody):
            note = _tone(freq, 0.35, amp=0.18, decay=2.8)
            _place(chime, t0 + int(i * 0.28 * SAMPLE_RATE), note)
    return _normalize((bed * 0.45 + chime) * _envelope(n))


def synth_wind(rng: np.random.Generator, seconds: float) -> np.ndarray:
    n = int(seconds * SAMPLE_RATE)
    t = np.arange(n) / SAMPLE_RATE
    air = _one_pole_lp(_soft_noise(rng, n, 0.7), 0.012)
    air += _highpass(_soft_noise(rng, n, 0.25), 0.05) * 0.25
    gust = 0.35 + 0.65 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.08 * t + 0.4))
    gust *= 0.7 + 0.3 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.23 * t))
    rustle = np.zeros(n, dtype=np.float32)
    for _ in range(int(seconds * 6)):
        pos = int(rng.integers(0, n - 300))
        tick = _highpass(_soft_noise(rng, 300, 0.5), 0.2) * np.hanning(300)
        _place(rustle, pos, tick.astype(np.float32) * 0.35)
    return _normalize((air * gust.astype(np.float32) + rustle) * _envelope(n, 0.12, 0.2))


def synth_stream(rng: np.random.Generator, seconds: float) -> np.ndarray:
    n = int(seconds * SAMPLE_RATE)
    flow = _highpass(_soft_noise(rng, n, 0.55), 0.08)
    flow = _one_pole_lp(flow, 0.35)
    bubbles = np.zeros(n, dtype=np.float32)
    for _ in range(int(seconds * 22)):
        pos = int(rng.integers(0, n - 120))
        length = int(rng.integers(40, 120))
        f = float(rng.uniform(600, 1800))
        drip = _tone(f, length / SAMPLE_RATE, amp=0.1, decay=18.0)
        _place(bubbles, pos, drip)
    return _normalize((flow * 0.65 + bubbles) * _envelope(n))


def synth_trail(rng: np.random.Generator, seconds: float) -> np.ndarray:
    n = int(seconds * SAMPLE_RATE)
    bed = _one_pole_lp(_soft_noise(rng, n, 0.12), 0.03)
    bed += synth_wind(rng, seconds) * 0.15
    steps = np.zeros(n, dtype=np.float32)
    interval = int(0.52 * SAMPLE_RATE)
    for i, pos in enumerate(range(interval, n - 800, interval)):
        amp = 0.35 if i % 2 == 0 else 0.28
        length = int(0.045 * SAMPLE_RATE)
        body = _one_pole_lp(_soft_noise(rng, length, 1.0), 0.25) * np.hanning(length)
        click = _highpass(_soft_noise(rng, length // 2, 0.8), 0.3) * np.hanning(length // 2)
        _place(steps, pos, (body * amp).astype(np.float32))
        _place(steps, pos + 20, (click * amp * 0.5).astype(np.float32))
    return _normalize((bed * 0.5 + steps) * _envelope(n))


def synth_waterfront(rng: np.random.Generator, seconds: float) -> np.ndarray:
    n = int(seconds * SAMPLE_RATE)
    t = np.arange(n) / SAMPLE_RATE
    wash = _one_pole_lp(_soft_noise(rng, n, 0.55), 0.04)
    wash += _highpass(_soft_noise(rng, n, 0.2), 0.1) * 0.3
    # slow wave swell
    waves = 0.25 + 0.75 * (0.5 + 0.5 * np.sin(2 * np.pi * (1 / 3.2) * t)) ** 2
    return _normalize((wash * waves.astype(np.float32)) * _envelope(n))


def synth_pedestrian(rng: np.random.Generator, seconds: float) -> np.ndarray:
    n = int(seconds * SAMPLE_RATE)
    bed = _band(_soft_noise(rng, n, 0.22), low_alpha=0.08, high_alpha=0.02)
    steps = np.zeros(n, dtype=np.float32)
    pos = int(0.4 * SAMPLE_RATE)
    while pos < n - 500:
        length = int(0.03 * SAMPLE_RATE)
        hit = _one_pole_lp(_soft_noise(rng, length, 1.0), 0.3) * np.hanning(length) * 0.25
        _place(steps, pos, hit.astype(np.float32))
        pos += int(rng.uniform(0.28, 0.55) * SAMPLE_RATE)
    return _normalize((bed + steps) * _envelope(n))


def synth_commercial(rng: np.random.Generator, seconds: float) -> np.ndarray:
    n = int(seconds * SAMPLE_RATE)
    t = np.arange(n) / SAMPLE_RATE
    bed = _band(_soft_noise(rng, n, 0.45), low_alpha=0.1, high_alpha=0.02)
    hum = (0.06 * np.sin(2 * np.pi * 120 * t) + 0.03 * np.sin(2 * np.pi * 240 * t)).astype(
        np.float32
    )
    beeps = np.zeros(n, dtype=np.float32)
    for start in (2.0, seconds * 0.4, seconds * 0.75):
        _place(beeps, int(start * SAMPLE_RATE), _tone(1500, 0.08, amp=0.12, decay=20.0))
        _place(
            beeps,
            int(start * SAMPLE_RATE) + int(0.12 * SAMPLE_RATE),
            _tone(1500, 0.08, amp=0.1, decay=20.0),
        )
    return _normalize((bed * 0.7 + hum + beeps) * _envelope(n))


def synth_side_street(rng: np.random.Generator, seconds: float) -> np.ndarray:
    n = int(seconds * SAMPLE_RATE)
    quiet = _one_pole_lp(_soft_noise(rng, n, 0.08), 0.02)
    distant = _one_pole_lp(_soft_noise(rng, n, 0.12), 0.008) * 0.4
    # one quiet car in the distance
    mid = int(seconds * 0.45 * SAMPLE_RATE)
    width = int(2.5 * SAMPLE_RATE)
    i0, i1 = max(0, mid - width // 2), min(n, mid + width // 2)
    tt = (np.arange(i1 - i0) - (mid - i0)) / SAMPLE_RATE
    amp = 0.15 * np.exp(-((tt * 0.9) ** 2))
    car = (_one_pole_lp(_soft_noise(rng, i1 - i0, 0.5), 0.03) * amp).astype(np.float32)
    out = quiet + distant
    out[i0:i1] += car
    return _normalize(out * _envelope(n, 0.1, 0.2))


def synth_residential(rng: np.random.Generator, seconds: float) -> np.ndarray:
    n = int(seconds * SAMPLE_RATE)
    t = np.arange(n) / SAMPLE_RATE
    soft = _one_pole_lp(_soft_noise(rng, n, 0.07), 0.015)
    crickets = np.zeros(n, dtype=np.float32)
    chirp_len = int(0.04 * SAMPLE_RATE)
    for start in np.arange(0.5, seconds - 0.2, 0.55):
        for k in range(3):
            pos = int((start + k * 0.05) * SAMPLE_RATE)
            tt = np.arange(chirp_len) / SAMPLE_RATE
            phase = 2 * np.pi * np.cumsum(3800 + 600 * tt) / SAMPLE_RATE
            chirp = 0.045 * np.sin(phase) * np.hanning(chirp_len)
            _place(crickets, pos, chirp.astype(np.float32))
    soft += (0.015 * np.sin(2 * np.pi * 110 * t)).astype(np.float32)
    return _normalize((soft + crickets) * _envelope(n))


def synth_riverside(rng: np.random.Generator, seconds: float) -> np.ndarray:
    # softer than the mountain stream version
    n = int(seconds * SAMPLE_RATE)
    water = _highpass(_soft_noise(rng, n, 0.4), 0.05)
    water = _one_pole_lp(water, 0.2) * 0.7
    t = np.arange(n) / SAMPLE_RATE
    water *= (0.7 + 0.3 * np.sin(2 * np.pi * 0.15 * t)).astype(np.float32)
    return _normalize(water * _envelope(n))


SPECS: list[tuple[str, Callable, tuple[int, int]]] = [
    ("tokyo_shibuya_crowd_demo.wav", synth_crowd, (12, 16)),
    ("tokyo_shibuya_traffic_demo.wav", synth_traffic, (14, 18)),
    ("tokyo_station_demo.wav", synth_station, (10, 15)),
    ("takao_forest_wind_demo.wav", synth_wind, (15, 20)),
    ("takao_stream_demo.wav", synth_stream, (12, 18)),
    ("takao_trail_demo.wav", synth_trail, (11, 16)),
    ("yokohama_waterfront_demo.wav", synth_waterfront, (13, 18)),
    ("yokohama_station_demo.wav", synth_station, (10, 14)),
    ("yokohama_pedestrian_demo.wav", synth_pedestrian, (11, 15)),
    ("osaka_commercial_street_demo.wav", synth_commercial, (12, 17)),
    ("osaka_station_demo.wav", synth_station, (10, 14)),
    ("osaka_side_street_demo.wav", synth_side_street, (10, 14)),
    ("kyoto_residential_evening_demo.wav", synth_residential, (14, 20)),
    ("kyoto_riverside_demo.wav", synth_riverside, (12, 16)),
    ("kyoto_station_demo.wav", synth_station, (10, 14)),
]


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for index, (filename, fn, (lo, hi)) in enumerate(SPECS):
        # different seed per file so they don't all sound identical
        rng = np.random.default_rng(1000 + index * 17)
        seconds = float(rng.integers(lo, hi + 1))
        audio = fn(rng, seconds)
        path = OUT_DIR / filename
        sf.write(str(path), audio, SAMPLE_RATE, subtype="PCM_16")
        print(f"Wrote {path.name} ({seconds:.0f}s)")
    print(f"Generated {len(SPECS)} demo WAV files in {OUT_DIR}")
    print("Still fake/demo audio — not real field recordings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
