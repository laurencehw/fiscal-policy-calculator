"""
Factory functions for tax expenditure reform policies.

There are two kinds. The factories for state and local taxes, mortgage interest and
gifts to charity carry no typed-in amount, whichever ``mode`` is asked for.
``salt_itemizers``, ``mortgage_interest`` and ``charitable_gifts`` work their scores
out from who would itemize.

The others carry an ``annual_revenue_change_billions`` that was set by hand to
reach an outside figure. They default to
:data:`~fiscal_model.tax_expenditures_core.EXPENDITURE_APP_MODE`, which is
``reported``, so their scores repeat that amount. ``mode="derived"`` ignores it
and runs the same rules, which is how ``validation/loo.py`` measures them.
"""

from .edition import current_edition
from .policies import PolicyType
from .salt_itemizers import RestOfLaw
from .tax_expenditures_core import (
    EXPENDITURE_APP_MODE,
    CapUnit,
    SaltCapBaseline,
    TaxExpenditurePolicy,
    TaxExpenditureType,
)


def create_cap_employer_health_exclusion(
    cap_amount: float = 50_000,
    start_year: int = 2026,
    duration_years: int = 10,
    mode: str = EXPENDITURE_APP_MODE,
    caps_by_coverage_tier: dict[str, float] | None = None,
) -> TaxExpenditurePolicy:
    """
    Create policy to cap employer health insurance exclusion.

    ``cap_amount`` is a cap on excludable **premiums**, not on the tax benefit,
    which is why ``cap_unit`` is stated. Published designs of this option cap
    at a percentile of premiums rather than a round dollar figure -- CBO's
    Option 56 sets the 50th percentile at $10,000 individual / $24,400 family
    in 2028 -- and ``caps_by_coverage_tier`` is how such a design is written.
    """
    return TaxExpenditurePolicy(
        name=f"Cap Employer Health Exclusion at ${cap_amount/1000:.0f}K",
        description=f"Cap tax exclusion for employer health insurance at ${cap_amount:,.0f}",
        policy_type=PolicyType.TAX_DEDUCTION,
        expenditure_type=TaxExpenditureType.EMPLOYER_HEALTH,
        action="cap",
        cap_amount=cap_amount,
        cap_unit=CapUnit.BASE_DOLLARS,
        caps_by_coverage_tier=caps_by_coverage_tier,
        behavioral_elasticity=0.0,
        annual_revenue_change_billions=31.2,
        start_year=start_year,
        duration_years=duration_years,
        mode=mode,
    )


def create_eliminate_mortgage_deduction(
    start_year: int = 2026,
    duration_years: int = 10,
    mode: str = EXPENDITURE_APP_MODE,
    salt_baseline: SaltCapBaseline = SaltCapBaseline.CURRENT_LAW,
) -> TaxExpenditurePolicy:
    """
    Create policy to eliminate the mortgage interest deduction.

    Worth what the deduction costs on today's law, worked out on tax returns for each
    year (``mortgage_interest``), less 14.5 percent for the homeowners who would sell
    other assets to pay down their mortgages (Poterba and Sinai; see
    ``OFFSET_MAGNITUDES``). ``salt_baseline`` is the limit on state and local taxes
    in force beside it, which decides with who itemizes.
    """
    return TaxExpenditurePolicy(
        name="Eliminate Mortgage Interest Deduction",
        description="Repeal the mortgage interest deduction for home purchases",
        policy_type=PolicyType.TAX_DEDUCTION,
        expenditure_type=TaxExpenditureType.MORTGAGE_INTEREST,
        action="eliminate",
        behavioral_elasticity=0.0,
        salt_baseline=salt_baseline,
        start_year=start_year,
        duration_years=duration_years,
        mode=mode,
    )


def create_repeal_salt_cap(
    start_year: int = 2026,
    duration_years: int = 10,
    mode: str = EXPENDITURE_APP_MODE,
    salt_baseline: SaltCapBaseline = SaltCapBaseline.CURRENT_LAW,
    salt_incomes: str | None = None,
    salt_rest_of_law: RestOfLaw = RestOfLaw.TODAY,
) -> TaxExpenditurePolicy:
    """
    Create policy to repeal the SALT deduction cap.

    Priced against ``salt_baseline``, which defaults to **current law**: under
    P.L. 119-21 sec. 70120 the cap is $40,400 in 2026 rising 1%/yr through
    2029 and $10,000 only from 2030, so repeal costs less than it does against
    the permanent $10,000 cap in PWBM's Table 3. ``salt_itemizers`` works both
    out, counting the people who would start to itemize. ``salt_incomes`` and
    ``salt_rest_of_law`` name the projection and the rest of the tax law, so that
    a comparison can use the ones its document used.
    """
    return TaxExpenditurePolicy(
        name="Repeal SALT Cap",
        description="Remove the cap on the state and local tax deduction",
        policy_type=PolicyType.TAX_DEDUCTION,
        expenditure_type=TaxExpenditureType.SALT,
        action="expand",
        behavioral_elasticity=0.0,
        salt_baseline=salt_baseline,
        salt_incomes=salt_incomes or current_edition(),
        salt_rest_of_law=salt_rest_of_law,
        start_year=start_year,
        duration_years=duration_years,
        mode=mode,
    )


