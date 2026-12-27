"use client";
// Build: tick policies, see the package's ten-year list-price total. State lives
// in ?policies=, the same parameter the Streamlit app's share links use.
import { useEffect, useRef, useState } from "react";
import { PackageSummary } from "@/components/PackageSummary";
import { EstimateTag } from "@/components/EstimateTag";
import { FigureBar } from "@/components/FigureBar";
import { KeepYears } from "@/components/KeepYears";
import { areaNote, areaTitle } from "@/lib/areas";
import { cleanLabel, money, shortLabel } from "@/lib/format";
import { ARCHIVED_AREA, chipWorthy, isArchived } from "@/lib/lawStatus";
import { LawChip } from "@/components/LawStatus";
import type { EstimateIdentity } from "@/lib/identity";
import { addToPackage, besideListPrice, covered, currentLawNotes, currentLawPackage, fromQuery, listPriceStatus, philosophyResult, philosophyTotal, publishedYearsNote, searchRows, setAside, tickedFor, undoReplacement, type Replacement } from "@/lib/package";
import type { BuildRow, ValuesArchetype } from "@/lib/types";
import { CiteBlock } from "@/components/CiteBlock";
import { useFlash } from "@/components/ChartActions";
import { pngText } from "@/lib/chartpng";
import { identityLine, lineBesideBadge, tierBadge } from "@/lib/identity";
import { packageCsv, packageSvg } from "@/lib/packageExport";
import { packageBrief } from "@/lib/packageBrief";
import { basisName, estimateNotes, oldConventionDiffers, onListPrices, onPackageBaseline, packageEstimate, parseBasis, totalKind, type Basis, type PackageEstimate } from "@/lib/packageEstimate";
import { calculatorTotal, interactionNotes, tierSentence, type PackageJoint } from "@/lib/packageJoint";
import { publishedText } from "@/lib/publishedRange";
import { copyText, renderPng, saveBlob } from "@/lib/pngdraw";
import { packageSolvency, type SSData } from "@/lib/socialSecurity";
import { citation, longDate, monthYear, withVersion } from "@/lib/share";
import type { ScaleCheckReference } from "@/lib/scaleCheck";

