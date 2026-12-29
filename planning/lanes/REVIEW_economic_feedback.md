# The view with economic feedback, from CBO's published estimates

*Registered on December 28, 2026, before any of it was run. Branch `claude/economic-feedback`, on top of
`claude/pay-above-maximum` (pull request 459).*

This is the second item on the [roadmap](../ROADMAP.md). The first one, the carbon tax, waits for data.

## 1. What is wrong

Every proposal page has a second figure beside its score, the total with economic feedback. It comes from
`FRBUSAdapterLite` in `fiscal_model/models/macro_adapter_frbus.py`. Its label is "FRB/US-Lite (Federal
Reserve calibrated)". I found no source for that claim, and these are its faults.

1. **Three of its numbers have no source.** Every extra dollar of output returns 25 cents in tax. Added
   debt costs 4% a year. The economy is $28 trillion in every year, and CBO has it at $31.9 trillion in
   2026 and $45.0 trillion in 2035.
2. **A dollar is a dollar.** A dollar of tax cut adds 70 cents to output whether it goes to a family in
   the lowest third or to a company, and a benefit, a drug price and a tariff are treated like a tax.
3. **Nobody works more or less.** Taxes on pay do not change work. That is the effect that estimates of
   tax laws spend most of their words on.
4. **Higher interest rates cost nothing.** The page shows that added borrowing raises interest rates. It
   leaves out what that costs on the debt that is there anyway. In CBO's estimate for the 2025 law as the
   House passed it, that is $441 billion, more than three times what the larger economy returned in
   revenue ($124 billion).
5. **Borrowing lowers output by a typed share.** Each $1 trillion of added deficits takes 15% off the
   demand effect. The lane that corrected the direction of that term said it is an assumption and belongs
   in one lane with the response of work ([plan](REVIEW_dynamic_borrowing_term.md), section 4).
6. **The interest has no interest on it**, and a year's own deficit pays a full year's interest.

## 2. Method

The new calculation takes the yearly score and works through five steps. Each number is one that CBO
printed, or is worked out from CBO's own data as described. It runs in quarters, ten fiscal years long,
with ten more years ahead for the long-term interest rate.

**Step 1, demand.** The dollars of the score that people, companies or governments spend add to output for
two years, and then stop doing so as the Federal Reserve and prices adjust.

