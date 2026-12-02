import { createContext, useContext, type ReactNode } from "react";
import { DEFAULT_GUIDE_LEVEL, levelVisible, type GuideLevel, type LevelRange } from "@/lib/guideLevel";

/** The reader's current level. The prerender has no provider value, so it renders the default. */
export const GuideLevelContext = createContext<GuideLevel>(DEFAULT_GUIDE_LEVEL);

/**
 * `<Level only={n}>`, `<Level from={n}>`, `<Level upTo={n}>` in guide MDX.
 * Rendered or not, never hidden with CSS, so crawlers get exactly the default
 * level. The wrapper is `display: contents`; it exists so the entry page can
 * tell level-specific blocks from shared ones when it keeps the reader's place.
 */
export function Level({ children, ...range }: LevelRange & { children?: ReactNode }) {
  const level = useContext(GuideLevelContext);
  return levelVisible(range, level) ? <div className="gd-level">{children}</div> : null;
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
