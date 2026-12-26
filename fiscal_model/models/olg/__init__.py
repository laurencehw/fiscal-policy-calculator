"""
The generational model: 55 generations, ages 21 to 75, that work, save and retire.

Quick start
-----------
    from fiscal_model.models.olg import OLGModel

    # The tax on capital income goes from 30% to 35%.
    result = OLGModel().analyze_policy({"tau_k": 0.35}, policy_name="Capital tax at 35%")
    print(result.summary())

Modules
-------
parameters.py               the inputs, and where each comes from
calibration.py              the discount factor, set so that capital is 3.0 times GDP
firm.py                     what capital and work produce, and what each is paid
government.py               the budget, and the tax on wages that balances it
household.py                what each generation spends and saves
solver.py                   the long run, and the path to it
generational_accounting.py  taxes less benefits by age
model.py                    all of it in one object
pwbm_model.py               the model behind the interface of the macro models
simple.py                   a separate two-parameter model for the classroom
"""

from .calibration import calibrate_beta
from .firm import factor_prices, output
from .generational_accounting import GenerationalAccounts, generational_accounts
from .model import OLGModel, OLGPolicyResult
from .parameters import FiscalSettings, OLGParameters
from .pwbm_model import OLGMacroResult, PWBMModel
from .simple import OLGParams, OLGResult, SimpleOLGModel
from .solver import NoLongRunError, OLGSolver, SteadyState, TransitionPath

__all__ = [
    "FiscalSettings",
    "GenerationalAccounts",
    "NoLongRunError",
    "OLGMacroResult",
    "OLGModel",
    "OLGParameters",
    "OLGParams",
    "OLGPolicyResult",
    "OLGResult",
    "OLGSolver",
    "PWBMModel",
    "SimpleOLGModel",
    "SteadyState",
    "TransitionPath",
    "calibrate_beta",
    "factor_prices",
    "generational_accounts",
    "output",
]
