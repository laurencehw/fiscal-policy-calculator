"""
Payroll Tax Module

Models Social Security and Medicare payroll tax policy changes including:
- Social Security wage cap changes (currently $176,100 in 2025)
- Social Security rate changes
- Medicare rate changes
- Additional Medicare Tax (0.9% on high earners)
- Net Investment Income Tax (NIIT) expansion

Key data sources:
- CBO: wages, the taxable maximum and the share of earnings below it, for every year of a
  projection, and the Options volumes
- SSA: earnings covered in 2023 (Annual Statistical Supplement), and wage earners by level
  of net compensation (netcomp.cgi)
- CBO, December 2026, Option 56: the NIIT on active owners' profits, repeated
  year by year (:func:`niit_on_active_owners`)

Current Law (2025):
- Social Security: 12.4% (6.2% + 6.2%) on wages up to $176,100
- Medicare: 2.9% (1.45% + 1.45%) on all wages, no cap
- Additional Medicare Tax: 0.9% on wages over $200K/$250K
- NIIT: 3.8% on investment income over $200K/$250K
"""

import csv
import itertools
import math
from dataclasses import dataclass
from enum import Enum
from functools import cache
from pathlib import Path

import numpy as np

from . import projections_by_date
from .edition import current_edition
from .policies import PolicyType, TaxPolicy
from .receipts_timing import Arrival, TimedPart


class PayrollTaxType(Enum):
    """Types of payroll taxes."""
    SOCIAL_SECURITY = "social_security"
    MEDICARE = "medicare"
    ADDITIONAL_MEDICARE = "additional_medicare"
    NIIT = "niit"  # Net Investment Income Tax
    COMBINED = "combined"
    #: A new flat tax on all covered earnings, outside the existing programs.
    NEW_EARNINGS_TAX = "new_earnings_tax"


# =============================================================================
# CURRENT LAW PARAMETERS
# =============================================================================

# Social Security parameters
SOCIAL_SECURITY_PARAMS = {
    # Tax rates (combined employer + employee)
    "rate_combined": 0.124,  # 12.4% total
    "rate_employee": 0.062,  # 6.2%
    "rate_employer": 0.062,  # 6.2%

    # Wage cap (taxable maximum)
    "cap_2024": 168_600,
    "cap_2025": 176_100,
    "cap_2026": 183_900,  # Projected
    "cap_growth_rate": 0.044,  # ~4.4% annual growth

    # Coverage
    "pct_wages_covered": 0.83,  # ~83% of wages below cap
    "pct_wages_above_cap": 0.17,  # ~17% of wages above cap
}

# Medicare parameters
MEDICARE_PARAMS = {
    # Base rate (combined employer + employee)
    "rate_combined": 0.029,  # 2.9% total
    "rate_employee": 0.0145,
    "rate_employer": 0.0145,

    # Additional Medicare Tax (ACA)
    "additional_rate": 0.009,  # 0.9% on high earners
    "threshold_single": 200_000,
    "threshold_married": 250_000,
}

# Net Investment Income Tax (NIIT)
NIIT_PARAMS = {
    "rate": 0.038,  # 3.8%
    "threshold_single": 200_000,
    "threshold_married": 250_000,
    "annual_revenue_billions": 60.0,  # ~$60B/year (2021 data)
}

# =============================================================================
# COVERED EARNINGS — the Medicare / HI base a flat payroll tax applies to
# =============================================================================
#
# A new payroll tax "on all earnings" is levied on the base CBO names for it:
# "the income subject to the tax would match that of the Medicare payroll tax,
# so there would be no taxable maximum" (CBO, *Options for Reducing the
# Deficit, 2023 to 2032 — Volume I*, pub. 58164, option "Impose a New Payroll
# Tax", https://www.cbo.gov/budget-options/58636).
#
# The path is CBO's own projection of wages and salaries, on the edition a run is
# scored on (``projections_by_date``). The level is that path times one ratio
# measured on completed history. The ratio's sources, and the reason CY2022 is
# excluded from the measurement, are in ``data_files/payroll/covered_earnings_base.csv``.

#: HI taxable payroll for CY2023, in billions: total HI expenditures divided by
#: the HI cost rate, which is *defined* as expenditures over taxable payroll.
#: 2024 Medicare Trustees Report, Table III.B4 (p. 56) and Table III.B7 (p. 63).
HI_TOTAL_EXPENDITURES_CY2023_BILLIONS = 403.1
HI_COST_RATE_CY2023 = 0.0331


def covered_earnings_to_wages(projection: str | None = None) -> float:
    """Covered earnings as a multiple of all wages and salaries.

    Above one because the HI base adds self-employment net earnings, and below what that
    alone would imply because some employment is not HI-covered. It is measured once, on
    2023, the last completed year that both source documents cover. Each projection states
    the wages of 2023 a little differently, and the ratio takes its own.
    """
    wages = projections_by_date.wages_in_2023(projection or current_edition())
    return HI_TOTAL_EXPENDITURES_CY2023_BILLIONS / HI_COST_RATE_CY2023 / wages


def covered_earnings(year: int, projection: str | None = None) -> float:
    """
    Covered (HI-taxable) earnings for a fiscal ``year``, in billions.

    CBO's wages and salaries on ``projection``, or on the edition in use, times
    :func:`covered_earnings_to_wages`. A year after the projection's last one continues its
    last growth rate, so the caller gets an extrapolation rather than a silent clamp. A year
    before its first one is an error, because CBO's history has it.
    """
    projection = projection or current_edition()
    wages = _continued(projections_by_date.wages(projection), year, f"{projection} fiscal")
    return wages * covered_earnings_to_wages(projection)


def _continued(path: dict[int, float], year: int, name: str) -> float:
    """``year`` of a projected path, which goes on at its last growth rate after its last year."""
    last = max(path)
    if year < min(path):
        raise projections_by_date.ProjectionError(
            f"{name} wages do not go back to {year}; the first year is {min(path)}"
        )
    return path[min(year, last)] * (path[last] / path[last - 1]) ** max(year - last, 0)


# =============================================================================
# SOCIAL SECURITY'S EARNINGS, below and above its maximum
# =============================================================================
#
# Fewer jobs are in Social Security than in Medicare, because some state and local
# workers have a pension of their own instead. CBO prints the share of the covered
# earnings that is below the maximum for every year, in its long-term projections
# (publication 57054). Plan: planning/lanes/REVIEW_pay_above_maximum.md.

#: What Social Security covered in 2023, in billions: the earnings of employees and of the
#: self-employed, below and above the maximum. Social Security Administration, *Annual
#: Statistical Supplement, 2025*, table 4.B1, a preliminary figure.
#: https://www.ssa.gov/policy/docs/statcomps/supplement/2025/4b.html
SOCIAL_SECURITY_EARNINGS_CY2023_BILLIONS = 11_755.901


