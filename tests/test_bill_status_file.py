"""The nightly reading of the listed bills, and what it says about each one.

Nothing here opens a connection. ``REPLY`` is what congress.gov's API answers for
S. 1582, cut to the parts the job reads.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest
import requests
import yaml

from bill_tracker import ingestor
from bill_tracker.cbo_list import load_estimates
from bill_tracker.status_file import (
    BillRecord,
    LinkedEstimate,
    congress_ends,
    is_linked,
    load_records,
    newer_estimate,
    record_from_api,
    save_records,
    standing,
)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import update_bills  # noqa: E402

REPLY = {
    "cboCostEstimates": [
        {
            "description": "As passed by the Senate on June 17, 2025",
            "pubDate": "2025-07-11T18:49:00Z",
            "title": "S. 1582, GENIUS Act",
            "url": "https://www.cbo.gov/publication/61551",
        }
    ],
    "congress": 119,
    "introducedDate": "2025-05-01",
    "latestAction": {"actionDate": "2025-07-18", "text": "Became Public Law No: 119-27."},
    "number": "1582",
    "originChamber": "Senate",
    "title": "GENIUS Act",
    "type": "S",
}
TODAY = date(2026, 12, 27)


def _record(text: str, read_on: date = TODAY, *linked: LinkedEstimate) -> BillRecord:
    return BillRecord("A bill", text, date(2026, 9, 15), tuple(linked), read_on)


# ------------------------------------------------------------------
# A reading and the file it goes into
# ------------------------------------------------------------------


def test_a_reply_becomes_a_reading():
    record = record_from_api(REPLY, TODAY)
    assert record == BillRecord(
        title="GENIUS Act",
        latest_action="Became Public Law No: 119-27.",
        latest_action_date=date(2025, 7, 18),
        cbo_estimates=(LinkedEstimate(date(2025, 7, 11), "https://www.cbo.gov/publication/61551"),),
        read_on=TODAY,
    )
    assert record.law == "119-27"


def test_a_bill_without_cbo_estimates_has_no_such_key():
    reply = {key: value for key, value in REPLY.items() if key != "cboCostEstimates"}
    assert record_from_api(reply, TODAY).cbo_estimates == ()


@pytest.mark.parametrize(
    "change",
    [
        {"latestAction": None},
        {"latestAction": {"actionDate": "2025-07-18", "text": " "}},
        {"latestAction": {"actionDate": "soon", "text": "Became Public Law No: 119-27."}},
        {"cboCostEstimates": [{"url": "https://www.cbo.gov/publication/61551"}]},
    ],
)
def test_a_reply_that_lacks_what_the_page_needs_is_refused(change: dict):
    with pytest.raises((KeyError, TypeError, ValueError)):
        record_from_api({**REPLY, **change}, TODAY)


def test_the_file_reads_back_as_it_was_written(tmp_path: Path):
    path = tmp_path / "bill_status.json"
    assert load_records(path) == {}
    records = {"s-1582-119": record_from_api(REPLY, TODAY), "hr-10-120": _record("Referred to the Committee.")}
    save_records(records, path)
    assert load_records(path) == records
    assert path.read_text(encoding="utf-8").endswith("}\n")


def test_the_committed_file_loads():
    assert load_records()


# ------------------------------------------------------------------
# Where a bill stands on a day
# ------------------------------------------------------------------


def test_a_congress_ends_on_january_3_of_the_odd_year():
    assert [congress_ends(n) for n in (118, 119, 120)] == [
        date(2025, 1, 3),
        date(2027, 1, 3),
        date(2029, 1, 3),
    ]


@pytest.mark.parametrize(
    ("bill_id", "last_step", "day", "expected"),
    [
        ("hr-1834-119", "Received in the Senate.", date(2027, 1, 3), ("passed_house", None)),
        ("hr-1834-119", "Received in the Senate.", date(2027, 1, 4), ("lapsed", "passed_house")),
        ("s-3119-119", "Hearings held.", date(2027, 1, 4), ("lapsed", "committee")),
        ("hr-1-119", "Became Public Law No: 119-21.", date(2028, 1, 1), ("enacted", None)),
        # The President can still sign a bill that arrived before or just after the end.
        ("hr-9237-119", "Presented to President.", date(2027, 1, 4), ("president", None)),
        ("hr-9237-119", "Presented to President.", date(2027, 2, 2), ("president", None)),
        ("hr-9237-119", "Presented to President.", date(2027, 2, 3), ("lapsed", "president")),
        ("hr-9237-119", "Message on Senate action sent to the House.", date(2027, 1, 4), ("passed_both", None)),
        ("hr-9237-119", "Pocket vetoed by President.", date(2027, 2, 3), ("vetoed", None)),
        # A bill of the next Congress has two years.
        ("hr-1834-120", "Received in the Senate.", date(2027, 1, 4), ("passed_house", None)),
    ],
)
def test_a_bill_lapses_with_its_congress(bill_id: str, last_step: str, day: date, expected: tuple):
    assert standing(bill_id, _record(last_step), day) == expected


@pytest.mark.parametrize(
    "last_step",
    [
        "Vetoed by President.",
        "Pocket Vetoed by President.",
        "The Chair laid before the House the veto message from the President.",
        "On passage, the objections of the President to the contrary notwithstanding Failed by the Yeas and Nays.",
    ],
)
def test_a_veto_is_a_status(last_step: str):
    assert ingestor.bill_status(last_step, "hr") == "vetoed"
    assert "vetoed" in ingestor.BILL_STATUSES


# ------------------------------------------------------------------
# CBO's estimates as congress.gov links them
# ------------------------------------------------------------------


def test_only_an_estimate_newer_than_the_last_look_at_cbo_is_news():
    listed = replace(load_estimates()["s-1582-119"], read_on=date(2026, 12, 26))
    before = LinkedEstimate(date(2026, 12, 26), "https://www.cbo.gov/publication/1")
    after = LinkedEstimate(date(2027, 1, 5), "https://www.cbo.gov/publication/2")
    later = LinkedEstimate(date(2027, 1, 9), "https://www.cbo.gov/publication/3")
    same = LinkedEstimate(date(2027, 1, 12), listed.cbo_url)
    assert newer_estimate(listed, _record("", TODAY, before, same)) is None
    assert newer_estimate(listed, _record("", TODAY, before, later, after, same)) == later


def test_the_listed_estimate_is_recognised_by_its_number_or_its_day():
    listed = replace(load_estimates()["s-1582-119"], cbo_url="https://www.cbo.gov/publication/61551")
    other = LinkedEstimate(date(2020, 1, 1), "https://www.cbo.gov/publication/1")
    assert is_linked(listed, _record("", TODAY, other, LinkedEstimate(date(2020, 1, 1), "https://www.cbo.gov/publication/61551")))
    # Some rows link to CBO's document and not to its page.
    document = replace(listed, cbo_url="https://www.cbo.gov/system/files/2025-07/s1582.pdf")
    assert is_linked(document, _record("", TODAY, LinkedEstimate(listed.published, "https://www.cbo.gov/publication/61551")))
    assert not is_linked(listed, _record("", TODAY, other))


# ------------------------------------------------------------------
# The job
# ------------------------------------------------------------------


@pytest.fixture
def two_bills() -> dict:
    estimates = load_estimates()
    return {bill_id: estimates[bill_id] for bill_id in ("s-1582-119", "hr-1834-119")}


def test_a_bill_that_is_not_read_keeps_its_last_reading(two_bills: dict):
    old = {"hr-1834-119": _record("Received in the Senate.", date(2026, 12, 20)), "s-9-119": _record("Hearings held.")}
    readings, remarks = update_bills.read_listed_bills(
        two_bills, old, lambda bill_id: REPLY if bill_id == "s-1582-119" else None, TODAY
    )
    assert readings["s-1582-119"].read_on == TODAY
    assert readings["hr-1834-119"] == old["hr-1834-119"]
    # A bill that has left the list leaves the file.
    assert set(readings) == set(two_bills)
    assert remarks == ["hr-1834-119: not read today."]


def test_a_reply_in_a_new_shape_does_not_replace_a_reading(two_bills: dict):
    old = {"s-1582-119": _record("Hearings held.", date(2026, 12, 20))}
    readings, remarks = update_bills.read_listed_bills(
        {"s-1582-119": two_bills["s-1582-119"]}, old, lambda _: {"title": "GENIUS Act"}, TODAY
    )
    assert readings == old
    assert "has changed" in remarks[0]


def test_the_job_says_when_the_list_needs_a_look(two_bills: dict):
    genius = {"s-1582-119": replace(two_bills["s-1582-119"], read_on=date(2026, 12, 26))}
    newer = {**REPLY, "cboCostEstimates": [{"pubDate": "2027-01-05T14:00:00Z", "url": "https://www.cbo.gov/publication/2"}]}
    _, remarks = update_bills.read_listed_bills(genius, {}, lambda _: newer, date(2027, 1, 6))
    assert "newer estimate on 2027-01-05" in remarks[0]
    another = {**REPLY, "cboCostEstimates": [{"pubDate": "2025-01-05T14:00:00Z", "url": "https://www.cbo.gov/publication/2"}]}
    _, remarks = update_bills.read_listed_bills(genius, {}, lambda _: another, TODAY)
    assert "not among them" in remarks[0]
    checked = {
        "s-1582-119": replace(genius["s-1582-119"], unlinked_checked_on=date(2026, 12, 27))
    }
    assert update_bills.read_listed_bills(checked, {}, lambda _: another, TODAY)[1] == []
    _, remarks = update_bills.read_listed_bills(checked, {}, lambda _: newer, date(2027, 1, 6))
    assert "newer estimate on 2027-01-05" in remarks[0]


def test_the_job_fails_once_a_bill_has_gone_three_days_unread(
    two_bills: dict, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
):
    path = tmp_path / "bill_status.json"
    today = update_bills.utc_now().date()
    monkeypatch.setenv("CONGRESS_API_KEY", "a-key")
    monkeypatch.setattr(update_bills, "load_estimates", lambda: two_bills)
    monkeypatch.setattr(update_bills, "load_records", lambda: load_records(path))
    monkeypatch.setattr(update_bills, "save_records", lambda records: save_records(records, path))
    monkeypatch.setattr(update_bills, "fetch_bill", lambda bill_id, key: None)

    save_records({bill_id: _record("Hearings held.", today - update_bills.MAX_AGE) for bill_id in two_bills}, path)
    assert update_bills.main() == 0
    late = {**load_records(path), "hr-1834-119": _record("Hearings held.", date(2026, 6, 3))}
    save_records(late, path)
    assert update_bills.main() == 1
    assert "No reading in the last 3 days: hr-1834-119" in capsys.readouterr().out
    # Neither failed night changed what the page shows.
    assert load_records(path) == late

    monkeypatch.setattr(update_bills, "fetch_bill", lambda bill_id, key: REPLY)
    assert update_bills.main() == 0
    assert {record.read_on for record in load_records(path).values()} == {today}


def test_the_job_needs_a_key(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("CONGRESS_API_KEY", raising=False)
    monkeypatch.setattr(update_bills, "save_records", lambda records: pytest.fail("wrote without a key"))
    assert update_bills.main() == 2


def test_one_bill_is_asked_for_by_its_own_address(monkeypatch: pytest.MonkeyPatch):
    asked = []

    class Answer:
        def raise_for_status(self) -> None: ...
        def json(self) -> dict:
            return {"bill": REPLY}

    def get(url: str, **kwargs):
        asked.append((url, kwargs["params"]))
        return Answer()

    monkeypatch.setattr(ingestor.requests, "get", get)
    assert ingestor.fetch_bill("s-1582-119", "a-key") == REPLY
    assert asked == [("https://api.congress.gov/v3/bill/119/s/1582", {"format": "json", "api_key": "a-key"})]


@pytest.mark.parametrize(
    "error",
    [
        requests.HTTPError("503 Server Error for url: https://api.congress.gov/v3/bill?api_key=a-key"),
        requests.ConnectionError("Max retries exceeded with url: /v3/bill/119/s/1582?api_key=a-key"),
        requests.Timeout("Read timed out: /v3/bill/119/s/1582?api_key=a-key"),
    ],
)
def test_a_failed_request_gives_nothing_and_never_logs_the_key(
    error: Exception, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
):
    def get(*_args, **_kwargs):
        raise error

    monkeypatch.setattr(ingestor.requests, "get", get)
    assert ingestor.fetch_bill("s-1582-119", "a-key") is None
    assert "/bill/119/s/1582" in caplog.text
    assert "a-key" not in caplog.text


# ------------------------------------------------------------------
# The workflow
# ------------------------------------------------------------------


def test_a_night_without_congress_gov_still_exports_and_then_fails_the_job():
    workflow = yaml.safe_load((ROOT / ".github" / "workflows" / "update-bills.yml").read_text(encoding="utf-8"))
    steps = workflow["jobs"]["update-bills"]["steps"]
    commands = [step.get("run", "") for step in steps]
    reading = next(i for i, run in enumerate(commands) if "scripts/update_bills.py" in run)
    export = next(i for i, run in enumerate(commands) if "scripts/export_static.py" in run)
    commit = next(i for i, run in enumerate(commands) if "commit-and-push-nightly-data.sh" in run)
    assert reading < export < commit < len(steps) - 1
    assert steps[reading]["continue-on-error"] is True
    assert steps[-1]["if"] == f"steps.{steps[reading]['id']}.outcome == 'failure'"
    assert "exit 1" in steps[-1]["run"]


def test_the_nightly_commit_holds_the_readings_and_the_export_only():
    script = (ROOT / ".github" / "scripts" / "commit-and-push-nightly-data.sh").read_text(encoding="utf-8")
    assert "PATHS=(bill_tracker/bill_status.json site_data)" in script
    assert "bills.db" not in script
