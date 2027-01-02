"""Map shipped presets to their validation-scorecard row — and say which tier it is.

Every preset that carries a ``CBO_SCORE_MAP`` ``official_score`` prints that
figure on a surface a user reads, so every one of them needs a row behind it and
a badge that says what kind of row it is. The three tiers mean different things
and must never be collapsed into one "validated within X%" claim (CLAUDE.md,
"What may be said about accuracy"):

* **fitted** — the row's amount was typed in or set by hand to reach an existing
  figure for the policy, the one it is compared with or an older one, or it
  repeats published amounts. How close it comes is not a test, and the badge says
  so.
* **reconstruction** — worked out from data and published inputs, so the gap to
  the published figure is a finding.
* **out_of_sample** — an option check: a row written down with its source before
  it was first scored. Its misses were studied afterward to improve the model, so
  it is no blind test, and no page calls it "out-of-sample".

How many rows sit in each tier and how far off they are is in the generated
report, ``fiscal_model/data_files/validation/current_evidence.json``.

Keyed by **stable preset id**, never by the display label. Labels embed the
score and are rewritten whenever a target moves (``target_revisions.py`` has
moved sixteen), so a label-keyed map loses entries silently on a rename; ids are
frozen because they ship in share links (``fiscal_model/preset_ids.py``).

Cost: the preset's own category of comparisons, worked out once per process and
shared with the API endpoint
(``validation/scorecard.rows_in``). Most categories take a few hundredths of a
second and a few take several seconds, so a badge never waits for a category that
is not its own.
"""

from __future__ import annotations

import re
from functools import cache

from fiscal_model.preset_ids import (
    CATALOG_PRESET_IDS,
    label_for_preset_id,
    preset_id_for_token,
)

# ---------------------------------------------------------------------------
# The badge map — preset id -> scorecard policy_id
# ---------------------------------------------------------------------------
#: Every preset with a scorecard row of any tier, in catalog order. The set is
#: pinned equal to the set of presets carrying a ``CBO_SCORE_MAP``
#: ``official_score`` by ``tests/test_no_headline_without_row.py``: a preset
#: that prints an official figure without a row, or a badge for a preset with no
#: official figure, are both failures. A row's tier and gap are in the scorecard.
#: They were copied beside each line here once, and went stale.
PRESET_ID_TO_SCORECARD_ID: dict[str, str] = {
    "tcja-full-extension": "tcja_full_extension",
    "tcja-extension-no-salt-cap": "tcja_no_salt_cap",
    "tcja-rates-only": "tcja_rates_only",
    "corporate-28pct": "corporate_28_current_law",
    "corporate-15pct": "corporate_15_current_law",
    "ctc-expansion-2021": "ctc_2021_current_law",
    "american-family-act-child-credit": "tpc2026_american_family_act",
    "ctc-extension": "ctc_extension",
    "eitc-childless-expansion": "eitc_childless_2021_indexed",
    "estate-extend-tcja": "extend_tcja_exemption",
    "estate-exemption-3-5m": "biden_estate_reform",
    "estate-repeal": "eliminate_estate_tax",
    "ss-cap-90pct": "ss_cap_90_pct",
    "ss-donut-250k": "ss_donut_250k",
    "ss-cap-eliminate": "ss_eliminate_cap",
    "niit-expand": "expand_niit",
    "amt-extend-tcja-relief": "extend_tcja_amt",
    "amt-repeal-individual": "amt_repeal_current_law",
    "amt-repeal-corporate": "repeal_corporate_amt",
    "aca-ptc-extend-enhanced": "extend_enhanced_ptc",
    "aca-ptc-repeal": "repeal_ptc",
    "cap-employer-health-exclusion": "employer_health_limit_median",
    "salt-cap-repeal": "salt_cap_repeal_current_law",
    "salt-deduction-eliminate": "salt_deduction_repeal_current_law",
    "mortgage-deduction-eliminate": "eliminate_mortgage",
    "step-up-basis-eliminate": "gains_at_death_no_exemption",
    "charitable-deduction-cap": "cap_charitable",
    # Lane BL2: OCACT's paths in dollars.
    "ss-chained-cpi-cola": "ss_chained_cpi_cola",
    "ss-cover-state-local": "ss_cover_state_local",
    # Lane BL1: priced from tax year 2025 claims.
    "tips-deduction-permanent": "keep_tips_deduction",
    "overtime-deduction-permanent": "keep_overtime_deduction",
    "senior-deduction-permanent": "keep_senior_deduction",
    "car-loan-interest-deduction-permanent": "keep_car_loan_deduction",
    # ── added by H6: a row existed for every one of these; no badge did ──
    "top-rate-39-6": "biden_high_income_tax",
    # ultra-millionaire-surtax-3pp and medicare-surcharge-2pp sat here
    # until lane R2 retired both scorecard rows: neither target could be
    # traced to any published document, so both presets lost their
    # CBO_SCORE_MAP official_score and a badge with no row would be a
    # claim with nothing behind it. Both presets still score and still
    # show the model's own estimate.
    "gilti-reform": "foreign_profits_full_rate",
    "fdii-repeal": "export_deduction_repeal",
    "pillar-two-adoption": "pillar_two_adoption",
    "international-package": "biden_full_international",
    "irs-enforcement-ira": "ira_enforcement",
    "irs-enforcement-double": "irs_money_restored",
    "millionaires-surtax-act": "yale2025_agi_surtax_10pp",
    "working-americans-tax-cut": "tf2026_income_tax_limit",
    "working-americans-surtax": "tf2026_agi_surtax_5_10_12",
    "keep-your-pay-act": "tf2026_keep_your_pay_act",
    "stock-buyback-tax-4pct": "jct2024_buyback_tax_4pct",
    "drug-negotiation-expand": "expand_drug_negotiation",
    "insulin-cap-universal": "insulin_private_2022",
    "drug-reference-pricing": "international_reference_pricing",
    "tariffs-end-added-since-2025": "tariffs_in_force",
    "tariffs-end-60-economies": "tariffs_60_economies_in_force",
    "tariffs-end-metals": "tariffs_metals_in_force",
    "tariffs-end-vehicles": "tariffs_vehicles_in_force",
    "tariff-all-imports-2pt": "tariff_all_imports_2_points",
    "tariff-universal-10pct": "trump_universal_10",
    "tariff-china-60pct": "trump_china_60",
    "tariff-auto-25pct": "auto_tariff_25",
    "tariff-steel-aluminum-25pct": "steel_tariff_25",
    "tariff-reciprocal": "reciprocal_tariffs",
    "ira-clean-energy-repeal": "repeal_ira_credits",
    "carbon-tax-50": "carbon_tax_50",
    "ev-credit-repeal": "repeal_ev_credits",
    "clean-energy-credits-halve": "halve_clean_energy_credits",
}

