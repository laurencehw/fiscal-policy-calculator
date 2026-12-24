"""
CBO's estimates of IRS money, set beside ``fiscal_model.enforcement``.

``SETTLING_CASES`` are the three in Table 2 of CBO's February 2024 report. They settle
the three points that report leaves open (``Reading``). ``TEST_CASES`` are six other
estimates, printed year by year, that the module was not built from. They came earlier,
when CBO used other versions of its method, so an exact match is not expected.

The plan in ``planning/lanes/REVIEW_irs_funding.md`` fixed both lists, and the limits
below, before the module was written.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from functools import cache
from itertools import product

from fiscal_model.enforcement import (
    CBO_FEB_2024,
    ENFORCEMENT,
    SERVICES,
    IRSEnforcementPolicy,
    Money,
    Reading,
    cbo_estimate,
    lasting_money,
    split_like_2022_law,
)

#: The module is used if the average gap on the six tests is no wider than this, and
#: no gap is wider than ``LARGEST_GAP``.
AVERAGE_GAP = 0.25
LARGEST_GAP = 0.50


@dataclass(frozen=True)
class FundingCase:
    """One CBO estimate. ``printed`` is its revenue total, $ billions."""

    estimate: str
    title: str
    printed: float


SETTLING_CASES = (
    FundingCase("rescind_5b", "Take back $5 billion", -5.184),
    FundingCase("rescind_20b", "Take back $20 billion", -43.609),
    FundingCase("rescind_35b", "Take back $35 billion", -89.213),
)

TEST_CASES = (
    FundingCase("add_20b", "July 2020, add $20 billion", 60.6),
    FundingCase("add_40b", "July 2020, add $40 billion", 103.1),
    FundingCase("law_2022", "September 2022, the 2022 law", 180.388),
    FundingCase("hr_23", "January 2023, H.R. 23", -185.838),
    FundingCase("sa_1226", "October 2023, S.A. 1226", -48.797),
    FundingCase("hr_6126", "November 2023, H.R. 6126", -26.786),
)

ALL_READINGS = tuple(Reading(*points) for points in product((True, False), repeat=3))


@cache
def _law_in_2023() -> Money:
    """The 2022 law's money as CBO first projected it."""
    return split_like_2022_law(cbo_estimate("law_2022")["money"])


@cache
def _law_in_2024() -> Money:
    """The same money in the February 2024 report, with 2023 from the first estimate."""
    money = lasting_money(CBO_FEB_2024)
    spent_2023 = _law_in_2023()
    for path in money.values():
        for year in [year for year in path if year < 2024]:
            del path[year]
    money[ENFORCEMENT][2023] = spent_2023[ENFORCEMENT][2023]
    money[SERVICES][2023] = spent_2023[SERVICES][2023]
    return money


def case_policy(case: FundingCase, reading: Reading) -> IRSEnforcementPolicy:
    """The estimate's money, with what the IRS had in law when CBO made it."""
    change = cbo_estimate(case.estimate)["money"]
    before: Money | None = None
    if case.estimate in {"add_20b", "add_40b", "law_2022"}:
        before = {}
    elif case.estimate == "hr_23":
        before = _law_in_2023()
    elif case.estimate in {"sa_1226", "hr_6126"}:
        before = _law_in_2024()
    return IRSEnforcementPolicy(
        name=case.title,
        description="",
        money=(
            split_like_2022_law(change)
            if case.estimate == "law_2022"
            else {ENFORCEMENT: change}
        ),
        already_in_law=before,
        edition=CBO_FEB_2024,
        reading=reading,
    )


def revenue_by_year(case: FundingCase, reading: Reading) -> dict[int, float]:
    """The calculator's revenue in the years CBO's estimate covers, $ billions."""
    policy = case_policy(case, reading)
    return {year: policy.revenue_in(year) for year in cbo_estimate(case.estimate)["revenue"]}


def gap(case: FundingCase, reading: Reading) -> float:
    """How far the calculator's total is from CBO's, as a share of CBO's."""
    return sum(revenue_by_year(case, reading).values()) / case.printed - 1.0


def average_gap(cases: Sequence[FundingCase], reading: Reading) -> float:
    return sum(abs(gap(case, reading)) for case in cases) / len(cases)


def closest_reading() -> Reading:
    """The reading with the smallest average gap on ``SETTLING_CASES``."""
    return min(ALL_READINGS, key=lambda reading: average_gap(SETTLING_CASES, reading))


def passes(reading: Reading) -> bool:
    """Whether the six tests stay inside the plan's two limits."""
    return average_gap(TEST_CASES, reading) <= AVERAGE_GAP and all(
        abs(gap(case, reading)) <= LARGEST_GAP for case in TEST_CASES
    )


__all__ = [
    "ALL_READINGS",
    "AVERAGE_GAP",
    "LARGEST_GAP",
    "SETTLING_CASES",
    "TEST_CASES",
    "FundingCase",
    "average_gap",
    "case_policy",
    "closest_reading",
    "gap",
    "passes",
    "revenue_by_year",
]
