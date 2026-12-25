// How Explore, Build and Compare title a group of proposals, and the line under the title.
import { ARCHIVED_AREA, ARCHIVED_NOTE } from "./lawStatus";

/**
 * The engine's name for the proposals whose figures have the least behind them
 * (ILLUSTRATIVE_GROUP_LABEL in fiscal_model/app_data.py). Data files group by it;
 * readers see ILLUSTRATIVE_TITLE.
 */
export const ILLUSTRATIVE_AREA = "Illustrative - unfitted reconstructions";

export const ILLUSTRATIVE_TITLE = "Illustrative figures";

export const ILLUSTRATIVE_NOTE =
  "These figures are rough sketches. Several of the policies have no published score to check them against. Read them for direction, and don't quote them as estimates.";

/** What the "Illustrative" chip says when a reader hovers over it. */
export const ILLUSTRATIVE_CHIP_NOTE = "Read this figure as a rough sketch, and don't quote it as an estimate.";

/** A group's title as readers see it. */
export function areaTitle(area: string): string {
  return area === ILLUSTRATIVE_AREA ? ILLUSTRATIVE_TITLE : area;
}

/** The line under a group's title, for the two groups that need one. */
export function areaNote(area: string): string | null {
  if (area === ARCHIVED_AREA) return ARCHIVED_NOTE;
  return area === ILLUSTRATIVE_AREA ? ILLUSTRATIVE_NOTE : null;
}
