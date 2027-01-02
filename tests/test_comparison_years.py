"""A page may say a comparison covers the published estimate's years only if it does.

Each scorecard row records the ten fiscal years its run covered, and a
proposal's page carries them beside the years of the published figure. Until
December 2026 the site said every comparison was made "on that score's own
terms", which was wrong wherever the published estimate is older than the ten
years the row runs on. Seventeen rows ran on other years until December 28, 2026,
and one does now (``planning/lanes/REVIEW_comparison_years.md``).
"""

from __future__ import annotations

import json
import re

import pytest

from api import _benchmark_window
from fiscal_model.assistant.knowledge_search import _preset_json_to_doc
from fiscal_model.preset_ids import label_for_preset_id
from fiscal_model.ui.preset_validation import PRESET_ID_TO_SCORECARD_ID
from fiscal_model.validation.benchmark_sources import source_for
from fiscal_model.validation.credibility import own_row_for
from fiscal_model.validation.scorecard import cached_default_scorecard

#: Rows still run on ten years other than the ones their published figure
#: covers. A row added to the scorecard should run on its target's own years. The last
#: one to leave was the $50 carbon tax, on January 1, 2027.
RUN_ON_OTHER_YEARS: set[str] = set()

#: Rows whose published table opens a year or more before anything happens, so that
#: the years differ and the amounts in them do not. Each has the reason beside it.
OTHER_YEARS_IN_NAME_ONLY = {
    "biden_estate_reform": (
        "The Joint Committee's table covers 2021 to 2031 and prints $0.2 billion for "
        "2021."
    ),
    "ssfa_wep_gpo_repeal_outlays": (
        "CBO's table begins in 2024 and has nothing in that year."
    ),
}

#: Rows whose document gives a ten-year figure without saying which ten years.
#: Every other published figure has to record its years. Five rows recorded none
#: until December 28, 2026, and two of them ran on other years than their figure.
YEARS_NOT_PRINTED = {"auto_tariff_25", "irs_money_restored", "steel_tariff_25"}


@pytest.fixture(scope="module")
def rows():
    return {entry.policy_id: entry for entry in cached_default_scorecard().entries}


def _years(window: str) -> list[str]:
    return re.findall(r"(?:19|20)\d{2}", window)[:2]


def test_every_row_records_the_ten_years_it_was_run_on(rows):
    for policy_id, entry in rows.items():
        match = re.fullmatch(r"[FC]Y(\d{4})-(\d{4})", entry.scored_window or "")
        assert match, f"{policy_id}: {entry.scored_window!r}"
        assert int(match[2]) - int(match[1]) == 9, policy_id


def test_a_row_moved_to_its_target_s_decade_records_that_decade(rows):
    assert rows["iija_2021_discretionary"].scored_window == "FY2022-2031"
    assert rows["corporate_28_current_law"].scored_window == "FY2027-2036"
    assert rows["biden_high_income_tax"].scored_window == "FY2025-2034"


def test_a_tariff_row_runs_on_calendar_years_where_its_published_score_does(rows):
    assert rows["tariffs_in_force"].scored_window == "CY2026-2035"
    # CBO counts fiscal years.
    assert rows["tariff_all_imports_2_points"].scored_window == "FY2027-2036"


def test_every_published_figure_records_its_years_or_says_that_none_are_printed(rows):
    """Two rows hid from the test below by recording no years at all."""
    without = {
        policy_id
        for policy_id, entry in rows.items()
        if entry.counts_as_published and not _benchmark_window(policy_id)
    }
    assert without == YEARS_NOT_PRINTED
    for policy_id in YEARS_NOT_PRINTED:
        assert "No ``window`` is recorded" in source_for(policy_id).note, policy_id


def test_the_rows_run_on_other_years_are_the_ones_listed(rows):
    """A figure that no document prints has no years to run on, and a withdrawn row
    keeps the years it had."""
    published = {
        policy_id: _benchmark_window(policy_id)
        for policy_id, entry in rows.items()
        if entry.counts_as_published
    }
    other = {
        policy_id
        for policy_id, window in published.items()
        if window and _years(window) != _years(rows[policy_id].scored_window)
    }
    assert other == RUN_ON_OTHER_YEARS | set(OTHER_YEARS_IN_NAME_ONLY)


