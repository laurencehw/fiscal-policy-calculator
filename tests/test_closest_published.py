"""What the site says where nobody has published a score (planning/lanes/REVIEW_source_labels.md)."""

from __future__ import annotations

import re
from dataclasses import astuple

import pytest

from fiscal_model.preset_ids import label_for_preset_id
from fiscal_model.ui.preset_validation import PRESET_ID_TO_SCORECARD_ID
from fiscal_model.validation.benchmark_sources import source_for
from fiscal_model.validation.closest_published import _ENTRIES, no_published_score_for
from fiscal_model.validation.credibility import credibility_to_dict, get_credibility_for_result
from fiscal_model.validation.scorecard import cached_default_scorecard

#: An estimate, such as ``$735.3B``. A design amount, such as a $500 credit, has no "B".
ESTIMATE = re.compile(r"\$([\d,.]*\d)B\b")
SOURCE = re.compile(
    r"^[A-Z].+, (January|February|March|April|May|June|July|August|September|October"
    r"|November|December) 20\d\d$"
)


def test_every_row_without_a_published_figure_has_an_entry_and_no_other_does():
    unpublished = {
        e.policy_id for e in cached_default_scorecard().entries if not e.target_is_published
    }
    assert set(_ENTRIES) == unpublished


@pytest.mark.parametrize("row_id", sorted(_ENTRIES))
def test_an_entry_gives_a_reason_and_a_link_for_each_figure(row_id):
    entry = no_published_score_for(row_id)
    assert entry.reason.endswith(".")
    assert entry.closest
    for figure in entry.closest:
        assert figure.url.startswith("https://")
        assert SOURCE.match(figure.source), figure.source
        assert ESTIMATE.search(figure.text) and figure.text.endswith("."), figure.text


@pytest.mark.parametrize("row_id", sorted(_ENTRIES))
def test_every_estimate_is_in_the_rows_source_record(row_id):
    """A figure on a page has to be one somebody transcribed with its document."""
    entry = no_published_score_for(row_id)
    record = str(astuple(source_for(row_id)))
    recorded = {float(number.replace(",", "")) for number in re.findall(r"\d[\d,]*(?:\.\d+)?", record)}
    for text in (entry.reason, *(figure.text for figure in entry.closest)):
        for estimate in ESTIMATE.findall(text):
            assert float(estimate.replace(",", "")) in recorded, (row_id, estimate)


def test_a_page_carries_a_published_score_or_the_reason_there_is_none():
    for preset_id, row_id in PRESET_ID_TO_SCORECARD_ID.items():
        page = credibility_to_dict(
            get_credibility_for_result(point_estimate=-100.0, policy_name=label_for_preset_id(preset_id))
        )
        entry = no_published_score_for(row_id)
        if entry is None:
            assert page["own_row_policy_id"] == row_id, preset_id
            assert page["no_score_reason"] is None and not page["closest_published"], preset_id
            continue
        assert not any(value for key, value in page.items() if key.startswith("own_row_")), preset_id
        assert page["no_score_reason"] == entry.reason, preset_id
        assert [figure["url"] for figure in page["closest_published"]] == [
            figure.url for figure in entry.closest
        ], preset_id


def test_the_api_passes_on_the_reason_and_the_closest_figures():
    from api import ResultCredibilityModel

    page = credibility_to_dict(
        get_credibility_for_result(
            point_estimate=-840.8, policy_name=label_for_preset_id("aca-ptc-repeal")
        )
    )
    assert set(ResultCredibilityModel.model_fields) == set(page)
    model = ResultCredibilityModel(**page)
    assert model.no_score_reason == "Nobody has published a score of ending the premium tax credits."
    assert "$959B" in model.closest_published[0].text
