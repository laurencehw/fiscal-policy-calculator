"""The example notebook runs, agrees with the website, and has no result typed in."""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "example_usage.ipynb"

#: "$1.4T", "$899.6 billion": a result somebody typed instead of computing it.
TYPED_RESULT = re.compile(r"\$\s?[\d,.]+\s?(?:B|T|billion|trillion)\b")

#: The options the notebook sets for its tables, put back after it has run.
TABLE_OPTIONS = ("display.float_format", "display.html.use_mathjax")


def _cells() -> list[dict]:
    return json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]


def _published_on_the_page(page: str) -> float:
    """The ten-year score in the file behind one proposal page."""
    exported = json.loads((ROOT / "site_data" / "presets" / f"{page}.json").read_text(encoding="utf-8"))
    return exported["conventional"]["ten_year_deficit_impact"]


@pytest.fixture(scope="module")
def run():
    """Run every code cell from the notebook's own folder, showing results as Jupyter does."""
    import matplotlib.pyplot as plt

    figures: list[int] = []

    def show() -> None:
        figures.extend(plt.get_fignums())
        plt.close("all")

    names: dict = {"__name__": "__main__"}
    options = [part for name in TABLE_OPTIONS for part in (name, pd.get_option(name))]
    plt.switch_backend("Agg")
    with pytest.MonkeyPatch.context() as patch, pd.option_context(*options):
        patch.chdir(NOTEBOOK.parent)
        patch.setattr(sys, "path", list(sys.path))
        patch.setattr(plt, "show", show)
        for number, cell in enumerate(_cells()):
            if cell["cell_type"] != "code":
                continue
            tree = ast.parse("".join(cell["source"]), filename=f"cell {number}")
            last = tree.body.pop() if isinstance(tree.body[-1], ast.Expr) else None
            exec(compile(tree, f"cell {number}", "exec"), names)
            if last is not None:
                value = eval(compile(ast.Expression(last.value), f"cell {number}", "eval"), names)
                if hasattr(value, "_repr_html_"):
                    assert value._repr_html_()
    return SimpleNamespace(names=names, figures=len(figures))


def test_every_cell_runs_and_draws_its_charts(run):
    assert run.figures == 2


def test_scores_are_the_ones_on_the_proposal_pages(run):
    scores = run.names["scores"]["Score"]
    assert len(scores) == 12
    for page, score in scores.items():
        assert score == pytest.approx(_published_on_the_page(page), abs=0.05), page


def test_a_rate_change_built_by_hand_is_the_one_on_the_page(run):
    rate_change, ten_years = run.names["rate_change"], run.names["ten_years"]
    built = {
        "top-rate-39-6": rate_change(2.6, 400_000),
        "top-rate-45": rate_change(8, 609_350),
        "middle-class-rate-cut-2pp": rate_change(-2, 50_000),
        "across-the-board-rate-cut-5pp": rate_change(-5, 0),
        "millionaire-surtax-5pp": rate_change(5, 1_000_000, also_on_gains=True),
        "medicare-surcharge-2pp": rate_change(2, 400_000, also_on_gains=True),
    }
    for page, policy in built.items():
        assert ten_years(policy) == pytest.approx(_published_on_the_page(page), abs=0.05), page


def test_a_plain_rate_page_says_how_to_build_it(run):
    with pytest.raises(ValueError, match="rate_change"):
        run.names["proposal"]("top-rate-39-6")


def test_no_result_is_typed_in():
    for number, cell in enumerate(_cells()):
        assert not TYPED_RESULT.search("".join(cell["source"])), f"cell {number}"


def test_text_cells_have_no_dollar_signs():
    """Jupyter reads a pair of dollar signs in a text cell as a formula."""
    for number, cell in enumerate(_cells()):
        if cell["cell_type"] == "markdown":
            assert "$" not in "".join(cell["source"]), f"cell {number}"


def test_saved_without_results():
    """Results kept in the file would go out of date with the first change to a method."""
    for number, cell in enumerate(_cells()):
        if cell["cell_type"] == "code":
            assert cell["outputs"] == [], f"cell {number}"
            assert cell["execution_count"] is None, f"cell {number}"