#: The rows that moved to their figure's own years on December 28, 2026.
MOVED_TO_THEIR_OWN_YEARS = {
    "biden_corporate_28_fy2022": "FY2022-2031",
    "biden_ctc_2021": "FY2022-2031",
    "ctc_extension": "FY2025-2034",
    "eliminate_mortgage": "CY2027-2036",
    "extend_tcja_amt": "FY2025-2034",
    "fra_2023_discretionary_caps": "FY2024-2033",
    "illustrative_1pp_all": "FY2023-2032",
    "pwbm_39_no_stepup": "FY2022-2031",
    "pwbm_39_with_stepup": "FY2022-2031",
    "repeal_corporate_amt": "FY2022-2031",
    "universal_insulin_cap": "FY2022-2031",
}


def test_the_rows_that_moved_run_on_the_years_of_their_figure(rows):
    for policy_id, window in MOVED_TO_THEIR_OWN_YEARS.items():
        assert rows[policy_id].scored_window == window, policy_id
        assert _years(_benchmark_window(policy_id)) == _years(window), policy_id
    # Two of them needed another projection for those years, and say which. The second
    # said February 2024 until later that day, when it took the incomes of May 2022.
    assert rows["biden_corporate_28_fy2022"].scored_baseline == "February 2021"
    assert rows["illustrative_1pp_all"].scored_baseline == "May 2022"


def test_a_proposal_page_carries_both_sets_of_years(rows):
    for preset_id, policy_id in PRESET_ID_TO_SCORECARD_ID.items():
        own = own_row_for(label_for_preset_id(preset_id))
        if not rows[policy_id].target_is_published:
            assert own is None, preset_id
            continue
        assert own is not None, preset_id
        assert own.scored_window == rows[policy_id].scored_window, preset_id
    # The page on repealing the corporate minimum tax showed FY2025-2034 beside its
    # figure's FY2022-2031 until 2026-12-28.
    moved = own_row_for(label_for_preset_id("amt-repeal-corporate"))
    assert (moved.window or "").startswith("FY2022-2031")
    assert moved.scored_window == "FY2022-2031"
    # The $50 carbon tax was scored over FY2025-2034 until 2027-01-01.
    carbon = own_row_for(label_for_preset_id("carbon-tax-50"))
    assert (carbon.window or "").startswith("2020-2029")
    assert carbon.scored_window == "CY2020-2029"
    # The SALT page's comparison was on other years until 2026-12-24.
    same_years = own_row_for(label_for_preset_id("salt-cap-repeal"))
    assert (same_years.window or "").startswith("CY2027-2036")
    assert same_years.scored_window == "CY2027-2036"


def test_a_proposal_page_carries_how_the_published_policy_differs():
    """A page may call a comparison matched only if both figures cover the same policy."""
    differ = {}
    for preset_id, policy_id in PRESET_ID_TO_SCORECARD_ID.items():
        own = own_row_for(label_for_preset_id(preset_id))
        if own is None:
            continue
        assert own.scope_differs == (source_for(policy_id).scope_differs or None), preset_id
        if own.scope_differs:
            differ[preset_id] = own.scope_differs
    # A page added here has to say so wherever it shows its gap, which
    # web/lib/comparisonYears.test.ts checks on every exported page.
    assert set(differ) == {
        "amt-extend-tcja-relief",
        "carbon-tax-50",
        "estate-exemption-3-5m",
        "insulin-cap-universal",
        "ira-clean-energy-repeal",
        "clean-energy-credits-halve",
        "tcja-full-extension",
        "stock-buyback-tax-4pct",
        "tariffs-end-added-since-2025",
    }
    assert "do not cover the same tariffs" in differ["tariffs-end-added-since-2025"]


