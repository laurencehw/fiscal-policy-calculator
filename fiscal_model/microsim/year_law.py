"""
The families of the household file in one year, and today's income tax of that year.

The file has the incomes of 2023 (:mod:`fiscal_model.microsim.population`). A table for another
year needs its families at that year's incomes, under that year's law and in that year's dollars.
"Who pays", the check on work, the second estimate and Build's overlaps take both from here
(``planning/lanes/REVIEW_who_pays_year.md``).

**The families** (:func:`households_in`). Each kind of income grows as CBO projects that kind,
per return (:data:`KINDS`), and Social Security benefits with what CBO expects them to cost. Then
every kind but the benefits gets one more factor, so that the average income on a return grows
as CBO projects it. It stays within 0.3% either way in every year, because the file has the IRS's
amount of each kind for 2023 (:func:`fiscal_model.microsim.population.incomes_by_kind`). The
taxed part of the benefits is worked out again from the new incomes
(``planning/lanes/REVIEW_incomes_by_kind.md``).

Deductions are filled in at the incomes of 2023, where the IRS's tables are. They grow with
CBO's income per return and every weight with its number of returns. That is simpler than in the
scores of the pages on deductions, where they follow the income of each class
(:func:`fiscal_model.salt_itemizers.returns_of`).

Two deductions that the survey doesn't show are averages, as in those scores. The one for
business income is a share of income by class and filing status (IRS, 2023). The ones for tips,
overtime and car loans are what people claimed for 2025 in three bands of income (the Treasury),
spread in proportion to income over the families without anybody of 65 or more.

**The law** (:func:`calculator_in`) has all of today's income tax of the year: CBO's rates,
brackets, standard deductions and credits, and, from the module that scores the deductions
(:mod:`fiscal_model.salt_itemizers`), the brackets for gains, the minimum tax, the cap on state
and local taxes, the limit in the top bracket and the two rules on gifts. From 2025 to 2028
people of 65 and over have their own deduction. An amount that the law fixes in dollars, such as
the $250,000 above which couples pay the tax on investment income, stays where it is.

It leaves out the $500 credit for other dependents and the credits for education, energy and
foreign taxes.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import lru_cache
from types import MappingProxyType

import numpy as np
import pandas as pd

from .. import cbo_baseline_data
from ..additional_deductions import TEMPORARY_YEARS, claimed_by_band, claims_band
from ..cbo_income_detail import series
from ..credits_current_law import calculator_with_earned_income_credit, child_credit_today
from ..edition import current_edition
from ..salt_itemizers import (
    FIT_YEAR,
    STATUSES,
    TOP_BRACKET_LIMIT,
    RestOfLaw,
    class_floors,
    fitted_column,
    growth_since_2023,
    law_in,
    returns_of_2023,
)
from ..tax_expenditures_core import SaltCapBaseline, salt_cap_in_year
from ..temporary_deductions import CLAIMS_TAX_YEAR
from .engine import HEAD_OF_HOUSEHOLD, MARRIED, SINGLE, MicroTaxCalculator, filing_status
from .salt_imputation import impute_salt_and_itemized
from .tax_units import taxed_benefits

#: The year of the file's incomes. An earlier year is worked out on this one.
FILE_YEAR = FIT_YEAR

#: CBO's line for each kind of income on a return. ``other_income`` is rents, estates and trusts,
#: which CBO counts as business income. Unemployment benefits, a thousandth of all income, go
#: with wages, which is an assumption.
KINDS = {
    "wages": "rev_iit_wages",
    "self_employment": "rev_iit_business_income",
    "interest_income": "rev_iit_interest_dividends",
    "dividend_income": "rev_iit_qualified_dividends",
    "capital_gains": "rev_iit_capital_gain_loss",
    "retirement_income": "rev_iit_pensions",
    "unemployment": "rev_iit_wages",
    "other_income": "rev_iit_business_income",
}
#: Columns that are a part of a kind and grow with it.
_PARTS = {"wages_spouse": "wages", "gains_at_lower_rates": "capital_gains"}
#: The kinds in ``investment_income``, beside the rents, estates and trusts of ``other_income``.
_INVESTMENT = ("interest_income", "dividend_income", "capital_gains")
#: What Social Security cost in the fiscal years before a projection begins, in billions of
#: dollars (CBO, Historical Budget Data, February 2026).
BENEFITS_PAID = {2023: 1_347.961, 2024: 1_454.382, 2025: 1_575.309}
#: The deductions, which grow with the average income on a return.
DEDUCTIONS = (
    "state_and_local_taxes",
    "itemized_deductions",
    "charitable_deductions",
    "mortgage_interest",
    "deductions_beside",
)
#: The columns that count returns or people, which grow with the number of returns.
WEIGHTS = ("weight", "filing_weight", "household_weight")

_STATUS_NAMES = {SINGLE: "single", MARRIED: "joint", HEAD_OF_HOUSEHOLD: "head_of_household"}


def _business_deductions(families: pd.DataFrame) -> np.ndarray:
    """The deduction for business income, at the average of a family's class in 2023."""
    income = families["agi"].to_numpy(dtype=float)
    status = filing_status(families)
    floors, group_status = np.array(class_floors()), returns_of_2023().status
    shares = fitted_column("business_share").ravel()
    deduction = np.zeros(len(families))
    for code, name in _STATUS_NAMES.items():
        groups = np.flatnonzero(group_status == STATUSES.index(name))
        groups = groups[np.argsort(floors[groups])]
        place = np.searchsorted(floors[groups], income, side="right") - 1
        here = (status == code) & (place >= 0)
        deduction[here] = shares[groups][place[here]] * income[here]
    return deduction


