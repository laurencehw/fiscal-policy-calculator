// The shapes in ../site_data. ScoreResult mirrors the API's ScorePolicyResponse,
// whose JSON Schema is site_data/schema/score-result.v1.json; lib/data.test.ts
// checks that every property named here is in that schema.

export type YearlyEffect = {
  year: number;
  revenue_effect: number;
  behavioral_offset: number;
  dynamic_feedback: number;
  /** Conventional deficit effect, billions; positive increases the deficit. */
  final_effect: number;
  /** What a change in interest rates costs on the debt that is there anyway. */
  interest_on_existing_debt: number | null;
  debt_service: number | null;
  dynamic_effect: number | null;
};

/** Where the share of a proposal's money that is spent comes from (fiscal_model/household_response.py). */
export type MoneyKind =
  | "households"
  | "top_third"
  | "middle_third"
  | "broad"
  | "benefits"
  | "premiums"
  | "providers"
  | "purchases"
  | "staff_and_top_third"
  | "tariffs";

/** Where the change in work comes from. */
export type WorkKind = "households" | "law_of_2017" | "tariffs" | "not_counted";

/** What the view with economic feedback takes for spending and for work. */
export type DynamicAssumptions = {
  whose_money: MoneyKind;
  share_spent: number | null;
  work_from: WorkKind;
  /** Change in hours worked in the last of the ten years, in percent. Null for a tariff. */
  hours_pct: number | null;
};

export type Credibility = {
  category: string;
  evidence_type: string;
  class_label: string | null;
  n_tier1_rows: number;
  mean_abs_pct_error: number | null;
  max_abs_pct_error: number | null;
  uncertainty_low: number | null;
  uncertainty_high: number | null;
  outer_low: number | null;
  outer_high: number | null;
  no_band_reason: string;
  own_row_policy_id?: string | null;
  own_row_tier: string | null;
  own_row_tier_label: string | null;
  own_row_abs_pct_error: number | null;
  own_row_official_billions: number | null;
  own_row_caption: string;
  /** The model's figure in the check behind the row; absent in exports before Nov 2026. */
  own_row_model_billions?: number | null;
  /** The window the published figure covers, as transcribed; absent in exports before U1b. */
  own_row_window?: string | null;
  /** The window that check ran the model on, which can differ from the published one (lib/comparisonYears.ts); absent in exports before 23 Dec 2026. */
  own_row_scored_window?: string | null;
  /** The CBO projection the check's run starts from, "February 2026"; absent in older exports. */
  own_row_scored_baseline?: string | null;
  /** How the policy behind the published figure differs from this one, in the record's own words; null where they are the same policy, absent in exports before 27 Dec 2026. */
  own_row_scope_differs?: string | null;
  /** Why no published score checks this policy, in one sentence. Null where one does; absent in exports before 24 Dec 2026. */
  no_score_reason?: string | null;
  /** The nearest published figures for a policy with no score of its own. None of them scores this policy. */
  closest_published?: ClosestFigure[];
  /**
   * Both ends of the published figure, smaller effect first, where the source prints a range and no
   * single figure. own_row_official_billions is then the end the check compares with.
   */
  own_row_range_billions?: [number, number] | null;
  limitations: string[];
  caption: string;
  /** True when the policy's class passes the band gate (3+ distinct designs of the same sign, in tested range). */
  band_eligible?: boolean;
  /** Machine-readable reason when no class band is shown. */
  no_band_reason_code?: "no_class_rows" | "untested_sign" | "step_size_out_of_range" | "too_few_designs" | null;
  /** Class slug when a band is withheld for a classified policy. */
  withheld_class?: string | null;
  withheld_class_label?: string | null;
  withheld_class_rows?: number;
  withheld_class_designs?: number;
};

/** One published figure near a policy with no published score on file, with what it measures. */
export type ClosestFigure = { source: string; url: string; text: string };

export type ScoreResult = {
  policy_name: string;
  policy_description: string;
  baseline_vintage: string;
  budget_window: string;
  /** Conventional ten-year deficit effect, billions; positive increases the deficit. */
  ten_year_deficit_impact: number;
  static_revenue_effect: number;
  behavioral_offset: number;
  gdp_effect: number | null;
  revenue_feedback: number | null;
  interest_on_existing_debt: number | null;
  debt_service: number | null;
  dynamic_adjusted_impact: number | null;
  dynamic_model: string | null;
  dynamic_assumptions: DynamicAssumptions | null;
  year_by_year: YearlyEffect[];
  credibility: Credibility | null;
  error_message: string | null;
};

export type DerivationModule =
  | "individual_income"
  | "capital_gains"
  | "corporate"
  | "buyback_tax"
  | "carbon_tax"
  | "tariffs"
  | "payroll"
  | "other";

