# Home page opening animation — inspired by deshaw.com

Date: 2026-11-27
Status: built 2026-11-27 (see "As built" at the end)

## What deshaw.com actually does

Studied on the live site at 1440×900 and at phone width. It is one `<canvas>`
(`BinaryGrid`) sitting `position: sticky` behind the hero. About 2 seconds in total:

| Time | What happens |
|---|---|
| 0–0.3s | Flat charcoal field, small wordmark only. Nothing moves. |
| 0.3–0.9s | ~22 thin blue hairlines draw down from the top edge, staggered, each with a soft fading tail, like wires being strung. |
| 0.9–1.8s | Solid blue circles drop onto the wires row by row from the top and settle like abacus beads. A bead marks a 1 and an empty stretch of wire marks a 0, so the screen fills with a binary pattern. |
| 1.8–2.2s | Nav and the headline ("We are the D. E. Shaw group…") fade in over the settled grid. |
| On scroll | The grid stays pinned. Beads shrink in proportion to scroll progress until only the hairlines are left, so the copy ends up on a quiet field. Beads under the nav panel are dimmed. |

Why it reads as classy: one colour on one ground; just two shapes (line and circle);
motion that follows physics (falling and settling) with no bounce, glow or particles;
it finishes in about two seconds and then stays still; the exit is driven by scroll, not
by a timer. Once it settles, it works as a texture rather than an effect.

## What we should and shouldn't take

**Take:** the grammar (hairlines, then beads, then content, then dissolve on scroll),
the restraint, the timing budget and the sticky dissolve.

**Don't take:** their charcoal plus their blue, their full-screen random binary field,
or their wordmark placement. That combination is the firm's brand identity, and a
recruiter in finance would recognise it straight away. Copying it reads as imitation,
not taste.

## Recommendation: "Fig. 0", a Galton board that draws itself

Use the same grammar but give it meaning that belongs to this site. The beads fall
through the hairlines and stack into a **binomial distribution**: a bean machine, with
the central limit theorem playing out in two seconds. For a financial-engineering
student whose reports are full of Monte Carlo figures, the first thing a visitor sees
is a probability experiment. That is a decision about content, not decoration.

It is in the site's own palette, inverted from D. E. Shaw's: **white hairlines and
white beads on the existing Klein blue (`#153bfa`)**, with the existing Archivo Black
name and Courier labels. It uses no new colours and no new fonts.

### Composition (desktop)

- The hero band grows from its current ~200px to about **58vh**, so the Work list
  starts just below the fold at 1440×900 and the first row's top edge stays visible.
  Recruiters still see right away that there is a list.
- The bead field spans the band full-bleed. The distribution's mean sits at about **68%
  of the width**, so the mound rises on the right and the name (bottom-left, as it is
  now) never collides with it. The tallest column reaches about 85% of the band height.
