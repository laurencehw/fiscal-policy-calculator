"""One switch says which CBO projection the site runs on (``fiscal_model/edition.py``).

What follows the switch, what stays, and what a new edition needs before the
switch can move. ``scripts/rehearse_new_edition.py`` tries the whole move.
"""

from __future__ import annotations

import ast
import csv
import json
import re
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from fiscal_model.app_data import PRESET_POLICIES
from fiscal_model.baseline import BaselineVintage
from fiscal_model.edition import (
    COMPARISON_EDITION,
    EDITIONS,
    LIVE_EDITION,
    current_edition,
    edition_label,
    live_first_year,
    on_edition,
)
from fiscal_model.models.base import build_scorer_for_start_year
from fiscal_model.preset_handler import create_policy_from_preset
from fiscal_model.preset_ids import ALL_ID_BY_LABEL
from fiscal_model.scoring import FiscalPolicyScorer
from scripts.rehearse_new_edition import TABLES, exported_texts

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "fiscal_model" / "data_files"


# -- the switch ---------------------------------------------------------------


def test_a_named_edition_lasts_for_one_block():
    assert current_edition() == LIVE_EDITION
    with on_edition("cbo_feb_2024"):
        assert current_edition() == "cbo_feb_2024"
        with on_edition("cbo_jan_2025"):
            assert current_edition() == "cbo_jan_2025"
        assert current_edition() == "cbo_feb_2024"
    assert current_edition() == LIVE_EDITION


def test_an_error_inside_the_block_does_not_leave_the_edition_behind():
    with pytest.raises(ZeroDivisionError), on_edition("cbo_feb_2024"):
        _ = 1 / 0
    assert current_edition() == LIVE_EDITION


def test_a_page_scored_at_the_same_moment_keeps_the_live_edition():
    seen = []
    with on_edition("cbo_feb_2024"):
        page = threading.Thread(target=lambda: seen.append(current_edition()))
        page.start()
        page.join()
    assert seen == [LIVE_EDITION]


def test_an_edition_that_is_not_on_file_is_refused():
    with pytest.raises(KeyError, match="cbo_feb_1999"), on_edition("cbo_feb_1999"):
        pass


def test_labels():
    assert edition_label("cbo_feb_2026") == "February 2026"
    assert edition_label("cbo_feb_2026", short=True) == "Feb 2026"
    assert edition_label("cbo_apr_2018") == "April 2018"  # read by one comparison only
    with on_edition("cbo_jan_2025"):
        assert edition_label() == "January 2025"


# -- what a new edition needs -------------------------------------------------


def test_the_typed_list_of_editions_matches():
    assert {vintage.value for vintage in BaselineVintage} == set(EDITIONS)


#: Lines that CBO has stopped publishing and that no score on a newer edition reads.
DROPPED = {"rev_excise_health_care", "tp_personal_exemption"} | {
    f"{line}_{status}"
    for line in ("tp_itemized_limit", "tp_pep_threshold")
    for status in ("single", "mfj", "mfs", "hoh")
}


def _whole_lines(table: str, year_column: str, edition: str) -> set[str]:
    """The lines of a table that have a figure for each of an edition's ten years."""
    years: dict[str, set[int]] = {}
    with (DATA / table).open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(line for line in file if not line.startswith("#")):
            if row["vintage"] == edition:
                years.setdefault(row["variable"], set()).add(int(row[year_column]))
    first = EDITIONS[edition].first_year
    return {name for name, on_file in years.items() if on_file.issuperset(range(first, first + 10))}


def _edition_before(edition: str) -> str:
    older = [key for key in EDITIONS if EDITIONS[key].published < EDITIONS[edition].published]
    return max(older, key=lambda key: EDITIONS[key].published)


@pytest.mark.parametrize(("table", "year_column"), TABLES.items())
def test_the_live_edition_has_every_line_of_the_one_before(table, year_column):
    """The budget table counts an absent line as zero, and the script that copies
    CBO's file only prints a note about it."""
    now = _whole_lines(table, year_column, LIVE_EDITION)
    assert now, f"{table} has no line that covers the ten years of {LIVE_EDITION}"
    gone = sorted(_whole_lines(table, year_column, _edition_before(LIVE_EDITION)) - now - DROPPED)
    assert not gone, f"{table} has no {edition_label(LIVE_EDITION)} figures for {gone}"
    back = sorted(DROPPED & now)
    assert not back, f"CBO publishes {back} again"


def test_the_irs_budget_covers_the_live_ten_years():
    from fiscal_model.enforcement import irs_outlays, last_year

    assert irs_outlays(LIVE_EDITION)
    assert irs_outlays(LIVE_EDITION).keys() >= irs_outlays(COMPARISON_EDITION).keys()
    assert last_year(LIVE_EDITION) >= live_first_year() + 9


