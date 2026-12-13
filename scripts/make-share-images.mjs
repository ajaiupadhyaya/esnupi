// Renders the link-preview card (public/og-cover.png, 1200×630) and the iOS
// home-screen icon (public/apple-touch-icon.png, 180×180).
//
// Both use the home page's panel blue and a stack of beads in the shape of a
// bell curve, the picture the "Fig. 0" loading animation builds. Text is set
// in Helvetica like the home page; sharp renders SVG text with the fonts
// installed on the machine, so run this on macOS.
//
//   node scripts/make-share-images.mjs

import sharp from "sharp";
import { fileURLToPath } from "node:url";

const BLUE = "#004225";
const OUT = (name) => fileURLToPath(new URL(`../public/${name}`, import.meta.url));

/** Beads stacked in `columns` columns whose heights follow a normal curve. */
function beads({ columns, sigma, tallest, r, gap, cx, baseline }) {
  const step = 2 * r + gap;
  const mid = (columns - 1) / 2;
  const left = cx - mid * step;
  const out = [];
  for (let k = 0; k < columns; k += 1) {
    const z = (k - mid) / sigma;
    const count = Math.max(1, Math.round(tallest * Math.exp(-0.5 * z * z)));
    for (let j = 0; j < count; j += 1) {
      const x = left + k * step;
      const y = baseline - r - j * step;
      out.push(`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${r}" fill="#f7f5e9"/>`);
    }
  }
  return out.join("");
}

const SANS = "Helvetica Neue, Helvetica, Arial, sans-serif";
const MONO = "Menlo, Monaco, Courier New, monospace";

const og = `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <rect width="1200" height="630" fill="#f7f5e9"/>
  <rect width="440" height="630" fill="${BLUE}"/>
  <line x1="40" y1="520" x2="400" y2="520" stroke="#f7f5e9" stroke-width="1.5"/>
  ${beads({ columns: 19, sigma: 3.4, tallest: 17, r: 7.5, gap: 2.5, cx: 220, baseline: 516 })}
  <text x="40" y="574" font-family="${MONO}" font-size="17" fill="#f7f5e9">Fig. 0</text>
  <text x="504" y="120" font-family="${MONO}" font-size="20" fill="${BLUE}">ajaiupadhyaya.com</text>
  <text x="500" y="300" font-family="${SANS}" font-size="92" font-weight="700" letter-spacing="-3" fill="#000">Ajai</text>
  <text x="500" y="392" font-family="${SANS}" font-size="92" font-weight="700" letter-spacing="-3" fill="#000">Upadhyaya</text>
  <text x="504" y="478" font-family="${MONO}" font-size="20" fill="#000">Quantitative research, finance,</text>
  <text x="504" y="508" font-family="${MONO}" font-size="20" fill="#000">and film photography.</text>
  <text x="504" y="574" font-family="${MONO}" font-size="17" fill="#a3a3a3">Publications · BASIS research notes · Film</text>
</svg>`;

const icon = `<svg xmlns="http://www.w3.org/2000/svg" width="180" height="180" viewBox="0 0 180 180">
  <rect width="180" height="180" fill="${BLUE}"/>
  <line x1="26" y1="138" x2="154" y2="138" stroke="#f7f5e9" stroke-width="2"/>
  ${beads({ columns: 11, sigma: 2.1, tallest: 7, r: 5, gap: 2, cx: 90, baseline: 134 })}
</svg>`;

await sharp(Buffer.from(og)).png({ compressionLevel: 9 }).toFile(OUT("og-cover.png"));
await sharp(Buffer.from(icon)).png({ compressionLevel: 9 }).toFile(OUT("apple-touch-icon.png"));
console.log("wrote public/og-cover.png and public/apple-touch-icon.png");
