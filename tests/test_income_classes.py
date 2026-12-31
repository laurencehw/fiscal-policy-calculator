"""The IRS's classes of income in a later year (``planning/lanes/REVIEW_incomes_of_each_year.md``).

What these tests hold: a year has CBO's own number of returns, income, kinds of income and shares
of the highest incomes, once the two sources' definitions are lined up; everybody who asks about a
class gets the same income; and closed years come out near what the IRS counted.
"""

from __future__ import annotations

import os
from datetime import date
from itertools import pairwise
from pathlib import Path

import numpy as np
import pytest

from fiscal_model import income_classes, rate_base
from fiscal_model.baseline import BaselineVintage, CBOBaseline
from fiscal_model.cbo_income_detail import series
from fiscal_model.data.irs_soi import FILING_STATUSES, IRSSOIData
from fiscal_model.edition import EDITIONS, Edition
from fiscal_model.income_classes import (
    AT_PREFERENTIAL_RATES,
    KINDS,
    TOP_GROUPS,
    Growth,
    classes_in,
    gains_in,
    groups_in,
    growth_by_class,
    growth_on,
    growth_to,
    income_by_kind,
)
from fiscal_model.salt_itemizers import class_floors, income_over_2023, returns_of

SOI = IRSSOIData()
TABLES = 2023
FEBRUARY_2026, JANUARY_2025, JUNE_2024 = "cbo_feb_2026", "cbo_jan_2025", "cbo_feb_2024"
RETURNS, INCOME, TAXABLE = "rev_iit_returns_total", "rev_iit_agi", "rev_iit_taxable_income"
METHODS = Path(__file__).parents[1] / "docs" / "METHODOLOGY.md"
#: A year right after the counted one, two that scores use, and the last year on file.
YEARS = [
    *((FEBRUARY_2026, year) for year in (2023, 2026, 2030, 2036)),
    *((JANUARY_2025, year) for year in (2023, 2026, 2030, 2035)),
    *((JUNE_2024, year) for year in (2022, 2026, 2030, 2034)),
]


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


def _cbos_over_the_irss(line: str, irs: float) -> float:
    """The ratio between the two in 2022, the last year that CBO has as counted."""
    return series(FEBRUARY_2026, line)[2022] / irs


def _share_of_the_top(by_status, percent: float) -> float:
    """Of all adjusted gross income, in percent."""
    cells = [cell for of_status in by_status.values() for cell in of_status]
    returns, income = sum(cell.num_returns for cell in cells), sum(cell.total_agi for cell in cells)
    low, high = 10.0, 5e7
    for _ in range(50):
        line = (low * high) ** 0.5
        above = sum(cell.num_returns * SOI._shares_above_threshold(cell, line)[0] for cell in cells)
        low, high = (line, high) if above > returns * percent / 100 else (low, line)
    return 100 * sum(cell.total_agi * SOI._shares_above_threshold(cell, low)[1] for cell in cells) / income


class TestWhatCboHasAsCounted:
    """CBO's file: "The first column is the most recent actual year"."""

    def test_the_first_column_agrees_with_the_irs(self):
        returns, income, _, _ = _totals(2022)
        assert min(series(FEBRUARY_2026, INCOME)) == 2022
        assert _cbos_over_the_irss(RETURNS, returns / 1e6) == pytest.approx(1.0, abs=0.001)
        assert _cbos_over_the_irss(INCOME, income) == pytest.approx(1.0, abs=0.001)
        shares = _share_of_the_top(classes_in(2022, Growth()).by_status, 1)
        assert shares == pytest.approx(series(FEBRUARY_2026, "rev_iit_agi_share_top1_pct")[2022], abs=0.3)

    def test_its_next_year_is_no_count(self):
        """Growth was counted from here until December 2026."""
        returns, _, _, kinds = _totals(2023)
        assert series(FEBRUARY_2026, RETURNS)[2023] > 1.02 * returns / 1e6
        business = kinds[list(KINDS).index("business")]
        assert series(FEBRUARY_2026, KINDS["business"])[2023] > 1.10 * business

    def test_the_methods_document_lists_the_two_sources_side_by_side(self):
        """Its table shows why growth is not counted from CBO's 2023."""
        text = METHODS.read_text(encoding="utf-8")
        rows = {"Tax returns, in millions": (RETURNS, 1e-6, 1), "All income": (INCOME, 1.0, 0)}
        for name, (line, scale, digits) in rows.items():
            cells = []
            for year in (2022, 2023):
                irs = _totals(year)[0 if line == RETURNS else 1] * scale
                cells += [f"{irs:,.{digits}f}", f"{series(FEBRUARY_2026, line)[year]:,.{digits}f}"]
            assert f"| {name} | " + " | ".join(cells) + " |" in text
        names = {"Wages": "wages", "Business income": "business", "Interest and ordinary dividends": "interest"}
        for name, kind in names.items():
            cells = []
            for year in (2022, 2023):
                cells += [
                    f"{_totals(year)[3][list(KINDS).index(kind)]:,.0f}",
                    f"{series(FEBRUARY_2026, KINDS[kind])[year]:,.0f}",
                ]
            assert f"| {name} | " + " | ".join(cells) + " |" in text


