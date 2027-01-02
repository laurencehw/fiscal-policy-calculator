"""
Explicit per-engine support matrix for multi-model pilots.

CBO-Style (and PWBM when opted in) score any policy the core FiscalPolicyScorer
handles. TPC-Microsim only scores policies that ``policy_to_microsim_law`` can
state as two different laws in the pilot's year. Unsupported engines must be
reported as "not representable" — never as silent zeros or fake agreement.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from fiscal_model.credits import TaxCreditPolicy
from fiscal_model.distribution_laws import (
    first_year_in_force,
    policy_to_microsim_law,
    scored_by_family,
)
from fiscal_model.policies import CapitalGainsPolicy

# Display names must match BaseScoringModel.name on the pilot adapters.
CBO_ENGINE = "CBO-Style"
TPC_ENGINE = "TPC-Microsim Pilot"
PWBM_ENGINE = "PWBM-OLG Pilot"

DEFAULT_UI_ENGINES = (CBO_ENGINE, TPC_ENGINE)


@dataclass(frozen=True)
class EngineSupport:
    """Whether one pilot engine can represent a given policy."""

    engine: str
    supported: bool
    reason: str


#: The family of each policy class. ``tests/test_model_capabilities.py`` walks
#: every subclass of ``Policy``, so a new class must be added here.
FAMILY_BY_CLASS = {
    "AMTPolicy": "amt",
    "BonusDepreciationPolicy": "corporate",
    "BuybackTaxPolicy": "corporate",
    "CapitalGainsPolicy": "capital_gains",
    "CarbonTaxPolicy": "climate",
    "ClimateEnergyPolicy": "climate",
    "CorporateTaxPolicy": "corporate",
    "DrugPricingPolicy": "pharma",
    "EmployerHealthLimitPolicy": "tax_expenditure",
    "EstateTaxPolicy": "estate",
    "ForeignIncomePolicy": "international",
    "IRSEnforcementPolicy": "enforcement",
    "IncomeSurtaxPolicy": "income_tax",
    "IncomeTaxLimitPolicy": "income_tax",
    "InternationalTaxPolicy": "international",
    "ItemizedDeductionsPolicy": "tax_expenditure",
    "KeepYourPayPolicy": "income_tax",
    "PayrollTaxPolicy": "payroll",
    "PremiumTaxCreditPolicy": "ptc",
    "SocialSecurityBenefitPolicy": "transfer",
    "SpendingPolicy": "spending",
    "TCJAExtensionPolicy": "tcja",
    "TariffPolicy": "trade",
    "TaxCreditPolicy": "credit",
    "MonthlyChildCreditPolicy": "credit",
    "TaxExpenditurePolicy": "tax_expenditure",
    "TaxPolicy": "income_tax",
    "TemporaryDeductionPolicy": "tax_expenditure",
    "TransferPolicy": "transfer",
}


def policy_family(policy: Any) -> str:
    """Short family label for UI captions (corporate, credit, payroll, …)."""
    type_name = type(policy).__name__
    if type_name in FAMILY_BY_CLASS:
        return FAMILY_BY_CLASS[type_name]

    policy_type = getattr(policy, "policy_type", None)
    policy_type_name = getattr(policy_type, "name", None) or getattr(policy_type, "value", None)
    if policy_type_name:
        return str(policy_type_name).lower()
    return "other"


_INCOME_TAX_ONLY = "the pilot works out only the income tax that households pay"

#: Why the pilot has no figure, one plain sentence for each family. Readers see
#: it in the "Other scoring models" table beside "Cannot score this".
_REASON_BY_FAMILY = {
    "amt": "The pilot has not been set up for changes to the alternative minimum tax.",
    "capital_gains": (
        "What this raises depends mostly on how many gains people then choose to sell, "
        "and the pilot assumes that nobody changes what they do."
    ),
    "climate": (
        "These credits depend on what is built, made and sold, which the household data "
        "does not record."
    ),
    "corporate": f"Corporations pay this tax, and {_INCOME_TAX_ONLY}.",
    "credit": "The pilot has not been set up for this credit.",
    "enforcement": (
        "Money for the IRS is scored in total. There is no estimate for each tax return, "
        "which the pilot needs."
    ),
    "estate": f"This tax is paid when someone dies, and {_INCOME_TAX_ONLY} each year.",
    "income_tax": "This proposal has no change in tax rates for the pilot to apply.",
    "international": f"Corporations pay this tax, and {_INCOME_TAX_ONLY}.",
    "payroll": f"This is a payroll tax, and {_INCOME_TAX_ONLY}.",
    "pharma": (
        "This changes what Medicare and private plans pay for drugs, and "
        f"{_INCOME_TAX_ONLY}."
    ),
    "ptc": (
        "These credits depend on who buys coverage in the health insurance marketplaces, "
        "which the household data does not record."
    ),
    "spending": f"This changes what the government spends, and {_INCOME_TAX_ONLY}.",
    "tax_expenditure": "The pilot has not been set up for this tax break.",
    "tcja": (
        "This extends many parts of the 2017 tax law at once, and the pilot covers only "
        "some of them."
    ),
    "trade": f"Importers pay tariffs, and {_INCOME_TAX_ONLY}.",
    "transfer": f"This changes benefits, and {_INCOME_TAX_ONLY}.",
}

#: What a tax break rests on that the household data lacks.
_NOT_IN_THE_DATA = {
    "CHARITABLE": "charitable gifts",
    "EMPLOYER_HEALTH": "what employers pay toward health coverage",
    "MORTGAGE_INTEREST": "mortgage interest",
    "SALT": "state and local taxes",
    "car_loan": "car-loan interest",
    "overtime": "overtime pay",
    "tips": "tips",
}


#: Settings of the household calculation that change an itemized deduction, and the deduction.
#: The survey has none. In the "Who pays" table they come from the IRS's tables that the score
#: itself uses, so a second estimate from them would be the first one again. Without them a
#: change to the SALT cap scores exactly $0, which reads as total disagreement.
_DEDUCTIONS_IN_A_LAW = {
    "mortgage_interest_limit": "mortgage interest",
    "charitable_value_cap": "charitable gifts",
    "salt_cap": "state and local taxes",
}


def missing_from_the_data(what: str) -> str:
    """The reason for a proposal that rests on something the survey leaves out."""
    return f"The household data does not record {what}."


def _tpc_unsupported_reason(policy: Any) -> str:
    """Why the pilot has no figure for ``policy``, in one plain sentence."""
    family = policy_family(policy)
    if family == "amt" and getattr(getattr(policy, "amt_type", None), "name", "") == "CORPORATE":
        return _REASON_BY_FAMILY["corporate"]
    if type(policy).__name__ == "BonusDepreciationPolicy":
        return missing_from_the_data("the equipment and software that businesses buy")
    if family == "capital_gains" and not getattr(policy, "rate_change", 0.0):
        return missing_from_the_data("gains that people still hold when they die")
    if family == "climate" and getattr(policy, "carbon_tax_per_ton", 0.0):
        return f"Companies pay a carbon tax, and {_INCOME_TAX_ONLY}."
    if family == "payroll" and getattr(policy, "expand_niit_to_passthrough", False):
        return missing_from_the_data(
            "profits from a business the owner works in, which are what this proposal taxes"
        )
    if family == "tax_expenditure":
        if type(policy).__name__ == "EmployerHealthLimitPolicy":
            kind = "EMPLOYER_HEALTH"
        else:
            kind = getattr(getattr(policy, "expenditure_type", None), "name", None) or getattr(
                policy, "deduction", ""
            )
        if kind in _NOT_IN_THE_DATA:
            return missing_from_the_data(_NOT_IN_THE_DATA[kind])
    return _REASON_BY_FAMILY.get(
        family, "The pilot has not been set up for this kind of proposal."
    )


def tpc_support(
    policy: Any, *, year: int | None = None, has_deductions: bool = False
) -> EngineSupport:
    """Return TPC-Microsim support for ``policy``.

    ``has_deductions`` is for records that were given to the pilot with itemized deductions in
    them. The survey that it reads by itself has none.
    """
    score_year = int(year if year is not None else getattr(policy, "start_year", 2025) or 2025)
    first_year = first_year_in_force(policy)
    # These two are out of the pilot's reach in every year, so their first one is no reason.
    if first_year > score_year and policy_family(policy) not in ("payroll", "climate"):
        return EngineSupport(
            engine=TPC_ENGINE,
            supported=False,
            reason=(
                f"This proposal changes nothing before {first_year}, and the pilot looks only at "
                f"{score_year}."
            ),
        )
    if isinstance(policy, TaxCreditPolicy) and scored_by_family(policy):
        return EngineSupport(
            engine=TPC_ENGINE,
            supported=False,
            reason="The score already adds up these families, so this would be the score again.",
        )
    law = None
    if not isinstance(policy, CapitalGainsPolicy):
        law = policy_to_microsim_law(policy, score_year)
    if law is None:
        return EngineSupport(
            engine=TPC_ENGINE,
            supported=False,
            reason=_tpc_unsupported_reason(policy),
        )
    if law.baseline == law.reform:
        return EngineSupport(
            engine=TPC_ENGINE,
            supported=False,
            reason=f"This proposal changes nothing in {score_year}, the one year the pilot runs.",
        )
    levers = {*law.baseline, *law.reform}
    lacking = [name for lever, name in _DEDUCTIONS_IN_A_LAW.items() if lever in levers]
    if lacking and not has_deductions:
        return EngineSupport(
            engine=TPC_ENGINE, supported=False, reason=missing_from_the_data(lacking[0])
        )
    keys = ", ".join(sorted(levers))
    return EngineSupport(
        engine=TPC_ENGINE,
        supported=True,
        reason=f"Maps to microsim reforms: {keys}.",
    )


def cbo_support(policy: Any) -> EngineSupport:
    """CBO-Style scores any policy the core scorer accepts."""
    del policy
    return EngineSupport(
        engine=CBO_ENGINE,
        supported=True,
        reason="The calculator's own method for this kind of policy.",
    )


def pwbm_support(policy: Any) -> EngineSupport:
    """PWBM-OLG wraps the core scorer plus OLG feedback when opted in."""
    del policy
    return EngineSupport(
        engine=PWBM_ENGINE,
        supported=True,
        reason=(
            "Experimental: core scorer fiscal path + OLG revenue-feedback "
            "(CLI / audit only until feasibility bounds clear)."
        ),
    )


def engine_support_matrix(
    policy: Any,
    *,
    engines: tuple[str, ...] = DEFAULT_UI_ENGINES,
    year: int | None = None,
) -> list[EngineSupport]:
    """Per-engine support rows for the UI and comparison pre-checks."""
    resolvers = {
        CBO_ENGINE: lambda: cbo_support(policy),
        TPC_ENGINE: lambda: tpc_support(policy, year=year),
        PWBM_ENGINE: lambda: pwbm_support(policy),
    }
    rows: list[EngineSupport] = []
    for engine in engines:
        resolver = resolvers.get(engine)
        if resolver is None:
            rows.append(
                EngineSupport(
                    engine=engine,
                    supported=False,
                    reason="Unknown pilot engine.",
                )
            )
            continue
        rows.append(resolver())
    return rows


def comparable_across_default_pilots(policy: Any) -> bool:
    """True when both default UI engines (CBO + TPC) can score the policy."""
    matrix = engine_support_matrix(policy)
    return all(row.supported for row in matrix)


def support_label(policy: Any) -> str:
    """Compact selectbox suffix: 'CBO+TPC' or 'CBO only'."""
    if comparable_across_default_pilots(policy):
        return "CBO+TPC"
    return "CBO only"


__all__ = [
    "CBO_ENGINE",
    "DEFAULT_UI_ENGINES",
    "FAMILY_BY_CLASS",
    "PWBM_ENGINE",
    "TPC_ENGINE",
    "EngineSupport",
    "cbo_support",
    "comparable_across_default_pilots",
    "engine_support_matrix",
    "missing_from_the_data",
    "policy_family",
    "pwbm_support",
    "support_label",
    "tpc_support",
]
