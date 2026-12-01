import { useEffect } from "react";
import { useLocation } from "react-router-dom";
import { resolveSeoMeta, SITE_OG_IMAGE } from "@/lib/seoMeta";
import { buildStructuredDataGraph } from "@/lib/structuredData";
import {
  SITE_OWNER_DISPLAY_NAME,
  SITE_OWNER_DOMAIN,
  SITE_OWNER_FULL_NAME,
  SITE_OWNER_SHORT_NAME,
} from "@/lib/siteIdentity";

const JSON_LD_ID = "site-json-ld";
const ARTICLE_JSON_LD_ID = "article-json-ld";
const INDEX_ROBOTS = "index, follow, max-image-preview:large";
const NOINDEX_ROBOTS = "noindex, follow";

function upsertMeta(
  key: string,
  content: string,
  attr: "name" | "property" = "name",
) {
  let el = document.querySelector(`meta[${attr}="${key}"]`) as HTMLMetaElement | null;
  if (!el) {
    el = document.createElement("meta");
    el.setAttribute(attr, key);
    document.head.appendChild(el);
  }
  el.content = content;
}

function upsertCanonical(href: string) {
  let el = document.querySelector('link[rel="canonical"]') as HTMLLinkElement | null;
  if (!el) {
    el = document.createElement("link");
    el.rel = "canonical";
    document.head.appendChild(el);
  }
  el.href = href;
}

function upsertJsonLd(pathname: string) {
  let el = document.getElementById(JSON_LD_ID) as HTMLScriptElement | null;
  if (!el) {
    el = document.createElement("script");
    el.id = JSON_LD_ID;
    el.type = "application/ld+json";
    document.head.appendChild(el);
  }
  el.textContent = JSON.stringify(buildStructuredDataGraph(pathname));
}

/**
 * Syncs document title, meta tags, canonical URL, and JSON-LD per route.
 * Critical for ranking on a personal name across SPA sub-routes.
 */
export function SiteSeoHead() {
  const { pathname } = useLocation();

  useEffect(() => {
    const meta = resolveSeoMeta(pathname);

    document.title = meta.title;
    upsertCanonical(meta.canonicalUrl);
    upsertMeta("robots", INDEX_ROBOTS);
    upsertMeta("googlebot", INDEX_ROBOTS);

    upsertMeta("description", meta.description);
    upsertMeta("author", SITE_OWNER_FULL_NAME);
    upsertMeta("application-name", meta.title);

    upsertMeta("og:title", meta.title, "property");
    upsertMeta("og:description", meta.description, "property");
    upsertMeta("og:url", meta.canonicalUrl, "property");
    upsertMeta("og:type", meta.ogType, "property");
    upsertMeta("og:image", SITE_OG_IMAGE, "property");
    upsertMeta("og:site_name", SITE_OWNER_FULL_NAME, "property");
    upsertMeta("og:locale", "en_US", "property");

    upsertMeta("twitter:card", "summary_large_image");
    upsertMeta("twitter:title", meta.title);
    upsertMeta("twitter:description", meta.description);
    upsertMeta("twitter:image", SITE_OG_IMAGE);

    upsertJsonLd(pathname);
  }, [pathname]);

  return null;
}

/**
 * Marks the current page `noindex` and drops its canonical, for pages that
 * render "not found". Vercel serves every path with a 200 (SPA rewrite), so
 * without this Google files bad URLs as soft 404s.
 *
 * SiteSeoHead renders before the route outlet, so its effect runs first on
 * every navigation and resets robots to `index`; this re-applies `noindex`
 * after it, keyed on the pathname.
 */
export function useNoIndex() {
  const { pathname } = useLocation();

  useEffect(() => {
    upsertMeta("robots", NOINDEX_ROBOTS);
    upsertMeta("googlebot", NOINDEX_ROBOTS);
    document.querySelector('link[rel="canonical"]')?.remove();
    document.querySelector('meta[property="og:url"]')?.remove();
    document.title = `Not found | ${SITE_OWNER_FULL_NAME}`;
  }, [pathname]);
}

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
  /** Series the article belongs to, e.g. "BASIS". */
  series: { name: string; path: string };
};

/**
 * Gives one article page its own title, description and Article JSON-LD with
 * AJ as the author, instead of the section-wide meta from SiteSeoHead. Same
 * ordering trick as useNoIndex: this effect runs after SiteSeoHead's on each
 * navigation, so it overrides it. Changes nothing on the page itself.
 */
export function useArticleSeo(article: ArticleSeo | null) {
  const path = article?.path;
  const title = article?.title;
  const headline = article?.headline;
  const description = article?.description;
  const datePublished = article?.datePublished;
  const seriesName = article?.series.name;
  const seriesPath = article?.series.path;

  useEffect(() => {
    if (!path || !title || !headline || !description || !datePublished) return;
    const base = SITE_OWNER_DOMAIN.replace(/\/$/, "");
    const url = `${base}${path}`;

    document.title = title;
    upsertMeta("description", description);
    upsertMeta("application-name", title);
    upsertMeta("og:title", title, "property");
    upsertMeta("og:description", description, "property");
    upsertMeta("og:type", "article", "property");
    upsertMeta("twitter:title", title);
    upsertMeta("twitter:description", description);

    let el = document.getElementById(ARTICLE_JSON_LD_ID) as HTMLScriptElement | null;
    if (!el) {
      el = document.createElement("script");
      el.id = ARTICLE_JSON_LD_ID;
      el.type = "application/ld+json";
      document.head.appendChild(el);
    }
    el.textContent = JSON.stringify({
      "@context": "https://schema.org",
      "@type": "Article",
      "@id": `${url}#article`,
      headline,
      description,
      url,
      mainEntityOfPage: url,
      datePublished,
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
      isPartOf: seriesName && seriesPath
        ? { "@type": "Periodical", name: seriesName, url: `${base}${seriesPath}` }
        : undefined,
    });

    return () => {
      document.getElementById(ARTICLE_JSON_LD_ID)?.remove();
    };
  }, [path, title, headline, description, datePublished, seriesName, seriesPath]);
}
