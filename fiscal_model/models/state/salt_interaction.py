"""
SALT (State and Local Tax) deduction interaction model.

The federal SALT deduction allows itemizing taxpayers to deduct state and local
taxes from federal taxable income, creating an implicit federal subsidy to
state-level taxation.  TCJA (2017) capped this deduction at $10,000; P.L. 119-21
sec. 70120 raised the cap to $40,000 for 2025-2029, phased down for incomes above
$500,000, before it returns to $10,000 in 2030.

``compute_salt_lift`` prices lifting the cap against that current-law path. It
reads each state's own SALT claims in ten income classes, from IRS SOI Historic
Table 2 for tax year 2022. The site's States page and the older app use it.

Key calculations:
- For itemizing filers: federal_taxable_income -= min(actual_salt, salt_cap)
- Eliminating/raising the cap → more SALT deducted → lower federal taxable income
  → lower federal revenue (but lower effective state tax burden to the filer)
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fiscal_model.tax_expenditures_core import SaltCapBaseline


@dataclass
class SALTInteractionResult:
    """Results from a SALT cap change analysis."""

    state: str
    baseline_cap: float | None        # None = uncapped
    reform_cap: float | None          # None = uncapped
    affected_filers: float            # Millions of filers whose deduction changes
    avg_deduction_change: float       # Average change in SALT deduction per affected filer ($)
    total_deduction_change_billions: float  # Total change in SALT deductions ($B)
    federal_revenue_change_billions: float  # Revenue effect (positive = revenue gain)

    @property
    def description(self) -> str:
        def cap_str(c):
            return f"${c:,.0f}" if c is not None else "uncapped"
        return (
            f"SALT cap {cap_str(self.baseline_cap)} → {cap_str(self.reform_cap)}: "
            f"{self.affected_filers:.1f}M filers, "
            f"${self.total_deduction_change_billions:.1f}B deduction change, "
            f"${self.federal_revenue_change_billions:.1f}B revenue effect"
        )


def compute_salt_lift(
    state: str,
    year: int = 2025,
    baseline: SaltCapBaseline | None = None,
) -> SALTInteractionResult:
    """
    Federal cost of removing the SALT cap in one state, against ``baseline``.

    The baseline defaults to current law (``SaltCapBaseline.CURRENT_LAW``):
    $40,000 in 2025, indexed at 1% a year through 2029 and phased down by 30%
    of income above $500,000 (never below $10,000), then $10,000 from 2030.

    The cap binds on the returns with the highest state and local taxes and on
    every filer the phasedown reaches, so an average return says little about
    it. Each state reads its own
    SALT distribution from IRS SOI Historic Table 2 for tax year 2022: its
    claimants, its mean SALT before the limitation and its mean limited amount
    in ten AGI classes, with the within-class dispersion identified at the
    observed $10,000 cap exactly as the national distribution is
    (``load_state_capped_deduction_distribution``). Until lane REVIEW-11 every
    state took the national shape scaled to its average, which gave Texas and
    Florida a larger average gain than California and New York.

    Returns a :class:`SALTInteractionResult` with ``reform_cap=None`` and
    ``baseline_cap`` set to the limitation amount before any phasedown.
    """
    from fiscal_model.tax_expenditure_distributions import (
        _lognormal_mean_min,
        _normal_cdf,
        load_state_capped_deduction_distribution,
    )
    from fiscal_model.tax_expenditures_core import (
        SaltCapBaseline,
        salt_cap_at,
        salt_cap_schedule,
    )

    if baseline is None:
        baseline = SaltCapBaseline.CURRENT_LAW

    distribution = load_state_capped_deduction_distribution(state)

    deduction_gain = revenue_cost = affected = 0.0
    for c in distribution.classes:
        mean = c.mean_deduction
        sigma = c.sigma
        for weight, agi in c.agi_slices():
            filers = c.claimants * weight
            cap = salt_cap_at(baseline, year, agi)
            gain = mean - _lognormal_mean_min(mean, sigma, cap)
            deduction_gain += filers * gain
            revenue_cost += filers * gain * c.marginal_rate
            if math.isinf(cap):
                continue
            if sigma:
                mu = math.log(mean) - sigma * sigma / 2.0
                affected += filers * (1.0 - _normal_cdf((math.log(cap) - mu) / sigma))
            elif mean > cap:
                affected += filers

    if baseline is SaltCapBaseline.CURRENT_LAW:
        baseline_cap: float | None = salt_cap_schedule(year).limitation_amount
    else:
        baseline_cap = salt_cap_at(baseline, year, 0.0)
        if math.isinf(baseline_cap):
            baseline_cap = None

    return SALTInteractionResult(
        state=state,
        baseline_cap=baseline_cap,
        reform_cap=None,
        affected_filers=affected / 1e6,
        avg_deduction_change=deduction_gain / affected if affected > 0 else 0.0,
        total_deduction_change_billions=deduction_gain / 1e9,
        federal_revenue_change_billions=-revenue_cost / 1e9,
    )