export type DerivationTotals = {
  static_revenue: number;
  behavioral_offset: number;
  outlays: number | null;
  conventional_deficit: number;
  revenue_feedback: number | null;
  interest_on_existing_debt: number | null;
  debt_service: number | null;
  dynamic_deficit: number | null;
};

export type DerivationYear = DerivationTotals & {
  year: number;
};

export type RateBase = {
  year: number;
  threshold: number | null;
  returns_millions: number;
  income_billions: number;
  points: number;
  amount_billions: number;
};

export type DerivationBehavior =
  | {
      kind: "eti_rate_change";
      elasticity: number;
      elasticity_param: string;
      weight: number;
      weight_param: string | null;
      share: number;
    }
  /** The two parts of a tariff's behavioral offset. They add up to it, with its sign. */
  | { kind: "tariff"; lost_to_response: number; lost_in_other_taxes: number }
  /** A surtax: gains and other income each lose something, and sales in the year before give some back. */
  | {
      kind: "surtax";
      lost_on_gains: number;
      lost_on_other_income: number;
      from_early_sales: number;
    }
  /** A tax on stock buybacks: two parts take something off, and the third gives some back. */
  | {
      kind: "buybacks";
      lost_to_fewer_buybacks: number;
      lost_in_other_taxes: number;
      from_dividends: number;
    }
  /** The two parts of a carbon tax's behavioral offset. They add up to it, with its sign. */
  | { kind: "carbon"; lost_to_less_co2: number; lost_in_other_taxes: number }
  /** An end to the deduction for mortgage interest: one share of the static amount is lost every year. */
  | { kind: "mortgage_paid_down"; share: number };

/** Step-by-step arithmetic derivation block written by fiscal_model/derivation.py. */
export type Derivation = {
  schema: string;
  module: DerivationModule;
  years: DerivationYear[];
  totals: DerivationTotals;
  checks: {
    conventional_identity: boolean;
    dynamic_identity: boolean;
  };
  /**
   * The tax years behind the static total, for a score that is worked out by tax year:
   * `total` is the change before anyone responds, `minimum_tax` what the alternative
   * minimum tax takes back of it, and `after_window` what arrives after the last fiscal
   * year. `total` less the other two is the static total. Not in exports before 27 Dec 2026.
   */
  tax_years?: { total: number; minimum_tax: number; after_window: number } | null;
  /**
   * What a change of the ordinary income tax rates falls on in its first tax year, before the
   * minimum tax: the returns with income above the threshold, that income, and the amount the
   * points come to. `threshold` is in that year's dollars, and null when it differs by filing
   * status. Not in exports before 28 Dec 2026.
   */
  base?: RateBase | null;
  behavior: DerivationBehavior | null;
  parameters: string[];
};

export type PresetFile = { id: string; conventional: ScoreResult; dynamic: ScoreResult; derivation?: Derivation };

/** A preset's curated legal status (fiscal_model/policy_status.py). */
export type LawStatus = {
  status: "proposed" | "enacted" | "superseded" | "partially" | "in_effect" | "struck_down" | "hypothetical";
  label: string;
  note: string;
  /** The score is measured against law before P.L. 119-21, not the current baseline. */
  pre_2025_law: boolean;
  /**
   * What the score is a change from, when the status names it: "the tariffs in place in
   * 2024" for an archived tariff, since the CBO baseline already counts the tariffs imposed
   * later, and the law before the 2022 act for the IRS funding. Null on every other score.
   */
  scored_against?: string | null;
  /**
   * What today's law is for this score where the CBO baseline still counts something older:
   * "the tariffs in force in December 2026". The score is on current law, so it counts in a
   * package like any other. Null on every page but the live tariffs, and before 27 Dec 2026.
   */
  starts_from?: string | null;
  as_of: string;
  /** For a pre-2025-law score: what the preset scores on the current-law baseline (fiscal_model/current_law_view.py). */
  current_law?: CurrentLaw | null;
};

/**
 * One pre-2025-law preset on the current-law baseline. "already_law" is $0;
 * "same_as" is another preset's stored score; "not_computed" has no figure, and
 * `already_ended_billions` is set when part of the proposal is already law.
 * `second_source` is there only when the reason quotes a second document.
 */
export type CurrentLaw = {
  kind: "already_law" | "same_as" | "not_computed";
  billions: number | null;
  same_as: string | null;
  already_ended_billions: number | null;
  reason: string;
  source: string;
  url: string;
  second_source?: string;
  second_url?: string;
};

export type PresetInfo = {
  id: string;
  name: string;
  display_name?: string;
  description: string;
  cbo_score: number | null;
  cbo_source: string | null;
  cbo_date: string | null;
  /** False when no document prints cbo_score for this policy. The figure is then only a reference on file. */
  cbo_published: boolean;
  /** Both ends, smaller effect first, where the source prints a range and no single figure. cbo_score is then one end. */
  cbo_range?: [number, number] | null;
  status?: LawStatus | null;
};

