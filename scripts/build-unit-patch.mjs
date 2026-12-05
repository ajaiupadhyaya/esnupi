// Draws the home page's unit patch: "Volatility Intelligence Unit", an
// embroidered-patch parody in the manner of agency unit patches. Writes
// src/assets/unit-patch.svg. Run: node scripts/build-unit-patch.mjs
//
// The hound, cloak, scythe and hourglass are hand-drawn paths. Repetitive
// thread work comes from code: the overlock border, the Monte Carlo paths
// (Brownian bridges, seeded) and the binomial bead stack in the hourglass.

import { writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const OUT = fileURLToPath(new URL("../src/assets/unit-patch.svg", import.meta.url));

const C = 320; // centre
const R_EDGE = 306; // outside of the overlock border
const R_BAND_OUT = 290;
const R_BAND_IN = 204;
const R_SCENE = 200;

const THREAD = {
  merrow: "#160bff",
  merrowLight: "#5a52ff",
  band: "#f2c230",
  letter: "#160bff",
  ink: "#0b0820",
  navy: "#0e0f4d",
  cloak: "#14121c",
  fold: "#3d3a52",
  tan: "#c98a4b",
  tanDark: "#9a5f2c",
  ear: "#5a2f17",
  cream: "#f4efe2",
  silver: "#cfd4de",
  gold: "#f6c445",
  staff: "#7a4a22",
};

// ── helpers ────────────────────────────────────────────────────────────────
const f = (n) => Math.round(n * 10) / 10;
const pt = (r, deg) => [C + r * Math.cos((deg * Math.PI) / 180), C + r * Math.sin((deg * Math.PI) / 180)];

function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const rand = mulberry32(2027);
const gauss = () => {
  const u = Math.max(rand(), 1e-9);
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * rand());
};

/** An arc path from deg a to deg b at radius r (sweep 1 = clockwise on screen). */
function arc(r, a, b, sweep) {
  const [x1, y1] = pt(r, a);
  const [x2, y2] = pt(r, b);
  const large = Math.abs(b - a) > 180 ? 1 : 0;
  return `M${f(x1)} ${f(y1)}A${r} ${r} 0 ${large} ${sweep} ${f(x2)} ${f(y2)}`;
}

/** A filled region plus its satin-stitch overlay. */
const region = (d, fill, stitch = "satA", extra = "") =>
  `<path d="${d}" fill="${fill}" ${extra}/><path d="${d}" fill="url(#${stitch})"/>`;

function star(cx, cy, r, points = 5, inner = 0.45) {
  let d = "";
  for (let i = 0; i < points * 2; i++) {
    const rr = i % 2 ? r * inner : r;
    const a = -Math.PI / 2 + (i * Math.PI) / points;
    d += `${i ? "L" : "M"}${f(cx + rr * Math.cos(a))} ${f(cy + rr * Math.sin(a))}`;
  }
  return d + "Z";
}

// ── defs: stitch textures, grain, depth ───────────────────────────────────
const satin = (id, angle, gap = 3.2) => `
  <pattern id="${id}" width="${gap}" height="${gap}" patternUnits="userSpaceOnUse" patternTransform="rotate(${angle})">
    <line x1="0" y1="0" x2="0" y2="${gap}" stroke="#000" stroke-opacity=".26" stroke-width="1"/>
    <line x1="${gap / 2}" y1="0" x2="${gap / 2}" y2="${gap}" stroke="#fff" stroke-opacity=".16" stroke-width=".8"/>
  </pattern>`;

const defs = `
<defs>
  ${satin("satA", 38)}
  ${satin("satB", -42)}
  ${satin("satH", 90, 3)}
  ${satin("satV", 0, 2.6)}
  <filter id="grain" x="-5%" y="-5%" width="110%" height="110%">
    <feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="2" seed="7" result="n"/>
    <feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .5 0" result="a"/>
    <feComposite in="a" in2="SourceGraphic" operator="in" result="g"/>
    <feBlend in="SourceGraphic" in2="g" mode="multiply" result="t"/>
    <feDropShadow in="t" dx="0" dy="3" stdDeviation="3.5" flood-color="#000" flood-opacity=".28"/>
  </filter>
  <filter id="puff" x="-10%" y="-10%" width="120%" height="120%">
    <feDropShadow dx="0" dy="1.6" stdDeviation="1" flood-color="#000" flood-opacity=".45"/>
  </filter>
  <clipPath id="scene"><circle cx="${C}" cy="${C}" r="${R_SCENE}"/></clipPath>
  <path id="topText" d="${arc(233, 168, 372, 1)}"/>
  <path id="botText" d="${arc(262, 157, 23, 0)}"/>
</defs>`;

