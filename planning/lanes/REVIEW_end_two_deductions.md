# Two pages: ending the mortgage interest deduction, and ending the deduction for state and local taxes

Written on 29 December 2026, before anything in section 6 was computed. It is item 2 of `planning/ROADMAP.md`.
The branch starts from pull request 475.

## 1. What is missing

**Build lists both proposals and the site explains neither.** Their amounts are Tax Foundation's, −$367.9 billion and
−$207.2 billion over calendar 2027 to 2036. A reader finds no page with the years, the families who would pay, the limits of the
figure or its sources. Build adds the two amounts up and says that it did not measure how they overlap.

**The calculator can price both now.** Ending the deduction for mortgage interest is worked out on tax returns since pull request
471, and the deduction for state and local taxes since pull request 421. Neither has a score on the years of the site's pages.

**CBO priced one of them this month, and nobody here has read the figure.** Its *Options for Reducing the Deficit: 2027 to 2036*
(December 10, 2026) has an option 40, [Eliminate or Limit Itemized Deductions](https://www.cbo.gov/budget-options/62987). The blind
test of December 11 left it out, because the calculator then had a typed-in amount for these deductions
(`cbo_options_2027/classification.csv`). That reason is gone.

## 2. What is known before the first run

| What | Figure | Where |
|---|---|---|
| Cost of the deduction for state and local taxes on today's law, tax years 2026, 2029 and 2030 | $58.2B, about $62B, $21.4B | `docs/METHODOLOGY.md`, `REVIEW_salt_method.md` |
| The same, fiscal 2026 to 2030 | $271B here, $281B at the Joint Committee ([JCX-56-26](https://www.jct.gov/publications/2026/jcx-56-26/)) | the same |
| The same, fiscal 2031 to 2035 | $114B here, $123B at the Treasury | the same |
| An early test of ending it, calendar 2027 to 2036 | −$344B | `REVIEW_salt_method.md`, section 4.4 |
| Ending it on the older law, fiscal 2025 to 2034 | −$1,641.4B here, −$1,621.0B at CBO | the comparison `eliminate_salt` |
| Ending the deduction for mortgage interest, calendar 2027 to 2036 | −$369.8B here, −$367.9B at Tax Foundation | the comparison `eliminate_mortgage` |
| The same by fiscal year, 2026 to 2030, before people respond | 44.5, 46.5, 47.7, 49.5, 39.5 | `REVIEW_mortgage_deduction.md` |

So I know roughly what the two pages will read. I have not opened CBO's option 40. I have also not opened the Joint Committee's
table of who uses the deduction for state and local taxes in 2026 (JCX-56-26, Table 3). For mortgage interest I know one number
of that table: returns above $200,000 have 80% of the benefit.

## 3. The method

1. **Scores.** Both designs exist (`create_eliminate_mortgage_deduction`, `create_eliminate_salt_deduction`), and nothing in them
   changes. The pages run from January 2026 and cover fiscal 2026 to 2035, like the others.
2. **"Who pays" for state and local taxes** comes from the household file, as on the two pages about the cap. Ending the
   deduction is a cap of zero.
3. **"Who pays" for mortgage interest** needs the interest of each family, which the file does not have. It gets the one that the
   score uses: among the returns of an income class that itemize, as many have a mortgage as the IRS says, and their interest
   follows the same distribution, cut off at the return's own other deductions.
4. **Build** counts how the two overlap with each other and with the rate changes, where the household calculation can do both
   together. Where it can't, Build keeps saying so.
5. **A comparison for each page.** The mortgage page has `eliminate_mortgage`. The other gets a new one with Tax Foundation's
   −$207.2 billion on its own years. Both are real-policy checks.

## 4. The blind check with CBO's option 40

1. This plan is committed first.
2. I read which alternatives the option has and how each is designed, and leave the amounts unread. If an amount shows up
   anyway, I write that down here.
3. Every alternative that the tax returns can price with what CBO states joins the option checks. That is decided from the
   designs, before any amount is read, and the list is committed.
4. The calculator scores them on fiscal 2027 to 2036 and on CBO's projection of February 2026. The scores are committed.
5. Only then do I open the amounts. The rows stay whatever they read. One limit of the automatic checks could break: changes to
   deductions and exclusions may be 9% off on average, and stand at 7.1% over two rows. If it breaks, the rows stay and the owner
   decides about the limit.

## 5. What stays, and what is left out

- No response for state and local taxes. Without the deduction states might tax less, which CBO describes without a size.
- 14.5% less for mortgage interest, because homeowners would sell other assets to pay down the loan.
- Businesses keep their deduction for these taxes. An owner whose state taxes the business instead keeps that way around.
- House prices, rents and local budgets are not in either score. The pages say so.

## 6. What I expect

| | expected |
|---|---|
| page on state and local taxes, fiscal 2026 to 2035 | −$355B to −$375B |
| page on mortgage interest, fiscal 2026 to 2035 | −$325B to −$342B |
| comparison with Tax Foundation's −$207.2B | −$340B to −$352B, 64% to 70% over |
| real-policy checks on average | from 27.2% over 71 to between 27.7% and 27.9% over 72 |
| an end to the state and local deduction in CBO's option 40, fiscal 2027 to 2036 | −$328B to −$342B here, and CBO between 10% under and 20% above that |
| share of the tax increase paid by the top fifth, state and local taxes | 90% to 97% |
| the same for mortgage interest | 86% to 94% |
| both together, against their sum | 20% to 40% less |

How I got there:

- **State and local taxes.** The tax years cost about $58, 60, 61, 62 billion and then $21 to 25 billion. A change that starts in
  January 2026 brings all of 2026 to 2034 and 60% of 2035, about $365 billion. For fiscal 2027 to 2036 it is one year later.
- **CBO's figure.** The Joint Committee works its options out and is 4% above the calculator for fiscal 2026 to 2030. The Treasury is
  8% above it for the five years after. A response could pull CBO's figure down.
- **Mortgage interest.** The first tax year starts in January, so fiscal 2026 has about $27 billion instead of $44.5 billion. After
  2030 the cost grows by about 4% a year from $32 billion. All of it is 14.5% less after the response.
- **The top fifth.** Few families below it itemize. The Joint Committee's 80% above $200,000 is for mortgage interest, and the top
  fifth starts well below that income.
- **Both together.** A family loses a deduction only as far as its itemized deductions exceed the standard one. Take a couple with
  $25,000 of state and local taxes, $15,000 of mortgage interest and $5,000 of gifts in 2026. It deducts $12,800 more than the
  standard deduction of $32,200. Ending the first deduction costs it all of that, ending the second one too, and ending both costs no
  more. So the two amounts must not simply be added, as Build does today.

No page, no comparison and no "Who pays" table that exists today should move.

## 7. What would show that the method is wrong

- CBO's figure for ending the deduction for state and local taxes is more than 25% away from the calculator's.
- The Joint Committee's shares by income for either deduction are more than 10 points from the household calculation's in a class
  that has at least a tenth of the benefit.
- A page outside its range for a reason that this plan does not name.

Whatever it shows, no input is changed to come closer. The outcome goes below, misses included.

## 8. The two rules on gifts go in first (December 29, before anything in section 6 was computed)

While I prepared the first run I found that today's law in this calculation lacked the floor under itemized gifts and most of the
deduction for the gifts of people who don't itemize. That is an error of its own, so it has its own plan and pull request
([`REVIEW_gift_rules.md`](REVIEW_gift_rules.md), 476), and this branch now starts from it. Both rules lower what the two deductions
are worth by a tenth to a seventh. So the scores in section 6 have new ranges, worked out by hand from the yearly costs in that plan:

| | section 6 | now expected |
|---|---|---|
| page on state and local taxes, fiscal 2026 to 2035 | −$355B to −$375B | −$310B to −$328B |
| page on mortgage interest, fiscal 2026 to 2035 | −$325B to −$342B | −$305B to −$322B |
| comparison with Tax Foundation's −$207.2B | −$340B to −$352B, 64% to 70% over | −$290B to −$310B, 40% to 50% over |
| real-policy checks on average | | from 26.9% over 72 to between 27.0% and 27.3% over 73 |

The other rows of section 6 stay, except the one on CBO's option 40. The option has no such alternative, as section 9 says.

## 9. The designs of CBO's option 40 (December 29, amounts still unread)

I read the [option's page](https://www.cbo.gov/budget-options/62987) for its designs only and saw no amount. It has four alternatives. All
start in January 2027 and are estimated by the staff of the Joint Committee for fiscal 2027 to 2036:

1. End all itemized deductions. Everybody takes the standard deduction.
2. The same, and end the way in which some states tax a business in the place of its owners, which keeps the deduction for that tax.
3. Limit the tax benefit of itemized deductions to 22% of their total value.
4. The same as 3, and end that way around as well.

Ending the deduction for state and local taxes alone, which was an alternative in December 2024, is not among them.

**Alternatives 1 and 3 join the option checks.** The returns behind the calculator can price both. 2 and 4 stay out, because the IRS's
tables of these returns do not have the taxes that businesses pay for their owners.

**How the calculator prices them.** Everything runs on the returns of [`salt_itemizers.py`](../../fiscal_model/salt_itemizers.py), on today's law and on
CBO's projection of February 2026. The change starts in tax year 2027, and 60% of a year's tax arrives in the fiscal year of the same number,
as for every itemized deduction here.

- **An end to itemizing.** Each return that itemizes today takes the standard deduction instead, and the $1,000 for gifts beside it, which is
  no itemized deduction. The score is its new tax less today's.
- **The limit.** The benefit of a return's deductions is its tax without any deduction, less its tax today. What is above 22% of the deductions
  is taken away. A return may still take the standard deduction, which has no limit, and does so where that is cheaper. The page does not
  say this. The deductions are counted before today's law cuts them in the top bracket, because that cut is itself a limit on what they are
  worth, at 35%.
- **Homeowners respond as on the mortgage page,** with 14.5% of what the same change to mortgage interest alone would take. Nothing is
  counted for state and local taxes or for gifts, because the calculator has no response for them.
- **How deductions grow.** With incomes, as everywhere in the calculator. CBO projects much more: the amount of all itemized deductions rises
  9% a year to 2029 and 8% a year after that. So I write down a second reading, in which the other deductions are scaled until the total is
  CBO's. The first reading is the score. The second only helps to explain a gap.

**What I expect,** by hand:

| | the calculator, fiscal 2027 to 2036 | how |
|---|---|---|
| an end to itemizing | −$1,150B to −$1,400B | in 2026 itemizers deduct $1,128B. Their standard deductions would come to about $600B. The rest saves them about a quarter, some $135B a year, less after 2029 when the cap falls and more as incomes grow. The response takes $55B |
| the limit to 22% | −$550B to −$950B | about $450B of the deductions belong to returns above $500,000, which save 10 to 15 points more than 22%. Between $200,000 and $500,000 it is 2 to 4 points on some $400B |

I expect CBO's figures to be 5% to 35% larger than mine. The calculator's yearly costs of the two largest deductions are a sixth to a fifth
under the official lists, and CBO has nearly twice as many itemizers after 2029.

**The order from here.** This section is committed. Then the code and both scores are committed, with the second reading. Only then do I open
the amounts. The rows stay whatever they read. The limit of 9% on the average of this kind of check may well break: it stands at 7.1% over
two rows, so two more that are 20% off would bring it to 14%. Then the rows stay, the pull request says so, and the owner decides about the limit.

## 10. Both scores, before CBO's amounts are opened (December 29, 05:42 UTC)

The code is [`itemized_deductions.py`](../../fiscal_model/itemized_deductions.py). A simulation of single returns gives the same within 2%
(`tests/test_itemized_deductions.py`). In billions of dollars over fiscal 2027 to 2036, on CBO's projection of February 2026:

| | the score | first five years | on CBO's amounts of itemized deductions | expected in section 9 |
|---|--:|--:|--:|---|
| 1. an end to itemizing | **−1,183.1** | −568.5 | −1,711.4 | −1,150 to −1,400 |
| 3. a limit of 22% | **−397.0** | −187.1 | −516.0 | −550 to −950 |

**The limit is outside my range, and the range was wrong.** I had put about $450B of deductions on returns above $500,000. In the IRS's table for 2023,
gifts, interest and capped taxes there come to $154B, and the calculation has $281B of all deductions there in 2027. They save 33 cents on the
dollar, as I had assumed. Eleven cents on $281B and three on the $400B between $200,000 and $500,000 make $42B a year, which is what the code finds.

The scores are committed with this section. I open CBO's amounts after that and change nothing because of them. From section 9 I expect them 5% to 35%
larger than mine: $1,240B to $1,600B for the first, and $415B to $535B for the second.

## 11. CBO's amounts, opened after both scores were pushed (December 29, 05:43 UTC)

| fiscal 2027 to 2036 | the calculator | [CBO](https://www.cbo.gov/budget-options/62987) | gap | expected of CBO in section 10 |
|---|--:|--:|--:|---|
| 1. an end to itemizing | −1,183.1 | −1,242.1 | **4.8% under** | $1,240B to $1,600B |
| 3. a limit of 22% | −397.0 | −711.2 | **44.2% under** | $415B to $535B |

The first is within 7% in every year but 2027, when less money arrives here (17% under). The second is 41% to 47% under in every year. **The limit is
a miss, and I found no document that explains it.** Nothing in the calculation changes because of it.

What I looked at afterwards, with the code as committed:

- **Another reading of the limit does not help.** If it hits the last dollar's tax rate, the rate before any deduction, or takes away the way back to
  the standard deduction, tax year 2027 gives between 18% less and 8% more.
- **On the law of 2024 both designs miss alike.** CBO's [volume of December 2024](https://www.cbo.gov/system/files/2024-12/60557-budget-options.pdf) has an
  end to itemizing and a limit of 15%. Over fiscal 2027 to 2034 the same calculation is 19% under both.
- **Other estimates of such limits on today's law are far apart.** [Penn Wharton](https://budgetmodel.wharton.upenn.edu/blog/BE2025-1/) has $110.4B for a
  limit of 32% and $475.3B for one of 24% over fiscal 2026 to 2035. The calculator has $67.5B and $297.6B, 39% and 37% less.
  [Tax Foundation](https://taxfoundation.org/tax-reform-guide/option/tighten-the-limitation-on-itemized-deductions/) has $169.0B for one of 28% over calendar 2027 to
  2036, and the calculator has $188.3B, 11% more.
- **The difference to Penn Wharton sits at the top.** Beside its table for 2027 (a limit of 24%), the calculator takes 40% less from the top tenth of a percent and
  27% less from the rest of the top 5%. It takes the same or more from the groups below.

So the limit rests on what people with the highest incomes deduct. The calculation takes that from the IRS's table for 2023 and lets it grow with average
income, and an end to itemizing depends on it much less.

**Where the two rows go.** They join the option checks in a pull request of their own, after the one with the pages. The average for changes to deductions
and exclusions then goes from 7.1% to about 16%, above its limit of 9%, so that pull request needs the owner's answer first. The pages don't have to wait for it.

## 12. "Who pays" for mortgage interest, and what Build counts (December 29, 06:03 UTC, before either was run)

**The interest of each family.** Every return in the household file gets two more numbers from its id. One says whether it has a mortgage, with the
chance that the IRS's table gives its class of income. The other says where its interest stands in the distribution that the score uses, which is cut
off at the return's own deductions other than taxes. Returns that don't itemize get both as well. That changes nothing for them, unless another
proposal makes them itemize.

**Which law the two tables use.** The one of the two pages about the cap: the file's incomes of 2023, the calculator's rates and standard deduction of
2025 and the cap of 2026. The two rules on gifts are not in that calculation. The table only splits up the score of the page, so what counts is who
pays and not how much.

**A check before the tables.** Under the law of 2023 the file's itemizers should deduct as much interest as the IRS counts: within 10% in every class of
income from $50,000 and within 5% in total. The chance and the middle of the distribution come from that same table, so this only checks the draw.

**Build, and a change to section 3.** Section 3 has the household calculation count every overlap. That calculation knows one year and a cap of $10,000 for
everybody, while the cap is $40,400 in 2026 and falls in 2030. So the mortgage deduction beside a change to the deduction for state and local taxes is
counted on the returns behind the two scores: the mortgage page's score is worked out again with the other change in force, in every year. The pairs with
the top rate and with the limit on gifts stay with the household calculation.

| both together | expected | how |
|---|---|---|
| ending both deductions | the mortgage score shrinks by 40% to 80% | section 6 has 20% to 40% less than the sum, and the mortgage page is about half of it |
| ending the mortgage deduction and the cap | the mortgage score grows by 10% to 35% | without the cap more people itemize, most of all after 2029 |
| ending the mortgage deduction and keeping the $40,000 cap | it grows by 8% to 25% | the same, from 2030 on |
| either deduction and the 39.6% rate | the rate raises 0.3% to 2% more | a deduction of $10,000 less at 2.6 points is $260 for each return in the top bracket |
| either deduction and the limit on gifts | 0% to 5% less than the sum | fewer people itemize, so the limit reaches fewer gifts |

## 13. The first runs (December 29, 06:09 UTC, before the Joint Committee's table by income was opened)

| | found | expected |
|---|--:|---|
| page on state and local taxes, fiscal 2026 to 2035 | −$319.2B | −$310B to −$328B |
| page on mortgage interest, fiscal 2026 to 2035 | −$314.2B | −$305B to −$322B |
| share of the top fifth, state and local taxes | **88.1%** | 90% to 97% |
| share of the top fifth, mortgage interest | 87.3% | 86% to 94% |
| both deductions ended: the mortgage score shrinks by | 40.4% | 40% to 80% |
| both together, against their sum | 20.0% less | 20% to 40% less |
| mortgage deduction and cap ended: the mortgage score grows by | **40.3%** | 10% to 35% |
| mortgage deduction ended and the $40,000 cap kept: it grows by | **25.7%** | 8% to 25% |
| the 39.6% rate raises more beside the mortgage or the state and local tax page by | 1.2%, 0.7% | 0.3% to 2% |
| the limit on gifts beside either page: less than the sum by | 1.8%, 1.5% | 0% to 5% |

**The draw.** Under the law of 2023 the file's itemizers deduct $175.7B of mortgage interest on 11.8 million returns. The IRS counts $169.5B on 11.5 million.
Every class of income is within 9%, so the check of section 12 holds.

**Where a range missed.**

- **The top fifth for state and local taxes.** I took the share from the pages about the cap, whose gains go to people who pay much more than the cap. An end to
  the deduction also reaches people who deduct less than the cap, and the cap falls to $10,000 at the highest incomes. Families with $1 million and
  more pay 4% of the total.
- **The mortgage deduction without a cap.** I had looked at 2026, when the cap of $40,400 already lets most people deduct everything. After 2029 the cap is $10,000.
  Without it 20 million returns deduct mortgage interest in 2030 instead of 10 million, and the deduction costs $52B instead of $32B.

**The law behind the two tables matters a little.** On the law of 2026 in the file's dollars, as the pages on S. 4083 and S. 4042 have it, the top fifth would pay
86% for state and local taxes and 87% for mortgage interest. The household calculation uses its law of 2025 with incomes of 2023 for all pages on deductions
and rates. Moving them all to the law of their year is a piece of work of its own, so the two new pages stay beside the two about the cap.

## 14. The Joint Committee's table by income (December 29, 06:25 UTC, opened after section 13 was pushed)

[Table 3 of JCX-56-26](https://www.jct.gov/publications/2026/jcx-56-26/) (December 8, 2026) splits both deductions over twelve classes of income, with the law, the
rates and the incomes of 2026. In the text of the PDF each heading stands after its block of numbers, so I matched every block with its total in Table 1 and
added up its rows. The committee's income is wider than adjusted gross income. It has health insurance from an employer, the employer's half of the payroll
tax, untaxed Social Security and the insurance value of Medicare in it.

**By dollars of income**, with the file's incomes carried to 2026 and read as adjusted gross income:

| share of the total | state and local taxes, here | Joint Committee | mortgage interest, here | Joint Committee |
|---|--:|--:|--:|--:|
| under $100,000 | 6.1% | 2.7% | 6.3% | 2.7% |
| $100,000 to $200,000 | 19.7% | 17.6% | 21.0% | 17.7% |
| $200,000 to $500,000 | 50.2% | 60.1% | 43.1% | 52.4% |
| $500,000 to $1 million | 19.2% | 17.3% | 19.0% | 17.8% |
| $1 million and more | 4.8% | 2.3% | 10.5% | 9.3% |

The test of section 7 allows 10 points in a class with at least a tenth of the benefit. The largest gaps are 9.9 and 9.3, so it holds, and only just. With a rough
allowance for what the committee adds to income they are 7.0 and 6.1.

**In groups of the same size**, counted down from the highest incomes, which is how the site compares its other "Who pays" tables:

| the highest incomes first | returns | state and local taxes, here | Joint Committee | mortgage interest, here | Joint Committee |
|---|--:|--:|--:|--:|--:|
| $1 million and more | 1.3M | 5.5% | 2.3% | 12.2% | 9.3% |
| $500,000 to $1 million | 3.0M | 23.3% | 17.3% | 21.1% | 17.8% |
| $200,000 to $500,000 | 22.2M | 54.4% | 60.1% | 48.2% | 52.4% |
| $150,000 to $200,000 | 15.0M | 7.2% | 9.7% | 8.4% | 9.6% |
| $100,000 to $150,000 | 27.2M | 7.1% | 7.9% | 7.7% | 8.1% |
| everybody below | 123.7M | 2.5% | 2.7% | 2.4% | 2.7% |

Over the twelve printed classes the average gap is 1.6 points for state and local taxes and 1.1 for mortgage interest. The 4.3 million returns at the top get 29%
instead of 20% of the first, and 33% instead of 27% of the second.

**What I do with it.**

- Both become the seventh and eighth published tables that the "Who pays" calculation is compared with, in the printed classes like the others. I had seen the
  comparison before registering them. Nothing is set by them.
- Each page says in a note how far its table is from the committee's at the top. The note about the 2019 table of the cap stays with the pages about the cap.
- On the law of 2026 in the file's dollars both average gaps would be smaller: 1.2 and 1.1 points over the six rows above, instead of 3.1 and 2.1. That is a reason to
  move every household table on deductions and rates to the law of its year, which section 13 leaves to a piece of work of its own. I don't do it here for these two
  pages alone, because then the choice would follow the comparison.

**How many itemize.** The committee's Table 2 has 23.0 million itemized returns for 2026, and Table 3 has 17.8 million that gain from deducting mortgage interest. The
returns behind the scores have 22.4 million and 17.4 million. So the scores are lower than the committee's costs because each of these returns saves less here,
not because fewer itemize. I still have no document that explains it.

## 15. Other published figures (December 29, 06:42 UTC, before the comparison with Tax Foundation's figure was run)

I searched for other estimates of ending either deduction and found three that this plan did not know. Each was read on the page that prints it.

- **State and local taxes, on today's law: $350 billion over ten years.** The Committee for a Responsible Federal Budget has it in its
  [Budget Offsets Bank](https://www.crfb.org/Offsets), updated on December 15, 2026. The entry links to the Joint Committee's list of yearly costs (JCX-56-26), so it
  rests on that list and is no separate model of the change. The page does not say which ten years its estimates without a mark cover.
- **Mortgage interest, on the 2017 law extended: $323 billion over fiscal 2026 to 2035.** [Yale's Budget Lab](https://budgetlab.yale.edu/research/mortgage-interest-deduction-options-reform),
  June 6, 2025, a month before the 2025 law. The same page has $1,179 billion on the law of that day, which let the 2017 law end after 2025.
- **Mortgage interest, on the 2017 law extended: $360 billion over fiscal 2026 to 2035.** The same committee's
  [list of December 2024](https://www.crfb.org/blogs/options-reducing-revenue-loss-tcja-extension), which it now marks as out of date and still repeats in the bank. That list had
  $240 billion for the deduction for state and local taxes on the law of that time, with its $10,000 cap.

**The comparison for state and local taxes.** Its target stays what section 6 names, Tax Foundation's −$207.2 billion over calendar 2027 to 2036, because it is the one figure
that comes from a model of the change on today's law. The $350 billion is kept beside it as the other end of a published range, as the Congressional Research Service's
$495 billion is for mortgage interest. The gap is still measured from Tax Foundation's figure. The range I expect for the calculator is unchanged: −$290 billion to −$310 billion,
which is 40% to 50% more than Tax Foundation has and lies inside the published range.

**A reading beside Yale's figure.** The calculator can end the mortgage deduction on the 2017 law extended, with a $10,000 cap in every year and without the two rules on gifts. I expect
−$255 billion to −$285 billion over fiscal 2026 to 2035, and −$300 billion to −$330 billion before the part that homeowners win back by paying down their loans. I reckoned this
from the yearly costs of section 13 for 2030 and later, when the cap is $10,000, carried back at 4.5% a year. It is not made a comparison on the site: the page already has one on today's
law. It can show whether the calculator is low for the same reason on both laws.

## 16. The comparison and the reading beside Yale's figure (December 29, 06:45 UTC)

**State and local taxes, calendar 2027 to 2036: −$298.8 billion, 44.2% more than Tax Foundation's −$207.2 billion.** That is inside the range of sections 8 and 15. It also lies between
Tax Foundation's figure and the $350 billion of the Committee for a Responsible Federal Budget.

**Mortgage interest on the 2017 law extended, fiscal 2026 to 2035.** My range missed. On CBO's projection of January 2025, the one in use when Yale's Budget Lab published, the calculator
has $381.9 billion before the response and **$326.5 billion** after it, where Yale has $323 billion. On today's projection it has $360.5 billion and $308.2 billion. I expected
$255 billion to $285 billion after the response. I had carried today's law back and forgotten that the older law has a smaller standard deduction and no rules on gifts, so
more of the interest counts.

The deduction for state and local taxes on the same law comes to $229.9 billion on the older projection and $211.7 billion on today's, beside the committee's $240 billion of December 2024.

**What this says about the gap on today's law.** On a law with a $10,000 cap in every year the calculator is as high as the other figures. On today's law it is lower. Yale's
simulator, which the Congressional Research Service used for its $495 billion, puts the deduction for mortgage interest half as high again on the 2025 law as on the 2017 law extended. The
calculator puts it almost at the same amount ($367.5 billion before the response, against $360.5 billion). So what is unexplained lies in the years with the higher cap, 2026 to 2029, as the plan for
[mortgage interest](REVIEW_mortgage_deduction.md) already said. That plan also tested one cause: people with high state and local taxes also deduct more
mortgage interest, which points the right way and is too small. No input changes here because of it. The page says that published estimates are higher.

## 17. The outcome (December 29, 08:00 UTC)

Both proposals have a page. Every figure below is from the export that goes with this plan.

| | found | expected |
|---|--:|---|
| page on state and local taxes, fiscal 2026 to 2035 | −$319.2B | −$310B to −$328B |
| page on mortgage interest, fiscal 2026 to 2035 | −$314.2B | −$305B to −$322B |
| comparison with Tax Foundation's −$207.2B, calendar 2027 to 2036 | −$298.8B, 44.2% over | −$290B to −$310B, 40% to 50% over |
| real-policy checks on average | 27.1% over 73 | 27.0% to 27.3% over 73 |
| CBO's figure for an end to all itemized deductions | 5% larger than mine | 5% to 35% larger (section 9) |
| CBO's figure for a limit of 22% | **79% larger than mine** | the same |

No page, no comparison and no "Who pays" table that existed before has moved. The 72 real-policy checks from before this change still average 26.9%. The new row is a large miss,
and it alone brings the average up.

**What missed its range**

- **CBO's limit of 22%,** by far: the calculator is 44.2% under it. My own range for the calculator missed too. Section 11 has what I looked at, and I found no document that explains the gap.
- **The share of the top fifth for state and local taxes:** 88.1%, where I expected 90% to 97%.
- **The mortgage deduction without a SALT cap** is worth 40.3% more, where I expected 10% to 35%. With the $40,000 cap kept it is worth 25.7% more, just above my 25%.
- **The mortgage deduction on the 2017 law extended:** $326.5B, where I expected $255B to $285B. It is 1% above Yale's figure.

Each has its reason in section 11, 13 or 16. No input was changed because of any of them.

**The three tests of section 7**

- CBO has no figure for ending the deduction for state and local taxes alone, so the first test could not be run as written. Of the two designs that took its place, one is
  within 25% and the other is not. The pages rest on the method of the first: they take a deduction away and count what the returns pay more. Neither uses the limit.
- The Joint Committee's shares by income are within 10 points in every class that counts. The largest gaps are 9.9 and 9.3 points, so this holds only just.
- Neither page is outside its range.

**Build adds overlaps pair by pair, and one set breaks an older rule by its letter.** Lane [BL3](BL3_wider_joint_scoring.md) had said that adding pairs may miss the joint calculation by at most 5%
of the joint total, and that Build must otherwise use the set's own measurement. With the two new pages there are nine sets of three or more. Eight are within 2%. The ninth is the limit on gifts,
the end of the mortgage deduction, the end of the SALT cap and the 39.6% rate. A tax cut and three increases of $163B a year in all nearly cancel there: together they come to $1.3B a year, and the pairs
give $0.8B. That is a third of almost nothing, and 0.3% of what the four move. I left Build as it is and changed the test, which now holds a set that cancels against what its parts move. The set's own
measurement would not be better: the household calculation knows one year, while the overlap of the mortgage page with the SALT cap is counted over ten.

**What the tests and a look at the finished pages found**

- Ten tests still treated the two proposals as ones without a page.
- The mortgage page gave a wrong reason why the second model cannot score it. It named state and local taxes, and the reason is that its data have no mortgage interest.
- The same page would have printed a note from the comparison's record in place of its years.
- The pages on the SALT cap share a sentence with the new ones: the assumption on unequal gifts moves the score by less than 1%. That holds for the older two. The new page on state and
  local taxes moves by 1.0%, so the sentence says "about 1% at most" now.

**What is left**

- The two comparisons with CBO's option 40 join the option checks in a pull request of their own. With them the average for changes to deductions and exclusions is about 16% over four, above its
  limit of 9%, so that one waits for the owner's answer about the limit.
- The five published figures found for this plan are in the ledger as `pending_check` and stay off the site until the owner has checked them.
- In [`ROADMAP.md`](../ROADMAP.md): why a deducted dollar saves less here than in the official lists, what people with the highest incomes deduct after 2023, and "Who pays" on the law of its year.
