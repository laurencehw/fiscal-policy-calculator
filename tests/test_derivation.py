"""Tests for the preset derivation block (fiscal_model/derivation.py)."""

from __future__ import annotations

import json
from typing import Any

import pytest

import api
from fiscal_model.corporate import (
    CORPORATE_MODE_DERIVED,
    CORPORATE_MODE_REPORTED,
    CorporateTaxPolicy,
)
from fiscal_model.derivation import DERIVATION_SCHEMA, derivation_payload
from fiscal_model.parameter_registry import registry_payload
from fiscal_model.policies_core import (
    CapitalGainsPolicy,
    PolicyType,
    SpendingPolicy,
    TaxPolicy,
)
from fiscal_model.policies_factory import create_gains_at_death_tax
from fiscal_model.preset_ids import resolve_preset
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.trade import (
    create_all_imports_2_points,
    create_end_metals_tariffs,
    create_end_tariffs_since_2025,
    create_trump_universal_10,
)
from scripts import export_static


def _valid_registry_ids() -> set[str]:
    return {entry["id"] for entry in registry_payload()["parameters"]}


def _make_pair(
    rows: list[tuple[int, float, float, float, float | None, float | None, float | None]],
    *,
    include_dynamic: bool = True,
    existing: float = 0.0,
    money: str = "broad",
    work: str = "not_counted",
) -> tuple[dict[str, Any], dict[str, Any]]:
    """The export's two answers. ``existing`` is interest on existing debt in every year."""
    conv_years = []
    dyn_years = []
    for year, static_rev, behav, final_eff, rev_fb, debt_svc, dyn_eff in rows:
        conv_years.append(
            {
                "year": year,
                "revenue_effect": static_rev,
                "behavioral_offset": behav,
                "dynamic_feedback": 0.0,
                "final_effect": final_eff,
                "interest_on_existing_debt": None,
                "debt_service": None,
                "dynamic_effect": None,
            }
        )
        dyn_years.append(
            {
                "year": year,
                "revenue_effect": static_rev,
                "behavioral_offset": behav,
                "dynamic_feedback": 0.0 if rev_fb is None else rev_fb,
                "final_effect": final_eff,
                "interest_on_existing_debt": existing,
                "debt_service": debt_svc,
                "dynamic_effect": dyn_eff,
            }
        )

    conv = {
        "ten_year_deficit_impact": sum(r[3] for r in rows),
        "static_revenue_effect": sum(r[1] for r in rows),
        "behavioral_offset": sum(r[2] for r in rows),
        "year_by_year": conv_years,
    }
    if not include_dynamic:
        dyn = {
            **conv,
            "revenue_feedback": None,
            "interest_on_existing_debt": None,
            "debt_service": None,
            "dynamic_adjusted_impact": None,
            "dynamic_assumptions": None,
            "year_by_year": conv_years,
        }
        return conv, dyn

    dyn_total = (
        sum(r[6] for r in rows if r[6] is not None)
        if all(r[6] is not None for r in rows)
        else None
    )
    dyn = {
        **conv,
        "revenue_feedback": (
            sum(r[4] for r in rows if r[4] is not None)
            if all(r[4] is not None for r in rows)
            else None
        ),
        "interest_on_existing_debt": existing * len(rows),
        "debt_service": (
            sum(r[5] for r in rows if r[5] is not None)
            if all(r[5] is not None for r in rows)
            else None
        ),
        "dynamic_adjusted_impact": dyn_total,
        "dynamic_assumptions": {
            "whose_money": money,
            "share_spent": 0.42,
            "work_from": work,
            "hours_pct": 0.0,
        },
        "year_by_year": dyn_years,
    }
    return conv, dyn


