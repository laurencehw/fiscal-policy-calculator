"""
Who itemizes, and what the deduction for state and local taxes is worth.

The module learns from tax year 2023. These tests hold it to what it was not told:
who itemized in other years, what the Joint Committee and the Treasury say the deduction
costs, and what CBO projected for the law without the 2017 act. They are the checks of
sections 4.2 and 8 of ``planning/lanes/REVIEW_salt_method.md``. Where the method is known
to be off, a test holds the size of the gap, so that the texts that name it stay true.
"""

from __future__ import annotations

import csv
import math
from collections.abc import Callable
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import pytest
from scipy.optimize import newton, nnls
from scipy.special import ndtri
from scipy.stats import qmc

from fiscal_model.amt import load_statutory_amt_parameters
from fiscal_model.cbo_income_detail import series
from fiscal_model.cbo_tax_parameters import TaxParameterError, price_factor
from fiscal_model.receipts_timing import ITEMIZED_DEDUCTIONS
from fiscal_model.salt_itemizers import (
    FIT_PATH,
    GIFT_RULES_FROM,
    PEOPLE_PER_RETURN,
    STATUSES,
    DeductionYear,
    RestOfLaw,
    Returns,
    YearLaw,
    deduction_in,
    gift_floor_in,
    gifts_below,
    income_slices,
    income_tax,
    law_in,
    price_deduction,
    returns_of,
    returns_of_2023,
    who_itemizes,
)
from fiscal_model.tax_expenditures_core import (
    SaltCapBaseline,
    SaltCapYear,
    raised_cap_schedule,
    salt_cap_in_year,
    salt_cap_schedule,
)
from fiscal_model.validation.public_limitations import PUBLIC_LIMITATIONS
from fiscal_model.validation.scenarios import TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE
from scripts import fit_salt_itemizers
from scripts.fit_salt_itemizers import (
    EXACT_FROM,
    SPREAD_USED_FROM,
    Fit,
    IncomeClass,
    differences,
    fit_all,
    itemizers_of,
    read_classes,
    table,
)

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")

DATA = Path(__file__).resolve().parent.parent / "fiscal_model" / "data_files"
STATES_2017 = DATA / "tax_expenditures" / "soi_2017_state_itemizers.csv"

FEBRUARY_2026 = "cbo_feb_2026"
JANUARY_2025 = "cbo_jan_2025"
#: The incomes and tax parameters filed under this name are CBO's of June 2024.
JUNE_2024 = "cbo_feb_2024"

FLAT_10K = SaltCapYear(2023, 10_000.0, None)

#: Rev. Proc. 2016-55, for tax year 2017. Columns: joint, separate, head of household, single.
BRACKETS_2017 = np.array(
    [
        [0, 0, 0, 0],
        [18_650, 9_325, 13_350, 9_325],
        [75_900, 37_950, 50_800, 37_950],
        [153_100, 76_550, 131_200, 91_900],
        [233_350, 116_675, 212_500, 191_650],
        [416_700, 208_350, 416_700, 416_700],
        [470_700, 235_350, 444_550, 418_400],
    ],
    dtype=float,
)
LIMITS_START_2017 = np.array([313_800.0, 156_900.0, 287_650.0, 261_500.0])
LAW_OF_2017 = YearLaw(
    rates=(0.10, 0.15, 0.25, 0.28, 0.33, 0.35, 0.396),
    brackets=BRACKETS_2017,
    standard_deduction=np.array([12_700.0, 6_350.0, 9_350.0, 6_350.0]),
    # $1,250 for a married person and $1,550 for others, against $1,500 and $1,850 in 2023.
    age_amount_growth=np.array([1_250 / 1_500, 1_250 / 1_500, 1_550 / 1_850, 1_550 / 1_850]),
    gains_brackets=BRACKETS_2017[[2, 6]],
    amt_exemption=np.array([84_500.0, 42_250.0, 54_300.0, 54_300.0]),
    amt_phaseout_floor=np.array([160_900.0, 80_450.0, 120_700.0, 120_700.0]),
    amt_upper_floor=np.array([187_800.0, 93_900.0, 187_800.0, 187_800.0]),
    amt_phaseout_rate=0.25,
    business_deduction=False,
    top_bracket_limit=False,
    gift_floor=0.0,
    gift_limit=np.zeros(4),
    exemption=4_050.0,
    exemption_phaseout_floor=LIMITS_START_2017,
    itemized_limit_floor=LIMITS_START_2017,
)


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(line for line in fh if not line.startswith("#")))


