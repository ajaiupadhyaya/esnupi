# Writing an esnupi publication

Every project on ajaiupadhyaya.com/publications has a PDF built from this folder. This file is the brief every writer works from. Read it all before starting, then read one finished example end to end: `private-credit-modeling/index.html` (a full report) and `machine-learning-investment-research/index.html`.

## Who reads these and what they must take away

The readers are recruiters, hiring managers and people in Ajai's professional network. Most skim the cover, the summary page and one figure. In that minute they should come away believing three things, because the evidence on the page shows them:

1. He can carry research from a question to a finding, including a negative one.
2. He finishes and ships working software.
3. He is highly technical: the specifics are real and he knows exactly what his systems do.

Underneath all three: he owns his work. It is organised, documented and honest about its limits.

## The honesty rules (non-negotiable)

- **Every number comes from the project.** Use saved outputs: results JSON/CSV, logs, notebook outputs, generated tables, docs with dated measurements, test runs. If you recompute something, recompute it from saved data and say so. Never invent, round optimistically, or carry over a README claim you could not confirm in a file. If two sources disagree, use the newer measured one and note the discrepancy.
- **Grade the evidence.** Say whether a result is real data, synthetic, a smoke test, a single seed, or a model assumption. The existing reports do this in a "Scope and grade of evidence" section. Copy that habit.
- **Negative results are results.** "No edge", "the study stopped itself" and "the model overstates its level" are findings. Do not soften them.
- **No hype.** Do not use: revolutionary, cutting-edge, state-of-the-art, leverage(s), seamless, robust (as filler), powerful, game-changing, unlock. Write plainly and specifically.
- **State limits plainly.** Not on the App Store, never deployed, single seed, synthetic data, small test window: say it.
- **Authorship.** Do not add or remove authorship claims. If a project's own docs carry an AI-assistance disclosure, carry one plain line of it into the colophon.

## Privacy and safety

- Never open, print or quote `.env` files, keys, tokens, credentials, `secrets.py`, `kaggle.json`, `data/.salt` and the like.
- No personal or family details. If a tool was built for a relative, describe the user generically ("a university instructor"). No friends' names, no home addresses, server hostnames, IPs, SSH details or private URLs.
- No raw licensed or third-party data (WRDS, Bloomberg text, Fama–French files, vendor pages, DeepFashion, journal PDFs). Aggregates, your own figures and short summary tables are fine.
- Screenshots: use only ones with no personal information. Check each image before you use it.
- Links: only link live URLs a visitor can actually use. Check each with `curl -sIL -m 15 <url>`; a 200 that lands on a login wall does not count. **Never link GitHub** (site rule); DOIs, SSRN, Zenodo, App Store and live demos are fine.
- **Source repos are read-only.** Do not modify, commit, `git pull` or create files in `~/Documents/<project>`. If you must run code (for example to regenerate a figure from saved data), copy what you need into `reports-src/<id>/_work/` (gitignored) and run it there. No network calls that need API keys. Prefer reading saved outputs over re-running.

## The three formats

All three share the cover, typography and components in `report.css`. Byline is always **Ajai Upadhyaya**. Date is **November 2026** unless the manifest says otherwise.

**Cover** (copy the markup from an existing report):
- kicker: `<span>{Report|Note|Technical brief} · {accession}</span><span>November 2026</span>`
- title (add class `long` if it wraps to 3+ lines), one-sentence subtitle, byline, abstract
- foot: `<span>esnupi · Publications · No. {serial}</span><span>ajaiupadhyaya.com/publications</span>`
- running title: `<style>:root { --running-title: "{short title}"; }</style>`
- colophon at the end: `Ajai Upadhyaya · esnupi Publications No. {serial} · November 2026 · Set in Charter, Archivo Black and Courier New.`

**Report** (research, 8–12 pages). Sections, numbered `01`, `02` … with `<h2><span class="n">01</span>Title</h2>`:
1. Summary: a lede paragraph, a 4-up `.stats` row, a `.findings` box with 3–5 numbered findings.
2. Scope and grade of evidence (table: stream / data / grade / supports).
3. Data. 4. Method (equations in `.eq` where they help). 5–6. Results, with figures and tables carrying the real numbers.
7. Robustness and limitations. 8. What would settle it / next steps.
Appendix: reproducibility (`.appendix dl`: source repo folder, key files, run dates, software), definitions.
Use `section class="major"` to start big sections on a new page where that reads better.

**Note** (short research, 3–5 pages): cover, Summary (lede + 3-up `.stats` + findings box), What was done, Result (1–3 figures), Limits and what it shows, colophon.