def social_security_earnings(year: int, projection: str | None = None) -> float:
    """The earnings that Social Security covers in calendar ``year``, in billions.

    CBO's wages of the year, times what Social Security covered in 2023 over CBO's wages of
    that year. The ratio was between 0.989 and 1.006 in every year from 2010 to 2024.
    """
    projection = projection or current_edition()
    path = projections_by_date.calendar_wages(projection)
    wages = _continued(path, year, f"{projection} calendar")
    return wages * SOCIAL_SECURITY_EARNINGS_CY2023_BILLIONS / path[2023]


def earnings_above_maximum(year: int, projection: str | None = None) -> float:
    """The part of them above the Social Security maximum, in billions, on CBO's share."""
    projection = projection or current_edition()
    below = projections_by_date.share_below_maximum(projection)
    return (1.0 - below[min(year, max(below))]) * social_security_earnings(year, projection)


def first_fiscal_year_share(effective_month: int) -> float:
    """
    Share of a fiscal year a policy effective in ``effective_month`` covers.

    A federal fiscal year runs October through September, so a policy that
    takes effect in January of a calendar year is in force for nine of the
    twelve months of the fiscal year that contains that January. This is a
    calendar identity read off the source's stated effective date — CBO prints
    "This option would take effect in January 2025" above Option 61's table —
    and not an estimate of how quickly receipts arrive.

    Months October through December already fall in the *next* fiscal year, so
    a policy stated to begin then is recorded with that later ``start_year``
    and covers all twelve of its months.
    """
    if not 1 <= effective_month <= 12:
        raise ValueError(f"effective_month must be 1-12, got {effective_month}")
    if effective_month >= 10:
        return 1.0
    return (10 - effective_month) / 12.0


# =============================================================================
# SSA WAGE DISTRIBUTION — the base a payroll tax above a threshold reaches
# =============================================================================
#
# Lane B3 (planning/lanes/B3_ss_donut_mechanism.md). SSA's own table of wage
# earners by level of net compensation, read off netcomp.cgi for 2023 and
# 2025; provenance and checks are in the data file's header. The 2025 table says
# how the pay above the maximum and the pay below it are spread. CBO's projection
# says how much there is of each. 2023 is kept for the back-test the lane reports.

SSA_NET_COMPENSATION_DATA_FILE = (
    Path(__file__).resolve().parent
    / "data_files"
    / "payroll"
    / "ssa_net_compensation.csv"
)

#: The latest year SSA publishes the distribution for ("Data for 2024 is not
#: available", checked 2026-11-18). Every score reads this year's shape.
SSA_DISTRIBUTION_ANCHOR_YEAR = 2025

#: Share of the 12.4% OASDI tax statutorily levied on employers (6.2 of 12.4).
OASDI_EMPLOYER_SHARE = 0.5


@cache
def ssa_net_compensation(year: int) -> tuple[tuple[float, float, float], ...]:
    """SSA's ``(lower bound $, earners, aggregate net compensation $)`` rows."""
    with SSA_NET_COMPENSATION_DATA_FILE.open(newline="", encoding="utf-8") as handle:
        lines = [line for line in handle if not line.startswith("#")]
    rows = sorted(
        (float(row["lower"]), float(row["count"]), float(row["amount"]))
        for row in csv.DictReader(lines)
        if int(row["year"]) == year
    )
    if not rows:
        raise ValueError(
            f"{SSA_NET_COMPENSATION_DATA_FILE.name} has no SSA distribution for {year}"
        )
    return tuple(rows)


def ssa_earners_above(
    threshold: float, year: int = SSA_DISTRIBUTION_ANCHOR_YEAR
) -> tuple[float, float]:
    """Earners at or above ``threshold`` dollars in SSA's ``year`` table, and their pay in $.

    Exact at a table boundary. Between boundaries both are interpolated
    log-linearly in ``log t`` (a locally constant Pareto slope); in the open top
    bracket the Pareto index is the bracket's own mean, ``alpha = m / (m - lo)``.
    """
    rows = ssa_net_compensation(year)
    lowers = [r[0] for r in rows]
    counts_above = list(itertools.accumulate(r[1] for r in reversed(rows)))[::-1]
    amounts_above = list(itertools.accumulate(r[2] for r in reversed(rows)))[::-1]

    if threshold <= lowers[0]:
        return counts_above[0], amounts_above[0]

    for i in range(len(lowers) - 1):
        lo, hi = lowers[i], lowers[i + 1]
        if lo <= threshold <= hi:
            if threshold == lo:
                return counts_above[i], amounts_above[i]
            w = (math.log(threshold) - math.log(lo)) / (math.log(hi) - math.log(lo))
            n = math.exp((1 - w) * math.log(counts_above[i]) + w * math.log(counts_above[i + 1]))
            a = math.exp((1 - w) * math.log(amounts_above[i]) + w * math.log(amounts_above[i + 1]))
            return n, a

    lo, n_top, amount_top = rows[-1]
    mean = amount_top / n_top
    alpha = mean / (mean - lo)
    n = n_top * (lo / threshold) ** alpha
    return n, n * threshold * alpha / (alpha - 1.0)


def ssa_wages_above(threshold: float, year: int = SSA_DISTRIBUTION_ANCHOR_YEAR) -> float:
    """Net compensation above ``threshold`` dollars in SSA's ``year`` table, $B.

    ``A(t) - t * N(t)``: the pay of earners at or above ``t`` less ``t`` for each of them.
    """
    earners, pay = ssa_earners_above(threshold, year)
    return (pay - threshold * earners) / 1e9


def taxable_maximum(year: int, vintage: str | None = None) -> float:
    """The OASDI taxable maximum for calendar ``year`` on CBO's schedule.

    ``tp_ss_max_earnings`` from CBO publication 53724 on ``vintage`` (``None``
    reads the edition in use). Beyond the schedule's last year the
    last published growth rate is continued; before its first year the first.
    """
    from . import cbo_tax_parameters as ctp

    vintage = vintage or current_edition()
    years = ctp.years_available(vintage)
    if not years:
        raise ctp.TaxParameterError(f"no tax-parameter schedule for vintage {vintage!r}")
    first, last = years[0], years[-1]

    def cap(y: int) -> float:
        return ctp.parameter(vintage, "tp_ss_max_earnings", y)

    if year > last:
        return cap(last) * (cap(last) / cap(last - 1)) ** (year - last)
    if year < first:
        return cap(first) / (cap(first + 1) / cap(first)) ** (first - year)
    return cap(year)


