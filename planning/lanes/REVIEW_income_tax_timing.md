# Lane REVIEW-income-tax-timing: when income-tax money arrives, who responds, and the minimum tax

*Pre-registered 2026-12-27 against `main` @ `24f08ff3`, in this lane's first commit, before any
module, scenario, target or page was edited and before any new score was computed. The outturn is
appended at the end, in the last commit.*

## 1. What is wrong today

Three things, in one plan, because each of them hides the others.

* **A score counts a whole tax year in the fiscal year of the same number.** The government's year
  ends on September 30. A good part of a year's income tax is paid or refunded in the spring after
  it, which is the next fiscal year. The Joint Committee on Taxation (JCT), CBO, Treasury and Penn
  Wharton all count it there. A change that starts on January 1, 2026 has ten tax years in the
  calculator's 2026 to 2035, and a little more than nine in theirs.
* **Everybody responds to a rate change like people at the top.** The calculator lets reported
  income fall with an elasticity of 0.25 at every income. That takes 8.6% off a one-point rise in
  every rate. The models that print their rule give 0.25 to people at the top only (section 2).
* **A change in the rates leaves out the alternative minimum tax (AMT).** The AMT is a second
  calculation, and people pay whichever tax is higher. Raise the ordinary rates and people on the
  AMT pay less of it. Cut them and more people fall under it, which takes part of the cut back.
  The page on a five-point cut of every rate counts none of this.

The third is not on the roadmap. I found it while reading the documents for the first two. The
comparisons with CBO's options come close today partly because the response is too large and the AMT
is missing.

## 2. The sources

A score that the calculator is compared with is the source of none of these.

**When the money arrives**

