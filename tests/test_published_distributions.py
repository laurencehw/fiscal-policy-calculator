"""The published "Who pays" tables: read as printed, and joined without losing a dollar.

``planning/lanes/REVIEW_distribution_sources.md``. The figures below come from the
documents themselves, so a failure here means a data file or the way it is read
changed.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from fiscal_model.composer.progressivity import INCIDENCE_FALLBACKS
from fiscal_model.corporate import CorporateTaxPolicy
from fiscal_model.distribution import DistributionalEngine, IncomeGroupType
from fiscal_model.distribution_core import JCT_DOLLAR_BRACKETS
from fiscal_model.employer_health_limit import create_employer_health_limit
from fiscal_model.law_of_2017 import SALT_CAP_LIFTED
from fiscal_model.policies import CapitalGainsPolicy, PolicyType, create_gains_at_death_tax
from fiscal_model.published_distributions import (
    CBO_TAX_BREAKS_2019,
    DATA_DIR,
    JCT_CORPORATE_2021,
    JCT_DEDUCTIONS_2026,
    JCT_LAW_PARTS_2019,
    JCT_SALT_CAP_2019,
    PWBM_MAXIMUM_2019,
    TPC_RESCUE_PLAN_2021,
    TREASURY_2025,
    TREASURY_PAYROLL_2025,
    change_by_count_from_top,
    jct_itemized_deduction,
    jct_law_part,
    jct_salt_cap_repeal,
    number,
    published_split_for,
    read_table,
    whole_tax_break_for,
)
from fiscal_model.tax_expenditures import (
    create_cap_charitable_deduction,
    create_repeal_salt_cap,
)
from fiscal_model.tcja import create_tcja_extension

QUINTILE, DECILE, JCT_DOLLAR = (
    IncomeGroupType.QUINTILE,
    IncomeGroupType.DECILE,
    IncomeGroupType.JCT_DOLLAR,
)
SOURCES = {
    "cbo_2019_tax_breaks.csv": CBO_TAX_BREAKS_2019,
    "jct_2019_salt_cap_repeal.csv": JCT_SALT_CAP_2019,
    "jct_2019_tax_law_parts.csv": JCT_LAW_PARTS_2019,
    "jct_2021_corporate_rate.csv": JCT_CORPORATE_2021,
    "jct_2026_itemized_deductions.csv": JCT_DEDUCTIONS_2026,
    "pwbm_2019_social_security_maximum.csv": PWBM_MAXIMUM_2019,
    "tpc_2021_rescue_plan.csv": TPC_RESCUE_PLAN_2021,
    "treasury_2025_extension.csv": TREASURY_2025,
    "treasury_2025_payroll_taxes.csv": TREASURY_PAYROLL_2025,
}


def _corporate(rate_change: float) -> CorporateTaxPolicy:
    return CorporateTaxPolicy(
        name="corporate rate", description="", policy_type=None, rate_change=rate_change
    )


def _shares(policy, group_type: IncomeGroupType, year: int = 2027) -> list[float]:
    """The table's split in percent, the way a page shows it."""
    analysis = DistributionalEngine(data_year=2022).analyze_policy(
        policy, group_type=group_type, year=year
    )
    assert analysis.engine == "published"
    return [round(r.share_of_total_change * 100, 1) for r in analysis.results]


