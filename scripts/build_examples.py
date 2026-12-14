#!/usr/bin/env python3
"""Regenerate examples/plates, examples/demo.html, examples/single.html and the README images from examples/source."""
import os, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
py = sys.executable; j = lambda *p: os.path.join(ROOT, *p)
def run(*a): print("$", " ".join(os.path.relpath(x, ROOT) if os.path.isabs(x) else x for x in a)); subprocess.run([py, *a], check=True, cwd=ROOT)
run(j("tools", "make_plate.py"), j("examples", "source", "astronaut.jpg"), j("examples", "plates", "astronaut.png"), "--size", "1400", "--aspect", "4:3")
run(j("tools", "make_plate.py"), j("examples", "source", "cameraman.jpg"), j("examples", "plates", "cameraman.png"), "--size", "1400", "--aspect", "4:3", "--shadow", "10")
for f in os.listdir(j("examples", "plates")):
    if f.endswith("_preview.png"): os.replace(j("examples", "plates", f), j("docs", "img", f.replace("_preview", "-plate-preview")))
run(j("tools", "build_html.py"), j("examples", "demo.html"), "--config", j("examples", "storyboard.json"), "--font", "caveat-brush", "--title", "INK-BOIL demo")
run(j("tools", "build_html.py"), j("examples", "single.html"), j("examples", "plates", "astronaut.png"), "--title", "INK-BOIL single image")
