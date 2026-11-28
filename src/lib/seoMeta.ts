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
  { path: "/desktop", label: `${SITE_OWNER_FULL_NAME} classic Mac desktop` },
  { path: "/publications", label: `${SITE_OWNER_FULL_NAME} publications and project reports` },
  { path: "/archive", label: `${SITE_OWNER_FULL_NAME} project archive` },
  { path: "/gallery", label: `${SITE_OWNER_FULL_NAME} photography gallery` },
  { path: "/film", label: `${SITE_OWNER_FULL_NAME} film photography` },
  { path: "/inspiration", label: `${SITE_OWNER_FULL_NAME} inspiration wall` },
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
  if (path === "/") return `${BASE}/`;
  return `${BASE}${path}`;
}

export function resolveSeoMeta(pathname: string): SeoMeta & { canonicalUrl: string } {
  const normalized = pathname.replace(/\/+$/, "") || "/";

  if (normalized === "/desktop") {
    return {
      title: `${SITE_OWNER_FULL_NAME} — Macintosh Desktop | ${SITE_BRAND}`,
      description: `Explore ${SITE_OWNER_FULL_NAME}'s portfolio through an interactive classic Mac desktop.`,
      canonicalPath: "/desktop",
      ogType: "website",
      canonicalUrl: canonicalUrl("/desktop"),
    };
  }

  if (normalized === "/publications") {
    return {
      title: `${SITE_OWNER_FULL_NAME} — Publications | ${SITE_BRAND}`,
      description: `Research reports, notes and software technical briefs by ${SITE_OWNER_FULL_NAME}: AI delegation, prediction markets, risk engines, private credit, privacy auditing, quant methods, and the apps he builds. Read in the browser or download the PDF.`,
      canonicalPath: "/publications",
      ogType: "website",
      canonicalUrl: canonicalUrl("/publications"),
    };
  }

  if (normalized === "/archive") {
    return {
      title: `${SITE_OWNER_FULL_NAME} — Project Archive | ${SITE_BRAND}`,
      description: `Selected software, design, and internship work by ${SITE_OWNER_FULL_NAME}. Official project archive on ajaiupadhyaya.com.`,
      canonicalPath: "/archive",
      ogType: "website",
      canonicalUrl: canonicalUrl("/archive"),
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

  if (normalized === "/film") {
    return {
      title: `${SITE_OWNER_FULL_NAME} — Film Photography | ${SITE_BRAND}`,
      description: `35mm and 110mm film photographs by ${SITE_OWNER_FULL_NAME}. New York, Richmond, California, and Charlottesville, scanned and catalogued on ajaiupadhyaya.com.`,
      canonicalPath: "/film",
      ogType: "website",
      canonicalUrl: canonicalUrl("/film"),
    };
  }

  if (normalized === "/inspiration") {
    return {
      title: `${SITE_OWNER_FULL_NAME} — Inspiration | ${SITE_BRAND}`,
      description: `A wall of pictures ${SITE_OWNER_FULL_NAME} keeps coming back to.`,
      canonicalPath: "/inspiration",
      ogType: "website",
      canonicalUrl: canonicalUrl("/inspiration"),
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
    title: `${SITE_OWNER_FULL_NAME} — Research, software, photographs`,
    description: `${SITE_OWNER_FULL_NAME} studies financial engineering at VCU after computer science and economics at UVA. Research reports, software technical briefs, and film photography.`,
    canonicalPath: "/",
    ogType: "profile",
    canonicalUrl: canonicalUrl("/"),
  };
}
