# The two rules on gifts that began in 2026

Written on December 29, 2026, before the method was built. It comes before the pages for ending two deductions, item 2 in
[`planning/ROADMAP.md`](../ROADMAP.md), because both pages rest on it. It starts from the branch of pull request 475.

## 1. What is wrong today

The law of July 2025 has two rules on gifts to charity, both from tax year 2026 on:

- People who itemize deduct only the part of their gifts above 0.5% of income (26 U.S.C. 170(b)(1)(I), section 70425 of the law).
- People who take the standard deduction may deduct up to $1,000 of gifts, couples up to $2,000 (26 U.S.C. 170(p), section 70424).

The calculator works out who itemizes on the IRS's returns of 2023, under each year's law ([`REVIEW_salt_method.md`](REVIEW_salt_method.md)).
**That calculation leaves out the floor under itemized gifts.** It knows the second rule only on the pages about the standard
deduction and the $46,000 exemption, and there people who stop itemizing get as little as people who never did.

Both rules make itemizing worth less, so they lower what any other itemized deduction is worth. The plan for the state and local
tax pages found that in a rough test and left it for later, because lifting the cap changes by a few percent only. For ending a
deduction the change is larger, and the next piece of work ends two of them.

## 2. What I looked at before writing this

I put both rules into the calculation in a rough way, with one spread for all gifts:

| | without the rules | with both | official |
|---|--:|--:|--:|
| people who itemize in 2026 | 25.4 million | 22.5 million | 21.9 million, CBO, February 2026 |
| what they deduct in 2026 | $1,233B | $1,128B | $1,145B, CBO, $45B of it below $15,000 of income, which the calculation leaves out |
| tax without the deduction for state and local taxes, less today's, 2027 | $59.7B | $52.0B | |
| the same in 2031 | $21.8B | $18.8B | |
| tax without the deduction for mortgage interest, less today's, 2027 | $47.0B | $42.1B | |
| the same in 2031 | $37.2B | $33.0B | |

With other spreads (0.9 and 1.6 in place of 1.2) the four falls stay between 9% and 14%.

I also ran every page and comparison with the first rule alone. Section 6 uses that run.

CBO's own projection of itemized deductions grows 9% a year up to 2029 and 8% a year from 2030 on, more than twice as fast as
incomes. The Joint Committee's yearly costs do not: its cost of the mortgage deduction rises 1% a year up to fiscal 2029 and falls
by a third in fiscal 2030, which leaves about $26B for calendar 2030. So I keep the present rule, by which deductions grow with
incomes, and go on giving the scores on CBO's amounts as a second reading.

## 3. The method

1. **Who gives, and how much.** For each class of income the IRS's table 2.1 for 2023 has the itemizers who deduct gifts and the
   amount. It is in the repository. Each group of itemizers gets that chance of giving and that average, as a share of income.
2. **How unequal gifts are.** I found no table of the sizes of gifts. I take gifts to be spread as the group's other deductions are,
   which the fit to the IRS's counts gives. That is an assumption. It moves the result by a tenth of the effect at most.
3. **The floor.** A return that itemizes loses the smaller of its gifts and 0.5% of its income, on average over the group. The loss
   counts for the regular tax and the minimum tax, and in the choice between the two deductions.
4. **Gifts beside the standard deduction.** A return that would itemize and does not gets the smaller of its gifts and $1,000, or
   $2,000 for a couple. This counts in the choice too. It replaces the smaller amount that the pages on the standard deduction and
   the Keep Your Pay Act give to people who stop itemizing. People who never itemized keep the share of income at which the rule
   costs what the Joint Committee expects.
5. Both rules belong to today's law from 2026 on. The older laws do not have them.

The first rule goes into the one function that says who itemizes, so every calculation on today's law gets it: the two pages on the
cap for state and local taxes, the mortgage comparison, the pages on tax rates, the payroll taxes' effect on the income tax, the
standard deduction, S. 4042 and S. 4083.

**What stays without them.**

- `pl119_21_salt_cap_40k` compares the cap in the 2025 law with the Joint Committee's table on that law, where the parts are
  counted one after the other. The cap is line 20 of the first chapter and the rules on gifts come in a later one.
- The household calculation behind "Who pays" has neither rule, as it has no deduction for tips or overtime. Its tables show how a
  score is shared out.

## 4. A new comparison

The floor is a line of its own in the Joint Committee's table (JCX-35-25). I add it as a real-policy check: today's tax on the same
returns with the floor, less the tax without it, on fiscal 2026 to 2034, on CBO's projection of January 2025, with the rule for
people who do not itemize already in place. No amount in it comes from the table.

I have not opened that line for this plan. From reading the table earlier I remember an amount near $60B. The rule for people who do
not itemize is no test, because its size for them is set from that table.

