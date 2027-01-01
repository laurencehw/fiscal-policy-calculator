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