def _table_1_1(year: int) -> tuple[float, float]:
    """``(returns, adjusted gross income in dollars)`` of all returns, IRS Table 1.1."""
    path = DATA / "irs_soi" / f"table_1_1_{year}.csv"
    with path.open(encoding="utf-8-sig", newline="") as fh:
        total = next(row for row in csv.reader(fh) if row[0].strip() == "All returns" and row[1])
    return float(total[1]), 1e3 * float(total[3])


def _in_past_year(
    law: YearLaw, cap: SaltCapYear | None, returns: float, income: float
) -> DeductionYear:
    """The deduction with a past year's own returns and income, which the IRS published."""
    returns_2023, income_2023 = _table_1_1(2023)
    who = returns_of_2023()
    then = replace(
        who,
        count=who.count * returns / returns_2023,
        income=who.income * (income / returns) / (income_2023 / returns_2023),
    )
    return price_deduction(law, then, cap)


def _today(year: int) -> DeductionYear:
    return deduction_in(year, salt_cap_in_year(SaltCapBaseline.CURRENT_LAW, year))


def _if_the_2017_law_had_ended(year: int, edition: str) -> DeductionYear:
    cap = salt_cap_in_year(SaltCapBaseline.LAPSED_CAP, year)
    return deduction_in(year, cap, edition, RestOfLaw.ACT_OF_2017_ENDS)


# ---------------------------------------------------------------------------
# The fit to 2023
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def classes() -> list[IncomeClass]:
    return read_classes()


@pytest.fixture(scope="module")
def fits_on_file() -> list[Fit]:
    rows = _rows(FIT_PATH)
    size = len(STATUSES)
    return [
        Fit(
            taxes_center=float(group[0]["taxes_center"]),
            taxes_spread=float(group[0]["taxes_spread"]),
            others={
                row["status"]: (float(row["others_center"]), float(row["others_spread"]))
                for row in group
            },
        )
        for group in (rows[i : i + size] for i in range(0, len(rows), size))
    ]


def test_the_file_gives_the_irs_figures_back(classes, fits_on_file):
    assert len(classes) == len(fits_on_file) == 15
    for income_class, fit in zip(classes, fits_on_file, strict=True):
        by_status = {status: itemizers_of(income_class, status, fit) for status in STATUSES}
        close = pytest.approx if income_class.floor >= EXACT_FROM else _within_9_percent
        for status, (returns, _, allowed, others) in by_status.items():
            published = income_class.table_1_2[status]
            assert returns == close(published["itemizing"], rel=1e-5)
            assert allowed + others == close(published["itemized"], rel=1e-5)
        assert sum(row[1] for row in by_status.values()) == close(
            income_class.taxes_paid, rel=1e-5
        )
        # Above $1.5 million the taxes allowed are left out of the fit.
        allowed = sum(row[2] for row in by_status.values())
        if income_class.floor < SPREAD_USED_FROM:
            assert allowed == close(income_class.taxes_allowed, rel=1e-5)
        else:
            assert allowed == pytest.approx(income_class.taxes_allowed, rel=0.02)


def _within_9_percent(published: float, rel: float):
    return pytest.approx(published, rel=0.09)


def test_a_new_fit_gives_the_file(classes):
    assert differences(table(classes, fit_all(classes)), FIT_PATH) == []


@pytest.mark.parametrize("first_spread", [1.25, 2.0, 3.0])
def test_the_search_does_not_depend_on_where_it_starts(classes, fits_on_file, monkeypatch, first_spread):
    """The $1 million class has a wrong place to stop, and the start has to be well away from it."""
    monkeypatch.setattr(fit_salt_itemizers, "FIRST_SPREAD", first_spread)
    million = next(i for i, c in enumerate(classes) if c.floor == fit_salt_itemizers.SPREAD_FROM)
    fit = fit_salt_itemizers.fit_class(classes[million])
    assert fit.taxes_spread == pytest.approx(fits_on_file[million].taxes_spread, abs=1e-6)


def test_the_module_counts_2023_as_the_irs_did(classes):
    """The module cuts incomes and taxes more finely than the fit, and lands on the same totals."""
    law = law_in(2023, FEBRUARY_2026, RestOfLaw.TODAY)
    ours = price_deduction(law, returns_of_2023(), FLAT_10K)
    itemizers = sum(c.table_1_2["all"]["itemizing"] for c in classes)
    itemized = sum(c.table_1_2["all"]["itemized"] for c in classes)
    assert ours.itemizers == pytest.approx(itemizers / 1e6, rel=0.002)
    assert ours.taxes_paid == pytest.approx(sum(c.taxes_paid for c in classes) / 1e9, rel=0.005)
    assert ours.taxes_allowed + ours.other_deductions == pytest.approx(itemized / 1e9, rel=0.005)


