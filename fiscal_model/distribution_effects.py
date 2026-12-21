"""
Policy-specific effect calculators for distributional analysis.
"""

from typing import Any

from .distribution_core import DistributionalResult, IncomeGroup
from .policies import Policy, TaxPolicy


def _get_credit_policy():
    from .credits import CreditType, TaxCreditPolicy

    return TaxCreditPolicy, CreditType


def _get_tcja_policy():
    from .tcja import TCJAExtensionPolicy

    return TCJAExtensionPolicy


def _get_corporate_policy():
    from .corporate import CorporateTaxPolicy

    return CorporateTaxPolicy


def _get_payroll_policy():
    from .payroll import PayrollTaxPolicy

    return PayrollTaxPolicy


def _get_tax_expenditure_policy():
    from .tax_expenditures import TaxExpenditurePolicy

    return TaxExpenditurePolicy


def build_distribution_result(
    *,
    group: IncomeGroup,
    tax_change_total: float,
    tax_change_avg: float,
    tax_change_pct_income: float,
    pct_with_increase: float,
    pct_with_decrease: float,
) -> DistributionalResult:
    """Build a standard distribution result payload."""
    baseline_etr = group.effective_tax_rate
    new_tax = group.baseline_tax + tax_change_total
    new_etr = new_tax / group.total_agi if group.total_agi > 0 else 0.0

    return DistributionalResult(
        income_group=group,
        tax_change_total=tax_change_total,
        tax_change_avg=tax_change_avg,
        tax_change_pct_income=tax_change_pct_income,
        share_of_total_change=0.0,
        pct_with_increase=pct_with_increase,
        pct_with_decrease=pct_with_decrease,
        pct_unchanged=100 - pct_with_increase - pct_with_decrease,
        baseline_etr=baseline_etr,
        new_etr=new_etr,
        etr_change=new_etr - baseline_etr,
    )


def _marginal_excess_from_brackets(
    brackets: list | None,
    group_floor: float,
    group_ceiling: float,
    threshold: float,
) -> tuple[float, float, float] | None:
    """Per-bracket marginal-excess base for a threshold rate change.

    Slices each SOI bracket by the intersection of the group range and the
    affected range ``[threshold, ∞)`` (uniform-within-bracket), then sums
    ``max(0, taxable − threshold × returns)`` per slice. Returns
    ``(excess_base_$B, affected_taxable_$B, affected_returns)``, or ``None``
    when brackets are unavailable or the policy has no threshold (callers
    fall back to the group-aggregate path).
    """
    if not brackets or threshold <= 0:
        return None

    excess = 0.0
    affected_taxable = 0.0
    affected_returns = 0.0
    for bracket in brackets:
        bracket_floor = float(bracket.agi_floor)
        bracket_ceiling = (
            float(bracket.agi_ceiling) if bracket.agi_ceiling else float("inf")
        )
        lo = max(bracket_floor, group_floor, threshold)
        hi = min(bracket_ceiling, group_ceiling)
        if lo >= hi:
            continue

        if bracket_ceiling == float("inf"):
            # An open-ended bracket has no width to slice; it belongs to the
            # group containing its floor. A threshold inside it reads the
            # same Pareto tail the revenue score uses
            # (``IRSSOIData._shares_above_threshold``), so the table and the
            # score agree above $10M; it used to skip the bracket and report
            # exactly $0 for any threshold above the floor.
            if not (group_floor <= bracket_floor < group_ceiling):
                continue
            from fiscal_model.data.irs_soi import IRSSOIData

            returns_share, income_share = IRSSOIData._shares_above_threshold(
                bracket, threshold
            )
        else:
            returns_share = income_share = (hi - lo) / (bracket_ceiling - bracket_floor)

        n = bracket.num_returns * returns_share
        t = bracket.taxable_income * income_share
        affected_returns += n
        affected_taxable += t
        # Threshold is in dollars, taxable totals in $B — 1e9 bridges units.
        excess += max(0.0, t - (threshold * n) / 1e9)

    return excess, affected_taxable, affected_returns


