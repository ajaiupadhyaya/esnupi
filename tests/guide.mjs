// BASIS Field Guide: pure logic and MDX pipeline checks. Run with `npm run test:guide`.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import ts from "typescript";

/** Load a TS module with no runtime imports, the same way security-regressions.mjs does. */
async function loadTs(path) {
  const source = await readFile(new URL(`../${path}`, import.meta.url), "utf8");
  const code = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 } }).outputText;
  return import(`data:text/javascript;base64,${Buffer.from(code).toString("base64")}`);
}

const level = await loadTs("src/lib/guideLevel.ts");
const cat = await loadTs("src/lib/guideCatalog.ts");

// Reading level: parsing a stored or URL value.
assert.equal(level.parseGuideLevel(3), 3);
assert.equal(level.parseGuideLevel("4"), 4);
for (const bad of [0, 5, 2.5, "2.5", "", " ", "abc", "7", "1e0", null, undefined, {}, NaN]) {
  assert.equal(level.parseGuideLevel(bad), null, `rejects ${JSON.stringify(bad)}`);
}
assert.equal(level.DEFAULT_GUIDE_LEVEL, 2);
assert.equal(level.GUIDE_LEVEL_STORAGE_KEY, "basis:guide-level");
assert.deepEqual(level.GUIDE_LEVELS.map((l) => l.label), ["No background", "Some familiarity", "Technical", "Practitioner"]);
assert.deepEqual(level.GUIDE_LEVELS.map((l) => l.level), [1, 2, 3, 4]);

// Reading level: which <Level> blocks show.
assert.equal(level.levelVisible({}, 1), true);
assert.equal(level.levelVisible({ only: 3 }, 3), true);
assert.equal(level.levelVisible({ only: 3 }, 4), false);
assert.equal(level.levelVisible({ only: 3, from: 1 }, 2), false); // only wins
assert.equal(level.levelVisible({ from: 3 }, 2), false);
assert.equal(level.levelVisible({ from: 3 }, 4), true);
assert.equal(level.levelVisible({ upTo: 2 }, 3), false);
assert.equal(level.levelVisible({ upTo: 2 }, 2), true);
assert.equal(level.levelVisible({ from: 2, upTo: 3 }, 1), false);
assert.equal(level.levelVisible({ from: 2, upTo: 3 }, 3), true);
assert.equal(level.levelVisible({ from: 2, upTo: 3 }, 4), false);

// Keeping the reader's place: which block to pin when the level changes.
// Blocks are in document order; range null means shared (outside any <Level>).
{
  const blocks = [
    { top: -500, range: null },      // shared heading, scrolled past
    { top: 339, range: { from: 3 } }, // the paragraph being read, exists at 3 and 4
    { top: 900, range: null },       // next shared heading, below the fold
  ];
  assert.equal(level.pickAnchor(blocks, 60, 768, 4), 1, "pins the in-view block that survives the change");
  assert.equal(level.pickAnchor(blocks, 60, 768, 2), 2, "a block that disappears is skipped; falls back to the next shared block");
  assert.equal(
    level.pickAnchor([{ top: 100, range: { only: 3 } }, { top: 300, range: null }], 60, 768, 4),
    1,
    "skips an in-view block hidden at the next level",
  );
  assert.equal(level.pickAnchor([{ top: 10, range: null }, { top: 40, range: { only: 2 } }], 60, 768, 4), -1, "nothing at or below the dial");
  assert.equal(level.pickAnchor([], 60, 768, 4), -1);
}

// Catalogue: order and related links.
const e = (slug, part, order) => ({ slug, part, order });
const input = [e("b", 2, 1), e("a", 1, 2), e("c", 1, 1), e("d", 1, 2)];
assert.deepEqual(cat.sortGuideEntries(input).map((x) => x.slug), ["c", "a", "d", "b"]);
assert.deepEqual(input.map((x) => x.slug), ["b", "a", "c", "d"], "sort does not mutate");
assert.deepEqual(
  cat.resolveRelated("tokenization", ["attention", "tokenization", "nope", "attention", "embeddings"], new Set(["tokenization", "attention", "embeddings"])),
  ["attention", "embeddings"],
);
assert.deepEqual(cat.resolveRelated("x", undefined, new Set()), []);
assert.deepEqual(cat.GUIDE_PARTS.map((p) => p.numeral), ["I", "II", "III", "IV", "V"]);
assert.deepEqual(cat.GUIDE_PARTS.map((p) => p.title), [
  "How text becomes numbers",
  "Inside the model",
  "Making a model",
  "Running a model",
  "Opening it up and breaking it",
]);