def test_people_per_return_come_from_the_2017_table():
    """Dependents by state and class, explained by joint returns, heads of household and others."""
    counts, dependents = [], []
    for row in _rows(STATES_2017):
        returns = float(row["returns"])
        if row["state"] == "US" or float(row["agi_lower"] or 0) < 25_000 or not returns:
            continue
        joint, head = float(row["joint_returns"]), float(row["head_of_household_returns"])
        weight = 1.0 / math.sqrt(returns)
        counts.append([weight * joint, weight * head, weight * max(returns - joint - head, 0.0)])
        dependents.append(weight * float(row["dependents"]))
    joint, head, other = nnls(np.array(counts), np.array(dependents))[0]
    assert [2 + joint, 1 + other, 1 + head, 1 + other] == pytest.approx(
        PEOPLE_PER_RETURN, abs=0.005
    )


def test_slices_of_a_class_average_to_its_own_mean():
    for floor, ceiling, mean in (
        (200_000.0, 500_000.0, 288_000.0),
        (10_000_000.0, math.inf, 27_000_000.0),
    ):
        slices = income_slices(floor, ceiling, mean, 24)
        assert slices.mean() == pytest.approx(mean)
        assert (np.diff(slices) > 0).all()
        assert floor < slices[0] and slices[-1] < ceiling


# ---------------------------------------------------------------------------
# Who itemized in other years
# ---------------------------------------------------------------------------


def test_it_finds_who_itemized_in_2017():
    """2017 is the last year without a cap, and the module has seen only 2023."""
    nation = [row for row in _rows(STATES_2017) if row["state"] == "US"]
    published = {
        name: sum(float(row[name]) for row in nation)
        for name in ("returns", "agi", "itemizing_returns", "taxes_paid", "amt")
    }
    ours = _in_past_year(LAW_OF_2017, None, published["returns"], 1e3 * published["agi"])

    assert published["itemizing_returns"] / 1e6 == pytest.approx(47.1, abs=0.05)
    assert ours.itemizers == pytest.approx(47.4, abs=0.05)
    assert published["taxes_paid"] / 1e6 == pytest.approx(624, abs=0.5)
    assert ours.taxes_paid == pytest.approx(617, abs=0.5)
    # The AMT is a fifth too small.
    assert published["amt"] / 1e6 == pytest.approx(36.6, abs=0.05)
    assert ours.amt == pytest.approx(29.1, abs=0.05)
    # The Joint Committee has $101 billion for fiscal year 2017 (JCX-34-18, in CRS R46246).
    assert ours.cost == pytest.approx(91.9, abs=0.05)


@pytest.mark.parametrize(
    ("year", "ours", "irs"),
    [
        # Publication 1304 for tax year 2015, Figure C: 44,567 thousand.
        # https://www.irs.gov/pub/irs-soi/15inintaxreturns.pdf
        (2015, 43.8, 44.567),
        # Publication 1304 for tax year 2021, Table A.
        # https://www.irs.gov/pub/irs-prior/p1304--2024.pdf
        (2021, 17.6, 14.843),
        # Publication 1304 for tax year 2022, Table A.
        # https://www.irs.gov/pub/irs-pdf/p1304.pdf
        (2022, 16.4, 15.291),
    ],
)
def test_itemizers_of_other_years(year, ours, irs):
    if year == 2015:
        # Rev. Proc. 2014-61. The amounts for age were the same as in 2017.
        law = replace(
            LAW_OF_2017, standard_deduction=np.array([12_600.0, 6_300.0, 9_250.0, 6_300.0])
        )
        found = _in_past_year(law, None, 150_493_263, 10_210_310e6)
    else:
        found = _in_past_year(law_in(year, JUNE_2024, RestOfLaw.TODAY), FLAT_10K, *_table_1_1(year))
    assert found.itemizers == pytest.approx(ours, abs=0.05)
    assert found.itemizers == pytest.approx(irs, rel=0.20)


# ---------------------------------------------------------------------------
# What others say about the deduction
# ---------------------------------------------------------------------------


def _by_fiscal_year(cost: Callable[[int], float], first: int, last: int) -> list[float]:
    """The costs of tax years as the scores count them, with a share of each a year later.

    Until 2027-01-01 these tests moved a quarter of it. I found no document for that quarter.
    """
    own = ITEMIZED_DEDUCTIONS.share
    return [(1 - own) * cost(year - 1) + own * cost(year) for year in range(first, last + 1)]


