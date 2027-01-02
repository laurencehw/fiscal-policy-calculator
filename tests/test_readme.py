"""The README's code runs, and its scores are the calculator's own."""

from __future__ import annotations

import dataclasses
import json
import re
from collections import Counter
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import api as api_module
from fiscal_model import api_security
from fiscal_model.app_data import PRESET_POLICIES
from fiscal_model.assistant.rate_limit import _ENV_NAMES, RateLimitConfig
from fiscal_model.baseline import APP_DEFAULT_START_YEAR
from fiscal_model.preset_handler import create_policy_from_preset
from fiscal_model.preset_ids import label_for_preset_id
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.ui.policy_input_presets import ILLUSTRATIVE_CATEGORY, _preset_category

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8").replace(r"\$", "$")

#: The scores in the catalog table, in the order the README prints them.
CATALOG_SCORES = {
    "TCJA / Individual": ["tcja-full-extension"],
    "Income Tax": [
        "millionaires-surtax-act",
        "working-americans-tax-cut",
        "working-americans-surtax",
        "keep-your-pay-act",
    ],
    "Corporate": [
        "corporate-28pct",
        "corporate-15pct",
        "bonus-depreciation-repeal",
        "stock-buyback-tax-4pct",
    ],
    "International Tax": ["gilti-reform"],
    "Tax Credits": [
        "american-family-act-child-credit",
        "ctc-expansion-2021",
        "eitc-childless-expansion",
    ],
    "Payroll / SS": ["niit-expand"],
    "Tax Expenditures": [
        "salt-deduction-eliminate",
        "mortgage-deduction-eliminate",
        "cap-employer-health-exclusion",
        "step-up-basis-eliminate",
    ],
    "IRS Enforcement": ["irs-enforcement-high-income"],
    "Climate / Energy": [
        "carbon-tax-50",
        "carbon-tax-25",
        "clean-energy-credits-end",
        "clean-energy-credits-halve",
    ],
    "Trade / Tariffs": ["tariffs-end-added-since-2025"],
}

#: "+$3.9T" and "-$1,029B". A size such as "$1M" has no sign and is not a score.
SCORE = re.compile(r"(?P<sign>[+-])\$(?P<amount>[\d,.]+)(?P<unit>[BT])\b")


def _rows(header: str, text: str = README) -> list[list[str]]:
    """The body of the table whose header row starts with ``header``."""
    table = text[text.index(header) :].split("\n\n", 1)[0]
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in table.splitlines()[2:]]


def _printed(cell: str) -> list[tuple[float, float]]:
    """Each score in a cell, in billions, with half of its last printed digit."""
    found = []
    for match in SCORE.finditer(cell):
        amount = match["amount"].replace(",", "")
        decimals = len(amount.partition(".")[2])
        scale = {"B": 1.0, "T": 1000.0}[match["unit"]]
        sign = -1.0 if match["sign"] == "-" else 1.0
        found.append((sign * float(amount) * scale, 0.5 * scale / 10**decimals))
    return found


def _page_score(page: str) -> float:
    exported = json.loads((ROOT / "site_data" / "presets" / f"{page}.json").read_text(encoding="utf-8"))
    return exported["conventional"]["ten_year_deficit_impact"]


def test_the_library_examples_run():
    section = README[README.index("### Use as a Python library") :].split("\n## ", 1)[0]
    blocks = re.findall(r"```python\n(.*?)```", section, re.DOTALL)
    assert len(blocks) == 3
    names: dict = {}
    for number, block in enumerate(blocks, start=1):
        exec(compile(block, f"README example {number}", "exec"), names)


def test_the_catalog_table_is_the_catalog():
    rows = _rows("| Category | Examples | Count |")
    counts = Counter(
        _preset_category(spec) for label, spec in PRESET_POLICIES.items() if label != "Custom Policy"
    )
    illustrative = counts.pop(ILLUSTRATIVE_CATEGORY)
    assert {name: int(count) for name, _, count in rows} == {**counts, "*Illustrative figures*": illustrative}

    for name, examples, _ in rows:
        printed = _printed(examples)
        pages = CATALOG_SCORES.get(name, [])
        assert len(printed) == len(pages), name
        for page, (score, rounding) in zip(pages, printed, strict=True):
            assert score == pytest.approx(_page_score(page), abs=rounding), page


