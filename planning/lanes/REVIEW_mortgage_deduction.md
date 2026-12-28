# Ending the mortgage interest deduction, worked out on tax returns

Written on 28 December 2026, before any figure of the new method was computed. It is item 2 of
`planning/ROADMAP.md`. The branch starts from pull request 470.

## 1. What is wrong

**One comparison starts from an amount of an older law.** `eliminate_mortgage` prices an end to the
deduction at $25.0 billion a year, growing 3%. That is what the deduction cost in 2024, when the cap
on state and local taxes was $10,000 and few people itemized. The law of July 2025 raised the cap to
$40,000, so more people itemize and more of them deduct their mortgage interest. The Joint
Committee's newest list has $52.9 billion for fiscal 2026. The comparison reads −$245.0 billion
against Tax Foundation's −$367.9 billion, 33.4% under. Its notes say where the amount comes from.

**The amount cannot follow the law.** The cap goes back to $10,000 in 2030. The Joint Committee has
the cost falling from $54.8 billion in 2029 to $37.5 billion in 2030. An amount that grows 3% a year
does not fall.

**Two documents describe it wrongly.** `planning/ROADMAP.md` says "The page starts from a yearly
cost of $25 billion". The site has no page for this proposal. Build lists it at Tax Foundation's
figure. `docs/METHODOLOGY.md` gives the score "over FY2026–2035", and the comparison runs on
calendar 2027 to 2036, the years of its figure.

## 2. What the documents say

I opened every figure in this section before writing the plan. None of them sets an input.

