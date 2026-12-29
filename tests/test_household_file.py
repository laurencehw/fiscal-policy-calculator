"""What the texts say about the household file, worked out from the file again.

``docs/METHODOLOGY.md`` has a table of what the file gets right and wrong beside the IRS and CBO,
and the credit pages repeat parts of it. A new file, or a new match to the IRS's returns, moves
these figures, and nobody would notice from the scores. How people are sorted into returns is in
``tests/test_tax_units.py``, and what they deduct in ``tests/test_r6c_salt_mechanism.py``.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import pandas as pd
import pytest

from fiscal_model import FiscalPolicyScorer
from fiscal_model import credits_current_law as current_law
from fiscal_model.cbo_income_detail import series
from fiscal_model.cbo_tax_parameters import parameter
from fiscal_model.credits import create_ctc_permanent_extension, create_restore_2021_child_credit
from fiscal_model.microsim.population import (
    load_default_population,
    load_filed_returns,
    without_dependents,
)
from fiscal_model.monthly_child_credit import create_american_family_act_credit
from fiscal_model.validation.public_limitations import public_limitations_for
from fiscal_model.validation.scenarios import TAX_CREDIT_VALIDATION_SCENARIOS
from tests.test_r6c_salt_mechanism import _itemizers_of_2023, _itemizers_the_irs_counts

pytestmark = pytest.mark.usefixtures("february_2026")

ROOT = Path(__file__).resolve().parents[1]
EDITION = "cbo_feb_2026"
LOW = 25_000


def _limitations(preset_id: str) -> str:
    return " ".join(public_limitations_for(preset_id))


@pytest.fixture(scope="module")
def filed() -> pd.DataFrame:
    return load_filed_returns()


@pytest.fixture(scope="module")
def irs() -> pd.DataFrame:
    """The credits of 2023 by class of income, $ billions (the IRS's Table 3.3)."""
    path = ROOT / "fiscal_model" / "data_files" / "irs_soi" / "table_3_3_2023.csv"

    def number(text: str) -> float:
        return float(re.sub(r"[^0-9.]", "", text) or 0)

    with path.open(encoding="utf-8-sig") as handle:
        rows = list(csv.reader(handle))[7:]
    start = next(i for i, row in enumerate(rows) if row[0].startswith("All returns"))
    everybody, classes = rows[start], []
    for row in rows[start + 1 :]:
        if row[0].startswith("Taxable"):
            break
        named = row[0].startswith(("No adjusted", "$1 under"))
        # Dollars are in thousands: the child credit against tax and paid out, and the EITC.
        classes.append([0.0 if named else number(re.split(" under| or", row[0])[0])]
                       + [number(row[column]) / 1e6 for column in (13, 39, 37)])
    table = pd.DataFrame(classes, columns=["floor", "against_tax", "paid_out", "eitc"])
    # The classes add up to the line for all returns, so these are the columns meant.
    for column, name in ((13, "against_tax"), (39, "paid_out"), (37, "eitc")):
        assert table[name].sum() == pytest.approx(number(everybody[column]) / 1e6, abs=0.01)
    return table.assign(child=table["against_tax"] + table["paid_out"])


@pytest.fixture(scope="module")
def credits(filed) -> pd.DataFrame:
    """The credits of 2023 that the household calculator gives the file's returns, $ billions."""
    calculator = current_law.calculator_for(2023)
    for children, name in (("0", "0_children"), ("1", "1_child"), ("2", "2_children"),
                           ("3plus", "3plus_children")):
        for ours, cbos, unit in (("max", "max_credit", 1), ("phasein", "phasein_rate", 100),
                                 ("phaseout_rate", "phaseout_rate", 100)):
            amount = parameter(EDITION, f"tp_eitc_{cbos}_{children}", 2023) / unit
            assert hasattr(calculator, f"eitc_{ours}_{name}")
            setattr(calculator, f"eitc_{ours}_{name}", amount)
    for ours, cbos in (("single", "single"), ("married", "mfj")):
        for name, children in (("0_children", "0"), ("with_children", "1")):
            start = parameter(EDITION, f"tp_eitc_phaseout_{cbos}_{children}", 2023)
            assert hasattr(calculator, f"eitc_phaseout_start_{ours}_{name}")
            setattr(calculator, f"eitc_phaseout_start_{ours}_{name}", start)
    today = current_law.child_credit_today(2023)
    before = calculator.apply_reform(filed, today)
    others = (filed["dependent_count"] - filed["children"]).clip(lower=0)
    billions = filed["weight"] / 1e9
    return pd.DataFrame(
        {
            "agi": filed["agi"],
            "child": current_law.credits_today(before, today, 2023, others) * billions,
            "eitc": before["eitc_value"] * billions,
        }
    )


def test_the_table_in_the_methods_document(filed, irs, credits):
    """Every row of "What it gets right and wrong"."""

    def income(name: str) -> float:
        return float((filed[name] * filed["weight"]).sum() / 1e12)

    def published(name: str) -> float:
        return series(EDITION, f"rev_iit_{name}")[2023] / 1e3

    low, low_irs = credits["agi"] < LOW, irs["floor"] < LOW
    millions, billions, trillions = "{:.1f} million".format, "${:.1f}B".format, "${:.1f}T".format
    expected = {
        "Returns that itemize, above $15,000 of income": (
            millions(_itemizers_of_2023()["itemize"].sum()),
            millions(_itemizers_the_irs_counts()["itemize"].sum()),
        ),
        "Child credit of 2023": (billions(credits["child"].sum()), billions(irs["child"].sum())),
        "Child credit below $25,000 of income": (
            billions(credits["child"][low].sum()),
            billions(irs["child"][low_irs].sum()),
        ),
        "Earned income credit of 2023": (
            billions(credits["eitc"].sum()),
            billions(irs["eitc"].sum()),
        ),
        "Adjusted gross income": (trillions(income("agi")), trillions(published("agi"))),
        "Wages": (trillions(income("wages")), trillions(published("wages"))),
        "Pensions and withdrawals from retirement accounts": (
            trillions(income("retirement_income")),
            trillions(published("pensions")),
        ),
        "Business income, partnerships included": (
            trillions(income("self_employment")),
            trillions(published("business_income")),
        ),
    }
    text = (ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8")
    table = text.split("**What it gets right and wrong**", 1)[1].split("\nSo incomes add up", 1)[0]
    rows = re.findall(r"^\| (.+?) \| (.+?) \| (.+?) \|$", table, flags=re.M)
    assert {name: (mine, theirs) for name, mine, theirs in rows if name.strip("- |")} == expected


def test_the_pages_give_the_same_figures(filed, irs, credits):
    low = credits["child"][credits["agi"] < LOW].sum() / irs["child"][irs["floor"] < LOW].sum()
    assert 1 - credits["child"].sum() / irs["child"].sum() == pytest.approx(0.03, abs=0.005)
    assert 1 - low == pytest.approx(0.40, abs=0.01)
    said = _limitations("ctc-extension")
    assert "3% less of today's credit than the IRS, and about 40% less where income is" in said
    for preset_id in ("american-family-act-child-credit", "ctc-expansion-2021"):
        said = _limitations(preset_id)
        assert "too little of today's credit" in said and "$8B in 2023" in said and "$14B" in said

    pensions = float((filed["retirement_income"] * filed["weight"]).sum() / 1e9)
    share = pensions / series(EDITION, "rev_iit_pensions")[2023]
    assert share == pytest.approx(0.61, abs=0.01)
    assert "about 60% of the pension income that CBO counts" in _limitations(
        "senior-deduction-permanent"
    )


@pytest.mark.parametrize(
    ("preset_id", "create", "share"),
    [
        ("american-family-act-child-credit", create_american_family_act_credit, 14),
        ("ctc-expansion-2021", create_restore_2021_child_credit, 18),
    ],
)
def test_how_much_goes_to_families_that_file_no_return(preset_id, create, share):
    families = without_dependents(load_default_population())
    files = (families["filing_weight"] / families["weight"]).clip(0, 1)
    changes = create().changes_by_family(2026)
    cost = -changes["tax_change"] * changes["weight"]
    to_them = (cost * (1 - files.reindex(changes.index))).sum() / cost.sum()
    assert round(100 * to_them) == share
    assert f"In 2026 about {share}% of the money goes to families" in _limitations(preset_id)


def test_the_extension_on_the_centers_years():
    """The page sets the first ten fiscal years beside the Tax Policy Center's figure."""
    policy = create_ctc_permanent_extension()
    score = FiscalPolicyScorer(start_year=2025, use_real_data=False).score_policy(
        policy, dynamic=False
    )
    assert score.total_10_year_cost == pytest.approx(626.6, abs=0.05)
    assert score.total_10_year_cost / 692.8 - 1 == pytest.approx(-0.10, abs=0.005)
    assert "$627B, 10% less than the published $692.8B" in _limitations("ctc-extension")


def test_the_four_smaller_options_of_tax_foundations_table():
    """The note beside the 2021 credit's comparison lists them with Tax Foundation's figures."""
    cost = dict.fromkeys(("in full", "first dollar", "no limit", "both"), 0.0)
    for year in range(2027, 2037):
        today = current_law.child_credit_today(year)
        no_limit = {"actc_max_per_child": today["ctc_amount"]}
        changes = {
            "in full": {"ctc_fully_refundable": True},
            "first dollar": {"actc_earned_threshold": 0.0},
            "no limit": no_limit,
            "both": {"actc_earned_threshold": 0.0} | no_limit,
        }
        for name, change in changes.items():
            families = current_law._changes(today, {**today, **change}, year)
            cost[name] -= float((families["tax_change"] * families["weight"]).sum() / 1e9)
    note = " ".join(TAX_CREDIT_VALIDATION_SCENARIOS["ctc_2021_current_law"]["limitations"])
    figures = re.findall(r"\$([0-9.]+)B against \$([0-9.]+)B", note)
    assert [float(mine) for mine, _ in figures] == pytest.approx(list(cost.values()), abs=0.05)
    assert [theirs for _, theirs in figures] == ["205.5", "14.8", "22.7", "42.7"]
