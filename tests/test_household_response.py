"""How much of the money is spent, and how much people work (``household_response.py``).

The first tests are CBO's own examples. The later ones say what every proposal page assumes,
so that a new page has to choose. Plan: ``planning/lanes/REVIEW_economic_feedback.md``.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path

import numpy as np
import pytest

import api
from fiscal_model import household_response as response
from fiscal_model.app_data import PRESET_POLICIES
from fiscal_model.cbo_tax_parameters import parameter
from fiscal_model.distribution_laws import first_year_in_force, policy_to_microsim_law
from fiscal_model.economic_feedback import published
from fiscal_model.edition import current_edition, on_edition
from fiscal_model.law_of_2017 import LAST_EDITION, tax_on_pay
from fiscal_model.payroll import PayrollTaxPolicy
from fiscal_model.policies_core import PolicyType, SpendingPolicy, TaxPolicy
from fiscal_model.preset_ids import PRESET_ID_BY_LABEL
from fiscal_model.validation.feedback_checks import check_on_rates, check_on_work

YEARS = list(range(2026, 2036))


@cache
def _page(preset_id: str):
    labels = {preset: label for label, preset in PRESET_ID_BY_LABEL.items()}
    return api._build_preset_policy(labels[preset_id], start_year=2026)[0]


def _respond(policy, net=None):
    """The response to a policy that costs $100 billion in every year."""
    net = np.full(10, 100.0) if net is None else np.asarray(net, dtype=float)
    return response.respond(policy, net, np.zeros(10), YEARS, current_edition())


# --- CBO's examples --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("kept", "kept_after", "more_income", "size", "printed"),
    [
        # Two points on every rate, with 30% on the last dollar and 20% on average
        # (October 2012, p. 5). CBO prints -0.57 from steps that it rounds.
        (0.70, 0.68, -2.5, 0.24, -0.57),
        # Four points off a rate of 20%, and two off an average of 10% (June 2026, p. 7).
        (0.80, 0.84, 100 * 0.02 / 0.90, 0.25, 1.14),
    ],
)
def test_cbos_examples(kept, kept_after, more_income, size, printed):
    one = np.ones(1)
    found = response.change_in_hours(
        one, one * kept, one * kept_after, one * more_income, one * size
    )
    assert found == pytest.approx(printed, abs=0.012)


def test_todays_rates_on_pay():
    """CBO's example of 2012 takes a response of 0.24 for everybody together, by earnings."""
    now = response.rates_on_pay(2026)
    assert now.response == pytest.approx(0.24, abs=0.002)
    assert now.on_the_last_dollar == pytest.approx(0.221, abs=0.002)
    assert now.on_average == pytest.approx(0.115, abs=0.002)


def test_the_2025_law_beside_cbos_change_in_work():
    """Its change in tax rates goes in, and its change in the supply of labor stands beside."""
    check = check_on_work()
    (hours,) = check.lines
    assert "2.7 points less on one more dollar of pay and 2.0 points less on all income" in check.goes_in
    assert (hours.cbo, round(hours.here, 2)) == (0.56, 0.60)
    text = " ".join((Path(__file__).parents[1] / "docs/METHODOLOGY.md").read_text(encoding="utf-8").split())
    assert (
        f"they give {hours.here:.2f}% more hours on average over 2025–2034. CBO has {hours.cbo}%"
    ) in text
    assert "(2.7 points less) and to the average tax rate (2.0 points less)" in text


def test_the_2025_laws_change_in_the_tax_on_pay_beside_cbos():
    """The first run, which nothing was changed after (REVIEW_rates_under_the_2025_law.md)."""
    last, average, hours = check_on_rates().lines
    assert (last.cbo, round(last.here, 2)) == (-2.7, -3.27)
    assert (average.cbo, round(average.here, 2)) == (-2.0, -2.33)
    assert (hours.cbo, round(hours.here, 2)) == (0.56, 0.73)

    before, after = tax_on_pay(LAST_EDITION, 2026, state_taxes_follow=True)
    with_state_taxes = 100.0 * (after.on_the_last_dollar - before.on_the_last_dollar)
    text = " ".join((Path(__file__).parents[1] / "docs/METHODOLOGY.md").read_text(encoding="utf-8").split())
    assert f"| 2.7 points less | {-last.here:.1f} points less |" in text
    assert f"| 2.0 points less | {-average.here:.1f} points less |" in text
    assert f"With these two, people would work {hours.here:.2f}% more hours." in text
    assert f"the change would be {-with_state_taxes:.1f} points." in text


