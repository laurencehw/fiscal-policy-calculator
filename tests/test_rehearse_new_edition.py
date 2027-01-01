"""The script that tries the next CBO projection (``scripts/rehearse_new_edition.py``).

The whole run takes about a minute and is not repeated here. These tests hold the
parts that could go wrong without a sign: the made-up tables, the two edits it
makes in the code, and the comparison it prints.
"""

from __future__ import annotations

import csv
import json
import runpy
import shutil
from pathlib import Path

import pytest

from fiscal_model.edition import EDITIONS, LIVE_EDITION
from scripts import rehearse_new_edition as rehearsal

ROOT = Path(__file__).resolve().parents[1]
NEW = rehearsal.next_key(LIVE_EDITION)


@pytest.fixture
def copy(tmp_path) -> Path:
    """The files the rehearsal changes, with nothing else from the repository."""
    data = Path("fiscal_model") / "data_files"
    for name in (*rehearsal.TABLES, *rehearsal.PROVENANCE):
        (tmp_path / data / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / data / name, tmp_path / data / name)
    shutil.copytree(ROOT / data / "irs_funding", tmp_path / data / "irs_funding")
    for name in ("edition.py", "baseline.py"):
        shutil.copy(ROOT / "fiscal_model" / name, tmp_path / "fiscal_model" / name)
    return tmp_path


def _series(path: Path, year_column: str, key: str, variable: str) -> dict[int, float]:
    with path.open(encoding="utf-8", newline="") as file:
        return {
            int(row[year_column]): float(row["value"])
            for row in csv.DictReader(line for line in file if not line.startswith("#"))
            if row["vintage"] == key and row["variable"] == variable
        }


def test_the_next_edition_is_a_year_later():
    assert rehearsal.next_key("cbo_feb_2026") == "cbo_feb_2027"


def test_a_rate_moves_on_by_a_year():
    series = rehearsal.made_up_series({2026: 4.1, 2027: 4.4}, 1.0, first_year=2026)
    assert series == {2027: 4.4, 2028: 4.4}


def test_a_made_up_number_of_returns_fits_the_household_file():
    """It rises by as much as CBO has moved its own, not by what an amount of money does."""
    change = rehearsal._change_for("cbo_income_detail/cbo_income_detail.csv", "rev_iit_returns_total")
    series = rehearsal.made_up_series({2026: 169.5, 2027: 170.8}, **change, first_year=2026)
    assert series == {2027: pytest.approx(1.025 * 170.8), 2028: pytest.approx(1.025 * 1.005 * 170.8)}
    was, then = (
        _series(
            ROOT / "fiscal_model/data_files/cbo_income_detail/cbo_income_detail.csv",
            "calendar_year",
            edition,
            "rev_iit_returns_total",
        )
        for edition in ("cbo_feb_2024", "cbo_jan_2025")
    )
    moved = max(abs(then[year] / was[year] - 1.0) for year in was.keys() & then.keys())
    assert change["grow"] - 1.0 == pytest.approx(moved, abs=1e-3)


def test_the_parts_of_a_total_still_add_up():
    one, other, total = (
        rehearsal.made_up_series(points, 1.03, first_year=2026)
        for points in (
            {2026: 10.0, 2027: 40.0, 2028: 42.0},
            {2026: 5.0, 2027: 6.0, 2028: 3.0},
            {2026: 15.0, 2027: 46.0, 2028: 45.0},
        )
    )
    assert sorted(total) == [2027, 2028, 2029]
    assert all(one[year] + other[year] == pytest.approx(total[year]) for year in total)
    assert total[2027] > 46.0


def test_the_made_up_tables(copy):
    data = copy / "fiscal_model" / "data_files"
    rehearsal.add_edition(data, LIVE_EDITION, NEW)

    economy = data / "cbo_baseline/cbo_economic_baseline.csv"
    was = _series(economy, "fiscal_year", LIVE_EDITION, "nominal_gdp")
    now = _series(economy, "fiscal_year", NEW, "nominal_gdp")
    assert min(now) == min(was) + 1
    assert max(now) == max(was) + 1
    first = EDITIONS[LIVE_EDITION].first_year
    assert min(now) < first
    for year in was.keys() & now.keys():
        assert now[year] > was[year] if year >= first else now[year] == was[year]
    rates = [_series(economy, "fiscal_year", key, "unemployment") for key in (LIVE_EDITION, NEW)]
    assert all(rates[0][year] == rates[1][year] for year in rates[0].keys() & rates[1].keys())

    # What the tax law says is not CBO's to project, and incomes that rise against it would not
    # fit the made-up receipts.
    law = data / "cbo_tax_parameters/cbo_tax_parameters.csv"
    deductions = [
        _series(law, "calendar_year", key, "tp_std_deduction_mfj") for key in (LIVE_EDITION, NEW)
    ]
    assert all(
        deductions[0][year] == deductions[1][year]
        for year in deductions[0].keys() & deductions[1].keys()
    )

    # "corporate" has the word "rate" in it, and a corporate series is no rate.
    receipts = data / "cbo_revenue_detail/cbo_revenue_detail.csv"
    names = {row["variable"] for row in csv.DictReader(
        line for line in receipts.read_text(encoding="utf-8").splitlines(keepends=True)
        if not line.startswith("#")
    )}
    corporate = next(name for name in sorted(names) if "corporate" in name and "pct" not in name)
    was = _series(receipts, "fiscal_year", LIVE_EDITION, corporate)
    now = _series(receipts, "fiscal_year", NEW, corporate)
    assert all(now[year] != was[year] for year in was.keys() & now.keys() if was[year])


