// Which of a page's sections is being read, for the links that stay at the top of the screen.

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
