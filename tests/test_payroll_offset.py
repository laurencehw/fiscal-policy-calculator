"""What a payroll tax costs in other taxes (``fiscal_model/payroll_offset.py``).

The plan is ``planning/lanes/REVIEW_payroll_offset.md``.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np
import pytest

from fiscal_model.cbo_tax_parameters import years_available
from fiscal_model.payroll import taxable_maximum
from fiscal_model.payroll_offset import (
    WAGES_IN_PAY,
    Payers,
    everybody,
    lost_share,
    people_who_owe,
)

TODAY, OLDER_LAW = "cbo_feb_2026", "cbo_feb_2024"
ROOT = Path(__file__).resolve().parents[1]
OPTIONS = ROOT / "fiscal_model" / "data_files" / "social_security"
METHODS = (ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8")


def _one_group(next_dollar: bool = True, above_maximum: bool = False) -> Payers:
    """People whose last dollar owes 22% in income tax and 10% in payroll tax, half of it theirs."""
    return Payers(
        share=np.ones(1),
        income_tax=np.array([0.22]),
        employee_tax=np.array([0.05]),
        employer_tax=np.array([0.05]),
        social_security=np.array([0.0 if above_maximum else 0.07]),
        next_dollar=np.array([next_dollar]),
        above_maximum=np.array([above_maximum]),
    )


# ---------------------------------------------------------------------- the formula by hand


def test_a_tax_on_employees_moves_pay_into_benefits_and_nothing_else():
    """The worker keeps 73 cents. A quarter of a percent of pay moves for each percent of that."""
    lost = lost_share(_one_group(), 0.02, employer_share=0.0, elasticity=0.25)
    assert lost == pytest.approx(0.25 / 0.73 * (0.32 + 0.02))


def test_the_employers_half_comes_out_of_pay():
    lost = lost_share(_one_group(), 0.02, employer_share=0.5, elasticity=0.25)
    lower_pay = 0.5 * WAGES_IN_PAY * (0.32 + 0.02)
    moved_pay = 0.25 * (0.5 / 0.73 + 0.5 / 1.05) * (0.32 + 0.02)
    assert lost == pytest.approx(lower_pay + moved_pay)


def test_nobody_moves_pay_to_avoid_a_tax_that_the_next_dollar_does_not_owe():
    """Above a new maximum the tax is a fixed amount. Half of it still comes out of pay."""
    beyond = _one_group(next_dollar=False, above_maximum=True)
    assert lost_share(beyond, 0.124, employer_share=0.0, elasticity=0.25) == 0.0
    # Employers save their own 5% on the wages that fall.
    lost = lost_share(beyond, 0.124, employer_share=0.5, elasticity=0.25)
    assert lost == pytest.approx(0.5 / 1.05 * 0.32)


def test_employers_save_the_new_tax_as_well_on_the_wages_that_fall():
    lost = lost_share(_one_group(above_maximum=True), 0.124, employer_share=0.5, elasticity=0.0)
    assert lost == pytest.approx(0.5 / (1.05 + 0.062) * (0.32 + 0.124))


def test_a_cut_gives_back_less_than_a_rise_loses():
    """The new tax is part of what is lost, and a cut takes it away."""
    group = _one_group()
    rise = lost_share(group, 0.02, employer_share=0.5, elasticity=0.25)
    cut = lost_share(group, -0.02, employer_share=0.5, elasticity=0.25)
    assert 0.0 < cut < rise
    assert (rise + cut) / 2.0 == pytest.approx(lost_share(group, 0.0, 0.5, 0.25))


def test_the_actuaries_have_taken_off_social_securitys_part():
    """What is left is the tax on lower pay that is not Social Security's: 25 of 34 cents."""
    without = lost_share(_one_group(), 0.02, 0.5, 0.0, social_security_counted=True)
    assert without == pytest.approx(0.5 * WAGES_IN_PAY * (0.32 - 0.07))


