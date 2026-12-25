"""CBO's spending options on Build: the transcription, the selection rule, labels and tags.

The figures are CBO's own (publication 62259, December 2026), typed once into
``data_files/spending_options/cbo_options_2027_2036.csv``. These tests check that
file against the volume's index and against the rows the blind test transcribed
separately, and check that nothing downstream retypes a figure.
"""

from __future__ import annotations

import csv
import re
from functools import cache
from pathlib import Path

import pytest

from fiscal_model import spending_options
from fiscal_model.app_data import CBO_SCORE_MAP
from fiscal_model.preset_ids import (
    ALL_ID_BY_LABEL,
    EXCLUSIVE_GROUPS,
    label_for_preset_id,
    preset_id_for_token,
)
from fiscal_model.spending_options import (
    BY_ID,
    FIRST_YEAR,
    LAST_YEAR,
    SPENDING_OPTIONS,
    published_options,
    score_map_entries,
)

VOLUME = (
    Path(spending_options.__file__).parent / "data_files" / "validation" / "cbo_options_2027"
)
#: The one row that keeps a figure from CBO's December 2024 volume.
KEPT_FROM_2024 = "state-local-grants"
#: On Build before the rule was written, and below its $100 billion line.
KEPT_BELOW_THE_LINE = 33


@cache
def _index() -> dict[int, dict[str, str]]:
    with (VOLUME / "option_index.csv").open(encoding="utf-8") as fh:
        return {int(row["option"]): row for row in csv.DictReader(fh)}


@cache
def _transcribed() -> dict[str, dict[str, str]]:
    with (VOLUME / "targets_transcribed.csv").open(encoding="utf-8") as fh:
        return {row["alt"]: row for row in csv.DictReader(fh)}


def _largest_saving(row: dict[str, str]) -> int:
    """The top of CBO's printed range, in billions: ``"129 to 140"`` is 140."""
    return max(int(number) for number in re.findall(r"\d+", row["savings_10yr_summary"]))


class TestTheTable:
    def test_every_row_but_one_reads_the_december_2026_volume(self) -> None:
        assert set(published_options()) == set(BY_ID) - {KEPT_FROM_2024}
        assert [o.build_id for o in SPENDING_OPTIONS if o.option_2024 is not None] == [
            KEPT_FROM_2024
        ]

    @pytest.mark.parametrize("build_id", sorted(published_options()))
    def test_the_years_add_up_to_the_total_cbo_prints(self, build_id: str) -> None:
        row = published_options()[build_id]
        assert list(row.by_year) == list(range(FIRST_YEAR, LAST_YEAR + 1))
        whole_billions = row.total_billions == int(row.total_billions)
        # CBO rounds each year on its own, so whole-billion rows can be off by one.
        assert sum(row.by_year.values()) == pytest.approx(
            row.total_billions, abs=1.0 if whole_billions else 0.11
        )
        assert row.total_billions < 0
        assert row.measure in {"outlays", "deficit"}

    @pytest.mark.parametrize("build_id", sorted(published_options()))
    def test_titles_and_pages_match_the_volumes_index(self, build_id: str) -> None:
        row = published_options()[build_id]
        index = _index()[row.option_number]
        assert row.title == index["title"]
        assert row.url == f"https://www.cbo.gov/budget-options/{index['page_id']}"
        # The index prints whole billions.
        assert _largest_saving(index) == pytest.approx(-row.total_billions, abs=0.5)

    @pytest.mark.parametrize("option_number", [23, 32, 33, 36])
    def test_the_two_transcriptions_agree(self, option_number: int) -> None:
        """The blind test transcribed these four options' outlays on its own."""
        ours = next(
            row for row in published_options().values() if row.option_number == option_number
        )
        theirs = _transcribed()[f"{option_number}.OUT"]
        assert ours.total_billions == float(theirs["tot10"])
        assert {year: float(theirs[f"y{year}"]) for year in ours.by_year} == ours.by_year

    def test_the_rows_are_the_ones_the_rule_selects(self) -> None:
        """Every spending cut whose largest version saves $100 billion or more.

        An option marked "(a)" in the index is left out because CBO prints two
        effects for it that have to be read apart, so it has no single figure.
        """
        selected = {
            number
            for number, row in _index().items()
            if row["category"] in {"mandatory", "discretionary"}
            and "(a)" not in row["savings_10yr_summary"]
            and _largest_saving(row) >= 100
        }
        ours = {row.option_number for row in published_options().values()}
        assert ours == selected | {KEPT_BELOW_THE_LINE}


class TestTheBuildRows:
    def test_figures_are_read_from_the_table(self) -> None:
        entries = score_map_entries()
        for option in SPENDING_OPTIONS:
            entry = entries[option.label]
            assert CBO_SCORE_MAP[option.label]["official_score"] == entry["official_score"]
            if option.build_id == KEPT_FROM_2024:
                assert entry["official_score"] == -66.7
                assert entry["source"] == "CBO, Options 2025-2034, Option 43"
                continue
            row = published_options()[option.build_id]
            assert entry["official_score"] == row.total_billions
            assert entry["source"] == f"CBO, Options 2027-2036, Option {row.option_number}"
            assert entry["source_date"] == "2026-12"
            assert entry["source_url"] == row.url

    def test_labels_carry_no_figure(self) -> None:
        """A figure in a label goes stale the next time CBO prices the option."""
        for option in SPENDING_OPTIONS:
            assert "$" not in option.label, option.label

    def test_the_old_labels_still_resolve(self) -> None:
        for old, build_id in {
            "✂️ Raise Medicare Part B Premiums (-$510B)": "medicare-part-b-premiums",
            "✂️ Reduce the Defense Department's Annual Budget (-$959B)": "defense-budget-cut",
            "✂️ Reduce Selected Nondefense Discretionary Spending (-$339B)": (
                "nondefense-discretionary-cut"
            ),
            "✂️ Reduce Certain Grants to State and Local Governments (-$67B)": (
                "state-local-grants"
            ),
        }.items():
            assert old not in ALL_ID_BY_LABEL
            assert preset_id_for_token(old) == build_id
            assert label_for_preset_id(build_id) == BY_ID[build_id].label

    def test_every_row_says_why_its_tags_are_what_they_are(self) -> None:
        for option in SPENDING_OPTIONS:
            assert option.tag_note.endswith("."), option.build_id
            assert option.tags["direction"] == "cut_spending"
            assert option.tags["govt_size"] == "shrink"
            assert option.channels <= set(spending_options.CHANNEL_LABELS), option.build_id

    def test_two_ways_to_change_one_thing_are_a_pick_one_group(self) -> None:
        assert set(EXCLUSIVE_GROUPS["medicaid-financing"]) == {
            "medicaid-per-enrollee-caps",
            "medicaid-matching-floor",
        }
        assert set(EXCLUSIVE_GROUPS["ss-benefit-formula"]) == {
            "social-security-uniform-benefit",
            "social-security-high-earner-benefits",
        }
