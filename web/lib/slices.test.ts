import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { evidence } from "./data";
import { directionNote, sealedCellText, sliceCellText, sliceTables } from "./slices";
import type { Evidence, EvidenceSliceCell, SealedBattery } from "./types";

function makeCell(
  key: string,
  label: string,
  overrides: Partial<EvidenceSliceCell> = {},
): EvidenceSliceCell {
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
    ...overrides,
  };
}

function sampleEvidenceWithSlices(): Evidence {
  const summary = { n: 5, mean_abs_error: 10.0, median_abs_error: 8.0, within_15pct: 4, within_25pct: 5 };
  return {
    out_of_sample: { ...summary, distinct_designs: 3, tax_cuts: 0 },
    out_of_sample_classes: {},
    out_of_sample_rows: [],
    calibrated: {
      fitted: summary,
      fitted_held_in_place: summary,
      reconstruction: summary,
      reconstruction_retired_held_in_place: summary,
      retired_targets: { n: 0, policy_ids: [] },
    },
    leave_one_out: { ...summary, not_cross_validatable: 0 },
    slices: {
      note: "Each tier's rows grouped by direction, ten-year size and publisher. Tiers are never combined.",
      size_basis: "Absolute published ten-year figure, billions of nominal dollars.",
      tiers: {
        out_of_sample: {
          n: 5,
          n_unsigned: 0,
          by_direction: [
            makeCell("reduces_deficit", "Reduces the deficit", {
              n: 4,
              designs: 2,
              mean_abs_error: 11.2,
              design_weighted_mean_abs_error: 9.8,
              median_abs_error: 8.5,
              worst_abs_error: 20.1,
              worst_policy_id: "p_worst",
              within_15pct: 3,
            }),
            makeCell("adds_to_deficit", "Adds to the deficit", {
              n: 1,
              designs: 1,
              mean_abs_error: 5.0,
              design_weighted_mean_abs_error: 5.0,
              median_abs_error: null,
              worst_abs_error: 5.0,
              worst_policy_id: "p_spend",
              within_15pct: 1,
            }),
          ],
          by_size: [
            makeCell("under_200", "Under $200B", {
              n: 2,
              designs: 1,
              mean_abs_error: 10.0,
              design_weighted_mean_abs_error: 10.0,
              median_abs_error: null,
              worst_abs_error: 12.0,
              worst_policy_id: "p_small",
              within_15pct: 2,
            }),
            makeCell("200_to_1000", "$200B to $1,000B", {
              n: 2,
              designs: 2,
              mean_abs_error: 7.5,
              design_weighted_mean_abs_error: 7.5,
              median_abs_error: null,
              worst_abs_error: 11.0,
              worst_policy_id: "p_mid",
              within_15pct: 2,
            }),
            makeCell("over_1000", "Over $1,000B", {
              n: 1,
              designs: 1,
              mean_abs_error: 20.1,
              design_weighted_mean_abs_error: 20.1,
              median_abs_error: null,
              worst_abs_error: 20.1,
              worst_policy_id: "p_worst",
              within_15pct: 0,
            }),
          ],
          by_source: [
            makeCell("cbo", "CBO", {
              n: 3,
              designs: 2,
              mean_abs_error: 9.0,
              design_weighted_mean_abs_error: 8.0,
              median_abs_error: 8.5,
              worst_abs_error: 12.0,
              worst_policy_id: "p_cbo",
              within_15pct: 3,
            }),
            makeCell("jct", "JCT", {
              n: 1,
              designs: 1,
              mean_abs_error: 6.8,
              design_weighted_mean_abs_error: 6.8,
              median_abs_error: null,
              worst_abs_error: 6.8,
              worst_policy_id: "p_jct",
              within_15pct: 1,
            }),
            makeCell("treasury", "Treasury", {
              n: 1,
              designs: 1,
              mean_abs_error: 20.1,
              design_weighted_mean_abs_error: 20.1,
              median_abs_error: null,
              worst_abs_error: 20.1,
              worst_policy_id: "p_worst",
              within_15pct: 0,
            }),
            makeCell("other", "Other publishers"),
          ],
        },
        reconstruction: {
          n: 1,
          n_unsigned: 0,
          by_direction: [
            makeCell("reduces_deficit", "Reduces the deficit"),
            makeCell("adds_to_deficit", "Adds to the deficit", {
              n: 1,
              designs: 1,
              mean_abs_error: 44.3,
              design_weighted_mean_abs_error: 44.3,
              median_abs_error: null,
              worst_abs_error: 44.3,
              worst_policy_id: "r_cut",
              within_15pct: 0,
            }),
          ],
          by_size: [
            makeCell("under_200", "Under $200B"),
            makeCell("200_to_1000", "$200B to $1,000B"),
            makeCell("over_1000", "Over $1,000B", {
              n: 1,
              designs: 1,
              mean_abs_error: 44.3,
              design_weighted_mean_abs_error: 44.3,
              median_abs_error: null,
              worst_abs_error: 44.3,
              worst_policy_id: "r_cut",
              within_15pct: 0,
            }),
          ],
          by_source: [
            makeCell("cbo", "CBO", {
              n: 1,
              designs: 1,
              mean_abs_error: 44.3,
              design_weighted_mean_abs_error: 44.3,
              median_abs_error: null,
              worst_abs_error: 44.3,
              worst_policy_id: "r_cut",
              within_15pct: 0,
            }),
            makeCell("jct", "JCT"),
            makeCell("treasury", "Treasury"),
            makeCell("other", "Other publishers"),
          ],
        },
      },
    },
    data_vintages: {
      cbo_baseline_vintage: "February 2026",
      irs_soi_tax_years: [2023],
      irs_soi_latest_tax_year: 2023,
      microdata_calibration_year: 2023,
      microdata_returns_coverage_pct: 100.0,
      microdata_agi_coverage_pct: 100.9,
    },
  };
}

