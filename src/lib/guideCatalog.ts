/**
 * The BASIS Field Guide's catalogue rules: entry metadata, the five parts,
 * ordering and related links. Kept free of the MDX glob (that lives in
 * `guideTopics.ts`) so `tests/guide.mjs` can load it directly.
 */
export type GuidePart = 1 | 2 | 3 | 4 | 5;

/** `export const meta` in every `src/content/guide/*.mdx`. */
export type GuideMeta = {
  title: string;
  part: GuidePart;
  /** Position within the part. */
  order: number;
  /** One sentence, shown under the title and used as the description. */
  dek: string;
  /** ISO date of the last substantive update. */
  updated: string;
  /** Slugs of related entries; unpublished ones are dropped. */
  related?: string[];
};

export const GUIDE_PARTS: readonly { part: GuidePart; numeral: string; title: string }[] = [
  { part: 1, numeral: "I", title: "How text becomes numbers" },
  { part: 2, numeral: "II", title: "Inside the model" },
  { part: 3, numeral: "III", title: "Making a model" },
  { part: 4, numeral: "IV", title: "Running a model" },
  { part: 5, numeral: "V", title: "Opening it up and breaking it" },
];

/** Part, then order, then slug. Returns a new array. */
export function sortGuideEntries<T extends { part: number; order: number; slug: string }>(entries: T[]): T[] {
  return [...entries].sort((a, b) => a.part - b.part || a.order - b.order || a.slug.localeCompare(b.slug));
}

/** Related slugs in authored order, without the entry itself, duplicates or unpublished slugs. */
export function resolveRelated(self: string, related: string[] | undefined, published: ReadonlySet<string>): string[] {
  const out: string[] = [];
  for (const slug of related ?? []) {
    if (slug !== self && published.has(slug) && !out.includes(slug)) out.push(slug);
  }
  return out;
}
