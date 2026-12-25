"""
What cell calibration moves downstream, recorded as measurements.

Cell calibration is the default population since R6c
(``planning/lanes/R6c_salt_mechanism_and_calibration_default.md``); before that
it was opt-in (``planning/lanes/R6_microdata_cell_calibration.md``). This file
records, raw CPS file against the calibrated default, what the swap does to the
three derived credits rows. It does **not** assert that calibration improves
anything. It used to record the seven distributional benchmarks too; they were
withdrawn in December 2026 (``planning/lanes/REVIEW_distribution_sources.md``).

If a number here moves, an upstream module changed; update the record with the
new measurement and say why, never retune the calibration to restore a figure.
"""

from __future__ import annotations

import pandas as pd
import pytest

import fiscal_model.credits_microdata as credits_microdata
from fiscal_model.credits_factory import (
    create_biden_ctc_2021,
    create_biden_eitc_childless,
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
            (create_biden_ctc_2021, -1528.5, -1440.5),
            (create_ctc_permanent_extension, -714.2, -799.6),
            (create_biden_eitc_childless, -110.4, -176.8),
        ],
    )
    def test_derived_credits_score_on_the_two_populations(
        self, monkeypatch, raw, factory, raw_10yr, calibrated_10yr
    ):
        """Recorded movement of the derived (not fitted) credits rows, $B over ten years.

        The default population is the calibrated one (R6c); the raw CPS file is
        swapped in to record what it gave.
        """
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
