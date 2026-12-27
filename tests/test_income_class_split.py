"""A threshold inside an SOI income class divides filers and dollars separately.

``planning/lanes/REVIEW_income_class_split.md``. Until December 2026 a closed
class kept one share for both, so the filers above $400,000 were given the
$287,872 average of the whole $200,000 to $500,000 class. The checks here need
no published score: the class's own average, a numerical integral, and the fact
that a higher threshold cannot raise more money from a flat rate increase.
"""

from __future__ import annotations

import logging

import numpy as np
import pytest

from fiscal_model.behavioral_weight import ssg_weight
from fiscal_model.data.class_density import class_index, shares_above
from fiscal_model.data.irs_soi import FILING_STATUSES, IRSSOIData, TaxBracketData
from fiscal_model.edition import on_edition
from fiscal_model.policies import PolicyType, TaxPolicy
from fiscal_model.scoring import FiscalPolicyScorer

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")

YEAR = 2023


@pytest.fixture(scope="module")
def irs() -> IRSSOIData:
    return IRSSOIData()


def _integral(values: np.ndarray, grid: np.ndarray) -> float:
    """Trapezoid rule, written out because numpy renamed its own in 2.0."""
    return float(np.sum((values[1:] + values[:-1]) * np.diff(grid)) / 2.0)


def _mean(bracket: TaxBracketData) -> float:
    return bracket.total_agi * 1e9 / bracket.num_returns


def _closed_cells(irs: IRSSOIData) -> list[tuple[str, TaxBracketData]]:
    """Every closed class with a positive floor, pooled and by filing status."""
    cells = [
        (f"{year} pooled", bracket)
        for year in irs.get_data_years_available()
        for bracket in irs.get_bracket_distribution(year)
    ]
    for year in irs.get_filing_status_years_available():
        split = irs.get_bracket_distribution_by_status(year)
        cells += [
            (f"{year} {status}", bracket)
            for status in FILING_STATUSES
            for bracket in split[status]
        ]
    return [
        (label, bracket)
        for label, bracket in cells
        if bracket.agi_ceiling is not None and bracket.agi_floor > 0
    ]


# ---------------------------------------------------------------------------
# The density
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("floor", "ceiling", "mean"),
    [
        (200_000.0, 500_000.0, 287_872.0),  # the class $400,000 falls in
        (1.0, 5_000.0, 2_600.0),  # denser near the top: a negative index
        (100.0, 200.0, 150.0),  # flat: an index of -1
        (100.0, 200.0, 100.0 / np.log(2.0)),  # x**-1: an index of 0
        (100.0, 200.0, 200.0 * np.log(2.0)),  # x**-2: an index of 1
    ],
)
def test_shares_match_a_numerical_integral(floor, ceiling, mean):
    index = class_index(floor, ceiling, mean)
    assert index is not None
    grid = np.geomspace(floor, ceiling, 200_001)
    density = grid ** (-index - 1.0)
    dollars, count = _integral(grid * density, grid), _integral(density, grid)
    assert dollars / count == pytest.approx(mean, rel=1e-6)
    for fraction in (0.1, 0.5, 0.9):
        threshold = floor + fraction * (ceiling - floor)
        above = np.geomspace(threshold, ceiling, 200_001)
        tail = above ** (-index - 1.0)
        filers, income = shares_above(threshold, floor=floor, ceiling=ceiling, mean=mean)
        assert filers == pytest.approx(_integral(tail, above) / count, rel=1e-6)
        assert income == pytest.approx(_integral(above * tail, above) / dollars, rel=1e-6)


def test_a_flat_class_is_the_old_straight_line_for_filers():
    """With no tilt to fit, the count is the straight-line share it used to be.
    The dollars were never that share, even here."""
    filers, income = shares_above(150.0, floor=100.0, ceiling=200.0, mean=150.0)
    assert filers == pytest.approx(0.5, abs=1e-9)
    assert income == pytest.approx(175.0 / 150.0 * 0.5, abs=1e-9)


def test_both_shares_run_from_one_to_zero_without_a_jump():
    cell = dict(floor=200_000.0, ceiling=500_000.0, mean=287_872.0)
    assert shares_above(200_000.0, **cell) == (1.0, 1.0)
    assert shares_above(500_000.0, **cell) == (0.0, 0.0)
    assert shares_above(200_000.01, **cell) == pytest.approx((1.0, 1.0), abs=1e-6)
    assert shares_above(499_999.99, **cell) == pytest.approx((0.0, 0.0), abs=1e-6)


