# The 28% limit on gifts to charity, worked out on tax returns

Written on January 1, 2027, 21:32 UTC, before any score was computed with the new method. I had read the
code, the record of the page and its comparison, and the documents named below. I had also worked out, on the
tax returns behind the SALT pages, how much people give and deduct in 2026 and how much of it lies above the
law's limit on gifts. None of that is a score.

## 1. What is wrong

The page `charitable-deduction-cap` limits what a dollar of gifts to charity may save in income tax to 28 cents.
It adds up $12.5 billion a year, grown by 3%, plus 22% for people who would give less. The $12.5 billion was typed
in long ago so that the score would land on $200 billion. No document prints that figure for this policy.

- **The amount rests on nothing.** The page says so, and it is the only live page with a typed yearly amount that
  also shows an error range.
- **It does not know today's law.** Since 2026 the top bracket saves 35 cents on a dollar of deductions and not 37,
  and people who itemize deduct only the part of their gifts above 0.5% of their income.
- **"Who pays" stops at $500,000.** The table gives each IRS class the tax rate at the bottom of its incomes, so
  nobody below $500,000 pays. Single people above about $235,000 and couples above about $480,000 do.
- **The response is a share of the typed amount.** It should come from the same gifts as the tax.

### A second fault, in the lists of the people with the highest incomes

The tax returns behind the SALT pages (`salt_itemizers.py`) give each return a list of deductions other than state
and local taxes. A bell curve of logarithms is fitted to the IRS's number of itemizers and their total in each class
of income. For the highest incomes that curve is so wide that some lists are larger than the income. On the returns
of 2026 with $10 million and more, 48% of the dollars on all lists belong to returns whose gifts would pass 60% of
their income. The law lets nobody deduct that much (26 U.S.C. 170(b)(1)(G)), and a list larger than the income
saves no tax. So about a third of what that class deducts is worth nothing in the calculation, although the IRS
counted it as deducted.

The household file had the same problem and has had a ceiling at 60% of income since December 30
([plan](REVIEW_income_mix.md)). The returns have none. State and local taxes and mortgage interest are small beside
the largest lists, so the pages on them hardly notice. Two option checks do: an end to all itemized deductions and a
limit of 22% on what they are worth, both from option 40 of CBO's volume of December 2026
(`itemized_deductions.py`). No page uses them, but this page takes its error range partly from them.

## 2. The method

Each tax year from 2026 to 2035 is worked out on the returns of `salt_itemizers`: CBO's incomes of the year, today's
law of the year, and who itemizes under it.

1. **Who gives, and how much.** For each class of income the IRS's Table 2.1 for 2023 has the itemizers who deduct
   gifts and what they deduct. That share of a class's itemizers gives. Their gifts are the same part of their other
   deductions as in the class: 40% between $200,000 and $500,000, 46% up to $1 million, 54% to 72% above.
2. **The ceiling.** Nobody's gifts are more than 60% of their income. What the curve puts above that goes to the
   other itemizers of the same group in proportion, so the number of itemizers and the total of their lists stay
   the IRS's. The two option checks get the same ceiling.
3. **What the gifts save.** A return's tax without its gifts, less its tax with them. The tax has the lower rates on
   gains, the minimum tax, the limit in the top bracket and the floor of 0.5%. A return that would take the
   standard deduction without its gifts saves only the part above it.
4. **The limit.** Where the gifts save more than 28% of what is deducted, the return pays the difference. It
   switches to the standard deduction where that is cheaper then.
5. **People give less.** For a return at the limit the last dollar given costs 72 cents and no longer 63 to 68. Giving
   falls by half a percent for each percent that it gets dearer, the middle value that the Congressional Research
   Service uses for this very reform (R40518, p. 27). It is the source that the page has today. Each dollar that is
   not given is taxed at the 28% that it would have saved.
6. **When it arrives.** 60% in the fiscal year of the same number and 40% in the next, as for the other deductions.

**"Who pays"** comes from the household file, as on the pages about state and local taxes and mortgage interest,
with the limit worked out in the same way: the family's tax without its gifts, less 28% of them, if that is more
than its tax today. The same calculation gives the overlaps in Build, whose present rule charges every gift at the rate
of the last dollar, and how much less people would work, which the page does not count today.

**What stays out.** The deduction of up to $1,000 of gifts for people who do not itemize is not touched. Giving
before the limit begins is not counted, and neither is the lower limit of 30% of income for gifts of shares.

**Assumptions, and no others:**

- Gifts are the same part of every giver's list within a class. I found no table of how unequal gifts are. I will
  also run the page with gifts that have nothing to do with the size of a list, and write down the difference.
- Everybody in a class has the class's share of gains. Somebody who lives on gains alone saves 20 cents on a dollar of
  gifts, so the limit takes nothing from them. The score is too high by what such people give. No table shows it.
- Giving responds by 0.5, and equally in every year.

## 3. What I looked for and did not take