def test_the_cost_of_todays_deduction_is_under_the_joint_committees():
    """JCX-56-26, Table 1, p. 33: nonbusiness state and local taxes, fiscal years 2026-2030.

    It was 3.4% under while the calculator left out the two rules on gifts, 15.6% under until the
    returns had CBO's incomes of each year, and 20.7% under while a quarter of each tax year came a
    year later. The record of the comparison for ending the deduction quotes the list and the gap.
    """
    joint_committee = [59.1, 60.6, 62.5, 64.7, 33.9]
    ours = _by_fiscal_year(lambda year: _today(year).cost, 2026, 2030)
    assert sum(ours) == pytest.approx(227.6, abs=0.05)
    under = 1 - sum(ours) / sum(joint_committee)
    assert under == pytest.approx(0.189, abs=0.0005)
    record = TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE["salt_deduction_repeal_current_law"]
    told = " ".join(record["limitations"])
    assert f"${sum(joint_committee[1:]):.1f}B for fiscal 2027 to 2030 alone" in told
    assert f"{under:.0%} under that list for fiscal 2026 to 2030" in told
    gaps = [mine / theirs - 1 for mine, theirs in zip(ours, joint_committee, strict=True)]
    assert gaps == pytest.approx([-0.18, -0.21, -0.21, -0.22, -0.08], abs=0.006)


def test_the_cost_after_2030_is_under_treasurys_and_grows_more_slowly():
    """Tax Expenditures, fiscal year 2027, Table 1, footnote 5: both rows repealed at once.

    https://home.treasury.gov/system/files/131/Tax-Expenditures-FY2027.xlsx
    """
    treasury = [21.39, 23.73, 24.84, 26.02, 27.13]
    ours = _by_fiscal_year(lambda year: _today(year).cost, 2031, 2035)
    assert sum(ours) == pytest.approx(94.05, abs=0.05)
    assert sum(ours) / sum(treasury) - 1 == pytest.approx(-0.236, abs=0.0005)
    assert ours[0] / treasury[0] - 1 == pytest.approx(-0.164, abs=0.0005)
    assert ours[-1] / treasury[-1] - 1 == pytest.approx(-0.270, abs=0.0006)


def test_the_cost_if_the_2017_law_had_ended_is_under_the_joint_committees():
    """JCX-48-24 (December 2024), Table 1, p. 31, fiscal years 2026-2028.

    https://www.jct.gov/publications/2024/jcx-48-24/
    """
    joint_committee = [144.7, 197.1, 208.5]
    ours = _by_fiscal_year(
        lambda year: _if_the_2017_law_had_ended(year, JUNE_2024).cost, 2026, 2028
    )
    assert sum(ours) == pytest.approx(447.8, abs=0.06)
    assert sum(ours) / sum(joint_committee) - 1 == pytest.approx(-0.186, abs=0.0005)


def test_itemizers_on_todays_law_beside_cbos():
    """Close to CBO's count until 2029, and far below it once the cap is $10,000 again."""
    cbo = series(FEBRUARY_2026, "rev_iit_returns_itemized")
    ours = {year: _today(year).itemizers for year in (2026, 2028, 2030, 2035)}
    assert ours == pytest.approx({2026: 21.0, 2028: 21.6, 2030: 12.3, 2035: 13.3}, abs=0.06)
    assert {year: cbo[year] for year in ours} == pytest.approx(
        {2026: 21.9, 2028: 26.0, 2030: 22.6, 2035: 28.0}, abs=0.06
    )


def test_how_much_larger_the_pages_would_be_on_cbos_itemized_deductions():
    """The pages say it: about 5% for ending the cap, and 19% for keeping the raised one and for
    ending the deduction.

    CBO expects people to itemize more than this method does after 2029. Here everybody's
    other deductions are scaled, year by year, until all deductions grow as CBO projects.
    No score is made this way.
    """
    cbo = series(FEBRUARY_2026, "rev_iit_itemized_deductions")

    def scaled(year: int, cap: SaltCapYear | None, scale: float) -> DeductionYear:
        law = law_in(year, FEBRUARY_2026, RestOfLaw.TODAY)
        return price_deduction(law, returns_of(FEBRUARY_2026, year), cap, others_factor=scale)

    def deducted(result: DeductionYear) -> float:
        return result.taxes_allowed + result.other_deductions

    in_2023 = deducted(scaled(2023, FLAT_10K, 1.0))

    def above_cbo(scale: float, year: int) -> float:
        today = scaled(year, salt_cap_schedule(year), scale)
        return deducted(today) / in_2023 - cbo[year] / cbo[2023]

    page = {"ended": 0.0, "kept": 0.0, "no deduction": 0.0}
    on_cbos_deductions = dict(page)
    for year in range(2026, 2036):
        today = salt_cap_schedule(year)
        scale = newton(above_cbo, 1.0, args=(year,), x1=1.1, tol=1e-3)
        today_scaled = scaled(year, today, scale).cost
        page["no deduction"] += deduction_in(year, today).cost
        on_cbos_deductions["no deduction"] += today_scaled
        for name, cap in (("ended", None), ("kept", raised_cap_schedule(year))):
            page[name] += deduction_in(year, cap).cost - deduction_in(year, today).cost
            on_cbos_deductions[name] += scaled(year, cap, scale).cost - today_scaled

    larger = {name: on_cbos_deductions[name] / page[name] - 1 for name in page}
    assert larger == pytest.approx(
        {"ended": 0.047, "kept": 0.191, "no deduction": 0.191}, abs=0.001
    )
    for preset_id, name in (
        ("salt-cap-repeal", "ended"),
        ("salt-cap-40k-permanent", "kept"),
        ("salt-deduction-eliminate", "no deduction"),
    ):
        text = " ".join(PUBLIC_LIMITATIONS[preset_id])
        assert f"this score would be about {100 * larger[name]:.0f}% larger" in text


