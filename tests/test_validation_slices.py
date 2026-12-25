"""Tests for per-tier benchmark slicing by direction, ten-year size and publisher."""

from __future__ import annotations

from typing import Any

import pytest

from fiscal_model.validation.slices import (
    DIRECTIONS,
    SIZE_BUCKETS,
    SOURCES,
    direction_of,
    size_bucket_of,
    slice_tier,
    source_of,
)


def test_direction_of_literals() -> None:
    assert direction_of(-245.9) == "reduces_deficit"
    assert direction_of(625.3) == "adds_to_deficit"
    assert direction_of(-0.1) == "reduces_deficit"
    assert direction_of(415.4) == "adds_to_deficit"

    for bad in (0.0, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            direction_of(bad)


def test_direction_is_the_sign_only() -> None:
    """Two labels, so no row is called a tax or a spending change on a guess."""
    assert [key for key, _ in DIRECTIONS] == ["reduces_deficit", "adds_to_deficit"]


def test_size_bucket_of_boundaries_and_negatives() -> None:
    assert size_bucket_of(0.1) == "under_200"
    assert size_bucket_of(-0.1) == "under_200"
    assert size_bucket_of(199.9) == "under_200"
    assert size_bucket_of(-199.9) == "under_200"

    assert size_bucket_of(200.0) == "200_to_1000"
    assert size_bucket_of(-200.0) == "200_to_1000"
    assert size_bucket_of(500.0) == "200_to_1000"
    assert size_bucket_of(-999.9) == "200_to_1000"

    assert size_bucket_of(1000.0) == "over_1000"
    assert size_bucket_of(-1000.0) == "over_1000"
    assert size_bucket_of(2500.0) == "over_1000"
    assert size_bucket_of(-2540.0) == "over_1000"


def test_source_of_literals() -> None:
    assert source_of("Congressional Budget Office") == "cbo"
    assert source_of("CBO") == "cbo"
    assert source_of("CBO 2024") == "cbo"
    assert source_of("CBO/JCT") == "cbo"
    assert source_of("CBO/JCT pub. 61734 (September 2025)") == "cbo"
    assert source_of("JCT/CBO") == "cbo"
    assert source_of("CRS R48286 Table 1 (transcribing CBO 60114/60271)") == "cbo"

    assert source_of("Joint Committee on Taxation") == "jct"
    assert source_of("JCT") == "jct"
    assert source_of("JCT (Build Back Better)") == "jct"

    assert source_of("U.S. Treasury") == "treasury"
    assert source_of("Treasury FY2025 Green Book (report p. 242)") == "treasury"

    assert source_of("Tax Foundation") == "other"
    assert source_of("Penn Wharton Budget Model") == "other"
    assert source_of("CRFB") == "other"
    assert source_of("Social Security Trustees") == "other"
    assert source_of("") == "other"


def test_source_of_covers_live_scorecard_agencies() -> None:
    from fiscal_model.validation.scorecard import cached_default_scorecard

    summary = cached_default_scorecard()
    distinct_sources = sorted({entry.official_source for entry in summary.entries})
    assert distinct_sources

    other_sources = [src for src in distinct_sources if source_of(src) == "other"]
    agency_markers = (
        "CBO",
        "JCT",
        "Congressional Budget",
        "Joint Committee",
        "Treasury",
    )
    leaked = [
        src
        for src in other_sources
        if any(marker.lower() in src.lower() for marker in agency_markers)
    ]
    assert not leaked, (
        "official_source string(s) naming a major agency landed in 'other': "
        f"{leaked}; all 'other' sources: {other_sources}"
    )


def test_slice_tier_synthetic() -> None:
    rows: list[dict[str, Any]] = [
        {
            "policy_id": "cbo2019_opt1_all_rates_1pp",
            "official_10yr_billions": -150.0,
            "abs_percent_error": 10.0,
            "official_source": "Congressional Budget Office",
        },
        {
            "policy_id": "cbo2021_opt1_all_rates_1pp",
            "official_10yr_billions": -300.0,
            "abs_percent_error": 20.0,
            "official_source": "CBO/JCT",
        },
        {
            "policy_id": "biden_high_income_tax",
            "official_10yr_billions": -1200.0,
            "abs_percent_error": 40.0,
            "official_source": "U.S. Treasury",
        },
        {
            "policy_id": "iija_2021_discretionary",
            "official_10yr_billions": 415.0,
            "abs_percent_error": 5.0,
            "official_source": "Joint Committee on Taxation",
        },
        {
            "policy_id": "zero_published_row",
            "official_10yr_billions": 0.0,
            "abs_percent_error": 99.0,
            "official_source": "CBO",
        },
        {
            "policy_id": "missing_published_row",
            "official_10yr_billions": None,
            "abs_percent_error": 88.0,
            "official_source": "Tax Foundation",
        },
    ]

    result = slice_tier(rows)
    assert result["n"] == 6
    assert result["n_unsigned"] == 2

    assert [cell["key"] for cell in result["by_direction"]] == [k for k, _ in DIRECTIONS]
    assert [cell["key"] for cell in result["by_size"]] == [k for k, _, _, _ in SIZE_BUCKETS]
    assert [cell["key"] for cell in result["by_source"]] == [k for k, _ in SOURCES]

    for section in ("by_direction", "by_size", "by_source"):
        assert sum(cell["n"] for cell in result[section]) == 4

    by_dir = {cell["key"]: cell for cell in result["by_direction"]}
    tax_inc = by_dir["reduces_deficit"]
    assert tax_inc["n"] == 3
    assert tax_inc["designs"] == 2
    assert tax_inc["mean_abs_error"] == 23.3
    assert tax_inc["design_weighted_mean_abs_error"] == 27.5
    assert tax_inc["mean_abs_error"] != tax_inc["design_weighted_mean_abs_error"]
    assert tax_inc["median_abs_error"] == 20.0
    assert tax_inc["worst_abs_error"] == 40.0
    assert tax_inc["worst_policy_id"] == "biden_high_income_tax"
    assert tax_inc["within_15pct"] == 1

    spend_inc = by_dir["adds_to_deficit"]
    assert spend_inc["n"] == 1
    assert spend_inc["designs"] == 1
    assert spend_inc["mean_abs_error"] == 5.0
    assert spend_inc["design_weighted_mean_abs_error"] == 5.0
    assert spend_inc["median_abs_error"] is None
    assert spend_inc["worst_abs_error"] == 5.0
    assert spend_inc["worst_policy_id"] == "iija_2021_discretionary"
    assert spend_inc["within_15pct"] == 1

    by_size = {cell["key"]: cell for cell in result["by_size"]}
    mid_size = by_size["200_to_1000"]
    assert mid_size["n"] == 2
    assert mid_size["designs"] == 2
    assert mid_size["mean_abs_error"] == 12.5
    assert mid_size["median_abs_error"] is None

    by_src = {cell["key"]: cell for cell in result["by_source"]}
    cbo_cell = by_src["cbo"]
    assert cbo_cell["n"] == 2
    assert cbo_cell["designs"] == 1
    assert cbo_cell["median_abs_error"] is None

    for empty_cell in (by_src["other"],):
        assert empty_cell["n"] == 0
        assert empty_cell["designs"] == 0
        assert empty_cell["within_15pct"] == 0
        assert empty_cell["mean_abs_error"] is None
        assert empty_cell["design_weighted_mean_abs_error"] is None
        assert empty_cell["median_abs_error"] is None
        assert empty_cell["worst_abs_error"] is None
        assert empty_cell["worst_policy_id"] is None


def test_an_average_on_a_rounding_edge_is_the_same_on_every_python() -> None:
    """These 18 gaps add to 575.1, so their average is 31.95.

    Python 3.12 changed how ``sum`` adds floats. Up to 3.11 this average printed
    as 31.9 and from 3.12 as 32.0, so the committed report matched the
    calculation on two of the four versions the project supports.
    """
    gaps = (2.5, 3.7, 6.7, 8.7, 14.0, 16.5, 23.5, 25.3, 28.4)
    gaps += (29.9, 30.1, 33.6, 39.0, 40.9, 41.6, 73.4, 76.5, 80.8)
    rows = [
        {
            "policy_id": f"row_{number}",
            "official_10yr_billions": -100.0,
            "abs_percent_error": gap,
            "official_source": "CBO",
        }
        for number, gap in enumerate(gaps)
    ]
    cell = slice_tier(rows)["by_size"][0]
    assert cell["n"] == 18
    assert cell["mean_abs_error"] == cell["design_weighted_mean_abs_error"] == 32.0


def test_a_row_whose_figure_nobody_published_has_no_publisher() -> None:
    row = {
        "policy_id": "repeal_ptc",
        "official_10yr_billions": -1100.0,
        "abs_percent_error": 29.6,
        "official_source": "Reference figure, no published score",
        "target_is_published": False,
    }
    by_source = slice_tier([row])["by_source"]
    assert [cell["key"] for cell in by_source if cell["n"]] == ["unpublished"]


def _all_dict_keys(node: Any) -> list[str]:
    keys: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            keys.append(str(key))
            keys.extend(_all_dict_keys(value))
    elif isinstance(node, list):
        for item in node:
            keys.extend(_all_dict_keys(item))
    return keys


def test_committed_current_evidence_slices() -> None:
    from fiscal_model.validation.current_evidence import load_evidence, reset_cache

    reset_cache()
    report = load_evidence()
    if report is None or "slices" not in report:
        pytest.skip(
            "current_evidence.json has no 'slices' key yet; "
            "run python scripts/build_current_evidence.py"
        )

    slices = report["slices"]
    tiers = slices["tiers"]
    assert set(tiers) == {"out_of_sample", "reconstruction"}

    for tier_name, tier in tiers.items():
        for group in ("by_direction", "by_size", "by_source"):
            total = sum(cell["n"] for cell in tier[group]) + tier["n_unsigned"]
            assert total == tier["n"], (tier_name, group)

    oos_tier = tiers["out_of_sample"]
    assert oos_tier["n"] == report["out_of_sample"]["n"]
    assert tiers["reconstruction"]["n"] == report["calibrated"]["reconstruction"]["n"]

    # Every tax cut adds to the deficit, so the tier cannot hold more tax cuts
    # than rows on that side.
    oos_by_dir = {cell["key"]: cell for cell in oos_tier["by_direction"]}
    assert oos_by_dir["adds_to_deficit"]["n"] >= report["out_of_sample"]["tax_cuts"]
    assert (
        sum(cell["designs"] for cell in oos_tier["by_direction"])
        >= report["out_of_sample"]["distinct_designs"]
    )

    forbidden = {"all", "pooled", "combined"}
    bad_keys = [key for key in _all_dict_keys(slices) if key.lower() in forbidden]
    assert not bad_keys, f"forbidden pooled key(s) under slices: {bad_keys}"
