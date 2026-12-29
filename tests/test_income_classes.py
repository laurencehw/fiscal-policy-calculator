"""The IRS's classes of income in a later year (``planning/lanes/REVIEW_surtax_incomes_by_kind.md``)."""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path

import pytest

from fiscal_model import income_classes
from fiscal_model.baseline import BaselineVintage, CBOBaseline
from fiscal_model.cbo_income_detail import series
from fiscal_model.data.irs_soi import FILING_STATUSES, IRSSOIData
from fiscal_model.edition import EDITIONS, Edition
from fiscal_model.income_classes import KINDS, Growth, classes_in, growth_to, income_by_kind
from fiscal_model.validation import public_limitations

SOI = IRSSOIData()
TABLES = 2023
FEBRUARY_2026, JUNE_2024 = "cbo_feb_2026", "cbo_feb_2024"
METHODS = Path(__file__).parents[1] / "docs" / "METHODOLOGY.md"


def _growth(year: int, edition: str = FEBRUARY_2026) -> Growth:
    growth = growth_to(CBOBaseline(vintage=BaselineVintage(edition)).generate(), TABLES, year)
    assert growth is not None
    return growth


def _totals(year: int) -> tuple[float, float, float, list[float]]:
    """The IRS's returns, income, taxable income and income of each kind."""
    classes = SOI.get_bracket_distribution(year)
    return (
        sum(one.num_returns for one in classes),
        sum(one.total_agi for one in classes),
        sum(one.taxable_income for one in classes),
        [sum(mix[kind] for mix in income_by_kind(year)) for kind in range(len(KINDS))],
    )


def _above(by_status, line: float) -> float:
    """The adjusted gross income above ``line``, in billions of dollars."""
    total = 0.0
    for status in FILING_STATUSES:
        for cell in by_status[status]:
            people, dollars = SOI._shares_above_threshold(cell, line)
            total += cell.total_agi * dollars - line * cell.num_returns * people / 1e9
    return total


class TestTheTable:
    def test_every_year_that_can_be_chosen_has_its_kinds(self):
        """The older app offers each year with a Table 1.1, and a surtax then reads this one."""
        for year in SOI.get_data_years_available():
            assert len(income_by_kind(year)) == len(SOI.get_bracket_distribution(year))
        with pytest.raises(ValueError, match="build_income_by_kind"):
            income_by_kind(2019)

    def test_it_is_what_the_source_gives(self):
        """Reads the pinned copy of the IRS's tables where the machine has it."""
        source = os.environ.get("PAY_BY_INCOME_SOURCE")
        if not source:
            pytest.skip("PAY_BY_INCOME_SOURCE is not set")
        from scripts.build_income_by_kind import OUT_PATH, build, read_source, render

        assert OUT_PATH.read_text(encoding="utf-8") == render(build(read_source(Path(source))))

    @pytest.mark.parametrize("year", [2021, 2022, 2023])
    def test_the_kinds_add_up_to_the_income_of_a_class(self, year):
        for one, mix in zip(SOI.get_bracket_distribution(year), income_by_kind(year), strict=True):
            if one.agi_floor >= 100_000:
                assert sum(mix) == pytest.approx(one.total_agi, rel=0.06)

    def test_cbo_counts_the_same_kinds(self):
        """2022 was counted when CBO made the projection of February 2026."""
        counted = dict(zip(KINDS, _totals(2022)[3], strict=True))
        for kind in ("wages", "interest", "qualified_dividends", "pensions", "social_security"):
            assert series(FEBRUARY_2026, KINDS[kind])[2022] == pytest.approx(counted[kind], rel=0.005)
        # CBO's gains also have sales of business property, and its business income has farms.
        for kind in ("capital_gains", "business"):
            assert series(FEBRUARY_2026, KINDS[kind])[2022] == pytest.approx(counted[kind], rel=0.03)

    def test_the_highest_incomes_have_most_gains(self):
        gains = list(KINDS).index("capital_gains")
        shares = [mix[gains] / sum(mix) for mix in income_by_kind(TABLES)[-6:]]
        assert shares == sorted(shares)


