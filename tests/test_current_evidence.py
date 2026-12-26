"""The validation figures every surface quotes come from one generated report.

``planning/ROUTE_TO_9.md`` priority 2: *generate headline metrics and
data-vintage summaries from one versioned report* so the README, the pages, the
API and the validation reports cannot disagree. When PR #173 moved the
out-of-sample tier 18.0% -> 15.2% on the same 44 rows, the About page, the
Methodology page and two strings the Ask assistant hands the model kept
printing 18.0% and "35/44", and so did the live headline sentences in
``CLAUDE.md``, the README and ``docs/`` that the docs PR after it missed.

This file is what makes the report a measurement rather than a claim:

1. the committed report is this tree's computation (regenerate with
   ``python scripts/build_current_evidence.py``);
2. the surfaces print what the report says, and degrade to saying less — never
   to a wrong number — when it cannot be read;
3. the **live** headline sentences in the docs agree with it. Dated history is
   deliberately not pinned: a sentence that says "PR #169 took the tier to
   18.0%" is true forever, and only a sentence that claims to be current can go
   stale.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from fiscal_model.validation import current_evidence as ce

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REGENERATE = "python scripts/build_current_evidence.py"


@pytest.fixture(scope="module")
def live_payload() -> dict:
    """This tree's report, computed once for the module (about 15s)."""
    from scripts.build_current_evidence import compute_payload

    return compute_payload()


@pytest.fixture(scope="module")
def report() -> dict:
    ce.reset_cache()
    data = ce.load_evidence()
    assert data is not None, f"current_evidence.json is missing. Run: {REGENERATE}"
    return data


# ---------------------------------------------------------------------------
# 1. The gate: the committed report is this tree's report
# ---------------------------------------------------------------------------


def test_the_committed_report_is_this_trees_computation(live_payload, report) -> None:
    assert report == live_payload, (
        "current_evidence.json is stale or hand-edited: a change moved a "
        f"validation tier. Run: {REGENERATE}, then update the live headline "
        "sentences this file pins (test_the_docs_* below list them)."
    )


def test_the_generator_is_byte_stable(live_payload, tmp_path) -> None:
    """No timestamp and a fixed key order, so regenerating is a no-op diff."""
    first = ce.write_payload(live_payload, path=tmp_path / "a.json")
    second = ce.write_payload(live_payload, path=tmp_path / "b.json")
    ce.reset_cache()
    assert first.read_bytes() == second.read_bytes() == ce.EVIDENCE_PATH.read_bytes()


def test_the_report_says_what_regenerates_it(report) -> None:
    assert report["generated_by"] == "scripts/build_current_evidence.py"
    assert "do not hand-edit" in report["_note"]


def test_the_report_agrees_with_cold_holdouts_own_summary(live_payload) -> None:
    """Copied, never recomputed: the pooled tier is build_report()'s summary."""
    from scripts.cold_holdout import build_report

    summary = build_report()["out_of_sample"]["summary"]
    for field in ("n", "mean_abs_error", "median_abs_error", "within_15pct", "within_25pct"):
        assert live_payload["out_of_sample"][field] == summary[field], field


def test_out_of_sample_rows_are_the_blind_cohort(report) -> None:
    rows = report["out_of_sample_rows"]
    assert len(rows) == report["out_of_sample"]["n"] == 44
    assert [row["policy_id"] for row in rows] == sorted(row["policy_id"] for row in rows)
    for row in rows:
        assert set(row) == {"policy_id", "class", "model", "published", "error"}
        assert row["class"] in report["out_of_sample_classes"]


def test_the_pooled_mass_is_the_sum_of_the_class_masses(report) -> None:
    classes = report["out_of_sample_classes"].values()
    assert sum(block["n"] for block in classes) == report["out_of_sample"]["n"]
    assert round(sum(block["error_mass"] for block in classes), 1) == pytest.approx(
        report["out_of_sample"]["error_mass"], abs=0.05
    )


def test_class_design_counts_and_band_eligibility_agree_with_the_gate(report) -> None:
    from fiscal_model.validation.credibility import MIN_DISTINCT_DESIGNS, tier1_class_bands

    bands = tier1_class_bands()
    for slug, block in report["out_of_sample_classes"].items():
        band = bands[slug]
        assert block["designs_deficit_reducing"] == band.designs_deficit_reducing
        assert block["designs_deficit_increasing"] == band.designs_deficit_increasing
        assert block["distinct_designs"] >= max(
            block["designs_deficit_reducing"], block["designs_deficit_increasing"]
        )
        expected_signs = []
        if band.designs_deficit_reducing >= MIN_DISTINCT_DESIGNS:
            expected_signs.append("deficit_reducing")
        if band.designs_deficit_increasing >= MIN_DISTINCT_DESIGNS:
            expected_signs.append("deficit_increasing")
        assert block["band_shown_for"] == expected_signs


def test_every_quoted_row_is_in_the_report(report) -> None:
    assert set(report["quoted_rows"]) == set(ce.QUOTED_ROW_IDS)


def test_a_surface_never_quotes_a_row_the_report_lacks() -> None:
    from fiscal_model.ui.tabs import methodology

    quoted = {
        policy_id
        for rows in (
            methodology._OUT_OF_SAMPLE_SAMPLE_ROWS,
            methodology._CALIBRATED_SAMPLE_ROWS,
            methodology._RECONSTRUCTION_SAMPLE_ROWS,
        )
        for policy_id, _label, _source in rows
    }
    assert quoted <= set(ce.QUOTED_ROW_IDS)


# ---------------------------------------------------------------------------
# 2. The surfaces print the report, and say less when it is missing
# ---------------------------------------------------------------------------


def _headline_fragment(report: dict) -> str:
    oos = report["out_of_sample"]
    return f"{oos['mean_abs_error']}% mean / {oos['median_abs_error']}% median"


