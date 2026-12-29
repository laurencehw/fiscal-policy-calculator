"""What a surtax falls on, and how the people above its threshold respond.

A surtax falls on all income above a threshold. Part of that income is wages and
business profits, and part is long-term capital gains and qualified dividends.

**The income** comes from the IRS's classes of income in 2023, carried to the year
that is scored (:mod:`fiscal_model.income_classes`). Each kind of income grows as CBO
projects it, so the highest incomes, which have most gains, grow with the gains. The
threshold is in dollars of the same year. Until December 2026 all income grew at one
rate, and the gains in the response followed another path than those in the tax.

**The response** has two parts:

* **Gains and dividends** respond as on the capital gains pages. The rates, the
  elasticities, the first-year response and the effect of unsold gains on later sales
  are those of :class:`~fiscal_model.policies_core.CapitalGainsPolicy`. The amount is
  the one that the surtax itself falls on.
* **Other income** responds with the policy's elasticity where the next dollar is in the
  top ordinary bracket, and with the far smaller one of :mod:`fiscal_model.behavioral_weight`
  below it. That module measures both marginal rates, in the law of the year. The loss is
  worked out in full and not for a small change, because a surtax can be ten points.

Both responses are about *all* the income of the people above the threshold and not
only the part above it: the last dollar of each of them is taxed at the higher rate.
In both, a dollar that is no longer reported loses today's rate plus the surtax.

People above a threshold are counted by income class and filing status. The IRS table on
gains has no filing status, so the gains of a class are shared by the income of each status
in it. A surtax with steps is handled band by band, and the people in the highest band
respond to the whole added rate.

Nothing here is typed in and no published score is read. The rules were fixed before
the first run: ``planning/lanes/REVIEW_congress_surtax.md`` sections 3 and 9,
``planning/lanes/REVIEW_income_tax_timing.md`` for the two groups, and
``planning/lanes/REVIEW_surtax_incomes_by_kind.md`` for the income of each year.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING

from fiscal_model.behavioral_weight import BELOW_THE_TOP, Floors, income_above, top_bracket
from fiscal_model.data.capital_gains import GainsBracket
from fiscal_model.income_classes import IncomeClasses, TaxYear, classes_in
from fiscal_model.policies_core import (
    CapitalGainsPolicy,
    IncomeSurtaxPolicy,
    PolicyType,
    SurtaxStep,
)

if TYPE_CHECKING:
    from fiscal_model.policies_core import TaxPolicy

#: The highest combined rate the formulas are asked about. A typed surtax can add up
#: to more than the whole of the next dollar, and nothing is defined there.
MAX_RATE = 0.99

#: The thresholds of a surtax, each with the points that it adds.
Steps = Sequence[tuple[Floors, float]]


@dataclass(frozen=True)
class PeopleAbove:
    """The people above a set of thresholds in one tax year. $ billions.

    ``income`` is all the income of these people on the surtax's own measure (AGI or
    taxable income). ``gains`` is the part of it taxed at the preferential rates, by
    (statutory rate, net investment income tax rate). ``long_term_gains`` is the part
    of the gains that a seller can bring forward or put off. ``in_top_bracket`` is the
    income other than gains of those whose next dollar is in the top ordinary bracket,
    who pay ``top_rate`` on it. The rest pay ``rate_below``.
    """

    income: float
    gains: tuple[tuple[tuple[float, float], float], ...]
    long_term_gains: float
    in_top_bracket: float
    top_rate: float
    rate_below: float

    @property
    def total_gains(self) -> float:
        return sum(amount for _, amount in self.gains)

    @property
    def other_income(self) -> float:
        return max(0.0, self.income - self.total_gains)

    def lost_on_other_income(self, added_rate: float, elasticity: float) -> float:
        """What ``added_rate`` on all this income loses, group by group."""
        in_top = min(self.in_top_bracket, self.other_income)
        return in_top * lost_per_dollar(self.top_rate, added_rate, elasticity) + (
            self.other_income - in_top
        ) * lost_per_dollar(self.rate_below, added_rate, elasticity * BELOW_THE_TOP)


@dataclass(frozen=True)
class SurtaxYear:
    """One tax year of a surtax before anybody responds."""

    #: The thresholds are in dollars of the year.
    steps: tuple[tuple[Floors, float], ...]
    income_measure: str
    tax_year: TaxYear

    @property
    def returns_millions(self) -> float:
        """The returns above the lowest threshold."""
        return income_over(self.steps[0][0], self.income_measure, self.tax_year)[0]

    @property
    def income(self) -> float:
        """Their income above it, in billions of dollars."""
        return income_over(self.steps[0][0], self.income_measure, self.tax_year)[1]

    @property
    def amount(self) -> float:
        """What the steps are worth together, in billions of dollars. Negative for a cut."""
        return sum(
            points * income_over(floors, self.income_measure, self.tax_year)[1]
            for floors, points in self.steps
        )


@dataclass(frozen=True)
class SurtaxResponse:
    """What one year of a surtax loses to people's response. $ billions, signed.

    The sign is that of the change: positive for a surtax, which loses revenue, and
    negative for a cut, which recovers some.
    """

    other_income: float
    gains: float
    #: In the first year only: the tax, at today's rates, on sales that people move to the
    #: year before. It is money of that year, so ``total`` leaves it out.
    tax_on_early_sales: float = 0.0

    @property
    def total(self) -> float:
        return self.other_income + self.gains


@dataclass(frozen=True)
class SurtaxedGains(GainsBracket):
    """Gains at one of today's rates, with the points that a surtax adds to it."""

    added_rate: float = 0.0


