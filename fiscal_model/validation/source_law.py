"""
Price a proposal that sets a rate *level* on the law it was written against.

Almost every rate row in the out-of-sample battery states a **change**: "raise
all tax rates on ordinary income by 1 percentage point". The calculator prices
changes, so those rows need nothing else. Treasury's FY2025 top-rate proposal
states a **level**, "increase the top marginal tax rate to 39.6 percent", and
what a level is worth depends on the rate already in law. That rate differs by
bracket, and in the law of early 2024 it differed by year: the 2017 rates ended
after 2025 and a 39.6 percent bracket came back by itself.

This module works out the change a level makes, bracket by bracket and tax year
by tax year, from CBO's own statutory schedule (publication 53724, through
:mod:`fiscal_model.cbo_tax_parameters`). It hands the result to the scorer as a
package of plain one-year :class:`~fiscal_model.policies_core.TaxPolicy` rate
changes. The base, the ordinary-income share and the taxpayer response are then
the engine's, the same as for every other rate row. Nothing here is fitted and
no published score is read.

Rule: :data:`fiscal_model.validation.preregistered.RATE_LEVEL_SHAPE_RULE`,
entered before this file existed. Reasons, and the two timing readings that were
considered and not taken: ``planning/lanes/REVIEW_income_class_split.md``
section 4.

**How a level becomes a set of changes.** Write ``r_k`` for the statutory rate
in bracket ``k`` and ``c_k = max(0, level - r_k)`` for what the level adds
there. Rates rise with ``k``, so ``c_k`` falls. A filer of status ``s`` with
income ``x`` above the source's own amount ``T_s`` faces ``c_k`` for the bracket
``x`` is in, which is the sum of

* ``c_j`` on income above ``T_s``, where ``j`` is the lowest bracket any
  status's ``T_s`` falls in, and
* ``c_k - c_(k-1)`` on income above ``max(T_s, floor of bracket k)``, for each
  higher bracket ``k``.

Each term is a uniform change above one dollar floor per filing status, which is
exactly what a ``TaxPolicy`` can say. The second kind is negative: it takes back
points that the bracket above did not need.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from .. import cbo_tax_parameters as schedule
from ..cbo_income_detail import DEFAULT_SERIES
from ..cbo_income_detail import series as income_series
from ..data.irs_soi import FILING_STATUSES
from ..policies import PolicyPackage, PolicyType, TaxPolicy
from .cbo_scores import CBOScore

#: CBO's name for the price index the statute adjusts brackets by, and the one
#: Treasury's proposal names. It is published for the year it is applied in:
#: the 2025 value over the 2024 value is the factor that takes the 2024 bracket
#: floors to the 2025 ones.
BRACKET_PRICE_INDEX = "tp_c_cpi_u"

#: The status whose floor becomes ``affected_income_threshold``. The engine
#: measures the preferential-income share on the pooled base at that one amount,
#: and every per-status record in the battery uses the unmarried amount for it.
ANCHOR_STATUS = "single"

#: Which tax years stand for a scored fiscal year, and with what weight.
TaxYearRule = Callable[[int], tuple[tuple[int, float], ...]]


def same_number_year(fiscal_year: int) -> tuple[tuple[int, float], ...]:
    """The registered timing: the fiscal year reads the tax year of its number."""
    return ((int(fiscal_year), 1.0),)


@dataclass(frozen=True)
class RateLevelLeg:
    """One uniform rate change, for one tax year, above one floor per status."""

    tax_year: int
    rate_change: float
    #: Dollars of ``tax_year``.
    floors: dict[str, float]


def points_added_by_bracket(vintage: str, level: float, tax_year: int) -> dict[int, float]:
    """``{bracket: points}`` a rate level adds to that year's statutory rates."""
    return {
        k: max(0.0, float(level) - schedule.ordinary_rate(vintage, k, tax_year))
        for k in range(1, schedule.BRACKET_COUNT + 1)
    }


def source_amounts(score: CBOScore, vintage: str, tax_year: int) -> dict[str, float]:
    """The source's own dollar amount for each filing status, in one tax year.

    A status the source does not name takes ``income_threshold``, as it does on
    every per-status record. Amounts dated by ``income_threshold_year`` move
    with the chained CPI after that year; undated amounts stay as printed.
    """
    amounts = {
        status: float(
            (score.income_threshold_by_filing_status or {}).get(
                status, score.income_threshold or 0.0
            )
        )
        for status in FILING_STATUSES
    }
    if score.income_threshold_year is None:
        return amounts
    factor = schedule.parameter(vintage, BRACKET_PRICE_INDEX, tax_year) / schedule.parameter(
        vintage, BRACKET_PRICE_INDEX, int(score.income_threshold_year)
    )
    return {status: amount * factor for status, amount in amounts.items()}


