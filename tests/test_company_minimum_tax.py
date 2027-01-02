"""The 15% minimum tax on large companies, from the one year that the IRS has counted.

The plan is ``planning/lanes/REVIEW_last_typed_amounts.md``, sections 4 and 7.
"""

from __future__ import annotations

import pytest

from fiscal_model import company_minimum_tax as tax
from fiscal_model.amt import (
    AMT_MODE_CURRENT_LAW,
    AMT_MODE_REPORTED,
    AMTPolicy,
    AMTType,
    create_repeal_corporate_amt,
)
from fiscal_model.cbo_baseline_data import economic_tables
from fiscal_model.policies import PolicyType
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.validation.specialized_benefits import validate_amt_policy

pytestmark = pytest.mark.usefixtures("february_2026")


def test_the_irs_prints_the_tax_twice_and_the_forms_add_up_to_a_little_less():
    lines = tax.amounts_of_2023()
    assert tax.tax_of_2023() == lines["table_11"] == lines["schedule_j_line_3"] == 5.3874
    forms = lines["form_4626_line_13_minimum_tax"]
    assert forms < tax.tax_of_2023()
    assert forms / tax.tax_of_2023() == pytest.approx(0.979, abs=0.001)


def test_a_tax_year_takes_its_profits_from_two_of_cbos_fiscal_years():
    profits = economic_tables()["cbo_feb_2026"]["corporate_profits"]
    assert profits[2023] == 3531.5 and profits[2024] == 3750.0  # as CBO prints them
    assert tax.company_profits(2023) == pytest.approx(0.75 * 3531.5 + 0.25 * 3750.0)


def test_the_tax_stays_the_same_share_of_profits():
    share = tax.share_of_profits()
    assert share == pytest.approx(0.0015, abs=0.00001)
    for year in (2023, 2026, 2030, 2035):
        assert tax.owed(year) == pytest.approx(share * tax.company_profits(year))
    assert tax.owed(2023) == pytest.approx(tax.tax_of_2023())


def test_the_tax_began_with_2023():
    assert tax.owed(2022) == 0.0
    assert tax.receipts(2022) == 0.0
    assert tax.receipts(2023) == pytest.approx(0.75 * tax.tax_of_2023())
    assert tax.receipts(2024) == pytest.approx(0.75 * tax.owed(2024) + 0.25 * tax.owed(2023))


def test_the_first_fiscal_year_has_three_quarters_of_a_tax_year():
    assert tax.receipts(2025, from_tax_year=2026) == 0.0
    assert tax.receipts(2026, from_tax_year=2026) == pytest.approx(0.75 * tax.owed(2026))
    assert tax.receipts(2027, from_tax_year=2026) == pytest.approx(tax.receipts(2027))


def test_a_projection_without_2023_takes_that_year_from_the_newest_one_that_has_it(monkeypatch):
    """Each projection's tables open three years before it does."""
    tables = {name: dict(table) for name, table in economic_tables().items()}
    share = tax.share_of_profits("cbo_jan_2025")
    later = {year: value for year, value in tables["cbo_feb_2026"]["corporate_profits"].items() if year > 2023}
    tables["cbo_feb_2026"]["corporate_profits"] = later
    monkeypatch.setattr(tax, "economic_tables", lambda: tables)
    assert tax.share_of_profits("cbo_feb_2026") == pytest.approx(share)
    assert tax.owed(2026, "cbo_feb_2026") == pytest.approx(share * (0.75 * later[2026] + 0.25 * later[2027]))


def test_the_page_costs_what_the_tax_would_have_brought_in():
    policy = create_repeal_corporate_amt(start_year=2026)
    assert policy.scores_by_year()
    assert policy.annual_revenue_change_billions is None
    effects = FiscalPolicyScorer(start_year=2026).score_policy(policy, dynamic=False).final_deficit_effect
    assert list(effects) == pytest.approx([tax.receipts(year, from_tax_year=2026) for year in range(2026, 2036)])
    assert sum(effects) == pytest.approx(66.3, abs=0.05)


def test_the_comparison_is_far_below_what_was_expected_in_2022():
    """Nothing is set to reach the Joint Committee's figure, and the gap stays in the average."""
    row = validate_amt_policy("repeal_corporate_amt", verbose=False)
    assert row.official_10yr == 222.2
    assert row.model_10yr == pytest.approx(53.9, abs=0.05)
    assert row.model_parameters["mode"] == AMT_MODE_CURRENT_LAW
    assert not row.model_parameters["calibrated_to_target"]


def test_only_ending_the_tax_can_be_scored():
    with pytest.raises(ValueError, match="prices a full repeal only"):
        _corporate(mode=AMT_MODE_CURRENT_LAW)
    with pytest.raises(ValueError, match="only ending the corporate minimum tax"):
        _corporate(mode=AMT_MODE_REPORTED, rate_change=0.01).estimate_static_revenue_effect(0.0)


def _corporate(**kwargs) -> AMTPolicy:
    return AMTPolicy(
        name="probe",
        description="probe",
        policy_type=PolicyType.CORPORATE_TAX,
        amt_type=AMTType.CORPORATE,
        **kwargs,
    )
