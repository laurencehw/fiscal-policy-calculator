"""Lane BT5: the opt-in bracket-income static base (planning/lanes/BT5_bracket_income_base.md)."""

from __future__ import annotations

import pytest

from fiscal_model.policies import PolicyType, TaxPolicy
from scripts import bt5_bracket_income_base as bt5


@pytest.fixture(scope="module")
def rows() -> dict[str, dict]:
    return {r["policy_id"]: r for r in bt5.readings()}


def test_the_default_is_the_soi_base_and_nothing_shipped_opts_in():
    policy = TaxPolicy(
        name="t", description="d", policy_type=PolicyType.INCOME_TAX, rate_change=0.01
    )
    assert policy.static_base_source == "soi"
    import pathlib

    root = pathlib.Path(__file__).resolve().parent.parent
    hits = [
        str(path.relative_to(root))
        for folder in ("fiscal_model", "app_pages", "components", "engine")
        if (root / folder).exists()
        for path in (root / folder).rglob("*.py")
        if "cbo_bracket_income" in path.read_text(encoding="utf-8")
    ]
    # The field and the engine branch, and nothing that sets it.
    assert sorted(hits) == ["fiscal_model/policies_core.py", "fiscal_model/scoring_engine.py"]


def test_a_dollar_threshold_cannot_opt_in():
    with pytest.raises(ValueError, match="statutory bracket"):
        TaxPolicy(
            name="t",
            description="d",
            policy_type=PolicyType.INCOME_TAX,
            rate_change=0.01,
            affected_income_threshold=400_000,
            static_base_source="cbo_bracket_income",
        )
    with pytest.raises(ValueError, match="static_base_source"):
        TaxPolicy(
            name="t",
            description="d",
            policy_type=PolicyType.INCOME_TAX,
            rate_change=0.01,
            static_base_source="something_else",
        )


def test_rows_registered_as_unchanged_do_not_move(rows):
    for policy_id, registered in bt5.REGISTERED_GAP_PCT.items():
        if registered is None:
            row = rows[policy_id]
            assert not row["priced_on_bracket_income"], policy_id
            assert row["bracket_income"] == row["today"], policy_id


#: The opt-in readings today. The static base on this path is CBO's and has not moved
#: since the lane. What is done with it has. The response is measured on classes split by
#: dollars (planning/lanes/REVIEW_income_class_split.md). Since
#: planning/lanes/REVIEW_income_tax_timing.md only income in the top bracket responds
#: with 0.25, the money is counted in the fiscal years it arrives in, and the alternative
#: minimum tax takes part of it back. Since planning/lanes/REVIEW_older_projections.md the
#: rows of 2020 and 2022 take the incomes that CBO projected then. The registered gaps stay
#: in the script and in the lane document as the record.
GAPS_TODAY = {
    "cbo2021_opt1_all_rates_1pp": 2.5,
    "cbo2021_opt1_top2_brackets_1pp": 12.1,
    "cbo2021_opt1_top4_brackets_1pp": 13.8,
    "cbo2023_opt13_top4_brackets_2pp": 8.5,
    "cbo_opt45_all_rates_1pp": -3.6,
    "cbo_opt45_top4_brackets_2pp": -0.4,
    "illustrative_1pp_all": -0.4,
}


def test_every_row_priced_on_bracket_income_reads_what_it_should(rows):
    priced = {pid: r["bracket_income_gap_pct"] for pid, r in rows.items() if r["priced_on_bracket_income"]}
    assert priced == GAPS_TODAY


def test_cbos_own_base_brings_the_rows_on_every_rate_closer(rows):
    """On average the two bases are equally far off.

    CBO's base is the larger one, so it helps where this calculator is under: one more
    point on every rate, in all three volumes that it can price, and CBO's option on the
    top four brackets of December 2024. The calculator is over the others.
    The Treasury row is left out of the means: no bracket series prices it on either base.
    """
    statutory = [r for r in rows.values() if r["policy_id"] != "biden_high_income_tax"]
    before, after = bt5.class_means(statutory)
    assert before == pytest.approx(4.6, abs=0.1)
    assert after == pytest.approx(4.9, abs=0.1)
    assert [
        r["policy_id"]
        for r in statutory
        if r["priced_on_bracket_income"]
        and abs(r["bracket_income_gap_pct"]) < abs(r["today_gap_pct"])
    ] == [
        "cbo2021_opt1_all_rates_1pp",
        "cbo_opt45_all_rates_1pp",
        "cbo_opt45_top4_brackets_2pp",
        "illustrative_1pp_all",
    ]


def test_the_2027_readings_are_not_blind():
    """The lane registered 19.0, -1.0 and -0.5 for them, with 3 points of room."""
    from fiscal_model.validation.blind_cbo2027 import RETIRED_FROM_BLIND

    got = {r["policy_id"]: r["bracket_income_gap_pct"] for r in bt5.not_blind_2027()}
    assert set(got) <= set(RETIRED_FROM_BLIND)
    assert got["cbo2027_opt37_top2_brackets_2pp"] == pytest.approx(28.6, abs=0.1)
    assert got["cbo2027_opt37_top4_brackets_2pp"] == pytest.approx(18.0, abs=0.1)
    assert got["cbo2027_opt37_all_rates_2pp"] == pytest.approx(4.3, abs=0.1)