**Technical brief** (software, 4–7 pages): cover, then
1. Summary: what it is and who it is for in two plain sentences, a `.stats` row (tests, releases, frame rate, lines of code, live users… whatever is real and measured), and a findings-style box titled "What it does" or "Highlights".
2. The product: screenshots (`.shots` grid, add class `phone` for iPhone captures; `figure.bordered` for single desktop captures) with captions saying what the reader is looking at.
3. How it is built: a `.arch` box diagram plus a `.spec` list (language, frameworks, data, deployment).
4. Engineering notes: the 3–5 hardest problems and exactly how they were solved, with specifics from the code and docs (algorithms, file names, numbers). This section is what convinces a technical reader, so make it concrete.
5. Quality: tests (count them yourself, e.g. `grep -c "func test"` or the test runner's list), CI, measured performance, known gaps.
6. Status and limits: deployed or not, what is unfinished, honestly.

## Figures

- Charts: matplotlib with `from chartstyle import *` (put `sys.path.insert(0, str(Path(__file__).parents[1]))` first). Save as SVG with `save(fig, "fig/<name>.svg")` **and** also `fig.savefig("fig/<name>.png", dpi=220)` before closing, so the site can use a raster copy. Column width is `COL_W = 6.6` in. Palette: BLUE, ORANGE, AQUA; GREY only for baselines. Direct-label lines where possible.
- Put `charts.py` in `reports-src/<id>/`. It reads from the source repo by absolute path (`Path.home() / "Documents" / "<folder>"`) or from `_work/`. Run it with:
  `cd reports-src/<id> && PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg uv run --quiet --python 3.12 --with matplotlib --with pandas --with numpy python charts.py` (add `--with` for anything else you need).
- If the project already has good figures, you may reuse them (copy into `fig/`), restyled where possible. Every figure caption ends with `<span class="src">Source: <folder>/<path></span>`.
- Screenshots go in `reports-src/<id>/img/`.

## Build and check

From `reports-src/`:

```
./render.sh <id>     # → reports-src/<id>/<id>.pdf and public/reports/<id>.pdf, prints page count
./peek.sh <id>       # → reports-src/<id>/_peek/p01.png … and _peek/sheet.png
```

**Look at every page** (Read the PNGs) before you finish. Fix: text running off the page, figures split across pages, a heading alone at the bottom of a page, near-empty pages, tables too wide, illegible chart labels, overlapping annotations. Iterate until every page looks like it belongs next to `private-credit-modeling`.

## Site images

Export 1–3 images for the site (the Archive page and the publication entry) into `public/work/<id>/`:
- research: your best 1–2 figures (from the PNG copies); software: the best 2–3 screenshots.
- `uv run --quiet --with pillow python reports-src/media.py <src> public/work/<id>/<name>.webp --max 1600`
- Keep each under ~250 KB.

## What you hand back

Write `reports-src/<id>/entry.json`, exactly this shape (all strings plain text, no markdown):

```json
{
  "id": "<id from the manifest>",
  "title": "<short title for the site list, ≤ 48 chars>",
  "reportTitle": "<cover title if different from title, else omit>",
  "year": "<year the work was done, e.g. 2026>",
  "role": "<three focus areas joined with ' · ', e.g. 'Market microstructure · Forecast evaluation · Writing'>",
  "blurb": "<one factual sentence, ≤ 30 words, for small cards>",
  "wallText": ["<2–3 paragraphs, 50–110 words each, plain and specific: what, how, what it found or does>"],
  "tags": ["3–5 short tags"],
  "tools": ["4–8 real tools/languages actually used"],
  "status": "complete | ongoing",
  "links": [{ "label": "Live site", "href": "https://…", "kind": "demo | press | writeup | external" }],
  "report": { "src": "/reports/<id>.pdf", "date": "November 2026", "pages": 0, "title": "<cover title if different>", "abstract": "<70–90 words, the same register as the existing abstracts in src/lib/projectsData.ts: concrete numbers, honest caveat>" },
  "media": [{ "kind": "image", "src": "/work/<id>/<name>.webp", "alt": "<what the image shows>", "caption": "<short caption>", "layout": "full | wide | half | tall" }],
  "notes": "<anything Ajai should know: discrepancies, things you could not verify, privacy calls you made>"
}
```

## Files you may touch

Only `reports-src/<your id>/`, `public/reports/<your id>.pdf` and `public/work/<your id>/`. Do not edit `report.css`, `chartstyle.py`, the scripts, `src/`, or anyone else's folder. If you need a style the stylesheet lacks, add a small `<style>` block in your own `index.html`.
