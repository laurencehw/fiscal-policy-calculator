# A carbon tax worked out from emissions

Written on 1 January 2027, before any score with the new method and before EIA's tables or CBO's data file
were opened. The ranges in section 6 come from a calculation by hand with round numbers.

Pages: `carbon-tax-50` and `carbon-tax-25`, a tax of $50 or $25 a metric ton of carbon dioxide (CO2) that
rises 5% a year, inflation included.

## 1. What is wrong

1. **The response was set by hand.** `fiscal_model/climate.py` takes off a share
   (`carbon_tax_behavioral_factor`, 0.50) that was chosen so that $50 a ton gives about $1.7 trillion. No
   publication has that total.
2. **The base is one typed number**, 5.0 billion tons in every year.
3. **Every year gets the same amount.** The engine books the average of ten years in each of them, though the
   tax rises by half and emissions fall.
4. **Nothing is taken off for lower income and payroll taxes.** CBO, the Joint Committee and the Treasury take
   that off a tax on goods, and the tariff pages of this site do so too.
5. **The comparison sets two different decades side by side.** The calculator's fiscal years 2026 to 2035
   stand beside Tax Foundation's 2020 to 2029. It is the last comparison that does
   (`tests/test_comparison_years.py`).

## 2. The method

It is CBO's, from [Working Paper 2021-16](https://www.cbo.gov/publication/57580) (December 2021), in which the
agency updated how it expects emissions to respond to a tax. New module `fiscal_model/carbon_tax.py`.

CBO works with three groups: electric power, transportation, and one group for homes, offices and industry. For
each group and calendar year:

