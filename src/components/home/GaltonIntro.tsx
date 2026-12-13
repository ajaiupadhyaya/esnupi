import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";

/**
 * First-visit loading animation for the home page ("Fig. 0"). On the site's blue,
 * white hairlines string down the screen, then beads fall along them and stack
 * into a real binomial sample (a Galton board), so a bell curve builds itself.
 *
 * The handoff is a retraction, not a fade: the blue field pulls back into the
 * page's blue panel (desktop: from the right; phones: from below) while the
 * wires squeeze in with it and the bell shrinks whole into the panel's figure
 * plate, where it dissolves into the particle network (Fig. 1). The page's sheet
 * content rises in on top as the blue uncovers it (html[data-ajh-intro]), so the
 * intro's last frame is the page's first, the way deshaw.com's bead grid is the
 * hero its headline lands on.
 *
 * Once per session. Reduced motion or a repeat visit: never shown. Any input
 * (wheel, key, pointer, touch) skips straight to a quicker handoff. Decoration only.
 */

const SESSION_KEY = "ajh:galton-intro";
const LINE_ALPHA = 0.22;
const LINE_START = 0.1;
const LINE_DRAW = 0.5;
const LINE_STAGGER = 0.012;
const BEAD_START = 0.5;
const BEAD_SPREAD = 1.0;
const SETTLE = 0.09;
const HOLD = 0.5;
const HANDOFF = 1.15; // blue retracts into the panel, the bell files into Fig. 1
const SKIP_HANDOFF = 0.6;
const DISSOLVE = 0.4; // then the overlay fades into the panel underneath (CSS)
const REVEAL_ATTR = "data-ajh-intro"; // on <html>: "hold" hides the sheet, "reveal" brings it in
const REVEAL_CLEAR = 1.9; // s after the reveal starts, once the sheet's stagger has finished

type Bead = { col: number; y: number; start: number; land: number };
type Field = { w: number; h: number; floor: number; pitch: number; cols: number; n: number; draws: number; firstCol: number; d: number; beads: Bead[] };

const clamp01 = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);
const easeOutCubic = (v: number) => 1 - (1 - v) ** 3;
const easeInOutCubic = (v: number) => (v < 0.5 ? 4 * v * v * v : 1 - (-2 * v + 2) ** 3 / 2);
const lerp = (a: number, b: number, e: number) => a + (b - a) * e;

type Box = { x: number; y: number; w: number; h: number };

/** The element's box, clipped to the viewport; null if it isn't laid out on screen. */
function viewportBox(selector: string, w: number, h: number): Box | null {
  const el = document.querySelector(selector);
  if (!el) return null;
  const r = el.getBoundingClientRect();
  const x0 = Math.max(0, r.left);
  const y0 = Math.max(0, r.top);
  const x1 = Math.min(w, r.right);
  const y1 = Math.min(h, r.bottom);
  return x1 - x0 > 8 && y1 - y0 > 8 ? { x: x0, y: y0, w: x1 - x0, h: y1 - y0 } : null;
}

function shouldPlay() {
  if (typeof window === "undefined") return false;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return false;
  try {
    return sessionStorage.getItem(SESSION_KEY) !== "1";
  } catch {
    return true;
  }
}

