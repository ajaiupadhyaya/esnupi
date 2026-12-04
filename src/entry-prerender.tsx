/**
 * Build-time prerender entry. `scripts/prerender.mjs` builds this with Vite's
 * SSR mode after the client build, then writes one HTML file per indexable
 * route. Never imported by the client bundle.
 *
 * For each route it returns the head the client would end up with once
 * SiteSeoHead (and, on a BASIS issue, useArticleSeo) has run, plus the page's
 * rendered markup. Both come from the same functions the client calls, so the
 * raw HTML and the hydrated page say the same thing.
 */
import { prerender } from "react-dom/static";
import { StaticRouter } from "react-router-dom";
import App from "@/App";
import { buildArticleJsonLd } from "@/lib/articleSeo";
import { BASIS_ISSUES, basisArticleSeo } from "@/lib/basisIssues";
import { GUIDE_TOPICS, guideArticleSeo, guideTopicPath } from "@/lib/guideTopics";
import { resolveSeoMeta, SITE_INDEXABLE_ROUTES } from "@/lib/seoMeta";
import { buildStructuredDataGraph } from "@/lib/structuredData";

export { ARTICLE_JSON_LD_ID, JSON_LD_ID } from "@/components/seo/SiteSeoHead";

export type PrerenderedPage = {
  path: string;
  title: string;
  description: string;
  canonicalUrl: string;
  ogType: string;
  /** The site graph SiteSeoHead writes into #site-json-ld. */
  jsonLd: unknown;
  /** The Article useArticleSeo writes into #article-json-ld (BASIS issues and Field Guide entries). */
  articleJsonLd?: unknown;
  /** The route's rendered markup, as React would put it inside #root. */
  body: string;
};

/** Every route that gets its own HTML file. `/desktop` is deliberately absent. */
export function prerenderPaths(): string[] {
  return [
    ...SITE_INDEXABLE_ROUTES.map((r) => r.path),
    ...BASIS_ISSUES.map((i) => `/basis/${i.slug}`),
    ...GUIDE_TOPICS.map((t) => guideTopicPath(t.slug)),
  ];
}

async function renderBody(path: string): Promise<string> {
  const errors: unknown[] = [];
  const { prelude } = await prerender(
    <StaticRouter location={path}>
      <App />
    </StaticRouter>,
    { onError: (error) => void errors.push(error) },
  );
  const html = await new Response(prelude).text();
  // A render error would otherwise ship a half-rendered or client-fallback page.
  if (errors.length) throw new AggregateError(errors, `prerender ${path} failed`);
  return html;
}

export async function prerenderPage(path: string): Promise<PrerenderedPage> {
  const meta = resolveSeoMeta(path);
  const issue = BASIS_ISSUES.find((i) => `/basis/${i.slug}` === path);
  const topic = GUIDE_TOPICS.find((t) => guideTopicPath(t.slug) === path);
  const article = issue ? basisArticleSeo(issue) : topic ? guideArticleSeo(topic) : null;

  return {
    path,
    title: article?.title ?? meta.title,
    description: article?.description ?? meta.description,
    canonicalUrl: meta.canonicalUrl,
    ogType: article ? "article" : meta.ogType,
    jsonLd: buildStructuredDataGraph(path),
    articleJsonLd: article ? buildArticleJsonLd(article) : undefined,
    body: await renderBody(path),
  };
}
