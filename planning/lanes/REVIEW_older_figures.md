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

## 8. Outturn

*Written 2026-12-24, in this lane's last commit.*

### 8.1 Against the plan

Every row landed where §3 put it: `repeal_salt_cap` 806.4, `eliminate_salt` −1,077.9,
`eliminate_mortgage` −245.0, `biden_eitc_childless` 176.8, `ctc_extension` 799.6,
`extend_tcja_amt` 855.3, the new row 786.5 and the 2017 law without its cap 5,119.3. The six
rows of §3.2 kept their amounts and gaps.

| average gap | planned | measured |
|---|--:|--:|
| Real-policy | 29.4% over 48 | 29.4% over 48 |
| Real-policy, published figures only | 29.6% over 46 | 29.6% over 46 |
| Tuned | 8.250% over 22 | **8.222% over 22** |
| Tuned, published figures only | 9.1% over 18 | 9.1% over 18 |
| Real-policy with the two withdrawn rows put back | 44.1% over 50 | 44.1% over 50 |
| Real-policy with the rows that stopped being tests put back | 28.4% over 61 | 28.4% over 61 |
| Tuning stress test | 31.5% over 19 | 31.5% over 19 |

The Tuned figure is a little lower because I had left out a move that §3.4 itself describes:
`tcja_no_salt_cap` goes from 1.0% to 0.4%.

### 8.2 The stop conditions

None of the five happened. I ran `main` and this branch side by side.

* **Option checks and limits.** All 44 option checks score what they scored. Every accuracy
  limit in CI passes and none was changed.
* **Rows.** Exactly thirteen changed: the twelve of §1 and `tcja_no_salt_cap`. One was added.
* **Proposals.** Exactly the three named changed.
* **Custom scores, bills and packages.** 74 Tailor settings keep their scores. Of 14 kinds of bill
  one moves, an extension of the 2017 law that drops the SALT cap (+5,049.0 to +5,119.3). That is
  §3.4's change, and no bill on file is read that way: H.R. 1, the only one stored as an extension
  of the 2017 law, keeps the cap. The five starting packages hold the same policies at the same
  totals.
* **"Who pays".** The four tests against published tables print the same output.

### 8.3 Where the plan is wrong or incomplete

* **The SALT method has a third fault, and I found it only after the plan was committed.** It adds
  5% to a score for how people and states respond. [CBO's
  option](https://www.cbo.gov/budget-options/58635) and the Yale Budget Lab support the direction,
  and I found no source for the size. §3.1 says that an unsourced share is not applied. That is
  true of the two credits. The SALT rows keep their 5%, because by rule 2 the check runs what the
  page runs, and the page's score was not this lane's to change. Both SALT pages now say that the
  share has no source. Without it:

  | | with the 5% | without |
  |---|--:|--:|
  | the page | 740.3 | 705.1 |
  | `salt_cap_repeal_current_law` | 786.5, 14.2% under | 749.0, 18.3% under |
  | `repeal_salt_cap` | 806.4, 31.0% under | 768.0, 34.3% under |
  | `eliminate_salt` | −1,077.9, 33.5% under | −1,026.6, 36.7% under |

  So §6 is wrong that the method's known faults all push its figures down. This one pushes them up.
* **§7 speaks of a ledger entry for the new row.** The ledger records targets that replace others,
  and this one replaces none. It has a source record instead, committed before the commit that
  first scores the row. That second commit also carries the page's label, list price and texts,
  because the rule for what counts as published reads the page's figure and its row together.

### 8.4 What the plan did not say

* **Four of the six rows that are worked out now have a larger gap than before** and two a smaller
  one. `planning/MODELING_IMPROVEMENT.md` keeps a module's typed-in default until the worked-out
  method comes closer to the targets (its Decision 1). These six leave it anyway, as the Social
  Security, estate, credit and corporate pages did earlier in this review: a typed-in amount that is
  close to its figure has shown nothing. The pull request says so, and merging it settles the
  matter for these six.
* **The stress test has little left to test.** Of its 19 rows only 5 still have an amount to take
  away, and those average 51.5%. The other 14 are worked out already, so it repeats the gaps shown
  elsewhere. The site and the documents now give both figures. Whether to keep all 19 is a question
  for later. For one of the five, `cap_employer_health`, the test grows only the first year's amount
  and reads 93.2% where the engine's own ten years give 88.0%. I left that.
* **The worked comparison teaches a different lesson.** The two starting laws are the same now, and
  most of the gap is the calculator's. Penn Wharton's pair of figures stays as the question about
  starting laws. The classroom card, and the question in the reader test, changed with it. No
  reader session has been held yet.
* **Shared images.** The image of a shared page puts the calculator's figure beside the published
  one. Where the amount was set from an existing figure it now says so.
* **One "Who pays" table moves with its page.** On the archived page for the 2017 law without the
  cap, the top tenth's share goes from 67.2% to 67.4%.
* **Texts that were wrong for other reasons,** found while rereading everything about these rows:
  * The Methods page said that the premium credits are scored by comparing a household's premium
    with a cap on its share of income. No score does that.
  * The glossary said that the stress test fits payroll again on its other targets.
  * The old app called most pages with a comparison a "Calibrated reference", and credited JCT with
    −$450B for the employer health cap, a figure I found in no JCT document.
  * The records gave CRS report R48286 the wrong title, and credited −$783B for the clean-energy
    credits to a CBO publication that does not exist.
  * `docs/METHODOLOGY.md` described a mortgage method that the module does not use, and
    `docs/VALIDATION.md`, the README and CLAUDE.md held counts from before the last pull requests.
    Sixteen of their longer sentences are now compared with the accuracy report by a test.
* **The layout check** read only the first note under Build's total. It reads all of them now.
* **A slow score.** The last full test run found that the child credit extension took nine seconds
  the first time it was scored. Its method averages ten years, and the scorer asked for that
  average in each year it scored. Each year's result is kept now and the score takes about one
  second, with the same figure.
* **One average depended on the Python version.** The gaps of the 18 rows under $200B add to 575.1,
  so their average is 31.95. It printed as 31.9 up to Python 3.11 and as 32.0 from 3.12, which adds
  floats differently, and GitHub's check on 3.10 failed on it. These averages of rounded gaps are
  now added with `math.fsum`, which gives the same total everywhere. No printed figure changed.

### 8.5 For the next lanes

* **SALT, registered first:** the 2023 amounts, the people who would start to itemize, a source for
  the 5%, and a section on the Methods page, which has none for SALT, mortgage interest, the AMT
  or the 2017 law.
* A second worked comparison on the 2021 child credit, where matching the design takes the gap
  from 26.6% to 5.0%.
* The rest of §6.
