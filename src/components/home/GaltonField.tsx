import { useEffect, useLayoutEffect, useRef, useState } from "react";

/**
 * "Fig. 0": the home page's opening figure. White hairlines are strung down the
 * blue field, then beads fall along them and stack into a real binomial sample
 * (a Galton board), so a bell curve builds itself in about two seconds. Scrolling
 * shrinks the beads back to bare wires as the hero leaves the screen.
 *
 * Decoration only: the canvas and caption are aria-hidden and never hold content.
 * The intro plays once per session; reduced motion, a repeat visit, or any input
 * during the intro shows the settled frame instead.
 */

const SESSION_KEY = "ajh:galton-intro";
const CAPTION_SPACE = 30; // px under the floor reserved for the caption
const HEADROOM = 120; // px kept clear above the tallest column (header row)
const LINE_ALPHA = 0.2;
const LINE_START = 0.1;
const LINE_DRAW = 0.5;
const LINE_STAGGER = 0.012;
const BEAD_START = 0.5;
const BEAD_SPREAD = 1.0;
const RESAMPLE_SPREAD = 0.7;
const LIFT_TIME = 0.68;
const SETTLE = 0.09;

type Bead = { col: number; y: number; start: number; land: number };
type Field = {
  w: number;
  h: number;
  floor: number;
  pitch: number;
  cols: number;
  n: number;
  draws: number;
  firstCol: number;
  d: number;
  counts: number[];
  beads: Bead[];
};
type Caption = { draws: number; n: number; left: number; counts: number[] };
type Mode = "intro" | "settled" | "lift" | "fall";

const clamp01 = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);
const easeOutCubic = (v: number) => 1 - (1 - v) ** 3;

