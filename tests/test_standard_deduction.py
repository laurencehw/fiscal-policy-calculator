"""A larger standard deduction and other rates, priced on tax returns.

The checks of planning/lanes/REVIEW_congress_keep_your_pay.md, section 5, are here.
"""

from __future__ import annotations

import csv
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from fiscal_model import FiscalPolicyScorer, tax_exemption
from fiscal_model.cbo_income_detail import series
from fiscal_model.cbo_tax_parameters import parameter
from fiscal_model.credits_current_law import families_in
from fiscal_model.edition import current_edition, live_first_year, on_edition
from fiscal_model.keep_your_pay import DEDUCTION_AND_RATES, higher_rates_page
from fiscal_model.salt_itemizers import STATUSES, RestOfLaw, class_floors, law_in
from fiscal_model.standard_deduction import (
    DeductionAndRates,
    RestOfTheReturn,
    compare_laws,
    over_families,
    priced,
)
from fiscal_model.tax_exemption import ChildCredit
from fiscal_model.tax_expenditures_core import salt_cap_schedule

YEARS = range(2026, 2036)
#: Section 70102 of Public Law 119-21, in dollars of 2025.
ACT_OF_2025 = DeductionAndRates(single=15_750.0, head_of_household=23_625.0, amounts_for=2025)

#: JCX-35-25, item 2, fiscal 2025 to 2034, in billions of dollars.
JCT_ITEM_2 = 1_424.682


def test_the_rounding_rule_gives_every_amount_in_cbos_table():
    edition = current_edition()
    names = {"joint": "mfj", "separate": "mfs", "head_of_household": "hoh", "single": "single"}
    for year in YEARS:
        for status, amount in zip(STATUSES, ACT_OF_2025.deductions(year, edition), strict=True):
            assert amount == parameter(edition, f"tp_std_deduction_{names[status]}", year)


def test_the_amounts_of_the_first_year_are_those_of_the_bill():
    by_status = dict(
        zip(STATUSES, DEDUCTION_AND_RATES.deductions(2026, current_edition()), strict=True)
    )
    assert by_status == {
        "joint": 75_000.0,
        "separate": 37_500.0,
        "single": 37_500.0,
        "head_of_household": 56_250.0,
    }


def test_the_same_law_three_times_changes_nothing():
    today = law_in(2027, current_edition(), RestOfLaw.TODAY)
    for ends in (False, True):
        year = compare_laws(2027, [today] * 3, RestOfTheReturn.today(2027), child_credit_ends=ends)
        assert year.raised_by_rates == pytest.approx(0.0, abs=1e-9)
        assert year.lower == year.higher == 0.0
        assert len(set(year.untaxed)) == len(set(year.itemizers)) == 1
        if not ends:
            assert year.cost == pytest.approx(0.0, abs=1e-9)


@pytest.mark.parametrize("year", YEARS)
def test_the_first_and_the_last_check_of_the_plan(year, february_2026):
    """Today's tax is close to CBO's, and nobody pays more with the larger deduction.

    The plan allowed 1%. Since the returns have CBO's incomes of each year, the tax is up to 1.1%
    over CBO's (``planning/lanes/REVIEW_incomes_of_each_year.md``).
    """
    result = priced(year, DEDUCTION_AND_RATES)
    projected = series(current_edition(), "rev_iit_tax_before_credits")[year]
    assert 1.007 < result.tax_before_credits[0] / projected < 1.012
    assert result.higher == 0.0
    assert result.lower > 100.0
    assert result.cost == pytest.approx(sum(result.cost_by_group))
    assert result.raised_by_rates == pytest.approx(sum(result.raised_by_group))


def test_todays_tax_is_near_cbos_on_the_live_projection():
    """The same check with more room, for the day the site moves to a new projection."""
    first = live_first_year()
    projected = series(current_edition(), "rev_iit_tax_before_credits")
    for year in range(first, first + 10):
        today = priced(year, DEDUCTION_AND_RATES).tax_before_credits[0]
        assert 0.97 < today / projected[year] < 1.04, year


