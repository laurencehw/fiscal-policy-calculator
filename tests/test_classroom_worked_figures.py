"""The dollar figures printed in the assignments are the live model's.

The hints in ``laffer_curve.yaml`` walk a student to the number the checker
expects, so a figure left behind by a model change marks a correct student
wrong. That happened when the income above $400,000 was corrected in December
2026 (``planning/lanes/REVIEW_income_class_split.md``): the text said 1.8 million
filers and $272 billion where the data say 3.8 million and $423 billion.

Every figure is recomputed here through the checker's own path, and
``test_no_other_dollar_figure_is_printed`` fails on one that is not.

``tcja_analysis.yaml`` is held to the same rule. Until December 2026 it told
students that the calculator matched a CBO total which also counted interest and
business provisions, and to add a corporate rate cut that never expired
(``planning/lanes/REVIEW_tcja_extension_scope.md``).
"""

from __future__ import annotations

import re
from typing import NamedTuple

import numpy as np
import pytest

from classroom.engine import AssignmentLoader, RelativeValidator
from fiscal_model import cbo_tax_parameters
from fiscal_model.amt_on_rate_changes import returns_in
from fiscal_model.behavioral_weight import BELOW_THE_TOP
from fiscal_model.data.irs_soi import IRSSOIData
from fiscal_model.economic_feedback import feedback_per_dollar, published
from fiscal_model.edition import current_edition
from fiscal_model.models import SimpleMultiplierAdapter
from fiscal_model.policies import PolicyType, TaxPolicy
from fiscal_model.rate_base import base_above, bracket_factors
from fiscal_model.salt_itemizers import STATUSES
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.tcja import part_cost

SOI_YEAR = 2023
#: The first of the ten years, which the response exercise works through.
FIRST_YEAR = 2026
MINUS = "\N{MINUS SIGN}"
LOADER = AssignmentLoader()
LAFFER = {exercise.id: exercise for exercise in LOADER.load("laffer_curve").exercises}


def _text(exercise) -> str:
    parts = [exercise.prompt, *(hint.text for hint in exercise.hints), exercise.expected_insight or ""]
    return re.sub(r"\s+", " ", " ".join(parts))


def _answer(exercise_id: str, rate: float, threshold: float, eti: float | None = None) -> float:
    params = {"rate_change": rate, "affected_income_threshold": threshold}
    if eti is not None:
        params["taxable_income_elasticity"] = eti
    answer = RelativeValidator()._compute_model_answer(LAFFER[exercise_id].validation, params)
    assert answer is not None
    return float(answer)


def _static(rate: float, threshold: float) -> float:
    return _answer("laffer_ug_ex1", rate, threshold)


def _net(rate: float, threshold: float, eti: float = 0.25) -> float:
    return _answer("laffer_ug_ex2", rate, threshold, eti)


def _weight(threshold: float) -> float:
    """The weight over the ten years, from what the response takes at an ETI of 1."""
    return 1.0 - _net(0.02, threshold, 1.0) / _static(0.02, threshold)


def _floor(threshold: float) -> float:
    """What an entered threshold is in the first of the ten years."""
    policy = TaxPolicy(
        name="floor", description="", policy_type=PolicyType.INCOME_TAX,
        rate_change=0.02, affected_income_threshold=threshold, start_year=FIRST_YEAR,
    )
    floors = FiscalPolicyScorer(start_year=FIRST_YEAR).floors_in_year(policy, FIRST_YEAR)
    assert len(set(floors.values())) == 1
    return next(iter(floors.values()))


class Group(NamedTuple):
    income: float
    above: float
    rate: float
    kept: float


