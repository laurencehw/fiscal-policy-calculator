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


#: The opt-in readings since planning/lanes/REVIEW_income_class_split.md. The
#: static base on this path is CBO's and did not move. The response did, because
#: its ``a`` is measured on the same split, so the three designs that start at a
#: bracket floor inside an SOI class read higher than this lane's outturn. The
#: registered gaps stay in the script and the lane document as the record.
GAPS_SINCE_THE_CLASS_SPLIT = {
    "cbo2021_opt1_all_rates_1pp": 22.0,
    "cbo2021_opt1_top2_brackets_1pp": 21.6,
    "cbo2021_opt1_top4_brackets_1pp": 27.8,
    "cbo2023_opt13_top4_brackets_2pp": 10.6,
    "cbo_opt45_all_rates_1pp": 4.3,
    "cbo_opt45_top4_brackets_2pp": 4.4,
    "illustrative_1pp_all": 23.9,
}


def test_every_moved_row_reads_what_the_class_split_left_it_at(rows):
    priced = {pid: r["bracket_income_gap_pct"] for pid, r in rows.items() if r["priced_on_bracket_income"]}
    assert priced == GAPS_SINCE_THE_CLASS_SPLIT
    # The two all-brackets designs have no threshold to split a class at, so
    # they still read exactly what was registered.
    for policy_id in ("cbo2021_opt1_all_rates_1pp", "cbo_opt45_all_rates_1pp", "illustrative_1pp_all"):
        assert priced[policy_id] == bt5.REGISTERED_GAP_PCT[policy_id]


def test_cbos_own_base_brings_no_row_closer(rows):
    """What is left on these rows is the response, not the base.

    Before the class split one row of seven got closer on CBO's base, because
    its SOI base was short. The Treasury row is left out of the means: no
    bracket series prices it on either base.
    """
    statutory = [r for r in rows.values() if r["policy_id"] != "biden_high_income_tax"]
    before, after = bt5.class_means(statutory)
    assert before == pytest.approx(10.0, abs=0.1)
    assert after == pytest.approx(12.8, abs=0.1)
    assert [
        r["policy_id"]
        for r in statutory
        if r["priced_on_bracket_income"]
        and abs(r["bracket_income_gap_pct"]) < abs(r["today_gap_pct"])
    ] == []


def test_the_2027_readings_are_the_registered_ones_and_not_blind():
    from fiscal_model.validation.blind_cbo2027 import RETIRED_FROM_BLIND

    got = {r["policy_id"]: r["bracket_income_gap_pct"] for r in bt5.not_blind_2027()}
    assert set(got) <= set(RETIRED_FROM_BLIND)
    assert got["cbo2027_opt37_top2_brackets_2pp"] == pytest.approx(19.0, abs=3.0)
    assert got["cbo2027_opt37_top4_brackets_2pp"] == pytest.approx(-1.0, abs=3.0)
    assert got["cbo2027_opt37_all_rates_2pp"] == pytest.approx(-0.5, abs=3.0)