export function PackageBuilder({
  rows,
  calculator,
  identities,
  packageIdentity,
  calculatorIdentity = null,
  baselineVintage = "",
  archetypes = [],
  tiers = {},
  joint = null,
  socialSecurity = null,
  budgetWindow = "",
  scoresDate = "",
  site = "",
  scaleCheckRef = null,
  budgetOverlayIds,
}: {
  rows: BuildRow[];
  /** The calculator's ten-year conventional score by build id, where it scores the policy. */
  calculator: Record<string, number>;
  /** Each row's tags: for its list price, and for the calculator's own score where there is one. */
  identities: Record<string, { listed: EstimateIdentity; model: EstimateIdentity | null }>;
  /** The tag for the sum of list prices. */
  packageIdentity: EstimateIdentity;
  /** The tag for the calculator's own total. */
  calculatorIdentity?: EstimateIdentity | null;
  /** The calculator's baseline, e.g. February 2026. */
  baselineVintage?: string;
  archetypes?: ValuesArchetype[];
  /** Each scored row's validation tier, for the calculator total's tier sentence. */
  tiers?: Record<string, string>;
  /** package-joint.json: interaction channels and measured overlaps. Without it, no second total. */
  joint?: PackageJoint | null;
  /** The trust fund ledger's inputs, for what the package does to Social Security. */
  socialSecurity?: SSData | null;
  /** The calculator's budget window, e.g. FY2026-2035. */
  budgetWindow?: string;
  /** manifest.json's scores_date, stamped on every link this page hands out as v=. */
  scoresDate?: string;
  /** The site origin, for the citation and the exports. */
  site?: string;
  /** Small reference-year budget benchmarks for the inline scale check. */
  scaleCheckRef?: ScaleCheckReference | null;
  /** Build ids that have a calculator conventional year-by-year path for /budget overlays. */
  budgetOverlayIds?: string[];
}) {
  const [selected, setSelected] = useState<string[]>([]);
  const [philosophy, setPhilosophy] = useState<ValuesArchetype | null>(null);
  const [ready, setReady] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [change, setChange] = useState<Replacement | null>(null);
  // The selected basis lives in ?basis= so a refresh, a new tab or a copied link keeps it (task 02).
  const [basis, setBasis] = useState<Basis | null>(null);
  const [legacyLink, setLegacyLink] = useState(false);
  const [query, setQuery] = useState("");
  const [archiveOpen, setArchiveOpen] = useState(false);
  const noticeRef = useRef<HTMLParagraphElement>(null);
  const nameOf = (policyId: string) => shortLabel(rows.find((r) => r.build_id === policyId)?.label ?? policyId);

  /** The sentence for a tick that pushed policies out: alternatives swap, a broader policy contains. */
  function replacementNotice(r: Replacement): string {
    const row = rows.find((x) => x.build_id === r.added);
    const names = r.dropped.map(nameOf).join(" and ");
    if (row && r.dropped.every((id) => row.subsumes.includes(id))) {
      return `${nameOf(r.added)} includes ${names}, so ${r.dropped.length === 1 ? "it was" : "they were"} taken out.`;
    }
    return `Replaced ${names} with ${nameOf(r.added)}, because they are alternatives.`;
  }

  function announce(r: Replacement | null) {
    setChange(r);
    setNotice(r ? replacementNotice(r) : null);
  }

  // Focus follows a replacement notice, so a keyboard or screen-reader user hears it and can reach Undo.
  useEffect(() => {
    if (change) noticeRef.current?.focus();
  }, [change]);

  /**
   * A philosophy's package was chosen on list prices and the calculator leaves some of
   * its policies out, so it leads with the list prices until the reader switches.
   */
  function loadPhilosophy(a: ValuesArchetype, chosen: Basis | null = null) {
    setPhilosophy(a);
    setSelected(fromQuery(rows, a.picks.map((p) => p.policy_id).join(",")));
    setBasis(chosen ?? "list");
    setLegacyLink(false);
    announce(null);
  }

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const fromUrl = parseBasis(params.get("basis"));
    setBasis(fromUrl);
    // A shared package link made before the basis was recorded.
    setLegacyLink(!fromUrl && Boolean(params.get("policies")));
    // ?values=<id> is the app's share link for a philosophy; it resolves to its package.
    const a = archetypes.find((x) => x.id === params.get("values"));
    const add = params.get("add");
    if (a && !params.get("policies") && !add) {
      loadPhilosophy(a, fromUrl);
    } else {
      const stored = readStored();
      let base = fromQuery(rows, params.get("policies") ?? stored);
      if (add) {
        const result = addToPackage(rows, base, add);
        if (result.replaced.length) announce({ added: add, dropped: result.replaced });
        base = result.selected;
      }
      setSelected(base);
    }
    setReady(true);
  }, [rows, archetypes]);


  const inside = covered(rows, selected);
  // Everything that adds up reads the package against current law (review task 01):
  // an archived row is $0, swapped for its current-law twin, or left unscored.
  const law = currentLawPackage(rows, selected);
  const counted = law.ids;
  const lawNotes = currentLawNotes(rows, law);
  const notes = joint ? interactionNotes(rows, counted, joint) : [];
  // One selected estimate drives every output below (review task 02).
  const estimate = packageEstimate({
    rows,
    selected,
    law,
    lawNotes,
    calculator,
    joint,
    tiers,
    basis,
    budgetWindow,
    baseline: baselineVintage ? `CBO ${baselineVintage} baseline` : "",
    snapshot: scoresDate,
  });
  const calculatorTag = calculatorIdentity && onPackageBaseline(calculatorIdentity, estimate);
  const listTag = onListPrices(packageIdentity, estimate);
  useEffect(() => {
    if (!ready) return;
    writeStored(selected.join(","));
    const url = new URL(window.location.href);
    url.searchParams.delete("policies");
    url.searchParams.delete("values");
    url.searchParams.delete("add");
    url.searchParams.delete("basis");
    const rest = url.searchParams.toString();
    // Ids are [a-z0-9-], so the list needs no encoding; keep the commas readable.
    let query = [rest, selected.length ? `policies=${selected.join(",")}` : "", selected.length ? `basis=${estimate.basis}` : ""]
      .filter(Boolean)
      .join("&");
    if (scoresDate) query = withVersion(`?${query}`, scoresDate).slice(1);
    window.history.replaceState(null, "", `${url.pathname}${query ? `?${query}` : ""}${url.hash}`);
  }, [selected, ready, scoresDate, estimate.basis]);

  const calc = joint ? calculatorTotal(rows, counted, calculator, joint, tiers, 1) : null;
  const tierLine = calc ? tierSentence(calc.tiers) : null;
  const migration =
    legacyLink && oldConventionDiffers(counted, calculator, estimate.basis)
      ? `Links made before 12 December 2026 led this package with ${estimate.basis === "calculator" ? "the sum of list prices" : "the calculator's total"}. It now leads with ${estimate.basis === "calculator" ? "the calculator's own total" : "the list prices"}; both are shown, and you can switch.`
      : null;
  const shown = searchRows(rows, query);
  const areas = [...new Set(shown.map((r) => r.area))];
  // Archived policies are in no total, so they stay folded until a search or a link asks for one.
  const archived = rows.filter((r) => isArchived(r.status));
  const archiveNeeded = query.trim() !== "" || archived.some((r) => selected.includes(r.build_id));
  // The figures that the total can add up are in color. An empty package will lead with the calculator's scores.
  const lead: Basis = counted.length ? estimate.basis : "calculator";
  // The bars share one scale, set by the policies that a total can hold.
  const scale = Math.max(
    ...rows.filter((r) => !isArchived(r.status)).flatMap((r) => [Math.abs(r.score), Math.abs(calculator[r.build_id] ?? 0)]),
  );
  const label = (id: string) => cleanLabel(rows.find((r) => r.build_id === id)?.label ?? id);

  function toggle(id: string) {
    if (selected.includes(id)) {
      const left = selected.filter((x) => x !== id);
      if (left.length) setSelected(left);
      else clear();
      announce(null);
      return;
    }
    const result = addToPackage(rows, selected, id);
    setSelected(result.selected);
    announce(result.replaced.length ? { added: id, dropped: result.replaced } : null);
  }

  /** Take one line of the panel out: the policy, or the archived one that it stands in for. */
  function remove(id: string) {
    const out = tickedFor(selected, law, id);
    const left = selected.filter((x) => !out.includes(x));
    if (left.length) setSelected(left);
    else clear();
    announce(null);
  }

  function undo() {
    if (!change) return;
    setSelected(undoReplacement(rows, selected, change));
    setChange(null);
    setNotice(`Put back ${change.dropped.map(nameOf).join(" and ")}.`);
  }

  function clear() {
    setSelected([]);
    // An empty package has no total to keep, so the next one starts on the default.
    setBasis(null);
    announce(null);
  }

  const edited =
    philosophy !== null &&
    [...philosophy.picks.map((p) => p.policy_id)].sort().join(",") !== [...selected].sort().join(",");

  return (
    <>
    <div className="builder">
      {archetypes.length ? (
        <section className="values">
          <h2>Start from your values</h2>
          <p className="note">
            Pick a philosophy, and the calculator ticks a package to match. Then edit it in the list below.
          </p>
          <div className="cards">
            {archetypes.map((a) => (
              <button
                key={a.id}
                type="button"
                className={`card${philosophy?.id === a.id ? " on" : ""}`}
                aria-pressed={philosophy?.id === a.id}
                onClick={() => loadPhilosophy(a)}
              >
                <b>{a.name}</b>
                <span>{a.one_line}</span>
              </button>
            ))}
          </div>
          {philosophy ? (
            <div className="whys" aria-live="polite">
              <p className="shortresult">
                <b>{philosophy.name}:</b> {philosophyResult(philosophy)}
                {edited ? " You have since edited the list below." : ""}
              </p>
              <details>
                <summary>Why these choices?</summary>
                <p className="note">{philosophy.chips.join(" · ")}</p>
                <p>
                  The choice is mechanical. Each policy carries tags for who pays, the size of government, the cost to
                  growth and the generations it falls on, so the same values always give the same package. The
                  choice uses list prices, so the total leads with them.
                </p>
                <p>{philosophyTotal(philosophy)}</p>
                <ol>
                  {philosophy.picks.map((p) => (
                    <li key={p.policy_id}>
                      <span className="whyname">
                        {cleanLabel(p.label)}{" "}
                        <span className={`fig ${p.score > 0 ? "adds" : "reduces"}`}>{money(p.score)}</span>
                        {identities[p.policy_id] ? (
                          <>
                            {" "}
                            <EstimateTag identity={identities[p.policy_id].listed} short />
                          </>
                        ) : null}
                      </span>
                      <small>{p.why}</small>
                    </li>
                  ))}
                </ol>
                <p className="note">
                  To judge who pays, I compare the highest-income fifth&apos;s share of a policy&apos;s cost with its share
                  of all income after taxes. The second share depends on who is counted. It is{" "}
                  <a href="https://www.cbo.gov/publication/58353">48% among households</a> (CBO, 2019),{" "}
                  <a href="https://home.treasury.gov/system/files/131/The-Cost-and-Distribution-of-Extending-Expiring-Provisions-of-TCJA-01102025.pdf">
                    56% among families
                  </a>{" "}
                  (Treasury, 2025) and about 60% among the tax returns in my own tables. A cost falls on higher-income
                  households when the first share is at least five points larger. The five points are my own choice.
                </p>
              </details>
            </div>
          ) : null}
        </section>
      ) : null}
      <div className="buildlistwrap">
        <a className="skip inlineskip" href="#your-package">
          Skip the list to your package
        </a>
        <div className="exploretools">
          <label className="search">
            <span className="sr-only">Find a policy</span>
            <input
              type="search"
              placeholder="Find a policy, e.g. tariff, Medicare"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
          </label>
          <p className="note">
            <span aria-live="polite">
              {shown.length === rows.length ? `${rows.length} policies.` : `${shown.length} of ${rows.length} policies.`}
              {shown.length === 0 ? " Nothing matches. Try a shorter word." : null}
            </span>{" "}
            The first figure is the calculator&apos;s own score. The list price is a published score where I found one.
            The total adds up the figures in color.
          </p>
        </div>
        <ul className="presetlist explorelist buildlist" data-lead={lead}>
          <li className="explorehead" aria-hidden="true">
            <span>Policy</span>
            <span className="figlabel scoredcol">
              {calculatorIdentity ? <EstimateTag identity={calculatorIdentity} short /> : "calc."}
            </span>
            <span className="figlabel listcol">List price</span>
          </li>
          {areas.flatMap((area) => [
            <li key={area} className="exploresection">
              <h2>{areaTitle(area)}</h2>
            </li>,
            areaNote(area) ? (
              <li key={`${area} note`} className="explorenote">
                <p className="note">{areaNote(area)}</p>
              </li>
            ) : null,
            area === ARCHIVED_AREA && !archiveNeeded ? (
              <li key={`${area} button`} className="explorenote more">
                <button type="button" aria-expanded={archiveOpen} onClick={() => setArchiveOpen((v) => !v)}>
                  {archiveOpen ? "Hide" : "Show"} the {archived.length} archived policies
                </button>
              </li>
            ) : null,
            ...shown
              .filter((r) => r.area === area && (area !== ARCHIVED_AREA || archiveNeeded || archiveOpen))
              .map((r) => (
                <PolicyRow
                  key={r.build_id}
                  row={r}
                  ticked={selected.includes(r.build_id)}
                  includedIn={inside.has(r.build_id) ? label(inside.get(r.build_id)!) : null}
                  score={calculator[r.build_id] ?? null}
                  scale={isArchived(r.status) ? null : scale}
                  tags={identities[r.build_id]}
                  onToggle={() => toggle(r.build_id)}
                />
              )),
          ])}
        </ul>
      </div>
      <PackageSummary
        ref={noticeRef}
        estimate={estimate}
        packageIdentity={listTag}
        calculatorIdentity={calculatorTag}
        onBasis={(b) => {
          setBasis(b);
          setLegacyLink(false);
        }}
        migration={migration}
        tierLine={tierLine}
        target={
          philosophy
            ? { name: philosophy.name, gapBillions: philosophy.gap_billions, pctGdp: philosophy.target_pct_gdp }
            : null
        }
        notice={notice}
        canUndo={change !== null}
        onUndo={undo}
        onClear={clear}
        onRemove={remove}
        aside={setAside(rows, law)}
        interactions={notes}
        solvency={socialSecurity ? packageSolvency(socialSecurity, counted) : null}
        scaleCheckRef={scaleCheckRef}
        budgetOverlayIds={budgetOverlayIds ?? Object.keys(calculator)}
      />
    </div>
    {selected.length && totalKind(estimate) !== "none" ? (
      <PackageExports
        rows={rows}
        estimate={estimate}
        calculator={calculator}
        identity={(estimate.basis === "calculator" ? calculatorTag : null) ?? listTag}
        notes={notes}
        scoresDate={scoresDate}
        site={site}
      />
    ) : null}
    </>
  );
}

