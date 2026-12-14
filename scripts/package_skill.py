#!/usr/bin/env python3
"""Assemble the Claude skill from the repo's single sources and zip it to dist/ink-boil.skill.

  python scripts/package_skill.py        (run `npm run build` first)

skill/SKILL.md + tools/*.py -> scripts/ ; src + dist iife -> assets/ ; docs -> references/ ; examples -> examples/
Nothing is duplicated in git: the skill folder only exists inside the zip (and in dist/skill/ for inspection).
"""
import os, re, shutil, sys, zipfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
j = lambda *p: os.path.join(ROOT, *p)
need = [j("dist", "ink-boil-engine.iife.js")]
for n in need:
    if not os.path.exists(n): sys.exit(f"missing {n}; run `npm run build` first")
out = j("dist", "skill", "ink-boil"); shutil.rmtree(j("dist", "skill"), ignore_errors=True)
for d in ("scripts", "assets", "references", "examples"): os.makedirs(os.path.join(out, d))
shutil.copy(j("skill", "SKILL.md"), out)
for f in os.listdir(j("tools")):
    if f.endswith(".py"): shutil.copy(j("tools", f), os.path.join(out, "scripts"))
for f in ("ink-boil-engine.ts", "InkBoil.tsx", "ink-boil.template.html"): shutil.copy(j("src", f), os.path.join(out, "assets"))
shutil.copy(j("dist", "ink-boil-engine.iife.js"), os.path.join(out, "assets"))
for f in ("style-spec.md", "tuning-and-pitfalls.md"): shutil.copy(j("docs", f), os.path.join(out, "references"))
shutil.copy(j("examples", "storyboard.json"), os.path.join(out, "examples"))
# validate the frontmatter the way skill loaders expect
fm = re.match(r"^---\n(.*?)\n---\n", open(os.path.join(out, "SKILL.md")).read(), re.S)
assert fm, "SKILL.md needs YAML frontmatter"
name = re.search(r"^name:\s*(.+)$", fm.group(1), re.M); desc = re.search(r"^description:\s*(.+)$", fm.group(1), re.M)
assert name and re.fullmatch(r"[a-z0-9-]{1,64}", name.group(1).strip()), "bad skill name"
assert desc and len(desc.group(1)) <= 1024, f"description missing or too long ({len(desc.group(1)) if desc else 0} > 1024)"
zp = j("dist", "ink-boil.skill")
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    for dp, _, fs in os.walk(out):
        for f in fs:
            full = os.path.join(dp, f); z.write(full, os.path.relpath(full, os.path.dirname(out)))
print(f"skill '{name.group(1).strip()}' ({len(desc.group(1))} char description) -> {zp}  ({os.path.getsize(zp)/1024:.0f} KB)")
