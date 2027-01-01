"""Step-by-step arithmetic derivation payload for each preset page.

Read-only over a policy object and the JSON-ready ``conventional`` and
``dynamic`` scoring dicts that ``scripts/export_static.py`` already writes.
Every year and total in the output comes from those exported dicts; nothing is
recomputed or moved. What those dicts do not list is read from the policy or from a
run of it, and shown only when it adds up to the exported figure: the money an IRS
proposal spends, the two parts of the response to a tariff or to a surtax, and the
tax years behind a static total.
"""

from __future__ import annotations

import contextlib
import math
from collections.abc import Mapping
from typing import Any, NamedTuple

from fiscal_model import receipts_timing as timing
from fiscal_model.parameter_registry import REGISTRY
from fiscal_model.receipts_timing import TaxYears

DERIVATION_SCHEMA = "fiscal-policy-calculator/derivation/v1"
IDENTITY_TOLERANCE = 0.005
_ZERO_TOL = 1e-9

_VALID_PARAMETER_IDS: frozenset[str] = frozenset(spec.id for spec in REGISTRY)


def _finite_float(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    numeric = float(value)
    return numeric if math.isfinite(numeric) else None


def _finite_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float) and math.isfinite(value) and value.is_integer():
        return int(value)
    return None


def _is_spending_or_transfer_policy(policy: Any) -> bool:
    """Whether this policy's one deficit figure is a change in federal spending.

    The climate module also reports one figure, and the engine books its tax
    credits on the outlays side. A tax credit is not spending, so those are left out.
    """
    try:
        from fiscal_model.climate import ClimateEnergyPolicy
        from fiscal_model.policies_core import (
            Policy,
            PolicyType,
            SpendingPolicy,
            TaxPolicy,
            TransferPolicy,
        )

        if isinstance(policy, ClimateEnergyPolicy):
            return False
        if isinstance(policy, (SpendingPolicy, TransferPolicy)):
            return True
        if (
            isinstance(policy, Policy)
            and not isinstance(policy, TaxPolicy)
            and hasattr(policy, "estimate_cost_effect")
        ):
            spending_types = {
                PolicyType.DISCRETIONARY_DEFENSE,
                PolicyType.DISCRETIONARY_NONDEFENSE,
                PolicyType.MANDATORY_SPENDING,
                PolicyType.INFRASTRUCTURE,
                PolicyType.SOCIAL_SECURITY,
                PolicyType.MEDICARE,
                PolicyType.MEDICAID,
                PolicyType.UNEMPLOYMENT,
                PolicyType.SNAP,
                PolicyType.OTHER_TRANSFER,
            }
            return getattr(policy, "policy_type", None) in spending_types
    except Exception:
        return False
    return False


def _outlays_by_year(policy: Any, rows: list[Any]) -> dict[int, float]:
    """What the policy spends in each year, $ billions; empty when it spends nothing.

    IRS funding and the drug designs state their spending apart from the tax they
    raise or lose. For any other spending policy the whole deficit figure is
    spending. A cap on what private insurance charges for insulin only loses tax,
    so it is a health policy with nothing here.
    """
    outlays: dict[int, float] = {}
    try:
        if hasattr(policy, "outlay_effect_for_year"):
            for row in rows:
                year = int(row["year"])
                outlays[year] = float(policy.outlay_effect_for_year(year))
            return outlays if any(outlays.values()) else {}
        if _is_spending_or_transfer_policy(policy):
            for row in rows:
                revenue_side = (row["revenue_effect"], row["behavioral_offset"])
                if all(abs(float(part)) <= _ZERO_TOL for part in revenue_side):
                    outlays[int(row["year"])] = float(row["final_effect"])
    except Exception:
        return {}
    return outlays


