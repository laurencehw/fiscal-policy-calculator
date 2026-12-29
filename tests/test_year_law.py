"""
The families and the income tax of one year (``planning/lanes/REVIEW_who_pays_year.md``).

"Who pays", the check on work, the second estimate and Build's overlaps rest on both. The plan's
section 6 names four signs that the method is wrong. The first three are tested here, and the
fourth, the two tables for 2026, in ``tests/test_benchmark_runners.py``.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fiscal_model.additional_deductions import claimed_by_band
from fiscal_model.cbo_income_detail import income_per_return_growth, series
from fiscal_model.data import IRSSOIData
from fiscal_model.microsim.engine import MicroTaxCalculator
from fiscal_model.microsim.population import load_default_population
from fiscal_model.microsim.year_law import MONEY, WEIGHTS, calculator_in, households_in
from fiscal_model.tax_expenditures_core import SaltCapYear

pytestmark = pytest.mark.usefixtures("february_2026")

EDITION = "cbo_feb_2026"

#: What stays the same when every dollar is multiplied by one number.
NOT_DOLLARS = {
    "actc_phasein_rate",
    "amt_phaseout_rate",
    "amt_rate_1",
    "amt_rate_2",
    "charitable_value_cap",
    "ctc_child_needs_number",
    "ctc_fully_refundable",
    "ctc_parent_needs_number",
    "ctc_phaseout_rate",
    "ctc_qualifying_age",
    "eitc_childless_max_age",
    "eitc_childless_min_age",
    "eitc_childless_min_age_student",
    "eitc_phasein_0_children",
    "eitc_phasein_1_child",
    "eitc_phasein_2_children",
    "eitc_phasein_3plus_children",
    "eitc_phaseout_rate_0_children",
    "eitc_phaseout_rate_1_child",
    "eitc_phaseout_rate_2_children",
    "eitc_phaseout_rate_3plus_children",
    "gift_floor",
    "has_senior_deduction",
    "ltcg_rates",
    "niit_rate",
    "rates_mfj",
    "rates_single",
    "top_bracket_limit",
    "year",
}


def _times(amount, factor: float):
    if isinstance(amount, SaltCapYear):
        assert amount.threshold_amount is None  # the flat cap of 2030
        return replace(amount, limitation_amount=amount.limitation_amount * factor)
    if isinstance(amount, (list, tuple)):
        return type(amount)(each * factor for each in amount)
    return None if amount is None else amount * factor


def _calculator_in_2030(factor: float) -> MicroTaxCalculator:
    """The law of 2030 with every amount in dollars ``factor`` times as large."""
    calculator = calculator_in(2030)
    for name, amount in list(vars(calculator).items()):
        if name not in NOT_DOLLARS:
            setattr(calculator, name, _times(amount, factor))
    return calculator


class TestTheUnitOfMoney:
    @pytest.mark.parametrize(
        ("reform", "dollars"),
        [
            ({"income_rate_change": -0.05, "income_rate_change_threshold": 0.0}, 1e-6),
            ({"income_rate_change": 0.026, "income_rate_change_threshold": 400_000.0}, 1e-6),
            ({"salt_cap": None}, 1e-6),
            ({"mortgage_interest_limit": 0.0}, 1e-6),
            # The credit shrinks by $50 for each $1,000 begun, a step that is typed in.
            ({"ctc_amount": 3_000.0}, 50),
        ],
        ids=("every rate", "top rate", "SALT cap", "mortgage interest", "child credit"),
    )
    def test_a_larger_unit_changes_nobodys_share(self, reform, dollars):
        """Prices alone change nothing. A split moves because incomes outgrow the law's amounts."""
        families = households_in(2030).iloc[::20]
        changes = []
        for factor in (1.0, 1.3):
            people = families.assign(
                **{name: families[name] * factor for name in MONEY if name in families}
            )
            calculator = _calculator_in_2030(factor)
            proposal = {
                name: amount if name == "income_rate_change" else _times(amount, factor)
                for name, amount in reform.items()
            }
            before = calculator.calculate(people)["final_tax"].to_numpy()
            after = calculator.apply_reform(people, proposal)["final_tax"].to_numpy()
            changes.append((after - before) / factor)
        assert np.count_nonzero(np.abs(changes[0]) > 1) > 50
        np.testing.assert_allclose(changes[1], changes[0], rtol=1e-9, atol=dollars)
        weights = families["weight"].to_numpy()
        totals = [float((change * weights).sum()) for change in changes]
        assert totals[1] == pytest.approx(totals[0], rel=1e-4)


