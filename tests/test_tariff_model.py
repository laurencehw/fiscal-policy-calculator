"""The tariff method: CBO's own result, the demand step, and the rates on single goods."""

from __future__ import annotations

import os
from datetime import date
from itertools import pairwise
from pathlib import Path
from types import MappingProxyType

import numpy as np
import pandas as pd
import pytest

from fiscal_model import tariff_model as model

CBO_CHECK = model.DATA_DIR / "cbo_november_2025_check.csv"


@pytest.fixture(scope="module")
def flows():
    return model.load_flows()


# --------------------------------------------------------------------------------------
# CBO's own case
# --------------------------------------------------------------------------------------


def test_the_method_gives_cbos_result_back():
    """CBO's inputs for November 2025 give CBO's revenue, by seller and by year."""
    table = pd.read_csv(CBO_CHECK, comment="#")
    assert len(table) == 8 * 10
    assert set(table.year) == set(range(2026, 2036))
    assert (table.cbo - table.this_method).abs().max() < 0.001
    assert table.cbo.sum() == pytest.approx(2380.6, abs=0.05)
    china = table[table.seller == "China"]
    assert china.this_method.sum() == pytest.approx(490.4, abs=0.05)


@pytest.mark.skipif(
    "TARIFF_SOURCES_DIR" not in os.environ, reason="needs the 40 MB of source files"
)
def test_the_stored_comparison_is_what_the_script_writes():
    from scripts import check_tariff_method as check

    comparison = check.compare(Path(os.environ["TARIFF_SOURCES_DIR"]))
    assert check.as_text(comparison) == CBO_CHECK.read_text(encoding="utf-8")


# --------------------------------------------------------------------------------------
# The demand step
# --------------------------------------------------------------------------------------


def _small(elasticity: list[float]) -> model.Flows:
    """Six flows: two industries, the first with goods 0 and 1, the second with good 2."""
    good = np.array([0, 0, 1, 1, 2, 2])
    return model.Flows(
        goods=pd.DataFrame({"good": ["a", "b", "c"]}),
        sellers=pd.DataFrame({"country": ["1", "2"]}),
        good=good,
        seller=np.array([0, 1, 0, 1, 0, 1]),
        imports=np.array([10.0, 30.0, 5.0, 5.0, 20.0, 1.0]),
        old=np.zeros(6),
        agreement=np.zeros(6, dtype=bool),
        country_exempt=np.zeros(6),
        industry=np.array([0, 0, 1]),
        elasticity=np.array(elasticity),
        growth=MappingProxyType({2024: np.ones(3), 2025: np.ones(3)}),
    )


def test_the_demand_step_equals_the_formulas_written_out():
    flows = _small([4.0, 6.0])
    price = np.array([1.25, 1.0, 1.1, 1.05, 1.5, 1.2])
    size = 0.5
    expected = np.zeros(6)
    for industry, goods in ((0, (0, 1)), (1, (2,))):
        sigma = flows.elasticity[industry] * size
        members = {good: np.flatnonzero(flows.good == good) for good in goods}
        good_price, inside = {}, {}
        for good, rows in members.items():
            share = flows.imports[rows] / flows.imports[rows].sum()
            good_price[good] = (share * price[rows] ** (1 - sigma)).sum() ** (1 / (1 - sigma))
            inside[good] = (good_price[good] / price[rows]) ** sigma
        weight = np.array([flows.imports[members[good]].sum() for good in goods])
        weight = weight / weight.sum()
        prices = np.array([good_price[good] for good in goods])
        between = sigma / model.BETWEEN_GOODS
        average = (weight * prices ** (1 - between)).sum() ** (1 / (1 - between))
        for good in goods:
            expected[members[good]] = (
                inside[good]
                * (average / good_price[good]) ** between
                * average ** (-sigma / model.BETWEEN_IMPORTS_AND_HOME)
            )
    assert flows.share_left(price, size) == pytest.approx(expected, rel=1e-12)


def test_prices_that_do_not_move_leave_imports_alone(flows):
    assert flows.share_left(np.ones(len(flows.good)), 1.0) == pytest.approx(1.0, abs=1e-9)


def test_one_price_for_everything_is_the_step_between_imports_and_home():
    """With nowhere to turn abroad, only the last step is left."""
    left = _small([4.0, 6.0]).share_left(np.full(6, 1.2), 1.0)
    assert left[:4] == pytest.approx(1.2**-2.0)
    assert left[4:] == pytest.approx(1.2**-3.0)


def test_an_elasticity_of_one_has_a_result():
    """The formulas divide by one less the elasticity."""
    left = _small([2.0, 3.0]).share_left(np.array([1.2, 1.0, 1.0, 1.0, 1.1, 1.0]), 0.5)
    assert np.isfinite(left).all()
    assert left[0] < 1 < left[1]


