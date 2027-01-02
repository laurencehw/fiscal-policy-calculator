"""
Factory functions for common tax credit policies.
"""

from .credits_core import (
    CREDIT_MODE_CURRENT_LAW,
    CREDIT_MODE_DERIVED,
    CREDIT_RECIPIENT_COUNTS,
    CTC_CURRENT_LAW,
    CreditType,
    TaxCreditPolicy,
)
from .policies import PolicyType


def create_ctc_expansion(
    credit_per_child: float,
    fully_refundable: bool = False,
    remove_phase_out: bool = False,
    start_year: int = 2025,
    duration_years: int = 10,
    name: str | None = None,
) -> TaxCreditPolicy:
    """Create a Child Tax Credit expansion policy."""
    current_credit = CTC_CURRENT_LAW["credit_per_child"]
    credit_change = credit_per_child - current_credit

    return TaxCreditPolicy(
        name=name or f"CTC Expansion to ${credit_per_child:,.0f}",
        description=f"Expand Child Tax Credit from ${current_credit:,.0f} to "
        f"${credit_per_child:,.0f} per child"
        f"{', fully refundable' if fully_refundable else ''}"
        f"{', remove phase-out' if remove_phase_out else ''}",
        policy_type=PolicyType.TAX_CREDIT,
        credit_type=CreditType.CHILD_TAX_CREDIT,
        is_partially_refundable=not fully_refundable,
        max_credit_per_unit=credit_per_child,
        credit_change_per_unit=credit_change,
        units_affected_millions=CREDIT_RECIPIENT_COUNTS["ctc_children"],
        has_phase_out=True,
        phase_out_threshold_single=CTC_CURRENT_LAW["phase_out_start_single"],
        phase_out_threshold_married=CTC_CURRENT_LAW["phase_out_start_married"],
        phase_out_rate=CTC_CURRENT_LAW["phase_out_rate"],
        refundable_max=CTC_CURRENT_LAW["refundable_max"],
        refund_rate=CTC_CURRENT_LAW["refund_rate"],
        refund_threshold=CTC_CURRENT_LAW["refund_threshold"],
        make_fully_refundable=fully_refundable,
        remove_phase_out=remove_phase_out,
        participation_rate=0.90,
        start_year=start_year,
        duration_years=duration_years,
    )


def create_biden_ctc_2021() -> TaxCreditPolicy:
    """Create the Biden 2021 American Rescue Plan CTC expansion.

    The ARP's actual design, as ARPA sec. 9611 wrote it: $3,600 per child
    under 6 and $3,000 for ages 6 through 17, fully refundable, with the
    *increment* over the pre-existing $2,000 phasing down at 5% from
    $75,000 for a single filer, $112,500 for a head of household and $150,000
    for a couple, while the $2,000 itself keeps the $200,000 / $400,000
    thresholds. This used to be modelled as a flat $3,300 credit
    phasing out in one tier from $75,000 - a shape that both overstates the
    phase-out on the base credit and cannot see the age-17 expansion. Neither
    the amount nor the thresholds are fitted: every one is in the statute.
    """
    avg_credit = 3300
    return TaxCreditPolicy(
        name="Biden CTC 2021 (ARP-style)",
        description="Expand CTC to $3,600 (under 6) / $3,000 (6-17), fully refundable",
        policy_type=PolicyType.TAX_CREDIT,
        credit_type=CreditType.CHILD_TAX_CREDIT,
        is_refundable=True,
        max_credit_per_unit=3000.0,
        max_credit_under_6=3600.0,
        # 17-year-olds qualified under the ARP: the bound is exclusive, so 18.
        expand_qualifying_age=18,
        # The pre-existing $2,000 is not subject to the lower phase-out.
        protected_credit_per_unit=CTC_CURRENT_LAW["credit_per_child"],
        credit_change_per_unit=avg_credit - CTC_CURRENT_LAW["credit_per_child"],
        units_affected_millions=CREDIT_RECIPIENT_COUNTS["ctc_children"],
        has_phase_out=True,
        # A head of household's. A single filer has half of the couple's.
        phase_out_threshold_single=112_500.0,
        phase_out_threshold_married=150000.0,
        phase_out_rate=0.05,
        make_fully_refundable=True,
        participation_rate=0.92,
        # Window-average annual already embeds official behavioral assumptions.
        taxable_income_elasticity=0.0,
        labor_supply_elasticity=0.0,
        annual_revenue_change_billions=-160.0,
        start_year=2025,
        duration_years=10,
    )


