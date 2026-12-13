# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
npm install        # install
npm run dev        # Vite dev server
npm run build      # tsc -b && vite build && node scripts/prerender.mjs  (type-check, Vite bundle, per-route HTML)
npm run preview    # serve dist/
```

There is no test runner and no lint script. `tsc -b` during `build` is the only static check — strict mode is on (`noUnusedLocals`, `noUnusedParameters`, `noFallthroughCasesInSwitch`, `noUncheckedSideEffectImports`). To type-check without bundling: `npx tsc -b --noEmit`.

`PUBLISH_CHECKLIST.md` enumerates content that must be replaced before going to production (Unsplash placeholders in `src/lib/projectsData.ts`, etc.). Check it before claiming production-ready.

## Environment

`vite.config.ts` accepts both `VITE_*` and `NEXT_PUBLIC_*` prefixes. All env vars are optional — every integration degrades to a no-op when its keys are absent:

- `VITE_CASE_STUDY_URL` — case study dashboard (in-desktop Browser + archive links)
- `VITE_SUPABASE_URL` + `VITE_SUPABASE_ANON_KEY` — shared photobook + visitor log (`hasSupabaseConfig` in `src/lib/supabaseClient.ts` gates this; if false, `supabase` is `null` and callers must check)
- `NEXT_PUBLIC_SUPABASE_URL` / `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` — aliases

Supabase schema lives in `supabase/*.sql` and must be applied manually in the SQL editor; there is no migration tooling.

## Architecture

### Routing layer (thin)

`src/App.tsx` is a small React Router shell. `Home` (`src/pages/Home.tsx`) is at `/`. `Home` is the only eager route. `MacintoshDesktop` (`/desktop`) and everything else (`/gallery`, `/film`, `/feltmoon`, `/photolab`, `/basis`, `/publications`) is `React.lazy` + `Suspense`, which keeps p5, hydra, xterm and Supabase out of the home page's bundle. **Never put a remote `@import` (e.g. fonts.googleapis.com) in any CSS file:** route CSS ships with lazy chunks, a failed remote `@import` makes Vite's CSS preload throw on networks that block the host, and the route lands in `ErrorBoundary`. That is what once forced the desktop to stay eager. Fonts load through `src/lib/siteFonts.ts` instead (see "Fonts and SEO"). Rooms opened from the desktop (`/gallery`, `/feltmoon`) send their "← desktop" links to `/desktop`; `/film` and `/photolab` link "← ajaiupadhyaya.com" to `/`. The whole tree is wrapped in `ErrorBoundary` → `RouteTransitionProvider` (GSAP route fades) → `LenisGsapProvider` (smooth scroll + GSAP registration, registered once in `main.tsx`).

`/film` (`src/pages/Film.tsx`) and `/` (`src/pages/Home.tsx`) opt out of the site's chrome: `SiteLayout` skips the grain/vignette/topo/JPEG overlays and the crosshair cursor for them (the `isBare` branch). For `/film`, and the page sets `data-film-page` on `<html>` while mounted so the field, overscroll, and scrollbars follow `prefers-color-scheme` instead of the site's dark-only tokens. It is the only light-capable surface on the site. Its lightbox portals into `<body>` and carries `data-lenis-prevent` — the attribute `LenisGsapProvider` checks — so global smooth scroll doesn't drive the page behind the overlay.

### Home page (`/`)

`src/pages/Home.tsx` + `src/pages/home.css` (all classes prefixed `ajh-`) + `src/components/home/` (`Signature`, `MonteCarloFigure`, `MosaicPhoto`). It is deliberately plain: DM Sans and DM Mono for text, Heuristica for titles (see Fonts below), no grain/vignette overlays, no gradients, no shadows, no rounded cards. Its look comes from five reference sites (brutalistwebsites.com/raw, arrc.site, stu-b-io.com, adamclarkecolour.com, fromouterspace.it); the header comment in `home.css` maps each feature to its reference. Don't "polish" it toward a template look.

- Content is data-driven: the work index renders `HOME_INDEX` from `src/lib/homeIndex.ts`, which combines `PROJECTS` (Works/Experiments, shared with the desktop's System Profiler; each links to its report on `/publications`, never to GitHub) with public GitHub repos, writing, and experience. Add new work there, taken from real READMEs/résumé; never invent entries, and list public repos only. The blue film section renders the files listed in `HOME_FRAMES` (in `Home.tsx`) from the photography manifest, captioned with each entry's title/location/blurb.
- The BASIS Field Guide is featured under the BASIS line (`src/components/home/FieldGuideFeature.tsx`, classes `ajh-guide`): a compact working copy of the guide's level dial over one real passage at each level, with links into the guide (the full entry list lives on `/basis/guide`, not here). The passages live in `src/lib/guideSample.ts`, copied verbatim from the entry; `npm run test:guide` fails if one stops matching the MDX, so re-copy them after editing that entry's section. The dial shares the guide's saved level (`useGuideLevel`). The blue panel's nav links the guide too, and `/basis` has a callout above the issues.
- OhCamel is featured right under the Field Guide (`src/components/home/OhCamelFeature.tsx`, classes `ajh-camel`, sharing the guide's `ajh-guide` skeleton): a schematic of the engine's dependency graph a reader can tick, and the engine's measured tick costs at 10/100/400 names. Graph and numbers live in `src/lib/ohcamelFigure.ts`, each number from OhCamel's `docs/engine.md`; `npm run test:ohcamel` pins them and checks a price tick never reaches covariance. The defaults (AAPL ticked, 400 names) are initial state so the prerender shows them.
- Both features start folded (kicker, title, links) so the page reads as a portfolio first; a "+" toggle (`FeatureDrawer.tsx`, classes `ajh-feature__`) opens the working figure. The folded body stays in the DOM, `inert` while closed, so it still animates and the prerender keeps it.
- `MosaicPhoto` draws the image into a canvas with the destination-rect form of `drawImage`. Don't switch to source-rect cropping: with `srcset`, `naturalWidth` is density-corrected and source-rect crops land on the wrong pixels.
- The page sets `data-home-page` on `<html>` while mounted (light background), the same pattern as `/film`.
- Every animation has a `prefers-reduced-motion` fallback; keep it that way.
- First-visit loading animation: `GaltonIntro` ("Fig. 0") is a full-screen overlay, portalled into `<body>`, in the panel blue. White hairlines string down the screen, then beads fall and stack into a real seeded `Binomial(n, ½)` sample (`n` up to 36 on wide screens, smaller on phones), so a bell curve builds itself. The handoff is a retraction, not a fade (modelled on deshaw.com, where the bead grid *is* the hero the headline lands on): the canvas takes over the blue and pulls it back into `.ajh-panel`'s box (from the right on desktop, from below on phones), the wires squeeze in with it, and the bell shrinks whole into Fig. 1's plate, then the overlay dissolves into the panel underneath. Meanwhile `html[data-ajh-intro]` goes `hold` → `reveal`, so the sheet's content rises in with a stagger on top of the retracting blue; the attribute clears itself once the stagger ends (and on unmount), because its `transition` rule would otherwise override the page's own. It plays once per session (`sessionStorage` key `ajh:galton-intro`). Reduced motion means it never mounts, and any wheel, key, pointer or touch input skips to a quicker handoff. Its `onReveal` redraws the signature as the sheet comes in. The overlay stays full-screen (transparent once the canvas holds the blue), so the click that skips it can't land on a link. If `.ajh-panel` isn't on screen it falls back to a plain fade.

### BASIS (`/basis`)

The research notes. `src/pages/Basis.tsx` + `basis.css` (classes prefixed `bas-`), same plain rules as the home page. Each issue is an MDX file in `src/content/basis/` exporting `meta` (`number`, `title`, `date`, optional `dek`, `topics`); `src/lib/basisIssues.ts` globs them (files starting with `_` are ignored, so `_template.mdx` never ships) and the issue renders at `/basis/<filename>`. MDX runs with `remark-gfm` so issues can use Markdown tables. `/basis` is bare like `/` and `/film`.

- The index is a library modelled on deshaw.com/library (`src/components/basis/BasisLibrary.tsx`, classes `bas-lib`/`bas-tag`): flat coloured topic tags that filter, "+ Expand all", and one row per issue (number, tags, date, reading time) over a "+" that opens the dek and a title that links to the issue, the part before its colon or question mark underlined. Folded deks stay in the DOM (`inert`), so the prerender keeps them.
- Topics are ids from `src/lib/basisTopics.ts` (label + one colour each, every colour ≥4.5:1 against white text). An unknown id is dropped with a console warning. Add a topic there rather than inventing one in an issue.
- Reading time comes from the `?reading-time` query, a small plugin in `vite.config.ts` like `?guide-meta`: it counts an issue's prose words at build time (230 a minute) and returns only the number, so no issue text reaches the index.

### BASIS Field Guide (`/basis/guide`)

A knowledge base on AI and language models where every entry reads at four levels (No background · Some familiarity · Technical · Practitioner; default 2, saved in localStorage `basis:guide-level`, overridable per view with `?level=n`). Design: `docs/superpowers/specs/2026-12-01-basis-field-guide-design.md`.

- One MDX file per entry in `src/content/guide/<slug>.mdx` exporting `meta` (`title`, `part` 1–5, `order`, `dek`, `updated`, optional `related` slugs). `src/lib/guideEntries.ts` globs `meta` eagerly through the `?guide-meta` query (metadata only, so the home page and `/basis` may import it), and `src/lib/guideTopics.ts` adds the bodies. The query is a small plugin in `vite.config.ts` that returns only the `export const meta = {…};` block, so keep it a plain literal closed by `};` on its own line. Each body is its own lazy chunk. `_template.mdx` is the authoring model and states the writing rules. Pages: `src/pages/Guide.tsx` + `guide.css` (prefix `gd-`, on top of `basis.css`), its own lazy chunk. Never import `basisIssues` into it.
- `<Level only|from|upTo={n}>` and `<WhatsNew>` are available in guide MDX without imports. `Level` renders or doesn't (never CSS-hidden), so the prerender holds exactly level 2. It is block-only: own lines, blank lines inside.
- Maths (`remark-math` + `rehype-katex`) runs only on guide files, via a second `mdx()` instance in `vite.config.ts`: issues 001–002 are full of literal `$`. Guide maths is `$$…$$` only. KaTeX renders at build time; `katex` is pinned to the version `rehype-katex` renders with, because the CSS must match the markup.
- A new entry needs its `<url>` in `public/sitemap.xml`. Then `npm run build && npm run test:guide:dist` (checks prerender, JSON-LD, sitemap, no maths in the default-level copy, and the home page's preloads). `npm run test:guide` covers the level and catalogue logic and the maths scoping.
- No issue may be named `guide.mdx` (`basisIssues.ts` skips it): `/basis/guide` is this route.

### Publications (`/publications`)

Reports on every Work and Experiment; there is no second list of Experiments, so a new one goes in `PROJECTS`, and an entry without a PDF reads "In preparation". `src/pages/Publications.tsx` + `publications.css` (classes prefixed `pub-`), same plain rules as the home page and BASIS, bare like them. **Works and Experiments never link straight to GitHub**: the home index links each one to `publicationHref(id)` (`/publications#<id>`), and each project's first `links` entry is a "Read the report" link to the same place, which the System Profiler renders. Arriving at `/publications#<id>` opens that entry and scrolls it to the top.

- A report is a PDF at `public/reports/<id>.pdf` plus `report: { src, date?, pages?, title?, abstract? }` on the project in `projectsData.ts`. No `report` → the entry reads "In preparation".
- Desktop browsers get the PDF inline in an `<iframe>`; touch devices, and browsers reporting `navigator.pdfViewerEnabled === false`, get a cover that opens the PDF on its own, because Android Chrome can't render PDFs in frames.
- `/reports/*` has its own header rule in `scripts/security-headers.mjs` (same-origin framing only, revalidating cache) and is excluded from the SPA rewrite, so a missing PDF is a 404 instead of the site rendering inside the frame. Run `npm run headers` after touching that script.
- The retired `/archive` route (the old project archive) 308-redirects here, from `redirects` in the same script, because Google still listed it. Retire a route the same way rather than letting it fall to the noindex not-found page.

### Résumé game (`/resume`)

The résumé sits behind a small tile-merging game: make a `WIN_VALUE` (512) tile and the PDF (`public/reports/ajai-upadhyaya-resume.pdf`) can be downloaded. Rules are pure functions in `src/lib/mergeGame.ts`; the page is `src/pages/Resume.tsx` + `resume.css` (prefix `rsm-`), same plain rules as the home page, bare, its own lazy chunk. The home panel links it as "Resume, win it" (no accents there: AJ prefers how it looks). A win is remembered in localStorage (`ajh:resume-unlocked`), so returning visitors get the links straight away; best score is `ajh:merge-best`. It's a playful gate, not access control: the PDF is a static file. Keep it out of the sitemap and `llms.txt`.

### The desktop (`/desktop`)

`src/components/desktop/MacintoshDesktop.tsx` (~1.2k lines) is the main interactive surface — a simulated Mac OS 8 desktop with draggable windows, icons, dock, menu bar, ambient audio, and overlays. Most "pages" on this site are panels rendered inside windows, not routes. When asked to add a feature, default to adding a panel/window unless the user explicitly wants a top-level route.

The window system has three coupled files — change them together:

- `desktopIconConfig.ts` — `WindowId` union + the desktop icon layout (which icons launch which windows).
- `windowRegistry.ts` — `AnyWindowId` extends `WindowId` with "secondary" windows (`sticky`, `minesweeper`, `aboutMac`, `controls`, `clock`, etc.) that have no desktop icon. `INITIAL` is the title + default size map; `DOCK_APPS` is the dock order; `MOBILE_EXTRA_APPS` adds extras for the iPhone shell.
- `MacintoshWindowPanelContent.tsx` — the switch that maps a window id to its panel component.

Panels live in `src/components/desktop/panels/` (content windows like Photobook, Photobooth, Scrapbook, MusicPlayer, VisitorLog) and `src/components/desktop/programs/` (toy apps like Clock, Notepad, Kaleidoscope, Slideshow, Typist). Overlays in `src/components/desktop/overlays/` are non-window decorations (cursor trails, dust motes, desktop pet, defrag screensaver, memory-leak gag, notifications).

### Mobile shell

`IphoneMobileShell` swaps in below a media-query breakpoint (`useMediaQuery`). It re-uses the same panel components but in a phone-grid launcher. Anything you add to `windowRegistry` should be sized/tested for both shells.

### Hydra background imperative bus

The live wallpaper is `hydra-synth` (`HydraBackground.tsx`) with random or authored "moods" from `lib/authoredHydraSketches.ts` and `lib/randomHydraSketch.ts`. To avoid prop-drilling a ref through the whole desktop, `src/lib/hydraStage.ts` exposes a **module-level imperative bus** (`pulse`, `invert`, `setMouse`, `setHueRotation`, `setPaused`, `setMood`, `setMatrix`, `setBlur`, `spinHue`, `setShaderLabEngaged`, `setShaderLabParams`). `HydraBackground` installs the real impl on mount; everything else (window-open feedback, project hover hue rotation, Konami code, Control Panels) calls the bus directly. When adding a new visual effect, extend `HydraStageImpl` and install in `HydraBackground` — don't pass refs.

**Current state:** `SiteLayout` only mounts `HydraBackground` on `/lab`, and that route no longer exists, so Hydra never runs and every bus call is a no-op; `/desktop` gets `P5MacBackground`. The Control Panels "Hydra Wallpaper" toggle and Shader Lab therefore do nothing visible until Hydra is mounted somewhere again (or removed, which would also let the CSP drop `'unsafe-eval'`). Both backgrounds are lazy imports in `SiteLayout`.

`P5MacBackground.tsx` is an alternate p5-based background. Hydra-synth needs the Vite shim `define: { global: "globalThis" }` (regl dep references Node's `global`) — don't remove.

### Fonts and SEO

- **Fonts.** The plain pages (home, BASIS and the Field Guide, Publications, the resume game, not-found) use the type of deshaw.com's library through open-licensed stand-ins: DM Sans and DM Mono for Apercu and Apercu Mono, and Heuristica, Utopia's OFL twin, for titles (BASIS index title leads, issue titles, home feature titles, Publications entry titles). All three are `@fontsource` packages imported in `src/main.tsx`, so they are self-hosted from the bundle, cost no request to another host, and each file loads only when a page uses it. The `--*-sans`, `--*-mono` and `--*-serif` variables at the top of each page's CSS hold the stacks, with Helvetica and system mono as fallbacks. Apercu itself needs a paid web licence from Colophon. The home page loads no Google families. Every other route uses the Google families in `src/lib/siteFonts.ts`, which `SiteLayout` injects as a non-blocking `<link>` when the route isn't `/`; if fonts.googleapis.com is blocked, the link removes itself and the fallback stacks stay. Don't add a Google Fonts `<link>` to `index.html` (it blocks the first paint of every page) or an `@import` to any CSS (see Routing).
- **SEO.** One real `h1` per page. `index.html` has a crawler and no-JS fallback (an `h1` plus site links) *inside* `#root`, which React replaces on mount. `/desktop` and the `/basis` index have visually hidden `h1`s. Don't add hidden keyword lists, off-screen copy or a `keywords` meta tag: Google treats hidden keyword text as spam and ignores the meta tag. Titles, meta and JSON-LD come from `SiteSeoHead` and `index.html`.
- **Prerender.** `npm run build` ends with `scripts/prerender.mjs`, which SSR-builds `src/entry-prerender.tsx` and writes `dist/<route>/index.html` for every `SITE_INDEXABLE_ROUTES` path and every BASIS issue (not `/desktop`). Each file has that route's title, meta, canonical and JSON-LD, taken from `resolveSeoMeta`, `buildStructuredDataGraph` and `basisArticleSeo`/`buildArticleJsonLd`, the same functions the client runs, plus the page's rendered markup, stripped to plain HTML, between the `<!--prerender:start/end-->` markers inside `#root`. The client still mounts with `createRoot`, not `hydrateRoot`, so it replaces that copy on its first render. The copy is visually hidden, so what visitors see before JS runs is exactly what they saw before (nothing can flash, and the Galton intro and GSAP still start the same way). It's the index.html fallback extended to the real page content, not keyword text. `dist/index.html` is the prerendered home page. The untouched shell is `dist/spa.html`, which the `vercel.json` rewrite serves for every path with no file of its own. A new indexable route needs an entry in `SITE_INDEXABLE_ROUTES` (and `public/sitemap.xml`). Code that runs during render must not touch `window`/`document` unguarded, or the prerender fails the build.

### MDX, photography, audio

- MDX (BASIS issues in `src/content/basis/`) is wired through `@mdx-js/rollup` only. The `@vitejs/plugin-react` `include` is explicitly restricted to `/\.(jsx|js|tsx|ts)$/` so babel doesn't touch `.mdx`. Don't broaden that include.
- Photography catalog: `src/photography/manifest.ts` + `library.ts` → `buildFilmPhotoLibrary()` → `FILM_PHOTO_ITEMS` in `windowRegistry.ts` (desktop Photos window) and `src/pages/Film.tsx` (the `/film` route). Photos are loaded via `import.meta.glob` with `?responsive` so `vite-imagetools` produces WebP/JPG variants at 1024/2048 widths (4 outputs per photo). AVIF was tried but sharp's AVIF encoder pushed the Vercel build past 10 min for 75 photos. WebP gives ~95% of AVIF's compression at ~10x the speed. Render with `<ResponsivePicture image={photo.image} />` from `@/components/ui/ResponsivePicture`. The one exception is `src/p5mac/p5starCollageSketch.ts` which uses `p.loadImage()` — that needs a plain URL, so `skyline3.jpg` is imported without `?responsive`.
- Two imagetools traps, both hit in production before:
  - `as=picture` returns `sources` as an **object keyed by format** (`{webp: srcset, jpeg: srcset}`), not an array. `src/types/imagetools.d.ts` is hand-written and does not validate against reality, so `tsc` cannot catch a wrong `ResponsiveImage` shape — a mismatch only surfaces as a runtime crash inside `ResponsivePicture`.
  - imagetools' `include` regex is matched **case-insensitively** only because `vite.config.ts` passes the `i` flag explicitly. Its default is case-sensitive, so a photo saved as `.JPG` silently bypasses the plugin and resolves to a plain URL string. Keep image filenames lowercase anyway.
- Local audio: `src/music/` (gitignored — `music/` in `.gitignore`). `ambientAudio.ts` runs site ambience; `retroMacSounds.ts` triggers UI chirps (icon select/open, trash empty, glitch burst, Konami fanfare). Both are gated by `controlSettings`.

### Path alias

`@/` → `src/`. Use it consistently. UI icon imports live at `@/assets/icons/...`; other assets at `@/assets/...` (e.g. `gpu_depreciation.mp4`). The old root-level `images/` directory is gone — don't reintroduce relative `../../images/...` paths.

### Persistence

Session/visit state is in `localStorage` via `lib/visitMemory.ts` (visit count, windows opened, secrets found, Konami used) and `lib/visitorIdentity.ts` (anonymous visitor name). Shared photobook + visitor log live in Supabase; callers must handle the `supabase === null` case. Realtime subscriptions in `lib/photobookStore.ts` must be cleaned up via `unsubscribeSharedPhotos`.

## Things to know before changing code

- Two of the most-edited files are large: `MacintoshDesktop.tsx` (~1.2k lines) and `macintosh-desktop.css` (~5k lines). Prefer adding to the existing file in the same section over creating a parallel file, unless you're carving out a self-contained module.
- `windowRegistry.INITIAL` must contain an entry for every `AnyWindowId` — TypeScript will enforce this; if you add a window id, add the title/size or the build breaks.
- `node_modules/`, `dist/`, and `.vercel/` are build/local state (the first two are gitignored) — code changes shouldn't touch them.
- Vendor chunks are configured in `vite.config.ts` (`build.rollupOptions.output.manualChunks`). New heavy deps belong in an existing or new `vendor-*` chunk; otherwise they land in the entry bundle. List the module path the app actually imports (`react-dom/client`, `@vercel/analytics/react`): a bare package name can resolve to a stub, leaving the real code in whichever chunk pulls it in first. After changing chunks or routes, check `dist/index.html`: the home page should modulepreload only `vendor-react`, `vendor-analytics` and `vendor-motion`.
- `vite-imagetools` is wired with a `defaultDirectives` callback that only activates on imports tagged `?responsive`. Other image imports pass through Vite's default asset handling unchanged.
- `HydraBackground` and `P5MacBackground` short-circuit on mobile (`max-width: 640px`) and `prefers-reduced-motion: reduce`. Don't reintroduce eager WebGL/p5 startup on those code paths.
