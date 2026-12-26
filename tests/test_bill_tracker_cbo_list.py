"""The Bill tracker prints only amounts somebody read in CBO's own document.

Until December 26, 2026 it printed 147 amounts from a file typed in by hand, and most
of them belonged to other bills (``planning/lanes/REVIEW_bill_tracker_amounts.md``).
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pytest

from bill_tracker.cbo_list import LIST_PATH, load_estimates
from bill_tracker.database import BillDatabase
from bill_tracker.ingestor import BILL_STATUSES, bill_status

ROOT = Path(__file__).resolve().parents[1]
BILLS_DB = ROOT / "fiscal_model" / "data_files" / "bills.db"

#: Bills whose official title says too little, so the list describes them instead.
DESCRIBED = {"hr-1-119", "hr-1834-119", "hjres-25-119", "s-1533-119"}

HEADER = (
    "bill_id,name,version,published,first_year,last_year,direct_spending_millions,"
    "revenues_millions,deficit_millions,later_appropriations_millions,cbo_url,document_url,read_on,"
    "note,note_url"
)
GOOD_ROW = {
    "bill_id": "hr-10-119",
    "name": "An Act",
    "version": "As introduced",
    "published": "2026-01-02",
    "first_year": "2026",
    "last_year": "2035",
    "direct_spending_millions": "5",
    "revenues_millions": "-7",
    "deficit_millions": "12",
    "later_appropriations_millions": "",
    "cbo_url": "https://www.cbo.gov/publication/1",
    "document_url": "https://www.cbo.gov/system/files/2026-01/hr10.pdf",
    "read_on": "2026-01-03",
    "note": "",
    "note_url": "",
}


def _list_file(tmp_path: Path, *rows: dict[str, str]) -> Path:
    path = tmp_path / "list.csv"
    lines = [",".join(row[column] for column in HEADER.split(",")) for row in rows]
    path.write_text("# a comment\n" + "\n".join([HEADER, *lines]) + "\n", encoding="utf-8")
    return path


def _titles() -> dict[str, str]:
    conn = sqlite3.connect(f"file:{BILLS_DB}?mode=ro", uri=True)
    try:
        return dict(conn.execute("SELECT bill_id, title FROM bills"))
    finally:
        conn.close()


def _words(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", re.sub(r"['’]", "", text.lower())))


def test_every_amount_sits_beside_its_own_bill():
    """The old file failed here: 115 of the 147 amounts carried another bill's name."""
    titles = _titles()
    estimates = load_estimates()
    assert set(estimates) <= set(titles), "a listed bill the database lacks has no status to show"
    assert DESCRIBED <= set(estimates)
    for bill_id, estimate in estimates.items():
        if bill_id not in DESCRIBED:
            assert _words(estimate.name) == _words(titles[bill_id]), bill_id


def test_an_amount_i_can_check_by_heart():
    law = load_estimates()["hr-1-119"]
    assert (law.first_year, law.last_year, law.deficit_millions) == (2025, 2034, 3_394_444)
    assert law.cbo_url == "https://www.cbo.gov/publication/61570"


def test_the_newest_estimate_is_the_one_listed():
    """CBO put this bill at $78.1 billion as introduced and at $12.8 billion as the House changed it."""
    star = load_estimates()["hr-2102-119"]
    assert (star.version, star.deficit_millions) == ("As modified by H. Res. 1247", 12_750)
    assert star.later_appropriations_millions == 7_450
    assert "H.R. 9237" in star.note


def test_a_good_row_reads(tmp_path: Path):
    (estimate,) = load_estimates(_list_file(tmp_path, GOOD_ROW)).values()
    assert estimate.deficit_millions == 12
    assert estimate.later_appropriations_millions is None
    rounded = {**GOOD_ROW, "direct_spending_millions": "", "revenues_millions": ""}
    (estimate,) = load_estimates(_list_file(tmp_path, rounded)).values()
    assert estimate.direct_spending_millions is None


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"bill_id": "hconres-14-119"}, "not the id of a bill"),
        ({"bill_id": "HR 10"}, "not the id of a bill"),
        ({"name": ""}, "no name"),
        ({"cbo_url": "https://example.com/1"}, "not CBO's"),
        ({"last_year": "2030"}, "not a ten-year estimate's"),
        ({"published": "2026-02-01"}, "read before it was published"),
        ({"revenues_millions": ""}, "only one of spending and revenue"),
        ({"deficit_millions": "-12"}, "not spending less revenue"),
        ({"deficit_millions": ""}, "no effect on the deficit"),
        ({"note": "It passed inside another bill."}, "a note without its link"),
        ({"note_url": "https://www.congress.gov/"}, "a note without its link"),
    ],
)
def test_a_bad_row_is_refused_by_name(tmp_path: Path, change: dict[str, str], message: str):
    row = {**GOOD_ROW, **change}
    with pytest.raises(ValueError, match=message) as error:
        load_estimates(_list_file(tmp_path, row))
    assert row["bill_id"] in str(error.value)