def test_tax_policy_identities_and_eti_behavior_fill_cleanly():
    policy = TaxPolicy(
        name="Rate change",
        description="Hand-built rate change",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.026,
        affected_income_threshold=400_000,
        taxable_income_elasticity=0.25,
    )
    # The panel shows a response only when scoring the policy again gives the exported years,
    # so the rows are a real run. Feedback and interest are made up.
    result = FiscalPolicyScorer(start_year=2026).score_policy(policy)
    static, behavior_effect = result.static_revenue_effect, result.behavioral_offset
    share = float(behavior_effect.sum() / static.sum())

    rows = []
    for index, year in enumerate(result.years):
        static_rev, behav = float(static[index]), float(behavior_effect[index])
        conv_def = -(static_rev - behav)
        rev_fb = -2.0
        debt_svc = -1.5
        dyn_def = conv_def - rev_fb - 0.5 + debt_svc
        rows.append((int(year), static_rev, behav, conv_def, rev_fb, debt_svc, dyn_def))

    conv, dyn = _make_pair(rows, existing=-0.5, money="households", work="households")
    payload = derivation_payload(policy, conv, dyn)

    assert payload["schema"] == DERIVATION_SCHEMA
    assert payload["module"] == "individual_income"
    assert payload["checks"] == {"conventional_identity": True, "dynamic_identity": True}
    assert payload["totals"]["outlays"] is None
    total = float(static.sum())
    assert payload["totals"]["static_revenue"] == pytest.approx(total)
    assert payload["totals"]["behavioral_offset"] == pytest.approx(total * share)
    assert payload["totals"]["conventional_deficit"] == pytest.approx(-(total - total * share))
    assert payload["totals"]["revenue_feedback"] == pytest.approx(-20.0)
    assert payload["totals"]["interest_on_existing_debt"] == pytest.approx(-5.0)
    assert payload["totals"]["debt_service"] == pytest.approx(-15.0)
    assert payload["totals"]["dynamic_deficit"] == pytest.approx(
        payload["totals"]["conventional_deficit"] - (-20.0) + (-5.0) + (-15.0)
    )

    behavior = payload["behavior"]
    assert behavior is not None
    assert behavior["kind"] == "eti_rate_change"
    assert behavior["elasticity"] == pytest.approx(0.25)
    assert behavior["elasticity_param"] == "eti"
    assert behavior["weight"] == pytest.approx(share / 0.25)
    assert behavior["weight_param"] == "eti_weight"
    assert behavior["share"] == pytest.approx(share)

    assert set(payload["parameters"]) <= _valid_registry_ids()
    assert "eti" in payload["parameters"]
    # Where the households are asked, the shares they spend and the responses of their work.
    assert {"spent_lowest_third", "spent_top_third", "work_tenth_1", "work_tenth_10"} <= set(
        payload["parameters"]
    )
    assert "spent_broad" not in payload["parameters"]
    assert "capital_share" not in payload["parameters"]


def test_non_rate_income_tax_policy_cites_legacy_weight_param():
    policy = TaxPolicy(
        name="Non-rate income tax change",
        description="Credit via plain TaxPolicy",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.0,
        credit_amount=500.0,
        affected_taxpayers_millions=10.0,
        taxable_income_elasticity=0.25,
    )
    static_rev = -5.0
    behav = static_rev * 0.25 * 0.5
    conv_def = -(static_rev - behav)
    conv, dyn = _make_pair([(2026, static_rev, behav, conv_def, None, None, None)], include_dynamic=False)

    payload = derivation_payload(policy, conv, dyn)
    assert payload["checks"]["conventional_identity"] is True
    assert payload["checks"]["dynamic_identity"] is False
    assert payload["behavior"] is not None
    assert payload["behavior"]["weight"] == pytest.approx(0.5)
    assert payload["behavior"]["weight_param"] == "eti_weight_other"
    assert payload["parameters"] == ["eti", "eti_weight_other"]