// ── overlock (merrowed) border ────────────────────────────────────────────
function merrow() {
  let s = `<circle cx="${C}" cy="${C}" r="${(R_EDGE + R_BAND_OUT) / 2}" fill="none" stroke="${THREAD.merrow}" stroke-width="${R_EDGE - R_BAND_OUT + 2}"/>`;
  const n = 420;
  let d = "";
  for (let i = 0; i < n; i++) {
    const a = (i / n) * 360;
    const [x1, y1] = pt(R_BAND_OUT - 1, a);
    const [x2, y2] = pt(R_EDGE + 0.5, a + 1.1); // the wrap leans, as overlock does
    d += `M${f(x1)} ${f(y1)}L${f(x2)} ${f(y2)}`;
  }
  s += `<path d="${d}" stroke="${THREAD.merrowLight}" stroke-width="1.1" stroke-opacity=".75"/>`;
  s += `<circle cx="${C}" cy="${C}" r="${R_EDGE}" fill="none" stroke="#0a0570" stroke-width="1.4"/>`;
  return s;
}

// ── text band ─────────────────────────────────────────────────────────────
function band() {
  const ring = `M${C - R_BAND_OUT} ${C}a${R_BAND_OUT} ${R_BAND_OUT} 0 1 0 ${R_BAND_OUT * 2} 0a${R_BAND_OUT} ${R_BAND_OUT} 0 1 0 ${-R_BAND_OUT * 2} 0Z
    M${C - R_BAND_IN} ${C}a${R_BAND_IN} ${R_BAND_IN} 0 1 1 ${R_BAND_IN * 2} 0a${R_BAND_IN} ${R_BAND_IN} 0 1 1 ${-R_BAND_IN * 2} 0Z`;
  const letters = (href, text, size, len) => `
    <text font-family="'Arial Black','Helvetica Neue',Helvetica,Arial,sans-serif" font-weight="900" font-size="${size}"
      fill="${THREAD.letter}" stroke="#0a0570" stroke-width="1.6" paint-order="stroke" stroke-linejoin="round" filter="url(#puff)">
      <textPath href="#${href}" startOffset="50%" text-anchor="middle" textLength="${len}" lengthAdjust="spacingAndGlyphs">${text}</textPath>
    </text>`;
  const topLen = Math.round(((2 * Math.PI * 233) * 186) / 360);
  const botLen = Math.round(((2 * Math.PI * 262) * 118) / 360);
  const [s1x, s1y] = pt(247, 165);
  const [s2x, s2y] = pt(247, 15);
  return `
    <path d="${ring}" fill="${THREAD.band}" fill-rule="evenodd"/>
    <path d="${ring}" fill="url(#satB)" fill-rule="evenodd"/>
    ${letters("topText", "VOLATILITY INTELLIGENCE UNIT", 40, topLen)}
    ${letters("botText", "ESNUPI · FINANCIAL ENGINEERING", 31, botLen)}
    <path d="${star(s1x, s1y, 11)}" fill="${THREAD.letter}" stroke="#0a0570" stroke-width="1" filter="url(#puff)"/>
    <path d="${star(s2x, s2y, 11)}" fill="${THREAD.letter}" stroke="#0a0570" stroke-width="1" filter="url(#puff)"/>`;
}

// ── scene: banded sky, stars, histogram skyline ───────────────────────────
function sky() {
  const rows = [
    [0, THREAD.navy],
    [272, "#25207f"],
    [304, "#4a2a9c"],
    [333, "#8b2f9f"],
    [360, "#cf3a7f"],
    [386, "#ef613b"],
    [411, "#f6a234"],
    [436, "#f9d35b"],
  ];
  let s = "";
  rows.forEach(([y, fill], i) => {
    // wavy top edge: rows of fill stitching never meet in a straight line
    let d = `M100 ${y}`;
    if (i > 0) {
      for (let x = 100; x <= 540; x += 10) d += `L${x} ${f(y + 2.2 * Math.sin(x / 13 + i * 1.7))}`;
    } else d += "L540 0";
    d += "L540 540L100 540Z";
    s += region(d, fill, "satH");
  });
  // sparkles and small stars in the night rows
  const sparkle = (x, y, r) =>
    `M${x} ${y - r}Q${x} ${y} ${x + r} ${y}Q${x} ${y} ${x} ${y + r}Q${x} ${y} ${x - r} ${y}Q${x} ${y} ${x} ${y - r}Z`;
  const sparkles = [
    [182, 214, 11],
    [232, 168, 7],
    [372, 156, 6],
    [488, 236, 10],
    [150, 268, 6],
    [470, 300, 5],
  ];
  sparkles.forEach(([x, y, r]) => (s += `<path d="${sparkle(x, y, r)}" fill="#fff" filter="url(#puff)"/>`));
  [
    [206, 250],
    [258, 140],
    [330, 136],
    [412, 186],
    [452, 214],
    [160, 236],
    [500, 268],
    [400, 140],
  ].forEach(([x, y]) => (s += `<path d="${star(x, y, 3.2)}" fill="#fff"/>`));
  return s;
}