def test_the_tax_on_pay_is_as_far_above_cbos_measure_in_both_years_of_the_same_law():
    """CBO prints a rate on all compensation, which has parts that nobody is taxed on.

    So the calculator's rate on reported pay is higher. It is higher by the same share in 2025 and
    under today's law in 2026, and by CBO's own ratio of its two measures, 2.7 to 2.3 points.
    """
    law_of_2017, _ = tax_on_pay(LAST_EDITION, 2025)
    _, law_of_2025 = tax_on_pay(LAST_EDITION, 2026)
    rate = "tp_emtr_labor_iit"
    in_2025 = 100.0 * law_of_2017.on_the_last_dollar / parameter(LAST_EDITION, rate, 2025)
    in_2026 = 100.0 * law_of_2025.on_the_last_dollar / parameter("cbo_feb_2026", rate, 2026)
    assert in_2025 == pytest.approx(in_2026, abs=0.01)
    fell = parameter("cbo_feb_2026", rate, 2026) - parameter(LAST_EDITION, rate, 2026)
    assert fell == pytest.approx(-2.3, abs=0.05)
    assert in_2026 == pytest.approx(-2.7 / fell, abs=0.01)


# --- what every page assumes -----------------------------------------------------------

#: The kind of money and the source of the change in work for each page.
PAGES = {
    ("households", "households"): """
        american-family-act-child-credit ctc-expansion-2021 ctc-extension eitc-childless-expansion
        salt-cap-40k-permanent salt-cap-repeal salt-deduction-eliminate charitable-deduction-cap
        mortgage-deduction-eliminate tcja-rates-only top-rate-39-6 top-rate-45
        middle-class-rate-cut-2pp across-the-board-rate-cut-5pp medicare-surcharge-2pp
        millionaire-surtax-5pp millionaires-surtax-act ultra-millionaire-surtax-3pp
        working-americans-tax-cut working-americans-surtax keep-your-pay-act
        ss-cap-90pct ss-cap-eliminate ss-donut-250k ss-payroll-rate-13-4""",
    ("broad", "law_of_2017"): "tcja-full-extension tcja-extension-no-salt-cap",
    ("broad", "not_counted"): """
        ss-cover-state-local cap-employer-health-exclusion carbon-tax-25 carbon-tax-50""",
    ("middle_third", "not_counted"): """
        tips-deduction-permanent overtime-deduction-permanent senior-deduction-permanent
        car-loan-interest-deduction-permanent""",
    ("top_third", "not_counted"): """
        corporate-15pct corporate-28pct bonus-depreciation-repeal stock-buyback-tax-4pct
        estate-extend-tcja estate-exemption-3-5m estate-repeal step-up-basis-eliminate niit-expand
        amt-extend-tcja-relief amt-repeal-individual amt-repeal-corporate
        gilti-reform fdii-repeal pillar-two-adoption international-package
        clean-energy-credits-end clean-energy-credits-halve""",
    ("benefits", "not_counted"): """
        ss-chained-cpi-cola ss-retirement-age-68 ev-credit-repeal ira-clean-energy-repeal
        ira-clean-energy-extend""",
    ("premiums", "not_counted"): "aca-ptc-extend-enhanced aca-ptc-repeal",
    ("providers", "not_counted"): """
        drug-negotiation-expand drug-reference-pricing drug-reform-comprehensive
        insulin-cap-universal""",
    ("staff_and_top_third", "not_counted"): """
        irs-enforcement-double irs-enforcement-high-income irs-enforcement-ira""",
    ("tariffs", "tariffs"): """
        tariffs-end-60-economies tariffs-end-added-since-2025 tariffs-end-metals
        tariffs-end-vehicles tariff-all-imports-2pt tariff-auto-25pct tariff-china-60pct
        tariff-reciprocal tariff-steel-aluminum-25pct tariff-universal-10pct""",
}
KINDS = {preset: kinds for kinds, presets in PAGES.items() for preset in presets.split()}


