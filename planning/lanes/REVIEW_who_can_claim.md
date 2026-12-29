# Who can claim the child credit and the earned income credit

Written on December 29, 2026, before any proposal was scored with the change. It is the second half of item 2 in
[`planning/ROADMAP.md`](../ROADMAP.md), and it starts from the branch of pull request 474.

## 1. What is wrong today

**Everybody in the file can claim every credit.** The law does not say that. It asks for a Social Security number that
is valid for work:

- **The earned income credit** asks the filer, the spouse, and every child who counts (26 U.S.C. 32(m)).
- **The child credit** has asked the child since 2018. Since 2025 it also asks the taxpayer, or one of the two on a
  joint return (26 U.S.C. 24(h)(7), as changed by section 70104 of P.L. 119-21).
- A child who fails one of these two rules brings the $500 credit for other dependents, which only lowers tax and is
  never paid out (24(h)(4)).

The household file does not say who has such a number, and the calculator treats everybody as having one. So today's
credits come out too large, and a proposal is measured from them. Two bills would ask for any taxpayer number, which
people without a Social Security number can get, and their pages leave out what that adds. The page on the American
Family Act names the gap in its limits. The pages on the credit of 2021 and on workers without children do not.

The file also pays families with three or more children 20% more of the earned income credit of 2023 than the IRS did.
The last plan called this rule the likely reason. **It is at most half of it.** If no one who may lack a number got the
credit, those families would still have 3.6 million returns with it, and the IRS counts 3.2 million.

## 2. The sources

