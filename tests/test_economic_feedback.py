"""What a proposal does to the economy, and what that does to the budget."""

from __future__ import annotations

import csv
import importlib.util
import os
import re
from pathlib import Path

import numpy as np
import pytest

from fiscal_model import economic_feedback as feedback
from fiscal_model.cbo_baseline_data import budget_tables, economic_tables
from fiscal_model.edition import EDITIONS
from fiscal_model.validation.feedback_checks import feedback_checks

ROOT = Path(__file__).resolve().parents[1]
YEARS = list(range(2026, 2036))
NOTHING = np.zeros(10)
EVEN = np.full(10, 100.0)


@pytest.fixture(scope="module")
def script():
    path = ROOT / "scripts" / "build_feedback_inputs.py"
    spec = importlib.util.spec_from_file_location("build_feedback_inputs", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def economy() -> feedback.Economy:
    budget, output = (tables()["cbo_feb_2026"] for tables in (budget_tables, economic_tables))
    real = np.array([output["real_gdp"][year] for year in YEARS])
    return feedback.Economy(
        gdp=np.array([output["nominal_gdp"][year] for year in YEARS]),
        debt=np.array([budget["debt_held_by_public"][year] for year in YEARS]),
        opening_debt=budget["debt_held_by_public"][2025],
        labor_force=feedback.people("labor_force", "cbo_feb_2026", YEARS),
        employment=feedback.people("employment", "cbo_feb_2026", YEARS),
        growth=float(np.mean(real[1:] / real[:-1] - 1.0)),
    )


def proposal(deficit=NOTHING, spent=0.0, hours=NOTHING, output=NOTHING, own=None):
    return feedback.Proposal(deficit, spent * deficit, hours, output, own)


# --- the sources -----------------------------------------------------------------------


def test_every_printed_number_has_its_document_and_page():
    with feedback.PUBLISHED_FILE.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len({row["name"] for row in rows}) == len(rows)
    for row in rows:
        assert all(row.values()), row["name"]
        assert re.match(r"https://((www\.)?cbo\.gov|github\.com/US-CBO)/", row["url"]), row["name"]


def test_every_name_the_code_asks_for_is_in_the_table():
    asked = set()
    for path in (ROOT / "fiscal_model").rglob("*.py"):
        asked |= set(re.findall(r'\bpublished\("([a-z_0-9]+)"\)', path.read_text(encoding="utf-8")))
    assert len(asked) > 15
    for name in asked:
        feedback.published(name)


def test_the_file_is_what_cbos_data_gives(script):
    """Set FEEDBACK_SOURCES_DIR to a folder with the five files to run this."""
    folder = os.environ.get("FEEDBACK_SOURCES_DIR")
    if not folder:
        pytest.skip("the source files are not in the repository")
    assert script.main(["--check", "--source-dir", folder]) == 0


def test_every_edition_has_its_workers(script):
    """A new projection needs its month in the script before the site can run on it."""
    assert set(script.PROJECTIONS) == set(EDITIONS)
    for edition in EDITIONS:
        force, jobs = (feedback.people(name, edition, YEARS) for name in ("labor_force", "employment"))
        assert np.all((force > 165) & (force < 185))
        assert np.all((jobs / force > 0.94) & (jobs / force < 0.97))


# --- the steps, one at a time ----------------------------------------------------------


def test_a_dollar_of_output_brings_17_and_a_half_cents():
    """The two rules of thumb give 16.6 and 18.3 cents."""
    assert feedback.feedback_per_dollar() == pytest.approx(0.174, abs=0.001)


def test_higher_rates_cost_what_cbo_says_they_cost():
    """0.1 point more on every rate gives CBO's own amounts back, year by year."""
    debt = budget_tables()["cbo_feb_2026"]["debt_held_by_public"]
    years = range(2026, 2037)
    average = np.array([(debt[year - 1] + debt[year]) / 2 for year in years])
    cost = feedback._cost_of_new_rates(np.full(11, 0.1), average)
    assert cost == pytest.approx([feedback.published(f"rates_up_{year}") for year in years])


def test_a_point_of_debt_adds_almost_two_basis_points_in_the_long_run():
    """The working paper says so on p. 31."""
    quarters = 200
    _, bill, long_rate = feedback._interest_rates(
        np.ones(quarters + 40), np.zeros(quarters + 40), np.zeros(quarters + 40), quarters
    )
    assert bill[-1] == pytest.approx(0.015 * 0.935)
    assert long_rate[-1] == pytest.approx(0.019, abs=0.0001)


def test_demand_counts_for_five_years(economy):
    answer = feedback.work_through(economy, proposal(EVEN, spent=1.0))
    demand = answer.output_from_demand
    assert demand[0] == pytest.approx(0.355, abs=0.001)
    assert np.all(np.diff(demand[:7]) < 0)
    # The fifth year since January ends with the first quarter of the sixth fiscal year.
    assert demand[5] > 0
    assert np.all(demand[6:] == 0)


def test_the_first_year_has_nine_months():
    """A change that starts in January pays a year's amount in three quarters."""
    flow = feedback._by_quarter(np.array([0.0, 90.0, 120.0]), first=1)
    assert flow == pytest.approx([0, 0, 0, 0, 0, 30, 30, 30, 30, 30, 30, 30])


def test_interest_on_the_added_debt_by_hand():
    """$90B in three quarters at 0.95% a quarter, half a quarter's interest on new debt."""
    quarter = 0.038 / 4
    second = 30 * quarter / 2
    third = quarter * (30 + second + 15)
    fourth = quarter * (60 + second + third + 15)
    yearly = feedback.interest_on_yearly(np.array([90.0, 0.0]))
    assert yearly[0] == pytest.approx(second + third + fourth)
    assert yearly[1] == pytest.approx((90 + yearly[0]) * ((1 + quarter) ** 4 - 1))


def test_hours_arrive_in_three_steps(economy):
    steps = feedback.in_steps(np.array([0.0, 0.9, 0.9, 0.9, 0.9, 0.0]))
    assert steps == pytest.approx([0.0, 0.3, 0.6, 0.9, 0.9, 0.6])
    answer = feedback.work_through(economy, proposal(hours=np.ones(10)))
    assert answer.output_from_work[1:] == pytest.approx(0.6)
    # The first three months of the first fiscal year are before it.
    assert answer.output_from_work[0] == pytest.approx(0.45)
    # Three quarters of the added hours are people, and nobody comes off unemployment.
    assert answer.jobs[-1] == pytest.approx(0.75 * 0.01 * economy.employment[-1])
    assert np.all(answer.unemployment == 0)


# --- the whole chain -------------------------------------------------------------------


def test_nothing_in_nothing_out(economy):
    assert all(np.all(part == 0) for part in feedback.work_through(economy, proposal()))


def test_opposite_proposals_have_opposite_answers(economy):
    """Almost: the debt is measured against an economy that is larger or smaller."""
    hours = np.linspace(-0.2, -0.6, 10)
    there = feedback.work_through(economy, proposal(EVEN, 0.42, hours))
    back = feedback.work_through(economy, proposal(-EVEN, 0.42, -hours))
    for name in feedback.Feedback._fields:
        assert getattr(there, name) == pytest.approx(-getattr(back, name), rel=0.02, abs=0.02), name


def test_twice_the_money_is_twice_the_answer(economy):
    once = feedback.work_through(economy, proposal(EVEN, 0.42))
    twice = feedback.work_through(economy, proposal(2 * EVEN, 0.42))
    for name in feedback.Feedback._fields:
        assert getattr(twice, name) == pytest.approx(2 * getattr(once, name), rel=0.01, abs=0.01), name


def test_borrowing_raises_rates_and_lowers_capital(economy):
    answer = feedback.work_through(economy, proposal(EVEN, 0.0))
    assert np.all(answer.output_from_demand == 0)
    assert np.all(answer.long_rate > 0)
    assert np.all(np.diff(answer.output_from_capital) < 0)
    assert answer.output == pytest.approx(answer.output_from_capital)
    assert np.all(answer.interest_on_existing_debt > 0)
    assert np.all(answer.revenue < 0)


def test_the_parts_of_output_add_up(economy):
    channel = np.linspace(0.0, 0.3, 10)
    answer = feedback.work_through(economy, proposal(EVEN, 0.42, np.full(10, 0.3), channel))
    parts = answer.output_from_demand + answer.output_from_work + answer.output_from_capital + channel
    assert answer.output == pytest.approx(parts)
    per_dollar = feedback.feedback_per_dollar()
    assert answer.revenue_from_own_channel == pytest.approx(per_dollar * channel / 100 * economy.gdp)
    assert answer.revenue == pytest.approx(per_dollar * answer.output / 100 * economy.gdp, rel=0.02, abs=0.2)


def test_a_late_start_leaves_the_years_before_it_alone(economy):
    """The 10-year rate moves before the money does, because investors see it coming."""
    late = np.where(np.arange(10) < 3, 0.0, 100.0)
    answer = feedback.work_through(economy, proposal(late, 0.42))
    assert np.all(answer.output_from_demand[:3] == 0)
    assert answer.output_from_demand[3] > 0.1
    assert np.all(answer.interest_on_existing_debt >= 0)


# --- tariffs ---------------------------------------------------------------------------


def test_the_tariffs_of_2025_give_cbos_estimate_back():
    """$2.5 trillion over eleven years: 0.6% less output, and $300B of it lost again."""
    gdp = economic_tables()["cbo_jan_2025"]["nominal_gdp"]
    own = feedback.tariff_estimate(
        np.full(11, -2500.0 / 11), np.array([gdp[year] for year in range(2025, 2036)])
    )
    assert own.output[-1] == pytest.approx(-0.6)
    assert own.feedback.sum() == pytest.approx(-300.0)
    assert feedback._tariff_feedback_per_dollar() == pytest.approx(0.214, abs=0.001)


def test_a_tariff_takes_cbos_estimate_and_adds_nothing_to_it(economy):
    raised = np.full(10, -200.0)
    own = feedback.tariff_estimate(raised, economy.gdp)
    answer = feedback.work_through(economy, proposal(raised, own=own))
    assert answer.output == pytest.approx(own.output)
    assert answer.revenue == pytest.approx(own.feedback)
    # CBO's letter has no number for these, so there is none here.
    for name in ("output_from_demand", "output_from_work", "output_from_capital", "jobs", "hours"):
        assert np.isnan(getattr(answer, name)).all(), name
    for name in ("unemployment", "funds_rate", "long_rate", "investment", "capital"):
        assert np.isnan(getattr(answer, name)).all(), name
    assert np.all(answer.interest_on_existing_debt == 0)
    assert np.all(answer.interest_on_added_debt < 0)


# --- beside CBO ------------------------------------------------------------------------


def test_the_three_checks_are_as_they_came_out():
    """The first run, in section 12 of the plan. A change here is a change of the method."""
    found = {check.id: [round(float(line.here), 2) for line in check.lines] for check in feedback_checks()}
    assert found == {
        "law_of_2025": [232.27, 448.05, 215.78, 0.43, 0.17],
        "law_of_2017": [365.08, 222.45, -142.64, 0.77, 0.16],
        "spending_caps_of_2023": [-51.53, -471.68, -420.15, -0.5, 0.15],
    }


def test_the_checks_have_cbos_sign_everywhere():
    for check in feedback_checks():
        for line in check.lines:
            assert np.sign(line.cbo) == np.sign(line.here), (check.id, line.what)
