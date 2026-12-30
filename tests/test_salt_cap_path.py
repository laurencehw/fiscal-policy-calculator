"""
The statutory SALT cap path, and the baseline each SALT reform is priced on.

Lane ``planning/lanes/SALT_current_law_baseline.md``. What these pin:

1. **The statute**, year by year and by filing status -- IRC 164(b)(6)-(7) as
   amended by P.L. 119-21 sec. 70120. A transcription error here moves a
   shipped preset, so every figure the statute states is asserted and the ones
   it computes are asserted against the 101 percent rule.
2. **That each benchmark scores its own document's baseline**, and that the
   declaration in ``scenarios.SALT_SCORING_BASELINES`` and the scenario kwarg
   cannot drift apart.
3. **That no amount is typed in**: repealing the cap and ending the deduction
   are worked out from the tax returns on every baseline.
4. **The yearly amounts the rows quote** beside the published ones.
"""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from fiscal_model.salt_itemizers import RestOfLaw, deduction_in
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.tax_expenditures import (
    SaltCapBaseline,
    create_eliminate_salt_deduction,
    create_enacted_salt_cap,
    create_keep_raised_salt_cap,
    create_repeal_salt_cap,
    salt_cap_at,
    salt_cap_schedule,
)
from fiscal_model.tax_expenditures_core import (
    SALT_CAP_FLOOR,
    SALT_CAP_INDEXATION,
    SALT_PHASEDOWN_RATE,
    salt_cap_in_year,
)
from fiscal_model.validation.scenarios import (
    SALT_SCORING_BASELINES,
    TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE,
)
from fiscal_model.validation.scorecard import cached_default_scorecard
from fiscal_model.validation.specialized_pl119_21 import build_provision_policy

METHODS_DOCUMENT = Path(__file__).resolve().parents[1] / "docs" / "METHODOLOGY.md"

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")

# ---------------------------------------------------------------------------
# 1. The statute
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("year", "limitation", "threshold"),
    [
        # IRC 164(b)(7)(A)(i)(I)-(II) and the threshold amounts, stated.
        (2025, 40_000.00, 500_000.00),
        (2026, 40_400.00, 505_000.00),
        # (III): 101 percent of the preceding year, through 2029.
        (2027, 40_804.00, 510_050.00),
        (2028, 41_212.04, 515_150.50),
        (2029, 41_624.16, 520_302.005),
    ],
)
def test_the_raised_cap_years_are_the_statute(year, limitation, threshold):
    schedule = salt_cap_schedule(year)
    assert schedule.limitation_amount == pytest.approx(limitation, abs=0.005)
    assert schedule.threshold_amount == pytest.approx(threshold, abs=0.005)
    # "half the applicable limitation amount in the case of a married
    # individual filing a separate return" -- IRC 164(b)(6).
    assert schedule.limitation_amount_mfs == pytest.approx(limitation / 2, abs=0.005)
    assert schedule.threshold_amount_mfs == pytest.approx(threshold / 2, abs=0.005)


def test_the_indexation_is_one_percent_and_compounds():
    """Each step is 101 percent of the year before, not of 2026."""
    for year in (2027, 2028, 2029):
        assert salt_cap_schedule(year).limitation_amount == pytest.approx(
            salt_cap_schedule(year - 1).limitation_amount * (1 + SALT_CAP_INDEXATION)
        )


@pytest.mark.parametrize("year", [2018, 2024, 2030, 2035, 2040])
def test_outside_the_window_the_cap_is_ten_thousand_and_does_not_phase_down(year):
    """Both the pre-2025 law and the post-2029 reversion are the same figure."""
    schedule = salt_cap_schedule(year)
    assert schedule.limitation_amount == SALT_CAP_FLOOR
    assert schedule.threshold_amount is None
    assert schedule.cap_at(50_000_000.0) == SALT_CAP_FLOOR


def test_the_phasedown_is_thirty_percent_and_floors_at_ten_thousand():
    schedule = salt_cap_schedule(2026)
    assert schedule.cap_at(505_000.0) == pytest.approx(40_400.0)
    assert schedule.cap_at(555_000.0) == pytest.approx(
        40_400.0 - SALT_PHASEDOWN_RATE * 50_000.0
    )
    # Complete at MAGI = threshold + (limitation - floor) / 0.30.
    assert schedule.phasedown_complete_at == pytest.approx(606_333.3333, abs=1e-3)
    assert schedule.cap_at(606_333.34) == pytest.approx(SALT_CAP_FLOOR)
    assert schedule.cap_at(50_000_000.0) == SALT_CAP_FLOOR


