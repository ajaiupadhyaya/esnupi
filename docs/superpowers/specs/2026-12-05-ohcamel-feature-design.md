# OhCamel, featured: promotion to a Work and a home-page figure

Date: 2026-12-05 · Size: small change (short design)

## Intent

OhCamel is the most fully built project in AJ's catalogue: a live public quant
site (OhCamel Quant: FastAPI + React, ~30k lines of Python, thirteen Rust
kernels, seven nightly research products, verdict-first pages) on top of a
real-time OCaml risk engine built on Jane Street's Incremental. The site shows
it as one row in the home page's Code list (linking to GitHub, blurb out of
date: "Eight VaR/ES models", engine only) and as BASIS No. 005 under Writing.
Recruiters, the site's readers, can't tell it apart from a side repo.

Goal: give it the standing of a Work and one place on the home page where a
reader *sees* the idea instead of reading about it.

- **Goals.** It reads as a flagship Work everywhere Works appear (home index,
  `/publications`, desktop System Profiler). The home page carries a compact
  working figure of the engine's core idea, with real numbers, linking to the
  live site, its report entry and BASIS 005.
- **Non-goals.** No new route. No embed of the live site. No desktop window.
  No change to BASIS 005.
- **Anti-goals.** A figure that overstates the engine (fake graph presented as
  the real one, invented numbers). Anything that breaks the home page's plain
  rules (no gradients, shadows, rounded cards, web fonts), its reduced-motion
  fallbacks, the prerender, or its modulepreload budget.

## Approaches considered

1. **Promote to a Work only.** Standing, little visibility.
2. **Promote + a compact home-page figure** (picked by AJ). Same pattern as the
   Field Guide feature: one small working thing, real content, links out.
3. **A desktop window with the live site.** Least seen by recruiters (they land
   on `/`); depends on the live site allowing framing. Dropped.

## Design

### A. Promotion (`src/lib/projectsData.ts`, `src/lib/homeIndex.ts`)

- New `PROJECTS` entry, `id: "ohcamel"`, `kind: "drive"` (Works),
  `status: "ongoing"`, placed **first** in the array (index strings renumbered
  `01`…`17`; accession `Esn-0108`, the next free number).
- `role`: "Real-time risk engine · OCaml · Live quant site".
- `blurb` (rewritten from the README, both halves): a live quant site and the
  OCaml risk engine under it; nine VaR/ES models with backtests, seven nightly
  research products that lead with a verdict; the engine recomputes only what a
  tick touches.
- `links`: `reportLink("ohcamel")`, "Live site" → ohcamel.ajaiupadhyaya.com
  (`demo`), "BASIS No. 005" → `/basis/005-is-the-number-any-good` (`writeup`).
  No GitHub link (site rule); the repo stays reachable from BASIS 005 and the
  live site.
- `report`: none yet, so `/publications#ohcamel` reads "In preparation" (see
  Open question).
- Remove the `ohcamel` entry from `CODE` in `homeIndex.ts` so it isn't listed
  twice. Update `public/llms.txt` if it lists Works.

### B. Home figure (`src/components/home/OhCamelFeature.tsx`, classes `ajh-camel`)

Placed in `Home.tsx` directly after `<FieldGuideFeature />`, before the index.
Same skeleton as the Field Guide feature so the two read as a pair:

- **Kicker** (`ajh-cap`): "OhCamel · real-time risk engine, OCaml".
- **Title** (link to `/publications#ohcamel`): "A risk engine that recomputes
  only what a tick touches."
- **The figure**: a small inline SVG dependency graph, schematic and labelled
  as such ("Schematic. The real graph has 63 to 1,272 nodes."). Four layers,
  left to right: price cells for five names → position value per name →
  sector exposure / gross / net → VaR, ES, beta → limit checks. A covariance
  node sits beside VaR fed only by the return window, not by prices (true to
  the engine: a mid-session print never touches covariance).
  Clicking (or keyboard-activating) a price cell "ticks" it: its downstream
  path draws in ink, the rest stays hairline grey, and a caption counts nodes
  reached vs nodes in the graph. Default state on load and in the prerender: one
  name already ticked, so the static copy shows the idea with no interaction.
- **Book-size dial**, same radio pattern as the guide's level dial:
  10 · 100 · 400 names. Each stop shows the measured numbers from
  `docs/perf` / `docs/engine.md` (commit `b5daef3`, Apple M2 Pro):

  | Names | Nodes in graph | Nodes per tick | Tick, graph | Full recompute |
  |---|---|---|---|---|
  | 10 | 63 | 25.6 | 19.9 µs | 72.3 µs |
  | 100 | 342 | 25.2 | 93.3 µs | 5.11 ms |
  | 400 | 1,272 | 26.0 | 0.49 ms | 79.4 ms |

  Rendered as two thin horizontal bars on one scale (graph vs recompute), so
  the 160× gap at 400 names is visible, plus the plain numbers. Default 400.
  At 10 names the copy says the gain is close to nothing, as BASIS 005 does.
- **Foot links**: "Open the live site →" (new tab), "Read the report →"
  (`/publications#ohcamel`), "BASIS No. 005: what a passing risk test proves →".

Data lives in a small `src/lib/ohcamelFigure.ts` (graph layout + the table),
each number commented with its source path in the OhCamel repo.

Rules it keeps: system fonts and existing `ajh-` tokens only; transitions are
colour/opacity only and drop to instant under `prefers-reduced-motion`; no
`window`/`document` during render (prerender); no new dependencies; hit targets
≥ 24px and a sensible stacked layout on phones; `aria-live` caption for the
tick result.

## As built (2026-12-05)

- The first drawing fanned every position into VaR, ES and beta and was
  unreadable; positions now feed a single `weights` node, and VaR/ES/beta read
  `weights` and `covariance`, which is how the engine computes them. Columns
  are Inputs · Positions · Book · Risk · Limits; 24 nodes, a tick reaches 12.
- The project link reads "About the project →" while the report is in
  preparation.

## Open question (AJ's)

`/publications#ohcamel` has no PDF, so it will read "In preparation". Keep that,
or produce a report PDF (e.g. typeset from BASIS 005 plus the engine/charter
docs) as a follow-up?

## Left to the builder

Exact SVG coordinates and node labels, CSS spacing, the five example tickers
(use real liquid names, e.g. AAPL, MSFT, JPM, XOM, NVDA), copy polish within
the facts above. Verify with `npm run build` (prerender + type-check), check
`dist/index.html` preloads are unchanged, and check the figure in the browser
at desktop and phone widths and with reduced motion.
