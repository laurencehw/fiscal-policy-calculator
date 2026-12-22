"""The dollar figures printed in the assignments are the live model's.

The hints in ``laffer_curve.yaml`` walk a student to the number the checker
expects, so a figure left behind by a model change marks a correct student
wrong. That happened when the income above $400,000 was corrected in December
2026 (``planning/lanes/REVIEW_income_class_split.md``): the text said 1.8 million
filers and $272 billion where the data say 3.8 million and $423 billion.

Every figure is recomputed here through the checker's own path, and
``test_no_other_dollar_figure_is_printed`` fails on one that is not.
"""

from __future__ import annotations

import re

import pytest

from classroom.engine import AssignmentLoader, RelativeValidator
from fiscal_model.behavioral_weight import ssg_terms
from fiscal_model.data.irs_soi import FILING_STATUSES, IRSSOIData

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


def _terms(threshold: float) -> tuple[float, float, float]:
    key = tuple(sorted((status, float(threshold)) for status in FILING_STATUSES))
    tau, a = ssg_terms(key, "taxable_income", SOI_YEAR)
    return tau, a, tau / (1.0 - tau) * a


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

    whole_base = -FiscalPolicyScorer(start_year=2026).score_policy(
        TaxPolicy(
            name="whole base",
            description="the same change on all income",
            policy_type=PolicyType.INCOME_TAX,
            rate_change=0.02,
            affected_income_threshold=400_000,
            ordinary_income_base=False,
            start_year=2026,
        )
    ).total_static_cost
    ordinary_share = -_static(0.02, 400_000) / whole_base
    growth = whole_base / by_hand
    assert f"about {ordinary_share:.0%} of the taxable income above $400,000" in text
    assert f"about {growth - 1:.0%} higher" in text


@pytest.mark.parametrize("threshold", [200_000, 400_000, 1_000_000])
def test_the_response_exercise_prints_the_models_weights_and_scores(threshold):
    text = _text(LAFFER["laffer_ug_ex2"])
    tau, a, weight = _terms(threshold)
    static, net = _static(0.02, threshold), _net(0.02, threshold)
    assert f"τ = {tau:.3f}" in text
    assert f"a = {a:.3f}" in text
    assert f"{weight:.3f}" in text
    assert f"{1 - net / static:.1%}" in text
    assert _printed(static) in text
    assert _printed(net) in text


def test_the_response_exercise_prints_the_models_offsets():
    text = _text(LAFFER["laffer_ug_ex2"])
    static = _static(0.02, 400_000)
    for eti in (0.25, 0.40, 1.0):
        offset = _net(0.02, 400_000, eti) - static
        assert _printed(offset) in text
        assert f"{-offset / static:.1%}" in text
    assert f"raises only {_money(_net(0.02, 400_000, 1.0))}" in text
    assert f"an ETI of about {1 / _terms(400_000)[2]:.2f}" in text


def test_the_graduate_exercise_prints_the_models_figures():
    text = _text(LAFFER["laffer_grad_ex1"])
    for rate in (0.01, 0.05, 0.10):
        assert _printed(_static(rate, 400_000)) in text
        assert _printed(_net(rate, 400_000)) in text
    _tau, a, _weight = _terms(400_000)
    assert f"a = {a:.3f}" in text
    assert f"{1 / (1 + a * 0.25):.1%}" in text
    a_million = _terms(1_000_000)[1]
    assert f"a = {a_million:.3f}, which gives {1 / (1 + a_million * 0.25):.1%}" in text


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
    # The hint walks to "about $420B"; the checker accepts 5 percent either way.
    assert "leaves about $420B" in text
    assert abs(420 + answer) <= 0.05 * abs(answer)
