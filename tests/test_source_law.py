"""A source that sets a rate level is priced on the law it was written against.

``fiscal_model/validation/source_law.py``; the rule is
``preregistered.RATE_LEVEL_SHAPE_RULE`` and the reasons are in
``planning/lanes/REVIEW_income_class_split.md`` section 4. Everything here runs
on synthetic records except the last section, which pins the one row that uses
the shape.
"""

from __future__ import annotations

import numpy as np
import pytest

from fiscal_model import cbo_tax_parameters as schedule
from fiscal_model.baseline import BaselineVintage
from fiscal_model.data.irs_soi import FILING_STATUSES
from fiscal_model.policies import PolicyPackage, PolicyType, TaxPolicy
from fiscal_model.receipts_timing import RATES
from fiscal_model.scoring_engine import FiscalPolicyScorer
from fiscal_model.validation.cbo_scores import (
    KNOWN_SCORES,
    CBOScore,
    ScoreSource,
    validation_shape,
)
from fiscal_model.validation.core import (
    _model_parameters_for,
    build_scorer_for_vintage,
    create_policy_from_score,
    score_built_policy,
)
from fiscal_model.validation.entry_checks import entry_problems
from fiscal_model.validation.source_law import (
    build_rate_level_package,
    points_added_by_bracket,
    rate_level_legs,
    source_amounts,
)

VINTAGE = "cbo_feb_2024"


def _record(**kwargs) -> CBOScore:
    base = {
        "policy_id": "synthetic_level",
        "name": "Synthetic level",
        "description": "Raise the rate to a stated level above stated amounts",
        "ten_year_cost": -100.0,
        "source": ScoreSource.TREASURY,
        "source_date": "2024-03",
        "policy_type": "income_tax",
        "rate_change": 0.026,
        "raises_rate_to": 0.396,
        "income_threshold": 400_000.0,
        "income_threshold_by_filing_status": {
            "joint": 450_000.0,
            "head_of_household": 425_000.0,
            "separate": 225_000.0,
        },
        "income_threshold_year": 2024,
        "scoring_vintage": VINTAGE,
    }
    base.update(kwargs)
    return CBOScore(**base)


@pytest.fixture(scope="module")
def scorer():
    return build_scorer_for_vintage(BaselineVintage.CBO_FEB_2024, start_year=2025)


# -- the law --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("tax_year", "expected"),
    [
        # The 2017 schedule: 32, 35 and 37 percent in the top three brackets.
        (2025, {5: 0.076, 6: 0.046, 7: 0.026}),
        # The schedule that came back in 2026: 33, 35 and 39.6 percent.
        (2026, {5: 0.066, 6: 0.046, 7: 0.0}),
        (2034, {5: 0.066, 6: 0.046, 7: 0.0}),
    ],
)
def test_points_a_39_6_percent_rate_adds_by_bracket(tax_year, expected):
    points = points_added_by_bracket(VINTAGE, 0.396, tax_year)
    assert {k: points[k] for k in expected} == pytest.approx(expected, abs=1e-12)


def test_amounts_move_with_the_index_the_statute_uses():
    """One year's step of the index reproduces CBO's own step in a bracket floor."""
    amounts = source_amounts(_record(), VINTAGE, 2025)
    step = amounts["single"] / 400_000.0
    assert step == pytest.approx(1.03098, abs=1e-4)
    before = schedule.bracket_floor(VINTAGE, 7, "single", 2024)
    after = schedule.bracket_floor(VINTAGE, 7, "single", 2025)
    # The statute rounds down to the next $50, or $25 for separate returns.
    assert after == pytest.approx(before * step, abs=50.0)
    assert amounts["joint"] == pytest.approx(450_000.0 * step)


def test_undated_amounts_stay_as_printed():
    amounts = source_amounts(_record(income_threshold_year=None), VINTAGE, 2034)
    assert amounts == {
        "joint": 450_000.0,
        "separate": 225_000.0,
        "head_of_household": 425_000.0,
        "single": 400_000.0,
    }


