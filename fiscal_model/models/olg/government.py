"""
The government's budget, and the tax on wages that balances it.

Each year the government buys goods, pays Social Security benefits and pays interest on its
debt. It collects a tax on capital income, the payroll tax and a general tax on wages. The
debt per worker, adjusted for the growth of wages, stays at the level it started from. New
borrowing is then worth the growth of the economy times the debt, and taxes cover the rest:

    revenue = purchases + benefits + debt · (1 + r − growth factor)

The general tax on wages is the one that adjusts. Hours of work are fixed by age, so a
higher payroll tax lowers the general tax by the same amount and changes nothing else. The
general tax can go below zero, which gives part of the payroll tax back.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .firm import factor_prices, output
from .parameters import FiscalSettings, OLGParameters


@dataclass(frozen=True)
class Economy:
    """
    Production, prices and the budget, for one capital stock or for each of several.

    Amounts are for every person aged 21, with the growth of wages taken out.
    """

    settings: FiscalSettings
    capital: np.ndarray
    output: np.ndarray
    interest_rate: np.ndarray
    wage: np.ndarray
    debt: np.ndarray
    purchases: np.ndarray
    #: What one retired person receives, and what all of them do.
    benefit: np.ndarray
    benefits_paid: np.ndarray
    revenue: np.ndarray
    #: The general tax on wages, payroll tax not included.
    wage_tax: np.ndarray

    @property
    def gross_return(self) -> np.ndarray:
        """One plus the return on savings after the tax on capital income."""
        return 1.0 + self.interest_rate * (1.0 - self.settings.capital_tax)

    @property
    def wage_tax_total(self) -> np.ndarray:
        """Both taxes on wages: the general one and the payroll tax."""
        return self.wage_tax + self.settings.payroll_tax


def economy_at(params: OLGParameters, settings: FiscalSettings, capital, debt=None) -> Economy:
    """
    Prices, the budget and the tax on wages that balances it, for a capital stock.

    ``capital`` can be a number or an array. ``debt`` is the debt that the budget holds on to.
    ``None`` takes ``initial_debt_gdp`` times the output that the capital stock produces,
    which is how the starting point is found.
    """
    capital = np.asarray(capital, dtype=float)
    interest_rate, wage = factor_prices(capital, params.labor, params.alpha, params.delta, params.tfp)
    produced = output(capital, params.labor, params.alpha, params.tfp)
    if debt is None:
        debt = params.initial_debt_gdp * produced
    else:
        debt = np.full_like(produced, float(debt))

    purchases = params.gov_spending_gdp * produced
    benefit = settings.replacement_rate * wage
    benefits_paid = benefit * params.retirees
    revenue = purchases + benefits_paid + debt * (1.0 + interest_rate - params.growth_factor)

    # Households hold the capital stock and the debt, and the tax falls on what both earn.
    from_capital = settings.capital_tax * interest_rate * (capital + debt)
    wage_tax = (revenue - from_capital) / (wage * params.labor) - settings.payroll_tax

    return Economy(
        settings=settings,
        capital=capital,
        output=produced,
        interest_rate=interest_rate,
        wage=wage,
        debt=debt,
        purchases=purchases,
        benefit=benefit,
        benefits_paid=benefits_paid,
        revenue=revenue,
        wage_tax=wage_tax,
    )