def average_wage_growth(start: int, end: int, vintage: str | None = None) -> float:
    """Growth of the average wage from ``start`` to ``end`` on CBO's schedule.

    The statute sets a year's taxable maximum by the average wage index of two years before.
    """
    return taxable_maximum(end + 2, vintage) / taxable_maximum(start + 2, vintage)


def covered_pay_above(year: int, level: float, vintage: str | None = None) -> float:
    """What people in Social Security earn above ``level`` dollars in calendar ``year``, $B.

    CBO's projection sets the amount above the maximum and the amount below it. SSA's table
    spreads each over the levels on its side, with the levels moved by the growth of the
    average wage since the table's year. It has wages alone, so the self-employed are taken
    to be spread like wage earners.
    """
    growth = average_wage_growth(SSA_DISTRIBUTION_ANCHOR_YEAR, year, vintage)

    def in_table(dollars: float) -> float:
        return ssa_wages_above(dollars / growth)

    maximum = taxable_maximum(year, vintage)
    above_maximum = earnings_above_maximum(year, vintage)
    if level >= maximum:
        return above_maximum * in_table(level) / in_table(maximum)
    below_maximum = social_security_earnings(year, vintage) - above_maximum
    part = (in_table(level) - in_table(maximum)) / (in_table(0.0) - in_table(maximum))
    return above_maximum + below_maximum * part


#: How much of a year's pay a worker has been paid by the end of September. Pay is taken to
#: be even over the year. The Bureau of Economic Analysis has 73.8% to 74.0% of all wages paid
#: by then in 2022 to 2024 (series NA000275Q, before seasonal adjustment).
PAID_BY_SEPTEMBER = first_fiscal_year_share(effective_month=1)


def arrival_between(
    year: int, low: float, high: float = math.inf, vintage: str | None = None
) -> Arrival:
    """How much of a year's tax on the pay between two levels is paid by the end of September.

    The Social Security maximum counts a worker's pay from January on. When three quarters of
    the year's pay has been paid, a worker has passed a level only if the whole year's pay is
    more than four thirds of it. So the tax above a maximum is paid late in the year and the
    tax below it early. ``planning/lanes/REVIEW_payroll_arrival.md`` has the sources and the
    checks.
    """

    def paid(part: float) -> float:
        """Pay between the levels once ``part`` of everybody's year has been paid, $B."""
        above_low = covered_pay_above(year, low / part, vintage)
        above_high = (
            0.0 if math.isinf(high) else covered_pay_above(year, high / part, vintage)
        )
        return part * (above_low - above_high)

    return Arrival(paid(PAID_BY_SEPTEMBER) / paid(1.0))


#: The maximum that covers 90 percent of earnings, over the current-law one.
#: CBO's option states both for 2024: the staff of the Joint Committee on
#: Taxation put the level at $305,100, and the maximum was $168,600. The option
#: indexes the new maximum to average wages as current law does, so the ratio
#: holds in every year. CBO, *Options for Reducing the Deficit: 2025 to 2034*
#: (pub. 60557), Option 62, https://www.cbo.gov/budget-options/60955.
CAP_90_PCT_COVERAGE_RATIO = 305_100 / 168_600


# Published ten-year estimate the remaining window-average leg divides by ten.
# The cap changes and the NIIT left this table on 2026-12-23 (lanes REVIEW-SS-cap
# and REVIEW-typed-in-pages): each now has a path by year.
CBO_PAYROLL_ESTIMATES = {
    # Increase SS rate by 1pp (0.5% each side)
    "rate_1pp_10yr": 900.0,  # ~$900B over 10 years
    "rate_1pp_annual": 90.0,
}


# =============================================================================
# THE NIIT ON ACTIVE OWNERS' PROFITS
# =============================================================================
#
# Owners who work in an S corporation, and some limited partners, pay neither the
# NIIT nor the Additional Medicare Tax on their share of its profits. The
# calculator cannot tell which owners work in their business, so it repeats CBO's
# estimate of taxing them and cannot check it.

NIIT_ACTIVE_OWNERS_FILE = (
    Path(__file__).resolve().parent / "data_files" / "payroll" / "cbo_62259_option56.csv"
)

#: After CBO's last year the revenue grows at its average rate over these years.
NIIT_GROWTH_YEARS = 5


@cache
def published_niit_on_active_owners() -> dict[int, float]:
    """CBO's estimate by fiscal year, $ billions."""
    with NIIT_ACTIVE_OWNERS_FILE.open(encoding="utf-8") as fh:
        rows = csv.DictReader(line for line in fh if not line.startswith("#"))
        return {int(row["fiscal_year"]): float(row["billions"]) for row in rows}


def niit_on_active_owners(fiscal_year: int) -> float:
    """What the NIIT on active owners' profits raises in one fiscal year, $ billions."""
    path = published_niit_on_active_owners()
    if fiscal_year < min(path):
        return 0.0
    last = max(path)
    if fiscal_year <= last:
        return path[fiscal_year]
    growth = (path[last] / path[last - NIIT_GROWTH_YEARS]) ** (1.0 / NIIT_GROWTH_YEARS)
    return path[last] * growth ** (fiscal_year - last)