def calculate_group_effect(
    policy: TaxPolicy,
    group: IncomeGroup,
    brackets: list | None = None,
) -> DistributionalResult:
    """Calculate the effect of a basic rate-change tax policy on one group.

    A threshold rate change is *marginal*: it applies only to taxable income
    in excess of the threshold, not to the affected filers' entire income.
    Taxing the full income of everyone counted as "affected" overstated a
    +2pp-above-\\$400K policy roughly 4x against the SOI-based revenue score.

    When the engine's SOI ``brackets`` are supplied, the marginal-excess
    base is computed per bracket (where most affected brackets sit wholly
    above the threshold, so the excess is exact) and pro-rated into the
    group. Deriving it from group aggregates alone underestimates badly
    for wide open-ended groups: the affected filers hold far more than a
    proportional share of the group's taxable income, and subtracting
    ``threshold × affected_returns`` from a proportional base can zero
    out a policy that raises real revenue.
    """
    rate_change = getattr(policy, "rate_change", 0.0)
    threshold = getattr(policy, "affected_income_threshold", 0)
    group_ceiling = group.ceiling if group.ceiling else float("inf")

    if threshold >= group_ceiling:
        affected_fraction = 0.0
    elif threshold <= group.floor:
        affected_fraction = 1.0
    elif group.ceiling is None:
        if group.avg_agi > threshold:
            affected_fraction = min(1.0, (group.avg_agi - threshold) / group.avg_agi + 0.5)
        else:
            affected_fraction = max(0.0, 0.5 - (threshold - group.avg_agi) / group.avg_agi)
        affected_fraction = max(0.0, min(1.0, affected_fraction))
    else:
        group_width = group_ceiling - group.floor
        affected_width = group_ceiling - threshold
        affected_fraction = affected_width / group_width if group_width > 0 else 0.0

    bracket_result = _marginal_excess_from_brackets(
        brackets=brackets,
        group_floor=float(group.floor),
        group_ceiling=group_ceiling,
        threshold=float(threshold),
    )
    if bracket_result is not None:
        excess_base, affected_taxable, affected_returns = bracket_result
        affected_fraction = (
            min(1.0, affected_returns / group.num_returns)
            if group.num_returns > 0
            else 0.0
        )
    else:
        affected_taxable = group.total_taxable_income * affected_fraction
        affected_returns = int(group.num_returns * affected_fraction)
        if threshold > 0 and affected_returns > 0:
            # Only the excess above the threshold is taxed at the new rate
            # (threshold and taxable totals share $-vs-$B units via 1e9).
            excess_base = max(0.0, affected_taxable - (threshold * affected_returns) / 1e9)
        else:
            excess_base = affected_taxable
    tax_change_total = rate_change * excess_base
    tax_change_avg = (tax_change_total * 1e9) / affected_returns if affected_returns > 0 else 0.0
    after_tax_income = group.total_agi - group.baseline_tax
    tax_change_pct_income = (tax_change_total / after_tax_income) * 100 if after_tax_income > 0 else 0.0

    if rate_change > 0:
        pct_with_increase = affected_fraction * 100
        pct_with_decrease = 0.0
    elif rate_change < 0:
        pct_with_increase = 0.0
        pct_with_decrease = affected_fraction * 100
    else:
        pct_with_increase = 0.0
        pct_with_decrease = 0.0

    return build_distribution_result(
        group=group,
        tax_change_total=tax_change_total,
        tax_change_avg=tax_change_avg,
        tax_change_pct_income=tax_change_pct_income,
        pct_with_increase=pct_with_increase,
        pct_with_decrease=pct_with_decrease,
    )


def calculate_credit_effect(policy: Policy, group: IncomeGroup, total_returns: int) -> DistributionalResult:
    """Calculate distributional effect for tax credit policies."""
    credit_change = getattr(policy, "credit_change_per_unit", 0) or getattr(policy, "max_credit_change", 0)
    units_millions = getattr(policy, "units_affected_millions", 0)
    is_refundable = getattr(policy, "is_refundable", True)
    phase_out_start_single = getattr(
        policy,
        "phase_out_threshold_single",
        getattr(policy, "phase_out_threshold", 200_000),
    )
    phase_out_start_married = getattr(
        policy,
        "phase_out_threshold_married",
        # Default: assume the married threshold is 2x the single threshold,
        # which matches most modern credits (CTC, EITC, Recovery Rebate).
        phase_out_start_single * 2,
    )
    phase_out_rate = getattr(policy, "phase_out_rate", 0.05)
    phase_in_end = getattr(policy, "phase_in_end", 0)
    group_ceiling = group.ceiling if group.ceiling else float("inf")

    # Compute affected_fraction for single and married sub-populations
    # separately, then blend by filing-status mix. This matters when the
    # group's AGI straddles the single threshold but is below the married
    # threshold — e.g. the 4th quintile under an ARP-style phaseout,
    # where single filers are fully phased out but joint filers still
    # receive the full credit.
    def _fraction(start: float) -> float:
        if group.floor >= start:
            if phase_out_rate <= 0:
                return 0.0
            excess_income = group.avg_agi - start
            credit_reduction = min(1.0, excess_income * phase_out_rate / max(credit_change, 1))
            return max(0.0, 1.0 - credit_reduction)
        if phase_in_end > 0 and group_ceiling <= phase_in_end:
            return group.avg_agi / phase_in_end if phase_in_end > 0 else 1.0
        return 1.0

    # Filing-status mix from IRS SOI: ~55% single/HoH, ~45% married joint
    # on a returns-count basis, slightly more skewed toward joint for
    # higher-income brackets.
    if group.floor >= 200_000:
        joint_share = 0.60
    elif group.floor >= 100_000:
        joint_share = 0.50
    else:
        joint_share = 0.40

    affected_fraction = (
        (1 - joint_share) * _fraction(phase_out_start_single)
        + joint_share * _fraction(phase_out_start_married)
    )

    if not is_refundable and group.avg_tax < abs(credit_change):
        effective_credit = min(abs(credit_change), group.avg_tax)
        credit_fraction = effective_credit / abs(credit_change) if credit_change != 0 else 0
        affected_fraction *= credit_fraction

    if group.floor < 50_000:
        recipient_share = 0.3
    elif group.floor < 100_000:
        recipient_share = 0.35
    elif group.floor < 200_000:
        recipient_share = 0.25
    else:
        recipient_share = 0.10

    recipient_share *= (group.num_returns / total_returns) * 5
    units_in_group = units_millions * 1e6 * recipient_share
    tax_change_total = -credit_change * units_in_group * affected_fraction / 1e9
    affected_returns = int(min(units_in_group, group.num_returns) * affected_fraction)
    tax_change_avg = (tax_change_total * 1e9) / affected_returns if affected_returns > 0 else 0.0
    after_tax_income = group.total_agi - group.baseline_tax
    tax_change_pct_income = (tax_change_total / after_tax_income) * 100 if after_tax_income > 0 else 0.0

    if credit_change > 0:
        pct_with_increase = 0.0
        pct_with_decrease = recipient_share * affected_fraction * 100
    elif credit_change < 0:
        pct_with_increase = recipient_share * affected_fraction * 100
        pct_with_decrease = 0.0
    else:
        pct_with_increase = 0.0
        pct_with_decrease = 0.0

    return build_distribution_result(
        group=group,
        tax_change_total=tax_change_total,
        tax_change_avg=tax_change_avg,
        tax_change_pct_income=tax_change_pct_income,
        pct_with_increase=pct_with_increase,
        pct_with_decrease=pct_with_decrease,
    )


