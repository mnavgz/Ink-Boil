#!/usr/bin/env python3
"""Turn any image into an ink "plate" for the ink-boil engine: greyscale PNG, INK = DARK, PAPER = WHITE.

  python make_plate.py IN.jpg OUT_plate.png [--mode photo|line] [--size 1600] [--cutout] [--invert]
                       [--line 1.0] [--shadow 14] [--stipple 0.25] [--thicken 0.8] [--aspect 4:3 [--pad]] [--contrast 1.0]

Modes
  photo  (default) photographs / renders / colour art -> inked drawing: colour-dodge sketch contours + solid black
         shadow shapes + a sparse stipple in the midtones. This is the "traced from reality" Punpun look.
  line   art that is ALREADY ink on paper (manga page, pen scan, a previous plate): just levels + denoise,
         keeps the drawing as it is.
Knobs (photo mode)
  --line N     contour strength/width multiplier (0.6 delicate ... 1.6 bold)        default 1.0
  --shadow P   percentile of the image that becomes SOLID black (0 none ... 30)     default 14
  --stipple F  midtone speckle density 0..1                                          default 0.25
  --thicken N  fatten all ink by N px at 1000px scale (crayon weight)                default 0.8
  --aspect W:H force one aspect for every shot (centre-crop; --pad = letterbox with paper instead)
  --cutout     GrabCut the subject and wipe the background to paper (centred subject works best)
Also writes OUT_preview.png: original | plate | 1-bit simulation with grain, so you can judge by eye.
All sizes scale with --size, so the same settings behave the same at any resolution.
"""
import argparse, sys
import cv2, numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--mode", choices=["photo", "line"], default="photo")
ap.add_argument("--size", type=int, default=1600, help="long side in px (default 1600)")
ap.add_argument("--line", type=float, default=1.0); ap.add_argument("--shadow", type=float, default=14.0)
ap.add_argument("--stipple", type=float, default=0.25); ap.add_argument("--thicken", type=float, default=0.8)
ap.add_argument("--contrast", type=float, default=1.0); ap.add_argument("--cutout", action="store_true")
ap.add_argument("--invert", action="store_true"); ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--aspect", help="force W:H (e.g. 4:3) so every shot of a storyboard matches; centre-crops, or pads with paper if --pad")
ap.add_argument("--pad", action="store_true")
a = ap.parse_args()

img = cv2.imread(a.src, cv2.IMREAD_UNCHANGED)
if img is None: sys.exit(f"cannot read {a.src}")
if img.ndim == 2: img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
if img.shape[2] == 4:                                   # flatten transparency onto paper
    al = img[..., 3:4].astype(np.float32) / 255; img = (img[..., :3] * al + 255 * (1 - al)).astype(np.uint8)