def test_the_switch_is_two_edits(copy):
    rehearsal.switch_to(copy, LIVE_EDITION, NEW)
    switched = runpy.run_path(str(copy / "fiscal_model" / "edition.py"))
    assert switched["LIVE_EDITION"] == NEW
    assert switched["COMPARISON_EDITION"] == "cbo_feb_2026"
    assert switched["live_first_year"]() == EDITIONS[LIVE_EDITION].first_year + 1
    baseline = (copy / "fiscal_model" / "baseline.py").read_text(encoding="utf-8")
    assert f'    {NEW.upper()} = "{NEW}"\n' in baseline


def _site_data(folder: Path, *, year: int, score: float, row: float, text: str = "") -> Path:
    files = {
        "manifest.json": {
            "baseline_vintages": [f"February {year}"],
            "budget_windows": [f"FY{year}-FY{year + 9}"],
        },
        "presets/index.json": {"presets": []},
        "presets/one.json": {
            "conventional": {"ten_year_deficit_impact": score, "text": text},
        },
        "presets/typed.json": {"conventional": {"ten_year_deficit_impact": 5.0}},
        "validation/scorecard.json": {
            "entries": [{"policy_id": "a_row", "model_10yr_billions": row, "note": text}]
        },
    }
    for name, content in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(json.dumps(content), encoding="utf-8")
    return folder


def test_the_comparison_of_two_exports(tmp_path, capsys):
    text = "fiscal 2026 to 2035"
    before = _site_data(tmp_path / "before", year=2026, score=10.0, row=7.0, text=text)
    after = _site_data(tmp_path / "after", year=2027, score=11.0, row=7.0, text=text)
    report = rehearsal.compare(before, after)
    assert report.moved == {"one": (10.0, 11.0)}
    assert report.kept == ["typed"]
    assert (report.rows, report.rows_moved) == (1, {})
    # The row's own note says the same, and it keeps its edition.
    assert report.old_names == {text: ["presets/*.json conventional.text"]}

    assert rehearsal.main(["--compare", str(before), str(after)]) == 0
    assert "1 of 2 proposals move" in capsys.readouterr().out


def test_a_lone_year_of_the_old_ten_is_listed_with_its_sentence(tmp_path, capsys):
    """A page that says "from 2026" is out of date once its ten years start in 2027."""
    text = (
        "Ends the tax from 2026. P.L. 119-21 kept it in 2026, for good. In February 2026 a "
        "bill passed. The published estimate covers FY2026-2035. By 2035 it is gone. "
        "It grew after 2031."
    )
    before = _site_data(tmp_path / "before", year=2026, score=10.0, row=7.0)
    after = _site_data(tmp_path / "after", year=2027, score=10.0, row=7.0)
    preset = after / "presets" / "one.json"
    content = json.loads(preset.read_text(encoding="utf-8"))
    content["conventional"]["policy_description"] = text
    preset.write_text(json.dumps(content), encoding="utf-8")

    assert rehearsal.compare(before, after).lone_years == [
        "Ends the tax from 2026.",
        "P.L. 119-21 kept it in 2026, for good.",
        "By 2035 it is gone.",
    ]
    assert rehearsal.main(["--compare", str(before), str(after)]) == 0
    assert "3 sentences on the proposals' pages" in capsys.readouterr().out


def test_a_comparison_row_that_moves_is_an_error(tmp_path):
    before = _site_data(tmp_path / "before", year=2026, score=10.0, row=7.0)
    after = _site_data(tmp_path / "after", year=2027, score=10.0, row=7.5)
    assert rehearsal.compare(before, after).rows_moved == {"a_row": (7.0, 7.5)}
    assert rehearsal.main(["--compare", str(before), str(after)]) == 1


def test_what_the_export_goes_on_without_is_listed():
    """The export logs a view that it could not work out, leaves it off the page and ends well."""
    log = (
        "Dynamic view computation failed for 'End 100% Bonus Depreciation'\n"
        "Traceback (most recent call last):\n"
        '  File "bonus_depreciation.py", line 437, in stock_by_rule\n'
        "KeyError: 2023\n"
        "\n"
        "During handling of the above exception, another exception occurred:\n"
        "\n"
        "Traceback (most recent call last):\n"
        "RuntimeError: no stock\n"
        "A warning without a traceback\n"
    )
    assert rehearsal.left_out(log) == [
        "Dynamic view computation failed for 'End 100% Bonus Depreciation'"
    ]


def test_a_table_that_falls_back_from_the_household_file_is_listed(monkeypatch, caplog):
    """The engine logs it without a traceback, and the page gets a rougher table."""
    from fiscal_model import PolicyType, TaxPolicy
    from fiscal_model.distribution import DistributionalEngine

    def fails(*_args, **_kwargs):
        raise KeyError(2023)

    monkeypatch.setattr(DistributionalEngine, "analyze_policy_microsim", fails)
    policy = TaxPolicy(
        name="A higher top rate",
        description="",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.01,
        affected_income_threshold=400_000,
        start_year=2026,
    )
    DistributionalEngine().analyze_policy(policy)
    (line,) = rehearsal.left_out(caplog.text)
    assert "'A higher top rate' (2023)" in line


def test_failures_are_counted_by_test():
    output = (
        "FAILED tests/test_a.py::TestOne::test_x[1 - 2] - no\n"
        "FAILED tests/test_a.py::TestOne::test_x[3] - no\n"
        "ERROR tests/test_b.py\n"
    )
    assert rehearsal.failed_tests(output) == {
        "tests/test_a.py::TestOne::test_x": 2,
        "tests/test_b.py": 1,
    }