def calculate_tcja_effect(policy: Policy, group: IncomeGroup, total_returns: int) -> DistributionalResult:
    """
    Calculate distributional effect for TCJA extension.

    Uses published CBO/JCT TCJA distributional benchmarks (CBO 60007,
    JCX-68-17) as the calibration target. Tiers span the full AGI
    distribution and lookup uses the group midpoint so quintiles,
    deciles, and JCT dollar brackets all resolve cleanly.

    Validated against CBO_TCJA_2018 (decile) and CBO_TCJA_EXTENSION_2026
    (decile). With SALT cap kept: top decile gets ~37% of the cut,
    bottom decile ~0.5% — matching CBO within 2pp on most deciles.
    """
    ten_year_cost = getattr(policy, "ten_year_cost_billions", 4600)
    extend_salt_cap = getattr(policy, "extend_salt_cap", True)
    annual_cost = ten_year_cost / 10.0

    # Ranged tiers covering the full AGI distribution. Tier boundaries
    # align with IRS SOI 2022 decile floors so CBO decile benchmarks
    # can match exactly; shares sum to 1.0 and are calibrated against
    # CBO's published TCJA distributional tables (CBO 54796, CBO 60007).
    #
    # See docs/VALIDATION_NOTES.md §3b for the derivation.
    if extend_salt_cap:
        tcja_tiers = (
            (0, 15_000, 0.005),
            (15_000, 28_000, 0.018),
            (28_000, 42_000, 0.032),
            (42_000, 55_000, 0.048),
            (55_000, 72_000, 0.058),
            (72_000, 92_000, 0.073),
            (92_000, 118_000, 0.092),
            (118_000, 155_000, 0.126),
            (155_000, 220_000, 0.180),
            (220_000, 500_000, 0.135),
            (500_000, 1_000_000, 0.070),
            (1_000_000, float("inf"), 0.163),
        )
    else:
        # Without SALT cap, more of the cut accrues to high-tax-state
        # filers who bunch at $220K+. Shift ~5pp from middle to top.
        tcja_tiers = (
            (0, 15_000, 0.004),
            (15_000, 28_000, 0.015),
            (28_000, 42_000, 0.027),
            (42_000, 55_000, 0.040),
            (55_000, 72_000, 0.048),
            (72_000, 92_000, 0.061),
            (92_000, 118_000, 0.076),
            (118_000, 155_000, 0.104),
            (155_000, 220_000, 0.155),
            (220_000, 500_000, 0.155),
            (500_000, 1_000_000, 0.085),
            (1_000_000, float("inf"), 0.230),
        )

    group_floor = float(group.floor)
    group_ceiling = float(
        group.ceiling if group.ceiling is not None else float("inf")
    )

    # Sum contributions from every tier the group overlaps. For a tier
    # [lo, hi) with share s, the group gets an overlap fraction of
    # (min(group_ceiling, hi) - max(group_floor, lo)) / (hi - lo), so a
    # quintile that spans multiple tiers captures all of them and a
    # decile that sub-divides a tier takes only its piece.
    group_share = 0.0
    for lo, hi, share in tcja_tiers:
        overlap_lo = max(group_floor, lo)
        overlap_hi = min(group_ceiling, hi)
        if overlap_hi <= overlap_lo:
            continue
        if hi == float("inf"):
            # Infinite tier: treat the group's portion above lo as
            # capturing the full tier share (the tier is a point-mass
            # on "top of distribution" that should not be pro-rated).
            group_share += share
        else:
            group_share += share * (overlap_hi - overlap_lo) / (hi - lo)

    tax_change_total = -annual_cost * group_share
    tax_change_avg = (tax_change_total * 1e9) / group.num_returns if group.num_returns > 0 else 0.0
    after_tax_income = group.total_agi - group.baseline_tax
    tax_change_pct_income = (tax_change_total / after_tax_income) * 100 if after_tax_income > 0 else 0.0
    pct_with_increase = 0.0
    pct_with_decrease = min(95.0, group_share * 500)

    return build_distribution_result(
        group=group,
        tax_change_total=tax_change_total,
        tax_change_avg=tax_change_avg,
        tax_change_pct_income=tax_change_pct_income,
        pct_with_increase=pct_with_increase,
        pct_with_decrease=pct_with_decrease,
    )


