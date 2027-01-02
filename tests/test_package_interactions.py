"""Package-interaction classification: pure, cheap, and never touches a total.

The Build page quotes published list prices and sums them. These tests pin the
*disclosure* that replaced the blanket "interactions are not modeled" sentence:
which pairs a package holds, how each is classed, and that nothing here can
move ``sum(catalog[bid].score ...)``. The CPS-microsim measurements are in
``test_package_interactions_measured.py``.
"""

from __future__ import annotations

import itertools
import random

import pytest

from fiscal_model import package_interactions as pi
from fiscal_model.package_interactions import (
    INTERACTION_CHANNELS,
    MICROSIM_MEASURABLE_IDS,
    STATUSES,
    classify_package,
)


@pytest.fixture(scope="module")
def catalog():
    from fiscal_model.app_data import CBO_SCORE_MAP
    from fiscal_model.ui.tabs.deficit_target import build_catalog

    return build_catalog(CBO_SCORE_MAP)


# ---------------------------------------------------------------------------
# Coverage (grep style): a new Build option cannot arrive with no channel
# ---------------------------------------------------------------------------


def test_every_catalog_build_id_has_a_channel_entry(catalog):
    missing = sorted(set(catalog) - set(INTERACTION_CHANNELS))
    assert not missing, f"Build options with no interaction channel: {missing}"


def test_no_channel_entry_names_an_unknown_id(catalog):
    from fiscal_model.app_data import PRESETS_BY_ID

    known = set(catalog) | set(PRESETS_BY_ID)
    assert not sorted(set(INTERACTION_CHANNELS) - known)


def test_every_entry_names_at_least_one_channel():
    assert all(channels for channels in INTERACTION_CHANNELS.values())


def test_the_private_insulin_cap_works_through_employer_premiums(catalog):
    """It loses tax when premiums rise, and it changes no price Medicare pays."""
    with_premiums = classify_package(
        ["insulin-cap-universal", "cap-employer-health-exclusion"], catalog
    )
    assert [f.shared_channels for f in with_premiums.findings] == [("employer_health",)]
    with_prices = classify_package(
        ["insulin-cap-universal", "drug-negotiation-expand"], catalog
    )
    assert not any(f.shared_channels for f in with_prices.findings)


def test_microsim_measurable_ids_match_what_the_repository_can_express(catalog):
    """The static set is pinned to the laws of the "Who pays" tables, plus
    the reforms this module builds only to measure overlaps."""
    assert set(catalog) <= set(INTERACTION_CHANNELS)
    expressible = {bid for bid in INTERACTION_CHANNELS if pi.microsim_reforms(bid)}
    assert expressible == set(MICROSIM_MEASURABLE_IDS)


@pytest.mark.parametrize(
    ("build_id", "first"), [("top-rate-39-6", 2026), ("salt-cap-40k-permanent", 2030)]
)
def test_a_members_reform_is_the_law_of_its_who_pays_table_year_by_year(
    build_id, first, february_2026
):
    from fiscal_model.app_data import PRESET_POLICIES
    from fiscal_model.composer.composer import _build_preset_policy
    from fiscal_model.distribution_laws import policy_to_microsim_law
    from fiscal_model.preset_ids import preset_id_for_token

    label = next(k for k in PRESET_POLICIES if preset_id_for_token(k) == build_id)
    policy, _ = _build_preset_policy(label, PRESET_POLICIES[label], start_year=2026)
    reforms = pi.microsim_reforms(build_id)
    assert list(reforms) == list(range(first, 2036))
    for year, reform in reforms.items():
        law = policy_to_microsim_law(policy, year)
        assert (law.baseline, dict(law.reform)) == ({}, reform)
    # A typed threshold and the cap both rise with the years.
    assert reforms[first] != reforms[2035]


# ---------------------------------------------------------------------------
# Order invariance and determinism
# ---------------------------------------------------------------------------

SAMPLE = [
    "tcja-full-extension",
    "amt-repeal-individual",
    "salt-cap-repeal",
    "top-rate-39-6",
    "corporate-28pct",
]


def test_report_is_order_invariant(catalog):
    reference = classify_package(SAMPLE, catalog)
    rng = random.Random(7)
    for _ in range(25):
        shuffled = SAMPLE[:]
        rng.shuffle(shuffled)
        assert classify_package(shuffled, catalog) == reference


def test_every_permutation_of_a_small_package_agrees(catalog):
    ids = ["top-rate-39-6", "salt-cap-repeal", "eitc-childless-expansion"]
    reports = [classify_package(p, catalog) for p in itertools.permutations(ids)]
    assert all(r == reports[0] for r in reports)


def test_duplicates_do_not_change_the_report(catalog):
    assert classify_package(SAMPLE + SAMPLE, catalog) == classify_package(SAMPLE, catalog)


