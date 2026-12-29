# Lane: two designs of CBO's option 40 join the option checks

Branch `claude/cbo-itemized-checks`, December 29, 2026, 08:06 UTC. It starts from the pages for ending two deductions (pull request 477), whose plan
([`REVIEW_end_two_deductions.md`](REVIEW_end_two_deductions.md), sections 9 to 11) has the designs, both scores and CBO's amounts. This plan is committed before
either row is in the scorecard.

## 1. What is registered

CBO's volume of December 2026 has an option on [itemized deductions](https://www.cbo.gov/budget-options/62987) with four alternatives. The calculator can price two:

| | end all itemized deductions | limit what they are worth to 22% |
|---|---|---|
| row | `cbo2027_opt40_end_itemized_deductions` | `cbo2027_opt40_itemized_worth_22pct` |
| starts | January 2027 | January 2027 |
| years and projection | fiscal 2027 to 2036, CBO's projection of February 2026 | the same |
| design written down | commit `dde1c756`, 05:32 UTC on December 29 | the same |
| first scored | commit `cdfb0e91`, 05:42 UTC | the same |
| CBO's amount opened | after both were pushed, 05:43 UTC | the same |
| the calculator | −$1,183.1B | −$397.0B |
| CBO | −$1,242.1B | −$711.2B |
| gap | 4.8% under | 44.2% under |

Nothing in the calculation changes. The other two alternatives also end the way in which some states tax a business in the place of its owners, and the tax returns behind the calculator
don't have those taxes.

## 2. What I expect

| | now | expected |
|---|---|---|
| option checks | 45, average 7.9%, median 5.6%, 40 within 15%, 42 within 25% | 47, 8.6%, 5.6%, 41 and 43 |
| the same with one weight for each design | 23 designs, 10.2% | 25 designs, 11.3% |
| changes to deductions and exclusions | 2 checks of one design, average 7.1%, largest 12.8% | 4 checks of three designs, 15.8%, 44.2% |

No score, no "Who pays" table and no other comparison moves.

**Three pages get an error range for the first time.** The site shows one once a kind of policy has option checks of at least three different designs on the same side of the budget, and
these are the second and the third. The range is the average gap to either side, 15.8%:

| page | score | expected range |
|---|--:|---|
| Limit what a gift to charity is worth to 28% | −$168.8B | −$142B to −$195B |
| End the deduction for mortgage interest | −$314.2B | −$265B to −$364B |
| End the deduction for state and local taxes | −$319.2B | −$269B to −$370B |

The two pages on the SALT cap add to the deficit, and none of the four checks does, so they still show no range. The page on tax-free health insurance shows none either, because the two checks
on that kind of limit use an older method than the page.

I do not choose which checks count. The rule was there first ([`NICHE_C_band_gate.md`](NICHE_C_band_gate.md)), and a range that leaves out the large miss would hide it.

## 3. The limit that breaks

GitHub runs a limit for each kind of policy. For changes to deductions and exclusions it is 9%, and the average goes to 15.8%. The two checks stay whatever they read. By the rule that
set the other limits, a quarter above the average and rounded up, it would be 20%. Only the owner can raise it, so the branch keeps 9% and its check stays red until there is an answer.

The limits on all option checks together hold: at most 10% on average (8.6%), at least 41 within 25% (43), at most 15% with one weight for each design (11.3%).

## 4. The texts

- A note on the gap of the limit, as a draft that only the owner can approve. It may say what was looked at in section 11 of the other plan, and that no document was found that
  explains the gap.
- The page on health insurance says that "the 2 option checks" on this kind of policy use an older method. With four it has to say which two.
- The list of CBO's 64 options, which was written before the blind test of December 11, calls this one not runnable. It was then. The list keeps that verdict and says what came later.
- Every text that counts the option checks or describes this kind of policy.

## 5. What would show a mistake

- One of the two rows reads anything else than its committed score.
- Another row, a page's score or a table moves.
- A page other than the three gets a range or loses one.

## 6. Outcome

Written on December 29, 2026, 08:44 UTC, before the owner's answer on the limit.

| | expected | came out |
|---|---|---|
| the two rows | their committed scores | −$1,183.1B and −$397.0B, the same |
| option checks | 47, average 8.6%, median 5.6%, 41 within 15%, 43 within 25% | the same |
| the same with one weight for each design | 25 designs, 11.3% | 25 designs, 11.4% |
| changes to deductions and exclusions | 4 checks of three designs, 15.8%, largest 44.2% | the same |
| range of the 28% limit on gifts | −$142B to −$195B | −$142.2B to −$195.5B |
| range of the page on mortgage interest | −$265B to −$364B | −$264.5B to −$363.8B |
| range of the page on state and local taxes | −$269B to −$370B | −$268.8B to −$369.6B |
| other ranges | none comes or goes | none did |
| scores, "Who pays" tables, other comparisons | none moves | none of the 75 pages and none of the 133 other rows did |

**What I had not written down.**

- The limit on all option checks together also has a floor, one below the number within 25%. With 43 of them it is 42, after 41, and a test asks for that. A higher floor is
  tighter, so it needs no answer.
- The page on a 28% limit for gifts has no published score, and its tag said why. With an error range the tag lost that reason. It gives the reason first now, and then says where the
  range comes from.
- Section 1 says that two of CBO's alternatives end the way in which some states tax a business in the place of its owners. They end the federal deduction for those taxes. The two records say
  so.
- `docs/VALIDATION.md` prints the results of the three blind tests, and I saw them while I read the lines after that table. Nothing here depends on them, and no later piece of work may use
  them either.

**What was checked.** All Python tests but two pass, and those two are about the 9% limit. So do the website's tests, the layout check at phone and computer width, the other accuracy limits, the
release check, and the rehearsal for CBO's next projection, in which none of the 135 comparisons moves.

**What is open.** The limit for changes to deductions and exclusions is still 9%. The two tests and the dashboard check on GitHub stay red until the owner answers. The note on the large gap is a
draft, and merging the pull request approves it.

## 7. The owner's answer on the limit

Added on December 29, 2026, 20:37 UTC.

The owner chose to raise the limit for changes to deductions and exclusions from 9% to 20% (the choices were 20%, 16% and 9%). That is a quarter above the average of 15.8%, rounded up, as for the other
kinds of policy. The workflow, its test, the commands in `CLAUDE.md` and the changelog say so. No score and no comparison changes with it.
