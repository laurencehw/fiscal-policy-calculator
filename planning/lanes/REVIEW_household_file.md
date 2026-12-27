# The household file

Written on December 27, 2026, before any score was run on a new file. First item of
[`planning/ROADMAP.md`](../ROADMAP.md). It starts from the branch of pull request 452.

## 1. What is wrong today

`fiscal_model/microsim/tax_microdata_2024.csv` holds tax returns made from the Census Bureau's survey of
March 2024, which asks about 2023. The pages on household credits read it, and a copy matched to IRS
totals is behind the "Who pays" tables and the overlaps in Build. It has five faults.

**The returns are put together by a rule of this project.** That rule makes 191 million of them, 37
million without any income. CBO publishes the programs that it uses for the same survey, and they make
172 million.

**Most kinds of income are missing.** The file has wages, interest, dividends, capital gains and
unemployment benefits. It lacks self-employment, farms, rents, pensions, annuities, withdrawals from
retirement accounts, alimony, and the taxable part of Social Security. Its income adds up to $12.4 trillion,
and the IRS has $15.3 trillion.

**The matched copy loses the families who file no return.** Its weights are set to the IRS's counts of
returns, and people who file nothing are in no IRS table. Of the 10 million children under 17 in families
below $15,000 it keeps 2.2 million. That is why the credit pages read the file before it is matched.

**Everybody has the deductions of an itemizer.** The copy gives every return in an income class the average
deductions of those who itemize there. So 77.7 million returns itemize, and CBO counts 15.3 million.

**Nobody is a head of household.** The file says only whether a filer is married, so a parent alone is
taxed as a single person, with a smaller standard deduction and narrower brackets.

| income, 2023 | IRS returns | today's file | CBO's rules, all incomes |
|---|--:|--:|--:|
| none or a loss | 2.2 | 37.1 | 17.4 |
| under $15,000 | 24.4 | 34.4 | 22.2 |
| $15,000 to $25,000 | 16.6 | 12.5 | 13.5 |
| $25,000 to $50,000 | 36.3 | 32.4 | 34.7 |
| $50,000 to $75,000 | 24.1 | 21.8 | 24.2 |
| $75,000 to $100,000 | 15.8 | 13.6 | 15.9 |
| $100,000 to $200,000 | 27.6 | 26.0 | 29.9 |
| $200,000 to $500,000 | 11.0 | 11.4 | 12.4 |
| $500,000 and more | 2.6 | 1.8 | 2.0 |
| all, millions | 160.6 | 191.0 | 172.2 |

The last column has the survey's own weights. Nothing in it is matched to the IRS. It counts neither
dependents who file a return of their own nor who files at all.

## 2. The sources

- **Census Bureau**, Current Population Survey, Annual Social and Economic Supplement, March 2024. It is the
  archive that `scripts/fetch_cps_asec.py` names, with the same checksum. The surveys of March 2025 and 2026
  are out. This one stays, because the newest IRS tables with every detail are for 2023 too.
