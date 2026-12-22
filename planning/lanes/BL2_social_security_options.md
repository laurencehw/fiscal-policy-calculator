# Lane BL2: Social Security options for the 2034 deadline

*Pre-registered 2026-12-21, in this lane's first commit, before any module was
edited. The outturn is appended at the end, in the last commit.*

Laurence, 2026-12-21: "add 2034 Social Security options." The 2026 Trustees
Report has the combined trust funds running out in the third quarter of 2034.
The site already has the actuaries' reform menu at `/social-security`, but it
prints percent of payroll, not dollars, and it does not talk to Build. The app's
scored presets cover only the taxable maximum.

**My reading of the ask:** scored presets for the other main levers (COLA,
retirement age, tax rate, coverage), and a line on Build that says what a
package does to the 2034 date.

**Disclosure.** I knew both CBO figures in section 3 before writing this, and I
ran the arithmetic in a scratch script. No constant was chosen to hit either.

## 1. The mechanism

SSA's Chief Actuary (OCACT) prints each option's year-by-year change in the
trust funds' cost and income rates, in percent of taxable payroll
(`data_files/social_security/`, 2026 Trustees basis, already in the repository).
Dollars are that rate times the Trustees' taxable payroll:

```
calendar(y) = change_rate(y) x taxable_payroll(y)
fiscal(y)   = 0.75 x calendar(y) + 0.25 x calendar(y - 1)
```

The 0.75 is the January-start rule the payroll module already uses.

Payroll-tax options then take the module's existing income-and-payroll offset,
at the statutory 50% employer share: 27.1% of gross for a one-point rate
increase and 31.2% for newly covered wages at 12.4%. CBO's page for the
coverage option says such an offset was applied. Benefit options take none. OCACT's
small loss of income tax on benefits is counted.

Scheduled benefits are assumed to be paid in full after 2034, as in CBO's
baseline. So a solvency option lowers deficits, and none of the score comes from
avoiding the cut at depletion.

## 2. The four presets

| id | OCACT | what it does | list price | FY2026-2035, predicted |
|---|---|---|--:|--:|
| `ss-chained-cpi-cola` | A3 | COLA on the chained CPI from December 2027 | -204.2 (CBO Option 27, Social Security line) | -209.7 |
| `ss-cover-state-local` | F1 | cover state and local workers hired from 2027 | -148.8 (CBO Option 63) | -110.2 |
| `ss-payroll-rate-13-4` | E1.10 | payroll tax 12.4% to 13.4%, 2028 to 2037 | none published | -349.8 |
| `ss-retirement-age-68` | C1.2 | full retirement age to 68 by 2032 | none published | -128.0 |

The last two are on Explore only, because Build lists policies by published
score. CBO's Option 21 raises the age to **70**, a different policy, so its
-94.7 is not used as a check on C1.2.

`ss-chained-cpi-cola` cannot be combined with `chained-cpi-mandatory` (which
contains it), nor `ss-retirement-age-68` with `social-security-retirement-age`.

## 3. Benchmark rows and bands

Two rows, unfitted reconstructions, on CBO's window (FY2025-2034). CBO's options
start in January 2026 (chained CPI) and January 2025 (coverage). OCACT's start in
December 2027 and in 2027. Each row therefore runs OCACT's path two years early,
which is the reform's own start date and not a fit.

| row | model | CBO | error | band |
|---|--:|--:|--:|---|
| `ss_chained_cpi_cola` | -245.3 | -204.2 | +20.1% | +17 to +23 |
| `ss_cover_state_local` | -123.9 | -148.8 | -16.7% | -14 to -20 |

Known reasons, before scoring: OCACT's chained index runs 0.3 points below the
CPI-W where CBO uses 0.25, which alone is 20%. For coverage, CBO's table leaves
out the small added benefits, and its hiring path is its own.

## 4. Build's solvency line

Each Build policy with an exact OCACT counterpart maps to it, and the ledger
behind `/social-security` gives the new depletion year:

| Build id | OCACT |
|---|---|
| `ss-cap-90pct` | E3.1 |
| `ss-donut-250k` | E2.5 |
| `ss-cap-eliminate` | E2.1 |
| `chained-cpi-mandatory`, `ss-chained-cpi-cola` | A3 |
| `ss-cover-state-local` | F1 |

`social-security-retirement-age` has no exact counterpart (OCACT has no path to
70), so the line names it as not counted. The line names the Trustees as the
source of 2034. CBO says fiscal year 2033.

## 5. Falsification

* Reconstruction tier 43 rows to 45. Every existing row byte-identical, and the
  mean falls from 37.7% to about 36.9% by **composition**.
* Out-of-sample and fitted tiers and the leave-one-out matrix unchanged.
* No existing preset moves. `/social-security` prints what it printed.

---

## Outturn (2026-12-21)

| score | predicted | outturn |
|---|--:|--:|
| `ss-chained-cpi-cola`, FY2026-2035 | -209.7 | -209.7 |
| `ss-cover-state-local` | -110.2 | -110.2 |
| `ss-payroll-rate-13-4` | -349.8 | -349.8 |
| `ss-retirement-age-68` | -128.0 | -128.0 |
| row `ss_chained_cpi_cola`, FY2025-2034 | -245.3 (+20.1%) | -245.3 (+20.1%), in band |
| row `ss_cover_state_local` | -123.9 (-16.7%) | -124.3 (-16.5%), in band |

These are arithmetic checks as much as predictions: the hand calculation and the
module read the same OCACT path and the same payroll. What is tested against
someone else's work is the two rows, and they miss by 20% and 16%.

* **Reconstruction tier 43 @ 37.7% to 45 @ 36.8%** (predicted about 36.9%), median
  29.1%. With the two withdrawn targets held in place it reads 52.2% over 47. That
  is composition: every row that was there is byte-identical.
* Out-of-sample (44 @ 10.5%), fitted (14 @ 1.5%) and leave-one-out are unchanged.
* No existing preset moved.
* **Not registered: two of the five values packages changed**, because
  `ss-cover-state-local` joined the catalog they are picked from. One goes from
  -$6,264.1B (11 policies) to -$6,412.9B (12). The other swaps out the employer
  health cap and goes from -$10,789.2B to -$10,488.0B, from 92% of its target to
  90%. The first tag tried for that policy, `neutral`, also moved the
  deficit-hawk package and broke a classroom exercise built on it. The shipped tag
  is `regressive`, the tag of the 13.4% rate option, because it is the same flat
  tax up to the same maximum.
* The Social Security benefits commitment now rules out `ss-chained-cpi-cola` too.
* The coverage option has no "who pays" table, because the calculator has no count
  of who the new hires are. The two benefit options have none either.