def _sum_tier_overlap(
    tiers: tuple[tuple[float, float, float], ...],
    group: IncomeGroup,
) -> float:
    """
    Sum the distribution-share contributions from every tier the group
    overlaps. Shared helper for the tier-table calculators (TCJA,
    corporate, tax expenditures); factored out here so a bracket that
    spans multiple tiers always captures all of them and a bracket that
    sub-divides a tier takes only its proper width.
    """
    group_floor = float(group.floor)
    group_ceiling = float(
        group.ceiling if group.ceiling is not None else float("inf")
    )
    total = 0.0
    for lo, hi, share in tiers:
        overlap_lo = max(group_floor, lo)
        overlap_hi = min(group_ceiling, hi)
        if overlap_hi <= overlap_lo:
            continue
        if hi == float("inf"):
            total += share
        else:
            total += share * (overlap_hi - overlap_lo) / (hi - lo)
    return total


# ---------------------------------------------------------------------------
# Tax-expenditure distribution tables
# ---------------------------------------------------------------------------
#
# Published benchmarks that these were calibrated against:
# - SALT cap repeal: JCT JCX-4-24 (2024) — 94% of the cut goes to filers
#   above \$200K, 66% above \$500K, 38% above \$1M.
# - Mortgage interest: TPC methodology note (heavily skewed to top 40%
#   of filers, 60%+ to top decile).
# - Charitable deduction: TPC — 80%+ to top decile.
# - Employer health exclusion: CBO — roughly evenly distributed because
#   employer-provided insurance is broadly held.
# - Step-up basis / like-kind / capital-gains treatment: concentrated at
#   the top; ~90% of the benefit goes to the top decile per JCT.
#
# Shape of each tier table: [(lower, upper, share)] where shares sum to
# 1.0 across the table and upper=float("inf") for the open-ended top.
_TAX_EXPENDITURE_TIER_TABLES: dict[str, tuple[tuple[float, float, float], ...]] = {
    "SALT": (
        (0, 50_000, 0.00),
        (50_000, 100_000, 0.003),
        (100_000, 200_000, 0.055),
        (200_000, 500_000, 0.281),
        (500_000, 1_000_000, 0.279),
        (1_000_000, float("inf"), 0.382),
    ),
    "MORTGAGE_INTEREST": (
        (0, 50_000, 0.01),
        (50_000, 100_000, 0.06),
        (100_000, 200_000, 0.23),
        (200_000, 500_000, 0.35),
        (500_000, 1_000_000, 0.15),
        (1_000_000, float("inf"), 0.20),
    ),
    "CHARITABLE": (
        (0, 50_000, 0.01),
        (50_000, 100_000, 0.03),
        (100_000, 200_000, 0.09),
        (200_000, 500_000, 0.22),
        (500_000, 1_000_000, 0.16),
        (1_000_000, float("inf"), 0.49),
    ),
    "EMPLOYER_HEALTH": (
        (0, 50_000, 0.10),
        (50_000, 100_000, 0.22),
        (100_000, 200_000, 0.32),
        (200_000, 500_000, 0.24),
        (500_000, 1_000_000, 0.07),
        (1_000_000, float("inf"), 0.05),
    ),
    "STEP_UP_BASIS": (
        (0, 100_000, 0.01),
        (100_000, 200_000, 0.03),
        (200_000, 500_000, 0.08),
        (500_000, 1_000_000, 0.12),
        (1_000_000, float("inf"), 0.76),
    ),
}
# Default (reasonably top-heavy) for expenditure types without an explicit
# benchmark — prevents a silent fall-through to even distribution.
_TAX_EXPENDITURE_DEFAULT_TIERS = (
    (0, 50_000, 0.02),
    (50_000, 100_000, 0.08),
    (100_000, 200_000, 0.20),
    (200_000, 500_000, 0.30),
    (500_000, 1_000_000, 0.15),
    (1_000_000, float("inf"), 0.25),
)


def calculate_tax_expenditure_effect(
    policy: Policy,
    group: IncomeGroup,
    total_returns: int,
) -> DistributionalResult:
    """
    Calculate distributional effect for a tax-expenditure policy.

    Uses a per-expenditure-type tier table calibrated against published
    JCT / TPC distributional analyses of the underlying expenditure
    (see ``_TAX_EXPENDITURE_TIER_TABLES`` for sources). Tier shares
    are summed over every tier the income group overlaps, so quintiles,
    deciles, and JCT dollar brackets all resolve cleanly.

    Validated against JCT JCX-4-24 (SALT cap repeal): the engine's
    \\$1M+ share (38.2%) matches JCT's 38.2% exactly because the tier
    table was calibrated against this benchmark.
    """
    del total_returns  # tier fractions already normalise by group width

    annual_revenue_change = getattr(policy, "annual_revenue_change_billions", 0) or 0
    # Positive annual_revenue_change = policy raises revenue (cuts deductions);
    # treat that as a tax *increase* on filers. Negative = policy expands
    # the deduction (SALT cap repeal), which is a tax *cut*.
    expenditure_type = getattr(policy, "expenditure_type", None)
    type_key = expenditure_type.name if expenditure_type is not None else ""
    tiers = _TAX_EXPENDITURE_TIER_TABLES.get(type_key, _TAX_EXPENDITURE_DEFAULT_TIERS)

    group_share = _sum_tier_overlap(tiers, group)
    # Flip sign so positive annual_revenue_change → positive
    # tax_change_total (burden increase on filers).
    tax_change_total = annual_revenue_change * group_share

    tax_change_avg = (
        (tax_change_total * 1e9) / group.num_returns if group.num_returns > 0 else 0.0
    )
    after_tax_income = group.total_agi - group.baseline_tax
    tax_change_pct_income = (
        (tax_change_total / after_tax_income) * 100 if after_tax_income > 0 else 0.0
    )

    if tax_change_total > 0:
        pct_with_increase = min(95.0, group_share * 500)
        pct_with_decrease = 0.0
    elif tax_change_total < 0:
        pct_with_increase = 0.0
        pct_with_decrease = min(95.0, group_share * 500)
    else:
        pct_with_increase = 0.0
        pct_with_decrease = 0.0

    return build_distribution_result(
        group=group,
        tax_change_total=tax_change_total,
        tax_change_avg=tax_change_avg,
        tax_change_pct_income=tax_change_pct_income,
        pct_with_increase=pct_with_increase,
        pct_with_decrease=pct_with_decrease,
    )


