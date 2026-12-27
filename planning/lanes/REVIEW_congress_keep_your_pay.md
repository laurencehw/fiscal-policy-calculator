# A $75,000 standard deduction: the Keep Your Pay Act

**Date:** December 27, 2026. **Branch:** `claude/new-congress-keep-your-pay`.
**Status:** sections 1 to 7 were written before any score of the bill was computed or opened.

## 1. What this is for

The fourth of six pages on proposals that the Congress of January 2027 may debate. S. 4042 was
introduced on March 10, 2026 by Senator Booker. It more than doubles the standard deduction, raises the
two highest tax rates, widens the earned income credit for workers without children, and pays the
monthly child credit of the American Family Act. The calculator can price the last three with methods it
has. It has none for the standard deduction, which is by far the largest part.

Penn Wharton, the Budget Lab at Yale and Tax Foundation have scored the bill. I have not opened their
figures. The calculator's own answer goes into this file first.

## 2. The bill

Read again on December 27 at
[govinfo](https://www.govinfo.gov/content/pkg/BILLS-119s4042is/html/BILLS-119s4042is.htm).

- **Section 101, the standard deduction.** $37,500 for a single person, $75,000 for a couple and
  $56,250 for a head of household, for taxable years 2026 to 2035. These are 2026 amounts. They rise from
  2027 with the chained CPI, as today's do. Today's amounts in 2026 are $16,100, $32,200 and $24,150. The
  extra amounts for people who are 65 or blind stay, and so do the deductions that the 2025 law put beside
  the standard one. The bill changes nothing in the alternative minimum tax, which does not allow the
  standard deduction, so that tax takes part of the gain back from some couples.
- **Section 102, the rates.** 35% becomes 41% and 37% becomes 43%, for the same years. The brackets stay
  where they are. Tax on gains and dividends does not change.
- **Section 201, workers without children.** The credit's two rates double to 15.3%. It is paid on up to
  $9,820 of earnings and falls from $11,610 of income, or about $7,300 more for a couple. These are 2026
  amounts and rise with the chained CPI. Ages 19 and up (24 for students, 18 for people who were in foster
  care or homeless), with no upper limit.
- **Section 202** makes the federal payments to Puerto Rico and the other possessions for their own
  credits permanent. **Section 203** lets a family whose earnings fell use the year before's.
- **Section 204, the child credit.** The American Family Act's, with later base years. $300 a month is a
  2026 amount here (there it is a 2025 amount), and the first income line of $150,000 or $112,500 is a 2024
  amount (there a 2023 amount). The $500 credit for other dependents stays and is not refundable.

## 3. The method, fixed now

**Standard deduction and rates.** On the IRS returns of 2023 that price the SALT cap and the limit in
S. 4083 (`salt_itemizers.py`, `tax_exemption.py`): 15 income classes, four filing statuses, 24 incomes in
each class, who itemizes, who is older, and the 2025 law's added deductions. Each return's tax before
credits is worked out three times in every year: today, with the larger deduction, and with the higher
rates on top. The first difference is the deduction's cost and the second is what the rates raise.

- A return takes whichever is better for it, itemizing or the standard deduction, after the alternative
  minimum tax. People who stop itemizing get the small deduction for gifts that the 2025 law gives to
  people who do not itemize.
- Credits other than the child credit keep their share of the tax that is left, as in S. 4083's page, and
  the part of them that is refundable is paid out when the tax falls.
- Today's child credit no longer takes part of the tax, because the new one is refundable.

**The response.** The rates part loses the share that the rate pages lose to people's response
(`TaxPolicy` for 6 points on the two highest brackets). The larger deduction gets no response. It lowers
the rate on the next dollar for tens of millions of people, but the Joint Committee on Taxation puts the
response at these incomes near zero (JCX-2-17, p. 18), and S. 4083's page leaves it out for the same reason.

**The child credit.** `monthly_child_credit.py` with this bill's base years. The $500 credit for other
dependents is limited by the tax under the bill, and no longer by today's.

**Workers without children.** `credits_current_law.py`, worker by worker, with this bill's amounts.

**The page** scores the whole bill, FY2026–2035, and names the four parts. A tax year is booked in the
fiscal year of the same number, as on every page. That is a known fault, and the first item on the
roadmap.

**"Who pays"** comes from the Census file as it is, because the credits reach families that file no return
and the copy matched to IRS totals has lost most of them. The file's own effect of the deduction and the
rates is scaled to the amount from the returns, and the page says by how much. The credits need no scaling.

**The comparison.** One row, for the whole bill. It stands beside Tax Foundation's conventional figure if
Tax Foundation prints one for the bill as introduced, as on S. 4083's pages. If it does not, the row takes
Penn Wharton's, and then the Budget Lab's. The page names every other figure I find for the same bill, and
says what the parts come to beside theirs where they print parts.

## 4. What I expect

Worked out by hand from the number of returns by income and the tax rate on the extra deduction, and from
the scores of the American Family Act and of the credit for workers without children.

| $ billions, FY2026–2035 | Expected | Middle |
|---|--:|--:|
| Standard deduction | +4,600 to +6,000 | +5,300 |
| Child credit | +1,300 to +1,420 | +1,360 |
| Workers without children | +75 to +90 | +82 |
| Higher rates, after the response | −500 to −800 | −620 |
| **The whole bill** | **+5,300 to +6,900** | **+6,100** |

- The standard deduction costs $390 billion to $470 billion in 2026 and grows about 5% a year.
- No page and no comparison that exists today moves.

## 5. Checks before the outside scores are opened

1. **Today's tax.** Before credits, within 1% of CBO's projection in every year.
2. **The 2025 law's own standard deduction.** The same code prices what JCT priced in item 2 of
   [JCX-35-25](https://americansfortaxfairness.org/wp-content/uploads/x-35-25.pdf): the larger standard
   deduction, on top of the extended rates and with the older law's personal exemptions, uncapped SALT
   deduction and AMT still there. JCT has $1,424.7 billion over FY2025–2034. The calculator should be within
   15%. I know that figure already, because it is in the repository. Nothing in this method can be set to it.
3. **The higher rates.** Six points on the two highest brackets of today's law, on the returns and on the
   rate pages. The two should be within 10% before any response.
4. **The child credit.** With the American Family Act's base years and today's tax, the code gives that
   page's score to the dollar.
5. **Nobody loses from the deduction.** No return pays more with the larger deduction than today.

## 6. What stays out

- The payments to the possessions (section 202) and the choice of the year before's earnings (section 203).
- Estates and trusts, which also pay the two highest rates. The IRS returns here are people's.
- Families in Puerto Rico, who would get the child credit, and the choice of an earlier year's income for it.
- Any change in work or in who claims a credit.
- The Senator's announcement also speaks of taxes on companies. They are not in the bill.

## 7. What would show that the method is wrong

1. A check in section 5 fails and I cannot say why.
2. A part falls outside its range in section 4 and I cannot say which step of the arithmetic was wrong.
3. A page or a comparison that exists today moves.

## 8. One change before the first run (December 27, 2026)

Found while writing the code. Nothing had been computed.

Section 3 limits the $500 credit for other dependents by the tax under the bill. The returns already do
that. What credits other than the child credit take off the tax is a share of the tax that is left, and
this credit is one of them. To limit it again on the Census file would count its loss twice. So the Census
file limits it by today's tax, as on the American Family Act's page, and the returns carry the loss.

## 9. The first run (December 27, 2026)

Written before any outside score of the bill was opened. The code is `fiscal_model/standard_deduction.py`
and `fiscal_model/keep_your_pay.py`, on CBO's February 2026 projection.

| $ billions, FY2026–2035 | Expected | First run |
|---|--:|--:|
| Standard deduction | +4,600 to +6,000 | **+5,707.9** |
| Child credit | +1,300 to +1,420 | **+1,381.9** |
| Workers without children | +75 to +90 | **+86.6** |
| Higher rates, after the response | −500 to −800 | **−1,058.2** |
| **The whole bill** | **+5,300 to +6,900** | **+6,118.3** |

The larger deduction costs $464.4 billion in 2026 and $673.6 billion in 2035. In 2026 it lowers the tax
before credits of 126 million returns, and the number that owe none goes from 8 million to 45 million, the
returns with less than $15,000 of income not counted. The higher rates raise $1,397.3 billion before
people respond.

**An error in the code on the way.** The very first run gave +5,899.7. It took the response of all
taxpayers (8.6%) for the higher rates, because the code named the bracket and left out its floor. Section 3
asks for the response on the rate pages, which is 24.3% for these two brackets. The method did not change.

**The part outside its range** is the higher rates. I worked the range out from CBO's options of 2018 and
2020 for these two brackets ($123.4 and $113.8 billion for one point) and did not raise them to the incomes
of 2026 to 2035. The rate pages have $1,521.8 billion for the same six points before any response.

**The checks of section 5.**

1. *Today's tax* is between 0.8% under and 0.2% over CBO's in every year. By income class, the tax of 2023
   is within 1% of the IRS table's in each of the 14 classes under $10 million, and 4.2% over in the last.
2. *The 2025 law's own standard deduction* **fails.** As registered, the code gives $1,153.6 billion for
   tax years 2025 to 2034, 19.0% under JCT's $1,424.7 billion, where I had allowed 15%.
3. *The higher rates* on today's law raise $1,482.5 billion on the returns, 2.6% under the rate pages.
4. *The child credit* is the American Family Act's code, so the same terms give the same score.
5. *Nobody* pays more because of the larger deduction.

**Why the second check fails.** Two reasons cover the whole gap.

- **The older AMT.** I had left it in place, as in JCT's table, where its relief is item 7. Under that law
  22 million returns owe the AMT, and it takes back what they gain from the deduction. JCT's own amounts
  fit another order. With the relief straight after the rates, my averages for a year are $254.1, $161.4
  and $84.1 billion for the rates, the AMT and the deduction for business income, beside JCT's $255.7,
  $160.7 and $85.7. In that order the standard deduction comes to $1,326.9 billion, 6.9% under. JCT does
  not say in which order it worked, so this is a conclusion from its numbers. It does not matter for the
  bill, because the AMT of today's law reaches few people and stays as it is.
- **Other credits.** The method lets credits such as those for education and child care fall in proportion
  to the tax. Most people who still owe tax would keep them in full. If nobody lost any, the check would
  come to $1,434.0 billion, 0.7% over JCT.

The second reason matters for the bill, but little. If no other credit were lost, the larger deduction would
cost 3.9% more. The truth lies between, because 37 million returns lose all their tax and with it these
credits. I leave the method as it is and name this among the limits. The page on S. 4083 has the same one:
there it would be 11.8%.

**Everything else.** No page and no comparison that exists today moves.

## 10. "Who pays": the scaling goes by income class (December 27, 2026)

Written before the table was computed. Section 3 scales the Census file's own effect of the deduction and
of the higher rates to the amount from the returns. One factor for each would do that badly. The file says
nothing about itemizing, so its high earners would all gain from the larger deduction, and it has too
little income at the top. The returns have both, by income class. So each of the two parts is scaled in
every one of the 15 classes to what the returns have there. A class without families on the file goes to
the one below it. Families with less income than the returns cover get nothing from the deduction.

The table shows 2026 and adds up to the page's score in that year, the response to the higher rates
included.

## 11. The outside scores (December 27, 2026)

I opened them after committing the first run and the table by family. The method and its numbers do not
change.

| $ billions, 2026–2035 | Calculator | Tax Foundation | Penn Wharton | Budget Lab |
|---|--:|--:|--:|--:|
| Standard deduction | +5,707.9 | +5,875.4 | +5,105.4 | |
| Child credit | +1,381.9 | +1,795.4 | +1,261.6 | |
| Workers without children | +86.6 | +111.9 | +63.8 | |
| Higher rates | −1,058.2 | −1,070.2 | −1,445.8 | |
| **The whole bill** | **+6,118.3** | **+6,712.5** | **+4,985.0** | **about +5,400** |

- [Tax Foundation](https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/),
  March 16, 2026, conventional. With its effects on the economy the bill costs $6,913.8 billion.
- [Penn Wharton Budget Model](https://budgetmodel.wharton.upenn.edu/p/2026-03-11-the-keep-your-pay-act-budgetary-and-distributional-effects/),
  March 11, 2026, conventional, fiscal years, with every year printed.
- [The Budget Lab at Yale](https://budgetlab.yale.edu/research/senator-bookers-keep-your-pay-act),
  March 12, 2026, corrected on March 17. The text gives the total only. The table with the parts is a
  picture that I could not read.

**The comparison** is Tax Foundation's conventional figure, by the rule of section 3. Its page says that
Senator Booker "will be introducing" the bill, and the bill had been introduced six days before. It prices
the bill's own amounts, and leaves out two taxes on companies that were announced with the bill and are not
in its text. The calculator is **8.9% under** it, 22.7% over Penn Wharton and about 13% over the Budget Lab.

**What the gap to Penn Wharton is made of.** Two things cover nearly all of it.

- *The year in which the money arrives.* Penn Wharton books $70.9 billion of the tax cuts in fiscal 2026
  and $578.6 billion in 2027, because most of a year's refund and credits arrive the spring after. Its ten
  years hold about nine years of the tax cuts, and the calculator's hold ten. On Penn Wharton's timing the
  calculator's three tax cuts would come to $6,461 billion, 0.5% over its $6,430.8 billion. The timing is
  the first item on the roadmap.
- *The response to the higher rates.* Before any response the calculator has $1,397.3 billion, 3.4% under
  Penn Wharton's $1,445.8 billion. Penn Wharton's page names no response.

**The gap to Tax Foundation** is mostly the child credit, where Tax Foundation is 30% over the calculator
and 42% over Penn Wharton. I found no reason for that on its page. The deduction is 2.9% under Tax
Foundation's and the higher rates are 1.1% under.

**The order of the parts.** Penn Wharton prices the deduction first and the child credit after it. The
calculator ends today's child credit first. In Penn Wharton's order the calculator's deduction would be
$5,613.9 billion and its child credit $1,475.9 billion. The total is the same.

## 12. "Who pays": before people respond (December 27, 2026)

Found while putting the bill on its page. Section 10 says that the table includes the response to the
higher rates. Every other table on the site shows what people would pay before they respond, and the page
says so under it. A table with the response in it was also scaled by one factor to the amount before the
response, which made every family's gain 5% too small. So the families' changes leave the response out, and
the table adds up to the amount before it: a tax cut of $488.4 billion in 2026, where the score has
$516.6 billion. No score changes.

## 13. Outcome (December 27, 2026)

The page, its comparison, the table of parts, the "Who pays" table and the Methods section are built.
The score is the one of the first run, +$6,118.3 billion over FY2026–2035, 8.9% under Tax Foundation's
$6,712.5 billion.

**Against what was expected (section 4).** Four of the five amounts are inside their ranges. The higher
rates are outside, at −$1,058.1 billion where I had −$500 to −$800 billion (section 9 says why). Of the
five checks, the second failed. The same code gives the 2025 law's own standard deduction 19.0% under
JCT's amount, where 15% was allowed.

**Slips in the sections above.** Three amounts came from sums of rounded figures. The higher rates raise
$1,058.1 billion after the response, not $1,058.2 billion. The second check gives $1,153.7 billion and,
in the order that fits JCT's amounts, $1,327.0 billion. Section 9 also says that S. 4083's tax cut would
cost 11.8% more if nobody lost any other credit. That was measured on three years. Over all ten it is
11.6%, and the page, the methods document and a test have that figure.

**Three changes that reach further than this page.**

- *The sign of the response.* This bill's response adds to its cost, because it takes back a part of what
  the higher rates raise, while the bill as a whole is a tax cut. The audit of signs compared a proposal's
  response with its total. It now compares it with the part that people respond to
  (`scripts/audit_offset_signs.py`). No policy is excused from it.
- *A "Who pays" table with groups on both sides.* Families with $1 million or more pay more here and the
  rest pay less. The site used to leave such a table unscaled and say that it does not match the score.
  This one adds up to the score already, so it now says so. No other page changes.
- *Two notes.* The pilot household model repeated the table's note about scaling to tax returns, which it
  does not do. It now has its own. And the note about families who file no return no longer names one
  credit.

**What other pages gain.** The page on S. 4083's tax cut now names the credits that its families may
lose. Penn Wharton's table by year gives a second measure of when income-tax money arrives, for the next
piece of work: about 70% of a tax year for higher top rates, 16% for a larger deduction, 11% for the
credit for workers without children and 2% for the child credit fall in the fiscal year of the same number.

**The averages.** The real-policy checks go from 25.5% over 59 to 25.2% over 60. No option check moves,
and no other page or comparison does.

**Left for later.** The timing, which is most of the distance to Penn Wharton. The credits that people
lose when their tax falls, which need the number of families who claim each one. And the child credit in
the survey, which is the same shortfall as on the American Family Act's page.