def test_about_prints_the_reports_figures(report) -> None:
    from app_pages import about

    text = about._how_to_read()
    oos = report["out_of_sample"]
    fitted = report["calibrated"]["fitted"]
    assert _headline_fragment(report) in text
    assert f"{oos['within_25pct']}/{oos['n']} within 25%" in text
    assert f"{fitted['mean_abs_error']}% mean over {fitted['n']} fitted" in text
    assert text == about._HOW_TO_READ


def test_methodology_prints_the_reports_figures(report) -> None:
    from fiscal_model.ui.tabs import methodology

    note = methodology._out_of_sample_note()
    oos = report["out_of_sample"]
    assert f"mean abs error {oos['mean_abs_error']}%" in note
    assert f"{oos['within_25pct']}/{oos['n']} within 25%" in note
    table = methodology._evidence_table("x", methodology._OUT_OF_SAMPLE_SAMPLE_ROWS)
    row = report["quoted_rows"]["cbo_opt64_corporate_rate_1pp"]
    assert f"{row['abs_percent_error']:.1f}%" in table


def test_ask_quotes_the_policys_own_class(report) -> None:
    from fiscal_model.assistant import tools
    from fiscal_model.policies import PolicyType, TaxPolicy

    policy = TaxPolicy(
        name="probe",
        description="+2pp above $400K",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.02,
        affected_income_threshold=400_000,
    )
    note = tools._generic_path_note(policy)
    ordinary = report["out_of_sample_classes"]["ordinary_rate_change"]
    assert f"by {ordinary['mean_abs_error']}% on average over {ordinary['n']}" in note
    corporate = report["out_of_sample_classes"]["corporate"]
    assert f"{corporate['mean_abs_error']}%" in tools._corporate_path_note()
    assert f"{report['out_of_sample']['mean_abs_error']}% mean" in tools._tier_contrast()


def test_every_surface_says_less_rather_than_guess_when_the_report_is_missing(
    monkeypatch, tmp_path
) -> None:
    # Imported before the report is hidden: ``about`` builds a module-level
    # constant at import, and importing it here for the first time would freeze
    # the fallback text into the module for every later test in this worker.
    from app_pages import about
    from fiscal_model.assistant import tools
    from fiscal_model.policies import PolicyType, TaxPolicy
    from fiscal_model.ui.tabs import methodology

    monkeypatch.setattr(ce, "EVIDENCE_PATH", tmp_path / "missing.json")
    ce.reset_cache()
    try:
        policy = TaxPolicy(
            name="probe",
            description="d",
            policy_type=PolicyType.INCOME_TAX,
            rate_change=0.01,
            affected_income_threshold=0,
        )
        texts = [
            about._how_to_read(),
            methodology._out_of_sample_note(),
            methodology._evidence_table("x", methodology._CALIBRATED_SAMPLE_ROWS),
            tools._generic_path_note(policy),
            tools._corporate_path_note(),
            tools._tier_contrast(),
        ]
    finally:
        ce.reset_cache()
    for text in texts:
        assert not re.search(r"\d+\.\d%", text), f"printed a figure it could not read: {text!r}"


#: A tier figure typed into a surface — "15.2% mean ... over 44", "1.6% over
#: 15", "mean abs error 18.0%", "35/44 within 25%". The surfaces format these
#: from the report; a literal here is the defect this file exists to prevent
#: coming back. Checked against the pre-report sources, it flags all three.
_TYPED_TIER_FIGURE = re.compile(
    r"\d+\.\d% mean[^\"\n]{0,60}over \d+"
    r"|\d+\.\d% over \d+"
    r"|mean abs(?:olute)? error \d+\.\d%"
    r"|\d+/\d+ within (?:15|25)%"
)


@pytest.mark.parametrize(
    "relative",
    [
        "app_pages/about.py",
        "fiscal_model/ui/tabs/methodology.py",
        "fiscal_model/assistant/tools.py",
    ],
)
def test_no_surface_types_a_tier_figure(relative) -> None:
    source = (PROJECT_ROOT / relative).read_text(encoding="utf-8")
    assert not _TYPED_TIER_FIGURE.findall(source), (
        f"{relative} types a validation tier figure; read it from "
        "fiscal_model.validation.current_evidence instead"
    )


# ---------------------------------------------------------------------------
# 3. The live headline sentences in the docs agree with the report
# ---------------------------------------------------------------------------
#
# Each pattern matches one sentence that claims to be current. Every match must
# agree with the report, and each pattern must match at least once, so a
# sentence that is rephrased has to be re-pinned rather than silently dropped.

_N = r"(?P<n>\d+)"
_MEAN = r"(?P<mean>[\d.]+)"
_MEDIAN = r"(?P<median>[\d.]+)"
_W15 = r"(?P<w15>\d+)/(?P<n15>\d+) within 15%"
_W25 = r"(?P<w25>\d+)/(?P<n25>\d+) within 25%"
_CLASS_SPAN = r"running (?P<lo>[\d.]+)% to (?P<hi>[\d.]+)%"

