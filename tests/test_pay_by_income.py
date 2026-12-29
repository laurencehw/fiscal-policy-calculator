"""People's pay by the income of their family: ``fiscal_model/pay_by_income.py``.

The tables on the payroll tax pages rest on it. The first part checks the IRS's counts on file,
the second that the household file meets them and that nothing else about it moves, and the third
the tax that one person or family owes. The tables themselves are in
``tests/test_who_pays_tables.py`` and the comparisons with published ones in
``tests/test_benchmark_runners.py``.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import api
from fiscal_model import pay_by_income as pay
from fiscal_model.cbo_income_detail import series
from fiscal_model.data.irs_soi import IRSSOIData
from fiscal_model.distribution_laws import first_year_in_force
from fiscal_model.edition import EDITIONS
from fiscal_model.microsim.population import load_default_population
from fiscal_model.payroll import (
    PayrollTaxPolicy,
    average_wage_growth,
    create_expand_niit,
    create_ss_cap_90_percent,
    create_ss_eliminate_cap,
    ssa_earners_above,
    taxable_maximum,
)
from fiscal_model.policies import PolicyType
from fiscal_model.preset_ids import label_for_preset_id

pytestmark = pytest.mark.usefixtures("february_2026")

ROOT = Path(__file__).resolve().parents[1]
CLASSES = pay.irs_classes()
BELOW_THE_MADE_UP = [i for i, c in enumerate(CLASSES) if 0 < c.floor < pay.MADE_UP_FROM]
MADE_UP = [i for i, c in enumerate(CLASSES) if c.floor >= pay.MADE_UP_FROM]


def _named(position: int) -> str:
    return f"{CLASSES[position].floor:.0f}"


def _class_of(income: pd.Series) -> np.ndarray:
    return pay._class_of(income.to_numpy(dtype=float), [c.floor for c in CLASSES])


class TestTheIrssCounts:
    def test_the_classes_are_the_ones_of_the_irss_table_of_returns(self):
        on_file = [
            float(b.agi_floor)
            for b in IRSSOIData().get_bracket_distribution(pay.PAY_YEAR)
            if b.agi_floor > 0
        ]
        assert [c.floor for c in CLASSES][1:] == on_file
        assert CLASSES[0].floor < 0

    def test_the_wages_are_the_ones_cbo_reports_for_the_year(self):
        """Two readings of the same returns: table 1.4 and CBO's own table of incomes."""
        wages = sum(c.wages for c in CLASSES) / 1e9
        assert wages == pytest.approx(10_204.1, abs=0.1)
        assert wages == pytest.approx(series("cbo_feb_2026", "rev_iit_wages")[2023], rel=0.01)
        assert sum(c.returns_with_wages for c in CLASSES) / 1e6 == pytest.approx(128.6, abs=0.05)

    def test_the_other_totals(self):
        assert sum(c.self_employment_tax for c in CLASSES) / 1e9 == pytest.approx(81.1, abs=0.05)
        assert sum(c.returns_over for c in CLASSES) / 1e6 == pytest.approx(7.66, abs=0.005)
        assert sum(c.pay_over for c in CLASSES) / 1e9 == pytest.approx(1_751.2, abs=0.1)
        assert sum(c.returns_with_profits for c in CLASSES) / 1e6 == pytest.approx(4.14, abs=0.005)
        assert sum(c.profits for c in CLASSES) / 1e9 == pytest.approx(797.5, abs=0.1)

    def test_no_count_is_larger_than_the_returns_of_its_class(self):
        returns = {
            float(b.agi_floor): float(b.num_returns)
            for b in IRSSOIData().get_bracket_distribution(pay.PAY_YEAR)
        }
        for c in CLASSES[1:]:
            for count in (c.returns_with_wages, c.returns_over, c.returns_with_profits):
                assert 0 <= count <= returns[c.floor], c.floor

    def test_the_contributions_add_up_to_their_tables_totals(self):
        rows = pay._read("retirement_contributions_2023.csv")
        who = sum(row["who_contribute"] for row in rows)
        paid_in = sum(row["who_contribute"] * row["average_contribution"] for row in rows)
        assert sum(row["with_wages"] for row in rows) == 146_669_608
        assert who == 69_033_507
        assert paid_in / who == pytest.approx(6_946, abs=1)

    def test_the_file_can_be_built_again(self):
        """Needs the copy: PAY_BY_INCOME_SOURCE=<file> (``--source-file`` of the script)."""
        source = os.environ.get("PAY_BY_INCOME_SOURCE")
        if not source:
            pytest.skip("the copy of the IRS's tables is not in the repository")
        from scripts.build_pay_by_income import OUT_PATH, build, read_source, render

        assert render(build(read_source(Path(source)))) == OUT_PATH.read_text(encoding="utf-8")

    def test_the_maximum_is_the_one_every_projection_has_for_the_year(self):
        assert {taxable_maximum(pay.PAY_YEAR, edition) for edition in EDITIONS} == {pay.MAXIMUM}