@pytest.mark.parametrize(
    ("edition", "itemizers", "itemized", "amt"),
    [
        # Ours, then CBO's, for 2026.
        (JUNE_2024, (56.4, 57.8), (1_993, 2_431), (49.0, 83.0)),
        (JANUARY_2025, (59.7, 56.2), (2_097, 2_353), (52.3, 76.0)),
    ],
)
def test_2026_if_the_2017_law_had_ended(edition, itemizers, itemized, amt):
    ours = _if_the_2017_law_had_ended(2026, edition)
    cbo = {
        name: series(edition, f"rev_iit_{name}")[2026]
        for name in ("returns_itemized", "itemized_deductions", "tax_amt")
    }
    assert (ours.itemizers, cbo["returns_itemized"]) == pytest.approx(itemizers, abs=0.05)
    deducted = ours.taxes_allowed + ours.other_deductions
    assert (deducted, cbo["itemized_deductions"]) == pytest.approx(itemized, abs=0.6)
    assert (ours.amt, cbo["tax_amt"]) == pytest.approx(amt, abs=0.05)


# ---------------------------------------------------------------------------
# The arithmetic
# ---------------------------------------------------------------------------


def _one_return(
    status: str, income: float, *, gains: float = 0.0, people: float = 1.0, gifts: float = 0.0
) -> Returns:
    """A single return, on the axes that the module uses. It surely gives ``gifts``, if any."""

    def each(value: float) -> np.ndarray:
        return np.full((1, 1, 1, 1), value)

    return Returns(
        status=np.array([STATUSES.index(status)]),
        count=each(1.0),
        income=each(income),
        people=each(people),
        age_amount=each(0.0),
        gains_share=each(gains / income),
        business_share=each(0.0),
        taxes_center=each(0.0),
        taxes_spread=each(1.0),
        others_center=each(0.0),
        others_spread=each(1.0),
        gift_chance=each(1.0 if gifts else 0.0),
        gift_share=each((gifts or 1.0) / income),
    )


def _tax(law: YearLaw, who: Returns, taxes: float, others: float) -> tuple[float, float]:
    tax, amt = income_tax(
        law.of(who.status), who, who.income, taxes=taxes, others=np.full((1, 1, 1, 1), others)
    )
    return float(tax.squeeze()), float(amt.squeeze())


def test_tax_with_the_standard_deduction():
    """A single person with $100,000 in 2023."""
    law = law_in(2023, FEBRUARY_2026, RestOfLaw.TODAY)
    by_hand = 0.10 * 11_000 + 0.12 * (44_725 - 11_000) + 0.22 * (100_000 - 13_850 - 44_725)
    # $10,000 of deductions is less than the standard deduction.
    assert _tax(law, _one_return("single", 100_000), 6_000, 4_000) == pytest.approx((by_hand, 0))


def test_gains_sit_on_top_of_other_income():
    """A couple with $400,000 and gains of $200,000 in 2023, who deduct $50,000."""
    law = law_in(2023, FEBRUARY_2026, RestOfLaw.TODAY)
    ordinary = (
        0.10 * 22_000
        + 0.12 * (89_450 - 22_000)
        + 0.22 * (190_750 - 89_450)
        + 0.24 * (350_000 - 190_750)
    )
    who = _one_return("joint", 600_000, gains=200_000)
    assert _tax(law, who, 10_000, 40_000) == pytest.approx((ordinary + 0.15 * 200_000, 0))


def test_the_amt_takes_back_part_of_the_deduction():
    """A couple with two children and $300,000 in 2017, who deduct $40,000 of taxes."""
    who = _one_return("joint", 300_000, people=4)
    regular = (
        0.10 * 18_650
        + 0.15 * (75_900 - 18_650)
        + 0.25 * (153_100 - 75_900)
        + 0.28 * (300_000 - 60_000 - 4 * 4_050 - 153_100)
    )
    # Income less the $20,000 of other deductions, less what is left of the exemption.
    base = 280_000 - (84_500 - 0.25 * (280_000 - 160_900))
    tentative = 0.26 * 187_800 + 0.28 * (base - 187_800)
    assert _tax(LAW_OF_2017, who, 40_000, 20_000) == pytest.approx((tentative, tentative - regular))


