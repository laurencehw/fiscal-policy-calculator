"""
Validation tab: the scorecard of model accuracy against published
agency and think-tank revenue scores.

Shows the same rows as the website's Audit page, so users can see in the
app what has been compared and how far apart the figures are.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from fiscal_model.validation.provenance import UNCLASSIFIED
from fiscal_model.validation.scorecard import (
    ScorecardEntry,
    ScorecardSummary,
    cached_default_scorecard,
    scorecard_from_rows,
)

_logger = logging.getLogger(__name__)

#: The rows of the last export (``scripts/export_static.py``), which the website shows.
_EXPORTED_ROWS = Path(__file__).resolve().parents[3] / "site_data" / "validation" / "scorecard.json"

_RATING_COLOR = {
    "Excellent": "🟢",
    "Good": "🟢",
    "Acceptable": "🟡",
    "Poor": "🔴",
    "Error": "⚫",
}


def _format_signed_billions(value: float) -> str:
    sign = "+" if value > 0 else ""
    return f"{sign}{value:,.1f}"


def _format_pct(value: float) -> str:
    sign = "+" if value > 0 else ""
    return f"{sign}{value:.1f}%"


_PROVENANCE_LABEL = {
    "line_item": "Line item",
    "line_item_differs": "Line item (differs)",
    "secondhand": "Secondhand",
    "model_estimate": "Model estimate",
    "unclassified": "Unclassified",
}


def _entry_to_row(entry: ScorecardEntry) -> dict[str, Any]:
    # "Target moved from" is empty for almost every row, and that is the
    # point: where it is filled in, the number in "Official ($B)" is not the
    # one this app used to score against, and a reader comparing against an
    # older screenshot needs to see that before they read the Δ%.
    revised = (
        f"{_format_signed_billions(entry.superseded_10yr_billions)} "
        f"({entry.target_revision_id})"
        if entry.superseded_10yr_billions is not None
        else ""
    )
    return {
        "Status": _RATING_COLOR.get(entry.rating, "⚪"),
        "Category": entry.category,
        "Policy": entry.policy_name,
        "Official ($B)": _format_signed_billions(entry.official_10yr_billions),
        "Model ($B)": _format_signed_billions(entry.model_10yr_billions),
        "Δ%": _format_pct(entry.percent_difference),
        "Rating": entry.rating,
        "Source": entry.official_source,
        "Target provenance": _PROVENANCE_LABEL.get(entry.provenance, entry.provenance),
        "Target moved from": revised,
    }


def published_entries(summary: ScorecardSummary) -> list[ScorecardEntry]:
    """Entries whose target is a published figure — the benchmarks.

    Must stay row-for-row consistent with
    :attr:`ScorecardSummary.published_entries`, which is the number the footer
    and the README quote. Both read ``counts_as_published``.
    """
    return [e for e in summary.entries if e.counts_as_published]


def illustration_entries(summary: ScorecardSummary) -> list[ScorecardEntry]:
    """Entries compared with a figure that nobody published for the policy, and
    withdrawn ones."""
    return [
        e
        for e in summary.entries
        if not e.counts_as_published and e.provenance != UNCLASSIFIED
    ]


def unsourced_entries(summary: ScorecardSummary) -> list[ScorecardEntry]:
    """Entries whose target provenance was never established.

    Empty after the Phase E sourcing pass. Kept as its own accessor so that a
    future benchmark landing here is visible in the tab rather than silently
    dropped out of both tables.
    """
    return [e for e in summary.entries if e.provenance == UNCLASSIFIED]


def _median(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2.0


def _render_summary(st_module: Any, summary: ScorecardSummary) -> None:
    # Every headline statistic is computed over the *published* benchmarks
    # only. The other rows would move a number captioned "against published
    # estimates" with a distance from a figure nobody published.
    entries = published_entries(summary)
    n = len(entries)
    within_15 = sum(1 for e in entries if e.abs_percent_difference <= 15.0)
    direction = sum(1 for e in entries if e.direction_match)
    cols = st_module.columns(4)
    cols[0].metric("Benchmarked policies", n)
    cols[1].metric(
        "Within 15%",
        f"{within_15}/{n}",
        f"{(within_15 / n * 100):.0f}%" if n else None,
    )
    cols[2].metric(
        "Direction match",
        f"{direction}/{n}",
        f"{(direction / n * 100):.0f}%" if n else None,
    )
    cols[3].metric(
        "Median |Δ%|",
        f"{_median([e.abs_percent_difference for e in entries]):.1f}%",
    )
    unpublished = summary.unpublished_entries
    transcribed = summary.transcribed_entries
    revised = summary.revised_target_entries
    st_module.caption(
        f"{n} benchmarks against a published figure "
        f"({transcribed} transcribed from a primary document, "
        f"{summary.line_item_differs_entries} of those disagreeing with the "
        f"target this app carries, {revised} where the target has since been "
        "moved to the published figure and the module was deliberately not "
        f"retuned) · {unpublished} rows are listed separately below and are "
        "excluded from every number above, because nobody published their "
        "figure or because the comparison was withdrawn."
    )


def _render_category_table(st_module: Any, summary: ScorecardSummary) -> None:
    st_module.subheader("Accuracy by category")
    rows = []
    for cat, sub in summary.by_category.items():
        n = sub["n"]
        if n == 0:
            continue
        within = sub["within_15pct"]
        ratings = sub.get("ratings", {})
        rows.append({
            "Category": cat,
            "n": n,
            "Within 15%": f"{within}/{n}",
            "Mean |Δ%|": f"{sub['mean_abs_percent_difference']:.1f}%",
            "Excellent": ratings.get("Excellent", 0),
            "Good": ratings.get("Good", 0),
            "Acceptable": ratings.get("Acceptable", 0),
            "Poor": ratings.get("Poor", 0),
        })
    if rows:
        st_module.dataframe(rows, hide_index=True, width="stretch")


def _render_entry_table(st_module: Any, summary: ScorecardSummary) -> None:
    st_module.subheader("Per-policy detail")
    sort_options = {
        "By |Δ%| (worst first)": lambda e: -e.abs_percent_difference,
        "By |Δ%| (best first)": lambda e: e.abs_percent_difference,
        "By category": lambda e: (e.category, e.abs_percent_difference),
    }
    choice = st_module.radio(
        "Sort by",
        list(sort_options.keys()),
        horizontal=True,
        key="validation_scorecard_sort",
    )
    rows = sorted(published_entries(summary), key=sort_options[choice])
    st_module.dataframe(
        [_entry_to_row(e) for e in rows],
        hide_index=True,
        width="stretch",
    )


def _render_illustrations_table(st_module: Any, summary: ScorecardSummary) -> None:
    """Rows whose figure nobody published and withdrawn rows, visible but never counted.

    Plan §5.2. Deleting them would hide model behaviour a user can still
    trigger from the app; counting them as "validated" would claim agreement
    with an agency that never scored the policy. So they are shown here,
    under their own heading.
    """
    rows = illustration_entries(summary)
    if not rows:
        return
    st_module.subheader("Not counted")
    repeats = sum(1 for e in rows if e.target_is_published)
    st_module.caption(
        "These rows are excluded from every count and every accuracy statistic "
        "on this page. No published score of the policy was found, so the "
        "reference figure is an estimate or a secondhand number, and the Δ% is "
        "the distance from it."
        + (
            f" The exception is {repeats} with a published figure, withdrawn "
            "because another row makes the same comparison."
            if repeats
            else ""
        )
    )
    st_module.dataframe(
        [
            {
                "Category": e.category,
                "Policy": e.policy_name,
                "Reference figure ($B)": _format_signed_billions(
                    e.official_10yr_billions
                ),
                "Model ($B)": _format_signed_billions(e.model_10yr_billions),
                "Δ% from it": _format_pct(e.percent_difference),
                "Stated source": e.official_source,
            }
            for e in sorted(rows, key=lambda e: (e.category, e.policy_name))
        ],
        hide_index=True,
        width="stretch",
    )


def _render_unsourced_table(st_module: Any, summary: ScorecardSummary) -> None:
    """Rows whose target provenance was never established.

    Empty after the Phase E sourcing pass, and every count on this page is
    computed as if it stays empty. Rendering it means a future benchmark that
    lands here is visible as an omission rather than disappearing between the
    published table (which excludes it) and the illustrations table (which
    also excludes it).
    """
    rows = unsourced_entries(summary)
    if not rows:
        return
    st_module.subheader("Unsourced targets (provenance not established)")
    st_module.caption(
        "Nobody has established whether a published figure exists for these "
        "targets, so they are excluded from every count and accuracy "
        "statistic above until somebody sources them."
    )
    st_module.dataframe(
        [
            {
                "Category": e.category,
                "Policy": e.policy_name,
                "Target ($B)": _format_signed_billions(e.official_10yr_billions),
                "Model ($B)": _format_signed_billions(e.model_10yr_billions),
                "Δ%": _format_pct(e.percent_difference),
                "Stated source": e.official_source,
            }
            for e in sorted(rows, key=lambda e: (e.category, e.policy_name))
        ],
        hide_index=True,
        width="stretch",
    )


def _render_caveats(st_module: Any, summary: ScorecardSummary) -> None:
    flagged = [
        e for e in summary.entries
        if e.known_limitations or e.rating in {"Poor", "Error"}
    ]
    if not flagged:
        return
    st_module.subheader("Known limitations & outliers")
    for e in flagged:
        title = f"{_RATING_COLOR.get(e.rating, '⚪')} {e.policy_name} ({e.percent_difference:+.1f}%)"
        with st_module.expander(title, expanded=False):
            st_module.markdown(
                f"**Source:** {e.official_source}"
                + (f"  \n**Date:** {e.benchmark_date}" if e.benchmark_date else "")
            )
            if e.benchmark_url:
                st_module.markdown(f"[Official document]({e.benchmark_url})")
            if e.notes:
                st_module.markdown(f"**Notes:** {e.notes}")
            if e.known_limitations:
                st_module.markdown("**Modeling limitations:**")
                for lim in e.known_limitations:
                    st_module.markdown(f"- {lim}")


def _comparisons() -> ScorecardSummary:
    """The rows of the last export. Without one they are worked out.

    Working out every row takes ten seconds and more, and the section that shows them starts closed.
    """
    try:
        return scorecard_from_rows(json.loads(_EXPORTED_ROWS.read_text(encoding="utf-8"))["entries"])
    except (OSError, ValueError, KeyError):
        return cached_default_scorecard()


def render_validation_scorecard_tab(st_module: Any) -> None:
    """Render the Validation tab with model-vs-official comparisons."""
    st_module.header("Validation scorecard")
    st_module.markdown(
        "This model's revenue scores beside published estimates from CBO, JCT, "
        "Treasury, SSA, TPC, PWBM and the Tax Foundation. The rows are those of "
        "the [Audit page](https://fiscal.lwilsesamson.com/audit) of the new "
        "site.\n\n"
        "Ratings: 🟢 **Excellent** ≤5%, 🟢 **Good** ≤10%, 🟡 **Acceptable** ≤20%, "
        "🔴 **Poor** >20%. The **Generic** category uses raw "
        "rate/threshold parameters and is expected to drift — calibrated "
        "specialized paths drive the headline accuracy."
    )

    try:
        summary = _comparisons()
    except Exception:
        _logger.exception("Failed to compute validation scorecard")
        st_module.error(
            "Could not compute the validation scorecard. "
            "Please reload the page or check the deployment logs."
        )
        return

    if summary.total_entries == 0:
        st_module.info("No validation entries available.")
        return

    _render_summary(st_module, summary)
    _render_category_table(st_module, summary)
    _render_entry_table(st_module, summary)
    _render_illustrations_table(st_module, summary)
    _render_unsourced_table(st_module, summary)
    _render_caveats(st_module, summary)


__all__ = [
    "illustration_entries",
    "published_entries",
    "render_validation_scorecard_tab",
    "unsourced_entries",
]
