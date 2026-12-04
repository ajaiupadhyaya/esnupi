import { Suspense, useEffect, useLayoutEffect, useRef } from "react";
import { useParams } from "react-router-dom";
import { BasisMasthead } from "@/components/basis/BasisMasthead";
import { useInternalLink, type InternalLink } from "@/components/basis/useInternalLink";
import { GuideDial } from "@/components/guide/GuideDial";
import { GuideLevelContext, Level, readLevelRange, WhatsNew } from "@/components/guide/GuideLevelContext";
import { useGuideLevel } from "@/components/guide/useGuideLevel";
import { useArticleSeo } from "@/components/seo/SiteSeoHead";
import { formatIssueDate } from "@/lib/basisFormat";
import { GUIDE_PARTS, resolveRelated } from "@/lib/guideCatalog";
import { pickAnchor, type GuideLevel, type LevelRange } from "@/lib/guideLevel";
import { GUIDE_TOPICS, guideArticleSeo, guideTopicPath, type GuideTopic } from "@/lib/guideTopics";
import NotFound from "@/pages/NotFound";
import "katex/dist/katex.min.css";
import "./basis.css";
import "./guide.css";

/* Never import @/lib/basisIssues here: it eagerly globs every issue into this chunk. */

const PUBLISHED = new Set(GUIDE_TOPICS.map((t) => t.slug));
const MDX_COMPONENTS = { Level, WhatsNew };
const partOf = (topic: GuideTopic) => GUIDE_PARTS.find((p) => p.part === topic.part);

function GuideIndex({ go }: { go: InternalLink }) {
  return (
    <>
      {/* The visible "BASIS" mark is a link; the index's page heading is for screen readers. */}
      <h1 className="seo-visually-hidden">BASIS Field Guide — AI and language models, explained at four levels, by AJ</h1>
      <section className="gd-intro" aria-label="About the Field Guide">
        <p className="bas-cap">Field Guide</p>
        <p className="gd-intro__lede">
          How AI and large language models work: how text becomes numbers, what happens inside a model, how one is
          made and run, and how researchers open it up and break it.
        </p>
        <p>
          Every entry has a reading-level dial with four stops, from No background to Practitioner. The level you
          pick carries over to every entry you read.
        </p>
      </section>
      {GUIDE_PARTS.map((part) => {
        const topics = GUIDE_TOPICS.filter((t) => t.part === part.part);
        if (topics.length === 0) return null;
        return (
          <section key={part.part} className="gd-part" aria-labelledby={`gd-part-${part.part}`}>
            <h2 id={`gd-part-${part.part}`} className="bas-cap gd-part__title">
              Part {part.numeral} · {part.title}
            </h2>
            <ol className="bas-list">
              {topics.map((topic) => {
                const href = guideTopicPath(topic.slug);
                return (
                  <li key={topic.slug}>
                    <a href={href} onClick={go(href)}>
                      <span className="bas-cap">Updated {formatIssueDate(topic.updated)}</span>
                      <span>
                        <b>{topic.title}</b>
                        <span className="bas-list__dek"> {topic.dek}</span>
                      </span>
                    </a>
                  </li>
                );
              })}
            </ol>
          </section>
        );
      })}
    </>
  );
}

type Anchor = { el: Element; top: number };