def benefits_over_2023(edition: str, year: int) -> float:
    """What Social Security pays in a calendar year over what it paid in 2023, from CBO."""
    if not cbo_baseline_data.has_budget_table(edition):
        raise KeyError(f"no table of CBO's outlays, which benefits grow with, for {edition!r}")
    cost = BENEFITS_PAID | cbo_baseline_data.budget_tables()[edition]["social_security_gross"]
    # Three quarters of a calendar year are in the fiscal year of the same number.
    then, now = (
        float(np.array([0.75, 0.25]) @ cbo_baseline_data.series(cost, of, 2))
        for of in (FILE_YEAR, year)
    )
    return now / then


def _of_each_kind(edition: str, year: int) -> dict[str, float]:
    """How much each kind of income has grown per return since 2023, in CBO's projection."""
    growth = {"social_security": benefits_over_2023(edition, year)}
    for name, line in KINDS.items():
        amounts = series(edition, line)
        growth[name] = amounts[year] / amounts[FILE_YEAR]
    _, returns = growth_since_2023(edition, year)
    return {name: factor / returns for name, factor in growth.items()}


def _grown(families: pd.DataFrame, growth: Mapping[str, float]) -> dict[str, np.ndarray]:
    """The incomes of ``families`` once each kind has grown by its own factor."""
    before = {name: families[name].to_numpy(dtype=float) for name in growth}
    after = {name: growth[name] * amount for name, amount in before.items()}
    couple = families["married"].to_numpy() == 1

    def on_the_return(incomes: Mapping[str, np.ndarray]) -> np.ndarray:
        others = np.sum([incomes[name] for name in KINDS], axis=0)
        return np.asarray(others + taxed_benefits(others, incomes["social_security"], couple))

    more = on_the_return(after) - on_the_return(before)
    invested = np.sum([before[name] for name in _INVESTMENT], axis=0)
    rents = families["investment_income"].to_numpy(dtype=float) - invested
    grown = {
        **after,
        "agi": families["agi"].to_numpy(dtype=float) + more,
        "investment_income": np.sum([after[name] for name in _INVESTMENT], axis=0)
        + growth["other_income"] * rents,
    }
    return grown | {
        part: growth[kind] * families[part].to_numpy(dtype=float)
        for part, kind in _PARTS.items()
        if part in families
    }


@lru_cache(maxsize=8)
def _growth(edition: str, year: int) -> Mapping[str, float]:
    from .population import load_default_population

    families = load_default_population()
    returns = families["filing_weight"].to_numpy(dtype=float)
    incomes, _ = growth_since_2023(edition, year)
    wanted = incomes * float(returns @ families["agi"].to_numpy(dtype=float))
    growth = _of_each_kind(edition, year)
    # The total is not quite proportional to the factor, because the taxed part of the benefits
    # is not. Each round leaves about a seventieth of the last one's gap.
    for _ in range(8):
        factor = wanted / float(returns @ _grown(families, growth)["agi"])
        growth |= {name: factor * growth[name] for name in KINDS}
    return MappingProxyType(growth)


