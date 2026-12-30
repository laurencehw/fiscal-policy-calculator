"""How much of a rate change people's response gives back.

``planning/lanes/SSG_bracket_behavioural_offset.md`` section 4 registered the first of
these checks: the weight reads no scorecard target and types in no rate, a $0 floor gives
``a = 1``, the weight rises from the all-brackets case to the $400K case, and every policy
outside a plain income-tax rate change keeps 0.5. Since December 2026 only people in the
top bracket respond with the policy's elasticity
(``planning/lanes/REVIEW_income_tax_timing.md``), and the people are the returns behind
the base, year by year (``planning/lanes/REVIEW_income_above_threshold.md``).
"""

from __future__ import annotations

import ast
import inspect
import re
from pathlib import Path

import pytest

from fiscal_model import behavioral_weight
from fiscal_model.behavioral_weight import (
    BELOW_THE_TOP,
    LEGACY_WEIGHT,
    OTHER_ELASTICITY,
    TOP_BRACKET_ELASTICITY,
    income_above,
    top_bracket,
)
from fiscal_model.data.irs_soi import FILING_STATUSES, IRSSOIData
from fiscal_model.income_classes import law_in
from fiscal_model.policies import PolicyType, TaxPolicy
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.ui.formatting import format_money

SOI_YEAR = 2023
#: The brackets of the tables' own year.
LAW = law_in("cbo_feb_2026", SOI_YEAR)


def _ten_year_weight(floor: float) -> float:
    """The weight over 2026 to 2035, from what a run loses of one more point."""
    policy = _tax(affected_income_threshold=floor, start_year=2026)
    years = FiscalPolicyScorer(start_year=2026).score_policy(policy, dynamic=False).tax_years
    return float(years.response.sum() / years.static.sum() / policy.taxable_income_elasticity)


def _uniform(floor: float) -> dict[str, float]:
    return {status: floor for status in FILING_STATUSES}


def _key(floors: dict[str, float]) -> tuple[tuple[str, float], ...]:
    return tuple(sorted(floors.items()))


def _groups(floor: float):
    classes = IRSSOIData().get_bracket_distribution_by_status(SOI_YEAR)
    groups = income_above(classes, _key(_uniform(floor)), "taxable_income", LAW)
    assert groups is not None
    return groups


def test_a_zero_floor_gives_a_equal_to_one():
    for group in _groups(0.0):
        assert group.income / group.above == pytest.approx(1.0)
        assert 0.0 < group.marginal_rate < 0.5


def test_the_two_groups_are_everybody_above_the_floor():
    """They split at the top bracket and add up to the IRS table's income."""
    in_top, below = _groups(0.0)
    split = IRSSOIData().get_bracket_distribution_by_status(SOI_YEAR)
    in_table = sum(bracket.taxable_income for status in split.values() for bracket in status)
    assert in_top.income + below.income == pytest.approx(in_table, rel=1e-9)
    floors, rate = top_bracket(LAW, "taxable_income")
    assert in_top.marginal_rate == pytest.approx(rate)
    assert below.marginal_rate < 0.25 < rate
    # From the top bracket's highest floor up nobody is left in the second group.
    assert _groups(max(floors.values()))[1].income == 0.0


@pytest.mark.usefixtures("february_2026")
def test_the_weight_rises_from_all_brackets_to_the_top():
    broad, middle, top, million = (
        _ten_year_weight(floor) for floor in (0.0, 50_000.0, 400_000.0, 1_000_000.0)
    )
    assert broad < middle < LEGACY_WEIGHT < top < million
    # While everybody responded like people at the top they were 0.345, 0.670, 0.962 and
    # 0.904 (planning/lanes/REVIEW_income_tax_timing.md). Read from the IRS's classes of
    # income for 2023 they were 0.169, 0.270, 0.739 and 0.904, and 0.147, 0.247, 0.745 and 0.919
    # on returns whose incomes all grew at one rate.
    assert (broad, middle, top, million) == pytest.approx((0.150, 0.251, 0.760, 0.943), abs=0.001)


def test_people_below_the_top_bracket_count_at_their_own_elasticity():
    assert TOP_BRACKET_ELASTICITY == TaxPolicy.taxable_income_elasticity
    assert BELOW_THE_TOP * TOP_BRACKET_ELASTICITY == pytest.approx(OTHER_ELASTICITY)
    assert BELOW_THE_TOP == pytest.approx(0.12)


def test_the_module_reads_no_target_and_types_no_rate():
    source = inspect.getsource(behavioral_weight)
    for forbidden in ("cbo_scores", "preregistered", "CBO_SCORE_MAP", "official_10yr", "target"):
        assert forbidden not in source.split('"""', 2)[-1], forbidden
    tree = ast.parse(source)
    floats = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, float)
    }
    # 0.5 is the weight of every other income tax change, 0.25 and 0.03 the two
    # elasticities, and 0.0, 1.0 and 1e9 are units.
    assert floats <= {0.0, 0.03, 0.25, 0.5, 1.0, 1e9}, floats


def _tax(**kwargs) -> TaxPolicy:
    base = dict(
        name="t",
        description="t",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.01,
        affected_income_threshold=400_000,
    )
    base.update(kwargs)
    return TaxPolicy(**base)