1. **The CO2 without the tax.** CBO carries the Environmental Protection Agency's (EPA) count of emissions forward with
   the growth that the Energy Information Administration (EIA) projects for each group ([Benchmark Projection of
   Greenhouse Gas Emissions](https://www.cbo.gov/publication/60862), November 2024, page 1). I do the same: EIA's
   projection for a group, times EPA's count over EIA's, both for 2022. EPA's is the inventory of April 2024, the
   edition that CBO used. EIA's projection under today's law is the [Annual Energy Outlook
   2026](https://www.eia.gov/outlooks/aeo/tables_ref.php) of April 2026, case "Counterfactual Baseline", with the laws
   of December 2025. CBO's own table of November 2024 came before the 2025 law, which ended credits for clean
   energy, so it is not the base of the two pages.
2. **The price of the CO2 inside the energy.** What buyers pay for the fossil energy of a group, divided by the
   CO2 from it (paper, pages 8 and 20 to 23). For electricity that is the price customers pay, times the share
   of coal, gas and oil in the energy that power plants use. Each fuel has its own price, and the group's price is
   their harmonic mean, weighted by CO2. In 2020 that gave $136 a ton for electric power, $310 for
   transportation and $102 for the third group. I work it out from EIA's tables of energy use and prices for each
   year, in that year's dollars.
3. **The CO2 with the tax.** The CO2 without it, times ((price + tax) / price) to the power of the group's
   sensitivity in that year.
4. **The sensitivities** are CBO's, by group and by year since the start, from the [data behind figure
   4](https://www.cbo.gov/system/files/2022-02/57580-Emissions_data.xlsx) of the paper: the line of the 2020
   update with a spline, with which CBO made the paper's revenue. They hold for a tax of $25 that rises 5% a year
   above inflation. The paper lets them change a little with the size of the tax and prints no coefficients, so
   **using them for $50 is an assumption.**
5. **The money.** The tax of the year times the CO2 that is left. Three quarters of a calendar year arrive in the
   same fiscal year and one quarter in the next. Lower income and payroll taxes come off at the Joint Committee's
   share for each year, as on the tariff pages (`tariff_model.offset_rate`).

**If the data file can't be had,** I use the three figures that the paper prints for every year: -2.71 for electric
power (the average of ten years for the same tax, page 13, note 18), -0.5 for transportation and -0.2 for the third
group (the first year, page 10; page 16 says that later years are not much greater). The outcome then says so.

**What is left out, and said on the page.** Other gases, and CO2 from industrial processes and not from burning
fuel. Fuel for ships and planes that leave the country, which EPA counts apart. What higher prices add to benefits
and to the government's own purchases, which CBO takes off as well. Any rebate, and any duty at the border.

**The emissions themselves.** The older app and the library also say how much emissions fall, with an elasticity of
-0.3 that has no source. They take that from the new module.

## 3. A check of the code that is no comparison

The paper has an example: $25 a ton in dollars of 2019, from 2021, rising 5% a year above inflation. Table 2 prints
its gross revenue for 2021 to 2030: $314 billion from electric power, $571 billion from transportation, $504 billion
from the third group and $109 billion from other gases. Page 18 says that the tax reaches 4.8 billion tons of CO2 from
energy in 2021. I run the same tax with the Annual Energy Outlook 2020, which the paper used, and print both. If a
group is far off, I have read the paper wrongly and look for the error in the reading. Nothing is set from the
result. This check is averaged with nothing.

## 4. Comparisons

1. **`carbon_tax_50`** keeps its target, Tax Foundation's $1,877 billion for 2020 to 2029 (November 2019), and runs on
   those years with the Annual Energy Outlook 2020, two months younger than the estimate. Its amount now comes from
   data and published inputs, so it moves from "Tuned to match" to the real-policy checks.
2. **CBO's option of December 2026**, $25 from January 2027 rising 5% above inflation, $980.6 billion over fiscal
   years 2027 to 2036. The page already names it as the closest published figure, and I knew it when I chose the
   method. It joins the real-policy checks. It covers some other gases too, so `scope_differs` is filled in.
3. **CBO's option 73 of December 2024**, the same kind of tax from 2025. `validation/cbo_options.py` left it out of
   the option checks because the module was "calibrated to published carbon-price scores". That reason falls away.
   I have not looked at its figure. It is written down with its source in a commit of its own before the first
   score. It runs on CBO's own table of emissions of November 2024 and the prices of the Annual Energy Outlook
   2023, the newest when CBO priced it. It joins the option checks.

Targets are registered in one commit and first scored in the next.

## 5. Data that go into the repository

- `fiscal_model/data_files/energy/`: CO2, energy use and prices by group, fuel and year from the Annual Energy
  Outlooks of 2020, 2023 and 2026, written by `scripts/build_energy_inputs.py` from EIA's own spreadsheets, which are
  pinned by SHA-256. EPA's count of 2022, CBO's table of November 2024 and CBO's sensitivities, each with its page.
- EIA's and CBO's spreadsheets themselves stay out.

## 6. What I expect

Ten-year figures in $ billions, minus lowers the deficit. Electric power gives way most, so it pays less of the
tax than its share of the CO2.

| Page or comparison | Today | Range |
|---|--:|--:|
| `carbon-tax-50` | -1,714.8 | -1,500 to -1,860 |
| `carbon-tax-25` | -1,066.8 | -830 to -1,010 |
| `carbon-tax-50` with economic feedback | -2,301.9 | -1,980 to -2,500 |
| `carbon-tax-25` with economic feedback | -1,432.0 | -1,090 to -1,360 |
| `carbon-tax-50`, fiscal year 2026 | -171.5 | -95 to -135 |
| `carbon-tax-50`, fiscal year 2035 | -171.5 | -165 to -225 |
| Share of the tax from electric power, `carbon-tax-50` | | 17% to 27% |
| Emissions in 2035, `carbon-tax-50` | | 15% to 28% lower |
| Emissions in 2035, `carbon-tax-25` | | 8% to 17% lower |
| Tax Foundation 2019, target -1,877 | -1,714.8 (9% under) | -1,480 to -1,830 (21% to 3% under) |
| CBO December 2026, target -980.6 | none | -890 to -1,090 (9% under to 11% over) |
| CBO December 2024, target not looked at | none | -850 to -1,030 |
| The paper's example, electric power (314) | | 270 to 350 |
| The paper's example, transportation (571) | | 540 to 640 |
| The paper's example, homes, offices and industry (504) | | 430 to 540 |
| The paper's example, CO2 from energy in 2021 (4.8 billion tons) | | 4.6 to 4.95 |

The tuned checks go from 12 to 11. The real-policy checks go from 73 to 75 and the option checks from 47 to 48.

No other page and no other comparison moves. A package on Build that holds one of the two pages moves with it.

## 7. What stays for another piece

The amounts for clean-energy credits that are typed into `climate.py` (783, 200, 250, 100, 233 and 400). Three pages
use them, all about the law before July 2025. They stay on the roadmap.

## 8. Changed on 1 January 2027, 11:50 UTC, before any run

CBO has put its own model on GitHub: [Carbon Price Model](https://github.com/US-CBO/carbon-price-model), with
its code, its documents and its inputs of 2026. I found it while looking for the data behind figure 4 of the
paper. It is the model of that paper, so it replaces my reading of the paper and the fallback in section 2. I
read the documents, the code and the input file. I have not opened the folder with results, and no published
score.

**What changes in the method**

1. **The sensitivities** come from the equation in CBO's code (`set_parameters.do`,
   `calculate_elasticities.do`). They depend on the price of the CO2 inside the energy, on the tax and on the
   years since the start. So their use for $50 is no longer an assumption of mine.
2. **CBO's own warning about $50.** `methodology_notes.md` says that for a tax of $50 that rises 2% a year above
   inflation the formula gives about 6% too much after ten years. I use the formula as it is and say this on the
   page.
3. **The price that counts is after income tax.** Companies deduct the tax, so CBO lowers it by 18.9% (oil and
   gas) or 19.8% (coal) where it works out the response. The money is the full tax. I keep both rates, which CBO
   took from the IRS's Table 5.1.
4. **The level** is the count of emissions for 2024, times EIA's growth since 2024, as in CBO's model. The count
   is the University of Maryland's, which took over the inventory from EPA. It replaces EPA's count of 2022.
5. **The price inside the energy** follows `calc_embedded_cost_co2.do`. I compared the 74 lines on energy in
   CBO's input file with EIA's spreadsheets: 68 are rows of EIA's Tables 2, 3, 6 and 18 to the last printed
   digit, two are sums of them, three are zeros, and one (the amount of asphalt) is rounded to 1 from 2027 on.
   So the same lines can be taken from any case and any year of EIA's outlook.

**Which of EIA's cases**

CBO's file holds EIA's case "Alternative Transportation", without the limits on emissions from cars and trucks
that EPA ended in February 2026 ([91 FR, document 2026-03157](https://www.federalregister.gov/d/2026-03157)). It
still counts the limits on power plants, which were in force then. EPA repealed most of them on 17 September
2026 (91 FR 58954, in effect since 16 November), and on 30 September the Department of Transportation lowered
the fuel economy standards. So **the two pages take EIA's case "Alternative Electricity and Transportation"**,
which leaves out all three. It has more CO2 from power plants: 974 million tons in 2035, and CBO's file has 673.
Section 2 named the "Counterfactual Baseline", in which all three still count.

**Prices in general.** CBO's GDP price index turns the tax into dollars of the year before it starts, as in its
model. The pages take the index of the projection that the site runs on.

**The comparisons**

1. `carbon_tax_50` stays as in section 4: the Annual Energy Outlook 2020, the count for 2019 (EPA, edition of
   April 2024, Table 2-1) and that outlook's own price index.
2. CBO's option of December 2026 runs on CBO's file as it is, with the parts of other gases that CBO's model
   taxes: 78% of the CO2 that comes neither from energy nor from farms, and small parts of methane and nitrous
   oxide from burning fuel. So `scope_differs` is no longer needed. This row says little about the method,
   because CBO works out with the same model how much CO2 is left. It tests my use of the model, the timing and
   the share for lower income and payroll taxes, and its record says so.
3. CBO's option 73 of December 2024 stays as in section 4, with the same parts of other gases.

**Checks of the code that are no comparisons**, in this order:

1. The script that reads EIA's spreadsheets has to give CBO's file for the case CBO used.
2. With CBO's file and the policy of CBO's sample run, the module has to give CBO's sample results. A difference
   above 0.1% means that I have read the model wrongly.
3. The paper's example in section 3, with its ranges.

**The ranges in section 6 stay.** By hand with round numbers the new method gives about -1,690 for
`carbon-tax-50` and about -915 for `carbon-tax-25`.

Files: `scripts/build_energy_inputs.py` writes one file for each case in the layout of CBO's input file. EIA's
spreadsheets and CBO's file are pinned by SHA-256.

## 9. The targets, written down on 1 January 2027, 12:05 UTC, before the first score

The script, the module and the three checks of section 8 are in the commit before this one. No page and no
comparison has been scored with the new method.

**The checks.** EIA's spreadsheets give CBO's file, apart from the asphalt line. The module gives $992.3 billion
for CBO's sample run over ten years, and CBO has $992.2 billion. No year, group or sensitivity is further off
than 0.02%. In the paper's example electric power pays $320 billion (314), transportation $609 billion (571) and
the third group $519 billion (504), and the tax reaches 4.69 billion tons in 2021 (4.8). All four are inside the
ranges of section 6. Electric power pays $30 to $35 billion a year, where the paper has $32 to $35 billion.

**CBO's option 73 of December 2024** ([page](https://www.cbo.gov/budget-options/60962)) has four designs. All
start in January 2025, rise with consumer prices on top of the percentage, cover CO2 from energy and some other
gases from large manufacturing facilities, and are net of lower income and payroll taxes. Fiscal years 2025 to
2034:

| Design | CBO | What I expect |
|---|--:|--:|
| $25 a ton, 5% a year | -919.3 | -850 to -1,030 (section 6) |
| $25 a ton, 2% a year | -813.6 | -750 to -915 |
| $15 a ton, 8% a year | -645.4 | -605 to -740 |
| $25 a ton, 5% a year, without gasoline | -700.2 | not scored |

- Section 4 had one row. The rule for this volume is that every design which the calculator can express is an
  option check (`validation/cbo_options.py`), so three join. The fourth leaves gasoline out, and the energy data
  here do not split gasoline from the rest of transportation.
- I wrote the second and third range after I had read CBO's amounts. They come from the first range and the
  three price paths alone: 0.89 and 0.72 of the first design.
- CBO's amounts were in the repository all along: in the table of that volume's options since September 2026,
  and the first one in the record of `carbon_tax_50`. So these rows are registered before their first score, and
  they are not blind.
- The option checks go from 47 to 50. They get a kind of their own, "carbon taxes". The three are one design
  with three price paths, so the two pages get no error range from them (three different designs are needed).

**CBO's option of December 2026** ([page](https://www.cbo.gov/budget-options/63008)) joins the real-policy
checks with its first design, as section 4 says: $25 a ton from January 2027, 5% a year above inflation, -980.6
over fiscal years 2027 to 2036. The other designs are -865.5 (2% a year), -689.2 ($15, 8% a year) and -760.9
(without gasoline). They would test the same thing again, because the emissions come from the same model, so
they are not counted. The outcome gives the scores of the first two of them.

**Tax Foundation's estimate** ([page](https://taxfoundation.org/carbon-tax/)) stays at -1,877 for 2020 to 2029.
The page does not say whether its years are calendar or fiscal years. Its first year has $251 billion before
other taxes, which is $50 on 5.0 billion tons and so a full year of the tax. The comparison therefore counts
full calendar years. Three things differ and go into the record: its emissions are those of EIA's outlook of
2019, its response is a fixed share (80% of the emissions are left in the first five years and 75% in the next
five), and it takes 26% to 30% off for lower income and payroll taxes, where the calculator takes 24%.

**The limits on accuracy.** The new kind of option check gets a limit by the rule of the others, a quarter above
its average (`.github/workflows/validation-dashboard.yml`).

**Not done here.** The volumes of December 2018, 2020 and 2022 have the same option. They need EIA's outlooks of
2018 and 2022 and the other gases of their time, which are not on file. That goes on the roadmap.

## 10. The first scores, 1 January 2027, 12:12 UTC

Every figure came out inside its range. Ten-year figures in $ billions.

| Page or comparison | Before | Now | Range | Published |
|---|--:|--:|--:|--:|
| `carbon-tax-50` | -1,714.8 | -1,684.9 | -1,500 to -1,860 | |
| `carbon-tax-25` | -1,066.8 | -901.9 | -830 to -1,010 | |
| `carbon-tax-50` with economic feedback | -2,301.9 | -2,220.0 | -1,980 to -2,500 | |
| `carbon-tax-25` with economic feedback | -1,432.0 | -1,186.8 | -1,090 to -1,360 | |
| `carbon-tax-50`, fiscal year 2026 | -171.5 | -117.3 | -95 to -135 | |
| `carbon-tax-50`, fiscal year 2035 | -171.5 | -199.7 | -165 to -225 | |
| Share of the tax from electric power, `carbon-tax-50` | | 18.9% | 17% to 27% | |
| Emissions in 2035, `carbon-tax-50` | | 15.7% lower | 15% to 28% lower | |
| Emissions in 2035, `carbon-tax-25` | | 8.9% lower | 8% to 17% lower | |
| `carbon_tax_50`, Tax Foundation | -1,714.8 | -1,729.1 | -1,480 to -1,830 | -1,877.0 (7.9% under) |
| `carbon_tax_25_cbo_2026`, CBO | | -1,030.8 | -890 to -1,090 | -980.6 (5.1% over) |
| Option 73, $25 a ton, 5% a year | | -991.4 | -850 to -1,030 | -919.3 (7.8% over) |
| Option 73, $25 a ton, 2% a year | | -876.3 | -750 to -915 | -813.6 (7.7% over) |
| Option 73, $15 a ton, 8% a year | | -701.8 | -605 to -740 | -645.4 (8.7% over) |

The first run of the three designs of option 73 stopped with an error and gave no figure: the module asked for
consumer prices of June 2024, which are not on file in that form. It now reads CBO's projection of February 2024
for both price indexes. That is the projection CBO used for the option.

The two other designs of December 2026, which are not counted: -908.0 for $25 a ton and 2% a year (CBO -865.5)
and -724.8 for $15 a ton and 8% a year (CBO -689.2).

**Where the gaps come from**

- **CBO, December 2026.** The emissions and the tax paid on them are CBO's own, so the gap lies in the two
  inputs that are mine. In the first fiscal year I have $63.6 billion and CBO $53.2 billion: I count 75% of the
  first calendar year's tax, and CBO about 65%. In every later year I have 4% more. CBO's amounts are 27% under
  the tax that is paid, and I take 24% off for income and payroll taxes. CBO also counts what higher prices add
  to benefits and to the government's own purchases (section 2), and that may be the rest.
- **CBO, December 2024.** The same two things, and CBO's amounts are 29% to 30% under the tax that I find. So
  here its tax or its emissions differ as well. I found no document that says how.
- **Tax Foundation.** It starts from more CO2: 4,977 million tons in 2025, where this row has 4,461. Its outlook
  is the one of 2019, and EPA's count, which sets the level here, is 5% below EIA's for 2019. It has 80% and
  then 75% of the emissions left. Here 87% are left in 2020 and 77% in 2029. It takes 28% off for other taxes on
  average and I take 24%. Before that step the gap is larger: $2,607 billion there and $2,290 billion here, 12%
  under.

**No input is changed because of these results.** The 75% of a year and the 24% stay as they are. The first is
an assumption, and the page says so.

## 11. After the first scores, 1 January 2027

- **A figure in section 10.** Its table first said that emissions in 2035 are 9.0% lower with $25 a ton. It is
  8.9% (8.946%), and the table now says so.
- **Tax Foundation's tax also applies at the border.** I read its [page](https://taxfoundation.org/carbon-tax/)
  again after the first scores. Imports pay the tax and exports do not, and fuel for international ships and
  planes is exempt. Section 4 missed that. The record of `carbon_tax_50` now says that the published figure
  covers a slightly different policy (`scope_differs`), as the rule asks. Its target, its score and its group
  stay as they are.
- **The limits on accuracy.** The carbon taxes among the option checks may be 11% off on average, which is
  8.1% times 1.25, rounded up. At least 44 of the 50 option checks have to be within 25%. It was 42 of 47, and
  now 45 are. No limit is looser than before.
- **The $25 page has no published score of its own, as before.** I had first tied it to CBO's option of December
  2026. Build takes its options from the pages with a published figure, so it would have got a new option at CBO's
  amount, and the starting package "Growth first" would have picked it. Section 6 says that nothing else moves, and
  CBO's tax is another one: it rises by 5% a year on top of inflation and not in all. On CBO's tax the calculator
  has $1,030.8 billion and on the page's $901.9 billion. So the page says that I found no score of this exact tax,
  names CBO's as the closest and points to the Audit page, where the comparison is. Build does not change.

## 12. A second reader, 1 January 2027, before the new run

Another model went through the code and the texts at the state of this morning. It also worked out fiscal years
2026 and 2031 of the $50 tax from the data files alone, without `carbon_tax.py`. Both came out the same to the
cent. I checked each finding in the code or at the source.

**Three change a number.** None of them is an input, and none was found by looking at a comparison.

1. **Consumer prices a year too early, in the three designs of December 2024.** CBO's model raises the tax by
   last year's consumer prices. For these designs the prices come from CBO's table of tax parameters. Its value
   for a tax year is the average of the 12 months to August of the year before, so the year before is already in
   it. The code went back one more. The tax of 2026 rose by inflation of 3.3%, and it should be 2.6%.
2. **The price index goes by fiscal years**, and the tax and the energy prices belong to calendar years. Three
   quarters of a calendar year lie in the fiscal year of the same number and one quarter in the next, so the index
   of a calendar year is now made of those two. The sets that bring their own price index do not change.
3. **The share for other taxes goes by the calendar year in which the tax is owed**, as under the tariff pages.
   The code took the share of the fiscal year in which the money arrives.

The reader had the effect of each alone. The first takes $8.0, $7.0 and $5.9 billion off the three designs. The
second takes $0.5 billion off the $50 page and $0.2 billion off the $25 page, and the third $0.3 and $0.2 billion.
So I expect, in billions over ten years:

| | First run | Range now |
|---|--:|--:|
| `carbon-tax-50` | -1,684.9 | -1,683.5 to -1,684.5 |
| `carbon-tax-25` | -901.9 | -901.2 to -901.8 |
| Tax Foundation's tax | -1,729.1 | the same |
| CBO, December 2026 | -1,030.8 | -1,030.0 to -1,031.5 |
| CBO, December 2024, $25 and 5% | -991.4 | -982 to -984 |
| CBO, December 2024, $25 and 2% | -876.3 | -868 to -870 |
| CBO, December 2024, $15 and 8% | -701.8 | -695 to -697 |

The limit for the carbon taxes follows by the same rule as before, 1.25 times their average, rounded up. It can
only get tighter. Nothing else moves.

**One changes no number on the site.** With a phase-in, which no page has, the response was that of the whole tax.
It now has the size of the part that is in force.

**Left as they are.**

- A tax that ends loses the quarter of its last year that arrives after the end, because the scoring engine stops
  with the last year. The tax on buybacks and the tariffs do the same. No page has a carbon tax that ends.
- `docs/VALIDATION.md` names CBO's projection of February 2026 beside two rows that take nothing from it. Their
  notes say which emissions and prices they run on.
- The growth since 2024 is counted from CBO's file for the pages too, because EIA's file begins with 2025. In 2025
  the two have the same emissions to 0.1 million tons.

**Corrections to this plan.** The comparison of section 1, point 5, ran on fiscal years 2025 to 2034, and the page
on 2026 to 2035. The 974 and 673 million tons in section 8 are EIA's own amounts. Counted from the inventory of
2024 they are 970 and 670, as in the data file.

**Outcome of the new run.** All seven are inside their ranges. In billions over ten years:

| | Now | Published | Gap now | Gap in the first run |
|---|--:|--:|--:|--:|
| `carbon-tax-50` | -1,684.1 | | | |
| `carbon-tax-25` | -901.6 | | | |
| Tax Foundation's tax | -1,729.1 | -1,877.0 | 7.9% under | 7.9% under |
| CBO, December 2026 | -1,030.6 | -980.6 | 5.1% over | 5.1% over |
| CBO, December 2024, $25 and 5% | -982.9 | -919.3 | 6.9% over | 7.8% over |
| CBO, December 2024, $25 and 2% | -868.9 | -813.6 | 6.8% over | 7.7% over |
| CBO, December 2024, $15 and 8% | -695.7 | -645.4 | 7.8% over | 8.7% over |

With economic feedback the two pages have -2,219.0 and -1,186.4. The three designs of December 2024 are 7.2% off
on average, so their limit is 9% and not 11%. The 50 option checks are 8.8% off on average, and their median stays
at 6.0%. Emissions in 2035 are 9.0% lower with $25 a ton (8.96%). Over ten years CBO's amounts are 28% to 30%
under the tax on the emissions that are left. Section 10 keeps the figures of the first run.

**Sentences that were wrong or out of date**, all corrected: the number of option checks in `docs/METHODOLOGY.md`,
how the Methods page counts the years in CBO's equation, the shares that the comparison with Tax Foundation takes
off, how far CBO's yearly amounts lie under the tax, the years of the old comparison in the correction notice, and
why the $25 page moved. Two more findings, the tests and Build's list after the change to the $25 page, were
already settled when the report came (section 11).
