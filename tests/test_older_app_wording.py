"""What the first version of the app may not say about its own accuracy.

Until December 2026 its title called the calculator "CBO-Validated", its result page
called a reader's own policy a "genuine out-of-sample prediction", and it set such a
policy beside the published score closest to it in size. The website said none of that.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Iterator
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]

#: What a page may not say, and why.
NOT_ON_A_PAGE = {
    r"cbo.validated|cbo methodology|calibrated against": "CBO has not checked the calculator",
    r"out.of.sample": "the word is kept for blind tests (docs/STYLE_SHEET.md)",
    r"genuine (test|out|prediction)|skill claim": "the option checks are a practice set",
    r"calibrated reference|unfitted reconstruction|pre.registered prediction": (
        "the kinds of check have other names (web/lib/tiers.ts)"
    ),
    r"nearest (validated|official) benchmark": "a score of another policy is no comparison",
    r"official list price": "a third of Build's figures come from outside the government",
}


def _page_files() -> list[Path]:
    folders = ("app_pages", "components", "classroom", "fiscal_model/ui")
    return [
        REPO / "app.py",
        REPO / "classroom_app.py",
        *(path for folder in folders for path in sorted((REPO / folder).rglob("*.py"))),
    ]


def _texts(path: Path) -> Iterator[tuple[int, str]]:
    """The sentences in a file: its strings with a space in them, and no docstrings."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docstrings = {
        id(node.body[0].value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef)
        and node.body
        and isinstance(node.body[0], ast.Expr)
    }
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and " " in node.value
            and id(node) not in docstrings
        ):
            yield node.lineno, node.value


@pytest.mark.parametrize("pattern", sorted(NOT_ON_A_PAGE))
def test_no_page_of_the_older_app_says_it(pattern: str) -> None:
    said = [
        f"{path.relative_to(REPO)}:{line}: {match.group(0)}"
        for path in _page_files()
        for line, text in _texts(path)
        for match in re.finditer(pattern, text, flags=re.IGNORECASE)
    ]
    assert not said, f"{NOT_ON_A_PAGE[pattern]}: {said}"


def test_the_check_reads_the_pages() -> None:
    """A folder that moved would leave the test above with nothing to find."""
    texts = [text for path in _page_files() for _line, text in _texts(path)]
    assert len(texts) > 2_000
    assert any("comparisons with published scores" in text for text in texts)
