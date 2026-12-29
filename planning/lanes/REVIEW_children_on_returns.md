# Where the household file puts children

Written on December 28, 2026, before any proposal was scored on a changed file. It is the point "Where the
household file puts children" in [`planning/ROADMAP.md`](../ROADMAP.md). It starts from the branch of pull
request 463.

## 1. What is wrong today

The household file holds the tax returns that the people of a Census survey could file. Its weights are set to
the IRS's number of returns and their income in 2023, by class of income and filing status. The scores of the
child and earned income credits add up its families, and most "Who pays" tables read it.

**Too few returns with children have low incomes, and too many have middle and high ones.** This is the law of
2023 on the returns of 2023, in millions of returns and billions of dollars:

| income | refunded child credit, IRS | file | child credit against tax, IRS | file | earned income credit, IRS | file |
|---|--:|--:|--:|--:|--:|--:|
| under $10,000 | 1.2 / 1.0 | 0.7 / 0.4 | 0 / 0 | 0 / 0 | 4.7 / 4.6 | 3.1 / 3.0 |
| $10,000 to $15,000 | 1.9 / 2.8 | 1.0 / 1.5 | 0.2 / 0 | 0 / 0 | 4.2 / 9.7 | 3.2 / 6.2 |
| $15,000 to $20,000 | 2.3 / 4.5 | 1.6 / 2.9 | 0.5 / 0.2 | 0 / 0 | 3.6 / 14.1 | 3.1 / 9.8 |
| $20,000 to $25,000 | 2.1 / 4.6 | 1.4 / 3.1 | 1.4 / 0.5 | 1.3 / 0.3 | 2.4 / 11.6 | 2.0 / 8.8 |
| $25,000 to $50,000 | 7.4 / 15.9 | 6.6 / 13.5 | 9.9 / 11.8 | 10.1 / 12.0 | 8.6 / 25.4 | 8.5 / 25.4 |
| $50,000 to $75,000 | 2.1 / 4.1 | 1.7 / 3.3 | 6.9 / 15.2 | 7.0 / 15.6 | 1.0 / 0.9 | 1.2 / 1.3 |
| $75,000 to $200,000 | 0.7 / 1.5 | 0.4 / 0.6 | 15.3 / 42.9 | 16.4 / 48.2 | 0 / 0 | 0 / 0 |
| $200,000 and more | 0 / 0.1 | 0 / 0 | 4.7 / 13.9 | 4.7 / 14.0 | 0 / 0 | 0 / 0 |
| all | 17.6 / 34.5 | 13.4 / 25.4 | 38.9 / 84.4 | 39.4 / 90.1 | 24.4 / 66.3 | 21.1 / 54.5 |

**Too many children are on no return at all.** The file has 4.9 million of them in 2.9 million families, 70% of
which have no income. They are what the survey has beyond the IRS's returns in each class of income and status, and
nothing asks how many children the returns should have. The survey also misses children: it has 68.4 million under
18, and CBO 73.1 million. The credit pages scale every family with children up to CBO's number.

**A parent in somebody else's home counts as a head of household.** The law gives that status to someone who pays more
than half of what the home costs. The file gives it to every unmarried filer with a dependent, as CBO's programs do.
Of 20.1 million, 9.1 million share the home with another filer, and 4.8 million of those have less income than the
other.

**What this did in 2021.** For that year the child credit was paid in full to families with little or no income, so
the IRS's figures show who has the children. They are the only outcome of such a law. The file has the incomes of
2023, which I carry back to 2021 with CBO's wages per return, and CBO's number of children for 2021:

| income | IRS, early count | the file, every family claims |
|---|--:|--:|
| under $15,000 | 26.1 | 30.5 |
| $15,000 to $30,000 | 37.7 | 32.0 |
| $30,000 to $50,000 | 41.7 | 38.8 |
| $50,000 to $100,000 | 53.6 | 57.2 |
| $100,000 to $200,000 | 41.0 | 47.3 |
| $200,000 to $250,000 | 4.8 | 5.1 |
| $250,000 and more | 6.9 | 7.1 |
| all, $ billions | 211.8 | 218.0 |

