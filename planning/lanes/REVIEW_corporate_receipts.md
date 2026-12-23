# Lane REVIEW-corporate-receipts: price corporate rate changes on CBO's current receipts

*Pre-registered 2026-12-23 against `claude/foreign-income-todays-law` @ `97dd5273`
(PR #405), in this lane's first commit, before any module, scenario, target or page
was edited. The outturn is appended at the end, in the last commit.*

## 1. What is wrong today

Every proposal page says its score is a change from CBO's February 2026 baseline.
The two corporate pages are not. Both are worked out from the corporate tax receipts
CBO projected in **February 2024**, and so is any corporate rate change in Tailor, in
Ask and through the API.

| CBO's corporate receipts, $B | 2026 | 2027 | 2028 | 2029 | 2030 | 2031 | 2032 | 2033 | 2034 | 2035 | total |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| February 2024, used today | 491.4 | 484.1 | 490.7 | 500.9 | 510.6 | 518.7 | 519.2 | 533.4 | 550.8 | 568.8* | 5,168.6 |
| February 2026, named on the page | 404.0 | 419.3 | 432.5 | 451.5 | 477.3 | 493.5 | 510.0 | 525.9 | 539.1 | 551.9 | 4,805.0 |

\* The older projection stops at 2034. The calculator carries it on at its last
growth rate.

The newer projection is 7.0% lower over the ten years, and 18% lower in 2026. The page
for the 28% rate even compares its average year with $404.0 billion of receipts in 2026,
while its score was built on $491.4 billion.

The comparisons are out of date as well. The 28% page is set against the Treasury's
March 2024 figure, which also counts a higher tax on foreign profits, and the 15% page
against two figures from 2024. All three are from before the July 2025 tax law
(P.L. 119-21).

**Disclosure.** Nothing here is a blind test. Before writing this I worked out both
scores on both projections, read every published figure below, and saw how each compares.
§4.6 lists what I looked at and did not choose.

## 2. The mechanism, fixed here

### 2.1 One edition for every current score

`fiscal_model/corporate.py` reads the February 2026 projection by default. It comes from
`cbo_revenue_detail`, the table PR #404 transcribed from CBO's own data files and checks
by hash, so no figure is typed a second time. The default follows
`cbo_tax_parameters.DEFAULT_BASELINE_VINTAGE`, which the income-tax brackets and the
payroll tax already use, and a test holds it to the baseline the pages name.

The formula does not change. A rate change is still

    points × CBO's receipts × 4.80133 × 0.7390 × (1 − 0.8 × the new rate)

with three quarters of a year's tax collected in the same fiscal year.

### 2.2 What stays on the 2024 projection

* **The credit factor, 0.7390.** It is the share of a rate increase left after companies
  use more tax credits, and it was set so that one point matches the average of two 2024
  estimates, Tax Foundation's and Penn Wharton's. Both were compared with the 2024
  projection, so the factor is worked out on it and its value does not move.
* **The older comparison rows.** `biden_corporate_28`, `biden_corporate_28_fy2022` and
  `trump_corporate_15` test the calculator against figures published before the July 2025
  law. They name February 2024 and keep their scores, their targets and their gaps. No
  page shows them any more.
* **The four option checks** from CBO's 2018, 2020, 2022 and 2024 volumes already name
  the edition each volume used.

I do not reset the factor to the new estimates. Tax Foundation's 2026 figure for the 28%
rate is the one the page is now compared with, so using it would turn the comparison into
arithmetic. The three 2026 estimates also do not agree on a value: they would need 1.09,
0.88 and 0.82. And any of those would take the average gap of the four option checks,
which come from JCT, from 8.7% to between 15% and 52%.

### 2.3 Rows for calendar years

[Tax Foundation counts calendar years](https://taxfoundation.org/tax-reform-guide/how-to-use/)
2027–2036. Its two rows therefore count ten full years of tax, as the Tax Foundation rows
of the last two lanes do. `CorporateTaxPolicy` gets one field for it, the share of a
year's tax that is paid in the same year. The pages keep three quarters.

### 2.4 Names

The ids stay, so links keep working. The names become "Raise the Corporate Rate to 28%"
and "Cut the Corporate Rate to 15%". The first one quoted the Treasury figure it is no
longer compared with.

### 2.5 What does not change

* The Social Security wage path stays on CBO's February 2024 projection. The February
  2026 wages differ from it by at most 0.2% in any year, so the cap proposals would move
  by less than 0.1%. It belongs to the next baseline change.
* The effect of a corporate rate change on the capital stock does not use receipts.
* The overlaps with the two foreign-income proposals come from that module, which
  already reads the 2026 projection.

## 3. Targets and tiers

* **`corporate_28_current_law`**, new:
  [Tax Foundation, Options 3.0, Option 49](https://taxfoundation.org/tax-reform-guide/option/raise-the-corporate-income-tax-rate-to-28/),
  July 2026, −$1,410.0B over calendar 2027–2036, before economic feedback and interest.
* **`corporate_15_current_law`**, new:
  [Tax Foundation, Options 3.0, Option 48](https://taxfoundation.org/tax-reform-guide/option/lower-the-corporate-income-tax-rate-to-15/),
  +$1,104.6B on the same terms.
* Both are real-policy checks. The factor was set from Tax Foundation's **2024** estimate
  of the 28% rate, so the two are not independent of that model, and their notes say so.
* They become the comparison and the list price on the two pages: −1,347.0 → −1,410.0 and
  +673.0 → +1,104.6.
* `cbo2027_opt51_corporate_rate_2pp`
  ([CBO, Options 2027–2036, Option 51](https://www.cbo.gov/budget-options/62998), two
  points, −$309.8B) leaves the blind rows today, because I have read its figure while
  working on this module. The blind reading from 11 December, −$296.4B or 4.3% under,
  stays as recorded.
* The published-estimates ledger gets Tax Foundation's 15% figure as `pending_check`. Its
  28% record is corrected in two places. The years are calendar years, and a remark that
  the page's signs could not be reconciled goes, because the 15% page settles them.

## 4. Predictions

*Computed by scratch scripts that change nothing. A difference of more than $1B is
reported as a miss.*

### 4.1 The two pages, FY2026–2035, $B (minus lowers the deficit)

| | 2026 | 2027 | 2028 | 2029 | 2030 | 2031 | 2032 | 2033 | 2034 | 2035 | total | before |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 28% rate | −58.4 | −80.1 | −82.7 | −86.1 | −90.8 | −94.3 | −97.5 | −100.6 | −103.3 | −105.8 | **−899.6** | −968.8 |
| 15% rate | 56.8 | 77.8 | 80.4 | 83.7 | 88.2 | 91.7 | 94.8 | 97.8 | 100.4 | 102.8 | **+874.4** | +941.7 |

With economic feedback and interest, 28%: −923.7 → **−845.9**, and 15%: +924.4 →
**+847.1**. The "Who pays" tables show fiscal 2027 before any response, and their totals
go from $120.7B to **$103.2B** and from $103.5B to **$88.5B**. The shares in them are
JCT's and do not move.

### 4.2 The rows

| row | model | published | gap |
|---|--:|--:|--:|
| `corporate_28_current_law` | −959.2 | −1,410.0 | 32.0% under |
| `corporate_15_current_law` | +932.4 | +1,104.6 | 15.6% under |

By year the first runs 80.8, 83.4, 87.0, 92.0, 95.1, 98.3, 101.4, 103.9, 106.4, 111.0.

**The new comparison is worse, and most of that is the published figure.** Tax Foundation
put the 28% rate at $935.8B in June 2024 and $1,410.0B in July 2026, while CBO's receipts
for 2027–2034, the years both cover, fell by 6.3%. I have found no page that gives the
reason. As a share of the average base, one point of rate now reaches 85.0% for Tax
Foundation at 28% and 77.7% at 15%, 65.4% for JCT at two points, and 56% to 64% here. In
2024 it was 55.1% for Tax Foundation at 28% and 55.9% for JCT at one point.

### 4.3 Tailor, Ask and the API

Every corporate rate change scored over 2026–2035 falls by 7.1%. A one-point rise goes
from −147.0 to **−136.5** and a two-point rise from −291.1 to **−270.3**. Tailor's 28%
example gives the page's score, and a corporate rate change in a tracked bill moves too.

### 4.4 Tiers

| reading | before | predicted after |
|---|---|---|
| Real-policy checks | 45 @ 35.2%, median 29.1%, 13 within 15, 20 within 25 | **47 @ 34.8%**, median 29.1%, 13 within 15, 21 within 25 |
| ... retired held in | 47 @ 50.6% | 49 @ 49.5% or 49.6% |
| ... carried put back | 52 @ 34.5% | 54 @ 34.1% |
| Tuned, held in place, leave-one-out, option checks, every class ceiling | | **byte-identical** |
| Published targets | 106 of 109 | 108 of 111 |
| Preset badges | 10, 37, 1 | 10, 37, 1 |

The mean falls because the two rows sit below it. That is a change in who is counted.

### 4.5 Starting packages, by list price

| package | before | after |
|---|--:|--:|
| Deficit hawk | −7,332.0 | −7,395.0 |
| Egalitarian | −6,054.6 | −6,117.6 |
| Generational steward | −7,275.2 | −7,338.2 |
| Growth first | −3,744.7 | −3,313.1 |

Small government (−5,500.8) does not move. No package gains or loses a proposal.

### 4.6 What I tried and did not choose

| version | 28% row | 15% row |
|---|--:|--:|
| The rows with a quarter of the first year's tax paid later | −931.5, 33.9% under | +905.4, 18.0% under |
| The rows on the February 2024 projection | −1,014.7, 28.0% under | +986.3, 10.7% under |

Both rows would look better on the old projection. That is no reason to keep it.

## 5. Falsification

The lane has failed its own test if any of these happen, and the outturn says so rather
than adjusting anything:

1. A page, a row or a starting package is more than $1B from §4.
2. Any option check, class ceiling, tuned row or leave-one-out figure moves.
3. Any proposal outside the two corporate pages moves, with or without feedback.
4. Any of the three older corporate rows moves.
5. A Tailor score, or a tracked bill, that has no corporate rate change moves.
6. CBO's corporate receipts in any of the three baselines change by a cent.

## 6. Left for later

* **Why a point of corporate tax raises more in every 2026 estimate.** The factor stands
  for extra tax credits, and the July 2025 law ended several large ones, which would leave
  less to use up. Nobody has published that as the reason, so it stays a question. If a
  published measure of the unused credits appears, the factor can be set from it.
* The Social Security wage path, at the next baseline change.
* `corporate.py`'s older constants for foreign income, which only an unshipped factory
  reads.
* How a corporate rate change and the corporate minimum tax affect each other.

## 7. Outturn

*Written 2026-12-23, after the figures were exported. Nothing in the scoring was
changed after a result was seen.*

### 7.1 Registered against measured

FY2026–2035, $B, minus lowers the deficit.

| | registered | measured | before |
|---|--:|--:|--:|
| 28% rate, conventional | −899.6 | **−899.6** | −968.8 |
| 28% rate, with feedback and interest | −845.9 | **−845.9** | −923.7 |
| 28% rate, "Who pays" total for fiscal 2027 | 103.2 | **103.2** | 120.7 |
| 15% rate, conventional | +874.4 | **+874.4** | +941.7 |
| 15% rate, with feedback and interest | +847.1 | **+847.1** | +924.4 |
| 15% rate, "Who pays" total for fiscal 2027 | 88.5 | **88.5** | 103.5 |

Every year of both is the figure in §4.1.

| row | registered | measured | published | gap |
|---|--:|--:|--:|--:|
| `corporate_28_current_law` | −959.2 | −959.2 | −1,410.0 | 32.0% under |
| `corporate_15_current_law` | +932.4 | +932.4 | +1,104.6 | 15.6% under |

| tier reading | registered | measured |
|---|---|---|
| Real-policy checks | 47 @ 34.8%, median 29.1%, 13 and 21 | 47 @ 34.8%, median 29.1%, 13 and 21 |
| ... retired held in | 49 @ 49.5% or 49.6% | 49 @ 49.6% |
| ... carried put back | 54 @ 34.1% | 54 @ 34.1% |
| Published targets | 108 of 111 | 108 of 111 |

The five starting packages came out as registered, to the tenth of a billion, and no
proposal entered or left one.

In Tailor a corporate rate change over the full ten years falls by 7.1%, as registered. A
shorter one falls by more, because the two projections are furthest apart in the first
years. Over 2026–2029 it falls by 13.4%.

### 7.2 What differs from the plan

* **The page's own comparison can be missing from its table.** The 15% page is compared
  with Tax Foundation's July 2026 figure, but that figure waits for the owner's check, so
  the page's table of outside estimates stops at 2024. §3 did not see that this would
  look odd. The page and the audit page now say it in one sentence, and the sentence goes
  when the figure is checked.
* **The strip of other estimators in the older app has two records.** One holds the 2024
  estimates on their own years, which an earlier memo's tests read. The other holds the
  2026 estimates and is the one shown.
* **A comparison record that names no receipts edition reads February 2024.** The older
  rows were built that way, and leaving the default alone there would have moved them.

### 7.3 Falsification

| condition | result |
|---|---|
| 1. A page, row or starting package more than $1B from §4 | none |
| 2. An option check, class ceiling, tuned row or leave-one-out figure moves | none. Row by row, the comparison with the base commit shows two new rows and no other change, and the leave-one-out table is identical |
| 3. A proposal outside the two corporate pages moves | none. The other 59 score the same, conventional and dynamic |
| 4. An older corporate row moves | none |
| 5. A Tailor score or tracked bill without a corporate rate change moves | none. I sent 74 Tailor requests and 14 bill provisions through this tree and the base commit. The 81 without a corporate rate change give the same answer, and the seven with one moved |
| 6. CBO's corporate receipts change in a baseline | none. All of them are identical to the base commit |

### 7.4 What else had to change

* Eighteen tests described the default receipts by their February 2024 values. Those
  about the older rows now name that edition, and those about the default hold the new
  one. The last of them, a range in `tests/test_cbo_regression.py`, was found only by the
  full test run.
* The parameter list credited CBO with the ratio of the corporate base to receipts. It
  comes from the IRS and the Treasury, and the list now says so.
* The methodology page of the documentation still described a corporate base of $1,900
  billion and a behavioral response of 0.25 as the current method. Its corporate section
  is rewritten from the code.
* The website's layout check required the 28% page to name the Treasury as its source. It
  now requires Tax Foundation.
* A classroom exercise quoted the old score of the 28% rate.

### 7.5 What these scores do not settle

* **Why the published estimates rose.** From June 2024 to July 2026 Tax Foundation's
  estimate of a 28% rate went from $935.8B to $1,410.0B while CBO's forecast of corporate
  taxes fell. A point of cut also used to cost more than a point of rise brings in, in
  its 2021 guide ($163.2B against $126.6B), and now costs less ($184.1B against
  $201.4B). This calculator has a point of cut at $155.4B and a point of rise at $137.0B.
* **The older method is closer on these two rows.** Before September the calculator
  applied a rate change to a fixed $1,900B of profits, whatever the forecast. That method
  gives −$1,397.2B and +$1,197.6B, 0.9% under and 8.4% over, where the default is 32.0%
  and 15.6% under. I am not going back to it. It reads no forecast, so it gives the same
  answer for any ten years. Its base was fitted to the Treasury's older figure of
  $1,347.0B, which also counts a higher tax on foreign profits. On CBO's own two-point
  option it is 28.9% over, where the default is 9.7% under. And over all five published
  rows the default still has the smaller average gap, 25.2% against 30.8%. A test holds
  both readings so that neither is quoted alone.
* **Ask's corporate reference points.** When a reader asks about a rate between two
  published ones, Ask draws a line between a CBO figure from December 2024 and the
  Treasury's from March 2024. Both are from before the July 2025 law. The 2026 figures
  would move the answer for a four-point rise from −$741B to about −$750B. That is left
  for a change to Ask alone.
* **Gap notes.** Two are drafts, and they stay off the site until the owner approves
  them. Seven others were approved when PRs #402, #404 and #405 merged, and they go
  public with this lane.
