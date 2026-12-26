# Lane REVIEW-dynamic-borrowing-term: less borrowing should make a loss smaller

*Pre-registered 2026-12-26 against `claude/generational-starting-point` @ `d6c86fee` (PR #419), in
this lane's first commit, before any file of the engine, its tests or the pages was edited. The
outturn is appended at the end, in the last commit.*

## 1. What is wrong today

The view with economic feedback asks what a proposal does to output and books the tax on it.
Government borrowing has a term of its own there (`FRBUSAdapterLite.run`). Each $1 trillion of
deficits that a proposal has added so far takes 15% off the demand effect, because borrowing
raises interest rates and pushes out private spending:

```
output = demand effect × (1 − 0.15 × D / 1000)     D: deficits added so far, $ billions
```

For a tax cut that is the right direction. Output rises, and borrowing takes some of the rise
away. For a tax increase `D` is negative, so the bracket is above 1 and multiplies a loss.
The term makes the loss of output larger, when less borrowing should make it smaller. The same
page shows interest rates falling.

Of the 61 proposals, 38 lower the deficit, and it happens on every one of them. The fault was
found in September 2026 (`planning/lanes/HSC_h8_tariff_feedback.md`, finding 7) and carried as
item 62 of `planning/MODELING_IMPROVEMENT.md`. METHODOLOGY has said so since pull request 417.

A second fault sits in the same line. Above $6.67 trillion of added deficits the bracket is
negative, so the boost from a very large tax cut turns into a loss. The five-point cut in every
bracket reaches that in 2035.

## 2. What I will build

```
share  = 0.15 × D / 1000, held between −1 and 1
output = demand effect − |demand effect| × share
```

and then the fade, as today. Four things follow, and each gets a test:

* More borrowing always lowers output and less borrowing always raises it, whichever way the rest
  of the effect goes.
* A proposal and its exact opposite give exactly opposite results. Today the end of the Social
  Security cap loses $177.4B of revenue to lower output, and the same change the other way round
  gains $144.4B.
* The term takes away, or gives back, at most the whole demand effect. It is a share of that
  effect, so it can't turn a boost into a loss or a loss into a boost.
* A proposal that raises the deficit by less than $6.67 trillion keeps every figure it has.

The size, 15% for each $1 trillion, stays. It is an assumption with no source, and every text goes
on saying so. The conventional score, interest on the debt, interest rates and the corporate
capital channel don't read this term.

## 3. Why this direction

* [CBO on the 2023 spending caps](https://www.cbo.gov/system/files/2023-07/59173-caps.pdf): private
  investment rises by 33 cents for each dollar the deficit falls. Output is 0.5% lower in 2024,
  back above the earlier forecast from 2028, and 0.1% to 0.2% higher in 2033.
* [CBO Working Paper 2014-02](https://www.cbo.gov/publication/45140): each dollar of added deficit
  lowers private investment by 15 to 50 cents, with 33 in the middle.
* [CBO's 2025 long-term scenarios](https://www.cbo.gov/publication/61429) use the same 33 cents.
* Penn Wharton's estimate of a 28% corporate rate has output rising in the end because less debt
  brings private capital back (`planning/memos/SUPPLY_published_comparison_2026-11-26.md`).

## 4. Considered, and left for later

* **Taking the term out.** The 15% has no source, and FRB/US, which the multipliers are set to
  resemble, has [no such channel of its own](https://budgetlab.yale.edu/research/dynamic-scoring-using-frbus-macroeconomic-model).
  But the effect it stands for is real, and without it borrowing would cost nothing here except
  interest. The full 2017-law extension would go from $229.1B of feedback to $287.0B.
* **A sourced effect through the capital stock.** CBO's 33 cents a dollar could run through the
  same capital arithmetic as the corporate channel (`fiscal_model/supply_channel.py`). As a rough
  guess, not a calculation, that would be worth about −$135B of feedback for the full 2017-law
  extension and about +$70B for ending the Social Security cap, against −$57.9B and +$16.5B for
  the corrected term. The view has no response of work to taxes either, and adding only the
  effect of borrowing would tilt it. The two belong in one lane, checked against published
  dynamic scores.
* **The other fixed numbers of the view**: output of $28 trillion in every year, 4% interest and
  25 cents of revenue per dollar of output. They are lane B6 of `planning/PRIORITY5_AND_CHARTS.md`.

A share of the demand effect is a rough way to write the effect of borrowing. When the demand
effect is zero the term is zero too, however much is borrowed. That stays until the sourced
channel replaces it.

## 5. Already computed before this plan

I ran the rule in §2 on all 61 proposals and on the tariff module before writing this, so these
are the figures I expect from the finished code. Agreement shows that the code does what §2 says,
and nothing about whether the view is right.

Ten-year figures for FY2026–2035 in $ billions, minus lowers the deficit. "Feedback" is the
revenue from higher or lower output. The table has the 21 proposals whose total moves by $1
billion or more:

| proposal | score | feedback without the term | feedback today | feedback corrected | total with feedback today | corrected |
|---|--:|--:|--:|--:|--:|--:|
| Eliminate SS Cap | −2,023.2 | −160.9 | −177.4 | −144.4 | −2,257.7 | −2,290.6 |
| Carbon Tax $50/ton | −1,714.8 | −162.8 | −177.7 | −147.9 | −1,914.3 | −1,944.1 |
| Reciprocal Tariffs | −1,655.3 | −157.2 | −171.1 | −143.3 | −1,848.5 | −1,876.2 |
| SS Donut Hole $250K | −1,794.7 | −130.0 | −141.3 | −118.7 | −2,001.4 | −2,024.1 |
| Trump Universal 10% Tariff | −1,381.0 | −131.1 | −140.8 | −121.5 | −1,544.0 | −1,563.3 |
| Carbon Tax $25/ton | −1,066.8 | −101.3 | −107.1 | −95.5 | −1,194.4 | −1,205.9 |
| Top Rate to 45% | −979.7 | −82.7 | −86.7 | −78.6 | −1,095.6 | −1,103.7 |
| Raise the Corporate Rate to 28% | −899.6 | −234.0 | −237.2 | −230.7 | −845.9 | −852.5 |
| Repeal IRA Clean Energy Credits | −783.0 | −74.3 | −77.4 | −71.2 | −877.8 | −884.0 |
| Repeal ACA Premium Credits | −840.8 | −74.8 | −77.9 | −71.8 | −937.0 | −943.1 |
| Progressive Millionaire Tax | −820.4 | −69.2 | −72.1 | −66.4 | −918.0 | −923.7 |
| SS Cap to 90% | −835.8 | −66.5 | −69.3 | −63.7 | −936.6 | −942.2 |
| International Reference Pricing | −577.3 | −65.0 | −67.2 | −62.8 | −648.5 | −652.9 |
| 25% Auto Tariff | −576.6 | −54.7 | −56.4 | −53.1 | −647.0 | −650.3 |
| High-Earner Medicare Surcharge 2pp | −505.6 | −42.7 | −43.8 | −41.6 | −566.5 | −568.6 |
| 3-Point Surtax on Income Above $2M | −435.8 | −37.4 | −38.2 | −36.6 | −488.5 | −490.1 |
| Top Rate to 39.6% (Biden FY2025) | −418.1 | −35.3 | −36.0 | −34.5 | −468.6 | −470.0 |
| Biden International Package | −353.7 | −33.6 | −34.2 | −32.9 | −397.3 | −398.6 |
| Lower the Estate Exemption to $3.5M | −431.7 | −25.3 | −25.9 | −24.8 | −485.6 | −486.8 |
| Trump 60% China Tariff | −333.8 | −31.7 | −32.3 | −31.1 | −375.0 | −376.1 |
| Tax Gains at Death | −368.0 | −29.0 | −29.6 | −28.5 | −411.9 | −413.0 |

The other 17 that lower the deficit move by less than $1 billion. Of the 23 that raise it, only
the five-point cut in every bracket moves, by $0.3 billion, because it reaches the ceiling:
feedback $380.1B to $380.5B.

**The tariff module's own drag on output** uses the same engine. It is reported beside a tariff's
score in the older app and never added to it. Ten years, as a share of the conventional score:

| tariff | today | corrected |
|---|--:|--:|
| universal 10% | $223.5B, 16.2% | $178.1B, 12.9% |
| reciprocal | $327.4B, 19.8% | $237.7B, 14.4% |
| 25% on cars | $98.8B, 17.1% | $88.9B, 15.4% |
| 25% on steel and aluminum | $35.0B, 16.3% | $33.7B, 15.7% |
| 60% on China | $68.2B, 20.4% | $63.3B, 19.0% |

**Two figures move away from a published one.** For the universal tariff, Tax Foundation's own
drag is 20.7% of its score. For a 28% corporate rate it is 28.6%, where the site goes from 26.4%
to 25.6%. Neither had a part in choosing the rule, and neither is a test: both come from a model
with effects on work and investment that this view doesn't have.

## 6. What must not move

* every conventional score, all 118 comparisons, the averages and the limits that GitHub checks;
* interest on the debt and interest rates, on every page;
* every figure of 22 of the 23 proposals that raise the deficit;
* every classroom answer: the exercises use a rise in spending and the 2017-law extension.

## 7. What changes for readers

* output, jobs, the feedback and the total with feedback on the 38 pages, year by year too, and
  the same view on Tailor, in Ask and from the API;
* the Methods page's module and glossary entry, METHODOLOGY's section and its warning, the
  settings list, Ask's two notes, the older app's texts and the engine's own comments;
* a limitation stored with the universal tariff's comparison. It quotes the module's drag as 16.3%
  and compares the total after retaliation with a band of 40% to 50%. It gets today's figures;
* a correction notice (ERR-2026-028) and an entry in the changelog.

## 8. Outturn

*Written 2026-12-26, in this lane's last commit.*

### 8.1 Against the predictions

| | predicted | result |
|---|---|---|
| the 21 proposals in §5's table | scores, feedback and totals | every figure as printed |
| the other 17 that lower the deficit | less than $1 billion each | $0.8 billion at most |
| the five-point cut in every bracket | feedback $380.1B to $380.5B | $380.14B to $380.46B |
| the tariff module's own drag | five figures and five shares | all ten as printed |

* **This is no evidence that the view is right.** The figures in §5 came from the same rule, so the
  table shows that the finished code follows it.
* **What must not move did not** (§6). In the export the only figures that moved are output, jobs,
  unemployment, the feedback and the total with feedback, on 39 of the 61 pages. Every
  conventional figure, the interest on the debt, the 118 comparisons and the averages are what
  they were.

### 8.2 Where the plan is wrong or incomplete

* **One figure in §4 is rounded wrongly.** The feedback of the full 2017-law extension is
  $229.049B, so it prints as $229.0B. The plan has $229.1B, and the documents have the right one.
* **The tariff module counts too much deficit reduction.** It hands the engine its whole price
  effect as receipts, $211.5B a year for the universal tariff, while the tariff brings in $138.0B
  a year. The borrowing term reads the larger figure and now gives back too much. With the net
  receipts in that term the drag would be $186.0B for the universal tariff where the module has
  $178.1B, and $257.6B for the reciprocal tariffs where it has $237.7B. The other three are at
  most 2.3% apart. A comment in the module says so. No page of the website reads that figure,
  because its view starts from the net deficit.
* **Output can rise for a proposal that lowers the deficit.** §1 speaks only of losses. Two of the
  three proposals on IRS money spend first and collect later, so the ten years together show a
  gain. Only their later years move, when output is lower, and the gain grows by about $0.01B.

### 8.3 What I built that the plan does not spell out

* **Four tests of the rule.** Three of them use 200 random paths of spending and receipts, small
  and very large, and fail on the engine as it was before this lane. The fourth covers the part
  that did not move and passes on both.
* **The Changes page** lists a proposal when its total with feedback moves by more than 0.5%. That
  is 14 of the 39, and each has its reason. International Reference Pricing moved twice on the
  same day (#418 and here), so its line gives both reasons.
* **The parameter's printed value** named added deficits only. It now reads "15% per $1T of
  deficits added or avoided".
* **Three wrong texts in the tariff module.** The universal tariff's comparison note had the share
  of gross duty that a tariff keeps at 0.7125, and it has been 0.718 since lane R8. The class
  description had the cost of retaliation inside the score. A comment had the universal tariff's
  net receipts at $125.9B a year.

### 8.4 Left for later

* The last two points of §4: a sourced effect of borrowing on private capital, together with an
  effect of taxes on work, and the fixed numbers of lane B6.
* The net receipts in the tariff module's borrowing term, for the lane on the tariffs in force.
