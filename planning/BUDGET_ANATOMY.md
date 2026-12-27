# Budget anatomy: an illustrative baseline layer

> **A record, not the current plan.** What is open now is in [ROADMAP.md](ROADMAP.md).

Status: plan, 2026-12-07. Owner: Laurence. Implementer: Gemini Neon High via agy on DellSam, reviewed by Claude before each PR.

## Why

Every score on the site is a ten-year change (-$252B, +$4.6T). Nothing on the site shows the levels those changes sit in. This layer adds a **Budget anatomy** page that shows the levels and the accounting identities behind them, and a one-line **scale check** under headline scores. Each chart teaches one identity:

| Piece | Identity it teaches |
|---|---|
| Budget Sankey | revenues + offsetting receipts + borrowing = outlays, in one fiscal year |
| Debt waterfall | debt(end) = debt(start) + primary deficits + net interest + other financing; in % of GDP, minus growth dilution |
| Composition ribbons | revenue has stayed in a narrow band of GDP for 60 years while outlays rotated from defense to transfers and interest |
| Scale check | a proposal's average year against net interest, the primary deficit, and the line item it changes |

Later, not in this plan: tax expenditures vs outlays, debt holders and maturity, the incidence bridge, a trust-fund split of the Sankey, a real-dollar unit.

## Hard rules

1. **Every number comes from a pinned primary source.** No typed figures in components or copy. A sentence that states a number reads it from the data file (e.g. the revenue band is computed as min/max of the series, not typed as "16-19%").
2. **Scores do not move.** No change to `fiscal_model/` scoring, `engine/`, validation, or any existing `site_data/` file other than adding the new one. `cold_holdout.py --json` must be byte-identical.
3. **Static data only.** One precompiled JSON file; no runtime call to the engine.
4. **No new npm dependency.** Hand-written SVG React components (Recharts cannot draw a Sankey or waterfall well). Inline labels on flows and bars, not legends.
5. **Copy:** US spelling, plain teaching-grade sentences, Laurence's voice (see `planning/` voice notes and PR #222). No "X, not Y" slogans, no triplets, no robust/seamless/delve/leverage, no em-dash chains.
6. **Stocks vs flows.** Stocks are solid grounded columns labelled "End of FY2025". Flows are ribbons or steps labelled "Per year, FY2026". Never put a stock and a flow on one bar scale without the bridge.
7. Each chart has a "Show the numbers" table and an `aria-label`. Pages must pass `npm run layout` at 1440px and 390px.

## Sources (pinned)

