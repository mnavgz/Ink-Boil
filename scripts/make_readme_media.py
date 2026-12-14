#!/usr/bin/env python3
"""Render docs/img/boil.gif, docs/img/redraws.png (and slim plate previews) from examples/demo.html with the real engine.
Needs playwright + pillow + numpy. WebGL runs on software GL, so this is slow but faithful."""
import os, io, sys, numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
j = lambda *p: os.path.join(ROOT, *p)
W, H = 640, 480
def grab(pg, t):
    pg.evaluate(f"inkBoil.frame({t})"); return Image.open(io.BytesIO(pg.locator("canvas").screenshot())).convert("RGB")
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    pg = b.new_page(viewport={"width": W, "height": H}); pg.goto("file://" + j("examples", "demo.html"))
    pg.wait_for_function("window.inkBoil!==undefined"); pg.evaluate("inkBoil.ready"); pg.wait_for_timeout(800); pg.evaluate("inkBoil.pause()")
    seq = []   # (image, duration_ms): hard cut + caption + boil, 25 fps frames de-duplicated into held drawings
    for t0, t1 in ((0.0, 3.0), (4.0, 7.4)):
        k = int(t0 * 25)
        while k < int(t1 * 25):
            im = grab(pg, k / 25); a = np.asarray(im.convert("L"), np.int16)
            if seq and np.abs(a - seq[-1][2]).mean() < 0.2: seq[-1][1] += 40
            else: seq.append([im, 40, a])
            k += 1
    b.close()
frames = [s[0].resize((W, H)).convert("P", palette=Image.ADAPTIVE, colors=8, dither=Image.NONE) for s in seq]
frames[0].save(j("docs", "img", "boil.gif"), save_all=True, append_images=frames[1:], duration=[s[1] for s in seq], loop=0, optimize=True, disposal=1)
print("boil.gif:", len(frames), "drawings,", os.path.getsize(j("docs", "img", "boil.gif")) // 1024, "KB")
# close-up strip: 4 consecutive distinct drawings of the same region (shows wobble + grain)
shot = [s for s in seq][-30:]
box = (int(W * .30), int(H * .02), int(W * .60), int(H * .30)); tiles = [s[0].crop(box).resize((2 * (box[2] - box[0]), 2 * (box[3] - box[1])), Image.NEAREST) for s in shot[3:7]]
sheet = Image.new("RGB", (sum(t.width for t in tiles) + 6 * (len(tiles) - 1), tiles[0].height), (200, 200, 200)); x = 0
for t in tiles: sheet.paste(t, (x, 0)); x += t.width + 6
sheet.convert("P", palette=Image.ADAPTIVE, colors=8, dither=Image.NONE).save(j("docs", "img", "redraws.png"), optimize=True); print("redraws.png", sheet.size)
for f in ("astronaut-plate-preview.png", "cameraman-plate-preview.png"):
    im = Image.open(j("docs", "img", f)).convert("L"); im = im.resize((1500, round(im.height * 1500 / im.width)), Image.LANCZOS); im.save(j("docs", "img", f), optimize=True)
