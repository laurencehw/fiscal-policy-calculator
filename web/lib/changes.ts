// The /changes page: what moved between nightly exports, read from
// site_data/changes.json. A score that moved goes into a table, and a new
// projection or a bill added to the tracker into a list below it, so neither
// is ever read as the other.
import { money } from "./format";

export type ChangeItem = {
  date: string;
  category: "score" | "data";
  kind: "preset" | "cbo_listed" | "baseline";
  id: string;
  title: string;
  old: number | string | null;
  new: number | string | null;
  old_dynamic?: number | null;
  new_dynamic?: number | null;
  href: string;
};

export type ChangesFile = { threshold: number; items: ChangeItem[] };

export const CHANGES_DAYS = 30;

/** Items dated within `days` of `today` (YYYY-MM-DD), newest first. */
export function recentChanges(items: readonly ChangeItem[], today: string, days = CHANGES_DAYS): ChangeItem[] {
  const end = Date.parse(`${today}T00:00:00Z`);
  const start = end - days * 86_400_000;
  return items
    .filter((item) => {
      const at = Date.parse(`${item.date}T00:00:00Z`);
      return Number.isFinite(at) && at >= start && at <= end;
    })
    .sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0));
}

/** Items grouped by date, keeping the order they come in. */
export function byDate(items: readonly ChangeItem[]): { date: string; items: ChangeItem[] }[] {
  const out: { date: string; items: ChangeItem[] }[] = [];
  for (const item of items) {
    const last = out.at(-1);
    if (last && last.date === item.date) last.items.push(item);
    else out.push({ date: item.date, items: [item] });
  }
  return out;
}

function figure(value: number | string | null | undefined): string {
  if (value === null || value === undefined) return "none";
  return typeof value === "number" ? money(value) : value;
}

/**
 * One line per preset per day. When a preset moved twice on one day (two merges, two
 * exports), the steps are chained into one item from the first figure to the last, so the
 * page never lists the same preset twice under one date.
 */
export function collapseSameDay(items: readonly ChangeItem[]): ChangeItem[] {
  const out: ChangeItem[] = [];
  const seen = new Map<string, ChangeItem[]>();
  for (const item of items) {
    if (item.kind !== "preset") {
      out.push(item);
      continue;
    }
    const key = `${item.date}:${item.id}`;
    const steps = seen.get(key);
    if (steps) steps.push(item);
    else {
      const fresh = [item];
      seen.set(key, fresh);
      out.push(item); // placeholder, replaced below
    }
  }
  return out.map((item) => {
    if (item.kind !== "preset") return item;
    const steps = seen.get(`${item.date}:${item.id}`)!;
    if (steps.length === 1) return item;
    // The first step is the one whose starting figure no other step ends on.
    const ends = new Set(steps.map((s) => String(s.new)));
    const first = steps.find((s) => !ends.has(String(s.old))) ?? steps[steps.length - 1];
    const starts = new Set(steps.map((s) => String(s.old)));
    const last = steps.find((s) => !starts.has(String(s.new))) ?? steps[0];
    return { ...last, old: first.old, old_dynamic: first.old_dynamic };
  });
}

/** A conventional figure that did not move by more than rounding. */
function same(a: number | string | null | undefined, b: number | string | null | undefined): boolean {
  if (typeof a === "number" && typeof b === "number") return Math.abs(a - b) < 0.05;
  return a === b;
}

/** A ten-year score before and after a move, as a table prints it, or null where the export has no such pair. */
export function scoreMove(
  before: ChangeItem["old_dynamic"] | ChangeItem["old"],
  after: ChangeItem["new_dynamic"] | ChangeItem["new"],
): { before: string; after: string; moved: boolean } | null {
  if (before === undefined || after === undefined) return null;
  const moved = !same(before, after);
  return { before: figure(before), after: moved ? figure(after) : "No change", moved };
}

/** What happened, for an item that is not a score: a bill added to the tracker, or a new projection. */
export function changeSentence(item: ChangeItem): string {
  if (item.kind === "cbo_listed") return "I added CBO's estimate of this bill to the Bill tracker.";
  return `The calculator moved from CBO's ${figure(item.old)} projection to its ${figure(item.new)} one. The proposals whose scores moved are listed under the same date.`;
}

const REPO = "https://github.com/laurencehw/fiscal-policy-calculator/pull";

/**
 * Why a preset's score moved, for the moves a reader would otherwise have to guess at.
 * Keyed by date and preset id; the nightly export does not know why a figure moved.
 */
export const CHANGE_REASONS: Record<string, { text: string; href: string }> = {
  "2026-11-19:ss-donut-250k": {
    text: "The donut is now priced from SSA's distribution of wages against CBO's path for the taxable maximum, instead of a fitted constant",
    href: `${REPO}/262`,
  },
  "2026-11-17:corporate-28pct": {
    text: "Two changes the same day, shown here as one: the proposal is now scored against current law, and the corporate module's credit factor was recalibrated",
    href: `${REPO}/260`,
  },
  "2026-11-17:corporate-15pct": {
    text: "Two changes the same day, shown here as one: the proposal is now scored against current law, and the corporate module's credit factor was recalibrated",
    href: `${REPO}/260`,
  },
  "2026-12-12:corporate-15pct": {
    text: "The proposal is now the rate cut alone: it had also extended 100% bonus depreciation, which P.L. 119-21 already made permanent",
    href: `${REPO}/376`,
  },
};
for (const id of [
  "across-the-board-rate-cut-5pp",
  "medicare-surcharge-2pp",
  "middle-class-rate-cut-2pp",
  "millionaire-surtax-5pp",
  "top-rate-39-6",
  "top-rate-45",
  "ultra-millionaire-surtax-3pp",
]) {
  CHANGE_REASONS[`2026-11-25:${id}`] = {
    text: "The behavioral response to an income-tax rate change is now weighted by the bracket it reaches (Saez, Slemrod and Giertz), instead of one flat share for every bracket",
    href: `${REPO}/283`,
  };
}
for (const id of ["corporate-28pct", "corporate-15pct"]) {
  CHANGE_REASONS[`2026-11-25:${id}`] = {
    text: "The dynamic view gained a corporate capital-stock channel, so a rate change now moves investment and output as well as demand",
    href: `${REPO}/284`,
  };
}
for (const id of [
  "across-the-board-rate-cut-5pp",
  "medicare-surcharge-2pp",
  "middle-class-rate-cut-2pp",
  "millionaire-surtax-5pp",
  "top-rate-39-6",
  "top-rate-45",
  "ultra-millionaire-surtax-3pp",
]) {
  CHANGE_REASONS[`2026-11-06:${id}`] = {
    text: "The IRS income base is now aged to each year on CBO's own income path",
    href: `${REPO}/246`,
  };
}

