// Server-only: the Compare cards for a list of ids, read from the nightly export.
// The Compare page and the home page's live compare both build from this.
import type { CardComparison, CardGap, CompareCard } from "@/components/Compare";
import { comparisonYears, otherProjection, publishedWindow, sameYears, scopeDiffers, scopeSentence } from "./comparisonYears";
import { baseline, buildCatalog, isIllustrative, missExplanations, preset, presets } from "./data";
import { benchHref } from "./tiers";
import { gapKindsLabel } from "./auditPlain";
import { shareOfGdp } from "./baseline";
import { fromQuery } from "./package";
import { money, organization, presetDisplayName, shortLabel } from "./format";
import { estimateIdentity, onItsBaseline } from "./identity";
import { scoredAgainst } from "./lawStatus";
import { rangePlace } from "./publishedRange";
import { monthYear } from "./share";
import type { Credibility, PresetInfo } from "./types";

export function compareCards(ids: string[]): CompareCard[] {
  const index = presets();
  const buildIds = new Set(buildCatalog().map((row) => row.build_id));
  return ids.flatMap((id) => {
    const file = preset(id);
    if (!file) return [];
    const c = file.conventional;
    const info = index.find((row) => row.id === id);
    const published =
      info && info.cbo_published && info.cbo_score !== null && info.cbo_source
        ? {
            value: info.cbo_score,
            range: info.cbo_range ?? null,
            identity: estimateIdentity({ ...c, cbo_source: info.cbo_source }, "published"),
            date: monthYear(info.cbo_date) || null,
          }
        : null;
    const years = c.year_by_year.map((row) => ({ year: row.year, value: row.final_effect }));
    const item = {
      id,
      name: info ? presetDisplayName(info) : shortLabel(c.policy_name),
      window: c.budget_window,
      baseline: c.baseline_vintage,
      tenYear: c.ten_year_deficit_impact,
      years,
    };
    return [
      {
        gdpShare: shareOfGdp(baseline().years, years),
        gap: cardGap(c.credibility, c.budget_window, scoredAgainst(info?.status) ? null : c.baseline_vintage),
        comparison: cardComparison(item, c.credibility, info),
        hasWorking: Boolean(file.derivation),
        inBuild: buildIds.has(id),
        item,
        status: info?.status ?? null,
        illustrative: isIllustrative(id),
        calculator: onItsBaseline(estimateIdentity(c, "model"), info?.status),
        published,
      },
    ];
  });
}

/**
 * Compact like-for-like comparison data for the home preview card. Built from
 * credibility own_row_* fields regardless of whether an approved miss
 * explanation exists, so cards with smaller gaps still show the matched check.
 */
export function cardComparison(
  item: { id: string; window: string; baseline: string; tenYear: number },
  cred: Credibility | null | undefined,
  info: Pick<PresetInfo, "cbo_published" | "cbo_score" | "cbo_range" | "cbo_source" | "cbo_date" | "status"> | undefined,
): CardComparison | null {
  if (!info || !info.cbo_published || info.cbo_score === null || !info.cbo_source) return null;
  const pubWin = publishedWindow(cred);
  const years = comparisonYears(cred);
  const cardBaseline = scoredAgainst(info.status) ? null : item.baseline;
  const older = otherProjection(cred, cardBaseline);
  const scope = Boolean(scopeDiffers(cred));
  const matched = typeof cred?.own_row_model_billions === "number" ? cred.own_row_model_billions : null;
  const gapPct =
    typeof cred?.own_row_abs_pct_error === "number" && Number.isFinite(cred.own_row_abs_pct_error)
      ? cred.own_row_abs_pct_error
      : null;
  const sameCardWindow =
    pubWin === years.published &&
    [years.published, years.run].every((w) => w === "" || sameYears(w, item.window));
  const matchedDiffers =
    matched !== null && Math.abs(matched - item.tenYear) >= Math.max(0.05, Math.abs(item.tenYear) * 0.001);
  const differs = !sameCardWindow || Boolean(older) || scope || matchedDiffers;
  const hasWhyDiffer = Boolean(
    cred &&
      !info.status?.pre_2025_law &&
      cred.own_row_tier !== "fitted" &&
      !cred.own_row_range_billions &&
      typeof cred.own_row_official_billions === "number" &&
      matched !== null,
  );
  return {
    differs,
    window: item.window,
    headline: item.tenYear,
    publishedValue: info.cbo_score,
    publishedRange: info.cbo_range ?? null,
    source: organization(info.cbo_source),
    date: monthYear(info.cbo_date) || null,
    publishedWindow: pubWin,
    scoredWindow: years.run,
    sameCheckYears: years.same,
    matchedValue: matched,
    gapPct,
    scopeDiffers: scope,
    whyHref: `/explore/${item.id}${hasWhyDiffer ? "#why-differ" : "#checked"}`,
  };
}

