// Pure helpers for the /audit direction, ten-year size and publisher tables.
// No React or Node imports, so both node:test and client components can import it.
import { gapPct } from "./audit";
import type { Evidence, EvidenceSliceCell, SealedBattery, SealedRow } from "./types";

export type SealedSliceCell = {
  n: number;
  gaps: number[];
};

export type SliceRow = {
  key: string;
  label: string;
  out_of_sample: EvidenceSliceCell;
  reconstruction: EvidenceSliceCell;
  sealed: SealedSliceCell;
};

export type SliceTableId = "by_direction" | "by_size" | "by_source";

export type SliceTable = {
  id: SliceTableId;
  title: "By direction" | "By ten-year size" | "By publisher";
  columnLabel: "Direction" | "Ten-year size" | "Publisher";
  rows: SliceRow[];
  sealedUnplaced: string[];
};

const CBO_RE = /\bCBO\b|Congressional Budget Office|Congressional Budget/i;
const JCT_RE = /\bJCT\b|Joint Committee on Taxation|Joint Committee/i;

function emptySliceCell(key: string, label: string): EvidenceSliceCell {
  return {
    key,
    label,
    n: 0,
    designs: 0,
    mean_abs_error: null,
    design_weighted_mean_abs_error: null,
    median_abs_error: null,
    worst_abs_error: null,
    worst_policy_id: null,
    within_15pct: 0,
  };
}

function sealedSourceBucket(source: string | undefined): "cbo" | "jct" | "treasury" | "other" {
  const text = (source ?? "").trim();
  if (!text) return "other";
  const upper = text.toUpperCase();
  if (upper.startsWith("CBO") || CBO_RE.test(text)) return "cbo";
  if (upper.startsWith("JCT") || JCT_RE.test(text)) return "jct";
  if (text.toLowerCase().includes("treasury")) return "treasury";
  return "other";
}

function sealedSizeBucket(published: number): "under_200" | "200_to_1000" | "over_1000" | null {
  if (!Number.isFinite(published) || published === 0) return null;
  const magnitude = Math.abs(published);
  if (magnitude < 200) return "under_200";
  if (magnitude < 1000) return "200_to_1000";
  return "over_1000";
}

/** The fiscal sign of the comparison figure, as the Python report reads it: positive adds to the deficit. */
function sealedDirectionBucket(published: number): "reduces_deficit" | "adds_to_deficit" | null {
  if (!Number.isFinite(published) || published === 0) return null;
  return published < 0 ? "reduces_deficit" : "adds_to_deficit";
}

function scoredSealedRows(sealed: SealedBattery | null): SealedRow[] {
  if (!sealed) return [];
  return sealed.rows.filter(
    (row) =>
      row.scoring_enabled !== false &&
      typeof row.model_10yr_billions === "number" &&
      Number.isFinite(row.model_10yr_billions) &&
      typeof row.abs_percent_error === "number" &&
      Number.isFinite(row.abs_percent_error),
  );
}

function buildTable(
  id: SliceTableId,
  title: SliceTable["title"],
  columnLabel: SliceTable["columnLabel"],
  oosCells: EvidenceSliceCell[],
  recCells: EvidenceSliceCell[],
  sealedRows: SealedRow[],
  bucketOf: (row: SealedRow) => string | null,
): SliceTable {
  const recByKey = new Map(recCells.map((cell) => [cell.key, cell]));
  const knownKeys = new Set(oosCells.map((cell) => cell.key));
  const sealedGapsByKey = new Map<string, number[]>();
  const sealedUnplaced: string[] = [];

  for (const row of sealedRows) {
    const key = bucketOf(row);
    if (key === null || !knownKeys.has(key)) {
      sealedUnplaced.push(row.case_id);
      continue;
    }
    const gaps = sealedGapsByKey.get(key) ?? [];
    gaps.push(row.abs_percent_error!);
    sealedGapsByKey.set(key, gaps);
  }

  const rows: SliceRow[] = oosCells.map((oosCell) => {
    const gaps = sealedGapsByKey.get(oosCell.key) ?? [];
    return {
      key: oosCell.key,
      label: oosCell.label,
      out_of_sample: oosCell,
      reconstruction: recByKey.get(oosCell.key) ?? emptySliceCell(oosCell.key, oosCell.label),
      sealed: { n: gaps.length, gaps },
    };
  });

  return { id, title, columnLabel, rows, sealedUnplaced };
}

