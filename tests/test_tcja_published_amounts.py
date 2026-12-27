"""The 2017-law extension repeats published amounts, and nothing else.

``planning/lanes/REVIEW_tcja_extension_scope.md`` fixed the method and its
predictions before the module was rewritten. These tests hold both: the parts add
up to CBO's path, the printed totals come back, the three proposals and eleven
comparison rows score what the lane predicted, and the rows that stopped being
tests are counted as such. The cost of dropping the SALT cap has been Penn
Wharton's since ``planning/lanes/REVIEW_older_figures.md``.
"""

from __future__ import annotations

import csv
from types import SimpleNamespace

import pytest

from fiscal_model.scoring import FiscalPolicyScorer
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


def _salt_row(baseline: str) -> dict[str, str]:
    (row,) = [r for r in _table("pwbm_salt_cap_2024.csv") if r["baseline"] == baseline]
    return row


def test_penn_whartons_yearly_amounts_add_to_its_printed_totals():
    """The later table prints 1,169 where its rounded years add up to 1,170."""
    for baseline, drift in (("expiring_law", 0.0), ("extended_law", 1.0)):
        row = _salt_row(baseline)
        years = sum(float(value) for key, value in row.items() if key.startswith("fy") and value)
        assert years == pytest.approx(float(row["printed_total"]), abs=drift), baseline


def test_lifting_the_salt_cap_costs_what_penn_wharton_published():
    published = _salt_row("extended_law")
    for year in range(2027, 2035):
        assert salt_cap_lift_cost(year) == float(published[f"fy{year}"]), year
    assert salt_cap_lift_cost(2025) == 0.0
    # Its repeal reaches 2025 incomes and this one starts with 2026's, so the first
    # year leaves out what the cap on 2025 incomes raises.
    assert salt_cap_lift_cost(2026) == 102.0 - float(_salt_row("expiring_law")["fy2026"]) == 51.0
    # After the table ends it grows as the module's other published paths do.
    assert salt_cap_lift_cost(2035) == pytest.approx(149.0 * (149.0 / 130.0) ** (1 / 3))


# --------------------------------------------------------------------------
# The three proposals
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("build", "predicted"),
    [
        (create_tcja_extension, 3893.4),
        (create_tcja_repeal_salt_cap, 5119.3),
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

#: The score, the published figure and whether the row still tests the calculator:
#: ``planning/lanes/REVIEW_tcja_extension_scope.md`` section 4.3, and for the row
#: without the SALT cap ``planning/lanes/REVIEW_older_figures.md`` section 3.4. The
#: SALT cap's row has the first score in ``planning/lanes/REVIEW_salt_method.md``, and
#: the write-off's the one in ``planning/lanes/REVIEW_congress_bonus_depreciation.md``
#: section 12. The AMT's and the SALT cap's money has counted when it arrives since
#: ``planning/lanes/REVIEW_income_tax_timing.md``. It was 695.0 and -957.3 by tax year.
PREDICTED_ROWS = {
    "tcja_full_extension": (3416.0, 3423.0, False),
    "tcja_no_salt_cap": (5119.3, 5100.0, False),
    "tcja_rates_only": (2154.7, 2158.7, False),
    "pl119_21_rate_extension": (2154.7, 2193.4, False),
    "pl119_21_standard_deduction": (1248.7, 1424.7, False),
    "pl119_21_personal_exemption_termination": (-1714.2, -1807.1, False),
    "pl119_21_child_tax_credit": (733.8, 816.8, False),
    "pl119_21_qbi_199a": (682.9, 736.5, False),
    "pl119_21_estate_gift_exemption": (165.0, 211.7, False),
    "pl119_21_amt_exemption": (626.4, 1362.8, True),
    "pl119_21_salt_cap_40k": (-895.2, -946.2, True),
    "pl119_21_full_expensing": (487.3, 362.65, True),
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


#: Rows whose amount was set by hand to reach a figure for the policy and that
#: were reported as tests until lane REVIEW-older-figures.
SET_BY_HAND_AND_ONCE_REPORTED_AS_TESTS = {
    "biden_full_international",
    "biden_gilti_reform",
    "cap_charitable",
    "carbon_tax_50",
    "extend_enhanced_ptc",
    "repeal_ira_credits",
}


def test_every_row_that_stopped_being_a_test_keeps_its_last_gap_on_record(rows: dict):
    """The real-policy average is also printed with these rows put back."""
    carried = {policy_id for policy_id, entry in rows.items() if entry.carried_from_published}
    # The two whole-law rows and the NIIT row had been tuned, so they never were tests.
    never_tests = {"tcja_full_extension", "tcja_no_salt_cap"} | OTHER_REPEATED_ROWS
    assert set(ERROR_WHEN_LAST_TESTED) == (
        (carried - never_tests) | SET_BY_HAND_AND_ONCE_REPORTED_AS_TESTS
    )
    for policy_id, gap in ERROR_WHEN_LAST_TESTED.items():
        assert gap > 0 and rows[policy_id].calibrated_to_target, policy_id
    # Their amounts did not move with the grouping, so neither did their gaps. The cap on
    # deductions for gifts has moved since, when its money began to count as it arrives.
    for policy_id in SET_BY_HAND_AND_ONCE_REPORTED_AS_TESTS - {"cap_charitable"}:
        assert rows[policy_id].abs_percent_difference == pytest.approx(
            ERROR_WHEN_LAST_TESTED[policy_id], abs=0.001
        ), policy_id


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