function newSeed() {
  try {
    return crypto.getRandomValues(new Uint32Array(1))[0] || 1;
  } catch {
    return Math.floor(Math.random() * 2 ** 32) || 1;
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

/** `minLeft`: px from the field's left edge the mound must start after (keeps it off the name). */
function buildField(w: number, h: number, mean: number, seed: number, minLeft: number): Field {
  const floor = Math.max(60, h - CAPTION_SPACE);
  // Wire spacing sets the bead size: it grows with the window, up to 44px.
  const spacing = w < 700 ? 24 : Math.min(44, Math.max(32, w / 36));
  const cols = Math.max(9, Math.round(w / spacing));
  const pitch = w / cols;
  const n = Math.min(12, cols - 3);
  const nominalRow = pitch * 0.9;
  // Cap the height relative to the mound's width so a tall window still draws a bell, not a tower.
  const usable = Math.max(80, Math.min(floor - HEADROOM, (n + 1) * pitch * 1.15));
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
  const centre = Math.round(mean * cols - 0.5);
  const firstCol = Math.min(cols - n - 1, Math.max(0, centre - Math.floor(n / 2), Math.ceil(minLeft / pitch)));

  const stacked = new Array<number>(n + 1).fill(0);
  const beads = ks.map((k) => {
    const row = stacked[k]++;
    return { col: firstCol + k, y: floor - rowPitch * (row + 0.5), start: 0, land: 0 };
  });
  return { w, h, floor, pitch, cols, n, draws, firstCol, d, counts, beads };
}

/** Give each bead a fall window. Emission speeds up (sparse, then dense); returns the end time. */
function schedule(field: Field, t0: number, spread: number) {
  const lastLand = new Map<number, number>();
  const total = field.beads.length;
  let end = 0;
  field.beads.forEach((bead, i) => {
    const emit = t0 + spread * Math.sqrt(i / total);
    const fall = 0.2 + 0.4 * Math.sqrt((bead.y + field.d) / field.floor);
    // A bead never lands before the one beneath it.
    const land = Math.max(emit + fall, (lastLand.get(bead.col) ?? -Infinity) + 0.035);
    bead.start = land - fall;
    bead.land = land;
    lastLand.set(bead.col, land);
    end = Math.max(end, land + SETTLE);
  });
  return end;
}

export function GaltonField() {
  const wrapRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const captionRef = useRef<HTMLParagraphElement>(null);
  const [caption, setCaption] = useState<Caption | null>(null);
  const [hoverK, setHoverK] = useState<number | null>(null);
  const [ready, setReady] = useState(false);
  const [touch, setTouch] = useState(false);

  useEffect(() => {
    const wrap = wrapRef.current;
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!wrap || !canvas || !ctx) return;

    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const fine = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
    setTouch(!fine);

    let played = false;
    try {
      played = sessionStorage.getItem(SESSION_KEY) === "1";
      sessionStorage.setItem(SESSION_KEY, "1");
    } catch {
      /* storage blocked: play every time */
    }

    let field: Field | null = null;
    let lifting: Field | null = null;
    let seed = newSeed();
    let mode: Mode = played || reduced ? "settled" : "intro";
    let clock = 0;
    let endAt = 0;
    let raf = 0;
    let scrollRaf = 0;
    let dpr = 1;
    let settledAt = 0;
    let bottomDoc = 1;
    let lastHover: number | null = null;

    const progress = () => (reduced ? 0 : clamp01(window.scrollY / Math.max(1, bottomDoc * 0.9)));

    const publish = (f: Field) =>
      setCaption({ draws: f.draws, n: f.n, left: Math.max(16, f.firstCol * f.pitch + (f.pitch - f.d) / 2), counts: f.counts });

    function layout() {
      const rect = wrap!.getBoundingClientRect();
      dpr = Math.min(2, window.devicePixelRatio || 1);
      canvas!.width = Math.round(rect.width * dpr);
      canvas!.height = Math.round(rect.height * dpr);
      const mean = parseFloat(getComputedStyle(wrap!).getPropertyValue("--galton-mean")) || 0.7;
      // Start the mound right of the name when the name sits beside it (wide layouts).
      let minLeft = 0;
      const avoid = wrap!.parentElement?.querySelector("[data-galton-avoid]");
      if (avoid) {
        // Measure the glyphs, not the (full-width, block) elements around them.
        const range = document.createRange();
        const walker = document.createTreeWalker(avoid, NodeFilter.SHOW_TEXT);
        let right = -Infinity;
        let top = Infinity;
        for (let node = walker.nextNode(); node; node = walker.nextNode()) {
          range.selectNodeContents(node);
          const box = range.getBoundingClientRect();
          if (box.width === 0) continue;
          right = Math.max(right, box.right);
          top = Math.min(top, box.top);
        }
        if (right > -Infinity && top < rect.bottom - CAPTION_SPACE) minLeft = right - rect.left + 24;
      }
      field = buildField(rect.width, rect.height, mean, seed, minLeft);
      bottomDoc = rect.bottom + window.scrollY;
      publish(field);
    }

    function render(t: number) {
      const f = field;
      if (!f) return;
      const p = progress();
      ctx!.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx!.clearRect(0, 0, f.w, f.h);

      // Wires.
      const centre = (f.cols - 1) / 2;
      const lineAlpha = LINE_ALPHA * (1 - 0.6 * p);
      ctx!.lineWidth = 1;
      for (let c = 0; c < f.cols; c++) {
        const x = Math.round((c + 0.5) * f.pitch) + 0.5;
        const lp = mode === "intro" ? clamp01((t - LINE_START - Math.abs(c - centre) * LINE_STAGGER) / LINE_DRAW) : 1;
        if (lp <= 0) continue;
        const len = easeOutCubic(lp) * f.floor;
        ctx!.strokeStyle = `rgba(255,255,255,${lineAlpha})`;
        ctx!.beginPath();
        ctx!.moveTo(x, 0);
        ctx!.lineTo(x, len);
        ctx!.stroke();
        if (lp < 1) {
          const tip = ctx!.createLinearGradient(0, len - 48, 0, len);
          tip.addColorStop(0, "rgba(255,255,255,0)");
          tip.addColorStop(1, "rgba(255,255,255,0.55)");
          ctx!.strokeStyle = tip;
          ctx!.beginPath();
          ctx!.moveTo(x, Math.max(0, len - 48));
          ctx!.lineTo(x, len);
          ctx!.stroke();
        }
      }

      // Beads.
      const src = mode === "lift" && lifting ? lifting : f;
      const r = (src.d / 2) * (1 - p);
      if (r < 0.3) return;
      ctx!.fillStyle = "#fff";
      ctx!.beginPath();
      const total = src.beads.length;
      src.beads.forEach((bead, i) => {
        let y = bead.y;
        if (mode === "lift") {
          const delay = ((total - 1 - i) / total) * (LIFT_TIME - 0.3);
          const e = clamp01((t - delay) / 0.3);
          y = bead.y - (bead.y + src.d + 10) * e * e;
        } else if (mode === "intro" || mode === "fall") {
          if (t < bead.start) return;
          if (t < bead.land) {
            const s = (t - bead.start) / (bead.land - bead.start);
            y = -src.d + (bead.y + src.d) * s * s;
          } else {
            const u = (t - bead.land) / SETTLE;
            if (u < 1) y += 1.5 * Math.sin(Math.PI * u);
          }
        }
        const x = (bead.col + 0.5) * src.pitch;
        ctx!.moveTo(x + r, y);
        ctx!.arc(x, y, r, 0, Math.PI * 2);
      });
      ctx!.fill();
    }

    function settle() {
      cancelAnimationFrame(raf);
      mode = "settled";
      lifting = null;
      settledAt = performance.now();
      removeSkip();
      render(0);
      setReady(true);
    }

    function tick(now: number) {
      const t = (now - clock) / 1000;
      if (mode === "lift" && t >= LIFT_TIME) {
        lifting = null;
        layout();
        endAt = schedule(field!, 0.05, RESAMPLE_SPREAD);
        clock = now;
        mode = "fall";
        render(0);
        raf = requestAnimationFrame(tick);
        return;
      }
      render(t);
      if ((mode === "intro" || mode === "fall") && t >= endAt) {
        settle();
        return;
      }
      raf = requestAnimationFrame(tick);
    }

    // Any input during the intro skips to the settled frame.
    const skip = (event: Event) => {
      if (mode !== "intro") return;
      if (event.type === "scroll" && window.scrollY < 4) return;
      settle();
    };
    const skipEvents = ["wheel", "keydown", "pointerdown", "touchstart", "scroll"] as const;
    function removeSkip() {
      skipEvents.forEach((type) => window.removeEventListener(type, skip));
    }

    const onScroll = () => {
      if (mode !== "settled" || reduced || scrollRaf) return;
      scrollRaf = requestAnimationFrame(() => {
        scrollRaf = 0;
        render(0);
      });
    };

    const onClick = () => {
      if (mode !== "settled" || performance.now() - settledAt < 250 || !field) return;
      seed = newSeed();
      if (reduced) {
        layout();
        render(0);
        return;
      }
      lifting = field;
      mode = "lift";
      clock = performance.now();
      raf = requestAnimationFrame(tick);
    };

    const onMove = (event: PointerEvent) => {
      if (!field || mode !== "settled") return;
      const rect = canvas!.getBoundingClientRect();
      const k = Math.floor((event.clientX - rect.left) / field.pitch) - field.firstCol;
      const next = k >= 0 && k <= field.n ? k : null;
      if (next === lastHover) return;
      lastHover = next;
      setHoverK(next);
    };
    const onLeave = () => {
      lastHover = null;
      setHoverK(null);
    };

    const observer = new ResizeObserver(() => {
      const rect = wrap.getBoundingClientRect();
      if (field && Math.abs(rect.width - field.w) < 1 && Math.abs(rect.height - field.h) < 1) return;
      layout();
      if (mode === "settled") render(0);
      else settle();
    });

    layout();
    if (mode === "intro") {
      endAt = schedule(field!, BEAD_START, BEAD_SPREAD);
      clock = performance.now();
      skipEvents.forEach((type) => window.addEventListener(type, skip, { passive: true }));
      raf = requestAnimationFrame(tick);
    } else {
      settle();
    }
    observer.observe(wrap);
    window.addEventListener("scroll", onScroll, { passive: true });
    canvas.addEventListener("click", onClick);
    if (fine) {
      canvas.addEventListener("pointermove", onMove);
      canvas.addEventListener("pointerleave", onLeave);
    }

    return () => {
      cancelAnimationFrame(raf);
      cancelAnimationFrame(scrollRaf);
      removeSkip();
      observer.disconnect();
      window.removeEventListener("scroll", onScroll);
      canvas.removeEventListener("click", onClick);
      canvas.removeEventListener("pointermove", onMove);
      canvas.removeEventListener("pointerleave", onLeave);
    };
  }, []);

  let text = "";
  if (caption) {
    const count = hoverK === null ? 0 : caption.counts[hoverK] ?? 0;
    text = hoverK === null
      ? `Fig. 0 — ${caption.draws} draws, Binomial(${caption.n}, ½). ${touch ? "Tap" : "Click"} to resample.`
      : `k = ${hoverK}: ${count} of ${caption.draws} draws (${((count / caption.draws) * 100).toFixed(1)}%)`;
  }

  // Sit the caption under the mound, but never past the right edge of the screen.
  useLayoutEffect(() => {
    const p = captionRef.current;
    const wrap = wrapRef.current;
    if (!p || !wrap || !caption) return;
    const max = wrap.clientWidth - p.offsetWidth - 16;
    p.style.left = `${Math.max(16, Math.min(caption.left, max))}px`;
  }, [caption, text]);

  return (
    <div className="bp-field" ref={wrapRef} aria-hidden="true" data-ready={ready ? "" : undefined}>
      <canvas ref={canvasRef} />
      {caption && (
        <p className="bp-fig" ref={captionRef}>
          {text}
        </p>
      )}
    </div>
  );
}
