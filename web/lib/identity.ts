// One identity for every figure: who produced it, which kind of estimate it is,
// the window, the baseline, and the tier. The tag text is `identityLine`.
import {
  CLASS_BAND_BADGE_TITLE,
  CLASS_BAND_HREF,
  FIGURE_TIERS,
  WITHHELD_CLASS_BADGE_TITLE,
  benchHref,
  isFigureTierKey,
  tierSingular,
  type FigureTierKey,
} from "./tiers";
import type { Credibility } from "./types";

export type IdentityKind = "model" | "model-dynamic" | "published" | "unpublished" | "package-sum" | "audit";

export type EstimateIdentity = {
  producer: string;
  kind: IdentityKind;
  window: string;
  baseline: string;
  tier: string;
  tierLabel: string;
  limitation: string;
  /** Scorecard row id when this figure has its own benchmark row (links to /audit#bench-<id>). */
  benchId?: string;
  /** True when the tier comes from the class's pre-registered rows rather than a row of its own. */
  classBand?: boolean;
  /** True when the figure has no row of its own and its class's error band was withheld by the gate. */
  withheldClass?: boolean;
};

export type TierBadge = {
  key: FigureTierKey;
  label: string;
  title: string;
  href: string;
};

/** A scored result, plus the published producer when the figure is not ours. */
export type IdentityResult = {
  budget_window?: string;
  baseline_vintage?: string;
  credibility?: Credibility | null;
  cbo_source?: string | null;
};

const MONTHS: Record<string, string> = {
  january: "Jan",
  february: "Feb",
  march: "Mar",
  april: "Apr",
  may: "May",
  june: "Jun",
  july: "Jul",
  august: "Aug",
  september: "Sep",
  october: "Oct",
  november: "Nov",
  december: "Dec",
};

const KIND_WORD: Record<IdentityKind, string> = {
  model: "conventional",
  "model-dynamic": "with demand-side feedback, supply side for corporate rates only",
  published: "published",
  unpublished: "unpublished estimate",
  "package-sum": "sum of standalone published scores",
  audit: "benchmark audit",
};

/**
 * The window of the published figure, from the scorecard's transcription, so a
 * Treasury FY2025-2034 figure is not read as being on the page's FY2026-2035.
 * Empty when nothing usable is recorded ("unstated" says nothing a reader can use).
 */
export function publishedWindow(cred: Credibility | null | undefined): string {
  const text = cred?.own_row_window?.trim() ?? "";
  if (!text || /^unstated$/i.test(text)) return "";
  return text;
}

/** "February 2026" → "CBO Feb 2026 baseline". Empty when the vintage is unknown. */
export function baselinePhrase(vintage: string | undefined): string {
  const text = (vintage ?? "").trim();
  if (!text) return "";
  const [month, year] = text.split(/\s+/);
  const short = MONTHS[month.toLowerCase()];
  if (short && year) return `CBO ${short} ${year} baseline`;
  return `CBO ${text} baseline`;
}

function resolveTier(cred: Credibility | null | undefined): {
  tier: string;
  tierLabel: string;
  limitation: string;
  benchId?: string;
  classBand?: boolean;
  withheldClass?: boolean;
} {
  if (!cred) {
    return { tier: "none", tierLabel: "", limitation: "The tier is named on each proposal." };
  }
  const own = cred.own_row_tier?.trim();
  if (own) {
    const tierLabel = tierSingular(own) || cred.own_row_tier_label?.trim() || own;
    const benchId = cred.own_row_policy_id?.trim() || undefined;
    return { tier: own, tierLabel, limitation: limitationForTier(own, cred), benchId };
  }
  const n = cred.n_tier1_rows ?? 0;
  if (n > 0) {
    return {
      tier: "out_of_sample",
      tierLabel: `pre-registered, n=${n}`,
      limitation: classBandSentence(n, cred.class_label),
      classBand: true,
    };
  }
  const withheldClass = Boolean(cred.withheld_class);
  const rawReason = cred.no_band_reason?.trim() ?? "";
  const limitation = rawReason
    ? withheldClass
      ? `${rawReason[0].toUpperCase()}${rawReason.slice(1).replace(/\.+$/, "")}.`
      : rawReason
    : "No published benchmark is scored against this policy.";
  return {
    tier: "none",
    tierLabel: FIGURE_TIERS.none.singular,
    limitation,
    ...(withheldClass ? { withheldClass: true } : {}),
  };
}

