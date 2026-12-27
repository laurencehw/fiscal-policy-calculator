"""CBO's lists of articles under Section 232, added up in September 2026 (lane R8).

``section232_hts_bases.csv`` was the base of the steel and car tariffs until 27 December
2026, when the tariff method began to read every good from ``tariff_goods.csv``. The file
stays as the record of that step, and as a second count of the same Census file.
"""

import csv
from pathlib import Path

import pytest

from fiscal_model.tariff_model import load_flows

CSV_PATH = (
    Path(__file__).parent.parent
    / "fiscal_model"
    / "data_files"
    / "trade"
    / "section232_hts_bases.csv"
)


def _rows() -> dict[str, dict[str, str]]:
    with CSV_PATH.open(encoding="utf-8") as fh:
        lines = [line for line in fh if not line.startswith("#")]
    return {row["key"]: row for row in csv.DictReader(lines)}


def _value(key: str) -> float:
    return float(_rows()[key]["value"])


class TestTranscription:
    def test_the_csv_parses_and_every_row_carries_a_ctam_path(self):
        rows = _rows()
        assert rows
        for key, row in rows.items():
            assert row["source"].strip(), f"{key} has no source"
            assert row["ctam_path"].strip(), f"{key} has no CTAM path"
            assert row["role"] in {"model_input", "context", "external_check"}

    def test_the_pinned_commit_is_named_in_the_header(self):
        """A transcription without a commit is not reproducible."""
        text = CSV_PATH.read_text(encoding="utf-8")
        assert "59ea68fd6a6f006ca240bc45100b634b3787c2a2" in text
        assert "conventional-tariff-analysis-model" in text

    def test_the_derivative_base_is_the_content_weighted_sum_cbo_computes(self):
        """`0.75 x high + 0.25 x low`, CBO's own shares at default.yaml:72-73."""
        share_high = _value("alum_steel_deriv_high_share")
        share_low = _value("alum_steel_deriv_low_share")
        assert (share_high, share_low) == (0.75, 0.25)
        assert _value("section232_deriv_content_base_billions") == pytest.approx(
            share_high * _value("section232_deriv_high_imports_billions")
            + share_low * _value("section232_deriv_low_imports_billions"),
            rel=1e-6,
        )

    def test_the_census_cross_checks_reproduce_the_earlier_transcription(self):
        """The proof that CBO's file is the same Census series, one vintage on.

        If these ever drift, the article lists are being aggregated over a
        different universe from the one `tariff_scoring_inputs.csv` measured
        independently in February 2025, and none of the rest follows.
        """
        # HS-73: transcribed independently at 0.0563 in Feb 2025.
        assert _value("ctam_census_hs73_existing_avg_tariff") == pytest.approx(0.0563, abs=5e-4)
        # All chapters: $76.6B of duty, 2.36%, in the earlier transcription.
        assert _value("ctam_census_all_chapters_cal_dut_billions") == pytest.approx(76.6, rel=0.01)


class TestTheTablesOfTodayAgree:
    """Two counts of one Census file, made three months apart by different scripts."""

    def test_the_duties_of_2024_are_the_same(self):
        flows = load_flows()
        assert float((flows.imports * flows.old).sum()) == pytest.approx(
            _value("ctam_census_all_chapters_cal_dut_billions"), rel=0.002
        )

    def test_only_returned_and_military_goods_are_missing(self):
        """They pay no duty. CBO leaves them out of its scores, and so do the new tables."""
        missing = 1 - float(load_flows().imports.sum()) / _value(
            "ctam_census_all_chapters_con_val_billions"
        )
        assert 0.03 < missing < 0.04

    @pytest.mark.parametrize(
        ("column", "group", "key"),
        [
            ("metals_march_2025", "1", "section232_steel_primary_base_billions"),
            ("section_232", "cars", "section232_auto_imports_billions"),
        ],
    )
    def test_the_metal_articles_and_the_cars_match(self, column, group, key):
        flows = load_flows()
        found = float(flows.imports[flows.of_good(column) == group].sum())
        assert found == pytest.approx(_value(key), rel=0.02)
