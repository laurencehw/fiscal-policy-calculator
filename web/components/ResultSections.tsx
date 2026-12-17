// Who pays, economic effects and other scoring models: the sections under a
// headline score, on Explore (from the nightly export) and Tailor (live).
import { EconomicEffects } from "@/components/EconomicEffects";
import { EstimateTag } from "@/components/EstimateTag";
import { ScoringModels } from "@/components/ScoringModels";
import { WhoPays } from "@/components/WhoPays";
import { withoutTier, type EstimateIdentity } from "@/lib/identity";
import type { YearRow } from "@/lib/scoreparts";
import type { Derivation, Views } from "@/lib/types";

export function ResultSections({
  views,
  conventional,
  dynamic,
  firstYear,
  derivation,
  collapseWhenUncovered = false,
}: {
  views: Views;
  conventional?: EstimateIdentity;
  dynamic?: EstimateIdentity;
  /** The headline's first year, so Who pays can say why its total differs. */
  firstYear?: YearRow;
  /** Step-by-step derivation block for the feedback and interest arithmetic drawer. */
  derivation?: Derivation | null;
  /** Collapse Other scoring models when the static microsimulation pilot did not cover the policy. */
  collapseWhenUncovered?: boolean;
}) {
  return (
    <>
      <section className="chart" id="who-pays">
        <div className="head">
          <h2>Who pays</h2>
          <span className="tag">first year, by income group</span>
          {conventional ? <EstimateTag identity={withoutTier(conventional)} /> : null}
        </div>
        <WhoPays dist={views.distribution} firstYear={firstYear} />
      </section>
      <section className="chart" id="economy">
        <div className="head">
          <h2>Economic effects</h2>
          <span className="tag">difference from the CBO baseline</span>
          {dynamic ? <EstimateTag identity={withoutTier(dynamic)} /> : null}
        </div>
        <EconomicEffects econ={views.economic} derivation={derivation} />
      </section>
      <section className="chart" id="models">
        <div className="head">
          <h2>Other scoring models</h2>
          <span className="tag">exploratory</span>
        </div>
        <ScoringModels view={views.models} collapseWhenUncovered={collapseWhenUncovered} />
      </section>
    </>
  );
}
