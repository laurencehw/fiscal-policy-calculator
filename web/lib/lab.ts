// Pure helpers for the guided 15-minute lab at /classroom/lab (no React, no fs).
import { feedbackLines, type FeedbackLine } from "./economy";
import { plainDescription, presetDisplayName, shortLabel } from "./format";
import { credibilityFromBand, frozenView } from "./frozenPreset";
import { estimateIdentity, onItsBaseline } from "./identity";
import { quoteGuide, type QuoteGuide } from "./quoting";
import { latestEntry, resolveSnapshot, type Snapshot, type SnapshotIndex } from "./research";
import { parametersLine } from "./scoreMath";
import { checkStage, publishedScore, publishedStage } from "./scoreparts";
import { citation, longDate, withVersion } from "./share";
import { FIGURE_TIERS, type FigureTierKey } from "./tiers";
import type { DistGrouping, PresetFile, PresetInfo, ResultViews } from "./types";
import { noTableReason, publishers } from "./whoPays";
import { DIRECT_NOTE, workingSteps } from "./working";

export const LAB_PRESET_IDS = [
  "top-rate-39-6",
  "corporate-28pct",
  "millionaire-surtax-5pp",
] as const;

export type LabPresetId = (typeof LAB_PRESET_IDS)[number];

export const OFFSET_SHARE_TOLERANCE_PP = 2;

export const NO_PUBLISHED_SCORE_LINE = "No published score is on file for this exact proposal.";

const ZERO_TOL = 1e-9;

export function isLabPresetId(id: string | null | undefined): id is LabPresetId {
  return typeof id === "string" && (LAB_PRESET_IDS as readonly string[]).includes(id);
}

export function labPresetIdFrom(value: string | null | undefined): LabPresetId {
  return isLabPresetId(value) ? value : LAB_PRESET_IDS[0];
}

export type LabFirstYear = {
  year: number;
  /** First-year static revenue effect in billions (revenue convention: positive is more revenue). */
  staticRevenue: number;
  /** First-year behavioral offset in billions (magnitude eroded from static revenue, signed with static revenue). */
  behavioralOffset: number;
  /** Behavioral offset as a percentage of static revenue (for example, 34.62 for 34.6%). */
  offsetSharePct: number;
};

export type LabPublished = {
  source: string;
  figure: number;
  window: string | null;
  date: string | null;
};

export type LabDynamic = {
  total: number;
  conventional: number;
  /** Revenue feedback and interest, as effects on the deficit (lib/economy.ts). With `conventional` they make `total`. */
  lines: FeedbackLine[];
  model: string | null;
};

/** What to know about the dynamic score. A lab pinned to an older version gets what was true of that one. */
export function dynamicCaveat({ lines }: LabDynamic): string {
  return lines.some((line) => line.key === "existing")
    ? "The dynamic score adds what a changed economy brings in or costs, and interest on the federal debt, to the conventional score. Most of the responses it uses are ones that CBO has published. My comparisons with published scores leave this view out."
    : "The dynamic score in this older version adds economic feedback from demand, and interest on the added debt, to the conventional score. My comparisons with published scores leave this view out.";
}

export type LabWhoPays = {
  year: number;
  groupName: string;
  /** Top income group's share of that year's tax change, as a percentage. */
  topSharePct: number;
  totalTaxChangeBillions: number;
  engine: DistGrouping["engine"];
  /** Who published the split, when it is a published one: "the Joint Committee on Taxation". */
  publishedBy: string;
};

export type LabPreset = {
  id: LabPresetId;
  name: string;
  summary: string;
  budgetWindow: string;
  baseline: string;
  tenYearConventional: number;
  firstYear: LabFirstYear | null;
  unbrokenNote: string | null;
  published: LabPublished | null;
  noPublishedNote: string | null;
  tierKey: FigureTierKey;
  ownRowErrorLine: string | null;
  benchHref: string | null;
  dynamic: LabDynamic | null;
  whoPays: LabWhoPays | null;
  whoPaysUnavailableReason: string | null;
  quoteGuide: QuoteGuide;
  explorePath: string;
};

/**
 * Build the lab view of one preset from already-loaded site_data records.
 * Returns null for unknown ids or missing preset files.
 */