@dataclass
class PayrollTaxPolicy(TaxPolicy):
    """
    Payroll tax policy with Social Security and Medicare modeling.

    Supports:
    - Social Security wage cap changes
    - Social Security rate changes
    - Medicare rate changes
    - Additional Medicare Tax threshold changes
    - NIIT expansion

    Key parameters:
        payroll_tax_type: Type of payroll tax being modified
        ss_cap_change: Change the taxable maximum by this many 2025 dollars
        ss_new_cap: Set the taxable maximum at this level, not indexed
        ss_cover_90_pct: Raise it to the level that covers 90% of earnings
        ss_eliminate_cap: Remove it
        ss_donut_hole_start: Apply tax above this threshold (donut hole)
        ss_rate_change: Change Social Security rate
        medicare_rate_change: Change Medicare rate
        expand_niit_to_passthrough: Charge the NIIT on active owners' profits
    """

    payroll_tax_type: PayrollTaxType = PayrollTaxType.SOCIAL_SECURITY

    # Social Security cap changes
    ss_cap_change: float = 0.0  # Dollar change in the 2025 cap, indexed after
    ss_new_cap: float | None = None  # Set specific cap, not indexed
    ss_eliminate_cap: bool = False  # Eliminate cap entirely
    ss_donut_hole_start: float | None = None  # Donut hole threshold (e.g., $250K)
    ss_cover_90_pct: bool = False  # Raise cap to cover 90% of wages

    # Rate changes
    ss_rate_change: float = 0.0  # Change in SS rate (combined)
    medicare_rate_change: float = 0.0  # Change in Medicare rate

    # Additional Medicare Tax changes
    additional_medicare_threshold_change: float = 0.0
    additional_medicare_rate_change: float = 0.0

    # NIIT changes
    expand_niit_to_passthrough: bool = False
    niit_rate_change: float = 0.0

    # A new flat payroll tax on all covered earnings, outside the existing
    # programs. Scored bottom-up off ``covered_earnings`` rather than off any
    # program's receipts aggregate.
    new_payroll_tax_rate: float = 0.0
    #: Share of the new tax levied on employers. CBO's rule: employers reduce
    #: earnings to leave compensation cost unchanged, so the employer share
    #: shrinks what income and payroll taxes are levied on
    #: (:meth:`other_taxes_lost`). Option 61 states 0.0 — "The new tax would be
    #: paid entirely by employees."
    employer_share: float = 0.0
    #: Calendar month a new tax on all wages takes effect, used only for the first fiscal
    #: year. A change of the maximum begins in January, as the maximum itself does.
    effective_month: int = 1
    #: Which CBO projection the wages come from, and the path of the taxable
    #: maximum that a donut or a cap change reads (``"cbo_feb_2024"``,
    #: ``"cbo_jan_2025"``, ``"cbo_feb_2026"``). ``None`` takes the edition in use,
    #: as ``threshold_schedule_vintage`` does, so a preset reads the paths of the
    #: baseline the app scores against. A new tax on all wages can also name one
    #: of the older projections in :mod:`fiscal_model.projections_by_date`.
    cap_schedule_vintage: str | None = None
    #: OCACT provision whose income-rate path prices this policy (lane BL2,
    #: ``fiscal_model/social_security/options.py``), and how many years sooner
    #: than OCACT it starts.
    ocact_provision: str | None = None
    ocact_years_early: int = 0

    # Behavioral parameters
    labor_supply_elasticity: float = 0.1  # Labor supply response
    tax_avoidance_elasticity: float = 0.15  # Shifting income to avoid tax

    # Calibrated annual revenue change
    annual_revenue_change_billions: float | None = None

    def own_edition(self) -> str | None:
        """The projection whose wages and taxable maximum this policy reads."""
        return self.cap_schedule_vintage

    def __post_init__(self):
        """Set default policy type."""
        if self.policy_type == PolicyType.INCOME_TAX:
            self.policy_type = PolicyType.PAYROLL_TAX
        super().__post_init__()
        if self.uses_wage_distribution() and self.effective_month != 1:
            raise ValueError(
                "the taxable maximum holds for a calendar year, so a change of it begins in January"
            )

    def get_effective_ss_cap(self, year: int) -> float | None:
        """The taxable maximum this policy sets for ``year``; ``None`` if removed.

        Every branch but ``ss_new_cap`` moves with CBO's published maximum on
        ``cap_schedule_vintage``, the path the score reads.
        """
        if self.ss_eliminate_cap:
            return None
        if self.ss_new_cap is not None:
            return self.ss_new_cap

        vintage = self.cap_schedule_vintage
        current = taxable_maximum(year, vintage)
        if self.ss_cover_90_pct:
            return CAP_90_PCT_COVERAGE_RATIO * current
        if self.ss_cap_change:
            cap_2025 = taxable_maximum(SSA_DISTRIBUTION_ANCHOR_YEAR, vintage)
            return max(0.0, 1.0 + self.ss_cap_change / cap_2025) * current
        return current

    def changes_taxable_maximum(self) -> bool:
        """True when the policy raises, lowers, sets or removes the maximum."""
        return (
            self.ss_eliminate_cap
            or self.ss_cover_90_pct
            or self.ss_new_cap is not None
            or self.ss_cap_change != 0.0
        )

    def uses_covered_earnings_base(self) -> bool:
        """True when this policy is scored off a year-indexed earnings base.

        The scoring engine asks this before deciding whether to pass a year and
        whether to apply its own growth rate: the covered-earnings path already
        carries CBO's wage growth, so growing it again would double-count.
        Four branches have a path of their own: a new flat tax on covered
        earnings, a donut or a cap change priced from the pay above a level
        (:meth:`uses_wage_distribution`), since lane BL2 a policy priced on an
        OCACT provision's path, and the NIIT on active owners' profits, which
        repeats CBO's (:meth:`repeats_cbo_niit_estimate`).
        """
        return self.ocact_provision is not None or (
            self.new_payroll_tax_rate != 0.0
            and self.annual_revenue_change_billions is None
        ) or self.uses_wage_distribution() or self.repeats_cbo_niit_estimate()

    def _changes_a_rate(self) -> bool:
        """True when a payroll tax or NIIT rate, or a Medicare threshold, moves."""
        return any(
            (
                self.new_payroll_tax_rate,
                self.ss_rate_change,
                self.medicare_rate_change,
                self.additional_medicare_rate_change,
                self.additional_medicare_threshold_change,
                self.niit_rate_change,
            )
        )

    def uses_wage_distribution(self) -> bool:
        """True for a donut or a cap change priced year by year (lane B3).

        Only a policy with no explicit annual and no other component: one that
        also changes a rate or the NIIT reads the distribution once, in its
        first year, because those legs carry no year path and mixing them into
        a per-year branch would stop the engine growing them.
        """
        return (
            (self.ss_donut_hole_start is not None or self.changes_taxable_maximum())
            and self.ocact_provision is None
            and self.annual_revenue_change_billions is None
            and not self._changes_a_rate()
            and not self.expand_niit_to_passthrough
        )

    def repeats_cbo_niit_estimate(self) -> bool:
        """True for the NIIT on active owners' profits and nothing else.

        Combined with another change it is one average annual instead, for the
        reason :meth:`uses_wage_distribution` gives.
        """
        return (
            self.expand_niit_to_passthrough
            and self.ocact_provision is None
            and self.annual_revenue_change_billions is None
            and not self._changes_a_rate()
            and self.ss_donut_hole_start is None
            and not self.changes_taxable_maximum()
        )

    def estimate_static_revenue_effect(
        self,
        baseline_revenue: float,
        use_real_data: bool = True,
        year: int | None = None,
    ) -> float:
        """
        Estimate static revenue effect of payroll tax policy change.

        Args:
            baseline_revenue: Baseline payroll tax revenue (billions)
            use_real_data: Whether to use detailed calculations
            year: Year being scored. Read by the branches whose base is a
                year-indexed path rather than one annual grown by the engine.
                It is a calendar year where :meth:`counts_calendar_years` says
                so, and a fiscal year otherwise. Defaults to ``start_year``.

        Returns:
            Revenue change in billions (negative = revenue loss)
        """
        if self.annual_revenue_change_billions is not None:
            return self.annual_revenue_change_billions

        if self.ocact_provision is not None:
            from .social_security.options import calendar_year_change

            income, cost = calendar_year_change(
                self.ocact_provision,
                year if year is not None else self.start_year + self.duration_years - 1,
                self.ocact_years_early,
            )
            return income - cost

        if self.new_payroll_tax_rate != 0.0:
            return self._new_earnings_tax_revenue(year if year is not None else self.start_year)

        if self.uses_wage_distribution():
            return self._wage_distribution_revenue(
                year if year is not None else self.start_year
            )

        if self.repeats_cbo_niit_estimate():
            # With no year given, the last one scored: the tax starts in 2027.
            return niit_on_active_owners(
                year if year is not None else self.start_year + self.duration_years - 1
            )

        # What is left combines payroll changes, or changes only a rate. A cap
        # change or a donut in such a policy is read off the pay above it in
        # the first year and grown by the engine after it.
        total_revenue = 0.0
        if self.ss_donut_hole_start is not None or self.changes_taxable_maximum():
            total_revenue += self.newly_taxed_pay(
                year if year is not None else self.start_year
            ) * SOCIAL_SECURITY_PARAMS["rate_combined"]

        # Social Security rate changes
        if self.ss_rate_change != 0:
            # 1pp rate increase = ~$90B/year (CBO window-average)
            rate_change_pp = self.ss_rate_change * 100  # Convert to percentage points
            total_revenue += rate_change_pp * CBO_PAYROLL_ESTIMATES["rate_1pp_annual"]

        # Medicare rate changes
        if self.medicare_rate_change != 0:
            # Medicare applies to all wages
            rate_change_pp = self.medicare_rate_change * 100
            # Medicare revenue is ~$400B at 2.9%, so 1pp ≈ $140B window-average
            total_revenue += rate_change_pp * 140.0

        # The NIIT on active owners' profits, CBO's average year
        if self.expand_niit_to_passthrough:
            path = published_niit_on_active_owners()
            total_revenue += sum(path.values()) / len(path)

        return total_revenue

    def _new_earnings_tax_revenue(self, year: int) -> float:
        """Gross receipts from a new flat tax on covered earnings, in ``year``.

        ``rate x covered earnings``, scaled in the first fiscal year by the
        share of it the source's stated effective month covers. Gross of the
        compensation-shifting response, which the engine takes off through
        :meth:`estimate_behavioral_offset` so that the static and behavioural
        legs stay separable on the result object.
        """
        base = covered_earnings(year, self.cap_schedule_vintage)
        share = (
            first_fiscal_year_share(self.effective_month)
            if year == self.start_year
            else 1.0
        )
        return self.new_payroll_tax_rate * base * share

    def newly_taxed_pay(self, year: int) -> float:
        """Pay that the policy adds to Social Security's tax base in calendar ``year``, $B.

        Negative for a lower maximum, which takes pay out.
        """
        return sum(sign * wages for _, _, sign, wages in self._changed_bands(year))

    def _changed_bands(self, year: int) -> list[tuple[float, float, int, float]]:
        """The bands of pay whose Social Security tax changes in calendar ``year``.

        Each is ``(from, to, sign, pay in it, $B)``, with the limits in that
        year's dollars. A new maximum taxes the pay between the current one
        and itself, and a lower one stops taxing it, with a minus sign. A
        donut taxes the pay above its threshold, which is not indexed, or
        above the policy's own maximum once that is higher: the donut has
        closed by then.
        """
        vintage = self.cap_schedule_vintage
        current, new = taxable_maximum(year, vintage), self.get_effective_ss_cap(year)
        top = math.inf if new is None else new
        limits = []
        if self.changes_taxable_maximum() and top != current:
            limits.append((min(current, top), max(current, top), 1 if top > current else -1))
        if self.ss_donut_hole_start is not None and new is not None:
            limits.append((max(float(self.ss_donut_hole_start), new), math.inf, 1))

        def above(level: float) -> float:
            return 0.0 if math.isinf(level) else covered_pay_above(year, level, vintage)

        return [(low, high, sign, above(low) - above(high)) for low, high, sign in limits]

    def rate_changes(self, year: int) -> list[tuple[float, float, float]] | None:
        """What the policy does to the tax rate on a worker's wages in calendar ``year``.

        Each entry is ``(from, to, change of the combined rate)``, with the limits in that
        year's dollars. ``None`` for a design that is not a rate on wages, or one whose
        amount was typed in.
        """
        if self.annual_revenue_change_billions is not None or self.expand_niit_to_passthrough:
            return None
        if self.ocact_provision is not None:
            if not self.ss_rate_change:
                # Jobs that enter Social Security. The tax falls on people hired later, and
                # the household file cannot say who they will be.
                return None
            from .social_security.options import share_phased_in

            rate = self.ss_rate_change * share_phased_in(self.ocact_provision, year)
            return [(0.0, taxable_maximum(year, self.cap_schedule_vintage), rate)]
        if self.uses_wage_distribution():
            whole = SOCIAL_SECURITY_PARAMS["rate_combined"]
            return [(low, high, sign * whole) for low, high, sign, _ in self._changed_bands(year)]
        if self.new_payroll_tax_rate:
            return [(0.0, math.inf, self.new_payroll_tax_rate)]
        return None

    def _wage_distribution_revenue(self, year: int) -> float:
        """Gross OASDI tax from a donut or a cap change for calendar ``year``.

        ``12.4% x newly_taxed_pay``. :meth:`timed_parts` says how much of it arrives in
        the fiscal year of the same number. Gross of the offset, which
        :meth:`estimate_behavioral_offset` takes off.
        """
        return SOCIAL_SECURITY_PARAMS["rate_combined"] * self.newly_taxed_pay(year)

    def counts_calendar_years(self) -> bool:
        """True when the yearly amounts are for calendar years.

        That is so for a change of the maximum, a donut and the options of the Social
        Security actuaries. A new tax on all wages takes CBO's wages by fiscal year, and the
        other designs repeat a published or typed-in amount.
        """
        return self.uses_wage_distribution() or self.ocact_provision is not None

    def timed_parts(
        self, year: int, static: float, response: float
    ) -> tuple[TimedPart, ...] | None:
        """A calendar year's tax by when it is paid, or ``None`` for a fiscal year's amount.

        What other taxes lose comes out of the same pay, so it moves with the tax.
        """
        if not self.counts_calendar_years():
            return None
        vintage = self.cap_schedule_vintage
        if self.ocact_provision is not None:
            # A higher rate is paid on the wages up to the maximum. Few of the newly covered
            # state and local workers earn more than it, so their tax is paid evenly.
            arrival = (
                arrival_between(year, 0.0, taxable_maximum(year, vintage), vintage)
                if self.ss_rate_change
                else Arrival(PAID_BY_SEPTEMBER)
            )
            return (TimedPart(arrival, static, response),)
        bands = [
            (
                arrival_between(year, low, high, vintage),
                sign * wages,
                sign * wages * self._lost_on_band(year, low, high, sign),
            )
            for low, high, sign, wages in self._changed_bands(year)
        ]
        taxed = sum(wages for _, wages, _ in bands)
        lost = sum(loss for _, _, loss in bands)
        return tuple(
            TimedPart(
                arrival,
                static * wages / taxed if taxed else 0.0,
                response * loss / lost if lost else 0.0,
            )
            for arrival, wages, loss in bands
        )

    def other_taxes_lost(self, year: int) -> float:
        """What income and payroll taxes lose in ``year`` for each dollar of the new tax.

        CBO takes two losses off a conventional estimate of a payroll tax. Employers and
        employees move pay into untaxed forms such as health insurance. And what employers
        owe comes out of pay, because the total cost of a worker stays the same, so less
        income and payroll tax is owed on pay. A tax that employees owe alone has only the
        first (pub. 58164, "Impose a New Payroll Tax", *Effects on the Budget* and *Other
        Considerations*). CBO files people working less under *Economic Effects*, so that is
        not in here.

        Both losses depend on the taxes that the payers' last dollar owes.
        :mod:`fiscal_model.payroll_offset` has them for the people each design reaches.
        """
        from .payroll_offset import everybody, lost_share, people_who_owe

        projection = self.cap_schedule_vintage or current_edition()
        social_security = SOCIAL_SECURITY_PARAMS["rate_combined"]
        if self.ocact_provision is not None:
            # A higher rate reaches everybody in Social Security. The other option brings in
            # jobs outside it, at the whole rate.
            return lost_share(
                people_who_owe(
                    projection,
                    year,
                    0.0,
                    taxable_maximum(year, projection),
                    in_social_security=self.ss_rate_change != 0.0,
                ),
                self.ss_rate_change or social_security,
                self.employer_share,
                self.taxable_income_elasticity,
                social_security_counted=True,
            )
        if self.new_payroll_tax_rate != 0.0:
            return lost_share(
                everybody(projection, year),
                self.new_payroll_tax_rate,
                self.employer_share,
                self.taxable_income_elasticity,
            )
        changed = lost = 0.0
        for low, high, sign, wages in self._changed_bands(year):
            changed += sign * wages
            lost += sign * wages * self._lost_on_band(year, low, high, sign)
        return lost / changed if changed else 0.0

    def _lost_on_band(self, year: int, low: float, high: float, sign: int) -> float:
        """The same loss for the tax on the wages between two levels, new or taken away."""
        from .payroll_offset import lost_share, people_who_owe

        return lost_share(
            people_who_owe(self.cap_schedule_vintage or current_edition(), year, low, high),
            sign * SOCIAL_SECURITY_PARAMS["rate_combined"],
            self.employer_share,
            self.taxable_income_elasticity,
        )

    def estimate_behavioral_offset(self, static_effect: float) -> float:
        """The offset in the policy's first year (:meth:`estimate_behavioral_offset_for_year`)."""
        return self.estimate_behavioral_offset_for_year(static_effect, self.start_year)

    def estimate_behavioral_offset_for_year(self, static_effect: float, year: int) -> float:
        """
        Estimate behavioral response to payroll tax changes.

        A new tax on wages, a change of the maximum and an option of the Social Security
        actuaries lose :meth:`other_taxes_lost`. An amount that is typed in, and a policy
        that combines changes, takes two elasticities instead: people work less, and they
        shift income to avoid the tax.

        The returned offset carries the **same sign as** ``static_effect``,
        matching :meth:`TaxPolicy.estimate_behavioral_offset`. The engine
        computes ``deficit = -revenue + behavioral``, so a same-signed offset
        erodes the revenue effect and an opposite-signed one magnifies it. This
        module returned the opposite sign until 2026-09-05, which made a
        payroll tax increase raise 17.5% *more* than its own static effect
        because workers were assumed to work less and shift income — the same
        defect ``trade.py``'s L8 lane found in the tariff offset.

        Returns:
            Behavioral offset in billions
        """
        if (
            self.new_payroll_tax_rate != 0.0
            or self.uses_wage_distribution()
            or self.ocact_provision is not None
        ):
            return static_effect * self.other_taxes_lost(year)

        if self.repeats_cbo_niit_estimate():
            # CBO's figure is the whole estimate. There is nothing to take off it.
            return 0.0

        # Labor supply effect
        labor_offset = abs(static_effect) * self.labor_supply_elasticity

        # Tax avoidance (especially for cap elimination)
        if self.ss_eliminate_cap or self.ss_donut_hole_start:
            avoidance_offset = abs(static_effect) * self.tax_avoidance_elasticity
        else:
            avoidance_offset = abs(static_effect) * self.tax_avoidance_elasticity * 0.5

        total_offset = labor_offset + avoidance_offset

        # Same sign as the static effect, so the offset erodes it.
        return math.copysign(total_offset, static_effect) if static_effect else 0.0


