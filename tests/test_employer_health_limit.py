"""The limit on the employer health exclusion, against figures fixed in advance.

``planning/lanes/REVIEW_typed_in_pages.md`` wrote these down before the module
existed.
"""

from __future__ import annotations

import math
from statistics import NormalDist

import pytest

from fiscal_model.employer_health_limit import (
    FAMILY,
    INCOME_AND_PAYROLL_TAX,
    MEDIAN_PREMIUM,
    P75_PREMIUM,
    PERCENTILES_OF,
    PERCENTILES_STATED_IN,
    SAME_CALENDAR_YEAR_SHARE,
    SINGLE,
    EmployerHealthLimitPolicy,
    cbo_premium_curves,
    create_employer_health_limit,
    exclusion_cost,
    premium_curves,
    published_costs,
    share_above,
)
from fiscal_model.scoring import FiscalPolicyScorer

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")


def _score(policy: EmployerHealthLimitPolicy):
    scorer = FiscalPolicyScorer(start_year=policy.start_year, use_real_data=False)
    return scorer.score_policy(policy, dynamic=False)


def test_the_page_matches_the_pre_registration():
    result = _score(create_employer_health_limit())
    expected = [0, 0, 0, 0, -50.1, -74.3, -83.7, -93.9, -105.2, -117.7]
    assert list(result.final_deficit_effect) == pytest.approx(expected, abs=0.1)
    assert result.total_10_year_cost == pytest.approx(-524.9, abs=0.2)
    assert float(result.behavioral_offset.sum()) == 0.0


def test_the_published_comparison_matches_the_pre_registration():
    result = _score(create_employer_health_limit(start_year=2027))
    assert result.total_10_year_cost == pytest.approx(-656.1, abs=0.2)


def test_the_cost_follows_jct_and_then_cbos_growth():
    assert exclusion_cost(2030) == 327.3
    cbo = published_costs()[INCOME_AND_PAYROLL_TAX]
    assert exclusion_cost(2036) == pytest.approx(327.3 * cbo[2036] / cbo[2030])
    for year in (2025, 2037):
        with pytest.raises(ValueError, match="No cost of the exclusion"):
            exclusion_cost(year)


def test_the_share_above_the_median_matches_the_textbook_formula():
    """Half the plans are above their median. The dollars above it are fewer."""
    curves = cbo_premium_curves()
    normal = NormalDist()
    dollars = excess = 0.0
    for tier in curves.tiers:
        middle = MEDIAN_PREMIUM[tier.tier]
        sigma = math.log(P75_PREMIUM[tier.tier] / middle) / normal.inv_cdf(0.75)
        mean = middle * math.exp(sigma**2 / 2)
        dollars += tier.share_of_policies * mean
        excess += tier.share_of_policies * (mean * normal.cdf(sigma) - middle / 2)
    measured = share_above(
        MEDIAN_PREMIUM, PERCENTILES_OF, limits_in=PERCENTILES_STATED_IN, premiums=curves
    )
    assert measured == pytest.approx(excess / dollars)


def test_more_of_each_premium_passes_the_limit_every_year():
    policy = create_employer_health_limit()
    shares = [policy.share_taxed(year) for year in range(2029, 2037)]
    assert shares[0] == 0.0
    assert shares == sorted(shares)
    assert shares[1] == pytest.approx(0.204, abs=0.001)


def test_a_lower_limit_raises_more():
    lower = EmployerHealthLimitPolicy(
        name="probe", description="probe", start_year=2026, single_limit=10_000.0
    )
    assert _score(lower).total_10_year_cost < _score(create_employer_health_limit()).total_10_year_cost
    for wrong in (0.0, -1.0):
        with pytest.raises(ValueError, match="above zero"):
            EmployerHealthLimitPolicy(name="probe", description="probe", family_limit=wrong)


def test_the_december_2024_option_gets_the_same_method():
    """CBO publication 60557, Option 56, third alternative: -$697.0B, FY2025-2034.

    Its inputs come from the same documents one edition back: JCT's JCX-48-24 for
    the income tax through 2028, CBO's June 2024 publication 51298 for growth
    after it, and February 2024 prices.
    """
    vintage = "cbo_feb_2024"
    limits = {SINGLE: 10_000.0, FAMILY: 24_400.0}
    curves = premium_curves(
        limits,
        {SINGLE: 12_700.0, FAMILY: 31_300.0},
        percentiles_of=2026,
        stated_in=2028,
        price_vintage=vintage,
    )
    income_tax_2028 = 256.3
    both_taxes = {2028: 542, 2029: 567, 2030: 594, 2031: 623, 2032: 653, 2033: 683, 2034: 714}

    def share(year: int) -> float:
        if year < 2028:
            return 0.0
        return share_above(
            limits, year, limits_in=2028, premiums=curves, price_vintage=vintage
        )

    total = sum(
        income_tax_2028 * cost / both_taxes[2028]
        * (SAME_CALENDAR_YEAR_SHARE * share(year) + (1 - SAME_CALENDAR_YEAR_SHARE) * share(year - 1))
        for year, cost in both_taxes.items()
    )
    assert total == pytest.approx(501.0, abs=0.2)