class TestDataFiles:
    def test_every_file_names_the_document_the_code_cites(self):
        assert {path.name for path in DATA_DIR.iterdir()} == set(SOURCES)
        for filename, source in SOURCES.items():
            text = (DATA_DIR / filename).read_text(encoding="utf-8")
            heading = [line for line in text.splitlines() if line.startswith("#")]
            assert any(source.url in line for line in heading), filename
            assert source.url.startswith("https://")

    @pytest.mark.parametrize(
        ("filename", "column", "within"),
        [
            ("jct_2019_salt_cap_repeal.csv", "tax_change_billions", 0.05),
            ("jct_2019_tax_law_parts.csv", "units_thousands", 1),
            ("jct_2019_tax_law_parts.csv", "rates_change_millions", 1),
            ("jct_2019_tax_law_parts.csv", "child_credit_change_millions", 2),
            ("jct_2021_corporate_rate.csv", "tax_change_2022_millions", 1),
            ("jct_2021_corporate_rate.csv", "tax_change_2031_millions", 1),
            ("jct_2021_corporate_rate.csv", "returns_2031_thousands", 1),
            ("jct_2026_itemized_deductions.csv", "units_thousands", 1),
            ("jct_2026_itemized_deductions.csv", "state_local_taxes_returns_thousands", 0),
            ("jct_2026_itemized_deductions.csv", "state_local_taxes_millions", 0),
            ("jct_2026_itemized_deductions.csv", "mortgage_interest_returns_thousands", 0),
            ("jct_2026_itemized_deductions.csv", "mortgage_interest_millions", 0),
            ("jct_2026_itemized_deductions.csv", "charitable_returns_thousands", 4),
            ("jct_2026_itemized_deductions.csv", "charitable_millions", 5),
        ],
    )
    def test_the_classes_add_up_to_the_printed_total(self, filename, column, within):
        *rows, total = read_table(filename)
        assert sum(number(row[column]) for row in rows) == pytest.approx(
            number(total[column]), abs=within + 1e-9
        )

    def test_the_treasurys_tenths_add_up_except_for_negative_incomes(self):
        rows = read_table("treasury_2025_extension.csv")
        tenths, inside_highest, total = rows[:10], rows[10:14], rows[14]
        change = [number(row["tax_change_billions"]) for row in tenths]
        assert sum(change) == pytest.approx(-381.6)
        assert number(total["tax_change_billions"]) == -382.1
        assert sum(number(row["tax_change_billions"]) for row in inside_highest) == pytest.approx(
            change[-1]
        )
        for row in tenths:
            families, average = number(row["families_millions"]), number(row["average_change"])
            # Both columns are rounded to a tenth, so an average can be off by this much.
            rounding = (0.05 * 1e3 + 0.05 * abs(average)) / families
            assert number(row["tax_change_billions"]) * 1e3 / families == pytest.approx(
                average, abs=rounding
            )

    def test_the_tax_policy_centers_fifths_leave_a_little_unassigned(self):
        *rows, total = read_table("tpc_2021_rescue_plan.csv")
        assert sum(number(row["share_pct"]) for row in rows) == pytest.approx(98.6)
        assert number(total["share_pct"]) == 100.0

    def test_cbos_fifths_add_up_to_about_the_whole(self):
        for row in read_table("cbo_2019_tax_breaks.csv"):
            printed = [row[k] for k in ("lowest", "second", "middle", "fourth", "highest")]
            fifths = [number(share) for share in printed]
            # CBO prints two figures, so each share can be off by half of its last one.
            rounding = sum(0.05 if "." in share else 0.5 for share in printed)
            assert sum(fifths) == pytest.approx(100, abs=rounding)
            highest = [number(row[k]) for k in ("p81_90", "p91_95", "p96_99", "top_1")]
            assert sum(highest) == pytest.approx(fifths[-1], abs=1)

    def test_a_salt_class_counts_every_unit_and_not_only_the_ones_that_gain(self):
        """JCX-35-19 counts returns that gain. JCX-10-19 counts them all."""
        classes = jct_salt_cap_repeal()
        assert [(c.floor, c.ceiling) for c in classes] == [
            (0, 50_000),
            (50_000, 75_000),
            (75_000, 100_000),
            (100_000, 200_000),
            (200_000, 500_000),
            (500_000, 1_000_000),
            (1_000_000, None),
        ]
        assert classes[0].units == 90_188_000
        assert classes[-1].units == 572_000
        assert sum(c.units for c in classes) == sum(c.units for c in jct_law_part("rates"))


    def test_the_two_deductions_share_their_classes_and_fit_the_yearly_cost(self):
        """JCX-56-26: Table 3 is for calendar 2026, Table 1 for fiscal years."""
        taxes = jct_itemized_deduction("state_local_taxes")
        interest = jct_itemized_deduction("mortgage_interest")
        assert [(c.floor, c.ceiling, c.units) for c in taxes] == [
            (c.floor, c.ceiling, c.units) for c in interest
        ]
        assert len(taxes) == 12
        assert (taxes[-1].floor, taxes[-1].ceiling, taxes[-1].units) == (1e6, None, 1_256_000)
        # Fiscal 2026 in Table 1: $59.1 billion and $52.9 billion.
        assert sum(c.tax_change_billions for c in taxes) == pytest.approx(59.1, rel=0.01)
        assert sum(c.tax_change_billions for c in interest) == pytest.approx(52.9, rel=0.01)


