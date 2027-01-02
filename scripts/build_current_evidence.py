#!/usr/bin/env python3
"""
Regenerate the one versioned report of current validation evidence.

The About page, the Methodology page, the Ask assistant and the documents all
quote the same validation figures. They used to type them, and PR #173 showed
what that costs: the out-of-sample tier moved 18.0% -> 15.2% and three surfaces
kept printing 18.0%. This script writes those figures to
``fiscal_model/data_files/validation/current_evidence.json`` from the same
computations the validation reports run, the surfaces read the file, and
``tests/test_current_evidence.py`` recomputes it and fails if it has drifted.

It also writes the figures into the documents in ``DOCUMENTS``, between two
comments, so nobody edits them there by hand. The count of published figures
comes from ``scripts/build_validation_headline.py``: run that one first when
the list of comparisons has changed. The other tables of ``docs/VALIDATION.md``
are written the same way: every comparison (``scripts/validation_tables.py``) and
the calculator beside two open-source models, which enters no average
(``fiscal_model/validation/cross_check.py``).

Run it whenever a change moves a validation tier -- the test says so by name
when you forget -- and then update the sentences in ``docs/`` that the test
lists.

Usage::

    python scripts/build_current_evidence.py
    python scripts/build_current_evidence.py --check   # CI-style, no write
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fiscal_model.validation.current_evidence import (  # noqa: E402
    EVIDENCE_PATH,
    build_payload,
    load_evidence,
    reset_cache,
    write_payload,
)
from fiscal_model.validation.policy_classes import POLICY_CLASS_WORDS  # noqa: E402
from scripts.validation_tables import DOCUMENT, document_tables  # noqa: E402

#: The documents that print the figures, each once, between the two comments below.
DOCUMENTS = ("README.md", "CLAUDE.md", "docs/VALIDATION.md")
FIGURES_START = "<!-- accuracy figures: written by scripts/build_current_evidence.py, not by hand -->"
FIGURES_END = "<!-- end of the accuracy figures -->"

CROSS_CHECK_START = "<!-- two other models: written by scripts/build_current_evidence.py, not by hand -->"
CROSS_CHECK_END = "<!-- end of the two other models -->"
#: The two comments around each table of ``scripts/validation_tables.py``.
TABLE_START = "<!-- {}: written by scripts/build_current_evidence.py, not by hand -->"
TABLE_END = "<!-- end of {} -->"

COUNTS_PATH = PROJECT_ROOT / "fiscal_model/data_files/validation/headline_counts.json"

#: The names in ``docs/STYLE_SHEET.md``, with the name each kind has in the code.
_KINDS = (
    ("Option checks", "out_of_sample"),
    ("Real-policy checks", "reconstruction"),
    ("Tuned to match", "fitted"),
)


def render_figures(payload: dict[str, Any], counts: dict[str, Any]) -> str:
    """Today's accuracy figures as Markdown, the same words in every document."""
    calibrated = payload["calibrated"]
    blocks = {**calibrated, "out_of_sample": payload["out_of_sample"]}
    withdrawn = calibrated["reconstruction_retired_held_in_place"]
    put_back = calibrated["reconstruction_carried_put_back"]
    published = calibrated["reconstruction_published_targets"]
    published_tuned = calibrated["fitted_published_targets"]
    far_off = calibrated["reconstruction_over_100pct"]
    counted = counts["total_entries"] - calibrated["retired_targets"]["n"]
    suite = payload["leave_one_out"]
    gaps = {test["policy_id"]: test["average_gap_pp"] for test in payload["distribution_tests"]}
    largest: dict[str, float] = {}
    for row in payload["out_of_sample_rows"]:
        largest[row["class"]] = max(largest.get(row["class"], 0.0), row["error"])

    lines = [
        "| Kind of check (its name in the code) | Comparisons | Average gap | Median gap | Within 15% | Within 25% |",
        "|---|--:|--:|--:|--:|--:|",
        *(
            f"| {name} (`{key}`) | {blocks[key]['n']} | {blocks[key]['mean_abs_error']}% "
            f"| {blocks[key]['median_abs_error']}% | {blocks[key]['within_15pct']} "
            f"| {blocks[key]['within_25pct']} |"
            for name, key in _KINDS
        ),
        "",
        "- **Comparisons that left the real-policy checks.** With the "
        f"{calibrated['retired_targets']['n']} withdrawn ones put back at the gap they had, the "
        f"average is {withdrawn['mean_abs_error']}% over {withdrawn['n']}. Another "
        f"{len(calibrated['no_longer_tested_ids'])} stopped being tests, because their amount "
        "turned out to be a published one or one set from an existing figure. With those put back "
        f"instead, it is {put_back['mean_abs_error']}% over {put_back['n']}.",
        *(
            [
                f"- **Gaps above 100%.** {len(far_off['rows'])} of the "
                f"{blocks['reconstruction']['n']} real-policy checks miss by more than their "
                "whole figure: "
                + ", ".join(
                    f"`{row['policy_id']}` ({row['abs_percent_error']}%)" for row in far_off["rows"]
                )
                + f". Without them the average is {far_off['without_them']['mean_abs_error']}%."
            ]
            if far_off["rows"]
            else []
        ),
        f"- **Published figures.** Of the {counted} comparisons that count, "
        f"{counts['published_entries']} use a figure that a document prints for the policy. "
        "Over those alone, the "
        f"real-policy checks average {published['mean_abs_error']}% ({published['n']} of them) and "
        f"the tuned ones {published_tuned['mean_abs_error']}% ({published_tuned['n']}).",
        "- **One amount left out at a time.** Worked out again without their own figure, "
        f"{suite['n']} policies come out {suite['mean_abs_error']}% off on average. Only "
        f"{suite['held_out_n']} of them had a typed-in amount to take away, and those average "
        f"{suite['held_out_mean_abs_error']}%.",
        "- **\"Who pays\".** Against nine published tables, the average gap is "
        f"{gaps['jct_2017_rates_2019']} share points for the 2017 law's rates, "
        f"{gaps['jct_2017_child_credit_2019']} for its child credit, "
        f"{gaps['tpc_rescue_plan_2021']} for the 2021 payments and credits, "
        f"{gaps['jct_salt_cap_2019']} for ending the SALT cap, "
        f"{gaps['jct_salt_deduction_2026']} for ending the SALT deduction, "
        f"{gaps['jct_mortgage_interest_2026']} for ending the one for mortgage interest, "
        f"{gaps['jct_gifts_to_charity_2026']} for ending the one for gifts, "
        f"{gaps['treasury_payroll_taxes_2025']} for today's payroll taxes, and "
        f"{gaps['pwbm_social_security_maximum_2021']} for a higher Social Security maximum.",
        "",
        "| Option checks, by kind of policy | Comparisons | Average gap | Largest gap |",
        "|---|--:|--:|--:|",
        *(
            f"| {POLICY_CLASS_WORDS[slug].capitalize()} | {block['n']} "
            f"| {block['mean_abs_error']}% | {largest[slug]}% |"
            for slug, block in sorted(
                payload["out_of_sample_classes"].items(),
                key=lambda item: (-item[1]["mean_abs_error"], item[0]),
            )
        ),
    ]
    return "\n".join(lines)