- **A published score.** I searched again. The Committee for a Responsible Federal Budget printed $75 billion over
  2014 to 2023 for this limit in December 2013, as a rough estimate from data of 2006. Its article of October 2026
  names the limit and gives no amount. The Tax Policy Center's paper of October 2026 on the new rules has no score
  of one. Penn Wharton has limits of 32% and 24% on all itemized deductions ($110.4 billion and $475.3 billion
  over 2026 to 2035), Tax Foundation one of 28% ($169.0 billion over 2027 to 2036).
- **The Joint Committee's costs of the deduction** (JCX-56-26, December 8, 2026). They are a check and set nothing.

## 4. The comparison

The row `cap_charitable` keeps its figure, $200 billion, because it is one of the ids in `validation/holdout.py` that
keep their targets. I still know no document that prints it. Its amount is no longer chosen to reach the figure, so
the row leaves the tuned ones and becomes a real-policy check, as the rows on the 2017 law did when their module
began to work that law out. Whether rows without a published figure should stay in the averages at all is a
question that waits for the owner (pull request #410). Until then this one counts, and its gap makes the average of
the real-policy checks worse.

## 5. What I expect

Ten-year amounts in billions of dollars, minus lowers the deficit. Worked out by hand from the gifts of 2026: about
$122 billion above the floor from $1 million up at 7 cents, $22 billion between $500,000 and $1 million at less than
5 cents, and a few billion below that.

| | Now | Expected |
|---|---|---|
| The page, fiscal 2026 to 2035 | −168.8 | −112 to −155 |
| The same with economic feedback | −220.2 | −140 to −212 |
| Tax year 2026 before people respond | 12.5 | 8.4 to 11.4 |
| People's response, as a share of that | 22.1% | 21% to 25% |
| Returns that pay more in 2026 | not given | 1.0 to 1.9 million |
| The row `cap_charitable`, beside 200 | 15.6% under | 22% to 44% under |
| Option check: end all itemized deductions, CBO −1,242.1 | −1,203.8, 3.1% under | −1,320 to −1,430, 6% to 15% over |
| Option check: limit them to 22%, CBO −711.2 | −408.4, 42.6% under | −450 to −515, 28% to 37% under |
| Changes to deductions and exclusions, 4 checks | 15.0% | 12% to 17% |
| All option checks | 8.7% over 54 | 8.5% to 8.9% over 54 |
| Real-policy checks | 26.3% over 75 | 26.2% to 26.6% over 76 |
| Tuned to match | 10.6% over 11 | 10.1% over 10 |
| One amount left out at a time | 42.3% over 18, 57.8% for the 4 with a typed amount | 42.0% to 43.3% over 18, about 68% for 3 |

So one option check gets worse and the other better, both because more of the largest lists count.

**"Who pays" in 2026**, share of the whole:

| Income | Now | Expected |
|---|---|---|
| $1 million and more | 91.2% | 82% to 93% |
| $500,000 to $1 million | 8.8% | 6% to 13% |
| $200,000 to $500,000 | 0% | 0.5% to 6% |
| The fifth with the highest incomes | 100% | 99.5% to 100% |

The household file's own total for 2026, before it is scaled to the score: $7.5 billion to $12.5 billion. Hours worked
by 2035: 0 to −0.02%. The pages that count no change in work become 38.

**Build**, this page's overlap as a share of the other page: mortgage interest −1.5% now, −1% to −3%; the end of the
SALT cap −1.0%, −0.5% to −2.5%; the end of the SALT deduction −0.6%, −0.2% to −2%; the $40,000 cap kept 0.1%, −0.5%
to 0.5%; the 39.6% rate 4.1%, 3.3% to 5.5%. No other page moves.

**The deduction itself beside the Joint Committee**:

| | Joint Committee | Expected here |
|---|---|---|
| Cost to the income tax of people, fiscal 2026 to 2030 | $406.7B, with the deduction for people who do not itemize, which is about $35B | $285B to $365B for people who itemize |
| The part of people with $1 million and more, calendar 2026 | $42.8B on 861,000 returns | $37B to $47B |
| From $500,000 to $1 million | $8.7B on 1,830,000 returns | $5.5B to $9.5B |

The Joint Committee's incomes are wider than adjusted gross income, so its classes hold more people.

## 6. Signs of a mistake

- The same limit on gifts alone raises more than on all itemized deductions.
- A limit of zero does not take away exactly what the deduction is worth.
- Anybody pays whose tax rate is 24% or less and who does not owe the minimum tax.
- A simulation that draws each return's list and gifts is more than 2% away.
- The gifts deducted in 2023 are more than 3% from the IRS's total in any class from $200,000 up.
- The cost of the deduction for people with $1 million and more is a quarter or more away from the Joint Committee's.
- A page other than this one, or a comparison other than the three above, moves.

## 7. Steps

1. This plan.
2. The ceiling and the gifts, with their tests. The ledger and the record of the row.
3. "Who pays", work and Build.
4. The texts: the page's limits, `docs/METHODOLOGY.md`, the gap notes, the changelog, one entry in the list of
   corrections for the page's amount, the roadmap.
5. The export, the outcome here, and a second reader for the code.