#: Modules that may name the live edition, and why. Anything else has to ask
#: ``current_edition()``, or the next switch leaves it behind.
NAMES_AN_EDITION = {
    "fiscal_model/edition.py": "the switch",
    "fiscal_model/baseline.py": "the typed list, and figures from before CBO's tables were on file",
    "fiscal_model/bonus_depreciation.py": "the projection that each of the Joint Committee's lists is built on",
    "fiscal_model/corporate.py": "the document each edition's receipts come from",
    "fiscal_model/economic_feedback.py": "the projection behind each of CBO's published examples",
    "fiscal_model/income_classes.py": "CBO's last counted year, in which its lines are set beside the IRS's",
    "fiscal_model/law_of_2017.py": "the projection that has the 2025 law's amounts",
    "fiscal_model/microsim/population.py": "the law of 2023, the year of the household file",
    "fiscal_model/ptc.py": "CBO and JCT publish the table of health subsidies on its own schedule",
    "fiscal_model/validation/blind_cbo2027.py": "a finished test keeps its edition",
    "fiscal_model/validation/cbo_scores.py": "the projection that CBO's options of December 2026 are priced on",
    "fiscal_model/validation/household_checks.py": "the law and the pay of 2023, which are past",
    "fiscal_model/validation/public_limitations.py": "sentences that are true of one edition only",
    "fiscal_model/validation/scenarios.py": "comparisons that name the edition they run on",
    "fiscal_model/validation/sealed.py": "a finished test keeps its edition",
}


def _names(path: Path, key: str) -> list[int]:
    """Lines whose code, comments and docstrings aside, names one edition."""
    lines = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        named = (
            (isinstance(node, ast.Constant) and node.value == key)
            or (isinstance(node, ast.Attribute) and node.attr == key.upper())
            or (isinstance(node, ast.Name) and node.id == key.upper())
        )
        if named:
            lines.append(node.lineno)
    return lines


def test_only_the_switch_names_the_live_edition():
    folders = ("fiscal_model", "app_pages", "components", "classroom", "bill_tracker", "engine")
    files = [ROOT / "api.py", ROOT / "app.py", ROOT / "classroom_app.py"]
    files += [path for folder in folders for path in sorted((ROOT / folder).rglob("*.py"))]
    found = {
        path.relative_to(ROOT).as_posix(): lines
        for path in files
        if (lines := _names(path, LIVE_EDITION))
    }
    strays = {name: lines for name, lines in found.items() if name not in NAMES_AN_EDITION}
    assert not strays, f"ask current_edition() instead of naming {LIVE_EDITION}: {strays}"


def _reads_the_edition(function: ast.AST, neighbors: dict[str, ast.AST], seen: frozenset = frozenset()) -> bool:
    """Whether a function asks for the edition itself, or through a function beside it.

    A call that is handed an edition doesn't have to ask for one.
    """
    for call in (node for node in ast.walk(function) if isinstance(node, ast.Call)):
        name = call.func.id if isinstance(call.func, ast.Name) else getattr(call.func, "attr", "")
        if name in {"current_edition", "live_first_year"}:
            return True
        handed = " ".join(ast.unparse(node) for node in [*call.args, *call.keywords])
        if name not in neighbors or name in seen or re.search("vintage|edition", handed, re.I):
            continue
        if _reads_the_edition(neighbors[name], neighbors, seen | {name}):
            return True
    return False


def test_a_cached_answer_names_its_edition():
    """Otherwise a run on another edition gets the answer of whichever ran first."""
    strays = []
    for path in [ROOT / "api.py", *sorted((ROOT / "fiscal_model").rglob("*.py"))]:
        functions = [
            node
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
            if isinstance(node, ast.FunctionDef)
        ]
        neighbors = {function.name: function for function in functions}
        strays += [
            f"{path.relative_to(ROOT).as_posix()}: {function.name}"
            for function in functions
            if any("cache" in ast.unparse(decorator) for decorator in function.decorator_list)
            and not re.search("vintage|edition", ast.unparse(function.args))
            and _reads_the_edition(function, neighbors)
        ]
    assert not strays, f"take the edition as an argument: {strays}"


def test_a_scorer_is_used_again_only_on_its_own_edition():
    scorers: dict = {}

    def scorer():
        return build_scorer_for_start_year(
            FiscalPolicyScorer, start_year=2026, use_real_data=False, cache=scorers
        )

    live = scorer()
    with on_edition("cbo_jan_2025"):
        assert scorer().baseline.baseline_vintage_key == "cbo_jan_2025"
    assert scorer() is live