def create_restore_2021_child_credit(
    start_year: int = 2026, duration_years: int = 10, include_age_17: bool = True
) -> TaxCreditPolicy:
    """The 2021 child credit again, scored against today's credit.

    ARPA sec. 9611: $3,600 for a child under 6 and $3,000 for an older one, up
    to age 17, paid in full to families that owe little or no tax. The part above
    the older $2,000 shrinks from $150,000 for a couple, $112,500 for a head of
    household and $75,000 for a single filer. The amounts are not indexed, as in
    that law.

    ``include_age_17=False`` leaves 17-year-olds on today's $500 credit, the
    design Tax Foundation scored in December 2026.
    """
    return TaxCreditPolicy(
        name="Restore the 2021 Child Tax Credit",
        description=(
            f"$3,600 for a child under 6 and $3,000 up to age {17 if include_age_17 else 16}, "
            "fully refundable, against today's credit"
        ),
        policy_type=PolicyType.TAX_CREDIT,
        credit_type=CreditType.CHILD_TAX_CREDIT,
        mode=CREDIT_MODE_CURRENT_LAW,
        is_refundable=True,
        make_fully_refundable=True,
        max_credit_per_unit=3000.0,
        max_credit_under_6=3600.0,
        protected_credit_per_unit=2000.0,
        expand_qualifying_age=18 if include_age_17 else 17,
        phase_out_threshold_single=112_500.0,
        phase_out_threshold_married=150_000.0,
        phase_out_rate=0.05,
        taxable_income_elasticity=0.0,
        labor_supply_elasticity=0.0,
        start_year=start_year,
        duration_years=duration_years,
    )


def create_arp_recovery_rebate() -> TaxCreditPolicy:
    """
    Create the ARP 2021 Recovery Rebate ("third stimulus check").

    \\$1,400 per person (adults + dependents), steep phaseout: single
    filers $75k-$80k, joint $150k-$160k. Fully refundable. One-time
    2021 only.

    Modeled as an ``OTHER``-type TaxCreditPolicy with a per-household
    credit of \\$4,200 (2.1 person average after weighting) and a
    \\$75k single-filer threshold with 0.28 phase-out rate — that's
    $1,400 / \\$5,000 of phaseout width, which matches the actual
    statutory design for the single-filer case.

    Added to the 2021 child credit and childless EITC when the package is
    compared with the Tax Policy Center's table
    (``validation/benchmark_runners.py``).
    """
    return TaxCreditPolicy(
        name="ARP Recovery Rebate 2021",
        description="\\$1,400 per person one-time payment (ARP)",
        policy_type=PolicyType.TAX_CREDIT,
        credit_type=CreditType.OTHER,
        is_refundable=True,
        max_credit_per_unit=4200,
        credit_change_per_unit=4200,
        # The per-*person* amount, which is what the statute pays and what the
        # microsim path scores: $1,400 for the filer, the spouse and every
        # dependent. The $4,200 above is the 2.1-person average the
        # bracket-aggregate path needs and is kept for it.
        credit_per_person=1400.0,
        # ~130M filers received some amount; ~165M eligible before phaseout.
        units_affected_millions=130.0,
        has_phase_out=True,
        phase_out_threshold_single=75000.0,
        phase_out_threshold_married=150000.0,
        phase_out_end_single=80000.0,
        phase_out_end_married=160000.0,
        # Steep phaseout: \$1,400 / \$5,000 width = 0.28 per dollar of
        # excess income. With the underlying model's formula
        # (credit_reduction = excess_income * rate / credit), this
        # saturates at full phase-out by +\$5K income.
        phase_out_rate=0.28,
        participation_rate=0.92,
        annual_revenue_change_billions=-411.0,  # Treasury FY2021 outlay
        start_year=2021,
        duration_years=1,
    )


def create_ctc_permanent_extension() -> TaxCreditPolicy:
    """Extend the 2017 law's child credit past 2025, when it was due to end.

    Worked out family by family on the CPS file, against the $1,000 credit that
    would have come back in 2026. The July 2025 tax law has since kept the credit.
    """
    return TaxCreditPolicy(
        name="CTC Permanent Extension",
        description="Extend current $2,000 CTC beyond 2025 sunset",
        policy_type=PolicyType.TAX_CREDIT,
        credit_type=CreditType.CHILD_TAX_CREDIT,
        is_partially_refundable=True,
        max_credit_per_unit=CTC_CURRENT_LAW["credit_per_child"],
        credit_change_per_unit=(
            CTC_CURRENT_LAW["credit_per_child"] - CTC_CURRENT_LAW["pre_tcja_credit"]
        ),
        units_affected_millions=CREDIT_RECIPIENT_COUNTS["ctc_children"],
        has_phase_out=True,
        phase_out_threshold_single=CTC_CURRENT_LAW["phase_out_start_single"],
        phase_out_threshold_married=CTC_CURRENT_LAW["phase_out_start_married"],
        phase_out_rate=CTC_CURRENT_LAW["phase_out_rate"],
        refundable_max=CTC_CURRENT_LAW["refundable_max"],
        refund_rate=CTC_CURRENT_LAW["refund_rate"],
        refund_threshold=CTC_CURRENT_LAW["refund_threshold"],
        participation_rate=0.90,
        taxable_income_elasticity=0.0,
        labor_supply_elasticity=0.0,
        mode=CREDIT_MODE_DERIVED,
        start_year=2026,
        duration_years=10,
    )


