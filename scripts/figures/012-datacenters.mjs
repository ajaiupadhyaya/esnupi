// Figures for BASIS No. 012 (datacenters). Run: node scripts/figures/012-datacenters.mjs
// Writes SVGs into public/basis/datacenters/. Model figures read model.js, so the issue, the
// figures and the interactive page share one set of numbers. Data tables below carry their sources.
import { writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

await import("../../public/basis/datacenters/model.js");
const M = globalThis.DCModel;

const OUT = path.join(path.dirname(fileURLToPath(import.meta.url)), "../../public/basis/datacenters");
const SANS = "'Helvetica Neue', Helvetica, Arial, sans-serif";
const MONO = "ui-monospace, Menlo, Monaco, 'Liberation Mono', monospace";
const C = { ink: "#000", muted: "#6b6b6b", rule: "#e2e2e2", accent: "#004225", g1: "#7a7a7a", g2: "#8a8a8a", g3: "#c4c4c4", wash: "#f2f2f2" };
const W = 760;

const f1 = (v) => v.toFixed(1);
const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

function text(x, y, s, o = {}) {
  const fam = o.sans ? SANS : MONO;
  const size = o.size ?? (o.sans ? 13 : 11);
  const attrs = [`x="${f1(x)}"`, `y="${f1(y)}"`, `font-family="${fam}"`, `font-size="${size}"`];
  if (o.bold) attrs.push(`font-weight="700"`);
  attrs.push(`fill="${o.fill ?? (o.sans ? C.ink : C.muted)}"`);
  if (o.anchor) attrs.push(`text-anchor="${o.anchor}"`);
  return `<text ${attrs.join(" ")}>${esc(s)}</text>`;
}
// Wrap a footnote to the figure width (11px mono is about 6.6px a character).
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
const circle = (cx, cy, r, fill) => `<circle cx="${f1(cx)}" cy="${f1(cy)}" r="${r}" fill="${fill}"/>`;
const poly = (pts, stroke, w = 2, dash) =>
  `<polyline points="${pts.map((p) => p.map(f1).join(",")).join(" ")}" fill="none" stroke="${stroke}" stroke-width="${w}" stroke-linejoin="round"${dash ? ` stroke-dasharray="${dash}"` : ""}/>`;

function svg(name, h, title, subtitle, body) {
  const out = [
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${h}" role="img" aria-label="${esc(title)}">`,
    `<rect width="${W}" height="${h}" fill="#f7f5e9"/>`,
    text(0, 22, title, { sans: true, size: 17, bold: true }),
    text(0, 44, subtitle, { size: 12 }),
    ...body,
    `</svg>`,
  ].join("\n");
  writeFileSync(path.join(OUT, name), out + "\n");
  console.log("wrote", name);
}
function legend(x, y, items) {
  const out = [];
  let cx = x;
  for (const it of items) {
    if (it.line) out.push(line(cx, y - 4, cx + 16, y - 4, it.color, 2, it.dash));
    else out.push(rect(cx, y - 9, 10, 10, it.color));
    out.push(text(cx + (it.line ? 22 : 15), y, it.label));
    cx += (it.line ? 22 : 15) + it.label.length * 6.8 + 16;
  }
  return out;
}

/* 1. Capex by company ------------------------------------------------------ */
{
  // $B. Sources: SEC XBRL (purchases of PP&E; Meta incl. finance-lease principal; Amazon gross);
  // 2026 = latest guidance midpoint from Q3 2026 calls. Microsoft fiscal years to June, 2026 =
  // calendar-2026 guidance incl. finance leases (~$170B, Oct 2026). Oracle fiscal years to May,
  // so its 2023–2026 columns are FY24–FY27 (FY27 = $90–95B reported capex guidance).
  const cos = [
    { name: "Microsoft", v: [28.1, 44.5, 64.6, 170] },
    { name: "Alphabet", v: [32.3, 52.5, 91.4, 200] },
    { name: "Amazon", v: [52.7, 83.0, 131.8, 220] },
    { name: "Meta", v: [28.1, 39.2, 72.2, 140] },
    { name: "Oracle", v: [6.9, 21.2, 55.7, 92.5] },
  ];
  const years = ["2023", "2024", "2025", "2026 guide"];
  const cols = [C.g3, C.g2, C.ink, C.accent];
  const sum = (i) => cos.reduce((s, c) => s + c.v[i], 0);
  const top = 92, bot = 300, L = 40, R = 0, ymax = 250;
  const y = (v) => bot - ((bot - top) * v) / ymax;
  const panel = (W - L - R) / cos.length, bw = 22, gap = 4;
  const body = [...legend(L, 70, years.map((t, i) => ({ label: t, color: cols[i] })))];
  for (const t of [0, 50, 100, 150, 200, 250]) {
    body.push(line(L, y(t), W - R, y(t), t === 0 ? C.ink : C.rule));
    body.push(text(L - 8, y(t) + 4, String(t), { anchor: "end" }));
  }
  cos.forEach((c, i) => {
    const x0 = L + panel * i + (panel - (4 * bw + 3 * gap)) / 2;
    c.v.forEach((v, j) => {
      const x = x0 + j * (bw + gap);
      body.push(rect(x, y(v), bw, bot - y(v), cols[j]));
      if (j === 3) body.push(text(x + bw / 2, y(v) - 6, "$" + (v % 1 ? v.toFixed(1) : v), { anchor: "middle", fill: C.ink }));
    });
    body.push(text(L + panel * i + panel / 2, bot + 20, c.name, { sans: true, anchor: "middle" }));
  });
  body.push(...note(345, `Totals: 2024 $${sum(1).toFixed(0)}B; 2025 $${sum(2).toFixed(0)}B; 2026 guidance $${sum(3).toFixed(0)}B. Microsoft: fiscal years to June; 2026 is calendar-year guidance including finance leases. Oracle: fiscal years to May, so the columns are FY24–FY27. Meta includes finance-lease principal; Amazon is gross purchases.`));
  svg("capex.svg", 388, `Five companies plan about $${Math.round(sum(3) / 10) * 10}B of capex for 2026, over three times 2024`, "Capex, $B; 2026 is each company's latest guidance (midpoint). Source: SEC filings, Q3 2026 calls", body);
}

/* 2. NVIDIA datacenter revenue -------------------------------------------- */
{
  // Data Center segment revenue, $B, by fiscal quarter. Source: NVIDIA quarterly results releases.
  const q = [["Q1 FY25", 22.6], ["Q2", 26.3], ["Q3", 30.8], ["Q4", 35.6], ["Q1 FY26", 39.1], ["Q2", 41.1], ["Q3", 51.2], ["Q4", 62.3], ["Q1 FY27", 75.2], ["Q2", 89.0], ["Q3", 107.6]];
  const top = 70, bot = 290, L = 40, R = 0, ymax = 120;
  const y = (v) => bot - ((bot - top) * v) / ymax;
  const band = (W - L - R) / q.length, bw = band * 0.62;
  const body = [];
  for (const t of [0, 20, 40, 60, 80, 100, 120]) {
    body.push(line(L, y(t), W - R, y(t), t === 0 ? C.ink : C.rule));
    body.push(text(L - 8, y(t) + 4, String(t), { anchor: "end" }));
  }
  q.forEach(([lab, v], i) => {
    const cx = L + band * i + band / 2;
    body.push(rect(cx - bw / 2, y(v), bw, bot - y(v), i === q.length - 1 ? C.accent : C.g2));
    if (i === 0 || i === q.length - 1 || i === 7) body.push(text(cx, y(v) - 6, "$" + v.toFixed(1), { anchor: "middle", fill: C.ink }));
    body.push(text(cx, bot + 18, lab, { anchor: "middle" }));
  });
  body.push(text(L + band * 0.5 - bw / 2, bot + 36, "Quarter ending Apr 2024", {}));
  body.push(text(W, bot + 36, "Quarter ending Oct 2026", { anchor: "end" }));
  svg("nvidia-datacenter.svg", 336, "NVIDIA’s datacenter revenue grew almost fivefold in ten quarters", "Data Center revenue a quarter, $B; fiscal years end in late January. Source: NVIDIA results releases", body);
}

/* 3. Forecast revisions ---------------------------------------------------- */
{
  // Left: Grid Strategies, National Load Growth Report (Nov 2025): five-year US peak growth in utility filings.
  // Right: BNEF US datacenter capacity forecast for 2035 (Apr 2025 implied, Dec 2025, Jul 2026).
  const A = [["2022", 24], ["2023", 38], ["2024", 64], ["2025", 166]];
  const B = [["Apr 2025", 78], ["Dec 2025", 106], ["Jul 2026", 194]];
  const top = 92, bot = 290, ymax = 200;
  const y = (v) => bot - ((bot - top) * v) / ymax;
  const body = [];
  const panels = [
    { x0: 40, x1: 360, data: A, head: "Utilities’ five-year US peak growth, by filing year" },
    { x0: 440, x1: 760, data: B, head: "BNEF: US datacenter GW in 2035, by forecast date" },
  ];
  for (const p of panels) {
    body.push(text(p.x0 - 40 + (p.x0 === 40 ? 0 : 40), 72, p.head, { sans: true, size: 13, bold: true }));
    for (const t of [0, 50, 100, 150, 200]) {
      body.push(line(p.x0, y(t), p.x1, y(t), t === 0 ? C.ink : C.rule));
      body.push(text(p.x0 - 8, y(t) + 4, String(t), { anchor: "end" }));
    }
    const band = (p.x1 - p.x0) / p.data.length, bw = Math.min(56, band * 0.6);
    p.data.forEach(([lab, v], i) => {
      const cx = p.x0 + band * i + band / 2;
      const last = i === p.data.length - 1;
      body.push(rect(cx - bw / 2, y(v), bw, bot - y(v), last ? C.accent : C.g2));
      body.push(text(cx, y(v) - 6, v + " GW", { anchor: "middle", fill: C.ink }));
      body.push(text(cx, bot + 18, lab, { anchor: "middle" }));
    });
  }
  body.push(...note(334, "Grid Strategies calls the datacenter part of the 2025 utility total “likely overstated by roughly 25 GW”."));
  svg("forecast-revisions.svg", 346, "Each new forecast of US load is far above the last", "GW. Left: Grid Strategies (Nov 2025), from utility filings. Right: BloombergNEF (2025–2026)", body);
}

/* 4. What a gigawatt costs -------------------------------------------------- */
{
  // Epoch AI (May 2026), GB200 NVL72, $B per GW of IT capacity. Estimates: Bernstein (Nov 2025, Oct 2026),
  // JPMorgan implied ($7T / 151 GW, Nov 2026), Morgan Stanley (Jul 2026), NVIDIA ($50–60B, Aug 2025–Oct 2026).
  const parts = [["Servers", 21.2, C.accent], ["Network", 4.9, C.ink], ["Facility, power and cooling", 11.4, C.g2], ["Land, utility works", 0.33, C.g3]];
  const est = [
    ["Bernstein, GB200 (Nov 2025)", 35, 35],
    ["Epoch AI, GB200 (May 2026)", 37.9, 37.9],
    ["Bernstein, Vera Rubin (Oct 2026)", 39.5, 39.5],
    ["JPMorgan, implied (Nov 2026)", 46, 46],
    ["Morgan Stanley, Rubin era (Jul 2026)", 49, 49],
    ["NVIDIA (Aug 2025–Oct 2026)", 50, 60],
  ];
  const L = 250, R = 80, xmax = 60;
  const x = (v) => L + ((W - L - R) * v) / xmax;
  const body = [];
  const gridTop = 64, gridBot = 360;
  for (const t of [0, 10, 20, 30, 40, 50, 60]) {
    body.push(line(x(t), gridTop, x(t), gridBot, t === 0 ? C.ink : C.rule));
    body.push(text(x(t), gridBot + 16, "$" + t + "B", { anchor: "middle" }));
  }
  body.push(text(0, 92, "Epoch AI breakdown", { sans: true, bold: true }));
  let acc = 0;
  for (const [, v, col] of parts) { body.push(rect(x(acc), 76, x(acc + v) - x(acc), 26, col)); acc += v; }
  body.push(text(x(acc) + 8, 93, "$37.9B", { fill: C.ink }));
  body.push(...legend(L, 126, parts.slice(0, 3).map(([lab, v, col]) => ({ label: `${lab} $${v}B`, color: col }))));
  est.forEach(([lab, lo, hi], i) => {
    const yy = 178 + i * 30;
    body.push(text(0, yy + 4, lab, { sans: true }));
    if (hi > lo) {
      body.push(line(x(lo), yy, x(hi), yy, C.accent, 6));
      body.push(text(x(hi) + 10, yy + 4, `$${lo}–${hi}B`, { fill: C.ink }));
    } else {
      body.push(circle(x(lo), yy, 5, i === 1 ? C.accent : C.g1));
      body.push(text(x(lo) + 10, yy + 4, `$${lo}B`, { fill: C.ink }));
    }
  });
  svg("cost-of-a-gigawatt.svg", 382, "A gigawatt of AI capacity costs $35–60B, and the chips are most of it", "$B per GW of IT capacity. Top: Epoch AI's breakdown of a GB200 NVL72 build. Below: other estimates", body);
}

/* 5. Water in context ------------------------------------------------------- */
{
  // US consumption, billion litres a year. Mgal/day × 365 × 3.785 / 1000 = GL/yr.
  const gl = (mgd) => (mgd * 365 * 3.785) / 1000;
  const rows = [
    ["Datacenters, onsite (2023)", 66, C.accent, "LBNL"],
    ["Datacenters, at their power plants (2023)", 800, C.accent, "LBNL, incl. hydro reservoirs"],
    ["Golf courses, water applied (2024)", 531 * 3.785, C.g2, "GCSAA"],
    ["Thermoelectric power plants (2020)", gl(2359), C.g2, "USGS"],
    ["Public water supply, consumed (2010–20)", gl(4219), C.g2, "USGS"],
    ["Crop irrigation, consumed (2010–20)", gl(75698), C.g2, "USGS"],
  ];
  const L = 290, R = 120, lo = 1, hi = 6; // log10 range 10 GL .. 1,000,000 GL
  const x = (v) => L + ((W - L - R) * (Math.log10(v) - lo)) / (hi - lo);
  const body = [];
  const top = 66, rowH = 38;
  const bot = top + rows.length * rowH;
  for (let e = lo; e <= hi; e++) {
    body.push(line(x(10 ** e), top - 4, x(10 ** e), bot, e === lo ? C.ink : C.rule));
    body.push(text(x(10 ** e), bot + 16, (10 ** e).toLocaleString("en-US"), { anchor: "middle" }));
  }
  rows.forEach(([lab, v, col, src], i) => {
    const yy = top + i * rowH + 8;
    body.push(text(0, yy + 14, lab, { sans: true }));
    body.push(rect(x(10 ** lo), yy, x(v) - x(10 ** lo), 20, col));
    body.push(text(x(v) + 8, yy + 14, `${Math.round(v).toLocaleString("en-US")} GL`, { fill: C.ink }));
    body.push(text(x(v) + 8, yy + 27, src, { size: 10 }));
  });
  body.push(...note(bot + 44, "Golf counts all water applied, part of it recycled. The power-plant figure counts evaporation from hydro reservoirs."));
  svg("water-in-context.svg", bot + 56, "Onsite datacenter water is about 3% of golf’s and 0.06% of crop irrigation’s", "US water consumed a year, billion litres (GL), log scale. Sources: LBNL (Dec 2024), USGS, GCSAA", body);
}

/* 6. The three limits (model, base case) ----------------------------------- */
{
  const r = M.project({ scenario: "base" });
  const rows = r.rows;
  const top = 92, bot = 300, L = 40, R = 150, ymax = 50;
  const y = (v) => bot - ((bot - top) * v) / ymax;
  const band = (W - L - R) / rows.length, bw = band * 0.42;
  const cx = (i) => L + band * i + band / 2;
  const body = [...legend(L, 70, [
    { label: "Added", color: C.g3 },
    { label: "Money", color: C.ink, line: true },
    { label: "Power", color: C.accent, line: true },
    { label: "Chips", color: C.g1, line: true, dash: "5 4" },
  ])];
  for (const t of [0, 10, 20, 30, 40, 50]) {
    body.push(line(L, y(t), W - R, y(t), t === 0 ? C.ink : C.rule));
    body.push(text(L - 8, y(t) + 4, String(t), { anchor: "end" }));
  }
  rows.forEach((row, i) => {
    body.push(rect(cx(i) - bw / 2, y(row.addedGW), bw, bot - y(row.addedGW), C.g3));
    body.push(text(cx(i), bot + 18, String(row.year), { anchor: "middle" }));
    body.push(text(cx(i), bot + 34, "binds: " + row.binding, { anchor: "middle", size: 10 }));
  });
  const series = [["moneyGW", C.ink, null, "Money"], ["powerGW", C.accent, null, "Power"], ["chipGW", C.g1, "5 4", "Chips"]];
  for (const [k, col, dash, lab] of series) {
    const pts = rows.map((row, i) => [cx(i), y(row[k])]);
    body.push(poly(pts, col, 2, dash));
    pts.forEach((p) => body.push(circle(p[0], p[1], 3, col)));
    const lastV = rows[rows.length - 1][k];
    body.push(text(cx(rows.length - 1) + 30, y(lastV) + 4, `${lab} ${lastV.toFixed(1)}`, { fill: col === C.g1 ? C.muted : col }));
  }
  const slack = rows.slice(0, 2).map((row) => Math.min(row.powerGW, row.chipGW) / row.moneyGW - 1);
  const sl = Math.round(Math.max(...slack) * 100);
  body.push(...note(352, `Cumulative 2026–30: ${r.totals.addedGW.toFixed(0)} GW added for $${(r.totals.capexB / 1000).toFixed(2)}T of capex. In the bull case power binds every year; in the bear case money binds with wide slack.`));
  svg("three-limits.svg", 380, `In the base case the money binds every year, within ${sl}% of power in 2026–27`, "Global AI IT capacity added a year, GW, base case, and the three ceilings. Source: my model", body);
}

/* 7. Electricity, three scenarios vs IEA ------------------------------------ */
{
  const top = 70, bot = 290, L = 46, R = 150, ymax = 1600;
  const yrs = [2025, ...M.YEARS];
  const x = (yr) => L + ((W - L - R) * (yr - 2025)) / 5;
  const y = (v) => bot - ((bot - top) * v) / ymax;
  const body = [];
  for (const t of [0, 400, 800, 1200, 1600]) {
    body.push(line(L, y(t), W - R, y(t), t === 0 ? C.ink : C.rule));
    body.push(text(L - 8, y(t) + 4, t.toLocaleString("en-US"), { anchor: "end" }));
  }
  yrs.forEach((yr) => body.push(text(x(yr), bot + 18, String(yr), { anchor: "middle" })));
  const sc = [["bull", C.g2, "Bull"], ["base", C.accent, "Base"], ["bear", C.ink, "Bear"]];
  for (const [k, col, lab] of sc) {
    const r = M.project({ scenario: k });
    const pts = [[x(2025), y(r.start.twh)], ...r.rows.map((row) => [x(row.year), y(row.twh)])];
    body.push(poly(pts, col, 2));
    const last = r.rows[r.rows.length - 1].twh;
    body.push(text(x(2030) + 12, y(last) + 4, `${lab} ${Math.round(last).toLocaleString("en-US")}`, { fill: col }));
  }
  // IEA points
  body.push(circle(x(2025), y(485), 5, C.ink));
  body.push(text(x(2025) + 10, y(485) + 22, "IEA 2025: 485", { fill: C.ink }));
  body.push(rect(x(2030) - 6, y(950) - 6, 12, 12, "#f7f5e9"));
  body.push(`<rect x="${f1(x(2030) - 5)}" y="${f1(y(950) - 5)}" width="10" height="10" fill="none" stroke="${C.ink}" stroke-width="2"/>`);
  body.push(text(x(2030) + 12, y(950) + 4, "IEA base 950", { fill: C.ink }));
  const base = M.project({ scenario: "base" }).rows.at(-1).twh;
  const bear = M.project({ scenario: "bear" }).rows.at(-1).twh;
  const bull = M.project({ scenario: "bull" }).rows.at(-1).twh;
  svg("electricity-2030.svg", 316, `Spending plans imply ${(Math.round(bear / 10) * 10).toLocaleString("en-US")}–${(Math.round(bull / 10) * 10).toLocaleString("en-US")} TWh in 2030, above the IEA’s 950 TWh base case`, `All datacenters worldwide, TWh a year; base case ${Math.round(base).toLocaleString("en-US")}. Source: my model; IEA (Apr 2026)`, body);
}