class TestTheLawOfAYear:
    def test_the_law_of_2025_is_the_one_typed_into_the_calculator(self):
        """Its brackets and minimum tax are the IRS's. CBO's tables give the same ones."""
        worked_out, typed = calculator_in(2025), MicroTaxCalculator(year=2025)
        for name in (
            "brackets_single",
            "brackets_mfj",
            "brackets_head",
            "rates_single",
            "rates_mfj",
            "amt_exemption_single",
            "amt_exemption_married",
            "amt_phaseout_threshold_single",
            "amt_phaseout_threshold_married",
            "amt_phaseout_rate",
            "amt_threshold",
        ):
            assert getattr(worked_out, name) == pytest.approx(getattr(typed, name)), name
        # CBO's tables have no brackets for gains. Those of 2023 rise with prices here.
        for name in ("ltcg_thresholds_single", "ltcg_thresholds_married", "ltcg_thresholds_head"):
            assert getattr(worked_out, name) == pytest.approx(getattr(typed, name), rel=2e-3), name

    def test_the_law_of_july_2025_is_in_it(self):
        """The two amounts it raised for 2025 are not in the calculator's typed ones."""
        worked_out, typed = calculator_in(2025), MicroTaxCalculator(year=2025)
        assert (typed.std_deduction_single, worked_out.std_deduction_single) == (15_000, 15_750)
        assert (typed.ctc_amount, worked_out.ctc_amount) == (2_000, 2_200)

    def test_the_rules_that_begin_or_end_in_a_year(self):
        before, first, last, after = (calculator_in(year) for year in (2025, 2026, 2028, 2030))
        assert (before.gift_floor, before.gift_limits, before.top_bracket_limit) == (0, (0, 0), 0)
        for calculator in (first, last, after):
            assert calculator.gift_floor == 0.005
            assert calculator.gift_limits == (2_000, 1_000)
            assert calculator.top_bracket_limit == pytest.approx(2 / 37)
            assert calculator.amt_phaseout_rate == 0.5
        assert (before.amt_phaseout_rate, calculator_in(2029).has_senior_deduction) == (0.25, False)
        assert before.has_senior_deduction and first.has_senior_deduction
        assert last.has_senior_deduction and not after.has_senior_deduction
        assert first.salt_cap.limitation_amount == 40_400
        assert after.salt_cap.limitation_amount == 10_000

    def test_amounts_that_the_law_fixes_stay_where_they_are(self):
        for year in (2023, 2035):
            calculator = calculator_in(year)
            assert (calculator.niit_threshold_single, calculator.niit_threshold_married) == (
                200_000,
                250_000,
            )
            assert calculator.ctc_phaseout_start_married == 400_000


