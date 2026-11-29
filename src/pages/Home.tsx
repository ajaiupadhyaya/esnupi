import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { ParticleFigure } from "@/components/home/ParticleFigure";
import { GaltonIntro } from "@/components/home/GaltonIntro";
import { MosaicPhoto } from "@/components/home/MosaicPhoto";
import { Signature } from "@/components/home/Signature";
import { useRouteTransition } from "@/components/layout/RouteTransition";
import { BASIS_ISSUES, formatIssueNumber } from "@/lib/basisIssues";
import { preloadResumeImage, type ResumeNavState, type ResumeOrigin } from "@/lib/resume";
import { HOME_INDEX, INDEX_SECTIONS, type IndexEntry, type IndexKind } from "@/lib/homeIndex";
import {
  SITE_OWNER_EMAIL,
  SITE_OWNER_GITHUB,
  SITE_OWNER_LINKEDIN,
  SITE_OWNER_SUBSTACK,
} from "@/lib/siteIdentity";
import { buildFilmPhotoLibrary } from "@/photography/library";
import "./home.css";

/** Frames shown on the blue RAW-style sheet, in order. Filenames from ./photography/images. */
const HOME_FRAMES = [
  "newjpmg.jpg",
  "nyc subway.jpg",
  "schoooolbus.jpg",
  "nyc2026.jpg",
  "cornernyc.jpg",
  "lovethisplace.jpg",
];

const LIBRARY = buildFilmPhotoLibrary();
const FRAMES = HOME_FRAMES.map((f) => LIBRARY.find((p) => p.file === f)).filter(
  (p): p is NonNullable<typeof p> => Boolean(p),
);

type Filter = "all" | IndexKind;
const FILTERS: { id: Filter; label: string }[] = [
  { id: "all", label: "All" },
  ...INDEX_SECTIONS.map((s) => ({ id: s.kind, label: s.label })),
];

const STATUS_SUFFIX: Record<NonNullable<IndexEntry["status"]>, string> = {
  complete: "",
  ongoing: ", ongoing",
  idea: ", idea",
  upcoming: ", coming soon",
};

const LATEST_BASIS = BASIS_ISSUES[0];

function FilterList({
  filter,
  counts,
  onPick,
  className,
  children,
}: {
  filter: Filter;
  counts: Record<Filter, number>;
  onPick: (f: Filter) => void;
  className: string;
  /** Extra items after the filters (the side column's "Resume PDF" link). */
  children?: ReactNode;
}) {
  return (
    <ul className={`ajh-filter ${className}`}>
      {FILTERS.map((f) => (
        <li key={f.id}>
          <button type="button" aria-pressed={filter === f.id} onClick={() => onPick(f.id)}>
            {f.label}
            <sup>{counts[f.id]}</sup>
          </button>
        </li>
      ))}
      {children}
    </ul>
  );
}

/** A plain click goes through the site's route transition; modified clicks stay native. */
function useInternalLink() {
  const routeTransition = useRouteTransition();
  return useCallback(
    (path: string) => (e: React.MouseEvent<HTMLAnchorElement>) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
      e.preventDefault();
      routeTransition.goto(path);
    },
    [routeTransition],
  );
}

/**
 * "Resume PDF": a plain click opens /resume over the home page (the sheet grows out of this
 * link). It deliberately skips the route transition, which would play the CRT collapse.
 */
function useResumeLink() {
  const navigate = useNavigate();
  const location = useLocation();
  return useCallback(
    (origin: ResumeOrigin) => ({
      href: "/resume",
      "data-resume-origin": origin,
      onPointerEnter: preloadResumeImage,
      onFocus: preloadResumeImage,
      onTouchStart: preloadResumeImage,
      onClick: (e: React.MouseEvent<HTMLAnchorElement>) => {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
        e.preventDefault();
        if (window.location.pathname === "/resume") return;
        const state: ResumeNavState = { backgroundLocation: location, origin };
        navigate("/resume", { state });
      },
    }),
    [navigate, location],
  );
}