def _module_for_policy(policy: Any) -> str:
    """Map a policy object to its parameter-registry module id, or ``'other'``."""
    try:
        from fiscal_model.buyback_tax import BuybackTaxPolicy
        from fiscal_model.carbon_tax import CarbonTaxPolicy
        from fiscal_model.corporate import CorporateTaxPolicy
        from fiscal_model.payroll import PayrollTaxPolicy
        from fiscal_model.policies_core import (
            CapitalGainsPolicy,
            IncomeSurtaxPolicy,
            PolicyType,
            TaxPolicy,
        )
        from fiscal_model.trade import TariffPolicy

        if isinstance(policy, CapitalGainsPolicy):
            return "capital_gains"
        if isinstance(policy, CorporateTaxPolicy):
            return "corporate"
        if isinstance(policy, TariffPolicy):
            return "tariffs"
        if isinstance(policy, BuybackTaxPolicy):
            return "buyback_tax"
        if isinstance(policy, CarbonTaxPolicy):
            return "carbon_tax"
        if isinstance(policy, PayrollTaxPolicy) and policy.counts_calendar_years():
            return "payroll"
        if (
            type(policy) in (TaxPolicy, IncomeSurtaxPolicy)
            and getattr(policy, "policy_type", None) == PolicyType.INCOME_TAX
        ):
            return "individual_income"
    except Exception:
        return "other"
    return "other"


def _tariff_behavior(policy: Any, years: list[dict[str, Any]]) -> dict[str, Any] | None:
    """A tariff's offset in its two parts, when they add up to the exported one."""
    parts = policy.trade_summary(row["year"] for row in years)
    switching = float(parts["lost_to_response"])
    other_taxes = float(parts["lost_in_other_taxes"])
    offset = sum(row["behavioral_offset"] for row in years)
    if abs(switching + other_taxes - offset) > IDENTITY_TOLERANCE:
        return None
    return {
        "kind": "tariff",
        "lost_to_response": switching,
        "lost_in_other_taxes": other_taxes,
    }