| Document | What it prints |
|---|---|
| Joint Committee, [JCX-56-26](https://www.jct.gov/publications/2026/jcx-56-26/), December 2026, Table 1, p. 25 | Cost of the deduction, fiscal 2026 to 2030: 52.9, 53.4, 54.0, 54.8, 37.5, together $252.6 billion |
| The same, Table 3 | 2026: 17.8 million returns deduct mortgage interest and save $53.0 billion. Incomes above $200,000 have 80% of it |
| The same, Table 2 | 2026: 23.0 million returns itemize |
| Joint Committee, [JCX-48-24](https://www.jct.gov/publications/2024/jcx-48-24/), December 2024, Table 1, p. 31 | On the law of 2024, in which the 2017 law ends after 2025: 24.8, 25.8, 94.4, 117.8, 119.5 for fiscal 2024 to 2028 |
| Treasury, tax expenditures for fiscal 2027 (read for an earlier piece of work) | $23.9 billion falling to $14.1 billion, on the same law as the first line. The edition for fiscal 2028 came out on December 11, 2026. My reader stops before its row for this deduction |
| Tax Foundation, [Option 25](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-home-mortgage-interest-deduction/), July 2026 | Ending the deduction: −$367.9 billion over calendar 2027 to 2036, without economic feedback |
| Congressional Research Service, [IF13190](https://www.everycrsreport.com/reports/IF13190.html), March 2026, Table 2 | Fiscal 2026 to 2035: ending it raises $495 billion, a limit of $10,000 of interest $368 billion, a limit of $20,000 $240 billion |

CRS's three figures come from the Budget Lab at Yale's public model, multiplied by one factor so that
ending the deduction agrees with the Joint Committee's cost for 2026 to 2029. So its $495 billion is
the Joint Committee's level with Yale's path after it, and no separate estimate of the level. Its
limits still say something about how unequal interest payments are, because the factor cancels.

## 3. The method

`fiscal_model/salt_itemizers.py` already has the tax returns of 2023, laid out by income, filing
status, state and local taxes and other deductions, and works out each year's tax under each year's
law. Mortgage interest is one of the "other deductions" there. The new step is to say how much of
them it is.

1. **Who has a mortgage.** In each of the 15 income classes the IRS says how many returns itemize and
   how many of them deduct home mortgage interest ([Table 2.1 for
   2023](https://www.irs.gov/pub/irs-soi/23in21id.xls), on file in
   `soi_2023_itemized_deductions_by_agi.csv`): 82% from $100,000 to $200,000, 85% from $200,000 to
   $500,000, 46% above $10 million. Every group of itemizers of a class gets that chance.
2. **How much interest.** The interest of those who have a mortgage follows one lognormal
   distribution for each class, cut off at the return's own other deductions, because interest is
   part of them. The middle of the distribution is set so that the class deducts in 2023 what the IRS
   says it did, $169.5 billion in all classes together.
3. **How unequal it is.** The spread of the logarithm is 0.75. That is the middle half of homeowners
   with a mortgage in the Census Bureau's [American Housing Survey for
   2023](https://www.census.gov/programs-surveys/ahs/data/2023/ahs-2023-public-use-file--puf-/ahs-2023-national-public-use-file--puf-.html):
   debt times interest rate, in four classes of household income from $50,000 to $500,000, gives
   0.75, 0.77, 0.77 and 0.74.
4. **Later years.** Interest keeps its share of income, as the other deductions do on the pages about
   state and local taxes. This is an assumption. The Bureau of Economic Analysis has what homeowners
   pay up to 2025 ([series W498RC1A027NBEA](https://fred.stlouisfed.org/series/W498RC1A027NBEA)):
   $434.9 billion in 2023 and $518.5 billion in 2025, 19% more. CBO has incomes up 16% over the same
   two years. The method does not use the figure.
5. **The change.** Every group of itemizers with a mortgage pays the year's tax with its interest and
   without it. Without it a return takes the standard deduction if that is larger now. A limit on
   interest works the same way with the part above the limit.
6. **The response** stays what it is: 14.5% less, because homeowners sell other assets to pay down
   the loan (Poterba and Sinai, NBER working paper 14253).
7. **When the money arrives** follows the rule for itemized deductions, as on the pages about state
   and local taxes.

**Why the interest is cut off at the return's own deductions and drawn from one distribution.** Two
simpler rules were possible. A fixed share of other deductions would give the largest donors the
largest mortgages: at incomes above $10 million the IRS has $1.9 million of gifts a return and
$22,000 of interest. An equal amount for everybody would leave out that some pay much less than
others and lose little. The rule above keeps interest near the same amount at the top, as the IRS
finds, and lets it make up most of a short list.

**What is not done.** The Joint Committee's and the Treasury's costs set no input, and no factor
closes a gap to them. The survey gives the spread alone, because its homeowners report $287 billion
of interest where the Bureau of Economic Analysis has $435 billion.

## 4. What I expect

**Checks. None of them is a score of the proposal.** The figures with "calculator" are worked out by
the method that is in use now.

| Check | Published | Expected | How I got the range |
|---|---:|---:|---|
| Cost, fiscal 2026–2030 | $252.6B | $235B to $300B | The calculator has 25.4 million itemizers in 2026 and the Joint Committee 23.0 million, so some 5% above it, and an eighth each way |
| Returns with the deduction, 2026 | 17.8 million | 18.5 to 21 million | The IRS's chances, 77% to 85%, of 25.4 million |
| Share of the cost at incomes above $200,000, 2026 | 80% | 70% to 88% | Eight or ten points each way |
| Cost in 2024 | $24.8B | $20B to $32B | A fifth to a quarter each way. Most of these itemizers are close to the standard deduction, where the spread matters most |
| Cost, fiscal 2026–2028, if the 2017 law had ended | $331.7B | $240B to $330B | The same check on state and local taxes came out 16% under |
| A $20,000 limit, share of ending it | 48% | 35% to 50% | A lognormal with a mean of $17,000 has 24% of its dollars above $20,000. A limit raises close to the full rate on them, and ending the deduction about 70% of it |
| A $10,000 limit, share of ending it | 74% | 60% to 78% | The same, with 49% of the dollars above $10,000 |

The Treasury's costs are half of the Joint Committee's and less, on the same law. The calculator will
be far above them, and I have no explanation to offer beforehand.

**Scores.**

* `eliminate_mortgage`, calendar 2027 to 2036: **−$260 billion to −$390 billion**, against
  −$367.9 billion. I turned the Joint Committee's fiscal years into tax years ($54, $54.5 and
  $55 billion for 2027 to 2029, about $27.5 billion for 2030), let the last one grow 4% a year, raised
  the first three by 5% and lowered the others by 5% (the calculator has fewer itemizers after 2029
  than CBO), and took off 14.5%. That gives −$325 billion, and a fifth each way is the range.
* No page moves and no other comparison does. The site has no page on this deduction.

**Averages.** The 71 real-policy checks average 27.8%. With this row between 0% and 29% off, they come
to 27.3% to 27.7%, with 30 or 31 within 15% and 42 or 43 within 25%. The 18 policies worked out without
their own figure average 41.7% and come to 39.8% to 41.5%.

## 5. Runs that will be reported beside it

They test the assumptions and choose nothing.

1. A fixed share of other deductions in place of the distribution.
2. A spread of 0.5 and of 1.0.
3. Interest that grows with the Bureau of Economic Analysis's figures to 2025 and with incomes after.
4. Finer steps in the calculation, which should change nothing.

## 6. What stays out

* A page for the proposal. If the method holds, it is the next piece of work, together with Build's
  joint score of this deduction and the one for state and local taxes.
* The rule from 2026 that gifts count only above 0.5% of income, and the premiums for mortgage
  insurance that count as interest from 2026. The pages about state and local taxes leave out the first
  as well.
* The $750,000 limit on the loan. It does not rise with prices, so it will hold back more interest in
  ten years than it does today, and interest that keeps its share of income misses that.
* Home prices, building and moves. The score is without economic feedback, like Tax Foundation's
  −$367.9 billion.

## 7. Outcome (28 December 2026)

The method ran once and was not changed afterwards.

**The score.** `eliminate_mortgage` reads **−$369.8 billion** over calendar 2027 to 2036, inside the range,
0.5% over Tax Foundation's −$367.9 billion. Before homeowners respond it is $432.5 billion. No page and no
other comparison moves.

**The small gap flatters the method.** Four of the seven checks came out below the range I had written
down:

| Check | Published | Expected | Came out | |
|---|---:|---:|---:|---|
| Cost, fiscal 2026–2030 | $252.6B | $235B to $300B | $227.8B | outside |
| Returns with the deduction, 2026 | 17.8 million | 18.5 to 21 million | 19.7 million | inside |
| Share of the cost at incomes above $200,000, 2026 | 80% | 70% to 88% | 69% | outside |
| Cost, fiscal 2024, on CBO's incomes of June 2024 | $24.8B | $20B to $32B | $27.5B | inside |
| Cost, fiscal 2026–2028, if the 2017 law had ended | $331.7B | $240B to $330B | $231.6B | outside |
| A $20,000 limit, share of ending it, fiscal 2026–2035 | 48% | 35% to 50% | 33% | outside |
| A $10,000 limit, the same | 74% | 60% to 78% | 62% | inside |

By fiscal year the calculator has 44.5, 46.5, 47.7, 49.5 and 39.5 for 2026 to 2030, where the Joint Committee
has 52.9, 53.4, 54.0, 54.8 and 37.5. In tax years that is 11% under for 2027 to 2029, while the cap on state and
local taxes is above $40,000, and 14% over for 2030, when it is $10,000 again. Tax Foundation's ten years
have three of the first kind and seven of the second, so the two gaps partly cancel. A score of a law
with a high cap in all ten years would come out too low.

**What I found about the reason.** Not much of it.

* In 2026 the calculator has 19.7 million returns that save $2,296 each. The Joint Committee has 17.8 million
  that save $2,982.
* The shares above $200,000 are not on the same terms. The Committee's income adds nine things to adjusted
  gross income, among them what employers pay for health insurance (JCX-56-26, p. 42). It has 22.2 million
  returns between $200,000 and $500,000, and the calculator 15.5 million.
* Interest has grown faster than incomes since 2023. Counting that adds 1% to the score (run 3 below).
* The method treats interest and state and local taxes as unrelated inside a class of income. In the
  [IRS's table by state for 2017](https://www.irs.gov/pub/irs-soi/17in54cmcsv.csv), the last year
  without a cap, that holds from $50,000 to $200,000 of income. From $200,000 to $500,000 the half of
  itemizers in the states with the higher taxes deducted 12% more interest than the other half, and above
  $1 million 22% more. A higher cap reaches those people first. This points the right way and is too
  small to close the gap.

**The runs of section 5.** In billions of dollars; the last column is after the response.

| Run | Cost in 2026 | Cost in 2030 | 2027 to 2036 | Score |
|---|---:|---:|---:|---:|
| The method | 45.2 | 36.0 | 432.5 | 369.8 |
| 1. A fixed share of other deductions | 46.7 | 41.8 | 483.2 | 413.1 |
| 2. A spread of 0.5 | 45.2 | 34.8 | 422.8 | 361.5 |
| 2. A spread of 1.0 | 45.2 | 36.8 | 438.6 | 375.0 |
| 3. Interest with the Bureau of Economic Analysis's figures to 2025 | 45.6 | 36.3 | 436.3 | 373.0 |
| 4. Twelve steps in place of six | 45.2 | 36.0 | 432.5 | 369.8 |

How interest is spread over the itemizers matters more than how unequal it is.

**Averages.** The 71 real-policy checks go from 27.8% to 27.3%, with 31 within 15% and 43 within 25%, one more
each. The 18 policies worked out without their own figure go from 41.7% to 39.9%. Both are inside their ranges. The
approved note on the gap of `eliminate_mortgage` came out, because the gap is under 15% and the reason it
gave is gone.

**What is new in the repository.** `fiscal_model/mortgage_interest.py`, two columns in
`salt_itemizer_fit_2023.csv` (the older ones are unchanged), and `homeowner_interest_2023.csv`, seven lines that
`scripts/build_homeowner_interest.py` makes from the survey's public file (129 MB, not kept here).
