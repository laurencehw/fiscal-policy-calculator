import { GAP_KIND_LABELS, gapKindsLabel } from "@/lib/auditPlain";
import { longDate } from "@/lib/share";
import type { MissExplanationRow } from "@/lib/types";

/**
 * The "Why the gap?" note. On /audit it carries the gap kinds, a kind before
 * each cause and the date the note was checked. Inside a card that already
 * names the kinds and causes (`inCard`), it shows only the explanations.
 */
export function MissDisclosure({ miss, inCard = false }: { miss: MissExplanationRow | null; inCard?: boolean }) {
  if (!miss || miss.causes.length === 0) return null;
  const kinds = gapKindsLabel(miss.gap_kinds);
  return (
    <details className="missnote">
      <summary>
        {inCard ? "The explanation" : "Why the gap?"}
        {kinds && !inCard ? <span className="note"> {kinds}</span> : null}
      </summary>
      <div className="missbody">
        <ul className="misslist">
          {miss.causes.map((cause, index) => (
            <li key={`${cause.code}-${index}`}>
              <b>
                {!inCard && cause.gap_kind && GAP_KIND_LABELS[cause.gap_kind] ? `${GAP_KIND_LABELS[cause.gap_kind]} · ` : ""}
                {cause.label}.
              </b>{" "}
              {cause.summary}
              {cause.share_note ? (
                <>
                  {" "}
                  <span className="note">{cause.share_note}</span>
                </>
              ) : null}
            </li>
          ))}
        </ul>
        {inCard ? null : <p className="note missapproved">Checked {longDate(miss.approved_at)}.</p>}
      </div>
    </details>
  );
}