| what changes | share that arrives in the same fiscal year | where it comes from |
|---|--:|---|
| rates, brackets, the standard deduction, a limit on the tax | 70% | JCT, [JCX-67-17](https://www.jct.gov/getattachment/2f1d880c-ca26-429d-9044-63ac084d07cd/x-67-17-5053.pdf), rows A.1 to A.3 |
| itemized deductions | 60% | the same table, row D.1 |
| a child credit claimed on the return | 47% | the same table, row C.1 |
| the individual AMT | 10% in the first year of a change, 30% after it | the same table, row G |
| credits that are mostly refunded | 10% | Tax Policy Center, [methodology](https://taxpolicycenter.org/resources/tpcs-methodology-model-revenue-estimates) |
| capital gains and dividends at the lower rates | 45% | CBO's [letter of February 23, 2006](https://corpora.tika.apache.org/base/docs/govdocs1/145/145858.pdf): tax by calendar year beside receipts by fiscal year, 1990 to 2005 |
| gains taxed at death | 0% | the last return is due on April 15 of the next year, IRS [Publication 559](https://www.irs.gov/pub/irs-prior/p559--2025.pdf), p. 5 |
| a credit paid every month from January | 75% | nine of a calendar year's twelve months are in the fiscal year |

JCX-67-17 is the JCT's table for the 2017 law, year by year. Most of the law's parts ended after
2025, so fiscal 2026 holds only what tax year 2025 still brings. That amount over the one of fiscal
2025 gives the split. For the rates it is 52.0 over 171.1, and with the 4.1% that the row grows in
the year before, 30% arrives a year late. For the AMT the first two fiscal years hold 6.9 and 82.5.
Together that is a whole tax year and 30% of the next one, so a year is about 68, and a tenth of it
came in its own fiscal year. No comparison of an income-tax page uses this table.

For gains, receipts are worked out as `a` times this year's tax and `1 - a` times last year's. The
value that fits CBO's sixteen years best is 0.45.

Penn Wharton books a quarter of withholding and all final payments and refunds in the next year
([model document](https://budgetmodel.wharton.upenn.edu/model-docs/HouseholdAndBusinessTaxation.pdf),
p. 33). The Tax Policy Center splits changes tied to wages 75 to 25. The JCT's 70% is close to both.

**Who responds**

* Tax Foundation: 0.25 for income in the top ordinary bracket and none below it
  ([methodology, July 2026](https://taxfoundation.org/wp-content/uploads/2026/07/ModelMeth26.pdf), p. 4).
* Tax Policy Center: the elasticity rises with income and is 0.25 for the top 0.1%
  ([description](https://taxpolicycenter.org/projects/resources/tax-model-resources/brief-description-tax-model)).
* JCT: different elasticities by income group, rising with income, with no values printed. Its own
  measurement where the 15% bracket ended is 0.00 to 0.06
  ([JCX-2-17](https://www.jct.gov/getattachment/a551a96e-ff70-41d2-b583-23217d5ac433/x-2-17-4967.pdf),
  part IV), and it warns against using zero for high incomes (part V).
* Gruber and Saez ([2002](https://eml.berkeley.edu/~saez/w7512.pdf), table 8) find next to nothing for
  broad income below $100,000 of 1992. They call their figures by group suggestive.

**The AMT.** The law is in CBO's table of tax parameters. In the JCT's worked example of one more
point on every rate in tax year 2015
([JCX-75-15](https://jct.gov/getattachment/0308b4da-ff48-4e9e-92f6-3592eb6a45ac/x-75-15-4776.pdf),
p. 41), the regular tax rises by $65.6 billion and the AMT falls by $7.3 billion, or 11% of it.

## 3. The method

**Timing.** The calculator keeps working out tax years. A new last step turns them into fiscal
years: a fiscal year holds the share above of its own tax year and the rest of the year before. The
static effect and the response move together. A surtax's gains move with the share for gains and the
rest of it with the one for rates. The shares are computed from the JCT's rows, which go into a data
file, and not typed. If a proposal was already in force the year before the first scored one, that
year is taken to be as large as the first.

**The response.** People whose income reaches the top ordinary bracket respond with 0.25, as now.
Everybody else responds with 0.03, the middle of the JCT's 0.00 to 0.06. That is measured near the
middle of the income range, so for the 24% to 35% brackets it is an assumption. The same two groups
respond to a surtax on their wages and other income. Gains keep their own response. An elasticity
that a reader types in Tailor is the one at the top, and the other moves in proportion.

**The AMT.** The returns that price the deduction for state and local taxes
(`salt_itemizers.py`) already have their regular tax and their AMT, under today's law and under the
law that would have returned after 2025. For a change of the ordinary rates, each return gets the
change on its own income above the floor, and its AMT is worked out again. The AMT's part of the
change, year by year, is taken off the static effect. A surtax is added to both taxes, so it has no
such part.

Checked before this plan, with existing code and without a score: these returns have 1% to 7% more
ordinary taxable income than CBO's projections, bracket by bracket between 13% less and 14% more.
Under the older law they have 6.1 to 6.7 million AMT payers in 2026 where CBO has 7.2 to 7.3 million,
and $50 to $54 billion of AMT where CBO has $76 to $83 billion. Under today's law they have none,
where CBO has 0.6 million payers and $7 billion. So what the AMT takes back will be too small rather
than too large.

**Comparisons use the years of their document.** CBO's, the JCT's, Treasury's and Penn Wharton's
figures are for fiscal years, and so is the Tax Policy Center's on the American Family Act. That one
takes the bill to be in force since January 2025. Tax Foundation's guide says that its ten years are
calendar years. Its two papers of 2026 on bills and its two December posts on credits don't say, and
I treat them like the guide, because they come from the same model. The calculator is compared with
these on whole tax years, as now. The Budget Lab at Yale doesn't say, and I treat its figure as fiscal.

## 4. What stays

* **What already has its own timing:** the four 2025 deductions, the employer health limit, estates,
  payroll taxes, corporate taxes, bonus depreciation, tariffs and IRS money.
* **What is already in fiscal years:** the parts of the 2017 law, the premium credits and the net
  investment income tax. The Joint Committee's yearly cost of a tax break is too, so only its first
  year is cut to the share above.
* **An amount that was typed in** keeps its years.
* **The base.** For a rise in every rate the calculator's taxable income is 5% under CBO's in 2025
  and 10% under in 2034. That is item 5 of the roadmap. It will show more clearly after this lane.
* **Credits.** A lower tax leaves some families without enough tax for their credits. In the JCT's
  example this is 0.5% of a one-point rise. It is left out, and the page on the five-point cut says so.

## 5. What I expect

Ten years, billions of dollars, minus lowers the deficit. The ranges are arithmetic on today's yearly
amounts, with an AMT part of 10% to 18% of a change in every rate and 15% to 28% of one in the top
four brackets under the older law. The new method has not been run.

**Pages**

| page | today | expected |
|---|--:|--:|
| `across-the-board-rate-cut-5pp` | +6,876.7 | +5,800 to +6,650 |
| `middle-class-rate-cut-2pp` | +1,401.6 | +1,430 to +1,580 |
| `top-rate-39-6` | −418.1 | −400 to −440 |
| `top-rate-45` | −979.7 | −930 to −985 |
| `medicare-surcharge-2pp` | −323.4 | −310 to −365 |
| `millionaire-surtax-5pp` | −394.1 | −365 to −380 |
| `ultra-millionaire-surtax-3pp` | −231.3 | −215 to −228 |
| `millionaires-surtax-act` | −749.7 | −690 to −725 |
| `working-americans-surtax` | −771.1 | −715 to −745 |
| `working-americans-tax-cut` | +1,469.6 | +1,410 to +1,425 |
| `keep-your-pay-act` | +6,118.3 | +5,880 to +5,960 |
| `american-family-act-child-credit` | +1,474.8 | +1,460 to +1,490 |
| `ctc-expansion-2021` | +705.0 | about +675 |
| `eitc-childless-expansion` | +145.9 | about +132 |
| `salt-cap-repeal` | +1,175.4 | about +1,109 |
| `salt-cap-40k-permanent` | +286.6 | about +265 |
| `charitable-deduction-cap` | −174.9 | about −169 |
| `amt-repeal-individual` | +73.1 | about +67 |
| `step-up-basis-eliminate` | −368.0 | about −320 |
| `ctc-extension` (archived) | +799.6 | about +757 |
| `amt-extend-tcja-relief` (archived) | +855.3 | about +776 |

Every other page keeps its score. First years shrink the most: a change of rates that starts in 2026
has about 70% of a year in fiscal 2026.

**Option checks**

| comparison | published | today | expected |
|---|--:|--:|--:|
| `cbo2019_opt1_all_rates_1pp` | −905.4 | −971.7 | −925 to −965 |
| `cbo2021_opt1_all_rates_1pp` | −884.0 | −1,044.9 | −955 to −1,015 |
| `illustrative_1pp_all` | −1,081.3 | −1,320.5 | −1,110 to −1,230 |
| `cbo_opt45_all_rates_1pp` | −1,185.3 | −1,182.1 | −1,000 to −1,100 |
| `cbo2019_opt1_top4_brackets_1pp` | −222.9 | −233.9 | −235 to −260 |
| `cbo2021_opt1_top4_brackets_1pp` | −203.3 | −253.7 | −240 to −275 |
| `cbo2023_opt13_top4_brackets_2pp` | −501.9 | −533.4 | −470 to −555 |
| `cbo_opt45_top4_brackets_2pp` | −569.5 | −565.6 | −465 to −570 |
| `cbo2019_opt1_top2_brackets_1pp` | −123.4 | −122.5 | −121 to −132 |
| `cbo2021_opt1_top2_brackets_1pp` | −113.8 | −130.4 | −127 to −140 |
| `biden_high_income_tax` | −245.9 | −150.6 | −140 to −155 |
| `cbo2023_opt13_agi_surtax_1pp_stdded` | −1,329.1 | −1,303.7 | −1,330 to −1,360 |
| `cbo2023_opt13_agi_surtax_2pp_bracket4` | −773.8 | −669.7 | −730 to −785 |
| `cbo_opt46_agi_surtax_1pp_20k` | −1,440.1 | −1,281.3 | −1,315 to −1,345 |
| `cbo_opt46_agi_surtax_2pp_100k` | −1,051.0 | −839.0 | −925 to −980 |
| `jct2021_bbba_high_income_surcharge` | −227.8 | −126.2 | −115 to −130 |
| `cbo2019_opt2_ltcg_qdiv_2pp` | −69.6 | −65.9 | about −59 |
| `cbo2021_opt2_ltcg_qdiv_2pp` | −75.2 | −73.8 | about −67 |
| `cbo2023_opt37_ltcg_qdiv_2pp` | −102.1 | −82.6 | about −74 |
| `cbo_opt47_ltcg_qdiv_2pp` | −103.3 | −92.5 | about −83 |
| `biden_capital_gains_39` | −288.6 | −336.7 | about −303 |
| `treasury_capgains_39_plus_stepup_elim` | −322.0 | −291.0 | −245 to −262 |
| `cbo_opt51_gains_at_death` | −536.1 | −345.9 | about −301 |

So I expect the surtaxes to come closer, the ordinary rates to stay about where they are on average
(12.6% today, 11% to 15% after), and **capital gains to get worse, from 14.1% to about 20%**. The
option checks together go from 12.7% to between 12.5% and 14%.

**The accuracy limits.** The one for capital gains is 18%. If the class ends above it, the limit is
the owner's to decide, and the timing stays in either way. The one for ordinary rates is 16%, and I
expect to stay under it.

**Real-policy checks**

| comparison | published | today | expected |
|---|--:|--:|--:|
| `repeal_salt_cap` | +1,169.0 | +1,207.5 | about +1,150 |
| `eliminate_salt` | −1,621.0 | −1,731.4 | about −1,650 |
| `pl119_21_salt_cap_40k` | −946.2 | −957.3 | about −905 |
| `biden_eitc_childless` | +162.6 | +176.8 | about +159 |
| `ctc_extension` | +692.8 | +799.6 | about +757 |
| `extend_tcja_amt` | +1,357.1 | +855.3 | about +776 |
| `pl119_21_amt_exemption` | +1,362.8 | +695.0 | about +615 |
| `cap_charitable` | −200.0 | −174.9 | about −169 |
| `eliminate_step_up` | −500.0 | −523.5 | about −480 |
| `gains_at_death_no_exemption` | −757.5 | −391.6 | about −340 |
| `cbo_2pp_all_brackets` | −70.0 | −79.8 | about −73 |
| `pwbm_39_no_stepup` | −113.0 | −26.6 | −10 to −35 |
| `pwbm_39_with_stepup` | +33.0 | +23.6 | +15 to +45 |
| `yale2025_agi_surtax_10pp` | −1,500.0 | −781.6 | −725 to −760 |
| `tpc2026_american_family_act` | +1,353.5 | +1,474.8 | +1,465 to +1,480 |

Tax Foundation's rows keep their results, because they are compared on whole tax years. The average
over the real-policy checks goes from 25.4% to about 26%.

## 6. What would show that the method is wrong

* The JCT's rows don't give shares between 0 and 1, or the ten years don't add up to the tax years
  less what arrives after the window.
* The AMT takes back less than 5% or more than 25% of one more point on every rate under the older
  law, where the JCT has 11% for 2015.
* A page or comparison outside the tables moves.
* A page or comparison lands outside its range. That is reported as a miss, and nothing is changed
  to bring it back.

## 7. Added on December 27, 2026, after the first results: sales made a year early

**This section is not blind.** All the scores of sections 3 to 5 were known when I wrote it. I found the
gap while I compared the calculator with CBO's option on capital gains year by year: the whole distance
was in the first two years. The amounts below come from arithmetic on the first run's yearly amounts.
The code that computes them had not been written.

**What is missing.** When a higher tax on gains is coming, some people sell in the year before it starts.
The calculator's response has a part for that, in the first year only: an elasticity of 1.20 on top of the
lasting 0.72, from the same paper (Dowd, McClelland and Muthitacharoen 2015). It takes those sales out of
the first year. It has never counted the tax that is paid on them in the year before. The plan for the
surtaxes found this fault and put it on the roadmap (`REVIEW_congress_surtax.md`, sections 5 and 9).

As long as a tax year was counted in the fiscal year of the same number, the fault only touched a change
that starts after the first scored year, because the year before was outside the ten years. With the
timing of section 3, 55% of the tax on the year before arrives in the first scored fiscal year. So the
timing cannot be right for gains without it.

**What the sources say.**

- Sales of assets at a gain went from $170.6 billion in 1985 to $324.4 billion in 1986, before the higher
  rate of 1987, and then to $144.2 billion in 1987 (Congressional Research Service,
  [R41364](https://www.everycrsreport.com/files/2026-03-03_R41364_940b6a05599778ea4652ed549ebb7e47698eed2e.html)).
- Final payments for 2012, the year before the rates of 2013, were $66 billion or 36% higher than the
  year before. CBO put that down to people with high incomes who expected a change in the law
  ([Monthly Budget Review, April 2013](https://www.cbo.gov/publication/44144)).
- The Joint Committee's estimate of the surcharge that the House passed in 2021 has $40.0 billion more in
  its first fiscal year and $18.7 billion less in its second (JCX-46-21, p. 6, transcribed in
  `fiscal_model/validation/benchmark_sources.py`).

**The method.** The sales that the first year loses to the first-year part of the response are made in the
year before instead, and pay today's rate there. That tax is counted like all tax on gains, 45% in its own
fiscal year and 55% in the next. For a lower rate it runs the other way: people wait, and the year before
loses the tax. Nothing is added when the change was already law before the first scored year. A comparison
on calendar years leaves it out when the change starts in the first of them. It holds for the gains inside
a surtax too. Gains taxed at death have no such part, because nobody chooses that year.

No number is new. In 1986 the rise was far larger than the shortfall of the next year, so the amount is
more likely too small than too large.

**What I expect.** For a page that starts in 2026, 55% of the tax is inside the ten years. The Millionaires
Surtax Act starts in 2027, so there all of it is.

| page | first run | expected |
|---|--:|--:|
| `millionaire-surtax-5pp` | −382.7 | −399 to −406 |
| `ultra-millionaire-surtax-3pp` | −224.1 | −234 to −238 |
| `millionaires-surtax-act` | −726.4 | −771 to −787 |
| `working-americans-surtax` | −754.4 | −784 to −795 |
| `medicare-surcharge-2pp` | −347.0 | −356 to −360 |

| comparison | published | first run | expected | gap, first run | gap, expected |
|---|--:|--:|--:|--:|--:|
| `cbo2019_opt2_ltcg_qdiv_2pp` | −69.6 | −59.4 | −66 to −70 | 14.7% | about 2% |
| `cbo2021_opt2_ltcg_qdiv_2pp` | −75.2 | −66.5 | −74 to −78 | 11.6% | about 1% |
| `cbo2023_opt37_ltcg_qdiv_2pp` | −102.1 | −74.4 | −83 to −87 | 27.1% | about 17% |
| `cbo_opt47_ltcg_qdiv_2pp` | −103.3 | −83.3 | −93 to −98 | 19.4% | about 8% |
| `biden_capital_gains_39` | −288.6 | −302.7 | −328 to −338 | 4.9% | about 15% |
| `treasury_capgains_39_plus_stepup_elim` | −322.0 | −261.1 | −282 to −291 | 18.9% | about 11% |
| `cbo2023_opt13_agi_surtax_1pp_stdded` | −1,329.1 | −1,348.9 | −1,353 to −1,356 | 1.5% | about 2% |
| `cbo2023_opt13_agi_surtax_2pp_bracket4` | −773.8 | −759.0 | −767 to −771 | 1.9% | about 1% |
| `cbo_opt46_agi_surtax_1pp_20k` | −1,440.1 | −1,337.5 | −1,342 to −1,345 | 7.1% | about 7% |
| `cbo_opt46_agi_surtax_2pp_100k` | −1,051.0 | −959.0 | −968 to −973 | 8.8% | about 8% |
| `jct2021_bbba_high_income_surcharge` | −227.8 | −124.1 | −132 to −137 | 45.5% | about 41% |
| `cbo_2pp_all_brackets` | −70.0 | −74.2 | −80 to −84 | 6.0% | about 17% |
| `pwbm_39_no_stepup` | −113.0 | −24.3 | −28 to −30 | 78.5% | about 75% |
| `pwbm_39_with_stepup` | +33.0 | +23.2 | +18 to +20 | 29.7% | about 44% |
| `yale2025_agi_surtax_10pp` | −1,500.0 | −761.1 | −784 to −793 | 49.3% | about 47% |

Three rows get further from their figure by more than ten points: `biden_capital_gains_39`,
`cbo_2pp_all_brackets` and `pwbm_39_with_stepup`. The capital gains checks would come to about 14% on
average, against 20.1% after the first run and 14.1% before this lane. The option checks together would
come to about 12.4%, with 39 of 45 within 25%. The second fiscal year of CBO's option on gains stays wrong:
CBO has +8.3 there, and the calculator will still be below zero.

**What would show that this section is wrong.** A page or comparison outside these tables moves, or the tax
added is larger than today's rate on the sales that the first year loses.

## 8. Outcome, December 27, 2026

**What was built.** `fiscal_model/receipts_timing.py` turns tax years into fiscal years, with shares it
computes from the rows of JCX-67-17 and CBO's letter of 2006 in
`fiscal_model/data_files/receipts_timing/`. `fiscal_model/amt_on_rate_changes.py` works out the
alternative minimum tax again for a change of the ordinary rates. The two groups of section 3 and the
early sales of section 7 are in the module of each kind of tax. A result now carries its tax years beside
its fiscal years, and "Show the working", the "Who pays" tables and the cross-check read the ones they
need.

**The 21 pages of section 5 moved, and no other.** Ten years, billions of dollars, minus lowers the
deficit. Section 7 replaced the range of five pages after the first run.

| page | before | expected (5) | expected (7) | now |
|---|--:|--:|--:|--:|
| `across-the-board-rate-cut-5pp` | +6,876.7 | +5,800 to +6,650 | – | +5,992.5 |
| `middle-class-rate-cut-2pp` | +1,401.6 | +1,430 to +1,580 | – | +1,491.3 |
| `top-rate-39-6` | −418.1 | −400 to −440 | – | −432.8 |
| `top-rate-45` | −979.7 | −930 to −985 | – | −961.1 |
| `medicare-surcharge-2pp` | −323.4 | −310 to −365 | −356 to −360 | −358.0 |
| `millionaire-surtax-5pp` | −394.1 | −365 to −380 | −399 to −406 | −402.6 |
| `ultra-millionaire-surtax-3pp` | −231.3 | −215 to −228 | −234 to −238 | −235.6 |
| `millionaires-surtax-act` | −749.7 | −690 to −725 | −771 to −787 | −779.0 |
| `working-americans-surtax` | −771.1 | −715 to −745 | −784 to −795 | −781.3 |
| `working-americans-tax-cut` | +1,469.6 | +1,410 to +1,425 | – | +1,418.3 |
| `keep-your-pay-act` | +6,118.3 | +5,880 to +5,960 | – | +5,869.5 |
| `american-family-act-child-credit` | +1,474.8 | +1,460 to +1,490 | – | +1,472.5 |
| `ctc-expansion-2021` | +705.0 | about +675 | – | +675.1 |
| `eitc-childless-expansion` | +145.9 | about +132 | – | +132.5 |
| `salt-cap-repeal` | +1,175.4 | about +1,109 | – | +1,109.5 |
| `salt-cap-40k-permanent` | +286.6 | about +265 | – | +265.3 |
| `charitable-deduction-cap` | −174.9 | about −169 | – | −168.8 |
| `amt-repeal-individual` | +73.1 | about +67 | – | +67.4 |
| `step-up-basis-eliminate` | −368.0 | about −320 | – | −320.1 |
| `ctc-extension` | +799.6 | about +757 | – | +757.2 |
| `amt-extend-tcja-relief` | +855.3 | about +776 | – | +776.2 |

**39 comparisons moved.** 19 came closer to their published figure, 18 moved away, and two have the same
gap as before.

| comparison | published | before | expected (5) | expected (7) | now | gap before | gap now |
|---|--:|--:|--:|--:|--:|--:|--:|
| `biden_capital_gains_39` | −288.6 | −336.7 | about −303 | −328 to −338 | −332.9 | 16.7% | 15.4% |
| `biden_high_income_tax` | −245.9 | −150.6 | −140 to −155 | – | −147.6 | 38.8% | 40.0% |
| `cbo2019_opt1_all_rates_1pp` | −905.4 | −971.7 | −925 to −965 | – | −944.5 | 7.3% | 4.3% |
| `cbo2019_opt1_top2_brackets_1pp` | −123.4 | −122.5 | −121 to −132 | – | −127.8 | 0.7% | 3.6% |
| `cbo2019_opt1_top4_brackets_1pp` | −222.9 | −233.9 | −235 to −260 | – | −247.5 | 4.9% | 11.0% |
| `cbo2019_opt2_ltcg_qdiv_2pp` | −69.6 | −65.9 | about −59 | −66 to −70 | −67.8 | 5.3% | 2.6% |
| `cbo2021_opt1_all_rates_1pp` | −884.0 | −1,044.9 | −955 to −1,015 | – | −987.5 | 18.2% | 11.7% |
| `cbo2021_opt1_top2_brackets_1pp` | −113.8 | −130.4 | −127 to −140 | – | −135.0 | 14.6% | 18.7% |
| `cbo2021_opt1_top4_brackets_1pp` | −203.3 | −253.7 | −240 to −275 | – | −254.9 | 24.8% | 25.4% |
| `cbo2021_opt2_ltcg_qdiv_2pp` | −75.2 | −73.8 | about −67 | −74 to −78 | −75.9 | 1.9% | 0.9% |
| `cbo2023_opt13_agi_surtax_1pp_stdded` | −1,329.1 | −1,303.7 | −1,330 to −1,360 | −1,353 to −1,356 | −1,354.4 | 1.9% | 1.9% |
| `cbo2023_opt13_agi_surtax_2pp_bracket4` | −773.8 | −669.7 | −730 to −785 | −767 to −771 | −769.1 | 13.5% | 0.6% |
| `cbo2023_opt13_top4_brackets_2pp` | −501.9 | −533.4 | −470 to −555 | – | −517.3 | 6.3% | 3.1% |
| `cbo2023_opt37_ltcg_qdiv_2pp` | −102.1 | −82.6 | about −74 | −83 to −87 | −85.0 | 19.1% | 16.8% |
| `cbo_opt45_all_rates_1pp` | −1,185.3 | −1,182.1 | −1,000 to −1,100 | – | −1,054.9 | 0.3% | 11.0% |
| `cbo_opt45_top4_brackets_2pp` | −569.5 | −565.6 | −465 to −570 | – | −520.7 | 0.7% | 8.6% |
| `cbo_opt46_agi_surtax_1pp_20k` | −1,440.1 | −1,281.3 | −1,315 to −1,345 | −1,342 to −1,345 | −1,343.6 | 11.0% | 6.7% |
| `cbo_opt46_agi_surtax_2pp_100k` | −1,051.0 | −839.0 | −925 to −980 | −968 to −973 | −970.5 | 20.2% | 7.7% |
| `cbo_opt47_ltcg_qdiv_2pp` | −103.3 | −92.5 | about −83 | −93 to −98 | −95.1 | 10.5% | 7.9% |
| `cbo_opt51_gains_at_death` | −536.1 | −345.9 | about −301 | – | −301.0 | 35.5% | 43.9% |
| `illustrative_1pp_all` | −1,081.3 | −1,320.5 | −1,110 to −1,230 | – | −1,334.7 | 22.1% | 23.4% |
| `jct2021_bbba_high_income_surcharge` | −227.8 | −126.2 | −115 to −130 | −132 to −137 | −134.5 | 44.6% | 40.9% |
| `treasury_capgains_39_plus_stepup_elim` | −322.0 | −291.0 | −245 to −262 | −282 to −291 | −286.6 | 9.6% | 11.0% |
| `biden_eitc_childless` | +162.6 | +176.8 | about +159 | – | +160.9 | 8.7% | 1.1% |
| `cbo_2pp_all_brackets` | −70.0 | −79.8 | about −73 | −80 to −84 | −81.8 | 14.0% | 16.9% |
| `ctc_extension` | +692.8 | +799.6 | about +757 | – | +757.2 | 15.4% | 9.3% |
| `eliminate_salt` | −1,621.0 | −1,731.4 | about −1,650 | – | −1,641.4 | 6.8% | 1.3% |
| `extend_tcja_amt` | +1,357.1 | +855.3 | about +776 | – | +776.2 | 37.0% | 42.8% |
| `gains_at_death_no_exemption` | −757.5 | −391.6 | about −340 | – | −340.6 | 48.3% | 55.0% |
| `pl119_21_amt_exemption` | +1,362.8 | +695.0 | about +615 | – | +626.4 | 49.0% | 54.0% |
| `pl119_21_salt_cap_40k` | −946.2 | −957.3 | about −905 | – | −895.2 | 1.2% | 5.4% |
| `pwbm_39_no_stepup` | −113.0 | −26.6 | −10 to −35 | −28 to −30 | −28.7 | 76.5% | 74.6% |
| `pwbm_39_with_stepup` | +33.0 | +23.6 | +15 to +45 | +18 to +20 | +18.7 | 28.4% | 43.4% |
| `repeal_salt_cap` | +1,169.0 | +1,207.5 | about +1,150 | – | +1,147.9 | 3.3% | 1.8% |
| `tf2026_keep_your_pay_act` | +6,712.5 | +6,118.3 | not named | – | +6,038.1 | 8.9% | 10.0% |
| `tpc2026_american_family_act` | +1,353.5 | +1,474.8 | +1,465 to +1,480 | – | +1,475.3 | 9.0% | 9.0% |
| `yale2025_agi_surtax_10pp` | −1,500.0 | −781.6 | −725 to −760 | −784 to −793 | −788.3 | 47.9% | 47.4% |
| `cap_charitable` | −200.0 | −174.9 | about −169 | – | −168.8 | 12.5% | 15.6% |
| `eliminate_step_up` | −500.0 | −523.5 | about −480 | – | −479.9 | 4.7% | 4.0% |

**What landed outside its range.** Nothing was changed to bring a result back.

- **The first run**, before section 7. Three surtax pages and the Budget Lab's row were $1 to $9 billion
  outside section 5: `millionaire-surtax-5pp` at −382.7, `millionaires-surtax-act` at −726.4,
  `working-americans-surtax` at −754.4 and `yale2025_agi_surtax_10pp` at −761.1. In these scores a surtax
  loses money on capital gains, because fewer sales cost more of today's tax than the surtax brings in on
  the rest. So less money moves out of the ten years than I had assumed.
- **`working-americans-surtax`**, −781.3 where section 7 expected −784 to −795. The arithmetic used one
  rate for a surtax with three steps. The code now weighs the share of gains step by step, which took
  1.7 off a first −783.0.
- **`keep-your-pay-act`**, +5,869.5 where I expected +5,880 to +5,960, and its comparison, which
  section 5 should have named. The bill raises the 35% rate to 41%. People in that bracket now respond
  with 0.03, so the higher rates raise more.
- **`illustrative_1pp_all`**, −1,334.7 where I expected −1,110 to −1,230. That row runs on today's law. I
  had given it the AMT part of the older law, and under today's law the AMT takes back nothing from one
  more point.
- **`pl119_21_amt_exemption`**, +626.4 where I expected about +615. That was a rough estimate.

**A mistake that the ranges caught.** `biden_high_income_tax` first came out at −174.9, which is closer to
its published −245.9 and outside its range. The AMT had been worked out for each step of a rate level by
itself, as if the others didn't exist. Worked out together it is −147.6.

**The averages.**

| kind | before | now |
|---|--:|--:|
| Option checks, 45 | 12.7%, 40 within 25% | 12.5%, 39 within 25% |
| of these: ordinary rates, 11 | 12.6% | 14.6% |
| of these: capital gains, 7 | 14.1% | 14.1% |
| of these: surtaxes, 5 | 18.2% | 11.6% |
| Real-policy checks, 62 | 26.8% | 27.1% |
| Tuned to match, 22 | 8.2% | 8.3% |
| One amount left out at a time, 19 | 28.6% | 28.0% |

The ordinary rates got worse for a reason worth keeping. Split into parts, CBO's option of December 2024 on
every rate shows old errors that hid each other. Money that arrives after the ten years and the minimum
tax had made the score too large, by $37 billion and $153 billion. The strong response had made it too
small, by $63 billion, and so had the calculator's income, which is 5% to 10% under CBO's. The row went from
0.3% off to 11.0%, and what is left is the income. That is on the roadmap as "Income above a threshold".

**The accuracy limits.** `cbo2021_opt1_top4_brackets_1pp` went from 24.8% to 25.4%, so 39 option checks are
within 25% where the limit asked for 40. The owner lowered that limit to 38 on December 27. The limit for
surtaxes went down from 23% to 15%, by the rule in the workflow. The others stay.

**The checks of section 6.**

- Every share is between 0 and 1. The ten years add up to the tax years less what arrives after them, for
  every page (`tests/test_receipts_timing.py`).
- Under the older law the AMT takes back 13.2% of one more point on every rate in 2026. The JCT has 11% for
  2015, and I had set 5% to 25%.
- One comparison outside the tables moved, `tf2026_keep_your_pay_act`, from 8.9% to 10.0%.

**Two checks from CBO's own yearly amounts.**

- **Capital gains.** With the new timing and the early sales, the lasting response that would give CBO's
  four published totals for two more points on gains is 0.71 (2018), 0.72 (2020), 0.65 (2022) and 0.69
  (2024), at a 22% rate. The calculator's is 0.72 and was not changed.
- **A cap on deductions.** For the step from the full deduction for state and local taxes to the cap, CBO
  has $98 billion in the first two fiscal years and the shares give $115 billion. After that every year is
  within 2%. The first money of a new rule may arrive more slowly than the shares say.

**What the plan did not name.**

- **One amount left out at a time.** The held-out child credit of 2021 is now timed like its row. Its gap
  went from 10.0% to 14.7%.
- **The blind tests.** Tax Foundation's options are for calendar years, so they count whole tax years, like
  its other figures. They read what they read before. The page gave two wrong reasons for their gaps, and I
  found them while I read it again: a difference in years, and a lower elasticity of capital gains at Tax
  Foundation. Its [description of its model](https://taxfoundation.org/wp-content/uploads/2026/07/ModelMeth26.pdf)
  has 0.79, a little above the calculator's 0.72. Both are corrected (ERR-2026-036), and nothing in the
  model changed.
- **The cross-check** with two open-source tax models now runs the calculator on each model's own years.
  One counts fiscal years and the other calendar years.
- **Notes on gaps.** Three went out because their gap is now under 15%, four were corrected, and three new
  ones are drafts for the owner.
- **Tailor's first answer** takes about a second longer, because the checks behind its error range work out
  the minimum tax too.

**What stays open.** The calculator's income above a threshold and under every rate. How fast the first
money of a new rule arrives. Whether the lasting response of gains should be the Treasury's or the Joint
Committee's, which the owner froze in September 2026.
