# Tuning and pitfalls (symptom -> fix)

## Plate (make_plate.py)
- Face is a blank blob / features lost -> `--line 0.8` (finer contours) or raise `--size`; check the photo isn't tiny.
- Too much black -> lower `--shadow` (e.g. 8) and `--thicken 0`. Too sparse/weak -> `--shadow 20 --thicken 1.2`.
- Background clutter swamps the subject -> `--cutout` (centred subjects only; verify the preview) or crop first.
- Line art scan looks grey/noisy -> `--mode line --contrast 1.3`.
- Storyboard shots letterbox -> same `--aspect` for all (`--pad` to avoid cropping).

## Engine
- Looks too smooth / vector-like -> raise `grain` (0.35), `speck`/`dust`. Too noisy -> lower them, raise `soften`.
- Lines too fat or thin -> `threshold` (0.55 fatter, 0.45 thinner).
- Wobble reads as "swimming" -> lower `wobble` / `wobbleScale`; reads as dead -> raise `wobble`.
- Captions in a serif font -> handwriting font not loaded (headless boxes have none). HTML: `build_html.py --font caveat-brush`. TSX: install/import `@fontsource/caveat-brush`, `captionWeight="400"`.
- Captions overlap the art -> set `x`,`y`,`size` per caption; put them in empty paper.

## Testing
- Screenshot garbled/blank after `canvas.toDataURL()` -> don't call it on the live canvas (see SKILL.md).
- Frames from the page's own loop interfere -> `inkBoil.pause()` before `frame(t)`.
- WebGL in headless needs `--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader`; it is slow but faithful for look, not for device speed.
- Dust crumbs in the letterbox area (fixed in the engine) -> if you see specks outside the plate, `Lw` must be forced to 1 when outside.
