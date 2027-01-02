// Reads the nightly export in ../site_data. Server-only: pages call these at
// build time, so the site never waits for the engine to show a preset.
import { createHash } from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import type { PackageJoint } from "./packageJoint";
import type { ClassroomAssignment, ClassroomIndexRow, ClassroomRubricsFile } from "./classroom";
import type { SSData } from "./socialSecurity";
import type { BaselineFile } from "./baseline";
import type { BudgetAnatomyFile } from "./anatomy";
import type { ChangesFile } from "./changes";
import { INDEX_NOTE, orderSnapshots, type Snapshot, type SnapshotIndex, type SnapshotIndexEntry } from "./research";
import { ILLUSTRATIVE_AREA } from "./areas";
import { ARCHIVED_AREA, isArchived } from "./lawStatus";
import type { BuildRow, Cbo2027Blind, CrossCheck, ErrataEntry, ErrataFile, EstimatesFile, Evidence, FeedbackChecks, GlossaryFile, HouseholdChecks, Manifest, MethodsModulesFile, MissExplanations, Parameter, ParametersFile, PresetEstimates, ScorecardEntry, SealedBattery, PresetFile, PresetInfo, ResultViews, ScoreResult, StatesData, TrackerIndex, TrackerRow, ValuesArchetype, YearlyEffect } from "./types";

export const DATA_DIR = path.join(process.cwd(), "..", "site_data");

function read<T>(...parts: string[]): T {
  return JSON.parse(fs.readFileSync(path.join(DATA_DIR, ...parts), "utf8")) as T;
}

/** Every frozen snapshot (scripts/site_snapshots.py), oldest first; none before the first export. */
export function snapshotIndex(): SnapshotIndex {
  const dir = path.join(DATA_DIR, "snapshots");
  const files = fs.existsSync(dir) ? fs.readdirSync(dir).filter((name) => SNAPSHOT_FILE.test(name)) : [];
  const entries: SnapshotIndexEntry[] = files.map((file) => {
    const bytes = fs.readFileSync(path.join(dir, file));
    const data = JSON.parse(bytes.toString("utf8")) as Snapshot;
    return {
      id: data.id,
      schema: data.schema ?? null,
      scores_date: data.scores_date,
      scores_fingerprint: data.scores_fingerprint,
      file,
      sha256: createHash("sha256").update(bytes).digest("hex"),
      bytes: bytes.length,
      presets: data.presets.length,
      build_rows: data.build_catalog.length,
      previous_snapshot_id: data.previous_snapshot_id ?? null,
      previous_sha256: data.previous_sha256 ?? null,
      source_commit: data.source_commit ?? null,
    };
  });
  return { note: INDEX_NOTE, snapshots: orderSnapshots(entries) };
}

const SNAPSHOT_FILE = /^\d{4}-\d{2}-\d{2}-[0-9a-f]{12}\.json$/;

/** One snapshot's file, as text (served byte for byte) and parsed. */
export function snapshotFile(entry: SnapshotIndexEntry): { text: string; data: Snapshot } {
  if (!SNAPSHOT_FILE.test(entry.file)) throw new Error(`bad snapshot file name ${entry.file}`);
  const text = fs.readFileSync(path.join(DATA_DIR, "snapshots", entry.file), "utf8");
  return { text, data: JSON.parse(text) as Snapshot };
}

export function manifest(): Manifest {
  return read<Manifest>("manifest.json");
}

/** What moved between nightly exports. Empty when the file is missing (an export from before U8). */
export function changes(): ChangesFile {
  const file = path.join(DATA_DIR, "changes.json");
  if (!fs.existsSync(file)) return { threshold: 0.005, items: [] };
  return read<ChangesFile>("changes.json");
}

export function presets(): PresetInfo[] {
  return read<{ presets: PresetInfo[] }>("presets", "index.json").presets;
}

export function preset(id: string): PresetFile | null {
  if (!/^[a-z0-9-]+$/.test(id)) return null;
  const file = path.join(DATA_DIR, "presets", `${id}.json`);
  if (!fs.existsSync(file)) return null;
  return read<PresetFile>("presets", `${id}.json`);
}

