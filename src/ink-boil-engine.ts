/**
 * ink-boil-engine.ts  -  dependency-free WebGL engine for the "hand-redrawn ink boil" look
 * (Oyasumi Punpun anime-teaser style): 1-bit black ink on white paper, redrawn on threes (~8 fps),
 * lines wobble a hair every redraw, line thickness breathes, grain crawls along the edges, captions
 * pop in whole in flat handwritten colour and boil too. Shots hard-cut. Nothing else moves.
 *
 * A "plate" is a greyscale image where INK IS DARK (paper = white). Make one with scripts/make_plate.py.
 * All size parameters are fractions of the canvas WIDTH, so the look is resolution independent.
 */

export interface BoilParams {
  fps: number;            // timeline fps the cadence is counted in                      (25)
  hold: number;           // frames each drawing is held -> redraws/s = fps/hold          (3)
  longHoldChance: number; // chance a hold lasts hold+1 frames (uneven, hand-made beat)   (0.12)
  wobble: number;         // peak line displacement per redraw                            (0.0028)
  wobbleScale: number;    // size of the wobble patches                                   (0.06)
  breathe: number;        // line-thickness breathing (threshold modulation)              (0.10)
  grain: number;          // edge grain strength, 0..0.5                                  (0.30)
  grainScale: number;     // grain speck size                                             (0.0034)
  soften: number;         // pre-threshold blur radius (thickens + rounds edges)          (0.0012)
  threshold: number;      // ink amount: higher = fatter ink                              (0.5)
  edge: number;           // threshold edge softness; small = crisp 1-bit                 (0.04)
  speck: number;          // white pinholes inside solid ink, per-redraw density          (0.012)
  dust: number;           // black crumbs just outside edges, per-redraw density          (0.012)
}

export const DEFAULT_BOIL: BoilParams = {
  fps: 25, hold: 3, longHoldChance: 0.12,
  wobble: 0.0028, wobbleScale: 0.06, breathe: 0.10,
  grain: 0.30, grainScale: 0.0034, soften: 0.0012, threshold: 0.5, edge: 0.04, speck: 0.012, dust: 0.012,
};

export interface CaptionSpec {
  text: string;
  at?: number;       // seconds after the shot starts (default 0.6). A later caption replaces the earlier one.
  x?: number;        // left edge, fraction of plate width   (default 0.025, as in the reference)
  y?: number;        // top edge, fraction of plate height   (default 0.13)
  size?: number;     // font size, fraction of plate height  (default 0.07; a 2nd, quieter caption: 0.05)
  rotate?: number;   // degrees (default -2)
  maxWidth?: number; // wrap width, fraction of plate width  (default 0.62)
}

export interface Shot {
  plate: string | HTMLImageElement | HTMLCanvasElement; // URL / data URI / element; ink = dark
  duration?: number;          // seconds on screen (default 4)
  captions?: CaptionSpec[];
  caption?: string;           // shorthand for one caption
  captionAt?: number;
}

export interface InkBoilOptions {
  shots: Shot[];
  ink?: string;               // default #000000
  paper?: string;             // default #ffffff, or "transparent" to sit on your own background
  captionColor?: string;      // default #561a55 (the purple of the reference captions)
  captionFont?: string;       // CSS font-family stack for the handwriting
  captionWeight?: string;     // default "700"
  boil?: Partial<BoilParams>;
  loop?: boolean;             // default true
  autoplay?: boolean;         // default true; false = only advances via next()/goTo()
  reducedMotion?: boolean;    // default: follows prefers-reduced-motion
  seed?: number;              // changes the random sequence
  preserveDrawingBuffer?: boolean; // tests/screenshots only
  onShot?: (index: number) => void;
}

export interface InkBoilHandle {
  ready: Promise<void>;
  frame(t: number): void;     // render the state at time t seconds (deterministic; used by tests)
  next(): void; goTo(i: number): void;
  play(): void; pause(): void;
  resize(): void;
  stats(): { redraw: number; shot: number; draws: number };
  destroy(): void;
}

const DEFAULT_FONT = "'Caveat Brush','Caveat','Segoe Print','Bradley Hand','Marker Felt','Comic Sans MS',cursive";

const VERT = `
attribute vec2 aPos; void main(){ gl_Position = vec4(aPos,0.,1.); }`;

