// Pure content and data helpers for /about.
// No React or Node fs imports, so node:test can check every claim and table row directly.
import { gapPct, tierCards, type TierCardId } from "./audit";
import { FIGURE_TIERS } from "./tiers";
import type { Evidence, SealedBattery } from "./types";

export const TEXTBOOK_URL = "https://laurence-wilse-samson.gitbook.io/textbooks";

export const ABOUT_LEDE =
  "The calculator estimates the effect of U.S. tax and spending proposals on the federal budget over ten years. For each policy it reports the cost and who bears it, and it says how much weight the number can carry.";

export const ABOUT_WHAT_IT_IS =
  "I built it while teaching public economics. Official scores from CBO, JCT and Treasury are the standard reference, but they arrive as finished numbers, and students rarely see how they were put together. This tool tries to show the working. Each figure names the data, method and nearest published score. It also says whether I tuned the model to that score or the model predicted it without seeing it.";

export const ABOUT_WHAT_IT_IS_NOT: readonly { lead: string; body: string }[] = [
  {
    lead: "Not an official scorekeeper.",
    body: "Official scores come from CBO, JCT and Treasury. I would treat every figure here as an estimate with a stated source rather than as an official score.",
  },
  {
    lead: "Not a substitute for full microsimulation on complex multi-provision legislation.",
    body: "I score each policy on its own, mostly from aggregate tax and budget data. Build applies an overlap only where the household microsimulation has measured one. Where two policies overlap and the overlap has not been measured, Build says so.",
  },
];

export const ABOUT_AUTHOR_BIO =
  "an economist (PhD, Columbia) who teaches at NYU's Wagner School. This is a personal research project. The views and modeling choices are my own and do not represent any employer.";

export const ABOUT_WEIGHT_INTRO =
  "I check the calculator against scores that CBO, JCT, Treasury and independent scorers published, in three groups that are never averaged together: blind tests, option checks and real-policy checks. How close the calculator comes varies by kind of policy. Where I set the calculator's number from an existing figure, the row is marked as not a test. Where I found no published score, the row says so.";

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
  sealed: FIGURE_TIERS.sealed.name,
  "out-of-sample": FIGURE_TIERS.out_of_sample.name,
  reconstruction: FIGURE_TIERS.reconstruction.name,
  fitted: FIGURE_TIERS.fitted.name,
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
