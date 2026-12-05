import { lazy, type ComponentType } from "react";
import type { ArticleSeo } from "@/lib/articleSeo";
import type { GuideMeta } from "@/lib/guideCatalog";
import { GUIDE_ENTRIES, guideEntryFile, guideTopicPath } from "@/lib/guideEntries";
import { SITE_OWNER_DISPLAY_NAME } from "@/lib/siteIdentity";

/**
 * The BASIS Field Guide's entries. Each is one MDX file in
 * `src/content/guide/`; the filename is the URL slug. Files starting with `_`
 * are ignored, so `_template.mdx` never ships. Imported only by the guide's
 * own lazy chunk and the prerender, never by `/basis`.
 *
 * Metadata comes from `guideEntries.ts` (the `?guide-meta` query, which
 * returns only `meta`). Each body is a lazy chunk of its own, so the index
 * and every entry download only the text they show.
 */
type MdxBody = ComponentType<Record<string, unknown>>;

export type GuideTopic = GuideMeta & {
  slug: string;
  Body: MdxBody;
};

const bodies = import.meta.glob<MdxBody>("/src/content/guide/[!_]*.mdx", { import: "default" });

/** In index order: part, then order. */
export const GUIDE_TOPICS: GuideTopic[] = GUIDE_ENTRIES.flatMap((entry) => {
  const load = bodies[guideEntryFile(entry.slug)];
  if (!load) return [];
  return [{ ...entry, Body: lazy(() => load().then((Body) => ({ default: Body }))) }];
});

export { guideTopicPath };

/**
 * Title, description and TechArticle data for one entry. Used by the entry
 * page (`useArticleSeo`) and the build-time prerender, so the two can't drift.
 */
export function guideArticleSeo(topic: GuideMeta & { slug: string }): ArticleSeo {
  return {
    path: guideTopicPath(topic.slug),
    title: `${topic.title} | BASIS Field Guide by ${SITE_OWNER_DISPLAY_NAME}`,
    headline: topic.title,
    description: topic.dek,
    datePublished: topic.updated,
    dateModified: topic.updated,
    schemaType: "TechArticle",
    series: { name: "BASIS Field Guide", path: "/basis/guide" },
  };
}
