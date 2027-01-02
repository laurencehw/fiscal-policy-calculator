// What a proposal's share card shows (site review quick win 8): the figure the
// page leads with, what it measures, and the published score beside it. Kept
// out of the image route so the choices can be tested.
import { capitalized, direction, money, organization, presetDisplayName } from "./format";
import { againstTariffs, alreadyPhrase, scoredAgainst } from "./lawStatus";
import { publishedHeading, publishedText } from "./publishedRange";
import type { LawStatus, PresetInfo, ScoreResult } from "./types";

export type OgCard = {
  name: string;
  figure: string;
  tone: "adds" | "reduces" | "none";
  /** What the figure is, in a few words. */
  measures: string;
  /** "Reduces the deficit", or the current-law answer in words. */
  meaning: string;
  /** Under the figure: the published score, or the pre-2025 one. Says so where the amount was set from a figure. */
  aside: string;
  /** The conventional path, one bar per fiscal year, deficit convention. */
  bars: number[];
};

const tone = (value: number): OgCard["tone"] => (value > 0 ? "adds" : value < 0 ? "reduces" : "none");

/** The three real proposals drawn on the home page's share card (overtime, tariffs, Social Security cap). */
export const HOME_OG_PROPOSAL_IDS = [
  "overtime-deduction-permanent",
  "tariffs-end-added-since-2025",
  "ss-cap-eliminate",
] as const;

export type HomeOgBar = {
  id: string;
  name: string;
  billions: number;
  figure: string;
  tone: OgCard["tone"];
};

export type HomeOgCard = {
  title: string;
  subtitle: string;
  bars: HomeOgBar[];
};

export function homeOgCard({
  count,
  window,
  rows,
}: {
  count: number;
  window: string;
  rows: readonly { id: string; name: string; display_name?: string | null; billions: number }[];
}): HomeOgCard {
  return {
    title: "Fiscal Policy Calculator",
    subtitle: `${count} proposals · ${window} · checked against published scores`,
    bars: rows.map((row) => ({
      id: row.id,
      name: presetDisplayName(row),
      billions: row.billions,
      figure: money(row.billions),
      tone: tone(row.billions),
    })),
  };
}

export function ogCard(
  c: ScoreResult,
  info: Pick<PresetInfo, "cbo_score" | "cbo_source" | "cbo_published" | "cbo_range"> & {
    name?: string;
    display_name?: string | null;
    status?: LawStatus | null;
  },
  currentLaw: number | null,
  /** The yearly path behind ``currentLaw`` (the preset it equals); empty draws no bars. */
  currentLawBars: number[] = [],
): OgCard {
  const headline = c.ten_year_deficit_impact;
  const bars = c.year_by_year.map((row) => row.final_effect);
  const name = presetDisplayName({ name: info.name ?? c.policy_name, display_name: info.display_name });
  const status = info.status;
  const answer = status?.pre_2025_law ? status.current_law : null;
  if (answer && (answer.kind === "already_law" || currentLaw !== null)) {
    const value = answer.kind === "already_law" ? 0 : (currentLaw as number);
    const tariff = againstTariffs(status);
    return {
      name,
      figure: answer.kind === "already_law" ? "$0" : money(value),
      tone: tone(value),
      measures: `Ten-year deficit effect against ${tariff ? "the tariffs in force" : `current law, CBO ${c.baseline_vintage} baseline`}`,
      meaning: answer.kind === "already_law" ? capitalized(alreadyPhrase(status)) : direction(value),
      aside: `Against ${scoredAgainst(status)}: ${money(headline)}`,
      bars: answer.kind === "already_law" ? [] : currentLawBars,
    };
  }
  const measured = scoredAgainst(status);
  // A card travels without its page, so it has to say itself that two close figures are no test.
  const tuned =
    c.credibility?.own_row_tier === "fitted"
      ? ". The amount above was set from an existing figure, so this is no test."
      : "";
  const published =
    info.cbo_published && info.cbo_score !== null && info.cbo_source
      ? `${publishedHeading(info.cbo_range)}: ${publishedText(info.cbo_score, info.cbo_range)} (${organization(info.cbo_source)})${tuned}`
      : "No published score on file";
  return {
    name,
    figure: money(headline),
    tone: tone(headline),
    measures: `Ten-year deficit effect, ${c.budget_window}${measured ? `, against ${measured}` : ""}`,
    meaning: direction(headline),
    aside: published,
    bars,
  };
}
