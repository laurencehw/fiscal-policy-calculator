// Schema.org JSON-LD builders for the home, proposal and data pages.
// Pure functions with no React or fs imports, so node:test can validate every
// emitted object directly.
import { homeDescription, SITE_NAME } from "./meta";
import { API_BASE } from "./research";
import { AUTHOR_URL, REPO_URL } from "./site";

/** The data and written content license stated on /data and /about (code is MIT). */
export const DATA_LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/";

export const AUTHOR_NAME = "Laurence Wilse-Samson";

export type JsonLdObject = Record<string, unknown>;

/** Serialize JSON-LD safely for embedding inside a <script type="application/ld+json"> tag. */
export function serializeJsonLd(data: JsonLdObject): string {
  return JSON.stringify(data).replace(/</g, "\\u003c");
}

function personNode(withId = false): JsonLdObject {
  return {
    "@type": "Person",
    ...(withId ? { "@id": `${AUTHOR_URL}#person` } : {}),
    name: AUTHOR_NAME,
    url: AUTHOR_URL,
    sameAs: [REPO_URL],
  };
}

/**
 * Home page structured data: WebSite plus Person in one @graph so the page emits
 * a single application/ld+json script tag. SearchAction is omitted until /explore
 * accepts a ?q= query parameter on main.
 */
export function homeJsonLd({
  site,
  count,
  window,
}: {
  site: string;
  count: number;
  window: string;
}): JsonLdObject {
  return {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "WebSite",
        "@id": `${site}/#website`,
        name: SITE_NAME,
        url: `${site}/`,
        description: homeDescription({ count, window }),
        author: { "@id": `${AUTHOR_URL}#person` },
      },
      personNode(true),
    ],
  };
}

/** Proposal page structured data: one Dataset describing the scored proposal. */
export function proposalJsonLd({
  site,
  id,
  name,
  description,
  dateModified,
}: {
  site: string;
  id: string;
  name: string;
  description: string;
  dateModified?: string;
}): JsonLdObject {
  return {
    "@context": "https://schema.org",
    "@type": "Dataset",
    name,
    description,
    url: `${site}/explore/${id}`,
    ...(dateModified ? { dateModified } : {}),
    creator: personNode(),
    license: DATA_LICENSE_URL,
    isAccessibleForFree: true,
    distribution: [
      {
        "@type": "DataDownload",
        encodingFormat: "application/json",
        contentUrl: `${site}${API_BASE}/presets/${id}`,
      },
    ],
  };
}

/** Data page structured data: one Dataset pointing to the frozen snapshots and JSON API. */
export function dataPageJsonLd({
  site,
  dateModified,
  latestSnapshotId,
}: {
  site: string;
  dateModified?: string;
  latestSnapshotId?: string | null;
}): JsonLdObject {
  const distribution: JsonLdObject[] = [
    {
      "@type": "DataDownload",
      name: "JSON API directory",
      encodingFormat: "application/json",
      contentUrl: `${site}${API_BASE}`,
    },
    {
      "@type": "DataDownload",
      name: "All scored proposals (latest snapshot)",
      encodingFormat: "application/json",
      contentUrl: `${site}${API_BASE}/presets`,
    },
    {
      "@type": "DataDownload",
      name: "Frozen snapshots index",
      encodingFormat: "application/json",
      contentUrl: `${site}${API_BASE}/snapshots`,
    },
  ];
  if (latestSnapshotId) {
    distribution.push({
      "@type": "DataDownload",
      name: `Latest frozen snapshot (${latestSnapshotId})`,
      encodingFormat: "application/json",
      contentUrl: `${site}${API_BASE}/snapshots/${latestSnapshotId}`,
    });
  }
  return {
    "@context": "https://schema.org",
    "@type": "Dataset",
    name: `${SITE_NAME}: scored proposals and frozen snapshots`,
    description:
      "Frozen nightly snapshots and a read-only JSON API for every scored U.S. tax and spending proposal, benchmark comparison, parameter and correction.",
    url: `${site}/data`,
    ...(dateModified ? { dateModified } : {}),
    creator: personNode(),
    license: DATA_LICENSE_URL,
    isAccessibleForFree: true,
    distribution,
  };
}