def test_the_response_builds_up_to_its_full_size():
    new = [model.response_size(year, begins=2026) for year in range(2026, 2040)]
    assert new[0] == pytest.approx(0.76 / 2.12, abs=1e-3)
    assert all(later >= earlier for earlier, later in pairwise(new))
    assert new[9] == new[13] == 1.0
    assert model.response_size(2025, begins=2026) == 0.0
    in_force = [model.response_size(year) for year in range(2025, 2036)]
    assert in_force[0] == pytest.approx(0.5517 / 2.0408, abs=1e-3)
    assert in_force[-1] == 1.0


def test_the_offset_is_the_joint_committees_path():
    assert model.offset_rate(2026) == pytest.approx(0.247)
    assert model.offset_rate(2035) == pytest.approx(0.241)
    assert model.offset_rate(2036) == model.offset_rate(2035)


# --------------------------------------------------------------------------------------
# Imports and rates
# --------------------------------------------------------------------------------------


def test_the_flows_are_all_of_2024s_imports(flows):
    """All but returned American goods and military goods, which CBO leaves out."""
    assert flows.imports.sum() == pytest.approx(3142.3, abs=0.1)
    assert (flows.imports * flows.old).sum() == pytest.approx(76.2, abs=0.1)
    assert (flows.imports > 0).all()
    partners = set(flows.sellers.name.to_numpy()[flows.seller[flows.agreement]])
    assert partners == {"Canada", "Mexico"}
    for country, share in (("Canada", 0.846), ("Mexico", 0.879)):
        here = flows.from_sellers(country)
        under = flows.imports[here & flows.agreement].sum() / flows.imports[here].sum()
        assert under == pytest.approx(share, abs=0.002)


def test_imports_grow_with_cbos_projection(flows):
    total = {year: flows.imports_in(year).sum() for year in (2024, 2035, 2036)}
    assert total[2035] / total[2024] == pytest.approx(1.449, abs=0.002)
    assert total[2036] / total[2035] == pytest.approx(1.035, abs=0.001)


def _rate(flows, tariff: str, section_232: str, country: str, *, agreement: bool = False, day=model.TODAY):
    """The added rates of one tariff on the goods of one class from one country."""
    here = (
        (flows.of_good("section_232") == section_232)
        & flows.from_sellers(country)
        & (flows.agreement == agreement)
    )
    assert here.any()
    return model.rates_in_force(day)[tariff][here], here


def test_a_total_rate_counts_the_regular_duty(flows):
    """A car from Germany pays 15% in all, so the tariff adds 15% less the regular 2.5%.

    A pickup already pays 25%, so it adds nothing there.
    """
    added, here = _rate(flows, "cars", "cars", "Germany")
    regular = flows.old[here]
    assert (added + regular) == pytest.approx(np.maximum(regular, 0.15), abs=1e-9)
    assert (added == 0).any()
    added, _ = _rate(flows, "cars", "cars", "China")
    assert added == pytest.approx(0.25)


def test_cars_under_the_agreement_pay_on_their_foreign_content(flows):
    assert _rate(flows, "cars", "cars", "Canada", agreement=True)[0] == pytest.approx(0.125)
    assert _rate(flows, "cars", "cars", "Mexico", agreement=True)[0] == pytest.approx(0.1625)
    assert _rate(flows, "cars", "cars", "Mexico")[0] == pytest.approx(0.25)
    assert not _rate(flows, "parts", "car_parts", "Mexico", agreement=True)[0].any()


def test_the_metals_tariffs_count_only_what_they_added(flows):
    """The tariff of 2018 that a good paid in 2024 comes off."""
    added, here = _rate(flows, "metals", "metals_core", "India")
    before = model.replaced_metals_duty()[here]
    assert (added + before) == pytest.approx(0.50)
    assert before.max() == pytest.approx(0.25)
    # A 2018 rate above the duty that was paid would take off more than there was.
    assert (before <= flows.old[here] + 1e-12).all()


def test_steps_already_set_for_later_apply_from_their_day(flows):
    for good, earlier, later in (("furniture", 0.25, 0.30), ("cabinets", 0.25, 0.50)):
        assert _rate(flows, "wood", good, "Vietnam")[0] == pytest.approx(earlier)
        new_year = _rate(flows, "wood", good, "Vietnam", day=date(2027, 1, 1))[0]
        assert new_year == pytest.approx(later)
    machinery = _rate(flows, "metals", "metals_machinery", "Germany")
    assert (machinery[0] <= 0.15 + 1e-9).all()
    later = _rate(flows, "metals", "metals_machinery", "Germany", day=date(2028, 1, 1))[0]
    assert later == pytest.approx(0.25)