def test_the_older_laws_limits_at_high_incomes():
    """Exemptions are gone at $436,300, and 3% of income above $313,800 comes off deductions."""
    who = _one_return("joint", 436_300, people=4)
    itemized = 100_000 - 0.03 * (436_300 - 313_800)
    regular = (
        0.10 * 18_650
        + 0.15 * (75_900 - 18_650)
        + 0.25 * (153_100 - 75_900)
        + 0.28 * (233_350 - 153_100)
        + 0.33 * (436_300 - itemized - 233_350)
    )
    tax, amt = _tax(LAW_OF_2017, who, 0, 100_000)
    assert tax - amt == pytest.approx(regular)


def test_from_2026_a_deduction_saves_35_cents_in_the_top_bracket():
    """Two thirty-sevenths come off, so 37 cents on the dollar become 35."""
    law = law_in(2026, FEBRUARY_2026, RestOfLaw.TODAY)
    who = _one_return("single", 1_000_000)
    itemizes, _ = _tax(law, who, 10_000, 100_000)
    does_not, _ = _tax(law, who, 0, 0)
    assert does_not - itemizes == pytest.approx(0.35 * 110_000 - 0.37 * 16_100)


@pytest.mark.parametrize(
    ("edition", "law"),
    [(FEBRUARY_2026, RestOfLaw.TODAY), (JANUARY_2025, RestOfLaw.ACT_OF_2017_ENDS)],
)
def test_the_integration_agrees_with_a_simulation(edition, law):
    """The module integrates over taxes and other deductions. Drawing both gives the same.

    It also gives every return of a group the group's average gifts under the floor. Here each
    return draws gifts of its own.
    """
    cap = salt_cap_schedule(2026) if law is RestOfLaw.TODAY else None
    who = returns_of(edition, 2026)
    rules = law_in(2026, edition, law).of(who.status)
    income = who.income
    slices, draws = income.shape[1], 1_024
    ranks = qmc.Halton(4, scramble=False).random(1 + slices * draws)[1:]
    taxes_draw, others_draw, gifts_draw = ndtri(ranks[:, :3]).T.reshape(3, 1, slices, draws, 1)
    paid = income * np.exp(who.taxes_center + who.taxes_spread * taxes_draw)
    allowed = paid if cap is None else np.minimum(paid, cap.caps_at(income, who.is_separate))
    spread = who.others_spread
    gives = ranks[:, 3].reshape(1, slices, draws, 1) < who.gift_chance
    gifts = gives * who.gift_share * income * np.exp(spread * gifts_draw - spread**2 / 2)
    others = income * np.exp(who.others_center + spread * others_draw)
    others = np.maximum(others - np.minimum(gifts, rules.gift_floor * income), 0.0)
    beside = np.minimum(gifts, rules.gift_limit)
    with_taxes, amt = income_tax(
        rules, who, income, taxes=allowed, others=others, beside_standard=beside
    )
    without_taxes, _ = income_tax(
        rules, who, income, taxes=0.0, others=others, beside_standard=beside
    )
    standard = rules.standard_deduction + who.age_amount * rules.age_amount_growth + beside
    itemizes = others + allowed > standard
    each = who.count / slices / draws

    ours = deduction_in(2026, cap, edition, law)
    drawn = DeductionYear(
        cost=(each * (without_taxes - with_taxes)).sum() / 1e9,
        itemizers=(each * itemizes).sum() / 1e6,
        taxes_paid=(each * itemizes * paid).sum() / 1e9,
        taxes_allowed=(each * itemizes * allowed).sum() / 1e9,
        other_deductions=(each * itemizes * others).sum() / 1e9,
        amt=(each * amt).sum() / 1e9,
        amt_returns=(each * (amt > 1.0)).sum() / 1e6,
    )
    assert asdict(ours) == pytest.approx(asdict(drawn), rel=0.02, abs=0.01)


def test_a_higher_cap_costs_more_and_brings_in_itemizers():
    none, flat, raised, lifted = (
        deduction_in(2026, cap)
        for cap in (SaltCapYear(2026, 0.0, None), FLAT_10K, salt_cap_schedule(2026), None)
    )
    assert none.cost == pytest.approx(0.0, abs=1e-9)
    assert 0 < flat.cost < raised.cost < lifted.cost
    assert none.itemizers < flat.itemizers < raised.itemizers < lifted.itemizers


# ---------------------------------------------------------------------------
# The two rules on gifts
# ---------------------------------------------------------------------------


