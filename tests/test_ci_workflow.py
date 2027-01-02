"""
Contract tests for GitHub Actions workflow gates.
"""

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

WORKFLOWS_DIR = Path(__file__).resolve().parents[1] / ".github" / "workflows"
TESTS_WORKFLOW_PATH = WORKFLOWS_DIR / "tests.yml"
PUBLIC_HEALTH_WORKFLOW_PATH = WORKFLOWS_DIR / "public-app-health.yml"
VALIDATION_DASHBOARD_WORKFLOW_PATH = WORKFLOWS_DIR / "validation-dashboard.yml"
FRED_SEED_REFRESH_WORKFLOW_PATH = WORKFLOWS_DIR / "fred-seed-refresh.yml"


def test_readiness_ci_job_uses_strict_release_gate():
    workflow = TESTS_WORKFLOW_PATH.read_text(encoding="utf-8")

    assert "python scripts/check_readiness.py --strict" in workflow
    assert "python scripts/check_readiness.py\n" not in workflow
    assert "python scripts/check_readiness.py --json > readiness-report.json" in workflow


def test_smoke_job_runs_local_streamlit_boot_flow():
    workflow = TESTS_WORKFLOW_PATH.read_text(encoding="utf-8")

    assert "pytest tests/test_app_entrypoints.py tests/test_ui_controller_smoke.py -q" in workflow
    assert "python scripts/check_streamlit_boot.py --timeout 45" in workflow


def _lint_scope(path: Path) -> list[str]:
    """The folders and files that a text's one ``ruff check`` line names."""
    lines = [line.split() for line in path.read_text(encoding="utf-8").splitlines()]
    (words,) = [words for words in lines if words[:2] == ["ruff", "check"]]
    return [word for word in words[2:] if not word.startswith("--")]


def _python_files(*options: str) -> list[str]:
    command = ["git", "ls-files", *options, "--", "*.py"]
    listed = subprocess.run(command, cwd=PROJECT_ROOT, capture_output=True, text=True, check=True)
    return listed.stdout.splitlines()


def test_the_lint_reads_every_python_file():
    """It left out the pages once, and then ``fiscal_model/data/`` until December 2026.

    Ruff passes over a file that an ignore rule names, tracked or not, and a rule for raw
    data named that folder.
    """
    assert set(_lint_scope(TESTS_WORKFLOW_PATH)) == {path.split("/")[0] for path in _python_files()}
    assert _python_files("--cached", "--ignored", "--exclude-standard") == []

    # Pinned, not floating: an unpinned linter turns CI red on untouched code.
    assert "pip install 'ruff==0.15.8'" in TESTS_WORKFLOW_PATH.read_text(encoding="utf-8")


def test_the_documents_give_the_lint_that_ci_runs():
    for name in ("CLAUDE.md", "CONTRIBUTING.md", "README.md"):
        assert _lint_scope(PROJECT_ROOT / name) == _lint_scope(TESTS_WORKFLOW_PATH), name


def test_type_check_gate_is_blocking_and_full_pass_is_advisory():
    workflow = TESTS_WORKFLOW_PATH.read_text(encoding="utf-8")

    # The curated gate runs the allowlist and is NOT marked continue-on-error,
    # so it blocks the build on type regressions in the green core.
    assert "mypy $(grep -v '^#' mypy.gate.txt" in workflow
    # The full pass is advisory only.
    assert "mypy fiscal_model" in workflow
    assert "Type-check full pass (non-blocking)" in workflow