def test_a_plain_income_tax_rate_change_has_a_weight_of_its_own(february_2026):
    """Outside a run it is that of the IRS tables' year. A run has one for each year."""
    policy = _tax()
    assert policy.behavioral_erosion_weight() == pytest.approx(0.726, abs=0.001)
    scorer = FiscalPolicyScorer(start_year=2026)
    by_year = [scorer.base_of_rate_change(policy, year).weight for year in (2026, 2030, 2035)]
    assert by_year == sorted(by_year)
    assert by_year[0] > policy.behavioral_erosion_weight()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"rate_change": 0.0},
        {"policy_type": PolicyType.PAYROLL_TAX},
    ],
)
def test_everything_else_keeps_the_legacy_weight(kwargs):
    assert _tax(**kwargs).behavioral_erosion_weight() == LEGACY_WEIGHT


def test_a_subclass_keeps_the_legacy_weight():
    from fiscal_model.policies import CapitalGainsPolicy

    policy = CapitalGainsPolicy(
        name="cg",
        description="cg",
        policy_type=PolicyType.CAPITAL_GAINS_TAX,
        rate_change=0.05,
        affected_income_threshold=1_000_000,
    )
    assert TaxPolicy.behavioral_erosion_weight(policy) == LEGACY_WEIGHT


def test_the_offset_is_linear_in_the_weight():
    policy = _tax()
    w = policy.behavioral_erosion_weight()
    assert policy.estimate_behavioral_offset(-100.0) == pytest.approx(-100.0 * 0.25 * w)


#: Decision 6: each moved preset names the figure 0.5 would give it. The
#: caption works that out from the scored result, so both figures move with it.
MOVED = {
    "Top Rate to 39.6% (Biden FY2025)": -554.9,
    "2-Point Rate Cut on Income Above $50K": 1486.7,
}


@pytest.mark.usefixtures("february_2026")
@pytest.mark.parametrize(("label", "before"), sorted(MOVED.items()))
def test_a_moved_preset_carries_the_caption(label, before):
    from fiscal_model.app_data import PRESET_POLICIES
    from fiscal_model.composer.composer import _build_preset_policy, _scorer_for
    from fiscal_model.ui.tabs.results_summary import behavioural_weight_caption

    matches = [name for name in PRESET_POLICIES if name.startswith(label.split(" (")[0])]
    assert matches, label
    name = matches[0]
    policy, use_real = _build_preset_policy(name, PRESET_POLICIES[name], start_year=2026)
    result = _scorer_for(policy, use_real).score_policy(policy, dynamic=False)
    caption = behavioural_weight_caption(policy, result)
    assert "Saez, Slemrod and Giertz" in caption
    assert format_money(before, escape=True) in caption
    assert format_money(float(result.total_10_year_cost), escape=True) in caption


def test_the_caption_is_silent_on_the_legacy_weight():
    from fiscal_model.ui.tabs.results_summary import behavioural_weight_caption

    policy = _tax(policy_type=PolicyType.PAYROLL_TAX)
    assert behavioural_weight_caption(policy, object()) == ""


def test_asks_reference_notes_quote_the_live_score():
    """Ask retrieves these two notes, so a figure in them is a figure it repeats.

    Both kept the pre-December-2026 weight and score of the $400,000 example
    until the income-class lane went looking for them.
    """
    from fiscal_model.baseline import APP_DEFAULT_START_YEAR
    from fiscal_model.scoring import FiscalPolicyScorer
    from fiscal_model.validation import current_evidence as ce

    knowledge = Path(behavioral_weight.__file__).parent / "assistant" / "knowledge"
    note = (knowledge / "eti_literature.md").read_text(encoding="utf-8")
    definitions = (knowledge / "key_definitions.md").read_text(encoding="utf-8")

    policy = _tax(rate_change=0.026, start_year=APP_DEFAULT_START_YEAR)
    result = FiscalPolicyScorer(start_year=APP_DEFAULT_START_YEAR).score_policy(policy)
    static = float(sum(result.static_revenue_effect))
    net = -float(sum(result.final_deficit_effect))
    share = 1.0 - net / static

    def quoted(pattern: str) -> float:
        match = re.search(pattern, note)
        assert match, pattern
        return float(match.group(1))

    assert quoted(r"Static effect: about \*\*-\\\$(\d+)B") == pytest.approx(static, abs=5.0)
    assert quoted(r"Weight w averages ([\d.]+)") == pytest.approx(share / 0.25, abs=0.001)
    assert quoted(r"the offset is about (\d+)% of the static") == pytest.approx(100 * share, abs=0.5)
    assert quoted(r"Final: about \*\*-\\\$(\d+)B") == pytest.approx(net, abs=0.5)

    report = ce.load_evidence()
    row = next(r for r in report["out_of_sample_rows"] if r["policy_id"] == "biden_high_income_tax")
    assert quoted(r"the model gives \*\*-\\\$([\d.]+)B") == pytest.approx(-row["model"], abs=0.05)
    assert quoted(r"B\*\*, (\d+)% below") == pytest.approx(row["error"], abs=0.5)

    every, high, *top = (
        _ten_year_weight(floor)
        for floor in (0.0, 400_000.0, 600_000.0, 1_000_000.0, 2_000_000.0)
    )
    assert all(round(weight, 1) == 0.9 for weight in top), top
    for text in (note, definitions):
        assert re.search(rf"about\s+{every:.2f}\s+for\s+a\s+change\s+to\s+every\s+bracket", text)
        assert re.search(rf"about\s+{high:.2f}\s+from\s+\\\$400K", text)
        assert re.search(r"about\s+0\.9\s+from\s+\\\$600K\s+up", text)