#: The 24 presets :data:`PRESET_TO_SCORECARD_ID` carried before H6, kept as its
#: membership **unchanged and on purpose**.
#:
#: ``composer._tier_for``, part of the old package code, reads that map's
#: membership as a *claim* and returns ``"calibrated"`` on it. Widening it would
#: extend the claim to every tariff, pharma and enforcement preset, so the new
#: coverage lands in :data:`PRESET_ID_TO_SCORECARD_ID`, which
#: :func:`get_validation_badge` reads. The membership is not the calibrated tier
#: today: most of the 24 are worked out from data now. Ask
#: :func:`is_calibrated_reference`, as the result page has done since
#: 2026-12-24.
LEGACY_CALIBRATED_PRESET_IDS: frozenset[str] = frozenset(
    {
        "tcja-full-extension",
        "tcja-extension-no-salt-cap",
        "tcja-rates-only",
        "corporate-28pct",
        "corporate-15pct",
        "ctc-expansion-2021",
        "ctc-extension",
        "eitc-childless-expansion",
        "estate-extend-tcja",
        "estate-exemption-3-5m",
        "estate-repeal",
        "ss-cap-90pct",
        "ss-donut-250k",
        "ss-cap-eliminate",
        "niit-expand",
        "amt-extend-tcja-relief",
        "amt-repeal-individual",
        "amt-repeal-corporate",
        "aca-ptc-extend-enhanced",
        "aca-ptc-repeal",
        "cap-employer-health-exclusion",
        "salt-cap-repeal",
        "step-up-basis-eliminate",
        "charitable-deduction-cap",
    }
)

