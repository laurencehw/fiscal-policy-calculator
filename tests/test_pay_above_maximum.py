"""
How much pay is above the Social Security maximum, and how it is spread.

Plan: planning/lanes/REVIEW_pay_above_maximum.md. These are the checks its section 4 names.
"""

from __future__ import annotations

import itertools

import pytest

from fiscal_model import cbo_revenue_detail, payroll
from fiscal_model import projections_by_date as by_date
from fiscal_model.edition import EDITIONS
from fiscal_model.payroll import (
    CAP_90_PCT_COVERAGE_RATIO,
    SOCIAL_SECURITY_EARNINGS_CY2023_BILLIONS,
    arrival_between,
    covered_pay_above,
    earnings_above_maximum,
    social_security_earnings,
    ssa_wages_above,
    taxable_maximum,
)

YEARS = range(2024, 2038)


@pytest.mark.parametrize("projection", EDITIONS)
def test_the_parts_add_up(projection):
    """Everything above zero is all covered earnings, and CBO's share splits it."""
    below = by_date.share_below_maximum(projection)
    for year in YEARS:
        everything = social_security_earnings(year, projection)
        above = earnings_above_maximum(year, projection)
        maximum = taxable_maximum(year, projection)
        assert covered_pay_above(year, 0.0, projection) == pytest.approx(everything, rel=1e-12)
        assert covered_pay_above(year, maximum, projection) == pytest.approx(above, rel=1e-12)
        assert above == pytest.approx((1.0 - below[year]) * everything, rel=1e-12)
        # The two sides of the table meet at the maximum.
        just_below = covered_pay_above(year, maximum - 1.0, projection)
        assert just_below == pytest.approx(above, rel=1e-4)
        assert just_below > above


@pytest.mark.parametrize("projection", EDITIONS)
def test_the_table_only_spreads_the_pay_on_each_side(projection):
    """Two levels above the maximum keep the table's proportions, and so do two below it."""
    year = 2030
    growth = payroll.average_wage_growth(payroll.SSA_DISTRIBUTION_ANCHOR_YEAR, year, projection)

    def table(level: float) -> float:
        return ssa_wages_above(level / growth)

    def pay(level: float) -> float:
        return covered_pay_above(year, level, projection)

    assert pay(1_000_000) / pay(400_000) == pytest.approx(table(1_000_000) / table(400_000))
    assert (pay(50_000) - pay(100_000)) / (pay(20_000) - pay(50_000)) == pytest.approx(
        (table(50_000) - table(100_000)) / (table(20_000) - table(50_000))
    )


#: What the federal government pays as the employer of its own workers, by fiscal year, in
#: billions. CBO takes it out of receipts. US-CBO/cbo-data, ten_year_budget/2026-02,
#: ``proj_offset_social_security``.
FEDERAL_EMPLOYER_SHARE = dict(
    zip(
        range(2026, 2037),
        (25.196, 26.058, 26.885, 27.704, 28.532, 29.376, 30.243, 31.133, 32.049, 32.992, 33.962),
        strict=True,
    )
)


def test_cbos_own_receipts_come_back():
    """12.4% of the pay below the maximum, counted when it is paid, is what CBO projects."""
    projection = "cbo_feb_2026"
    printed = cbo_revenue_detail.series(projection, "rev_payroll_ss")

    def tax(year: int) -> float:
        below = social_security_earnings(year, projection) - earnings_above_maximum(
            year, projection
        )
        return 0.124 * below

    def on_time(year: int) -> float:
        return arrival_between(year, 0.0, taxable_maximum(year, projection), projection).share

    gaps = []
    for year, own_share in FEDERAL_EMPLOYER_SHARE.items():
        arrives = on_time(year) * tax(year) + (1.0 - on_time(year - 1)) * tax(year - 1)
        gaps.append(arrives / (printed[year] + own_share) - 1.0)
    assert all(0.0 < gap < 0.015 for gap in gaps)
    assert max(gaps) - min(gaps) < 0.005


@pytest.mark.parametrize("projection", EDITIONS)
def test_the_joint_committees_level_covers_ninety_percent_of_earnings(projection):
    """$305,100 for 2024. The level comes from the committee and the pay from CBO."""
    level = CAP_90_PCT_COVERAGE_RATIO * taxable_maximum(2024, projection)
    assert level == pytest.approx(305_100)
    covered = 1.0 - covered_pay_above(2024, level, projection) / social_security_earnings(
        2024, projection
    )
    assert covered == pytest.approx(0.90, abs=0.005)


@pytest.mark.parametrize("projection", EDITIONS)
def test_covered_earnings_are_cbos_wages_at_the_ratio_of_2023(projection):
    ratio = SOCIAL_SECURITY_EARNINGS_CY2023_BILLIONS / by_date.calendar_wages(projection)[2023]
    # Between 0.989 and 1.006 in every year from 2010 to 2024.
    assert 0.989 < ratio < 1.006
    wages = by_date.calendar_wages(projection)
    for year in (2023, 2026, 2030):
        assert social_security_earnings(year, projection) == pytest.approx(ratio * wages[year])


def test_a_growing_part_of_pay_is_above_the_maximum():
    """CBO expects high pay to grow faster than the rest. The table alone cannot say so."""
    shares = [
        earnings_above_maximum(year, "cbo_feb_2026") / social_security_earnings(year, "cbo_feb_2026")
        for year in range(2025, 2037)
    ]
    assert shares[0] == pytest.approx(0.166, abs=0.0005)
    assert shares[-1] == pytest.approx(0.178, abs=0.0005)
    assert all(later > earlier for earlier, later in itertools.pairwise(shares))


def test_a_year_before_the_wages_on_file_is_an_error():
    with pytest.raises(by_date.ProjectionError, match="do not go back to 2010"):
        social_security_earnings(2010, "cbo_feb_2026")
