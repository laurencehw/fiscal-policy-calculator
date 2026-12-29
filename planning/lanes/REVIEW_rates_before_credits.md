# A change of the tax rates comes before the credits and the minimum tax

Written on December 29, 2026, 11:15 UTC, before anything was computed with the new order except the one total named in section 5.

## 1. What is wrong

The household calculation is behind the "Who pays" tables, the second estimate, the change in work and Build's overlaps.
In it, a change of the tax rates is added after the minimum tax. The calculator first works out a family's tax under
today's rates, with the minimum tax and the credits, and then adds the points times the income above the threshold.
Nothing that comes after the rates can react to them.

Two families show what that does to a cut of 5 points in every bracket, in the law and the dollars of 2026:

- **A couple with $400,000 of wages.** Their regular tax is $73,468, and the cut takes $18,390 off. The minimum tax asks for
  $67,854 whatever the rates are, so they save $5,614. The table gives them $18,390.
- **A couple with two children and $40,000 of wages.** Their tax before credits is $780, and the child credit covers it. What
  is left of the credit is paid out up to $3,400, with the cut and without it. They save nothing. The table gives them $390.

It shows on the page of the cut of all rates. Its table is worked out from a total of $647.9B for 2026, where the score has
$528.8B. The score takes the minimum tax into account since
[the plan on the timing of the income tax](REVIEW_income_tax_timing.md), and the table never did.

## 2. What the law says

- The minimum tax is what a second calculation asks for above the regular tax
  ([26 U.S.C. 55(a)](https://www.law.cornell.edu/uscode/text/26/55)). When the rates fall, the regular tax falls and the second calculation does not.
- The credits that are not paid out can't be larger than the regular tax and the minimum tax together
  ([26 U.S.C. 26(a)](https://www.law.cornell.edu/uscode/text/26/26)).
- Capital gains have the same rates in both calculations (55(b)(3)), so a change of those rates moves both.
- An added tax on high incomes is another matter. The bill behind the page on the Millionaires Surtax Act says that no credit
  reduces it ([plan](REVIEW_congress_surtax.md), section 1).

## 3. The method

- A change of the ordinary rates becomes part of the regular tax: each bracket's rate above the threshold moves by the points,
  and no rate goes below zero. The minimum tax and the credits are worked out after it.
- A change of the rates on capital gains goes into the regular tax and into the minimum tax's own calculation, and the
  credits come after it.
- An added tax on all taxable income or on adjusted gross income stays where it is, after both.
- When Build scores two proposals together, the changes of rates of both go in before the credits.
- The limit on itemized deductions in the 37% bracket keeps today's floor of that bracket.

No score uses the household calculation for a change of rates, so no score and no comparison of a score can move. Nothing in
the method is set to bring a table closer to anything.

## 4. What it touches

Four pages change the ordinary rates by points: the cut of 5 points in every bracket, the cut of 2 points above $50,000, and the
top rates of 39.6% and 45%. Beside them, every change of rates typed on Tailor or sent to the API, and Build's
five overlaps with the 39.6% rate. The page on the 2017 law's rates alone hands over a whole schedule, which has always gone in before the
credits. The surtaxes and all other pages stay as they are.

## 5. What I expect

**One total is known.** The plan before this one measured the cut of 5 points with the rates lowered in the brackets: $554.9B for
2026 ([section 7](REVIEW_who_pays_year.md)). So the second estimate of that page goes from $6,479B to $5,549B over ten years. Everything else here is
a range written down before the run.

The score's own rule says what the minimum tax leaves of a change in 2026, on the IRS's returns: 85.3% of the cut in every bracket,
97.9% of the one above $50,000, and all of the two top rates. By the brackets and the exemption of 2026, the minimum tax takes back a part of the
5 points from couples between about $230,000 and $2 million: 40% at $300,000, 70% at $400,000, 42% at $700,000, 32% at $1.5 million, nothing above
$2.1 million. Single people lose little, because their regular tax is further above the minimum. The ranges put these parts on the amounts
that the table has today.

| Page and figure, 2026 | Now | Expected |
|---|--:|---|
| **Cut of 5 points**, highest fifth, % of the total | 72.0 | 66.5 to 69.5 |
| Fourth fifth | 18.5 | 20.5 to 22 |
| Middle fifth | 7.9 | 8.5 to 9.5 |
| Second fifth | 1.5 | 1.1 to 1.8 |
| $200,000 to $500,000 | 27.6 | 21 to 24.5 |
| $500,000 to $1 million | 11.2 | 8 to 9.5 |
| $1 million and more | 17.2 | 17.8 to 19.5 |
| Families with a tax cut in the second fifth, % | 58 | 48 to 57 |
| **Cut of 2 points above $50,000**, own total, $B | −152.7 | −148.5 to −150.5 |
| Highest fifth | 94.4 | 94 to 94.5 |
| $1 million and more | 28.4 | 28.3 to 29 |
| **39.6% top rate**, own total, $B | 52.6 | 52.2 to 52.6 |
| $1 million and more | 85.7 | 85.3 to 86 |
| **45% top rate**, own total, $B | 121.5 | 120.8 to 121.5 |
| $1 million and more | 97.3 | 97.1 to 97.5 |

**The second estimate** is ten times the own total, so it follows from it: about $1,485B to $1,505B for the cut above $50,000 ($1,527B now), and less
than 1% off for the two top rates.

**The economic view.** Couples on the minimum tax have its rates of 26% and 28% on their last dollar, whatever happens to the brackets. For
many of them that is more than the 24% they pay today, so they gain nothing by working more. The feedback of the cut of 5 points falls from
$457.6B to between $330B and $430B, and its total with feedback rises from $7,574B to between $7,590B and $7,700B. The cut above $50,000:
feedback $143B to $150B ($150.3B now). The two top rates: less than 1%.

**Build's overlaps with the 39.6% rate**, in % of that rate's yield. Without a cap on state and local taxes the regular tax falls and the minimum tax, which
allows no such deduction, does not. More couples between $1.1 million and $1.6 million would be on it, and there the higher rate collects less.

| With | Now | Expected |
|---|--:|---|
| No SALT cap | −10.4 | −11 to −16 |
| Limit on gifts | +4.6 | +4.2 to +4.7 |
| No mortgage deduction | +1.0 | +0.9 to +1.2 |
| No SALT deduction | +0.5 | +0.3 to +0.7 |
| $40,000 cap kept | −0.01 | −0.1 to +0.05 |

**One point more on all income**, typed on Tailor: the own total falls by 0.5% to 2.5%, and the share of the two lowest fifths falls.

**The labels** ("who pays" in Build's packages) do not change.

## 6. What would show a wrong method

- The two families of section 1 do not come out at $5,614 and $0.
- The cut of 5 points does not give $554.9B.
- Lowering the rates in the brackets, which the calculator can also be told directly, gives another tax for any family than the change
  by points.
- A change of rates moves the tax of a family whose income is under the threshold.
- A proposal that changes no rate moves at all.