export type BuildRow = {
  build_id: string;
  label: string;
  score: number;
  area: string;
  source: string;
  source_date: string;
  /** The page or document that prints the figure. Older exports lack it. */
  source_url?: string;
  exclusive_groups: string[];
  subsumes: string[];
  illustrative: boolean;
  /**
   * False when no published estimate prints score for this policy. Since 24 Dec 2026 such a row
   * carries the calculator's own score; older exports hold a reference figure there, or lack the field.
   */
  cbo_published?: boolean;
  /** Both ends, smaller effect first, where the source prints a range and no single figure. score is then the smaller end. */
  cbo_range?: [number, number] | null;
  status?: LawStatus | null;
};

export type ValuesPick = { policy_id: string; label: string; score: number; why: string; tags: Record<string, string> };

export type ValuesArchetype = {
  id: string;
  name: string;
  one_line: string;
  chips: string[];
  target_pct_gdp: number;
  /** What the philosophy rules out, as phrases that follow "Off limits:". */
  off_limits: string[];
  /** The largest option those commitments ruled out, as a sentence. */
  off_the_table: string;
  gap_billions: number;
  total_billions: number;
  picks: ValuesPick[];
};

export type Manifest = {
  schema_version: number;
  baseline_vintages: string[];
  budget_windows: string[];
  presets: number;
  build_catalog_rows: number;
  scorecard_entries: number;
  tracker_bills: number;
  tracker_last_update: string | null;
  values_archetypes: number;
  social_security_options: number;
  parameters?: number;
  errata?: number;
  sign_convention: string;
  /** The day the scored figures last changed; share links carry it as v=. */
  scores_date?: string;
  scores_fingerprint?: string;
  source_commit?: string | null;
};

/** One CBO cost estimate, in millions of dollars over first_year to last_year. */
export type TrackerEstimate = {
  published: string;
  version: string;
  first_year: number;
  last_year: number;
  /** Null where CBO's document prints only the effect on the deficit. */
  direct_spending_millions: number | null;
  revenues_millions: number | null;
  /** Positive raises the deficit. */
  deficit_millions: number;
  later_appropriations_millions: number | null;
  url: string;
  document_url: string;
  read_on: string;
};

export type TrackerRow = {
  id: string;
  type: string;
  number: string;
  name: string;
  /** Null until the nightly job has read the bill's record on congress.gov. */
  status: string | null;
  /** The status a lapsed bill had when its Congress ended. */
  reached: string | null;
  law: string | null;
  latest_action: string | null;
  latest_action_date: string | null;
  /** The day the bill's record was last read. */
  read_on: string | null;
  url: string;
  estimate: TrackerEstimate;
  /** A CBO estimate published since I last looked at CBO's page for this bill. */
  newer_estimate: { published: string; url: string } | null;
  /** What has happened to the bill since CBO wrote, and where that was read. */
  note: string | null;
  note_url: string | null;
};

export type TrackerCongress = { number: number; ends: string; over: boolean };

export type TrackerIndex = {
  listed: number;
  /** The newest day on which a bill's record was read. */
  last_read: string | null;
  congresses: TrackerCongress[];
  sign_convention: string;
  rows: TrackerRow[];
};

/** One tier's error summary in the generated evidence report. */
export type EvidenceSummary = {
  n: number;
  mean_abs_error: number;
  median_abs_error: number;
  within_15pct: number;
  within_25pct?: number;
  error_mass?: number;
};

/** One pre-registered policy class in the generated evidence report. */
export type ClassEvidenceSummary = EvidenceSummary & {
  label: string;
  distinct_designs?: number;
  designs_deficit_reducing?: number;
  designs_deficit_increasing?: number;
  band_shown_for?: ("deficit_reducing" | "deficit_increasing")[];
};

/** One pre-registered prediction beside the published score it is checked against. */
export type OutOfSampleRow = {
  policy_id: string;
  class: string;
  model: number;
  published: number;
  error: number;
};

/** One cell of a tier slice in site_data/validation/evidence.json. */
export type EvidenceSliceCell = {
  key: string;
  label: string;
  n: number;
  designs: number;
  mean_abs_error: number | null;
  design_weighted_mean_abs_error: number | null;
  median_abs_error: number | null;
  worst_abs_error: number | null;
  worst_policy_id: string | null;
  within_15pct: number;
};

/** One tier's slices by direction, ten-year size and publisher. */
export type EvidenceTierSlices = {
  n: number;
  n_unsigned: number;
  by_direction: EvidenceSliceCell[];
  by_size: EvidenceSliceCell[];
  by_source: EvidenceSliceCell[];
};

