# SnapCase Studio

Makers rebuilding ESP32 sensor enclosures in Onshape waste iterations on snap-fit strain and lid-flange collisions. SnapCase Studio validates a JSON board spec, solves cantilever latch length, lays out lid vents, and emits a self-contained Onshape FeatureScript custom feature, Onshape Variables CSV and resolved build JSON.

**Stack:** CAD - Onshape  
**Edition:** Public  
**Maintainer:** Alpha Insiders

## Features
- Check PCB clearance, wall, floor, lid flange depth and snap-fit cantilever strain before CAD work
- Generate a self-contained FeatureScript custom feature with base shell, lid, flange, latch tabs and vent cuts
- Export Onshape Variables CSV, resolved JSON and an optional latch auto-fix for over-stiff beams
- Ship two sample specs plus a FeatureScript brace and literal verifier

## Quick start
```bash
python snapcase.py specs/esp32-bme280.json --out-dir out ; python snapcase.py specs/raspberry-pi-pico.json --out-dir out --json ; python tests/test_snapcase.py
```

## Project layout
- `CHANGELOG.md`
- `LICENSE`
- `README.md`
- `VERSION`
- `docs/DEVLOG.md`
- `docs/design-rules.md`
- `docs/onshape-workflow.md`
- `fs_codegen.py`
- `onshape_csv.py`
- `snap_spec.py`
- `snapcase.py`
- `specs/esp32-bme280.json`
- `specs/raspberry-pi-pico.json`
- `tests/test_snapcase.py`

## Versioning
This repository follows a versioned commit timeline: each commit in the history records a concrete milestone, starting from 0.1.0 up to v1.0.0. See `CHANGELOG.md` for the full release timeline.

## License
MIT © 2026 Alpha Insiders
