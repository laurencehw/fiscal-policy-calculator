import { test } from "node:test";
import assert from "node:assert/strict";
import { budgetAnatomy } from "./data";
import { toPctGdp, type BudgetAnatomyFile } from "./anatomy";
import { pct } from "./format";
import {
  buildCompositionRibbons,
  computeYearTicks,
  OUTLAY_BANDS,
  REVENUE_BANDS,
} from "./ribbons";
import { WINDOW_YEARS } from "./waterfall";

test("committed budget-anatomy.json ribbon bands sum to totals and other mandatory net is positive every year", (t) => {
  const file = budgetAnatomy();
  if (!file) {
    t.skip("site_data/budget-anatomy.json is not generated yet");
    return;
  }

  const pctModel = buildCompositionRibbons(file, "pct_gdp");
  const dollarModel = buildCompositionRibbons(file, "dollars");

  assert.deepEqual(
    pctModel.revenues.bands.map((b) => b.id),
    ["individual_income", "payroll", "corporate_income", "customs", "other"],
  );
  assert.deepEqual(
    pctModel.outlays.bands.map((b) => b.id),
    [
      "social_security",
      "medicare",
      "medicaid",
      "other_mandatory_net",
      "defense",
      "nondefense",
      "net_interest",
    ],
  );

  assert.equal(pctModel.revenues.rows.length, file.years.length);
  assert.equal(pctModel.outlays.rows.length, file.years.length);
  assert.equal(pctModel.hasNegativeOtherMandatory, false);
  assert.equal(pctModel.captions.negativeOtherMandatoryNote, null);

  for (let i = 0; i < file.years.length; i += 1) {
    const revRow = dollarModel.revenues.rows[i];
    const outRow = dollarModel.outlays.rows[i];

    // Revenue bands sum to revenue.total within $0.5B.
    const revSum = REVENUE_BANDS.reduce((sum, band) => sum + revRow.dollars[band.id], 0);
    assert.ok(
      Math.abs(revSum - revRow.totalDollars) <= 0.5,
      `FY${revRow.year}: revenue bands sum ${revSum.toFixed(3)} vs total ${revRow.totalDollars.toFixed(3)}`,
    );

    // Outlay bands sum to outlays_total within $0.5B.
    const outSum = OUTLAY_BANDS.reduce((sum, band) => sum + outRow.dollars[band.id], 0);
    assert.ok(
      Math.abs(outSum - outRow.totalDollars) <= 0.5,
      `FY${outRow.year}: outlay bands sum ${outSum.toFixed(3)} vs total ${outRow.totalDollars.toFixed(3)}`,
    );

    // Other mandatory net of offsetting receipts is strictly positive every year.
    assert.ok(
      outRow.dollars.other_mandatory_net > 0,
      `FY${outRow.year}: expected positive other_mandatory_net, got ${outRow.dollars.other_mandatory_net}`,
    );

    // Stacked geometry in % of GDP is contiguous from 0 up to total.
    let revCursor = 0;
    for (const band of pctModel.revenues.bands) {
      const pt = band.points[i];
      assert.ok(Math.abs(pt.y0 - revCursor) < 1e-9, `FY${pt.year} rev ${band.id} y0 gap`);
      assert.ok(pt.y1 >= pt.y0, `FY${pt.year} rev ${band.id} inverted`);
      revCursor = pt.y1;
    }
    assert.ok(
      Math.abs(revCursor - pctModel.revenues.totals[i].value) < 0.05,
      `FY${revRow.year}: stacked revenue top ${revCursor} vs total ${pctModel.revenues.totals[i].value}`,
    );

    let outCursor = 0;
    for (const band of pctModel.outlays.bands) {
      const pt = band.points[i];
      assert.ok(Math.abs(pt.y0 - outCursor) < 1e-9, `FY${pt.year} out ${band.id} y0 gap`);
      assert.ok(pt.y1 >= pt.y0, `FY${pt.year} out ${band.id} inverted`);
      outCursor = pt.y1;
    }
    assert.ok(
      Math.abs(outCursor - pctModel.outlays.totals[i].value) < 0.05,
      `FY${outRow.year}: stacked outlays top ${outCursor} vs total ${pctModel.outlays.totals[i].value}`,
    );
  }

  // % of GDP panels share one y scale; dollar panels may use separate scales.
  assert.deepEqual(pctModel.revenues.axis, pctModel.outlays.axis);
  assert.ok(pctModel.revenues.axis.max > Math.max(...pctModel.outlays.totals.map((pt) => pt.value)));
  assert.ok(dollarModel.revenues.axis.max < dollarModel.outlays.axis.max);
  assert.ok(
    dollarModel.revenues.axis.max > Math.max(...dollarModel.revenues.totals.map((pt) => pt.value)),
  );
  assert.ok(
    dollarModel.outlays.axis.max > Math.max(...dollarModel.outlays.totals.map((pt) => pt.value)),
  );
});

