from __future__ import annotations

import json

import pandas as pd

from fiscal_model.microsim.data_builder import (
    OUTPUT_COLUMNS,
    build_tax_microdata,
    summarize_tax_units,
    validate_tax_units,
)
from tests.test_tax_units import CHILD, HOUSEHOLDER, SPOUSE, _person, write_survey


def test_build_tax_microdata_handles_missing_source_files(tmp_path, capsys):
    missing_dir = tmp_path / "does-not-exist"

    build_tax_microdata(str(missing_dir), output_file="ignored.csv")
    output = capsys.readouterr().out

    assert "ERROR: Could not find files." in output


def test_build_tax_microdata_writes_the_file_and_its_provenance(tmp_path, capsys):
    """A small survey goes in, and one row for a family of three comes out."""
    survey, output = tmp_path / "survey", tmp_path / "out"
    survey.mkdir()
    output.mkdir()
    write_survey(
        survey,
        _person(HOUSEHOLDER, 45, a_maritl=1, a_spouse=2, ws_val=100_000, cap_val=5_000),
        _person(SPOUSE, 43, a_maritl=1, a_spouse=1, ern_val=20_000, ern_srce=2, div_val=300),
        _person(CHILD, 12, pepar1=1, pepar2=2),
    )

    built = build_tax_microdata(str(survey), "built.csv", output, archive_sha256="abc")

    printed = capsys.readouterr().out
    assert "Sorting 3 people into tax returns..." in printed
    assert "Records Created: 1" in printed
    assert "Households whose tax units do not sum to the roster: 0" in printed

    saved = pd.read_csv(output / "built.csv")
    assert list(saved.columns) == list(OUTPUT_COLUMNS)
    pd.testing.assert_frame_equal(saved, built, check_dtype=False)
    row = saved.iloc[0]
    assert (row["id"], row["household_id"], row["state_fips"]) == (101, 1, 6)
    assert (row["wages"], row["self_employment"]) == (100_000, 20_000)
    assert (row["capital_gains"], row["dividend_income"]) == (5_000, 300)
    assert row["investment_income"] == 5_300
    assert row["agi"] == 125_300
    assert (row["married"], row["children"], row["member_count"]) == (1, 1, 3)

    sidecar = json.loads((output / "built.provenance.json").read_text(encoding="utf-8"))
    assert sidecar["archive_sha256"] == "abc"
    assert sidecar["summary"]["records_created"] == 1.0
    # Three people are far too few for the country, and the builder says so.
    assert any("outside the expected range" in warning for warning in sidecar["warnings"])


def test_tax_unit_summary_and_validation_report_implausible_values():
    clean_df = pd.DataFrame(
        [
            {
                "id": 1,
                "household_id": 1,
                "family_id": 1,
                "tax_unit_index": 1,
                "member_count": 1,
                "dependent_count": 0,
                "weight": -1.0,
                "wages": 10_000,
                "interest_income": 0,
                "dividend_income": 0,
                "capital_gains": 0,
                "social_security": 0,
                "unemployment": 0,
                "children": 0,
                "married": 0,
                "age_head": 30,
                "state_fips": 1,
                "source_taxable_income": 10_000,
                "agi": 10_000,
            },
            {
                "id": 1,
                "household_id": 1,
                "family_id": 0,
                "tax_unit_index": 2,
                "member_count": 1,
                "dependent_count": 0,
                "weight": -1.0,
                "wages": 20_000,
                "interest_income": 0,
                "dividend_income": 0,
                "capital_gains": 0,
                "social_security": 0,
                "unemployment": 0,
                "children": 0,
                "married": 0,
                "age_head": 40,
                "state_fips": 1,
                "source_taxable_income": 20_000,
                "agi": 20_000,
            },
        ]
    )

    summary = summarize_tax_units(clean_df)
    warnings = validate_tax_units(clean_df)

    assert summary["records_created"] == 2
    assert summary["avg_units_per_household"] == 2.0
    assert "Duplicate tax-unit IDs detected." in warnings
    assert "Non-positive tax-unit weights detected." in warnings