# =============================================================================
# FACTORY FUNCTIONS
# =============================================================================

def create_ss_cap_90_percent(
    start_year: int = 2025,
    duration_years: int = 10,
    cap_schedule_vintage: str | None = None,
) -> PayrollTaxPolicy:
    """
    Create policy to raise the taxable maximum to cover 90% of earnings.

    The new maximum is the one CBO's option states: $305,100 in 2024, indexed
    to average wages afterwards (:data:`CAP_90_PCT_COVERAGE_RATIO`).

    Target: CBO, Options for Reducing the Deficit: 2025 to 2034 (pub. 60557),
    Option 62 alternative 1, report p. 73 -- -$727.6B over FY2025-2034.

    Priced since 2026-12-23 (planning/lanes/REVIEW_social_security_cap.md) as
    :func:`create_ss_donut_hole` is, on the pay between the two maximums.
    Nothing is fitted to the target. Until then this factory carried
    ``annual_revenue_change_billions=80.0``, CBO's 2018 figure rounded and
    divided by ten.
    """
    return PayrollTaxPolicy(
        name="SS Cap to 90% of Wages",
        description=(
            "Raise the Social Security wage cap to cover 90% of earnings "
            "($305,100 in 2024)"
        ),
        policy_type=PolicyType.PAYROLL_TAX,
        payroll_tax_type=PayrollTaxType.SOCIAL_SECURITY,
        ss_cover_90_pct=True,
        # The offset is the income-and-payroll rule, not these two channels.
        labor_supply_elasticity=0.0,
        tax_avoidance_elasticity=0.0,
        employer_share=OASDI_EMPLOYER_SHARE,
        effective_month=1,  # CBO: takes effect in January
        cap_schedule_vintage=cap_schedule_vintage,
        start_year=start_year,
        duration_years=duration_years,
    )


