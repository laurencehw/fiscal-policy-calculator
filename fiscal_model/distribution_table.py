"""
Put a "Who pays" table on its score's year and dollars, and say how it was made.

A published table, the household file or the bracket method says how a tax change
is split across income groups. The score says how large the change is and when it
happens. The two used to be printed side by side, with totals that could differ
several times over. Here one factor puts every group on the score's own effect in
one fiscal year, before any behavioral response. Shares do not change, and the
table adds up to the page. See ``planning/lanes/REVIEW_who_pays_tables.md``.

A proposal scored family by family needs none of that. Its table is the score, but for the
returns that dependents file themselves. A family's table has no row for those, so the factor
spreads what they get over all groups.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from .distribution_core import DistributionalAnalysis
from .distribution_laws import MicrosimLaw, policy_to_microsim_law
from .edition import current_edition
from .pay_by_income import rates_changed
from .payroll import PayrollTaxPolicy
from .salt_itemizers import growth_since_2023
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
_SHARES_OUT_A_TOTAL = (TaxExpenditurePolicy,)

#: The two figures are from the test in ``validation/benchmark_runners.py``, and
#: ``tests/test_benchmark_runners.py`` checks that they still match it.
SALT_TEST_NOTE = (
    "I checked this calculation against the Joint Committee on Taxation's table for ending a "
    "$10,000 cap. It gives 43% of that tax cut to families with income below $500,000, and the "
    "Joint Committee gives them 29%. So the shares here for groups below $500,000 are probably "
    "too high. It has 17 million families paying less, at 2023 incomes, where the Joint "
    "Committee has 13 million for 2019."
)
#: The same for a proposal that ends one of two itemized deductions.
DEDUCTION_TEST_NOTE = (
    "I checked this calculation against the Joint Committee on Taxation's table for 2026. It puts "
    "{calculated}% of this tax on the 4 million families with the highest incomes, from about "
    "$460,000, and the Joint Committee puts {published}% on them. In every class of income the "
    "two shares are within {points} points of each other."
)
SALT_DEDUCTION_TEST_NOTE = DEDUCTION_TEST_NOTE.format(calculated=20, published=20, points=3)
MORTGAGE_TEST_NOTE = DEDUCTION_TEST_NOTE.format(calculated=31, published=27, points=4)


#: The same for two published tables that split a payroll tax. The incomes are those of the
#: table's year.
MAXIMUM_TEST_NOTE = (
    "I checked this calculation against the Penn Wharton Budget Model's table for raising the cap "
    "to $300,000. It puts 15% of that tax on families between the 80th and the 95th percentile of "
    "income, and Penn Wharton puts 26% on them. So the shares here for incomes from about "
    "${low:,.0f} to ${high:,.0f} may be too low."
)
#: Income in 2023 at those two percentiles of the families in the payroll tables.
INCOMES_80TH_TO_95TH = (112_000.0, 250_000.0)
PAYROLL_TEST_NOTE = (
    "I checked this calculation against the Treasury's table of who pays today's payroll taxes. "
    "In every tenth of families its share of the tax is within 2 points of the Treasury's."
)

FAMILIES_NOTE = (
    "The families come from the Census Bureau's survey of 2023 incomes. For {year} they have the "
    "number of people and the incomes that the Congressional Budget Office projects."
)
#: The count of families is checked in ``tests/test_who_pays_tables.py``.
SCORED_FAMILIES_NOTE = (
    f"{FAMILIES_NOTE} They include "
    "people who do not file a tax return today, because a credit that is paid out can reach them "
    "too. About 12 million of the families have no income that counts for tax, many of them "
    "living on Social Security, and they make up about a third of the lowest fifth."
)
#: The opening for a table that is the score itself.
SCORED_BY_FAMILY_NOTE = (
    "The score adds up families one by one, so this table is the score itself, split by income."
)
#: Who gets one of the deductions that end after 2028. The split inside a class is an assumption.
CLAIMS_NOTE = (
    "The survey does not say who claims this deduction. The Treasury counted the claims for 2025 "
    "below $100,000 of income, from $100,000 to $200,000, and above. Inside each of these classes "
    "I assume that a family's income changes neither its chance of claiming nor the amount."
)
OLDER_PEOPLE_NOTE = (
    "Each person of 65 and over gets the deduction that the law allows at the family's income. "
    "It saves nothing to a family that owes no income tax."
)
#: ``tests/test_temporary_deductions.py`` checks the two sizes.
DEPENDENTS_NOTE = (
    "Dependents who file their own return, such as {who}, are not families here. They get {share} "
    "of this tax cut, and the table spreads it over all groups in proportion."
)
#: The Tax Policy Center's shares are in its Briefing Book, "What are the tax deductions for tips
#: and overtime pay, and who benefits from them?" (August 2026, from its tables T26-0082 and
#: T26-0083), read on January 1, 2027. ``tests/test_temporary_deductions.py`` checks that the
#: calculator's shares still match.
HIGHEST_FIFTH_NOTE = (
    "The Tax Policy Center's table for 2026 gives {published}% of this tax cut to the fifth of "
    "families with the highest incomes, by a broader measure of income. This one gives them "
    "{calculated}%, so the share here for the highest fifth may be too low."
)
HIGHEST_FIFTH_SHARES = {"tips": (21, 12), "overtime": (47, 25)}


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


def _deduction_test_note(law: MicrosimLaw) -> str:
    """The published table that a proposal about an itemized deduction was compared with."""
    if "mortgage_interest_limit" in law.reform:
        return MORTGAGE_TEST_NOTE
    if law.reform.get("salt_cap") == 0.0:
        return SALT_DEDUCTION_TEST_NOTE
    return SALT_TEST_NOTE if "salt_cap" in law.baseline or "salt_cap" in law.reform else ""


def counts_measured(policy: Any, analysis: DistributionalAnalysis) -> bool:
    """Whether the table can say how many families pay more or less.

    Only the household file and a score built from families count them one by one.
    """
    if analysis.engine == "score":
        return True
    return analysis.engine == "microsim" and (
        isinstance(policy, PayrollTaxPolicy)
        or policy_to_microsim_law(policy, analysis.year) is not None
    )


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
        f"{SOI_BASE_YEAR}, times how far its tax rate is above {limit:.0%}. "
        "Each class takes the rate at the bottom of its income range, so "
        f"nobody below ${floors[first]:,.0f} is shown paying, although some people between "
        f"${floors[first - 1]:,.0f} and ${floors[first]:,.0f} face a higher rate than {limit:.0%}."
    )


def _temporary_deduction_notes(policy: TemporaryDeductionPolicy, year: int) -> list[str]:
    """Who gets one of the four deductions that end after 2028, and the check on it."""
    families = FAMILIES_NOTE.format(year=year)
    if policy.deduction == "senior":
        parents = DEPENDENTS_NOTE.format(who="parents who live with a child", share="less than 1%")
        return [OLDER_PEOPLE_NOTE, families, parents]
    students = DEPENDENTS_NOTE.format(who="students with a job", share="about 1%")
    notes = [CLAIMS_NOTE, families, students]
    if policy.deduction in HIGHEST_FIFTH_SHARES:
        published, calculated = HIGHEST_FIFTH_SHARES[policy.deduction]
        notes.append(HIGHEST_FIFTH_NOTE.format(published=published, calculated=calculated))
    return notes


def _bracket_split_note(policy: Any) -> str:
    """Where the bracket method's split across incomes comes from."""
    if isinstance(policy, TaxExpenditurePolicy):
        return _deduction_limit_note(policy)
    return ""


