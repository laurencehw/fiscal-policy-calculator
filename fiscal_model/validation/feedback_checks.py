"""
The view with economic feedback beside CBO's own estimates of three laws.

:func:`fiscal_model.economic_feedback.work_through` takes yearly amounts, so it can be run on
a law that CBO has estimated. CBO's score of the law and its change in work go in. What comes
out, the return from a changed economy and the cost of changed interest rates, stands beside
what CBO printed.

:func:`check_on_work` is about the step that those three skip. It puts CBO's change in tax rates
under the 2025 law through the calculator's step on work. :func:`check_on_rates` asks whether the
calculator finds that change in rates itself
(``planning/lanes/REVIEW_rates_under_the_2025_law.md``).

These are not tests of the calculator's scores and are never averaged with them. They are not
blind either: every one of these estimates had been opened before the method was fixed
(``planning/lanes/REVIEW_economic_feedback.md``, sections 6, 8 and 14).
"""

from __future__ import annotations

from collections.abc import Callable
from itertools import pairwise
from typing import NamedTuple

import numpy as np

from fiscal_model.cbo_baseline_data import budget_tables, economic_tables
from fiscal_model.economic_feedback import (
    Economy,
    Feedback,
    Proposal,
    in_steps,
    interest_on_yearly,
    people,
    published,
    work_through,
)


class Line(NamedTuple):
    """One figure of the comparison."""

    what: str
    unit: str
    cbo: float
    here: float


class Check(NamedTuple):
    """One law."""

    id: str
    law: str
    years: str
    document: str
    url: str
    goes_in: str
    lines: tuple[Line, ...]


def _economy(gdp: list[float], debt: list[float], first_year: int, growth: float) -> Economy:
    """``debt`` starts with the end of the year before ``first_year``.

    Nobody compares jobs here, so the number of people does not matter much. It is taken from
    the oldest projection on file.
    """
    years = [first_year + step for step in range(len(gdp))]
    return Economy(
        gdp=np.array(gdp, dtype=float),
        debt=np.array(debt[1:], dtype=float),
        opening_debt=float(debt[0]),
        labor_force=people("labor_force", "cbo_feb_2024", years),
        employment=people("employment", "cbo_feb_2024", years),
        growth=growth,
    )


def _law_of_2025() -> Check:
    """H.R. 1 as the House passed it, by CBO's dynamic estimate of June 2025."""
    years = range(2025, 2035)
    budget, economy = budget_tables()["cbo_jan_2025"], economic_tables()["cbo_jan_2025"]
    real = np.array([economy["real_gdp"][year] for year in years])
    projection = Economy(
        gdp=np.array([economy["nominal_gdp"][year] for year in years]),
        debt=np.array([budget["debt_held_by_public"][year] for year in years]),
        opening_debt=budget["debt_held_by_public"][2024],
        labor_force=people("labor_force", "cbo_jan_2025", list(years)),
        employment=people("employment", "cbo_jan_2025", list(years)),
        growth=float(np.mean(real[1:] / real[:-1] - 1.0)),
    )
    # CBO prints two five-year sums. I spread each evenly over its years, the first from 2026.
    deficit = np.array([0.0, *[1756.0 / 4] * 4, *[660.0 / 5] * 5])
    hours = np.array([0.0, 0.9, *[0.6] * 8])
    answer = work_through(
        projection,
        Proposal(deficit, published("spent_broad") * deficit, hours, np.zeros(10)),
    )
    returned, existing = answer.revenue.sum(), answer.interest_on_existing_debt.sum()
    return Check(
        id="law_of_2025",
        law="The 2025 tax and spending law, as the House passed it",
        years="2025 to 2034",
        document="CBO, dynamic estimate of H.R. 1, June 2025",
        url="https://www.cbo.gov/system/files/2025-06/hr0001-dynamic-estimate.pdf",
        goes_in="CBO's score of $2,416 billion and its change in hours",
        lines=(
            Line("What the changed economy returns to the budget", "$B", 85.0, returned),
            Line("Interest on the debt that is there anyway", "$B", 441.0, existing),
            Line("Added to the deficit by both", "$B", 356.0, existing - returned),
            Line("Real GDP, average change", "%", 0.5, answer.output[1:].mean()),
            Line("10-year interest rate, average change", "points", 0.14, answer.long_rate[1:].mean()),
        ),
    )