/** The package as a CSV, a PNG and a citation, each drawn from the selected estimate. */
function PackageExports({
  rows,
  estimate,
  calculator,
  identity,
  notes,
  scoresDate,
  site,
}: {
  rows: BuildRow[];
  estimate: PackageEstimate;
  calculator: Record<string, number>;
  /** The tag of the selected total, for the citation and the picture. */
  identity: EstimateIdentity;
  /** Interaction sentences, which travel with either total. */
  notes: string[];
  scoresDate: string;
  site: string;
}) {
  const [pngNote, flashPng] = useFlash(4000);
  const [linkNote, flashLink] = useFlash();
  const [briefNote, flashBrief] = useFlash();
  const selected = estimate.selected;
  // The link reopens the package as ticked, on the same basis.
  const path = `/build?policies=${selected.join(",")}&basis=${estimate.basis}`;
  const link = withVersion(`${site}${path}`, scoresDate);
  const count = `${selected.length} ${selected.length === 1 ? "policy" : "policies"}`;
  const name = basisName(estimate);
  const title = `A package of ${count} (${name.charAt(0).toLowerCase()}${name.slice(1)}: ${money(Math.round(estimate.value * 10) / 10)})`;
  const cite = citation({ title, identity, path, scoresDate, site });
  const stem = `package-${selected.length}-${estimate.basis}`;
  const carried = [...estimateNotes(estimate), ...notes];
  // A paragraph to paste: signed amount, direction, terms, producer, key caveat, stable link (task 07).
  const brief = packageBrief(estimate, { link, dated: scoresDate ? longDate(scoresDate) : "today" });

  function downloadCsv() {
    const text = packageCsv(rows, estimate, calculator, {
      link,
      dated: scoresDate ? longDate(scoresDate) : "",
      notes,
    });
    saveBlob(new Blob([text], { type: "text/csv;charset=utf-8" }), `${stem}.csv`);
  }

  async function downloadPng() {
    try {
      const style = getComputedStyle(document.documentElement);
      const read = (name: string, fallback: string) => style.getPropertyValue(name).trim() || fallback;
      const width = 640;
      const { svg, height } = packageSvg(estimate, width, {
        ink: read("--ink", "#1b1b1a"),
        muted: read("--muted", "#5f5c55"),
        rule: read("--rule", "#dcd9d0"),
        adds: read("--s2", "#b14c28"),
        reduces: read("--s1", "#1f5e7a"),
        paper: read("--paper", "#fbfaf6"),
      });
      const host = site.replace(/^https?:\/\//, "");
      const blob = await renderPng(svg, width, height, pngText(title, identityLine(identity), `Fiscal Policy Calculator, ${host}/build`, carried.join(" ")));
      saveBlob(blob, `${stem}.png`);
    } catch {
      flashPng("Could not render the chart");
    }
  }

  return (
    <section className="packageexports" id="exports" aria-labelledby="exports-head">
      <h2 id="exports-head">Take the package with you</h2>
      <p className="note">
        The CSV, the picture, the link and the citation all carry the total this page leads with, under the name
        &ldquo;{basisName(estimate)}&rdquo; and with the same notes.
        {estimate.other ? " The CSV also lists the other total, marked as not the selected one." : null}{" "}
        &ldquo;Copy brief&rdquo; gives you a paragraph to paste: the total and what it does to the deficit, its years and
        baseline, who produced it, the main caveat and a link that reopens these exact figures.
      </p>
      <p className="foot">
        <button type="button" onClick={downloadCsv}>
          Download CSV
        </button>
        <button type="button" onClick={() => void downloadPng()}>
          {pngNote || "Download PNG"}
        </button>
        <button type="button" onClick={() => void copyText(link).then(() => flashLink("Copied"))}>
          {linkNote || "Copy link"}
        </button>
        <button type="button" onClick={() => void copyText(brief).then(() => flashBrief("Copied"))}>
          {briefNote || "Copy brief"}
        </button>
        <span className="sr-only" aria-live="polite">
          {pngNote || linkNote || briefNote}
        </span>
      </p>
      <CiteBlock cite={cite} />
    </section>
  );
}

// localStorage can be missing or throw (private windows, blocked site data);
// the package then lives only in the URL, as it did before.
const STORE_KEY = "fpc-package";

function readStored(): string | null {
  try {
    return window.localStorage.getItem(STORE_KEY);
  } catch {
    return null;
  }
}

function writeStored(value: string): void {
  try {
    window.localStorage.setItem(STORE_KEY, value);
  } catch {
    // Nothing to do: the URL still carries the package.
  }
}

/**
 * One policy: a box to tick, its two figures side by side, and where the list price comes from. The whole row
 * ticks it. A screen reader hears the policy's name, then the two figures.
 */
function PolicyRow({
  row: r,
  ticked,
  includedIn,
  score,
  scale,
  tags,
  onToggle,
}: {
  row: BuildRow;
  ticked: boolean;
  /** The broader policy in the package that already contains this one. */
  includedIn: string | null;
  /** The calculator's own ten-year score, where it has one. */
  score: number | null;
  /** The figure that a full bar stands for. Null on an archived row, whose figures are in no total. */
  scale: number | null;
  tags?: { listed: EstimateIdentity; model: EstimateIdentity | null };
  onToggle: () => void;
}) {
  const id = r.build_id;
  const ownPrice = listPriceStatus(r) === "calculator";
  const badge = tags?.model ? tierBadge(tags.model) : null;
  const beside = score === null || ownPrice ? null : besideListPrice(r, score, tags);
  return (
    <li className={includedIn || scale === null ? "buildrow uncounted" : "buildrow"}>
      <label>
        <input
          type="checkbox"
          aria-labelledby={`${id}-name`}
          aria-describedby={`${id}-score ${id}-price`}
          checked={ticked || Boolean(includedIn)}
          disabled={Boolean(includedIn)}
          onChange={onToggle}
        />
        <span className="buildname">
          <span id={`${id}-name`}>{shortLabel(r.label)}</span>
          {chipWorthy(r.status) ? (
            <>
              {" "}
              <LawChip status={r.status} />
            </>
          ) : null}
        </span>
        <small className="buildnote">
          {ownPrice ? (
            "My own score, because I found no published one"
          ) : (
            <>
              {r.source_url && score === null ? <a href={r.source_url}>{r.source}</a> : r.source}
              {r.source_date ? `, ${monthYear(r.source_date)}` : ""}
              <KeepYears text={publishedYearsNote(r.source, tags?.listed)} />
              {r.cbo_range ? `, the smaller end of a range, ${publishedText(r.score, r.cbo_range)}` : ""}
            </>
          )}
          {beside ? (
            <>
              {" · "}
              <span className={beside.far ? "differs" : undefined}>{beside.text}</span>
            </>
          ) : null}
          {includedIn ? ` · included in ${includedIn}` : ""}
        </small>
        <span className="figcell scoredcol" id={`${id}-score`} title={tags?.model ? lineBesideBadge(tags.model) : undefined}>
          {score === null ? (
            <span className="fig none">not scored</span>
          ) : (
            <>
              <span className={`fig ${score > 0 ? "adds" : "reduces"}`}>
                <span className="sr-only">Calculator: </span>
                {money(score)}
              </span>
              {scale ? <FigureBar value={score} scale={scale} /> : null}
            </>
          )}
          {badge ? (
            <span className="tierbadge" data-tier={badge.key} title={badge.title}>
              {badge.label}
            </span>
          ) : null}
        </span>
        <span className="figcell listcol" id={`${id}-price`} title={tags ? lineBesideBadge(tags.listed) : undefined}>
          <span className={`fig ${r.score > 0 ? "adds" : "reduces"}`}>
            <span className="sr-only">List price: </span>
            {money(r.score)}
          </span>
          {scale ? <FigureBar value={r.score} scale={scale} /> : null}
        </span>
        {score === null ? null : (
          <a className="builddetails" href={`/explore/${id}`} aria-label={`Details of ${shortLabel(r.label)}`}>
            Details
          </a>
        )}
      </label>
    </li>
  );
}
