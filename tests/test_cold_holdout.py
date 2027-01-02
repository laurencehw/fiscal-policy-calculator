"""Tests for the cold-holdout out-of-sample validation report."""

import statistics
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fiscal_model.validation import cached_default_scorecard  # noqa: E402
from scripts.cold_holdout import build_report, main  # noqa: E402


def test_report_has_two_tiers():
    report = build_report()
    assert "out_of_sample" in report
    assert "calibrated_reference" in report
    for tier in (report["out_of_sample"], report["calibrated_reference"]):
        assert "summary" in tier and "entries" in tier
        assert tier["summary"]["n"] == len(tier["entries"])


def test_out_of_sample_tier_is_genuinely_uncalibrated():
    """The out-of-sample tier must be non-empty and clearly less accurate than
    the rows tuned to the figure they are compared with — otherwise we have lost
    the prediction/calibration distinction the whole report exists to preserve."""
    report = build_report()
    oos = report["out_of_sample"]["summary"]
    cal = report["calibrated_reference"]["summary"]

    assert oos["n"] >= 3, "expected several genuine out-of-sample predictions"
    # Nine since the clean-energy credits left. Rows leave this set as their amounts are worked out.
    assert cal["n"] >= 5, "expected several rows tuned to their own figure"
    # A row tuned to its own target agrees by construction. One tuned to a figure
    # that has since been replaced shows the distance between two outside figures,
    # so it is left out here. If the rest ever converge with the holdout, one set
    # has leaked into the other and the framing is no longer honest.
    #
    # The two sets are compared by the typical row, which is the median, since
    # planning/lanes/REVIEW_older_projections.md. Five parts of the 2017 law, tuned as one
    # total and 7% to 22% from their own figures, made up most of the tuned mean then. They
    # are worked out from tax returns since planning/lanes/REVIEW_law_of_2017_from_returns.md,
    # which leaves five rows here today, and the means are compared again as well.
    older_figure = {
        e.policy_id
        for e in cached_default_scorecard().entries
        if e.set_from_older_figure
    }
    still_tuned = [
        e["abs_percent_error"]
        for e in report["calibrated_reference"]["entries"]
        if e["policy_id"] not in older_figure
    ]
    assert len(still_tuned) >= 5
    predicted = [e["abs_percent_error"] for e in report["out_of_sample"]["entries"]]
    assert statistics.median(predicted) > 2 * statistics.median(still_tuned)
    assert statistics.mean(predicted) > 2 * statistics.mean(still_tuned)


def test_each_tier_is_also_read_without_the_unpublished_comparison_figures():
    """Some rows compare with a figure no document prints for the policy.

    They stay in the tier that every record quotes, so the second reading has
    to name them, and it may leave out nothing else.
    """
    report = build_report()
    left_out = {}
    for tier, reading in (
        ("calibrated_reference", "calibrated_reference_published_targets"),
        ("uncalibrated_reconstruction", "uncalibrated_reconstruction_published_targets"),
    ):
        entries = report[tier]["entries"]
        kept = [e["abs_percent_error"] for e in entries if e["target_is_published"]]
        block = report[reading]
        left_out[tier] = block["left_out"]
        assert block["left_out"] == sorted(
            e["policy_id"] for e in entries if not e["target_is_published"]
        )
        assert block["summary"]["n"] == len(kept) == report[tier]["summary"]["n"] - len(
            block["left_out"]
        )
        assert abs(block["summary"]["mean_abs_error"] - sum(kept) / len(kept)) < 0.1
    assert left_out == {
        "calibrated_reference": [
            "cap_employer_health",
            "eliminate_step_up",
            "repeal_individual_amt",
        ],
        "uncalibrated_reconstruction": [
            "cap_charitable",
            "pillar_two_adoption",
            "repeal_ptc",
        ],
    }
    assert all(e["target_is_published"] for e in report["out_of_sample"]["entries"])


def test_entries_carry_provenance():
    report = build_report()
    for e in report["out_of_sample"]["entries"]:
        assert e["official_source"]
        assert e["policy_name"]
        assert isinstance(e["abs_percent_error"], (int, float))


def test_out_of_sample_tier_reports_both_accuracy_shares():
    """The headline is 'n cases, mean X%, Y/n within 15%, Z/n within 25%' —
    never a single 'validated within X%' number."""
    summary = build_report()["out_of_sample"]["summary"]
    for key in ("n", "mean_abs_error", "median_abs_error", "within_15pct", "within_25pct"):
        assert key in summary
    assert summary["within_15pct"] <= summary["within_25pct"] <= summary["n"]