def test_married_filing_separately_halves_both_sides_of_the_phasedown():
    schedule = salt_cap_schedule(2025)
    assert schedule.cap_at(250_000.0, married_filing_separately=True) == pytest.approx(
        20_000.0
    )
    assert schedule.cap_at(300_000.0, married_filing_separately=True) == pytest.approx(
        20_000.0 - SALT_PHASEDOWN_RATE * 50_000.0
    )
    # And floors at $5,000 rather than $10,000.
    assert schedule.cap_at(
        5_000_000.0, married_filing_separately=True
    ) == pytest.approx(SALT_CAP_FLOOR / 2)


# ---------------------------------------------------------------------------
# 2. The three baselines
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("year", [2025, 2026, 2029, 2030, 2035])
def test_permanent_ten_thousand_never_moves_and_never_phases_down(year):
    assert salt_cap_at(SaltCapBaseline.PERMANENT_10K, year, 0.0) == SALT_CAP_FLOOR
    assert (
        salt_cap_at(SaltCapBaseline.PERMANENT_10K, year, 50_000_000.0)
        == SALT_CAP_FLOOR
    )


def test_the_lapsed_baseline_is_uncapped_from_2026():
    """CBO Option 49: 'Beginning in 2026, deductions ... will not be limited.'"""
    assert salt_cap_at(SaltCapBaseline.LAPSED_CAP, 2025, 0.0) == SALT_CAP_FLOOR
    assert math.isinf(salt_cap_at(SaltCapBaseline.LAPSED_CAP, 2026, 0.0))
    assert salt_cap_in_year(SaltCapBaseline.LAPSED_CAP, 2026) is None


def _cost(baseline: SaltCapBaseline, year: int) -> float:
    return deduction_in(year, salt_cap_in_year(baseline, year)).cost


def test_the_deduction_costs_much_less_once_the_raised_cap_ends():
    """In 2030, when the cap is $10,000 again."""
    raised = _cost(SaltCapBaseline.CURRENT_LAW, 2029)
    reverted = _cost(SaltCapBaseline.CURRENT_LAW, 2030)
    assert reverted < 0.5 * raised
    assert reverted == _cost(SaltCapBaseline.PERMANENT_10K, 2030)


def test_current_law_sits_between_the_other_two_while_the_raised_cap_binds():
    for year in (2026, 2027, 2028, 2029):
        capped = _cost(SaltCapBaseline.PERMANENT_10K, year)
        current = _cost(SaltCapBaseline.CURRENT_LAW, year)
        uncapped = _cost(SaltCapBaseline.LAPSED_CAP, year)
        assert capped < current < uncapped


def test_a_flat_cap_against_growing_taxes_bites_harder_each_year():
    """From 2030 the cap stays at $10,000 while state and local taxes grow."""
    shares = [
        1.0 - _cost(SaltCapBaseline.CURRENT_LAW, year) / _cost(SaltCapBaseline.LAPSED_CAP, year)
        for year in range(2030, 2036)
    ]
    assert shares == sorted(shares)
    assert shares[-1] > shares[0]


# ---------------------------------------------------------------------------
# 3. Each benchmark scores its own document's baseline
# ---------------------------------------------------------------------------


def _scored_policy(benchmark_id: str):
    """The policy a comparison scores, built the way its runner builds it."""
    scenario = TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE.get(benchmark_id)
    if scenario is None:
        return build_provision_policy(benchmark_id)
    # A row's years follow from the policy's first year and nothing else.
    assert "window_first_year" not in scenario
    return scenario["policy_factory"](**scenario["kwargs"])


@pytest.mark.parametrize("benchmark_id", sorted(SALT_SCORING_BASELINES))
def test_each_comparison_scores_the_law_the_incomes_and_the_year_it_declares(benchmark_id):
    """The declaration went in one commit before the one that scored with it."""
    declared = SALT_SCORING_BASELINES[benchmark_id]
    policy = _scored_policy(benchmark_id)
    assert policy.salt_baseline is SaltCapBaseline(declared["baseline"])
    assert policy.salt_incomes == declared["incomes"]
    assert policy.salt_rest_of_law is RestOfLaw(declared["rest_of_law"])
    assert policy.start_year == declared["first_year"]
    assert declared["document"].strip()