function skyline() {
  // A bell-shaped histogram standing in for a crowd on the horizon.
  let s = "";
  for (let x = 112; x < 530; x += 13) {
    const h = 40 + 112 * Math.exp(-(((x + 6 - C) / 110) ** 2));
    const y = 512 - h;
    s += region(`M${x} ${f(y)}h11V540h-11Z`, "#120d33", "satV");
    s += `<rect x="${x}" y="${f(y)}" width="11" height="2.4" fill="${THREAD.gold}"/>`;
  }
  return s;
}

// ── Monte Carlo paths out of the hourglass ────────────────────────────────
function paths() {
  const origin = [207, 340]; // the hourglass neck, after FIGURE
  const colors = ["#3ee6ff", "#ffe94d", "#ff4fd8", "#ff3b3b", "#ffffff", "#7dff7a", "#3ee6ff", "#ffe94d"];
  const ends = [150, 196, 238, 282, 330, 380, 430, 478];
  let s = "";
  ends.forEach((ey, k) => {
    const n = 70;
    const x1 = 540;
    // Brownian bridge from origin to (x1, ey)
    let w = 0;
    const walk = [0];
    for (let i = 1; i <= n; i++) walk.push((w += gauss()));
    const pts = walk.map((wi, i) => {
      const t = i / n;
      const bridge = wi - t * walk[n];
      return [origin[0] + (x1 - origin[0]) * t, origin[1] + (ey - origin[1]) * t + bridge * 4.2];
    });
    const d = pts.map(([x, y], i) => `${i ? "L" : "M"}${f(x)} ${f(y)}`).join("");
    s += `<path d="${d}" fill="none" stroke="${THREAD.ink}" stroke-width="4.6" stroke-linejoin="round" stroke-opacity=".55"/>`;
    s += `<path d="${d}" fill="none" stroke="${colors[k]}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>`;
  });
  return s;
}

// ── the hound ─────────────────────────────────────────────────────────────
// Drawn at full size, then scaled into the scene by FIGURE (below).
const OUTLINE = `stroke="${THREAD.ink}" stroke-width="3" stroke-linejoin="round"`;

function blade() {
  // The scythe's blade is the right half of a bell curve: flat at the staff,
  // the inflection at one sigma, the tail running out to the tip.
  const S = [468, 128];
  const len = 236;
  const sigmas = 3; // the blade runs from the mean out to three sigma
  const at = (u) => {
    const z = sigmas * u;
    const top = S[1] - 36 + 70 * (1 - Math.exp(-(z * z) / 2));
    return [S[0] - len * u, top, top + 1.5 + 40 * (1 - u) ** 1.15];
  };
  const steps = Array.from({ length: 49 }, (_, i) => at(i / 48));
  const d =
    steps.map(([x, y], i) => `${i ? "L" : "M"}${f(x)} ${f(y)}`).join("") +
    steps
      .slice()
      .reverse()
      .map(([x, , y]) => `L${f(x)} ${f(y)}`)
      .join("") +
    "Z";
  const edge = steps
    .slice(0, 44)
    .map(([x, y], i) => `${i ? "L" : "M"}${f(x)} ${f(y + 3)}`)
    .join("");
  // one- and two-sigma ticks along the spine
  const ticks = [1, 2]
    .map((k) => {
      const [x, y, yl] = at(k / sigmas);
      return `M${f(x)} ${f(y + 6)}V${f(Math.min(y + 15, yl - 4))}`;
    })
    .join("");
  return `
    ${region(d, THREAD.silver, "satB", OUTLINE)}
    <path d="${edge}" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/>
    <path d="${ticks}" stroke="#6b7080" stroke-width="1.8" stroke-linecap="round"/>
    <rect x="${S[0] - 9}" y="${S[1] - 34}" width="18" height="16" rx="3" fill="${THREAD.gold}" ${OUTLINE}/>`;
}

