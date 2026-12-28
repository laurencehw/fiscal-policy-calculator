"""
The calculator beside two open-source tax models, on options CRS ran through both.

Registered in ``planning/lanes/REVIEW_crs_cross_check.md`` before any score here was
computed. The report is CRS R49052 (July 30, 2026), *A Comparison of Two Open-Source Tax
Microsimulation Models*: the Yale Budget Lab's Tax-Simulator and the Policy Simulation
Library's Tax-Calculator, each on its own default settings.

This is a comparison between models. It is not one of the three kinds of check, it enters
no average and no limit, and no input of the calculator is set from it. An option is scored
only if the calculator could express it on the day the plan was written, with no new code
and no typed-in amount for the effect. The others are listed with the reason.

The calculator gives a figure before and after its responses, and the report says which
responses each model has. ``Option.faces`` says which figure stands beside which model. The
plan fixed that, and recorded the calculator's answers, before the report's table was opened.
"""

from __future__ import annotations

import csv
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from ..edition import COMPARISON_EDITION, on_edition
from ..policies_core import CapitalGainsPolicy, Policy, PolicyType, TaxPolicy

REPORT = {
    "number": "R49052",
    "title": "A Comparison of Two Open-Source Tax Microsimulation Models",
    "publisher": "Congressional Research Service",
    "date": "2026-07-30",
    "url": "https://www.everycrsreport.com/reports/R49052.html",
}
#: Table 2 of the report, transcribed.
FIGURES_CSV = Path(__file__).resolve().parents[1] / "data_files" / "validation" / "crs_r49052.csv"

FIRST_YEAR = 2026

TAX_SIMULATOR = "tax_simulator"
TAX_CALCULATOR = "tax_calculator"
MODELS = {
    TAX_SIMULATOR: {
        "name": "Tax-Simulator",
        "owner": "Yale Budget Lab",
        "years": "fiscal years 2026 to 2035",
    },
    TAX_CALCULATOR: {
        "name": "Tax-Calculator",
        "owner": "Policy Simulation Library",
        "years": "calendar years 2026 to 2035",
    },
}

#: The model whose ten years are calendar years. The calculator is run on whole tax years
#: to stand beside it, and on fiscal years beside the other one.
ON_CALENDAR_YEARS = {TAX_CALCULATOR}

BEFORE = "before_response"
AFTER = "after_response"

#: Table 2 prints option 11 in two parts. This is the payroll tax alone, in revenue over ten
#: years. The other part is the income tax that each model loses as taxed pay falls.
SOCIAL_SECURITY_OPTION = 11
PAYROLL_PART = {TAX_SIMULATOR: 2814.0, TAX_CALCULATOR: 2899.5}

#: 26 U.S.C. 1(j): the last of the seven brackets.
TOP_BRACKET = 7


def _top_rate() -> Policy:
    from ..cbo_tax_parameters import bracket_floor
    from ..policies_core import THRESHOLD_INDEXATION_STATUTORY

    return TaxPolicy(
        name="Top rate 39.6%",
        description="The 37% rate goes to 39.6%",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.026,
        # The floors come from the law, by filing status and year. This one, a single filer's in
        # the year of the IRS tables, is where the share of gains and dividends is measured.
        affected_income_threshold=bracket_floor(COMPARISON_EDITION, TOP_BRACKET, "single", 2023),
        threshold_indexation=THRESHOLD_INDEXATION_STATUTORY,
        threshold_bracket_index=TOP_BRACKET,
        start_year=FIRST_YEAR,
        duration_years=10,
    )


def _all_rates() -> Policy:
    return TaxPolicy(
        name="All ordinary rates down 2 points",
        description="The seven rates go to 8, 10, 20, 22, 30, 33 and 35%",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=-0.02,
        affected_income_threshold=0,
        start_year=FIRST_YEAR,
        duration_years=10,
    )


def _top_gains_rate() -> Policy:
    from ..data.capital_gains import LTCG_RATE_BRACKETS

    return CapitalGainsPolicy(
        name="Top gains rate 18%",
        description="The 20% rate on long-term gains and qualified dividends goes to 18%",
        policy_type=PolicyType.CAPITAL_GAINS_TAX,
        rate_change=-0.02,
        affected_income_threshold=LTCG_RATE_BRACKETS[-1][0],
        # Zero leaves both to the IRS table.
        baseline_capital_gains_rate=0.0,
        baseline_realizations_billions=0.0,
        start_year=FIRST_YEAR,
        duration_years=10,
    )


def _lower_salt_cap() -> Policy:
    from ..tax_expenditures_core import SaltCapBaseline, TaxExpenditurePolicy, TaxExpenditureType

    return TaxExpenditurePolicy(
        name="SALT cap of $10,000",
        description="The cap is $10,000 for everyone in 2026 to 2029",
        policy_type=PolicyType.TAX_DEDUCTION,
        expenditure_type=TaxExpenditureType.SALT,
        # "expand" is the module's name for any move of the cap from one path to another.
        action="expand",
        salt_baseline=SaltCapBaseline.CURRENT_LAW,
        salt_reform_path=SaltCapBaseline.PERMANENT_10K,
        start_year=FIRST_YEAR,
        duration_years=10,
    )


def _no_social_security_cap() -> Policy:
    from ..payroll import create_ss_eliminate_cap

    return create_ss_eliminate_cap(start_year=FIRST_YEAR)


@dataclass(frozen=True)
class Option:
    """One of the report's eleven options. Exactly one of ``build`` and ``left_out`` is set."""

    number: int
    label: str
    build: Callable[[], Policy] | None = None
    left_out: str | None = None
    #: Which of the calculator's figures stands beside each model.
    faces: dict[str, str] = field(default_factory=dict)
    #: Whether its figures were read before the method was fixed.
    read_before: bool = False


