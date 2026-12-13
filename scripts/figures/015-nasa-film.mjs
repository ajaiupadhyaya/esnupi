// Figures and numbers for BASIS No. 015 (the film cameras and film stocks NASA flew, 1962–2003).
// Run: node scripts/figures/015-nasa-film.mjs        writes SVGs into public/basis/nasa-film/
//      node scripts/figures/015-nasa-film.mjs --print  also prints every derived number used in the issue
//
// Inputs are copied from primary documents (cited beside each value). Everything else is arithmetic on
// them, so the text and figures cannot drift apart. Photographs in the same folder are NASA frames
// (US government works) and Smithsonian NASM Open Access (CC0) object photos, resized, not retouched.
import { writeFileSync, mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

/* ---------- Inputs ---------------------------------------------------------------------------- */
// Frame sizes on the film, millimetres (width along the film × height across it).
export const FORMATS = [
  { k: "35 mm", note: "Glenn's Ansco; Nikons", w: 36, h: 24, src: "standard 35 mm frame" },
  { k: "Hasselblad 70 mm", note: "Gemini, Apollo, Shuttle", w: 55, h: 55, src: "NASA EOL camera table: HB 55mm x 55mm" },
  { k: "Linhof 4×5", note: "Shuttle", w: 105, h: 120, src: "NASA EOL camera table: LH 105mm x 120mm" },
  { k: "Skylab S190B", note: "5-inch film", w: 115, h: 115, src: "NASA EOL camera table: S190B 115mm x 115mm" },
  { k: "Lunar Orbiter", note: "both exposures, 70 mm film", w: 298, h: 70, src: "NASA CR-847: 'A complete dual-exposure frame -- 298 mm'" },
  { k: "Large Format Camera", note: "Shuttle 41-G", w: 457, h: 229, src: "NTRS 19810012336: '9 by 18 inch format'" },
];
export const PAN = { k: "Apollo panoramic camera", note: "SIM bay, Apollo 15–17, 5-inch film", w: 1148, h: 114, src: "Apollo 17 PSR: 11.4 x 114.8 cm frames" };

// Film speeds (ASA / aerial exposure index). Speed only where a NASA or Kodak source states it.
export const SPEEDS = [
  { film: "SO-243 aerial", use: "Lunar Orbiter", asa: 1.6, src: "NASA CR-847: 'A.S.A. exposure index of 1.6'" },
  { film: "3414 aerial", use: "Apollo pan camera", asa: 6, src: "Apollo 15 PSR: type 3414, AEI 6" },
  { film: "Color Negative 5250", use: "Glenn, Carpenter", asa: 50, src: "SP-45 (stock no. 5250); Kodak chronology: EI 50 tungsten" },
  { film: "SO-217 Ektachrome MS", use: "Gemini III–X", asa: 64, src: "NASA TN (Lowman, GT-4): 'ASA 64 rating'" },
  { film: "SO-368 Ektachrome MS", use: "Gemini XI on, Apollo", asa: 64, src: "NSSDC 70-06; Apollo 15, 17 PSRs" },
  { film: "3401 Plus-X aerial", use: "Apollo 15, 17 surface", asa: 64, src: "Apollo 17 PSR: AEI 64" },
  { film: "3400 Panatomic-X", use: "Apollo 11; mapping camera", asa: 80, src: "NSSDC 70-06: ASA 80" },
  { film: "Super Anscochrome", use: "Schirra, MA-8", asa: 160, src: "SP-45: 'Super Anscochrome color ASA no. 160'" },
  { film: "SO-168 Ektachrome EF", use: "Apollo cabin and surface", asa: 160, src: "NSSDC 70-06: 'ASA 160 ... CIN exposed and developed at ASA 1000'" },
  { film: "SO-267 Plus-XX", use: "Apollo 14 surface", asa: 278, src: "Apollo 14 PSR, table 1-II" },
  { film: "2475", use: "Gemini VI-A, VII", asa: 1200, src: "SP-138 table 18-I: ASA 1200" },
  { film: "2485", use: "Apollo 15–17 Nikon", asa: 6000, src: "Apollo 15, 17 PSRs: ASA 6000 (Kitmacher 2006 says 16,000)" },
  { film: "SO-166", use: "Gemini XI, XII", asa: 6000, src: "SP-138 table 18-I: ASA 6000" },
];
export const REFERENCE_STOCK = { film: "Kodak Gold 200", use: "consumer film, for scale", asa: 200 };

// 70 mm Hasselblad frames per Apollo mission, LPI Apollo Image Atlas 70 mm catalogue.
export const APOLLO_FRAMES = { 7: 531, 8: 865, 9: 1373, 10: 1436, 11: 1408, 12: 2119, 13: 610, 14: 1338, 15: 2640, 16: 2801, 17: 3581 };
export const LANDINGS = new Set([11, 12, 14, 15, 16, 17]);

// Lunar Orbiter (NASA CR-847 and NSSDCA)
export const LO = {
  framelets: 117, // "A complete dual-exposure frame -- 298 mm -- requires 117 such framelets"
  stepMM: 2.54, // film advanced "2.54 mm" per framelet
  frameMM: 298,
  lines: 16359, // "a raster of 16,359 lines ... across 57 mm"
  scanWidthMM: 57,
  framesPerSubframe: 14, // "Fourteen framelets are reassembled to produce one 9- by 14-inch subframe"
  hr: 2180, mr: 882, // "Altogether the Orbiters returned 2180 high resolution and 882 medium resolution frames"
  perMission: { 1: [42, 187], 2: [609, 208], 3: [477, 149], 4: [419, 127], 5: [633, 211] }, // NSSDC loinfo.txt (HR, MR)
};

// Gemini and Mercury (SP-138, SP-45, EOL)
export const GEMINI = {
  eolEarthLooking: { III: 219, IV: 219, V: 250, "VI-A": 192, VII: 429, VIII: 19, "IX-A": 362, X: 371, XI: 238, XII: 415 },
  sp129GeminiIII: 25, // "A total of 25 pictures"
  eolTotal: 2520,
  sp138Total: 2400, // "Over 2400 photographs were secured"
  magazineFrames: 65, // Cine Mechanics magazine: "65 frames instead of the conventional 12"
  magazineFramesXII: 160,
};

// Apollo SIM bay film (Apollo 17 PSR; Apollo 15 PSR)
export const SIM = { panFilmM17: 1975, panFilmM15: 1981.2, mapFilmM17: 467, stellarFilmM17: 157 };

// Skylab (SP-400 ch. 9; TM X-64951; MSC-05546)
export const SKYLAB = { earthPhotos: 40286, solarObservations: 182842, s190aFrames: 35000, vaultLb: 2250, filmTypes: 22 };

// Shuttle LFC (JSC OCPS report)
export const LFC = { rollWidthIn: 9.5, rollLengthFt: 4000, rollFrames: 2500, framesTaken: 2247, operations: 79 };

// Dates bounding the film era
export const ERA = { first: "1962-02-20", lastFilmMission: "2003-02-01", firstDigital: "1991-09-12" }; // MA-6; STS-107; STS-48 launch

/* ---------- Derived numbers -------------------------------------------------------------------- */
const years = (a, b) => (Date.parse(b) - Date.parse(a)) / (365.25 * 864e5);
export function derive() {
  const D = {};
  D.filmYears = years(ERA.first, ERA.lastFilmMission); // ~41
  D.filmOnlyYears = years(ERA.first, ERA.firstDigital); // ~29.6 years before any digital camera flew
  D.overlapYears = years(ERA.firstDigital, ERA.lastFilmMission); // ~11.4 years of both
  D.apolloFramesTotal = Object.values(APOLLO_FRAMES).reduce((a, b) => a + b, 0);
  D.apolloLandingFrames = Object.entries(APOLLO_FRAMES).filter(([m]) => LANDINGS.has(+m)).reduce((a, [, v]) => a + v, 0);
  D.apollo17vs11 = APOLLO_FRAMES[17] / APOLLO_FRAMES[11];
  D.loFramesTotal = LO.hr + LO.mr;
  D.loPerMissionCheck = Object.values(LO.perMission).reduce((a, [h, m]) => [a[0] + h, a[1] + m], [0, 0]);
  D.loFrameFromFramelets = LO.framelets * LO.stepMM; // ~297.2 mm vs 298 stated
  D.loLinesPerMM = LO.lines / LO.scanWidthMM; // ~287 lines per mm across the film
  D.geminiEolSum = Object.values(GEMINI.eolEarthLooking).reduce((a, b) => a + b, 0);
  D.geminiEolSumFixed = D.geminiEolSum - GEMINI.eolEarthLooking.III + GEMINI.sp129GeminiIII; // = 2520 if III is a copy error
  D.panAreaVsHasselblad = (PAN.w * PAN.h) / (55 * 55);
  D.panAreaVs35 = (PAN.w * PAN.h) / (36 * 24);
  D.lfcAreaVsHasselblad = (457 * 229) / (55 * 55);
  D.panFilmKm = SIM.panFilmM17 / 1000;
  D.lfcRollM = LFC.rollLengthFt * 0.3048;
  D.lfcUsedShare = LFC.framesTaken / LFC.rollFrames;
  D.speedRange = 6000 / 1.6; // fastest ÷ slowest film flown, 3750x
  D.speedStops = Math.log2(D.speedRange);
  D.so243VsGold = REFERENCE_STOCK.asa / 1.6; // Gold 200 is 125x faster than Lunar Orbiter film
  D.so243StopsSlower = Math.log2(D.so243VsGold);
  return D;
}

/* ---------- SVG helpers (house style, as in 013 and 014) ------------------------------------- */
const OUT = path.join(path.dirname(fileURLToPath(import.meta.url)), "../../public/basis/nasa-film");
const SANS = "'Helvetica Neue', Helvetica, Arial, sans-serif";
const MONO = "ui-monospace, Menlo, Monaco, 'Liberation Mono', monospace";
const C = { ink: "#000", muted: "#6b6b6b", rule: "#e2e2e2", accent: "#004225", g2: "#8a8a8a", g3: "#c4c4c4", g4: "#e9e9e9" };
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
const rect = (x, y, w, h, fill, stroke) =>
  `<rect x="${f1(x)}" y="${f1(y)}" width="${f1(Math.max(0, w))}" height="${f1(Math.max(0, h))}" fill="${fill}"${stroke ? ` stroke="${stroke}" stroke-width="1"` : ""}/>`;
const circle = (cx, cy, r, fill, stroke) => `<circle cx="${f1(cx)}" cy="${f1(cy)}" r="${r}" fill="${fill}"${stroke ? ` stroke="${stroke}" stroke-width="1.6"` : ""}/>`;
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

function render(D) {
  mkdirSync(OUT, { recursive: true });

  /* 1. Frame sizes to scale ------------------------------------------------------------------ */
  {
    const s = 720 / PAN.w; // px per mm
    const body = [];
    // The panoramic frame across the top
    const py = 82;
    body.push(rect(0, py, PAN.w * s, PAN.h * s, C.accent));
    body.push(text(0, py + PAN.h * s + 16, `${PAN.k}: ${PAN.w / 10} × ${PAN.h / 10} cm`, { sans: true, size: 12, bold: true }));
    body.push(text(0, py + PAN.h * s + 31, PAN.note, { size: 11 }));
    // The others in a row, bottoms aligned
    const base = 330;
    let x = 0;
    for (const f of FORMATS) {
      const w = f.w * s, h = f.h * s;
      body.push(rect(x, base - h, w, h, f.k === "Hasselblad 70 mm" ? C.ink : C.g3));
      const lx = x;
      body.push(text(lx, base + 16, f.k, { sans: true, size: 11.5, bold: f.k === "Hasselblad 70 mm" }));
      body.push(text(lx, base + 30, `${f.w}×${f.h}`, { size: 10.5 }));
      x += Math.max(w, f.k.length * 6.4) + 14;
    }
    body.push(...note(382, "All frames drawn at the same scale (1 mm = 0.63 px here). Widths run along the film. The Lunar Orbiter frame is the length of film one dual exposure used; the Large Format Camera's is its 9 × 18 inch format. Sources: NASA EOL camera table; NASA CR-847; Apollo 17 Preliminary Science Report; NTRS 19810012336."));
    svg("formats.svg", 420, "The frame sizes NASA flew, to scale", "One frame of each format, millimetres; the Hasselblad in black",
      `Frame sizes to scale: 35 mm is 36 by 24 mm, the Hasselblad 55 mm square, the Linhof 105 by 120, Skylab's S190B 115 square, a Lunar Orbiter dual exposure 298 mm of 70 mm film, the Large Format Camera 457 by 229, and the Apollo panoramic camera frame 114.8 by 11.4 cm, ${D.panAreaVsHasselblad.toFixed(0)} times the Hasselblad's area`, body);
  }

  /* 2. Film speeds on a log scale ------------------------------------------------------------- */
  {
    const x0 = 250, x1 = 740, top = 76, row = 21;
    const rows = [...SPEEDS, REFERENCE_STOCK].sort((a, b) => a.asa - b.asa);
    const lx = (v) => x0 + (Math.log10(v) / 4) * (x1 - x0); // 1 to 10,000
    const yBot = top + rows.length * row;
    const body = [];
    for (const v of [1, 10, 100, 1000, 10000]) {
      body.push(line(lx(v), top - 8, lx(v), yBot - 6, C.rule));
      body.push(text(lx(v), yBot + 10, v.toLocaleString("en-US"), { anchor: "middle" }));
    }
    rows.forEach((r, i) => {
      const y = top + i * row + 4;
      const ref = r === REFERENCE_STOCK;
      body.push(text(0, y + 4, r.film, { sans: true, size: 12, bold: !ref, fill: ref ? C.g2 : C.ink }));
      body.push(text(150, y + 4, r.use, { size: 10.5, fill: ref ? C.g2 : C.muted }));
      body.push(line(x0, y, lx(r.asa), y, ref ? C.g4 : C.g4, 1));
      body.push(ref ? circle(lx(r.asa), y, 4.5, "#f7f5e9", C.g2) : circle(lx(r.asa), y, 4.5, C.accent));
      body.push(text(lx(r.asa) + 9, y + 4, String(r.asa), { size: 10.5, fill: ref ? C.g2 : C.ink }));
    });
    body.push(text(x0, yBot + 26, "ASA / aerial exposure index, log scale", { size: 11 }));
    body.push(...note(yBot + 50, `The fastest film flown was ${D.speedRange.toLocaleString("en-US")} times (about ${D.speedStops.toFixed(0)} stops) faster than the slowest. SO-168 was also pushed to 1000 for 16 mm cabin film on Apollo 11. Sources: NASA SP-45, SP-138, CR-847, NSSDC 70-06, Apollo 14, 15 and 17 Preliminary Science Reports, Kodak.`));
    svg("film-speed.svg", yBot + 86, "From ASA 1.6 to 6000", "Rated speed of the film stocks named in NASA mission documents, with a consumer stock for scale",
      "Film speeds on a log scale: Lunar Orbiter's SO-243 at ASA 1.6, the pan camera's 3414 at 6, the Ektachrome MS stocks SO-217 and SO-368 at 64, SO-168 at 160, Kodak Gold 200 for scale, and the high-speed 2485 and SO-166 at 6000", body);
  }

  /* 3. Hasselblad frames per Apollo mission ---------------------------------------------------- */
  {
    const x0 = 60, x1 = 740, yTop = 70, yBot = 300, max = 4000;
    const ms = Object.keys(APOLLO_FRAMES).map(Number);
    const bw = (x1 - x0) / ms.length;
    const sy = (v) => yBot - (v / max) * (yBot - yTop);
    const body = [];
    for (let v = 0; v <= max; v += 1000) {
      body.push(line(x0, sy(v), x1, sy(v)));
      body.push(text(x0 - 8, sy(v) + 4, v.toLocaleString("en-US"), { anchor: "end" }));
    }
    ms.forEach((m, i) => {
      const v = APOLLO_FRAMES[m], x = x0 + i * bw + 8;
      body.push(rect(x, sy(v), bw - 16, yBot - sy(v), LANDINGS.has(m) ? C.accent : C.g3));
      body.push(text(x + (bw - 16) / 2, sy(v) - 6, v.toLocaleString("en-US"), { anchor: "middle", size: 10.5, fill: C.ink }));
      body.push(text(x + (bw - 16) / 2, yBot + 17, String(m), { anchor: "middle" }));
    });
    body.push(text(x0, yBot + 34, "Apollo mission", { size: 11 }));
    const ly = yBot + 58;
    body.push(rect(0, ly - 9, 10, 10, C.accent), text(16, ly, "landed on the Moon", { size: 11 }));
    body.push(rect(170, ly - 9, 10, 10, C.g3), text(186, ly, "orbit only, or aborted (13)", { size: 11 }));
    body.push(...note(ly + 26, `${D.apolloFramesTotal.toLocaleString("en-US")} frames in all, ${D.apolloLandingFrames.toLocaleString("en-US")} of them on the six landing missions. Apollo 17 shot ${D.apollo17vs11.toFixed(1)} times as many as Apollo 11. Excludes the 16 mm, 35 mm, close-up stereo and SIM bay cameras. Source: LPI Apollo Image Atlas, 70 mm catalogue.`));
    svg("apollo-frames.svg", ly + 60, "The last three landings shot the most film", "70 mm Hasselblad frames per Apollo mission",
      `Hasselblad frames per Apollo mission rose from 1,408 on Apollo 11 to 3,581 on Apollo 17; ${D.apolloFramesTotal} in all`, body);
  }
}

const D = derive();
render(D);
if (process.argv.includes("--print")) {
  for (const [k, v] of Object.entries(D)) console.log(k.padEnd(24), typeof v === "number" ? +v.toFixed(3) : JSON.stringify(v));
}