class TestCountingFromTheTop:
    def test_a_class_that_straddles_two_groups_is_divided_in_proportion(self):
        # Three classes of 1, 2 and 3 units; the groups hold 2, 2 and what is left.
        split = change_by_count_from_top([1, 2, 3], [-9.0, -6.0, -3.0], [2, 2])
        assert split == pytest.approx([-12.0, -4.0, -2.0])

    def test_nothing_is_lost_or_counted_twice(self):
        rng = np.random.default_rng(0)
        units, changes = rng.uniform(1, 5, 40), rng.normal(size=40)
        for counts in ([3.0], [1.5, 10.0, 20.0], [units.sum()]):
            split = change_by_count_from_top(units, changes, counts)
            assert len(split) == len(counts) + 1
            assert split.sum() == pytest.approx(changes.sum())


class TestExtendingThe2017Law:
    def test_the_split_is_the_treasurys(self):
        law = create_tcja_extension(extend_all=True)
        assert _shares(law, QUINTILE) == [1.2, 4.2, 6.5, 15.5, 72.5]
        assert _shares(law, DECILE)[-1] == 59.5
        split = published_split_for(law, 2027)
        assert split.sources == (TREASURY_2025,)
        assert (split.unit, split.year, split.income_year) == ("family", 2025, 2025)
        assert split.total_billions == -382.1
        highest = split.groupings[DECILE][-1]
        assert highest.floor == 228_060
        assert highest.average_change == -12_018
        assert (highest.tax_rate_before, highest.tax_rate_after) == pytest.approx((0.295, 0.273))
        assert highest.pct_of_after_tax_income == pytest.approx(-3.1)

    def test_no_income_range_table_is_made_up(self):
        law = create_tcja_extension(extend_all=True)
        analysis = DistributionalEngine().analyze_policy(law, group_type=JCT_DOLLAR, year=2027)
        assert analysis.engine == "published"
        assert analysis.results == []

    def test_the_fifths_are_pairs_of_tenths(self):
        split = published_split_for(create_tcja_extension(extend_all=True), 2027)
        fifths, tenths = split.groupings[QUINTILE], split.groupings[DECILE]
        for i, fifth in enumerate(fifths):
            pair = tenths[2 * i : 2 * i + 2]
            assert fifth.units == pytest.approx(sum(g.units for g in pair))
            assert fifth.tax_change_billions == pytest.approx(
                sum(g.tax_change_billions for g in pair)
            )
            assert min(g.average_change for g in pair) <= fifth.average_change
            assert fifth.average_change <= max(g.average_change for g in pair)
            assert (fifth.floor, fifth.ceiling) == (pair[0].floor, pair[1].ceiling)

    def test_dropping_the_salt_cap_adds_the_joint_committees_table(self):
        law = create_tcja_extension(extend_all=True, keep_salt_cap=False)
        costs = law.costs_of_a_tax_year(2027)
        cap = costs.pop(SALT_CAP_LIFTED)
        kept = published_split_for(create_tcja_extension(extend_all=True), 2027)
        dropped = published_split_for(law, 2027)
        ratio = cap / sum(costs.values())
        assert dropped.sources == (TREASURY_2025, JCT_SALT_CAP_2019, JCT_LAW_PARTS_2019)
        assert dropped.total_billions == pytest.approx(-382.1 * (1 + ratio))
        # The whole cost of dropping the cap lands in the tenths, most of it in the highest one.
        added = [
            after.tax_change_billions - before.tax_change_billions
            for before, after in zip(
                kept.groupings[DECILE], dropped.groupings[DECILE], strict=True
            )
        ]
        assert sum(added) == pytest.approx(-382.1 * ratio)
        assert added == sorted(added, reverse=True)
        assert added[-1] / sum(added) == pytest.approx(0.955, abs=5e-4)
        assert _shares(law, QUINTILE) == [0.9, 3.1, 4.8, 11.8, 79.3]
        assert _shares(law, DECILE)[-1] == 69.0
        # The share of the cap is about a year's incomes, so the first year, when little of
        # the money has arrived, has almost the same one.
        first = published_split_for(law, 2026)
        assert first.total_billions == pytest.approx(dropped.total_billions, rel=0.01)

    def test_a_group_whose_change_grows_has_every_figure_grow_with_it(self):
        kept = published_split_for(create_tcja_extension(extend_all=True), 2027)
        dropped = published_split_for(
            create_tcja_extension(extend_all=True, keep_salt_cap=False), 2027
        )
        for before, after in zip(kept.groupings[DECILE], dropped.groupings[DECILE], strict=True):
            grown = after.tax_change_billions / before.tax_change_billions
            assert after.average_change == pytest.approx(before.average_change * grown)
            assert after.pct_of_after_tax_income == pytest.approx(
                before.pct_of_after_tax_income * grown
            )
            assert after.tax_rate_before == before.tax_rate_before
            assert after.tax_rate_after - after.tax_rate_before == pytest.approx(
                (before.tax_rate_after - before.tax_rate_before) * grown
            )

    def test_the_share_from_the_cap_follows_the_year_on_the_page(self):
        law = create_tcja_extension(extend_all=True, keep_salt_cap=False)
        totals = {year: published_split_for(law, year).total_billions for year in (2027, 2035)}
        assert totals[2027] != pytest.approx(totals[2035], rel=1e-3)

    def test_part_of_the_law_has_no_published_split(self):
        rates_only = create_tcja_extension(
            extend_all=False,
            extend_rate_cuts=True,
            extend_standard_deduction=False,
            keep_exemption_elimination=False,
            extend_passthrough=False,
            extend_ctc=False,
            extend_estate=False,
            extend_amt=False,
            keep_salt_cap=False,
        )
        assert published_split_for(rates_only, 2027) is None
        assert (
            published_split_for(create_tcja_extension(extend_all=False, extend_estate=False), 2027)
            is None
        )


