import { GAP_KIND_LABELS, gapKindsLabel } from "@/lib/auditPlain";
import { longDate } from "@/lib/share";
import type { MissExplanationRow } from "@/lib/types";

export function MissDisclosure({ miss }: { miss: MissExplanationRow | null }) {
  if (!miss || miss.causes.length === 0) return null;
  const kinds = gapKindsLabel(miss.gap_kinds);
  return (
    <details className="missnote">
      <summary>
        Why the gap?{kinds ? <span className="note"> {kinds}</span> : null}
      </summary>
      <div className="missbody">
        <ul className="misslist">
          {miss.causes.map((cause, index) => (
            <li key={`${cause.code}-${index}`}>
              <b>
                {cause.gap_kind && GAP_KIND_LABELS[cause.gap_kind] ? `${GAP_KIND_LABELS[cause.gap_kind]} · ` : ""}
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
        <p className="note missapproved">Approved on {longDate(miss.approved_at)}.</p>
      </div>
    </details>
  );
}
