"""
The household file's families of 2023 in a later year.

The method is section 2 of ``planning/lanes/REVIEW_families_of_each_year.md``: first how many
families there are, then what they earn, and last what they deduct. How a single family's incomes
grow is worked out by hand in ``tests/test_incomes_by_kind.py``.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fiscal_model import cbo_population, income_classes
from fiscal_model.cbo_income_detail import series
from fiscal_model.credits_current_law import CHILD_BANDS
from fiscal_model.edition import on_edition
from fiscal_model.microsim import families_by_year
from fiscal_model.microsim.families_by_year import (
    DEDUCTIONS,
    DEPENDENT,
    OLDER,
    WITH_CHILDREN,
    YOUNGER,
    growth_of_families,
    households_in,
    raised_to,
)
from fiscal_model.microsim.income_mix import COLUMNS
from fiscal_model.microsim.population import load_default_population
from fiscal_model.microsim.year_law import calculator_in

pytestmark = pytest.mark.usefixtures("february_2026")

METHODS = Path(__file__).resolve().parent.parent / "docs" / "METHODOLOGY.md"

EDITION = "cbo_feb_2026"
EDITIONS = ("cbo_jan_2025", EDITION)
YEARS = (2025, 2026, 2030, 2035)


def _in(edition: str, year: int) -> pd.DataFrame:
    with on_edition(edition):
        return households_in(year)


def _kinds(families: pd.DataFrame) -> np.ndarray:
    return families_by_year._kind_of_family(families)


def _adults(families: pd.DataFrame, weight: np.ndarray) -> tuple[float, float]:
    """The filers and spouses under 65 and of 65 and over. A dependent is neither."""
    own = families["claimed"].to_numpy() != 1
    couple = families["married"].to_numpy() == 1
    younger = older = 0.0
    for age, there in (("age_head", own), ("age_spouse", own & couple)):
        over = families[age].to_numpy(dtype=float) >= 65
        younger += float(weight[there & ~over].sum())
        older += float(weight[there & over].sum())
    return younger, older


class TestHowManyFamiliesThereAre:
    @pytest.mark.parametrize("year", YEARS)
    def test_every_age_has_the_children_that_cbo_projects(self, year):
        families = households_in(year)
        found = families["weight"].to_numpy() @ families[CHILD_BANDS].to_numpy(dtype=float)
        projected = cbo_population.children(year)
        assert found == pytest.approx(
            [projected.under_6, projected.age_6_to_16, projected.age_17], rel=1e-9
        )

    @pytest.mark.parametrize("year", YEARS)
    def test_filers_and_spouses_grow_in_number_as_cbos_adults_of_their_age(self, year):
        file, families = load_default_population(), households_in(year)
        before = _adults(file, file["weight"].to_numpy())
        after = _adults(families, families["weight"].to_numpy())
        now, then = cbo_population.adults(year), cbo_population.adults(2023)
        assert after[0] / before[0] == pytest.approx(now.age_18_to_64 / then.age_18_to_64)
        assert after[1] / before[1] == pytest.approx(now.age_65_and_over / then.age_65_and_over)

    def test_older_people_are_many_more_by_2035_and_children_fewer(self):
        """The reason for all this: every weight used to grow alike, by 8% to 2035."""
        now, then = cbo_population.adults(2035), cbo_population.adults(2023)
        assert now.age_65_and_over / then.age_65_and_over == pytest.approx(1.27, abs=0.005)
        assert now.age_18_to_64 / then.age_18_to_64 == pytest.approx(1.03, abs=0.005)
        children = [
            sum((c.under_6, c.age_6_to_16, c.age_17)) / 1e6
            for c in map(cbo_population.children, (2023, 2035))
        ]
        assert children == pytest.approx([73.1, 65.7], abs=0.05)

    @pytest.mark.parametrize("edition", EDITIONS)
    @pytest.mark.parametrize("year", YEARS)
    def test_the_file_has_cbos_returns_and_keeps_its_distance_to_the_irs(self, edition, year):
        file, families = load_default_population(), _in(edition, year)
        growth = income_classes.growth_on(edition, 2023, year)
        found = families["filing_weight"].sum() / file["filing_weight"].sum()
        assert found == pytest.approx(growth.returns, rel=1e-9)

    def test_the_returns_of_2026_by_hand(self):
        """CBO has 169.5 million for that year. Both its 2022 and the IRS's have 161.3 million."""
        projected = series(EDITION, "rev_iit_returns_total")
        counted = {2022: 161.336662, 2023: 160.602108}
        growth = projected[2026] * counted[2022] / projected[2022] / counted[2023]
        file, families = load_default_population(), households_in(2026)
        found = families["filing_weight"].sum() / file["filing_weight"].sum()
        assert found == pytest.approx(growth, rel=1e-6)

    def test_who_begins_to_file(self):
        """Only people without children who are nobody's dependent, and all at one rate."""
        file, families = load_default_population(), households_in(2035)
        kind = _kinds(file)
        parts = [frame["filing_weight"] / frame["weight"] for frame in (file, families)]
        same = np.isin(kind, [WITH_CHILDREN, DEPENDENT])
        np.testing.assert_allclose(parts[1][same], parts[0][same], rtol=1e-12)
        growth = growth_of_families(EDITION, 2035).numbers
        for group in (YOUNGER, OLDER):
            filed = (kind == group) & (file["filing_weight"] > 0)
            more = families["filing_weight"][filed] / file["filing_weight"][filed]
            assert more.max() / more.min() == pytest.approx(1.0)
            assert more.max() == pytest.approx(growth.people[group] * growth.filing[group])
        assert growth.filing[YOUNGER] == growth.filing[OLDER] > 1.0
        assert growth.not_filing[YOUNGER] < 1.0 > growth.not_filing[OLDER]

    def test_more_returns_make_no_more_people(self):
        """The families that file nothing make room for them. There are more couples among
        those that file, so the number of families falls a little."""
        file, families = load_default_population(), households_in(2035)
        kind, people = _kinds(file), growth_of_families(EDITION, 2035).numbers.people
        for group in (YOUNGER, OLDER):
            found = families["weight"][kind == group].sum() / file["weight"][kind == group].sum()
            assert 0.98 * people[group] < found < people[group]
        dependent = families["weight"][kind == DEPENDENT] / file["weight"][kind == DEPENDENT]
        assert dependent.to_numpy() == pytest.approx(people[DEPENDENT])

    def test_a_household_has_one_weight(self):
        families = households_in(2030)
        by_household = families.groupby("household_id")
        assert (by_household["household_weight"].nunique() == 1).all()
        file = load_default_population()
        whole = file.groupby("household_id")["weight"].sum()
        now = by_household["weight"].sum()
        more = by_household["household_weight"].first() / (
            file.groupby("household_id")["household_weight"].first()
        )
        np.testing.assert_allclose(more, now / whole)

    def test_the_file_cannot_have_more_returns_than_families(self):
        with pytest.raises(ValueError, match="too few families for CBO's number of returns in 2030"):
            families_by_year._numbers(load_default_population(), 2030, 1.5)


