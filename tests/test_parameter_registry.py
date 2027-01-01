"""Tests for the live parameter registry (fiscal_model/parameter_registry.py)."""

from __future__ import annotations

import dataclasses
import importlib.util
import inspect
import json
import re
from pathlib import Path

import pytest

from fiscal_model import (
    behavioral_weight,
    buyback_tax,
    carbon_tax,
    constants,
    corporate,
    economic_feedback,
    itemized_deductions,
    payroll,
    receipts_timing,
    tariff_model,
)
from fiscal_model.economic_feedback import (
    demand_weights,
    feedback_by_rule,
    feedback_per_dollar,
    output_by_quarter,
    published,
    rate_from_hours,
    worked_out,
)
from fiscal_model.microsim import work_numbers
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

ROOT = Path(__file__).resolve().parents[1]
CBO_FILES = ROOT / "fiscal_model/data_files/cbo_baseline/sources/cbo-data"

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
    "output_in_two_years",
    "spent_lowest_third",
    "spent_middle_third",
    "spent_top_third",
    "work_tenth_1",
    "work_tenth_10",
    "output_from_hours",
    "normal_rate_from_debt",
    "investment_from_long_rate",
    "output_from_capital",
    "revenue_per_dollar_output",
    "refinanced_since",
    "interest_on_added_debt",
    "labor_share",
    "capital_share",
    "corp_depreciation",
    "corp_capital_output_ratio",
    "c_corp_capital_share",
]


