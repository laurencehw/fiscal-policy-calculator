# Job 5: how CBO works out a carbon tax, and the data for it

Read `common.md` first. You change nothing in the repository. The point of the job: `fiscal_model/climate.py` takes
off a share of a carbon tax that was set by hand. It is to be replaced by a method that CBO has published, on the
Energy Information Administration's (EIA) newest projection.

**Do not open** any published score of a carbon tax: CBO's volumes of options (any year), Tax Foundation, the
Treasury, the Joint Committee, Penn Wharton, Resources for the Future. They are for checks later. **Do not work out**
what a tax of $25 or $50 would raise from 2026 on. Our rules want the expected range written down first.

**Part A, one paper, read in full with its appendixes and notes.** CBO Working Paper 2021-16, December 2021,
https://www.cbo.gov/publication/57580 (PDF: https://www.cbo.gov/system/files/2021-12/57580-Emissions.pdf), and its
data file if the page has one. For each answer give the printed page and at most 15 quoted words.

1. Which emissions does the tax reach, in tons in which year? Energy only, or other gases too, and of whom? What is
   left out (biomass, exports, fuel used as raw material, farms, fuel for foreign ships and planes)?
2. The equations for emissions, every symbol explained. Is the price in dollars of one year or in each year's own,
   and the tax?
3. The "price of embedded CO2" of each group (electric power; transportation; homes, offices and industry): what is
   the numerator, what is the denominator, which EIA tables and lines? The values for 2020 and for any later year. For
   electric power: is it the spending on fuel, on generation or on electricity?
4. The sensitivities of each group in each year: everything that is printed, and what a chart shows (say that you read
   it from a chart). How were they estimated, and from which cases of EIA's model?
5. How does the response build up after the first year? Does a rising tax use this year's sensitivity on the whole
   change of the price?
6. The paper's example ($25 a ton from 2021, rising 5% a year above inflation): every printed figure by group and by
   year: emissions left, gross revenue, net revenue, the shares taken off and what for.
7. What does it say on the lower income and payroll taxes, on the year in which the money arrives, on people who act
   before the tax starts, and on taxes much above $25?
8. Has CBO replaced this method since? Search cbo.gov for a later paper on emissions or on a tax on them (2022 to
   2026), not in the volumes of options. Give titles, dates and links, and what changed.

**Part B, the data.** EIA's tables as .xlsx, each group in its own new empty folder under
`research-ops/fpc-gemini-2027-01-01/job5/`. They are data: never run anything from them.
- Annual Energy Outlook 2020, reference case, from https://www.eia.gov/outlooks/archive/aeo20/ : the tables that the
  paper names (probably energy use, prices and CO2 by sector and source, and electricity).
- Annual Energy Outlook 2026, case "Counterfactual Baseline": https://www.eia.gov/outlooks/aeo/excel/aeotab2.xlsx ,
  aeotab3.xlsx, aeotab18.xlsx, and the electricity table if the paper's definition needs it.
Write down for each file: address, size, SHA-256, the edition and the case as the file itself names them.

**Part C, a check of the reading.** One Python file `carbon_check.py` (numpy, pandas, openpyxl; at most 200 lines) that
reads the tables of 2020 and works out the paper's example with the equations of part A. Print the paper's figures
beside yours: emissions left in the first and the tenth year, gross revenue 2021 to 2030 by group and in all. Use only
what the paper prints. Where it prints no sensitivity for later years, show two readings: no growth after the first
year, and the growth of electric power. Set no number to come closer to the paper.

**Part D.** With the same code and the tables of 2026: for each year 2026 to 2037 the CO2 of the three groups in
million tons and the price of embedded CO2 of each in that year's dollars. One small table, no revenue.

The report is text, at most 170 lines: the answers of part A, the list of files, the two tables, `carbon_check.py` in
full, and your doubts.