## 5. What is not done here

- Gifts between spouses' returns, carrying the lost part forward, and gifts in kind, which the $1,000 rule leaves out.
- People giving more or less because of the rules.
- The page on limiting the value of gifts to 28%. Its amount is typed in. The returns could price it now that they know gifts, and
  that is a piece of work of its own.

## 6. What I expect

The first three rows and the floor alone on the other pages come from the runs in section 2, the rest is worked out by hand.

| page | today | expected |
|---|--:|--:|
| Ending the cap on state and local taxes | +$1,109.5B | +$1,045B to +$1,098B (1% to 6% less) |
| Keeping the $40,000 cap after 2029 | +$265.3B | +$228B to +$250B (6% to 14% less) |
| Keep Your Pay Act | +$5,767.1B | +$5,810B to +$5,880B |
| S. 4083, tax cut | +$1,416.4B | +$1,416B to +$1,421B |
| Income tax rates down 5 points | +$6,131.4B | +$6,095B to +$6,115B |
| every other page | | less than 0.15% |

The Keep Your Pay Act has a standard deduction of $75,000 for couples. Almost everybody stops itemizing, the floor makes that cost
0.6% more, and gifts of up to $2,000 beside it add 0.2% to 1.4%.

| comparison | today | expected |
|---|--:|--:|
| ending the mortgage interest deduction, Tax Foundation | 0.5% over | 9% to 13% under |
| ending the cap on today's law, Tax Foundation | 39.5% over | 31% to 38% over |
| Keep Your Pay Act, Tax Foundation | 11.7% under | 9.5% to 11.5% under |
| S. 4083, Tax Foundation | 6.1% under | 5.8% to 6.2% under |
| ending the Social Security maximum, CBO | 10.5% over | 10.2% to 10.5% over |
| the floor itself, Joint Committee (new) | | $55B to $80B of revenue |

The average of the real-policy checks stands at 27.2% over 71. It should stay between 26.8% and 27.8% over 72. The option checks
should not move by a tenth of a point, because they run on older laws or on rates.

Ending the mortgage interest deduction would come out further from the only published score on the same years. Its close match
rested on two gaps to the Joint Committee's yearly costs that cancel. With the rules all of the yearly amounts are below the
Committee's, by a fifth to a quarter up to 2029.

## 7. What would show that the method is wrong

- The floor's revenue comes out more than a quarter away from the Joint Committee's line.
- The itemizers of 2026 come out further from CBO's 21.9 million than today's 25.4 million.
- A comparison on an older law moves.

If one of these happens I look for a mistake. The method is not changed to bring a comparison closer.

## 8. The first run (December 29, before the Joint Committee's line was opened)

- **The floor on its own raises $62.1B over fiscal 2025 to 2034** on CBO's projection of January 2025: 4.4, 7.5, 7.8, 8.1, 7.0, 6.4,
  6.7, 7.0 and 7.3 from 2026 to 2034. That is inside the range of section 6. The Joint Committee's line is still unread.
- **Itemizers in 2026: 22.4 million,** where CBO has 21.9 million. They deduct $1,128B.
- **What the two deductions are worth** falls by 13% to 14% for state and local taxes and by 10% to 12% for mortgage interest, in every
  year from 2026 to 2036.
- **Pages.** Ending the cap costs $1,050.6B, keeping the $40,000 cap $233.0B, the Keep Your Pay Act $5,807.0B, the tax cut of S. 4083
  $1,419.6B, and rates down 5 points $6,098.3B.
- **Comparisons.** Ending the mortgage interest deduction comes out 10.6% under, ending the cap 31.8% over, the Keep Your Pay Act 11.1%
  under and S. 4083 5.9% under. No comparison on an older law moves, and the cap in the 2025 law stays 5.4% under.

## 9. The Joint Committee's line (opened on December 29, after section 8 was committed)

JCX-35-25, chapter 4, subchapter C, item 5, page 4: **$63.1B of revenue** over fiscal 2025 to 2034. The calculator's $62.1B is 1.5%
under it. The total says more than it should, because larger gaps cancel:

| fiscal year | 2026 | 2027 | 2028 | 2029 | 2030 | 2031 | 2032 | 2033 | 2034 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Joint Committee | 1.3 | 7.1 | 7.2 | 7.4 | 7.6 | 7.8 | 8.0 | 8.2 | 8.5 |
| calculator | 4.4 | 7.5 | 7.8 | 8.1 | 7.0 | 6.4 | 6.7 | 7.0 | 7.3 |

- Up to 2029 the calculator is 20% higher. Most of that is the first year, where the Joint Committee waits longer for the money.
- From 2030 on it is 14% lower. The cap on state and local taxes goes back to $10,000 in 2030 and many people stop itemizing. The Joint
  Committee's amounts go on rising. CBO too expects far more itemizers after 2029 than the calculator has.

