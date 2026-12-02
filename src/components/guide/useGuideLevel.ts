import { useCallback, useLayoutEffect, useState } from "react";
import { DEFAULT_GUIDE_LEVEL, GUIDE_LEVEL_STORAGE_KEY, parseGuideLevel, type GuideLevel } from "@/lib/guideLevel";

/**
 * The reader's level. Starts at the default (so the server render and the
 * first client render agree), then on mount takes `?level=n` if valid, for
 * this view only, or else the saved choice. Choosing a level saves it for
 * every entry. Storage can throw (private mode, blocked site data); a failure
 * just means the default.
 */
export function useGuideLevel(): { level: GuideLevel; setLevel: (level: GuideLevel) => void } {
  const [level, setLevelState] = useState<GuideLevel>(DEFAULT_GUIDE_LEVEL);

  // A layout effect, so a saved level is applied before the first paint instead of flashing level 2.
  // It never runs during the server render.
  useLayoutEffect(() => {
    const fromUrl = parseGuideLevel(new URLSearchParams(window.location.search).get("level"));
    if (fromUrl) {
      setLevelState(fromUrl);
      return;
    }
    try {
      const saved = parseGuideLevel(window.localStorage.getItem(GUIDE_LEVEL_STORAGE_KEY));
      if (saved) setLevelState(saved);
    } catch {
      /* storage unavailable: keep the default */
    }
  }, []);

  const setLevel = useCallback((next: GuideLevel) => {
    setLevelState(next);
    try {
      window.localStorage.setItem(GUIDE_LEVEL_STORAGE_KEY, String(next));
    } catch {
      /* storage unavailable: the choice lasts for this page view */
    }
  }, []);

  return { level, setLevel };
}
