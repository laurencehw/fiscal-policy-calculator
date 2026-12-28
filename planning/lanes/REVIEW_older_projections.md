# Older CBO options on the wages and incomes CBO projected at the time

*Registered on December 28, 2026, before any of it was run. Branch
`claude/older-projections`, on top of `claude/comparison-years` (pull request 454).*

This came up while preparing the next item on the [roadmap](../ROADMAP.md), income above a
threshold. A better base for a rate change would have looked worse in the comparisons with CBO's
older options, for a reason that has nothing to do with the base.

## 1. What is wrong

CBO's options of 2018, 2020 and 2022 are estimates on the projection CBO had then. The three volumes
name it: April 2018, September 2020 and May 2022. The corporate rows have run on the receipts of
those projections since September 2026
([plan](CORP_outlook_vintages.md)). The payroll and income tax rows have not. They run on wages from
February 2024 and on incomes from June 2024, after the inflation of 2021 to 2023.

The difference is large. By CBO's own projections, the economy of 2028 was to be 9% smaller in April
2018 than in June 2024, and 12% smaller in September 2020, once both are counted from the same last
completed year. A one-point tax on wages then raises that much less, whoever prices it.

There is an error of the calculator's own on top. CBO's 2018 and 2020 windows open before the tables
on file do, and the calculator fills the gap by carrying a growth rate back.

- **Wages before 2025 are carried back at one growth rate.** Wages in fiscal year 2019 come out as
  $9,874 billion. They were $9,212 billion, and CBO's April 2018 projection had $9,179 billion.
- **Incomes and the number of tax returns before 2021 are carried back at 10% a year**, the growth of
  the economy from 2021 to 2022. That gives 132 million returns in 2019. There were 158 million.

The notes on these rows say so, and give it as a reason for their gaps. It is not a gap between two
methods, and it can be removed.

The pages have a small version of the same fault. Three Social Security pages, and a payroll tax
typed into Ask, read wages from February 2024 while the site runs on the projection of February 2026.
When CBO publishes its next projection they would stay behind again.

## 2. Method

**One rule for a comparison that names an older projection.** An amount in that projection is the
amount on file for the year, times the growth the older projection had from its last completed year to
that year, over the growth that CBO's 2024 projection has from the same year. Where the year is not
on file, the nearest one that is takes its place, and the growth is counted to that one.

    amount(P, y) = on_file(f) * [X_P(y) / X_P(h)] / [X_now(f) / X_now(h)]

`P` is the older projection, `h` its last completed year, `y` the year, `f` the nearest year on file.
`X` is one of three things that CBO prints in each projection:

| What is scaled | `X` | Why |
|---|---|---|
| Wages, for a payroll tax | Wages and salaries, by fiscal year | It is the tax base itself |
| Adjusted gross income and taxable income, for an income tax | Gross domestic product, by calendar year | CBO's income detail of the time is not in a form I can read. The calculator already uses GDP wherever a projection has no income detail |
| The dollar amounts in the law (bracket floors, standard deduction, exemptions) | Consumer prices of the year before | The law raises them with prices |

Counting growth from `h` keeps later corrections of the past out of it. The Commerce Department has
since raised its estimate of GDP in 2021 by 2.6%, which changes nobody's tax return.

Wages take a shorter road, because the older projection has every year of the window:
`wages(P, y) = wages(h) * W_P(y) / W_P(h)`, with the wages of `h` as CBO's file of February 2024 has
them.

**What stays.** Amounts fixed in dollars stay as they are. The number of returns before 2021 is held
at 2021's number. The share that the alternative minimum tax takes back, the rates people pay and the
timing of receipts are computed on the projection of 2024, as before. The base above a threshold is
priced as it is on the pages. Its three known faults are the next piece of work and are not touched.

**Which rows.** Every option check whose figure was made on a projection that is not on file, and
whose base is wages, adjusted gross income or taxable income, whichever way the change goes. That is
17 of the 45:

- the 2018 volume (April 2018): one point on all rates, on the top two and on the top four brackets;
  one and two points of Medicare payroll tax;
