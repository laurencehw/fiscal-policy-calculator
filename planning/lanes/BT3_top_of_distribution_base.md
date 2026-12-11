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
To be appended.
