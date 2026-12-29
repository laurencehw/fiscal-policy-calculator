# Where the response of capital gains comes from

December 28, 2026. This changes what the texts say about two numbers. Neither number changes, so no
score, comparison or limit can move, and there is nothing to predict.

## 1. What was wrong

When the tax rate on gains rises, people sell less. The calculator uses a lasting elasticity of 0.72 at a
22% tax rate and adds another 1.20 in the first year. The Parameters and Methods pages, a note on a blind
test, Ask's note, the README and the older app credited both numbers to one study, Dowd, McClelland and
Muthitacharoen (2015).

- **The lasting one is the Treasury's.** The study's own lasting elasticity is 0.98 at that rate. It prints
  0.72 too, but for the average tax rate in its own data, about 17%.
- **The first-year one is an assumption.** The study's 1.2 is its whole response to a rate that changes for
  one year. The calculator adds it to the lasting response, in the first year of a change that lasts.

## 2. What the sources print

| Source | Lasting elasticity | First year |
|---|---|---|
| The study, [abstract](https://ideas.repec.org/a/ntj/journl/v68y2015i3p511-544.html) | 0.72 | |
| Its [working paper of 2012](https://www.cbo.gov/sites/default/files/112th-congress-2011-2012/workingpaper/43334-taxelasticitycapgains.pdf), pp. 6 to 12 and Table 5 | 0.79, from three coefficients per point of tax: last year's rate +0.053, this year's −0.061, next year's −0.033 | 1.20, from this year's coefficient alone. The people who sell pay 17.43% on average |
| [CRS R48562](https://www.everycrsreport.com/reports/R48562.html) (2025), Table 4, converted to a 22% rate | 0.98 for this study, after its authors corrected a coding error. Eight studies run from 0.22 to 0.98 | |
| [CRS R41364](https://www.everycrsreport.com/reports/R41364.html) (March 2026), Table 1, from the agencies | Treasury 0.72 (a coefficient of 3.25), Joint Committee 0.68 (3.1), both at 22% | none for either |
| [Dowd and McClelland (2024)](https://www.taxpolicycenter.org/sites/default/files/publication/165863/the_sensitivity_of_the_tax_elasticity_of_capital_gains_to_lagged_tax_rates_and_migration.pdf) | 0.71 at 22% by CRS's conversion | |

The coefficients of the working paper add up. Their sum, −0.041, times 17.43 is −0.71, and this year's
alone gives −1.06. The rest of the printed elasticities comes from the decision whether to sell at all,
which the study estimates beside them.

## 3. The first year of a change that lasts

In the study's equation the gains of a year depend on last year's rate, this year's and next year's. When a
rate rises for good, last year's is still the old one in the first year. The extra fall of that year is then
the coefficient on last year's rate, 5.3% of gains for each point of tax. The calculator's 1.20 at 22% is
5.5% for each point, for the gains whose timing people can choose. So the size is close to what the
study's equation gives for this case, and the name of the number belongs to another one.

This is one version of one study. It makes the assumption a reasonable one and does not turn it into a source.

## 4. What the texts say now

- The registry calls the lasting elasticity an agency's number, with CRS R41364 as its source, and the
  first-year one an assumption, with the study named in the note. The Parameters and Methods pages, the
  classroom glossary and the API read them from there.
- Ask's two notes, the older app, the notebook, the README, `docs/METHODOLOGY.md`, the lesson from the blind
  test, the two comparisons that name the source, and the code's own comments say the same.
- `tests/test_parameter_registry.py` fails if a text credits 0.72 to the study again without naming the
  Treasury.

## 5. Left open

- **The sizes.** The owner fixed both in September 2026 (Decision 3 in
  [`MODELING_IMPROVEMENT.md`](../MODELING_IMPROVEMENT.md)). Whether the lasting one stays is a question in
  the [roadmap](../ROADMAP.md).
- **The first year.** CRS gives no first-year response for the Treasury or the Joint Committee, and no other
  document was found that does.
