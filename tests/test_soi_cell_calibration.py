"""
Tests for the match to the IRS's returns (income class x filing status).

The household file behind every page is matched this way
(:func:`fiscal_model.microsim.population.match_to_returns`), with the high incomes that
``augment_top_tail(by_status=True)`` adds. The weights have to meet the numbers of Table 1.2
that they are matched to, the numbers of returns with a child credit in Table 3.3, and those of
workers without children who get the earned income credit in Table 2.5. The older ways to call
the two functions keep their results.

No test here reads a benchmark target.
"""

from __future__ import annotations

from collections import Counter

import numpy as np
import pandas as pd
import pytest

from fiscal_model.data.cps_asec import load_tax_microdata
from fiscal_model.data.irs_soi import IRSSOIData
from fiscal_model.microsim.population import (
    families_without_number,
    match_filers,
    returns_of_dependents,
    returns_with_credits,
)
from fiscal_model.microsim.soi_calibration import (
    CELL_MODE_COUNT_ONLY,
    CELL_MODE_HIT,
    ReturnsToCount,
    calibrate_cells_to_soi,
    calibrate_to_soi,
    filing_status_cells,
)
from fiscal_model.microsim.top_tail import (
    DEFAULT_AUGMENTATION_FLOOR,
    SYNTHETIC_HOUSEHOLD_ID_BASE,
    SYNTHETIC_SOURCE_LABEL,
    augment_top_tail,
    derive_top_tail_floor,
)
from fiscal_model.microsim.work_numbers import in_two_copies

YEAR = 2023
REL = 1e-6


@pytest.fixture(scope="module")
def raw() -> pd.DataFrame:
    df, _ = load_tax_microdata()
    return df


@pytest.fixture(scope="module")
def augmented(raw: pd.DataFrame) -> pd.DataFrame:
    out, _ = augment_top_tail(raw, YEAR, by_status=True)
    return out


@pytest.fixture(scope="module")
def calibrated(augmented: pd.DataFrame):
    return calibrate_cells_to_soi(augmented, YEAR)


# ---------------------------------------------------------------------------
# The calibration itself
# ---------------------------------------------------------------------------


class TestCellTargets:
    def test_every_hit_cell_lands_on_both_targets(self, calibrated):
        _, diag = calibrated
        hit = [c for c in diag.cells if c.mode == CELL_MODE_HIT]
        assert len(hit) >= 40  # the vast majority of the 53 cells
        for c in hit:
            assert c.returns_after == pytest.approx(c.target_returns, rel=REL), c
            assert c.agi_billions_after == pytest.approx(c.target_agi_billions, rel=REL), c

    def test_count_only_cells_still_hit_their_return_count(self, calibrated):
        _, diag = calibrated
        fallback = diag.count_only_cells
        assert fallback, "the no-AGI class cannot be hit on AGI, so some cell must fall back"
        for c in fallback:
            assert c.returns_after == pytest.approx(c.target_returns, rel=REL), c

    def test_aggregate_returns_equal_soi_exactly(self, calibrated):
        _, diag = calibrated
        assert diag.returns_coverage_after_pct == pytest.approx(100.0, abs=1e-4)

    def test_agi_gap_is_the_unrepresentable_negative_class(self, calibrated):
        """Just above 100%: SOI's no-AGI class totals negative and no record can be negative."""
        _, diag = calibrated
        soi = IRSSOIData().get_bracket_distribution(YEAR)
        assert soi[0].total_agi < 0
        gap_b = (diag.agi_coverage_after_pct / 100.0 - 1.0) * sum(b.total_agi for b in soi)
        # Within 1% of the negative class's size: the count-only fallback cells
        # (class 0 and one thin head-of-household cell) carry the small remainder.
        assert gap_b == pytest.approx(-soi[0].total_agi, rel=1e-2)
        assert 100.0 < diag.agi_coverage_after_pct < 102.0

    def test_diagnostics_are_internally_consistent(self, calibrated):
        out, diag = calibrated
        assert len(diag.cells) == 52
        assert diag.cells_hit + diag.cells_count_only + diag.cells_empty + diag.cells_no_target == 52
        assert diag.cells_empty == 0
        assert diag.effective_sample_size_after < diag.effective_sample_size_before
        assert diag.max_weight_ratio > 1.0 > diag.min_weight_ratio > 0.0
        assert diag.collapse_unmarried_from_class == 14  # $1M, data-derived
        assert diag.to_dict()["cells_hit"] == diag.cells_hit
        # Returns coverage before/after is the report's own number on the same frame.
        assert diag.returns_coverage_after_pct == pytest.approx(
            calibrate_to_soi(out, YEAR).summary()["returns_coverage_pct"], rel=1e-9
        )

    def test_only_the_weight_column_changes(self, augmented, calibrated):
        out, _ = calibrated
        assert list(out.columns) == list(augmented.columns)
        assert len(out) == len(augmented)
        same = [c for c in augmented.columns if c != "weight"]
        pd.testing.assert_frame_equal(out[same], augmented[same])
        assert not np.allclose(out["weight"], augmented["weight"])
        assert (out["weight"] >= 0).all()

    def test_input_is_not_mutated(self, augmented):
        before = augmented["weight"].copy()
        calibrate_cells_to_soi(augmented, YEAR)
        pd.testing.assert_series_equal(augmented["weight"], before)

    def test_deterministic(self, augmented, calibrated):
        again, _ = calibrate_cells_to_soi(augmented, YEAR)
        pd.testing.assert_series_equal(again["weight"], calibrated[0]["weight"])


