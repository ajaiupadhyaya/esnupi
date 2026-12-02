// BASIS Field Guide: checks on the built site. Run after `npm run build`:
//   npm run build && npm run test:guide:dist
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";

const read = (p) => readFileSync(new URL(`../${p}`, import.meta.url), "utf8");
const exists = (p) => existsSync(new URL(`../${p}`, import.meta.url));
const SITE = "https://www.ajaiupadhyaya.com";

/** The prerendered page copy inside #root, as crawlers get it. */
function body(html, path) {
  const start = html.indexOf("<!--prerender:start-->");
  const end = html.indexOf("<!--prerender:end-->");
  assert.ok(start >= 0 && end > start, `${path}: prerender markers missing`);
  return html.slice(start, end);
}

const sitemap = read("public/sitemap.xml");
const assets = readdirSync(new URL("../dist/assets/", import.meta.url));

// The index.
assert.ok(exists("dist/basis/guide/index.html"), "dist/basis/guide/index.html missing");
assert.ok(read("dist/basis/guide/index.html").includes("<title>BASIS Field Guide"), "index title");
assert.ok(sitemap.includes(`<loc>${SITE}/basis/guide</loc>`), "sitemap has /basis/guide");

// Every published entry.
const slugs = readdirSync(new URL("../src/content/guide/", import.meta.url))
  .filter((f) => f.endsWith(".mdx") && !f.startsWith("_"))
  .map((f) => f.replace(/\.mdx$/, ""));
for (const slug of slugs) {
  const path = `/basis/guide/${slug}`;
  const file = `dist/basis/guide/${slug}/index.html`;
  assert.ok(exists(file), `${path}: not prerendered`);
  const html = read(file);
  const ld = html.match(/<script[^>]*id="article-json-ld"[^>]*>([\s\S]*?)<\/script>/);
  assert.ok(ld, `${path}: article JSON-LD missing`);
  const article = JSON.parse(ld[1]);
  assert.equal(article["@type"], "TechArticle", `${path}: JSON-LD type`);
  assert.ok(article.dateModified, `${path}: JSON-LD dateModified`);
  const copy = body(html, path);
  // Hidden-text guard: maths lives only at levels 3–4, so the default-level copy has none.
  // The prerender strips class attributes, so look for KaTeX's MathML, not its classes.
  assert.ok(!copy.includes("<math"), `${path}: prerendered copy contains level 3–4 maths`);
  const checked = [...copy.matchAll(/<input\b[^>]*>/g)].map((m) => m[0]).filter((tag) => /\schecked(?=[\s=>/])/.test(tag));
  assert.equal(checked.length, 1, `${path}: exactly one checked dial stop`);
  assert.ok(/\svalue="2"/.test(checked[0]), `${path}: dial prerenders at level 2`);
  assert.ok(sitemap.includes(`<loc>${SITE}${path}</loc>`), `${path}: missing from public/sitemap.xml`);
  // The body is prerendered, not a loading fallback.
  assert.ok(/<h2[^>]*>Sources<\/h2>/.test(copy), `${path}: prerendered copy is missing the entry body`);
  // Each entry's body is its own chunk, so the index and other entries don't download it.
  assert.ok(assets.some((f) => f.startsWith(`${slug}-`) && f.endsWith(".js")), `${path}: body is not in its own chunk`);
}

// The home page stays light: only the three allowed vendor chunks, and no KaTeX.
const home = read("dist/index.html");
const vendors = [...home.matchAll(/rel="modulepreload"[^>]*href="\/assets\/(vendor-[a-z]+)-/g)].map((m) => m[1]).sort();
assert.deepEqual(vendors, ["vendor-analytics", "vendor-motion", "vendor-react"], "home modulepreloads");
for (const [, href] of home.matchAll(/<link[^>]*rel="stylesheet"[^>]*href="(\/assets\/[^"]+\.css)"/g)) {
  assert.ok(!read(`dist${href}`).includes("KaTeX_"), `home stylesheet ${href} contains KaTeX`);
}

// The BASIS index links to the guide.
assert.ok(read("dist/basis/index.html").includes('href="/basis/guide"'), "/basis links to the Field Guide");

console.log(`guide-dist: all checks passed (${slugs.length} entries)`);
