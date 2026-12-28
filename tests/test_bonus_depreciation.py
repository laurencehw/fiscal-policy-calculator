"""The write-off of new equipment, against the figures fixed in advance.

``planning/lanes/REVIEW_congress_bonus_depreciation.md`` wrote the answers down in sections 10, 12
and 15, before anyone's estimate was opened (section 13).
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pytest

from fiscal_model import bonus_depreciation as bonus
from fiscal_model import supply_channel
from fiscal_model.bonus_depreciation import CORPORATIONS, OWNERS, BonusDepreciationPolicy
from fiscal_model.dynamic_view import run_dynamic_view
from fiscal_model.edition import on_edition
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.validation.scorecard import row_for

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")

ENDS_IN_2027 = {2027: 0.0}
YEARS = range(2026, 2036)

#: Percentages of the price by year, half-year convention: IRS Publication 946, Table A-1.
IRS_TABLE = {
    3: (33.33, 44.45, 14.81, 7.41),
    5: (20.00, 32.00, 19.20, 11.52, 11.52, 5.76),
    7: (14.29, 24.49, 17.49, 12.49, 8.93, 8.92, 8.93, 4.46),
    10: (10.00, 18.00, 14.40, 11.52, 9.22, 7.37, 6.55, 6.55, 6.56, 6.55, 3.28),
    15: (5.00, 9.50, 8.55, 7.70, 6.93, 6.23, 5.90, 5.90, 5.91, 5.90, 5.91, 5.90, 5.91, 5.90, 5.91, 2.95),
}


def _policy(**changes) -> BonusDepreciationPolicy:
    return BonusDepreciationPolicy(name="probe", description="probe", start_year=2027, **changes)


# --- the tax rules ----------------------------------------------------------


@pytest.mark.parametrize("life", IRS_TABLE)
def test_the_schedules_are_the_ones_the_irs_prints(life):
    rate = 1.5 if life == 15 else 2.0
    schedule = bonus.macrs(life, rate) * 100
    assert schedule == pytest.approx(IRS_TABLE[life], abs=0.015)
    assert schedule.sum() == pytest.approx(100)


@pytest.mark.parametrize("life", [4, 6, 7, 12, 20, 25])
def test_equal_amounts_add_up_to_the_price(life):
    amounts = bonus.straight_line(life)
    assert amounts.sum() == pytest.approx(1)
    assert amounts[0] == pytest.approx(0.5 / life)
    assert len(amounts) == life + 1


def test_the_share_written_off_follows_the_dates_in_the_law():
    # Half until September 27, 2017, all of it from the next day on.
    assert bonus.share_by_law(2017) == pytest.approx((270 * 0.5 + 95 * 1.0) / 365)
    # 40% until January 19, 2025, all of it since.
    assert bonus.share_by_law(2025) == pytest.approx((19 * 0.4 + 346 * 1.0) / 365)
    assert [bonus.share_by_law(year) for year in (2000, 2006, 2011, 2016, 2022, 2023, 2024, 2030)] == pytest.approx(
        [0, 0, 1, 0.5, 1, 0.8, 0.6, 1]
    )
    # Regulated utilities lost it on the day that films and programs gained it.
    assert bonus.share_by_law(2016, "until_2017") == pytest.approx(0.5)
    assert bonus.share_by_law(2016, "since_2017") == 0
    assert bonus.share_by_law(2018, "until_2017") == 0
    assert bonus.share_by_law(2018, "since_2017") == pytest.approx(1)


# --- the purchases ----------------------------------------------------------


def test_the_tables_hold_shares_of_types_that_are_bought():
    bought = bonus.investment_by_type()
    parts: dict[str, float] = {}
    for owner in OWNERS:
        for rule, by_type in bonus._shares(owner).items():
            # Water utilities write their mains off over 25 years (section 168(e)(5)).
            assert rule.life in {3, 5, 7, 10, 15, 20, 25}, rule
            # Only the special tools of glass makers have the shorter life under the alternative
            # system: 2.5 years beside 3 (class 32.11 of Revenue Procedure 87-56).
            assert rule.alternative_life >= rule.life or (rule.life, rule.alternative_life) == (3, 2.5), rule
            assert rule.bonus in {"always", "until_2017", "since_2017"}
            for code, share in by_type.items():
                assert share >= 0
                parts[code] = parts.get(code, 0.0) + share
    assert set(parts) <= set(bought)
    assert max(parts.values()) <= 1.0
    assert all(set(years) == set(range(1990, 2026)) for years in bought.values())


def _claimed(year: int) -> dict[str, float]:
    """What businesses write off on purchases of one year, $ billions."""
    at = year - bonus.first_purchase_year()
    return {
        owner: bonus.CLAIMED_SHARE
        * sum(
            paid[at] * bonus.share_by_law(year, rule.bonus)
            for rule, paid in bonus.purchases(owner, "cbo_feb_2026").items()
        )
        for owner in OWNERS
    }


def test_the_amount_claimed_is_near_what_tax_returns_show():
    """JCX-15-21 for 2017, and the Joint Committee's letter of October 28, 2025 for 2018 to 2022."""
    assert sum(_claimed(2017).values()) == pytest.approx(531.9, rel=0.02)
    on_returns = 829.2 + 953.1 + 842.9 + 980.2 + 1160.6
    assert sum(sum(_claimed(year).values()) for year in range(2018, 2023)) == pytest.approx(on_returns, rel=0.06)


