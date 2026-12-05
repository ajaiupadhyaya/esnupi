/**
 * The OhCamel figure on the home page: a schematic of the engine's dependency
 * graph and the engine's measured tick costs.
 *
 * The graph is a drawing, not the engine's real graph (that has 63 to 1,272
 * nodes). It keeps the engine's shape: prices feed positions, positions feed
 * exposure and risk, and covariance hangs off the return window alone,
 * because a print during the session never moves it (OhCamel docs/engine.md,
 * "Why it isn't a loop").
 *
 * No runtime imports: `tests/ohcamel.mjs` loads this file directly.
 */

export type CamelNode = {
  id: string;
  /** Empty for the position dots, which the column heading names. */
  label: string;
  col: 0 | 1 | 2 | 3 | 4;
  /** Vertical slot, 0 at the top; fractions are allowed. */
  row: number;
};

export const CAMEL_COLUMNS = ["Inputs", "Positions", "Book", "Risk", "Limits"] as const;

/** Grouped by sector so the drawing has few crossings. */
export const CAMEL_TICKERS = ["AAPL", "MSFT", "NVDA", "JPM", "XOM"] as const;

const SECTOR: Record<(typeof CAMEL_TICKERS)[number], string> = {
  AAPL: "sector:tech",
  MSFT: "sector:tech",
  NVDA: "sector:tech",
  JPM: "sector:fin",
  XOM: "sector:energy",
};

export const CAMEL_NODES: CamelNode[] = [
  ...CAMEL_TICKERS.map((t, i): CamelNode => ({ id: `price:${t}`, label: t, col: 0, row: i })),
  { id: "returns", label: "returns", col: 0, row: 6 },
  ...CAMEL_TICKERS.map((t, i): CamelNode => ({ id: `value:${t}`, label: "", col: 1, row: i })),
  { id: "sector:tech", label: "Tech", col: 2, row: 0 },
  { id: "sector:fin", label: "Financials", col: 2, row: 1 },
  { id: "sector:energy", label: "Energy", col: 2, row: 2 },
  { id: "gross", label: "gross", col: 2, row: 3 },
  { id: "net", label: "net", col: 2, row: 4 },
  { id: "weights", label: "weights", col: 2, row: 5 },
  { id: "cov", label: "covariance", col: 2, row: 6 },
  { id: "var", label: "VaR", col: 3, row: 4 },
  { id: "es", label: "ES", col: 3, row: 5 },
  { id: "beta", label: "beta", col: 3, row: 6 },
  { id: "limit:sector", label: "sector limit", col: 4, row: 1 },
  { id: "limit:gross", label: "gross limit", col: 4, row: 3 },
  { id: "limit:var", label: "VaR limit", col: 4, row: 4.5 },
];

/** Risk reads the book through its weight vector and the covariance of returns. */
export const CAMEL_EDGES: [from: string, to: string][] = [
  ...CAMEL_TICKERS.flatMap((t): [string, string][] => [
    [`price:${t}`, `value:${t}`],
    [`value:${t}`, SECTOR[t]],
    [`value:${t}`, "gross"],
    [`value:${t}`, "net"],
    [`value:${t}`, "weights"],
  ]),
  ["returns", "cov"],
  ...["var", "es", "beta"].flatMap((r): [string, string][] => [
    ["weights", r],
    ["cov", r],
  ]),
  ["sector:tech", "limit:sector"],
  ["sector:fin", "limit:sector"],
  ["sector:energy", "limit:sector"],
  ["gross", "limit:gross"],
  ["var", "limit:var"],
];

/** Every node a change to `start` recomputes, `start` included. */
export function downstream(start: string): Set<string> {
  const seen = new Set<string>([start]);
  const queue = [start];
  while (queue.length) {
    const from = queue.shift()!;
    for (const [a, b] of CAMEL_EDGES) {
      if (a === from && !seen.has(b)) {
        seen.add(b);
        queue.push(b);
      }
    }
  }
  return seen;
}

export type BookSize = 10 | 100 | 400;

export type CamelBench = {
  names: BookSize;
  /** Nodes in the engine's graph at this book size. */
  nodes: number;
  /** Mean nodes one tick recomputes. */
  perTick: number;
  /** One tick through the graph, microseconds. */
  graphUs: number;
  /** The same update by full recompute, microseconds. */
  pollUs: number;
};

/**
 * Measured, not modelled: OhCamel docs/engine.md (`make run` for node counts,
 * `make bench` for times), run 2026-10-30 at commit b5daef3 on an Apple M2 Pro,
 * OCaml 5.2.1. The same numbers are in BASIS No. 005.
 */
export const CAMEL_BENCH: CamelBench[] = [
  { names: 10, nodes: 63, perTick: 25.6, graphUs: 19.93, pollUs: 72.29 },
  { names: 100, nodes: 342, perTick: 25.2, graphUs: 93.28, pollUs: 5108.27 },
  { names: 400, nodes: 1272, perTick: 26.0, graphUs: 492.08, pollUs: 79443.61 },
];

export function formatMicros(us: number): string {
  if (us < 100) return `${us.toFixed(1)} µs`;
  const ms = us / 1000;
  return `${ms < 10 ? ms.toFixed(2) : ms.toFixed(1)} ms`;
}

export function formatRatio(r: number): string {
  return r < 10 ? `${r.toFixed(1)}×` : `${Math.round(r)}×`;
}