def test_the_tax_of_2023_by_income_class_is_the_irs_tables():
    """On the returns that the IRS counted. A score takes the incomes that CBO projects."""
    path = Path("fiscal_model/data_files/irs_soi/table_3_3_2023.csv")
    with path.open(encoding="utf-8") as fh:
        rows = [[" ".join(cell.split()) for cell in row] for row in csv.reader(fh)]
    after = rows[0].index("Income tax after credits") + 1
    credits = rows[1].index("Total") + 1

    def amount(cell: str) -> float:
        return float(cell.replace(",", "").lstrip("*").strip() or 0.0) / 1e6

    irs: dict[float, float] = {}
    for row in rows[7:]:
        if row[0].startswith("$"):
            floor = float(row[0].split()[0].strip("$").replace(",", ""))
            irs[floor] = amount(row[after]) + amount(row[credits])
        elif irs:
            break
    model = dict.fromkeys(class_floors(), 0.0)
    counted = tax_exemption._run(2023, None, np.zeros(len(class_floors())), 0.0, counted=True)
    for floor, tax in zip(class_floors(), counted.tax_before_credits, strict=True):
        model[floor] += tax
    assert len(model) == 15
    for floor, tax in model.items():
        assert tax == pytest.approx(irs[floor], rel=0.0105 if floor < 1e7 else 0.045)


def test_the_higher_rates_raise_as_much_as_on_the_rate_pages():
    """The third check: within 10% before any response."""
    result = FiscalPolicyScorer(start_year=2026).score_policy(higher_rates_page())
    page = dict(zip(YEARS, result.tax_years.static, strict=True))
    for year in (2026, 2030, 2035):
        today = law_in(year, current_edition(), RestOfLaw.TODAY)
        higher = replace(today, rates=DEDUCTION_AND_RATES.rates)
        on_returns = compare_laws(
            year, (today, today, higher), RestOfTheReturn.today(year), child_credit_ends=False
        )
        assert on_returns.cost == pytest.approx(0.0, abs=1e-9)
        raised = on_returns.tax_before_credits[2] - on_returns.tax_before_credits[1]
        assert raised == pytest.approx(page[year], rel=0.10)


def _the_2025_laws_deduction(*, amt_relief_first: bool) -> float:
    """What the 2025 law's own standard deduction costs by this code, tax years 2025 to 2034.

    It starts from the older law with the rates already extended, as JCT's table does.
    """
    edition = "cbo_jan_2025"

    def credit(year: int) -> ChildCredit:
        amount = parameter(edition, "tp_ctc_per_child", year)
        return ChildCredit(
            amount=amount,
            refundable=parameter(edition, "tp_ctc_max_refundable", year) or amount,
            threshold=parameter(edition, "tp_ctc_refund_threshold", year),
            rate=0.15,
        )

    total = 0.0
    with on_edition(edition):
        for year in range(2025, 2035):
            law = law_in(year, edition, RestOfLaw.ACT_OF_2017_ENDS)
            stays = law_in(year, edition, RestOfLaw.ACT_OF_2017_STAYS)
            extended = ["rates", "brackets", "gains_brackets"] if year > 2025 else []
            if amt_relief_first:
                extended += ["amt_exemption", "amt_phaseout_floor", "amt_upper_floor"]
            law = replace(law, **{name: getattr(stays, name) for name in extended})
            larger = replace(law, standard_deduction=ACT_OF_2025.deductions(year, edition))
            rest = RestOfTheReturn(
                cap=salt_cap_schedule(2024) if year == 2025 else None,
                child_credit=credit(year),
                phase_out=(400_000.0, 200_000.0) if year == 2025 else (110_000.0, 75_000.0),
                added_deductions=False,
            )
            total += compare_laws(
                year, (law, larger, larger), rest, child_credit_ends=False
            ).cost
    return total


@pytest.mark.parametrize(("amt_relief_first", "expected"), [(False, 1_192.3), (True, 1_358.8)])
def test_the_2025_laws_own_deduction_beside_jcts(amt_relief_first, expected):
    """The second check, which allowed 15%. It fails as registered.

    It holds once the AMT's relief comes straight after the rates, the order that JCT's own
    amounts for the rates, the AMT and business income fit. Section 9 of the plan has both.
    """
    total = _the_2025_laws_deduction(amt_relief_first=amt_relief_first)
    assert total == pytest.approx(expected, abs=0.1)
    assert (total / JCT_ITEM_2 - 1.0 > -0.15) is amt_relief_first


def test_the_families_add_up_to_the_returns_in_every_income_class():
    year = 2026
    families = families_in(year)
    amounts = over_families(year, DEDUCTION_AND_RATES, families)
    result = priced(year, DEDUCTION_AND_RATES)
    weight = families["weight"]
    assert (amounts >= 0.0).all().all()
    assert (amounts["deduction"] * weight).sum() / 1e9 == pytest.approx(result.cost)
    assert (amounts["rates"] * weight).sum() / 1e9 == pytest.approx(result.raised_by_rates)
    # The higher rates start far above the income of most people.
    assert families["agi"][amounts["rates"] > 0.0].min() > 250_000