const FRAG = `
precision highp float;
uniform sampler2D uPlate, uCap;
uniform vec2  uRes, uFit;
uniform float uSeed, uWobble, uWobbleScale, uBreathe, uGrain, uGrainScale, uSoften, uTh, uEdge, uSpeck, uDust, uStill, uHasCap, uTransparent;
uniform vec3  uInk, uPaper, uCapCol;

float hash12(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * .1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float vnoise(vec2 p){
  vec2 i = floor(p), f = fract(p); f = f*f*(3. - 2.*f);
  return mix(mix(hash12(i), hash12(i+vec2(1.,0.)), f.x), mix(hash12(i+vec2(0.,1.)), hash12(i+vec2(1.,1.)), f.x), f.y);
}
// ink coverage 0..1 of one layer for this redraw
float inkLayer(sampler2D tex, vec2 q, float aspect, float seed){
  vec2 o  = vec2(mod(seed*7.31, 97.), mod(seed*3.17, 89.)) * 1.7;
  float am = .2 + 2.2 * pow(vnoise(q/(uWobbleScale*3.) + o + 23.), 2.);      // patchy: most strokes nearly still, some jump
  vec2 d  = (vec2(vnoise(q/uWobbleScale + o), vnoise(q/uWobbleScale + o + 41.7)) - .5) * 2. * uWobble * am * (1.-uStill);
  vec2 uv = (q + d) / vec2(1., aspect);                       // canvas uv, displaced
  vec2 pu = (uv - .5) / uFit + .5;                             // plate uv (contain-fit)
  vec2 r  = vec2(uSoften, uSoften) / vec2(1., aspect) / uFit;  // blur radius in plate uv
  float L = texture2D(tex, pu).r * 4.
          + (texture2D(tex, pu + vec2( r.x, 0.)).r + texture2D(tex, pu - vec2( r.x, 0.)).r
           + texture2D(tex, pu + vec2(0.,  r.y)).r + texture2D(tex, pu - vec2(0.,  r.y)).r) * 2.
          + (texture2D(tex, pu + r).r + texture2D(tex, pu - r).r
           + texture2D(tex, pu + vec2(r.x,-r.y)).r + texture2D(tex, pu + vec2(-r.x, r.y)).r);
  L /= 16.;
  bool outside = pu.x < 0. || pu.y < 0. || pu.x > 1. || pu.y > 1.;
  if (outside) L = 1.;
  vec2 gq = q / uGrainScale;
  float g  = mix(hash12(floor(gq) + o*13.), vnoise(gq*1.3 + o*7.), .45) - .5;  // crisp specks + a little clumping
  float b  = (vnoise(q/(uWobbleScale*1.7) + o + 9.1) - .5) * uBreathe * (1.-uStill);
  float Lp = L + g * uGrain * 2.;
  float th = uTh + b;
  float ink = 1. - smoothstep(th - uEdge, th + uEdge, Lp);
  vec2 rw = r * 4.;                                                           // is there ink close by?
  float Lw = min(min(texture2D(tex, pu + vec2(rw.x, 0.)).r, texture2D(tex, pu - vec2(rw.x, 0.)).r),
                 min(texture2D(tex, pu + vec2(0., rw.y)).r, texture2D(tex, pu - vec2(0., rw.y)).r));
  if (outside) Lw = 1.;                                                       // letterbox is clean paper
  float inside = 1. - smoothstep(.0, .35, min(L, Lw));
  float s1 = hash12(floor(q / (uGrainScale * .8)) + o * 5.3), s2 = hash12(floor(q / (uGrainScale * .8)) + o * 3.1 + 71.);
  ink *= 1. - step(s1, uSpeck) * inside;                                      // pinholes in the blacks
  ink = max(ink, step(s2, uDust) * (1. - smoothstep(.0, .6, Lw)) * (1. - inside));   // crumbs next to the lines
  return ink;
}
void main(){
  float aspect = uRes.y / uRes.x;
  vec2 q = gl_FragCoord.xy / uRes.x;
  float art = inkLayer(uPlate, q, aspect, uSeed);
  float cap = uHasCap > .5 ? inkLayer(uCap, q, aspect, uSeed + 31.) : 0.;
  vec3 c = mix(uPaper, uInk, art);
  c = mix(c, uCapCol, cap);
  float a = mix(1., max(art, cap), uTransparent);
  gl_FragColor = vec4(mix(c, c * a, uTransparent), a);          // premultiplied when transparent
}`;