#: Presets whose scorecard row does **not** score the object the preset builds,
#: with the divergence measured on 2026-09-09 and its cause. A badge asserts
#: something about the number on the screen, so this list is the exception to
#: that and it is declared rather than discovered:
#: ``tests/test_no_headline_without_row.py`` fails on any *undeclared*
#: divergence above 1%.
#:
#: The two ``base_rule`` entries this registry used to carry
#: (``ultra-millionaire-surtax-3pp`` and ``medicare-surcharge-2pp``) are gone,
#: and not because lane H1 closed them: lane R2 retired both scorecard rows for
#: want of a published target, so there is no row left for the app's headline to
#: diverge from. A future ``base_rule`` entry should still be deleted when the
#: shared ``ordinary_income_base`` default makes it moot. ``runner_shape`` entries are structural
#: — the validation runners build their own policy from the ``CBOScore`` record
#: and score it on the validation window, not the app's FY2026 one — so the test
#: asserts they *still* diverge, and the registry cannot rot into a blanket
#: exemption.
#:
#: ``baseline`` is the third kind: the app scores **today's law** and the row
#: scores the law **its own document** was measured against. Two presets carry it,
#: ``top-rate-39-6`` and ``estate-exemption-3-5m``. A row moved onto today's law
#: would stop checking its document, and a page left on the document's law would
#: print a number for a change that no longer exists, so both are right and the
#: entry says how far apart they are. Asserted to persist, like ``runner_shape``.
#:
#: ``salt-cap-repeal`` was the third until 2026-12-24. Its row priced ending a
#: permanent $10,000 cap with a typed-in amount, so the check beside the page's
#: headline ran neither the page's law nor its method
#: (``planning/lanes/REVIEW_older_figures.md``). The page is now compared with a
#: score on today's law. ``tests/test_tuned_rows.py`` compares every row's policy
#: with its page's, field by field.
HEADLINE_ROW_DIVERGENCE: dict[str, tuple[str, str]] = {
    "tcja-full-extension": (
        "runner_shape",
        "app 3,385.9 vs row 2,903.1 (16.6%), measured 2026-12-30. Lane "
        "REVIEW-law-of-2017-from-returns works the law out on tax returns: the "
        "row scores CBO's own FY2025-2034 window on CBO's projection of February "
        "2024, and its first year costs nothing because the provisions last "
        "through 2025. The app scores FY2026-2035 on the projection of January "
        "2025, which drops that year and adds a full one.",
    ),
    "tcja-rates-only": (
        "runner_shape",
        "app 2,328.7 vs row 1,971.0 (18.1%), measured 2026-12-30: the same "
        "difference in years and projection as tcja-full-extension.",
    ),
    "estate-extend-tcja": (
        "runner_shape",
        "app 158.3 vs row 129.7 (22.1%), measured 2026-12-28: the same "
        "difference in years and projection as tcja-full-extension.",
    ),
    "working-americans-tax-cut": (
        "runner_shape",
        "app 1,522.8 vs row 1,578.5 (3.5%), measured 2027-01-01: the row counts ten "
        "calendar years, 2026-2035, as Tax Foundation's estimate does. The page counts "
        "fiscal years, and 30% of the last year's tax cut arrives after them. See "
        "planning/lanes/REVIEW_income_tax_timing.md.",
    ),
    "millionaires-surtax-act": (
        "runner_shape",
        "app -935.6 vs row -926.0 (1.0%), measured 2026-12-30: the app scores the "
        "bill, which starts in 2027 and fixes its thresholds in dollars. The row "
        "runs the design the Budget Lab priced, which starts in 2026 with "
        "thresholds that rise with prices.",
    ),
    "working-americans-surtax": (
        "runner_shape",
        "app -922.0 vs row -912.0 (1.1%), measured 2026-12-30: calendar years for the "
        "row and fiscal years for the page, as for working-americans-tax-cut. The "
        "page also has the tax on gains that people sell the year before.",
    ),
    "keep-your-pay-act": (
        "runner_shape",
        "app 5,786.0 vs row 5,950.7 (2.8%), measured 2027-01-01: the same difference in "
        "years as working-americans-tax-cut.",
    ),
    "eitc-childless-expansion": (
        "runner_shape",
        "app 156.9 vs row 174.9 (10.3%), measured 2027-01-01: the row counts ten "
        "calendar years, 2027-2036, as Tax Foundation's estimate does. The page counts "
        "fiscal years, and nine tenths of a year's credit is paid the year after, "
        "when families file. See planning/lanes/REVIEW_income_tax_timing.md.",
    ),
    "carbon-tax-50": (
        "runner_shape",
        "app -1,689.5 vs row -1,763.2 (4.4%), measured 2027-01-01: the row counts ten "
        "calendar years, 2020-2029, with the emissions and energy prices projected in "
        "January 2020 and the Joint Committee's percentages of February 2020. The page "
        "counts fiscal years 2026-2035 with today's. See "
        "planning/lanes/REVIEW_carbon_tax_older_volumes.md.",
    ),
    "ev-credit-repeal": (
        "runner_shape",
        "app -166.3 vs row -182.0 (8.6%), measured 2027-01-02: the row counts "
        "FY2025-2034, as the Joint Committee's score does, and ends the credits from "
        "FY2026, when the 2025 law did. The page counts FY2026-2035, so it has one more of "
        "the years in which companies deduct less for vehicles bought with the credit.",
    ),
    "clean-energy-credits-halve": (
        "runner_shape",
        "app -119.4 vs row -124.4 (4.1%), measured 2027-01-02: the row counts the credits of "
        "the tax years 2027 to 2036, as Tax Foundation's guide does. The page counts fiscal "
        "2026 to 2035, and the first of those years saves nothing.",
    ),
    "stock-buyback-tax-4pct": (
        "runner_shape",
        "app 144.7 vs row 170.3 (15.1%), measured 2026-12-27: the app scores the "
        "bill from January 2027, so the tax first arrives in fiscal year 2028. The "
        "row runs the 2025 budget's proposal over FY2025-2034, which starts in 2024.",
    ),
    "ss-chained-cpi-cola": (
        "runner_shape",
        "the app starts the reform in December 2027 as OCACT does; the row starts "
        "it in January 2026, as CBO's option does (measured 2026-12-21, lane BL2).",
    ),
    "ss-cover-state-local": (
        "runner_shape",
        "the app covers workers hired from 2027 as OCACT does; the row starts in "
        "January 2025, as CBO's option does (measured 2026-12-21, lane BL2).",
    ),
    "tips-deduction-permanent": (
        "runner_shape",
        "app vs row differ only by the window: FY2026-2035 holds one more year "
        "of the extension, which starts in tax year 2029, than the row's "
        "FY2025-2034 (measured 2026-12-21, lane BL1).",
    ),
    "overtime-deduction-permanent": (
        "runner_shape",
        "app vs row differ only by the window: FY2026-2035 holds one more year "
        "of the extension, which starts in tax year 2029, than the row's "
        "FY2025-2034 (measured 2026-12-21, lane BL1).",
    ),
    "senior-deduction-permanent": (
        "runner_shape",
        "app vs row differ only by the window: FY2026-2035 holds one more year "
        "of the extension, which starts in tax year 2029, than the row's "
        "FY2025-2034 (measured 2026-12-21, lane BL1).",
    ),
    "car-loan-interest-deduction-permanent": (
        "runner_shape",
        "app vs row differ only by the window: FY2026-2035 holds one more year "
        "of the extension, which starts in tax year 2029, than the row's "
        "FY2025-2034 (measured 2026-12-21, lane BL1).",
    ),
    "amt-repeal-corporate": (
        "runner_shape",
        "app 217.0 vs row 226.6 (4.2%), measured 2026-12-28 when the row moved to "
        "its figure's own FY2022-2031. The app scores FY2026-2035. Both start from "
        "the same amount in the first year and let it grow with CBO's nominal GDP, "
        "which grew faster after 2022. The ten years add up to 12.52 times the "
        "first one from 2022 and to 11.99 times from 2026. All of it is the window; "
        "none of it is the policy build.",
    ),
    "irs-enforcement-ira": (
        "runner_shape",
        "app -133.4 vs row -107.5 (24.1%), measured 2026-12-24: the page scores "
        "FY2026-2035, when the staff are trained and their earlier work is still "
        "being collected. The row scores CBO's own FY2022-2031, with the IRS "
        "appropriations CBO projected in February 2024. See "
        "planning/lanes/REVIEW_irs_funding.md.",
    ),
    "drug-negotiation-expand": (
        "runner_shape",
        "app -76.5 vs row -60.8 (25.9%), measured 2026-12-26: the saving grows every "
        "year from 2029, and the page's FY2026-2035 holds one more of those years than "
        "the row's FY2025-2034. See planning/lanes/REVIEW_drug_pages_todays_law.md.",
    ),
    "drug-reference-pricing": (
        "runner_shape",
        "app -577.3 vs row -612.9 (5.8%), measured 2026-12-26: only the window differs. "
        "What negotiated prices already save grows every year and is taken off, so the "
        "later ten years save less. See planning/lanes/REVIEW_drug_pages_todays_law.md.",
    ),
    "insulin-cap-universal": (
        "runner_shape",
        "app +1.2 vs row +1.5 (20.5%), measured 2026-12-26: the page's cap starts in "
        "January 2028, as in the Senate's 2026 bill, and the row's in January 2023, as "
        "in the bill CBO scored. See planning/lanes/REVIEW_drug_pages_todays_law.md.",
    ),
    "tariffs-end-60-economies": (
        "runner_shape",
        "app +638.0 vs row +623.7 (2.3%), measured 2026-12-27: the page ends these "
        "tariffs in January 2026, like every page, and counts the fiscal years "
        "FY2026-2035. The row counts calendar years, as Tax Foundation's 2026 table "
        "does, from the day in July 2026 when the tariffs began. See "
        "planning/lanes/REVIEW_tariffs_in_force.md.",
    ),
    "tariffs-end-metals": (
        "runner_shape",
        "app +506.0 vs row +520.5 (2.8%), measured 2026-12-27: the row counts ten full "
        "calendar years, 2026-2035. The page's FY2026-2035 ends three months earlier "
        "and has nine months of its first year.",
    ),
    "tariffs-end-vehicles": (
        "runner_shape",
        "app +340.3 vs row +350.0 (2.8%), measured 2026-12-27: the same difference in "
        "years as tariffs-end-metals.",
    ),
    "tariff-all-imports-2pt": (
        "runner_shape",
        "app -444.1 vs row -457.1 (2.9%), measured 2026-12-27: the page starts the "
        "tariff in January 2026 and scores FY2026-2035. The row starts it in January "
        "2027 and scores FY2027-2036, as CBO's Option 63 does, so its imports are a "
        "year larger.",
    ),
    "tariff-reciprocal": (
        "runner_shape",
        "app -2,388.9 vs row -2,309.5 (3.4%), measured 2026-12-27: FY2026-2035 for the "
        "page and FY2025-2034 for the row, the years of the published estimates. "
        "Imports grow from one to the other.",
    ),
    "top-rate-39-6": (
        "baseline",
        "app -513.8 vs row -178.4: the preset scores 2.6 points above $400,000 "
        "against today's law, which keeps the top rate at 37%. The row scores "
        "Treasury's proposal against the law it was written under, where the top "
        "rate returned to 39.6% in 2026, so from then on the proposal only moved "
        "income between its own floors and the scheduled top bracket. The row also "
        "uses the four floors Treasury prints and FY2025-2034. Measured "
        "2026-12-30. Until 2026-12-22 the row was priced on a 2.6-point rise in "
        "every year, which is not what Treasury scored "
        "(planning/lanes/REVIEW_income_class_split.md, section 4).",
    ),
    "corporate-28pct": (
        "runner_shape",
        "app -899.6 vs row -959.2 (6.2%), measured 2026-12-23: the page scores "
        "FY2026-2035 and collects three quarters of its first year's tax. The "
        "row counts ten full years from 2027, as Tax Foundation's estimate "
        "does. See planning/lanes/REVIEW_corporate_receipts.md.",
    ),
    "corporate-15pct": (
        "runner_shape",
        "app +874.4 vs row +932.4 (6.2%), measured 2026-12-23: the same two "
        "differences as corporate-28pct. See "
        "planning/lanes/REVIEW_corporate_receipts.md.",
    ),
    "ss-donut-250k": (
        "runner_shape",
        "app -1,745.8 vs row -1,552.9 (12.4%), measured 2026-12-30: the row "
        "scores CBO Option 62's own FY2025-2034 window on February 2024's "
        "projection and the app scores FY2026-2035 on February 2026's. The "
        "window is -117.0 of it (a ramping path one year later) and the "
        "projection -75.9. Income tax rates on high wages are lower in today's "
        "law, so less is lost on them. See planning/lanes/REVIEW_pay_above_maximum.md.",
    ),
    "ss-cap-90pct": (
        "runner_shape",
        "app -1,024.0 vs row -955.8 (7.1%), measured 2026-12-30: the row scores "
        "CBO Option 62's own FY2025-2034 window on February 2024's projection "
        "and the app scores FY2026-2035 on February 2026's. See "
        "planning/lanes/REVIEW_pay_above_maximum.md.",
    ),
    "ss-cap-eliminate": (
        "runner_shape",
        "app -2,005.1 vs row -2,091.9 (4.1%), measured 2026-12-30: the row "
        "scores CBO Option 49's own FY2027-2036 window and the app scores "
        "FY2026-2035. Both read February 2026's taxable-maximum path, so all "
        "of it is one year of a growing path. See "
        "planning/lanes/REVIEW_pay_above_maximum.md.",
    ),
    "salt-cap-repeal": (
        "runner_shape",
        "app +1,085.9 vs row +1,243.1 (12.6%), measured 2026-12-30: the same repeal on "
        "the law in force, fiscal years 2026-2035 for the page and calendar years "
        "2027-2036 for the row, as in Tax Foundation's estimate. The cap is $40,400 in "
        "2026 and $10,000 from 2030, so the later window has one more year of the "
        "larger cost, and 40% of a year's loss reaches the page a year later. See "
        "planning/lanes/REVIEW_salt_method.md and REVIEW_income_tax_timing.md.",
    ),
    "salt-deduction-eliminate": (
        "runner_shape",
        "app -301.2 vs row -282.9 (6.5%), measured 2026-12-30: the same change on the "
        "law in force, fiscal years 2026-2035 for the page and calendar years 2027-2036 "
        "for the row, as in Tax Foundation's estimate. The page has tax year 2026, when "
        "the cap is $40,400 and the deduction costs more than twice what it does in "
        "2036. See planning/lanes/REVIEW_end_two_deductions.md.",
    ),
    "mortgage-deduction-eliminate": (
        "runner_shape",
        "app -301.3 vs row -316.2 (4.7%), measured 2026-12-30: the same change on the "
        "law in force, fiscal years 2026-2035 for the page and calendar years 2027-2036 "
        "for the row. 40% of the last year's money reaches the page after 2035. See "
        "planning/lanes/REVIEW_end_two_deductions.md.",
    ),
    "ctc-extension": (
        "runner_shape",
        "app +715.9 vs row +640.3 (11.8%), measured 2026-12-29: only the years "
        "differ. The page scores FY2026-2035. The row scores its figure's own "
        "FY2025-2034, and in FY2025 the old credit was still the law. See "
        "planning/lanes/REVIEW_comparison_years.md.",
    ),
    "amt-extend-tcja-relief": (
        "runner_shape",
        "app +776.2 vs row +669.1 (16.0%), measured 2026-12-28: only the years "
        "differ. The page scores FY2026-2035. The row scores its figure's own "
        "FY2025-2034, and in FY2025 the relief was still the law. See "
        "planning/lanes/REVIEW_comparison_years.md.",
    ),
    "ctc-expansion-2021": (
        "runner_shape",
        "app +614.6 vs row +558.6 (10.0%), measured 2027-01-01: the page scores "
        "FY2026-2035, pays the credit for 17-year-olds, as the 2021 law did, and "
        "keeps today's rules on Social Security numbers. The row counts calendar "
        "years 2027-2036 without 17-year-olds and pays families without such a "
        "number, as Tax Foundation's estimate does. See "
        "planning/lanes/REVIEW_who_can_claim.md.",
    ),
    "amt-repeal-individual": (
        "runner_shape",
        "app +67.4 vs row +74.6 (9.7%), measured 2026-12-27: only the years differ, "
        "FY2026-2035 for the page and calendar years 2027-2036 for the row. Little of "
        "the first year's tax arrives in its own fiscal year. See "
        "planning/lanes/REVIEW_todays_law.md and REVIEW_income_tax_timing.md.",
    ),
    "estate-repeal": (
        "runner_shape",
        "app +352.0 vs row +402.7 (12.6%), measured 2026-12-23: the page's first "
        "year has no loss, because the tax arrives a year after the death, and "
        "the row covers FY2027-2036. See planning/lanes/REVIEW_todays_law.md.",
    ),
    "estate-exemption-3-5m": (
        "baseline",
        "app -431.7 vs row -331.0 (30.4%), measured 2026-12-23: the page scores "
        "a $3.5M exemption and a flat 45% rate on today's law over FY2026-2035. "
        "The row scores the 2021 bill, whose rates go up to 65%, on the law of "
        "2021 over FY2022-2031, because that is what the Joint Committee on "
        "Taxation scored. That the page's figure is close to JCT's -429.6 is a "
        "coincidence. See planning/lanes/REVIEW_todays_law.md.",
    ),
    "cap-employer-health-exclusion": (
        "runner_shape",
        "app -604.3 vs row -756.6 (20.1%), measured 2027-01-02: the limit starts "
        "in 2030, so the page's FY2026-2035 holds six years of it and the row's "
        "FY2027-2036 seven, as CBO's estimate does. See "
        "planning/lanes/REVIEW_employer_health_cost.md.",
    ),
    "step-up-basis-eliminate": (
        "runner_shape",
        "app -320.1 vs row -340.6 (6.0%), measured 2026-12-27: only the window "
        "differs, FY2026-2035 for the page and FY2027-2036 for the row. See "
        "planning/lanes/REVIEW_typed_in_pages.md.",
    ),
    "niit-expand": (
        "runner_shape",
        "app -300.3 vs row -342.2 (12.2%), measured 2026-12-23: the change starts "
        "in 2027, so the page's FY2026-2035 has no revenue in its first year. The "
        "row covers CBO's FY2027-2036. See "
        "planning/lanes/REVIEW_typed_in_pages.md.",
    ),
    "gilti-reform": (
        "runner_shape",
        "app -292.0 vs row -298.7 (2.2%), measured 2026-12-23: only the window "
        "differs, FY2026-2035 for the page and FY2027-2036 for the row. See "
        "planning/lanes/REVIEW_foreign_income.md.",
    ),
    "fdii-repeal": (
        "runner_shape",
        "app -211.8 vs row -222.6 (4.9%), measured 2026-12-23: the page scores "
        "FY2026-2035 and collects three quarters of its first year. The row "
        "counts ten full years from 2027, as Tax Foundation's estimate does. See "
        "planning/lanes/REVIEW_foreign_income.md.",
    ),
}