The total is 3% over. The classes are off by up to 17% and hide each other.

## 2. The sources

- **IRS**, Statistics of Income for 2023, table 3.3: returns with a refunded child credit and returns with a credit for
  children and other dependents against the tax, by class of income. It is in the repository. Table 1.2 for the
  returns by status, as before.
- **Law on heads of household:** section 2(b) of the tax code, and IRS Publication 501.
- **CBO**, demographic projections of January 2026: the number of children in 2023. In the repository.

Sources of the checks, none of which sets a weight:

- **IRS**, table 3.3 for 2023: the dollars of both child credits, and the earned income credit.
- **IRS**, table 2.5 for 2023, the earned income credit by number of children, as the Congressional Research Service
  prints it ([R43805](https://www.everycrsreport.com/files/2026-09-14_R43805_98db5efec04e335c27966dc3c98d56cdc45fc1ee.html),
  table A-2).
- **IRS**, [preliminary data for 2021](https://www.irs.gov/pub/irs-soi/soi-a-inpre-id2303.pdf), table 1: the payments in
  advance and the credit on the return, by class of income. The final table 3.3 for 2021 has $115.9 billion on the
  returns (early count: $122.1 billion). It does not have the payments in advance. The Treasury's inspector general
  counts $93.5 billion of those ([report 2023-47-035](https://www.tigta.gov/sites/default/files/reports/2025-08/202347035fr.pdf),
  p. 2), so the final total is about $209.4 billion.
- **Census Bureau and IRS**, [working paper CES-WP-26-49](https://www2.census.gov/ces/wp/2026/CES-WP-26-49.pdf), August 2026:
  who claimed the credit of 2021. Of 3.1 million families that qualified and got nothing, 47% filed no return. They
  left $6.9 billion.
- **Treasury**, [tax benefits for families, 2023](https://home.treasury.gov/system/files/131/Benefits-to-Families-from-Major-Family-and-Education-Tax-Provisions-Summary-CL-2023-06032022.pdf):
  3.8 million couples gain from the higher income limit that the earned income credit has for couples.

I have looked at no published score of a proposal for this work, and none is an input.

## 3. The method

1. **Heads of household.** An unmarried filer with a dependent is one if nobody else in the home has more income, counting
   all of Social Security. The others are single filers with children. Nobody asks the survey's people who pays for the
   home, so income stands in for it. That is an assumption.
2. **The match to the IRS's returns** gains two counts in each class of income: returns with a refunded child credit, and
   returns with a credit for children or other dependents against the tax. Who gets which credit is worked out on each
   return with the law of 2023. The weights still move as little as possible (the smallest change in entropy) and still
   meet the returns and the income of every status. A count is used only where at least 20 of the file's returns can
   meet it. If a class has no solution with the counts, it keeps the solution without them, and a test names it.
3. **Children on no return.** The returns have their children first. The families the survey has beyond that, which file
   nothing, are scaled so that all children under 18 add up to CBO's number for 2023.

## 4. What stays

- Every family that qualifies is taken to claim a credit, as now. The pages say how much of the money goes to families
  that file nothing, and what the study of 2021 found.
- The number of children by age and year on the credit pages is CBO's.
- Who is on a return together, the incomes, the deductions and the growth of incomes do not change.
- No class of income gets a target for dollars of a credit or for the earned income credit.

## 5. What I looked at first

I tried the method on the enacted laws of 2023 and 2021, and on nothing else. So the checks below are not blind. I also
tried it without step 1. It fits about as well, but only by giving children to half of the couples with $10,000 to
$20,000, and 4.24 million couples then gain from the higher limit of the earned income credit. With step 1 there
are 3.67 million, where Treasury has 3.8 million.

| check, law of 2023 | IRS | today's file | with the method |
|---|--:|--:|--:|
| refunded child credit, $ billions | 34.5 | 25.4 | 32.5 |
| child credit against tax, $ billions | 84.4 | 90.1 | 89.4 |
| earned income credit with children, $ billions | 63.8 | 52.6 | 65.9 |
| its returns, millions | 17.7 | 15.6 | 18.5 |
| with one child / two / three or more | 8.7 / 5.8 / 3.2 | 7.9 / 4.7 / 3.0 | 8.6 / 6.0 / 3.9 |
| earned income credit without children, $ billions | 2.5 | 1.9 | 1.7 |

In every class from $10,000 to $40,000 the earned income credit comes within 6% of the IRS's dollars, where today's
file is up to 36% short. The credit without children gets a little worse, because single filers with children take the place of some
without. In all, 71.1 million children under 18 are on a return and 2.0 million on none.

For 2021, in billions of dollars:

| income | IRS, early count | every family claims | those on a return in 2023 |
|---|--:|--:|--:|
| under $15,000 | 26.1 | 28.9 | 22.4 |
| $15,000 to $30,000 | 37.7 | 39.4 | 39.3 |
| $30,000 to $50,000 | 41.7 | 40.1 | 40.1 |
| $50,000 to $100,000 | 53.6 | 56.5 | 56.5 |
| $100,000 to $200,000 | 41.0 | 42.1 | 42.1 |
| $200,000 to $250,000 | 4.8 | 4.9 | 4.9 |
| $250,000 and more | 6.9 | 6.8 | 6.8 |
| all | 211.8 | 218.8 | 212.2 |

1.2 million families with children are on no return, near the 1.5 million of the study.

## 6. What I expect

Ten years from 2026, billions of dollars. On the enacted laws of section 5 the credit of 2023 and the larger one of 2021 both rise by
1% or less for all families together, so the difference between them should move little. What moves it is where the families are.

| page | now | expected |
|---|--:|--:|
| `ctc-expansion-2021` | +649.6 | +630 to +665 |
| `american-family-act-child-credit` | +1,467.6 | +1,440 to +1,495 |
| `ctc-extension` (archived) | +700.6 | +665 to +700 |
| `eitc-childless-expansion` | +131.0 | +124 to +131 |
| `keep-your-pay-act` | +5,736.2 | +5,690 to +5,780 |
| `working-americans-tax-cut` | +1,409.8 | +1,390 to +1,430 |
| `tcja-full-extension` (archived) | +3,350.4 | +3,300 to +3,400 |
| `tcja-extension-no-salt-cap` (archived) | +4,692.4 | +4,640 to +4,740 |
| `tcja-rates-only` (archived) | +2,294.8 | +2,280 to +2,310 |
| `senior-deduction-permanent` | +220.0 | +216 to +224 |
| `overtime-deduction-permanent` | +97.9 | +96 to +100 |
| `tips-deduction-permanent` | +45.2 | +44 to +46.5 |
| `car-loan-interest-deduction-permanent` | +15.2 | +14.9 to +15.5 |

The payroll pages and the page on the limit for employer health plans take tax rates from the file. I expect them to move by
less than 0.5%. No other score reads the file. In the view with economic feedback the 22 pages whose
change in work comes from the file, and the two on the 2017 law, move by less than 1% of their total.

| comparison | gap now | expected |
|---|--:|--:|
| `tpc2026_american_family_act` | 8.6% over | 6% to 11% over |
| `ctc_2021_current_law` | 1.1% under | 4% under to 1% over |
| `ctc_extension` | 9.6% under | 10% to 14% under |
| `eitc_childless_2021_indexed` | 1.3% over | 4% under to 1% over |
| `biden_eitc_childless` | 11.8% under | 12% to 17% under |
| `tf2026_keep_your_pay_act` | 12.1% under | 11% to 13% under |
| `tf2026_income_tax_limit` | 6.5% under | 5% to 8% under |
| `tcja_full_extension` | 15.9% under | 14% to 18% under |
| `tcja_no_salt_cap` | 8.0% under | 7% to 9% under |
| `tcja_rates_only` | 10.0% under | 9% to 11% under |
| `pl119_21_child_tax_credit` | 1.3% over | 5% under to 1% over |
| `pl119_21_personal_exemption_termination` | 2.6% under | 1% to 5% under |
| `pl119_21_rate_extension`, `pl119_21_standard_deduction`, `pl119_21_qbi_199a` | 4.4%, 17.7%, 2.9% under | within a point |
| the four deductions | 28.2%, 40.5%, 80.6% under, 43.6% over | with their pages |

The payroll comparisons move by less than half a point. Nothing else should move.

**"Who pays".** The four checks stand at 0.2 (the 2017 law's rates), 1.5 (its child credit), 2.8 (the payments and credits of
2021) and 3.6 share points (the SALT cap). I expect 0.1 to 0.5, 1.0 to 2.0, 1.5 to 3.0 and 3.4 to 3.8.

**Build.** The overlaps that are measured on the file move by up to a tenth of each.

## 7. What would show that the method is wrong

- A class of income below $500,000 without a solution, or a weight more than 15 times the survey's. In the trial the
  largest was 12.2 times the survey's, and it is 6.4 times in today's file.
- The tax before credits, or the income, of any class off by more than it is now.
- The earned income credit further from the IRS than today in the classes from $5,000 to $50,000 taken together.
- A page outside section 6 that moves by more than half a percent.

If one of these happens, I look for the reason first and say here what I did.

## 8. After the first run: the income limits of single filers with children (December 28)

The first run is done, and its results go into the outcome at the end. Looking up the 2021 credit for a table I found one
thing that the new rule for heads of household changes and that section 3 left out.

**What is wrong.** The file now has single filers with a child, because somebody with more income in their household is the
one who may file as head of household. The 2021 law shrinks its larger amounts from $150,000 for a couple, $112,500 for a
head of household and $75,000 for anybody else (26 U.S.C. 24(i)(4)(B)). The calculator has one limit for everybody without a
spouse. On the page for the 2021 credit it is $112,500, which is too high for a single filer. In the check of who gets the
payments and credits of 2021 it is $75,000, which is too low for a head of household, and that was wrong before this lane too.

**What I change.** Both get the three limits of the law.

**What stays.** The American Family Act has one limit for every return that is neither joint nor separate, $112,500 and then
$300,000 (S. 1393, new section 24A(b)(2)(D)), and S. 4042 copies it. The recovery payments of 2021 already have their three
limits in the calculator, and today's child credit has $200,000 for everybody without a spouse.

**What I expect.** Next to nothing, because few single filers with a child have more than $75,000. I tried it on the page
before I wrote this section: the ten years go from $639.7 billion to $638.9 billion, and the comparison with Tax Foundation
from 3.0% to 3.2% under. The check of who gets the 2021 payments and credits, which I have not run, should move by less than
a tenth of a share point. Nothing else reads these limits.

## 9. Outcome (December 28, 2026)

**The file.** The match meets all 21 counts of returns with a child credit. It meets the number of returns and their
income in 49 of its 53 groups. Heads of household above $1 million have too few rows in the survey, so only their
number is met, and the three groups of returns without income or with losses are not in the survey at all. The file
has 98.6% of the IRS's returns and 100.9% of their income. The largest weight is 12.4 times the survey's. Of 73.1
million children under 18, as many as CBO counts, 71.4 million are on a return (65.1 million before) and 1.7 million
on none (4.9 million). 21.5 million returns are heads of household, where the IRS counts 21.6 million, and about 3
million single filers have a child or another dependent.

**What section 7 watches for did not happen.** Every group of returns with an income below $500,000 has a solution.
The income tax before credits is as close to the IRS as before or closer in every class of income but one, $20,000 to
$25,000, where it goes from 3.7% to 3.8% over. The earned income credit in the classes from $5,000 to $50,000 comes to
$65.7 billion. The IRS has $64.4 billion, and the older file had $52.6 billion. No page outside section 6 moved by
more than half a percent.

**Beside what the IRS paid**, in billions of dollars. None of these amounts sets a weight. I had seen them before, so
this is no blind test.

| credit | IRS | before | now |
|---|--:|--:|--:|
| child credit of 2021, under $15,000 | 26.1 | 30.5 | 27.9 |
| $15,000 to $30,000 | 37.7 | 32.0 | 39.6 |
| $30,000 to $50,000 | 41.7 | 38.8 | 40.7 |
| $50,000 to $100,000 | 53.6 | 57.3 | 56.6 |
| $100,000 to $200,000 | 41.0 | 47.2 | 42.1 |
| $200,000 to $250,000 | 4.8 | 5.1 | 4.9 |
| $250,000 and more | 6.9 | 7.1 | 6.8 |
| in all | 211.8 | 218.0 | 218.7 |
| child credit of 2023, off the tax | 84.4 | 90.1 | 90.1 |
| paid out | 34.5 | 25.7 | 32.6 |
| earned income credit of 2023, no child | 2.5 | 2.0 | 1.9 |
| one child | 23.4 | 20.7 | 22.9 |
| two | 24.9 | 19.2 | 24.8 |
| three or more | 15.5 | 13.9 | 18.6 |
| in all | 66.3 | 55.8 | 68.3 |

**The pages**, fiscal 2026 to 2035:

| page | before | expected | result | |
|---|--:|--:|--:|---|
| `ctc-expansion-2021` | +649.6 | +630 to +665 | **+638.9** | inside |
| `american-family-act-child-credit` | +1,467.6 | +1,440 to +1,495 | **+1,461.9** | inside |
| `ctc-extension` | +700.6 | +665 to +700 | **+721.0** | above the range |
| `eitc-childless-expansion` | +131.0 | +124 to +131 | **+122.0** | below the range |
| `keep-your-pay-act` | +5,736.2 | +5,690 to +5,780 | **+5,746.2** | inside |
| `working-americans-tax-cut` | +1,409.8 | +1,390 to +1,430 | **+1,418.0** | inside |
| `tcja-full-extension` | +3,350.4 | +3,300 to +3,400 | **+3,358.5** | inside |
| `tcja-extension-no-salt-cap` | +4,692.4 | +4,640 to +4,740 | **+4,700.4** | inside |
| `tcja-rates-only` | +2,294.8 | +2,280 to +2,310 | **+2,293.2** | inside |
| `senior-deduction-permanent` | +220.0 | +216 to +224 | **+222.1** | inside |
| `overtime-deduction-permanent` | +97.9 | +96 to +100 | **+97.5** | inside |
| `tips-deduction-permanent` | +45.2 | +44 to +46.5 | **+44.9** | inside |
| `car-loan-interest-deduction-permanent` | +15.2 | +14.9 to +15.5 | **+15.2** | inside |

The payroll pages moved by less than $0.03 billion. With economic feedback 25 of the 73 totals move by more than $0.05
billion. I had expected less than 1% on the 24 that use the file for the change in work. Three move by more, because
their scores do: the credit for workers without children (−6.7%), the archived child credit (+3.0%) and the credit of
2021 (−1.04%).

**The comparisons:**

| comparison | before | expected | result | |
|---|--:|--:|--:|---|
| `tpc2026_american_family_act` | 8.6% over | 6% to 11% over | 8.1% over | inside |
| `ctc_2021_current_law` | 1.1% under | 4% under to 1% over | 3.1% under | inside |
| `ctc_extension` | 9.6% under | 10% to 14% under | 6.9% under | above the range, closer |
| `eitc_childless_2021_indexed` | 1.3% over | 4% under to 1% over | 5.6% under | below the range |
| `biden_eitc_childless` | 11.8% under | 12% to 17% under | 17.9% under | below the range |
| `tf2026_keep_your_pay_act` | 12.1% under | 11% to 13% under | 12.0% under | inside |
| `tf2026_income_tax_limit` | 6.5% under | 5% to 8% under | 6.0% under | inside |
| `tcja_full_extension` | 15.9% under | 14% to 18% under | 15.7% under | inside |
| `tcja_no_salt_cap` | 8.0% under | 7% to 9% under | 7.8% under | inside |
| `tcja_rates_only` | 10.0% under | 9% to 11% under | 10.0% under | inside |
| `pl119_21_child_tax_credit` | 1.3% over | 5% under to 1% over | 4.1% over | above the range |
| `pl119_21_personal_exemption_termination` | 2.6% over | 1% to 5% under | 2.4% over | inside, see below |
| `pl119_21_rate_extension` | 4.4% under | within a point | 4.5% under | inside |
| `pl119_21_standard_deduction` | 17.7% under | within a point | 17.9% under | inside |
| tips, overtime, car loans | 28.2%, 40.5%, 80.6% under | with their pages | 28.6%, 40.7%, 80.6% under | inside |
| older people | 43.6% over | with its page | 45.0% over | inside |

`pl119_21_qbi_199a` did not move. The exemptions' line raises money. "2.6% under" in section 6 meant that it raises
2.6% less than the Joint Committee says, and the scorecard writes the same gap as 2.6% over. Eighteen comparisons
moved, seven of them toward their figure. The real-policy checks go from 28.3% to 28.4% over 71, with 29 within 15%
(30 before).

**Why the misses.** Two calculations start from the children on the file's tax returns and do not set them to CBO's
number: the archived page on the child credit, which keeps them the same in every year, and the two tax laws, where
they fall as fast as CBO projects. The file has 3.1 million more children than before and 6.3 million more on returns,
which I had not thought of when I wrote section 6. So the credit's extension costs more and the 2025 law's credit line
rises. The credit for workers without children falls by more than I expected. In each class of income the number of
single filers is the IRS's, so a single filer with a child takes the place of one without. The file had too few
returns with this credit before, 5.5 million where the IRS counts 6.8 million, and it has 5.1 million now. I changed
nothing because of these misses.

**"Who pays".** The four checks read 0.2, 1.4, 2.8 and 3.6 share points, all inside their ranges. 16 of the site's
tables move, and five of them by two points or more in one group: the credits of 2021, of the American Family Act, of
the 2017 law and for workers without children, and the Keep Your Pay Act. The others move by about half a point or
less. The lowest fifth gets 16% of the 2021 credit, where the page had 24%, and the second 34%, where it had 26%,
because far fewer children are in families that file nothing.

**Build.** The three overlaps that are measured on the file moved by less than a tenth of a percent. I had expected up
to a tenth of each.

**How much the rule for heads of household matters.** With CBO's rule, and the match to the IRS's counts kept, the
2021 credit would cost $649.6 billion, the one for workers without children $126.4 billion, the archived extension
$716.9 billion and the American Family Act $1,471.3 billion. No other page would differ by more than 0.2%.

**What is still wrong or thin.**

- Families with three or more children get 20% too much of the earned income credit, and workers without children 22%
  too little.
- The file has 3.8 million children of 17 and CBO 4.4 million. Before this lane it had 4.0 million. The credit pages
  weigh those families up, by up to 30%.
- From $100,000 to $200,000, 24 families in the survey stand for all returns with a refunded credit, at about six
  times their weight. From $500,000 up there were fewer than 20, so nothing is matched there.
- The American Family Act is 8.1% over the Tax Policy Center. The same steps come within 4% of what the IRS paid in
  2021, so the families in the file don't explain it.

**Found on the way.**

- The plan for the 2017 law says in its section 8 that the method gives $313 billion for 2026, and
  `docs/METHODOLOGY.md` had repeated it. That sum added the response where it should have taken it off. The right
  figure is $294 billion. No score used it. A dated line under that plan says so.
- The page on the Keep Your Pay Act called the bill's and the law's amounts for 2026 "today's". It names the year now.
- The table in `docs/VALIDATION.md` still had that bill's score from before the rates took CBO's income by bracket.
- A test wrote the table of marginal values over the committed one while other tests read it. It writes to its own
  folder now.
