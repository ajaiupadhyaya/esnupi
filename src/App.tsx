import { Analytics } from "@vercel/analytics/react";
import { ErrorBoundary } from "@/components/ErrorBoundary";
import { SITE_OWNER_FULL_NAME } from "@/lib/siteIdentity";
import { RouteTransitionProvider } from "@/components/layout/RouteTransition";
import { ResumeOverlayHost } from "@/components/resume/ResumeOverlayHost";
import { isResumeNavState } from "@/lib/resume";
import { SiteLayout } from "@/components/layout/SiteLayout";
import Home from "@/pages/Home";
import NotFound from "@/pages/NotFound";
// Eager: the sheet is already in the entry bundle via ResumeOverlayHost, and a lazy chunk
// would flash the dark fallback before a pasted /resume link paints.
import Resume from "@/pages/Resume";
import { lazy, Suspense } from "react";
import { Route, Routes, useLocation } from "react-router-dom";

/* Lazy so the desktop (and the p5, hydra, xterm and Supabase code it pulls in) stays off the
   home page. Safe only because no CSS in its chunk @imports a remote stylesheet; see siteFonts.ts. */
const MacintoshDesktop = lazy(() => import("@/components/desktop/MacintoshDesktop").then((m) => ({ default: m.MacintoshDesktop })));
const Basis = lazy(() => import("@/pages/Basis"));
const FeltMoon = lazy(() => import("@/pages/FeltMoon"));
const Film = lazy(() => import("@/pages/Film"));
const Gallery = lazy(() => import("@/pages/Gallery"));
const PhotoLab = lazy(() => import("@/pages/PhotoLab"));
const Publications = lazy(() => import("@/pages/Publications"));

function RouteFallback() {
  return <div aria-hidden style={{ minHeight: "40vh" }} />;
}

export default function App() {
  const location = useLocation();
  /* /resume opened from the home page keeps the home page mounted underneath the sheet. */
  const background =
    location.pathname === "/resume" && isResumeNavState(location.state) ? location.state.backgroundLocation : null;

  return (
    <ErrorBoundary>
      <div>
        <RouteTransitionProvider>
          <Routes location={background ?? location}>
            <Route element={<SiteLayout />}>
              <Route path="/" element={<Home />} />
              {/* The Mac desktop sim lives here now; "/" is the plain home page. */}
              <Route
                path="/desktop"
                element={(
                  <Suspense fallback={<RouteFallback />}>
                    {/* The desktop is all windows and icons, so its page heading is for screen readers only. */}
                    <h1 className="seo-visually-hidden">{SITE_OWNER_FULL_NAME} — desktop</h1>
                    <MacintoshDesktop />
                  </Suspense>
                )}
              />
              <Route
                path="/gallery"
                element={(
                  <Suspense fallback={<RouteFallback />}>
                    <Gallery />
                  </Suspense>
                )}
              />
              <Route
                path="/film"
                element={(
                  <Suspense fallback={<RouteFallback />}>
                    <Film />
                  </Suspense>
                )}
              />
              <Route
                path="/photolab"
                element={(
                  <Suspense fallback={<RouteFallback />}>
                    <PhotoLab />
                  </Suspense>
                )}
              />
              <Route
                path="/feltmoon"
                element={(
                  <Suspense fallback={<RouteFallback />}>
                    <FeltMoon />
                  </Suspense>
                )}
              />
              {/* Every Work and Experiment's report; /publications#<id> opens one. */}
              <Route
                path="/publications"
                element={(
                  <Suspense fallback={<RouteFallback />}>
                    <Publications />
                  </Suspense>
                )}
              />
              {/* The résumé as a page. Opened from the home page it's an overlay (see ResumeOverlayHost). */}
              <Route path="/resume" element={<Resume />} />
              {/* BASIS, the research notes: issue list and one issue per slug. */}
              {["/basis", "/basis/:slug"].map((path) => (
                <Route
                  key={path}
                  path={path}
                  element={(
                    <Suspense fallback={<RouteFallback />}>
                      <Basis />
                    </Suspense>
                  )}
                />
              ))}
              {/* A real "not found" page (noindex), not a redirect home: Google counts that as a soft 404. */}
              <Route path="*" element={<NotFound />} />
            </Route>
          </Routes>
          <ResumeOverlayHost />
        </RouteTransitionProvider>
        <Analytics />
      </div>
    </ErrorBoundary>
  );
}
