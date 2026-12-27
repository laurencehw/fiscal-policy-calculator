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
import { publishedWindow } from "./comparisonYears";
import { capitalized, possessive, spokenSource } from "./format";
import { pluralClass } from "./takeaway";
import type { Credibility, LawStatus } from "./types";

export type IdentityKind = "model" | "model-dynamic" | "published" | "unpublished" | "package-sum" | "audit";

/** What a sum of list prices is, said the same way in its tag and in Build's notes. */
export const LIST_SUM_NOTE =
  "The sum of the list prices, each for its own source's years. It does not adjust for interactions between the policies.";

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
  /** True when `limitation` opens with the reason this proposal has no published score. */
  noScoreReason?: boolean;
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

/** The policies whose view with economic feedback has a supply side (`fiscal_model/supply_channel.py`). */
export const SUPPLY_SIDE_FOR = "corporate rates and equipment write-offs only";

const KIND_WORD: Record<IdentityKind, string> = {
  model: "conventional",
  "model-dynamic": `with demand-side feedback, supply side for ${SUPPLY_SIDE_FOR}`,
  published: "published",
  unpublished: "unpublished estimate",
  "package-sum": "added up without interactions",
  audit: "benchmark audit",
};

/** "February 2026" → "CBO Feb 2026 baseline". Empty when the vintage is unknown. */
export function baselinePhrase(vintage: string | undefined): string {
  const text = (vintage ?? "").trim();
  if (!text) return "";
  const [month, year] = text.split(/\s+/);
  const short = MONTHS[month.toLowerCase()];
  if (short && year) return `CBO ${short} ${year} baseline`;
  return `CBO ${text} baseline`;
}

function resolveTier(cred: Credibility | null | undefined, publisher?: string | null): {
  tier: string;
  tierLabel: string;
  limitation: string;
  benchId?: string;
  classBand?: boolean;
  withheldClass?: boolean;
  noScoreReason?: boolean;
} {
  if (!cred) {
    return { tier: "none", tierLabel: "", limitation: "Each proposal names the kind of check it had." };
  }
  const own = cred.own_row_tier?.trim();
  if (own) {
    const tierLabel = tierSingular(own) || cred.own_row_tier_label?.trim() || own;
    const benchId = cred.own_row_policy_id?.trim() || undefined;
    return { tier: own, tierLabel, limitation: limitationForTier(own, cred, publisher), benchId };
  }
  const n = cred.n_tier1_rows ?? 0;
  if (n > 0) {
    return {
      tier: "out_of_sample",
      tierLabel: `option checks, n=${n}`,
      limitation: classBandSentence(n, cred.class_label, cred.mean_abs_pct_error),
      classBand: true,
    };
  }
  const withheldClass = Boolean(cred.withheld_class);
  const noScore = cred.no_score_reason?.trim() ?? "";
  const rawReason = cred.no_band_reason?.trim() ?? "";
  const bandReason = rawReason
    ? `${capitalized(rawReason.replace(/\.+$/, ""))}.`
    : "No published benchmark is scored against this policy.";
  return {
    tier: "none",
    tierLabel: FIGURE_TIERS.none.singular,
    limitation: noScore ? [noScore, withheldClass ? bandReason : ""].filter(Boolean).join(" ") : bandReason,
    ...(withheldClass ? { withheldClass: true } : {}),
    ...(noScore ? { noScoreReason: true } : {}),
  };
}

/**
 * The tap note for a custom setting (Tailor, or any proposal no agency scored):
 * no exact published score, so the range comes from the option checks on the
 * same kind of policy. Same statistic as before, said for a reader.
 */
export function classBandSentence(
  n: number,
  classLabel: string | null | undefined,
  meanAbsPctError?: number | null,
): string {
  const cls = classLabel?.trim();
  const options = n === 1 ? "option" : "options";
  const kind = cls ? ` of this kind (${pluralClass(cls)})` : "";
  const similar = cls ? "" : "similar ";
  const mean =
    typeof meanAbsPctError === "number" && Number.isFinite(meanAbsPctError)
      ? ` came within ${Math.round(meanAbsPctError)}% of the published score on average`
      : " set the range shown";
  return `I have no published score for this exact setting. On ${n} ${similar}CBO, JCT and Treasury ${options}${kind}, my estimates${mean}. I studied those misses to improve the model, so treat this as a practice-set figure.`;
}

