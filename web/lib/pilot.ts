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

/**
 * The note under the table. The pilot's own row says how it works when it has a figure. When it has none, that row
 * holds the reason, so the note says what the pilot is.
 */
export function pilotNote(results: ModelsView["results"]): string {
  const comparison = pilotComparison(results);
  if (!comparison)
    return (
      "The static microsimulation is a pilot. It works out one year's income tax for households in the Census " +
      "Bureau's survey, with no behavioral response. It is not the Tax Policy Center's model."
    );
  return (
    "The first row is the headline above. The static microsimulation is a pilot, and it is not the Tax Policy " +
    `Center's model. ${comparison} Where the two disagree, the gap gives a sense of how much the answer depends ` +
    "on method, though it is not an official range."
  );
}
