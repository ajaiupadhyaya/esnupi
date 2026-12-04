# BASIS Field Guide Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship `/basis/guide`, a knowledge base on AI and LLMs where every entry has a four-stop reading-level dial. The pilot entry is Tokenization; nine more entries follow once AJ has set the calibration.

**Architecture:** Each entry is one MDX file in `src/content/guide/`, loaded by `src/lib/guideTopics.ts` and rendered by a new lazy route page `src/pages/Guide.tsx`. A `<Level>` component reads the level from React context and renders its children or nothing, so the prerender holds only the default level. A second `@mdx-js/rollup` instance, limited to guide files, adds `remark-math` + `rehype-katex`. KaTeX renders at build time, so the only runtime KaTeX code is its CSS and fonts, which ship in the guide chunk.

**Tech Stack:** Vite 6, React 19, React Router 7, `@mdx-js/rollup` 3 with `remark-gfm`, plus new `remark-math`, `rehype-katex` and `katex`. Node 22 checks in `tests/`, in the same style as `tests/security-regressions.mjs`.

**Spec:** `docs/superpowers/specs/2026-12-01-basis-field-guide-design.md`

## Global Constraints

- Routes: `/basis/guide` (index) and `/basis/guide/:topic` (entry). The topic is the MDX filename without `.mdx`.
- Dial stops, verbatim: `No background`, `Some familiarity`, `Technical`, `Practitioner`. Default `2`. localStorage key `basis:guide-level`.
- The radio group's accessible name is `Reading level`.
- Depth-hint copy at stops 1–2: `Turn it up for the mechanics, the maths and the papers.`
- Part titles: I `How text becomes numbers` · II `Inside the model` · III `Making a model` · IV `Running a model` · V `Opening it up and breaking it`.
- Visually hidden index `h1`: `BASIS Field Guide — AI and language models, explained at four levels, by AJ`.
- Math is guide-only. Guide math is `$$…$$` only (`singleDollarTextMath: false`). The BASIS issues' MDX pipeline stays exactly `remark-gfm`.
- The `@vitejs/plugin-react` include stays `/\.(jsx|js|tsx|ts)$/`.
- No remote `@import` in any CSS. KaTeX CSS comes from `katex/dist/katex.min.css` and is imported only by `src/pages/Guide.tsx`.
- `dist/index.html` modulepreloads only `vendor-react`, `vendor-analytics` and `vendor-motion`.
- Nothing reads `window`, `document` or `localStorage` during render. Every storage access is in an effect or event handler, wrapped in try/catch.
- Use British spelling in all copy. Never write "drafted with AI" or a similar note. AJ is the author in the JSON-LD.
- Styling is BASIS only: system sans/mono, hairlines, `--bas-blue` `#160bff`. No cards, shadows, gradients, rounded pills or slider thumbs. The class prefix is `gd-`.
- Any animation needs a `prefers-reduced-motion` fallback. The level change itself is instant.
- `<Level>` is block-only. It goes on its own lines with blank lines around its content, never inside a sentence.

## Review Focus

1. **A bad stored or URL level** (`"7"`, `"abc"`, `"2.5"`, `""`, or localStorage throwing in private mode). The page should load at level 2 with no crash or console error. Pinned in Task 1 (`parseGuideLevel`) and in Task 4's browser check.
2. **A `related` slug that is unpublished, misspelt, or the entry itself.** It should be dropped silently, never shown as a dead link. Pinned in Task 1 (`resolveRelated`).
3. **An unknown topic, or a trailing slash** (`/basis/guide/nope`, `/basis/guide/`). The first should show the site's NotFound page. The second should show the index. Pinned in Task 4's browser check.
4. **A literal dollar amount in guide prose** (`costs $5 and $10`). It should stay text and not turn into math. Pinned in Task 2 (MDX compile test).
5. **Changing level while scrolled mid-entry.** The paragraph you were reading should stay in place, not jump to the top or into the middle of another section. Pinned in Task 4's browser check.

---

### Task 1: Level and catalogue logic (pure)

