import { sortGuideEntries, type GuideMeta } from "@/lib/guideCatalog";

/**
 * The Field Guide's entry list: metadata and slug only, no bodies. Loaded
 * through the `?guide-meta` query (see `vite.config.ts`), so importing this
 * costs a few kilobytes of titles and deks. That makes it safe for the home
 * page and `/basis`; the bodies stay in `guideTopics.ts`, which only the
 * guide's own chunk and the prerender import.
 */
export type GuideEntry = GuideMeta & { slug: string };

const metas = import.meta.glob<GuideMeta>("/src/content/guide/[!_]*.mdx", {
  eager: true,
  query: "?guide-meta",
  import: "meta",
});

/** The MDX file behind a slug, as the globs key it. */
export const guideEntryFile = (slug: string) => `/src/content/guide/${slug}.mdx`;

/** In index order: part, then order. */
export const GUIDE_ENTRIES: GuideEntry[] = sortGuideEntries(
  Object.entries(metas).flatMap(([path, meta]) => {
    if (!meta) {
      console.warn(`[guide] ${path} has no \`export const meta\`; skipped.`);
      return [];
    }
    return [{ ...meta, slug: path.split("/").pop()!.replace(/\.mdx$/, "") }];
  }),
);

export const guideTopicPath = (slug: string) => `/basis/guide/${slug}`;