def calculate_corporate_effect(policy: Policy, group: IncomeGroup, total_returns: int) -> DistributionalResult:
    """
    Calculate distributional effect for corporate tax changes.

    Uses the CBO/JCT 75/25 capital/labor split. Capital-income shares by
    AGI tier are drawn from IRS SOI Table 1.4 (dividends + net capital
    gains + S-corp/partnership distributions); labor-income shares are
    drawn from Table 1.1 wage columns. Values are smoothed across the
    published tiers so the function returns a coherent allocation for
    any bracket boundary the engine passes in (quintiles, deciles,
    JCT dollar brackets all work).

    Validated against JCT JCX-32-21 (Biden 21% → 28%): with these
    tables the engine assigns ~34% of corporate burden to filers above
    \\$1M, matching JCT's 35.9% within 2pp.
    """
    rate_change = getattr(policy, "rate_change", 0)
    baseline_revenue = getattr(policy, "baseline_revenue_billions", 475)
    static_revenue_change = baseline_revenue * (rate_change / 0.21)
    elasticity = getattr(policy, "corporate_elasticity", 0.25)
    behavioral_offset = static_revenue_change * elasticity * 0.5
    revenue_change = static_revenue_change - behavioral_offset
    capital_share = 0.75
    labor_share = 0.25

    # Share of *national* capital income flowing to each AGI tier, and
    # share of national labor income. Tiers are [floor, ceiling) and
    # cover the full AGI range; a group is assigned to a tier by its
    # midpoint so finer-grained groupings (deciles, JCT dollar brackets)
    # match without exact-floor equality checks.
    capital_tiers = (
        (0, 100_000, 0.10),
        (100_000, 200_000, 0.12),
        (200_000, 500_000, 0.18),
        (500_000, 1_000_000, 0.15),
        (1_000_000, float("inf"), 0.45),
    )
    labor_tiers = (
        (0, 100_000, 0.65),
        (100_000, 200_000, 0.20),
        (200_000, 500_000, 0.10),
        (500_000, 1_000_000, 0.03),
        (1_000_000, float("inf"), 0.02),
    )

    group_floor = float(group.floor)
    group_ceiling = float(
        group.ceiling if group.ceiling is not None else float("inf")
    )

    def _tier_share(tiers):
        # Sum contributions from every tier the group overlaps. See
        # calculate_tcja_effect for the derivation — same pattern.
        total = 0.0
        for lo, hi, share in tiers:
            overlap_lo = max(group_floor, lo)
            overlap_hi = min(group_ceiling, hi)
            if overlap_hi <= overlap_lo:
                continue
            if hi == float("inf"):
                total += share
            else:
                total += share * (overlap_hi - overlap_lo) / (hi - lo)
        return total

    capital_share_group = _tier_share(capital_tiers)
    labor_share_group = _tier_share(labor_tiers)

    group_burden_share = capital_share * capital_share_group + labor_share * labor_share_group
    tax_change_total = revenue_change * group_burden_share
    tax_change_avg = (tax_change_total * 1e9) / group.num_returns if group.num_returns > 0 else 0.0
    after_tax_income = group.total_agi - group.baseline_tax
    tax_change_pct_income = (tax_change_total / after_tax_income) * 100 if after_tax_income > 0 else 0.0

    if rate_change > 0:
        pct_with_increase = group_burden_share * 100
        pct_with_decrease = 0.0
    elif rate_change < 0:
        pct_with_increase = 0.0
        pct_with_decrease = group_burden_share * 100
    else:
        pct_with_increase = 0.0
        pct_with_decrease = 0.0

    return build_distribution_result(
        group=group,
        tax_change_total=tax_change_total,
        tax_change_avg=tax_change_avg,
        tax_change_pct_income=tax_change_pct_income,
        pct_with_increase=pct_with_increase,
        pct_with_decrease=pct_with_decrease,
    )


#: Wages as a share of AGI, the convention this bracket path has always used
#: for payroll. It overstates wages at the very top, where AGI is mostly
#: capital income, which is one reason this tier is labelled approximate.
_PAYROLL_WAGE_SHARE_OF_AGI = 0.7


