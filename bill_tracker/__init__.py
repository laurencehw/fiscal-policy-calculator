"""
Real-Time Bill Tracker for the Fiscal Policy Calculator.

Connects to congress.gov and the calculator's scoring pipeline. CBO's amounts
come from a list read by hand in CBO's own documents (``cbo_list``).

Pipeline:
  Congress.gov API → BillIngestor → ProvisionMapper (LLM) → AutoScorer → BillDatabase
  cbo_estimates_read.csv → cbo_list.load_estimates → BillDatabase's queries and the site's export
"""

from .auto_scorer import AutoScorer, BillScore
from .cbo_list import CboEstimate, load_estimates
from .database import BillDatabase
from .freshness import FreshnessStatus, check_freshness
from .ingestor import BillIngestor, BillMetadata
from .provision_mapper import MappingResult, ProvisionMapper

__all__ = [
    "AutoScorer",
    "BillDatabase",
    "BillIngestor",
    "BillMetadata",
    "BillScore",
    "CboEstimate",
    "FreshnessStatus",
    "MappingResult",
    "ProvisionMapper",
    "check_freshness",
    "load_estimates",
]
