"""
Each kind of income of the household file grows on CBO's path for it.

The first class works out three families by hand (``planning/lanes/REVIEW_incomes_by_kind.md``).
The second one is about the kinds and the benefits, and the third about the columns of the file.
That the file has CBO's amounts of a year, its returns and its people is tested in
``tests/test_families_by_year.py``.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fiscal_model.cbo_income_detail import series
from fiscal_model.edition import on_edition
from fiscal_model.microsim.families_by_year import (
    BENEFITS_PAID,
    DEDUCTIONS,
    KINDS,
    PARTS,
    WEIGHTS,
    _grown,
    benefits_over_2023,
    growth_of_families,
    households_in,
)
from fiscal_model.microsim.population import load_default_population
from fiscal_model.microsim.tax_units import taxed_benefits
from fiscal_model.microsim.year_law import calculator_in

pytestmark = pytest.mark.usefixtures("february_2026")

EDITION = "cbo_feb_2026"
SOURCES = (
    Path(__file__).resolve().parent.parent
    / "fiscal_model" / "data_files" / "budget_anatomy" / "sources"
)

class TestThreeFamiliesByHand:
    #: Round numbers instead of CBO's.
    GROWTH = {
        "wages": 1.1,
        "self_employment": 1.0,
        "interest_income": 1.2,
        "dividend_income": 1.0,
        "capital_gains": 1.5,
        "retirement_income": 1.4,
        "unemployment": 1.1,
        "other_income": 1.3,
        "social_security": 1.2,
    }

    def _raised(self, **columns: float) -> dict[str, float]:
        family = {**dict.fromkeys((*self.GROWTH, "investment_income"), 0.0), "married": 1, **columns}
        grown = _grown(pd.DataFrame([family]), self.GROWTH)
        return {name: float(amount[0]) for name, amount in grown.items()}

    def test_a_couple_with_pay_and_gains(self):
        couple = self._raised(
            wages=100_000.0,
            wages_spouse=40_000.0,
            capital_gains=20_000.0,
            interest_income=500.0,
            dividend_income=1_000.0,
            other_income=3_000.0,
            # Without $1,000 of the $3,000, which is alimony.
            investment_income=23_500.0,
            agi=124_500.0,
        )
        assert couple["wages"] == pytest.approx(110_000)
        assert couple["wages_spouse"] == pytest.approx(44_000)
        assert couple["capital_gains"] == 30_000
        # $110,000 of pay, $30,000 of gains, $600 of interest, $1,000 and $3,900.
        assert couple["agi"] == pytest.approx(145_500)
        # $600, $1,000, $30,000 and $2,000 of rents that became $2,600.
        assert couple["investment_income"] == pytest.approx(34_200)

    def test_a_retired_couple_pays_tax_on_more_of_its_benefits(self):
        """A pension of $30,000 and benefits of $40,000.

        With half the benefits that is $50,000, and $11,100 are taxed: 85 cents of each dollar
        above $44,000 and $6,000. Later it is $42,000 and $48,000, so $66,000 and $24,700.
        """
        couple = self._raised(retirement_income=30_000.0, social_security=40_000.0, agi=41_100.0)
        assert couple["retirement_income"] == 42_000
        assert couple["social_security"] == 48_000
        assert couple["agi"] == pytest.approx(42_000 + 24_700)

    def test_the_thresholds_for_taxed_benefits_stay_where_they_are(self):
        """A single person with $12,000 and $24,000 is under $25,000, and later $6,200 over it."""
        person = self._raised(
            married=0, retirement_income=12_000.0, social_security=24_000.0, agi=12_000.0
        )
        assert person["agi"] == pytest.approx(16_800 + 3_100)

    def test_a_table_without_the_second_earners_pay_works_too(self):
        assert "wages_spouse" not in self._raised(wages=50_000.0, agi=50_000.0)


class TestTheKinds:
    def test_two_columns_go_with_a_larger_kind(self):
        """CBO counts rents, estates and trusts as business income. That unemployment benefits
        go with wages is an assumption."""
        assert KINDS["other_income"] == KINDS["self_employment"] == "business"
        assert KINDS["unemployment"] == KINDS["wages"] == "wages"

    def test_benefits_go_by_calendar_years(self):
        """A year has three quarters of its fiscal year and one of the next (billions of dollars)."""
        in_2023 = 0.75 * 1_347.961 + 0.25 * 1_454.382
        in_2026 = 0.75 * 1_665.942 + 0.25 * 1_768.983
        assert benefits_over_2023(EDITION, 2026) == pytest.approx(in_2026 / in_2023, rel=1e-12)

    def test_the_benefits_already_paid_are_cbos(self):
        with (SOURCES / "historical_budget_annual_fy_2026-02.csv").open(newline="") as file:
            paid = {
                int(row["date"].removeprefix("FY")): float(row["value"])
                for row in csv.DictReader(file)
                if row["variable"] == "mand_social_security"
            }
        assert {year: paid[year] for year in BENEFITS_PAID} == BENEFITS_PAID

    def test_no_year_is_missing_between_them_and_the_projection(self):
        """When this fails, a new projection is live: add the year before its table begins."""
        from fiscal_model.cbo_baseline_data import budget_tables
        from fiscal_model.edition import LIVE_EDITION

        projected = budget_tables()[LIVE_EDITION]["social_security_gross"]
        known = {*BENEFITS_PAID, *projected}
        assert known == set(range(min(BENEFITS_PAID), max(projected) + 1))

    def test_an_older_projection_gives_its_own_growth(self):
        """CBO expected much less from gains in January 2025."""
        older, newer = (
            growth_of_families(edition, 2026).incomes.kinds["capital_gains"]
            for edition in ("cbo_jan_2025", EDITION)
        )
        assert older == pytest.approx(1.28, abs=0.01)
        assert newer == pytest.approx(1.57, abs=0.01)

    def test_a_projection_without_outlays_says_so(self):
        with on_edition("cbo_feb_2024"), pytest.raises(KeyError, match="no table of CBO's outlays"):
            households_in(2026)


class TestTheWholeFile:
    def test_nothing_changes_in_2023(self):
        file, families = load_default_population(), households_in(2023)
        pd.testing.assert_frame_equal(families[file.columns], file)

    def test_an_income_is_the_sum_of_its_kinds(self):
        """The eight kinds and the taxed part of the benefits, to the dollar."""
        families = households_in(2026)
        others = families[list(KINDS)].sum(axis=1).to_numpy()
        taxed = taxed_benefits(others, families["social_security"], families["married"] == 1)
        np.testing.assert_allclose(families["agi"], others + taxed, atol=1.0)

    def test_a_part_of_an_income_grows_with_it(self):
        """The second earner's pay with the couple's, and the gains at the lower rates with all."""
        file, families = load_default_population(), households_in(2026)
        assert set(PARTS) == {"wages_spouse", "gains_at_lower_rates"}
        for part, kind in PARTS.items():
            has = file[part] != 0
            assert has.sum() > 1_000
            for frame in (file, families):
                assert (frame[part].abs() <= frame[kind].abs() + 1e-6).all()
            np.testing.assert_allclose(
                families.loc[has, part] / file.loc[has, part],
                families.loc[has, kind] / file.loc[has, kind],
            )

    def test_every_other_column_stays_as_it_is(self):
        file, families = load_default_population(), households_in(2026)
        dollars = {*KINDS, *PARTS, *DEDUCTIONS, *WEIGHTS, "investment_income"}
        same = [name for name in file if name not in {*dollars, "social_security", "agi"}]
        assert "children" in same
        pd.testing.assert_frame_equal(families[same], file[same])


def test_the_methods_document_prints_the_check_on_taxable_income():
    """Its section "The Families and the Law of a Year" sets it beside CBO's."""
    path = Path(__file__).resolve().parent.parent / "docs" / "METHODOLOGY.md"
    lines = path.read_text(encoding="utf-8").splitlines()
    for year in (2023, 2026, 2030, 2035):
        calculator = calculator_in(year)
        tax = calculator.calculate(households_in(year))
        people = tax["filing_weight"] / 1e9
        taxable = np.maximum(tax["taxable_income"], 0.0)
        gains = np.minimum(calculator.preferential_income(tax), taxable)
        amounts = (
            float((gains * people).sum()),
            series(EDITION, "rev_iit_taxable_capgains_divs")[year],
            float(((taxable - gains) * people).sum()),
            series(EDITION, "rev_iit_taxable_ordinary")[year],
        )
        assert f"| {year} | " + " | ".join(f"${amount:,.0f}B" for amount in amounts) + " |" in lines
