// The Compare page's body: one card per proposal, each with a small multiple on
// the shared axis, then the difference line or the sentence saying why there is
// none. Server-rendered from site_data; only the picker needs JavaScript.
import { Fragment, type ReactNode } from "react";
import Link from "next/link";
import { ChangeLink } from "@/components/ChangeLink";
import { CompareChart } from "@/components/CompareChart";
import { EstimateTag } from "@/components/EstimateTag";
import { KeepYears } from "@/components/KeepYears";
import { ILLUSTRATIVE_CHIP_NOTE } from "@/lib/areas";
import { compareHref, difference, sharedAxis, toggleId, type CompareItem } from "@/lib/compare";
import { gdpShareLine } from "@/lib/baseline";
import { capitalized, direction, money, uncapitalized } from "@/lib/format";
import type { EstimateIdentity } from "@/lib/identity";
import { chipWorthy } from "@/lib/lawStatus";
import { publishedText, type PublishedRange } from "@/lib/publishedRange";
import type { LawStatus, MissExplanationRow } from "@/lib/types";
import { MissDisclosure } from "@/components/audit/MissDisclosure";
import { LawChip } from "@/components/LawStatus";

/** Why a card's benchmark row misses, from the owner-approved explanations only. */
export type CardGap = {
  /** Cause labels, in the approved order, without repeats. */
  drivers: string[];
  /** The row's gap kinds in plain words ("Different scoring rules and different economics"), or "" when none are tagged. */
  kinds: string;
  miss: MissExplanationRow;
  /** The row on Audit. */
  href: string;
  /** The check's own figure, as a sentence, when it covers other years or terms than the card; "" otherwise. */
  check: string;
};

/** Compact like-for-like comparison block shown on the home preview card. */
export type CardComparison = {
  differs: boolean;
  window: string;
  headline: number;
  publishedValue: number;
  publishedRange: PublishedRange | null;
  source: string;
  date: string | null;
  publishedWindow: string;
  scoredWindow: string;
  sameCheckYears: boolean | null;
  matchedValue: number | null;
  gapPct: number | null;
  scopeDiffers: boolean;
  whyHref: string;
};

export type CompareCard = {
  item: CompareItem;
  /** The preset's legal status; missing on cards built before it was exported. */
  status?: LawStatus | null;
  /** True for an illustrative, unfitted reconstruction (model readiness, apart from the benchmark tier). */
  illustrative?: boolean;
  calculator: EstimateIdentity;
  published: { value: number; range: PublishedRange | null; identity: EstimateIdentity; date: string | null } | null;
  /** The ten-year figure as a percent of GDP over the same years; null when the windows differ. */
  gdpShare?: number | null;
  gap?: CardGap | null;
  /** Compact like-for-like lines for the home preview variant. */
  comparison?: CardComparison | null;
  /** True when the preset page has a #working derivation section. */
  hasWorking?: boolean;
  /** True when the preset is in Build's catalog and can be added to a package. */
  inBuild?: boolean;
};

/** The tier and what it means, without saying the tier twice when the limitation already opens with it. */
function checkedAs(identity: EstimateIdentity): string {
  const tier = identity.tierLabel || "not benchmarked";
  const limit = identity.limitation.trim();
  if (!limit) return `${tier}.`;
  if (limit.toLowerCase().startsWith(tier.toLowerCase())) return limit;
  return `${tier}. ${limit}`;
}

function HomeLikeForLike({ c }: { c: CardComparison }) {
  const pubFig = publishedText(c.publishedValue, c.publishedRange);
  const pubCite = c.date ? `${c.source}, ${c.date}` : c.source;
  if (!c.differs) {
    return (
      <div className="comparelfl">
        <p>
          Published{c.publishedWindow ? <KeepYears text={`, ${c.publishedWindow}`} /> : null}:{" "}
          <span className="fig">{pubFig}</span> ({pubCite})
        </p>
        {c.gapPct !== null ? (
          <p>
            This calculator: {c.gapPct.toFixed(1)}% from it · <Link href={c.whyHref}>Why they differ</Link>
          </p>
        ) : null}
      </div>
    );
  }
  const onTerms =
    c.sameCheckYears === false && c.scoredWindow
      ? `on ${c.scoredWindow}`
      : c.scopeDiffers
        ? "on their years"
        : "on their terms";
  return (
    <div className="comparelfl">
      <p>
        Today&apos;s law, <KeepYears text={c.window} />: <span className="fig">{money(c.headline)}</span> (this
        calculator)
      </p>
      <p>
        Published{c.publishedWindow ? <KeepYears text={`, ${c.publishedWindow}`} /> : null}:{" "}
        <span className="fig">{pubFig}</span> ({pubCite})
      </p>
      {c.matchedValue !== null && c.gapPct !== null ? (
        <p>
          This calculator <KeepYears text={onTerms} />: <span className="fig">{money(c.matchedValue)}</span>,{" "}
          {c.gapPct.toFixed(1)}% from it
          {c.scopeDiffers ? " (different policy)" : null} · <Link href={c.whyHref}>Why they differ</Link>
        </p>
      ) : (
        <p>
          <Link href={c.whyHref}>Why they differ</Link>
        </p>
      )}
    </div>
  );
}

