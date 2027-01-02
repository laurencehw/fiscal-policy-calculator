"""
The tables of ``docs/VALIDATION.md``, worked out from the comparisons themselves.

``scripts/build_current_evidence.py`` writes each one between two comments in the
document, so no comparison in it is typed and none falls behind the calculator.
``tests/test_validation_document.py`` checks that every comparison is there once.

Dollar amounts are in billions over the ten years a row names. Plus adds to the deficit.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

from fiscal_model.validation.benchmark_runners import default_model_runner
from fiscal_model.validation.cbo_distributions import (
    BenchmarkComparison,
    run_distributional_benchmarks,
)
from fiscal_model.validation.feedback_checks import check_on_rates, check_on_work, feedback_checks
from fiscal_model.validation.household_checks import household_checks
from fiscal_model.validation.loo import LOOSuite, run_leave_one_out
from fiscal_model.validation.policy_classes import POLICY_CLASS_WORDS
from fiscal_model.validation.scorecard import (
    ScorecardEntry,
    cached_default_scorecard,
    tier_of,
)
from fiscal_model.validation.target_revisions import REVISED_POLICY_IDS

DOCUMENT = "docs/VALIDATION.md"

#: The areas of the real-policy checks, in the order of the document, with the
#: scorecard's categories in each. Every category is in one of them.
AREAS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("The 2017 and 2025 tax laws", ("TCJA", "PL119_21")),
    (
        "Surtaxes, larger deductions and a limit on the tax people owe",
        ("Surtaxes", "Tax Limits", "Standard Deduction", "Deductions"),
    ),
    ("Tax credits", ("Credits", "PTC")),
    ("Tax breaks", ("Expenditures",)),
    ("Capital gains", ("CapitalGains",)),
    ("The minimum tax", ("AMT",)),
    ("The estate tax", ("Estate",)),
    ("Payroll taxes and Social Security", ("Payroll", "Social Security")),
    ("Companies", ("Corporate", "Stock Buybacks", "International")),
    ("Tariffs", ("Trade",)),
    ("Drug prices", ("Pharma",)),
    ("Money for the IRS", ("Enforcement",)),
    ("Energy and climate", ("Climate",)),
)

#: The names of the modules that are worked out again with one amount left out.
LOO_MODULES = {
    "Payroll": "Payroll taxes",
    "Estate": "Estate tax",
    "AMT": "Minimum tax",
    "Credits": "Tax credits",
    "Expenditures": "Tax breaks",
    "CapitalGains": "Capital gains",
}

#: Kinds of policy whose tested rows all miss in one direction: the name, the rows, and
#: what is known about the reason. The document lists the smaller ones and the larger ones.
DIRECTIONS: tuple[tuple[str, tuple[str, ...], str], ...] = (
    (
        "The minimum tax",
        ("extend_tcja_amt", "amt_repeal_current_law"),
        "One figure counts the relief inside a whole law, whose lower tax rates push more people "
        "into this tax. The other is Tax Foundation's, for ending a tax that CBO expects to raise "
        "far less.",
    ),
    (
        "Surtaxes on the highest incomes",
        (
            "jct2021_bbba_high_income_surcharge",
            "yale2025_agi_surtax_10pp",
            "tf2026_agi_surtax_5_10_12",
        ),
        "Capital gains respond more here than in the Budget Lab at Yale's model, which accounts "
        "for all of the gap to its figure and more.",
    ),
    (
        "Gains at death, without a new tax rate",
        ("cbo_opt51_gains_at_death", "gains_at_death_no_exemption"),
        "Estimates of how much gain there is to tax at death are far apart, and the calculator "
        "adds nothing for assets that people would sell earlier.",
    ),
    (
        "The estate tax with another exemption",
        ("extend_tcja_exemption", "biden_estate_reform", "pl119_21_estate_gift_exemption"),
        "The counts of estates by size probably have too little wealth between $7 million and "
        "$15 million, and the other rules of the 2021 bill are not scored.",
    ),
    (
        "The 2017 tax law, worked out on tax returns",
        ("tcja_full_extension", "tcja_no_salt_cap", "tcja_rates_only"),
        "The Budget Lab at Yale also works from tax returns and gets about the same total for the "
        "whole law. No document was found that says why CBO's estimate is higher.",
    ),
    (
        "Social Security taxes above the maximum",
        ("ss_cap_90_pct", "ss_donut_250k", "ss_eliminate_cap"),
        "CBO takes a growing part off the tax over the ten years and does not say why.",
    ),
    (
        "A new tax on all wages",
        (
            "cbo2023_opt15_new_payroll_1pct",
            "cbo2023_opt15_new_payroll_2pct",
            "cbo_opt61_new_payroll_tax_1pct",
            "cbo_opt61_new_payroll_tax_2pct",
        ),
        "",
    ),
    (
        "CBO's carbon taxes since 2020",
        (
            "carbon_tax_25_cbo_2026",
            "cbo2021_opt28_carbon_tax_25_rising_5pct",
            "cbo2023_opt17_carbon_tax_25_rising_5pct",
            "cbo2023_opt17_carbon_tax_25_rising_2pct",
            "cbo_opt73_carbon_tax_25_rising_5pct",
            "cbo_opt73_carbon_tax_25_rising_2pct",
            "cbo_opt73_carbon_tax_15_rising_8pct",
        ),
        "Over ten years CBO's amounts are 26% to 34% under the tax on the emissions that are "
        "left, and the calculator takes 23% to 25% off for other taxes. Tax Foundation's estimate "
        "and CBO's of 2018 are missed in the other direction.",
    ),
)

_HEADER = (
    "| Policy | Published by | Years, and CBO's projection | Published | Calculator | Gap |",
    "|---|---|---|--:|--:|--:|",
)


def in_tier(entries: Iterable[ScorecardEntry], tier: str) -> list[ScorecardEntry]:
    """The comparisons of one kind, in the scorecard's order."""
    return [entry for entry in entries if tier_of(entry) == tier]


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def _link(text: str, url: str | None) -> str:
    return f"[{_cell(text)}]({url})" if url else _cell(text)


