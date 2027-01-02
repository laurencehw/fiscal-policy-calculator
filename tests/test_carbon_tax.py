"""
The carbon tax, worked out from emissions with the method of CBO's Carbon Price Model.

The first tests hold ``fiscal_model/carbon_tax.py`` to the results that CBO publishes with
its model and to the example in CBO's Working Paper 2021-16. Method, sources and the order
of the first runs: ``planning/lanes/REVIEW_carbon_tax.md``.
"""

from __future__ import annotations

import pytest

from fiscal_model import FiscalPolicyScorer, carbon_tax
from fiscal_model.carbon_tax import (
    CASES,
    GROUPS,
    IN_THE_SAME_FISCAL_YEAR,
    OTHER,
    POWER,
    TRANSPORT,
    CarbonTaxPolicy,
    consumer_prices,
    energy_in,
    lost_in_other_taxes,
    price_index,
)
from fiscal_model.cbo_tax_parameters import CPI_U, parameter
from fiscal_model.policies import PolicyType
from fiscal_model.projections_by_date import gdp_prices
from fiscal_model.tariff_model import offset_rate

#: CBO's model on its own sample policy: $15 a ton from 2027, rising 8% a year above
#: inflation. https://github.com/US-CBO/carbon-price-model, commit 75925b54, the files of
#: results ``2026Tax15Incr8``. By year: the tax in dollars, CO2 left in power,
#: transportation and the third group (million metric tons), the other gases left that are
#: taxed, and the tax paid in $ billions.
CBO_SAMPLE = {
    2027: (15.0, 1190.526, 1726.898, 1405.616, 272.8517, 68.93838),
    2028: (16.61012, 1069.238, 1708.094, 1404.892, 272.2133, 73.98876),
    2029: (18.36078, 1009.489, 1690.573, 1394.415, 272.5818, 80.18259),
    2030: (20.28523, 933.8546, 1678.481, 1396.763, 274.5441, 86.89468),
    2031: (22.40624, 847.572, 1659.726, 1392.707, 276.8206, 93.58698),
    2032: (24.74343, 652.9148, 1641.242, 1395.2, 278.1082, 98.16871),
    2033: (27.32552, 597.8737, 1625.386, 1391.678, 279.0327, 106.4048),
    2034: (30.17787, 565.8171, 1616.046, 1393.449, 281.1249, 116.3791),
    2035: (33.32846, 542.6321, 1607.33, 1392.402, 283.7076, 127.5171),
    2036: (36.80807, 533.071, 1595.738, 1392.666, 286.3794, 140.1598),
}
#: The sensitivities of the three groups in CBO's results, by year.
CBO_SENSITIVITIES = {
    2027: (-1.567842, -0.3063319, -0.2200985),
    2031: (-3.090201, -0.3195927, -0.3286268),
    2036: (-4.082216, -0.3270798, -0.3748675),
}


def tax(**fields) -> CarbonTaxPolicy:
    return CarbonTaxPolicy(name="Carbon tax", description="A test", **fields)


def sample_policy(**fields) -> CarbonTaxPolicy:
    return tax(
        start_year=2027,
        carbon_tax_per_ton=15.0,
        carbon_tax_growth_rate=0.08,
        rises_with_prices=True,
        energy="cbo_2026",
        taxes_other_gases=True,
        **fields,
    )


def paid_by_group(policy: CarbonTaxPolicy, year: int) -> dict[str, float]:
    """$ billions, before other taxes."""
    return {group: policy.tax_in(year) * co2 / 1000 for group, co2 in policy.co2_with_tax(year).items()}


class TestAgainstCBOsOwnRun:
    """The same inputs have to give CBO's own results."""

    @pytest.mark.parametrize("year", CBO_SAMPLE)
    def test_every_year(self, year):
        policy = sample_policy()
        per_ton, *co2, gases, paid = CBO_SAMPLE[year]
        assert policy.tax_in(year) == pytest.approx(per_ton, rel=1e-5)
        assert list(policy.co2_with_tax(year).values()) == pytest.approx(co2, rel=5e-4)
        assert policy.besides_energy(year)[1] == pytest.approx(gases, rel=5e-4)
        assert policy.paid_in(year)[1] == pytest.approx(paid, rel=5e-4)

    def test_ten_years(self):
        policy = sample_policy()
        ours = sum(policy.paid_in(year)[1] for year in CBO_SAMPLE)
        # CBO's file of totals has $992.2 billion.
        assert ours == pytest.approx(992.22083, rel=1e-4)

    @pytest.mark.parametrize("year", CBO_SENSITIVITIES)
    def test_the_sensitivities(self, year):
        ours = sample_policy().sensitivity_in(year)
        assert [ours[group] for group in GROUPS] == pytest.approx(CBO_SENSITIVITIES[year], rel=5e-4)


