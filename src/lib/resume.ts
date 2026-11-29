import type { Location } from "react-router-dom";
import resumeSmall from "@/assets/resume/resume-1275.webp";
import resumeLarge from "@/assets/resume/resume-2550.webp";

/** The real document: download and print target. Rendered by scripts/render-resume.py. */
export const RESUME_PDF_HREF = "/reports/ajai-upadhyaya-resume.pdf";
export const RESUME_DOWNLOAD_NAME = "Ajai-Upadhyaya-Resume.pdf";
/** US Letter: height / width. */
export const RESUME_RATIO = 11 / 8.5;
export const RESUME_SRCSET = `${resumeSmall} 1275w, ${resumeLarge} 2550w`;
export const RESUME_SRC = resumeSmall;

/** Which home-page link opened the sheet; the sheet grows out of it and returns to it. */
export type ResumeOrigin = "panel" | "side";

/** History state when /resume is opened over the home page (background-location pattern). */
export type ResumeNavState = { backgroundLocation: Location; origin: ResumeOrigin };

/** History state on "/" after closing a directly-landed /resume: play the exit toward this link. */
export type ResumeExitState = { resumeExit: ResumeOrigin };

export type SheetRect = { left: number; top: number; width: number; height: number };

export const RESUME_BAR = 56;
const WIDE = 900;

/**
 * Where the sheet rests. Wide screens: the largest letter-sized box that fits under the top bar,
 * so the whole page is visible. Narrow screens: full width (16px gutters), and the layer scrolls.
 */
export function fitSheet(vw: number, vh: number): SheetRect {
  if (vw > WIDE) {
    const maxW = vw - 48;
    const maxH = vh - RESUME_BAR - 24;
    const width = Math.max(0, Math.min(maxW, maxH / RESUME_RATIO));
    const height = width * RESUME_RATIO;
    return { left: (vw - width) / 2, top: RESUME_BAR, width, height };
  }
  const width = Math.max(0, vw - 32);
  return { left: 16, top: RESUME_BAR, width, height: width * RESUME_RATIO };
}

export function originSelector(origin: ResumeOrigin): string {
  return `[data-resume-origin="${origin}"]`;
}

export function isResumeNavState(state: unknown): state is ResumeNavState {
  const s = state as Partial<ResumeNavState> | null;
  return !!s && typeof s === "object" && !!s.backgroundLocation && (s.origin === "panel" || s.origin === "side");
}

export function isResumeExitState(state: unknown): state is ResumeExitState {
  const s = state as Partial<ResumeExitState> | null;
  return !!s && typeof s === "object" && (s.resumeExit === "panel" || s.resumeExit === "side");
}

let preloaded = false;
/** Warm the page image on hover/focus so it's decoded by the time the sheet lands. */
export function preloadResumeImage(): void {
  if (preloaded || typeof window === "undefined") return;
  preloaded = true;
  const img = new Image();
  img.sizes = `${Math.round(fitSheet(window.innerWidth, window.innerHeight).width)}px`;
  img.srcset = RESUME_SRCSET;
  img.src = RESUME_SRC;
}

type UAData = { brands?: { brand: string }[] };

/**
 * Print the real PDF (not the web page). Desktop Chrome/Edge print a same-origin PDF from a hidden
 * iframe, which opens the print dialog directly. Everywhere else (Safari, Firefox, phones, where
 * Android can't even render a PDF in a frame) open the PDF in a new tab instead. That happens
 * synchronously inside the click, so popup blockers allow it, and the user prints from the viewer.
 */
export function printResume(): void {
  const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  const brands = (navigator as Navigator & { userAgentData?: UAData }).userAgentData?.brands ?? [];
  const chromium = brands.some((b) => /Chromium/i.test(b.brand));
  if (!finePointer || !chromium) {
    window.open(RESUME_PDF_HREF, "_blank", "noopener");
    return;
  }
  const frame = document.createElement("iframe");
  frame.setAttribute("aria-hidden", "true");
  frame.tabIndex = -1;
  frame.style.cssText = "position:fixed;right:0;bottom:0;width:0;height:0;border:0;visibility:hidden";
  frame.onload = () => {
    try {
      frame.contentWindow?.focus();
      frame.contentWindow?.print();
    } catch {
      /* Same-origin, so this shouldn't throw; if it does the Download button still works. */
    }
    // Leave the frame long enough for the print dialog to read it.
    window.setTimeout(() => frame.remove(), 60_000);
  };
  frame.src = RESUME_PDF_HREF;
  document.body.appendChild(frame);
}