function staff() {
  const d = "M270 532L466 112";
  return `
    <path d="${d}" stroke="${THREAD.ink}" stroke-width="14" stroke-linecap="round"/>
    <path d="${d}" stroke="${THREAD.staff}" stroke-width="8.5" stroke-linecap="round"/>
    <path d="M273 524L464 118" stroke="#b07a45" stroke-width="2" stroke-linecap="round" stroke-dasharray="7 5"/>`;
}

function cloak() {
  const body = `M300 262C270 304 250 360 238 420L222 496
    L238 526L252 498L270 532L290 502L312 534L334 504L356 536L378 506L400 534L418 502L440 528L454 496
    C458 420 434 330 404 262Z`;
  const hood = `M290 272C280 238 288 200 318 182C342 168 372 166 392 176C410 186 418 212 414 238
    C420 264 432 284 444 304L404 300L300 280Z`;
  const opening = `M296 268C290 238 300 206 326 196C346 190 360 204 360 228C360 254 344 274 318 282Z`;
  const folds = `M330 300C318 360 300 420 292 500M372 296C376 360 380 430 378 506M408 300C420 360 430 420 432 500
    M352 186C374 182 396 192 404 214`;
  return `
    ${region(body, THREAD.cloak, "satA", OUTLINE)}
    <path d="${folds}" fill="none" stroke="${THREAD.fold}" stroke-width="5" stroke-linecap="round"/>
    ${region(hood, THREAD.cloak, "satB", OUTLINE)}
    <path d="M352 186C374 182 396 192 404 214" fill="none" stroke="${THREAD.fold}" stroke-width="5" stroke-linecap="round"/>
    <path d="${opening}" fill="#050508"/>`;
}

function head() {
  // A basset-ish hound in profile, looking left out of the hood: long muzzle,
  // heavy flews, a long ear, a sleepy lid. Tan and cream, not black and white.
  const ear = `M342 212C362 224 368 262 356 294C350 306 332 304 330 290C327 264 332 236 342 212Z`;
  const skull = `M356 210C344 194 318 194 304 208L270 222C260 224 254 234 258 242C262 250 270 252 276 250
    C282 258 292 268 306 270C314 278 326 278 334 268C346 262 356 244 358 228Z`;
  const blaze = `M306 210C296 214 282 220 272 224C280 222 294 222 308 218Z`;
  const flew = `M276 250C286 264 300 272 314 272C304 266 292 260 284 250Z`;
  const nose = `M258 226C252 230 252 242 260 244C268 246 276 240 274 232C272 226 264 223 258 226Z`;
  return `
    ${region(skull, THREAD.tan, "satA", OUTLINE)}
    <path d="${blaze}" fill="${THREAD.cream}"/>
    <path d="${flew}" fill="${THREAD.tanDark}"/>
    <path d="M300 238C310 246 322 250 334 248" fill="none" stroke="${THREAD.tanDark}" stroke-width="2.4" stroke-linecap="round"/>
    ${region(ear, THREAD.ear, "satB", OUTLINE)}
    <path d="${nose}" fill="#111" ${OUTLINE}/>
    <circle cx="262" cy="230" r="1.8" fill="#fff"/>
    <ellipse cx="320" cy="219" rx="7" ry="4.6" fill="#111"/>
    <path d="M311 218C315 211 326 211 330 217L330 214C325 207 314 207 310 214Z" fill="${THREAD.tanDark}"/>
    <path d="M311 218C316 214 326 214 329 218" fill="none" stroke="${THREAD.ink}" stroke-width="2.2" stroke-linecap="round"/>
    <path d="M313 223C318 226 324 226 328 223" fill="none" stroke="#b5413a" stroke-width="1.8" stroke-linecap="round"/>
    <circle cx="317" cy="220" r="1.2" fill="#fff"/>`;
}

