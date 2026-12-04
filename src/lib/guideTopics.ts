import { lazy, type ComponentType } from "react";
import type { ArticleSeo } from "@/lib/articleSeo";
import { sortGuideEntries, type GuideMeta } from "@/lib/guideCatalog";
import { SITE_OWNER_DISPLAY_NAME } from "@/lib/siteIdentity";

/**
 * The BASIS Field Guide's entries. Each is one MDX file in
 * `src/content/guide/`; the filename is the URL slug. Files starting with `_`
 * are ignored, so `_template.mdx` never ships. Imported only by the guide's
 * own lazy chunk and the prerender, never by `/basis`.
 *
 * Metadata is loaded eagerly through the `?guide-meta` query (see
 * `vite.config.ts`), which returns only `meta`. Each body is a lazy chunk of
 * its own, so the index and every entry download only the text they show.
 */
type MdxBody = ComponentType<Record<string, unknown>>;

export type GuideTopic = GuideMeta & {
  slug: string;
  Body: MdxBody;
};

const metas = import.meta.glob<GuideMeta>("/src/content/guide/[!_]*.mdx", {
  eager: true,
  query: "?guide-meta",
  import: "meta",
});
const bodies = import.meta.glob<MdxBody>("/src/content/guide/[!_]*.mdx", { import: "default" });

/** In index order: part, then order. */
export const GUIDE_TOPICS: GuideTopic[] = sortGuideEntries(
  Object.entries(metas).flatMap(([path, meta]) => {
    const load = bodies[path];
    if (!meta || !load) {
      console.warn(`[guide] ${path} has no \`export const meta\`; skipped.`);
      return [];
    }
    const slug = path.split("/").pop()!.replace(/\.mdx$/, "");
    return [{ ...meta, slug, Body: lazy(() => load().then((Body) => ({ default: Body }))) }];
  }),
);

export const guideTopicPath = (slug: string) => `/basis/guide/${slug}`;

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
