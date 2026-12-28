#!/usr/bin/env python3
"""
Cold-holdout report: the model's genuine out-of-sample accuracy.

The headline validation table mixes two epistemically different things:

* **Calibrated reference models** (TCJA, Corporate, Estate, Credits, AMT, …):
  specialized modules whose parameters are tuned so their components reproduce
  the published CBO/JCT/Treasury decomposition. Low error is expected *by
  construction* — they are transparent reconstructions of official scores, not
  independent confirmations of the model's predictive power.

* **Uncalibrated predictions** (the "Generic" runner): policies scored purely
  bottom-up from IRS SOI filer counts and incomes via raw rate/threshold
  auto-population, with **no fitting to the official target**. This is the only
  tier that measures genuine out-of-sample accuracy.

* **Uncalibrated module reconstructions** (Phase E: the international, trade,
  pharma, enforcement and climate runners; Phase D: the P.L. 119-21 JCT line
  items): targets carrying an official figure whose module holds no constant
  fitted to it. Reported as their own tier — neither a calibration reference
  nor a bottom-up SOI prediction. Provenance is reported alongside, because a
  handful of those targets are themselves model estimates rather than
  published scores, while the P.L. 119-21 block is the only one whose targets
  are individual rows of a published table.

This script runs the live scorecard and reports the tiers separately, so
the genuine prediction error is stated plainly (and never goes stale in the
docs). ``scripts/build_current_evidence.py`` takes the figures that the README,
``CLAUDE.md`` and ``docs/VALIDATION.md`` print from here.

Usage:
    python scripts/cold_holdout.py
    python scripts/cold_holdout.py --json
    python scripts/cold_holdout.py --max-mean-error 60 --min-within-25pct 5  # CI gate
    python scripts/cold_holdout.py --max-class-mean-error corporate=56 ...   # per-class floor
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fiscal_model.validation.credibility import class_design_summary  # noqa: E402
from fiscal_model.validation.current_evidence import reform_design  # noqa: E402
from fiscal_model.validation.policy_classes import (  # noqa: E402, F401
    POLICY_CLASS_LABELS,
    UNCLASSIFIED_CLASS,  # re-exported: tests/test_cold_holdout.py imports it here
    classify_policy,
)
from fiscal_model.validation.preregistered import live_cases  # noqa: E402
from fiscal_model.validation.scorecard import (  # noqa: E402
    ERROR_WHEN_LAST_TESTED,
    ERROR_WHEN_WITHDRAWN,
    GENERIC_CATEGORY,
    cached_default_scorecard,
)

#: The scorecard's own name for the out-of-sample tier. Aliased rather than
#: re-spelled so a rename of the tier cannot silently split this report in two.
UNCALIBRATED_CATEGORY = GENERIC_CATEGORY

# --------------------------------------------------------------------------
# Policy classes
# --------------------------------------------------------------------------
# ``planning/HIGH_STAKES_ACCURACY.md`` §2 reports Tier 1 as eight populations
# rather than one, because the pooled mean cannot see a class regressing while
# the mean improves -- which is exactly what happened to
# ``medicare_surcharge_2pp`` in Wave 7, and again to
# ``warren_ultramillionaire_surtax_3pp`` in Wave B. §3 process rule 4 asks for a
# per-class floor in CI, so the classification has to live in the tree rather
# than in a lane's spreadsheet.
#
# It lives in ``fiscal_model/validation/policy_classes.py`` rather than here,
# because Wave C's H4 puts the same eight classes behind the accuracy band the
# app prints and a Streamlit surface may not import a script to ask a routing
# question. The rules are unchanged and the module documents them: the class is
# **derived from each case's own ``CBOScore`` record**, never from a
# hand-maintained list of policy ids, so a row registered tomorrow is classified
# the moment it is registered and cannot quietly escape the gate. That module
# also carries ``classify_policy_object``, the same vocabulary for a live policy,
# which is deliberately *not* a ``policy_type`` lookup -- see its docstring for
# the four modules whose ``policy_type`` does not describe the reform they price.
#
# Re-exported here so ``scripts.cold_holdout.classify_policy`` keeps working for
# ``tests/test_cold_holdout.py`` and for anyone reading the CLI's own namespace.
__all_class_names__ = ("POLICY_CLASS_LABELS", "UNCLASSIFIED_CLASS", "classify_policy")


def build_report() -> dict:
    """Partition the live scorecard into uncalibrated vs calibrated tiers.

    The scorecard is the process's cached one, because the dashboard and the tests
    build this report many times and each fresh scorecard takes about 25 seconds.
    """
    summary = cached_default_scorecard()

    registered = live_cases()

    def _entry_dict(e) -> dict:
        row = {
            "policy_id": e.policy_id,
            "policy_name": e.policy_name,
            "official_10yr_billions": round(e.official_10yr_billions, 1),
            "model_10yr_billions": round(e.model_10yr_billions, 1),
            "abs_percent_error": round(e.abs_percent_difference, 1),
            "direction_match": e.direction_match,
            "official_source": e.official_source,
            "benchmark_date": e.benchmark_date,
            "provenance": getattr(e, "provenance", "unclassified"),
            "target_is_published": e.target_is_published,
            "calibrated_to_target": getattr(e, "calibrated_to_target", True),
            "carried_from_published": getattr(e, "carried_from_published", False),
            "target_retired": getattr(e, "target_retired", False),
            "known_limitations": list(e.known_limitations),
        }
        case = registered.get(e.policy_id)
        if case is not None:
            row["preregistered"] = {
                "case_id": case.case_id,
                "source_baseline_vintage": case.source_baseline_vintage,
                "entered_commit": case.entered_commit,
                "entered_date": case.entered_date,
                "first_scoring_run_commit": case.first_scoring_run_commit,
            }
        return row

    uncal = [e for e in summary.entries if e.category == UNCALIBRATED_CATEGORY]
    specialized = [e for e in summary.entries if e.category != UNCALIBRATED_CATEGORY]
    # The specialized rows are two tiers. A row whose amount was set from an
    # existing figure for the policy belongs to the calibrated reference set: it
    # agrees, or misses, because of that figure. Every other row's amount is
    # worked out from data or published inputs, so folding the two together would
    # misdescribe both.
    cal = [e for e in specialized if getattr(e, "calibrated_to_target", True)]
    # A row whose target the ledger has *withdrawn* is neither fitted nor a
    # reconstruction: there is no published figure it reconstructs, so its
    # error measures nothing and belongs in no tier mean. It is not deleted —
    # it gets its own block below, and ``uncalibrated_reconstruction_retired_
    # held_in_place`` reports the reconstruction tier with these rows folded
    # back at the error they carried when they were withdrawn, so a mean that
    # fell because a row left is readable as such.
    retired = [e for e in specialized if getattr(e, "target_retired", False)]
    recon = [
        e
        for e in specialized
        if not getattr(e, "calibrated_to_target", True)
        and not getattr(e, "target_retired", False)
    ]

    # The withdrawn rows at the error each had on the day it was withdrawn. Their
    # live gap keeps moving with their module and is printed row by row.
    at_withdrawal = [
        SimpleNamespace(
            policy_id=e.policy_id,
            abs_percent_difference=ERROR_WHEN_WITHDRAWN.get(
                e.policy_id, e.abs_percent_difference
            ),
            provenance=getattr(e, "provenance", "unclassified"),
        )
        for e in retired
    ]

    # Rows that left the reconstruction tier because their amount came from an
    # existing figure for the policy, at the error each had when it was last
    # counted there.
    last_tested = [
        SimpleNamespace(
            policy_id=e.policy_id,
            abs_percent_difference=ERROR_WHEN_LAST_TESTED[e.policy_id],
            provenance=getattr(e, "provenance", "unclassified"),
        )
        for e in cal
        if e.policy_id in ERROR_WHEN_LAST_TESTED
    ]

    def _agg(entries) -> dict:
        if not entries:
            return {
                "n": 0,
                "mean_abs_error": 0.0,
                "median_abs_error": 0.0,
                "within_15pct": 0,
                "within_25pct": 0,
                "model_estimate_targets": 0,
            }
        errs = sorted(e.abs_percent_difference for e in entries)
        mid = len(errs) // 2
        median = errs[mid] if len(errs) % 2 else (errs[mid - 1] + errs[mid]) / 2
        return {
            "n": len(errs),
            "mean_abs_error": round(sum(errs) / len(errs), 1),
            "median_abs_error": round(median, 1),
            "within_15pct": sum(1 for e in errs if e <= 15.0),
            "within_25pct": sum(1 for e in errs if e <= 25.0),
            # Not every target in a tier is a published score. Carrying the
            # count here stops the human summary from claiming more provenance
            # than the tier actually has.
            "model_estimate_targets": sum(
                1
                for e in entries
                if getattr(e, "provenance", "unclassified") == "model_estimate"
            ),
        }

    def _published_targets(entries) -> dict:
        """The same tier over the rows whose comparison figure a document prints."""
        return {
            "summary": _agg([e for e in entries if e.target_is_published]),
            "left_out": sorted(e.policy_id for e in entries if not e.target_is_published),
        }

    def _classes(entries) -> dict:
        """Tier 1 by ``planning/HIGH_STAKES_ACCURACY.md`` §2's eight classes.

        Reported alongside the pooled summary, never instead of it: the tier is
        eight populations and the pooled mean cannot see one of them regressing
        while the others carry it.
        """
        buckets: dict[str, list] = {}
        for entry in entries:
            buckets.setdefault(classify_policy(entry.policy_id), []).append(entry)
        out = {}
        for slug, rows in buckets.items():
            # Aggregated on each row's error **as reported** -- rounded to one
            # decimal, the figure ``entries`` above carries and the figure every
            # lane doc and the documents quote. Summing the unrounded errors instead
            # would put this block a tenth of a point away from the published
            # record on every class, for no gain in accuracy. Averages of rounded
            # figures can fall on a rounding edge, so they are added with ``fsum``,
            # which gives the same total on every Python version.
            errs = sorted(round(e.abs_percent_difference, 1) for e in rows)
            mid = len(errs) // 2
            median = errs[mid] if len(errs) % 2 else (errs[mid - 1] + errs[mid]) / 2
            designs = class_design_summary(
                [(e.policy_id, float(e.official_10yr_billions)) for e in rows]
            )
            out[slug] = {
                "label": POLICY_CLASS_LABELS.get(slug, slug),
                "n": len(errs),
                "mean_abs_error": round(math.fsum(errs) / len(errs), 1),
                "median_abs_error": round(median, 1),
                "error_mass": round(math.fsum(errs), 1),
                "within_15pct": sum(1 for e in errs if e <= 15.0),
                "within_25pct": sum(1 for e in errs if e <= 25.0),
                "policy_ids": sorted(e.policy_id for e in rows),
                **designs,
            }
        return out

    def _designs(entries) -> dict:
        """Tier 1 with one weight per reform design.

        CBO prices the same option in several *Options* editions and at one and
        two points, and those rows miss by about the same share, so the 44 rows
        are fewer independent tests than they look. Each design's error is the
        mean of its rows; the tier figure is the mean over designs. Reported
        beside the row-weighted summary, never instead of it.
        """
        buckets: dict[str, list[float]] = {}
        for entry in entries:
            buckets.setdefault(reform_design(entry.policy_id), []).append(
                round(entry.abs_percent_difference, 1)
            )
        per_design = {
            design: math.fsum(errs) / len(errs) for design, errs in buckets.items()
        }
        errs = sorted(per_design.values())
        if not errs:
            return {"n": 0, "mean_abs_error": 0.0, "median_abs_error": 0.0,
                    "within_15pct": 0, "within_25pct": 0, "designs": {}}
        mid = len(errs) // 2
        median = errs[mid] if len(errs) % 2 else (errs[mid - 1] + errs[mid]) / 2
        return {
            "n": len(errs),
            "mean_abs_error": round(math.fsum(errs) / len(errs), 1),
            "median_abs_error": round(median, 1),
            "within_15pct": sum(1 for e in errs if e <= 15.0),
            "within_25pct": sum(1 for e in errs if e <= 25.0),
            "designs": {
                design: {"rows": len(buckets[design]), "mean_abs_error": round(err, 1)}
                for design, err in sorted(per_design.items())
            },
        }

    # The corporate class is calibrated to two houses outside the scorecard
    # (``planning/lanes/BET2_corporate_credit_factor.md``): Tax Foundation and
    # PWBM set the marginal credit factor, the four JCT rows are held out. That
    # makes the class a cross-house transfer test rather than an independent
    # one, so the pooled figure is also printed without the factor. The derived
    # rate channel is linear in the factor (the IRC §6655 phase reads a ratio of
    # two bases, in which it cancels), so dividing each corporate row's model
    # figure by it recovers the mechanical score exactly.
    from fiscal_model.corporate import marginal_credit_factor

    factor = marginal_credit_factor()

    def _without_credit_factor(entry):
        if classify_policy(entry.policy_id) != "corporate":
            return entry
        official = entry.official_10yr_billions
        model = entry.model_10yr_billions / factor
        err = abs((model - official) / official * 100.0) if official else 0.0
        return SimpleNamespace(
            policy_id=entry.policy_id,
            abs_percent_difference=err,
            provenance=getattr(entry, "provenance", "unclassified"),
        )

    uncal_without = [_without_credit_factor(e) for e in uncal]

    return {
        "out_of_sample": {
            "summary": _agg(uncal),
            "summary_without_corporate_credit_factor": _agg(uncal_without),
            "corporate_credit_factor": round(factor, 4),
            "classes": _classes(uncal),
            "by_design": _designs(uncal),
            "entries": [_entry_dict(e) for e in sorted(uncal, key=lambda x: x.abs_percent_difference)],
        },
        "calibrated_reference": {
            "summary": _agg(cal),
            "entries": [_entry_dict(e) for e in sorted(cal, key=lambda x: x.abs_percent_difference)],
        },
        "uncalibrated_reconstruction": {
            "summary": _agg(recon),
            "entries": [
                _entry_dict(e)
                for e in sorted(recon, key=lambda x: x.abs_percent_difference)
            ],
        },
        # The two blocks that make a withdrawal visible. The first is what was
        # withdrawn: the summary has the error each row carried then, and the
        # entries have what each one reads today. The second is the
        # reconstruction tier with those rows put back, so "the tier improved"
        # can never be a consequence of retiring rows without the arithmetic
        # being on the same page.
        "retired_targets": {
            "summary": _agg(at_withdrawal),
            "entries": [
                _entry_dict(e)
                for e in sorted(retired, key=lambda x: x.abs_percent_difference)
            ],
        },
        "uncalibrated_reconstruction_retired_held_in_place": {
            "summary": _agg(recon + at_withdrawal),
        },
        # The same courtesy for rows that stopped counting as tests: their
        # module repeats a published amount, or their amount was set by hand to
        # reach a figure for the policy.
        "uncalibrated_reconstruction_carried_put_back": {
            "summary": _agg(recon + last_tested),
            "policy_ids": sorted(e.policy_id for e in last_tested),
        },
        # Some rows compare with a figure no document prints for the policy.
        # They stay in the two tiers above, which is what every record quotes;
        # these read each tier without them.
        "calibrated_reference_published_targets": _published_targets(cal),
        "uncalibrated_reconstruction_published_targets": _published_targets(recon),
        # A few rows miss by more than their whole figure and carry a large part of
        # the average. They count like every other row. This says which they are and
        # what the average is without them, so it is not read as a fault everywhere.
        "uncalibrated_reconstruction_over_100pct": {
            "rows": [
                {
                    "policy_id": e.policy_id,
                    "abs_percent_error": round(e.abs_percent_difference, 1),
                }
                for e in sorted(recon, key=lambda x: -x.abs_percent_difference)
                if e.abs_percent_difference > 100.0
            ],
            "without_them": _agg([e for e in recon if e.abs_percent_difference <= 100.0]),
        },
    }


def income_rows_on_both_bases() -> dict:
    """Each income tax rate row, with gains and dividends in its base and without them.

    A change in the ordinary rates does not reach long-term gains and qualified
    dividends, and a surtax on all income does. Every row is compared on the
    base its own source implies (``CBOScore.agi_inclusive_base``); this report
    prices both, so a reader can see what the choice is worth. Both runs use
    the CBO edition and the ten years the row itself is scored on, so the
    column a row is compared on repeats its figure in the battery.
    """
    from fiscal_model.validation.cbo_scores import KNOWN_SCORES, validation_shape
    from fiscal_model.validation.core import (
        _resolve_vintage,
        _resolve_window_start,
        build_scorer_for_vintage,
        create_policy_from_score,
        score_built_policy,
    )

    scorers: dict = {}
    rows = []
    for e in build_report()["out_of_sample"]["entries"]:
        score = KNOWN_SCORES.get(e["policy_id"])
        # Only the income tax rate shapes have two bases to choose between.
        if score is None or validation_shape(score) not in ("ordinary_rate", "rate_level"):
            continue
        # A surtax in steps is a tax on all income, and has no other base to try.
        if score.further_surtax_steps:
            continue
        with_gains = create_policy_from_score(score, ordinary_income_base=False)
        without_gains = create_policy_from_score(score, ordinary_income_base=True)
        if with_gains is None or without_gains is None:
            continue
        key = (_resolve_vintage(score), _resolve_window_start(score))
        if key not in scorers:
            scorers[key] = build_scorer_for_vintage(key[0], start_year=key[1])

        official = e["official_10yr_billions"]
        row = {
            "policy_id": e["policy_id"],
            "policy_name": e["policy_name"],
            "official_10yr_billions": official,
            "compared_on": "with_gains" if score.agi_inclusive_base else "without_gains",
        }
        for column, policy in (("with_gains", with_gains), ("without_gains", without_gains)):
            model = score_built_policy(scorers[key], policy).total_10_year_cost
            row[f"model_{column}"] = round(model, 1)
            row[f"err_{column}"] = (
                round(abs((model - official) / official * 100), 1) if official else 0.0
            )
        rows.append(row)

    def _mean(errors: list[float]) -> float:
        return round(math.fsum(errors) / len(errors), 1) if errors else 0.0

    return {
        "entries": rows,
        "mean_err_with_gains": _mean([r["err_with_gains"] for r in rows]),
        "mean_err_without_gains": _mean([r["err_without_gains"] for r in rows]),
        "mean_err_as_compared": _mean([r[f"err_{r['compared_on']}"] for r in rows]),
    }


def _print_human(report: dict) -> None:
    oos = report["out_of_sample"]
    cal = report["calibrated_reference"]

    print("=" * 72)
    print("COLD HOLDOUT - genuine out-of-sample accuracy (uncalibrated predictions)")
    print("=" * 72)
    s = oos["summary"]
    print(
        f"  {s['n']} out-of-sample cases, mean abs error {s['mean_abs_error']}%, "
        f"{s['within_15pct']}/{s['n']} within 15%, "
        f"{s['within_25pct']}/{s['n']} within 25%.\n"
        f"  Scored bottom-up from IRS SOI with no target fitting; every case is "
        f"pre-registered in\n  fiscal_model/validation/preregistered.py. "
        f"Median abs error: {s['median_abs_error']}%."
    )
    w = oos.get("summary_without_corporate_credit_factor")
    if w is not None:
        print(
            f"  The corporate class is calibrated to Tax Foundation and PWBM (credit "
            f"factor {oos['corporate_credit_factor']}),\n  so it is a cross-house "
            f"transfer test, not an independent one. Without that factor:\n"
            f"  mean abs error {w['mean_abs_error']}%, {w['within_15pct']}/{w['n']} "
            f"within 15%, {w['within_25pct']}/{w['n']} within 25%."
        )
    d = oos.get("by_design")
    if d and d["n"]:
        print(
            f"  One weight per reform design ({d['n']} designs, since CBO reprices "
            f"the same option across\n  editions and at 1 and 2 points): mean abs "
            f"error {d['mean_abs_error']}%, median {d['median_abs_error']}%,\n"
            f"  {d['within_15pct']}/{d['n']} within 15%, "
            f"{d['within_25pct']}/{d['n']} within 25%."
        )
    print()
    print(f"  {'Policy':<34}{'Official':>10}{'Model':>10}{'Err':>7}  Source")
    print("  " + "-" * 70)
    for e in oos["entries"]:
        print(
            f"  {e['policy_name'][:33]:<34}"
            f"{e['official_10yr_billions']:>+10.0f}"
            f"{e['model_10yr_billions']:>+10.0f}"
            f"{e['abs_percent_error']:>6.0f}%  {e['official_source']}"
        )

    classes = oos.get("classes") or {}
    if classes:
        print()
        print("  By policy class (HIGH_STAKES_ACCURACY.md section 2) - the tier is")
        print("  eight populations, and the pooled mean above cannot see one of")
        print("  them regressing while the others carry it:")
        print()
        print(f"  {'Class':<24}{'n':>4}{'mean':>8}{'median':>8}{'mass':>8}{'w/in 15':>9}")
        print("  " + "-" * 60)
        for slug in sorted(classes, key=lambda k: -classes[k]["error_mass"]):
            c = classes[slug]
            print(
                f"  {c['label'][:23]:<24}{c['n']:>4}{c['mean_abs_error']:>7.1f}%"
                f"{c['median_abs_error']:>7.1f}%{c['error_mass']:>8.1f}"
                f"{str(c['within_15pct']) + '/' + str(c['n']):>9}"
            )

    print()
    print("-" * 72)
    print("CALIBRATED REFERENCE MODELS (amount set from an existing figure)")
    print("-" * 72)
    c = cal["summary"]
    print(
        f"  {c['n']} policies | mean abs error {c['mean_abs_error']}% | "
        f"within 15%: {c['within_15pct']}/{c['n']} | "
        f"within 25%: {c['within_25pct']}/{c['n']}"
    )
    print(
        "  These repeat an amount an agency published, or were set by hand to reach\n"
        "  an existing figure for the policy, today's or an older one; they are not\n"
        "  evidence of predictive accuracy."
    )
    repeated = sum(1 for e in cal["entries"] if e.get("carried_from_published"))
    if repeated:
        print(
            f"  {repeated} of them repeat published amounts, most of them for the"
            " 2017 tax law."
        )
    model_est = c.get("model_estimate_targets", 0)
    if model_est:
        print(
            f"  {c['n'] - model_est} of them reproduce a published CBO/JCT/Treasury"
            " decomposition. The\n"
            f"  other {model_est} are fitted to a target that is itself a model"
            " estimate\n  (provenance = model_estimate), so those measure internal"
            " consistency only."
        )

    _print_published_targets(report["calibrated_reference_published_targets"])

    reconstruction = report.get("uncalibrated_reconstruction")
    if reconstruction and reconstruction["summary"]["n"]:
        r = reconstruction["summary"]
        print()
        print("-" * 72)
        print("UNCALIBRATED MODULE RECONSTRUCTIONS (target not fitted to)")
        print("-" * 72)
        print(
            f"  {r['n']} policies | mean abs error {r['mean_abs_error']}% | "
            f"within 15%: {r['within_15pct']}/{r['n']} | "
            f"within 25%: {r['within_25pct']}/{r['n']}"
        )
        print(
            "  Modules that work the amount out from data or published inputs."
            " Large\n  misses here are findings about those modules; each"
            " carries a\n  known-limitations note and none was retuned."
        )
        r_model_est = r.get("model_estimate_targets", 0)
        if r_model_est:
            print(
                f"  {r_model_est} of the {r['n']} targets are model estimates rather"
                " than published\n  scores (provenance = model_estimate)."
            )
        put_back = report.get("uncalibrated_reconstruction_carried_put_back")
        if put_back and put_back["policy_ids"]:
            p = put_back["summary"]
            print(
                f"  {len(put_back['policy_ids'])} rows left this tier because their"
                " amount came from an existing figure\n  for the policy. With them put"
                f" back at the error each had then: {p['n']} @ {p['mean_abs_error']}%."
            )
        _print_published_targets(report["uncalibrated_reconstruction_published_targets"])

    retired = report.get("retired_targets")
    if retired and retired["summary"]["n"]:
        rt = retired["summary"]
        recon_summary = report["uncalibrated_reconstruction"]["summary"]
        held = report["uncalibrated_reconstruction_retired_held_in_place"][
            "summary"
        ]
        print()
        print("-" * 72)
        print("RETIRED TARGETS (withdrawn: no published score behind it, or counted twice)")
        print("-" * 72)
        print(
            f"  {rt['n']} row(s), carrying mean abs error {rt['mean_abs_error']}%"
            " on the day they were withdrawn. Today:"
        )
        for e in retired["entries"]:
            print(
                f"    {e['policy_id']:<34}"
                f"{e['official_10yr_billions']:>+10.0f}"
                f"{e['model_10yr_billions']:>+10.0f}"
                f"{e['abs_percent_error']:>7.0f}%"
            )
        print(
            "  These rows keep their scorecard entry and their model figure, and"
            " their error\n  is not in the reconstruction mean above."
            " Read the two together:"
            f" reconstructions {recon_summary['n']}"
            f" @ {recon_summary['mean_abs_error']}%"
            f" vs {held['n']} @ {held['mean_abs_error']}%\n  with the retired rows"
            " held in place. A tier that improved because a row was\n  withdrawn"
            " is not a tier that improved."
        )


def _print_published_targets(block: dict) -> None:
    """The tier just printed, without the rows no document gives a figure for."""
    if not block["left_out"]:
        return
    p = block["summary"]
    print(
        f"  {len(block['left_out'])} compare with a reference figure that no document"
        f" prints. Without them:\n  {p['n']} @ {p['mean_abs_error']}%, within 15%:"
        f" {p['within_15pct']}/{p['n']}."
    )


def _print_both_bases(both: dict) -> None:
    print()
    print("-" * 72)
    print("INCOME TAX ROWS with capital gains and dividends in the base, and without")
    print("-" * 72)
    print(f"  {'Policy':<34}{'Official':>10}{'With':>9}{'Without':>9}   Error with / without")
    print("  " + "-" * 70)
    for r in both["entries"]:
        used = {c: "*" if r["compared_on"] == c else " " for c in ("with_gains", "without_gains")}
        print(
            f"  {r['policy_name'][:33]:<34}"
            f"{r['official_10yr_billions']:>+10.0f}"
            f"{r['model_with_gains']:>+9.0f}"
            f"{r['model_without_gains']:>+9.0f}"
            f"   {r['err_with_gains']:>5.1f}%{used['with_gains']}"
            f" /{r['err_without_gains']:>5.1f}%{used['without_gains']}"
        )
    print()
    print(
        "  * is the base the row is compared on, which follows its source: a change in the\n"
        "  ordinary rates leaves gains and dividends out, a surtax on all income keeps them.\n"
        f"  Mean abs error: {both['mean_err_with_gains']}% with, "
        f"{both['mean_err_without_gains']}% without, "
        f"{both['mean_err_as_compared']}% as compared."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of a table.")
    parser.add_argument(
        "--ordinary-base",
        action="store_true",
        help="Also price every income tax rate row twice, with capital gains and "
        "dividends in its base and without them.",
    )
    parser.add_argument(
        "--max-mean-error",
        type=float,
        default=None,
        help="Exit non-zero if out-of-sample mean abs error exceeds this percent (CI guardrail).",
    )
    parser.add_argument(
        "--min-within-25pct",
        type=int,
        default=None,
        help="Exit non-zero if fewer than this many out-of-sample cases land within "
        "25%% of their official target (CI guardrail).",
    )
    parser.add_argument(
        "--max-design-mean-error",
        type=float,
        default=None,
        help="Exit non-zero if the out-of-sample mean abs error with one weight "
        "per reform design exceeds this percent (CI guardrail). The row-weighted "
        "mean counts an option once per Options edition that prices it.",
    )
    parser.add_argument(
        "--max-class-mean-error",
        nargs="+",
        metavar="CLASS=PERCENT",
        default=None,
        help="Per-class ceilings, as SLUG=PERCENT pairs over the eight policy "
        "classes of planning/HIGH_STAKES_ACCURACY.md section 2 (CI guardrail). The "
        "pooled mean cannot see one class regressing while the others carry "
        "it. Every class the battery contains must be given a ceiling and "
        "every ceiling must name a class that exists, so a newly-registered "
        "row cannot escape the gate by landing in a class nobody listed. "
        "Slugs: " + ", ".join(sorted(POLICY_CLASS_LABELS)) + ".",
    )
    args = parser.parse_args(argv)

    report = build_report()
    if args.ordinary_base:
        report["income_rows_on_both_bases"] = income_rows_on_both_bases()

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        _print_human(report)
        if args.ordinary_base:
            _print_both_bases(report["income_rows_on_both_bases"])

    summary = report["out_of_sample"]["summary"]
    failed = False

    if args.max_mean_error is not None:
        mean_err = summary["mean_abs_error"]
        if mean_err > args.max_mean_error:
            print(
                f"\nFAIL: out-of-sample mean abs error {mean_err}% "
                f"exceeds threshold {args.max_mean_error}%",
                file=sys.stderr,
            )
            failed = True

    if args.min_within_25pct is not None:
        within_25 = summary["within_25pct"]
        if within_25 < args.min_within_25pct:
            print(
                f"\nFAIL: only {within_25}/{summary['n']} out-of-sample cases are within "
                f"25% of their official target; floor is {args.min_within_25pct}",
                file=sys.stderr,
            )
            failed = True

    if args.max_design_mean_error is not None:
        by_design = report["out_of_sample"]["by_design"]
        if by_design["mean_abs_error"] > args.max_design_mean_error:
            print(
                f"\nFAIL: out-of-sample mean abs error over {by_design['n']} reform "
                f"designs is {by_design['mean_abs_error']}%, above threshold "
                f"{args.max_design_mean_error}%",
                file=sys.stderr,
            )
            failed = True

    if args.max_class_mean_error is not None:
        if _check_class_ceilings(
            report["out_of_sample"].get("classes", {}), args.max_class_mean_error
        ):
            failed = True

    return 1 if failed else 0


def _check_class_ceilings(classes: dict, pairs: list[str]) -> bool:
    """Apply ``--max-class-mean-error``. Returns True if the gate failed.

    Three ways to fail, and the last two matter as much as the first: a class
    over its ceiling; a class in the battery that was given **no** ceiling; and
    a ceiling naming a class that does not exist. A gate that silently ignores
    an unlisted class is the failure mode PR #119's coverage-grep test exists
    to prevent -- a new pre-registered row in a ninth class would sail past it.
    """
    ceilings: dict[str, float] = {}
    failed = False
    for pair in pairs:
        slug, _, raw = pair.partition("=")
        slug = slug.strip()
        if not _:
            print(
                f"\nFAIL: --max-class-mean-error expects SLUG=PERCENT, got {pair!r}",
                file=sys.stderr,
            )
            return True
        try:
            ceilings[slug] = float(raw)
        except ValueError:
            print(
                f"\nFAIL: --max-class-mean-error ceiling for {slug!r} is not a "
                f"number: {raw!r}",
                file=sys.stderr,
            )
            return True

    unknown = sorted(set(ceilings) - set(POLICY_CLASS_LABELS))
    if unknown:
        print(
            f"\nFAIL: --max-class-mean-error names class(es) that do not exist: "
            f"{', '.join(unknown)}. Known slugs: "
            f"{', '.join(sorted(POLICY_CLASS_LABELS))}",
            file=sys.stderr,
        )
        failed = True

    ungated = sorted(set(classes) - set(ceilings))
    if ungated:
        print(
            "\nFAIL: out-of-sample class(es) with no ceiling: "
            f"{', '.join(ungated)}. Every class the battery contains must be "
            "gated, or a newly-registered row lands in an ungated class and the "
            "per-class floor stops meaning anything.",
            file=sys.stderr,
        )
        failed = True

    for slug in sorted(classes):
        if slug not in ceilings:
            continue
        mean_err = classes[slug]["mean_abs_error"]
        if mean_err > ceilings[slug]:
            print(
                f"\nFAIL: class {classes[slug]['label']!r} mean abs error "
                f"{mean_err}% over {classes[slug]['n']} case(s) exceeds its "
                f"ceiling {ceilings[slug]}%",
                file=sys.stderr,
            )
            failed = True

    return failed


if __name__ == "__main__":
    raise SystemExit(main())
