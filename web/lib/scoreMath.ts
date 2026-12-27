// "Show the math": the ten-year arithmetic beside the answer, every row in
// deficit signs (negative reduces the deficit), read from the same derivation
// block as "Show the working" (outside review, 12 Dec 2026, task 05). At 28%:
// -$1,159.2B + $259.7B = -$899.6B, then +$230.7B of feedback and -$183.6B of
// debt service give -$852.5B.
import { sentenceEnds } from "./format";
import type { Derivation } from "./types";

export type MathRow = {
  label: string;
  /** Billions, deficit signs. */
  value: number;
  note: string;
  /** "term" adds to the running total; "total" is a subtotal or result. */
  kind: "term" | "total";
};

const TOL = 0.05;

/** Whether the calculator scores the proposal with one deficit figure: no revenue, no response and no spending of its own. */
function oneFigure({ years, totals: t }: Derivation): boolean {
  return (
    years.length > 0 &&
    t.outlays === null &&
    Math.abs(t.static_revenue) < TOL &&
    Math.abs(t.behavioral_offset) < TOL &&
    Math.abs(t.conventional_deficit) > TOL
  );
}

/** The rows, or [] when the derivation is missing or its parts do not add up to the score. */
export function scoreMathRows(derivation: Derivation | null | undefined): MathRow[] {
  if (!derivation || !(derivation.checks.conventional_identity || oneFigure(derivation))) return [];
  const t = derivation.totals;
  const rows: MathRow[] = [];
  const direct = -t.static_revenue;
  const behavior = t.behavioral_offset;
  const outlays = t.outlays ?? 0;
  const split = Math.abs(direct + behavior + outlays - t.conventional_deficit) < TOL && (Math.abs(direct) > TOL || Math.abs(outlays) > TOL);
  if (split) {
    if (Math.abs(direct) > TOL) {
      rows.push({
        label: "Direct change in receipts",
        value: direct,
        note: direct < 0 ? "Higher tax payments reduce deficits." : "Lower tax payments add to deficits.",
        kind: "term",
      });
    }
    if (Math.abs(behavior) > TOL) {
      rows.push({
        label: "Behavioral response",
        value: behavior,
        note: Math.sign(behavior) === Math.sign(direct) ? "Responses add to the direct effect." : "Responses offset part of the direct effect.",
        kind: "term",
      });
    }
    if (Math.abs(outlays) > TOL) {
      rows.push({
        label: "Change in spending",
        value: outlays,
        note: outlays > 0 ? "More spending adds to deficits." : "Less spending reduces deficits.",
        kind: "term",
      });
    }
  }
  rows.push({
    label: "Conventional estimate",
    value: t.conventional_deficit,
    note: split ? "The main result." : "The main result. The calculator reports it as one figure.",
    kind: "total",
  });
  if (
    derivation.checks.dynamic_identity &&
    t.dynamic_deficit !== null &&
    t.revenue_feedback !== null &&
    t.debt_service !== null
  ) {
    const feedback = -t.revenue_feedback;
    rows.push({
      label: "Revenue feedback",
      value: feedback,
      note: feedback > 0 ? "Lower activity reduces receipts." : "Higher activity raises receipts.",
      kind: "term",
    });
    rows.push({
      label: "Debt service",
      value: t.debt_service,
      note: t.debt_service < 0 ? "Less borrowing saves interest." : "More borrowing adds interest.",
      kind: "term",
    });
    rows.push({
      label: "With economic feedback",
      value: t.dynamic_deficit,
      note: "A separate scenario, not benchmarked.",
      kind: "total",
    });
  }
  return rows;
}

/** The first sentence of a preset description: what the policy does, before any sponsor or estimate. */
export function parametersLine(description: string): string {
  const text = description.trim();
  return text.slice(0, sentenceEnds(text)[0]);
}

export type DescriptionParts = {
  /** The first sentence: what the policy does. */
  params: string;
  /** How it is designed, what today's law says, and what to know about the figure. */
  design: string;
  /** "Illustrative: read it as a sketch...", where the calculator's figure is not one to quote. */
  warning: string;
  /** The sentence that gives the published estimate, with whatever is said about it afterwards. */
  published: string;
};

/**
 * A preset description cut at its sentences, so that a page can put each part
 * where it belongs: the design in the opening, a warning beside the figure, and
 * the published estimate with the check. No word is added or left out.
 */
export function descriptionParts(description: string): DescriptionParts {
  const text = description.trim();
  const params = parametersLine(text);
  const design: string[] = [];
  const published: string[] = [];
  let warning = "";
  let from = params.length;
  for (const end of sentenceEnds(text).slice(1)) {
    const sentence = text.slice(from, end).trim();
    from = end;
    if (published.length || /^Published (conventional )?estimates?\b/.test(sentence)) published.push(sentence);
    else if (/^Illustrative: read\b/.test(sentence)) warning = sentence;
    else design.push(sentence);
  }
  return { params, design: design.join(" "), warning, published: published.join(" ") };
}
