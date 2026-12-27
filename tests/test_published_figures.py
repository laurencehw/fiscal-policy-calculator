"""Which comparison figures a document on file prints (planning/lanes/REVIEW_source_labels.md)."""

from __future__ import annotations

import re

import pytest

from fiscal_model.app_data import CBO_SCORE_MAP
from fiscal_model.composer.composer import starting_package_eligible
from fiscal_model.constants import UNPUBLISHED_FIGURE_SOURCE
from fiscal_model.preset_ids import ALL_ID_BY_LABEL, label_for_preset_id
from fiscal_model.ui.preset_validation import (
    PRESET_ID_TO_SCORECARD_ID,
    is_published_figure,
    published_range_for,
)
from fiscal_model.ui.tabs.deficit_target import build_catalog
from fiscal_model.validation.benchmark_sources import (
    BENCHMARK_SOURCES,
    BenchmarkSource,
    source_for,
)
from fiscal_model.validation.credibility import own_row_for
from fiscal_model.validation.provenance import MODEL_ESTIMATE
from fiscal_model.validation.published_figures import figure_is_published, target_is_published
from fiscal_model.validation.scorecard import cached_default_scorecard
from fiscal_model.validation.target_revisions import live_target_for

#: Rows whose figure is in no document on file. A row leaves this set when a
#: document that prints a score of its policy is found.
NO_PUBLISHED_FIGURE = {
    "cap_charitable",
    "cap_employer_health",
    "eliminate_step_up",
    "expand_drug_negotiation",
    "international_reference_pricing",
    "pillar_two_adoption",
    "repeal_individual_amt",
    "repeal_ptc",
}


@pytest.mark.parametrize(
    ("row_id", "figure", "published"),
    [
        ("ss_eliminate_cap", -1_893.3, True),  # CBO's own line
        ("ss_eliminate_cap", -1_900.0, True),  # the same line rounded
        ("ss_eliminate_cap", -3_200.0, False),
        ("eliminate_mortgage", -367.9, True),  # one end of the range on file
        ("eliminate_mortgage", -495.0, True),  # the other end
        ("eliminate_mortgage", -430.0, False),
        ("reciprocal_tariffs", -1_500.0, True),  # a second organization's figure
        ("reciprocal_tariffs", -1_200.0, False),
        ("ctc_extension", 692.8, True),
        ("ctc_extension", 600.0, False),  # the figure it replaced
        ("steel_tariff_25", -123.9, True),
        ("steel_tariff_25", -60.0, False),  # the figure it replaced
        ("repeal_ptc", -1_100.0, False),  # known only secondhand
        ("expand_drug_negotiation", -500.0, False),  # withdrawn
        ("no-such-row", -100.0, False),
    ],
)
def test_a_figure_counts_only_when_a_source_prints_it(row_id, figure, published):
    assert figure_is_published(row_id, figure) is published


def test_a_row_without_a_source_record_counts_on_its_own_document():
    """``line_item`` is given to a row that links the page printing its figure."""
    assert target_is_published("no-such-row", -100.0, "line_item")
    assert not target_is_published("no-such-row", -100.0, "secondhand")
    assert not target_is_published("ss_eliminate_cap", -1_893.3, "model_estimate")


def test_the_rows_without_a_published_figure_are_these():
    entries = cached_default_scorecard().entries
    assert {e.policy_id for e in entries if not e.target_is_published} == NO_PUBLISHED_FIGURE


def test_a_page_and_its_row_say_the_same():
    rows = {e.policy_id: e for e in cached_default_scorecard().entries}
    for preset_id, row_id in PRESET_ID_TO_SCORECARD_ID.items():
        row = rows[row_id]
        assert is_published_figure(preset_id, row.official_10yr_billions) is row.target_is_published


def test_a_figure_names_its_organization_date_and_document_only_when_published():
    for label, entry in CBO_SCORE_MAP.items():
        published = is_published_figure(ALL_ID_BY_LABEL[label], entry["official_score"])
        assert (entry["source"] != UNPUBLISHED_FIGURE_SOURCE) is published, label
        assert len({"source_date", "source_url"} & set(entry)) == (2 if published else 0), label
        assert not published or entry["source_url"].startswith("https://"), label
    for row in cached_default_scorecard().entries:
        published = row.target_is_published
        assert (row.official_source != UNPUBLISHED_FIGURE_SOURCE) is published, row.policy_id
        assert published or (row.benchmark_date, row.benchmark_url) == (None, None), row.policy_id


