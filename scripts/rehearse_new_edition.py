#!/usr/bin/env python
"""Try the move to CBO's next projection before CBO publishes it.

    python scripts/rehearse_new_edition.py            # about two minutes
    python scripts/rehearse_new_edition.py --tests    # and the test suite, about seven
    python scripts/rehearse_new_edition.py --keep FOLDER    # to build the site from

Works on the last commit, in a copy of the repository: a temporary one that it
removes at the end, or FOLDER, which stays. In that copy it adds a made-up edition
to CBO's tables, a year later than the live one, switches the site to it
(``fiscal_model/edition.py``) and exports the site's data. Then it prints

- which proposals move, and which keep their score;
- what the export could not work out and left off a page;
- whether a comparison with a published estimate moves, which none should;
- which exported texts still name the old edition or its ten years;
- with ``--tests``, which tests fail.

The made-up edition is the live one with the first year dropped and one added at
the end. The years before the site's first one are the past and stay as they were.
From then on dollar amounts and counts are 3% higher and pull further away by half
a point a year. Every amount grows by the same 4% in the added year, so CBO's parts
still add up to its totals. Rates, shares and the amounts in the tax law stay, so
the tax on the made-up incomes still fits the made-up receipts. The figures mean
nothing. They only have to differ, so that whatever follows the switch moves.

On the day itself, compare two real exports:

    python scripts/rehearse_new_edition.py --compare OLD/site_data site_data
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from datetime import date
from itertools import pairwise
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fiscal_model.edition import EDITIONS, LIVE_EDITION, edition_label  # noqa: E402

#: Every table that follows the switch, with its year column. The IRS's budget
#: is one file per edition instead.
TABLES = {
    "cbo_baseline/cbo_budget_baseline.csv": "fiscal_year",
    "cbo_baseline/cbo_economic_baseline.csv": "fiscal_year",
    "cbo_baseline/cbo_projections_by_date.csv": "year",
    "cbo_income_detail/cbo_income_detail.csv": "calendar_year",
    "cbo_revenue_detail/cbo_revenue_detail.csv": "fiscal_year",
    "cbo_tax_parameters/cbo_tax_parameters.csv": "calendar_year",
    "economic_feedback/from_cbo_data.csv": "year",
}
PROVENANCE = (
    "cbo_baseline/PROVENANCE.csv",
    "cbo_income_detail/PROVENANCE.csv",
    "cbo_revenue_detail/PROVENANCE.csv",
    "cbo_tax_parameters/PROVENANCE.csv",
)

#: Series that are rates, shares or growth. Whole words only: "corporate" has "rate" in it.
_RATE = re.compile(
    r"(^|_)(rates?|pct|percent|share|growth|inflation|participation|unemployment)(_|$)"
)

#: Counts of tax returns, which have to fit the number of families in the household file.
_RETURNS = re.compile(r"(^|_)returns(_|$)")

#: Exported files that describe the past or the comparisons, which keep their edition.
_KEEPS_OLD_NAMES = re.compile(
    r"^(snapshots/|errata\.json|changes\.json|estimates\.json|ranges\.json|validation/)"
)

#: Where a proposal's page speaks for itself, so a lone year may be one of the site's ten.
_OWN_WORDS = re.compile(r"(policy_description|limitations\[\]|status\.note|current_law\.reason)$")

#: Ranges and dates. Their years belong to a law or to a published figure.
_RANGE_OR_DATE = re.compile(
    r"(?:FY)?\d{4}\s?(?:-|–|to|through)\s?(?:FY)?\d{4}"
    r"|(?:January|February|March|April|May|June|July|August|September|October|November"
    r"|December)(?: \d{1,2},)? \d{4}"
)


def next_key(key: str) -> str:
    """``"cbo_feb_2026"`` to ``"cbo_feb_2027"``."""
    stem, year = key.rsplit("_", 1)
    return f"{stem}_{int(year) + 1}"


# -- the made-up edition ------------------------------------------------------


def _read(path: Path) -> tuple[str, list[str], list[list[str]]]:
    """The comment lines on top, the header and the rows of one table."""
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    top = 0
    while lines[top].startswith("#"):
        top += 1
    header, *rows = csv.reader(io.StringIO("".join(lines[top:])))
    return "".join(lines[:top]), header, rows


def _write(path: Path, comments: str, header: list[str], rows: list[list[str]]) -> None:
    text = io.StringIO()
    csv.writer(text, lineterminator="\n").writerows([header, *rows])
    path.write_text(comments + text.getvalue(), encoding="utf-8")


def made_up_series(
    points: dict[int, float],
    grow: float,
    *,
    first_year: int,
    more_each_year: float = 1.005,
    added_year: float = 1.04,
) -> dict[int, float]:
    """One series a year on: the first year dropped, one added, and ``first_year`` and after higher.

    With ``grow`` at 1.0, for a rate, the last figure is repeated and nothing else changes.
    """
    *years, last = sorted(points)
    kept = {year: points[year] for year in [*years[1:], last]}
    if grow == 1.0:
        return {**kept, last + 1: points[last]}
    kept[last + 1] = points[last] * added_year
    return {
        year: value * grow * more_each_year ** (year - first_year) if year >= first_year else value
        for year, value in kept.items()
    }


def _change_for(table: str, variable: str) -> dict[str, float]:
    """How much higher a made-up series is, by what it counts."""
    if "tax_parameters" in table or _RATE.search(variable.lower()):
        return {"grow": 1.0}
    if _RETURNS.search(variable.lower()):
        # From February 2024 to January 2025 CBO moved its number of returns by up to 2.5%.
        return {"grow": 1.025, "more_each_year": 1.0, "added_year": 1.005}
    return {"grow": 1.03}


def add_edition(data_dir: Path, old: str, new: str) -> None:
    """Add the made-up edition ``new`` to every table in ``data_dir``."""
    first_year = EDITIONS[old].first_year
    for table, year_column in TABLES.items():
        comments, header, rows = _read(data_dir / table)
        at = {name: header.index(name) for name in ("vintage", year_column, "variable", "value")}
        series: dict[tuple[str, ...], dict[int, float]] = defaultdict(dict)
        for row in rows:
            if row[at["vintage"]] == old and row[at["value"]]:
                rest = tuple(
                    "" if i in (at[year_column], at["value"]) else cell
                    for i, cell in enumerate(row)
                )
                series[rest][int(row[at[year_column]])] = float(row[at["value"]])
        for rest, points in series.items():
            change = _change_for(table, rest[at["variable"]])
            for year, value in made_up_series(points, **change, first_year=first_year).items():
                row = list(rest)
                row[at["vintage"]] = new
                row[at[year_column]] = str(year)
                row[at["value"]] = repr(round(value, 6))
                rows.append(row)
        _write(data_dir / table, comments, header, rows)

    for name in PROVENANCE:
        comments, header, rows = _read(data_dir / name)
        copies = [[new if cell == old else cell for cell in row] for row in rows if old in row]
        _write(data_dir / name, comments, header, rows + copies)

    # account, kind, fiscal_year, millions
    stem = data_dir / "irs_funding"
    comments, header, rows = _read(stem / f"irs_outlays_{old.removeprefix('cbo_')}.csv")
    accounts: dict[tuple[str, str], dict[int, float]] = defaultdict(dict)
    for account, kind, year, millions in rows:
        accounts[account, kind][int(year)] = float(millions)
    _write(
        stem / f"irs_outlays_{new.removeprefix('cbo_')}.csv",
        comments,
        header,
        [
            [account, kind, str(year), str(round(value))]
            for (account, kind), points in accounts.items()
            for year, value in made_up_series(points, 1.03, first_year=first_year).items()
        ],
    )


def _replace_once(path: Path, pattern: str, new: Callable[[re.Match[str]], str]) -> None:
    text, count = re.subn(pattern, new, path.read_text(encoding="utf-8"), count=1, flags=re.M)
    if count != 1:
        raise ValueError(f"{path.name}: nothing matches {pattern!r}")
    path.write_text(text, encoding="utf-8")


def switch_to(copy: Path, old: str, new: str) -> None:
    """The two edits of the day: the entry and the live edition, and the typed list."""
    today = date.today()
    entry = (
        f'    "{new}": Edition(\n'
        f"        published=date({today.year}, {today.month}, {today.day}),\n"
        f"        first_year={EDITIONS[old].first_year + 1},\n"
        f'        document="A made-up edition ({edition_label(new)})",\n'
        "    ),\n"
        "}\n"
    )
    module = copy / "fiscal_model" / "edition.py"
    _replace_once(module, r"^\}\n(?=\n#: The edition the site)", lambda _match: entry)
    _replace_once(module, r'^LIVE_EDITION = ".*"$', lambda _match: f'LIVE_EDITION = "{new}"')
    _replace_once(
        copy / "fiscal_model" / "baseline.py",
        rf'^    {old.upper()} = "{old}"\n',
        lambda match: f'{match.group(0)}    {new.upper()} = "{new}"\n',
    )


# -- the comparison -----------------------------------------------------------


@dataclass
class Report:
    """What differs between two exports of the site's data."""

    #: Proposal id to its ten-year conventional score before and after.
    moved: dict[str, tuple[float, float]] = field(default_factory=dict)
    kept: list[str] = field(default_factory=list)
    rows: int = 0
    #: Comparison id to the calculator's figure before and after.
    rows_moved: dict[str, tuple[float | None, float | None]] = field(default_factory=dict)
    #: A text that names the old edition or its years, to the places it stands in.
    old_names: dict[str, list[str]] = field(default_factory=dict)
    #: A page's own sentence that gives only the first or the last of the old ten years.
    lone_years: list[str] = field(default_factory=list)


