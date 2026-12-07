# Budget anatomy: an illustrative baseline layer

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