@pytest.mark.parametrize("tax_year", range(2025, 2035))
def test_the_changes_add_up_to_the_level_for_every_filer(tax_year):
    """The identity the module rests on, checked income by income.

    A filer above the source's amount must end up at exactly the stated rate or
    at the statutory one, whichever is higher. Nobody else may be touched.
    """
    record = _record()
    legs = rate_level_legs(record, VINTAGE, tax_year)
    amounts = source_amounts(record, VINTAGE, tax_year)
    for status in FILING_STATUSES:
        floors = [
            schedule.bracket_floor(VINTAGE, k, status, tax_year)
            for k in range(1, schedule.BRACKET_COUNT + 1)
        ]
        edges = sorted({*floors, amounts[status]})
        points = [e + 1.0 for e in edges] + [e - 1.0 for e in edges if e > 1.0]
        for income in points:
            bracket = max(k for k, floor in enumerate(floors, start=1) if income > floor)
            statutory = schedule.ordinary_rate(VINTAGE, bracket, tax_year)
            added = sum(leg.rate_change for leg in legs if income > leg.floors[status])
            expected = max(0.396 - statutory, 0.0) if income > amounts[status] else 0.0
            assert added == pytest.approx(expected, abs=1e-12), (status, income)


# -- the package ----------------------------------------------------------------


def test_the_engine_reads_each_floor_in_its_own_years_dollars(scorer):
    """The law's amounts are already those of the year, so nothing may move them again."""
    record = _record()
    legs = {
        year: [(leg.rate_change, dict(leg.floors)) for leg in rate_level_legs(record, VINTAGE, year)]
        for year in range(2025, 2035)
    }
    package = create_policy_from_score(record)
    for year, expected in legs.items():
        changes = [p for p in package.policies if p.start_year == year]
        assert [(p.rate_change, scorer.floors_in_year(p, year)) for p in changes] == expected


def test_each_change_is_scored_in_its_own_year_only(scorer):
    """``duration_years`` is read only on a sunset, so a missing flag would run
    every one of these to 2034."""
    package = create_policy_from_score(_record())
    assert isinstance(package, PolicyPackage)
    for change in package.policies:
        active = [int(y) for y in scorer.baseline.years if change.is_active(int(y))]
        assert active == [change.start_year]


def test_a_level_above_a_bracket_floor_is_a_plain_bracket_change(scorer):
    """Where the level only reaches the top bracket, the shape is one change a year."""
    top = schedule.bracket_floors_by_status(VINTAGE, 7, 2025)
    record = _record(
        raises_rate_to=0.42,
        income_threshold=top["single"],
        income_threshold_by_filing_status=top,
        income_threshold_year=2025,
    )
    package = create_policy_from_score(record)
    first = [p for p in package.policies if p.start_year == 2025]
    assert [round(p.rate_change, 6) for p in first] == [0.05]

    plain = TaxPolicy(
        name="plain",
        description="5 points above the top bracket's floor",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.05,
        affected_income_threshold=top["single"],
        threshold_by_filing_status=top,
        threshold_indexation="nominal",
        start_year=2025,
        duration_years=10,
    )
    assert score_built_policy(scorer, package).final_deficit_effect[0] == pytest.approx(
        scorer.score_policy(plain).final_deficit_effect[0], abs=1e-9
    )


def test_the_whole_base_can_be_asked_for(scorer):
    """``cold_holdout.py --ordinary-base`` compares both bases on every rate row."""
    ordinary = create_policy_from_score(_record())
    whole = create_policy_from_score(_record(), ordinary_income_base=False)
    assert all(p.ordinary_income_base for p in ordinary.policies)
    assert not any(p.ordinary_income_base for p in whole.policies)
    # The whole base holds gains too, so it is larger. Its score need not be: gains
    # respond as on the capital gains pages, and at a rate rise this large they fall
    # by more than the higher rate brings in.
    assert (
        score_built_policy(scorer, whole).static_revenue_effect.sum()
        > score_built_policy(scorer, ordinary).static_revenue_effect.sum()
    )


def test_the_money_of_a_tax_year_arrives_in_two_fiscal_years(scorer):
    """The changes last a year each, and the engine spreads each like any rate change."""

    def by_year(*, whole_years: bool) -> np.ndarray:
        package = build_rate_level_package(_record(), first_fiscal_year=2025)
        for change in package.policies:
            change.calendar_years = whole_years  # type: ignore[attr-defined]
        return score_built_policy(scorer, package).final_deficit_effect

    tax_years, fiscal_years = by_year(whole_years=True), by_year(whole_years=False)
    assert np.allclose(fiscal_years[0], RATES.share * tax_years[0], rtol=1e-9)
    assert np.allclose(
        fiscal_years[1:],
        RATES.share * tax_years[1:] + (1 - RATES.share) * tax_years[:-1],
        rtol=1e-9,
    )


def test_what_drove_the_score_is_reported():
    parameters = _model_parameters_for(create_policy_from_score(_record()))
    changes = parameters["one_year_changes"]
    assert {c["fiscal_year"] for c in changes} == set(range(2025, 2035))
    assert all(set(c["threshold_by_filing_status"]) == set(FILING_STATUSES) for c in changes)


