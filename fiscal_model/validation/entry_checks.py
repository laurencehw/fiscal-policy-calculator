"""
Checks a new validation row must pass at entry.

The CBO 2027 blind test scored three AGI surtaxes on the taxable-income column
because the AGI rule lived in a by-id map nobody was forced to consult
(``planning/lanes/REVIEW_cbo_options_2027_blind.md``, outturn). These checks
read the row alone. A legacy lookup that could supply an answer does not
satisfy them, and neither does a description that happens not to say "AGI".
"""

from __future__ import annotations

import re

from ..spending_outlays import load_outlay_profiles
from .cbo_scores import CBOScore, validation_shape

INCOME_BASE_COLUMNS = ("agi", "taxable_income")

_AGI_WORDS = re.compile(r"\bAGI\b|adjusted\s+gross\s+income", re.IGNORECASE)


def mentions_agi(score: CBOScore) -> bool:
    """Whether the row's own text states the reform on adjusted gross income."""
    return bool(_AGI_WORDS.search(f"{score.name} {score.description} {score.notes or ''}"))


def entry_problems(
    score: CBOScore, *, entered_on_taxable_income_in_error: frozenset[str] = frozenset()
) -> list[str]:
    """Every reason this row may not be entered. Empty means it may.

    ``entered_on_taxable_income_in_error`` names rows already scored on the
    wrong column and kept as entered; it exists so that history can be stated,
    not so a new row can pass.
    """
    problems: list[str] = []
    shape = validation_shape(score)
    if shape == "rate_level" and not score.scoring_vintage:
        problems.append(
            f"{score.policy_id}: a rate level is priced against a baseline "
            "law, so scoring_vintage must be stated on the row"
        )
    if shape in ("ordinary_rate", "rate_level"):
        column = score.income_base_column
        if column not in INCOME_BASE_COLUMNS:
            problems.append(
                f"{score.policy_id}: income_base_column must be one of "
                f"{INCOME_BASE_COLUMNS}, stated on the row; got {column!r}"
            )
        elif column == "agi" and not score.agi_base_source_sentence:
            problems.append(
                f"{score.policy_id}: income_base_column='agi' needs the "
                "source's own sentence in agi_base_source_sentence"
            )
        elif column == "taxable_income":
            if score.agi_base_source_sentence:
                problems.append(
                    f"{score.policy_id}: an AGI source sentence on a row "
                    "declared taxable_income"
                )
            if mentions_agi(score) and (
                score.policy_id not in entered_on_taxable_income_in_error
            ):
                problems.append(
                    f"{score.policy_id}: the row's text states adjusted gross "
                    "income but it declares the taxable-income column"
                )
    if shape == "spending":
        if score.outlay_account_class not in load_outlay_profiles():
            problems.append(
                f"{score.policy_id}: outlay_account_class must be stated on "
                f"the row; got {score.outlay_account_class!r}"
            )
    return problems


__all__ = ["INCOME_BASE_COLUMNS", "entry_problems", "mentions_agi"]
