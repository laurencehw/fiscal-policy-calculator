import {
  budgetAnatomy,
  evidence,
  manifest,
  preset,
  presets,
  scorecardEntries,
  sealedBattery,
  socialSecurity,
  tierOf,
  valuesArchetypes,
  type Tier,
} from "./data";
import { formatBudgetDollars } from "./anatomy";
import { HOME_PAIR } from "./compare";
import { listOf, money, presetDisplayName } from "./format";
import { isArchived } from "./lawStatus";
import { longDate } from "./share";
import { AUTHOR_URL } from "./site";
import { pluralClass } from "./takeaway";
import { FIGURE_TIERS, RETIRED_TIER, benchHref } from "./tiers";
import type { Credibility, Evidence, Manifest, PresetInfo } from "./types";

export { HOME_PAIR };

/**
 * Three pre-registered scorecard rows, not fitted reproductions, picked by a rule
 * that home.test.ts enforces: one within 5% of its published score, the
 * ordinary-rate row nearest that class's mean gap, and the largest miss of all
 * the held-out rows. Dollars are read from the nightly scorecard. None of the
 * three has a preset page, so each links to its row on Audit. They are shown in
 * the figure guide on Audit; the home page links there.
 * All three were re-picked on 28 December 2026, when the checks from CBO's older
 * volumes took the wages and incomes that CBO projected at the time
 * (planning/lanes/REVIEW_older_projections.md). The largest miss is a surtax now, so
 * the first is a spending law, and the three show three kinds of policy. The second
 * was picked once more that day, when the income of a rate change came from CBO's own
 * brackets (planning/lanes/REVIEW_income_above_threshold.md). On 30 December 2026 each
 * year got the incomes that CBO projects for it. Rate changes came closer to their
 * figures and so did that surtax, so the second and the third were picked again. The
 * largest miss is now a tax on gains at death (planning/lanes/REVIEW_incomes_of_each_year.md).
 */
