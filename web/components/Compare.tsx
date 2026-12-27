// The Compare page's body: one card per proposal, each with a small multiple on
// the shared axis, then the difference line or the sentence saying why there is
// none. Server-rendered from site_data; only the picker needs JavaScript.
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
import { LawChip } from "@/components/LawStatus";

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
};

/** The tier and what it means, without saying the tier twice when the limitation already opens with it. */
function checkedAs(identity: EstimateIdentity): string {
  const tier = identity.tierLabel || "not benchmarked";
  const limit = identity.limitation.trim();
  if (!limit) return `${tier}.`;
  if (limit.toLowerCase().startsWith(tier.toLowerCase())) return limit;
  return `${tier}. ${limit}`;
}

/**
 * Cards side by side. `buildHref`, when given, opens the same proposals as one
 * package in Build, so the standalone-figures caveat under the cards has a next step.
 * `removable` is false on the home page, whose pair is chosen, so a card there can't be taken away.
 */
export function Compare({
  cards,
  buildHref = null,
  removable = true,
}: {
  cards: CompareCard[];
  buildHref?: string | null;
  removable?: boolean;
}) {
  const items = cards.map((card) => card.item);
  const ids = items.map((item) => item.id);
  const axis = sharedAxis(items);
  const diff = difference(items);
  return (
    <>
      <div className={`comparegrid n${cards.length}`}>
        {cards.map(({ item, status, illustrative, calculator, published, gdpShare, gap }) => (
          <section className="comparecard chart" key={item.id} aria-labelledby={`cmp-${item.id}`}>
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
            <dl className="comparefacts">
              <dt>Published</dt>
              <dd>
                {published ? (
                  <>
                    <span className="fig">{publishedText(published.value, published.range)}</span> <EstimateTag identity={published.identity} />
                    {published.date ? <span className="tag"> {published.date}</span> : null}
                    <span className="tag"> · {direction(published.value)}</span>
                  </>
                ) : (
                  "I have no published score to set beside it."
                )}
              </dd>
              <dt>Checked as</dt>
              <dd>
                {capitalized(checkedAs(calculator))}
              </dd>
              {gap ? (
                <>
                  <dt>Why the gap</dt>
                  <dd>
                    {gap.kinds ? `${gap.kinds}: ` : ""}
                    {gap.drivers.map((driver, i) => (gap.kinds || i ? uncapitalized(driver) : driver)).join("; ")}.
                    {gap.check ? ` ${gap.check}` : ""}{" "}
                    <Link href={gap.href}>See its row on Audit</Link>.
                    <MissDisclosure miss={gap.miss} inCard />
                  </dd>
                </>
              ) : null}
            </dl>
            <p className="foot">
              <Link href={`/explore/${item.id}#who-pays`}>Who pays</Link>
              <Link href={`/explore/${item.id}#economy`}>Dynamic estimate</Link>
              {removable ? <ChangeLink href={compareHref(toggleId(ids, item.id))}>Remove from comparison</ChangeLink> : null}
            </p>
          </section>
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
