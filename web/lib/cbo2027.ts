// Wording for the CBO December 2026 blind result. Pure functions, so node:test can run them.
import type { Cbo2027Blind, Cbo2027Row } from "./types";

/** "32.8% low" when the calculator shows less deficit reduction than the published score, "11.0% high" when more. */
export function gapPhrase(percentDifference: number): string {
  const abs = Math.abs(percentDifference).toFixed(1);
  if (abs === "0.0") return "0.0%";
  return `${abs}% ${percentDifference > 0 ? "low" : "high"}`;
}

/** The surtax rows in the order the notes file lists them, each with its threshold label. */
export function surtaxTable(blind: Cbo2027Blind): { row: Cbo2027Row; threshold: string }[] {
  const byId = new Map(blind.rows.map((r) => [r.case_id, r]));
  return blind.surtax_rows.flatMap((s) => {
    const row = byId.get(s.case_id);
    return row && row.corrected_percent_difference !== null ? [{ row, threshold: s.threshold }] : [];
  });
}

/** The two headline figures, as entered and after the entry correction, never one without the other. */
export function headlinePair(blind: Cbo2027Blind): { entered: string; corrected: string } {
  return {
    entered: `${blind.repeat_designs.mean_abs_error.toFixed(1)}%`,
    corrected: `${blind.repeat_designs_corrected.mean_abs_error.toFixed(1)}%`,
  };
}