export function buildLabPreset(args: {
  id: string;
  file: PresetFile | null | undefined;
  info: PresetInfo | null | undefined;
  views: ResultViews | null | undefined;
  scoresDate: string;
  site: string;
}): LabPreset | null {
  if (!isLabPresetId(args.id) || !args.file) return null;

  const c = args.file.conventional;
  const d = args.file.dynamic;
  const info = args.info ?? null;
  const name = info ? presetDisplayName(info) : shortLabel(c.policy_name);
  const summary = parametersLine(plainDescription(c.policy_description));
  const status = info?.status ?? null;
  const modelIdentity = onItsBaseline(estimateIdentity(c, "model"), status);
  const explorePath = `/explore/${args.id}`;
  const cite = citation({
    title: name,
    identity: modelIdentity,
    path: explorePath,
    scoresDate: args.scoresDate,
    site: args.site,
  });

  const pub = publishedScore(info, c.credibility);
  const pubStage = publishedStage(info, c.credibility, c.budget_window);
  const chk = checkStage(c.credibility);
  const published: LabPublished | null = pub
    ? { source: pub.source, figure: pub.billions, window: pub.window, date: pub.date }
    : null;
  const noPublishedNote =
    published !== null
      ? null
      : pubStage.kind === "unpublished"
        ? `${NO_PUBLISHED_SCORE_LINE} The comparison figure on file is not a published estimate.`
        : NO_PUBLISHED_SCORE_LINE;

  const guide = quoteGuide({
    name,
    modelBillions: c.ten_year_deficit_impact,
    budgetWindow: modelIdentity.window,
    baseline: modelIdentity.baseline,
    tierKey: chk.tierKey,
    published: pub,
    pre2025Law: Boolean(status?.pre_2025_law),
    scoredAgainst: status?.scored_against,
    url: cite.url,
  });

  // First-year static revenue and behavioral offset from the derivation when broken out.
  const deriv = args.file.derivation ?? null;
  const y0 = deriv?.years?.[0] ?? null;
  let firstYear: LabFirstYear | null = null;
  let unbrokenNote: string | null = null;
  if (deriv && deriv.checks.conventional_identity && y0 && Math.abs(y0.static_revenue) > ZERO_TOL) {
    firstYear = {
      year: y0.year,
      staticRevenue: y0.static_revenue,
      behavioralOffset: y0.behavioral_offset,
      offsetSharePct: (Math.abs(y0.behavioral_offset) / Math.abs(y0.static_revenue)) * 100,
    };
  } else {
    const steps = workingSteps(deriv, {});
    const direct = steps.find((step) => step.id === "conventional" && step.note);
    unbrokenNote = direct?.note ?? DIRECT_NOTE;
  }

  let dynamic: LabDynamic | null = null;
  if (
    d.dynamic_adjusted_impact !== null &&
    d.revenue_feedback !== null &&
    d.debt_service !== null
  ) {
    dynamic = {
      total: d.dynamic_adjusted_impact,
      conventional: c.ten_year_deficit_impact,
      lines: feedbackLines({
        revenue_feedback: d.revenue_feedback,
        interest_on_existing_debt: d.interest_on_existing_debt,
        debt_service: d.debt_service,
      }),
      model: d.dynamic_model,
    };
  } else if (args.views?.economic.available) {
    const econ = args.views.economic;
    dynamic = {
      total: econ.dynamic_total_billions,
      conventional: econ.conventional_billions,
      lines: feedbackLines({
        revenue_feedback: econ.revenue_feedback_billions,
        interest_on_existing_debt: econ.interest_on_existing_debt_billions,
        debt_service: econ.debt_service_billions,
      }),
      model: econ.model,
    };
  }

  // Top income group's share of the tax change from Who pays.
  let whoPays: LabWhoPays | null = null;
  let whoPaysUnavailableReason: string | null = null;
  const dist = args.views?.distribution ?? null;
  if (dist?.available) {
    const grouping = dist.groupings.quintile ?? dist.groupings.decile ?? dist.groupings.jct_dollar;
    if (grouping && grouping.groups.length > 0) {
      const topGroup = grouping.groups.reduce(
        (best, group) => (group.floor > best.floor ? group : best),
        grouping.groups[0],
      );
      whoPays = {
        year: grouping.year,
        groupName: topGroup.name,
        topSharePct: topGroup.share_of_total * 100,
        totalTaxChangeBillions: grouping.total_tax_change_billions,
        engine: grouping.engine,
        publishedBy: publishers(dist.sources),
      };
    }
  } else if (dist && !dist.available) {
    whoPaysUnavailableReason = noTableReason(dist);
  }

  return {
    id: args.id,
    name,
    summary,
    budgetWindow: modelIdentity.window,
    baseline: modelIdentity.baseline,
    tenYearConventional: c.ten_year_deficit_impact,
    firstYear,
    unbrokenNote,
    published,
    noPublishedNote,
    tierKey: chk.tierKey,
    ownRowErrorLine: chk.line,
    benchHref: chk.benchHref,
    dynamic,
    whoPays,
    whoPaysUnavailableReason,
    quoteGuide: guide,
    explorePath,
  };
}

