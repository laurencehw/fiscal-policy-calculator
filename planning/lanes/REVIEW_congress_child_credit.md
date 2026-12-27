# The monthly child credit of the American Family Act

Written on 27 December 2026, before any score of the new page and before the
2021 credit's page was run again. This is the third of the six proposals in
`planning/ROADMAP.md` that the new Congress may debate. I moved it ahead of the
Keep Your Pay Act (S. 4042), because that bill contains the same credit.

## 1. What is missing, and what is wrong

**No page has this proposal.** The site scores the 2021 child credit
(`ctc-expansion-2021`). The bill its supporters carry now pays more, rises with
prices, pays by the month and phases out by other rules.

**The number of children never changes.** The 2021 credit's page counts 69.0
million children under 18 in every year from 2026 to 2035. It takes them from the
Census Bureau's survey of March 2024 and does not say that it keeps the number
fixed. CBO expects fewer children every year:

| Children, millions | under 6 | 6 to 16 | 17 | all |
|---|--:|--:|--:|--:|
| The survey file | 20.35 | 44.65 | 4.02 | 69.02 |
| CBO, 2024 | 22.35 | 46.07 | 4.46 | 72.88 |
| CBO, 2026 | 22.01 | 45.04 | 4.43 | 71.48 |
| CBO, 2030 | 21.32 | 43.15 | 4.16 | 68.63 |
| CBO, 2035 | 20.78 | 40.93 | 4.00 | 65.71 |

CBO's own cost of today's credit shows the same thing. It grows 12.8% from 2026
to 2035 ($126.0B to $142.1B). The amount per child grows 22.7% ($2,200 to $2,700)
and the number of children under 17 falls 8.0%, and the two together make 12.9%.

The file also starts too low. It gives every family the average weight of its
adults, and children under 6 carry higher weights in the survey than their
parents do.

I found this while planning the new page. Both pages price a credit per child
from the same file, so the older one is corrected here too, and
`errata.json` gets an entry.

## 2. The bill