# -- refusals -------------------------------------------------------------------


def test_a_level_needs_its_law():
    with pytest.raises(ValueError, match="scoring_vintage"):
        create_policy_from_score(_record(scoring_vintage=None))
    problems = entry_problems(
        _record(scoring_vintage=None, income_base_column="taxable_income")
    )
    assert any("scoring_vintage" in problem for problem in problems)


def test_a_level_the_law_already_charges_is_refused():
    with pytest.raises(ValueError, match="nothing to price"):
        create_policy_from_score(_record(raises_rate_to=0.30))


def test_a_year_the_edition_does_not_publish_is_refused():
    with pytest.raises(schedule.TaxParameterError, match="CY2040"):
        rate_level_legs(_record(), VINTAGE, 2040)


def test_a_record_without_a_level_keeps_its_shape():
    assert validation_shape(_record()) == "rate_level"
    assert validation_shape(_record(raises_rate_to=None)) == "ordinary_rate"
    assert isinstance(create_policy_from_score(_record(raises_rate_to=None)), TaxPolicy)


# -- the one row that uses it ---------------------------------------------------


def test_the_treasury_row_states_what_the_green_book_states():
    record = KNOWN_SCORES["biden_high_income_tax"]
    assert validation_shape(record) == "rate_level"
    assert record.raises_rate_to == 0.396
    # The Outlook published nearest before the March 2024 Green Book.
    assert record.scoring_vintage == VINTAGE
    assert source_amounts(record, VINTAGE, 2024) == {
        "joint": 450_000.0,
        "separate": 225_000.0,
        "head_of_household": 425_000.0,
        "single": 400_000.0,
    }


def test_the_treasury_rows_score(scorer):
    """What the rule returns on the law of early 2024.

    The first run, on 22 December 2026, gave $150.6B against a registered band of
    $150B to $225B and Treasury's $245.9B (planning/lanes/REVIEW_income_class_split.md
    section 4). It fell to $147.6B when the money began to count as it arrives, the
    minimum tax to take its part back and people below the top bracket to respond less
    (planning/lanes/REVIEW_income_tax_timing.md). It is $171.0B since the income comes
    from CBO's brackets (planning/lanes/REVIEW_income_above_threshold.md), and $178.4B
    with CBO's incomes of each year behind them
    (planning/lanes/REVIEW_incomes_of_each_year.md). The pin is not a claim that the figure
    is right. It makes a change to the base, the response or the law show up here.
    """
    result = score_built_policy(
        scorer, create_policy_from_score(KNOWN_SCORES["biden_high_income_tax"])
    )
    assert result.total_10_year_cost == pytest.approx(-178.39, abs=0.05)
    assert result.static_revenue_effect.sum() == pytest.approx(191.20, abs=0.05)


def test_the_treasury_row_has_treasurys_profile(monkeypatch):
    """The revenue drops when the 2017 law ends, as Treasury's does. From then on it is
    near Treasury's, before the response and before the minimum tax.

    It starts 19% above Treasury's amount in 2027 and ends 3% above it in 2034. Before the
    income came from CBO's brackets every one of these years was within 6%. Treasury's
    figures were read after the first run and set nothing. A shape that adds 2.6 points in
    all ten years cannot pass this: it never drops. Treasury's proposal does not say what
    the minimum tax takes back, and the calculator takes off about a fifth for it.
    """
    from scripts.treasury_top_rate_row import TREASURY_BY_YEAR, row_as_scored

    assert sum(TREASURY_BY_YEAR.values()) == 245_924
    after = {y["fiscal_year"]: y["static"] for y in row_as_scored()["years"]}
    monkeypatch.setattr(FiscalPolicyScorer, "share_after_amt", lambda self, policy, year: 1.0)
    before = {y["fiscal_year"]: y["static"] for y in row_as_scored()["years"]}
    for static in (before, after):
        assert static[2027] < 0.4 * static[2025]
    later = range(2027, 2035)
    beside_treasury = [before[year] * 1000.0 / TREASURY_BY_YEAR[year] for year in later]
    assert beside_treasury[0] == pytest.approx(1.19, abs=0.01)
    assert beside_treasury[-1] == pytest.approx(1.03, abs=0.01)
    assert beside_treasury == sorted(beside_treasury, reverse=True)
    for year in later:
        assert after[year] / before[year] == pytest.approx(0.80, abs=0.01)
