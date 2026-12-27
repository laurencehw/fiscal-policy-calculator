"""How the people above a surtax's threshold respond to it.

A surtax falls on all income above a threshold. Part of that income is wages and
business profits, and part is long-term capital gains and qualified dividends. Until
December 2026 the calculator gave the whole amount the response of wages, while the
capital gains pages use a far stronger one for the same sales. This module gives each
part its own response:

* **Gains and dividends** respond as on the capital gains pages. The brackets, the
  elasticities, the first-year response and the effect of unsold gains on later sales
  are those of :class:`~fiscal_model.policies_core.CapitalGainsPolicy`.
* **Other income** responds with the policy's elasticity of taxable income and the
  marginal rate that :mod:`fiscal_model.behavioral_weight` measures. The loss is worked
  out in full and not for a small change, because a surtax can be ten points.

Both responses are about *all* the income of the people above the threshold and not
only the part above it: the last dollar of each of them is taxed at the higher rate.
In both, a dollar that is no longer reported loses today's rate plus the surtax.

People above a threshold are counted from the IRS tables, by income class and filing
status. The IRS table on gains has no filing status, so the gains of a class are shared
by the income of each status in it. A surtax with steps is handled band by band, and
the people in the highest band respond to the whole added rate.

Nothing here is typed in and no published score is read. The rules were fixed before
the first run: ``planning/lanes/REVIEW_congress_surtax.md`` sections 3 and 9.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import lru_cache
from typing import TYPE_CHECKING

from fiscal_model.data.capital_gains import CapitalGainsBaseline, GainsBracket
from fiscal_model.policies_core import (
    CapitalGainsPolicy,
    IncomeSurtaxPolicy,
    PolicyType,
    SurtaxStep,
)

if TYPE_CHECKING:
    from fiscal_model.data.irs_soi import IRSSOIData, TaxBracketData
    from fiscal_model.policies_core import TaxPolicy

#: Per-status thresholds in the dollars of the IRS tables' year, sorted so that they
#: can key a cache.
Floors = tuple[tuple[str, float], ...]

#: The highest combined rate the formulas are asked about. A typed surtax can add up
#: to more than the whole of the next dollar, and nothing is defined there.
MAX_RATE = 0.99


@dataclass(frozen=True)
class PeopleAbove:
    """The people above a set of thresholds in the IRS tables' year. $ billions.

    ``income`` is all the income of these people on the surtax's own measure (AGI or
    taxable income). ``gains`` is the part of it taxed at the preferential rates, by
    (statutory rate, net investment income tax rate). ``long_term_gains`` is the part
    of the gains that a seller can bring forward or put off.
    """

    income: float
    gains: tuple[tuple[tuple[float, float], float], ...]
    long_term_gains: float
    marginal_rate: float

    @property
    def total_gains(self) -> float:
        return sum(amount for _, amount in self.gains)


@dataclass(frozen=True)
class SurtaxResponse:
    """What one year of a surtax loses to people's response. $ billions, signed.

    The sign is that of the change: positive for a surtax, which loses revenue, and
    negative for a cut, which recovers some.
    """

    other_income: float
    gains: float

    @property
    def total(self) -> float:
        return self.other_income + self.gains


@dataclass(frozen=True)
class SurtaxedGains(GainsBracket):
    """Gains at one of today's rates, with the points that a surtax adds to it."""

    added_rate: float = 0.0


class _GainsUnderSurtax(CapitalGainsPolicy):
    """The response of the capital gains pages, for gains that a surtax reaches."""

    def _reform_rate(self, bracket) -> float:
        return min(MAX_RATE, max(0.0, bracket.effective_rate + bracket.added_rate))


def as_floors(thresholds: dict[str, float]) -> Floors:
    return tuple(sorted((status, float(value)) for status, value in thresholds.items()))


