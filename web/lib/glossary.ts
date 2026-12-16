// Pure helpers for /glossary (no React, no fs, so node:test can import directly).
import { FIGURE_TIER_KEYS, FIGURE_TIERS, RETIRED_TIER } from "./tiers";
import type { GlossaryEntry, GlossaryFile, Parameter, ParameterProvenance } from "./types";

export const BENCHMARK_TIERS_GROUP = "Benchmark tiers";

export type GlossaryParameterValue = {
  id: string;
  name: string;
  display: string;
  source: string;
  provenance: ParameterProvenance;
  href: string;
};

export type GlossaryTierItem = {
  anchor: string;
  key: string;
  name: string;
  badge: string | null;
  technical: string | null;
  description: string;
  href: string;
};

export type GlossaryGroupSection = {
  id: string;
  group: string;
  entries: GlossaryEntry[];
};

/** Stable section anchor for a glossary group heading. */
export function groupAnchor(group: string): string {
  const slug = group
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
  return `group-${slug}`;
}

/** Group glossary entries in the exported group order, keeping entry order within each group. */
export function groupGlossaryEntries(file: GlossaryFile): GlossaryGroupSection[] {
  const byGroup = new Map<string, GlossaryEntry[]>();
  for (const group of file.groups) {
    byGroup.set(group, []);
  }
  for (const entry of file.entries) {
    const list = byGroup.get(entry.group);
    if (list) list.push(entry);
    else byGroup.set(entry.group, [entry]);
  }
  const sections: GlossaryGroupSection[] = [];
  for (const [group, entries] of byGroup.entries()) {
    if (!entries.length) continue;
    sections.push({ id: groupAnchor(group), group, entries });
  }
  return sections;
}

/** Index parameters.json entries by id for fast glossary joins. */
export function indexGlossaryParameters(list: readonly Parameter[]): Record<string, Parameter> {
  const byId: Record<string, Parameter> = {};
  for (const param of list) {
    byId[param.id] = param;
  }
  return byId;
}

/** Join one glossary entry's parameter_ids to their live display and source from parameters.json. */
export function resolveGlossaryParameters(
  entry: Pick<GlossaryEntry, "parameter_ids">,
  parametersById: Readonly<Record<string, Parameter>>,
): GlossaryParameterValue[] {
  const out: GlossaryParameterValue[] = [];
  for (const id of entry.parameter_ids) {
    const param = parametersById[id];
    if (!param) continue;
    out.push({
      id: param.id,
      name: param.name,
      display: param.display,
      source: param.source,
      provenance: param.provenance,
      href: `/parameters#${param.id}`,
    });
  }
  return out;
}

/** Format the source suffix after a parameter display value. */
export function parameterSourceNote(
  param: Pick<GlossaryParameterValue, "source" | "provenance">,
): string {
  if (param.source) return `. Source: ${param.source}`;
  if (param.provenance === "assumption") return ". My assumption";
  return "";
}

/** Benchmark tier items built directly from web/lib/tiers.ts, with tier-<key> anchors. */
export function benchmarkTierEntries(): GlossaryTierItem[] {
  const figureItems: GlossaryTierItem[] = FIGURE_TIER_KEYS.map((key) => {
    const tier = FIGURE_TIERS[key];
    return {
      anchor: `tier-${tier.key}`,
      key: tier.key,
      name: tier.name,
      badge: tier.badge,
      technical: tier.technical !== tier.name ? tier.technical : null,
      description: tier.description,
      href: tier.href,
    };
  });
  return [
    ...figureItems,
    {
      anchor: `tier-${RETIRED_TIER.key}`,
      key: RETIRED_TIER.key,
      name: RETIRED_TIER.name,
      badge: null,
      technical: null,
      description: RETIRED_TIER.description,
      href: RETIRED_TIER.href,
    },
  ];
}

/** Every entry anchor and benchmark-tier anchor rendered on /glossary. */
export function allGlossaryAnchors(
  entries: readonly Pick<GlossaryEntry, "id">[],
  tiers: readonly Pick<GlossaryTierItem, "anchor">[] = benchmarkTierEntries(),
): string[] {
  return [...entries.map((entry) => entry.id), ...tiers.map((tier) => tier.anchor)];
}

const ROUTE_LABELS: Record<string, string> = {
  "/explore": "Explore",
  "/budget": "Budget anatomy",
  "/build": "Build",
  "/compare": "Compare",
  "/tailor": "Tailor",
  "/ask": "Ask",
  "/social-security": "Social Security",
  "/states": "States",
  "/generations": "Generations",
  "/tracker": "Bill tracker",
  "/classroom": "Classroom",
  "/methods": "Methods",
  "/parameters": "Parameters",
  "/glossary": "Glossary",
  "/audit": "Audit",
  "/estimates": "Published estimates",
  "/data": "Data and API",
  "/changes": "What changed",
  "/about": "About",
};

const HASH_LABELS: Record<string, string> = {
  "/audit#ledger": "Audit (benchmark ledger)",
  "/audit#by-class": "Audit (by kind of policy)",
  "/audit#by-sign-size": "Audit (by direction, size and publisher)",
  "/audit#tier-leave-one-out": "Audit (tuning stress test)",
  "/audit#other-checks": "Audit (tuned rows and stress test)",
  "/audit#read-a-gap": "Audit (how to read a gap)",
};

/** Readable label for an internal route listed in `related`. */
export function relatedLabel(href: string): string {
  if (Object.prototype.hasOwnProperty.call(HASH_LABELS, href)) {
    return HASH_LABELS[href];
  }
  const base = href.split("#", 1)[0];
  if (Object.prototype.hasOwnProperty.call(ROUTE_LABELS, base)) {
    return ROUTE_LABELS[base];
  }
  return href;
}
