"""
The clean-energy tax credits of the 2022 law, on the Treasury's list of what each one costs.

Three archived proposals are scored here against the law before July 2025: ending all of the
credits in the Inflation Reduction Act of 2022, ending the ones for vehicles, and keeping the
credits for five more years after 2032. Two live ones are scored on today's law: ending the
credits that are left from January 2027, and a smaller step that halves the ones for clean
electricity and ends two others. The carbon tax has a module of its own, ``carbon_tax.py``.

The Treasury prints what every tax break costs in each fiscal year. Its list of November 2024 is
the last one on the law before July 2025, and it covers 2024 to 2034. A credit that nobody can
claim any more costs nothing, so ending the credits saves what the list says they cost. The list
of December 2026 has the same lines on today's law. ``scripts/build_clean_energy_credits.py``
reads both into ``data_files/energy/clean_energy_credits.csv``.

Two things are assumptions. The list ends with 2034, so 2035 takes the amounts of 2034. And the
list has one line for vehicles whose text names only the credit for new ones. It is read here as
the credits for new, used and commercial vehicles together.

Method, sources and the evidence for that reading: ``planning/lanes/REVIEW_clean_energy_credits.md``.
The two live ones: ``planning/lanes/REVIEW_clean_energy_left.md``.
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

#: The credits that somebody can still earn in this year on today's law. The deduction for commercial
#: buildings is not a credit and stays out, although buildings begun by June 2026 can still get it. On
#: the list it costs $0.4 billion in fiscal 2027 and $0.2 billion in 2028, and from 2030 it brings money in.
OPEN_IN = 2027
STILL_OPEN = (
    "electricity_by_output",
    "electricity_by_investment",
    "running_nuclear_plants",
    "clean_fuel",
    "hydrogen",
    "factories_by_output",
    "factories_by_investment",
    "stored_carbon",
)

#: The part of each credit that a smaller step ends: Tax Foundation's Option 75 of July 2026. It also
#: ends the extra amounts for certain places and the rules on wages, and one half stands for all of it.
SMALLER_STEP: dict[str, float] = {
    "electricity_by_output": 0.5,
    "electricity_by_investment": 0.5,
    "running_nuclear_plants": 0.5,
    "clean_fuel": 1.0,
    "stored_carbon": 1.0,
}

#: What the Joint Committee on Taxation says seven of these credits cost over fiscal 2027 to 2030, in
#: billions (JCX-56-26, December 2026, pp. 23-24). The eighth, for what factories invest, is one of
#: those it leaves out as too small. A check that the pages quote. It sets no score.
JOINT_COMMITTEE_2027_TO_2030: dict[str, float] = {
    "electricity_by_output": 31.9,
    "electricity_by_investment": 35.6,
    "running_nuclear_plants": 11.9,
    "clean_fuel": 33.5,
    "hydrogen": 0.5,
    "factories_by_output": 20.9,
    "stored_carbon": 11.5,
}

#: The part of its two lines for electricity that is the older credits, sections 45 and 48, for plants
#: whose building began before 2025 (the same pages). The Treasury's lines hold them too.
OLDER_ELECTRICITY_CREDITS_2027_TO_2030 = 49.7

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

#: Credits whose amounts for people come a fiscal year after the companies'. For clean fuel the
#: Treasury's lists show it. Where another credit ends, both parts fall together.
PEOPLE_A_YEAR_LATER = (*ON_PEOPLES_RETURNS, "clean_fuel")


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


def beside_the_joint_committee(parts: dict[str, float]) -> tuple[float, float, float]:
    """A step that ends a part of each credit, over fiscal 2027 to 2030, in billions of dollars.

    On the Joint Committee's list, on the Treasury's without the payments to owners who owe no tax,
    and on the Treasury's with them. The Joint Committee says for two credits, hydrogen and clean
    fuel, that it counts such payments.
    """
    both = {credit: part for credit, part in parts.items() if credit in JOINT_COMMITTEE_2027_TO_2030}
    theirs = sum(part * JOINT_COMMITTEE_2027_TO_2030[credit] for credit, part in both.items())
    costs = [(part, cost_in(credit, year, TODAYS_LAW)) for credit, part in both.items() for year in range(2027, 2031)]
    unpaid = sum(part * (cost.companies + cost.people) for part, cost in costs)
    return theirs, unpaid, unpaid + sum(part * cost.payments for part, cost in costs)


def _paid_in_quarters(credit: str, cost: Cost) -> float:
    """The part of a year's cost of which three quarters move in the fiscal year of the same number.

    Companies pay their tax in quarters, and so do people who own a business. Nine months of
    vehicle sales fall in the fiscal year. The credits for homes and the payments to owners
    without tax come with the return, a fiscal year later.
    """
    if credit == "vehicles":
        return cost.total
    return cost.companies + (0.0 if credit in PEOPLE_A_YEAR_LATER else cost.people)


def _had_ended(credit: str, first: int, law_of: str) -> bool:
    """Whether nobody could earn a credit from January 1 of ``first`` in any case."""
    if law_of == BEFORE_JULY_2025:
        return first > LAST_YEAR_PAID.get(credit, first)
    if first != OPEN_IN:
        raise ValueError(f"The credits that are left on today's law are known for {OPEN_IN}, not for {first}.")
    return credit not in STILL_OPEN


def saved_by_ending(credit: str, year: int, first: int, law_of: str = BEFORE_JULY_2025) -> float:
    """What ending a credit saves in a fiscal year, if nobody earns it from January 1 of ``first``.

    A credit that has already run out saves nothing.
    """
    if _had_ended(credit, first, law_of) or year < first:
        return 0.0
    cost = cost_in(credit, year, law_of)
    return cost.total if year > first else ESTIMATED_PAYMENT_SAME_FY_SHARE * _paid_in_quarters(credit, cost)


def still_to_come(credit: str, last: int, first: int, law_of: str = BEFORE_JULY_2025) -> float:
    """What ending a credit from ``first`` saves for tax year ``last`` in the fiscal year after it.

    A figure in calendar years has it, because it counts the credits of ten tax years whenever the
    money moves. :func:`saved_by_ending` says what arrives when.
    """
    if _had_ended(credit, first, law_of) or last < first:
        return 0.0
    this, after = cost_in(credit, last, law_of), cost_in(credit, last + 1, law_of)
    last_quarter = (1 - ESTIMATED_PAYMENT_SAME_FY_SHARE) * _paid_in_quarters(credit, this)
    return last_quarter + after.total - _paid_in_quarters(credit, after)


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
    END_WHAT_IS_LEFT = "end_what_is_left"
    HALVE_WHAT_IS_LEFT = "halve_what_is_left"


@dataclass
class ClimateEnergyPolicy(Policy):
    """Ending the clean-energy credits of the 2022 law or a part of them, or keeping them after 2032."""

    reform_type: ClimatePolicyType = ClimatePolicyType.IRA_REPEAL

    #: Nobody earns the credits from January 1 of this year. ``None`` is the first year scored.
    ended_from: int | None = None
    #: Count the credits of calendar years, as some published scores do.
    calendar_years: bool = False

    @property
    def on_todays_law(self) -> bool:
        return self.reform_type in (ClimatePolicyType.END_WHAT_IS_LEFT, ClimatePolicyType.HALVE_WHAT_IS_LEFT)

    def credits_concerned(self) -> dict[str, float]:
        """The credits that the proposal changes, each with the part of it that ends or is kept."""
        if self.reform_type is ClimatePolicyType.EV_CREDIT_CHANGE:
            return {"vehicles": 1.0}
        if self.reform_type is ClimatePolicyType.END_WHAT_IS_LEFT:
            return dict.fromkeys(STILL_OPEN, 1.0)
        if self.reform_type is ClimatePolicyType.HALVE_WHAT_IS_LEFT:
            return dict(SMALLER_STEP)
        return dict.fromkeys(CREDITS, 1.0)

    def estimate_cost_effect_for_year(self, year: int) -> float:
        """Billions of dollars in a fiscal year. Plus adds to the deficit and minus reduces it."""
        if self.reform_type is ClimatePolicyType.IRA_EXTENSION:
            return sum(cost_of_keeping(credit, year) for credit in self.credits_concerned())
        first = self.start_year if self.ended_from is None else self.ended_from
        law_of = TODAYS_LAW if self.on_todays_law else BEFORE_JULY_2025
        parts = self.credits_concerned().items()
        saved = sum(part * saved_by_ending(credit, year, first, law_of) for credit, part in parts)
        if self.calendar_years and year == self.start_year + self.duration_years - 1:
            saved += sum(part * still_to_come(credit, year, first, law_of) for credit, part in parts)
        return -saved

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


def create_end_credits_left() -> ClimateEnergyPolicy:
    """End the credits that are still open on today's law, for plants that already run as well."""
    return ClimateEnergyPolicy(
        name="End the Clean-Energy Credits That Are Left",
        description="End the eight clean-energy tax credits that are still open, from January 1, 2027.",
        policy_type=PolicyType.MANDATORY_SPENDING,
        reform_type=ClimatePolicyType.END_WHAT_IS_LEFT,
        ended_from=2027,
    )


def create_halve_credits_left() -> ClimateEnergyPolicy:
    """Halve the credits for clean electricity and end the ones for clean fuel and stored carbon."""
    return ClimateEnergyPolicy(
        name="Halve Clean-Electricity Credits",
        description=(
            "Halve the tax credits for clean electricity and nuclear plants, and end the ones for clean fuel "
            "and stored carbon, from January 1, 2027."
        ),
        policy_type=PolicyType.MANDATORY_SPENDING,
        reform_type=ClimatePolicyType.HALVE_WHAT_IS_LEFT,
        ended_from=2027,
    )


def create_extend_ira() -> ClimateEnergyPolicy:
    """Keep for five more years the credits that run out after 2032."""
    return ClimateEnergyPolicy(
        name="Extend IRA Credits (5 years)",
        description="Keep the clean-energy tax credits of the 2022 law for five more years after 2032.",
        policy_type=PolicyType.MANDATORY_SPENDING,
        reform_type=ClimatePolicyType.IRA_EXTENSION,
    )