class TestWhatTheyEarn:
    @pytest.mark.parametrize("edition", EDITIONS)
    @pytest.mark.parametrize("year", YEARS)
    def test_every_kind_has_cbos_amount_of_the_year(self, edition, year):
        """Over the IRS's of 2023, as on the returns behind the scores."""
        file, families = load_default_population(), _in(edition, year)
        growth = income_classes.growth_on(edition, 2023, year)
        expected = dict(zip(income_classes.KINDS, growth.kinds, strict=True))
        for kind, columns in COLUMNS.items():
            then, now = (
                float(frame["filing_weight"] @ frame[list(columns)].sum(axis=1))
                for frame in (file, families)
            )
            assert now / then == pytest.approx(expected[kind], rel=1e-8), kind

    def test_wages_and_interest_of_2026_by_hand(self):
        """Interest falls by a third. CBO expected less for 2023 than the IRS then counted."""
        file, families = load_default_population(), households_in(2026)
        for column, line, counted in (
            ("wages", "rev_iit_wages", {2022: 9_769.199, 2023: 10_235.035}),
            ("interest_income", "rev_iit_interest_dividends", {2022: 232.687, 2023: 481.967}),
        ):
            projected = series(EDITION, line)
            growth = projected[2026] * counted[2022] / projected[2022] / counted[2023]
            then, now = (float(f["filing_weight"] @ f[column]) for f in (file, families))
            assert now / then == pytest.approx(growth, rel=2e-3), column

    @pytest.mark.parametrize("edition", EDITIONS)
    @pytest.mark.parametrize("year", YEARS)
    def test_the_highest_incomes_have_cbos_share(self, edition, year):
        """Over the IRS's of 2023, times the share that the file has in 2023.

        The factors go by a return's place in 2023. Sorted by the incomes of the year, as here,
        no group is off by a tenth of a point.
        """

        def shares(families: pd.DataFrame) -> np.ndarray:
            order = np.argsort(-families["agi"].to_numpy(), kind="stable")
            returns = families["filing_weight"].to_numpy()[order]
            income = np.cumsum(returns * families["agi"].to_numpy()[order])
            place = np.cumsum(returns) / returns.sum()
            tops = np.array(income_classes.TOP_GROUPS) / 100
            return np.diff([0.0, *np.interp(tops, place, income), income[-1]]) / income[-1]

        file, families = load_default_population(), _in(edition, year)
        growth = income_classes.growth_on(edition, 2023, year)
        counted = np.array(income_classes.groups_in_the_tables(2023))
        expected = np.array(growth.groups) * shares(file) / counted
        assert shares(families) == pytest.approx(expected / expected.sum(), abs=1e-3)

    def test_the_file_is_near_the_irs_in_2023(self):
        """What it lacks there it lacks in every later year."""
        file = load_default_population()
        assert file["filing_weight"].sum() / 160.602108e6 == pytest.approx(0.986, abs=0.0005)
        order = np.argsort(-file["agi"].to_numpy(), kind="stable")
        returns = file["filing_weight"].to_numpy()[order]
        income = returns * file["agi"].to_numpy()[order]
        top = np.interp(0.01, np.cumsum(returns) / returns.sum(), np.cumsum(income)) / income.sum()
        assert top == pytest.approx(0.205, abs=0.0005)
        assert income_classes.groups_in_the_tables(2023)[0] == pytest.approx(0.208, abs=0.0005)

    @pytest.mark.parametrize("year", YEARS)
    def test_incomes_keep_their_order_and_leave_no_gap(self, year):
        """One factor for all of the top 1% would. Nobody would be just above its line."""
        incomes = growth_of_families(EDITION, year).incomes
        levels = np.geomspace(5_000, 5_000_000, 20_001)
        factor = incomes.by_rank(levels)
        assert (np.diff(levels * factor) > 0).all()
        # The largest step is at a round income that many families gave to the survey. The
        # groups' own factors are a tenth apart.
        assert np.abs(np.diff(np.log(factor))).max() < 3e-3
        assert incomes.groups[0] / incomes.groups[1] > 1.09
        assert factor[-1] == pytest.approx(incomes.groups[0], rel=1e-9)

    def test_the_factors_average_one(self):
        """So a kind's factor is what its amount grows by, but for where the kind is earned."""
        file, families = load_default_population(), households_in(2026)
        incomes = growth_of_families(EDITION, 2026).incomes
        returns = families["filing_weight"].to_numpy()
        without_ranks = sum(
            growth * file[list(COLUMNS[kind])].sum(axis=1).to_numpy()
            for kind, growth in incomes.kinds.items()
        )
        by_rank = incomes.by_rank(file["agi"].to_numpy(dtype=float))
        assert returns @ (without_ranks * by_rank) / (returns @ without_ranks) == pytest.approx(1.0)

    @pytest.mark.parametrize("year", YEARS)
    def test_social_security_costs_what_cbo_expects(self, year):
        """With more older people each of them gets less of the growth."""
        file, families = load_default_population(), households_in(year)
        paid = [float(f["weight"] @ f["social_security"]) for f in (file, families)]
        cost = families_by_year.benefits_over_2023(EDITION, year)
        assert paid[1] / paid[0] == pytest.approx(cost, rel=1e-9)
        has = file["social_security"] > 0
        each = families["social_security"][has] / file["social_security"][has]
        assert each.max() / each.min() == pytest.approx(1.0)
        assert 1.0 < each.max() < cost

    def test_shares_that_no_factors_give(self, monkeypatch):
        """A top 1% with nearly everything can't be had from this file."""
        growth = income_classes.growth_on(EDITION, 2023, 2026)
        impossible = growth._replace(groups=(0.9999, *(0.0001 / 5 for _ in range(5))))
        monkeypatch.setattr(income_classes, "growth_on", lambda *_: impossible)
        file = load_default_population()
        weights = {"weight": file["weight"].to_numpy(), "filing_weight": file["filing_weight"].to_numpy()}
        with (
            np.errstate(all="ignore"),
            pytest.raises((ValueError, np.linalg.LinAlgError)),
        ):
            families_by_year._incomes(file, weights, EDITION, 2026)