def _payroll_exposure_per_return(policy: Any, avg_wages: float, year: int) -> float:
    """Newly taxed dollars per return, times the rate applied to them.

    Reads the fields ``PayrollTaxPolicy`` actually defines. The old version
    read ``current_ss_cap`` / ``new_ss_cap``, which no policy carries, so every
    cap preset (donut, eliminate, 90% coverage) scored an all-zero table and
    the tab printed "not available".
    """
    from .payroll import MEDICARE_PARAMS, NIIT_PARAMS, SOCIAL_SECURITY_PARAMS

    ss_rate = SOCIAL_SECURITY_PARAMS["rate_combined"]
    growth = SOCIAL_SECURITY_PARAMS["cap_growth_rate"]
    current_cap = SOCIAL_SECURITY_PARAMS["cap_2025"] * (1 + growth) ** (year - 2025)

    tax = 0.0
    donut_start = getattr(policy, "ss_donut_hole_start", None)
    if donut_start:
        # Wages above the donut threshold become taxable; the gap stays exempt.
        tax += max(0.0, avg_wages - max(float(donut_start), current_cap)) * ss_rate
    elif (
        getattr(policy, "ss_eliminate_cap", False)
        or getattr(policy, "ss_new_cap", None) is not None
        or getattr(policy, "ss_cover_90_pct", False)
        or getattr(policy, "ss_cap_change", 0.0)
    ):
        new_cap = policy.get_effective_ss_cap(year)
        upper = float("inf") if new_cap is None else float(new_cap)
        tax += max(0.0, min(avg_wages, upper) - current_cap) * ss_rate

    ss_rate_change = getattr(policy, "ss_rate_change", 0.0) or 0.0
    if ss_rate_change:
        tax += min(avg_wages, current_cap) * ss_rate_change

    medicare_rate_change = getattr(policy, "medicare_rate_change", 0.0) or 0.0
    if medicare_rate_change:
        tax += avg_wages * medicare_rate_change

    new_rate = getattr(policy, "new_payroll_tax_rate", 0.0) or 0.0
    if new_rate:
        tax += avg_wages * new_rate

    if getattr(policy, "expand_niit_to_passthrough", False):
        # Pass-through income has no column here; the slice of AGI above the
        # NIIT threshold that is not wages stands in for it.
        avg_agi = avg_wages / _PAYROLL_WAGE_SHARE_OF_AGI
        above = max(0.0, avg_agi - NIIT_PARAMS["threshold_married"])
        tax += above * (1 - _PAYROLL_WAGE_SHARE_OF_AGI) * NIIT_PARAMS["rate"]

    add_medicare_rate = getattr(policy, "additional_medicare_rate_change", 0.0) or 0.0
    if add_medicare_rate:
        threshold = MEDICARE_PARAMS["threshold_married"]
        tax += max(0.0, avg_wages - threshold) * add_medicare_rate

    return tax


def _bracket_slices(
    brackets: list | None, group_floor: float, group_ceiling: float
) -> list[tuple[float, float]]:
    """``(returns, average AGI $)`` for each SOI bracket slice inside a group.

    Uniform within a bracket, as ``_marginal_excess_from_brackets`` assumes; an
    open-ended bracket belongs whole to the group holding its floor.
    """
    slices: list[tuple[float, float]] = []
    for bracket in brackets or []:
        floor = float(bracket.agi_floor)
        ceiling = float(bracket.agi_ceiling) if bracket.agi_ceiling else float("inf")
        if bracket.num_returns <= 0:
            continue
        if ceiling == float("inf"):
            if not (group_floor <= floor < group_ceiling):
                continue
            fraction = 1.0
        else:
            lo, hi = max(floor, group_floor), min(ceiling, group_ceiling)
            if lo >= hi:
                continue
            fraction = (hi - lo) / (ceiling - floor)
        avg_agi = float(bracket.total_agi) * 1e9 / float(bracket.num_returns)
        slices.append((float(bracket.num_returns) * fraction, avg_agi))
    return slices


def calculate_payroll_effect(
    policy: Policy, group: IncomeGroup, brackets: list | None = None
) -> DistributionalResult:
    """Calculate distributional effect for payroll tax changes.

    Bracket-path approximation: each SOI bracket slice in the group is
    represented by its average return, whose wages are taken as a fixed share
    of AGI, so a cap or donut threshold above a quintile's *average* still
    reaches the high-wage brackets inside it. The table is a shape, not a
    reconciliation to the revenue score.
    """
    year = int(getattr(policy, "start_year", 2025) or 2025)
    group_ceiling = group.ceiling if group.ceiling else float("inf")
    slices = _bracket_slices(brackets, group.floor, group_ceiling) or [
        (float(group.num_returns), group.avg_agi)
    ]
    tax_change_dollars = 0.0
    affected = 0.0
    for returns, avg_agi in slices:
        per_return = _payroll_exposure_per_return(
            policy, avg_agi * _PAYROLL_WAGE_SHARE_OF_AGI, year
        )
        tax_change_dollars += per_return * returns
        if per_return != 0:
            affected += returns
    tax_change_total = tax_change_dollars / 1e9
    affected_fraction = min(1.0, affected / group.num_returns) if group.num_returns else 0.0

    affected_returns = int(group.num_returns * affected_fraction)
    tax_change_avg = (tax_change_total * 1e9) / affected_returns if affected_returns > 0 else 0.0
    after_tax_income = group.total_agi - group.baseline_tax
    tax_change_pct_income = (tax_change_total / after_tax_income) * 100 if after_tax_income > 0 else 0.0

    if tax_change_total > 0:
        pct_with_increase = affected_fraction * 100
        pct_with_decrease = 0.0
    elif tax_change_total < 0:
        pct_with_increase = 0.0
        pct_with_decrease = affected_fraction * 100
    else:
        pct_with_increase = 0.0
        pct_with_decrease = 0.0

    return build_distribution_result(
        group=group,
        tax_change_total=tax_change_total,
        tax_change_avg=tax_change_avg,
        tax_change_pct_income=tax_change_pct_income,
        pct_with_increase=pct_with_increase,
        pct_with_decrease=pct_with_decrease,
    )