#: Tolerance, in percent, for "the row scores the headline".
HEADLINE_ROW_TOLERANCE_PCT = 1.0

# ---------------------------------------------------------------------------
# Tiers
# ---------------------------------------------------------------------------
TIER_FITTED = "fitted"
TIER_RECONSTRUCTION = "reconstruction"
TIER_OUT_OF_SAMPLE = "out_of_sample"
TIER_NO_ROW = "no_row"

#: What a page calls each kind of check: the website's names (``web/lib/tiers.ts``).
TIER_LABELS: dict[str, str] = {
    TIER_FITTED: "Tuned to match",
    TIER_RECONSTRUCTION: "Real-policy check",
    TIER_OUT_OF_SAMPLE: "Option check",
    TIER_NO_ROW: "No published benchmark",
}

#: And a row that no average counts any more, because its figure was withdrawn.
WITHDRAWN_LABEL = "Withdrawn comparison"

#: A fitted row does not get the rating's green mark, because its gap is no test.
#: Every other tier keeps the rating's own icon, which says how wide the gap is.
_TIER_ICON = {TIER_FITTED: "🎯"}

_RATING_ICON = {
    "Excellent": "🟢",
    "Good": "🟢",
    "Acceptable": "🟡",
    "Poor": "🔴",
    "Error": "⚫",
}