def test_findings_are_sorted_and_pair_ids_are_canonical(catalog):
    report = classify_package(SAMPLE, catalog)
    assert all(f.a < f.b for f in report.findings)
    keys = [(f.a, f.b, f.kind) for f in report.findings]
    assert keys == sorted(keys)


def test_status_is_always_a_declared_status(catalog):
    for selection in ([], ["ss-donut-250k"], SAMPLE, ["ss-donut-250k", "corporate-28pct"]):
        assert classify_package(selection, catalog).status in STATUSES


def test_an_unmapped_id_degrades_to_unmodelled_rather_than_raising():
    report = classify_package(["top-rate-39-6", "no-such-policy"])
    assert report.status == pi.STATUS_ADDITIVE_ONLY_UNMODELLED


# ---------------------------------------------------------------------------
# Statuses
# ---------------------------------------------------------------------------


def test_zero_and_one_policy_are_single(catalog):
    assert classify_package([], catalog).status == "single"
    assert classify_package(["ss-donut-250k"], catalog).status == "single"


def test_corporate_and_tariff_pairs_are_additive_only(catalog):
    for pair in (
        ["corporate-28pct", "tariff-universal-10pct"],
        ["tariff-china-60pct", "tariff-auto-25pct"],
        ["corporate-28pct", "pillar-two-adoption"],
        ["fdii-repeal", "gilti-reform"],
        ["ss-donut-250k", "corporate-28pct"],
    ):
        report = classify_package(pair, catalog)
        assert report.status == "additive_only_unmodelled", pair
        assert not any(f.measurable for f in report.findings)
        assert pi.measured_interaction_share(*pair) is None


def test_shared_corporate_base_is_named_as_an_overlap_not_modeled(catalog):
    report = classify_package(["corporate-28pct", "pillar-two-adoption"], catalog)
    (finding,) = report.findings
    assert "corporate" in finding.shared_channels
    assert "not modeled" in report.label
    assert report.pair_name(finding) in report.label


def test_rate_and_salt_repeal_are_classed_interacting_and_measurable(catalog):
    report = classify_package(["top-rate-39-6", "salt-cap-repeal"], catalog)
    assert report.status == "interacting_unmeasured"
    (finding,) = report.findings
    assert finding.kind == "interacting" and finding.measurable


def _with_two_credits_on_the_household_file(monkeypatch) -> list[str]:
    """Two credits, which the calculator works out without looking at the other.

    No Build pair is of this kind today: both 2021 credits are worked out family
    by family now. Packages saved before then still carry it, and a new option
    could bring it back.
    """
    pair = ["ctc-extension", "eitc-childless-expansion"]
    monkeypatch.setattr(pi, "MICROSIM_MEASURABLE_IDS", MICROSIM_MEASURABLE_IDS | set(pair))
    return pair


def test_structurally_additive_pairs_are_labelled_as_a_property_of_the_code(catalog, monkeypatch):
    pair = _with_two_credits_on_the_household_file(monkeypatch)
    report = classify_package(pair, catalog)
    assert report.status == "structurally_additive"
    # Never "measured zero": one credit's schedule cannot see the other's, so a
    # zero from the two is not evidence about the provisions.
    assert "by construction" in report.label
    assert "not a measurement" in report.label
    assert "measured" not in report.label.replace("not a measurement", "")


@pytest.mark.parametrize(
    ("one", "other"),
    [
        (pi.ORDINARY_RATE, pi.AMT_EXEMPTION),
        (pi.ORDINARY_RATE, pi.REFUNDABLE_CREDIT),
        (pi.ORDINARY_RATE, pi.ORDINARY_RATE),
        (pi.SALT_ITEMIZATION, pi.AMT_EXEMPTION),
    ],
)
def test_what_comes_after_the_rates_interacts_with_them_by_channel_rule(one, other):
    """The credits and the minimum tax are worked out on the tax that the rates give."""
    assert pi._pair_key(frozenset({one}), frozenset({other})) == pi.KIND_INTERACTING


@pytest.mark.parametrize(
    "other",
    ["top-rate-39-6", "salt-cap-repeal", "charitable-deduction-cap", "ctc-expansion-2021"],
)
def test_the_childless_credit_does_not_overlap_these(catalog, other):
    """The measurement behind it is in ``test_package_interactions_measured.py``."""
    report = classify_package([other, "eitc-childless-expansion"], catalog)
    assert report.status == "no_overlap"
    (finding,) = report.findings
    assert not finding.measurable