**The law.** [26 U.S.C. 24](https://www.law.cornell.edu/uscode/text/26/24) and the Congressional Research Service on the
child credit ([R41873](https://www.everycrsreport.com/files/2025-11-13_R41873_d1fe31ee50b2906f14508dee9cc3d4838c93f5a6.html),
November 13, 2025).

**The bills.** The American Family Act ([S. 1393](https://www.congress.gov/119/bills/s1393/BILLS-119s1393is.htm), new
section 24A(e)) and the Keep Your Pay Act
([S. 4042](https://www.govinfo.gov/content/pkg/BILLS-119s4042is/html/BILLS-119s4042is.htm), section 204) ask for a taxpayer
number of the child and of the taxpayer and switch section 24 off. S. 4042 leaves the rule of the earned income credit
as it is.

These decide who has no number:

- **Who may lack one.** George Borjas, "The Labor Supply of Undocumented Immigrants"
  ([NBER working paper 22102](https://www.nber.org/papers/w22102.pdf)), sorts the people of this same survey. A person
  born abroad counts as a legal resident if one of these holds: arrived before 1980; is a citizen; gets Social Security,
  SSI, Medicaid, Medicare or military insurance; is a veteran or in the armed forces; works for a government; lives in
  public housing or with a rent subsidy; was born in Cuba; works in an occupation that needs a license; or is married to a
  citizen or legal resident. For the occupations I take the four that the paper names as examples: physicians, registered
  nurses, air traffic controllers and lawyers. The others may lack a number.
- **How many of them do.** Pew Research Center
  ([August 2025](https://www.pewresearch.org/race-and-ethnicity/2025/08/21/u-s-unauthorized-immigrant-population-reached-a-record-14-million-in-2023/))
  counts 14.0 million people without legal status in 2023. About 6.0 million of them had some protection from
  deportation, among them 1.0 million who were released at the border. The other 5.0 million applied for asylum, were
  paroled into the country, or are in a program such as DACA, and most of these can get a work permit and a number with
  it. That leaves 9.0 of 14.0 million, or **64%**. No document gives the share, so it is an assumption.
- **How many returns they file.** The IRS's Taxpayer Advocate
  ([report of December 2024](https://taxpayeradvocate.irs.gov/wp-content/uploads/2024/12/ARC24_RR_Research_3.pdf)) counts
  3,791,421 returns for 2022 with a number that the IRS gives to people without a Social Security number. Of the 3.3
  million counted for 2023 by September 2024, 2.4 million had it for the first filer. The same share of 2022's makes
  **2.76 million returns**.

These are checks, and none of them sets anything:

- **IRS**, the earned income credit of 2023 by number of children, and the child credit of 2021 by income. Both are on the
  methods page already.
- **Joint Committee on Taxation**, JCX-19-25 of May 10, 2025
  ([table read in this copy](https://www.pillsburylaw.com/a/web/7VVw9zM1DCepU1u2oabXcV/jcx-19-25.pdf)): the House's version
  of the 2025 rule, which asked both spouses, raises $39.2 billion over fiscal 2025 to 2034. No official figure was found
  for the version that became law.
- **Joint Committee and CBO**, May 2024, as [CRS R48312](https://www.everycrsreport.com/reports/R48312.html) prints it: the
  rule on the child's number saves $12 billion of the $748 billion that extending the credit of 2017 costs.
- **Treasury Inspector General**, [March 2026](https://www.oversight.gov/sites/default/files/documents/reports/2026-03/2026400016fr.pdf):
  in two years, 3.6 million returns with an IRS number claimed about $6.9 billion of six credits.

I know the published scores that this repository compares the credit pages with. None of them is an input, and the
estimates of the American Family Act may not be used to choose who is taken to claim.

## 3. The method

1. **The survey's answers.** The builder of the household file marks every person who may lack a number, with the nine
   conditions above. A return gets six more columns: whether its filer may lack one, and how many of its children do, by
   the age bands that the two credits use. By the rule on marriage, both of a couple may lack one or neither does.
2. **Two copies.** A return with somebody who may lack a number stands in the file twice: with 64% of its weight as people
   without numbers, and with 36% as people who have them.
3. **Returns.** Families without a number file the same share everywhere, so that they add up to the IRS's 2.76 million.
   The match to the IRS's returns keeps that number in each class of income. Whoever has to file and does not leaves the
   file, as everybody does today for whom the IRS has no return. The others stay as families that file nothing.
4. **The law.** The household calculator follows the rule of each law:

   | law or proposal | child | parent |
   |---|---|---|
   | before 2018, and what was due back in 2026 | any taxpayer number | any |
   | the law of 2017, and the credit of 2021 as it was paid | Social Security number | any |
   | today, from 2025 | Social Security number | Social Security number of one |
   | the page on the credit of 2021 | as today | as today |
   | American Family Act, Keep Your Pay Act | any taxpayer number | any |

   The page on the credit of 2021 names no bill. That today's two rules stay is an assumption. The earned income credit
   asks everybody under every law and proposal here.
5. **The laws of 2017 and 2025 on tax returns** and the exemption of S. 4083 take the children from this file by class of
   income. They will take the share of them who count under each law too.

## 4. What stays, and what is left out

- **A rule of December 23, 2026.** The Treasury ended refunds of both credits for people who have a number and are neither
  citizens nor "qualified aliens", from tax year 2026
  ([T.D. 10064](https://www.govinfo.gov/content/pkg/FR-2026-12-23/html/2026-26208.htm)). I leave it out of the scores and will
  name it on the pages. It takes effect on February 22, 2027. Two suits ask judges to block it, and
  [the plaintiffs of one](https://kohenavocats.com/en/h-1b-tax-credit-lawsuit-2026-refund-withheld-january-court-dates-who-an-order-covers-how-to-claim/)
  ask for a ruling by January 15 (*Cambridge Economic Opportunity Committee v. IRS*, No. 1:26-cv-15634, in Boston, and
  *Center for Taxpayer Rights v. IRS*, No. 1:26-cv-04508, in Washington).
  The rule names today's credits and does not say what holds for a new one. The Treasury puts it at $0.7 to $2.6
  billion a year and calls that rough. My trial has $4.3 billion for 2026, well above that range. When the courts have
  ruled, this becomes a piece of work of its own.
- **Couples with one number.** A citizen's spouse without a number keeps the couple from the earned income credit. The
  rule on marriage hides these couples. They get $1.0 billion of the credit of 2023 in the file, so little depends on it.
- Everybody else who qualifies is taken to claim. No dollar amount sets a weight.
- The deductions for tips, overtime and older people also ask for a number. Their pages start from the Treasury's count of
  claims, which has that in it.

## 5. What I looked at first

I tried the method on enacted laws and on nothing else. So the checks below are not blind.

**The survey** of March 2024 has 26.4 million people who are not citizens. The conditions leave 13.75 million, 1.5 million
of them under 18, and Pew has 14.0 and 1.5 million. That the two agree is partly luck: the survey misses some newcomers,
and the conditions do not catch students and workers on temporary visas. Without the condition on Medicaid 17.7 million
would be left.

**The credit of 2023**, in billions of dollars:

| children | IRS | today's file | with the method |
|---|--:|--:|--:|
| none | 2.5 | 2.5 | 2.4 |
| one | 23.4 | 22.9 | 22.2 |
| two | 24.9 | 24.8 | 23.7 |
| three or more | 15.5 | 18.6 | 17.9 |
| all | 66.3 | 68.7 | 66.2 |

The total is right because two gaps cancel: 5% too little for families with one or two children and 16% too much for large
ones. With 74% in place of 64% the total moves by $0.1 billion, because the number of returns is the IRS's either way. If all
families without a number filed, it would be $64.7 billion.

**The credit of 2021.** For children the total stays at $218.7 billion (IRS $211.8 billion), and below $15,000 the gap falls
from 7% to 5%. For workers without children it falls from $13.7 to $13.3 billion (IRS $12.4 billion).

**Today's child credits**, with the $500 ones, are $129.2 billion in 2026 without the two rules. The child's number takes off
$0.6 billion and the parent's $1.9 billion. Over ten years that is $7.0 and $21.1 billion. **The House's version** comes to
$36.4 billion for 2026 to 2034, where the Joint Committee has $39.2 billion. The child's number alone comes to $6.3 billion, half
of the $12 billion of 2024. Of the returns without a number, 1.0 million had $2.5 billion of child credits in 2023.

## 6. What I expect

Ten years from 2026, billions of dollars. How each range was reached stands below the tables.

| page | now | expected |
|---|--:|--:|
| `american-family-act-child-credit` | +1,462.0 | +1,478 to +1,500 |
| `keep-your-pay-act` | +5,751.5 | +5,765 to +5,790 |
| `ctc-expansion-2021` | +639.0 | +610 to +632 |
| `eitc-childless-expansion` | +129.0 | +121 to +127.5 |
| `ctc-extension` (archived) | +721.0 | +708 to +722 |
| `tcja-full-extension` (archived) | +3,359.7 | +3,345 to +3,362 |
| `tcja-extension-no-salt-cap` (archived) | +4,701.6 | +4,686 to +4,705 |
| `tcja-rates-only` (archived) | +2,293.4 | +2,289 to +2,297 |
| `working-americans-tax-cut` | +1,417.9 | +1,412 to +1,424 |
| the four pages on the deductions of 2025 | | within 0.5% |
| the payroll tax pages | | within 0.2% |
| all others | | within 0.1% |

| comparison | now | expected |
|---|--:|--:|
| American Family Act, Tax Policy Center | 8.1% over | 9% to 11% over |
| credit of 2021, Tax Foundation | 3.1% under | 4% to 8% under |
| workers without children, Tax Foundation | 0.1% under | 1% to 6% under |
| workers without children, Treasury | 13.5% under | 14% to 19% under |
| Keep Your Pay Act, Tax Foundation | 11.9% under | 11.3% to 11.8% under |
| child credit of the 2025 law, Joint Committee | 4.1% over | 0.4% to 2.2% over |
| extending the child credit of 2017 | 6.9% under | 7% to 9% under |
| the 2017 law, CBO | 15.6% under | 15.6% to 16.3% under |
| all others | | within 0.3 points |

- **Child credits by the month.** Both bills pay the same children as before, so only today's credit changes. It falls by $28.1
  billion over ten tax years, about $27 billion of it inside the ten fiscal years. The file itself moves today's credit by $3 billion.
- **The credit of 2021.** Families without a number got 2.1% of it in the trial, and children without one would add 0.7%.
  Of about $2,000 billion over ten years that is $55 billion, and $37 billion of it is in today's credit already.
- **Workers without children.** On enacted laws the step from the credit of 2023 to the one of 2021 falls by 3.0%.
- **The credit of 2017** loses the children without a number, $7 billion over ten years. The older one never asked them.
- **The child credit of the 2025 law** loses both parts, $22 to $25 billion over its years.

On average the real-policy checks should stay between 27.0% and 27.6% over 71 (27.2% now). Six of the eight comparisons
above get further from their figure. The amounts with economic feedback should move with their scores, and elsewhere by less than
0.3%. In "Who pays" no share should move by more than 1 point, and on the pages of the four child and worker credits more
of the money should go to the lowest fifth. The family checks on the methods page should read as in section 5.

## 7. What would show that the method is wrong

- A class of income in which the match has no solution, or a weight above 15 times the survey's.
- The House's version of the 2025 rule more than a third away from the Joint Committee's $39.2 billion.
- A child credit of 2021 further from the IRS's than today in more than two of the seven classes.
- A page outside these ranges for a reason that this plan does not name.

The method will not be changed to bring a comparison closer. The outcome goes below, misses included.

## 8. Added on December 29, after the first run

**What I had missed.** The comparison for the credit of 2021 (`ctc_2021_current_law`) is with
[Tax Foundation](https://taxfoundation.org/blog/child-tax-credit-expansion-cost/), whose appendix says who may claim. Its
versions of the 2021 credit accept the IRS's number for people without a Social Security number, for the child and for the
parents. Its other options keep today's two rules. I read that part only after the first run, when I wanted to write that the page
does not say how it treats these families. The first run gave the comparison today's two rules, and it came to $517.0 billion,
6.5% under Tax Foundation's $553.2 billion.

**The change.** The comparison takes the design that its document prints: either number will do under the proposal, and today's
credit keeps its two rules. It already leaves out 17-year-olds and counts calendar years for the same reason. The page keeps today's
two rules, because it names no bill and a law that only lengthened the credit of 2021 would leave them in place. The page will
say what the proposal costs if either number is enough. No other comparison changes. The Tax Policy Center's brief describes
the American Family Act as I score it, and the pages of Tax Foundation and Penn Wharton on the other two credits say nothing
about numbers.

**What I expect.** If everybody had a number the comparison would come to $532.9 billion. The two rules take $28 to $30 billion
off today's credits over these ten tax years, and under the proposal they take nothing. So:

| | now | expected |
|---|--:|--:|
| credit of 2021, Tax Foundation | 6.5% under | 1% to 2% over ($558 to $566 billion) |
| the page, if either number were enough | | $44 to $49 billion more than its score |

I know that this brings the comparison closer, and by how much. The reason for it is the document's own table.

## 9. The outcome, December 29

**Every page and every comparison is inside its range.** The ten years are 2026 to 2035 on the pages, in billions of dollars.

| page | before | now | expected |
|---|--:|--:|--:|
| `american-family-act-child-credit` | +1,462.0 | +1,485.4 | +1,478 to +1,500 |
| `keep-your-pay-act` | +5,751.5 | +5,767.1 | +5,765 to +5,790 |
| `ctc-expansion-2021` | +639.0 | +616.3 | +610 to +632 |
| the same, if either number were enough | | +662.4 | $44 to $49 billion more |
| `eitc-childless-expansion` | +129.0 | +125.4 | +121 to +127.5 |
| `ctc-extension` (archived) | +721.0 | +714.8 | +708 to +722 |
| `tcja-full-extension` (archived) | +3,359.7 | +3,354.5 | +3,345 to +3,362 |
| `tcja-extension-no-salt-cap` (archived) | +4,701.6 | +4,696.4 | +4,686 to +4,705 |
| `tcja-rates-only` (archived) | +2,293.4 | +2,293.2 | +2,289 to +2,297 |
| `working-americans-tax-cut` | +1,417.9 | +1,416.4 | +1,412 to +1,424 |

The deduction for older people moves by 0.15%, and no other page by more than 0.05%.

| comparison | before | now | expected |
|---|--:|--:|--:|
| American Family Act, Tax Policy Center | 8.1% over | 9.9% over | 9% to 11% over |
| credit of 2021, Tax Foundation, on its own terms (section 8) | 3.1% under | 1.5% over | 1% to 2% over |
| workers without children, Tax Foundation | 0.1% under | 2.8% under | 1% to 6% under |
| workers without children, Treasury | 13.5% under | 15.8% under | 14% to 19% under |
| Keep Your Pay Act, Tax Foundation | 11.9% under | 11.7% under | 11.3% to 11.8% under |
| child credit of the 2025 law, Joint Committee | 4.1% over | 1.2% over | 0.4% to 2.2% over |
| extending the child credit of 2017 | 6.9% under | 7.7% under | 7% to 9% under |
| the 2017 law, CBO | 15.6% under | 15.8% under | 15.6% to 16.3% under |

The real-policy checks average 27.2% over the same 71, as before. 31 of them are within 15% (32 before), because the
comparison with the Treasury passed that line. The option checks do not move.

**One expectation was wrong.** I expected more of the money on the four credit pages to go to the lowest fifth of families.
Its share fell: from 12.2% to 11.5% for the American Family Act, from 15.8% to 15.2% for the credit of 2021 and from 4.3% to
4.1% for the Keep Your Pay Act. It stayed at 31.8% for workers without children. The match is the reason. The IRS's returns
with a child credit now have to be met by children who have a number, so more of the other children end up on returns too:
71.58 million are on returns (71.39 before) and 1.55 million are in families that file nothing (1.74 before), most of them in
the lowest fifth. On the page for 2021 the rule for parents also takes out poor families. No share moved by more than 0.8
points, which is inside the 1 point of the plan.

**Beside the IRS's payments** the file reads as in section 5, with one difference. The child credit of 2021 comes to $217.0
billion and not to the $218.7 billion of the trial, which had not yet taken off the children without a number. The IRS has $211.8
billion. Five of the seven classes of income are closer than before and two are 0.2 and 0.4 points further away. The largest gap is
5% (7% before).

**Nothing in section 7 happened.** The match meets all 48 of its counts by class of income (36 before), and the largest weight
is 12.9 times the survey's. The House's version of the rule is 7% away from the Joint Committee's.

**How much the one assumption matters.** I scored the pages again with 50% and with 80% in place of 64%:

| page | 50% | 64% | 80% |
|---|--:|--:|--:|
| `american-family-act-child-credit` | +1,485.1 | +1,485.4 | +1,485.7 |
| `ctc-expansion-2021` | +618.1 | +616.3 | +614.2 |
| `eitc-childless-expansion` | +126.0 | +125.4 | +124.9 |
| `keep-your-pay-act` | +5,767.4 | +5,767.1 | +5,766.8 |

**A sentence that had no basis.** The comparison with the Treasury's credit for workers without children said that the budget does
not say how it treats students. It was written without opening the budget. Its
[chapter on receipts](https://www.govinfo.gov/content/pkg/BUDGET-2025-PER/pdf/BUDGET-2025-PER-5-3.pdf) names the line as the
return of the credit of 2021, which left most full-time students under 24 out, and so does the calculator. The sentence is gone.

**Why that comparison is 15.8% under.** The White House
[counted 19 million](https://bidenwhitehouse.archives.gov/omb/briefing-room/2024/03/11/fact-sheet-the-presidents-budget-for-fiscal-year-2025)
workers and couples who would gain, by about $800 each on average. The file has 15.4 million for 2024, by $840. So the file has
fewer people who would gain, and not smaller gains. A draft note on the gap says this and waits for the owner.

**Also left out**, beside what section 4 names:

- The payments of 2021 asked for a number too. The check of "Who pays" beside the Tax Policy Center's table on that law does not
  count it.
- The archived page `ctc-extension` prices the credit for children alone. The $500 credits that children without a number
  bring under the 2017 law are not in it.

**What is next.** The rule on the child saves half here of what the Joint Committee and CBO expected, so the file may have too few
children without a number. And the match could now meet the IRS's returns by number of children, because the file knows who has
a number. Families with three or more children still get 16% too much of the earned income credit.