def rate_level_legs(score: CBOScore, vintage: str, tax_year: int) -> list[RateLevelLeg]:
    """The uniform changes that add up to the source's level in one tax year."""
    if score.raises_rate_to is None:
        raise ValueError(f"{score.policy_id}: the record states no rate level")
    amounts = source_amounts(score, vintage, tax_year)
    floors = {
        k: schedule.bracket_floors_by_status(vintage, k, tax_year)
        for k in range(1, schedule.BRACKET_COUNT + 1)
    }
    points = points_added_by_bracket(vintage, score.raises_rate_to, tax_year)

    def bracket_of(status: str) -> int:
        return max(k for k in floors if floors[k][status] <= amounts[status])

    lowest = min(bracket_of(status) for status in FILING_STATUSES)
    legs = [RateLevelLeg(tax_year, points[lowest], dict(amounts))]
    for k in range(lowest + 1, schedule.BRACKET_COUNT + 1):
        legs.append(
            RateLevelLeg(
                tax_year,
                points[k] - points[k - 1],
                {status: max(amounts[status], floors[k][status]) for status in FILING_STATUSES},
            )
        )
    # A bracket whose rate is already at or above the level, sitting on another
    # that is too, contributes nothing and would only be scored as a zero.
    return [leg for leg in legs if abs(leg.rate_change) > 1e-12]


def taxable_income_growth(vintage: str, from_year: int, to_year: int) -> float:
    """CBO's own growth of taxable income between two tax years, on one edition.

    The ratio the engine projects the IRS base by
    (:func:`fiscal_model.scoring_engine.income_base_ratio`), read here because a
    floor has to be divided by it before the policy is built. A year the edition
    does not publish raises: a validation row is not patched year by year.
    """
    path = income_series(vintage, DEFAULT_SERIES)
    try:
        return float(path[int(to_year)]) / float(path[int(from_year)])
    except KeyError as exc:
        raise ValueError(
            f"CBO's {vintage!r} edition publishes no taxable income for {exc.args[0]}"
        ) from exc


def build_rate_level_package(
    score: CBOScore,
    *,
    first_fiscal_year: int,
    fiscal_years: int = 10,
    ordinary_income_base: bool = True,
    tax_years_for: TaxYearRule = same_number_year,
) -> PolicyPackage:
    """The one-year rate changes that price ``score``'s level on its own law.

    ``tax_years_for`` exists so the timing readings that were *not* taken can be
    printed beside the one that was. Validation never passes it.

    Each floor is divided by CBO's taxable-income growth since the IRS tax year
    the base is read from, because the engine measures the base in that year's
    dollars and then multiplies it by the same growth. A leg whose tax year is
    not its fiscal year also carries the ratio of the two years' growth, since
    the engine grows every leg to the fiscal year.
    """
    if score.raises_rate_to is None:
        raise ValueError(f"{score.policy_id}: the record states no rate level")
    if not score.scoring_vintage:
        raise ValueError(
            f"{score.policy_id}: a rate level needs the law it is measured "
            "against, so the record must name its scoring_vintage"
        )
    vintage = score.scoring_vintage

    def one_year_change(
        fiscal_year: int, tax_year: int, rate_change: float, floors: dict[str, float]
    ) -> TaxPolicy:
        return TaxPolicy(
            name=f"{score.name}: FY{fiscal_year}, {rate_change * 100:+.1f} points",
            description=(
                f"Tax year {tax_year} difference between {score.raises_rate_to:.1%} "
                "and the statutory rate"
            ),
            policy_type=PolicyType.INCOME_TAX,
            rate_change=rate_change,
            affected_income_threshold=floors[ANCHOR_STATUS],
            threshold_by_filing_status=floors,
            ordinary_income_base=ordinary_income_base,
            start_year=fiscal_year,
            duration_years=1,
            # Without this a one-year policy runs to the end of the window:
            # ``Policy.is_active`` reads ``duration_years`` only on a sunset.
            sunset=True,
        )

    base_year = _soi_base_year()
    package = PolicyPackage(name=f"Validation: {score.name}", description=score.description)
    for fiscal_year in range(first_fiscal_year, first_fiscal_year + fiscal_years):
        to_fiscal_year = taxable_income_growth(vintage, base_year, fiscal_year)
        for tax_year, weight in tax_years_for(fiscal_year):
            growth = taxable_income_growth(vintage, base_year, tax_year)
            steps = tuple(
                one_year_change(
                    fiscal_year,
                    tax_year,
                    leg.rate_change * weight * growth / to_fiscal_year,
                    {status: floor / growth for status, floor in leg.floors.items()},
                )
                for leg in rate_level_legs(score, vintage, tax_year)
            )
            for step in steps:
                # The alternative minimum tax looks at the whole change and not at a step.
                step.steps_of_one_change = steps  # type: ignore[attr-defined]
                package.add_policy(step)
    if not package.policies:
        raise ValueError(
            f"{score.policy_id}: {score.raises_rate_to:.1%} is at or below the "
            "statutory rate everywhere it applies, so there is nothing to price"
        )
    return package


def _soi_base_year() -> int:
    """The IRS tax year a generic rate change reads its base from today."""
    probe = TaxPolicy(
        name="probe",
        description="asks which IRS tax year the base comes from",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.01,
    )
    year = probe.resolve_soi_base_tax_year()
    if year is None:
        raise ValueError("no IRS income data on file, so a rate level cannot be priced")
    return int(year)


__all__ = [
    "ANCHOR_STATUS",
    "BRACKET_PRICE_INDEX",
    "RateLevelLeg",
    "build_rate_level_package",
    "points_added_by_bracket",
    "rate_level_legs",
    "same_number_year",
    "source_amounts",
    "taxable_income_growth",
]
