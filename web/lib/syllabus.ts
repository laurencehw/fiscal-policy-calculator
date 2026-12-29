// Maps standard public finance course topics to this site's problem sets and
// pages. Pure data and helpers, with no file reads or React imports.

export type SyllabusTopic = {
  id: string;
  topic: string;
  assignments: string[];
  pages: string[];
  presets: string[];
};

export type SyllabusLink = {
  href: string;
  label: string;
};

export type SyllabusRow = {
  id: string;
  topic: string;
  sets: SyllabusLink[];
  tools: SyllabusLink[];
};

export const SYLLABUS_MAP: SyllabusTopic[] = [
  {
    id: "behavior",
    topic: "Taxation, efficiency and behavioral responses",
    assignments: ["laffer_curve", "progressive_vs_flat"],
    pages: ["/tailor", "/methods", "/parameters"],
    presets: ["top-rate-39-6"],
  },
  {
    id: "incidence",
    topic: "Tax incidence and distribution",
    assignments: ["distributional_incidence"],
    pages: ["/compare"],
    presets: [],
  },
  {
    id: "deficits",
    topic: "Deficits, multipliers and dynamic scoring",
    assignments: ["deficit_financing"],
    pages: ["/methods"],
    presets: ["corporate-28pct"],
  },
  {
    id: "social-insurance",
    topic: "Social insurance and trust funds",
    assignments: ["saving_social_security", "olg_generational"],
    pages: ["/social-security"],
    presets: [],
  },
  {
    id: "generations",
    topic: "Generational accounting and overlapping-generations models",
    assignments: ["olg_generational"],
    pages: ["/generations"],
    presets: [],
  },
  {
    id: "federalism",
    topic: "Fiscal federalism and state taxes",
    assignments: [],
    pages: ["/states"],
    presets: [],
  },
  {
    id: "budget",
    topic: "Values and the budget constraint",
    assignments: ["values_to_budget"],
    pages: ["/build"],
    presets: [],
  },
  {
    id: "trade",
    topic: "Trade and tariffs",
    assignments: ["trade_tariff"],
    pages: ["/parameters"],
    presets: ["tariffs-end-added-since-2025", "tariff-all-imports-2pt"],
  },
  {
    id: "reform",
    topic: "Tax reform case study",
    assignments: ["tcja_analysis"],
    pages: ["/audit", "/estimates"],
    presets: [],
  },
];

/**
 * Resolve topic rows against live assignment titles, nav labels and preset
 * display names, dropping any entry whose label cannot be resolved.
 */
export function syllabusRows(
  map: readonly SyllabusTopic[],
  assignments: readonly { id: string; title: string }[],
  pageLabel: (path: string) => string | null,
  presetName: (id: string) => string | null,
): SyllabusRow[] {
  const titles = new Map(assignments.map((item) => [item.id, item.title]));
  return map.map((entry) => {
    const sets: SyllabusLink[] = [];
    for (const id of entry.assignments) {
      const label = titles.get(id)?.trim();
      if (label) sets.push({ href: `/classroom/${id}`, label });
    }

    const tools: SyllabusLink[] = [];
    for (const path of entry.pages) {
      const label = pageLabel(path)?.trim();
      if (label) tools.push({ href: path, label });
    }
    for (const id of entry.presets) {
      const label = presetName(id)?.trim();
      if (label) tools.push({ href: `/explore/${id}`, label });
    }

    return { id: entry.id, topic: entry.topic, sets, tools };
  });
}
