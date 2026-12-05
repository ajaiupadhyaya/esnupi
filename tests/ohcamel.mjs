// OhCamel home figure: graph reach, measured numbers, formatting. Run with `npm run test:ohcamel`.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import ts from "typescript";

/** Load a TS module with no runtime imports, the same way tests/guide.mjs does. */
async function loadTs(path) {
  const source = await readFile(new URL(`../${path}`, import.meta.url), "utf8");
  const code = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 } }).outputText;
  return import(`data:text/javascript;base64,${Buffer.from(code).toString("base64")}`);
}

const fig = await loadTs("src/lib/ohcamelFigure.ts");
const ids = new Set(fig.CAMEL_NODES.map((n) => n.id));
const col = new Map(fig.CAMEL_NODES.map((n) => [n.id, n.col]));

// The graph is well formed: unique ids, edges between real nodes, always rightward (so acyclic).
assert.equal(ids.size, fig.CAMEL_NODES.length, "node ids are unique");
assert.equal(fig.CAMEL_NODES.length, 24);
for (const [from, to] of fig.CAMEL_EDGES) {
  assert.ok(ids.has(from) && ids.has(to), `edge ${from} → ${to} joins real nodes`);
  assert.ok(col.get(to) > col.get(from), `edge ${from} → ${to} runs left to right`);
}
assert.deepEqual(fig.CAMEL_TICKERS, ["AAPL", "MSFT", "NVDA", "JPM", "XOM"]);
for (const t of fig.CAMEL_TICKERS) assert.ok(ids.has(`price:${t}`), `${t} has a price cell`);

// A price tick reaches its own position, its sector, the book and the risk numbers, never covariance.
{
  const reach = fig.downstream("price:AAPL");
  assert.equal(reach.size, 12);
  for (const id of ["price:AAPL", "value:AAPL", "sector:tech", "gross", "net", "weights", "var", "es", "beta", "limit:sector", "limit:gross", "limit:var"]) {
    assert.ok(reach.has(id), `AAPL tick reaches ${id}`);
  }
  for (const id of ["cov", "returns", "value:MSFT", "price:MSFT", "sector:fin"]) assert.ok(!reach.has(id), `AAPL tick never visits ${id}`);
}
for (const t of fig.CAMEL_TICKERS) {
  const reach = fig.downstream(`price:${t}`);
  assert.ok(!reach.has("cov"), `${t} tick never touches covariance`);
  assert.ok(reach.has("limit:var"), `${t} tick reaches the VaR limit`);
}
// The return window is the only way into covariance.
{
  const reach = fig.downstream("returns");
  assert.ok(reach.has("cov") && reach.has("var"));
  assert.ok(![...reach].some((id) => id.startsWith("value:")), "returns never reach positions");
}

// The measured numbers, as OhCamel docs/engine.md reports them (commit b5daef3, Apple M2 Pro).
assert.deepEqual(fig.CAMEL_BENCH, [
  { names: 10, nodes: 63, perTick: 25.6, graphUs: 19.93, pollUs: 72.29 },
  { names: 100, nodes: 342, perTick: 25.2, graphUs: 93.28, pollUs: 5108.27 },
  { names: 400, nodes: 1272, perTick: 26.0, graphUs: 492.08, pollUs: 79443.61 },
]);

// Formatting.
assert.equal(fig.formatMicros(19.93), "19.9 µs");
assert.equal(fig.formatMicros(72.29), "72.3 µs");
assert.equal(fig.formatMicros(93.28), "93.3 µs");
assert.equal(fig.formatMicros(492.08), "0.49 ms");
assert.equal(fig.formatMicros(5108.27), "5.11 ms");
assert.equal(fig.formatMicros(79443.61), "79.4 ms");
assert.equal(fig.formatRatio(72.29 / 19.93), "3.6×");
assert.equal(fig.formatRatio(5108.27 / 93.28), "55×");
assert.equal(fig.formatRatio(79443.61 / 492.08), "161×");

console.log("ohcamel: all checks passed");
