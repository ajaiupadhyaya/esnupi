import { useCallback, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useLocation, useNavigate } from "react-router-dom";
import { isResumeExitState, isResumeNavState, originSelector, type ResumeOrigin } from "@/lib/resume";
import { ResumeSheet } from "./ResumeSheet";

type Shown = { origin: ResumeOrigin; phase: "enter" | "exit"; key: string; clearState: boolean };

/**
 * Owns the résumé sheet while it's over the home page. Keeping the sheet here (not in the
 * /resume route) is what lets it play its exit however it was closed: ✕, Esc and the browser's
 * Back button all just leave /resume, and this host animates the sheet back into its link.
 */
export function ResumeOverlayHost() {
  const location = useLocation();
  const navigate = useNavigate();
  const [shown, setShown] = useState<Shown | null>(null);
  /* Set by the first ✕/Esc; until the next navigation lands, further closes are ignored, so a
     double-click can't go back twice (and off the site). */
  const closing = useRef(false);

  useLayoutEffect(() => {
    closing.current = false;
    const state: unknown = location.state;
    if (location.pathname === "/resume" && isResumeNavState(state)) {
      const { origin } = state;
      setShown((s) => (s && s.phase === "enter" && s.key === location.key ? s : { origin, phase: "enter", key: location.key, clearState: false }));
    } else if (location.pathname === "/" && isResumeExitState(state)) {
      // Closed after landing on /resume directly: the home page is now underneath.
      setShown({ origin: state.resumeExit, phase: "exit", key: location.key, clearState: true });
    } else {
      setShown((s) => (s && s.phase === "enter" ? { ...s, phase: "exit" } : s));
    }
  }, [location.key]); // eslint-disable-line react-hooks/exhaustive-deps

  /* Lock the page behind the sheet; Lenis ignores the sheet via data-lenis-prevent. */
  const locked = shown !== null;
  useLayoutEffect(() => {
    if (!locked) return;
    const html = document.documentElement;
    const body = document.body;
    const prevHtml = html.style.overflow;
    const prevBody = body.style.overflow;
    const prevGutter = html.style.scrollbarGutter;
    // Classic scrollbars (Windows, Linux): keep the scrollbar's space so the page doesn't reflow.
    if (window.innerWidth > html.clientWidth) html.style.scrollbarGutter = "stable";
    html.style.overflow = "hidden";
    body.style.overflow = "hidden";
    return () => {
      html.style.overflow = prevHtml;
      body.style.overflow = prevBody;
      html.style.scrollbarGutter = prevGutter;
    };
  }, [locked]);

  const onClose = useCallback(() => {
    if (closing.current || shown?.phase !== "enter") return;
    closing.current = true;
    navigate(-1);
  }, [navigate, shown?.phase]);

  const onExited = useCallback(() => {
    if (!shown) return;
    const link = document.querySelector<HTMLElement>(originSelector(shown.origin));
    link?.focus({ preventScroll: true });
    if (shown.clearState) navigate(`${location.pathname}${location.hash}`, { replace: true, state: null });
    setShown(null);
  }, [shown, navigate, location.pathname, location.hash]);

  if (!shown) return null;
  return createPortal(
    <ResumeSheet key={shown.key} mode="overlay" origin={shown.origin} phase={shown.phase} onClose={onClose} onExited={onExited} />,
    document.body,
  );
}