def _groups(threshold: float) -> tuple[Group, Group]:
    """The people above ``threshold`` in 2026: in the top bracket, and below it.

    Worked out on the returns here, bracket by bracket, and not by the module that prices
    the change.
    """
    edition, floor = current_edition(), _floor(threshold)
    returns = returns_in(edition, FIRST_YEAR)
    income = returns.ordinary.astype(float)
    whole, above, top = np.zeros_like(income), np.zeros_like(income), np.zeros(len(income), bool)
    rate = np.zeros_like(income)
    for index, factor in enumerate(bracket_factors(edition, FIRST_YEAR)):
        floors = cbo_tax_parameters.bracket_floors_by_status(edition, index + 1, FIRST_YEAR)
        start = np.array([floors[status] for status in STATUSES])[returns.status]
        end = np.full_like(income, np.inf)
        if index < 6:
            following = cbo_tax_parameters.bracket_floors_by_status(edition, index + 2, FIRST_YEAR)
            end = np.array([following[status] for status in STATUSES])[returns.status]
        inside = np.minimum(income, end)
        whole += factor * np.maximum(inside - start, 0.0)
        above += factor * np.maximum(inside - np.maximum(start, floor), 0.0)
        here = income >= start
        rate[here] = cbo_tax_parameters.ordinary_rate(edition, index + 1, FIRST_YEAR)
        top = here

    def group(members: np.ndarray) -> Group:
        weights = returns.count[members] * whole[members]
        total = float(weights.sum())
        if not total:
            return Group(0.0, 0.0, 0.0, 0.0)
        rates = rate[members]
        return Group(
            income=total / 1e9,
            above=float(returns.count[members] @ above[members]) / 1e9,
            rate=float(weights @ rates) / total,
            kept=float(weights @ (rates / (1.0 - rates))) / total,
        )

    reached = income > floor
    return group(reached & top), group(reached & ~top)


def _money(value: float) -> str:
    return f"${abs(value):,.1f}B"


def _printed(value: float) -> str:
    """A signed figure as the assignments print it."""
    return f"{MINUS if value < 0 else '+'}{_money(value)}"


def test_the_static_exercise_prints_the_models_static_figures():
    text = _text(LAFFER["laffer_ug_ex1"])
    assert _printed(_static(0.01, 400_000)) in text
    assert _printed(_static(0.02, 400_000)) in text
    assert f"enter roughly {MINUS}{abs(_static(0.02, 400_000)):,.1f}." in text


def test_the_static_exercise_describes_the_data_it_uses():
    """3.8 million returns and $1.0 million, and the two steps from the
    student's $465 billion to the model's figure."""
    text = _text(LAFFER["laffer_ug_ex1"])
    above = IRSSOIData().get_filers_by_bracket(year=SOI_YEAR, threshold=400_000)
    returns = above["num_filers"]
    average = above["avg_taxable_income"]
    assert f"about {returns / 1e6:.1f} million returns" in text
    assert f"about ${average / 1e6:.1f} million" in text
    assert f"{returns / 1e6:.2f}M filers" in text

    by_hand = 0.02 * (average - 400_000) * returns * 10 / 1e9
    assert by_hand == pytest.approx(465, abs=1)
    assert "~$465 billion over 10 years" in text

    ordinary = base_above(current_edition(), SOI_YEAR, (400_000.0,) * len(STATUSES)).income
    share = 0.02 * ordinary * 10 / by_hand
    assert f"about {share:.0%} of the taxable income above $400,000" in text
    # The growth is that of the tax years, before the last of them is paid for.
    result = FiscalPolicyScorer(start_year=FIRST_YEAR).score_policy(
        TaxPolicy(
            name="two points", description="", policy_type=PolicyType.INCOME_TAX,
            rate_change=0.02, affected_income_threshold=400_000, start_year=FIRST_YEAR,
        )
    )
    growth = float(result.tax_years.static.sum()) / (0.02 * ordinary * 10)
    assert f"averages about {growth - 1:.0%} more than in 2023" in text
    assert f"$465B × {share:.2f} × {growth:.2f} ≈ ${465 * round(share, 2) * round(growth, 2):.0f}B" in text
    assert f"leaves about ${abs(_static(0.02, 400_000)):,.0f}B" in text


@pytest.mark.parametrize("threshold", [200_000, 400_000, 1_000_000])
def test_the_response_exercise_prints_the_models_weights_and_scores(threshold):
    text = _text(LAFFER["laffer_ug_ex2"])
    static, net = _static(0.02, threshold), _net(0.02, threshold)
    assert f"{_weight(threshold):.3f}" in text
    assert f"{1 - net / static:.1%}" in text
    assert _printed(static) in text
    assert _printed(net) in text