for (const id of ["top-rate-39-6", "medicare-surcharge-2pp", "top-rate-45"]) {
  CHANGE_REASONS[`2026-12-22:${id}`] = {
    text: "Income in the IRS class that holds the threshold is now divided by dollars as well as by filers, so the people above the line are no longer given the average income of the whole class",
    href: `${REPO}/397`,
  };
}
for (const id of ["ss-cap-eliminate", "ss-cap-90pct"]) {
  CHANGE_REASONS[`2026-12-23:${id}`] = {
    text: "The score had been set to match a figure from an older source. It now comes from the wages that would become taxable, read from the Social Security Administration's wage statistics",
    href: `${REPO}/401`,
  };
}
for (const id of ["tcja-full-extension", "tcja-extension-no-salt-cap", "tcja-rates-only"]) {
  CHANGE_REASONS[`2026-12-23:${id}`] = {
    text: "The score had been tuned to a CBO total that also counts interest and business provisions. It now adds up the amounts CBO and the Joint Committee on Taxation published for the parts this proposal extends",
    href: `${REPO}/402`,
  };
}
const TODAYS_LAW_REASONS: Record<string, string> = {
  "ctc-expansion-2021":
    "The old figure compared the 2021 credit with one that was due to fall to $1,000 per child. The score now compares it with today's credit, which is $2,200 per child and rises with prices",
  "estate-exemption-3-5m":
    "The old figure was a rounded total for a broader 2021 bill. The score now starts from today's $15 million exemption and from what CBO expects the tax to raise",
  "estate-repeal":
    "The old figure was a guess. The score is now what CBO expects the estate and gift taxes to raise",
  "amt-repeal-individual":
    "The old figure was for the larger AMT that was due to return in 2026. The score is now what CBO expects today's AMT to raise",
};
for (const [id, text] of Object.entries(TODAYS_LAW_REASONS)) {
  CHANGE_REASONS[`2026-12-23:${id}`] = { text, href: `${REPO}/404` };
}
CHANGE_REASONS["2026-12-23:gilti-reform"] = {
  text: "The old figure was for the Biden budget's version, on the tax rules before July 2025. The score is now for the version CBO published in December 2026, on today's rules",
  href: `${REPO}/405`,
};
CHANGE_REASONS["2026-12-23:fdii-repeal"] = {
  text: "The old figure started from what the deduction cost under the law before July 2025. The score now starts from what the Joint Committee on Taxation says it costs today",
  href: `${REPO}/405`,
};
for (const id of ["corporate-28pct", "corporate-15pct"]) {
  CHANGE_REASONS[`2026-12-23:${id}`] = {
    text: "The old figure started from the corporate taxes CBO projected in February 2024. The score now starts from CBO's February 2026 projection, which is 7% lower over these years",
    href: `${REPO}/406`,
  };
}

const TYPED_IN_REASONS: Record<string, string> = {
  "cap-employer-health-exclusion":
    "The old figure was set to match a total for a much lower limit than the page described. The score is now for the limits CBO published in December 2026, and it starts from what the Joint Committee on Taxation says the exclusion costs",
  "step-up-basis-eliminate":
    "The old figure was about four times what the calculator's own method gives for the design the page described. The score now comes from that method, for CBO's version, which has no exemption",
  "eitc-childless-expansion":
    "The old figure spread an older Treasury total evenly over ten years. The score now compares each family's credit with today's law",
  "niit-expand":
    "The old figure was an estimate from November 2021. The score now repeats CBO's yearly estimate from December 2026",
};
for (const [id, text] of Object.entries(TYPED_IN_REASONS)) {
  CHANGE_REASONS[`2026-12-23:${id}`] = { text, href: `${REPO}/407` };
}

const IRS_REASONS: Record<string, string> = {
  "irs-enforcement-ira":
    "The old figure used a return on each dollar that had no source. The score now follows the method CBO described in February 2024, with the money in the years CBO expected it to be spent",
  "irs-enforcement-double":
    "The old figure was for $16B a year on top of the 2022 law, with a return on each dollar that had no source. The score is now for a Senate bill that would restore the IRS's money, on the method CBO described in February 2024",
  "irs-enforcement-high-income":
    "The old figure used a return on each dollar that had no source. The score now follows the method CBO described in February 2024, and the money starts in FY2027",
};
for (const [id, text] of Object.entries(IRS_REASONS)) {
  CHANGE_REASONS[`2026-12-24:${id}`] = { text, href: `${REPO}/412` };
}

const OLDER_FIGURE_REASONS: Record<string, string> = {
  "ctc-extension":
    "The old figure repeated a rounded total that I found in no document. The score now works out each family's credit with and without the extension",
  "amt-extend-tcja-relief":
    "The old figure repeated a rounded total that is close to a published cost for only five years. The score now starts from the Tax Policy Center's projection of how many people would have paid the AMT, and how much, once the relief ended",
  "tcja-extension-no-salt-cap":
    "The cost of dropping the cap on the state and local tax deduction had been set to match an older rounded figure. It now follows the yearly amounts Penn Wharton published in 2024",
};
for (const [id, text] of Object.entries(OLDER_FIGURE_REASONS)) {
  CHANGE_REASONS[`2026-12-25:${id}`] = { text, href: `${REPO}/413` };
}