class TestAgainstThePapersExample:
    """$25 in dollars of 2019 from 2021, 5% a year above inflation, on EIA's outlook of 2020.

    The plan gave the ranges before the first run. They are wider than for CBO's own file,
    because the paper doesn't say which count of emissions it starts from.
    """

    YEARS = range(2021, 2031)

    @pytest.fixture(scope="class")
    def policy(self):
        prices = gdp_prices("cbo_sep_2020")
        first = 25 * prices[2021] / prices[2019]
        return tax(
            start_year=2021, carbon_tax_per_ton=first, rises_with_prices=True, energy="eia_2020"
        )

    def test_what_each_group_pays(self, policy):
        paid = {group: sum(paid_by_group(policy, year)[group] for year in self.YEARS) for group in GROUPS}
        # $314, $571 and $504 billion in the paper.
        assert paid[POWER] == pytest.approx(314, rel=0.05)
        assert paid[TRANSPORT] == pytest.approx(571, rel=0.08)
        assert paid[OTHER] == pytest.approx(504, rel=0.05)

    def test_how_much_co2_is_left(self, policy):
        # 92% in the first year and 83% in the tenth in the paper.
        for year, share in ((2021, 0.92), (2030, 0.83)):
            left = sum(policy.co2_with_tax(year).values()) / sum(policy.co2_without_tax(year).values())
            assert left == pytest.approx(share, abs=0.015)

    def test_power_plants_pay_about_the_same_every_year(self, policy):
        # $32 to $35 billion a year in the paper. Here it dips to $28.5 billion in 2025.
        paid = [paid_by_group(policy, year)[POWER] for year in self.YEARS]
        assert 28.4 < min(paid) and max(paid) < 36


class TestTheTables:
    """What ``scripts/build_energy_inputs.py`` wrote."""

    YEARS = {
        "today": range(2025, 2037),
        "cbo_2026": range(2025, 2037),
        "cbo_2024": range(2025, 2035),
        "eia_2018": range(2017, 2029),
        "eia_2020": range(2019, 2031),
        "eia_2023": range(2022, 2033),
    }

    def test_every_case_is_there(self):
        assert set(self.YEARS) == set(CASES)

    @pytest.mark.parametrize("case", YEARS)
    def test_every_year_has_three_groups(self, case):
        for year in self.YEARS[case]:
            for now in energy_in(case, year).values():
                assert 300 < now.co2 < 2100
                # The highest is fuel for cars, trucks and planes in 2022.
                assert 80 < now.price < 530
                # No more than the 19.8% that CBO's file has for coal.
                assert 0 < now.income_tax_saved <= 0.2

    def test_the_older_outlooks_start_from_one_count(self):
        """EPA's 4,852.5 million tons of 2019. EIA's outlooks differ from it by the same ratios."""
        in_2019 = {case: sum(now.co2 for now in energy_in(case, 2019).values()) for case in ("eia_2018", "eia_2020")}
        assert in_2019["eia_2020"] == pytest.approx(4852.5, abs=0.01)
        # EIA expected 2.2% more for 2019 when it was 2018.
        assert in_2019["eia_2018"] / in_2019["eia_2020"] - 1 == pytest.approx(0.022, abs=0.001)

    def test_the_law_of_2022_cuts_emissions_from_power_plants(self):
        """The outlook of 2023 is the first that counts the clean energy credits of August 2022."""
        before, after = (energy_in(case, 2030)[POWER].co2 for case in ("eia_2020", "eia_2023"))
        assert after < 0.65 * before

    def test_a_year_that_is_missing_stops(self):
        with pytest.raises(ValueError, match="no emissions for 2050"):
            energy_in("today", 2050)

    def test_todays_rules_leave_more_co2_from_power_plants_than_cbos_file(self):
        """The repeal of the limits on power plants is in the first and not in the second."""
        for year in range(2030, 2037):
            assert energy_in("today", year)[POWER].co2 > energy_in("cbo_2026", year)[POWER].co2