def test_out_of_sample_battery_is_wide_enough_to_be_informative():
    """Phase A widened the honest tier from 4 friendly shapes to 9 cases
    spanning ordinary rates, AGI-inclusive surtaxes and capital gains; Phase B
    took it to 23 with the CBO options battery.

    ``top_rate_45`` used to be asserted here. Phase E retired it — its -$420B
    target appears in no TPC, CBO or JCT publication — so the assertion is
    inverted: a retired case must stay *out* of the battery, and the tier must
    still be wide enough to be informative without it. Lane R2 retired four
    more on the same rule, ``medicare_surcharge_2pp`` among them, which is why
    the surviving pair asserted below is a capital-gains row and an AGI surtax
    that each carry a published option."""
    report = build_report()
    ids = {e["policy_id"] for e in report["out_of_sample"]["entries"]}
    assert len(ids) >= 20
    assert {"biden_capital_gains_39", "cbo_opt46_agi_surtax_1pp_20k"} <= ids
    for retired in (
        "top_rate_45",
        "medicare_surcharge_2pp",
        "warren_ultramillionaire_surtax_3pp",
        "illustrative_top_rate_5pp",
        "illustrative_500k_2pp",
    ):
        assert retired not in ids


def test_poor_out_of_sample_cases_carry_a_documented_reason():
    """A >25% miss is kept in the honest tier, not tuned away — but it has to
    say why it misses, which is also what keeps strict readiness at 'warn'."""
    for entry in build_report()["out_of_sample"]["entries"]:
        if entry["abs_percent_error"] > 25.0:
            assert entry["known_limitations"], (
                f"{entry['policy_id']} misses by "
                f"{entry['abs_percent_error']}% with no known_limitations note"
            )


def test_guardrail_exit_codes():
    # A generous threshold passes; an impossible one fails.
    assert main(["--max-mean-error", "1000"]) == 0
    assert main(["--max-mean-error", "0"]) == 1


def test_within_25pct_floor_guardrail_exit_codes():
    n = build_report()["out_of_sample"]["summary"]["n"]
    assert main(["--min-within-25pct", "0"]) == 0
    assert main(["--min-within-25pct", str(n + 1)]) == 1


def test_json_mode_runs(capsys):
    assert main(["--json"]) == 0
    out = capsys.readouterr().out
    assert '"out_of_sample"' in out


def test_ordinary_income_base_flag():
    """The ordinary-income-base correction must (a) reduce the static base for a
    high-threshold income-tax rate increase, (b) be the dataclass default since
    the H1 base rule (2026-09-09), and (c) be the default for Generic validation
    via create_policy_from_score.

    Point (b) used to read the other way: the dataclass literal was ``False``
    while Tailor and the composer both said ordinary, so the same specification
    scored two different numbers depending on the surface. The AGI-inclusive
    base is now an explicit opt-in, which is what the surtax cases want and
    what this test spells out at each call.
    """
    from fiscal_model.policies import DEFAULT_ORDINARY_INCOME_BASE, PolicyType, TaxPolicy
    from fiscal_model.validation.cbo_scores import KNOWN_SCORES
    from fiscal_model.validation.core import create_policy_from_score

    def static(**kw):
        p = TaxPolicy(
            name="t", description="d", policy_type=PolicyType.INCOME_TAX,
            rate_change=0.026, affected_income_threshold=400_000, **kw
        )
        return p.estimate_static_revenue_effect(0.0, use_real_data=True)

    legacy = static(ordinary_income_base=False)
    corrected = static(ordinary_income_base=True)
    assert corrected < legacy  # cap gains excluded -> smaller ordinary base
    assert corrected > 0

    # The dataclass default is the shared constant, and it is the ordinary base.
    assert DEFAULT_ORDINARY_INCOME_BASE is True
    assert static() == corrected

    # Generic validation path defaults to ordinary-income base.
    score = KNOWN_SCORES["cbo_opt45_top4_brackets_2pp"]
    policy = create_policy_from_score(score)
    assert policy is not None
    assert policy.ordinary_income_base is True
    legacy_policy = create_policy_from_score(score, ordinary_income_base=False)
    assert legacy_policy is not None
    assert legacy_policy.ordinary_income_base is False

    # A rate level is a package of rate changes, and the flag reaches each one.
    level = KNOWN_SCORES["biden_high_income_tax"]
    assert all(p.ordinary_income_base for p in create_policy_from_score(level).policies)
    whole = create_policy_from_score(level, ordinary_income_base=False)
    assert not any(p.ordinary_income_base for p in whole.policies)


