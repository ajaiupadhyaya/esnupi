import { useId, useMemo, useState, type CSSProperties } from "react";
import type { InternalLink } from "@/components/basis/useInternalLink";
import { formatIssueNumber, type BasisIssue } from "@/lib/basisIssues";
import { BASIS_TOPICS, basisTopic, type BasisTopicId } from "@/lib/basisTopics";

/**
 * The BASIS issue index, laid out like a research library: a row of topic
 * filters, "Expand all", then one row per issue with its number, topic tags,
 * date and reading time over a "+" and the title. The "+" opens the dek; the
 * title goes straight to the issue. Folded deks stay in the DOM (`inert`
 * while closed), so the prerender and search engines keep every summary.
 */

/** "Liquid Compute: what the grid could earn" → lead "Liquid Compute", rest ": what…". */
export function splitTitle(title: string): { lead: string; rest: string } {
  const m = title.match(/^(.+?)(:|\?)\s+(.+)$/);
  if (!m) return { lead: title, rest: "" };
  return m[2] === ":" ? { lead: m[1], rest: `: ${m[3]}` } : { lead: `${m[1]}?`, rest: ` ${m[3]}` };
}

const shortDate = (iso: string) => {
  const d = new Date(`${iso}T12:00:00`);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
};

const tagStyle = (id: BasisTopicId) => ({ "--tag": basisTopic(id)?.color }) as CSSProperties;

function TopicTag({ id, pressed, onToggle }: { id: BasisTopicId; pressed: boolean; onToggle: (id: BasisTopicId) => void }) {
  const topic = basisTopic(id);
  if (!topic) return null;
  return (
    <button
      type="button"
      className="bas-tag"
      style={tagStyle(id)}
      aria-pressed={pressed}
      title={pressed ? `Showing ${topic.label}; click to clear` : `Show only ${topic.label}`}
      onClick={() => onToggle(id)}
    >
      {topic.label}
    </button>
  );
}

function IssueRow({
  issue,
  open,
  onOpen,
  selected,
  onTopic,
  go,
}: {
  issue: BasisIssue;
  open: boolean;
  onOpen: () => void;
  selected: ReadonlySet<BasisTopicId>;
  onTopic: (id: BasisTopicId) => void;
  go: InternalLink;
}) {
  const href = `/basis/${issue.slug}`;
  const bodyId = useId();
  const { lead, rest } = splitTitle(issue.title);
  return (
    <li className="bas-lib__item">
      <div className="bas-lib__meta">
        <span className="bas-cap bas-lib__no">{formatIssueNumber(issue.number)}</span>
        <span className="bas-lib__tags">
          {issue.topics.map((id) => (
            <TopicTag key={id} id={id} pressed={selected.has(id)} onToggle={onTopic} />
          ))}
        </span>
        <span className="bas-cap bas-lib__when">
          <time dateTime={issue.date}>{shortDate(issue.date)}</time>, {issue.minutes} min read
        </span>
      </div>
      <div className="bas-lib__head">
        <button
          type="button"
          className="bas-lib__plus"
          aria-expanded={open}
          aria-controls={bodyId}
          aria-label={`${open ? "Hide" : "Show"} the summary of ${formatIssueNumber(issue.number)}`}
          onClick={onOpen}
        >
          <span aria-hidden>+</span>
        </button>
        <h3 className="bas-lib__title">
          <a href={href} onClick={go(href)}>
            <span className="bas-lib__lead">{lead}</span>
            {rest}
          </a>
        </h3>
      </div>
      <div id={bodyId} className={`bas-lib__drawer${open ? " is-open" : ""}`} inert={!open}>
        <div>
          <div className="bas-lib__body">
            {issue.dek ? <p className="bas-lib__dek">{issue.dek}</p> : null}
            <a className="bas-lib__read" href={href} onClick={go(href)}>
              Read {formatIssueNumber(issue.number)} →
            </a>
          </div>
        </div>
      </div>
    </li>
  );
}

export function BasisLibrary({ issues, go }: { issues: BasisIssue[]; go: InternalLink }) {
  const [selected, setSelected] = useState<ReadonlySet<BasisTopicId>>(() => new Set());
  const [open, setOpen] = useState<ReadonlySet<string>>(() => new Set());

  /* Only topics some issue uses, in the taxonomy's order. */
  const topics = useMemo(() => BASIS_TOPICS.filter((t) => issues.some((i) => i.topics.includes(t.id))), [issues]);
  const shown = selected.size === 0 ? issues : issues.filter((i) => i.topics.some((t) => selected.has(t)));
  const allOpen = shown.length > 0 && shown.every((i) => open.has(i.slug));

  const toggleTopic = (id: BasisTopicId) =>
    setSelected((s) => {
      const next = new Set(s);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  const toggleRow = (slug: string) =>
    setOpen((s) => {
      const next = new Set(s);
      if (next.has(slug)) next.delete(slug);
      else next.add(slug);
      return next;
    });

  const toggleAll = () =>
    setOpen((s) => {
      const next = new Set(s);
      for (const i of shown) {
        if (allOpen) next.delete(i.slug);
        else next.add(i.slug);
      }
      return next;
    });

  return (
    <section className="bas-lib" aria-labelledby="bas-lib-heading">
      <h2 id="bas-lib-heading" className="bas-lib__heading">
        Issues
      </h2>
      <div className="bas-lib__filters" role="group" aria-label="Filter issues by topic">
        {topics.map((t) => (
          <button
            key={t.id}
            type="button"
            className="bas-tag bas-tag--filter"
            style={tagStyle(t.id)}
            aria-pressed={selected.has(t.id)}
            data-dim={selected.size > 0 && !selected.has(t.id) ? "" : undefined}
            onClick={() => toggleTopic(t.id)}
          >
            {t.label}
          </button>
        ))}
      </div>
      <div className="bas-lib__bar">
        <button type="button" className="bas-lib__all" aria-expanded={allOpen} onClick={toggleAll}>
          <span aria-hidden>+</span>
          {allOpen ? "Collapse all" : "Expand all"}
        </button>
        <p className="bas-lib__count" aria-live="polite">
          {selected.size === 0 ? (
            `${issues.length} issues`
          ) : (
            <>
              {shown.length} of {issues.length} issues ·{" "}
              <button type="button" className="bas-lib__clear" onClick={() => setSelected(new Set())}>
                Show all
              </button>
            </>
          )}
        </p>
      </div>
      <ol className="bas-lib__list">
        {shown.map((issue) => (
          <IssueRow
            key={issue.slug}
            issue={issue}
            open={open.has(issue.slug)}
            onOpen={() => toggleRow(issue.slug)}
            selected={selected}
            onTopic={toggleTopic}
            go={go}
          />
        ))}
      </ol>
    </section>
  );
}
