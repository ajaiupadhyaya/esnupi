import {
  SITE_BRAND,
  SITE_OWNER_DOMAIN,
  SITE_OWNER_FULL_NAME,
  SITE_OWNER_GITHUB,
  SITE_OWNER_LINKEDIN,
  SITE_OWNER_SUBSTACK,
} from "@/lib/siteIdentity";

export const SITE_OG_IMAGE = `${SITE_OWNER_DOMAIN}og-cover.png`;

export type SeoMeta = {
  title: string;
  description: string;
  canonicalPath: string;
  ogType: "website" | "profile";
};

const BASE = SITE_OWNER_DOMAIN.replace(/\/$/, "");

/** Indexable public routes (used for sitemap + internal SEO nav). */
export const SITE_INDEXABLE_ROUTES = [
  { path: "/", label: `${SITE_OWNER_FULL_NAME} home` },
  { path: "/publications", label: `${SITE_OWNER_FULL_NAME} publications and project reports` },
  { path: "/resume", label: `${SITE_OWNER_FULL_NAME} résumé (PDF)` },
  { path: "/basis", label: `BASIS, research notes by ${SITE_OWNER_FULL_NAME}` },
  { path: "/gallery", label: `${SITE_OWNER_FULL_NAME} photography gallery` },
  { path: "/film", label: `${SITE_OWNER_FULL_NAME} film photography` },
  { path: "/photolab", label: `${SITE_OWNER_FULL_NAME} film developing lab` },
  { path: "/feltmoon", label: `${SITE_OWNER_FULL_NAME} felt moon room` },
] as const;

export const SITE_PROFILE_LINKS = [
  { href: SITE_OWNER_GITHUB, label: `${SITE_OWNER_FULL_NAME} on GitHub`, rel: "me" },
  { href: SITE_OWNER_LINKEDIN, label: `${SITE_OWNER_FULL_NAME} on LinkedIn`, rel: "me" },
  { href: SITE_OWNER_SUBSTACK, label: `${SITE_OWNER_FULL_NAME} on Substack`, rel: "me" },
  { href: `mailto:ajaiupad@gmail.com`, label: `Email ${SITE_OWNER_FULL_NAME}` },
] as const;

function canonicalUrl(path: string) {
  if (path === "/" || path === "/desktop") return `${BASE}/`;
  return `${BASE}${path}`;
}

export function resolveSeoMeta(pathname: string): SeoMeta & { canonicalUrl: string } {
  const normalized = pathname.replace(/\/+$/, "") || "/";

  if (normalized === "/basis" || normalized.startsWith("/basis/")) {
    return {
      title: `BASIS — Research Notes | ${SITE_OWNER_FULL_NAME}`,
      description: `BASIS is a set of research notes by ${SITE_OWNER_FULL_NAME}: models, experiments, and what the numbers said.`,
      canonicalPath: normalized,
      ogType: "website",
      canonicalUrl: canonicalUrl(normalized),
    };
  }

  if (normalized === "/publications") {
    return {
      title: `${SITE_OWNER_FULL_NAME} — Publications | ${SITE_BRAND}`,
      description: `Research reports by ${SITE_OWNER_FULL_NAME}: AI delegation, prediction markets, private credit, GPU depreciation, computer vision, machine learning, and option pricing. Read in the browser or download the PDF.`,
      canonicalPath: "/publications",
      ogType: "website",
      canonicalUrl: canonicalUrl("/publications"),
    };
  }

  if (normalized === "/gallery") {
    return {
      title: `${SITE_OWNER_FULL_NAME} — Photography Gallery | ${SITE_BRAND}`,
      description: `Film and study photography by ${SITE_OWNER_FULL_NAME}. Gallery of images and sequences from ${SITE_OWNER_FULL_NAME}'s portfolio.`,
      canonicalPath: "/gallery",
      ogType: "website",
      canonicalUrl: canonicalUrl("/gallery"),
    };
  }

  if (normalized === "/resume") {
    return {
      title: `${SITE_OWNER_FULL_NAME} — Résumé | ${SITE_BRAND}`,
      description: `The one-page résumé of ${SITE_OWNER_FULL_NAME}: financial engineering at VCU, research, internships, and skills. View it or download the PDF.`,
      canonicalPath: "/resume",
      ogType: "profile",
      canonicalUrl: canonicalUrl("/resume"),
    };
  }

  if (normalized === "/film") {
    return {
      title: `${SITE_OWNER_FULL_NAME} — Film Photography | ${SITE_BRAND}`,
      description: `35mm and 110mm film photographs by ${SITE_OWNER_FULL_NAME}. New York, Richmond, California, and Charlottesville, scanned and catalogued on ajaiupadhyaya.com.`,
      canonicalPath: "/film",
      ogType: "website",
      canonicalUrl: canonicalUrl("/film"),
    };
  }

  if (normalized === "/photolab") {
    return {
      title: `literaturevendingmachine photolab — Film Developing & Scanning | ${SITE_BRAND}`,
      description:
        "C-41, black & white, and ECN-2 film developing and scanning, hand-processed in Richmond & Midlothian, Virginia. Mail-in orders welcome nationwide.",
      canonicalPath: "/photolab",
      ogType: "website",
      canonicalUrl: canonicalUrl("/photolab"),
    };
  }

  if (normalized === "/feltmoon") {
    return {
      title: `${SITE_OWNER_FULL_NAME} — Felt Moon | ${SITE_BRAND}`,
      description: `Interactive felt room and horizontal scroll experience by ${SITE_OWNER_FULL_NAME}. Part of the ${SITE_OWNER_FULL_NAME} portfolio.`,
      canonicalPath: "/feltmoon",
      ogType: "website",
      canonicalUrl: canonicalUrl("/feltmoon"),
    };
  }

  return {
    title: `${SITE_OWNER_FULL_NAME} — Official Portfolio | ${SITE_BRAND}`,
    description: `${SITE_OWNER_FULL_NAME}: finance and quantitative work, film photography, and writing. Richmond, VA.`,
    canonicalPath: "/",
    ogType: "profile",
    canonicalUrl: canonicalUrl("/"),
  };
}
