"""The order of the income tax: the rates, then the minimum tax, then the credits.

Most credits can only lower the tax that the rates give (26 U.S.C. 26(a)), and the minimum
tax is what a family owes when it is higher than that tax (26 U.S.C. 55(a)). So a change of
the rates has to be in the tax before either is worked out. The plan and its outcome are in
``planning/lanes/REVIEW_rates_before_credits.md``.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fiscal_model.amt_on_rate_changes import share_after_amt
from fiscal_model.microsim.population import without_dependents
from fiscal_model.microsim.year_law import calculator_in, households_in
from fiscal_model.salt_itemizers import STATUSES
from fiscal_model.validation.public_limitations import public_limitations_for

#: The amounts below are those of CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")

METHODS = " ".join(
    (Path(__file__).resolve().parents[1] / "docs" / "METHODOLOGY.md")
    .read_text(encoding="utf-8")
    .split()
)
YEAR = 2026
FIVE_POINTS_LESS = {"income_rate_change": -0.05}
MORE_AT_THE_TOP = {"income_rate_change": 0.026, "income_rate_change_threshold": 476_373.0}


def _couple(**amounts: float) -> pd.DataFrame:
    """Two people of 40 on one return. The standard deduction is $32,200."""
    row = {"id": 1, "weight": 1.0, "wages": 0.0, "married": 1, "children": 0}
    row |= {"age_head": 40, "age_spouse": 40, **amounts}
    row["agi"] = row["wages"] + row.get("capital_gains", 0.0)
    return pd.DataFrame([row])


def _change(families: pd.DataFrame, reform: dict, column: str = "final_tax") -> np.ndarray:
    before = calculator_in(YEAR).calculate(families)[column]
    after = calculator_in(YEAR).apply_reform(families, reform)[column]
    return (after - before).to_numpy()


@pytest.mark.parametrize(
    ("couple", "saved"),
    [
        # Five points of the $67,800 that are taxed. Neither credits nor the minimum tax matter.
        (_couple(wages=100_000.0), 3_390.0),
        # The regular tax is $73,468 and would fall by $18,390. The minimum tax is $67,854: 26%
        # of $244,500 and 28% of $15,300.
        (_couple(wages=400_000.0), 73_468.0 - 67_854.0),
        # The tax is $780 today, and the child credit covers it either way.
        (_couple(wages=40_000.0, children=2), 0.0),
    ],
    ids=["neither", "minimum tax", "child credit"],
)
def test_what_three_couples_save_when_every_rate_falls_by_five_points(couple, saved):
    assert _change(couple, FIVE_POINTS_LESS) == pytest.approx([-saved], abs=0.005)


def test_a_change_by_points_is_the_same_as_other_rates_in_the_brackets():
    """For every family of the household file, to the cent."""
    families = households_in(YEAR)
    today = calculator_in(YEAR)
    lower = {
        "ordinary_schedule": {
            "single": today.brackets_single,
            "married": today.brackets_mfj,
            "head": today.brackets_head,
            "rates": [rate - 0.05 for rate in today.rates_single],
        }
    }
    assert _change(families, FIVE_POINTS_LESS) == pytest.approx(_change(families, lower), abs=0.005)


def test_a_higher_rate_at_the_top_reaches_only_the_income_above_its_threshold():
    families = households_in(YEAR)
    calculator = calculator_in(YEAR)
    today = calculator.calculate(families)
    taxable = today["taxable_income"].to_numpy()
    ordinary = taxable - np.minimum(calculator.preferential_income(today), taxable)
    in_full = 0.026 * np.maximum(0.0, ordinary - MORE_AT_THE_TOP["income_rate_change_threshold"])
    change = _change(families, MORE_AT_THE_TOP)
    assert not change[in_full == 0].any()
    # Whoever owes the minimum tax pays less than the full rise, and nobody pays more.
    assert (change >= 0).all() and (change <= in_full + 0.005).all()
    less = in_full - change > 0.005
    on_the_minimum_tax = (today["amt_tax"] > today["income_tax_before_credits"]).to_numpy()
    assert less.any() and on_the_minimum_tax[less].all()


def test_two_changes_are_added_up_before_the_minimum_tax_is_compared():
    """A couple with $1 million. The cut alone would bring it to the minimum tax."""
    couple = _couple(wages=1_000_000.0)
    cut = _change(couple, FIVE_POINTS_LESS)
    assert cut == pytest.approx([235_854.0 - 280_250.5], abs=0.005)
    both = _change(couple, {"ordinary_rate_changes": ((0.0, -0.05), (400_000.0, 0.026))})
    assert both == pytest.approx([-0.05 * 967_800 + 0.026 * 567_800], abs=0.005)


def test_no_rate_goes_below_zero():
    """The couple is in the brackets of 10% and 12%, and owes $7,640 today."""
    assert _change(_couple(wages=100_000.0), {"income_rate_change": -0.15}) == pytest.approx(
        [-7_640.0], abs=0.005
    )


def test_a_change_of_the_rates_on_gains_comes_before_the_credits():
    """Most of the $107,800 that are taxed is in the 0% bracket. The 15% rate takes about $1,340
    from the rest, and the child credit of $4,400 covers that today."""
    couple = _couple(capital_gains=140_000.0, children=2)
    today = calculator_in(YEAR).calculate(couple)["income_tax_before_credits"].iloc[0]
    assert today == pytest.approx(1_340.0, abs=5.0)
    assert _change(couple, {"capital_gains_rate_change": 0.05}) == pytest.approx(
        [today + 0.05 * 107_800 - 4_400.0], abs=0.005
    )


def test_a_change_of_the_rates_on_gains_is_part_of_the_minimum_tax():
    """That tax takes gains at the same rates, so a couple who owes it pays the change too."""
    couple = _couple(wages=400_000.0, capital_gains=100_000.0)
    with_both = {**FIVE_POINTS_LESS, "capital_gains_rate_change": 0.05}
    owed = calculator_in(YEAR).apply_reform(couple, FIVE_POINTS_LESS)
    assert owed["amt_tax"].iloc[0] > owed["income_tax_before_credits"].iloc[0]
    without = _change(couple, FIVE_POINTS_LESS)
    assert _change(couple, with_both) - without == pytest.approx([5_000.0])


@pytest.mark.parametrize(
    "surtax",
    [
        {"income_rate_change": 0.01, "income_rate_change_base": "agi"},
        {"income_surtax_steps": ((0.01, 0.0, 0.0),)},
    ],
)
def test_no_credit_lowers_a_surtax(surtax):
    assert _change(_couple(wages=40_000.0, children=2), surtax) == pytest.approx([400.0])


def test_a_surtax_comes_on_top_of_the_minimum_tax_too():
    surtax = {"income_surtax_steps": ((0.01, 0.0, 0.0),)}
    change = _change(_couple(wages=400_000.0), {**FIVE_POINTS_LESS, **surtax})
    assert change == pytest.approx([67_854.0 - 73_468.0 + 4_000.0], abs=0.005)


def test_the_limit_on_deductions_in_the_top_bracket_keeps_its_income():
    """It starts where the 37% bracket starts, whatever a proposal does to the rates."""
    couple = _couple(wages=1_500_000.0, itemized_deductions=200_000.0)
    lost = calculator_in(YEAR).apply_reform(couple, MORE_AT_THE_TOP)["share_of_deduction_lost"]
    assert lost.iloc[0] == pytest.approx(2 / 37)
    assert _change(couple, MORE_AT_THE_TOP, "deduction") == pytest.approx([0.0])


def test_the_calculator_forgets_a_change():
    calculator = calculator_in(YEAR)
    couple = _couple(wages=400_000.0)
    calculator.apply_reform(couple, {**FIVE_POINTS_LESS, "capital_gains_rate_change": 0.05})
    assert calculator.ordinary_rate_changes == ()
    assert calculator.gains_rate_change is None
    assert calculator.calculate(couple)["final_tax"].iloc[0] == pytest.approx(73_468.0)


# --- what the documents and the pages say --------------------------------------------------------


def _parts_of(points: float, threshold: float) -> tuple[float, float, float, float]:
    """In $B for 2026 on the file's families: what the points take from the regular tax, what is
    left after the minimum tax and after the credits, and the score's share for the minimum tax."""
    families = without_dependents(households_in(YEAR))
    rules = {"income_rate_change": points, "income_rate_change_threshold": threshold}
    totals = []
    for calculator, reform in ((calculator_in(YEAR), {}), (calculator_in(YEAR), rules)):
        after = calculator.apply_reform(families, reform)
        higher = np.maximum(after["income_tax_before_credits"], after["amt_tax"])
        columns = (after["income_tax_before_credits"], higher, after["final_tax"])
        totals.append([float((column * families["weight"]).sum() / 1e9) for column in columns])
    regular, with_minimum_tax, final = (new - old for old, new in zip(*totals, strict=True))
    everybody = dict.fromkeys(STATUSES, threshold)
    in_score = share_after_amt("cbo_feb_2026", YEAR, [(points, everybody)])
    return regular, with_minimum_tax, final, in_score


