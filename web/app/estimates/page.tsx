import type { Metadata } from "next";
import Link from "next/link";
import { EstimatesFilter } from "@/components/EstimatesFilter";
import { EstimatesTable, ReasonKey, SuggestEstimateNote } from "@/components/EstimatesTable";
import { estimatesFile, preset, presets } from "@/lib/data";
import {
  buildIndexEntries,
  entryReasonCodes,
  indexCounts,
  indexCountsSentence,
  organizationOptions,
  reasonOptions,
} from "@/lib/estimatesIndex";
import { money, presetDisplayName, shortLabel } from "@/lib/format";
import { calculatorLawVintage, statusNote } from "@/lib/houses";
import { scoredAgainst } from "@/lib/lawStatus";
import { pageMeta } from "@/lib/meta";
import { checkStage } from "@/lib/scoreparts";
import { FIGURE_TIERS } from "@/lib/tiers";

export const metadata: Metadata = pageMeta({
  title: "Published estimates",
  path: "/estimates",
  description:
    "What agencies and research groups published for the same proposals, beside this calculator's own figure.",
});

export default function EstimatesPage() {
  const file = estimatesFile();
  const presetInfoById = new Map(presets().map((row) => [row.id, row]));
  const entries = buildIndexEntries(file, (presetId) => {
    const presetData = preset(presetId);
    if (!presetData) return null;
    const conventional = presetData.conventional;
    const info = presetInfoById.get(presetId);
    return {
      name: info ? presetDisplayName(info) : shortLabel(conventional.policy_name),
      modelBillions: conventional.ten_year_deficit_impact,
      budgetWindow: conventional.budget_window,
      tierKey: checkStage(conventional.credibility).tierKey,
      lawVintage: calculatorLawVintage(info?.status),
    };
  });

  if (entries.length === 0) {
    return (
      <>
        <header className="wide">
          <span className="eyebrow">Audit &amp; Data</span>
          <h1>What other organizations scored</h1>
          <p className="sentence">I hold no published figures yet.</p>
        </header>
      </>
    );
  }

  const counts = indexCounts(entries);
  const allRecords = entries.flatMap((entry) => entry.estimates.estimates);
  const note = statusNote(allRecords);
  const orgOpts = organizationOptions(entries);
  const reasonOpts = reasonOptions(entries);
  const listId = "estimates-list";

  return (
    <>
      <header className="wide">
        <span className="eyebrow">Audit &amp; Data</span>
        <h1>What other organizations scored</h1>
        <p className="sentence">
          Agencies and research groups that score the same proposal often end up far apart. For {counts.proposals}{" "}
          proposals I have collected several published figures, and this page sets them beside this calculator&apos;s own
          estimate. The other proposal pages show the one published score I compare them with, where I found one.
        </p>
        <p className="sentence">
          Every figure is shown as its organization published it, with the years it covers. Nothing is rescaled, and I
          do not average or rank them, because they cover different years and different law. Positive figures add to the
          deficit, and negative ones reduce it.
        </p>
        <p className="note">
          {indexCountsSentence(counts)}
          {note ? ` ${note}` : ""}
        </p>
      </header>

      <EstimatesFilter organizations={orgOpts} reasons={reasonOpts} total={entries.length} listId={listId} />

      <div className="estlist" id={listId}>
        {entries.map((entry) => {
          const reasons = entryReasonCodes(entry);
          const measured = scoredAgainst(presetInfoById.get(entry.presetId)?.status);
          return (
            <section
              key={entry.presetId}
              id={entry.presetId}
              className="chart estproposal"
              data-estimate-proposal={entry.presetId}
              data-orgs={entry.organizations.join(" ")}
              data-reasons={reasons.join(" ")}
            >
              <div className="head">
                <h2>
                  <Link href={`/explore/${entry.presetId}#other-estimates`}>{entry.name}</Link>
                </h2>
              </div>
              <p className="estcalcline">
                <span className="estcalclabel">This calculator</span>{" "}
                <span className="estcalcval">{money(entry.modelBillions)}</span>{" "}
                <span className="estcalcwin">
                  {entry.budgetWindow}
                  {measured ? `, scored against ${measured}` : ""}
                </span>
                {entry.tierKey !== "none" ? (
                  <>
                    {" "}
                    <span
                      className="tierbadge"
                      data-tier={entry.tierKey}
                      title={FIGURE_TIERS[entry.tierKey].description}
                    >
                      {FIGURE_TIERS[entry.tierKey].badge}
                    </span>
                  </>
                ) : null}
              </p>
              {entry.estimates.calibration ? <p className="note">{entry.estimates.calibration.note}</p> : null}
              <div className="tablewrap">
                <EstimatesTable
                  estimates={entry.estimates}
                  budgetWindow={entry.budgetWindow}
                  tierKey={entry.tierKey}
                  lawVintage={entry.lawVintage}
                />
              </div>
              <p className="note estsee">
                <Link href={`/explore/${entry.presetId}`}>See this proposal</Link>
              </p>
            </section>
          );
        })}
      </div>

      <div className="estfoot">
        <ReasonKey codes={reasonOpts.map((item) => item.code)} />
        <SuggestEstimateNote />
      </div>
    </>
  );
}