- **CBO**, [programs that make tax-filing units from this survey](https://github.com/US-CBO/CPS-tax-filing-units),
  commit `94266abe`, in the public domain. CBO prints how many people of each kind they find for 2022, 2023
  and 2024.
- **IRS**, Statistics of Income for 2023: tables 1.1 and 1.2 (returns and income by class and status), 2.1
  (itemized deductions) and 3.3 (credits). All are in the repository.
- **Law for 2023** on who has to file: IRS Publication 501 (2023), table 1.

I have looked at no published score for this work, and none is an input.

## 3. The method

1. **Returns by CBO's rules.** `fiscal_model/microsim/tax_units.py` follows the programs step by step: who can
   be a dependent, whose return each person is on, and the three rounds in which dependents move. A return has
   the weight of its first filer. Dependents with income of their own also get a return, marked as such.
2. **Every kind of taxable income** that the survey asks about. Adjusted gross income is their sum and the
   taxable part of Social Security. The deductions before that line, about 1% of income, are left out.
3. **Heads of household.** A filer without a spouse and with a dependent is one, as in CBO's programs. The
   household calculator gets their brackets, standard deduction and credit limits.
4. **Who files.** A return is filed if the law asks for it, if somebody on it has wages, or if a
   refundable credit is due. Everybody else stays in the file with the survey's weight and is marked as not
   filing.
5. **One matched file.** The weights of the filers are set to the IRS's returns and income by class and
   status, by the method in use. People who don't file keep theirs. The high incomes that the survey misses
   are added as today.
6. **Which file the credit pages read.** They move to the matched file if today's child credit and
   earned income credit by income class are nearer to IRS table 3.3 for 2023 there than in the survey as it
   is. That is a check on returns that were filed. No score decides it.
7. **Itemized deductions.** The SALT pages rest on returns fitted to IRS tables by income class and status
   (`salt_itemizers.py`). Each return in the household file draws its state and local taxes and its other
   deductions from the same distributions. If this makes the pull request too large, it goes into a second
   one.

## 4. What stays

The way each page turns the file into a score, CBO's amounts for today's credits, CBO's number of children by
age, the growth of incomes, and every response. No rate or amount is set from a published score.

## 5. What I expect

Two facts about the new file point the way, and I looked at them first. Children under 17 in families
without earnings fall from 7.2 million to 4.7 million, mostly because work for oneself counts now. Workers
without children who earn between $9,800 and $25,000 rise by a tenth, most of them under 25.

Ten years, billions of dollars.

| page | now | expected |
|---|--:|--:|
| `american-family-act-child-credit` | +1,472.5 | +1,380 to +1,460 |
| `ctc-expansion-2021` | +675.1 | +600 to +665 |
| `eitc-childless-expansion` | +132.5 | +132 to +152 |
| `keep-your-pay-act` | +5,869.5 | +5,750 to +5,900 |
| `working-americans-tax-cut` | +1,418.3 | +1,390 to +1,445 |

No other page's score reads the file.

| comparison | gap now | expected |
|---|--:|--:|
| `tpc2026_american_family_act` | 9.0% over | 2% to 8% over |
| `ctc_2021_current_law` | 4.2% over | 8% under to 3% over |
| `eitc_childless_2021_indexed` | 2.5% over | 2% to 18% over |
| `tf2026_keep_your_pay_act` | 10.0% under | 9% to 12% under |
| `tf2026_income_tax_limit` | 6.0% under | 4% to 8% under |

Rows that price an older credit from the matched copy (`biden_eitc_childless` and the childless and child
credits of 2021 among them), and the runs with one amount left out, can move too. I list them with the outcome.

**"Who pays".** The four checks against published tables stand at 0.9, 1.7, 3.3 and 6.9 share points. I expect
0.5 to 1.5 for the 2017 law's rates, 1 to 2.5 for its child credit, 1.5 to 3.5 for the payments and credits of
2021, and 3 to 7 for the SALT cap. The tables of all pages that come from the household calculation will change.

**Build.** The overlaps that are measured on the file move by up to a tenth of each.

## 6. What would show that the method is wrong

- The counts of people by role differ from CBO's at any of its four stages.
- Before any weight is changed, a class between $25,000 and $200,000 is more than 15% off the IRS's returns.
- After matching, today's child credit or earned income credit is further from the IRS's total for 2023 than
  in today's file.
- Under the law of 2023, the share of returns that itemize differs by more than a tenth from the IRS's in any
  class above $50,000.

## 7. Details settled before the first score (December 27, 2026)

The file and the matching are written. No proposal has been scored on them yet. Building them settled
these points of section 3.

- **Who files (step 4) and the match (step 5).** By the rule, 150.1 million returns are filed, and the
  IRS counts 160.6 million. The missing ones are below $25,000. In such a class the same part of the other
  units with income files too, until the class has the IRS's count or all of them file. Only then are weights
  raised. What the match leaves of a unit's survey weight stays as people who file nothing, unless the law
  asks for their return. So each row has two weights: one for the returns that are filed and one for all such
  families.
- **Returns without income.** The IRS has 2.2 million, with losses of $144 billion. The survey has 51
  families with a loss. They are left out, so the matched file has 158.4 million filed returns.
- **Married people who file separately** (4.1 million) are matched as single filers. They have a single
  filer's brackets and deduction. Until now they counted as couples.
- **The standard deduction** in the household calculator gets the additions for people of 65 or more, and the
  smaller one for a dependent's own return. Both are law and matter now that pensions are in the file.
- **Which file the credit pages read (step 6).** Today's credits of 2023, in billions of dollars:

| income | IRS, child credit | today's file | new, as surveyed | new, matched | IRS, EITC | today's file | new, as surveyed | new, matched |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| under $10,000 | 1.1 | 0.3 | 0.4 | 0.4 | 4.6 | 5.3 | 2.7 | 3.0 |
| $10,000 to $25,000 | 12.5 | 4.5 | 4.8 | 7.8 | 35.4 | 19.2 | 15.9 | 24.8 |
| $25,000 to $50,000 | 27.7 | 20.6 | 21.4 | 25.5 | 25.4 | 21.9 | 22.9 | 25.4 |
| $50,000 to $100,000 | 33.1 | 31.3 | 35.2 | 33.8 | 0.9 | 1.5 | 1.7 | 1.3 |
| $100,000 to $200,000 | 30.6 | 34.3 | 37.7 | 33.9 | 0.0 | 0.0 | 0.0 | 0.0 |
| $200,000 and more | 13.9 | 16.4 | 16.8 | 13.9 | 0.0 | 0.0 | 0.0 | 0.0 |
| all | 119.0 | 107.5 | 116.2 | 115.5 | 66.3 | 48.0 | 43.1 | 54.5 |

  The matched file is nearer in nearly every class, so the credit pages move to it. They read the weight of
  all families, because a credit that is paid out in full also reaches people who file nothing today.
- **What this does to section 5.** The ranges there came from the survey's own weights. I leave them as they
  are and report the misses.

## 8. After the first run (December 27, 2026)

I scored the pages and the comparisons once on the new file, with today's deductions still on it. Ten years,
billions of dollars.

| page | pull request 452 | expected | first run |
|---|--:|--:|--:|
| `american-family-act-child-credit` | +1,472.5 | +1,380 to +1,460 | +1,467.6 |
| `ctc-expansion-2021` | +675.1 | +600 to +665 | +649.6 |
| `eitc-childless-expansion` | +132.5 | +132 to +152 | +155.4 |
| `keep-your-pay-act` | +5,869.5 | +5,750 to +5,900 | +5,854.0 |
| `working-americans-tax-cut` | +1,418.3 | +1,390 to +1,445 | +1,409.8 |
| `ctc-extension` (archived) | +757.2 | not named | +673.5 |

| comparison | published | gap in 452 | expected | first run |
|---|--:|--:|--:|--:|
| `tpc2026_american_family_act` | 1,353.5 | 9.0% over | 2% to 8% over | 8.6% over |
| `ctc_2021_current_law` | 553.2 | 4.2% over | 8% under to 3% over | 1.1% under |
| `eitc_childless_2021_indexed` | 143.2 | 2.5% over | 2% to 18% over | 20.3% over |
| `tf2026_keep_your_pay_act` | 6,712.5 | 10.0% under | 9% to 12% under | 10.3% under |
| `tf2026_income_tax_limit` | 1,563.0 | 6.0% under | 4% to 8% under | 6.5% under |
| `biden_eitc_childless` | 162.6 | 1.1% under | none given | 27.5% under |
| `ctc_extension` | 692.8 | 9.3% over | none given | 2.8% under |

The four "Who pays" checks came out at 0.95, 1.49, 2.70 and 6.75 share points. All are in their ranges.

**Two mistakes in section 5.** It says that no other page reads the file. `ctc-extension` does. So do the four
pages on the temporary deductions (`tips-`, `overtime-`, `senior-` and
`car-loan-interest-deduction-permanent`): `scripts/build_deduction_inputs.py` works out on the file what a
deducted dollar saves.

**What I change before the second run.** The misses on the credit for workers without children made me read
the law and the budget again. That is how I found the first two points, and both would be wrong with any score.

1. **Students.** The 2021 credit starts at 24 for a student, and so do the page and the Keep Your Pay Act. The
   old file did not say who studies, and the page named that as a limit. The survey does ask. A person of 19 to
   23 who is enrolled full time does not qualify. The law's line is half of a full course, and the survey only
   says full or part time, so part-time students still count.
2. **The amounts in `biden_eitc_childless`.** The row sets the credit of 2021 in dollars of 2021 ($1,500 at
   most, falling from $11,610) beside today's credit in dollars of 2024. The budget for 2025 raises the amounts
   for prices. [Penn Wharton's review](https://budgetmodel.wharton.upenn.edu/issues/2024/5/22/president-bidens-fy2025-budget-proposal)
   prints them for 2024: at most $1,749, reached at $11,430 of earnings, falling from $13,510 of income. A
   couple's line is $6,920 higher, as in today's credit. The Treasury document is too long for the tool that
   can open it here, so I rely on that review. The row also moves to the method of the page, which has CBO's
   incomes and prices for each year. It starts with tax year 2024, as the budget does. Its target stays.
3. **The year of the incomes in the older method.** `credits_microdata.py`, behind `ctc-extension` and its row,
   gives families in 2025 their incomes of 2023. It starts from CBO's wages per return for 2025 instead.
4. **"Who pays" tables leave out a dependent's own return**, as the tables of the Tax Policy Center and the
   Joint Committee do. A table of whole households keeps that income.
5. **Deductions (step 7).** They fit into this pull request. Each return above $15,000 draws its state and local
   taxes and its other deductions, as shares of income, from the distributions fitted for its income class and
   status. How far the taxes of its state are from the nation's, in the IRS's table by state for 2022, accounts
   for part of the spread in taxes. The draw is the rest. A dependent's own return gets none. The draw depends
   on the number of the return, so it is the same in every run. Under the law of 2023, 15.2 million returns
   itemize, and the IRS counts 14.9 million above $15,000. In every class above $50,000 the share is within a
   tenth of the IRS's, which section 6 asks for.
6. **A typing error in today's earned income credit.** For couples the line where the credit starts to fall was
   $330 too high in the household calculator: $17,580 and $29,970. The IRS set $17,250 and $29,640 for 2024
   (Rev. Proc. 2023-34, section 2.06), and CBO's table has the same.

**What I expect of the second run.**

| page or comparison | expected |
|---|--:|
| `eitc-childless-expansion` | +138 to +151 |
| `keep-your-pay-act` | +5,840 to +5,854 |
| `ctc-extension` | +670 to +710 |
| `tips-`, `overtime-` and `car-loan-interest-deduction-permanent` | 8% less to 5% more than now |
| `senior-deduction-permanent` | 5% less to 20% more than now |
| `eitc_childless_2021_indexed` | 6% to 17% over |
| `biden_eitc_childless` | 12% under to 3% over |
| `ctc_extension` | 3% under to 3% over |
| the rows of the four temporary deductions | they move with their pages |

The other pages and rows of the first run stay where they are. Of the "Who pays" checks, the SALT cap should
come to 1 to 6 share points, and the other three stay within half a point of the first run. The overlaps in
Build that involve the SALT cap or gifts can move by half, because five times fewer returns itemize.

## 9. After the second run (December 27, 2026)

| page | pull request 452 | expected | second run |
|---|--:|--:|--:|
| `american-family-act-child-credit` | +1,472.5 | as in the first run | +1,467.6 |
| `ctc-expansion-2021` | +675.1 | as in the first run | +649.6 |
| `eitc-childless-expansion` | +132.5 | +138 to +151 | +131.0 |
| `keep-your-pay-act` | +5,869.5 | +5,840 to +5,854 | +5,837.4 |
| `working-americans-tax-cut` | +1,418.3 | as in the first run | +1,409.8 |
| `ctc-extension` (archived) | +757.2 | +670 to +710 | +700.6 |
| `tips-deduction-permanent` | +44.0 | 8% less to 5% more | +44.5 |
| `overtime-deduction-permanent` | +96.0 | 8% less to 5% more | +96.8 |
| `car-loan-interest-deduction-permanent` | +15.0 | 8% less to 5% more | +15.1 |
| `senior-deduction-permanent` | +215.9 | 5% less to 20% more | +244.3 |

| comparison | published | gap in 452 | expected | second run |
|---|--:|--:|--:|--:|
| `eitc_childless_2021_indexed` | 143.2 | 2.5% over | 6% to 17% over | 1.3% over |
| `biden_eitc_childless` | 162.6 | 1.1% under | 12% under to 3% over | 11.8% under |
| `ctc_extension` | 692.8 | 9.3% over | 3% under to 3% over | 1.1% over |
| `keep_senior_deduction` | 129.0 | 40.9% over | with its page | 59.4% over |
| `keep_tips_deduction` | 52.0 | 30.1% under | with its page | 29.2% under |
| `keep_overtime_deduction` | 137.0 | 41.6% under | with its page | 41.1% under |
| `keep_car_loan_deduction` | 66.0 | 80.8% under | with its page | 80.7% under |

The other rows are as in the first run. The credit for workers without children came out below its range, because
the rule for students takes away more than I thought. Of 10.3 million single workers of 19 to 23 on returns of
their own, 2.8 million study full time. `biden_eitc_childless` first ran on fiscal years 2024 to 2033, because
I had not told the row where its table begins. The figure above is for 2025 to 2034, as in the budget.

"Who pays": 5.25 share points for the SALT cap, 0.93 for the 2017 law's rates, 1.52 for its child credit and 2.78
for 2021. All are in their ranges.

**What the second run made me look at.**

1. **The value of the temporary deductions has two parts that do not fit together.** One is what a deducted dollar
   saves among returns that owe tax, from the household file. The other is the share of returns that owe tax. It
   comes from an IRS table of all returns (75.7% below $100,000), because the old file could not tell who files.
   The new file can, so both now come from it, for the same people: returns with wages, or with somebody of 65
   or older. Until now only the first filer's age counted.
2. **The high incomes that are added to the survey have too many capital gains.** Every added return has 40% of
   its income in gains and 15% in dividends, which is meant for incomes above $10 million. The IRS has 17% of
   income taxed at the capital gains rates between $1.5 and $2 million, 20% up to $5 million, 26% up to $10 million
   and 40% above (Table 3.5 for 2023, in the fit behind the SALT pages). The file has $1.6 trillion of such income
   in all, and the IRS's shares make $1.1 trillion. I found it while looking for the reason why the group above $1
   million gets 34% of a repealed SALT cap here and 52% in the Joint Committee's table. The added returns get the
   IRS's share of their class. How gains and dividends, and wages and interest, divide stays as it is.

**What I expect of the third run.** Against the second run, the pages on tips, overtime and car loans move between
2% down and 7% up, and the senior deduction between 3% and 14% down. No other page or comparison moves. The SALT cap
check comes to 3 to 5 share points and the check on the 2017 law's rates to 0.5 to 0.9. The other two move by less
than 0.1. The tables of pages that reach incomes above $1.5 million show more of the change there.

## 10. One return held two people (December 27, 2026)

The third run is done, and its figures go into the outcome below. While I wrote the test that holds the file to
CBO's counts, it had one return fewer than CBO's table has filers: 71,498 against 71,499. In one household the
householder's partner has a parent of 70 living with them, who has $49,547 of income. CBO's rules first send such a
guest to the partner's return. Then they find that a parent with that income cannot be a dependent, and count them
as a filer. The last line of that step (`4b_identify_tax_unit_relationships.do`, line 376) puts everybody who still
has no return on the householder's, this filer included. CBO's table counts filers, so it does not show that two of
them share a return. My file copied the step and added the parent's income to the householder's.

Now whoever becomes a filer on the way gets a return of their own. The file goes from 76,903 returns to 76,904, and
all the others stay as they were. This is one of 184.6 million returns with their weights, so I expect no printed
figure to move. If one does, it goes into the outcome.

## 11. Gifts above the law's limit (December 27, 2026)

The tests of Build's overlaps led to this. Two of the three overlaps that are measured on the file moved much more
than the half that section 8 allowed:

| overlap, as a share of the second proposal's amount | pull request 452 | third run |
|---|--:|--:|
| cap on gifts with a 39.6% top rate | +13.2% | +3.8% |
| cap on gifts with a repealed SALT cap | -2.4% | -0.5% |
| repealed SALT cap with a 39.6% top rate | -16.3% | -10.2% |

Most of the first two is right, because gifts are now deducted by the returns that itemize and not by five times as
many. Part of it is a fault in the draws. Among the returns with more than $10 million that itemize, 3% drew gifts
of more than 60% of their income. The class deducts $66 billion of gifts, and $35 billion of that is above the 60%.
The law does not allow it: cash gifts can be deducted up to 60% of adjusted gross income (26 U.S.C. 170(b)(1)(G)),
and other gifts have lower limits. The fitted distribution of that class has a long tail, and the draw takes it
literally. A return like that owes almost no tax, so a cap on the value of its gifts takes nothing from it.

**The change.** A drawn deduction stops where its gifts reach 60% of the return's income. The other returns of the
same class and filing status deduct more in proportion, so that the class keeps its total. A class in which no gift
passes the limit stays as it is, to the last digit. The limit is the law's, and no published score plays a part. The
SALT pages work with the fitted distribution itself. They stay as they are, and the point goes on the roadmap.

**What I expect.** The cap on gifts overlaps with the 39.6% rate by +5% to +7% and with a repealed SALT cap by -0.4%
to -1.5%. The third overlap is between -9.5% and -11%. The "Who pays" check on the SALT cap stays between 3.3 and 3.7
share points, and the other three move by less than 0.02. No page and no comparison moves by more than $0.1 billion.

## 12. Outcome (December 28, 2026)

Five runs, each after the section that announced it. The third run has the two changes of section 9, the fourth
the one return of section 10 and the fifth the limit of section 11. This is the fifth:

| page | pull request 452 | expected | final |
|---|--:|--:|--:|
| `american-family-act-child-credit` | +1,472.5 | +1,380 to +1,460 | **+1,467.6** |
| `ctc-expansion-2021` | +675.1 | +600 to +665 | **+649.6** |
| `eitc-childless-expansion` | +132.5 | +138 to +151 | **+131.0** |
| `keep-your-pay-act` | +5,869.5 | +5,840 to +5,854 | **+5,837.4** |
| `working-americans-tax-cut` | +1,418.3 | +1,390 to +1,445 | **+1,409.8** |
| `ctc-extension` (archived) | +757.2 | +670 to +710 | **+700.6** |
| `tips-deduction-permanent` | +44.0 | +43.6 to +47.6 | **+45.2** |
| `overtime-deduction-permanent` | +96.0 | +94.9 to +103.6 | **+97.9** |
| `car-loan-interest-deduction-permanent` | +15.0 | +14.8 to +16.2 | **+15.2** |
| `senior-deduction-permanent` | +215.9 | +210.1 to +237.0 | **+220.0** |

The ranges for the last four come from section 9, for the others from section 5 or 8, whichever is later.

| comparison | published | gap in 452 | expected | final |
|---|--:|--:|--:|--:|
| `tpc2026_american_family_act` | 1,353.5 | 9.0% over | 2% to 8% over | 8.6% over |
| `ctc_2021_current_law` | 553.2 | 4.2% over | 8% under to 3% over | 1.1% under |
| `ctc_extension` | 692.8 | 9.3% over | 3% under to 3% over | 1.1% over |
| `eitc_childless_2021_indexed` | 143.2 | 2.5% over | 6% to 17% over | 1.3% over |
| `biden_eitc_childless` | 162.6 | 1.1% under | 12% under to 3% over | 11.8% under |
| `tf2026_keep_your_pay_act` | 6,712.5 | 10.0% under | 9% to 12% under | 10.6% under |
| `tf2026_income_tax_limit` | 1,563.0 | 6.0% under | 4% to 8% under | 6.5% under |
| `keep_tips_deduction` | 52.0 | 30.1% under | with its page | 28.2% under |
| `keep_overtime_deduction` | 137.0 | 41.6% under | with its page | 40.5% under |
| `keep_senior_deduction` | 129.0 | 40.9% over | with its page | 43.6% over |
| `keep_car_loan_deduction` | 66.0 | 80.8% under | with its page | 80.6% under |

All 131 comparisons are there, and no other one moved. Seven came closer to their figure and four moved away. They
are all real-policy checks. The average of those stays at 27.1% over 62. No option check and no tuned row reads the
file. With one amount left out at a time the average stays at 28.0%, and the five cases that had
an amount to take away go from 49.1% to 48.4%.

| "Who pays", average gap in share points | pull request 452 | expected | final |
|---|--:|--:|--:|
| End the $10,000 SALT cap | 6.89 | 3 to 5 | **3.64** |
| The 2017 law's tax rates | 0.90 | 0.5 to 0.9 | **0.24** |
| The 2017 law's child credit | 1.67 | as in the second run (1.52) | **1.52** |
| The payments and credits of 2021 | 3.30 | as in the second run (2.78) | **2.78** |

Build's three overlaps are +5.3%, -0.7% and -10.4%, inside the ranges of section 11. Its five starting packages are
the same as before. One who-pays label changes: the Keep Your Pay Act goes from progressive to strongly progressive.

**What missed.**

- The credit for workers without children is below its range, and the Keep Your Pay Act, which has the same credit,
  just below its own. I had underestimated the rule for students (section 9).
- The American Family Act's page is $8 billion above its first range, and its gap is 0.6 points above the range I
  gave for it. I had expected most of that gap to close, because the plan of its page named too little of today's
  credit as the reason. The file now has $1,336.7B of today's credit over the ten years, where CBO projects
  $1,345.2B. It also has fewer children in families with high incomes, who get less under the bill, and the two
  changes nearly cancel. So the reason on the page was half of the story, and the page now says what is left.
- The check on the 2017 law's rates came out better than its range.
- The overlaps in Build moved much more than the tenth of section 5, and two of the three more than the half of
  section 8.
- Section 5 named five pages. Ten move.
- The senior deduction moved by $0.1 billion with the one return of section 10, where I expected nothing printed to
  move.

**What section 6 asked.** The counts of people by role are CBO's at all four stages. Before any weight changes, no
class between $25,000 and $200,000 is more than 9% off the IRS's returns. Today's child credit is 3% under the
IRS's total for 2023 (10% before) and today's earned income credit 18% under (28% before). The share of returns that
itemize is within a tenth of the IRS's in every class above $50,000.

**A second look that I had not announced.** For the pages whose table comes from the household calculation, the file
gives a total of its own for one year, beside the score's for the same year:

| page | score | file, before | file, now |
|---|--:|--:|--:|
| `top-rate-39-6` | 45.8 | 31.4 | 45.2 |
| `top-rate-45` | 106.4 | 64.0 | 105.4 |
| `middle-class-rate-cut-2pp` | -137.5 | -118.0 | -130.0 |
| `across-the-board-rate-cut-5pp` | -537.0 | -516.4 | -545.2 |
| `working-americans-tax-cut` | -113.2 | -138.2 | -125.7 |
| `tcja-rates-only` | -243.9 | -257.2 | -270.3 |
| `ctc-extension` | -74.0 | -76.2 | -67.4 |
| `salt-cap-40k-permanent` | -43.0 | -55.4 | -30.4 |
| `salt-cap-repeal` | -70.4 | -57.3 | -56.0 |

Five are nearer than before, two are further away and two are about as far. The five surtax pages hardly move and
stay 11% to 21% under their scores.

**What is still wrong with the file.** It has 61% of the pensions and 34% of the business income that CBO counts, and
115% of the wages. The earned income credit is $12 billion short below $25,000 of income. The gap that is left on the
SALT cap is above $1 million, where the Joint Committee gives 52% and the file 41%. Part of it may be the years, 2019
there and 2023 here, because owners of a business can pay their state tax through the business in most states since
then. The added returns above $1.5 million are single filers or couples, and the IRS has 10,000 heads of household
there. What remains is on the [roadmap](../ROADMAP.md).
