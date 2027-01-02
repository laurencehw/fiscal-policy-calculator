"""
The clean-energy credits of the 2022 law, scored on the Treasury's lists of tax breaks.

The carbon tax has its own tests in ``test_carbon_tax.py``. Plans:
``planning/lanes/REVIEW_clean_energy_credits.md`` and ``REVIEW_clean_energy_left.md`` beside it.
"""

import dataclasses
import importlib.util
from collections import defaultdict
from pathlib import Path

import pytest

from fiscal_model.climate import (
    BEFORE_JULY_2025,
    CREDITS,
    END_AFTER_THE_LAST_YEAR,
    JOINT_COMMITTEE_2027_TO_2030,
    LAST_YEAR_PAID,
    SMALLER_STEP,
    STILL_OPEN,
    TODAYS_LAW,
    ClimateEnergyPolicy,
    ClimatePolicyType,
    _costs,
    beside_the_joint_committee,
    cost_in,
    cost_of_all,
    cost_of_keeping,
    create_end_credits_left,
    create_extend_ira,
    create_halve_credits_left,
    create_repeal_ev_credits,
    create_repeal_ira_credits,
    saved_by_ending,
    still_to_come,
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


@pytest.mark.parametrize(
    ("law_of", "year", "law"), [(BEFORE_JULY_2025, 2023, "July 2024"), (TODAYS_LAW, 2025, "July 2026")]
)
def test_a_year_before_the_list_is_refused_by_name(law_of, year, law):
    with pytest.raises(ValueError, match=f"law of {law} begins with fiscal {year + 1}, not {year}"):
        cost_in("vehicles", year, law_of)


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


def test_the_first_year_counts_three_quarters_of_what_businesses_save():
    """And nothing of what people claim for their homes, or owners without tax are paid."""
    companies, people, payments = cost_in("factories_by_output", 2026)
    assert min(companies, people, payments) > 0
    assert saved_by_ending("factories_by_output", 2026, first=2026) == pytest.approx(0.75 * (companies + people))
    assert saved_by_ending("home_power", 2026, first=2026) == 0.0
    assert saved_by_ending("clean_fuel", 2026, first=2026) == pytest.approx(0.75 * cost_in("clean_fuel", 2026).companies)
    assert saved_by_ending("vehicles", 2026, first=2026) == pytest.approx(0.75 * cost_in("vehicles", 2026).total)


def test_the_list_takes_both_parts_down_together_where_a_credit_ends():
    """The reason for the rule above, and for the exception of clean fuel."""
    def left(credit: str, year: int, law: str = TODAYS_LAW) -> tuple[float, float]:
        before, after = cost_in(credit, year - 1, law), cost_in(credit, year, law)
        return after.companies / before.companies, after.people / before.people

    for credit, year in (
        ("electricity_by_investment", 2028), ("running_nuclear_plants", 2033), ("factories_by_output", 2033),
    ):
        companies, people = left(credit, year)
        assert companies < 0.3 and people == pytest.approx(companies, abs=0.03), credit
    assert left("factories_by_output", 2033, BEFORE_JULY_2025) == pytest.approx((0.367, 0.367), abs=0.005)
    companies, people = left("clean_fuel", 2030)
    assert companies == pytest.approx(0.20, abs=0.005) and people > 1
    assert left("clean_fuel", 2031)[1] == pytest.approx(0.20, abs=0.005)


def test_the_credits_left_on_todays_law_are_those_of_2027():
    """Another year would need another list, so it stops instead of giving a wrong amount."""
    with pytest.raises(ValueError, match="known for 2027, not for 2032"):
        saved_by_ending("factories_by_investment", 2032, 2032, TODAYS_LAW)


def test_nothing_is_still_to_come_from_a_credit_that_was_not_ended():
    assert still_to_come("hydrogen", 2026, 2027, TODAYS_LAW) == 0.0
    assert still_to_come("clean_fuel", 2034, 2028) == 0.0
    # A quarter of the vehicle sales of a calendar year falls in the next fiscal year.
    assert still_to_come("vehicles", 2031, 2026) == pytest.approx(0.25 * cost_in("vehicles", 2031).total)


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


@pytest.mark.parametrize("credit", sorted(LAST_YEAR_PAID))
def test_ending_a_credit_that_has_run_out_saves_nothing(credit):
    """The vehicles line is negative by then, so this used to add to the deficit."""
    after = LAST_YEAR_PAID[credit] + 1
    assert [saved_by_ending(credit, year, after) for year in range(after, after + 4)] == [0.0] * 4
    assert saved_by_ending(credit, after, after - 1) == cost_in(credit, after).total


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


def test_the_extension_ends_after_five_years():
    assert cost_of_keeping("vehicles", 2037) > 0
    assert sum(cost_of_keeping(credit, year) for credit in CREDITS for year in (2038, 2039)) == 0.0


def test_factories_keep_the_small_credit_of_2032():
    """75%, 50% and 25% of the full credit in 2030, 2031 and 2032: 26 U.S.C. 45X(b)(3)."""
    small, full = cost_in("factories_by_output", 2032).total, cost_in("factories_by_output", 2029).total
    assert (small, full) == (pytest.approx(19.28), pytest.approx(29.46))
    assert cost_of_keeping("factories_by_output", 2034) == pytest.approx(
        small - cost_in("factories_by_output", 2034).total
    )


def test_only_the_credits_that_run_out_cost_more():
    for credit in CREDITS:
        assert (cost_of_keeping(credit, 2034) > 0) == (credit in END_AFTER_THE_LAST_YEAR), credit


# ---------------------------------------------------------------------------
# The pages
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("factory", "ten_years"),
    [(create_repeal_ira_credits, -1128.4), (create_repeal_ev_credits, -166.3), (create_extend_ira, 232.4)],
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
    from fiscal_model.edition import live_first_year
    from fiscal_model.preset_ids import resolve_preset

    answer = current_law_answer(resolve_preset("ira-clean-energy-repeal"))
    assert answer is not None
    first = live_first_year()
    cost = cost_of_all(range(first, first + 10), TODAYS_LAW)
    assert f"${cost:.0f} billion over FY{first}-{first + 9}" in answer.reason
    # The amount is the Treasury's, and the answer's first source is the Joint Committee.
    exported = answer.to_export()
    assert exported["second_source"].startswith("Treasury, Tax Expenditures, fiscal year 2028")
    assert exported["second_url"].endswith("Tax-Expenditures-FY2028.pdf")


def test_the_vehicles_row_says_what_a_quarter_of_its_first_year_is_worth():
    """The law ended the credits a day before fiscal 2026, and the row counts three quarters of it."""
    from fiscal_model.validation.scenarios import CLIMATE_VALIDATION_SCENARIOS_COMPARE

    quarter = cost_in("vehicles", 2026).total - saved_by_ending("vehicles", 2026, 2026)
    said = " ".join(CLIMATE_VALIDATION_SCENARIOS_COMPARE["repeal_ev_credits"]["limitations"])
    assert f"The other quarter is ${quarter:.1f} billion." in said


def test_the_methods_text_says_what_repeating_2034_is_worth():
    text = (ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8")
    again = cost_in("vehicles", 2035).total
    pages = [_page(make()) for make in (create_repeal_ev_credits, create_repeal_ira_credits, create_extend_ira)]
    vehicles, everything, kept = pages[0] + again, pages[1] + again, pages[2] + again
    said = (
        f"ending these credits would save ${-vehicles:,.1f}B, ending all of them ${-everything:,.1f}B, "
        f"and keeping them would cost ${kept:,.1f}B"
    )
    assert said in " ".join(text.split())


# ---------------------------------------------------------------------------
# The credits that are left on today's law
# ---------------------------------------------------------------------------


def test_ending_what_is_left_adds_up_the_treasurys_newest_list():
    """Nothing in fiscal 2026, three quarters of what businesses save in 2027, then all of it."""
    policy = create_end_credits_left()
    assert policy.estimate_cost_effect_for_year(2026) == 0.0
    of_2027 = {credit: cost_in(credit, 2027, TODAYS_LAW) for credit in STILL_OPEN}
    first = sum(cost.companies + cost.people for cost in of_2027.values()) - of_2027["clean_fuel"].people
    assert policy.estimate_cost_effect_for_year(2027) == pytest.approx(-0.75 * first)
    for year in range(2028, 2036):
        cost = sum(cost_in(credit, year, TODAYS_LAW).total for credit in STILL_OPEN)
        assert policy.estimate_cost_effect_for_year(year) == pytest.approx(-cost), year
    assert _page(policy) == pytest.approx(-273.9, abs=0.05)


def test_the_credits_that_have_ended_are_left_out():
    """The list still has small amounts for the cars, homes and buildings of before."""
    ended = set(CREDITS) - set(STILL_OPEN)
    assert ended == {
        "vehicles", "charging_stations", "commercial_buildings", "new_homes", "existing_homes", "home_power",
    }
    for credit in ended:
        assert saved_by_ending(credit, 2030, 2027, TODAYS_LAW) == 0.0, credit


def test_the_smaller_step_is_a_part_of_the_larger_one():
    larger, smaller = create_end_credits_left(), create_halve_credits_left()
    assert set(SMALLER_STEP) < set(STILL_OPEN)
    for year in range(2026, 2037):
        assert larger.estimate_cost_effect_for_year(year) <= smaller.estimate_cost_effect_for_year(year) <= 0.0
    assert _page(smaller) == pytest.approx(-119.4, abs=0.05)


def test_a_figure_in_calendar_years_has_what_arrives_after_them():
    """Ten tax years count a quarter of what businesses save for the last one and its payments as well."""
    from fiscal_model.validation.scenarios import CLIMATE_VALIDATION_SCENARIOS_COMPARE

    row = CLIMATE_VALIDATION_SCENARIOS_COMPARE["halve_clean_energy_credits"]
    assert row["window_first_year"] == 2027
    counted, page = row["policy_factory"](), create_halve_credits_left()
    counted.start_year = page.start_year = 2027
    for year in range(2027, 2036):
        assert counted.estimate_cost_effect_for_year(year) == page.estimate_cost_effect_for_year(year)
    later = 0.0
    for credit, part in SMALLER_STEP.items():
        companies, people, payments = cost_in(credit, 2036, TODAYS_LAW)
        # The list has no people's part for clean fuel by then, which comes a year later.
        assert credit != "clean_fuel" or people == 0.0
        later += part * (0.25 * (companies + people) + payments)
    assert later > 0
    gap = counted.estimate_cost_effect_for_year(2036) - page.estimate_cost_effect_for_year(2036)
    assert gap == pytest.approx(-later)
    # The mark is a field, so a copy of the policy keeps it.
    assert dataclasses.replace(counted).calendar_years and not page.calendar_years


def test_the_archived_pages_do_not_read_todays_law():
    for make in (create_repeal_ira_credits, create_repeal_ev_credits, create_extend_ira):
        assert not make().on_todays_law
    assert create_end_credits_left().on_todays_law and create_halve_credits_left().on_todays_law


def test_the_pages_quote_both_official_lists():
    """The Joint Committee's amounts are typed from its document, and the Treasury's come from the file."""
    from fiscal_model.validation.public_limitations import PUBLIC_LIMITATIONS

    assert set(STILL_OPEN) - set(JOINT_COMMITTEE_2027_TO_2030) == {"factories_by_investment"}
    years = range(2027, 2031)
    for preset_id, parts in (
        ("clean-energy-credits-end", dict.fromkeys(STILL_OPEN, 1.0)),
        ("clean-energy-credits-halve", SMALLER_STEP),
    ):
        theirs, unpaid, with_payments = beside_the_joint_committee(parts)
        both = [credit for credit in parts if credit in JOINT_COMMITTEE_2027_TO_2030]
        assert with_payments == pytest.approx(
            sum(parts[credit] * cost_in(credit, year, TODAYS_LAW).total for credit in both for year in years)
        )
        said = " ".join(PUBLIC_LIMITATIONS[preset_id])
        assert f"${theirs:.0f} billion on it" in said
        assert f"${unpaid:.0f} billion, and to ${with_payments:.0f} billion with the payments" in said


def test_the_archived_page_points_to_the_live_one():
    from fiscal_model.current_law_view import current_law_answer
    from fiscal_model.preset_ids import label_for_preset_id, resolve_preset

    reason = current_law_answer(resolve_preset("ira-clean-energy-repeal")).reason
    assert label_for_preset_id("clean-energy-credits-end").split(" ", 1)[1] in reason
