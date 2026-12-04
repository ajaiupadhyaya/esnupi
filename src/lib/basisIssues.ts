import type { ComponentType } from "react";
import type { ArticleSeo } from "@/lib/articleSeo";
import { SITE_OWNER_DISPLAY_NAME, SITE_OWNER_FULL_NAME } from "@/lib/siteIdentity";

/**
 * BASIS, the research notes. Each issue is one MDX file in
 * `src/content/basis/` (see the README there). Files starting with `_` are
 * ignored, so `_template.mdx` never ships.
 */
export type BasisMeta = {
  /** Issue number, shown as "No. 001". */
  number: number;
  title: string;
  /** ISO date, e.g. "2026-10-12". */
  date: string;
  /** One-sentence summary for the issue list. */
  dek?: string;
};

export type BasisIssue = BasisMeta & {
  slug: string;
  Body: ComponentType<Record<string, unknown>>;
};

type BasisModule = { default: ComponentType<Record<string, unknown>>; meta?: BasisMeta };

const modules = import.meta.glob<BasisModule>("/src/content/basis/[!_]*.mdx", { eager: true });

/** Newest first. */
export const BASIS_ISSUES: BasisIssue[] = Object.entries(modules)
  .flatMap(([path, mod]) => {
    if (!mod.meta) {
      console.warn(`[basis] ${path} has no \`export const meta\`; skipped.`);
      return [];
    }
    const slug = path.split("/").pop()!.replace(/\.mdx$/, "");
    // /basis/guide is the Field Guide's route, so no issue may take that slug.
    if (slug === "guide") {
      console.warn(`[basis] ${path}: the slug "guide" is reserved for the Field Guide; skipped.`);
      return [];
    }
    return [{ ...mod.meta, slug, Body: mod.default }];
  })
  .sort((a, b) => b.number - a.number);

export const formatIssueNumber = (n: number) => `No. ${String(n).padStart(3, "0")}`;

export { formatIssueDate } from "@/lib/basisFormat";

/**
 * The per-issue title, description and Article schema data for a BASIS issue.
 * Used by the issue page at runtime (`useArticleSeo`) and by the build-time
 * prerender (`src/entry-prerender.tsx`), so the two can't drift apart.
 */
export function basisArticleSeo(issue: BasisMeta & { slug: string }): ArticleSeo {
  return {
    path: `/basis/${issue.slug}`,
    title: `${formatIssueNumber(issue.number)}: ${issue.title} | BASIS by ${SITE_OWNER_DISPLAY_NAME}`,
    headline: issue.title,
    description: issue.dek ?? `BASIS ${formatIssueNumber(issue.number)}, a research note by ${SITE_OWNER_FULL_NAME}.`,
    datePublished: issue.date,
    series: { name: "BASIS", path: "/basis" },
  };
}