def _json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _texts(node: Any, path: str = "") -> Iterator[tuple[str, str]]:
    if isinstance(node, dict):
        for key, value in node.items():
            yield from _texts(value, f"{path}.{key}" if path else key)
    elif isinstance(node, list):
        for value in node:
            yield from _texts(value, f"{path}[]")
    elif isinstance(node, str):
        yield path, node


def exported_texts(site_data: Path) -> Iterator[tuple[str, str]]:
    """Every text in the site's data with the place it stands in.

    Records of the past and the comparisons are left out, because they keep the
    edition they were made on. A place that every proposal has is given once, as
    ``presets/*.json``.
    """
    for path in sorted(site_data.rglob("*.json")):
        name = path.relative_to(site_data).as_posix()
        if _KEEPS_OLD_NAMES.match(name):
            continue
        name = re.sub(r"^(presets|preset_views)/(?!index).*", r"\1/*.json", name)
        for where, text in _texts(_json(path)):
            if ".own_row_" not in where:
                yield f"{name} {where}", text


def _old_names(before: Path) -> re.Pattern[str]:
    """The live edition's name and its ten years, in the forms the texts use."""
    manifest = _json(before / "manifest.json")
    names = set()
    for label in manifest["baseline_vintages"]:
        month, year = label.split()
        names |= {f"{month} {year}", f"{month[:3]} {year}"}
    for window in manifest["budget_windows"]:
        first, last = re.findall(r"\d{4}", window)
        names.add(rf"{first}\s?(?:-|–|to|through|and)\s?(?:FY)?{last}")
    return re.compile("|".join(sorted(names)))


