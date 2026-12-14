#!/usr/bin/env python3
"""Cheap, dependency-free repo self-check used by `npm test` and CI:
 - every Python tool compiles
 - dist/ is not stale (the committed iife bundle contains the engine's current defaults)
 - README links to files that exist
"""
import os, py_compile, re, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
bad = []
for d in ("tools", "scripts"):
    for f in os.listdir(os.path.join(ROOT, d)):
        if f.endswith(".py"):
            try: py_compile.compile(os.path.join(ROOT, d, f), doraise=True)
            except py_compile.PyCompileError as e: bad.append(f"compile {d}/{f}: {e}")
eng = open(os.path.join(ROOT, "src", "ink-boil-engine.ts")).read()
m = re.search(r"DEFAULT_BOIL: BoilParams = \{(.*?)\};", eng, re.S)
iife = open(os.path.join(ROOT, "dist", "ink-boil-engine.iife.js")).read()
if not m: bad.append("cannot find DEFAULT_BOIL")
else:
    flat = iife.replace(" ", "")
    for k, v in re.findall(r"(\w+):\s*([0-9.]+)", m.group(1)):
        found = [float(x) for x in re.findall(r"\b" + k + r":(\.?[0-9][0-9.e-]*)", flat) if re.fullmatch(r"\.?[0-9]+(\.[0-9]+)?(e-?[0-9]+)?", x)]
        if not any(abs(f - float(v)) < 1e-12 for f in found):
            bad.append(f"dist/ink-boil-engine.iife.js looks stale: default {k}={v} not found (run npm run build)")
readme = open(os.path.join(ROOT, "README.md")).read()
for link in re.findall(r"\]\((?!http|#|mailto)([^)\s#]+)", readme):
    if not os.path.exists(os.path.join(ROOT, link)): bad.append(f"README links to missing file: {link}")
if bad: print("\n".join("FAIL " + b for b in bad)); sys.exit(1)
print("repo checks OK")
