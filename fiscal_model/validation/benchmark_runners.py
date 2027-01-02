"""
The calculator's own split of each tax change a published table covers.

:func:`default_model_runner` runs the two laws of a benchmark over the household
file, the way the "Who pays" tables do, and sums the change over groups the size
of the published ones. A payroll tax goes by people's pay, as on its own pages.
:mod:`fiscal_model.validation.cbo_distributions` holds the published side and
explains how groups are matched.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from functools import partial
from typing import Any

import pandas as pd

from fiscal_model.credits import (
    create_arp_recovery_rebate,
    create_biden_ctc_2021,
    create_biden_eitc_childless,
    create_ctc_permanent_extension,
)
from fiscal_model.distribution_engine import tax_changes_by_record
from fiscal_model.edition import COMPARISON_EDITION, on_edition
from fiscal_model.microsim.population import without_dependents
from fiscal_model.microsim.year_law import FILE_YEAR, calculator_in, households_in, raised_to
from fiscal_model.pay_by_income import tax_by_return
from fiscal_model.payroll import MEDICARE_PARAMS, SOCIAL_SECURITY_PARAMS, taxable_maximum
from fiscal_model.published_distributions import change_by_count_from_top
from fiscal_model.tax_expenditures import (
    SaltCapBaseline,
    create_eliminate_mortgage_deduction,
    create_eliminate_salt_deduction,
    create_repeal_salt_cap,
)
from fiscal_model.tcja import create_tcja_extension
from fiscal_model.validation.cbo_distributions import DistributionalBenchmark

#: The proposals whose two laws are the ones a table compares. The Rescue Plan
#: is three proposals, added up return by return. The Tax Policy Center's table
#: has a fourth part, the child and dependent care credit, which the calculator
#: does not have.
BENCHMARK_POLICIES: dict[str, tuple[Callable[[], Any], ...]] = {
    "jct_salt_cap_2019": (
        partial(create_repeal_salt_cap, salt_baseline=SaltCapBaseline.PERMANENT_10K),
    ),
    "jct_2017_rates_2019": (
        partial(
            create_tcja_extension,
            extend_all=False,
            extend_rate_cuts=True,
            extend_standard_deduction=False,
            keep_exemption_elimination=False,
            extend_passthrough=False,
            extend_ctc=False,
            extend_estate=False,
            extend_amt=False,
            keep_salt_cap=False,
        ),
    ),
    "jct_2017_child_credit_2019": (create_ctc_permanent_extension,),
    "tpc_rescue_plan_2021": (
        create_biden_ctc_2021,
        create_biden_eitc_childless,
        create_arp_recovery_rebate,
    ),
    "jct_salt_deduction_2026": (create_eliminate_salt_deduction,),
    "jct_mortgage_interest_2026": (create_eliminate_mortgage_deduction,),
}


def _social_security_up_to_300_000() -> pd.DataFrame:
    """The tax on pay from the maximum that Penn Wharton expected for 2021 to $300,000."""
    rate = SOCIAL_SECURITY_PARAMS["rate_combined"]
    return tax_by_return([(140_900.0, 300_000.0, rate)], 2021)


def _payroll_taxes_of_2025() -> pd.DataFrame:
    """Social Security, Medicare and its extra tax on high pay, by the law of 2025."""
    return tax_by_return(
        [
            (0.0, taxable_maximum(2025), SOCIAL_SECURITY_PARAMS["rate_combined"]),
            (0.0, math.inf, MEDICARE_PARAMS["rate_combined"]),
        ],
        2025,
        extra_rate=MEDICARE_PARAMS["additional_rate"],
    )


#: The payroll taxes that a table splits, for every family of the household file.
BENCHMARK_PAYROLL_TAXES: dict[str, Callable[[], pd.DataFrame]] = {
    "pwbm_social_security_maximum_2021": _social_security_up_to_300_000,
    "treasury_payroll_taxes_2025": _payroll_taxes_of_2025,
}


def _without_gifts_of_2026() -> pd.DataFrame:
    """What every family's gifts save it in 2026, itemized or beside the standard deduction."""
    families, law = households_in(2026), calculator_in(2026)
    today = law.calculate(families)
    without = law.calculate(
        families.assign(
            itemized_deductions=families["itemized_deductions"] - families["charitable_deductions"],
            charitable_deductions=0.0,
        )
    )
    return today.assign(tax_change=without["final_tax"] - today["final_tax"])


#: Tables of a deduction that no proposal here ends.
BENCHMARK_DEDUCTIONS: dict[str, Callable[[], pd.DataFrame]] = {
    "jct_gifts_to_charity_2026": _without_gifts_of_2026,
}


def _families(benchmark: DistributionalBenchmark) -> pd.DataFrame:
    """Every family with the ``tax_change`` that a table splits."""
    if benchmark.policy_id in BENCHMARK_DEDUCTIONS:
        return without_dependents(BENCHMARK_DEDUCTIONS[benchmark.policy_id]())
    # The household file starts in 2023, so a table for 2019 or 2021 is compared with that year.
    if benchmark.policy_id in BENCHMARK_PAYROLL_TAXES:
        families = BENCHMARK_PAYROLL_TAXES[benchmark.policy_id]()
        return without_dependents(raised_to(families, max(benchmark.analysis_year, FILE_YEAR)))
    runs = [
        without_dependents(tax_changes_by_record(create(), benchmark.analysis_year))
        for create in BENCHMARK_POLICIES[benchmark.policy_id]
    ]
    return runs[0].assign(tax_change=sum(run["tax_change"] for run in runs))


def shares_by_count(
    benchmark: DistributionalBenchmark, units: Sequence[float]
) -> tuple[float, ...]:
    """The calculator's split of a benchmark's tax change, lowest incomes first.

    ``units`` are the sizes of the groups in the same order. The highest group
    takes that many tax units from the top of the file, the next group the units
    below them, and the lowest group whoever is left.
    """
    ranked = _families(benchmark).sort_values("agi", ascending=False, kind="stable")
    weight = ranked["weight"].to_numpy(dtype=float)
    one = weight.sum() / 100 if benchmark.units_are_percent else 1.0
    split = change_by_count_from_top(
        weight,
        weight * ranked["tax_change"].to_numpy(dtype=float),
        [one * count for count in list(units)[:0:-1]],
    )
    return tuple(float(part) for part in (split / split.sum())[::-1])


@on_edition(COMPARISON_EDITION)
def default_model_runner(benchmark: DistributionalBenchmark) -> tuple[float, ...]:
    """:func:`shares_by_count` for groups of the size the table prints."""
    return shares_by_count(benchmark, [row.units for row in benchmark.rows])


__all__ = [
    "BENCHMARK_DEDUCTIONS",
    "BENCHMARK_PAYROLL_TAXES",
    "BENCHMARK_POLICIES",
    "default_model_runner",
    "shares_by_count",
]
