"""Preset pages print reader-facing limitations, not the validation ledger.

Outside review of 6 Dec 2026, finding 1.2: the Limitations block on every
Explore page opened with an audit sentence about "the locked post-2026-05-02
regression protocol", printed Python identifiers on the corporate page, a row's
movement history on the top-rate page, and on Comprehensive Drug Reform the
caveats of three *other* presets' targets.
"""

from __future__ import annotations

import re

import pytest

from fiscal_model.app_data import PRESET_POLICIES, PRESETS_BY_ID
from fiscal_model.baseline import APP_DEFAULT_START_YEAR
from fiscal_model.policies import PolicyType, TaxPolicy
from fiscal_model.policies_core import DEFAULT_THRESHOLD_INDEXATION
from fiscal_model.preset_ids import resolve_preset
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.validation.credibility import get_credibility_for_result
from fiscal_model.validation.public_limitations import PUBLIC_LIMITATIONS

CODE = re.compile(
    r"`|\*|\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b|\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b|"
    r"planning/|scripts/|\.py\b|PR #|\bWave\b|\bmoved\s+-?\$?[0-9.]+%?\s+to\b|->|→"
)


def test_every_exported_preset_has_an_entry():
    missing = sorted(set(PRESETS_BY_ID) - set(PUBLIC_LIMITATIONS) - {"custom-policy"})
    assert not missing, missing
    stale = sorted(set(PUBLIC_LIMITATIONS) - set(PRESETS_BY_ID))
    assert not stale, stale


@pytest.mark.parametrize("preset_id", sorted(PUBLIC_LIMITATIONS))
def test_entries_are_plain_english(preset_id):
    lines = PUBLIC_LIMITATIONS[preset_id]
    assert lines, preset_id
    for line in lines:
        assert not CODE.search(line), (preset_id, line)
        assert line[0].isupper() and line.rstrip().endswith("."), (preset_id, line)
    assert len(set(lines)) == len(lines), preset_id


def test_the_audit_boilerplate_is_gone_from_every_result():
    cred = get_credibility_for_result(
        point_estimate=-100.0, policy_name=resolve_preset("top-rate-39-6")
    )
    assert cred is not None
    assert not any("regression protocol" in line for line in cred.limitations)


def test_a_preset_without_a_row_does_not_inherit_its_neighbours_targets():
    cred = get_credibility_for_result(
        point_estimate=-158.9, policy_name=resolve_preset("drug-reform-comprehensive")
    )
    assert cred is not None
    text = " ".join(cred.limitations)
    for other in ("-$500B", "-$15B", "-$100B"):
        assert other not in text


def test_the_corporate_page_prints_no_identifier_and_no_duplicate():
    cred = get_credibility_for_result(
        point_estimate=-899.6, policy_name=resolve_preset("corporate-28pct")
    )
    assert cred is not None
    assert not any(CODE.search(line) for line in cred.limitations)
    minimum_tax = [line for line in cred.limitations if "minimum tax" in line]
    assert len(minimum_tax) == 1


def _ten_year(rate_change: float, threshold: float, indexation: str, ordinary: bool) -> float:
    policy = TaxPolicy(
        name="threshold wording",
        description="threshold wording",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=rate_change,
        affected_income_threshold=threshold,
        ordinary_income_base=ordinary,
        threshold_indexation=indexation,
        start_year=APP_DEFAULT_START_YEAR,
    )
    scorer = FiscalPolicyScorer(start_year=APP_DEFAULT_START_YEAR)
    return float(sum(scorer.score_policy(policy).final_deficit_effect))