/** Top-level `slices` block on Evidence (absent in older exports). */
export type EvidenceSlices = {
  note: string;
  size_basis: string;
  tiers: {
    out_of_sample: EvidenceTierSlices;
    reconstruction: EvidenceTierSlices;
  };
};

/** One published table of who pays beside the calculator's own split of the same change of law. */
export type DistributionTest = {
  policy_id: string;
  policy_name: string;
  source: string;
  source_document: string;
  source_url: string;
  analysis_year: number;
  /** In points of the whole change: the average over the groups, and the widest one. A plus gives a group too much. */
  average_gap_pp: number;
  largest_gap_group: string;
  largest_gap_pp: number;
  in_another_group_pct: number;
  groups: { group: string; published_pct: number; calculated_pct: number }[];
};

/** site_data/validation/evidence.json: the validation figures every page quotes. */
export type Evidence = {
  out_of_sample: EvidenceSummary & {
    /** The pooled tier with the corporate rows scored before the credit factor calibrated to TF and PWBM. */
    without_corporate_credit_factor?: EvidenceSummary;
    corporate_credit_factor?: number;
    /** Reform designs behind the rows: one CBO option across editions, or at 1 and 2 points, counts once. */
    distinct_designs?: number;
    /** The tier with one weight per reform design; `n` is the number of designs. */
    by_design?: EvidenceSummary;
    /** Rows that are tax cuts. */
    tax_cuts?: number;
  };
  out_of_sample_classes: Record<string, ClassEvidenceSummary>;
  /** One point per pre-registered row: signed model and published ten-year totals, $B. */
  out_of_sample_rows: OutOfSampleRow[];
  calibrated: {
    /** Rows whose amount was set from an existing figure for the policy, one still in use or an older one. */
    fitted: EvidenceSummary;
    reconstruction: EvidenceSummary;
    reconstruction_retired_held_in_place: EvidenceSummary;
    retired_targets: { n: number; policy_ids: string[] };
    /** Rows in `fitted` whose figure is a sum of published amounts, with no constant chosen. */
    carried_from_published?: number;
    /** Rows that left `reconstruction` because their amount is published, or had been set from an existing figure. */
    no_longer_tested_ids?: string[];
    /** `reconstruction` with those rows put back at the gap they last had. */
    reconstruction_carried_put_back?: EvidenceSummary;
    /** The two groups over the rows whose comparison figure a document prints. Absent in exports before 24 Dec 2026. */
    fitted_published_targets?: EvidenceSummary;
    reconstruction_published_targets?: EvidenceSummary;
    /** Rows of `reconstruction` more than 100% off, and that group without them. Absent in exports before 28 Dec 2026. */
    reconstruction_over_100pct?: {
      rows: { policy_id: string; abs_percent_error: number }[];
      without_them: EvidenceSummary;
    };
    /** The rows those two leave out: nobody published the figure they are compared with. */
    unpublished_target_ids?: { fitted: string[]; reconstruction: string[] };
  };
  leave_one_out: EvidenceSummary & {
    not_cross_validatable: number;
    /** The rows that still have a tuned amount to take away. Absent in exports before 25 Dec 2026. */
    held_out_n?: number;
    held_out_mean_abs_error?: number;
  };
  /** The "Who pays" calculation beside published tables. Absent in older exports. */
  distribution_tests?: DistributionTest[];
  slices?: EvidenceSlices;
  data_vintages: {
    cbo_baseline_vintage: string;
    irs_soi_tax_years: number[];
    irs_soi_latest_tax_year: number;
    microdata_calibration_year: number;
    microdata_returns_coverage_pct: number;
    microdata_agi_coverage_pct: number;
  };
};

/** One row of site_data/validation/scorecard.json. */
export type ScorecardEntry = {
  category: string;
  policy_id: string;
  policy_name: string;
  official_10yr_billions: number;
  official_source: string;
  benchmark_url: string | null;
  benchmark_date: string | null;
  model_10yr_billions: number;
  abs_percent_difference: number;
  calibrated_to_target: boolean;
  /** True where the figure is a sum of published amounts, so the row tests nothing. */
  carried_from_published?: boolean;
  target_retired: boolean;
  holdout_status: string;
  published_range_low_billions: number | null;
  published_range_high_billions: number | null;
  within_published_range: boolean | null;
  /** Provenance of the target: line_item, secondhand, model_estimate, ... */
  provenance?: string;
  /** False when no document prints official_10yr_billions for this policy. Absent in exports before 24 Dec 2026. */
  target_is_published?: boolean;
  /** The window the published figure covers, where a record states one. */
  budget_window?: string | null;
  /** The window the calculator was run on for this row; absent in exports before 23 Dec 2026. */
  scored_window?: string | null;
  /** The CBO projection the calculator's run starts from, "February 2026". */
  scored_baseline?: string | null;
  /** What the record says about the published figure and the terms it was scored on. */
  notes?: string | null;
  /** How the policy behind the published figure differs from the one scored, or ""; absent in exports before 27 Dec 2026. */
  scope_differs?: string;
  /** What a small gap hides, where larger ones of both signs cancel in it, or ""; absent in exports before 28 Dec 2026. */
  offsetting_gaps?: string;
};

