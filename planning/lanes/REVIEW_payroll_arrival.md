# When the tax above the Social Security maximum arrives

*Registered on December 28, 2026, before any of it was run. Branch `claude/payroll-arrival`, on top of
`claude/medicare-employer-half` (pull request 456).*

This is the first item on the [roadmap](../ROADMAP.md).

## 1. What is wrong

Three proposals change how much of a worker's pay the 12.4% Social Security tax falls on: ending the
maximum, taxing pay above $250,000, and raising the maximum until it covers 90% of earnings. Their
yearly amounts have two faults.

1. **The first fiscal year takes nine months of a year's tax.** That is right for a tax on every
   paycheck. It is wrong above the maximum ($184,500 in 2026), because the maximum counts pay from
   January on. Somebody who earns $300,000 passes it in August, and somebody who earns $240,000 in
   October, after the fiscal year has ended.
2. **Every later fiscal year takes the calendar year of the same number whole.** A fiscal year ends on
   September 30. It holds the tax on the last three months of the calendar year before, which is when
   much of this tax is paid, and only the first nine months of its own.

Wages below the maximum have the opposite fault. If the pay above it comes late, the pay below it comes
early. The page that raises the rate to 13.4% counts nine months there too.

The cross-check with two open-source tax models has a mistake of the same kind. One of them,
Tax-Calculator, counts calendar years. For ending the maximum, the calculator's first year beside it
holds nine months instead of twelve.

## 2. Method

**When pay passes a level.** Pay is taken to be even over the year. By the end of September a worker
has been paid three quarters of the year's pay, so the wages above a level *L* paid by then are

> ¾ × (wages above *L* ÷ ¾ in a full year).

The right side is read from the table that already prices these pages, the Social Security
Administration's count of workers by pay for 2025. For wages between two levels the same line is
subtracted for the upper one. The share of a year's tax that arrives in its own fiscal year is then

| Wages | Paid by the end of September |
|---|--:|
| Above the maximum | 57.6% |
| Between the maximum and the level that covers 90% of earnings | 56.1% |
| Above $250,000 | 58.3% |
| Below the maximum | 78.3% |
| All wages | 75% |

The last three rows are one assumption: 57.6% of the 16% of wages above the maximum and 78.3% of the
84% below it make 75% of all.

**From calendar years to fiscal years.** The calculator will work out whole calendar years for these
designs. The step that times the income tax (`receipts_timing.py`, pull request 452) then moves the
rest of each year to the next fiscal year. What other taxes lose moves with the tax, because it comes
out of the same pay.

**Who else.**
- *The 13.4% rate* gets the 78.3%.
- *New state and local workers* keep nine months. Few of them earn more than the maximum. Their page
  moves by a rounding, because each calendar year's loss of other taxes now goes with its own year.
- *A tax on all wages* does not change. It is figured on CBO's wages for each fiscal year.