def _gap(published: float, calculator: float) -> str:
    """``15.7% smaller``: the size of the calculator's figure beside the published one."""
    size = f"{100 * abs(calculator / published - 1):.1f}%"
    if size == "0.0%":
        return size
    if calculator * published < 0:
        return f"{size}, other sign"
    return f"{size} {'larger' if abs(calculator) > abs(published) else 'smaller'}"


def gap_in_words(entry: ScorecardEntry) -> str:
    """The gap of one comparison, and where it lies when the source prints a range."""
    gap = _gap(entry.official_10yr_billions, entry.model_10yr_billions)
    if entry.published_range_low_billions is None:
        return gap
    if entry.within_published_range:
        return f"{gap}, inside the range"
    return f"{gap}, ${entry.distance_to_published_range_billions:,.1f}B outside the range"


def _published(entry: ScorecardEntry) -> str:
    amount = f"{entry.official_10yr_billions:+,.1f}"
    low, high = entry.published_range_low_billions, entry.published_range_high_billions
    if low is None or high is None:
        return amount
    return f"{amount} (published from {low:+,.1f} to {high:+,.1f})"


def comparison_table(entries: Sequence[ScorecardEntry]) -> str:
    """One row for each comparison, and under it how a published figure differs."""
    lines = [
        *_HEADER,
        *(
            f"| {_cell(entry.policy_name)} | {_link(entry.official_source, entry.benchmark_url)} "
            f"| {entry.scored_window} ({entry.scored_baseline}) | {_published(entry)} "
            f"| {entry.model_10yr_billions:+,.1f} | {gap_in_words(entry)} |"
            for entry in entries
        ),
    ]
    differ = [entry for entry in entries if entry.scope_differs]
    if differ:
        lines += ["", "Published for a slightly different policy:", ""]
        lines += [
            f"- **{_cell(entry.policy_name)}.** {_cell(entry.scope_differs)}" for entry in differ
        ]
    cancel = [entry for entry in entries if entry.offsetting_gaps]
    if cancel:
        lines += ["", "Close because larger gaps cancel:", ""]
        lines += [
            f"- **{_cell(entry.policy_name)}.** {_cell(entry.offsetting_gaps)}" for entry in cancel
        ]
    return "\n".join(lines)


