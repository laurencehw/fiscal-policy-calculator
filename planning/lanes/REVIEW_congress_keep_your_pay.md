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
