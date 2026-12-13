import { readFileSync } from "node:fs";
import path from "node:path";
import react from "@vitejs/plugin-react";
import mdx from "@mdx-js/rollup";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import { imagetools } from "vite-imagetools";
import { defineConfig } from "vite";
import type { PluginOption } from "vite";
import { visualizer } from "rollup-plugin-visualizer";

/** BASIS Field Guide entries: the only MDX that gets maths. */
const GUIDE_MDX = /\/src\/content\/guide\/[^/]+\.mdx$/;

/**
 * `entry.mdx?guide-meta` resolves to just that entry's `export const meta = {…}`,
 * so the guide index can list every entry while each entry's compiled body
 * stays in its own lazy chunk (a plain `import { meta }` would pull the whole
 * body into the index chunk). The meta must be a plain object literal that
 * ends with `};` on its own line, as in `_template.mdx`.
 */
function guideMeta(): PluginOption {
  const SUFFIX = "?guide-meta";
  return {
    name: "guide-meta",
    enforce: "pre",
    // Dev only: an added or deleted entry changes the topic list, which Vite's
    // glob handling doesn't refresh for this virtual query. Drop the cached
    // entry and topic modules and reload the page.
    configureServer(server) {
      const refresh = (file: string) => {
        if (!GUIDE_MDX.test(file.split(path.sep).join("/"))) return;
        for (const file of ["src/lib/guideEntries.ts", "src/lib/guideTopics.ts"]) {
          server.moduleGraph.getModulesByFile(path.resolve(__dirname, file))?.forEach((mod) => server.moduleGraph.invalidateModule(mod));
        }
        server.ws.send({ type: "full-reload" });
      };
      server.watcher.on("add", refresh);
      server.watcher.on("unlink", refresh);
    },
    async resolveId(source, importer) {
      if (!source.endsWith(SUFFIX)) return null;
      const resolved = await this.resolve(source.slice(0, -SUFFIX.length), importer, { skipSelf: true });
      return resolved ? `\0${resolved.id}${SUFFIX}` : null;
    },
    load(id) {
      if (!id.startsWith("\0") || !id.endsWith(SUFFIX)) return null;
      const file = id.slice(1, -SUFFIX.length);
      this.addWatchFile(file);
      const source = readFileSync(file, "utf8");
      const block = source.match(/^export const meta = \{[\s\S]*?^\};$/m);
      if (!block) this.error(`${file}: no \`export const meta = {…};\` block (see src/content/guide/_template.mdx)`);
      return block[0];
    },
  };
}

/**
 * `issue.mdx?reading-time` resolves to `export default <minutes>;`, the issue's
 * reading time, counted from its prose at build time. The BASIS index shows it
 * on every row without pulling any issue's text into the index. Counts words
 * outside the meta block, imports, JSX/HTML tags, link targets and code fences,
 * at 230 words a minute.
 */
function readingTime(): PluginOption {
  const SUFFIX = "?reading-time";
  return {
    name: "reading-time",
    enforce: "pre",
    async resolveId(source, importer) {
      if (!source.endsWith(SUFFIX)) return null;
      const resolved = await this.resolve(source.slice(0, -SUFFIX.length), importer, { skipSelf: true });
      return resolved ? `\0${resolved.id}${SUFFIX}` : null;
    },
    load(id) {
      if (!id.startsWith("\0") || !id.endsWith(SUFFIX)) return null;
      const file = id.slice(1, -SUFFIX.length);
      this.addWatchFile(file);
      const prose = readFileSync(file, "utf8")
        .replace(/^export const meta = \{[\s\S]*?^\};$/m, " ")
        .replace(/^(import|export) .*$/gm, " ")
        .replace(/^```[\s\S]*?^```$/gm, " ")
        .replace(/<[^>]*>/g, " ")
        .replace(/\]\([^)]*\)/g, " ")
        .replace(/\{[^}]*\}/g, " ");
      const words = prose.match(/[\p{L}\p{N}][\p{L}\p{N}'’.,%$-]*/gu)?.length ?? 0;
      return `export default ${Math.max(1, Math.round(words / 230))};`;
    },
  };
}

export default defineConfig(({ isSsrBuild }) => ({
  envPrefix: ["VITE_", "NEXT_PUBLIC_"],
  // hydra-synth (via regl/streaming deps) references Node's `global`, which browsers don't define
  define: {
    global: "globalThis",
  },
  build: {
    rollupOptions: {
      // The prerender's SSR build (scripts/prerender.mjs) leaves node_modules external,
      // and Rollup refuses a manual chunk whose entry is external.
      output: isSsrBuild ? {} : {
        manualChunks: {
          // List the path the app imports: `react-dom/client` (not `react-dom`) is where the renderer lives.
          "vendor-react": ["react", "react-dom", "react-dom/client", "react-router-dom"],
          "vendor-p5": ["p5"],
          "vendor-hydra": ["hydra-synth"],
          "vendor-motion": ["gsap", "lenis"],
          "vendor-xterm": ["@xterm/xterm", "@xterm/addon-fit"],
          "vendor-supabase": ["@supabase/supabase-js"],
          "vendor-analytics": ["@vercel/analytics/react"],
        },
      },
    },
    chunkSizeWarningLimit: 800,
  },
  plugins: [
    // GFM adds tables, strikethrough and autolinks (BASIS issues use tables).
    guideMeta(),
    readingTime(),
    mdx({ remarkPlugins: [remarkGfm], exclude: GUIDE_MDX }),
    // Field Guide entries also get maths. Scoped to the guide because issues 001 and
    // 002 are full of literal "$" that a global remark-math would turn into equations;
    // singleDollarTextMath: false keeps a stray "$5" in guide prose as text, so guide
    // maths is always $$…$$. KaTeX renders at build time, so the browser only gets its
    // CSS and fonts (imported by src/pages/Guide.tsx), and no vendor chunk is needed.
    mdx({
      include: GUIDE_MDX,
      remarkPlugins: [remarkGfm, [remarkMath, { singleDollarTextMath: false }]],
      rehypePlugins: [rehypeKatex],
    }),
    // MDX must be handled only by @mdx-js/rollup — do not pass .mdx/.md through react-babel.
    react({ include: /\.(jsx|js|tsx|ts)$/ }),
    imagetools({
      // imagetools' default `include` is case-sensitive, so an image saved as
      // `.JPG` silently bypasses the plugin and resolves to a plain URL string
      // instead of a picture object — which then blows up in <ResponsivePicture>.
      // Same list as the default, matched case-insensitively.
      include: /^[^?]+\.(avif|gif|heif|jpeg|jpg|png|tiff|webp)(\?.*)?$/i,
      defaultDirectives: (url) => {
        // Only apply defaults to imports that opt in with `?responsive`.
        // Produces a <picture>-shaped object with WebP + JPG variants at 1024/2048 widths.
        // AVIF dropped: sharp's AVIF encoder is ~10x slower than WebP and pushed the Vercel
        // build past 10 min for 75 photos. WebP is supported in every modern browser and gives
        // ~95% of AVIF's compression at a fraction of the build cost.
        if (url.searchParams.has("responsive")) {
          return new URLSearchParams({
            format: "webp;jpg",
            w: "1024;2048",
            as: "picture",
          });
        }
        return new URLSearchParams();
      },
    }),
    process.env.ANALYZE === "1" &&
      visualizer({
        open: false,
        filename: "dist/stats.html",
        gzipSize: true,
        brotliSize: true,
      }),
  ].filter(Boolean) as PluginOption[],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  optimizeDeps: {
    include: ["hydra-synth", "p5"],
  },
}));