/** site_data/validation/sealed.json: the sealed battery, never pooled with the 44 rows. */
export type SealedRow = {
  case_id: string;
  name: string;
  published_10yr_billions: number;
  source: string;
  source_url: string | null;
  window?: string;
  scoring_enabled?: boolean;
  direction?: string;
  model_10yr_billions?: number;
  abs_percent_error?: number;
  direction_match?: boolean;
  reason?: string;
};

export type SealedBattery = {
  summary: { lock_date: string; entered: number; scored: number; tax_cuts_entered: number; mean_abs_error: number | null };
  rows: SealedRow[];
  retired: SealedRow[];
};

/** One cause of a benchmark gap in site_data/validation/miss_explanations.json. */
export type MissCause = {
  code: string;
  label: string;
  /** Plain-language kind: calculator_limit, scoring_rules, economics or withdrawn. */
  gap_kind: string;
  summary: string;
  share_note: string | null;
};

/** One row's owner-approved miss explanation in site_data/validation/miss_explanations.json. */
export type MissExplanationRow = {
  tier: string;
  approved_at: string;
  causes: MissCause[];
  /** Distinct gap kinds of the causes, in gap_kind_labels order. */
  gap_kinds: string[];
};

/** site_data/validation/miss_explanations.json: owner-approved benchmark miss explanations. */
export type MissExplanations = {
  schema_version: number;
  cause_labels: Record<string, string>;
  gap_kind_labels: Record<string, string>;
  gap_kind_definitions: Record<string, string>;
  rows: Record<string, MissExplanationRow>;
};

/** site_data/views/<id>.json: who pays and economic effects for one preset. */
export type DistGroup = {
  name: string;
  floor: number;
  ceiling: number | null;
  returns_millions: number;
  avg_tax_change: number;
  /** Null, like the two tax rates below, when the table does not have it. */
  pct_of_income: number | null;
  share_of_total: number;
  /** Null when the method has no count of who pays more (counts_measured false). */
  pct_with_increase: number | null;
  pct_with_decrease: number | null;
  baseline_etr: number | null;
  new_etr: number | null;
};

export type DistGrouping = {
  /**
   * "published" is another organization's table, which the calculator only scales to the score.
   * "score" is a score that adds up families, so the table is the score itself.
   */
  engine: "microsim" | "synthetic" | "published" | "score";
  unit: string;
  /** The year of the score that the table describes: a tax year when `tax_year` is true, else a fiscal year. */
  year: number;
  /** True when the score is worked out by tax year, whose money arrives over two fiscal years. */
  tax_year?: boolean;
  /** Why that year. "first_full_year" when earlier ones catch part of the change; "phasing_in" when it is still growing. */
  year_basis?: "first_year" | "first_full_year" | "phasing_in" | null;
  /** The year of the incomes that groups are cut on, and of the dollars their cutoffs are in. */
  income_year?: number;
  /** True when one factor puts every group on the score's own effect in `year`, before any behavioral response. */
  scaled_to_score?: boolean;
  /** The method's total before scaling; null when it has none apart from the score's. */
  own_total_billions?: number | null;
  total_tax_change_billions: number;
  pct_with_increase: number | null;
  pct_with_decrease: number | null;
  /** True when quintiles/deciles hold equal counts of units. Older exports lack it. */
  equal_count?: boolean;
  /** False when the method cannot say how many returns pay more or less. */
  counts_measured?: boolean;
  /** A published table only: how its groups, incomes and averages are defined. */
  reading?: string;
  groups: DistGroup[];
};

/** The document a published table comes from. */
export type DistSource = { publisher: string; title: string; table: string; date: string; url: string };

export type Distribution = {
  available: boolean;
  reason: "not_a_tax_policy" | "not_representable" | "no_published_split" | null;
  /** What a reader needs to know about this table: the two laws compared, or who is assumed to bear the tax. */
  notes?: string[];
  /** Set when the split, or the note in its place, comes from published tables. */
  sources?: DistSource[];
  /** A published table has only the groups its source prints. */
  groupings: Partial<Record<"quintile" | "decile" | "jct_dollar", DistGrouping>>;
};