class TestIdempotence:
    def test_calibrating_a_calibrated_frame_changes_nothing(self, calibrated):
        out, diag = calibrated
        again, diag2 = calibrate_cells_to_soi(out, YEAR)
        np.testing.assert_allclose(again["weight"], out["weight"], rtol=1e-6)
        assert diag2.cells_hit == diag.cells_hit
        assert diag2.cells_count_only == diag.cells_count_only
        assert diag2.max_weight_ratio == pytest.approx(1.0, abs=1e-5)


class TestEmptyAndFallbackCells:
    def test_cells_without_rows_are_flagged_not_papered_over(self):
        """Only married units in one class: the hoh and single cells there are empty."""
        df = pd.DataFrame(
            {
                "agi": [60_000.0, 62_000.0, 66_000.0, 70_000.0, 72_000.0, 58_000.0],
                "weight": [1.0] * 6,
                "married": [1] * 6,
                "dependent_count": [0] * 6,
            }
        )
        out, diag = calibrate_cells_to_soi(df, YEAR)
        empties = {(c.agi_class, c.status) for c in diag.empty_cells}
        # 50-75K is SOI class 9.
        assert (9, "hoh") in empties and (9, "single") in empties
        assert (9, "married") not in empties
        assert diag.unrepresented_returns > 0
        for c in diag.empty_cells:
            assert c.returns_after == 0.0 and c.rows == 0
        # The married cell was calibrated; the empty ones were not invented.
        married = next(c for c in diag.cells if (c.agi_class, c.status) == (9, "married"))
        assert married.mode == CELL_MODE_HIT
        assert out["weight"].sum() == pytest.approx(married.target_returns, rel=REL)

    def test_target_mean_outside_the_cell_range_falls_back_to_count_only(self):
        # Class 9 (50-75K) married mean AGI is well above 51K, so a cell whose
        # rows all sit at ~51K cannot be tilted to the AGI target.
        df = pd.DataFrame(
            {
                "agi": np.linspace(50_100.0, 51_000.0, 8),
                "weight": [10.0] * 8,
                "married": [1] * 8,
                "dependent_count": [0] * 8,
            }
        )
        _, diag = calibrate_cells_to_soi(df, YEAR)
        cell = next(c for c in diag.cells if (c.agi_class, c.status) == (9, "married"))
        assert cell.mode == CELL_MODE_COUNT_ONLY
        assert cell.returns_after == pytest.approx(cell.target_returns, rel=REL)

    def test_count_only_option_skips_the_agi_target(self, augmented):
        _, diag = calibrate_cells_to_soi(augmented, YEAR, use_agi=False)
        assert diag.cells_hit == 0
        assert diag.returns_coverage_after_pct == pytest.approx(100.0, abs=1e-4)

    def test_missing_columns_raise(self):
        with pytest.raises(ValueError, match="married"):
            calibrate_cells_to_soi(pd.DataFrame({"agi": [1.0], "weight": [1.0]}), YEAR)

    def test_status_rule(self):
        df = pd.DataFrame({"married": [1, 0, 0], "dependent_count": [2, 1, 0]})
        assert list(filing_status_cells(df)) == ["married", "hoh", "single"]
        # The file's own mark comes first: a single filer can have a dependent.
        marked = df.assign(head_of_household=[0, 0, 0])
        assert list(filing_status_cells(marked)) == ["married", "single", "single"]