def test_the_response_exercise_works_out_the_weight_from_the_two_groups():
    text = _text(LAFFER["laffer_ug_ex2"])
    assert f"stands for ${round(_floor(400_000), -3):,.0f} in {FIRST_YEAR}" in text
    top, below = _groups(400_000)
    both = top.above + below.above
    assert f"${top.income:,.0f} billion of income, τ = {top.rate:.3f}" in text
    assert f"${below.income:,.0f} billion of income, τ = {below.rate:.3f}" in text
    assert f"income of both above the threshold: ${both:,.0f} billion" in text
    weight = (top.kept * top.income + BELOW_THE_TOP * below.kept * below.income) / both
    line = (
        f"weight = ({top.kept:.3f} × {top.income:,.0f} "
        f"+ {BELOW_THE_TOP:.2f} × {below.kept:.3f} × {below.income:,.0f}) / {both:,.0f} = {weight:.3f}"
    )
    assert line in text
    scorer = FiscalPolicyScorer(start_year=FIRST_YEAR)
    policy = TaxPolicy(
        name="two points", description="", policy_type=PolicyType.INCOME_TAX,
        rate_change=0.02, affected_income_threshold=400_000, start_year=FIRST_YEAR,
    )
    assert scorer.base_of_rate_change(policy, FIRST_YEAR).weight == pytest.approx(weight, rel=1e-9)
    assert f"Over the ten years the weight averages {_weight(400_000):.3f}" in text
    # Above a million everybody is in the top bracket, and the paper's formula is enough.
    alone, nobody = _groups(1_000_000)
    assert nobody.income == 0.0
    assert alone.rate == pytest.approx(0.37)
    assert f"τ = 0.370, a = {_weight(1_000_000) / alone.kept:.3f}" in text


def test_the_response_exercise_prints_the_models_offsets():
    text = _text(LAFFER["laffer_ug_ex2"])
    static = _static(0.02, 400_000)
    for eti in (0.25, 0.40, 1.0):
        offset = _net(0.02, 400_000, eti) - static
        assert _printed(offset) in text
        assert f"{-offset / static:.1%}" in text
    assert f"raises only {_money(_net(0.02, 400_000, 1.0))}" in text
    assert f"an ETI of about {1 / _weight(400_000):.2f}" in text


def test_the_graduate_exercise_prints_the_models_figures():
    text = _text(LAFFER["laffer_grad_ex1"])
    for rate in (0.01, 0.05, 0.10):
        assert _printed(_static(rate, 1_000_000)) in text
        assert _printed(_net(rate, 1_000_000)) in text
    top, below = _groups(1_000_000)
    assert below.income == 0.0
    # The one the ten years imply. In 2026 the income of these people is 1.564 times the
    # part above the threshold as well.
    a = _weight(1_000_000) / top.kept
    assert a == pytest.approx(top.income / top.above, abs=0.002)
    assert f"a = {a:.3f}" in text
    assert f"{1 / (1 + a * 0.25):.1%}" in text
    assert f"the offset there is {0.25 * _weight(400_000):.1%}" in text


def test_no_other_dollar_figure_is_printed():
    """Every ``$123.4B`` in the assignment is one the model gives today."""
    live = set()
    for threshold in (200_000, 400_000, 1_000_000):
        for rate in (0.01, 0.02, 0.05, 0.10):
            static = _static(rate, threshold)
            live.add(_money(static))
            for eti in (0.25, 0.40, 1.0):
                net = _net(rate, threshold, eti)
                live |= {_money(net), _money(net - static)}
    for exercise in LAFFER.values():
        for figure in re.findall(r"\$[\d,]+\.\dB", _text(exercise)):
            assert figure in live, f"{exercise.id} prints {figure}, which the model does not"


def test_the_flat_tax_assignment_uses_the_same_income_above_400k():
    exercise = next(
        e for e in LOADER.load("progressive_vs_flat").exercises if e.id == "flat_ug_ex1"
    )
    text = _text(exercise)
    above = IRSSOIData().get_filers_by_bracket(year=SOI_YEAR, threshold=400_000)
    assert f"About {above['num_filers'] / 1e6:.1f}M returns" in text
    assert f"average income is about ${above['avg_agi'] / 1e6:.1f}M" in text
    everyone = IRSSOIData().get_filers_by_bracket(year=SOI_YEAR, threshold=0)
    assert f"about {above['num_filers'] / everyone['num_filers']:.1%} of returns" in text
    answer = RelativeValidator()._compute_model_answer(
        exercise.validation, {"rate_change_top": 0.026}
    )
    # The hint walks to the model's own answer; the checker accepts 5 percent either way.
    assert f"leaves about ${-answer:.0f}B" in text
    before = -_static(0.026, 400_000)
    assert f"takes off {1 + answer / before:.0%} for" in text


