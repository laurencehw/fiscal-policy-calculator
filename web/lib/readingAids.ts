// Pure reading-aid definitions and helpers (no React, no fs, so node:test can import directly).
import { FIGURE_TIERS, RETIRED_TIER, isFigureTierKey, type FigureTierKey } from "./tiers";
import type { GlossaryFile } from "./types";

export const READING_AID_PAGES = [
  "explore",
  "build",
  "tailor",
  "social-security",
  "generations",
  "states",
] as const;

export type ReadingAidPage = (typeof READING_AID_PAGES)[number];

export type TermRef = {
  /** Glossary entry id (e.g. "conventional-score") or "tier:<key>" (e.g. "tier:out_of_sample"). */
  term: string;
  /** Visible words shown inline for this term. */
  text: string;
};

export type ReadingPart = string | TermRef;
export type ReadingBullet = readonly ReadingPart[];

export type ExploreReadingArgs = {
  tierKey: FigureTierKey;
  /** Budget window from preset data (e.g. "FY2026-2035"); omitted when checking template text. */
  budgetWindow?: string;
};

export type StatesReadingArgs = {
  /** Number of states in states.json; omitted when checking template text. */
  stateCount?: number;
};

export type ReadingAidsMap = {
  explore: (args: ExploreReadingArgs) => readonly ReadingBullet[];
  build: readonly ReadingBullet[];
  tailor: readonly ReadingBullet[];
  "social-security": readonly ReadingBullet[];
  generations: readonly ReadingBullet[];
  states: (args?: StatesReadingArgs) => readonly ReadingBullet[];
};

export type ResolvedTerm = {
  text: string;
  definition: string;
  href: string;
};

export function isTermRef(part: ReadingPart): part is TermRef {
  return typeof part !== "string";
}

export const READING_AIDS: ReadingAidsMap = {
  explore: ({ tierKey, budgetWindow }) => {
    const windowText = budgetWindow?.trim();
    const tier = FIGURE_TIERS[tierKey];
    return [
      [
        windowText ? `Totals over ${windowText} use the ` : "Totals use the ",
        { term: "deficit-sign-convention", text: "deficit sign convention" },
        ": positive adds to the deficit, negative reduces it.",
      ],
      [
        "The headline is a ",
        { term: "conventional-score", text: "conventional score" },
        "; the optional ",
        { term: "dynamic-score", text: "dynamic score" },
        " below adds economic feedback and debt service.",
      ],
      [
        "The badge says how I checked this figure: ",
        { term: `tier:${tier.key}`, text: tier.badge },
        ".",
      ],
    ];
  },

  build: [
    [
      "Positive figures add to the deficit, and negative ones reduce it (",
      { term: "deficit-sign-convention", text: "deficit sign convention" },
      "). A policy that conflicts with one already ticked replaces it.",
    ],
    [
      "A row's list price is a ",
      { term: "published-score", text: "published score" },
      " unless its tag says otherwise. The calculator's own figures are ",
      { term: "conventional-score", text: "conventional scores" },
      ".",
    ],
    [
      "The calculator's total counts a ",
      { term: "package-interaction", text: "package interaction" },
      " where I have measured one. The sum of the list prices does not adjust for interactions.",
    ],
  ],

  tailor: [
    [
      "Positive figures add to the deficit, and negative ones reduce it (",
      { term: "deficit-sign-convention", text: "deficit sign convention" },
      ").",
    ],
    [
      "Each run shows a ",
      { term: "conventional-score", text: "conventional score" },
      " beside a ",
      { term: "dynamic-score", text: "dynamic score" },
      ", which adds economic feedback and debt service.",
    ],
    [
      "For an income tax you can change the ",
      { term: "elasticity-of-taxable-income", text: "elasticity of taxable income" },
      ", and for capital gains the ",
      { term: "capital-gains-realization-response", text: "realization elasticity" },
      ". Both measure how strongly people respond to the tax rate.",
    ],
  ],

  "social-security": [
    [
      "This page models the combined OASDI funds (retirement plus disability), tracking the ",
      { term: "trust-fund-ratio", text: "trust fund ratio" },
      " and ",
      { term: "trust-fund-depletion", text: "trust fund depletion" },
      ".",
    ],
    [
      "Each option uses SSA's Office of the Chief Actuary estimate; I transcribe those estimates and run the trust fund ledger.",
    ],
    [
      "I add options without interactions, so the total is a rough guide, not a formal score, leaving out effects on the rest of the budget.",
    ],
  ],

  generations: [
    [
      "This ",
      { term: "overlapping-generations-model", text: "overlapping-generations model" },
      " is separate from the ten-year scores on Explore and Tailor.",
    ],
    [
      "These are long-run model estimates with wide uncertainty. Read them for direction and rough size.",
    ],
    [
      "In ",
      { term: "lifetime-net-taxes", text: "lifetime net taxes and welfare" },
      ", positive welfare means a generation gains, while positive lifetime net tax means that generation pays more. The two can differ, because welfare also counts wages and the return on savings.",
    ],
  ],

  states: (args) => {
    const countText =
      typeof args?.stateCount === "number" && Number.isFinite(args.stateCount) && args.stateCount > 0
        ? `the ${args.stateCount} largest states`
        : "the largest states";
    return [
      [
        `This page covers ${countText} as approximations; I do not model local income, property or sales taxes in the income-tax curves.`,
      ],
      [
        "Effective tax rate in the chart and table is income tax paid divided by AGI, comparing federal, state and combined rates.",
      ],
      [
        "The SALT table shows per-year federal deficit effects using the ",
        { term: "deficit-sign-convention", text: "deficit sign convention" },
        ", built from each state's own IRS deduction distribution.",
      ],
    ];
  },
};

/** Resolve a term reference to its visible label, short definition, and /glossary anchor. */
export function resolveTermRef(
  ref: TermRef,
  file: Pick<GlossaryFile, "entries">,
): ResolvedTerm | null {
  if (ref.term.startsWith("tier:")) {
    const key = ref.term.slice("tier:".length);
    if (key === RETIRED_TIER.key) {
      return {
        text: ref.text,
        definition: RETIRED_TIER.description,
        href: `/glossary#tier-${RETIRED_TIER.key}`,
      };
    }
    if (isFigureTierKey(key)) {
      const tier = FIGURE_TIERS[key];
      return {
        text: ref.text,
        definition: tier.description,
        href: `/glossary#tier-${tier.key}`,
      };
    }
    return null;
  }
  const entry = file.entries.find((item) => item.id === ref.term);
  if (!entry) return null;
  return {
    text: ref.text,
    definition: entry.short_def,
    href: `/glossary#${entry.id}`,
  };
}

/** Flatten one bullet's parts into visible text. */
export function bulletText(bullet: ReadingBullet): string {
  return bullet.map((part) => (isTermRef(part) ? part.text : part)).join("");
}

/** Count whitespace-separated words across one or more bullets. */
export function countWords(bullets: readonly ReadingBullet[]): number {
  const text = bullets.map(bulletText).join(" ").trim();
  if (!text) return 0;
  return text.split(/\s+/).length;
}