#: How each organization's name is written in a source line or a source record.
ORGANIZATIONS = {
    "CBO": r"\bCBO\b|Congressional Budget Office",
    "JCT": r"\bJCT\b|Joint Committee on Taxation",
    "Treasury": r"Treasury",
    "OMB": r"Office of Management and Budget|President's budget",
    "CRS": r"\bCRS\b|Congressional Research Service",
    "Tax Foundation": r"Tax Foundation",
    "Tax Policy Center": r"\bTPC\b|Tax Policy Center",
    "Penn Wharton": r"\bPWBM\b|Penn Wharton",
    "CRFB": r"\bCRFB\b|Committee for a Responsible Federal Budget",
    "Budget Lab": r"Budget Lab at Yale|Yale Budget Lab",
}


def test_a_figure_is_credited_to_the_organization_in_its_source_record():
    """Two rows kept their old credit after their figure moved to another
    organization's document. The link went to the right one."""

    def named(text: str) -> set[str]:
        return {name for name, pattern in ORGANIZATIONS.items() if re.search(pattern, text)}

    credits = [(e.policy_id, e.official_source) for e in cached_default_scorecard().entries
               # CBO's volumes print estimates by JCT, and the option checks credit JCT.
               if e.target_is_published and e.category != "Generic"]
    credits += [(PRESET_ID_TO_SCORECARD_ID[ALL_ID_BY_LABEL[label]], entry["source"])
                for label, entry in CBO_SCORE_MAP.items()
                if ALL_ID_BY_LABEL[label] in PRESET_ID_TO_SCORECARD_ID
                and entry["source"] != UNPUBLISHED_FIGURE_SOURCE]
    checked = 0
    for row_id, credit in credits:
        if (record := source_for(row_id)) is not None:
            assert named(credit) & named(record.publisher), (row_id, credit, record.publisher)
            checked += 1
    assert checked > 80


def test_a_starting_package_can_hold_only_figures_a_source_prints():
    """A row without a scorecard entry has to name the page that prints its figure."""
    for policy_id, option in build_catalog(CBO_SCORE_MAP).items():
        if not starting_package_eligible(option):
            continue
        row_id = PRESET_ID_TO_SCORECARD_ID.get(policy_id)
        if row_id is None:
            assert CBO_SCORE_MAP[option.label]["source_url"], policy_id
        else:
            assert source_for(row_id).published_10yr_billions is not None, policy_id


#: Pages whose source prints a range and no single figure, smaller effect first.
RANGE_PAGES = {"irs-enforcement-double": (-100.0, -200.0)}


def test_the_sources_that_print_only_a_range_are_these():
    flagged = {s.policy_id: s.published_range for s in BENCHMARK_SOURCES if s.prints_only_a_range}
    assert flagged == {PRESET_ID_TO_SCORECARD_ID[page]: ends for page, ends in RANGE_PAGES.items()}
    for row_id, ends in flagged.items():
        target = live_target_for(row_id)
        assert {target.published_low_10yr_billions, target.published_high_10yr_billions} == set(ends)


@pytest.mark.parametrize(
    ("near", "others"),
    [(None, (-200.0,)), (-100.0, ()), (-100.0, (-150.0, -200.0)), (-200.0, (-100.0,))],
)
def test_a_range_is_recorded_with_both_ends_and_the_smaller_effect_first(near, others):
    with pytest.raises(ValueError, match="both ends"):
        BenchmarkSource(
            policy_id="example",
            provenance=MODEL_ESTIMATE,
            published_10yr_billions=near,
            also_printed_10yr_billions=others,
            prints_only_a_range=True,
        )


def test_a_page_carries_both_ends_where_its_source_prints_only_a_range():
    """One end alone would read as a published score of the proposal."""
    from api import list_presets
    from scripts.export_static import build_catalog_payload

    listed = {info.id: info for info in list_presets().presets}
    assert {page: info.cbo_range for page, info in listed.items() if info.cbo_range} == RANGE_PAGES
    build = {row["build_id"]: row for row in build_catalog_payload()}
    assert {page: tuple(row["cbo_range"]) for page, row in build.items() if row["cbo_range"]} == RANGE_PAGES
    for page, ends in RANGE_PAGES.items():
        assert published_range_for(page) == ends
        assert (listed[page].cbo_score, build[page]["score"]) == (ends[0], ends[0])
        own = own_row_for(label_for_preset_id(page))
        assert (own.official_billions, own.range_billions) == (ends[0], ends)
    assert published_range_for("salt-cap-repeal") is None
    assert published_range_for("no-such-page") is None


def test_a_snapshot_keeps_both_ends():
    from scripts.site_snapshots import _build_row, _preset

    ends = [-100.0, -200.0]
    record = _preset(
        {"id": "example", "cbo_score": -100.0, "cbo_range": ends},
        {"conventional": {"credibility": {"own_row_range_billions": ends}}},
    )
    assert record["published"]["range_billions"] == ends
    assert record["error_band"]["own_row_range_billions"] == ends
    assert _build_row({"build_id": "example", "cbo_range": ends})["published_range_billions"] == ends