_BOTH_BEFORE = {TAX_SIMULATOR: BEFORE, TAX_CALCULATOR: BEFORE}
_SIMULATOR_RESPONDS = {TAX_SIMULATOR: AFTER, TAX_CALCULATOR: BEFORE}

OPTIONS: tuple[Option, ...] = (
    Option(
        1,
        "Raise the top rate from 37% to 39.6%",
        _top_rate,
        faces=_BOTH_BEFORE,
        read_before=True,
    ),
    Option(2, "Lower all seven ordinary rates by 2 points", _all_rates, faces=_BOTH_BEFORE),
    Option(
        3,
        "Tax long-term gains and qualified dividends as ordinary income",
        left_out=(
            "The calculator changes a gains rate by the same number of points in every bracket it "
            "reaches, and here the number differs by bracket."
        ),
    ),
    Option(
        4,
        "Lower the top rate on long-term gains and qualified dividends from 20% to 18%",
        _top_gains_rate,
        faces=_SIMULATOR_RESPONDS,
    ),
    Option(
        5,
        "Raise the deduction for business income (section 199A) from 20% to 25%",
        left_out="The calculator has only CBO's amount for the deduction as it is.",
    ),
    Option(
        6,
        "Hold the SALT cap at $10,000 in 2026 to 2029",
        _lower_salt_cap,
        faces=_BOTH_BEFORE,
    ),
    Option(
        7,
        "Double the SALT cap for married couples and keep the cap of 2029",
        left_out="The calculator's cap is one amount for single filers and couples.",
    ),
    Option(
        8,
        "Raise the income thresholds of the net investment income tax",
        left_out="The calculator does not count that tax's base by threshold.",
    ),
    Option(
        9,
        "Extend the net investment income tax to active business income",
        left_out="The calculator repeats CBO's published amount, so a comparison would test CBO.",
    ),
    Option(
        10,
        "Make the child and dependent care credit refundable",
        left_out="The calculator does not model this credit.",
    ),
    Option(
        11,
        "Subject all earnings to the 12.4% Social Security tax",
        _no_social_security_cap,
        faces=_SIMULATOR_RESPONDS,
    ),
)


@lru_cache(maxsize=1)
def calculator_figures() -> dict[int, dict[str, dict[str, float]]]:
    """Ten-year change in the deficit for each scored option, on each model's own years.

    Each has two figures, before and after responses.
    """
    from ..scoring import FiscalPolicyScorer

    figures: dict[int, dict[str, dict[str, float]]] = {}
    with on_edition(COMPARISON_EDITION):
        for option in OPTIONS:
            if option.build is None:
                continue
            figures[option.number] = {}
            for model in MODELS:
                policy = option.build()
                policy.calendar_years = model in ON_CALENDAR_YEARS  # type: ignore[attr-defined]
                result = FiscalPolicyScorer(start_year=FIRST_YEAR).score_policy(policy)
                figures[option.number][model] = {
                    BEFORE: -float(np.sum(result.static_revenue_effect)),
                    AFTER: float(np.sum(result.final_deficit_effect)),
                }
    return figures


@lru_cache(maxsize=1)
def model_figures() -> dict[tuple[int, str], float]:
    """Ten-year change in the deficit, by option and model. The report prints revenue."""
    with FIGURES_CSV.open(encoding="utf-8", newline="") as handle:
        rows = csv.DictReader(line for line in handle if not line.startswith("#"))
        return {(int(row["option"]), row["model"]): -float(row["total"]) for row in rows}


def cross_check() -> dict[str, Any]:
    """The report's eleven options, with the calculator's figures where it has them.

    ``calculator`` has them by model, because the two models count different years.
    ``gap_pct`` is the calculator's figure over the model's, less one, for the figure that
    faces that model. ``models_apart_pct`` is the larger of the two models over the smaller,
    less one.
    """
    mine = calculator_figures()
    theirs = model_figures()
    options = []
    for option in OPTIONS:
        figures = {model: theirs[option.number, model] for model in MODELS}
        low, high = sorted(abs(value) for value in figures.values())
        calculator = mine.get(option.number)
        options.append({
            "number": option.number,
            "label": option.label,
            "read_before": option.read_before,
            "left_out": option.left_out,
            "calculator": calculator,
            "models": {
                model: {
                    "ten_year_billions": value,
                    "faces": option.faces.get(model),
                    "gap_pct": (
                        (calculator[model][option.faces[model]] / value - 1.0) * 100.0
                        if calculator
                        else None
                    ),
                }
                for model, value in figures.items()
            },
            "models_apart_pct": (high / low - 1.0) * 100.0,
        })
    no_cap = mine[SOCIAL_SECURITY_OPTION]
    kept = {model: -theirs[SOCIAL_SECURITY_OPTION, model] / PAYROLL_PART[model] for model in MODELS}
    # On calendar years the calculator's part is the same to a tenth of a point.
    kept["calculator"] = no_cap[TAX_SIMULATOR][AFTER] / no_cap[TAX_SIMULATOR][BEFORE]
    return {
        "report": REPORT,
        "models": MODELS,
        "options": options,
        "social_security": {
            #: The new payroll tax alone, on each model's own years.
            "payroll_tax_billions": {
                model: {"model": PAYROLL_PART[model], "calculator": -no_cap[model][BEFORE]}
                for model in MODELS
            },
            #: The part of that tax which is lost again as taxed pay falls.
            "lost_pct": {key: (1.0 - share) * 100.0 for key, share in kept.items()},
        },
    }