- the 2020 volume (September 2020): the same five;
- the 2022 volume (May 2022): one point on all rates, two points on the top four brackets, the two
  surtaxes on adjusted gross income, and a new payroll tax of 1% and 2%;
- the House's 2021 surcharge above $10 million (JCX-46-21). That document names no projection. The
  same committee's analysis of the economic effects of the same bill counts from CBO's projection of
  July 2021, so the row takes that one.

Not among them are CBO's capital gains option in the three volumes and its limit on employer health
coverage in the third, because its older projections of gains and of premiums are not in a document
that I can read. Treasury's 2021 row on gains rests on the Administration's own projection. The
corporate rows are done, and the 2024 volume runs on a projection of its own year.

**Wages on the projection in use.** The payroll module gets the wages of every projection on file, and
asks which one is in use, as the other modules do. The factor from all wages to wages covered by
Medicare is measured in 2023 (12,178.2 over that year's wages), with 2023 as each projection has it.
Years before a projection's first come from CBO's history of wages, not from a growth rate.

No rate, response or share changes.

## 3. Sources

| Projection | Last completed year | GDP | Wages | Prices |
|---|---|---|---|---|
| April 2018 | 2017 | CBO, *The Budget and Economic Outlook: 2018 to 2028*, [appendix D](https://cbo.gov/sites/default/files/115th-congress-2017-2018/reports/53651-outlook-appendixd.pdf), table D-1, p. 140 | Table D-2, p. 141 | Table D-1, p. 140 |
| September 2020 | 2019 | CBO, *An Update to the Budget Outlook: 2020 to 2030*, [table 1](https://www.cbo.gov/system/files/2020-09/56517-Budget-Outlook.pdf), by fiscal year | The share of GDP in CBO's economic forecast of July 2020, [table 1](https://www.cbo.gov/system/files/2020-07/56442-CBO-update-economic-outlook.pdf), p. 3 | The same table |
| July 2021 | 2020 | CBO, *An Update to the Budget and Economic Outlook: 2021 to 2031*, [table 1](https://www.cbo.gov/system/files/2021-07/57218-Outlook.pdf), p. 2, by fiscal year | Not needed | Not needed |
| May 2022 | 2021 | CBO's data repository, [`quarterly_2022-05.csv`](https://github.com/US-CBO/cbo-data/blob/284a95665f9f2f74ed1f482feb629b43fce323da/data/economic/historical_economic/quarterly_2022-05.csv) | The same file | The same file |
| 2024 | | The same repository, `quarterly_2024-06.csv` | `quarterly_2024-02.csv` | `quarterly_2024-06.csv` |

The volumes name their projections in
[2018](https://www.cbo.gov/publication/54667), [2020](https://www.cbo.gov/publication/56783) and
[2022](https://www.cbo.gov/publication/58164), and `cbo_options.py` has recorded them since those
rows were entered. The committee's analysis of the 2021 bill is
[here](https://www.jct.gov/getattachment/9a490f3f-d2ef-436f-b100-75323dcd6f93/HR-5376-Macro-Build-Back-Better-Act.pdf).
A fiscal-year amount becomes a calendar-year one as three quarters of its own year and one quarter of
the next.

What the rule gives, worked out from these tables before anything is scored:

| Growth against 2024's projection | First year of the window | Fifth | Last |
|---|--:|--:|--:|
| April 2018, GDP (2019, 2023, 2028) | 1.004 | 0.919 | 0.911 |
| April 2018, wages | 1.009 | 0.946 | 0.925 |
| September 2020, GDP (2021, 2025, 2030) | 0.920 | 0.860 | 0.880 |
| September 2020, wages | 0.913 | 0.854 | 0.857 |
| July 2021, GDP (2022, 2026, 2031) | 0.954 | 0.908 | 0.908 |
| May 2022, GDP (2023, 2027, 2032) | 0.995 | 0.974 | 0.979 |
| May 2022, wages | 0.998 | 0.960 | 0.951 |

## 4. What I expect

Worked out by hand: today's yearly amounts times the ratios above, and for a floor that moves by less
than incomes do, a further change of one percent for each percent between them. Most rows are too
high today, and lower incomes bring them down. So most should come closer. That is known in advance
and is no evidence for the method. Three rows are expected to move away, and their figures are in bold.

| Row | Today | Expected | Range |
|---|--:|--:|--:|
| 2018, one point on all rates | 4.3% over | 1% under | 3% under to 2% over |
| 2018, one point on the top two brackets | 3.6% over | 1% under | 6% under to 4% over |
| 2018, one point on the top four brackets | 11.0% over | 6% over | 1% to 10% over |
| 2018, Medicare tax, one point | 20.1% over | 12% over | 10% to 14% over |
| 2018, Medicare tax, two points | 20.3% over | 12% over | 10% to 14% over |
| 2020, one point on all rates | 11.7% over | 2% under | 5% under to 1% over |
| 2020, one point on the top two brackets | 18.7% over | 1% over | 5% under to 6% over |
| 2020, one point on the top four brackets | 25.4% over | 7% over | 1% to 12% over |
| 2020, Medicare tax, one point | 33.7% over | 14% over | 12% to 18% over |
| 2020, Medicare tax, two points | 34.6% over | 15% over | 12% to 18% over |
| 2022, one point on all rates | 5.6% under | **8% under** | 10% to 5.5% under |
| 2022, two points on the top four brackets | 3.1% over | 2% over | 1% under to 4% over |
| 2022, surtax of 1% above the standard deduction | 1.9% over | 0% | 2.5% under to 2% over |
| 2022, surtax of 2% above the fourth bracket | 0.6% under | **2% under** | 5% under to 0% |
| 2022, new payroll tax of 1% | 12.1% over | 8% over | 6% to 10% over |
| 2022, new payroll tax of 2% | 12.6% over | 8% over | 6% to 10% over |
| House surcharge of 2021 | 40.9% under | **49% under** | 53% to 46% under |

| Average gap | Today | Expected | Range |
|---|--:|--:|--:|
| Option checks, all 45 | 11.8% | 9.3% | 8.5% to 10.3% |
| Income tax rate changes (11) | 13.0% | 8% | 6.5% to 10% |
| Payroll tax changes (8) | 18.6% | 11% | 9.5% to 12.5% |
| Income surtaxes (5) | 11.6% | **13%** | 12% to 15% |

**Pages.** Ending the Social Security cap, covering 90% of wages and taxing earnings above $250,000:
within 0.3% of today's scores, because only the growth of wages since 2025 matters there. A payroll
tax typed into Ask: 0.8% to 1.3% higher, because wages in 2023 were since found to be 0.6% lower and
the ones CBO projects now are 0.3% higher. No other page moves. Of the real-policy checks, only the
three on the Social Security cap can move, by less than 0.5%.

**Limits.** None is loosened. Where a class improves, its limit goes down by the usual rule.

## 5. What would show a mistake

- A row outside the 17, or a page outside the three, that moves.
- An all-rates row whose amounts by tax year, from 2021 on, are not today's times the ratios in
  section 3.
- Wages in 2019 to 2024 that differ from CBO's history, for a projection that has them as history.

## 6. Before the run: calendar years (December 28, 2026)

Section 3 takes a calendar year as three quarters of its own fiscal year and one quarter of the next.
That goes wrong for the last completed year of the two projections from the pandemic, and every later
year is counted from that one. Fiscal year 2020 holds the collapse of that spring, so the rule puts
GDP in 2019 1.6% too low. Fiscal year 2021 holds the recovery, so it puts GDP in 2020 2% too high.

Both projections therefore take the growth of calendar-year GDP as CBO prints it, for every year that
its table prints alone: 2020 to 2022 in July 2020 (-5.1%, 4.8%, 4.6%, table 1, p. 3) and 2021 to 2023
in [July 2021](https://www.cbo.gov/system/files/2021-07/57218-Outlook.pdf) (9.7%, 7.2%, 3.8%, table 2,
p. 4). A later year grows with GDP in the budget table, three quarters of the growth in its own
fiscal year and one quarter of the growth in the next. That meets the averages which the two tables
print for the later years (4.2% and 4.2%, and 3.4% and 3.7%).

| Growth against 2024's projection | First year of the window | Fifth | Last |
|---|--:|--:|--:|
| September 2020, GDP (2021, 2025, 2030) | 0.907 | 0.846 | 0.866 |
| July 2021, GDP (2022, 2026, 2031) | 0.974 | 0.926 | 0.926 |

Four expected figures change, and no average does by more than half a point:

| Row | Expected | Range |
|---|--:|--:|
| 2020, one point on all rates | 4% under | 7% under to 0% |
| 2020, one point on the top two brackets | 2% under | 8% under to 4% over |
| 2020, one point on the top four brackets | 4% over | 2% under to 10% over |
| House surcharge of 2021 | **47% under** | 52% to 44% under |

Wages are counted between fiscal years and do not change. Nothing has been run.

## 7. After the first run: the gains inside a surtax (December 28, 2026)

The first run is commit `08d2a645`. Sixteen of the 17 rows land inside their range, the three pages
move by 0.01%, and nothing else moves. The House's surcharge does not land inside: it comes out 55.6%
under its published figure. The plan expected 47% under, and 52% at most.

**Why.** Section 4 multiplied the whole of each year's amount by the ratio. The run did that with what
the surcharge raises before anybody responds, and with the response on wages and business income. It
did not do it with the response on gains. A surtax taxes gains as part of adjusted gross income, but
the response on them comes from the capital gains pages, which carry gains forward on a projection of
their own. So within one year the income above $10 million was 5% to 7% lower than in 2024's
projection, and the gains inside that income were not. For the surcharge the response on gains is 64%
of what it raises before a response, so the result falls by much more than the incomes do.

**The correction.** The rule in section 2 moves adjusted gross income. The gains inside a surtax are
part of it, so the response on them takes the same factor. The rows on a change in the rates on gains
alone are not touched, for the reason in section 2.

**What I expect from the second run**, worked out from the parts of the first: the surcharge 47.4%
under, the surtax of 1% above the standard deduction 0.1% under (0.2% in the first run), and the
surtax of 2% above the fourth bracket 1.9% under (2.4%). The ranges of sections 4 and 6 stand, and no
other row moves.

## 8. Outcome (December 28, 2026)

The second run is commit `e362791c`. All 17 rows are inside their range, and the correction moved only
the three surtax rows. Fourteen came closer to their published figure. Three moved away, and they are
the three in bold in sections 4 and 6. The average gap of the 17 went from 15.3% to 8.6%.

| Row | Published ($B) | Before | After | Gap before | Gap after |
|---|--:|--:|--:|--:|--:|
| 2018, one point on all rates | -905.4 | -944.5 | -898.4 | 4.3% over | 0.8% under |
| 2018, one point on the top two brackets | -123.4 | -127.8 | -121.6 | 3.6% over | 1.4% under |
| 2018, one point on the top four brackets | -222.9 | -247.5 | -236.1 | 11.0% over | 5.9% over |
| 2018, Medicare tax, one point | -898.3 | -1,079.0 | -1,007.6 | 20.1% over | 12.2% over |
| 2018, Medicare tax, two points | -1,786.5 | -2,149.2 | -2,006.9 | 20.3% over | 12.3% over |
| 2020, one point on all rates | -884.0 | -987.5 | -851.1 | 11.7% over | 3.7% under |
| 2020, one point on the top two brackets | -113.8 | -135.0 | -113.5 | 18.7% over | 0.2% under |
| 2020, one point on the top four brackets | -203.3 | -254.9 | -214.1 | 25.4% over | 5.3% over |
| 2020, Medicare tax, one point | -877.5 | -1,173.3 | -1,004.4 | 33.7% over | 14.5% over |
| 2020, Medicare tax, two points | -1,736.3 | -2,336.9 | -2,000.6 | 34.6% over | 15.2% over |
| 2022, one point on all rates | -1,081.3 | -1,021.2 | -999.5 | 5.6% under | **7.6% under** |
| 2022, two points on the top four brackets | -501.9 | -517.3 | -508.9 | 3.1% over | 1.4% over |
| 2022, surtax of 1% above the standard deduction | -1,329.1 | -1,354.4 | -1,327.6 | 1.9% over | 0.1% under |
| 2022, surtax of 2% above the fourth bracket | -773.8 | -769.1 | -758.5 | 0.6% under | **2.0% under** |
| 2022, new payroll tax of 1% | -1,135.7 | -1,273.2 | -1,223.7 | 12.1% over | 7.8% over |
| 2022, new payroll tax of 2% | -2,252.7 | -2,536.0 | -2,437.4 | 12.6% over | 8.2% over |
| House surcharge of 2021 | -227.8 | -134.5 | -118.7 | 40.9% under | **47.9% under** |

| Average gap | Before | Expected | After |
|---|--:|--:|--:|
| Option checks, all 45 | 11.8% | 9.3% | 9.3% |
| Income tax rate changes (11) | 13.0% | 8% | 7.8% |
| Payroll tax changes (8) | 18.6% | 11% | 10.7% |
| Income surtaxes (5) | 11.6% | 13% | 12.9% |

Of the 45, 39 are within 15% (34 before) and 42 within 25% (39 before). As the plan says, most of these
rows were too high and lower incomes bring them down, so the better average is no evidence for the
method.

**A check that uses nothing of the calculator.** One more point on every rate raises 1% of ordinary
taxable income before anybody responds, and CBO prints both that income and its score. Its 2024 score
is 12.4% below that amount. On the incomes of 2024, its 2022 and 2020 scores were 14.8% and 25.1%
below it. On the incomes this rule gives for their own projections they are 12.9% and 13.1% below. For
one point on the top four brackets the three are 28.2%, 30.6% and 31.6%, where the older two were
32.1% and 41.0% (`scripts/ordinary_base_decomposition.py`).

**Pages.** The three Social Security pages move by 0.01%. A payroll tax typed into Ask is 1.1% higher:
$1,447.5 billion for 1% on all wages, where it was $1,432.3 billion. No other page moves, and of the
other comparisons only the one on ending the Social Security cap does, by $0.1 billion. The blind test
on a new payroll tax reads the same wages, so the calculator's score of it rises too. Its gap played
no part in this change.

**What the plan had wrong.**
- The gains inside a surtax, which the first run left on 2024's incomes (section 7).
- Section 1 says that CBO expected an economy 12% smaller for 2028 in September 2020 than in June
  2024. With 2019 as CBO printed it (section 6) that is 14%.

**What had to change besides the rows.**
- Three scripts, among them the one behind the accuracy limits, and four tests put together the run of
  a comparison themselves, and would have scored these rows the old way. There is one function for it
  now (`scorer_for` in `validation/core.py`).
- One test asks that the option checks are more than twice as far off as the comparisons that are
  tuned to match. If they were not, a tuned row might have slipped in among them. The averages are
  9.3% and 4.9% on the tuned rows that test reads, so it compares the medians now, 7.7% and 1.8%.
- The limits get tighter by the usual rule: 10% for rate changes (was 16%), 14% for payroll taxes (was
  24%), and 41 of the 45 rows within 25% (was 38). The one for surtaxes stays at 15%.
- The error range on the page for a 39.6% top rate narrows from 13.0% to 7.8%. On the three surtax
  pages it widens from 11.6% to 12.9%.

**Found on the way, and not done here.** CBO's Medicare options of 2018 and 2020 split the increase
evenly between employers and employees. The four rows price a tax that employees pay in full. An
employer who pays more tax pays lower wages, and less income tax is paid on those. The payroll module
has that loss, and by hand it would take the four from 12% to 15% over to 5% to 8% under. It is a
change of a row's design, so it gets a plan of its own, and it is first on the roadmap.

**Left as it was.** The three option checks on capital gains and the one on employer health coverage in
the older volumes run on 2024's amounts, for the reason in section 2.
