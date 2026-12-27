"""Tests for the curated policy-status map ("date the law")."""

from __future__ import annotations

import re
from pathlib import Path

import fiscal_model
from fiscal_model.app_data import PRESET_POLICIES
from fiscal_model.policy_status import (
    COMPLETE_LIST_STATUS_AS_OF,
    DRUG_STATUS_AS_OF,
    LAW_BEFORE_2022_ACT,
    POLICY_STATUS_MAP,
    STATUS_AS_OF,
    TARIFF_LEVEL_SCORED_AGAINST,
    TARIFF_STATUS_AS_OF,
    TARIFFS_IN_FORCE,
    TODAYS_LAW_STATUS_AS_OF,
    PolicyStatus,
    get_policy_status,
)


def test_every_status_key_is_a_real_preset():
    """A renamed preset must not silently orphan its status curation."""
    unknown = [name for name in POLICY_STATUS_MAP if name not in PRESET_POLICIES]
    assert unknown == [], f"status entries for unknown presets: {unknown}"


def test_statuses_are_valid_and_carry_notes():
    valid = {
        "proposed",
        "enacted",
        "superseded",
        "partially",
        "in_effect",
        "struck_down",
        "hypothetical",
    }
    for name, status in POLICY_STATUS_MAP.items():
        assert status.status in valid, name
        assert status.note, name
        # An unknown status would fall back to its own code and a blank icon.
        assert status.label != status.status, name
        assert status.icon != "⚪" or status.status == "proposed", name


def test_every_proposal_says_where_it_stands():
    """Sixteen of the 61 had no entry until 25 December 2026, so their pages said
    nothing about whether anybody had proposed them."""
    missing = [name for name in PRESET_POLICIES if name not in POLICY_STATUS_MAP]
    assert missing == ["Custom Policy"]


def test_a_note_does_not_repeat_its_chip():
    for name, status in POLICY_STATUS_MAP.items():
        if status.status == "proposed":
            assert "not enacted" not in status.note.lower(), name


def test_a_bill_that_is_not_law_comes_with_its_congress():
    """A bill lapses when its Congress ends, and a note stays on the site after that.

    "The closest bill, ..., would pay more" reads as if the bill were still alive.
    """
    named = 0
    for name, status in POLICY_STATUS_MAP.items():
        for sentence in re.split(r"(?<=[a-z)])\. (?=[A-Z])", status.note):
            if re.search(r"\b(H\.R\.|S\.) \d+", sentence) and " would " in sentence:
                assert re.search(r"of the \d+th Congress \(\d{4}–\d{4}\)", sentence), name
                named += 1
    assert named == 12


def test_a_design_made_for_the_calculator_says_so():
    """Nobody proposed these, so none of them may read as a proposal."""
    made = {name for name, status in POLICY_STATUS_MAP.items() if status.status == "hypothetical"}
    assert {get_policy_status(name).label for name in made} == {"Hypothetical"}
    for name in made:
        status = POLICY_STATUS_MAP[name]
        assert "for the calculator" in status.note, name
        assert status.as_of >= COMPLETE_LIST_STATUS_AS_OF > STATUS_AS_OF, name
    # Senator Warren's bill is a tax on net worth, not a surtax on income.
    surtax = PRESET_POLICIES["3-Point Surtax on Income Above $2M"]
    assert surtax["rate_change"] == 3.0
    assert "3-Point Surtax on Income Above $2M" in made
    assert "net worth" in POLICY_STATUS_MAP["3-Point Surtax on Income Above $2M"].note


def test_the_insulin_page_leaves_medicares_cap_out():
    """Medicare's own cap has been law since January 2023. Until 26 December 2026 the
    page counted it, and most of its score was that part."""
    from fiscal_model.preset_handler import create_policy_from_preset

    label = "💊 Insulin Cap for Private Insurance ($7B)"
    policy = create_policy_from_preset(PRESET_POLICIES[label])
    assert policy.extend_to_private and not policy.insulin_medicare_part
    assert policy.insulin_cap_first_year == 2028
    status = get_policy_status(label)
    assert status.status == "proposed"
    for words in ("S. 4189", "Medicare's own cap took effect in January 2023"):
        assert words in status.note
    assert "from January 2028" in PRESET_POLICIES[label]["description"]


def test_the_drug_package_leaves_out_what_is_already_law():
    from fiscal_model.preset_handler import create_policy_from_preset

    label = "💊 Drug Negotiation and Insulin Package"
    policy = create_policy_from_preset(PRESET_POLICIES[label])
    assert not policy.insulin_medicare_part
    assert not policy.manufacturer_discount_pct
    note = get_policy_status(label).note
    for words in ("Medicare's own insulin cap, since January 2023", "since January 2025"):
        assert words in note


