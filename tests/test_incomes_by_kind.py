"""
Each kind of income of the household file grows on CBO's path for it.

The method is section 2 of ``planning/lanes/REVIEW_incomes_by_kind.md``. The first class works
out three families by hand, the second sets the growth beside CBO's tables, and the third checks
the file as a whole.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fiscal_model.cbo_income_detail import income_per_return_growth, series
from fiscal_model.edition import on_edition
from fiscal_model.microsim.population import load_default_population
from fiscal_model.microsim.tax_units import taxed_benefits
from fiscal_model.microsim.year_law import (
    _PARTS as PARTS,
)
from fiscal_model.microsim.year_law import (
    BENEFITS_PAID,
    DEDUCTIONS,
    KINDS,
    WEIGHTS,
    _grown,
    _of_each_kind,
    calculator_in,
    growth_by_kind,
    households_in,
)

pytestmark = pytest.mark.usefixtures("february_2026")

EDITION = "cbo_feb_2026"
SOURCES = (
    Path(__file__).resolve().parent.parent
    / "fiscal_model" / "data_files" / "budget_anatomy" / "sources"
)

#: Growth per return since 2023, from the plan's table in section 1. It was worked out from CBO's
#: tables before the method was written.
CBO_PER_RETURN = {
    2026: (1.122, 1.097, 1.208, 1.099, 1.687, 1.394, 1.196),
    2030: (1.281, 1.282, 1.524, 1.117, 1.485, 1.451, 1.450),
    2035: (1.493, 1.522, 1.685, 1.443, 1.669, 1.627, 1.774),
}
IN_THAT_ORDER = (
    "wages",
    "self_employment",
    "interest_income",
    "dividend_income",
    "capital_gains",
    "retirement_income",
    "social_security",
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


class TestTheGrowthOfEachKind:
    @pytest.mark.parametrize("year", CBO_PER_RETURN)
    def test_it_is_cbos_growth_and_one_factor_for_all_but_the_benefits(self, year):
        growth = growth_by_kind(year)
        cbo = dict(zip(IN_THAT_ORDER, CBO_PER_RETURN[year], strict=True))
        assert growth["social_security"] == pytest.approx(cbo.pop("social_security"), abs=6e-4)
        factors = {name: growth[name] / grown for name, grown in cbo.items()}
        assert max(factors.values()) / min(factors.values()) == pytest.approx(1.0, abs=1.5e-3)
        # In 2023 each class of income has the IRS's amount of each kind, so together they
        # grow almost as the average income does (``REVIEW_income_mix.md``).
        assert 0.997 < factors["wages"] < 1.004
        # CBO counts rents, estates and trusts as business income, and unemployment benefits
        # have no line that grows with them.
        assert growth["other_income"] == growth["self_employment"]
        assert growth["unemployment"] == growth["wages"]

    def test_benefits_go_by_calendar_years(self):
        """A year has three quarters of its fiscal year and one of the next (billions of dollars)."""
        in_2023 = 0.75 * 1_347.961 + 0.25 * 1_454.382
        in_2026 = 0.75 * 1_665.942 + 0.25 * 1_768.983
        returns = series(EDITION, "rev_iit_returns_total")
        per_return = in_2026 / in_2023 / (returns[2026] / returns[2023])
        assert growth_by_kind(2026)["social_security"] == pytest.approx(per_return, rel=1e-12)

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
        with on_edition("cbo_jan_2025"):
            older = growth_by_kind(2026)["capital_gains"]
        assert older == pytest.approx(1.44, abs=0.01)
        assert growth_by_kind(2026)["capital_gains"] == pytest.approx(1.69, abs=0.01)

    def test_a_projection_without_outlays_says_so(self):
        with on_edition("cbo_feb_2024"), pytest.raises(KeyError, match="no table of CBO's outlays"):
            growth_by_kind(2026)


class TestTheWholeFile:
    @pytest.mark.parametrize("edition", ["cbo_jan_2025", EDITION])
    @pytest.mark.parametrize("year", [2025, 2026, 2030, 2035])
    def test_the_average_return_grows_as_cbo_projects(self, edition, year):
        file = load_default_population()
        with on_edition(edition):
            families = households_in(year)
        average = [
            np.average(frame["agi"], weights=frame["filing_weight"]) for frame in (file, families)
        ]
        expected = income_per_return_growth(edition, 2023, year)
        assert average[1] / average[0] == pytest.approx(expected, rel=1e-9)

    def test_nothing_changes_in_2023(self):
        file, families = load_default_population(), households_in(2023)
        incomes = [*KINDS, *PARTS, "investment_income", "social_security", "agi"]
        pd.testing.assert_frame_equal(families[incomes], file[incomes].astype(float))

    def test_an_income_is_the_sum_of_its_kinds(self):
        """The eight kinds and the taxed part of the benefits, to the dollar."""
        families = households_in(2026)
        others = families[list(KINDS)].sum(axis=1).to_numpy()
        taxed = taxed_benefits(others, families["social_security"], families["married"] == 1)
        np.testing.assert_allclose(families["agi"], others + taxed, atol=1.0)

    def test_deductions_grow_with_income_per_return_and_the_file_with_returns(self):
        file, families, later = load_default_population(), households_in(2026), households_in(2030)
        incomes = income_per_return_growth(EDITION, 2026, 2030)
        # The deductions for tips, overtime and car loans end with 2028 and are tested apart.
        for name in DEDUCTIONS[:-1]:
            np.testing.assert_allclose(later[name], families[name] * incomes)
        returns = series(EDITION, "rev_iit_returns_total")
        for name in WEIGHTS:
            np.testing.assert_allclose(families[name], file[name] * returns[2026] / returns[2023])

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


def test_the_methods_document_prints_the_growth_and_the_check_on_taxable_income():
    """Its section "The Families and the Law of a Year" has a table of each."""
    path = Path(__file__).resolve().parent.parent / "docs" / "METHODOLOGY.md"
    printed = path.read_text(encoding="utf-8")
    lines = printed.splitlines()

    years = (2026, 2030, 2035)
    growth = [growth_by_kind(year) for year in years]
    for name, kind in {
        "Wages": "wages",
        "Business income, rents, estates and trusts": "self_employment",
        "Interest and other dividends": "interest_income",
        "Qualified dividends": "dividend_income",
        "Capital gains": "capital_gains",
        "Pensions and withdrawals": "retirement_income",
        "Social Security benefits": "social_security",
    }.items():
        cells = " | ".join(f"${100 * of[kind]:.0f}" for of in growth)
        assert f"| {name} | {cells} |" in lines
    everything = (income_per_return_growth(EDITION, 2023, year) for year in years)
    cells = " | ".join(f"${100 * grown:.0f}" for grown in everything)
    assert f"| All income on the return | {cells} |" in lines

    factors = [
        100 * (of["wages"] / _of_each_kind(EDITION, year)["wages"] - 1)
        for of, year in zip(growth, years, strict=True)
    ]
    first, second, third = (f"{factor:.1f}%" for factor in factors)
    sentence = f"but the benefits: {first} in 2026, {second} in 2030 and {third} in 2035."
    assert sentence in " ".join(printed.split())

    for year in (2023, *years):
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