@lru_cache(maxsize=8)
def _gains_by_income_class(
    year: int, classes: tuple[tuple[float, float], ...]
) -> tuple[tuple[dict[tuple[float, float], float], float], ...]:
    """The IRS tables on gains, put into the classes of the table on income.

    For each class, the gains at each preferential rate and the net long-term gain.
    From $20,000 up the tables have the same classes. Below that the table by rate
    has narrower ones, and each goes to the class that contains its midpoint.
    """
    source = CapitalGainsBaseline()
    resolved = source._resolve_year(year)
    by_rate: list[dict[tuple[float, float], float]] = [{} for _ in classes]
    long_term = [0.0 for _ in classes]

    def place(lower: float, upper: float) -> int:
        middle = lower if upper == float("inf") else (lower + upper) / 2
        for index, (floor, ceiling) in enumerate(classes):
            if floor <= middle < ceiling:
                return index
        return 0

    rates = source._brackets[source._brackets["tax_year"] == resolved]
    for _, row in rates.iterrows():
        statutory = float(row["statutory_rate"])
        if statutory not in source.RATE_CHANGE_BRACKETS:
            continue
        cell = by_rate[place(float(row["agi_lower"]), float(row["agi_upper"]))]
        key = (statutory, float(row["niit_rate"]))
        cell[key] = cell.get(key, 0.0) + float(row["income_taxed_at_rate_thousands"]) / 1e6

    holding = source._holding[source._holding["tax_year"] == resolved]
    for _, row in holding.iterrows():
        index = place(float(row["agi_lower"]), float(row["agi_upper"]))
        long_term[index] += float(row["net_long_term_gain_thousands"]) / 1e6

    return tuple(zip(by_rate, long_term, strict=True))


def _classes_by_status(soi: IRSSOIData, year: int) -> dict[str, list[TaxBracketData]]:
    """The income classes of ``year``, divided between couples and other filers.

    The repository holds the IRS table by filing status for some years only. For any
    other year the newest one says how each class divides, and that year's own table
    says how many returns and how much income the class has.
    """
    years = soi.get_filing_status_years_available()
    if year in years:
        return soi.get_bracket_distribution_by_status(year)
    newest = max(years)
    own = soi.get_bracket_distribution(year)
    known = soi.get_bracket_distribution(newest)

    def scaled(amount: float, now: float, then: float) -> float:
        return amount * now / then if then else 0.0

    return {
        status: [
            replace(
                cell,
                year=year,
                num_returns=scaled(cell.num_returns, now.num_returns, then.num_returns),
                total_agi=scaled(cell.total_agi, now.total_agi, then.total_agi),
                taxable_income=scaled(cell.taxable_income, now.taxable_income, then.taxable_income),
                total_tax=scaled(cell.total_tax, now.total_tax, then.total_tax),
            )
            for cell, now, then in zip(cells, own, known, strict=True)
        ]
        for status, cells in soi.get_bracket_distribution_by_status(newest).items()
    }


@lru_cache(maxsize=512)
def people_above(floors: Floors, income_measure: str, year: int) -> PeopleAbove:
    """The people above the thresholds, from the IRS tables for ``year``."""
    from fiscal_model.behavioral_weight import ssg_terms
    from fiscal_model.data.irs_soi import FILING_STATUSES, INCOME_MEASURE_AGI, IRSSOIData

    soi = IRSSOIData()
    split = _classes_by_status(soi, year)
    threshold = dict(floors)
    cells = split[FILING_STATUSES[0]]
    classes = tuple(
        (cell.agi_floor, cell.agi_ceiling if cell.agi_ceiling is not None else float("inf"))
        for cell in cells
    )

    income = 0.0
    long_term = 0.0
    gains: dict[tuple[float, float], float] = {}
    for index, (class_gains, class_long_term) in enumerate(_gains_by_income_class(year, classes)):
        class_agi = 0.0
        agi_above = 0.0
        for status in FILING_STATUSES:
            cell = split[status][index]
            _, share = soi._shares_above_threshold(cell, max(0.0, threshold[status]))
            column = cell.total_agi if income_measure == INCOME_MEASURE_AGI else cell.taxable_income
            income += column * share
            class_agi += max(cell.total_agi, 0.0)
            agi_above += max(cell.total_agi, 0.0) * share
        if class_agi > 0.0:
            kept = agi_above / class_agi
        else:
            # The class without any AGI: above a threshold only where there is none.
            kept = 1.0 if all(amount <= 0.0 for amount in threshold.values()) else 0.0
        long_term += class_long_term * kept
        for rates, amount in class_gains.items():
            gains[rates] = gains.get(rates, 0.0) + amount * kept

    terms = ssg_terms(floors, income_measure, int(year))
    return PeopleAbove(
        income=income,
        gains=tuple(sorted((rates, amount) for rates, amount in gains.items() if amount > 0.0)),
        long_term_gains=max(0.0, long_term),
        marginal_rate=terms[0] if terms is not None else 0.0,
    )


