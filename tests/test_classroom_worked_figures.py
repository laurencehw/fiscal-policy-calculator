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

import pytest

from classroom.engine import AssignmentLoader, RelativeValidator
from fiscal_model.behavioral_weight import BELOW_THE_TOP, IncomeAbove, income_above, ssg_weight
from fiscal_model.data.irs_soi import FILING_STATUSES, IRSSOIData
from fiscal_model.tcja import part_cost

SOI_YEAR = 2023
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


def _groups(threshold: float) -> tuple[IncomeAbove, IncomeAbove]:
    """The people above ``threshold``: in the top bracket, and below it."""
    key = tuple(sorted((status, float(threshold)) for status in FILING_STATUSES))
    groups = income_above(key, "taxable_income", SOI_YEAR)
    assert groups is not None
    return groups


def _weight(threshold: float) -> float:
    weight = ssg_weight(
        {status: float(threshold) for status in FILING_STATUSES}, "taxable_income", SOI_YEAR
    )
    assert weight is not None
    return weight


def _kept(group: IncomeAbove) -> float:
    return group.marginal_rate / (1.0 - group.marginal_rate)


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

    from fiscal_model.policies import PolicyType, TaxPolicy
    from fiscal_model.scoring import FiscalPolicyScorer

    result = FiscalPolicyScorer(start_year=2026).score_policy(
        TaxPolicy(
            name="whole base",
            description="the same change on all income",
            policy_type=PolicyType.INCOME_TAX,
            rate_change=0.02,
            affected_income_threshold=400_000,
            ordinary_income_base=False,
            start_year=2026,
        )
    )
    ordinary_share = _static(0.02, 400_000) / result.total_static_cost
    # The growth is that of the tax years, before the last of them is paid for.
    growth = float(result.tax_year_revenue_effect.sum()) / by_hand
    assert f"about {ordinary_share:.0%} of the taxable income above $400,000" in text
    assert f"about {growth - 1:.0%} higher" in text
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
    top, below = _groups(400_000)
    both = top.above + below.above
    assert f"${top.income:,.0f} billion of income, τ = {top.marginal_rate:.3f}" in text
    # The prompt rounds $1,015.5 billion up.
    assert below.income == pytest.approx(1016, abs=0.6)
    assert f"$1,016 billion of income, τ = {below.marginal_rate:.3f}" in text
    assert f"income of both above $400,000: ${both:,.0f} billion" in text
    line = (
        f"weight = ({_kept(top):.3f} × {top.income:,.0f} "
        f"+ {BELOW_THE_TOP:.2f} × {_kept(below):.3f} × 1,016) / {both:,.0f} = {_weight(400_000):.3f}"
    )
    assert line in text
    # Above a million everybody is in the top bracket, and the paper's formula is enough.
    alone, nobody = _groups(1_000_000)
    assert nobody.income == 0.0
    assert f"τ = {alone.marginal_rate:.3f}, a = {alone.income / alone.above:.3f}" in text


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
    a = top.income / top.above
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
    # The hint walks to "about $433B"; the checker accepts 5 percent either way.
    assert "leaves about $433B" in text
    assert abs(433 + answer) <= 0.01 * abs(answer)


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
    assert first_point == pytest.approx(1389, abs=1)
    assert "The first point off every rate costs about $1,389 billion over 2026-2035" in text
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
    assert 3 < view.debt_service / view.feedback < 4
    assert "more than three times as large" in text

    def added_revenue(growth: float) -> float:
        return sum(
            0.25 * gdp * ((1 + growth) ** (i + 1) - 1)
            for i, gdp in enumerate(float(x) for x in baseline.nominal_gdp)
        )

    assert added_revenue(0.0065) < cost < added_revenue(0.0075)
    assert "about 0.7 percentage points higher in every one of the ten years" in text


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