export const WORKED_POLICY_IDS = [
  "fra_2023_discretionary_caps",
  "cbo2023_opt13_top4_brackets_2pp",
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
  if (tier === "fitted") return `${FIGURE_TIERS.fitted.singular}.`;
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

/**
 * The short guide on the home page: the units and sign, then one sentence on what
 * the two figures on a card are. The long version, with three worked rows, is on
 * Audit (figureGuideParagraphs), where a reader who wants the detail looks for it.
 */
export function homeSectionParagraphs(): string[] {
  const m = manifest();
  const window = m.budget_windows.join(", ");
  const vintage = m.baseline_vintages.join(" and ");
  return [
    `Figures are billions of dollars over ${window}, against CBO's ${vintage} baseline; positive adds to the deficit and negative reduces it. Where a card shows two figures, the first is this calculator's estimate and the second is the published score for the same policy, and I do not retune the calculator to close the gap.`,
  ];
}

/** Prose for the full figure guide on Audit. The two figures on a row are different quantities. */
export function figureGuideParagraphs(): string[] {
  const m = manifest();
  return [
    m.sign_convention,
    `The baseline is CBO's ${m.baseline_vintages.join(" and ")} projection, and the budget window is ${m.budget_windows.join(", ")}.`,
    "On each line below, the first figure is this calculator's conventional ten-year estimate and the second is the published score of the same policy. I do not retune the calculator to make the two match, so a gap tells us something about the model. The three lines are option checks, which are standard published options that I never tuned the model to. A row I tuned to match, when I show one, says so.",
  ];
}

export function homeRowLine(row: WorkedRow): string {
  return `${row.name}: calculator ${money(row.conventional)}; published ${money(row.published)} (${row.source}). ${tierPhrase(row.tier, row.gapPct)}`;
}

/** The home page's short guide as plain text. */
export function homeSectionText(): string {
  return ["How to read a figure", ...homeSectionParagraphs()].join(" ");
}

/** The full figure guide on Audit as plain text, worked rows included. */
export function figureGuideText(): string {
  const rows = workedRows().map(homeRowLine);
  return ["How to read a figure", ...figureGuideParagraphs(), ...rows].join(" ");
}

export type HomeCandidateTier = "out_of_sample" | "reconstruction";

export type HomeCandidateInput = Pick<
  PresetInfo,
  "id" | "name" | "display_name" | "cbo_published" | "cbo_score" | "cbo_range" | "status"
>;

/**
 * The proposals the home page's live compare may show: live (not archived)
 * proposals with a published score of their own whose own benchmark row is a
 * pre-registered prediction or an unfitted reconstruction. Both cards on the
 * first screen therefore show a real published figure beside the calculator's,
 * and neither number was set from an existing one. Calibrated references ("fitted")
 * and proposals with no published score of their own are never offered.
 */
export type HomeCandidate = {
  id: string;
  name: string;
  tier: HomeCandidateTier;
  basis: string;
};

/**
 * Whether one proposal is eligible for the home page's live compare: it is not
 * archived, it has a published score of its own, and its own benchmark row is a
 * pre-registered prediction or an unfitted reconstruction. Calibrated references
 * ("fitted") and proposals with no published score of their own are left out, so
 * both cards on the first screen show a real published figure beside the
 * calculator's and neither number was set from an existing one. A published range is
 * left out as well, because it is not a score of its own.
 */
export function homeCandidateFor(
  info: HomeCandidateInput,
  cred: Credibility | null | undefined,
): HomeCandidate | null {
  if (!cred) return null;
  if (isArchived(info.status)) return null;
  if (info.cbo_published !== true || info.cbo_score === null || info.cbo_range) return null;
  const own = cred.own_row_tier;
  if (own === "out_of_sample") {
    return {
      id: info.id,
      name: presetDisplayName(info),
      tier: "out_of_sample",
      basis: "option check, with its own published score",
    };
  }
  if (own === "reconstruction") {
    return {
      id: info.id,
      name: presetDisplayName(info),
      tier: "reconstruction",
      basis: "real-policy check, with its own published score",
    };
  }
  return null;
}

export function homeCandidates(): HomeCandidate[] {
  return presets().flatMap((info) => {
    const candidate = homeCandidateFor(info, preset(info.id)?.conventional.credibility);
    return candidate ? [candidate] : [];
  });
}

/** The pair the home page shows: the default first proposal, and ``vs`` when it is a candidate. */
export function homePair(vs: string | string[] | undefined): [string, string] {
  const first: string = HOME_PAIR[0];
  const wanted = Array.isArray(vs) ? vs[0] : vs;
  const allowed = homeCandidates().map((c) => c.id).filter((id) => id !== first);
  const second = wanted && allowed.includes(wanted) ? wanted : HOME_PAIR[1];
  return [first, second];
}

/** The eyebrow line above the home page headline, read from the export's manifest. */
export function homeKicker(): string {
  const m = manifest();
  const window = m.budget_windows[0] ?? "";
  const vintage = m.baseline_vintages[0] ?? "";
  return `U.S. federal budget scoring \u00b7 ${window}, CBO ${vintage} baseline`;
}

/** Preset ids featured as topic chips under the home search box. */
export const HOME_CHIP_PRESET_IDS = [
  "overtime-deduction-permanent",
  "tips-deduction-permanent",
  "tariffs-end-added-since-2025",
  "ss-cap-eliminate",
] as const;

export type HomeChip =
  | { kind: "preset"; id: string; label: string; href: string; tenYear: number; figure: string }
  | { kind: "page"; label: string; href: string };

/** Live topic chips under the home search box: four live proposals plus Social Security and Budget anatomy. */
export function homeChips(): HomeChip[] {
  const byId = new Map(presets().map((row) => [row.id, row]));
  const presetChips: HomeChip[] = HOME_CHIP_PRESET_IDS.map((id) => {
    const info = byId.get(id);
    const scored = preset(id);
    if (!info || !scored) throw new Error(`home chip preset ${id} is missing`);
    const tenYear = scored.conventional.ten_year_deficit_impact;
    return {
      kind: "preset",
      id,
      label: presetDisplayName(info),
      href: `/explore/${id}`,
      tenYear,
      figure: money(tenYear),
    };
  });
  const depletionYear = socialSecurity().trustees.oasdi_depletion_year;
  return [
    ...presetChips,
    { kind: "page", label: `Social Security in ${depletionYear}`, href: "/social-security" },
    { kind: "page", label: "Where the money goes", href: "/budget" },
  ];
}

/**
 * The one-line trust strip under the example: one count of every untuned check
 * that has a published score, no tier names, and an accuracy sentence generated
 * from the by-kind table so it cannot go stale. The count is never an accuracy
 * figure, and the groups are never pooled into one.
 */
export function trustStrip(): { count: number; sealed: number; text: string } {
  const ev = evidence();
  const sealed = sealedBattery()?.rows.length ?? 0;
  const real = ev.calibrated.reconstruction_published_targets ?? ev.calibrated.reconstruction;
  const count = ev.out_of_sample.n + real.n + sealed;
  const lead = `Checked against ${count} published scores from CBO, JCT, Treasury and independent scorers, in groups I keep apart.`;
  return { count, sealed, text: `${lead} ${accuracySentence(ev)}` };
}

/** The accuracy sentence on the home strip, read from the evidence report. */
export function accuracySentence(ev: Evidence = evidence()): string {
  const classes = Object.values(ev.out_of_sample_classes)
    .filter((c) => c.n >= 3 && typeof c.mean_abs_error === "number")
    .sort((a, b) => a.mean_abs_error - b.mean_abs_error);
  const parts = [`On standard options the average gap is ${ev.out_of_sample.mean_abs_error.toFixed(1)}%`];
  if (classes.length >= 2) {
    parts.push(
      `smallest for ${pluralClass(classes[0].label)} and largest for ${pluralClass(classes[classes.length - 1].label)}`,
    );
  }
  const real = ev.calibrated.reconstruction;
  const scored = ev.calibrated.reconstruction_published_targets;
  const allReal = real.mean_abs_error.toFixed(1);
  const scoredReal = scored ? scored.mean_abs_error.toFixed(1) : null;
  // The full average keeps the rows that no published score covers, so both readings are given when they differ.
  const over =
    scored && scored.n < real.n && scoredReal !== allReal
      ? `, or ${scoredReal}% over those with a published score`
      : "";
  return `${parts.join(", ")}. On real proposals, including tariffs and tax cuts, it is ${allReal}%${over}.`;
}

const TIER_ARTICLE: Record<HomeCandidateTier, "a" | "an"> = {
  out_of_sample: "an",
  reconstruction: "a",
};

/**
 * The explanation behind "Why these two?", stating the selection rule in plain
 * words and naming the pair's actual check kinds.
 */
export function homeTierNote(pair: readonly [string, string]): string {
  const byId = new Map(presets().map((row) => [row.id, row]));
  const grouped = new Map<HomeCandidateTier, string[]>();
  for (const id of pair) {
    const info = byId.get(id);
    const cred = preset(id)?.conventional.credibility;
    const own = cred?.own_row_tier;
    if (own !== "out_of_sample" && own !== "reconstruction") continue;
    const name = info ? presetDisplayName(info) : id;
    grouped.set(own, [...(grouped.get(own) ?? []), name]);
  }
  const parts: string[] = [
    "The default pair picks one live proposal that adds to the deficit and one that reduces it. Both have a published score that I did not tune the calculator to match, and neither has the smallest or the largest gap among the eligible proposals, so you see typical accuracy rather than the best or worst match.",
  ];
  const named: string[] = [];
  for (const [tier, names] of grouped) {
    const info = FIGURE_TIERS[tier];
    named.push(
      names.length === 1
        ? `${names[0]} is ${TIER_ARTICLE[tier]} ${info.singular.toLowerCase()}`
        : `${names.join(" and ")} are ${info.name.toLowerCase()}`,
    );
  }
  if (named.length) parts.push(`${named.join(", and ")}.`);
  parts.push("Rows whose number I set from an existing figure are left out, because they test nothing.");
  return parts.join(" ");
}

export type HomeByline = {
  authorName: string;
  authorUrl: string;
  role: string;
  lastRunDate: string;
  text: string;
};

/**
 * Author and nightly-run line beside the trust strip.
 * Reads the export date from manifest.json and matches About's published wording
 * ("a personal, non-commercial project", without claiming no funder until About does).
 */
export function homeByline(m: Manifest = manifest()): HomeByline {
  const authorName = "Laurence Wilse-Samson";
  const role = "an independent economist, as a personal, non-commercial project";
  const exportDate = m.scores_date ?? m.tracker_last_update ?? "";
  const lastRunDate = longDate(exportDate);
  const runClause = lastRunDate ? ` Last nightly run: ${lastRunDate}.` : "";
  return {
    authorName,
    authorUrl: AUTHOR_URL,
    role,
    lastRunDate,
    text: `Built by ${authorName}, ${role}.${runClause}`,
  };
}

export type HomeToolCard = {
  id: "budget" | "build" | "social-security";
  title: string;
  href: string;
  figure: string;
  unit: string;
  body: string;
};

function joinPackageNames(names: readonly string[]): string {
  if (names.length <= 2) return names.join(" and ");
  if (names.some((name) => name.includes(","))) {
    return `${names.slice(0, -1).join("; ")}; and ${names[names.length - 1]}`;
  }
  return listOf(names);
}

/** Three tool link cards shown after the compare and trust strip, each with one live figure from the export. */
export function homeTools(): HomeToolCard[] {
  const anatomy = budgetAnatomy();
  const budgetRow =
    anatomy?.years.find((row) => row.year === anatomy.first_projected_year) ??
    anatomy?.years[anatomy.years.length - 1] ??
    null;

  const archetypes = valuesArchetypes();
  const packageNames = archetypes.map((item) => item.name);

  const ss = socialSecurity();
  const depletionYear = ss.trustees.oasdi_depletion_year;
  const payablePct = ss.trustees.oasdi_payable_pct;
  const benefitCutPct = typeof payablePct === "number" ? 100 - payablePct : null;

  return [
    {
      id: "budget",
      title: "Budget anatomy",
      href: "/budget",
      figure: budgetRow ? formatBudgetDollars(budgetRow.outlays_total, { trillions: true }) : "",
      unit: budgetRow ? `FY${budgetRow.year} outlays` : "",
      body: budgetRow
        ? `Where the money comes from and goes in FY${budgetRow.year}, from CBO's data.`
        : "Where the money comes from and goes in one fiscal year, from CBO's data.",
    },
    {
      id: "build",
      title: "Build",
      href: "/build",
      figure: String(archetypes.length),
      unit: archetypes.length === 1 ? "starting package" : "starting packages",
      body: `Start from your values: ${joinPackageNames(packageNames)}.`,
    },
    {
      id: "social-security",
      title: "Social Security",
      href: "/social-security",
      figure: String(depletionYear),
      unit: benefitCutPct !== null ? `${benefitCutPct}% benefit cut` : "trust funds run out",
      body:
        benefitCutPct !== null
          ? `The trust funds run out in ${depletionYear}, with a ${benefitCutPct}% cut to scheduled benefits.`
          : `The trust funds run out in ${depletionYear}.`,
    },
  ];
}

export type AudienceLink = { label: string; href: string };

export type AudienceDoor = {
  who: string;
  body: string;
  links: readonly AudienceLink[];
};

/** Four audience entry points on the home page, each with direct links. */
export const AUDIENCE_DOORS: AudienceDoor[] = [
  {
    who: "General reader",
    body: "See where federal money goes, put your own budget package together, or browse proposals that cut the deficit.",
    links: [
      { label: "Budget anatomy", href: "/budget" },
      { label: "Build a package", href: "/build" },
      { label: "Proposals that reduce the deficit", href: "/explore?show=reduces&sort=size" },
    ],
  },
  {
    who: "Journalist",
    body: "Compare proposals side by side, and see each estimate beside its published score, the largest proposals first.",
    links: [
      { label: "Compare proposals", href: "/compare" },
      { label: "Published scores, largest proposals first", href: "/explore?bench=published&sort=size" },
    ],
  },
  {
    who: "Classroom",
    body: "For students and instructors: trace a score step by step, work problem sets, or pin a policy for class.",
    links: [
      { label: "Open Classroom", href: "/classroom" },
      { label: "Trace an example", href: "/explore/top-rate-39-6#working" },
      { label: "Make a class link in Tailor", href: "/tailor?classroom=1" },
    ],
  },
  {
    who: "Economist",
    body: "Read every benchmark row and its gap, or pull the frozen snapshots and the JSON API.",
    links: [
      { label: "Open the audit", href: "/audit" },
      { label: "Data and API", href: "/data" },
    ],
  },
];
