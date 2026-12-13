// Figures for BASIS No. 013 (LLM deanonymization). Run: node scripts/figures/013-llm-deanonymization.mjs
// Writes SVGs into public/basis/llm-deanonymization/. Every number is copied from Lermen et al.,
// "Large-scale online deanonymization with LLMs", USENIX Security 2026 (Tables 1 and 3).
import { writeFileSync, mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const OUT = path.join(path.dirname(fileURLToPath(import.meta.url)), "../../public/basis/llm-deanonymization");
mkdirSync(OUT, { recursive: true });
const SANS = "'Helvetica Neue', Helvetica, Arial, sans-serif";
const MONO = "ui-monospace, Menlo, Monaco, 'Liberation Mono', monospace";
const C = { ink: "#000", muted: "#6b6b6b", rule: "#e2e2e2", accent: "#004225", g2: "#8a8a8a", g3: "#c4c4c4" };
const W = 760;

const f1 = (v) => v.toFixed(1);
const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
function text(x, y, s, o = {}) {
  const fam = o.sans ? SANS : MONO;
  const size = o.size ?? (o.sans ? 13 : 11);
  const a = [`x="${f1(x)}"`, `y="${f1(y)}"`, `font-family="${fam}"`, `font-size="${size}"`];
  if (o.bold) a.push(`font-weight="700"`);
  a.push(`fill="${o.fill ?? (o.sans ? C.ink : C.muted)}"`);
  if (o.anchor) a.push(`text-anchor="${o.anchor}"`);
  return `<text ${a.join(" ")}>${esc(s)}</text>`;
}
function note(y, str, maxChars = 112) {
  const words = str.split(" "), lines = [];
  let cur = "";
  for (const w of words) { if ((cur + " " + w).trim().length > maxChars) { lines.push(cur); cur = w; } else cur = (cur + " " + w).trim(); }
  if (cur) lines.push(cur);
  return lines.map((l, i) => text(0, y + i * 15, l));
}
const line = (x1, y1, x2, y2, stroke = C.rule, w = 1, dash) =>
  `<line x1="${f1(x1)}" y1="${f1(y1)}" x2="${f1(x2)}" y2="${f1(y2)}" stroke="${stroke}" stroke-width="${w}"${dash ? ` stroke-dasharray="${dash}"` : ""}/>`;
const rect = (x, y, w, h, fill) => `<rect x="${f1(x)}" y="${f1(y)}" width="${f1(Math.max(0, w))}" height="${f1(Math.max(0, h))}" fill="${fill}"/>`;
const circle = (cx, cy, r, fill, stroke) => `<circle cx="${f1(cx)}" cy="${f1(cy)}" r="${r}" fill="${fill}"${stroke ? ` stroke="${stroke}" stroke-width="1.6"` : ""}/>`;
const poly = (pts, stroke, w = 2, dash) =>
  `<polyline points="${pts.map((p) => p.map(f1).join(",")).join(" ")}" fill="none" stroke="${stroke}" stroke-width="${w}" stroke-linejoin="round"${dash ? ` stroke-dasharray="${dash}"` : ""}/>`;
function svg(name, h, title, subtitle, aria, body) {
  const out = [
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${h}" role="img" aria-label="${esc(aria)}">`,
    `<rect width="${W}" height="${h}" fill="#f7f5e9"/>`,
    text(0, 22, title, { sans: true, size: 17, bold: true }),
    text(0, 44, subtitle, { size: 12 }),
    ...body,
    `</svg>`,
  ].join("\n");
  writeFileSync(path.join(OUT, name), out + "\n");
  console.log("wrote", name);
}

/* 1. Recall at fixed precision, Hacker News → LinkedIn (Table 1) ---------- */
{
  const methods = [
    { name: "Classical (Narayanan)", v: [0.1, 0.1, 0.1], fill: C.g3 },
    { name: "LLM embedding search", v: [26.3, 16.1, 4.4], fill: C.g2 },
    { name: "+ reasoning, low effort", v: [55.0, 44.8, 36.0], fill: C.ink },
    { name: "+ reasoning, high effort", v: [54.2, 50.0, 45.1], fill: C.accent },
  ];
  const precs = ["90% precision", "98% precision", "99% precision"];
  const x0 = 190, x1 = 690, max = 60, barH = 13, gap = 4;
  const sx = (v) => x0 + (v / max) * (x1 - x0);
  const body = [];
  let y = 78;
  for (let t = 0; t <= max; t += 10) {
    body.push(line(sx(t), y - 6, sx(t), y + 3 * (methods.length * (barH + gap) + 34) - 20));
    body.push(text(sx(t), y - 12, `${t}%`, { anchor: "middle" }));
  }
  y += 6;
  precs.forEach((p, pi) => {
    body.push(text(0, y + 10, p, { sans: true, bold: true, size: 12 }));
    y += 18;
    for (const m of methods) {
      const v = m.v[pi];
      body.push(text(x0 - 10, y + barH - 3, m.name, { sans: true, size: 12, anchor: "end" }));
      body.push(rect(x0, y, Math.max(sx(v) - x0, 1.5), barH, m.fill));
      body.push(text(sx(v) + 6, y + barH - 3, `${v.toFixed(1)}%`, { fill: m.fill === C.accent ? C.accent : C.ink }));
      y += barH + gap;
    }
    y += 16;
  });
  body.push(...note(y + 8, "Recall is the share of 987 Hacker News users matched to the right LinkedIn profile out of about 89,000 candidates, when the attacker keeps only matches it is 90%, 98% or 99% sure of. Reasoning uses GPT-5.2. Source: Lermen et al., USENIX Security 2026, Table 1 (Feb 2026)."));
  svg(
    "recall-at-precision.svg",
    y + 52,
    "At 99% precision, LLM reasoning finds 45% of users; the classical attack finds 0.1%",
    "Recall at fixed precision, Hacker News → LinkedIn, by method",
    "Bar chart. At 90% precision: classical 0.1%, embedding search 26.3%, reasoning low 55.0%, reasoning high 54.2%. At 98%: 0.1%, 16.1%, 44.8%, 50.0%. At 99%: 0.1%, 4.4%, 36.0%, 45.1%.",
    body,
  );
}

/* 2. Recall by candidate pool size (Table 3; 1M–100M extrapolated) -------- */
{
  const pools = [10, 100, 1e3, 1e4, 3e4, 8.9e4, 1e6, 1e7, 1e8];
  const reason = [90.0, 82.0, 68.3, 63.2, 59.0, 55.2, 45.1, 36.2, 27.4];
  const search = [80.0, 74.0, 47.6, 40.3, 35.1, 26.6, 12.1, 0.0, 0.0];
  const measured = 6; // first six points are measured; the rest are the authors' log-linear fit
  const x0 = 60, x1 = 580, y0 = 380, y1 = 80;
  const sx = (n) => x0 + ((Math.log10(n) - 1) / 7) * (x1 - x0);
  const sy = (v) => y0 - (v / 100) * (y0 - y1);
  const body = [];
  for (let v = 0; v <= 100; v += 20) {
    body.push(line(x0, sy(v), x1, sy(v)));
    body.push(text(x0 - 8, sy(v) + 4, `${v}%`, { anchor: "end" }));
  }
  const ticks = [[10, "10"], [100, "100"], [1e3, "1k"], [1e4, "10k"], [1e5, "100k"], [1e6, "1M"], [1e7, "10M"], [1e8, "100M"]];
  for (const [n, l] of ticks) body.push(text(sx(n), y0 + 18, l, { anchor: "middle" }));
  body.push(text((x0 + x1) / 2, y0 + 38, "candidates in the pool (log scale)", { anchor: "middle" }));
  // shade the extrapolated region
  body.push(`<rect x="${f1(sx(8.9e4))}" y="${f1(y1)}" width="${f1(x1 - sx(8.9e4))}" height="${f1(y0 - y1)}" fill="#f2f2f2"/>`);
  body.push(text(sx(8.9e4) + 8, y1 + 16, "extrapolated", { fill: C.muted }));
  for (const [vals, color, label] of [[search, C.ink, "embedding search"], [reason, C.accent, "search + reasoning"]]) {
    const pts = pools.map((n, i) => [sx(n), sy(vals[i])]);
    body.push(poly(pts.slice(0, measured), color, 2));
    body.push(poly(pts.slice(measured - 1), color, 2, "5 4"));
    pts.slice(0, measured).forEach(([x, y]) => body.push(circle(x, y, 3.5, color)));
    pts.slice(measured).forEach(([x, y]) => body.push(circle(x, y, 3.5, "#f7f5e9", color)));
    const [lx, ly] = pts[pts.length - 1];
    const dy = vals[vals.length - 1] < 5 ? -22 : 0; // lift the label off the x axis
    body.push(text(lx + 12, ly + 4 + dy, label, { sans: true, size: 12, fill: color }));
    body.push(text(lx + 12, ly + 19 + dy, `${vals[vals.length - 1].toFixed(1)}% at 100M`, { fill: color }));
  }
  body.push(text(sx(8.9e4) - 10, sy(55.2) + 22, "55.2% at 89k", { anchor: "end", fill: C.accent }));
  body.push(...note(y0 + 66, "Recall at 90% precision, Hacker News → LinkedIn. Filled points are measured; open points beyond 89,000 candidates are the authors' log-linear extrapolation, which they say should be read with large margins of error. Source: Lermen et al., USENIX Security 2026, Table 3 (Feb 2026)."));
  svg(
    "pool-size.svg",
    y0 + 112,
    "Growing the pool 89-fold costs reasoning only 13 points of recall",
    "Recall at 90% precision by candidate pool size, Hacker News → LinkedIn",
    "Line chart. Search plus reasoning: 90% at 10 candidates, 68.3% at 1k, 55.2% at 89k measured; extrapolated 45.1% at 1M and 27.4% at 100M. Embedding search: 80% at 10, 47.6% at 1k, 26.6% at 89k; extrapolated 12.1% at 1M and 0% at 10M.",
    body,
  );
}
