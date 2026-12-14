#!/usr/bin/env python3
"""Render an ink-boil page frame-by-frame at 25 fps in headless Chromium and MEASURE it against the numbers
measured from the reference clips (see references/style-spec.md). Also saves frames and a contact sheet to LOOK at.

  python verify_boil.py PAGE.html [--size 960x720] [--seconds 4] [--out verify/] [--shot-time 0.2]

Needs playwright + opencv + numpy. The page must expose window.inkBoil (build_html.py pages do).
WebGL runs on software GL (SwiftShader): slow but faithful. This proves the look & cadence, NOT real-device speed.
"""
import argparse, os, sys, io
import numpy as np, cv2
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("page"); ap.add_argument("--size", default="960x720"); ap.add_argument("--seconds", type=float, default=4.0)
ap.add_argument("--out", default="verify"); ap.add_argument("--selector", default="canvas")
a = ap.parse_args()
vw, vh = map(int, a.size.split("x")); os.makedirs(a.out, exist_ok=True)
url = a.page if "://" in a.page else "file://" + os.path.abspath(a.page)
N = int(a.seconds * 25); frames = []; logs = []
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    pg = b.new_page(viewport={"width": vw, "height": vh})
    pg.on("console", lambda m: logs.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
    pg.on("pageerror", lambda e: logs.append("PAGE ERROR " + str(e)))
    pg.goto(url); pg.wait_for_function("window.inkBoil !== undefined", timeout=15000)
    pg.evaluate("inkBoil.ready"); pg.wait_for_timeout(600); pg.evaluate("inkBoil.pause()")
    loc = pg.locator(a.selector).first
    for k in range(N):
        pg.evaluate(f"inkBoil.frame({k/25.0})")
        png = loc.screenshot(); frames.append(cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR))
    st = pg.evaluate("inkBoil.stats()"); b.close()
print("console problems:", logs if logs else "none"); print("engine stats after run:", st)

W0 = 480; gray = []
for f in frames:
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY); h = round(g.shape[0] * W0 / g.shape[1]); gray.append(cv2.resize(g, (W0, h), interpolation=cv2.INTER_AREA).astype(np.float32))
for i in (0, 3, 6, 9): cv2.imwrite(os.path.join(a.out, f"frame_{i:03d}.png"), frames[min(i, N - 1)])

diffs = np.array([np.abs(gray[i + 1] - gray[i]).mean() for i in range(N - 1)])
idx = [0] + [i + 1 for i in range(N - 1) if diffs[i] > 0.4]
gaps = np.diff(idx); hist = {int(g): int((gaps == g).sum()) for g in sorted(set(gaps))}
mid = float(np.mean([((g > 40) & (g < 215)).mean() for g in gray[::10]]))
shifts, fl_mean, fl_p95, locality, blob, flipfrac = [], [], [], [], [], []
for x, y in zip(idx[:30], idx[1:31]):
    A, B = cv2.GaussianBlur(gray[x], (0, 0), 3), cv2.GaussianBlur(gray[y], (0, 0), 3)
    (dx, dy), _ = cv2.phaseCorrelate(A, B); shifts.append(max(abs(dx), abs(dy)))
    A2, B2 = cv2.GaussianBlur(gray[x], (0, 0), 2).astype(np.uint8), cv2.GaussianBlur(gray[y], (0, 0), 2).astype(np.uint8)
    flow = cv2.calcOpticalFlowFarneback(A2, B2, None, 0.5, 3, 25, 3, 5, 1.1, 0); mag = np.hypot(flow[..., 0], flow[..., 1]); ink = gray[x] < 128
    if ink.sum() > 100: fl_mean.append(mag[ink].mean()); fl_p95.append(np.percentile(mag[ink], 95))
    a8, b8 = gray[x] < 128, gray[y] < 128; flip = a8 != b8; flipfrac.append(flip.mean())
    k = np.ones((3, 3), np.uint8); edge = cv2.dilate(a8.astype(np.uint8), k, iterations=4) - cv2.erode(a8.astype(np.uint8), k, iterations=4)
    if flip.sum(): locality.append((flip & (edge > 0)).sum() / flip.sum())
    n, _, stt, _ = cv2.connectedComponentsWithStats(flip.astype(np.uint8)); blob += list(stt[1:, 4])
ink_cov = float(np.mean([(g < 128).mean() for g in gray]))

def row(name, got, ref, ok, unit=""):
    print(f"  {'PASS' if ok else 'WARN'}  {name:<34} got {got:<22} reference {ref}{unit}")
n3 = hist.get(3, 0); n4 = hist.get(4, 0); tot = max(1, n3 + n4)
print(f"\nMEASURED over {N} frames at 25 fps ({len(idx)} distinct drawings), analysed at 480 px wide")
row("redraw cadence (gap in frames)", str(hist), "mostly 3, ~12% 4", n3 / tot > 0.7 and all(g in (3, 4) for g in hist))
row("redraws per second", f"{len(idx)/a.seconds:.1f}", "8.3", abs(len(idx) / a.seconds - 8.3) < 1.0)
row("global drift between redraws (px)", f"{np.mean(shifts):.2f}", "<0.1", np.mean(shifts) < 0.15)
row("line wobble, mean (% of width)", f"{np.mean(fl_mean)/W0*100:.2f}%", "0.17-0.19%", 0.08 < np.mean(fl_mean) / W0 * 100 < 0.4)
row("line wobble, p95 (% of width)", f"{np.mean(fl_p95)/W0*100:.2f}%", "0.49-0.51%", 0.25 < np.mean(fl_p95) / W0 * 100 < 0.9)
row("flips lying on edges", f"{np.mean(locality)*100:.0f}%", ">=95%", np.mean(locality) >= 0.90)
row("flip speckle size (median px area)", f"{np.median(blob):.0f}", "2-3", 1 <= np.median(blob) <= 6)
row("mid-grey fraction (1-bit-ness)", f"{mid*100:.1f}%", "clips 4.7-5.6%, accept <8%", mid < 0.08)
print(f"  info  ink coverage {ink_cov*100:.1f}% (reference clips ~23%, depends on your picture)   flipped px/redraw {np.mean(flipfrac)*100:.1f}% (ref 1.9-3.3%)")
# contact sheet of 6 consecutive DISTINCT drawings, cropped to the centre, to eyeball the boil
c = [frames[i] for i in idx[:6]]
if len(c) == 6:
    h, w = c[0].shape[:2]; y0, y1, x0, x1 = h // 4, h * 3 // 4, w // 4, w * 3 // 4
    t = [f[y0:y1, x0:x1] for f in c]; sheet = np.vstack([np.hstack(t[:3]), np.hstack(t[3:])]); cv2.imwrite(os.path.join(a.out, "boil_sheet.png"), sheet)
    print(f"saved {a.out}/boil_sheet.png (6 consecutive drawings, centre crop) and frame_*.png -- LOOK at them")