class TestWhatTheyDeduct:
    def test_deductions_follow_the_income_of_the_class(self):
        """As on the returns behind the scores. The classes are the IRS's nineteen of 2023."""
        then, now = households_in(2023), households_in(2030)
        growth = income_classes.growth_by_class(
            2023, income_classes.growth_on(EDITION, 2023, 2030)
        )
        income = then["agi"].to_numpy()
        for low, high, place in ((40_000, 50_000, 8), (1_000_000, 1_500_000, 14)):
            here = (income >= low) & (income < high)
            for name in DEDUCTIONS:
                has = here & (then[name].to_numpy() > 0)
                more = (now[name][has] / then[name][has]).to_numpy()
                assert more.min() == pytest.approx(more.max()), name
                assert more.max() == pytest.approx(growth.income[place], rel=1e-9), name
        assert growth.income[14] > growth.income[8]

    def test_the_deduction_for_business_income_follows_that_income(self):
        """After 2028 the column has nothing else in it."""
        then, now = households_in(2023), households_in(2030)
        growth = income_classes.growth_by_class(
            2023, income_classes.growth_on(EDITION, 2023, 2030)
        )
        income = then["agi"].to_numpy()
        here = (income >= 1_000_000) & (income < 1_500_000) & (then["deductions_beside"] > 0)
        more = now["deductions_beside"][here] / then["deductions_beside"][here]
        assert more.min() == pytest.approx(more.max()) == pytest.approx(growth.business[14])


