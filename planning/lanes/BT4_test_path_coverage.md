# Lane BT4: let the test path express what the blind test had to exclude (pre-registration)

Entered 2026-12-11 on the same owner go-ahead as BT1-BT3.

Three lines of CBO's 2027 volume were not runnable only because a reason string did not exist: option 63 (tariffs: `create_policy_from_score` has no tariff shape), alternative 48.2 (a payroll tax on all compensation: no benefits base) and option 44 (a surtax on retirement account balances: no balance distribution).

## What the lane does (Revision 1, 2026-12-11, owner review)

- **Tariffs, in two tests.** First, the generic runner must reproduce the existing tariff-policy path on identical inputs. Only then is its output compared with CBO, with the differences in baseline and fiscal measure recorded: option 63 adds two points to **all** imported goods including duty-free goods; CBO's baseline is February 2026 adjusted for tariff policy through July 31; its $470.7B deficit reduction includes the income- and payroll-tax offset and the change in customs user fees, and receipts rise $471.1B.
- **Payroll tax on all compensation.** JCT's base includes earnings, specified employer benefits, the employer share of other payroll taxes and self-employment earnings. Map each category to a published, vintage-matched series and list omissions and overlaps. The two published alternatives differ by $957.3B over ten years; that difference is a retrospective comparison **after** the definition is settled. Using it to choose a benefits-to-wages factor would forfeit the check.
- **Retirement balances.** Left out. The exposure is the amount above an inflation-adjusted $10M threshold on each person's combined traditional and Roth balances; aggregates, means and counts of large accounts cannot recover it without an estimate of how accounts combine across people.

## What it must not do
No existing row may move: holdout JSON, dashboard, donor matrix and all presets byte-identical. Options 63 and 48.2 of the 2027 volume do **not** enter the blind battery afterwards; their figures have been read. They may be scored and published as *not blind*, in their own line.

## Prediction
None for the two 2027 figures; the tariff module's documented rows run 36-49% from their targets, so a large gap on option 63 is the expected outcome.

## Outturn

### 2026-12-11

`scripts/bt4_not_blind_readings.py` prints the readings and `tests/test_bt4_tariff_shape.py` pins them. **Neither reading is blind**: both published figures were read before these rows existed, and neither row is in the blind battery, in `KNOWN_SCORES` or in any tier. `classification.csv` still records option 63 and alternative 48.2 as not runnable, because that file is the archived entry of 2026-12-11.

**Tariffs, test 1: the generic shape reproduces the tariff runner.** `CBOScore` gains `tariff_rate_change`, `tariff_import_base_billions` and `tariff_retaliation_export_base_billions`; `validation_shape` returns `"tariff"` only when the first two are stated; `create_policy_from_score` builds a `TariffPolicy` with the module's own behavioural defaults. On the universal 10% preset's inputs the generic path returns -$1,380.43B, the tariff runner's figure to the cent. No registered score has a tariff shape, so the generic battery, the holdout and every preset are untouched.

**Tariffs, test 2: option 63, not blind.**

| | Calculator | CBO |
|---|--:|--:|
| Ten years | -$450.9B | -$470.7B |
| First year | -$45.1B | -$24.5B |
| Last year | -$45.1B | -$54.5B |

The total is 4.2% under and that is a net, so it is no evidence the tariff module is within 5%. The calculator's base is 2024 goods imports of $3,263.9B, the same in every year, and it books a full first year. CBO's path starts in January 2027, ramps, and grows with trade: its February 2026 projection of imports of goods and services runs from $4,383B in 2027 to $5,615B in 2036. CBO's figure is also measured against a baseline adjusted for tariff policy through July 31, 2026, and includes the income and payroll tax offset and customs user fees. A flat, too-early path against a rising, later one cancels over this window; it would not over another.

**Payroll tax on all compensation: definition first, then one retrospective comparison.**

| JCT's base, as CBO describes it | Published, February 2026 series in the repository | Status |
|---|---|---|
| Earnings | CBO wages and salaries times the Trustees' covered-earnings ratio (the scored 48.1 base, $172,593B over ten years) | mapped |
| Self-employment earnings | inside covered earnings | mapped, cannot be separated |
| Specified employer-paid benefits | CBO compensation of employees less wages and salaries ($37,224B, 22.2% of wages) | mapped only in aggregate; the series covers all employer pension and insurance contributions, wider than "specified" |
| Employer share of other payroll taxes | the same series (employer contributions for government social insurance) | mapped only in aggregate; includes unemployment insurance and workers' compensation |

With the definition fixed that way, alternative 48.1's scored years scaled by the wider base read -$3,602.8B against JCT's -$3,689.9B, 2.4% under. The retrospective check says that closeness is also a net: the difference between the two alternatives is $639.4B here against JCT's $957.3B, **33.2% short**, and 48.1 by itself is 8.4% over. JCT's addition is larger than 2% of everything CBO's compensation series holds beyond wages would support at the calculator's own net-to-gross ratio, so JCT's base contains something this mapping does not, or treats the employer-paid part differently. No benefits base is added to the payroll module, and the $957.3B was not used to choose anything.

**Retirement balances.** Left out, as registered.

**Falsification.** No existing row moved. `cold_holdout.py --json` is byte-identical to the branch this lane started from (compared with `cmp`), and the full suite, which pins the dashboard figures, the donor matrix and the preset scores, passes unchanged.
