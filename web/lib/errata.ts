// Pure helpers for the permanent errata record (/changes#corrections and /api/v1/errata).
import { sentenceEnds } from "./format";
import { API_BASE } from "./research";
import { REPO_URL } from "./site";
import type { ErrataEntry, ErrataSeverity } from "./types";

export const SEVERITY_LABEL: Record<ErrataSeverity, string> = {
  substantive: "Substantive correction",
  methodological: "Methodological correction",
  provenance: "Source or target correction",
  editorial: "Editorial correction",
};

/** One-line label for an errata entry's severity. */
export function severityLabel(severity: ErrataSeverity): string {
  return SEVERITY_LABEL[severity];
}

/** Entries sorted newest first by date_logged, then by id descending. */
export function sortErrata(entries: readonly ErrataEntry[]): ErrataEntry[] {
  return [...entries].sort(
    (a, b) => b.date_logged.localeCompare(a.date_logged) || b.id.localeCompare(a.id),
  );
}

/** An entry cut after its first sentence, which says what was wrong. No word is added or left out. */
export function entryParts(summary: string): { headline: string; rest: string } {
  const end = sentenceEnds(summary)[0];
  return { headline: summary.slice(0, end), rest: summary.slice(end).trim() };
}

/** API path for one frozen snapshot id. */
export function snapshotHref(snapshotId: string): string {
  return `${API_BASE}/snapshots/${snapshotId}`;
}

/** Plain summary text for an entry's before/after snapshots, or null when neither is recorded. */
export function snapshotLinkText(before: string | null, after: string | null): string | null {
  if (before && after) return `Snapshots: ${before} to ${after}`;
  if (before) return `Snapshot before: ${before}`;
  if (after) return `Snapshot after: ${after}`;
  return null;
}

const PR_URL = /^https:\/\/github\.com\/laurencehw\/fiscal-policy-calculator\/pull\/(\d+)$/;

/** Clickable URL and short label for an entry's reference field, or null when absent. */
export function referenceLink(reference: string | null): { href: string; label: string } | null {
  if (!reference) return null;
  const pr = PR_URL.exec(reference);
  if (pr) return { href: reference, label: `PR #${pr[1]}` };
  if (/^https?:\/\//.test(reference)) return { href: reference, label: reference };
  return { href: `${REPO_URL}/blob/main/${reference}`, label: reference };
}

const SURFACE_LABEL: Record<string, string> = {
  "/": "Home",
  "/explore": "Explore",
  "/compare": "Compare",
  "/build": "Build",
  "/tailor": "Tailor",
  "/social-security": "Social Security",
  "/states": "States",
  "/generations": "Generations",
  "/tracker": "Bill tracker",
  "/ask": "Ask",
  "/classroom": "Classroom",
  "/methods": "Methods",
  "/parameters": "Parameters",
  "/audit": "Audit",
  "/budget": "Budget",
  "/estimates": "Published estimates",
  "/about": "About",
  "/data": "Data and citation",
  "/changes": "What changed",
  "/contact": "Contact",
};

/** Readable page name for a site path listed in affected_surfaces. */
export function surfaceLabel(surface: string): string {
  return SURFACE_LABEL[surface] ?? surface;
}
