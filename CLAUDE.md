# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
npm install        # install
npm run dev        # Vite dev server
npm run build      # tsc -b && vite build  (TypeScript project-references build, then Vite bundle)
npm run preview    # serve dist/
```

There is no test runner and no lint script. `tsc -b` during `build` is the only static check — strict mode is on (`noUnusedLocals`, `noUnusedParameters`, `noFallthroughCasesInSwitch`, `noUncheckedSideEffectImports`). To type-check without bundling: `npx tsc -b --noEmit`.

`PUBLISH_CHECKLIST.md` enumerates content that must be replaced before going to production (Unsplash placeholders in `Gallery.tsx` and `FeltMoon.tsx`, etc.). Check it before claiming production-ready.

## Environment

`vite.config.ts` accepts both `VITE_*` and `NEXT_PUBLIC_*` prefixes. All env vars are optional — every integration degrades to a no-op when its keys are absent:

- `VITE_CASE_STUDY_URL` — case study dashboard (in-desktop Browser + archive links)
- `VITE_SUPABASE_URL` + `VITE_SUPABASE_ANON_KEY` — shared photobook + visitor log (`hasSupabaseConfig` in `src/lib/supabaseClient.ts` gates this; if false, `supabase` is `null` and callers must check)
- `NEXT_PUBLIC_SUPABASE_URL` / `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` — aliases

Supabase schema lives in `supabase/*.sql` and must be applied manually in the SQL editor; there is no migration tooling.

## Architecture

### Routing layer (thin)

`src/App.tsx` is a small React Router shell. `Portfolio` (the blue home page) at `/` is the only eager route; everything else (`/desktop`, `/publications`, `/archive`, `/gallery`, `/film`, `/inspiration`, `/photolab`, `/feltmoon`) is `React.lazy` + `Suspense`. Keep it that way: the home page's entry bundle should stay free of p5, xterm, Supabase and the desktop. The whole tree is wrapped in `ErrorBoundary` → `RouteTransitionProvider` (GSAP route fades) → `LenisGsapProvider` (smooth scroll + GSAP registration, registered once in `main.tsx`).

`/film` (`src/pages/Film.tsx`) is the one route that opts out of the site's chrome: `SiteLayout` skips the grain/vignette/topo/JPEG overlays and the crosshair cursor when `pathname` starts with `/film` (the `isBare` branch), and the page sets `data-film-page` on `<html>` while mounted so the field, overscroll, and scrollbars follow `prefers-color-scheme` instead of the site's dark-only tokens. It is the only light-capable surface on the site. Its lightbox portals into `<body>` and carries `data-lenis-prevent` — the attribute `LenisGsapProvider` checks — so global smooth scroll doesn't drive the page behind the overlay.

### Home page opening figure (`/`)

`src/pages/Portfolio.tsx` (the blue home page) opens with "Fig. 0", drawn by `src/components/home/GaltonField.tsx`. White hairlines string down the field, then beads fall and stack into a real seeded `Binomial(n, ½)` sample (a Galton board). As the hero scrolls away, the beads shrink back to bare wires. Click to resample; hovering a column shows its count. The design and its reasoning are in `docs/superpowers/specs/2026-11-27-home-intro-animation-design.md`.

- It is decoration only: the canvas and caption are `aria-hidden`, and the name and links stay real DOM from the first paint.
- The intro plays once per session (`sessionStorage` key `ajh:galton-intro`). A repeat visit, `prefers-reduced-motion`, or any input during the intro (wheel, key, pointer, scroll) shows the settled frame instead.
- The mound measures the text of the element marked `data-galton-avoid` (the `h1` name) and starts to its right. Below 1050px, CSS moves the field above the name instead and centres it with `--galton-mean: .5`. If you move or restyle the name, check that the two still don't collide at 1100px and 1440px.
- The draw count and bead size come from the field's size, and the layout is computed from the sample actually drawn, so a tall column always fits.

### Publications (`/publications`)

Every project's report lives on `/publications` (`src/pages/Publications.tsx`, styled on top of `portfolio.css` with `pub-` classes). **Project links never go straight to GitHub** — they go to `publicationHref(id)` (`/publications#<id>`), which opens that entry and scrolls it to the top on arrival. The home page Work list, the Archive and System Profiler link rows (via each project's `links`), and the Profiler's "Read the report" button all use it.

- The page is grouped into three sections (`ProjectSection`): **Research** (full reports), **Notes** (short reports) and **Software** (technical briefs on apps). `SECTIONS` in `projectsData.ts` names them; software entries also show their lead screenshot beside the abstract.
- **The `PROJECTS` array is generated.** Each project's copy, links, media and `report` live in `reports-src/<id>/entry.json`; order, section, desktop `kind`, serial (`index`, printed as "No." on the PDF cover) and accession live in `reports-src/catalog.json`. Run `python3 reports-src/build_catalog.py` to rewrite the block between the `<catalog:begin>`/`<catalog:end>` markers (`--check` lists missing entries, PDFs and images). Don't hand-edit that block. The generator prepends a "Read the report/note/brief" link and strips GitHub links.
- PDFs are built from HTML in `reports-src/<id>/` with headless Chrome: `reports-src/render.sh <id>` writes `public/reports/<id>.pdf`; `reports-src/peek.sh <id>` rasterises every page for checking. Shared style is `reports-src/report.css` (Klein blue, Archivo Black, Charter, Courier New) and `chartstyle.py` for matplotlib figures. `reports-src/BRIEF.md` is the writing brief (honesty and privacy rules, the three formats); `MANIFEST.md` records each piece's source folder. Site images for each project are WebP files in `public/work/<id>/`, made with `reports-src/media.py`.
- No `report` on a project → the entry reads "In preparation".
- Desktop browsers get the PDF inline in an `<iframe>`; touch devices (`(hover: hover) and (pointer: fine)` fails) get a cover that opens the PDF in the browser's own viewer, because Android Chrome can't render PDFs in frames.
- `/reports/*` has its own header rule in `scripts/security-headers.mjs` (same-origin framing only, revalidating cache) and is excluded from the SPA rewrite, so a missing PDF is a 404 instead of the site rendering inside the frame. Re-run `npm run headers` after touching that script.

### Desktop is the product

`src/components/desktop/MacintoshDesktop.tsx` (~1.2k lines) is the real application surface — a simulated Mac OS 8 desktop with draggable windows, icons, dock, menu bar, ambient audio, and overlays. Most "pages" on this site are panels rendered inside windows, not routes. When asked to add a feature, default to adding a panel/window unless the user explicitly wants a top-level route.

The window system has three coupled files — change them together:

- `desktopIconConfig.ts` — `WindowId` union + the desktop icon layout (which icons launch which windows).
- `windowRegistry.ts` — `AnyWindowId` extends `WindowId` with "secondary" windows (`sticky`, `minesweeper`, `aboutMac`, `controls`, `clock`, etc.) that have no desktop icon. `INITIAL` is the title + default size map; `DOCK_APPS` is the dock order; `MOBILE_EXTRA_APPS` adds extras for the iPhone shell.
- `MacintoshWindowPanelContent.tsx` — the switch that maps a window id to its panel component.

Panels live in `src/components/desktop/panels/` (content windows like Photobook, Photobooth, Scrapbook, MusicPlayer, VisitorLog) and `src/components/desktop/programs/` (toy apps like Clock, Notepad, Kaleidoscope, Slideshow, Typist). Overlays in `src/components/desktop/overlays/` are non-window decorations (cursor trails, dust motes, desktop pet, defrag screensaver, memory-leak gag, notifications).

### Mobile shell

`IphoneMobileShell` swaps in below a media-query breakpoint (`useMediaQuery`). It re-uses the same panel components but in a phone-grid launcher. Anything you add to `windowRegistry` should be sized/tested for both shells.

### Hydra background imperative bus

The live wallpaper is `hydra-synth` (`HydraBackground.tsx`) with random or authored "moods" from `lib/authoredHydraSketches.ts` and `lib/randomHydraSketch.ts`. To avoid prop-drilling a ref through the whole desktop, `src/lib/hydraStage.ts` exposes a **module-level imperative bus** (`pulse`, `invert`, `setMouse`, `setHueRotation`, `setPaused`, `setMood`, `setMatrix`, `setBlur`, `spinHue`, `setShaderLabEngaged`, `setShaderLabParams`). `HydraBackground` installs the real impl on mount; everything else (window-open feedback, project hover hue rotation, Konami code, Control Panels) calls the bus directly. When adding a new visual effect, extend `HydraStageImpl` and install in `HydraBackground` — don't pass refs.

**Current state:** `SiteLayout` only mounts `HydraBackground` on `/lab`, and that route no longer exists, so Hydra never runs and every bus call is a no-op. `/desktop` gets `P5MacBackground` instead. The Control Panels "Hydra Wallpaper" toggle and Shader Lab therefore do nothing visible until Hydra is mounted somewhere again (or removed, which would also let the CSP drop `'unsafe-eval'`).

`P5MacBackground.tsx` is an alternate p5-based background. Hydra-synth needs the Vite shim `define: { global: "globalThis" }` (regl dep references Node's `global`) — don't remove.

### Fonts, SEO, photography, audio

- **Fonts.** The home page and `/publications` use only the self-hosted `public/fonts/archivo-black.woff2` (a Latin subset made from `archivo-black.ttf` with `pyftsubset … --flavor=woff2`; it is preloaded in `index.html`) plus system Arial and Courier New. Every Google family lives in `src/styles/google-fonts.css`, which each other lazy route imports. Don't put a Google Fonts `<link>` back in `index.html`: it blocks the first paint of every page.
- **SEO.** One real `h1` per page. `index.html` has a crawler and no-JS fallback (an `h1` and site links) *inside* `#root`, which React replaces on mount. `/desktop` has a visually hidden `h1` in `App.tsx`. Don't add hidden keyword lists or off-screen copy: Google treats them as spam. Titles, meta and JSON-LD come from `SiteSeoHead` and `index.html`.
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
- Vendor chunks are configured in `vite.config.ts` (`build.rollupOptions.output.manualChunks`). New heavy deps belong in an existing or new `vendor-*` chunk; otherwise they land in the entry bundle. List the module path the app actually imports (`react-dom/client`, `@vercel/analytics/react`): a package's bare name can resolve to a stub, leaving the real code to land in whatever chunk pulls it in first. After changing chunks, check `dist/index.html` to see what's modulepreloaded.
- `vite-imagetools` is wired with a `defaultDirectives` callback that only activates on imports tagged `?responsive`. Other image imports pass through Vite's default asset handling unchanged.
- `HydraBackground` and `P5MacBackground` short-circuit on mobile (`max-width: 640px`) and `prefers-reduced-motion: reduce`. Don't reintroduce eager WebGL/p5 startup on those code paths.