class TestAnotherFile:
    """The payroll tables weight the families to the IRS's pay by class of income."""

    def test_it_takes_the_factors_of_the_default_one(self):
        from fiscal_model.pay_by_income import _families_with_pay

        families = _families_with_pay()
        raised = raised_to(families, 2030)
        numbers = growth_of_families(EDITION, 2030).numbers.weights(families)
        for name in ("weight", "filing_weight"):
            np.testing.assert_allclose(raised[name], numbers[name])
        incomes = growth_of_families(EDITION, 2030).incomes
        np.testing.assert_allclose(raised["agi"], incomes.grown(families)["agi"])

    def test_what_a_family_deducts_does_not_depend_on_the_file_it_is_in(self):
        """Neither on the weights of the others nor on who else is there."""
        from fiscal_model.pay_by_income import _families_with_pay

        whole = households_in(2026)["deductions_beside"]
        file = load_default_population()
        # At its end the payroll file has the families of $1 million and more that have no pay.
        payroll = raised_to(_families_with_pay(), 2026)["deductions_beside"].to_numpy()
        np.testing.assert_allclose(payroll[: len(file)], whole)
        few = file.iloc[::4001]
        alone = raised_to(few, 2026)["deductions_beside"]
        assert len(few) == 21 and (alone > 0).any()
        np.testing.assert_allclose(alone, whole.loc[few.index])

    @pytest.mark.parametrize("which", ["_families_with_pay", "_families_with_profits"])
    def test_none_of_them_has_more_returns_than_families(self, which):
        from fiscal_model import pay_by_income

        families = getattr(pay_by_income, which)()
        file = load_default_population()
        assert families["weight"].sum() == pytest.approx(file["weight"].sum())
        assert (families["filing_weight"] <= families["weight"] * (1 + 1e-12)).all()
        raised = raised_to(families, 2026)
        assert (raised["filing_weight"] <= raised["weight"] * (1 + 1e-12)).all()