def _payroll_notes(policy: PayrollTaxPolicy, year: int) -> list[str]:
    """Whose pay a payroll tax table counts, who is taken to bear the tax, and the check on it."""
    if policy.expand_niit_to_passthrough:
        return [
            "The IRS counts profits from S corporations by class of income. I spread this tax "
            "like those profits, as far as a family's income is above the tax's limit, and I "
            "take the partners it would reach to be spread the same way."
        ]
    notes = [
        "The survey has too much pay at high incomes. For this table I therefore weight its "
        "families again, until each class of income above $10,000 has the wages, the "
        "self-employment tax and the high pay taxed by Medicare that the IRS counted for 2023.",
        "I assume workers bear both halves of the payroll tax, including the half their "
        "employers send in, as published tables usually do.",
    ]
    starts = [low for low, _, _ in rates_changed(policy, year)]
    if starts and min(starts) > 0:
        growth, _ = growth_since_2023(current_edition(), year)
        low, high = (round(income * growth, -4) for income in INCOMES_80TH_TO_95TH)
        notes.append(MAXIMUM_TEST_NOTE.format(low=low, high=high))
    elif starts:
        notes.append(PAYROLL_TEST_NOTE)
    return notes


def table_notes(policy: Any, analysis: DistributionalAnalysis) -> list[str]:
    """What a reader needs to know about this table beyond the figures in it."""
    if analysis.published is not None:
        return list(analysis.published.notes)
    if isinstance(policy, PayrollTaxPolicy):
        return _payroll_notes(policy, analysis.year)
    if isinstance(policy, TemporaryDeductionPolicy):
        return [SCORED_BY_FAMILY_NOTE, *_temporary_deduction_notes(policy, analysis.year)]
    notes: list[str] = []
    if analysis.engine in ("microsim", "score"):
        year = analysis.year
        law = policy_to_microsim_law(policy, year)
        if law is not None:
            if analysis.engine == "score":
                # A bill whose families are not all counted on the survey says how they were made.
                own = getattr(policy, "families_note", "").format(year=year)
                notes += [own] if own else [SCORED_BY_FAMILY_NOTE, law.note]
                notes.append(SCORED_FAMILIES_NOTE.format(year=year))
            else:
                notes.append(law.note)
            notes.append(_deduction_test_note(law))
    else:
        notes.append(_bracket_split_note(policy))
    return [note for note in notes if note]


__all__ = [
    "FULL_YEAR_SHARE",
    "MAXIMUM_TEST_NOTE",
    "MORTGAGE_TEST_NOTE",
    "PAYROLL_TEST_NOTE",
    "SALT_DEDUCTION_TEST_NOTE",
    "SALT_TEST_NOTE",
    "ScoreYear",
    "TableScale",
    "counts_measured",
    "own_total",
    "score_year",
    "table_notes",
    "table_scale",
]
