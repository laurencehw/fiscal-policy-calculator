"""
``CLAUDE.md`` stays short, and what it points at exists.

Every AI session reads that file in full before it does anything. By December 2026
it had grown to 247 KB, most of it a record of finished work, and a rule that
mattered was hard to find in it. The record went to ``planning/HISTORY.md``. This
keeps the file from growing back, and keeps the plans beside it from being read as
the list of what comes next: that list is ``planning/ROADMAP.md`` alone.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CLAUDE = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")

#: A rule needs a line or two and its reasons belong in the plan it names. Move
#: something out before raising this.
MAX_BYTES = 25_000

#: The file shortens some paths, and says so where it does.
FOLDERS = (
    "",
    "fiscal_model/",
    "fiscal_model/validation/",
    "fiscal_model/data_files/",
    "fiscal_model/data_files/validation/",
    "planning/lanes/",
)
#: A repository on GitHub, not a path in this one.
ELSEWHERE = {"US-CBO/cbo-data"}

#: The two planning documents that are not dated plans.
NOT_A_RECORD = {"ROADMAP.md", "HISTORY.md"}
BANNER = "> **A record, not the current plan.** What is open now is in [ROADMAP.md](ROADMAP.md)."


def _paths_named() -> list[str]:
    prose = re.sub(r"```.*?```", "", CLAUDE, flags=re.S)
    spans = [span for span in re.findall(r"`([^`\n]+)`", prose) if not re.search(r"[\s<>*=(){}]", span)]
    return sorted({
        span
        for span in spans
        if "/" in span or re.search(r"\.(py|md|ts|json|yaml|yml|csv|db)$", span)
    })


def _exists(path: str) -> bool:
    return any((ROOT / folder / path).exists() for folder in FOLDERS)


def test_the_instruction_file_stays_short() -> None:
    size = len(CLAUDE.encode("utf-8"))
    assert size <= MAX_BYTES, (
        f"CLAUDE.md is {size:,} bytes. Results belong in the plan of their piece of work and in "
        "docs/CHANGELOG.md, and reasons in the plan that a rule names."
    )


def test_every_path_in_the_instruction_file_exists() -> None:
    named = _paths_named()
    assert len(named) > 60, "the pattern that finds the paths no longer does"
    missing = [path for path in named if path not in ELSEWHERE and not _exists(path)]
    assert not missing, f"CLAUDE.md names files that are not here: {missing}"


def test_the_commands_name_scripts_that_exist() -> None:
    block = CLAUDE.split("## Commands", 1)[1].split("\n## ", 1)[0]
    scripts = set(re.findall(r"\bscripts/[\w.]+\.py\b", block))
    assert len(scripts) >= 8
    assert not [script for script in sorted(scripts) if not (ROOT / script).exists()]


@pytest.mark.parametrize(
    "name",
    sorted(path.name for path in (ROOT / "planning").glob("*.md") if path.name not in NOT_A_RECORD),
)
def test_an_older_plan_says_it_is_a_record(name) -> None:
    opening = (ROOT / "planning" / name).read_text(encoding="utf-8").splitlines()[:4]
    assert BANNER in opening, (
        f"planning/{name} does not say that it is a record. The one live list is planning/ROADMAP.md; "
        f"put this line under the title: {BANNER}"
    )
