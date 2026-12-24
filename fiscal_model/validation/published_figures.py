"""Whether a document on file prints a comparison figure.

A figure is published when somebody outside this repository printed it for the
policy. One known only from a summary, or worked out here, is not, however familiar
it looks.
"""

from __future__ import annotations

from .benchmark_sources import CONFIRMATION_TOLERANCE_PCT, source_for
from .target_revisions import live_target_for, target_was_retired


def figure_is_published(row_id: str, figure: float) -> bool:
    """Whether the source on file for a scorecard row prints ``figure``.

    It counts within ``CONFIRMATION_TOLERANCE_PCT`` of the amount read from the
    source, or of either end of the range several sources give. False for a
    withdrawn target and for a row with no source record.
    """
    if target_was_retired(row_id):
        return False
    source, target = source_for(row_id), live_target_for(row_id)
    printed = (
        source.published_10yr_billions if source else None,
        target.published_low_10yr_billions if target else None,
        target.published_high_10yr_billions if target else None,
    )
    return any(
        amount is not None
        and abs(amount - figure) <= abs(figure) * CONFIRMATION_TOLERANCE_PCT / 100
        for amount in printed
    )


__all__ = ["figure_is_published"]
