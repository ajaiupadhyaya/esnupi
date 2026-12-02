# BASIS Field Guide: design

Date: 2026-12-01. Status: draft for AJ's approval.

## Intent

A knowledge base on AI and large language models, published as a section of BASIS. Each topic has a **knowledge-level dial**, so the same entry reads at four depths, from "no background" to "practitioner".

Anyone can read it, but recruiters are the main audience. The guide has to leave them with two things at once:

1. AJ's knowledge of the field is deep, broad and current. The top of the dial and the dated "What's new" notes carry this.
2. AJ can explain it to anyone. The bottom of the dial, and the fact that the dial exists at all, carry this.

Recruiters come first. Many of them aren't technical, so the default view must not lose them, and the depth has to be obvious and one click away.

**Authorship.** Claude is the main author and drafts every entry at all four levels. AJ is the final reviewer and editor. The guide is published under AJ's name, like the rest of BASIS.

## Goals

- A new section at `/basis/guide` (index) and `/basis/guide/<topic>` (entries), in the BASIS visual language.
- A four-stop dial on every entry: **No background · Some familiarity · Technical · Practitioner**. It defaults to stop 2 and remembers the reader's choice across entries and visits.
- An authoring format where text shared by all levels is written once and only the parts that differ get a version per level.
- A dated **What's new** note on every entry, citing developments by month and year.
- Links between related entries.
- A **Sources** list at the end of every entry, with primary sources (papers, lab posts, model cards) wherever they exist.
- Prerendered and in the sitemap, like BASIS issues.
- **First batch: 10 entries** (listed under Content).

## Non-goals (this round)

- **The chat / RAG assistant and the guide character.** Deferred together. AJ will bring them back later.
- Interactive figures (e.g. a live tokenizer). Static SVG diagrams only.
- The second batch of 16 entries. They come later, a few at a time, through the same pipeline.
- Edits to existing BASIS issues (e.g. "see also" links from issues 010 and 011). Suggested as a follow-up only.

## Anti-goals (would be a failure even if it works)

- **Stale "new".** Calling something new when it's a year or more old. Every "new" claim gets a month and year and a source. Rumors and unconfirmed claims are labelled as such on the page.
- **Template look.** No cards, gradients, shadows, rounded boxes or icon grids. It must read as BASIS: system type, hairlines, the BASIS blue.
- **Factual errors in AJ's name.** Recruiters and engineers will read this. No numbers without a source, and no confident claims on contested points.
- **Losing non-technical readers at the door.** No equations or unexplained jargon at stop 2 or below.
- **Hidden keyword text.** Whatever crawlers get must be what a visitor sees at the default level (see SEO).
- **A how-to for removing safety training.** The Abliteration entry explains the mechanism and the research, including the math as published. It does not give runnable code, tool names with usage steps, or a step-by-step procedure for stripping refusals from a model.

## Constraints from the codebase

These come from `CLAUDE.md` and the current code, and the builder must respect them.