class TestTheClasses:
    def test_the_counted_year_keeps_its_limits_to_the_last_digit(self):
        """The household file is matched within them, and many incomes in it are round numbers.

        Two sums that are added in another order can differ by the last digit. Which processors
        do so varies (``OPENBLAS_CORETYPE=Haswell`` shows it on any).
        """
        still = growth_by_class(TABLES, Growth())
        assert {*still.income, *still.business, *still.gains, *still.long_term} == {1.0}
        for status, counted in SOI.get_bracket_distribution_by_status(TABLES).items():
            cells = classes_in(TABLES, Growth()).by_status[status]
            assert [one.agi_floor for one in cells] == [one.agi_floor for one in counted]

    def test_without_growth_they_are_the_irs_tables(self):
        same = classes_in(TABLES, Growth())
        for status, cells in SOI.get_bracket_distribution_by_status(TABLES).items():
            for before, after in zip(cells, same.by_status[status], strict=True):
                assert after.agi_floor == pytest.approx(before.agi_floor)
                assert after.num_returns == pytest.approx(before.num_returns)
                assert after.total_agi == pytest.approx(before.total_agi)
                assert after.taxable_income == pytest.approx(before.taxable_income)

    def test_the_counted_year_of_cbo_has_the_irss_totals(self):
        """The tables of 2023 taken to 2022, which CBO's file has as counted."""
        in_2022 = classes_in(TABLES, growth_on(FEBRUARY_2026, TABLES, 2022))
        cells = [cell for of_status in in_2022.by_status.values() for cell in of_status]
        returns, income, taxable, _ = _totals(2022)
        assert sum(cell.num_returns for cell in cells) == pytest.approx(returns)
        assert sum(cell.total_agi for cell in cells) == pytest.approx(income)
        assert sum(cell.taxable_income for cell in cells) == pytest.approx(taxable)
        assert in_2022.all_gains == pytest.approx(classes_in(2022, Growth()).all_gains)

    @pytest.mark.parametrize(("edition", "year"), YEARS)
    def test_a_year_has_cbos_own_totals(self, edition, year):
        """In the IRS's definitions, which are CBO's times their ratio in 2022."""
        growth = growth_on(edition, TABLES, year)
        cells = [cell for of_status in classes_in(TABLES, growth).by_status.values() for cell in of_status]
        returns, income, taxable, kinds_2022 = _totals(2022)
        for total, line, irs, unit in (
            (sum(cell.num_returns for cell in cells) / 1e6, RETURNS, returns / 1e6, 1.0),
            (sum(cell.total_agi for cell in cells), INCOME, income, 1.0),
            (sum(cell.taxable_income for cell in cells), TAXABLE, taxable, 1.0),
        ):
            assert total * unit == pytest.approx(
                series(edition, line)[year] / _cbos_over_the_irss(line, irs)
            )
        # Each kind too. By class the module hands out two of them.
        each = growth_by_class(TABLES, growth)
        mixes = np.array(income_by_kind(TABLES))
        for name, of_class in (("business", each.business), ("capital_gains", each.long_term)):
            kind = list(KINDS).index(name)
            wanted = series(edition, KINDS[name])[year] / _cbos_over_the_irss(KINDS[name], kinds_2022[kind])
            assert mixes[:, kind] @ np.array(of_class) * each.returns == pytest.approx(wanted)
            assert mixes[:, kind].sum() * growth.kinds[kind] == pytest.approx(wanted)

    @pytest.mark.parametrize(("edition", "year"), YEARS)
    def test_a_year_has_cbos_shares_of_the_highest_incomes(self, edition, year):
        """Within half a point, because a class that lies in two groups takes the average factor."""
        by_status = classes_in(TABLES, growth_on(edition, TABLES, year)).by_status
        wanted = 100 * np.cumsum(groups_in(edition, year))
        for percent, share in zip(TOP_GROUPS, wanted, strict=False):
            assert _share_of_the_top(by_status, percent) == pytest.approx(share, abs=0.5)
            raw = series(edition, f"rev_iit_agi_share_top{percent}_pct")[year]
            assert share == pytest.approx(raw, abs=0.35)

    def test_the_limits_of_the_classes_stay_in_order(self):
        for edition, year in YEARS:
            floors = [
                cell.agi_floor
                for cell in classes_in(TABLES, growth_on(edition, TABLES, year)).by_status["single"]
            ]
            assert all(low < high for low, high in pairwise(floors))

    def test_everybody_gets_the_same_incomes(self):
        """A surtax, a change of the rates on gains, and the returns behind the deductions."""
        for edition, year in YEARS:
            growth = growth_on(edition, TABLES, year)
            each = growth_by_class(TABLES, growth)
            floors = [cell.agi_floor for cell in SOI.get_bracket_distribution(TABLES)]
            classes = classes_in(TABLES, growth).by_status["joint"]
            of_returns = dict(
                zip(class_floors(), income_over_2023(returns_of(edition, year)).ravel(), strict=True)
            )
            assert len(of_returns) == 15
            for floor, grown in of_returns.items():
                place = floors.index(floor)
                assert grown == pytest.approx(each.income[place])
                assert classes[place].agi_floor == pytest.approx(floor * grown)
            gains = gains_in(TABLES, growth)
            assert [one / each.returns for one in gains.by_class] == pytest.approx(list(each.gains))

    def test_a_projection_without_the_line_on_taxed_gains(self):
        assert not series(JUNE_2024, AT_PREFERENTIAL_RATES)
        assert growth_on(JUNE_2024, TABLES, 2030).preferential == 0.0
        assert growth_on(FEBRUARY_2026, TABLES, 2030).preferential > 1.0

    def test_a_year_after_the_last_one_keeps_the_last_shares(self):
        last = max(series(FEBRUARY_2026, INCOME))
        assert groups_in(FEBRUARY_2026, last + 4) == groups_in(FEBRUARY_2026, last)
        assert growth_on(FEBRUARY_2026, TABLES, last + 1).income > growth_on(FEBRUARY_2026, TABLES, last).income

    def test_at_one_rate_every_class_keeps_its_place(self):
        """What a baseline without CBO's lines gets."""
        raised = classes_in(TABLES, income_classes.at_one_rate(1.3))
        for status, cells in SOI.get_bracket_distribution_by_status(TABLES).items():
            for before, after in zip(cells, raised.by_status[status], strict=True):
                assert after.agi_floor == pytest.approx(1.3 * before.agi_floor)
                assert after.total_agi == pytest.approx(1.3 * before.total_agi)
                assert after.taxable_income == pytest.approx(1.3 * before.taxable_income)
        assert raised.all_gains == pytest.approx(1.3 * classes_in(TABLES, Growth()).all_gains)