- Columns: 24 at desktop, 14 at ≤700px (bead diameter is about column pitch × 0.78,
  matching D. E. Shaw's tight packing). Draws: about 220 at desktop, 110 on phones.
- A Courier caption under the mound, 11–12px, in the same voice as the PDF reports:
  `Fig. 0 — 220 draws, Binomial(12, ½). Click to resample.`

### Timeline (target ≤ 2.2s; content readable by 0.6s)

| Time | Event |
|---|---|
| 0–0.1s | Blue field and header, as now. |
| 0.1–0.7s | Hairlines draw top to bottom, staggered 18ms from the centre column outward. Each one has a 40px gradient leading edge at `rgba(255,255,255,.22)` and settles to a 1px line at `.18`. |
| 0.35s | The name slides up (the existing GSAP `yPercent` reveal, kept as is). The tagline follows at 0.55s. |
| 0.5–1.9s | Beads fall. The emission rate ramps up (sparse, then dense), and the order is real seeded samples, so every visit looks slightly different but the shape is always a bell. Each bead falls along its wire with ease-in (gravity) and lands on its stack with a 2px settle and no bounce. |
| 1.9–2.2s | The caption fades in. The Work rows' existing `data-reveal` stagger takes over from here. |
| Scroll 0 → band height | The bead radius scales with `1 − progress`, the hairlines fade to `.08`, and the field is pinned while the band scrolls off. This is the D. E. Shaw exit, and it hands the page over to the Work list. |

### Interaction (small, optional)

- **Click or tap the field:** beads lift off in reverse order and re-fall with a new
  seed (about 1.2s). The caption's seed updates.
- **Hover a column (fine pointers only):** that column's count appears in the caption,
  e.g. `k = 7: 41 draws (18.6%)`. This is the same idea as the hover read-out on the
  report figures.

## Rules for the build

- **Never block content.** The name and links are real DOM from the first paint, and
  the canvas is decoration (`aria-hidden`). Any scroll, key or click during the intro
  skips straight to the settled frame.
- **Once per session.** Store a `sessionStorage` flag. Coming back to `/` within the
  session draws the settled frame instantly. Wrap the flag in try/catch.
- **`prefers-reduced-motion: reduce`:** draw the settled frame, with no fall and no
  scroll shrink. This matches how `HydraBackground`/`P5MacBackground` short-circuit.
- **Cheap:** a single 2D canvas (no WebGL, no p5) with DPR capped at 2. The rAF loop
  runs only during the intro and resample, and scroll redraws happen only while the
  band is in view (IntersectionObserver). No new dependencies: the loop is plain rAF
  and GSAP stays for the name reveal. About 3–4 KB added to the Portfolio chunk.
- **No layout shift:** the band has a fixed height in CSS before JS runs, and the
  canvas is `position: absolute; inset: 0` inside it.
- **Scroll source:** read `window.scrollY` inside rAF. `LenisGsapProvider` drives the
  native scroll position, so this stays in sync without subscribing to Lenis.
- **Route transitions:** start the intro on mount, after `RouteTransitionProvider`'s
  fade-in, so the two don't overlap when someone arrives from `/desktop`.

## Files

| File | Change |
|---|---|
| `src/components/home/GaltonField.tsx` | New. Canvas component: seeded sampler, layout from container size, intro timeline, scroll dissolve, resample, ResizeObserver. |
| `src/pages/Portfolio.tsx` | Wrap `.bp-hero` contents in the field band and render `<GaltonField />` behind the name. Add the caption. |
| `src/pages/portfolio.css` | Band height, the caption's `bp-fig` style, a phone breakpoint, and the reduced-motion rule. |
| `CLAUDE.md` | Add a short note under Architecture about the intro and its once-per-session and reduced-motion rules. |

## Verification

1. `npm run build`, then `npm run preview:headers` (port 4174, with the real CSP).
2. At 1440×900: capture frames at 0.3s, 0.8s, 1.4s and 2.2s, and check the name never
   overlaps the mound and the first Work row's top edge is visible.
3. At 375×812: check 14 columns, no horizontal scroll, and that the intro finishes in
   under 2.2s.
4. With reduced motion emulated, check that the settled frame appears immediately.
5. On reload in the same tab, check the settled frame shows with no replay. In a new
   tab, check it plays.
6. Check the console for CSP violations and a Lighthouse CLS of 0.

## Alternative (closer to the reference)

**A binary name field.** Use D. E. Shaw's full-bleed bead grid unchanged, but each row
is a byte of `AJ UPADHYAYA` in ASCII, and hovering a row shows the letter. It is nice
as an easter egg, but most visitors will never decode it, and it sits much closer to
D. E. Shaw's look. I'd only choose it if you want the texture more than the meaning.

## As built (2026-11-27)

These changes came out of browser testing at 375, 800, 1100, 1440 and 1920px:

- **Bead pitch is 28px on desktop and 24px on phones** (the plan said 40px and 26px). At 40px only about 45 beads fit, and the sample came out lumpy rather than bell-shaped. The smaller pitch fits 60–80 draws.
- **The mound measures the name instead of sitting at a fixed 68%.** It starts 24px right of the name's glyphs (found via the `data-galton-avoid` attribute). Below 1050px, the field moves above the name, the same as the phone layout. At about 800px, a fixed position put the mound on top of the name.
- **The mound's height is capped at 1.15 × its width**, so a tall window still draws a bell instead of a thin tower.
- **The name reveal keeps its existing timing** (0.08s). It was not moved to 0.35s.