def test_failed_identities_and_withheld_behavior():
    policy = TaxPolicy(
        name="Mismatch",
        description="Offset and identities intentionally perturbed",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.02,
        affected_income_threshold=400_000,
        taxable_income_elasticity=0.25,
    )
    # Behavioral offset does not equal static * elasticity * weight, and final_effect is off.
    conv, dyn = _make_pair([(2026, 100.0, 5.0, -90.0, -2.0, -1.0, -89.0)])
    payload = derivation_payload(policy, conv, dyn)
    assert payload["checks"]["conventional_identity"] is False
    assert payload["checks"]["dynamic_identity"] is True
    assert payload["behavior"] is None

    # Now fix conventional but break dynamic_effect.
    conv2, dyn2 = _make_pair([(2026, 100.0, 5.0, -95.0, -2.0, -1.0, -105.0)])
    payload2 = derivation_payload(policy, conv2, dyn2)
    assert payload2["checks"]["conventional_identity"] is True
    assert payload2["checks"]["dynamic_identity"] is False
    assert payload2["behavior"] is None


def test_spending_policy_extracts_outlays_or_withholds_when_inseparable():
    spending = SpendingPolicy(
        name="Infrastructure",
        description="Spending policy",
        policy_type=PolicyType.DISCRETIONARY_NONDEFENSE,
        annual_spending_change_billions=12.5,
        category="nondefense",
    )
    conv, dyn = _make_pair(
        [
            (2026, 0.0, 0.0, 12.5, 2.0, 0.5, 11.0),
            (2027, 0.0, 0.0, 12.5, 1.5, 1.0, 12.0),
        ],
        money="purchases",
    )
    payload = derivation_payload(spending, conv, dyn)
    assert payload["module"] == "other"
    assert payload["behavior"] is None
    assert payload["checks"] == {"conventional_identity": True, "dynamic_identity": True}
    assert payload["totals"]["outlays"] == pytest.approx(25.0)
    assert {"output_in_two_years", "spent_purchases"} <= set(payload["parameters"])
    assert not {"spent_broad", "output_from_hours"} & set(payload["parameters"])
    assert set(payload["parameters"]) <= _valid_registry_ids()

    # If revenue_effect is non-zero on a spending policy, outlays cannot be separated without guessing.
    mixed_conv, mixed_dyn = _make_pair([(2026, 4.0, 0.0, 12.5, 2.0, 0.5, 11.0)])
    mixed = derivation_payload(spending, mixed_conv, mixed_dyn)
    assert mixed["totals"]["outlays"] is None
    assert mixed["checks"]["conventional_identity"] is False


