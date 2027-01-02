"""What the match to the IRS's returns does to the credits that are worked out from families.

The survey's own returns are swapped in for the matched ones, and both answers are recorded.
The test does not say that the match makes anything better. If a number here moves, a module
upstream changed: record the new one and say why, and never change the match to get an old one
back. The figures of the survey's own returns are of December 28, 2026, when the file got fewer
heads of household (``planning/lanes/REVIEW_children_on_returns.md``). The matched ones are of
December 29, when each class got the IRS's amount of each kind of income
(``planning/lanes/REVIEW_income_mix.md``).
"""

from __future__ import annotations

import pandas as pd
import pytest

import fiscal_model.credits_microdata as credits_microdata
from fiscal_model.credits_factory import (
    create_biden_ctc_2021,
    create_ctc_permanent_extension,
)
from fiscal_model.data.cps_asec import load_tax_microdata


@pytest.fixture(scope="module")
def raw() -> pd.DataFrame:
    df, _ = load_tax_microdata()
    return df


class TestCreditsRows:
    @pytest.fixture(autouse=True)
    def _forget_what_the_raw_file_gave(self):
        yield
        credits_microdata._liability_change.cache_clear()

    @pytest.mark.parametrize(
        ("factory", "raw_10yr", "calibrated_10yr"),
        [
            (create_biden_ctc_2021, -1485.4, -1540.2),
            (create_ctc_permanent_extension, -768.9, -755.9),
        ],
    )
    def test_derived_credits_score_on_the_two_populations(
        self, monkeypatch, raw, factory, raw_10yr, calibrated_10yr, february_2026
    ):
        """What each credit costs over ten years, in $B."""
        original = credits_microdata._base_population
        keep = [c for c in original().columns if c in raw.columns]

        def score() -> float:
            policy = factory()
            policy.mode = "derived"
            annual = credits_microdata.derived_annual_for_policy(policy)
            assert annual is not None
            return round(annual * 10, 1)

        assert score() == pytest.approx(calibrated_10yr, abs=0.1)
        monkeypatch.setattr(credits_microdata, "_base_population", lambda: raw[keep].copy())
        credits_microdata._liability_change.cache_clear()
        assert score() == pytest.approx(raw_10yr, abs=0.1)
