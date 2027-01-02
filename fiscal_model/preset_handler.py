"""
Preset policy handler for the Fiscal Policy Calculator.

Creates policy objects from preset configurations.
"""

from typing import Any

# Import policy factory functions
from fiscal_model import (
    create_biden_corporate_rate_only,
    create_biden_estate_proposal,
    create_cap_charitable_deduction,
    create_ctc_permanent_extension,
    create_eliminate_estate_tax,
    create_eliminate_mortgage_deduction,
    create_eliminate_salt_deduction,
    create_expand_niit,
    create_extend_enhanced_ptc,
    create_extend_tcja_amt_relief,
    create_repeal_corporate_amt,
    create_repeal_individual_amt,
    create_repeal_ptc,
    create_repeal_salt_cap,
    create_republican_corporate_cut,
    create_ss_cap_90_percent,
    create_ss_donut_hole,
    create_ss_eliminate_cap,
    create_tcja_estate_extension,
    create_tcja_extension,
    create_tcja_repeal_salt_cap,
)
from fiscal_model.amt import AMT_MODE_CURRENT_LAW
from fiscal_model.baseline import APP_DEFAULT_START_YEAR
from fiscal_model.bonus_depreciation import create_end_of_full_write_off
from fiscal_model.buyback_tax import create_buyback_tax_of_4_percent
from fiscal_model.carbon_tax import create_carbon_tax_25, create_carbon_tax_50
from fiscal_model.climate import (
    create_end_credits_left,
    create_extend_ira,
    create_halve_credits_left,
    create_repeal_ev_credits,
    create_repeal_ira_credits,
)
from fiscal_model.credits import (
    create_restore_2021_child_credit,
    create_restore_2021_childless_credit,
)
from fiscal_model.employer_health_limit import create_employer_health_limit
from fiscal_model.enforcement import (
    create_high_income_enforcement,
    create_ira_enforcement,
    create_irs_funding_restored,
)
from fiscal_model.foreign_income import (
    create_export_deduction_repeal,
    create_foreign_profits_full_rate,
)
from fiscal_model.international import (
    create_biden_full_international,
    create_pillar_two_adoption,
)
from fiscal_model.keep_your_pay import create_keep_your_pay_act
from fiscal_model.monthly_child_credit import create_american_family_act_credit
from fiscal_model.pharma import (
    create_comprehensive_pharma_reform,
    create_expand_drug_negotiation,
    create_private_insulin_cap,
    create_reference_pricing,
)
from fiscal_model.policies import IncomeSurtaxPolicy, create_gains_at_death_tax
from fiscal_model.surtax import (
    create_millionaires_surtax_act,
    create_working_americans_surtax,
)
from fiscal_model.tax_exemption import create_working_americans_tax_cut
from fiscal_model.trade import (
    create_all_imports_2_points,
    create_auto_tariff_25,
    create_end_july_2026_tariffs,
    create_end_metals_tariffs,
    create_end_tariffs_since_2025,
    create_end_vehicle_tariffs,
    create_reciprocal_tariffs,
    create_steel_tariff_25,
    create_trump_china_60,
    create_trump_universal_10,
)


def create_policy_from_preset(
    preset_data: dict, *, start_year: int | None = None
) -> Any | None:
    """
    Create a policy object from preset configuration data.

    This is the app's single preset -> policy boundary (Explore, Build, the
    comparison tabs and ``/score/preset`` all come through here), so it is
    also where the app's budget window is applied: the returned policy opens
    no earlier than ``start_year``, which defaults to
    :data:`~fiscal_model.baseline.APP_DEFAULT_START_YEAR`.

    The factories below are shared with ``fiscal_model/validation``, and most
    of them state 2025 — the window their published targets are quoted for.
    Scoring such a policy on the app's FY2026-FY2035 window without moving it
    would leave the last year of the window outside the policy's ten, so the
    app would print a nine-year total under a ten-year heading. Validation
    calls the factories directly and is unaffected.

    Args:
        preset_data: Dictionary containing preset configuration with keys like
                     is_tcja, is_corporate, is_credit, etc. and type-specific
                     keys like tcja_type, corporate_type, etc.
        start_year: First year of the window the caller is scoring on.
                    ``None`` uses the app default.

    Returns:
        Policy object if preset_data matches a known policy type, None otherwise
    """
    policy = _dispatch_preset(preset_data)
    if policy is None:
        return None
    return _open_no_earlier_than(policy, start_year)