function GuideEntry({ topic, go }: { topic: GuideTopic; go: InternalLink }) {
  const { level, setLevel } = useGuideLevel();
  const dialRef = useRef<HTMLDivElement>(null);
  const proseRef = useRef<HTMLDivElement>(null);
  const anchorRef = useRef<Anchor | null>(null);

  /* Keep the reader's place: pick the first block in view that still exists
     at the new level (see pickAnchor), then put it back at the same height
     after the blocks around it change. Instant, so reduced motion needs no
     fallback. <Level> wrappers are display: contents, so their children are
     measured instead. */
  const changeLevel = (next: GuideLevel) => {
    if (next === level) return;
    const prose = proseRef.current;
    const floor = dialRef.current?.getBoundingClientRect().bottom ?? 0;
    anchorRef.current = null;
    if (prose) {
      const blocks: { el: Element; top: number; range: LevelRange | null }[] = [];
      for (const child of Array.from(prose.children)) {
        if (child instanceof HTMLElement && child.classList.contains("gd-level")) {
          const range = readLevelRange(child);
          for (const el of Array.from(child.children)) blocks.push({ el, top: el.getBoundingClientRect().top, range });
        } else {
          blocks.push({ el: child, top: child.getBoundingClientRect().top, range: null });
        }
      }
      const i = pickAnchor(blocks, floor, window.innerHeight, next);
      if (i >= 0) anchorRef.current = { el: blocks[i].el, top: blocks[i].top };
    }
    setLevel(next);
  };

  useLayoutEffect(() => {
    const anchor = anchorRef.current;
    anchorRef.current = null;
    if (!anchor || !anchor.el.isConnected) return;
    const delta = anchor.el.getBoundingClientRect().top - anchor.top;
    if (delta !== 0) window.scrollBy({ top: delta, behavior: "instant" });
  }, [level]);

  const i = GUIDE_TOPICS.indexOf(topic);
  const prev = GUIDE_TOPICS[i - 1];
  const next = GUIDE_TOPICS[i + 1];
  const related = resolveRelated(topic.slug, topic.related, PUBLISHED).map((slug) => GUIDE_TOPICS.find((t) => t.slug === slug)!);
  const part = partOf(topic);
  const { Body } = topic;

  return (
    <article className="bas-issue gd-entry">
      <header>
        <p className="bas-cap">
          Field Guide · Part {part?.numeral} · Updated {formatIssueDate(topic.updated)}
        </p>
        <h1 className="bas-issue__title">{topic.title}</h1>
        <p className="bas-issue__dek">{topic.dek}</p>
      </header>
      <GuideDial ref={dialRef} level={level} onChange={changeLevel} />
      <div className="bas-prose gd-prose" ref={proseRef}>
        <GuideLevelContext.Provider value={level}>
          {/* Each body is its own chunk; the prerender waits for it, so crawlers get the text. */}
          <Suspense fallback={null}>
            <Body components={MDX_COMPONENTS} />
          </Suspense>
        </GuideLevelContext.Provider>
      </div>
      {related.length > 0 ? (
        <p className="gd-related">
          <span className="bas-cap">Related</span>{" "}
          {related.map((t, n) => (
            <span key={t.slug}>
              {n > 0 ? " · " : null}
              <a href={guideTopicPath(t.slug)} onClick={go(guideTopicPath(t.slug))}>
                {t.title}
              </a>
            </span>
          ))}
        </p>
      ) : null}
      <nav className="bas-pager" aria-label="More entries">
        {prev ? (
          <a href={guideTopicPath(prev.slug)} onClick={go(guideTopicPath(prev.slug))}>
            ← {prev.title}
          </a>
        ) : (
          <span />
        )}
        {next ? (
          <a href={guideTopicPath(next.slug)} onClick={go(guideTopicPath(next.slug))}>
            {next.title} →
          </a>
        ) : null}
      </nav>
    </article>
  );
}

export default function Guide() {
  const go = useInternalLink();
  const { topic: slug } = useParams();
  const topic = slug ? GUIDE_TOPICS.find((t) => t.slug === slug) : undefined;

  /* Light field behind the page (the shell is dark-only), same as BASIS. */
  useEffect(() => {
    const el = document.documentElement;
    el.setAttribute("data-basis-page", "");
    return () => el.removeAttribute("data-basis-page");
  }, []);

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [slug]);

  useArticleSeo(topic ? guideArticleSeo(topic) : null);

  if (slug && !topic) return <NotFound />;

  return (
    <div className="bas-root gd-root">
      <BasisMasthead
        go={go}
        caption={
          <>
            The Field Guide, by AJ.
            <br />
            AI and language models, explained at four levels.
          </>
        }
      />
      <main className="bas-main">
        {topic ? <GuideEntry key={topic.slug} topic={topic} go={go} /> : <GuideIndex go={go} />}
      </main>
      <footer className="bas-foot bas-cap">©{new Date().getFullYear()} AJ. BASIS is commentary, not investment advice.</footer>
    </div>
  );
}