export type Economic =
  | { available: false }
  | {
      available: true;
      model: string;
      conventional_billions: number;
      revenue_feedback_billions: number;
      interest_on_existing_debt_billions: number;
      debt_service_billions: number;
      dynamic_total_billions: number;
      gdp_percent_years: number;
      years: number[];
      gdp_level_pct: number[];
      /** The three parts of the change in GDP, and jobs and rates. Null on a tariff page: CBO's estimate has no number. */
      gdp_from_demand_pct: (number | null)[];
      gdp_from_work_pct: (number | null)[];
      gdp_from_capital_pct: (number | null)[];
      employment_millions: (number | null)[];
      unemployment_rate_ppts: (number | null)[];
      long_rate_ppts: (number | null)[];
      revenue_feedback_by_year: number[];
      interest_on_existing_debt_by_year: number[];
      debt_service_by_year: number[];
      assumptions: DynamicAssumptions | null;
    };

export type ModelRun = {
  model: string;
  ten_year_billions: number;
  annual_billions: number[];
  methodology: string;
  confidence: string | null;
  notes: string[];
};

export type ModelsView = {
  results: ModelRun[];
  skipped: { model: string; kind: string; reason: string }[];
  blockers: string[];
  warnings: string[];
};

export type Views = { distribution: Distribution; economic: Economic; models: ModelsView };

/** One tariff's or one country's part of a tariff score, with the score's own sign. */
export type TariffPart = { name: string; ten_year: number };

/** A live tariff score split two ways. `by_tariff` is empty when the proposal is one tariff. */
export type TariffSplit = { by_tariff: TariffPart[]; by_country: TariffPart[] };

/**
 * A whole bill's or law's score by part. `published` has one amount for each of `sources`, in the
 * same order. `same_years` has the calculator's own amount on a source's years where those differ
 * from the page's, and null where they agree. `whole` says what the parts add up to, as in "bill".
 */
export type BillPartsView = {
  whole: string;
  years: string;
  rows: { name: string; ten_year: number; published: number[]; same_years: (number | null)[] }[];
  sources: { name: string; date: string; years: string; starts: number | null; url: string }[];
  note: string;
};

export type ResultViews = Views & { id: string; tariffs?: TariffSplit; parts?: BillPartsView };

/** site_data/states.json: the ten modelled states. */
export type StateProfile = {
  code: string;
  name: string;
  has_income_tax: boolean;
  flat_rate: number | null;
  top_rate: number;
  std_ded_single: number;
  /** Share of all returns with a deduction for state and local taxes, 2022 (IRS). */
  salt_deduction_share_2022: number;
  /** What each of those returns had paid on average, before the limit. */
  salt_paid_per_deduction_2022: number;
  median_household_income: number;
  notes: string;
  rate_curve: { agi: number; federal_rate: number; state_rate: number; combined_rate: number }[];
  /** Removing the cap against current law in `year`. */
  salt_cap_lift: SaltCapLift;
  /** Removing the cap once it has returned to $10,000 (2030), at the same incomes. */
  salt_cap_lift_reverted: SaltCapLift;
};

export type SaltCapLift = {
  affected_filers_millions: number;
  avg_deduction_change: number;
  federal_revenue_change_billions: number;
};

export type StatesData = {
  year: number;
  /** Current-law SALT limitation in `year`, before the phasedown. */
  salt_cap_baseline: number;
  /** Income above which the limitation phases down; null once it is flat. */
  salt_cap_phasedown_threshold: number | null;
  salt_cap_reversion_year: number;
  salt_cap_reverted: number;
  states: StateProfile[];
};

export type OlgCohort = {
  age: number;
  baseline: number;
  reform: number;
  change: number;
  baseline_pct?: number;
  reform_pct?: number;
  change_pct?: number;
};

export type OlgResult = {
  baseline_rates: { capital_tax_rate: number; payroll_tax_rate: number; replacement_rate: number };
  rates: { capital_tax_rate: number; payroll_tax_rate: number; replacement_rate: number };
  changed: boolean;
  /** False when the settings have no long run; nothing below is then sent. */
  converged?: boolean;
  solver_status?: string;
  confidence_label?: string;
  long_run?: {
    gdp_pct: number;
    capital_pct: number;
    wage_pct: number;
    interest_rate_ppts: number;
    capital_output_baseline: number;
    capital_output_reform: number;
    /** The general tax on wages and the payroll tax together, as fractions. */
    wage_tax_rate_baseline?: number;
    wage_tax_rate_reform?: number;
  };
  year_30_gdp_pct?: number;
  years?: number[];
  gdp_path_pct?: (number | null)[];
  path_settles?: boolean;
  path_end_gdp_pct?: number | null;
  capital_path_pct?: (number | null)[];
  interest_path_ppts?: (number | null)[];
  /** How people see the years ahead: "perfect_foresight". */
  expectations?: string;
  path_converged?: boolean;
  /** Consumption-equivalent welfare change over the rest of each generation's life, by year of birth. */
  welfare_by_birth_year?: { born: number; pct: number }[] | null;
  accounts?: {
    newborn_burden_change: number;
    weighted_burden_change: number;
    generational_imbalance: number;
    newborn_burden_change_pct?: number | null;
    weighted_burden_change_pct?: number | null;
    shift_to_young_pct?: number | null;
    by_age: OlgCohort[];
  } | null;
};

