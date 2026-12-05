import { useState } from "react";
import { FeatureBody, FeatureToggle, useFeatureDrawer } from "@/components/home/FeatureDrawer";
import {
  CAMEL_BENCH,
  CAMEL_COLUMNS,
  CAMEL_EDGES,
  CAMEL_NODES,
  CAMEL_TICKERS,
  downstream,
  formatMicros,
  formatRatio,
  type BookSize,
} from "@/lib/ohcamelFigure";
import { publicationHref } from "@/lib/projectsData";

type Go = (path: string) => (e: React.MouseEvent<HTMLAnchorElement>) => void;
type Ticker = (typeof CAMEL_TICKERS)[number];

const LIVE_SITE = "https://ohcamel.ajaiupadhyaya.com";
const ISSUE = "/basis/005-is-the-number-any-good";
const REPORT = publicationHref("ohcamel");

/* Drawing geometry, in viewBox units. Labels sit left of the inputs and
 * right of every other node. */
const COL_X = [56, 136, 226, 316, 396];
const ROW_Y = (row: number) => 34 + row * 26;
const VIEW_W = 480;
const VIEW_H = ROW_Y(6) + 12;
const AT = new Map(CAMEL_NODES.map((n) => [n.id, { x: COL_X[n.col], y: ROW_Y(n.row), col: n.col }]));

const NOTE: Record<BookSize, string> = {
  10: "At 10 names the gain is real, and nobody would notice it.",
  100: "The tick reaches the same 25 or so nodes; the recompute grows with the book.",
  400: "At this size the graph earns its keep: a tick still touches 26 nodes.",
};

/**
 * OhCamel, featured on the home page under the Field Guide: a short row that
 * opens onto a schematic of the engine's dependency graph that a reader can
 * tick, and the engine's measured tick costs at three book sizes. The
 * defaults (AAPL ticked, 400 names) are initial state, so the prerendered
 * copy already shows the idea.
 */
