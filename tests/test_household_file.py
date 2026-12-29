"""What the texts say about the household file, worked out from the file again.

``docs/METHODOLOGY.md`` has a table of what the file gets right and wrong beside the IRS and CBO.
A new file, or a new match to the IRS's returns, moves these figures, and nobody would notice from
the scores. How people are sorted into returns is in ``tests/test_tax_units.py``, what they deduct
in ``tests/test_r6c_salt_mechanism.py``, and the credits beside what the IRS paid in
``tests/test_household_checks.py``.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import pytest

from fiscal_model import FiscalPolicyScorer
from fiscal_model import credits_current_law as current_law
from fiscal_model.cbo_income_detail import series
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


def _limitations(preset_id: str) -> str:
    return " ".join(public_limitations_for(preset_id))


@pytest.fixture(scope="module")
def filed() -> pd.DataFrame:
    return load_filed_returns()


def test_the_table_in_the_methods_document(filed):
    """Every row of "What it gets right and wrong"."""

    def income(name: str) -> float:
        return float((filed[name] * filed["weight"]).sum() / 1e12)

    def published(name: str) -> float:
        return series(EDITION, f"rev_iit_{name}")[2023] / 1e3

    millions, trillions = "{:.1f} million".format, "${:.1f}T".format
    billions = "${:.0f}B".format
    itemizers, irs = _itemizers_of_2023().sum(), _itemizers_the_irs_counts().sum()
    expected = {
        "Returns that itemize, above $15,000 of income": (
            millions(itemizers["itemize"]),
            millions(irs["itemize"]),
        ),
        "Mortgage interest they deduct": (
            billions(itemizers["interest"]),
            billions(irs["interest"]),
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


def test_the_page_on_older_people_gives_the_same_pensions(filed):
    pensions = float((filed["retirement_income"] * filed["weight"]).sum() / 1e9)
    share = pensions / series(EDITION, "rev_iit_pensions")[2023]
    assert share == pytest.approx(0.62, abs=0.01)
    assert "about 60% of the pension income that CBO counts" in _limitations(
        "senior-deduction-permanent"
    )


@pytest.mark.parametrize(
    ("preset_id", "create", "share"),
    [
        ("american-family-act-child-credit", create_american_family_act_credit, 4),
        ("ctc-expansion-2021", create_restore_2021_child_credit, 6),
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
    assert score.total_10_year_cost == pytest.approx(639.3, abs=0.05)
    assert score.total_10_year_cost / 692.8 - 1 == pytest.approx(-0.08, abs=0.005)
    assert "$639B, 8% less than the published $692.8B" in _limitations("ctc-extension")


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