# ---------------------------------------------------------------------------
# tcja_analysis.yaml: the figures it prints are the calculator's and CBO's
# ---------------------------------------------------------------------------

TCJA = {exercise.id: exercise for exercise in LOADER.load("tcja_analysis").exercises}


@pytest.fixture(scope="module")
def extension():
    """The two whole-law proposals as the pages show them."""
    from fiscal_model.baseline import APP_DEFAULT_START_YEAR
    from fiscal_model.dynamic_view import run_dynamic_view
    from fiscal_model.scoring import FiscalPolicyScorer
    from fiscal_model.tcja import create_tcja_extension

    scorer = FiscalPolicyScorer(start_year=APP_DEFAULT_START_YEAR, use_real_data=True)
    scored = {}
    for keep_cap in (True, False):
        policy = create_tcja_extension(
            extend_all=True, keep_salt_cap=keep_cap, start_year=APP_DEFAULT_START_YEAR
        )
        result = scorer.score_policy(policy, dynamic=False)
        view, _ = run_dynamic_view(policy, result, is_spending=False)
        scored[keep_cap] = (policy, float(result.total_10_year_cost), view)
    return scored, scorer.baseline


def _rate_cut_cost(rate: float) -> float:
    answer = RelativeValidator()._compute_model_answer(
        TCJA["tcja_ug_ex1"].validation, {"rate_change": rate}
    )
    assert answer is not None
    return float(answer)


def _trillions(billions: float) -> str:
    return f"${billions / 1000:.1f} trillion"


def test_the_extension_exercise_aims_at_the_cost_the_page_shows(extension):
    scored, _ = extension
    policy, cost, _ = scored[True]
    text = _text(TCJA["tcja_ug_ex1"])
    assert f"For 2026-2035 it shows about {_trillions(cost)}" in text

    # CBO's three parts add to the $4.6 trillion the prompt starts from.
    assert "$3,423 billion" in text and "$550 billion" in text and "$605 billion" in text
    assert _trillions(3423 + 550 + 605) == "$4.6 trillion"
    assert sum(policy.fiscal_year_cost(year) for year in range(2025, 2035)) == pytest.approx(3423)

    first_point = _rate_cut_cost(-0.01)
    assert first_point == pytest.approx(1421, abs=1)
    assert "The first point off every rate costs about $1,421 billion over 2026-2035" in text
    # The minimum tax takes back more of each further point, so a division falls short.
    assert _rate_cut_cost(-0.02) < 1.98 * first_point
    assert cost / first_point < 2.9
    assert "A cut of about 2.9 points" in text
    assert _rate_cut_cost(-0.0285) < cost < _rate_cut_cost(-0.0295)


def test_the_extension_exercise_names_the_parts_at_their_cost(extension):
    scored, _ = extension
    policy, cost, _ = scored[True]
    text = _text(TCJA["tcja_ug_ex1"])
    parts = {
        part.key: sum(part_cost(part.key, year) for year in range(2026, 2036))
        for part in policy.extended_parts()
    }
    assert sum(parts.values()) == pytest.approx(cost, abs=0.5)
    printed = [_trillions(abs(value)) for value in sorted(parts.values(), key=abs, reverse=True)[:5]]
    for figure in printed:
        assert figure in text, figure


def test_the_salt_exercise_accepts_the_two_pages_difference(extension):
    scored, _ = extension
    exercise = TCJA["tcja_ug_ex2"]
    difference = scored[False][1] - scored[True][1]
    low, high = exercise.validation.min_acceptable, exercise.validation.max_acceptable
    assert low < difference < high
    # Reading either page to one decimal of a trillion still lands inside.
    assert low < difference - 100 and difference + 100 < high
    assert f"about {_trillions(difference)}" in _text(exercise)