def create_ss_donut_hole(
    threshold: float = 250_000,
    start_year: int = 2025,
    duration_years: int = 10,
    cap_schedule_vintage: str | None = None,
) -> PayrollTaxPolicy:
    """
    Create policy to apply Social Security tax above a threshold.

    "Donut hole" approach: tax wages up to current cap AND above threshold.
    Exempts wages between cap and threshold. The threshold is not indexed, so
    the donut closes once CBO's projected taxable maximum passes it.

    Target: CBO, Options for Reducing the Deficit: 2025 to 2034 (pub. 60557),
    Option 62 alternative 2, report p. 73 -- -$1,426.8B over FY2025-2034, on
    CBO's own "Decrease (-) in the deficit" stub, for the same design (no
    benefit credit above the current-law taxable maximum).

    Priced from the pay above the threshold in each year
    (:func:`covered_pay_above`), net of what other taxes lose
    (:meth:`PayrollTaxPolicy.other_taxes_lost`). Nothing is
    fitted to the target. Until 2026-11-19 this factory carried
    ``annual_revenue_change_billions=270.0``, the superseded -$2,700B over ten,
    and scored 89.2% from CBO's figure; that reading stays on the record in
    validation/scenarios.py.
    """
    return PayrollTaxPolicy(
        name=f"SS Donut Hole Above ${threshold/1000:.0f}K",
        description=f"Apply Social Security tax to wages above ${threshold:,.0f}",
        policy_type=PolicyType.PAYROLL_TAX,
        payroll_tax_type=PayrollTaxType.SOCIAL_SECURITY,
        ss_donut_hole_start=threshold,
        # The offset is the income-and-payroll rule, not these two channels.
        labor_supply_elasticity=0.0,
        tax_avoidance_elasticity=0.0,
        employer_share=OASDI_EMPLOYER_SHARE,
        effective_month=1,  # CBO: takes effect in January
        cap_schedule_vintage=cap_schedule_vintage,
        start_year=start_year,
        duration_years=duration_years,
    )


