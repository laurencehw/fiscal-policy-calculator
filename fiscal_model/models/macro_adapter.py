"""
Macro Model Adapter Interface

Stable import facade for macroeconomic model adapters.
"""

from .macro_adapter_conversion import policy_to_scenario
from .macro_adapter_core import (
    FiscalClosureType,
    MacroModelAdapter,
    MacroResult,
    MacroScenario,
    MonetaryPolicyRule,
)
from .macro_adapter_frbus import FRBUSAdapter
from .macro_adapter_published import PublishedResponsesAdapter
from .macro_adapter_simple import SimpleMultiplierAdapter

__all__ = [
    "FRBUSAdapter",
    "FiscalClosureType",
    "MacroModelAdapter",
    "MacroResult",
    "MacroScenario",
    "MonetaryPolicyRule",
    "PublishedResponsesAdapter",
    "SimpleMultiplierAdapter",
    "policy_to_scenario",
]