def test_module_and_parameter_routing_for_specialized_policies():
    valid_ids = _valid_registry_ids()

    corp_derived = CorporateTaxPolicy(
        name="Corp 28%",
        description="Derived corporate rate rise",
        policy_type=PolicyType.CORPORATE_TAX,
        rate_change=0.07,
        mode=CORPORATE_MODE_DERIVED,
    )
    figures = [(2026, 100.0, 22.4, -77.6, -15.0, -3.0, -65.6)]
    conv, dyn = _make_pair(figures)
    payload = derivation_payload(corp_derived, conv, dyn)
    assert payload["module"] == "corporate"
    assert payload["behavior"] is None
    assert "corporate_base_per_receipt_dollar" in payload["parameters"]
    assert "corporate_credit_factor" in payload["parameters"]
    assert "corp_profit_shifting_semi_elasticity" in payload["parameters"]
    assert "corp_estimated_payment_same_fy" in payload["parameters"]
    assert {"capital_share", "c_corp_capital_share"} <= set(payload["parameters"])
    assert not [name for name in payload["parameters"] if name.startswith("work_")]
    assert set(payload["parameters"]) <= valid_ids

    corp_reported = CorporateTaxPolicy(
        name="Corp reported",
        description="Reported corporate rate rise",
        policy_type=PolicyType.CORPORATE_TAX,
        rate_change=0.07,
        mode=CORPORATE_MODE_REPORTED,
    )
    rep = derivation_payload(corp_reported, conv, dyn)
    assert rep["module"] == "corporate"
    assert "corporate_base_per_receipt_dollar" not in rep["parameters"]
    assert set(rep["parameters"]) <= valid_ids

    cg = CapitalGainsPolicy(
        name="CG +5pp",
        description="Capital gains rate increase",
        policy_type=PolicyType.CAPITAL_GAINS_TAX,
        rate_change=0.05,
    )
    cg_payload = derivation_payload(cg, conv, dyn)
    assert cg_payload["module"] == "capital_gains"
    assert cg_payload["behavior"] is None
    assert {"cg_elasticity_persistent", "cg_elasticity_transitory", "cg_reference_rate"} <= set(
        cg_payload["parameters"]
    )
    assert set(cg_payload["parameters"]) <= valid_ids

    # A tax on gains at death by itself changes no rate, so no sale responds.
    death_payload = derivation_payload(create_gains_at_death_tax(), conv, dyn)
    assert death_payload["module"] == "capital_gains"
    assert not [name for name in death_payload["parameters"] if name.startswith("cg_")]

    # What a tariff in force does to trade has been building since 2025. A new one starts now.
    conv, dyn = _make_pair(figures, money="tariffs", work="tariffs")
    in_force, new = "tariff_response_2026", "tariff_response_first_year"
    for tariff, responses in (
        (create_trump_universal_10(), {new}),
        (create_end_tariffs_since_2025(), {in_force}),
        (create_all_imports_2_points(), {in_force, new}),
    ):
        payload = derivation_payload(tariff, conv, dyn)
        assert payload["module"] == "tariffs"
        assert payload["behavior"] is None
        assert {in_force, new} & set(payload["parameters"]) == responses
        assert "tariff_elasticity_between_countries" in payload["parameters"]
        assert payload["parameters"][-2:] == ["tariff_economy", "interest_on_added_debt"]
        assert set(payload["parameters"]) <= valid_ids


@pytest.mark.parametrize(
    ("policy", "conventional", "dynamic"),
    [
        (None, None, None),
        (object(), {}, {}),
        (object(), {"year_by_year": "not-a-list"}, None),
        (
            object(),
            {"year_by_year": [{"year": "bad", "revenue_effect": float("nan")}]},
            {"year_by_year": [123]},
        ),
        (
            object(),
            {
                "year_by_year": [
                    {
                        "year": 2026,
                        "revenue_effect": 10.0,
                        "behavioral_offset": 2.0,
                        "final_effect": -8.0,
                    },
                    {"year": 2027, "revenue_effect": None, "behavioral_offset": 0.0, "final_effect": 0.0},
                ]
            },
            None,
        ),
    ],
)
def test_malformed_inputs_never_raise_and_serialize_cleanly(
    policy: Any,
    conventional: Any,
    dynamic: Any,
):
    payload = derivation_payload(policy, conventional, dynamic)
    assert payload["schema"] == DERIVATION_SCHEMA
    assert payload["module"] == "other"
    assert payload["behavior"] is None
    assert payload["checks"]["conventional_identity"] is False
    assert payload["checks"]["dynamic_identity"] is False
    encoded = json.dumps(payload, allow_nan=False)
    assert json.loads(encoded) == payload


def _payload_for(preset_id: str) -> dict[str, Any]:
    policy, _use_real_data = api._build_preset_policy(resolve_preset(preset_id) or preset_id)
    conventional = export_static.score_preset_payload(preset_id, dynamic=False)
    dynamic = export_static.score_preset_payload(preset_id, dynamic=True)
    return derivation_payload(policy, conventional, dynamic)


@pytest.mark.parametrize(
    "preset_id", ["ev-credit-repeal", "ira-clean-energy-extend", "ira-clean-energy-repeal"]
)
def test_a_tax_credit_scored_with_one_figure_is_not_called_spending(preset_id):
    """The climate module gives one deficit figure, which the engine books beside spending."""
    payload = _payload_for(preset_id)
    assert payload["totals"]["outlays"] is None
    assert payload["totals"]["static_revenue"] == 0.0
    assert payload["totals"]["conventional_deficit"] != 0.0
    assert payload["checks"]["conventional_identity"] is False
    assert payload["checks"]["dynamic_identity"] is True
    assert "spent_benefits" in payload["parameters"]
    assert "spent_purchases" not in payload["parameters"]


