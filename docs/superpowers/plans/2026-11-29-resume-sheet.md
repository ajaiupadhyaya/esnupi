# Résumé Sheet Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Two "Resume PDF" links on the live home page open `/resume`, where a white letter-size sheet grows out of the clicked link onto a blue field, shows the résumé, and shrinks back into the link on close.

**Architecture:** `/resume` is a real route. When it's opened from the home page, React Router's background-location pattern keeps `Home` mounted underneath, and a portal overlay (`ResumeSheet`) runs the FLIP animation with GSAP. When it's opened directly, the same component renders as a standalone page. An `ResumeOverlayHost` in `App` keeps the sheet mounted long enough to play its exit, whether the close came from ✕, Esc or the browser's Back button. The résumé is shown as a pre-rendered WebP of the PDF. The PDF itself is served from `/reports/`.

**Tech Stack:** React 19, React Router 7, GSAP 3 (already in the entry bundle), Vite, PyMuPDF via `uv run` for the one-off rasterising.

**Spec:** `docs/superpowers/specs/2026-11-29-resume-sheet-design.md`

## Global Constraints

- Branch `feat/resume-sheet`, cut from `origin/main` at `2f2377a`, which is what's live. Don't touch `feat/home-relaunch` or `Portfolio.tsx`; they aren't on this branch.
- The repo has no test runner and no linter (see CLAUDE.md). Each task's gate is `npx tsc -b --noEmit`, then `npm run build`, then the browser checks listed for that task, run against `npm run preview:headers` (port 4174, real CSP).
- No new npm dependencies. PyMuPDF is used only through `uv run --with`, never added to the repo.
- PDF URL: `/reports/ajai-upadhyaya-resume.pdf`. Download filename: `Ajai-Upadhyaya-Resume.pdf`.
- Page ratio is US Letter: height = width × 11 / 8.5.
- Link text is exactly `Resume PDF`. In the side column it inherits that column's uppercase style.
- Blue field = the home page's `--ajh-blue`. Sheet is plain white, no border radius, with a soft shadow.
- Motion: sheet grows in 0.65 s with `power3.out`; blue field fades in over 0.45 s; image fades in over 0.3 s after the sheet lands (or on load, if that's later); controls fade in 0.25 s after that. Exit: image and controls fade out in 0.15 s, then the sheet shrinks in 0.5 s with `power3.inOut` while the blue fades out over 0.4 s.
- `prefers-reduced-motion: reduce`: no growth and no shrink. Enter and exit are instant.
- The home links must not go through `RouteTransition.goto`, which would play the CRT collapse. Modified clicks (cmd, ctrl, shift, alt, middle button) stay native.

## Review Focus

1. **Double-click on a link before the overlay mounts** should open one sheet and push one history entry. Guard: ignore the click if the path is already `/resume`. (Task 3, step 6)
2. **Resizing the window while the sheet is open** should refit the sheet. No stale FLIP transform should leave it off-centre. (Task 3, step 6)
3. **Back pressed mid-enter animation** should kill the enter timeline and shrink from wherever the sheet is, with no jump. (Task 3, step 6)
4. **Landing directly on `/resume` on a phone, then ✕** should go to `/` without the Galton loading intro playing over the closing sheet. (Task 3, step 6)
5. **The image is slow or fails to load:** the white sheet still appears, the alt text is present, and clicking the sheet or Download still reaches the PDF. (Task 2, step 5)

---

### Task 1: Résumé assets

**Files:**
- Create: `scripts/render-resume.py`
- Create: `public/reports/ajai-upadhyaya-resume.pdf` (copied from `~/Downloads/Resume.pdf`)
- Create: `src/assets/resume/resume-1275.webp`, `src/assets/resume/resume-2550.webp`
- Add to commit: `docs/superpowers/specs/2026-11-29-resume-sheet-design.md`, this plan

**Interfaces:**
- Produces: the three files above at those exact paths. Later tasks import the WebPs as `@/assets/resume/resume-1275.webp` and `@/assets/resume/resume-2550.webp`.

- [ ] **Step 1: Write `scripts/render-resume.py`.** Usage: `uv run --with pymupdf --with pillow scripts/render-resume.py <input.pdf>`. It copies the input to `public/reports/ajai-upadhyaya-resume.pdf`. It renders page 1 at widths 1275 and 2550 px (zoom = width / page width in points) and saves both as WebP, quality 88, to `src/assets/resume/`. It exits non-zero if the PDF has more than one page or isn't 8.5 × 11 in (±1 pt). The top docstring says to run it again whenever the résumé changes.
- [ ] **Step 2: Run it.** `uv run --with pymupdf --with pillow scripts/render-resume.py ~/Downloads/Resume.pdf`. Expected: three files written; WebPs are 1275×1650 and 2550×3300.
- [ ] **Step 3: Check the output.** Use `python3 -c` with Pillow via `uv run --with pillow` to print sizes, and view `resume-1275.webp` with the Read tool. Expected: sharp, uncropped page; each WebP under 600 KB.
- [ ] **Step 4: Commit.**

```bash
git add scripts/render-resume.py public/reports/ajai-upadhyaya-resume.pdf src/assets/resume docs/superpowers
git commit -m "feat(resume): résumé PDF, rendered page images, and design + plan"
```

### Task 2: Standalone `/resume` page

**Files:**
- Create: `src/lib/resume.ts`
- Create: `src/components/resume/ResumeSheet.tsx`, `src/components/resume/resume.css`
- Create: `src/pages/Resume.tsx`
- Modify: `src/App.tsx` (route), `src/components/layout/SiteLayout.tsx:23-27` (`isBare` gains `pathname.startsWith("/resume")`), `src/lib/seoMeta.ts` (a `/resume` entry shaped like `/film`'s), `public/sitemap.xml` (`https://ajaiupadhyaya.com/resume`)

**Interfaces:**
- Produces, in `src/lib/resume.ts`:
  - `RESUME_PDF_HREF = "/reports/ajai-upadhyaya-resume.pdf"`, `RESUME_DOWNLOAD_NAME = "Ajai-Upadhyaya-Resume.pdf"`, `RESUME_RATIO = 11 / 8.5`
  - `type ResumeOrigin = "panel" | "side"`
  - `type ResumeNavState = { backgroundLocation: Location; origin: ResumeOrigin }` (`Location` from `react-router-dom`)
  - `type ResumeExitState = { resumeExit: ResumeOrigin }`
  - `type SheetRect = { left: number; top: number; width: number; height: number }`
  - `fitSheet(vw: number, vh: number): SheetRect`. Top bar is 56 px. Above 900 px: gutter 24 px, and the sheet is the largest letter-ratio box inside `(vw − 48) × (vh − 56 − 24)`, centred horizontally, with its top at 56. At 900 px and below: gutter 16 px, width = `vw − 32`, height = width × ratio, top = 56. The page scrolls.
  - `originSelector(origin: ResumeOrigin): string` → `[data-resume-origin="<origin>"]`
  - `preloadResumeImage(): void`. Creates an `Image` with the same `srcset`/`sizes` as the sheet; does nothing after the first call.
  - `printResume(): void`. Loads the PDF in a hidden same-origin iframe and calls `contentWindow.print()` on load. If that throws, or the iframe hasn't loaded within 4 s, it opens `RESUME_PDF_HREF` in a new tab instead.
- Produces `ResumeSheet` props: `{ mode: "page" | "overlay"; origin: ResumeOrigin | null; phase: "enter" | "exit"; onClose: () => void; onExited?: () => void }`. In this task only `mode="page"`, `phase="enter"` is wired up, with no animation.

- [ ] **Step 1: Write `src/lib/resume.ts`** with the exports above.
- [ ] **Step 2: Write `ResumeSheet` and its CSS.**
  - The root is a fixed, full-viewport blue layer (`data-lenis-prevent`, `overflow-y: auto`) holding a top bar and the sheet. The top bar is 56 px of white monospace text on the blue: the `h1` "Résumé — Ajai Upadhyaya" on the left, then `Download PDF` (`<a download={RESUME_DOWNLOAD_NAME}>`), `Print` (button → `printResume`) and `✕` (button, `aria-label="Close résumé"` → `onClose`) on the right.
  - The sheet is an `<a href={RESUME_PDF_HREF} target="_blank" rel="noopener">` absolutely positioned at `fitSheet(innerWidth, innerHeight)`, recomputed on `resize`. Inside it is an `<img srcSet="… 1275w, … 2550w" sizes="<sheet width>px" alt="Ajai Upadhyaya's résumé, one page. Opens the PDF.">`, which starts at opacity 0 and gets `data-loaded` on load (opacity 1, 0.3 s).
  - Esc calls `onClose`. In page mode only, it also sets `document.title` via the SEO meta.
- [ ] **Step 3: Write `src/pages/Resume.tsx`.** It renders `<ResumeSheet mode="page" origin={null} phase="enter" onClose={…} />`. For now `onClose` calls `navigate("/")`; Task 3 replaces it. Register `/resume` in `App.tsx` the same lazy way as `/film`. Then add the `isBare`, SEO meta and sitemap edits.
- [ ] **Step 4: Type-check and build.** `npx tsc -b --noEmit && npm run build`. Expected: no errors, and `dist/assets` contains both hashed WebPs.
- [ ] **Step 5: Browser check.** On `preview:headers`, at 1440×900 and at 390×844, load `/resume` and check:
  - blue field, top bar and sheet visible; no grain and no crosshair cursor
  - at 1440×900 the whole page is visible without scrolling; on the phone size it's full width and scrolls
  - Download fetches `Ajai-Upadhyaya-Resume.pdf` (200, `application/pdf`)
  - clicking the sheet opens the PDF; the console shows no CSP errors
  - ✕ and Esc go to `/`
  - **Review Focus 5:** block the WebP request with the network tools and reload. The white sheet and alt text still show, and the sheet link still opens the PDF.
- [ ] **Step 6: Commit.** `git commit -m "feat(resume): /resume page with the sheet, download and print"`

### Task 3: Home links, overlay, and the lift/return animation

**Files:**
- Create: `src/components/resume/ResumeOverlayHost.tsx`, `src/components/resume/useSheetMotion.ts`
- Modify: `src/App.tsx`, `src/pages/Home.tsx`, `src/pages/home.css`, `src/components/resume/ResumeSheet.tsx`, `src/pages/Resume.tsx`

**Interfaces:**
- Consumes: everything Task 2 produces from `src/lib/resume.ts`, and `ResumeSheet`.
- Produces: `useSheetMotion(sheetRef, contentRefs, { phase, origin, onExited }): void`, plus the app-level behaviour below.

- [ ] **Step 1: Background location in `App.tsx`.** Read `location.state` as `Partial<ResumeNavState>`. When `pathname === "/resume"` and `backgroundLocation` is set, render `<Routes location={backgroundLocation}>`; otherwise render `<Routes>` as now. Render `<ResumeOverlayHost />` right after `<Routes>`, inside `RouteTransitionProvider`.
- [ ] **Step 2: `ResumeOverlayHost`.** It keeps `{ origin, phase } | null`.
  - Opens with phase `"enter"` when a background location appears.
  - Switches to `"exit"`, still rendered, when the background location disappears (Back, or ✕ calling `navigate(-1)`).
  - Also enters `"exit"` with the given origin when it arrives on `/` with `ResumeExitState`. That's the close from a direct landing.
  - Clears on `onExited`.
  - Portals `<ResumeSheet mode="overlay" …>` into `document.body`.
  - While shown, sets `overflow: hidden` on `html` and `body` and restores the old values afterwards, the same way `src/pages/FilmLightbox.tsx` does.
  - In overlay mode, `onClose` is `navigate(-1)`.
- [ ] **Step 3: `useSheetMotion` (GSAP, FLIP).**
  - The sheet sits at its fitted rect with `transform-origin: 0 0`. Enter does `gsap.from(sheet, { x, y, scaleX, scaleY })`, starting from the origin element's `getBoundingClientRect()` relative to the fitted rect. The blue layer goes from opacity 0 to 1.
  - Image and controls fade per Global Constraints.
  - Exit runs the reverse toward the origin element's current rect, then calls `onExited`.
  - If the origin element is missing or has a zero-size rect (for example the side column, hidden at 900 px and below), fall back to: enter = rise 24 px plus fade; exit = fade.
  - Under reduced motion, set the final state immediately, and on exit call `onExited` synchronously.
  - Keep the running timeline in a ref and `kill()` it before starting another.
- [ ] **Step 4: Home links (`Home.tsx`, `home.css`).**
  - Add a third `<li>` to `.ajh-nav ul`: an `<a href="/resume" data-resume-origin="panel">` with an `ajh-dot` and the text `Resume PDF`.
  - Give `FilterList` an optional `children` that renders after its items. Pass the side variant `<li className="ajh-filter__resume"><a href="/resume" data-resume-origin="side">Resume PDF</a></li>`, styled like the filter buttons with a 14 px top margin.
  - Both links call `openResume(origin)`. On a plain left click it runs `preventDefault`, then `navigate("/resume", { state: { backgroundLocation: location, origin } })`. It returns early if the path is already `/resume`, or if the click is modified.
  - Both links call `preloadResumeImage` on `pointerenter`, `focus` and `touchstart`.
- [ ] **Step 5: Closing from a direct landing (`Resume.tsx`).** `onClose` sets `sessionStorage["ajh:galton-intro"] = "1"`, so the intro won't play over the closing sheet. Then it calls `navigate("/", { replace: true, state: { resumeExit: "panel" } })`. Focus: on open, move focus to ✕; on exit, focus the origin link.
- [ ] **Step 6: Type-check, build and browser check.** `npx tsc -b --noEmit && npm run build`, then on `preview:headers`:
  - **1440×900:** scroll the home page halfway and click the side link. The sheet grows from the link, the image fades in, then the controls. ✕ shrinks it back into that link and the home page is at the same scroll position.
  - Repeat from the panel link, closing with Esc and then with the browser Back button.
  - **390×844:** the panel link animates the same way. The side link is hidden.
  - **Direct `/resume`, then ✕:** the sheet shrinks toward the panel link on `/` and the Galton intro does not play (Review Focus 4).
  - Cmd-click a link: opens a new tab with no animation.
  - **Review Focus 1:** a double-click opens one sheet; after close, Back leaves `/` with no stray `/resume` entry.
  - **Review Focus 2:** resize to 1100 px wide while open; the sheet refits and stays centred.
  - **Review Focus 3:** press Back 200 ms after clicking; the sheet shrinks from where it was, with no jump.
  - With reduced motion emulated, open and close are instant.
  - The console shows no errors and no CSP violations.
  - Take screenshots of mid-open and fully open for AJ.
- [ ] **Step 7: Commit.** `git commit -m "feat(resume): Resume PDF links lift the sheet out of the home page and back"`

### Task 4: Docs and final pass

**Files:**
- Modify: `CLAUDE.md` (a short "Résumé sheet (`/resume`)" section under Architecture)

- [ ] **Step 1: Write the CLAUDE.md section.** Cover:
  - where the PDF and WebPs live
  - how to swap the résumé: `uv run --with pymupdf --with pillow scripts/render-resume.py <pdf>`
  - the background-location overlay, and that the home links bypass `RouteTransition.goto`
  - `ResumeOverlayHost` owns the exit animation, including the Back button
- [ ] **Step 2: Run the final build and check the Vercel config.** `npm run build`, then `npm run headers:check`. Expected: no changes needed to `vercel.json`, since `/reports/` is already excluded from the SPA rewrite.
- [ ] **Step 3: Commit.** `git commit -m "docs: résumé sheet notes in CLAUDE.md"`