def test_the_threshold_sentences_describe_what_the_model_does():
    """Six pages said the dollar threshold stays fixed while incomes grow.

    The model does the opposite: a threshold is read in the IRS data's 2023
    dollars and rises with the income base it is measured against. The pages now
    say so, and say which way a fixed threshold would move the figure.
    """
    assert DEFAULT_THRESHOLD_INDEXATION == "income"
    threshold_pages = [
        preset_id
        for preset_id, lines in PUBLIC_LIMITATIONS.items()
        if any("rise with incomes" in line for line in lines)
    ]
    assert sorted(threshold_pages) == [
        "medicare-surcharge-2pp",
        "middle-class-rate-cut-2pp",
        "millionaire-surtax-5pp",
        "top-rate-39-6",
        "top-rate-45",
        "ultra-millionaire-surtax-3pp",
    ]
    for lines in PUBLIC_LIMITATIONS.values():
        for line in lines:
            assert "stay fixed while incomes grow" not in line
            assert "is not indexed" not in line

    for preset_id in threshold_pages:
        preset = PRESET_POLICIES[resolve_preset(preset_id)]
        rate, threshold = preset["rate_change"] / 100.0, float(preset["threshold"])
        ordinary = not preset.get("agi_inclusive_base", False)
        rising = _ten_year(rate, threshold, "income", ordinary)
        fixed = _ten_year(rate, threshold, "nominal", ordinary)
        assert abs(fixed) > abs(rising), preset_id
        if preset_id == "top-rate-39-6":
            # "by about a fifth" on that page.
            assert 0.15 <= abs(fixed) / abs(rising) - 1.0 <= 0.25


def test_the_surtax_sentences_name_the_income_column_the_model_reads():
    """Only the surtax above $2 million is priced on adjusted gross income; the
    other two read taxable income, and all three pages used to say AGI."""
    for preset_id in ("millionaire-surtax-5pp", "medicare-surcharge-2pp", "ultra-millionaire-surtax-3pp"):
        on_agi = PRESET_POLICIES[resolve_preset(preset_id)].get("income_measure") == "agi"
        text = " ".join(PUBLIC_LIMITATIONS[preset_id])
        assert ("adjusted gross income above the threshold" in text) is on_agi, preset_id
        assert ("all taxable income above the threshold" in text) is not on_agi, preset_id


@pytest.mark.parametrize(
    ("preset_id", "sentence"),
    [
        ("ctc-extension", "this calculator would give ${total:.0f}B, {above:.0f}% more"),
        ("amt-extend-tcja-relief", "the calculator would give ${total:.0f}B"),
    ],
)
def test_a_page_quotes_its_own_score_on_the_published_years(preset_id, sentence):
    """Both published figures cover FY2025-2034, a year earlier than the page."""
    from api import _build_preset_policy

    policy, use_real_data = _build_preset_policy(resolve_preset(preset_id))
    scorer = FiscalPolicyScorer(start_year=2025, use_real_data=use_real_data)
    total = sum(scorer.score_policy(policy).final_deficit_effect)
    # The Tax Policy Center's figure for the credit, which its sentence names.
    text = sentence.format(total=total, above=100 * (total / 692.8 - 1))
    assert text in " ".join(PUBLIC_LIMITATIONS[preset_id])


def test_the_pages_with_a_set_amount_name_that_amount():
    """Each says where its amount came from, so the amount must be the module's."""
    from fiscal_model.climate import CLIMATE_BASELINE
    from fiscal_model.tax_expenditures import TaxExpenditureType, create_repeal_salt_cap
    from fiscal_model.tax_expenditures_core import BEHAVIORAL_ELASTICITIES

    assert f"${CLIMATE_BASELINE['ira_total_10yr_billions']:.0f}B, evenly" in " ".join(
        PUBLIC_LIMITATIONS["ira-clean-energy-repeal"]
    )
    assert create_repeal_salt_cap().expenditure_type is TaxExpenditureType.SALT
    share = BEHAVIORAL_ELASTICITIES[TaxExpenditureType.SALT]
    for preset_id in ("salt-cap-repeal", "salt-cap-40k-permanent"):
        assert f"includes {share:.0%} for responses" in " ".join(PUBLIC_LIMITATIONS[preset_id])


def test_the_salt_page_quotes_the_second_check_of_its_method():
    """The Joint Committee's score of the $40,000 cap and the calculator's own."""
    from fiscal_model.validation.scorecard import cached_default_scorecard

    rows = {entry.policy_id: entry for entry in cached_default_scorecard().entries}
    row = rows["pl119_21_salt_cap_40k"]
    text = " ".join(PUBLIC_LIMITATIONS["salt-cap-repeal"])
    assert f"raises ${-row.official_10yr_billions:,.0f}B over fiscal 2025 to 2034" in text
    assert f"The calculator gives ${-row.model_10yr_billions:,.0f}B" in text