def create_keep_raised_salt_cap(
    start_year: int = 2026,
    duration_years: int = 10,
    mode: str = EXPENDITURE_APP_MODE,
    salt_baseline: SaltCapBaseline = SaltCapBaseline.CURRENT_LAW,
    salt_incomes: str | None = None,
    salt_rest_of_law: RestOfLaw = RestOfLaw.TODAY,
) -> TaxExpenditurePolicy:
    """
    Create policy to keep P.L. 119-21's raised SALT cap after 2029.

    Current law reverts the cap to $10,000 from 2030. This reform carries the
    2029 limitation and threshold forward at the statute's own 101 percent a
    year, phasedown included (``SaltCapBaseline.RAISED_CAP_PERMANENT``), so it
    costs nothing through 2029 and the gap between the two cap paths after.
    ``salt_itemizers`` works it out. No published score is attached (lane BET3).
    """
    return TaxExpenditurePolicy(
        name="Keep the $40K SALT Cap After 2029",
        description=(
            "Keep the raised state and local tax deduction cap past 2029 "
            "instead of letting it fall back to $10,000"
        ),
        policy_type=PolicyType.TAX_DEDUCTION,
        expenditure_type=TaxExpenditureType.SALT,
        action="expand",
        behavioral_elasticity=0.0,
        salt_baseline=salt_baseline,
        salt_incomes=salt_incomes or current_edition(),
        salt_rest_of_law=salt_rest_of_law,
        salt_reform_path=SaltCapBaseline.RAISED_CAP_PERMANENT,
        start_year=start_year,
        duration_years=duration_years,
        mode=mode,
    )


def create_enacted_salt_cap(
    start_year: int = 2026,
    duration_years: int = 10,
    mode: str = EXPENDITURE_APP_MODE,
    salt_baseline: SaltCapBaseline = SaltCapBaseline.LAPSED_CAP,
    salt_incomes: str | None = None,
    salt_rest_of_law: RestOfLaw = RestOfLaw.TODAY,
) -> TaxExpenditurePolicy:
    """
    The SALT cap P.L. 119-21 enacted, measured against no cap at all.

    Before that law the $10,000 cap ran out after 2025, so JCT's line item for
    sec. 70120 is what the whole enacted cap raises: $40,000 rising 1 percent a
    year through 2029, its phasedown, and $10,000 from 2030. The policy goes
    from ``LAPSED_CAP`` to ``CURRENT_LAW``, and ``salt_itemizers`` works out both
    costs. It scores the ``pl119_21_salt_cap_40k`` comparison and is not a
    proposal on the site, because it is already law.
    """
    return TaxExpenditurePolicy(
        name="P.L. 119-21 SALT Cap",
        description=(
            "Cap the state and local tax deduction as P.L. 119-21 does, "
            "compared with letting the cap end after 2025"
        ),
        policy_type=PolicyType.TAX_DEDUCTION,
        expenditure_type=TaxExpenditureType.SALT,
        action="expand",
        behavioral_elasticity=0.0,
        salt_baseline=salt_baseline,
        salt_incomes=salt_incomes or current_edition(),
        salt_rest_of_law=salt_rest_of_law,
        salt_reform_path=SaltCapBaseline.CURRENT_LAW,
        start_year=start_year,
        duration_years=duration_years,
        mode=mode,
    )


def create_eliminate_salt_deduction(
    start_year: int = 2026,
    duration_years: int = 10,
    mode: str = EXPENDITURE_APP_MODE,
    salt_baseline: SaltCapBaseline = SaltCapBaseline.CURRENT_LAW,
    salt_incomes: str | None = None,
    salt_rest_of_law: RestOfLaw = RestOfLaw.TODAY,
) -> TaxExpenditurePolicy:
    """
    Create policy to eliminate the SALT deduction entirely.

    Repeal is worth the deduction that is actually claimed under
    ``salt_baseline``, which defaults to **current law**. On CBO Option 49's
    own baseline the $10,000 cap lapsed after 2025 and a 2026 window prices the
    *unlimited* deduction; under P.L. 119-21 sec. 70120 it prices a deduction
    capped at $40,400 rising 1%/yr to 2029 and $10,000 thereafter.
    """
    return TaxExpenditurePolicy(
        name="Eliminate SALT Deduction",
        description="Completely eliminate state and local tax deduction",
        policy_type=PolicyType.TAX_DEDUCTION,
        expenditure_type=TaxExpenditureType.SALT,
        action="eliminate",
        behavioral_elasticity=0.0,
        salt_baseline=salt_baseline,
        salt_incomes=salt_incomes or current_edition(),
        salt_rest_of_law=salt_rest_of_law,
        start_year=start_year,
        duration_years=duration_years,
        mode=mode,
    )