const DRUG_PRICE_REASONS: Record<string, string> = {
  "insulin-cap-universal":
    "The old figure counted Medicare's $35 cap, which has been law since January 2023. The score is now for private insurance alone, from January 2028, as in the Senate's bill",
  "drug-negotiation-expand":
    "The old figure repeated one amount every year and gave the added drugs the first round's saving. The score now starts in 2029 and uses what Medicare's second and third rounds saved",
  "drug-reference-pricing":
    "Two changes the same day, shown here as one: the score no longer counts savings that Medicare's negotiated prices already bring in, and with economic feedback less government borrowing now makes the loss of output smaller",
  "drug-reform-comprehensive":
    "The old figure counted Medicare's insulin cap and a 10% discount from drug makers, which are both law already. The score is now for wider negotiation and an insulin cap for private insurance",
};
for (const [id, text] of Object.entries(DRUG_PRICE_REASONS)) {
  CHANGE_REASONS[`2026-12-26:${id}`] = { text, href: `${REPO}/418` };
}

for (const id of [
  "aca-ptc-repeal",
  "carbon-tax-25",
  "carbon-tax-50",
  "corporate-28pct",
  "ira-clean-energy-repeal",
  "millionaire-surtax-5pp",
  "ss-cap-90pct",
  "ss-cap-eliminate",
  "ss-donut-250k",
  "tariff-auto-25pct",
  "tariff-reciprocal",
  "tariff-universal-10pct",
  "top-rate-45",
]) {
  CHANGE_REASONS[`2026-12-26:${id}`] = {
    text: "Less government borrowing used to make the loss of output larger here. It now makes the loss smaller, because smaller deficits leave more room for private investment",
    href: `${REPO}/420`,
  };
}

const SALT_REASONS: Record<string, string> = {
  "salt-cap-repeal":
    "The old figure left out people who would start to itemize without the cap, and kept state and local taxes at their 2023 level at the start. The score now works out who would itemize in each year, with and without the cap",
  "salt-cap-40k-permanent":
    "The old figure left out people who would start to itemize under the higher cap, and kept state and local taxes at their 2023 level at the start. The score now works out who would itemize in each year under each cap",
};
for (const [id, text] of Object.entries(SALT_REASONS)) {
  CHANGE_REASONS[`2026-12-26:${id}`] = { text, href: `${REPO}/421` };
}

for (const id of [
  "tariff-auto-25pct",
  "tariff-china-60pct",
  "tariff-reciprocal",
  "tariff-steel-aluminum-25pct",
  "tariff-universal-10pct",
]) {
  CHANGE_REASONS[`2026-12-27:${id}`] = {
    text: "The old figure rested on one total of 2024's imports and one response by buyers. Tariffs are now priced for each kind of good and each country, on imports that grow, with the method CBO published for its own estimates",
    href: `${REPO}/426`,
  };
}

for (const id of ["medicare-surcharge-2pp", "millionaire-surtax-5pp", "ultra-millionaire-surtax-3pp"]) {
  CHANGE_REASONS[`2026-12-27:${id}`] = {
    text: "The old figure let capital gains respond to a surtax as weakly as wages do. They now respond as on the pages about capital gains, because the surtax raises the tax on a sale",
    href: `${REPO}/434`,
  };
}

CHANGE_REASONS["2026-12-27:ctc-expansion-2021"] = {
  text: "The page now counts as many children in each year as CBO projects. The old figure kept the number in a survey of March 2024 for all ten years",
  href: `${REPO}/442`,
};

const ARRIVES = "The old figure counted a whole year's tax in the fiscal year of the same number. Part of it is settled when people file in the spring after, so part of the last year now falls outside the ten years";
const EARLY_SALES =
  "The score now counts the tax on gains that people sell early, before the surtax starts, and it counts each year's tax in the fiscal years it arrives in. People below the top tax bracket also respond less than the old figure had it";
// These three pages, and the one on the 2021 child credit, had moved once already on the same day.
const GAINS_AND_EARLY_SALES =
  "The old figure let capital gains respond to a surtax as weakly as wages do. They now respond as on the pages about capital gains, because the surtax raises the tax on a sale. The score also counts the tax on gains that people sell early to avoid it, and counts each year's tax in the fiscal years it arrives in";
const TIMING_REASONS: Record<string, string> = {
  "american-family-act-child-credit": ARRIVES,
  "amt-extend-tcja-relief": ARRIVES,
  "amt-repeal-individual": ARRIVES,
  "charitable-deduction-cap": ARRIVES,
  "ctc-extension": ARRIVES,
  "eitc-childless-expansion": ARRIVES,
  "salt-cap-40k-permanent": ARRIVES,
  "salt-cap-repeal": ARRIVES,
  "top-rate-45": ARRIVES,
  "working-americans-tax-cut": ARRIVES,
  "ctc-expansion-2021":
    "The page now counts as many children in each year as CBO projects, and it counts the money in the fiscal years it arrives in, so part of the last year falls outside the ten years",
  "step-up-basis-eliminate":
    "The tax on gains at death is paid with the return that is due the next April. The old figure counted it in the year of the death, so all of the last year's tax now falls outside the ten years",
  "millionaires-surtax-act": EARLY_SALES,
  "working-americans-surtax": EARLY_SALES,
  "medicare-surcharge-2pp": GAINS_AND_EARLY_SALES,
  "millionaire-surtax-5pp": GAINS_AND_EARLY_SALES,
  "ultra-millionaire-surtax-3pp": GAINS_AND_EARLY_SALES,
  "top-rate-39-6":
    "The old figure let everybody respond to a rate change as strongly as people in the top tax bracket. The others respond much less, so the higher rate raises more. The score also counts each year's tax in the fiscal years it arrives in",
  "middle-class-rate-cut-2pp":
    "The old figure let everybody respond to a rate change as strongly as people in the top tax bracket. The others respond much less, so the cut costs more. The score also counts each year's tax in the fiscal years it arrives in, and leaves out what the alternative minimum tax takes back",
  "across-the-board-rate-cut-5pp":
    "A cut this large leaves many more people on the alternative minimum tax, which takes back about $1.0 trillion of it. The old figure left that out. The score also counts each year's tax in the fiscal years it arrives in, and people below the top tax bracket respond less",
  "keep-your-pay-act":
    "The score now counts each year's tax in the fiscal years it arrives in, so part of the last year falls outside the ten years. The bill's higher rates also raise more, because people below the top tax bracket respond less than the old figure had it",
};
for (const [id, text] of Object.entries(TIMING_REASONS)) {
  CHANGE_REASONS[`2026-12-27:${id}`] = { text, href: `${REPO}/452` };
}