def scored_on_cbo_projection(policy: Any) -> bool:
    """Whether a policy built here needs CBO's own projection of incomes.

    Most of these policies carry their own amounts. A surtax does not: the income it
    taxes grows with CBO's projection, as on every page that only changes a rate.
    """
    return isinstance(policy, IncomeSurtaxPolicy)


def _open_no_earlier_than(policy: Any, start_year: int | None) -> Any:
    """Move ``policy`` forward to ``start_year`` if it opens before it.

    ``max`` rather than assignment: a preset whose factory states a *later*
    effective year than the window's first (a reform that phases in mid-decade)
    keeps it, because that year is a fact about the policy rather than a
    default nobody chose.
    """
    window_start = APP_DEFAULT_START_YEAR if start_year is None else int(start_year)
    current = getattr(policy, "start_year", None)
    if current is not None and int(current) < window_start:
        policy.start_year = window_start
    return policy


def _dispatch_preset(preset_data: dict) -> Any | None:
    """Route ``preset_data`` to the factory for its policy family."""
    if preset_data.get("is_tcja", False):
        return _create_tcja_policy(preset_data)

    elif preset_data.get("is_income_surtax", False):
        return _create_income_surtax(preset_data)
    elif preset_data.get("is_income_tax_limit", False):
        return create_working_americans_tax_cut()
    elif preset_data.get("is_keep_your_pay", False):
        return create_keep_your_pay_act()

    elif preset_data.get("is_corporate", False):
        return _create_corporate_policy(preset_data)
    elif preset_data.get("is_bonus_depreciation", False):
        return create_end_of_full_write_off()

    elif preset_data.get("is_buyback_tax", False):
        return create_buyback_tax_of_4_percent()

    elif preset_data.get("is_credit", False):
        return _create_credit_policy(preset_data)

    elif preset_data.get("is_estate", False):
        return _create_estate_policy(preset_data)

    elif preset_data.get("is_payroll", False):
        return _create_payroll_policy(preset_data)

    elif preset_data.get("is_amt", False):
        return _create_amt_policy(preset_data)

    elif preset_data.get("is_ptc", False):
        return _create_ptc_policy(preset_data)

    elif preset_data.get("is_expenditure", False):
        return _create_expenditure_policy(preset_data)

    elif preset_data.get("is_international", False):
        return _create_international_policy(preset_data)

    elif preset_data.get("is_enforcement", False):
        return _create_enforcement_policy(preset_data)

    elif preset_data.get("is_pharma", False):
        return _create_pharma_policy(preset_data)

    elif preset_data.get("is_trade", False):
        return _create_trade_policy(preset_data)

    elif preset_data.get("is_climate", False):
        return _create_climate_policy(preset_data)

    # Not a complex preset - return None to indicate caller should handle
    return None


def _create_tcja_policy(preset_data: dict):
    """Create TCJA extension policy based on type."""
    tcja_type = preset_data.get("tcja_type", "full")

    if tcja_type == "full":
        return create_tcja_extension(extend_all=True, keep_salt_cap=True)
    elif tcja_type == "no_salt":
        return create_tcja_repeal_salt_cap()
    elif tcja_type == "rates_only":
        return create_tcja_extension(
            extend_all=False,
            extend_rate_cuts=True,
            extend_standard_deduction=False,
            keep_exemption_elimination=False,
            extend_passthrough=False,
            extend_ctc=False,
            extend_estate=False,
            extend_amt=False,
            keep_salt_cap=False,
        )
    else:
        return create_tcja_extension(extend_all=True)