def _sentences_with(years: set[str], text: str) -> list[str]:
    """Sentences of ``text`` that give one of ``years`` outside a range or a date."""
    # Not after "P.L.", "S." or "H.R.", which open the number of a law or a bill.
    sentences = re.split(r"(?<=[.!?])(?<![LSR]\.)\s+", " ".join(text.split()))
    return [
        sentence
        for sentence in sentences
        if years & set(re.findall(r"\d{4}", _RANGE_OR_DATE.sub("", sentence)))
    ]


def compare(before: Path, after: Path) -> Report:
    """What moved, and what still names the old edition, between two exports."""
    report = Report()
    for path in sorted((after / "presets").glob("*.json")):
        old_path = before / "presets" / path.name
        new = _json(path)
        if "conventional" not in new or not old_path.exists():
            continue
        was = _json(old_path)["conventional"]["ten_year_deficit_impact"]
        now = new["conventional"]["ten_year_deficit_impact"]
        if was == now:
            report.kept.append(path.stem)
        else:
            report.moved[path.stem] = (was, now)

    def rows(folder: Path) -> dict[str, float]:
        entries = _json(folder / "validation" / "scorecard.json")["entries"]
        return {entry["policy_id"]: entry["model_10yr_billions"] for entry in entries}

    was_rows, now_rows = rows(before), rows(after)
    report.rows = len(now_rows)
    for policy_id in sorted(was_rows.keys() | now_rows.keys()):
        pair = (was_rows.get(policy_id), now_rows.get(policy_id))
        if pair[0] != pair[1]:
            report.rows_moved[policy_id] = pair

    names = _old_names(before)
    ends = {
        year
        for window in _json(before / "manifest.json")["budget_windows"]
        for year in re.findall(r"\d{4}", window)
    }
    lone: dict[str, None] = {}
    for place, text in exported_texts(after):
        if names.search(text):
            places = report.old_names.setdefault(text, [])
            if place not in places:
                places.append(place)
        if _OWN_WORDS.search(place):
            lone.update(dict.fromkeys(_sentences_with(ends, text)))
    report.lone_years = list(lone)
    return report


def _around(text: str, names: re.Pattern[str], width: int = 60) -> str:
    match = names.search(text)
    if match is None:
        return text[: 2 * width]
    start, end = max(0, match.start() - width), min(len(text), match.end() + width)
    return f"{'...' if start else ''}{text[start:end]}{'...' if end < len(text) else ''}"


