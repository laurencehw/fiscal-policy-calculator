"""Tests for the live parameter registry (fiscal_model/parameter_registry.py)."""

from __future__ import annotations

import dataclasses
import inspect
import json
import re

import pytest

from fiscal_model import (
    behavioral_weight,
    buyback_tax,
    constants,
    corporate,
    payroll,
    receipts_timing,
    tariff_model,
)
from fiscal_model.models.macro_adapter_frbus import FRBUSAdapterLite
from fiscal_model.models.olg import calibration
from fiscal_model.models.olg.parameters import OLGParameters
from fiscal_model.parameter_registry import (
    MODULE_ORDER,
    REGISTRY_SCHEMA,
    VALID_PROVENANCES,
    VALID_UNITS,
    registry_payload,
)
from fiscal_model.policies_core import CapitalGainsPolicy, TaxPolicy

EXPECTED_FIELDS = {
    "id",
    "name",
    "module",
    "value",
    "unit",
    "display",
    "provenance",
    "source",
    "notes",
    "source_file",
    "source_symbol",
    "in_methods_table",
}

EXPECTED_METHODS_TABLE_IDS = [
    "eti",
    "eti_below_top",
    "eti_weight",
    "cg_elasticity_persistent",
    "cg_elasticity_transitory",
    "cg_reference_rate",
    "corporate_base_per_receipt_dollar",
    "tariff_offset_2025",
    "tariff_offset_2035",
    "spending_multiplier_y1",
    "multiplier_decay",
    "tax_multiplier_y1",
    "demand_retention",
    "crowding_out",
    "revenue_per_dollar_output",
    "labor_share",
    "capital_share",
    "corp_depreciation",
    "corp_capital_output_ratio",
    "c_corp_capital_share",
]


def _field_default(cls: type, name: str) -> float:
    return float(next(f for f in dataclasses.fields(cls) if f.name == name).default)


def test_registry_schema_fields_and_provenance_rules():
    payload = registry_payload()
    assert payload["schema"] == REGISTRY_SCHEMA
    entries = payload["parameters"]
    assert len(entries) > 0

    ids = [entry["id"] for entry in entries]
    assert len(ids) == len(set(ids))
    for entry_id in ids:
        assert re.fullmatch(r"[a-z][a-z0-9_]*", entry_id), entry_id

    module_positions = [MODULE_ORDER.index(entry["module"]) for entry in entries]
    assert module_positions == sorted(module_positions)

    for entry in entries:
        assert set(entry) == EXPECTED_FIELDS, entry["id"]
        assert entry["unit"] in VALID_UNITS, entry["id"]
        assert entry["provenance"] in VALID_PROVENANCES, entry["id"]
        assert isinstance(entry["display"], str) and entry["display"].strip(), entry["id"]
        assert isinstance(entry["name"], str) and entry["name"].strip(), entry["id"]
        assert isinstance(entry["source_file"], str) and entry["source_file"].strip(), entry["id"]
        assert isinstance(entry["source_symbol"], str) and entry["source_symbol"].strip(), entry["id"]
        assert isinstance(entry["in_methods_table"], bool), entry["id"]

        if entry["unit"] == "formula":
            assert entry["value"] is None, entry["id"]
        else:
            assert isinstance(entry["value"], (int, float)), entry["id"]

        if entry["provenance"] in {"literature", "agency"}:
            assert isinstance(entry["source"], str) and entry["source"].strip(), entry["id"]
        elif entry["provenance"] == "assumption":
            assert entry["source"] == "", entry["id"]


def test_the_notes_say_when_the_response_to_a_tariff_is_complete():
    notes = {row["id"]: row["notes"] for row in registry_payload()["parameters"]}
    in_force = [tariff_model.response_size(year) for year in range(2026, 2037)]
    assert in_force == sorted(in_force)
    assert in_force[2034 - 2026] == pytest.approx(1)
    assert in_force[2033 - 2026] < 0.99
    assert "complete in 2034" in notes["tariff_response_2026"]
    new = [tariff_model.response_size(year, 2026) for year in range(2026, 2037)]
    assert new == sorted(new)
    assert new[9] == pytest.approx(1)
    assert new[8] < 0.99
    assert "complete in the tenth" in notes["tariff_response_first_year"]