def _create_income_surtax(preset_data: dict) -> IncomeSurtaxPolicy:
    """Create a surtax on all income, by the bill it comes from."""
    factories = {
        "millionaires_surtax_act": create_millionaires_surtax_act,
        "working_americans": create_working_americans_surtax,
    }
    return factories[preset_data["surtax_type"]]()


def _create_corporate_policy(preset_data: dict):
    """Create corporate tax policy based on type."""
    corporate_type = preset_data.get("corporate_type", "biden_28")

    if corporate_type == "biden_28":
        return create_biden_corporate_rate_only()
    elif corporate_type == "trump_15":
        return create_republican_corporate_cut()
    else:
        return create_biden_corporate_rate_only()


def _create_credit_policy(preset_data: dict):
    """Create tax credit policy based on type."""
    credit_type = preset_data.get("credit_type", "biden_ctc_2021")

    if credit_type == "ctc_extension":
        return create_ctc_permanent_extension()
    elif credit_type == "childless_2021":
        return create_restore_2021_childless_credit()
    elif credit_type == "american_family_act":
        return create_american_family_act_credit()
    else:
        return create_restore_2021_child_credit()


def _create_estate_policy(preset_data: dict):
    """Create estate tax policy based on type."""
    estate_type = preset_data.get("estate_type", "extend_tcja")

    if estate_type == "extend_tcja":
        return create_tcja_estate_extension()
    elif estate_type == "biden_reform":
        return create_biden_estate_proposal()
    elif estate_type == "eliminate":
        return create_eliminate_estate_tax()
    else:
        return create_tcja_estate_extension()


def _create_payroll_policy(preset_data: dict):
    """Create payroll tax policy based on type."""
    payroll_type = preset_data.get("payroll_type", "cap_90")

    if payroll_type == "cap_90":
        return create_ss_cap_90_percent()
    elif payroll_type == "donut_250k":
        return create_ss_donut_hole()
    elif payroll_type == "eliminate_cap":
        return create_ss_eliminate_cap()
    elif payroll_type == "expand_niit":
        return create_expand_niit()
    elif payroll_type in {"chained_cpi", "cover_state_local", "rate_13_4", "retirement_age_68"}:
        from fiscal_model.social_security import options

        if payroll_type == "chained_cpi":
            return options.create_ss_chained_cpi_cola()
        if payroll_type == "cover_state_local":
            return options.create_ss_cover_state_local()
        if payroll_type == "rate_13_4":
            return options.create_ss_payroll_rate_13_4()
        return options.create_ss_retirement_age_68()
    else:
        return create_ss_cap_90_percent()


def _create_amt_policy(preset_data: dict):
    """Create AMT policy based on type."""
    amt_type = preset_data.get("amt_type", "extend_tcja")

    if amt_type == "extend_tcja":
        return create_extend_tcja_amt_relief()
    elif amt_type == "repeal_individual":
        return create_repeal_individual_amt(start_year=2026, mode=AMT_MODE_CURRENT_LAW)
    elif amt_type == "repeal_corporate":
        return create_repeal_corporate_amt()
    else:
        return create_extend_tcja_amt_relief()


def _create_ptc_policy(preset_data: dict):
    """Create Premium Tax Credit policy based on type."""
    ptc_type = preset_data.get("ptc_type", "extend_enhanced")

    if ptc_type == "extend_enhanced":
        return create_extend_enhanced_ptc()
    elif ptc_type == "repeal":
        return create_repeal_ptc()
    else:
        return create_extend_enhanced_ptc()


