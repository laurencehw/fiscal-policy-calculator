"""
What other organizations published for each part of a bill.

A page that scores a whole bill shows its own amount for each part beside theirs. The list
is ``data_files/validation/bill_parts.csv``, copied by hand from the pages it links to. It is
for reading only. The comparison that counts in the accuracy figures is the one for the
whole bill, in :mod:`fiscal_model.validation.scenarios`.
"""

from __future__ import annotations

import csv
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from pathlib import Path

LIST_PATH = Path(__file__).parents[1] / "data_files" / "validation" / "bill_parts.csv"


@dataclass(frozen=True)
class PublishedParts:
    """One organization's amounts for the parts of a bill, in billions of dollars."""

    source: str
    #: The day the page is dated, "2026-03-16".
    published: str
    first_year: int
    last_year: int
    url: str
    #: The projection behind the figures and the year in which the policy begins in them. Named
    #: only where their years are not the page's. Without them the page has no amounts of the
    #: calculator's own for those years.
    projection: str
    starts: int | None
    #: By part. Plus raises the deficit.
    billions: Mapping[str, float]

    @property
    def total(self) -> float:
        return sum(self.billions.values())


@cache
def _by_preset() -> dict[str, tuple[PublishedParts, ...]]:
    with LIST_PATH.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(line for line in handle if not line.startswith("#")))
    found: dict[str, dict[tuple[str, ...], dict[str, float]]] = {}
    for row in rows:
        document = (
            row["source"],
            row["published"],
            row["first_year"],
            row["last_year"],
            row["url"],
            row["projection"],
            row["starts"],
        )
        amounts = found.setdefault(row["preset_id"], {}).setdefault(document, {})
        if row["part"] in amounts:
            raise ValueError(f"{row['preset_id']}: {row['source']} has {row['part']} twice")
        amounts[row["part"]] = float(row["billions"])
    return {
        preset_id: tuple(
            PublishedParts(
                source=source,
                published=published,
                first_year=int(first),
                last_year=int(last),
                url=url,
                projection=projection,
                starts=int(starts) if starts else None,
                billions=amounts,
            )
            for (source, published, first, last, url, projection, starts), amounts in documents.items()
        )
        for preset_id, documents in found.items()
    }


def published_parts(preset_id: str) -> tuple[PublishedParts, ...]:
    """Every organization that prints the parts of this page's bill, in the list's order."""
    return _by_preset().get(preset_id, ())


__all__ = ["LIST_PATH", "PublishedParts", "published_parts"]
