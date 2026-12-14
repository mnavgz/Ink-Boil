import type { CSSProperties } from "react";
import type { InkBoilOptions } from "./ink-boil-engine";
export interface InkBoilProps extends Omit<InkBoilOptions, "preserveDrawingBuffer"> {
    className?: string;
    style?: CSSProperties;
    ariaLabel?: string;
    clickToAdvance?: boolean;
}
export default function InkBoil({ className, style, ariaLabel, clickToAdvance, ...opts }: InkBoilProps): import("react").JSX.Element;