@pytest.mark.parametrize("baseline", list(SaltCapBaseline))
@pytest.mark.parametrize("factory", [create_repeal_salt_cap, create_eliminate_salt_deduction])
def test_no_amount_is_typed_in_on_any_baseline(factory, baseline):
    """The -96.0 and 104.7 a year that two of these used to carry are gone.

    They had been set to reach $1,100B and -$1,200B, figures that better ones have
    since replaced (lane REVIEW-older-figures).
    """
    assert factory(salt_baseline=baseline).annual_revenue_change_billions is None


def test_the_app_default_is_current_law():
    for factory in (create_repeal_salt_cap, create_eliminate_salt_deduction):
        assert factory().salt_baseline is SaltCapBaseline.CURRENT_LAW


def _by_year(policy) -> dict[int, float]:
    """The change in the deficit of each tax year, before its money is put in fiscal years."""
    scorer = FiscalPolicyScorer(start_year=2026, use_real_data=False)
    result = scorer.score_policy(policy, dynamic=False)
    assert not any(result.behavioral_offset)
    return {
        int(year): -float(owed)
        for year, owed in zip(result.years, result.tax_years.static, strict=True)
    }


@pytest.mark.parametrize(
    ("factory", "before", "after"),
    [
        (create_repeal_salt_cap, SaltCapBaseline.CURRENT_LAW, None),
        (
            create_keep_raised_salt_cap,
            SaltCapBaseline.CURRENT_LAW,
            SaltCapBaseline.RAISED_CAP_PERMANENT,
        ),
        (create_enacted_salt_cap, SaltCapBaseline.LAPSED_CAP, SaltCapBaseline.CURRENT_LAW),
    ],
)
def test_each_year_has_its_own_two_costs(factory, before, after):
    """No year is another year grown at a rate, and nothing is added for a response."""
    for year, effect in _by_year(factory()).items():
        old = deduction_in(year, salt_cap_in_year(before, year)).cost
        new = deduction_in(year, None if after is None else salt_cap_in_year(after, year)).cost
        assert effect == pytest.approx(new - old, abs=1e-9), year


def test_ending_the_deduction_raises_all_that_it_costs():
    for year, effect in _by_year(create_eliminate_salt_deduction()).items():
        cost = deduction_in(year, salt_cap_in_year(SaltCapBaseline.CURRENT_LAW, year)).cost
        assert effect == pytest.approx(-cost, abs=1e-9), year


def test_repealing_the_cap_costs_less_only_while_the_raised_cap_lasts():
    """Current law differs from a permanent $10,000 cap in 2026-2029 and nowhere else.

    The raised cap already gives part of the relief in those four years. From 2030
    the cap is $10,000 again, so the two repeals are the same reform.
    """
    today = _by_year(create_repeal_salt_cap())
    always = _by_year(create_repeal_salt_cap(salt_baseline=SaltCapBaseline.PERMANENT_10K))
    for year in today:
        if year < 2030:
            assert today[year] < 0.85 * always[year], year
        else:
            assert today[year] == pytest.approx(always[year]), year
    assert sum(today.values()) == pytest.approx(1149.0, abs=0.1)


def test_the_cost_of_ending_the_cap_jumps_when_the_raised_cap_ends():
    """In 2030, and it follows CBO's incomes in the other years."""
    annual = _by_year(create_repeal_salt_cap())
    growth = {year: annual[year] / annual[year - 1] for year in annual if year > 2026}
    assert growth.pop(2030) > 1.45
    assert all(1.03 < rate < 1.07 for rate in growth.values()), growth


def test_the_money_of_a_tax_year_arrives_in_two_fiscal_years():
    """60% in its own fiscal year, as the Joint Committee had it for the 2017 law's changes
    to itemized deductions, and the rest in the next."""
    result = FiscalPolicyScorer(start_year=2026, use_real_data=False).score_policy(
        create_repeal_salt_cap(), dynamic=False
    )
    owed = -result.tax_years.static
    assert result.final_deficit_effect[0] == pytest.approx(0.6 * owed[0])
    assert list(result.final_deficit_effect[1:]) == pytest.approx(
        list(0.6 * owed[1:] + 0.4 * owed[:-1])
    )


