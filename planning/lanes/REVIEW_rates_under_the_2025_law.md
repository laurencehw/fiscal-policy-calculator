# What the 2025 law does to tax rates on pay

Written January 2, 2027, before anything was computed. It is step 2 of the [roadmap](../ROADMAP.md).
Branch `claude/rates-under-the-law-of-2025`, on top of pull request 499. No score and no comparison can move:
this adds a check.

## 1. What is missing

Twenty-one pages show how much more or less people would work. Two things decide that: how far a proposal moves the
tax on one more dollar of pay and on all income, and how people respond. The response is CBO's. The site checks that
step with CBO's own change in rates under the 2025 law: 2.7 points less on one more dollar of pay and 2.0 points less
on average give 0.60% more hours here, and CBO has 0.56%.

Nothing checks the other half, whether the calculator finds those changes in rates itself. CBO prints them for
one law only, and the calculator has both sides of it: the law of 2026 as it stood before July 2025 and the one that
took its place, on the returns behind the scores (`law_of_2017.py`).

## 2. What CBO prints

[Working paper 2026-06](https://www.cbo.gov/system/files/2026-06/62267-Labor-Supply.pdf) (June 2026), on the law's
provisions for individuals against the law before it, under which the 2017 provisions end after 2025:

| What | CBO | Page |
|---|--:|---|
| Federal income tax on one more dollar of pay, 2026 | 2.7 points less | 6 |
| The same tax over all income, 2026 | 2.0 points less | 6 |
| Hours, average of 2025 to 2034 | 0.56% more | 7 |

- **The definitions.** The first is the change in tax from $1,000 more in pay, over $1,000. The second is tax over
  total income. Both are averages weighted by earnings (p. 6).
- **Another paper of CBO's has 2.3 points** for the first one, because it counts all compensation and pay that is
  not reported (note 13).

## 3. The method

On the returns of 2026 in `law_of_2017.py`, with the incomes of CBO's projection of January 2025, which is the one
CBO compares with:

- **The law before** is `older_law`, and **the law after** is `law_of_2025` with all of its parts in place: rates,
  child credit, minimum tax, standard deduction, exemptions, limits on itemized deductions with the cap on state
  and local taxes, and the deduction for business income. Added to that are the deductions for older people and for tips, overtime and car
  loans, as on the pages about the standard deduction.
- **Tax** is the regular or the minimum tax, whichever is higher, less the child credit with its refunds. The
  earned income credit is the same under both laws and drops out.
- **One more dollar of pay** is 1% more pay on every return. Gains, business income and deductions keep their dollars.
- **The weights are pay.** The share of pay in the income of each IRS class is that of 2023. Filing statuses in a
  class get the same share, because the table on file has no split.
- **Hours.** Both changes go through the step on work exactly as CBO's own do today.

Nothing is fitted. If the result is far off, it stays and the page on accuracy says so. What can be changed
afterwards is an error in the code, with a dated section here.

## 4. What I expect

I know CBO's three figures. By hand, from the brackets of both laws and a rough guess of how pay is spread over them:

| | CBO | Expected |
|---|--:|--:|
| One more dollar of pay | −2.7 points | −2.5 to −3.2 |
| All income | −2.0 points | −1.6 to −2.1 |
| Hours, average of 2025 to 2034 | +0.56% | +0.53% to +0.73% |

The second one should come out low, because the calculator's 2017 law is 15% under CBO's estimate
([plan](REVIEW_law_of_2017_from_returns.md)).

## 5. Where it goes

In the table on economic feedback in `docs/VALIDATION.md`, in `docs/METHODOLOGY.md` beside the check that exists, and
on the methods page if the two fit there. It counts in no average: it is a check on an input of the
economic view and not on a score.

## 6. Outcome, January 2, 2027

One run, and nothing was changed after it.

| | CBO | Here | Expected |
|---|--:|--:|--:|
| One more dollar of pay | −2.7 points | −3.27 | −2.5 to −3.2 |
| All income | −2.0 points | −2.33 | −1.6 to −2.1 |
| Hours, average of 2025 to 2034 | +0.56% | +0.73% | +0.53% to +0.73% |

Both changes in rates lie outside what I expected, on the same side: the calculator finds more than CBO. I had
expected less for the second one, and that was wrong. In dollars the tax of 2026 falls by $424 billion, on $18.3 trillion of
income.

**Where the first number comes from.** In CBO's order of the 2017 law's parts, in points: rates −1.87, child
credit −0.24, minimum tax −1.21, standard deduction −0.66, limits on itemized deductions +0.14, exemptions +0.76,
business income −0.08, the rest of the 2025 law −0.11. From $300,000 to $500,000 of income it is −6.5, because the
older law phased out the exemptions and the minimum tax there.

**The gap is in the older law.** CBO's projections also print a marginal rate on labor income for each year, on a wider base
(all compensation, with parts that are not taxed or not reported). The calculator's rate is higher than that one by the same
share under the laws of 2025 and 2026, and by more under the law that would have come back:

| | CBO, all compensation | Here, reported pay | Ratio |
|---|--:|--:|--:|
| 2025, the 2017 law | 18.5% | 21.9% | 1.18 |
| 2026, today's law | 18.4% | 21.7% | 1.18 |
| 2026, the older law | 20.7% | 25.0% | 1.21 |

CBO's own two figures for the change, 2.7 and 2.3 points, have the ratio 1.18 too.

**What may explain it.** The method keeps every deduction at its dollars. More pay also raises state income tax,
which people who itemize can deduct, and the older law had no cap on it from 2026 on. I worked that out after the first run, as a check
on the reason and not as a new method: if state and local taxes rise in step with income, the rates are 23.9% under the
older law and 21.3% under today's, in place of 25.0% and 21.7%, and the change is −2.60 points. That is rough: property taxes don't rise with pay, and a state's income tax often rises faster than
income. CBO does not say what it does. So the table keeps the first run.

**What it says about the pages.** The 21 pages with a change in work compare two versions of today's law, and there
the level agrees with CBO's. They hold deductions at their dollars on both sides, so what is missing
nearly cancels. Nothing on them changes. For the average rate I found no reason. CBO's "total
income" may be wider than the income on tax returns, and the paper does not say.