/**
 * What a class band means, for a policy no agency has scored. Same statistic
 * as before (the band is the error spread on the class's pre-registered
 * cases), said for a reader rather than for the benchmark table.
 */
export function classBandSentence(n: number, classLabel: string | null | undefined): string {
  const cls = classLabel?.trim();
  const cases = n === 1 ? "proposal" : "proposals";
  const similar = cls ? `${n} ${cls} ${cases}` : `${n} similar ${cases}`;
  return `No published score for this exact proposal. Its range comes from how far off the calculator was on ${similar} scored bottom-up. I registered each one before running the calculator against its published score.`;
}

function limitationForTier(tier: string, cred: Credibility): string {
  if (isFigureTierKey(tier) && tier !== "none") return FIGURE_TIERS[tier].description;
  return cred.limitations[0] ?? "";
}

/**
 * Identity of one figure. `kind` selects the producer and the words in the tag.
 * The tier is the scorecard's own row when there is one; otherwise the class
 * band (pre-registered, with its n) or none.
 */
export function estimateIdentity(result: IdentityResult, kind: IdentityKind): EstimateIdentity {
  if (kind === "package-sum") {
    return {
      producer: "Published scores",
      kind,
      window: "",
      baseline: "",
      tier: "none",
      tierLabel: "",
      limitation: "Sum of standalone published scores, each on its source's own window. The sum does not adjust for interactions between the policies.",
    };
  }
  if (kind === "audit") {
    return {
      producer: "This calculator",
      kind,
      window: "",
      baseline: baselinePhrase(result.baseline_vintage),
      tier: "none",
      tierLabel: "tiers kept separate",
      limitation: "Benchmark checks are reported in separate tiers. Tiers are never pooled into one accuracy figure.",
    };
  }
  const { tier, tierLabel, limitation, benchId, classBand, withheldClass } = resolveTier(result.credibility);
  if (kind === "unpublished") {
    // A list price nobody outside this repository published (its own estimate,
    // a retired target, or an illustrative figure). Never tagged "published".
    return {
      producer: result.cbo_source?.trim() || "Estimate",
      kind,
      window: "",
      baseline: "",
      tier: "none",
      tierLabel: "",
      limitation: "Not a published score. Kept on the list as an illustrative figure.",
    };
  }
  if (kind === "published") {
    // The tier describes this calculator's figure against the published one, not
    // the published figure itself: "Treasury · published · Calibrated reference"
    // would read as Treasury's number being calibrated. The tier stays on the
    // record for code; the tag names only the producer.
    return {
      producer: result.cbo_source?.trim() || "Published",
      kind,
      window: publishedWindow(result.credibility),
      baseline: "",
      tier,
      tierLabel: "",
      limitation: result.credibility ? limitation : "The producer is named on each proposal.",
    };
  }
  if (kind === "model-dynamic") {
    // The scorecard's tiers grade conventional scores. A fitted conventional row
    // does not make the dynamic figure calibrated, and the dynamic tier (B6) is
    // never pooled with the conventional one.
    return {
      producer: "This calculator",
      kind,
      window: result.budget_window?.trim() ?? "",
      baseline: baselinePhrase(result.baseline_vintage),
      tier: "none",
      tierLabel: "not benchmarked",
      limitation:
        "Includes demand-side feedback and interest on the debt, plus a capital-stock supply channel for corporate statutory rate changes only. Other taxes have no supply-side channel, so for capital and individual taxes this figure can move in the opposite direction from CBO and JCT dynamic estimates. This figure is not checked against a published dynamic estimate.",
    };
  }
  return {
    producer: "This calculator",
    kind,
    window: result.budget_window?.trim() ?? "",
    baseline: baselinePhrase(result.baseline_vintage),
    tier,
    tierLabel,
    limitation,
    ...(benchId ? { benchId } : {}),
    ...(classBand ? { classBand } : {}),
    ...(withheldClass ? { withheldClass } : {}),
  };
}