class TestCorporateRate:
    def test_the_split_is_the_joint_committees(self):
        shares = _shares(_corporate(0.07), JCT_DOLLAR)
        assert shares == [0.2, 0.6, 1.0, 1.3, 1.6, 5.3, 6.2, 23.8, 26.4, 10.6, 23.1]
        split = published_split_for(_corporate(0.07), 2027)
        assert split.sources == (JCT_CORPORATE_2021,)
        assert (split.unit, split.year, split.income_year) == ("tax_unit", 2031, 2021)
        groups = split.groupings[JCT_DOLLAR]
        assert [(g.floor, g.ceiling) for g in groups] == JCT_DOLLAR_BRACKETS
        assert sum(g.tax_change_billions for g in groups) == pytest.approx(68.0, abs=0.01)

    def test_no_fifths_or_tenths_are_made_up(self):
        for group_type in (QUINTILE, DECILE):
            assert _shares(_corporate(0.07), group_type) == []

    def test_what_the_source_does_not_print_stays_empty(self):
        for group in published_split_for(_corporate(0.07), 2027).groupings[JCT_DOLLAR]:
            assert group.pct_of_after_tax_income is None
            assert group.tax_rate_before is None
            assert group.tax_rate_after is None

    def test_a_cut_is_the_same_table_with_its_sign_flipped_and_says_so(self):
        rise = published_split_for(_corporate(0.07), 2027)
        cut = published_split_for(_corporate(-0.06), 2027)
        for up, down in zip(rise.groupings[JCT_DOLLAR], cut.groupings[JCT_DOLLAR], strict=True):
            assert down.tax_change_billions == -up.tax_change_billions
            assert down.average_change == -up.average_change
        assert "no table for a rate cut" in cut.notes[-1]
        assert "pays less" in cut.readings[JCT_DOLLAR]

    def test_another_rate_rise_says_the_table_is_not_for_it(self):
        assert "no table for this rate" in published_split_for(_corporate(0.02), 2027).notes[-1]
        assert not any(
            "no table" in note for note in published_split_for(_corporate(0.07), 2027).notes
        )

    def test_no_change_has_no_table(self):
        assert published_split_for(_corporate(0.0), 2027) is None