export type ParameterModule =
  | "individual_income"
  | "receipts_timing"
  | "household_file"
  | "capital_gains"
  | "corporate"
  | "buyback_tax"
  | "carbon_tax"
  | "tariffs"
  | "demand_feedback"
  | "work_feedback"
  | "rates_feedback"
  | "budget_feedback"
  | "supply_feedback";

export type ParameterUnit = "elasticity" | "multiplier" | "share" | "rate" | "ratio" | "years" | "formula";

export type ParameterProvenance = "literature" | "agency" | "calibrated" | "assumption";

/** One entry of site_data/parameters.json (fiscal_model/parameter_registry.py). */
export type Parameter = {
  id: string;
  name: string;
  module: ParameterModule;
  value: number | null;
  unit: ParameterUnit;
  display: string;
  provenance: ParameterProvenance;
  source: string;
  notes: string;
  source_file: string;
  source_symbol: string;
  in_methods_table: boolean;
};

export type ParametersFile = {
  schema: string;
  parameters: Parameter[];
};

export type ErrataSeverity = "substantive" | "methodological" | "provenance" | "editorial";

export type ErrataReportedBy = "outside reader" | "outside review" | "self-audit";

export type ErrataSupport = {
  path: string;
  quote: string;
};

/** One entry of site_data/errata.json (fiscal_model/errata.py). */
export type ErrataEntry = {
  id: string;
  date_logged: string;
  severity: ErrataSeverity;
  affected_surfaces: string[];
  affected_presets: string[];
  snapshot_before: string | null;
  snapshot_after: string | null;
  summary: string;
  reported_by: ErrataReportedBy;
  reference: string | null;
  support: ErrataSupport;
};

export type ErrataFile = {
  schema: string;
  entries: ErrataEntry[];
};

/** One entry of site_data/glossary.json (fiscal_model/glossary.py). */
export type GlossaryEntry = {
  id: string;
  term: string;
  group: string;
  short_def: string;
  plain_explanation: string | null;
  parameter_ids: string[];
  related: string[];
  drawn_from: string[];
};

export type GlossaryFile = {
  schema: string;
  groups: string[];
  entries: GlossaryEntry[];
};

export type MethodEquation = {
  text: string;
  where: string;
  source_symbol: string;
};

export type MethodModuleParameter = {
  id: string;
  name: string;
  display: string;
  source: string;
};

export type MethodModuleValidation = {
  key: string;
  label: string;
  n: number;
  mean_abs_error: number;
  within_15pct: number;
};

/** One entry of site_data/methods-modules.json (fiscal_model/methods_manifest.py). */
export type MethodModule = {
  id: string;
  title: string;
  summary: string;
  equations: MethodEquation[];
  source_file: string;
  parameter_modules: ParameterModule[];
  validation_classes: string[];
  worked_example: string;
  shortcuts: string[];
  drawn_from: string[];
  parameters: MethodModuleParameter[];
  validation: MethodModuleValidation[];
};

export type MethodsModulesFile = {
  schema: string;
  modules: MethodModule[];
};

export type DivergenceReasonCode =
  | "window"
  | "baseline_vintage"
  | "law_vintage"
  | "scope_bundling"
  | "behavioral_parameter"
  | "dynamic_channel"
  | "unit_convention";

export type DivergenceReason = {
  code: DivergenceReasonCode;
  summary: string;
  detail: string | null;
};

/** One published estimate from an outside organization (site_data/estimates.json). */
export type PublishedEstimate = {
  estimate_id: string;
  estimator: string;
  estimator_label: string;
  publisher_label: string | null;
  variant_label?: string | null;
  document_title: string;
  published_date: string | null;
  window: {
    label: string;
    /** Both years are null when the document does not name them. */
    start_year: number | null;
    end_year: number | null;
    fiscal_years: boolean | null;
  };
  baseline_vintage: string | null;
  law_vintage: "pre_pl119_21" | "current_law_pl119_21" | "extended_tcja_pre_2025" | "earlier_law";
  scoring_basis: "static" | "conventional" | "dynamic" | "dynamic_with_interest";
  deficit_effect_billions: number | null;
  deficit_range_billions: { low: number; high: number } | null;
  signed_convention: "positive_increases_deficit";
  includes_debt_service: boolean | null;
  policy_step: { metric: string; from: number; to: number } | null;
  scope: string | null;
  scope_notes: string | null;
  is_scorecard_target: boolean;
  divergence_reasons: DivergenceReason[];
  provenance: {
    url: string | null;
    archive_url: string | null;
    page_or_table: string | null;
    verbatim_figure_text: string | null;
    verification_status:
      | "verified_primary"
      | "verified_secondary"
      | "carried_over"
      | "pending_check"
      | "superseded"
      | "withdrawn";
    verified_at: string | null;
    verified_by: string | null;
    carried_from: { file: string; match: Record<string, unknown> } | null;
    repository_verified: string | null;
    supersedes: string | null;
  };
};

