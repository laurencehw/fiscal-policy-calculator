"""
Who a change to a tax break falls on.

The SALT cap runs through the household file. A ceiling on what charitable gifts
are worth is added up from the IRS income classes its score comes from. No other
tax break has a split: until December 2026 the rest used shares typed in by hand,
which no document supported (``planning/lanes/REVIEW_distribution_sources.md``).
"""

from __future__ import annotations

import pytest

from fiscal_model.distribution import DistributionalEngine, IncomeGroupType
from fiscal_model.distribution_reporting import distribution_not_representable
from fiscal_model.tax_expenditures import (
    TaxExpenditurePolicy,
    create_cap_charitable_deduction,
    create_cap_employer_health_exclusion,
    create_eliminate_mortgage_deduction,
    create_eliminate_step_up_basis,
    create_repeal_salt_cap,
)


def _run(policy: TaxExpenditurePolicy):
    return DistributionalEngine(data_year=2022).analyze_policy(
        policy, group_type=IncomeGroupType.JCT_DOLLAR
    )


def test_salt_cap_repeal_concentrates_at_top():
    """More than half goes above $500,000.

    The Joint Committee on Taxation puts 71% there, so this split is too flat.
    ``test_benchmark_runners.py`` holds the comparison.
    """
    result = _run(create_repeal_salt_cap())
    assert result.engine == "microsim"
    shares = {r.income_group.name: r.share_of_total_change for r in result.results}
    assert shares["$500K-$1M"] + shares["$1M and over"] >= 0.50


def test_a_charitable_ceiling_is_split_by_the_sum_its_score_takes():
    """Only gifts deducted at more than 28 cents on the dollar lose anything."""
    policy = create_cap_charitable_deduction()
    result = _run(policy)
    assert result.engine == "synthetic"
    shares = {r.income_group.floor: r.share_of_total_change for r in result.results}
    assert shares[1_000_000] == pytest.approx(0.912, abs=5e-4)
    assert shares[500_000] == pytest.approx(0.088, abs=5e-4)
    assert all(share == 0 for floor, share in shares.items() if floor < 500_000)

    lost = {
        b.agi_lower: b.amount_billions * max(0.0, b.marginal_rate - policy.cap_rate)
        for b in policy.rate_limited_deduction().brackets
    }
    above_a_million = sum(amount for floor, amount in lost.items() if floor >= 1_000_000)
    assert shares[1_000_000] == pytest.approx(above_a_million / sum(lost.values()))


@pytest.mark.parametrize(
    "create",
    [
        create_cap_employer_health_exclusion,
        create_eliminate_mortgage_deduction,
        create_eliminate_step_up_basis,
    ],
)
def test_a_tax_break_nobody_has_split_has_no_table(create):
    policy = create()
    result = _run(policy)
    assert all(r.tax_change_total == 0 for r in result.results)
    assert distribution_not_representable(policy, result)
