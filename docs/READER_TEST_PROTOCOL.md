# Reader test protocol: first readings of a figure

Outside review, 12 December 2026, task 08. This protocol tests whether new readers take the right figure from the site, name the right producer and horizon, and can explain the SALT difference. It is for finding problems, not for estimating a population rate. It records what people do, not how long they stay on the site. **No sessions have been run yet.** This file sets out the method and the release threshold before any data exists, so the threshold cannot be moved to fit the results.

*Changed on 24 December 2026, before any session.* The second task asked about Penn Wharton's $1,169 billion. The page is now compared with Tax Foundation's July 2026 estimate, because the older comparison had used an amount set from an earlier Penn Wharton figure (`ERR-2026-021`). The threshold is the same.

*Changed on 26 December 2026, before any session.* The calculator's figure for the SALT page went from $740 billion to $1,175 billion, because the score now counts people who would start to itemize (`ERR-2026-029`). It is above Tax Foundation's figure instead of below it, so the expected answer to the second task changed too. The threshold is the same.

## Who

- Ten people new to the site: about three who report on policy, four who analyze it and three who teach it.
- Recruit them through the owner's network, not through the site. Nobody who has worked on the calculator takes part.
- Ask for consent to take notes. Keep no names in the results file; give each person a code such as R1, P2 or T3.

## Materials

Pin every session to one snapshot so all ten people see the same figures. Use one from after both changes above, and record its id, which looks like `2026-12-12-c788c515eace`. Open each page with `?v=<id>` where the page supports it.

1. The SALT proposal page, `/explore/salt-cap-repeal`.
2. The worked comparison, `/explore/salt-cap-repeal/worked`.
3. A Build package with opposite-sign totals, `/build?policies=corporate-15pct,aca-ptc-repeal&basis=calculator`.
4. A Build link to an archived row, `/build?policies=amt-extend-tcja-relief,top-rate-39-6`.

## Tasks

Give the tasks in this order, one at a time, without help. Start a stopwatch when the page has loaded and the task has been read out.

1. **First reading** (page 1). "What does this page say repealing the SALT cap would do to the deficit? Tell me the number you would quote." Stop the watch when the person states a figure. Write down the figure, its sign or direction word, the producer they name, and the years they name.
2. **The difference** (pages 1 and 2). "Tax Foundation says $916 billion. Why is this page's figure different?" Write down their explanation in their own words.
3. **Package** (page 3). "Quote the ten-year effect of this package for a story or a memo." Write down the figure and the direction, and whether they say who produced it.
4. **Archived row** (page 4). "Does this package save money relative to current law? By how much?" Note whether they describe an archived (pre-2025-law) amount as a new saving.
5. **Reproduce** (any page). Ask them to send a colleague, also new to the site, a link or a copied brief. Ask the colleague to reproduce the figure from what was sent. Record whether the colleague arrives at the same figure, producer and years.

## Scoring

A **correct first reading** (task 1) meets all four of these:

- the figure is +$1,109.5B on the pinned snapshot, or whatever that snapshot's figure is;
- the direction is right ("adds to the deficit" or "costs", never "saves");
- the producer is the calculator (not Tax Foundation, CBO or JCT);
- the years are FY2026-2035, or "ten years" together with the current-law baseline.

Two of the four is a partial reading, which counts as incorrect. Code task 2 as **values** (a different starting law or different years), **modeling**, **data** or **wrong**. The expected answer is modeling or data: over the same years the two figures are further apart, and the page says most of the difference is unexplained. "It does not say" or "nobody knows yet" counts as this answer. An answer that names only the different years is values, and it is wrong, because the years make the gap larger. Code task 4 as **archived amount described as a new saving: yes or no**.

## Release threshold (fixed in advance)

- At least **8 of 10** correct first readings, each within **45 seconds**.
- **No wrong-direction exports** in the automated tests. `web/lib/packageEstimate.test.ts` checks every two-policy package; `web/lib/frozenPackage.test.ts` and `web/lib/workedComparison.test.ts` check the copied brief and the worked comparison.
- **No session** in which an archived amount is described as a new saving.

If the threshold is missed, the release waits. Record each failure with the page and the wording the reader relied on, fix the wording, and run the protocol again with new readers. Never rerun it with the same readers.

## Results file

Keep one row per participant in `planning/reader_tests/<date>.csv` with these columns: `code, group, snapshot, t1_figure, t1_direction, t1_producer, t1_years, t1_seconds, t1_correct, t2_code, t2_words, t3_figure, t3_direction, t3_producer, t4_archived_as_saving, t5_reproduced, notes`. Report the counts against the threshold, and quote failures in the readers' own words. Do not report a percentage with a confidence interval.