def render_cross_check(data: dict[str, Any]) -> str:
    """The calculator beside the two models CRS ran, and the options it leaves out."""
    from fiscal_model.validation.cross_check import AFTER, BEFORE

    models = data["models"]
    scored = [option for option in data["options"] if option["calculator"]]
    words = {BEFORE: "before", AFTER: "after"}

    def beside(option: dict[str, Any], key: str) -> list[str]:
        model = option["models"][key]
        mine = option["calculator"][key][model["faces"]]
        return [
            f"{model['ten_year_billions']:+,.1f}",
            f"{mine:+,.1f} ({words[model['faces']]})",
            f"{model['gap_pct']:+.1f}%",
        ]

    def cells(option: dict[str, Any]) -> list[str]:
        return [
            option["label"],
            *(cell for key in models for cell in beside(option, key)),
            f"{option['models_apart_pct']:.1f}%",
        ]

    headings = [
        heading
        for model in models.values()
        for heading in (f"{model['name']}, {model['years']}", "Calculator, same years", "Gap")
    ]
    lines = [
        f"| Option | {' | '.join(headings)} | The two models apart |",
        "|---|" + "--:|" * 7,
        *(f"| {' | '.join(cells(option))} |" for option in scored),
        "",
        "Not scored:",
        "",
        *(
            f"- **{option['label']}.** {option['left_out']}"
            for option in data["options"]
            if option["left_out"]
        ),
    ]
    return "\n".join(lines)


def _between(relative: str, start: str, end: str) -> str:
    """What a document prints between two comments today."""
    text = (PROJECT_ROOT / relative).read_text(encoding="utf-8")
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError(f"{relative} needs these two comments, once each: {start} {end}")
    return text.split(start, 1)[1].split(end, 1)[0].strip("\n")


def figures_in(relative: str) -> str:
    """The accuracy figures that a document prints today."""
    return _between(relative, FIGURES_START, FIGURES_END)


