"""
Tests for presets added in Apr 2026: the 3-Point Surtax on Income Above $2M,
Top Rate to 45%, High-Earner Medicare Surcharge, and the four new
spending programs (Student Debt Forgiveness, Universal Childcare,
Medicare Buy-in 55+, High-Speed Rail).

These verify the presets are discoverable via the app data map, have
consistent schemas, and produce scoreable policies when routed through
the executor.
"""

from __future__ import annotations

import pytest

from fiscal_model.app_data import CBO_SCORE_MAP, PRESET_POLICIES
from fiscal_model.ui.policy_input_spending import SPENDING_PRESETS

NEW_TAX_PRESETS = [
    "3-Point Surtax on Income Above $2M",
    "Top Rate to 45%",
    "High-Earner Medicare Surcharge 2pp",
]

NEW_SPENDING_PRESETS = [
    "Student Debt Forgiveness ($400B one-time)",
    "Universal Childcare ($100B/yr)",
    "Medicare Buy-in Age 55+ ($50B/yr)",
    "High-Speed Rail Program ($30B/yr)",
]


@pytest.mark.parametrize("name", NEW_TAX_PRESETS)
def test_tax_preset_is_in_preset_policies(name):
    assert name in PRESET_POLICIES, f"{name} missing from PRESET_POLICIES"


#: "Top Rate to 45%" is deliberately absent from CBO_SCORE_MAP. It carried an
#: ``official_score`` of -$420B attributed to TPC until the Phase E provenance
#: pass established that no such TPC (or CBO/JCT) figure exists, and the entry
#: was removed rather than left quoting a number nobody published. The preset
#: itself still ships and is still scoreable — it simply has no official
#: comparison, which is the normal case for most of PRESET_POLICIES.
#:
#: Lane R2 added two more on the same rule. "3-Point Surtax on Income Above $2M",
#: called "Warren Ultra-Millionaire Surtax" until December 2026, quoted TPC's
#: -$350B: TPC's *AGI Surtax Options* simulation is thirteen tables and every one
#: of them is a 10 percent surtax, so no 3pp figure
#: exists - and Warren's own Ultra-Millionaire Tax Act is a wealth tax on net
#: worth, so the preset's shape matches no scored proposal. "High-Earner
#: Medicare Surcharge 2pp" quoted Treasury's -$310B: the FY2025 Green Book's
#: proposal is a **1.2pp** increase and prints $403,790M, the FY2024 volume
#: prints $344,371M, and -$310B is neither. Quoting Treasury's own figure
#: instead would have put a 1.2pp number beside a 2pp preset, so the entry was
#: removed rather than replaced.
PRESETS_WITHOUT_AN_OFFICIAL_SCORE = {
    "Top Rate to 45%",
    "3-Point Surtax on Income Above $2M",
    "High-Earner Medicare Surcharge 2pp",
}


@pytest.mark.parametrize("name", NEW_TAX_PRESETS)
def test_tax_preset_has_cbo_score_entry(name):
    """CBO_SCORE_MAP should have a parallel entry for documentation."""
    if name in PRESETS_WITHOUT_AN_OFFICIAL_SCORE:
        assert name not in CBO_SCORE_MAP, (
            f"{name} has no traceable official score; it must not reappear in "
            "CBO_SCORE_MAP without a citation"
        )
        return
    assert name in CBO_SCORE_MAP
    entry = CBO_SCORE_MAP[name]
    assert "official_score" in entry
    assert "source" in entry


@pytest.mark.parametrize("name", NEW_TAX_PRESETS)
def test_tax_preset_has_required_fields(name):
    preset = PRESET_POLICIES[name]
    assert "rate_change" in preset
    assert "threshold" in preset
    assert "description" in preset
    # All three new presets are tax increases on high earners.
    assert preset["rate_change"] > 0
    assert preset["threshold"] >= 400_000


@pytest.mark.parametrize("name", NEW_SPENDING_PRESETS)
def test_spending_preset_has_required_fields(name):
    assert name in SPENDING_PRESETS
    preset = SPENDING_PRESETS[name]
    for key in ("annual_spending", "category", "multiplier", "duration", "description"):
        assert key in preset
    assert preset["annual_spending"] > 0
    assert 0.3 <= preset["multiplier"] <= 2.0  # in plausible multiplier range


def test_student_debt_is_one_time():
    """Student debt forgiveness is a single-year outlay."""
    preset = SPENDING_PRESETS["Student Debt Forgiveness ($400B one-time)"]
    assert preset["is_one_time"] is True
    assert preset["duration"] == 1


def test_the_two_million_surtax_starts_above_the_top_rate_page():
    surtax = PRESET_POLICIES["3-Point Surtax on Income Above $2M"]
    top_rate = PRESET_POLICIES["Top Rate to 39.6% (Biden FY2025)"]
    assert surtax["threshold"] > top_rate["threshold"]


def test_the_rate_cut_above_50k_says_who_gets_most_of_it():
    """It was called "Middle Class Tax Cut" until December 2026.

    By the page's own "Who pays" table, the highest-income fifth gets most of the
    cut, which is also why its label for Build is "regressive".
    """
    cut = PRESET_POLICIES["2-Point Rate Cut on Income Above $50K"]
    assert cut["rate_change"] == -2.0
    assert "most of the cut goes to them" in cut["description"]
    assert cut["tags"]["progressivity"] == "regressive"


def test_total_tax_preset_count_grew():
    """Sanity: the preset count should have increased by at least the 3 new."""
    # Baseline count from README (49 presets); allow room for growth.
    assert len(PRESET_POLICIES) >= 49
