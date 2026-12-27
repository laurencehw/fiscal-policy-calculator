"""
congress.gov: one bill's record from its API, and where the bill stands.

API docs: https://github.com/LibraryOfCongress/api.congress.gov
The key is free (https://api.congress.gov/sign-up/). The nightly job reads it
from the CONGRESS_API_KEY environment variable.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import requests

from fiscal_model.time_utils import utc_now

logger = logging.getLogger(__name__)

CONGRESS_API_BASE = "https://api.congress.gov/v3"

#: Where a bill can stand, in the order a bill moves. ``bill_status`` returns one.
BILL_STATUSES = (
    "introduced",
    "committee",
    "reported",
    "calendar",
    "passed_house",
    "passed_senate",
    "passed_both",
    "president",
    "vetoed",
    "enacted",
)

#: congress.gov's words for a step that comes after the second chamber has acted.
_SECOND_CHAMBER_ACTED = {
    "house": ("passed senate", "message on senate action", "message on house action", "agree to the senate amendment"),
    "senate": ("message on house action", "house message", "message from the house", "motion to reconsider laid on the table"),
}
#: And for a step that comes after the first chamber has passed the bill.
_FIRST_CHAMBER_PASSED = {
    "house": ("passed house", "passed/agreed to in house", "senat", "cloture", "motion to reconsider"),
    "senate": (
        "passed senate",
        "passed/agreed to in senate",
        "and passed",
        "message on senate action",
        "in the house",
        "held at the desk",
        "union calendar",
        "house calendar",
    ),
}
_COMMITTEE_WORDS = ("committee", "hearings held", "referred", "markup", "mark-up")
#: A veto, and the vote on whether to pass the bill over it.
_VETO_WORDS = ("vetoed by president", "veto message", "objections of the president")


def bill_status(latest_action: str, bill_type: str) -> str:
    """Where a bill or joint resolution stands, from the text of its last step.

    The chamber a bill began in matters: "Read twice and referred to the Committee
    on Finance" is a Senate bill's first day, and a House bill that says "Received
    in the Senate" before it has already passed the House.
    """
    text = latest_action.lower()
    origin = "house" if bill_type.lower().startswith("h") else "senate"
    if "became public law" in text or "became private law" in text or "signed by president" in text:
        return "enacted"
    if any(words in text for words in _VETO_WORDS):
        return "vetoed"
    if "presented to president" in text or "cleared for white house" in text:
        return "president"
    if any(words in text for words in _SECOND_CHAMBER_ACTED[origin]):
        return "passed_both"
    if any(words in text for words in _FIRST_CHAMBER_PASSED[origin]):
        return f"passed_{origin}"
    # A Senate bill read a second time went to the calendar without a committee's vote.
    if any(words in text for words in ("read the second time", "motion to proceed", "cloture")):
        return "calendar"
    if any(
        words in text
        for words in ("ordered to be reported", "reported by", "calendar", "rules committee resolution")
    ):
        return "reported"
    if any(words in text for words in _COMMITTEE_WORDS):
        return "committee"
    return "introduced"


@dataclass
class BillMetadata:
    """Metadata for a single bill from congress.gov."""

    bill_id: str                         # e.g. "hr-1234-119"
    congress: int                        # 119
    chamber: str                         # "house" | "senate"
    number: str                          # "1234"
    bill_type: str                       # "hr" | "s" | "hjres" | "sjres"
    title: str
    sponsor: str
    introduced_date: datetime | None
    latest_action: str
    latest_action_date: datetime | None
    status: str                          # one of BILL_STATUSES
    crs_subjects: list[str] = field(default_factory=list)
    summary: str | None = None
    url: str = ""
    last_fetched: datetime = field(default_factory=utc_now)


#: congress.gov's path segment for each legislation type. The chamber alone is
#: not enough: H.Con.Res. 14 lives at ``house-concurrent-resolution/14`` and
#: ``house-bill/14`` is H.R. 14, a different measure.
CONGRESS_GOV_PATH: dict[str, str] = {
    "hr": "house-bill",
    "s": "senate-bill",
    "hres": "house-resolution",
    "sres": "senate-resolution",
    "hjres": "house-joint-resolution",
    "sjres": "senate-joint-resolution",
    "hconres": "house-concurrent-resolution",
    "sconres": "senate-concurrent-resolution",
}


def congress_gov_url(congress: int, bill_type: str, number: str) -> str | None:
    """The congress.gov page for one measure, or ``None`` for an unknown type."""
    segment = CONGRESS_GOV_PATH.get((bill_type or "").lower())
    if segment is None or not str(number).strip():
        return None
    return f"https://www.congress.gov/bill/{_ordinal(int(congress))}-congress/{segment}/{number}"


def fetch_bill(bill_id: str, api_key: str) -> dict[str, Any] | None:
    """congress.gov's record of one bill ("hr-1-119"), or None when it does not give one."""
    bill_type, number, congress = bill_id.split("-")
    path = f"/bill/{congress}/{bill_type}/{number}"
    try:
        reply = requests.get(
            CONGRESS_API_BASE + path, params={"format": "json", "api_key": api_key}, timeout=30
        )
        reply.raise_for_status()
        return reply.json()["bill"]
    except (requests.RequestException, KeyError, TypeError, ValueError) as error:
        # The error's own text holds the address, and the address holds the key.
        status = getattr(getattr(error, "response", None), "status_code", None)
        logger.warning("congress.gov did not give %s: %s", path, status or type(error).__name__)
        return None


def _ordinal(n: int) -> str:
    """119 → '119th'"""
    suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    if 11 <= (n % 100) <= 13:
        suffix = "th"
    return f"{n}{suffix}"
