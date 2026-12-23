"""
Policy-specific effect calculators for distributional analysis.
"""

from typing import Any

from .distribution_core import DistributionalResult, IncomeGroup
from .policies import Policy, TaxPolicy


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
    tax_change_avg = (tax_change_total * 1e9) / group.num_returns if group.num_returns > 0 else 0.0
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


def calculate_deduction_limit_effect(policy: Any, group: IncomeGroup) -> DistributionalResult:
    """Who pays for a ceiling on the tax rate a deduction is worth.

    Each IRS income class loses what it deducted times how far its tax rate is
    above the ceiling, the sum the score itself takes
    (``DeductionDistribution.benefit_share_above_rate``). A class's rate is read
    at the bottom of its range, so people nearer the top of a class can face a
    higher rate than this shows. Inside a class the loss is spread evenly over
    the income range, and the open top class belongs to the group its floor is in.
    """
    deduction = policy.rate_limited_deduction()
    group_ceiling = group.ceiling if group.ceiling else float("inf")
    whole = lost = claimants = 0.0
    ceilings = [*(b.agi_lower for b in deduction.brackets[1:]), None]
    for bracket, ceiling in zip(deduction.brackets, ceilings, strict=True):
        denied = bracket.amount_billions * max(0.0, bracket.marginal_rate - policy.cap_rate)
        if denied <= 0:
            continue
        whole += denied
        if ceiling is None:
            part = 1.0 if group.floor <= bracket.agi_lower < group_ceiling else 0.0
        else:
            low, high = max(bracket.agi_lower, group.floor), min(ceiling, group_ceiling)
            part = max(0.0, high - low) / (ceiling - bracket.agi_lower)
        lost += denied * part
        claimants += bracket.claimants * part

    change = policy.estimate_static_revenue_effect(0.0) * lost / whole if whole else 0.0
    after_tax_income = group.total_agi - group.baseline_tax
    return build_distribution_result(
        group=group,
        tax_change_total=change,
        tax_change_avg=change * 1e9 / group.num_returns if group.num_returns else 0.0,
        tax_change_pct_income=change / after_tax_income * 100 if after_tax_income > 0 else 0.0,
        pct_with_increase=(
            min(100.0, claimants / group.num_returns * 100) if group.num_returns else 0.0
        ),
        pct_with_decrease=0.0,
    )


#: Wages as a share of AGI, the convention this bracket path has always used
#: for payroll. It overstates wages at the very top, where AGI is mostly
#: capital income, which is one reason this tier is labelled approximate.
PAYROLL_WAGE_SHARE_OF_AGI = 0.7