def _sign_and_size(rows: Sequence[ScorecardEntry]) -> str:
    """How many of the rows have the published sign, and how many are within a factor of two."""

    def of_them(count: int) -> str:
        return f"all {len(rows)}" if count == len(rows) else f"{count} of the {len(rows)}"

    sign = of_them(sum(row.direction_match for row in rows))
    close = of_them(
        sum(0.5 <= row.model_10yr_billions / row.official_10yr_billions <= 2 for row in rows)
    )
    return (
        f"{sign[0].upper()}{sign[1:]} have the published sign, and {close} are within a factor of "
        "two of the published figure."
    )


def _grouped(groups: Iterable[tuple[str, Sequence[ScorecardEntry]]]) -> str:
    return "\n\n".join(
        f"#### {name}\n\n{comparison_table(entries)}" for name, entries in groups if entries
    )


def render_option_notes(payload: dict[str, Any], entries: Sequence[ScorecardEntry]) -> str:
    """What to know before quoting the average of the option checks."""
    names = {entry.policy_id: entry.policy_name for entry in entries}
    oos = payload["out_of_sample"]
    without = oos["without_corporate_credit_factor"]
    worst = sorted(payload["out_of_sample_rows"], key=lambda row: -row["error"])[:4]
    cuts = oos["tax_cuts"]
    return "\n".join(
        [
            f"- **The {oos['n']} checks are {oos['distinct_designs']} different designs,** because "
            "CBO prices the same option again in later volumes. Averaged by design, the gap is "
            f"{oos['by_design']['mean_abs_error']}%.",
            f"- **{f'{cuts} of the' if cuts else 'None of the'} {oos['n']} "
            f"{'are tax cuts' if cuts else 'is a tax cut'}.**",
            "- **The corporate checks use a factor set from Tax Foundation's and Penn Wharton's "
            "estimates** ([Corporate Tax](METHODOLOGY.md#corporate-tax)). Without it the average "
            f"is {without['mean_abs_error']}%, with {without['within_15pct']} of {without['n']} "
            f"within 15% and {without['within_25pct']} within 25%.",
            "- **The three largest gaps** are "
            + ", ".join(f"{row['error']}% ({names[row['policy_id']]})" for row in worst[:3])
            + f". The next one is {worst[3]['error']}%.",
            f"- {_sign_and_size(in_tier(entries, 'out_of_sample'))}",
        ]
    )


def render_option_checks(entries: Sequence[ScorecardEntry], classes: dict[str, str]) -> str:
    """The option checks by kind of policy. ``classes`` has the kind of each row by its id."""
    rows = in_tier(entries, "out_of_sample")
    return _grouped(
        (words.capitalize(), [row for row in rows if classes[row.policy_id] == slug])
        for slug, words in POLICY_CLASS_WORDS.items()
    )


def _by_area(entries: Iterable[ScorecardEntry]) -> list[tuple[str, list[ScorecardEntry]]]:
    rows = in_tier(entries, "reconstruction")
    return [
        (name, [row for row in rows if row.category in categories]) for name, categories in AREAS
    ]


def render_areas(entries: Sequence[ScorecardEntry]) -> str:
    """How far off the real-policy checks of each area are, and in which direction."""
    lines = [
        "| Area | Comparisons | Average gap | Largest gap | Calculator's figure larger | Smaller |",
        "|---|--:|--:|--:|--:|--:|",
    ]
    for name, rows in _by_area(entries):
        gaps = [row.abs_percent_difference for row in rows]
        larger = sum(
            abs(row.model_10yr_billions) > abs(row.official_10yr_billions) for row in rows
        )
        lines.append(
            f"| {name} | {len(rows)} | {sum(gaps) / len(gaps):.1f}% | {max(gaps):.1f}% "
            f"| {larger} | {len(rows) - larger} |"
        )
    lines += ["", _sign_and_size(in_tier(entries, "reconstruction"))]
    return "\n".join(lines)


