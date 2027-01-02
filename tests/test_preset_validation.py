"""
Tests for the preset → validation-scorecard badge mapping.

Addressed by **stable preset id** wherever possible: the display labels embed
the official score and move whenever a target does, so a test keyed on a label
breaks on a rename that is not a defect.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from fiscal_model.app_data import PRESET_POLICIES
from fiscal_model.preset_ids import PRESET_ID_BY_LABEL, label_for_preset_id
from fiscal_model.ui.preset_validation import (
    BADGE_SCORECARD_ID_BY_LABEL,
    LEGACY_CALIBRATED_PRESET_IDS,
    PRESET_ID_TO_SCORECARD_ID,
    PRESET_TO_SCORECARD_ID,
    TIER_FITTED,
    TIER_LABELS,
    TIER_NO_ROW,
    TIER_OUT_OF_SAMPLE,
    TIER_RECONSTRUCTION,
    WITHDRAWN_LABEL,
    badge_tier,
    get_validation_badge,
    is_calibrated_reference,
    reset_scorecard_cache,
)

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _clear_cache():
    """Make sure each test sees a fresh scorecard cache."""
    reset_scorecard_cache()
    yield
    reset_scorecard_cache()


def test_every_mapped_preset_exists_in_the_catalog():
    """The mapping cannot reference presets that no longer exist."""
    known = set(PRESET_ID_BY_LABEL.values())
    missing = [pid for pid in PRESET_ID_TO_SCORECARD_ID if pid not in known]
    assert not missing, f"Mapped preset ids missing from preset_ids: {missing}"

    missing_labels = [
        name for name in BADGE_SCORECARD_ID_BY_LABEL if name not in PRESET_POLICIES
    ]
    assert not missing_labels, f"Mapped labels missing from the catalog: {missing_labels}"


def test_every_mapped_score_id_appears_in_scorecard():
    """The mapping cannot reference scorecard ids that no longer get computed."""
    from fiscal_model.validation import cached_default_scorecard

    summary = cached_default_scorecard()
    seen = {e.policy_id for e in summary.entries}
    missing = [sid for sid in PRESET_ID_TO_SCORECARD_ID.values() if sid not in seen]
    assert not missing, f"Mapped score ids missing from scorecard: {missing}"


def test_the_label_views_are_derived_from_the_id_map():
    """Labels are a view, never a second source of truth.

    H1 is renaming five preset labels in a parallel lane; a label-keyed map
    would drop those entries on merge without anything noticing.
    """
    assert BADGE_SCORECARD_ID_BY_LABEL == {
        label_for_preset_id(pid): sid for pid, sid in PRESET_ID_TO_SCORECARD_ID.items()
    }
    assert PRESET_TO_SCORECARD_ID == {
        label_for_preset_id(pid): sid
        for pid, sid in PRESET_ID_TO_SCORECARD_ID.items()
        if pid in LEGACY_CALIBRATED_PRESET_IDS
    }


def test_the_legacy_map_keeps_the_members_the_old_package_code_reads():
    """``composer._tier_for`` reads this map's *membership* as "calibrated".
    Widening it would extend that claim to every tariff, pharma and enforcement
    preset, so the new coverage lives in the id map instead. Pinned so that a
    later widening is a deliberate act with that call site moved in the same
    commit. The result page asks ``is_calibrated_reference`` instead."""
    assert len(PRESET_TO_SCORECARD_ID) == 24
    # 44 until lane R2 retired the Warren surtax's and the Medicare
    # surcharge's Tier 1 rows and removed their CBO_SCORE_MAP official scores
    # with them. The legacy map is untouched at 24, which is the invariant this
    # test is really guarding: the id map may shrink or grow, the membership
    # read as "calibrated" may not drift with it.
    # 59 until the two pages on ending a deduction joined, each with a comparison, and 61
    # until the one on halving the clean-electricity credits did.
    assert len(PRESET_ID_TO_SCORECARD_ID) == 62
    assert LEGACY_CALIBRATED_PRESET_IDS <= set(PRESET_ID_TO_SCORECARD_ID)


def test_get_validation_badge_accepts_an_id_or_a_label():
    by_id = get_validation_badge("tcja-full-extension")
    by_label = get_validation_badge(label_for_preset_id("tcja-full-extension"))
    assert by_id == by_label
    assert by_id is not None
    assert by_id["rating"] in {"Excellent", "Good", "Acceptable", "Poor", "Error"}
    assert by_id["icon"]
    assert "signed_pct" in by_id
    assert by_id["policy_name"]


def test_get_validation_badge_unknown_preset_returns_none():
    assert get_validation_badge("Custom Policy") is None
    assert get_validation_badge("nonexistent") is None


def test_a_fitted_badge_says_tuned_rather_than_excellent():
    """The rating on a fitted row is measuring arithmetic — the constant was set
    to the target. "Estate: n=3, 0.0%, Excellent" is the failure mode.

    The example was the SS donut until H9 moved its target onto CBO Option 62
    alternative 2, cap elimination until lane REVIEW-SS-cap priced it from SSA's
    wage distribution, corporate AMT repeal until its row moved to its figure's
    own years, 3.0% from it, and the estate exemption until lane
    REVIEW-law-of-2017-from-returns worked it out. The larger tax on investment
    income and the larger premium credits repeat CBO's amounts."""
    for preset_id in ("niit-expand", "aca-ptc-extend-enhanced"):
        badge = get_validation_badge(preset_id)
        assert badge is not None
        assert badge["tier"] == TIER_FITTED
        assert badge["rating"] == "Excellent"  # the underlying figure is unchanged
        assert badge["tier_label"] == "Tuned to match"
        assert "Excellent" not in badge["caption"]
        assert badge["caption"].startswith("Repeats published amounts")
        assert "is not a test of the calculator" in badge["caption"]
        assert is_calibrated_reference(preset_id)


