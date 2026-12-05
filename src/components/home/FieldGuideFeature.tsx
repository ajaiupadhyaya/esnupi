import { Fragment } from "react";
import { useGuideLevel } from "@/components/guide/useGuideLevel";
import { GUIDE_PARTS } from "@/lib/guideCatalog";
import { GUIDE_ENTRIES, guideTopicPath } from "@/lib/guideEntries";
import { GUIDE_LEVELS } from "@/lib/guideLevel";
import { GUIDE_SAMPLE, parseSample } from "@/lib/guideSample";

type Go = (path: string) => (e: React.MouseEvent<HTMLAnchorElement>) => void;

const NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"];
const PARTS = GUIDE_PARTS.map((part) => ({
  ...part,
  entries: GUIDE_ENTRIES.filter((e) => e.part === part.part),
})).filter((part) => part.entries.length > 0);

function Sample({ text }: { text: string }) {
  return (
    <>
      {parseSample(text).map((run, i) =>
        run.kind === "bold" ? (
          <b key={i}>{run.text}</b>
        ) : run.kind === "sub" ? (
          <Fragment key={i}>
            <i>{run.base}</i>
            <sub>{run.sub}</sub>
          </Fragment>
        ) : (
          <Fragment key={i}>{run.text}</Fragment>
        ),
      )}
    </>
  );
}

/**
 * The BASIS Field Guide, featured on the home page: a working copy of its
 * reading-level dial over one real passage, then every entry by part. The
 * dial shares the guide's saved level, so the level picked here is the one
 * the entries open at. Only the chosen passage is rendered (the guide's rule
 * too), so the prerender holds the level-2 text and nothing hidden.
 */
export function FieldGuideFeature({ go }: { go: Go }) {
  const { level, setLevel } = useGuideLevel();
  const sample = GUIDE_SAMPLE.levels[level];
  const sampleHref = `${guideTopicPath(GUIDE_SAMPLE.slug)}?level=${level}`;
  const partsWord = NUMBER_WORDS[PARTS.length] ?? String(PARTS.length);

  return (
    <section className="ajh-guide" aria-labelledby="ajh-guide-title">
      <p className="ajh-cap ajh-guide__kicker">
        BASIS Field Guide · {GUIDE_ENTRIES.length} entries in {partsWord} parts
      </p>
      <h2 id="ajh-guide-title" className="ajh-guide__title">
        <a href="/basis/guide" onClick={go("/basis/guide")}>
          How AI and language models work, explained at four levels.
        </a>
      </h2>
      <p className="ajh-guide__lede">
        Every entry can be read from no background up to practitioner. Pick a level and the passage below changes;
        the entries open at the level you pick.
      </p>

      <div className="ajh-guide__dial" role="radiogroup" aria-label="Reading level">
        {GUIDE_LEVELS.map((stop) => (
          <label key={stop.level} className="ajh-guide__stop" data-on={stop.level === level ? "" : undefined}>
            <input
              type="radio"
              name="ajh-guide-level"
              value={stop.level}
              checked={stop.level === level}
              onChange={() => setLevel(stop.level)}
            />
            <span className="ajh-dot" aria-hidden />
            <span className="ajh-guide__num" aria-hidden>
              {stop.level}
            </span>
            {stop.label}
          </label>
        ))}
      </div>

      <figure className="ajh-guide__sample">
        <figcaption className="ajh-cap">
          {GUIDE_SAMPLE.entry}, “{GUIDE_SAMPLE.section}”. {sample.lead}:
        </figcaption>
        <blockquote aria-live="polite">
          <p>
            <Sample text={sample.text} />
            {level === 4 ? " …" : ""}
          </p>
        </blockquote>
        <a className="ajh-cap ajh-guide__more" href={sampleHref} onClick={go(sampleHref)}>
          Read {GUIDE_SAMPLE.entry} at level {level} →
        </a>
      </figure>

      <ol className="ajh-guide__parts">
        {PARTS.map((part) => (
          <li key={part.part}>
            <span className="ajh-cap ajh-guide__part">
              {part.numeral}. {part.title}
            </span>
            <span className="ajh-guide__entries">
              {part.entries.map((entry, i) => {
                const href = guideTopicPath(entry.slug);
                return (
                  <Fragment key={entry.slug}>
                    {i > 0 ? ", " : ""}
                    <a href={href} onClick={go(href)}>
                      {entry.title}
                    </a>
                  </Fragment>
                );
              })}
            </span>
          </li>
        ))}
      </ol>

      <a className="ajh-guide__open" href="/basis/guide" onClick={go("/basis/guide")}>
        Open the Field Guide →
      </a>
    </section>
  );
}
