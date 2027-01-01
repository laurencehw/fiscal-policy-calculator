"""
The families of the household file in one year, and today's income tax of that year.

The file has the families and incomes of 2023 (:mod:`fiscal_model.microsim.population`). A table
for another year needs that year's families, incomes and law. "Who pays", the check on work, the
second estimate and Build's overlaps take all of it from here
(``planning/lanes/REVIEW_who_pays_year.md``).

**The families** (:func:`households_in`) have CBO's own people, returns and incomes of the year
(:mod:`fiscal_model.microsim.families_by_year`).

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

from ..additional_deductions import TEMPORARY_YEARS
from ..credits_current_law import calculator_with_earned_income_credit, child_credit_today
from ..edition import current_edition
from ..salt_itemizers import STATUSES, TOP_BRACKET_LIMIT, RestOfLaw, law_in
from ..tax_expenditures_core import SaltCapBaseline, salt_cap_in_year
from .engine import MicroTaxCalculator
from .families_by_year import FILE_YEAR, households_in, raised_to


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


__all__ = ["FILE_YEAR", "calculator_in", "households_in", "raised_to"]
