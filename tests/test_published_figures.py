"""Which comparison figures a document on file prints (planning/lanes/REVIEW_source_labels.md)."""

from __future__ import annotations

import pytest

from fiscal_model.app_data import CBO_SCORE_MAP
from fiscal_model.composer.composer import starting_package_eligible
from fiscal_model.constants import UNPUBLISHED_FIGURE_SOURCE
from fiscal_model.preset_ids import ALL_ID_BY_LABEL
from fiscal_model.ui.preset_validation import PRESET_ID_TO_SCORECARD_ID, is_published_figure
from fiscal_model.ui.tabs.deficit_target import build_catalog
from fiscal_model.validation.benchmark_sources import source_for
from fiscal_model.validation.published_figures import figure_is_published, target_is_published
from fiscal_model.validation.scorecard import cached_default_scorecard

#: Rows whose figure is in no document on file. A row leaves this set when a
#: document that prints a score of its policy is found.
NO_PUBLISHED_FIGURE = {
    "cap_charitable",
    "cap_employer_health",
    "double_enforcement",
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


def test_an_unpublished_figure_names_no_organization_date_or_document():
    for label, entry in CBO_SCORE_MAP.items():
        published = is_published_figure(ALL_ID_BY_LABEL[label], entry["official_score"])
        assert (entry["source"] != UNPUBLISHED_FIGURE_SOURCE) is published, label
        assert published or not {"source_date", "source_url"} & set(entry), label
    for row in cached_default_scorecard().entries:
        published = row.target_is_published
        assert (row.official_source != UNPUBLISHED_FIGURE_SOURCE) is published, row.policy_id
        assert published or (row.benchmark_date, row.benchmark_url) == (None, None), row.policy_id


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