#: Entries that print one of CBO's numbers under the name it has in ``published_responses.csv``.
PUBLISHED = (
    "output_quarter_1",
    "spent_purchases",
    "spent_lowest_third",
    "spent_middle_third",
    "spent_top_third",
    "spent_broad",
    "spent_benefits",
    "spent_premium_help",
    "spent_providers",
    "work_tenth_1",
    "work_tenth_10",
    "work_second_earner",
    "work_income",
    "work_years",
    "output_from_hours",
    "jobs_from_hours",
    "normal_rate_from_debt",
    "long_rate_from_debt",
    "funds_rate_step",
    "investment_from_long_rate",
    "output_from_capital",
)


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
    expected = {
        "eti": _field_default(TaxPolicy, "taxable_income_elasticity"),
        "eti_below_top": behavioral_weight.OTHER_ELASTICITY,
        "eti_weight_other": float(behavioral_weight.LEGACY_WEIGHT),
        "mortgage_paid_down": itemized_deductions.HOMEOWNERS_WIN_BACK,
        "arrival_rates": receipts_timing.RATES.share,
        "arrival_itemized": receipts_timing.ITEMIZED_DEDUCTIONS.share,
        "arrival_child_credit": receipts_timing.CHILD_CREDIT.share,
        "arrival_refunded_credit": receipts_timing.REFUNDED_CREDIT.share,
        "arrival_paid_monthly": receipts_timing.PAID_MONTHLY.share,
        "arrival_minimum_tax": receipts_timing.MINIMUM_TAX.share,
        "arrival_gains": receipts_timing.GAINS.share,
        "arrival_gains_at_death": receipts_timing.GAINS_AT_DEATH.share,
        "arrival_wages": payroll.PAID_BY_SEPTEMBER,
        "share_without_ssn": work_numbers.SHARE_WITHOUT_NUMBER,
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
        "carbon_same_fiscal_year": carbon_tax.IN_THE_SAME_FISCAL_YEAR,
        "tariff_same_fiscal_year": tariff_model.SAME_FISCAL_YEAR,
        "tariff_absorbed_abroad": tariff_model.ABSORBED_ABROAD,
        "tariff_elasticity_between_countries": tariff_model.mean_elasticity(),
        "tariff_between_goods": tariff_model.BETWEEN_GOODS,
        "tariff_between_imports_and_home": tariff_model.BETWEEN_IMPORTS_AND_HOME,
        "tariff_response_2026": tariff_model.response_size(2026),
        "tariff_response_first_year": tariff_model.response_size(2026, 2026),
        "tariff_offset_2025": tariff_model.offset_rate(2025),
        "tariff_offset_2035": tariff_model.offset_rate(2035),
        **{name: published(name) for name in PUBLISHED},
        "output_in_two_years": float(output_by_quarter().sum()),
        "rate_from_hours": rate_from_hours(),
        "unemployment_from_output": worked_out("unemployment_from_output"),
        "revenue_per_dollar_output": feedback_per_dollar(),
        "interest_on_added_debt": worked_out("interest_on_added_debt"),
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
        assert numeric[entry_id] == pytest.approx(live_value, abs=1e-12), entry_id


def test_the_notes_on_economic_feedback_print_the_numbers_it_uses():
    notes = {row["id"]: row["notes"] for row in registry_payload()["parameters"]}
    path, tenths = output_by_quarter(), [published(f"work_tenth_{n}") for n in range(1, 11)]
    assert f"The next quarters add {path[1]} and {path[2]}. From the fourth on" in notes["output_quarter_1"]
    assert (path[3:] < 0).all()
    assert list(demand_weights()) == [1, 1, 0.75, 0.5, 0.25]
    assert (
        "counts in full for two years, then for 75%, 50% and 25%, and from the sixth year on not at all"
    ) in notes["output_in_two_years"]
    assert "0.32 to 0.51" in notes["spent_broad"]
    assert published("spent_broad") == pytest.approx((0.32 + 0.51) / 2, abs=0.0051)
    assert f"run from {tenths[1]} down to {tenths[-1]}" in notes["work_tenth_1"]
    assert "four highest tenths" in notes["work_tenth_10"]
    assert tenths[5] > tenths[6] == tenths[7] == tenths[8] == tenths[9]
    assert "A third of the change comes in each year" in notes["work_years"]
    first, second = (100 * feedback_by_rule(name) for name in ("labor_force_rule", "productivity_rule"))
    assert f"They give {first:.1f} and {second:.1f} cents." in notes["revenue_per_dollar_output"]
    tariffs = notes["tariff_economy"]
    assert f"{-published('tariffs_output')}%" in tariffs
    assert f"${published('tariffs_economy'):.0f} billion" in tariffs
    assert f"${published('tariffs_primary_saving') / 1000} trillion" in tariffs


def test_the_interest_on_added_debt_is_the_one_in_cbos_budget_file():
    """CBO's own file is in the repository, so the script's step can be done again here."""
    path = ROOT / "scripts" / "build_feedback_inputs.py"
    spec = importlib.util.spec_from_file_location("build_feedback_inputs", path)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    budget = CBO_FILES / "data__budget__ten_year_budget__annual_fy_2026-02.csv"
    scenarios = script.interest_rates(script.by_year(budget.read_bytes()))
    rates = [rate for years in scenarios.values() for year, rate in years.items() if year >= 2027]
    row = next(row for row in registry_payload()["parameters"] if row["id"] == "interest_on_added_debt")
    assert sum(1 for years in scenarios.values() if years) == 4 and "four scenarios" in row["notes"]
    assert f"between {min(rates):.2f}% and {max(rates):.2f}%" in row["notes"]
    assert row["value"] == pytest.approx(sum(rates) / len(rates), abs=0.05)


def test_values_are_read_at_call_time(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(constants, "CAPITAL_SHARE", 0.42)

    monkeypatch.setitem(economic_feedback._published(), "spent_top_third", 0.5)

    by_id = {entry["id"]: entry for entry in registry_payload()["parameters"]}
    assert by_id["capital_share"]["value"] == 0.42
    assert by_id["capital_share"]["display"] == "0.42"
    assert by_id["spent_top_third"]["value"] == 0.5
    assert by_id["spent_top_third"]["display"] == "50%"


def test_the_response_of_capital_gains_names_where_its_size_comes_from():
    """0.72 at a 22% tax rate is the Treasury's. What comes on top of it in the first year is an assumption
    (planning/lanes/REVIEW_gains_response_source.md)."""
    rows = {row["id"]: row for row in registry_payload()["parameters"]}
    assert rows["cg_elasticity_persistent"]["provenance"] == "agency"
    assert "Treasury" in rows["cg_elasticity_persistent"]["source"]
    assert rows["cg_elasticity_transitory"]["provenance"] == "assumption"


@pytest.mark.parametrize("name", [
    "README.md",
    "docs/METHODOLOGY.md",
    "api.py",
    "fiscal_model/assistant/knowledge/capital_gains.md",
    "fiscal_model/assistant/knowledge/key_definitions.md",
    "fiscal_model/data_files/capital_gains/accrued_gains_parameters.csv",
    "fiscal_model/policies_core.py",
    "fiscal_model/ui/policy_input_tax.py",
    "fiscal_model/ui/tabs/methodology.py",
    "fiscal_model/validation/core.py",
    "fiscal_model/validation/loo.py",
    "fiscal_model/validation/scenarios.py",
    "notebooks/example_usage.ipynb",
    "web/lib/sealedLessons.ts",
    "web/lib/tailor.ts",
])
def test_no_text_credits_the_lasting_response_of_gains_to_the_study_of_2015(name):
    """Dowd, McClelland and Muthitacharoen print 0.72 too, for the lower average rate of their own data."""
    text = (ROOT / name).read_text(encoding="utf-8")
    assert "0.72" in text, "this text no longer gives the elasticity: take it off the list"
    for paragraph in re.split(r"\n\s*\n|\n(?=\|)", text):
        if "Muthitacharoen" in paragraph and "0.72" in paragraph:
            assert "Treasury" in paragraph, paragraph[:300]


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