_OUT_OF_SAMPLE_SENTENCES: tuple[tuple[str, str], ...] = (
    (
        "README.md",
        rf"across \*\*{_N}\*\* pre-registered cases run \*\*{_MEAN}% mean error, "
        rf"{_MEDIAN}% median, {_W15}, {_W25}\*\*",
    ),
    (
        "README.md",
        rf"\*\*{_N} out-of-sample cases, mean abs error {_MEAN}%, {_W15}, {_W25}\*\* "
        rf"\(median {_MEDIAN}%",
    ),
    (
        "CLAUDE.md",
        rf"genuine out-of-sample predictions \(\*\*{_N}\*\* pre-registered cases, "
        rf"\*\*{_MEAN}% mean, {_MEDIAN}% median, {_W15}, {_W25}\*\*, and eight policy "
        rf"classes {_CLASS_SPAN}",
    ),
    (
        "CLAUDE.md",
        rf"\*\*{_N} pre-registered cases, mean abs error {_MEAN}% \(median {_MEDIAN}%\), "
        rf"{_W15}, {_W25}, error mass (?P<mass>[\d.]+)\*\*",
    ),
    (
        "docs/VALIDATION.md",
        rf"\*\*{_N} out-of-sample cases, mean abs error {_MEAN}%, {_W15}, {_W25}\*\* "
        rf"\(median {_MEDIAN}%; error mass (?P<mass>[\d.]+)\)",
    ),
    (
        "docs/VALIDATION.md",
        rf"Tier 1 out-of-sample \(\*\*{_MEAN}%\*\* mean / {_MEDIAN}% median, "
        rf"n=\*\*{_N}\*\* pre-registered; {_W15}, {_W25}, and itself eight policy "
        rf"classes {_CLASS_SPAN}",
    ),
    (
        "docs/VALIDATION.md",
        rf"Live Tier 1 is \*\*{_N} cases @ {_MEAN}% mean / {_MEDIAN}% median\*\*",
    ),
    (
        "docs/METHODOLOGY.md",
        rf"\*\*{_N} pre-registered cases, mean absolute error {_MEAN}% "
        rf"\(median {_MEDIAN}%\); (?P<w15>\d+) of (?P<n15>\d+)\s+within 15%, "
        rf"(?P<w25>\d+) of (?P<n25>\d+) within 25%\*\*",
    ),
    ("README.md", rf"\*\*eight policy classes {_CLASS_SPAN}\*\*"),
    ("CLAUDE.md", rf"The live mass is \*\*(?P<mass>[\d.]+) over {_N}\*\*"),
)


def _matches(relative: str, pattern: str) -> list[re.Match]:
    text = (PROJECT_ROOT / relative).read_text(encoding="utf-8")
    found = list(re.finditer(pattern, text))
    assert found, (
        f"{relative}: no sentence matches the pinned live headline pattern "
        f"{pattern!r}. If the sentence was rephrased, update the pattern here too."
    )
    return found


def _expected_out_of_sample(report: dict) -> dict[str, str]:
    oos = report["out_of_sample"]
    lowest, highest = sorted(
        report["out_of_sample_classes"].values(), key=lambda block: block["mean_abs_error"]
    )[:: len(report["out_of_sample_classes"]) - 1]
    return {
        "n": str(oos["n"]),
        "n15": str(oos["n"]),
        "n25": str(oos["n"]),
        "mean": f"{oos['mean_abs_error']}",
        "median": f"{oos['median_abs_error']}",
        "w15": str(oos["within_15pct"]),
        "w25": str(oos["within_25pct"]),
        "mass": f"{oos['error_mass']}",
        "lo": f"{lowest['mean_abs_error']}",
        "hi": f"{highest['mean_abs_error']}",
    }


@pytest.mark.parametrize(
    "relative,pattern",
    _OUT_OF_SAMPLE_SENTENCES,
    ids=[f"{path}:{i}" for i, (path, _) in enumerate(_OUT_OF_SAMPLE_SENTENCES)],
)
def test_the_docs_live_out_of_sample_headline_matches_the_report(
    report, relative, pattern
) -> None:
    expected = _expected_out_of_sample(report)
    for match in _matches(relative, pattern):
        for field, value in match.groupdict().items():
            assert value == expected[field], (
                f"{relative}: the live out-of-sample headline says {field}={value} "
                f"where the generated report says {expected[field]}: "
                f"{match.group(0)!r}"
            )


_CALIBRATED_SENTENCES: tuple[tuple[str, str, str], ...] = (
    # (file, pattern, report tier) — each pattern's groups are mean and n.
    ("README.md", r"\(\*\*(?P<mean>[\d.]+)% over (?P<n>\d+) benchmarks\*\*", "fitted"),
    (
        "README.md",
        r"\*\*(?P<n>\d+) \*unfitted\* module reconstructions miss by (?P<mean>[\d.]+)% mean\*\*",
        "reconstruction",
    ),
    (
        "README.md",
        r"is \*\*(?P<mean>[\d.]+)% over (?P<n>\d+)\*\*, printed on the line beneath",
        "reconstruction_retired_held_in_place",
    ),
    (
        "README.md",
        r"benchmarks\*\*; \*\*(?P<mean>[\d.]+)% over the (?P<n>\d+)\*\* whose figure a document prints\)",
        "fitted_published_targets",
    ),
    (
        "README.md",
        r"mean\*\* \(\*\*(?P<mean>[\d.]+)% over the (?P<n>\d+)\*\* whose figure a document prints\)",
        "reconstruction_published_targets",
    ),
    (
        "CLAUDE.md",
        r"fitted calibrated reference models \(\*\*(?P<mean>[\d.]+)% over (?P<n>\d+)\*\* benchmarks",
        "fitted",
    ),
    (
        "CLAUDE.md",
        r"unfitted module reconstructions \(\*\*(?P<mean>[\d.]+)% over (?P<n>\d+) scored\*\*",
        "reconstruction",
    ),
    (
        "CLAUDE.md",
        r"the day they were withdrawn is (?P<mean>[\d.]+)% over (?P<n>\d+)\*\*",
        "reconstruction_retired_held_in_place",
    ),
    (
        "CLAUDE.md",
        r"for the policy; \*\*(?P<mean>[\d.]+)% over the (?P<n>\d+)\*\* whose figure a document prints; the",
        "fitted_published_targets",
    ),
    (
        "CLAUDE.md",
        r"scored\*\*, \*\*(?P<mean>[\d.]+)% over the (?P<n>\d+)\*\* whose figure a document prints",
        "reconstruction_published_targets",
    ),
)


