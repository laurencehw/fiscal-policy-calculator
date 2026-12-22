# Lane BT3: the base at the top on the February 2026 baseline (pre-registration)

Entered 2026-12-11, before any file of the module was opened for this lane. Owner go-ahead: "Go. Let's fix everything" (2026-12-11, thread "Improve model after CBO blind test"), on a list drawn from the CBO 2027 blind test outturn (`REVIEW_cbo_options_2027_blind.md`).

Rules shared by the four BT lanes: no constant is fitted to any target; the mechanism must be sourced; the fix is judged on the pre-registered tier's earlier-edition rows and is never tuned to a 2027 figure; a regression is reported as a regression; a blind row leaves the blind battery on the day its gap is studied to diagnose a miss or choose a fix, **whether or not a code change follows** (`blind_cbo2027.RETIRED_FROM_BLIND`); it keeps its place and its number in the original dated result (`cbo_options_2027/blind_result_2026-12-11.json`), which is archived and never recomputed, and every later reading carries its own model revision and is labelled not blind.

## Finding that prompts it
Three blind rows under-predict in the same direction: LTCG/QDIV +2pp 19.8% (the 2024 sibling is 10.5%), top two brackets 16.7%, top four 12.8%; all rates is 2.5%. The error rises with the threshold, which points at the growth of the top of the base, not at the rate mechanism. **Hypothesis only.**

## Revision 1 (2026-12-11, owner review, before any module file was opened)

Two separate diagnoses, and the nested options already locate the first.

### A. Ordinary brackets: use the nested designs

All three alternatives add two points on one baseline, so differences between them isolate bracket ranges (ten-year deficit reduction, $B; archived blind readings):

| Scope added | JCT | Calculator | Calculator vs JCT |
|---|--:|--:|--:|
| Top two brackets | 353.3 | 294.4 | 16.7% low |
| Next two (top two to top four) | 410.2 | 371.2 | 9.5% low |
| Remaining three (top four to all) | 2,169.6 | 2,195.6 | 1.2% high |

An across-the-board increase in the income base would **worsen** the last line, so that is ruled out as a fix. These are differences of whole policy estimates: behavioural responses and interactions also differ across designs, so the arithmetic does not identify an amount of missing income. The diagnosis compares the February 2026 bracket floors by filing status and year, the base above each floor, and its year-by-year growth. **Nothing in the ordinary-rate path changes unless a published series measures that same base.** An aggregate individual-income-tax receipts series cannot answer the question.

### B. Capital gains and dividends: separately

The $129.0B benchmark raises rates on **both** long-term gains and qualified dividends. A realizations series alone cannot validate the dividend base or the response to the higher rate. The diagnosis compares each source definition and vintage, and separates the projected pre-reform base from realization timing after the reform. Any change must be confined to February 2026: earlier-vintage rows must reproduce to the cent.

## Blind rows leaving the battery

On the day each diagnosis opens, under the one rule above and whether or not anything ships: `cbo2027_opt37_top2_brackets_2pp` and `cbo2027_opt37_top4_brackets_2pp` (and `cbo2027_opt37_all_rates_2pp`, since the nested comparison reads it) for A; `cbo2027_opt45_ltcg_qdiv_2pp` for B.

## Outturn

### 2026-12-11: both diagnoses, no model change

`scripts/bt3_nested_brackets.py` prints every figure and `tests/test_bt3_diagnosis.py` pins them. The three option-37 rows and the gains-and-dividends row left the blind battery today; their archived readings are unchanged. No module file changed.

**A published series does measure the same base.** CBO's *Revenue Projections, by Category*, February 2026 edition, publishes ordinary taxable income by statutory bracket and calendar year (`rev_iit_bracket_1..7`, already transcribed in `cbo_income_detail.csv` and read by nothing as a level). Two points on a range of brackets raise 2% of that income before anyone responds.

**A. Ordinary brackets, fiscal 2027-2036, $B.**

