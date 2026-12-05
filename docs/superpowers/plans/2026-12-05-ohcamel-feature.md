# OhCamel Feature Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Promote OhCamel to the first Work and add a compact, working dependency-graph figure to the home page.

**Architecture:** A pure data/logic module (`src/lib/ohcamelFigure.ts`, no runtime imports) holds the schematic graph, the measured benchmark table and formatters, tested by `tests/ohcamel.mjs` the same way `tests/guide.mjs` tests guide logic. `OhCamelFeature.tsx` renders it under the Field Guide feature with `ajh-camel` classes in `home.css`.

**Tech Stack:** React 19 + TypeScript (strict), plain CSS, inline SVG, Node assert tests via `typescript.transpileModule`.

**Spec:** `docs/superpowers/specs/2026-12-05-ohcamel-feature-design.md`

## Global Constraints

- Home page rules: system fonts, existing `ajh-` tokens, no gradients/shadows/rounded cards, no new dependencies.
- Every transition has a `prefers-reduced-motion` fallback (instant).
- Nothing touches `window`/`document` during render (prerender).
- Works never link straight to GitHub; first link is `reportLink(id)`.
- Numbers are the measured ones from OhCamel `docs/engine.md` (commit `b5daef3`, Apple M2 Pro): 10 → 63 nodes, 25.6/tick, 19.93 µs vs 72.29 µs; 100 → 342, 25.2, 93.28 µs vs 5,108.27 µs; 400 → 1,272, 26.0, 492.08 µs vs 79,443.61 µs.
- Home page modulepreloads stay `vendor-react`, `vendor-analytics`, `vendor-motion`.

## Review Focus

- Prerendered `/` holds a meaningful static state (one name ticked, 400-name stop) → the default state is set in initial `useState`, not an effect.
- Keyboard-only reader can tick every name and change book size → both are native radio groups; SVG is `aria-hidden` and pointer-only.
- Phone width (375px) → figure scales without horizontal page scroll; labels stay legible (viewBox ≤ 480 wide).
- Covariance never lights from a price tick → asserted in tests.
- Reduced motion → no staggered transition.

---

### Task 1: Promote OhCamel to a Work

**Files:** Modify `src/lib/projectsData.ts`, `src/lib/homeIndex.ts`, `public/llms.txt` (if it lists Works).

- [ ] Add `ohcamel` as the first `PROJECTS` entry: `index "01"`, `accession "Esn-0108"`, `kind "drive"`, `status "ongoing"`, `year "2026"`, role `"Real-time risk engine · OCaml · Live quant site"`, tags `["Risk", "OCaml", "Incremental", "VaR", "2026"]`, links `[reportLink("ohcamel"), {Live site, demo}, {BASIS No. 005, writeup}]`, no `report`. Renumber the other `index` strings.
- [ ] Remove the `ohcamel` entry from `CODE` in `homeIndex.ts`.
- [ ] `npx tsc -b --noEmit` passes.

### Task 2: Figure logic

**Files:** Create `src/lib/ohcamelFigure.ts`, `tests/ohcamel.mjs`; add `"test:ohcamel": "node tests/ohcamel.mjs"` to `package.json`.

**Produces:**
- `type CamelNode = { id: string; label: string; col: 0|1|2|3|4; row: number; input?: boolean }`
- `CAMEL_NODES: CamelNode[]`, `CAMEL_EDGES: [from: string, to: string][]`, `CAMEL_TICKERS: string[]` (`["AAPL","MSFT","JPM","XOM","NVDA"]`)
- `downstream(start: string): Set<string>` (includes `start`)
- `type BookSize = 10 | 100 | 400`; `CAMEL_BENCH: { names: BookSize; nodes: number; perTick: number; graphUs: number; pollUs: number }[]`
- `formatMicros(us: number): string`; `formatRatio(r: number): string`

- [ ] Tests: `downstream("price:AAPL")` has 11 nodes and excludes `cov`, `returns`, `value:MSFT`; contains `limit:var`; `downstream("returns")` contains `cov`, `var`, not any `value:*`; every edge endpoint exists; graph is acyclic (each edge goes to a higher `col`); `formatMicros(19.93) === "19.9 µs"`, `(93.28) === "93.3 µs"`, `(492.08) === "0.49 ms"`, `(5108.27) === "5.11 ms"`, `(79443.61) === "79.4 ms"`; `formatRatio(72.29/19.93) === "3.6×"`, `formatRatio(79443.61/492.08) === "161×"`; bench table equals the Global Constraints values.
- [ ] Run, see fail; implement; run, see pass.

### Task 3: `OhCamelFeature` on the home page

**Files:** Create `src/components/home/OhCamelFeature.tsx`; modify `src/pages/Home.tsx` (render after `<FieldGuideFeature go={go} />`), `src/pages/home.css` (`ajh-camel*`, beside `ajh-guide*`, reusing its dial styles where possible).

**Consumes:** Task 2 exports; `publicationHref("ohcamel")`; the `go` prop type from `FieldGuideFeature`.

- [ ] Kicker, title (link to `/publications#ohcamel`), tick radiogroup (5 tickers, default `AAPL`), `aria-hidden` SVG (nodes clickable with pointer, lit = in `downstream`, transition delay by `col`), `aria-live` caption "Tick AAPL: 11 of 23 nodes recompute. Covariance and the other four names are never visited." plus "Schematic. The real graph has 63 to 1,272 nodes."
- [ ] Book-size radiogroup (default 400): two bars normalised to that stop's full recompute, plain numbers, ratio, one-line note (10: the gain is close to nothing).
- [ ] Foot links: live site (new tab, `rel="noopener"`), report, BASIS No. 005.
- [ ] `npm run build` passes; `dist/index.html` preloads unchanged; prerendered `/` contains "only what a tick touches".
- [ ] Browser check at desktop, 375px, reduced motion; no console errors.

### Task 4: Ship

- [ ] Commit on the feature branch, open PR, merge, delete branch (standing OK).