def create_cap_charitable_deduction(
    cap_rate: float = 0.28,
    start_year: int = 2026,
    duration_years: int = 10,
    mode: str = EXPENDITURE_APP_MODE,
) -> TaxExpenditurePolicy:
    """
    Limit what a deducted dollar of gifts to charity may save to ``cap_rate``.

    The deduction stays. A dollar of gifts that takes income out of a bracket
    above ``cap_rate`` saves only that rate. What it raises, and how much less
    people would give, is worked out on tax returns by ``charitable_gifts``.
    """
    return TaxExpenditurePolicy(
        name=f"Cap Charitable Deduction at {cap_rate*100:.0f}%",
        description=f"Limit charitable deduction value to {cap_rate*100:.0f}% rate",
        policy_type=PolicyType.TAX_DEDUCTION,
        expenditure_type=TaxExpenditureType.CHARITABLE,
        action="cap",
        cap_rate=cap_rate,
        cap_unit=CapUnit.BENEFIT_RATE,
        behavioral_elasticity=0.0,
        start_year=start_year,
        duration_years=duration_years,
        mode=mode,
    )


def create_eliminate_step_up_basis(
    exemption: float = 1_000_000,
    start_year: int = 2026,
    duration_years: int = 10,
    mode: str = EXPENDITURE_APP_MODE,
) -> TaxExpenditurePolicy:
    """Create policy to eliminate step-up in basis at death."""
    return TaxExpenditurePolicy(
        name="Eliminate Step-Up Basis",
        description=f"Tax capital gains at death (${exemption/1e6:.0f}M exemption)",
        policy_type=PolicyType.TAX_DEDUCTION,
        expenditure_type=TaxExpenditureType.STEP_UP_BASIS,
        action="eliminate",
        cap_amount=exemption,
        behavioral_elasticity=0.0,
        annual_revenue_change_billions=43.6,
        start_year=start_year,
        duration_years=duration_years,
        mode=mode,
    )


def create_eliminate_like_kind_exchange(
    start_year: int = 2026,
    duration_years: int = 10,
    mode: str = EXPENDITURE_APP_MODE,
) -> TaxExpenditurePolicy:
    """Create policy to eliminate like-kind exchanges."""
    return TaxExpenditurePolicy(
        name="Eliminate Like-Kind Exchanges",
        description="Repeal Section 1031 like-kind exchange deferral",
        policy_type=PolicyType.TAX_DEDUCTION,
        expenditure_type=TaxExpenditureType.LIKE_KIND_EXCHANGE,
        action="eliminate",
        behavioral_elasticity=0.0,
        annual_revenue_change_billions=7.0,
        start_year=start_year,
        duration_years=duration_years,
        mode=mode,
    )


def create_cap_retirement_contributions(
    cap_amount: float = 20_000,
    start_year: int = 2026,
    duration_years: int = 10,
    mode: str = EXPENDITURE_APP_MODE,
) -> TaxExpenditurePolicy:
    """
    Create policy to cap tax-advantaged retirement contributions.

    ``cap_amount`` is a cap on annual **contributions**. No contribution
    distribution is transcribed for retirement plans, so ``mode="derived"``
    raises ``ExpenditureDistributionMissing`` rather than approximating the
    share affected -- that approximation is the bug this lane removed.
    """
    return TaxExpenditurePolicy(
        name=f"Cap Retirement Contributions at ${cap_amount/1000:.0f}K",
        description=f"Limit tax-advantaged retirement contributions to ${cap_amount:,.0f}/year",
        policy_type=PolicyType.TAX_DEDUCTION,
        expenditure_type=TaxExpenditureType.RETIREMENT_CONTRIBUTIONS,
        action="cap",
        cap_amount=cap_amount,
        cap_unit=CapUnit.BASE_DOLLARS,
        behavioral_elasticity=0.0,
        annual_revenue_change_billions=13.1,
        start_year=start_year,
        duration_years=duration_years,
        mode=mode,
    )
