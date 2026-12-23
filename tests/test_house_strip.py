"""The proposal-page strip reports estimator_ranges, not a second copy of it."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import api
from fiscal_model.preset_ids import resolve_preset
from fiscal_model.ui.estimator_ranges import corporate_estimator_range, house_strip
from fiscal_model.ui.preset_validation import TIER_RECONSTRUCTION, get_validation_badge

ROOT = Path(__file__).resolve().parents[1]


def _policy(preset_id: str):
    label = resolve_preset(preset_id) or preset_id
    policy, _use_real_data = api._build_preset_policy(label)
    return policy


def _headline(preset_id: str) -> float:
    path = ROOT / "site_data" / "presets" / f"{preset_id}.json"
    return float(json.loads(path.read_text(encoding="utf-8"))["conventional"]["ten_year_deficit_impact"])


def test_the_corporate_strip_equals_the_converted_range():
    policy = _policy("corporate-28pct")
    model = _headline("corporate-28pct")
    badge = get_validation_badge("corporate-28pct")
    assert badge is not None and badge["tier"] == TIER_RECONSTRUCTION
    strip = house_strip(
        policy_id="corporate_28_current_law",
        policy=policy,
        model_billions=model,
        # A real-policy check, so no house on the strip is the figure the score
        # was set from.
        fitted_target_billions=None,
    )
    assert strip is not None
    rate = (float(policy._get_reform_rate()) - float(policy.baseline_rate)) * 100.0
    converted = corporate_estimator_range(rate_change_pp=rate, model_billions=model)
    assert converted is not None
    assert [row["value_billions"] for row in strip["estimates"]] == [
        estimate.value_billions for estimate in converted.estimates
    ]
    assert strip["model_billions"] == model
    assert not any(row["fitted"] for row in strip["estimates"])


def test_the_2024_range_is_drawn_as_printed_not_as_a_scaled_28pct():
    """A scaled 28% yield and Tax Foundation's own 15% score must not share a strip.

    No page shows this row since 2026-12-23, so the id is given here.
    """
    from fiscal_model.ui.estimator_ranges import published_range_for

    policy = _policy("corporate-15pct")
    strip = house_strip(
        policy_id="trump_corporate_15",
        policy=policy,
        model_billions=_headline("corporate-15pct"),
    )
    published = published_range_for("trump_corporate_15")
    assert strip is not None and published is not None
    names = {row["estimator"] for row in strip["estimates"]}
    assert names == {"Tax Foundation", "Penn Wharton Budget Model"}
    assert "JCT" not in names and "Treasury OTA" not in names
    assert {row["value_billions"] for row in strip["estimates"]} == {
        published.low_billions,
        published.high_billions,
    }
    assert strip["range"]["label"] == "Tax Foundation–PWBM range"
    assert strip["basis"] == ""


def test_a_published_range_is_drawn_for_the_three_range_rows():
    for preset_id, policy_id in (
        ("corporate-15pct", "trump_corporate_15"),
        ("pillar-two-adoption", "pillar_two_adoption"),
        ("tariff-reciprocal", "reciprocal_tariffs"),
    ):
        strip = house_strip(
            policy_id=policy_id,
            policy=_policy(preset_id),
            model_billions=_headline(preset_id),
        )
        assert strip is not None and strip["range"] is not None, preset_id
        assert strip["range"]["low_billions"] < strip["range"]["high_billions"]


def test_the_corporate_pages_draw_the_scores_on_todays_law():
    """JCT's in CBO's December 2026 volume, and Tax Foundation's of July 2026."""
    for preset_id, policy_id, figures in (
        ("corporate-28pct", "corporate_28_current_law", {"Tax Foundation": -1410.0, "JCT": -1084.3}),
        ("corporate-15pct", "corporate_15_current_law", {"Tax Foundation": 1104.6, "JCT": 929.4}),
    ):
        strip = house_strip(
            policy_id=policy_id,
            policy=_policy(preset_id),
            model_billions=_headline(preset_id),
        )
        assert strip is not None and strip["range"] is None, preset_id
        drawn = {row["estimator"]: row["value_billions"] for row in strip["estimates"]}
        assert drawn == pytest.approx(figures), preset_id


def test_a_corporate_strip_says_which_two_scores_the_model_is_set_from():
    """BET2: the credit factor is fitted to Tax Foundation's and PWBM's 2024 scores.

    The newer scores on the pages' strips are not the ones it was set from, so none
    is marked, and the caveat still names the two. The 2024 range draws those two
    houses and marks them.
    """
    for preset_id, policy_id, marked in (
        ("corporate-28pct", "corporate_28_current_law", set()),
        ("corporate-15pct", "corporate_15_current_law", set()),
        ("corporate-15pct", "trump_corporate_15", {"Tax Foundation", "Penn Wharton Budget Model"}),
    ):
        strip = house_strip(
            policy_id=policy_id,
            policy=_policy(preset_id),
            model_billions=_headline(preset_id),
        )
        assert strip is not None
        assert {row["estimator"] for row in strip["estimates"] if row["calibrated"]} == marked
        assert "Tax Foundation's and Penn Wharton's" in strip["caveat"]


def test_a_non_corporate_strip_marks_nothing_calibrated():
    from fiscal_model.corporate import CORPORATE_MODE_REPORTED, create_corporate_rate_change

    policy = create_corporate_rate_change(0.07, mode=CORPORATE_MODE_REPORTED)
    strip = house_strip(policy_id="biden_corporate_28", policy=policy, model_billions=-1397.2)
    assert strip is not None
    assert not any(row.get("calibrated") for row in strip["estimates"])
    assert "Penn Wharton" not in strip["caveat"]


def test_a_reform_two_houses_scored_draws_both_with_their_windows():
    from fiscal_model.ui.estimator_ranges import house_estimates_for

    rows = house_estimates_for("trump_universal_10")
    assert {row.estimator for row in rows} == {
        "Tax Foundation",
        "Committee for a Responsible Federal Budget",
    }
    strip = house_strip(policy_id="trump_universal_10", policy=object(), model_billions=-1381.0)
    assert strip is not None
    assert strip["subject"] == "Published scores of this reform"
    assert [row["value_billions"] for row in strip["estimates"]] == [-2171.1, -1800.0]
    # Different windows are named, never silently merged into one tag.
    assert strip["window"] == ""
    assert "FY2025-2034" in strip["caveat"] and "FY2026-2035" in strip["caveat"]


def test_the_fitted_house_is_marked_and_one_house_draws_nothing():
    from fiscal_model.ui.estimator_ranges import house_estimates_for

    def fitted(target: float) -> dict[str, bool]:
        strip = house_strip(
            policy_id="tcja_full_extension",
            policy=object(),
            model_billions=3893.4,
            fitted_target_billions=target,
        )
        assert strip is not None and strip["window"] == "FY2025-2034"
        return {row["estimator"]: row["fitted"] for row in strip["estimates"]}

    # The live target is CBO's subtotal for the parts the calculator extends. The
    # total drawn here also counts interest and business provisions, so it is not
    # marked as the figure the calculator was set from.
    assert fitted(3423.0) == {"CBO": False, "Penn Wharton Budget Model": False}
    assert fitted(4600.0) == {"CBO": True, "Penn Wharton Budget Model": False}
    assert house_estimates_for("no_such_policy") == ()


def test_every_house_estimate_row_names_a_document_and_a_url():
    from fiscal_model.ui.estimator_ranges import _house_estimates

    for row in _house_estimates():
        assert row.document and row.url.startswith("https://") and row.window
