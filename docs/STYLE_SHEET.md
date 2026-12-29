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

## Words

One name for one thing, on every page.

- **Proposal**: an entry on Explore. "Preset" is the word in the code and the API.
- **Years**: what a score covers, as in "published for FY2025-2034". Not "window".
- **With economic feedback**: the view that counts what a policy does to the size of the economy. **Revenue feedback** is the money that this brings to the budget or takes from it. Its interest comes in two lines, **interest on existing debt** and **interest on added debt**. The view is a scenario: never quote its total as the calculator's score, and send a reader to the comparison with CBO on Methods.
- **Behavioral response**: what people and firms change when a tax changes. Not "offset".
- **Gap**: the distance between a figure here and a published one. An "error" is a mistake on the site.
- **Tuned**: a number set from an existing figure for the policy. Not "fitted" or "calibrated".
- **Research groups**: the organizations outside government that publish scores. Not "think tanks".
- **Snapshot**: a dated copy of the site's figures.
- "My assumption" marks a number that has no source, and "I found no score of this" says that a search came up empty.
- Say "first" and "second" or "above" and "below" on a page, because columns that stand side by side on a computer are stacked on a phone.
- A "How to read this page" box explains the figures in up to three bullets. It does not repeat the introduction.

## Signs and units

- Report fiscal totals in signed billions of nominal dollars (or trillions where abbreviated) using the deficit convention: positive adds to the deficit, negative reduces the deficit. A page says it as "Positive figures add to the deficit, and negative ones reduce it."
- State the sign in plain words alongside headline figures: "adds to the deficit" or "reduces the deficit" (or "leaves the deficit unchanged").
- Where a table mixes revenue and deficit columns, mark the sign convention directly in grouped column headers.
- Write percentage points as "pp" (for example, rate changes and unemployment changes).
- Write percent gaps and percent changes as "%".

## Groups of checks

The site sorts its comparisons with published scores into groups. Take the names from `web/lib/tiers.ts`, and never
average the groups together. On a page, write "group" or "kind of check". "Tier" is the word in the code and in the
exported data.

- **Blind tests** (`sealed`): Published scores locked before the model was run against them and never used to fix the model.
- **Option checks** (`out_of_sample`): Registered before they were first scored, with no constant fitted to their targets. Later fixes studied where they missed, so they are a practice set and not a blind test.
- **Real-policy checks** (`reconstruction`): Real proposals and laws compared with a figure that no constant is fitted to, so a miss tells us something about the model.
- **Tuned to match** (`fitted`): The calculator's amount is set from an existing figure for the policy, so closeness says nothing about accuracy.
- **No published benchmark** (`none`): No published score is on file for the exact policy.

Reserve the phrase "out-of-sample" for blind tests. Do not use it on a page for option checks, real-policy checks or tuned rows.
