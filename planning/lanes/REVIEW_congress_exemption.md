# No income tax on the first $46,000: the Working Americans' Tax Cut Act

**Date:** December 27, 2026. **Branch:** `claude/new-congress-exemption`.
**Status:** written before any score of the bill was computed or opened.

## 1. What this is for

The second of six pages on proposals that the Congress of January 2027 may debate. S. 4083 was
introduced on March 12, 2026 by Senator Van Hollen. It ends the income tax for people below a set
income, lowers it for people somewhat above, and pays for part of that with a surtax on incomes above
$1 million. The calculator has a method for the surtax (`REVIEW_congress_surtax.md`) and none for the
tax cut.

At least three organizations have scored the bill. I have not opened their figures. The calculator's
own answer goes into this file first.

## 2. The bill

Read at [govinfo](https://www.govinfo.gov/content/pkg/BILLS-119s4083is/html/BILLS-119s4083is.htm).

- **The tax cut** (new section 1A of the tax code) is a limit on the income tax before credits. The tax
  may not exceed 25.5% of income above an exemption. The exemption is $46,000 for a single person,
  twice that for a couple who file together ($92,000) and 140% of it for a head of household ($64,400).
  The limit applies below 175% of the exemption: $80,500, $161,000 and $112,700. There today's tax and
  the limit are about equal, so nobody's tax jumps.
- **Income** is adjusted gross income plus the part of Social Security benefits that is not taxed today,
  and income earned abroad.
- **The surtax** (new section 59B): 5% of income from $1 million to $2 million, 10% from there to
  $5 million and 12% above that. For couples the lines are half as high again: $1.5 million, $3 million
  and $7.5 million.
- **Both start with taxable years after December 31, 2025**, and their amounts rise with the consumer
  price index (CPI-U) of the year before.

## 3. The method, fixed now

**The returns.** The tax cut depends on each return's income, filing status and deduction. The
calculator already has that for 2023, from IRS tables, in `salt_itemizers.py`: 15 income classes from
$15,000 up, four filing statuses, 24 incomes inside each class, and who itemizes. Incomes and returns
grow with CBO's projection, and today's law comes from CBO's tax parameters. A new module reads the
same returns. It changes nothing in the SALT pages.

**The limit.** For each return the tax before credits is the smaller of today's and 25.5% of the income
above the exemption, for incomes below 175% of it. The exemption follows CBO's projection of the CPI-U,
one year behind, from 2026.

**The child credit.** Most families with children owe less than their credit, so a lower tax gives them
less than it seems. Below the limit they lose the part of the credit that is not refundable, $500 a
child in 2026. The model counts returns with one, two and three or more children under 17, by filing
status and income class, from the Census Bureau's survey (the file the child credit pages use). The
credit's amounts are CBO's. Earnings are taken to be the family's income.

**Other credits** (child care, education, retirement saving) take the same share of the tax that is left
as they do today. That share comes from the IRS table for 2023, class by class: the tax after credits
against the model's tax after the child credit.

**Social Security.** The bill counts benefits that are not taxed. The share of older people in each class
comes from the extra standard deduction they claim (IRS), their benefits from the same survey, by couples
and others, and the part that is taxed from the formula in section 86.

**The deduction for people 65 and older** of the 2025 law, $6,000 until 2028, lowers what they owe today,
so it is taken off for them.

**No response of the tax cut is added.** The limit takes the tax on another dollar to zero below the
exemption and raises it to 25.5% above. The Joint Committee on Taxation puts the elasticity at these
incomes between 0 and 0.06 ([JCX-2-17](https://www.jct.gov/getattachment/a551a96e-ff70-41d2-b583-23217d5ac433/x-2-17-4967.pdf),
p. 18). The calculator's pages on ordinary rates use 0.25 for everybody. With that here, the cost would
be roughly a tenth higher, by hand. The first lane on the roadmap takes up that difference.

**The surtax** uses the method of `REVIEW_congress_surtax.md`, with three steps and thresholds that rise
with the CPI-U.

**The page's score** is the sum of the two. Tax years are booked in the fiscal year of the same number, as
on the other pages.

**"Who pays"** takes each family in the household file through today's law and the bill's. The split is
scaled to the page's score, as elsewhere.

## 4. What I knew when I wrote this

- The bill's text, and that Penn Wharton, the Budget Lab at Yale and Tax Foundation have scored it. No
  figure of theirs.
- One check of the returns, made today with the code as it was: their income tax before credits is
  $2,273 billion in 2023. The IRS table has $2,109 billion after credits, so credits of $164 billion
  would close the gap.
- The surtax page of S. 4306: 10 points above $1 million and $2 million, $189 billion of static revenue
  in 2027, with 64% of ten years' revenue lost to the response.

## 5. Checks before the score

None of these is a score of the bill. Each is written into this file with its result.

1. The tax after credits by filing status in 2023, against the IRS table.
2. The child credit under today's law in 2026, against the Joint Committee's list of tax expenditures.
3. The number of returns with income below the exemption and below 175% of it.
4. The untaxed Social Security benefits in the model, against the total that CBO projects less what is
   taxed.

## 6. What I expect

By hand from the 2023 returns, before any code of the limit exists. $B over fiscal 2026 to 2035; plus
adds to the deficit.

| | Expected |
|---|--:|
| The tax cut in 2026 | 140 to 195 |
| The tax cut over ten years | 1,450 to 2,050 |
| The surtax over ten years | −650 to −1,100 |
| **The page** | **+500 to +1,300** |

How I got there: today's tax of single people below $46,000 is about $45 billion a year and of couples
below $92,000 about $50 billion. Above the exemption the cut fades from all of the tax to none, and takes
another $25 billion each. Heads of household add about $25 billion and separate returns $4 billion. The
child credit and untaxed benefits take off $20 to $30 billion. The exemption grows with prices and
incomes faster, so the cost grows by 2% to 3% a year.

No other page and no comparison may move.

## 7. Order of work

1. This plan.
2. The module and its tests, the checks of section 5, and the first score, written into this file.
3. The outside scores, opened after that, with what explains the gaps.
4. The page, its comparison, "Who pays", Build, the texts and the export.

## 8. December 27, 2026: the four checks, and one change of method

Written before any cost of the bill was computed.

**1. The income tax of 2023, in billions of dollars.** What is left between the second and the third
column is what the model gives to other credits, class by class.

| Filing status | Before credits | After the child credit | IRS table, after all credits |
|---|--:|--:|--:|
| Couples who file together | 1,542 | 1,476 | 1,470 |
| Married, filing separately | 64 | 64 | 58 |
| Heads of household | 113 | 91 | 86 |
| Single | 554 | 554 | 533 |

**2. The child credit in 2026** is $123.2 billion in the model. The Joint Committee's list has
$127.6 billion ([JCX-56-26](https://www.jct.gov/publications/2026/jcx-56-26/), Table 3), with the $500
credit for other dependents, which the model leaves out. The part paid as a refund is only $23.3 billion
in the model and $46.6 billion on the list (fiscal 2026, Table 1). The model has no return below
$15,000, and the survey gives low-income heads of household too few children: 0.7 a return from $15,000
to $30,000. Those families owe little or no income tax, so the bill changes little for them. After the
first score I will put half as many children again on the returns of heads of household and write down by
how much the cost moves.

**3. Returns in 2026:** 49.5 million of 137.9 million have income below the exemption, and 93.4 million
are below 175% of it.

**4. Social Security was too low, so the method changes.** The model gave benefits to people of 65 and
older only. Their taxed benefits came to $485 billion in 2026, and CBO projects $713 billion. People who
retire at 62 or are disabled have benefits as well. From now on the number of returns with benefits is
scaled, year by year, so that the taxed part comes to CBO's projection. Older people come first, and where
a class needs more returns than it has older people, the rest are younger. The projection is an input
here, like the growth of incomes. Benefits that are not taxed go from $232 billion to $341 billion in
2026. That makes the tax cut smaller, because the bill counts them as income.

These $341 billion are not all of the untaxed benefits. CBO projects $1,666 billion of benefits in fiscal
2026, so about $950 billion are not taxed. Most of that goes to people with less than $15,000 of other
income, who are not in the model and owe no income tax.

## 9. December 27, 2026: the first score

Computed from the code of `b858c1e2`, before any outside score of the bill was opened. $B; plus adds to
the deficit.

| | 2026 | 2027 | 2028 | 2029 | 2030 | 2031 | 2032 | 2033 | 2034 | 2035 | Ten years |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Tax cut | 124.0 | 130.0 | 135.7 | 145.2 | 151.2 | 155.0 | 160.9 | 163.6 | 168.7 | 171.4 | **1,505.7** |
| Surtax, before people respond | −192.3 | −199.4 | −204.8 | −212.7 | −220.8 | −228.6 | −237.9 | −247.7 | −258.2 | −269.3 | −2,271.8 |
| Lost when they do | 191.6 | 120.7 | 125.5 | 131.4 | 137.6 | 143.9 | 150.9 | 158.3 | 166.2 | 174.6 | 1,500.7 |
| Surtax | −0.7 | −78.7 | −79.2 | −81.3 | −83.2 | −84.7 | −87.1 | −89.4 | −92.0 | −94.7 | **−771.1** |
| **The bill** | 123.3 | 51.3 | 56.5 | 63.9 | 68.0 | 70.3 | 73.9 | 74.3 | 76.7 | 76.7 | **+734.6** |

Against what I expected: the tax cut over ten years (1,450 to 2,050), the surtax (−650 to −1,100) and the
bill (+500 to +1,300) are inside. The tax cut in 2026 is $124 billion and outside (140 to 195). By hand I
had put too much tax on people below the exemption.

- **By filing status in 2026:** $52.7 billion for couples, $50.4 billion for single people, $18.4 billion
  for heads of household and $2.5 billion for separate returns.
- **Who pays less:** 73.3 million returns in 2026 and 81.6 million in 2035.
- **A second way to the same amount.** The IRS table alone, class average by class average, gives
  $106 billion for the tax after credits that the limit takes away in 2026. The child credit that comes
  back as a refund adds to that, and untaxed benefits take off $10 billion.
- **Children** (the test promised in section 8): with half as many children again on the returns of heads
  of household, the tax cut costs $0.7 billion a year less.
- **Older people on a joint return:** with 1.5 or 2.0 of them in place of 1.7, nothing moves by more than
  $0.1 billion a year.

## 10. December 27, 2026: the outside scores, opened after the first score was committed

$B over fiscal 2026 to 2035; plus adds to the deficit. All four take the bill as introduced, from 2026.

| | Tax cut | Surtax | The bill |
|---|--:|--:|--:|
| **The calculator** (section 9) | 1,505.7 | −771.1 | +734.6 |
| [Tax Foundation](https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/), March 16, 2026, conventional | 1,563.0 | −1,476.7 | +86.4 |
| [Penn Wharton Budget Model](https://budgetmodel.wharton.upenn.edu/p/2026-03-16-working-americans-tax-cut-act-revenue-and-distributional-effects/), March 16, 2026 | 1,366.5 | −1,630.4 | −263.9 |
| [Budget Lab at Yale](https://budgetlab.yale.edu/research/senator-van-hollens-working-americans-tax-cut-act), March 12, 2026 | about 1,600 | about the same | about 0 |

ITEP has a page on the bill as well and gives no ten-year amount for it.

**The tax cut agrees.** It is 3.7% below Tax Foundation's figure, about 6% below the Budget Lab's and
10.2% above Penn Wharton's. By year, Penn Wharton has 124.5 in 2027 and 167.6 in 2035, and the calculator
130.0 and 171.4. Penn Wharton books only 12.8 in fiscal 2026, because most of a tax year's money arrives
later. Without that first year the two totals are 1,381.7 and 1,353.7.

**The surtax does not.** It raises about half of what each of the three says, for the reason the page on
S. 4306 gives: how strongly people respond. With the response that the Budget Lab publishes
([`kg/62.R`](https://github.com/Budget-Lab-Yale/Tax-Simulator/blob/main/src/behavior/kg/62.R)) and none of
other income, the calculator's surtax would raise $1,486.7 billion, 0.7% above Tax Foundation's figure.
So the incomes it falls on are about right. Without a response of other income alone it would raise
$1,234.0 billion.

Penn Wharton does not raise the surtax's thresholds with prices, and the bill does. The other two do.

## 11. December 27, 2026: two pages in place of one

Decided after the figures of section 10 were opened. No amount changes.

The bill's total is a small difference between two large amounts, and it has the opposite sign in two of
the scores. A page on the whole bill would set +734.6 beside +86.4. As a percentage that is 750%, which
says nothing about the tax cut, where the calculator is close, and hides that all of the gap is the
surtax. The comparisons of this repository are percentages, and one such row would add 13 points to the
average of the real-policy checks.

So each part gets its own page, its own comparison with the Tax Foundation's figure for it, and its own
error. Tax Foundation is the one of the three that prints both parts over these ten years and raises the
thresholds as the bill does. Each page says that the bill has another part and what the two come to
together, in the calculator's figures and in the published ones, and links to Build with both chosen.
Nobody is under $80,500 and above $1 million, so the two amounts add up.

What that does to the averages, with both rows in: they join at 3.7% and 47.8%.

## 12. December 27, 2026: three parts of today's law that the first score leaves out

Found while writing the description of the method for the site, after the outside scores of section 10
were opened. So the run that follows is not blind, and section 9 keeps the first score. Written before
any of the code below exists.

**What is wrong.** A limit on the tax costs the difference between today's tax and the limited one. Three
things make today's tax, or what becomes of it, wrong in the model:

1. **Credits that are paid out.** The model lets every credit other than the child credit take the same
   share of a smaller tax. That is right for a credit that can only lower a tax. The earned income credit
   and part of the education credit are paid out when no tax is left, so a smaller tax makes the payment
   larger. The first score is too low by that.
2. **Tips, overtime and car loans.** The 2025 law lets people deduct them until 2028, and the model does
   not. The first score is too high in 2026, 2027 and 2028. The page would have said "a little", and it is
   not little.
3. **Gifts of people who do not itemize.** From 2026 they may deduct up to $1,000, or $2,000 for a couple.
   The first score is too high by that as well, in every year.

**The method.**

1. IRS Table 3.3 for 2023, which the repository has, gives for each income class how much of the
   refundable credits was used against the income tax: $4.7 billion in all, $3.2 billion of it below
   $100,000. Without the child credit's part, and over the tax that is left after the child credit, that
   is a share for each class. The cost of a smaller tax is no longer lowered by this share. The table has
   no filing statuses, so a class has one share, and it stays as in 2023.
2. Treasury's counts of what people claimed for 2025, in three income bands, are in the repository for the
   pages on keeping these deductions, with their growth. Within a band the deductions are spread over the
   returns without an older person in proportion to income, and come off today's taxable income.
3. The Joint Committee on Taxation expects this deduction to cost $7.791 billion in fiscal 2027
   ([JCX-35-25](https://americansfortaxfairness.org/wp-content/uploads/x-35-25.pdf), read in a copy), which
   is mostly the tax of 2026. The model gives everybody who takes the standard deduction gifts of the same
   share of income, up to the $1,000 or $2,000, and the share is set so that the deduction costs that much
   in 2026. This is an estimate of a part of today's law, not of the bill. The other new rule on gifts, a
   floor for people who itemize, stays out: few of them are below the limit's upper end.

**Two checks before the new score.**

- By how much the first two of the 2025 law's deductions and the third lower today's tax in 2026. By the
  marginal rates of the pages on them it is $17.9 billion.
- Today's tax before credits against CBO's projection. The model had $2,794 billion in 2026 and CBO has
  $2,754 billion. From 2029, when the temporary deductions end, the two differed by less than 0.5%.

**What I expect.** $2 billion to $4 billion a year more from the first correction; $11 billion to
$15 billion a year less from the second, until 2028; $4 billion to $7 billion a year less from the third.
Over ten years the tax cut falls from $1,505.7 billion to between $1,415 billion and $1,475 billion. The
gap to Tax Foundation's $1,563.0 billion grows from 3.7% to between 6% and 9%. The surtax does not move.

## 13. December 27, 2026: the two checks of section 12

Read from the code before the new score. $B by tax year.

| | 2026 | 2027 | 2028 | 2029 | 2030 | 2035 |
|---|--:|--:|--:|--:|--:|--:|
| Tax before credits, the first model | 2,794.1 | 2,904.0 | 2,987.7 | 3,126.7 | 3,292.5 | 4,038.6 |
| Tax before credits, with section 12 | 2,762.1 | 2,870.0 | 2,952.0 | 3,117.6 | 3,280.5 | 4,024.4 |
| CBO's projection | 2,754.2 | 2,870.3 | 2,955.7 | 3,140.6 | 3,298.8 | 4,034.0 |
| Difference | 0.3% | 0.0% | −0.1% | −0.7% | −0.6% | −0.2% |

Nothing sets the model to CBO's total, so this is a check of today's tax. It was 1.4%, 1.2% and 1.1% too
high while the temporary deductions were missing.

- **Tips, overtime and car loans** lower the tax of 2026 by $22.0 billion, where the pages on keeping them
  say $17.9 billion. Those pages count that a quarter of the returns below $100,000 have no taxable income.
  Here such returns are mostly below $15,000 and left out, and a spread by income gives more of a band's
  deductions to the people at its upper end, who pay higher rates. I keep the method as planned.
- **Gifts** of 0.44% of income bring that deduction to JCT's $7.8 billion in 2026. It then grows to
  $13.7 billion in 2035, and JCT has $10.1 billion in fiscal 2034. The model's extra is among people who
  stop itemizing in 2030, when the cap on the state and local tax deduction falls back. They are above the
  reach of the limit.

## 14. December 27, 2026: the second score

Computed from the code of `6a794aba`. $B; plus adds to the deficit.

| | 2026 | 2027 | 2028 | 2029 | 2030 | 2031 | 2032 | 2033 | 2034 | 2035 | Ten years |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Tax cut, first score | 124.0 | 130.0 | 135.7 | 145.2 | 151.2 | 155.0 | 160.9 | 163.6 | 168.7 | 171.4 | 1,505.7 |
| Credits that are paid out | 2.2 | 2.3 | 2.3 | 2.5 | 2.6 | 2.7 | 2.9 | 3.0 | 3.1 | 3.2 | 26.8 |
| Tips, overtime and car loans | −10.8 | −11.8 | −12.7 | | | | | | | | −35.3 |
| Gifts | −1.8 | −1.9 | −2.0 | −2.7 | −2.9 | −3.0 | −3.1 | −3.3 | −3.3 | −3.5 | −27.6 |
| **Tax cut, second score** | 113.5 | 118.6 | 123.4 | 145.1 | 150.9 | 154.7 | 160.6 | 163.3 | 168.4 | 171.1 | **1,469.6** |
| Surtax, unchanged | −0.7 | −78.7 | −79.2 | −81.3 | −83.2 | −84.7 | −87.1 | −89.4 | −92.0 | −94.7 | −771.1 |
| **The bill** | 112.8 | 39.9 | 44.2 | 63.8 | 67.7 | 70.0 | 73.5 | 73.9 | 76.4 | 76.4 | **+698.5** |

Against what I expected: the ten years ($1,415 billion to $1,475 billion) and the credits ($2 billion to
$4 billion a year) are inside. The pay deductions are inside from 2027 and just outside in 2026 ($11 billion
to $15 billion). The gifts are outside ($4 billion to $7 billion): most of that deduction goes to people
above the reach of the limit.

The page uses this score. It is 6.0% below Tax Foundation's $1,563.0 billion, where the first one was 3.7%
below, and 7.5% above Penn Wharton's $1,366.5 billion.

- **By filing status in 2026:** $48.6 billion for couples, $46.3 billion for single people, $16.4 billion
  for heads of household and $2.3 billion for separate returns.
- **Who pays less:** 66.8 million returns in 2026 and 81.4 million in 2035. The first score had 73.3 million
  in 2026. The deductions already take the tax of some of them to zero.

## 15. Outcome

Written before the pull request. $B over fiscal 2026 to 2035; plus adds to the deficit.

- **Two pages.** The tax cut comes to +1,469.6 and the surtax to −771.1, so the bill adds $698.5 billion.
  Each page links to the other and to both in Build, and says what they come to together.
- **Against the ranges written down first.** In the blind run the ten-year amounts were inside, and the tax
  cut of 2026 was below its range. In the second run the ten years and the credits were inside. The
  deductions for tips, overtime and car loans were just outside in 2026, and the ones for gifts were
  outside in every year.
- **Against the published figures.** The tax cut is 6.0% under Tax Foundation and 7.5% over Penn Wharton.
  The surtax is 47.8% under Tax Foundation and 52.7% under Penn Wharton. With the response of gains that
  the Budget Lab at Yale publishes, and none of other income, it would raise $1,486.7 billion. So this gap
  is the one of [the first proposal](REVIEW_congress_surtax.md), and the same evidence would settle both.
- **What I had wrong.** The first score left out three parts of today's law. I noticed while writing the
  method down, when the outside figures were already open. The score on the page is therefore not blind. It
  is also further from Tax Foundation's than the blind one, 6.0% against 3.7%.
- **The averages.** The real-policy checks go from 25.7% over 56 to 25.8% over 58. No option check, no
  older page and no starting package in Build moves.
- **What stays open.** A whole year's tax cut is booked in the fiscal year of the same number, where Penn
  Wharton has only $12.8 billion in 2026. That is the first item on the [roadmap](../ROADMAP.md). The
  survey counts too few children in families with one parent, and people with less than $15,000 of income
  are not in the returns.
- **For the next proposal.** The Keep Your Pay Act raises the standard deduction to $75,000 for a couple, so
  it needs every deduction beside the standard one, and they are now in
  `fiscal_model/additional_deductions.py`. The one for gifts is too large there from 2030 on (section 13).
  It did little to a limit that ends at $161,000. It will matter more to a deduction that everybody takes.
