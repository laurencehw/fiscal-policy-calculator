// The links to a long page's sections, and which of those sections is being read.

/** A link to a section. A `sub` one leads to a part of the section before it. */
export type JumpLink = { label: string; href: string; sub?: boolean };

/**
 * The last section whose heading has passed under the links, by its place in the
 * list, or null above the first one. `tops` are the sections' distances from the
 * top of the screen, null for one that is not on the page. At the end of the page
 * it is the last section, which can be too short to reach the top.
 */
export function currentSection(tops: readonly (number | null)[], under: number, atEnd = false): number | null {
  let found: number | null = null;
  tops.forEach((top, index) => {
    if (top !== null && (atEnd || top <= under)) found = index;
  });
  return found;
}

/** The section that the current link is a part of, by its place in the list, or null when the link is no part of one. */
export function parentSection(links: readonly JumpLink[], current: number | null): number | null {
  if (current === null || !links[current]?.sub) return null;
  for (let at = current - 1; at >= 0; at--) if (!links[at].sub) return at;
  return null;
}
