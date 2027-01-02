// Page metadata with its own Open Graph and Twitter text. Next.js replaces a
// parent's openGraph object rather than merging it, so a page that set only
// `description` used to share the layout's og:description with every other
// page (site review quick win 8). Every page goes through this instead.
import type { Metadata } from "next";

export const SITE_NAME = "Fiscal Policy Calculator";

/** The site's card (app/opengraph-image.tsx). A route with its own card file overrides it. */
const SITE_CARD = { url: "/opengraph-image", width: 1200, height: 630, alt: SITE_NAME };

/** The home page's search and social title, read from the export's proposal count. */
export function homeTitle(count: number): string {
  return `${SITE_NAME}: the ten-year cost of ${count} U.S. tax and spending proposals`;
}

/** The home page's search and social description, read from the export's count and years. */
export function homeDescription({ count, window }: { count: number; window: string }): string {
  return `See what ${count} U.S. tax and spending proposals add to or cut from the federal deficit over ${window}, who pays, and how each estimate compares with published scores from CBO, JCT and Treasury.`;
}

/** Home page metadata, bypassing the layout's title template so the site name is not printed twice. */
export function homeMeta({ count, window }: { count: number; window: string }): Metadata {
  const title = homeTitle(count);
  const description = homeDescription({ count, window });
  return {
    title: { absolute: title },
    description,
    alternates: { canonical: "/" },
    openGraph: { type: "website", siteName: SITE_NAME, title, description, url: "/", images: [SITE_CARD] },
    twitter: { card: "summary_large_image", title, description, images: [SITE_CARD.url] },
  };
}

export function pageMeta({ title, description, path }: { title: string; description: string; path: string }): Metadata {
  const full = `${title} · ${SITE_NAME}`;
  return {
    title,
    description,
    alternates: { canonical: path },
    openGraph: { type: "website", siteName: SITE_NAME, title: full, description, url: path, images: [SITE_CARD] },
    twitter: { card: "summary_large_image", title: full, description, images: [SITE_CARD.url] },
  };
}
