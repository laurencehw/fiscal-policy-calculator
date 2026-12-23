"""The 2017-law extension repeats published amounts, and nothing else.

``planning/lanes/REVIEW_tcja_extension_scope.md`` fixed the method and its
predictions before the module was rewritten. These tests hold both: the parts add
up to CBO's path, the printed totals come back, the three proposals and eleven
comparison rows score what the lane predicted, and the rows that stopped being
tests are counted as such.
"""

from __future__ import annotations

import csv
from types import SimpleNamespace

import pytest

from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.tax_expenditures import create_repeal_salt_cap
from fiscal_model.tax_expenditures_core import SaltCapBaseline
from fiscal_model.tcja import (
    DATA_DIR,
    ESTATE_PART,
    REMAINDER_PART,
    SALT_CAP_LIFTED,
    TCJA_PARTS,
    create_tcja_extension,
    create_tcja_repeal_salt_cap,
    part_cost,
    salt_cap_lift_cost,
)
from fiscal_model.validation.scorecard import (
    ERROR_WHEN_LAST_TESTED,
    cached_default_scorecard,
)

PUBLISHED_YEARS = range(2025, 2035)
APP_YEARS = range(2026, 2036)


def _table(name: str) -> list[dict[str, str]]:
    with (DATA_DIR / name).open(encoding="utf-8") as fh:
        return list(csv.DictReader(line for line in fh if not line.startswith("#")))


def _amount(cell: str) -> float:
    """CBO prints ``*`` for an amount between zero and $500 million."""
    return 0.25 if cell == "*" else float(cell)


def _cbo_row(provision: str, measure: str = "primary_deficit") -> dict[str, str]:
    (row,) = [
        r
        for r in _table("cbo_60114_table2.csv")
        if r["provision"] == provision and r["measure"] == measure
    ]
    return row


def _rates_only():
    return create_tcja_extension(
        extend_all=False,
        extend_rate_cuts=True,
        extend_standard_deduction=False,
        keep_exemption_elimination=False,
        extend_passthrough=False,
        extend_ctc=False,
        extend_estate=False,
        extend_amt=False,
        keep_salt_cap=False,
    )


# --------------------------------------------------------------------------
# The transcribed tables
# --------------------------------------------------------------------------


def test_cbos_yearly_amounts_add_to_its_printed_subtotals():
    """Each yearly amount is rounded to a billion, so ten can drift by five."""
    for row in _table("cbo_60114_table2.csv"):
        first = sum(_amount(row[f"fy{year}"]) for year in range(2025, 2030))
        full = sum(_amount(row[f"fy{year}"]) for year in PUBLISHED_YEARS)
        name = (row["provision"], row["measure"])
        assert first == pytest.approx(float(row["fy2025_2029"]), abs=2.5), name
        assert full == pytest.approx(float(row["fy2025_2034"]), abs=5.0), name


def test_the_usual_headline_is_four_things_and_the_calculator_covers_two():
    rows = _table("cbo_60114_table2.csv")

    def total(**match: str) -> float:
        return sum(
            float(row["fy2025_2034"])
            for row in rows
            if all(row[key] == value for key, value in match.items())
        )

    assert total() == 4578.0
    assert total(in_calculator="true") == 3423.0
    assert total(measure="net_interest") == 605.0
    assert total(measure="primary_deficit", in_calculator="false") == 550.0


def test_crs_and_cbo_print_the_same_estate_total():
    (row,) = [r for r in _table("crs_r48286_table1.csv") if r["part"] == ESTATE_PART]
    assert float(row["fy2025_2034"]) == pytest.approx(
        float(_cbo_row("estate")["fy2025_2034"]), abs=0.5
    )


# --------------------------------------------------------------------------
# From two printed totals to a yearly path
# --------------------------------------------------------------------------


@pytest.mark.parametrize("year", PUBLISHED_YEARS)
def test_the_parts_add_to_cbos_printed_path_every_year(year: int):
    printed = float(_cbo_row("individual")[f"fy{year}"]) + float(_cbo_row("estate")[f"fy{year}"])
    assert sum(part_cost(part.key, year) for part in TCJA_PARTS) == pytest.approx(printed)