export function views(id: string): ResultViews | null {
  if (!/^[a-z0-9-]+$/.test(id)) return null;
  const file = path.join(DATA_DIR, "views", `${id}.json`);
  if (!fs.existsSync(file)) return null;
  return read<ResultViews>("views", `${id}.json`);
}

export function classroomIndex(): ClassroomIndexRow[] {
  return read<ClassroomIndexRow[]>("classroom", "index.json");
}

export function classroomAssignment(id: string): ClassroomAssignment | null {
  if (!/^[a-z0-9_]+$/.test(id)) return null;
  const file = path.join(DATA_DIR, "classroom", `${id}.json`);
  if (!fs.existsSync(file)) return null;
  return read<ClassroomAssignment>("classroom", `${id}.json`);
}

/** Open instructor rubrics and discussion questions (site_data/classroom/rubrics.json). */
export function classroomRubrics(): ClassroomRubricsFile {
  return read<ClassroomRubricsFile>("classroom", "rubrics.json");
}

export function statesData(): StatesData {
  return read<StatesData>("states.json");
}

/** The Build catalog, with presets scored against pre-2025 law moved into the archived group. */
export function buildCatalog(): BuildRow[] {
  return read<BuildRow[]>("build-catalog.json").map((row) =>
    isArchived(row.status) ? { ...row, area: ARCHIVED_AREA } : row,
  );
}

/** Every topic in the Build catalog, in its order, including one whose rows are all archived. */
export function catalogAreas(): string[] {
  return [...new Set(read<BuildRow[]>("build-catalog.json").map((row) => row.area))];
}

/** Build's interaction channels and the microsim's measured overlaps (bet 4). */
export function packageJoint(): PackageJoint {
  return read<PackageJoint>("package-joint.json");
}

export function evidence(): Evidence {
  return read<Evidence>("validation", "evidence.json");
}

export function parameters(): Parameter[] {
  return read<ParametersFile>("parameters.json").parameters;
}

/** Permanent corrections and errata record. Empty when the file is absent. */
export function errata(): ErrataEntry[] {
  const file = path.join(DATA_DIR, "errata.json");
  if (!fs.existsSync(file)) return [];
  return read<ErrataFile>("errata.json").entries;
}

/** Single-source glossary of public-finance and budget-scoring terms. */
export function glossary(): GlossaryFile {
  return read<GlossaryFile>("glossary.json");
}

/** Module-by-module methods reference joined with live parameters and validation summaries. */
export function methodsModules(): MethodsModulesFile {
  return read<MethodsModulesFile>("methods-modules.json");
}

/** The sealed battery, or null before the first export that writes it. */
export function sealedBattery(): SealedBattery | null {
  const file = path.join(DATA_DIR, "validation", "sealed.json");
  return fs.existsSync(file) ? read<SealedBattery>("validation", "sealed.json") : null;
}

/** The frozen CBO December 2026 blind result, or null before the first export that writes it. */
export function cbo2027Blind(): Cbo2027Blind | null {
  const file = path.join(DATA_DIR, "validation", "cbo2027_blind.json");
  return fs.existsSync(file) ? read<Cbo2027Blind>("validation", "cbo2027_blind.json") : null;
}

/** The calculator beside two open-source models, or null before the first export that writes it. */
export function crossCheck(): CrossCheck | null {
  const file = path.join(DATA_DIR, "validation", "cross_check.json");
  return fs.existsSync(file) ? read<CrossCheck>("validation", "cross_check.json") : null;
}

/** Economic feedback beside CBO's own estimates of three laws, or null before the first export that writes it. */
export function feedbackChecks(): FeedbackChecks | null {
  const file = path.join(DATA_DIR, "validation", "feedback_checks.json");
  return fs.existsSync(file) ? read<FeedbackChecks>("validation", "feedback_checks.json") : null;
}