def test_the_growth_exercise_prints_what_the_dynamic_view_shows(extension):
    scored, baseline = extension
    _, cost, view = scored[True]
    text = _text(TCJA["tcja_grad_ex1"])
    assert f"about {view.feedback / view.conventional:.0%} of the conventional cost" in text
    interest = view.interest_on_existing_debt + view.debt_service
    assert 7 < interest / view.feedback < 8
    assert "more than seven times as large" in text

    share = feedback_per_dollar()
    assert f"returns {100 * share:.0f} cents of each added dollar" in text

    def added_revenue(growth: float) -> float:
        return sum(
            share * gdp * ((1 + growth) ** (i + 1) - 1)
            for i, gdp in enumerate(float(x) for x in baseline.nominal_gdp)
        )

    assert added_revenue(0.0095) < cost < added_revenue(0.0105)
    assert "about 1 percentage point higher in every one of the ten years" in text


def test_the_comparison_exercise_sizes_the_window(extension):
    """Two thirds of the distance from CBO's figure to Treasury's is one year."""
    scored, _ = extension
    policy, cost, _ = scored[True]
    text = _text(TCJA["tcja_adv_ex1"])
    earlier = sum(policy.fiscal_year_cost(year) for year in range(2025, 2035))
    share = (cost - earlier) / (4154.0 - 3423.0)
    assert share == pytest.approx(2 / 3, abs=0.05)
    assert "about two thirds of the gap between CBO and Treasury" in text


def test_the_comparison_exercise_quotes_the_ledger():
    """The four published totals are the ones entered in the estimates ledger."""
    import yaml

    from fiscal_model.published_estimates import LEDGER_DIR

    raw = yaml.safe_load((LEDGER_DIR / "tcja-full-extension.yaml").read_text(encoding="utf-8"))
    figures = {row["estimate_id"].split("__")[1]: row["deficit_effect_billions"] for row in raw["estimates"]}
    text = _text(TCJA["tcja_adv_ex1"])
    for key, printed in {
        "cbo_2024_05_individual_estate": "CBO, May 2024: $3.42 trillion",
        "pwbm_2024_05": "Penn Wharton Budget Model, May 2024: $3.39 trillion",
        "treasury_2025_01": "Treasury, January 2025: $4.15 trillion",
    }.items():
        assert f"${figures[key] / 1000:.2f} trillion" in printed
        assert printed in text
    assert f"August 2024: ${figures['crfb_2024_08'] / 1000:.1f} trillion" in text


# ---------------------------------------------------------------------------
# deficit_financing.yaml: the spending exercise walks to the checker's answer
# ---------------------------------------------------------------------------


def test_the_spending_exercise_prints_what_the_simple_multiplier_does():
    exercise = next(e for e in LOADER.load("deficit_financing").exercises if e.id == "deficit_ug_ex1")
    text = _text(exercise)
    model = SimpleMultiplierAdapter()

    # What the prompt tells a student about the model.
    assert f"A year later {model.multiplier_decay:.0%} of an effect is left" in text
    assert f"shrinks by another {1 - model.monetary_offset:.0%} with every year" in text
    assert f"brings in {100 * model.marginal_tax_rate:.0f} cents of revenue" in text
    # CBO's table, as the calculation reads it.
    assert f"about {100 * published('output_quarter_1'):.0f} cents to output in the quarter" in text
    over_two_years = sum(published(f"output_quarter_{quarter}") for quarter in range(1, 9))
    assert f"only about {100 * over_two_years:.0f} cents" in text

    # The hints, at the sliders' first settings.
    first = {parameter.name: float(parameter.default) for parameter in exercise.parameters}
    assert first == {"annual_change_billions": 100.0, "multiplier": 1.0}
    answer = RelativeValidator()._compute_model_answer(exercise.validation, first)
    cost = sum(100.0 * 1.02**year for year in range(10))
    output = sum(
        model.monetary_offset**year
        * sum(100.0 * 1.02**spent * model.multiplier_decay ** (year - spent) for spent in range(year + 1))
        for year in range(10)
    )
    assert f"is about ${cost:,.0f}B" in text
    assert f"adds up to about ${round(output, -1):,.0f}B" in text
    revenue = cost - answer
    assert revenue == pytest.approx(output * model.marginal_tax_rate, rel=0.001)
    assert f"brings in about ${round(revenue, -1):,.0f}B" in text
    assert f"leaves about ${cost - round(revenue, -1):,.0f}B" in text
    assert answer == pytest.approx(cost - round(revenue, -1), rel=exercise.validation.tolerance / 5)
    assert f"covers about {revenue / cost:.0%} of the cost" in text