@pytest.mark.parametrize(
    ("floor", "ceiling", "mean"),
    [
        (0.0, 1.0, -120_000.0),  # "no adjusted gross income"
        (100.0, 200.0, 90.0),
        (100.0, 200.0, 200.0),
        (100.0, 200.0, 199.9999999),  # closer to the ceiling than any index allows
    ],
)
def test_a_class_that_cannot_carry_the_density_says_so(floor, ceiling, mean):
    assert class_index(floor, ceiling, mean) is None
    assert shares_above(0.5 * (floor + ceiling), floor=floor, ceiling=ceiling, mean=mean) is None


# ---------------------------------------------------------------------------
# The shipped tables
# ---------------------------------------------------------------------------


def test_every_closed_class_in_every_shipped_table_can_be_described(irs):
    """So the straight line is left with the "no adjusted gross income" class
    and nothing else."""
    cells = _closed_cells(irs)
    assert len(cells) == 3 * 17 + 4 * 17
    indices = {
        (label, bracket.agi_floor): class_index(
            bracket.agi_floor, bracket.agi_ceiling, _mean(bracket)
        )
        for label, bracket in cells
    }
    assert None not in indices.values()
    assert -3.0 < min(indices.values()) and max(indices.values()) < 3.0


def test_the_filers_kept_always_average_more_than_the_threshold(irs):
    """What the old rule got wrong: at 875 of 1,422 thresholds tested, the
    filers it kept averaged less than the line they were said to be above."""
    for label, bracket in _closed_cells(irs):
        floor, ceiling = bracket.agi_floor, bracket.agi_ceiling
        previous = _mean(bracket)
        for step in range(1, 20):
            threshold = floor + (ceiling - floor) * step / 20
            filers, income = IRSSOIData._shares_above_threshold(bracket, threshold)
            average = _mean(bracket) * income / filers
            assert threshold < average < ceiling, (label, floor, threshold)
            assert average > previous, (label, floor, threshold)
            previous = average


def test_the_two_shares_put_the_class_back_together(irs):
    """Dividing a class moves no filer and no dollar out of it: what is kept and
    what is left add to the published totals, and what is left averages less
    than the threshold."""
    for label, bracket in _closed_cells(irs):
        threshold = 0.5 * (bracket.agi_floor + bracket.agi_ceiling)
        filers, income = IRSSOIData._shares_above_threshold(bracket, threshold)
        left_average = _mean(bracket) * (1.0 - income) / (1.0 - filers)
        assert bracket.agi_floor < left_average < threshold, (label, bracket.agi_floor)


def test_the_no_income_class_keeps_the_straight_line(irs):
    bracket = irs.get_bracket_distribution(YEAR)[0]
    assert (bracket.agi_floor, bracket.agi_ceiling) == (0.0, 1.0)
    assert bracket.total_agi < 0
    assert IRSSOIData._shares_above_threshold(bracket, 0.25) == pytest.approx((0.75, 0.75))


def test_filers_above_400_000_dollars(irs):
    """The figures in section 2 of the lane document."""
    above = irs.get_filers_by_bracket(YEAR, 400_000.0)
    assert above["num_filers_millions"] == pytest.approx(3.82, abs=0.01)
    over_the_line = above["total_agi_billions"] - 0.4 * above["num_filers_millions"] * 1e3
    assert over_the_line == pytest.approx(2_762.0, abs=1.0)


def test_the_household_file_agrees_about_who_is_above_400_000_dollars(irs):
    """The "Who pays" tables count households one by one, so they never had this
    error. The two paths now find the same filers and the same dollars."""
    from fiscal_model.microsim.population import load_default_population

    population = load_default_population()
    frame = population[0] if isinstance(population, tuple) else population
    kept = frame[frame["agi"] > 400_000.0]
    weight = kept["weight"].to_numpy(dtype=float)
    returns = weight.sum() / 1e6
    over_the_line = float((weight * (kept["agi"].to_numpy(dtype=float) - 400_000.0)).sum()) / 1e9

    above = irs.get_filers_by_bracket(YEAR, 400_000.0)
    assert above["num_filers_millions"] == pytest.approx(returns, rel=0.02)
    assert above["total_agi_billions"] - 0.4 * above["num_filers_millions"] * 1e3 == pytest.approx(
        over_the_line, rel=0.02
    )


# ---------------------------------------------------------------------------
# A higher threshold cannot raise more
# ---------------------------------------------------------------------------


