import Link from "next/link";
import { notFound } from "next/navigation";
import { ChartActions } from "@/components/ChartActions";
import { BaselineChart } from "@/components/BaselineChart";
import { HouseStrip } from "@/components/HouseStrip";
import { YearChart } from "@/components/YearChart";
import { baseline, budgetAnatomy, buildCatalog, manifest, missExplanations, parameters, preset, presets, publishedEstimates, views } from "@/lib/data";
import { explainDisagreement } from "@/lib/disagreement";
import { WhyDiffer } from "@/components/WhyDiffer";
import { workedHref } from "@/lib/workedComparison";
import { PRESET_NODE_MAP } from "@/lib/anatomy";
import { extractScaleCheckReference } from "@/lib/scaleCheck";
import { ScaleCheck } from "@/components/budget/ScaleCheck";
import { calculatorLawVintage } from "@/lib/houses";
import { gdpShareLine, shareOfGdp } from "@/lib/baseline";
import { buildPriceNote } from "@/lib/explore";
import { otherPart } from "@/lib/billParts";
import { ResultSections } from "@/components/ResultSections";
import { EstimateTag } from "@/components/EstimateTag";
import { KeepYears } from "@/components/KeepYears";
import { CheckNotes, Checked, YearTable } from "@/components/ScoreParts";
import { SectionNav } from "@/components/SectionNav";
import { TariffSplit } from "@/components/TariffSplit";
import { BillParts } from "@/components/BillParts";
import { Working } from "@/components/Working";
import {
  checkStage,
  closestFigures,
  closestLabel,
  jumpLinks,
  publishedScore,
  publishedStage,
  updatedPageNote,
} from "@/lib/scoreparts";
import { FIGURE_TIERS } from "@/lib/tiers";
import { capitalized, direction, money, plainDescription, presetDisplayName, shortLabel } from "@/lib/format";
import { adjustable, tailorHref } from "@/lib/adjust";
import { estimateIdentity, identityLine, onItsBaseline } from "@/lib/identity";
import { baselineEyebrow, baselineGapNote, baselineName, scoredAgainst } from "@/lib/lawStatus";
import { LawStatusNote } from "@/components/LawStatus";
import { CurrentLawAnswer } from "@/components/CurrentLawAnswer";
import { currentLawFigure } from "@/lib/lawStatus";
import { citation, versionRef } from "@/lib/share";
import { quoteGuide } from "@/lib/quoting";
import { CiteBlock } from "@/components/CiteBlock";
import { HowToRead } from "@/components/HowToRead";
import { StaleLink } from "@/components/StaleLink";
import { READING_AIDS } from "@/lib/readingAids";
import { siteUrl } from "@/lib/site";
import { takeaway } from "@/lib/takeaway";
import { quietYears, SAME_EVERY_YEAR_NOTE, sameEveryYear } from "@/lib/yearPath";
import { descriptionParts, scoreMathRows } from "@/lib/scoreMath";