/**
 * The file of families from the Census survey, made anew. The American Family Act's page moved by
 * 0.3% then and by 0.4% in the second step below, which is too little for this list both times.
 */
const NEW_FAMILIES =
  "The families behind this score come from a file that I made anew by CBO's published rules, with every kind of income that the Census survey asks about";
const NEW_TAX_VALUE =
  "What a deducted dollar saves, and how many of these people owe tax, now come from a file of families that I made anew by CBO's published rules";
const HOUSEHOLD_FILE_REASONS: Record<string, string> = {
  "ctc-expansion-2021": `${NEW_FAMILIES}. They get more of today's credit than in the old file, so going back to 2021's costs less`,
  "ctc-extension": `${NEW_FAMILIES}. Fewer children there live in families with high incomes, which gain the most from this extension`,
  "eitc-childless-expansion": `${NEW_FAMILIES}. It also says who studies full time, and students under 24 don't get this credit`,
  "keep-your-pay-act": `${NEW_FAMILIES}. It also says who studies full time, and students under 24 don't get the bill's larger credit for workers without children`,
  "working-americans-tax-cut":
    "How many children a return has, and who gets Social Security, now come from a file of families that I made anew by CBO's published rules",
  "car-loan-interest-deduction-permanent": NEW_TAX_VALUE,
  "overtime-deduction-permanent": NEW_TAX_VALUE,
  "senior-deduction-permanent": NEW_TAX_VALUE,
  "tips-deduction-permanent": NEW_TAX_VALUE,
};
for (const [id, text] of Object.entries(HOUSEHOLD_FILE_REASONS)) {
  CHANGE_REASONS[`2026-12-28:${id}`] = { text, href: `${REPO}/453` };
}

const LOWER_PAY = "A payroll tax lowers taxed pay, so other taxes collect less.";
const HIGHER_RATES = `${LOWER_PAY} I took that off with one average tax rate. It now comes from the rates of the people who would pay, and theirs are higher`;
const COUNTED_TWICE = `${LOWER_PAY} The Social Security actuaries' amounts, which this score starts from, already leave out the Social Security tax that is lost, and I took it off a second time`;
CHANGE_REASONS["2026-12-28:ss-cover-state-local"] = { text: COUNTED_TWICE, href: `${REPO}/456` };
/** Four of these pages moved more than once that day, and the list shows one step a day. This is the second reason. */
const PAID_LATE =
  "The tax is also counted when it is paid. Pay reaches levels this high late in the year, so more of each year's tax falls in the next fiscal year";
/** The third one, for the three pages that tax pay above the maximum. It pulls the other way for two of them. */
const MORE_PAY =
  "The pay above the maximum now comes from CBO's own projection, which has more of it. The self-employed are in it, and high pay grows faster than the rest";
const PAYROLL_REASONS: Record<string, string> = {
  "ss-cap-eliminate": `${HIGHER_RATES}. ${PAID_LATE}. ${MORE_PAY}`,
  "ss-donut-250k": `${HIGHER_RATES}. ${PAID_LATE}. ${MORE_PAY}`,
  "ss-cap-90pct": `${LOWER_PAY} I had everybody move some pay into untaxed benefits. People above the new maximum no longer do, because they owe a fixed amount and moving a dollar saves them none of it. ${PAID_LATE}. ${MORE_PAY}`,
  "ss-payroll-rate-13-4": `${COUNTED_TWICE}. The tax is also counted when it is paid. Pay below the maximum comes early in the year, so less of each year's tax falls in the next fiscal year`,
};
for (const [id, text] of Object.entries(PAYROLL_REASONS)) {
  const pull = text.includes(MORE_PAY) ? 459 : 457;
  CHANGE_REASONS[`2026-12-28:${id}`] = { text, href: `${REPO}/${pull}` };
}

const BY_BRACKET = "The income that a rate change falls on now comes from CBO's own projection for each tax bracket";
const UPPER_GROW = "CBO expects the income of the upper brackets to grow faster than the rest";
const ABOVE_A_THRESHOLD = `${BY_BRACKET}. The old figure counted too little income above the threshold in 2023 and let it grow like all other income, while ${UPPER_GROW}`;
const RATE_BASE_REASONS: Record<string, string> = {
  "top-rate-39-6": ABOVE_A_THRESHOLD,
  "top-rate-45": ABOVE_A_THRESHOLD,
  "middle-class-rate-cut-2pp": ABOVE_A_THRESHOLD,
  "across-the-board-rate-cut-5pp": `${BY_BRACKET}. The old figure took the IRS's amounts for 2023 and let all of them grow at one rate. CBO has more income there from 2027 on, so the cut costs more`,
  // This page moved twice that day, for the household file first.
  "keep-your-pay-act": `${HOUSEHOLD_FILE_REASONS["keep-your-pay-act"]}. The bill's higher rates also raise more, because the income they fall on now comes from CBO's own projection for each tax bracket, and ${UPPER_GROW}`,
};
for (const [id, text] of Object.entries(RATE_BASE_REASONS)) {
  CHANGE_REASONS[`2026-12-28:${id}`] = { text, href: `${REPO}/458` };
}

const BOTH_LAWS =
  "I now work out the tax under both laws on the same tax returns, with incomes that grow as CBO projects";
const LAW_OF_2017_REASONS: Record<string, string> = {
  "tcja-full-extension": `${BOTH_LAWS}. Before, I added up what CBO and the Congressional Research Service had published for each part of the law`,
  "tcja-extension-no-salt-cap": `${BOTH_LAWS}. Before, I added up what CBO, the Congressional Research Service and Penn Wharton had published for each part`,
  "tcja-rates-only": `${BOTH_LAWS}. Before, I repeated what the Congressional Research Service had published for the tax rates`,
  "estate-extend-tcja":
    "I now start from the estate tax that CBO projects and work out what the larger exemption takes off it. Before, I repeated the amount that CBO had published",
};
for (const [id, text] of Object.entries(LAW_OF_2017_REASONS)) {
  CHANGE_REASONS[`2026-12-28:${id}`] = { text, href: `${REPO}/462` };
}

