// The Compare page for a list of ids. "/compare" renders the empty picker at
// build time; "/compare?ids=a,b" is rewritten (next.config.ts) to /compare/a,b,
// which is cached per list, so a shared link no longer renders per request.
import Link from "next/link";
import { Compare, type CompareCard } from "@/components/Compare";
import { CompareSearch, type CompareOption } from "@/components/CompareSearch";
import { manifest, presets, presetsByArea } from "@/lib/data";
import { buildPackageHref, compareCards } from "@/lib/compareData";
import { CiteBlock } from "@/components/CiteBlock";
import { StaleLink } from "@/components/StaleLink";
import { citation, versionRef } from "@/lib/share";
import { siteUrl } from "@/lib/site";
import { MAX_COMPARE, STARTING_SETS, compareHref, droppedSentences, parseIds } from "@/lib/compare";
import { presetDisplayName } from "@/lib/format";
import { withoutTier } from "@/lib/identity";

export function CompareView({ ids: raw }: { ids: string | string[] | undefined }) {
  const index = presets();
  const known = new Set(index.map((info) => info.id));
  const parsed = parseIds(raw, known);
  const options: CompareOption[] = presetsByArea().flatMap((group) =>
    group.presets.map((info) => ({ id: info.id, name: presetDisplayName(info), area: group.area })),
  );
  const cards: CompareCard[] = compareCards(parsed.ids);
  const dropped = droppedSentences(parsed);
  const scoresDate = versionRef(manifest().scores_date, manifest().scores_fingerprint);
  // One citation for the page: the proposals by name, on the calculator's conventional
  // identity without a tier, since each card carries its own.
  const cite = cards.length
    ? citation({
        title: `Comparison of ${cards.map((card) => card.item.name).join("; ")}`,
        identity: withoutTier(cards[0].calculator),
        path: compareHref(cards.map((card) => card.item.id)),
        scoresDate,
        site: siteUrl(),
      })
    : null;
  const nameOf = (id: string) => options.find((option) => option.id === id)?.name ?? id;
  return (
    <div className="work">
      <header>
        <span className="eyebrow">Compare</span>
        <h1>Compare proposals</h1>
        <p className="sentence">
          Put up to {MAX_COMPARE} proposals side by side. Every year-by-year chart uses the same axis, so bars of equal
          height are equal dollars. Each proposal is scored on its own, so I never add the figures up.
        </p>
        <StaleLink scoresDate={scoresDate} />
      </header>

      {dropped.length ? (
        <div className="note dropped" role="status">
          {dropped.map((line) => (
            <p key={line}>{line}</p>
          ))}
        </div>
      ) : null}

      <CompareSearch options={options} ids={parsed.ids} />

      {cards.length ? (
        <>
          <Compare cards={cards} buildHref={buildPackageHref(cards.map((card) => card.item.id))} />
          {cite ? <CiteBlock cite={cite} /> : null}
        </>
      ) : (
        <section className="linkpart" aria-labelledby="sets-head">
          <h2 id="sets-head">Or start from one of these</h2>
          <ul className="presetlist">
            {STARTING_SETS.map(({ label, ids }) => (
              <li key={label}>
                <span>
                  <Link href={compareHref(ids)}>{label}</Link>
                  <small className="linkmeta">{ids.map(nameOf).join(" · ")}</small>
                </span>
              </li>
            ))}
          </ul>
          <p className="note">
            Each of these proposals has a published score to compare with, and I did not tune the calculator to it.
          </p>
        </section>
      )}
    </div>
  );
}