@pytest.fixture(scope="module")
def before() -> pd.DataFrame:
    return load_default_population()


@pytest.fixture(scope="module")
def after(before) -> pd.DataFrame:
    """The same families in the same order, with their new weights and their pay.

    The families in the made-up classes that have no pay follow at the end.
    """
    return pay._families_with_pay()


class TestTheMatch:
    @pytest.mark.parametrize("position", BELOW_THE_MADE_UP, ids=_named)
    def test_a_class_has_the_pay_that_the_irs_counts(self, before, after, position):
        irs = CLASSES[position]
        filed = before["filing_weight"].to_numpy(dtype=float) > 0
        rows = after.iloc[: len(before)][(_class_of(before["agi"]) == position) & filed]
        weight = rows["weight"].to_numpy(dtype=float)
        # A return's weight has the people of its household who file nothing in it as well.
        other = (before["weight"] - before["filing_weight"]).loc[rows.index].to_numpy(dtype=float)
        weight = weight - other
        wages = rows["wages"].to_numpy(dtype=float)
        assert weight @ (wages > 0) == pytest.approx(irs.returns_with_wages, rel=1e-6)

        both = rows["wages"].to_numpy(dtype=float)
        second = rows["wages_spouse"].to_numpy(dtype=float)
        couple = rows["married"].to_numpy() == 1
        earnings = 0.9235 * np.maximum(rows["self_employment"].to_numpy(dtype=float), 0.0)
        partner_owns = couple & (second < both - second)
        own_pay = np.where(partner_owns, rows["partner_pay"], rows["pay"]) - earnings
        tax = pay._self_employment_tax(earnings, own_pay)
        assert weight @ tax == pytest.approx(irs.self_employment_tax, rel=1e-6)

        if irs.floor >= pay.WAGES_FROM:
            assert weight @ wages == pytest.approx(irs.wages, rel=1e-6)
        limit = np.where(couple, 250_000.0, 200_000.0)
        over = np.maximum(rows["pay"] + rows["partner_pay"] - limit, 0.0)
        if irs.floor >= 200_000:
            assert weight @ (over > 0) == pytest.approx(irs.returns_over, rel=1e-6)
            assert weight @ over == pytest.approx(irs.pay_over, rel=1e-6)

    def test_nothing_else_about_the_file_moves(self, before, after):
        """Couples, other returns and incomes stay class by class, and so do those who don't file."""
        assert after["weight"].sum() == pytest.approx(before["weight"].sum(), rel=1e-9)
        for column in ("agi", "married"):
            values = [
                np.bincount(
                    _class_of(file["agi"]),
                    weights=file["weight"] * file[column],
                    minlength=len(CLASSES),
                )
                for file in (before, after)
            ]
            assert values[1] == pytest.approx(values[0], rel=1e-6), column
        returns = [
            np.bincount(_class_of(file["agi"]), weights=file["weight"], minlength=len(CLASSES))
            for file in (before, after)
        ]
        assert returns[1] == pytest.approx(returns[0], rel=1e-6)
        same_people = after.iloc[: len(before)]
        nobody_files = (before["filing_weight"] == 0).to_numpy()
        assert same_people["weight"][nobody_files].to_numpy() == pytest.approx(
            before["weight"][nobody_files].to_numpy()
        )

    def test_the_score_of_no_page_sees_these_weights(self, before):
        """They belong to the tables on payroll taxes alone."""
        pay._families_with_pay()
        assert load_default_population()["weight"].to_numpy() == pytest.approx(
            before["weight"].to_numpy()
        )
        assert "pay" not in load_default_population().columns

    def test_no_family_stands_for_far_more_than_before(self, before, after):
        """The plan's rule for the classes below $10,000: no more than happens in the others."""
        grew = after["weight"].to_numpy()[: len(before)] / before["weight"].to_numpy()
        low = before["agi"].to_numpy() < pay.WAGES_FROM
        made_up = before["agi"].to_numpy() >= pay.MADE_UP_FROM
        assert grew[low].max() == pytest.approx(6.6, abs=0.05)
        assert grew[~low & ~made_up].max() == pytest.approx(11.5, abs=0.05)
        assert grew.min() > 0

    @pytest.mark.parametrize("position", MADE_UP, ids=_named)
    def test_the_made_up_records_get_the_irss_pay(self, before, after, position):
        irs = CLASSES[position]
        rows = after[_class_of(after["agi"]) == position]
        weight = rows["weight"].to_numpy(dtype=float)
        assert weight @ (rows["pay"] > 0) == pytest.approx(irs.returns_over, rel=1e-6)
        limit = np.where(rows["married"] == 1, 250_000.0, 200_000.0)
        assert weight @ np.maximum(rows["pay"] - limit, 0.0) == pytest.approx(
            irs.pay_over, rel=1e-6
        )
        # Nobody made up has a partner with pay, and the class has as many families as before.
        assert (rows["partner_pay"] == 0).all()
        assert weight.sum() == pytest.approx(
            before["weight"][_class_of(before["agi"]) == position].sum()
        )

    def test_workers_put_aside_the_irss_share_of_their_wages(self, before):
        rows = pay._read("retirement_contributions_2023.csv")
        floors = [row["income_floor"] for row in rows]
        income = before["agi"].to_numpy(dtype=float)
        second = before["wages_spouse"].to_numpy(dtype=float)
        wages = np.stack([before["wages"].to_numpy(dtype=float) - second, second])
        returns = before["filing_weight"].to_numpy(dtype=float)
        saved = pay._put_aside(wages, returns, income)

        assert saved.max() <= pay.CONTRIBUTION_LIMIT
        assert (saved <= wages).all()
        assert (saved[:, income >= pay.MADE_UP_FROM] == 0).all()
        # Below $200,000 the made-up records play no part, and the shares are the IRS's.
        irs_wages = np.zeros(len(rows))
        for c in CLASSES:
            irs_wages[np.searchsorted(floors, max(c.floor, 0.0), side="right") - 1] += c.wages
        group = pay._class_of(income, floors)
        for position, row in enumerate(rows[:-1]):
            theirs = group == position
            share = (saved[:, theirs] @ returns[theirs]).sum() / (
                wages[:, theirs] @ returns[theirs]
            ).sum()
            paid_in = row["who_contribute"] * row["average_contribution"]
            assert share == pytest.approx(paid_in / irs_wages[position], rel=1e-6)