/** The file of families matched to the returns that have children, the second step of that day for these pages. */
const WITH_CHILDREN =
  "In every income class the file now has as many returns with a child credit as the IRS counts";
const CHILDREN_REASONS: Record<string, string> = {
  "ctc-expansion-2021": `${HOUSEHOLD_FILE_REASONS["ctc-expansion-2021"]}. ${WITH_CHILDREN}`,
  "ctc-extension": `${HOUSEHOLD_FILE_REASONS["ctc-extension"]}. ${WITH_CHILDREN}. That puts more children on tax returns and takes back a part of the change`,
  "eitc-childless-expansion": `${HOUSEHOLD_FILE_REASONS["eitc-childless-expansion"]}. ${WITH_CHILDREN}, so fewer workers there have no child`,
};
for (const [id, text] of Object.entries(CHILDREN_REASONS)) {
  CHANGE_REASONS[`2026-12-28:${id}`] = { text, href: `${REPO}/464` };
}
/** The household file matched to the workers without children who get the earned income credit. */
CHANGE_REASONS["2026-12-29:eitc-childless-expansion"] = {
  text: "The survey behind this score had too few workers without children among people with low incomes. In every income class it now has as many who got today's credit in 2023 as the IRS counts. More of them would get the larger one, so it costs more. The credit also asks for a Social Security number, and leaving out workers without one takes back half of that rise",
  href: `${REPO}/475`,
};
CHANGE_REASONS["2026-12-29:american-family-act-child-credit"] = {
  text: "Today's child credit needs a Social Security number for the child and for one parent, and this bill asks for none. The score used to count today's credit as already paid to families without a number. Most of them don't get it, so the bill adds more for them than the score said",
  href: `${REPO}/475`,
};
CHANGE_REASONS["2026-12-29:ctc-expansion-2021"] = {
  text: "Today's child credit needs a Social Security number for the child and for one parent, and I assume that the larger one would too. The score used to pay every family with children, and now it leaves out those without a number, so it costs less",
  href: `${REPO}/475`,
};
CHANGE_REASONS["2026-12-29:ctc-extension"] = {
  text: "The 2017 law's child credit needs a Social Security number for the child, and the one before it did not. The score now leaves out children without one, so the extension costs less",
  href: `${REPO}/475`,
};
/** Today's law with its two rules on gifts to charity, wherever the calculator works out who itemizes. */
const GIFT_RULES =
  "Since 2026 people who itemize may deduct only gifts to charity above 0.5% of their income, and people who don't may deduct up to $1,000 of gifts, couples $2,000. The score left both rules out";
const GIFT_RULE_REASONS: Record<string, string> = {
  "salt-cap-repeal": `${GIFT_RULES}. They make itemizing worth less, so fewer people would use a higher deduction for state and local taxes, and ending the cap costs less`,
  "salt-cap-40k-permanent": `${GIFT_RULES}. They make itemizing worth less, so fewer people would use the higher cap after 2029, and keeping it costs less`,
  "keep-your-pay-act": `${GIFT_RULES}. The first rule makes today's taxes a little higher. Most people who itemize today would take this bill's larger standard deduction instead, so the bill cuts their taxes by that much more`,
  "across-the-board-rate-cut-5pp": `${GIFT_RULES}. With smaller deductions more people would owe the alternative minimum tax after this cut, and it takes back a little more of it`,
};
for (const [id, text] of Object.entries(GIFT_RULE_REASONS)) {
  CHANGE_REASONS[`2026-12-29:${id}`] = { text, href: `${REPO}/476` };
}

/** What lies above a surtax's threshold, with each kind of income on CBO's path. */
const SURTAX_INCOMES =
  "The score starts from the income that the IRS counted above the threshold in 2023. All of it used to grow at one rate, and now each kind grows as CBO projects it. CBO expects capital gains to grow much faster than pay until 2026, and people with the highest incomes have most of the gains";
for (const id of [
  "millionaire-surtax-5pp",
  "ultra-millionaire-surtax-3pp",
  "millionaires-surtax-act",
  "working-americans-surtax",
]) {
  CHANGE_REASONS[`2026-12-29:${id}`] = { text: `${SURTAX_INCOMES}, so there is more to tax`, href: `${REPO}/482` };
}
CHANGE_REASONS["2026-12-29:medicare-surcharge-2pp"] = {
  text: `${SURTAX_INCOMES}. On this page the threshold is lower and gains are a smaller part of the income. What people do to avoid the tax on gains takes back a little more than the faster growth adds`,
  href: `${REPO}/482`,
};

/** The same day: the gains inside that income are the ones that a change of the gains rates falls on. */
const SURTAX_GAINS =
  "A second step makes all gains and dividends together follow CBO's own line for them, so the same income holds 1% to 3% more of them. People do more to avoid a tax on gains than a tax on pay, so this step takes 1% to 2% off what the surtax raises";
for (const id of [
  "millionaire-surtax-5pp",
  "ultra-millionaire-surtax-3pp",
  "millionaires-surtax-act",
  "working-americans-surtax",
  "medicare-surcharge-2pp",
]) {
  const key = `2026-12-29:${id}`;
  CHANGE_REASONS[key] = { ...CHANGE_REASONS[key], text: `${CHANGE_REASONS[key].text}. ${SURTAX_GAINS}` };
}

/**
 * How much people would work, on the tax law and the incomes of a proposal's first year. It moved the second
 * figure of these pages and no score. A page whose score had moved earlier that day keeps the reason and the
 * link for that, with a sentence behind them.
 */
const WORK_DAY = "2026-12-29";
const WORK =
  "The view with economic feedback counts how much more or less people would work. It took that from the tax law of 2025 and incomes of 2023, and now it uses the law and the incomes of the proposal's first year. The score itself did not move";