- **Routing.** `src/App.tsx` lazy-loads `Basis` for `/basis` and `/basis/:slug`. The guide needs routes `/basis/guide` and `/basis/guide/:topic`. React Router v7 ranks static segments above dynamic ones, so `/basis/guide` won't be swallowed by `/basis/:slug`. Still, no issue file may ever be named `guide.mdx`. Add a guard: `basisIssues.ts` skips or warns on a slug of `guide`.
- **MDX pipeline.** `@mdx-js/rollup` runs with `remark-gfm` only. The `@vitejs/plugin-react` include stays restricted to `.jsx/.js/.tsx/.ts`. Don't broaden it.
- **Math is scoped to guide files.** Practitioner-level text needs equations. Add `remark-math` + `rehype-katex` **only for `src/content/guide/**`**, via a second `mdx()` plugin instance with `include`/`exclude`. Issues 001 and 002 contain dozens of literal `$` signs, and a global math plugin would break them. Set `singleDollarTextMath: false` in the guide instance too, so math is always `$$…$$` or the `\(…\)` form, and a stray `$5` in guide prose stays text.
- **KaTeX CSS and fonts** must be bundled from the `katex` package (fonts self-hosted, which the CSP's `font-src 'self'` already allows). No remote `@import`, per `CLAUDE.md`. The CSS loads only in the guide's chunk, never on `/`.
- **Bundle.** The guide is its own lazy route chunk. Don't put guide MDX in the `Basis` chunk, which eagerly globs every issue. Check `dist/index.html` afterwards: the home page still modulepreloads only `vendor-react`, `vendor-analytics`, `vendor-motion`.
- **Bare route.** `/basis` is bare (no grain/vignette/cursor). `/basis/guide/*` must be too. Check the `isBare` branch in `SiteLayout` and how it matches paths. It sets `data-basis-page` on `<html>` for the light field, as `Basis.tsx` does.
- **SSR safety.** The prerender renders the app on the server. The dial's stored preference (localStorage) must be read in an effect, not during render. Every access is wrapped in try/catch.
- **Reduced motion.** Any animation on the dial or level change has a `prefers-reduced-motion` fallback.
- **One `h1` per page.** The entry title is the `h1`. On the index, the visible mark is a link and the page heading is visually hidden, same as the BASIS index.
- **Spelling.** BASIS uses British spelling (minimise, behaviour, normalised). The guide matches.

## Approaches considered

- **A. One MDX file per topic with level blocks inside (chosen by AJ).** Shared text is written once. Level-specific text sits in `<Level>` blocks. Switching levels is instant and keeps the reader's place. AJ reviews one file per topic and sees how the levels relate. Cost: raw files are denser to read.
- **B. Four MDX files per topic.** Each level is a standalone article. Easy to read one at a time, but shared text is copied four times and drifts. Switching levels is a page jump that loses your place, and review work roughly quadruples.
- **C. Structured data (TS/JSON) with four variants per section.** Strict and checkable, but long-form prose as data is awkward and reads like a template.

A was chosen because it fits how BASIS already works (MDX through the existing pipeline), and it's the only one where the dial feels like a dial.

## Design

### Content files

- Entries live in `src/content/guide/<topic>.mdx`. The filename is the URL slug. Files starting with `_` are ignored (a `_template.mdx` ships as the authoring model, like BASIS).
- A loader `src/lib/guideTopics.ts` mirrors `basisIssues.ts`: it globs the folder, reads `export const meta`, and sorts by part, then order.
- `meta` shape:

```ts
export const meta = {
  title: "Tokenization",
  part: 1,                 // I–V, see topic list
  order: 1,                // position within the part
  dek: "How text is cut into the pieces a model actually reads.",
  updated: "2026-12-01",   // ISO; shown on the page and used as dateModified
  related: ["embeddings", "attention"], // slugs; unknown or unpublished slugs are dropped silently
};
```

- An entry is published when its file exists. The index lists **only published entries**, with no "in preparation" placeholders. Rationale: a recruiter seeing 16 placeholders reads "unfinished". (Builder's/Claude's call, flagged for AJ.)

### The level blocks

Three MDX components are available in guide files without importing:

- `<Level only={n}>` shows at exactly level n.
- `<Level from={n}>` shows at level n and above.
- `<Level upTo={n}>` shows at level n and below.

Text outside any `<Level>` shows at every level. `only` takes a single number. `from` and `upTo` can be combined for a range.

**Rendering: conditional, not CSS.** `Level` reads the current level from context and renders its children or nothing. Consequences:

- The prerender (server render, level = default 2) outputs exactly what a default visitor sees. This answers the hidden-text anti-goal.
- Switching levels re-renders. To keep the reader's place, before the change record the first shared (unwrapped) block element whose top is in the viewport, and its offset. After the change, scroll so that element is back at the same offset. Instant (no smooth scroll), so reduced motion is honoured automatically.

Each heading inside an entry should exist at the levels where its section exists. Headings inside `<Level>` blocks are fine. The page needs no table of contents in v1.

### The What's new note

A `<WhatsNew>` component wraps a short dated section near the end of each entry, before Sources. It can contain `<Level>` blocks, so the plain version is one or two sentences and the practitioner version names models, papers and numbers. Every item inside names a month and year. Unconfirmed items say so in the text ("reportedly", "not confirmed by the lab").

### Sources

Each entry ends with `## Sources`, a plain Markdown list of links, shown at every level. Primary sources first. Every specific number or recent claim in the entry traces to one of them.

### The dial

- A labelled radio group of four stops: *No background · Some familiarity · Technical · Practitioner*. Arrow keys move between stops, and screen readers announce the group as "Reading level".
- **Placement.** Under the entry header. It becomes sticky at the top of the viewport once scrolled past. On narrow screens it collapses to the stop numbers 1–4 plus the current stop's label.
- **Default and persistence.** Default stop 2. The choice is saved in localStorage under `basis:guide-level` (try/catch, read in an effect) and applies to every entry.
- **The depth hint.** At stops 1 and 2, a one-line caption under the dial says the entry goes further ("Turn it up for the mechanics, the maths and the papers."). At stop 4 the caption is absent or changes. Exact copy is the author's.
- **Style.** BASIS vocabulary: mono caps label, hairline rule, BASIS blue for the selected stop, no rounded pill or slider thumb. The builder designs the exact look within these rules.

Optional, the builder may add: a `?level=n` URL parameter that sets the dial on load (overriding storage for that view), so AJ can link a recruiter straight to the practitioner version. Recommended but not required.

### Index page (`/basis/guide`)

- The BASIS masthead, with "Field Guide" added to the bar navigation, next to "All issues".
- A visually hidden `h1` ("BASIS Field Guide — AI and language models, explained at four levels, by AJ").
- A short intro: what the guide is, and that every entry has a dial.
- Published entries grouped under the five part headings, each line showing title + dek, in the style of the BASIS issue list.
- The BASIS issue index (`/basis`) gets one link to the Field Guide.

### Entry page (`/basis/guide/<topic>`)

```
← ajaiupadhyaya.com      All issues   Field Guide
BASIS
──────────────────────────────────────────────
FIELD GUIDE · PART I · UPDATED 1 DECEMBER 2026
Tokenization                                      ← h1
How text is cut into the pieces a model reads.    ← dek
READING LEVEL  [1 No background] [2 Some familiarity] [3 Technical] [4 Practitioner]
Turn it up for the mechanics, the maths and the papers.
──────────────────────────────────────────────
…entry body (levels applied)…
What's new (dated)
Sources
Related: Embeddings · Attention
← previous entry                    next entry →
```

The pager follows index order.

### SEO and prerender

- Add `/basis/guide` to `SITE_INDEXABLE_ROUTES` (`src/lib/seoMeta.ts`) and `public/sitemap.xml`. Add each entry to `prerenderPaths()` in `src/entry-prerender.tsx`, and to the sitemap.
- `resolveSeoMeta` gets a `/basis/guide` branch before the generic `/basis` one, with its own title and description.
- Each entry gets an article SEO record (title, description = dek, `dateModified` = `updated`, series "BASIS Field Guide"), built by one function shared by client and prerender, the same pattern as `basisArticleSeo`. Whether the JSON-LD type is `Article` or `TechArticle` is the builder's call.
- The prerendered copy is the default level only (see Level rendering).

### Home index

Add one entry for the Field Guide to `src/lib/homeIndex.ts`, next to the BASIS entry, linking to `/basis/guide`. (Claude's call, per CLAUDE.md "add new work there".)

## Content

### Levels: what each one is

| Stop | Reader | What the text does |
| --- | --- | --- |
| 1 No background | Never studied computing | Everyday analogies, no jargon, no maths, no code. Short. |
| 2 Some familiarity (default) | Reads tech news; many recruiters | A clear explainer. Terms are introduced and defined on first use. No equations. |
| 3 Technical | Engineer, CS student, technical recruiter | Mechanisms, real numbers, trade-offs, named models and papers. Light notation if it helps. |
| 4 Practitioner | ML engineer or researcher | Equations, pseudo-code, implementation detail, open problems, citations to specific results. |

Length scales with level. Stop 1 is meant to be read in a few minutes, and stop 4 can be long.

### Voice

The BASIS voice, as in issues 010 and 011: plain, direct, specific, numbers over adjectives, claims scoped to the evidence, British spelling, no hype words.

### Accuracy rules

- Every specific number and every claim about 2025–2026 developments cites a source in the entry's Sources list. Primary sources are preferred. Aggregator trackers can't be the only source for a claim.
- Contested or unconfirmed claims are labelled in the text (e.g. GPT-6 Astra's architecture is not confirmed by OpenAI).
- Before writing each entry, the author checks the primary sources for its What's new items, because the topic research came partly from secondary write-ups (links in the appendix). The author has live web access while drafting.
- **When an item can't be verified** (Claude's call): an item with a primary source (paper, model card, lab post, the vendor's own docs) ships. An item backed only by secondary sources ships only if two independent ones agree, and is labelled in the text ("reported by…", "not confirmed by the lab"). Numbers never come from aggregator trackers alone. Anything else is dropped. If an entry ends up with fewer than two verified What's new items, swap in another verifiable 2026 development before dropping the entry from the batch.
- **Claims about Claude or Anthropic** (e.g. the Watermarking entry) are held to primary sources only: Anthropic's own help-centre pages, model cards or research posts.

### The full topic list (26), by part

**I. How text becomes numbers:** Tokenization · Embeddings · Parsing
**II. Inside the model:** Attention · Mixture of experts · Memory layers · Long context and compressed attention · Looped models · Diffusion language models · Anatomy of a 2026 model
**III. Making a model:** Pretraining · Data and synthetic data · Fine-tuning · Post-training · Reasoning and practice environments · Distillation · Continual learning
**IV. Running a model:** Inference and quantization · RAG · Agents and tools
**V. Opening it up and breaking it:** Interpretability · Abliteration · Jailbreaks and prompt injection · Reward hacking and monitoring reasoning · Evaluation · Watermarking

### First batch (10)

| Entry | Part | What's new anchors (to verify against primary sources) |
| --- | --- | --- |
| Tokenization | I | Byte-level models with learned chunking reported at parity with BPE (ByteFlow, Aleph Alpha HAT, Mar 2026). Converting a tokenized model to tokenizer-free. N-gram lookup tables on tokens (Engram). |
| Parsing | I | Documents in (PDFs, tables, HTML into model-ready text), structured output out (JSON, schemas, constrained decoding). |
| Attention | II | KV sharing in Gemma 4 (Apr 2026). Compressed attention in DeepSeek V4 (Apr 2026). Gated sparse attention in Kimi K3.1 Pro (Nov 2026). NoPE throughout Kimi K3 (Jul 2026). |
| Memory layers | II | Engram paper (Jan 2026). In DeepSeek V4.1-Flash (Sep 2026). N-gram tables in Tencent Hy4-flash and Qwen3.8-Flash-Next (Nov 2026). |
| Looped models | II | Recurrent depth in Ouro (Sep), GLM-5.4 and Inkling 2 Mini (Nov 2026). GPT-6 Astra rumoured (Sep 2026, unconfirmed). Monitorability concerns (Oct 2026 paper; Nanda, Sep 2026). |
| Pretraining | III | "Pretraining is not plateauing" analysis (Nov 2026). Learning-rate schedules without decay. Scaling laws for compute vs memory (Engram's U-curve). |
| Post-training | III | Post-training as the main lever. RL environments as the bottleneck (Qwen, Kimi K3 persistent sandboxes, GLM-5.x). Character training. Reasoning-effort controls. |
| Distillation | III | Small single-purpose models (Jev, 2026) against general LLMs. Distilling reasoning traces. |
| Abliteration | V | Refusal direction (Arditi et al.). Multi-directional refusal (Mar 2026). Extended-refusal defence. Norm-preserving variants. Cross-architecture evaluation (Dec 2025). |
| Watermarking | V | Claude's statistical text watermark (rolled out around the EU AI Act's 2 Aug 2026 transparency rules). SynthID-Text lineage. Removal tools and researcher scepticism (Nature, 2026). |

"Training", one of AJ's must-haves, is covered by Pretraining and Post-training together.

### Figures

Static SVG diagrams, a few per entry where a picture explains more than prose (e.g. a sentence cut into tokens, attention as a grid, a loop of layers). They are drawn in the BASIS style (black hairlines, BASIS blue accent, system fonts), saved in `public/basis/guide/<topic>/`, and have real alt text describing what the figure shows.

## Review flow

Claude drafts on a feature branch and opens a PR. AJ reviews in the Vercel preview, at all four levels, and edits text directly in the MDX files or asks for changes. Nothing merges to `main` without AJ's sign-off.

Work comes in two checkpoints:

1. **Pilot.** The infrastructure plus one entry, Tokenization. AJ reads it at all four levels and sets the calibration: how long each level runs, where "Some familiarity" ends and "Technical" begins, and how many `<Level>` blocks an entry carries.
2. **The other nine**, written to the calibrated pilot.

### Byline

Entries carry AJ's byline and `buildArticleJsonLd` keeps AJ as author, as with BASIS issues. There is no "drafted with AI" note on the index or the entries (AJ's decision, 2026-12-01).

## Left to the builder

- Exact visual design of the dial, index and entry page, within the BASIS rules above.
- Component file layout (e.g. `src/pages/Guide.tsx` + `guide.css` with a `gd-` class prefix, or extending `Basis.tsx`). The guide must stay its own lazy chunk.
- The scroll-anchoring implementation.
- Whether to add `?level=n`.
- JSON-LD type.

## Appendix: research links (gathered 2026-12-01)

Starting points for the first batch. Primary sources are marked **(primary)**. The rest are secondary and need checking against a primary source before use.

- Architecture overview: [Raschka, Recent developments in LLM architectures](https://magazine.sebastianraschka.com/p/recent-developments-in-llm-architectures), [architecture gallery changelog](https://sebastianraschka.com/llm-architecture-gallery/changelog/), [Kimi K3 notes](https://sebastianraschka.com/blog/2026/kimi-k3-architecture-notes.html), [mHC explainer](https://sebastianraschka.com/llm-architecture-gallery/mhc/), [LatentMoE explainer](https://sebastianraschka.com/llm-architecture-gallery/latent-moe/), [NoPE explainer](https://sebastianraschka.com/llm-architecture-gallery/nope/)
- DeepSeek V4: [paper, arXiv 2606.19348](https://arxiv.org/abs/2606.19348) **(primary)**
- Engram: [Conditional Memory via Scalable Lookup, arXiv 2601.07372](https://arxiv.org/html/2601.07372v1) **(primary)**, [code](https://github.com/deepseek-ai/Engram) **(primary)**
- Looped models: [Raschka, GPT-6 Astra, looped transformers and hidden reasoning](https://magazine.sebastianraschka.com/p/gpt-6-astra-looped-transformers-and), [CoT monitorability of looped LMs, arXiv 2610.02741](https://arxiv.org/pdf/2610.02741) **(primary)**, [Reasoning with latent thoughts, arXiv 2502.17416](https://arxiv.org/pdf/2502.17416) **(primary)**. The GPT-6 Astra system card has not been retrieved yet; get it before writing.
- Tokenization: [ByteFlow, arXiv 2603.15953](https://arxiv.org/html/2603.15953v1) **(primary)**, [HAT family, arXiv 2603.03583](https://arxiv.org/html/2603.03583v1) **(primary)**, [BLT, arXiv 2412.09871](https://arxiv.org/html/2412.09871v1) **(primary)**
- Post-training / RL environments: [Hugging Face, RL environments in 2026](https://huggingface.co/blog/sergiopaniego/rl-environments-2026), [MiMo-V2.6, arXiv 2610.11959](https://arxiv.org/html/2610.11959v1) **(primary)**, [EnvFactory, arXiv 2605.18703](https://arxiv.org/html/2605.18703) **(primary)**, [Lambert's post-training talks](https://www.interconnects.ai/p/my-recent-talks-on-the-state-of-post)
- Pretraining: Raschka, "Pre-training is (still) not plateauing" (22 Nov 2026) and "Pre-Training Without Learning Rate Decay" (17 Nov 2026), on [his blog](https://sebastianraschka.com/blog/). Find the underlying OpenAI measurements.
- Distillation / specialist models: [The Batch on Jev](https://www.deeplearning.ai/the-batch/models-built-to-do-one-thing-well), [Raschka on Jev](https://magazine.sebastianraschka.com/p/classifier-history-and-jev). Find TypeSafe's own materials.
- Abliteration: [cross-architecture evaluation, arXiv 2512.13655](https://arxiv.org/html/2512.13655v2) **(primary)**, [extended-refusal defence, arXiv 2505.19056](https://arxiv.org/html/2505.19056v1) **(primary)**, [multi-directional refusal, arXiv 2603.22061](https://arxiv.org/html/2603.22061v1) **(primary)**, [safety pretraining under abliteration, arXiv 2510.02768](https://arxiv.org/html/2510.02768v1) **(primary)**. Arditi et al. (refusal direction) is the foundation.
- Watermarking: [How Claude marks AI-generated content](https://support.claude.com/en/articles/16266773-how-claude-marks-ai-generated-content) **(primary)**, [Nature on researcher scepticism](https://www.nature.com/articles/d41586-026-02503-7), [Watermarks without verification after the EU AI Act, arXiv 2609.09604](https://arxiv.org/html/2609.09604v1) **(primary)**
- Evaluation (second batch): [benchmark saturation, arXiv 2602.16763](https://arxiv.org/html/2602.16763), [METR suite saturation](https://www.lesswrong.com/posts/gfkJp8Mr9sBm83Rcz/we-re-actually-running-out-of-benchmarks-to-upper-bound-ai)