def _label_for(preset_id: str) -> str | None:
    try:
        return label_for_preset_id(preset_id)
    except KeyError:  # pragma: no cover - an id with no catalog label
        return None


def _label_view(preset_ids: frozenset[str] | None) -> dict[str, str]:
    """Label-keyed view of the id map, restricted to ``preset_ids`` if given."""
    view: dict[str, str] = {}
    for preset_id, score_id in PRESET_ID_TO_SCORECARD_ID.items():
        if preset_ids is not None and preset_id not in preset_ids:
            continue
        label = _label_for(preset_id)
        if label is not None:
            view[label] = score_id
    return view


#: Label-keyed view of the **whole** badge map. Derived, so a preset renamed in
#: ``app_data`` (and, as ``tests/test_policy_catalog.py`` requires, in
#: ``preset_ids``) carries its badge across the rename for free.
BADGE_SCORECARD_ID_BY_LABEL: dict[str, str] = _label_view(None)

#: Legacy label-keyed view — the 24 members it has always had. See
#: :data:`LEGACY_CALIBRATED_PRESET_IDS` for why it is not widened here.
PRESET_TO_SCORECARD_ID: dict[str, str] = _label_view(LEGACY_CALIBRATED_PRESET_IDS)


@cache
def _scorecard_row(policy_id: str) -> dict | None:
    """The figures of one comparison, or ``None`` if the scorecard has no such row.

    The rows come from the scorecard's own cache, so the API endpoint and the
    badge never work out the same category twice, and repeat Streamlit reruns
    or API hits never trigger a re-validation.
    """
    from fiscal_model.validation.benchmark_sources import source_for
    from fiscal_model.validation.scorecard import row_for

    row = row_for(policy_id)
    if row is None:
        return None
    record = source_for(policy_id)
    return {
        "rating": row.rating,
        "abs_pct": row.abs_percent_difference,
        "signed_pct": row.percent_difference,
        "policy_name": row.policy_name,
        "official": row.official_10yr_billions,
        "model": row.model_10yr_billions,
        "scored_window": row.scored_window,
        "scored_baseline": row.scored_baseline,
        "source": row.official_source,
        "publisher": record.publisher if record is not None else "",
        "url": row.benchmark_url,
        "category": row.category,
        "provenance": row.provenance,
        "target_is_published": row.target_is_published,
        "target_retired": row.target_retired,
        "calibrated_to_target": row.calibrated_to_target,
        "declared_calibrated_to_target": row.declared_calibrated_to_target,
        "carried_from_published": row.carried_from_published,
        "range_low": row.published_range_low_billions,
        "range_high": row.published_range_high_billions,
        "within_range": row.within_published_range,
        "range_distance": row.distance_to_published_range_billions,
    }


