---
name: ink-boil
description: Turn any image (photo, drawing, manga panel, scan) into a hand-redrawn "ink boil" - stark 1-bit black ink on white, lines that wobble and re-draw ~8 times a second, grain crawling along the edges, flat purple handwritten captions that pop in, hard cuts between shots (the look of the Oyasumi Punpun anime teasers). Delivers a standalone HTML page or a dependency-free React/TSX component (WebGL), as a single image or a multi-shot storyboard with captions. Use whenever the user wants that art style, an Inio Asano / manga / sketchy / rotoscoped / hand-drawn / boiling-line / line-boil / 1-bit / threshold-ink look, or wants their picture "redrawn like that" or animated in that style, even if they never say WebGL, shader or boil.
---

# ink-boil

Everything about the look was measured from two reference clips (see `references/style-spec.md`). The picture itself never moves; it is **re-drawn** every ~120 ms with slightly different wobble, thickness and grain, then hard-thresholded to pure black/white. That is the whole effect - resist adding motion, colour, easing or transitions.

## Workflow

1. **Look at the image(s).** Decide: photo or already-inked art? One image or a short storyboard (shots + captions)? Ask at most one short question, only if the target (HTML vs TSX) is truly unclear.
2. **Make plates** (greyscale PNG, ink = dark): `python scripts/make_plate.py IN.jpg OUT.png [--mode photo|line] [--aspect 4:3] [--size 1600]`.
   - `photo` (default): photos and renders -> sketch contours + solid shadows + light stipple. `line`: art that is already ink on paper (manga, pen scans).
   - **Always `view` OUT_preview.png** (original | plate | 1-bit simulation). Tune with `references/tuning-and-pitfalls.md` until faces/objects read clearly. Typical ink coverage 15-35%; very thin line art is far lower - add `--thicken 1.2`.
   - Give every shot of a storyboard the same `--aspect`, otherwise they letterbox.
   - `--cutout` isolates a centred subject; it is rough - check the preview.
3. **Pick the boil.** Defaults match the reference. Presets (gritty / clean crayon / nervous / calm) are in `references/style-spec.md`. Sparse line art: use clean crayon.
4. **Build.**
   - *Standalone HTML:* config (see `examples/storyboard.json`) then `python scripts/build_html.py OUT.html --config cfg.json --font caveat-brush`; or `build_html.py OUT.html a.png b.png`. Works offline. The font embed needs npm network once; otherwise it falls back to a system handwriting stack - say so.
   - *TSX component:* copy `assets/InkBoil.tsx` + `assets/ink-boil-engine.ts` into the project and plates into `public/ink/`. Needs only React. Captions: `npm i @fontsource/caveat-brush`, `import "@fontsource/caveat-brush"`, pass `captionWeight="400"`.
   - After editing `ink-boil-engine.ts`, rebuild the bundle HTML uses: `npx esbuild assets/ink-boil-engine.ts --bundle --format=iife --global-name=InkBoil --target=es2019 --minify --outfile=assets/ink-boil-engine.iife.js`.
5. **Verify by looking and by measuring.**
   - `python scripts/verify_boil.py PAGE.html --size WxH` prints cadence / wobble / edge-locality against the reference numbers and saves `boil_sheet.png`; `view` it. For storyboards also render frames across a cut and caption changes via `inkBoil.pause(); inkBoil.frame(t)`.
   - TSX: `python scripts/tsx_smoke_test.py InkBoil.tsx --public DIR` (strict tsc + bundle + headless run + click).
   - Treat a WARN as a prompt to look, not as proof of a bug: on sparse or mostly-black pictures the motion metrics are unreliable.
6. **Deliver** with `present_files` (HTML; or TSX + engine + plates + zip with setup steps). Say what was verified (headless software WebGL, scripted click) and what was not (real device speed, touch). Remind the user to use images they have the rights to.

## Conventions that prevent bugs

- Engine sizes are **fractions of canvas width**, so the look is resolution independent.
- Plates: ink dark, paper white. Don't pre-threshold hard; the engine thresholds with per-redraw noise.
- Never call `canvas.toDataURL()` on the live canvas in tests (it blanks/garbles a non-preserved WebGL buffer); use `preserveDrawingBuffer: true` or element screenshots after `pause()`.
- Tests drive time with `inkBoil.pause(); inkBoil.frame(t)`; pause the page's own loop first.
- The engine only redraws when the drawing changes (~8/s); `prefers-reduced-motion` shows one still frame.
- Captions are a second ink layer (default `#561a55`); they boil too.
