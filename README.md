# Shinkai Field Audio Toolkit

Internal tool for organizing field recording WAVs.

Author: Lucas Chang

Built during an internship at Shinkai Engine (small Tokyo audio tech team).
Local desktop app for us — not something we ship to customers.

## Why it exists

As a field-recording library grows (different trips, cities, environments),
folders + filenames alone get hard to manage. This app is for that workflow:

- importing WAVs after a recording day
- attaching session / location / tag info
- searching the library later
- quick playback + waveform check
- exporting metadata for other work

Example regions/locations used in the demo setup are Kanto/Kansai style
labels (Shibuya, Mt. Takao, Yokohama, Osaka, Kyoto, etc.). The bundled demo
WAVs are generated placeholders, not real on-location recordings.

Scene Builder is a small extra to check if a few ambient layers sound okay
together. Not a DAW.

## Quick start

Windows:

```
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python scripts/generate_demo_audio.py
python main.py
```

macOS / Linux:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/generate_demo_audio.py
python main.py
```

Run from the project root.

To poke around without real files: open the app and hit **Load Demo Library**.
Those WAVs are generated locally — not real field recordings.

## Usual workflow

1. Import Files or Import Folder after a session.
2. Fill in shared metadata in the import dialog (session, region, location, tags).
3. Fix individual recordings later if needed.
4. Search / filter in Library.
5. Use Field Sessions to group trips.
6. Optional: throw a couple of layers into Scene Builder and preview.
7. Export CSV (or the smaller JSON) when someone else needs the metadata.

Keep regions consistent as **Kanto** / **Kansai** (e.g. Region=Kanto,
Location=Shibuya or Mt. Takao — don't mix "Tokyo" in as a region).

## Layout

```
main.py
src/app/          startup + theme
src/database/     sqlite schema + queries
src/audio/        metadata, playback, waveform, simple mix
src/services/     library + scene helpers
src/ui/           windows / pages / dialogs
src/utils/
scripts/          demo wav generator
tests/
data/             demo audio, db, exports
```

SQLite has two tables: `sessions` and `recordings`.
Scenes are plain JSON files in `data/exports/scenes/`.

Playback and scene mixing run on a QThread so the UI doesn't freeze.

## Limits (so far)

- Bulk edit only does region / location / session / tags.
  Environment, notes, and recording date/time are per-file.
- Scene Builder: volume + mute only. No timeline, effects, pan,
  or resampling. Different sample rate than the first layer => skipped.
- CSV export is the full metadata dump. JSON is the short version.
- Original WAV files are never moved/renamed/deleted by the app.

## Tests

```
pytest
```

Uses temp databases via `tmp_path`. Don't point tests at `data/library.db`.

## Notes

Stack: PySide6 + sqlite3 + numpy/soundfile/sounddevice/matplotlib.
No ORM — plain SQL is enough for a single-user local tool.

Most of the time went into import / metadata / search. Scene Builder
stayed small.