def test_a_year_before_the_file_is_worked_out_on_the_files_year():
    pd.testing.assert_frame_equal(households_in(2021), households_in(2023))


class TestCbosPeople:
    def test_the_table_is_what_cbos_file_gives(self):
        """Two years of a file with the source's columns, added up by age."""
        path = Path(__file__).resolve().parent.parent / "scripts" / "fetch_cbo_population.py"
        spec = importlib.util.spec_from_file_location("fetch_cbo_population", path)
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
        rows = [
            f"{year},{age},{sex},{people}"
            for year, people in ((2026, 10), (2027, 20))
            for age in ("0", "5", "6", "16", "17", "18", "64", "65", "99", "100+")
            for sex in ("female", "male")
        ]
        text = "\n".join(["year,age,sex,number_of_people", *rows])
        tables = {name: script.table(text, name).splitlines() for name in script.TABLES}
        assert tables["children.csv"][-3:] == [
            "year,under_1,under_6,age_6_to_16,age_17",
            "2026,20,40,40,20",
            "2027,40,80,80,40",
        ]
        assert tables["adults.csv"][-3:] == [
            "year,age_18_to_64,age_65_and_over",
            "2026,40,60",
            "2027,80,120",
        ]

    def test_the_adults_on_file(self):
        assert cbo_population.adults(2026) == cbo_population.Adults(204_980_021, 63_287_113)
        with pytest.raises(ValueError, match="does not cover 2150"):
            cbo_population.adults(2150)


