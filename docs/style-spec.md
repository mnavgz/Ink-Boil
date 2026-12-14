# Style spec (measured from the two reference clips, 960x720, 25 fps)

| property | measured | engine knob |
|---|---|---|
| ink colour / paper | #000 / #fff; 22.7% of pixels black in one clip | `ink`, `paper` |
| 1-bit-ness | mid-grey 4.7-5.6% (all from video compression) | `edge` (0.04) |
| redraw cadence | held 3 frames (101/115, 124/147), 4 frames ~12%, rare 1-2 | `fps`, `hold`, `longHoldChance` |
| global drift/zoom between redraws | 0.0 px | (none - never add camera motion) |
| local line wobble | mean 0.83-0.92 px @480w (~0.18%), p95 2.3-2.4 px (~0.5%); patchy | `wobble`, `wobbleScale` |
| pixels flipped per redraw | 1.9-3.3% of image, 98-100% within a few px of an edge | `grain`, `grainScale` |
| speckle blob size | median 2-3 px area @480w | `grainScale` |
| interior pinholes / edge crumbs | visible in the gritty clip, fewer in the cleaner one | `speck`, `dust` |
| caption colour | flat purple, median RGB (86,26,85) | `captionColor` |
| caption position/size | x 2.5%, y 13%, ~35% wide, ~7% tall; later caption ~5% tall at y 31%, replaces the first | `captions[]` x,y,size |
| caption timing | appears whole ~0.6 s after a cut; boils like the art | `at` |
| shots | hard cuts, 4 s / 7 s, last shot has no text, no transitions | `duration` |

How it was measured: ffmpeg frame dump; consecutive-frame difference for cadence; Farneback flow and phase correlation on blurred frames for wobble/drift; flipped-pixel masks vs a dilated-edge band for grain locality. `verify_boil.py` repeats the same measurements on your output.

## Presets (pass as `boil`)
- **gritty** (like the dense-black clip): `{ "speck": 0.025, "dust": 0.025, "grain": 0.32 }`
- **clean crayon** (like the sparse-line clip): `{ "speck": 0.005, "dust": 0.006, "grain": 0.26 }` and `--thicken 1.2` on the plate
- **nervous**: `{ "hold": 2, "wobble": 0.0036 }`   **calm**: `{ "hold": 4, "wobble": 0.002 }`

## Composition notes from the clips
Simple doodle-like subject against detailed realistic figures; lots of empty white paper; text small, lowercase, casual, top-left, in empty space; one idea per shot.