/** What the IRS paid to families beside the household file, or null before the first export that writes it. */
export function householdChecks(): HouseholdChecks | null {
  const file = path.join(DATA_DIR, "validation", "household_checks.json");
  return fs.existsSync(file) ? read<HouseholdChecks>("validation", "household_checks.json") : null;
}

/** Owner-approved benchmark miss explanations, or null when the file is missing or malformed. */
export function missExplanations(): MissExplanations | null {
  const file = path.join(DATA_DIR, "validation", "miss_explanations.json");
  if (!fs.existsSync(file)) return null;
  try {
    const parsed = read<unknown>("validation", "miss_explanations.json");
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return null;
    const doc = parsed as Partial<MissExplanations>;
    if (
      typeof doc.schema_version !== "number" ||
      !doc.cause_labels ||
      typeof doc.cause_labels !== "object" ||
      Array.isArray(doc.cause_labels) ||
      !doc.rows ||
      typeof doc.rows !== "object" ||
      Array.isArray(doc.rows)
    ) {
      return null;
    }
    return doc as MissExplanations;
  } catch {
    return null;
  }
}

/** The full published-estimates ledger (site_data/estimates.json), or null when absent. */
export function estimatesFile(): EstimatesFile | null {
  const file = path.join(DATA_DIR, "estimates.json");
  if (!fs.existsSync(file)) return null;
  return read<EstimatesFile>("estimates.json");
}

/** Published estimates from other organizations for one preset, or null when none are on file. */
export function publishedEstimates(id: string): PresetEstimates | null {
  if (!/^[a-z0-9-]+$/.test(id)) return null;
  return estimatesFile()?.presets[id] ?? null;
}

/** Closed list of divergence reason codes exported in site_data/estimates.json, or empty when absent. */
export function estimateReasonCodes(): { code: string; label: string }[] {
  return estimatesFile()?.reason_codes ?? [];
}

export function baseline(): BaselineFile {
  return read<BaselineFile>("baseline.json");
}

/** CBO historical and baseline federal budget levels (site_data/budget-anatomy.json), or null when absent. */
export function budgetAnatomy(): BudgetAnatomyFile | null {
  const file = path.join(DATA_DIR, "budget-anatomy.json");
  if (!fs.existsSync(file)) return null;
  return read<BudgetAnatomyFile>("budget-anatomy.json");
}

export function scorecardEntries(): ScorecardEntry[] {
  return read<{ entries: ScorecardEntry[] }>("validation", "scorecard.json").entries;
}

export type Tier = "out_of_sample" | "fitted" | "reconstruction" | "retired";

/**
 * The tier each benchmark reports in, as the validation scripts split them:
 * pre-registered predictions, calibrated references, unfitted reconstructions, and
 * comparisons that were withdrawn. Never pooled.
 */
export function tierOf(entry: ScorecardEntry): Tier {
  if (entry.holdout_status === "generic_reference") return "out_of_sample";
  if (entry.target_retired) return "retired";
  return entry.calibrated_to_target ? "fitted" : "reconstruction";
}

export function scoreSchema(): { properties: Record<string, unknown>; $defs: Record<string, { properties: Record<string, unknown> }> } {
  return read("schema", `score-result.v${manifest().schema_version}.json`);
}

/**
 * The topic of a preset that Build does not list (no published score to sum), so that
 * Explore files it beside its neighbours instead of under "Other".
 */
export const AREA_WITHOUT_BUILD_ROW: Record<string, string> = {
  "salt-cap-40k-permanent": "Tax expenditures",
  "millionaire-surtax-5pp": "Individual rates",
  "middle-class-rate-cut-2pp": "Individual rates",
  "across-the-board-rate-cut-5pp": "Individual rates",
  "ultra-millionaire-surtax-3pp": "Individual rates",
  "top-rate-45": "Individual rates",
  "medicare-surcharge-2pp": "Individual rates",
  "bonus-depreciation-repeal": "Corporate",
  "ss-payroll-rate-13-4": "Payroll / Social Security",
  "ss-retirement-age-68": "Payroll / Social Security",
  "irs-enforcement-high-income": "IRS enforcement",
  "drug-reform-comprehensive": ILLUSTRATIVE_AREA,
  "carbon-tax-25": "Climate / energy",
  "ira-clean-energy-extend": "Climate / energy",
  "clean-energy-credits-end": "Climate / energy",
};

