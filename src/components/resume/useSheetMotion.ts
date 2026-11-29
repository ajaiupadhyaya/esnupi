import { useLayoutEffect, useRef, type RefObject } from "react";
import gsap from "gsap";
import { originSelector, type ResumeOrigin } from "@/lib/resume";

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

/** The origin link's box, or null when it isn't laid out (e.g. the side column on phones). */
function originRect(origin: ResumeOrigin | null): DOMRect | null {
  if (!origin) return null;
  const el = document.querySelector<HTMLElement>(originSelector(origin));
  const r = el?.getBoundingClientRect();
  return r && r.width > 0 && r.height > 0 ? r : null;
}

/** The sheet's untransformed box in viewport coordinates (it may be mid-tween). */
function baseRect(layer: HTMLElement, sheet: HTMLElement) {
  return {
    left: sheet.offsetLeft - layer.scrollLeft,
    top: sheet.offsetTop - layer.scrollTop,
    width: sheet.offsetWidth,
    height: sheet.offsetHeight,
  };
}

/** FLIP offsets that put a sheet laid out at `base` over the box `to`. */
function flipTo(base: ReturnType<typeof baseRect>, to: DOMRect) {
  return {
    x: to.left - base.left,
    y: to.top - base.top,
    scaleX: to.width / base.width,
    scaleY: to.height / base.height,
  };
}

/**
 * Enter: the sheet grows out of the link that opened it while the blue field fades up; the page
 * image fades in once it lands, then the controls. Exit: the reverse, into the link's current box.
 * Without an origin link the sheet rises and fades; with reduced motion everything is instant.
 */
export function useSheetMotion(refs: SheetMotionRefs, { phase, origin, onExited }: SheetMotionOptions): void {
  const timeline = useRef<gsap.core.Timeline | null>(null);
  /** True while an exit is under way (or was cut short): a re-enter must undo it, not replay from the link. */
  const exiting = useRef(false);
  const onExitedRef = useRef(onExited);
  onExitedRef.current = onExited;

  useLayoutEffect(() => {
    const layer = refs.layerRef.current;
    const field = refs.fieldRef.current;
    const bar = refs.barRef.current;
    const sheet = refs.sheetRef.current;
    const img = refs.imgRef.current;
    if (!layer || !field || !bar || !sheet || !img) return;

    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    timeline.current?.kill();
    timeline.current = null;
    const settle = () => layer.setAttribute("data-ready", "");

    if (phase === "enter") {
      const from = originRect(origin);
      const resuming = exiting.current;
      exiting.current = false;
      // Landed on /resume directly, or reduced motion: show the sheet at rest.
      if (reduce || !origin) {
        if (resuming) gsap.set([sheet, img, bar, field], { clearProps: "transform,opacity" });
        settle();
        return;
      }
      // Forward pressed mid-exit: the exit left inline transform/opacity behind. Tween back from
      // wherever it stopped rather than snapping to the link and growing again.
      if (resuming) {
        const t = gsap.timeline({ onComplete: () => gsap.set(img, { clearProps: "opacity" }) });
        t.to(field, { opacity: 1, duration: 0.3, ease: "power2.out" }, 0);
        t.to(sheet, { x: 0, y: 0, scaleX: 1, scaleY: 1, opacity: 1, duration: 0.45, ease: "power3.out" }, 0);
        t.call(settle, [], 0.45);
        t.to(img, { opacity: 1, duration: 0.3, ease: "power1.out" }, 0.45);
        t.to(bar, { opacity: 1, duration: 0.25, ease: "power1.out" }, 0.6);
        timeline.current = t;
        return () => {
          t.kill();
        };
      }
      // Opacity only (not visibility): the close button inside must stay focusable while it fades in.
      gsap.set(bar, { opacity: 0 });
      const t = gsap.timeline();
      t.fromTo(field, { opacity: 0 }, { opacity: 1, duration: 0.45, ease: "power2.out" }, 0);
      if (from) {
        t.from(sheet, { ...flipTo(baseRect(layer, sheet), from), duration: 0.65, ease: "power3.out" }, 0);
      } else {
        t.from(sheet, { y: 24, opacity: 0, duration: 0.5, ease: "power3.out" }, 0.05);
      }
      // The image fades in by CSS (0.3s) once the layer is ready and the image has loaded.
      t.call(settle, [], 0.65);
      t.to(bar, { opacity: 1, duration: 0.25, ease: "power1.out" }, 0.95);
      timeline.current = t;
      return () => {
        t.kill();
      };
    }

    // Exit.
    exiting.current = true;
    if (reduce) {
      onExitedRef.current?.();
      return;
    }
    const to = originRect(origin);
    const t = gsap.timeline({ onComplete: () => onExitedRef.current?.() });
    t.to([img, bar], { opacity: 0, duration: 0.15, ease: "power1.in" }, 0);
    if (to) {
      t.to(sheet, { ...flipTo(baseRect(layer, sheet), to), duration: 0.5, ease: "power3.inOut" }, 0.15);
      t.to(sheet, { opacity: 0, duration: 0.12, ease: "power1.in" }, 0.53);
    } else {
      t.to(sheet, { y: 24, opacity: 0, duration: 0.35, ease: "power2.in" }, 0.1);
    }
    t.to(field, { opacity: 0, duration: 0.4, ease: "power2.inOut" }, 0.25);
    timeline.current = t;
    return () => {
      t.kill();
    };
  }, [phase, origin]); // eslint-disable-line react-hooks/exhaustive-deps
}
