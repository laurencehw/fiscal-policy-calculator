"""
Put a "Who pays" table on its score's year and dollars, and say how it was made.

A published table, the household file or the bracket method says how a tax change
is split across income groups. The score says how large the change is and when it
happens. The two used to be printed side by side, with totals that could differ
several times over. Here one factor puts every group on the score's own effect in
one fiscal year, before any behavioral response. Shares do not change, and the
table adds up to the page. See ``planning/lanes/REVIEW_who_pays_tables.md``.

A proposal scored family by family needs none of that. Its table is the score.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from .distribution_core import DistributionalAnalysis
from .distribution_effects import PAYROLL_WAGE_SHARE_OF_AGI
from .distribution_laws import MicrosimLaw, first_year_in_force, policy_to_microsim_law
from .payroll import PayrollTaxPolicy
from .tax_expenditure_distributions import SOI_BASE_YEAR, statutory_marginal_rate
from .tax_expenditures import TaxExpenditurePolicy
from .temporary_deductions import TemporaryDeductionPolicy

#: A year whose effect is at least this share of the next year's counts as a
#: full year. Fiscal years catch only part of a tax that starts in January.
FULL_YEAR_SHARE = 0.9
#: Effects smaller than this, in billions, read as no effect.
_NO_EFFECT_BILLIONS = 0.05
#: One factor cannot fit a table whose groups move opposite ways. Movements
#: smaller than this share of the total are noise.
_OPPOSITE_WAYS_SHARE = 0.005

#: Policies whose bracket method shares out a given total. Its own total says
#: nothing new, so the page does not quote it as a second estimate.
_SHARES_OUT_A_TOTAL = (TaxExpenditurePolicy, TemporaryDeductionPolicy)

#: The two figures are from the test in ``validation/benchmark_runners.py``, and
#: ``tests/test_benchmark_runners.py`` checks that they still match it.
SALT_TEST_NOTE = (
    "I checked this calculation against the Joint Committee on Taxation's table for ending a "
    "$10,000 cap. It gives 53% of that tax cut to returns with income below $500,000, and the "
    "Joint Committee gives them 29%. So the shares here for groups below $500,000 are probably "
    "too high."
)
SALT_COUNT_NOTE = (
    "I do not show how many returns pay less. That depends on who itemizes, and the file has too "
    "many itemizers."
)


#: The count of families is checked in ``tests/test_who_pays_tables.py``.
SCORED_FAMILIES_NOTE = (
    "The families come from the Census Bureau's survey of 2023 incomes, which I raise to {year} "
    "with the Congressional Budget Office's wage forecast. They include people who do not file a "
    "tax return today, because a credit that is paid out can reach them too. About 34 million of "
    "the families have no income that counts for tax, many of them living on Social Security, "
    "and they fill most of the lowest fifth. The survey file has no income from self-employment, "
    "farming, rent or pensions, so some families look poorer than they are."
)


@dataclass(frozen=True)
class ScoreYear:
    """The year a table describes and the score's effect in it.

    ``tax_year`` says whether that is a tax year. A fiscal year holds money from two of
    them, so where the score is worked out by tax year the table takes the tax year.
    ``basis`` is ``"first_year"``, ``"first_full_year"`` when earlier years
    catch only part of the change, or ``"phasing_in"`` when the change is still
    growing in the window's last year, which is then the year shown.
    ``billions`` is before any behavioral response; positive means people pay
    more.
    """

    year: int
    basis: str
    billions: float
    tax_year: bool = False


def score_year(result: Any) -> ScoreYear | None:
    """The first year of ``result`` that shows a full year of the change."""
    by_tax_year = getattr(result, "tax_year_revenue_effect", None)
    in_year = result.static_revenue_effect if by_tax_year is None else by_tax_year
    effects = [
        (int(year), float(billions)) for year, billions in zip(result.years, in_year, strict=True)
    ]
    while effects and abs(effects[0][1]) < _NO_EFFECT_BILLIONS:
        effects.pop(0)
    for i, (year, billions) in enumerate(effects):
        last = i + 1 == len(effects)
        if last or abs(billions) >= FULL_YEAR_SHARE * abs(effects[i + 1][1]):
            basis = "first_year" if i == 0 else "phasing_in" if last else "first_full_year"
            return ScoreYear(year, basis, billions, tax_year=by_tax_year is not None)
    return None


@dataclass(frozen=True)
class TableScale:
    """Multipliers from a method's own figures to the score's.

    ``dollars`` applies to every tax change. ``returns`` and ``incomes`` carry
    the count of returns and their incomes from the year the method describes to
    the year the page shows, so averages and tax rates are for that year too.
    """

    dollars: float = 1.0
    returns: float = 1.0
    incomes: float = 1.0


def table_scale(
    analysis: DistributionalAnalysis, target: ScoreYear | None, result: Any, table_year: int
) -> TableScale | None:
    """The scale that makes ``analysis`` add up to ``target``, or ``None``.

    ``table_year`` is the year of the returns and incomes in ``analysis``.

    ``None`` when one factor cannot do it: the method and the score disagree on
    the direction, or some groups gain while others lose. A table that adds up to
    the score already keeps its dollars, whichever way its groups go.
    """
    own = analysis.total_tax_change
    if target is None or own * target.billions <= 0:
        return None
    opposite = sum(r.tax_change_total for r in analysis.results if r.tax_change_total * own < 0)
    adds_up = math.isclose(own, target.billions, rel_tol=1e-6)
    if not adds_up and abs(opposite) > _OPPOSITE_WAYS_SHARE * abs(own):
        return None

    def growth(series: str) -> float:
        start = result.baseline.income_base_index(table_year, series)
        end = result.baseline.income_base_index(target.year, series)
        return float(end / start) if start > 0 and end > 0 else 1.0

    return TableScale(
        dollars=target.billions / own,
        returns=growth("rev_iit_returns_total"),
        incomes=growth("rev_iit_agi"),
    )


def own_total(policy: Any, analysis: DistributionalAnalysis) -> float | None:
    """The method's own total, or ``None`` when it has none apart from the score's."""
    if analysis.engine == "score":
        return None
    if analysis.engine != "microsim" and isinstance(policy, _SHARES_OUT_A_TOTAL):
        return None
    return float(analysis.total_tax_change)


def _changes_salt(law: MicrosimLaw) -> bool:
    return "salt_cap" in law.baseline or "salt_cap" in law.reform


def counts_measured(policy: Any, analysis: DistributionalAnalysis) -> bool:
    """Whether the table can say how many returns pay more or less.

    Only the household file and a score built from families count them one by
    one. For the SALT cap the count depends on who itemizes, and the file has
    far too many itemizers.
    """
    if analysis.engine == "score":
        return True
    if analysis.engine != "microsim":
        return False
    law = policy_to_microsim_law(policy, analysis.year)
    return law is not None and not _changes_salt(law)


def _deduction_limit_note(policy: TaxExpenditurePolicy) -> str:
    """How a limit on the tax rate a deduction is worth is split, and where it falls short."""
    deduction = policy.rate_limited_deduction()
    if deduction is None or policy.cap_rate is None:
        return ""
    limit = policy.cap_rate
    floors = [bracket.agi_lower for bracket in deduction.brackets]
    first = next(i for i, floor in enumerate(floors) if statutory_marginal_rate(floor) > limit)
    return (
        f"The split comes from how much of this deduction each IRS income class claimed in "
        f"{SOI_BASE_YEAR}, times how far its tax rate is above {limit:.0%}. The score is worked "
        "out the same way. Each class takes the rate at the bottom of its income range, so "
        f"nobody below ${floors[first]:,.0f} is shown paying, although some people between "
        f"${floors[first - 1]:,.0f} and ${floors[first]:,.0f} face a higher rate than {limit:.0%}."
    )


def _bracket_split_note(policy: Any) -> str:
    """Where the bracket method's split across incomes comes from."""
    if isinstance(policy, TemporaryDeductionPolicy):
        return (
            "The split follows the incomes of people who claimed this deduction for 2025, as "
            "the Treasury reported them."
        )
    if isinstance(policy, TaxExpenditurePolicy):
        return _deduction_limit_note(policy)
    if isinstance(policy, PayrollTaxPolicy):
        wages = f"{PAYROLL_WAGE_SHARE_OF_AGI:.0%}"
        if policy.expand_niit_to_passthrough:
            other = f"{1 - PAYROLL_WAGE_SHARE_OF_AGI:.0%}"
            return (
                "The IRS income classes do not show business profits separately, so I take them "
                f"to be {other} of income above the threshold."
            )
        note = (
            f"I take wages to be {wages} of income in every IRS income class, which overstates "
            "wages at the top."
        )
        if policy.uses_wage_distribution():
            note += (
                " I also treat each return as one earner with the average pay of its class. That "
                "misses many people whose pay is just high enough to be taxed, so the table puts "
                "too much of the tax on the highest incomes."
            )
        return note
    return ""


