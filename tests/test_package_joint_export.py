"""Bet 4: site_data/package-joint.json is package_interactions, exported as is.

The Build page's calculator total reads this file, so it must not drift from the
module it is written from, and it must carry shares only (never the microsim's
dollar levels, which are not on the list-price scale).
"""

from __future__ import annotations

import json
import sys
from itertools import combinations
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from fiscal_model import package_interactions as pi  # noqa: E402
from fiscal_model.foreign_income import (  # noqa: E402
    create_export_deduction_repeal,
    create_foreign_profits_full_rate,
)

SHIPPED = ROOT / "site_data" / "package-joint.json"


@pytest.fixture(scope="module")
def shipped() -> dict:
    return json.loads(SHIPPED.read_text(encoding="utf-8"))


def test_channels_match_the_module(shipped):
    assert set(shipped["channels"]) == set(pi.INTERACTION_CHANNELS)
    for build_id, channels in pi.INTERACTION_CHANNELS.items():
        assert shipped["channels"][build_id] == sorted(channels - {"tcja_composite"})
    assert shipped["measurable"] == sorted(pi.MICROSIM_MEASURABLE_IDS)


def test_pair_kinds_match_the_classifier(shipped):
    expected = {
        (a, b): kind
        for a, b in combinations(sorted(pi.INTERACTION_CHANNELS), 2)
        if (kind := pi.pair_kind(a, b)) is not None
    }
    assert {(p["a"], p["b"]): p["kind"] for p in shipped["pairs"]} == expected
    kinds = {(p["a"], p["b"]): p["kind"] for p in shipped["pairs"]}
    assert kinds[("eitc-childless-expansion", "top-rate-39-6")] == pi.KIND_NO_OVERLAP
    assert kinds[("salt-cap-repeal", "top-rate-39-6")] == pi.KIND_INTERACTING


def test_only_shares_are_exported(shipped):
    for pair in shipped["pairs"]:
        assert set(pair) == {"a", "b", "kind", "share", "reference", "method"}


def test_measured_share_is_reproduced_exactly(shipped):
    for pair in shipped["pairs"]:
        if pair["kind"] == pi.KIND_INTERACTING:
            measured = pi.measured_interaction_share(pair["a"], pair["b"])
            assert measured is not None
            assert pair["share"] == pytest.approx(measured.share, rel=1e-9)
            assert pair["reference"] == measured.reference
            assert pair["method"] == measured.method
    pair = next(
        p for p in shipped["pairs"] if (p["a"], p["b"]) == ("salt-cap-repeal", "top-rate-39-6")
    )
    m = pi.measured_interaction_share(pair["a"], pair["b"])
    assert m is not None
    # The export keeps ten digits (``scripts/export_static.py``).
    assert pair["share"] == pytest.approx(m.share, rel=1e-9, abs=0)
    assert pair["reference"] == m.reference == "top-rate-39-6"
    assert round(m.share * 100, 1) == -10.4


def test_pairwise_overlaps_stand_in_for_the_joint_run():
    """Build adds pairs. Lane BL3 registered 5% of the total as the most that may miss.

    One set is a tax cut and three increases that come to about $1 billion a year together. A
    share of almost nothing measures nothing, so there the miss is held against what the four
    move. A package holds one of the two changes to the deduction for state and local taxes.
    """
    ids = sorted(pi.MICROSIM_MEASURABLE_IDS)
    one_of = {"salt-cap-repeal", "salt-deduction-eliminate"}
    reforms = {i: dict(pi.microsim_reform(i)) for i in ids}
    alone = {i: pi.joint_tax_change([reforms[i]]) for i in ids}
    overlap = {
        (a, b): pi.joint_tax_change([reforms[a], reforms[b]]) - alone[a] - alone[b]
        for a, b in combinations(ids, 2)
        if {a, b} != one_of
    }
    sets = [
        chosen
        for size in range(3, len(ids) + 1)
        for chosen in combinations(ids, size)
        if not one_of <= set(chosen)
    ]
    assert len(sets) == 9
    cancel = []
    for chosen in sets:
        joint = pi.joint_tax_change([reforms[i] for i in chosen])
        pairs = sum(alone[i] for i in chosen) + sum(
            overlap[pair] for pair in combinations(chosen, 2)
        )
        moved = sum(abs(alone[i]) for i in chosen)
        if abs(joint) < 0.02 * moved:
            cancel.append(chosen)
            assert pairs == pytest.approx(joint, abs=0.005 * moved), chosen
        else:
            assert pairs == pytest.approx(joint, rel=0.05), chosen
    assert cancel == [
        (
            "charitable-deduction-cap",
            "mortgage-deduction-eliminate",
            "salt-cap-repeal",
            "top-rate-39-6",
        )
    ]


