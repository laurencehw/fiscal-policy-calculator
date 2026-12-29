"""What the income in the household file consists of (``planning/lanes/REVIEW_income_mix.md``).

The IRS's Table 1.4 says how much of each kind of income a class has. The records made up for the
highest incomes have that mix, and the weights of all other returns are set to it. How many people
have each kind is another matter, and ``tests/test_household_file.py`` sets that beside the IRS.
"""

from __future__ import annotations

from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fiscal_model.credits_current_law import CHILD_BANDS
from fiscal_model.data.cps_asec import load_tax_microdata
from fiscal_model.microsim import population
from fiscal_model.microsim.income_mix import (
    columns_of_added_records,
    counted_in,
    income_of_each_kind,
    with_gains_split,
)
from fiscal_model.microsim.population import load_filed_returns, match_filers
from fiscal_model.microsim.top_tail import SYNTHETIC_SOURCE_LABEL, augment_top_tail
from fiscal_model.microsim.work_numbers import in_two_copies

YEAR = 2023
ROOT = Path(__file__).resolve().parents[1]

#: The IRS's class from $2 million to $5 million, in billions (Table 1.4).
FLOOR = 2_000_000
ITS_INCOME = {
    "wages": 199.732,
    "business": 201.701,
    "interest": 43.554,
    "qualified_dividends": 28.048,
    "capital_gains": 109.023,
    "pensions": 6.942,
    "social_security": 1.667,
}
#: Its adjusted gross income (Table 1.1), a little more than these kinds together, and its gains and
#: dividends taxed at 0%, 15% and 20% (Table 3.5).
ALL_ITS_INCOME = 602.88
AT_THE_LOWER_RATES = 0.559 + 7.313 + 111.444

#: Dependents per return in 2022, by the lower limit of the class
#: (https://www.irs.gov/pub/irs-soi/22in55cmcsv.csv, "Historic Table 2").
DEPENDENTS_THE_IRS_COUNTS = {
    25_000: 0.505,
    50_000: 0.512,
    75_000: 0.580,
    100_000: 0.723,
    200_000: 0.887,
    500_000: 0.987,
    1_000_000: 0.954,
}


def _by_class(rows: pd.DataFrame, amounts: np.ndarray) -> np.ndarray:
    mix = counted_in(YEAR)
    income_class = mix.class_of(rows["agi"].to_numpy(dtype=float))
    return np.bincount(income_class, weights=rows["weight"] * amounts, minlength=len(mix.floors))


@pytest.fixture(scope="module")
def filed() -> pd.DataFrame:
    return load_filed_returns()


@pytest.fixture(scope="module")
def with_high_incomes() -> pd.DataFrame:
    survey, _ = load_tax_microdata()
    return augment_top_tail(survey, year=YEAR, by_status=True)[0]


class TestOneClassByHand:
    def _place(self) -> int:
        return counted_in(YEAR).floors.tolist().index(FLOOR)

    def test_a_kinds_share_is_its_part_of_the_seven_together(self):
        together = sum(ITS_INCOME.values())
        for kind, amount in ITS_INCOME.items():
            share = counted_in(YEAR).share_of(kind)[self._place()]
            assert share == pytest.approx(amount / together, abs=1e-5), kind

    def test_most_gains_are_taxed_at_the_lower_rates(self):
        """What is taxed at 0%, 15% and 20%, less the qualified dividends, over all net gains."""
        together = sum(ITS_INCOME.values())
        dividends = ITS_INCOME["qualified_dividends"] / together
        gains = ITS_INCOME["capital_gains"] / together
        part = (AT_THE_LOWER_RATES / ALL_ITS_INCOME - dividends) / gains
        assert part == pytest.approx(0.815, abs=0.001)
        assert counted_in(YEAR).gains_at_lower_rates[self._place()] == pytest.approx(part, abs=1e-3)

    def test_a_dollar_of_a_made_up_income(self):
        dollar = columns_of_added_records(YEAR)[self._place()]
        together = sum(ITS_INCOME.values())
        assert dollar["other_income"] == pytest.approx(ITS_INCOME["business"] / together, abs=1e-5)
        # 85 cents of each dollar of benefits are taxed at such incomes.
        benefits = ITS_INCOME["social_security"] / together / 0.85
        assert dollar["social_security"] == pytest.approx(benefits, abs=1e-5)
        assert sum(dollar.values()) - 0.15 * dollar["social_security"] == pytest.approx(1.0)


