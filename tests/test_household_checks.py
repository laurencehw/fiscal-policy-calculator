"""The credits of the household file beside what the IRS paid to families.

``fiscal_model/validation/household_checks.py`` works them out. The IRS's dollars set no weight
of the file, so a new file or a new match moves these gaps, and the pages, the comparison notes
and ``docs/METHODOLOGY.md`` quote them. Plans: ``planning/lanes/REVIEW_children_on_returns.md`` and
``REVIEW_workers_without_children.md`` beside it.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fiscal_model import cbo_population
from fiscal_model import credits_current_law as current_law
from fiscal_model.data.irs_soi import IRSSOIData
from fiscal_model.edition import on_edition
from fiscal_model.microsim.population import load_filed_returns, returns_with_credits
from fiscal_model.validation import household_checks as module
from fiscal_model.validation.household_checks import Check, household_checks
from fiscal_model.validation.public_limitations import public_limitations_for
from fiscal_model.validation.scenarios import TAX_CREDIT_VALIDATION_SCENARIOS

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def checks() -> dict[str, Check]:
    return {check.id: check for check in household_checks()}


def _limitations(preset_id: str) -> str:
    return " ".join(public_limitations_for(preset_id))


def test_the_irs_tables_add_up_to_the_totals_that_it_prints():
    """The IRS rounds each class, so the sum can be a little off its line for all returns."""
    of_2021 = module._printed("child_credit_2021.csv")
    for column, printed in (
        ("advance_returns", 36_302_995),
        ("advance_thousands", 89_662_280),
        ("credit_returns", 40_081_611),
        ("credit_thousands", 122_124_345),
    ):
        assert sum(row[column] for row in of_2021) == pytest.approx(printed, abs=3), column
    of_2023 = module._printed("earned_income_credit_2023.csv")
    assert sum(row["returns"] for row in of_2023) == 24_439_936
    assert sum(row["credit_thousands"] for row in of_2023) == 66_269_998
    without_children = module._printed("workers_without_children_2021.csv")
    assert sum(row["returns"] for row in without_children) == 15_108_515
    assert sum(row["credit_thousands"] for row in without_children) == 12_427_886


def test_the_earned_income_credit_by_income_adds_up_to_the_one_by_children():
    """Both are the IRS's table 2.5 for 2023. The match reads the first, and the check the second."""
    path = ROOT / "fiscal_model" / "data_files" / "irs_soi" / "earned_income_credit_by_children_2023.csv"
    by_income = pd.read_csv(path, comment="#")
    here = by_income.groupby("children")[["returns", "credit_thousands"]].sum()
    printed = module._printed("earned_income_credit_2023.csv")
    assert here.to_numpy(dtype=float).tolist() == [
        [row["returns"], row["credit_thousands"]] for row in printed
    ]
    alone = by_income[by_income["children"] == 0]
    matched = IRSSOIData().get_workers_without_children(2023)
    # The returns without income are left out, and nobody without children gets the credit above.
    assert sum(matched) == alone["returns"].sum() - alone["without_income"].sum()
    floors = [row.agi_floor for row in IRSSOIData().get_family_credits(2023)]
    assert [floor for floor, returns in zip(floors, matched, strict=True) if returns] == [
        1, 5_000, 10_000, 15_000, 20_000
    ]


def test_table_3_3_adds_up_to_its_line_for_all_returns():
    """The columns are found by their headings. This reads the total by its place in the file."""
    path = ROOT / "fiscal_model" / "data_files" / "irs_soi" / "table_3_3_2023.csv"
    with path.open(encoding="utf-8-sig") as handle:
        everybody = next(row for row in csv.reader(handle) if row[0].startswith("All returns"))

    def number(column: int) -> float:
        return float(re.sub(r"[^0-9.]", "", everybody[column]))

    classes = IRSSOIData().get_family_credits(2023)
    for column, name in ((13, "against_tax"), (39, "refunded"), (37, "earned_income")):
        total = sum(getattr(row, name) for row in classes)
        assert total == pytest.approx(number(column) / 1e6, abs=0.01), name
    both = IRSSOIData().get_family_credits(2023)
    of_2023 = {check.id: check for check in household_checks()}
    assert of_2023["child_credit_of_2023"].irs == pytest.approx(
        sum(row.against_tax + row.refunded for row in both)
    )
    # Two tables of the IRS, the second one printed by the Congressional Research Service.
    assert of_2023["earned_income_credit_of_2023"].irs == pytest.approx(
        sum(row.earned_income for row in both), abs=0.01
    )


@pytest.mark.parametrize(
    ("check_id", "irs", "here"),
    [
        ("child_credit_of_2021", 211.8, 216.0),
        ("child_credit_of_2023", 119.0, 122.6),
        ("earned_income_credit_of_2023", 66.3, 67.1),
        ("workers_without_children_of_2021", 12.4, 14.7),
    ],
)
def test_the_totals(checks, check_id, irs, here):
    assert checks[check_id].irs == pytest.approx(irs, abs=0.06)
    assert checks[check_id].here == pytest.approx(here, abs=0.06)


