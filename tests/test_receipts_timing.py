"""When a tax year's money arrives, sales made a year early, and what the AMT takes back.

The method is in ``fiscal_model/receipts_timing.py`` and
``fiscal_model/amt_on_rate_changes.py``, and the plan with its sources in
``planning/lanes/REVIEW_income_tax_timing.md``. The figures that ``docs/METHODOLOGY.md``
prints about it are worked out again here.
"""

from __future__ import annotations

import re
from functools import cache
from itertools import pairwise
from pathlib import Path

import numpy as np
import pytest

from api import _build_preset_policy
from fiscal_model import FiscalPolicyScorer, PolicyType, TaxPolicy
from fiscal_model import receipts_timing as timing
from fiscal_model.edition import current_edition, on_edition
from fiscal_model.policies_core import CapitalGainsPolicy
from fiscal_model.preset_ids import label_for_preset_id
from fiscal_model.receipts_timing import (
    CHILD_CREDIT,
    GAINS,
    GAINS_AT_DEATH,
    ITEMIZED_DEDUCTIONS,
    MINIMUM_TAX,
    PAID_MONTHLY,
    RATES,
    REFUNDED_CREDIT,
    EarlySales,
    TaxYears,
    TimedPart,
    into_fiscal_years,
    is_on_gains,
)
from fiscal_model.validation import cached_default_scorecard, core
from fiscal_model.validation.benchmark_sources import source_for
from fiscal_model.validation.blind_cbo2027 import RETIRED_FROM_BLIND, blind_cases
from fiscal_model.validation.cbo_scores import KNOWN_SCORES
from fiscal_model.validation.preregistered import NO_EARLY_SALES
from fiscal_model.validation.public_limitations import public_limitations_for
from fiscal_model.validation.scenarios import on_calendar_years

