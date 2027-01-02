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

## 8. A change of the method after the first run (January 1, 2027, 21:42 UTC, before the second run)

**What the first run gave.** Worked out as in section 3, the page comes to −$102.2 billion over fiscal 2026 to 2035:
$87.0 billion from the limit and $15.1 billion because people give less. That is under my range of −112 to −155. The
deduction itself is where I expected it: it costs the income tax $350.8 billion over fiscal 2026 to 2030, and
$41.1 billion in calendar 2026 for people with $1 million and more, whom the Joint Committee has at $42.8 billion. So
the gifts and what they save are not the reason. The limit is.

**What was wrong with step 4.** It compared everything that a return's gifts save with 28% of all its gifts. A large
gift takes income out of the 35% bracket first, then out of lower ones, and for people who live on gains out of
income taxed at 20%. A gift can also stand in for the standard deduction, and that part saves nothing. In step 4 the
dollars that save little made up for the dollars that save 35 cents.

**What the limit says.** The page says 28 cents on the dollar, and the limit it takes up was proposed in the budgets
of 2009 to 2016. It reached the deductions that would otherwise reduce income in the brackets above 28%, dollar by dollar,
and the same way under the minimum tax (KPMG's summary of the proposals for fiscal 2017,
https://kpmg.com/content/dam/kpmg/pdf/2016/03/fy2017-chbo-minibook-final.pdf, p. 6; the Treasury's own text is on
p. 154 of its General Explanations for fiscal 2017). A bill of 2013 words it as deductions that may not reduce the
tax by more than they would in the 28% bracket (S. 277, 113th Congress, sec. 204,
https://www.govinfo.gov/bulkdata/BILLS/113/1/s/BILLS-113s277is.xml). The limit on deductions that is already law for the
top bracket counts from the top as well, and leaves the standard deduction out (26 U.S.C. 68(a)). CBO's option is
another design. It limits all itemized deductions to 22% "of their total value", and the two checks keep that.

**Step 4 now.** For a return that itemizes, the gifts come off after the other deductions. They are cut into equal
parts. Where a part saves more than 28% of itself, the return pays the difference, and nothing is given back for the
parts that save less. What a part saves is worked out on the itemized return, with the gains rates, the limit in the
top bracket and the minimum tax. The return takes the standard deduction where that is cheaper. Step 5 changes with it:
giving gets dearer only for a return whose last dollar saves more than 28%. The household file gets the same rule.

**What I expect now.**

| | First run | Range before | Range now |
|---|---|---|---|
| The page, ten years | −102.2 | −112 to −155 | −118 to −148 |
| With economic feedback | not run | −140 to −212 | −148 to −202 |
| The limit in tax year 2026, before people give less | $7.7B | $8.4B to $11.4B | $8.8B to $10.8B |
| What the response adds to it | 16% to 20% | 21% to 25% | 17% to 23% |
| Returns that pay more in 2026 | 2.0 million | 1.0 to 1.9 million | 2.0 to 2.9 million |
| The row beside 200 | 48.9% under | 22% to 44% under | 26% to 41% under |
| "Who pays" in 2026: $1 million and more | not run | 82% to 93% | 80% to 92% |
| $500,000 to $1 million | not run | 6% to 13% | 7% to 14% |
| $200,000 to $500,000 | not run | 0.5% to 6% | 1% to 7% |
| The household file's own amount for 2026 | not run | $7.5B to $12.5B | $8.5B to $13.5B |

The other ranges stay. Two more signs of a mistake: dollar by dollar the limit raises less than on all gifts
together, for any return, or the result moves by more than 0.5% when the gifts are cut into twice as many parts.

## 9. One more check, for the table of who pays (January 1, 2027, 21:52 UTC, before it was run)

The tables for ending the deductions for state and local taxes and for mortgage interest are each compared with the
Joint Committee's Table 3 for 2026 (JCX-56-26). The same table has the deduction for gifts (p. 37): 68.2 million returns save
$77.0 billion, and the 861,000 of them with $1 million and more save $42.8 billion. The household file had no check of its
gifts. So the deduction for gifts becomes the ninth published table: the tax of each family of 2026 without its gifts less
its tax today, for people who itemize and for people who do not.

It is a check of the gifts in the household file, not of the limit. No input changes because of it.

I expect an average gap of 0.4 to 1.5 share points and no class more than 5 points off. The file gives every family
that itemizes the average part of its class, while the IRS counts only some of them as givers, and the distribution of lists
ends at 60% of income. Both make the top class a little too low or too high by chance, and I can't say which.

## 10. Outcome (January 1, 2027, 22:55 UTC)

Section 11 corrects the response. With that the page has −$122.6B, and −$158.3B with economic feedback. What follows is
what stood before it.

Every range of sections 5, 8 and 9 that still stood held. In billions of dollars:

| | Before | Range | Result |
|---|---|---|---|
| The page, ten years | −168.8 | −118 to −148 | **−122.8** |
| With economic feedback | −220.2 | −148 to −202 | **−158.6** |
| The limit in tax year 2026, before people give less | 12.5 | 8.8 to 10.8 | 9.1 |
| What the response adds to it | 22.1% | 17% to 23% | 19.8% in 2026, 20.0% in 2035 |
| Returns that pay more in 2026 | not given | 2.0 to 2.9 million | 2.3 million |
| The row `cap_charitable`, beside 200 | 15.6% under | 26% to 41% under | 38.6% under |
| Option check: end all itemized deductions, CBO −1,242.1 | 3.1% under | 6% to 15% over | 9.7% over, −1,362.3 |
| Option check: limit them to 22%, CBO −711.2 | 42.6% under | 28% to 37% under | 33.8% under, −471.1 |
| Changes to deductions and exclusions, 4 checks | 15.0% | 12% to 17% | 14.4% |
| All option checks, 54 | 8.7% | 8.5% to 8.9% | 8.7% |
| Real-policy checks | 26.3% over 75 | 26.2% to 26.6% over 76 | 26.5% over 76 |
| Tuned to match | 10.6% over 11 | 10.1% over 10 | 10.1% over 10 |
| One amount left out at a time, 18 policies | 42.3% | 42.0% to 43.3% | 43.0% |
| The 3 of them with a typed amount (4 before) | 57.8% | about 68% | 68.2% |
| "Who pays" in 2026: $1 million and more | 91.2% | 80% to 92% | 88.0% |
| $500,000 to $1 million | 8.8% | 7% to 14% | 9.6% |
| $200,000 to $500,000 | 0% | 1% to 7% | 2.5% |
| The household file's own amount for 2026 | not run | 8.5 to 13.5 | 8.6 |
| Hours worked by 2035 | not counted | 0 to −0.02% | −0.004% |
| Overlap with the 39.6% rate, as a share of that page | 4.1% | 3.3% to 5.5% | 4.7% |
| With the end of the SALT cap | −1.0% | −0.5% to −2.5% | −0.8% |
| With the end of the deduction for mortgage interest | −1.5% | −1% to −3% | −1.7% |
| With the end of the deduction for state and local taxes | −0.6% | −0.2% to −2% | −0.9% |
| With the $40,000 cap kept | 0.1% | −0.5% to 0.5% | 0.0% |
| The ninth table of who pays, average gap | none | 0.4 to 1.5 points, none above 5 | 0.9 points, 2.9 at most |

The $200B is in no document, so the gap of 38.6% says little about the calculation. The deduction itself comes near the Joint
Committee's figures: $350.8B over fiscal 2026 to 2030 for people who itemize, $41.1B in 2026 for people with $1 million and
more (the Joint Committee has $42.8B) and $7.0B from $500,000 to $1 million ($8.7B).

**The signs of a mistake.** None showed. On gifts alone the limit raises $122.8B over fiscal 2026 to 2035, and on all itemized
deductions $210.9B. A limit of zero takes what the deduction is worth, $66.7B in 2026. A simulation that draws each return
on its own has $9.12B for the limit, $1.81B for the response and 2.2 million returns in 2026, where the calculation has
$9.09B, $1.80B and 2.3 million. The gifts deducted in 2023 are within 0.4% of the IRS's in every class. Counting all gifts
together raises 14% less than counting each dollar. Cutting the gifts into 400 parts moves the limit by 0.1%.

**What I did not foresee.**

- Eight equal parts, as section 8 first meant them, were too coarse. The gifts are cut where income leaves the brackets above
  the limit, which needs three parts.
- Section 2 says that the last dollar given costs 63 to 68 cents today. For most of those who would pay more it is 65 or 68,
  because the top bracket saves 35 cents and not 37. For one in fifteen of them it is 58 to 61, where the exemption of the
  minimum tax shrinks.
- The error ranges on the pages about ending the deductions for state and local taxes and for mortgage interest moved a
  little with the four checks. The accuracy limit of that class of checks goes from 19% to 18%, as its rule gives.
- No page takes its table of who pays from the IRS's classes of income alone any more. This one was the last.

**The ceiling on the SALT pages.** They don't have it. With it today's deduction for state and local taxes would cost 0.5%
more in 2026 and 1.2% more in 2031, and ending the cap would cost 0.1% to 0.3% less. That is on the
[roadmap](../ROADMAP.md).

**The records.** `cap_charitable` is a real-policy check now. Its note is a new draft, because the old one explained an
amount that is gone. The list of corrections has ERR-2027-007. A second search on January 1, 2027, found no document with
a score of this limit for gifts alone, but for a rough $75B over 2014 to 2023 from the Committee for a Responsible Federal
Budget, which the page already quotes.

## 11. A second reader's ten findings (January 1, 2027, 23:29 UTC, before the next run)

Gemini read the branch at `2ab8ccef`, the code and the texts, and worked out 2026 with a calculation of its own: $9.160B for
the limit, $1.807B for the response and 2.195 million returns, where this one has $9.088B, $1.800B and 2.3 million. It lists
ten findings. I checked each against the code.

| | Finding | What I do |
|---|---|---|
| 1 | A limit written by hand in the Python package, without naming its unit, gets the response of a limit in dollars, which makes it smaller instead of larger | Correct it. A limit on what a dollar may save is always one in that unit |
| 2 | Ending the deduction for gifts by hand still adds up a typed $70B a year, though two comments say that no reform of gifts has a typed amount | Correct it. It is the same calculation with a limit of zero. Limits in dollars keep the amount on file, and the comments say so |
| 3 | The household calculation cuts a family's gifts where income leaves the ordinary brackets above the limit and doesn't look at the zone of 39% to 42% in the minimum tax. That leaves out $0.02B over ten years at 28%, and a quarter of the amount at a limit of 35% | Say so in the code. No page has such a limit |
| 4 | The response taxes gifts that save nothing: those of returns that take the standard deduction under the limit, and the part under the floor | Correct it. The tax after people give less can't be above the tax with the standard deduction, and only deducted dollars count |
| 5 | The ceiling of 60% of income also cuts the lists of people who give nothing, and the floor and the deduction beside the standard one are averages of a group | Say so. The ending of all itemized deductions would be 0.9% higher without the first, and the second adds 45,000 returns in 2026 and 0.1% of the amount |
| 6 | In the household file a family's gifts can be larger than what is left of its list when the deduction for mortgage interest ends too (7,300 families) | Correct it. Gifts count up to what is left |
| 7 | The overlaps with the three pages on state and local taxes come from the household file, while the scores of both sides come from tax returns | Correct it, in the way that the page on mortgage interest has: the limit is scored again with the other change in force |
| 8 | A helper that adds up ten years uses the first year's share of the response in every year ($0.07B) | Correct it. No page uses it |
| 9 | The older app's list says that its second model can score this page, and the model then refuses. The pages on state and local taxes and on mortgage interest have had the same fault | Correct it for all five |
| 10 | Twelve sentences that are old, unclear or say less than they should | Correct them |

Section 8 also cites section 3 for the method, which is section 2.

**What I expect.** Finding 4 takes $0.15B to $0.30B off the page over ten years: −$122.8B becomes −$122.5B to −$122.7B, and
with economic feedback −$158.6B becomes −$158.1B to −$158.5B. The response adds 19.5% to 20.0% to the limit, `cap_charitable` ends
38.5% to 38.9% under $200B, and no other comparison moves. The shares of who pays stay as they are. Finding 7 moves Build's
overlaps and no page. With the end of the SALT cap the limit should raise $10B to $20B more than alone, with the end of the
deduction for state and local taxes $5B to $20B less, and with the $40,000 cap kept up to $3B more. Ending the deduction for
gifts should raise $690B to $730B over fiscal 2026 to 2035. The overlap with the end of the deduction for mortgage interest
stays within 0.1 points of −1.7%.

**What came of it (January 1, 2027, 23:54 UTC).**

| | Expected | Result |
|---|---|---|
| The page, ten years | −$122.5B to −$122.7B | −$122.6B |
| With economic feedback | −$158.1B to −$158.5B | −$158.3B |
| What the response adds to the limit | 19.5% to 20.0% | 19.6% in 2026, 19.8% in 2035 |
| The row `cap_charitable`, beside 200 | 38.5% to 38.9% under | 38.7% under |
| Ending the deduction for gifts, which no page does | −$690B to −$730B | −$709.8B |
| The limit beside the end of the SALT cap | $10B to $20B more than alone | **$13.9B less**, 11.4% of this page |
| Beside the end of the deduction for state and local taxes | $5B to $20B less | **$3.3B less**, 2.7% |
| Beside the $40,000 cap kept | up to $3B more | $0.1B more |
| The overlap with the end of the deduction for mortgage interest | within 0.1 points of −1.7% | −1.7% |

Two expectations failed. In the first I had the sign wrong. Without a cap more of the people with high incomes pay the minimum
tax, where a dollar of gifts saves 26 or 28 cents, and the limit takes less from them or nothing. With the minimum tax left out
of the itemized return, four fifths of the fall in 2026 are gone. The household file has the same sign, with $9.2B. In the
second I had taken the fall for larger than it is.

With the low and the high response of giving the score is −$106.4B and −$134.2B. The simulation that draws each return agrees
with the corrected response within 1%. Finding 9 is about four pages and not five, because the page that keeps the $40,000 cap was
declined already: it changes nothing before 2030. Findings 3 and 5 stay as simplifications that the code and the methods
document name.
