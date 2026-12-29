# Workers without children in the household file

Written on December 29, 2026, before any proposal was scored on a changed file. It is the first half of item 2 in
[`planning/ROADMAP.md`](../ROADMAP.md), and it starts from the branch of pull request 473.

## 1. What is wrong today

The household file holds the tax returns that the people of a Census survey could file. Its weights are set to the IRS's
returns of 2023, by class of income and filing status, and to the IRS's number of returns with a child credit
([`REVIEW_children_on_returns.md`](REVIEW_children_on_returns.md)). Two things about its low incomes are still off.

**Too few workers without children have low incomes.** The law of 2023 gives them an earned income credit of up to
$600. These are the returns that get it, in thousands, and its amount in millions of dollars:

| income | returns, IRS | file | amount, IRS | file |
|---|--:|--:|--:|--:|
| under $5,000 | 1,263 | 675 | 282 | 124 |
| $5,000 to $10,000 | 2,006 | 1,310 | 1,073 | 689 |
| $10,000 to $15,000 | 2,128 | 1,778 | 885 | 708 |
| $15,000 to $20,000 | 1,136 | 1,148 | 197 | 202 |
| $20,000 to $25,000 | 161 | 177 | 23 | 23 |
| all | 6,694 | 5,088 | 2,459 | 1,745 |

The IRS's returns leave out 83,000 that have no income, which the file does not hold. Its amounts have them in.

**Too many dependents file a return of their own.** They file 7.5 million returns at the IRS and 8.9 million in the
file, three quarters of them below $10,000. The file has the IRS's number of returns in each class of income, so each
one too many takes the place of somebody else. That is why the returns below $10,000 stand for 13.6 million people in the
file and for 15.2 million at the IRS.

A likely reason for the first is work for oneself. The IRS has 30.7 million returns with income from it, and the file
has 12.5 million. Below $10,000 the numbers are 3.5 and 0.7 million.

**What it touches.** The page `eitc-childless-expansion` brings back the credit of 2021 for these workers. The Keep Your
Pay Act has a smaller increase of it. Both add up the workers of this file.

## 2. The sources

These set weights:

- **IRS**, Statistics of Income for 2023, table 2.5: returns with the earned income credit by income and number of
  qualifying children, as the Congressional Research Service prints it
  ([R43805](https://www.everycrsreport.com/files/2026-09-14_R43805_98db5efec04e335c27966dc3c98d56cdc45fc1ee.html), table
  A-2). For workers without children the IRS joins the two classes from $20,000 to $30,000. The law of 2023 gives nothing
  above $24,210, so all of them go to the lower one.
- **IRS**, [Historic Table 2 for 2023](https://www.irs.gov/pub/irs-soi/23in55cmcsv.csv): 83,170 of these returns have no
  income.
- **IRS**, table 1.1 for 2023, 160,602,108 returns, and table 4.1, 153,076,443 without those of dependents, as
  [Tax Foundation](https://taxfoundation.org/data/all/federal/who-pays-federal-income-taxes-tax-year-2023/) prints it. The
  difference is 7,525,665.
- **IRS Publication 501** for 2023: which dependents have to file. In the repository.

These are checks, and none of them sets a weight:

- **IRS**, table 2.5 for 2023: the dollars of the credit.
- **IRS**, Historic Table 2 for 2023: the number of people on returns by income.
- **Tax Policy Center**, [a brief of September 2024 with IRS data](https://taxpolicycenter.org/sites/default/files/2024-10/Final_2021_expanded_EITC_brief%20reformatted%2009052024.pdf),
  table 2A: what the credit of 2021 paid workers without children, by age. That is the law the page brings back.
- **IRS and Census Bureau**, [who did not claim the credit of 2021](https://irs.gov/pub/irs-soi/24rpeitcunderclaimsty2021census.pdf):
  71% of the workers without children who qualified got it.

I know the published scores of the two proposals, because comparisons in this repository use them. None of them is an
input.

## 3. The method

1. **Dependents with a return of their own.** Whoever has to file does. Of the others with wages, the same share files
   everywhere, so that all returns of dependents add up to the IRS's 7.5 million. The share is 80%. A dependent with neither
   wages nor a duty to file files nothing. The match keeps the number of dependents that this gives in each class of
   income. That they are spread over the classes as in the survey is an assumption.
2. **Workers without children.** The match gains one count in the classes below $25,000: returns that get the earned
   income credit without a child. Who gets it is worked out on each return with the law of 2023.
3. The weights still move as little as possible and still meet everything they met before. A count is used only where at
   least 20 of the file's returns can meet it.
4. **A new check** joins the ones on the methods page: the credit of 2021 for workers without children, by age, beside
   what the IRS paid.

## 4. What stays

- Everybody who qualifies is taken to claim a credit, whether or not they file a return.
- No dollar amount sets a weight.
- The calculator leaves out the limit on investment income that this credit has. 7,000 returns of the file are above it.
- **Large families.** The file pays families with three or more children 20% more than the IRS did. I tried the
  IRS's number of returns for one, two, and three or more children too. It puts the credit of 2023 right, and moves the child
  credit of 2021 away from what was paid: from 2% to 13% under between $30,000 and $50,000 of income, and from 7% to 17%
  over below $15,000. So the families are there and are not paid the earned income credit. The likely reason is that a
  parent needs a Social Security number for work to get it. That is a piece of work of its own.

## 5. What I looked at first

I tried the method on the enacted laws of 2023 and 2021 and on nothing else. So the checks below are not blind.

**The law of 2023.** Every class has a solution, and the largest weight is 12.4 times the survey's, as it is now. The
credit without children comes to $2.4 billion, where the IRS paid $2.5 billion. The child credit and the credit for
families with children do not move. The returns below $10,000 stand for 15.0 million people (IRS 15.2 million).

**The law of 2021**, with incomes carried back by CBO's wages per return, in millions of returns and billions of dollars:

| workers without children | IRS | today's file | with the method |
|---|--:|--:|--:|
| 19 to 24 | 4.3 / 3.7 | 3.9 / 3.7 | 3.8 / 3.6 |
| 25 to 64 | 9.2 / 7.5 | 8.7 / 7.4 | 10.0 / 8.5 |
| 65 and over | 1.6 / 1.2 | 2.0 / 1.5 | 1.9 / 1.5 |
| all who qualify | 15.1 / 12.4 | 14.5 / 12.6 | 15.7 / 13.6 |
| only those on a return in 2023 | | 13.7 / 11.8 | 15.0 / 12.9 |

**The dollars get further from what was paid.** If everybody who qualifies claims, today's file is 2% over and the
method 10% over, and the number of returns goes from 4% under to 4% over. If only those on a return claim, the number
of returns goes from 10% under to within 1%, and the dollars from 5% under to 4% over.

I then looked for a reason. In 2021, 15.8 million returns had unemployment pay, 5.4 million of them with incomes below
$25,000. In 2023 it was 4.7 and 0.9 million (IRS, table 1.4). That pay counts as income and not as earnings, so it lowers
this credit, and a file with the incomes of 2023 cannot show it. I worked it out roughly, with the IRS's returns by income
for 2021. Each return with the pay gets the average of its class, and the rest of its income, at least a tenth, is
earned. Then the method gives $12.2 billion on returns and $13.0 billion with everybody, and today's file $11.1 and
$12.0 billion. The IRS paid $12.4 billion. So today's total is close because two errors cancel, too few workers and no
unemployment pay. I found this reason after I had seen the gap, so it explains the check and does not replace it.

I therefore go on with the method. The reason for it is the IRS's count of 2023, and the check of 2021 will stand on the
methods page as it comes out.

## 6. What I expect

Ten years from 2026, billions of dollars. Under the enacted laws the step from the older credit to the one of 2021 grows by
4.9% for all who qualify, from $10.9 to $11.4 billion, and by 5.9% for those on returns. I take 2.5% to 7.5% for the page. With
the law of 2023 the tax before credits, the children, the people over 65 and the tax rate on more wages move by less than 0.1%
on returns, and by less than 0.4% with everybody. So the other pages should hardly move.

| page | now | expected |
|---|--:|--:|
| `eitc-childless-expansion` | +122.0 | +125 to +131 |
| `keep-your-pay-act` | +5,746.2 | +5,738 to +5,760 |
| its part for these workers | +67.9 | +69.5 to +73 |
| `working-americans-tax-cut` | +1,418.0 | +1,413 to +1,423 |
| `ctc-expansion-2021` | +638.9 | +636 to +642 |
| `american-family-act-child-credit` | +1,461.9 | +1,456 to +1,468 |
| `ctc-extension` (archived) | +721.0 | +718 to +724 |
| `tcja-full-extension` (archived) | +3,358.5 | +3,350 to +3,367 |
| `tcja-extension-no-salt-cap` (archived) | +4,700.4 | +4,690 to +4,711 |
| `tcja-rates-only` (archived) | +2,293.2 | +2,289 to +2,297 |
| the pages on the deductions for seniors, overtime, tips and car loans | +222.1, +97.5, +44.9, +15.2 | within 0.5% |

The payroll pages and the page on the limit for employer health plans move by less than 0.1%. No other score reads the
file. In the view with economic feedback no total moves by more than its score does, plus 0.1%.

| comparison | gap now | expected |
|---|--:|--:|
| `biden_eitc_childless` | 17.9% under | 12% to 16% under |
| `eitc_childless_2021_indexed` | 5.6% under | 3% under to 1.5% over |
| `tf2026_keep_your_pay_act` | 12.0% under | 11.7% to 12.1% under |
| the others that read the file | | within 0.3 points |

**"Who pays".** The two checks that read the file's families (1.4 share points for the child credit of the 2017 law, 2.8 for the
payments and credits of 2021) stay within 0.2 points. On the page for workers without children the lowest fifth gets a
larger share, by up to 4 points.

**Build.** The overlaps that are measured on the file move by up to a twentieth of each.

**The checks beside the IRS.** Child credit of 2021: $218 to $220 billion (now 218.7). Credit of 2023 without children:
$2.3 to $2.6 billion (now 1.9). Its number of returns is now met by the match, so this line tests only the dollars. Credit
of 2023 with children: within 0.5%. The new check for 2021: $13.3 to $13.9 billion, where the IRS paid $12.4 billion.

## 7. What would show that the method is wrong

- A class below $25,000 without a solution, or a weight more than 15 times the survey's.
- The tax before credits or the income of any class from $10,000 up more than 0.2% from what it is now.
- The child credit of 2021, or the credit of 2023 for families with children, more than 1% from what it is now.
- The returns below $10,000 not nearer to the IRS's number of people.
- A page outside section 6 that moves by more than 0.2%.

If one of these happens, I look for the reason first and say here what I did.

## 8. Outcome (December 29, 2026)

**The file.** The match meets all 36 counts: ten of returns that take a child credit off their tax, eleven of returns
that are paid one, five of returns with an earned income credit and no child, and ten of dependents' returns. The number of
returns, their income and the largest weight (12.4 times the survey's) are what they were. The returns below $10,000
stand for 15.0 million people (13.6 million before, IRS 15.2 million).

**What section 7 watches for did not happen.** Every class has a solution. From $10,000 up the tax before credits
moves by 0.05% at most. The child credit of 2021 stays at $218.7 billion, and the credit of 2023 for families with children
goes from $66.33 to $66.28 billion. No page outside section 6 moved by more than 0.2%.

**The pages**, fiscal 2026 to 2035, billions of dollars:

| page | before | expected | result | |
|---|--:|--:|--:|---|
| `eitc-childless-expansion` | +122.0 | +125 to +131 | +129.0 | inside |
| `keep-your-pay-act` | +5,746.2 | +5,738 to +5,760 | +5,751.5 | inside |
| its part for these workers | +67.9 | +69.5 to +73 | +73.2 | **above** |
| `working-americans-tax-cut` | +1,418.0 | +1,413 to +1,423 | +1,417.9 | inside |
| `ctc-expansion-2021` | +638.9 | +636 to +642 | +639.0 | inside |
| `american-family-act-child-credit` | +1,461.9 | +1,456 to +1,468 | +1,462.0 | inside |
| `ctc-extension` (archived) | +721.0 | +718 to +724 | +721.0 | inside |
| `tcja-full-extension` (archived) | +3,358.5 | +3,350 to +3,367 | +3,359.7 | inside |
| `tcja-extension-no-salt-cap` (archived) | +4,700.4 | +4,690 to +4,711 | +4,701.6 | inside |
| `tcja-rates-only` (archived) | +2,293.2 | +2,289 to +2,297 | +2,293.4 | inside |
| the deduction for seniors | +222.1 | within 0.5% | +221.8 | inside |
| overtime | +97.5 | within 0.5% | +97.6 | inside |
| tips | +44.9 | within 0.5% | +45.0 | inside |
| car loans | +15.2 | within 0.5% | +15.2 | inside |

With economic feedback the page for workers without children goes from +175.7 to +184.3, 4.9% up.

**The comparisons:**

| comparison | before | expected | result |
|---|--:|--:|--:|
| `biden_eitc_childless` | 17.9% under | 12% to 16% under | 13.5% under |
| `eitc_childless_2021_indexed` | 5.6% under | 3% under to 1.5% over | 0.1% under |
| `tf2026_keep_your_pay_act` | 12.0% under | 11.7% to 12.1% under | 11.9% under |
| the others that read the file | | within 0.3 points | 0.2 points at most |

The real-policy checks average 27.2% over the same 71 (27.3% before), and 32 of them are within 15% (31). A gap of 0.1%
is closer than this method can promise, as the next table shows.

**Beside what the IRS paid**, in billions of dollars. None of these amounts sets a weight, and I had seen them before.

| credit | IRS | before | now |
|---|--:|--:|--:|
| child credit of 2021 | 211.8 | 218.7 | 218.7 |
| earned income credit of 2023, no child | 2.5 | 1.9 | 2.5 |
| one child | 23.4 | 22.9 | 22.9 |
| two | 24.9 | 24.8 | 24.8 |
| three or more | 15.5 | 18.6 | 18.6 |
| credit of 2021 for workers without children, 19 to 24 | 3.7 | 3.7 | 3.6 |
| 25 to 64 | 7.5 | 7.4 | 8.5 |
| 65 and over | 1.2 | 1.5 | 1.5 |
| in all | 12.4 | 12.6 | 13.7 |

The check of 2021 got worse, as section 5 said it would: 10% over, from 2%. It stands on the methods page and on the
proposal's page with the reason I found, the unemployment pay of that year.

**Two things came out other than I expected.**

1. The Keep Your Pay Act's part for these workers is $0.2 billion above its range. The whole page is inside. I had used
   the same 2.5% to 7.5% for it as for the page on the credit of 2021. The bill's credit is smaller and ends at a lower
   income. In 2027, 28% of its money goes to families below $10,000, where the file gained most, against 16% on the other
   page. So it grew by 7.8%, and the other by 5.7%.
2. On the page for workers without children the lowest fifth of families gets a smaller share, 31.8% where it was 32.7%. I had
   expected up to 4 points more. The file has more families with low incomes now, because fewer of its low incomes
   are returns of dependents, and those are no families of their own in these tables. So the lowest fifth ends at
   $12,113 of income, where it ended at $12,692, and some of the workers who gain most are in the second fifth. The average gain
   rises in both, from $122 to $124 and from $251 to $265.

**"Who pays".** The check on the 2017 law's child credit stays at 1.4 share points, and the one on the payments and credits
of 2021 goes from 2.8 to 2.9. Two checks on payroll taxes read the file as well, which the plan left out: the
higher Social Security maximum goes from 3.4 to 3.5, and today's payroll taxes stay at 0.8.

**Build.** The overlaps change in the seventh decimal.

**A step I had forgotten.** What a dollar of the 2025 law's deductions saves is worked out on this file and kept as a table
(`data_files/deductions/marginal_values.csv`). My first run used the older table. The test that rebuilds it found that, and
the four pages on those deductions are scored with the new one.

**A note came out.** The gap to the Treasury's score is under 15% now, so the note about it, approved with pull request 464,
is no longer needed.

**What is still off.** Families with three or more children get 20% more of the earned income credit than the IRS paid. Who has
a Social Security number for work is the likely reason, and it is item 2 in [`planning/ROADMAP.md`](../ROADMAP.md).
