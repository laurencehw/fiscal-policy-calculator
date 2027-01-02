"""
State-level tax modeling for the fiscal policy calculator.

Scope (v1): Top 10 US states by population:
  CA, TX, FL, NY, PA, IL, OH, GA, NC, MI (~55% US population)

Key classes:
- StateTaxDatabase   — loads the tax parameters of 10 states for tax year 2025
- StateTaxProfile    — tax parameters for a single state/year
- FederalStateCalculator — combined federal + state tax microsimulation
- SALTInteractionResult  — result from SALT deduction cap analysis
- compute_salt_lift — cost of lifting the current-law SALT cap in one state
- TAXSIMClient       — NBER TAXSIM35 API client for validation
"""

from .calculator import FederalStateCalculator
from .database import STATE_NAMES, SUPPORTED_STATES, StateTaxDatabase, StateTaxProfile
from .salt_interaction import SALTInteractionResult, compute_salt_lift
from .validation import TAXSIMClient, ValidationReport

__all__ = [
    "STATE_NAMES",
    "SUPPORTED_STATES",
    "FederalStateCalculator",
    "SALTInteractionResult",
    "StateTaxDatabase",
    "StateTaxProfile",
    "TAXSIMClient",
    "ValidationReport",
    "compute_salt_lift",
]
