"""
State tax parameter database for the top 10 US states by population.

The tax parameters are those of tax year 2025, and the median incomes are the Census
Bureau's for 2025: ``state_tables_2025.provenance.json`` names every document. How many
returns deducted state and local taxes, and how much those had paid, come from the IRS's
state tables for 2022 (``soi_state_salt_ty2022.csv``).
Covers: CA, TX, FL, NY, PA, IL, OH, GA, NC, MI (~55% of US population).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

_DATA_DIR = Path(__file__).parent.parent.parent / "data_files" / "state_taxes"

# Canonical display names for supported states
STATE_NAMES: dict[str, str] = {
    "CA": "California",
    "TX": "Texas",
    "FL": "Florida",
    "NY": "New York",
    "PA": "Pennsylvania",
    "IL": "Illinois",
    "OH": "Ohio",
    "GA": "Georgia",
    "NC": "North Carolina",
    "MI": "Michigan",
}

SUPPORTED_STATES: list[str] = list(STATE_NAMES.keys())


@dataclass
class StateTaxProfile:
    """Tax parameters for a single state, single year."""

    state: str
    year: int

    # Income tax presence / structure
    has_income_tax: bool
    flat_rate: float | None          # For flat-tax states (PA, IL, GA, NC, MI, OH top)
    top_rate: float                  # Highest marginal rate (0 for no-income-tax states)

    # Brackets and rates (empty for flat-rate and no-income-tax states)
    brackets_single: list[float] = field(default_factory=list)
    rates_single: list[float] = field(default_factory=list)
    brackets_mfj: list[float] = field(default_factory=list)
    rates_mfj: list[float] = field(default_factory=list)

    # Deductions / exemptions
    std_ded_single: float = 0.0
    std_ded_married: float = 0.0
    personal_exemption_single: float = 0.0
    personal_exemption_married: float = 0.0
    # Income above which the exemption is lost (Illinois)
    exemption_ends_above_single: float = float("inf")
    exemption_ends_above_married: float = float("inf")
    # An exemption given as a credit against the tax (California)
    exemption_credit_single: float = 0.0
    exemption_credit_married: float = 0.0
    # An amount owed by everybody whose taxable income passes a limit (Ohio)
    fixed_amount: float = 0.0
    fixed_amount_above: float = 0.0

    # Conformity flags
    allows_federal_deduction: bool = False  # Some states allow deducting federal taxes
    conforms_to_federal_agi: bool = True    # Most states start from federal AGI

    # Returns with a deduction for state and local taxes in 2022, as a share of all
    # returns, and what each of them had paid on average, before the limit
    salt_deduction_share: float = 0.0
    salt_paid_per_deduction: float = 0.0

    # Census Bureau, 2025
    median_household_income: float = 0.0

    # Notes
    notes: str = ""

    def calculate_state_tax(self, agi: float, married: bool = False) -> float:
        """The state's income tax on one return."""
        return float(self.tax_on([agi], [married])[0])

    def tax_on(self, agi, married) -> np.ndarray:
        """The state's income tax on many returns: their incomes, and which are couples.

        Taxable income is the income less the larger of the state's deduction and its
        exemption. A flat rate or the brackets apply to it, then a fixed amount is added
        and a credit taken off where the state has them.
        """
        income = np.asarray(agi, dtype=float)
        couple = np.asarray(married).astype(bool)
        if not self.has_income_tax:
            return np.zeros(len(income))

        exemption = np.where(
            couple, self.personal_exemption_married, self.personal_exemption_single
        )
        limit = np.where(
            couple, self.exemption_ends_above_married, self.exemption_ends_above_single
        )
        exemption = np.where(income > limit, 0.0, exemption)
        deduction = np.where(couple, self.std_ded_married, self.std_ded_single)
        taxable = np.maximum(0.0, income - np.maximum(deduction, exemption))

        if self.flat_rate is not None:
            tax = taxable * self.flat_rate
        else:
            tax = np.where(
                couple,
                _tax_in_brackets(taxable, self.brackets_mfj, self.rates_mfj),
                _tax_in_brackets(taxable, self.brackets_single, self.rates_single),
            )
        tax = tax + np.where(taxable > self.fixed_amount_above, self.fixed_amount, 0.0)
        credit = np.where(couple, self.exemption_credit_married, self.exemption_credit_single)
        return np.maximum(0.0, tax - credit)

    def effective_state_rate(self, agi: float, married: bool = False) -> float:
        """Return effective state tax rate = state_tax / AGI."""
        if agi <= 0:
            return 0.0
        return self.calculate_state_tax(agi, married) / agi


