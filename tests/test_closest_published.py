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
from fiscal_model.ptc import baseline_credit_cost
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.ui.preset_validation import PRESET_ID_TO_SCORECARD_ID
from fiscal_model.validation.benchmark_sources import source_for
from fiscal_model.validation.closest_published import (
    _ENTRIES,
    _PAGES,
    _ROW_WITH_THE_AMOUNTS,
    no_published_score_for,
)
from fiscal_model.validation.credibility import credibility_to_dict, get_credibility_for_result
from fiscal_model.validation.public_limitations import PUBLIC_LIMITATIONS
from fiscal_model.validation.scorecard import cached_default_scorecard

#: An estimate, such as ``$735.3B``. A design amount, such as a $500 credit, has no "B".
ESTIMATE = re.compile(r"\$([\d,.]*\d)B\b")
SOURCE = re.compile(
    r"^[A-Z].+, (January|February|March|April|May|June|July|August|September|October"
    r"|November|December) 20\d\d$"
)


#: What the site says for a row without a published figure, and for a page without a row.
SAID = {**_ENTRIES, **_PAGES}

#: What a search cannot show. "I found no published score" is what it can.
CLAIMS_NOBODY_SCORED_IT = re.compile(
    r"\b(nobody|no one|no agency|nothing published)\b[^.]*\b(scored?s?|published|estimated?)\b"
    r"|no (published|official)[^.]* score[^.]* exists",
    re.IGNORECASE,
)


