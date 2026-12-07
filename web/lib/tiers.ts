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
};

export const FIGURE_TIERS: Record<FigureTierKey, TierInfo> = {
  sealed: {
    key: "sealed",
    badge: "Sealed",
    singular: "Sealed check",
    name: "Sealed checks",
    description:
      "Published scores locked before the model was run against them, never used to fix the model, and never pooled with the other tiers.",
    href: "/audit#tier-sealed",
  },
  out_of_sample: {
    key: "out_of_sample",
    badge: "Pre-registered",
    singular: "Pre-registered prediction",
    name: "Pre-registered predictions",
    description:
      "Registered before first scored with no constant fitted to its target, though later fixes studied where these rows missed, making this tier closer to a development set than to a sealed test.",
    href: "/audit#tier-out-of-sample",
  },
  reconstruction: {
    key: "reconstruction",
    badge: "Unfitted",
    singular: "Unfitted reconstruction",
    name: "Unfitted reconstructions",
    description:
      "Scored against a published figure that no constant is fitted to, so a miss tells us something about the model.",
    href: "/audit#tier-reconstruction",
  },
  fitted: {
    key: "fitted",
    badge: "Calibrated",
    singular: "Calibrated reference",
    name: "Calibrated references",
    description:
      "A constant in the module is chosen to reproduce the target score, so closeness here follows by construction and is not an independent test.",
    href: "/audit#tier-fitted",
  },
  none: {
    key: "none",
    badge: "No benchmark",
    singular: "no published benchmark",
    name: "No published benchmark",
    description: "No published benchmark is scored against this exact figure.",
    href: "/audit#limits",
  },
};

export const FIGURE_TIER_KEYS: readonly FigureTierKey[] = [
  "sealed",
  "out_of_sample",
  "reconstruction",
  "fitted",
  "none",
];

/** Ledger-only tier for benchmark targets withdrawn on closer reading. */
export const RETIRED_TIER = {
  key: "retired" as const,
  name: "Withdrawn targets",
  singular: "Withdrawn target",
  description:
    "On closer reading, the target turned out not to be a published score of this policy, so I withdrew it and keep the row on the record.",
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
  "No published benchmark for this exact figure; its range comes from pre-registered rows of the same kind of policy.";

/** Fallback tooltip when a figure has no benchmark row of its own and its class's band is withheld. */
export const WITHHELD_CLASS_BADGE_TITLE =
  "No published benchmark for this exact figure; its kind of policy has pre-registered rows, but no error range is shown for it.";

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
