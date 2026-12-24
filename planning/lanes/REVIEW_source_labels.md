# Lane REVIEW-source-labels: "published" only where somebody published it

*Pre-registered 2026-12-24 against `main` @ `6b012d04`, on top of the open starting-packages
branch (`4029be5f`), in this lane's first commit, before any module, page, label or test was
edited. The outturn is appended at the end, in the last commit.*

## 1. What is wrong today

The site compares each proposal with a published score. For eleven of the 114 comparison
rows, no document prints the figure it compares with. Nine of the eleven are still counted
as published, and six proposal pages show one with somebody's name on it:

| page | figure called published | credited to | what a document prints |
|---|--:|---|---|
| `aca-ptc-repeal` | −1,100 | CBO | nothing. CBO's June 2024 forecast of what the credits cost is close to it |
| `charitable-deduction-cap` | −200 | "Obama/Biden proposal" | nothing for charity alone. The budgets limited every itemized deduction and several exclusions |
| `tariff-steel-aluminum-25pct` | −60 | Tax Foundation | nothing, for any decade |
| `irs-enforcement-double` | −340 | "Treasury/Sarin-Summers" | −320, for half the money and before the 2022 law |
| `ctc-extension` (archived) | 600 | CBO | 735.3, with a second credit in it |
| `pillar-two-adoption` (archived) | −80 | JCT | −102.6 or +56.5, depending on what other countries do |

`/explore/aca-ptc-repeal` opens with "about 24% off the published score of -$1,100.0B",
tags the figure "CBO · published", offers "CBO's published score is -$1,100.0B" as a
sentence to quote, and says further down that the figure has no publication behind it.
Build repeats four of the six as list prices with the same names on them.

The two drug pages were corrected when their figures were withdrawn, but only in part. They
open with "No published score checks it", then give "93.3% from the published score" as the
check.

The other three rows (`repeal_individual_amt`, `cap_employer_health`, `eliminate_step_up`)
have no page and appear on `/audit` only.

The cause is one rule. A figure counts as published unless the calculator produced it. The
repository already has a stricter one, `figure_is_published`, which asks whether the source
on file prints the figure. So far only the starting packages use it.

**Disclosure.** I applied the stricter rule to all 114 rows with a script that writes
nothing before fixing it here, so the counts and averages in §3 are already known. The
outside figures in §2.3 were read before this was written.

## 2. The changes, fixed here

### 2.1 One rule

A comparison figure is published when a document outside this repository prints it for the
policy in the row. In terms of the records on file: a withdrawn figure never is; a
`line_item` is; a `line_item_differs` row is when its source, or either end of the range
several sources give, prints the figure within 1.5%; `secondhand` and `model_estimate` rows
are not. The reciprocal-tariff record gains the two estimates printed beside the one it
stores, because the comparison uses one of them.

The scorecard, the counts, the proposal pages, Explore's list, Compare, Build, the API and
Ask all read this one rule.

### 2.2 A page without a published score says so

The eight pages lose the gap, the "published" tag, "Why the estimates differ" and the
sentence that quotes the figure. They use the wording the site already has for a proposal
with no comparison, and add two things:

* one sentence saying why there is no published score, and
* the closest published figures, each with its amount, its years, what makes it different,
  and a link.

The rows stay on `/audit` with their gaps, marked "Not a published score".

### 2.3 What the pages will say

$B over ten years. Minus lowers the deficit.