GRID = sorted(
    {
        *range(1_000, 200_000, 1_000),
        *range(200_000, 2_000_000, 5_000),
        *range(2_000_000, 40_000_000, 100_000),
    }
)


def test_a_higher_threshold_never_raises_more_before_the_response(irs):
    """The static score is the rate change times the income above the line, and
    that income can only shrink as the line moves up. The old rule broke this at
    65 of the 938 steps; at $500,000 it was 16% above a lower threshold."""

    def base(threshold: float) -> float:
        above = irs.get_filers_by_bracket(YEAR, threshold)
        excess = max(0.0, above["avg_taxable_income"] - threshold)
        return excess * above["num_filers_millions"]

    values = np.array([base(threshold) for threshold in GRID])
    rises = np.flatnonzero(np.diff(values) > 1e-9 * values[:-1])
    assert [GRID[i] for i in rises] == []


def test_a_higher_threshold_never_raises_more_after_the_response(irs):
    """The same check on what is left after the taxable-income response, whose
    size depends on the average income above the line. It was off by more: a rise
    at 88 steps, and 36% at $500,000."""

    def net(threshold: float) -> float:
        above = irs.get_filers_by_bracket(YEAR, threshold)
        excess = max(0.0, above["avg_taxable_income"] - threshold)
        weight = ssg_weight(dict.fromkeys(FILING_STATUSES, threshold), "taxable_income", YEAR)
        return excess * above["num_filers_millions"] * (1.0 - 0.25 * weight)

    # Every fifth point keeps the class boundaries, where the old jumps were.
    grid = sorted({*GRID[::5], *range(150_000, 1_100_000, 10_000)})
    values = np.array([net(threshold) for threshold in grid])
    rises = np.flatnonzero(np.diff(values) > 1e-9 * values[:-1])
    assert [grid[i] for i in rises] == []


@pytest.fixture(scope="module")
def sweep() -> dict[int, tuple[float, float, float]]:
    with on_edition("cbo_feb_2026"):
        return _sweep()


def _sweep() -> dict[int, tuple[float, float, float]]:
    """``{threshold: (static by tax year, static, net)}`` in $B for 2.6 points.

    The first is for tax years 2026 to 2035, the others for fiscal years 2026 to 2035.
    """
    logging.disable(logging.WARNING)
    try:
        scorer = FiscalPolicyScorer(start_year=2026)
        out = {}
        for threshold in (250, 300, 350, 400, 450, 500, 700, 900, 1000):
            policy = TaxPolicy(
                name=f"+2.6 points above ${threshold},000",
                description="",
                policy_type=PolicyType.INCOME_TAX,
                rate_change=0.026,
                affected_income_threshold=threshold * 1_000.0,
                start_year=2026,
                duration_years=10,
                ordinary_income_base=True,
            )
            result = scorer.score_policy(policy, dynamic=False)
            out[threshold] = (
                float(np.sum(result.tax_years.static)),
                float(np.sum(result.static_revenue_effect)),
                -float(result.total_10_year_cost),
            )
        return out
    finally:
        logging.disable(logging.NOTSET)


def test_the_engine_itself_falls_as_the_threshold_rises(sweep):
    static = [sweep[key][1] for key in sorted(sweep)]
    net = [sweep[key][2] for key in sorted(sweep)]
    assert static == sorted(static, reverse=True)
    assert net == sorted(net, reverse=True)


def test_the_sweep_lands_on_the_registered_figures(sweep):
    """The amounts by tax year are those of section 5.2 of the lane document, written
    before its code. The other two came with ``REVIEW_income_tax_timing.md``: what
    arrives in the ten fiscal years, before and after the response."""
    registered = {
        250: (769.2, 741.8, 631.7),
        300: (671.3, 647.4, 542.5),
        350: (601.8, 580.4, 479.3),
        400: (550.4, 530.8, 432.8),
        450: (511.3, 493.1, 397.6),
        500: (480.8, 463.7, 369.2),
        700: (377.0, 363.6, 279.5),
        900: (320.5, 309.1, 239.1),
        1000: (301.6, 290.9, 225.1),
    }
    for threshold, expected in registered.items():
        assert sweep[threshold] == pytest.approx(expected, abs=0.1), threshold


def test_thresholds_on_a_class_boundary_did_not_move(sweep):
    """$500,000 and $1 million are class boundaries, so there was nothing to
    divide and the amounts by tax year published for them stand."""
    assert sweep[500][0] == pytest.approx(480.8, abs=0.05)
    assert sweep[1000][0] == pytest.approx(301.6, abs=0.05)