def lost_per_dollar(marginal_rate: float, added_rate: float, elasticity: float) -> float:
    """Tax lost per dollar of income that a surtax reaches, as people report less.

    People keep ``1 - marginal_rate`` of the next dollar today and ``added_rate`` less
    after the surtax. With a constant elasticity, reported income falls to
    ``((1 - marginal_rate - added_rate) / (1 - marginal_rate)) ** elasticity`` of what
    it was, and each dollar no longer reported loses today's rate plus the surtax.
    For a small change this is the formula of :mod:`fiscal_model.behavioral_weight`.
    """
    after = min(MAX_RATE, max(0.0, marginal_rate + added_rate))
    reported = ((1.0 - after) / (1.0 - marginal_rate)) ** elasticity
    return after * (1.0 - reported)


def _bands(
    steps: Sequence[tuple[Floors, float]], income_measure: str, year: int
) -> list[tuple[PeopleAbove, float]]:
    """People between one threshold and the next, with the whole rate added there."""
    people = [people_above(floors, income_measure, year) for floors, _ in steps]
    bands: list[tuple[PeopleAbove, float]] = []
    added = 0.0
    for index, (_, rate) in enumerate(steps):
        added += rate
        here = people[index]
        if index + 1 == len(steps):
            bands.append((here, added))
            continue
        higher = people[index + 1]
        in_higher = dict(higher.gains)
        bands.append(
            (
                PeopleAbove(
                    income=max(0.0, here.income - higher.income),
                    gains=tuple(
                        (rates, max(0.0, amount - in_higher.get(rates, 0.0)))
                        for rates, amount in here.gains
                    ),
                    long_term_gains=max(0.0, here.long_term_gains - higher.long_term_gains),
                    marginal_rate=here.marginal_rate,
                ),
                added,
            )
        )
    return bands


def share_from_gains(
    steps: Sequence[tuple[Floors, float]], income_measure: str, year: int
) -> float:
    """Gains and dividends as a share of all the income of the people above the threshold."""
    people = people_above(steps[0][0], income_measure, year)
    if people.income <= 0.0:
        return 0.0
    return min(1.0, people.total_gains / people.income)