def _payroll_exposure_per_return(policy: Any, avg_wages: float, year: int) -> float:
    """Newly taxed dollars per return, times the rate applied to them.

    Reads the fields ``PayrollTaxPolicy`` actually defines. The old version
    read ``current_ss_cap`` / ``new_ss_cap``, which no policy carries, so every
    cap preset (donut, eliminate, 90% coverage) scored an all-zero table and
    the tab printed "not available".

    A change to the taxable maximum is measured from CBO's own maximum for the
    year, the one the score reads, so a policy that lowers it comes out as a
    tax cut.
    """
    from .payroll import (
        MEDICARE_PARAMS,
        NIIT_PARAMS,
        SOCIAL_SECURITY_PARAMS,
        taxable_maximum,
    )

    ss_rate = SOCIAL_SECURITY_PARAMS["rate_combined"]
    growth = SOCIAL_SECURITY_PARAMS["cap_growth_rate"]
    current_cap = SOCIAL_SECURITY_PARAMS["cap_2025"] * (1 + growth) ** (year - 2025)

    tax = 0.0
    taxed_up_to = current_cap
    if policy.changes_taxable_maximum():
        law_cap = taxable_maximum(year, policy.cap_schedule_vintage)
        new_cap = policy.get_effective_ss_cap(year)
        taxed_up_to = float("inf") if new_cap is None else float(new_cap)
        tax += (min(avg_wages, taxed_up_to) - min(avg_wages, law_cap)) * ss_rate
    donut_start = getattr(policy, "ss_donut_hole_start", None)
    if donut_start:
        # Wages above the donut threshold become taxable; the gap stays exempt.
        tax += max(0.0, avg_wages - max(float(donut_start), taxed_up_to)) * ss_rate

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
        avg_agi = avg_wages / PAYROLL_WAGE_SHARE_OF_AGI
        above = max(0.0, avg_agi - NIIT_PARAMS["threshold_married"])
        tax += above * (1 - PAYROLL_WAGE_SHARE_OF_AGI) * NIIT_PARAMS["rate"]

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
    reaches the high-wage brackets inside it. Only the split is used:
    :mod:`fiscal_model.distribution_table` puts the dollars on the score.
    """
    year = int(getattr(policy, "start_year", 2025) or 2025)
    group_ceiling = group.ceiling if group.ceiling else float("inf")
    slices = _bracket_slices(brackets, group.floor, group_ceiling) or [
        (float(group.num_returns), group.avg_agi)
    ]
    tax_change_dollars = 0.0
    affected = 0.0
    for returns, avg_agi in slices:
        # A class with negative AGI has losses, not negative wages.
        per_return = _payroll_exposure_per_return(
            policy, max(0.0, avg_agi) * PAYROLL_WAGE_SHARE_OF_AGI, year
        )
        tax_change_dollars += per_return * returns
        if per_return != 0:
            affected += returns
    tax_change_total = tax_change_dollars / 1e9
    affected_fraction = min(1.0, affected / group.num_returns) if group.num_returns else 0.0

    tax_change_avg = (tax_change_total * 1e9) / group.num_returns if group.num_returns > 0 else 0.0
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
    brackets: list | None = None,
) -> DistributionalResult:
    """How much of ``policy`` falls on ``group``, by the calculator for its kind.

    Zero for every group means there is no calculator for it and no table should
    be shown (``distribution_reporting.distribution_not_representable``).
    """
    from .payroll import PayrollTaxPolicy
    from .tax_expenditures import TaxExpenditurePolicy
    from .temporary_deductions import TemporaryDeductionPolicy

    if isinstance(policy, TemporaryDeductionPolicy):
        return calculate_temporary_deduction_effect(policy, group, brackets=brackets)
    if isinstance(policy, PayrollTaxPolicy):
        return calculate_payroll_effect(policy, group, brackets=brackets)
    if isinstance(policy, TaxExpenditurePolicy) and policy.rate_limited_deduction() is not None:
        return calculate_deduction_limit_effect(policy, group)
    if type(policy) is TaxPolicy:
        return calculate_group_effect(policy, group, brackets=brackets)
    return DistributionalResult(income_group=group)


def _credit_schedule_reforms(policy: Policy) -> dict[str, Any]:
    """Reform-dict entries for a CTC or EITC policy, or ``{}``.

    Empty when the policy is not a credit the schedules can express, or when
    its counterfactual is not current law — see
    :func:`policy_to_microsim_reforms` for why the second case must not be
    handed to the microsim.
    """
    from .credits import TaxCreditPolicy
    from .credits_microdata import (
        current_law_ctc_schedule,
        current_law_eitc_schedule,
        no_rebate_schedule,
    )

    if not isinstance(policy, TaxCreditPolicy):
        return {}
    schedules = policy.credit_schedules()
    if schedules is None:
        return {}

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

    This is one side of a comparison: the proposal, measured against the
    calculator's default law. Build's overlap measurement stacks several of
    these on that one starting law. "Who pays" tables and the TPC-Microsim
    pilot need the starting law named too, and read
    :func:`fiscal_model.distribution_laws.policy_to_microsim_law`, which builds
    on this mapping. An empty dict means the policy has no mapping.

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

    So does a credit policy whose counterfactual is **not** current law. A
    policy scored against the post-2025 sunset — extending the $2,000 CTC, say —
    would come out as "no change" against the calculator's default law.
    ``policy_to_microsim_law`` names its starting law instead.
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