All from `https://github.com/US-CBO/cbo-data` (public domain), at commit **c22d416f24055a05cbdf0b49dde4b99f66be66e2** (2026-11-30). SHA-256 is of the bytes GitHub serves (LF line endings; vendor with `.gitattributes -text`, see PR #167 for why).

| File | What | SHA-256 |
|---|---|---|
| `data/budget/historical_budget/annual_fy_2026-02.csv` | CBO historical budget data, FY1962-FY2025, $B and % of GDP | `8fee9c6ec249b8b1685a189edbb28cfa8233022f72fe4f65723eb886c7ac7309` |
| `data/budget/ten_year_budget/annual_fy_2026-02.csv` | CBO February 2026 baseline, FY2025-FY2036 (identical to the copy already vendored at 284a9566) | `6a2d727e70fb53512e45afdcc8d145f7dc952b2d4e87ca03591cb4e5bd63f0db` |
| `data/economic/historical_economic/annual_fy_2026-02.csv` | fiscal-year GDP history, for % of GDP where the budget file has no share | `12de0d87266f485685362fca9e8bfaff4d1c3ab5913e2eeee069bf3c7686d651` |

Rule for the splice: FY1962-FY2025 from the historical file, FY2026-FY2036 from the February 2026 baseline. The page labels the vintage ("CBO, February 2026") and draws a dashed line between FY2025 and FY2026.

## Data artifact (PR 1)

- Vendor the three files under `fiscal_model/data_files/budget_anatomy/sources/` with a `PROVENANCE.csv` (URL, commit, SHA-256, fetch date) and a script `scripts/build_budget_anatomy.py` that verifies the digests and refuses to write on a mismatch (copy the pattern in `scripts/fetch_cbo_baseline.py`).
- `export_static.py` gains `budget_anatomy_payload()` that reads the vendored files (no network) and writes `site_data/budget-anatomy.json`.
- Schema, per fiscal year 1962-2036, all in $ billions plus `gdp`:
  - `revenue`: `individual_income`, `payroll`, `corporate_income`, `customs`, `other` (= excise + estate and gift + miscellaneous; the projection file reports only the sum, so the history is summed the same way), `total`
  - `offsetting_receipts` (positive number; CBO books it as negative mandatory outlays)
  - `mandatory`: `social_security`, `medicare`, `medicaid_and_other_health`, `income_security`, `veterans_and_federal_retirement`, `other`, `total_gross` (before offsetting receipts)
  - `discretionary`: `defense`, `nondefense`, `total`
  - `net_interest`, `outlays_total`, `deficit` (positive = borrowing), `debt_held_by_public_end`, `other_means_of_financing` (projection years; history may be null)
  - `projected: bool`
- The ten-year file uses different mandatory aggregates from the historical file (`proj_mand_health_care`, `proj_mand_other`, `proj_mand_retirement` ...). Map them to the categories above explicitly in one table in the script, with a comment per line naming CBO's variable.
- **Tests (Python, `tests/test_budget_anatomy.py`)**, every year:
  - revenue components sum to CBO's `rev_total` within $0.5B
  - mandatory components sum to CBO's mandatory total before offsets within $0.5B
  - `revenue.total + offsetting_receipts + deficit = mandatory.total_gross + discretionary.total + net_interest` within $1B (this is the Sankey identity; if it fails, the mapping is wrong; fix the mapping, never add a plug)
  - computed debt/GDP matches CBO's printed `debt_held_by_public_gdp_share` within 0.1pp
  - the vendored digests match the table above

## PR 1: page and budget Sankey

- New page `/budget`, title "Budget anatomy". Add it to `web/lib/nav.ts` in the Explore group, the sitemap, and the footer as nav.ts already does.
- Page order: short intro (two or three sentences), Sankey, then placeholders are **not** shipped; the waterfall and ribbons arrive in their own PRs.
- Sankey, default FY2026, year selector FY1962-FY2036 (a slider plus prev/next buttons).
  - Left column: individual income, payroll, corporate income, customs, other revenue, offsetting receipts (thin, with a one-line note: "mostly Medicare premiums; CBO nets them against mandatory spending"), and **Borrowing** last, in a hatched fill.
  - Middle: one node, "Federal budget, FY2026".
  - Right column, grouped: Mandatory (Social Security, Medicare, Medicaid and other health, income security, veterans and federal retirement, other), Discretionary (defense, nondefense), Net interest. Group brackets labelled with each group's total and share of outlays.
  - Surplus years (FY1969, FY1998-FY2001): no borrowing node; a "Surplus (pays down debt)" node on the right.
  - Units toggle: dollars / % of GDP. Labels show both value and share of outlays.
  - Phone (<640px): two horizontal 100% stacked bars (money in, money out) with the same nodes and labels, not a squeezed Sankey.
- Policy overlay: `/budget?preset=<id>`, and a "See it in the budget" link from each `/explore/[id]` page. Read the preset's own year-by-year conventional path from the existing per-preset export; for the selected year (if inside FY2026-FY2035) draw a translucent delta band on the node(s) the policy changes and the same amount on the Borrowing node. Outside the window, show "This proposal's score covers FY2026-FY2035". The preset-to-node map is one explicit table in `web/lib/anatomy.ts` with a test that every preset id maps to a node or to "several" (then the band goes on Borrowing only, with a sentence saying why).
- Web tests `web/lib/anatomy.test.ts` (add to the `test` script): node sums equal both sides; surplus-year handling; preset map coverage.

## PR 2: ten-year debt waterfall

- Window FY2026-FY2035, the site's scoring window. Start: debt held by the public, end of FY2025. End: end of FY2035.
- Dollar view: start column, step up by cumulative primary deficits, step up by cumulative net interest, step by other means of financing, end column. Test: steps sum to end - start within $1B.
- % of GDP view (default): with d = D/Y, the exact identity each year is
  d_t - d_{t-1} = (primary deficit_t + net interest_t + other financing_t) / Y_t - d_{t-1} (1 - Y_{t-1}/Y_t).
  Sum over the window: start ratio, + primary deficits, + net interest, + other financing, **- growth dilution** (a downward step), = end ratio. Test: it telescopes exactly (within 0.01pp) and the end ratio matches CBO's printed share within 0.1pp.
- One sentence under it, numbers read from the data, e.g. "Net interest adds X points of GDP to the debt ratio over the decade; growth in GDP takes away Y."
- Optional overlay with `?preset=`: an extra step for the proposal's ten-year conventional total, labelled "This proposal (conventional score, excludes the interest on the added debt)".

## PR 3: composition ribbons, FY1962-FY2036

- Two stacked-area panels in % of GDP (dollars available by toggle): revenues (the five revenue categories) and outlays (Social Security, Medicare, Medicaid and other health, other mandatory net of offsetting receipts, defense, nondefense, net interest). Total line on each. Dashed vertical line and label "CBO projection" from FY2026.
- Note: in the outlays panel the mandatory "other" is shown net of offsetting receipts so the panel sums to total outlays; if that series goes negative in any year, combine it with income security and say so in the caption.
- Caption sentences computed from data: the revenue band's min and max over FY1962-FY2025 and their years; defense share in FY1962 vs FY2025; net interest FY2025 vs FY2035.

## PR 4: inline scale check

- Under the headline ten-year score on `/explore/[id]`, the `/tailor` result and the `/build` total: one line, one thin bar, showing the proposal's average year (ten-year total / 10) against FY2026 net interest, the FY2026 primary deficit, and the line item the proposal changes (from the PR 1 preset map; Tailor maps by its own policy type; Build uses the package total against net interest and the primary deficit only).
- Text example (numbers from data): "About $X billion a year: Y% of net interest in FY2026, Z% of the primary deficit, W% of corporate income tax receipts." Link: "See it in the budget".

## Process for each PR

1. Branch from the latest `main` (`claude/budget-anatomy-<piece>`), rebase before handing back; other threads are merging.
2. Before handing back: `ANTHROPIC_API_KEY= python -m pytest tests/test_budget_anatomy.py tests/test_current_evidence.py -q`, ruff, the mypy gate, `cd web && npm run typecheck && npm test && npm run build && npm run layout`, and `python scripts/cold_holdout.py --json` diffed against main (must be identical).
3. Screenshots at 1440px and 390px of every new chart.
4. Claude reviews, then opens one PR per piece. Laurence says "merge" in the thread.

## Revision 2 (2026-12-07): second proposal folded in

Laurence pasted a fuller proposal later the same day. What holds up is added below as PRs 5-9, after PRs 1-4. **Every number in that proposal is treated as unverified.** Several are already contradicted by CBO's own files (FY1962-2025 revenue ranged 14.5%-20.0% of GDP, not 16%-19%; FY2026 Feb baseline net interest is $1,039B, not $1.14T; Feb baseline defense $884.5B and nondefense $995.8B, not $0.92T / $0.91T). Its FY2026 "actuals" ($5.40T revenue, $1.99T deficit, customs $173B after an IEEPA ruling) are only to be shown if a primary source says so.

Changes to PRs 1-4 (apply in the PR still open for that piece, or in PR 6):
- **URL state.** `/budget` reads and writes `fy`, `unit` (`dollars`|`gdp`), `view` (anchor), `preset` (one or more ids, comma-separated) and later `fund` (`unified`|`split`) and `basis` (`baseline`|`actual`). Same URL, same picture, so classroom problem sets can link a state.
- **Stocks vs flows** stays as in Hard rule 6. Stocks carry a balance-sheet date, flows say "per year".

New pieces:

**PR 5: FY2026 projected vs actual.** FY2026 ended 30 September 2026. Fetch Treasury's Monthly Treasury Statement for September 2026 (fiscal-year totals) from `api.fiscaldata.treasury.gov` (MTS Table 4 receipts by source, Table 5 or 9 outlays, Table 1 totals) on DellSam (the cloud cannot reach it), save the raw JSON responses verbatim under `fiscal_model/data_files/budget_anatomy/sources/` with URL, query and SHA-256 in `PROVENANCE.csv`. If CBO's Monthly Budget Review for September 2026 can be fetched (cbo.gov, browser pane), add it the same way, since it splits outlays into CBO's categories. On the FY2026 Sankey, a `basis` toggle "February 2026 projection | Actual (Treasury, Sept 2026 MTS)" for the lines a source covers; lines with no actual stay at the projection and are marked so. A small table lists projected, actual and difference per line. Copy explains the largest gaps only with what a source states; if no source states a cause, say so.

**PR 6: overlay honesty and packages.**
- Overlay band style follows the preset's evidence tier from `credibility` in its existing export (`own_row_tier`, `evidence_type`): calibrated = solid edge, pre-registered/out-of-sample class = dashed edge, unfitted reconstruction or no benchmark = hatched. The caption prints the tier label and the row's own error from the same export. No new error numbers.
- Multiple presets (`preset=a,b`) and a Build package: Build gets a "See it in the budget" link that passes its policy ids; the overlay sums the presets' conventional year effects and says it is a sum of list prices with no interaction, as Build already does.

**PR 7: trust funds vs general fund.** The center toggle splits Social Security (OASI, DI), Medicare (HI, SMI) and Highway trust funds from the general fund, including intragovernmental transfers, for the years a primary source covers (MTS trust fund tables, or Treasury/OMB). If the source covers only recent years, the toggle is disabled outside them with a sentence saying why.

**PR 8: outlays vs tax expenditures.** Paired bars by function (health, retirement, income support and families, housing, business and capital, education) for one year: direct outlays from the anatomy file, tax expenditures from Treasury OTP's latest published tax expenditure table (or JCT's latest JCX estimates; pick one and say which, and never add the two). Show the caveat that tax expenditures are not additive. Each tax-expenditure block links to the scored presets that change it (SALT, charitable, employer health, step-up, mortgage, CTC/EITC, PTC) using an explicit map with a coverage test.