@pytest.mark.parametrize(
    "relative,pattern,tier",
    _CALIBRATED_SENTENCES,
    ids=[f"{path}:{tier}" for path, _, tier in _CALIBRATED_SENTENCES],
)
def test_the_docs_live_calibrated_headlines_match_the_report(
    report, relative, pattern, tier
) -> None:
    block = report["calibrated"][tier]
    for match in _matches(relative, pattern):
        assert match.group("mean") == f"{block['mean_abs_error']}", (relative, match.group(0))
        assert match.group("n") == str(block["n"]), (relative, match.group(0))


def _plain(relative: str) -> str:
    """A document as one line, without Markdown bold or dollar escapes."""
    text = (PROJECT_ROOT / relative).read_text(encoding="utf-8")
    return " ".join(text.replace("**", "").replace("\\$", "$").split())


_BLOCK_FIELDS = {
    "mean": "mean_abs_error",
    "median": "median_abs_error",
    "n": "n",
    "n15": "n",
    "n25": "n",
    "w15": "within_15pct",
    "w25": "within_25pct",
}

# The longer sentences about the named-policy comparisons: (file, pattern, report block).
# Matched against the document as one line without Markdown bold, so a rewrapped
# paragraph still fits.
_DETAILED_SENTENCES: tuple[tuple[str, str, str], ...] = (
    (
        "README.md",
        r"There are (?P<n>\d+) of them\. They sit (?P<mean>[\d.]+)% from the figures they are "
        r"compared with on average, (?P<w15>\d+) of (?P<n15>\d+) within 15%",
        "fitted",
    ),
    (
        "README.md",
        r"Together they miss by (?P<mean>[\d.]+)% mean / (?P<median>[\d.]+)% median, "
        r"(?P<w15>\d+) of (?P<n15>\d+) within 15%",
        "reconstruction",
    ),
    (
        "README.md",
        r"on the day they were withdrawn — (?P<mean>[\d.]+)% over (?P<n>\d+) — on the line beneath",
        "reconstruction_retired_held_in_place",
    ),
    (
        "README.md",
        r"put back at the error they last had, it reads (?P<n>\d+) at (?P<mean>[\d.]+)%",
        "reconstruction_carried_put_back",
    ),
    (
        "CLAUDE.md",
        r"(?P<n>\d+) fitted references at (?P<mean>[\d.]+)% mean \(median (?P<median>[\d.]+)%, "
        r"(?P<w15>\d+)/(?P<n15>\d+) within 15%",
        "fitted",
    ),
    (
        "CLAUDE.md",
        r"against a figure a document prints — at (?P<mean>[\d.]+)% mean / (?P<median>[\d.]+)% median, "
        r"(?P<w15>\d+)/(?P<n15>\d+) within 15%",
        "reconstruction",
    ),
    (
        "CLAUDE.md",
        r"on the day they were withdrawn — (?P<mean>[\d.]+)% over (?P<n>\d+), "
        r"median (?P<median>[\d.]+)%, (?P<w15>\d+)/(?P<n15>\d+) within 15%",
        "reconstruction_retired_held_in_place",
    ),
    (
        "CLAUDE.md",
        r"at the error they last had: (?P<mean>[\d.]+)% over (?P<n>\d+)",
        "reconstruction_carried_put_back",
    ),
    (
        "docs/VALIDATION.md",
        r"it reads (?P<mean>[\d.]+)%, median (?P<median>[\d.]+)%, (?P<w15>\d+)/(?P<n15>\d+) within 15%",
        "reconstruction_retired_held_in_place",
    ),
    (
        "docs/VALIDATION.md",
        r"it is (?P<n>\d+) at (?P<mean>[\d.]+)%",
        "reconstruction_carried_put_back",
    ),
    (
        "docs/METHODOLOGY.md",
        r"(?P<n>\d+) fitted benchmarks, mean absolute error (?P<mean>[\d.]+)%, "
        r"(?P<w15>\d+) of (?P<n15>\d+) within 15%",
        "fitted",
    ),
    (
        "docs/METHODOLOGY.md",
        r"compared with a figure no document prints, and the other (?P<n>\d+) read (?P<mean>[\d.]+)%",
        "fitted_published_targets",
    ),
    (
        "docs/METHODOLOGY.md",
        r"(?P<n>\d+) policies, mean absolute error (?P<mean>[\d.]+)%, median (?P<median>[\d.]+)%; "
        r"(?P<w15>\d+) of (?P<n15>\d+) within 15%, (?P<w25>\d+) of (?P<n25>\d+) within 25%",
        "reconstruction",
    ),
    (
        "docs/METHODOLOGY.md",
        r"held in at the error they carried, (?P<n>\d+) at (?P<mean>[\d.]+)%",
        "reconstruction_retired_held_in_place",
    ),
    (
        "docs/METHODOLOGY.md",
        r"have a figure no document prints, and the other (?P<n>\d+) read (?P<mean>[\d.]+)%",
        "reconstruction_published_targets",
    ),
    (
        "docs/METHODOLOGY.md",
        r"put back at the error they last had as tests, the tier reads (?P<n>\d+) at (?P<mean>[\d.]+)%",
        "reconstruction_carried_put_back",
    ),
)


@pytest.mark.parametrize(
    "relative,pattern,block",
    _DETAILED_SENTENCES,
    ids=[f"{path}:{block}" for path, _, block in _DETAILED_SENTENCES],
)
def test_the_docs_longer_sentences_match_the_report(report, relative, pattern, block) -> None:
    found = re.search(pattern, _plain(relative))
    assert found, (
        f"{relative}: no sentence matches {pattern!r}. If the sentence was rephrased, "
        "update the pattern here too."
    )
    for group, value in found.groupdict().items():
        expected = report["calibrated"][block][_BLOCK_FIELDS[group]]
        assert value == str(expected), (relative, group, found.group(0))


