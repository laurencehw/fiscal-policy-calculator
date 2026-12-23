# Lane REVIEW-SS-cap: price the two other Social Security cap changes from SSA's wage distribution

*Pre-registered 2026-12-23 against `main` @ `95efcffd`, in this lane's first
commit, before `fiscal_model/payroll.py`, the scenarios or the target ledger
were edited. The outturn is appended at the end, in the last commit.*

## 1. What is wrong today

Two shipped proposals print a number typed in to match a target, and neither
target is the published figure for its reform.

| proposal | the score today | what the page says it is | what the source says |
|---|--:|---|---|
| Eliminate the cap (`ss-cap-eliminate`) | −$3,200.0B, the same $320B every year | "Social Security Trustees" | No Trustees report prints a ten-year dollar figure for this change. The actuaries score it (E2.1) in percent of taxable payroll. |
| Raise the cap to 90% (`ss-cap-90pct`) | −$800.0B, the same $80B every year | "CBO", 2024 | It is CBO's **2018** volume ($804.9B of revenue, FY2019–2028), rounded. CBO's December 2024 figure is −$727.6B. |

CBO scored cap elimination for the first time on 10 December 2026. Option 49,
"Subject All Earnings to the Social Security Payroll Tax", without added
benefits, lowers deficits by **$1,893.3B** over FY2027–2036
(<https://www.cbo.gov/budget-options/62996>). Two other houses scored the same
design in 2026: the Tax Foundation at $3.2 trillion over 2027–2036
(<https://taxfoundation.org/blog/save-social-security-payroll-tax-cap-proposal/>)
and the Tax Policy Center at about $2.5 trillion over 2026–2036
(<https://taxpolicycenter.org/taxvox/morenowarren-social-security-fix-flawed>).

Lane B3 (`B3_ss_donut_mechanism.md`) replaced the same kind of typed-in number
for the third design, the $250,000 donut, with SSA's published 2025 wage
distribution. It left these two alone and recorded the choice as an open owner
question. This lane applies B3's mechanism to them.

**Disclosure.** Before writing this I had read the CBO, Tax Foundation and Tax
Policy Center figures above, so nothing here is a blind test. I had also
guessed, without computing anything, that the mechanism would land 20% to 25%
above CBO on elimination and 30% to 37% above on the 90% cap. Every choice in
§2 was written down before the scratch script in §3 ran.

## 2. The mechanism, fixed here

Everything is B3's: SSA's 2025 net-compensation table, CBO's taxable-maximum
path, the covered-earnings growth path, the 12.4% rate, the
income-and-payroll offset rule at a 50% employer share (0.3122 of gross), and
0.75 of a year in the first fiscal year. No constant is added except the one in
§2.2, which CBO's option states.

### 2.1 Eliminating the cap

The newly taxed wages in fiscal year `y` are all wages above that year's
maximum. That is B3's `donut_covered_wages(y, threshold)` with a threshold of
zero, because the donut starts at `max(threshold, cap(y))`.

### 2.2 Raising the cap to 90% of earnings

The newly taxed wages are those between the current maximum and the new one:

```
base_y = E_y · a_y · [ W_2025(cap(y) / a_y) − W_2025(cap90(y) / a_y) ]
cap90(y) = 305,100 / 168,600 × cap(y)
```

`E`, `a` and `W_2025` are B3's. The new maximum is the one CBO's option states:
the staff of the Joint Committee on Taxation put the level that covers 90% of
earnings at **$305,100 in 2024**, and the option indexes it to average wages as
current law indexes the maximum, which was $168,600 in 2024
(<https://www.cbo.gov/budget-options/60955>). So the new maximum keeps a fixed
ratio of 1.80961 to the current one.

**The alternative, and why it is not used.** The new maximum could instead be
solved from SSA's table, as the wage above which 10% of 2025 net compensation
falls. SSA's table counts wages that Social Security does not cover (many state
and local workers) and leaves out self-employment, so 90% of that table is not
90% of covered earnings. The Joint Committee works from covered earnings, and
its dollar level is a term of the option, as the $250,000 threshold is for the
donut. The alternative is computed in §3 as a check and reported whatever it
says.

### 2.3 What stays out

* **Benefits.** Neither score counts the higher benefits that go with higher
  taxed earnings. That matches the CBO alternative for elimination ("no
  additional benefits"). CBO's 90% figure includes them; in its 2018 volume
  they were worth $19.8B of $804.9B.
* **The first year.** Wages above the maximum arrive late in the calendar year,
  so 0.75 is too high for a first fiscal year that ends in September. CBO books
  $54.4B in FY2027 against $184.3B in FY2028. B3 has the same limitation. A
  better rule would move the donut's row as well, so it belongs in its own
  lane.
* **Self-employment earnings**, as in B3.
* **A February 2026 wage path.** The covered-earnings path is CBO's February
  2024 one, as in B3. §3 prints the size of the difference.

### 2.4 The fitted wage table goes

`SSA_COVERED_WAGES_ABOVE_BILLIONS` holds six points of "covered wages above a
threshold". Three were set so that 12.4% of them returns the superseded
targets ($320B, $270B and $80B a year) and three were interpolated from those.
After §2.1 and §2.2 no proposal or validation row reads it. It is deleted with
its lookup function, `covered_wages_above`. The readers left are policies that
combine a cap change with another payroll change, which now read SSA's
distribution in their first year, and `create_biden_payroll_proposal` (a
$400,000 donut), which goes on B3's path. None of them is a shipped proposal or
a validation row.

A cap set in dollars (`ss_new_cap`) or moved by a dollar amount
(`ss_cap_change`) scores **zero** today, because the static path has no branch
for either. Both take the same band rule. The bill tracker is the only caller.

### 2.5 Targets, tiers and leave-one-out

* `ss_eliminate_cap`: −$3,200.0B (untraced) is superseded by CBO's
  **−$1,893.3B**, scored on FY2027–2036 with February 2026's cap path. The
  official scorekeeper's figure is the target, as Treasury's is for the 28%
  corporate rate; the Tax Foundation and Tax Policy Center figures go in the
  published-estimates ledger beside it. The `EXAMINED_NOT_REVISED` entry is
  removed, because its reason ("no CBO volume scores cap elimination") stopped
  being true on 10 December 2026.
* `ss_cap_90_pct`: −$800.0B is superseded by CBO's December 2024
  **−$727.6B**, the first alternative of the option whose second alternative is
  already the donut's target, scored on FY2025–2034 with February 2024's cap
  path. The row is in the locked holdout list; `holdout.py` is not edited, and
  the ledger route is the one `repeal_salt_cap`, `eliminate_mortgage` and
  `biden_eitc_childless` took.
* Both rows leave the Tuned tier for the reconstruction tier, because nothing
  in them is fitted any more. The Tuned tier goes 14 → 12 and the
  reconstruction tier 45 → 47. That is composition, and §3 prints the
  arithmetic.
* **Leave-one-out.** The three cap rows are held out today by refitting one
  point of the deleted table from the other two. With nothing fitted there is
  nothing to hold out. They stay in the suite and report the mechanism's own
  score, which is what `CapitalGains` has done since its fitted parameters were
  deleted. The alternative, declaring them "not cross-validatable", would take
  three rows out of the suite's mean, and I would rather the count stay at 19.

## 3. Predictions

*Computed by a scratch script that calls the shipped B3 functions and changes
nothing. The code change should reproduce these to the last digit, so a
difference of more than $1B is reported as a miss.*

### 3.1 The two validation rows

| row | window, cap path | before the offset | score | CBO | gap |
|---|---|--:|--:|--:|--:|
| `ss_eliminate_cap` | FY2027–2036, `cbo_feb_2026` | −$3,053.5B | **−$2,100.1B** | −$1,893.3B | **10.9% over** |
| `ss_cap_90_pct` | FY2025–2034, `cbo_feb_2024` | −$1,169.2B | **−$804.1B** | −$727.6B | **10.5% over** |
| `ss_donut_250k` (B3, must not move) | FY2025–2034, `cbo_feb_2024` | −$2,428.9B | −$1,670.5B | −$1,426.8B | 17.1% over |

Year by year, against CBO's own path:

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| eliminate, model | 135.3 | 187.4 | 194.3 | 201.6 | 209.7 | 217.7 | 225.7 | 234.2 | 242.6 | 251.6 |
| eliminate, CBO | 54.4 | 184.3 | 190.1 | 194.9 | 199.2 | 203.7 | 208.4 | 213.4 | 219.4 | 225.6 |
| 90%, model | 51.9 | 71.0 | 73.9 | 77.0 | 80.3 | 83.4 | 86.5 | 89.9 | 93.4 | 96.9 |
| 90%, CBO | 22.5 | 72.3 | 73.9 | 75.3 | 77.0 | 78.9 | 80.2 | 81.4 | 82.5 | 83.6 |

The first year is $80.9B of the $206.8B gap on elimination and $29.4B of the
$76.5B gap on the 90% cap. The rest is growth: from the second year on, the
model's path rises 3.8% a year where CBO's rises 2.6% (elimination), and 4.0%
against 1.8% (90% cap).

**My guess in §1 was wrong.** I expected 20% to 37% over and the rows come out
at about 11%.

### 3.2 The alternative §2.2 refuses

SSA's table puts the wage above which 10% of 2025 net compensation falls at
$295,957. The Joint Committee's level is $318,672 in 2025, above which SSA's
table has 9.4%. Scored with SSA's level instead, the 90% row would read
**−$728.3B, 0.1% from CBO**. It is not used, for the reason written in §2.2
before the script ran. A result that close comes from pairing a cap that is too
low with a base and an offset that are not CBO's.

### 3.3 Checks on the base

* **The Social Security actuaries.** Their path for the same change (E2.1, in
  the repository for the Social Security page) raises $3,493B over FY2027–2036
  before any offset for lower income taxes, against this lane's $3,053.5B. The
  base here is 12.6% *below* theirs, which also counts self-employment income
  and uses the Trustees' own wage projection. So a base that is too large is
  not what separates this score from CBO's.
* **The Tax Foundation** puts the change at about 0.83% of GDP in 2027 and $3.2
  trillion over ten years, close to this lane's figure before the offset. Most
  of the distance between the published estimates is about the size of the
  offset for lower income and payroll taxes. The Tax Foundation page does not
  say whether it takes one, so this is a comparison of numbers and not a claim
  about its method.
* **The new maximum.** The rule in §2.2 gives $345,816 for 2027. The Tax
  Foundation states $346,000 for the same design
  (<https://taxfoundation.org/tax-reform-guide/>, Option 44).
* **The wage path.** CBO's February 2026 wages in place of February 2024's move
  the two rows and the two proposals by $0.2B at most.

### 3.4 The shipped proposals (FY2026–2035, February 2026 cap path)

| proposal | before | after | change |
|---|--:|--:|--:|
| Eliminate the cap | −$3,200.0B | **−$2,023.2B** | −36.8% |
| Raise the cap to 90% | −$800.0B | **−$835.8B** | +4.5% |
| $250,000 donut | −$1,794.7B | −$1,794.7B | none |

Both stop printing the same figure every year. No other proposal moves.

List prices on Build go from −$3,200.0B to −$1,893.3B and from −$800.0B to
−$727.6B. Four of the five starting packages hold cap elimination, so their
totals fall; the composer may also pick different policies. The new totals are
in the outturn.

"Who pays" tables for the two proposals are rescaled to the new scores. Their
splits may move in the last digit, because the split reads the same cap path as
the score instead of a 4.4% growth rate.

### 3.5 Tiers

| reading | before | predicted after |
|---|---|---|
| Tuned (fitted) | 14 @ 1.5%, median 0.1%, 14 within 15 | **12 @ 1.7%**, median 0.2%, 12 within 15 |
| ... held in place | 24 @ 9.4% | 22 @ about 10.3% |
| Real-policy checks (reconstructions) | 45 @ 36.8%, median 29.1%, 12 within 15, 19 within 25 | **47 @ 35.7%**, median 28.4%, 14 within 15, 21 within 25 |
| ... retired held in | 47 @ 52.2% | 49 @ 50.5% |
| Option checks (44 rows) and every class ceiling | 11.5%, 33 within 15, 40 within 25 | **byte-identical** |
| Leave-one-out | 19 @ 35.3%; Payroll 32.3% | 19 @ **32.2%**; Payroll **12.8%** |

Neither tier improves. The Tuned tier loses two rows whose 0.0% was the target
written into the module, and the reconstruction tier gains two rows below its
mean. On the 45 rows it already held, it reads 36.8% before and after.

The leave-one-out fall is the same kind of change: the held-out donut read
86.7% through the deleted table and now reads its own 17.1%. Declaring the
three rows "not cross-validatable" would read 35.9% over 16.

## 4. Falsification

The lane has failed its own test if any of these happen, and the outturn says so
rather than adjusting anything:

1. Either row, or either proposal, is more than $1B from §3.
2. `ss_donut_250k`, any out-of-sample row, any class ceiling or any proposal
   outside this pair moves.
3. The Social Security page's figures from the actuaries move.
4. Any of the seven published distribution tables moves.
