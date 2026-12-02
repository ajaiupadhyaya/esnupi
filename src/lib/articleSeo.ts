import { SITE_OG_IMAGE } from "@/lib/seoMeta";
import {
  SITE_OWNER_DISPLAY_NAME,
  SITE_OWNER_DOMAIN,
  SITE_OWNER_FULL_NAME,
  SITE_OWNER_SHORT_NAME,
} from "@/lib/siteIdentity";

/* Keep this module free of `basisIssues` imports: SiteSeoHead is in the entry bundle,
   and basisIssues eagerly globs every MDX issue. */

export type ArticleSeo = {
  /** Site path, e.g. "/basis/011-who-remembers-the-data". */
  path: string;
  /** Full document title. */
  title: string;
  /** The article's own title, for the schema headline. */
  headline: string;
  description: string;
  /** ISO date. */
  datePublished: string;
  /** ISO date of the last substantive update, when it differs from or adds to datePublished. */
  dateModified?: string;
  /** Schema.org type; "Article" unless set. */
  schemaType?: "Article" | "TechArticle";
  /** Series the article belongs to, e.g. "BASIS". */
  series: { name: string; path: string };
};

/** Article JSON-LD with AJ as the author. */
export function buildArticleJsonLd(article: ArticleSeo) {
  const base = SITE_OWNER_DOMAIN.replace(/\/$/, "");
  const url = `${base}${article.path}`;
  return {
    "@context": "https://schema.org",
    "@type": article.schemaType ?? "Article",
    "@id": `${url}#article`,
    headline: article.headline,
    description: article.description,
    url,
    mainEntityOfPage: url,
    datePublished: article.datePublished,
    ...(article.dateModified ? { dateModified: article.dateModified } : {}),
    inLanguage: "en-US",
    image: SITE_OG_IMAGE,
    author: {
      "@type": "Person",
      "@id": `${SITE_OWNER_DOMAIN}#person`,
      name: SITE_OWNER_FULL_NAME,
      alternateName: [SITE_OWNER_SHORT_NAME, SITE_OWNER_DISPLAY_NAME],
      url: SITE_OWNER_DOMAIN,
    },
    publisher: { "@id": `${SITE_OWNER_DOMAIN}#person` },
    isPartOf: { "@type": "Periodical", name: article.series.name, url: `${base}${article.series.path}` },
  };
}
