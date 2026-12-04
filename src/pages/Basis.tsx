import { useEffect } from "react";
import { useParams } from "react-router-dom";
import { BasisMasthead } from "@/components/basis/BasisMasthead";
import { useInternalLink, type InternalLink } from "@/components/basis/useInternalLink";
import { BASIS_ISSUES, basisArticleSeo, formatIssueDate, formatIssueNumber, type BasisIssue } from "@/lib/basisIssues";
import { useArticleSeo } from "@/components/seo/SiteSeoHead";
import { SITE_OWNER_SUBSTACK } from "@/lib/siteIdentity";
import NotFound from "@/pages/NotFound";
import "./basis.css";

function IssueList({ go }: { go: InternalLink }) {
  if (BASIS_ISSUES.length === 0) {
    return (
      <section className="bas-empty" aria-label="Issues">
        <p className="bas-cap">{formatIssueNumber(1)}</p>
        <p className="bas-empty__lede">The first issue is in preparation.</p>
        <p>
          New issues will appear here. In the meantime, my other writing is on{" "}
          <a href={SITE_OWNER_SUBSTACK} target="_blank" rel="noopener noreferrer">
            Substack
          </a>
          .
        </p>
      </section>
    );
  }
  return (
    <ol className="bas-list" aria-label="Issues">
      {BASIS_ISSUES.map((issue) => {
        const href = `/basis/${issue.slug}`;
        return (
          <li key={issue.slug}>
            <a href={href} onClick={go(href)}>
              <span className="bas-cap">
                {formatIssueNumber(issue.number)}
                <br />
                {formatIssueDate(issue.date)}
              </span>
              <span>
                <b>{issue.title}</b>
                {issue.dek ? <span className="bas-list__dek"> {issue.dek}</span> : null}
              </span>
            </a>
          </li>
        );
      })}
    </ol>
  );
}

function IssueView({ issue, go }: { issue: BasisIssue; go: InternalLink }) {
  const i = BASIS_ISSUES.indexOf(issue);
  const newer = BASIS_ISSUES[i - 1];
  const older = BASIS_ISSUES[i + 1];
  const { Body } = issue;
  return (
    <article className="bas-issue">
      <header>
        <p className="bas-cap">
          {formatIssueNumber(issue.number)}
          <br />
          {formatIssueDate(issue.date)}
        </p>
        <h1 className="bas-issue__title">{issue.title}</h1>
        {issue.dek ? <p className="bas-issue__dek">{issue.dek}</p> : null}
      </header>
      <div className="bas-prose">
        <Body />
      </div>
      <nav className="bas-pager" aria-label="More issues">
        {older ? (
          <a href={`/basis/${older.slug}`} onClick={go(`/basis/${older.slug}`)}>
            ← {formatIssueNumber(older.number)}: {older.title}
          </a>
        ) : (
          <span />
        )}
        {newer ? (
          <a href={`/basis/${newer.slug}`} onClick={go(`/basis/${newer.slug}`)}>
            {formatIssueNumber(newer.number)}: {newer.title} →
          </a>
        ) : null}
      </nav>
    </article>
  );
}

export default function Basis() {
  const go = useInternalLink();
  const { slug } = useParams();
  const issue = slug ? BASIS_ISSUES.find((x) => x.slug === slug) : undefined;

  /* Light field behind the page (the shell is dark-only), same trick as / and /film. */
  useEffect(() => {
    const el = document.documentElement;
    el.setAttribute("data-basis-page", "");
    return () => el.removeAttribute("data-basis-page");
  }, []);

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [slug]);

  useArticleSeo(issue ? basisArticleSeo(issue) : null);

  if (slug && !issue) return <NotFound />;

  return (
    <div className="bas-root">
      <BasisMasthead
        go={go}
        caption={
          <>
            Research notes by AJ.
            <br />
            Models, experiments, and what the numbers said.
          </>
        }
      />
      <main className="bas-main">
        {issue ? (
          <IssueView issue={issue} go={go} />
        ) : (
          <>
            {/* The visible "BASIS" mark is a link; the index's page heading is for screen readers. */}
            <h1 className="seo-visually-hidden">BASIS — research notes by AJ</h1>
            <p className="bas-guide-note">
              Also in BASIS:{" "}
              <a href="/basis/guide" onClick={go("/basis/guide")}>
                the Field Guide
              </a>
              , AI and language models explained at four levels.
            </p>
            <IssueList go={go} />
          </>
        )}
      </main>
      <footer className="bas-foot bas-cap">
        ©{new Date().getFullYear()} AJ. BASIS is commentary, not investment advice.
      </footer>
    </div>
  );
}