def test_a_bill_cannot_be_listed_twice(tmp_path: Path):
    with pytest.raises(ValueError, match="listed twice"):
        load_estimates(_list_file(tmp_path, GOOD_ROW, GOOD_ROW))


def test_the_hand_made_file_and_the_code_that_guessed_matches_are_gone():
    assert LIST_PATH.name == "cbo_estimates_read.csv"
    assert not (ROOT / "bill_tracker" / "cbo_manual_scores.json").exists()
    assert not (ROOT / "bill_tracker" / "cbo_fetcher.py").exists()
    for path in (ROOT / "scripts" / "update_bills.py", ROOT / ".github" / "workflows" / "update-bills.yml"):
        assert "cbo-f" not in path.read_text(encoding="utf-8"), path.name


@pytest.mark.parametrize(
    ("bill_type", "action", "status"),
    [
        ("hr", "Referred to the House Committee on Ways and Means.", "committee"),
        ("s", "Read twice and referred to the Committee on Finance.", "committee"),
        ("hr", "Subcommittee Hearings Held", "committee"),
        ("hr", "Ordered to be Reported (Amended) by the Yeas and Nays: 27 - 16.", "reported"),
        ("hr", "Placed on the Union Calendar, Calendar No. 357.", "reported"),
        ("s", "Placed on Senate Legislative Calendar under General Orders. Calendar No. 429.", "reported"),
        ("s", "Read the second time. Placed on Senate Legislative Calendar under General Orders.", "calendar"),
        # Each of these House bills had been listed as "Introduced" or "In committee".
        ("hr", "Received in the Senate.", "passed_house"),
        ("hr", "Received in the Senate and Read twice and referred to the Committee on Finance.", "passed_house"),
        ("hr", "Read the second time. Placed on Senate Legislative Calendar under General Orders.", "passed_house"),
        ("hr", "Motion by Senator Tillis to reconsider the vote by which cloture was not invoked.", "passed_house"),
        ("hr", "Motion to reconsider laid on the table Agreed to without objection.", "passed_house"),
        ("s", "Held at the desk.", "passed_senate"),
        ("s", "Passed Senate with an amendment by Unanimous Consent.", "passed_senate"),
        ("s", "Message on Senate action sent to the House.", "passed_senate"),
        ("hr", "Passed Senate without amendment by Unanimous Consent.", "passed_both"),
        ("s", "Motion to reconsider laid on the table Agreed to without objection.", "passed_both"),
        ("hr", "Presented to President.", "president"),
        ("hjres", "Became Public Law No: 119-5.", "enacted"),
        ("hr", "Became Private Law No: 119-1.", "enacted"),
        ("hr", "Sponsor introductory remarks on measure. (CR H1)", "introduced"),
    ],
)
def test_a_status_follows_the_last_step_and_the_chamber_a_bill_began_in(bill_type, action, status):
    assert status in BILL_STATUSES
    assert bill_status(action, bill_type) == status


def test_an_older_database_loses_its_typed_in_amounts_once(tmp_path: Path):
    path = tmp_path / "bills.db"
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE bills (
            bill_id TEXT PRIMARY KEY, congress INTEGER, chamber TEXT, number TEXT, bill_type TEXT,
            title TEXT, sponsor TEXT, introduced_date TEXT, latest_action TEXT, latest_action_date TEXT,
            status TEXT, crs_subjects TEXT, summary TEXT, url TEXT, has_cbo_score INTEGER DEFAULT 0,
            last_fetched TEXT
        );
        CREATE TABLE cbo_estimates (id INTEGER PRIMARY KEY, bill_id TEXT, ten_year_cost_billions REAL);
        INSERT INTO bills (bill_id, bill_type, latest_action, status, has_cbo_score)
            VALUES ('hr-10-119', 'hr', 'Received in the Senate.', 'introduced', 1);
        INSERT INTO cbo_estimates (bill_id, ten_year_cost_billions) VALUES ('hr-10-119', 99);
        """
    )
    conn.commit()
    conn.close()
    for _ in range(2):
        db = BillDatabase(str(path))
        bill = db.get_bill("hr-10-119")
        assert (bill["status"], bill["has_cbo_score"]) == ("passed_house", 0)
        assert db.get_cbo_score("hr-10-119") is None
        assert db.get_fiscal_impact_map().get("hr-10-119") is None
    conn = sqlite3.connect(path)
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    conn.close()
    assert "cbo_estimates" not in tables
