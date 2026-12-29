"""
The table of comparisons on the older app's Methodology page.

It shows the rows of the website's Audit page, by kind of check, so a reader of the
app can see what has been compared and how far apart the figures are.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from statistics import mean, median
from typing import Any

from fiscal_model.validation.provenance import UNCLASSIFIED
from fiscal_model.validation.reporting import KINDS_OF_CHECK
from fiscal_model.validation.scorecard import (
    TIER_RETIRED,
    ScorecardEntry,
    ScorecardSummary,
    cached_default_scorecard,
    scorecard_from_rows,
    tier_of,
)

_logger = logging.getLogger(__name__)

#: The rows of the last export (``scripts/export_static.py``), which the website shows.
_EXPORTED_ROWS = Path(__file__).resolve().parents[3] / "site_data" / "validation" / "scorecard.json"

_KIND_NAMES = {tier: name for tier, name, _ in KINDS_OF_CHECK}


def _format_signed_billions(value: float) -> str:
    sign = "+" if value > 0 else ""
    return f"{sign}{value:,.1f}"


def _format_pct(value: float) -> str:
    """``+3.2%``, and a gap that rounds to nothing without a sign."""
    text = f"{value:+.1f}%"
    return "0.0%" if text in ("+0.0%", "-0.0%") else text


_PROVENANCE_LABEL = {
    "line_item": "Line item",
    "line_item_differs": "Line item (differs)",
    "secondhand": "Secondhand",
    "model_estimate": "Model estimate",
    "unclassified": "Unclassified",
}


def _entry_to_row(entry: ScorecardEntry) -> dict[str, Any]:
    # "Figure moved from" is empty for almost every row, and that is the
    # point: where it is filled in, the number in "Published ($B)" is not the
    # one this app used to compare with, and a reader comparing against an
    # older screenshot needs to see that before they read the gap.
    revised = (
        f"{_format_signed_billions(entry.superseded_10yr_billions)} "
        f"({entry.target_revision_id})"
        if entry.superseded_10yr_billions is not None
        else ""
    )
    return {
        "Kind of check": _KIND_NAMES[tier_of(entry)],
        "Category": entry.category,
        "Policy": entry.policy_name,
        "Published ($B)": _format_signed_billions(entry.official_10yr_billions),
        "Calculator ($B)": _format_signed_billions(entry.model_10yr_billions),
        "Gap": _format_pct(entry.percent_difference),
        "Source": entry.official_source,
        "How the source has it": _PROVENANCE_LABEL.get(entry.provenance, entry.provenance),
        "Figure moved from": revised,
    }


def published_entries(summary: ScorecardSummary) -> list[ScorecardEntry]:
    """Entries whose target is a published figure.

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


def _render_by_kind(st_module: Any, summary: ScorecardSummary) -> None:
    """The averages, one row for each kind of check and none over all of them."""
    rows, meanings = [], []
    for tier, name, meaning in KINDS_OF_CHECK:
        gaps = [e.abs_percent_difference for e in summary.entries if tier_of(e) == tier]
        if tier == TIER_RETIRED or not gaps:
            continue
        rows.append(
            {
                "Kind of check": name,
                "Comparisons": len(gaps),
                "Average gap": f"{mean(gaps):.1f}%",
                "Median gap": f"{median(gaps):.1f}%",
                "Within 15%": sum(1 for gap in gaps if gap <= 15.0),
                "Within 25%": sum(1 for gap in gaps if gap <= 25.0),
            }
        )
        meanings.append(f"- **{name}.** {meaning}")
    st_module.subheader("By kind of check")
    st_module.dataframe(rows, hide_index=True, width="stretch")
    st_module.markdown(
        "The kinds answer different questions, so there is no average over all of them.\n\n"
        + "\n".join(meanings)
    )


def _render_entry_table(st_module: Any, summary: ScorecardSummary) -> None:
    st_module.subheader("Every comparison with a published score")
    sort_options = {
        "Widest gap first": lambda e: -e.abs_percent_difference,
        "Smallest gap first": lambda e: e.abs_percent_difference,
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
    """Rows whose figure no document prints for the policy, and withdrawn rows.

    Leaving them out would hide what the calculator does on policies that a reader can
    still open. Listing them with the others would claim a published score that was
    never found. So they are shown here, under their own heading.
    """
    rows = illustration_entries(summary)
    if not rows:
        return
    st_module.subheader("Without a published score, or withdrawn")
    withdrawn = sum(1 for e in rows if tier_of(e) == TIER_RETIRED)
    st_module.caption(
        f"No document that prints a score of the policy was found for {len(rows) - withdrawn} "
        "of these rows, so the gap is the distance from another estimate. The averages above "
        f"count them, as the Audit page does. The other {withdrawn} were withdrawn, and no "
        "average counts them."
    )
    st_module.dataframe(
        [
            {
                "Kind of check": _KIND_NAMES[tier_of(e)],
                "Category": e.category,
                "Policy": e.policy_name,
                "Figure ($B)": _format_signed_billions(e.official_10yr_billions),
                "Calculator ($B)": _format_signed_billions(e.model_10yr_billions),
                "Gap": _format_pct(e.percent_difference),
                "Where the figure comes from": e.official_source,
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
                "Figure ($B)": _format_signed_billions(e.official_10yr_billions),
                "Calculator ($B)": _format_signed_billions(e.model_10yr_billions),
                "Gap": _format_pct(e.percent_difference),
                "Stated source": e.official_source,
            }
            for e in sorted(rows, key=lambda e: (e.category, e.policy_name))
        ],
        hide_index=True,
        width="stretch",
    )


def _render_caveats(st_module: Any, summary: ScorecardSummary) -> None:
    flagged = [e for e in summary.entries if e.known_limitations]
    if not flagged:
        return
    st_module.subheader("What limits each comparison")
    for e in flagged:
        with st_module.expander(f"{e.policy_name} ({_format_pct(e.percent_difference)})", expanded=False):
            st_module.markdown(
                f"**Source:** {e.official_source}"
                + (f"  \n**Date:** {e.benchmark_date}" if e.benchmark_date else "")
            )
            if e.benchmark_url:
                st_module.markdown(f"[The source's document]({e.benchmark_url})")
            if e.notes:
                st_module.markdown(f"**Notes:** {e.notes}")
            st_module.markdown("**Limitations:**")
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
    """Render the comparisons with published scores."""
    st_module.header("Comparisons with published scores")
    st_module.markdown(
        "The calculator's scores beside published ones from CBO, JCT, "
        "Treasury, SSA, TPC, PWBM and the Tax Foundation. The rows are those of "
        "the [Audit page](https://fiscal.lwilsesamson.com/audit) of the new "
        "site."
    )

    try:
        summary = _comparisons()
    except Exception:
        _logger.exception("Failed to compute the comparisons")
        st_module.error(
            "The comparisons could not be worked out. "
            "Please reload the page or check the deployment logs."
        )
        return

    if summary.total_entries == 0:
        st_module.info("There are no comparisons to show.")
        return

    _render_by_kind(st_module, summary)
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
