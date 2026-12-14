"use client";
/**
 * InkBoil.tsx - React component for the hand-redrawn "ink boil" look (Oyasumi Punpun teaser style).
 * Needs only React + ./ink-boil-engine.ts (no three.js). Transparent-paper mode lets it sit on your own background.
 *
 *   import InkBoil from "./InkBoil";
 *   <InkBoil
 *     className="w-full max-w-xl"
 *     shots={[
 *       { plate: "/ink/portrait_plate.png", duration: 5, captions: [{ text: "who's that guy?", at: 0.8 }] },
 *       { plate: "/ink/hand_plate.png", duration: 4 },
 *     ]}
 *   />
 *
 * Plates are greyscale PNGs, ink = dark (scripts/make_plate.py). Put them in your public/ folder.
 * Handwriting font: `npm i @fontsource/caveat-brush` and `import "@fontsource/caveat-brush";` once in your app
 * (then pass captionWeight="400"), or pass your own captionFont. Click / tap advances to the next shot.
 */
import { useEffect, useMemo, useRef } from "react";
import type { CSSProperties } from "react";
import { createInkBoil } from "./ink-boil-engine";
import type { InkBoilHandle, InkBoilOptions } from "./ink-boil-engine";

export interface InkBoilProps extends Omit<InkBoilOptions, "preserveDrawingBuffer"> {
  className?: string;
  style?: CSSProperties;
  ariaLabel?: string;
  clickToAdvance?: boolean; // default true when there is more than one shot
}

export default function InkBoil({ className, style, ariaLabel = "Hand-drawn ink illustration", clickToAdvance = true, ...opts }: InkBoilProps) {
  const ref = useRef<HTMLCanvasElement>(null);
  const handle = useRef<InkBoilHandle | null>(null);
  const optsRef = useRef(opts); optsRef.current = opts;

  // Re-create the scene only when something that matters actually changes (not on every parent render).
  const key = useMemo(() => JSON.stringify({
    s: opts.shots.map(s => ({ ...s, plate: typeof s.plate === "string" ? s.plate : "[element]" })),
    i: opts.ink, p: opts.paper, c: opts.captionColor, f: opts.captionFont, w: opts.captionWeight, b: opts.boil, l: opts.loop, a: opts.autoplay, r: opts.reducedMotion, d: opts.seed,
  }), [opts.shots, opts.ink, opts.paper, opts.captionColor, opts.captionFont, opts.captionWeight, opts.boil, opts.loop, opts.autoplay, opts.reducedMotion, opts.seed]);

  useEffect(() => {
    const canvas = ref.current; if (!canvas) return;
    let h: InkBoilHandle | null = null;
    try { h = createInkBoil(canvas, optsRef.current); handle.current = h; h.ready.catch(e => console.error(e)); }
    catch (e) { console.error(e); }
    return () => { h?.destroy(); handle.current = null; };   // frees GL textures/program, observers, RAF
  }, [key]);

  return (
    <canvas
      ref={ref} role="img" aria-label={ariaLabel} className={className}
      style={{ display: "block", width: "100%", cursor: clickToAdvance && opts.shots.length > 1 ? "pointer" : undefined, ...style }}
      onClick={() => { if (clickToAdvance && opts.shots.length > 1) handle.current?.next(); }}
    />
  );
}