@pytest.mark.parametrize(
    "texts",
    [
        [entry.reason for entry in SAID.values()],
        [figure.text for entry in SAID.values() for figure in entry.closest],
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


@pytest.mark.parametrize("entry_id", sorted(SAID))
def test_an_entry_gives_a_reason_and_a_link_for_each_figure(entry_id):
    entry = SAID[entry_id]
    assert entry.reason.endswith(".")
    assert entry.closest
    for figure in entry.closest:
        assert figure.url.startswith("https://")
        assert SOURCE.match(figure.source), figure.source
        assert ESTIMATE.search(figure.text) and figure.text.endswith("."), figure.text


@pytest.mark.parametrize("entry_id", sorted(SAID))
def test_every_estimate_is_in_a_rows_source_record(entry_id):
    """A figure on a page has to be one somebody transcribed with its document."""
    entry = SAID[entry_id]
    row_id = _ROW_WITH_THE_AMOUNTS.get(entry_id, entry_id)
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


def test_a_page_without_a_row_carries_what_the_search_found():
    assert set(_ROW_WITH_THE_AMOUNTS) == set(_PAGES)
    for preset_id, entry in _PAGES.items():
        assert preset_id not in PRESET_ID_TO_SCORECARD_ID
        page = credibility_to_dict(
            get_credibility_for_result(point_estimate=-100.0, policy_name=label_for_preset_id(preset_id))
        )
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


def _page_score(preset_id: str) -> float:
    policy, use_real_data = _build_preset_policy(label_for_preset_id(preset_id))
    scorer = FiscalPolicyScorer(start_year=APP_DEFAULT_START_YEAR, use_real_data=use_real_data)
    return float(sum(scorer.score_policy(policy).final_deficit_effect))


def _row_score(policy: pharma.DrugPricingPolicy) -> float:
    scorer = FiscalPolicyScorer(start_year=policy.start_year, use_real_data=False)
    return float(sum(scorer.score_policy(policy).final_deficit_effect))


@pytest.mark.usefixtures("february_2026")
def test_the_write_off_page_checks_the_method_on_the_law_that_was_scored():
    """The page has no published score, so its limits say how far off the 2025 law comes out."""
    law = next(
        row
        for row in cached_default_scorecard().entries
        if row.policy_id == _ROW_WITH_THE_AMOUNTS["bonus-depreciation-repeal"]
    )
    over_jct = law.model_10yr_billions / law.official_10yr_billions
    text = _limitations("bonus-depreciation-repeal")
    for figure in (
        f"at ${law.model_10yr_billions:.0f}B over 2025 to 2034",
        f"{100 * (over_jct - 1):.0f}% above the Joint Committee on Taxation's ${law.official_10yr_billions:.0f}B",
        f"{100 * (law.model_10yr_billions / 456 - 1):.0f}% above the $456B of the Budget Lab",
        f"would raise about ${-_page_score('bonus-depreciation-repeal') / over_jct:.0f}B",
    ):
        assert figure in text, figure


def test_the_negotiation_page_checks_the_method_on_the_law_cbo_scored():
    law = pharma.create_negotiation_2022_law()
    assert law.start_year == 2022
    saving = -_row_score(law)
    assert round(saving) == 95
    assert abs(1 - saving / 98.5) < 0.05
    assert pharma.current_law_negotiated_molecules(2035) == 180
    assert round(100 * pharma.negotiation_saving_rate(), 1) == 20.6
    text = _limitations("drug-negotiation-expand")
    expansion = pharma.create_expand_drug_negotiation()
    last = APP_DEFAULT_START_YEAR + 9
    for figure in (
        "$95B through 2031",
        "close to CBO's $98.5B",
        f"By {last} the law reaches about {pharma.current_law_negotiated_molecules(last)} drugs "
        f"and the expansion {expansion.negotiated_molecules(last)}",
        "20.6 cents per dollar",
    ):
        assert figure in text
    # The page's design on the years of the FY2024 budget's $160B.
    same_years = -sum(expansion.estimate_cost_effect_for_year(year) for year in range(2024, 2034))
    assert round(same_years) == 46
    assert "$160B over FY2024-2033" in text
    assert "Over those years this design saves about $46B" in text


def test_the_negotiation_page_says_where_its_spending_curve_breaks():
    """KFF puts what Medicare spent on all drugs in 2024 at $350B, Part B and Part D
    together (https://www.kff.org/medicare/key-facts-about-medicare-drug-price-negotiation/)."""
    policy = pharma.create_expand_drug_negotiation()
    assert policy.first_expanded_year == 2029
    assert policy.negotiated_molecules(2035) == 390
    last = APP_DEFAULT_START_YEAR + 9
    negotiated = policy.negotiated_molecules(last)
    assert pharma.negotiated_gross_spending(negotiated) > 350
    text = _limitations("drug-negotiation-expand")
    assert f"the {negotiated} drugs negotiated by {last}" in text
    assert "The expansion starts with the prices for 2029" in text


def test_the_withdrawn_negotiation_row_says_what_a_later_drug_saves():
    from fiscal_model.validation.scenarios import PHARMA_VALIDATION_SCENARIOS_COMPARE

    base = pharma.PHARMA_BASELINE
    first_round = (
        base["negotiation_cycle1_saving_billions"] / base["negotiation_cycle1_gross_billions"]
    )
    assert round(100 * first_round, 1) == 10.7
    text = " ".join(PHARMA_VALIDATION_SCENARIOS_COMPARE["expand_drug_negotiation"]["limitations"])
    assert "20.6 cents per dollar" in text and "the first round saved 10.7" in text


def test_the_drug_pages_say_how_far_the_insulin_cap_is_from_cbos_figure():
    """CBO's two lines for private insurance come to $7.287B over FY2023-2032."""
    cap = pharma.create_private_insulin_cap(first_year=2023, start_year=2023)
    assert 0.17 < _row_score(cap) / 7.287 < 0.23
    for preset_id in (
        "drug-negotiation-expand",
        "drug-reference-pricing",
        "insulin-cap-universal",
        "drug-reform-comprehensive",
    ):
        assert "gives about a fifth of it" in _limitations(preset_id), preset_id
    page = PRESET_POLICIES[label_for_preset_id("insulin-cap-universal")]["description"]
    assert "about a fifth of that on the same years" in page


def test_the_drug_package_is_the_sum_of_two_pages():
    parts = _page_score("drug-negotiation-expand") + _page_score("insulin-cap-universal")
    assert _page_score("drug-reform-comprehensive") == pytest.approx(parts)
    assert "the sum of two other pages" in _limitations("drug-reform-comprehensive")


def test_the_sentence_on_ending_the_premium_credits_matches_the_score():
    years = range(APP_DEFAULT_START_YEAR, APP_DEFAULT_START_YEAR + 10)
    cost = sum(map(baseline_credit_cost, years))
    text = _limitations("aca-ptc-repeal")
    assert f"${cost:.0f}B over FY{years[0]}-{years[-1]}, and takes off about 12%" in text
    assert 0.115 < 1 + _page_score("aca-ptc-repeal") / cost < 0.125


def test_the_child_credit_page_has_the_amounts_its_sentence_names(february_2026):
    """The sentence itself is checked in test_public_limitations."""
    policy, real_data = _build_preset_policy(label_for_preset_id("ctc-extension"), start_year=2026)
    scorer = FiscalPolicyScorer(start_year=2026, use_real_data=real_data)
    assert 715.7 < sum(scorer.score_policy(policy).final_deficit_effect) < 716.0
    for figure in ("$640B", "$692.8B"):
        assert figure in _limitations("ctc-extension")
