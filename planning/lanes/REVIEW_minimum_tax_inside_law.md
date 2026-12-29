# The minimum tax relief, compared inside its law

Plan, committed on December 28, 2026, before anything in section 4 was computed. It is item 2 of the
[roadmap](../ROADMAP.md).

## 1. What is wrong

Two comparisons set the relief from the alternative minimum tax (AMT) beside a figure that answers another
question.

| Comparison | Published | Calculator | Gap |
|---|--:|--:|--:|
| `extend_tcja_amt`, the 2017 law's larger exemptions kept after 2025 (CBO, printed in CRS R48286) | $1,357.1B | $669.1B | 50.7% under |
| `pl119_21_amt_exemption`, the same with the 2025 law's own amounts (Joint Committee, JCX-35-25) | $1,362.8B | $626.4B | 54.0% under |

Both published figures are one line in the total of a whole law. The lines are counted one on top of the
other, and the lower tax rates come before this one. Lower regular tax puts more people on the AMT, so by
the time the relief is counted it is worth more. **The calculator scores the relief alone, as if the rest of
the law had ended.** Both records say so, and both gaps still count in the average of the real-policy checks.

Since December 28 the calculator can count the parts of both laws on the same tax returns, one on top of the
other ([plan](REVIEW_law_of_2017_from_returns.md)). Five of the nine lines of the 2025 law that it prices are
compared that way. The one for the AMT was left on the older method.

## 2. The method

- **The 2025 law's line** is worked out like the other lines of its table: `enacted_part("amt_relief")` in
  `validation/law_of_2025_lines.py`, right after the tax rates, on CBO's projection of January 2025, over fiscal
  2025 to 2034. That order was fixed in section 8 of the older plan and does not change. The policy holds the
  law's exemptions, the lower incomes at which they phase out, and the faster phase-out.
- **The 2017 law's comparison keeps its method.** It belongs to an archived page, "Extend the TCJA's AMT
  relief", which scores the relief alone from the Tax Policy Center's projection of the AMT. If the row
  moved to tax returns, nothing would test that page any more. Instead its gap is split. The relief alone is
  worked out on the same tax returns (the older law with this one part in place), beside the relief inside the
  law, which the older plan already has at $1,325.8B. The difference between the two is what the rest of
  the law adds. The page and the record of the row say how large it is.
- Nothing else changes: no rate, amount, response or order.

## 3. What I know before the run

- Inside the 2017 law, in CBO's order, the relief costs $1,325.8B over fiscal 2025 to 2034, 2% under CBO's
  figure. So this is no blind test: a small gap on the 2025 law's line is likely.
- The older AMT collects $62B in 2026 on these returns, where the Tax Policy Center has $71.6B and CBO $76B.
- Over fiscal 2030 to 2034 the Joint Committee's line is 3% smaller than the same line in the estimate of
  2024, because the 2025 law takes the exemption away faster.

## 4. What I expect

| | today | expected |
|---|--:|--:|
| `pl119_21_amt_exemption` | $626.4B, 54.0% under | $1,225B to $1,405B, 10% under to 3% over |
| the 2017 law's relief alone, on tax returns, fiscal 2025 to 2034 | not worked out | $480B to $640B |
| `extend_tcja_amt` | $669.1B, 50.7% under | the same |
| average of the 71 real-policy checks | 28.4% | 27.6% to 27.8% |
| within 15% and within 25% | 29 and 41 | 30 and 42 |

No page, option check, tuned row, "Who pays" check or amount left out moves. The average falls because a row
is compared with a figure for the same thing, and the calculator is no better for it. The texts beside
the average have to say that.

If the line lands outside its range, the result stands and is reported. The order of the parts is not changed
again.

## 5. What has to be read again

The record of the figure (`benchmark_sources.py`), the row's limits (`specialized_pl119_21.py`), the list of the law's
lines and its builder, the note on the gap, the limits on the archived page, the AMT section of
`docs/METHODOLOGY.md`, the table of gaps that go one way (`scripts/validation_tables.py`), and the roadmap.

## 6. Outcome (December 28, 2026)

| | before | expected | now |
|---|--:|--:|--:|
| `pl119_21_amt_exemption` | $626.4B, 54.0% under | 10% under to 3% over | **$1,447.4B, 6.2% over** |
| the 2017 law's relief alone, on tax returns, fiscal 2025 to 2034 | not worked out | $480B to $640B | **$455.7B** |
| `extend_tcja_amt` | $669.1B, 50.7% under | the same | the same |
| average of the 71 real-policy checks | 28.4% | 27.6% to 27.8% | 27.8% |
| within 15% and within 25% | 29 and 41 | 30 and 42 | 30 and 42 |

Nothing else moved: 130 of the 131 rows have the figures they had, and so has every page.

**Two of the five missed.** Both results stand, and the order of the parts is the one the older plan fixed.

- **The 2025 law's line** is above its range. I took the 2017 law's line as the guide, which is 2% under CBO,
  and expected the faster phase-out to make the newer one smaller. I overlooked the newer projection. From
  February 2024 to January 2025 CBO raised the income on tax returns by 3% to 4%, and on these returns the
  2017 law's relief grows by 7.2% with that, to $1,420.7B. The two official estimates, one on each projection,
  are 0.4% apart. The 2025 law's own amounts then work in both directions. Its lowest brackets reach a little
  further, so regular tax is lower and the relief worth $43B more, and the faster phase-out takes back $17B.
- **The relief alone** is below its range. I had not written down how I got that range, so I cannot say what
  was wrong with it. On these returns the older tax collects $59.4B for 2026, and $11.7B of it stays when
  only the relief is in place.

**What splits the gap of `extend_tcja_amt`.** The published figure is $688.0B above the row. On the tax
returns the rest of the law adds $870.1B to the relief, all of it through the lower rates. The Tax
Policy Center's projection, from which the row starts, puts $213.4B more on the relief alone than those
returns do, and the returns are $31.3B under CBO inside the law: 870.1 − 213.4 + 31.3 = 688.0.

**Notes on gaps.** The approved note on `pl119_21_amt_exemption` came out, because the gap is under 15% and the
reason it gave is gone. The note on `extend_tcja_amt` keeps its words.