def test_corporations_claim_the_part_that_they_claimed_in_2017():
    claimed = _claimed(2017)
    assert claimed[CORPORATIONS] / sum(claimed.values()) == pytest.approx(337.3 / 531.9, abs=1e-6)


def test_purchases_after_the_last_known_year_grow_as_cbo_projects():
    ahead = bonus.growth_after(2025, "cbo_feb_2026", 2036)
    assert np.all(np.diff(ahead) > 0)
    assert bonus.last_known_year("cbo_jan_2025") == 2024
    assert bonus.last_known_year("cbo_feb_2026") == 2025


# --- what it is worth -------------------------------------------------------


def test_a_deduction_saves_less_than_the_tax_rate():
    """The part of companies with a loss, or with credits, gets less out of a deduction."""
    for owner in OWNERS:
        ordinary, at_once = bonus.tax_saved(owner)
        assert 0.10 < at_once < 0.37
        assert 0.10 < ordinary < 0.37
    assert bonus.tax_saved(CORPORATIONS)[1] < 0.21


def test_a_loss_only_delays_a_deduction():
    change = np.zeros(20)
    change[0] = 100.0
    for owner in OWNERS:
        counted = bonus.after_losses(change, owner)
        assert counted[0] == pytest.approx(100 * (1 - bonus.LOSS_SHARE))
        assert np.all(counted >= 0) and counted.sum() < 100


@pytest.mark.parametrize("owner", OWNERS)
def test_an_end_takes_deductions_away_and_later_gives_part_of_them_back(owner):
    """One year without the write-off: a large loss of deductions, then smaller gains."""
    now = bonus.change_in_deductions(owner, {2027: 0.0, 2028: 1.0}, "cbo_feb_2026")
    at = 2027 - bonus.first_purchase_year()
    assert np.allclose(now[:at], 0)
    assert now[at] < 0
    assert np.all(now[at + 1 :] > 0)
    # Half the price of what lives five years is back within three.
    assert -now[at + 1 : at + 4].sum() / now[at] > 0.5


# --- the registered answers -------------------------------------------------

#: Section 12: the proposal by fiscal year, $ billions of revenue.
BY_YEAR = (0.0, 113.7, 119.1, 82.1, 57.3, 43.2, 34.9, 31.0, 29.0, 28.1)


def test_the_page_gives_the_answer_that_was_written_down():
    found = [bonus.revenue(ENDS_IN_2027, year) for year in YEARS]
    assert found == pytest.approx(BY_YEAR, abs=0.05)
    assert sum(found) == pytest.approx(538.4, abs=0.05)


def test_the_law_of_2025_gives_the_answer_that_was_written_down():
    """The same calculation for the law that brought the write-off back, on its own projection."""
    cost = -sum(bonus.revenue(bonus.LAW_BEFORE_2025, year, "cbo_jan_2025") for year in range(2025, 2035))
    assert cost == pytest.approx(-487.3, abs=0.05)


def test_a_smaller_share_scores_in_proportion():
    ended = sum(bonus.revenue(ENDS_IN_2027, year) for year in YEARS)
    halved = sum(bonus.revenue({2027: 0.5}, year) for year in YEARS)
    assert halved == pytest.approx(ended / 2)
    assert sum(bonus.revenue({2027: 1.0}, year) for year in YEARS) == pytest.approx(0)