| Input | Value | Source |
|---|---|---|
| Output from a dollar of demand, by quarter | 0.97, 0.23, 0.03, −0.08, −0.18, −0.17, −0.15, −0.15 | [CBO working paper 2026-01](https://www.cbo.gov/system/files/2026-02/61257-KeyMethods.pdf), table 1, p. 7 |
| Weight of demand in years 1 to 5, then none | 1, 1, 0.75, 0.50, 0.25 | same, p. 8 |
| Share spent: purchases by the government | 1.00 | same, pp. 6 and 12 |
| Share spent: a dollar to the lowest, middle and top third of households by income | 0.85, 0.40, 0.29 | same, p. 9 |
| Share spent: a broad change whose spread is not known | 0.42, the middle of 0.32 to 0.51 for all tax changes and transfers of the 2025 law | same, p. 12 |
| Share spent: help with health premiums | 0.87 | same, p. 13 |
| Share spent: payments to health providers that no service depends on | 0.30 | same, p. 13 |
| Share spent: grants, subsidies and benefits | 0.70 | [CBO on the 2023 spending caps](https://www.cbo.gov/system/files/2023-07/59173-caps.pdf), p. 9 |

**Step 2, work.** Hours respond to what a worker keeps of one more dollar of pay, and to income after tax.
CBO's responses are by tenth of earners ([CBO, October 2012](https://www.cbo.gov/sites/default/files/cbofiles/attachments/10-25-2012-Labor_Supply_and_Fiscal_Policy.pdf),
table 1, p. 4): 0.31 in the lowest tenth, 0.28 in the second, 0.27 in the third and fourth, 0.25 in the fifth
and sixth, 0.22 in the four highest, 0.32 for second earners, and −0.05 for income. They arrive in three
yearly steps of a third each (working paper 2026-01, p. 16). Output changes by 0.6 of the change in hours
(same, p. 15).

**Step 3, interest rates.** Three effects, all from working paper 2026-01, pp. 26 to 30.

* The normal short-term rate rises by 1.5 basis points for each point of GDP that is added to the debt.
* The Federal Reserve moves the federal funds rate a fifth of the way each quarter toward that normal
  rate, less one point for each point of unemployment. A 3-month bill moves by 0.935 of it.
* The 10-year rate is the average of the bill rate over the next 40 quarters, plus half a basis point for
  each point of GDP that is added to the debt.

A larger or smaller workforce moves rates too, by 6.4 basis points for each 1% of hours. That comes from
[CBO's rules of thumb](https://cbo.gov/system/files/2026-04/62257-Rules-of-Thumb.pdf) of April 2026: a labor
force that is about 1.1% smaller by 2036 lowers most Treasury rates by about 7 basis points. The working
paper prints a coefficient for the same effect (1.59 on the growth of hours), but not the number of years it
is averaged over, so it can't be used.

Unemployment falls by 0.66 point for each 1% that demand adds to output. That is the slope between the two
gaps in CBO's [automatic stabilizers](https://github.com/US-CBO/cbo-data) from 1965 to 2019. In CBO's
projections for 2024 to 2034 it is 0.53. The longer record is the one I use.

**Step 4, capital.** A 10-year rate that is one point higher lowers private investment by 4.6% (working
paper 2026-01, p. 30). The capital stock closes a part of the gap each year, which is wear plus growth, the
same speed as in `supply_channel.py`. Output changes by 0.4 of the change in capital (p. 15). This replaces
the typed 15%. The effect of corporate taxes and of write-offs for equipment on capital, which that module
works out, stays as it is and is added.

**Step 5, the budget.**

* *Revenue feedback:* 17.5 cents for each dollar of output, on CBO's GDP of the year. CBO's rules of thumb
  give 16.6 cents for a smaller labor force and 18.3 cents for slower productivity: revenue plus the
  benefits that move with it, in 2036, over the GDP lost in 2036.
* *Interest on the debt that is there anyway*, a new line: the change in rates (the average of the bill and
  the 10-year rate) times the debt CBO projects times the share of it that has been refinanced since. The
  share comes from the same document, which prints what a rise of 0.1 point in all Treasury rates costs in
  every year from 2026 to 2036: 6, 13, 19, 23, 27, 31, 35, 39, 42, 45 and 49 billion dollars.
* *Interest on the added debt:* 3.8% of the added debt at the start of a year and of half the change during
  the year, with interest on the interest. It is the rate behind CBO's own four scenarios of discretionary
  spending in its budget file of February 2026 (3.78% to 3.96% in every year). The added debt includes the
  feedback and both kinds of interest.

> total with economic feedback = score − revenue feedback + interest on existing debt + interest on added debt

*Jobs:* the change in unemployment times CBO's labor force, plus three quarters of the change in hours,
because about 75% of added hours come from a larger labor force (working paper 2026-01, p. 15).

**Two dates.** A proposal starts in January of the first fiscal year in which it moves money, so that year's
amount falls in its last three quarters. Its five years of demand count from there.

## 3. Whose money, whose work

**From the households file.** Where the calculator can work out every household's tax under a proposal, the
share spent comes from the third of households in which the taxes change, and the change in work from each
group of earners. Both laws are run on wages as they are and on wages 1% higher. What an earner keeps of
another dollar is what is left after federal income tax and both halves of the payroll tax, over a dollar plus
the employer's half. State taxes and benefits that shrink with income are left out, which makes the response a
little too small. This covers 18 proposals: changes of the income tax rates, surtaxes, child credits, the
credit for workers without children, SALT, S. 4083, S. 4042, and the 2017 law's rates. The file is run for the
first year in which a proposal is in force, the year of its "Who pays" table.

**Payroll taxes** work the same way, person by person: the three proposals on the Social Security maximum and
the one on its rate, which is worked out for every year because the rate rises in steps. Covering state and
local workers changes nobody's last dollar here.

**Everything else** gets a share from the table and no change in work, and its page says so:

| Share spent | Proposals |
|---|---|
| 0.29, top third | companies, buybacks, estates, gains at death, the investment income tax, the three minimum tax pages, the limit on gifts, the four pages on foreign income, IRS enforcement |
| 0.40, middle third | the four deductions of the 2025 law (tips, overtime, older people, car loans) |
| 0.42, broad | the limit on employer health benefits, the carbon tax, covering state and local workers |
| 0.70, benefits and subsidies | Social Security benefits, clean energy and vehicle credits |
| 0.87, premiums | the two premium credit pages |
| 0.30, providers | the four drug price pages |
| 1.00, purchases | the money for IRS staff, and a spending change typed into the older app |

**The two pages on extending the whole 2017 law** are archived. They use what CBO found for that law: hours are
0.45% lower if it expires ([CBO, December 2024](https://cbo.gov/system/files/2024-12/60986-Expiring-Provisions-2017-Tax-Act.pdf)),
and the broad share of 0.42.

**Tariffs.** CBO has published what tariffs do to output and through it to the budget, so the ten tariff
pages use that and nothing of steps 1 to 4. For the tariffs in force in May 2025, which raise $2.5 trillion
from 2025 to 2035, output is 0.6% lower in 2035 and the economy adds about $300 billion to deficits, changes in
interest rates included ([CBO, June 2025](https://www.cbo.gov/system/files/2025-06/61389-Tariff-Effects.pdf),
pp. 1 to 5). The loss grows evenly over the eleven years. A page gets it in proportion to its yearly amount, and
the budget effect in proportion to the loss of output. CBO's number has the interest on existing debt in it, so
that line is zero on these pages and the text says where it went.

## 4. What stays

The score itself, every comparison with a published score, the corporate and equipment capital channel, "Who
pays", the generational model, and the older library path (`EconomicModel`), which is the next item on the
roadmap. The older app's second setting, the simple multiplier, keeps its multiplier and takes the two sourced
budget numbers.

## 5. What this leaves out

* Inflation. A stronger economy raises prices a little, and that moves taxes, benefits and interest.
* Saving. Lower taxes on saving raise it, and CBO prints no size for that.
* Work under proposals that the households file can't run, health coverage and Social Security benefits among
  them.
* Productivity, except for tariffs.
* The response of high earners in the score itself is a response of taxable income, and part of that is work.
  Where a page counts work as well, a small part is counted twice.

## 6. What I had seen before writing this

All the estimates in section 8. I had also made rough sums by hand for the 2025 law, and they shaped the ranges
below. So these checks are not blind, and I will not call them tests. No input was chosen to reach one of them.
Where CBO gives more than one number, this is what I took and why.

* *Feedback for a dollar of output.* CBO's estimates of single laws imply about 7 cents (the 2025 law), 16
  cents (the first three years of the spending caps), 21 cents (tariffs, with interest) and 29 cents (the 2017
  law). Its automatic stabilizers have 42 cents for output that demand moves. The rules of thumb are the only
  place where CBO isolates the effect, and they sit in the middle.
* *Unemployment* and *the effect of hours on rates*: section 2, step 3.

## 7. What I expect

Total with economic feedback over score, for each page. Today most pages stand at 1.10 to 1.15, and the
corporate ones at 0.95 to 1.01. I set the ranges by hand, from the interest each page has today and the rough
sums mentioned above.

| Pages | Expected |
|---|--:|
| Taxes on high incomes: `top-rate-39-6`, `top-rate-45`, `millionaire-surtax-5pp`, `ultra-millionaire-surtax-3pp`, `medicare-surcharge-2pp`, `millionaires-surtax-act`, `working-americans-surtax` | 1.08 to 1.28 |
| Broad cuts of the income tax: `middle-class-rate-cut-2pp`, `across-the-board-rate-cut-5pp`, `working-americans-tax-cut`, `keep-your-pay-act`, `tcja-rates-only` | 1.08 to 1.30 |
| `salt-cap-repeal` | 1.12 to 1.30 |
| `salt-cap-40k-permanent` | 1.05 to 1.25 |
| Credits for families and low pay: `ctc-extension`, `ctc-expansion-2021`, `american-family-act-child-credit`, `eitc-childless-expansion` | 1.15 to 1.38 |
| The Social Security maximum: `ss-cap-eliminate`, `ss-donut-250k`, `ss-cap-90pct` | 1.00 to 1.22 |
| `ss-payroll-rate-13-4` | 1.00 to 1.25 |
| The corporate rate: `corporate-28pct`, `corporate-15pct` | 1.00 to 1.20 |
| `bonus-depreciation-repeal`, whose money comes early | 1.05 to 1.30 |
| The ten tariff pages | 1.02 to 1.18 |
| The whole 2017 law: `tcja-full-extension`, `tcja-extension-no-salt-cap` | 1.10 to 1.30 |
| Money that starts late or grows fast: tips, overtime, older people, car loans, `irs-enforcement-double`, `irs-enforcement-high-income`, `drug-negotiation-expand`, `drug-reform-comprehensive`, `ss-chained-cpi-cola`, `ss-retirement-age-68`, `ss-cover-state-local`, `cap-employer-health-exclusion` | 1.05 to 1.27 |
| Money that comes early: `irs-enforcement-ira`, `drug-reference-pricing` | 1.18 to 1.38 |
| Every other page | 1.15 to 1.32 |

In dollars, for four pages: ending the Social Security maximum about −2,300 (−2,269 today), the 39.6% rate about
−620 (−578), a 28% corporate rate about −1,010 (−853), the whole 2017 law about 4,740 (4,441). Output in 2035
falls by more than today on the pages that tax pay (ending the maximum: by 0.4% to 0.9%, 0.2% today).

No score and no comparison with a published score may move. If one does, something else is broken.

## 8. Beside CBO's own estimates

The calculation takes yearly amounts, so it can be run on the laws CBO has estimated, with CBO's scores and
CBO's change in work as inputs. That leaves demand, interest rates, capital and the budget steps to compare.

| CBO's estimate | What goes in | CBO found | I expect |
|---|---|---|---|
| **The 2025 law as the House passed it**, 2025 to 2034 ([June 2025](https://www.cbo.gov/system/files/2025-06/hr0001-dynamic-estimate.pdf)) | primary deficits of $1,756B to 2029 and $660B after, spread evenly from 2026; hours up 0.9% in 2026 and 0.6% later; share spent 0.42; CBO's January 2025 projection | the economy returns $85B; interest on existing debt $441B; together $356B more | returns $150B to $320B; interest $300B to $450B; together $50B to $250B more |
| **The 2017 law**, 2018 to 2028 ([April 2018](https://www.cbo.gov/sites/default/files/115th-congress-2017-2018/reports/53651-outlook-appendixb.pdf), tables B-2 and B-3) | CBO's yearly primary deficits, $1,843B in all; its yearly change in potential output in place of steps 2 and 4; its hours for the rates; share spent 0.31, since almost all of it went to the top third and to companies (an assumption); its projection of April 2018 | the economy returns $571B; interest costs $110B more, what the smaller deficit saves included | returns $300B to $430B; interest $40B to $200B more |
| **The 2023 spending caps**, 2024 to 2033 ([July 2023](https://www.cbo.gov/system/files/2023-07/59173-caps.pdf), tables 1 and 2) | CBO's yearly primary deficits, $3,194B less in all; share spent 0.95 (defense and most other programs 1.00, transfers 0.70); its projection of May 2023 | output 0.5% lower in 2024 and 0.2% higher in 2033; primary deficits $13B worse; interest $255B lower | output 0.4% to 0.6% lower in 2024 and 0.0% to 0.3% higher in 2033; $30B to $120B worse; interest $160B to $330B lower |

CBO's worked example of the response of work (October 2012, p. 5), two points on all income at a marginal rate of
30% and an average rate of 20%, comes to −0.57% of hours. The formula has to give that. The page on the 2017 law's
rates alone should give 0.2% to 0.6% of hours, beside CBO's 0.45% for the whole law.

These three go on the Methods page as they come out. They are never averaged with the comparisons of scores.

## 9. What changes on the site

* A fourth line in the arithmetic of every page, and in the API, the export, Tailor, Ask and the classroom lab.
* The label. No page says "Federal Reserve calibrated" any more.
* What each page assumes, in two sentences: the share of the money that is spent, and how much people work.
* The chapter on dynamic scoring in METHODOLOGY, the Methods section, the glossary, the Parameters page, Ask's note
  on multipliers, the README, ARCHITECTURE, the older app's texts, the classroom exercise on multipliers.
* An entry in the errata, because the label and the missing interest were live.

## 10. When I would stop

If a check has the wrong sign, or if a page falls outside its range by more than half the range's width, I look
for an error first and write down what I find before anything goes to the site.

## 11. Corrections to this plan, December 28, 2026, before the first run

I opened the rules of thumb again to copy the page numbers.

* The labor force in CBO's example is 1.0% smaller in 2036 (table 1, p. 4). I had worked out 1.1% from the growth
  rate. The 10-year rate is 7 basis points lower. So 1% of hours moves rates by 7 basis points, and section 2 has
  6.4.
* The amounts for output are in table 1 on p. 4, those for the budget in table 2 on p. 7, and those for higher
  rates in table 3 on p. 9.

Nothing else changes, and the ranges stay.

## 12. The first run, December 28, 2026

The calculation ran on the three laws of section 8 before anything else was built on it. This is what came out.

| CBO's estimate | | CBO | Here | Expected in section 8 |
|---|---|--:|--:|---|
| The 2025 law, House version | the economy returns | $85B | $232B | $150B to $320B |
| | interest on existing debt | $441B | $448B | $300B to $450B |
| | together | +$356B | +$216B | +$50B to +$250B |
| The 2017 law | the economy returns | $571B | $365B | $300B to $430B |
| | interest | $110B | **$222B** | $40B to $200B |
| | together | −$461B | −$143B | |
| The 2023 spending caps | GDP in 2024 | −0.5% | −0.5% | −0.4% to −0.6% |
| | GDP in 2033 | +0.2% | +0.15% | 0.0% to +0.3% |
| | the economy returns | −$13B | −$52B | −$30B to −$120B |
| | interest | −$255B | **−$472B** | −$160B to −$330B |
| | together | −$242B | −$420B | |

Every sign is right. Two amounts of interest are outside their range, the second one by more than half of the
range's width, so I looked for an error, as section 10 says.

* **The equations.** I read pp. 26 to 31 of the working paper again beside the code: a fifth of the way each
  quarter, one point for each point of unemployment, 0.015 and 0.005 for the debt, 0.935 for the bill, 40 quarters
  with the current one. They agree.
* **The cost of a change in rates.** CBO prints a path of the 10-year rate for both laws. Put through step 5 it
  costs $259B for the 2017 law and saves $160B for the caps, before rounding is allowed for (rates are printed to a
  tenth of a point). So that step does not make the difference.
* **What investors know.** The paper takes the average of the bill rates that are expected over ten years. It does
  not say whether investors see later debt coming. I take it that they do. If they expected today's debt ratio to
  stay, the caps would save $388B and the 2017 law would cost $205B. That is closer and still far away, and it is
  not a reason to change the reading.

What is left is the path itself. In both of the older estimates CBO's 10-year rate is back at about zero after four
or five years, although debt goes on moving away from the projection: by 2031 the caps lower it by 8 points of
GDP, which is worth 0.15 point by the paper's own rule, and CBO's table says less than 0.05. Neither document gives
the reason. In the estimate for the 2025 law the rate stays up (0.14 point on average, 0.17 here).

So I found no error, and nothing in the method changes. The Methods page has to say that the calculation makes
interest about twice as large as CBO did for the two older laws.

For comparison, this is what the economy adds to the deficit in the three cases, without the interest on the law's
own cost, in CBO's estimates, in the engine that is live today, and here:

| | CBO | Live today | Here |
|---|--:|--:|--:|
| The 2025 law | +$356B | −$195B | +$216B |
| The 2017 law | −$461B | −$201B | −$143B |
| The 2023 caps | −$242B | +$343B | −$420B |

The engine that is live has the wrong sign in two of the three.

## 13. The second run: every page, December 28, 2026

The households' part and the calculation ran on all 73 pages, before any page or text was changed. 58 pages are
inside the ranges of section 7. These 15 are above them, none by more than half of its range's width:

| Page | Expected | Came out |
|---|--:|--:|
| `eitc-childless-expansion` | 1.15 to 1.38 | 1.45 |
| `ctc-expansion-2021` | 1.15 to 1.38 | 1.42 |
| `american-family-act-child-credit` | 1.15 to 1.38 | 1.381 |
| `working-americans-tax-cut` | 1.08 to 1.30 | 1.36 |
| `keep-your-pay-act` | 1.08 to 1.30 | 1.31 |
| `ira-clean-energy-repeal`, `ira-clean-energy-extend`, `ev-credit-repeal` | 1.15 to 1.32 | 1.36 |
| `aca-ptc-extend-enhanced`, `aca-ptc-repeal` | 1.15 to 1.32 | 1.35 |
| `carbon-tax-50`, `carbon-tax-25` | 1.15 to 1.32 | 1.34 |
| `estate-extend-tcja`, `pillar-two-adoption`, `international-package` | 1.15 to 1.32 | 1.33 |

Two things explain them, and neither is an error that I could find.

* Interest on existing debt comes to 9% to 15% of the score on these pages (7% for the credit for workers without
  children). My rough sums had put it lower.
* Four of the five household pages pay more to people who earn less. The credit shrinks as pay rises, or the
  family simply has more income, so hours fall by 0.06% to 0.26%. A smaller economy returns less, where I had
  counted on demand returning something.

**The four amounts in dollars.** Ending the Social Security maximum comes to −2,315 (about −2,300 expected), the
39.6% rate to −622 (−620), a 28% corporate rate to −1,026 (−1,010), and the whole 2017 law to 4,965 (4,740).
Ending the maximum lowers output in 2035 by 0.52% (0.4% to 0.9% expected).

**The 2017 law's rates move work by more than I expected**: 0.87% of hours beside 0.2% to 0.6%, outside by more
than half of the width. So I looked for an error.

* CBO's worked example comes out at −0.57%, as it has to. The responses weighted by pay average 0.24, CBO's own
  number.
* The rate on the last dollar of wages is 22.8% on the calculator's returns for 2026, and CBO has 21.8%.
* The rates alone lower it by 2.85 points. CBO's own series for the whole law moves by 2.0 to 2.2 points between
  2025 and 2026 in the projection that let it expire. The whole law contains parts that raise the rate, the limit
  on state and local taxes above all, and the page leaves those out.
* CBO's own marginal rates put through its own responses of 2012 give about 0.65% for the whole law. CBO printed
  0.45% in December 2024 and 0.8% for the first years in April 2018.

My range was too narrow for a page that has the cuts without the parts that pay for them. Nothing changes.

**The whole 2017 law beside CBO.** In December 2024 CBO wrote that the end of the law would lower primary deficits
by $3.3 trillion over 2025 to 2034, and that the economy's answer hardly changes that
([slides](https://cbo.gov/system/files/2024-12/60986-Expiring-Provisions-2017-Tax-Act.pdf), 5 and 17). Its chart of
the 10-year rate runs from −9 to +1 basis points (16). Here the economy's answer adds about $300B to the page on
keeping the law ($464B of interest on existing debt less $165B that the economy returns), and the 10-year rate is
0.19 point higher on average. That is the same difference as in section
12: this calculation makes interest dearer than CBO did in the estimates it published before 2025. The method for
the normal rate comes from the paper on CBO's 2025 estimate, and in that estimate the rate stays up as it does
here.

Nothing in the method changes, and the site says where the calculation differs from CBO.

## 14. A newer paper on work, December 28, 2026, before the third run

While writing the site's text I found a CBO paper that I had not opened:
[How CBO Estimated the Effects of the 2025 Reconciliation Act on the Labor Supply](https://www.cbo.gov/system/files/2026-06/62267-Labor-Supply.pdf)
(working paper 2026-06, June 18, 2026). It describes the step that section 2 calls work, as CBO takes it today.

*What it confirms.* The responses are the ones of October 2012 (its table 1, p. 19), with 0.32 for second earners
and −0.05 for income. The person of a couple who earns more is the main earner (p. 6). The answers of all taxpayers
are weighted by their pay, and the effect of a year is an average over three years (p. 7).

*What it defines otherwise.*

1. The marginal rate is the change in federal individual income tax from $1,000 more of labor income, and the
   average rate is that tax divided by total income (p. 6). Payroll taxes are in neither. I had taken them off what
   a worker keeps, which makes what is left smaller and every change of the income tax about a tenth larger in
   percent.
2. The change in percent is the change in the rate divided by one minus the rate before it (the example on p. 7).
   I had taken the difference of the logarithms, which is a little larger for a tax increase and a little smaller
   for a cut.

*What I change.* Both follow the paper now. What a worker keeps is one minus the income tax rate, and the change is
taken from the level before. CBO does not describe how it treats a payroll tax. It goes on the same base here, so
that a point of either tax counts the same, and the employer's part still lowers the pay itself.

*What I expect.* The change in hours gets 3% to 12% smaller on the 22 pages that have one from households. The
total with feedback moves by less than 1.5% on each of them, and nothing else moves. `tcja-rates-only` goes from
0.87% of hours to about 0.78%.

*A check that this step did not have.* CBO prints that the act lowers the average rate by about 2 points and the
marginal rate by 2.7 points in 2026 (p. 6), and that the tax provisions add 0.56% to labor supply on average from
2025 to 2034 (p. 7). Put through this step, CBO's two changes in rates should give that number within 0.05.

## 15. The third run, December 28, 2026

All 73 pages again, with the two definitions of section 14. The change in hours is smaller by 3% to 12% on 19 of the
22 pages. Three are outside: `ss-payroll-rate-13-4` (0.5% smaller, because a payroll tax takes the same points off
either base), `working-americans-tax-cut` (17% smaller) and `keep-your-pay-act` (14% larger). On the last two, more
hours for some and fewer for others nearly cancel, so a small change of each looks large in percent.
`tcja-rates-only` has 0.82% of hours. I had expected 0.78%, because I forgot that the second definition makes the
answer to a cut larger.

No total with feedback moves by more than 1.3%, and the other 51 pages do not move. The four amounts of section 7
are now −2,345 for ending the Social Security maximum (−2,315 before), −625 for the 39.6% rate (−622), and
unchanged for the 28% corporate rate and for the whole 2017 law.

**The check.** CBO's two changes in rates, put through this step from the calculator's own level of rates, give 0.75%
more hours in full and 0.60% on average from 2025 to 2034. CBO prints 0.56%.

*Ranges.* 59 pages are inside the ranges of section 7, because `american-family-act-child-credit` has come in at 1.378.
The other 14 are above them, none by more than half of its range's width.

*A correction to section 2.* CBO's interest on added debt, worked out from its budget file, lies between 3.72% and
3.87% from 2027 on, once the first years with less than $1 billion of interest are left out. Section 2 says 3.78% to
3.96%. The rate that the calculation uses, 3.8%, is the average and does not change.

## 16. Outcome, December 28, 2026

**What moved.** The total with economic feedback on all 73 pages. It is now 1.08 to 1.44 times the score, 1.24 on
the middle page. It was 0.95 to 1.21 times, and 1.13 on the middle page. No score moved, in any year, and none of
the 131 comparisons with published scores did.

**The ranges.** 59 of the 73 totals are inside them and 14 are above, as sections 13 and 15 say. Section 13 has the
two reasons that I found. What I had underestimated most is the interest on existing debt.

**Beside CBO.** What the economy adds to the deficit or takes off it, in billions over the years of CBO's estimate:

| CBO's estimate | CBO | Before | Now | Now, away from CBO |
|---|--:|--:|--:|--:|
| The 2025 law as the House passed it, 2025 to 2034 | +356 | −195 | +216 | 39% |
| The 2017 law, 2018 to 2028 | −461 | −201 | −143 | 69% |
| The spending caps of 2023, 2024 to 2033 | −242 | +343 | −420 | 74% |

For the 2017 law the older version was closer in dollars, 56% away. It returned $201B where CBO has $571B, and it
left out the interest that CBO counts, so two misses offset each other. The changes in output and interest rates
come out closer to CBO's than most of the dollar amounts do, and the site prints every line of the comparison.

**What I got wrong on the way.** The range for work on the page about the 2017 law's rates was too narrow (0.2% to
0.6%, and it is 0.82%). I found CBO's paper of June 2026 on work only after the second run, and it changed two
definitions. The interest CBO pays on added debt was misread by a tenth of a point in section 2, which changed no
number that is used.

**What the site says.** Each page has the four lines, and two sentences on what it takes for spending and for work.
Methods has the table above in full, says that no step was changed because of it, and calls the view a scenario
and not a score. Tax Foundation's own answer for the 28% corporate rate (29% of the revenue lost to a smaller
economy) and Penn Wharton's (a larger economy) stand beside the 13% here, so a reader sees how far apart three
methods are.

**What stays open.** These are in the roadmap or on the pages.

* Interest is about twice CBO's for the two older laws, and the revenue that comes back is 2.7 times CBO's for the
  2025 law. I found no reason for either.
* 38 pages count no change in work. CBO has published responses for some benefits, and nothing here uses them yet.
* What a worker keeps is worked out from the federal income tax alone. State taxes and the payroll tax that everybody
  pays already are left out, as in CBO's own measure.
* The tariff pages have no number for jobs or interest rates, because CBO printed none.