def create_ss_eliminate_cap(
    start_year: int = 2025,
    duration_years: int = 10,
    cap_schedule_vintage: str | None = None,
) -> PayrollTaxPolicy:
    """
    Create policy to eliminate the Social Security wage cap entirely.

    Tax all wages at 12.4% (6.2% employee + 6.2% employer), with no benefit
    credit for the newly taxed earnings.

    Target: CBO, Options for Reducing the Deficit: 2027 to 2036 (pub. 62259),
    Option 49, no additional benefits -- -$1,893.3B over FY2027-2036
    (https://www.cbo.gov/budget-options/62996).

    Priced since 2026-12-23 (planning/lanes/REVIEW_social_security_cap.md) as
    :func:`create_ss_donut_hole` is, on all pay above the maximum. Nothing is
    fitted to the target. Until then this factory carried
    ``annual_revenue_change_billions=320.0``, a tenth of a -$3,200B target that
    appears in no Trustees Report.
    """
    return PayrollTaxPolicy(
        name="Eliminate SS Cap",
        description="Eliminate Social Security wage cap, tax all earnings at 12.4%",
        policy_type=PolicyType.PAYROLL_TAX,
        payroll_tax_type=PayrollTaxType.SOCIAL_SECURITY,
        ss_eliminate_cap=True,
        # The offset is the income-and-payroll rule, not these two channels.
        labor_supply_elasticity=0.0,
        tax_avoidance_elasticity=0.0,
        employer_share=OASDI_EMPLOYER_SHARE,
        effective_month=1,  # CBO: takes effect in January
        cap_schedule_vintage=cap_schedule_vintage,
        start_year=start_year,
        duration_years=duration_years,
    )


def create_ss_rate_increase(
    rate_change: float,
    start_year: int = 2025,
    duration_years: int = 10,
) -> PayrollTaxPolicy:
    """
    Create policy to increase Social Security payroll tax rate.

    Args:
        rate_change: Change in rate (e.g., 0.01 for 1pp increase)
        start_year: First year of policy
        duration_years: Duration

    Returns:
        PayrollTaxPolicy for rate increase

    Example:
        # 1pp increase (0.5% on each side)
        policy = create_ss_rate_increase(0.01)
    """
    rate_pp = rate_change * 100
    # Window-average of CBO ~$900B / 10yr per 1pp
    annual_revenue = rate_pp * CBO_PAYROLL_ESTIMATES["rate_1pp_annual"]

    return PayrollTaxPolicy(
        name=f"SS Rate +{rate_pp:.1f}pp",
        description=f"Increase Social Security payroll tax rate by {rate_pp:.1f} percentage points",
        policy_type=PolicyType.PAYROLL_TAX,
        payroll_tax_type=PayrollTaxType.SOCIAL_SECURITY,
        ss_rate_change=rate_change,
        labor_supply_elasticity=0.15,  # Rate increases have larger labor effects
        annual_revenue_change_billions=annual_revenue,
        start_year=start_year,
        duration_years=duration_years,
    )


def create_expand_niit(
    start_year: int = 2025,
    duration_years: int = 10,
) -> PayrollTaxPolicy:
    """
    Charge the 3.8% NIIT on the profits of owners who work in their business.

    High earners who take an active part in an S corporation, and some limited
    partners, pay neither the NIIT nor the Additional Medicare Tax on their share
    of its profits. This is CBO's December 2026 Option 56, from January 2027, and
    it repeats CBO's estimate for each year (:func:`niit_on_active_owners`).

    Until 2026-12-23 it carried ``annual_revenue_change_billions=25.0``, a tenth
    of JCT's November 2021 estimate for the Build Back Better bill, rounded.
    """
    return PayrollTaxPolicy(
        name="Expand NIIT to Pass-Through",
        description=(
            "From 2027, charge the 3.8% NIIT on high earners' profits from S corporations "
            "and limited partnerships they work in"
        ),
        policy_type=PolicyType.PAYROLL_TAX,
        payroll_tax_type=PayrollTaxType.NIIT,
        expand_niit_to_passthrough=True,
        start_year=start_year,
        duration_years=duration_years,
    )


def create_medicare_rate_increase(
    rate_change: float,
    start_year: int = 2025,
    duration_years: int = 10,
) -> PayrollTaxPolicy:
    """
    Create policy to increase Medicare payroll tax rate.

    Args:
        rate_change: Change in rate (e.g., 0.01 for 1pp increase)
        start_year: First year of policy
        duration_years: Duration

    Returns:
        PayrollTaxPolicy for Medicare rate increase
    """
    rate_pp = rate_change * 100
    # Medicare revenue ~$400B at 2.9%, so 1pp ≈ $140B window-average
    annual_revenue = rate_pp * 140.0

    return PayrollTaxPolicy(
        name=f"Medicare Rate +{rate_pp:.1f}pp",
        description=f"Increase Medicare payroll tax rate by {rate_pp:.1f} percentage points",
        policy_type=PolicyType.PAYROLL_TAX,
        payroll_tax_type=PayrollTaxType.MEDICARE,
        medicare_rate_change=rate_change,
        labor_supply_elasticity=0.12,
        annual_revenue_change_billions=annual_revenue,
        start_year=start_year,
        duration_years=duration_years,
    )


