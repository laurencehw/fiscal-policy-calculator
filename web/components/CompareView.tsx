// The Compare page for a list of ids. "/compare" renders the empty picker at
// build time; "/compare?ids=a,b" is rewritten (next.config.ts) to /compare/a,b,
// which is cached per list, so a shared link no longer renders per request.
import Link from "next/link";
import { Compare, type CompareCard } from "@/components/Compare";
import { CompareSearch, type CompareOption } from "@/components/CompareSearch";
import { manifest, preset, presets, presetsByArea } from "@/lib/data";
import { compareCards } from "@/lib/compareData";
import { CiteBlock } from "@/components/CiteBlock";
import { StaleLink } from "@/components/StaleLink";
import { citation, versionRef } from "@/lib/share";
import { siteUrl } from "@/lib/site";
import { DEFAULT_PAIR, MAX_COMPARE, compareHref, droppedSentences, parseIds } from "@/lib/compare";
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
  const secondHasBand = (preset(DEFAULT_PAIR[1])?.conventional.credibility?.n_tier1_rows ?? 0) > 0;
  return (
    <div className="work">
      <header>
        <span className="eyebrow">Compare</span>
        <h1>Compare proposals</h1>
        <p className="sentence">
          Up to {MAX_COMPARE} proposals side by side. Every year-by-year chart uses the same axis, so bars of equal
          height are equal dollars. I never add the figures up: each is scored on its own.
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
          <Compare cards={cards} />
          {cite ? <CiteBlock cite={cite} /> : null}
        </>
      ) : (
        <p className="note">
          Pick a proposal above, or start from{" "}
          <Link href={compareHref([...DEFAULT_PAIR])}>
            {nameOf(DEFAULT_PAIR[0])} beside {nameOf(DEFAULT_PAIR[1])}
          </Link>
          {secondHasBand
            ? ", two figures read off the pre-registered tier."
            : ", one with a pre-registered benchmark of its own and one whose kind of policy has too few pre-registered designs for an error range."}
        </p>
      )}
    </div>
  );
}