/** mulberry32: small, fast, seedable. */
function rng(seed: number) {
  let s = seed | 0;
  return () => {
    s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** P(K = floor(n/2)) for K ~ Binomial(n, 1/2): the tallest column's expected share. */
function peakProbability(n: number) {
  let c = 1;
  const k = Math.floor(n / 2);
  for (let i = 0; i < k; i++) c = (c * (n - i)) / (i + 1);
  return c / 2 ** n;
}

function buildField(w: number, h: number, seed: number): Field {
  const floor = Math.round(h * 0.64);
  const narrow = w < 700;
  const cols = Math.max(9, Math.round(w / (narrow ? 26 : 38)));
  const pitch = w / cols;
  // A large n spreads the draws over more columns: a wide bell rather than a spike.
  const n = Math.min(36, cols - 3);
  const nominalRow = pitch * 0.9;
  // Cap the height against the bell's visible width (±2σ) so it reads wider than tall.
  // Phones have few columns, so there the cap comes from the column count instead.
  const visibleWidth = 2 * Math.sqrt(n) * pitch;
  const usable = Math.max(80, Math.min(floor * 0.8, narrow ? (n + 1) * pitch * 1.2 : visibleWidth * 1.05));
  const draws = Math.min(240, Math.max(24, Math.round(((usable / nominalRow) * 0.82) / peakProbability(n))));

  const rand = rng(seed);
  const counts = new Array<number>(n + 1).fill(0);
  const ks: number[] = [];
  for (let i = 0; i < draws; i++) {
    let k = 0;
    for (let j = 0; j < n; j++) if (rand() < 0.5) k++;
    ks.push(k);
    counts[k]++;
  }

  // Lay out from the sample actually drawn, so an unusually tall column still fits.
  const rowPitch = Math.min(nominalRow, usable / Math.max(...counts));
  const d = Math.min(pitch * 0.78, rowPitch * 0.94);
  const firstCol = Math.max(0, Math.round((cols - (n + 1)) / 2));
  const stacked = new Array<number>(n + 1).fill(0);
  const beads = ks.map((k) => {
    const row = stacked[k]++;
    return { col: firstCol + k, y: floor - rowPitch * (row + 0.5), start: 0, land: 0 };
  });

  // Emission speeds up (sparse, then dense); a bead never lands before the one beneath it.
  const lastLand = new Map<number, number>();
  beads.forEach((bead, i) => {
    const emit = BEAD_START + BEAD_SPREAD * Math.sqrt(i / draws);
    const fall = 0.2 + 0.4 * Math.sqrt((bead.y + d) / floor);
    const land = Math.max(emit + fall, (lastLand.get(bead.col) ?? -Infinity) + 0.035);
    bead.start = land - fall;
    bead.land = land;
    lastLand.set(bead.col, land);
  });
  return { w, h, floor, pitch, cols, n, draws, firstCol, d, beads };
}

export function GaltonIntro({ onReveal }: { onReveal?: () => void }) {
  const [active, setActive] = useState(shouldPlay);
  const [caption, setCaption] = useState<{ text: string; left: number; top: number } | null>(null);
  const [captionOn, setCaptionOn] = useState(false);
  const [handing, setHanding] = useState(false); // the blue now lives on the canvas
  const [leaving, setLeaving] = useState<string | null>(null); // CSS transition once leaving
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const revealRef = useRef(onReveal);
  revealRef.current = onReveal;

  // The sheet stays hidden under the intro, then staggers in on "reveal". Cleared on
  // unmount and shortly after the stagger ends, so the page's own transitions return.
  const clearTimer = useRef(0);
  useEffect(() => {
    if (!active) return;
    document.documentElement.setAttribute(REVEAL_ATTR, "hold");
  }, [active]);
  useEffect(
    () => () => {
      window.clearTimeout(clearTimer.current);
      document.documentElement.removeAttribute(REVEAL_ATTR);
    },
    [],
  );

  useEffect(() => {
    if (!active) return;
    try {
      sessionStorage.setItem(SESSION_KEY, "1");
    } catch {
      /* storage blocked */
    }
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;

    const w = window.innerWidth;
    const h = window.innerHeight;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    const seed = (crypto.getRandomValues?.(new Uint32Array(1))[0] ?? Date.now()) || 1;
    const f = buildField(w, h, seed);
    const buildEnd = Math.max(...f.beads.map((b) => b.land)) + SETTLE;
    setCaption({
      text: `Fig. 0 — ${f.draws} draws, Binomial(${f.n}, ½)`,
      // Under the bell's visible left edge (mean − 2σ), not its empty outer columns.
      left: Math.max(16, (f.firstCol + f.n / 2 - Math.sqrt(f.n)) * f.pitch),
      top: f.floor + 14,
    });

    // The bell's own box: the drawn sample, edge column to edge column, floor to peak.
    const bellTop = Math.min(...f.beads.map((b) => b.y)) - f.d / 2;
    const bell: Box = {
      x: f.firstCol * f.pitch,
      y: bellTop,
      w: (f.n + 1) * f.pitch,
      h: Math.max(1, f.floor - bellTop),
    };
    const screen: Box = { x: 0, y: 0, w, h };
    const blue = getComputedStyle(document.querySelector(".ajh-root") ?? document.documentElement).getPropertyValue("--ajh-blue").trim() || "#004225";

    const t0 = performance.now();
    let handAt = buildEnd + HOLD; // seconds on the intro clock
    let handLen = HANDOFF;
    let inHandoff = false;
    let raf = 0;
    let finished = false;
    let fadeTimer = 0;
    let captionShown = false;

    /** Where the blue field ends up, and where the bell ends up inside it. */
    const targets = () => {
      const panel = viewportBox(".ajh-panel", w, h);
      if (!panel) return null;
      const plate = viewportBox(".ajh-fig__plate", w, h);
      const p = plate ?? { x: panel.x + panel.w * 0.2, y: panel.y + panel.h * 0.3, w: panel.w * 0.6, h: panel.h * 0.4 };
      // The bell shrinks whole (one scale, so it stays a bell), centred in the plate
      // a little below the middle, where the particle network will take over.
      const k = Math.min((p.w * 0.86) / bell.w, (p.h * 0.7) / bell.h);
      const bw = bell.w * k;
      const bh = bell.h * k;
      return { panel, bellTo: { x: p.x + (p.w - bw) / 2, y: p.y + (p.h - bh) * 0.62, w: bw, h: bh }, k };
    };

    const render = (now: number) => {
      // The board stops where the handoff starts: beads already falling are caught mid-air.
      const t = Math.min(now, handAt);
      const e = now > handAt ? easeInOutCubic(clamp01((now - handAt) / handLen)) : 0;
      const tg = e > 0 ? targets() : null;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);

      // Screen → panel, applied to the blue field and the wires alike.
      const field: Box = tg
        ? { x: lerp(0, tg.panel.x, e), y: lerp(0, tg.panel.y, e), w: lerp(w, tg.panel.w, e), h: lerp(h, tg.panel.h, e) }
        : screen;
      const fx = (x: number) => field.x + (x / w) * field.w;
      const fy = (y: number) => field.y + (y / h) * field.h;
      if (inHandoff) {
        ctx.fillStyle = blue;
        ctx.fillRect(field.x, field.y, field.w, field.h);
      }

      const centre = (f.cols - 1) / 2;
      const lineAlpha = LINE_ALPHA * (1 - clamp01(e / 0.8));
      ctx.lineWidth = 1;
      ctx.strokeStyle = `rgba(247,245,233,${lineAlpha})`;
      for (let c = 0; c < f.cols; c++) {
        const lp = clamp01((t - LINE_START - Math.abs(c - centre) * LINE_STAGGER) / LINE_DRAW);
        if (lp <= 0 || lineAlpha <= 0) continue;
        const x = Math.round(fx((c + 0.5) * f.pitch)) + 0.5;
        const len = easeOutCubic(lp) * f.floor;
        ctx.beginPath();
        ctx.moveTo(x, fy(0));
        ctx.lineTo(x, fy(len));
        ctx.stroke();
        if (lp < 1 && e === 0) {
          const tip = ctx.createLinearGradient(0, len - 48, 0, len);
          tip.addColorStop(0, "rgba(247,245,233,0)");
          tip.addColorStop(1, "rgba(247,245,233,0.55)");
          ctx.strokeStyle = tip;
          ctx.beginPath();
          ctx.moveTo(x, Math.max(0, len - 48));
          ctx.lineTo(x, len);
          ctx.stroke();
          ctx.strokeStyle = `rgba(247,245,233,${lineAlpha})`;
        }
      }

      // Beads: the whole bell scales down into the figure plate, Fig. 0 filed as Fig. 1.
      const r0 = f.d / 2;
      const r = tg ? lerp(r0, Math.max(1, r0 * tg.k), e) : r0;
      if (r < 0.3) return;
      ctx.fillStyle = "#f7f5e9";
      ctx.beginPath();
      for (const bead of f.beads) {
        if (t < bead.start) continue;
        let y = bead.y;
        if (t < bead.land) {
          const s = (t - bead.start) / (bead.land - bead.start);
          y = -f.d + (bead.y + f.d) * s * s;
        } else {
          const u = (t - bead.land) / SETTLE;
          if (u < 1) y += 1.5 * Math.sin(Math.PI * u);
        }
        let x = (bead.col + 0.5) * f.pitch;
        if (tg) {
          const p = tg.bellTo;
          x = lerp(x, p.x + ((x - bell.x) / bell.w) * p.w, e);
          y = lerp(y, p.y + ((y - bell.y) / bell.h) * p.h, e);
        }
        ctx.moveTo(x + r, y);
        ctx.arc(x, y, r, 0, Math.PI * 2);
      }
      ctx.fill();
    };

    const finish = () => {
      if (finished) return;
      finished = true;
      cancelAnimationFrame(raf);
      removeSkip();
      setActive(false);
    };

    // The page arrives on top of the intro's last beat, not after it.
    const reveal = () => {
      document.documentElement.setAttribute(REVEAL_ATTR, "reveal");
      revealRef.current?.();
      window.clearTimeout(clearTimer.current);
      clearTimer.current = window.setTimeout(
        () => document.documentElement.removeAttribute(REVEAL_ATTR),
        REVEAL_CLEAR * 1000,
      );
    };

    const beginHandoff = (len: number) => {
      inHandoff = true;
      handLen = len;
      setCaptionOn(false);
      setHanding(true);
      reveal();
      // No panel on screen (an odd layout): fall back to a plain fade.
      if (!targets()) {
        setLeaving(`opacity ${len}s ease`);
        fadeTimer = window.setTimeout(finish, len * 1000 + 40);
        return;
      }
      fadeTimer = window.setTimeout(() => {
        setLeaving(`opacity ${DISSOLVE}s ease`);
        fadeTimer = window.setTimeout(finish, DISSOLVE * 1000 + 40);
      }, len * 1000);
    };

    const tick = (now: number) => {
      const t = (now - t0) / 1000;
      if (!captionShown && t >= buildEnd) {
        captionShown = true;
        setCaptionOn(true);
      }
      if (t >= handAt && !inHandoff) beginHandoff(HANDOFF);
      render(t);
      raf = requestAnimationFrame(tick);
    };

    // Any input skips to a quicker handoff.
    const skip = () => {
      if (inHandoff) return;
      handAt = (performance.now() - t0) / 1000;
      beginHandoff(SKIP_HANDOFF);
    };
    const skipEvents = ["wheel", "keydown", "pointerdown", "touchstart"] as const;
    function removeSkip() {
      skipEvents.forEach((type) => window.removeEventListener(type, skip));
    }
    skipEvents.forEach((type) => window.addEventListener(type, skip, { passive: true }));
    raf = requestAnimationFrame(tick);

    return () => {
      cancelAnimationFrame(raf);
      window.clearTimeout(fadeTimer);
      removeSkip();
    };
  }, [active]);

  if (!active) return null;
  return createPortal(
    <div
      className="ajh-intro"
      aria-hidden="true"
      data-handing={handing ? "" : undefined}
      data-leaving={leaving === null ? undefined : ""}
      style={leaving === null ? undefined : { transition: leaving }}
    >
      <canvas ref={canvasRef} />
      {caption && (
        <p className="ajh-intro__fig" data-on={captionOn ? "" : undefined} style={{ left: caption.left, top: caption.top }}>
          {caption.text}
        </p>
      )}
    </div>,
    document.body,
  );
}