**PR 9: who holds the debt and when it matures.** A dated stock column: gross debt = intragovernmental + held by the public; public split into Federal Reserve, foreign, and other domestic, from FRED (GFDEBTN, FDHBFRBN, FDHBFIN; fetched on DellSam, vendored with digests) or Treasury MSPD/TIC. A maturity bar (bills, notes, bonds, TIPS, FRNs) and average interest rate on marketable debt from Treasury fiscaldata (MSPD, average interest rates). Dates on every bar.

Still later, not planned yet: incidence bridge by revenue source, a real-dollar unit, cross-site links.

## Revision 3 (2026-12-07): FY2026 actuals checked against primary sources

The FY2026 "actuals" that Revision 2 left unverified were checked on DellSam against Treasury's Monthly Treasury Statement (MTS) for September 2026 (fiscaldata API, Tables 1, 4 and 9) and against CBO's *Monthly Budget Review: Summary for Fiscal Year 2026* (cbo.gov/publication/61986, 9 November 2026). The raw responses are vendored under `fiscal_model/data_files/budget_anatomy/sources/actuals/` and listed in `PROVENANCE.csv`. All figures are in $ billions.

- **Verified.**
  - Total receipts 5,403.3, net outlays 7,395.8 and the deficit 1,992.5 (MTS Table 1).
  - Net customs duties 173.2, which is 317.8 gross less 144.6 of refunds (MTS Table 4). Customs refunds were 7.5 in FY2025.
  - Against the February 2026 baseline, the MTS figures give revenue 192.6 lower, outlays 52.8 lower and the deficit 139.8 higher. CBO's summary rounds these to 193, 53 and 140. CBO attributes the revenue shortfall to "smaller-than-expected customs duties, which were partially offset by larger receipts from individual income taxes". It names the Department of Education as the largest overestimate on the outlay side.