def test_the_methods_document_has_the_tables_of_the_families_and_law_of_a_year():
    """Every table of numbers in "The Families and the Law of a Year" matches the code."""
    doc = METHODS.read_text(encoding="utf-8")
    section = doc.split("### The Families and the Law of a Year\n", 1)[1].split("\n### ", 1)[0]
    tables = [
        [line for line in block.splitlines() if line.startswith("|")]
        for block in section.split("\n\n")
        if block.startswith("|")
    ]
    assert len(tables) == 5

    years = (2023, 2026, 2030, 2035)
    families = {year: households_in(year) for year in years}
    calculators = {year: calculator_in(year) for year in years}
    taxes = {year: calculators[year].calculate(families[year]) for year in years}

    # 1. People and returns (millions).
    children = [cbo_population.children(y) for y in years]
    adults = [cbo_population.adults(y) for y in years]
    expected_people = [
        "| Millions | 2023 | 2026 | 2030 | 2035 |",
        "|---|--:|--:|--:|--:|",
        "| Children under 18 | "
        + " | ".join(f"{(c.under_6 + c.age_6_to_16 + c.age_17) / 1e6:.1f}" for c in children)
        + " |",
        "| People of 18 to 64 | "
        + " | ".join(f"{a.age_18_to_64 / 1e6:.1f}" for a in adults)
        + " |",
        "| People of 65 and over | "
        + " | ".join(f"{a.age_65_and_over / 1e6:.1f}" for a in adults)
        + " |",
        "| Tax returns in the file | "
        + " | ".join(f"{float(families[y]['filing_weight'].sum()) / 1e6:.1f}" for y in years)
        + " |",
    ]
    assert tables[0] == expected_people

    # 2. Group factors for 2026, 2030, 2035.
    group_years = (2026, 2030, 2035)
    groups = {y: growth_of_families(EDITION, y).incomes.groups for y in group_years}
    labels = (
        "Top 1%",
        "The next 4%",
        "The next 5%",
        "The next 15%",
        "The next 25%",
        "The other half",
    )
    expected_groups = [
        "| Returns by income | 2026 | 2030 | 2035 |",
        "|---|--:|--:|--:|",
        *(
            f"| {label} | " + " | ".join(f"{groups[y][i]:.2f}" for y in group_years) + " |"
            for i, label in enumerate(labels)
        ),
    ]
    assert tables[1] == expected_groups

    # 3. Law parameters for 2023, 2026, 2030.
    law_years = (2023, 2026, 2030)
    law_calcs = [calculators[y] for y in law_years]

    def _cap_cell(calc) -> str:
        cap = calc.salt_cap
        suffix = ", less at high incomes" if cap.threshold_amount is not None else ""
        return f"${cap.limitation_amount:,.0f}{suffix}"

    expected_law = [
        "| | 2023 | 2026 | 2030 |",
        "|---|--:|--:|--:|",
        "| Standard deduction, single and joint | "
        + " | ".join(f"${c.std_deduction_single:,.0f} and ${c.std_deduction_married:,.0f}" for c in law_calcs)
        + " |",
        "| Cap on state and local taxes | " + " | ".join(_cap_cell(c) for c in law_calcs) + " |",
        "| Child credit | " + " | ".join(f"${c.ctc_amount:,.0f}" for c in law_calcs) + " |",
        "| Exemption from the minimum tax, single and joint | "
        + " | ".join(f"${c.amt_exemption_single:,.0f} and ${c.amt_exemption_married:,.0f}" for c in law_calcs)
        + " |",
        "| It shrinks above | "
        + " | ".join(
            f"${c.amt_phaseout_threshold_single:,.0f} and ${c.amt_phaseout_threshold_married:,.0f}"
            for c in law_calcs
        )
        + " |",
        "| By | " + " | ".join(f"{100 * c.amt_phaseout_rate:.0f} cents a dollar" for c in law_calcs) + " |",
    ]
    assert tables[2] == expected_law

    # 4. Tax before credits and itemizers beside CBO.
    cbo_tax = series(EDITION, "rev_iit_tax_before_credits")
    cbo_itemizers = series(EDITION, "rev_iit_returns_itemized")
    expected_beside = [
        "| Year | Tax before credits | CBO | Returns that itemize | CBO |",
        "|---|--:|--:|--:|--:|",
    ]
    for year in years:
        tax = taxes[year]
        before = np.maximum(tax["income_tax_before_credits"], tax["amt_tax"])
        tbc = float((before * tax["filing_weight"]).sum()) / 1e9
        itemize = tax["itemized_after_salt_cap"] > tax["std_deduction"]
        item_returns = float(tax["filing_weight"][itemize].sum()) / 1e6
        expected_beside.append(
            f"| {year} | ${tbc:,.0f}B | ${cbo_tax[year]:,.0f}B "
            f"| {item_returns:.1f} million | {cbo_itemizers[year]:.1f} million |"
        )
    assert tables[3] == expected_beside

    # 5. Taxable income beside CBO.
    cbo_gains = series(EDITION, "rev_iit_taxable_capgains_divs")
    cbo_ordinary = series(EDITION, "rev_iit_taxable_ordinary")
    expected_taxable = [
        "| Year | Gains and dividends in taxable income | CBO | Other taxable income | CBO |",
        "|---|--:|--:|--:|--:|",
    ]
    for year in years:
        tax = taxes[year]
        people = tax["filing_weight"] / 1e9
        taxable = np.maximum(tax["taxable_income"], 0.0)
        gains = np.minimum(calculators[year].preferential_income(tax), taxable)
        amounts = (
            float((gains * people).sum()),
            cbo_gains[year],
            float(((taxable - gains) * people).sum()),
            cbo_ordinary[year],
        )
        expected_taxable.append(f"| {year} | " + " | ".join(f"${amount:,.0f}B" for amount in amounts) + " |")
    assert tables[4] == expected_taxable