@pytest.mark.parametrize(
    ("path", "header"),
    [("README.md", "| Variable | Default | What it does |"), ("docs/DEPLOYMENT.md", "| Variable | Default | Purpose |")],
)
def test_the_limits_on_ask_are_the_codes_own(path, header):
    text = (ROOT / path).read_text(encoding="utf-8")
    printed = {row[0].strip("`"): row[1].strip("`") for row in _rows(header, text)}
    assert set(_ENV_NAMES.values()) <= set(printed)
    for field, name in _ENV_NAMES.items():
        default = getattr(RateLimitConfig(), field)
        if isinstance(default, (int, float)) and not isinstance(default, bool):
            assert float(printed[name]) == default, name


@pytest.fixture(scope="module")
def score():
    """A ten-year score from the route behind the site's Tailor page."""
    api_security.configure(per_minute=100_000, burst=100_000)
    client = TestClient(api_module.app)

    def run(**request) -> float:
        response = client.post("/score", json=request)
        assert response.status_code == 200, response.text
        return response.json()["ten_year_deficit_impact"]

    yield run
    api_security.configure()


def test_the_response_table_is_computed(score):
    corporate_28 = PRESET_POLICIES[label_for_preset_id("corporate-28pct")]
    scorer = FiscalPolicyScorer(start_year=APP_DEFAULT_START_YEAR)

    def top_rate(elasticity: float) -> float:
        return score(rate_change=0.026, income_threshold=400_000, elasticity=elasticity)

    def gains(elasticity: float) -> float:
        return score(policy_type="capital_gains_tax", rate_change=0.02, realization_elasticity=elasticity)

    def corporate(semi_elasticity: float) -> float:
        policy = dataclasses.replace(
            create_policy_from_preset(corporate_28), profit_shifting_semi_elasticity=semi_elasticity
        )
        return scorer.score_policy(policy).total_10_year_cost

    rows = _rows("| Assumption | Proposal | Weaker response | Used | Stronger response |")
    for (assumption, _, *cells), run in zip(rows, (top_rate, gains, corporate), strict=True):
        values = [float(value) for value in assumption.partition(":")[2].split(",")]
        for value, cell in zip(values, cells, strict=True):
            [(printed, rounding)] = _printed(cell)
            assert printed == pytest.approx(run(value), abs=rounding), f"{assumption}: {value}"

    # The middle column is what the calculator uses.
    assert top_rate(0.25) == pytest.approx(_page_score("top-rate-39-6"), abs=0.05)
    assert gains(0.72) == pytest.approx(score(policy_type="capital_gains_tax", rate_change=0.02), abs=0.01)
    assert corporate(0.8) == pytest.approx(_page_score("corporate-28pct"), abs=0.05)


def test_the_known_limitation_on_who_pays_has_todays_gaps():
    evidence = ROOT / "fiscal_model" / "data_files" / "validation" / "current_evidence.json"
    tables = json.loads(evidence.read_text(encoding="utf-8"))["distribution_tests"]
    gaps = [table["average_gap_pp"] for table in tables]
    assert len(tables) == 9
    assert f"Nine published tables, with average gaps of {min(gaps)} to {max(gaps)} share points" in README
    worst = max(tables, key=lambda table: table["average_gap_pp"])
    assert worst["policy_id"] == "jct_salt_cap_2019"
    top = worst["groups"][-1]
    assert top["group"] == "$1,000,000 and over"
    assert (
        f"returns above $1 million get {top['calculated_pct']:.0f}% of the tax cut here "
        f"and {top['published_pct']:.0f}% in the Joint Committee's table"
    ) in README