# ---------------------------------------------------------------------------
# Two checks that need no published score
# ---------------------------------------------------------------------------


def _misses_on_years_that_are_over() -> list[tuple[float, float, float]]:
    """How far each way of growth is from the income above three lines that the IRS counted.

    The tables for one year are carried to a later one with the IRS's own national totals. The
    first number is for one rate of growth, the second for growth kind by kind, and the third for
    the method: kind by kind, with the shares of the highest incomes.
    """
    misses = []
    for start, end in ((2021, 2022), (2022, 2023), (2021, 2023)):
        before, after = _totals(start), _totals(end)
        returns, income, taxable = (after[part] / before[part] for part in range(3))
        kinds = tuple(now / then for then, now in zip(before[3], after[3], strict=True))
        ways = (
            Growth(returns, income, taxable, (income,) * len(KINDS)),
            Growth(returns, income, taxable, kinds),
            Growth(returns, income, taxable, kinds, 0.0, income_classes._groups_in_the_tables(end)),
        )
        counted = classes_in(end, Growth()).by_status
        for line in (1e6, 2e6, 1e7):
            truth = _above(counted, line)
            misses.append(
                tuple(_above(classes_in(start, way).by_status, line) / truth - 1 for way in ways)
            )
    return misses


def test_on_years_that_are_over_the_method_beats_simpler_ones():
    """It uses no projection and no published score."""
    misses = _misses_on_years_that_are_over()
    assert all(0 < method < by_kind < one_rate for one_rate, by_kind, method in misses)
    one_rate, by_kind, method = (100 * sum(way) / len(misses) for way in zip(*misses, strict=True))
    text = " ".join(METHODS.read_text(encoding="utf-8").split())
    assert (
        f"by {method:.1f}% on average. Without the shares of the highest incomes it would miss by "
        f"{by_kind:.1f}%, and one rate of growth for all income misses by {one_rate:.1f}%."
    ) in text


