import path from "node:path";
import react from "@vitejs/plugin-react";
import mdx from "@mdx-js/rollup";
import remarkGfm from "remark-gfm";
import { imagetools } from "vite-imagetools";
import { defineConfig } from "vite";
import type { PluginOption } from "vite";
import { visualizer } from "rollup-plugin-visualizer";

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
    mdx({ remarkPlugins: [remarkGfm] }),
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