def test_every_numeric_entry_equals_a_fresh_read_of_its_live_symbol():
    frbus_params = inspect.signature(FRBUSAdapterLite.__init__).parameters
    expected = {
        "eti": _field_default(TaxPolicy, "taxable_income_elasticity"),
        "eti_below_top": behavioral_weight.OTHER_ELASTICITY,
        "eti_weight_other": float(behavioral_weight.LEGACY_WEIGHT),
        "arrival_rates": receipts_timing.RATES.share,
        "arrival_itemized": receipts_timing.ITEMIZED_DEDUCTIONS.share,
        "arrival_child_credit": receipts_timing.CHILD_CREDIT.share,
        "arrival_refunded_credit": receipts_timing.REFUNDED_CREDIT.share,
        "arrival_paid_monthly": receipts_timing.PAID_MONTHLY.share,
        "arrival_minimum_tax": receipts_timing.MINIMUM_TAX.share,
        "arrival_gains": receipts_timing.GAINS.share,
        "arrival_gains_at_death": receipts_timing.GAINS_AT_DEATH.share,
        "arrival_wages": payroll.PAID_BY_SEPTEMBER,
        "cg_elasticity_persistent": _field_default(CapitalGainsPolicy, "persistent_elasticity"),
        "cg_elasticity_transitory": _field_default(CapitalGainsPolicy, "transitory_elasticity"),
        "cg_reference_rate": _field_default(CapitalGainsPolicy, "elasticity_reference_rate"),
        "corporate_base_per_receipt_dollar": float(corporate.BASE_PER_DOLLAR_OF_RECEIPTS),
        "corporate_credit_factor": float(corporate.marginal_credit_factor()),
        "corp_profit_shifting_semi_elasticity": float(corporate.PROFIT_SHIFTING_SEMI_ELASTICITY),
        "corp_estimated_payment_same_fy": float(corporate.ESTIMATED_PAYMENT_SAME_FY_SHARE),
        "buyback_fewer_per_point": buyback_tax.FEWER_BUYBACKS_PER_POINT,
        "buyback_more_dividends_per_point": buyback_tax.MORE_DIVIDENDS_PER_POINT,
        "buyback_dividends_per_dollar": buyback_tax.DIVIDENDS_PER_TAXED_DOLLAR,
        "buyback_dividend_tax_gap": buyback_tax.TAX_GAP_PER_DOLLAR,
        "tariff_same_fiscal_year": tariff_model.SAME_FISCAL_YEAR,
        "tariff_absorbed_abroad": tariff_model.ABSORBED_ABROAD,
        "tariff_elasticity_between_countries": tariff_model.mean_elasticity(),
        "tariff_between_goods": tariff_model.BETWEEN_GOODS,
        "tariff_between_imports_and_home": tariff_model.BETWEEN_IMPORTS_AND_HOME,
        "tariff_response_2026": tariff_model.response_size(2026),
        "tariff_response_first_year": tariff_model.response_size(2026, 2026),
        "tariff_offset_2025": tariff_model.offset_rate(2025),
        "tariff_offset_2035": tariff_model.offset_rate(2035),
        "spending_multiplier_y1": float(frbus_params["spending_multiplier"].default),
        "multiplier_decay": float(frbus_params["multiplier_decay"].default),
        "tax_multiplier_y1": float(frbus_params["tax_multiplier"].default),
        "demand_retention": float(frbus_params["monetary_offset"].default),
        "crowding_out": float(frbus_params["crowding_out"].default),
        "revenue_per_dollar_output": float(frbus_params["marginal_tax_rate"].default),
        "labor_share": float(constants.LABOR_SHARE),
        "capital_share": float(constants.CAPITAL_SHARE),
        "corp_depreciation": _field_default(OLGParameters, "delta"),
        "corp_capital_output_ratio": float(
            inspect.signature(calibration.calibrate_beta).parameters["target_ky_ratio"].default
        ),
    }

    numeric = {
        entry["id"]: entry["value"]
        for entry in registry_payload()["parameters"]
        if entry["value"] is not None
    }
    assert set(numeric) == set(expected)
    for entry_id, live_value in expected.items():
        assert numeric[entry_id] == live_value, entry_id


def test_values_are_read_at_call_time(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(constants, "CAPITAL_SHARE", 0.42)

    def _patched_init(
        self,
        spending_multiplier: float = 1.9,
        tax_multiplier: float = -0.7,
        multiplier_decay: float = 0.75,
        crowding_out: float = 0.15,
        marginal_tax_rate: float = 0.25,
        monetary_offset: float = 0.65,
    ) -> None:
        pass

    monkeypatch.setattr(FRBUSAdapterLite, "__init__", _patched_init)

    by_id = {entry["id"]: entry for entry in registry_payload()["parameters"]}
    assert by_id["capital_share"]["value"] == 0.42
    assert by_id["capital_share"]["display"] == "0.42"
    assert by_id["spending_multiplier_y1"]["value"] == 1.9
    assert by_id["spending_multiplier_y1"]["display"] == "1.9"


def test_methods_table_membership_is_exact():
    methods_ids = [
        entry["id"] for entry in registry_payload()["parameters"] if entry["in_methods_table"]
    ]
    assert methods_ids == EXPECTED_METHODS_TABLE_IDS


def test_registry_payload_is_json_serializable_and_stable():
    first = registry_payload()
    second = registry_payload()
    assert first == second
    encoded = json.dumps(first, allow_nan=False)
    assert json.loads(encoded) == first