def test_every_page_is_in_the_list():
    pages = {PRESET_ID_BY_LABEL[label] for label in PRESET_POLICIES if label != "Custom Policy"}
    assert set(KINDS) == pages


@pytest.mark.parametrize("preset_id", sorted(KINDS))
def test_what_a_page_assumes(preset_id):
    found = _respond(_page(preset_id))
    assert (found.money, found.work) == KINDS[preset_id]
    if found.money in response.SHARES:
        assert found.share_spent == published(response.SHARES[found.money])
        assert found.demand == pytest.approx(np.full(10, 100 * found.share_spent))
    elif found.money == "households":
        # A page can take everything from the top third. The average then is that third's share, give or take
        # the last digit, which differs between processors.
        low, high = published("spent_top_third"), published("spent_lowest_third")
        assert low - 1e-9 <= found.share_spent <= high + 1e-9
    else:
        assert found.share_spent is None
    if found.work in ("not_counted", "tariffs"):
        assert np.all(found.hours == 0)
    else:
        assert np.any(found.hours != 0)


def test_the_methods_document_counts_the_pages():
    counted = [preset for preset, (_, work) in KINDS.items() if work == "households"]
    payroll = [preset for preset in counted if isinstance(_page(preset), PayrollTaxPolicy)]
    assert (len(counted) - len(payroll), len(payroll)) == (21, 4)
    assert len(PAGES["broad", "law_of_2017"].split()) == 2
    assert len(PAGES["tariffs", "tariffs"].split()) == 10
    text = " ".join((Path(__file__).parents[1] / "docs/METHODOLOGY.md").read_text(encoding="utf-8").split())
    assert "Twenty-one pages have a law that the calculator can run" in text
    assert "for four pages on Social Security taxes" in text
    assert "The two pages that extend the whole 2017 law" in text
    assert "The ten tariff pages take both in proportion" in text
    for preset in set(counted) - set(payroll):
        policy = _page(preset)
        assert policy_to_microsim_law(policy, first_year_in_force(policy)) is not None


@pytest.mark.parametrize(
    ("category", "money"), [("defense", "purchases"), ("nondefense", "purchases"), ("mandatory", "benefits")]
)
def test_spending(category, money):
    policy = SpendingPolicy(
        name="s",
        description="s",
        policy_type=PolicyType.DISCRETIONARY_NONDEFENSE,
        category=category,
        annual_spending_change_billions=100.0,
    )
    assert response.kind_of_money(policy) == money


# --- work ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("preset_id", "percent"),
    [
        ("tcja-rates-only", 0.832),
        ("across-the-board-rate-cut-5pp", 1.014),
        ("top-rate-39-6", -0.119),
        ("ctc-expansion-2021", -0.131),
        ("ss-cap-eliminate", -0.794),
        ("ss-payroll-rate-13-4", -0.130),
        ("salt-cap-repeal", 0.091),
    ],
)
def test_the_change_in_hours_of_the_third_run(february_2026, preset_id, percent):
    """Section 15 of the plan, the households of ``REVIEW_children_on_returns.md`` and
    ``REVIEW_who_can_claim.md``, the year's law of ``REVIEW_who_pays_year.md``, the order of
    ``REVIEW_rates_before_credits.md``, the incomes of ``REVIEW_income_mix.md`` and the families
    of ``REVIEW_families_of_each_year.md`` since. A change here is a change of the method, of the
    households or of the law."""
    assert _respond(_page(preset_id)).hours[-1] == pytest.approx(percent, abs=0.002)


def _rate(change: float, threshold: float = 0.0) -> TaxPolicy:
    return TaxPolicy(
        name="r",
        description="r",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=change,
        affected_income_threshold=threshold,
        start_year=2026,
    )


