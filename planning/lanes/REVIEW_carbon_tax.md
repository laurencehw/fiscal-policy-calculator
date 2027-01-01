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