def _create_expenditure_policy(preset_data: dict):
    """Create tax expenditure policy based on type."""
    expenditure_type = preset_data.get("expenditure_type", "employer_health_limit")

    if expenditure_type == "employer_health_limit":
        return create_employer_health_limit()
    elif expenditure_type == "repeal_salt_cap":
        return create_repeal_salt_cap()
    elif expenditure_type == "keep_raised_salt_cap":
        from fiscal_model.tax_expenditures import create_keep_raised_salt_cap

        return create_keep_raised_salt_cap()
    elif expenditure_type == "eliminate_salt":
        return create_eliminate_salt_deduction()
    elif expenditure_type == "eliminate_mortgage":
        return create_eliminate_mortgage_deduction()
    elif expenditure_type == "keep_temporary_deduction":
        from fiscal_model.temporary_deductions import create_keep_temporary_deduction

        return create_keep_temporary_deduction(preset_data["deduction"])
    elif expenditure_type == "gains_at_death":
        return create_gains_at_death_tax()
    elif expenditure_type == "cap_charitable":
        return create_cap_charitable_deduction()
    else:
        return create_employer_health_limit()


def _create_international_policy(preset_data: dict):
    """Create international tax policy based on type."""
    intl_type = preset_data.get("international_type", "foreign_profits_full_rate")

    if intl_type == "export_deduction_repeal":
        return create_export_deduction_repeal()
    elif intl_type == "pillar_two":
        return create_pillar_two_adoption()
    elif intl_type == "biden_full":
        return create_biden_full_international()
    else:
        return create_foreign_profits_full_rate()


def _create_enforcement_policy(preset_data: dict):
    """Create IRS enforcement policy based on type."""
    enforcement_type = preset_data.get("enforcement_type", "ira")

    if enforcement_type == "ira":
        return create_ira_enforcement()
    elif enforcement_type == "restored":
        return create_irs_funding_restored()
    elif enforcement_type == "high_income":
        return create_high_income_enforcement()
    else:
        return create_ira_enforcement()


def _create_pharma_policy(preset_data: dict):
    """Create pharmaceutical pricing policy based on type."""
    pharma_type = preset_data.get("pharma_type", "expand_negotiation")

    if pharma_type == "expand_negotiation":
        return create_expand_drug_negotiation()
    elif pharma_type == "insulin_cap":
        return create_private_insulin_cap()
    elif pharma_type == "reference_pricing":
        return create_reference_pricing()
    elif pharma_type == "comprehensive":
        return create_comprehensive_pharma_reform()
    else:
        return create_expand_drug_negotiation()


_TARIFF_DESIGNS = {
    "end_since_2025": create_end_tariffs_since_2025,
    "end_july_2026": create_end_july_2026_tariffs,
    "end_metals": create_end_metals_tariffs,
    "end_vehicles": create_end_vehicle_tariffs,
    "all_imports_2_points": create_all_imports_2_points,
    "universal_10": create_trump_universal_10,
    "china_60": create_trump_china_60,
    "auto_25": create_auto_tariff_25,
    "steel_25": create_steel_tariff_25,
    "reciprocal": create_reciprocal_tariffs,
}


def _create_trade_policy(preset_data: dict):
    """Create trade/tariff policy based on type."""
    trade_type = preset_data.get("trade_type", "universal_10")
    if trade_type not in _TARIFF_DESIGNS:
        raise ValueError(f"Unknown trade_type: {trade_type}")
    return _TARIFF_DESIGNS[trade_type]()


def _create_climate_policy(preset_data: dict):
    """Create climate/energy policy based on type."""
    climate_type = preset_data.get("climate_type", "carbon_50")

    if climate_type == "repeal_ira":
        return create_repeal_ira_credits()
    elif climate_type == "carbon_50":
        return create_carbon_tax_50()
    elif climate_type == "carbon_25":
        return create_carbon_tax_25()
    elif climate_type == "repeal_ev":
        return create_repeal_ev_credits()
    elif climate_type == "extend_ira":
        return create_extend_ira()
    elif climate_type == "end_credits_left":
        return create_end_credits_left()
    elif climate_type == "halve_credits_left":
        return create_halve_credits_left()
    else:
        raise ValueError(f"Unknown climate_type: {climate_type}")
