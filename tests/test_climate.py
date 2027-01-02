"""
The clean-energy credits of the 2022 law, scored on the Treasury's lists of tax breaks.

The carbon tax has its own tests in ``test_carbon_tax.py``. Plan:
``planning/lanes/REVIEW_clean_energy_credits.md``.
"""

import importlib.util
from collections import defaultdict
from pathlib import Path

import pytest

from fiscal_model.climate import (
    BEFORE_JULY_2025,
    CREDITS,
    END_AFTER_THE_LAST_YEAR,
    TODAYS_LAW,
    ClimateEnergyPolicy,
    ClimatePolicyType,
    _costs,
    cost_in,
    cost_of_all,
    cost_of_keeping,
    create_extend_ira,
    create_repeal_ev_credits,
    create_repeal_ira_credits,
    saved_by_ending,
    years_of,
)
from fiscal_model.policies import PolicyType
from fiscal_model.scoring import FiscalPolicyScorer

ROOT = Path(__file__).resolve().parents[1]


def _page(policy: ClimateEnergyPolicy) -> float:
    """The score on a page's ten years, 2026 to 2035."""
    policy.start_year = 2026
    return FiscalPolicyScorer(start_year=2026, use_real_data=False).score_policy(policy).total_10_year_cost


# ---------------------------------------------------------------------------
# The file
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("law_of", "first", "last"), [(BEFORE_JULY_2025, 2024, 2034), (TODAYS_LAW, 2026, 2036)]
)
def test_each_list_has_every_credit_in_every_year(law_of, first, last):
    assert years_of(law_of) == (first, last)
    held = {(credit, year) for law, credit, year in _costs() if law == law_of}
    assert held == {(credit, year) for credit in CREDITS for year in range(first, last + 1)}


def test_the_older_list_adds_up_to_what_others_quote_from_it():
    """Tax Foundation's testimony of May 2025 quotes four lines and a total of the same list."""
    years = range(2025, 2035)

    def ten_years(*credits: str) -> float:
        return sum(cost_in(credit, year).total for credit in credits for year in years)

    assert ten_years("electricity_by_output") == pytest.approx(304, abs=0.5)
    assert ten_years("vehicles") == pytest.approx(206, abs=0.5)
    assert ten_years("factories_by_output") == pytest.approx(190, abs=0.5)
    assert ten_years("electricity_by_investment") == pytest.approx(138, abs=0.5)
    assert cost_of_all(years) == pytest.approx(1157, abs=0.5)
    assert sum(cost_in(credit, year).payments for credit in CREDITS for year in years) == pytest.approx(
        331, abs=0.5
    )


def test_some_amounts_as_the_treasury_prints_them():
    """Read from the two spreadsheets by eye, in millions of dollars."""
    assert cost_in("vehicles", 2032) == (13.81, 2.37, 25.42)
    assert cost_in("vehicles", 2034) == (-15.68, 0.0, 0.0)
    assert cost_in("factories_by_output", 2027) == (2.04, 0.11, 16.84)
    assert cost_in("stored_carbon", 2030) == (3.14, 0.0, 2.23)
    # The table for people has 2,560 here and the table of totals 2,540.
    assert cost_in("existing_homes", 2028) == (0.0, 2.54, 0.0)
    assert cost_in("electricity_by_output", 2035, TODAYS_LAW) == pytest.approx((7.55, 0.40, 0.01))


def test_after_its_last_year_a_list_repeats_it():
    assert cost_in("hydrogen", 2035) == cost_in("hydrogen", 2034)
    assert cost_in("hydrogen", 2037, TODAYS_LAW) == cost_in("hydrogen", 2036, TODAYS_LAW)


def test_the_script_that_writes_the_file_reads_the_same_lines():
    spec = importlib.util.spec_from_file_location(
        "build_clean_energy_credits", ROOT / "scripts" / "build_clean_energy_credits.py"
    )
    assert spec and spec.loader
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)

    text = script.FILE.read_text(encoding="utf-8")
    assert text.startswith(script.NOTES)
    lines: dict[str, dict[str, int]] = defaultdict(dict)
    for row in text[len(script.NOTES) :].splitlines()[1:]:
        law_of, line, credit, *_ = row.split(",")
        lines[law_of][credit] = int(line)
    assert lines == {name: one.lines for name, one in script.LISTS.items()}
    assert set(script.NAMES) == set(CREDITS)
    assert set(script.LISTS) == {BEFORE_JULY_2025, TODAYS_LAW}


# ---------------------------------------------------------------------------
# Ending the credits
# ---------------------------------------------------------------------------


