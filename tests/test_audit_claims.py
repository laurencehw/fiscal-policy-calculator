"""Reader-facing credibility captions avoid internal jargon and overclaims.

The 44-row benchmark tier is presented to readers as "Pre-registered" (not
"out-of-sample", which is reserved for the sealed checks, and without the
internal label "Tier 1").
"""

from __future__ import annotations

from fiscal_model.estate import create_biden_estate_proposal
from fiscal_model.policies import PolicyType, TaxPolicy
from fiscal_model.preset_ids import resolve_preset
from fiscal_model.validation.credibility import (
    EmpiricalBand,
    band_for_policy_class,
    format_band_caption,
    get_credibility_for_result,
)


def _assert_clean(text: str, *, context: str) -> None:
    lower = text.lower()
    assert "tier 1" not in lower, f"{context} mentions 'Tier 1': {text!r}"
    assert "out-of-sample" not in lower, f"{context} mentions 'out-of-sample': {text!r}"
    assert "out of sample" not in lower, f"{context} mentions 'out of sample': {text!r}"


def test_format_band_caption_avoids_tier1_and_out_of_sample():
    band = band_for_policy_class("ordinary_rate_change")
    assert band is not None
    with_band = format_band_caption(band, point_estimate=-500.0)
    assert with_band.startswith("Pre-registered accuracy,")
    _assert_clean(with_band, context="with_band")

    single = EmpiricalBand(
        policy_class="corporate",
        class_label="corporate",
        n=1,
        mean_abs_pct_error=10.0,
        median_abs_pct_error=10.0,
        max_abs_pct_error=10.0,
        rows_inside_mean_band=1,
        worst_policy_id="cbo_opt64_corporate_rate_1pp",
        policy_ids=("cbo_opt64_corporate_rate_1pp",),
    )
    single_caption = format_band_caption(single, point_estimate=-200.0)
    assert single_caption.startswith("Pre-registered accuracy,")
    _assert_clean(single_caption, context="single_band")

    no_band = format_band_caption(None, reason="no pre-registered row scores a tariff")
    assert no_band.startswith("No error band:")
    _assert_clean(no_band, context="no_band")

    outside = format_band_caption(
        None,
        reason="the 4 pre-registered corporate rows test changes of up to 1 points",
        outside_range=True,
    )
    assert outside.startswith("No error band:")
    _assert_clean(outside, context="outside_range")


def test_credibility_for_band_and_no_band_policies_uses_honest_tier_wording():
    banded_policy = TaxPolicy(
        name="1pp, all brackets",
        description="probe",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.01,
        affected_income_threshold=0.0,
    )
    banded = get_credibility_for_result(point_estimate=-1000.0, policy=banded_policy)
    assert banded is not None
    _assert_clean(banded.caption, context="banded.caption")
    _assert_clean(banded.no_band_reason, context="banded.no_band_reason")
    for line in banded.limitations:
        _assert_clean(line, context="banded.limitations")

    unbanded = get_credibility_for_result(
        point_estimate=-450.0, policy=create_biden_estate_proposal()
    )
    assert unbanded is not None
    _assert_clean(unbanded.caption, context="unbanded.caption")
    _assert_clean(unbanded.no_band_reason, context="unbanded.no_band_reason")
    for line in unbanded.limitations:
        _assert_clean(line, context="unbanded.limitations")

    own_row = get_credibility_for_result(
        point_estimate=-231.4, policy_name=resolve_preset("top-rate-39-6")
    )
    assert own_row is not None
    assert own_row.own_row_tier == "out_of_sample"
    assert own_row.own_row_tier_label == "Pre-registered prediction"
    _assert_clean(own_row.own_row_tier_label, context="own_row.own_row_tier_label")
    _assert_clean(own_row.own_row_caption, context="own_row.own_row_caption")
    _assert_clean(own_row.caption, context="own_row.caption")
