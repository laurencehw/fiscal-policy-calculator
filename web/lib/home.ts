import { evidence, manifest, preset, presets, scorecardEntries, tierOf, type Tier } from "./data";
import { DEFAULT_PAIR } from "./compare";
import { money, presetDisplayName, shortLabel } from "./format";
import { FIGURE_TIERS, RETIRED_TIER, benchHref } from "./tiers";
import type { Credibility } from "./types";

/**
 * Three pre-registered scorecard rows, not fitted reproductions.
 * One within 5% of its published score, one beside the ordinary-rate class
 * mean, and one larger miss. Dollars are read from the nightly scorecard.
 * None of the three has a preset page, so each links to its row on Audit.
 * The third used to be ``cbo_opt64_corporate_rate_1pp`` (44.5%); the
 * credit-factor lane took that row to 6.8%, so the miss is now the
 * worst remaining held-out row. Lane SSG (the bracket-specific behavioural
 * offset) then moved the ordinary-rate rows: the class mean fell to 9.0%,
 * the 2021 all-rates row rose to 18.2% and the 2021 top-four row fell to
 * 14.4%, so the middle and last examples were re-picked by the same rule.
 */
export const WORKED_POLICY_IDS = [
  "cbo_opt45_all_rates_1pp",
  "cbo_opt45_top4_brackets_2pp",
  "cbo_opt51_gains_at_death",
] as const;

export type WorkedRow = {
  id: string;
  name: string;
  href: string;
  conventional: number;
  published: number;
  source: string;
  tier: Tier;
  gapPct: number;
};

export function tierPhrase(tier: Tier, gapPct: number): string {
  const gap = `${gapPct.toFixed(1)}% from the published score`;
  if (tier === "fitted") return `${FIGURE_TIERS.fitted.singular}, fitted to the published score.`;
  if (tier === "out_of_sample") return `${FIGURE_TIERS.out_of_sample.singular}, ${gap}.`;
  if (tier === "reconstruction") return `${FIGURE_TIERS.reconstruction.singular}, ${gap}.`;
  return `${RETIRED_TIER.singular}, kept on the record.`;
}

export function workedRows(): WorkedRow[] {
  const byPolicy = new Map(scorecardEntries().map((entry) => [entry.policy_id, entry]));
  return WORKED_POLICY_IDS.map((id) => {
    const entry = byPolicy.get(id);
    if (!entry) throw new Error(`worked policy ${id} is not in the scorecard`);
    const tier = tierOf(entry);
    const published = entry.official_10yr_billions;
    const gapPct = published === 0 ? 0 : (Math.abs(entry.model_10yr_billions - published) / Math.abs(published)) * 100;
    return {
      id,
      name: entry.policy_name,
      href: benchHref(id),
      conventional: entry.model_10yr_billions,
      published,
      source: entry.official_source,
      tier,
      gapPct,
    };
  });
}

/** Prose under the title. The two figures on a row are different quantities. */
export function homeSectionParagraphs(): string[] {
  const m = manifest();
  return [
    m.sign_convention,
    `The baseline is CBO's ${m.baseline_vintages.join(" and ")} vintage, and the window is ${m.budget_windows.join(", ")}.`,
    "On each line below, the first figure is this calculator's conventional ten-year estimate and the second is the published score I check the same policy against. These are different quantities: Explore leads with the calculator's score. Build lists each policy's published list price, and beside the sum of list prices it shows the calculator's own total for the package. I do not retune the calculator to make the two match, so where they differ the gap tells us something about the model. The three lines are pre-registered predictions: I did not fit the model to them. A calibrated row, when I show one, says so.",
  ];
}

export function homeRowLine(row: WorkedRow): string {
  return `${row.name}: calculator ${money(row.conventional)}; published ${money(row.published)} (${row.source}). ${tierPhrase(row.tier, row.gapPct)}`;
}