export async function PresetBody({ id }: { id: string }) {
  const file = preset(id);
  if (!file) notFound();
  const c = file.conventional;
  const d = file.dynamic;
  const index = presets();
  const info = index.find((row) => row.id === id);
  const name = info ? presetDisplayName(info) : shortLabel(c.policy_name);
  const headline = c.ten_year_deficit_impact;
  const gdpShare = shareOfGdp(
    baseline().years,
    c.year_by_year.map((row) => ({ year: row.year, value: row.final_effect })),
  );
  const dyn = d.dynamic_adjusted_impact;
  const v = views(id);
  const estimates = publishedEstimates(id);
  const showEstimates = Boolean(estimates && estimates.estimates.length >= 2);
  const allParameters = file.derivation ? parameters() : [];
  const scoresDate = versionRef(manifest().scores_date, manifest().scores_fingerprint);
  const status = info?.status ?? null;
  // A score measured against something older never carries the current baseline's name.
  const measured = scoredAgainst(status);
  const modelIdentity = onItsBaseline(estimateIdentity(c, "model"), status);
  const dynamicIdentity = onItsBaseline(estimateIdentity(d, "model-dynamic"), status);
  const cite = citation({ title: name, identity: modelIdentity, path: `/explore/${id}`, scoresDate, site: siteUrl() });
  const lawNow = currentLawFigure(status, (other) => preset(other)?.conventional.ten_year_deficit_impact ?? null);
  const sameAs = status?.current_law?.same_as ?? null;
  const sameAsInfo = sameAs ? index.find((row) => row.id === sameAs) : null;
  const sameAsName = sameAs
    ? sameAsInfo
      ? presetDisplayName(sameAsInfo)
      : shortLabel(preset(sameAs)?.conventional.policy_name ?? sameAs)
    : null;
  const buildRow = buildCatalog().find((row) => row.build_id === id);
  const packageNote = buildPriceNote(
    buildRow,
    headline,
    money,
  );
  const description = plainDescription(c.policy_description);
  // Lead with what the policy does; the sponsor stays in the title as context (review task 05).
  const about = descriptionParts(description);
  const math = scoreMathRows(file.derivation);
  const opener = takeaway({
    c,
    dist: v?.distribution,
    status,
    currentLaw: lawNow,
    isPublished: info?.cbo_published !== false,
    source: info?.cbo_source,
  });
  const pubScore = publishedScore(info, c.credibility);
  const published = pubScore ? estimateIdentity({ ...c, cbo_source: pubScore.source }, "published") : null;
  const pubStage = publishedStage(info, c.credibility, c.budget_window);
  const sourceNote =
    pubScore && buildRow?.source_url ? updatedPageNote(buildRow.source_url, pubScore.source, pubScore.date) : null;
  const closest = closestFigures(c.credibility);
  const chkStage = checkStage(c.credibility);
  const guide = quoteGuide({
    name,
    modelBillions: headline,
    budgetWindow: modelIdentity.window,
    baseline: modelIdentity.baseline,
    tierKey: chkStage.tierKey,
    published: pubScore,
    pre2025Law: Boolean(status?.pre_2025_law),
    scoredAgainst: status?.scored_against,
    url: cite.url,
  });
  const why =
    pubScore && !status?.pre_2025_law
      ? explainDisagreement({
          pageValue: headline,
          pageWindow: c.budget_window,
          pageBaseline: measured ? modelIdentity.baseline : baselineName(c.baseline_vintage, status),
          scoredAgainst: measured,
          pageProjection: c.baseline_vintage,
          cred: c.credibility,
          producer: pubScore.source,
          miss: c.credibility?.own_row_policy_id ? missExplanations()?.rows[c.credibility.own_row_policy_id] : null,
        })
      : null;
  const other = otherPart(id, buildCatalog(), (part) => preset(part)?.conventional.ten_year_deficit_impact ?? null);
  const dynNote = d.dynamic_model ?? d.error_message ?? "";
  const jumps = jumpLinks({
    check: why ? "differ" : c.credibility ? "checked" : null,
    countries: Boolean(v?.tariffs),
    parts: Boolean(v?.parts),
    working: Boolean(file.derivation),
    otherEstimates: showEstimates,
    views: Boolean(v),
    limitations: Boolean(c.credibility?.limitations.length),
  });
  const scaleTarget = PRESET_NODE_MAP[id] ?? "several";
  const scaleCheckRef = extractScaleCheckReference(
    budgetAnatomy(),
    scaleTarget === "several" ? [] : [scaleTarget],
  );
  return (
    <div className="work">
      <header>
        <span className="eyebrow">{baselineEyebrow(c.budget_window, c.baseline_vintage, status)}</span>
        <h1>{name}</h1>
        <p className="params">
          <b>{about.params}</b> {about.design}
        </p>
        <p className="takeaway">
          <KeepYears text={opener} />
        </p>
        {status ? <LawStatusNote status={status} /> : null}
        <StaleLink scoresDate={scoresDate} />
      </header>

      <HowToRead bullets={READING_AIDS.explore({ tierKey: chkStage.tierKey, budgetWindow: c.budget_window })} />

      {status ? <CurrentLawAnswer status={status} figure={lawNow} vintage={c.baseline_vintage} sameAsName={sameAsName} /> : null}

      <div className="headline three">
        <div className={status?.pre_2025_law ? "stage pre2025" : "stage"}>
          <span className="q">
            {measured ? `Against ${measured}: ten-year deficit effect, conventional` : "Ten-year deficit effect, conventional"}
          </span>
          <span className={`v ${headline > 0 ? "adds" : "reduces"}`}>{money(headline)}</span>
          <EstimateTag identity={modelIdentity} />
          <span className="q">
            {capitalized(direction(headline))}
            {gdpShare === null ? "" : <KeepYears text={`, ${gdpShareLine(gdpShare, c.budget_window)}`} />}
          </span>
          {about.warning ? <span className="q figurewarning">{about.warning}</span> : null}
        </div>
        <div className="stage">
          <span className="q">{pubStage.kind === "published" ? pubStage.heading : "Published score"}</span>
          {pubStage.kind === "published" ? (
            <>
              <span className="pv">{pubStage.figure}</span>
              {published ? <EstimateTag identity={published} /> : null}
              {pubStage.date ? <span className="q">{pubStage.date}</span> : null}
              {pubStage.windowLine ? (
                <span className="q">
                  <KeepYears text={pubStage.windowLine} />
                </span>
              ) : null}
              {buildRow?.source_url ? (
                <span className="stagelinks">
                  <a href={buildRow.source_url}>Read the source</a>
                </span>
              ) : null}
              {sourceNote ? <span className="q">{sourceNote}</span> : null}
            </>
          ) : (
            <>
              <span className="q">{pubStage.line}</span>
              {closest.length ? (
                <span className="stagelinks">
                  <a href="#checked">{closestLabel(closest)}</a>
                </span>
              ) : null}
            </>
          )}
        </div>
        <div className="stage">
          <span className="q">How it was checked</span>
          {chkStage.badge ? (
            <>
              <span className="checktier">
                <span className="tierbadge" data-tier={chkStage.tierKey} title={FIGURE_TIERS[chkStage.tierKey].description}>
                  {chkStage.badge}
                </span>
              </span>
              {chkStage.line ? <span className="q">{chkStage.line}</span> : null}
              <span className="stagelinks">
                <a href={why ? "#why-differ" : "#checked"}>The check in full</a>
                {chkStage.benchHref ? <Link href={chkStage.benchHref}>Its row on Audit</Link> : null}
              </span>
            </>
          ) : (
            <span className="q">{chkStage.line}</span>
          )}
        </div>
      </div>

      <nav className="actions" aria-label="Proposal">
        {buildRow ? <a href={`/build?add=${id}`}>Add to package</a> : null}
        <a href={`/compare?ids=${id}`}>Compare</a>
        {adjustable(id) ? <a href={tailorHref(id) ?? "/tailor"}>Adjust in Tailor</a> : null}
        <a href={`/budget?preset=${id}`}>See it in the budget</a>
        <a href="#exports">Share</a>
        <a href="#cite">Cite</a>
      </nav>
      {buildRow ? null : (
        <p className="note">
          This proposal is not in Build&apos;s list, so it cannot be added to a package there.
        </p>
      )}
      {other ? (
        <p className="sentence">
          The {other.name} has <Link href={other.href}>a page of its own</Link>. {other.total}{" "}
          <a href={other.togetherHref}>Build adds them up</a>.
        </p>
      ) : null}

      <SectionNav links={jumps} />

      {why && pubScore ? (
        <WhyDiffer d={why} producer={pubScore.source}>
          {c.credibility ? (
            <CheckNotes id="checked" cred={c.credibility} published={about.published} build={packageNote} />
          ) : null}
        </WhyDiffer>
      ) : (
        <>
          <Checked
            id="checked"
            heading="The check"
            cred={c.credibility}
            point={headline}
            window={c.budget_window}
            measured={measured}
            baseline={c.baseline_vintage}
            published={published}
            estimate={about.published}
          />
          {packageNote ? <p className="note">{packageNote}</p> : null}
        </>
      )}
      {why && workedHref(id) ? (
        <p className="note workedlink">
          <Link href={workedHref(id)!}>Work through this comparison step by step</Link>, with a prediction to make
          first, text to quote and a brief for reporters.
        </p>
      ) : null}

      <div className="scorecontext">
        <ScaleCheck
          tenYearBillions={headline}
          reference={scaleCheckRef}
          target={scaleTarget}
          quiet={quietYears(c.year_by_year)}
          presetId={id}
          showLink={false}
        />

        <div className="dynline">
          <span className="q">
            Optional scenario, with economic feedback and interest on the debt:{" "}
            <strong className="dynv">{dyn === null ? "Not available" : money(dyn)}</strong>
            {dynNote ? ` · ${dynNote}` : ""}
          </span>
          <EstimateTag identity={dynamicIdentity} />
        </div>

        {math.length ? (
          <details className="scoremath" id="math">
            <summary>Show the math</summary>
            <p className="note">
              Ten-year totals, {c.budget_window}. Every row uses deficit signs: negative reduces the deficit, positive adds to it.
            </p>
            <table className="sheet words">
              <tbody>
                {math.map((row) => (
                  <tr key={row.label} className={row.kind === "total" ? "mathtotal" : undefined}>
                    <th scope="row">{row.label}</th>
                    <td className="num">{money(row.value)}</td>
                    <td>{row.note}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="note">
              <a href="#working">The working</a>, further down, traces each step to its parameters.
            </p>
          </details>
        ) : null}
      </div>

      <section className="chart" id="year-by-year">
        <div className="head">
          <h2>Year by year</h2>
          <EstimateTag identity={modelIdentity} />
        </div>
        <YearChart
          plotId="year-chart"
          rows={c.year_by_year.map((row) => ({ year: row.year, value: row.final_effect }))}
          label={`Annual deficit effect of ${name}, ${c.budget_window}`}
        />
        {sameEveryYear(c.year_by_year) ? <p className="note">{SAME_EVERY_YEAR_NOTE}</p> : null}
        <YearTable c={c} d={d} />
        <p className="foot" id="exports">
          <a href={`/explore/${id}/csv`} download>
            Download CSV
          </a>
          <ChartActions
            chartId="year-chart"
            title={name}
            identity={identityLine(modelIdentity)}
            site={`Fiscal Policy Calculator, ${siteUrl().replace(/^https?:\/\//, "")}/explore/${id}`}
            scoresDate={scoresDate}
          />
        </p>
      </section>

      {v?.tariffs ? <TariffSplit split={v.tariffs} id="by-country" /> : null}
      {v?.parts ? <BillParts parts={v.parts} id="parts" /> : null}

      <Working derivation={file.derivation} parameters={allParameters} />

      {showEstimates && estimates ? (
        <HouseStrip
          estimates={estimates}
          modelBillions={headline}
          budgetWindow={c.budget_window}
          tierKey={chkStage.tierKey}
          lawVintage={calculatorLawVintage(status)}
          comparison={status?.pre_2025_law ? null : pubScore}
          id="other-estimates"
        />
      ) : null}

      <BaselineChart
        id="baseline"
        years={baseline().years}
        effects={c.year_by_year.map((row) => ({ year: row.year, value: row.final_effect }))}
        headline={headline}
        note={baselineGapNote(status, c.baseline_vintage)}
      />

      {v ? (
        <ResultSections
          views={v}
          conventional={modelIdentity}
          dynamic={dynamicIdentity}
          derivation={file.derivation}
          collapseWhenUncovered
        />
      ) : null}

      {c.credibility?.limitations.length ? (
        <section className="chart" id="limitations">
          <h2>Limitations</h2>
          <ul className="marked">
            {c.credibility.limitations.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </section>
      ) : null}

      <CiteBlock cite={cite} guide={guide} id="cite" />
    </div>
  );
}
