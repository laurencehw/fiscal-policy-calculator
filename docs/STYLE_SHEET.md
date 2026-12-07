# Style sheet

Rules for reader-facing copy on the site and in exported strings.

## Spelling

- Use US English everywhere a reader can see it (behavior, labor, favor, color, neighbor, honor, specialized, modeled, modeling, labeled, canceled, traveled, totaling, center, license, defense, program, judgment, analyze, aging, gray, itemized, aluminum, enrollment).
- Do not alter data keys, compared enum or status values, ids, file names, URLs, HTML attributes (such as `aria-labelledby`), published work titles, bill titles, or direct quotations.

## Voice and punctuation

- Write in plain English.
- Use first person ("I") where the site speaks for the author.
- Use sentence case for headings, table headers, badges, and buttons.
- Do not use em-dashes. Use commas, parentheses, colons, or a second sentence instead.
- Do not use marketing words, hype, or unsupported accuracy claims (no "confidence interval", "p-value", "CBO-verified", "official accuracy", or "certified").

## Signs and units

- Report fiscal totals in signed billions of nominal dollars (or trillions where abbreviated) using the deficit convention: positive adds to the deficit, negative reduces the deficit.
- State the sign in plain words alongside headline figures: "adds to the deficit" or "reduces the deficit" (or "leaves the deficit unchanged").
- Where a table mixes revenue and deficit columns, mark the sign convention directly in grouped column headers.
- Write percentage points as "pp" (for example, rate changes and unemployment changes).
- Write percent gaps and percent changes as "%".

## Validation tiers

Use the tier vocabulary defined in `web/lib/tiers.ts`. Never pool tiers together.

- **Sealed** (`Sealed checks`): Published scores locked before the model was run against them, never used to fix the model, and never pooled with the other tiers.
- **Pre-registered** (`Pre-registered predictions`): Registered before first scored with no constant fitted to its target, though later fixes studied where these rows missed, making this tier closer to a development set than to a sealed test.
- **Unfitted** (`Unfitted reconstructions`): Scored against a published figure that no constant is fitted to, so a miss tells us something about the model.
- **Calibrated** (`Calibrated references`): A constant in the module is chosen to reproduce the target score, so closeness here follows by construction and is not an independent test.
- **No benchmark** (`No published benchmark`): No published benchmark is scored against this exact figure.

Reserve the phrase "out-of-sample" for sealed checks. Do not use it to describe pre-registered development rows, unfitted reconstructions, or calibrated references.
