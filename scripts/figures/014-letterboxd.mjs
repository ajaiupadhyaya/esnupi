// Figures and numbers for BASIS No. 014 (The New York Times buys Letterboxd).
// Run: node scripts/figures/014-letterboxd.mjs        writes SVGs into public/basis/letterboxd/
//      node scripts/figures/014-letterboxd.mjs --print  also prints every derived number used in the issue
//
// Inputs are copied from primary documents (see SOURCES below). Everything else is arithmetic on them,
// and every derived value the issue quotes is computed here, so the text and figures cannot drift apart.
import { writeFileSync, mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

/* ---------- Inputs ---------------------------------------------------------------------------- */
// Tiny Ltd release, 7 Dec 2026 ("Tiny Announces Agreement to Sell Letterboxd ... for C$471 Million")
export const TINY = {
  priceUSD: 330, // "for US$330 million in cash ... with no earnouts"
  priceCAD: 471, // "values Letterboxd at C$471 million"
  fxDeal: 1.4275, // C$ per US$, Bank of Canada 30 Nov 2026
  fx2023: 1.352, // C$ per US$, Bank of Canada 29 Sep 2023
  stake: 0.6, // "Tiny Fund acquired a 60% stake in Letterboxd in 2023"
  val2023CAD: 81, // "at a valuation of C$81 million (US$60 million)"
  val2023USD: 60,
  fundNetCAD: 270, // "Tiny Fund expects to receive approximately C$270 million (US$190 million) at closing"
  fundNetUSD: 190,
  tinyShareOfFund: 0.2141, // "Tiny owns 21.41% of Tiny Fund"
  tinyCostCAD: 45, // "original invested cost of approximately C$45 million (US$31 million)"
  tinyTakeCAD: 110, // LP distribution + carried interest, "approximately C$110 million (US$78 million)"
  tinyTakeUSD: 78,
  moic: 5.8, // "approximately 5.8x invested capital" (incl. distributions since 2023)
  annualized: 0.76, // "~76% annualized return"
  members2023: 10, // "grew from 10 million to 35 million members"
  members2026: 35,
  revenueMultiple: 3.8, // "increased revenue 3.8x"
};
// Tiny Q3 2026 results, 5 Nov 2026
export const TINY_Q3 = {
  carryingValueCAD: 46.3, // carrying amount of Tiny's investment in Tiny Fund, 30 Sep 2026
  netDebtCAD: 100.1, // net debt incl. face value of convertible debentures, 30 Sep 2026
  netDebtToEbitda: 2.3,
};
// Market data (stockanalysis.com / Yahoo Finance), close of Friday 4 Dec 2026
export const MKT = {
  nytClose: 72.95,
  nytShares: 159.124622 + 0.780724, // millions, Class A + Class B at 30 Oct 2026 (10-Q cover)
  tinyClose: 6.1, // C$
  tinyShares: 29.31, // millions
  tinyIntraday: 6.7, // C$, 12:18 ET on 7 Dec 2026 (+9.8%)
};
// NYT Q3 2026 results (8-K Ex. 99.1, 4 Nov 2026), $ millions
export const NYT = {
  cashAndSecurities: 1264.709, // 221.347 cash + 451.520 ST + 591.842 LT marketable securities (10-Q)
  aopQuarters: { "Q4 2025": 192.3, "Q1 2026": 117.9, "Q2 2026": 155.3, "Q3 2026": 149.6 },
  fcfLTM: 593.425,
  fcf9M: 435.803,
  interestIncomeQ3: 11.6, // "Interest income and other, net"
  digitalArpu28d: 9.93,
  subscribers: { "Q3 2025": 12.33, "Q4 2025": 12.78, "Q1 2026": 13.08, "Q2 2026": 13.35, "Q3 2026": 13.76 },
  buybackNew: 500, // 7 Dec 2026 authorization
  buybackRemaining: 140, // "approximately $140 million remaining" at 7 Dec
};
// Reported, not company-disclosed: NYT, 5 Nov 2026, citing two people familiar (via TheWrap)
export const REPORTED = { ebitda2026E: 15 };
// Letterboxd member counts. "disclosed" = stated by Tiny (or NYT for Dec 2026); "derived" = back-solved
// from a stated year-on-year growth rate.
export const MEMBERS = [
  { d: "2023-09-29", v: 10.0, kind: "disclosed", src: "Tiny, 7 Dec 2026: 10 million at acquisition" },
  { d: "2024-12-31", v: 26.1 / 1.47, kind: "derived", src: "26.1M at Q4 2025, 'up 47% from Q4 2024'" },
  { d: "2025-06-30", v: 30.7 / 1.43, kind: "derived", src: "30.7M at Q2 2026, 'up 43%'" },
  { d: "2025-09-30", v: 33.0 / 1.42, kind: "derived", src: "33M at Q3 2026, 'an increase of 42%'" },
  { d: "2025-12-31", v: 26.1, kind: "disclosed", src: "Tiny Q4 2025: 26.1 million total users" },
  { d: "2026-03-31", v: 29.0, kind: "disclosed", src: "Tiny Q1 2026: surpassed 29 million" },
  { d: "2026-06-30", v: 30.7, kind: "disclosed", src: "Tiny Q2 2026: surpassed 30.7 million" },
  { d: "2026-09-30", v: 33.0, kind: "disclosed", src: "Tiny Q3 2026: surpassed 33 million" },
  { d: "2026-12-07", v: 35.0, kind: "disclosed", src: "NYT and Tiny, 7 Dec 2026: 35 million" },
];
export const NYT_SUBS_DATES = { "Q3 2025": "2025-09-30", "Q4 2025": "2025-12-31", "Q1 2026": "2026-03-31", "Q2 2026": "2026-06-30", "Q3 2026": "2026-09-30" };

/* ---------- Derived numbers -------------------------------------------------------------------- */
const years = (a, b) => (Date.parse(b) - Date.parse(a)) / (365.25 * 864e5);
export function derive() {
  const t = TINY;
  const D = {};
  // Seller side
  D.fundGrossCAD = t.stake * t.priceCAD; // 282.6
  D.leakageCAD = D.fundGrossCAD - t.fundNetCAD; // ~12.6
  D.leakagePct = D.leakageCAD / D.fundGrossCAD;
  D.fundCostCAD = t.stake * t.val2023CAD; // 48.6, if the stake was bought at the stated valuation
  D.multipleFromSaleAlone = t.fundNetCAD / D.fundCostCAD; // ~5.56x
  D.impliedDistributionsCAD = t.moic * D.fundCostCAD - t.fundNetCAD; // ~11.9 (rounding of 5.8x: 5.75–5.85)
  D.impliedDistributionsLo = 5.75 * D.fundCostCAD - t.fundNetCAD;
  D.impliedDistributionsHi = 5.85 * D.fundCostCAD - t.fundNetCAD;
  D.founderGrossUSD = (1 - t.stake) * t.priceUSD; // 132
  // Annualizing the 5.8x from the 29 Sep 2023 acquisition to various end dates
  const start = "2023-09-29";
  D.cagr = Object.fromEntries(
    [["30 Nov 2026 (FX date)", "2026-11-30"], ["7 Dec 2026 (signing)", "2026-12-07"], ["15 Feb 2027 (mid-Q1)", "2027-02-15"], ["31 Mar 2027 (end of Q1)", "2027-03-31"]]
      .map(([k, d]) => [k, { years: years(start, d), cagr: t.moic ** (1 / years(start, d)) - 1 }]),
  );
  D.yearsFor76 = Math.log(t.moic) / Math.log(1 + t.annualized); // holding period that 76% implies
  // Tiny's take: LP share vs carry
  D.tinyProRataCAD = t.tinyShareOfFund * t.fundNetCAD; // ~57.8 if no carry at all
  D.tinyExcessCAD = t.tinyTakeCAD - D.tinyProRataCAD; // ~52
  const gain = t.fundNetCAD - D.fundCostCAD;
  D.dealGainCAD = gain;
  // Flat deal-by-deal carry rate c on the sale gain that reproduces C$110M:
  //   Tiny = s(P - cG) + cG  =>  c = (Tiny - sP) / ((1 - s) G)
  D.impliedCarry = (t.tinyTakeCAD - t.tinyShareOfFund * t.fundNetCAD) / ((1 - t.tinyShareOfFund) * gain);
  D.tinyAt20Carry = t.tinyShareOfFund * (t.fundNetCAD - 0.2 * gain) + 0.2 * gain;
  D.tinyProRataUSD = t.tinyShareOfFund * t.fundNetUSD;
  D.tinyExcessUSD = t.tinyTakeUSD - D.tinyProRataUSD;
  D.otherLPsUSD = t.fundNetUSD - t.tinyTakeUSD;
  D.fundCapitalImpliedCAD = t.tinyCostCAD / t.tinyShareOfFund; // ~210, if Tiny's cost is pro rata
  D.tinyMcapCAD = MKT.tinyClose * MKT.tinyShares; // ~178.8
  D.tinyTakeVsMcap = t.tinyTakeCAD / D.tinyMcapCAD;
  D.tinyTakeVsNetDebt = t.tinyTakeCAD / TINY_Q3.netDebtCAD;
  D.tinyTakeVsCarrying = t.tinyTakeCAD / TINY_Q3.carryingValueCAD;
  D.tinyMove = MKT.tinyIntraday / MKT.tinyClose - 1;
  // Valuation step-up
  D.stepUpUSD = t.priceUSD / t.val2023USD; // 5.5
  D.stepUpCAD = t.priceCAD / t.val2023CAD; // 5.81
  D.fxEffect = t.fxDeal / t.fx2023; // 1.056
  D.memberGrowth = t.members2026 / t.members2023; // 3.5
  D.revPerMember = t.revenueMultiple / D.memberGrowth; // 1.086
  D.priceToRevenueChange = D.stepUpUSD / t.revenueMultiple; // 1.447
  D.perMember2023 = t.val2023USD / t.members2023; // $6.0
  D.perMember2026 = t.priceUSD / t.members2026; // $9.43
  D.evToEbitda = t.priceUSD / REPORTED.ebitda2026E; // 22
  D.ebitdaYield = REPORTED.ebitda2026E / t.priceUSD; // 4.5%
  // Buyer side
  D.nytMcap = MKT.nytClose * MKT.nytShares; // $m
  D.nytEV = D.nytMcap - NYT.cashAndSecurities;
  D.nytAopLTM = Object.values(NYT.aopQuarters).reduce((a, b) => a + b, 0); // 615.1
  D.nytEvToAop = D.nytEV / D.nytAopLTM;
  D.nytAopYield = D.nytAopLTM / D.nytEV;
  D.priceVsCash = t.priceUSD / NYT.cashAndSecurities;
  D.priceVsFcfLTM = t.priceUSD / NYT.fcfLTM;
  D.ebitdaVsAop = REPORTED.ebitda2026E / D.nytAopLTM;
  D.cashYield = (NYT.interestIncomeQ3 * 4) / NYT.cashAndSecurities; // ~3.7%
  D.forgoneInterest = D.cashYield * t.priceUSD; // ~$12m
  D.buybackCapacity = NYT.buybackNew + NYT.buybackRemaining; // 640
  D.nytEvPerSub = (D.nytEV / NYT.subscribers["Q3 2026"]) ; // $ per subscriber ($m / m)
  D.arpuAnnual = NYT.digitalArpu28d * (365 / 28); // ~$129
  D.proVsArpu = 19 / D.arpuAnnual;
  D.patronVsArpu = 49 / D.arpuAnnual;
  D.athletic = { price: 550, revenue2021: 65, opLoss2021: 55, subs: 1.2 };
  D.athleticPriceToRevenue = 550 / 65;
  D.athleticPerSub = 550 / 1.2;
  // What must be true: years for EBITDA to reach a given yield on the $330M at constant growth
  D.yearsTo = (yieldTarget, g) => Math.log((yieldTarget * t.priceUSD) / REPORTED.ebitda2026E) / Math.log(1 + g);
  D.nytGrowthAssumed = 0.15; // NYT AOP grew 18.2% in the first nine months of 2026 (422.9 vs 357.9)
  D.catchUp = (g) => (g <= D.nytGrowthAssumed ? Infinity : Math.log(D.nytAopYield / D.ebitdaYield) / Math.log((1 + g) / (1 + D.nytGrowthAssumed)));
  D.hurdleTable = [0.1, 0.2, 0.3, 0.4].map((g) => ({ g, toNytYield: D.yearsTo(D.nytAopYield, g), catchUp: D.catchUp(g), to8: D.yearsTo(0.08, g), to10: D.yearsTo(0.1, g) }));
  // Members at acquisition implied by Tiny's Q4 2025 release ("146% since the date of acquisition")
  D.base2023Implied = 26.1 / 2.46;
  D.memberGrowthAlt = TINY.members2026 / D.base2023Implied;
  D.revPerMemberAlt = TINY.revenueMultiple / D.memberGrowthAlt;
  D.perMember2023Alt = TINY.val2023USD / D.base2023Implied;
  D.fundGrossMultiple = D.fundGrossCAD / D.fundCostCAD; // 5.815x on gross sale proceeds alone
  D.tinyCarryAt30 = D.impliedCarry * gain;
  D.tinyLPAt30 = TINY.tinyShareOfFund * (TINY.fundNetCAD - D.tinyCarryAt30);
  return D;
}

/* ---------- SVG helpers (house style, as in 013) --------------------------------------------- */
const OUT = path.join(path.dirname(fileURLToPath(import.meta.url)), "../../public/basis/letterboxd");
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
const rect = (x, y, w, h, fill) => `<rect x="${f1(x)}" y="${f1(y)}" width="${f1(Math.max(0, w))}" height="${f1(Math.max(0, h))}" fill="${fill}"/>`;
const circle = (cx, cy, r, fill, stroke) => `<circle cx="${f1(cx)}" cy="${f1(cy)}" r="${r}" fill="${fill}"${stroke ? ` stroke="${stroke}" stroke-width="1.6"` : ""}/>`;
const poly = (pts, stroke, w = 2, dash) =>
  `<polyline points="${pts.map((p) => p.map(f1).join(",")).join(" ")}" fill="none" stroke="${stroke}" stroke-width="${w}" stroke-linejoin="round"${dash ? ` stroke-dasharray="${dash}"` : ""}/>`;
function svg(name, h, title, subtitle, aria, body) {
  const out = [
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${h}" role="img" aria-label="${esc(aria)}">`,
    `<rect width="${W}" height="${h}" fill="#f4f4f2"/>`,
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

  /* 1. Members over time, with NYT's paid subscribers for scale ------------------------------ */
  {
    const t0 = Date.parse("2023-07-01"), t1 = Date.parse("2027-01-31");
    const x0 = 60, x1 = 570, yTop = 80, yBot = 330, max = 40;
    const sx = (d) => x0 + ((Date.parse(d) - t0) / (t1 - t0)) * (x1 - x0);
    const sy = (v) => yBot - (v / max) * (yBot - yTop);
    const body = [];
    for (let v = 0; v <= max; v += 10) {
      body.push(line(x0, sy(v), x1, sy(v)));
      body.push(text(x0 - 8, sy(v) + 4, `${v}M`, { anchor: "end" }));
    }
    for (const yr of [2024, 2025, 2026, 2027]) {
      const x = sx(`${yr}-01-01`);
      body.push(line(x, yBot, x, yBot + 5, C.g2));
      body.push(text(x, yBot + 18, String(yr), { anchor: "middle" }));
    }
    const nyt = Object.entries(NYT.subscribers).map(([q, v]) => [sx(NYT_SUBS_DATES[q]), sy(v)]);
    body.push(poly(nyt, C.g2, 2));
    nyt.forEach(([x, y]) => body.push(circle(x, y, 3, C.g2)));
    body.push(text(nyt[nyt.length - 1][0] + 8, nyt[nyt.length - 1][1] + 16, "13.76M NYT subscribers", { sans: true, size: 12, fill: C.g2 }));
    body.push(poly(MEMBERS.map((m) => [sx(m.d), sy(m.v)]), C.accent, 2));
    for (const m of MEMBERS) {
      body.push(m.kind === "disclosed" ? circle(sx(m.d), sy(m.v), 4, C.accent) : circle(sx(m.d), sy(m.v), 4, "#f4f4f2", C.accent));
    }
    const last = MEMBERS[MEMBERS.length - 1];
    body.push(text(sx(last.d) + 9, sy(last.v) + 4, "35M Letterboxd members", { sans: true, size: 12, fill: C.accent, bold: true }));
    body.push(text(sx("2023-09-29") + 8, sy(10) + 20, "10M when Tiny Fund bought 60%", { sans: true, size: 12 }));
    const ly = 365;
    body.push(circle(6, ly - 4, 4, C.accent), text(16, ly, "stated by Tiny or NYT", { size: 11 }));
    body.push(circle(186, ly - 4, 4, "#f4f4f2", C.accent), text(196, ly, "back-solved from a stated year-on-year growth rate", { size: 11 }));
    body.push(...note(390, "Members are registered accounts, mostly free; NYT subscribers all pay. The two counts measure different things and are shown together only for scale. Sources: Tiny releases Q4 2025 to Q3 2026 and 7 Dec 2026; NYT 8-K, 4 Nov 2026."));
    svg("members.svg", 425, "Letterboxd went from 10 to 35 million members in three years", "Registered members, millions; NYT's paid subscribers for scale",
      "Letterboxd members rose from 10 million in September 2023 to 35 million in December 2026, passing in 2024 the 13.76 million paid subscribers the Times has today", body);
  }

  /* 2. Where the US$330 million goes ------------------------------------------------------- */
  {
    const x0 = 0, x1 = W, scale = (x1 - x0) / TINY.priceUSD;
    const leakUSD = TINY.stake * TINY.priceUSD - TINY.fundNetUSD; // 8
    const segs = [
      { label: "Co-founders' 40%", sub: `$${D.founderGrossUSD.toFixed(0)}M gross`, v: D.founderGrossUSD, fill: C.g3 },
      { label: "Costs", sub: `~$${leakUSD.toFixed(0)}M`, v: leakUSD, fill: C.g4 },
      { label: "Other Tiny Fund LPs", sub: `~$${D.otherLPsUSD.toFixed(0)}M`, v: D.otherLPsUSD, fill: C.ink },
      { label: "Tiny Ltd", sub: `~$${TINY.tinyTakeUSD}M`, v: TINY.tinyTakeUSD, fill: C.accent },
    ];
    const body = [];
    let x = x0;
    const y = 96, h = 34;
    for (const s of segs) {
      const w = s.v * scale;
      body.push(rect(x, y, w - 1.5, h, s.fill));
      if (w < 60) {
        body.push(text(x + w / 2, y + h + 50, `${s.label} ${s.sub}`, { anchor: "middle", size: 10 }));
        body.push(line(x + w / 2, y + h + 2, x + w / 2, y + h + 40, C.g2));
      } else {
        body.push(text(x + 2, y - 22, s.label, { sans: true, size: 12, bold: true, fill: s.fill === C.accent ? C.accent : C.ink }));
        body.push(text(x + 2, y - 8, s.sub));
      }
      s.x = x; s.w = w;
      x += w;
    }
    // Bracket: Tiny Fund's 60%
    const fx0 = segs[1].x, fx1 = x1 - 1.5;
    body.push(line(fx0, y + h + 10, fx1, y + h + 10, C.ink), line(fx0, y + h + 4, fx0, y + h + 10, C.ink), line(fx1, y + h + 4, fx1, y + h + 10, C.ink));
    body.push(text(fx0 + 40, y + h + 26, "Tiny Fund's 60%: $198M gross, ~$190M (C$270M) net", { size: 11, fill: C.ink }));
    // Second bar: Tiny's US$78M split
    const y2 = 240, s2 = (x1 - 200) / TINY.tinyTakeUSD;
    body.push(text(0, y2 - 14, "Tiny Ltd's ~$78M (C$110M), split the simple way", { sans: true, size: 13, bold: true }));
    body.push(rect(0, y2, D.tinyProRataUSD * s2 - 1.5, h, C.g2));
    body.push(rect(D.tinyProRataUSD * s2, y2, D.tinyExcessUSD * s2, h, C.accent));
    body.push(text(4, y2 + h + 16, `21.41% of $190M = ~$${D.tinyProRataUSD.toFixed(0)}M`, { size: 11, fill: C.ink }));
    body.push(text(D.tinyProRataUSD * s2 + 4, y2 + h + 16, `the other ~$${D.tinyExcessUSD.toFixed(0)}M comes through carried interest`, { size: 11, fill: C.accent }));
    body.push(...note(325, `Bar widths are to scale. Tiny's release gives the fund's net (C$270M) and Tiny's total (C$110M) but not the split between Tiny's LP distribution and the carry, and the founders' costs are not disclosed. A carry lowers what every LP gets, Tiny included, so the carry itself is larger than the blue segment. Amounts at C$1.4275 per US$. Source: Tiny release, 7 Dec 2026.`));
    svg("proceeds.svg", 385, "Where the US$330 million goes", "Gross sale price split by seller, US$ millions",
      "Of the $330 million, the co-founders' 40% is $132 million gross; Tiny Fund's 60% nets about $190 million, of which Tiny Ltd expects about $78 million", body);
  }

  /* 3. The step-up from US$60M to US$330M, decomposed --------------------------------------- */
  {
    const factors = [
      { name: "More members", v: D.memberGrowth, desc: "10M → 35M" },
      { name: "More revenue per member", v: D.revPerMember, desc: "3.8x revenue ÷ 3.5x members" },
      { name: "Higher price per revenue dollar", v: D.priceToRevenueChange, desc: "5.5x value ÷ 3.8x revenue" },
      { name: "Weaker Canadian dollar", v: D.fxEffect, desc: "C$1.3520 → C$1.4275 per US$" },
    ];
    const x0 = 250, x1 = 560, maxLog = Math.log(6.2);
    const sx = (v) => x0 + (Math.log(v) / maxLog) * (x1 - x0);
    const body = [];
    for (const tk of [1, 2, 3, 4, 5, 6]) {
      body.push(line(sx(tk), 66, sx(tk), 290));
      body.push(text(sx(tk), 62, `${tk}x`, { anchor: "middle" }));
    }
    let cum = 1, y = 84;
    factors.forEach((f, i) => {
      const a = sx(cum), b = sx(cum * f.v);
      const fill = i === 3 ? C.g3 : i === 0 ? C.ink : i === 1 ? C.g2 : C.accent;
      body.push(text(x0 - 10, y + 13, f.name, { sans: true, size: 12, anchor: "end", bold: true }));
      body.push(text(x0 - 10, y + 27, f.desc, { size: 10, anchor: "end" }));
      body.push(rect(a, y, b - a, 22, fill));
      body.push(text(b + 6, y + 15, `×${f.v.toFixed(2)}`, { fill: fill === C.accent ? C.accent : C.ink }));
      cum *= f.v;
      y += 42;
      if (i === 2) {
        body.push(line(sx(1), y - 6, sx(cum), y - 6, C.ink, 1.5));
        body.push(text(sx(cum) + 6, y - 2, `= ${D.stepUpUSD.toFixed(1)}x in US dollars`, { fill: C.ink, size: 11 }));
        y += 14;
      }
    });
    body.push(text(sx(cum) + 6, y - 2, `= ${D.stepUpCAD.toFixed(2)}x in Canadian dollars`, { fill: C.ink, size: 11 }));
    body.push(...note(306, "Log scale, so the bars add up to the total. The member and revenue multiples are Tiny's own figures for its ownership period; the price-per-revenue factor is what is left over. Revenue in dollars has not been disclosed, so the level of that multiple is unknown, only its change. Source: Tiny release, 7 Dec 2026."));
    svg("step-up.svg", 350, "Why Letterboxd is worth 5.5 times what Tiny Fund paid", "Change in Letterboxd's value, September 2023 to December 2026, split into factors (log scale)",
      "The 5.5x rise in US dollar value is 3.5x from members, 1.09x from revenue per member and 1.45x from a higher price per revenue dollar; the weaker Canadian dollar takes it to 5.8x in C$", body);
  }

  /* 4. What has to be true for NYT: EBITDA yield on the price over time ---------------------- */
  {
    const x0 = 60, x1 = 560, yTop = 76, yBot = 330, maxY = 0.14, n = 6;
    const sx = (i) => x0 + (i / n) * (x1 - x0);
    const sy = (v) => yBot - (v / maxY) * (yBot - yTop);
    const body = [];
    for (let v = 0; v <= maxY + 1e-9; v += 0.02) {
      body.push(line(x0, sy(v), x1, sy(v)));
      body.push(text(x0 - 8, sy(v) + 4, `${Math.round(v * 100)}%`, { anchor: "end" }));
    }
    for (let i = 0; i <= n; i++) body.push(text(sx(i), yBot + 18, String(2026 + i), { anchor: "middle" }));
    const refs = [
      { v: D.cashYield, label: `cash it replaces, ${(D.cashYield * 100).toFixed(1)}%`, fill: C.g2, dash: "4 3" },
      { v: D.nytAopYield, label: `NYT's own AOP/EV, ${(D.nytAopYield * 100).toFixed(1)}%`, fill: C.ink, dash: "4 3" },
      { v: 0.1, label: "illustrative 10% hurdle", fill: C.g2, dash: "1 3" },
    ];
    for (const r of refs) {
      body.push(line(x0, sy(r.v), x1, sy(r.v), r.fill, 1.4, r.dash));
      body.push(text(x1 + 6, sy(r.v) + 4, r.label, { size: 10, fill: r.fill }));
    }
    const growth = [0.1, 0.2, 0.3, 0.4];
    growth.forEach((g, k) => {
      const pts = [];
      for (let i = 0; i <= n; i++) {
        const v = (REPORTED.ebitda2026E * (1 + g) ** i) / TINY.priceUSD;
        if (v > maxY) {
          // clip to the top edge
          const iEdge = Math.log((maxY * TINY.priceUSD) / REPORTED.ebitda2026E) / Math.log(1 + g);
          pts.push([sx(iEdge), sy(maxY)]);
          break;
        }
        pts.push([sx(i), sy(v)]);
      }
      const fill = [C.g3, C.g2, C.ink, C.accent][k];
      body.push(poly(pts, fill, 2));
      const lp = pts[pts.length - 1];
      body.push(text(lp[0] + (lp[1] <= sy(maxY) + 1 ? 4 : 6), lp[1] + (lp[1] <= sy(maxY) + 1 ? 12 : 4), `${Math.round(g * 100)}%/yr`, { fill, size: 11, bold: true }));
    });
    body.push(circle(sx(0), sy(D.ebitdaYield), 4, C.accent));
    body.push(line(sx(0), sy(D.ebitdaYield) + 5, sx(0) + 30, sy(0.022), C.g2));
    body.push(text(sx(0) + 34, sy(0.022) + 4, `2026: $15M ÷ $330M = ${(D.ebitdaYield * 100).toFixed(1)}%`, { size: 11, fill: C.ink }));
    body.push(...note(362, "Lines show Letterboxd's EBITDA as a share of the $330M price if it grows at a constant 10–40% a year from the reported $15M for 2026 (a figure from people familiar with the talks, not a company disclosure). The cash yield is NYT's Q3 2026 interest and other income, annualized, over its $1.26B of cash and securities. AOP/EV uses NYT's last four quarters of adjusted operating profit and its 4 Dec 2026 close, and is held flat here; if the Times's own profit keeps growing, so does the bar."));
    svg("hurdle.svg", 440, "At 22 times EBITDA, Letterboxd has to keep growing", "Letterboxd's EBITDA as a yield on the $330M price, at constant growth rates",
      "Starting from a 4.5% EBITDA yield, Letterboxd passes NYT's own 5.9% AOP yield in about a year at 30% growth, and reaches 10% in about three years at 30% growth or about eight at 10%", body);
  }
}

const D = derive();
if (process.argv.includes("--print")) {
  const pct = (v) => (v * 100).toFixed(1) + "%";
  const out = {
    "fund gross C$": D.fundGrossCAD.toFixed(1), "leakage C$": D.leakageCAD.toFixed(1), "leakage %": pct(D.leakagePct),
    "fund cost C$": D.fundCostCAD.toFixed(1), "multiple from sale alone": D.multipleFromSaleAlone.toFixed(2),
    "implied distributions C$": `${D.impliedDistributionsCAD.toFixed(1)} (range ${D.impliedDistributionsLo.toFixed(1)}–${D.impliedDistributionsHi.toFixed(1)})`,
    "years implied by 76%": D.yearsFor76.toFixed(2),
    ...Object.fromEntries(Object.entries(D.cagr).map(([k, v]) => [`CAGR to ${k}`, `${pct(v.cagr)} over ${v.years.toFixed(2)}y`])),
    "Tiny pro rata C$": D.tinyProRataCAD.toFixed(1), "Tiny excess C$": D.tinyExcessCAD.toFixed(1), "deal gain C$": D.dealGainCAD.toFixed(1),
    "implied flat carry": pct(D.impliedCarry), "Tiny at 20% carry C$": D.tinyAt20Carry.toFixed(1),
    "Tiny pro rata US$": D.tinyProRataUSD.toFixed(1), "Tiny excess US$": D.tinyExcessUSD.toFixed(1), "other LPs US$": D.otherLPsUSD.toFixed(0),
    "implied fund capital C$": D.fundCapitalImpliedCAD.toFixed(0),
    "Tiny mcap C$": D.tinyMcapCAD.toFixed(1), "take/mcap": pct(D.tinyTakeVsMcap), "take/net debt": pct(D.tinyTakeVsNetDebt), "take/carrying": D.tinyTakeVsCarrying.toFixed(2) + "x", "Tiny move": pct(D.tinyMove),
    "step-up US$": D.stepUpUSD.toFixed(2), "step-up C$": D.stepUpCAD.toFixed(3), "fx effect": D.fxEffect.toFixed(4),
    "member growth": D.memberGrowth, "rev/member": D.revPerMember.toFixed(3), "price/revenue change": D.priceToRevenueChange.toFixed(3),
    "per member 2023 $": D.perMember2023.toFixed(2), "per member 2026 $": D.perMember2026.toFixed(2), "EV/EBITDA": D.evToEbitda, "EBITDA yield": pct(D.ebitdaYield),
    "NYT mcap $m": D.nytMcap.toFixed(0), "NYT EV $m": D.nytEV.toFixed(0), "NYT AOP LTM": D.nytAopLTM.toFixed(1), "NYT EV/AOP": D.nytEvToAop.toFixed(2), "NYT AOP yield": pct(D.nytAopYield),
    "price/cash": pct(D.priceVsCash), "price/FCF LTM": pct(D.priceVsFcfLTM), "EBITDA/AOP": pct(D.ebitdaVsAop),
    "cash yield": pct(D.cashYield), "forgone interest $m": D.forgoneInterest.toFixed(1), "buyback capacity": D.buybackCapacity,
    "NYT EV per sub $": D.nytEvPerSub.toFixed(0), "ARPU annual $": D.arpuAnnual.toFixed(1), "Pro/ARPU": pct(D.proVsArpu), "Patron/ARPU": pct(D.patronVsArpu),
    "Athletic P/Rev": D.athleticPriceToRevenue.toFixed(2), "Athletic $/sub": D.athleticPerSub.toFixed(0),
    "base 2023 implied": D.base2023Implied.toFixed(2), "member growth alt": D.memberGrowthAlt.toFixed(2), "rev/member alt": D.revPerMemberAlt.toFixed(3), "per member 2023 alt": D.perMember2023Alt.toFixed(2), "fund gross multiple": D.fundGrossMultiple.toFixed(3), "Tiny carry at 30% C$": D.tinyCarryAt30.toFixed(1), "Tiny LP at 30% C$": D.tinyLPAt30.toFixed(1),
    "member points": MEMBERS.map((m) => `${m.d}:${m.v.toFixed(1)}`).join(" "),
  };
  for (const [k, v] of Object.entries(out)) console.log(k.padEnd(28), v);
  for (const r of D.hurdleTable) console.log(`g=${r.g}`.padEnd(28), `to NYT yield ${r.toNytYield.toFixed(2)}y, catch growing NYT ${r.catchUp.toFixed(2)}y, to 8% ${r.to8.toFixed(2)}y, to 10% ${r.to10.toFixed(2)}y`);
}
render(D);
