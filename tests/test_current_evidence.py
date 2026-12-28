"""The validation figures every surface quotes come from one generated report.

``planning/ROUTE_TO_9.md`` priority 2: *generate headline metrics and
data-vintage summaries from one versioned report* so the README, the pages, the
API and the validation reports cannot disagree. When PR #173 moved the
out-of-sample tier 18.0% -> 15.2% on the same 44 rows, the About page, the
Methodology page and two strings the Ask assistant hands the model kept
printing 18.0% and "35/44", and so did sentences in ``CLAUDE.md``, the README
and ``docs/`` that the docs PR after it missed.

This file is what makes the report a measurement rather than a claim:

1. the committed report is this tree's computation (regenerate with
   ``python scripts/build_current_evidence.py``);
2. the surfaces print what the report says, and degrade to saying less — never
   to a wrong number — when it cannot be read;
3. the README, ``CLAUDE.md`` and ``docs/VALIDATION.md`` print the figures the
   script writes into them, and the **live** sentences elsewhere in ``docs/``
   agree with it. Dated history is deliberately not pinned: a sentence that
   says "PR #169 took the tier to 18.0%" is true forever, and only a sentence
   that claims to be current can go stale.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from fiscal_model.validation import current_evidence as ce
from fiscal_model.validation.target_revisions import REVISED_POLICY_IDS
from scripts.build_current_evidence import COUNTS_PATH, DOCUMENTS, figures_in, render_figures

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
    assert len(rows) == report["out_of_sample"]["n"] == 45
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
            methodology._OPTION_CHECK_ROWS,
            methodology._TUNED_ROWS,
            methodology._REAL_POLICY_ROWS,
        )
        for policy_id, _label, _source in rows
    }
    assert quoted <= set(ce.QUOTED_ROW_IDS)


# ---------------------------------------------------------------------------
# 2. The surfaces print the report, and say less when it is missing
# ---------------------------------------------------------------------------


def test_about_prints_the_reports_figures(report) -> None:
    from app_pages import about

    text = about._how_to_read()
    options = report["out_of_sample"]
    assert (
        f"({options['mean_abs_error']}% off on average and "
        f"{options['median_abs_error']}% in the middle case over {options['n']}; "
    ) in text
    assert f"{options['within_25pct']}/{options['n']} within 25%" in text
    for kind in ("reconstruction", "fitted"):
        block = report["calibrated"][kind]
        assert f"({block['mean_abs_error']}% off on average over {block['n']})" in text
    assert text == about._HOW_TO_READ


def test_methodology_prints_the_reports_figures(report) -> None:
    from fiscal_model.ui.tabs import methodology

    note = methodology._option_check_note()
    options = report["out_of_sample"]
    assert f"All {options['n']} miss their published scores by {options['mean_abs_error']}%" in note
    assert f"{options['within_25pct']} within 25%" in note
    table = methodology._evidence_table("x", methodology._OPTION_CHECK_ROWS)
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
            methodology._option_check_note(),
            methodology._evidence_table("x", methodology._TUNED_ROWS),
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

_OUT_OF_SAMPLE_SENTENCES: tuple[tuple[str, str], ...] = (
    (
        "docs/METHODOLOGY.md",
        rf"\*\*{_N} pre-registered cases, mean absolute error {_MEAN}% "
        rf"\(median {_MEDIAN}%\); (?P<w15>\d+) of (?P<n15>\d+)\s+within 15%, "
        rf"(?P<w25>\d+) of (?P<n25>\d+) within 25%\*\*",
    ),
)


@pytest.fixture(scope="module")
def counts() -> dict:
    return json.loads(COUNTS_PATH.read_text(encoding="utf-8"))


@pytest.mark.parametrize("relative", DOCUMENTS)
def test_the_documents_print_the_figures_the_script_writes(report, counts, relative) -> None:
    assert figures_in(relative) == render_figures(report, counts), (
        f"{relative}: the accuracy figures are not today's. Run: {REGENERATE}"
    )


def test_the_written_figures_are_the_reports(report, counts) -> None:
    text = render_figures(report, counts)
    kinds = {**report["calibrated"], "out_of_sample": report["out_of_sample"]}
    for key in ("out_of_sample", "reconstruction", "fitted"):
        block = kinds[key]
        assert (
            f"(`{key}`) | {block['n']} | {block['mean_abs_error']}% | {block['median_abs_error']}% "
            f"| {block['within_15pct']} | {block['within_25pct']} |"
        ) in text
    counted = counts["total_entries"] - report["calibrated"]["retired_targets"]["n"]
    assert f"Of the {counted} comparisons that count, {counts['published_entries']} use" in text
    # Every kind of policy has a row, and the rows add up to the option checks.
    rows = re.findall(r"^\| [^|]+ \| (\d+) \| [\d.]+% \| [\d.]+% \|$", text, flags=re.M)
    assert len(rows) == len(report["out_of_sample_classes"])
    assert sum(map(int, rows)) == report["out_of_sample"]["n"]


def test_the_figures_name_the_rows_that_miss_by_more_than_their_whole_figure(report, counts) -> None:
    """They stay in the average, which is printed with them and beside the one without."""
    block = report["calibrated"]["reconstruction_over_100pct"]
    tier = report["calibrated"]["reconstruction"]
    gaps = [row["abs_percent_error"] for row in block["rows"]]
    assert gaps == sorted(gaps, reverse=True) and min(gaps) > 100
    assert block["without_them"]["n"] == tier["n"] - len(gaps)
    # The average of all of them follows from the two parts.
    whole = (sum(gaps) + block["without_them"]["mean_abs_error"] * block["without_them"]["n"]) / tier["n"]
    assert whole == pytest.approx(tier["mean_abs_error"], abs=0.11)
    text = render_figures(report, counts)
    assert f"{len(gaps)} of the {tier['n']} real-policy checks miss by more than" in text
    for row in block["rows"]:
        assert f"`{row['policy_id']}` ({row['abs_percent_error']}%)" in text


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
    return {
        "n": str(oos["n"]),
        "n15": str(oos["n"]),
        "n25": str(oos["n"]),
        "mean": f"{oos['mean_abs_error']}",
        "median": f"{oos['median_abs_error']}",
        "w15": str(oos["within_15pct"]),
        "w25": str(oos["within_25pct"]),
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


def test_the_docs_leave_one_out_figures_match_the_report(report) -> None:
    """Most cases have no typed-in amount left to take away, so the few that do are quoted beside the suite."""
    suite = report["leave_one_out"]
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

    methods = _plain("docs/METHODOLOGY.md")
    assert (
        f"{suite['n']} derivable cases, mean absolute error {suite['mean_abs_error']}%, "
        f"median {suite['median_abs_error']}%, {suite['within_15pct']} of {suite['n']} within 15%"
    ) in methods
    in_words = {4: "four"}
    assert (
        f"Only {in_words[suite['held_out_n']]} of the {suite['n']} still have an amount to take "
        f"away, and they average {suite['held_out_mean_abs_error']}%"
    ) in methods


def test_the_methodologys_table_of_tiers_matches_the_report(report) -> None:
    calibrated = report["calibrated"]
    expected = {
        "1 ": report["out_of_sample"],
        "2a": calibrated["fitted"],
        "2b": calibrated["reconstruction"],
        "2c": report["leave_one_out"],
    }
    rows = _methodology_rows("| Tier | What it measures | n | Mean | Median |")
    assert [row[0][:2] for row in rows] == list(expected)
    for (_, _, count, mean, median), figures in zip(rows, expected.values(), strict=True):
        assert int(count) == figures["n"]
        assert mean.strip("*") == f"{figures['mean_abs_error']}%"
        assert median == f"{figures['median_abs_error']}%"


def test_the_table_of_who_pays_gaps_matches_the_report(report) -> None:
    text = _plain("docs/VALIDATION.md")
    for test in report["distribution_tests"]:
        row = re.search(rf"\| {re.escape(test['policy_name'])} \|[^|]+\| ([\d.]+) \| (\S)([\d.]+),", text)
        assert row, f"docs/VALIDATION.md has no row for {test['policy_name']}"
        average, sign, largest = row.groups()
        assert float(average) == test["average_gap_pp"], test["policy_name"]
        assert float(largest) * (1 if sign == "+" else -1) == test["largest_gap_pp"]


@pytest.mark.parametrize(
    "relative",
    [
        "docs/METHODOLOGY.md",
        "fiscal_model/assistant/knowledge/jct_distributional_methodology.md",
    ],
)
def test_the_sentence_about_who_pays_gaps_matches_the_report(report, relative) -> None:
    gaps = {test["policy_id"]: test["average_gap_pp"] for test in report["distribution_tests"]}
    assert (
        f"gap is {gaps['jct_2017_rates_2019']} share points for the 2017 law's rates, "
        f"{gaps['jct_2017_child_credit_2019']} for its child credit, "
        f"{gaps['tpc_rescue_plan_2021']} for the 2021 payments and credits, "
        f"{gaps['jct_salt_cap_2019']} for ending the SALT cap, "
        f"{gaps['treasury_payroll_taxes_2025']} for today's payroll taxes, and "
        f"{gaps['pwbm_social_security_maximum_2021']} for a higher Social Security maximum"
    ) in _plain(relative)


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


def test_methodologys_notes_under_the_option_checks_average_match_the_report(report) -> None:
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
    assert [row["policy_id"] for row in worst[:3]] == [
        "jct2021_bbba_high_income_surcharge",
        "cbo_opt51_gains_at_death",
        "biden_high_income_tax",
    ]
    assert (
        "The largest gaps are the House's 2021 surcharge above $10 million ({}%), CBO's option to "
        "tax gains at death ({}%) and Treasury's 39.6% top rate ({}%). The next one is {}%."
    ).format(*(row["error"] for row in worst)) in text


def test_methodologys_section_on_surtaxes_matches_the_report(report, scorecard_rows) -> None:
    text = _plain("docs/METHODOLOGY.md")
    rows = [
        row for row in report["out_of_sample_rows"] if row["class"] == "agi_inclusive_surtax"
    ]
    mean = report["out_of_sample_classes"]["agi_inclusive_surtax"]["mean_abs_error"]
    assert len(rows) == 5
    assert all(abs(row["model"]) < abs(row["published"]) for row in rows)
    gaps = [row["error"] for row in rows]
    assert (
        f"The five option checks on surtaxes are {mean}% off on average. All five are under "
        f"their figures, by {min(gaps)}% to {max(gaps)}%."
    ) in text

    budget_lab = scorecard_rows["yale2025_agi_surtax_10pp"]
    assert (
        f"The Budget Lab at Yale has ${-budget_lab['official_10yr_billions'] / 1000:.1f} trillion "
        "for a surtax of 10 points above $1 million, and the calculator has "
        f"${-budget_lab['model_10yr_billions']:.1f}B for the same design."
    ) in text


def test_the_history_of_the_option_checks_average_ends_at_todays_figure(report) -> None:
    """A change that moves the average adds a row to the table in METHODOLOGY."""
    last = _methodology_rows("| 2026 | What changed | Cases | Average gap |")[-1]
    oos = report["out_of_sample"]
    assert last[-2:] == [str(oos["n"]), f"{oos['mean_abs_error']}%"], last


def test_methodologys_count_of_the_years_the_cases_run_on(report) -> None:
    from fiscal_model.validation.cbo_scores import KNOWN_SCORES
    from tests.test_comparison_years import OTHER_YEARS_IN_NAME_ONLY, RUN_ON_OTHER_YEARS

    cases = {row["policy_id"] for row in report["out_of_sample_rows"]}
    moved = {case for case in cases if KNOWN_SCORES[case].scoring_window_first_year}
    in_name_only = cases & set(OTHER_YEARS_IN_NAME_ONLY)
    assert not cases & RUN_ON_OTHER_YEARS
    assert not moved & in_name_only
    text = _plain("docs/METHODOLOGY.md")
    same_years = len(cases - moved - in_name_only)
    assert f"which is also the window of {same_years} of the sources." in text
    assert f"and {len(moved)} cases use it to match their source." in text
    (last,) = in_name_only
    assert "The last one differs in name only:" in text
    assert f"has nothing in that year (`{last}`)." in text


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
    coverage = re.search(r"hold \*\*([\d.]+)% of its returns and ([\d.]+)% of its income\*\*", readme)
    assert coverage, "README's microdata coverage sentence is missing"
    assert float(coverage.group(1)) == vintages["microdata_returns_coverage_pct"]
    assert float(coverage.group(2)) == vintages["microdata_agi_coverage_pct"]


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


#: The table of comparisons in docs/METHODOLOGY.md, row by row.
METHODOLOGY_COMPARISONS = {
    "2017 law, full extension": "tcja_full_extension",
    "Corporate rate to 28%, on today's law": "corporate_28_current_law",
    "Corporate rate to 15%, on today's law": "corporate_15_current_law",
    "The 2025 law's write-off of equipment": "pl119_21_full_expensing",
    "2021 child credit, on 2021 law": "biden_ctc_2021",
    "2021 child credit, on today's law": "ctc_2021_current_law",
    "The American Family Act's monthly child credit": "tpc2026_american_family_act",
    "The Keep Your Pay Act": "tf2026_keep_your_pay_act",
    "Estate: the 2021 bill": "biden_estate_reform",
    "Repeal individual AMT, on today's law": "amt_repeal_current_law",
    "SS Donut Hole $250K": "ss_donut_250k",
    "Eliminate SS Cap": "ss_eliminate_cap",
    "SS Cap to 90%": "ss_cap_90_pct",
    "Repeal Corporate AMT": "repeal_corporate_amt",
    "Limit the employer health exclusion": "employer_health_limit_median",
    "Tax gains at death, no exemption": "gains_at_death_no_exemption",
    "2021 credit for workers without children, on today's law": "eitc_childless_2021_indexed",
    "Investment tax on active owners' profits": "expand_niit",
    "Carbon tax, $50 a ton": "carbon_tax_50",
    "Cap employer health at $50,000": "cap_employer_health",
    "Repeal the SALT cap, on today's law": "salt_cap_repeal_current_law",
    "Repeal the SALT cap, on a permanent $10,000 cap": "repeal_salt_cap",
    "2017 child credit, extended": "ctc_extension",
    "Extend the 2017 law's AMT relief": "extend_tcja_amt",
    "Eliminate mortgage deduction": "eliminate_mortgage",
    "2017 law, extended without the SALT cap": "tcja_no_salt_cap",
    "2017 law, tax rates only": "tcja_rates_only",
}


def test_the_methodologys_table_of_comparisons_is_todays(scorecard_rows) -> None:
    """The table is kept by hand. Four of its rows had figures of an earlier method."""
    rows = _methodology_rows("| Policy | Official Score | Model Score | Error | Status |")
    printed = {row[0].strip("*"): [cell.strip("*") for cell in row[1:4]] for row in rows}
    assert list(printed) == list(METHODOLOGY_COMPARISONS)
    for name, policy_id in METHODOLOGY_COMPARISONS.items():
        row = scorecard_rows[policy_id]
        official, model, gap = printed[name]
        assert _billions(official) == pytest.approx(row["official_10yr_billions"], abs=0.51), name
        assert _billions(model) == pytest.approx(row["model_10yr_billions"], abs=0.51), name
        assert gap == f"{row['abs_percent_difference']:.1f}%", name


#: The entries of "Known Systematic Biases" in docs/VALIDATION.md, and the comparisons each counts.
KNOWN_BIASES = {
    "AMT": ("extend_tcja_amt", "amt_repeal_current_law", "pl119_21_amt_exemption"),
    "Surtaxes on the highest incomes": (
        "jct2021_bbba_high_income_surcharge",
        "yale2025_agi_surtax_10pp",
        "tf2026_agi_surtax_5_10_12",
    ),
    "Gains at death": ("cbo_opt51_gains_at_death", "gains_at_death_no_exemption"),
    "Mortgage interest deduction": ("eliminate_mortgage",),
    "Estate tax with another exemption": (
        "extend_tcja_exemption",
        "biden_estate_reform",
        "pl119_21_estate_gift_exemption",
    ),
    "The 2017 tax law, worked out on tax returns": (
        "tcja_full_extension",
        "tcja_no_salt_cap",
        "tcja_rates_only",
    ),
    "Social Security taxes above the maximum": (
        "ss_cap_90_pct",
        "ss_donut_250k",
        "ss_eliminate_cap",
    ),
    "A new tax on all wages": (
        "cbo2023_opt15_new_payroll_1pct",
        "cbo2023_opt15_new_payroll_2pct",
        "cbo_opt61_new_payroll_tax_1pct",
        "cbo_opt61_new_payroll_tax_2pct",
    ),
}


def test_the_known_biases_are_todays(scorecard_rows) -> None:
    """The list is kept by hand. Two of its entries described an older method for a day."""
    section = _plain("docs/VALIDATION.md").split("## Known Systematic Biases", 1)[1]
    lists = section.split("### Close, and no evidence", 1)[0].split("### Underestimates", 1)[1]
    under, over = lists.split("### Overestimates", 1)
    printed = {
        name: (sign, int(low), int(high or low))
        for sign, part in ((-1, under), (1, over))
        for name, low, high in re.findall(r"\d\. ([^()]+?) \((\d+)%(?: to (\d+)%)?", part)
    }
    assert list(printed) == list(KNOWN_BIASES)
    for name, policy_ids in KNOWN_BIASES.items():
        gaps = [
            100
            * (
                scorecard_rows[row]["model_10yr_billions"]
                / scorecard_rows[row]["official_10yr_billions"]
                - 1
            )
            for row in policy_ids
        ]
        sign, low, high = printed[name]
        assert all(gap * sign > 0 for gap in gaps), (name, gaps)
        sizes = [round(abs(gap)) for gap in gaps]
        assert (min(sizes), max(sizes)) == (low, high), (name, gaps)

    close = section.split("### Close, and no evidence", 1)[1].split("---", 1)[0]
    for name, policy_id in (
        ("investment tax on active owners' profits", "expand_niit"),
        ("repeal of the corporate AMT", "repeal_corporate_amt"),
        ("the enhanced premium credits", "extend_enhanced_ptc"),
    ):
        row = scorecard_rows[policy_id]
        assert row["calibrated_to_target"], policy_id
        assert f"{name} ({row['abs_percent_difference']:.1f}%)" in close, policy_id


def test_the_counts_of_corrected_and_differing_targets_are_todays(scorecard_rows) -> None:
    """It read "6 of the 72" for months after rows had joined and records had changed."""
    rows = [
        row
        for row in scorecard_rows.values()
        if row["category"] != "Generic" and not row["target_retired"]
    ]
    differ = [row for row in rows if row["provenance"] == "line_item_differs"]
    corrected = [row for row in rows if row["policy_id"] in REVISED_POLICY_IDS]
    text = _plain("docs/VALIDATION.md")
    assert (
        f"{len(differ)} of the {len(rows)} rows of the specialized modules are set beside a "
        "figure for a slightly different policy"
    ) in text
    assert f"{len(corrected)} of the {len(rows)} targets have been corrected" in text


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
    assert len(checked) == 10, checked


def test_the_range_rules_quote_todays_gaps(scorecard_rows) -> None:
    text = _plain("docs/VALIDATION.md")
    inside = re.search(r"`pillar_two_adoption` reports ([\d.]+)% and sits inside its bounds", text)
    assert inside
    pillar_two = scorecard_rows["pillar_two_adoption"]
    assert pillar_two["within_published_range"] is True
    assert float(inside.group(1)) == pytest.approx(pillar_two["abs_percent_difference"], abs=0.051)
    for policy_id in ("trump_corporate_15", "reciprocal_tariffs"):
        outside = re.search(
            rf"`{policy_id}` sits \$([\d.]+)B outside its bounds and reports ([\d.]+)%", text
        )
        assert outside, policy_id
        row = scorecard_rows[policy_id]
        assert [float(value) for value in outside.groups()] == pytest.approx(
            [row["distance_to_published_range_billions"], row["abs_percent_difference"]], abs=0.051
        ), policy_id


def test_the_source_labels_are_counted_as_they_stand(scorecard_rows) -> None:
    """The table that says how many published figures were found in their documents."""
    from collections import Counter

    text = _plain("docs/VALIDATION.md")
    labels = ("line_item", "line_item_differs", "secondhand", "model_estimate", "unclassified")
    everywhere = Counter(row["provenance"] for row in scorecard_rows.values())
    beside = Counter(
        row["provenance"] for row in scorecard_rows.values() if row["category"] != "Generic"
    )
    assert f"| Live ({sum(beside.values())}) |" in text
    for label in labels:
        printed = re.search(rf"\| `{label}` \|(?: [^|]+\|){{5}} (\d+) \|", text)
        assert printed, label
        assert int(printed.group(1)) == beside[label], label
    assert f"labels read {' / '.join(str(everywhere[label]) for label in labels)}." in text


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