@pytest.mark.parametrize(
    "row",
    [r for r in _table("crs_r48286_table1.csv") if r["part"] and r["part"] != ESTATE_PART],
    ids=lambda row: row["part"],
)
def test_both_printed_totals_come_back_for_every_part(row: dict[str, str]):
    first = sum(part_cost(row["part"], year) for year in range(2025, 2030))
    full = sum(part_cost(row["part"], year) for year in PUBLISHED_YEARS)
    assert first == pytest.approx(float(row["fy2025_2029"]))
    assert full == pytest.approx(float(row["fy2025_2034"]))


def test_every_part_crs_lists_has_a_switch_and_the_remainder_is_small():
    listed = {r["part"] for r in _table("crs_r48286_table1.csv") if r["part"]}
    assert {part.key for part in TCJA_PARTS} == listed | {REMAINDER_PART}
    remainder = sum(part_cost(REMAINDER_PART, year) for year in PUBLISHED_YEARS)
    assert remainder == pytest.approx(32.5, abs=0.1)


def test_after_the_table_ends_a_path_keeps_its_recent_growth():
    for part in ("rate_cuts", "standard_deduction", "amt_relief", ESTATE_PART):
        source = "estate" if part == ESTATE_PART else "individual"
        row = _cbo_row(source)
        growth = (float(row["fy2034"]) / float(row["fy2031"])) ** (1 / 3)
        assert part_cost(part, 2035) == pytest.approx(part_cost(part, 2034) * growth), part
    assert part_cost("rate_cuts", 2024) == 0.0


def test_lifting_the_salt_cap_costs_what_the_calculators_own_repeal_scores():
    repeal = create_repeal_salt_cap(start_year=2026, salt_baseline=SaltCapBaseline.PERMANENT_10K)
    result = FiscalPolicyScorer(start_year=2026, use_real_data=False).score_policy(
        repeal, dynamic=False
    )
    for year, scored in zip(result.years, result.final_deficit_effect, strict=True):
        assert salt_cap_lift_cost(int(year)) == pytest.approx(float(scored)), int(year)
    assert salt_cap_lift_cost(2025) == 0.0


# --------------------------------------------------------------------------
# The three proposals
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("build", "predicted"),
    [
        (create_tcja_extension, 3893.4),
        (create_tcja_repeal_salt_cap, 5049.0),
        (_rates_only, 2453.6),
    ],
    ids=["full extension", "without the SALT cap", "rate cuts only"],
)
def test_the_proposals_score_what_the_lane_predicted(build, predicted: float):
    policy = build()
    result = FiscalPolicyScorer(start_year=2026).score_policy(policy, dynamic=False)
    assert result.total_10_year_cost == pytest.approx(predicted, abs=0.1)
    # Year by year the score is the published amount, with no growth factor and
    # no behavioral offset on top.
    for year, scored in zip(result.years, result.final_deficit_effect, strict=True):
        assert float(scored) == pytest.approx(policy.fiscal_year_cost(int(year)))
    assert float(sum(abs(x) for x in result.behavioral_offset)) == 0.0
    # The parts shown beside a score add up to it.
    parts = policy.get_component_breakdown()
    assert sum(part["ten_year_cost"] for part in parts.values()) == pytest.approx(
        result.total_10_year_cost
    )


def test_the_first_year_holds_nine_months_of_withholding():
    policy = create_tcja_extension()
    assert policy.fiscal_year_cost(2026) == pytest.approx(150.0)
    assert policy.fiscal_year_cost(2027) == pytest.approx(383.0)
    assert list(policy.get_component_breakdown()) == [part.key for part in TCJA_PARTS]


def test_a_partial_extension_switches_whole_published_rows():
    without_limits = create_tcja_extension(extend_all=False, keep_salt_cap=False)
    keys = set(without_limits.get_component_breakdown())
    assert "itemized_limits" not in keys
    # With the limits gone the cap is gone too, so nothing more is added for it.
    assert SALT_CAP_LIFTED not in keys and not without_limits.lifts_salt_cap
    assert REMAINDER_PART not in keys

    no_cap = create_tcja_repeal_salt_cap()
    breakdown = no_cap.get_component_breakdown()
    assert "itemized_limits" in breakdown and SALT_CAP_LIFTED in breakdown
    assert breakdown["itemized_limits"]["is_offset"]
    assert not breakdown[SALT_CAP_LIFTED]["is_offset"]


