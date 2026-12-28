"""
Dollar scores for Social Security options, from the actuaries' own paths.

SSA's Chief Actuary (OCACT) prints each option's change in the trust funds'
cost and income rates by calendar year, in percent of taxable payroll
(``data_files/social_security/``). Lane BL2
(``planning/lanes/BL2_social_security_options.md``) turns them into dollars::

    calendar(y) = change_rate(y) x taxable_payroll(y)

Payroll-tax options are a :class:`~fiscal_model.payroll.PayrollTaxPolicy` that
names its OCACT provision. That module takes off what income tax and Medicare
tax lose on lower pay, and says when the tax arrives. The Social Security tax lost
on lower pay is in the paths already. Benefit options are a :class:`SocialSecurityBenefitPolicy`. Scheduled
benefits are assumed to be paid in full after the trust funds run out, as in
CBO's baseline.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from ..payroll import (
    OASDI_EMPLOYER_SHARE,
    PayrollTaxPolicy,
    PayrollTaxType,
    first_fiscal_year_share,
)
from ..policies import PolicyType, TransferPolicy
from .trust_fund import FIRST_YEAR, load_baseline, load_provision_paths, project, provisions_by_id

#: Build and Explore ids with an exact OCACT counterpart, for the line that says
#: what a package does to the trust funds. CBO's 90% option credits benefits on
#: the newly taxed earnings, hence E3.1.
BUILD_ID_TO_PROVISION: dict[str, str] = {
    "ss-cap-90pct": "E3.1",
    "ss-donut-250k": "E2.5",
    "ss-cap-eliminate": "E2.1",
    "chained-cpi-mandatory": "A3",
    "ss-chained-cpi-cola": "A3",
    "ss-cover-state-local": "F1",
    "ss-payroll-rate-13-4": "E1.10",
    "ss-retirement-age-68": "C1.2",
}

#: Policies that change Social Security's finances but match no OCACT table, each
#: in the words Build uses to say that its trust-fund line leaves them out. The
#: retirement-age tables stop at 68 and 69 where CBO's option goes to 70, and there
#: is none for CBO's uniform benefit or its new step in the benefit formula.
UNMAPPED_BUILD_IDS: dict[str, str] = {
    "social-security-retirement-age": "raising the retirement age to 70",
    "social-security-uniform-benefit": "the uniform benefit for new beneficiaries",
    "social-security-high-earner-benefits": "the lower benefits for high earners",
}


@lru_cache(maxsize=1)
def _taxable_payroll() -> dict[int, float]:
    return {row.year: row.taxable_payroll for row in load_baseline()}


def calendar_year_change(
    provision_id: str, year: int, years_early: int = 0
) -> tuple[float, float]:
    """``(income, cost)`` change in calendar ``year``, $ billions.

    ``years_early`` starts OCACT's path that many years sooner. Only the
    benchmark rows use it, to match the start date in the document they are
    scored against.
    """
    path_year = year + years_early
    if path_year < FIRST_YEAR:
        return 0.0, 0.0
    path = load_provision_paths()[provision_id]
    payroll = _taxable_payroll()[year]
    return (
        path.change_income_rate[path_year] / 100.0 * payroll,
        path.change_cost_rate[path_year] / 100.0 * payroll,
    )


def share_phased_in(provision_id: str, year: int) -> float:
    """How much of an option is in force in ``year``, by its change in the income rate."""
    changes = load_provision_paths()[provision_id].change_income_rate
    return max(0.0, changes.get(year, 0.0)) / max(changes.values())


def fiscal_year_change(
    provision_id: str, year: int, years_early: int = 0
) -> tuple[float, float]:
    """``(income, cost)`` change of a benefit option in fiscal ``year``, $ billions.

    Benefits are paid every month, so a fiscal year holds nine months of its own
    calendar year and three of the one before.
    """
    now = first_fiscal_year_share(1)
    income, cost = calendar_year_change(provision_id, year, years_early)
    first_payroll_year = min(_taxable_payroll())
    if year - 1 < first_payroll_year:
        return now * income, now * cost
    last_income, last_cost = calendar_year_change(provision_id, year - 1, years_early)
    return (
        now * income + (1.0 - now) * last_income,
        now * cost + (1.0 - now) * last_cost,
    )


@dataclass
class SocialSecurityBenefitPolicy(TransferPolicy):
    """A benefit option on OCACT's path, net of the income tax on benefits."""

    ocact_provision: str = "A3"
    ocact_years_early: int = 0

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.ocact_provision not in provisions_by_id():
            raise ValueError(f"Unknown OCACT provision {self.ocact_provision!r}")

    def estimate_cost_effect_for_year(self, year: int) -> float:
        """Change in benefits less the income tax on them, $ billions."""
        income, cost = fiscal_year_change(
            self.ocact_provision, int(year), self.ocact_years_early
        )
        return cost - income

    def estimate_cost_effect(self, baseline_cost: float) -> float:
        """The policy's tenth year; the scorer asks for each year instead."""
        return self.estimate_cost_effect_for_year(self.start_year + self.duration_years - 1)