def test_the_actuaries_assume_the_same_share_of_wages():
    """In their table a rise of one point in the rate brings in 0.95 points."""
    with (OPTIONS / "ocact_provisions_2026_annual.csv").open(encoding="utf-8") as handle:
        rows = csv.DictReader(line for line in handle if not line.startswith("#"))
        change = [
            float(row["change_income_rate"])
            for row in rows
            if (row["provision_id"], row["year"]) == ("E1.10", "2037")
        ]
    (brought_in,) = change
    assert brought_in == pytest.approx(0.95)
    assert 1.0 - 0.5 * WAGES_IN_PAY * 0.134 == pytest.approx(brought_in, abs=0.01)


# ------------------------------------------------------------------- whose last dollar owes what


@pytest.mark.parametrize("edition", [TODAY, OLDER_LAW])
def test_the_income_tax_worked_out_here_meets_cbos(edition):
    """All wages together, beside CBO's rate on wages, in every year that CBO prints."""
    for year in years_available(edition, "tp_emtr_labor_iit"):
        wages = people_who_owe(edition, year, 0.0, math.inf)
        here = float(wages.share @ wages.income_tax)
        assert here == pytest.approx(everybody(edition, year).income_tax[0], abs=0.01), year


def test_the_rates_follow_the_law_of_the_projection():
    for edition, top, about in ((TODAY, 0.37, 0.002), (OLDER_LAW, 0.396, 0.006)):
        richest = people_who_owe(edition, 2030, 5e6, math.inf)
        assert richest.income_tax == pytest.approx(top, abs=about)
        assert richest.employee_tax == pytest.approx(0.0145 + 0.009)
        assert richest.employer_tax == pytest.approx(0.0145)
        assert richest.above_maximum.all()


def test_most_of_the_tax_from_a_higher_maximum_is_owed_beyond_it():
    """People above the level that covers 90% of earnings owe 55% of the new tax."""
    maximum = taxable_maximum(2025, TODAY)
    payers = people_who_owe(TODAY, 2025, maximum, maximum * 305_100 / 168_600)
    assert payers.share[~payers.next_dollar].sum() == pytest.approx(0.55, abs=0.005)
    assert payers.above_maximum.all()
    assert not payers.social_security.any()


def test_who_pays_a_higher_social_security_rate():
    """People above the maximum owe 18% of it, and their next dollar owes none."""
    maximum = taxable_maximum(2025, TODAY)
    payers = people_who_owe(TODAY, 2025, 0.0, maximum)
    assert payers.share[payers.above_maximum].sum() == pytest.approx(0.18, abs=0.005)
    assert (payers.above_maximum == ~payers.next_dollar).all()
    below = payers.employee_tax[payers.next_dollar] + payers.employer_tax[payers.next_dollar]
    assert (below >= 0.153).all() and (below < 0.162).all()


def test_jobs_outside_social_security():
    """They owe Medicare tax alone today, and a class above the maximum owes none of the tax."""
    payers = people_who_owe(
        TODAY, 2030, 0.0, taxable_maximum(2030, TODAY), in_social_security=False
    )
    owes = payers.share > 0.0
    assert payers.next_dollar[owes].all()
    assert payers.employer_tax == pytest.approx(0.0145)
    assert not payers.social_security.any()


@pytest.mark.parametrize("low, high", [(0.0, math.inf), (250_000.0, math.inf), (0.0, 200_000.0)])
def test_the_groups_owe_the_whole_tax(low, high):
    payers = people_who_owe(TODAY, 2033, low, high)
    assert payers.share.sum() == pytest.approx(1.0)
    assert (payers.share >= 0.0).all()
    for tax in (payers.income_tax, payers.employee_tax, payers.employer_tax):
        assert np.isfinite(tax).all() and (tax >= 0.0).all() and (tax < 0.45).all()


def test_years_that_cbo_does_not_print_take_the_nearest_one():
    """The older volumes begin years before the rates on file, under the same law."""
    assert everybody("cbo_apr_2018", 2019).income_tax == everybody(OLDER_LAW, 2024).income_tax
    assert everybody(TODAY, 2040).income_tax == everybody(TODAY, 2036).income_tax


