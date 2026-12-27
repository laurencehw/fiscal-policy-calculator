import type { Metadata } from "next";
import { Suspense } from "react";
import { BaselineTariffNote } from "@/components/BaselineTariffNote";
import { BudgetPageClient } from "@/components/budget/BudgetPageClient";
import { BudgetSankey } from "@/components/budget/BudgetSankey";
import { CompositionRibbons } from "@/components/budget/CompositionRibbons";
import { DebtHolders } from "@/components/budget/DebtHolders";
import { DebtWaterfall } from "@/components/budget/DebtWaterfall";
import { TaxExpendituresChart } from "@/components/budget/TaxExpendituresChart";
import { buildYearSankey, type PresetOverlayInput } from "@/lib/anatomy";
import { buildDebtHoldersModel } from "@/lib/debtHolders";
import { buildCompositionRibbons } from "@/lib/ribbons";
import { buildTaxExpendituresModel } from "@/lib/taxExpenditures";
import { buildDebtWaterfall } from "@/lib/waterfall";
import { budgetAnatomy, packageJoint, preset, presets } from "@/lib/data";
import type { BudgetPairOverlap } from "@/lib/budgetLink";
import { presetDisplayName } from "@/lib/format";
import { pageMeta } from "@/lib/meta";

export const metadata: Metadata = pageMeta({
  title: "Budget anatomy",
  description: "One fiscal year of federal revenues, offsetting receipts, borrowing, and outlays from CBO data.",
  path: "/budget",
});

export default function BudgetPage() {
  const data = budgetAnatomy();

  if (!data || data.years.length === 0) {
    return (
      <div className="work">
        <header>
          <span className="eyebrow">Explore</span>
          <h1>Budget anatomy</h1>
          <p className="sentence">Budget anatomy data has not been exported yet.</p>
        </header>
      </div>
    );
  }

  const presetOverlays: Record<string, PresetOverlayInput> = {};
  for (const info of presets()) {
    const file = preset(info.id);
    if (!file) continue;
    const cred = file.conventional.credibility;
    presetOverlays[info.id] = {
      id: info.id,
      name: presetDisplayName(info),
      years: file.conventional.year_by_year.map((row) => ({
        year: row.year,
        effect: row.final_effect,
      })),
      status: info.status ?? null,
      credibility: cred
        ? {
            own_row_tier: cred.own_row_tier,
            own_row_tier_label: cred.own_row_tier_label,
            own_row_abs_pct_error: cred.own_row_abs_pct_error,
            own_row_model_billions: cred.own_row_model_billions,
            own_row_range_billions: cred.own_row_range_billions,
            own_row_window: cred.own_row_window,
            own_row_scored_window: cred.own_row_scored_window,
            own_row_scope_differs: cred.own_row_scope_differs,
            evidence_type: cred.evidence_type,
          }
        : null,
    };
  }

  // Measured interactions between presets (Build's overlap), so Budget can say what its standalone sum leaves out.
  const pairOverlaps: BudgetPairOverlap[] = packageJoint()
    .pairs.filter((p) => p.kind === "interacting" && p.share !== null && p.reference)
    .map((p) => ({ a: p.a, b: p.b, reference: p.reference as string, share: p.share as number }));

  const defaultRow =
    data.years.find((row) => row.year === data.first_projected_year) ?? data.years[data.years.length - 1];
  const defaultModel = buildYearSankey(defaultRow);
  const defaultWaterfall = buildDebtWaterfall(data, "pct_gdp");
  const defaultDebtHolders = data.debt ? buildDebtHoldersModel(data.debt) : null;
  const defaultRibbons = buildCompositionRibbons(data, "pct_gdp");
  const presetNames = Object.fromEntries(
    Object.values(presetOverlays).map((item) => [item.id, item.name]),
  );
  const defaultTaxExpenditures = data.tax_expenditures
    ? buildTaxExpendituresModel(data.tax_expenditures, presetNames)
    : null;

  return (
    <div className="work">
      <header className="budgethead">
        <span className="eyebrow">Explore</span>
        <h1>Budget anatomy</h1>
        <p className="sentence">
          Every proposal on this site is a ten-year change, so this chart shows one fiscal year of federal money in
          and money out in full. In any year, tax revenues plus offsetting receipts plus borrowing equal gross federal
          outlays, or when revenues exceed spending, the surplus pays down debt.
        </p>
        <p className="note">
          Actuals run from FY{data.first_year} through FY{data.first_projected_year - 1}, and projected years from FY
          {data.first_projected_year} through FY{data.last_year} follow the {data.source.vintage_label} baseline.
        </p>
        <p className="note">
          <BaselineTariffNote vintage={data.source.vintage_label} />
        </p>
      </header>

      <Suspense
        fallback={
          <>
            <section id="sankey" className="chart budget-section" aria-labelledby="budget-sankey-heading">
              <div className="head">
                <div className="budget-title">
                  <h2 id="budget-sankey-heading">Federal budget, FY{defaultModel.year}</h2>
                  <span className={defaultModel.projected ? "budget-status projected" : "budget-status"}>
                    {defaultModel.projected ? "CBO projection" : "Actual"}
                  </span>
                </div>
              </div>
              <BudgetSankey model={defaultModel} unit="dollars" overlay={{ status: "none" }} />
            </section>
            <section id="debt" className="chart budget-section" aria-labelledby="budget-waterfall-heading">
              <div className="head">
                <div className="budget-title">
                  <h2 id="budget-waterfall-heading">Ten years of debt</h2>
                  <span className="budget-status projected">CBO projection</span>
                </div>
              </div>
              <DebtWaterfall model={defaultWaterfall} />
            </section>
            {defaultDebtHolders ? (
              <section
                id="holders"
                className="chart budget-section"
                aria-labelledby="budget-holders-heading"
              >
                <div className="head">
                  <div className="budget-title">
                    <h2 id="budget-holders-heading">Who holds the debt</h2>
                    <span className="budget-status">Dated stocks</span>
                  </div>
                </div>
                <DebtHolders model={defaultDebtHolders} />
              </section>
            ) : null}
            <section id="over-time" className="chart budget-section" aria-labelledby="budget-ribbons-heading">
              <div className="head">
                <div className="budget-title">
                  <h2 id="budget-ribbons-heading">The budget over time</h2>
                  <span className="budget-status">Per year</span>
                </div>
              </div>
              <CompositionRibbons model={defaultRibbons} />
            </section>
            {defaultTaxExpenditures ? (
              <section
                id="tax-expenditures"
                className="chart budget-section"
                aria-labelledby="budget-te-heading"
              >
                <div className="head">
                  <div className="budget-title">
                    <h2 id="budget-te-heading">Spending through the tax code</h2>
                    <span className="budget-status">
                      Per year, FY{defaultTaxExpenditures.year}
                    </span>
                  </div>
                </div>
                <TaxExpendituresChart model={defaultTaxExpenditures} />
              </section>
            ) : null}
          </>
        }
      >
        <BudgetPageClient data={data} presetOverlays={presetOverlays} pairOverlaps={pairOverlaps} />
      </Suspense>
    </div>
  );
}