class TestBesideCboAndTheIrs:
    @pytest.mark.parametrize(
        ("year", "here"), [(2023, 2_272.2), (2026, 2_767.4), (2035, 4_030.1)]
    )
    def test_the_income_tax_before_credits(self, year, here):
        """The plan allows a tenth. A reading, not a target: nothing is set to come closer."""
        tax = calculator_in(year).calculate(households_in(year))
        before = np.maximum(tax["income_tax_before_credits"], tax["amt_tax"])
        found = float((before * tax["filing_weight"]).sum()) / 1e9
        assert found == pytest.approx(here, abs=0.5)
        assert found == pytest.approx(
            series(EDITION, "rev_iit_tax_before_credits")[year], rel=0.10
        )

    @pytest.mark.parametrize(
        ("year", "here", "cbo"), [(2023, 15.2, 15.1), (2026, 21.8, 21.9), (2030, 12.3, 22.6)]
    )
    def test_the_returns_that_itemize(self, year, here, cbo):
        """CBO expects many more after 2029, when the cap falls. The deductions grow with
        average income here, and CBO's grow faster (``REVIEW_salt_method.md``)."""
        tax = calculator_in(year).calculate(households_in(year))
        itemize = tax["itemized_after_salt_cap"] > tax["std_deduction"]
        assert float(tax["filing_weight"][itemize].sum()) / 1e6 == pytest.approx(here, abs=0.05)
        assert series(EDITION, "rev_iit_returns_itemized")[year] == pytest.approx(cbo, abs=0.05)

    def test_the_income_tax_of_2023_by_class_of_income(self):
        """Above $50,000 every class of the IRS's Table 1.1 is within 7%, and none is under.

        The calculator leaves out the credits for education, energy and foreign taxes. Below
        $50,000 it takes off the credits that are paid out, which the IRS's column does not.
        """
        families = households_in(2023)
        tax = calculator_in(2023).calculate(families)
        paid = (tax["final_tax"] * tax["filing_weight"]).to_numpy() / 1e9
        income = tax["agi"].to_numpy()
        gaps = {}
        for row in IRSSOIData().get_bracket_distribution(2023):
            if row.agi_floor >= 50_000:
                here = (income >= row.agi_floor) & (income < (row.agi_ceiling or np.inf))
                gaps[row.agi_floor] = paid[here].sum() / row.total_tax - 1
        assert len(gaps) == 10
        assert min(gaps.values()) > -0.005
        assert max(gaps.values()) < 0.07


def test_the_methods_document_prints_the_law_and_the_check_with_cbo():
    """Its section "The Families and the Law of a Year" has a table of each."""
    path = Path(__file__).resolve().parent.parent / "docs" / "METHODOLOGY.md"
    printed = path.read_text(encoding="utf-8").splitlines()

    law = [calculator_in(year) for year in (2023, 2026, 2030)]

    def row(name: str, cells: list[str]) -> str:
        return f"| {name} | " + " | ".join(cells) + " |"

    def pair(single: str, joint: str) -> list[str]:
        return [f"${getattr(c, single):,.0f} and ${getattr(c, joint):,.0f}" for c in law]

    for expected in (
        row(
            "Standard deduction, single and joint",
            pair("std_deduction_single", "std_deduction_married"),
        ),
        row("Child credit", [f"${c.ctc_amount:,.0f}" for c in law]),
        row(
            "Exemption from the minimum tax, single and joint",
            pair("amt_exemption_single", "amt_exemption_married"),
        ),
        row(
            "It shrinks above",
            pair("amt_phaseout_threshold_single", "amt_phaseout_threshold_married"),
        ),
        row("By", [f"{100 * c.amt_phaseout_rate:.0f} cents a dollar" for c in law]),
        row(
            "Cap on state and local taxes",
            [
                f"${c.salt_cap.limitation_amount:,.0f}"
                + (", less at high incomes" if c.salt_cap.threshold_amount else "")
                for c in law
            ],
        ),
    ):
        assert expected in printed

    for year in (2023, 2026, 2030, 2035):
        tax = calculator_in(year).calculate(households_in(year))
        people = tax["filing_weight"]
        before = np.maximum(tax["income_tax_before_credits"], tax["amt_tax"])
        itemize = tax["itemized_after_salt_cap"] > tax["std_deduction"]
        assert (
            row(
                str(year),
                [
                    f"${float((before * people).sum()) / 1e9:,.0f}B",
                    f"${series(EDITION, 'rev_iit_tax_before_credits')[year]:,.0f}B",
                    f"{float(people[itemize].sum()) / 1e6:.1f} million",
                    f"{series(EDITION, 'rev_iit_returns_itemized')[year]:.1f} million",
                ],
            )
            in printed
        )