def test_what_the_pages_say_about_the_credit_of_2021(checks):
    check = checks["child_credit_of_2021"]
    said = f"That gives ${check.here:.0f} billion, and the IRS's early count has ${check.irs:.0f} billion"
    furthest = max(abs(row.here / row.irs - 1) for row in check.rows)
    assert 0.05 < furthest < 0.06
    for preset_id in ("american-family-act-child-credit", "ctc-expansion-2021"):
        assert said in _limitations(preset_id)
        assert "Every income group is within 6% of the IRS's." in _limitations(preset_id)
    assert check.to_families_that_file_nothing == pytest.approx(3.6, abs=0.06)


def test_what_the_page_on_the_extension_says_about_2023(checks):
    """Its limits compare the whole credit and the part below $25,000 of income with the IRS."""
    filed = load_filed_returns()
    with on_edition("cbo_feb_2026"):
        law = current_law.child_credit_today(2023)
        returns = current_law.calculator_for(2023).apply_reform(filed, law)
        others = returns["dependent_count"] - current_law.children_who_count(returns, law)
        parts = current_law.credits_by_part(returns, law, 2023, others)
    credit = (parts[0] + parts[1]).to_numpy(dtype=float) * filed["weight"].to_numpy(dtype=float) / 1e9
    low = filed["agi"].to_numpy(dtype=float) < 25_000
    irs = IRSSOIData().get_family_credits(2023)
    irs_low = sum(row.against_tax + row.refunded for row in irs if row.agi_floor < 25_000)

    check = checks["child_credit_of_2023"]
    assert credit.sum() == pytest.approx(check.here, abs=0.05)
    more, less = check.here / check.irs - 1, 1 - credit[low].sum() / irs_low
    said = _limitations("ctc-extension")
    assert f"{more:.0%} more of today's credit than the IRS, and {less:.0%} less where income" in said
    note = " ".join(TAX_CREDIT_VALIDATION_SCENARIOS["ctc_extension"]["limitations"])
    assert f"${credit[low].sum():.1f}B of the credit of 2023, where the IRS has ${irs_low:.1f}B" in note


def test_what_the_page_says_about_workers_without_children(checks):
    """The credit it brings back was paid in 2021. The one of 2023 follows from the match."""
    in_2021 = checks["workers_without_children_of_2021"]
    said = _limitations("eitc-childless-expansion")
    assert (
        f"I get ${in_2021.here:.1f} billion for it, and the IRS paid ${in_2021.irs:.1f} billion."
    ) in said
    assert in_2021.here > in_2021.irs
    assert "The cost of this proposal may be too high." in said
    for row in ("biden_eitc_childless", "eitc_childless_2021_indexed"):
        note = " ".join(TAX_CREDIT_VALIDATION_SCENARIOS[row]["limitations"])
        assert f"gives ${in_2021.here:.1f}B, where the IRS paid ${in_2021.irs:.1f}B" in note
    alone = checks["earned_income_credit_of_2023"].rows[0]
    assert alone.here == pytest.approx(alone.irs, rel=0.03)


def test_the_table_in_the_methods_document(checks):
    text = (ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8")
    section = text.split("**Beside what the IRS paid to families.**", 1)[1]
    table, rest = section.split("\nThe IRS's figures are", 1)
    printed = [
        (float(here), float(irs))
        for here, irs in re.findall(r"^\| .+? \| ([0-9.]+) \| ([0-9.]+) \|$", table, flags=re.M)
    ]
    expected = [
        (round(line.here, 1), round(line.irs, 1))
        for check in checks.values()
        for line in (check, *check.rows)
    ]
    assert printed == expected
    _, one, two, large = checks["earned_income_credit_of_2023"].rows
    in_2021 = checks["workers_without_children_of_2021"]
    rest = " ".join(rest.split())
    assert f"get {large.here / large.irs - 1:.0%} too much of the earned income credit" in rest
    small, middle = (1 - row.here / row.irs for row in (one, two))
    assert f"families with one child {small:.0%} too little" in rest
    assert f"families with two {middle:.0%} too little" in rest
    assert (
        f"workers without children comes out {in_2021.here / in_2021.irs - 1:.0%} too high" in rest
    )
    assert "most of all for people of 65 and over" in rest
    over = {row.group: row.here / row.irs for row in in_2021.rows}
    assert max(over, key=over.__getitem__) == "65 and over"


def test_what_the_methods_document_says_about_children_of_17():
    filed = module._families()
    seventeen = float((filed["dependents_age_17"] * filed["weight"]).sum()) / 1e6
    counted = cbo_population.children(2023).age_17 / 1e6
    text = " ".join((ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8").split())
    assert f"The file also has {seventeen:.1f} million children of 17, where CBO counts {counted:.1f} million" in text


def test_the_match_uses_numbers_of_returns_and_no_dollars_of_credits():
    """The dollars of the credits are only a check as long as no weight rests on them."""
    families = module._families()
    loader = IRSSOIData()
    published = loader.get_family_credits(2023)
    numbers = [
        [row.against_tax_returns for row in published],
        [row.refunded_returns for row in published],
        loader.get_workers_without_children(2023),
    ]
    counts = returns_with_credits(families)
    assert [list(count.published) for count in counts] == numbers
    assert all(count.rows.dtype == np.bool_ for count in counts)