class StateTaxDatabase:
    """
    Loads and queries state tax parameter data for the top 10 US states.

    Usage::

        db = StateTaxDatabase(year=2025)
        ca = db.get_state("CA")
        print(ca.top_rate)          # 0.133
        print(ca.calculate_state_tax(500_000))  # ~$50k
    """

    def __init__(self, year: int = 2025):
        self.year = year
        self._data: dict[str, StateTaxProfile] = self._load()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_state(self, state: str) -> StateTaxProfile:
        """Return profile for the given 2-letter state code."""
        code = state.upper()
        if code not in self._data:
            supported = ", ".join(SUPPORTED_STATES)
            raise KeyError(
                f"State '{code}' not in database. Supported states: {supported}"
            )
        return self._data[code]

    def get_all_states(self) -> dict[str, StateTaxProfile]:
        """Return all loaded state profiles."""
        return dict(self._data)

    def get_no_income_tax_states(self) -> list[str]:
        """Return list of states with no income tax."""
        return [s for s, p in self._data.items() if not p.has_income_tax]

    def get_income_tax_states(self) -> list[str]:
        """Return list of states with an income tax."""
        return [s for s, p in self._data.items() if p.has_income_tax]

    def compare_top_rates(self) -> dict[str, float]:
        """Return top marginal rate for each state (sorted descending)."""
        rates = {s: p.top_rate for s, p in self._data.items()}
        return dict(sorted(rates.items(), key=lambda x: -x[1]))

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _load(self) -> dict[str, StateTaxProfile]:
        rates_df = pd.read_csv(_DATA_DIR / "state_tax_rates_2025.csv")
        incomes = pd.read_csv(_DATA_DIR / "state_salt_rates.csv").set_index("state")
        claims = (
            pd.read_csv(_DATA_DIR / "soi_state_salt_ty2022.csv")
            .groupby("state")[["returns", "salt_returns", "salt_amount"]]
            .sum()
        )

        result: dict[str, StateTaxProfile] = {}
        for _, row in rates_df.iterrows():
            state = str(row["state"]).strip()

            # Parse JSON bracket arrays
            brackets_s = _parse_json_list(row.get("brackets_single_json", "[]"))
            rates_s = _parse_json_list(row.get("rates_single_json", "[]"))
            brackets_mfj = _parse_json_list(row.get("brackets_mfj_json", "[]"))
            rates_mfj = _parse_json_list(row.get("rates_mfj_json", "[]"))

            flat_raw = row.get("flat_rate")
            flat_rate = (
                float(flat_raw)
                if (flat_raw is not None and str(flat_raw).strip() != "" and float(flat_raw) > 0)
                else None
            )

            claimed = claims.loc[state]

            profile = StateTaxProfile(
                state=state,
                year=self.year,
                has_income_tax=bool(row["has_income_tax"]),
                flat_rate=flat_rate,
                top_rate=float(row["top_rate"]),
                brackets_single=brackets_s,
                rates_single=rates_s,
                brackets_mfj=brackets_mfj,
                rates_mfj=rates_mfj,
                std_ded_single=float(row.get("std_ded_single", 0) or 0),
                std_ded_married=float(row.get("std_ded_married", 0) or 0),
                personal_exemption_single=float(row.get("personal_exemption_single", 0) or 0),
                personal_exemption_married=float(row.get("personal_exemption_married", 0) or 0),
                exemption_ends_above_single=_limit(row["exemption_ends_above_single"]),
                exemption_ends_above_married=_limit(row["exemption_ends_above_married"]),
                exemption_credit_single=float(row["exemption_credit_single"]),
                exemption_credit_married=float(row["exemption_credit_married"]),
                fixed_amount=float(row["fixed_amount"]),
                fixed_amount_above=float(row["fixed_amount_above"]),
                allows_federal_deduction=bool(row.get("allows_federal_deduction", False)),
                conforms_to_federal_agi=bool(row.get("conforms_to_federal_agi", True)),
                salt_deduction_share=float(claimed["salt_returns"] / claimed["returns"]),
                # The IRS prints amounts in thousands of dollars.
                salt_paid_per_deduction=float(
                    1_000 * claimed["salt_amount"] / claimed["salt_returns"]
                ),
                median_household_income=float(incomes.loc[state, "median_household_income"]),
                notes=str(row.get("notes", "") or ""),
            )
            result[state] = profile

        return result


def _tax_in_brackets(taxable: np.ndarray, starts: list[float], rates: list[float]) -> np.ndarray:
    """Tax on each amount of taxable income, with the rates that begin at ``starts``."""
    tax = np.zeros(len(taxable))
    ends = [*starts[1:], np.inf]
    for start, end, rate in zip(starts, ends, rates, strict=True):
        tax += np.clip(taxable - start, 0.0, end - start) * rate
    return tax


def _limit(value) -> float:
    """An income limit, or infinity where the cell is empty."""
    return float("inf") if pd.isna(value) else float(value)


def _parse_json_list(value) -> list[float]:
    """Parse a JSON array string into a list of floats. Returns [] on failure."""
    try:
        if not value or str(value).strip() in ("", "[]"):
            return []
        parsed = json.loads(str(value))
        return [float(x) for x in parsed]
    except (json.JSONDecodeError, ValueError, TypeError):
        return []