# ---------------------------------------------------------------------------
# More numbers of returns in a class
# ---------------------------------------------------------------------------

#: The class from $50,000 to $75,000 in the IRS's tables.
CLASS_9 = 9


def _couples(with_a_child: int, without: int) -> pd.DataFrame:
    """Couples with incomes all over the class, the same for both kinds."""
    incomes = [np.linspace(50_100.0, 74_900.0, n) for n in (with_a_child, without)]
    return pd.DataFrame(
        {
            "agi": np.concatenate(incomes),
            "weight": 10_000.0,
            "married": 1,
            "dependent_count": [1] * with_a_child + [0] * without,
        }
    )


def _parents(df: pd.DataFrame, share: float) -> list[ReturnsToCount]:
    """Ask for ``share`` of the IRS's couples of the class to have a child."""
    couples = IRSSOIData().get_bracket_distribution_by_status(YEAR)["joint"]
    published = np.zeros(len(couples))
    published[CLASS_9] = share * couples[CLASS_9].num_returns
    return [ReturnsToCount("with a child", df["dependent_count"].to_numpy() > 0, published)]


class TestNumbersOfReturns:
    def test_the_file_has_the_irss_returns_with_each_credit(self, augmented):
        """In every class of income, and beside the counts and incomes by filing status."""
        units = in_two_copies(augmented)
        weights, diag = match_filers(units, YEAR)
        # Two child credits, the workers without children in the classes below $25,000, and the
        # returns of dependents and of families without a Social Security number, wherever the
        # survey has at least twenty of them.
        asked = Counter(count.name for count in diag.counts)
        assert asked == {
            "child credit against tax": 10,
            "child credit paid out": 11,
            "earned income credit without children": 5,
            "returns of dependents": 10,
            "returns without a number": 12,
        }
        assert not diag.missed_counts
        floors = [row.agi_floor for row in IRSSOIData().get_family_credits(YEAR)]
        income_class = np.searchsorted(floors, units["agi"].to_numpy(), side="right") - 1
        rows = {count.name: count.rows for count in returns_with_credits(units, YEAR)}
        rows["returns of dependents"] = returns_of_dependents(units)
        rows["returns without a number"] = families_without_number(units)
        for count in diag.counts:
            here = rows[count.name] & (income_class == count.agi_class)
            assert weights[here].sum() == pytest.approx(count.target_returns, rel=REL), count
        hit = [cell for cell in diag.cells if cell.mode == CELL_MODE_HIT]
        assert len(hit) == 49
        for cell in hit:
            assert cell.returns_after == pytest.approx(cell.target_returns, rel=REL), cell
            assert cell.agi_billions_after == pytest.approx(cell.target_agi_billions, rel=REL), cell
        # The plans up to REVIEW_who_can_claim.md gave up a match with a weight above 15 times the
        # survey's. With the amount of each kind of income three records are above it.
        assert diag.max_weight_ratio == pytest.approx(19.1, abs=0.05)
        assert (weights > 15.0 * units["weight"]).sum() == 3

    def test_a_number_is_met_beside_the_status(self):
        df = _couples(with_a_child=30, without=30)
        out, diag = calibrate_cells_to_soi(df, YEAR, counts=_parents(df, share=0.3))
        couples = next(c for c in diag.cells if (c.agi_class, c.status) == (CLASS_9, "married"))
        parents = out.loc[out["dependent_count"] > 0, "weight"].sum()
        assert [count.met for count in diag.counts] == [True]
        assert parents == pytest.approx(0.3 * couples.target_returns, rel=REL)
        assert out["weight"].sum() == pytest.approx(couples.target_returns, rel=REL)
        income = (out["weight"] * out["agi"]).sum() / 1e9
        assert income == pytest.approx(couples.target_agi_billions, rel=REL)

    def test_a_class_without_an_answer_stays_as_it_was(self):
        """More parents than couples cannot be."""
        df = _couples(with_a_child=30, without=30)
        without, _ = calibrate_cells_to_soi(df, YEAR)
        out, diag = calibrate_cells_to_soi(df, YEAR, counts=_parents(df, share=1.5))
        assert [count.met for count in diag.counts] == [False]
        assert diag.missed_counts == diag.counts
        pd.testing.assert_series_equal(out["weight"], without["weight"])

    def test_a_few_rows_are_not_asked_to_stand_for_a_class(self):
        df = _couples(with_a_child=19, without=30)
        _, diag = calibrate_cells_to_soi(df, YEAR, counts=_parents(df, share=0.3))
        assert diag.counts == []


