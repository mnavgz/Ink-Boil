#!/usr/bin/env python3
"""Prove the React component really works before you hand it over: strict TypeScript compile -> esbuild bundle ->
run in headless Chromium (software WebGL) -> console errors + screenshots at two moments + a click to advance.

  python tsx_smoke_test.py InkBoil.tsx --public DIR [--engine ink-boil-engine.ts] [--props "..."] [--out smoke]

DIR is served as the web root (i.e. your project's public/ folder, containing the plate PNGs). The test page mounts
<InkBoil> with props taken from --props (a JSX attribute string); default uses every PNG in DIR/ink or DIR as shots.
Needs node/npm + network once (react, typescript, esbuild) and playwright.
"""
import argparse, glob, os, shutil, subprocess, sys, tempfile, time, socket

ap = argparse.ArgumentParser()
ap.add_argument("component"); ap.add_argument("--public", required=True)
ap.add_argument("--engine", default=None); ap.add_argument("--props", default=None); ap.add_argument("--out", default="smoke")
ap.add_argument("--wait", type=float, default=3.0)
a = ap.parse_args()
engine = a.engine or os.path.join(os.path.dirname(os.path.abspath(a.component)), "ink-boil-engine.ts")
if not os.path.exists(engine): sys.exit(f"engine not found: {engine}")
tmp = tempfile.mkdtemp(prefix="inkboil_"); src = os.path.join(tmp, "src"); os.makedirs(src)
run = lambda cmd: subprocess.run(cmd, cwd=tmp, shell=True, capture_output=True, text=True)
open(os.path.join(tmp, "package.json"), "w").write('{"name":"t","private":true}')
r = run("npm i react@18 react-dom@18 @types/react@18 @types/react-dom@18 typescript esbuild")
if r.returncode: sys.exit("npm install failed:\n" + r.stderr[-800:])
shutil.copy(a.component, os.path.join(src, "InkBoil.tsx")); shutil.copy(engine, os.path.join(src, "ink-boil-engine.ts"))
pngs = sorted(glob.glob(os.path.join(a.public, "**", "*.png"), recursive=True))
rel = [os.path.relpath(p, a.public).replace(os.sep, "/") for p in pngs]
props = a.props or "shots={[" + ",".join('{plate:"/%s",duration:2,caption:"who\'s that?",captionAt:0.5}' % r_ for r_ in rel[:3]) + "]}"
open(os.path.join(src, "main.tsx"), "w").write(f"""import {{ createRoot }} from 'react-dom/client';
import InkBoil from './InkBoil';
createRoot(document.getElementById('root')!).render(
  <div style={{{{display:'grid',gridTemplateColumns:'1fr 1fr',minHeight:'100vh',background:'#fff',fontFamily:'sans-serif'}}}}>
    <div style={{{{padding:40}}}}><h1>Hero headline</h1><p>Left side content.</p></div>
    <div style={{{{alignSelf:'center',padding:20}}}}><InkBoil {props} /></div>
  </div>);""")
open(os.path.join(tmp, "tsconfig.json"), "w").write('{"compilerOptions":{"target":"ES2020","module":"ESNext","moduleResolution":"bundler","jsx":"react-jsx","strict":true,"noEmit":true,"skipLibCheck":true,"lib":["ES2020","DOM","DOM.Iterable"]},"include":["src"]}')
r = run("npx tsc -p tsconfig.json"); print("tsc strict:", "OK" if r.returncode == 0 else "ERRORS\n" + (r.stdout + r.stderr)[-1500:])
r = run('npx esbuild src/main.tsx --bundle --outfile=web/bundle.js --jsx=automatic --define:process.env.NODE_ENV=\\"production\\"')
if r.returncode: sys.exit("bundle failed:\n" + r.stderr[-800:])
web = os.path.join(tmp, "web")
open(os.path.join(web, "index.html"), "w").write('<!doctype html><html><body style="margin:0"><div id="root"></div><script src="bundle.js"></script></body></html>')
for item in os.listdir(a.public):
    s_, d_ = os.path.join(a.public, item), os.path.join(web, item); shutil.copytree(s_, d_) if os.path.isdir(s_) else shutil.copy(s_, d_)
sock = socket.socket(); sock.bind(("", 0)); port = sock.getsockname()[1]; sock.close()
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port)], cwd=web, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1.2)
try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        pg = b.new_page(viewport={"width": 1300, "height": 700}); logs = []
        pg.on("console", lambda m: logs.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda e: logs.append("PAGE ERROR " + str(e)))
        pg.goto(f"http://localhost:{port}/index.html"); pg.wait_for_timeout(int(a.wait * 1000)); pg.screenshot(path=a.out + "_a.png")
        pg.mouse.click(900, 350); pg.wait_for_timeout(900); pg.screenshot(path=a.out + "_b.png")
        n = pg.evaluate("document.querySelectorAll('canvas').length"); b.close()
    print("canvases:", n, "| browser console problems:", logs if logs else "none"); print("screenshots:", a.out + "_a.png", a.out + "_b.png", "- LOOK at them")
finally:
    srv.terminate(); shutil.rmtree(tmp, ignore_errors=True)