const WORK_AS_WELL =
  "The total with economic feedback moved for a second reason. How much people would work now comes from the tax law and the incomes of the proposal's first year";
for (const id of [
  "mortgage-deduction-eliminate",
  "salt-deduction-eliminate",
  "working-americans-tax-cut",
  "ctc-expansion-2021",
  "eitc-childless-expansion",
  "salt-cap-40k-permanent",
]) {
  const key = `${WORK_DAY}:${id}`;
  const earlier = CHANGE_REASONS[key];
  CHANGE_REASONS[key] = earlier
    ? { ...earlier, text: `${earlier.text}. ${WORK_AS_WELL}` }
    : { text: WORK, href: `${REPO}/479` };
}

/** The same day: after a cut of every rate the minimum tax decides for more people what a dollar earned on top costs them. */
const FIVE_POINT_CUT = CHANGE_REASONS["2026-12-29:across-the-board-rate-cut-5pp"];
CHANGE_REASONS["2026-12-29:across-the-board-rate-cut-5pp"] = {
  ...FIVE_POINT_CUT,
  text: `${FIVE_POINT_CUT.text}. The total with economic feedback moved for a second reason. More people would owe that minimum tax after this cut. It has its own rates, so they would not keep more of what they earn on top. The view used to count extra work from them`,
};

/**
 * The same day: the household file with the IRS's amount of each kind of income in every class. It moved some scores,
 * and the totals with economic feedback of the taxes on high incomes. A page that had moved earlier that day keeps the
 * reason and the link for that, with these sentences behind them.
 */
const MIX_DAY = "2026-12-29";
const MIX =
  "People report too little of their pensions, benefits, profits and capital gains to the survey behind this page, and the calculator made up for that with wages. In every income class its families now have as much of each kind of income as the IRS counts";
const FEWER_WITHOUT_INCOME = `${MIX}. Fewer families with children are left with no income at all. They would gain the most from this credit, so it costs less`;
const FEWER_WITH_TAX = `${MIX}. A few more of the people with pay under $100,000 owe no income tax, so the deduction saves them nothing and costs a little less`;
const LESS_PAY_ON_TOP = `${MIX}. People with $1 million or more now have about half as much pay as before, so the view with economic feedback counts less lost work and the tax raises more there`;
const MIX_REASONS: Record<string, string> = {
  "eitc-childless-expansion": `${MIX}. That adds people with a small business of their own and little other income. They would get the larger credit too, so it costs more`,
  "senior-deduction-permanent": `${MIX}. With all their pensions counted, more older people owe income tax, so keeping their deduction saves them more`,
  "ctc-expansion-2021": FEWER_WITHOUT_INCOME,
  "american-family-act-child-credit": FEWER_WITHOUT_INCOME,
  "tips-deduction-permanent": FEWER_WITH_TAX,
  "overtime-deduction-permanent": FEWER_WITH_TAX,
  "car-loan-interest-deduction-permanent": FEWER_WITH_TAX,
  "keep-your-pay-act": `${MIX}. The people who would pay this bill's higher rates now have less pay, so the view with economic feedback counts less lost work`,
  "top-rate-39-6": LESS_PAY_ON_TOP,
  "top-rate-45": LESS_PAY_ON_TOP,
  "medicare-surcharge-2pp": LESS_PAY_ON_TOP,
  "millionaire-surtax-5pp": LESS_PAY_ON_TOP,
  "ultra-millionaire-surtax-3pp": LESS_PAY_ON_TOP,
  "millionaires-surtax-act": LESS_PAY_ON_TOP,
  "working-americans-surtax": LESS_PAY_ON_TOP,
  "ss-cap-eliminate": LESS_PAY_ON_TOP,
  "ss-donut-250k": LESS_PAY_ON_TOP,
};
for (const [id, text] of Object.entries(MIX_REASONS)) {
  const key = `${MIX_DAY}:${id}`;
  const earlier = CHANGE_REASONS[key];
  CHANGE_REASONS[key] = earlier ? { ...earlier, text: `${earlier.text}. ${text}` } : { text, href: `${REPO}/485` };
}

/** The tax returns behind surtaxes, changes of the gains rates and all pages on deductions, on CBO's incomes of each year. */
const YEAR_DAY = "2026-12-31";
const YEAR =
  "The tax returns behind this score are the IRS's for 2023, carried forward. Each later year now has what CBO projects for it: the number of returns, the amount of each kind of income and how much of it people with the highest incomes have. Before, the calculator took only growth from CBO, and counted it from an estimate for 2023 that was not what the IRS then counted";
const SURTAX_RAISES_MORE = `${YEAR}. People with the highest incomes have more this way, mostly business income and pay, so the surtax raises more`;
const FEWER_ITEMIZE = `${YEAR}. Families with less than $500,000 have less income this way, and fewer of them itemize. The deduction costs less, so ending it raises less`;
const LOWER_RATES_SAVE_MORE = `${YEAR}. People with the highest incomes have more this way, so the law's lower tax rates save them more and extending them costs more`;
const YEAR_REASONS: Record<string, string> = {
  "millionaire-surtax-5pp": SURTAX_RAISES_MORE,
  "ultra-millionaire-surtax-3pp": SURTAX_RAISES_MORE,
  "medicare-surcharge-2pp": SURTAX_RAISES_MORE,
  "millionaires-surtax-act": SURTAX_RAISES_MORE,
  "working-americans-surtax": SURTAX_RAISES_MORE,
  "salt-cap-repeal": `${YEAR}. People with the highest incomes have more this way and pay more in state and local taxes that they can't deduct, so ending the cap costs more`,
  "salt-cap-40k-permanent": `${YEAR}. Families with less than $500,000 have less income this way and pay less in state and local taxes, so the higher cap saves them less and costs less`,
  "salt-deduction-eliminate": FEWER_ITEMIZE,
  "mortgage-deduction-eliminate": FEWER_ITEMIZE,
  "working-americans-tax-cut": `${YEAR}. There are more returns this way, and more of them have an income that this bill frees from tax, so it costs more`,
  "keep-your-pay-act": `${YEAR}. Families with low and middle incomes have a little less this way, so the larger standard deduction saves them less and the bill costs less`,
  "tcja-full-extension": LOWER_RATES_SAVE_MORE,
  "tcja-extension-no-salt-cap": LOWER_RATES_SAVE_MORE,
  "tcja-rates-only": LOWER_RATES_SAVE_MORE,
  "top-rate-45": `${YEAR}. The income in the top bracket is still CBO's own amount, but more of it belongs to people with the very highest incomes. They respond more to a tax rate, so the higher rate raises a little less`,
};
for (const [id, text] of Object.entries(YEAR_REASONS)) CHANGE_REASONS[`${YEAR_DAY}:${id}`] = { text, href: `${REPO}/486` };

