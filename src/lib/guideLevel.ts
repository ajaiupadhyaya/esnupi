/**
 * The BASIS Field Guide's reading level: four stops on a dial, and the rule
 * for which `<Level>` blocks in an entry show at each one. No runtime
 * imports, so `tests/guide.mjs` can load it directly.
 */
export type GuideLevel = 1 | 2 | 3 | 4;

export const GUIDE_LEVELS: readonly { level: GuideLevel; label: string }[] = [
  { level: 1, label: "No background" },
  { level: 2, label: "Some familiarity" },
  { level: 3, label: "Technical" },
  { level: 4, label: "Practitioner" },
];

export const DEFAULT_GUIDE_LEVEL: GuideLevel = 2;

/** localStorage key for the reader's chosen level, shared by every entry. */
export const GUIDE_LEVEL_STORAGE_KEY = "basis:guide-level";

/** A level from storage or `?level=`: 1–4 as a number or an integer string, else null. */
export function parseGuideLevel(value: unknown): GuideLevel | null {
  const n = typeof value === "number" ? value : typeof value === "string" && /^[1-4]$/.test(value) ? Number(value) : NaN;
  return n === 1 || n === 2 || n === 3 || n === 4 ? n : null;
}

/** Props of `<Level>`: `only` alone decides; otherwise `from` and `upTo` both apply. */
export type LevelRange = { only?: number; from?: number; upTo?: number };

export function levelVisible(range: LevelRange, level: GuideLevel): boolean {
  if (range.only !== undefined) return level === range.only;
  if (range.from !== undefined && level < range.from) return false;
  if (range.upTo !== undefined && level > range.upTo) return false;
  return true;
}

/** A block of an entry as laid out now: its top edge, and its `<Level>` range (null if shared). */
export type AnchorCandidate = { top: number; range: LevelRange | null };

/**
 * Which block to hold in place when the reader changes level, or -1 for none.
 * First choice: the first block whose top is in view (between the dial's
 * bottom edge `floor` and the viewport bottom) and that still exists at
 * `next`. Otherwise the first shared block at or below the dial.
 */
export function pickAnchor(blocks: AnchorCandidate[], floor: number, viewportBottom: number, next: GuideLevel): number {
  const inView = blocks.findIndex(
    (b) => b.top >= floor && b.top < viewportBottom && (b.range === null || levelVisible(b.range, next)),
  );
  if (inView >= 0) return inView;
  return blocks.findIndex((b) => b.range === null && b.top >= floor);
}
