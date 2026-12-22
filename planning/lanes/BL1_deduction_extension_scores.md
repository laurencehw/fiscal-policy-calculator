# Lane BL1: score the four temporary deductions instead of quoting CBO

*Pre-registered 2026-12-21 against `main` @ `773b4ad`, in this lane's first
commit, before any module was edited. The outturn is appended at the end, in
the last commit.*

Laurence, 2026-12-21: "score the deduction extensions properly instead of using
CBO list prices." The four rows are the P.L. 119-21 deductions that end after
tax year 2028: tips, overtime, the senior deduction and car-loan interest
(`BET3b_deduction_list_prices.md`). Build quotes CBO publication 61466 for each
and nothing computes them.

**Disclosure.** Before writing this I knew every published figure in section 4.
I ran a scratch script that evaluates the mechanism below outside the engine,
and it printed two readings of the marginal rate (section 2.3) at once. The
choice between them was made on concept and both are printed. No constant was
chosen to hit a target, and three of the four rows are expected to miss by more
than 25%.

## 1. What is on `main`

The four ids (`tips-deduction-permanent`, `overtime-deduction-permanent`,
`senior-deduction-permanent`, `car-loan-interest-deduction-permanent`) are
score-only list prices. The one-window calculator total on Build leaves them
out by name. The unfitted reconstruction tier holds 39 rows.

## 2. The mechanism, fixed here

Liability cost of keeping deduction `d` in tax year `y`, for `y >= 2029`:

```
cost_d(y) = claims_d(2025) x growth_d(y) x marginal_value_d
```

Nothing is charged before 2029, because the deductions are already law through
tax year 2028.

### 2.1 Claims: what filers actually deducted for tax year 2025

Treasury press release sb0553 (2 July 2026), returns through the April
deadline. It gives counts and averages as lower bounds and says they will rise
as extension returns arrive. They are used as printed, with no gross-up.

| deduction | claimants | average | total | under $100K / $100-200K / over $200K |
|---|--:|--:|--:|---|
| tips | 7.5M | $7,000 | $52.5B | 90 / 9 / 1 |
| overtime | 29M | $3,100 | $89.9B | 75 / 21 / 4 |
| senior | 35M | $7,500 | $262.5B | 68 / 26 / 6 |
| car loan | 1.4M | $1,800 | $2.5B | 62 / 36 / 2 |

TIGTA report 2027-300-001 counts 1,448,258 accepted returns with the car-loan
deduction by 15 April 2026, which agrees with Treasury's 1.4 million.

### 2.2 Growth

* Tips and overtime: CBO's February 2026 projection of wages on returns
  (`rev_iit_wages`, already in `data_files/cbo_income_detail`). 2025 to 2029 is
  +17.7%. The $25,000 and $12,500 caps are not indexed, so this is slightly high.
* Senior: CBO's January 2026 projection of the civilian population aged 65 and
  over (`US-CBO/cbo-data`, `population_bls_2026-01.csv`), 61.2M in 2025 and
  68.0M in 2029. The $6,000 amount and the phase-out thresholds are not indexed,
  so the average is held at $7,500. Rising incomes push more seniors into the
  phase-out, which this leaves out, so it runs high in later years.
* Car loan: a cohort build-up. Only loans made after 2024 qualify, so tax year
  2025 holds one partial year of one cohort. A level-payment loan at the Federal
  Reserve's 7.54% (60-month new-car loan, August 2026) and 66.63 months (average
  maturity at finance companies, September 2026), originated evenly through the
  year, pays 1.96, 1.59, 1.20, 0.77, 0.31 and 0.02 times its first calendar
  year's interest in the years after. Each year adds an equal cohort. By 2029
  claims are 6.5 times 2025's. No growth in car prices or in take-up.

### 2.3 Marginal value of a dollar of deduction

From the repository's own microsimulation (calibrated CPS population, 2025
law): the tax saved per dollar when the average deduction is subtracted from
taxable income, averaged over units with positive taxable income in the same
three income bands, wage earners for tips, overtime and car loans, a head aged
65 or over for the senior deduction.

Treasury counts *returns claiming*, and a return with no taxable income saves
nothing by claiming. So each band's value is multiplied by the share of returns
in it that have positive taxable income, from IRS SOI Table 1.2 for 2023: 80.3%
under $100,000 and 99.9% or more above.

| deduction | with the SOI share (**ships**) | without it |
|---|--:|--:|
| tips | 0.106 | 0.127 |
| overtime | 0.127 | 0.145 |
| senior | 0.111 | 0.123 |
| car loan | 0.139 | 0.154 |

The senior figure is the weakest. The CPS file does not carry pension income,
so it understates older people's incomes.

### 2.4 Timing

JCT's enacted estimate (JCX-35-25) shows how much of a tax year's cost lands in
the next fiscal year: the FY2029 figure is the tail of tax year 2028. Its ratio
to FY2028 is 0.651 for tips, 0.353 for overtime and 0.536 for car loans. The
senior deduction has no line of its own in that table, so it takes the pooled
ratio of the other three, 0.456.

