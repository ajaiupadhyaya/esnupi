# BASIS issues

Each issue of BASIS is one `.mdx` file in this folder. It appears at
`/basis` (the issue list) and `/basis/<filename>` (the issue itself) as soon as
it is committed and deployed. Nothing else needs editing.

1. Copy `_template.mdx` to a new file named after the issue, e.g.
   `2026-10-12.mdx` or `001-rates-reprice.mdx`. The filename becomes the URL.
2. Fill in `export const meta` at the top: `number`, `title`, `date` (ISO,
   `YYYY-MM-DD`), an optional one-line `dek`, and `topics`: one to three ids
   from `src/lib/basisTopics.ts` (`ai`, `compute`, `film`, `forecasting`,
   `markets`, `privacy`, `risk`, `valuation`), most important first. The index
   tags and filters by them; add a topic there, with its colour, if none fits.
   The dek is what a reader sees when they open the row, and the reading time is
   counted for you at build time. A title with a colon or a question mark splits
   there: the part before it is underlined in the index.
3. Write the issue below it in Markdown. Headings, lists, tables, links, bold and
   italics all work. Images go in `public/basis/` and are referenced as
   `/basis/<file>`.
4. Commit and push. Issues are sorted by `number`, newest first.

Files that start with `_` are ignored, so the template never ships.