@pytest.mark.parametrize(
    ("other", "status"),
    [
        # Taken off after adjusted gross income, which is what the surtax is on.
        ("salt-cap-repeal", "no_overlap"),
        ("mortgage-deduction-eliminate", "no_overlap"),
        ("ctc-expansion-2021", "no_overlap"),
    ],
)
def test_a_surtax_on_adjusted_gross_income_does_not_overlap_deductions(catalog, other, status):
    assert classify_package(["millionaires-surtax-act", other], catalog).status == status


@pytest.mark.parametrize("other", ["top-rate-39-6", "step-up-basis-eliminate"])
def test_a_surtax_overlaps_what_else_is_taken_from_the_same_people(catalog, other):
    assert classify_package(["millionaires-surtax-act", other], catalog).status != "no_overlap"


# ---------------------------------------------------------------------------
# Inconsistent list prices (the TCJA + AMT-repeal case)
# ---------------------------------------------------------------------------


def test_inconsistent_list_price_flag_fires_for_tcja_plus_amt_repeal(catalog):
    from fiscal_model.ui.tabs.deficit_target import resolve_selection

    # The checklist accepts this package: tcja-full-extension subsumes
    # amt-extend-tcja-relief but not its sibling amt-repeal-individual.
    kept, dropped = resolve_selection(["tcja-full-extension", "amt-repeal-individual"], catalog)
    assert kept == ["tcja-full-extension", "amt-repeal-individual"] and not dropped

    report = classify_package(kept, catalog)
    (flag,) = report.inconsistent
    assert (flag.a, flag.b) == ("amt-repeal-individual", "tcja-full-extension")
    assert "describes no single law" in flag.reason
    assert "+1,357B" in flag.reason and "+271B" in flag.reason
    assert report.status == "additive_only_unmodelled"
    assert "not mutually consistent" in report.label


def test_inconsistent_flag_is_derived_from_the_catalog_not_a_list(catalog):
    # Same rule, different component: TCJA's estate extension vs a sibling.
    report = classify_package(["tcja-full-extension", "estate-exemption-3-5m"], catalog)
    assert len(report.inconsistent) == 1
    # ...and no flag where the sibling is not in the bundle's component's group.
    assert not classify_package(["tcja-full-extension", "corporate-28pct"], catalog).inconsistent


def test_the_flag_also_works_without_a_catalog():
    report = classify_package(["tcja-full-extension", "amt-repeal-individual"])
    assert len(report.inconsistent) == 1


# ---------------------------------------------------------------------------
# HARD CONSTRAINT: the disclosure never edits a total
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "selection",
    [
        ["top-rate-39-6", "salt-cap-repeal"],
        ["ss-donut-250k", "corporate-28pct"],
        ["tcja-full-extension", "amt-repeal-individual", "salt-cap-repeal"],
        SAMPLE,
    ],
)
def test_package_total_is_still_the_plain_sum_of_list_prices(catalog, selection):
    from fiscal_model.app_data import CBO_SCORE_MAP
    from fiscal_model.ui.tabs.deficit_target import package_interaction_report

    scores_before = {bid: opt.score for bid, opt in catalog.items()}
    from_the_map = {
        bid: float(CBO_SCORE_MAP[opt.label]["official_score"]) for bid, opt in catalog.items()
    }
    total_before = sum(catalog[bid].score for bid in selection)

    package_interaction_report(selection, catalog)  # may run the microsim

    assert {bid: opt.score for bid, opt in catalog.items()} == scores_before
    assert sum(catalog[bid].score for bid in selection) == total_before
    assert total_before == sum(from_the_map[bid] for bid in selection)


def test_the_module_never_imports_the_scorer():
    import ast
    import inspect

    tree = ast.parse(inspect.getsource(pi))
    imported = {
        n.module or ""
        for n in ast.walk(tree)
        if isinstance(n, ast.ImportFrom)
    }
    assert not any("scoring" in m or "scorer" in m for m in imported), imported


# ---------------------------------------------------------------------------
# Wording
# ---------------------------------------------------------------------------


def test_the_blanket_sentence_is_gone_from_every_surface():
    from pathlib import Path

    source = Path("fiscal_model/ui/tabs/deficit_target.py").read_text(encoding="utf-8")
    assert "interactions between policies are not" not in source
    assert "list prices, no interaction" not in source
    assert "interaction effects are not modeled" not in source


def test_every_status_has_a_label_and_short_label(catalog, monkeypatch):
    cases = {
        "single": [],
        "no_overlap": ["salt-cap-repeal", "eitc-childless-expansion"],
        "structurally_additive": _with_two_credits_on_the_household_file(monkeypatch),
        "interacting_unmeasured": ["top-rate-39-6", "salt-cap-repeal"],
        "additive_only_unmodelled": ["ss-donut-250k", "corporate-28pct"],
    }
    for status, selection in cases.items():
        report = classify_package(selection, catalog)
        assert report.status == status
        assert report.label.startswith("list prices") and report.short_label