### 2.5 Behavior

None. The claims are what filers did, so take-up is in the data. Relabeling pay
as tips or overtime under a permanent rule is left out, which biases the tips
and overtime costs low.

### 2.6 A check nothing here is fitted to

CBO's February 2026 baseline prints the four deductions together
(`rev_iit_additional_deductions`): $416.3B, $432.4B, $449.2B and $463.9B for
2025 to 2028. The claims and growth above give $407.4B, $425.6B, $446.0B and
$461.8B, within 2.2% every year.

## 3. What changes in the app

The four ids become scored presets with their own Explore pages and keep their
ids and list prices. Each gets a row in the unfitted reconstruction tier against
CBO 61466 on CBO's window, FY2025-2034. The distribution table uses Treasury's
claimant income bands, and is labeled approximate.

## 4. Predictions

$ billions, cost positive.

| row | FY2025-2034 | CBO 61466 | error | band for the error | preset, FY2026-2035 |
|---|--:|--:|--:|---|--:|
| tips | 38.1 | 52 | -26.7% | -24 to -30 | 46.1 |
| overtime | 82.9 | 137 | -39.5% | -37 to -42 | 99.4 |
| senior | 186.4 | 129 | +44.5% | +41 to +48 | 221.4 |
| car loan | 13.0 | 66 | -80.3% | -78 to -83 | 15.4 |

The four sum to about $320B against CBO's $384B. That is errors of opposite sign
cancelling, and must not be quoted as accuracy.

A second published reading, Tax Foundation (14 December 2026, conventional,
calendar 2029-2036), by the same arithmetic:

| row | this lane | Tax Foundation |
|---|--:|--:|
| tips | 59.9 | 62.2 |
| overtime | 122.7 | 179.9 |
| senior | 273.0 | 172.0 |
| car loan | 19.1 | 33.8 |

Tax Foundation's December figures postdate the filing data. CBO's August 2025
figures do not. The car-loan row is the clearest case: JCT's enacted path
implies several billion dollars of tax savings for 2025, and Treasury's count
implies about $0.35B.

## 5. Falsification

* Reconstruction tier 39 to 43 rows. Its mean goes 36.6% to about 37.6%, and the
  whole move is the four arrivals. Every existing row is byte-identical.
* Out-of-sample tier, both fitted readings and `run_loo.py --donor-matrix`:
  unchanged.
* No existing preset's score moves.
* On Build, the headline list-price total does not move. The calculator total
  now includes these four rows.

---

## 7. Outturn (2026-12-21)

$ billions, cost positive. "Inside" compares the error with section 4's band.

| row | FY2025-2034 | CBO 61466 | error | registered band | preset, FY2026-2035 |
|---|--:|--:|--:|---|--:|
| tips | 36.4 | 52 | -30.1% | -24 to -30, **just missed** | 44.0 |
| overtime | 80.0 | 137 | -41.6% | -37 to -42, inside | 96.0 |
| senior | 181.8 | 129 | +40.9% | +41 to +48, **just missed** | 215.9 |
| car loan | 12.6 | 66 | -80.9% | -78 to -83, inside | 15.0 |

Two of four bands missed, by a tenth of a point each.

**Why every row came in 2-5% lower than predicted.** The scratch script behind
section 2.3 put the $100,000-$200,000 SOI class in the under-$100,000 band, so
the 80.3% printed there is wrong. The share is **75.7%** (99.9% or more above
$100,000, as printed). The rule is the registered one; only my arithmetic was
off. The shipped values are 0.101, 0.122, 0.108 and 0.135 against the 0.106,
0.127, 0.111 and 0.139 registered. The slip was fixed because it was an error,
and it moves three of the four rows further from CBO.

**Against Tax Foundation**, calendar 2029-2036: tips 57.1 against 62.2, overtime
118.5 against 179.9, senior 266.2 against 172.0, car loan 18.6 against 33.8.

**The check nothing is fitted to** came out as registered: claims of $407B,
$426B, $446B and $462B for 2025 to 2028 against CBO's $416B, $432B, $449B and
$464B. So the misses are mostly not about how much is claimed. They are about
the tax a claimed dollar saves and, for the senior deduction, the missing
pension income.

**Falsification.**

* Reconstruction tier 39 rows at 36.6% to 43 at **37.7%** (about 37.6%
  registered). With the two withdrawn targets held in place, 54.2% over 41 to
  53.7% over 45. The whole move is the four arrivals.
* Out-of-sample tier 44 at 10.5% and the fitted tier 14 at 1.5%: unchanged.
* No existing preset moved. The export differs elsewhere only in the last digit
  of some floats, and those files were left as they were.
* Build's list-price total is unchanged.

**What a later lane could fix.** The CPS file carries no pension income, which
is the senior row's largest known gap. Overtime's average deduction comes from
the first filing season, when many employers had not reported the premium
separately.
