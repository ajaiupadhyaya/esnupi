# BASIS No. 012: Datacenters — design

Approved by AJ, 4 Dec 2026.

## Intent

A full investigative breakdown of AI datacenters on `/basis`: not only water, but power, money,
projections and a build-out model, plus a company-by-company breakdown (who owns what, which chips:
Meta/MTIA, Google/TPU, Amazon/Trainium, Microsoft/Maia, NVIDIA as supplier and financier, and the labs
and neoclouds). Readers are recruiters and AJ's network, so it must read as original, sourced research
with negative or uncertain findings stated plainly.

## Goals

- One organising question: **what actually limits the build-out — chips, power, money or water?**
- Every figure sourced, with a month/year. Rumours marked as rumours. Today is Dec 2026; nothing from
  training memory alone.
- A build-out projection model that readers can drive (capex → GW → TWh → water), with low/base/high
  parameters taken from the research.
- Company profiles in one consistent shape: sites, GW, capex, chips, power deals, depreciation.

## Non-goals and anti-goals

- No investment advice; no price targets.
- No "AI is drinking the planet" or "it's all fine" framing: scale water and power honestly against
  comparators.
- No polish toward a template look: same plain rules as every BASIS issue (system type, black, grey,
  `#160bff` accent, no gradients or shadows).

## Approaches considered

1. **Issue + figures + interactive model page (chosen).** Matches 001–003; the model page answers
   "build-out models for future use" directly.
2. Issue with static figures only. Cheaper, but the projections would be one scenario frozen in an SVG.
3. A Field Guide entry. Wrong shape: the guide explains concepts at four levels; this is a dated
   investigation.

## Shape

- `src/content/basis/012-datacenters.mdx` — meta, opening claim, Summary bullets, numbered sections
  (scale of the build-out; power; water; money and the cost of a gigawatt; chips; company by company;
  the model's projections; what would change the answer), Limits table, What I'd watch, Sources,
  the standard Claude line.
- `public/basis/datacenters/` — `model.js` (one source of truth for the issue's numbers and the
  page, UMD so Node can run it), `model.html` + `app.js` (same structure and CSS tokens as
  `liquid-compute/model.html`), and about five SVGs in the house chart style.
- Figure generator: `scripts/figures/012-datacenters.mjs`, which imports `model.js` so the SVGs and the
  page can't disagree.
- `public/sitemap.xml` and `public/llms.txt` entries. Prerender picks up the issue automatically.

## Left to the builder

Section order inside the issue, which five charts, and the exact parameter ranges, all settled by
what the research supports.
