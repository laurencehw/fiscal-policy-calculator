"""What the site says where it has no published score (planning/lanes/REVIEW_source_labels.md)."""

from __future__ import annotations

import re
from dataclasses import astuple

import pytest

from api import ResultCredibilityModel, _build_preset_policy
from fiscal_model import pharma
from fiscal_model.app_data import CBO_SCORE_MAP, PRESET_POLICIES
from fiscal_model.baseline import APP_DEFAULT_START_YEAR
from fiscal_model.methods_manifest import DEFAULT_METHODS_MODULES_PATH
from fiscal_model.preset_ids import label_for_preset_id
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.ui.preset_validation import PRESET_ID_TO_SCORECARD_ID
from fiscal_model.validation.benchmark_sources import source_for
from fiscal_model.validation.closest_published import _ENTRIES, no_published_score_for
from fiscal_model.validation.credibility import credibility_to_dict, get_credibility_for_result
from fiscal_model.validation.public_limitations import PUBLIC_LIMITATIONS
from fiscal_model.validation.scorecard import cached_default_scorecard

#: An estimate, such as ``$735.3B``. A design amount, such as a $500 credit, has no "B".
ESTIMATE = re.compile(r"\$([\d,.]*\d)B\b")
SOURCE = re.compile(
    r"^[A-Z].+, (January|February|March|April|May|June|July|August|September|October"
    r"|November|December) 20\d\d$"
)


#: What a search cannot show. "I found no published score" is what it can.
CLAIMS_NOBODY_SCORED_IT = re.compile(
    r"\b(nobody|no one|no agency|nothing published)\b[^.]*\b(scored?s?|published|estimated?)\b"
    r"|no (published|official)[^.]* score[^.]* exists",
    re.IGNORECASE,
)


@pytest.mark.parametrize(
    "texts",
    [
        [entry.reason for entry in _ENTRIES.values()],
        [figure.text for entry in _ENTRIES.values() for figure in entry.closest],
        [line for lines in PUBLIC_LIMITATIONS.values() for line in lines],
        [str(preset.get("description", "")) for preset in PRESET_POLICIES.values()],
        [str(score.get("notes", "")) for score in CBO_SCORE_MAP.values()],
        [" ".join(DEFAULT_METHODS_MODULES_PATH.read_text(encoding="utf-8").split())],
    ],
    ids=["reasons", "closest figures", "limitations", "descriptions", "score notes", "methods"],
)
def test_no_text_claims_that_nobody_has_scored_a_policy(texts):
    """Two of the first nine reasons said so, and a published score turned up for both."""
    for text in texts:
        claim = CLAIMS_NOBODY_SCORED_IT.search(text)
        assert claim is None, claim.group(0)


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
    page = credibility_to_dict(
        get_credibility_for_result(
            point_estimate=-840.8, policy_name=label_for_preset_id("aca-ptc-repeal")
        )
    )
    assert set(ResultCredibilityModel.model_fields) == set(page)
    model = ResultCredibilityModel(**page)
    assert model.no_score_reason == (
        "I found no published score of ending the premium tax credits on their own."
    )
    assert ["$959B" in model.closest_published[0].text, "$530B" in model.closest_published[1].text] == [
        True,
        True,
    ]


# --- The figures those pages give under "Limitations" ---------------------------


def _limitations(preset_id: str) -> str:
    return " ".join(PUBLIC_LIMITATIONS[preset_id])


def test_the_negotiation_page_checks_the_method_on_the_law_cbo_scored():
    base = pharma.PHARMA_BASELINE
    saved_per_dollar = (
        base["negotiation_cycle1_saving_billions"] / base["negotiation_cycle1_gross_billions"]
    )
    through_2031 = sum(
        pharma.negotiated_gross_spending(pharma.current_law_negotiated_molecules(year))
        for year in range(2026, 2032)
    )
    saving = through_2031 * saved_per_dollar * pharma.part_d_federal_share()
    assert round(saving) == 74
    assert 0.23 < 1 - saving / 98.5 < 0.27
    assert pharma.current_law_negotiated_molecules(2034) == 160
    text = _limitations("drug-negotiation-expand")
    for figure in ("$74B through 2031", "a quarter below CBO's $98.5B", "160 drugs by 2034"):
        assert figure in text
    # The page's own score beside the FY2024 budget's $160B.
    policy, use_real_data = _build_preset_policy(label_for_preset_id("drug-negotiation-expand"))
    scorer = FiscalPolicyScorer(start_year=APP_DEFAULT_START_YEAR, use_real_data=use_real_data)
    assert 0.24 < -sum(scorer.score_policy(policy).final_deficit_effect) / 160 < 0.27
    assert "$160B over FY2024-2033" in text and "about a quarter of that" in text


@pytest.mark.parametrize(
    ("preset_id", "low", "high", "figures"),
    [
        # 959 less about 12%.
        ("aca-ptc-repeal", 0.875 * -959, 0.885 * -959, ("$959B", "about 12%")),
        # More than either published score of a wider limit.
        ("charitable-deduction-cap", -200.0, -171.5, ("$169.0B", "$171.5B")),
        # The other sentence of that page is checked in test_public_limitations.
        ("ctc-extension", 799.5, 799.7, ("$720B", "$692.8B")),
    ],
)
def test_the_other_sentences_match_the_score(preset_id, low, high, figures):
    low, high = sorted((low, high))
    policy, use_real_data = _build_preset_policy(label_for_preset_id(preset_id))
    scorer = FiscalPolicyScorer(start_year=APP_DEFAULT_START_YEAR, use_real_data=use_real_data)
    assert low < sum(scorer.score_policy(policy).final_deficit_effect) < high
    for figure in figures:
        assert figure in _limitations(preset_id)