test("caption values and sentences match direct computation from committed budget-anatomy.json", (t) => {
  const file = budgetAnatomy();
  if (!file) {
    t.skip("site_data/budget-anatomy.json is not generated yet");
    return;
  }

  const model = buildCompositionRibbons(file, "pct_gdp");
  const sorted = [...file.years].sort((a, b) => a.year - b.year);
  const byYear = new Map(sorted.map((row) => [row.year, row]));

  const historyFirst = file.first_year;
  const historyLast = file.first_projected_year - 1;
  const windowEnd = file.first_projected_year + WINDOW_YEARS - 1;

  // Direct min/max revenue % of GDP over first_year .. first_projected_year - 1.
  let directMin = Infinity;
  let directMinYear = historyFirst;
  let directMax = -Infinity;
  let directMaxYear = historyFirst;
  for (const row of sorted) {
    if (row.year < historyFirst || row.year > historyLast) continue;
    const share = toPctGdp(row.revenue.total, row.gdp);
    if (share < directMin) {
      directMin = share;
      directMinYear = row.year;
    }
    if (share > directMax) {
      directMax = share;
      directMaxYear = row.year;
    }
  }

  const firstRow = byYear.get(historyFirst)!;
  const lastActualRow = byYear.get(historyLast)!;
  const windowEndRow = byYear.get(windowEnd)!;

  const directDefFirst = (firstRow.discretionary.defense / firstRow.outlays_total) * 100;
  const directDefLast = (lastActualRow.discretionary.defense / lastActualRow.outlays_total) * 100;
  const directNiActual = toPctGdp(lastActualRow.net_interest, lastActualRow.gdp);
  const directNiProj = toPctGdp(windowEndRow.net_interest, windowEndRow.gdp);

  assert.equal(model.captionValues.revenueMinYear, directMinYear);
  assert.equal(model.captionValues.revenueMaxYear, directMaxYear);
  assert.ok(Math.abs(model.captionValues.revenueMinPctGdp - directMin) < 1e-9);
  assert.ok(Math.abs(model.captionValues.revenueMaxPctGdp - directMax) < 1e-9);
  assert.ok(Math.abs(model.captionValues.defenseFirstSharePct - directDefFirst) < 1e-9);
  assert.ok(Math.abs(model.captionValues.defenseLastActualSharePct - directDefLast) < 1e-9);
  assert.ok(Math.abs(model.captionValues.netInterestActualPctGdp - directNiActual) < 1e-9);
  assert.ok(Math.abs(model.captionValues.netInterestProjectedPctGdp - directNiProj) < 1e-9);

  assert.equal(
    model.captions.revenueBand,
    `Between FY${historyFirst} and FY${historyLast}, federal revenue ranged from ${pct(directMin, 1)} of GDP in FY${directMinYear} to ${pct(directMax, 1)} in FY${directMaxYear}.`,
  );
  assert.equal(
    model.captions.defenseShare,
    `Defense was ${pct(directDefFirst, 1)} of outlays in FY${historyFirst} and ${pct(directDefLast, 1)} in FY${historyLast}.`,
  );
  assert.equal(
    model.captions.netInterest,
    `Net interest was ${pct(directNiActual, 1)} of GDP in FY${historyLast}; CBO projects ${pct(directNiProj, 1)} in FY${windowEnd}.`,
  );

  // No em-dash or en-dash in captions or aria-labels.
  const allCopy = [
    model.captions.revenueBand,
    model.captions.defenseShare,
    model.captions.netInterest,
    model.captions.nettingNote,
    model.revenues.ariaLabel,
    model.outlays.ariaLabel,
  ].join(" ");
  assert.doesNotMatch(allCopy, /[—–]/);

  // aria-labels name first year, last year, and endpoint totals.
  assert.match(model.revenues.ariaLabel, new RegExp(`FY${file.first_year}`));
  assert.match(model.revenues.ariaLabel, new RegExp(`FY${file.last_year}`));
  assert.match(model.outlays.ariaLabel, new RegExp(`FY${file.first_year}`));
  assert.match(model.outlays.ariaLabel, new RegExp(`FY${file.last_year}`));
});

test("negative other_mandatory_net is clamped to zero thickness and flagged in the caption", (t) => {
  const file = budgetAnatomy();
  if (!file) {
    t.skip("site_data/budget-anatomy.json is not generated yet");
    return;
  }

  const synthetic: BudgetAnatomyFile = {
    ...file,
    years: file.years.map((row) =>
      row.year === file.first_year
        ? {
            ...row,
            offsetting_receipts:
              row.mandatory.income_security +
              row.mandatory.veterans_and_federal_retirement +
              row.mandatory.other +
              5.0,
          }
        : row,
    ),
  };

  const model = buildCompositionRibbons(synthetic, "pct_gdp");
  assert.equal(model.hasNegativeOtherMandatory, true);
  assert.deepEqual(model.captionValues.negativeOtherMandatoryYears, [file.first_year]);
  assert.ok(model.captions.negativeOtherMandatoryNote);
  assert.match(
    model.captions.negativeOtherMandatoryNote,
    new RegExp(`FY${file.first_year}`),
  );

  const otherBand = model.outlays.bands.find((b) => b.id === "other_mandatory_net");
  assert.ok(otherBand);
  assert.ok(otherBand.points[0].value < 0);
  assert.equal(otherBand.points[0].y1 - otherBand.points[0].y0, 0);
});

test("computeYearTicks anchors endpoints and keeps interior spacing clean", () => {
  assert.deepEqual(
    computeYearTicks(1962, 2036, 10, 4),
    [1962, 1970, 1980, 1990, 2000, 2010, 2020, 2030, 2036],
  );
  assert.deepEqual(
    computeYearTicks(1962, 2036, 20, 10),
    [1962, 1980, 2000, 2020, 2036],
  );
});
