"""
The families of the household file in one year, and today's income tax of that year.

The file has the incomes of 2023 (:mod:`fiscal_model.microsim.population`). A table for another
year needs its families at that year's incomes, under that year's law and in that year's dollars.
"Who pays", the check on work, the second estimate and Build's overlaps take both from here
(``planning/lanes/REVIEW_who_pays_year.md``).

**The families** (:func:`households_in`). Deductions are filled in at the incomes of 2023, where
the IRS's tables are. Then every income and deduction grows with CBO's income per return, and
every weight with its number of returns, as in the scores of the pages on deductions.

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
foreign taxes. All incomes grow at one rate, though CBO expects gains to grow faster than pay.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd

from ..additional_deductions import TEMPORARY_YEARS, claimed_by_band, claims_band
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

#: The year of the file's incomes. An earlier year is worked out on this one.
FILE_YEAR = FIT_YEAR

#: The columns in dollars, which grow with incomes.
MONEY = (
    "wages",
    "wages_spouse",
    "self_employment",
    "interest_income",
    "dividend_income",
    "capital_gains",
    "retirement_income",
    "unemployment",
    "other_income",
    "investment_income",
    "social_security",
    "agi",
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


def _on_pay_and_cars(families: pd.DataFrame, year: int) -> np.ndarray:
    """Tips, overtime and car loan interest of ``families`` that are at ``year``'s incomes."""
    if year not in TEMPORARY_YEARS:
        return np.zeros(len(families))
    edition = current_edition()
    income = np.maximum(families["agi"].to_numpy(dtype=float), 0.0)
    back_to_the_claims = (
        growth_since_2023(edition, CLAIMS_TAX_YEAR)[0] / growth_since_2023(edition, year)[0]
    )
    band = claims_band(income * back_to_the_claims, families["married"].to_numpy() == 1)
    older = families[["age_head", "age_spouse"]].to_numpy(dtype=float).max(axis=1) >= 65
    dollars = np.where(older, 0.0, families["weight"].to_numpy(dtype=float) * income)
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
        **{name: families[name] * incomes for name in MONEY if name in families},
        **{name: families[name] * returns for name in WEIGHTS if name in families},
    )
    return raised.assign(
        deductions_beside=raised["deductions_beside"] + _on_pay_and_cars(raised, year)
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
    "FILE_YEAR",
    "MONEY",
    "WEIGHTS",
    "calculator_in",
    "households_in",
    "raised_to",
]
