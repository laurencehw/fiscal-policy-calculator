"""congress.gov's record of each listed bill, as the nightly job last read it.

``bill_status.json`` has an entry for every bill in ``cbo_estimates_read.csv`` that
has been read: its title, its last step, the law it became, the CBO estimates that
congress.gov links to it, and the day of the reading. ``scripts/update_bills.py``
writes the file and the site's export reads it.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from .cbo_list import CboEstimate
from .ingestor import bill_status

STATUS_PATH = Path(__file__).with_name("bill_status.json")

#: How long a bill that both chambers passed keeps its status once its Congress is
#: over. The President has ten days, Sundays excepted, from the day a bill arrives,
#: and the last ones can arrive after the end (CRS IN11569).
SIGNING_DAYS = 30

_LAW = re.compile(r"became (?:public|private) law no: (\d+-\d+)", re.IGNORECASE)
_CBO_PUBLICATION = re.compile(r"cbo\.gov/publication/(\d+)")


@dataclass(frozen=True)
class LinkedEstimate:
    """A CBO estimate that congress.gov links to a bill."""

    published: date
    url: str


@dataclass(frozen=True)
class BillRecord:
    """One bill as congress.gov showed it on ``read_on``."""

    title: str
    latest_action: str
    latest_action_date: date
    #: "119-21" once the bill is a law.
    law: str | None
    cbo_estimates: tuple[LinkedEstimate, ...]
    read_on: date


def record_from_api(bill: dict[str, Any], read_on: date) -> BillRecord:
    """A reading from the ``bill`` object of the API's item endpoint.

    Raises KeyError, TypeError or ValueError when the reply lacks something the
    page needs, so that a changed reply cannot replace a good reading.
    """
    action = bill["latestAction"]
    text = action["text"].strip()
    if not text:
        raise ValueError("no last step")
    laws = bill.get("laws") or []
    return BillRecord(
        title=bill["title"],
        latest_action=text,
        latest_action_date=date.fromisoformat(action["actionDate"][:10]),
        law=laws[0]["number"] if laws else law_number(text),
        cbo_estimates=tuple(
            LinkedEstimate(published=date.fromisoformat(item["pubDate"][:10]), url=item["url"])
            for item in bill.get("cboCostEstimates") or []
        ),
        read_on=read_on,
    )


def law_number(latest_action: str) -> str | None:
    """The law's number where the last step names one ("Became Public Law No: 119-21.")."""
    match = _LAW.search(latest_action)
    return match.group(1) if match else None


def load_records(path: Path = STATUS_PATH) -> dict[str, BillRecord]:
    """Every reading in the file by bill id."""
    if not path.exists():
        return {}
    return {
        bill_id: BillRecord(
            title=entry["title"],
            latest_action=entry["latest_action"],
            latest_action_date=date.fromisoformat(entry["latest_action_date"]),
            law=entry["law"],
            cbo_estimates=tuple(
                LinkedEstimate(published=date.fromisoformat(item["published"]), url=item["url"])
                for item in entry["cbo_estimates"]
            ),
            read_on=date.fromisoformat(entry["read_on"]),
        )
        for bill_id, entry in json.loads(path.read_text(encoding="utf-8")).items()
    }


def save_records(records: dict[str, BillRecord], path: Path = STATUS_PATH) -> None:
    entries = {bill_id: asdict(records[bill_id]) for bill_id in sorted(records)}
    text = json.dumps(entries, indent=2, ensure_ascii=False, default=date.isoformat)
    path.write_text(text + "\n", encoding="utf-8")


def congress_ends(congress: int) -> date:
    """The last day of a Congress: January 3 of the odd year (20th Amendment, section 1)."""
    return date(1789 + 2 * congress, 1, 3)


def standing(bill_id: str, record: BillRecord, today: date) -> tuple[str, str | None]:
    """Where a bill stands on a day and, if it has lapsed, how far it had come."""
    bill_type, _, congress = bill_id.split("-")
    status = "enacted" if record.law else bill_status(record.latest_action, bill_type)
    if status in ("enacted", "vetoed"):
        return status, None
    # The President can still sign a bill that both chambers passed before the end.
    grace = SIGNING_DAYS if status in ("passed_both", "president") else 0
    if today > congress_ends(int(congress)) + timedelta(days=grace):
        return "lapsed", status
    return status, None


def _publication(url: str) -> str:
    """CBO's number for a publication, or the address itself where it has none."""
    match = _CBO_PUBLICATION.search(url)
    return match.group(1) if match else url


def newer_estimate(estimate: CboEstimate, record: BillRecord) -> LinkedEstimate | None:
    """The newest CBO estimate linked to the bill since CBO's page was last read for it."""
    later = [
        linked
        for linked in record.cbo_estimates
        if linked.published > estimate.read_on
        and _publication(linked.url) != _publication(estimate.cbo_url)
    ]
    return max(later, key=lambda linked: linked.published, default=None)


def is_linked(estimate: CboEstimate, record: BillRecord) -> bool:
    """Whether congress.gov links the listed estimate to this bill.

    Some rows link to CBO's document and not to its page, so the day of
    publication counts as well.
    """
    return any(
        _publication(linked.url) == _publication(estimate.cbo_url)
        or linked.published == estimate.published
        for linked in record.cbo_estimates
    )
