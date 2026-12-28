"""Whether a document on file prints a comparison figure.

A figure is published when somebody outside this repository printed it for the
policy. One known only from a summary, or worked out here, is not, however familiar
it looks. Every surface that calls a figure published reads this module.
"""

from __future__ import annotations

from .benchmark_sources import CONFIRMATION_TOLERANCE_PCT, source_for
from .provenance import LINE_ITEM, LINE_ITEM_DIFFERS
from .target_revisions import live_target_for, retired_target_for


def _figure_was_withdrawn(row_id: str) -> bool:
    """Whether a row was withdrawn because its figure doesn't score the policy.

    One that was withdrawn for repeating another comparison has a published figure
    all the same, and it no longer counts as a comparison
    (``ScorecardSummary.published_entries``).
    """
    row = retired_target_for(row_id)
    return row is not None and not row.repeats


def figure_is_published(row_id: str, figure: float) -> bool:
    """Whether the source on file for a scorecard row prints ``figure``.

    It counts within ``CONFIRMATION_TOLERANCE_PCT`` of an amount read from the
    source, or of either end of the range several sources give. False for a
    withdrawn target and for a row with no source record.
    """
    if _figure_was_withdrawn(row_id):
        return False
    source, target = source_for(row_id), live_target_for(row_id)
    printed: list[float | None] = []
    if source:
        printed += [source.published_10yr_billions, *source.also_printed_10yr_billions]
    if target:
        printed += [target.published_low_10yr_billions, target.published_high_10yr_billions]
    return any(
        amount is not None
        and abs(amount - figure) <= abs(figure) * CONFIRMATION_TOLERANCE_PCT / 100
        for amount in printed
    )


def target_is_published(row_id: str, figure: float, provenance: str) -> bool:
    """Whether a comparison row's figure is somebody's published score of the policy.

    The source on file has to print it, so a ``line_item_differs`` row may or may not
    be one. Some ``line_item`` rows cite a document's own page and have no source
    record, and those count. Every other label says that no document was found.
    """
    if _figure_was_withdrawn(row_id) or provenance not in (LINE_ITEM, LINE_ITEM_DIFFERS):
        return False
    if source_for(row_id) is None:
        return provenance == LINE_ITEM
    return figure_is_published(row_id, figure)


__all__ = ["figure_is_published", "target_is_published"]