def _law_of_2017() -> Check:
    """The tax act of 2017, by appendix B of CBO's outlook of April 2018."""
    # Fiscal years, from the calendar years of table D-1 on p. 140 of the outlook.
    calendar = [19391, 20362, 21369, 22247, 23079, 23937, 24857, 25832, 26849, 27866, 28957, 30087]
    gdp = [before / 4 + 3 * now / 4 for before, now in pairwise(calendar)]
    # Summary table 2, p. 4.
    debt = [14665, 15688, 16762, 17827, 18998, 20319, 21638, 22932, 24338, 25715, 27087, 28671]
    # Table B-3, p. 129, and table B-2, p. 115.
    deficit = np.array([194, 281, 307, 304, 263, 218, 183, 164, 36, -60, -46], dtype=float)
    potential = np.array([0.2, 0.4, 0.6, 0.8, 0.9, 0.9, 0.9, 0.9, 0.7, 0.6, 0.5])
    hours = np.array([0.2, 0.5, 0.7, 0.8, 0.8, 0.8, 0.8, 0.7, 0.5, 0.3, 0.1])
    # Almost all of it went to the top third of households and to companies.
    spent = 0.31
    answer = work_through(
        _economy(gdp, debt, 2018, growth=0.019),
        Proposal(
            deficit,
            spent * deficit,
            hours,
            potential - published("output_from_hours") * hours,
            capital_is_in_output=True,
        ),
    )
    returned = answer.revenue.sum()
    interest = answer.interest_on_existing_debt.sum() + _interest_beyond(answer, deficit)
    output = np.array([0.3, 0.6, 0.8, 0.9, 1.0, 0.9, 0.9, 0.9, 0.6, 0.6, 0.5])
    return Check(
        id="law_of_2017",
        law="The 2017 tax law",
        years="2018 to 2028",
        document="CBO, The Budget and Economic Outlook: 2018 to 2028, appendix B",
        url="https://www.cbo.gov/sites/default/files/115th-congress-2017-2018/reports/53651-outlook-appendixb.pdf",
        goes_in="CBO's yearly score, $1,843 billion in all, its potential output and its hours",
        lines=(
            Line("What the changed economy returns to the budget", "$B", 571.0, returned),
            Line("Interest, less what the smaller deficit saves", "$B", 110.0, interest),
            Line("Added to the deficit by both", "$B", -461.0, interest - returned),
            Line("Real GDP, average change", "%", float(output.mean()), answer.output.mean()),
            Line(
                "10-year interest rate, average change of the first five years",
                "points", 0.22, answer.long_rate[:5].mean(),
            ),
        ),
    )


def _spending_caps_of_2023() -> Check:
    """The caps on discretionary spending, by CBO's paper of July 2023 (first scenario)."""
    # An Update to the Budget Outlook: 2023 to 2033, table 1, p. 3.
    gdp = [27266, 28610, 29932, 31251, 32525, 33811, 35133, 36488, 37874, 39288]
    debt = [25767, 27388, 29246, 31054, 32866, 34895, 36830, 39015, 41347, 43861, 46709]
    deficit = -np.array([129, 202, 244, 280, 314, 343, 373, 404, 436, 469], dtype=float)
    # 45% defense. In the rest, about 27% is transfers and subsidies (p. 9).
    transfers = 0.55 * 0.27
    spent = 1.0 - transfers + transfers * published("spent_benefits")
    answer = work_through(
        _economy(gdp, debt, 2024, growth=0.018),
        Proposal(deficit, spent * deficit, np.zeros(10), np.zeros(10)),
    )
    returned = answer.revenue.sum()
    interest = answer.interest_on_existing_debt.sum() + _interest_beyond(answer, deficit)
    return Check(
        id="spending_caps_of_2023",
        law="The spending caps of 2023",
        years="2024 to 2033",
        document="CBO, How Caps on Discretionary Funding Would Affect the Economy, July 2023",
        url="https://www.cbo.gov/system/files/2023-07/59173-caps.pdf",
        goes_in="CBO's yearly score, $3,194 billion of savings",
        lines=(
            Line("What the changed economy returns to the budget", "$B", -13.0, returned),
            Line("Interest, less what the smaller return costs", "$B", -255.0, interest),
            Line("Added to the deficit by both", "$B", -242.0, interest - returned),
            Line("Real GDP in 2024", "%", -0.5, answer.output[0]),
            Line("Real GDP in 2033", "%", 0.2, answer.output[-1]),
        ),
    )