**Files:**
- Create: `src/lib/guideLevel.ts`
- Create: `src/lib/guideCatalog.ts`
- Create: `tests/guide.mjs`
- Modify: `package.json` (scripts)

**Interfaces:**
- Produces, from `src/lib/guideLevel.ts` (no runtime imports):
  - `type GuideLevel = 1 | 2 | 3 | 4`
  - `const GUIDE_LEVELS: readonly { level: GuideLevel; label: string }[]` (the four labels, in order)
  - `const DEFAULT_GUIDE_LEVEL: GuideLevel = 2`
  - `const GUIDE_LEVEL_STORAGE_KEY = "basis:guide-level"`
  - `function parseGuideLevel(value: unknown): GuideLevel | null` accepts `1..4` as a number or an integer string, and returns `null` for anything else.
  - `type LevelRange = { only?: number; from?: number; upTo?: number }`
  - `function levelVisible(range: LevelRange, level: GuideLevel): boolean`. If `only` is set, it alone decides. Otherwise `from` and `upTo` both apply. With no props the block is visible at every level.
- Produces, from `src/lib/guideCatalog.ts` (type-only imports):
  - `type GuidePart = 1 | 2 | 3 | 4 | 5`
  - `type GuideMeta = { title: string; part: GuidePart; order: number; dek: string; updated: string; related?: string[] }`
  - `const GUIDE_PARTS: readonly { part: GuidePart; numeral: string; title: string }[]` (the five, verbatim from Global Constraints)
  - `function sortGuideEntries<T extends { part: number; order: number; slug: string }>(entries: T[]): T[]` sorts by part, then order, then slug. It returns a new array.
  - `function resolveRelated(self: string, related: string[] | undefined, published: ReadonlySet<string>): string[]` keeps the order, drops `self`, unpublished slugs and duplicates.

- [ ] **Step 1: Write the failing test** `tests/guide.mjs`. Load each TS module the way `tests/security-regressions.mjs` loads `shaderLab.ts` (`ts.transpileModule` → `data:` import). Assertions:

```js
assert.equal(level.parseGuideLevel(3), 3);
assert.equal(level.parseGuideLevel("4"), 4);
for (const bad of [0, 5, 2.5, "2.5", "", "abc", "7", null, undefined, {}, NaN]) assert.equal(level.parseGuideLevel(bad), null);
assert.equal(level.DEFAULT_GUIDE_LEVEL, 2);
assert.equal(level.GUIDE_LEVEL_STORAGE_KEY, "basis:guide-level");
assert.deepEqual(level.GUIDE_LEVELS.map((l) => l.label), ["No background", "Some familiarity", "Technical", "Practitioner"]);
assert.equal(level.levelVisible({}, 1), true);
assert.equal(level.levelVisible({ only: 3 }, 3), true);
assert.equal(level.levelVisible({ only: 3 }, 4), false);
assert.equal(level.levelVisible({ only: 3, from: 1 }, 2), false);      // only wins
assert.equal(level.levelVisible({ from: 3 }, 2), false);
assert.equal(level.levelVisible({ from: 3 }, 4), true);
assert.equal(level.levelVisible({ upTo: 2 }, 3), false);
assert.equal(level.levelVisible({ from: 2, upTo: 3 }, 1), false);
assert.equal(level.levelVisible({ from: 2, upTo: 3 }, 3), true);
assert.equal(level.levelVisible({ from: 2, upTo: 3 }, 4), false);

const e = (slug, part, order) => ({ slug, part, order });
assert.deepEqual(cat.sortGuideEntries([e("b", 2, 1), e("a", 1, 2), e("c", 1, 1)]).map((x) => x.slug), ["c", "a", "b"]);
assert.deepEqual(cat.resolveRelated("tokenization", ["attention", "tokenization", "nope", "attention", "embeddings"], new Set(["tokenization", "attention", "embeddings"])), ["attention", "embeddings"]);
assert.deepEqual(cat.resolveRelated("x", undefined, new Set()), []);
assert.deepEqual(cat.GUIDE_PARTS.map((p) => p.numeral), ["I", "II", "III", "IV", "V"]);
```