class TestTheMadeUpRecords:
    def test_their_business_income_is_no_investment_income(self, with_high_incomes):
        """The owner is taken to work in the business, so it owes no 3.8% tax."""
        added = with_high_incomes[with_high_incomes["source"] == SYNTHETIC_SOURCE_LABEL]
        assert (added["other_income"] > 0).all()
        investments = added[["interest_income", "dividend_income", "capital_gains"]].sum(axis=1)
        np.testing.assert_allclose(added["investment_income"], investments)

    @pytest.mark.parametrize(("married", "children"), [(1, 0.93), (0, 0.13)])
    def test_they_have_the_children_of_the_surveys_families(
        self, with_high_incomes, married, children
    ):
        """Whole children, and as many on average as the families with $500,000 or more."""
        ours = with_high_incomes[
            (with_high_incomes["agi"] >= 500_000)
            & (with_high_incomes["claimed"] == 0)
            & (with_high_incomes["married"] == married)
        ].assign(under_18=lambda rows: rows[CHILD_BANDS].sum(axis=1))
        added = ours["source"] == SYNTHETIC_SOURCE_LABEL
        survey = ours[~added & (ours["agi"] < 1_000_000)]
        assert np.average(survey["under_18"], weights=survey["weight"]) == pytest.approx(
            children, abs=0.03
        )
        assert ours.loc[added, "under_18"].mean() == pytest.approx(children, abs=0.03)
        assert (ours.loc[added, "under_18"] % 1 == 0).all()
        # The same children in every class, so that no class is lucky.
        income_class = counted_in(YEAR).class_of(ours.loc[added, "agi"].to_numpy())
        average = ours.loc[added, "under_18"].groupby(income_class).mean()
        assert len(average) == 5 and average.nunique() == 1


class TestTheMatchedFile:
    def test_every_class_has_the_irs_amount_of_each_kind(self, filed):
        """From $5,000 of income up, wages too, which are what the other kinds leave."""
        mix = counted_in(YEAR)
        checked = 0
        for kind, dollars in income_of_each_kind(filed).items():
            here, irs = _by_class(filed, dollars), mix.share_of(kind) * mix.income
            for floor, mine, published in zip(mix.floors, here, irs, strict=True):
                if floor >= 5_000 and published > 0.5e9:
                    assert mine == pytest.approx(published, rel=2e-3), (kind, floor)
                    checked += 1
        assert checked > 100

    def test_each_amount_and_each_number_that_was_asked_for_is_met(self, with_high_incomes):
        units = in_two_copies(with_gains_split(with_high_incomes, YEAR))
        _, diagnostics = match_filers(units, YEAR)
        assert not diagnostics.missed_counts
        assert not diagnostics.missed_amounts
        assert {asked.name for asked in diagnostics.amounts} == {
            *(kind for kind in ITS_INCOME if kind != "wages"),
            "children",
        }

    def test_the_kinds_move_no_children_out_of_a_class(self, with_high_incomes, monkeypatch):
        """Older people have the pensions, so without this rule their returns would push
        families with children out of the middle classes."""
        units = in_two_copies(with_gains_split(with_high_incomes, YEAR))
        children = units[CHILD_BANDS].sum(axis=1).to_numpy(dtype=float)
        filing, _ = match_filers(units, YEAR)
        monkeypatch.setattr(population, "incomes_by_kind", lambda *_: [])
        without_kinds, _ = match_filers(units, YEAR)
        after, before = (
            _by_class(units.assign(weight=weight), children) for weight in (filing, without_kinds)
        )
        np.testing.assert_allclose(after, before, rtol=2e-3, atol=100)

    def test_the_dependents_on_a_return_are_a_check(self, filed):
        """Nothing asks for them. The methods document says how close they come."""
        gaps = {}
        for low, high in pairwise([*DEPENDENTS_THE_IRS_COUNTS, float("inf")]):
            here = filed[(filed["agi"] >= low) & (filed["agi"] < high)]
            mine = np.average(here["dependent_count"], weights=here["weight"])
            gaps[low] = mine / DEPENDENTS_THE_IRS_COUNTS[low] - 1
        assert max(map(abs, gaps.values())) < 0.05, gaps
        text = " ".join((ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8").split())
        assert "it is within 5% of the IRS's count for 2022 in every class from $25,000 up" in text

    def test_the_part_of_gains_at_the_lower_rates_is_what_the_document_says(self, filed):
        parts = counted_in(YEAR).gains_at_lower_rates
        has = filed[filed["capital_gains"] > 0]
        share = has["gains_at_lower_rates"] / has["capital_gains"]
        assert share.min() == pytest.approx(min(parts)) and share.max() == pytest.approx(max(parts))
        text = " ".join((ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8").split())
        assert f"for each class (table 3.5), {min(parts):.0%} to {max(parts):.0%}." in text