#: Pair -> share. planning/lanes/REVIEW_household_file.md gave the range of the first two,
#: planning/lanes/REVIEW_foreign_income.md fixed the next four, and
#: planning/lanes/REVIEW_end_two_deductions.md gave the ranges of the rest, all in advance.
NEW_SHARES = {
    ("charitable-deduction-cap", "top-rate-39-6"): 0.053,
    ("charitable-deduction-cap", "salt-cap-repeal"): -0.0072,
    ("corporate-28pct", "fdii-repeal"): 0.244,
    ("corporate-15pct", "fdii-repeal"): -0.245,
    ("corporate-28pct", "gilti-reform"): 0.394,
    ("corporate-15pct", "gilti-reform"): -0.722,
    ("mortgage-deduction-eliminate", "salt-deduction-eliminate"): -0.4041,
    ("mortgage-deduction-eliminate", "salt-cap-repeal"): 0.4032,
    ("mortgage-deduction-eliminate", "salt-cap-40k-permanent"): 0.2570,
    ("mortgage-deduction-eliminate", "top-rate-39-6"): 0.0116,
    ("salt-deduction-eliminate", "top-rate-39-6"): 0.0069,
    ("charitable-deduction-cap", "mortgage-deduction-eliminate"): -0.0175,
    ("charitable-deduction-cap", "salt-deduction-eliminate"): -0.0150,
}


@pytest.mark.parametrize("pair", sorted(NEW_SHARES))
def test_the_overlaps_registered_in_advance(pair):
    m = pi.measured_interaction_share(*pair)
    assert m is not None and m.share == pytest.approx(NEW_SHARES[pair], abs=6e-4)


@pytest.mark.parametrize(
    ("reference", "create"),
    [
        ("gilti-reform", create_foreign_profits_full_rate),
        ("fdii-repeal", create_export_deduction_repeal),
    ],
)
def test_a_corporate_rate_overlap_is_the_proposal_scored_at_that_rate(reference, create):
    """Build applies one share to the ten-year score, so the share must hold in every year."""
    today, at_28 = create(), create(corporate_rate=0.28)
    share = pi.measured_interaction_share("corporate-28pct", reference).share
    for year in range(2026, 2036):
        effects = [
            policy.fiscal_year_effect(year)
            - policy.estimate_behavioral_offset(policy.fiscal_year_effect(year))
            for policy in (today, at_28)
        ]
        assert effects[1] / effects[0] - 1 == pytest.approx(share), year


def test_archived_foreign_income_proposals_have_no_measured_overlap():
    """Build never adds them up, so there is nothing for an overlap to correct."""
    for archived in ("international-package", "pillar-two-adoption"):
        for other in ("corporate-28pct", "corporate-15pct", "gilti-reform", "fdii-repeal"):
            assert pi.pair_kind(archived, other) is None, (archived, other)


def test_deductions_that_end_below_the_top_rate_do_not_overlap_it():
    for deduction in ("senior-deduction-permanent", "car-loan-interest-deduction-permanent"):
        assert pi.pair_kind(deduction, "top-rate-39-6") == pi.KIND_NO_OVERLAP
    # Tips and overtime reach joint filers above $400,000, so nothing is claimed.
    assert pi.pair_kind("overtime-deduction-permanent", "top-rate-39-6") is None


def test_the_gift_reform_leaves_every_other_run_alone():
    """It exists only for overlaps: no distribution table may pick it up."""
    from fiscal_model.distribution_effects import policy_to_microsim_reforms
    from fiscal_model.tax_expenditures import create_cap_charitable_deduction

    assert policy_to_microsim_reforms(create_cap_charitable_deduction()) == {}
    assert pi.joint_tax_change([{"charitable_value_cap": 1.0}]) == pytest.approx(0.0, abs=1e-9)


def test_export_function_writes_what_is_shipped(shipped):
    import export_static

    payload = export_static.package_joint_payload()
    assert payload["channels"] == shipped["channels"]
    assert payload["channel_labels"] == shipped["channel_labels"]
    assert [(p["a"], p["b"], p["kind"]) for p in payload["pairs"]] == [
        (p["a"], p["b"], p["kind"]) for p in shipped["pairs"]
    ]
