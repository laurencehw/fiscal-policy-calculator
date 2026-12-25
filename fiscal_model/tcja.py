"""
Extending the 2017 tax law (TCJA) past 2025, at the costs CBO and JCT published.

The calculator does not work these costs out. In May 2024 CBO published what
extending each part of the law would cost, as estimated by the staff of the
Joint Committee on Taxation. This module repeats those amounts by part and by
fiscal year::

    cost(part, t)   = individual(t) x share(part, t)      seven named parts
    cost(other, t)  = individual(t) - the seven named parts
    cost(estate, t) = estate(t)

* ``individual`` and ``estate``: the added primary deficit in fiscal years 2025
  to 2034, CBO publication 60114, Table 2.
* ``share``: a straight line in the year for each part, set so that the part's
  totals for 2025-2029 and 2025-2034 are the ones CRS R48286 prints.
* After 2034 both paths go on growing at their 2031-2034 average rate, and each
  share stays where it was in 2034.

Extending the law without its SALT cap adds the Penn Wharton Budget Model's
yearly cost of ending the cap (:func:`salt_cap_lift_cost`), because CBO and CRS
print only one net figure for all the changes to itemized deductions.

Two things the $4.6 trillion usually quoted for this law includes are left out:
$605 billion of interest on the added debt, which no other score here counts,
and $550 billion of business provisions, which the calculator does not extend.

People's responses are already in the published amounts, so there is no separate
behavioral offset. Comparing these scores with a published estimate says nothing
about the calculator's accuracy, and the validation rows are labeled that way.
See ``planning/lanes/REVIEW_tcja_extension_scope.md`` and, for the SALT cap,
``planning/lanes/REVIEW_older_figures.md``.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from .policies import PolicyType, TaxPolicy

DATA_DIR = Path(__file__).parent / "data_files" / "tcja"

FIRST_PUBLISHED_YEAR = 2025
LAST_PUBLISHED_YEAR = 2034
#: The last year of the first total CRS prints for each part.
FIRST_TOTAL_ENDS = 2029
#: After 2034 a path grows at its average rate since this year.
GROWTH_MEASURED_FROM = 2031
#: The first year the expiring provisions would be gone.
FIRST_EXPIRED_YEAR = 2026


@dataclass(frozen=True)
class TCJAPart:
    """One part of the law and the policy switch that extends it."""

    key: str
    switch: str
    name: str
    description: str


TCJA_PARTS: tuple[TCJAPart, ...] = (
    TCJAPart(
        "rate_cuts",
        "extend_rate_cuts",
        "Individual rate cuts",
        "Rates of 10, 12, 22, 24, 32, 35 and 37 percent instead of 10, 15, 25, 28, 33, 35 "
        "and 39.6 percent",
    ),
    TCJAPart(
        "standard_deduction",
        "extend_standard_deduction",
        "Larger standard deduction",
        "A standard deduction nearly twice its earlier size",
    ),
    TCJAPart(
        "exemption_elimination",
        "keep_exemption_elimination",
        "No personal exemptions",
        "The end of the deduction for each person on a return, which raises revenue",
    ),
    TCJAPart(
        "itemized_limits",
        "keep_itemized_limits",
        "Limits on itemized deductions",
        "The $10,000 cap on state and local tax deductions and the law's smaller changes to "
        "other itemized deductions, which together raise revenue",
    ),
    TCJAPart(
        "ctc_expansion",
        "extend_ctc_expansion",
        "Larger child tax credit",
        "A credit of $2,000 per child instead of $1,000, and $500 for other dependents",
    ),
    TCJAPart(
        "passthrough_deduction",
        "extend_passthrough_deduction",
        "Business income deduction",
        "A 20 percent deduction for income from businesses taxed on their owners' returns "
        "(section 199A)",
    ),
    TCJAPart(
        "estate_exemption",
        "extend_estate_exemption",
        "Larger estate tax exemption",
        "An estate and gift tax exemption twice its earlier size",
    ),
    TCJAPart(
        "amt_relief",
        "extend_amt_relief",
        "Larger AMT exemption",
        "Higher exemptions and phase-out thresholds for the alternative minimum tax",
    ),
    TCJAPart(
        "other_provisions",
        "extend_other_provisions",
        "Other individual provisions",
        "The rest of CBO's individual total after the parts CRS lists",
    ),
)

ESTATE_PART = "estate_exemption"
REMAINDER_PART = "other_provisions"
#: Not a part of the law: what it costs to extend the law without its SALT cap.
SALT_CAP_LIFTED = "salt_cap_lifted"


def _rows(name: str) -> list[dict[str, str]]:
    with (DATA_DIR / name).open(encoding="utf-8") as fh:
        return list(csv.DictReader(line for line in fh if not line.startswith("#")))


@cache
def _published_path(provision: str) -> dict[int, float]:
    """CBO's added primary deficit by fiscal year for one provision."""
    for row in _rows("cbo_60114_table2.csv"):
        if row["provision"] == provision and row["measure"] == "primary_deficit":
            years = range(FIRST_PUBLISHED_YEAR, LAST_PUBLISHED_YEAR + 1)
            return {year: float(row[f"fy{year}"]) for year in years}
    raise KeyError(provision)