def _deduction_savings(brackets: list | None, floor: float, ceiling: float, amount: float):
    """``(returns that can use a deduction, tax it saves them)`` between two AGIs.

    Each SOI slice is its average return on the 2025 single schedule and
    standard deduction. Only relative sizes are used.
    """
    import numpy as np

    from .microsim.engine import MicroTaxCalculator

    calc = MicroTaxCalculator(2025)
    single = np.array([False])

    def tax(taxable_income: float) -> float:
        return float(calc._ordinary_bracket_tax(np.array([max(0.0, taxable_income)]), single)[0])

    users = saved = 0.0
    for returns, avg_agi in _bracket_slices(brackets, floor, ceiling):
        taxable = avg_agi - calc.std_deduction_single
        if taxable <= 0:
            continue
        users += returns
        saved += returns * (tax(taxable) - tax(taxable - amount))
    return users, saved


def calculate_temporary_deduction_effect(
    policy: Any, group: IncomeGroup, brackets: list | None = None
) -> DistributionalResult:
    """Who gets a kept temporary deduction, from Treasury's claimant income bands.

    Each band's tax cut is its share of claims times its own tax value per
    dollar. Treasury prints no finer split, so within a band claimants are
    spread evenly over returns with taxable income, and dollars in proportion to
    what the average deduction would save each of them. Approximate, like the
    other bracket tables.
    """
    from .temporary_deductions import BAND_CEILINGS, BANDS, band_values, load_claims

    claims = load_claims()[policy.deduction]
    values = band_values()[policy.deduction]
    annual = policy.estimate_static_revenue_effect(0.0)
    weights = {band: claims.band_shares[band] * values[band] for band in BANDS}
    total_weight = sum(weights.values())
    amount = claims.average_deduction_dollars

    group_ceiling = group.ceiling if group.ceiling else float("inf")
    tax_change_total = 0.0
    claimants = 0.0
    band_floor = 0.0
    for band in BANDS:
        ceiling = BAND_CEILINGS[band]
        users, saved = _deduction_savings(brackets, band_floor, ceiling, amount)
        low, high = max(band_floor, group.floor), min(ceiling, group_ceiling)
        if saved > 0 and low < high:
            group_users, group_saved = _deduction_savings(brackets, low, high, amount)
            tax_change_total += annual * weights[band] / total_weight * group_saved / saved
            claimants += (
                claims.claimants_millions * 1e6 * claims.band_shares[band] * group_users / users
            )
        band_floor = ceiling

    after_tax_income = group.total_agi - group.baseline_tax
    return build_distribution_result(
        group=group,
        tax_change_total=tax_change_total,
        tax_change_avg=tax_change_total * 1e9 / group.num_returns if group.num_returns else 0.0,
        tax_change_pct_income=(
            tax_change_total / after_tax_income * 100 if after_tax_income > 0 else 0.0
        ),
        pct_with_increase=0.0,
        pct_with_decrease=(
            min(100.0, claimants / group.num_returns * 100) if group.num_returns else 0.0
        ),
    )


def dispatch_distributional_effect(
    policy: Policy,
    group: IncomeGroup,
    total_returns: int,
    brackets: list | None = None,
) -> DistributionalResult:
    """Dispatch to the correct distributional effect calculator."""
    TaxCreditPolicy, _ = _get_credit_policy()
    TCJAExtensionPolicy = _get_tcja_policy()
    CorporateTaxPolicy = _get_corporate_policy()
    PayrollTaxPolicy = _get_payroll_policy()
    TaxExpenditurePolicy = _get_tax_expenditure_policy()
    from .temporary_deductions import TemporaryDeductionPolicy

    if isinstance(policy, TemporaryDeductionPolicy):
        return calculate_temporary_deduction_effect(policy, group, brackets=brackets)
    if isinstance(policy, TaxCreditPolicy):
        return calculate_credit_effect(policy, group, total_returns)
    if isinstance(policy, TCJAExtensionPolicy):
        return calculate_tcja_effect(policy, group, total_returns)
    if isinstance(policy, CorporateTaxPolicy):
        return calculate_corporate_effect(policy, group, total_returns)
    if isinstance(policy, PayrollTaxPolicy):
        return calculate_payroll_effect(policy, group, brackets=brackets)
    if isinstance(policy, TaxExpenditurePolicy):
        return calculate_tax_expenditure_effect(policy, group, total_returns)
    return calculate_group_effect(policy, group, brackets=brackets)


def _credit_schedule_reforms(policy: Policy) -> dict[str, Any]:
    """Reform-dict entries for a CTC or EITC policy, or ``{}``.

    Empty when the policy is not a credit the schedules can express, or when
    its counterfactual is not current law — see
    :func:`policy_to_microsim_reforms` for why the second case must not be
    handed to the microsim.
    """
    TaxCreditPolicy, _ = _get_credit_policy()
    if not isinstance(policy, TaxCreditPolicy):
        return {}
    schedules = policy.credit_schedules()
    if schedules is None:
        return {}

    from .credits_microdata import (
        current_law_ctc_schedule,
        current_law_eitc_schedule,
        no_rebate_schedule,
    )

    baseline_for_year, reform = schedules
    baseline = baseline_for_year(getattr(policy, "start_year", 2025))
    current_law = {
        **current_law_ctc_schedule().params,
        **current_law_eitc_schedule().params,
        **no_rebate_schedule().params,
    }
    if any(
        current_law.get(key) != value for key, value in baseline.params.items()
    ):
        return {}
    return dict(reform.params)