| Range | Calculator static | CBO static | Static gap | Calculator offset | Calculator total | Published | Published over CBO static |
|---|--:|--:|--:|--:|--:|--:|--:|
| Top two brackets (6-7) | 397.3 | 565.9 | 29.8% low | 25.9% | 294.4 | 353.3 | 62.4% |
| Next two (4-5) | 516.6 | 468.4 | 10.3% high | 28.2% | 371.1 | 410.2 | 87.6% |
| Remaining three (1-3) | 2,217.4 | 2,161.0 | 2.6% high | 1.0% | 2,195.6 | 2,169.6 | 100.4% |

1. **The base above the 35% floor is about 30% short.** The ratio to CBO's series is 0.72 in 2027 and 0.69 in 2036, so it is a level and not a growth rate (4.3% a year against CBO's 4.9%).
2. **The published total implies a larger response at the top than the calculator applies.** JCT's figure is 62.4% of CBO's static base; the calculator keeps 74.1% of its own. A short base and a small response partly cancel, which is why the row read 16.7% low and not 30%.
3. **The next two brackets run the other way.** The base is 10.3% high and the calculator's response is too large (it keeps 71.8% where the published figure is 87.6% of static). The 9.5% reading is again a net.
4. **The bottom three need nothing.** Base within 2.6%, response near zero on both sides.
5. The same pattern is in the previous edition: on the February 2024 series the top-four static base is 702.4 against 792.9, 11.4% low (`scripts/ordinary_base_decomposition.py`); here brackets 4 to 7 together are 913.9 against 1,034.3, 11.6% low.

Years are matched one to one and the published figures are fiscal years that include responses and timing, so the last column bounds the response and does not measure it.

**B. Long-term gains and qualified dividends, +2 points.**

| | Calculator | CBO series (`rev_iit_taxable_capgains_divs`) |
|---|--:|--:|
| Static, ten years | 362.5 | 365.4 |
| Static, first three years | 88.2 | 103.0 |
| Response | 71.4% of static | published 129.0 implies 64.7% |

The projected base is right in total, within 0.8%, and dividends are inside CBO's series, so neither the level of gains nor the dividend base explains the gap. Two things differ. CBO's path is front-loaded (high in 2027, falling to 2029, then growing about 3.8% a year) where the calculator's grows smoothly at 5.8%. And the published total implies a response of about 65% of static where the calculator applies 71%. The whole 19.8% gap is in the response and its timing.

**Nothing ships from this lane.**

- B is a disagreement about realization response. The elasticities are frozen (Decision 3), and nothing here is a source for different ones.
- A has a sourced base, and using it is a model change that moves pre-registered rows, so it needs its own registration before any file is opened. Arithmetic on the figures above, not a run: pricing statutory-bracket reforms on CBO's bracket income with the calculator's current response would put the top-two row near 19% **high** (from 16.7% low), the top-four row near 1% low (from 12.8% low) and the all-rates row near 0.5% low (from 2.5% low). The top-two row would cross its target because the response at the top is too small, which is finding 2 and a second, separate question.

**For a later lane.** Read the static base of a statutory-bracket rate change from CBO's bracket income on the scored vintage, where that edition publishes it; register predictions for `cbo_opt45_top4_brackets_2pp`, `cbo_opt45_all_rates_1pp` and `cbo2023_opt13_top4_brackets_2pp` first; state what happens to the rows whose windows the bracket series does not cover (the 2018 and 2020 volumes); leave the response weight alone and report the top-two crossing as a registered regression if it occurs.

## Note added 2026-12-22

The 29.8% shortfall in the top two brackets had a cause this lane did not find. Those brackets start inside IRS income classes, and the rate path divided each class's dollars in proportion to its filers. With that corrected ([`REVIEW_income_class_split.md`](REVIEW_income_class_split.md)) the static base reads 8.1% under CBO's for the top two brackets, 0.6% under for the next two and 0.7% under for the bottom three. The figures above are left as they were measured.
