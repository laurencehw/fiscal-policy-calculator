"""What CBO and others published for extending the 2017 law, and the rows beside it.

The calculator repeated these amounts until December 2026
(``planning/lanes/REVIEW_tcja_extension_scope.md``). It works the law out on tax returns now
(``planning/lanes/REVIEW_law_of_2017_from_returns.md``), and the tables are there to compare
with. These tests hold the tables to the totals they print, the comparisons to the scores that
the plan reports, and the short list of rows that still repeat an amount.
"""

from __future__ import annotations

import csv
from pathlib import Path
from types import SimpleNamespace

import pytest

import fiscal_model
from fiscal_model.tcja import ESTATE_PART, TCJA_PARTS
from fiscal_model.validation.bill_parts import LIST_PATH
from fiscal_model.validation.scorecard import (
    ERROR_WHEN_LAST_TESTED,
    cached_default_scorecard,
)

DATA_DIR = Path(fiscal_model.__file__).parent / "data_files" / "tcja"
PUBLISHED_YEARS = range(2025, 2035)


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


def test_the_service_lists_the_parts_that_the_calculator_has_and_a_little_less_than_cbo():
    """CBO's total covers $32 billion of smaller provisions that the Service leaves out."""
    rows = {r["part"]: r for r in _table("crs_r48286_table1.csv") if r["part"]}
    assert set(rows) == {part.key for part in TCJA_PARTS}
    service = sum(float(row["fy2025_2034"]) for row in rows.values())
    cbo = sum(float(_cbo_row(name)["fy2025_2034"]) for name in ("individual", "estate"))
    assert cbo - service == pytest.approx(31.6, abs=0.1)


def test_the_table_on_the_page_has_the_services_amounts():
    """``bill_parts.csv`` feeds the page, and ``tcja/`` holds the whole table."""
    with LIST_PATH.open(encoding="utf-8") as fh:
        shown = {
            row["part"]: float(row["billions"])
            for row in csv.DictReader(line for line in fh if not line.startswith("#"))
            if row["preset_id"] == "tcja-full-extension"
        }
    assert shown == {
        row["part"]: float(row["fy2025_2034"])
        for row in _table("crs_r48286_table1.csv")
        if row["part"]
    }


def _salt_row(baseline: str) -> dict[str, str]:
    (row,) = [r for r in _table("pwbm_salt_cap_2024.csv") if r["baseline"] == baseline]
    return row


def test_penn_whartons_yearly_amounts_add_to_its_printed_totals():
    """The later table prints 1,169 where its rounded years add up to 1,170."""
    for baseline, drift in (("expiring_law", 0.0), ("extended_law", 1.0)):
        row = _salt_row(baseline)
        years = sum(float(value) for key, value in row.items() if key.startswith("fy") and value)
        assert years == pytest.approx(float(row["printed_total"]), abs=drift), baseline


# --------------------------------------------------------------------------
# The comparison rows
# --------------------------------------------------------------------------

#: The score and the published figure. The first ten are in
#: ``planning/lanes/REVIEW_law_of_2017_from_returns.md``, and seven of them moved a little with the
#: household file in ``planning/lanes/REVIEW_children_on_returns.md`` and with the rules on Social
#: Security numbers in ``planning/lanes/REVIEW_who_can_claim.md``. The SALT cap's row has the first
#: score in ``planning/lanes/REVIEW_salt_method.md``, and the write-off's the one in
#: ``planning/lanes/REVIEW_congress_bonus_depreciation.md`` section 12. The SALT cap's money
#: has counted when it arrives since ``planning/lanes/REVIEW_income_tax_timing.md``. It was
#: -957.3 by tax year. The AMT's row was 626.4 while it priced the relief alone
#: (``planning/lanes/REVIEW_minimum_tax_inside_law.md``). The floor under gifts came with
#: ``planning/lanes/REVIEW_gift_rules.md``.
REPORTED_ROWS = {
    "tcja_full_extension": (2903.1, 3423.0),
    "tcja_no_salt_cap": (4736.9, 5100.0),
    "tcja_rates_only": (1971.0, 2158.7),
    "extend_tcja_exemption": (129.7, 167.0),
    "pl119_21_rate_extension": (2125.0, 2193.4),
    "pl119_21_standard_deduction": (1202.1, 1424.7),
    "pl119_21_personal_exemption_termination": (-1752.7, -1807.1),
    "pl119_21_child_tax_credit": (814.2, 816.8),
    "pl119_21_qbi_199a": (733.8, 736.5),
    "pl119_21_estate_gift_exemption": (146.2, 211.7),
    "pl119_21_amt_exemption": (1393.0, 1362.8),
    "pl119_21_salt_cap_40k": (-911.7, -946.2),
    "pl119_21_full_expensing": (487.3, 362.65),
    "pl119_21_gift_floor": (-62.4, -63.1),
}


@pytest.fixture(scope="module")
def rows() -> dict:
    return {entry.policy_id: entry for entry in cached_default_scorecard().entries}


@pytest.mark.parametrize("policy_id", REPORTED_ROWS)
def test_each_row_is_where_the_plan_reports_it_and_is_a_test(rows: dict, policy_id: str):
    model, published = REPORTED_ROWS[policy_id]
    entry = rows[policy_id]
    assert entry.model_10yr_billions == pytest.approx(model, abs=0.1)
    assert entry.official_10yr_billions == pytest.approx(published, abs=0.1)
    assert not entry.carried_from_published and not entry.calibrated_to_target


def test_two_rows_repeat_published_amounts(rows: dict):
    carried = {policy_id for policy_id, entry in rows.items() if entry.carried_from_published}
    assert carried == {"expand_niit", "extend_enhanced_ptc"}


#: Rows whose amount was set by hand to reach a figure for the policy and that
#: were reported as tests until lane REVIEW-older-figures.
SET_BY_HAND_AND_ONCE_REPORTED_AS_TESTS = {
    "biden_full_international",
    "biden_gilti_reform",
    "extend_enhanced_ptc",
}


def test_every_row_that_stopped_being_a_test_keeps_its_last_gap_on_record(rows: dict):
    """The real-policy average is also printed with these rows put back.

    Seven rows of the 2017 and 2025 laws left this list in December 2026, when their amounts
    began to come from tax returns and they became tests again. The limit on gifts to
    charity and the end of the clean-energy credits did in January 2027. Of the two rows that
    repeat published amounts, one had been tuned before, so it never was a test. The
    larger premium credits were one until December and keep the gap they had.
    """
    assert set(ERROR_WHEN_LAST_TESTED) == SET_BY_HAND_AND_ONCE_REPORTED_AS_TESTS
    for policy_id, gap in ERROR_WHEN_LAST_TESTED.items():
        assert gap > 0 and rows[policy_id].calibrated_to_target, policy_id
    # Two amounts have not moved since, so neither have their gaps.
    for policy_id in SET_BY_HAND_AND_ONCE_REPORTED_AS_TESTS - {"extend_enhanced_ptc"}:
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
        issue(documented_carried_policy_ids=["expand_niit"])
    )
    # A constant that was chosen to reproduce its target and no longer does is
    # still a regression, with or without a carried row beside it.
    assert not _is_documented_benchmark_warning(
        issue(
            documented_carried_policy_ids=["expand_niit"],
            documented_calibrated_policy_ids=["biden_ctc_2021"],
        )
    )