def cross_check_in_document() -> str:
    """The table of the two other models as the document prints it today."""
    return _between(DOCUMENT, CROSS_CHECK_START, CROSS_CHECK_END)


def table_in_document(name: str) -> str:
    """One table of ``docs/VALIDATION.md`` as the document prints it today."""
    return _between(DOCUMENT, TABLE_START.format(name), TABLE_END.format(name))


def blocks(payload: dict[str, Any], counts: dict[str, Any]) -> list[tuple[str, str, str, str]]:
    """Everything this script writes into a document: which one, its two comments, the text."""
    from fiscal_model.validation.cross_check import cross_check

    figures = render_figures(payload, counts)
    return [
        *((relative, FIGURES_START, FIGURES_END, figures) for relative in DOCUMENTS),
        (DOCUMENT, CROSS_CHECK_START, CROSS_CHECK_END, render_cross_check(cross_check())),
        *(
            (DOCUMENT, TABLE_START.format(name), TABLE_END.format(name), table)
            for name, table in document_tables(payload).items()
        ),
    ]


def write_figures(payload: dict[str, Any], counts: dict[str, Any]) -> list[str]:
    """Write the blocks into their documents and return the documents that changed."""
    changed = []
    for relative, start, end, block in blocks(payload, counts):
        if _between(relative, start, end) == block:
            continue
        path = PROJECT_ROOT / relative
        before, rest = path.read_text(encoding="utf-8").split(start, 1)
        after = rest.split(end, 1)[1]
        path.write_text(f"{before}{start}\n{block}\n{end}{after}", encoding="utf-8", newline="\n")
        if relative not in changed:
            changed.append(relative)
    return changed


def compute_payload() -> dict[str, Any]:
    """Run the five computations and assemble the report (about 15s, mostly scoring)."""
    from fiscal_model.health import check_health
    from fiscal_model.validation.benchmark_runners import default_model_runner
    from fiscal_model.validation.cbo_distributions import run_distributional_benchmarks
    from fiscal_model.validation.loo import run_leave_one_out
    from scripts.cold_holdout import build_report
    from scripts.run_validation_dashboard import collect_calibrated_tiers

    holdout_report = build_report()
    calibrated_tiers = collect_calibrated_tiers(holdout_report)
    if "error" in calibrated_tiers:
        raise RuntimeError(calibrated_tiers["error"])
    return build_payload(
        holdout_report=holdout_report,
        calibrated_tiers=calibrated_tiers,
        loo_suite=run_leave_one_out().to_dict(),
        distribution_tests=[
            comparison.summary()
            for comparison in run_distributional_benchmarks(default_model_runner)
        ],
        health=check_health(),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Exit non-zero if the committed report, or the figures in a document, "
        "differ from this tree's computation, without writing.",
    )
    args = parser.parse_args(argv)

    payload = compute_payload()
    counts = json.loads(COUNTS_PATH.read_text(encoding="utf-8"))
    reset_cache()
    committed = load_evidence()

    if args.check:
        old = {
            relative
            for relative, start, end, block in blocks(payload, counts)
            if _between(relative, start, end) != block
        }
        if old:
            print("STALE figures in", ", ".join(sorted(old)))
            print("  fix: python scripts/build_current_evidence.py")
            return 1
        if committed == payload:
            oos = payload["out_of_sample"]
            print(
                f"OK: {EVIDENCE_PATH.name} matches this tree "
                f"(out-of-sample {oos['n']} @ {oos['mean_abs_error']}%)"
            )
            return 0
        print("STALE: committed report does not match this tree's computation")
        print("  committed:", json.dumps(committed, sort_keys=True)[:2000])
        print("  live:     ", json.dumps(payload, sort_keys=True)[:2000])
        print("  fix: python scripts/build_current_evidence.py")
        return 1

    write_payload(payload)
    changed = committed != payload
    oos = payload["out_of_sample"]
    fitted = payload["calibrated"]["fitted"]
    recon = payload["calibrated"]["reconstruction"]
    print(f"{'wrote' if changed else 'unchanged'}: {EVIDENCE_PATH}")
    print(
        f"  out-of-sample {oos['n']} @ {oos['mean_abs_error']}% "
        f"(median {oos['median_abs_error']}%, {oos['within_25pct']} within 25%) | "
        f"fitted {fitted['n']} @ {fitted['mean_abs_error']}% | "
        f"reconstructions {recon['n']} @ {recon['mean_abs_error']}%"
    )
    documents = write_figures(payload, counts)
    print("  figures written into:", ", ".join(documents) or "no document, all are current")
    if changed:
        print(
            "  Now update the sentences tests/test_current_evidence.py pins in "
            "docs/VALIDATION.md and docs/METHODOLOGY.md."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