def create_eitc_expansion(
    childless_max_increase: float = 0.0,
    with_children_increase_pct: float = 0.0,
    expand_age_range: bool = False,
    start_year: int = 2025,
    duration_years: int = 10,
) -> TaxCreditPolicy:
    """Create an EITC expansion policy."""
    if childless_max_increase > 0:
        childless_cost = (
            childless_max_increase
            * CREDIT_RECIPIENT_COUNTS["eitc_childless"]
            * 0.85
            / 1000
        )
    else:
        childless_cost = 0.0

    if with_children_increase_pct > 0:
        current_with_children_cost = 22.0 * 3.0
        with_children_cost = current_with_children_cost * with_children_increase_pct
    else:
        with_children_cost = 0.0

    if expand_age_range:
        age_expansion_cost = 5.0 * 0.6 * 0.5 / 1
    else:
        age_expansion_cost = 0.0

    total_cost = childless_cost + with_children_cost + age_expansion_cost

    desc_parts = []
    if childless_max_increase > 0:
        desc_parts.append(f"+${childless_max_increase:,.0f} max for childless")
    if with_children_increase_pct > 0:
        desc_parts.append(f"+{with_children_increase_pct*100:.0f}% for families")
    if expand_age_range:
        desc_parts.append("expand age 19-24/65+")

    return TaxCreditPolicy(
        name="EITC Expansion",
        description=f"Expand EITC: {', '.join(desc_parts)}",
        policy_type=PolicyType.TAX_CREDIT,
        credit_type=CreditType.EARNED_INCOME_CREDIT,
        is_refundable=True,
        has_phase_in=True,
        has_phase_out=True,
        participation_rate=0.80,
        labor_supply_elasticity=0.25,
        annual_revenue_change_billions=-total_cost,
        start_year=start_year,
        duration_years=duration_years,
    )


def create_restore_2021_childless_credit(
    start_year: int = 2026, duration_years: int = 10
) -> TaxCreditPolicy:
    """The 2021 earned income credit for workers without children, against today's.

    ARPA sec. 9621 paid 15.3 cents a dollar up to $9,820 of earnings in 2021 and
    took the credit back at the same rate from $11,610 of income ($17,560 for a
    couple). It covered ages 19 and up. These are those amounts after six years
    of indexing, as Tax Foundation states them for 2027 in its December 2026
    estimate. In that year today's credit is at most $681 in CBO's projection of
    February 2026. The IRS has since set $685 (Rev. Proc. 2026-35).
    """
    return TaxCreditPolicy(
        name="Expand the Childless EITC",
        description=(
            "Up to $1,883 in 2027 for workers without children, from age 19 and with "
            "no upper age limit, against today's credit"
        ),
        policy_type=PolicyType.TAX_CREDIT,
        credit_type=CreditType.EARNED_INCOME_CREDIT,
        mode=CREDIT_MODE_CURRENT_LAW,
        is_refundable=True,
        include_childless_adults=True,
        amounts_stated_for=2027,
        max_credit_per_unit=1_883.0,
        has_phase_in=True,
        phase_in_rate=0.153,
        phase_in_end=12_310.0,
        phase_out_rate=0.153,
        phase_out_threshold_single=14_560.0,
        phase_out_threshold_married=22_020.0,
        taxable_income_elasticity=0.0,
        labor_supply_elasticity=0.0,
        start_year=start_year,
        duration_years=duration_years,
    )


def create_biden_eitc_childless() -> TaxCreditPolicy:
    """The credit for workers without children in the President's budget for 2025.

    It is the 2021 credit from tax year 2024 on, with its amounts raised for prices since 2021.
    Penn Wharton's review of the budget prints them for 2024: at most $1,749, reached at $11,430 of
    earnings and falling from $13,510 of income. A couple's line is $6,920 higher, as in today's
    credit (https://budgetmodel.wharton.upenn.edu/issues/2024/5/22/president-bidens-fy2025-budget-proposal).
    """
    return TaxCreditPolicy(
        name="Biden EITC Childless Expansion",
        description="Up to $1,749 in 2024 for workers without children, from age 19",
        policy_type=PolicyType.TAX_CREDIT,
        credit_type=CreditType.EARNED_INCOME_CREDIT,
        mode=CREDIT_MODE_CURRENT_LAW,
        is_refundable=True,
        include_childless_adults=True,
        amounts_stated_for=2024,
        max_credit_per_unit=1_749.0,
        has_phase_in=True,
        phase_in_rate=0.153,
        phase_in_end=11_430.0,
        phase_out_rate=0.153,
        phase_out_threshold_single=13_510.0,
        phase_out_threshold_married=20_430.0,
        taxable_income_elasticity=0.0,
        labor_supply_elasticity=0.0,
        start_year=2024,
        duration_years=10,
    )