export function homeSectionText(): string {
  const rows = workedRows().map(homeRowLine);
  return ["How to read a figure", ...homeSectionParagraphs(), ...rows].join(" ");
}

/**
 * The proposals the home page's live compare may show: those whose figure reads
 * off the pre-registered tier, either through a pre-registered row of their own
 * or through their class's pre-registered band. Fitted rows and unfitted
 * reconstructions are left out, so the first thing a visitor sees is never a
 * figure that agrees by construction (C1's rule).
 */
export type HomeCandidate = { id: string; name: string; basis: string };

/**
 * Whether one proposal is eligible for the home page's live compare: it has
 * its own pre-registered row, or it has no own row and either carries a class
 * error band or sits in a pre-registered class withheld only for too few
 * distinct designs. Fitted rows, unfitted reconstructions, and reforms outside
 * the tested range are left out (C1's rule, updated for the NICHE-C band gate).
 */
export function homeCandidateFor(
  id: string,
  name: string,
  cred: Credibility | null | undefined,
): HomeCandidate | null {
  if (!cred) return null;
  const own = cred.own_row_tier;
  if (own === "out_of_sample") {
    return { id, name: shortLabel(name), basis: "pre-registered, its own benchmark row" };
  }
  if (!own && cred.n_tier1_rows > 0) {
    return { id, name: shortLabel(name), basis: `pre-registered, class band of ${cred.n_tier1_rows} rows` };
  }
  if (!own && cred.no_band_reason_code === "too_few_designs") {
    return {
      id,
      name: shortLabel(name),
      basis: "pre-registered rows of the same kind, too few designs for a range",
    };
  }
  return null;
}

export function homeCandidates(): HomeCandidate[] {
  return presets().flatMap((info) => {
    const candidate = homeCandidateFor(info.id, presetDisplayName(info), preset(info.id)?.conventional.credibility);
    return candidate ? [candidate] : [];
  });
}

/** The pair the home page shows: the default first proposal, and ``vs`` when it is a candidate. */
export function homePair(vs: string | string[] | undefined): [string, string] {
  const first: string = DEFAULT_PAIR[0];
  const wanted = Array.isArray(vs) ? vs[0] : vs;
  const allowed = homeCandidates().map((c) => c.id).filter((id) => id !== first);
  const second = wanted && allowed.includes(wanted) ? wanted : DEFAULT_PAIR[1];
  return [first, second];
}

/** The one-line trust strip under the example. The count is the export's, so it cannot go stale. */
export function trustStrip(): { count: number; text: string } {
  const n = evidence().out_of_sample.n;
  return { count: n, text: `${n} pre-registered benchmark cases; accuracy varies by policy type.` };
}

/**
 * The tier language the home page used to lead with, now behind "Why these two?"
 * (site review quick win 7). It says what the swap list is restricted to.
 */
export const HOME_TIER_NOTE =
  "Every proposal you can pick here is checked against published scores the calculator was not tuned to (its pre-registered tier). The first has a published score of its own, which sits beside the calculator's figure. The others have no published score of their own, so their card says how the calculator has done on pre-registered scores of the same kind of policy, or why I show no range for it. Nothing on either card agrees with a published score by construction.";

export type StartingPoint = { question: string; href: string; answer: string };

/** Three questions in place of the section directory, each opening a page already set up to answer it. */
export const STARTING_POINTS: StartingPoint[] = [
  {
    question: "Which policies reduce the deficit?",
    href: "/explore?show=reduces&sort=size",
    answer: "Every proposal that cuts the deficit, largest first.",
  },
  {
    question: "What would it take to pay for a proposal?",
    href: "/build?values=deficit-hawk",
    answer: "A package built toward a deficit target, with the gap still to close.",
  },
  {
    question: "Which Social Security changes close the gap?",
    href: "/social-security",
    answer: "The actuaries' options, and how far each goes toward 75-year solvency.",
  },
];