def _single(**columns: float) -> pd.DataFrame:
    return _family(married=0, **columns)


def _couple(**columns: float) -> pd.DataFrame:
    return _family(married=1, **columns)


def _family(**columns: float) -> pd.DataFrame:
    """One return of a person of 45, or a couple, that has wages alone."""
    family = {
        "wages": columns["agi"],
        "capital_gains": 0.0,
        "dividend_income": 0.0,
        "interest_income": 0.0,
        "social_security": 0.0,
        "unemployment": 0.0,
        "children": 0,
        "weight": 1.0,
        "age_head": 45,
        "age_spouse": 45 if columns["married"] else 0,
        "state_and_local_taxes": 0.0,
        "itemized_deductions": 0.0,
        "charitable_deductions": 0.0,
        "mortgage_interest": 0.0,
        **columns,
    }
    return pd.DataFrame([family])


class TestTheRulesByHand:
    """The amounts of 2026: a standard deduction of $16,100 and $32,200 for a couple."""

    @staticmethod
    def _taxable(family: pd.DataFrame, year: int = 2026) -> float:
        return float(calculator_in(year).calculate(family)["taxable_income"].iloc[0])

    def test_itemized_gifts_count_above_half_a_percent_of_income(self):
        family = _single(
            agi=200_000.0,
            state_and_local_taxes=10_000.0,
            mortgage_interest=20_000.0,
            charitable_deductions=5_000.0,
            itemized_deductions=35_000.0,
        )
        assert self._taxable(family) == pytest.approx(200_000 - 10_000 - 20_000 - (5_000 - 1_000))
        assert self._taxable(family, 2025) == pytest.approx(200_000 - 35_000)

    def test_some_gifts_count_beside_the_standard_deduction(self):
        gave = {"charitable_deductions": 3_000.0, "itemized_deductions": 3_000.0}
        assert self._taxable(_couple(agi=100_000.0, **gave)) == 100_000 - 32_200 - 2_000
        assert self._taxable(_single(agi=100_000.0, **gave)) == 100_000 - 16_100 - 1_000
        little = {"charitable_deductions": 400.0, "itemized_deductions": 400.0}
        assert self._taxable(_single(agi=100_000.0, **little)) == 100_000 - 16_100 - 400
        assert self._taxable(_single(agi=100_000.0, **gave), 2025) == 100_000 - 15_750

    def test_the_top_bracket_takes_back_two_thirty_sevenths_of_itemized_deductions(self):
        """It begins at $640,600 for one person. Below it a deducted dollar keeps its worth."""
        itemized = {
            "state_and_local_taxes": 10_000.0,
            "mortgage_interest": 40_000.0,
            "itemized_deductions": 50_000.0,
        }
        high = self._taxable(_single(agi=2_000_000.0, **itemized))
        assert high == pytest.approx(2_000_000 - 50_000 * (1 - 2 / 37))
        assert self._taxable(_single(agi=600_000.0, **itemized)) == 550_000
        # Part of the deductions reaches into the bracket, and only that part is cut.
        part = self._taxable(_single(agi=660_600.0, **itemized))
        assert part == pytest.approx(610_600 + 20_000 * 2 / 37)

    def test_the_deduction_for_older_people_shrinks_and_ends(self):
        """$6,000 each, less 6 cents for each dollar of a couple's income above $150,000."""
        older = {"age_head": 70, "age_spouse": 70}
        standard = 32_200 + 2 * 1_650
        assert self._taxable(_couple(agi=140_000.0, **older)) == 140_000 - standard - 12_000
        assert self._taxable(_couple(agi=200_000.0, **older)) == 200_000 - standard - 6_000
        assert self._taxable(_couple(agi=300_000.0, **older)) == 300_000 - standard
        assert self._taxable(_couple(agi=140_000.0, age_head=70)) == (
            140_000 - 32_200 - 1_650 - 6_000
        )
        in_2029 = calculator_in(2029)
        assert self._taxable(_couple(agi=140_000.0, **older), 2029) == pytest.approx(
            140_000 - in_2029.std_deduction_married - 2 * in_2029.additional_deduction_married
        )

    def test_the_minimum_tax_allows_mortgage_interest_and_no_state_taxes(self):
        """At this income nothing is left of the exemption, which 50 cents a dollar take back."""
        family = _single(
            agi=1_000_000.0,
            state_and_local_taxes=60_000.0,
            mortgage_interest=100_000.0,
            itemized_deductions=160_000.0,
        )
        minimum = float(calculator_in(2026).calculate(family)["amt_tax"].iloc[0])
        assert minimum == pytest.approx(0.26 * 244_500 + 0.28 * (900_000 - 244_500))

    def test_a_deduction_beside_either_choice_lowers_both_taxes(self):
        plain = _single(agi=1_000_000.0)
        with_business = plain.assign(deductions_beside=50_000.0)
        calculator = calculator_in(2026)
        before, after = (calculator.calculate(f).iloc[0] for f in (plain, with_business))
        assert before["taxable_income"] - after["taxable_income"] == 50_000
        assert before["amt_tax"] - after["amt_tax"] == pytest.approx(0.28 * 50_000)


