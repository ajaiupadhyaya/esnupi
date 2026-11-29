# Résumé sheet: design

Date: 2026-11-29. Size: small change (one new route, two links, one asset).

## Intent

Everything on the résumé is already somewhere on the home page, but recruiters
expect the traditional one-page document they can skim, save, or print. Give
them that from the home page, with an open and close that feel like picking up
a sheet of paper and putting it back.

## Goals

- A "Resume PDF" link in two places on the live home page (`src/pages/Home.tsx`):
  - the blue panel's nav, as a third item under Contact and BASIS, with the same dot;
  - the right-hand column (`.ajh-side`), under WRITING, inside the same sticky block.
- Both open `/resume`: the résumé shown as a page, plus Download PDF, Print, and close (✕).
- `/resume` also works as a link pasted straight into an application.

## Non-goals

- Fixing the résumé's content. The supplied `Resume.pdf` is a stand-in copy; swapping
  it later must be a file replacement plus one re-render, nothing more.
- Typst tooling in the repo.

## Anti-goals (it fails even if it works)

- The animation stops at a blank or grey box while something loads.
- The browser's PDF viewer chrome appears, or the page breaks on Android.
- Closing leaves a visitor stranded on a dead-end page.

## Approaches considered

- **A. Sheet lifts out (chosen).** A white sheet grows out of the clicked link while
  the field turns panel blue; the résumé fades in on it. Close reverses into the link.
  Looks like paper, renders the same everywhere. Costs the most to build.
- **B. Reuse the site's CRT-collapse transition (as BASIS does).** Consistent and nearly
  free, but it's a room-switch effect, not paper, and close is just Back.
- **C. Embed the PDF in an iframe.** Selectable text and zoom, but the viewer pops in
  after load, differs per browser, and Android can't frame PDFs. Breaks the feel.

AJ picked A.

## Design

**Asset.** The PDF goes in `public/reports/ajai-upadhyaya-resume.pdf`: `/reports/` is
already outside the SPA rewrite and has PDF headers, so a missing file 404s. For display, the
single page is rasterised to WebP at two widths (about 1275 and 2550 px, i.e. 1.5× and 3× of
US Letter at 850 px) and imported through Vite. Sizes come from the page's 8.5×11 ratio, so
the sheet's box is known before the image loads. A short script (or documented command) does
the rasterising, so a new résumé is one command.

**Open (from either link).** On a plain left click:
1. Measure the link's rect. A white sheet appears there in a fixed overlay above the page.
2. The sheet grows to its resting size and position (centred, letter ratio, fitted to the
   viewport) while a blue field (`--ajh-blue`) fades up behind it. Duration about 0.6 to 0.7 s,
   one smooth ease-out, no bounce.
3. When the sheet lands, navigate to `/resume`. That page renders the same sheet in the same
   place, so the handoff is invisible, and the résumé image fades in on it. The controls
   (Download PDF, Print, ✕) fade in last.

Modified clicks (cmd/ctrl/shift/middle) stay native and open `/resume` in a new tab. These
links must not go through `RouteTransition.goto`, which would play the CRT collapse.

**Close.** ✕, Esc, or the browser Back button:
- If the visitor arrived from the home page in this session, the sheet shrinks back to the
  rect of the link they clicked, the blue fades out, and the home page is underneath at the
  scroll position they left.
- If they landed on `/resume` directly, ✕ shrinks the sheet toward the panel's "Resume PDF"
  link position and goes to `/`.

**`/resume` page.** Lazy route like the others. Bare in `SiteLayout` (no grain, vignette or
crosshair cursor), panel-blue field, the sheet centred with a soft shadow. The sheet fits the
viewport height on desktop, so the whole page is visible at once. On phones it fits the width
and scrolls. A click on the sheet opens the PDF itself in a new tab. Download uses the
`download` attribute with filename `Ajai-Upadhyaya-Resume.pdf`; Print opens the PDF so the
browser prints the real document, not the web page.

**Accessibility and SEO.** The links are real `<a href="/resume">`. The page has one `h1`
("Résumé — Ajai Upadhyaya"), the image has a brief alt, and the PDF link is the accessible
full text. Focus moves into the page on open and back to the originating link on close.
`prefers-reduced-motion`: no growth animation, just an instant swap (a short fade at most).
Title and meta come through `SiteSeoHead`; add `/resume` to `sitemap.xml`.

**Phones (≤ 900 px).** The right-hand column is hidden there, so the panel link is the
entry point. Same animation from that link.

## Builder's calls

- Overlay mechanics: GSAP FLIP-style overlay (already a dependency) or React Router 7's
  `viewTransition`. Pick whichever makes the link-to-sheet morph smooth on Chrome, Safari and
  Firefox; fall back to the instant swap where unsupported.
- Rasteriser: anything reproducible (for example PyMuPDF in a throwaway venv, or headless
  Chrome). No new runtime dependency.
- How the home page restores scroll and focus on close.

## Calls I made (not discussed)

- `/resume` as the URL; the PDF lives under `/reports/`.
- Phones get the panel link only; no extra item in the inline filter row, where it would
  read as a filter.
- The sheet shows an image of the PDF rather than live text; the real PDF is one click away.