**Sources.**
- *Employers send the money in within days.* An employer with more than $50,000 of these taxes in a
  year of looking back has to deposit them within about a week of payday, and the next business day once
  $100,000 has built up. Smaller ones deposit by the 15th of the next month
  ([IRS, topic 757](https://www.irs.gov/node/68486)). The calculator ignores the few days.
- *Nine months is CBO's own rule for a tax on wages below the maximum.* Its estimate of December 9, 2011
  for the payroll tax cut of 2012 puts 75.0% of the cost in fiscal 2012 and 25.0% in fiscal 2013
  ([H.R. 3630, off-budget revenues](https://democrats-rules.house.gov/sites/democrats.rules.house.gov/files/HR3630cbo.pdf)).
- *Pay is close to even.* Before seasonal adjustment, 73.8% to 74.0% of a year's wages and salaries were
  paid by September in 2022, 2023 and 2024
  ([Bureau of Economic Analysis, series NA000275Q](https://fred.stlouisfed.org/series/NA000275Q)). If all
  of the missing point belonged to workers above the maximum, who have 31% of all pay, 52% to 53% of
  the tax above it would arrive by September instead of 57.6%. That would take about $12 billion more off
  the ten-year score of ending the maximum, less than 1%.

**What I did not choose.** CBO's first years are lower than this rule gives. In its options the first
year is 29% to 31% of the second for the three designs above, where this rule gives about 56%. CBO's
new flat payroll tax starts slowly too: its first year is 48% of the second, where nine months make 73%.
A delay of about a quarter would fit both (49% and 27%). I found no document that describes one, and
CBO's estimates for one more point of the taxes that exist already come much closer to nine months (64%
and 71%). So the calculator has no such delay, and its first year stays above CBO's. Another candidate is
that people take pay in December, before the tax begins. The Joint Committee's table for the 2010 health law has more from the
higher Medicare tax on high pay in its first year, 2013, than in 2014 (13.3 and 6.0 billion), which is
what one would see if people did that
([JCX-61-09](https://www.finance.senate.gov/download/2009/12/19/estimated-revenue-effects-of-the-managers-amendment-to-the-revenue-provisions-contained-in-the-patient-protection-and-affordable-care-act-jcx-61-09&download=1)).
That is my reading of the table, and the calculator leaves it out as well.

## 3. What I expect

These come from today's yearly amounts and the shares above, by hand. Only the code is missing.

**Pages**, in billions for 2026 to 2035:

| Page | Today | Expected | First year |
|---|--:|--:|--:|
| End the maximum (`ss-cap-eliminate`) | -1,766.2 | -1,725 to -1,705 | 113.5 to about 87 |
| Tax above $250,000 (`ss-donut-250k`) | -1,552.5 | -1,502 to -1,481 | 84.2 to about 65 |
| Maximum at 90% of earnings (`ss-cap-90pct`) | -902.8 | -882 to -868 | 58.1 to about 43.5 |
| Rate to 13.4% (`ss-payroll-rate-13-4`) | -390.6 | -396 to -392 | nothing before 2028 |
| New state and local workers (`ss-cover-state-local`) | -130.6 | within 0.2 of it | nothing before 2027 |

**Comparisons** (over means a larger amount than the published one):

| Comparison | Gap today | Expected |
|---|--:|--:|
| `ss_eliminate_cap` | 3.3% under | 5.5% to 6.7% under |
| `ss_donut_250k` | 2.1% under | 5.3% to 6.5% under |
| `ss_cap_90_pct` | 16.5% over | 12.3% to 13.6% over |
| `ss_cover_state_local` | 0.9% under | within 0.1 point of it |

Two of the four get further from CBO and one gets closer. The real-policy checks stay near 30.5% on
average. No option check moves, because all of those with a payroll tax fall on every dollar of wages.
The two that get worse were close for a wrong reason: a first year far above CBO's made up for part of
nine later years below it.

**The cross-check** (ending the maximum, 2026 to 2035):

| | Today | Expected |
|---|--:|--:|
| Beside Tax-Simulator, after responses, fiscal years | 26.5% smaller | 28% to 29% smaller |
| Beside Tax-Calculator, before responses, calendar years | 2.8% larger | 4.7% to 5.3% larger |

**Also.** Three of Build's five starting packages end the maximum, and move by as much as its page. The
view with economic feedback of these pages moves with their score.

**Nothing else moves.** All other pages and rows have to be the same to the last digit.

## 4. What would show a mistake

- **Nothing is lost.** What arrives in the ten fiscal years and in the one after them has to add up to
  the ten calendar years, to the last digit.
- **The shares have to make three quarters.** Above and below any level, weighted by the wages there,
  they come to 75%. Above the table's last class, where pay is taken to thin out by a constant power,
  the share is ¾ to that power. It has to be higher above $250,000 than above the maximum.
- **The tax above $250,000** meets the maximum near the end of the window. From then on its share has to be
  the one of ending the maximum.
- **CBO's first years.** The calculator's come closer to CBO's and stay above them.
- **A page outside its range** is a miss and gets reported as one.

## 5. Texts

The pages of the four proposals say where the first year stands beside CBO's. They, Methods, the
documentation, the note on the gap of the 90% maximum (a draft in pull request 456) and the correction
notice get the new figures after the run. A gap below 15% needs no note, so that draft comes out
again if the comparison ends where I expect it.