def _buyback_behavior(policy: Any, years: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The offset of a buyback tax in its three parts, when they add up to the exported one."""
    parts = [policy.in_year(row["year"]) for row in years]
    fewer = sum(part.lost_to_fewer_buybacks for part in parts)
    other_taxes = sum(part.lost_in_other_taxes for part in parts)
    dividends = sum(part.from_dividends for part in parts)
    offset = sum(row["behavioral_offset"] for row in years)
    if abs(fewer + other_taxes - dividends - offset) > IDENTITY_TOLERANCE:
        return None
    return {
        "kind": "buybacks",
        "lost_to_fewer_buybacks": fewer,
        "lost_in_other_taxes": other_taxes,
        "from_dividends": dividends,
    }


def _carbon_behavior(policy: Any, years: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The offset of a carbon tax in its two parts, when they add up to the exported one."""
    parts = [policy.in_year(row["year"]) for row in years]
    less_co2 = sum(part.lost_to_less_co2 for part in parts)
    other_taxes = sum(part.lost_in_other_taxes for part in parts)
    offset = sum(row["behavioral_offset"] for row in years)
    if abs(less_co2 + other_taxes - offset) > IDENTITY_TOLERANCE:
        return None
    return {
        "kind": "carbon",
        "lost_to_less_co2": less_co2,
        "lost_in_other_taxes": other_taxes,
    }


class _Run(NamedTuple):
    """A score by tax year, and the share of each year that the minimum tax leaves."""

    tax_years: TaxYears
    after_minimum_tax: list[float]
    #: For a change of the ordinary rates, what it falls on in its first tax year.
    base: dict[str, float | None] | None = None


def _ends_mortgage_interest(policy: Any) -> bool:
    """Whether the proposal is an end to the deduction for mortgage interest."""
    from fiscal_model.tax_expenditures import TaxExpenditurePolicy

    return (
        isinstance(policy, TaxExpenditurePolicy)
        and policy.takes_away_mortgage_interest()
        and policy.action == "eliminate"
    )


def _mortgage_behavior(years: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The share that homeowners win back once the deduction for mortgage interest ends.

    They use savings to pay down the loan, and those savings no longer earn taxable income.
    """
    from fiscal_model.itemized_deductions import HOMEOWNERS_WIN_BACK

    share = _finite_float(HOMEOWNERS_WIN_BACK)
    if share is None or any(
        abs(row["static_revenue"] * share - row["behavioral_offset"]) > IDENTITY_TOLERANCE
        for row in years
    ):
        return None
    return {"kind": "mortgage_paid_down", "share": share}


def _run_by_tax_year(policy: Any, first_year: int) -> _Run | None:
    """The tax years behind a score, or None when it is worked out in fiscal years."""
    from fiscal_model.policies_core import TaxPolicy
    from fiscal_model.scoring import FiscalPolicyScorer

    if not isinstance(policy, TaxPolicy):
        return None
    try:
        scorer = FiscalPolicyScorer(start_year=first_year)
        result = scorer.score_policy(policy, dynamic=False)
        if result.tax_years is None:
            return None
        amounts = zip(result.years, result.tax_years.static, strict=True)
        shares = [
            scorer.share_after_amt(policy, int(year)) if amount else 1.0
            for year, amount in amounts
        ]
        return _Run(result.tax_years, shares, _base_in_first_year(scorer, policy, result))
    except Exception:
        return None


def _base_in_first_year(scorer: Any, policy: Any, result: Any) -> dict[str, float | None] | None:
    """The income above the threshold in the first tax year, and what the change is worth on it.

    ``threshold`` is in the dollars of that year, and ``None`` when it differs by filing status.
    """
    if not policy.changes_ordinary_rates():
        return None
    first = next(int(year) for year in result.years if policy.is_active(int(year)))
    base = scorer.base_of_rate_change(policy, first)
    floors = set(scorer.floors_in_year(policy, first).values())
    return {
        "year": first,
        "threshold": floors.pop() if len(floors) == 1 else None,
        "returns_millions": base.returns,
        "income_billions": base.income,
        "points": policy.rate_change * 100,
        "amount_billions": policy.rate_change * base.income,
    }


def _share_given_back(run: _Run | None, years: list[dict[str, Any]]) -> float | None:
    """The part of a rate change that the response takes over the window.

    It differs a little from year to year with the incomes the change reaches. ``None`` when
    the run does not add up to the exported years.
    """
    if run is None:
        return None
    static, response = run.tax_years.fiscal_years()
    for row, revenue, offset in zip(years, static, response, strict=True):
        if (
            abs(row["static_revenue"] - revenue) > IDENTITY_TOLERANCE
            or abs(row["behavioral_offset"] - offset) > IDENTITY_TOLERANCE
        ):
            return None
    total = float(static.sum())
    return float(response.sum()) / total if abs(total) > _ZERO_TOL else None


def _tax_year_steps(run: _Run | None, years: list[dict[str, Any]]) -> dict[str, float] | None:
    """How the static total comes from tax years, when the steps add up to the exported one.

    ``total`` is the change by tax year before anyone responds, ``minimum_tax`` what the
    alternative minimum tax takes back of it, and ``after_window`` what arrives after the
    last fiscal year.
    """
    if run is None:
        return None
    arrived = float(run.tax_years.fiscal_years()[0].sum())
    if abs(arrived - sum(row["static_revenue"] for row in years)) > IDENTITY_TOLERANCE:
        return None
    owed = [float(amount) for amount in run.tax_years.static]
    total = sum(amount / share for amount, share in zip(owed, run.after_minimum_tax, strict=True))
    return {
        "total": total,
        "minimum_tax": total - sum(owed),
        "after_window": sum(owed) - arrived,
    }


def _surtax_behavior(run: _Run | None, years: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The three parts of a surtax's offset, when they add up to the exported one.

    Gains and other income each lose something, and the tax on gains that people sell in
    the year before the surtax gives some of it back.
    """
    if run is None or not any(run.tax_years.parts):
        return None
    _, gains = run.tax_years.fiscal_years(timing.is_on_gains)
    _, both = run.tax_years.fiscal_years()
    lost, on_gains = float(both.sum()), float(gains.sum())
    early = run.tax_years.tax_on_early_sales()
    if abs(lost - sum(row["behavioral_offset"] for row in years)) > IDENTITY_TOLERANCE:
        return None
    return {
        "kind": "surtax",
        "lost_on_gains": on_gains + early,
        "lost_on_other_income": lost - on_gains,
        "from_early_sales": early,
    }


def _behavior_block(
    policy: Any,
    years: list[dict[str, Any]],
    run: _Run | None,
) -> dict[str, Any] | None:
    """The behavioral offset taken apart, when the parts reproduce the exported one.

    For a change in ordinary rates that is the elasticity and its weight, for a surtax
    what gains and other income each lose, and for a tariff, a tax on buybacks or a carbon tax
    the things that change what it brings in. For an end to the deduction for mortgage interest it is
    one share. Any other policy has none.
    """
    if not years:
        return None
    try:
        module = _module_for_policy(policy)
        if module == "tariffs":
            return _tariff_behavior(policy, years)
        if module == "buyback_tax":
            return _buyback_behavior(policy, years)
        if module == "carbon_tax":
            return _carbon_behavior(policy, years)
        if _ends_mortgage_interest(policy):
            return _mortgage_behavior(years)

        from fiscal_model.behavioral_weight import LEGACY_WEIGHT
        from fiscal_model.policies_core import PolicyType, TaxPolicy

        if isinstance(policy, TaxPolicy) and policy.is_surtax():
            return _surtax_behavior(run, years)

        if (
            type(policy) is not TaxPolicy
            or getattr(policy, "policy_type", None) != PolicyType.INCOME_TAX
        ):
            return None

        elasticity = _finite_float(getattr(policy, "taxable_income_elasticity", None))
        if not elasticity or not any(abs(row["static_revenue"]) > _ZERO_TOL for row in years):
            return None

        weight_param: str | None
        if policy.changes_ordinary_rates():
            lost = _share_given_back(run, years)
            if lost is None:
                return None
            share, weight, weight_param = lost, lost / elasticity, "eti_weight"
        else:
            share, weight, weight_param = (
                elasticity * LEGACY_WEIGHT, float(LEGACY_WEIGHT), "eti_weight_other"
            )
            if any(
                abs(row["static_revenue"] * share - row["behavioral_offset"]) > IDENTITY_TOLERANCE
                for row in years
            ):
                return None

        if "eti" not in _VALID_PARAMETER_IDS:
            return None
        if weight_param not in _VALID_PARAMETER_IDS:
            weight_param = None

        return {
            "kind": "eti_rate_change",
            "elasticity": elasticity,
            "elasticity_param": "eti",
            "weight": weight,
            "weight_param": weight_param,
            "share": share,
        }
    except Exception:
        return None


#: The registry's shares that say when money arrives, by the share a policy names.
_ARRIVAL_IDS = {
    timing.RATES: "arrival_rates",
    timing.GAINS: "arrival_gains",
    timing.ITEMIZED_DEDUCTIONS: "arrival_itemized",
    timing.PAID_MONTHLY: "arrival_paid_monthly",
    timing.CHILD_CREDIT: "arrival_child_credit",
    timing.REFUNDED_CREDIT: "arrival_refunded_credit",
    timing.MINIMUM_TAX: "arrival_minimum_tax",
    timing.GAINS_AT_DEATH: "arrival_gains_at_death",
}


#: How the child credit and the earned income credit arrive. Both ask for a Social Security number,
#: so a proposal with one of them also reads the share of people who are taken to have none.
_CREDIT_ARRIVALS = {"arrival_paid_monthly", "arrival_child_credit", "arrival_refunded_credit"}


def _arrival_ids(policy: Any, run: _Run | None) -> list[str]:
    """The registry's shares that say when this proposal's money arrives."""
    from fiscal_model.payroll import PayrollTaxPolicy

    if run is None:
        return []
    if isinstance(policy, PayrollTaxPolicy):
        # Its shares follow from this one and from the wages that each design reaches.
        return ["arrival_wages"]
    used = {
        part.arrival
        for year in run.tax_years.parts
        for part in year
        if abs(part.static) > _ZERO_TOL or abs(part.response) > _ZERO_TOL
    }
    return [name for arrival, name in _ARRIVAL_IDS.items() if arrival in used]


#: The shares of :data:`~fiscal_model.household_response.SHARES` for a proposal with several.
_SEVERAL_SHARES = {
    "households": ("spent_lowest_third", "spent_middle_third", "spent_top_third"),
    "staff_and_top_third": ("spent_purchases", "spent_top_third"),
}


def _economic_view_ids(policy: Any, assumptions: Mapping[str, Any]) -> list[str]:
    """The registry's numbers behind the view with economic feedback, in the order of its steps."""
    from fiscal_model import supply_channel
    from fiscal_model.household_response import SHARES

    money, work = assumptions["whose_money"], assumptions["work_from"]
    if money == "tariffs":
        return ["tariff_economy", "interest_on_added_debt"]
    ids = ["output_in_two_years", *(_SEVERAL_SHARES.get(money) or (SHARES[money],))]
    if work == "households":
        ids += ["work_tenth_1", "work_tenth_10", "work_second_earner", "work_income"]
    if work in ("households", "law_of_2017"):
        ids += ["work_years", "output_from_hours", "rate_from_hours"]
    ids += [
        "normal_rate_from_debt",
        "long_rate_from_debt",
        "funds_rate_step",
        "unemployment_from_output",
        "investment_from_long_rate",
        "output_from_capital",
    ]
    if supply_channel.has_channel(policy):
        ids += ["capital_share", "corp_depreciation", "corp_capital_output_ratio"]
    if supply_channel.applies_to(policy):
        ids.append("c_corp_capital_share")
    return [*ids, "revenue_per_dollar_output", "refinanced_since", "interest_on_added_debt"]


def _parameters_for_policy(
    policy: Any,
    module: str,
    behavior: dict[str, Any] | None,
    years: list[dict[str, Any]],
    assumptions: Mapping[str, Any] | None,
    run: _Run | None,
) -> list[str]:
    """Registry parameter ids that this preset's scoring path actually reads."""
    ids: list[str] = _arrival_ids(policy, run)
    if _CREDIT_ARRIVALS.intersection(ids):
        ids.insert(0, "share_without_ssn")
    try:
        if module == "individual_income":
            if behavior is not None and behavior["kind"] == "surtax":
                ids.extend(
                    [
                        "eti",
                        "eti_below_top",
                        "cg_elasticity_persistent",
                        "cg_elasticity_transitory",
                        "cg_reference_rate",
                    ]
                )
            elif behavior is not None:
                ids.append(behavior["elasticity_param"])
                if behavior["weight_param"] is not None:
                    ids.append(behavior["weight_param"])
                if behavior["weight_param"] == "eti_weight":
                    ids.append("eti_below_top")
        elif module == "capital_gains":
            # A tax on gains at death by itself changes no rate, so nobody's
            # sales respond and none of these is read.
            if not policy.leaves_rates_alone:
                if getattr(policy, "use_time_varying_elasticity", False):
                    ids.append("cg_elasticity_persistent")
                    transitory = _finite_float(getattr(policy, "transitory_elasticity", 0.0))
                    if transitory is not None and transitory > 0.0:
                        ids.append("cg_elasticity_transitory")
                ids.append("cg_reference_rate")
        elif module == "corporate":
            from fiscal_model.corporate import CORPORATE_MODE_DERIVED

            if getattr(policy, "mode", None) == CORPORATE_MODE_DERIVED:
                reform_rate = _finite_float(policy._get_reform_rate())
                baseline_rate = _finite_float(getattr(policy, "baseline_rate", None))
                if (
                    reform_rate is not None
                    and baseline_rate is not None
                    and abs(reform_rate - baseline_rate) > _ZERO_TOL
                ):
                    ids.extend(
                        [
                            "corporate_base_per_receipt_dollar",
                            "corporate_credit_factor",
                        ]
                    )
                ids.extend(
                    [
                        "corp_profit_shifting_semi_elasticity",
                        "corp_estimated_payment_same_fy",
                    ]
                )
        elif module == "tariffs":
            if any(abs(row["static_revenue"]) > _ZERO_TOL for row in years):
                change = policy.change
                ids.extend(
                    [
                        "tariff_same_fiscal_year",
                        "tariff_absorbed_abroad",
                        "tariff_elasticity_between_countries",
                        "tariff_between_goods",
                        "tariff_between_imports_and_home",
                    ]
                )
                in_force = change.design == "in_force"
                if in_force or change.on_top:
                    ids.append("tariff_response_2026")
                if not in_force:
                    ids.append("tariff_response_first_year")
                ids.extend(["tariff_offset_2025", "tariff_offset_2035"])
        elif module == "buyback_tax":
            ids.extend(
                [
                    "buyback_fewer_per_point",
                    "buyback_more_dividends_per_point",
                    "buyback_dividends_per_dollar",
                    "buyback_dividend_tax_gap",
                ]
            )
        elif module == "carbon_tax":
            ids.extend(
                [
                    "carbon_same_fiscal_year",
                    "carbon_response",
                    "tariff_offset_2025",
                    "tariff_offset_2035",
                ]
            )
        elif behavior is not None and behavior["kind"] == "mortgage_paid_down":
            ids.append("mortgage_paid_down")
    except Exception:
        ids = []

    if assumptions is not None:
        with contextlib.suppress(Exception):
            ids.extend(_economic_view_ids(policy, assumptions))

    seen: set[str] = set()
    ordered: list[str] = []
    for param_id in ids:
        if param_id in _VALID_PARAMETER_IDS and param_id not in seen:
            seen.add(param_id)
            ordered.append(param_id)
    return ordered


def _empty_payload() -> dict[str, Any]:
    return {
        "schema": DERIVATION_SCHEMA,
        "module": "other",
        "years": [],
        "totals": {
            "static_revenue": 0.0,
            "behavioral_offset": 0.0,
            "outlays": None,
            "conventional_deficit": 0.0,
            "revenue_feedback": None,
            "interest_on_existing_debt": None,
            "debt_service": None,
            "dynamic_deficit": None,
        },
        "checks": {
            "conventional_identity": False,
            "dynamic_identity": False,
        },
        "base": None,
        "tax_years": None,
        "behavior": None,
        "parameters": [],
    }


def derivation_payload(
    policy: Any,
    conventional: Mapping[str, Any] | None,
    dynamic: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Build the JSON-ready derivation block from a policy and its exported scores.

    Never raises: on malformed inputs it returns an honest block with
    ``module == "other"``, ``behavior == None`` and failed identity checks.
    """
    try:
        if not isinstance(conventional, Mapping):
            return _empty_payload()
        raw_conv_years = conventional.get("year_by_year")
        if not isinstance(raw_conv_years, list) or not raw_conv_years:
            return _empty_payload()

        dyn_by_year: dict[int, Mapping[str, Any]] = {}
        if isinstance(dynamic, Mapping):
            raw_dyn_years = dynamic.get("year_by_year")
            if isinstance(raw_dyn_years, list):
                for entry in raw_dyn_years:
                    if not isinstance(entry, Mapping):
                        continue
                    yr = _finite_int(entry.get("year"))
                    if yr is not None:
                        dyn_by_year[yr] = entry

        outlays_by_year = _outlays_by_year(policy, raw_conv_years)
        years: list[dict[str, Any]] = []
        malformed = False
        conv_ok = True
        dyn_ok = isinstance(dynamic, Mapping) and bool(dyn_by_year)

        for row in raw_conv_years:
            if not isinstance(row, Mapping):
                malformed = True
                continue
            year = _finite_int(row.get("year"))
            static_rev = _finite_float(row.get("revenue_effect"))
            behav = _finite_float(row.get("behavioral_offset"))
            conv_def = _finite_float(row.get("final_effect"))
            if year is None or static_rev is None or behav is None or conv_def is None:
                malformed = True
                continue

            outlays = outlays_by_year.get(year)
            expected_conv = -(static_rev - behav) + (outlays if outlays is not None else 0.0)
            if abs(expected_conv - conv_def) > IDENTITY_TOLERANCE:
                conv_ok = False

            dyn_row = dyn_by_year.get(year)
            if dyn_row is not None:
                existing = _finite_float(dyn_row.get("interest_on_existing_debt"))
                debt_svc = _finite_float(dyn_row.get("debt_service"))
                dyn_def = _finite_float(dyn_row.get("dynamic_effect"))
                rev_fb = _finite_float(dyn_row.get("dynamic_feedback"))
                if existing is None or debt_svc is None or dyn_def is None or rev_fb is None:
                    dyn_ok = False
                    if debt_svc is None and dyn_def is None:
                        rev_fb = None
                elif abs((conv_def - rev_fb + existing + debt_svc) - dyn_def) > IDENTITY_TOLERANCE:
                    dyn_ok = False
            else:
                rev_fb = None
                existing = None
                debt_svc = None
                dyn_def = None
                dyn_ok = False

            years.append(
                {
                    "year": year,
                    "static_revenue": static_rev,
                    "behavioral_offset": behav,
                    "outlays": outlays,
                    "conventional_deficit": conv_def,
                    "revenue_feedback": rev_fb,
                    "interest_on_existing_debt": existing,
                    "debt_service": debt_svc,
                    "dynamic_deficit": dyn_def,
                }
            )

        if not years:
            return _empty_payload()

        totals: dict[str, float | None] = {
            "static_revenue": sum(row["static_revenue"] for row in years),
            "behavioral_offset": sum(row["behavioral_offset"] for row in years),
            "outlays": (
                sum(row["outlays"] for row in years)
                if all(row["outlays"] is not None for row in years)
                else None
            ),
            "conventional_deficit": sum(row["conventional_deficit"] for row in years),
            **{
                part: (
                    sum(row[part] for row in years)
                    if all(row[part] is not None for row in years)
                    else None
                )
                for part in (
                    "revenue_feedback",
                    "interest_on_existing_debt",
                    "debt_service",
                    "dynamic_deficit",
                )
            },
        }

        if "ten_year_deficit_impact" in conventional:
            top_conv = _finite_float(conventional.get("ten_year_deficit_impact"))
            conv_total = totals["conventional_deficit"]
            if (
                top_conv is None
                or conv_total is None
                or abs(conv_total - top_conv) > IDENTITY_TOLERANCE
            ):
                conv_ok = False

        if isinstance(dynamic, Mapping) and "dynamic_adjusted_impact" in dynamic:
            top_dyn = _finite_float(dynamic.get("dynamic_adjusted_impact"))
            dyn_total = totals["dynamic_deficit"]
            if (
                top_dyn is None
                or dyn_total is None
                or abs(dyn_total - top_dyn) > IDENTITY_TOLERANCE
            ):
                dyn_ok = False

        if malformed:
            conv_ok = False
            dyn_ok = False

        module = "other" if malformed else _module_for_policy(policy)
        run = None if malformed else _run_by_tax_year(policy, years[0]["year"])
        behavior = None if malformed else _behavior_block(policy, years, run)
        assumptions = dynamic.get("dynamic_assumptions") if isinstance(dynamic, Mapping) else None
        parameters = (
            []
            if malformed
            else _parameters_for_policy(policy, module, behavior, years, assumptions, run)
        )

        return {
            "schema": DERIVATION_SCHEMA,
            "module": module,
            "years": years,
            "totals": totals,
            "checks": {
                "conventional_identity": conv_ok,
                "dynamic_identity": dyn_ok,
            },
            "base": run.base if run else None,
            "tax_years": _tax_year_steps(run, years),
            "behavior": behavior,
            "parameters": parameters,
        }
    except Exception:
        return _empty_payload()


__all__ = [
    "DERIVATION_SCHEMA",
    "IDENTITY_TOLERANCE",
    "derivation_payload",
]