# --------------------------------------------------------------------------
# The comparison rows
# --------------------------------------------------------------------------

#: ``planning/lanes/REVIEW_tcja_extension_scope.md`` section 4.3: the score, the
#: published figure and whether the row still tests the calculator.
PREDICTED_ROWS = {
    "tcja_full_extension": (3416.0, 3423.0, False),
    "tcja_no_salt_cap": (5049.0, 5100.0, False),
    "tcja_rates_only": (2154.7, 2158.7, False),
    "pl119_21_rate_extension": (2154.7, 2193.4, False),
    "pl119_21_standard_deduction": (1248.7, 1424.7, False),
    "pl119_21_personal_exemption_termination": (-1714.2, -1807.1, False),
    "pl119_21_child_tax_credit": (733.8, 816.8, False),
    "pl119_21_qbi_199a": (682.9, 736.5, False),
    "pl119_21_estate_gift_exemption": (165.0, 211.7, False),
    "pl119_21_amt_exemption": (695.0, 1362.8, True),
    "pl119_21_salt_cap_40k": (-645.6, -946.2, True),
}


@pytest.fixture(scope="module")
def rows() -> dict:
    return {entry.policy_id: entry for entry in cached_default_scorecard().entries}


@pytest.mark.parametrize("policy_id", PREDICTED_ROWS)
def test_each_row_is_where_the_lane_said_it_would_be(rows: dict, policy_id: str):
    model, published, still_a_test = PREDICTED_ROWS[policy_id]
    entry = rows[policy_id]
    assert entry.model_10yr_billions == pytest.approx(model, abs=1.0)
    assert entry.official_10yr_billions == pytest.approx(published, abs=0.1)
    assert entry.carried_from_published is not still_a_test
    # A repeated amount reports with the tuned rows, never with the tests.
    assert entry.calibrated_to_target is not still_a_test


#: Rows outside the 2017 tax law whose module repeats a published estimate.
OTHER_REPEATED_ROWS = {"expand_niit"}


def test_the_flag_is_on_exactly_the_rows_that_repeat_a_published_amount(rows: dict):
    carried = {policy_id for policy_id, entry in rows.items() if entry.carried_from_published}
    the_2017_law = {key for key, (_, _, still) in PREDICTED_ROWS.items() if not still}
    assert carried == the_2017_law | OTHER_REPEATED_ROWS


def test_every_row_that_stopped_being_a_test_keeps_its_last_gap_on_record(rows: dict):
    """The real-policy average is also printed with these rows put back."""
    carried = {policy_id for policy_id, entry in rows.items() if entry.carried_from_published}
    # The two whole-law rows and the NIIT row had been tuned, so they never were tests.
    never_tests = {"tcja_full_extension", "tcja_no_salt_cap"} | OTHER_REPEATED_ROWS
    assert set(ERROR_WHEN_LAST_TESTED) == carried - never_tests
    assert all(gap > 0 for gap in ERROR_WHEN_LAST_TESTED.values())


def test_a_wide_gap_on_a_repeated_amount_is_listed_and_does_not_block_a_release():
    """No parameter of the calculator can drift there: both sides are documents."""
    from fiscal_model.readiness import _is_documented_benchmark_warning

    def issue(**details):
        return SimpleNamespace(
            severity="warn", name="revenue_scorecard", details=details, message=""
        )

    assert _is_documented_benchmark_warning(
        issue(documented_carried_policy_ids=["pl119_21_estate_gift_exemption"])
    )
    # A constant that was chosen to reproduce its target and no longer does is
    # still a regression, with or without a carried row beside it.
    assert not _is_documented_benchmark_warning(
        issue(
            documented_carried_policy_ids=["pl119_21_estate_gift_exemption"],
            documented_calibrated_policy_ids=["biden_ctc_2021"],
        )
    )
