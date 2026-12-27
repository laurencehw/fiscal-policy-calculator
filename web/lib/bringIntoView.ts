/**
 * Bring what a button has just made into view, for a reader whose screen ends above it (a phone) or starts
 * below it. What is already in the upper part of the screen stays where it is.
 */
export function bringIntoView(box: Element | null | undefined): void {
  if (!box) return;
  const { top } = box.getBoundingClientRect();
  if (top >= 0 && top <= window.innerHeight * 0.6) return;
  const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  box.scrollIntoView({ behavior: still ? "auto" : "smooth", block: "start" });
}
