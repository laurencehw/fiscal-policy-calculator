// Helpers for /for/journalists: pure example selection, live quote-guide
// assembly (reusing the exact PresetBody path), tier rows, and nav links.
import { manifest, preset, presets } from "./data";
import { presetDisplayName, shortLabel } from "./format";
import { estimateIdentity, onItsBaseline } from "./identity";
import { NAV_ITEMS, type NavItem } from "./nav";
import { quoteGuide, type QuoteGuide } from "./quoting";
import { checkStage, publishedScore, type PublishedScore } from "./scoreparts";
import { citation, versionRef } from "./share";
import { siteUrl } from "./site";
import { FIGURE_TIERS, FIGURE_TIER_KEYS, type FigureTierKey, type TierInfo } from "./tiers";
import type { LawStatus, PresetFile, PresetInfo } from "./types";

export type JournalistSlot = "strictest" | "fitted" | "pre2025";

export type JournalistCandidate = {
  id: string;
  tierKey: FigureTierKey;
  hasPublished: boolean;
  pre2025Law: boolean;
};

export type SelectedJournalistSlot = {
  slot: JournalistSlot;
  id: string;
};

export type JournalistExample = {
  slot: JournalistSlot;
  id: string;
  name: string;
  tierKey: FigureTierKey;
  pre2025Law: boolean;
  status: LawStatus | null;
  guide: QuoteGuide;
};

export const PREFERRED_STRICTEST_PRESET_ID = "top-rate-39-6";

const STRICTEST_TIERS: readonly FigureTierKey[] = [
  "sealed",
  "out_of_sample",
  "reconstruction",
];

export const JOURNALIST_WHERE_HREFS = [
  "/explore",
  "/estimates",
  "/audit",
  "/compare",
  "/tracker",
  "/data",
  "/changes",
] as const;

/**
 * Choose up to three distinct presets for /for/journalists by rule:
 * 1. First current-law preset at the strictest untuned tier with a published score
 *    (preferring top-rate-39-6 when it qualifies at that tier);
 * 2. First calibrated ("fitted") preset with a published score (preferring current law);
 * 3. First preset scored against law before July 2025.
 * Any slot with no qualifying preset is omitted.
 */
export function selectJournalistExamples(
  candidates: readonly JournalistCandidate[],
): SelectedJournalistSlot[] {
  const pre2025Match = candidates.find((c) => c.pre2025Law) ?? null;

  let strictestMatch: JournalistCandidate | null = null;
  const currentPublished = candidates.filter((c) => c.hasPublished && !c.pre2025Law);
  for (const tier of STRICTEST_TIERS) {
    const inTier = currentPublished.filter((c) => c.tierKey === tier);
    if (inTier.length === 0) continue;
    strictestMatch = inTier.find((c) => c.id === PREFERRED_STRICTEST_PRESET_ID) ?? inTier[0];
    break;
  }

  const fittedMatch =
    candidates.find((c) => c.tierKey === "fitted" && c.hasPublished && !c.pre2025Law) ??
    candidates.find(
      (c) =>
        c.tierKey === "fitted" &&
        c.hasPublished &&
        c.id !== pre2025Match?.id &&
        c.id !== strictestMatch?.id,
    ) ??
    null;

  const out: SelectedJournalistSlot[] = [];
  if (strictestMatch) out.push({ slot: "strictest", id: strictestMatch.id });
  if (fittedMatch) out.push({ slot: "fitted", id: fittedMatch.id });
  if (pre2025Match) out.push({ slot: "pre2025", id: pre2025Match.id });
  return out;
}

/** The five figure tiers in display order, read directly from FIGURE_TIERS. */
export function journalistTierRows(): TierInfo[] {
  return FIGURE_TIER_KEYS.map((key) => FIGURE_TIERS[key]);
}

/** Where-to-look links with their blurbs imported from web/lib/nav.ts. */
export function journalistWhereLinks(): NavItem[] {
  const byHref = new Map(NAV_ITEMS.map((item) => [item.href, item]));
  return JOURNALIST_WHERE_HREFS.flatMap((href) => {
    const item = byHref.get(href);
    return item ? [item] : [];
  });
}

/**
 * Build the worked quoting examples from live site_data using the same
 * loader and quoteGuide arguments that PresetBody passes to CiteBlock.
 */
export function journalistExamples(): JournalistExample[] {
  const index = presets();
  const m = manifest();
  const scoresDate = versionRef(m.scores_date, m.scores_fingerprint);
  const site = siteUrl();

  const loaded = new Map<
    string,
    { info: PresetInfo; file: PresetFile; tierKey: FigureTierKey; pub: PublishedScore | null }
  >();
  const candidates: JournalistCandidate[] = [];

  for (const info of index) {
    const file = preset(info.id);
    if (!file) continue;
    const c = file.conventional;
    const chk = checkStage(c.credibility);
    const pub = publishedScore(info, c.credibility);
    loaded.set(info.id, { info, file, tierKey: chk.tierKey, pub });
    candidates.push({
      id: info.id,
      tierKey: chk.tierKey,
      hasPublished: pub !== null,
      pre2025Law: Boolean(info.status?.pre_2025_law),
    });
  }

  return selectJournalistExamples(candidates).flatMap(({ slot, id }) => {
    const entry = loaded.get(id);
    if (!entry) return [];
    const { info, file, tierKey, pub } = entry;
    const c = file.conventional;
    const name = presetDisplayName(info) || shortLabel(c.policy_name);
    const status = info.status ?? null;
    const baseIdentity = estimateIdentity(c, "model");
    const modelIdentity = onItsBaseline(baseIdentity, status);
    const cite = citation({
      title: name,
      identity: modelIdentity,
      path: `/explore/${info.id}`,
      scoresDate,
      site,
    });
    const guide = quoteGuide({
      name,
      modelBillions: c.ten_year_deficit_impact,
      budgetWindow: modelIdentity.window,
      baseline: modelIdentity.baseline,
      tierKey,
      published: pub,
      pre2025Law: Boolean(status?.pre_2025_law),
      scoredAgainst: status?.scored_against,
      url: cite.url,
    });
    return [
      {
        slot,
        id: info.id,
        name,
        tierKey,
        pre2025Law: Boolean(status?.pre_2025_law),
        status,
        guide,
      },
    ];
  });
}