- **Confirmed, outside the data file.** The Supreme Court held in *Learning Resources, Inc. v. Trump*, No. 24-1287 (20 February 2026), that IEEPA does not authorize tariffs, and CBP published an IEEPA duty refunds fact sheet. Both are saved in research-ops, not in this repo.
- **Unverified.** How much of the 144.6 of customs refunds repaid IEEPA tariffs. No fetched source states it, so page copy reports the refund line and says the source does not split it.
- **Comparable lines.**
  - MTS Table 4 receipts map one-to-one to the five revenue categories. Payroll is social insurance and retirement receipts. Other revenue is excise, estate and gift, and miscellaneous receipts.
  - On outlays, only net interest and Social Security are compared, and both are marked "function basis" (MTS Table 9 budget functions, not CBO's categories). The FY2025 cross-check: MTS net interest 970.4 against CBO's 969.9; MTS Social Security 1,580.7 against CBO's 1,575.3.
  - MTS Medicare (1,072.6) is net of premiums. National Defense (965.2) is a budget function, not discretionary defense. So Medicare, Medicaid, other mandatory, and defense and nondefense discretionary stay at the projection, marked as such. That holds unless CBO's FY2026 Monthly Budget Review PDF (`cbo.gov/system/files/2026-11/61986-MBR.pdf`) is saved by hand; cbo.gov's bot check blocks scripted downloads.
- **Debt held by the public, end of FY2026:** Debt to the Penny gives 32,425.0, against CBO's projected 32,095.2. The two concepts differ: at the end of FY2025 the figures are 30,277.8 and 30,172.4. The waterfall is not changed.

PR 5 design consequence: on the actual basis the Sankey keeps the identity "revenue + borrowing = net outlays" (MTS outlays are already net of offsetting receipts). The right side shows Social Security and net interest, both function basis, and one node, "All other outlays", for the remainder. The comparison table lists every line with its projection, its actual or "no comparable actual", and the difference.
