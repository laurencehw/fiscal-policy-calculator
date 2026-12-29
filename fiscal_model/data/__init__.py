"""
Data loaders for fiscal model inputs.
"""

from .capital_gains import CapitalGainsBaseline
from .fred_data import FREDData
from .irs_soi import IRSSOIData, TaxBracketData

__all__ = [
    "CapitalGainsBaseline",
    "FREDData",
    "IRSSOIData",
    "TaxBracketData",
]