@pytest.mark.parametrize("preset_id", ["clean-energy-credits-end", "clean-energy-credits-halve"])
def test_the_credits_that_are_left_are_companies_money(preset_id):
    payload = _payload_for(preset_id)
    assert payload["totals"]["outlays"] is None
    assert payload["totals"]["conventional_deficit"] < 0
    assert "spent_top_third" in payload["parameters"]
    assert "spent_benefits" not in payload["parameters"]


@pytest.mark.parametrize(
    ("preset_id", "listed"),
    [("eitc-childless-expansion", True), ("tcja-full-extension", True), ("tcja-rates-only", False)],
)
def test_a_page_with_a_credit_lists_the_share_without_a_number(preset_id, listed):
    """Both credits ask for a Social Security number. A change of the rates alone does not."""
    assert ("share_without_ssn" in _payload_for(preset_id)["parameters"]) is listed


@pytest.mark.parametrize("preset_id", ["irs-enforcement-double", "irs-enforcement-high-income"])
def test_money_for_the_irs_lists_two_shares(preset_id):
    """The IRS spends its own money in full, and high earners a part of the tax they pay."""
    payload = _payload_for(preset_id)
    assert payload["checks"]["conventional_identity"] is True
    assert {"spent_purchases", "spent_top_third"} <= set(payload["parameters"])


def test_the_drug_pages_state_tax_and_spending_apart():
    """A cap on what private insurance charges for insulin loses tax and spends nothing."""
    insulin = _payload_for("insulin-cap-universal")
    assert insulin["totals"]["outlays"] is None
    assert insulin["totals"]["static_revenue"] == pytest.approx(
        -insulin["totals"]["conventional_deficit"]
    )

    package = _payload_for("drug-reform-comprehensive")
    negotiation = _payload_for("drug-negotiation-expand")
    assert package["totals"]["outlays"] == pytest.approx(negotiation["totals"]["outlays"])
    assert package["totals"]["static_revenue"] == pytest.approx(
        insulin["totals"]["static_revenue"]
    )
    for payload in (insulin, package):
        assert payload["checks"]["conventional_identity"] is True
        assert payload["checks"]["dynamic_identity"] is True


@pytest.mark.parametrize("preset_id", ["tariffs-end-metals", "tariff-all-imports-2pt"])
def test_a_tariffs_response_comes_in_two_parts_that_add_up(preset_id):
    payload = _payload_for(preset_id)
    behavior = payload["behavior"]
    assert behavior["kind"] == "tariff"
    offset = payload["totals"]["behavioral_offset"]
    assert behavior["lost_to_response"] + behavior["lost_in_other_taxes"] == pytest.approx(
        offset, abs=0.005
    )
    # Both parts take something off what the tariff brings in.
    static = payload["totals"]["static_revenue"]
    assert behavior["lost_to_response"] * static > 0
    assert behavior["lost_in_other_taxes"] * static > 0


@pytest.mark.parametrize("preset_id", ["millionaires-surtax-act", "millionaire-surtax-5pp"])
def test_a_surtaxs_response_comes_in_three_parts_that_add_up(preset_id):
    payload = _payload_for(preset_id)
    behavior = payload["behavior"]
    assert behavior["kind"] == "surtax"
    offset = payload["totals"]["behavioral_offset"]
    lost = behavior["lost_on_gains"], behavior["lost_on_other_income"]
    early = behavior["from_early_sales"]
    assert sum(lost) - early == pytest.approx(offset, abs=0.005)
    # Two parts take something off what the surtax would bring in, and sales in the year
    # before it starts give back less than the gains lose.
    assert all(0 < part < payload["totals"]["static_revenue"] for part in lost)
    assert 0 < early < behavior["lost_on_gains"]
    assert {"eti", "cg_elasticity_persistent", "cg_reference_rate"} <= set(payload["parameters"])