class TestHighPay:
    def test_the_people_above_the_maximum_beside_social_securitys_count(self):
        """Social Security counts one person's wages, whatever their family has. Nothing is set
        from its table here."""
        people, dollars = pay.pay_above(pay.MAXIMUM)
        their_people, their_wages = ssa_earners_above(pay.MAXIMUM, pay.PAY_YEAR)
        assert people == pytest.approx(their_people, rel=0.02)
        # Its wages leave out what self-employed people earn, which is in the file's pay.
        above = their_wages - pay.MAXIMUM * their_people
        assert above < dollars < 1.2 * above

    def test_the_methods_document_quotes_them(self):
        text = " ".join((ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8").split())
        said = re.search(
            r"With these weights ([\d.]+) million people are paid more than the \$([\d,]+) maximum "
            r"of 2023, and \$([\d,]+) billion of pay is above it",
            text,
        )
        assert said is not None
        people, dollars = pay.pay_above(pay.MAXIMUM)
        assert said.groups() == (
            f"{people / 1e6:.1f}",
            f"{pay.MAXIMUM:,.0f}",
            f"{dollars / 1e9:,.0f}",
        )

    def test_what_the_file_has_before_these_weights(self, before):
        """Why it is weighted again: its wages are the IRS's, its self-employment tax is not."""
        text = " ".join((ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8").split())
        group = _class_of(before["agi"])
        returns = before["filing_weight"].to_numpy(dtype=float)
        wages, second = (before[c].to_numpy(dtype=float) for c in ("wages", "wages_spouse"))
        counted = np.bincount(group, weights=returns * wages, minlength=len(CLASSES))
        gaps = [
            counted[i] / irs.wages - 1.0
            for i, irs in enumerate(CLASSES)
            if irs.floor >= pay.WAGES_FROM
        ]
        assert 0.03 < max(map(abs, gaps)) < 0.04
        assert "from $10,000 of income up its wages are within 4% of the IRS's" in text

        # The partner with the lower wages has a couple's business.
        earnings = pay.SELF_EMPLOYMENT_SHARE * before["self_employment"].clip(lower=0.0)
        tax = pay._self_employment_tax(
            earnings.to_numpy(dtype=float),
            np.where(before["married"] == 1, np.minimum(second, wages - second), wages),
        )
        owed = np.bincount(group, weights=returns * tax, minlength=len(CLASSES))

        def beside_the_irs(low: float, high: float) -> float:
            rows = [i for i, irs in enumerate(CLASSES) if low <= irs.floor < high]
            return owed[rows].sum() / sum(CLASSES[i].self_employment_tax for i in rows)

        assert (
            f"it has {beside_the_irs(10_000, 100_000):.0%} of the IRS's self-employment tax on "
            f"returns with $10,000 to $100,000 of income, and "
            f"{beside_the_irs(200_000, 1_000_000) - 1:.0%} more than the IRS on those with "
            f"$200,000 to $1 million"
        ) in text

    @pytest.mark.parametrize("position", MADE_UP, ids=_named)
    def test_wages_are_the_same_part_of_every_made_up_income(self, before, position):
        """So nobody in a class stands out by pay, and the table on pay sets it."""
        rows = before[_class_of(before["agi"]) == position]
        part = rows["wages"] / rows["agi"]
        assert part.max() == pytest.approx(part.min(), rel=1e-6)
        assert CLASSES[position].floor >= pay.MADE_UP_FROM == 1_000_000.0


class TestOneTax:
    def test_the_tax_on_pay_from_a_business_of_ones_own(self):
        earnings = np.array([92_350.0, 92_350.0, 92_350.0, 369.0, 370.0])
        wages = np.array([0.0, 150_000.0, 500_000.0, 0.0, 0.0])
        assert pay._self_employment_tax(earnings, wages).tolist() == pytest.approx(
            [
                0.153 * 92_350,
                0.124 * 10_200 + 0.029 * 92_350,
                0.029 * 92_350,
                # Earnings below $400, times 92.35%.
                0.0,
                0.153 * 370,
            ]
        )

    def test_partners_are_taxed_one_by_one(self, monkeypatch):
        """Two people with $150,000 each are below the maximum, and one with $300,000 isn't."""
        growth = average_wage_growth(pay.PAY_YEAR, 2026)
        families = pd.DataFrame(
            {
                "married": [1, 1, 0],
                "weight": [1.0, 1.0, 1.0],
                "pay": [150_000.0, 300_000.0, 220_000.0],
                "partner_pay": [150_000.0, 0.0, 0.0],
            }
        )
        monkeypatch.setattr(pay, "_families_with_pay", lambda: families)
        maximum = taxable_maximum(2026) / growth
        cap = pay.changes_by_return(create_ss_eliminate_cap(), 2026)["tax_change"]
        assert cap.tolist() == pytest.approx(
            [0.0, 0.124 * (300_000 - maximum), 0.124 * (220_000 - maximum)]
        )
        # The extra tax for Medicare goes by the family's pay together. Its limits are not
        # indexed, so in dollars of 2023 they are lower.
        extra = pay.tax_by_return([], 2026, extra_rate=0.01)["tax_change"]
        assert extra.tolist() == pytest.approx(
            [
                0.01 * (300_000 - 250_000 / growth),
                0.01 * (300_000 - 250_000 / growth),
                0.01 * (220_000 - 200_000 / growth),
            ]
        )

    def test_which_rates_a_design_changes(self):
        def bands(year: int = 2026, **design) -> list[tuple[float, float, float]]:
            policy = PayrollTaxPolicy(
                name="", description="", policy_type=PolicyType.PAYROLL_TAX, **design
            )
            return pay.rates_changed(policy, year)

        maximum = taxable_maximum(2026)
        assert bands() == []
        assert bands(ss_rate_change=0.01) == [(0.0, maximum, 0.01)]
        assert bands(medicare_rate_change=0.01) == [(0.0, np.inf, 0.01)]
        assert bands(ss_eliminate_cap=True) == [(maximum, np.inf, 0.124)]
        # A typed-in amount says how much, and the design still says from whom.
        assert bands(ss_eliminate_cap=True, annual_revenue_change_billions=100.0) == [
            (maximum, np.inf, 0.124)
        ]

    def test_a_rate_that_rises_in_steps_counts_from_its_first_year(self):
        label = label_for_preset_id("ss-payroll-rate-13-4")
        policy, _ = api._build_preset_policy(label, start_year=2026)
        assert pay.rates_changed(policy, 2027) == []
        assert pay.rates_changed(policy, 2028) != []
        assert first_year_in_force(policy) == 2028
        assert first_year_in_force(create_ss_cap_90_percent()) == (
            create_ss_cap_90_percent().start_year
        )


class TestActiveOwners:
    def test_a_class_has_the_irss_profits(self):
        families = pay._families_with_profits()
        group = _class_of(families["agi"])
        weight = families["weight"].to_numpy(dtype=float)
        profits = families["profits"].to_numpy(dtype=float)
        for position, irs in enumerate(CLASSES):
            theirs = group == position
            if irs.floor < 0:
                # The file has no return in the class without income, so no profits either.
                assert weight[theirs] @ profits[theirs] == 0
                continue
            assert weight[theirs] @ (profits[theirs] > 0) == pytest.approx(
                irs.returns_with_profits, rel=1e-6
            )
            assert weight[theirs] @ profits[theirs] == pytest.approx(irs.profits, rel=1e-6)
        assert (weight >= 0).all()
        assert weight.sum() == pytest.approx(load_default_population()["weight"].sum())

    def test_the_tax_is_owed_above_the_limits_alone(self):
        owed = pay.changes_by_return(create_expand_niit(), 2026)
        growth = average_wage_growth(pay.PAY_YEAR, 2026)
        limit = np.where(owed["married"] == 1, 250_000.0, 200_000.0) / growth
        assert (owed["tax_change"][owed["agi"] <= limit] == 0).all()
        above = owed[(owed["agi"] > limit) & (owed["profits"] > 0)]
        assert (above["tax_change"] > 0).all()
        assert (above["tax_change"] <= 0.038 * above["profits"] + 1e-6).all()
        assert (above["tax_change"] <= 0.038 * (above["agi"] - limit[above.index]) + 1e-6).all()
