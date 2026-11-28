import { SiteSeoHead } from "@/components/seo/SiteSeoHead";
import { lazy, Suspense } from "react";
import { Outlet, useLocation } from "react-router-dom";

const HydraBackground = lazy(() => import("@/components/HydraBackground").then((module) => ({ default: module.HydraBackground })));
const P5MacBackground = lazy(() => import("@/components/P5MacBackground").then((module) => ({ default: module.P5MacBackground })));

export function SiteLayout() {
  const { pathname } = useLocation();

  /** Classic Mac desktop uses p5 (one random sketch per visit). `/desktop` mounts `MacintoshDesktop`; other routes use opaque UIs
   *  so we skip the live wallpaper to save CPU/GPU. `/lab` uses Hydra instead. */
  const showP5Mac = pathname.startsWith("/desktop");
  const isLab = pathname.startsWith("/lab");
  const showHydra = isLab;

  /** Only /lab gets the readability scrim over Hydra. */
  const showScrim = pathname.startsWith("/lab");

  /** /film and /inspiration are bare fields — no grain, vignette, topo, JPEG artifact, or
   *  crosshair cursor. The photographs carry the page on their own. The home
   *  page and /publications bring their own grain. */
  const isBare = pathname === "/" || pathname.startsWith("/film") || pathname.startsWith("/inspiration") || pathname.startsWith("/publications");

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
