"""The limit on the employer health exclusion, on the page and beside CBO's options.

``planning/lanes/REVIEW_employer_health_cost.md`` has the ranges that were written
down before the first run.
"""

from __future__ import annotations

import math
from statistics import NormalDist

import pytest

from fiscal_model.cbo_tax_parameters import CPI_U, price_factor
from fiscal_model.employer_health_limit import (
    FAMILY,
    INCOME_AND_PAYROLL_TAX,
    INCOME_TAX,
    OPTIONS,
    PAYROLL_TAX,
    PREMIUM_GROWTH,
    SINGLE,
    TODAY,
    EmployerHealthLimitPolicy,
    chained_prices,
    create_employer_health_limit,
    exclusion_cost,
    income_tax_share,
    premium_curves,
    published_costs,
    share_above,
)
from fiscal_model.projections_by_date import consumer_prices
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.validation.cbo_scores import KNOWN_SCORES
from fiscal_model.validation.compare import validate_policy

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")


def _score(policy: EmployerHealthLimitPolicy):
    scorer = FiscalPolicyScorer(start_year=policy.start_year, use_real_data=False)
    return scorer.score_policy(policy, dynamic=False)


def test_the_page():
    result = _score(create_employer_health_limit())
    expected = [0, 0, 0, 0, -57.3, -85.1, -96.1, -108.1, -121.4, -136.2]
    assert list(result.final_deficit_effect) == pytest.approx(expected, abs=0.1)
    assert result.total_10_year_cost == pytest.approx(-604.3, abs=0.1)
    assert float(result.behavioral_offset.sum()) == 0.0


@pytest.mark.parametrize(
    ("row", "cbo", "here", "projection"),
    [
        ("cbo_opt56_employer_health_income_only", -697.0, -701.8, "cbo_feb_2024"),
        ("cbo2023_opt6_employer_health_income_only", -651.4, -556.0, "cbo_may_2022"),
    ],
)
def test_cbos_older_options_run_on_the_pages_method(row, cbo, here, projection):
    score = KNOWN_SCORES[row]
    chosen = OPTIONS[score.employer_health_option]
    assert score.expenditure_caps_by_tier == dict(chosen.median)
    assert score.effective_start_year == chosen.stated_in
    result = validate_policy(score)
    assert result.official_10yr == cbo
    assert result.model_10yr == pytest.approx(here, abs=0.1)
    assert result.scored_edition == projection


def test_the_option_behind_the_page_on_cbos_own_years():
    result = _score(create_employer_health_limit(start_year=2027))
    assert result.total_10_year_cost == pytest.approx(-756.6, abs=0.1)


def test_the_cost_is_cbos_projection_split_by_the_treasurys_list():
    costs = published_costs()
    assert costs["cbo_2026_07", INCOME_AND_PAYROLL_TAX][2030] == 603
    income = costs["treasury_2026_12", INCOME_TAX][2030]
    payroll = costs["treasury_2026_12", PAYROLL_TAX][2030]
    assert (income, payroll) == (370.56, 226.31)
    assert exclusion_cost(2030) == pytest.approx(603 * income / (income + payroll))
    assert exclusion_cost(2026) == pytest.approx(289.5, abs=0.1)
    assert exclusion_cost(2035) == pytest.approx(492.5, abs=0.1)
    assert income_tax_share(2026) == pytest.approx(0.61, abs=0.005)
    assert income_tax_share(2035) == pytest.approx(0.63, abs=0.005)
    for year in (2025, 2037):
        with pytest.raises(ValueError, match="No cost of the exclusion"):
            exclusion_cost(year)


def test_the_treasurys_two_parts_add_up_to_cbos_whole():
    """This is why the Treasury's list may split CBO's amount. The older list fits its own time."""
    costs = published_costs()
    for option in (TODAY, "december_2024"):
        whole = costs[OPTIONS[option].whole, INCOME_AND_PAYROLL_TAX]
        income = costs[OPTIONS[option].split, INCOME_TAX]
        payroll = costs[OPTIONS[option].split, PAYROLL_TAX]
        for year in range(max(min(whole), 2026), max(whole) + 1):
            assert (income[year] + payroll[year]) / whole[year] == pytest.approx(1, abs=0.045)


