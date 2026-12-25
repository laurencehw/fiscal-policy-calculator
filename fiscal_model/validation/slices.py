"""Slice one benchmark tier by direction, ten-year size and publisher.

Pure functions over already-scored benchmark rows: no I/O, no engine calls,
and no pooling across tiers.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from typing import Any

from fiscal_model.validation.current_evidence import reform_design

SIZE_BUCKETS: tuple[tuple[str, str, float, float | None], ...] = (
    ("under_200", "Under $200B", 0.0, 200.0),
    ("200_to_1000", "$200B to $1,000B", 200.0, 1000.0),
    ("over_1000", "Over $1,000B", 1000.0, None),
)

#: Direction is the fiscal sign of the comparison figure and nothing else. The
#: rows outside the pre-registered classes carry no reliable tax-or-spending
#: label (a premium credit, an enforcement budget and a drug-price rule are
#: none of them plainly one or the other), so the split does not claim one.
DIRECTIONS: tuple[tuple[str, str], ...] = (
    ("reduces_deficit", "Reduces the deficit"),
    ("adds_to_deficit", "Adds to the deficit"),
)

SOURCES: tuple[tuple[str, str], ...] = (
    ("cbo", "CBO"),
    ("jct", "JCT"),
    ("treasury", "Treasury"),
    ("other", "Other publishers"),
    # A row whose comparison figure no document prints has no publisher.
    ("unpublished", "No published score"),
)

_CBO_RE = re.compile(
    r"\bCBO\b|Congressional Budget Office|Congressional Budget",
    re.IGNORECASE,
)
_JCT_RE = re.compile(
    r"\bJCT\b|Joint Committee on Taxation|Joint Committee",
    re.IGNORECASE,
)


def direction_of(published_10yr_billions: float) -> str:
    """Return the fiscal direction of one non-zero comparison figure.

    Positive ten-year figures add to the deficit; negative figures
    reduce it (the scorecard's sign convention, which the band gate also reads).
    """
    value = float(published_10yr_billions)
    if math.isnan(value) or math.isinf(value) or value == 0.0:
        raise ValueError("published_10yr_billions must be finite and non-zero")
    return "reduces_deficit" if value < 0.0 else "adds_to_deficit"


def size_bucket_of(published_10yr_billions: float) -> str:
    """Return the ten-year size bucket on ``abs(published_10yr_billions)``.

    A boundary value goes to the higher bucket (200.0 -> ``200_to_1000``,
    1000.0 -> ``over_1000``).
    """
    magnitude = abs(float(published_10yr_billions))
    for key, _label, lo, hi in SIZE_BUCKETS:
        if hi is None:
            if magnitude >= lo:
                return key
        elif lo <= magnitude < hi:
            return key
    return SIZE_BUCKETS[-1][0]


def source_of(official_source: str) -> str:
    """Map an ``official_source`` string to ``cbo``, ``jct``, ``treasury`` or ``other``.

    A string naming both CBO and JCT (for example ``"CBO/JCT"``) maps to ``cbo``.
    """
    text = (official_source or "").strip()
    if not text:
        return "other"
    upper = text.upper()
    if upper.startswith("CBO") or _CBO_RE.search(text):
        return "cbo"
    if upper.startswith("JCT") or _JCT_RE.search(text):
        return "jct"
    if "treasury" in text.lower():
        return "treasury"
    return "other"


def _published_value(row: Mapping[str, Any]) -> float | None:
    raw = row.get("official_10yr_billions")
    if raw is None or isinstance(raw, bool):
        return None
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    if math.isnan(value) or math.isinf(value) or value == 0.0:
        return None
    return value


def _summarize_cell(
    key: str,
    label: str,
    bucket: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    if not bucket:
        return {
            "key": key,
            "label": label,
            "n": 0,
            "designs": 0,
            "mean_abs_error": None,
            "design_weighted_mean_abs_error": None,
            "median_abs_error": None,
            "worst_abs_error": None,
            "worst_policy_id": None,
            "within_15pct": 0,
        }

    # The gaps arrive rounded to one decimal, so an average can fall exactly on a
    # rounding edge (575.1 over 18 rows is 31.95). There the last bit of the sum
    # decides the printed figure, and Python 3.12 changed how `sum` adds floats.
    # `math.fsum` gives every supported version the same total.
    pairs: list[tuple[float, str]] = [
        (float(row["abs_percent_error"]), str(row["policy_id"])) for row in bucket
    ]
    errs = sorted(err for err, _pid in pairs)
    n = len(errs)

    # Mirror scripts/cold_holdout.py's _designs weighting: each reform design's
    # error is the mean of its rows, and the design-weighted mean is the mean
    # across designs.
    by_design: dict[str, list[float]] = {}
    for err, pid in pairs:
        by_design.setdefault(reform_design(pid), []).append(err)
    design_means = [math.fsum(vals) / len(vals) for vals in by_design.values()]

    median: float | None
    if n < 3:
        median = None
    else:
        mid = n // 2
        raw_median = errs[mid] if n % 2 else (errs[mid - 1] + errs[mid]) / 2.0
        median = round(raw_median, 1)

    worst_err, worst_pid = max(pairs, key=lambda item: (item[0], item[1]))

    return {
        "key": key,
        "label": label,
        "n": n,
        "designs": len(by_design),
        "mean_abs_error": round(math.fsum(errs) / n, 1),
        "design_weighted_mean_abs_error": round(
            math.fsum(design_means) / len(design_means), 1
        ),
        "median_abs_error": median,
        "worst_abs_error": round(worst_err, 1),
        "worst_policy_id": worst_pid,
        "within_15pct": sum(1 for err in errs if err <= 15.0),
    }


def slice_tier(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Group one tier's rows by direction, ten-year size and publisher."""
    direction_buckets: dict[str, list[Mapping[str, Any]]] = {
        key: [] for key, _label in DIRECTIONS
    }
    size_buckets: dict[str, list[Mapping[str, Any]]] = {
        key: [] for key, _label, _lo, _hi in SIZE_BUCKETS
    }
    source_buckets: dict[str, list[Mapping[str, Any]]] = {
        key: [] for key, _label in SOURCES
    }
    n_unsigned = 0

    for row in rows:
        published = _published_value(row)
        if published is None:
            n_unsigned += 1
            continue
        direction_buckets[direction_of(published)].append(row)
        size_buckets[size_bucket_of(published)].append(row)
        source = (
            source_of(str(row.get("official_source") or ""))
            if row.get("target_is_published", True)
            else "unpublished"
        )
        source_buckets[source].append(row)

    return {
        "n": len(rows),
        "n_unsigned": n_unsigned,
        "by_direction": [
            _summarize_cell(key, label, direction_buckets[key])
            for key, label in DIRECTIONS
        ],
        "by_size": [
            _summarize_cell(key, label, size_buckets[key])
            for key, label, _lo, _hi in SIZE_BUCKETS
        ],
        "by_source": [
            _summarize_cell(key, label, source_buckets[key])
            for key, label in SOURCES
        ],
    }


__all__ = [
    "DIRECTIONS",
    "SIZE_BUCKETS",
    "SOURCES",
    "direction_of",
    "size_bucket_of",
    "slice_tier",
    "source_of",
]