/** The household file behind "Who pays" and the view with economic feedback, with CBO's people and incomes of each year. */
const FAMILIES_DAY = "2027-01-01";
const HIGH_PAY_WORK =
  "The household file behind the view with economic feedback now has CBO's people, returns and incomes of each year, so people with the highest pay keep a little less of one more dollar than before and have more of all pay, making work fall a little more. The score itself did not move";
const FAMILIES_REASONS: Record<string, string> = {
  "top-rate-45": HIGH_PAY_WORK,
  "millionaire-surtax-5pp": HIGH_PAY_WORK,
  "millionaires-surtax-act": HIGH_PAY_WORK,
  "working-americans-surtax": HIGH_PAY_WORK,
  "eitc-childless-expansion":
    "The household file behind the view with economic feedback now has CBO's people, returns and incomes of each year, so among main earners with low pay, what is kept of one more dollar falls more than before. The score itself did not move",
};
for (const [id, text] of Object.entries(FAMILIES_REASONS)) CHANGE_REASONS[`${FAMILIES_DAY}:${id}`] = { text, href: `${REPO}/487` };

/** The scores of the credits on the same families. Two other pages moved by less than the page lists. */
const CREDITS_DAY = "2027-01-01";
const CREDIT_FAMILIES =
  "The families behind this score, and behind the view with economic feedback, now have CBO's number of people and its incomes of each year. Before, the score let all incomes grow at one rate and kept the number of families without children at its level of 2023";
const CREDIT_REASONS: Record<string, string> = {
  "eitc-childless-expansion": `${CREDIT_FAMILIES}. There are more workers without children this way, and low pay grows more slowly, so the larger credit costs more`,
  "ctc-expansion-2021": `${CREDIT_FAMILIES}. Low pay grows more slowly this way, so more parents earn too little for all of today's credit and gain more from this one`,
};
for (const [id, text] of Object.entries(CREDIT_REASONS)) CHANGE_REASONS[`${CREDITS_DAY}:${id}`] = { text, href: `${REPO}/488` };

/** The two carbon taxes, worked out from emissions with CBO's own model. */
const CARBON_DAY = "2027-01-01";
const CARBON =
  "The old figure had one number for carbon dioxide and one amount of money for every year, and a response to the tax that was set by hand. The score now starts from the carbon dioxide that the Energy Information Administration expects in each year, takes the response from CBO's own model and takes off what income and payroll taxes lose";
const CARBON_REASONS: Record<string, string> = {
  "carbon-tax-50": `${CARBON}. There is less carbon dioxide to tax this way, and less of the money is lost, so the total hardly moved. The amount now grows from year to year`,
  "carbon-tax-25": `${CARBON}. There is less carbon dioxide to tax this way, and part of each year's tax arrives in the next year, so the tax raises less. The amount now grows from year to year`,
};
for (const [id, text] of Object.entries(CARBON_REASONS)) CHANGE_REASONS[`${CARBON_DAY}:${id}`] = { text, href: `${REPO}/490` };

/** The four deductions that end after 2028, worked out family by family. */
const DEDUCTIONS_DAY = "2027-01-01";
const FAMILY_BY_FAMILY =
  "The score now works out every year family by family, with CBO's people and incomes and the law of that year. Before, every year had the same tax saving for each dollar deducted, from the law of 2025 and the incomes of 2023";
const DEDUCTION_REASONS: Record<string, string> = {
  "senior-deduction-permanent": `${FAMILY_BY_FAMILY}. The law takes this deduction away above an income that is fixed in dollars, so fewer older people get all of it each year. The old score left that out, and so this one costs less`,
  "car-loan-interest-deduction-permanent": `${FAMILY_BY_FAMILY}. The law takes this deduction away above $100,000 of income, or $200,000 for a couple. The old score counted claims of full size there, and so this one costs less`,
  "tips-deduction-permanent": `${FAMILY_BY_FAMILY}. Pay rises faster than the tax brackets, so a dollar deducted saves more each year, and the score costs more`,
  "overtime-deduction-permanent": `${FAMILY_BY_FAMILY}. Pay rises faster than the tax brackets, so a dollar deducted saves more each year, and the score costs a little more`,
};
for (const [id, text] of Object.entries(DEDUCTION_REASONS)) CHANGE_REASONS[`${DEDUCTIONS_DAY}:${id}`] = { text, href: `${REPO}/491` };

/** The limit on gifts to charity, worked out on tax returns in place of an amount that was typed in. */
const GIFTS_DAY = "2027-01-01";
CHANGE_REASONS[`${GIFTS_DAY}:charitable-deduction-cap`] = {
  text: "The old score added up an amount that had been set long ago to come near a figure I could trace to no document. The score now works out on tax returns what the gifts of each year save under that year's law, and takes what is above 28 cents on the dollar. That comes to about a quarter less",
  href: `${REPO}/494`,
};

