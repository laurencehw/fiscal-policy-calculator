"""What ``docs/METHODOLOGY.md`` says about economic feedback, held to the calculation."""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pytest

from fiscal_model import economic_feedback as feedback
from fiscal_model.economic_feedback import Proposal, published, worked_out
from fiscal_model.scoring_engine import FiscalPolicyScorer
from fiscal_model.supply_channel import yearly_wear
from fiscal_model.validation.feedback_checks import feedback_checks

ROOT = Path(__file__).parents[1]
METHODOLOGY = ROOT / "docs" / "METHODOLOGY.md"


@pytest.fixture(scope="module")
def document() -> str:
    return " ".join(METHODOLOGY.read_text(encoding="utf-8").replace("\\$", "$").split())


@pytest.fixture(scope="module")
def chapter(document: str) -> str:
    start = document.index("## Dynamic Scoring ")
    return document[start : document.index("## Distributional Analysis ", start)]


@pytest.fixture(scope="module")
def economy() -> feedback.Economy:
    return feedback.economy_of(FiscalPolicyScorer(start_year=2026).baseline)


def _dollars_of_output(economy: feedback.Economy, spent: np.ndarray) -> list[str]:
    """Output from demand for each dollar, as the chapter prints it."""
    nothing = np.zeros(len(spent))
    answer = feedback.work_through(economy, Proposal(spent, spent, nothing, nothing))
    return [f"${abs(value):.2f}" for value in answer.output_from_demand / 100 * economy.gdp]


def test_the_parts_that_are_spent(chapter):
    by_third = [published(f"spent_{third}_third") for third in ("lowest", "middle", "top")]
    assert f"| Goods and services the government buys | {published('spent_purchases'):.2f} |" in chapter
    assert "top third by income | {:.2f}, {:.2f} and {:.2f} |".format(*by_third) in chapter
    assert f"| A change for people of every income | {published('spent_broad'):.2f} |" in chapter
    assert f"| Benefits and subsidies | {published('spent_benefits'):.2f} |" in chapter
    assert f"| Help with insurance premiums | {published('spent_premium_help'):.2f} |" in chapter
    assert f"| Payments to health providers | {published('spent_providers'):.2f} |" in chapter
    assert f"a change that reaches people of every income the {published('spent_broad'):.2f}." in chapter


def test_the_path_of_a_dollar(chapter, economy):
    path = feedback.output_by_quarter()
    assert (
        f"adds ${path[0]:.2f} to output in the quarter it is spent, and ${path[1]:.2f} and "
        f"${path[2]:.2f} in the next two"
    ) in chapter
    late = -path[3:]
    assert (len(late), late.min() > 0) == (5, True)
    assert f"takes away between ${late.min():.2f} and ${late.max():.2f} in each" in chapter
    assert list(feedback.demand_weights()) == [1.0, 1.0, 0.75, 0.50, 0.25]
    assert "in full in the first two years, then at 75%, 50% and 25%, and not at all after the fifth" in chapter

    once = _dollars_of_output(economy, np.array([1.0] + [0.0] * 9))
    assert (
        f"adds {once[0]} to output in that year and takes away {once[1]} and {once[2]} in the two after it"
    ) in chapter
    always = _dollars_of_output(economy, np.ones(10))
    assert (
        "A dollar spent every year adds {}, {}, {}, {} and {} in years one to five.".format(*always[:5])
    ) in chapter


def test_the_step_on_work(chapter):
    tenths = [published(f"work_tenth_{tenth}") for tenth in range(1, 11)]
    assert sorted(tenths, reverse=True) == tenths
    assert len(set(tenths[6:])) == 1 < len(set(tenths[5:]))
    assert (
        f"is {tenths[0]:.2f} for main earners in the lowest tenth by earnings and falls to "
        f"{tenths[-1]:.2f} from the seventh tenth on. For second earners it is "
        f"{published('work_second_earner'):.2f}"
    ) in chapter
    assert f"− {-published('work_income'):.2f} × change in income after tax" in chapter
    assert published("work_years") == 3
    assert "over three years, a third in each" in chapter
    assert f"One percent more hours is {published('output_from_hours')}% more output" in chapter
    assert published("jobs_from_hours") == 0.75
    assert "three quarters of the added hours come from people who join the workforce" in chapter
    assert f"CBO's own number, {published('law_of_2017_hours')}% of hours" in chapter


def test_the_step_on_interest_rates(chapter):
    assert (
        f"normal_rate = {published('normal_rate_from_debt')} × added debt in percent of GDP + "
        f"{feedback.rate_from_hours():.2f} × hours_pct"
    ) in chapter
    assert published("funds_rate_step") == 1 / 5
    assert published("funds_rate_from_unemployment") == 1
    assert "moves a fifth of the way toward (normal_rate − change in unemployment) in a quarter" in chapter
    assert f"bill_rate = {published('bill_from_funds_rate')} × funds_rate" in chapter
    assert feedback.YEARS_AHEAD == 10
    assert (
        "average of the bill rate over the next ten years + "
        f"{published('long_rate_from_debt')} × added debt in percent of GDP"
    ) in chapter
    assert f"unemployment = −{-worked_out('unemployment_from_output'):.2f} × output from demand" in chapter


