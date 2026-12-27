"""Read every bill on the Bill tracker on congress.gov and store where it stands.

    CONGRESS_API_KEY=... python scripts/update_bills.py

The workflow .github/workflows/update-bills.yml runs this every night at 06:00 UTC,
before the site's export. For each bill in ``bill_tracker/cbo_estimates_read.csv`` it
asks congress.gov's API for that one bill and writes ``bill_tracker/bill_status.json``.
A bill congress.gov does not give keeps its last reading and that reading's date.

CBO's amounts are no part of this job. cbo.gov refuses it, so they come from the
list, where each one was read in CBO's own document. The job does say when
congress.gov links a CBO estimate that the list does not have yet.

Exit codes: 0, 1 when a listed bill has no reading from the last three days, and 2
when there is no key.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bill_tracker.cbo_list import CboEstimate, load_estimates
from bill_tracker.ingestor import fetch_bill
from bill_tracker.status_file import (
    BillRecord,
    is_linked,
    load_records,
    newer_estimate,
    record_from_api,
    save_records,
)
from fiscal_model.time_utils import utc_now

#: A reading older than this fails the job, so that somebody looks.
MAX_AGE = timedelta(days=3)


def read_listed_bills(
    estimates: dict[str, CboEstimate],
    records: dict[str, BillRecord],
    fetch: Callable[[str], dict[str, Any] | None],
    today: date,
) -> tuple[dict[str, BillRecord], list[str]]:
    """Each listed bill's newest reading, and what somebody should look at."""
    readings: dict[str, BillRecord] = {}
    remarks: list[str] = []
    for bill_id, estimate in estimates.items():
        reply = fetch(bill_id)
        try:
            record = record_from_api(reply, today) if reply is not None else None
        except (KeyError, TypeError, ValueError) as error:
            remarks.append(f"{bill_id}: congress.gov's reply has changed ({error!r}).")
            record = None
        if record is None:
            if bill_id in records:
                readings[bill_id] = records[bill_id]
            remarks.append(f"{bill_id}: not read today.")
            continue
        readings[bill_id] = record
        newer = newer_estimate(estimate, record)
        if newer:
            remarks.append(
                f"{bill_id}: CBO published a newer estimate on {newer.published} ({newer.url}). "
                "Read it and update the list."
            )
        elif (
            record.cbo_estimates
            and not is_linked(estimate, record)
            and estimate.unlinked_checked_on is None
        ):
            remarks.append(
                f"{bill_id}: congress.gov links CBO estimates to this bill, and the listed one "
                f"({estimate.cbo_url}) is not among them. Check that it is for this bill, and "
                "put the day in unlinked_checked_on."
            )
    return readings, remarks


def unread(
    estimates: dict[str, CboEstimate], readings: dict[str, BillRecord], today: date
) -> list[str]:
    """The listed bills without a reading from the last three days."""
    return [
        bill_id
        for bill_id in estimates
        if bill_id not in readings or today - readings[bill_id].read_on > MAX_AGE
    ]


def main() -> int:
    api_key = os.environ.get("CONGRESS_API_KEY", "").strip()
    if not api_key:
        print("CONGRESS_API_KEY is not set. A key is free: https://api.congress.gov/sign-up/")
        return 2
    today = utc_now().date()
    estimates = load_estimates()
    readings, remarks = read_listed_bills(
        estimates, load_records(), lambda bill_id: fetch_bill(bill_id, api_key), today
    )
    save_records(readings)

    for bill_id, record in readings.items():
        print(f"{bill_id}: {record.latest_action_date} {record.latest_action}")
    for remark in remarks:
        print(f"::warning::{remark}")
    print(f"Read {sum(r.read_on == today for r in readings.values())} of {len(estimates)} listed bills.")
    late = unread(estimates, readings, today)
    if late:
        print(f"::error::No reading in the last {MAX_AGE.days} days: {', '.join(late)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
