import { useEffect } from "react";
import { useLocation } from "react-router-dom";
import { resolveSeoMeta, SITE_OG_IMAGE } from "@/lib/seoMeta";
import { buildStructuredDataGraph } from "@/lib/structuredData";
import { buildArticleJsonLd, type ArticleSeo } from "@/lib/articleSeo";
import { SITE_OWNER_FULL_NAME } from "@/lib/siteIdentity";

/* The prerendered HTML ships both scripts with these ids, so the client updates them in place. */
export const JSON_LD_ID = "site-json-ld";
export const ARTICLE_JSON_LD_ID = "article-json-ld";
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

/**
 * Gives one article page its own title, description and Article JSON-LD with
 * AJ as the author, instead of the section-wide meta from SiteSeoHead. Same
 * ordering trick as useNoIndex: this effect runs after SiteSeoHead's on each
 * navigation, so it overrides it. Changes nothing on the page itself.
 *
 * The prerendered HTML for each article already carries these values (see
 * `src/entry-prerender.tsx`), so on first load this rewrites them in place.
 */
export function useArticleSeo(article: ArticleSeo | null) {
  // Keyed on the serialized article so a fresh object each render doesn't re-run the effect.
  const key = article ? JSON.stringify(article) : null;

  useEffect(() => {
    if (!key) return;
    const a = JSON.parse(key) as ArticleSeo;

    document.title = a.title;
    upsertMeta("description", a.description);
    upsertMeta("application-name", a.title);
    upsertMeta("og:title", a.title, "property");
    upsertMeta("og:description", a.description, "property");
    upsertMeta("og:type", "article", "property");
    upsertMeta("twitter:title", a.title);
    upsertMeta("twitter:description", a.description);

    let el = document.getElementById(ARTICLE_JSON_LD_ID) as HTMLScriptElement | null;
    if (!el) {
      el = document.createElement("script");
      el.id = ARTICLE_JSON_LD_ID;
      el.type = "application/ld+json";
      document.head.appendChild(el);
    }
    el.textContent = JSON.stringify(buildArticleJsonLd(a));

    return () => {
      document.getElementById(ARTICLE_JSON_LD_ID)?.remove();
    };
  }, [key]);
}