[H.R. 2763](https://www.govinfo.gov/content/pkg/BILLS-119hr2763ih/html/BILLS-119hr2763ih.htm),
the American Family Act, introduced by Rep. DeLauro on April 9, 2025 with 215
cosponsors by November 2026. S. 1393 is the same text. It ends today's credit
(section 24) and puts two in its place.

- **Section 24A, by the month.** $300 for a child who is 6 to 17 at the end of the
  month, 120% of that for a child under 6, and 800% of it for the month of birth in
  place of the monthly amount. The $300 rises with the CPI-U from 2026 (base year
  2024) and the increase is rounded to $10.
- **First phase-out.** A month's credit falls by a twelfth of 5% of income above
  $150,000 for a couple, $112,500 for an unmarried parent and $75,000 for a
  separate return. These rise with the CPI-U too (base year 2022, the increase
  rounded to $5,000). This phase-out stops when $166.67 a child is left, which is
  $2,000 a year, or at the second threshold if that comes first. The $166.67 is not
  indexed.
- **Second phase-out.** Another 5% of income above $400,000, $300,000 and $200,000,
  down to nothing. Not indexed.
- **All of it is refundable**, whatever the parents earn. A taxpayer number is
  enough for the child.
- **Section 24B.** $500 for every other dependent, as today, with the second
  thresholds above. Not refundable, not indexed.

**Some families would get less than today.** Today's credit is $2,200 a child in
2026 and $2,700 in 2035, and couples keep all of it up to $400,000. The bill leaves
them $2,000. The 2021 credit's page lets a family keep today's amount where that is
larger. This page must not, because the bill ends today's credit.

**Dates.** The bill starts with 2025, which is over. The page counts from 2026, the
first year of the site's ten, with the bill's own amounts for each year.

## 3. The method

New module `fiscal_model/monthly_child_credit.py`, on the families, incomes, tax
brackets and today's credit of `credits_current_law.py`. For each family and year:

    allowance   = amount × (children 6 to 17 + 1.2 × children under 6)
    reduction 1 = the smallest of 5%/12 × (income − first threshold),
                  allowance − $166.67 × children,
                  5%/12 × (second threshold − first threshold)
    reduction 2 = 5%/12 × (income − second threshold)
    month       = allowance − reduction 1 − reduction 2, at least zero
    year        = 12 × month + births × (month with a birth − month)

`births` is the family's children under 6 times CBO's share of children under 6 who
are under one. In a month with a birth one of them counts 8 times the amount in
place of 1.2.

- **Today's side** is today's child credit and the $500 credit for every other
  dependent, phased out together and refunded by the rules of Schedule 8812. The
  older page already does this for 17-year-olds. **The bill's side** is the monthly
  credit, and the $500 credit against whatever tax is owed.
- **The number of children** in each of the three age bands is CBO's for the year,
  from its January 2026 population projection ([CBO, demographic
  projections](https://www.cbo.gov/publication/57059); the file is
  `data/economic/demographic/population_census_2026-01.csv` in `US-CBO/cbo-data`, at
  the commit the other CBO tables use). The weight of a family with children is
  multiplied by `1 + a × (children under 6) + b × (6 to 16) + c × (17)`, with `a`, `b`
  and `c` solved so that the three totals are CBO's. Families without children keep
  their weights.
- **Prices** are CBO's CPI-U by tax year, as on the two pages of S. 4083.
- **Unmarried parents** get the head-of-household schedule and thresholds, as on the
  older page. The survey does not mark separate returns.
- **No response.** Nobody works more or less because of the credit, and everybody
  who qualifies claims it, as on the older page.

## 4. What can move, and what I expect

Written before running anything. The new page's range comes from arithmetic on the
table above: about $290B a year before phase-outs, about $40B taken back, and about
$118B for the credit it replaces.

| | Now | Expected |
|---|--:|--:|
| New page, FY2026–2035 | | +1,150 to +1,500, about +1,320 in the middle |
| Its first year | | +115 to +150 |
| `ctc-expansion-2021`, FY2026–2035 | +700.4 | +680 to +715 |
| `ctc-expansion-2021`, first and last year | 83.1 and 58.4 | 84 to 89, and 53 to 58 |
| Its comparison (17-year-olds left out, 2027–2036) | +580.8, 5.0% over 553.2 | +560 to +585 |

Every other page and comparison stays where it is. The "Who pays" table of the 2021
credit can move by a few tenths of a point. The correction happens to bring the
comparison closer to Tax Foundation's figure or leave it where it is. That is not
its reason, and it stays whatever it does to the gap.

**A check on today's credit.** With CBO's children, the file's cost of today's credit
for children and other dependents should be within 6% of CBO's own line in every year
from 2026 to 2035.

## 5. What stays out

- Families in Puerto Rico, who would qualify. The survey does not cover them.
- Who has a Social Security number. Today's credit needs one for the child and for a
  parent, and the bill does not. The file cannot tell, so it gives today's credit to
  children who do not get it, and the page's cost is too low by that much.
- The choice to use the income of one of the two years before. It lowers the
  phase-out for some families.
- Families who do not claim a credit they could have. Counting everybody makes the
  cost too high.
- Self-employment, farm, rental and pension income, which the file lacks. On the older
  page, adding it back would lower the score by about 8%.
- The month in which the money goes out. Like every page on income tax, this one books
  a whole tax year in the fiscal year of the same number.
- The cost of running a monthly program.

## 6. Outside scores

I have opened none of this bill. They are looked for after the calculator's first
score is written down here and committed. A published figure becomes the page's
comparison only if a document prints it for this bill, and the comparison is a
real-policy check, because every amount comes from the bill, the survey and CBO.

## 7. What would show that the method is wrong

1. The new page falls outside its range in §4 and I cannot say which part of the
   arithmetic was wrong.
2. Today's credit misses CBO's line by more than 6% in any year.
3. Any page or comparison not named in §4 moves.
4. A family gets a negative credit, or more than its allowance.

## 8. The first score, 27 December 2026

Run once with the method of §3, with no outside score of the bill opened.

| | Expected in §4 | First run |
|---|--:|--:|
| New page, FY2026–2035 | +1,150 to +1,500 | **+1,474.8** |
| Its first year | +115 to +150 | 142.7 |
| `ctc-expansion-2021`, FY2026–2035 | +680 to +715 | +705.2 |
| its first and last year | 84 to 89, and 53 to 58 | 87.1 and 56.4 |
| Its comparison, 2027–2036 | +560 to +585 | +576.3, 4.2% over 553.2 |

By year the new page has 142.7, 142.2, 148.0, 141.0, 146.7, 148.2, 153.8, 147.2, 152.5
and 152.5. It moves in steps, because the monthly amount and today's credit are both
rounded and do not step in the same years.

**The check on today's credit failed.** I had written 6% as the most it may miss CBO's
line by. It is 4.7% under in 2026, 6.1% under in 2030 and 7.7% under in 2034.

| Today's credit, $B | 2026 | 2030 | 2035 |
|---|--:|--:|--:|
| The file, children only | 115.5 | 120.1 | 127.0 |
| The file, with other dependents | 120.0 | 124.7 | 131.5 |
| CBO | 126.0 | 132.7 | 142.1 |

Part of the shortfall was known. The file lacks self-employment, farm, rental and
pension income, so some families look too poor for the full credit. That makes today's
credit too small and the page's cost too large.

**Where the check misses.** The IRS publishes the credit by income for 2023
([Table 3.3](https://www.irs.gov/statistics/soi-tax-stats-individual-income-tax-returns-complete-report-publication-1304),
in the repository). Beside it, the file on 2023's law with CBO's children:

| Income | IRS, $B | The file, $B |
|---|--:|--:|
| under $25,000 | 13.6 | 5.1 |
| $25,000 to $50,000 | 27.7 | 21.7 |
| $50,000 to $100,000 | 33.1 | 33.2 |
| $100,000 to $200,000 | 30.6 | 36.3 |
| $200,000 and over | 13.9 | 17.3 |
| All | 118.9 | 113.4 |

The file has too little credit at the bottom and too much above $100,000. For the new
page the two pull in opposite directions. Today's credit is too small in all, which
makes the cost too large. Too many children are in families whose monthly credit is
phased out, which makes it too small. Moving the file to the IRS's incomes is the
household-file lane in `planning/ROADMAP.md`, and I do not start it here.

## 9. One change before the second run

**The weights depend on family size.** The formula in §3 adds a number to the weight
for every child. A family with one child aged 6 to 16 is multiplied by 0.95 in 2035 and
a family with three by 0.86, and one with six by 0.71. CBO projects children by age and
says nothing about family size, so nothing supports that. I saw it when I printed the
range of the weights beside the first score.

**In its place.** The weight of a family with children is multiplied by the average,
over its children, of three numbers, one for each age band. The three are solved so
that the totals are CBO's, as before. A family with three children aged 6 to 16 is then
multiplied by the same number as a family with one.

**What I expect.** Both pages and the comparison move by less than 1%. Today's credit
moves by less than half a point against CBO's. Nothing else in the method changes.

## 10. The second score, which the page uses

Still with no outside score of the bill opened.

| | First run | Second run |
|---|--:|--:|
| New page, FY2026–2035 | +1,474.8 | **+1,474.8** |
| By year | 142.7 … 152.5 | 142.4, 142.0, 147.8, 140.9, 146.7, 148.3, 153.9, 147.4, 152.7, 152.8 |
| `ctc-expansion-2021`, FY2026–2035 | +705.2 | +705.0 |
| Its comparison, 2027–2036 | +576.3 | +576.5, 4.2% over 553.2 |
| Today's credit against CBO, 2026 and 2034 | −4.7%, −7.7% | −4.6%, −7.7% |

The weights in 2035 now run from 0.90 to 1.06 of the survey's, where they ran from
0.65 to 1.17. The scores hardly notice.

**What the score is made of.** Over the ten years the bill pays $2,704.6B in monthly
credits and ends about $1,230B of today's. Raising the $300 with prices is $566.1B of
the cost, the larger amount under 6 is $152.0B, and the month of birth is $79.3B.

**Who gets less.** In 2026, 2.9 million families with children (7% of them) get $279
less on average, and in 2035 it is 3.5 million (10%) and $812. Half of them have an
income above $290,000 in 2026. The bill leaves them $2,000 a child, and today's credit
is $2,200 and rises.

## 11. The outside score, opened after §10 was committed

**The Tax Policy Center: +$1,353.5B over FY2026–2035.** The figure and its ten years
are in Table 1 of a brief by Margot Crandall-Hollick and Elaine Maag ([Urban Institute,
December 17, 2026](https://www.urban.org/sites/default/files/2026-12/Review-of-Child-Tax-Credit-And-Earned-Income-Tax-Credit-Legislation-in-the-119th-Congress-and-a-Look-Ahead.pdf)),
from the center's tables T26-0029 and T26-0031. The center first rounded it to $1.4
trillion [on June 1](https://taxpolicycenter.org/taxvox/american-family-act-would-mark-significant-investment-low-and-moderate-income-families).

| $B | 2026 | 2027 | 2028 | 2029 | 2030 | 2031 | 2032 | 2033 | 2034 | 2035 | Total |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Tax Policy Center | 133.9 | 127.7 | 133.1 | 135.3 | 135.1 | 134.9 | 138.3 | 135.6 | 139.9 | 139.7 | 1,353.5 |
| Calculator, §10 | 142.4 | 142.0 | 147.8 | 140.9 | 146.7 | 148.3 | 153.9 | 147.4 | 152.7 | 152.8 | 1,474.8 |

The calculator is **9.0% over**. The terms are close: the same bill, the same ten years
and today's law with its $2,200 credit. The center's model is its version of March 2025,
so its incomes and prices come from an older projection. The brief does not say what it
assumes about families who do not claim, or how it raised the $300.

**What explains the gap.** Today's credit does, for the most part. Over the ten years the
file has $1,260.7B of it and CBO projects $1,345.2B. With CBO's amount the calculator
would give $1,390.3B, which is 2.7% over. §8 found that shortfall before this score was
opened. I leave the method as it is, because changing it now would mean changing it after
seeing the answer.

**The other published numbers in the brief.** In 2026 the center has 75% of tax units with
children paying less and 11% paying more, by $500 on average. The calculator has 90% and
7%, and $279. The center counts 51.9 million units with children and the calculator 39.5
million families with a child under 18, so the center's count includes older dependents.

I looked for other scores of this bill and found none with a ten-year figure. The Budget
Lab at Yale and the Penn Wharton Budget Model scored S. 4042, which contains the same
credit, and those pages stay closed until that lane has its own first score.

## 12. Outcome, 27 December 2026

The page, its comparison, the Methods section and `ERR-2026-034` are built.

| $B | Expected (§4) | Result |
|---|--:|--:|
| New page, FY2026–2035 | +1,150 to +1,500 | **+1,474.8** |
| Its first year | +115 to +150 | +142.4 |
| `ctc-expansion-2021`, FY2026–2035 | +680 to +715 | **+705.0** |
| Its first and last year | 84 to 89, and 53 to 58 | 86.9 and 56.6 |
| Its comparison | +560 to +585 | +576.5, 4.2% over (was 5.0%) |

**The four checks of §7.** One failed. Today's credit is 4.6% to 7.7% under CBO's line,
where 6% was allowed (§8). The new page is inside its range, near the top. No page or
comparison moved that §4 does not name. No family in the file gets a negative credit or
more than its allowance (`tests/test_american_family_act.py`).

**A slip in §11.** The amounts of today's credit there were added up after rounding. The
file has $1,260.6B and not $1,260.7B, and with CBO's amount the calculator would give
$1,390.2B and not $1,390.3B. The page and the tests use the exact figures.

**Who gets the money.** The page's table gives the top fifth 22% of it, and the Tax Policy
Center gives the top fifth 1%. Most of that is the ranking. The center counts more kinds
of income, allows for the size of the family and puts the same number of people in each
fifth. With Social Security counted and those two rules, the same families give:

| Share of the money | Lowest | Second | Middle | Fourth | Top |
|---|--:|--:|--:|--:|--:|
| Tax Policy Center | 33% | 27% | 22% | 16% | 1% |
| Calculator, ranked that way | 32% | 23% | 20% | 20% | 4% |
| Calculator, as on the page | 18% | 15% | 21% | 24% | 22% |

The page says this. Changing the ranking of every "Who pays" table is a question for the
household file's own piece of work.

**The averages.** The real-policy checks go from 25.8% over 58 to 25.5% over 59. Without
the new row they would be 25.8% again, because the older credit's row improves by less
than a point. No option check moves.

**Left for later.** The page on the Working Americans' Tax Cut Act keeps the survey's
number of children per return in every year. With CBO's falling number its tax cut would
cost $1,452.8B in place of $1,469.6B, 1.1% less. That belongs to the household file, where
the level of the credit has to be settled first: with CBO's number of children the credit on
those returns would be 7% to 10% under CBO's line, and it is 2% under to 10% over it now.