/**
 * The tap note beside a figure with its own benchmark row. An option check names
 * its publisher where known; every other tier uses its plain description.
 */
function limitationForTier(tier: string, cred: Credibility, publisher?: string | null): string {
  const who = publisher?.trim() ? possessive(spokenSource(publisher)) : "a";
  if (tier === "out_of_sample") {
    const against = `${who} published score for this option`;
    return `Checked against ${against}, not tuned to match. I studied the misses on option checks to improve the model.`;
  }
  if (tier === "reconstruction") {
    const against = `${who} ${cred.own_row_range_billions ? "published range" : "published score"}`;
    return `Checked against ${against} for a real proposal, tariff or enacted law, not tuned to match.`;
  }
  if (tier === "fitted") return "Set from an existing figure for the policy, so how close it comes says nothing about accuracy.";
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
      producer: "Published estimates",
      kind,
      window: "",
      baseline: "",
      tier: "none",
      tierLabel: "",
      limitation: LIST_SUM_NOTE,
    };
  }
  if (kind === "audit") {
    return {
      producer: "This calculator",
      kind,
      window: "",
      baseline: baselinePhrase(result.baseline_vintage),
      tier: "none",
      tierLabel: "groups kept separate",
      limitation: "I report the checks in separate groups and never average the groups into one accuracy figure.",
    };
  }
  const { tier, tierLabel, limitation, benchId, classBand, withheldClass, noScoreReason } = resolveTier(
    result.credibility,
    result.cbo_source,
  );
  if (kind === "unpublished") {
    // A reference figure that no document prints, on an older snapshot. Never
    // tagged "published".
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
        "Includes demand-side feedback and interest on the debt, plus a capital-stock supply channel for the corporate rate and the write-off of equipment only. Other taxes have no supply-side channel, so for capital and individual taxes this figure can move in the opposite direction from CBO and JCT dynamic estimates. This figure is not checked against a published dynamic estimate.",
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
    ...(noScoreReason ? { noScoreReason } : {}),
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
      const title = !reason
        ? WITHHELD_CLASS_BADGE_TITLE
        : identity.noScoreReason
          ? reason
          : `No published benchmark for this exact figure; ${reason[0].toLowerCase()}${reason.slice(1)}`;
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
      title: identity.noScoreReason ? identity.limitation : FIGURE_TIERS.none.description,
      href: FIGURE_TIERS.none.href,
    };
  }
  if (isFigureTierKey(identity.tier)) {
    const info = FIGURE_TIERS[identity.tier];
    return {
      key: info.key,
      label: info.badge,
      // The tap note for this surface: a named publisher on an option check,
      // "not a test" on a tuned row, the plain description otherwise.
      title: identity.limitation || info.description,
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

/**
 * The long form for a place that also shows the badge, without the tier the badge
 * already names. A class of option checks stays: its badge says only "No benchmark".
 */
export function lineBesideBadge(identity: EstimateIdentity): string {
  return identityLine(tierBadge(identity) && !identity.classBand ? { ...identity, tierLabel: "" } : identity);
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
  if (/responsible federal budget|^crfb\b/i.test(name)) return "CRFB";
  const brief = name.split(/[/;(]/)[0].trim();
  return brief.length > 22 ? `${brief.slice(0, 20)}…` : brief;
}

/**
 * The same identity with the tier left off, for a figure the tier does not
 * grade: the one-year split by income and the economic effects sit under a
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

/**
 * The same identity with what its score is measured against: pre-2025 law, or the older
 * law or tariffs it names, for an archived preset; the CBO baseline with the tariffs in
 * force for a live tariff; and the CBO baseline, unchanged, for everything else.
 */
export function onItsBaseline(
  identity: EstimateIdentity,
  status: Pick<LawStatus, "pre_2025_law" | "scored_against" | "starts_from"> | null | undefined,
): EstimateIdentity {
  if (status?.scored_against) return { ...identity, baseline: `against ${status.scored_against}` };
  if (status?.pre_2025_law) return againstPre2025Law(identity);
  return status?.starts_from ? { ...identity, baseline: `${identity.baseline}, with ${status.starts_from}` } : identity;
}
