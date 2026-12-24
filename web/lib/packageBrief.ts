// "Copy brief" for a Build package (outside review, 12 Dec 2026, task 07): a
// short paragraph a reporter or student can paste, carrying the signed amount,
// the direction in words, the baseline and years, who produced the figure, the
// key caveat and a stable link. An aggregate is never labeled as one agency's
// score: a list-price sum names every source and says nobody scored the package.
import { listOf, money } from "./format";
import type { PackageEstimate } from "./packageEstimate";
import { publishedText } from "./publishedRange";

function amount(billions: number): string {
  return money(Math.round(billions * 10) / 10).replace(/^[+-]/, "");
}

/** "would reduce federal deficits by $899.6B" for a deficit-convention figure. */
export function briefDirection(billions: number): string {
  if (billions > 0) return `would add ${amount(billions)} to federal deficits`;
  if (billions < 0) return `would reduce federal deficits by ${amount(billions)}`;
  return "would leave federal deficits unchanged";
}

/** "CBO" for "CBO, Options 2027-2036, Option 10": the link opens each figure's full source. */
function organization(source: string): string {
  return source.split(/[,(]/)[0].trim();
}

/** Who produced the figure, in words that never credit one agency with a sum. */
export function briefSource(e: PackageEstimate): string {
  const n = e.coverage.of;
  if (e.basis === "calculator") {
    return `Source: the Fiscal Policy Calculator's own conventional estimates, added up for this package (${e.coverage.scored} of ${n} ${n === 1 ? "policy" : "policies"} scored). This is not an official score from any agency.`;
  }
  const own = e.components.filter((c) => c.sourceStatus === "calculator").length;
  const others = e.components.filter((c) => c.sourceStatus !== "calculator");
  const producers = [...new Set(others.map((c) => organization(c.producer)).filter(Boolean))];
  const unpublished = e.components.some((c) => c.sourceStatus === "unpublished");
  const what = unpublished ? "reference prices, not all of them published estimates" : "published estimates";
  const only = e.components.length === 1 ? e.components[0] : null;
  if (only?.range) {
    return `Source: the smaller end of ${producers[0]}'s published range for this one policy, ${publishedText(only.amount, only.range)}, as listed in the Fiscal Policy Calculator.`;
  }
  if (only) {
    return `Source: ${producers[0] ?? "a published estimate"}'s standalone estimate of this one policy, as listed in the Fiscal Policy Calculator.`;
  }
  const ownPart = own
    ? `, plus the calculator's own ${own === 1 ? "score of 1 policy that has" : `scores of ${own} policies that have`} no published one`
    : "";
  return `Source: the sum of standalone ${what} from ${listOf(producers)}${ownPart}, added up by the Fiscal Policy Calculator. No agency scored this package as a whole.`;
}

/** The one caveat a reader most needs, chosen in order of how much it changes the reading. */
export function briefCaveat(e: PackageEstimate, extra: string[] = []): string {
  if (extra.length) return extra[0];
  if (e.excluded.length) {
    return `It leaves out ${listOf(e.excluded.map((x) => x.label))}, which the calculator does not score, so it is a subtotal.`;
  }
  if (e.lawNotes.length) return e.lawNotes[0];
  if (e.other && e.oppositeSign && !e.oppositeByCoverage) {
    return `The other way of adding it up points the other way: ${e.other.basis === "list" ? "the sum of list prices" : "the calculator's own scores"} ${briefDirection(e.other.value).replace("would ", "would instead ")}.`;
  }
  if (e.basis === "calculator") {
    return e.interactions.length
      ? "It applies the overlap the calculator measures between these policies and adds the rest as standalone estimates."
      : "It adds standalone estimates; interactions between the policies are not modeled.";
  }
  return "Each figure is on its own source's window and baseline, and the sum does not adjust for interactions between the policies.";
}

export type BriefOptions = {
  /** Stable link that reopens this exact package. */
  link: string;
  /** "12 December 2026". */
  dated: string;
  /** Caveats that must lead, such as a replay's missing-field note. */
  caveats?: string[];
};

/** The paragraph "Copy brief" puts on the clipboard. */
export function packageBrief(e: PackageEstimate, opts: BriefOptions): string {
  const labels = e.components.map((c) => c.label);
  const count = e.selected.length;
  const subject =
    count === 1 && labels.length === 1
      ? labels[0]
      : `A package of ${count} ${count === 1 ? "policy" : "policies"}${labels.length ? ` (${labels.join("; ")})` : ""}`;
  const verb = briefDirection(e.value);
  const signed = money(Math.round(e.value * 10) / 10);
  const terms =
    e.basis === "calculator"
      ? ` over ${e.window}${e.baseline ? `, measured against the ${e.baseline}` : ""}`
      : ", with each figure on its own source's budget window and baseline";
  const sub = e.subtotal ? " (a subtotal)" : "";
  return [
    `${subject} ${verb}${terms}${sub}: ${signed} in the convention where a positive figure adds to the deficit.`,
    briefSource(e),
    `Key caveat: ${briefCaveat(e, opts.caveats ?? [])}`,
    `Figures as of ${opts.dated}: ${opts.link}`,
  ].join(" ");
}