export default function Home() {
  const go = useInternalLink();
  const resumeLink = useResumeLink();
  const [filter, setFilter] = useState<Filter>("all");
  const [contactOpen, setContactOpen] = useState(false);
  const [sigRun, setSigRun] = useState(0);
  const contactRef = useRef<HTMLDivElement>(null);

  /* Light field behind the page (the shell is dark-only), same trick as /film. */
  useEffect(() => {
    const el = document.documentElement;
    el.setAttribute("data-home-page", "");
    return () => el.removeAttribute("data-home-page");
  }, []);

  const counts = useMemo(() => {
    const c = { all: HOME_INDEX.length } as Record<Filter, number>;
    for (const s of INDEX_SECTIONS) c[s.kind] = 0;
    for (const e of HOME_INDEX) c[e.kind] += 1;
    return c;
  }, []);

  const openContact = useCallback(() => {
    setContactOpen((open) => {
      const next = !open;
      if (next) {
        window.setTimeout(() => contactRef.current?.scrollIntoView({ behavior: "smooth", block: "center" }), 60);
      }
      return next;
    });
  }, []);

  return (
    <div className="ajh-root">
      {/* First-visit loading animation; redraw the signature once it has faded. */}
      <GaltonIntro onDone={() => setSigRun((r) => r + 1)} />
      <a className="ajh-legacy" href="/desktop" onClick={go("/desktop")}>
        Old desktop version
      </a>

      {/* ── Blue panel: the PSD's left column ───────────────────────────── */}
      <aside className="ajh-panel">
        <div>
          <p className="ajh-mark" onMouseEnter={() => setSigRun((r) => r + 1)}>
            AJ
          </p>
          <p className="ajh-cap">
            Financial Engineering, 2027
            <br />
            <a href="https://www.ajaiupadhyaya.com">http://ajaiupadhyaya.com</a>
          </p>
        </div>

        <ParticleFigure />

        <nav className="ajh-nav" aria-label="Sections">
          <ul>
            <li>
              <button type="button" aria-expanded={contactOpen} aria-controls="ajh-contact" onClick={openContact}>
                <span className="ajh-dot" aria-hidden />
                Contact
              </button>
            </li>
            <li>
              <a href="/basis" onClick={go("/basis")}>
                <span className="ajh-dot" aria-hidden />
                BASIS
              </a>
            </li>
            <li>
              <a {...resumeLink("panel")}>
                <span className="ajh-dot" aria-hidden />
                Resume PDF
              </a>
            </li>
          </ul>
        </nav>
      </aside>

      {/* ── White sheet ─────────────────────────────────────────────────── */}
      <main className="ajh-sheet">
        <div className="ajh-main">
          <Signature runKey={sigRun} className="ajh-sig" />
          <h1 className="ajh-h1">2027 Financial Engineering Graduate</h1>
          <div className="ajh-roles">
            <p>
              <b>Previous roles</b> Accounting, Financial Management, Software Development, Dev-Ops
            </p>
            <p>
              <b>Relevant experience</b> Actuary/Quantitative Finance, Investment Banking, Corporate Accounting,
              Machine Learning, Computer Vision
            </p>
          </div>

          <a className="ajh-basis" href="/basis" onClick={go("/basis")}>
            <b>BASIS</b> Research notes.{" "}
            {LATEST_BASIS
              ? `${formatIssueNumber(LATEST_BASIS.number)}: ${LATEST_BASIS.title}`
              : `${formatIssueNumber(1)} coming soon`}{" "}
            →
          </a>

          <FilterList filter={filter} counts={counts} onPick={setFilter} className="ajh-filter--inline" />
          {INDEX_SECTIONS.map((section) => {
            const entries = HOME_INDEX.filter((e) => e.kind === section.kind);
            const out = filter !== "all" && filter !== section.kind;
            return (
              <section key={section.kind} className="ajh-section" aria-label={section.label}>
                <h2 className={`ajh-h2${out ? " is-out" : ""}`}>
                  {section.label}
                  <sup>{entries.length}</sup>
                </h2>
                <ul className="ajh-index">
                  {entries.map((e) => {
                    const text = (
                      <>
                        <i>{e.title}</i> {e.blurb.replace(/\.$/, "")}
                        {e.status ? STATUS_SUFFIX[e.status] : ""}. {e.year}
                      </>
                    );
                    const internal = e.href?.startsWith("/");
                    return (
                      <li key={e.id} className={out ? "is-out" : undefined}>
                        {!e.href ? (
                          <span>{text}</span>
                        ) : internal ? (
                          <a href={e.href} onClick={go(e.href)} tabIndex={out ? -1 : undefined}>
                            {text}
                          </a>
                        ) : (
                          <a href={e.href} target="_blank" rel="noopener noreferrer" tabIndex={out ? -1 : undefined}>
                            {text}
                          </a>
                        )}
                      </li>
                    );
                  })}
                </ul>
              </section>
            );
          })}

          <div className="ajh-contact" ref={contactRef}>
            <button
              type="button"
              className="ajh-plus"
              aria-expanded={contactOpen}
              aria-controls="ajh-contact"
              onClick={() => setContactOpen((o) => !o)}
            >
              <span aria-hidden>+</span> Contact
            </button>
            <div id="ajh-contact" className={`ajh-drawer${contactOpen ? " is-open" : ""}`}>
              <div>
                <p>May 2027, Financial Engineering, Virginia Commonwealth University, Richmond, VA</p>
                <p>Previously, Computer Science and Economics, University of Virginia, Charlottesville, VA</p>
                <p className="ajh-bio-name">
                  <b>AJ</b>
                </p>
                <p>A student who lives and works in Richmond, Virginia.</p>
                <p>
                  <a href={`mailto:${SITE_OWNER_EMAIL}`}>{SITE_OWNER_EMAIL}</a>
                </p>
                <p>
                  <a href={SITE_OWNER_LINKEDIN}>LinkedIn</a> <a href={SITE_OWNER_GITHUB}>GitHub</a>{" "}
                  <a href={SITE_OWNER_SUBSTACK}>Substack</a>
                </p>
              </div>
            </div>
          </div>
        </div>

        <aside className="ajh-side" aria-label="Filter works">
          <FilterList filter={filter} counts={counts} onPick={setFilter} className="ajh-filter--side">
            <li className="ajh-filter__resume">
              <a {...resumeLink("side")}>Resume PDF</a>
            </li>
          </FilterList>
        </aside>

        {/* ── The RAW page: film frames on blue ─────────────────────────── */}
        <section className="ajh-film" aria-label="Film photographs">
          <div className="ajh-film__grid">
            {FRAMES.map((photo, i) => (
              <MosaicPhoto key={photo.id} photo={photo} n={i + 1} />
            ))}
          </div>
          <p className="ajh-cap ajh-film__foot">
            {LIBRARY.length} frames on 35mm and 110, scanned at home.
            <br />
            <a href="/film" onClick={go("/film")}>
              http://ajaiupadhyaya.com/film
            </a>
          </p>
          <p className="ajh-cap ajh-film__colophon">
            ©{new Date().getFullYear()} AJ. Set in whatever Helvetica your computer has. The old desktop is still
            running at{" "}
            <a href="/desktop" onClick={go("/desktop")}>
              /desktop
            </a>
            .
          </p>
        </section>
      </main>
    </div>
  );
}
