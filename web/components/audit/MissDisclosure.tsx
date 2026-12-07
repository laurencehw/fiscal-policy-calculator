import { longDate } from "@/lib/share";
import type { MissExplanationRow } from "@/lib/types";

export function MissDisclosure({ miss }: { miss: MissExplanationRow | null }) {
  if (!miss || miss.causes.length === 0) return null;
  return (
    <details className="missnote">
      <summary>Why the gap?</summary>
      <div className="missbody">
        <ul className="misslist">
          {miss.causes.map((cause, index) => (
            <li key={`${cause.code}-${index}`}>
              <b>{cause.label}.</b> {cause.summary}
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
