import { chipText, listChipText } from "@/lib/lawStatus";
import { longDate } from "@/lib/share";
import type { LawStatus } from "@/lib/types";

function Chip({ status, text }: { status: LawStatus; text: string }) {
  return (
    <span className="lawchip" data-status={status.status} title={status.note}>
      {text}
    </span>
  );
}

/** The chip alone, with the note as its title, for lists. */
export function LawChip({ status }: { status: LawStatus }) {
  return <Chip status={status} text={listChipText(status)} />;
}

/** The chip and its note, for a proposal page. */
export function LawStatusNote({ status }: { status: LawStatus }) {
  return (
    <p className="lawstatus" data-status={status.status}>
      <Chip status={status} text={chipText(status)} /> {status.note} <span className="tag">Status as of {longDate(status.as_of)}.</span>
    </p>
  );
}
