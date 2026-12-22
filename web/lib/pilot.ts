// How the static microsimulation pilot compares with the headline on one proposal's page.
import type { ModelsView } from "@/lib/types";

/** The engine's name for the model behind the headline. */
export const HEADLINE_MODEL = "CBO-Style";

/**
 * One sentence on the pilot's size next to the headline, read from the two figures in the table. Null when the
 * pilot did not score the proposal. The page used to say the pilot "runs larger than the headline on tax rises",
 * which held on one page, and only because that page's own score was too low.
 */
export function pilotComparison(results: ModelsView["results"]): string | null {
  const headline = results.find((r) => r.model === HEADLINE_MODEL);
  const pilot = results.find((r) => r.model !== HEADLINE_MODEL);
  if (!headline || !pilot) return null;
  const h = headline.ten_year_billions;
  const p = pilot.ten_year_billions;
  if (h * p < 0) return "Here it points the other way from the headline.";
  if (Math.abs(Math.abs(p) - Math.abs(h)) < 0.05) return "Here it gives the same figure as the headline.";
  return `Here it gives a ${Math.abs(p) > Math.abs(h) ? "larger" : "smaller"} effect than the headline.`;
}