def test_a_projection_does_not_answer_for_another():
    assert bonus.revenue(ENDS_IN_2027, 2030, "cbo_jan_2025") != bonus.revenue(ENDS_IN_2027, 2030, "cbo_feb_2026")
    with on_edition("cbo_jan_2025"):
        older = bonus.revenue(ENDS_IN_2027, 2030)
    assert older == bonus.revenue(ENDS_IN_2027, 2030, "cbo_jan_2025")


# --- the policy -------------------------------------------------------------


@pytest.fixture(scope="module")
def scored():
    with on_edition("cbo_feb_2026"):
        policy = _policy(duration_years=9)
        return policy, FiscalPolicyScorer(start_year=2026).score_policy(policy)


def test_the_scorer_returns_the_years_of_the_calculation(scored):
    _, result = scored
    assert -result.final_deficit_effect == pytest.approx(BY_YEAR, abs=0.05)
    assert np.allclose(result.behavioral_offset, 0)


@pytest.mark.parametrize("share", [-0.1, 1.2])
def test_a_share_lies_between_nothing_and_everything(share):
    with pytest.raises(ValueError, match="between 0 and 1"):
        _policy(shares_from={2027: share})


# --- the view with economic feedback ----------------------------------------


def test_the_cost_of_equipment_rises_by_more_the_longer_its_life():
    for owner in OWNERS:
        rises = [bonus.rise_in_cost(owner, life, 1.5 if life > 10 else 2.0, 1.0) for life in (3, 5, 7, 10, 15, 20)]
        assert rises == sorted(rises) and rises[0] > 0
        assert bonus.rise_in_cost(owner, 5, 2.0, 0.0) == 0
        assert bonus.rise_in_cost(owner, 5, 2.0, 0.5) < rises[1]


def test_property_that_qualifies_earns_about_a_twelfth_of_income():
    """Section 15: 8.1% of GDP. All capital earns about a third."""
    from fiscal_model.supply_channel import required_return

    income = sum(
        stock * (required_return() + wear)
        for owner in OWNERS
        for _life, _balance, stock, wear in bonus.stock_by_rule(owner)
    )
    assert income == pytest.approx(0.081, abs=0.001)


def test_the_economic_view_gives_the_answer_of_the_lane_that_replaced_its_engine(scored):
    """It read -133.8 of feedback and -541.9 in all until ``REVIEW_economic_feedback.md``."""
    policy, result = scored
    view = next(part for part in run_dynamic_view(policy, result) if hasattr(part, "debt_service"))
    assert view.conventional == pytest.approx(-538.4, abs=0.05)
    assert view.feedback == pytest.approx(-58.8, abs=0.1)
    assert view.interest_on_existing_debt == pytest.approx(-66.3, abs=0.1)
    assert view.debt_service == pytest.approx(-135.6, abs=0.1)
    assert view.dynamic_total == pytest.approx(-681.5, abs=0.1)


def test_no_text_calls_the_write_off_a_corporate_rate(scored):
    """The older app's caption and the site's list of inputs were written for the rate alone."""
    policy, result = scored
    macro = next(part for part in run_dynamic_view(policy, result) if not hasattr(part, "debt_service"))
    caption = supply_channel.supply_feedback_caption(macro, policy)
    assert caption is not None
    assert "property that qualifies for the write-off" in caption
    assert "corporat" not in caption
    assert supply_channel.has_channel(policy)
    assert not supply_channel.applies_to(policy)


