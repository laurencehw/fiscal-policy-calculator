# CBO's carbon tax in its volumes of 2018, 2020 and 2022

Written on January 1, 2027, 17:45 UTC, before any of these options was scored and before I opened CBO's amounts for
them. The amounts are public, and I can't rule out that I had met them before. The plan for the two carbon tax pages
is [REVIEW_carbon_tax.md](REVIEW_carbon_tax.md). Its section 9 left this open.

## 1. What is missing

The two pages on a carbon tax have three option checks, all from CBO's volume of December 2024 and all three the same
option with other price paths. CBO had the option in its volumes of December 2018, 2020 and 2022 as well. Those were
left out, because the emissions and energy prices of their time were not on file. With them the method is tested on
three other decades and on other projections of emissions.

## 2. The designs

I had CBO's pages read for the design alone, without the amounts.

| Volume | Design | Years | Scored |
|---|---|---|---|
| December 2018, [option 35](https://www.cbo.gov/budget-options/54821) | $25 a ton from January 2019, 2% a year above inflation | FY2019-2028 | yes |
| December 2020, [option 28](https://www.cbo.gov/budget-options/56873) | $25 a ton from January 2021, 5% a year above inflation | FY2021-2030 | yes |
| December 2022, [option 17](https://www.cbo.gov/budget-options/58638) | $25 a ton from January 2023, 5% a year above inflation | FY2023-2032 | yes |
| | The same, 2% a year above inflation | FY2023-2032 | yes |
| | The second without gasoline | FY2023-2032 | no |

The rule is the one of the volume of 2024: every design that the calculator can express is an option check. The last
one leaves gasoline out, and the energy data here do not split gasoline from the rest of transportation. All of them
cover most CO2 from energy and some other gases from large manufacturing facilities, and all are net of lower income
and payroll taxes. So three volumes add four rows, and the option checks go from 50 to 54.

## 3. The inputs

The method and its sensitivities stay as they are on the pages. Each volume gets the inputs of its time.

- **Emissions and energy prices.** The Energy Information Administration's (EIA) Annual Energy Outlook, reference
  case: of February 2018 for the volume of 2018, and of January 2020 for the one of 2020 (on file since the last
  piece). The volume of December 2022 gets the outlook of March 2023, whose tables are on file too. It is three months
  younger than the volume, but it is the first with the law of August 2022, and CBO's option counts that law: it does
  not tax methane that the law already charges.
- **The level.** EIA counts CO2 a little differently from the Environmental Protection Agency (EPA), whose count the
  calculator starts from. The set of 2020 already takes the ratio of the two counts in 2019, group by group. The sets
  of 2018 and 2023 take the same three ratios.
- **Other gases and CO2 that is not from energy.** The amounts that CBO's model has for 2024, in every year (an
  assumption). They are about 6% of what is taxed.
- **Inflation.** CBO's own projection of consumer prices from April 2018, September 2020 and May 2022, on file in
  `cbo_projections_by_date.csv`. Real prices of energy use the price index in EIA's tables, as in the set of 2020.
- **What other taxes lose.** The Joint Committee's percentages of March 2018 (JCX-8-18, 21.5% for 2018 to 24.4% for
  2028), February 2020 (JCX-6-20, 21.6% for 2020 to 24.5% for 2030) and April 2022 (JCX-6-22, 24.3% for 2022 to 25.7%
  for 2032), by calendar year. All three were read on January 1, 2027.
- **When the money arrives.** Three quarters in the same fiscal year, the assumption of the pages.

**One comparison on file moves.** Tax Foundation's estimate for 2020 to 2029 runs on EIA's outlook of 2020 and takes
the Joint Committee's percentage of 2025 for the years before, because nothing older was on file. One set of emissions
should go with one table, so the row takes the one of February 2020. That makes its amount 1% to 3% larger.

## 4. What I expect

Ten-year amounts in billions of dollars. I worked them out by hand from the price paths, about 4.7 to 4.9 billion tons
of CO2 from energy, and the percentages above.

| Row | I expect |
|---|--:|
| 2018: $25 a ton, 2% a year | -1,030 to -1,170 |
| 2020: $25 a ton, 5% a year | -1,060 to -1,210 |
| 2022: $25 a ton, 5% a year | -890 to -1,030 |
| 2022: $25 a ton, 2% a year | -795 to -920 |
| Tax Foundation 2019, $50 a ton (-1,729.1 today) | -1,745 to -1,780 |

CBO's pages also print amounts of CO2, which test the response apart from the money:

| | CBO | I expect |
|---|--:|--:|
| 2018 volume: taxed emissions, yearly average | about 5 billion tons | 4.6 to 5.0 |
| Fall in 2019 | about 4% | 3% to 7% |
| Fall in 2028 | about 11% | 8% to 13% |
| 2022 volume, first design: taxed emissions, yearly average | about 3.9 billion tons | 3.7 to 4.1 |
| Fall at the end of 2023 | about 7% | 4% to 8% |
| Fall of CO2 from energy in 2032 | about 11% | 10% to 15% |

- The average gap of the option checks depends on amounts that I have not opened. If the four rows are between 0% and
  20% off, it comes to 8.1% to 9.6% (8.8% today).
- The limit for this kind of option check stays at 9%. If the average of the seven rows is higher, that is a question
  for the owner. No input changes because of it.
- No page, no package and no other comparison moves.

## 5. The order

1. This plan.
2. The tables of 2018, the three sets, the older percentages and the code that takes them, with tests and without a
   score.
3. CBO's amounts are opened, and the four rows are registered.
4. The first scores, then the outcome here, misses included.

EIA's four tables of 2018 (26 to 62 KB each, eia.gov) are read by `scripts/build_energy_inputs.py` and pinned by their
SHA-256. The spreadsheets themselves stay out of the repository.

## 6. CBO's amounts

Added on January 1, 2027, after the inputs were committed (`77bd6cb4`) and before the first score. Read on CBO's page
of each option.

| Row | CBO, ten years, $ billions | My range of section 4 against it |
|---|--:|---|
| `cbo2019_opt35_carbon_tax_25_rising_2pct` | -1,099.0 | 6% under to 6% over |
| `cbo2021_opt28_carbon_tax_25_rising_5pct` | -1,032.5 | 3% to 17% over |
| `cbo2023_opt17_carbon_tax_25_rising_5pct` | -865.4 | 3% to 19% over |
| `cbo2023_opt17_carbon_tax_25_rising_2pct` | -768.9 | 3% to 20% over |

The ranges stay as they were written. So do the inputs, whatever the first score says. The ten yearly amounts that CBO
prints for 2018 add up to 1,098.5. The design of 2022 without gasoline is in the table of the volume's options with
CBO's amount and the reason why it is not scored.

## 7. Outcome

First scored on January 1, 2027, in the commit that adds this section. Ten-year amounts in billions of dollars.

| Row | I expected | It gives | CBO | Gap |
|---|--:|--:|--:|--:|
| 2018: $25 a ton, 2% a year | -1,030 to -1,170 | -1,025.1 | -1,099.0 | 6.7% under |
| 2020: $25 a ton, 5% a year | -1,060 to -1,210 | -1,072.2 | -1,032.5 | 3.8% over |
| 2022: $25 a ton, 5% a year | -890 to -1,030 | -978.3 | -865.4 | 13.0% over |
| 2022: $25 a ton, 2% a year | -795 to -920 | -866.8 | -768.9 | 12.7% over |
| Tax Foundation 2019, $50 a ton | -1,745 to -1,780 | -1,763.2 | -1,877.0 | 6.1% under (7.9% before) |

| CO2 | CBO | I expected | It gives |
|---|--:|--:|--:|
| 2018 volume: taxed emissions, yearly average | about 5 billion tons | 4.6 to 5.0 | 4.48 |
| Fall in 2019 | about 4% | 3% to 7% | 7.8% |
| Fall in 2028 | about 11% | 8% to 13% | 15.5% |
| 2022 volume, first design: taxed emissions, yearly average | about 3.9 billion tons | 3.7 to 4.1 | 3.87 |
| Fall at the end of 2023 | about 7% | 4% to 8% | 6.0% for the year |
| Fall of CO2 from energy in 2032 | about 11% | 10% to 15% | 12.2% |

**Missed.** All four lines on the volume of 2018. I had not worked out the response of CBO's newer equations for a
price of 2018. They let taxed emissions fall about twice as fast in the first year as CBO expected then. With the falls
that CBO printed in 2018, drawn in a straight line from 4% to 11%, the same emissions and percentages give -1,083.9.
So the response accounts for four fifths of this gap.

**What the gaps of 2022 are not.** The tons that are left are as many as CBO says. CBO's amounts are 34% under the tax
on them, and the Joint Committee's percentages take off 25%. CBO's page names nothing else that is taken off. For the
options of 2020, 2024 and 2026 it is 26% to 30%.

**The first fiscal year.** In all seven designs of 2018 to 2024 CBO's first fiscal year brings in 64% to 67% of its
second, and the calculator's 72% to 75%. Three quarters of a calendar year's tax in the same fiscal year is an
assumption, and it looks too high. It stays, because these figures are the ones that the method is tested on. A
published estimate of another tax on fuels, such as the one on crude oil of 2022, could give it a source. That is on
the roadmap.

**The averages.** Option checks: 8.8% over 54, 49 within 25% (8.8% over 50, 45 within 25%). The seven rows of this kind
are 8.2% off on average, so their limit stays at 9%. The floor for option checks within 25% goes from 44 to 48, by the
rule in the workflow. Real-policy checks: 26.3% over 75 (26.4% before), because of Tax Foundation's row. No page and
no package moved.

## 8. What a second reader found, and a second run

Added on January 1, 2027, before the second run. Another model read the code and the texts and worked out four years
of two designs from the data files alone. All four came out the same as here to the last digit. In between, the
share of a year's tax that arrives in the same fiscal year got a source, 77.7% ([plan](REVIEW_carbon_tax_arrival.md)).
"Today" below counts that.

**One error that changes a number.** CBO's older taxes rise with CBO's consumer prices of their time. To work out
the response, the calculator turns them back into real dollars, and for that it took the GDP price index of EIA's
outlook. For 2020 the two do not fit: EIA's outlook is from January and CBO's projection from September, after the
pandemic had lowered inflation. By 2029 the real tax was 3% too low. On the pages and for CBO's designs of 2024 and
2026 both come from one projection. From now on a tax that rises with CBO's prices of April 2018, September 2020 or
May 2022 takes the GDP price index of the same projection: publication 53651, table D-1, p. 140; publication 56442,
table 1, p. 3; and CBO's file of May 2022 on GitHub. Tax Foundation's tax rises by 5% in all and keeps EIA's index.

**One more input of the wrong time.** The three designs of December 2024 take the Joint Committee's percentages of
today, which count the law of July 2025. The other volumes take the percentages of their time, so these take the
ones of March 2024 (JCX-9-24: 24.6% for 2025, 27.0% for 2026 and 26.4% for 2034).

**What I expect.** Ten-year amounts in billions of dollars.

| Row | CBO | Today | I expect |
|---|--:|--:|--:|
| 2018: $25 a ton, 2% a year | -1,099.0 | -1,028.3 | -1,020 to -1,028 |
| 2020: $25 a ton, 5% a year | -1,032.5 | -1,075.9 | -1,064 to -1,073 |
| 2022: $25 a ton, 5% a year | -865.4 | -981.6 | -976 to -982 |
| 2022: $25 a ton, 2% a year | -768.9 | -869.4 | -864 to -870 |
| 2024: $25 a ton, 5% a year | -919.3 | -986.3 | -950 to -965 |
| 2024: $25 a ton, 2% a year | -813.6 | -871.6 | -840 to -853 |
| 2024: $15 a ton, 8% a year | -645.4 | -698.4 | -672 to -683 |

The seven together would be 6.5% to 7.5% off on average (8.5% today) and all 54 option checks 8.7% or 8.8% (8.9%). No page,
no real-policy check and no package moves.

**Without an effect on a score.** A tax that starts in the first year of an older set stopped with an error. The name of the
projection that a row shows could differ from the one it used. The list of inputs beside a comparison showed four
zeros for a carbon tax. Six texts were out of date. All are corrected with this.

**Outcome of the second run** (January 1, 2027). All seven rows are inside the new ranges.

| Row | CBO | Before | I expected | It gives | Gap |
|---|--:|--:|--:|--:|--:|
| 2018: $25 a ton, 2% a year | -1,099.0 | -1,028.3 | -1,020 to -1,028 | -1,025.9 | 6.7% under |
| 2020: $25 a ton, 5% a year | -1,032.5 | -1,075.9 | -1,064 to -1,073 | -1,069.6 | 3.6% over |
| 2022: $25 a ton, 5% a year | -865.4 | -981.6 | -976 to -982 | -979.7 | 13.2% over |
| 2022: $25 a ton, 2% a year | -768.9 | -869.4 | -864 to -870 | -867.9 | 12.9% over |
| 2024: $25 a ton, 5% a year | -919.3 | -986.3 | -950 to -965 | -959.7 | 4.4% over |
| 2024: $25 a ton, 2% a year | -813.6 | -871.6 | -840 to -853 | -848.3 | 4.3% over |
| 2024: $15 a ton, 8% a year | -645.4 | -698.4 | -672 to -683 | -679.3 | 5.3% over |

The seven are 7.2% off on average. The 54 option checks are 8.7% off with a median of 5.5%, and 49 are within 25%.

**The figures of section 7 read again.** With CBO's own falls of CO2 the row of 2018 would give -1,087.2, so the
response accounts for 84% of its gap. Since 2020 the calculator takes 23% to 26% off for other taxes, where CBO's
amounts are 26% to 34% under the tax on what is left. CBO's first fiscal year has 64% to 67% of its second, and the
calculator's has 75% to 79%. The example in CBO's working paper of 2021, which runs on the set of 2020, comes out a little
further from the paper for power plants ($304 billion over ten years here, $314 billion there) and closer for
transportation ($577 billion and $571 billion).
