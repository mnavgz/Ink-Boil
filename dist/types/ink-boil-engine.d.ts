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
    fps: number;
    hold: number;
    longHoldChance: number;
    wobble: number;
    wobbleScale: number;
    breathe: number;
    grain: number;
    grainScale: number;
    soften: number;
    threshold: number;
    edge: number;
    speck: number;
    dust: number;
}
export declare const DEFAULT_BOIL: BoilParams;
export interface CaptionSpec {
    text: string;
    at?: number;
    x?: number;
    y?: number;
    size?: number;
    rotate?: number;
    maxWidth?: number;
}
export interface Shot {
    plate: string | HTMLImageElement | HTMLCanvasElement;
    duration?: number;
    captions?: CaptionSpec[];
    caption?: string;
    captionAt?: number;
}
export interface InkBoilOptions {
    shots: Shot[];
    ink?: string;
    paper?: string;
    captionColor?: string;
    captionFont?: string;
    captionWeight?: string;
    boil?: Partial<BoilParams>;
    loop?: boolean;
    autoplay?: boolean;
    reducedMotion?: boolean;
    seed?: number;
    preserveDrawingBuffer?: boolean;
    onShot?: (index: number) => void;
}
export interface InkBoilHandle {
    ready: Promise<void>;
    frame(t: number): void;
    next(): void;
    goTo(i: number): void;
    play(): void;
    pause(): void;
    resize(): void;
    stats(): {
        redraw: number;
        shot: number;
        draws: number;
    };
    destroy(): void;
}
export declare function createInkBoil(canvas: HTMLCanvasElement, opts: InkBoilOptions): InkBoilHandle;