@cache
def _published_totals() -> dict[str, tuple[float, float]]:
    """CRS's 2025-2029 and 2025-2034 totals for the parts of the individual path."""
    return {
        row["part"]: (float(row["fy2025_2029"]), float(row["fy2025_2034"]))
        for row in _rows("crs_r48286_table1.csv")
        if row["part"] and row["part"] != ESTATE_PART
    }


@cache
def _salt_cap_path(baseline: str) -> dict[int, float]:
    """Penn Wharton's cost of ending the SALT cap by fiscal year, on one starting law."""
    for row in _rows("pwbm_salt_cap_2024.csv"):
        if row["baseline"] == baseline:
            return {
                int(column.removeprefix("fy")): float(value)
                for column, value in row.items()
                if column.startswith("fy") and value
            }
    raise KeyError(baseline)


def _extended(path: dict[int, float], year: int) -> float:
    """``path`` in ``year``, growing after 2034 at its 2031-2034 average rate."""
    if year < FIRST_PUBLISHED_YEAR:
        return 0.0
    if year <= LAST_PUBLISHED_YEAR:
        return path[year]
    span = LAST_PUBLISHED_YEAR - GROWTH_MEASURED_FROM
    growth = (path[LAST_PUBLISHED_YEAR] / path[GROWTH_MEASURED_FROM]) ** (1 / span)
    return path[LAST_PUBLISHED_YEAR] * growth ** (year - LAST_PUBLISHED_YEAR)


def _path(provision: str, year: int) -> float:
    return _extended(_published_path(provision), year)


@cache
def _share_line(part: str) -> tuple[float, float]:
    """``(a, b)`` of ``share(t) = a + b * (t - 2025)`` for one part.

    Two published totals fix the two numbers.
    """
    path = _published_path("individual")
    first_total, full_total = _published_totals()[part]

    def sums(last: int) -> tuple[float, float]:
        years = range(FIRST_PUBLISHED_YEAR, last + 1)
        return (
            sum(path[year] for year in years),
            sum(path[year] * (year - FIRST_PUBLISHED_YEAR) for year in years),
        )

    level_1, slope_1 = sums(FIRST_TOTAL_ENDS)
    level_2, slope_2 = sums(LAST_PUBLISHED_YEAR)
    determinant = level_1 * slope_2 - level_2 * slope_1
    return (
        (first_total * slope_2 - full_total * slope_1) / determinant,
        (level_1 * full_total - level_2 * first_total) / determinant,
    )


def part_cost(part: str, year: int) -> float:
    """What extending ``part`` adds to the deficit in fiscal ``year``, $ billions."""
    if part == ESTATE_PART:
        return _path("estate", year)
    total = _path("individual", year)
    if part == REMAINDER_PART:
        return total - sum(part_cost(named, year) for named in _published_totals())
    level, slope = _share_line(part)
    return total * (level + slope * (min(year, LAST_PUBLISHED_YEAR) - FIRST_PUBLISHED_YEAR))


def salt_cap_lift_cost(year: int) -> float:
    """What dropping a permanent $10,000 SALT cap adds to the deficit, $ billions.

    Penn Wharton's estimate against an extended 2017 law. Its repeal starts with
    2025 incomes and the extension here with 2026 incomes, so the first year
    leaves out what the cap on 2025 incomes would still have raised, which its
    other table prints.
    """
    if year < FIRST_EXPIRED_YEAR:
        return 0.0
    cost = _extended(_salt_cap_path("extended_law"), year)
    if year == FIRST_EXPIRED_YEAR:
        cost -= _salt_cap_path("expiring_law")[year]
    return cost