class TestTheClasses:
    def test_without_growth_they_are_the_irs_tables(self):
        same = classes_in(TABLES, Growth())
        for status, cells in SOI.get_bracket_distribution_by_status(TABLES).items():
            for before, after in zip(cells, same.by_status[status], strict=True):
                assert after.agi_floor == pytest.approx(before.agi_floor)
                assert after.num_returns == pytest.approx(before.num_returns)
                assert after.total_agi == pytest.approx(before.total_agi)
                assert after.taxable_income == pytest.approx(before.taxable_income)

    @pytest.mark.parametrize("year", [2026, 2030, 2035])
    def test_all_income_grows_as_cbo_projects_it(self, year):
        growth = _growth(year)
        cells = [cell for of_status in classes_in(TABLES, growth).by_status.values() for cell in of_status]
        returns, income, taxable, _ = _totals(TABLES)
        path = {line: series(FEBRUARY_2026, line) for line in ("rev_iit_returns_total", "rev_iit_agi")}
        assert sum(cell.num_returns for cell in cells) == pytest.approx(
            returns * path["rev_iit_returns_total"][year] / path["rev_iit_returns_total"][TABLES]
        )
        assert sum(cell.total_agi for cell in cells) == pytest.approx(
            income * path["rev_iit_agi"][year] / path["rev_iit_agi"][TABLES]
        )
        assert sum(cell.taxable_income for cell in cells) == pytest.approx(taxable * growth.taxable_income)

    def test_one_factor_brings_the_classes_to_the_total(self):
        """The mixes alone come within half a percent of all income in every year."""
        # Everybody with $200,000 to $500,000, a class with every kind of income.
        place = [cell.agi_floor for cell in SOI.get_bracket_distribution(TABLES)].index(200_000)
        mix = income_classes.income_by_kind(TABLES)[place]

        def income(growth: Growth) -> float:
            return sum(of[place].total_agi for of in classes_in(TABLES, growth).by_status.values())

        for year in range(2026, 2036):
            growth = _growth(year)
            own = sum(a * g for a, g in zip(mix, growth.kinds, strict=True)) / sum(mix)
            factor = income(growth) / income(Growth()) / own
            assert factor == pytest.approx(1.0, abs=0.005)

    def test_the_highest_incomes_grow_most_to_2026(self):
        growth = _growth(2026)
        limits = [
            after.agi_floor / before.agi_floor / growth.income_per_return
            for before, after in zip(
                SOI.get_bracket_distribution(TABLES)[1:],
                classes_in(TABLES, growth).by_status["single"][1:],
                strict=True,
            )
        ]
        assert limits[-1] == max(limits) == pytest.approx(1.14, abs=0.03)

    def test_at_one_rate_every_class_keeps_its_place(self):
        """What the scores did until December 2026, and what a baseline without CBO's lines gets."""
        raised = classes_in(TABLES, income_classes.at_one_rate(1.3))
        for status, cells in SOI.get_bracket_distribution_by_status(TABLES).items():
            for before, after in zip(cells, raised.by_status[status], strict=True):
                assert after.agi_floor == pytest.approx(1.3 * before.agi_floor)
                assert after.total_agi == pytest.approx(1.3 * before.total_agi)
                assert after.taxable_income == pytest.approx(1.3 * before.taxable_income)
        assert raised.all_gains == pytest.approx(1.3 * classes_in(TABLES, Growth()).all_gains)


def _misses_on_years_that_are_over() -> list[tuple[float, float]]:
    """How far each way of growth is from the income above three lines that the IRS counted.

    The tables for one year are carried to a later one with the IRS's own national totals. The
    first number of a pair is for one rate of growth, the second for growth kind by kind.
    """
    misses = []
    for start, end in ((2021, 2022), (2022, 2023), (2021, 2023)):
        before, after = _totals(start), _totals(end)
        returns, income, taxable = (after[part] / before[part] for part in range(3))
        kinds = tuple(now / then for then, now in zip(before[3], after[3], strict=True))
        by_kind = classes_in(start, Growth(returns, income, taxable, kinds)).by_status
        one_rate = classes_in(start, Growth(returns, income, taxable, (income,) * len(KINDS))).by_status
        counted = classes_in(end, Growth()).by_status
        for line in (1e6, 2e6, 1e7):
            truth = _above(counted, line)
            misses.append((_above(one_rate, line) / truth - 1, _above(by_kind, line) / truth - 1))
    return misses


def test_on_years_that_are_over_the_mix_beats_one_rate():
    """The plan's own test, section 5. It uses no projection and no published score."""
    misses = _misses_on_years_that_are_over()
    assert all(0 < mix < one for one, mix in misses)
    one, mix = (100 * sum(part) / len(misses) for part in zip(*misses, strict=True))

    def rise_of_wages(floor: float) -> float:
        before, after = (
            sum(
                kinds[list(KINDS).index("wages")]
                for cell, kinds in zip(
                    SOI.get_bracket_distribution(year), income_by_kind(year), strict=True
                )
                if cell.agi_floor >= floor
            )
            for year in (2021, 2022)
        )
        return 100 * (after / before - 1)

    text = " ".join(METHODS.read_text(encoding="utf-8").split())
    assert (
        f"by {mix:.1f}% on average, and one rate of growth for all income misses it by {one:.1f}%. "
        "All its misses are too high, mostly because of pay. Returns with $1 million or more had "
        f"{-rise_of_wages(1e6):.0f}% less in wages in 2022 than in 2021 while all wages rose by "
        f"{rise_of_wages(0):.0f}%, and the method lets a kind of income grow alike in every class."
    ) in text