def test_the_joint_committees_amounts_are_smaller_and_set_nothing():
    """Its list counts a deduction that people could take instead (JCX-56-26, pp. 11 and 13)."""
    jct = published_costs()["jct_2026_12", INCOME_TAX]
    gaps = [1 - jct[year] / exclusion_cost(year) for year in jct]
    assert min(gaps) == pytest.approx(0.12, abs=0.005)
    assert max(gaps) == pytest.approx(0.14, abs=0.005)
    used = {name for option in OPTIONS.values() for name in (option.whole, option.split)}
    assert not [name for name in used if name.startswith("jct")]


def test_the_share_above_the_median_matches_the_textbook_formula():
    """Half the plans are above their median. The dollars above it are fewer."""
    curves = premium_curves()
    normal = NormalDist()
    dollars = excess = 0.0
    for tier in curves.tiers:
        middle = OPTIONS[TODAY].median[tier.tier]
        sigma = math.log(OPTIONS[TODAY].p75[tier.tier] / middle) / normal.inv_cdf(0.75)
        mean = middle * math.exp(sigma**2 / 2)
        dollars += tier.share_of_policies * mean
        excess += tier.share_of_policies * (mean * normal.cdf(sigma) - middle / 2)
    measured = share_above(
        OPTIONS[TODAY].median,
        OPTIONS[TODAY].percentiles_of,
        limits_in=OPTIONS[TODAY].stated_in,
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


def test_an_older_option_takes_the_prices_of_the_year_before():
    """As the tax law does, and as CBO's own index for the two newer options does."""
    prices, newer = consumer_prices("cbo_may_2022"), "cbo_feb_2024"
    gap = price_factor(newer, 2024, 2026) / price_factor(newer, 2024, 2026, index=CPI_U)
    assert chained_prices(2024, 2026, "cbo_may_2022") == pytest.approx(prices[2025] / prices[2023] * gap)
    assert chained_prices(2024, 2026, newer) == price_factor(newer, 2024, 2026)


def test_a_year_that_a_list_does_not_have_is_named():
    with pytest.raises(ValueError, match="fiscal year 2023 in treasury_2024_11"):
        exclusion_cost(2023, "december_2022")
    with pytest.raises(ValueError, match="fiscal year 2037 in cbo_2026_07"):
        exclusion_cost(2037)


def _plans_below(option: str, limits, year: int) -> float:
    chosen, normal, below = OPTIONS[option], NormalDist(), 0.0
    for tier in premium_curves(option).tiers:
        middle = tier.mean_premium * math.exp(-(tier.sigma**2) / 2)
        middle *= (1 + PREMIUM_GROWTH) ** (year - tier.mean_premium_year)
        limit = limits[tier.tier] * chained_prices(chosen.stated_in, year, chosen.prices)
        below += tier.share_of_policies * normal.cdf(math.log(limit / middle) / tier.sigma)
    return below


def test_the_curves_agree_with_what_cbo_says_about_2032():
    """December 2022, Option 6: 29% of premiums below the median limits by 2032, 50% below the others."""
    chosen = OPTIONS["december_2022"]
    assert _plans_below("december_2022", chosen.median, 2032) == pytest.approx(0.26, abs=0.005)
    assert _plans_below("december_2022", chosen.p75, 2032) == pytest.approx(0.52, abs=0.005)


#: CBO's revenue, $ billions, where a limit applies to the income tax and the payroll tax.
#: Sources: publication 62259, Option 41; 60557, Option 56, p. 66; 58164, Option 6, p. 30.
BOTH_TAXES = {
    TODAY: (2027, 1220.2, 688.5, -1, -7),
    "december_2024": (2025, 985.0, 534.0, 8, 6),
    "december_2022": (2023, 911.6, 513.7, -8, -13),
}


@pytest.mark.parametrize("option", sorted(BOTH_TAXES))
def test_the_same_shares_on_both_taxes(option):
    """A side check in docs/METHODOLOGY.md. It counts in no average."""
    first, at_median, at_p75, off_median, off_p75 = BOTH_TAXES[option]
    chosen = OPTIONS[option]
    whole = published_costs()[chosen.whole, INCOME_AND_PAYROLL_TAX]
    for limits, cbo, off in ((chosen.median, at_median, off_median), (chosen.p75, at_p75, off_p75)):
        policy = create_employer_health_limit(start_year=first, option=option)
        policy.single_limit, policy.family_limit = limits[SINGLE], limits[FAMILY]
        revenue = sum(
            whole[year] * policy.share_taxed_in_fiscal_year(year)
            for year in range(chosen.stated_in, first + 10)
        )
        assert round(100 * (revenue / cbo - 1)) == off