def test_a_cut_and_a_rise_are_almost_opposite():
    """Not quite, because what is kept is the base of the percent change."""
    cut, rise = (_respond(_rate(change)).hours[-1] for change in (-0.01, 0.01))
    assert cut > 0 > rise
    assert cut == pytest.approx(-rise, rel=0.02)


def test_the_same_tax_from_everybody_lowers_work_less_than_from_the_top():
    """For each dollar. A tax on a threshold is a higher rate for the same money."""
    everybody, top = _respond(_rate(0.01)), _respond(_rate(0.01, 400_000))
    assert everybody.hours[-1] < top.hours[-1] < 0
    assert everybody.share_spent > top.share_spent == pytest.approx(published("spent_top_third"))


def test_a_score_on_another_projection_gets_the_families_of_that_projection():
    """The projection is the score's own, whichever one the caller runs on.

    The answers are kept under its name. They were once worked out on the caller's
    families, so the first call decided what every later one got.
    """
    other, net = "cbo_jan_2025", np.full(10, 100.0)
    assert other != current_edition()
    arguments = (_rate(-0.05), net, np.zeros(10), YEARS, other)
    first = response.respond(*arguments)
    for kept in (response._weight, response._third, response._workers, response._under_two_laws):
        kept.cache_clear()
    with on_edition(other):
        inside = response.respond(*arguments)
    assert first.share_spent == inside.share_spent
    np.testing.assert_array_equal(first.hours, inside.hours)
    here = response.respond(*arguments[:-1], current_edition())
    assert abs(first.share_spent - here.share_spent) > 1e-6


def test_a_law_that_starts_late_or_ends_counts_only_while_it_is_in_force():
    policy = _rate(-0.01)
    policy.start_year = 2028
    policy.sunset = True
    policy.duration_years = 5
    hours = _respond(policy).hours
    assert np.all(hours[:2] == 0)
    assert np.all(hours[2:7] > 0)
    assert np.all(hours[7:] == 0)


def test_the_part_that_employers_pay_lowers_wages_too():
    """One point from everybody costs almost the same hours whoever hands it over."""
    hours = {}
    for name, share in (("employers", 1.0), ("both", 0.5), ("employees", 0.0)):
        policy = PayrollTaxPolicy(
            name="p", description="p", policy_type=PolicyType.PAYROLL_TAX,
            new_payroll_tax_rate=0.01, employer_share=share, start_year=2026,
        )
        hours[name] = _respond(policy).hours[-1]
    assert all(value < 0 for value in hours.values())
    assert hours["employers"] == pytest.approx(hours["employees"], rel=0.3)
    assert hours["both"] == pytest.approx((hours["employers"] + hours["employees"]) / 2, rel=0.02)


def test_a_law_that_cuts_some_taxes_and_raises_others_can_have_no_share_of_its_own(february_2026):
    """The net amount would say little about whose money moves."""
    of_2026 = (2026, "cbo_feb_2026")
    weight, thirds = response._weight(*of_2026), response._third(*of_2026)
    change = np.where(thirds == 2, 1.0, -1.0)
    paid, received = weight[change > 0].sum(), weight[change < 0].sum()
    balanced = np.where(change > 0, 1.0, -paid / received * 0.95)
    assert response._share_spent(balanced, *of_2026) is None
    everybody = response._share_spent(np.ones(len(weight)), *of_2026)
    assert everybody == pytest.approx(0.51, abs=0.06)


def test_the_thirds_of_households_go_by_the_incomes_of_the_year(february_2026):
    """Pensions and benefits grow faster than pay, so households with older people move up."""
    file = response._file()
    now, later = (response._third(year, "cbo_feb_2026") for year in (2023, 2026))
    counted = file.drop_duplicates("household_id").index
    for thirds, year in ((now, 2023), (later, 2026)):
        weight = response.households_in(year)["household_weight"].to_numpy(dtype=float)[counted]
        sizes = np.bincount(thirds[counted], weights=weight) / weight.sum()
        assert sizes == pytest.approx(np.full(3, 1 / 3), abs=0.002)
    older = (file["age_head"] >= 65).to_numpy()
    moved = file["household_weight"].to_numpy(dtype=float) * (later - now)
    assert moved[older].sum() > 0 > moved[~older].sum()