function sampleSealedBattery(): SealedBattery {
  return {
    summary: {
      lock_date: "2026-11-26",
      entered: 3,
      scored: 3,
      tax_cuts_entered: 1,
      mean_abs_error: 54.4,
    },
    rows: [
      {
        case_id: "sealed_cut",
        name: "Sealed tax cut",
        published_10yr_billions: 625.3,
        source: "Tax Foundation",
        source_url: null,
        scoring_enabled: true,
        direction: "cut",
        model_10yr_billions: 230.1,
        abs_percent_error: 63.2,
      },
      {
        case_id: "sealed_rise_big",
        name: "Sealed top rate rise",
        published_10yr_billions: -1603.8,
        source: "Tax Foundation",
        source_url: null,
        scoring_enabled: true,
        direction: "rise",
        model_10yr_billions: -1495.8,
        abs_percent_error: 6.7,
      },
      {
        case_id: "sealed_rise_cg",
        name: "Sealed capital gains rise",
        published_10yr_billions: -362.5,
        source: "Tax Foundation",
        source_url: null,
        scoring_enabled: true,
        direction: "rise",
        model_10yr_billions: -24.8,
        abs_percent_error: 93.2,
      },
    ],
    retired: [],
  };
}

test("sliceTables returns null when evidence has no slices", () => {
  const live = evidence();
  const withoutSlices: Evidence = live.slices ? { ...live, slices: undefined } : live;
  assert.equal(sliceTables(withoutSlices, null), null);
});

test("sliceTables builds three ordered tables and formats cells without averaging sealed rows", () => {
  const tables = sliceTables(sampleEvidenceWithSlices(), sampleSealedBattery());
  assert.ok(tables);
  assert.deepEqual(
    tables.map((t) => t.title),
    ["By direction", "By ten-year size", "By publisher"],
  );

  const [byDirection, bySize, bySource] = tables;
  const dirRows = new Map(byDirection.rows.map((r) => [r.key, r]));
  const sizeRows = new Map(bySize.rows.map((r) => [r.key, r]));
  const sourceRows = new Map(bySource.rows.map((r) => [r.key, r]));

  assert.equal(sliceCellText(dirRows.get("reduces_deficit")!.reconstruction), "n = 0");
  assert.equal(sliceCellText(dirRows.get("adds_to_deficit")!.out_of_sample), "1 row: 5.0%");
  assert.equal(
    sliceCellText(dirRows.get("reduces_deficit")!.out_of_sample),
    "4 rows, 2 designs: mean 11.2%, by design 9.8%, median 8.5%, worst 20.1%",
  );
  assert.equal(
    sliceCellText(sizeRows.get("under_200")!.out_of_sample),
    "2 rows, 1 design: mean 10.0%, by design 10.0%, worst 12.0%",
  );
  // Every row its own design: the design-weighted mean is the same number and is printed once.
  assert.equal(
    sliceCellText({
      ...sizeRows.get("under_200")!.out_of_sample,
      n: 3,
      designs: 3,
      median_abs_error: 9.0,
    }),
    "3 rows, 3 designs: mean 10.0%, median 9.0%, worst 12.0%",
  );

  const sealedCutText = sealedCellText(dirRows.get("adds_to_deficit")!.sealed);
  const sealedRiseText = sealedCellText(dirRows.get("reduces_deficit")!.sealed);
  const sealedOtherText = sealedCellText(sourceRows.get("other")!.sealed);
  const sealedEmptyText = sealedCellText(sourceRows.get("cbo")!.sealed);

  assert.equal(sealedCutText, "1 row: 63.2%");
  assert.equal(sealedRiseText, "2 rows: 6.7%, 93.2%");
  assert.equal(sealedOtherText, "3 rows: 63.2%, 6.7%, 93.2%");
  assert.equal(sealedEmptyText, "n = 0");
  assert.doesNotMatch(sealedCutText, /mean/i);
  assert.doesNotMatch(sealedRiseText, /mean/i);
  assert.doesNotMatch(sealedOtherText, /mean/i);

  assert.deepEqual(sizeRows.get("200_to_1000")!.sealed.gaps, [63.2, 93.2]);
  assert.deepEqual(sizeRows.get("over_1000")!.sealed.gaps, [6.7]);
  assert.deepEqual(byDirection.sealedUnplaced, []);
});