// The home page's demo quotes a real entry: each passage is verbatim in the MDX, inside a
// <Level> block that shows at that level, and its markup parses into the expected runs.
{
  const sample = await loadTs("src/lib/guideSample.ts");
  const { GUIDE_SAMPLE, parseSample } = sample;
  const src = await readFile(new URL(`../src/content/guide/${GUIDE_SAMPLE.slug}.mdx`, import.meta.url), "utf8");
  assert.ok(src.includes(`## ${GUIDE_SAMPLE.section}`), `home sample: ${GUIDE_SAMPLE.slug} has no section "${GUIDE_SAMPLE.section}"`);
  for (const n of [1, 2, 3, 4]) {
    const { text } = GUIDE_SAMPLE.levels[n];
    const at = src.indexOf(text);
    assert.ok(at >= 0, `home sample level ${n}: no longer verbatim in ${GUIDE_SAMPLE.slug}.mdx`);
    const open = src.lastIndexOf("<Level", at);
    const close = src.lastIndexOf("</Level>", at);
    assert.ok(open > close, `home sample level ${n}: not inside a <Level> block`);
    const props = src.slice(open, src.indexOf(">", open));
    const range = Object.fromEntries([...props.matchAll(/(only|from|upTo)=\{(\d)\}/g)].map((m) => [m[1], Number(m[2])]));
    assert.ok(level.levelVisible(range, n), `home sample level ${n}: its block (${props}>) doesn't show at level ${n}`);
  }
  assert.deepEqual(parseSample("a **b** c $$V_k$$."), [
    { kind: "text", text: "a " },
    { kind: "bold", text: "b" },
    { kind: "text", text: " c " },
    { kind: "sub", base: "V", sub: "k" },
    { kind: "text", text: "." },
  ]);
}

// MDX: guide files get $$ maths through KaTeX, and a single $ stays text.
// Same plugins and options as the guide instance in vite.config.ts.
const { compile } = await import("@mdx-js/mdx");
const { default: remarkGfm } = await import("remark-gfm");
const { default: remarkMath } = await import("remark-math");
const { default: rehypeKatex } = await import("rehype-katex");
const guideOptions = { remarkPlugins: [remarkGfm, [remarkMath, { singleDollarTextMath: false }]], rehypePlugins: [rehypeKatex] };
const compiled = String(await compile("It costs $5 and $10.\n\n$$\nx^2\n$$\n", guideOptions));
assert.ok(compiled.includes("It costs $5 and $10."), "single $ stays text");
assert.ok(compiled.includes("katex") && !compiled.includes("$$"), "$$ block renders through KaTeX");

// Content rules every published entry must keep.
{
  const { readdirSync } = await import("node:fs");
  const dir = new URL("../src/content/guide/", import.meta.url);
  const MONTH = /\b(January|February|March|April|May|June|July|August|September|October|November|December) (19|20)\d\d\b/;
  for (const file of readdirSync(dir).filter((f) => f.endsWith(".mdx") && !f.startsWith("_"))) {
    const src = await readFile(new URL(file, dir), "utf8");
    const news = src.match(/<WhatsNew>([\s\S]*?)<\/WhatsNew>/);
    assert.ok(news, `${file}: has a <WhatsNew> section`);
    const items = news[1].split("\n").filter((l) => /^\s*- /.test(l));
    assert.ok(items.length >= 2, `${file}: What's new has at least two items`);
    for (const item of items) assert.match(item, MONTH, `${file}: every What's new item names a month and year: ${item.slice(0, 60)}`);
    assert.match(src, /^## Sources$/m, `${file}: ends with a Sources section`);
  }
}

// Figures stay legible on a 375px phone: no wider than 560 units, so text scales to at least ~60%.
{
  const { readdirSync } = await import("node:fs");
  const root = new URL("../public/basis/guide/", import.meta.url);
  for (const topic of readdirSync(root)) {
    for (const file of readdirSync(new URL(`${topic}/`, root)).filter((f) => f.endsWith(".svg"))) {
      const svg = await readFile(new URL(`${topic}/${file}`, root), "utf8");
      const width = Number(svg.match(/viewBox="0 0 ([\d.]+) /)?.[1]);
      assert.ok(width > 0 && width <= 560, `${topic}/${file}: viewBox width ${width} is too wide for phones`);
    }
  }
}

console.log("guide: all checks passed");