def test_the_gifts_of_2023_are_the_irs_total(classes):
    """Who gives and how much is filed by income class. The itemizers are the module's own."""
    who = returns_of_2023()
    law = law_in(2023, FEBRUARY_2026, RestOfLaw.TODAY).of(who.status)
    laid_out = who_itemizes(law, who, who.income, FLAT_10K)
    itemizers = laid_out.returns * (1.0 - laid_out.take_standard)
    ours = {
        "givers": (itemizers * who.gift_chance).sum() / 1e6,
        "gifts": (itemizers * gifts_below(who, who.income, 1e15)).sum() / 1e9,
    }
    irs = _table_2_1_gifts(from_income=classes[0].floor)
    assert irs == pytest.approx({"givers": 11.6, "gifts": 211.7}, abs=0.05)
    assert ours == pytest.approx(irs, rel=0.02)


def _table_2_1_gifts(from_income: float) -> dict[str, float]:
    """Returns that deduct gifts, in millions, and the gifts, in billions of dollars."""
    rows = [
        row
        for row in _rows(DATA / "tax_expenditures" / "soi_2023_itemized_deductions_by_agi.csv")
        if row["agi_lower"] and float(row["agi_lower"]) >= from_income
    ]
    return {
        "givers": sum(float(row["charitable_returns"]) for row in rows) / 1e6,
        "gifts": sum(float(row["charitable_amount"]) for row in rows) / 1e6,
    }


def test_gifts_below_a_line():
    """Beside a sum over many ranks of the same distribution."""
    who = _one_return("joint", 200_000, gifts=6_000)
    ranks = (np.arange(200_000) + 0.5) / 200_000
    drawn = 6_000 * np.exp(ndtri(ranks) - 0.5)
    for line in (500.0, 1_000.0, 2_000.0, 50_000.0):
        ours = float(gifts_below(who, who.income, line).squeeze())
        assert ours == pytest.approx(np.minimum(drawn, line).mean(), rel=1e-3)
    assert float(gifts_below(who, who.income, 0.0).squeeze()) == 0.0
    nobody = _one_return("joint", 200_000)
    assert float(gifts_below(nobody, nobody.income, 1_000.0).squeeze()) == 0.0


def test_a_gift_beside_the_standard_deduction_helps_only_who_takes_it():
    """A single person with $100,000 in 2026 who gives $1,000 or more."""
    law = law_in(2026, FEBRUARY_2026, RestOfLaw.TODAY)
    who = _one_return("single", 100_000)

    def tax(others: float, beside: float) -> float:
        owed, _ = income_tax(
            law.of(who.status),
            who,
            who.income,
            taxes=0.0,
            others=np.full((1, 1, 1, 1), others),
            beside_standard=beside,
        )
        return float(owed.squeeze())

    assert tax(4_000, 0) - tax(4_000, 1_000) == pytest.approx(0.22 * 1_000)
    assert tax(40_000, 0) == tax(40_000, 1_000)
    # Between the two, the larger deduction counts.
    assert tax(16_600, 1_000) == pytest.approx(tax(17_100, 0))


def test_which_laws_have_the_two_rules():
    today = law_in(GIFT_RULES_FROM, FEBRUARY_2026, RestOfLaw.TODAY)
    assert today.gift_floor == 0.005
    assert today.gift_limit.tolist() == [2_000, 1_000, 1_000, 1_000]
    for law in (
        law_in(2025, FEBRUARY_2026, RestOfLaw.TODAY),
        law_in(2026, FEBRUARY_2026, RestOfLaw.TODAY_BEFORE_GIFT_RULES),
        law_in(2026, JUNE_2024, RestOfLaw.ACT_OF_2017_STAYS),
        law_in(2026, JANUARY_2025, RestOfLaw.ACT_OF_2017_ENDS),
    ):
        assert law.gift_floor == 0.0
        assert law.gift_limit.tolist() == [0, 0, 0, 0]


def test_what_the_two_rules_take_from_the_deduction():
    """An eighth to a seventh of what it is worth, and one itemizer in eight."""
    for year in (2026, 2029, 2030, 2036):
        cap = salt_cap_schedule(year)
        without = deduction_in(year, cap, law=RestOfLaw.TODAY_BEFORE_GIFT_RULES)
        assert _today(year).cost / without.cost - 1 == pytest.approx(-0.134, abs=0.006)
        assert _today(year).itemizers / without.itemizers - 1 == pytest.approx(-0.12, abs=0.02)


def test_the_floor_alone_raises_less_once_the_cap_falls():
    raised = {
        year: gift_floor_in(year, salt_cap_schedule(year), FEBRUARY_2026)
        for year in (2025, 2026, 2029, 2030)
    }
    assert raised == pytest.approx({2025: 0.0, 2026: 7.75, 2029: 8.54, 2030: 6.64}, abs=0.005)


