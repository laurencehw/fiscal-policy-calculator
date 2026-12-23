# Lane REVIEW-starting-packages: starting packages that do what their cards say

*Pre-registered 2026-12-23 against `main` @ `6b012d04`, in this lane's first commit,
before any module, position, test or page was edited. The outturn is appended at the end,
in the last commit.*

## 1. What is wrong today

Build opens with "Start from your values": five positions, each with a card and a package
that a fixed rule picks from the list below it. Several cards promise something the
package does not do. Everything here is read from `site_data/values.json`.

| position | the card says | the package holds |
|---|---|---|
| Small government | "leave rates where they are or lower", "no new taxes" | ending the Social Security tax cap (−1,893.3) and a limit on the employer health exclusion (−825.7), two tax increases worth 44% of the package |
| Growth-first | "Broaden bases rather than raise marginal rates" | no policy that broadens a base. The reason given for 11 of the 12 picks is the size of government, which the card never mentions |
| Generational steward | "OLG-informed", "phased reforms" | nothing from the generations model and nothing phased |

The Small government package has held tax increases in every export since the site's first
one on October 29. That day it had seven, a carbon tax and three tariffs among them.

Three more things are wrong around the packages:

* **The sentences.** Each pick has a sentence saying why it is there. A tax cut that adds
  $1,104.6B to the deficit "raises 14% of the gap at a low growth cost". Others say a
  policy "is scored on the future side of the ledger" or "its burden lands where you
  weighted it".
* **The spending cuts are old.** All ten come from CBO's December 2024 volume, measured on
  a June 2024 forecast. CBO published a new volume on December 10, 2026, on today's law.
  The defense option went from 959 to 1,751.
* **Two list prices have no published source.** Repealing the ACA premium credits (−1,100)
  and the charitable limit (−200) are in the packages. No document prints either figure
  for the policy.

**Disclosure.** I chose the rules in §2 after trying variants with a script that writes
nothing, and I saw the packages each one gives. §4 lists the variants I did not choose.
The published figures were read before this was written. No calculator score depends on
anything here.

## 2. The changes, fixed here

### 2.1 Spending options from CBO's December 2026 volume

