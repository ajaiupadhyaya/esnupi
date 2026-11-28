import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { PROJECTS, PROJECTS_BY_SECTION, SECTION_ORDER, SECTIONS, type Project } from "@/lib/projectsData";
import { SITE_OWNER_EMAIL, SITE_OWNER_FULL_NAME } from "@/lib/siteIdentity";
import { useMediaQuery } from "@/lib/useMediaQuery";
import "./portfolio.css";
import "./publications.css";

const PUBLISHED_COUNT = PROJECTS.filter((project) => project.report).length;
const PAGE_COUNT = PROJECTS.reduce((sum, project) => sum + (project.report?.pages ?? 0), 0);

/** `#private-credit-modeling` → "private-credit-modeling", if it names a project. */
function projectFromHash(hash: string) {
  const id = decodeURIComponent(hash.replace(/^#/, ""));
  return PROJECTS.some((project) => project.id === id) ? id : null;
}

function reportStatus(project: Project) {
  const { report } = project;
  if (!report) return "In preparation";
  const kind = project.section === "software" ? "Brief" : SECTIONS[project.section].singular;
  return report.pages ? `${kind} · ${report.pages} pp` : kind;
}

/** The first still image, shown beside a software brief so the product is visible before the PDF loads. */
function leadImage(project: Project) {
  if (project.section !== "software") return null;
  return project.media.find((item) => item.kind === "image") ?? null;
}

function ProjectLinkItem({ href, label }: { href: string; label: string }) {
  if (href.startsWith("/")) return <Link to={href}>{label}</Link>;
  return <a href={href} target="_blank" rel="noreferrer">{label} ↗</a>;
}

/** A printed-looking cover: the stand-in for the PDF where it can't (or doesn't yet) render inline. */
function ReportCover({ project }: { project: Project }) {
  const { report } = project;
  const face = (
    <>
      <span className="pub-cover__kicker">{SECTIONS[project.section].singular} · {report?.date ?? project.year}</span>
      <span className="pub-cover__title">{report?.title ?? project.title}</span>
      <span className="pub-cover__byline">{SITE_OWNER_FULL_NAME}</span>
      <span className="pub-cover__foot">{report ? "Read the report →" : "In preparation"}</span>
    </>
  );
  if (!report) return <div className="pub-cover" data-pending="">{face}</div>;
  return <a className="pub-cover" href={report.src} target="_blank" rel="noopener">{face}</a>;
}

function PublicationEntry({
  project,
  open,
  inlinePdf,
  onToggle,
}: {
  project: Project;
  open: boolean;
  inlinePdf: boolean;
  onToggle: (id: string) => void;
}) {
  const { report } = project;
  const rowId = `${project.id}-row`;
  const bodyId = `${project.id}-report`;
  const otherLinks = project.links.filter((link) => !link.href.startsWith("/publications"));
  const lead = leadImage(project);

  return (
    <li id={project.id} className="pub-entry" data-open={open ? "" : undefined} data-has-report={report ? "" : undefined}>
      <h2 className="pub-entry__heading">
        <button
          type="button"
          id={rowId}
          className="pub-row"
          aria-expanded={open}
          aria-controls={open ? bodyId : undefined}
          onClick={() => onToggle(project.id)}
        >
          <span className="pub-row__index">{project.index}</span>
          <span className="pub-row__title">{project.title}</span>
          <span className="pub-row__info">
            <span className="pub-row__year">{project.year}</span>
            <span className="pub-row__status">{reportStatus(project)}</span>
          </span>
          <span className="pub-row__toggle" aria-hidden="true" />
        </button>
      </h2>
      {open ? (
        <div className="pub-body" id={bodyId} role="region" aria-labelledby={rowId}>
          <aside className="pub-about">
            {lead && lead.kind === "image" ? (
              <figure className="pub-plate">
                <img src={lead.src} alt={lead.alt} loading="lazy" decoding="async" />
              </figure>
            ) : null}
            <p className="pub-abstract">{report?.abstract ?? project.blurb}</p>
            <dl className="pub-facts">
              {report?.date ? (
                <>
                  <dt>Published</dt>
                  <dd>{report.date}</dd>
                </>
              ) : null}
              <dt>No.</dt>
              <dd>{project.index} · {project.accession}</dd>
              <dt>Focus</dt>
              <dd>{project.role}</dd>
              <dt>Tools</dt>
              <dd>{project.tools.join(", ")}</dd>
            </dl>
            {report ? (
              <div className="pub-actions">
                <a href={report.src} target="_blank" rel="noopener">Open full screen ↗</a>
                <a href={report.src} download>Download PDF ↓</a>
              </div>
            ) : null}
            {otherLinks.length ? (
              <ul className="pub-links" aria-label="Related">
                {otherLinks.map((link) => (
                  <li key={link.label}><ProjectLinkItem href={link.href} label={link.label} /></li>
                ))}
              </ul>
            ) : null}
          </aside>
          <div className="pub-reader">
            {report && inlinePdf ? (
              <iframe className="pub-pdf" src={report.src} title={`${report.title ?? project.title} (PDF report)`} />
            ) : (
              <ReportCover project={project} />
            )}
          </div>
        </div>
      ) : null}
    </li>
  );
}

/**
 * /publications — every project's report in one list. Every project link on
 * the site lands here as `/publications#<id>`, which opens that entry and
 * brings it to the top so the visitor never has to find it again.
 */
export default function Publications() {
  const { hash } = useLocation();
  const [openId, setOpenId] = useState<string | null>(() => projectFromHash(hash));
  /** Set whenever an entry opens; the effect below scrolls it to the top once it has rendered. */
  const scrollPending = useRef(openId !== null);
  /* Phones and tablets can't be trusted to draw a PDF inside a frame (Android
     Chrome shows nothing, iOS shows one page), and neither can a browser whose
     PDF viewer is switched off — those get a cover that opens the PDF on its own. */
  const finePointer = useMediaQuery("(hover: hover) and (pointer: fine)");
  const inlinePdf = finePointer && navigator.pdfViewerEnabled !== false;

  useEffect(() => {
    document.documentElement.setAttribute("data-blue-portfolio", "");
    return () => document.documentElement.removeAttribute("data-blue-portfolio");
  }, []);

  useEffect(() => {
    // BrowserRouter keeps the previous page's scroll offset; start at the top
    // unless a hash is about to take us somewhere.
    if (!scrollPending.current) window.scrollTo(0, 0);
  }, []);

  useEffect(() => {
    const id = projectFromHash(hash);
    if (!id) return;
    scrollPending.current = true;
    setOpenId(id);
  }, [hash]);

  useEffect(() => {
    if (!openId || !scrollPending.current) return;
    scrollPending.current = false;
    const frame = requestAnimationFrame(() => {
      const entry = document.getElementById(openId);
      if (!entry) return;
      const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      entry.scrollIntoView({ behavior: reduceMotion ? "instant" : "smooth", block: "start" });
      entry.querySelector<HTMLButtonElement>(".pub-row")?.focus({ preventScroll: true });
    });
    return () => cancelAnimationFrame(frame);
  }, [openId]);

  const toggle = useCallback((id: string) => {
    const next = openId === id ? null : id;
    if (next) scrollPending.current = true;
    setOpenId(next);
    // Keep the address shareable without a router navigation (which would re-run the hash effect).
    window.history.replaceState(window.history.state, "", next ? `#${next}` : window.location.pathname);
  }, [openId]);

  return (
    <main className="blue-portfolio pub-page" aria-label={`${SITE_OWNER_FULL_NAME} publications`}>
      <div className="bp-grain" aria-hidden="true" />
      <header className="bp-header">
        <Link className="pub-home" to="/">← {SITE_OWNER_FULL_NAME}</Link>
        <span>{PUBLISHED_COUNT} publications · {PAGE_COUNT} pages</span>
      </header>
      <section className="pub-hero" aria-label="Introduction">
        <h1 className="bp-name"><span className="bp-name-line"><span>Publications</span></span></h1>
        <p className="bp-introduction">Research reports, short notes, and technical briefs on the software I build. Every number comes from the work itself, negative results included. Read here, or take the PDF with you.</p>
        <nav className="pub-sections-nav" aria-label="Sections">
          {SECTION_ORDER.filter((section) => PROJECTS_BY_SECTION[section].length).map((section) => (
            <a key={section} href={`#section-${section}`}>
              {SECTIONS[section].title} <span>{PROJECTS_BY_SECTION[section].length}</span>
            </a>
          ))}
        </nav>
      </section>
      {SECTION_ORDER.filter((section) => PROJECTS_BY_SECTION[section].length).map((section) => (
        <section key={section} className="pub-section" id={`section-${section}`} aria-labelledby={`section-${section}-title`}>
          <header className="pub-section__head">
            <h2 id={`section-${section}-title`}>
              {SECTIONS[section].title} <span className="pub-section__count">{PROJECTS_BY_SECTION[section].length}</span>
            </h2>
            <p>{SECTIONS[section].description}</p>
          </header>
          <ol className="pub-list">
            {PROJECTS_BY_SECTION[section].map((project) => (
              <PublicationEntry
                key={project.id}
                project={project}
                open={openId === project.id}
                inlinePdf={inlinePdf}
                onToggle={toggle}
              />
            ))}
          </ol>
        </section>
      ))}
      <footer className="bp-footer pub-footer">
        <p>Questions or corrections on a report?</p>
        <nav aria-label="Contact" className="bp-social-links">
          <a href={`mailto:${SITE_OWNER_EMAIL}`}>Email ↗</a>
        </nav>
        <Link to="/">{SITE_OWNER_FULL_NAME}.</Link>
      </footer>
    </main>
  );
}