function parseColor(css: string): [number, number, number] {
  const c = document.createElement("canvas"); c.width = c.height = 1;
  const x = c.getContext("2d")!; x.fillStyle = "#000"; x.fillStyle = css; x.fillRect(0, 0, 1, 1);
  const d = x.getImageData(0, 0, 1, 1).data; return [d[0] / 255, d[1] / 255, d[2] / 255];
}
function mulberry32(a: number) { return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((res, rej) => { const i = new Image(); i.crossOrigin = "anonymous"; i.onload = () => res(i); i.onerror = () => rej(new Error("ink-boil: cannot load " + src.slice(0, 80))); i.src = src; });
}

interface Loaded { tex: WebGLTexture; w: number; h: number; shot: Shot; start: number; end: number; caps: CaptionSpec[]; }

export function createInkBoil(canvas: HTMLCanvasElement, opts: InkBoilOptions): InkBoilHandle {
  const P: BoilParams = { ...DEFAULT_BOIL, ...(opts.boil || {}) };
  const loop = opts.loop !== false;
  const reduced = opts.reducedMotion ?? (typeof matchMedia !== "undefined" && matchMedia("(prefers-reduced-motion: reduce)").matches);
  const transparent = (opts.paper || "").toLowerCase() === "transparent";
  const font = opts.captionFont || DEFAULT_FONT, weight = opts.captionWeight || "700";

  const ctx = (canvas.getContext("webgl2", { alpha: true, premultipliedAlpha: true, antialias: false, preserveDrawingBuffer: !!opts.preserveDrawingBuffer })
    || canvas.getContext("webgl", { alpha: true, premultipliedAlpha: true, antialias: false, preserveDrawingBuffer: !!opts.preserveDrawingBuffer })) as WebGLRenderingContext | WebGL2RenderingContext | null;
  if (!ctx) throw new Error("ink-boil: WebGL not available");
  const gl: WebGLRenderingContext | WebGL2RenderingContext = ctx;
  const isGL2 = typeof WebGL2RenderingContext !== "undefined" && gl instanceof WebGL2RenderingContext;

  const sh = (type: number, src: string) => { const s = gl.createShader(type)!; gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error("ink-boil shader: " + gl.getShaderInfoLog(s)); return s; };
  const prog = gl.createProgram()!; const vs = sh(gl.VERTEX_SHADER, VERT), fs = sh(gl.FRAGMENT_SHADER, FRAG);
  gl.attachShader(prog, vs); gl.attachShader(prog, fs); gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error("ink-boil link: " + gl.getProgramInfoLog(prog));
  gl.useProgram(prog);
  const buf = gl.createBuffer()!; gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const aPos = gl.getAttribLocation(prog, "aPos"); gl.enableVertexAttribArray(aPos); gl.vertexAttribPointer(aPos, 2, gl.FLOAT, false, 0, 0);
  const U: Record<string, WebGLUniformLocation | null> = {};
  for (const n of ["uPlate", "uCap", "uRes", "uFit", "uSeed", "uWobble", "uWobbleScale", "uBreathe", "uGrain", "uGrainScale", "uSoften", "uTh", "uEdge", "uSpeck", "uDust", "uStill", "uHasCap", "uTransparent", "uInk", "uPaper", "uCapCol"]) U[n] = gl.getUniformLocation(prog, n);
  gl.uniform1i(U.uPlate, 0); gl.uniform1i(U.uCap, 1);
  const inkC = parseColor(opts.ink || "#000000"), paperC = parseColor(transparent ? "#ffffff" : opts.paper || "#ffffff"), capC = parseColor(opts.captionColor || "#561a55");
  gl.uniform3f(U.uInk, ...inkC); gl.uniform3f(U.uPaper, ...paperC); gl.uniform3f(U.uCapCol, ...capC);
  gl.uniform1f(U.uTransparent, transparent ? 1 : 0);
  gl.uniform1f(U.uWobble, P.wobble); gl.uniform1f(U.uWobbleScale, P.wobbleScale); gl.uniform1f(U.uBreathe, P.breathe);
  gl.uniform1f(U.uGrain, P.grain); gl.uniform1f(U.uGrainScale, P.grainScale); gl.uniform1f(U.uSoften, P.soften);
  gl.uniform1f(U.uTh, P.threshold); gl.uniform1f(U.uEdge, P.edge); gl.uniform1f(U.uSpeck, P.speck); gl.uniform1f(U.uDust, P.dust); gl.uniform1f(U.uStill, reduced ? 1 : 0);
  gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND);

  const makeTex = (src: TexImageSource) => {
    const t = gl.createTexture()!; gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, 1);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.LUMINANCE, gl.LUMINANCE, gl.UNSIGNED_BYTE, src);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    if (isGL2) { gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); }
    else gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    return t;
  };
  const capTex = makeTex((() => { const c = document.createElement("canvas"); c.width = c.height = 2; const x = c.getContext("2d")!; x.fillStyle = "#fff"; x.fillRect(0, 0, 2, 2); return c; })());
  const capCanvas = document.createElement("canvas"); const capCtx = capCanvas.getContext("2d")!;

  let loaded: Loaded[] = []; let total = 0; let destroyed = false;
  let curShot = -1, curCap: CaptionSpec | null | undefined = undefined, lastDrawKey = "", draws = 0, lastRedraw = 0;
  let t0 = 0, paused = opts.autoplay === false, pausedAt = 0, raf = 0;

  // ---- redraw clock: when does the drawing change? (3 frames mostly, 4 sometimes) ----
  const rnd = mulberry32(((opts.seed ?? 1) * 2654435761) >>> 0); const redrawTimes: number[] = [0];
  const redrawAt = (t: number) => {
    while (redrawTimes[redrawTimes.length - 1] <= t) redrawTimes.push(redrawTimes[redrawTimes.length - 1] + (P.hold + (rnd() < P.longHoldChance ? 1 : 0)) / P.fps);
    let lo = 0, hi = redrawTimes.length - 1; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (redrawTimes[m] <= t) lo = m; else hi = m - 1; } return lo;
  };

  const drawCaption = (shot: Loaded, c: CaptionSpec | null) => {
    const W = shot.w, H = shot.h; capCanvas.width = W; capCanvas.height = H;
    capCtx.fillStyle = "#fff"; capCtx.fillRect(0, 0, W, H);
    if (c) {
      const size = (c.size ?? 0.07) * H; capCtx.fillStyle = "#000"; capCtx.strokeStyle = "#000";
      capCtx.font = `${weight} ${size}px ${font}`; capCtx.textBaseline = "top"; capCtx.lineJoin = "round"; capCtx.lineWidth = size * 0.018;
      const maxW = (c.maxWidth ?? 0.62) * W, words = c.text.split(/\s+/), lines: string[] = []; let line = "";
      for (const w of words) { const tst = line ? line + " " + w : w; if (capCtx.measureText(tst).width > maxW && line) { lines.push(line); line = w; } else line = tst; } if (line) lines.push(line);
      capCtx.save(); capCtx.translate((c.x ?? 0.025) * W, (c.y ?? 0.13) * H); capCtx.rotate(((c.rotate ?? -2) * Math.PI) / 180);
      lines.forEach((l, i) => { capCtx.strokeText(l, 0, i * size * 1.08); capCtx.fillText(l, 0, i * size * 1.08); }); capCtx.restore();
    }
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, capTex); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, 1);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.LUMINANCE, gl.LUMINANCE, gl.UNSIGNED_BYTE, capCanvas);
    if (isGL2) gl.generateMipmap(gl.TEXTURE_2D);
  };

  const ready = (async () => {
    if (document.fonts && document.fonts.load) { try { await document.fonts.load(`${weight} 40px ${font}`); } catch { /* fallback font is fine */ } }
    let t = 0;
    for (const s of opts.shots) {
      const img = typeof s.plate === "string" ? await loadImage(s.plate) : s.plate;
      const w = (img as HTMLImageElement).naturalWidth || (img as HTMLCanvasElement).width, h = (img as HTMLImageElement).naturalHeight || (img as HTMLCanvasElement).height;
      gl.activeTexture(gl.TEXTURE0); const tex = makeTex(img);
      const dur = s.duration ?? 4; const caps = (s.captions ?? (s.caption ? [{ text: s.caption, at: s.captionAt }] : [])).map(c => ({ ...c, at: c.at ?? 0.6 })).sort((a, b) => a.at! - b.at!);
      loaded.push({ tex, w, h, shot: s, start: t, end: t + dur, caps }); t += dur;
    }
    total = t; if (destroyed) return;
    // canvas takes the aspect of the first plate unless the page sized it
    if (!canvas.style.aspectRatio && !canvas.style.height) canvas.style.aspectRatio = `${loaded[0].w} / ${loaded[0].h}`;
    if (!canvas.style.width) canvas.style.width = "100%"; canvas.style.display = canvas.style.display || "block";
    resize(); t0 = performance.now(); frame(0); loopTick();
  })();

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2), r = canvas.getBoundingClientRect();
    const w = Math.max(2, Math.round(r.width * dpr)), h = Math.max(2, Math.round(r.height * dpr));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    gl.viewport(0, 0, w, h); lastDrawKey = ""; if (loaded.length) frame(lastT);
  }

  let lastT = 0;
  const wrapT = (t: number) => (!total ? 0 : loop ? t % total : Math.min(t, total - 0.001));
  function shotAt(t: number): number {
    const tt = wrapT(t); for (let i = 0; i < loaded.length; i++) if (tt < loaded[i].end) return i; return loaded.length - 1;
  }
  function frame(t: number) {
    if (!loaded.length || destroyed) return; lastT = t;
    const si = shotAt(t), S = loaded[si];
    const local = wrapT(t) - S.start;
    let cap: CaptionSpec | null = null; for (const c of S.caps) if (local >= (c.at as number)) cap = c;
    if (reduced) { cap = S.caps.length ? S.caps[S.caps.length - 1] : null; }
    const redraw = reduced ? 0 : redrawAt(t);
    const key = `${si}|${redraw}|${cap ? S.caps.indexOf(cap) : -1}|${canvas.width}x${canvas.height}`;
    if (key === lastDrawKey) return; lastDrawKey = key;
    if (si !== curShot) { curShot = si; opts.onShot && opts.onShot(si); }
    if (cap !== curCap || si !== lastCapShot) { curCap = cap; lastCapShot = si; drawCaption(S, cap); }
    const ca = canvas.width / canvas.height, pa = S.w / S.h;
    gl.uniform2f(U.uRes, canvas.width, canvas.height);
    gl.uniform2f(U.uFit, pa > ca ? 1 : pa / ca, pa > ca ? ca / pa : 1);
    gl.uniform1f(U.uSeed, (redraw + si * 131 + (opts.seed ?? 1) * 7) % 100000);
    gl.uniform1f(U.uHasCap, cap ? 1 : 0);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, S.tex);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, capTex);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); draws++; lastRedraw = redraw;
  }
  let lastCapShot = -1;

  function loopTick() {
    if (destroyed) return; raf = requestAnimationFrame(loopTick);
    if (paused) return; frame((performance.now() - t0) / 1000);
  }
  const ro = typeof ResizeObserver !== "undefined" ? new ResizeObserver(() => resize()) : null; ro && ro.observe(canvas);
  const vis = () => { if (document.hidden) handle.pause(); else if (opts.autoplay !== false) handle.play(); };
  document.addEventListener("visibilitychange", vis);
  let io: IntersectionObserver | null = null;
  if (typeof IntersectionObserver !== "undefined") { io = new IntersectionObserver(es => { for (const e of es) { if (e.isIntersecting) { if (opts.autoplay !== false && !document.hidden) handle.play(); } else handle.pause(); } }); io.observe(canvas); }

  const handle: InkBoilHandle = {
    ready, frame,
    next() { handle.goTo(curShot + 1); },
    goTo(i) {                                   // jump the timeline to the start of shot i (it keeps playing from there)
      if (!loaded.length) return; const tgt = loaded[((i % loaded.length) + loaded.length) % loaded.length].start;
      if (paused) { pausedAt = tgt; frame(tgt); } else t0 = performance.now() - tgt * 1000;
    },
    play() { if (!paused) return; paused = false; t0 = performance.now() - pausedAt * 1000; },
    pause() { if (paused) return; paused = true; pausedAt = lastT; },
    resize,
    stats: () => ({ redraw: lastRedraw, shot: curShot, draws }),
    destroy() {
      destroyed = true; cancelAnimationFrame(raf); ro && ro.disconnect(); io && io.disconnect(); document.removeEventListener("visibilitychange", vis);
      loaded.forEach(l => gl.deleteTexture(l.tex)); gl.deleteTexture(capTex); gl.deleteBuffer(buf); gl.deleteProgram(prog); gl.deleteShader(vs); gl.deleteShader(fs);
      const ext = gl.getExtension("WEBGL_lose_context"); ext && ext.loseContext();
    },
  };
  return handle;
}
