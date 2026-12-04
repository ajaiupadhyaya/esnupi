import type { Ref } from "react";
import { GUIDE_LEVELS, type GuideLevel } from "@/lib/guideLevel";

/**
 * The reading-level dial: four native radios, so arrow keys and screen
 * readers work without extra code. Sticks to the top of the viewport once
 * scrolled past (it must stay a direct child of the entry's <article> for
 * `position: sticky` to span the whole entry).
 */
export function GuideDial({
  level,
  onChange,
  ref,
}: {
  level: GuideLevel;
  onChange: (level: GuideLevel) => void;
  ref?: Ref<HTMLDivElement>;
}) {
  return (
    <div className="gd-dial" ref={ref}>
      <div className="gd-dial__group" role="radiogroup" aria-label="Reading level">
        <span className="bas-cap gd-dial__label" aria-hidden="true">
          Reading level
        </span>
        {GUIDE_LEVELS.map((stop) => (
          <label key={stop.level} className="gd-dial__stop" data-on={stop.level === level ? "" : undefined}>
            <input
              type="radio"
              name="gd-level"
              value={stop.level}
              aria-label={stop.label}
              checked={stop.level === level}
              onChange={() => onChange(stop.level)}
            />
            <span className="gd-dial__num">{stop.level}</span>
            <span className="gd-dial__text">{stop.label}</span>
          </label>
        ))}
      </div>
      {/* Always laid out, hidden at 3–4, so the stuck dial keeps one height and a level change can't cover the text. */}
      <p className="bas-cap gd-dial__hint" aria-hidden={level > 2 ? true : undefined} data-off={level > 2 ? "" : undefined}>
        Turn it up for the mechanics, the maths and the papers.
      </p>
    </div>
  );
}