def reset_scorecard_cache() -> None:
    """Clear the memoized rows. Mainly for tests."""
    cache_clear = getattr(_scorecard_row, "cache_clear", None)
    if cache_clear is not None:
        cache_clear()


def tier_for_entry(entry: dict) -> str:
    """Which of the three tiers a scorecard row sits in.

    The category test comes **first**: a ``Generic`` (Tier 1) row also carries
    ``calibrated_to_target=True`` by default, so asking the flag first would
    report the repository's only out-of-sample rows as fitted ones.
    """
    if str(entry.get("category", "")) == "Generic":
        return TIER_OUT_OF_SAMPLE
    return TIER_FITTED if entry.get("calibrated_to_target") else TIER_RECONSTRUCTION


def badge_tier(preset: str) -> str:
    """Tier for a preset label or id; :data:`TIER_NO_ROW` when it has no row."""
    badge = get_validation_badge(preset)
    return badge["tier"] if badge else TIER_NO_ROW


def is_calibrated_reference(preset: str) -> bool:
    """True when this preset's row is one the model was *fitted* to reproduce."""
    return badge_tier(preset) == TIER_FITTED


def _money(billions: float) -> str:
    """``-1347.0`` -> ``"-$1.35T"``; ``162.6`` -> ``"$163B"``; ``3.2`` -> ``"$3.2B"``.

    Whole billions are the right resolution for a $163B target and the wrong one
    for a **distance to a published range**, which is the one place this format
    is asked to print a small number: ``reciprocal_tariffs`` sits $3.2B outside
    its nearer bound, and rounding that to "$3B" — or a sub-$0.5B distance to
    "$0B", which reads as *inside* the range — states something the row does not.
    So one decimal below $10B, whole billions above it.
    """
    sign = "-" if billions < 0 else ""
    value = abs(float(billions))
    if value >= 1000.0:
        return f"{sign}${value / 1000.0:.2f}T"
    if value < 10.0:
        return f"{sign}${value:.1f}B"
    return f"{sign}${value:.0f}B"