def print_report(report: Report, before: Path) -> None:
    print(f"\n{len(report.moved)} of {len(report.moved) + len(report.kept)} proposals move:")
    for preset_id, (was, now) in report.moved.items():
        change = f"{100 * (now / was - 1):+.1f}%" if was else "from zero"
        print(f"  {preset_id:36} {was:+10.1f} {now:+10.1f}  {change}")
    print(f"\nThe same score as before: {', '.join(report.kept) or 'none'}")

    print(f"\n{report.rows} comparisons; {len(report.rows_moved)} move, and none should.")
    for policy_id, (was, now) in report.rows_moved.items():
        print(f"  MOVED {policy_id}: {was} to {now}")

    names = _old_names(before)
    print(f"\n{len(report.old_names)} texts name the old edition or its years:")
    by_place: dict[str, list[str]] = defaultdict(list)
    for text, places in report.old_names.items():
        by_place[places[0]].append(text)
    for place, texts in by_place.items():
        print(f"  {place}")
        for text in texts:
            print(f"    - {_around(' '.join(text.split()), names)}")

    print(
        f"\n{len(report.lone_years)} sentences on the proposals' pages give only the first or "
        "the last of the old ten years. Most are about a law or a published figure:"
    )
    for sentence in report.lone_years:
        print(f"    - {sentence}")


# -- the run ------------------------------------------------------------------


def _run(command: Sequence[str], cwd: Path, *, check: bool = True) -> subprocess.CompletedProcess:
    environment = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    environment["PYTHONPATH"] = str(cwd)
    done = subprocess.run(
        list(command), cwd=cwd, env=environment, capture_output=True, text=True, check=False
    )
    if check and done.returncode:
        raise RuntimeError(f"{' '.join(command)} failed:\n{(done.stdout + done.stderr)[-3000:]}")
    return done


#: What the engine logs when the household file can't give a page its "Who pays" table.
FALLS_BACK = "falling back to synthetic brackets"


def left_out(log: str) -> list[str]:
    """What the export could not work out and went on without.

    That is the line before each traceback, and each "Who pays" table that came from the IRS's
    brackets because the household file failed. A page then has no view with economic feedback, or
    a rougher table, and nothing else says so.
    """
    lines = log.splitlines()
    failed = [
        before
        for before, line in pairwise(lines)
        if before.strip() and line.startswith("Traceback (most recent call last)")
    ]
    return failed + [line for line in lines if FALLS_BACK in line]


def failed_tests(output: str) -> Counter[str]:
    """Tests in pytest's list of failures, with the number of cases that failed."""
    return Counter(re.findall(r"^(?:FAILED|ERROR) ([^:\s]+(?:::\w+)*)", output, flags=re.M))


def rehearse(*, tests: bool, keep: Path | None = None) -> int:
    old, new = LIVE_EDITION, next_key(LIVE_EDITION)
    with tempfile.TemporaryDirectory(prefix="new-edition-") as folder:
        before = Path(folder) / "before"
        copy = keep.resolve() if keep else Path(folder) / "copy"
        _run(["git", "worktree", "add", "--detach", str(copy), "HEAD"], ROOT)
        try:
            shutil.copytree(
                copy / "site_data", before, ignore=shutil.ignore_patterns("snapshots")
            )
            add_edition(copy / "fiscal_model" / "data_files", old, new)
            switch_to(copy, old, new)
            print(
                f"Switched a copy of the last commit from {edition_label(old)} "
                f"to a made-up {edition_label(new)}."
            )
            _run([sys.executable, "scripts/build_current_evidence.py"], copy)
            missing = left_out(_run([sys.executable, "scripts/export_static.py"], copy).stderr)
            print(f"\n{len(missing)} things could not be worked out, and none should be missing.")
            for line in missing:
                print(f"  LEFT OUT {line}")
            report = compare(before, copy / "site_data")
            print_report(report, before)
            if tests:
                pytest = [sys.executable, "-m", "pytest", "tests", "-q", "-n", "4"]
                output = _run([*pytest, "-p", "no:cacheprovider"], copy, check=False).stdout
                failed = failed_tests(output)
                print(f"\n{sum(failed.values())} tests fail:")
                for name, count in sorted(failed.items()):
                    print(f"  {count:4} {name}")
                print(output.strip().splitlines()[-1])
            return 1 if report.rows_moved or missing else 0
        finally:
            if keep is None:
                _run(["git", "worktree", "remove", "--force", str(copy)], ROOT)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--tests", action="store_true", help="run the test suite in the copy too")
    parser.add_argument(
        "--keep",
        type=Path,
        metavar="FOLDER",
        help="make the copy here and leave it, with the export in its site_data",
    )
    parser.add_argument(
        "--compare",
        nargs=2,
        type=Path,
        metavar=("BEFORE", "AFTER"),
        help="only compare two exported site_data folders",
    )
    args = parser.parse_args(argv)
    if args.compare:
        before, after = args.compare
        report = compare(before, after)
        print_report(report, before)
        return 1 if report.rows_moved else 0
    return rehearse(tests=args.tests, keep=args.keep)


if __name__ == "__main__":
    raise SystemExit(main())
