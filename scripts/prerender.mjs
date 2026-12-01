#!/usr/bin/env node
/**
 * Build-time prerender: gives every indexable route its own HTML file, so a
 * crawler's first fetch of /basis/011-… gets that issue's title, description,
 * canonical, JSON-LD and text instead of the home page's index.html.
 *
 * Runs after `vite build` (see `npm run build`):
 *   1. Builds src/entry-prerender.tsx with Vite's SSR mode (same config and
 *      plugins as the client build, so MDX and imagetools behave the same).
 *   2. Renders each route with react-dom/static's `prerender`, which waits for
 *      the lazy route chunks, inside a StaticRouter.
 *   3. Writes dist/<route>/index.html from the client build's index.html.
 *
 * Why the rendered markup goes in visually hidden, and the client still uses
 * createRoot (not hydrateRoot): what a visitor sees before the JS runs stays
 * exactly what it is today (the page background), so nothing can flash, the
 * Galton intro and GSAP/Lenis motion start exactly as before, and canvas,
 * sessionStorage and media-query code can't cause hydration mismatches.
 * React clears #root on its first render, so the copy is gone once the page
 * paints. It is the same markup the page renders, minus media and styling:
 * the index.html crawler fallback, extended to the whole page.
 *
 * dist/index.html becomes the prerendered home page. The untouched client
 * shell is kept as dist/spa.html, which vercel.json serves for every path
 * without a file of its own (unknown paths, /desktop).
 */
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { build } from "vite";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const DIST = join(ROOT, "dist");
const SSR_OUT = join(ROOT, "node_modules", ".cache", "prerender");
const SHELL = join(DIST, "spa.html");

const START = "<!--prerender:start-->";
const END = "<!--prerender:end-->";