def test_validation_mds_table_of_named_policies_matches_the_report(report) -> None:
    text = _plain("docs/VALIDATION.md")
    calibrated = report["calibrated"]
    fitted, tested = calibrated["fitted"], calibrated["reconstruction"]
    withdrawn = calibrated["retired_targets"]["n"]
    published_fitted = calibrated["fitted_published_targets"]
    published_tested = calibrated["reconstruction_published_targets"]
    assert f"| Benchmarks | {fitted['n']} | {tested['n']} | {withdrawn} |" in text
    for label, field in (
        ("Mean absolute error", "mean_abs_error"),
        ("Median absolute error", "median_abs_error"),
    ):
        assert f"| {label} | {fitted[field]}% | {tested[field]}% |" in text, label
    for label, field in (
        ("Within 15% of official", "within_15pct"),
        ("Within 25% of official", "within_25pct"),
    ):
        assert (
            f"| {label} | {fitted[field]}/{fitted['n']} | {tested[field]}/{tested['n']} |" in text
        ), label
    assert (
        "| Mean over the rows whose figure a document prints "
        f"| {published_fitted['mean_abs_error']}% over {published_fitted['n']} "
        f"| {published_tested['mean_abs_error']}% over {published_tested['n']} |"
    ) in text


def test_the_docs_leave_one_out_figures_match_the_report(report) -> None:
    """Most cases have no typed-in amount left to take away, so the few that do are quoted beside the suite."""
    suite = report["leave_one_out"]
    claude = _plain("CLAUDE.md")
    assert (
        f"{suite['mean_abs_error']}% mean / {suite['median_abs_error']}% median over "
        f"{suite['n']} leave-one-out cases, {suite['within_15pct']}/{suite['n']} within 15% "
        f"({suite['not_cross_validatable']} more declared not cross-validatable"
    ) in claude
    assert f"those average {suite['held_out_mean_abs_error']}%" in claude

    validation = _plain("docs/VALIDATION.md")
    assert f"| Cases in aggregate | {suite['n']} |" in validation
    assert f"| Not cross-validatable | {suite['not_cross_validatable']} (" in validation
    assert f"| Mean absolute error | {suite['mean_abs_error']}% |" in validation
    assert f"| Median absolute error | {suite['median_abs_error']}% |" in validation
    assert f"| Within 15% of official | {suite['within_15pct']}/{suite['n']} (" in validation
    assert (
        "cases that still have an amount to take away "
        f"| {suite['held_out_mean_abs_error']}% |"
    ) in validation

    assert (
        f"{suite['n']} derivable cases, mean absolute error {suite['mean_abs_error']}%, "
        f"median {suite['median_abs_error']}%, {suite['within_15pct']} of {suite['n']} within 15%"
    ) in _plain("docs/METHODOLOGY.md")


@pytest.mark.parametrize("relative", ["README.md", "CLAUDE.md", "docs/VALIDATION.md"])
def test_the_docs_count_of_published_figures_is_the_site_footers(relative) -> None:
    counts = json.loads(
        (PROJECT_ROOT / "fiscal_model/data_files/validation/headline_counts.json").read_text(
            encoding="utf-8"
        )
    )
    assert f"{counts['published_entries']} of {counts['total_entries']}" in _plain(relative)


@pytest.mark.parametrize("relative", ["README.md", "docs/VALIDATION.md"])
def test_the_docs_tables_of_who_pays_gaps_match_the_report(report, relative) -> None:
    text = _plain(relative)
    for test in report["distribution_tests"]:
        row = re.search(rf"\| {re.escape(test['policy_name'])} \|[^|]+\| ([\d.]+) \| (\S)([\d.]+),", text)
        assert row, f"{relative} has no row for {test['policy_name']}"
        average, sign, largest = row.groups()
        assert float(average) == test["average_gap_pp"], test["policy_name"]
        assert float(largest) * (1 if sign == "+" else -1) == test["largest_gap_pp"]


@pytest.mark.parametrize(
    "relative",
    [
        "CLAUDE.md",
        "docs/METHODOLOGY.md",
        "fiscal_model/assistant/knowledge/jct_distributional_methodology.md",
    ],
)
def test_the_sentence_about_who_pays_gaps_matches_the_report(report, relative) -> None:
    gaps = {test["policy_id"]: test["average_gap_pp"] for test in report["distribution_tests"]}
    assert (
        f"gap is {gaps['jct_2017_rates_2019']} share points for the 2017 law's rates, "
        f"{gaps['jct_2017_child_credit_2019']} for its child credit, "
        f"{gaps['tpc_rescue_plan_2021']} for the 2021 payments and credits, and "
        f"{gaps['jct_salt_cap_2019']} for ending the SALT cap"
    ) in _plain(relative)