def test_the_minimum_tax_takes_about_as_much_in_the_file_as_in_the_score():
    """Two calculations on different data. The score's is on the IRS's tables of returns."""
    every_rate, middle = _parts_of(-0.05, 0.0), _parts_of(-0.02, 59_547.0)
    in_file = [1 - higher / regular for regular, higher, _, _ in (every_rate, middle)]
    in_score = [1 - parts[3] for parts in (every_rate, middle)]
    assert in_file == pytest.approx([0.146, 0.027], abs=0.0005)
    assert in_score == pytest.approx([0.147, 0.021], abs=0.0005)
    assert (
        f"the AMT takes {in_file[0]:.1%} of the five-point cut there and {in_score[0]:.1%} here, "
        f"and {in_file[1]:.1%} and {in_score[1]:.1%} of the two-point cut."
    ) in METHODS


def test_the_child_credit_loses_little_to_a_lower_tax():
    _, before_credits, final, _ = _parts_of(-0.05, 0.0)
    lost = f"${final - before_credits:.1f}B"
    assert lost == "$1.8B"
    assert f"the child credit loses {lost} that way to the five-point cut in 2026" in METHODS
    on_the_page = f"the child credit loses {lost} that way in 2026, out of a cut of ${-final:.0f}B."
    assert any(on_the_page in line for line in public_limitations_for("across-the-board-rate-cut-5pp"))
    _, before_credits, final, _ = _parts_of(-0.02, 59_547.0)
    assert final == pytest.approx(before_credits, abs=0.005)
    assert "and nothing to the two-point cut." in METHODS
    assert any(
        "the child credit loses nothing that way" in line
        for line in public_limitations_for("middle-class-rate-cut-2pp")
    )


def test_the_methods_document_works_the_two_couples_out():
    regular = 73_468
    assert f"Their regular tax falls from ${regular:,} to ${regular - 18_390:,}." in METHODS
    assert "The minimum tax is $67,854 either way, so they save $5,614." in METHODS
    assert "what is left of it is paid out up to $3,400. They save nothing." in METHODS
    couple = _couple(wages=40_000.0, children=2)
    for reform in ({}, FIVE_POINTS_LESS):
        after = calculator_in(YEAR).apply_reform(couple, reform).iloc[0]
        assert -after["final_tax"] - after["eitc_value"] == pytest.approx(3_400.0)