def render_directions(entries: Sequence[ScorecardEntry]) -> str:
    """The kinds of policy that miss in one direction, and what is known about the reason."""
    by_id = {entry.policy_id: entry for entry in entries}
    lists: dict[bool, list[str]] = {False: [], True: []}
    for name, policy_ids, reason in DIRECTIONS:
        rows = [by_id[policy_id] for policy_id in policy_ids]
        larger = {abs(row.model_10yr_billions) > abs(row.official_10yr_billions) for row in rows}
        if len(larger) != 1:
            raise ValueError(f"DIRECTIONS: the gaps of {name!r} no longer go one way")
        gaps = [row.abs_percent_difference for row in rows]
        low, high = f"{min(gaps):.0f}%", f"{max(gaps):.0f}%"
        text = f"- **{name}**: {low if low == high else f'{low} to {high}'}"
        text += f" in {len(rows)} rows." if len(rows) > 1 else "."
        lists[larger.pop()].append(f"{text} {reason}".rstrip())
    return "\n".join(
        [
            "The calculator's figure is the smaller one for:",
            "",
            *lists[False],
            "",
            "It is the larger one for:",
            "",
            *lists[True],
        ]
    )


def render_leave_one_out(suite: LOOSuite, names: dict[str, str]) -> str:
    """The policies worked out again without their own figure, by module."""
    held_out = {case.case_id for case in suite.held_out_cases}
    lines = ["| Part of the calculator | Policies | Average gap | Each of them |", "|---|--:|--:|---|"]
    for report in suite.reports:
        cases = report.included_cases
        if not cases:
            continue
        each = "; ".join(
            f"{_cell(names[case.case_id])} {case.abs_percent_error or 0.0:.1f}%"
            + ("*" if case.case_id in held_out else "")
            for case in cases
        )
        lines.append(
            f"| {LOO_MODULES[report.module]} | {len(cases)} "
            f"| {report.mean_abs_percent_error:.1f}% | {each} |"
        )
    lines += [
        "",
        "\\* These had a typed-in amount to take away.",
        "",
        f"Over all {len(suite.included_cases)} the average gap is "
        f"{suite.mean_abs_percent_error:.1f}% and the median {suite.median_abs_percent_error:.1f}%, "
        f"and {suite.within_15pct} are within 15%. Another {len(suite.excluded_cases)} policies "
        "can't be worked out this way.",
    ]
    return "\n".join(lines)


def render_who_pays(comparisons: Sequence[BenchmarkComparison]) -> str:
    """The published tables of who pays beside the household calculation."""
    lines = [
        "| Tax change | Published table | Average gap | Largest gap | In a different group |",
        "|---|---|--:|---|--:|",
    ]
    for comparison in comparisons:
        change, largest = comparison.benchmark, comparison.largest_gap
        source = change.source
        lines.append(
            f"| {_cell(change.policy_name)} | {_cell(source.publisher)}, "
            f"{_link(f'{source.title}, {source.table}', source.url)}, {change.analysis_year} "
            f"| {comparison.mean_absolute_share_error_pp:.1f} "
            f"| {largest.gap_pp:+.1f}, {_cell(largest.group)} "
            f"| {comparison.share_to_move_pp:.1f}% |"
        )
    return "\n".join(lines)


def render_who_pays_groups(comparisons: Sequence[BenchmarkComparison]) -> str:
    """Each published table, group by group."""
    blocks = []
    for comparison in comparisons:
        rows = "\n".join(
            f"| {_cell(row.group)} | {row.published_share:.1%} | {row.model_share:.1%} |"
            for row in comparison.per_group
        )
        blocks.append(
            f"#### {comparison.benchmark.policy_name}\n\n"
            f"| Group | Published | Calculator |\n|---|--:|--:|\n{rows}"
        )
    return "\n\n".join(blocks)


def render_families() -> str:
    """What the IRS paid to families beside the same credits on the household file."""
    lines = [
        "| Credit | IRS | Household file | Gap | Largest gap in a group |",
        "|---|--:|--:|--:|---|",
    ]
    for check in household_checks():
        far = max(check.rows, key=lambda row: abs(row.here / row.irs - 1))
        lines.append(
            f"| {check.credit} ({_link(check.document, check.url)}) | ${check.irs:,.1f}B "
            f"| ${check.here:,.1f}B | {_gap(check.irs, check.here)} "
            f"| {_gap(far.irs, far.here)} ({check.groups}: {far.group}) |"
        )
    return "\n".join(lines)