# -- what stays ---------------------------------------------------------------

#: One proposal for each module that reads CBO's tables through the switch.
FOLLOWS = (
    "amt-repeal-individual",
    "cap-employer-health-exclusion",
    "corporate-28pct",
    "ctc-expansion-2021",
    "estate-exemption-3-5m",
    "fdii-repeal",
    "salt-cap-repeal",
    "ss-cap-90pct",
    "tips-deduction-permanent",
    "top-rate-45",
)

_SCORE = """
import importlib.util, json, sys

# Set the edition before the package loads, so that what is read once at import follows too.
spec = importlib.util.spec_from_file_location("fiscal_model.edition", "fiscal_model/edition.py")
edition = sys.modules[spec.name] = importlib.util.module_from_spec(spec)
spec.loader.exec_module(edition)
edition.LIVE_EDITION = sys.argv[1]

from fiscal_model.baseline import APP_DEFAULT_START_YEAR
from fiscal_model.validation.loo import run_leave_one_out
from fiscal_model.validation.scorecard import compute_scorecard
from scripts.cbo2027_blind_test import build_current_reading
from scripts.export_static import score_preset_payload
from scripts.sealed_battery import build_report

print(json.dumps({
    "first_year": APP_DEFAULT_START_YEAR,
    "comparisons": {e.policy_id: e.model_10yr_billions for e in compute_scorecard().entries},
    "leave_one_out": repr(run_leave_one_out()),
    "blind": repr(build_current_reading()),
    "sealed": repr(build_report()),
    "proposals": {
        key: score_preset_payload(key, dynamic=False)["ten_year_deficit_impact"]
        for key in sys.argv[2:]
    },
}))
"""


@pytest.fixture(scope="module")
def readings() -> dict[str, dict]:
    """Every check and ten proposals, scored with the site on two editions."""
    runs = {
        key: subprocess.Popen(
            [sys.executable, "-c", _SCORE, key, *FOLLOWS],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for key in (LIVE_EDITION, "cbo_jan_2025")
    }
    found = {}
    for key, run in runs.items():
        output, errors = run.communicate()
        assert run.returncode == 0, errors[-3000:]
        found[key] = json.loads(output.splitlines()[-1])
    return found


def test_no_check_moves_when_the_site_moves_to_another_edition(readings):
    live, january = readings[LIVE_EDITION], readings["cbo_jan_2025"]
    assert january["first_year"] == EDITIONS["cbo_jan_2025"].first_year
    moved = {
        key: (value, january["comparisons"].get(key))
        for key, value in live["comparisons"].items()
        if value != january["comparisons"].get(key)
    }
    assert not moved, "run the function that scores these rows inside on_edition()"
    for check in ("leave_one_out", "blind", "sealed"):
        assert january[check] == live[check], check


def test_the_proposals_do_move(readings):
    live, january = readings[LIVE_EDITION]["proposals"], readings["cbo_jan_2025"]["proposals"]
    assert [key for key in FOLLOWS if live[key] == january[key]] == []


# -- what the pages say -------------------------------------------------------

#: Exported sentences that are still true of an older projection, by a phrase in
#: each. Empty while no page needs one.
STILL_TRUE_OF_AN_OLDER_ONE: tuple[str, ...] = ()


def test_a_typed_amount_stays_with_its_year_when_a_page_starts_later():
    """The ten years move on with each projection. An amount typed for the first of them doesn't.

    Otherwise a page would begin again from the same amount and put each year too low. No page
    has such an amount since January 2, 2027. One that gets it back has to pass this.
    """
    typed = []
    for label, data in PRESET_POLICIES.items():
        policy = create_policy_from_preset(data, start_year=2027)
        if not getattr(policy, "annual_revenue_change_billions", None):
            continue
        typed.append(ALL_ID_BY_LABEL[label])
        with on_edition("cbo_feb_2026"):
            earlier, later = (
                FiscalPolicyScorer(start_year=first)
                .score_policy(create_policy_from_preset(data, start_year=first))
                .final_deficit_effect
                for first in (2026, 2027)
            )
        assert later[:-1] == pytest.approx(earlier[1:]), label
    assert typed == []


def test_no_page_names_a_projection_the_site_has_left():
    """The comparisons and the records of the past keep theirs."""
    older = "|".join(edition_label(key) for key in EDITIONS if key != LIVE_EDITION)
    names = re.compile(rf"(?:{older})\)? (?:CBO )?(?:baseline|projections?|Outlook)")
    stale = {
        text: place
        for place, text in exported_texts(ROOT / "site_data")
        if names.search(text) and not any(known in text for known in STILL_TRUE_OF_AN_OLDER_ONE)
    }
    assert not stale