def test_the_assistant_says_how_the_published_policy_differs(tmp_path):
    path = tmp_path / "example.json"
    credibility = {
        "own_row_official_billions": 7.3,
        "own_row_tier_label": "Real-policy check",
        "own_row_abs_pct_error": 80.1,
        "own_row_window": "FY2023-2032",
        "own_row_scored_window": "FY2023-2032",
        "own_row_scope_differs": "The bill did more than cap what patients pay.",
    }
    conventional = {
        "policy_name": "Example",
        "ten_year_deficit_impact": 1.2,
        "budget_window": "FY2026-2035",
        "baseline_vintage": "February 2026",
        "credibility": credibility,
    }
    path.write_text(json.dumps({"id": "example", "conventional": conventional}), encoding="utf-8")
    assert "The bill did more than cap what patients pay." in _preset_json_to_doc(path, {}).body


@pytest.mark.parametrize(
    ("published", "run", "said"),
    [
        ("FY2025-2034, against an extended-TCJA baseline", "FY2026-2035", True),
        ("10 years from FY2022", "FY2025-2034", True),
        ("CY2027-2036", "FY2027-2036", False),
        ("FY2025-2034", None, False),
        (None, "FY2025-2034", False),
    ],
)
def test_the_assistant_names_the_run_s_years_only_where_they_differ(tmp_path, published, run, said):
    path = tmp_path / "example.json"
    credibility = {
        "own_row_official_billions": 1169.0,
        "own_row_tier_label": "Real-policy check",
        "own_row_abs_pct_error": 1.1,
        "own_row_window": published,
        "own_row_scored_window": run,
    }
    conventional = {
        "policy_name": "Example",
        "ten_year_deficit_impact": 740.3,
        "budget_window": "FY2026-2035",
        "baseline_vintage": "February 2026",
        "credibility": credibility,
    }
    path.write_text(json.dumps({"id": "example", "conventional": conventional}), encoding="utf-8")
    body = _preset_json_to_doc(path, {}).body
    assert ("That comparison ran the calculator on" in body) is said
    if said:
        assert f"on {run} rather than on the published figure's years" in body


def test_the_assistant_s_page_text_says_when_nobody_has_scored_the_policy(tmp_path):
    path = tmp_path / "example.json"
    closest = {
        "source": "CBO, December 2026",
        "url": "https://www.cbo.gov/budget-options/62988",
        "text": "A lower limit would raise $825.7B over FY2027-2036.",
    }
    conventional = {
        "policy_name": "Example",
        "ten_year_deficit_impact": -174.9,
        "budget_window": "FY2026-2035",
        "baseline_vintage": "February 2026",
        "credibility": {
            "own_row_official_billions": None,
            "no_score_reason": "I found no published score of this limit.",
            "closest_published": [closest],
        },
    }
    path.write_text(json.dumps({"id": "example", "conventional": conventional}), encoding="utf-8")
    index_meta = {"cbo_score": -200.0, "cbo_published": False, "cbo_source": "Reference figure, no published score"}
    lines = _preset_json_to_doc(path, index_meta).body.split("\n")
    assert "I found no published score of this limit." in lines
    assert (
        "Closest published figure, from CBO, December 2026: A lower limit would raise $825.7B "
        "over FY2027-2036. (https://www.cbo.gov/budget-options/62988)"
    ) in lines
    assert not any("benchmark" in line or "200" in line for line in lines)


def test_the_assistant_s_page_text_gives_a_published_range_as_a_range(tmp_path):
    path = tmp_path / "example.json"
    conventional = {
        "policy_name": "Example",
        "ten_year_deficit_impact": -103.7,
        "budget_window": "FY2026-2035",
        "baseline_vintage": "February 2026",
        "credibility": {
            "own_row_tier_label": "Real-policy check",
            "own_row_official_billions": -100.0,
            "own_row_abs_pct_error": 3.7,
            "own_row_range_billions": [-100.0, -200.0],
        },
    }
    path.write_text(json.dumps({"id": "example", "conventional": conventional}), encoding="utf-8")
    body = _preset_json_to_doc(path, {"cbo_source": "Example source"}).body
    assert (
        "Published range: -$100.0B to -$200.0B (Example source) "
        "[Real-policy check; compared with the smaller figure]."
    ) in body.split("\n")
    assert "% gap" not in body