def test_the_enacted_cap_starts_in_2025_beside_the_joint_committees_score():
    """JCX-35-25 line 20 raises $946B over 2025 to 2034, a year before the site's window.

    The method was fixed before this row was scored. That it lands this close is
    one reading and not a promise: the same method is far above Tax Foundation's
    score of ending the cap.
    """
    policy = _scored_policy("pl119_21_salt_cap_40k")
    scored = FiscalPolicyScorer(start_year=2025, use_real_data=False).score_policy(
        policy, dynamic=False
    )
    # In 2025 the $10,000 cap was still law, so the raised cap loses revenue. From
    # 2026 there would have been no cap, so it raises some.
    assert int(scored.years[0]) == 2025
    assert scored.final_deficit_effect[0] > 0.0
    assert all(effect < 0.0 for effect in scored.final_deficit_effect[1:])
    assert scored.total_10_year_cost == pytest.approx(-911.7, abs=0.1)


#: Published yearly amounts, 2025 to 2034, in billions of dollars. Penn Wharton,
#: 'Lifting the SALT Cap', Table 3; CBO, pub. 60557, Option 49; JCX-35-25, line 20.
PUBLISHED_BY_YEAR = {
    "repeal_salt_cap": (49, 102, 107, 112, 118, 124, 130, 136, 143, 149),
    "eliminate_salt": (-8.8, -89.2, -166.9, -168.4, -176.5, -184.7, -193.3, -202.1, -211.2, -220.0),
    "pl119_21_salt_cap_40k": (
        5.070, -31.617, -79.250, -80.000, -84.887, -106.768, -135.228, -137.484, -144.399, -151.647,
    ),
}


def _beside_published(policy_id: str) -> tuple[list[float], tuple[float, ...], str]:
    policy = _scored_policy(policy_id)
    scored = FiscalPolicyScorer(start_year=2025, use_real_data=False).score_policy(
        policy, dynamic=False
    )
    assert [int(year) for year in scored.years] == list(range(2025, 2035))
    rows = {entry.policy_id: entry for entry in cached_default_scorecard().entries}
    return (
        [float(effect) for effect in scored.final_deficit_effect],
        PUBLISHED_BY_YEAR[policy_id],
        " ".join(rows[policy_id].known_limitations),
    )


def test_penn_whartons_row_quotes_its_first_year_and_the_nine_after():
    ours, theirs, text = _beside_published("repeal_salt_cap")
    assert f"Penn Wharton has ${theirs[0]}B and the calculator ${ours[0]:.0f}B" in text
    assert "the calculator is 1% to 3% over Penn Wharton in every year" in text
    over = [a / b - 1 for a, b in zip(ours[1:], theirs[1:], strict=True)]
    assert (round(min(over), 2), round(max(over), 2)) == (0.01, 0.03)


def test_cbos_row_quotes_its_first_two_years_and_the_eight_after():
    ours, theirs, text = _beside_published("eliminate_salt")
    assert f"CBO has ${-sum(theirs[:2]):.0f}B and the calculator ${-sum(ours[:2]):.0f}B" in text
    more = sum(ours[2:]) / sum(theirs[2:]) - 1
    assert (
        f"From 2027 on the calculator has {more:.0%} more than CBO in all, "
        "and no year is more than 4% off."
    ) in text
    # The methods document uses this row as its check on when the money arrives.
    methods = " ".join(METHODS_DOCUMENT.read_text(encoding="utf-8").split())
    assert (
        f"For fiscal 2025 and 2026 together CBO has ${-sum(theirs[:2]):.0f}B and the calculator "
        f"${-sum(ours[:2]):.0f}B. After that every year is within 4%."
    ) in methods
    assert all(abs(a / b - 1) < 0.04 for a, b in zip(ours[2:], theirs[2:], strict=True))


def test_the_joint_committees_row_quotes_2025_and_the_eight_years_from_2027():
    ours, theirs, text = _beside_published("pl119_21_salt_cap_40k")
    assert f"${ours[0]:.1f}B of that loss in fiscal 2025" in text
    assert f"has ${theirs[0]:.1f}B in 2025" in text
    under = 1 - sum(ours[2:]) / sum(theirs[2:])
    assert f"calculator's total is {under:.0%} under the Joint Committee's" in text


def test_todays_row_quotes_how_close_the_other_two_are():
    rows = {entry.policy_id: entry for entry in cached_default_scorecard().entries}
    text = " ".join(rows["salt_cap_repeal_current_law"].known_limitations)
    assert "within 4% of two other published estimates" in text
    for policy_id in ("pl119_21_salt_cap_40k", "repeal_salt_cap"):
        assert abs(rows[policy_id].percent_difference) < 4.0
    # Tax Foundation, 'One Big Beautiful Bill Act Tax Policies' (September 2025), Table 1.
    assert f"{1 - 816.5 / 946.209:.0%} below the Joint Committee's" in text
