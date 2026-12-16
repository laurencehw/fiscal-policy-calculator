// Pure helpers for the guided 15-minute lab at /classroom/lab (no React, no fs).
import { plainDescription, presetDisplayName, shortLabel } from "./format";
import { againstPre2025Law, estimateIdentity, type EstimateIdentity } from "./identity";
import { quoteGuide, type QuoteGuide } from "./quoting";
import { parametersLine } from "./scoreMath";
import { checkStage, publishedScore, publishedStage } from "./scoreparts";
import { citation } from "./share";
import { FIGURE_TIERS, type FigureTierKey } from "./tiers";
import type { PresetFile, PresetInfo, ResultViews } from "./types";
import { workingSteps } from "./working";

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
  /** Deficit effect of economic feedback in billions (positive adds to the deficit). */
  revenueFeedbackDeficit: number;
  /** Deficit effect of debt service in billions (positive adds to the deficit). */
  debtService: number;
  model: string | null;
};

export type LabWhoPays = {
  year: number;
  groupName: string;
  /** Top income group's share of the first-year static tax change, as a percentage. */
  topSharePct: number;
  totalTaxChangeBillions: number;
  engine: "microsim" | "synthetic";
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

const WHO_PAYS_REASONS: Record<string, string> = {
  not_a_tax_policy: "This is a spending or sector policy, so there is no tax table by income group.",
  not_representable:
    "The distribution engine cannot yet represent this kind of policy household by household (for example estate tax, tariffs, international or enforcement provisions). An all-zero table would look flat and be wrong, so I do not show one.",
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
  const lawAware = (identity: EstimateIdentity) =>
    status?.pre_2025_law ? againstPre2025Law(identity) : identity;
  const modelIdentity = lawAware(estimateIdentity(c, "model"));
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
    unbrokenNote =
      direct?.note ??
      "This module reports the change in the deficit directly. It is not split into a static and a behavioral part here.";
  }

  // Dynamic figure and its components in deficit convention (conventional + feedback + debt service = total).
  let dynamic: LabDynamic | null = null;
  if (
    d.dynamic_adjusted_impact !== null &&
    d.revenue_feedback !== null &&
    d.debt_service !== null
  ) {
    dynamic = {
      total: d.dynamic_adjusted_impact,
      conventional: c.ten_year_deficit_impact,
      revenueFeedbackDeficit: -d.revenue_feedback,
      debtService: d.debt_service,
      model: d.dynamic_model,
    };
  } else if (args.views?.economic.available) {
    const econ = args.views.economic;
    dynamic = {
      total: econ.dynamic_total_billions,
      conventional: econ.conventional_billions,
      revenueFeedbackDeficit: -econ.revenue_feedback_billions,
      debtService: econ.debt_service_billions,
      model: econ.model,
    };
  }

  // Top income group's share of the first-year static tax change from Who pays.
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
      };
    }
  } else if (dist && !dist.available) {
    whoPaysUnavailableReason =
      WHO_PAYS_REASONS[dist.reason ?? ""] ?? "No distribution table for this policy.";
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

/** One-sentence caveat for the who-pays share, restating WhoPays.tsx and takeaway.ts. */
export function whoPaysCaveat(engine: "microsim" | "synthetic"): string {
  if (engine === "microsim") {
    return "This share is of the first-year static tax change from a separate return-level microsimulation with no behavioral response, not of the ten-year deficit figure.";
  }
  return "This share is of the first-year static tax change using an approximate bracket method with no behavioral response, not of the ten-year deficit figure. Read the pattern as directional.";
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

export function labProgressKey(presetId: LabPresetId): string {
  return `fpc-classroom:lab:${presetId}`;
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