# ------------------------------------------------------------------- the options employers share


def test_the_registered_rows_have_their_employers_half():
    """A share on a record without a registered row, or the other way round, is a problem."""
    from fiscal_model.validation.cbo_scores import KNOWN_SCORES
    from fiscal_model.validation.preregistered import EMPLOYER_SHARES, manifest_problems

    named = {pid: score.employer_share for pid, score in KNOWN_SCORES.items() if score.employer_share}
    assert named == EMPLOYER_SHARES == dict.fromkeys(EMPLOYER_SHARES, 0.5)
    assert not [problem for problem in manifest_problems(None) if "employers" in problem]


# ------------------------------------------------------------------- what the texts say


@pytest.fixture(scope="module")
def pages() -> dict[str, tuple[float, float]]:
    """The five payroll pages: how much each raises, and the share other taxes lose on it."""
    import api
    from fiscal_model.preset_ids import PRESET_ID_BY_LABEL

    labels = {preset_id: label for label, preset_id in PRESET_ID_BY_LABEL.items()}
    found = {}
    for preset_id in (
        "ss-cap-eliminate",
        "ss-cap-90pct",
        "ss-donut-250k",
        "ss-payroll-rate-13-4",
        "ss-cover-state-local",
    ):
        policy, real_data = api._build_preset_policy(labels[preset_id], start_year=2026)
        result = api.FiscalPolicyScorer(start_year=2026, use_real_data=real_data).score_policy(
            policy, dynamic=False
        )
        gross = float(result.static_revenue_effect.sum())
        found[preset_id] = (-result.total_10_year_cost, float(np.sum(result.behavioral_offset)) / gross)
    return found


def test_the_methods_document_has_the_pages_scores_and_shares(pages):
    raises = {preset_id: rf"−\${amount:,.1f}B" for preset_id, (amount, _) in pages.items()}
    assert (
        f"they score {raises['ss-cap-eliminate']}, {raises['ss-cap-90pct']} and "
        f"{raises['ss-donut-250k']}."
    ) in METHODS
    for name, preset_id in (
        (r"Tax above \$250,000", "ss-donut-250k"),
        ("Remove the maximum", "ss-cap-eliminate"),
        ("90% maximum", "ss-cap-90pct"),
        ("Rate to 13.4%", "ss-payroll-rate-13-4"),
        ("New state and local workers", "ss-cover-state-local"),
    ):
        assert f"| {name} | {pages[preset_id][1]:.1%} |" in METHODS, name


@pytest.mark.parametrize(
    "row_id, preset_id, row_in_table",
    [
        ("ss_eliminate_cap", "ss-cap-eliminate", "Remove the maximum, FY2027–2036"),
        ("ss_cap_90_pct", "ss-cap-90pct", "90% maximum, FY2025–2034"),
        ("ss_donut_250k", "ss-donut-250k", r"Tax above \$250,000, FY2025–2034"),
    ],
)
def test_the_page_and_the_methods_document_say_how_far_cbo_is(row_id, preset_id, row_in_table):
    from fiscal_model.app_data import PRESET_POLICIES
    from fiscal_model.preset_ids import PRESET_ID_BY_LABEL
    from fiscal_model.validation.scorecard import row_for

    row = row_for(row_id)
    larger = abs(row.model_10yr_billions) > abs(row.official_10yr_billions)
    line = next(text for text in METHODS.split("\n") if text.startswith(f"| {row_in_table} |"))
    assert rf"| −\${abs(row.model_10yr_billions):,.1f}B |" in line
    assert line.endswith(f"| {row.abs_percent_difference:.1f}% {'over' if larger else 'under'} |")

    label = next(name for name, found in PRESET_ID_BY_LABEL.items() if found == preset_id)
    assert (
        f"it comes out about {row.abs_percent_difference:.0f}% {'higher' if larger else 'lower'}."
    ) in PRESET_POLICIES[label]["description"]