def _source(entry: dict) -> str:
    """Who published the row's figure, and nothing about the document.

    The scorecard's source line is a citation, with a title, a table or a date
    in it. The source record behind the row gives the organization by itself.
    """
    if not entry["target_is_published"]:
        return "reference figure"
    name = str(entry.get("publisher") or entry.get("source") or "the published estimate")
    return re.split(r",| \(", name, maxsplit=1)[0].strip().replace(" / ", " and ")


def _range_clause(entry: dict) -> str:
    """"inside/outside the published range" — never a percentage."""
    low, high = entry.get("range_low"), entry.get("range_high")
    if low is None or high is None:
        return ""
    near, far = sorted((low, high), key=abs)
    lead = f" Published range {_money(near)} to {_money(far)}: the model's {_money(entry['model'])} is"
    if entry.get("within_range"):
        return (
            f"{lead} inside it, so the percentage is only its distance from one "
            "published figure."
        )
    distance = entry.get("range_distance")
    gap = f" by {_money(distance)}" if distance else ""
    return f"{lead} outside it{gap}."


def _provenance_clause(entry: dict) -> str:
    """Say so when nobody published the figure the row compares with."""
    if entry["target_is_published"]:
        return ""
    if str(entry.get("provenance", "")) == "model_estimate":
        return " The target itself is this model's own estimate, not a published score."
    return " That figure is not a published score of this policy."


#: A calibrated row this close to its figure reproduces it. A wider gap has some
#: other cause, most often an amount that was set to an older figure, and the
#: caption prints the gap.
_REPRODUCES_WITHIN_PCT = 1.0


def _label(entry: dict, tier: str) -> str:
    """What a page calls the check behind a row."""
    return WITHDRAWN_LABEL if entry.get("target_retired") else TIER_LABELS[tier]


def _caption(entry: dict, tier: str) -> str:
    """One short, tier-correct sentence. Never a "validated within X%" claim."""
    source = _source(entry)
    official = _money(entry["official"])
    label = _label(entry, tier)
    if entry.get("carried_from_published"):
        head = (
            f"Repeats published amounts, so matching {official} ({source}) is not a "
            "test of the calculator."
        )
    elif tier == TIER_FITTED and entry["abs_pct"] <= _REPRODUCES_WITHIN_PCT:
        head = (
            f"{label} {official} ({source}) — agreement is by "
            "construction, not an independent test."
        )
    else:
        # The website shows the part after the dash (``checkedExtraNote`` in
        # ``web/lib/scoreparts.ts``), because its own line has the rest already.
        why = {
            TIER_FITTED: (
                "the amount was set from an existing figure for this policy, so the "
                "gap is not a test of the calculator."
            ),
            TIER_OUT_OF_SAMPLE: "recorded before the calculator was run on it.",
            TIER_RECONSTRUCTION: "no constant is fitted to this figure.",
        }[tier]
        head = (
            f"{label}, {entry['abs_pct']:.1f}% from {official} "
            f"({source}) — {why}"
        )
    return head + _provenance_clause(entry) + _range_clause(entry)