class _GainsUnderSurtax(CapitalGainsPolicy):
    """The response of the capital gains pages, for the gains of one year that a surtax reaches."""

    #: Everybody's gains in the same year, in billions of dollars.
    everybodys_gains = 0.0

    def _reform_rate(self, bracket) -> float:
        return min(MAX_RATE, max(0.0, bracket.effective_rate + bracket.added_rate))

    def brackets_in(self, year: int | None, use_real_data: bool = True) -> list:
        return self.get_brackets(use_real_data=use_real_data)

    def _national_realizations(self) -> float:
        return self.everybodys_gains


def as_floors(thresholds: dict[str, float]) -> Floors:
    return tuple(sorted((status, float(value)) for status, value in thresholds.items()))


@lru_cache(maxsize=1024)
def income_over(floors: Floors, income_measure: str, tax_year: TaxYear) -> tuple[float, float]:
    """Returns above the thresholds, in millions, and their income above them, in $ billions."""
    from fiscal_model.data.irs_soi import IRSSOIData

    classes = classes_in(tax_year.tables, tax_year.growth)
    above = IRSSOIData.above_status_thresholds(
        classes.by_status, dict(floors), income_measure=income_measure
    )
    return above["num_filers_millions"], above["marginal_income_dollars"] / 1e9


def _income_and_gains(
    floors: Floors, income_measure: str, classes: IncomeClasses
) -> tuple[float, dict[tuple[float, float], float], float]:
    """All the income of the people above the thresholds, their gains, and the long-term part."""
    from fiscal_model.data.irs_soi import FILING_STATUSES, INCOME_MEASURE_AGI, IRSSOIData

    threshold = dict(floors)
    income = 0.0
    long_term = 0.0
    gains: dict[tuple[float, float], float] = {}
    for index, class_gains in enumerate(classes.gains):
        class_agi = 0.0
        agi_above = 0.0
        for status in FILING_STATUSES:
            cell = classes.by_status[status][index]
            _, share = IRSSOIData._shares_above_threshold(cell, max(0.0, threshold[status]))
            column = cell.total_agi if income_measure == INCOME_MEASURE_AGI else cell.taxable_income
            income += column * share
            class_agi += max(cell.total_agi, 0.0)
            agi_above += max(cell.total_agi, 0.0) * share
        if class_agi > 0.0:
            kept = agi_above / class_agi
        else:
            # The class without any AGI: above a threshold only where there is none.
            kept = 1.0 if all(amount <= 0.0 for amount in threshold.values()) else 0.0
        long_term += classes.long_term_gains[index] * kept
        for rates, amount in class_gains.items():
            gains[rates] = gains.get(rates, 0.0) + amount * kept
    return income, {rates: amount for rates, amount in gains.items() if amount > 0.0}, long_term


