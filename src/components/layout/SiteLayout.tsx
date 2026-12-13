import { SiteSeoHead } from "@/components/seo/SiteSeoHead";
import { loadSiteFonts } from "@/lib/siteFonts";
import { lazy, Suspense, useEffect } from "react";
import { Outlet, useLocation } from "react-router-dom";

/* Lazy so p5 and hydra-synth stay out of the home page's bundle. */
const HydraBackground = lazy(() => import("@/components/HydraBackground").then((m) => ({ default: m.HydraBackground })));
const P5MacBackground = lazy(() => import("@/components/P5MacBackground").then((m) => ({ default: m.P5MacBackground })));

export function SiteLayout() {
  const { pathname } = useLocation();

  /* The home page skips the Google families (its type is self-hosted, see main.tsx); every other route loads them. */
  useEffect(() => {
    if (pathname !== "/") loadSiteFonts();
  }, [pathname]);

  /** Classic Mac desktop uses p5 (one random sketch per visit). Only
   *  `/desktop` mounts `MacintoshDesktop`; other routes use opaque UIs
   *  so we skip the live wallpaper to save CPU/GPU. `/lab` uses Hydra instead. */
  const showP5Mac = pathname.startsWith("/desktop");
  const isLab = pathname.startsWith("/lab");
  const showHydra = isLab;

  /** Only /lab gets the readability scrim over Hydra. */
  const showScrim = pathname.startsWith("/lab");

  /** /film and the home page are bare fields — no grain, vignette, topo, JPEG
   *  artifact, or crosshair cursor. They carry their own texture. */
  const isBare =
    pathname === "/" ||
    pathname.startsWith("/film") ||
    pathname.startsWith("/basis") ||
    pathname.startsWith("/publications") ||
    pathname.startsWith("/resume");

  return (
    <div
      className="site-fusion-shell relative min-h-dvh text-foreground"
      data-bare={isBare ? "" : undefined}
    >
      <SiteSeoHead />
      {showP5Mac && (
        <div aria-hidden>
          <Suspense fallback={null}><P5MacBackground /></Suspense>
        </div>
      )}
      {showHydra && (
        <div aria-hidden>
          <Suspense fallback={null}><HydraBackground /></Suspense>
        </div>
      )}
      {!isBare && (
        <>
          <div className="site-fusion-topo" aria-hidden />
          <div className="site-fusion-jpeg" aria-hidden />
          <div className="site-film-vignette" aria-hidden />
          <div className="site-film-grain" aria-hidden />
        </>
      )}
      {showScrim && (
        <div
          className="pointer-events-none fixed inset-0 z-[1] bg-gradient-to-b from-background/30 via-background/55 to-background/90"
          aria-hidden
        />
      )}
      <div className="relative z-10">
        <Outlet />
      </div>
    </div>
  );
}