@dataclass
class TCJAExtensionPolicy(TaxPolicy):
    """Extend the expiring provisions of the 2017 tax law, in whole or in part.

    A cost relative to a law under which they expire after 2025. The amounts
    belong to fiscal years, so ``start_year`` only says when they begin to
    count.
    """

    extend_rate_cuts: bool = True
    extend_standard_deduction: bool = True
    #: True keeps personal exemptions at zero, which raises revenue.
    keep_exemption_elimination: bool = True
    #: The law's changes to itemized deductions, mostly the $10,000 SALT cap.
    keep_itemized_limits: bool = True
    #: False drops the SALT cap and keeps the other limits. It changes nothing
    #: when ``keep_itemized_limits`` is False, because the cap is gone already.
    keep_salt_cap: bool = True
    extend_ctc_expansion: bool = True
    extend_passthrough_deduction: bool = True
    extend_estate_exemption: bool = True
    extend_amt_relief: bool = True
    #: What CBO counts beyond the parts CRS lists.
    extend_other_provisions: bool = True

    @property
    def lifts_salt_cap(self) -> bool:
        """True when the law is extended without its SALT cap."""
        return self.keep_itemized_limits and not self.keep_salt_cap

    def extended_parts(self) -> tuple[TCJAPart, ...]:
        """The parts of the law this policy extends."""
        return tuple(part for part in TCJA_PARTS if getattr(self, part.switch))

    def fiscal_year_cost(self, year: int) -> float:
        """What the extension adds to the deficit in fiscal ``year``, $ billions."""
        cost = sum(part_cost(part.key, year) for part in self.extended_parts())
        if self.lifts_salt_cap:
            cost += salt_cap_lift_cost(year)
        return cost

    def _active_years(self) -> range:
        return range(self.start_year, self.start_year + self.duration_years)

    def scores_by_year(self) -> bool:
        return True

    def estimate_static_revenue_effect(
        self, baseline_revenue: float, use_real_data: bool = True
    ) -> float:
        """The average year of the policy's own window."""
        years = self._active_years()
        return -sum(self.fiscal_year_cost(year) for year in years) / len(years)

    def estimate_static_revenue_effect_for_year(
        self,
        baseline_revenue: float,
        *,
        use_real_data: bool = True,
        year: int | None = None,
        threshold_deflator: float = 1.0,
    ) -> float:
        if year is None:
            return self.estimate_static_revenue_effect(baseline_revenue, use_real_data)
        return -self.fiscal_year_cost(int(year))

    def estimate_behavioral_offset(self, static_effect: float) -> float:
        """Zero: the published amounts already include people's responses."""
        return 0.0

    def get_component_breakdown(self) -> dict[str, dict]:
        """Each extended part's cost over the policy's window."""
        years = self._active_years()
        breakdown: dict[str, dict] = {}

        def add(key: str, name: str, description: str, costs: list[float]) -> None:
            breakdown[key] = {
                "name": name,
                "description": description,
                "ten_year_cost": sum(costs),
                "annual_cost": sum(costs) / len(costs),
                "is_offset": sum(costs) < 0,
            }

        for part in self.extended_parts():
            add(
                part.key,
                part.name,
                part.description,
                [part_cost(part.key, year) for year in years],
            )
        if self.lifts_salt_cap:
            add(
                SALT_CAP_LIFTED,
                "No SALT cap",
                "The cost of dropping the $10,000 cap on state and local tax deductions",
                [salt_cap_lift_cost(year) for year in years],
            )
        return breakdown


def create_tcja_extension(
    extend_all: bool = True,
    keep_salt_cap: bool = True,
    extend_rate_cuts: bool = True,
    extend_standard_deduction: bool = True,
    keep_exemption_elimination: bool = True,
    extend_passthrough: bool = True,
    extend_ctc: bool = True,
    extend_estate: bool = True,
    extend_amt: bool = True,
    start_year: int = FIRST_EXPIRED_YEAR,
    duration_years: int = 10,
) -> TCJAExtensionPolicy:
    """
    Extend the 2017 tax law, in whole or in part.

    Args:
        extend_all: Extend every individual and estate provision. The other
            ``extend_*`` and ``keep_exemption_elimination`` arguments are then
            ignored.
        keep_salt_cap: With ``extend_all``, False drops the SALT cap and keeps
            the other limits on itemized deductions. In a partial extension it
            switches all the law's changes to itemized deductions, because the
            published figure covers them together.
        start_year: First fiscal year that counts.
        duration_years: Number of fiscal years that count.
    """
    if extend_all:
        return TCJAExtensionPolicy(
            name="TCJA Full Extension",
            description="Extend the 2017 tax law's individual and estate provisions past 2025",
            policy_type=PolicyType.INCOME_TAX,
            start_year=start_year,
            duration_years=duration_years,
            keep_salt_cap=keep_salt_cap,
        )
    return TCJAExtensionPolicy(
        name="TCJA Partial Extension",
        description="Extend selected provisions of the 2017 tax law past 2025",
        policy_type=PolicyType.INCOME_TAX,
        start_year=start_year,
        duration_years=duration_years,
        extend_rate_cuts=extend_rate_cuts,
        extend_standard_deduction=extend_standard_deduction,
        keep_exemption_elimination=keep_exemption_elimination,
        keep_itemized_limits=keep_salt_cap,
        extend_ctc_expansion=extend_ctc,
        extend_passthrough_deduction=extend_passthrough,
        extend_estate_exemption=extend_estate,
        extend_amt_relief=extend_amt,
        extend_other_provisions=False,
    )


def create_tcja_repeal_salt_cap() -> TCJAExtensionPolicy:
    """Extend the 2017 tax law without its SALT cap."""
    policy = create_tcja_extension(extend_all=True, keep_salt_cap=False)
    policy.name = "TCJA Extension (No SALT Cap)"
    policy.description = (
        "Extend the 2017 tax law's individual and estate provisions past 2025, without the "
        "$10,000 cap on state and local tax deductions"
    )
    return policy