class TestPrices:
    """The tax and the energy prices belong to calendar years, and so do the two indexes."""

    def test_the_price_index_grows_as_the_one_in_cbos_model(self):
        """CBO's file has its index by calendar year. Fiscal years grow 0.3% more by 2035."""
        for year in range(2026, 2036):
            own, cbo = (price_index(case, year) / price_index(case, 2025) for case in ("today", "cbo_2026"))
            assert own == pytest.approx(cbo, rel=0.001)

    def test_the_year_after_a_projection_grows_as_its_last_year(self):
        growth = [price_index("cbo_2024", year) / price_index("cbo_2024", year - 1) for year in (2033, 2034)]
        assert growth[0] == pytest.approx(growth[1], abs=0.0005)

    def test_a_tax_rises_with_the_prices_of_the_year_before(self):
        """The value of tax year 2026 is the average of the 12 months to August 2025."""
        edition = CASES["cbo_2024"].edition
        assert consumer_prices("cbo_2024", 2025) == parameter(edition, CPI_U, 2026)
        policy = tax(start_year=2025, carbon_tax_per_ton=25.0, rises_with_prices=True, energy="cbo_2024")
        assert policy.tax_in(2025) == 25.0
        inflation = policy.tax_in(2026) / 25.0 / 1.05 - 1
        assert inflation == pytest.approx(parameter(edition, CPI_U, 2026) / parameter(edition, CPI_U, 2025) - 1)
        assert inflation == pytest.approx(0.026, abs=0.0005)


    @pytest.mark.parametrize(
        ("case", "start", "inflation"), [("eia_2018", 2019, 0.022), ("eia_2020", 2021, 0.012), ("eia_2023", 2023, 0.031)]
    )
    def test_the_older_sets_take_cbos_consumer_prices_of_their_time(self, case, start, inflation):
        """CBO's projections of April 2018, September 2020 and May 2022."""
        policy = tax(start_year=start, carbon_tax_per_ton=25.0, rises_with_prices=True, energy=case)
        assert policy.tax_in(start + 1) / 25.0 / 1.05 - 1 == pytest.approx(inflation, abs=0.0005)


    @pytest.mark.parametrize(
        ("case", "projection"),
        [("eia_2018", "cbo_apr_2018"), ("eia_2020", "cbo_sep_2020"), ("eia_2023", "cbo_may_2022")],
    )
    def test_a_tax_that_rises_with_cbos_prices_is_put_into_real_dollars_with_them(self, case, projection):
        """Consumer prices and the price index come from one projection. In 2020 EIA's was older."""
        start = 2024
        cbos, own = (tax(start_year=start, energy=case, rises_with_prices=rises) for rises in (True, False))
        prices = gdp_prices(projection)
        now = energy_in(case, 2028)[POWER]
        assert cbos._in_real_dollars(now, 2028)[1] == pytest.approx(cbos.tax_in(2028) * prices[2023] / prices[2028])
        index = price_index(case, 2023) / price_index(case, 2028)
        assert own._in_real_dollars(now, 2028)[1] == pytest.approx(own.tax_in(2028) * index)

    def test_an_older_set_names_its_own_projection(self):
        assert tax(energy="eia_2018", rises_with_prices=True, edition="cbo_feb_2024").own_edition() == "cbo_apr_2018"