def _share_of_the_top_1_pct(by_status) -> float:
    """Of all adjusted gross income, in percent."""
    cells = [cell for of_status in by_status.values() for cell in of_status]
    returns, income = sum(cell.num_returns for cell in cells), sum(cell.total_agi for cell in cells)
    low, high = 1e4, 5e7
    for _ in range(60):
        line = (low * high) ** 0.5
        above = sum(cell.num_returns * SOI._shares_above_threshold(cell, line)[0] for cell in cells)
        low, high = (line, high) if above > returns / 100 else (low, line)
    return 100 * sum(cell.total_agi * SOI._shares_above_threshold(cell, low)[1] for cell in cells) / income


def test_cbo_expects_a_larger_rise_of_the_top_incomes():
    """The surtax pages give both rises and say what follows from them."""
    cbo = series(FEBRUARY_2026, "rev_iit_agi_share_top1_pct")
    now = _share_of_the_top_1_pct(classes_in(TABLES, Growth()).by_status)
    rises = {
        year: (
            _share_of_the_top_1_pct(classes_in(TABLES, _growth(year)).by_status) - now,
            cbo[year] - cbo[TABLES],
        )
        for year in range(2026, 2036)
    }
    assert all(0 < here < there for here, there in rises.values())
    here, there = rises[2030]
    page = public_limitations._SURTAX_INCOMES
    assert f"By 2030 this adds {here:.1f} points to the share of all income" in page
    assert f"CBO expects {there:.1f}, so my estimate is probably somewhat low." in page
    soon, by_cbo = rises[2026]
    assert (
        f"It rises by {by_cbo:.1f} points from 2023 to 2026 and by {there:.1f} points to 2030. By this "
        f"method it rises by {soon:.1f} and {here:.1f} points,"
    ) in " ".join(METHODS.read_text(encoding="utf-8").split())


def test_the_methods_document_has_the_growth_of_each_kind():
    names = {
        "wages": "Wages",
        "business": "Business income",
        "interest": "Interest",
        "qualified_dividends": "Qualified dividends",
        "capital_gains": "Capital gains",
        "pensions": "Pensions",
        "social_security": "Social Security",
    }
    text = METHODS.read_text(encoding="utf-8")
    classes, mixes = SOI.get_bracket_distribution(TABLES), income_by_kind(TABLES)
    highest = [index for index, one in enumerate(classes) if one.agi_floor >= 1_000_000]
    everybodys = sum(one.total_agi for one in classes)
    theirs = sum(classes[index].total_agi for index in highest)
    growth = {year: _growth(year) for year in (2026, 2030, 2035)}
    for kind, name in enumerate(names[key] for key in KINDS):
        cells = [
            sum(mix[kind] for mix in mixes) / everybodys,
            sum(mixes[index][kind] for index in highest) / theirs,
            *(one.kinds[kind] / one.returns - 1 for one in growth.values()),
        ]
        assert f"| {name} | " + " | ".join(f"{100 * cell:.0f}%" for cell in cells) + " |" in text
    everything = " | ".join(f"{100 * (one.income_per_return - 1):.0f}%" for one in growth.values())
    assert f"| All income | 100% | 100% | {everything} |" in text

    at_the_top = []
    for one in growth.values():
        after = classes_in(TABLES, one).by_status.values()
        income = sum(of_status[index].total_agi for of_status in after for index in highest)
        at_the_top.append(f"{100 * (income / theirs / one.returns - 1):.0f}%")
    assert (
        "The income of the returns that had $1 million or more in 2023 grows by {} to 2026, by {} to "
        "2030 and by {} to 2035."
    ).format(*at_the_top) in " ".join(text.split())


class TestWhereGrowthIsCountedFrom:
    def test_the_projection_the_site_runs_on_knew_2023(self):
        growth = _growth(2030)
        income = series(FEBRUARY_2026, "rev_iit_agi")
        assert growth.income == pytest.approx(income[2030] / income[TABLES])

    def test_an_earlier_projection_starts_from_what_people_had(self):
        growth = _growth(2030, JUNE_2024)
        for value, line in zip(
            (growth.income, *growth.kinds), ("rev_iit_agi", *KINDS.values()), strict=True
        ):
            assert value == pytest.approx(series(JUNE_2024, line)[2030] / series(FEBRUARY_2026, line)[TABLES])
        returns = series(JUNE_2024, "rev_iit_returns_total")
        assert growth.returns == pytest.approx(returns[2030] / returns[TABLES])

    def test_a_newer_projection_changes_no_older_score(self, monkeypatch):
        before = _growth(2030, JUNE_2024)
        monkeypatch.setitem(EDITIONS, "cbo_feb_2027", Edition(date(2027, 2, 10), 2027, "made up"))
        assert _growth(2030, JUNE_2024) == before

    def test_a_baseline_without_cbos_lines_has_none(self):
        assert growth_to(object(), TABLES, 2030) is None
