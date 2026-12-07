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

from fiscal_model.app_data import PRESETS_BY_ID
from fiscal_model.preset_ids import resolve_preset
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
        point_estimate=-968.8, policy_name=resolve_preset("corporate-28pct")
    )
    assert cred is not None
    assert not any(CODE.search(line) for line in cred.limitations)
    gilti = [line for line in cred.limitations if "GILTI" in line]
    assert len(gilti) == 1
