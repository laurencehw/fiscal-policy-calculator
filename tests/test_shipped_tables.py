"""The tables that come with the calculator are read once, whoever asks for them.

Every score made a loader of its own, and each of them read the IRS tables again. That was half of
the time that the first page of the older app took to open.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from fiscal_model.data.capital_gains import shipped_gains
from fiscal_model.data.irs_soi import FILING_STATUSES, IRSSOIData
from fiscal_model.policies import PolicyType, TaxPolicy
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.surtax import IncomeSurtaxPolicy

YEAR = max(IRSSOIData().get_filing_status_years_available())


def _score_once() -> None:
    scorer = FiscalPolicyScorer(start_year=2026)
    common = {"rate_change": 0.01, "affected_income_threshold": 400_000.0}
    scorer.score_policy(TaxPolicy(name="rate", description="x", policy_type=PolicyType.INCOME_TAX, **common))
    scorer.score_policy(IncomeSurtaxPolicy(name="surtax", description="x", policy_type=PolicyType.INCOME_TAX, **common))


def test_a_second_score_reads_no_table_again(monkeypatch):
    _score_once()
    read: list[str] = []
    real = pd.read_csv

    def counted(path, *args, **kwargs):
        read.append(Path(str(path)).parent.name)
        return real(path, *args, **kwargs)

    monkeypatch.setattr(pd, "read_csv", counted)
    _score_once()
    assert [folder for folder in read if folder in {"irs_soi", "capital_gains"}] == []


def test_what_one_caller_does_to_the_answer_stays_with_that_caller():
    first = IRSSOIData().get_bracket_distribution(YEAR)
    classes = len(first)
    first.clear()
    by_status = IRSSOIData().get_bracket_distribution_by_status(YEAR)
    by_status[FILING_STATUSES[0]].clear()
    by_status.pop(FILING_STATUSES[1])
    assert len(IRSSOIData().get_bracket_distribution(YEAR)) == classes
    again = IRSSOIData().get_bracket_distribution_by_status(YEAR)
    assert {status: len(cells) for status, cells in again.items()} == dict.fromkeys(FILING_STATUSES, classes)


def test_a_class_of_returns_cannot_be_changed():
    cell = IRSSOIData().get_bracket_distribution(YEAR)[-1]
    with pytest.raises(AttributeError):
        cell.taxable_income = 0.0


def test_a_loader_for_another_folder_keeps_to_itself(tmp_path):
    IRSSOIData().get_bracket_distribution(YEAR)
    with pytest.raises(FileNotFoundError):
        IRSSOIData(tmp_path).get_bracket_distribution(YEAR)


def test_the_gains_tables_have_one_loader():
    assert shipped_gains() is shipped_gains()
