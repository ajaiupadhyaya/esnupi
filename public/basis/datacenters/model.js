/* BASIS No. 012 — datacenter build-out model
 * One source of truth for the issue, its figures and the interactive page.
 * Global AI datacenter capacity, 2026–2030. Each year the AI IT load added is the smallest of
 * three limits: what the spending pays for (money), what grids and onsite plants can energise
 * (power), and what accelerator supply can fill (chips). Every input is sourced (see SOURCES) or
 * a labelled assumption.
 */
(function (root) {
  const YEARS = [2026, 2027, 2028, 2029, 2030];

  // Starting point, end of 2025 (labelled assumptions anchored to IEA, Apr 2026)
  const START = {
    aiGW: 24, // AI IT capacity. Chosen so AI draws ~155–170 TWh in 2025, one third of IEA's 485 TWh
    otherGW: 52, // conventional IT capacity; ~76 GW in all vs Bain's 79 GW (Sep 2026); 2025 total ≈ 475 TWh vs IEA 485
    worldTWh2030: 32000, // IEA: 950 TWh is "about 3%" of world electricity in 2030
    dcTWh2025: 485, // IEA, Key Questions on Energy and AI, Apr 2026
  };

  // Supply-side ceilings: one best estimate, shared by every scenario; the levers scale them.
  // Power: forecast GW of new datacenter IT load energised worldwide. The US is about half (IEA);
  // the US path tracks LBNL (+17.4 GW/yr of interconnection, Jun 2026) and BNEF (47 → 118 GW, Jul 2026).
  const POWER_GW = [22, 27, 31, 34, 37];
  // Chips: GW of AI servers the accelerator supply can fill. IEA (Apr 2026): HBM supports at most
  // ~25 GW of AI servers a year through 2027; TSMC CoWoS roughly doubles by end-2028 (TrendForce).
  const CHIP_GW = [25, 27, 36, 43, 48];

  // Demand side: the scenarios are about money.
  const SCENARIOS = {
    bear: {
      label: "Bear",
      note: "Capex plateaus after 2027 and drifts down as AI revenue disappoints.",
      capexB: [1050, 1150, 1100, 1050, 1000],
      newShare: 0.75,
      costPerGW: [45, 46, 47, 48, 49],
    },
    base: {
      label: "Base",
      note: "2026 guidance, then JPMorgan's ~$1.4T of global AI capex in 2027, growing slowly after.",
      capexB: [1100, 1400, 1500, 1550, 1600],
      newShare: 0.85,
      costPerGW: [45, 46, 47, 48, 49],
    },
    bull: {
      label: "Bull",
      note: "Capex keeps compounding at 15–35% a year; costs per GW ease as racks densify.",
      capexB: [1150, 1550, 1850, 2100, 2300],
      newShare: 0.9,
      costPerGW: [44, 44, 44, 44, 44],
    },
  };

  // Physics and water, shared by every scenario (base values; levers move them)
  const PARAMS = {
    pue: 1.15, // AI facilities: LBNL 1.145 (2024) → 1.136 (2030); Google fleet 1.09
    load: 0.6, // average IT draw ÷ IT nameplate: Epoch 0.71, Goldman 0.70; LBNL inference utilisation ~0.2
    otherPue: 1.45, // all-datacenter US average, LBNL (2024)
    otherLoad: 0.5, // LBNL: interconnection capacity ~50% utilised
    otherGrowth: 0.04, // conventional capacity growth a year (assumption; IEA: conventional grows far slower)
    wue: 0.4, // onsite water, L per kWh of IT energy: LBNL fleet 0.36 → 0.45–0.48
    gridWater: 1.8, // power-plant water, L per kWh: thermoelectric-only US average (ITIF, Jul 2026)
  };

  // Levers for the page. Scale levers multiply the scenario path; the rest replace PARAMS.
  const KNOBS = {
    capexScale: { min: 0.5, max: 1.5, step: 0.05, def: 1, label: "Capex (× scenario)" },
    costScale: { min: 0.7, max: 1.4, step: 0.05, def: 1, label: "Cost per GW (× scenario)" },
    powerScale: { min: 0.5, max: 1.6, step: 0.05, def: 1, label: "Power that can be energised (×)" },
    chipScale: { min: 0.5, max: 1.6, step: 0.05, def: 1, label: "Accelerator supply (×)" },
    pue: { min: 1.05, max: 1.6, step: 0.01, def: PARAMS.pue, label: "PUE, AI facilities" },
    load: { min: 0.3, max: 0.9, step: 0.05, def: PARAMS.load, label: "Average load ÷ capacity" },
    wue: { min: 0, max: 1.8, step: 0.05, def: PARAMS.wue, label: "Onsite water, L/kWh (WUE)" },
    gridWater: { min: 0, max: 4.6, step: 0.1, def: PARAMS.gridWater, label: "Power-plant water, L/kWh" },
  };

  function clamp(v, lo, hi) { return Math.min(hi, Math.max(lo, v)); }

  function project(opts) {
    const o = opts || {};
    const sc = SCENARIOS[o.scenario] || SCENARIOS.base;
    const k = {};
    for (const key in KNOBS) {
      const spec = KNOBS[key];
      const v = o[key] == null || !Number.isFinite(+o[key]) ? spec.def : +o[key];
      k[key] = clamp(v, spec.min, spec.max);
    }
    let aiGW = START.aiGW, otherGW = START.otherGW, capexCum = 0;
    const startAiTWh = aiGW * k.load * k.pue * 8.76;
    const startOtherTWh = otherGW * PARAMS.otherLoad * PARAMS.otherPue * 8.76;
    const start = { year: 2025, aiGW, otherGW, aiTWh: startAiTWh, otherTWh: startOtherTWh, twh: startAiTWh + startOtherTWh };
    const rows = YEARS.map((year, i) => {
      const capexB = sc.capexB[i] * k.capexScale;
      const costPerGW = sc.costPerGW[i] * k.costScale;
      const newShare = sc.newShare;
      const moneyGW = (capexB * newShare) / costPerGW;
      const powerGW = POWER_GW[i] * k.powerScale;
      const chipGW = CHIP_GW[i] * k.chipScale;
      const lim = { money: moneyGW, power: powerGW, chips: chipGW };
      const binding = Object.keys(lim).reduce((a, b) => (lim[b] < lim[a] ? b : a));
      const addedGW = lim[binding];
      aiGW += addedGW;
      otherGW *= 1 + PARAMS.otherGrowth;
      capexCum += capexB;
      const aiTWh = aiGW * k.load * k.pue * 8.76;
      const otherTWh = otherGW * PARAMS.otherLoad * PARAMS.otherPue * 8.76;
      const twh = aiTWh + otherTWh;
      const itTWh = aiTWh / k.pue + otherTWh / PARAMS.otherPue;
      return {
        year, capexB, costPerGW, newShare, moneyGW, powerGW, chipGW, addedGW, binding,
        aiGW, otherGW, load: k.load, pue: k.pue, otherLoad: PARAMS.otherLoad, otherPue: PARAMS.otherPue,
        aiTWh, otherTWh, twh, capexCum,
        worldShare: twh / START.worldTWh2030, // same denominator every year: a 2030 yardstick
        // TWh × L/kWh = billion litres (GL)
        waterDirectGL: itTWh * k.wue,
        waterIndirectGL: twh * k.gridWater,
      };
    });
    const last = rows[rows.length - 1];
    return {
      rows,
      start,
      totals: {
        addedGW: rows.reduce((s, r) => s + r.addedGW, 0),
        capexB: last.capexCum,
        bindingYears: rows.reduce((m, r) => ((m[r.binding] = (m[r.binding] || 0) + 1), m), {}),
      },
      knobs: k,
    };
  }

  // Published projections to set the model against (global TWh, 2030)
  const BENCHMARKS = [
    { label: "IEA base case", year: 2030, twh: 950, src: "IEA, Key Questions on Energy and AI (Apr 2026)" },
    { label: "IEA, AI-focused only", year: 2030, twh: 465, src: "IEA (Apr 2026)" },
  ];

  const SOURCES = [
    "Electricity: IEA, Key Questions on Energy and AI (Apr 2026): 415 TWh (2024), 485 TWh (2025), ~950 TWh base case in 2030. LBNL, US Data Center Energy Usage Report: 2025 Update (Jun 2026).",
    "Money: 2026 capex guidance from Q3 2026 earnings (Amazon ~$220B, Alphabet $195–205B, Microsoft $170–190B, Meta $135–145B); JPMorgan equity research (Nov 2026): ~$1.4T global AI capex in 2027, $7T for 151 GW over 2027–2031.",
    "Cost per GW: Epoch AI ($37.9B per GW of IT, May 2026), Bernstein ($35–39.5B, Nov 2025–Oct 2026), Morgan Stanley (~$49B, Jul 2026), NVIDIA ($50–60B).",
    "Power ceiling: LBNL (Jun 2026: 148 GW of US interconnection by 2030), BNEF (Jul 2026: 118 GW US by 2030), IEA (US ≈ half of additions). The path is my synthesis, not a published series.",
    "Chip ceiling: IEA (Apr 2026: HBM supports ≤ ~25 GW of AI servers a year through 2027); TrendForce (Jun 2026: CoWoS ~130k wafers/month end-2026, ~260k end-2028).",
    "Physics: LBNL PUE 1.145 for AI facilities; load factor between Epoch/Goldman (~0.7) and LBNL's low inference utilisation.",
    "Water: LBNL 2024 report (site WUE 0.36 → 0.45–0.48 L/kWh; 4.35–4.52 L/kWh grid incl. hydro); ITIF (Jul 2026: ~1.8 L/kWh thermoelectric-only); Macknick/NREL (gas combined cycle 0.78 L/kWh).",
    "All scenario paths, the 2025 starting capacities and the share of capex that adds new capacity are my assumptions. The model is global, annual and ignores the lag between spending and energisation.",
  ];

  const API = { YEARS, START, POWER_GW, CHIP_GW, SCENARIOS, PARAMS, KNOBS, BENCHMARKS, SOURCES, project };
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  else root.DCModel = API;
})(typeof window !== "undefined" ? window : globalThis);