/** The clean-energy credits, on the Treasury's list of what each one costs in place of typed-in amounts. */
const CLEAN_ENERGY_DAY = "2027-01-02";
const CLEAN_ENERGY_REASONS: Record<string, string> = {
  "ira-clean-energy-repeal":
    "The old score was an amount that I could trace to no document, spread evenly over ten years. The score now adds up what each credit costs on the Treasury's list of tax breaks of November 2024, the last one on the law before July 2025. That comes to more",
  "ev-credit-repeal":
    "The old score paid the full credit on a number of vehicles that had no source. It now takes what the Treasury's list of November 2024 says the credits for new, used and commercial vehicles cost. That comes to less",
  "ira-clean-energy-extend":
    "The old score spread an amount without a source evenly over ten years. The credits run out after 2032, so keeping them costs nothing before that. The score now takes what each of them costs less from then on, on the Treasury's list of November 2024",
};
for (const [id, text] of Object.entries(CLEAN_ENERGY_REASONS)) {
  CHANGE_REASONS[`${CLEAN_ENERGY_DAY}:${id}`] = { text, href: `${REPO}/495` };
}

/** The larger premium credits, on the amount published for each year in place of one typed in. */
const PREMIUM_CREDITS_DAY = "2027-01-02";
CHANGE_REASONS[`${PREMIUM_CREDITS_DAY}:aca-ptc-extend-enhanced`] = {
  text: "The old score was one amount, set to come close to the published total over ten years and raised with the economy. The score now takes the amount that the Congressional Budget Office and the Joint Committee on Taxation printed for each year. That comes to less, most of all in 2026",
  href: `${REPO}/497`,
};

/** The limit on employer health benefits, on CBO's projection of what the exclusion costs. */
const EMPLOYER_HEALTH_DAY = "2027-01-02";
CHANGE_REASONS[`${EMPLOYER_HEALTH_DAY}:cap-employer-health-exclusion`] = {
  text: "The old score started from the Joint Committee on Taxation's cost of the whole exclusion. That amount counts that people without the exclusion could deduct their premiums as medical expenses, and under a limit most of the exclusion stays. The score now starts from CBO's projection of what the exclusion costs, and the Treasury's list of tax breaks says how much of it is income tax. That comes to more",
  href: `${REPO}/499`,
};

/** Ending the company minimum tax, from what companies reported for 2023 in place of an amount typed in. */
const COMPANY_MINIMUM_TAX_DAY = "2027-01-02";
CHANGE_REASONS[`${COMPANY_MINIMUM_TAX_DAY}:amt-repeal-corporate`] = {
  text: "The old score was set to what the Joint Committee on Taxation expected in 2022, before anybody had paid the tax. The IRS has now counted the first year, and companies reported less than a sixth of what had been expected. The score starts from that and keeps the tax at the same share of the profits that CBO projects. That comes to much less",
  href: `${REPO}/501`,
};

/** Who claims tips and overtime: by each earner's pay, where every return in a class of income had the same chance. */
const CLAIMS_BY_PAY_DAY = "2027-01-02";
const SAME_CHANCE = "Every return in a class of income had the same chance of a claim. The chance now goes by each earner's pay";
CHANGE_REASONS[`${CLAIMS_BY_PAY_DAY}:overtime-deduction-permanent`] = {
  text: `${SAME_CHANCE}, from a Census Bureau survey that asks people paid by the hour how long they worked. People who get overtime pay work full weeks, and a dollar that they deduct saves more tax than on an average return. So the score costs more`,
  href: `${REPO}/502`,
};
CHANGE_REASONS[`${CLAIMS_BY_PAY_DAY}:tips-deduction-permanent`] = {
  text: `${SAME_CHANCE}, from the Treasury's figures on tips in each occupation and a Census Bureau survey of pay. People with tips have lower pay, and a dollar that they deduct saves less tax. So the score costs less`,
  href: `${REPO}/502`,
};

/**
 * The view with economic feedback, worked out anew. It moved the second figure of all 73 pages and no
 * score. A page whose score had moved earlier that day keeps the reason and the link for that, with a
 * sentence behind them. For the others the reason is a rule and not a list of ids, and the rule asks
 * that the score stood still, so a score that moves that day still needs a reason of its own.
 */
const NEW_VIEW_DAY = "2026-12-28";
const NEW_VIEW =
  "The view with economic feedback is worked out anew, with responses that CBO has published. It now counts what a change in interest rates costs or saves on the debt that is there anyway and, where I can work it out, how much more or less people would work. The score itself did not move";
const NEW_TARIFF_VIEW =
  "The view with economic feedback now uses CBO's own estimate of what tariffs do to the economy, in proportion to the money that a tariff raises. The score itself did not move";
const NEW_VIEW_AS_WELL =
  "The total with economic feedback moved for a second reason. That view is worked out anew, with responses that CBO has published";
for (const [key, { text, href }] of Object.entries(CHANGE_REASONS)) {
  if (key.startsWith(`${NEW_VIEW_DAY}:`)) CHANGE_REASONS[key] = { text: `${text}. ${NEW_VIEW_AS_WELL}`, href };
}

/**
 * Why a score moved: the reason written for it, or the new CBO projection where
 * `items` show that the calculator moved to one on the same day.
 */
export function changeReason(item: ChangeItem, items: readonly ChangeItem[] = []): { text: string; href: string } | null {
  const written = CHANGE_REASONS[`${item.date}:${item.id}`];
  if (written || item.kind !== "preset") return written ?? null;
  if (item.date === NEW_VIEW_DAY && same(item.old, item.new)) {
    return { text: /^tariffs?-/.test(item.id) ? NEW_TARIFF_VIEW : NEW_VIEW, href: `${REPO}/460` };
  }
  const moved = items.find((other) => other.kind === "baseline" && other.date === item.date);
  if (!moved) return null;
  return { text: `The score is now on CBO's ${figure(moved.new)} projection and the ten fiscal years that go with it`, href: moved.href };
}

/** The scores that moved on one day, with the ones that moved for the same reason together, in the order they come in. */
export function byReason(
  scores: readonly ChangeItem[],
  items: readonly ChangeItem[] = scores,
): { reason: ReturnType<typeof changeReason>; scores: ChangeItem[] }[] {
  const groups = new Map<string, { reason: ReturnType<typeof changeReason>; scores: ChangeItem[] }>();
  for (const score of scores) {
    const reason = changeReason(score, items);
    const key = reason ? `${reason.href} ${reason.text}` : "";
    const group = groups.get(key);
    if (group) group.scores.push(score);
    else groups.set(key, { reason, scores: [score] });
  }
  return [...groups.values()];
}
