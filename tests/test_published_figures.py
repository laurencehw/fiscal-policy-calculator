"""Which comparison figures a document on file prints (planning/lanes/REVIEW_starting_packages.md)."""

from __future__ import annotations

import pytest

from fiscal_model.app_data import CBO_SCORE_MAP
from fiscal_model.composer.composer import starting_package_eligible
from fiscal_model.ui.preset_validation import PRESET_ID_TO_SCORECARD_ID
from fiscal_model.ui.tabs.deficit_target import build_catalog
from fiscal_model.validation.benchmark_sources import source_for
from fiscal_model.validation.published_figures import figure_is_published


@pytest.mark.parametrize(
    ("row_id", "figure", "published"),
    [
        ("ss_eliminate_cap", -1_893.3, True),  # CBO's own line
        ("ss_eliminate_cap", -1_900.0, True),  # the same line rounded
        ("ss_eliminate_cap", -3_200.0, False),
        ("eliminate_mortgage", -367.9, True),  # one end of the range on file
        ("eliminate_mortgage", -495.0, True),  # the other end
        ("eliminate_mortgage", -430.0, False),
        ("ctc_extension", 600.0, False),  # CRS prints 735.3
        ("repeal_ptc", -1_100.0, False),  # known only secondhand
        ("expand_drug_negotiation", -500.0, False),  # withdrawn
        ("no-such-row", -100.0, False),
    ],
)
def test_a_figure_counts_only_when_a_source_prints_it(row_id, figure, published):
    assert figure_is_published(row_id, figure) is published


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