# ---------------------------------------------------------------------------
# The by_status top-tail path, and the default path it must not touch
# ---------------------------------------------------------------------------


class TestByStatusTopTail:
    def test_floor_is_derived_from_the_data(self, raw):
        """The class from $1 million has 201 rows of the survey, too few for its kinds of income."""
        brackets = IRSSOIData().get_bracket_distribution(YEAR)
        assert derive_top_tail_floor(raw, brackets) == 1_000_000.0
        # A looser threshold moves the floor up the class ladder.
        assert derive_top_tail_floor(raw, brackets, min_cps_rows=200) == 1_500_000.0
        assert derive_top_tail_floor(raw, brackets, min_cps_rows=1) > 1_500_000.0

    def test_synthetic_rows_survive_the_household_layer(self, augmented):
        synth = augmented[augmented["source"] == SYNTHETIC_SOURCE_LABEL]
        assert len(synth) == 1_000  # 5 classes x 2 statuses x 100
        assert synth["household_id"].is_unique
        assert (synth["household_id"] >= SYNTHETIC_HOUSEHOLD_ID_BASE).all()
        assert (synth["household_weight"] > 0).all()
        assert not set(synth["household_id"]) & set(
            augmented.loc[augmented["source"] != SYNTHETIC_SOURCE_LABEL, "household_id"]
        )
        assert set(synth["married"]) == {0, 1}

    def test_cps_rows_in_augmented_classes_are_replaced(self, raw, augmented):
        cps = augmented[augmented["source"] != SYNTHETIC_SOURCE_LABEL]
        assert len(cps) < len(raw)
        assert (cps["agi"] < 1_000_000.0).all()

    def test_idempotent(self, augmented):
        again, _ = augment_top_tail(augmented, YEAR, by_status=True)
        pd.testing.assert_frame_equal(again.reset_index(drop=True), augmented.reset_index(drop=True))

    def test_status_aware_cells_reproduce_table_1_2_returns(self, augmented):
        by = IRSSOIData().get_bracket_distribution_by_status(YEAR)
        synth = augmented[augmented["source"] == SYNTHETIC_SOURCE_LABEL]
        married = synth.loc[synth["married"] == 1, "weight"].sum()
        unmarried = synth.loc[synth["married"] == 0, "weight"].sum()
        top = range(14, 19)
        # A married person who files separately has a return of their own, as in the survey file.
        apart = ("head_of_household", "single", "separate")
        want_m = sum(by["joint"][i].num_returns for i in top)
        want_u = sum(by[status][i].num_returns for i in top for status in apart)
        assert married == pytest.approx(want_m, rel=1e-9)
        assert unmarried == pytest.approx(want_u, rel=1e-9)


class TestDefaultPathUntouched:
    def test_default_call_equals_the_explicit_default_floor(self, raw):
        default, rep = augment_top_tail(raw, YEAR)
        explicit, rep2 = augment_top_tail(
            raw, YEAR, floor=DEFAULT_AUGMENTATION_FLOOR, by_status=False
        )
        pd.testing.assert_frame_equal(default, explicit)
        assert rep == rep2

    def test_default_synthetic_rows_are_still_the_old_shape(self, raw):
        """The household-layer defect is fixed in the new path only."""
        default, rep = augment_top_tail(raw, YEAR)
        assert rep.floor == DEFAULT_AUGMENTATION_FLOOR
        assert rep.synthetic_records == 600
        synth = default[default["source"] == SYNTHETIC_SOURCE_LABEL]
        assert (synth["household_id"] == 0).all()
        assert (synth["household_weight"] == 0).all()
        assert (synth["married"] == 1).all()
        assert len(default) == len(raw) + 600

    def test_calibration_never_runs_unless_asked(self, raw):
        """A plain augmented frame keeps its original weights."""
        default, _ = augment_top_tail(raw, YEAR)
        assert default.loc[default["source"] == "cps", "weight"].equals(raw["weight"])