/** Presets grouped by the Build catalog's area, in catalog order; anything unmapped under "Other". */
export function presetsByArea(): { area: string; presets: PresetInfo[] }[] {
  const areaOf = new Map([
    ...Object.entries(AREA_WITHOUT_BUILD_ROW),
    ...buildCatalog().map((row) => [row.build_id, row.area] as [string, string]),
  ]);
  const groups = new Map<string, PresetInfo[]>();
  for (const info of presets()) {
    const area = isArchived(info.status) ? ARCHIVED_AREA : (areaOf.get(info.id) ?? "Other");
    groups.set(area, [...(groups.get(area) ?? []), info]);
  }
  // The illustrative group (unfitted reconstructions) comes after the live areas, as in
  // the app, and the archived pre-2025-law group comes last of all.
  const illustrative = new Set(buildCatalog().filter((row) => row.illustrative).map((row) => row.area));
  const areas = catalogAreas();
  const order = [
    ...areas.filter((a) => !illustrative.has(a)),
    "Other",
    ...areas.filter((a) => illustrative.has(a)),
    ARCHIVED_AREA,
  ];
  return order.filter((area) => groups.has(area)).map((area) => ({ area, presets: groups.get(area)! }));
}

/**
 * True for a preset filed in the illustrative (unfitted reconstruction) group.
 * The label describes model readiness, so it travels with the preset to every
 * surface that names it (Explore, Home, Compare), whatever its benchmark tier.
 */
export function isIllustrative(id: string): boolean {
  return presetsByArea().some((group) => group.area === ILLUSTRATIVE_AREA && group.presets.some((p) => p.id === id));
}

export function valuesArchetypes(): ValuesArchetype[] {
  return read<{ archetypes: ValuesArchetype[] }>("values.json").archetypes;
}

export function socialSecurity(): SSData {
  return read<SSData>("social-security.json");
}

export function trackerIndex(): TrackerIndex {
  return read<TrackerIndex>("tracker", "index.json");
}

const CSV_COLUMNS: (keyof YearlyEffect)[] = [
  "year",
  "revenue_effect",
  "behavioral_offset",
  "final_effect",
  "dynamic_feedback",
  "interest_on_existing_debt",
  "debt_service",
  "dynamic_effect",
];

/**
 * One row per fiscal year: the conventional path, then the dynamic view's columns.
 * `measured` names what the score is a change from when that is not the CBO baseline.
 */
export function yearCsv(
  conventional: ScoreResult,
  dynamic: ScoreResult,
  measured: string | null = null,
  starts: string | null = null,
): string {
  const basis = measured
    ? `Measured against ${measured}`
    : `Baseline ${conventional.baseline_vintage}${starts ? `, with ${starts}` : ""}`;
  const lines = [
    `# ${conventional.policy_name.replace(/\\\$/g, "$")}`,
    `# ${basis}, ${conventional.budget_window}. Billions of dollars.`,
    "# final_effect and dynamic_effect: positive increases the deficit. revenue_effect and dynamic_feedback: positive is more revenue.",
    CSV_COLUMNS.join(","),
  ];
  conventional.year_by_year.forEach((row, i) => {
    const dyn = dynamic.year_by_year[i];
    const merged: YearlyEffect = {
      ...row,
      dynamic_feedback: dyn?.dynamic_feedback ?? 0,
      interest_on_existing_debt: dyn?.interest_on_existing_debt ?? null,
      debt_service: dyn?.debt_service ?? null,
      dynamic_effect: dyn?.dynamic_effect ?? null,
    };
    lines.push(CSV_COLUMNS.map((col) => (merged[col] === null ? "" : String(merged[col]))).join(","));
  });
  return lines.join("\n") + "\n";
}
