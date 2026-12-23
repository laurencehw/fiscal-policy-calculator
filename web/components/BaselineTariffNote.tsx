import { baselineTariffNote } from "@/lib/lawStatus";

/** What the CBO baseline assumes about tariffs, with its source. Nothing on a baseline the note was not written for. */
export function BaselineTariffNote({ vintage }: { vintage: string }) {
  const note = baselineTariffNote(vintage);
  if (!note) return null;
  return (
    <>
      {note} Source: <a href="https://www.cbo.gov/publication/62704">CBO publication 62704</a>, August 20, 2026.
    </>
  );
}