ROOT = Path(__file__).resolve().parents[1]
METHODS = " ".join((ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8").split())

#: Every page whose score is worked out by tax year.
BY_TAX_YEAR = (
    "across-the-board-rate-cut-5pp",
    "american-family-act-child-credit",
    "amt-extend-tcja-relief",
    "amt-repeal-individual",
    "car-loan-interest-deduction-permanent",
    "charitable-deduction-cap",
    "ctc-expansion-2021",
    "ctc-extension",
    "eitc-childless-expansion",
    "keep-your-pay-act",
    "medicare-surcharge-2pp",
    "middle-class-rate-cut-2pp",
    "millionaire-surtax-5pp",
    "millionaires-surtax-act",
    "overtime-deduction-permanent",
    "salt-cap-40k-permanent",
    "salt-cap-repeal",
    "senior-deduction-permanent",
    "step-up-basis-eliminate",
    "tcja-full-extension",
    "tcja-rates-only",
    "tips-deduction-permanent",
    "top-rate-39-6",
    "top-rate-45",
    "ultra-millionaire-surtax-3pp",
    "working-americans-surtax",
    "working-americans-tax-cut",
)
#: What else a tax year's money can do: these answer in fiscal years by themselves.
IN_FISCAL_YEARS = ("corporate-28pct",)


def _page(preset_id: str):
    """The policy and the result of a page, on FY2026-2035."""
    return _page_on(preset_id, current_edition())


@cache
def _page_on(preset_id: str, edition: str):
    with on_edition(edition):
        policy, real_data = _build_preset_policy(label_for_preset_id(preset_id), start_year=2026)
        scorer = FiscalPolicyScorer(start_year=2026, use_real_data=real_data)
        return policy, scorer, scorer.score_policy(policy, dynamic=False)


def _one_point(threshold: float, start_year: int = 2026) -> TaxPolicy:
    return TaxPolicy(
        name="one point",
        description="one more point above a threshold",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.01,
        affected_income_threshold=threshold,
        start_year=start_year,
    )


# --- the source tables ---------------------------------------------------------------


def test_each_row_of_the_joint_committees_table_adds_up_to_its_total():
    for row in timing._table("jcx_67_17_rows.csv"):
        years = sum(value for value in timing._amounts(row["row"]).values())
        assert years == pytest.approx(float(row["total"]), abs=0.101), row["row"]


def test_the_shares_come_out_of_the_tables_as_the_methods_document_prints_them():
    # Three rows change what everybody has withheld, and they give the same share.
    assert {timing.share_in_own_year(row) for row in ("A.1", "A.2", "A.3")} == {0.70}
    printed = {
        "Rates, brackets, the standard deduction": RATES,
        "Itemized deductions": ITEMIZED_DEDUCTIONS,
        "A child credit claimed on the return": CHILD_CREDIT,
        "The individual AMT": MINIMUM_TAX,
        "Capital gains and dividends": GAINS,
        "Credits that are mostly refunded": REFUNDED_CREDIT,
        "Gains taxed at death": GAINS_AT_DEATH,
        "A credit paid every month from January": PAID_MONTHLY,
    }
    for name, arrival in printed.items():
        row = re.search(rf"\| {name}[^|]*\| (\d+)%", METHODS)
        assert row, name
        assert int(row[1]) == round(100 * arrival.share), name
    assert "30%, and 10% in the first year of a change" in METHODS
    assert MINIMUM_TAX.first == pytest.approx(0.10)


def test_the_share_for_gains_follows_the_budget_offices_receipts():
    """With 45% the taxes of 1990 to 2005 give each year's receipts within $6B, and $3B on average."""
    rows = timing._table("cbo_2006_gains.csv")
    owed = [float(row["liabilities"]) for row in rows]
    paid = [float(row["receipts"]) for row in rows]
    worked_out = [
        GAINS.share * now + (1 - GAINS.share) * before
        for before, now in pairwise(owed)
    ]
    misses = [abs(ours - theirs) for ours, theirs in zip(worked_out, paid[1:], strict=True)]
    assert max(misses) < 6
    assert sum(misses) / len(misses) < 3


# --- from tax years to fiscal years ----------------------------------------------------


def test_a_change_that_starts_with_the_window_loses_part_of_its_last_year():
    owed = [100.0, 110.0, 120.0]
    static, response = into_fiscal_years([(TimedPart(RATES, tax, -0.1 * tax),) for tax in owed])
    assert static == pytest.approx([70, 0.7 * 110 + 30, 0.7 * 120 + 33])
    assert static.sum() == pytest.approx(sum(owed) - 0.3 * owed[-1])
    assert response == pytest.approx(-0.1 * static)


def test_a_law_that_goes_on_brings_the_rest_of_the_year_before_the_window():
    parts = [(TimedPart(CHILD_CREDIT, tax, 0.0),) for tax in (50.0, 50.0, 60.0)]
    new, _ = into_fiscal_years(parts)
    extended, _ = into_fiscal_years(parts, in_force_before=True)
    assert new[0] == pytest.approx(0.47 * 50)
    assert extended[0] == pytest.approx(50)
    assert extended[1:] == pytest.approx(new[1:])


def test_a_change_that_starts_later_has_nothing_before_it():
    parts: list[tuple[TimedPart, ...]] = [(), (), (TimedPart(MINIMUM_TAX, 80.0, 0.0),)]
    parts.append((TimedPart(MINIMUM_TAX, 80.0, 0.0),))
    static, _ = into_fiscal_years(parts)
    # The first year of a change to the AMT brings 10%, and the ones after it 30%.
    assert static == pytest.approx([0, 0, 8, 0.3 * 80 + 0.9 * 80])


def test_a_published_cost_for_a_fiscal_year_is_cut_in_the_first_year_only():
    part = TimedPart(ITEMIZED_DEDUCTIONS, 40.0, -4.0, by_fiscal_year=True)
    static, response = into_fiscal_years([(part,), (part,), (part,)])
    assert static == pytest.approx([24, 40, 40])
    assert response == pytest.approx([-2.4, -4, -4])


def test_the_tax_on_early_sales_comes_a_year_before_the_change_and_in_its_first_year():
    assert EarlySales(start=2, tax=10).by_fiscal_year(4) == pytest.approx([0, 4.5, 5.5, 0])
    # The sales before the first scored year bring their late share only.
    assert EarlySales(start=0, tax=10).by_fiscal_year(4) == pytest.approx([5.5, 0, 0, 0])


def _made_up_years(early: EarlySales | None) -> TaxYears:
    parts = [
        (TimedPart(RATES, 6.0, -1.0), TimedPart(GAINS, 4.0, -2.0)),
        (TimedPart(RATES, 9.0, -1.5), TimedPart(GAINS, 6.0, -1.0)),
    ]
    static = np.array([sum(part.static for part in year) for year in parts])
    response = np.array([sum(part.response for part in year) for year in parts])
    return TaxYears(static, response, parts, in_force_before=False, early_sales=early)


def test_early_sales_belong_to_the_response_of_gains():
    without, with_early = _made_up_years(None), _made_up_years(EarlySales(0, 2.0))
    assert with_early.tax_on_early_sales() == pytest.approx(1.1)
    assert without.tax_on_early_sales() == 0
    for wanted, difference in (
        (lambda part: True, [-1.1, 0]),
        (is_on_gains, [-1.1, 0]),
        (lambda part: not is_on_gains(part), [0, 0]),
    ):
        static, response = without.fiscal_years(wanted)
        static_with, response_with = with_early.fiscal_years(wanted)
        assert static_with == pytest.approx(static)
        assert response_with - response == pytest.approx(difference)


def test_scaling_a_score_scales_each_tax_year_and_the_early_sales():
    years = _made_up_years(EarlySales(1, 2.0))
    twice_then_half = years.scaled(np.array([2.0, 0.5]))
    assert twice_then_half.static == pytest.approx([20, 7.5])
    assert twice_then_half.early_sales == EarlySales(1, 1.0)
    # 2027 brings the late share of 2026 at its own factor.
    static, _ = twice_then_half.fiscal_years(is_on_gains)
    assert static == pytest.approx([0.45 * 8, 0.45 * 3 + 0.55 * 8])


# --- the pages -------------------------------------------------------------------------


@pytest.mark.parametrize("preset_id", BY_TAX_YEAR)
def test_a_pages_parts_add_up_to_its_tax_years_and_its_score(preset_id):
    _, _, result = _page(preset_id)
    years = result.tax_years
    for index, parts in enumerate(years.parts):
        assert sum(part.static for part in parts) == pytest.approx(years.static[index])
        assert sum(part.response for part in parts) == pytest.approx(years.response[index])
    static, response = years.fiscal_years()
    assert result.final_deficit_effect == pytest.approx(response - static)
    if years.in_force_before:
        return
    # What a part brings after the tenth fiscal year is missing from its sum. The total can hide
    # that: the American Family Act ends today's credit and pays a new one, and the two late
    # shares are about as large.
    for which in range(max(len(parts) for parts in years.parts)):
        alone = [parts[which : which + 1] for parts in years.parts]
        whole = sum(part.static for parts in alone for part in parts)
        arrived = timing.into_fiscal_years(alone)[0].sum()
        if whole == 0 or all(part.arrival.share == 1 for parts in alone for part in parts):
            assert arrived == pytest.approx(whole)
        else:
            assert abs(arrived) < abs(whole)


@pytest.mark.parametrize("preset_id", IN_FISCAL_YEARS)
def test_methods_with_a_timing_of_their_own_skip_the_step(preset_id):
    assert _page(preset_id)[2].tax_years is None


def test_the_response_of_ordinary_income_is_what_the_document_prints():
    """The table under "Elasticity of Taxable Income (ETI)", for tax years 2026 to 2035."""
    scorer = FiscalPolicyScorer(start_year=2026)
    for threshold, name in (
        (0, "$0"),
        (50_000, "$50,000"),
        (200_000, "$200,000"),
        (400_000, "$400,000"),
        (1_000_000, "$1,000,000"),
    ):
        years = scorer.score_policy(_one_point(threshold), dynamic=False).tax_years
        taken = 100 * float(years.response.sum() / years.static.sum())
        row = re.search(rf"\| {re.escape(name)} \| ([\d.]+)%", METHODS)
        assert row, name
        assert float(row[1]) == pytest.approx(taken, abs=0.051), name


def test_the_child_credit_row_quotes_its_years(february_2026):
    entry = next(
        row for row in cached_default_scorecard().entries if row.policy_id == "ctc_extension"
    )
    text = " ".join(entry.known_limitations)
    page = _page("ctc-extension")[2].final_deficit_effect
    first, *others = page
    assert np.ptp(others) == pytest.approx(0, abs=1e-6)
    # The page has FY2026-2035 and the row its figure's FY2025-2034, where nothing
    # changes in FY2025. So the row drops the page's last year.
    assert entry.model_10yr_billions == pytest.approx(first + sum(others[:-1]))
    note = source_for("ctc_extension").note
    amounts = note.split("By fiscal year from 2025, in billions: ")[1]
    none, start, *later = (float(x) for x in re.findall(r"\d+\.\d", amounts)[:10])
    assert none == 0.0
    assert start + sum(later) == pytest.approx(entry.official_10yr_billions)
    assert (
        f"In FY2026 the calculator has ${first:.1f}B and the published table ${start:.1f}B. "
        f"In the eight years after that the calculator has ${others[0]:.1f}B a year and the "
        f"table ${np.mean(later):.1f}B on average."
    ) in text
    over = page.sum() / entry.official_10yr_billions - 1
    assert f"On FY2026-2035, the years of the page, the calculator would come out {over:.1%} over." in text


# --- sales made a year early -------------------------------------------------------------


def _gains(points: float, start_year: int, *, calendar: bool = False) -> CapitalGainsPolicy:
    policy = CapitalGainsPolicy(
        name="gains",
        description="points on the gains of people with high incomes",
        policy_type=PolicyType.CAPITAL_GAINS_TAX,
        rate_change=points,
        affected_income_threshold=1_000_000,
        start_year=start_year,
    )
    policy.calendar_years = calendar
    return policy


def test_people_sell_early_before_a_higher_rate_and_wait_before_a_lower_one():
    scorer = FiscalPolicyScorer(start_year=2026)
    higher = scorer.score_policy(_gains(0.02, 2028), dynamic=False).tax_years.early_sales
    lower = scorer.score_policy(_gains(-0.02, 2028), dynamic=False).tax_years.early_sales
    assert higher.start == lower.start == 2
    assert higher.tax > 0 > lower.tax
    added = higher.by_fiscal_year(10)
    assert added[1] == pytest.approx(0.45 * higher.tax)
    assert added[2] == pytest.approx(0.55 * higher.tax)


def test_nobody_sells_early_when_the_change_was_law_the_year_before():
    scorer = FiscalPolicyScorer(start_year=2026)
    assert scorer.score_policy(_gains(0.02, 2025), dynamic=False).tax_years.early_sales is None


def test_a_comparison_on_calendar_years_counts_whole_years():
    scorer = FiscalPolicyScorer(start_year=2026)
    whole = scorer.score_policy(_gains(0.02, 2026, calendar=True), dynamic=False)
    assert whole.tax_years is None
    part = scorer.score_policy(_gains(0.02, 2026), dynamic=False).tax_years
    assert whole.final_deficit_effect == pytest.approx(part.response - part.static)


def test_no_comparison_on_calendar_years_leaves_out_early_sales_in_its_window():
    """Whole tax years have no year before the change, so a tax on gains has to start with them."""
    marked = 0
    for entry in cached_default_scorecard().entries:
        if not entry.scored_window.startswith("CY"):
            continue
        marked += 1
        text = f"{entry.policy_id} {entry.category}".lower()
        if "gain" in text or "surtax" in text:
            assert entry.policy_id in STARTS_WITH_ITS_WINDOW, entry.policy_id
    assert marked >= 6


#: Comparisons on calendar years that tax gains, each from January 1 of its first year.
STARTS_WITH_ITS_WINDOW = {"tf2026_agi_surtax_5_10_12"}


def test_marking_a_policy_changes_nothing_else():
    marked = on_calendar_years(_gains)(0.02, 2026)
    assert marked.calendar_years is True
    assert marked == _gains(0.02, 2026)


#: CBO's five published totals for two more points on every gain, by the year of the volume.
#: The last was part of the blind test of December 2026 and left it on the 11th.
GAINS_OPTIONS = {
    "2018": KNOWN_SCORES["cbo2019_opt2_ltcg_qdiv_2pp"],
    "2020": KNOWN_SCORES["cbo2021_opt2_ltcg_qdiv_2pp"],
    "2022": KNOWN_SCORES["cbo2023_opt37_ltcg_qdiv_2pp"],
    "2024": KNOWN_SCORES["cbo_opt47_ltcg_qdiv_2pp"],
    "2026": next(
        case.score for case in blind_cases() if case.case_id == "cbo2027_opt45_ltcg_qdiv_2pp"
    ),
}


@pytest.mark.parametrize("volume", GAINS_OPTIONS)
@pytest.mark.parametrize(("column", "first_year"), [(1, 0.0), (2, 1.20)])
def test_the_lasting_elasticity_that_reaches_cbos_figure_is_the_documents(
    volume, column, first_year
):
    record = GAINS_OPTIONS[volume]
    scorer = core.scorer_for(record)

    def total(elasticity: float) -> float:
        policy = core.create_policy_from_score(record)
        policy.persistent_elasticity = elasticity
        policy.transitory_elasticity = first_year
        return core.score_built_policy(scorer, policy).total_10_year_cost

    printed = re.search(rf"\| {volume} \| (0\.\d\d) \| (0\.\d\d) \|", METHODS)
    assert printed, volume
    stated = float(printed[column])
    # The published total lies between the totals half a hundredth on each side.
    assert total(stated - 0.006) < record.ten_year_cost < total(stated + 0.006)


def test_the_document_gives_the_reading_for_cbos_newest_gains_option():
    assert "cbo2027_opt45_ltcg_qdiv_2pp" in RETIRED_FROM_BLIND
    record = GAINS_OPTIONS["2026"]
    built = core.create_policy_from_score(record)
    mine = core.score_built_policy(core.scorer_for(record), built).total_10_year_cost
    under = 100 * (1 - mine / record.ten_year_cost)
    said = f"The calculator gives ${-mine:.1f}B where CBO has ${-record.ten_year_cost:.1f}B, {under:.1f}% under."
    assert said in METHODS


def test_two_comparisons_leave_out_early_sales_and_the_others_count_them():
    """EARLY_SALES_RULE, and what the methods document says about the two rows."""
    gains = {
        policy_id: core.create_policy_from_score(record)
        for policy_id, record in KNOWN_SCORES.items()
        if record.runnable and record.policy_type == "capital_gains_tax" and record.rate_change
    }
    without = {policy_id for policy_id, policy in gains.items() if not policy.transitory_elasticity}
    assert without == set(NO_EARLY_SALES) and len(gains) > len(without)
    everybody_else = {gains[policy_id].transitory_elasticity for policy_id in gains.keys() - without}
    assert everybody_else == {CapitalGainsPolicy.transitory_elasticity}

    gaps = []
    for first_year in (0.0, CapitalGainsPolicy.transitory_elasticity):
        for policy_id in NO_EARLY_SALES:
            record = KNOWN_SCORES[policy_id]
            policy = core.create_policy_from_score(record)
            policy.transitory_elasticity = first_year
            result = core.score_built_policy(core.scorer_for(record), policy)
            assert (result.tax_years.early_sales is None) == (first_year == 0.0)
            gaps.append(100 * (1 - result.total_10_year_cost / record.ten_year_cost))
    # Under its figure, over its figure, and both under with the first-year part.
    assert gaps[0] > 0 > gaps[1] and min(gaps[2:]) > 0
    said = (
        "The first is {:.1f}% under its figure and the second {:.1f}% over. "
        "With the first-year part they would be {:.1f}% and {:.1f}% under."
    )
    assert said.format(gaps[0], -gaps[1], *gaps[2:]) in METHODS


# --- what the minimum tax takes back --------------------------------------------------------


@pytest.mark.parametrize(
    ("preset_id", "before"),
    [("across-the-board-rate-cut-5pp", 7_656.9), ("middle-class-rate-cut-2pp", 1_790.9)],
)
def test_what_the_minimum_tax_takes_from_a_cut_is_what_the_page_says(preset_id, before):
    policy, scorer, result = _page(preset_id)
    left = np.array([scorer.share_after_amt(policy, int(year)) for year in result.years])
    static = -np.asarray(result.tax_years.static)
    taken = float((static / left - static).sum())
    assert float((static / left).sum()) == pytest.approx(before, abs=0.06)
    assert f"${taken:,.1f}B" in METHODS and f"${before:,.1f}B" in METHODS
    assert any(f"${taken:,.0f}B" in line for line in public_limitations_for(preset_id))


def test_the_minimum_tax_takes_nothing_from_a_higher_rate_on_todays_law():
    policy, scorer, result = _page("top-rate-39-6")
    for year in result.years:
        assert scorer.share_after_amt(policy, int(year)) == pytest.approx(1.0, abs=1e-6)


def test_the_minimum_tax_takes_a_larger_share_of_a_larger_cut():
    scorer = FiscalPolicyScorer(start_year=2026)
    left = []
    for points in (-0.02, -0.03, -0.05):
        policy = _one_point(0)
        policy.rate_change = points
        left.append(scorer.share_after_amt(policy, 2030))
    assert 1 > left[0] > left[1] > left[2] > 0.5


def test_the_law_before_2025_brings_the_minimum_tax_back_in_2026():
    with on_edition("cbo_jan_2025"):
        assert current_edition() == "cbo_jan_2025"
        scorer = FiscalPolicyScorer(start_year=2025)
        policy = _one_point(0, start_year=2025)
        taken = [100 * (1 - scorer.share_after_amt(policy, year)) for year in (2025, 2026)]
    assert taken[0] == pytest.approx(0, abs=0.05)
    assert f"{taken[1]:.1f}% of one more point on every rate in 2026" in METHODS
    # The Joint Committee's worked example of the same change, for tax year 2015.
    assert taken[1] == pytest.approx(100 * 7.3 / 65.6, abs=2.5)


def test_a_surtax_is_added_to_both_taxes():
    policy, scorer, result = _page("millionaires-surtax-act")
    assert all(scorer.share_after_amt(policy, int(year)) == 1.0 for year in result.years)
