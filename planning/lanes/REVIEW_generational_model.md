# Lane REVIEW-generational-model: a starting point that adds up

*Pre-registered 2026-12-26 against `claude/drug-pages-todays-law` @ `e4c2b34e` (PR #418), in
this lane's first commit, before any file of the model, its tests, the API or the page was
edited. The outturn is appended at the end, in the last commit.*

## 1. What is wrong today

The Generations page runs a model of 55 generations, ages 21 to 75. A reader moves the tax on
capital income, the payroll tax or Social Security benefits, and the page shows what happens
to output and to each generation. Nothing on it feeds a proposal's score.

1. **It does not start from the economy it describes.** The targets written in its own code
   are a capital stock of 3.0 times GDP, a return of 4% to 5% and debt of 99% of GDP. It
   starts at 2.15, 11.3% and 135%. How much people care about the future was typed in and
   never set to a target, and the debt is worked out from a first guess of GDP.
2. **Its accounts do not add up.** 9.3% of GDP is produced and used by nobody. All household
   savings become machines and buildings, so nobody holds the government's debt. Taxpayers
   pay 15% of GDP in interest that no household receives. Households also plan as if wages
   never grew, while the government's budget assumes growth of 2% a year.
3. **It gives later generations the wrong direction.** The page says later generations gain
   from a lower capital tax. They lose. When a tax cut on capital lowers interest rates, the
   government pays less interest. In this model nobody received that interest, so nobody
   lost it, and taxpayers got a free gain. In every version I tried whose accounts add up,
   new workers lose from the cut and gain from a rise. The direction for GDP, capital and wages
   does not change.
4. **The payroll control never changes anything.** Hours of work are fixed and a general tax
   on wages keeps the budget in balance, so a higher payroll tax lowers that other tax by
   the same amount. The page shows zeros and does not say why.
5. **The bars by age compare two long runs.** The note says they are for each age alive at
   the start, but the figures assume that every one of them had always lived under the new
   rules.

## 2. What I will build

* **The capital stock is the target, and the return follows from it.** The discount factor
  is set so that capital is 3.0 times GDP. With a capital share of 0.35 and depreciation of
  5% that makes the return 0.35 / 3.0 − 0.05 = 6.67%. The old list asked for 3.0 and for 4%
  to 5% at once, which these two values do not allow. A test works the factor out again.
* **Households hold the debt.** Their savings are the capital stock plus the government's
  debt, and both pay the same return. The tax on capital income falls on both. The debt is
  99% of the model's own GDP.
* **Wages and benefits grow 1.5% a year in households' plans too**, as in the government's
  budget.
* **A test that the accounts add up**, at the start and in every year of a path: output
  equals consumption, purchases and investment.
* **The debt per worker, adjusted for wage growth, stays where it started**, as today. The
  general tax on wages moves to keep it there. It may go below zero as long as wages are
  still taxed once the payroll tax is counted.
* **One search for the long run and one for the path.** The two older solvers, the path that
  assumed people expect nothing to change, and helpers that nothing uses are removed.
* **The bars by age follow each generation along the path**, from the savings it has at the
  start, with taxes, benefits and earnings growing with wages. Both sides are discounted at
  the starting return, as today.
* **The page.** The payroll control comes off, with one sentence on why. An old link that
  carries a payroll rate still opens and says the same. The page shows the tax on wages that
  balances the budget, payroll tax included, because it is what later generations gain or
  lose from. Every text that describes the old model is rewritten.
* **The API** keeps its payroll field, so that no program breaks, and says what it does.

## 3. What goes in, and where it comes from

No input changes except the discount factor. What the code says about several of them does.

| input | value | source, or an assumption with today's figure beside it |
|---|--:|---|
| capital stock / GDP | 3.0 | BEA fixed assets, private and government, housing included ([K1TTOTL1ES000](https://fred.stlouisfed.org/data/K1TTOTL1ES000) over [GDP](https://fred.stlouisfed.org/data/GDPA)): 3.0 in 2015 to 2019, 3.1 in 2024. The [Penn Wharton Budget Model](https://budgetmodel.wharton.upenn.edu/model-docs/OLGDocumentation.pdf) aims at 3.0 (p. 55) |
| discount factor | 1.0186, was 0.96 | set by the line above |
| capital share, depreciation | 0.35, 5% | unchanged, shared with the corporate tax channel. BEA's depreciation is about 5.5% of the stock at the start of the year ([M1TTOTL1ES000](https://fred.stlouisfed.org/data/M1TTOTL1ES000)) |
| government purchases / GDP | 17.5% | federal, state and local together: 17.4% in 2025 ([federal](https://fred.stlouisfed.org/data/A823RE1A156NBEA), [state and local](https://fred.stlouisfed.org/data/A829RE1A156NBEA)). The code called them federal discretionary spending |
| debt / GDP | 99% | CBO, February 2026: 99.5% at the end of fiscal 2025 |
| payroll tax | 12.4% | the law |
| benefit / average wage | 40% | a medium earner who retires at 67 gets 40% of career earnings ([2026 Trustees Report, Table V.C7](https://www.ssa.gov/oact/TR/2026/V_C_prog.html)) |
| tax on capital income | 30% | assumption. CBO puts the marginal federal rate on new investment at 12% in 2026 and 14% in 2036 (publication 53724, on file). [Trabandt and Uhlig](https://nber.org/system/files/working_papers/w15343/w15343.pdf) have an average of 36% for 1995 to 2007, all governments |
| growth of wages | 1.5% a year | assumption |
| growth of population | 0.5% a year | assumption, about twice the Social Security actuaries' 0.24% for 2025 to 2055 ([Table V.A3](https://www.ssa.gov/oact/TR/2026/V_A_demo.html)). Together the economy grows 2.0% a year; [CBO](https://www.cbo.gov/publication/62105) has 2.1% for potential GDP to 2030 and 1.8% after |
| how readily people put off spending (sigma) | 1.5 | assumption |
| earnings by age | a curve that peaks at 47 | assumption. Against BLS's [median weekly earnings](https://www.bls.gov/news.release/wkyeng.t03.htm) it is 20% high at ages 21 to 24, within 2% from 25 to 54 and 5% low from 55 to 64. The code credited a BLS survey that has no ages |

A discount factor above 1 is not an error. People here live to 75 for certain, leave nothing
behind and see their wages grow, so they save as much as Americans do only if they weigh
later years heavily. Other models of this kind end up near 1 for the same reason: 1.001 in
[Conesa, Kitao and Krueger](https://sagirikitao.github.io/mywebsite/ConesaKitaoKrueger_2009_AER.pdf),
1.004 in [Nishiyama and Smetters](https://www.nber.org/papers/w11622.pdf), up to 1.026 in
[İmrohoroğlu, İmrohoroğlu and Joines](https://www.minneapolisfed.org/research/dp/dp136.pdf).

## 4. Already computed before this plan

I wrote a separate prototype with the rules in §2 and ran it before writing this. So the
figures below are what I expect from the finished code, and agreement shows that the code
does what §2 says. It is no evidence that the model is right.

**Where it starts:** capital 3.00 times GDP, return 6.67%, debt 99%, consumption 61.5% of
GDP, purchases 17.5%, investment 21.0%, household wealth 3.99 times GDP. The general tax on
wages is 18.1%, and 30.5% with the payroll tax. Nobody borrows at any age.

**What each change does** (% unless noted; the last four columns are the change in what
people born in that year can spend over the rest of their lives):

| change | GDP, long run | capital | return, points | GDP, year 10 | GDP, year 30 | tax on wages | 1960 | 1980 | 2005 | 2040 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| none | 0 | 0 | 0 | 0 | 0 | 30.5 | 0 | 0 | 0 | 0 |
| capital tax 35% | −0.96 | −2.72 | +0.21 | −0.51 | −0.88 | 28.5 | −1.22 | −0.68 | +0.63 | +0.42 |
| capital tax 25% | +0.87 | +2.51 | −0.19 | +0.48 | +0.81 | 32.4 | +1.22 | +0.65 | −0.71 | −0.50 |
| benefits 35% | +1.06 | +3.06 | −0.23 | +0.62 | +1.00 | 29.2 | −3.74 | −0.77 | +0.76 | +0.99 |
| benefits 45% | −1.04 | −2.94 | +0.23 | −0.60 | −0.98 | 31.7 | +3.72 | +0.72 | −0.80 | −1.04 |
| payroll tax 14.4% | 0 | 0 | 0 | 0 | 0 | 30.5 | 0 | 0 | 0 | 0 |

Today's model gives −2.07 for a capital tax of 35% and +1.87 for 25%, −0.92 and +0.92 for the
two benefit changes, and −1.45 and +0.99 for people born in 2040 under the two capital tax
changes, where the table has +0.42 and −0.50.

**Which correction changes the direction** (capital tax 25%, a new worker in the long run):

| version | GDP | new worker |
|---|--:|--:|
| today's rules, debt that nobody holds | +1.91 | +1.45 |
| the same, with the debt held by households | +1.72 | −1.52 |
| the same, with no debt at all | +1.55 | −0.66 |
| the version planned here | +0.87 | −0.50 |

**How far the answers depend on the assumptions.** I solved the long run again 15 times with
one assumption changed and the discount factor reset to the 3.0 (or to the target shown):

| assumption | GDP, capital tax 25% / 35% | new worker | GDP, benefits 35% / 45% | new worker |
|---|--:|--:|--:|--:|
| as planned | +0.87 / −0.96 | −0.50 / +0.41 | +1.06 / −1.04 | +1.00 / −1.05 |
| capital 2.5 times GDP | +1.26 / −1.40 | −0.73 / +0.59 | +0.94 / −0.92 | +1.53 / −1.55 |
| capital 3.5 times GDP | +0.56 / −0.61 | −0.29 / +0.24 | +1.12 / −1.10 | +0.53 / −0.59 |
| sigma 1.0 | +1.23 / −1.35 | −0.41 / +0.31 | +0.75 / −0.74 | +0.94 / −0.97 |
| sigma 2.0 | +0.55 / −0.62 | −0.57 / +0.48 | +1.34 / −1.31 | +1.06 / −1.12 |
| sigma 3.0 | 0.00 / −0.04 | −0.71 / +0.61 | +1.80 / −1.77 | +1.14 / −1.25 |
| population growth 0.2% | +0.87 / −0.96 | −0.55 / +0.46 | +1.13 / −1.11 | +1.18 / −1.23 |
| population growth 1.0% | +0.87 / −0.96 | −0.40 / +0.32 | +0.96 / −0.94 | +0.74 / −0.78 |
| wage growth 1.0% | +0.88 / −0.97 | −0.58 / +0.49 | +1.04 / −1.02 | +1.17 / −1.21 |
| wage growth 2.0% | +0.86 / −0.95 | −0.41 / +0.32 | +1.08 / −1.05 | +0.82 / −0.87 |
| no debt | +1.00 / −1.09 | −0.37 / +0.29 | +0.91 / −0.89 | +0.87 / −0.90 |
| debt 50% of GDP | +0.95 / −1.04 | −0.43 / +0.34 | +0.98 / −0.95 | +0.93 / −0.97 |
| debt 150% of GDP | +0.77 / −0.86 | −0.59 / +0.49 | +1.17 / −1.15 | +1.09 / −1.15 |
| capital tax from 15%, 5 points either way | +0.71 / −0.78 | −0.84 / +0.76 | +0.96 / −0.95 | +1.29 / −1.33 |
| capital tax from 20%, the same | +0.76 / −0.84 | −0.72 / +0.64 | +0.99 / −0.97 | +1.19 / −1.23 |
| capital tax from 36%, the same | +0.94 / −1.04 | −0.36 / +0.26 | +1.11 / −1.09 | +0.91 / −0.95 |

The direction for new workers holds in all sixteen. The size of the effect on GDP depends
most on sigma, and with sigma at 3 the capital tax hardly moves GDP at all. I tried 4 first
and found no discount factor in the range I searched, so I used 3 and a wider range.

**The page's whole range.** For 35 pairs of settings (capital tax 5% to 60%, benefits 0% to
80%) there is exactly one long run, nobody borrows, and GDP goes from +12.1% to −16.8%. The
general tax on wages falls below zero once, at −2.5% with the capital tax at 60% and no
benefits. Wages are still taxed at 9.9% there with the payroll tax.

**Not computed yet:** the bars by age along the path. I have no figure to expect for them.

## 5. A check from outside

[Auerbach, Kotlikoff and Skinner](https://www.nber.org/papers/w0819.pdf) (1981) replaced an
income tax with a tax on wages alone, which takes the tax off capital, in an early model of
this kind. Capital rises, people of about 18 and over at the time gain, and every later
generation loses (pp. 26 to 28). That is the direction in §4, and the opposite of what the
page says today.

## 6. What must not move

* No proposal's score, no comparison with a published figure and no accuracy average. The
  export may change only in the errata, and in the parameter list if a note there describes
  this model.
* The capital share, the depreciation rate and the 3.0 that the corporate tax channel reads.
* The classroom's simpler two-parameter model (`simple.py`).

## 7. What stays a limit, and the page will say so

* Capital and government debt pay one return. The model's government pays 6.6% of GDP in
  interest, where CBO has 3.3% in 2026 and 4.6% in 2036.
* Hours of work are fixed, so a tax on wages has no effect on how much people work.
* Everyone lives to 75, nobody leaves a bequest, and each generation has one kind of
  household, so it says nothing about rich and poor within a generation.
* All savings stay in the country and nothing comes from abroad.

## 8. What would make me stop

* The finished code differs from §4 by more than 0.02 points and I cannot say why.
* Output and its uses differ by more than one millionth of GDP in any year.
* Any setting the page offers has no solution.
* Anything in §6 moves.

## 9. Outturn

*Written 2026-12-26, in this lane's last commit.*

### 9.1 Against the predictions

| | predicted | result |
|---|---|---|
| where the model starts | §4 | every figure as printed there |
| the five changes | §4's first table | the largest difference from the prototype is 0.005 points |
| the sixteen variations | §4's last table | all 128 figures, to two decimals |
| one long run for every setting | 35 pairs tried | all 951 changes the page offers, each with a path that settles |
| GDP over the page's range | +12.1% to −16.8% | +12.09% to −16.83% |
| lowest general tax on wages | −2.5% | −2.5% |
| output and its uses | equal to one millionth of GDP | equal to three billionths, in every year of 243 paths |

* **This is no evidence that the model is right.** The prototype was written from the same rules
  (§4), so the table shows that the finished code follows them.
* **What must not move did not.** In the export every score, every comparison and every average
  is what it was. The capital share, the depreciation rate and the 3.0 are the same, and
  `simple.py` was not touched.

### 9.2 Where the plan is wrong or incomplete

* **A second group was shown the wrong direction.** §1 names later generations and the tax on
  capital. Running both versions for every change of one rate in steps of five points showed
  another: a change in Social Security benefits had the wrong direction for people born from
  1978 to about 1991, who are 35 to 48 now. For the tax on capital the wrong direction starts
  with people born in 2014 for a rate of 25% and in 2011 for 35%. The correction notice names
  both groups.
* **The size was wrong for benefits too.** For people born in 2040, §4 compares the old and the
  new figures for the tax on capital only. With benefits at 35% of the average wage, the old
  version had them gaining 3.26%, and they gain 0.99%.
* **The economy and later generations can go opposite ways.** They do in 189 of the 951
  settings, and in all 55 that change only the tax on capital. The tax on wages is the reason
  every time. The plan had the page show that tax. The page now also says in words when the two
  go opposite ways, and why.
* **A lower bill can come with a loss.** I had no figure to expect for the bars by age. With
  benefits at 35% of the average wage, people of 35 to 45 pay less over the rest of their lives
  and still lose. The old note and the glossary called every lower bill a gain, so both were
  rewritten.
* **§5 misreads an age.** Auerbach, Kotlikoff and Skinner count ages from the start of adult
  life (footnote 16), so their "about 18" is about 38. In their experiment people of about 38
  and over gain. Here, with a rate of 25%, people of 34 and over do. What §5 says about later
  generations stands.
* **Twelve more variations, run after the plan.** They change depreciation, the capital share,
  government purchases, the curve of earnings and the ages of work and life. New workers lose
  from a lower tax on capital in all 28, and gain from a higher one.

### 9.3 What I built that the plan does not spell out

* **The limits on the page** also say that no change is paid for by borrowing.
* **The older Streamlit app.** Its tab for this model stopped with an error at its last table on
  every run. It works now.
* **The pilot in the style of the Penn Wharton model**, which no page shows. It multiplied the
  model's own units by GDP, so its revenue feedback was about 60 times too large, and it gave the
  return on capital as a federal funds rate. Both are corrected.
* **Settings without a solution.** The library says so with an error of its own, for example when
  government purchases are 60% of GDP. Nothing the page offers gets there.
* **A classroom exercise** sent students to this model to score the removal of the Social
  Security cap, which it cannot do. It now asks for a change in benefits, and for what the model
  would need.
* **The export changed in three places that §6 does not name:** the glossary's line on lifetime
  net taxes, that exercise, and the gap note on a private insulin cap, which the merge of #418
  approved.

### 9.4 Left for later

* **A payroll control that does something.** The money would have to go somewhere, to pay down
  debt or to buy more. That is the owner's choice.
* **A lower return on government debt than on capital.** It would bring the interest bill down to
  CBO's, and it needs a second kind of saving.
* **Three assumptions that have figures beside them:** the tax on capital income, the growth of
  the population and the curve of earnings. Moving them to those figures changes sizes. §4 shows
  by how much for the first two.