const SNAPSHOT_IDENTITY_TOL = 0.01;
const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

function finiteNum(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

/**
 * Build the lab view of one preset from a frozen snapshot file.
 * Returns null for unknown ids, presets absent from the snapshot, or missing headline figures.
 */
export function buildLabPresetFromSnapshot(
  snapshot: Snapshot,
  id: string,
  args: {
    site: string;
    info?: PresetInfo | null;
  },
): LabPreset | null {
  if (!isLabPresetId(id)) return null;
  const record = snapshot.presets.find((item) => item.id === id);
  if (!record) return null;
  const view = frozenView(snapshot, id);
  if (!view || view.conventional === null) return null;

  const budgetWindow = view.budgetWindow ?? snapshot.budget_windows[0] ?? "";
  const baselineVintage = view.baselineVintage ?? snapshot.baseline_vintages[0];
  const cred = credibilityFromBand(record.error_band);
  const status = args.info?.status ?? null;
  const modelIdentity = onItsBaseline(
    estimateIdentity(
      {
        ...(budgetWindow ? { budget_window: budgetWindow } : {}),
        ...(baselineVintage ? { baseline_vintage: baselineVintage } : {}),
        credibility: cred,
      },
      "model",
    ),
    status,
  );

  const summary = args.info?.description ? parametersLine(plainDescription(args.info.description)) : "";
  const explorePath = withVersion(`/explore/${id}`, snapshot.id);
  const cite = citation({
    title: view.name,
    identity: modelIdentity,
    path: `/explore/${id}`,
    scoresDate: snapshot.id,
    site: args.site,
  });

  const pubInfo: Pick<PresetInfo, "cbo_published" | "cbo_score" | "cbo_source" | "cbo_date"> = {
    cbo_published: record.published?.is_published_score === true,
    cbo_score: finiteNum(record.published?.billions),
    cbo_source: typeof record.published?.source === "string" ? record.published.source : null,
    cbo_date: typeof record.published?.date === "string" ? record.published.date : null,
  };
  const pub = publishedScore(pubInfo, cred);
  const chk = checkStage(cred);
  const published: LabPublished | null = pub
    ? { source: pub.source, figure: pub.billions, window: pub.window, date: pub.date }
    : null;
  const noPublishedNote =
    published !== null
      ? null
      : view.published.kind === "unpublished"
        ? `${NO_PUBLISHED_SCORE_LINE} The comparison figure on file is not a published estimate.`
        : NO_PUBLISHED_SCORE_LINE;

  const guide = quoteGuide({
    name: view.name,
    modelBillions: view.conventional,
    budgetWindow: modelIdentity.window,
    baseline: modelIdentity.baseline,
    tierKey: chk.tierKey,
    published: pub,
    pre2025Law: Boolean(status?.pre_2025_law),
    scoredAgainst: status?.scored_against,
    url: cite.url,
  });

  // First-year static revenue and behavioral offset from conventional.year_by_year[0].
  // Same sign convention as derivation.years[0]: revenue_effect is static revenue (positive raises revenue)
  // and behavioral_offset is signed with static revenue, so -(revenue_effect - behavioral_offset) = final_effect.
  const y0 = record.conventional.year_by_year?.[0] ?? null;
  const y0Year = y0 ? finiteNum(y0.year) : null;
  const y0Static = y0 ? finiteNum(y0.revenue_effect) : null;
  const y0Offset = y0 ? finiteNum(y0.behavioral_offset) : null;
  const y0Final = y0 ? finiteNum(y0.final_effect) : null;
  let firstYear: LabFirstYear | null = null;
  let unbrokenNote: string | null = null;
  if (
    y0Year !== null &&
    y0Static !== null &&
    y0Offset !== null &&
    y0Final !== null &&
    Math.abs(y0Static) > ZERO_TOL &&
    Math.abs(y0Final + y0Static - y0Offset) <= SNAPSHOT_IDENTITY_TOL
  ) {
    firstYear = {
      year: y0Year,
      staticRevenue: y0Static,
      behavioralOffset: y0Offset,
      offsetSharePct: (Math.abs(y0Offset) / Math.abs(y0Static)) * 100,
    };
  } else {
    unbrokenNote = DIRECT_NOTE;
  }

  const dynTotal = view.dynamic;
  const dynFeedback = finiteNum(record.dynamic.revenue_feedback);
  const dynDebt = finiteNum(record.dynamic.debt_service);
  const dynamic: LabDynamic | null =
    dynTotal !== null && dynFeedback !== null && dynDebt !== null
      ? {
          total: dynTotal,
          conventional: view.conventional,
          lines: feedbackLines({
            revenue_feedback: dynFeedback,
            interest_on_existing_debt: finiteNum(record.dynamic.interest_on_existing_debt),
            debt_service: dynDebt,
          }),
          model: view.dynamicModel,
        }
      : null;

  return {
    id,
    name: view.name,
    summary,
    budgetWindow: modelIdentity.window,
    baseline: modelIdentity.baseline,
    tenYearConventional: view.conventional,
    firstYear,
    unbrokenNote,
    published,
    noPublishedNote,
    tierKey: chk.tierKey,
    ownRowErrorLine: chk.line,
    benchHref: chk.benchHref,
    dynamic,
    whoPays: null,
    whoPaysUnavailableReason: null,
    quoteGuide: guide,
    explorePath,
  };
}

/** Snapshot reference to use when pinning /classroom/lab, preferring currentRef when it resolves. */
export function labPinRef(index: SnapshotIndex, currentRef: string): string | null {
  const resolved = currentRef ? resolveSnapshot(index, currentRef) : null;
  return resolved?.id ?? latestEntry(index)?.id ?? null;
}

/** Why a `v` ref on /classroom/lab cannot be pinned, naming any snapshots from that date. */
export function labUnavailableSentence(index: SnapshotIndex, v: string): string {
  const ref = v.trim();
  const date = ref.slice(0, 10);
  const sameDay = ISO_DATE.test(date)
    ? index.snapshots.filter((s) => s.scores_date === date).map((s) => s.id)
    : [];
  if (ISO_DATE.test(ref)) {
    return `This link names figures dated ${longDate(ref)}, and this site holds no snapshot from that date, so the lab cannot be pinned to those figures. Below is the lab on the current figures.`;
  }
  const others = sameDay.length ? ` Snapshots from that date: ${sameDay.join(", ")}.` : "";
  return `This link names snapshot ${ref}, which this site has no record of, so the lab cannot be pinned to those figures.${others} Below is the lab on the current figures.`;
}

export type OffsetShareCheck = {
  withinTolerance: boolean;
  answerPct: number;
  expectedPct: number;
  diffPct: number;
};

/** Check a student's offset-share percentage against the model value within 2 percentage points. */
export function checkOffsetShare(
  answerPct: number,
  expectedPct: number,
  tolerancePp = OFFSET_SHARE_TOLERANCE_PP,
): OffsetShareCheck | null {
  if (!Number.isFinite(answerPct) || !Number.isFinite(expectedPct)) return null;
  const diffPct = Math.abs(answerPct - expectedPct);
  return {
    withinTolerance: diffPct <= tolerancePp + ZERO_TOL,
    answerPct,
    expectedPct,
    diffPct,
  };
}

export type TierTestAnswer = {
  isTest: boolean;
  label: "Yes" | "No";
  explanation: string;
};

/**
 * Answer "Is a close match here a test of the calculator?" from the benchmark tier key,
 * worded from FIGURE_TIERS descriptions in web/lib/tiers.ts.
 */
export function isCloseMatchATest(tierKey: FigureTierKey): TierTestAnswer {
  const tier = FIGURE_TIERS[tierKey];
  const isTest = tierKey !== "fitted" && tierKey !== "none";
  const label = isTest ? "Yes" : "No";
  return {
    isTest,
    label,
    explanation: `${label}. ${tier.description}`,
  };
}

/** The caveat beside the who-pays share, in the words of lib/whoPays.ts. */
export function whoPaysCaveat({ engine, publishedBy }: Pick<LabWhoPays, "engine" | "publishedBy">): string {
  const split = {
    microsim: "The split comes from a separate calculation on a file of families, built from Census survey data for 2023, adjusted to match IRS totals and raised to the incomes of the year shown.",
    score: "The split is the score's own, added up family by family.",
    synthetic: "The split is approximate, so read it for the pattern.",
    published: `The split is from ${publishedBy}.`,
  }[engine];
  return (
    "This is a share of one year's tax change, before any change in behavior, and not of the ten-year deficit figure. " + split
  );
}

export type DeficitSign = "reduces" | "adds";

/** Whether a student's predicted deficit direction matches the ten-year conventional score. */
export function predictionMatches(sign: DeficitSign | null, tenYearDeficit: number): boolean | null {
  if (!sign || !Number.isFinite(tenYearDeficit) || tenYearDeficit === 0) return null;
  return sign === "reduces" ? tenYearDeficit < 0 : tenYearDeficit > 0;
}

/** Default text for step 5: the quote guide sentence followed by the student's takeaway. */
export function defaultQuoteDraft(sentence: string, takeaway: string): string {
  const cleanTakeaway = takeaway.trim();
  return cleanTakeaway ? `${sentence}\n\n${cleanTakeaway}` : sentence;
}

// ---- Saved progress (one record per preset, in this browser's localStorage) ----

export type LabProgress = {
  predictSign: DeficitSign | null;
  predictSize: string;
  offsetInput: string;
  offsetChecked: boolean;
  step2Revealed: boolean;
  isTestAnswer: "yes" | "no" | null;
  takeaway: string;
  quoteDraft: string | null;
};

export const EMPTY_LAB_PROGRESS: LabProgress = {
  predictSign: null,
  predictSize: "",
  offsetInput: "",
  offsetChecked: false,
  step2Revealed: false,
  isTestAnswer: null,
  takeaway: "",
  quoteDraft: null,
};

export function labProgressKey(presetId: LabPresetId, snapshotId?: string | null): string {
  const pin = snapshotId?.trim();
  return pin ? `fpc-classroom:lab:${pin}:${presetId}` : `fpc-classroom:lab:${presetId}`;
}

const textField = (value: unknown, max: number): string | undefined =>
  typeof value === "string" ? value.slice(0, max) : undefined;

/** Read saved lab progress defensively; malformed data starts fresh. */
export function parseLabProgress(raw: string | null): LabProgress {
  if (!raw) return { ...EMPTY_LAB_PROGRESS };
  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch {
    return { ...EMPTY_LAB_PROGRESS };
  }
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    return { ...EMPTY_LAB_PROGRESS };
  }
  const d = parsed as Record<string, unknown>;
  const predictSign: DeficitSign | null =
    d.predictSign === "reduces" || d.predictSign === "adds" ? d.predictSign : null;
  const isTestAnswer: "yes" | "no" | null =
    d.isTestAnswer === "yes" || d.isTestAnswer === "no" ? d.isTestAnswer : null;
  const offsetChecked = d.offsetChecked === true;
  const step2Revealed = d.step2Revealed === true || offsetChecked;
  const quoteDraft = textField(d.quoteDraft, 8000);
  return {
    predictSign,
    predictSize: textField(d.predictSize, 200) ?? "",
    offsetInput: textField(d.offsetInput, 40) ?? "",
    offsetChecked,
    step2Revealed,
    isTestAnswer,
    takeaway: textField(d.takeaway, 4000) ?? "",
    quoteDraft: quoteDraft === undefined ? null : quoteDraft,
  };
}
