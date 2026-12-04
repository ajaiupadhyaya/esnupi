// Checks for the BASIS No. 012 build-out model. Run: node scripts/figures/012-datacenters.test.mjs
import assert from "node:assert/strict";

// model.js is a browser IIFE; under "type": "module" it runs as ESM and sets globalThis.DCModel.
await import("../../public/basis/datacenters/model.js");
const M = globalThis.DCModel;

const finite = (v) => typeof v === "number" && Number.isFinite(v);

// 1. Base case: shape and identities
for (const sc of Object.keys(M.SCENARIOS)) {
  const r = M.project({ scenario: sc });
  assert.equal(r.rows.length, M.YEARS.length, `${sc}: one row per year`);
  let prev = -Infinity;
  for (const row of r.rows) {
    for (const [k, v] of Object.entries(row)) if (k !== "binding") assert.ok(finite(v) && v >= 0, `${sc} ${row.year} ${k}=${v}`);
    assert.ok(row.aiGW >= prev - 1e-9, `${sc}: cumulative AI GW never falls`);
    prev = row.aiGW;
    // GW added is the minimum of the three limits, and the binding label names it
    const lim = { money: row.moneyGW, power: row.powerGW, chips: row.chipGW };
    assert.ok(Math.abs(row.addedGW - Math.min(lim.money, lim.power, lim.chips)) < 1e-9, `${sc} ${row.year}: added = min of limits`);
    assert.ok(Math.abs(lim[row.binding] - row.addedGW) < 1e-9, `${sc} ${row.year}: binding label matches`);
    // capex ÷ cost per GW reproduces the money limit
    assert.ok(Math.abs(row.capexB * row.newShare / row.costPerGW - row.moneyGW) < 1e-9, `${sc} ${row.year}: money identity`);
    // energy identity: TWh = GW × load × PUE × 8.76
    const twh = (row.aiGW * row.load * row.pue + row.otherGW * row.otherLoad * row.otherPue) * 8.76;
    assert.ok(Math.abs(twh - row.twh) < 1e-6, `${sc} ${row.year}: energy identity`);
  }
}

// 2. Every slider at both extremes stays finite and non-negative
const base = M.project({ scenario: "base" });
for (const [key, spec] of Object.entries(M.KNOBS)) {
  for (const v of [spec.min, spec.max]) {
    const r = M.project({ scenario: "base", [key]: v });
    for (const row of r.rows)
      for (const [k, x] of Object.entries(row)) if (k !== "binding") assert.ok(finite(x) && x >= 0, `${key}=${v}: ${row.year} ${k}=${x}`);
  }
}

// 3. Monotonic responses a reader would expect
const last = (r) => r.rows[r.rows.length - 1];
assert.ok(last(M.project({ scenario: "base", pue: M.KNOBS.pue.max })).twh > last(base).twh, "higher PUE → more TWh");
assert.ok(last(M.project({ scenario: "base", wue: M.KNOBS.wue.max })).waterDirectGL >= last(base).waterDirectGL, "higher WUE → more water");
assert.ok(last(M.project({ scenario: "base", costScale: M.KNOBS.costScale.max })).aiGW <= last(base).aiGW, "dearer GW → fewer GW");

console.log("012-datacenters model: all checks passed");
