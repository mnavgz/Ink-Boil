# Changelog

## 1.0.0
- WebGL engine (no dependencies): per-redraw wobble, line-thickness breathing, edge grain, pinhole `speck` and edge `dust`, hard 1-bit threshold.
- Redraw clock measured from the reference clips: held 3 frames at 25 fps, ~12% 4-frame holds.
- Handwritten captions (second ink layer, flat purple) that pop in, replace each other and boil; hard-cut storyboards.
- `InkBoil` React component; standalone HTML builder; transparent-paper mode; reduced-motion; pause off-screen; full cleanup.
- Python tools: `make_plate.py` (photo / line modes, `--aspect`, `--cutout`), `build_html.py`, `verify_boil.py`, `tsx_smoke_test.py`.
- Claude skill assembled from the same sources (`npm run package:skill`). Renamed from the pre-release `punpun-ink-boil` to `ink-boil`.