def test_the_first_year_counts_three_quarters_of_what_companies_save():
    """And nothing of what people get back with a return, or owners without tax are paid."""
    companies, people, payments = cost_in("factories_by_output", 2026)
    assert min(companies, people, payments) > 0
    assert saved_by_ending("factories_by_output", 2026, first=2026) == pytest.approx(0.75 * companies)
    assert saved_by_ending("home_power", 2026, first=2026) == 0.0
    assert saved_by_ending("vehicles", 2026, first=2026) == pytest.approx(0.75 * cost_in("vehicles", 2026).total)


def test_no_year_before_the_end_saves_and_later_ones_save_the_whole_cost():
    assert saved_by_ending("hydrogen", 2026, first=2027) == 0.0
    assert saved_by_ending("hydrogen", 2028, first=2027) == cost_in("hydrogen", 2028).total


def test_ending_all_credits_saves_more_than_ending_the_vehicles_alone():
    everything, vehicles = create_repeal_ira_credits(), create_repeal_ev_credits()
    assert everything.reform_type is ClimatePolicyType.IRA_REPEAL
    assert vehicles.reform_type is ClimatePolicyType.EV_CREDIT_CHANGE
    for year in range(2026, 2034):
        assert everything.estimate_cost_effect_for_year(year) < vehicles.estimate_cost_effect_for_year(year) < 0


def test_the_vehicles_line_turns_once_the_credits_have_run_out():
    """Companies that took the credit deduct less later, and ending it gives that tax up."""
    policy = create_repeal_ev_credits()
    assert policy.estimate_cost_effect_for_year(2034) == pytest.approx(15.68)


def test_a_policy_can_end_the_credits_in_another_year_than_it_is_scored_from():
    policy = create_repeal_ev_credits()
    policy.start_year, policy.ended_from = 2025, 2026
    assert policy.estimate_cost_effect_for_year(2025) == 0.0
    assert policy.estimate_cost_effect_for_year(2026) == pytest.approx(-0.75 * cost_in("vehicles", 2026).total)


# ---------------------------------------------------------------------------
# Keeping them after 2032
# ---------------------------------------------------------------------------


def test_keeping_the_credits_costs_nothing_before_they_run_out():
    policy = create_extend_ira()
    assert policy.reform_type is ClimatePolicyType.IRA_EXTENSION
    assert [policy.estimate_cost_effect_for_year(year) for year in range(2026, 2033)] == [0.0] * 7
    assert policy.estimate_cost_effect_for_year(2033) > 0


def test_keeping_a_credit_costs_what_its_line_loses():
    lost = cost_in("vehicles", 2032).total - cost_in("vehicles", 2034).total
    assert cost_of_keeping("vehicles", 2034) == pytest.approx(lost)
    # People claim the credits for their homes a year later, so the last full year is 2033.
    assert cost_in("home_power", 2033).total > cost_in("home_power", 2032).total
    assert cost_of_keeping("home_power", 2033) == 0.0
    assert cost_of_keeping("home_power", 2034) == pytest.approx(5.03 - 4.20)


def test_only_the_credits_that_run_out_cost_more():
    for credit in CREDITS:
        assert (cost_of_keeping(credit, 2034) > 0) == (credit in END_AFTER_THE_LAST_YEAR), credit


# ---------------------------------------------------------------------------
# The pages
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("factory", "ten_years"),
    [(create_repeal_ira_credits, -1126.4), (create_repeal_ev_credits, -166.3), (create_extend_ira, 232.4)],
)
def test_the_three_pages(factory, ten_years):
    policy = factory()
    assert policy.policy_type is PolicyType.MANDATORY_SPENDING
    assert _page(policy) == pytest.approx(ten_years, abs=0.05)
    # For a caller that wants one amount a year.
    assert policy.estimate_cost_effect() == pytest.approx(ten_years / 10, abs=0.005)


def test_the_vehicles_row_ends_the_credits_when_the_2025_law_did():
    from fiscal_model.validation.scenarios import CLIMATE_VALIDATION_SCENARIOS_COMPARE

    policy = CLIMATE_VALIDATION_SCENARIOS_COMPARE["repeal_ev_credits"]["policy_factory"]()
    assert policy.ended_from == 2026
    assert CLIMATE_VALIDATION_SCENARIOS_COMPARE["repeal_ira_credits"]["policy_factory"]().ended_from is None


def test_the_archived_page_says_what_the_credits_still_cost():
    from fiscal_model.current_law_view import current_law_answer
    from fiscal_model.preset_ids import resolve_preset

    answer = current_law_answer(resolve_preset("ira-clean-energy-repeal"))
    assert answer is not None
    assert f"${cost_of_all(range(2026, 2036), TODAYS_LAW):.0f} billion over FY2026-2035" in answer.reason