def test_a_buyback_taxs_response_comes_in_three_parts_that_add_up():
    payload = _payload_for("stock-buyback-tax-4pct")
    behavior = payload["behavior"]
    assert payload["module"] == "buyback_tax"
    assert behavior["kind"] == "buybacks"
    fewer, other_taxes, dividends = (
        behavior["lost_to_fewer_buybacks"],
        behavior["lost_in_other_taxes"],
        behavior["from_dividends"],
    )
    assert fewer + other_taxes - dividends == pytest.approx(
        payload["totals"]["behavioral_offset"], abs=0.005
    )
    assert min(fewer, other_taxes, dividends) > 0
    assert {"buyback_fewer_per_point", "buyback_dividend_tax_gap"} <= set(payload["parameters"])


@pytest.mark.parametrize("preset_id", ["carbon-tax-50", "carbon-tax-25"])
def test_a_carbon_taxs_response_comes_in_two_parts_that_add_up(preset_id):
    payload = _payload_for(preset_id)
    behavior = payload["behavior"]
    assert payload["module"] == "carbon_tax"
    assert behavior["kind"] == "carbon"
    less_co2, other_taxes = behavior["lost_to_less_co2"], behavior["lost_in_other_taxes"]
    assert less_co2 + other_taxes == pytest.approx(
        payload["totals"]["behavioral_offset"], abs=0.005
    )
    assert min(less_co2, other_taxes) > 0
    assert {"carbon_same_fiscal_year", "carbon_response", "tariff_offset_2035"} <= set(
        payload["parameters"]
    )


def test_a_tariffs_response_that_does_not_add_up_is_left_out():
    policy = create_end_metals_tariffs()
    policy.start_year = 2026
    conv, dyn = _make_pair(
        [(2026, -100.0, -40.0, 60.0, None, None, None)], include_dynamic=False
    )
    assert derivation_payload(policy, conv, dyn)["behavior"] is None


def test_real_presets_derivation_identities_behavior_and_registry_ids():
    valid_ids = _valid_registry_ids()
    preset_ids = ("top-rate-39-6", "corporate-28pct", "drug-negotiation-expand")
    results: dict[str, dict[str, Any]] = {}

    for preset_id in preset_ids:
        payload = _payload_for(preset_id)
        results[preset_id] = payload

        assert payload["schema"] == DERIVATION_SCHEMA, preset_id
        assert payload["checks"]["conventional_identity"] is True, preset_id
        assert payload["checks"]["dynamic_identity"] is True, preset_id
        assert set(payload["parameters"]) <= valid_ids, preset_id
        json.dumps(payload, allow_nan=False)

    top_rate = results["top-rate-39-6"]
    assert top_rate["module"] == "individual_income"
    assert top_rate["behavior"] is not None
    assert top_rate["behavior"]["kind"] == "eti_rate_change"
    assert top_rate["behavior"]["elasticity_param"] in valid_ids
    assert top_rate["behavior"]["weight_param"] in valid_ids
    assert 0.0 < top_rate["behavior"]["share"] < 1.0
    assert top_rate["totals"]["outlays"] is None

    corporate = results["corporate-28pct"]
    assert corporate["module"] == "corporate"
    assert corporate["behavior"] is None
    assert "capital_share" in corporate["parameters"]
    assert "corporate_base_per_receipt_dollar" in corporate["parameters"]
    assert "spending_multiplier_y1" not in corporate["parameters"]

    spending = results["drug-negotiation-expand"]
    assert spending["module"] == "other"
    assert spending["behavior"] is None
    assert spending["totals"]["outlays"] is not None
    assert spending["totals"]["outlays"] == pytest.approx(
        spending["totals"]["conventional_deficit"], abs=0.005
    )
    assert spending["totals"]["static_revenue"] == pytest.approx(0.0)
