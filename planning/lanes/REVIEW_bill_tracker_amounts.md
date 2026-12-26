# Bill tracker: show only amounts read in CBO's own documents

Written 2026-12-26, before any code changed. No score, validation row or gate moves.

## 1. What is wrong

The live page credits the Congressional Budget Office (CBO) with a ten-year cost
for 147 bills. cbo.gov refuses the nightly job (error 403), so all 147 come from
one file typed in by hand on April 6, 2026, `bill_tracker/cbo_manual_scores.json`.
Most of the amounts in it belong to other bills.

I compared the file with the bills it is shown beside, and then opened the CBO
document it cites for every amount whose name fits its bill:

| | Amounts |
|---|--:|
| Shown on the page | 147 |
| The file's entry carries another bill's name | 115 |
| The name fits, and CBO's document gives that effect on the deficit | 8 |
| The name fits, but CBO's amount is spending that needs a later appropriation, and CBO gives no such effect on the deficit | 14 |
| The name fits, but the sign is wrong (H.R. 2701: CBO has $8 million less, the page had more) | 1 |
| The name fits, but the cited document is about something else | 9 |

The eight are H.R. 1, H.R. 5343, S. 564, S. 1533, H.R. 5346, S. 1657, S. 3119 and
H.R. 197.

Three other things on the same page are untrue:

- It says the amounts are updated nightly. No nightly run has ever fetched one.
- Its statuses miss steps. A House bill that the Senate has received is listed as
  "Introduced" or "In committee", and so is one waiting for the President.
- The Changes page announces new CBO estimates that came from the same file.

## 2. The list that replaces the file

`bill_tracker/cbo_estimates_read.csv`, 19 bills. For each one I opened CBO's page or
document and copied the version CBO estimated, its date, the years, the effect on
spending, on revenue and on the deficit, and any spending that needs a later
appropriation. H.R. 1968's amount is the rounded one in CBO's report on the laws of
2025, because CBO printed no separate estimate that I found.

A bill goes in only when the bill database holds it, so that its status can be
shown. That leaves out two I have read: S. 3385 (the database never received it)
and H.R. 11321 (the database still has it in committee, and it has cleared both
chambers). H.R. 197 is left out because its effect is under $500,000.

The list is not complete, and the page says so and links to CBO's own list.

## 3. What changes

1. `bill_tracker/cbo_list.py` reads the list and refuses a bad row: a bill twice,
   a link that is not CBO's, years that are not a ten-year estimate's, or a total
   that is not spending less revenue.
2. The export, the old app and the database's own queries read amounts from the
   list and from nowhere else. The table of amounts in `bills.db` is dropped the
   next time the nightly job opens it.
3. The hand-made file goes, with the two scripts that served it and the module that
   looked for amounts on cbo.gov and matched them to bills by similar titles.
4. A bill's status is worked out from congress.gov's text for its last step and the
   chamber it began in, and the page prints the date of that step.
5. `site_data/tracker/index.json` holds the listed bills only, and
   `tracker/scored.json`, which no page read, goes.
6. The Changes page drops the items made from the hand-made file. It names a bill
   when one is added to the list.
7. The page says what it holds, what was wrong until today, and that a bill that is
   not law when this Congress ends on January 3, 2027 lapses.
8. `ERR-2026-030`.

## 4. What this leaves for the next lane

The nightly job itself: it reads at most 250 bills a night and then moves its marker,
so about a third of this Congress's bills are missing, and "119" is typed in three
places. That lane has to be done by January 3, 2027.
