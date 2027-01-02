# A second rehearsal of the move to CBO's next projection

Written on January 2, 2027, 06:01 UTC, after a rehearsal on the last commit before this branch and after I had found
the fault in section 2. The code was tried before this plan was committed, and section 4 says what that trial had shown.

CBO publishes its projections for 2027 to 2037 early in 2027. The first rehearsal was on December 28. Since then the
scores for income taxes, families, carbon taxes, gifts, the four temporary deductions and the clean-energy credits
have new methods, so I ran it again (`scripts/rehearse_new_edition.py`, a made-up projection for 2027 to 2036).

## 1. What the rehearsal showed

- Nothing is left off a page. 73 of the 75 proposals move, and none of the 143 comparisons does. The two that stay
  are archived pages with one amount for every year.
- 102 of 8,608 Python tests fail on the made-up projection, and 37 of the website's 707. Most of them type a figure, a
  year or a sentence that is due on the day.

## 2. What is wrong

**Two pages would begin again from the same amount.** Ending the minimum tax on large companies carries $18.1 billion,
and bringing the larger premium credits back $30.5 billion, both typed for fiscal 2026 and raised with the economy.
The code counts from the first year of the page. On a projection that begins with 2027 both would start with the same
amount a year later, and every year would be about 4% too low.

**About thirty tests hold a figure of February 2026 and don't say so.** They would fail on the day and hide the ones
that name something to correct. Most came with the pull requests since December 28.

**Two sentences give the page's last year as 2035.** One is on the archived page about the credits for vehicles, one on
the page about ending the premium credits.

## 3. What changes

- The typed amounts belong to fiscal 2026 (`TYPED_AMOUNT_YEAR` in `amt.py` and `ptc.py`) and grow with the
  projection's own economy from there, also when a page starts later. A test scores both pages from 2026 and from
  2027 and finds every page with an amount of this kind.
- The overlaps that Build takes off cover the ten years of the projection in use. They took the live one's.
- Those tests name their projection. The two sentences work out their years and amounts.
- `docs/BASELINE_ROLLOVER.md` has the new counts and the inputs that came since December.

Both typed amounts stay as they are. Neither rests on data, and the roadmap gets them as the next piece of work.

## 4. What I expect

- **Today nothing moves:** no page, no comparison, no sentence. An export leaves `site_data/` as it is. The trial scored
  both pages before this was written, with $217.0 billion and $365.7 billion as today.
- **On the made-up projection** the two pages come out 4% to 6% higher than in the first run, which had $221.1 billion and
  $372.7 billion. No other page changes, and no comparison moves.
- About 70 Python tests still fail there. Four compare the made-up tables with the lists in the scripts that copy CBO's
  files, and the others name a text or a figure.
