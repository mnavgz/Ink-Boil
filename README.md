# INK-BOIL

**Make any image look hand-redrawn: stark 1-bit ink whose lines wobble and re-draw about eight times a second.**

![INK-BOIL: a two-shot storyboard with a hard cut and handwritten captions, rendered live by the engine](docs/img/boil.gif)

*Rendered by the real engine from the sample photos in [`examples/`](examples/) (public-domain). The picture never moves; it is drawn again every ~120 ms.*

INK-BOIL reproduces the "boiling line" look of the *Oyasumi Punpun* anime teasers: black ink on white paper, edges that crawl, pinholes and crumbs of grain, flat handwritten captions that pop in, and hard cuts. The parameters were **measured from two reference clips**, not eyeballed (see [How the look was measured](#how-the-look-was-measured)).

- **Dependency-free WebGL engine** (~11 KB minified). No three.js, no framework.
- **One-file outputs:** a standalone `.html` that works offline, or a React component.
- **Any input:** photos, renders, manga panels, pen scans. A Python tool turns them into ink "plates".
- **Storyboards:** several shots with hard cuts and handwritten captions that appear and replace each other.
- **Cheap:** it only redraws when the drawing changes (~8 times a second). It freezes under `prefers-reduced-motion` and pauses when off-screen or in a background tab.
- **Also a Claude skill:** `npm run package:skill` builds `dist/ink-boil.skill` from the same sources.

> Not affiliated with, or endorsed by, the creators or publishers of *Oyasumi Punpun*. This repository contains **no artwork, frames or audio from that work**; it implements a visual technique. Use only images you have the right to use.

---

## Quick start

### 1. Command line → standalone HTML

```bash
pip install -r requirements.txt            # numpy, opencv, pillow (+ playwright only for verification)

# image -> ink plate (greyscale PNG, ink = dark). Always look at the *_preview.png it writes.
python tools/make_plate.py examples/source/astronaut.jpg plate.png --aspect 4:3

# plate -> one self-contained page
python tools/build_html.py out.html plate.png
```

Open `out.html`. Click or press <kbd>Space</kbd> / <kbd>→</kbd> to jump to the next shot (when there is more than one).

A captioned, multi-shot storyboard:

```bash
python tools/build_html.py demo.html --config examples/storyboard.json --font caveat-brush
```

`--font caveat-brush` embeds a handwriting font (SIL OFL, fetched once from npm). Without it, captions use a system handwriting stack (`Segoe Print`, `Bradley Hand`, …) and look different per machine.

### 2. React / TypeScript

Copy `src/InkBoil.tsx` and `src/ink-boil-engine.ts` into your project (or `import InkBoil from "ink-boil/react"` once published), put plates in `public/ink/`:

```tsx
import "@fontsource/caveat-brush";          // npm i @fontsource/caveat-brush  (for captions)
import InkBoil from "./InkBoil";

export default function Hero() {
  return (
    <InkBoil
      className="w-full max-w-xl"
      captionWeight="400"
      shots={[
        { plate: "/ink/portrait.png", duration: 5, captions: [{ text: "who's that guy?", at: 0.6 }] },
        { plate: "/ink/hand.png",     duration: 4 },
      ]}
    />
  );
}
```

On a coloured page use `paper="transparent"` (and e.g. `ink="#1b1410"`): only the ink is drawn. The component is a client component (`"use client"`), so it works in Next.js.

### 3. Plain JavaScript

```html
<canvas id="c" style="width:100%"></canvas>
<script type="module">
  import { createInkBoil } from "./dist/ink-boil.esm.js";
  const boil = createInkBoil(document.getElementById("c"), {
    shots: [{ plate: "examples/plates/astronaut.png", caption: "who's that guy?" }],
  });
</script>
```

Serve it over HTTP: browsers refuse WebGL textures from `file://` images. (`build_html.py` inlines plates as data URIs, which is why its output opens from disk.)

### 4. Claude skill

```bash
npm install && npm run build && npm run package:skill   # -> dist/ink-boil.skill
```

Upload `dist/ink-boil.skill` where you manage skills, then ask Claude to turn an image into this style. The skill drives the same tools: plate → preview check → build → verify.

---

## How the look works

Every ~120 ms the engine re-draws the picture from the same plate with a new random seed, in this order, in a single fragment shader:

```
plate (greyscale, ink dark)
  → wobble      displace by a smooth, patchy noise field   (lines swim ~0.2% of the width)
  → soften      9-tap blur                                  (rounds + thickens the edge)
  → grain       add per-redraw speck noise to luminance     (edges crawl; solid ink stays solid)
  → breathe     modulate the threshold with slow noise      (line thickness pulses)
  → threshold   hard cut to pure ink / paper                (1-bit)
  → speck/dust  pinholes inside ink, crumbs beside lines
captions go through the same pipeline as a second layer (flat colour), then composite.
```

Four consecutive redraws of the same region (note the face is steady; only the edges and specks change):

![Four consecutive redraws of the same region](docs/img/redraws.png)

### Tuning

All `boil` options are fractions of the canvas **width**, so the look is resolution-independent.

| option | default | what it does |
|---|---|---|
| `fps`, `hold` | 25, 3 | a drawing is held `hold` frames of a `fps` timeline → 8.3 redraws/s |
| `longHoldChance` | 0.12 | chance a hold lasts one frame longer (an uneven, hand-made beat) |
| `wobble` | 0.0028 | peak line displacement per redraw |
| `wobbleScale` | 0.06 | size of the wobble patches |
| `breathe` | 0.10 | how much line thickness pulses |
| `grain`, `grainScale` | 0.30, 0.0034 | edge grain strength (0–0.5) and speck size |
| `soften` | 0.0012 | pre-threshold blur (fatter, rounder lines) |
| `threshold` | 0.5 | ink amount (higher = fatter ink) |
| `edge` | 0.04 | threshold softness; small = crisp 1-bit |
| `speck` | 0.012 | white pinholes inside solid ink |
| `dust` | 0.012 | black crumbs next to the lines |

Presets (see [`docs/style-spec.md`](docs/style-spec.md)): **gritty** `{speck:.025, dust:.025, grain:.32}` · **clean crayon** `{speck:.005, dust:.006, grain:.26}` · **nervous** `{hold:2, wobble:.0036}` · **calm** `{hold:4, wobble:.002}`.

---

## Making plates

`tools/make_plate.py IN OUT [options]` writes `OUT` (the plate) and `OUT_preview.png` (original | plate | 1-bit simulation). **Look at the preview** before building.

![Plate preview: original, plate, 1-bit simulation](docs/img/astronaut-plate-preview.png)

| mode | for | how |
|---|---|---|
| `--mode photo` (default) | photos, renders, colour art | colour-dodge sketch contours + solid shadow shapes + light midtone stipple |
| `--mode line` | art that is already ink on paper (manga, pen scans) | levels + denoise around Otsu; keeps the drawing as drawn |

| option | default | |
|---|---|---|
| `--size` | 1600 | long side in px |
| `--aspect W:H` | – | crop to one aspect so every storyboard shot matches (`--pad` letterboxes instead) |
| `--line` | 1.0 | contour strength (0.6 delicate … 1.6 bold) |
| `--shadow` | 14 | percentile that becomes solid black (0 = none) |
| `--stipple` | 0.25 | midtone speckle density |
| `--thicken` | 0.8 | fatten all ink (use ~1.2 for thin line art) |
| `--contrast` | 1.0 | plate contrast |
| `--cutout` | off | isolate a centred subject (GrabCut) – rough, check the preview |
| `--invert` | off | for light-on-dark sources |

More symptom → fix recipes: [`docs/tuning-and-pitfalls.md`](docs/tuning-and-pitfalls.md).

---

## API

### `createInkBoil(canvas, options): InkBoilHandle`

| option | default | |
|---|---|---|
| `shots` | **required** | `Shot[]`, see below |
| `ink` / `paper` | `#000000` / `#ffffff` | colours; `paper: "transparent"` draws only the ink |
| `captionColor` | `#561a55` | caption colour (measured from the reference) |
| `captionFont`, `captionWeight` | handwriting stack, `"700"` | with Caveat Brush use weight `"400"` |
| `boil` | – | partial overrides of the table above |
| `loop` | `true` | restart after the last shot |
| `autoplay` | `true` | `false` starts paused on the first drawing |
| `reducedMotion` | follows `prefers-reduced-motion` | `true` = a single still frame, no boil |
| `seed` | `1` | changes the random sequence |
| `preserveDrawingBuffer` | `false` | only for screenshots/tests |
| `onShot` | – | called with the shot index when it changes |

**`Shot`**: `plate` (URL / data URI / `<img>` / `<canvas>`), `duration` (seconds, default 4), `captions[]` or shorthand `caption` + `captionAt`.
**`Caption`**: `text`, `at` (seconds after the shot starts, default 0.6; a later caption **replaces** the earlier one), `x` (0.025), `y` (0.13), `size` (0.07 of plate height; a quieter second caption: 0.05), `rotate` (−2°), `maxWidth` (0.62).

**Handle:** `ready` (Promise) · `frame(t)` (render time *t* deterministically; used by tests) · `next()` · `goTo(i)` · `play()` / `pause()` · `resize()` · `stats()` · `destroy()` (frees GL objects, observers and the animation frame).

### `<InkBoil … />`

Takes every option above plus `className`, `style`, `ariaLabel`, and `clickToAdvance` (default `true` with more than one shot). The scene is rebuilt only when the options that matter change, not on every parent render.

### Storyboard config (`build_html.py --config`)

```json
{
  "shots": [
    { "plate": "plates/cameraman.png", "duration": 4,
      "captions": [{ "text": "who's that guy?", "at": 0.6 }] },
    { "plate": "plates/astronaut.png", "duration": 7,
      "captions": [{ "text": "She's yours", "at": 0.1 },
                   { "text": "you wanna hold her?", "at": 3.6, "y": 0.31, "size": 0.05 }] }
  ],
  "ink": "#000", "paper": "#fff", "captionColor": "#561a55",
  "boil": { "grain": 0.3, "hold": 3 }
}
```

Plate paths are relative to the config file. Give every plate the same aspect (`make_plate.py --aspect`), or shots letterbox.

---

## How the look was measured

From frame dumps of two ~15–18 s reference clips (960×720, 25 fps):

| property | measured in the clips | this engine, on `examples/single.html` |
|---|---|---|
| redraw cadence | held 3 frames, ~12% held 4 | 3-frame holds with 4-frame holds (8.2 redraws/s) |
| camera drift / zoom | 0.0 px | 0.03 px |
| line wobble, mean / p95 | 0.17–0.19% / 0.49–0.51% of width | 0.24% / 0.57% |
| flipped pixels lying on edges | 98–100% | 98% |
| speckle size (median area @ 480 px) | 2–3 px | 2 px |
| mid-grey fraction | 4.7–5.6% (video compression) | 5.3% |

The engine runs **slightly stronger wobble** than the clips (about +30% on the mean), and `tools/verify_boil.py` accepts a band around the reference rather than an exact match. Measurements depend on the picture: very sparse or mostly-black images make the motion metrics unreliable, so a `WARN` means "go and look at the frames", not necessarily "broken". Full method and caption measurements: [`docs/style-spec.md`](docs/style-spec.md).

```bash
python tools/verify_boil.py out.html --size 960x720 --seconds 4   # prints PASS/WARN per metric, saves frames
python tools/tsx_smoke_test.py src/InkBoil.tsx --public path/to/public   # strict tsc + bundle + headless run + click
```

Both run WebGL on software rendering (SwiftShader) in headless Chromium: faithful for **look and timing logic**, not a statement about frame rate on your device.

---

## Repository layout

```
src/            ink-boil-engine.ts · InkBoil.tsx · ink-boil.template.html   (the source of truth)
dist/           built bundles (committed so build_html.py needs no Node): iife · esm · react · types
tools/          make_plate.py · build_html.py · verify_boil.py · tsx_smoke_test.py
scripts/        package_skill.py · build_examples.py · make_readme_media.py · check_repo.py
skill/          SKILL.md for the Claude skill (the rest is assembled from the folders above)
docs/           style-spec.md (measurements, presets) · tuning-and-pitfalls.md · img/
examples/       public-domain sources, plates, storyboard.json, demo.html, single.html
```

## Development

```bash
npm install
npm run typecheck        # strict TypeScript
npm run build            # dist/*.js, dist/types
npm test                 # typecheck + build + repo self-checks (compiles tools, dist not stale, README links)
npm run examples         # regenerate plates + demo pages from examples/source
python scripts/make_readme_media.py   # regenerate the README GIF/strip (needs playwright)
npm run package:skill    # dist/ink-boil.skill
```

After editing `src/ink-boil-engine.ts`, run `npm run build` and commit `dist/` (CI fails if it is stale).

## Limitations

- **WebGL required.** WebGL2 is used when available; a WebGL1 fallback exists but is **untested**.
- **Not benchmarked on devices.** It only draws when the drawing changes, so it should be light, but this is unmeasured; touch input is untested.
- **Photo mode is a convention, not magic.** Busy or low-contrast photos need tuning (`--line`, `--shadow`, `--thicken`); `--cutout` is rough.
- **Captions need a handwriting font**, otherwise they fall back to whatever the system has (a serif on bare Linux).
- **Same aspect per storyboard**, otherwise shots letterbox.
- It reproduces the *technique*, not any particular artist's drawing.

## Credits & licences

- Code: [MIT](LICENSE).
- Sample photos in `examples/source/` come from scikit-image's `data` module (NASA astronaut portrait: public domain; "cameraman": no copyright restrictions).
- Caption font option: *Caveat Brush* via `@fontsource/caveat-brush`, SIL Open Font License 1.1; it is embedded only when you pass `--font`.
- The look is inspired by the *Oyasumi Punpun* anime teasers; all rights to that work belong to their owners.