export function OhCamelFeature({ go }: { go: Go }) {
  const [ticker, setTicker] = useState<Ticker>("AAPL");
  const [size, setSize] = useState<BookSize>(400);
  const source = `price:${ticker}`;
  const reach = downstream(source);
  const bench = CAMEL_BENCH.find((b) => b.names === size) ?? CAMEL_BENCH[CAMEL_BENCH.length - 1];
  const ratio = formatRatio(bench.pollUs / bench.graphUs);
  const graphShare = (bench.graphUs / bench.pollUs) * 100;
  const drawer = useFeatureDrawer();

  return (
    <section className="ajh-guide ajh-camel" aria-labelledby="ajh-camel-title">
      <p className="ajh-cap ajh-guide__kicker">OhCamel · real-time risk engine in OCaml · live quant site</p>
      <h2 id="ajh-camel-title" className="ajh-guide__title">
        <a href={REPORT} onClick={go(REPORT)}>
          A risk engine that recomputes only what a tick touches.
        </a>
      </h2>

      <div className="ajh-guide__foot">
        <FeatureToggle {...drawer}>Tick a price through the engine</FeatureToggle>
        <a className="ajh-guide__open" href={LIVE_SITE} target="_blank" rel="noopener">
          Open the live site ↗
        </a>
        <a className="ajh-cap ajh-guide__more" href={REPORT} onClick={go(REPORT)}>
          About the project →
        </a>
      </div>

      <FeatureBody open={drawer.open} id={drawer.id}>
        <div className="ajh-guide__dial" role="radiogroup" aria-label="Tick a price">
          <span className="ajh-cap ajh-camel__label" aria-hidden>
            Tick
          </span>
          {CAMEL_TICKERS.map((t) => (
            <label key={t} className="ajh-guide__stop" data-on={t === ticker ? "" : undefined}>
              <input type="radio" name="ajh-camel-tick" value={t} checked={t === ticker} onChange={() => setTicker(t)} />
              <span className="ajh-dot" aria-hidden />
              {t}
            </label>
          ))}
        </div>

        <figure className="ajh-camel__fig">
          <svg className="ajh-camel__graph" viewBox={`0 0 ${VIEW_W} ${VIEW_H}`} aria-hidden="true" focusable="false">
            {CAMEL_COLUMNS.map((name, i) => (
              <text key={name} className="ajh-camel__col" x={COL_X[i]} y={12} textAnchor="middle">
                {name}
              </text>
            ))}
            {CAMEL_EDGES.map(([from, to]) => {
              const a = AT.get(from)!;
              const b = AT.get(to)!;
              const on = reach.has(from) && reach.has(to);
              return (
                <line
                  key={`${from}>${to}`}
                  className="ajh-camel__edge"
                  data-on={on ? "" : undefined}
                  style={{ "--d": b.col } as React.CSSProperties}
                  x1={a.x}
                  y1={a.y}
                  x2={b.x}
                  y2={b.y}
                />
              );
            })}
            {CAMEL_NODES.map((n) => {
              const p = AT.get(n.id)!;
              const isTicker = n.id.startsWith("price:");
              const tick = isTicker ? (n.id.slice(6) as Ticker) : null;
              const labelX = n.col === 0 ? p.x - 10 : p.x + 9;
              return (
                <g
                  key={n.id}
                  className="ajh-camel__node"
                  data-on={reach.has(n.id) ? "" : undefined}
                  data-source={n.id === source ? "" : undefined}
                  data-tick={tick ? "" : undefined}
                  style={{ "--d": n.col } as React.CSSProperties}
                  onClick={tick ? () => setTicker(tick) : undefined}
                >
                  {tick ? <rect className="ajh-camel__hit" x={p.x - 52} y={p.y - 12} width={64} height={24} /> : null}
                  <circle cx={p.x} cy={p.y} r={n.id === source ? 6 : 4.5} />
                  {n.label ? (
                    <text x={labelX} y={p.y + 4} textAnchor={n.col === 0 ? "end" : "start"}>
                      {n.label}
                    </text>
                  ) : null}
                </g>
              );
            })}
          </svg>
          <figcaption className="ajh-cap">
            <span aria-live="polite">
              Tick {ticker}: {reach.size} of {CAMEL_NODES.length} nodes recompute. Covariance and the other four names are
              never visited.
            </span>{" "}
            Schematic. The engine’s real graph has 63 to 1,272 nodes.
          </figcaption>
        </figure>

        <div className="ajh-guide__dial" role="radiogroup" aria-label="Book size">
          <span className="ajh-cap ajh-camel__label" aria-hidden>
            Book
          </span>
          {CAMEL_BENCH.map((b) => (
            <label key={b.names} className="ajh-guide__stop" data-on={b.names === size ? "" : undefined}>
              <input
                type="radio"
                name="ajh-camel-size"
                value={b.names}
                checked={b.names === size}
                onChange={() => setSize(b.names)}
              />
              <span className="ajh-dot" aria-hidden />
              {b.names} names
            </label>
          ))}
        </div>

        <dl className="ajh-camel__bench" aria-live="polite">
          <div className="ajh-camel__row">
            <dt>One tick</dt>
            <dd>
              <span className="ajh-camel__bar ajh-camel__bar--graph" style={{ width: `${graphShare}%` }} aria-hidden />
              <span className="ajh-camel__val">{formatMicros(bench.graphUs)}</span>
            </dd>
          </div>
          <div className="ajh-camel__row">
            <dt>Full recompute</dt>
            <dd>
              <span className="ajh-camel__bar" style={{ width: "100%" }} aria-hidden />
              <span className="ajh-camel__val">{formatMicros(bench.pollUs)}</span>
            </dd>
          </div>
        </dl>
        <p className="ajh-camel__note">
          {bench.nodes.toLocaleString("en-US")} nodes in the graph, {bench.perTick.toFixed(1)} reached per tick, {ratio}{" "}
          faster. {NOTE[size]} <span className="ajh-cap">Measured, Apple M2 Pro, OCaml 5.2.</span>
        </p>

        <a className="ajh-cap ajh-guide__more" href={ISSUE} onClick={go(ISSUE)}>
          BASIS No. 005: what a passing risk test proves →
        </a>
      </FeatureBody>
    </section>
  );
}
