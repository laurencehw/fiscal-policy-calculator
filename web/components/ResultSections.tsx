// Who pays, economic effects and other scoring models: the sections under a
// headline score, on Explore (from the nightly export) and Tailor (live).
import { EconomicEffects } from "@/components/EconomicEffects";
import { EstimateTag } from "@/components/EstimateTag";
import { ScoringModels } from "@/components/ScoringModels";
import { WhoPays } from "@/components/WhoPays";
import { withoutTier, type EstimateIdentity } from "@/lib/identity";
import type { Derivation, Views } from "@/lib/types";
import { hasTable } from "@/lib/whoPays";

export function ResultSections({
  views,
  conventional,
  dynamic,
  derivation,
  collapseWhenUncovered = false,
}: {
  views: Views;
  conventional?: EstimateIdentity;
  dynamic?: EstimateIdentity;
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
          {hasTable(views.distribution) ? (
            <>
              <span className="tag">one year, by income group</span>
              {conventional ? <EstimateTag identity={withoutTier(conventional)} /> : null}
            </>
          ) : null}
        </div>
        <WhoPays dist={views.distribution} />
      </section>
      <section className="chart" id="economy">
        <div className="head">
          <h2>Economic effects</h2>
          <span className="tag">difference the proposal makes</span>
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