/**
 * Build's address for the same proposals as one package, or null when any of
 * them has no Build row (Build lists published list prices, so a proposal
 * with none cannot be added there). It names the calculator's total, the one the
 * Compare page has just shown; without a basis, Build would read it as a link from
 * before December 2026 and say so.
 */
export function buildPackageHref(ids: readonly string[]): string | null {
  if (ids.length < 2) return null;
  // Build keeps one of two alternatives (say, corporate 28% and 15%), so the
  // link is offered only when every proposal survives into the package.
  const chosen = fromQuery(buildCatalog(), ids.join(","));
  return ids.every((id) => chosen.includes(id)) ? `/build?policies=${ids.join(",")}&basis=calculator` : null;
}

/**
 * The approved explanation of why a card's own benchmark row misses, or null.
 * Only owner-approved explanations (site_data/validation/miss_explanations.json)
 * are used; nothing here writes a cause of its own. When the published figure or
 * the check behind the row covers other years or terms than the card, the check's
 * own figure and gap come with it, because the card's two headline figures then
 * answer different questions.
 */
export function cardGap(
  cred: Credibility | null | undefined,
  cardWindow: string,
  cardBaseline: string | null = null,
): CardGap | null {
  const id = cred?.own_row_policy_id;
  if (!id) return null;
  const miss = missExplanations()?.rows[id];
  if (!miss || miss.causes.length === 0) return null;
  return {
    drivers: [...new Set(miss.causes.map((cause) => cause.label))],
    kinds: gapKindsLabel(miss.gap_kinds),
    miss,
    href: benchHref(id),
    check: checkSentence(cred, cardWindow, cardBaseline),
  };
}

/** What the check behind a card found, or "" when it covers the card's own policy and years on the card's own terms. */
function checkSentence(cred: Credibility, cardWindow: string, cardBaseline: string | null): string {
  if (cred.own_row_model_billions == null || cred.own_row_abs_pct_error == null) return "";
  const window = publishedWindow(cred);
  const years = comparisonYears(cred);
  const cardTerms = window === years.published && [years.published, years.run].every((w) => w === "" || sameYears(w, cardWindow));
  const older = otherProjection(cred, cardBaseline);
  const scope = scopeSentence(cred);
  if (cardTerms && !older) return scope;
  const projection = older ? ` and CBO's ${older} projection` : "";
  const off = cred.own_row_range_billions
    ? rangePlace(cred.own_row_model_billions, cred.own_row_range_billions)
    : `${cred.own_row_abs_pct_error.toFixed(1)}% from it`;
  const found = `the calculator scores ${money(cred.own_row_model_billions)}, ${off}.${scope ? ` ${scope}` : ""}`;
  if (cardTerms) return `In its check, run on CBO's ${older} projection, ${found}`;
  if (years.same) return `On the published figure's own ${scope ? "years" : "terms"} (${window})${projection}, ${found}`;
  if (years.same === false) return `The published figure covers ${window}. In its check, run on ${years.run}${projection}, ${found}`;
  return `In its check, ${found}`;
}
