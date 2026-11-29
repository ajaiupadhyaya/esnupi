import { useLayoutEffect, type RefObject } from "react";
import type { ResumeOrigin } from "@/lib/resume";

export type SheetMotionRefs = {
  layerRef: RefObject<HTMLDivElement | null>;
  fieldRef: RefObject<HTMLDivElement | null>;
  barRef: RefObject<HTMLElement | null>;
  sheetRef: RefObject<HTMLAnchorElement | null>;
  imgRef: RefObject<HTMLImageElement | null>;
};

export type SheetMotionOptions = {
  phase: "enter" | "exit";
  origin: ResumeOrigin | null;
  onExited?: () => void;
};

/** Placeholder: settle instantly. Replaced by the FLIP animation in the next step. */
export function useSheetMotion(refs: SheetMotionRefs, { phase, onExited }: SheetMotionOptions): void {
  useLayoutEffect(() => {
    const layer = refs.layerRef.current;
    if (!layer) return;
    if (phase === "enter") layer.setAttribute("data-ready", "");
    else onExited?.();
  }, [phase]); // eslint-disable-line react-hooks/exhaustive-deps
}
