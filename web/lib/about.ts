// Pure content and data helpers for /about.
// No React or Node fs imports, so node:test can check every claim and table row directly.
import { gapPct, tierCards, type TierCardId } from "./audit";
import type { Evidence, SealedBattery } from "./types";

export const TEXTBOOK_URL = "https://laurence-wilse-samson.gitbook.io/textbooks";

export const ABOUT_LEDE =
  "The calculator estimates the effect of U.S. tax and spending proposals on the federal budget over ten years. For each policy it reports the cost and who bears it, and it says how much weight the number can carry.";

export const ABOUT_WHAT_IT_IS =
  "I built it while teaching public economics. Official scores from CBO, JCT and Treasury are the standard reference, but they arrive as finished numbers, and students rarely see how they were put together. This tool tries to show the working. Each figure on the site names the data and method behind it and the nearest published score, and says whether I tuned the model to that score or whether the model predicted it without seeing it.";

export const ABOUT_WHAT_IT_IS_NOT: readonly { lead: string; body: string }[] = [
  {
    lead: "Not an official scorekeeper.",
    body: "Official scores come from CBO, JCT and Treasury. I would treat every figure here as an estimate with a stated source rather than as an official score.",
  },
  {
    lead: "Not a substitute for full microsimulation on complex multi-provision legislation.",
    body: "Each policy is scored on its own, mostly from aggregate tax and budget data. Build applies an overlap only where the household microsimulation has measured one, and it says so where two policies overlap and the overlap has not been measured.",
  },
];

export const ABOUT_AUTHOR_BIO =
  "an economist (PhD, Columbia) who teaches at NYU's Wagner School. This is a personal research project. The views and modeling choices are my own and do not represent any employer.";

export const ABOUT_WEIGHT_INTRO =
  "The gap between this calculator and published scores varies by kind of policy and by whether a module was tuned to a target. Calibrated rows agree with their targets by construction, and the tiers below are never averaged together.";

export const ABOUT_LICENSE = "Code is under the MIT License and written content under CC BY 4.0.";

export const ABOUT_CITATION_TITLE = "Wilse-Samson, L. (2026). Fiscal Policy Calculator.";

/**
 * Proposed disclosure statements not yet supported by existing site pages.
 * Do not import or render from web/app or web/components without owner sign-off.
 */
export const ABOUT_DISCLOSURES_DRAFT = {
  funding: "I fund this site myself and receive no grant, sponsorship or payment for it.",
  conflicts:
    "I have no financial conflicts of interest or paid policy consulting ties related to the proposals scored here.",
  independence: "This site is not a think tank or advocacy project, and I do not endorse proposals.",
} as const;

export type AboutTierId = Extract<TierCardId, "sealed" | "out-of-sample" | "reconstruction" | "fitted">;

export type AboutTierRow = {
  id: AboutTierId;
  label: string;
  href: string;
  count: number;
  meanAbsError: number | null;
  averageGap: string;
};

const ABOUT_TIER_ORDER: readonly AboutTierId[] = [
  "sealed",
  "out-of-sample",
  "reconstruction",
  "fitted",
];

const ABOUT_TIER_LABEL: Record<AboutTierId, string> = {
  sealed: "Sealed checks",
  "out-of-sample": "Pre-registered predictions",
  reconstruction: "Unfitted reconstructions",
  fitted: "Calibrated references",
};

/**
 * Tier table rows for /about, reusing tierCards() from web/lib/audit.ts without recomputing
 * or pooling across tiers.
 */
export function aboutTierRows(ev: Evidence, sealed: SealedBattery | null): AboutTierRow[] {
  const byId = new Map(tierCards(ev, sealed).map((card) => [card.id, card]));
  const rows: AboutTierRow[] = [];
  for (const id of ABOUT_TIER_ORDER) {
    const card = byId.get(id);
    if (!card) continue;
    rows.push({
      id,
      label: ABOUT_TIER_LABEL[id],
      href: `/audit#tier-${card.id}`,
      count: card.n,
      meanAbsError: card.mean_abs_error,
      averageGap: card.mean_abs_error === null ? "Not yet scored" : gapPct(card.mean_abs_error),
    });
  }
  return rows;
}
