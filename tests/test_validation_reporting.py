"""
Focused tests for validation result metadata and markdown reporting.
"""

import re
from dataclasses import replace

import pytest

from fiscal_model.validation import scorecard
from fiscal_model.validation.cbo_scores import get_validation_targets
from fiscal_model.validation.core import (
    ValidationResult,
    _infer_benchmark_kind,
    build_validation_result,
)
from fiscal_model.validation.reporting import generate_validation_report
from scripts import generate_validation_appendix as appendix


def test_build_validation_result_infers_benchmark_metadata_and_limitations():
    result = build_validation_result(
        policy_id="ss_donut_250k",
        policy_name="SS tax on wages above $250K",
        official_10yr=-2700.0,
        official_source="Social Security Trustees",
        model_10yr=-2700.0,
        model_first_year=-270.0,
        notes="Donut hole benchmark from Trustees-style scoring.",
    )

    assert result.benchmark_kind == "Published actuarial estimate"
    assert result.needs_follow_up is True  # known_limitations still attached
    assert any("SSA-aligned" in limitation or "SSA" in limitation for limitation in result.known_limitations)


def test_generate_validation_report_surfaces_manuscript_sections():
    results = [
        ValidationResult(
            policy_id="biden_highincome_400k",
            policy_name="Biden High-Income Tax Increase",
            official_10yr=-252.0,
            official_source="U.S. Treasury",
            model_10yr=-250.0,
            model_first_year=-25.0,
            difference=2.0,
            percent_difference=-0.8,
            direction_match=True,
            accuracy_rating="Excellent",
            benchmark_kind="Published administration estimate",
            benchmark_date="2024-03",
        ),
        ValidationResult(
            policy_id="biden_ctc_2021",
            policy_name="Biden 2021 ARP-style CTC (permanent)",
            official_10yr=1600.0,
            official_source="Congressional Budget Office",
            model_10yr=1743.0,
            model_first_year=174.0,
            difference=143.0,
            percent_difference=8.9,
            direction_match=True,
            accuracy_rating="Good",
            notes="Permanent-policy extrapolation of an ARP-style benchmark.",
            benchmark_kind="Official budget score",
            benchmark_date="2021-03",
            benchmark_url="https://www.cbo.gov/",
            known_limitations=[
                "Credit eligibility and refundability are modeled with synthetic tax units rather than CPS ASEC microdata.",
            ],
        ),
    ]

    report = generate_validation_report(results)

    assert "## Benchmark Coverage" in report
    assert "## Manuscript Checkpoints" in report
    assert "## Current Evidence Boundaries" in report
    assert "Biden 2021 ARP-style CTC (permanent)" in report
    assert "synthetic tax units rather than CPS ASEC microdata" in report
    assert "Congressional Budget Office (2021-03)" in report


def _result(policy_id: str, error: float, **parameters) -> ValidationResult:
    return ValidationResult(
        policy_id=policy_id,
        policy_name=policy_id,
        official_10yr=-100.0,
        official_source="Congressional Budget Office",
        model_10yr=-100.0 - error,
        model_first_year=-10.0,
        difference=-error,
        percent_difference=-error,
        direction_match=True,
        accuracy_rating="Good",
        model_parameters=parameters,
    )


def _summary_rows(report: str) -> dict[str, list[str]]:
    """The summary table: kind of check -> its cells."""
    table = report.split("## Benchmark Coverage")[0]
    rows = [line.strip("| ").split(" | ") for line in table.splitlines() if line.startswith("| ")]
    return {row[0]: row[1:] for row in rows[1:]}


def test_each_kind_of_check_has_its_own_average():
    """A row tuned to its figure must not improve the average of the tests."""
    option = get_validation_targets()[0].policy_id
    report = generate_validation_report(
        [
            _result(option, 10.0),
            _result("tested_a", 30.0, calibrated_to_target=False),
            _result("tested_b", 50.0, calibrated_to_target=False),
            _result("tuned", 0.0, calibrated_to_target=True),
            _result("carried", 2.0, calibrated_to_target=False, carried_from_published=True),
            _result("expand_drug_negotiation", 90.0, calibrated_to_target=False),
        ]
    )

    assert _summary_rows(report) == {
        "Option checks": ["1", "10.0%", "10.0%", "1 of 1"],
        "Real-policy checks": ["2", "40.0%", "40.0%", "0 of 2"],
        "Tuned to match": ["2", "1.0%", "1.0%", "2 of 2"],
        "Withdrawn": ["1", "90.0%", "90.0%", "0 of 1"],
    }
    assert "Accuracy Rate" not in report
    assert "Mean Error:" not in report
    assert "| tuned | Tuned to match |" in report


def test_the_report_leaves_out_a_kind_with_no_rows():
    report = generate_validation_report([_result("tested", 5.0, calibrated_to_target=False)])
    assert list(_summary_rows(report)) == ["Real-policy checks"]
    assert "**Tuned to match:**" not in report


def test_the_report_puts_the_sign_before_the_dollar():
    row = replace(_result("tested", 5.0, calibrated_to_target=False), official_10yr=-1185.3)
    report = generate_validation_report([row])
    assert "-$1,185B" in report
    assert not re.search(r"\$-\d", report)


def test_the_appendix_covers_every_runner_on_the_scorecard(monkeypatch):
    """It ran nine of the eighteen until December 2026 and said nothing about the rest."""
    assert appendix.DEFAULT_RUNNERS is scorecard.DEFAULT_RUNNERS
    monkeypatch.setattr(
        appendix,
        "DEFAULT_RUNNERS",
        {
            "One": lambda *, verbose: [_result("b", 1.0), _result("c", 1.0)],
            "Two": lambda *, verbose: [_result("A", 1.0)],
        },
    )
    assert [row.policy_id for row in appendix.collect_validation_results()] == ["A", "b", "c"]


@pytest.mark.parametrize(
    ("source", "kind"),
    [
        ("CBO, Options 2027-2036, Option 41, third alternative", "Official budget score"),
        ("CRS R48286 Table 1 (transcribing CBO 60114/60271)", "Official budget score"),
        ("Joint Committee on Taxation (JCX-18-22)", "Official budget score"),
        ("U.S. Treasury, Office of Tax Analysis", "Published administration estimate"),
        ("President's budget for fiscal 2025, Table S-6", "Published administration estimate"),
        ("Tax Foundation, Options 3.0, Option 28", "Published external estimate"),
        ("Committee for a Responsible Federal Budget", "Published external estimate"),
        ("CRFB, 'How Much Will Trump's New Tariffs Raise?'", "Published external estimate"),
        ("Tax Policy Center", "Published external estimate"),
        ("Reference figure, no published score", "Reference figure"),
    ],
)
def test_a_benchmark_kind_describes_the_outside_document(source, kind):
    assert _infer_benchmark_kind(source) == kind


def test_generate_validation_report_handles_empty_results():
    report = generate_validation_report([])

    assert "No validation results were supplied." in report
    assert "## Current Evidence Boundaries" in report
