"""Deductions beside the standard one, and the refundable credits that lower the income tax."""

from __future__ import annotations

import numpy as np
import pytest

from fiscal_model import additional_deductions, tax_exemption
from fiscal_model.additional_deductions import (
    GIFTS_COST,
    gifts_without_itemizing,
    pay_and_car_deductions,
    refundable_share_by_class,
    senior_deduction,
)
from fiscal_model.cbo_income_detail import series
from fiscal_model.edition import current_edition
from fiscal_model.salt_itemizers import class_floors, returns_of
from fiscal_model.tax_exemption import TaxLimit, tax_cut
from fiscal_model.temporary_deductions import CLAIMS_TAX_YEAR, claims_growth, load_claims

#: A limit that reaches nobody, to look at today's tax.
NOBODY = TaxLimit(1.0, 1.0, 1.0, rate=1.0, reach=1.0, amounts_for=2026)


def test_a_person_of_65_deducts_six_thousand_until_the_income_line():
    joint = np.array([False, True])
    people = np.array([1.0, 2.0])

    def at(single: float, couple: float) -> list[float]:
        income = np.array([single, couple])[:, None, None, None]
        return np.asarray(senior_deduction(2026, income, people, joint)).ravel().tolist()

    assert at(60_000, 140_000) == pytest.approx([6_000, 12_000])
    assert at(125_000, 200_000) == pytest.approx([3_000, 6_000])
    assert at(175_000, 250_000) == pytest.approx([0, 0])
    assert senior_deduction(2029, np.zeros((2, 1, 1, 1)), people, joint) == 0.0


@pytest.mark.parametrize("year", [2025, 2028])
def test_what_people_deduct_for_pay_and_cars_is_treasurys_count(year):
    who = returns_of(current_edition(), year)
    older, _, _ = tax_exemption.older_returns(who)
    returns = who.count / who.income.shape[1] * (1.0 - older[:, None, None, None])
    deducted = float((returns * pay_and_car_deductions(year, who, older)).sum())
    claimed = sum(
        claim.claimants_millions
        * 1e6
        * claim.average_deduction_dollars
        * sum(claim.band_shares.values())
        * claims_growth(kind, year)
        for kind, claim in load_claims().items()
        if kind != "senior"
    )
    assert deducted == pytest.approx(claimed, rel=1e-6)


def test_pay_and_car_deductions_end_after_2028_and_at_the_top():
    """The law's limits by income are read in the year of the claims."""
    who = returns_of(current_edition(), CLAIMS_TAX_YEAR)
    older, _, _ = tax_exemption.older_returns(who)
    assert pay_and_car_deductions(2029, who, older) == 0.0
    deducted = np.asarray(pay_and_car_deductions(CLAIMS_TAX_YEAR, who, older))
    assert deducted[who.income[:, :, 0, 0] > 550_000].max() == 0.0
    assert deducted.max() < 25_000


def test_gifts_stop_at_the_laws_limits():
    income = np.array([[50_000.0, 500_000.0], [50_000.0, 500_000.0]])[:, :, None, None]
    joint = np.array([False, True])
    gifts = np.asarray(gifts_without_itemizing(2026, income, joint, 0.01))[:, :, 0, 0]
    assert gifts.tolist() == [[500, 1_000], [500, 2_000]]
    assert gifts_without_itemizing(2025, income, joint, 0.01) == 0.0


def test_the_deduction_for_gifts_costs_what_jct_expects():
    edition = current_edition()
    others = np.array(tax_exemption.share_of_other_credits(edition))

    def collected(share: float) -> float:
        run = tax_exemption._run(2026, None, others, share)
        return sum(run.tax_after_credits) - run.child_credit_refunds

    cost = collected(0.0) - collected(tax_exemption.share_given_to_charity(edition))
    assert cost == pytest.approx(GIFTS_COST / 1e9, rel=0.01)


def test_the_refundable_credits_are_the_irs_tables():
    """Table 3.3 for 2023: $750 million of them went against the tax of incomes from
    $30,000 to $40,000, where $22.5 billion was left after the child credit."""
    shares = refundable_share_by_class()
    assert len(shares) == len(class_floors())
    assert all(0.0 <= share < 0.1 for share in shares)
    at_30 = shares[class_floors().index(30_000.0)]
    assert at_30 == pytest.approx(0.0334, abs=0.0001)


def test_a_smaller_tax_pays_those_credits_out(monkeypatch):
    """Without them in the calculation, a limit would seem to cost less."""
    limit = tax_exemption.WORKING_AMERICANS_LIMIT
    others = np.array(tax_exemption.share_of_other_credits(current_edition()))
    with_them = tax_exemption._run(2026, limit, others, 0.0).cost
    zeros = tuple(0.0 for _ in class_floors())
    monkeypatch.setattr(tax_exemption, "refundable_share_by_class", lambda: zeros)
    without = tax_exemption._run(2026, limit, others, 0.0).cost
    assert 1.0 < with_them - without < 5.0


@pytest.mark.parametrize("year", [2026, 2027, 2028, 2030, 2035])
def test_todays_tax_is_close_to_cbos_projection(february_2026, year):
    """Nothing sets the model to this total. It rests on CBO's incomes and returns.

    It is a little over in every year. In 2022, the last year that CBO has as counted, the IRS's
    own total is 0.3% over CBO's line.
    """
    assert additional_deductions.current_edition() == "cbo_feb_2026"
    model = sum(tax_cut(year, NOBODY).tax_before_credits)
    projected = series("cbo_feb_2026", "rev_iit_tax_before_credits")[year]
    assert 1.007 < model / projected < 1.012
