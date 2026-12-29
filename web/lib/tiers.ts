// One vocabulary for the benchmark tiers a reader sees. Every surface imports
// these names, badges, one-sentence descriptions and /audit links from here so
// a later rename is a single edit. Data and API keys (out_of_sample, fitted,
// reconstruction, retired) never change.

export type FigureTierKey = "sealed" | "out_of_sample" | "reconstruction" | "fitted" | "none";
export type LedgerTierKey = "out_of_sample" | "fitted" | "reconstruction" | "retired";

export type TierInfo = {
  key: FigureTierKey;
  /** Short badge label shown beside a scored figure. */
  badge: string;
  /** Singular tier label for one figure's identity line. */
  singular: string;
  /** Plural heading for tier cards and ledger groups. */
  name: string;
  /** One-sentence description for badge tooltips and tier summaries. */
  description: string;
  /** Default /audit anchor for this tier. */
  href: string;
  /** The method's technical name, kept for the glossary on /audit. */
  technical: string;
};

export const FIGURE_TIERS: Record<FigureTierKey, TierInfo> = {
  sealed: {
    key: "sealed",
    badge: "Blind test",
    singular: "Blind test",
    name: "Blind tests",
    description:
      "A published score I locked before the calculator ever ran on it and never used to fix it. The strictest test, but there are only a few so far.",
    href: "/audit#tier-sealed",
    technical: "Sealed checks",
  },
  out_of_sample: {
    key: "out_of_sample",
    badge: "Option check",
    singular: "Option check",
    name: "Option checks",
    description:
      "Standard CBO, JCT and Treasury options, never tuned to their answers. I did study their misses to improve the model, so they are a practice set, not a blind test, and none of them is a tax cut.",
    href: "/audit#tier-out-of-sample",
    technical: "Pre-registered predictions",
  },
  reconstruction: {
    key: "reconstruction",
    badge: "Real-policy check",
    singular: "Real-policy check",
    name: "Real-policy checks",
    description:
      "Real proposals, tariffs and enacted laws, never tuned to their answers. This set is more varied than the option checks and includes most of the tax cuts. A few of its rows have no published score, and they say so.",
    href: "/audit#tier-reconstruction",
    technical: "Unfitted reconstructions",
  },
  fitted: {
    key: "fitted",
    badge: "Tuned (not a test)",
    singular: "Tuned to match (not a test)",
    name: "Tuned to match",
    description:
      "I set the calculator's number from an existing figure for the policy, so how close it comes says nothing about accuracy.",
    href: "/audit#tier-fitted",
    technical: "Calibrated references",
  },
  none: {
    key: "none",
    badge: "No benchmark",
    singular: "no published benchmark",
    name: "No published benchmark",
    description: "No published score is on file for this exact policy.",
    href: "/audit#limits",
    technical: "No benchmark",
  },
};

/** The stress test of the tuned rows. Detail layer only: it never gets a badge. */
export const TUNING_STRESS_TEST = {
  name: "Tuning stress test",
  technical: "Leave-one-out",
  description:
    "Takes a tuned number away and lets the calculator work it out from data, to show how much of the match comes from the tuning.",
  href: "/audit#tier-leave-one-out",
};

/** Plain name beside the technical name, for the glossary on /audit. */
export const TIER_GLOSSARY: readonly { plain: string; technical: string; description: string }[] = [
  { plain: "Blind tests", technical: "Sealed checks", description: "Published scores locked before the calculator ran on them. I never use them to fix it and never average them with the other groups." },
  {
    plain: "Option checks",
    technical: "Pre-registered predictions",
    description: "Registered before they were first scored, with no number tuned to their targets. I later studied their misses to improve the model.",
  },
  {
    plain: "Real-policy checks",
    technical: "Unfitted reconstructions",
    description: "Compared with figures I never tuned a number to, nearly all of them published scores.",
  },
  {
    plain: "Tuned to match",
    technical: "Calibrated references (fitted)",
    description:
      "The calculator's number is set from an existing figure for the policy, either by choosing an amount to reach it or by using the published amounts themselves. Some of those figures have since been replaced, so a gap can be wide, and it is still not a test.",
  },
  {
    plain: "Tuning stress test",
    technical: "Leave-one-out",
    description: "Each number that is still tuned is worked out again from shared data, without its own target, and compared with that target.",
  },
];

export const FIGURE_TIER_KEYS: readonly FigureTierKey[] = [
  "sealed",
  "out_of_sample",
  "reconstruction",
  "fitted",
  "none",
];

/** Ledger-only tier for comparisons that no longer count. */
export const RETIRED_TIER = {
  key: "retired" as const,
  name: "Withdrawn comparisons",
  singular: "Withdrawn comparison",
  description:
    "I withdrew these and keep them on the record. On closer reading, the published figure turned out not to be a score of the policy, or another comparison already makes the same check.",
  href: "/audit#ledger",
};

/** Ledger headings keyed by scorecard tier. */
export const LEDGER_TIER_NAMES: Record<LedgerTierKey, string> = {
  out_of_sample: FIGURE_TIERS.out_of_sample.name,
  fitted: FIGURE_TIERS.fitted.name,
  reconstruction: FIGURE_TIERS.reconstruction.name,
  retired: RETIRED_TIER.name,
};

/** Tooltip for a figure with no benchmark row of its own whose range comes from a class band. */
export const CLASS_BAND_BADGE_TITLE =
  "No published score for this exact figure; its range comes from option checks on the same kind of policy.";

/** Fallback tooltip when a figure has no benchmark row of its own and its class's band is withheld. */
export const WITHHELD_CLASS_BADGE_TITLE =
  "No published score for this exact figure; its kind of policy has option checks, but no error range is shown for it.";

export const CLASS_BAND_HREF = "/audit#by-class";

/** Deep link to one benchmark row on /audit. */
export function benchHref(policyId: string): string {
  return `/audit#bench-${policyId}`;
}

/** True when `tier` is one of the five figure tier keys. */
export function isFigureTierKey(tier: string | null | undefined): tier is FigureTierKey {
  return typeof tier === "string" && Object.prototype.hasOwnProperty.call(FIGURE_TIERS, tier);
}

/** Singular reader-facing label for a known tier key, or "" when unknown. */
export function tierSingular(tier: string | null | undefined): string {
  if (tier === "retired") return RETIRED_TIER.singular;
  return isFigureTierKey(tier) ? FIGURE_TIERS[tier].singular : "";
}