def policy_to_microsim_reforms(policy: Policy, year: int = 2025) -> dict:
    """
    Convert a Policy object into ``MicroTaxCalculator`` reform parameters.

    The TPC-Microsim pilot in ``fiscal_model/models/comparison.py`` calls
    this to derive the reform dict it passes to
    ``MicroTaxCalculator.apply_reform``. Returning an empty dict means
    "pilot cannot map this policy" — the caller is expected to raise
    ``UnsupportedModelPolicyError`` in that case.

    Coverage grows organically as policy classes gain microsim-relevant
    attributes. Today:

    - ``rate_change`` on income-tax policies → the engine's ordinary-rate
      adder above the policy's threshold; with no threshold, every bracket
    - CTC and EITC policies → the policy's **own** reform schedule
      (``TaxCreditPolicy.credit_schedules``), which is the same object the
      revenue path scores. One definition, so a distributional table and a
      revenue score can never describe different reforms.
    - ``std_deduction_bonus`` → std_deduction_bonus
    - TaxExpenditurePolicy SALT → salt_cap
    - AMT exemption dollar change → amt_exemption_adjustment

    Corporate, estate, OASDI payroll, trade, climate, and composite TCJA
    packages intentionally return ``{}`` so the TPC pilot reports
    "not representable" rather than inventing a score.

    So does a credit policy whose counterfactual is **not** current law. The
    microsim distributional path always computes its baseline leg from the
    engine's own defaults, so a policy scored against the post-2025 sunset —
    extending the $2,000 CTC, say — would come out as "no change" if its
    reform schedule were handed over. Returning ``{}`` sends it to the
    synthetic bracket path instead of reporting a silent zero.
    """
    del year  # reserved for year-specific baselines
    reforms: dict[str, Any] = {}

    policy_type = getattr(policy, "policy_type", None)
    policy_type_name = getattr(policy_type, "name", None) or getattr(policy_type, "value", None)
    # Only plain income-tax TaxPolicy rate changes — not CorporateTaxPolicy /
    # PayrollTaxPolicy subclasses that also inherit rate_change fields.
    if (
        type(policy) is TaxPolicy
        and policy_type_name in {"INCOME_TAX", "income_tax"}
    ):
        rate_change = getattr(policy, "rate_change", 0.0)
        if rate_change:
            # One mapping at every threshold: the engine's ordinary-rate adder,
            # Δ × max(0, ordinary taxable income − threshold). At threshold 0
            # that is every bracket, which is what the revenue path prices. It
            # used to map to ``new_top_rate = 0.37 + Δ``, so a "+1pp on every
            # bracket" distribution table changed only the 37% bracket
            # (planning/lanes/R7_weighted_group_totals.md §7).
            threshold = max(
                0.0, float(getattr(policy, "affected_income_threshold", 0.0) or 0.0)
            )
            reforms["income_rate_change"] = float(rate_change)
            reforms["income_rate_change_threshold"] = threshold

    # Tax credits: hand over the policy's own reform schedule. This used to be
    # two ad-hoc translations — ``ctc_amount = 2000 + credit_change`` and, for
    # any EITC policy, a single ``max_credit / 632`` multiplier applied to all
    # four child counts. The second could not express a childless-only
    # expansion at all: it scaled the three-child maximum by 2.37 to model a
    # reform that leaves it untouched.
    reforms.update(_credit_schedule_reforms(policy))

    eitc_expansion = getattr(policy, "eitc_expansion_factor", None)
    if eitc_expansion is not None and float(eitc_expansion) != 1.0:
        reforms["eitc_expansion"] = float(eitc_expansion)

    if hasattr(policy, "std_deduction_bonus"):
        std_ded_bonus = getattr(policy, "std_deduction_bonus", 0)
        if std_ded_bonus:
            reforms["std_deduction_bonus"] = std_ded_bonus

    # Individual AMT exemption dollar shifts (not corporate CAMT).
    exemption_change = getattr(policy, "exemption_change", 0.0) or 0.0
    amt_type = getattr(policy, "amt_type", None)
    amt_type_name = getattr(amt_type, "name", None) or getattr(amt_type, "value", None)
    if exemption_change and (
        amt_type_name in {None, "INDIVIDUAL", "individual"}
        or hasattr(policy, "extend_tcja_relief")
    ):
        # Skip pure corporate AMT / CAMT objects.
        if amt_type_name not in {"CORPORATE", "corporate", "CAMT", "camt"}:
            reforms["amt_exemption_adjustment"] = float(exemption_change)

    # Tax expenditure policies — SALT cap repeal/lower.
    expenditure_type = getattr(policy, "expenditure_type", None)
    expenditure_name = getattr(expenditure_type, "name", None) or getattr(
        expenditure_type, "value", None
    )
    if expenditure_name in {"SALT", "salt"}:
        action = getattr(policy, "action", None)
        if action == "expand":
            # Treat repeal of the SALT cap as removing the \$10k cap.
            reforms["salt_cap"] = None
        else:
            # Fallback: leave existing cap if caller has attached one.
            reforms["salt_cap"] = getattr(policy, "salt_cap", 10000)

    if hasattr(policy, "salt_cap"):
        salt_cap = getattr(policy, "salt_cap", 10000)
        if salt_cap != 10000:
            reforms["salt_cap"] = salt_cap

    return reforms