def _interest_beyond(answer: Feedback, deficit: np.ndarray) -> float:
    """Interest on the debt that the economy's answer adds, without that on the score itself."""
    return float(answer.interest_on_added_debt.sum() - interest_on_yearly(deficit).sum())


CHECKS: tuple[Callable[[], Check], ...] = (_law_of_2025, _law_of_2017, _spending_caps_of_2023)


def feedback_checks() -> list[Check]:
    return [check() for check in CHECKS]


def _hours_under_the_law_of_2025(last: float, average: float) -> float:
    """The average change in hours over 2025 to 2034, in percent, from a change in tax rates.

    The changes are shares of pay and of income in 2026, the first year they apply to. The tax
    rates that they are taken from are the calculator's, for the households in its file.
    """
    from fiscal_model.household_response import change_in_hours, rates_on_pay

    now = rates_on_pay(2026)
    kept, one = 1.0 - now.on_the_last_dollar, np.ones(1)
    in_full = change_in_hours(
        pay=one,
        kept=one * (kept + last),
        kept_after=one * kept,
        income_change=one * -100.0 * average / (1.0 - now.on_average + average),
        responses=one * now.response,
    )
    by_year = np.concatenate([[0.0], in_steps(np.full(9, in_full))])
    return float(by_year.mean())


def check_on_work() -> Check:
    """The step on work beside CBO's paper of June 2026 on the 2025 law."""
    last = published("law_of_2025_tax_on_last_dollar") / 100.0
    average = published("law_of_2025_tax_on_average") / 100.0
    return Check(
        id="work_under_the_law_of_2025",
        law="Work under the 2025 law",
        years="2025 to 2034",
        document="CBO, working paper 2026-06, June 2026",
        url="https://www.cbo.gov/system/files/2026-06/62267-Labor-Supply.pdf",
        goes_in=(
            f"CBO's change in the federal income tax in 2026: {-100 * last:.1f} points less on one more "
            f"dollar of pay and {-100 * average:.1f} points less on all income"
        ),
        lines=(
            Line(
                "Hours worked, average change",
                "%",
                published("law_of_2025_work"),
                _hours_under_the_law_of_2025(last, average),
            ),
        ),
    )


def check_on_rates() -> Check:
    """What the 2025 law does to the tax on pay, on the returns behind the scores.

    CBO compares with its projection of January 2025, and so does this.
    """
    from fiscal_model.law_of_2017 import LAST_EDITION, tax_on_pay

    before, after = tax_on_pay(LAST_EDITION, 2026)
    last = after.on_the_last_dollar - before.on_the_last_dollar
    average = after.on_average - before.on_average
    return Check(
        id="tax_on_pay_under_the_law_of_2025",
        law="Tax on pay under the 2025 law",
        years="2026",
        document="CBO, working paper 2026-06, June 2026",
        url="https://www.cbo.gov/system/files/2026-06/62267-Labor-Supply.pdf",
        goes_in="the law before it and the law itself, on the returns behind the scores",
        lines=(
            Line(
                "Income tax on one more dollar of pay",
                "points",
                published("law_of_2025_tax_on_last_dollar"),
                100.0 * last,
            ),
            Line(
                "Income tax over all income",
                "points",
                published("law_of_2025_tax_on_average"),
                100.0 * average,
            ),
            Line(
                "Hours worked with these two, average change over 2025 to 2034",
                "%",
                published("law_of_2025_work"),
                _hours_under_the_law_of_2025(last, average),
            ),
        ),
    )


__all__ = ["CHECKS", "Check", "Line", "check_on_rates", "check_on_work", "feedback_checks"]