# ---------------------------------------------------------------------------
# The law of each year
# ---------------------------------------------------------------------------


def test_the_law_after_2025():
    today = law_in(2026, FEBRUARY_2026, RestOfLaw.TODAY)
    ended = law_in(2026, JANUARY_2025, RestOfLaw.ACT_OF_2017_ENDS)
    stayed = law_in(2026, JUNE_2024, RestOfLaw.ACT_OF_2017_STAYS)
    law_of_2025 = law_in(2025, JUNE_2024, RestOfLaw.ACT_OF_2017_STAYS)

    assert today.rates[-1] == stayed.rates[-1] == 0.37
    assert ended.rates[-1] == 0.396
    assert (today.exemption, stayed.exemption, ended.exemption) == (0.0, 0.0, 5_300.0)
    assert [law.top_bracket_limit for law in (today, stayed, ended)] == [True, False, False]
    assert [law.business_deduction for law in (today, stayed, ended)] == [True, True, False]
    # The older law's gains brackets start with its 25% and top brackets.
    assert ended.gains_brackets.tolist() == ended.brackets[[2, 6]].tolist()
    assert (stayed.gains_brackets < stayed.brackets[-1]).all()
    assert today.standard_deduction.tolist() == [32_200, 16_100, 24_150, 16_100]
    assert ended.standard_deduction.tolist() == [16_600, 8_300, 12_150, 8_300]
    # Kept as it was, the 2017 law's amounts rise with prices.
    prices = price_factor(JUNE_2024, 2025, 2026)
    assert stayed.standard_deduction == pytest.approx(prices * law_of_2025.standard_deduction)
    assert stayed.brackets == pytest.approx(prices * law_of_2025.brackets)
    # Until 2025 the three are one law.
    assert law_in(2025, JUNE_2024, RestOfLaw.ACT_OF_2017_ENDS).rates == law_of_2025.rates


def test_amt_amounts_match_the_revenue_procedures():
    """CBO's table and the hand-built law of 2017, beside the amounts the IRS published."""
    statutes = load_statutory_amt_parameters()
    for year, statute, law in (
        (2017, "pre_tcja", LAW_OF_2017),
        (2023, "tcja", law_in(2023, FEBRUARY_2026, RestOfLaw.TODAY)),
        (2025, "tcja", law_in(2025, FEBRUARY_2026, RestOfLaw.TODAY)),
        (2026, "pl119_21", law_in(2026, FEBRUARY_2026, RestOfLaw.TODAY)),
    ):
        irs = statutes[statute][year]
        single, joint, separate = irs.exemption
        assert law.amt_exemption.tolist() == [joint, separate, single, single], year
        single, joint, separate = irs.phase_out_threshold
        assert law.amt_phaseout_floor.tolist() == [joint, separate, single, single], year
        assert law.amt_phaseout_rate == irs.phase_out_rate, year


def test_a_year_outside_cbos_tables_is_refused():
    with pytest.raises(ValueError, match="does not cover 2035"):
        returns_of(JUNE_2024, 2035)
    with pytest.raises(TaxParameterError):
        law_in(2037, FEBRUARY_2026, RestOfLaw.TODAY)


# ---------------------------------------------------------------------------
# The cap
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("year", [2025, 2029, 2030])
def test_caps_for_many_returns_match_caps_one_by_one(year):
    cap = salt_cap_schedule(year)
    income = np.array([40_000.0, 240_000.0, 280_000.0, 505_000.0, 560_000.0, 2_000_000.0])
    for separate in (False, True):
        one_by_one = [cap.cap_at(value, separate) for value in income]
        assert cap.caps_at(income, separate).tolist() == pytest.approx(one_by_one)
    mixed = np.array([True, False] * 3)
    one_by_one = [cap.cap_at(value, bool(flag)) for value, flag in zip(income, mixed, strict=True)]
    assert cap.caps_at(income, mixed).tolist() == pytest.approx(one_by_one)


def test_which_cap_applies_in_each_year():
    for year in range(2023, 2037):
        assert salt_cap_in_year(SaltCapBaseline.CURRENT_LAW, year) == salt_cap_schedule(year)
        assert salt_cap_in_year(SaltCapBaseline.RAISED_CAP_PERMANENT, year) == raised_cap_schedule(
            year
        )
        flat = salt_cap_in_year(SaltCapBaseline.PERMANENT_10K, year)
        assert flat == SaltCapYear(year, 10_000.0, None)
        lapsed = salt_cap_in_year(SaltCapBaseline.LAPSED_CAP, year)
        assert lapsed == (flat if year <= 2025 else None)
