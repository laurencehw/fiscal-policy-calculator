// Assignment links for Classroom problem sets: lock a link to one level, stamp
// the figures snapshot it was made on, and carry an optional course label in
// the URL fragment so the browser never sends it to the site.
import { LEVEL_LABELS, type Level } from "./classroom";
import { linkVersion, longDate, staleNotice } from "./share";

export type Assigned = {
  lock: boolean;
  level: Level | null;
  v: string;
};

export type CurrentFigures = {
  ref: string;
  baseline: string;
};

const COURSE_MAX = 40;

function cleanCourse(raw: string): string {
  return raw
    .replace(/[^A-Za-z0-9 ./-]/g, "")
    .trim()
    .slice(0, COURSE_MAX)
    .trim();
}

export function assignedFrom(params: URLSearchParams, levels: readonly Level[]): Assigned {
  const rawLevel = params.get("level");
  const level = levels.find((l) => l === rawLevel) ?? null;
  const v = linkVersion(params.get("v"));
  const lock = params.get("lock") === "1" && level !== null;
  return { lock, level, v };
}

export function assignedQuery(level: Level, v: string): string {
  const params = new URLSearchParams();
  params.set("level", level);
  const cleanV = linkVersion(v);
  if (cleanV) params.set("v", cleanV);
  params.set("lock", "1");
  return params.toString();
}

export function courseFromHash(hash: string): string {
  if (!hash.startsWith("#course=")) return "";
  try {
    return cleanCourse(decodeURIComponent(hash.slice("#course=".length)));
  } catch {
    return "";
  }
}

export function courseHash(label: string): string {
  const clean = cleanCourse(label);
  return clean ? `#course=${encodeURIComponent(clean)}` : "";
}

export function assignedLink(origin: string, pathname: string, level: Level, v: string, course: string): string {
  return `${origin}${pathname}?${assignedQuery(level, v)}${courseHash(course)}`;
}

function isStale(v: string, currentRef: string): boolean {
  return Boolean(v && staleNotice(v, currentRef) !== null);
}

export function assignedNotice(
  assigned: Assigned,
  current: CurrentFigures,
): { text: string; stale: boolean } | null {
  if (!assigned.lock || !assigned.level) return null;
  const level = LEVEL_LABELS[assigned.level].toLowerCase();
  const ref = linkVersion(current.ref);
  const baseline = current.baseline.trim();
  const basePart = baseline ? `, ${baseline}` : "";
  const assignedV = linkVersion(assigned.v);

  if (!assignedV) {
    const todayDate = ref ? longDate(ref) : "";
    const detail = [todayDate, baseline].filter(Boolean).join(", ");
    const paren = detail ? ` (${detail})` : "";
    return {
      text: `Assigned at the ${level} level. Answers are checked against today's figures${paren}.`,
      stale: false,
    };
  }

  if (isStale(assignedV, ref)) {
    return {
      text: `Assigned at the ${level} level on the figures of ${longDate(assignedV)}. I have recomputed the numbers since, on ${longDate(ref)}. Answers here are checked against today's figures, so a worked number from your instructor may differ. Tell your instructor.`,
      stale: true,
    };
  }

  return {
    text: `Assigned at the ${level} level on the figures of ${longDate(assignedV)}${basePart}. Those are the figures the site serves now.`,
    stale: false,
  };
}

export function submissionLine(assigned: Assigned, current: CurrentFigures): string {
  const ref = linkVersion(current.ref);
  if (!ref) return "";
  const baseline = current.baseline.trim();
  const basePart = baseline ? `, ${baseline}` : "";
  const base = `Checked against the figures of ${longDate(ref)} (${ref})${basePart}.`;
  const assignedV = linkVersion(assigned.v);
  if (assigned.lock && assignedV && isStale(assignedV, ref)) {
    return `${base} Assigned on the figures of ${longDate(assignedV)} (${assignedV}).`;
  }
  return base;
}