def test_an_amount_that_gives_its_figure_back_says_that_it_does_so_by_construction():
    """No page is in this case today. One that is has to say so."""
    from fiscal_model.ui import preset_validation

    entry = preset_validation._scorecard_row("repeal_corporate_amt")
    caption = preset_validation._caption({**entry, "abs_pct": 0.4}, TIER_FITTED)
    assert "Tuned to match $" in caption and "by construction" in caption


@pytest.mark.parametrize(
    ("preset_id", "gap"),
    [
        ("amt-repeal-corporate", "2.0%"),
        ("international-package", "44.1%"),
    ],
)
def test_a_calibrated_badge_with_a_gap_prints_it(preset_id, gap):
    """"Tuned to match $632B" alone would be false of a page 44% away from it. Its
    amount was set to an older figure, so the caption gives the gap and says why
    that is not a test."""
    badge = get_validation_badge(preset_id)
    assert badge["tier"] == TIER_FITTED
    assert badge["tier_label"] == "Tuned to match"
    assert f"Tuned to match, {gap} from" in badge["caption"]
    assert "by construction" not in badge["caption"]
    assert "is not a test of the calculator" in badge["caption"]


def test_the_result_page_calls_only_set_amounts_calibrated():
    """The old app labeled every page of the legacy map "Calibrated reference",
    most of which are worked out from data now."""
    from fiscal_model.app_data import CBO_SCORE_MAP
    from fiscal_model.ui.tabs.results_summary import _resolve_tier

    def tier(preset_id: str) -> str:
        return _resolve_tier(label_for_preset_id(preset_id), CBO_SCORE_MAP)[0]

    assert tier("international-package") == "calibrated"
    assert tier("charitable-deduction-cap") == "benchmarked"
    assert tier("carbon-tax-50") == "benchmarked"
    assert tier("tcja-full-extension") == "benchmarked"
    assert tier("corporate-28pct") == "benchmarked"
    assert tier("salt-cap-repeal") == "benchmarked"
    assert tier("middle-class-rate-cut-2pp") == "generic"


def test_a_real_policy_badge_prints_its_gap_and_says_that_nothing_is_fitted():
    badge = get_validation_badge("stock-buyback-tax-4pct")
    assert badge is not None
    assert badge["tier"] == TIER_RECONSTRUCTION
    assert badge["tier_label"] == "Real-policy check"
    assert "Real-policy check, 115.6% from" in badge["caption"]
    assert "no constant is fitted to this figure" in badge["caption"]
    assert not is_calibrated_reference("stock-buyback-tax-4pct")