test("a sealed row with no signed published figure is left unplaced, and disabled or unscored rows are skipped", () => {
  const sealed = sampleSealedBattery();
  sealed.rows.push(
    {
      case_id: "sealed_unknown_dir",
      name: "Sealed row with a zero published figure",
      published_10yr_billions: 0,
      source: "Tax Foundation",
      source_url: null,
      scoring_enabled: true,
      direction: "spending_change",
      model_10yr_billions: -200.0,
      abs_percent_error: 20.0,
    },
    {
      case_id: "sealed_disabled",
      name: "Sealed disabled",
      published_10yr_billions: 500.0,
      source: "Tax Foundation",
      source_url: null,
      scoring_enabled: false,
      direction: "cut",
      model_10yr_billions: 400.0,
      abs_percent_error: 20.0,
    },
    {
      case_id: "sealed_unscored",
      name: "Sealed unscored",
      published_10yr_billions: 500.0,
      source: "Tax Foundation",
      source_url: null,
      scoring_enabled: true,
      direction: "cut",
    },
  );

  const tables = sliceTables(sampleEvidenceWithSlices(), sealed);
  assert.ok(tables);
  const byDirection = tables[0];
  assert.deepEqual(byDirection.sealedUnplaced, ["sealed_unknown_dir"]);
  const placedCount = byDirection.rows.reduce((sum, row) => sum + row.sealed.n, 0);
  assert.equal(placedCount, 3);
});

test("sliceCellText and sealedCellText never emit forbidden copy or em-dashes", () => {
  const tables = sliceTables(sampleEvidenceWithSlices(), sampleSealedBattery());
  assert.ok(tables);
  const forbidden = /confidence|out-of-sample|\u2014/i;
  for (const table of tables) {
    for (const row of table.rows) {
      for (const text of [
        sliceCellText(row.out_of_sample),
        sliceCellText(row.reconstruction),
        sealedCellText(row.sealed),
      ]) {
        assert.doesNotMatch(text, forbidden, text);
      }
    }
  }
});

test("audit page defines #by-sign-size and never mentions all tiers", () => {
  const webDir = fileURLToPath(new URL("..", import.meta.url));
  const auditPage = fs.readFileSync(path.join(webDir, "app", "audit", "page.tsx"), "utf8");
  assert.ok(auditPage.includes('id="by-sign-size"'));
  assert.doesNotMatch(auditPage, /all tiers/i);
});

test("the direction note says there is no tax cut only when the report counts none", () => {
  const ev = sampleEvidenceWithSlices();
  assert.match(directionNote(ev), /None of the option checks is a tax cut: the ones that add to the deficit are spending increases\.$/);
  const withCuts: Evidence = { ...ev, out_of_sample: { ...ev.out_of_sample, tax_cuts: 2 } };
  assert.equal(directionNote(withCuts), "Direction is the sign of the ten-year figure a row is compared with.");
  const noSlices: Evidence = { ...ev, slices: undefined };
  assert.equal(directionNote(noSlices), "Direction is the sign of the ten-year figure a row is compared with. None of the option checks is a tax cut.");
});
