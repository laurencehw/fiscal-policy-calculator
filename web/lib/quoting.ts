// Quoting guidance for a scored proposal: one sentence a reader can paste,
// and a short list of guardrails built solely from the proposal's own fields.
import { capitalized, money, possessive, spokenSource } from "./format";
import { PRE_2025_BASELINE } from "./identity";
import { againstTariffs } from "./lawStatus";
import { publishedText, type PublishedRange } from "./publishedRange";
import { windowsDiffer } from "./scoreparts";
import type { FigureTierKey } from "./tiers";

export type QuotePublished = {
  source: string;
  billions: number;
  /** Both ends where the source prints a range and no single figure. */
  range?: PublishedRange | null;
  window: string | null;
  /** The window its check was run on. */
  scoredWindow?: string | null;
};

export type QuoteGuide = {
  sentence: string;
  donts: string[];
};

const PRE_2025_LAW_PHRASE = "the tax law in force before July 2025";

function unsignedMoney(billions: number): string {
  return money(billions).replace(/^[+-]/, "");
}

function cleanWindow(window: string | null): string | null {
  const clean = window?.trim().replace(/[\u2013\u2014]/g, "-") ?? "";
  return clean || null;
}

export function quoteGuide(args: {
  name: string;
  modelBillions: number;
  budgetWindow: string;
  baseline: string;
  tierKey: FigureTierKey;
  published: QuotePublished | null;
  pre2025Law: boolean;
  /** The score's own starting point when its status names one (LawStatus.scored_against), else null. */
  scoredAgainst?: string | null;
  url: string;
}): QuoteGuide {
  const base = args.baseline.trim();
  const measured = args.scoredAgainst || (args.pre2025Law ? PRE_2025_LAW_PHRASE : null);
  const baselinePart = !measured && base && base !== PRE_2025_BASELINE ? `, on the ${base}` : "";
  const windowText = args.budgetWindow.trim().replace(/[\u2013\u2014]/g, "-");
  const openerStart = measured
    ? `Measured against ${measured}, the Fiscal Policy Calculator estimates that the proposal "${args.name}"`
    : `The Fiscal Policy Calculator estimates that the proposal "${args.name}"`;

  let opening: string;
  if (args.modelBillions < 0) {
    opening = `${openerStart} would reduce federal deficits by ${unsignedMoney(args.modelBillions)} over ${windowText}${baselinePart}.`;
  } else if (args.modelBillions > 0) {
    opening = `${openerStart} would add ${unsignedMoney(args.modelBillions)} to federal deficits over ${windowText}${baselinePart}.`;
  } else {
    opening = `${openerStart} would not change federal deficits over ${windowText}${baselinePart}.`;
  }

  const parts: string[] = [opening];
  const pubWindow = args.published ? cleanWindow(args.published.window) : null;

  if (args.published !== null) {
    const sourcePos = possessive(spokenSource(args.published.source));
    const { range } = args.published;
    const signedFigure = publishedText(args.published.billions, range);
    const windowPart = pubWindow ? ` over ${pubWindow}` : "";
    if (args.tierKey === "fitted") {
      parts.push(
        `The calculator's number here was set from an existing figure, so quote ${sourcePos} published score of ${signedFigure}${windowPart} as the estimate.`,
      );
    } else if (range) {
      parts.push(`${capitalized(sourcePos)} published estimate is a range, ${signedFigure}${windowPart}.`);
    } else {
      parts.push(`${capitalized(sourcePos)} published score is ${signedFigure}${windowPart}.`);
    }
    parts.push("Negative figures reduce the deficit and positive figures add to it.");
  } else {
    parts.push("This figure has not been checked against a published score.");
  }

  parts.push(`Source: ${args.url}`);

  const donts: string[] = [
    "Do not call this an official score. It does not come from CBO, JCT or the Treasury.",
  ];
  if (args.tierKey === "fitted") {
    donts.push(
      "Do not cite how close the two figures are as a test of the calculator. I set its number from an existing figure for the policy.",
    );
  }
  if (againstTariffs({ scored_against: args.scoredAgainst })) {
    donts.push(`Do not quote this as new revenue on top of today's tariffs. It is measured against ${measured}.`);
  } else if (measured) {
    donts.push(`Do not quote this as the cost of enacting the proposal today. It is measured against ${measured}.`);
  }
  if (args.published !== null && windowsDiffer(args.published, windowText)) {
    donts.push("Do not quote the gap between the two figures without saying they cover different ten-year windows.");
  }
  if (args.published?.range) {
    donts.push("Do not quote one end of the published range on its own. Its source gives no single figure.");
  }
  if (args.published === null) {
    donts.push("Do not describe this figure as checked against a published score. It has not been.");
  }
  donts.push(
    "This is a conventional score, which leaves out the proposal's effect on the size of the economy. Do not set it beside a dynamic score without saying so.",
  );

  return { sentence: parts.join(" "), donts };
}
