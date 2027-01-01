"""
Which rows are tuned, and what the check beside a page may run.

Two rules from ``planning/lanes/REVIEW_older_figures.md``:

1. A row belongs to the tuned tier whenever the calculator's amount, or most of
   it, was typed in or hand-set to reach an existing figure for the policy, the
   one it is compared with today or one that figure replaced.
2. The check beside a page scores the page's own proposal. Until that lane the
   SALT-cap page showed a check 1.1% from its published figure that came from a
   typed-in amount the page itself never used.
"""

from __future__ import annotations

import dataclasses

import pytest

import api
from fiscal_model.preset_ids import label_for_preset_id
from fiscal_model.tariff_model import TariffChange
from fiscal_model.ui.preset_validation import PRESET_ID_TO_SCORECARD_ID
from fiscal_model.validation import cached_default_scorecard, scenarios

#: Every row that builds its policy from a module's own factory.
ROWS: dict[str, dict] = {
    row_id: scenario
    for name in dir(scenarios)
    if "VALIDATION_SCENARIOS" in name and isinstance(getattr(scenarios, name), dict)
    for row_id, scenario in getattr(scenarios, name).items()
    if "policy_factory" in scenario
}

#: Rows whose amount was set by hand somewhere other than the policy's typed-in
#: annual, and where.
HAND_SET_ELSEWHERE = {
    # The credits' ten-year cost, typed into the climate module.
    "repeal_ira_credits",
    # The foreign-profits base and its tax-credit offset, adjusted by hand in March
    # 2026 until the score came within 1% of $280B. About two thirds of the
    # international package is the same provision.
    "biden_gilti_reform",
    "biden_full_international",
}

#: Rows that repeat amounts an agency published for the policy.
REPEATS_PUBLISHED_AMOUNTS = {"expand_niit"}

#: What may differ between a page's policy and its row's without a word: the ten
#: years that are scored and the projections behind them, which are CBO's editions and,
#: for a carbon tax, the set of emissions and energy prices.
YEARS_AND_EDITION = {
    "calendar_years",
    "cap_schedule_vintage",
    "edition",
    "energy",
    "first_year_share",
    "ocact_years_early",
    "salt_incomes",
    "same_fiscal_year_share",
    "start_year",
}

#: Pages whose row scores a slightly different design, because that is the one
#: with a published score. The page says so in its limitations.
DESIGN_DIFFERS = {
    # The published score leaves out 17-year-olds.
    "ctc-expansion-2021": {"expand_qualifying_age"},
    # The published score is of the 2021 bill, which has four rates.
    "estate-exemption-3-5m": {
        "new_exemption",
        "new_rate",
        "rate_schedule",
        "starting_law",
    },
    # The published score is of a 2022 bill whose cap would have started in 2023.
    # The page follows the 2026 bill, which starts in 2028.
    "insulin-cap-universal": {"insulin_cap_first_year"},
    # The Budget Lab's surtax starts in 2026 and its thresholds rise with prices.
    # The bill starts in 2027 and keeps them where they are.
    "millionaires-surtax-act": {"first_tax_year", "threshold_indexation"},
    # The Joint Committee scored the 2025 budget, whose higher rate starts in 2024.
    # The bill would start it in 2027.
    "stock-buyback-tax-4pct": {"first_year"},
    # CBO's option rises with prices on top of its 5% a year and reaches some other gases.
    "carbon-tax-25": {"rises_with_prices", "taxes_other_gases"},
}


def _row_policy(row_id: str):
    scenario = ROWS[row_id]
    policy = scenario["policy_factory"](**scenario.get("kwargs", {}))
    if "mode" in scenario:
        policy.mode = scenario["mode"]
    return policy


@pytest.mark.parametrize("row_id", sorted(ROWS))
def test_a_row_is_declared_tuned_exactly_when_its_amount_was_set_by_hand(row_id):
    typed_in = getattr(_row_policy(row_id), "annual_revenue_change_billions", None)
    set_by_hand = typed_in is not None or row_id in HAND_SET_ELSEWHERE
    declared = ROWS[row_id].get("calibrated_to_target", True)
    assert declared is (set_by_hand or row_id in REPEATS_PUBLISHED_AMOUNTS), (
        f"{row_id}: declared tuned is {declared}, typed-in annual is {typed_in}"
    )


def test_the_report_groups_the_rows_as_they_are_declared():
    """No later step may turn a tuned row back into a test."""
    entries = {e.policy_id: e for e in cached_default_scorecard().entries}
    for row_id, scenario in ROWS.items():
        entry = entries[row_id]
        if entry.target_retired:
            assert not entry.calibrated_to_target
            continue
        assert entry.calibrated_to_target is scenario.get("calibrated_to_target", True), row_id


def _stated(policy, name):
    value = getattr(policy, name)
    if isinstance(value, TariffChange):
        # A row counts 2026 from the day each tariff began, as its published score does.
        return dataclasses.replace(value, from_real_start=False)
    return value


@pytest.mark.parametrize(
    "preset_id",
    sorted(p for p, row_id in PRESET_ID_TO_SCORECARD_ID.items() if row_id in ROWS),
)
def test_the_check_beside_a_page_scores_the_pages_proposal(preset_id):
    page, _ = api._build_preset_policy(label_for_preset_id(preset_id))
    row = _row_policy(PRESET_ID_TO_SCORECARD_ID[preset_id])
    assert type(row) is type(page)
    differs = {
        field.name
        for field in dataclasses.fields(page)
        if field.name not in {"name", "description"} | YEARS_AND_EDITION
        and _stated(page, field.name) != _stated(row, field.name)
    }
    assert differs == DESIGN_DIFFERS.get(preset_id, set())