def growth_by_kind(year: int) -> Mapping[str, float]:
    """How much each kind of income in the file grows from 2023 to ``year``."""
    return _growth(current_edition(), year)


def _on_pay_and_cars(families: pd.DataFrame, raised: pd.DataFrame, year: int) -> np.ndarray:
    """Tips, overtime and car loan interest in ``year``.

    ``families`` have the incomes of 2023 and ``raised`` those of ``year``.
    """
    if year not in TEMPORARY_YEARS:
        return np.zeros(len(families))
    income = np.maximum(raised["agi"].to_numpy(dtype=float), 0.0)
    of_the_claims = np.maximum(_grown(families, growth_by_kind(CLAIMS_TAX_YEAR))["agi"], 0.0)
    band = claims_band(of_the_claims, families["married"].to_numpy() == 1)
    older = families[["age_head", "age_spouse"]].to_numpy(dtype=float).max(axis=1) >= 65
    dollars = np.where(older, 0.0, raised["weight"].to_numpy(dtype=float) * income)
    shares = [
        claimed / dollars[band == number].sum()
        for number, claimed in enumerate(claimed_by_band(year))
    ]
    # The last share, for the band -1, is that of the incomes too high for these deductions.
    return np.asarray(np.where(older, 0.0, np.array([*shares, 0.0])[band] * income))


def raised_to(families: pd.DataFrame, year: int) -> pd.DataFrame:
    """``families`` of 2023 with their deductions, at the incomes and numbers of ``year``."""
    families = impute_salt_and_itemized(families)
    families = families.assign(deductions_beside=_business_deductions(families))
    incomes, returns = growth_since_2023(current_edition(), year)
    raised = families.assign(
        **_grown(families, growth_by_kind(year)),
        **{name: families[name] * incomes for name in DEDUCTIONS if name in families},
        **{name: families[name] * returns for name in WEIGHTS if name in families},
    )
    return raised.assign(
        deductions_beside=raised["deductions_beside"] + _on_pay_and_cars(families, raised, year)
    )


@lru_cache(maxsize=2)
def _households(edition: str, year: int) -> pd.DataFrame:
    from .population import load_default_population

    return raised_to(load_default_population(), year)


def households_in(year: int) -> pd.DataFrame:
    """Every family and return of the household file in ``year`` (a fresh copy on every call)."""
    return _households(current_edition(), year).copy()


def calculator_in(year: int) -> MicroTaxCalculator:
    """The household calculator on today's law of ``year``."""
    calculator = calculator_with_earned_income_credit(year)
    for name, amount in child_credit_today(year).items():
        setattr(calculator, name, amount)
    calculator.ctc_amount_under_6 = calculator.ctc_protected_amount = calculator.ctc_amount

    law = law_in(year, current_edition(), RestOfLaw.TODAY)
    joint, single, head = (
        STATUSES.index(name) for name in ("joint", "single", "head_of_household")
    )
    middle, upper = law.gains_brackets
    calculator.ltcg_thresholds_married = [0.0, middle[joint], upper[joint]]
    calculator.ltcg_thresholds_single = [0.0, middle[single], upper[single]]
    calculator.ltcg_thresholds_head = [0.0, middle[head], upper[head]]
    calculator.amt_exemption_married = law.amt_exemption[joint]
    calculator.amt_exemption_single = law.amt_exemption[single]
    calculator.amt_phaseout_threshold_married = law.amt_phaseout_floor[joint]
    calculator.amt_phaseout_threshold_single = law.amt_phaseout_floor[single]
    calculator.amt_phaseout_rate = law.amt_phaseout_rate
    calculator.amt_threshold = law.amt_upper_floor[joint]

    calculator.salt_cap = salt_cap_in_year(SaltCapBaseline.CURRENT_LAW, year)
    calculator.top_bracket_limit = TOP_BRACKET_LIMIT if law.top_bracket_limit else 0.0
    calculator.gift_floor = law.gift_floor
    calculator.gift_limits = (law.gift_limit[joint], law.gift_limit[single])
    calculator.has_senior_deduction = year in TEMPORARY_YEARS
    return calculator


__all__ = [
    "BENEFITS_PAID",
    "DEDUCTIONS",
    "FILE_YEAR",
    "KINDS",
    "WEIGHTS",
    "benefits_over_2023",
    "calculator_in",
    "growth_by_kind",
    "households_in",
    "raised_to",
]