def test_a_withdrawn_comparison_is_called_one():
    """No document prints a score of the policy, so no average counts the row. The
    caption called it a reconstruction like any other until December 2026."""
    for preset_id, gap in (
        ("drug-reference-pricing", "512.9%"),
        ("drug-negotiation-expand", "87.8%"),
    ):
        badge = get_validation_badge(preset_id)
        assert badge["tier_label"] == "Withdrawn comparison"
        assert f"Withdrawn comparison, {gap} from" in badge["caption"]
        assert not is_calibrated_reference(preset_id)


def test_the_kinds_of_check_have_the_names_that_the_website_gives_them():
    """``web/lib/tiers.ts`` has the words a reader meets on the site."""
    text = (REPO / "web" / "lib" / "tiers.ts").read_text(encoding="utf-8")
    on_the_site = dict(re.findall(r'key: "(\w+)".*?singular: "([^"]+)"', text, flags=re.DOTALL))
    names = {
        "none" if tier == TIER_NO_ROW else tier: label for tier, label in TIER_LABELS.items()
    }
    names["retired"] = WITHDRAWN_LABEL
    for key, label in names.items():
        assert on_the_site[key].lower().startswith(label.lower()), key


def test_an_option_check_is_not_reported_as_fitted():
    """A ``Generic`` row carries ``calibrated_to_target=True`` by default, so a
    tier resolved off the flag alone would report the option checks as fitted rows.

    ``medicare-surcharge-2pp`` was this test's subject until lane R2 retired
    its row: Treasury's FY2025 Green Book prices a **1.2pp** surcharge at
    $403,790M and -$310.0B appears in no volume. The subject is now the single
    badged Tier 1 preset that survives, whose target is a printed Green Book
    row ($245,924M, report p. 242).
    """
    badge = get_validation_badge("top-rate-39-6")
    assert badge is not None
    assert badge["category"] == "Generic"
    assert badge["calibrated_to_target"] is True
    assert badge["tier"] == TIER_OUT_OF_SAMPLE
    assert badge["tier_label"] == "Option check"
    assert "Option check, 27.5% from" in badge["caption"]
    assert "recorded before the calculator was run on it" in badge["caption"]


def test_a_range_target_reports_containment_rather_than_a_percentage(monkeypatch):
    inside = get_validation_badge("pillar-two-adoption")
    assert inside is not None
    assert inside["within_range"] is True
    assert inside["icon"] == "🟢"
    assert "inside it, so the percentage is only its distance" in inside["caption"]

    # No page is compared with a range it falls outside since the 15% corporate
    # page took a single July 2026 figure (2026-12-23), so the older row is
    # pointed at here.
    monkeypatch.setitem(PRESET_ID_TO_SCORECARD_ID, "corporate-15pct", "trump_corporate_15")
    outside = get_validation_badge("corporate-15pct")
    assert outside is not None
    assert outside["within_range"] is False
    assert "outside it" in outside["caption"]


def test_small_amounts_keep_a_decimal_so_a_distance_is_not_rounded_away():
    """``_money`` prints a *distance to a published range* as well as a target,
    and whole billions are the wrong resolution for one: a sub-$0.5B distance
    would print "$0B", which reads as *inside* the range — the one thing the
    field exists to distinguish.

    This was written against a live row: ``reciprocal_tariffs`` sat $3.2B
    outside its nearer bound, and "$3B" understated it. **Lane H8 moved that
    row inside its range** (EO 14257's own partner schedule in place of a flat
    20pp on half of goods imports), so no benchmark now sits a sub-$10B
    distance outside one and this unit test is the only guard the resolution
    has. Do not delete it because the end-to-end case went away; the next
    range revision can put one back.
    """
    from fiscal_model.ui.preset_validation import _money

    assert _money(3.2) == "$3.2B"
    assert _money(-3.2) == "-$3.2B"
    assert _money(0.4) == "$0.4B"
    assert _money(0.0) == "$0.0B"
    # At and above $10B whole billions are right, and the big end is unchanged.
    assert _money(11.4) == "$11B"
    assert _money(162.6) == "$163B"
    assert _money(-1347.0) == "-$1.35T"