def render_economy() -> str:
    """CBO's estimates of what three laws do to the economy beside the calculator's."""
    formats = {"$B": "{:+,.0f}B", "%": "{:+.2f}%", "points": "{:+.2f} points"}

    def amount(value: float, unit: str) -> str:
        text = formats[unit].format(value)
        return f"{text[0]}${text[1:]}" if unit == "$B" else text

    lines = ["| Law | What changes | CBO | Calculator |", "|---|---|--:|--:|"]
    for check in [*feedback_checks(), check_on_work(), check_on_rates()]:
        for number, line in enumerate(check.lines):
            law = (
                f"{check.law}, {check.years} ({_link(check.document, check.url)}). "
                f"Goes in: {check.goes_in}"
            )
            lines.append(
                f"| {law if number == 0 else ''} | {line.what} "
                f"| {amount(line.cbo, line.unit)} | {amount(line.here, line.unit)} |"
            )
    return "\n".join(lines)


def render_blind_tests() -> str:
    """The scores that were locked before the calculator ran on them."""
    from fiscal_model.validation.sealed import SEALED_CASES
    from scripts.sealed_battery import build_report

    urls = {case.case_id: case.score.source_url for case in SEALED_CASES}
    lines = [
        "| Policy | Published by | Years | Published | Calculator | Gap |",
        "|---|---|---|--:|--:|--:|",
    ]
    for row in build_report()["rows"]:
        published, calculator = row["published_10yr_billions"], row["model_10yr_billions"]
        lines.append(
            f"| {_cell(row['name'])} | {_link(row['source'], urls[row['case_id']])} "
            f"| {row['window']} | {published:+,.1f} | {calculator:+,.1f} "
            f"| {_gap(published, calculator)} |"
        )
    return "\n".join(lines)


def render_sources(entries: Sequence[ScorecardEntry]) -> str:
    """Where the published figure of each comparison comes from."""
    counted = [entry for entry in entries if tier_of(entry) != "retired"]
    published = [entry for entry in counted if entry.counts_as_published]
    other_policy = sum(bool(entry.scope_differs) for entry in published)
    one_of_several = sum(entry.published_range_low_billions is not None for entry in published)
    return "\n".join(
        [
            "| The figure it is compared with | Comparisons |",
            "|---|--:|",
            "| A document prints it for this policy "
            f"| {len(published) - other_policy - one_of_several} |",
            f"| A document prints it for a slightly different policy | {other_policy} |",
            f"| Documents print several for this policy, and it is one of them | {one_of_several} |",
            "| No document prints it, and it is an older reference amount "
            f"| {len(counted) - len(published)} |",
            "",
            f"For {sum(entry.policy_id in REVISED_POLICY_IDS for entry in counted)} of these "
            f"{len(counted)} comparisons, the figure has been corrected since it was first entered.",
        ]
    )


def document_tables(payload: dict[str, Any]) -> dict[str, str]:
    """Every table of the document, by the name in its two comments."""
    entries = cached_default_scorecard().entries
    names = {entry.policy_id: entry.policy_name for entry in entries}
    classes = {row["policy_id"]: row["class"] for row in payload["out_of_sample_rows"]}
    who_pays = run_distributional_benchmarks(default_model_runner)
    return {
        "option checks, notes": render_option_notes(payload, entries),
        "option checks": render_option_checks(entries, classes),
        "real-policy checks by area": render_areas(entries),
        "which way the gaps go": render_directions(entries),
        "real-policy checks": _grouped(_by_area(entries)),
        "tuned to match": comparison_table(in_tier(entries, "fitted")),
        "one amount left out": render_leave_one_out(run_leave_one_out(), names),
        "who pays": render_who_pays(who_pays),
        "who pays, group by group": render_who_pays_groups(who_pays),
        "blind tests": render_blind_tests(),
        "credits paid to families": render_families(),
        "economic feedback": render_economy(),
        "sources of the figures": render_sources(entries),
    }
