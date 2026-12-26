"""
Setting the discount factor so that the model starts from the capital stock of the U.S.

It is the one input that is set to a target. The capital stock is 3.0 times GDP: the net
stock of private and government fixed assets in BEA's accounts, housing included, was 3.0
times GDP in 2015 to 2019 and 3.1 times in 2024. The Penn Wharton Budget Model aims at 3.0
as well.

At that capital stock every price is known, because the firm sets them, and so is the tax on
wages, because the budget sets it. What is left to find is how much people have to care
about later years to want to hold the capital stock and the government's debt.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from .parameters import OLGParameters
from .solver import OLGSolver

#: Discount factors that are searched.
_LOWEST, _HIGHEST = 0.5, 2.0


def calibrate_beta(params: OLGParameters, target_ky_ratio: float = 3.0) -> float:
    """
    The discount factor at which the capital stock is ``target_ky_ratio`` times GDP.

    ``OLGParameters.beta`` is this value for the default inputs, rounded. Call it again
    after changing any other input, or the starting point moves away from the target.

    Raises ``ValueError`` when no discount factor in the range reaches the target.
    """
    capital = params.labor * (target_ky_ratio * params.tfp) ** (1.0 / (1.0 - params.alpha))

    def unmet_savings(beta: float) -> float:
        solver = OLGSolver(replace(params, beta=beta))
        return float(solver.unmet_savings(params.settings, np.array([capital]))[0])

    low, high = _LOWEST, _HIGHEST
    # People save more the more they care about later years. NaN fails both comparisons.
    if not (unmet_savings(low) < 0 < unmet_savings(high)):
        raise ValueError(
            f"No discount factor from {_LOWEST} to {_HIGHEST} makes the capital stock "
            f"{target_ky_ratio:g} times GDP."
        )
    for _ in range(60):
        middle = 0.5 * (low + high)
        if unmet_savings(middle) < 0:
            low = middle
        else:
            high = middle
    return 0.5 * (low + high)