def create_ss_chained_cpi_cola(
    start_year: int = 2025, years_early: int = 0
) -> SocialSecurityBenefitPolicy:
    """COLA on the chained CPI-W from December 2027 (OCACT A3)."""
    return SocialSecurityBenefitPolicy(
        name="Social Security COLA on the Chained CPI",
        description="Compute the COLA with a chained CPI from December 2027",
        policy_type=PolicyType.SOCIAL_SECURITY,
        start_year=start_year,
        duration_years=10,
        ocact_provision="A3",
        ocact_years_early=years_early,
    )


def create_ss_retirement_age_68(start_year: int = 2025) -> SocialSecurityBenefitPolicy:
    """Full retirement age to 68 by 2 months a year from 2027 (OCACT C1.2)."""
    return SocialSecurityBenefitPolicy(
        name="Raise the Full Retirement Age to 68",
        description=(
            "Raise the full retirement age 2 months a year for people turning 62 "
            "in 2027 through 2032"
        ),
        policy_type=PolicyType.SOCIAL_SECURITY,
        start_year=start_year,
        duration_years=10,
        ocact_provision="C1.2",
    )


def create_ss_cover_state_local(start_year: int = 2025, years_early: int = 0) -> PayrollTaxPolicy:
    """Cover newly hired state and local workers from 2027 (OCACT F1)."""
    return PayrollTaxPolicy(
        name="Cover New State and Local Workers",
        description="Extend Social Security to state and local employees hired from 2027",
        policy_type=PolicyType.PAYROLL_TAX,
        payroll_tax_type=PayrollTaxType.SOCIAL_SECURITY,
        ocact_provision="F1",
        ocact_years_early=years_early,
        employer_share=OASDI_EMPLOYER_SHARE,
        labor_supply_elasticity=0.0,
        tax_avoidance_elasticity=0.0,
        start_year=start_year,
        duration_years=10,
    )


def create_ss_payroll_rate_13_4(start_year: int = 2025) -> PayrollTaxPolicy:
    """Payroll tax rate from 12.4% to 13.4%, 0.1 point a year, 2028-2037 (OCACT E1.10)."""
    return PayrollTaxPolicy(
        name="Raise the Payroll Tax Rate to 13.4%",
        description="Raise the Social Security tax rate 0.1 point a year from 2028 through 2037",
        policy_type=PolicyType.PAYROLL_TAX,
        payroll_tax_type=PayrollTaxType.SOCIAL_SECURITY,
        ss_rate_change=0.01,
        ocact_provision="E1.10",
        employer_share=OASDI_EMPLOYER_SHARE,
        labor_supply_elasticity=0.0,
        tax_avoidance_elasticity=0.0,
        start_year=start_year,
        duration_years=10,
    )


@dataclass(frozen=True)
class PackageSolvency:
    """What a Build package does to the combined trust funds."""

    provision_ids: tuple[str, ...]
    uncounted_ids: tuple[str, ...]
    depletion_year: int | None
    share_of_shortfall_closed: float


def package_solvency(build_ids: list[str]) -> PackageSolvency:
    """The Trustees ledger with every mapped policy, added without interactions."""
    provisions = {BUILD_ID_TO_PROVISION[b] for b in build_ids if b in BUILD_ID_TO_PROVISION}
    plan = project(provisions)
    return PackageSolvency(
        provision_ids=plan.provision_ids,
        uncounted_ids=tuple(b for b in build_ids if b in UNMAPPED_BUILD_IDS),
        depletion_year=plan.depletion_year,
        share_of_shortfall_closed=plan.share_of_shortfall_closed,
    )


__all__ = [
    "BUILD_ID_TO_PROVISION",
    "UNMAPPED_BUILD_IDS",
    "PackageSolvency",
    "SocialSecurityBenefitPolicy",
    "calendar_year_change",
    "create_ss_chained_cpi_cola",
    "create_ss_cover_state_local",
    "create_ss_payroll_rate_13_4",
    "create_ss_retirement_age_68",
    "fiscal_year_change",
    "package_solvency",
]