class TestTheFamiliesOfAYear:
    def test_every_income_grows_with_income_per_return_and_the_file_with_returns(self):
        file, families = load_default_population(), households_in(2026)
        assert len(file) == len(families)
        incomes = income_per_return_growth(EDITION, 2023, 2026)
        returns = series(EDITION, "rev_iit_returns_total")
        for name in MONEY:
            if name in file:
                np.testing.assert_allclose(families[name], file[name] * incomes)
        for name in WEIGHTS:
            grown = file[name] * (returns[2026] / returns[2023])
            np.testing.assert_allclose(families[name], grown)
        same = [name for name in file if name not in (*MONEY, *WEIGHTS)]
        pd.testing.assert_frame_equal(families[same], file[same])

    def test_tips_overtime_and_car_loans_add_up_to_what_people_claim(self):
        """Nobody of 65 or more has them here, and they are gone in 2029."""
        families = households_in(2026)
        in_2029 = households_in(2029)
        growth = income_per_return_growth(EDITION, 2026, 2029)
        for_pay_and_cars = families["deductions_beside"] - in_2029["deductions_beside"] / growth
        total = float((for_pay_and_cars * families["weight"]).sum())
        assert total == pytest.approx(sum(claimed_by_band(2026)), rel=1e-9)
        older = families[["age_head", "age_spouse"]].max(axis=1) >= 65
        assert float(for_pay_and_cars[older].abs().max()) == pytest.approx(0.0, abs=1e-6)

    def test_a_caller_may_change_its_copy(self):
        families = households_in(2026)
        families["wages"] = 0.0
        assert households_in(2026)["wages"].sum() > 0


def test_the_second_estimate_is_the_total_of_the_table_of_the_page():
    """It counts the change of the first year ten times, with the sign of the deficit."""
    import api
    from fiscal_model.models.comparison import TPCMicrosimModel
    from fiscal_model.preset_ids import resolve_preset
    from fiscal_model.result_views import distribution_view

    policy, use_real_data = api._build_preset_policy(resolve_preset("top-rate-39-6"))
    scorer = api.FiscalPolicyScorer(start_year=2026, use_real_data=use_real_data)
    table = distribution_view(policy, scorer.score_policy(policy))["groupings"]["quintile"]
    estimate = TPCMicrosimModel().score(policy)
    assert estimate.ten_year_cost == pytest.approx(-10 * table["own_total_billions"], rel=1e-6)
