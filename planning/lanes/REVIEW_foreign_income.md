# Lane REVIEW-foreign-income: score the foreign-income proposals against today's law

*Pre-registered 2026-12-23 against `claude/todays-law-households` @ `58831874`
(PR #404), in this lane's first commit, before any module, scenario, target or
page was edited. The outturn is appended at the end, in the last commit.*

## 1. What is wrong today

Every proposal page says its score is a change from CBO's February 2026
baseline. That baseline contains the July 2025 tax law (P.L. 119-21), which
rewrote how American companies are taxed on foreign income. The four proposals in
this group are still scored from the rules before it:

| proposal | the score today | what the figure starts from |
|---|--:|---|
| Biden GILTI reform (`gilti-reform`) | −$230.3B, 23.0 every year | a 10.5% rate on foreign profits, and two constants set to match a −$280B figure nobody published |
| Repeal FDII (`fdii-repeal`) | −$110.7B, 11.1 every year | what Treasury said the export deduction would cost before the law raised it |
| Pillar Two adoption (`pillar-two-adoption`) | −$61.2B, 6.1 every year | a pool of low-taxed profit from this repository, compared with the middle of a range from June 2023 |
| Biden international package (`international-package`) | −$353.7B, 35.4 every year | the first two plus a third part with no source |

The rules since January 2026, from
[CRS](https://www.everycrsreport.com/files/2025-07-21_IF13069_a181e99be0b1dcc72eb43c37258bad6e9762cdc8.html):

| | before | today |
|---|--:|--:|
| Tax rate on profits of foreign subsidiaries, before credits | 10.5% | 12.6% (40% of the income is deducted) |
| Share of foreign tax that can be credited against it | 80% | 90% |
| Return on tangible assets left out of the base | 10% | none |
| Tax rate on export income that qualifies for the deduction | 13.125% | 14% (33.34% is deducted) |

The old law would have raised the two rates in 2026, to 13.125% and 16.4%. The
July 2025 law replaced that step.

All four also take 15% off for a behavioral response, and that share has no
source.

**Disclosure.** Nothing here is a blind test. Before writing this I read every
published figure below, ran trial calculations of both scores, tried several
versions of each, and saw how each compared with its published figure. §2 says
why each version was chosen. §4.4 lists the versions I did not choose and what
they gave.

## 2. The mechanism, fixed here

A new module, `fiscal_model/foreign_income.py`, with its own small policy class.
`international.py` does not change, so the four older rows keep their scores.
Tailor and tracked bills do not use either module.

### 2.1 The starting point: what the two deductions cost

[JCT's tax expenditure report of 8 December 2026](https://www.jct.gov/publications/2026/jcx-56-26/)
(JCX-56-26, Table 1, p. 23) prices both deductions on CBO's February 2026
baseline and the law enacted by 30 September 2026. It holds behavior fixed.

| $B, fiscal years | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|--:|--:|--:|--:|--:|
| Deduction for foreign subsidiaries' profits | 33.5 | 32.5 | 33.1 | 33.6 | 34.1 |
| Deduction for export income | 23.3 | 24.2 | 24.5 | 24.9 | 25.2 |

After 2030 both grow with CBO's corporate income tax receipts from the same
baseline, 3.2% a year. [Treasury's report of 11 December 2026](https://home.treasury.gov/system/files/131/Tax-Expenditures-FY2028.pdf)
puts them at $355.1B and $372.3B over FY2027–2036, against $361.6B and $267.5B
here. The two agree on the first and are 39% apart on the second.

A tax expenditure is an input, as CBO's projected receipts were in the last lane.
It is not a score of the proposal: it leaves out the change in credits and what
companies do in response.

### 2.2 Foreign profits at the full corporate rate

*What the page scores.* It changes from the Biden proposal to the option CBO
published this month
([Option 52](https://www.cbo.gov/budget-options/62999)): end the 40% deduction, so
foreign profits face the full 21% rate, and credit all foreign tax instead of 90%.
The calculation stays worldwide, as today, so tax paid in one country can shelter
profit in another. Then the page, its list price and its check describe one
policy. The Biden budgets and the live bill
([H.R. 995](https://www.govinfo.gov/app/details/BILLS-119hr995ih),
[S. 409](https://www.govinfo.gov/app/details/BILLS-119s409is)) work country by
country. The page gives that figure in its text.

*The arithmetic.* Let `Y` be foreign profits and `T` the foreign tax on them. The
tax at a rate `r` with a share `c` of credits is `max(0, r·Y − c·T)`. The
proposal's effect, as a multiple of what the deduction costs, is

    [tax(21%, 100%) − tax(12.6%, 90%)] / [tax(21%, 90%) − tax(12.6%, 90%)]

The bottom line is the deduction by itself, which is what JCT prices. `Y` and `T`
come from the IRS's country-by-country reports for 2023, already in the
repository: $1,275.4B and $166.1B. Only their ratio matters. The multiple is
**0.845**, and country by country, with full credits, **1.222**.

A second route to the first figure: companies claimed $55.0B of credits against
this income in 2022, when the limit was 80%
([IRS data in a Penn Wharton table](https://budgetmodel.wharton.upenn.edu/p/2025-10-29-obbba-international-tax-reforms-updated-cost-estimates/)).
The last tenth of credits is then worth at most $6.9B a year, which gives 0.79.

*No behavioral response.* Today a company saves tax by booking profit abroad.
At the full rate it saves almost nothing, so profit that moves comes home to
about the same tax. Suppose 0.8% of the profit in low-tax countries moves for
each point of rate (the rate in §2.3). The score would be 2.1% higher if it comes
home as ordinary profit and 2.1% lower if it comes home as export income. I leave
it out.

### 2.3 Ending the export deduction

The effect is the deduction's cost less a response of **0.8 × 21% = 16.8%**. The
0.8 is the average response of reported profits to a point of tax across 27
studies ([Heckemeyer and Overesch, 2017](https://ideas.repec.org/a/wly/canjec/v50y2017i4p965-994.html)),
and the corporate module already uses it in the same formula.

### 2.4 Timing

A change in January reaches 75% of a year's tax in its first fiscal year, because
companies pay in quarterly installments (IRC 6655, already in the corporate
module). JCT books about half of a full year for CBO's option.

### 2.5 The other two proposals

`pillar-two-adoption` and `international-package` join the older-law proposals
with "not scored against today's law" as their answer. JCT's Pillar Two scenarios
are from June 2023. Since then the July 2025 law raised the American rate on
foreign profits, and in January 2026 the other countries in the agreement
[exempted American groups from two of its three taxes](https://taxnews.ey.com/news/2026-0115-breaking-tax-news-oecd-releases-side-by-side-arrangement-exempting-us-multinationals-from-most-pillar-two-global-minimum-tax-rules).
The package's two main parts are the proposals scored here, and its third part
never had a source.

### 2.6 What stays out

* The minimum tax on large corporations (CAMT) and the BEAT, which can take back
  part of either change.
* The exception for highly taxed foreign income, which CBO's option also leaves
  alone.
* Differences between companies. One worldwide pool lets every company share
  every credit.
* The effect of the two changes together. Ending one deduction makes the other
  more valuable, so the pair is shown as a sum with a note that the overlap is not
  modeled.

### 2.7 Build

* The two live proposals stop being alternatives to each other and can be picked
  together. The archived package contains both.
* With a corporate rate change, both are worked out again at the new rate, from
  the formulas above. With a 28% rate, ending the export deduction raises more
  because the deduction is worth more. Taxing foreign profits at the full rate
  also raises more, for the same reason. Today's overlap has the opposite sign,
  because the old proposal set a fixed 21%.

### 2.8 Labels

The ids stay, so links keep working. The names become "Tax Foreign Profits at the
Full Rate" and "End the FDII Export Deduction".

## 3. Targets and tiers

* **`foreign_profits_full_rate`**, new: CBO, Options 2027–2036, Option 52,
  −$467.6B over FY2027–2036, estimated by JCT.
* **`export_deduction_repeal`**, new:
  [Tax Foundation, Options 3.0, Option 64](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-foreign-derived-deduction-eligible-income/),
  −$166.6B over calendar 2027–2036. The row counts ten full years, as the other
  Tax Foundation rows do.
* Both are real-policy checks. No constant is fitted to either.
* `biden_gilti_reform`, `fdii_repeal`, `pillar_two_adoption` and
  `biden_full_international` keep their targets, their module and their gaps. The
  first two become rows with no page.
* CBO's Option 52 was marked not runnable in the December blind test, because the
  old module's constants were set to a Treasury figure. The new module uses none
  of them. It is not a blind row now, because I have seen the figure.

New outside figures also enter the published-estimates ledger as `pending_check`.

## 4. Predictions

*Computed by scratch scripts that change nothing. A difference of more than $1B is
reported as a miss.*

### 4.1 The proposals, FY2026–2035, $B (minus lowers the deficit)

| | 2026 | 2027 | 2028 | 2029 | 2030 | 2031 | 2032 | 2033 | 2034 | 2035 | total | before |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Foreign profits at the full rate | −21.2 | −27.5 | −28.0 | −28.4 | −28.8 | −29.8 | −30.8 | −31.7 | −32.5 | −33.3 | **−292.0** | −230.3 |
| End the export deduction | −14.5 | −20.1 | −20.4 | −20.7 | −21.0 | −21.7 | −22.4 | −23.1 | −23.7 | −24.2 | **−211.8** | −110.7 |

Country by country, the first would be −$422.4B.

### 4.2 The rows

| row | model | published | gap |
|---|--:|--:|--:|
| `foreign_profits_full_rate` | −298.7 | −467.6 | 36.1% under |
| `export_deduction_repeal` | −222.6 | −166.6 | 33.6% over |

By year the first runs 20.6, 28.0, 28.4, 28.8, 29.8, 30.8, 31.7, 32.5, 33.3, 34.7
against JCT's 22.6, 45.5, 46.3, 46.9, 47.7, 49.1, 50.6, 51.9, 53.0, 54.1. From the
second year JCT's estimate of the option is about 1.4 times JCT's own figure for
what the deduction costs, although the option also gives credits back. I have
found no published reason, and I do not adjust for it.

Published figures for ending the export deduction disagree more than any others I
have seen: Tax Foundation has $166.6B over 2027–2036 and Penn Wharton $710B over
2030–2039 ([Clausing, June 2026](https://www.brookings.edu/wp-content/uploads/2026/06/20260616_THP_BusinessTax_Clausing_PP.pdf),
Table 3). Treasury's cost of the deduction would give −$289.6B on the page.

### 4.3 Tiers

| reading | before | predicted after |
|---|---|---|
| Real-policy checks | 43 @ 35.3%, median 28.4%, 13 within 15, 20 within 25 | **45 @ 35.3%** (35.25 before rounding), median 29.1%, 13 within 15, 20 within 25 |
| ... retired held in | 45 @ 51.3% | 47 @ 50.6% or 50.7% |
| ... carried put back | 50 @ 34.4% | 52 @ 34.4% |
| Tuned, held in place, leave-one-out, option checks, every class ceiling | | **byte-identical** |
| Published targets | 104 of 107 | 106 of 109 |
| Preset badges | 10, 37, 1 | 10, 37, 1 |

The mean does not move because both new rows happen to sit near it.

### 4.4 What I tried and did not choose

| version | page | row |
|---|--:|--:|
| Foreign profits, with today's 90% limit kept | −345.6 | −353.5, 24.4% under |
| ... with the old 15% response | −248.2 | −253.9, 45.7% under |
| ... on Treasury's cost of the deduction | −287.2 | −293.2, 37.3% under |
| ... leaving "stateless entities" out of the IRS data | −263.9 | −270.0, 42.3% under |
| Export deduction, with the old 15% response | −216.4 | −227.4, 36.5% over |
| ... on Treasury's cost of the deduction | −289.6 | −309.8, 86.0% over |
| ... with a first-year quarter off in the row | | −217.5, 30.6% over |

Keeping the 90% limit would halve the distance to CBO, but CBO's option does not
keep it. Dropping the old 15% also moves the first row toward its target. The
reason is the one in §2.2, and the bound there is 2.1%. "Stateless entities" are
mostly partnerships whose profit is taxed somewhere else. Leaving their profit out
makes one worldwide pool cover all of today's tax with credits, which companies do
not manage in practice, so I keep them in.

### 4.5 Packages, list prices and overlaps

List prices: −373.9 → −467.6 and −158.0 → −166.6. Three starting packages now pick
the archived package, and two of those also pick Pillar Two. They pick the live
proposals instead:

| package | before | after |
|---|--:|--:|
| Deficit hawk | −7,410.0 | −7,332.0 |
| Egalitarian | −6,132.6 | −6,054.6 |
| Generational steward | −7,439.8 | −7,275.2 |

Small government (−5,500.8) and growth first (−3,744.7) do not move.

Overlaps in Build, as a share of the foreign proposal's score:

| with | foreign profits | export deduction |
|---|--:|--:|
| 28% corporate rate | +39.4% (was −19.4%), raises 115.2 more | +24.4% (was +33.3%), raises 51.6 more |
| 15% corporate rate | −72.2% (was +16.6%), raises 210.7 less | −24.5% (was −28.6%), raises 51.8 less |

The 15% figure for foreign profits is probably too large. At that rate one
worldwide pool of credits covers almost all of the tax, and separate companies
would not manage that.

## 5. Falsification

The lane has failed its own test if any of these happen, and the outturn says so
rather than adjusting anything:

1. A proposal or a row is more than $1B from §4.
2. Any option check, class ceiling, tuned row or leave-one-out figure moves, or
   any proposal outside the four.
3. Any of the four older foreign-income rows moves.
4. A tracked bill or a Tailor score moves.
5. A starting package outside the three moves.

## 6. Left for later

* Corporate proposals on CBO's February 2026 receipts (the next lane). A new
  receipts path does not change this one, which already reads that edition.
* The overlap between the two proposals.
* The CAMT and BEAT interactions.
* A measure of credits company by company.

---

## Outturn

*Written 2026-12-23, after the figures were exported. Nothing in the scoring was
changed after a result was seen.*

### 7.1 Registered against measured

FY2026–2035, $B, minus lowers the deficit.

| | registered | measured | before |
|---|--:|--:|--:|
| Foreign profits at the full rate | −292.0 | **−292.0** | −230.3 |
| End the export deduction | −211.8 | **−211.8** | −110.7 |

Every year of both is the figure in §4.1.

| row | registered | measured | published | gap |
|---|--:|--:|--:|--:|
| `foreign_profits_full_rate` | −298.7 | −298.7 | −467.6 | 36.1% under |
| `export_deduction_repeal` | −222.6 | −222.6 | −166.6 | 33.6% over |

| tier reading | registered | measured |
|---|---|---|
| Real-policy checks | 45 @ 35.3%, median 29.1%, 13 and 20 | 45 @ **35.2%**, median 29.1%, 13 and 20 |
| ... retired held in | 47 @ 50.6% or 50.7% | 47 @ 50.6% |
| ... carried put back | 52 @ 34.4% | 52 @ **34.5%** |
| Published targets | 106 of 109 | 106 of 109 |

Two of these differ from the registered figure in the last digit. The first mean is
just under 35.25%, so it rounds down.

The four overlaps in §4.5 came out as registered, and so did the five starting
packages, to the tenth of a billion.

### 7.2 What differs from the plan

* **The archived package is an alternative to each live proposal.** §2.7 says it
  contains both. The website shows a contained proposal as ticked and locked, and
  the package itself is not scored, so a reader who had ticked it could no longer
  pick either part. Ticking a live proposal now takes the package out.
* **The two archived proposals leave the overlap table.** Build never adds them to
  anything, so an overlap with them had no use.
* **`international.py` did change, in its text.** The descriptions now say which law
  the older formulas describe. Two tables of figures without a source came out,
  with the test that read them. No code used the tables, and no score moved.
* **§4.2 quotes Penn Wharton's $710B without its condition.** That estimate is
  counted after the same plan has raised the corporate rate to 27% on profits above
  $5 million and 29.7% above $50 million, which makes the deduction worth more. The
  page and the row say so.

### 7.3 Falsification

| condition | result |
|---|---|
| 1. A proposal or row more than $1B from §4 | none |
| 2. An option check, class ceiling, tuned row, leave-one-out figure or other proposal moves | none. The 44 option checks, the 18 tuned rows and the leave-one-out table are identical to the base commit, and the other 59 proposals score the same, conventional and dynamic |
| 3. An older foreign-income row moves | none |
| 4. A tracked bill or a Tailor score moves | none. I sent 74 Tailor requests and 14 bill provisions through this tree and the base commit, and every answer is the same |
| 5. A starting package outside the three moves | none |

### 7.4 What else had to change

* Ask's note on foreign income gave the rates before 2026 as current, and it compared
  the calculator with three targets that were replaced in September. It is rewritten
  from documents I opened, and a test holds its figures to the live scores.
* The methodology page of the documentation described the old rules and called the
  Pillar Two score an exact match to a JCT figure. JCT printed a range, and the
  score is 23.5% from its midpoint.
* `docs/VALIDATION.md` counted two tuned rows among the presets of its section 11.
  There is one, the $50 carbon tax. The climate rows average 11.4%, where the table
  said 8.7%.
* The test that a protection for investment incentives keeps corporate tax increases
  out of a package named the old package. An archived proposal is never picked, so
  the test proved nothing about it. It now names the two live proposals.

### 7.5 What these scores do not settle

* **Foreign profits.** From the second year, JCT's estimate of CBO's option is about
  1.4 times what JCT says the deduction costs. CBO's page does not say why. Until
  somebody does, a 36% gap is the honest reading.
* **The export deduction.** JCT and Treasury disagree about its cost, and Tax
  Foundation and Penn Wharton disagree about what ending it would raise. A score
  between them is not evidence that the score is right.
* **Both together.** The pair is a plain sum with a note. Ending one deduction makes
  the other more valuable, so the two together would probably raise more than the sum.
* **Gap notes.** Two are drafts, and they stay off the site until the owner approves
  them.