/**
 * Three per-tier slice tables for /audit, or null when the export carries no `slices` block.
 * Pre-registered and unfitted cells are copied verbatim from the Python report; sealed rows
 * are grouped without averaging.
 */
export function sliceTables(ev: Evidence, sealed: SealedBattery | null): SliceTable[] | null {
  if (!ev.slices) return null;
  const oos = ev.slices.tiers.out_of_sample;
  const rec = ev.slices.tiers.reconstruction;
  const sealedRows = scoredSealedRows(sealed);

  return [
    buildTable(
      "by_direction",
      "By direction",
      "Direction",
      oos.by_direction,
      rec.by_direction,
      sealedRows,
      (row) => sealedDirectionBucket(row.published_10yr_billions),
    ),
    buildTable(
      "by_size",
      "By ten-year size",
      "Ten-year size",
      oos.by_size,
      rec.by_size,
      sealedRows,
      (row) => sealedSizeBucket(row.published_10yr_billions),
    ),
    buildTable(
      "by_source",
      "By publisher",
      "Publisher",
      oos.by_source,
      rec.by_source,
      sealedRows,
      (row) => sealedSourceBucket(row.source),
    ),
  ];
}

/**
 * What "Direction" means, and what the pre-registered rows on the deficit-increasing side are.
 * The second sentence is printed only when the report counts no tax cut in that tier.
 */
export function directionNote(ev: Evidence): string {
  const base = "Direction is the sign of the ten-year figure a row is compared with.";
  if (ev.out_of_sample.tax_cuts !== 0) return base;
  const adds = ev.slices?.tiers.out_of_sample.by_direction.find((cell) => cell.key === "adds_to_deficit")?.n ?? 0;
  return adds > 0
    ? `${base} None of the option checks is a tax cut: the ones that add to the deficit are spending increases.`
    : `${base} None of the option checks is a tax cut.`;
}

/** What a cell of the three tables says: the gap, then what stands behind it. Null for a cell with no row. */
export type SliceCellText = { gap: string; detail: string } | null;

/** One option-check or real-policy cell, from the Python report's own figures. */
export function sliceCellText(cell: EvidenceSliceCell): SliceCellText {
  if (cell.n === 0 || cell.mean_abs_error === null) return null;
  const gap = gapPct(cell.mean_abs_error);
  if (cell.n === 1) return { gap, detail: "1 row" };

  const designWord = cell.designs === 1 ? "design" : "designs";
  const spread = [
    // When every row is its own design the two means are the same number, so it is printed once.
    cell.designs === cell.n ? "" : `by design ${gapPct(cell.design_weighted_mean_abs_error ?? cell.mean_abs_error)}`,
    cell.median_abs_error === null ? "" : `median ${gapPct(cell.median_abs_error)}`,
    `worst ${gapPct(cell.worst_abs_error ?? cell.mean_abs_error)}`,
  ].filter(Boolean);
  return { gap, detail: `${cell.n} rows, ${cell.designs} ${designWord}: ${spread.join(", ")}` };
}

/** One blind-test cell: each row's gap, and no average. */
export function sealedCellText(cell: SealedSliceCell): SliceCellText {
  if (cell.n === 0 || cell.gaps.length === 0) return null;
  return { gap: cell.gaps.map(gapPct).join(", "), detail: `${cell.n} ${cell.n === 1 ? "row" : "rows"}` };
}