function hourglassArm() {
  const sleeve = `M276 300C252 306 226 316 206 332L214 362C232 356 256 352 282 352Z`;
  // glass
  const glass = `M160 258C160 282 178 288 178 296C178 304 160 310 160 334L200 334C200 310 182 304 182 296
    C182 288 200 282 200 258Z`;
  // beads: what is left in the top bulb, the stream, and a binomial stack below
  let beads = "";
  const r = 1.75;
  for (let row = 0; row < 4; row++) {
    const y = 285 - row * 3.4;
    const half = 3 + row * 2;
    for (let i = -half; i <= half; i += 1) {
      const x = 180 + i * 1.9;
      if (Math.abs(x - 180) < 6 + row * 4.2) beads += `<circle cx="${f(x)}" cy="${f(y)}" r="${r}"/>`;
    }
  }
  [301, 307, 314, 321].forEach((y) => (beads += `<circle cx="180" cy="${y}" r="${r}"/>`));
  const counts = [1, 2, 4, 6, 7, 6, 4, 2, 1]; // ∝ C(8,k), the bell the board would build
  counts.forEach((n, k) => {
    const x = 180 + (k - 4) * 3.8;
    for (let j = 0; j < n; j++) beads += `<circle cx="${f(x)}" cy="${f(331 - j * 3.6)}" r="${r}"/>`;
  });
  const paw = `M164 338C160 350 170 360 184 360C198 361 210 354 208 340Z`;
  return `
    ${region(sleeve, THREAD.cloak, "satB", OUTLINE)}
    <path d="M214 362C226 356 248 352 270 350" fill="none" stroke="${THREAD.fold}" stroke-width="4" stroke-linecap="round"/>
    <path d="${glass}" fill="#bfe6ff" fill-opacity=".6"/>
    <g fill="${THREAD.gold}" stroke="#7a5a10" stroke-width=".5">${beads}</g>
    <path d="${glass}" fill="none" stroke="#fff" stroke-width="2"/>
    <path d="M165 262C165 278 172 284 174 288" fill="none" stroke="#fff" stroke-width="1.6" stroke-opacity=".9" stroke-linecap="round"/>
    <rect x="153" y="249" width="54" height="10" rx="2" fill="${THREAD.gold}" ${OUTLINE}/>
    <rect x="153" y="333" width="54" height="10" rx="2" fill="${THREAD.gold}" ${OUTLINE}/>
    <path d="M157 259V333M203 259V333" stroke="${THREAD.ink}" stroke-width="6"/>
    <path d="M157 259V333M203 259V333" stroke="${THREAD.gold}" stroke-width="3"/>
    ${region(paw, THREAD.cream, "satA", OUTLINE)}
    <path d="M176 344C176 350 177 354 179 358M190 344C190 350 190 355 191 359M200 342C200 348 199 352 198 356" fill="none" stroke="${THREAD.ink}" stroke-width="2" stroke-linecap="round"/>`;
}

function staffPaw() {
  const sleeve = `M372 352C360 368 346 380 330 388L344 414C360 406 380 396 396 380Z`;
  const paw = `M316 386C306 394 308 410 320 414C332 418 346 412 350 402C352 394 344 384 334 382Z`;
  return `
    ${region(sleeve, THREAD.cloak, "satA", OUTLINE)}
    ${region(paw, THREAD.cream, "satB", OUTLINE)}
    <path d="M318 396C324 396 330 398 334 402M316 404C322 404 328 406 332 410" fill="none" stroke="${THREAD.ink}" stroke-width="2" stroke-linecap="round"/>`;
}

// Scale the figure into the scene, about a point on its hem.
const FIGURE = "translate(330 524) scale(.82) translate(-330 -520)";

const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640" width="640" height="640" role="img" aria-labelledby="t d">
<title id="t">Volatility Intelligence Unit, ESNUPI, Financial Engineering</title>
<desc id="d">An embroidered unit patch. A hound in a reaper's cloak holds an hourglass of falling beads that stack into a bell curve; Monte Carlo paths fan out of it across a banded sunset sky, and the blade of his scythe is half a bell curve.</desc>
${defs}
<g filter="url(#grain)">
  ${merrow()}
  ${band()}
  <g clip-path="url(#scene)">
    ${sky()}
    ${paths()}
    ${skyline()}
    <g transform="${FIGURE}">
      ${cloak()}
      ${staff()}
      ${blade()}
      ${head()}
      ${staffPaw()}
      ${hourglassArm()}
    </g>
  </g>
  <circle cx="${C}" cy="${C}" r="${R_SCENE + 2}" fill="none" stroke="#0a0570" stroke-width="7"/>
  <circle cx="${C}" cy="${C}" r="${R_SCENE + 2}" fill="none" stroke="${THREAD.merrowLight}" stroke-width="1.2" stroke-dasharray="2 2.4"/>
</g>
</svg>
`;

writeFileSync(OUT, svg.replace(/\n\s*\n/g, "\n"));
console.log(`wrote ${OUT} (${(svg.length / 1024).toFixed(1)} KB)`);