function escapeAttr(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/"/g, "&quot;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

/** JSON for an inline data block; `<` escaped so content can't close the tag. */
function jsonScript(id, data) {
  const json = JSON.stringify(data).replace(/</g, "\\u003c");
  return `<script id="${id}" type="application/ld+json">${json}</script>`;
}

/** Same contract as SiteSeoHead's upsertMeta: replace the tag if present, else add it. */
function upsertMeta(html, attr, key, content) {
  const tag = `<meta ${attr}="${key}" content="${escapeAttr(content)}" />`;
  const re = new RegExp(`<meta\\s+${attr}="${key.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}"[^>]*>`);
  return re.test(html) ? html.replace(re, tag) : html.replace("</head>", `  ${tag}\n  </head>`);
}

/**
 * Markup → plain semantic HTML. Media and frames go (a hidden <img> or
 * <iframe> still downloads), and so do class/style/id/data attributes, so
 * nothing in the copy can pick up a site style, position itself or claim an
 * anchor before React replaces it.
 */
function toCrawlerMarkup(html) {
  let out = html.replace(/<!--[\s\S]*?-->/g, "");
  for (const tag of ["script", "style", "template", "noscript", "svg", "canvas", "video", "audio", "iframe", "picture", "object", "title"]) {
    out = out.replace(new RegExp(`<${tag}\\b[\\s\\S]*?</${tag}>`, "gi"), "");
  }
  out = out.replace(/<(img|source|link|meta|embed|track)\b[^>]*>/gi, "");
  out = out.replace(/\s(?:class|style|id|data-[\w-]+|aria-hidden|tabindex)="[^"]*"/g, "");
  out = out.replace(/\s(?:class|style|id|data-[\w-]+|aria-hidden|tabindex)(?=[\s>/])/g, "");
  out = out.replace(/<div>\s*<\/div>/g, "");
  return out;
}

/** Inline so the copy is hidden even if the browser paints before the end-of-body <style>. */
const HIDDEN_STYLE =
  "position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0";

function renderDocument(template, page, ids) {
  let html = template;

  html = html.replace(/<title>[\s\S]*?<\/title>/, `<title>${escapeAttr(page.title)}</title>`);
  html = upsertMeta(html, "name", "description", page.description);
  html = upsertMeta(html, "name", "application-name", page.title);
  html = upsertMeta(html, "property", "og:title", page.title);
  html = upsertMeta(html, "property", "og:description", page.description);
  html = upsertMeta(html, "property", "og:type", page.ogType);
  html = upsertMeta(html, "name", "twitter:title", page.title);
  html = upsertMeta(html, "name", "twitter:description", page.description);

  // The shell has no canonical (it is served for every path); each route file does.
  const canonical =
    `<link rel="canonical" href="${escapeAttr(page.canonicalUrl)}" />\n` +
    `    <meta property="og:url" content="${escapeAttr(page.canonicalUrl)}" />`;
  const noCanonicalNote = /<!--\s*No canonical or og:url here[\s\S]*?-->/;
  if (!noCanonicalNote.test(html)) throw new Error("index.html: canonical placeholder comment not found");
  html = html.replace(noCanonicalNote, canonical);

  // SiteSeoHead and useArticleSeo find these by id and rewrite them in place.
  const ldRe = /<script type="application\/ld\+json">[\s\S]*?<\/script>/;
  if (!ldRe.test(html)) throw new Error("index.html: JSON-LD block not found");
  let ld = jsonScript(ids.JSON_LD_ID, page.jsonLd);
  if (page.articleJsonLd) ld += `\n    ${jsonScript(ids.ARTICLE_JSON_LD_ID, page.articleJsonLd)}`;
  html = html.replace(ldRe, () => ld);

  const start = html.indexOf(START);
  const end = html.indexOf(END);
  if (start < 0 || end < start) throw new Error(`index.html: ${START} … ${END} markers not found in #root`);
  const fallback = html.slice(start + START.length, end);
  // Keep the shell's site and profile navs so every page links every section.
  const navs = fallback.match(/<nav[\s\S]*?<\/nav>/g)?.join("\n") ?? "";
  const body =
    `${START}<div class="seo-visually-hidden" style="${HIDDEN_STYLE}">` +
    `${toCrawlerMarkup(page.body)}\n${navs}</div>${END}`;
  html = html.slice(0, start) + body + html.slice(end + END.length);

  return html;
}

function outFile(path) {
  return path === "/" ? join(DIST, "index.html") : join(DIST, path.slice(1), "index.html");
}

async function main() {
  if (!existsSync(join(DIST, "index.html"))) throw new Error("dist/index.html missing: run vite build first");

  // Idempotent: a second run starts from the shell, not from the prerendered home page.
  if (!existsSync(SHELL)) writeFileSync(SHELL, readFileSync(join(DIST, "index.html"), "utf8"));
  const template = readFileSync(SHELL, "utf8");

  rmSync(SSR_OUT, { recursive: true, force: true });
  await build({
    root: ROOT,
    configFile: join(ROOT, "vite.config.ts"),
    mode: "production",
    logLevel: "warn",
    build: {
      ssr: "src/entry-prerender.tsx",
      outDir: SSR_OUT,
      emptyOutDir: true,
      copyPublicDir: false,
      rollupOptions: { output: { entryFileNames: "entry-prerender.mjs" } },
    },
  });

  const entry = await import(pathToFileURL(join(SSR_OUT, "entry-prerender.mjs")).href);
  const ids = { JSON_LD_ID: entry.JSON_LD_ID, ARTICLE_JSON_LD_ID: entry.ARTICLE_JSON_LD_ID };

  const paths = entry.prerenderPaths();
  for (const path of paths) {
    const page = await entry.prerenderPage(path);
    const html = renderDocument(template, page, ids);

    // Guard rails: the whole point is the right title and the name in the raw HTML.
    if (!html.includes(`<title>${escapeAttr(page.title)}</title>`)) throw new Error(`${path}: title missing`);
    const body = html.slice(html.indexOf(START), html.indexOf(END));
    if (!/<h1[\s>]/.test(body)) throw new Error(`${path}: rendered body has no <h1>`);
    if (body.replace(/<[^>]+>/g, "").trim().length < 200) throw new Error(`${path}: rendered body is nearly empty`);

    const file = outFile(path);
    mkdirSync(dirname(file), { recursive: true });
    writeFileSync(file, html);
    console.log(`prerender ${path.padEnd(48)} → ${file.slice(ROOT.length + 1)}  (${(html.length / 1024).toFixed(1)} kB)`);
  }
  console.log(`prerender: ${paths.length} routes`);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