def _incidence_note(policy: Any) -> str:
    """Who is assumed to bear a tax that is not paid on a person's own return."""
    if isinstance(policy, PayrollTaxPolicy) and not policy.expand_niit_to_passthrough:
        return (
            "I assume workers bear both halves of the payroll tax, including the half their "
            "employers send in, as published tables usually do."
        )
    return ""


def table_notes(policy: Any, analysis: DistributionalAnalysis) -> list[str]:
    """What a reader needs to know about this table beyond the figures in it."""
    if analysis.published is not None:
        return list(analysis.published.notes)
    notes: list[str] = []
    if analysis.engine in ("microsim", "score"):
        year = analysis.year if analysis.engine == "score" else first_year_in_force(policy)
        law = policy_to_microsim_law(policy, year)
        if law is not None:
            if analysis.engine == "score":
                # A bill whose families are not all counted on the survey says how they were made.
                own = getattr(policy, "families_note", "").format(year=year)
                notes += [own or law.note, SCORED_FAMILIES_NOTE.format(year=year)]
            else:
                notes.append(law.note)
            if _changes_salt(law):
                notes += [SALT_TEST_NOTE, SALT_COUNT_NOTE]
    else:
        notes += [_bracket_split_note(policy), _incidence_note(policy)]
    return [note for note in notes if note]


__all__ = [
    "FULL_YEAR_SHARE",
    "ScoreYear",
    "TableScale",
    "counts_measured",
    "own_total",
    "score_year",
    "table_notes",
    "table_scale",
]