def test_the_step_on_capital(chapter, economy):
    assert f"falls by {-published('investment_from_long_rate')}% for each point on the 10-year rate" in chapter
    speed, wear = 100 * (economy.growth + yearly_wear()), 100 * yearly_wear()
    assert (
        f"covers {speed:.1f}% of its distance to the new investment, which is what wears out "
        f"({wear:.1f}%) and what growth asks for ({speed - wear:.1f}%)"
    ) in chapter
    assert f"One percent less capital is {published('output_from_capital')}% less output" in chapter


def test_the_step_on_the_budget(chapter):
    cents = 100 * feedback.feedback_per_dollar()
    assert f"revenue_feedback = {cents / 100:.3f} × change in output" in chapter
    first, second = (100 * feedback.feedback_by_rule(rule) for rule in ("labor_force_rule", "productivity_rule"))
    assert f"**{cents:.1f} cents a dollar.**" in chapter
    assert f"The first gives {first:.1f} cents and the second {second:.1f}." in chapter
    share = 100 * feedback.refinanced_since()
    assert (
        f"is {share[0]:.0f}% of the debt in the first year, {share[4]:.0f}% in the fifth and "
        f"{share[9]:.0f}% in the tenth"
    ) in chapter
    rate = worked_out("interest_on_added_debt")
    assert f"interest_on_added_debt = {rate:.1f}% a year on the added debt" in chapter
    assert f"**{rate:.1f}%** is what CBO's own scenarios" in chapter


def test_the_estimate_for_tariffs(chapter):
    assert f"output is {-published('tariffs_output')}% lower in 2035" in chapter
    assert (
        f"takes back ${published('tariffs_economy'):.0f}B of the "
        f"${published('tariffs_primary_saving') / 1000:.1f} trillion"
    ) in chapter


def _shown(value: float, unit: str) -> str:
    if unit == "$B":
        return f"{'-' if value < 0 else ''}${abs(value):,.0f}B"
    return f"{value:.1f}%" if unit == "%" else f"{value:.2f} points"


def test_the_three_checks_are_printed_as_they_came_out(document, chapter):
    rows = re.findall(r"\| ([^|]*) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|", METHODOLOGY.read_text(encoding="utf-8").replace("\\$", "$"))
    printed = [tuple(cell.strip() for cell in row[1:]) for row in rows]
    gaps = []
    for check in feedback_checks():
        assert f"| [{check.law}]({check.url}), {check.years} |" in chapter
        for line in check.lines:
            assert (line.what, _shown(line.cbo, line.unit), _shown(line.here, line.unit)) in printed
        both = check.lines[2]
        assert both.what == "Added to the deficit by both"
        assert np.sign(both.cbo) == np.sign(both.here)
        gaps.append(abs(both.here / both.cbo - 1))
    assert f"its amounts are {100 * min(gaps):.0f}% to {100 * max(gaps):.0f}% off" in document


def test_the_table_of_parameters(document):
    path = feedback.output_by_quarter()
    assert f"over two years | {path[0]:.2f} and {path.sum():.2f} |" in document
    later = published("normal_rate_from_debt") * published("bill_from_funds_rate") + published("long_rate_from_debt")
    assert f"| {later:.3f} points, once short-term rates have followed |" in document
    share = 100 * feedback.refinanced_since()
    assert f"| {share[0]:.0f}% in the first year, {share[9]:.0f}% in the tenth |" in document
    assert f"| Federal budget per dollar of output | {100 * feedback.feedback_per_dollar():.1f} cents |" in document
    assert f"| Interest on the added debt | {worked_out('interest_on_added_debt'):.1f}% a year |" in document


def test_the_readme_has_the_same_figures():
    readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").replace("\\$", "$").split())
    path = feedback.output_by_quarter()
    assert f"| ${path[0]:.2f} in the quarter it is spent, ${path.sum():.2f} over two years |" in readme
    lowest, highest = (published(f"work_tenth_{tenth}") for tenth in (1, 10))
    assert f"| {lowest:.2f}% to {highest:.2f}% more for 1% more of what a worker keeps" in readme
    assert f"| {100 * published('normal_rate_from_debt'):.1f} basis points for each point of GDP" in readme
    assert f"| {100 * feedback.feedback_per_dollar():.0f} cents |" in readme

    gaps = [f"{100 * abs(check.lines[2].here / check.lines[2].cbo - 1):.0f}%" for check in feedback_checks()]
    assert f"every line has the right sign, but what the economy does to the deficit is {gaps[0]}, {gaps[1]} and {gaps[2]} away" in readme
    assert all(np.sign(line.cbo) == np.sign(line.here) for check in feedback_checks() for line in check.lines)

    index = json.loads((ROOT / "site_data" / "presets" / "index.json").read_text(encoding="utf-8"))
    pages = [
        json.loads((ROOT / "site_data" / "presets" / f"{row['id']}.json").read_text(encoding="utf-8"))
        for row in index["presets"]
    ]
    unknown = sum(page["dynamic"]["dynamic_assumptions"]["work_from"] == "not_counted" for page in pages)
    assert f"On {unknown} of the {len(pages)} pages the calculator can't work out" in readme
