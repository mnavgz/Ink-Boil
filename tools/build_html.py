#!/usr/bin/env python3
"""Build a standalone ink-boil page (one .html file, works offline, no CDN).

  python build_html.py OUT.html PLATE.png [PLATE2.png ...] [--config cfg.json] [--title T]
                       [--paper #fff] [--font caveat-brush | --font-file F.woff2 --font-family NAME]

Positional plates become shots of 4 s each, hard-cut, looping. For captions, durations or boil tuning pass a config:
  { "shots": [ {"plate": "a_plate.png", "duration": 4,
                "captions": [ {"text": "who's that guy?", "at": 0.8, "x": 0.04, "y": 0.08, "size": 0.075, "rotate": -2} ]},
               {"plate": "b_plate.png", "duration": 7, "captions": [ {"text":"She's yours","at":0.3}, {"text":"you wanna hold her?","at":3.5,"y":0.55,"size":0.05} ]} ],
    "ink": "#000", "paper": "#fff", "captionColor": "#561a55",
    "boil": { "wobble": 0.0035, "grain": 0.3, "hold": 3 } }
Plate paths in the config are replaced by data URIs. --font NAME embeds a Google font via the @fontsource npm package
(needs network once; falls back to a system handwriting stack if it can't).
"""
import argparse, base64, json, os, re, shutil, subprocess, sys, tempfile, glob

HERE = os.path.dirname(os.path.abspath(__file__))
def find(name):
    """Works in the repo (src/, dist/) and inside the packaged Claude skill (assets/)."""
    for d in ("assets", "dist", "src"):
        p_ = os.path.join(HERE, "..", d, name)
        if os.path.exists(p_): return p_
    sys.exit(f"cannot find {name}; run `npm run build` first")
ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("plates", nargs="*"); ap.add_argument("--config")
ap.add_argument("--title", default="Ink boil"); ap.add_argument("--paper")
ap.add_argument("--font"); ap.add_argument("--font-file"); ap.add_argument("--font-family")
a = ap.parse_args()

cfg = json.load(open(a.config)) if a.config else {"shots": []}
base = os.path.dirname(os.path.abspath(a.config)) if a.config else os.getcwd()
for p in a.plates: cfg["shots"].append({"plate": p})
if not cfg["shots"]: sys.exit("give at least one plate (positional) or a config with shots")
if a.paper: cfg["paper"] = a.paper

def datauri(path, mime):
    return f"data:{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()
first_w = first_h = None
for s in cfg["shots"]:
    pth = s["plate"] if os.path.isabs(s["plate"]) or os.path.exists(s["plate"]) else os.path.join(base, s["plate"])
    if not os.path.exists(pth): sys.exit(f"plate not found: {s['plate']}")
    if first_w is None:
        from PIL import Image; first_w, first_h = Image.open(pth).size
    s["plate"] = datauri(pth, "image/png")

fontface = ""
if a.font_file or a.font:
    wf = a.font_file
    if not wf:
        tmp = tempfile.mkdtemp()
        r = subprocess.run(f"npm pack @fontsource/{a.font} --silent", shell=True, cwd=tmp, capture_output=True, text=True)
        tgz = glob.glob(os.path.join(tmp, "*.tgz"))
        if r.returncode == 0 and tgz:
            subprocess.run(["tar", "xzf", tgz[0], "-C", tmp]); cand = glob.glob(os.path.join(tmp, "package/files/*-latin-400-normal.woff2"))
            wf = cand[0] if cand else None
        if not wf: print(f"WARN: could not fetch font '{a.font}'; using the system handwriting stack", file=sys.stderr)
    if wf:
        fam = a.font_family or (a.font or "InkBoilFont").replace("-", " ").title()
        fontface = f"@font-face{{font-family:'{fam}';src:url({datauri(wf, 'font/woff2')}) format('woff2');font-display:block}}"
        cfg.setdefault("captionFont", f"'{fam}',cursive"); cfg.setdefault("captionWeight", "400")

engine = open(find("ink-boil-engine.iife.js")).read()
tpl = open(find("ink-boil.template.html")).read()
paper = cfg.get("paper", "#ffffff"); bg = "transparent" if paper == "transparent" else paper
html = (tpl.replace("/*__FONTFACE__*/", fontface).replace("__TITLE__", a.title).replace("__ALT__", a.title)
        .replace("__PAPER__", "#fff" if bg == "transparent" else bg).replace("__ASPECT__", f"{first_w/first_h:.5f}")
        .replace("/*__ENGINE__*/", engine.replace("</script", "<\\/script")).replace("/*__CONFIG__*/", json.dumps(cfg)))
open(a.out, "w").write(html); print(f"wrote {a.out}  ({os.path.getsize(a.out)/1024:.0f} KB, {len(cfg['shots'])} shot(s))")