class TestWholeTaxBreaks:
    def test_the_employer_health_limit_quotes_cbos_split_of_the_whole_exclusion(self):
        found = whole_tax_break_for(create_employer_health_limit())
        assert found.source == CBO_TAX_BREAKS_2019
        assert "got 44% of the income tax savings in 2019" in found.note
        assert "lowest fifth got 2%" in found.note
        assert "more than the median" in found.note

    def test_gains_at_death_quote_cbos_split_of_the_whole_break(self):
        found = whole_tax_break_for(create_gains_at_death_tax())
        assert found.source == CBO_TAX_BREAKS_2019
        assert "got 56% of the savings in 2019 and the top 1% got 18%" in found.note
        assert "leaves out what goes to a spouse or a charity" in found.note

    def test_neither_page_shows_a_table(self):
        """A split of zero for every group is how a page is told there is none."""
        from fiscal_model.distribution_reporting import distribution_not_representable

        for policy in (create_employer_health_limit(), create_gains_at_death_tax()):
            analysis = DistributionalEngine(data_year=2022).analyze_policy(policy)
            assert all(r.tax_change_total == 0 for r in analysis.results), policy.name
            assert distribution_not_representable(policy, analysis), policy.name

    def test_a_rise_in_the_gains_rate_is_split_by_income_class_instead(self):
        """The Biden design taxes gains at death and raises a rate, so it has a table."""
        both = CapitalGainsPolicy(
            name="rate and death",
            description="",
            policy_type=PolicyType.CAPITAL_GAINS_TAX,
            rate_change=0.05,
            affected_income_threshold=1_000_000,
            eliminate_step_up=True,
        )
        assert whole_tax_break_for(both) is None

    def test_a_proposal_with_a_split_of_its_own_quotes_nothing(self):
        for policy in (
            create_cap_charitable_deduction(),
            create_repeal_salt_cap(),
            create_tcja_extension(extend_all=True),
            _corporate(0.07),
        ):
            assert whole_tax_break_for(policy) is None


class TestNoTypedShares:
    def test_a_policy_nobody_has_split_gets_zeros_and_no_table(self):
        """Typed shares used to stand in here. A page shows nothing when every group is zero."""
        from fiscal_model.distribution_reporting import distribution_not_representable
        from fiscal_model.estate import create_warren_estate_proposal

        policy = create_warren_estate_proposal()
        analysis = DistributionalEngine(data_year=2022).analyze_policy(policy)
        assert all(r.tax_change_total == 0 for r in analysis.results)
        assert distribution_not_representable(policy, analysis)

    def test_the_package_choosers_shares_come_from_the_same_files(self):
        """Its top-fifth shares only rank proposals, but they are published figures too."""
        tax_breaks = {row["tax_break"]: row for row in read_table("cbo_2019_tax_breaks.csv")}
        assert INCIDENCE_FALLBACKS["employer_health"].share == pytest.approx(
            number(tax_breaks["employer_health_income_tax"]["highest"]) / 100
        )
        assert INCIDENCE_FALLBACKS["gains_at_death"].share == pytest.approx(
            number(tax_breaks["gains_at_death"]["highest"]) / 100
        )
        assert INCIDENCE_FALLBACKS["subsidy_repeal"].share == pytest.approx(
            number(tax_breaks["premium_tax_credit"]["highest"]) / 100
        )
        groups = published_split_for(_corporate(0.07), 2027).groupings[JCT_DOLLAR][::-1]
        units = [g.units for g in groups]
        split = change_by_count_from_top(
            units, [g.tax_change_billions for g in groups], [math.fsum(units) / 5]
        )
        assert INCIDENCE_FALLBACKS["corporate"].share == pytest.approx(
            split[0] / split.sum(), abs=5e-3
        )
