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

/**
 * Questions the December test left open, in plain words, each with the evidence it
 * waits on. Owner-approved follow-ups (lanes BT1, BT5, BT6, 11-12 Dec 2026); none of
 * them may be tuned to the original misses and reported as blind.
 */
export const BLIND_OPEN_QUESTIONS: { question: string; waitsOn: string }[] = [
  {
    question: "How strongly do the highest earners respond to a rate rise? The calculator's response at the top looks too small.",
    waitsOn:
      "A published estimate of that response. Until then I will not switch to the version of the calculator that starts from CBO's income in each tax bracket.",
  },
  {
    question: "How much do health savings and similar accounts add to employer coverage above a limit? And which year does the level behind the option checks refer to?",
    waitsOn:
      "A published total for those accounts. Since 23 December 2026 the proposal page starts from JCT's cost for each fiscal year, and the option checks still use the older, undated level.",
  },
  {
    question: "How much unrealized gain passes at death? The two inputs the calculator could use disagree.",
    waitsOn:
      "The 2022 Survey of Consumer Finances extract and NBER working paper w22778, which I have not been able to get yet.",
  },
];

export type BlindLog = {
  /** Rows whose gap has been studied, grouped by the study, each with its date and the file that records it. */
  studied: { why: string; date: string; labels: string[]; record: string | null }[];
  /** Rows nobody has studied for a fix yet; they still count as blind. */
  stillBlind: string[];
  open: typeof BLIND_OPEN_QUESTIONS;
};

/** The log under the frozen result: what was studied (and so retired from blind), what still is blind, what is open. */
export function blindLog(blind: Cbo2027Blind): BlindLog {
  const groups = new Map<string, BlindLog["studied"][number]>();
  const stillBlind: string[] = [];
  for (const row of blind.rows) {
    if (!row.retired_from_blind) {
      stillBlind.push(row.label);
      continue;
    }
    const [date, why] = row.retired_from_blind;
    const key = `${date}|${why}`;
    const group = groups.get(key) ?? { why, date, labels: [], record: row.study_record ?? null };
    group.labels.push(row.label);
    groups.set(key, group);
  }
  return { studied: [...groups.values()], stillBlind, open: BLIND_OPEN_QUESTIONS };
}