def response_in_year(
    policy: TaxPolicy,
    *,
    steps: Sequence[tuple[Floors, float]],
    growth: float,
    soi_year: int,
    year: int,
) -> SurtaxResponse:
    """What a surtax loses to people's response in one scored year.

    ``steps`` has the thresholds of that year in the dollars of ``soi_year``, each with
    the points it adds. ``growth`` takes the IRS tables' income to the scored year and
    carries the policy's phase-in. Gains have a projection of their own, the one that
    the capital gains pages use.
    """
    elasticity = float(policy.taxable_income_elasticity)
    if elasticity <= 0.0 or not steps:
        return SurtaxResponse(0.0, 0.0)

    other_income = 0.0
    brackets: list[SurtaxedGains] = []
    for people, added in _bands(steps, policy.income_measure, soi_year):
        ordinary = max(0.0, people.income - people.total_gains)
        other_income += ordinary * lost_per_dollar(people.marginal_rate, added, elasticity)
        if people.total_gains <= 0.0:
            continue
        timed = min(1.0, people.long_term_gains / people.total_gains)
        brackets.extend(
            SurtaxedGains(
                statutory_rate=statutory,
                niit_rate=niit,
                realizations_billions=amount,
                tax_billions=amount * (statutory + niit),
                long_term_share=timed,
                added_rate=added,
            )
            for (statutory, niit), amount in people.gains
            if amount > 0.0
        )

    lost_on_gains = 0.0
    if brackets:
        gains = _GainsUnderSurtax(
            name=f"{policy.name}: gains",
            description="Gains and dividends of the people above the threshold",
            policy_type=PolicyType.CAPITAL_GAINS_TAX,
            start_year=policy.first_taxed_year(),
            duration_years=policy.duration_years,
            data_year=soi_year,
        )
        gains._bracket_cache = brackets
        lost_on_gains = gains.estimate_behavioral_offset(
            0.0,
            years_since_start=int(year) - int(policy.first_taxed_year()),
            phase=policy.get_phase_in_factor(year),
        )
    return SurtaxResponse(other_income=other_income * growth, gains=lost_on_gains)


def create_millionaires_surtax_act() -> IncomeSurtaxPolicy:
    """The Millionaires Surtax Act: S. 4306 and H.R. 8294 of the 119th Congress.

    10% of modified adjusted gross income above $1 million, or $2 million on a joint
    return, for tax years after 2026. The bill has no inflation adjustment, so the two
    amounts stay as they are. ``planning/lanes/REVIEW_congress_surtax.md`` says what is
    left out: estates and trusts, the deduction for investment interest, and the tax
    on sales brought forward into 2026.
    """
    return IncomeSurtaxPolicy(
        name="Millionaires Surtax Act",
        description="10 points on adjusted gross income above $1 million, $2 million on a joint return",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.10,
        affected_income_threshold=1_000_000.0,
        threshold_by_filing_status={"joint": 2_000_000.0},
        threshold_indexation="nominal",
        income_measure="agi",
        start_year=2026,
        first_tax_year=2027,
    )


def create_budget_lab_agi_surtax() -> IncomeSurtaxPolicy:
    """The surtax the Budget Lab at Yale priced in May 2025.

    The rate and the thresholds of the Millionaires Surtax Act, but from 2026 and with
    thresholds that rise with prices. No page shows it: it is what the calculator runs
    to be compared with the Budget Lab's figure on the Budget Lab's own terms.
    """
    policy = create_millionaires_surtax_act()
    policy.name = "The Budget Lab's surtax on millionaires"
    policy.first_tax_year = None
    policy.threshold_indexation = "prices"
    return policy


def create_working_americans_surtax() -> IncomeSurtaxPolicy:
    """The surtax of the Working Americans' Tax Cut Act: S. 4083 and H.R. 7937.

    5% of adjusted gross income above $1 million, 10% above $2 million and 12% above
    $5 million, for tax years after 2025. The amounts are half as high again on a joint
    return and rise with the CPI-U. Left out, as for the Millionaires Surtax Act:
    estates and trusts, and the deduction for investment interest. The bill's tax cut
    is :func:`fiscal_model.tax_exemption.create_working_americans_tax_cut`.
    """
    return IncomeSurtaxPolicy(
        name="Working Americans' Tax Cut Act: the surtax",
        description="5% to 12% on adjusted gross income above $1 million, $1.5 million on a joint return",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.05,
        affected_income_threshold=1_000_000.0,
        threshold_by_filing_status={"joint": 1_500_000.0},
        further_steps=(
            SurtaxStep(0.05, 2_000_000.0, {"joint": 3_000_000.0}),
            SurtaxStep(0.02, 5_000_000.0, {"joint": 7_500_000.0}),
        ),
        threshold_indexation="cpi_u",
        income_measure="agi",
        start_year=2026,
    )
