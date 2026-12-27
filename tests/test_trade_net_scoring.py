"""What is said beside a tariff's score, and the figures it rests on.

The older app prints one sentence under the headline and three figures for consumers.
``tariff_scoring_inputs.csv`` is the record of the inputs the module used until
27 December 2026. Nothing reads it any more except these tests.
"""

import csv
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from fiscal_model.policies import PolicyType, TaxPolicy
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.tariff_model import offset_rate
from fiscal_model.trade import (
    CONSUMER_SHARE,
    RETALIATION,
    create_all_imports_2_points,
    create_end_metals_tariffs,
    create_end_tariffs_since_2025,
    create_reciprocal_tariffs,
    create_trump_china_60,
    create_trump_universal_10,
)
from fiscal_model.ui.tabs.distribution_analysis import _render_tariff_consumer_impact
from fiscal_model.ui.tabs.results_summary import tariff_net_caption

TRADE_DATA = Path(__file__).parent.parent / "fiscal_model" / "data_files" / "trade"

FACTORIES = (
    create_end_tariffs_since_2025,
    create_end_metals_tariffs,
    create_all_imports_2_points,
    create_trump_universal_10,
    create_trump_china_60,
    create_reciprocal_tariffs,
)


def _rows(name: str) -> list[dict[str, str]]:
    with (TRADE_DATA / name).open(encoding="utf-8") as fh:
        return list(csv.DictReader(line for line in fh if not line.startswith("#")))


def _scored(policy):
    policy.start_year = 2026
    scorer = FiscalPolicyScorer(start_year=2026, use_real_data=False)
    return policy, scorer.score_policy(policy, dynamic=False)


class _FakeStreamlit:
    """Enough Streamlit to render a panel and collect what it prints."""

    def __init__(self):
        self.captions: list[str] = []
        self.metrics: dict[str, str] = {}

    def markdown(self, *args, **kwargs):
        pass

    subheader = code = markdown

    def caption(self, body="", *args, **kwargs):
        self.captions.append(body)

    def columns(self, count):
        return [self] * count

    def metric(self, label, value, **kwargs):
        self.metrics[label] = value

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class TestTheOffset:
    """Income and payroll taxes lost for each dollar of duties."""

    def test_it_is_the_joint_committees_path_year_by_year(self):
        rows = _rows("income_payroll_offset_path.csv")
        assert [int(row["year"]) for row in rows] == list(range(2025, 2036))
        for row in rows:
            assert offset_rate(int(row["year"])) == float(row["offset"])
        assert offset_rate(2036) == offset_rate(2035)

    def test_it_comes_off_the_duties_that_are_left(self):
        policy = create_trump_universal_10()
        policy.start_year, policy.calendar_years = 2026, True
        for year in (2026, 2030, 2035):
            parts = policy.in_year(year)
            left = parts.owed - parts.lost_to_response
            assert parts.lost_in_other_taxes == pytest.approx(offset_rate(year) * left)


class TestTheRecordOfTheOldInputs:
    def test_every_row_still_has_its_source(self):
        rows = _rows("tariff_scoring_inputs.csv")
        assert rows
        for row in rows:
            assert row["source"].strip(), row["key"]
            assert row["url"].strip(), row["key"]

    def test_a_superseded_row_is_kept_rather_than_deleted(self):
        rows = {row["key"]: row for row in _rows("tariff_scoring_inputs.csv")}
        superseded = {key for key, row in rows.items() if row["role"] == "superseded"}
        assert {"steel_derivative_imports_billions", "auto_usmca_exempt_share"} <= superseded


class TestTheSentenceUnderTheScore:
    @pytest.mark.parametrize("factory", FACTORIES)
    def test_it_gives_the_parts_of_the_score_above_it(self, factory):
        policy, result = _scored(factory())
        note = tariff_net_caption(policy, result)
        totals = policy.trade_summary()
        assert f"\\${abs(float(np.sum(result.final_deficit_effect))):,.1f}B: " in note
        for part in ("duties_owed", "lost_to_response", "lost_in_other_taxes"):
            assert f"\\${abs(totals[part]):,.1f}B" in note, part
        assert note.startswith("The tariffs that end would raise" if policy.ends else "The tariff raises")
        assert "-\\$" not in note

    def test_it_says_what_the_score_leaves_out(self):
        note = tariff_net_caption(*_scored(create_trump_universal_10()))
        assert "tariffs that other countries impose in return" in note
        assert "the size of the economy" in note

    def test_no_other_policy_gets_one(self):
        policy = TaxPolicy(
            name="Tax", description="Tax", policy_type=PolicyType.INCOME_TAX, rate_change=0.01
        )
        assert tariff_net_caption(policy, SimpleNamespace(years=range(2026, 2036))) == ""


class TestTheConsumerPanel:
    @pytest.mark.parametrize("factory", (create_end_tariffs_since_2025, create_trump_china_60))
    def test_it_prints_the_modules_own_figures_for_one_year(self, factory):
        policy, _ = _scored(factory())
        page = _FakeStreamlit()
        _render_tariff_consumer_impact(page, policy)
        totals = policy.trade_summary()
        sign = "-" if policy.ends else "+"
        assert page.metrics == {
            "Consumer costs a year": f"{sign}${abs(totals['consumer_cost']) / 10:,.1f}B",
            "Per household a year": f"{sign}${abs(totals['household_cost']):,.0f}",
            "Exports lost to retaliation a year": (
                f"{sign}${abs(totals['retaliation_cost']) / 10:,.1f}B"
            ),
        }

    def test_it_calls_its_two_shares_assumptions(self):
        policy, _ = _scored(create_trump_universal_10())
        page = _FakeStreamlit()
        _render_tariff_consumer_impact(page, policy)
        (note,) = page.captions
        assert f"{CONSUMER_SHARE:.0%}" in note
        assert f"{RETALIATION:.0%}" in note
        assert "this app's own assumptions" in note
