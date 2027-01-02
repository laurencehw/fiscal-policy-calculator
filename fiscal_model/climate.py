"""
The clean-energy tax credits of the 2022 law, on the Treasury's list of what each one costs.

Three archived proposals are scored here against the law before July 2025: ending all of the
credits in the Inflation Reduction Act of 2022, ending the ones for vehicles, and keeping the
credits for five more years after 2032. The carbon tax has a module of its own,
``carbon_tax.py``.

The Treasury prints what every tax break costs in each fiscal year. Its list of November 2024 is
the last one on the law before July 2025, and it covers 2024 to 2034. A credit that nobody can
claim any more costs nothing, so ending the credits saves what the list says they cost. The list
of December 2026 has the same lines on today's law. ``scripts/build_clean_energy_credits.py``
reads both into ``data_files/energy/clean_energy_credits.csv``.

Two things are assumptions. The list ends with 2034, so 2035 takes the amounts of 2034. And the
list has one line for vehicles whose text names only the credit for new ones. It is read here as
the credits for new, used and commercial vehicles together.

Method, sources and the evidence for that reading: ``planning/lanes/REVIEW_clean_energy_credits.md``.
"""

from __future__ import annotations

import csv
from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

from .corporate import ESTIMATED_PAYMENT_SAME_FY_SHARE
from .policies import Policy, PolicyType

_FILE = Path(__file__).resolve().parent / "data_files" / "energy" / "clean_energy_credits.csv"

#: The two lists in the file, by the law they rest on.
BEFORE_JULY_2025 = "july_2024"
TODAYS_LAW = "july_2026"

#: Every credit or deduction that the 2022 law created, extended or changed, with its section of
#: the Internal Revenue Code.
CREDITS: dict[str, str] = {
    "electricity_by_output": "45 and 45Y",
    "electricity_by_investment": "48 and 48E",
    "running_nuclear_plants": "45U",
    "clean_fuel": "45Z",
    "hydrogen": "45V",
    "vehicles": "30D, 25E and 45W",
    "charging_stations": "30C",
    "commercial_buildings": "179D",
    "new_homes": "45L",
    "existing_homes": "25C",
    "home_power": "25D",
    "factories_by_investment": "48C",
    "factories_by_output": "45X",
    "stored_carbon": "45Q",
}

#: The last calendar year in which the 2022 law pays a credit, for the credits that it ends. The one
#: for what factories make shrinks before that, to 75% of its full size in 2030, 50% in 2031 and 25%
#: in 2032. The one for solar panels and the like on homes falls from 30% of the cost to 26% in 2033
#: and 22% in 2034. The others have no such year. The credits for electricity run on until power
#: plants emit a quarter of what they did in 2022. The ones for hydrogen and stored carbon go to
#: plants whose building starts before 2033, and are then paid for 10 and 12 years.
LAST_YEAR_PAID: dict[str, int] = {
    "clean_fuel": 2027,
    "running_nuclear_plants": 2032,
    "vehicles": 2032,
    "charging_stations": 2032,
    "new_homes": 2032,
    "existing_homes": 2032,
    "home_power": 2034,
    "factories_by_output": 2032,
}

#: The extension keeps for five more years what runs out after this year.
LAST_YEAR = 2032
YEARS_KEPT = 5
END_AFTER_THE_LAST_YEAR = tuple(credit for credit, last in LAST_YEAR_PAID.items() if last >= LAST_YEAR)

#: Credits that people claim on the return they file the year after.
ON_PEOPLES_RETURNS = ("existing_homes", "home_power")


class Cost(NamedTuple):
    """What one credit costs in one fiscal year, in billions of dollars."""

    companies: float
    people: float
    payments: float

    @property
    def total(self) -> float:
        return self.companies + self.people + self.payments


@lru_cache(maxsize=1)
def _costs() -> dict[tuple[str, str, int], Cost]:
    with _FILE.open(encoding="utf-8") as handle:
        rows = csv.DictReader(line for line in handle if not line.startswith("#"))
        return {
            (row["law_of"], row["credit"], int(row["fiscal_year"])): Cost(
                float(row["companies"]) / 1000, float(row["people"]) / 1000, float(row["payments"]) / 1000
            )
            for row in rows
        }


@lru_cache(maxsize=2)
def years_of(law_of: str) -> tuple[int, int]:
    """First and last fiscal year of a list."""
    years = [year for law, _credit, year in _costs() if law == law_of]
    return min(years), max(years)


def cost_in(credit: str, year: int, law_of: str = BEFORE_JULY_2025) -> Cost:
    """What a credit costs in a fiscal year. After the list's last year it costs the same again."""
    first, last = years_of(law_of)
    if year < first:
        law = law_of.replace("_", " ").capitalize()
        raise ValueError(f"The Treasury's list on the law of {law} begins with fiscal {first}, not {year}.")
    return _costs()[law_of, credit, min(year, last)]