[*Options for Reducing the Deficit: 2027 to 2036*](https://www.cbo.gov/publication/62259)
measures every option against CBO's February 2026 forecast, which is Build's own.

**Which options.** Every option that cuts spending, whose largest alternative saves at
least $100 billion over ten years and has one ten-year deficit or outlay figure, taken at
that alternative. Rows Build already has stay whatever their size. Option 35, on civilian
pay, has two effects that CBO prints apart, so it stays out, and Option 1, on farm
programs, falls short at 99.

$B over fiscal years 2027–2036. Minus lowers the deficit.

| option | id | new | December 2024 |
|---|---|--:|--:|
| [23](https://www.cbo.gov/budget-options/62970) | `defense-budget-cut` | −1,751 | −959 |
| [6](https://www.cbo.gov/budget-options/62953), caps per enrollee | `medicaid-per-enrollee-caps` | −728.6 | new row |
| [18](https://www.cbo.gov/budget-options/62965), at 125% of the poverty guideline | `social-security-uniform-benefit` | −664 | new row |
| [7](https://www.cbo.gov/budget-options/62954), no 50% floor | `medicaid-matching-floor` | −650.5 | new row |
| [10](https://www.cbo.gov/budget-options/62957) | `medicare-part-b-premiums` | −575 | −510 |
| [15](https://www.cbo.gov/budget-options/62962), benchmarks | `medicare-advantage-benchmarks` | −524 | −489 |
| [21](https://www.cbo.gov/budget-options/62968) | `va-disability-means-test` | −511 | −384 |
| [36](https://www.cbo.gov/budget-options/62983) | `nondefense-discretionary-cut` | −353 | −339 |
| [22](https://www.cbo.gov/budget-options/62969) | `chained-cpi-mandatory` | −301.2 | −278 |
| [17](https://www.cbo.gov/budget-options/62964), third alternative | `social-security-high-earner-benefits` | −212 | new row |
| [14](https://www.cbo.gov/budget-options/62961) | `medicare-hospital-outpatient` | −183 | new row |
| [9](https://www.cbo.gov/budget-options/62956), growth of CPI-U minus 1 point | `medicare-graduate-education` | −140 | new row |
| [19](https://www.cbo.gov/budget-options/62966) | `social-security-retirement-age` | −127.1 | −94.7 |
| [32](https://www.cbo.gov/budget-options/62979) | `international-affairs-funding` | −106 | −187 |
| [12](https://www.cbo.gov/budget-options/62959) | `medicare-340b-drugs` | −101 | new row |
| [33](https://www.cbo.gov/budget-options/62980) | `national-service-funding` | −10.4 | −10.3 |

`state-local-grants` (−66.7) has no counterpart in the new volume and keeps its 2024
figure and source.

* **Pairs that cannot be added.** The two Medicaid options change the same federal
  payments, and options 17 and 18 rewrite the same benefit formula. Each pair allows one
  choice.
* **Labels** lose their dollar figures, so a new price never leaves an old one in the
  name. The old spellings keep working in links.
* **Links.** A Build row without a page of its own links to its source.

### 2.2 Tags

| rows | base | who bears it | generations | why |
|---|---|---|---|---|
| two Medicaid options | transfer | regressive | current | Medicaid covers low-income people |
| options 9, 12 and 14 | transfer | neutral | current | paid to hospitals, no household share is measured |
| options 17 and 18 | payroll | progressive | mixed | by CBO's own table the highest fifth loses the most |
| options 19 and 22 | payroll | regressive, as today | mixed | smaller benefits and a stronger trust fund, both later |
| ending the mortgage deduction | individual | strongly progressive | current | [JCT](https://www.jct.gov/publications/2026/jcx-56-26/) puts 79.6% of it above $200,000 of income |
| ending the state and local tax deduction | individual | strongly progressive | current | JCT puts 79.8% above $200,000 |

The last two had no tags, so any position with a commitment dropped them.

### 2.3 Commitments

A commitment keeps a policy out of a package whatever its rank. Three are new:

* **Taxes (no increases)** rules out every option that raises revenue.
* **Tax rates on earnings and profits** rules out every option that raises a rate on wages
  or profits, or applies one to wages or profits it did not reach.
* **Future retirees' benefits** rules out the options that spare everyone already eligible
  and cut the benefits of people who retire later: both retirement-age options, 17 and 18.

"Middle-class rates" also covers a payroll tax on wages below the cap, which today it does
not. That rules out covering new state and local workers.

### 2.4 The five positions

| position | commitments | other changes |
|---|---|---|
| Deficit hawk, protect the vulnerable | unchanged | chips |
| Small government | taxes, in place of defense | card and chips |
| Growth-first | adds tax rates on earnings and profits | the size-of-government setting goes from −0.3 to 0, card and chips |
| Egalitarian | adds Social Security benefits | none |
| Generational steward | adds future retirees' benefits | chips |

* **Small government** follows the first option on the decision card the owner has: spending
  cuts only, defense included. If the owner picks another, this section changes with a note.
* **Growth-first** gives no view on the size of government on its card, so the setting is
  neutral.
* **Egalitarian** had nothing to protect in Social Security when its commitments were
  chosen, because Build had no option that fits it. The uniform benefit raises the lowest
  fifth's benefits and lowers those of three in four new beneficiaries.

### 2.5 Which list prices a package may use

A list price enters a package only if a document prints that figure for the policy: a
scorecard row whose target is a line of a published table, or one that differs from it by
no more than 1.5%, or sits at an end of a published range. A figure known only secondhand,
or produced by this repository, does not. The two rows in §1 drop out. How the site labels
such figures elsewhere is the next lane's work.

### 2.6 When the rule stops

The rule picks in order of fit until the target is met or it has twelve policies. One stop
is new: once 95% of the gap is closed, it no longer adds a policy that none of the settings
favors. Without it, the Egalitarian package would add a $1,751B defense cut to close the
last 3%.

### 2.7 The sentences

One frame for all five positions, in two short sentences: how much of the gap the policy
closes, and what put it there. A policy that adds to the deficit says how much it adds. The
largest option a commitment ruled out gets a sentence of its own. For example:

> Raise Medicare Part B Premiums closes 5% of the gap. It was picked because it makes
> government smaller, as you asked.

> Cut the Corporate Rate to 15% adds $1,105B to the deficit over ten years, which the rest
> of the package has to cover. It was picked because it lowers a tax that weighs on growth.

The line under a chosen position names its commitments. Today they are visible only after a
click.

## 3. What I expect

* **No calculator score moves**, and no validation row, gate, tier or leave-one-out figure.
* **Build goes from 60 rows to 67.** Nine list prices move, as in §2.1.
* **The packages:**

| position | target | today | after | tax increases after |
|---|--:|--:|--:|--:|
| Deficit hawk, protect the vulnerable | 11,666.7 | 66% | **78%** (−9,047.2, 12 policies) | 9 |
| Small government | 11,666.7 | 53% | **51%** (−5,963.9, 12) | 0 |
| Growth-first | 7,841.2 | 42% | **69%** (−5,439.0, 12) | 1 |
| Egalitarian | 5,928.4 | 109% | **97%** (−5,734.6, 11) | 10 |
| Generational steward | 11,666.7 | 69% | **78%** (−9,111.8, 12) | 10 |

The picks, in order:

* **Deficit hawk:** `ss-cap-eliminate`, `niit-expand`, `step-up-basis-eliminate`,
  `estate-exemption-3-5m`, `corporate-28pct`, `defense-budget-cut`,
  `mortgage-deduction-eliminate`, `social-security-uniform-benefit`,
  `salt-deduction-eliminate`, `va-disability-means-test`, `top-rate-39-6`, `gilti-reform`.
* **Small government:** `defense-budget-cut`, `medicaid-per-enrollee-caps`,
  `medicare-part-b-premiums`, `chained-cpi-mandatory`, `social-security-retirement-age`,
  `social-security-uniform-benefit`, `medicare-advantage-benchmarks`,
  `nondefense-discretionary-cut`, `va-disability-means-test`,
  `medicare-hospital-outpatient`, `medicare-graduate-education`,
  `international-affairs-funding`.
* **Growth-first:** `corporate-15pct` (adds 1,104.6), `defense-budget-cut`,
  `medicaid-per-enrollee-caps`, `chained-cpi-mandatory`, `medicare-part-b-premiums`,
  `social-security-uniform-benefit`, `social-security-retirement-age`,
  `medicare-advantage-benchmarks`, `nondefense-discretionary-cut`,
  `va-disability-means-test`, `cap-employer-health-exclusion`,
  `medicare-hospital-outpatient`.
* **Egalitarian:** `ctc-expansion-2021` (adds 553.2), `ss-cap-eliminate`, `niit-expand`,
  `step-up-basis-eliminate`, `estate-exemption-3-5m`, `mortgage-deduction-eliminate`,
  `salt-deduction-eliminate`, `top-rate-39-6`, `corporate-28pct`, `gilti-reform`,
  `fdii-repeal`.
* **Generational steward:** `ss-cap-eliminate`, `niit-expand`, `corporate-28pct`,
  `step-up-basis-eliminate`, `defense-budget-cut`, `estate-exemption-3-5m`,
  `mortgage-deduction-eliminate`, `salt-deduction-eliminate`,
  `cap-employer-health-exclusion`, `va-disability-means-test`, `gilti-reform`,
  `ss-cover-state-local`.

Every position still reaches at least 40% of its own target, the floor the owner approved.
Small government and Growth-first share ten policies, as they do today. What sets them
apart is the corporate rate cut and the health exclusion.

## 4. What I tried and did not choose

* **Small government with defense protected** reaches 37%, under the 40% floor. That is the
  second option on the owner's card.
* **Growth-first with the size-of-government setting at −0.3** reaches 61%, broadens no base
  and gives the size of government as its reason for most picks.
* **Egalitarian without the new commitment** takes the uniform benefit last, on a fit barely
  above zero, and reaches 108%.
* **Generational steward without the new commitment** takes the uniform benefit and reaches
  83%, while its card says it does not load costs onto the young.

## 5. What this lane does not do

* Two list prices in the packages come from an older law: the 39.6% rate (Treasury, 2024)
  and the $3.5 million estate exemption (JCT, 2021). I know of no newer published score of
  either.
* The weights and the growth ratings do not change.
* List prices keep their own ten years, 2027–2036 for the new rows, while the gap is
  measured over 2026–2035. Build says so already.
* Savings from options that touch the same program overlap. Build flags those pairs and does
  not adjust the list-price total.

---

## 6. Outturn

*Written 2026-12-23, in this lane's last commit.*

**The owner's choice.** On December 23 at 6:18 PM New York time the owner picked the first
option on the card, "Spending cuts only, defense included". That is what §2.4 describes, so
nothing changed.

### 6.1 Against §3

* **No calculator score moved.** The export rewrote no preset file, no view and no
  scorecard file, and `tests/test_current_evidence.py`, which works out the validation
  figures again, passes on the figures `main` had.
* **Build has 67 rows** and the nine list prices moved as listed.
* **The five packages hold the policies in §3, in that order**, with the same totals:

| position | before | after |
|---|--:|--:|
| Deficit hawk, protect the vulnerable | −7,744.7 (66%) | −9,047.2 (78%) |
| Small government | −6,177.7 (53%) | −5,963.9 (51%) |
| Growth-first | −3,313.1 (42%) | −5,439.0 (69%) |
| Egalitarian | −6,467.3 (109%) | −5,734.6 (97%) |
| Generational steward | −8,063.6 (69%) | −9,111.8 (78%) |

### 6.2 What I built differently from §2

* **The sentences (§2.7)** say "This closes 5% of the gap" where the plan had the policy's
  name. The name stands right above. The contrast with the largest option left out is one
  sentence for the package and not one for each policy.
* **Wording.** "Protected" became "Off limits", and "Middle-class rates" became
  "Middle-class taxes", because the commitment covers a payroll tax and the health
  exclusion. The dash in the Egalitarian line became a colon.
* **The order of the commitments** in the code changed: tax commitments first, then
  spending ones. When two of them rule out the same option, the first is the reason the
  page gives. Old `?vector=` links still decode.

### 6.3 What the pages showed

I read all five packages in the built site before opening the pull request. Reading them
turned up seven things that no test had caught. All are fixed here:

1. **Which total leads.** Build led with the calculator's total as soon as it scored one
   policy of a package. For Growth-first that is two of twelve, one of them the tax cut, so
   a package chosen to close 69% of the gap opened on a total that widens it by $349.6B. A
   starting package now opens on the list prices it was chosen on. Changing the basis by
   hand still works, and clearing the list goes back to the usual default.
2. **Two totals with opposite signs.** The note under them now says that the calculator's
   leaves policies out.
3. **Overlaps.** The note listed pairs and stopped after three. Small government has ten,
   six of them Medicare. It now names the policies program by program.
4. **The trust-fund line** said that raising the retirement age to 70 was left out whenever
   a package held any option without a table from Social Security's actuaries. The Deficit
   hawk package holds the uniform benefit and not the retirement age. The line now names
   what it leaves out, and a test checks that every benefit cut on Build is counted or
   named.
5. **The paragraph to paste** listed CBO once for each policy. It now names each source
   once.
6. **The order of the spending cuts.** Medicare and Social Security rows were scattered.
   They now follow one another by program.
7. **The class exercise** had asterisks in its text, which the site prints as they are.

The exercise's second question also changed. It had readers tick the repeal of the ACA
premium credits, the largest option the Deficit hawk's commitments ruled out. No document
gives that list price, so the question now uses the limit on the employer health exclusion.

### 6.4 Findings kept for later

* The commitment on Medicare and other health coverage also rules out the means test for
  VA disability compensation, because both carry the tag for transfers. Letting that option
  through changes none of the five packages, so I left it.
* The new Build rows have no row in the published-estimates ledger. The ledger holds
  figures to set beside a calculator score, and these rows have none. Each figure is in
  `fiscal_model/data_files/spending_options/cbo_options_2027_2036.csv` with its page.
* The Social Security option on chained CPI (`ss-chained-cpi-cola`) keeps its December 2024
  target. CBO's new volume prints −221.3 for the Social Security line. Moving a target is a
  change of its own.

### 6.5 Checks

The full Python suite passed on the commit before the last fixes (6,532 passed, 7 skipped),
and the 50 test files those fixes touch passed after them (1,836). All 518 website tests
pass, and so do the type checks, the build, the layout check and `ruff`.