- [ ] **Step 2: Add `"test:guide": "node tests/guide.mjs"` to `package.json`, run `npm run test:guide`.** Expected: FAIL (module not found).

- [ ] **Step 3: Implement both modules** with the signatures above.

- [ ] **Step 4: Run `npm run test:guide` and `npx tsc -b --noEmit`.** Expected: test exits 0, tsc prints nothing.

- [ ] **Step 5: Commit** `feat(guide): level and catalogue logic`.

---

### Task 2: Guide-only math in the MDX pipeline

**Files:**
- Modify: `vite.config.ts` (plugins)
- Modify: `package.json` / `package-lock.json`
- Modify: `tests/guide.mjs`

**Interfaces:**
- Produces: any `src/content/guide/*.mdx` compiles with `remark-gfm`, `[remark-math, { singleDollarTextMath: false }]` and `rehype-katex`. Every other `.mdx` compiles exactly as before.

- [ ] **Step 1: Add the failing test** to `tests/guide.mjs`. Use `compile` from `@mdx-js/mdx` (already installed with `@mdx-js/rollup`) with the same three plugins and options as the guide instance:

```js
const out = String(await compile("It costs $5 and $10.\n\n$$\nx^2\n$$\n", guideOptions));
assert.ok(out.includes("It costs $5 and $10."), "single $ stays text");
assert.ok(out.includes("katex") && !out.includes("$$"), "$$ block renders through KaTeX");
```

- [ ] **Step 2: Run `npm run test:guide`.** Expected: FAIL (`remark-math` not found).

- [ ] **Step 3: `npm install -D remark-math rehype-katex` and `npm install katex`.** Use current stable majors, and record the installed versions in the commit message.

- [ ] **Step 4: Split the `mdx()` plugin in `vite.config.ts` in two.** Keep the existing instance and add `exclude: /\/src\/content\/guide\//`. Add a second instance before `react()` with `include: /\/src\/content\/guide\/.*\.mdx$/` and the three plugins. Add one comment on why the math is scoped: issues 001 and 002 contain literal `$`. KaTeX runs at build time, so no `manualChunks` entry is needed.

- [ ] **Step 5: Run `npm run test:guide`, then `npm run build`.** Expected: the test passes. The build succeeds, and the prerender log still lists every existing route.

- [ ] **Step 6: Check that the issues are unchanged.** Run `grep -c '<math' dist/basis/002-five-dollar-quant/index.html`. Expected: `0`. The prerender strips `class`, so match the MathML element.

- [ ] **Step 7: Commit** `build(guide): scope remark-math and KaTeX to guide MDX`.

---

### Task 3: Content loader, SEO record and template