def get_validation_badge(preset_name: str) -> dict | None:
    """Validation info for a preset label **or** stable id; ``None`` if untracked.

    The dict carries the scorecard row's figures, the **tier** the row sits in
    (``tier``) and what a page calls it (``tier_label``), a ready-made
    ``caption`` for a markdown sink, and the published range when the target is
    one. ``rating`` is the scorecard's own word for the gap. No page prints it.
    """
    score_id = BADGE_SCORECARD_ID_BY_LABEL.get(preset_name)
    if score_id is None:
        preset_id = preset_id_for_token(preset_name)
        if preset_id is not None:
            score_id = PRESET_ID_TO_SCORECARD_ID.get(preset_id)
    if score_id is None:
        return None
    try:
        entry = _scorecard_row(score_id)
    except Exception:
        return None
    if entry is None:
        return None
    tier = tier_for_entry(entry)
    icon = _TIER_ICON.get(tier) or _RATING_ICON.get(entry["rating"], "⚪")
    if tier != TIER_FITTED and entry.get("within_range"):
        # The rating is computed against an in-range anchor, so it can read
        # "Poor" for a model the publisher's own range contains.
        icon = "🟢"
    return {
        **entry,
        "policy_id": score_id,
        "tier": tier,
        "tier_label": _label(entry, tier),
        "caption": _caption(entry, tier),
        "icon": icon,
    }


# ---------------------------------------------------------------------------
# The illustrative caption (H12)
# ---------------------------------------------------------------------------
#: Figure-free line for a demoted preset, for a surface that must not work out a
#: comparison to render one row.
#:
#: Build's checklist lists proposals from most categories of comparisons, and some
#: categories take several seconds. A live figure on every illustrative checkbox
#: would put that time on Build's first paint, the same defect ``planning/memos/
#: COLD_START.md`` found in the page footer and PR #135 removed. So Build names
#: the tier and says where the figure is; Explore, which already calls
#: ``get_validation_badge`` for its badge caption, prints the figure itself.
ILLUSTRATIVE_ROW_NOTE_NO_FIGURE = (
    "↳ Illustrative. Read the figure as a rough sketch. What it was compared "
    "with is on its Explore page."
)


def illustrative_note(preset: str) -> str:
    """One line for a demoted preset, naming the tier its row sits in.

    Deliberately **figure-free**, and it never works out a comparison —
    including the "has this preset a row at all" test, which asks
    :data:`PRESET_ID_TO_SCORECARD_ID` rather than calling
    :func:`get_validation_badge`. See
    :data:`ILLUSTRATIVE_ROW_NOTE_NO_FIGURE` for the reason.

    A preset with no scorecard row of any tier gets a line saying so, because a
    silent absence reads like agreement. That is the branch Explore takes: it
    prints this line exactly where a badge caption would have gone, so the
    figure comes from the badge wherever there is one and from here where there
    is not.
    """
    preset_id = preset_id_for_token(preset) or preset
    if preset_id not in PRESET_ID_TO_SCORECARD_ID:
        from fiscal_model.app_data import ILLUSTRATIVE_NO_ROW_NOTE

        return f"↳ Illustrative. {ILLUSTRATIVE_NO_ROW_NOTE}"
    return ILLUSTRATIVE_ROW_NOTE_NO_FIGURE


def presets_without_a_row() -> tuple[str, ...]:
    """Catalog preset ids with no scorecard row of any tier.

    These are the presets whose label may not carry a dollar figure: the app
    prints a model number for them and nothing checks it.
    """
    return tuple(
        preset_id
        for preset_id in CATALOG_PRESET_IDS
        if preset_id not in PRESET_ID_TO_SCORECARD_ID
    )


def is_published_figure(preset_id: str, score: float | None) -> bool:
    """Whether ``score`` (a preset's or Build row's figure) is a published estimate.

    False when there is no figure, and when the source behind the preset's
    scorecard row does not print it. A figure with no scorecard row is a Build
    list price that names its own page. Reads the source records, so it never
    materializes the scorecard.
    """
    if score is None:
        return False
    row_id = PRESET_ID_TO_SCORECARD_ID.get(preset_id)
    if row_id is None:
        return True
    from fiscal_model.validation.benchmark_sources import source_for
    from fiscal_model.validation.published_figures import target_is_published

    source = source_for(row_id)
    return source is not None and target_is_published(row_id, score, source.provenance)


def published_range_for(preset_id: str) -> tuple[float, float] | None:
    """Both ends of the published figure, where its source prints a range and no single one.

    The preset's comparison figure is then one end of it, so a surface shows the
    range instead. Reads the source records, like :func:`is_published_figure`.
    """
    from fiscal_model.validation.benchmark_sources import source_for

    row_id = PRESET_ID_TO_SCORECARD_ID.get(preset_id)
    source = source_for(row_id) if row_id else None
    return source.published_range if source else None


__all__ = [
    "BADGE_SCORECARD_ID_BY_LABEL",
    "HEADLINE_ROW_DIVERGENCE",
    "HEADLINE_ROW_TOLERANCE_PCT",
    "ILLUSTRATIVE_ROW_NOTE_NO_FIGURE",
    "LEGACY_CALIBRATED_PRESET_IDS",
    "PRESET_ID_TO_SCORECARD_ID",
    "PRESET_TO_SCORECARD_ID",
    "TIER_FITTED",
    "TIER_LABELS",
    "TIER_NO_ROW",
    "TIER_OUT_OF_SAMPLE",
    "TIER_RECONSTRUCTION",
    "badge_tier",
    "get_validation_badge",
    "illustrative_note",
    "is_calibrated_reference",
    "is_published_figure",
    "presets_without_a_row",
    "reset_scorecard_cache",
    "tier_for_entry",
]
