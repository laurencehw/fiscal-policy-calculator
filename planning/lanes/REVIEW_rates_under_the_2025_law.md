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