@lru_cache(maxsize=1024)
def people_above(floors: Floors, income_measure: str, tax_year: TaxYear) -> PeopleAbove:
    """The people above the thresholds in one tax year."""
    classes = classes_in(tax_year.tables, tax_year.growth)
    income, gains, long_term = _income_and_gains(floors, income_measure, classes)
    in_top_bracket = top_rate = rate_below = 0.0
    top = top_bracket(tax_year.law, income_measure)
    groups = income_above(classes.by_status, floors, income_measure, tax_year.law)
    if top is not None and groups is not None:
        start_of_top = as_floors({status: max(floor, top[0][status]) for status, floor in floors})
        top_income, top_gains, _ = _income_and_gains(start_of_top, income_measure, classes)
        in_top_bracket = max(0.0, top_income - sum(top_gains.values()))
        top_rate, rate_below = top[1], groups[1].marginal_rate
    return PeopleAbove(
        income=income,
        gains=tuple(sorted(gains.items())),
        long_term_gains=max(0.0, long_term),
        in_top_bracket=in_top_bracket,
        top_rate=top_rate,
        rate_below=rate_below,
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


def _bands(surtax: SurtaxYear) -> list[tuple[PeopleAbove, float]]:
    """People between one threshold and the next, with the whole rate added there."""
    people = [
        people_above(floors, surtax.income_measure, surtax.tax_year) for floors, _ in surtax.steps
    ]
    bands: list[tuple[PeopleAbove, float]] = []
    added = 0.0
    for index, (_, rate) in enumerate(surtax.steps):
        added += rate
        here = people[index]
        if index + 1 == len(surtax.steps):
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
                    in_top_bracket=max(0.0, here.in_top_bracket - higher.in_top_bracket),
                    top_rate=here.top_rate,
                    rate_below=here.rate_below,
                ),
                added,
            )
        )
    return bands


def share_from_gains(surtax: SurtaxYear) -> float:
    """Gains and dividends as a share of what a surtax raises before anyone responds.

    With several steps, each one's gains and income count with the points it adds.
    """
    on_gains = on_income = 0.0
    for floors, rate in surtax.steps:
        people = people_above(floors, surtax.income_measure, surtax.tax_year)
        on_gains += rate * people.total_gains
        on_income += rate * people.income
    return min(1.0, on_gains / on_income) if on_income else 0.0


def response_in_year(
    policy: TaxPolicy, surtax: SurtaxYear, *, year: int, scale: float = 1.0
) -> SurtaxResponse:
    """What a surtax loses to people's response in one scored year.

    ``surtax`` has the year in full, and ``scale`` is the part of it that is in force.
    """
    elasticity = float(policy.taxable_income_elasticity)
    if elasticity <= 0.0:
        return SurtaxResponse(0.0, 0.0)

    other_income = 0.0
    brackets: list[SurtaxedGains] = []
    for people, added in _bands(surtax):
        other_income += people.lost_on_other_income(added, elasticity)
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

    lost_on_gains = early = 0.0
    if brackets:
        tables, growth, _ = surtax.tax_year
        gains = _GainsUnderSurtax(
            name=f"{policy.name}: gains",
            description="Gains and dividends of the people above the threshold",
            policy_type=PolicyType.CAPITAL_GAINS_TAX,
            start_year=policy.first_taxed_year(),
            duration_years=policy.duration_years,
            data_year=tables,
        )
        gains._bracket_cache = brackets
        gains.everybodys_gains = classes_in(tables, growth).all_gains
        since_start = int(year) - int(policy.first_taxed_year())
        lost_on_gains = gains.estimate_behavioral_offset(
            0.0, years_since_start=since_start, phase=scale
        )
        if since_start == 0:
            early = gains.tax_on_early_sales() * scale
    return SurtaxResponse(
        other_income=other_income * scale, gains=lost_on_gains, tax_on_early_sales=early
    )


def create_millionaires_surtax_act() -> IncomeSurtaxPolicy:
    """The Millionaires Surtax Act: S. 4306 and H.R. 8294 of the 119th Congress.

    10% of modified adjusted gross income above $1 million, or $2 million on a joint
    return, for tax years after 2026. The bill has no inflation adjustment, so the two
    amounts stay as they are. ``planning/lanes/REVIEW_congress_surtax.md`` says what is
    left out: estates and trusts, and the deduction for investment interest. The tax on
    sales that people make in 2026 to avoid it is in the score
    (``planning/lanes/REVIEW_income_tax_timing.md``, section 7).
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
