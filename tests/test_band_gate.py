"""Registered tests for the NICHE-C class error band gate.

See ``planning/lanes/NICHE_C_band_gate.md``: a class error band may be shown
only when the policy classifies into a pre-registered class, passes the tested
rate-change direction and size check, and that class has at least
``MIN_DISTINCT_DESIGNS`` (3) distinct reform designs of the same fiscal sign.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

import api as api_module
from fiscal_model.carbon_tax import create_carbon_tax_25
from fiscal_model.corporate import CorporateTaxPolicy
from fiscal_model.employer_health_limit import create_employer_health_limit
from fiscal_model.policies import (
    CapitalGainsPolicy,
    PolicyType,
    SpendingPolicy,
    TaxPolicy,
    create_gains_at_death_tax,
)
from fiscal_model.preset_ids import resolve_preset
from fiscal_model.validation import credibility as cred_mod
from fiscal_model.validation.credibility import (
    MIN_DISTINCT_DESIGNS,
    BandDecision,
    band_decision,
    band_for_policy,
    credibility_to_dict,
    get_credibility_for_result,
    reset_confidence_cache,
    tier1_class_bands,
)

ROOT = Path(__file__).resolve().parents[1]
SITE_PRESETS_DIR = ROOT / "site_data" / "presets"

# Registered prediction from planning/lanes/NICHE_C_band_gate.md sections 2 and 3.1.
# A change to the scorecard that moves this table needs a new lane. The surtaxes got
# their third design, the 2021 surcharge, in planning/lanes/REVIEW_congress_surtax.md,
# and the tax breaks their second and third in planning/lanes/REVIEW_option_40_checks.md.
EXPECTED_CLASSES: dict[str, tuple[int, int, int, bool, bool]] = {
    # slug: (rows, designs_deficit_reducing, designs_deficit_increasing, band_reducing, band_increasing)
    "ordinary_rate_change": (11, 4, 0, True, False),
    "capital_gains": (7, 4, 0, True, False),
    "discretionary_spending": (5, 5, 0, True, False),
    "agi_inclusive_surtax": (5, 3, 0, True, False),
    "payroll": (8, 2, 0, False, False),
    "corporate": (4, 1, 0, False, False),
    "tax_expenditure": (4, 3, 0, True, False),
    "enacted_law_spending": (3, 1, 2, False, False),
    # Rows of one option in four of CBO's volumes, in planning/lanes/REVIEW_carbon_tax.md and
    # REVIEW_carbon_tax_older_volumes.md. A tax that rises faster is the same design, so there
    # is no band.
    "carbon_tax": (7, 1, 0, False, False),
}

# Registered prediction from planning/lanes/NICHE_C_band_gate.md section 3.2.
# Sign check runs before design count, so the two SALT presets read untested_sign.
EXPECTED_ELEVEN_PRESETS: dict[str, tuple[bool, str | None]] = {
    "top-rate-39-6": (True, None),
    "medicare-surcharge-2pp": (True, None),
    "niit-expand": (False, "too_few_designs"),
    "ss-cap-90pct": (False, "too_few_designs"),
    "ss-cap-eliminate": (False, "too_few_designs"),
    "ss-donut-250k": (False, "too_few_designs"),
    "cap-employer-health-exclusion": (False, "too_few_designs"),
    "charitable-deduction-cap": (True, None),
    "salt-cap-40k-permanent": (False, "untested_sign"),
    "salt-cap-repeal": (False, "untested_sign"),
    "step-up-basis-eliminate": (False, "too_few_designs"),
}


@pytest.fixture(autouse=True)
def _clear_cache():
    reset_confidence_cache()
    yield
    reset_confidence_cache()


def _probe_policy(slug: str) -> Any:
    """One live policy object within tested range for each routable class."""
    if slug == "ordinary_rate_change":
        return TaxPolicy(
            name="probe",
            description="probe",
            policy_type=PolicyType.INCOME_TAX,
            rate_change=0.01,
            affected_income_threshold=0.0,
            ordinary_income_base=True,
        )
    if slug == "agi_inclusive_surtax":
        return TaxPolicy(
            name="probe",
            description="probe",
            policy_type=PolicyType.INCOME_TAX,
            rate_change=0.01,
            affected_income_threshold=400_000.0,
            ordinary_income_base=False,
        )
    if slug == "capital_gains":
        return CapitalGainsPolicy(
            name="probe",
            description="probe",
            policy_type=PolicyType.CAPITAL_GAINS_TAX,
            rate_change=0.02,
            affected_income_threshold=1_000_000.0,
            baseline_capital_gains_rate=0.0,
            baseline_realizations_billions=0.0,
        )
    if slug == "corporate":
        return CorporateTaxPolicy(
            name="probe",
            description="probe",
            policy_type=PolicyType.CORPORATE_TAX,
            rate_change=0.01,
        )
    if slug == "discretionary_spending":
        return SpendingPolicy(
            name="probe",
            description="probe",
            policy_type=PolicyType.DISCRETIONARY_NONDEFENSE,
            category="nondefense",
            annual_spending_change_billions=-10.0,
        )
    if slug == "payroll":
        label = resolve_preset("ss-cap-90pct")
        assert label is not None
        policy, _ = api_module._build_preset_policy(label)
        return policy
    if slug == "tax_expenditure":
        # A limit on itemized deductions. The employer health page is worked out
        # by another method than this class's rows, so it is turned away earlier.
        label = resolve_preset("charitable-deduction-cap")
        assert label is not None
        policy, _ = api_module._build_preset_policy(label)
        return policy
    if slug == "carbon_tax":
        return create_carbon_tax_25()
    raise ValueError(f"no live policy routes to {slug!r}")


def _exported_total(preset_id: str) -> float:
    data = json.loads((SITE_PRESETS_DIR / f"{preset_id}.json").read_text(encoding="utf-8"))
    return float(data["conventional"]["ten_year_deficit_impact"])


def test_eight_classes_match_registered_design_counts_and_eligibility(monkeypatch):
    """Sections 2 and 3.1 of planning/lanes/NICHE_C_band_gate.md."""
    bands = tier1_class_bands()
    assert set(bands) == set(EXPECTED_CLASSES)

    for slug, (
        expected_rows,
        expected_reducing,
        expected_increasing,
        expected_band_reducing,
        expected_band_increasing,
    ) in EXPECTED_CLASSES.items():
        band = bands[slug]
        assert band.n == expected_rows, slug
        assert band.designs_deficit_reducing == expected_reducing, slug
        assert band.designs_deficit_increasing == expected_increasing, slug

        if slug == "enacted_law_spending":
            # No live policy object routes to enacted_law_spending; probe the gate directly.
            with monkeypatch.context() as mp:
                mp.setattr(
                    cred_mod,
                    "classify_policy_object",
                    lambda _policy: "enacted_law_spending",
                )
                dummy = object()
                reducing_decision = band_decision(dummy, -100.0)
                increasing_decision = band_decision(dummy, 100.0)
        else:
            probe = _probe_policy(slug)
            reducing_decision = band_decision(probe, -100.0)
            increasing_decision = band_decision(probe, 100.0)

        assert (reducing_decision.band is not None) is expected_band_reducing, slug
        assert (increasing_decision.band is not None) is expected_band_increasing, slug

        if not expected_band_reducing:
            assert reducing_decision.reason_code == "too_few_designs", slug
            assert reducing_decision.policy_class == slug
            assert reducing_decision.class_rows == expected_rows
            assert reducing_decision.class_designs == expected_reducing

        if not expected_band_increasing:
            expected_inc_code = (
                "untested_sign" if expected_increasing == 0 else "too_few_designs"
            )
            assert increasing_decision.reason_code == expected_inc_code, slug
            assert increasing_decision.policy_class == slug
            assert increasing_decision.class_rows == expected_rows
            assert increasing_decision.class_designs == expected_increasing


def test_eleven_presets_match_registered_band_gate_predictions():
    """Section 3.2 of planning/lanes/NICHE_C_band_gate.md."""
    for preset_id, (expected_eligible, expected_code) in EXPECTED_ELEVEN_PRESETS.items():
        label = resolve_preset(preset_id)
        assert label is not None, preset_id
        policy, _ = api_module._build_preset_policy(label)
        total = _exported_total(preset_id)

        cred = get_credibility_for_result(
            point_estimate=total, policy_name=label, policy=policy
        )
        assert cred is not None, preset_id
        assert cred.band_eligible is expected_eligible, preset_id
        assert cred.no_band_reason_code == expected_code, preset_id

        if expected_eligible:
            assert cred.uncertainty_low is not None
            assert cred.uncertainty_high is not None
            assert cred.outer_low is not None
            assert cred.outer_high is not None
            assert cred.withheld_class is None
            assert cred.withheld_class_rows == 0
            assert cred.withheld_class_designs == 0
        else:
            assert cred.uncertainty_low is None, preset_id
            assert cred.uncertainty_high is None, preset_id
            assert cred.outer_low is None, preset_id
            assert cred.outer_high is None, preset_id
            assert cred.policy_class is None, preset_id
            assert cred.class_label is None, preset_id
            assert cred.n_tier1_rows == 0, preset_id
            assert cred.withheld_class is not None, preset_id
            assert cred.withheld_class_label is not None, preset_id
            assert cred.withheld_class_rows > 0, preset_id
            assert cred.no_band_reason, preset_id


def test_seven_exported_presets_carry_a_band_and_ineligible_presets_have_null_ranges():
    """One change of rates, three surtaxes and three changes to deductions pass the gate."""
    presets = api_module.list_presets().presets
    assert len(presets) >= 53  # 53 when the lane was registered

    eligible_ids: list[str] = []
    for info in presets:
        policy, _ = api_module._build_preset_policy(info.name)
        total = _exported_total(info.id)
        cred = get_credibility_for_result(
            point_estimate=total, policy_name=info.name, policy=policy
        )
        assert cred is not None, info.id
        if cred.band_eligible:
            eligible_ids.append(info.id)
            assert cred.no_band_reason_code is None
        else:
            assert cred.no_band_reason_code in {
                "no_class_rows",
                "untested_sign",
                "step_size_out_of_range",
                "too_few_designs",
            }, (info.id, cred.no_band_reason_code)
            assert cred.uncertainty_low is None, info.id
            assert cred.uncertainty_high is None, info.id
            assert cred.outer_low is None, info.id
            assert cred.outer_high is None, info.id
            assert cred.policy_class is None, info.id
            assert cred.class_label is None, info.id
            assert cred.n_tier1_rows == 0, info.id

    assert sorted(eligible_ids) == [
        "charitable-deduction-cap",
        "medicare-surcharge-2pp",
        "millionaire-surtax-5pp",
        "mortgage-deduction-eliminate",
        "salt-deduction-eliminate",
        "top-rate-39-6",
        "ultra-millionaire-surtax-3pp",
    ]


def test_a_design_that_changes_no_rate_needs_three_like_it():
    """planning/lanes/REVIEW_typed_in_pages.md section 2.5.

    Three of the four capital gains designs change the rate, and one taxes gains
    at death. A page for the second kind shows no range until three rows test it.
    """
    at_death = create_gains_at_death_tax()
    rate_change = _probe_policy("capital_gains")
    assert tier1_class_bands()["capital_gains"].designs_without_rate_change == 1
    assert band_decision(rate_change, -100.0).band is not None

    withheld = band_decision(at_death, -368.0)
    assert withheld.band is None
    assert withheld.reason_code == "too_few_designs"
    assert withheld.reason == (
        "the 7 option checks on capital gains changes include 1 design that, like this "
        "one, changes no tax rate, and I show a range only when there are at least 3"
    )
    assert (withheld.class_rows, withheld.class_designs) == (7, 1)

    both = create_gains_at_death_tax()
    both.rate_change = 0.02
    assert band_decision(both, -400.0).band is not None


def test_the_rule_reads_the_same_for_a_class_with_no_such_row():
    policy = _probe_policy("ordinary_rate_change")
    policy.rate_change = 0.0
    assert band_decision(policy, -100.0).reason.startswith(
        "the 11 option checks on income tax rate changes include no design that, like "
        "this one, changes no tax rate"
    )


def test_rows_by_an_older_method_are_named_and_give_no_range():
    """The two rows on the employer health exclusion are scored by another module."""
    decision = band_decision(create_employer_health_limit(), -524.9)
    assert decision.band is None
    assert decision.reason_code == "too_few_designs"
    assert decision.reason == (
        "the 2 option checks that limit tax-free health insurance use an older method "
        "than this score"
    )
    assert (decision.policy_class, decision.class_rows, decision.class_designs) == (
        "tax_expenditure",
        2,
        0,
    )


def test_no_eligible_class_mixes_fiscal_signs():
    """Guard from lane NICHE-C section 1.

    Band statistics remain row-weighted over the class only while every class
    passing MIN_DISTINCT_DESIGNS contains rows of one fiscal sign.
    """
    for slug, band in tier1_class_bands().items():
        mixed_reducing = (
            band.designs_deficit_reducing >= MIN_DISTINCT_DESIGNS
            and band.designs_deficit_increasing > 0
        )
        mixed_increasing = (
            band.designs_deficit_increasing >= MIN_DISTINCT_DESIGNS
            and band.designs_deficit_reducing > 0
        )
        assert not (mixed_reducing or mixed_increasing), (
            f"class {slug!r} has {band.designs_deficit_reducing} deficit-reducing "
            f"and {band.designs_deficit_increasing} deficit-increasing designs; "
            "the band statistics must be made sign-specific first."
        )


def test_credibility_to_dict_exports_the_new_gate_fields():
    eligible_policy = _probe_policy("ordinary_rate_change")
    eligible = get_credibility_for_result(point_estimate=-500.0, policy=eligible_policy)
    eligible_dict = credibility_to_dict(eligible)
    assert eligible_dict is not None
    assert eligible_dict["band_eligible"] is True
    assert eligible_dict["no_band_reason_code"] is None
    assert eligible_dict["withheld_class"] is None
    assert eligible_dict["withheld_class_label"] is None
    assert eligible_dict["withheld_class_rows"] == 0
    assert eligible_dict["withheld_class_designs"] == 0

    withheld_policy = _probe_policy("corporate")
    withheld = get_credibility_for_result(point_estimate=-140.0, policy=withheld_policy)
    withheld_dict = credibility_to_dict(withheld)
    assert withheld_dict is not None
    assert withheld_dict["band_eligible"] is False
    assert withheld_dict["no_band_reason_code"] == "too_few_designs"
    assert withheld_dict["withheld_class"] == "corporate"
    assert withheld_dict["withheld_class_label"] == "corporate"
    assert withheld_dict["withheld_class_rows"] == 4
    assert withheld_dict["withheld_class_designs"] == 1
    assert withheld_dict["uncertainty_low"] is None
    assert withheld_dict["uncertainty_high"] is None
    assert withheld_dict["outer_low"] is None
    assert withheld_dict["outer_high"] is None


def test_zero_or_missing_point_estimate_uses_larger_design_count_and_tailor_shapes_match():
    """Zero/missing point estimate skips the fiscal-sign test and uses max design count."""
    ordinary = TaxPolicy(
        name="ordinary +2pp",
        description="probe",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.02,
        affected_income_threshold=400_000.0,
        ordinary_income_base=True,
    )
    assert isinstance(band_decision(ordinary, None), BandDecision)
    assert band_decision(ordinary, None).band is not None
    assert band_decision(ordinary, 0.0).band is not None
    assert band_decision(ordinary, -200.0).band is not None
    assert band_for_policy(ordinary) is not None

    cap_gains = _probe_policy("capital_gains")
    assert band_decision(cap_gains, -100.0).band is not None

    assert band_decision(_probe_policy("agi_inclusive_surtax"), -300.0).band is not None

    payroll = _probe_policy("payroll")
    payroll_dec = band_decision(payroll, -300.0)
    assert payroll_dec.band is None
    assert payroll_dec.reason_code == "too_few_designs"
    assert f"at least {MIN_DISTINCT_DESIGNS}" in payroll_dec.reason
    assert band_for_policy(payroll) is None

    ten_points = TaxPolicy(
        name="surtax +10pp",
        description="probe",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.10,
        affected_income_threshold=1_000_000.0,
        ordinary_income_base=False,
    )
    ten_dec = band_decision(ten_points, -750.0)
    assert ten_dec.band is None
    assert ten_dec.reason_code == "step_size_out_of_range"

    ordinary_cut = TaxPolicy(
        name="ordinary -1pp",
        description="probe",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=-0.01,
        affected_income_threshold=0.0,
        ordinary_income_base=True,
    )
    cut_dec = band_decision(ordinary_cut, 1000.0)
    assert cut_dec.band is None
    assert cut_dec.reason_code == "untested_sign"

    ordinary_big = TaxPolicy(
        name="ordinary +5pp",
        description="probe",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.05,
        affected_income_threshold=400_000.0,
        ordinary_income_base=True,
    )
    big_dec = band_decision(ordinary_big, -500.0)
    assert big_dec.band is None
    assert big_dec.reason_code == "step_size_out_of_range"
