# BASIS No. 012: Datacenters Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publish BASIS No. 012, an investigative issue on AI datacenters with a company-by-company breakdown, house-style SVG figures and an interactive build-out model.

**Architecture:** One UMD `model.js` holds every parameter and the projection maths; the browser page (`model.html` + `app.js`) and a Node figure script both import it, so the issue, the figures and the page can't disagree. The issue is plain MDX in `src/content/basis/`.

**Tech Stack:** MDX (remark-gfm tables), vanilla JS + SVG, Node ESM script for figures.

**Spec:** `docs/superpowers/specs/2026-12-04-basis-012-datacenters-design.md`

## Global Constraints

- Every figure carries a month/year and a source; rumours are labelled; no invented numbers.
- House style: system Helvetica/mono, black/grey + `#160bff`, no gradients, shadows or rounded cards; SVGs 760px wide with white background, bold 17px title, mono 12px grey subtitle with "Source: …".
- No remote `@import` or web fonts. No `window`/`document` at module scope in anything the prerender touches (MDX only; the model page is static).
- Byline footer: the standard "questions and calls are mine; … produced with Claude under my direction" line.

## Review Focus

- Model page with every slider at an extreme → no NaN, no negative GW, axes rescale.
- Narrow phone width (375px) → model page and issue tables scroll, no overflow of the page.
- Reduced motion → no transitions on the model page.
- Prerender of `/basis/012-datacenters` → title, dek and JSON-LD present in `dist/basis/012-datacenters/index.html`.
- Figures' alt text states the finding, not the chart type.

---

### Task 1: Projection model

**Files:**
- Create: `public/basis/datacenters/model.js`
- Test: `scripts/figures/012-datacenters.test.mjs`

**Interfaces:**
- Produces: `window.DCModel` / `module.exports` = `{ YEARS, SCENARIOS, PARAMS, SOURCES, project(overrides) }`; `project()` returns `{ rows: [{ year, capexB, itGW, facilityGW, twh, waterDirectGL, waterIndirectGL, accelM }], totals }`.

- [ ] Test: base scenario `project()` gives monotone non-decreasing cumulative GW; capex ÷ $/GW reproduces GW added within 1e-9; all slider extremes give finite, non-negative outputs.
- [ ] Run `node scripts/figures/012-datacenters.test.mjs` → fails (no model).
- [ ] Implement with low/base/high parameters from `05-economics.md`.
- [ ] Run the test → passes.

### Task 2: Figures

**Files:**
- Create: `scripts/figures/012-datacenters.mjs` → writes `public/basis/datacenters/*.svg`

- [ ] Generate ~5 SVGs (projections compared; capex by company; cost of a gigawatt; water in context; chips map) from `model.js` + research tables.
- [ ] Open each in the browser; check labels don't collide.

### Task 3: Interactive page

**Files:**
- Create: `public/basis/datacenters/model.html`, `public/basis/datacenters/app.js` (structure and CSS tokens copied from `liquid-compute/model.html`)

- [ ] Scenario toggle + sliders (capex growth, $/GW, PUE, utilisation, WUE, grid water intensity), readouts, two charts, table toggle.
- [ ] Check Review Focus items 1–3 in the browser.

### Task 4: Issue and wiring

**Files:**
- Create: `src/content/basis/012-datacenters.mdx`
- Modify: `public/sitemap.xml`, `public/llms.txt`

- [ ] Write the issue from the research files.
- [ ] `npm run build`, then check `dist/basis/012-datacenters/index.html` (Review Focus 4).
- [ ] Visual check in the dev server at desktop and 375px; commit.