def test_all_brackets_uses_soi_not_effective_rate_heuristic():
    """threshold=0 must score via SOI taxable income, not baseline×Δrate/0.18."""
    from fiscal_model.policies import PolicyType, TaxPolicy

    policy = TaxPolicy(
        name="1pp all",
        description="uniform 1pp",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.01,
        affected_income_threshold=0,
        ordinary_income_base=True,
    )
    # Ridiculous baseline would dominate the old heuristic; SOI path ignores it.
    soi = policy.estimate_static_revenue_effect(50_000.0, use_real_data=True)
    heuristic = 50_000.0 * 1.0 * (0.01 / 0.18)
    assert soi > 0
    assert abs(soi - heuristic) / heuristic > 0.2


def test_the_two_base_report_repeats_the_battery_on_each_rows_own_base():
    """Until December 2026 it scored every row on one CBO edition and one decade."""
    from scripts.cold_holdout import build_report, income_rows_on_both_bases

    both = income_rows_on_both_bases()
    battery = {e["policy_id"]: e for e in build_report()["out_of_sample"]["entries"]}
    rows = {r["policy_id"]: r for r in both["entries"]}
    # Every income tax rate row is in it, including the one that sets a level. The
    # surcharge in steps is not, because it can only be a tax on all income.
    assert len(rows) == 15 and "biden_high_income_tax" in rows
    assert "jct2021_bbba_high_income_surcharge" in set(battery) - set(rows)
    for policy_id, row in rows.items():
        model = row[f"model_{row['compared_on']}"]
        assert model == pytest.approx(battery[policy_id]["model_10yr_billions"], abs=0.051), policy_id
    # Following the source's own base beats using either base for every row. One
    # row can still sit nearer its target on the other base, as Treasury's does.
    assert both["mean_err_as_compared"] < both["mean_err_without_gains"]
    assert both["mean_err_as_compared"] < both["mean_err_with_gains"]


# ---------------------------------------------------------------------------
# Per-class gate (HIGH_STAKES_ACCURACY.md section 3, process rule 4)
# ---------------------------------------------------------------------------


def _class_slugs() -> set[str]:
    from scripts.cold_holdout import POLICY_CLASS_LABELS

    return set(POLICY_CLASS_LABELS)


def test_every_out_of_sample_case_lands_in_a_named_class():
    """No row may fall through to ``unclassified``.

    The classification is derived from each case's own ``CBOScore`` record, so a
    row registered tomorrow is classified the moment it is registered. This is
    the coverage half of that promise: if a future record carries a
    ``policy_type`` the rules do not name, the per-class gate would silently
    stop covering it, which is the failure mode PR #119's coverage-grep test
    exists to prevent.
    """
    from scripts.cold_holdout import UNCLASSIFIED_CLASS, classify_policy

    report = build_report()
    unclassified = [
        e["policy_id"]
        for e in report["out_of_sample"]["entries"]
        if classify_policy(e["policy_id"]) == UNCLASSIFIED_CLASS
    ]
    assert not unclassified, f"out-of-sample rows with no policy class: {unclassified}"

    classes = report["out_of_sample"]["classes"]
    assert set(classes) <= _class_slugs()
    assert sum(c["n"] for c in classes.values()) == report["out_of_sample"]["summary"]["n"]