def test_claude_mds_class_table_matches_the_report_and_the_workflow(report) -> None:
    """Three sources, one table: the report's class means and the CI ceilings."""
    from tests.test_ci_workflow import (
        VALIDATION_DASHBOARD_WORKFLOW_PATH,
        _per_class_ceilings,
    )

    text = (PROJECT_ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    table = text.split("| Class | n | mean | CI ceiling |", 1)[1].split("\n\n", 1)[0]
    rows = re.findall(
        r"^\| (?P<label>[A-Za-z -]+?) \| (?P<n>\d+) \| \**(?P<mean>[\d.]+)%\** \| (?P<ceiling>\d+) \|",
        table,
        flags=re.M,
    )
    by_label = {block["label"]: (slug, block) for slug, block in report["out_of_sample_classes"].items()}
    ceilings = _per_class_ceilings(VALIDATION_DASHBOARD_WORKFLOW_PATH.read_text(encoding="utf-8"))
    assert {label for label, *_ in rows} == set(by_label), "the table must list every class once"
    for label, n, mean, ceiling in rows:
        slug, block = by_label[label]
        assert int(n) == block["n"], label
        assert mean == f"{block['mean_abs_error']}", label
        assert float(ceiling) == ceilings[slug], f"{label}: CLAUDE.md's ceiling is not the workflow's"


def _methodology_rows(header: str) -> list[list[str]]:
    """The cells of one table in the methodology, found by its header row."""
    text = (PROJECT_ROOT / "docs/METHODOLOGY.md").read_text(encoding="utf-8")
    assert text.count(header) == 1, header
    lines = text.split(header, 1)[1].split("\n\n", 1)[0].strip().splitlines()[1:]
    return [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in lines]


def test_methodologys_table_by_kind_of_policy_matches_the_report(report) -> None:
    from fiscal_model.validation.policy_classes import POLICY_CLASS_WORDS

    largest: dict[str, float] = {}
    for row in report["out_of_sample_rows"]:
        largest[row["class"]] = max(largest.get(row["class"], 0.0), row["error"])
    expected = {
        POLICY_CLASS_WORDS[slug].capitalize(): [
            str(block["n"]),
            f"{block['mean_abs_error']}%",
            f"{largest[slug]}%",
        ]
        for slug, block in report["out_of_sample_classes"].items()
    }
    printed = {
        name: figures
        for name, *figures in _methodology_rows(
            "| Kind of policy | Cases | Average gap | Largest gap |"
        )
    }
    assert printed == expected


def test_methodologys_notes_under_the_44_case_average_match_the_report(report) -> None:
    text = _plain("docs/METHODOLOGY.md")
    oos = report["out_of_sample"]
    without = oos["without_corporate_credit_factor"]
    assert oos["tax_cuts"] == 0 and f"None of the {oos['n']} is a tax cut." in text
    assert (
        f"The {oos['n']} cases are {oos['distinct_designs']} different designs, because CBO "
        "prices the same option again in later volumes. Averaged by design the error is "
        f"{oos['by_design']['mean_abs_error']}%."
    ) in text
    assert (
        f"Without it the average is {without['mean_abs_error']}%, with {without['within_15pct']} "
        f"of {without['n']} within 15% and {without['within_25pct']} of {without['n']} within 25%."
    ) in text

    worst = sorted(report["out_of_sample_rows"], key=lambda row: -row["error"])[:4]
    assert [row["policy_id"] for row in worst] == [
        "biden_high_income_tax",
        "cbo_opt51_gains_at_death",
        "cbo2021_opt15_hi_payroll_2pp",
        "cbo2021_opt15_hi_payroll_1pp",
    ]
    assert (
        "The largest gaps are Treasury's 39.6% top rate ({}%), CBO's option to tax gains at death "
        "({}%) and CBO's 2020 options for a higher Medicare payroll tax ({}% and {}%)."
    ).format(*(row["error"] for row in worst)) in text


def test_the_history_of_the_44_case_average_ends_at_todays_figure(report) -> None:
    """A change that moves the average adds a row to the table in METHODOLOGY."""
    last = _methodology_rows("| 2026 | What changed | Cases | Average gap |")[-1]
    oos = report["out_of_sample"]
    assert last[-2:] == [str(oos["n"]), f"{oos['mean_abs_error']}%"], last


def test_methodologys_count_of_the_years_the_cases_run_on(report) -> None:
    from fiscal_model.validation.cbo_scores import KNOWN_SCORES
    from tests.test_comparison_years import RUN_ON_OTHER_YEARS

    cases = {row["policy_id"] for row in report["out_of_sample_rows"]}
    moved = {case for case in cases if KNOWN_SCORES[case].scoring_window_first_year}
    other = cases & RUN_ON_OTHER_YEARS
    assert not moved & other
    text = _plain("docs/METHODOLOGY.md")
    assert f"which is also the window of {len(cases - moved - other)} of the sources." in text
    assert f"and {len(moved)} cases use it to match their source." in text
    assert (
        "Three still run on years their source does not cover: "
        + "{}, {} and {}.".format(*(f"`{case}`" for case in sorted(other)))
    ) in text


def test_methodologys_income_base_quotes_todays_growth() -> None:
    """How far each CBO edition carries the 2023 income base, as an average of ten years."""
    from fiscal_model.baseline import APP_DEFAULT_START_YEAR, BaselineVintage
    from fiscal_model.scoring import FiscalPolicyScorer
    from fiscal_model.scoring_engine import income_base_ratio, nominal_gdp_ratio
    from fiscal_model.validation.core import build_scorer_for_vintage

    def average(baseline, ratio, *measure) -> str:
        years = [int(year) for year in baseline.years]
        return f"{sum(ratio(baseline, 2023, year, *measure) for year in years) / len(years):.3f}"

    app = FiscalPolicyScorer(start_year=APP_DEFAULT_START_YEAR).baseline
    older = build_scorer_for_vintage(BaselineVintage.CBO_FEB_2024).baseline
    text = _plain("docs/METHODOLOGY.md")
    taxable = average(app, income_base_ratio)
    assert (
        f"the base averages {taxable} times its 2023 level on taxable income and "
        f"{average(app, income_base_ratio, 'agi')} times on AGI."
    ) in text
    assert (
        f"taxable income averages {average(older, income_base_ratio)} times its 2023 level over "
        f"fiscal 2025 to 2034 and nominal GDP averages {average(older, nominal_gdp_ratio)}."
    ) in text
    assert (
        f"nominal GDP averages {average(app, nominal_gdp_ratio)} over fiscal 2026 to 2035, below "
        f"taxable income's {taxable}."
    ) in text


def test_methodologys_income_base_quotes_todays_averages_and_rows(report) -> None:
    """The averages behind the AGI base, and the rows whose current gap the section gives."""
    from fiscal_model.data.irs_soi import IRSSOIData

    data = IRSSOIData()
    above = [row for row in data.get_bracket_distribution(2023) if row.agi_floor >= 20_000]
    returns = sum(row.num_returns for row in above)
    taxable = sum(row.taxable_income for row in above) * 1e9 / returns
    agi = sum(row.total_agi for row in above) * 1e9 / returns

    base = {"total_agi": 0.0, "taxable_income": 0.0}
    for status, rows in data.get_bracket_distribution_by_status(2023).items():
        floor = 40_000 if status == "joint" else 20_000
        for row in rows:
            if row.agi_floor >= floor:
                for column in base:
                    base[column] += getattr(row, column) * 1e9 - floor * row.num_returns

    text = _plain("docs/METHODOLOGY.md")
    assert (
        f"The {returns / 1e6:.1f} million returns above $20,000 in 2023 average ${taxable:,.0f} of "
        f"taxable income and ${agi:,.0f} of AGI."
    ) in text
    ratio = base["total_agi"] / base["taxable_income"]
    assert f"the AGI base is {ratio:.2f} times the taxable one." in text

    gap = {row["policy_id"]: row["error"] for row in report["out_of_sample_rows"]}
    assert (
        f"have moved the two rows to {gap['cbo_opt46_agi_surtax_1pp_20k']}% and "
        f"{gap['cbo_opt46_agi_surtax_2pp_100k']}% under."
    ) in text
    assert f"have moved the row to {gap['cbo_opt45_top4_brackets_2pp']}%." in text


def test_the_documented_ci_gate_commands_are_the_workflows() -> None:
    """``CLAUDE.md``'s Commands block and ``docs/VALIDATION.md`` quote the gates
    CI actually runs; a lane that re-derives them changes all three together."""
    from tests.test_ci_workflow import (
        VALIDATION_DASHBOARD_WORKFLOW_PATH,
        _cold_holdout_gate_lines,
        _per_class_ceilings,
    )

    workflow = VALIDATION_DASHBOARD_WORKFLOW_PATH.read_text(encoding="utf-8")
    pooled, _ = _cold_holdout_gate_lines(workflow)
    pooled_args = re.search(r"--max-mean-error \d+ --min-within-25pct \d+", pooled).group(0)
    ceilings = _per_class_ceilings(workflow)

    claude = (PROJECT_ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    commands = claude.split("## Commands", 1)[1].split("\n## ", 1)[0]
    assert f"python scripts/cold_holdout.py {pooled_args}" in commands
    documented = {
        slug: float(value)
        for slug, value in re.findall(r"\b([a-z_]+)=(\d+)\b", commands.split("--max-class-mean-error", 1)[1])
        if slug in ceilings
    }
    assert documented == ceilings

    validation = (PROJECT_ROOT / "docs" / "VALIDATION.md").read_text(encoding="utf-8")
    assert f"runs `python scripts/cold_holdout.py {pooled_args}` as a blocking step" in validation


def test_the_readmes_data_vintages_match_the_report(report) -> None:
    vintages = report["data_vintages"]
    readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    year = re.search(r"\| IRS Statistics of Income \| (\d{4})", readme)
    assert year and int(year.group(1)) == vintages["irs_soi_latest_tax_year"]
    coverage = re.search(r"carries \*\*([\d.]+)% of returns but ([\d.]+)% of AGI\*\*", readme)
    assert coverage, "README's microdata coverage sentence is missing"
    assert float(coverage.group(1)) == pytest.approx(vintages["microdata_returns_coverage_pct"], abs=0.5)
    assert float(coverage.group(2)) == pytest.approx(vintages["microdata_agi_coverage_pct"], abs=0.5)


def test_the_readmes_catalog_count_is_the_catalogs() -> None:
    from fiscal_model.app_data import PRESET_POLICIES
    from fiscal_model.ui.policy_input_presets import ILLUSTRATIVE_CATEGORY, _preset_category

    categories = [
        _preset_category(spec) for label, spec in PRESET_POLICIES.items() if label != "Custom Policy"
    ]
    areas = {category for category in categories if category != ILLUSTRATIVE_CATEGORY}
    readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    heading = re.search(r"### (\d+) pre-built proposals across (\d+) policy areas", readme)
    assert heading, "README's catalog heading is missing"
    assert int(heading.group(1)) == len(categories)
    assert int(heading.group(2)) == len(areas)


def test_the_report_file_is_valid_json_with_sorted_keys() -> None:
    raw = ce.EVIDENCE_PATH.read_text(encoding="utf-8")
    assert raw == json.dumps(json.loads(raw), indent=2, sort_keys=True) + "\n"


def test_out_of_sample_carries_its_disclosures():
    """Outside review, 23 Nov 2026: the Methods page prints these beside the pooled figure."""
    from fiscal_model.validation.current_evidence import load_evidence, reform_design

    oos = load_evidence()["out_of_sample"]
    assert oos["tax_cuts"] == 0
    assert oos["distinct_designs"] < oos["n"]
    assert oos["without_corporate_credit_factor"]["n"] == oos["n"]
    assert reform_design("cbo2021_opt15_hi_payroll_2pp") == reform_design("cbo2019_opt18_hi_payroll_1pp")
    assert reform_design("cbo_opt61_new_payroll_tax_1pct") == reform_design("cbo2023_opt15_new_payroll_2pct")
    assert reform_design("biden_high_income_tax") == "biden_high_income_tax"


# ---------------------------------------------------------------------------
# docs/VALIDATION.md: figures about single rows
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def scorecard_rows() -> dict[str, dict]:
    path = PROJECT_ROOT / "site_data" / "validation" / "scorecard.json"
    entries = json.loads(path.read_text(encoding="utf-8"))["entries"]
    return {entry["policy_id"]: entry for entry in entries}


def _billions(text: str) -> float:
    """``−$1,654.7B`` -> -1654.7"""
    return float(re.sub(r"[$,B+]", "", text).replace("−", "-"))


def test_the_open_verdicts_state_todays_model_figures(scorecard_rows) -> None:
    """Each verdict quotes the calculator's figure. They had gone stale by December 2026."""
    text = (PROJECT_ROOT / "docs" / "VALIDATION.md").read_text(encoding="utf-8")
    table = text.split("| Row | Carried | Published | Verdict |", 1)[1].split("\n\n", 1)[0]
    checked = []
    for line in table.splitlines():
        model = re.search(r"Model ([+−]\$[\d,.]+B)", line)
        if model is None:
            continue
        row = scorecard_rows[re.match(r"\| `(\w+)`", line).group(1)]
        checked.append(row["policy_id"])
        assert _billions(model.group(1)) == pytest.approx(row["model_10yr_billions"], abs=0.051)
        distance = re.search(r"\*\*inside\*\*, distance \$(0\.0)B|\*\*\$([\d.]+)B outside\*\*", line)
        gap = re.search(r"([\d.]+)% (under|over)", line)
        assert distance or gap, line
        if distance:
            assert row["within_published_range"] is (distance.group(1) is not None)
            assert float(distance.group(1) or distance.group(2)) == pytest.approx(
                row["distance_to_published_range_billions"], abs=0.051
            )
        else:
            assert float(gap.group(1)) == pytest.approx(row["abs_percent_difference"], abs=0.051)
            smaller = abs(row["model_10yr_billions"]) < abs(row["official_10yr_billions"])
            assert (gap.group(2) == "under") is smaller
    assert len(checked) == 7, checked


def test_the_range_rules_quote_todays_gaps(scorecard_rows) -> None:
    text = _plain("docs/VALIDATION.md")
    inside = re.search(
        r"`pillar_two_adoption` reports ([\d.]+)% and `reciprocal_tariffs` ([\d.]+)%, "
        r"and both sit inside their bounds",
        text,
    )
    outside = re.search(
        r"`trump_corporate_15` sits \$([\d.]+)B outside its bounds and reports ([\d.]+)%", text
    )
    assert inside and outside
    for policy_id, gap in zip(("pillar_two_adoption", "reciprocal_tariffs"), inside.groups(), strict=True):
        assert scorecard_rows[policy_id]["within_published_range"] is True
        assert float(gap) == pytest.approx(scorecard_rows[policy_id]["abs_percent_difference"], abs=0.051)
    corporate = scorecard_rows["trump_corporate_15"]
    assert [float(value) for value in outside.groups()] == pytest.approx(
        [corporate["distance_to_published_range_billions"], corporate["abs_percent_difference"]], abs=0.051
    )


def test_the_use_cases_describe_the_scorecard(scorecard_rows, report) -> None:
    text = _plain("docs/VALIDATION.md")
    assert "Every row on the scorecard has the published sign" in text
    close, total = map(
        int,
        re.search(r"(\d+) of the (\d+) tested rows are within a factor of two", text).groups(),
    )
    rows = scorecard_rows.values()
    assert all(row["direction_match"] for row in rows)
    tested = [
        row
        for row in rows
        if row["category"] == "Generic" or not (row["calibrated_to_target"] or row["target_retired"])
    ]
    assert len(tested) == report["out_of_sample"]["n"] + report["calibrated"]["reconstruction"]["n"]
    far = [
        row["policy_id"]
        for row in tested
        if not 0.5 <= row["model_10yr_billions"] / row["official_10yr_billions"] <= 2.0
    ]
    assert (close, total) == (len(tested) - len(far), len(tested)), far


def test_the_tax_expenditure_table_prints_the_modules_amounts() -> None:
    from fiscal_model.tax_expenditures_core import JCT_TAX_EXPENDITURES

    keys = {
        "401(k) and other defined contribution plans": "retirement_401k",
        "Employer health insurance": "employer_health",
        "Lower rates on capital gains and dividends": "capital_gains_dividends",
        "Defined benefit pensions": "retirement_db",
        "Charitable contributions": "charitable",
        "Gains untaxed at death": "step_up_basis",
        "IRAs, traditional and Roth": "retirement_ira",
        "Mortgage interest": "mortgage_interest",
        "State and local taxes, with the $10,000 cap": "salt",
        "Like-kind exchanges": "like_kind_exchange",
    }
    text = (PROJECT_ROOT / "docs" / "VALIDATION.md").read_text(encoding="utf-8")
    table = text.split("| Expenditure | Module | JCT, fiscal 2024 |", 1)[1].split("\n\n", 1)[0]
    printed = {
        name: float(amount)
        for name, amount in re.findall(r"^\| ([^|]+) \| \$([\d.]+)B \|", table, re.M)
    }
    assert printed == {name: JCT_TAX_EXPENDITURES[key]["annual_cost"] for name, key in keys.items()}
    assert set(keys.values()) == set(JCT_TAX_EXPENDITURES)


def test_the_premium_credit_paragraph_quotes_the_module() -> None:
    from fiscal_model import ptc

    text = _plain("docs/VALIDATION.md")
    extension, share, this_year, last_year = re.search(
        r"typed-in \$([\d.]+)B for fiscal 2026 .* less ([\d.]+)% for the employer plans and Medicaid "
        r".* CBO projects ([\d.]+) million people with subsidized coverage in 2026, "
        r"against ([\d.]+) million in 2025",
        text,
    ).groups()
    assert float(extension) == -ptc.create_extend_enhanced_ptc().annual_revenue_change_billions
    assert float(share) == round(ptc.repeal_offsetting_share(2026, 10, "cbo_feb_2026") * 100, 1)
    assert float(this_year) == ptc.subsidized_enrollment(2026, "cbo_feb_2026")
    assert float(last_year) == ptc.subsidized_enrollment(2025, "cbo_feb_2026")


def test_the_custom_validation_sample_prints_what_the_document_says(capsys) -> None:
    text = (PROJECT_ROOT / "docs" / "VALIDATION.md").read_text(encoding="utf-8")
    sample = text.split("### Custom Policy Validation", 1)[1].split("```python\n", 1)[1].split("```", 1)[0]
    code, printed = sample.split("print(result.get_summary())\n# ", 1)
    exec(code + "print(result.get_summary())", {})
    assert capsys.readouterr().out.strip() == printed.strip()
