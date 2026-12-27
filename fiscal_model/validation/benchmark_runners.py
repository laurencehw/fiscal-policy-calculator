"""
The calculator's own split of each tax change a published table covers.

:func:`default_model_runner` runs the two laws of a benchmark over the household
file, the way the "Who pays" tables do, and sums the change over groups the size
of the published ones. :mod:`fiscal_model.validation.cbo_distributions` holds the
published side and explains how groups are matched.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial
from typing import Any

from fiscal_model.credits import (
    create_arp_recovery_rebate,
    create_biden_ctc_2021,
    create_biden_eitc_childless,
    create_ctc_permanent_extension,
)
from fiscal_model.distribution_engine import tax_changes_by_record
from fiscal_model.edition import COMPARISON_EDITION, on_edition
from fiscal_model.microsim.population import without_dependents
from fiscal_model.published_distributions import change_by_count_from_top
from fiscal_model.tax_expenditures import SaltCapBaseline, create_repeal_salt_cap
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
}


def shares_by_count(
    benchmark: DistributionalBenchmark, units: Sequence[float]
) -> tuple[float, ...]:
    """The calculator's split of a benchmark's tax change, lowest incomes first.

    ``units`` are the sizes of the groups in the same order. The highest group
    takes that many tax units from the top of the file, the next group the units
    below them, and the lowest group whoever is left.
    """
    runs = [
        without_dependents(tax_changes_by_record(create()))
        for create in BENCHMARK_POLICIES[benchmark.policy_id]
    ]
    ranked = runs[0].assign(tax_change=sum(run["tax_change"] for run in runs))
    ranked = ranked.sort_values("agi", ascending=False, kind="stable")
    split = change_by_count_from_top(
        ranked["weight"].to_numpy(dtype=float),
        (ranked["weight"] * ranked["tax_change"]).to_numpy(dtype=float),
        list(units)[:0:-1],
    )
    return tuple(float(part) for part in (split / split.sum())[::-1])


@on_edition(COMPARISON_EDITION)
def default_model_runner(benchmark: DistributionalBenchmark) -> tuple[float, ...]:
    """:func:`shares_by_count` for groups of the size the table prints."""
    return shares_by_count(benchmark, [row.units for row in benchmark.rows])


__all__ = ["BENCHMARK_POLICIES", "default_model_runner", "shares_by_count"]