def create_new_payroll_tax(
    rate: float,
    employer_share: float = 0.0,
    start_year: int = 2025,
    effective_month: int = 1,
    duration_years: int = 10,
) -> PayrollTaxPolicy:
    """
    Create a new flat payroll tax on all covered earnings.

    Not a change to Social Security or Medicare: a separate levy on the same
    base as the Medicare tax, with no taxable maximum, whose proceeds are
    general revenues. This is the shape of CBO's Option 61 (*Options for
    Reducing the Deficit: 2025 to 2034*, pub. 60557, report p. 72), which
    states 1 percent and 2 percent alternatives "paid entirely by employees".

    Args:
        rate: Tax rate on covered earnings (0.01 for 1 percentage point).
        employer_share: Share of the statutory tax levied on employers.
        start_year: First fiscal year of the policy.
        effective_month: Calendar month the tax takes effect. January means
            nine of the first fiscal year's twelve months.
        duration_years: Duration.
    """
    rate_pp = rate * 100
    return PayrollTaxPolicy(
        name=f"New Payroll Tax +{rate_pp:.1f}pp",
        description=(
            f"Impose a new payroll tax of {rate_pp:.1f} percent on all covered "
            f"earnings, with no taxable maximum"
        ),
        policy_type=PolicyType.PAYROLL_TAX,
        payroll_tax_type=PayrollTaxType.NEW_EARNINGS_TAX,
        new_payroll_tax_rate=rate,
        employer_share=employer_share,
        effective_month=effective_month,
        start_year=start_year,
        duration_years=duration_years,
    )


def create_biden_payroll_proposal() -> PayrollTaxPolicy:
    """
    Create Biden's payroll tax proposal for Social Security.

    Key features:
    - Apply 12.4% SS tax on wages above $400K (donut hole)
    - Current cap (~$176K) + above $400K taxed
    - Gap between ~$176K and $400K exempt

    Priced as any other donut is (:func:`create_ss_donut_hole`).
    """
    policy = create_ss_donut_hole(threshold=400_000)
    policy.name = "Biden SS Tax Above $400K"
    policy.description = "Apply Social Security tax to wages above $400K (donut hole)"
    return policy


# =============================================================================
# VALIDATION SCENARIOS
# =============================================================================

# NOTE (2026-09-11): this dict is a DEAD DUPLICATE. The validation runners
# read fiscal_model/validation/scenarios.py, and nothing in fiscal_model/,
# scripts/ or tests/ reads a row of this one -- only the package `__init__`
# re-exports the name. It is corrected rather than deleted so that a reader who
# finds it does not take a superseded target for a live one; the authoritative
# rows, with their sources and their limitations, are in validation/scenarios.py.
PAYROLL_VALIDATION_SCENARIOS = {
    "ss_cap_90_pct": {
        "description": "SS cap to cover 90% of wages",
        "policy_factory": "create_ss_cap_90_percent",
        "expected_10yr": -727.6,  # Revenue gain (negative = deficit reduction)
        "source": "CBO, Options 2025-2034, Option 62 alternative 1",
        "notes": "Raise cap to the level that covers 90% of earnings ($305,100 in 2024)",
    },
    "ss_donut_250k": {
        "description": "SS tax on wages above $250K",
        "policy_factory": "create_ss_donut_hole",
        "expected_10yr": -1426.8,  # CBO 60557 Option 62 alt 2, FY2025-2034
        "source": "CBO, Options 2025-2034, Option 62 alternative 2",
        "notes": "Donut hole: tax current cap + above $250K",
    },
    "ss_eliminate_cap": {
        "description": "Eliminate SS wage cap",
        "policy_factory": "create_ss_eliminate_cap",
        "expected_10yr": -1893.3,  # CBO 62259 Option 49, FY2027-2036
        "source": "CBO, Options 2027-2036, Option 49 (no additional benefits)",
        "notes": "Tax all wages at 12.4%",
    },
    "expand_niit": {
        "description": "Expand NIIT to pass-through income",
        "policy_factory": "create_expand_niit",
        "expected_10yr": -342.2,  # CBO 62259 Option 56, FY2027-2036
        "source": "CBO, Options 2027-2036, Option 56",
        "notes": "Tax active owners' profits from S corporations and limited partnerships",
    },
}


def estimate_payroll_revenue(policy: PayrollTaxPolicy) -> dict:
    """
    Estimate total revenue effect of a payroll tax policy.

    Returns dict with:
        - annual_static: Average annual static effect
        - ten_year_static: Total 10-year static effect
        - behavioral_offset: Total behavioral offset
        - net_effect: Final effect after behavioral response
    """
    years = np.arange(10)

    if policy.uses_covered_earnings_base():
        # The covered-earnings path carries CBO's own wage growth, and the
        # first year carries the effective-month share, so each year is asked
        # for rather than grown from one annual.
        scored = [policy.start_year + int(t) for t in years]
        annual_effects = np.array(
            [policy.estimate_static_revenue_effect(0, year=year) for year in scored]
        )
        behavioral_effects = np.array(
            [
                policy.estimate_behavioral_offset_for_year(effect, year)
                for effect, year in zip(annual_effects, scored, strict=True)
            ]
        )
        annual_static = float(annual_effects[0])
    else:
        annual_static = policy.estimate_static_revenue_effect(0)
        behavioral = policy.estimate_behavioral_offset(annual_static)

        # Explicit annuals are window-average calibrations — leave flat over the
        # horizon (same rule as TaxCreditPolicy / FiscalPolicyScorer). Bottom-up
        # scores without an annual still get modest wage growth.
        if policy.annual_revenue_change_billions is not None:
            growth = 0.0
        else:
            growth = 0.04

        annual_effects = annual_static * ((1 + growth) ** years)
        behavioral_effects = behavioral * ((1 + growth) ** years)

    ten_year_static = np.sum(annual_effects)
    ten_year_behavioral = np.sum(behavioral_effects)

    return {
        "annual_static": annual_static,
        "ten_year_static": ten_year_static,
        "behavioral_offset": ten_year_behavioral,
        # The offset now carries the static effect's own sign (see
        # ``estimate_behavioral_offset``), so it is subtracted here rather than
        # added. The reported ``net_effect`` is unchanged for every caller.
        "net_effect": ten_year_static - ten_year_behavioral,
    }
