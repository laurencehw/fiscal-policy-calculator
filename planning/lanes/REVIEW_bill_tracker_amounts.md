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

## 5. Outcome (December 26, 2026)

The page lists the 19 bills of section 2 and nothing else. Its data file goes from
6.3 MB to 20 KB, and 20 items leave the Changes page. No proposal's score,
comparison or average moves.

What went differently from the plan:

- **One amount in my own list was out of date.** I had copied CBO's March 2026
  estimate of the Major Richard Star Act (H.R. 2102), $78.1 billion for the bill as
  introduced. In October CBO estimated the changed text that the House took up, at
  $12.75 billion over 2027–2036. I then looked for a newer estimate of each of the
  other bills, in CBO's feed and on its site, and found none.
- **Six bills carry a note the plan did not have.** Congress passed the Star Act's
  change inside a package of veterans' bills (H.R. 9237), and that package's June text
  held versions of four other listed bills. The farm bill that became law on December
  23, 2026 is H.R. 11270, and I found no CBO estimate of it. Each note has its source,
  and the list refuses a note without one.
- **Three scripts went, where the plan has two.** `check_bill_tracker_consistency.py`
  compared the page with the hand-made file.
- **The older app wrote to its database while only reading the date of the last
  update.** It now opens the file read-only for that.
- **The status rule needed one more case.** The House Rules Committee's own
  resolutions come out of a committee, so their first step reads "approved in
  committee". I ran the rule over all 13,172 bills and read the groups by eye.

Checks: 7,065 Python tests pass and 7 skip, the type check is clean on the 30 files it
covers, and the website's 592 tests and all 82 page views of the layout check pass.

Still open, all for the lane in section 4:

- S. 3385 and H.R. 11321 are read and wait for the database.
- `bills.db` still holds the old table of amounts. Nothing reads it, and the next
  nightly run drops it.
- The final text of H.R. 9237 is not checked, so four of the notes speak of its June
  2026 text.