| row | why there is none | closest published figures |
|---|---|---|
| `repeal_ptc` | Nobody has published a score of ending the credits. | [CBO and JCT, February 2026](https://www.cbo.gov/system/files/2026-02/51298-2026-02-healthinsurance.pdf): the credits are projected to cost 959 over FY2026–2035. A score would also count people who move to other subsidized coverage. |
| `cap_charitable` | Nobody has published an official score of a 28% limit on the charitable deduction alone. | [CRFB, December 2013](https://www.crfb.org/blogs/tax-break-down-charitable-deduction): 75 over 2014–2023, which it calls rough. [Tax Foundation, July 2026](https://taxfoundation.org/wp-content/uploads/2026/07/Options3_book_7-22.pdf): 169.0 over 2027–2036 for all itemized deductions, against today's limit. [CBO, December 2016](https://www.cbo.gov/budget-options/2016/52254): 171.5 over FY2017–2026 for all itemized deductions. |
| `steel_tariff_25` | The 25% rate on every country applied for less than three months in 2025, and nobody published a ten-year score of it. | [Tax Foundation, November 2026](https://taxfoundation.org/research/all/federal/trump-tariffs-trade-war/): 311.0 over 2026–2035 for today's metal tariffs, which are mostly 50% and include copper. |
| `double_enforcement` | Nobody has published a score of this much extra enforcement money on top of the 2022 law. | [Treasury, May 2021](https://home.treasury.gov/system/files/136/The-American-Families-Plan-Tax-Compliance-Agenda.pdf): about 320 of revenue from an extra 80, before the 2022 law. [CBO, August 2022](https://www.cbo.gov/publication/58390): 180.4 of revenue over FY2022–2031 from the 79 in the 2022 law. Both are before the cost of the money. |
| `ctc_extension` | Nobody has published a score of extending the $2,000 child credit alone. | [CRS, November 2024](https://www.congress.gov/crs_external_products/R/HTML/R48286.web.html): 735.3 over FY2025–2034 with the $500 credit for other dependents. |
| `pillar_two_adoption` | JCT's estimates run from raising 102.6 to losing 56.5, depending on what other countries do, so there is no single score. | [JCT, June 2023](https://www.jct.gov/getattachment/07a143e4-277b-4344-b230-c499a9c16be3/OECD-Pillar-Two-Report-June-2023.pdf): those two, over FY2023–2033. |
| `expand_drug_negotiation` | Nobody has published a score of expanding Medicare's negotiation to 50 drugs. | [FY2025 budget, March 2024](https://govinfo.gov/content/pkg/BUDGET-2025-BUD/pdf/BUDGET-2025-BUD-26.pdf): 200 over FY2025–2034 together with rebates and cost caps for private insurance. [CBO, September 2022](https://www.cbo.gov/system/files/2022-09/PL117-169_9-7-22.pdf): 98.5 over FY2022–2031 for the 2022 law's program. |
| `international_reference_pricing` | Nobody has published a score of capping every Medicare drug price at 120% of prices abroad. | [CBO, December 2019](https://www.cbo.gov/publication/55936): about 456 over 2020–2029 for a cap on selected drugs, before the 2022 law. |
| `repeal_individual_amt` | Nobody has published a score of repeal against the law before July 2025. | [Tax Foundation, July 2026](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-individual-alternative-minimum-tax/): +271.1 over 2027–2036, on today's law. |
| `cap_employer_health` | Nobody has scored a $50,000 limit. | [CBO, December 2026](https://www.cbo.gov/budget-options/62988): 825.7 over FY2027–2036 for limits of $12,000 and $29,100. |
| `eliminate_step_up` | Nobody has published a separate score of taxing gains at death with a $1 million exemption. | [CBO, December 2026](https://www.cbo.gov/budget-options/62994): 757.5 over FY2027–2036 with no exemption. |

They live in one table keyed by row, and a test requires an entry for every row whose
figure is not published and for no other. Every amount in it must also be in that row's
source record.

### 2.4 Names on the figures

The source text on these figures stops naming an organization that never printed them and
says that no published score exists. Eight labels in the API, in Ask and in the old app
carry one of the figures ("Repeal ACA Premium Credits (-$1.1T)"). They lose it, and the old
spellings keep working.

### 2.5 Build's list prices

A row without a published figure is listed at the calculator's own figure and says so. That
is already the rule for the two drug rows. The old app keeps its prices.

| row | today | after |
|---|--:|--:|
| `aca-ptc-repeal` | −1,100 | −840.8 |
| `charitable-deduction-cap` | −200 | −174.9 |
| `tariff-steel-aluminum-25pct` | −60 | −214.9 |
| `irs-enforcement-double` | −340 | −60.3 |

The two archived rows follow the rule as well (600 stays 600.0, and −80 becomes −61.2).
Build does not offer archived rows.

### 2.6 The audit page

Every row stays in its tier and in its average. Beside the averages for real proposals and
for tuned rows, the page prints the average over the rows with a published figure, and says
how many have none. The descriptions of the two tiers stop saying that every row is a
published score.

### 2.7 The enforcement page

Its score is what is left after the money is paid for, and no page says so. Both published
figures beside it are before that cost, so the page now states it. It also says how fast the
calculator's returns fall: past the seventh billion a year, an extra dollar brings in less
than a dollar. The score does not change.

### 2.8 Ask

The three tools that pass on a comparison figure say whether it is published. Where it is
not, they pass on the reason and the closest published figures in its place.

## 3. What I expect

* **No calculator score moves.** No constant, scored row, gap or tier changes.
* **Counts.** Published comparisons go from 112 to **103 of 114**, and among the 70 that are
  not option checks from 68 to **59**. The split by kind of source stays at 98, 8, 6, 2
  and 0.
* **Averages.** Real proposals stay at 33.6% over 51, and read **28.6% over 46** without the
  five that have no published figure. Tuned rows stay at 3.8% over 17, and read **4.6% over
  13** without their four. The first of those improves because the largest gap, 258% on
  steel, is one of the five. It says nothing about the calculator, so it is printed beside
  the full average and never in place of it.
* **Packages.** None changes. The starting packages have left these rows out since the last
  lane.

## 4. What I tried and did not choose

* **Keep the gap on the page under another name**, such as "reference figure". The reader
  would still see a percentage off a number that nobody published.
* **Move the comparisons onto the closest published figures.** Each of those scores a
  different policy, and a gap against one would measure the difference between two designs.
* **Withdraw the nine rows from the averages.** That would lower the average for real
  proposals by five points without testing anything. It is the owner's decision.

## 5. What this lane does not do

* It does not correct the comparison for the 2022 law's enforcement money, which I found
  while writing this. That row compares the calculator's figure, after the cost of the
  money, with CBO's revenue figure, before it. Several texts also describe returns that
  build up over years, when every year of the score is the same. Fixing the first moves a
  gap, so both get their own change next.
* It does not refresh the values tags. The new tags change two starting packages, so they
  get their own change.
* It does not add closest figures for the thirteen proposals that never had a comparison
  figure.