/**
 * The tier badge for one scored figure, linking to its evidence on /audit.
 * Published figures, package sums, the audit identity, column headers
 * (credibility: null) and explicit withoutTier() identities get no badge.
 */
export function tierBadge(identity: EstimateIdentity): TierBadge | null {
  if (identity.kind !== "model" && identity.kind !== "model-dynamic") return null;
  if (identity.classBand) {
    return {
      key: "none",
      label: FIGURE_TIERS.none.badge,
      title: CLASS_BAND_BADGE_TITLE,
      href: CLASS_BAND_HREF,
    };
  }
  if (identity.tier === "none") {
    if (!identity.tierLabel) return null;
    if (identity.withheldClass) {
      const reason = identity.limitation.trim();
      const title = reason
        ? `No published benchmark for this exact figure; ${reason[0].toLowerCase()}${reason.slice(1)}`
        : WITHHELD_CLASS_BADGE_TITLE;
      return {
        key: "none",
        label: FIGURE_TIERS.none.badge,
        title,
        href: CLASS_BAND_HREF,
      };
    }
    return {
      key: "none",
      label: FIGURE_TIERS.none.badge,
      title: FIGURE_TIERS.none.description,
      href: FIGURE_TIERS.none.href,
    };
  }
  if (isFigureTierKey(identity.tier)) {
    const info = FIGURE_TIERS[identity.tier];
    return {
      key: info.key,
      label: info.badge,
      title: info.description,
      href: identity.benchId ? benchHref(identity.benchId) : info.href,
    };
  }
  return {
    key: "none",
    label: FIGURE_TIERS.none.badge,
    title: FIGURE_TIERS.none.description,
    href: FIGURE_TIERS.none.href,
  };
}

/** The long form a reader sees, with empty parts left out. */
export function identityLine(identity: EstimateIdentity): string {
  const word = KIND_WORD[identity.kind];
  // "Published · published" says nothing twice; drop the kind word when the producer already is it.
  const kindPart = word.toLowerCase() === identity.producer.trim().toLowerCase() ? "" : word;
  return [identity.producer, kindPart, identity.window, identity.baseline, identity.tierLabel]
    .filter((part) => part.length > 0)
    .join(" · ");
}

/** The short form for a table cell: "calc.", "Treasury", "sum". */
export function shortProducer(identity: EstimateIdentity): string {
  if (identity.kind === "model" || identity.kind === "model-dynamic") return "calc.";
  if (identity.kind === "package-sum") return "sum";
  if (identity.kind === "audit") return "audit";
  if (identity.kind === "unpublished") return "unpublished";
  const name = identity.producer.trim();
  if (/^published$/i.test(name)) return "published";
  if (/treasury/i.test(name)) return "Treasury";
  if (/joint committee|^jct\b/i.test(name)) return "JCT";
  if (/penn wharton|\bpwbm\b/i.test(name)) return "PWBM";
  if (/tax foundation/i.test(name)) return "Tax Foundation";
  if (/^cbo\b/i.test(name)) return "CBO";
  if (/congressional research|^crs\b/i.test(name)) return "CRS";
  const brief = name.split(/[/;(]/)[0].trim();
  return brief.length > 22 ? `${brief.slice(0, 20)}…` : brief;
}

/**
 * The same identity with the tier left off, for a figure the tier does not
 * grade: the first-year distribution and the economic effects sit under a
 * proposal whose ten-year score has a tier, but nothing was checked against
 * them.
 */
export function withoutTier(identity: EstimateIdentity): EstimateIdentity {
  return { ...identity, tier: "none", tierLabel: "", benchId: undefined, classBand: false, withheldClass: false };
}

/**
 * The same identity measured against law before P.L. 119-21 (the July 2025
 * reconciliation law), for presets whose score answers the pre-2025 question.
 * The current-baseline phrase would claim a comparison the score does not make.
 */
export function againstPre2025Law(identity: EstimateIdentity): EstimateIdentity {
  return { ...identity, baseline: PRE_2025_BASELINE };
}

export const PRE_2025_BASELINE = "against pre-2025 law";