/**
 * Cards side by side. `buildHref`, when given, opens the same proposals as one
 * package in Build, so the standalone-figures caveat under the cards has a next step.
 * `removable` is false on the home page, whose pair is chosen, so a card there can't be taken away.
 * `variant="home"` renders a compact preview for the home page (shorter chart,
 * like-for-like lines, no "Checked as" or long "Why the gap" text).
 */
export function Compare({
  cards,
  buildHref = null,
  removable = true,
  variant = "full",
  head = null,
  secondControl = null,
}: {
  cards: CompareCard[];
  buildHref?: string | null;
  removable?: boolean;
  variant?: "full" | "home";
  /** Optional header cell placed above the first card in the home grid. */
  head?: ReactNode;
  /** Optional control placed directly before the second card in DOM order (above it on a phone, in row 1 col 2 on desktop). */
  secondControl?: ReactNode;
}) {
  const items = cards.map((card) => card.item);
  const ids = items.map((item) => item.id);
  const axis = sharedAxis(items);
  const diff = difference(items);
  const isHome = variant === "home";
  return (
    <>
      <div className={`comparegrid n${cards.length}${isHome ? " home" : ""}`}>
        {head ? <div className="homecomparehead">{head}</div> : null}
        {cards.map(({ item, status, illustrative, calculator, published, gdpShare, gap, comparison, hasWorking, inBuild }, index) => (
          <Fragment key={item.id}>
            {index === 1 && secondControl ? <div className="homecompareswap">{secondControl}</div> : null}
            <section className="comparecard chart" aria-labelledby={`cmp-${item.id}`}>
              <div className="head">
                <h2 id={`cmp-${item.id}`}>
                  <Link href={`/explore/${item.id}`}>{item.name}</Link>
                </h2>
                {illustrative ? (
                  <span className="tierbadge illustrativechip" title={ILLUSTRATIVE_CHIP_NOTE}>
                    Illustrative
                  </span>
                ) : null}
                {chipWorthy(status) ? <LawChip status={status} /> : null}
              </div>
              <div className="stage">
                <span className="q">Ten-year deficit effect, conventional</span>
                <span className={`v ${item.tenYear > 0 ? "adds" : "reduces"}`}>{money(item.tenYear)}</span>
                <EstimateTag identity={calculator} />
                <span className="q">
                  {capitalized(direction(item.tenYear))}
                  {gdpShare === null || gdpShare === undefined ? "" : <KeepYears text={`, ${gdpShareLine(gdpShare, item.window)}`} />}
                </span>
              </div>
              <CompareChart
                years={item.years}
                lo={axis.lo}
                hi={axis.hi}
                ticks={axis.ticks}
                label={`Annual deficit effect of ${item.name}, ${item.window}, on the axis shared by every proposal on this page`}
              />
              {isHome ? (
                comparison ? (
                  <HomeLikeForLike c={comparison} />
                ) : (
                  <div className="comparelfl">
                    <p>I have no published score to set beside it.</p>
                  </div>
                )
              ) : (
                <dl className="comparefacts">
                  <dt>Published</dt>
                  <dd>
                    {published ? (
                      <>
                        <span className="fig">{publishedText(published.value, published.range)}</span>{" "}
                        <EstimateTag identity={published.identity} />
                        {published.date ? <span className="tag"> {published.date}</span> : null}
                        <span className="tag"> · {direction(published.value)}</span>
                      </>
                    ) : (
                      "I have no published score to set beside it."
                    )}
                  </dd>
                  <dt>Checked as</dt>
                  <dd>{capitalized(checkedAs(calculator))}</dd>
                  {gap ? (
                    <>
                      <dt>Why the gap</dt>
                      <dd>
                        {gap.kinds ? `${gap.kinds}: ` : ""}
                        {gap.drivers.map((driver, i) => (gap.kinds || i ? uncapitalized(driver) : driver)).join("; ")}.
                        {gap.check ? ` ${gap.check}` : ""} <Link href={gap.href}>See its row on Audit</Link>.
                        <MissDisclosure miss={gap.miss} inCard />
                      </dd>
                    </>
                  ) : null}
                </dl>
              )}
              {isHome ? (
                <p className="foot">
                  <Link href={`/explore/${item.id}${hasWorking !== false ? "#working" : "#year-by-year"}`}>
                    Full arithmetic
                  </Link>
                  <Link href={`/explore/${item.id}#who-pays`}>Who pays</Link>
                  {inBuild !== false ? <Link href={`/build?add=${item.id}`}>Add to a package</Link> : null}
                </p>
              ) : (
                <p className="foot">
                  <Link href={`/explore/${item.id}#who-pays`}>Who pays</Link>
                  <Link href={`/explore/${item.id}#economy`}>Dynamic estimate</Link>
                  {removable ? <ChangeLink href={compareHref(toggleId(ids, item.id))}>Remove from comparison</ChangeLink> : null}
                </p>
              )}
            </section>
          </Fragment>
        ))}
      </div>
      <p className={diff.drawn ? "difference sentence" : "difference note"} id="difference">
        {diff.drawn ? diff.sentence : diff.reason}
        {buildHref ? (
          <>
            {" "}
            <Link href={buildHref}>Put {cards.length === 2 ? "both" : "them"} in one package in Build</Link>.
          </>
        ) : null}
      </p>
    </>
  );
}