def test_the_class_block_reproduces_the_plans_nine_populations():
    """Section 2's table is eight classes; the shapes are pinned, the errors are not.

    Pinning *counts* rather than error figures is deliberate: a lane that moves
    a row's error should not have to edit this test, but a lane that silently
    re-partitions the tier should.
    """
    classes = build_report()["out_of_sample"]["classes"]
    assert set(classes) == _class_slugs()
    # Lane R2 retired four rows whose targets were in no publication and three
    # of them were AGI-inclusive surtaxes, taking that class to two. Lane R3
    # refilled the tier from CBO's other three *Options* volumes: 22 rows, and
    # seven of the eight classes now reach n >= 3.
    #
    # ``tax_expenditure`` was the eighth and stopped at **two**, which was a
    # finding rather than an omission: those four volumes contain exactly three
    # employment-based-health-insurance options with an income-tax-only
    # alternative, and the 2018 one *replaces the ACA excise tax*, so its target
    # is net of repealing a levy the expenditure module's baseline does not
    # contain. See planning/lanes/R3_tier1_battery.md section 2.2.
    # Lane REVIEW_congress_surtax added a fifth surtax, the 2021 surcharge, and lane
    # REVIEW_option_40_checks two designs of option 40 in CBO's December 2026 volume. Lane
    # REVIEW_carbon_tax added a ninth class with three designs of CBO's carbon tax, and
    # REVIEW_carbon_tax_older_volumes four more from the volumes of 2018, 2020 and 2022.
    assert classes["agi_inclusive_surtax"]["n"] == 5
    assert classes["capital_gains"]["n"] == 7
    assert classes["ordinary_rate_change"]["n"] == 11
    assert classes["corporate"]["n"] == 4
    assert classes["enacted_law_spending"]["n"] == 3
    assert classes["discretionary_spending"]["n"] == 5
    assert classes["payroll"]["n"] == 8
    assert classes["tax_expenditure"]["n"] == 4
    assert classes["carbon_tax"]["n"] == 7
    assert sum(c["n"] for c in classes.values()) == 54

    # The two Option 46 rows are AGI-stated (H2b read the column off CBO's own
    # sentence); the two Option 45 rows are ordinary-rate. If those ever swap,
    # the classification has stopped following the records.
    assert "cbo_opt46_agi_surtax_1pp_20k" in classes["agi_inclusive_surtax"]["policy_ids"]
    assert "cbo_opt45_all_rates_1pp" in classes["ordinary_rate_change"]["policy_ids"]
    # CBO's own Options alternatives are "discretionary"; the Phase D
    # enacted-law components are not, and the split is read off
    # ``cbo_options.runnable_score_ids()`` rather than a policy-id prefix.
    assert "iija_2021_discretionary" in classes["enacted_law_spending"]["policy_ids"]
    assert "cbo_opt42_nondefense_discretionary" in classes["discretionary_spending"]["policy_ids"]


def test_class_error_mass_sums_to_the_tier_mass():
    """Mass is summed on each row's *reported* (one-decimal) error.

    That is the convention every lane doc and the documents quote, and this keeps
    the block from drifting a tenth of a point away from the published record.
    """
    report = build_report()
    classes = report["out_of_sample"]["classes"]
    entry_mass = round(sum(e["abs_percent_error"] for e in report["out_of_sample"]["entries"]), 1)
    class_mass = round(sum(c["error_mass"] for c in classes.values()), 1)
    assert abs(class_mass - entry_mass) <= 0.05


def test_per_class_gate_passes_at_the_workflows_own_ceilings():
    """The per-class floor the workflow runs must exit 0 on this tree."""
    import re

    workflow = (PROJECT_ROOT / ".github" / "workflows" / "validation-dashboard.yml").read_text(
        encoding="utf-8"
    )
    slugs = _class_slugs()
    pairs = re.findall(r"\b([a-z_]+)=(\d+(?:\.\d+)?)\b", workflow)
    ceilings = [f"{slug}={value}" for slug, value in pairs if slug in slugs]
    assert len(ceilings) == 9, f"expected nine per-class ceilings in the workflow, got {ceilings}"
    assert main(["--max-class-mean-error", *ceilings]) == 0


def test_per_class_gate_fails_a_class_over_its_ceiling():
    assert main(["--max-class-mean-error", "corporate=0.1"]) == 1


def test_per_class_gate_fails_when_a_class_is_left_ungated():
    """A ceiling list covering only part of the battery must not pass.

    Otherwise a newly-registered row in an unlisted class escapes the floor and
    the gate quietly stops meaning what it says.
    """
    assert main(["--max-class-mean-error", "corporate=99"]) == 1


def test_per_class_gate_fails_on_a_class_that_does_not_exist():
    assert main(["--max-class-mean-error", "not_a_class=99"]) == 1


def test_per_class_gate_rejects_malformed_pairs():
    assert main(["--max-class-mean-error", "corporate"]) == 1
    assert main(["--max-class-mean-error", "corporate=lots"]) == 1
