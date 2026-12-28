"""The calculator beside two open-source tax models (planning/lanes/REVIEW_crs_cross_check.md)."""

from __future__ import annotations

import csv
import re
from pathlib import Path

import pytest

from fiscal_model.validation import cross_check as cc
from fiscal_model.validation.cbo_scores import KNOWN_SCORES
from scripts.build_current_evidence import cross_check_in_document, render_cross_check

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PLAN = PROJECT_ROOT / "planning/lanes/REVIEW_crs_cross_check.md"
YEARS = range(cc.FIRST_YEAR, cc.FIRST_YEAR + 10)


@pytest.fixture(scope="module")
def data() -> dict:
    return cc.cross_check()


@pytest.fixture(scope="module")
def scored(data) -> dict[int, dict]:
    return {option["number"]: option for option in data["options"] if option["calculator"]}


def test_the_table_of_the_report_is_complete_and_its_years_add_up() -> None:
    with cc.FIGURES_CSV.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(line for line in handle if not line.startswith("#")))
    assert sorted((int(row["option"]), row["model"]) for row in rows) == sorted(
        (number, model) for number in range(1, 12) for model in cc.MODELS
    )
    for row in rows:
        # Ten figures rounded to a tenth can miss their rounded total by half a tenth each.
        assert sum(float(row[str(year)]) for year in YEARS) == pytest.approx(
            float(row["total"]), abs=0.55
        ), (row["option"], row["model"])


def test_every_option_is_scored_or_has_a_reason() -> None:
    assert [option.number for option in cc.OPTIONS] == list(range(1, 12))
    for option in cc.OPTIONS:
        assert (option.build is None) == (option.left_out is not None), option.number
        assert set(option.faces) == (set(cc.MODELS) if option.build else set()), option.number
    assert [option.number for option in cc.OPTIONS if option.build] == [1, 2, 4, 6, 11]
    assert [option.number for option in cc.OPTIONS if option.read_before] == [1]


def test_the_calculator_has_the_sign_of_both_models(scored) -> None:
    for number, option in scored.items():
        signs = {
            value > 0
            for value in (
                *(value for years in option["calculator"].values() for value in years.values()),
                *(model["ten_year_billions"] for model in option["models"].values()),
            )
        }
        assert len(signs) == 1, number


def test_a_gap_is_measured_from_the_figure_that_faces_the_model(scored) -> None:
    for number, option in scored.items():
        for key, model in option["models"].items():
            mine = option["calculator"][key][model["faces"]]
            assert mine == pytest.approx(
                model["ten_year_billions"] * (1 + model["gap_pct"] / 100)
            ), (number, key)
    # Only where the report describes a response in Tax-Simulator does the later figure face it.
    after = {
        (number, key)
        for number, option in scored.items()
        for key, model in option["models"].items()
        if model["faces"] == cc.AFTER
    }
    assert after == {(4, cc.TAX_SIMULATOR), (11, cc.TAX_SIMULATOR)}


def test_the_plan_recorded_these_policies() -> None:
    """The plan's section 7 lists the options that the module scores, before the figures."""
    section = PLAN.read_text(encoding="utf-8").split("## 7.", 1)[1].split("\n## ", 1)[0]
    recorded = [int(n) for n in re.findall(r"^\| (\d+) \| .* \| [−+][\d,.]+ \|", section, flags=re.M)]
    assert recorded == [option.number for option in cc.OPTIONS if option.build]


def test_it_is_none_of_the_comparisons() -> None:
    """The report's figures are no target: no scored policy may take one."""
    for name, score in KNOWN_SCORES.items():
        assert "R49052" not in f"{score.source_url} {score.notes}", name


def test_the_document_prints_the_table_the_script_writes(data) -> None:
    assert cross_check_in_document() == render_cross_check(data), (
        "docs/VALIDATION.md: the table of the two other models is not today's. "
        "Run: python scripts/build_current_evidence.py"
    )


def test_the_payroll_tax_alone_stands_beside_each_model_on_its_own_years(data, scored) -> None:
    """One model counts fiscal years and the other calendar years, so each needs a figure."""
    social_security = data["social_security"]
    mine = scored[cc.SOCIAL_SECURITY_OPTION]["calculator"]
    tax = {model: part["calculator"] for model, part in social_security["payroll_tax_billions"].items()}
    assert tax == {model: -figures[cc.BEFORE] for model, figures in mine.items()}
    # Part of the tax for 2035 is paid in the next fiscal year.
    assert tax == pytest.approx({cc.TAX_SIMULATOR: 2_855.6, cc.TAX_CALCULATOR: 3_004.8}, abs=0.05)
    # One figure stands for what the calculator loses again, because the years hardly change it.
    for figures in mine.values():
        lost = 100.0 * (1.0 - figures[cc.AFTER] / figures[cc.BEFORE])
        assert social_security["lost_pct"]["calculator"] == pytest.approx(lost, abs=0.05)
