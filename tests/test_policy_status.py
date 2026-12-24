"""Tests for the curated policy-status map ("date the law")."""

from __future__ import annotations

from fiscal_model.app_data import PRESET_POLICIES
from fiscal_model.policy_status import (
    LAW_BEFORE_2022_ACT,
    POLICY_STATUS_MAP,
    STATUS_AS_OF,
    TARIFF_LEVEL_SCORED_AGAINST,
    TARIFF_STATUS_AS_OF,
    TODAYS_LAW_STATUS_AS_OF,
    PolicyStatus,
    get_policy_status,
)


def test_every_status_key_is_a_real_preset():
    """A renamed preset must not silently orphan its status curation."""
    unknown = [name for name in POLICY_STATUS_MAP if name not in PRESET_POLICIES]
    assert unknown == [], f"status entries for unknown presets: {unknown}"


def test_statuses_are_valid_and_carry_notes():
    valid = {"proposed", "enacted", "superseded", "partially", "in_effect", "struck_down"}
    for name, status in POLICY_STATUS_MAP.items():
        assert status.status in valid, name
        assert status.note, name
        # An unknown status would fall back to its own code and a blank icon.
        assert status.label != status.status, name
        assert status.icon != "⚪" or status.status == "proposed", name


def test_tcja_extension_is_superseded():
    status = get_policy_status("🏛️ TCJA Full Extension (CBO: $3.42T)")
    assert status is not None
    assert status.status == "superseded"
    assert "July 2025" in status.note


def test_green_book_proposals_marked_proposed():
    status = get_policy_status("🌍 Biden International Package (-$632B)")
    assert status is not None and status.status == "proposed"


def test_the_proposals_moved_onto_todays_law_say_so():
    """Each was scored or compared on the law before July 2025 until lanes
    REVIEW-todays-law, REVIEW-foreign-income and REVIEW-corporate-receipts."""
    for name in (
        "👶 Restore the 2021 Child Tax Credit ($553B)",
        "🏠 Lower the Estate Exemption to $3.5M (-$430B)",
        "🏠 Eliminate Estate Tax ($407B)",
        "⚖️ Repeal Individual AMT ($271B)",
        "🌍 Tax Foreign Profits at the Full Rate (-$468B)",
        "🌍 End the FDII Export Deduction (-$167B)",
        "🏢 Raise the Corporate Rate to 28% (-$1.41T)",
        "🏢 Cut the Corporate Rate to 15% ($1.10T)",
    ):
        status = get_policy_status(name)
        assert status is not None and status.status == "proposed", name
        assert not status.pre_2025_law and not status.scored_against, name
        assert "P.L. 119-21" in status.note and "measured against that" in status.note, name
        # The $3.5M exemption is in no Treasury budget, although its note said so.
        assert "Green Book" not in status.note, name
        assert status.as_of == TODAYS_LAW_STATUS_AS_OF > STATUS_AS_OF, name


def test_unknown_preset_returns_none():
    assert get_policy_status("Custom Policy") is None
    assert get_policy_status(None) is None
    assert get_policy_status("Not A Preset") is None


def test_status_dataclass_is_frozen():
    from dataclasses import FrozenInstanceError

    import pytest

    status = PolicyStatus("proposed", "note")
    with pytest.raises(FrozenInstanceError):
        status.status = "enacted"  # type: ignore[misc]


def test_pre_2025_law_scores_are_flagged():
    """Presets whose score answers the pre-2025 question carry the flag the site reads."""
    flagged = {name for name, status in POLICY_STATUS_MAP.items() if status.pre_2025_law}
    assert "🏛️ TCJA Full Extension (CBO: $3.42T)" in flagged
    assert "🌱 Repeal EV Credits (-$182B)" in flagged
    assert "🌱 Repeal IRA Clean Energy Credits (-$851B)" in flagged
    assert "🌱 Extend IRA Credits Beyond 2032" in flagged
    assert "🔍 IRS Funding in the 2022 Law (-$101B)" in flagged
    assert "🔍 Restore IRS Funding" not in flagged
    # Scored against the current-law cap path since PR #161, so not pre-2025.
    assert "📋 Repeal SALT Cap ($1.17T)" not in flagged
    # Later law changed what these two start from, but nothing like them was enacted.
    still_proposed = {
        "🌍 Biden International Package (-$632B)",
        "🌍 Pillar Two Adoption",
    }
    assert still_proposed < flagged
    for name in flagged:
        status = POLICY_STATUS_MAP[name]
        if name in still_proposed:
            assert status.status == "proposed", name
            assert "P.L. 119-21" in status.note, name
        else:
            assert status.status in {"superseded", "partially"}, name
    # The IRS funding is the one score that starts from a law older than that, so it
    # names the law.
    older = {name for name in flagged if POLICY_STATUS_MAP[name].scored_against}
    assert older == {"🔍 IRS Funding in the 2022 Law (-$101B)"}
    assert {POLICY_STATUS_MAP[name].scored_against for name in older} == {LAW_BEFORE_2022_ACT}


def test_every_tariff_says_what_it_is_measured_against():
    """A tariff score is a change from 2024's tariffs, which the baseline has moved past."""
    tariffs = {name for name, preset in PRESET_POLICIES.items() if preset.get("is_trade")}
    assert len(tariffs) == 5
    for name in tariffs:
        status = get_policy_status(name)
        assert status is not None, name
        assert status.scored_against == TARIFF_LEVEL_SCORED_AGAINST, name
        assert status.as_of == TARIFF_STATUS_AS_OF > STATUS_AS_OF, name
        assert not status.pre_2025_law, name
        assert "in place in 2024" in status.note or "collected in 2024" in status.note, name
    # Only tariffs are measured that way.
    measured = {
        name
        for name, status in POLICY_STATUS_MAP.items()
        if status.scored_against == TARIFF_LEVEL_SCORED_AGAINST
    }
    assert measured == tariffs


def test_the_supreme_court_ruling_is_on_the_pages_it_changed():
    """The ruling ended the emergency-powers tariffs and left Section 232 alone."""
    by_type = {
        preset["trade_type"]: get_policy_status(name)
        for name, preset in PRESET_POLICIES.items()
        if preset.get("is_trade")
    }
    assert by_type["reciprocal"].status == "struck_down"
    assert by_type["auto_25"].status == by_type["steel_25"].status == "in_effect"
    for status in by_type.values():
        assert "Supreme Court" in status.note
        assert "February" in status.note and "2026" in status.note


def test_ev_credit_repeal_is_superseded():
    status = get_policy_status("🌱 Repeal EV Credits (-$182B)")
    assert status is not None and status.status == "superseded"
    assert "30 September 2025" in status.note