def test_mypy_gate_file_lists_only_existing_modules():
    gate_path = Path(__file__).resolve().parents[1] / "mypy.gate.txt"
    repo_root = gate_path.parent
    entries = [
        line.strip()
        for line in gate_path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert entries, "mypy gate allowlist should not be empty"
    for rel in entries:
        assert (repo_root / rel).is_file(), f"gate lists missing module: {rel}"


def test_public_app_health_workflow_uses_configurable_url_and_timeout():
    workflow = PUBLIC_HEALTH_WORKFLOW_PATH.read_text(encoding="utf-8")

    assert 'cron: "0 */6 * * *"' in workflow
    assert "FISCAL_POLICY_APP_URL:" in workflow
    assert "vars.FISCAL_POLICY_APP_URL" in workflow
    assert "python scripts/check_public_app.py --timeout 20" in workflow
    assert "python scripts/check_public_app.py --timeout 20 --json > public-app-health.json" in workflow
    assert "public-app-health-report" in workflow


def test_validation_dashboard_workflow_uploads_json_artifact():
    workflow = VALIDATION_DASHBOARD_WORKFLOW_PATH.read_text(encoding="utf-8")

    assert "python scripts/run_validation_dashboard.py --json > validation-dashboard.json" in workflow
    assert (
        "python scripts/run_validation_dashboard.py --augment-top-tail --json "
        "> validation-dashboard-augmented.json"
    ) in workflow
    assert "name: validation-dashboard" in workflow
    assert "path: |" in workflow
    assert "validation-dashboard-augmented.json" in workflow


def _cold_holdout_gate_lines(workflow: str) -> tuple[str, str]:
    """Return the (pooled, per-class) cold-holdout gate invocation lines."""
    # Invocations only: the step bodies start with ``python``. A comment that
    # names the script is documentation, not a gate.
    lines = [
        line
        for line in workflow.splitlines()
        if "cold_holdout.py" in line and line.strip().startswith("python ")
    ]
    assert len(lines) == 2, (
        "expected exactly two cold-holdout gate invocations: the pooled tier gate "
        f"and the per-class floor, got {lines}"
    )
    pooled = [line for line in lines if "--max-mean-error" in line]
    per_class = [line for line in lines if "--max-class-mean-error" in line]
    assert len(pooled) == 1 and len(per_class) == 1
    return pooled[0], per_class[0]


def test_validation_dashboard_workflow_gates_the_out_of_sample_tier():
    """The Generic tier is the only one that claims predictive skill; before
    Phase A it was the only one with no numeric ceiling in CI."""
    workflow = VALIDATION_DASHBOARD_WORKFLOW_PATH.read_text(encoding="utf-8")

    pooled, per_class = _cold_holdout_gate_lines(workflow)
    assert "--max-mean-error" in pooled
    assert "--min-within-25pct" in pooled
    # Both gates must be blocking: no `|| true`, no continue-on-error.
    assert "|| true" not in pooled
    assert "|| true" not in per_class


def test_cold_holdout_gate_thresholds_match_the_live_battery():
    """Thresholds are derived from the widened battery, not hand-set. If the
    battery moves enough to invalidate them, this test says so."""
    import re

    from scripts.cold_holdout import build_report

    workflow = VALIDATION_DASHBOARD_WORKFLOW_PATH.read_text(encoding="utf-8")
    gate, _ = _cold_holdout_gate_lines(workflow)
    max_mean = float(re.search(r"--max-mean-error\s+([\d.]+)", gate).group(1))
    min_within = int(re.search(r"--min-within-25pct\s+(\d+)", gate).group(1))

    summary = build_report()["out_of_sample"]["summary"]
    assert summary["mean_abs_error"] <= max_mean
    assert summary["within_25pct"] >= min_within
    # The ceiling should stay meaningful: no more than ~2x the live mean.
    assert max_mean <= summary["mean_abs_error"] * 2


def test_the_design_weighted_gate_is_derived_from_the_live_battery():
    """One weight per reform design: CBO reprices an option across editions and
    at 1 and 2 points, so the row-weighted mean counts a design several times."""
    import math
    import re

    from scripts.cold_holdout import build_report

    workflow = VALIDATION_DASHBOARD_WORKFLOW_PATH.read_text(encoding="utf-8")
    gate, _ = _cold_holdout_gate_lines(workflow)
    ceiling = float(re.search(r"--max-design-mean-error\s+([\d.]+)", gate).group(1))

    oos = build_report()["out_of_sample"]
    by_design = oos["by_design"]
    assert by_design["n"] < oos["summary"]["n"]
    assert sum(d["rows"] for d in by_design["designs"].values()) == oos["summary"]["n"]
    assert by_design["mean_abs_error"] <= ceiling
    # The workflow's own rule: ceil(mean x 1.25), rounded up to the nearest 5.
    derived = math.ceil(math.ceil(by_design["mean_abs_error"] * 1.25) / 5) * 5
    assert ceiling <= derived


def test_the_per_class_floor_gates_every_class_the_battery_contains():
    """``HIGH_STAKES_ACCURACY.md`` section 3, process rule 4.

    The pooled gate above cannot see one class regressing while the others carry
    the mean. This asserts three things the workflow must keep true: the eight
    classes of the plan's section 2 are all named, each ceiling is at or above
    that class's live mean, and none of them is loose enough to have stopped
    meaning anything (the same ~2x rule the pooled ceiling carries).
    """
    import re

    from scripts.cold_holdout import POLICY_CLASS_LABELS, build_report

    workflow = VALIDATION_DASHBOARD_WORKFLOW_PATH.read_text(encoding="utf-8")
    _, per_class_line = _cold_holdout_gate_lines(workflow)
    # The invocation continues across lines; read the whole step body.
    step = workflow.split("--max-class-mean-error", 1)[1].split("\n\n", 1)[0]
    ceilings = {
        slug: float(value)
        for slug, value in re.findall(r"\b([a-z_]+)=(\d+(?:\.\d+)?)\b", step)
        if slug in POLICY_CLASS_LABELS
    }
    assert per_class_line  # the flag is on its own step, not appended to the pooled one
    assert set(ceilings) == set(POLICY_CLASS_LABELS), (
        "every policy class must carry a ceiling, or a newly-registered row can "
        "land in an un-gated class"
    )

    classes = build_report()["out_of_sample"]["classes"]
    assert set(classes) <= set(ceilings)
    for slug, stats in classes.items():
        mean_err = stats["mean_abs_error"]
        assert mean_err <= ceilings[slug], f"{slug} is over its own CI ceiling"
        assert ceilings[slug] <= max(mean_err * 2, 2.0), (
            f"{slug}'s ceiling {ceilings[slug]} is more than twice its live mean "
            f"{mean_err} and has stopped meaning anything"
        )


def _per_class_ceilings(workflow: str) -> dict[str, float]:
    import re

    from scripts.cold_holdout import POLICY_CLASS_LABELS

    step = workflow.split("--max-class-mean-error", 1)[1].split("\n\n", 1)[0]
    return {
        slug: float(value)
        for slug, value in re.findall(r"\b([a-z_]+)=(\d+(?:\.\d+)?)\b", step)
        if slug in POLICY_CLASS_LABELS
    }


def test_no_gate_is_looser_than_the_workflow_rule_derives():
    """``HIGH_STAKES_ACCURACY.md`` process rule 3: re-derive by the workflow's own
    rule, **downward only**.

    The rule is not "set the gate to whatever the rule says". It is "tighten when
    the rule says tighter, and leave it alone when the rule says looser" — a gate
    that follows the battery in both directions ratchets open on exactly the
    regression it exists to catch. So the invariant is one-sided: **no threshold
    may be looser than its own derivation**.

    Wave C is the first time this bit. The pooled floor derives to
    ``within_25 - 1 = 21`` and stays at **22**, because PR #151 spent a case
    (``cbo_opt51_gains_at_death`` 20.3% -> 35.5%, a registered regression) while
    lowering the tier mean. The capital-gains ceiling derives to
    ``ceil(18.7 x 1.25) = 24`` and tightens from 26, in the same wave and from the
    same row moving.
    """
    import math
    import re

    from scripts.cold_holdout import build_report

    workflow = VALIDATION_DASHBOARD_WORKFLOW_PATH.read_text(encoding="utf-8")
    pooled, _ = _cold_holdout_gate_lines(workflow)
    max_mean = float(re.search(r"--max-mean-error\s+([\d.]+)", pooled).group(1))
    min_within = int(re.search(r"--min-within-25pct\s+(\d+)", pooled).group(1))

    report = build_report()["out_of_sample"]
    summary = report["summary"]

    # Pooled ceiling: ceil(mean x 1.25) rounded UP to the nearest 5.
    derived_ceiling = math.ceil(math.ceil(summary["mean_abs_error"] * 1.25) / 5) * 5
    assert max_mean <= derived_ceiling, (
        f"pooled ceiling {max_mean} is looser than the rule's {derived_ceiling}"
    )

    # Pooled floor: the rule derives within_25 - 1; the gate may sit above it
    # (Wave C leaves it at 22 against a derivation of 21) but never below, and
    # never above what the battery can actually meet.
    assert min_within >= summary["within_25pct"] - 1, (
        f"floor {min_within} is looser than the rule's {summary['within_25pct'] - 1}"
    )
    assert min_within <= summary["within_25pct"], (
        f"floor {min_within} exceeds the live count {summary['within_25pct']}"
    )

    # Per class: ceil(mean x 1.25), WITHOUT the pooled rule's round-up-to-5.
    ceilings = _per_class_ceilings(workflow)
    for slug, stats in report["classes"].items():
        derived = math.ceil(stats["mean_abs_error"] * 1.25)
        assert ceilings[slug] <= derived, (
            f"{slug}'s ceiling {ceilings[slug]} is looser than the rule's {derived} "
            f"on a live mean of {stats['mean_abs_error']}%"
        )


def test_the_capital_gains_ceiling_was_raised_by_the_owner():
    """Raised 18 -> 24 on 2026-12-30, on the same seven rows.

    The tax returns took the incomes that CBO projects for each year, and the class went
    from 16.6% to 18.6%. The rule of the other limits gives ``ceil(18.6 x 1.25) = 24``,
    and only the owner can loosen a limit.

    Wave C had brought this limit down from 26, which was derived from a 20.5% class
    mean. It is pinned rather than left to the one-sided test above because the class
    mean fell then while its **worst** row got 15 points worse — the case the per-class gate exists for and the pooled gate
    cannot see — so a later wave restoring 26 would be loosening a gate around a
    spread that widened.
    """
    workflow = VALIDATION_DASHBOARD_WORKFLOW_PATH.read_text(encoding="utf-8")
    # Lane R3 (PR #169) grew the class 4 -> 7 rows at 14.4%: ceil(14.4 x 1.25)
    # = 18, a tightening, taken. It held until the owner's decision.
    assert _per_class_ceilings(workflow)["capital_gains"] == 24
    assert "RAISED, 18 -> 24, by the owner's decision of 2026-12-30" in workflow
    assert "capital_gains         ceil(18.6 x 1.25) = 24, raised 18 -> 24" in workflow


def test_the_ordinary_rate_ceiling_was_raised_once_with_its_reason():
    """A ceiling that went up once without a new row, why, and that it came down again.

    A ceiling is re-derived as ``ceil(class mean x 1.25)`` and goes down only.
    This one has been 15 (R2), 20 (R3, a larger battery), 19 (B2a) and 12 (SSG).

    Lane ``REVIEW_income_class_split`` took the class 9.0% -> 12.6% on the same
    11 rows, so 12 no longer passed. All of that is ``biden_high_income_tax``,
    1.3% -> 38.8%: the near-match on record compared a change under today's law
    with a Treasury proposal scored under the law of early 2024. The lane had
    written down in advance that it would not raise the gate itself, so the
    question went to the owner, who chose 16 on 2026-12-22. The workflow's rule
    is that loosening "requires saying why in the PR", and the step comment is
    where a later reader will look, so the reason is checked for here.

    16 was what the rule gave and no more, so the next change that worsened the
    class would have been stopped again. The class went to 7.8% on 2026-12-28, when
    the rows of CBO's older volumes took the incomes CBO projected at the time, and
    to 6.0% when the income in each tax bracket came from CBO. The rule brought the
    ceiling down to 10 and then to 8, and to 7 when the returns behind the minimum tax
    took CBO's own incomes for each year.
    """
    workflow = VALIDATION_DASHBOARD_WORKFLOW_PATH.read_text(encoding="utf-8")
    assert _per_class_ceilings(workflow)["ordinary_rate_change"] == 7
    assert "ordinary_rate_change  ceil(5.6 x 1.25)  = 7, lowered 8 -> 7" in workflow
    assert "ordinary_rate_change  ceil(6.0 x 1.25)  = 8, lowered 10 -> 8" in workflow
    assert "ordinary_rate_change  ceil(7.8 x 1.25)  = 10, lowered 16 -> 10" in workflow
    assert "ordinary_rate_change  ceil(12.6 x 1.25) = 16, raised 12 -> 16" in workflow
    assert "by the owner's decision of 2026-12-22" in workflow
    assert "biden_high_income_tax" in workflow


def test_the_surtax_ceiling_came_down_again_with_the_response_of_middle_incomes():
    """Raised 7 -> 23 by the owner on 2026-12-27, for a gap that the next lane closed.

    The workflow said then that most of the gap was the response of wages at middle
    incomes and that the limit should come down with it. 15 is what the rule gives on
    the new average, so the raise cannot outlive its reason.
    """
    workflow = VALIDATION_DASHBOARD_WORKFLOW_PATH.read_text(encoding="utf-8")
    assert _per_class_ceilings(workflow)["agi_inclusive_surtax"] == 15
    assert "agi_inclusive_surtax  ceil(18.2 x 1.25) = 23, raised 7 -> 23" in workflow
    assert "agi_inclusive_surtax  ceil(11.6 x 1.25) = 15, lowered 23 -> 15" in workflow


def test_the_workflow_records_every_gate_re_derivation_including_the_null_ones():
    """A wave that re-derives a gate and finds it unchanged has to say so.

    The re-derivation is a judgement -- "the rule gives X, the gate says Y, and
    here is why Y stands" -- and a wave that leaves no trace is indistinguishable
    from a wave that never ran it. Wave F re-derived all ten thresholds and moved
    none: the pooled ceiling derived to itself and the pooled floor and the
    ``ordinary_rate_change`` ceiling would each have *loosened*, which the
    downward-only clause forbids.

    Pinned on the two figures a later reader needs to check the arithmetic
    against, rather than on prose that can be reworded.
    """
    workflow = VALIDATION_DASHBOARD_WORKFLOW_PATH.read_text(encoding="utf-8")
    assert "ceil(11.8 x 1.25) = 15" in workflow, (
        "the pooled ceiling's Wave F re-derivation is not recorded"
    )
    assert "ceil(13.85 x 1.25) = 18" in workflow, (
        "the ordinary_rate_change ceiling's Wave F re-derivation is not recorded"
    )
    # The corporate Outlook-vintage lane re-derived all ten and moved three:
    # the pooled ceiling and floor and the corporate class ceiling. The seven it
    # held have their null re-derivations recorded in the same step comment.
    assert "ceil(15.2 x 1.25) = 19" in workflow, (
        "the pooled ceiling's Outlook-vintage re-derivation is not recorded"
    )
    for null_derivation in (
        "ceil(7.2 x 1.25) = 9",
        "ceil(14.4 x 1.25) = 18",
        "ceil(4.64 x 1.25) = 6",
        "ceil(7.43 x 1.25) = 10",
        "ceil(15.3 x 1.25) = 20",
        "ceil(18.6 x 1.25) = 24",
        "ceil(7.1 x 1.25) = 9",
    ):
        assert null_derivation in workflow, (
            f"a null re-derivation is unrecorded: {null_derivation}"
        )


def test_the_corporate_ceiling_records_the_outlook_vintage_tightening():
    """90 was derived from 71.6%, and this file said why in as many words.

    R3 set the corporate ceiling at ``ceil(71.6 x 1.25) = 90`` and wrote the
    cause into the workflow: *"three of them CBO's 21% -> 22% on pre-2025
    vintages whose receipts base is back-extrapolated"*. The corporate
    Outlook-vintage lane closed exactly that -- each of the four rows now names
    the CBO Outlook its own *Options* volume was priced against -- so the class
    reads 40.3% and ``ceil(40.33 x 1.25) = 51``.

    Pinned rather than left to the one-sided invariant above because a ceiling
    set around a *named* cause must move when that cause is removed. 90 fails
    both invariants at a class mean of 40.33%: looser than the rule's 51, and
    more than twice the live mean.

    51 is still wide, and deliberately so. What is left under it is one
    quantity read four times -- the module reaches about 80.8% of the statutory
    base its receipts path implies where JCT reaches 53-57% -- and no vintage
    fix touches it, so a later pass must not read 90 -> 51 as the marginal-share
    gap closing.
    """
    workflow = VALIDATION_DASHBOARD_WORKFLOW_PATH.read_text(encoding="utf-8")
    assert "ceil(40.33 x 1.25) = 51" in workflow, (
        "the corporate ceiling's re-derivation arithmetic is not recorded"
    )


def test_the_corporate_ceiling_records_the_credit_factor_tightening():
    """51 was derived from 40.3%; the credit-factor lane took the class to 8.7%.

    ``ceil(8.72 x 1.25) = 11``. The factor is calibrated to Tax Foundation and
    PWBM, so the workflow has to say that the class it gates is a cross-house
    transfer test, not an independent one.
    """
    workflow = VALIDATION_DASHBOARD_WORKFLOW_PATH.read_text(encoding="utf-8")
    assert _per_class_ceilings(workflow)["corporate"] == 11
    assert "ceil(8.72 x 1.25) = 11" in workflow
    assert "CALIBRATED to Tax Foundation and" in workflow


def test_the_tax_expenditure_ceiling_records_lane_r1s_tightening():
    """17 was derived from 13.1%; the class reads 12.8% since lane R1.

    ``cbo_opt56_employer_health_income_only`` is the tier's only tax-expenditure
    row and it moved through a baseline *assumption* rather than a level -- the
    cap limit's chained-CPI proxy reads ``vintage_assumptions(...)["inflation"]``
    -- so the ceiling re-derives to ``ceil(12.8 x 1.25) = 16``.
    """
    workflow = VALIDATION_DASHBOARD_WORKFLOW_PATH.read_text(encoding="utf-8")
    assert "ceil(12.8 x 1.25) = 16, lowered 17 -> 16" in workflow
    # Lane R3 (PR #169) grew the class 1 -> 2 rows at 7.1%: ceil(7.1 x 1.25) = 9.
    assert "tax_expenditure ceil(7.1 x 1.25) = 9" in workflow


def test_the_class_of_carbon_taxes_has_a_limit_by_the_same_rule():
    workflow = VALIDATION_DASHBOARD_WORKFLOW_PATH.read_text(encoding="utf-8")
    assert _per_class_ceilings(workflow)["carbon_tax"] == 9
    assert "carbon_tax            ceil(7.2 x 1.25)  = 9" in workflow


def test_the_tax_expenditure_ceiling_was_raised_by_the_owner():
    """Raised 9 -> 20 on 2026-12-29, for one of two rows that joined on that day.

    CBO's option of December 2026 on itemized deductions has two versions. Both were
    registered before either was scored. One is 4.8% under CBO's figure and the other
    44.2%, and the class went from 7.1% to 15.8% with them. The rule of the other limits
    gives ``ceil(15.8 x 1.25) = 20``, and only the owner can loosen a limit. It came down
    to 19 the next day, when the class went to 15.0% on the same four rows, and to 18 on
    2027-01-01, when it went to 14.4%.
    """
    workflow = VALIDATION_DASHBOARD_WORKFLOW_PATH.read_text(encoding="utf-8")
    assert _per_class_ceilings(workflow)["tax_expenditure"] == 18
    assert "tax_expenditure       ceil(14.4 x 1.25) = 18, lowered 19 -> 18" in workflow
    assert "tax_expenditure       ceil(15.0 x 1.25) = 19, lowered 20 -> 19" in workflow
    assert "RAISED, 9 -> 20, by the owner's decision of 2026-12-29" in workflow
    assert "ceil(15.8 x 1.25) = 20, raised 9 -> 20" in workflow


def test_the_pooled_gate_records_the_battery_that_shrank():
    """20 / 22 -> 15 / 19 is a smaller battery, not a relaxed gate.

    Lane R2 withdrew four rows whose targets are in no publication and
    superseded a fifth onto CBO publication 58164's own option, so the tier went
    26 rows to 22. The ceiling followed the mean down by the rule. The floor is
    a *count*, and three of the four withdrawn rows were themselves inside 25%,
    so the live count fell to 19 and a floor of 22 could not be met at all --
    while the *share* within 25% rose 84.6% -> 86.4%. The workflow comment has
    to carry that history, or the pair reads as a relaxation to anyone who finds
    it later.
    """
    workflow = VALIDATION_DASHBOARD_WORKFLOW_PATH.read_text(encoding="utf-8")
    # Lane R3 (PR #169) then grew the battery 22 -> 44 (mean 18.0%, 35 within
    # 25%): ceiling ceil(18.0 x 1.25) = 23 -> nearest 5 = 25; floor 35 - 1 = 34.
    # The growth case is the one the rule re-derives upward, by design.
    #
    # The corporate Outlook-vintage lane then tightened BOTH on the SAME 44-row
    # battery -- no row registered, superseded, retired or reclassified -- by
    # giving three corporate rows the receipts path their own targets were
    # priced on: mean 18.0% -> 15.2%, within-25 35 -> 36.
    #   ceiling  ceil(15.2 x 1.25) = 19 -> nearest 5 = 20. Lowered 25 -> 20.
    #   floor    36 - 1 = 35. Raised 34 -> 35.
    # The corporate credit-factor lane (BET2) then took within-25 36 -> 39 on
    # the same 44 rows, by moving the four corporate rows only:
    #   floor    39 - 1 = 38. Raised 35 -> 38.
    # Lane SSG then took the same 44 rows to 10.6% and 40 within 25%:
    #   ceiling  ceil(10.6 x 1.25) = 14 -> nearest 5 = 15. Lowered 20 -> 15.
    #   floor    40 - 1 = 39. Raised 38 -> 39.
    # Lane REVIEW-CG-scope then took within-25 40 -> 41:
    #   floor    41 - 1 = 40. Raised 39 -> 40.
    # Lane REVIEW_income_tax_timing then took it 40 -> 39, and the owner chose to
    # lower the floor by the same rule (2026-12-27):
    #   floor    39 - 1 = 38. Lowered 40 -> 38.
    # Lane REVIEW_older_projections then took it 39 -> 42 on the same 45 rows:
    #   floor    42 - 1 = 41. Raised 38 -> 41.
    # Lane REVIEW_income_above_threshold then took the mean 8.3% -> 7.9%:
    #   ceiling  ceil(7.9 x 1.25) = 10 -> nearest 5 = 10. Lowered 15 -> 10.
    # Lane REVIEW_option_40_checks then added two rows, one of them within 25%:
    #   floor    43 - 1 = 42. Raised 41 -> 42.
    # Lane REVIEW_carbon_tax then added three rows, all within 25%:
    #   floor    45 - 1 = 44. Raised 42 -> 44.
    # Lane REVIEW_carbon_tax_older_volumes then added four rows, all within 25%:
    #   floor    49 - 1 = 48. Raised 44 -> 48.
    assert "floor    49 - 1 = 48. Raised 44 -> 48" in workflow
    assert "--max-mean-error 10 --min-within-25pct 48" in workflow
    assert "floor    45 - 1 = 44. Raised 42 -> 44" in workflow
    assert "floor    43 - 1 = 42. Raised 41 -> 42" in workflow
    assert "ceiling  ceil(7.9 x 1.25) = 10 -> nearest 5 = 10. Lowered 15 -> 10" in workflow
    assert "floor    42 - 1 = 41. Raised 38 -> 41" in workflow
    assert "floor    39 - 1 = 38. Lowered 40 -> 38" in workflow
    assert "FLOOR LOWERED, 40 -> 38, by the owner's decision of 2026-12-27" in workflow
    assert "cbo2021_opt1_top4_brackets_1pp" in workflow
    assert "86.4%" in workflow, "the within-25 share must be recorded beside the count"
    assert "shrinking battery" in workflow


def test_fred_seed_refresh_workflow_opens_seed_refresh_pr():
    workflow = FRED_SEED_REFRESH_WORKFLOW_PATH.read_text(encoding="utf-8")

    assert 'cron: "0 10 1 * *"' in workflow
    assert "FRED_API_KEY: ${{ secrets.FRED_API_KEY }}" in workflow
    assert "python scripts/refresh_fred_seed.py --observations 8" in workflow
    assert "python scripts/check_readiness.py --strict" in workflow
    assert "tests/test_refresh_fred_seed_script.py" in workflow
    assert "peter-evans/create-pull-request" in workflow
    assert "fiscal_model/data_files/fred_seed.json" in workflow