def test_the_methods_document_gives_todays_figures(scored):
    """The section on the write-off in docs/METHODOLOGY.md, and the one on output."""
    path = Path(__file__).resolve().parent.parent / "docs" / "METHODOLOGY.md"
    said = " ".join(path.read_text(encoding="utf-8").replace("**", "").split())
    policy, result = scored
    raised = -result.final_deficit_effect
    assert (
        f"raises ${raised.sum():.1f}B over FY2026–2035. It raises ${raised[1]:.1f}B in 2027 and "
        f"${raised[9]:.1f}B in 2035"
    ) in said
    assert f"The purchases of {len(bonus.investment_by_type())} types of assets in each year since 1990" in said
    assert f"on {100 * bonus.CLAIMED_SHARE:.1f}% of what qualifies" in said
    assert f"It gives ${sum(_claimed(2017).values()):.0f}B of write-offs for 2017" in said
    (ordinary, at_once), (others_ordinary, others_at_once) = (bonus.tax_saved(owner) for owner in OWNERS)
    assert (
        f"saves a corporation {100 * at_once:.1f} cents of tax and another owner "
        f"{100 * others_at_once:.1f} cents. A dollar of ordinary faster depreciation saves "
        f"{100 * ordinary:.1f} and {100 * others_ordinary:.1f} cents"
    ) in said
    assert f"So {100 * bonus.LOSS_SHARE:.1f}% of a change" in said

    old, new = bonus.JCT_LISTS[:2]
    rise = sum(sum(new.saving[owner][1:4]) - sum(old.saving[owner][2:5]) for owner in OWNERS)
    assert (old.first_year, new.first_year) == (2024, 2025)
    assert f"those rise by ${rise:.1f}B over 2026 to 2028" in said
    law = row_for("pl119_21_full_expensing")
    assert f"the calculator gives ${law.model_10yr_billions:.1f}B, which is {law.percent_difference:.1f}% more" in said

    view, macro = sorted(run_dynamic_view(policy, result), key=lambda part: not hasattr(part, "debt_service"))
    supply = float(np.sum(macro.supply_revenue_feedback_billions))
    assert (
        f"With economic feedback it raises ${-view.dynamic_total:.1f}B: lower interest rates save "
        f"${-view.interest_on_existing_debt:.1f}B on the debt that is there anyway, the smaller debt saves "
        f"${-view.debt_service:.1f}B of interest, and lower output costs ${-view.feedback:.1f}B of revenue, "
        f"${-supply:.1f}B of it because of the smaller stock of equipment."
    ) in said
    costs = [_average_rise_in_cost(owner) for owner in OWNERS]
    output = supply_channel.supply_path(policy, result.baseline)[9]
    assert (
        f"it would cost {costs[0]:.1f}% more to use for corporations and {costs[1]:.1f}% more for "
        f"other owners, and output would be {-100 * output:.2f}% lower in 2035"
    ) in said


def test_a_projection_that_opens_after_2023_takes_that_years_gdp_from_an_older_one(monkeypatch):
    """Each projection's tables begin a year later than the last one's."""
    with on_edition("cbo_jan_2025"):
        older = bonus._gdp_of_2023()
    assert older != bonus._gdp_of_2023() == pytest.approx(older, rel=0.02)
    tables = dict(bonus.economic_tables())
    gdp = tables["cbo_feb_2026"]["nominal_gdp"]
    tables["cbo_feb_2026"] = {"nominal_gdp": {year: gdp[year] for year in gdp if year > 2023}}
    monkeypatch.setattr(bonus, "economic_tables", lambda: tables)
    assert bonus._gdp_of_2023() == older


def _average_rise_in_cost(owner: str) -> float:
    """Percent, weighted by what each kind of property earns."""
    earned = rises = 0.0
    for life, balance, stock, wear in bonus.stock_by_rule(owner):
        income = stock * (supply_channel.required_return() + wear)
        earned += income
        rises += income * bonus.rise_in_cost(owner, life, balance, 1.0)
    return 100 * rises / earned


# --- where the inputs come from ---------------------------------------------


def test_the_module_reads_no_published_score():
    source = Path(bonus.__file__).read_text(encoding="utf-8")
    for forbidden in ("cbo_scores", "preregistered", "CBO_SCORE_MAP", "official_10yr", "362.6", "362.7"):
        assert forbidden not in source, forbidden


def test_every_source_is_pinned_to_a_commit():
    rows = bonus._rows("sources.csv")
    assert len(rows) >= 10
    for row in rows:
        assert row["url"].startswith("https://raw.githubusercontent.com/US-CBO/"), row
        commit = row["url"].split("/")[5]
        assert len(commit) == 40 and set(commit) <= set("0123456789abcdef"), row
        assert len(row["sha256"]) == 64, row


def test_the_tables_can_be_built_again():
    """Needs the downloads: BUSINESS_INVESTMENT_SOURCES_DIR=<folder> (``--cache`` of the script)."""
    folder = os.environ.get("BUSINESS_INVESTMENT_SOURCES_DIR")
    if not folder:
        pytest.skip("the downloads are not in the repository")
    from scripts.build_business_investment import build

    for name, text in build(Path(folder)).items():
        assert (bonus.DATA_DIR / name).read_text(encoding="utf-8") == text, name