def _spread_of_the_brackets(edition: str, year: int) -> float:
    """How far the factors that tie the returns to CBO's brackets are from their average."""
    cbo = np.array(rate_base.cbo_income_by_bracket(edition, year))
    factors = np.array(rate_base.bracket_factors(edition, year))
    everybody = cbo.sum() / (cbo / factors).sum()
    return float(np.sqrt(cbo @ (factors / everybody - 1.0) ** 2 / cbo.sum()))


def test_the_returns_fit_cbos_income_by_tax_bracket():
    """The check that decided on the method. At one rate of growth the spread was 5.2% in 2026."""
    text = " ".join(METHODS.read_text(encoding="utf-8").split())
    in_2026, in_2030, in_2035 = (_spread_of_the_brackets(FEBRUARY_2026, year) for year in (2026, 2030, 2035))
    assert max(_spread_of_the_brackets(FEBRUARY_2026, year) for year in range(2024, 2036)) < 0.025
    assert (
        f"by {100 * in_2026:.1f}% in 2026, {100 * in_2030:.1f}% in 2030 and {100 * in_2035:.1f}% in 2035"
    ) in text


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
    growth = {year: growth_on(FEBRUARY_2026, TABLES, year) for year in (2026, 2030, 2035)}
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
    @pytest.mark.parametrize("edition", [FEBRUARY_2026, JUNE_2024])
    def test_it_is_the_irss_count_and_not_what_cbo_expected(self, edition):
        growth = growth_on(edition, TABLES, 2030)
        counted, first = _totals(TABLES), _totals(2022)
        for grown, line, now, then in (
            (growth.returns, RETURNS, counted[0] / 1e6, first[0] / 1e6),
            (growth.income, INCOME, counted[1], first[1]),
            *zip(growth.kinds, KINDS.values(), counted[3], first[3], strict=True),
        ):
            assert grown == pytest.approx(
                series(edition, line)[2030] / _cbos_over_the_irss(line, then) / now
            )

    def test_a_run_and_a_question_outside_one_get_the_same(self):
        for edition in (FEBRUARY_2026, JUNE_2024):
            baseline = CBOBaseline(vintage=BaselineVintage(edition)).generate()
            for year in (2026, 2033):
                assert growth_to(baseline, TABLES, year) == growth_on(edition, TABLES, year)

    def test_a_newer_projection_changes_no_older_score(self, monkeypatch):
        before = growth_on(JUNE_2024, TABLES, 2030)
        monkeypatch.setitem(EDITIONS, "cbo_feb_2027", Edition(date(2027, 2, 10), 2027, "made up"))
        growth_on.cache_clear()
        assert growth_on(JUNE_2024, TABLES, 2030) == before

    def test_a_baseline_without_cbos_lines_has_none(self):
        assert growth_to(object(), TABLES, 2030) is None