def cost_of_all(years: Iterable[int], law_of: str = BEFORE_JULY_2025) -> float:
    """What all of the credits cost over some fiscal years, in billions of dollars."""
    return sum(cost_in(credit, year, law_of).total for year in years for credit in CREDITS)


def saved_by_ending(credit: str, year: int, first: int) -> float:
    """What ending a credit saves in a fiscal year, if nobody earns it from January 1 of ``first``.

    Companies pay three quarters of a year's tax in the fiscal year of the same number, and nine
    months of vehicle sales fall in it. The credits on people's own returns and the payments to
    owners without tax come with the return, a fiscal year later. A credit that has already run
    out saves nothing.
    """
    if year < first or first > LAST_YEAR_PAID.get(credit, first):
        return 0.0
    cost = cost_in(credit, year)
    if year > first:
        return cost.total
    return ESTIMATED_PAYMENT_SAME_FY_SHARE * (cost.total if credit == "vehicles" else cost.companies)


def cost_of_keeping(credit: str, year: int) -> float:
    """What a credit would cost more in a fiscal year if it were kept for five years after 2032.

    That is what its line has lost since fiscal 2032, or since 2033 for a credit that people claim
    on their returns. So the credit for what factories make is kept at its small size of 2032.
    """
    if credit not in END_AFTER_THE_LAST_YEAR or not LAST_YEAR < year <= LAST_YEAR + YEARS_KEPT:
        return 0.0
    kept = cost_in(credit, LAST_YEAR).total
    if credit in ON_PEOPLES_RETURNS:
        kept = max(kept, cost_in(credit, LAST_YEAR + 1).total)
    return max(0.0, kept - cost_in(credit, year).total)


class ClimatePolicyType(Enum):
    IRA_REPEAL = "ira_repeal"
    IRA_EXTENSION = "ira_extension"
    EV_CREDIT_CHANGE = "ev_credit_change"


@dataclass
class ClimateEnergyPolicy(Policy):
    """Ending the clean-energy credits of the 2022 law, or keeping them after 2032."""

    reform_type: ClimatePolicyType = ClimatePolicyType.IRA_REPEAL

    #: Nobody earns the credits from January 1 of this year. ``None`` is the first year scored.
    ended_from: int | None = None

    def credits_concerned(self) -> tuple[str, ...]:
        if self.reform_type is ClimatePolicyType.EV_CREDIT_CHANGE:
            return ("vehicles",)
        return tuple(CREDITS)

    def estimate_cost_effect_for_year(self, year: int) -> float:
        """Billions of dollars in a fiscal year. Plus adds to the deficit and minus reduces it."""
        if self.reform_type is ClimatePolicyType.IRA_EXTENSION:
            return sum(cost_of_keeping(credit, year) for credit in self.credits_concerned())
        first = self.start_year if self.ended_from is None else self.ended_from
        return -sum(saved_by_ending(credit, year, first) for credit in self.credits_concerned())

    def estimate_cost_effect(self, baseline_cost: float = 0.0) -> float:
        """The average over the policy's years, for a caller that wants one yearly amount."""
        years = range(self.start_year, self.start_year + self.duration_years)
        return sum(self.estimate_cost_effect_for_year(year) for year in years) / len(years)


def create_repeal_ira_credits() -> ClimateEnergyPolicy:
    """End all of the credits for everybody, plants that already run included."""
    return ClimateEnergyPolicy(
        name="Repeal IRA Clean Energy Credits",
        description="End all of the clean-energy tax credits in the Inflation Reduction Act of 2022.",
        policy_type=PolicyType.MANDATORY_SPENDING,
        reform_type=ClimatePolicyType.IRA_REPEAL,
    )


def create_repeal_ev_credits() -> ClimateEnergyPolicy:
    """End the credits for new, used and commercial clean vehicles."""
    return ClimateEnergyPolicy(
        name="Repeal EV Tax Credits",
        description="End the tax credits for new, used and commercial clean vehicles.",
        policy_type=PolicyType.MANDATORY_SPENDING,
        reform_type=ClimatePolicyType.EV_CREDIT_CHANGE,
    )


def create_extend_ira() -> ClimateEnergyPolicy:
    """Keep for five more years the credits that run out after 2032."""
    return ClimateEnergyPolicy(
        name="Extend IRA Credits (5 years)",
        description="Keep the clean-energy tax credits of the 2022 law for five more years after 2032.",
        policy_type=PolicyType.MANDATORY_SPENDING,
        reform_type=ClimatePolicyType.IRA_EXTENSION,
    )