class TestOneYear:
    def test_the_tax_starts_in_january_of_its_first_year(self):
        policy = sample_policy()
        assert policy.tax_in(2026) == 0
        assert policy.paid_in(2026) == (0.0, 0.0)
        assert policy.in_year(2026) == (0.0, 0.0, 0.0)
        before, after = policy.paid_in(2027)
        first = policy.in_year(2027)
        assert first.owed == pytest.approx(IN_THE_SAME_FISCAL_YEAR * before)
        assert first.owed - first.lost_to_less_co2 == pytest.approx(IN_THE_SAME_FISCAL_YEAR * after)

    def test_the_share_of_the_same_fiscal_year_comes_from_two_taxes_of_one_year(self):
        rows = carbon_tax._rows("fuel_taxes_of_one_year.csv")
        assert [(row["year"], row["fuel"]) for row in rows] == [("2020", "coal"), ("2021", "coal")]
        # The totals that the two tables print, in millions of dollars.
        assert [int(row["same_fiscal_year"]) + int(row["next_fiscal_year"]) for row in rows] == [162, 147]
        assert pytest.approx(240 / 309) == IN_THE_SAME_FISCAL_YEAR

    def test_a_tax_can_start_in_the_second_year_of_a_set(self):
        """The year before has no percentage on file and no tax."""
        assert tax(start_year=2018, energy="eia_2018").in_year(2018).revenue > 0

    def test_calendar_years(self):
        before, after = sample_policy().paid_in(2030)
        year = sample_policy(calendar_years=True).in_year(2030)
        assert year.owed == pytest.approx(before)
        assert year.owed - year.lost_to_less_co2 == pytest.approx(after)

    def test_what_other_taxes_lose(self):
        """Each calendar year has its own share, as under the tariff pages."""
        policy = sample_policy()
        year = policy.in_year(2032)
        now, before = (policy.paid_in(number)[1] for number in (2032, 2031))
        now *= IN_THE_SAME_FISCAL_YEAR
        before *= 1 - IN_THE_SAME_FISCAL_YEAR
        assert offset_rate(2031) != offset_rate(2032)
        lost = now * offset_rate(2032) + before * offset_rate(2031)
        assert year.lost_in_other_taxes == pytest.approx(lost)
        assert year.revenue == pytest.approx(now + before - lost)

    @pytest.mark.parametrize(
        ("case", "percent"), [("eia_2018", (0.222, 0.243)), ("eia_2020", (0.221, 0.244)), ("eia_2023", (0.239, 0.261))]
    )
    def test_an_older_set_takes_the_percentages_of_its_time(self, case, percent):
        """All three documents have a step in 2026, when the tax cuts of 2017 were to end."""
        policy = tax(start_year=2023, energy=case)
        now, before = (policy.paid_in(number)[1] for number in (2026, 2025))
        lost = IN_THE_SAME_FISCAL_YEAR * now * percent[1] + (1 - IN_THE_SAME_FISCAL_YEAR) * before * percent[0]
        assert policy.in_year(2026).lost_in_other_taxes == pytest.approx(lost)

    def test_every_year_of_an_older_set_has_a_percentage(self):
        for case, energy in CASES.items():
            if energy.offsets:
                # The year before the tax starts is read as well, so the first one is left out.
                for year in list(TestTheTables.YEARS[case])[1:]:
                    assert 0.21 < lost_in_other_taxes(case, year) <= 0.27

    def test_no_tax_changes_nothing(self):
        policy = tax(start_year=2027, carbon_tax_per_ton=0.0)
        assert policy.co2_with_tax(2030) == policy.co2_without_tax(2030)
        assert policy.in_year(2030) == (0.0, 0.0, 0.0)
        assert policy.estimate_behavioral_offset(0.0) == 0.0

    def test_a_higher_tax_leaves_less_co2_in_every_group(self):
        low = tax(start_year=2027, carbon_tax_per_ton=10.0)
        high = tax(start_year=2027, carbon_tax_per_ton=20.0)
        for year in (2027, 2036):
            without, some, more = low.co2_without_tax(year), low.co2_with_tax(year), high.co2_with_tax(year)
            assert all(more[group] < some[group] < without[group] for group in GROUPS)

    @pytest.mark.parametrize("case", list(CASES))
    def test_the_other_gases_add_about_6_percent(self, case):
        policy = tax(start_year=2026, energy=case, taxes_other_gases=True)
        before, after = policy.besides_energy(2028)
        assert 0.05 < before / sum(policy.co2_without_tax(2028).values()) < 0.085
        assert 0.8 * before < after < before


class TestTheScore:
    def test_the_engine_adds_up_the_years(self):
        policy = sample_policy()
        result = FiscalPolicyScorer(start_year=2027).score_policy(policy)
        years = [policy.in_year(year) for year in range(2027, 2037)]
        assert result.total_10_year_cost == pytest.approx(-sum(year.revenue for year in years))
        assert float(result.static_revenue_effect.sum()) == pytest.approx(sum(year.owed for year in years))

    def test_a_phase_in_has_the_response_of_the_part_that_is_in_force(self):
        whole, half = tax(start_year=2026), tax(start_year=2026, phase_in_years=2)
        scorer = FiscalPolicyScorer(start_year=2026)
        first = [scorer.score_policy(policy).final_deficit_effect for policy in (whole, half)]
        assert first[1][0] == pytest.approx(first[0][0] / 2)
        assert first[1][1] == pytest.approx(first[0][1])

    def test_it_is_a_tax_on_goods_without_an_income_tax_response(self):
        policy = tax(policy_type=PolicyType.INCOME_TAX)
        assert policy.policy_type == PolicyType.EXCISE_TAX
        assert policy.taxable_income_elasticity == 0.0

    @pytest.mark.parametrize(
        ("fields", "message"),
        [({"carbon_tax_per_ton": -1.0}, "zero or more"), ({"energy": "1999"}, "unknown set")],
    )
    def test_a_wrong_design_stops(self, fields, message):
        with pytest.raises(ValueError, match=message):
            tax(**fields)
