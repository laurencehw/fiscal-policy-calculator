# Lane BL3: more measured overlaps in Build

Pre-registered 2026-12-21, before any code. Follows `BET4_joint_build_scoring.md`,
which shipped one measured overlap, the top rate with SALT cap repeal. Laurence
asked for packages to be scored jointly. This lane measures every pair the
repository has the inputs for and says so for the rest.

## 1. Three ways to know a pair

**A. The household microsimulation.** Today three Build rows run on it. Four more
can, because the calculator already holds what they need:

| row | reform in the microsim |
|---|---|
| `charitable-deduction-cap` | itemized gifts are worth at most 28 cents a dollar |
| `mortgage-deduction-eliminate` | imputed mortgage interest is not deductible |
| `salt-deduction-eliminate` | SALT cap of zero |
| `amt-repeal-individual` | AMT set to zero |

`impute_salt_and_itemized` already imputes mortgage interest plus gifts as one
ratio from SOI Table 2.1. It will also carry the two apart. The total does not
change, so nothing scored from it moves. The new reforms are used only for
overlaps, not for distribution tables or scores.

**B. The calculator's own formulas.** The corporate rate enters two international
options directly, and Pillar Two and GILTI reform claim the same profits:

* FDII is a deduction, worth more at a higher rate: overlap = alone x (t/21% - 1).
* GILTI is taxed at half the statutory rate. A 28% rate already takes it from
  10.5% to 14%, so a reform that sets 21% adds less. The overlap is that 3.5
  points on the module's own GILTI base, after its foreign-credit and behavioral
  shares.
* GILTI with Pillar Two: the module's own `_estimate_base_overlap`, run with both.

**C. The law.** The senior and car-loan deductions phase out completely by
$250,000 of income, and the top-rate option starts at $400,000 of taxable income.
Nobody is touched by both. Kind `no_overlap`, with that reason.

Overlaps stay **shares** of one member's own yield, applied to the calculator's
score, as in bet 4.

## 2. Predictions

Shares are in revenue terms: positive means the pair raises more than the two
alone. Section B is arithmetic by hand; section A is a range from SOI totals.

| pair | reference | predicted share | in the calculator total |
|---|---|--:|--:|
| corporate 28% x FDII repeal | FDII | +33.3% | -36.9 |
| corporate 15% x FDII repeal | FDII | -28.6% | +31.6 |
| corporate 28% x GILTI reform | GILTI | -19.4% | +44.6 |
| corporate 15% x GILTI reform | GILTI | +16.6% | -38.3 |
| corporate 28% x international package | package | -2.2% | +7.7 |
| corporate 15% x international package | package | +1.9% | -6.6 |
| GILTI reform x Pillar Two | GILTI | -26.6% | +61.2 |
| international package x Pillar Two | package | -17.3% | +61.2 |
| top rate x charitable cap | top rate | +7 to +13% | -16 to -30 |
| top rate x mortgage repeal | top rate | +2 to +4% | not scored |
| top rate x SALT elimination | top rate | +1 to +2% | not scored |
| SALT cap repeal x charitable cap | SALT | -1 to +0.5% | small |
| SALT cap repeal x mortgage repeal | SALT | +5 to +15% | not scored |
| SALT cap repeal x AMT repeal | SALT | -5 to -25% | +37 to +185 |
| mortgage repeal x SALT elimination | larger | -5 to -20% | not scored |
| top rate x SALT cap repeal | top rate | -16.35%, unchanged | +37.8 |

"Not scored" rows have no calculator score, so their overlap is described and not
added to a total.

## 3. Checks and what would falsify this

* **Pairs against the whole.** Build adds pairwise overlaps. For three or more
  microsim rows that is an approximation. I will measure every allowed set and
  report the worst gap between the pairwise sum and the joint run. If it is more
  than 5% of the joint total's size for any set, Build must use the set's own
  measurement and not the pairs.
* The top rate x SALT repeal share stays at -16.35%.
* No score, benchmark row or distribution table moves.

## 4. What stays unmeasured

Tariffs on tariffs (the module has no joint import response, and its first-year
import loss at large rates is unsourced), payroll options with each other, the
corporate minimum tax with the corporate rate, tips and overtime with the top
rate, enforcement and drug pricing. Build keeps saying so by name.

The microsim's current law is a $10,000 SALT cap, where the calculator's SALT
score uses the $40,000 cap through 2029. The overlap shares are therefore a
little large for the first four years, as they already were in bet 4.
