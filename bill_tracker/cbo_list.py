"""The CBO cost estimates on the Bill tracker, each one read in CBO's own document.

``cbo_estimates_read.csv`` holds them, one row per bill, and is the only place an
amount on the tracker comes from. Nothing fills it automatically: cbo.gov refuses
the nightly job, and matching an estimate to a bill by its title is how the list
before this one came to put most of its amounts beside the wrong bill. To add a
row, open CBO's document and copy the bill, the version CBO estimated, the date,
the years and the totals from it.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

LIST_PATH = Path(__file__).with_name("cbo_estimates_read.csv")

#: Bills and joint resolutions. CBO writes no cost estimate for the resolutions
#: that cannot become law.
_BILL_ID = re.compile(r"(hr|s|hjres|sjres)-[1-9]\d*-\d+")
_CBO_SITE = "https://www.cbo.gov/"


@dataclass(frozen=True)
class CboEstimate:
    """One estimate, in the units CBO prints: millions of dollars."""

    bill_id: str
    name: str
    version: str
    published: date
    first_year: int
    last_year: int
    #: None where CBO's document prints only the effect on the deficit.
    direct_spending_millions: float | None
    revenues_millions: float | None
    #: Positive raises the deficit.
    deficit_millions: float
    #: Spending that needs a later appropriation; not part of the deficit effect.
    later_appropriations_millions: float | None
    cbo_url: str
    document_url: str
    read_on: date
    #: What has happened to the bill since, and where that was read. Often empty.
    note: str = ""
    note_url: str = ""
    #: The day somebody checked a document that congress.gov does not link to the bill.
    unlinked_checked_on: date | None = None


def _amount(text: str) -> float | None:
    return float(text) if text.strip() else None


def _estimate(row: dict[str, str]) -> CboEstimate:
    deficit = _amount(row["deficit_millions"])
    if deficit is None:
        raise ValueError("no effect on the deficit")
    return CboEstimate(
        bill_id=row["bill_id"],
        name=row["name"],
        version=row["version"],
        published=date.fromisoformat(row["published"]),
        first_year=int(row["first_year"]),
        last_year=int(row["last_year"]),
        direct_spending_millions=_amount(row["direct_spending_millions"]),
        revenues_millions=_amount(row["revenues_millions"]),
        deficit_millions=deficit,
        later_appropriations_millions=_amount(row["later_appropriations_millions"]),
        cbo_url=row["cbo_url"],
        document_url=row["document_url"],
        read_on=date.fromisoformat(row["read_on"]),
        note=row["note"],
        note_url=row["note_url"],
        unlinked_checked_on=(
            date.fromisoformat(row["unlinked_checked_on"]) if row["unlinked_checked_on"] else None
        ),
    )


def _problem(estimate: CboEstimate) -> str | None:
    """What is wrong with a row, or None."""
    if not _BILL_ID.fullmatch(estimate.bill_id):
        return "not the id of a bill or joint resolution"
    if not (estimate.name.strip() and estimate.version.strip()):
        return "no name or no version"
    if not all(url.startswith(_CBO_SITE) for url in (estimate.cbo_url, estimate.document_url)):
        return "a link that is not CBO's"
    # CBO's estimates run to the end of the tenth year after the budget year, and
    # some add the year in progress.
    if estimate.last_year - estimate.first_year not in (9, 10):
        return "years that are not a ten-year estimate's"
    if bool(estimate.note) != estimate.note_url.startswith("https://"):
        return "a note without its link"
    if estimate.published > estimate.read_on:
        return "read before it was published"
    spending, revenues = estimate.direct_spending_millions, estimate.revenues_millions
    if (spending is None) != (revenues is None):
        return "only one of spending and revenue"
    if spending is not None and revenues is not None:
        if abs(spending - revenues - estimate.deficit_millions) > 0.5:
            return "a total that is not spending less revenue"
    return None


def load_estimates(path: Path = LIST_PATH) -> dict[str, CboEstimate]:
    """Every estimate on the list by bill id. Raises ValueError on a bad row."""
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(line for line in handle if not line.startswith("#")))
    estimates: dict[str, CboEstimate] = {}
    for row in rows:
        bill_id = row["bill_id"]
        try:
            estimate = _estimate(row)
        except ValueError as error:
            raise ValueError(f"{path.name}, {bill_id}: {error}") from error
        problem = "listed twice" if bill_id in estimates else _problem(estimate)
        if problem:
            raise ValueError(f"{path.name}, {bill_id}: {problem}")
        estimates[bill_id] = estimate
    return estimates
