# Lane REVIEW-older-figures: a row whose amount came from an existing figure is not a test

*Pre-registered 2026-12-24 against `claude/irs-funding` @ `1a6b7227` (PR #412), in this
lane's first commit, before any module, scenario, target or page was edited. The outturn
is appended at the end, in the last commit.*

## 1. What is wrong today

The site sorts its comparisons into groups. It describes the Real-policy group as "never
tuned to their answers" and reads its average gap, 28.2%, as a measure of the calculator.

For twelve of that group's 53 rows, the calculator's amount was set by hand to reach a
figure somebody had already given for the policy. Most of those figures were later replaced
by better ones, and the row then moved into the Real-policy group. The gap printed for it
now is the distance between two outside figures. It says nothing about the calculator.
$B over ten years, minus lowers the deficit:

| row | amount set to reach | compared with now | gap |
|---|--:|--:|--:|
| `repeal_salt_cap` | 1,100 | 1,169.0, Penn Wharton | 1.1% |
| `eliminate_salt` | −1,200 | −1,621.0, CBO | 22.3% |
| `eliminate_mortgage` | −300 | −367.9, Tax Foundation | 30.2% |
| `biden_eitc_childless` | 178 | 162.6, Treasury | 9.5% |
| `ctc_extension` | 600 | 692.8, Tax Policy Center | 13.4% |
| `extend_tcja_amt` | 450 | 1,357.1, CRS | 66.8% |
| `extend_enhanced_ptc` | 350 | 350.0, CBO and JCT | 4.5% |
| `carbon_tax_50` | −1,700 | −1,877.0, Tax Foundation | 8.6% |
| `repeal_ira_credits` | −783 | −851.0, Tax Foundation | 8.0% |
| `cap_charitable` | −200 | −200, which no document prints | 12.5% |
| `biden_gilti_reform` | −280 | −373.9, Treasury | 38.4% |
| `biden_full_international` | 65% of it is the row above | −632.2, Treasury | 44.1% |

The first nine say so in the code. Their runners declare them tuned, and the scorecard
overrides that because the target moved. The last three are declared untuned, and the
history says otherwise. The charitable amount was chosen so that 12.5 × 1.40 × 11.46 lands
on −$200B. Commit `f3d491cb` (March 2026) cut one GILTI constant and added another with the
note "GILTI now scores $278B/10yr (<1% error vs $280B target)".

**The SALT page is the one that misleads readers.** `/explore/salt-cap-repeal` works its
score, +$740.3B, out from tax returns on today's law. The check beside it, "1.1% from the
published score", runs something else: the typed-in $96.0B a year. Worked out the page's
way on Penn Wharton's starting law, the calculator gives $806.4B, which is 31% under. The
worked comparison built on this page hands reporters the sentence "most of the gap is the
choice of starting law, not a modeling error". The starting law explains $66B of that
$429B gap. The other $363B is mostly modeling.

## 2. The rule

1. A row belongs to the Tuned group when the calculator's amount, or most of it, was typed
   in or set by hand to reach an existing figure for the policy. It does not matter whether
   that is the figure the row is compared with today.
2. The check beside a page runs the method the page uses.

In the scorecard: `calibrated_to_target = (carried or declared) and not retired`. A row no
longer leaves the Tuned group because its target moved, so the second reading that put such
rows back into the Tuned average ("held in place") goes.

## 3. The changes

### 3.1 Six rows are worked out from now on

The modules already have a method of their own for these six, and the tuning stress test
has been reporting what it gives. The typed-in amounts are deleted and the rows stay in the
Real-policy group.

| row | now | after | gap after | what works it out |
|---|--:|--:|--:|---|
| `repeal_salt_cap` | 1,155.6 | 806.4 | 31.0% under | tax returns by income class, on a permanent $10,000 cap |
| `eliminate_salt` | −1,260.3 | −1,077.9 | 33.5% under | the same, on a lapsed cap |
| `eliminate_mortgage` | −256.8 | −245.0 | 33.4% under | JCT's cost of the deduction, $25.0B, less Poterba and Sinai's 14.5% |
| `biden_eitc_childless` | 178.0 | 176.8 | 8.7% over | the credit worked out family by family |
| `ctc_extension` | 600.0 | 799.6 | 15.4% over | the same |
| `extend_tcja_amt` | 450.9 | 855.3 | 37.0% under | Tax Policy Center's projection of who pays the AMT |

* **No response is applied to the two credits.** The credits module takes 5% or 12% off
  when no amount is typed in, and neither share has a source. Lane REVIEW-todays-law set
  the rule that an unsourced share is not applied. With the shares the two rows would read
  9.6% over and 4.3% under, so the rule makes both worse. Tailor and tracked bills keep the
  shares, as that lane decided.
* **Two archived pages move with their rows:** `ctc-extension` from +$600.0B to +$799.6B
  and `amt-extend-tcja-relief` from +$450.9B to +$855.3B. No live page does.

### 3.2 Six rows move to the Tuned group

`extend_enhanced_ptc`, `carbon_tax_50`, `repeal_ira_credits`, `cap_charitable`,
`biden_gilti_reform` and `biden_full_international` keep their amounts and gaps. Their pages
say "Tuned to match (not a test)" and how the amount was set.

Except for the charitable limit, the calculator has no method for them that could take over
today. The charitable limit has one on older law (−$151.6B). Its page is live and today's law
changed the deduction in 2026, so working it out belongs to the lane on itemized deductions,
as lane REVIEW-typed-in-pages decided.

### 3.3 The SALT page is compared with a score on today's law

A new row, `salt_cap_repeal_current_law`: the page's own policy, scored on FY2027–2036,
against [Tax Foundation, July 2026, Option
28](https://taxfoundation.org/tax-reform-guide/option/eliminate-the-state-and-local-tax-deduction-cap/),
**+$916.3B** over 2027–2036, conventional, measured against the cap in force today. The
calculator gives **+$786.5B, 14.2% under**. It is not tuned.

The Joint Committee's July 2025 estimate of the same cap ([JCX-35-25](https://www.jct.gov/publications/2025/jcx-35-25/),
line 20) is $946.2B over FY2025–2034. The scorecard already compares the same method with
it, 31.8% under, and the page will give both.

* The page's score stays at +$740.3B.
* The label loses "($1.17T)" and gains "($916B)". Build's list price goes from +$1,169.0B
  to +$916.3B.
* The worked comparison is rewritten. The two starting laws are now the same, so most of
  the gap is modeling and the page says so. Penn Wharton's two older figures for one repeal,
  $197B or $1,169B depending on the starting law, stay as the example of how much that
  choice can matter.
* `repeal_salt_cap` stays on `/audit` as a test of the method on an older law.

### 3.4 The 2017 law without its SALT cap uses a published path

`tcja-extension-no-salt-cap` (archived) adds published amounts for the 2017 law to the cost
of dropping the cap, and takes that cost from the $96.0B constant. A published path exists:
[Penn Wharton, February and September
2024](https://budgetmodel.wharton.upenn.edu/issues/2024/2/8/lifting-the-salt-cap-budget-effect),
Table 3, by fiscal year. The repeal there starts in 2025 and the page's extension in 2026,
so FY2026 takes Table 3's 102 less the 51 that Table 1 gives for the cap on 2025 incomes.
FY2035 grows at the path's average rate since 2031, as the module does with CBO's. The page
goes from +$5,049.0B to **+$5,119.3B**, and its row from 1.0% under to 0.4% over the figure
from the Committee for a Responsible Federal Budget. The row stays tuned: it carries
published amounts.

### 3.5 Readiness

A tuned row rated Poor fails strict readiness, because a tuned amount that drifts away from
its figure is a fault. That reason does not hold for an amount set to reach a figure that
has since been replaced. Such rows are listed with that explanation and do not fail the
check. Two rows need this, GILTI and the package. Both pass today as Real-policy rows, so
no row that fails today will pass and none that passes will fail.

### 3.6 What the pages say

* The Tuned group is described as "set from an existing figure for the policy". The page
  sentence "the two agree by design" goes, because for some of these rows they do not.
* Pages, limitations, gap notes, the API caption, Ask's notes and the documents that call
  one of the twelve rows a check, or give a typed-in amount as a result, are corrected.
* The source on `repeal_ira_credits` still names a CBO publication that the ledger found
  does not exist. It becomes Tax Foundation, whose figure it is.
* An erratum, ERR-2026-021, covers the SALT page's check, the sentence for reporters, the
  other eleven rows and the archived pages whose scores move.

## 4. What stays where it is, and why

* **The corporate rate rows.** One factor, 0.7390, is worked out in the code from two
  organizations' 2024 estimates of a 28% rate and applied to CBO's receipts. The rows it is
  tested on are other organizations' figures, other rate changes or other decades, and both
  corporate pages say where the factor comes from.
* **`pillar_two_adoption`.** Its inputs have no source. The commit that tuned the GILTI
  constants recorded this row as 72 against 80, "10% error — acceptable", and left it, so
  nothing shows that its inputs were chosen to reach the figure.
* **`repeal_ev_credits`.** $7,500 times 1.5 million vehicles growing 15% a year gives 228
  against the 200 it was first compared with.
* I checked the other 34 rows the same way. Their amounts come from data or from published
  inputs such as CBO's receipts and JCT's cost of a deduction.

## 5. What I expect, and what I had already seen

**Disclosure.** Every number in this plan was worked out with throwaway scripts before it
was written, by running the existing methods with the typed-in amounts removed. No method
was chosen by its gap. Three choices could be suspected of that, so here is what the other
choice gives:

* The new row runs the page's own policy, which starts in FY2026, on Tax Foundation's
  years. Starting the repeal in FY2027 gives 757.2, 17.4% under: the SALT method treats the
  2023 tax-return amounts as those of the first year scored, whichever year that is. The
  row uses the page's version so that the same fiscal year has the same amount in both.
* The two credits read the household file matched to tax returns, which is the module's own
  setting. On the raw Census file they would read 714.2 (3.1% over) and 110.4 (32.1%
  under).
* The 5% and 12% responses are in §3.1.

| average gap | today | after |
|---|--:|--:|
| Real-policy | 28.2% over 53 | **29.4% over 48** |
| Real-policy, published figures only | 28.7% over 50 | **29.6% over 46** |
| Tuned | 4.1% over 16 | **8.2% or 8.3% over 22** (it is 8.250) |
| Tuned, published figures only | 4.6% over 13 | **9.1% over 18** |
| Real-policy with the two withdrawn rows put back | 41.6% over 55 | **44.1% over 50** |
| Real-policy with the rows that stopped being tests put back | 28.4% over 60 | **28.4% over 61** |
| Tuning stress test | 31.6% over 19 | **31.5% over 19** |

Both averages rise, so no group looks better because a row left it. The last-but-one line
puts back the six rows of §3.2 beside the seven on the 2017 law, each at the gap it last
had. The stress test moves for one row: it used to grow the first year's SALT amount at 3%
a year (776.7), and the row now has its own amount for each year (806.4). Comparisons go
from 115 to 116, 108 of them with a published figure.

**What would show the plan is wrong.** Any of these stops the lane:

* one of the 44 option checks, or an accuracy limit in CI, moves;
* a row not named above changes its amount or its group;
* a proposal other than `ctc-extension`, `amt-extend-tcja-relief` and
  `tcja-extension-no-salt-cap` changes its score;
* a Tailor score, a tracked bill or one of the five starting packages changes;
* one of the four "Who pays" tests changes.

## 6. Not done here

* **The SALT method.** It has two known faults, and both push its figures down: it does not
  raise the 2023 amounts to today's level, and it leaves out people who would start
  itemizing without the cap. JCT puts today's deduction at $58.6B in 2026, where the
  calculator has about $40B. That is a lane of its own, registered first.
* The charitable limit on today's law, and the mortgage row on JCT's newer cost.
* The carbon tax from emissions data, and the older GILTI constants.
* Two AMT factories that no page uses still scale the typed-in $37.6B.

## 7. Steps

1. This plan.
2. The factories, the credits module's response, and the Penn Wharton path.
3. The flags, the scorecard rule, the readiness list and the stress test.
4. The new target in the ledger, then the row that is scored against it.
5. Pages, labels, list price, gap notes (drafts), Ask, classroom.
6. Erratum, changelog, documents and the evidence report.
7. Export, website text, tests, a look at the pages.
8. The outturn, and a pull request.