def test_a_tariff_that_had_not_begun_adds_nothing():
    spring = model.rates_in_force(begun_by=date(2026, 3, 1))
    assert not spring["july_2026"].any()
    assert not spring["brazil"].any()
    assert not spring["canada"].any()
    assert spring["metals"].any()
    assert spring["trucks"].any()


def test_the_july_2026_tariffs_leave_out_goods_that_pay_another(flows):
    rates = model.rates_in_force()
    national_security = flows.of_good("section_232") != ""
    assert not rates["july_2026"][national_security].any()
    freed = model.rates_in_force(freed=("metals",))
    metals = np.char.startswith(flows.of_good("section_232").astype(str), "metals")
    assert freed["july_2026"][metals].any()
    assert not freed["july_2026"][national_security & ~metals].any()
    assert freed["july_2026"][~national_security] == pytest.approx(
        rates["july_2026"][~national_security]
    )


def test_the_duties_a_month_are_close_to_what_the_treasury_collected():
    """Customs duties before refunds were $25.6B in November 2026 (Monthly Treasury Statement).

    The plan expected 24 to 28. The tariffs with no public list of goods are not in it.
    """
    a_month = model.duties_collected(2026) / 12
    assert 24 < a_month < 28
    assert a_month == pytest.approx(25.6, rel=0.05)


def test_the_rates_announced_in_april_2025(flows):
    """Sixteen countries have the rate the executive order prints, the others the formula's."""
    table = pd.read_csv(
        model.DATA_DIR / "reciprocal_schedule.csv", comment="#", dtype={"cty_code": str}
    )
    announced = table[table.role == "external_check"].set_index("cty_code").reciprocal_rate
    assert len(announced) == 16
    rates = model.TariffChange("april_2025").rates()
    covered = flows.of_good("april_2025_exempt") != "1"
    for code, rate in announced.items():
        here = (flows.sellers.country == code).to_numpy()[flows.seller]
        assert rates[here & covered] == pytest.approx(rate), code
        assert not rates[here & ~covered].any()
    # The formula, rounded up, gives fourteen of the sixteen and is one point high for two.
    formula = table[table.role == "model_input"].set_index("cty_code").reciprocal_rate
    points = np.ceil(np.round(formula.reindex(announced.index) * 100, 3))
    above = (points - announced * 100).round(6)
    assert above[above != 0].to_dict() == {"5330": 1.0, "5650": 1.0}  # India, Philippines
    assert rates[flows.from_sellers("European Union") & covered] == pytest.approx(0.20)
    assert not rates[flows.from_sellers("Canada;Mexico")].any()


def test_a_fiscal_year_takes_part_of_the_calendar_year_before():
    change = model.TariffChange("all_imports", rate=0.01, begins=2026)
    first, second = (model.calendar_year(change, year).total() for year in (2026, 2027))
    share = model.SAME_FISCAL_YEAR
    fiscal = [model.yearly(change, year) for year in (2025, 2026, 2027)]
    assert fiscal[0].net == 0
    assert fiscal[1].owed == pytest.approx(share * first.owed)
    assert fiscal[2].owed == pytest.approx(share * second.owed + (1 - share) * first.owed)
    kept = share * second.kept * (1 - model.offset_rate(2027))
    kept += (1 - share) * first.kept * (1 - model.offset_rate(2026))
    assert fiscal[2].net == pytest.approx(kept)
    calendar = model.yearly(change, 2027, calendar=True)
    assert calendar.owed == pytest.approx(second.owed)


def test_a_breakdown_adds_up_to_the_revenue_it_splits():
    """By seller for any change, and by tariff too for tariffs in force."""
    vehicles = model.TariffChange("in_force", tariffs=("cars", "parts", "trucks"))
    two_points = model.TariffChange("all_imports", rate=0.02, on_top=True)
    for change in (vehicles, two_points):
        split = model.breakdown(change, 2026, 2028)
        net = sum(model.yearly(change, year).net for year in range(2026, 2029))
        assert split.total == pytest.approx(net, rel=1e-9)
        if change is vehicles:
            assert set(split.by_tariff) == {"cars", "parts", "trucks"}
            assert sum(split.by_tariff.values()) == pytest.approx(net, rel=1e-9)
        else:
            assert split.by_tariff == {}


def test_every_tariff_in_force_has_a_name_a_page_can_use():
    assert tuple(model.TARIFF_NAMES) == model.TARIFFS


def test_unknown_designs_and_names_are_refused():
    with pytest.raises(ValueError, match="unknown tariff design"):
        model.TariffChange("everything")
    with pytest.raises(ValueError, match="unknown tariffs"):
        model.TariffChange("in_force", tariffs=("toys",))
    with pytest.raises(ValueError, match="no country called"):
        model.load_flows().from_sellers("Atlantis")