def test_the_drug_price_entries_are_dated_together():
    drugs = [name for name, preset in PRESET_POLICIES.items() if preset.get("is_pharma")]
    assert len(drugs) == 4
    for name in drugs:
        assert POLICY_STATUS_MAP[name].as_of == DRUG_STATUS_AS_OF > STATUS_AS_OF, name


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
        # The child credit's note was written again when the bill it names got a page.
        assert status.as_of >= TODAYS_LAW_STATUS_AS_OF > STATUS_AS_OF, name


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
    assert "📋 Repeal SALT Cap ($916B)" not in flagged
    # Later law changed what these two start from, but nothing like them was enacted.
    still_proposed = {
        "🌍 Biden International Package (-$632B)",
        "🌍 Pillar Two Adoption",
    }
    assert still_proposed < flagged
    # The five older tariffs start from 2024's tariffs, and have a test of their own.
    tariffs = {
        name
        for name in flagged
        if POLICY_STATUS_MAP[name].scored_against == TARIFF_LEVEL_SCORED_AGAINST
    }
    assert len(tariffs) == 5
    flagged -= tariffs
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


def _tariffs(archived: bool) -> dict[str, PolicyStatus]:
    statuses = {
        name: POLICY_STATUS_MAP[name]
        for name, preset in PRESET_POLICIES.items()
        if preset.get("is_trade")
    }
    return {name: s for name, s in statuses.items() if s.pre_2025_law == archived}


def test_an_archived_tariff_says_what_it_is_measured_against():
    """Its score is a change from 2024's tariffs, which the baseline has moved past."""
    archived = _tariffs(archived=True)
    assert len(archived) == 5
    for name, status in archived.items():
        assert status.scored_against == TARIFF_LEVEL_SCORED_AGAINST, name
        assert status.as_of == TARIFF_STATUS_AS_OF > STATUS_AS_OF, name
        assert re.search(r"(in place|collected|paid) in 2024", status.note), name
    # Only tariffs are measured that way.
    measured = {
        name
        for name, status in POLICY_STATUS_MAP.items()
        if status.scored_against == TARIFF_LEVEL_SCORED_AGAINST
    }
    assert measured == set(archived)


def test_a_live_tariff_starts_from_the_tariffs_in_force():
    live = _tariffs(archived=False)
    assert len(live) == 5
    for name, status in live.items():
        assert not status.scored_against, name
        assert status.starts_from == TARIFFS_IN_FORCE, name
        assert status.as_of == TARIFF_STATUS_AS_OF, name
    # The CBO baseline counts older tariffs only for these.
    assert {name for name, s in POLICY_STATUS_MAP.items() if s.starts_from} == set(live)


def test_the_tariffs_in_force_carry_the_month_of_their_table():
    """The phrase on the pages moves when the hand-written table of tariffs does."""
    table = Path(fiscal_model.__file__).parent / "data_files" / "trade" / "tariffs_in_force.csv"
    first_line = table.read_text(encoding="utf-8").splitlines()[0]
    month = re.search(r"in force on \d+ (\w+ \d{4})", first_line).group(1)
    assert TARIFFS_IN_FORCE == f"the tariffs in force in {month}"


def test_the_supreme_court_ruling_is_on_the_pages_it_changed():
    """The ruling ended the emergency-powers tariffs and left Section 232 alone."""
    by_type = {
        PRESET_POLICIES[name]["trade_type"]: status
        for name, status in _tariffs(archived=True).items()
    }
    assert by_type["reciprocal"].status == "struck_down"
    assert by_type["auto_25"].status == by_type["steel_25"].status == "in_effect"
    ended = [
        status
        for name, status in _tariffs(archived=False).items()
        if "Since January 2025" in name or "60 Economies" in name
    ]
    assert len(ended) == 2
    for status in [*by_type.values(), *ended]:
        assert "Supreme Court" in status.note
        assert "February" in status.note and "2026" in status.note


def test_the_pages_that_end_tariffs_name_the_closest_bill():
    notes = {name: status.note for name, status in _tariffs(archived=False).items()}
    (sixty,) = [note for name, note in notes.items() if "60 Economies" in name]
    assert "S. 5390" in sixty
    assert "leaves out Canada and the repayment" in sixty
    for words in ("Metals", "Car, Truck"):
        (note,) = [note for name, note in notes.items() if words in name]
        assert "H.R. 1903" in note, words


def test_ev_credit_repeal_is_superseded():
    status = get_policy_status("🌱 Repeal EV Credits (-$182B)")
    assert status is not None and status.status == "superseded"
    assert "September 30, 2025" in status.note