export type PresetEstimates = {
  estimates: PublishedEstimate[];
  calibration?: { estimators: string[]; estimate_ids?: string[]; note: string };
};

export type EstimatesFile = {
  schema_version: number;
  sign_convention: string;
  units: string;
  exported_statuses: string[];
  reason_codes: { code: string; label: string }[];
  presets: Record<string, PresetEstimates>;
};

/** Summary of one reading of the CBO 2027 repeat designs. */
export type Cbo2027Summary = {
  entered: number;
  scored: number;
  mean_abs_error: number;
  median_abs_error: number;
  within_15: number;
  within_25: number;
  outside_class_band: number;
};

/** One row of site_data/validation/cbo2027_blind.json. Positive percent_difference: the calculator is low. */
export type Cbo2027Row = {
  case_id: string;
  label: string;
  group: "repeat" | "new";
  source: string;
  source_url: string | null;
  published_10yr_billions: number;
  model_10yr_billions: number;
  percent_difference: number;
  corrected_model_10yr_billions: number | null;
  corrected_percent_difference: number | null;
  retired_from_blind: [string, string] | null;
  /** The repository file that records the study which retired the row; null while the row is blind. */
  study_record: string | null;
  gap_note: string | null;
};

/** site_data/validation/cbo2027_blind.json: the frozen December 2026 blind result and its approved copy. */
export type Cbo2027Blind = {
  volume: string;
  released: string;
  scored_on: string;
  engine_pin: string;
  options_in_volume: number;
  options_with_a_row: number;
  repeat_designs: Cbo2027Summary;
  repeat_designs_corrected: Cbo2027Summary;
  card: { question: string; paragraphs: string[] };
  surtax_rows: { case_id: string; threshold: string }[];
  surtax_note: string;
  caveats: string[];
  rows: Cbo2027Row[];
};

export type CrossCheckModel = "tax_simulator" | "tax_calculator";

/** One of the options CRS ran. Billions of dollars over ten years, and plus adds to the deficit. */
export type CrossCheckOption = {
  number: number;
  label: string;
  /** Whether the report's figures were read before the method was fixed. */
  read_before: boolean;
  /** Why the calculator can't score it, or null when it does. */
  left_out: string | null;
  /** The calculator's figures on each model's own years. */
  calculator: Record<CrossCheckModel, { before_response: number; after_response: number }> | null;
  models: Record<
    CrossCheckModel,
    {
      ten_year_billions: number;
      /** Which of the calculator's figures stands beside this model. */
      faces: "before_response" | "after_response" | null;
      /** The calculator's figure over the model's, less one. */
      gap_pct: number | null;
    }
  >;
  models_apart_pct: number;
};

/** One of CBO's own estimates of what a law does to the economy, and what the calculator's steps give for it. */
export type FeedbackCheck = {
  id: string;
  law: string;
  years: string;
  document: string;
  url: string;
  goes_in: string;
  lines: { what: string; unit: "$B" | "%" | "points"; cbo: number; here: number }[];
};

/** site_data/validation/feedback_checks.json: economic feedback beside CBO's estimates. Not a kind of check. */
export type FeedbackChecks = { laws: FeedbackCheck[]; work: FeedbackCheck; rates: FeedbackCheck };

/** One credit in one year, in billions of dollars: what the IRS paid and what the household file gives. */
export type HouseholdCheck = {
  id: string;
  credit: string;
  year: number;
  /** How the rows split the credit: "by income". */
  groups: string;
  document: string;
  url: string;
  rows: { group: string; irs: number; here: number }[];
  irs: number;
  here: number;
  /** The part of `here` that goes to families that file no return. */
  to_families_that_file_nothing: number;
};

/** site_data/validation/household_checks.json: credits the IRS paid to families beside the household file. Not a kind of check. */
export type HouseholdChecks = { checks: HouseholdCheck[] };

/** site_data/validation/cross_check.json: the calculator beside two open-source models. Not a kind of check. */
export type CrossCheck = {
  report: { number: string; title: string; publisher: string; date: string; url: string };
  models: Record<CrossCheckModel, { name: string; owner: string; years: string }>;
  options: CrossCheckOption[];
  /**
   * The Social Security option in parts: the payroll tax alone, on each model's own years, and the
   * share of it that is lost again as taxed pay falls.
   */
  social_security: {
    payroll_tax_billions: Record<CrossCheckModel, { model: number; calculator: number }>;
    lost_pct: Record<CrossCheckModel | "calculator", number>;
  };
};