The line comes in a later chapter than the cap on state and local taxes (chapter 1, item 20). So the cap's
own comparison rightly stays without the two rules. The line before it, the deduction for people who do not itemize, costs $73.8B
there. It sets an input here and is no test.

## 10. Outcome (December 29)

**Pages, 2026 to 2035.**

| page | before | expected | now | |
|---|--:|--:|--:|---|
| Ending the cap on state and local taxes | +$1,109.5B | +$1,045B to +$1,098B | +$1,050.6B | inside |
| Keeping the $40,000 cap after 2029 | +$265.3B | +$228B to +$250B | +$233.0B | inside |
| Keep Your Pay Act | +$5,767.1B | +$5,810B to +$5,880B | +$5,807.0B | $3B below |
| S. 4083, tax cut | +$1,416.4B | +$1,416B to +$1,421B | +$1,419.6B | inside |
| Income tax rates down 5 points | +$6,131.4B | +$6,095B to +$6,115B | +$6,098.3B | inside |
| Rates down 2 points for middle incomes | +$1,596.2B | less than 0.15% | +$1,593.8B | 0.151% |
| every other page | | less than 0.15% | | at most 0.03% |

**Comparisons.**

| comparison | before | expected | now | |
|---|--:|--:|--:|---|
| ending the mortgage interest deduction, Tax Foundation | 0.5% over | 9% to 13% under | 10.6% under | inside |
| ending the cap on today's law, Tax Foundation | 39.5% over | 31% to 38% over | 31.8% over | inside |
| Keep Your Pay Act, Tax Foundation | 11.7% under | 9.5% to 11.5% under | 11.1% under | inside |
| S. 4083, Tax Foundation | 6.1% under | 5.8% to 6.2% under | 5.9% under | inside |
| ending the Social Security maximum, CBO | 10.5% over | 10.2% to 10.5% over | 10.4% over | inside |
| the floor itself, Joint Committee (new) | | $55B to $80B | $62.1B, 1.5% under $63.1B | inside |

The real-policy checks average 26.9% over 72, inside the range of 26.8% to 27.8%. They were at 27.2% over 71. Those 71 are at 27.2%
now too, so the new row alone brings the average down. The option checks stay at 7.9%.

None of the three signs of a mistake in section 7 showed up. The floor is 1.5% from the Joint Committee's line, itemizers in 2026 are at
22.4 million beside CBO's 21.9 million (25.4 million before), and no comparison on an older law moved.

**What missed.**

- **The Keep Your Pay Act is $3B under its range.** The floor adds 0.6%, as expected. Gifts beside the standard deduction add 0.1%, and I had
  written 0.2% to 1.4%. I had overlooked that people who stop itemizing were already given gifts there, as a share of their income: about
  $870 on average in 2026. Their own gifts come to about $1,120 under the limit, so the rule adds little.
- **The cut of two points moved by a hair more than 0.15%.** With smaller deductions the minimum tax takes back $29.7B of it, and it was
  $27.0B.
- **The comparison with two open-source models moved, and section 6 has no range for it.** A cap of $10,000 in 2026 to 2029 raises $138.9B
  here, $158.6B before. Tax-Simulator has $155.4B and Tax-Calculator $163.9B in the Congressional Research Service's report, so the gaps
  went from 2% and 3% to 11% and 15%. The present version of Tax-Calculator has both rules in its current law
  ([its parameters](https://github.com/PSLmodels/Tax-Calculator/blob/master/taxcalc/policy_current_law.json), read on December 29), so the
  rules alone don't explain a smaller amount here.

**Further from the official lists.** For fiscal 2026 to 2030 the deduction for state and local taxes costs $237.1B here and $280.8B in the
Joint Committee's list, 15.6% less (3.4% before). The one for mortgage interest costs $204.6B and $252.6B, 19.0% less (9.8% before). For 2031
to 2035 state and local taxes cost $99.0B here and $123.1B in the Treasury's list. I found no document that says why the lists are higher. In
2026 the number of people who itemize and what they deduct are both within 3% of CBO's, so the difference is in what a deducted dollar saves or
in who deducts it, and after 2029 also in how many people itemize. No input was changed for it.

**The assumption on how unequal gifts are.** With gifts a quarter less or a third more unequal the two pages on the cap move by -0.2% to
+0.8%, what the mortgage deduction is worth by -0.3% to +0.9%, and the floor's revenue by +7% to -14%. Drawing each return's own gifts
instead of using a group's average moves the costs and the number of itemizers by at most 0.5% and the floor's revenue by 2.5%.

**Left for later.** The household calculation behind "Who pays" has neither rule. The page on limiting what a gift is worth to 28% could now
be worked out on the returns ([roadmap](../ROADMAP.md)).