if a.aspect:                                            # make every shot share one aspect ratio
    aw, ah = map(float, a.aspect.split(":")); h_, w_ = img.shape[:2]; want = aw / ah
    if not a.pad:                                       # cover: centre-crop
        if w_ / h_ > want: nw = int(h_ * want); x0 = (w_ - nw) // 2; img = img[:, x0:x0 + nw]
        else: nh = int(w_ / want); y0 = (h_ - nh) // 2; img = img[y0:y0 + nh]
    else:                                               # contain: pad with white paper
        if w_ / h_ > want: nh = int(w_ / want); pad = nh - h_; img = cv2.copyMakeBorder(img, pad // 2, pad - pad // 2, 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))
        else: nw = int(h_ * want); pad = nw - w_; img = cv2.copyMakeBorder(img, 0, 0, pad // 2, pad - pad // 2, cv2.BORDER_CONSTANT, value=(255, 255, 255))
h0, w0 = img.shape[:2]; k = a.size / max(h0, w0)
img = cv2.resize(img, (round(w0 * k), round(h0 * k)), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
H, W = img.shape[:2]; s = max(H, W) / 1000.0           # all radii are expressed at 1000px and scaled by s

if a.cutout:                                            # subject -> keep, background -> paper (centre-weighted GrabCut)
    sm = cv2.resize(img, (max(2, W // 2), max(2, H // 2))); h2, w2 = sm.shape[:2]
    m2 = np.full((h2, w2), cv2.GC_PR_BGD, np.uint8)
    yy, xx = np.mgrid[0:h2, 0:w2]; nx, ny = (xx - w2 / 2) / (w2 / 2), (yy - h2 / 2) / (h2 / 2)
    m2[(nx ** 2 / 0.80 ** 2 + ny ** 2 / 0.95 ** 2) < 1] = cv2.GC_PR_FGD          # probable subject: big central ellipse
    m2[(nx ** 2 / 0.35 ** 2 + ny ** 2 / 0.55 ** 2) < 1] = cv2.GC_FGD             # sure subject: small core
    bd = max(2, int(0.03 * min(h2, w2))); m2[:bd] = m2[-bd:] = cv2.GC_BGD; m2[:, :bd] = m2[:, -bd:] = cv2.GC_BGD
    bgd = np.zeros((1, 65), np.float64); fgd = np.zeros((1, 65), np.float64)
    cv2.grabCut(sm, m2, None, bgd, fgd, 6, cv2.GC_INIT_WITH_MASK)
    fg = cv2.resize(((m2 == 1) | (m2 == 3)).astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((int(15 * s), int(15 * s)), np.uint8))
    fg = cv2.dilate(fg, np.ones((int(7 * s), int(7 * s)), np.uint8))               # keep a little margin (hair, edges)
    fg = cv2.GaussianBlur(fg.astype(np.float32), (0, 0), 2.5 * s)[..., None]
    img = (img * fg + 255 * (1 - fg)).astype(np.uint8)

g8 = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
if a.invert: g8 = 255 - g8
ss = lambda e0, e1, x: np.clip((x - e0) / (e1 - e0 + 1e-9), 0, 1) ** 2 * (3 - 2 * np.clip((x - e0) / (e1 - e0 + 1e-9), 0, 1))

if a.mode == "line":
    f = cv2.fastNlMeansDenoising(g8, None, h=6, templateWindowSize=5, searchWindowSize=15).astype(np.float32) / 255
    t, _ = cv2.threshold((f * 255).astype(np.uint8), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU); t /= 255
    w = 0.16 / max(a.contrast, 0.2)
    plate = ss(t - w, t + w, f)                          # soft levels around Otsu: ink stays solid, edges stay soft
else:
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8)).apply(g8)
    f = cv2.bilateralFilter(clahe, 0, 30, 5 * s).astype(np.float32) / 255
    # contour lines: colour-dodge "sketch" (flat areas -> 1, edges/creases -> low). Reads faces far better than XDoG.
    blur = cv2.GaussianBlur(1.0 - f, (0, 0), 7 * s * a.line)
    dodge = np.clip(f / np.maximum(1.0 - blur, 1e-3), 0, 1)
    lines = ss(0.86 + 0.04 * (a.line - 1), 0.60, dodge)
    # solid black shadow shapes
    big = cv2.GaussianBlur(f, (0, 0), 3 * s)
    t_sh = float(np.percentile(big, a.shadow)) if a.shadow > 0 else -1.0
    shadow = 1.0 - ss(t_sh - 0.03, t_sh + 0.03, big) if a.shadow > 0 else np.zeros_like(f)
    # static midtone stipple (the per-redraw grain is added by the engine)
    rng = np.random.default_rng(a.seed)
    noise = cv2.GaussianBlur(rng.random((H, W)).astype(np.float32), (0, 0), 0.7 * s); noise = (noise - noise.min()) / (noise.max() - noise.min())
    t_mid = float(np.percentile(big, min(95, a.shadow + 38)))
    dens = np.clip((t_mid - big) / max(t_mid - t_sh, 1e-3), 0, 1) * a.stipple
    stip = (noise < dens * 0.5).astype(np.float32)
    ink = np.clip(np.maximum.reduce([lines, shadow, stip]), 0, 1)
    plate = 1.0 - ink
    if a.contrast != 1.0: plate = np.clip((plate - .5) * a.contrast + .5, 0, 1)

if a.thicken > 0:                                        # fatten ink (min filter on luminance)
    r = max(1, int(round(a.thicken * s))); plate = cv2.erode(plate, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
plate = cv2.GaussianBlur(plate, (0, 0), 0.6 * s)         # a touch of softness: the shader does the hard threshold
plate8 = (np.clip(plate, 0, 1) * 255).astype(np.uint8)
cv2.imwrite(a.out, plate8)

# preview: original | plate | 1-bit simulation (noise + wobble-free threshold) -------------------------------
rng = np.random.default_rng(1); sim = plate + (cv2.GaussianBlur(rng.random((H, W)).astype(np.float32), (0, 0), 0.8 * s) - .5) * 0.9
sim8 = np.where(sim < 0.5, 0, 255).astype(np.uint8)
pv = np.hstack([cv2.cvtColor(g8, cv2.COLOR_GRAY2BGR), cv2.cvtColor(plate8, cv2.COLOR_GRAY2BGR), cv2.cvtColor(sim8, cv2.COLOR_GRAY2BGR)])
pv = cv2.resize(pv, (min(2400, pv.shape[1]), int(pv.shape[0] * min(2400, pv.shape[1]) / pv.shape[1])), interpolation=cv2.INTER_AREA)
pp = a.out.rsplit(".", 1)[0] + "_preview.png"; cv2.imwrite(pp, pv)
ink_frac = float((plate8 < 128).mean())
print(f"plate: {a.out} ({W}x{H})  ink coverage {ink_frac*100:.1f}%  (reference clips: ~23%; sparse line art is lower)")
print(f"preview: {pp}  <- view it: original | plate | 1-bit sim")