**Files:**
- Create: `src/lib/guideTopics.ts`
- Create: `src/lib/basisFormat.ts` (move `formatIssueDate` here)
- Modify: `src/lib/basisIssues.ts` (re-export `formatIssueDate`; skip slug `guide` with a `console.warn`)
- Modify: `src/lib/articleSeo.ts` (`ArticleSeo` gains `dateModified?: string` and `schemaType?: "Article" | "TechArticle"`; `buildArticleJsonLd` emits both, defaulting `@type` to `"Article"`)
- Modify: `src/vite-env.d.ts` only if the `*.mdx` declaration needs a `meta` export for the glob type (follow the existing `BasisModule` pattern; don't change it otherwise)
- Create: `src/content/guide/_template.mdx`

**Interfaces:**
- Consumes: `GuideMeta`, `sortGuideEntries` (Task 1).
- Produces, from `src/lib/guideTopics.ts`:
  - `type GuideTopic = GuideMeta & { slug: string; Body: ComponentType<Record<string, unknown>> }`
  - `const GUIDE_TOPICS: GuideTopic[]`: an eager glob of `/src/content/guide/[!_]*.mdx`. Files without `meta` are skipped with a warning, then the list is sorted.
  - `const guideTopicPath = (slug: string) => \`/basis/guide/${slug}\``
  - `function guideArticleSeo(topic: GuideMeta & { slug: string }): ArticleSeo` returns path `guideTopicPath(slug)`, title `` `${title} | BASIS Field Guide by ${SITE_OWNER_DISPLAY_NAME}` ``, headline `title`, description `dek`, `datePublished` and `dateModified` both `updated`, `schemaType` `"TechArticle"`, series `{ name: "BASIS Field Guide", path: "/basis/guide" }`.
- Produces, from `src/lib/basisFormat.ts`: `formatIssueDate(iso: string): string`, with the existing en-US behaviour unchanged.
- Template content: a meta block with every field, and one example each of `<Level only>`, `<Level from>`, `<Level upTo>`, `<WhatsNew>` with a dated item, a `$$` block inside `<Level only={4}>`, a figure (`![alt](/basis/guide/<topic>/fig-1.svg)`), and `## Sources`. An MDX comment at the top states the authoring rules: block-only `<Level>`; no equations or unexplained jargon at levels 1–2; every "new" claim dated and sourced; British spelling.

- [ ] **Step 1: Write the module, the moves and the template.** There's no unit test here because the glob only runs under Vite. Task 4's build and Task 5's dist check cover it.

- [ ] **Step 2: Run `npx tsc -b --noEmit && npm run test:guide`.** Expected: clean.

- [ ] **Step 3: Commit** `feat(guide): topic loader, article SEO and authoring template`.

---

### Task 4: The guide page, dial and level components

**Files:**
- Create: `src/components/basis/useInternalLink.ts` (moved verbatim from `Basis.tsx`)
- Create: `src/components/basis/BasisMasthead.tsx` (the `Masthead` from `Basis.tsx`, with a third bar link `Field Guide` → `/basis/guide`)
- Modify: `src/pages/Basis.tsx` (use both; on the index, under the hidden `h1`, add one line linking to the Field Guide)
- Create: `src/components/guide/GuideLevelContext.tsx`: `GuideLevelContext` (default `DEFAULT_GUIDE_LEVEL`), `Level`, `WhatsNew`
- Create: `src/components/guide/useGuideLevel.ts`
- Create: `src/components/guide/GuideDial.tsx`
- Create: `src/pages/Guide.tsx` and `src/pages/guide.css`
- Modify: `src/App.tsx` (routes)

**Interfaces:**
- Consumes: Task 1's level API, Task 3's `GUIDE_TOPICS`, `guideTopicPath`, `guideArticleSeo`, `formatIssueDate`, `GUIDE_PARTS`, `resolveRelated`.
- Produces:
  - `function Level(props: LevelRange & { children: ReactNode }): JSX.Element | null` renders `<div className="gd-level">{children}</div>` when `levelVisible` holds, otherwise `null`. `.gd-level { display: contents }`.
  - `function WhatsNew({ children }): JSX.Element` renders `<section className="gd-new" aria-labelledby="whats-new"><h2 id="whats-new">What's new</h2>{children}</section>`.
  - `function useGuideLevel(): { level: GuideLevel; setLevel: (l: GuideLevel) => void }`. The initial state is `DEFAULT_GUIDE_LEVEL`. One mount effect applies `?level=` through `parseGuideLevel` if it's valid, without writing storage. Otherwise it applies the stored value. `setLevel` writes storage in try/catch.
  - `function GuideDial({ level, onChange }: { level: GuideLevel; onChange: (l: GuideLevel) => void }): JSX.Element`. Use a `role="radiogroup"` with `aria-label="Reading level"`, four native `<input type="radio">` with visible labels, and arrow keys handled natively by the radios. Below 640px the labels collapse to `1–4` plus the current stop's label. It sticks to the top once scrolled past (`position: sticky`). The depth-hint line shows only at levels 1–2.
  - Routes `/basis/guide` and `/basis/guide/:topic` each render `<Suspense fallback={<RouteFallback />}><Guide /></Suspense>`, using `const Guide = lazy(() => import("@/pages/Guide"))`.

**Page behaviour** (`Guide.tsx`):
- Mount/unmount `data-basis-page` on `<html>`, like `Basis.tsx`. Import `./basis.css`, `./guide.css` and `katex/dist/katex.min.css`. Never import `@/lib/basisIssues`, because it would pull every issue into this chunk.
- Unknown topic → `<NotFound />`. `useArticleSeo(topic ? guideArticleSeo(topic) : null)`.
- **Index:** masthead, hidden `h1` (Global Constraints), a two-sentence intro, then `GUIDE_PARTS` that have published entries, each an `h2` (`Part I · How text becomes numbers`) over a `bas-list`-style list of title + dek.
- **Entry:** a caption `Field Guide · Part I · Updated <formatIssueDate(updated)>`, `h1` title, dek, `GuideDial`, then `<div className="bas-prose gd-prose" ref={proseRef}><GuideLevelContext.Provider value={level}><Body components={{ Level, WhatsNew }} /></GuideLevelContext.Provider></div>`, then `Related:` links (from `resolveRelated`, hidden when empty), then the previous/next pager in `GUIDE_TOPICS` order.
- **Scroll anchoring**, in `changeLevel(next)`:
  1. Among `proseRef.current.children`, excluding `.gd-level`, find the first element whose `getBoundingClientRect().bottom` is greater than the dial's bottom edge. Record it and its `top`.
  2. Call `setLevel(next)`.
  3. In a `useLayoutEffect` keyed on `level`, if an anchor was recorded, `window.scrollBy({ top: newTop - oldTop, behavior: "instant" })`, then clear it.
  4. If there's no anchor, do nothing.

- [ ] **Step 1: Do the masthead extraction and the `Basis.tsx` link.** Run `npm run build`. Expected: passes, and `/basis` renders the same apart from the new bar link and Field Guide line.
- [ ] **Step 2: Build the components, page and routes** with a throwaway `src/content/guide/zz-smoke.mdx`. It should contain shared text, one block per `only` level, a `$5` sentence and a `$$` block at level 4. Delete it before committing.
- [ ] **Step 3: Run `npx tsc -b --noEmit && npm run test:guide`.** Expected: clean.
- [ ] **Step 4: Check in the browser** with `preview_start` on the dev server (add a `.claude/launch.json` entry for `npm run dev` if there isn't one). Confirm each item:
  - `/basis/guide` lists the smoke entry under its part. `/basis/guide/` shows the same index.
  - The entry shows level 2 text only. Clicking each stop swaps the blocks with no reload. Level 4 shows typeset math. `$5` stays text.
  - Reload: the chosen level persists. `?level=4` overrides the stored level without changing it. `?level=9` and a hand-edited bad storage value (`localStorage.setItem("basis:guide-level","abc")`) both load at 2.
  - Scroll to mid-entry, switch 2→4→1: the shared paragraph at the top of the view stays put to within a few pixels. Measure with `javascript_tool` before and after.
  - `/basis/guide/nope` shows NotFound.
  - Arrow keys move the dial. `read_page` shows a radiogroup named "Reading level". The 375px viewport shows the collapsed labels and no horizontal scroll.
  - Console: no errors, no `validateDOMNesting` warnings.
- [ ] **Step 5: Delete the smoke file and commit** `feat(guide): field guide pages, reading-level dial and level blocks`.

---

### Task 5: SEO, prerender, sitemap, home index and dist checks

**Files:**
- Modify: `src/lib/seoMeta.ts`. Add `{ path: "/basis/guide", label: \`BASIS Field Guide, AI and language models explained by ${SITE_OWNER_FULL_NAME}\` }` to `SITE_INDEXABLE_ROUTES` after `/basis`. In `resolveSeoMeta`, add a branch for `/basis/guide` and `/basis/guide/*` before the `/basis` branch: title `` `BASIS Field Guide — AI explained at four levels | ${SITE_OWNER_DISPLAY_NAME}` ``, description `` `A field guide to AI and language models by ${SITE_OWNER_FULL_NAME}. Every entry reads at four levels, from no background to practitioner.` ``
- Modify: `src/entry-prerender.tsx`. `prerenderPaths()` appends `GUIDE_TOPICS.map((t) => guideTopicPath(t.slug))`. `prerenderPage()` uses `guideArticleSeo` when the path matches a topic, the same way it handles issues.
- Modify: `public/sitemap.xml`. Add `/basis/guide` (weekly, 0.9) and one `<url>` per published topic (monthly, 0.85, `lastmod` = `updated`).
- Modify: `src/lib/homeIndex.ts`. After the `basis` entry, add `{ id: "basis-field-guide", kind: "writing", title: "BASIS Field Guide", blurb: "AI and language models explained at four levels, from no background to practitioner", year: "2026", status: "ongoing", href: "/basis/guide" }`.
- Create: `tests/guide-dist.mjs` and the script `"test:guide:dist": "node tests/guide-dist.mjs"`.
- Modify: `CLAUDE.md`. Add a short "BASIS Field Guide (`/basis/guide`)" section after the BASIS section. It covers the content folder, the `<Level>` rules, guide-only math, the sitemap step for each new entry, and `npm run test:guide:dist`.

**`tests/guide-dist.mjs` asserts, against `dist/` after `npm run build`:**
- `dist/basis/guide/index.html` exists and contains `<title>BASIS Field Guide`.
- For every `src/content/guide/[!_]*.mdx`:
  - `dist/basis/guide/<slug>/index.html` exists.
  - Its article JSON-LD contains `"TechArticle"` and `"dateModified"`.
  - Its prerendered body (between the `<!--prerender:start/end-->` markers) contains no `<math` element. This is the hidden-text guard: math lives only at levels 3–4. The prerender strips `class` attributes, so match KaTeX's MathML, not its class names.
  - Its prerendered body has an `<input>` with `value="2"` and a `checked` attribute, in either order, so the dial prerenders at level 2.
  - `public/sitemap.xml` contains its URL.
- `public/sitemap.xml` contains `/basis/guide</loc>`.
- The set of `vendor-*` modulepreload hrefs in `dist/index.html` is exactly `vendor-react`, `vendor-analytics`, `vendor-motion`. No stylesheet linked from `dist/index.html` contains `KaTeX_`.
- `dist/basis/index.html` contains `href="/basis/guide"`.

- [ ] **Step 1: Write `tests/guide-dist.mjs`.** Run `npm run build && npm run test:guide:dist`. Expected: FAIL (no guide prerender yet).
- [ ] **Step 2: Make the SEO, prerender, sitemap, home index and CLAUDE.md changes.** Use a temporary topic so the per-topic checks have something to run on. Copy `_template.mdx` to `src/content/guide/zz-smoke.mdx` with the matching sitemap line. Delete both before committing.
- [ ] **Step 3: Run `npm run build && npm run test:guide:dist && npm run test:guide && npm run test:security`.** Expected: all pass. The prerender log lists `/basis/guide` and the smoke topic. Then prove the hidden-text guard can fail: move the smoke file's `$$` block outside its `<Level>`, rebuild, and confirm `test:guide:dist` fails on the `<math` check. Put it back afterwards.
- [ ] **Step 4: Run `npm run preview:headers` and open `/basis/guide/zz-smoke?level=4` in the browser pane.** Expected: KaTeX fonts load (`read_network_requests` shows `KaTeX_*.woff2` with status 200) and the console has no CSP errors.
- [ ] **Step 5: Remove the smoke topic and its sitemap line, rebuild, then commit** `feat(guide): prerender, sitemap, SEO and home index entry`. With no topics, `test:guide:dist`'s per-topic loop runs zero times. The index page still prerenders (its intro text clears the 200-character guard).

---

### Task 6: Pilot entry, Tokenization (checkpoint 1)

**Files:**
- Create: `src/content/guide/tokenization.mdx`
- Create: `public/basis/guide/tokenization/*.svg` (2–3 figures)
- Modify: `public/sitemap.xml`

**Content requirements** (from the spec's Content section, which is the authority):
- meta: `title: "Tokenization"`, `part: 1`, `order: 1`, `dek: "How text is cut into the pieces a model actually reads."`, `updated: "2026-12-01"` (or the day it's finished), `related: ["embeddings", "attention", "memory-layers"]`. Unpublished slugs drop out until those entries exist.
- The four levels follow the spec's level table:
  - Level 1: an analogy, readable in a few minutes, no jargon.
  - Level 2: terms defined on first use, no equations.
  - Level 3: BPE merges, vocabulary sizes of named 2025–2026 models, cost and multilingual trade-offs, glitch tokens.
  - Level 4: the BPE merge objective and pseudo-code, byte fallback, the tokenizer-free and learned-chunking line of work, open problems, with `$$` notation.
- **Verify before writing.** Check each What's new anchor against a primary source, using the links in the spec's research appendix plus fresh searches covering the last six months: ByteFlow, Aleph Alpha HAT (Mar 2026), converting tokenized models to tokenizer-free, Engram's n-gram tables. Apply the spec's verification-failure rule. Every specific number traces to `## Sources`.
- **Figures:**
  1. One sentence cut into tokens with IDs.
  2. A BPE merge sequence.
  3. Optionally, the same sentence's token count across two tokenizers.

  Draw them as hand-authored SVG: black hairlines, `#160bff` accent, `font-family` set to the BASIS system stack, and real alt text.
- Add the sitemap `<url>` for `/basis/guide/tokenization`.

- [ ] **Step 1: Research.** Write the list of verified What's new items with their primary URLs into the PR description draft. Drop anything that fails the rule.
- [ ] **Step 2: Write the MDX and figures.**
- [ ] **Step 3: Run `npm run build && npm run test:guide:dist && npm run test:guide`.** Expected: all pass, and the prerender log lists `/basis/guide/tokenization`.
- [ ] **Step 4: Read the entry in the browser at all four levels at 1280px and 375px.** Check that the level 1–2 text has no equation or undefined term, that the figures render, and that Related, the pager and Sources show. Take one screenshot per level for the PR.
- [ ] **Step 5: Commit** `content(guide): Tokenization`. Push the branch and open the PR, titled "BASIS Field Guide: infrastructure + Tokenization pilot". Its body holds the verified-sources list, the four screenshots, and the three calibration questions for AJ: length per level, where 2 ends and 3 begins, and how many `<Level>` blocks to use. Bind the PR with the ccd_pr tools. **Stop here until AJ has reviewed and set the calibration.**

---

### Task 7: The other nine entries (checkpoint 2, after AJ's calibration)

Each entry follows Task 6's recipe exactly: verify, write, figures, sitemap line, build plus both test scripts, read at four levels, commit `content(guide): <Title>`. It also applies AJ's calibration notes from the pilot review. Each entry is its own commit, so AJ can review them one at a time.

| Slug | Title | Part | Order | Notes beyond the spec's anchors |
| --- | --- | --- | --- | --- |
| `parsing` | Parsing | 1 | 3 | — |
| `attention` | Attention | 2 | 1 | — |
| `memory-layers` | Memory layers | 2 | 3 | — |
| `looped-models` | Looped models | 2 | 6 | GPT-6 Astra stays labelled as unconfirmed unless OpenAI has confirmed it by then |
| `pretraining` | Pretraining | 3 | 1 | — |
| `post-training` | Post-training | 3 | 4 | — |
| `distillation` | Distillation | 3 | 6 | — |
| `abliteration` | Abliteration | 5 | 2 | Mechanism and published maths only: no runnable code, no tool usage steps, no step-by-step procedure (spec anti-goal) |
| `watermarking` | Watermarking | 5 | 6 | Claims about Claude or Anthropic cite Anthropic's own pages only |

Orders follow the spec's topic list, so the second batch slots in without renumbering: Embeddings will be I-2, Mixture of experts II-2, and so on.

- [ ] **Step 1–9: One entry per step, in table order.** Each step ends with its commit and push, so the PR preview updates.
- [ ] **Step 10: Final whole-branch check.** Run `npm run build && npm run test:guide && npm run test:guide:dist && npm run test:security`. Check that every entry has two or more dated What's new items with sources. Update the PR description, then ask AJ for the final review. Nothing merges without AJ's sign-off.
