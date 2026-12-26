"""Which CBO projection the calculator runs on.

CBO publishes a new ten-year projection about once a year. Everything here that
starts from CBO's tables asks this module which edition to read: the baseline,
the tax parameters, incomes, receipts, prices and the IRS's budget.

**On the day of a new edition**, add it to :data:`EDITIONS` and change
:data:`LIVE_EDITION`. ``docs/BASELINE_ROLLOVER.md`` has the other steps.

**A comparison with a published estimate does not follow.** It runs on the
projection in use when that estimate was made, because a new projection says
nothing about how close the calculator came. The functions that score those rows
run inside :func:`on_edition`, which names another edition for the length of one
call.

This module imports nothing from the package, so every module can use it.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import date

_MONTHS = {
    "jan": "January",
    "feb": "February",
    "mar": "March",
    "apr": "April",
    "may": "May",
    "jun": "June",
    "jul": "July",
    "aug": "August",
    "sep": "September",
    "oct": "October",
    "nov": "November",
    "dec": "December",
}


@dataclass(frozen=True)
class Edition:
    """One CBO projection whose tables are in this repository."""

    #: The day CBO published the report.
    published: date
    #: First of the ten fiscal years a score on this edition covers.
    first_year: int
    #: The report, as a citation.
    document: str


EDITIONS: dict[str, Edition] = {
    "cbo_feb_2024": Edition(
        published=date(2024, 2, 7),
        first_year=2025,
        document=(
            "CBO, The Budget and Economic Outlook: 2024 to 2034 (February 2024), "
            "publication 59710"
        ),
    ),
    "cbo_jan_2025": Edition(
        published=date(2025, 1, 17),
        first_year=2025,
        document=(
            "CBO, The Budget and Economic Outlook: 2025 to 2035 (January 2025), "
            "publication 61172; baseline tables B-1, B-4 and B-5 plus the economic "
            "projections in the accompanying data files (publication 60870)"
        ),
    ),
    "cbo_feb_2026": Edition(
        published=date(2026, 2, 11),
        first_year=2026,
        document="CBO, The Budget and Economic Outlook: 2026 to 2036 (February 2026)",
    ),
}

#: The edition the site, the API, Ask and the older app run on.
LIVE_EDITION = "cbo_feb_2026"

#: The edition a comparison row runs on, unless the row names another. It stays
#: when :data:`LIVE_EDITION` changes: the rows on file were registered and
#: scored on this one.
COMPARISON_EDITION = "cbo_feb_2026"

_named: ContextVar[str | None] = ContextVar("cbo_edition", default=None)


def current_edition() -> str:
    """Key of the edition in use: the live one, unless :func:`on_edition` names another."""
    return _named.get() or LIVE_EDITION


@contextmanager
def on_edition(key: str) -> Iterator[None]:
    """Run on another edition, for a ``with`` block or as a decorator.

    The name belongs to the call that sets it, so a page scored at the same
    moment in another thread keeps the live edition.
    """
    if key not in EDITIONS:
        raise KeyError(f"no CBO edition {key!r}; the ones on file are {sorted(EDITIONS)}")
    token = _named.set(key)
    try:
        yield
    finally:
        _named.reset(token)


def edition_label(key: str | None = None, *, short: bool = False) -> str:
    """The edition's name on a page: ``"February 2026"``, or ``"Feb 2026"`` if short.

    ``None`` is the edition in use. Older editions that only a comparison reads,
    such as ``"cbo_apr_2018"``, have names too.
    """
    _source, month, year = (key or current_edition()).split("_")
    return f"{month.capitalize() if short else _MONTHS[month]} {year}"


def live_first_year() -> int:
    """First of the ten fiscal years every page covers."""
    return EDITIONS[LIVE_EDITION].first_year


__all__ = [
    "COMPARISON_EDITION",
    "EDITIONS",
    "LIVE_EDITION",
    "Edition",
    "current_edition",
    "edition_label",
    "live_first_year",
    "on_edition",
]