def test_no_benchmark_sits_a_sub_ten_billion_distance_outside_its_range():
    """The end-to-end case the test above was written for, and why it is gone.

    Every row with a published range either sits inside it or sits far outside
    — `trump_corporate_15` is $819B out. If this test ever fails, a row has
    acquired a small distance again and the end-to-end assertion below it
    should be restored on that row rather than on `tariff-reciprocal`.
    """
    from fiscal_model.validation.scorecard import cached_default_scorecard

    small = {
        entry.policy_id: entry.distance_to_published_range_billions
        for entry in cached_default_scorecard().entries
        if entry.within_published_range is False
        and entry.distance_to_published_range_billions is not None
        and 0.0 < abs(entry.distance_to_published_range_billions) < 10.0
    }
    assert small == {}, small


def test_the_april_2025_tariffs_are_outside_their_published_range():
    """Where a range is published, the badge gives the distance to it.

    Three houses scored these tariffs at $1.4T to $1.8T. The method of December 2026 gives
    $2.3T. The one before it was inside the range, with a base and a response of its own
    for each tariff.
    """
    badge = get_validation_badge("tariff-reciprocal")
    assert badge is not None
    assert badge["within_range"] is False
    assert badge["icon"] == "🔴"
    assert "Published range -$1.40T to -$1.80T" in badge["caption"], badge["caption"]
    assert "is outside it by $510B" in badge["caption"], badge["caption"]


def test_a_caption_names_the_organization_and_nothing_else():
    """The source line is a citation. Quoted whole it gave captions two sets of
    brackets, and cut to a length it stopped in the middle of a title."""
    for preset_id in PRESET_ID_TO_SCORECARD_ID:
        badge = get_validation_badge(preset_id)
        assert "…" not in badge["caption"], badge["caption"]
        assert re.search(r"\([^()]*\(", badge["caption"]) is None, badge["caption"]

    def named(preset_id: str) -> str:
        return re.search(r"\(([^)]*)\)", get_validation_badge(preset_id)["caption"]).group(1)

    assert named("amt-repeal-corporate") == "Joint Committee on Taxation"
    assert named("tariff-china-60pct") == "Committee for a Responsible Federal Budget"
    assert named("amt-extend-tcja-relief") == "Congressional Research Service"
    assert named("aca-ptc-extend-enhanced") == (
        "Congressional Budget Office and Joint Committee on Taxation"
    )
    assert named("top-rate-39-6") == "U.S. Treasury"
    assert named("pillar-two-adoption") == "reference figure"


def test_a_model_estimate_target_says_so():
    """Six calibrated rows score the repository against its own output."""
    badge = get_validation_badge("drug-negotiation-expand")
    assert badge is not None
    assert badge["provenance"] == "model_estimate"
    assert "this model's own estimate" in badge["caption"]


def test_badge_tier_for_a_preset_with_no_row():
    assert badge_tier("across-the-board-rate-cut-5pp") == "no_row"
    assert not is_calibrated_reference("across-the-board-rate-cut-5pp")


def test_badge_lookup_is_cached():
    """A repeated lookup must hit the cache rather than score the policy again."""
    from fiscal_model.ui.preset_validation import _scorecard_row

    reset_scorecard_cache()
    assert _scorecard_row.cache_info().hits == 0

    get_validation_badge("tcja-full-extension")
    get_validation_badge("tcja-full-extension")
    badge_tier("tcja-full-extension")

    info = _scorecard_row.cache_info()
    assert info.misses == 1
    assert info.hits == 2


def test_badge_returns_none_when_compute_fails(monkeypatch):
    """A scorecard failure must not break the sidebar — fall back to no badge."""
    from fiscal_model.ui import preset_validation as module

    def _boom(policy_id):
        raise RuntimeError("boom")

    monkeypatch.setattr(module, "_scorecard_row", _boom)
    reset_scorecard_cache()

    assert get_validation_badge("tcja-full-extension") is None
