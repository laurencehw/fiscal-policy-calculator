import { money } from "@/lib/format";
import { againstTariffs, scoredAgainst } from "@/lib/lawStatus";
import type { LawStatus } from "@/lib/types";

/**
 * For a pre-2025-law preset: what it scores on the site's own current-law baseline,
 * shown above the stored pre-2025 figure so a reader sees the number for today first.
 */
export function CurrentLawAnswer({
  status,
  figure,
  vintage,
  sameAsName,
}: {
  status: LawStatus;
  figure: number | null;
  vintage: string;
  sameAsName: string | null;
}) {
  const answer = status.current_law;
  if (!status.pre_2025_law || !answer) return null;
  const value =
    answer.kind === "already_law" ? "$0" : figure === null ? "Not scored" : money(figure);
  const tone = figure === null || figure === 0 ? "" : figure > 0 ? "adds" : "reduces";
  const tariff = againstTariffs(status);
  return (
    <section className="currentlawanswer" aria-label="On current law">
      <div className="stage">
        <span className="q">
          {tariff ? "Against the tariffs in force" : `Against current law (CBO ${vintage} baseline, which includes P.L. 119-21)`}
        </span>
        <span className={`v ${tone}`}>{value}</span>
        <span className="q">
          {answer.kind === "already_law"
            ? `Already ${tariff ? "in force" : "law"}, so nothing to add`
            : answer.kind === "same_as"
              ? `The same question as ${sameAsName ?? "another proposal"}`
              : answer.already_ended_billions === null
                ? `The calculator does not score this against today's ${tariff ? "tariffs" : "law"}`
                : "Part of this is already law; the rest is not scored"}
        </span>
      </div>
      <p className="sentence">
        {answer.reason}{" "}
        {answer.kind === "same_as" ? (
          <a href={answer.url}>See {sameAsName ?? "that proposal"}.</a>
        ) : (
          <>
            {answer.second_source ? "Sources" : "Source"}: <a href={answer.url}>{answer.source}</a>
            {answer.second_source ? (
              <>
                {" and "}
                <a href={answer.second_url}>{answer.second_source}</a>
              </>
            ) : null}
            .
          </>
        )}
      </p>
      <p className="note">
        The figures below score this proposal against {scoredAgainst(status)}, the question it was built to answer.
      </p>
    </section>
  );
}
