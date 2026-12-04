import { createContext, useContext, type ReactNode } from "react";
import { DEFAULT_GUIDE_LEVEL, levelVisible, type GuideLevel, type LevelRange } from "@/lib/guideLevel";

/** The reader's current level. The prerender has no provider value, so it renders the default. */
export const GuideLevelContext = createContext<GuideLevel>(DEFAULT_GUIDE_LEVEL);

/**
 * `<Level only={n}>`, `<Level from={n}>`, `<Level upTo={n}>` in guide MDX.
 * Rendered or not, never hidden with CSS, so crawlers get exactly the default
 * level. The wrapper is `display: contents` and carries its range, so the
 * entry page can tell which blocks survive a level change when it keeps the
 * reader's place (see `readLevelRange`).
 */
export function Level({ children, ...range }: LevelRange & { children?: ReactNode }) {
  const level = useContext(GuideLevelContext);
  if (!levelVisible(range, level)) return null;
  return (
    <div className="gd-level" data-only={range.only} data-from={range.from} data-up-to={range.upTo}>
      {children}
    </div>
  );
}

/** The range a rendered `<Level>` wrapper was given. */
export function readLevelRange(el: HTMLElement): LevelRange {
  const num = (v: string | undefined) => (v === undefined ? undefined : Number(v));
  return { only: num(el.dataset.only), from: num(el.dataset.from), upTo: num(el.dataset.upTo) };
}

/** The dated "What's new" section near the end of every entry. */
export function WhatsNew({ children }: { children?: ReactNode }) {
  return (
    <section className="gd-new" aria-labelledby="whats-new">
      <h2 id="whats-new">What's new</h2>
      {children}
    </section>
  );
}
