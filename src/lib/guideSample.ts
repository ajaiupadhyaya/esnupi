/**
 * The home page's Field Guide demo: one passage of a real entry at each
 * reading level. Every `text` is copied verbatim from the entry's MDX (bold
 * as `**…**`, maths as `$$X_y$$`), and `tests/guide.mjs` fails if one stops
 * appearing there, so an edit to the entry can't leave the home page quoting
 * text the guide no longer has. No runtime imports, so the test can load it.
 */
export const GUIDE_SAMPLE = {
  slug: "tokenization",
  entry: "Tokenization",
  section: "How the cuts are learned",
  /** Levels 3 and 4 share the level-3 block; level 4 adds the formal one, so it quotes that. */
  levels: {
    1: {
      lead: "At level 1 the entry reads",
      text: "Nobody writes the phrasebook by hand. A program reads a huge pile of text and keeps noticing which letters most often sit next to each other. It glues the most common pair into a new piece, then does it again, thousands of times.",
    },
    2: {
      lead: "At level 2 the entry reads",
      text: "The most common recipe is called **byte pair encoding**, or BPE. Start with single characters. Count every pair of neighbours across a large sample of text. Join the most frequent pair into a new token, and repeat. Each round adds one entry to the vocabulary.",
    },
    3: {
      lead: "At level 3 the entry reads",
      text: "Training starts from a base alphabet and repeatedly merges the most frequent adjacent pair in the training corpus, recording each merge. Encoding new text replays the merges in the order they were learned.",
    },
    4: {
      lead: "Level 4 adds the formal version",
      text: "Formally, let the corpus be a multiset of pre-tokenized words, each a sequence over the current vocabulary $$V_k$$.",
    },
  },
} as const;

export type SampleRun = { kind: "text" | "bold"; text: string } | { kind: "sub"; base: string; sub: string };

/** Splits a sample into plain, `**bold**` and `$$X_y$$` runs, the only markup the samples use. */
export function parseSample(text: string): SampleRun[] {
  const runs: SampleRun[] = [];
  const re = /\*\*([^*]+)\*\*|\$\$([A-Za-z])_([A-Za-z0-9])\$\$/g;
  let last = 0;
  for (const m of text.matchAll(re)) {
    if (m.index > last) runs.push({ kind: "text", text: text.slice(last, m.index) });
    if (m[1] !== undefined) runs.push({ kind: "bold", text: m[1] });
    else runs.push({ kind: "sub", base: m[2], sub: m[3] });
    last = m.index + m[0].length;
  }
  if (last < text.length) runs.push({ kind: "text", text: text.slice(last) });
  return runs;
}
