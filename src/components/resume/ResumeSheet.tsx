import { useEffect, useRef, useState } from "react";
import {
  RESUME_DOWNLOAD_NAME,
  RESUME_PDF_HREF,
  RESUME_SRC,
  RESUME_SRCSET,
  fitSheet,
  printResume,
  type ResumeOrigin,
  type SheetRect,
} from "@/lib/resume";
import { useSheetMotion } from "./useSheetMotion";
import "./resume.css";

export type ResumeSheetProps = {
  /** "page": /resume landed on directly. "overlay": opened over the home page. */
  mode: "page" | "overlay";
  /** The home-page link the sheet grows out of / returns to; null = no origin (fade). */
  origin: ResumeOrigin | null;
  phase: "enter" | "exit";
  onClose: () => void;
  onExited?: () => void;
};

const TITLE = "Résumé — Ajai Upadhyaya";

function measure(): SheetRect {
  // The build-time prerender (no window) only needs the markup; any size will do.
  if (typeof window === "undefined") return fitSheet(1280, 800);
  return fitSheet(window.innerWidth, window.innerHeight);
}

export function ResumeSheet({ mode, origin, phase, onClose, onExited }: ResumeSheetProps) {
  const [rect, setRect] = useState<SheetRect>(measure);
  const [loaded, setLoaded] = useState(false);
  const [failed, setFailed] = useState(false);
  const layerRef = useRef<HTMLDivElement>(null);
  const fieldRef = useRef<HTMLDivElement>(null);
  const barRef = useRef<HTMLElement>(null);
  const sheetRef = useRef<HTMLAnchorElement>(null);
  const imgRef = useRef<HTMLImageElement>(null);
  const closeRef = useRef<HTMLButtonElement>(null);
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;

  useSheetMotion({ layerRef, fieldRef, barRef, sheetRef, imgRef }, { phase, origin, onExited });

  useEffect(() => {
    const onResize = () => setRect(measure());
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  /* A cached image can finish before React attaches onLoad. */
  useEffect(() => {
    if (imgRef.current?.complete && imgRef.current.naturalWidth > 0) setLoaded(true);
  }, []);

  /* Esc closes; Tab stays inside the sheet while it's a dialog over the home page. */
  useEffect(() => {
    if (phase !== "enter") return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        onCloseRef.current();
        return;
      }
      if (e.key !== "Tab" || mode !== "overlay" || !layerRef.current) return;
      const items = layerRef.current.querySelectorAll<HTMLElement>("a[href], button:not([disabled])");
      if (items.length === 0) return;
      const first = items[0];
      const last = items[items.length - 1];
      if (!layerRef.current.contains(document.activeElement)) {
        // Focus fell to <body> (a click on the blue field): don't let Tab walk into the page behind.
        e.preventDefault();
        (e.shiftKey ? last : first).focus();
      } else if (e.shiftKey && document.activeElement === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [phase, mode]);

  useEffect(() => {
    if (phase === "enter") closeRef.current?.focus({ preventScroll: true });
  }, [phase]);

  /* Over the home page the SEO head still sees "/", so name the tab here. */
  useEffect(() => {
    if (mode !== "overlay") return;
    const previous = document.title;
    document.title = `${TITLE} | ajaiupadhyaya.com`;
    return () => {
      document.title = previous;
    };
  }, [mode]);

  const Heading = mode === "page" ? "h1" : "h2";

  return (
    <div
      ref={layerRef}
      className="rs-layer"
      data-mode={mode}
      data-phase={phase}
      data-lenis-prevent
      role={mode === "overlay" ? "dialog" : undefined}
      aria-modal={mode === "overlay" ? true : undefined}
      aria-labelledby="rs-title"
    >
      <div ref={fieldRef} className="rs-field" aria-hidden />
      <header ref={barRef} className="rs-bar">
        <Heading id="rs-title" className="rs-title">
          {TITLE}
        </Heading>
        <nav className="rs-actions" aria-label="Résumé">
          <a href={RESUME_PDF_HREF} download={RESUME_DOWNLOAD_NAME}>
            Download PDF
          </a>
          <button type="button" onClick={printResume}>
            Print
          </button>
          <button ref={closeRef} type="button" className="rs-close" aria-label="Close résumé" onClick={onClose}>
            ✕
          </button>
        </nav>
      </header>
      <div className="rs-content" style={{ height: rect.top + rect.height + 24 }}>
        <a
          ref={sheetRef}
          className="rs-sheet"
          href={RESUME_PDF_HREF}
          target="_blank"
          rel="noopener"
          style={{ left: rect.left, top: rect.top, width: rect.width, height: rect.height }}
        >
          <img
            ref={imgRef}
            src={RESUME_SRC}
            srcSet={RESUME_SRCSET}
            sizes={`${Math.round(rect.width)}px`}
            width={1275}
            height={1650}
            alt="Ajai Upadhyaya's résumé, one page. Opens the PDF."
            data-loaded={loaded ? "" : undefined}
            onLoad={() => setLoaded(true)}
            onError={() => setFailed(true)}
            hidden={failed}
            decoding="async"
          />
          {failed && <span className="rs-fallback">Open the résumé (PDF) ↗</span>}
        </a>
      </div>
    </div>
  );
}
