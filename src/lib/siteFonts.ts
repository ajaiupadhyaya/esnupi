/**
 * Google Fonts for every route except the home page (whose DM Sans, DM Mono and
 * Heuristica are self-hosted from the bundle; see main.tsx).
 *
 * Injected at runtime instead of linked from index.html or `@import`ed from CSS:
 *  - a `<link>` in index.html blocks the first paint of every page, home included;
 *  - an `@import` inside a lazy route's CSS breaks that route on networks that block
 *    fonts.googleapis.com (Vite's CSS preload sees the failed import and throws, and
 *    the route lands in ErrorBoundary).
 * A link added here is non-blocking, and if it fails the fallback font stacks stay in place.
 */
const GOOGLE_FONTS_HREF =
  "https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@400;500;600&family=Bebas+Neue&family=IBM+Plex+Mono:wght@300;400;500;600;700&family=La+Belle+Aurore&family=Playfair+Display:ital,wght@0,400;0,500;0,700;1,400;1,500&family=Public+Sans:opsz,wght@8..144,200;8..144,300;8..144,400;8..144,500;8..144,700&family=Special+Elite&family=VT323&display=swap";

let requested = false;

export function loadSiteFonts(): void {
  if (requested || typeof document === "undefined") return;
  requested = true;
  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = GOOGLE_FONTS_HREF;
  link.onerror = () => link.remove();
  document.head.appendChild(link);
}
