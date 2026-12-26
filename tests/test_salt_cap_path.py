"""
The statutory SALT cap path, and the baseline each SALT reform is priced on.

Lane ``planning/lanes/SALT_current_law_baseline.md``. What these pin:

1. **The statute**, year by year and by filing status -- IRC 164(b)(6)-(7) as
   amended by P.L. 119-21 sec. 70120. A transcription error here moves a
   shipped preset, so every figure the statute states is asserted and the ones
   it computes are asserted against the 101 percent rule.
2. **The anchor**, which is what makes an extrapolation to a $40,000 cap
   checkable rather than invented: evaluated at the $10,000 cap the SOI
   `salt_limited` column was measured under, the fitted within-class
   distribution returns the published capped expenditure -- a number with no
   common ancestor with it.
3. **That each benchmark scores its own document's baseline**, and that the
   declaration in ``scenarios.SALT_SCORING_BASELINES`` and the scenario kwarg
   cannot drift apart.
4. **That no amount is typed in**: repealing the cap and ending the deduction
   are worked out from the tax returns on every baseline.
"""

from __future__ import annotations

import math

import pytest

from fiscal_model.baseline import APP_DEFAULT_START_YEAR
from fiscal_model.salt_itemizers import RestOfLaw, deduction_in
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.tax_expenditure_distributions import (
    load_capped_deduction_distribution,
)
from fiscal_model.tax_expenditures import (
    JCT_TAX_EXPENDITURES,
    SaltCapBaseline,
    create_eliminate_salt_deduction,
    create_enacted_salt_cap,
    create_keep_raised_salt_cap,
    create_repeal_salt_cap,
    salt_cap_at,
    salt_cap_schedule,
    salt_expenditure_billions,
    salt_uncapped_expenditure_billions,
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
from fiscal_model.validation.specialized_pl119_21 import build_provision_policy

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
    assert salt_expenditure_billions(
        SaltCapBaseline.LAPSED_CAP, 2026
    ) == pytest.approx(salt_uncapped_expenditure_billions())


def test_current_law_steps_down_at_the_2030_reversion():
    """The cliff a window-average of two constants cannot express."""
    raised = salt_expenditure_billions(SaltCapBaseline.CURRENT_LAW, 2029)
    reverted = salt_expenditure_billions(SaltCapBaseline.CURRENT_LAW, 2030)
    assert raised > reverted
    # The reverted level is the $10,000 world, with one year of base growth.
    assert reverted == pytest.approx(
        salt_expenditure_billions(SaltCapBaseline.PERMANENT_10K, 2030)
    )


def test_current_law_sits_between_the_other_two_while_the_raised_cap_binds():
    for year in (2026, 2027, 2028, 2029):
        capped = salt_expenditure_billions(SaltCapBaseline.PERMANENT_10K, year)
        current = salt_expenditure_billions(SaltCapBaseline.CURRENT_LAW, year)
        uncapped = salt_expenditure_billions(SaltCapBaseline.LAPSED_CAP, year)
        assert capped < current < uncapped


def test_a_nominal_cap_against_a_growing_base_bites_harder_each_year():
    """The statute indexes the cap at 1%/yr; the base grows at the record's 3%.

    So the *share* of the deduction the cap denies rises across a window with
    no new constant -- the mechanism a flat annual grown at 3% cannot carry.
    """
    growth = 1.0 + JCT_TAX_EXPENDITURES["salt"]["growth_rate"]
    shares = []
    for offset, year in enumerate(range(2030, 2036)):
        aging = growth**offset
        capped = salt_expenditure_billions(SaltCapBaseline.CURRENT_LAW, year, aging)
        uncapped = salt_uncapped_expenditure_billions(aging)
        shares.append(1.0 - capped / uncapped)
    assert shares == sorted(shares)
    assert shares[-1] > shares[0]


# ---------------------------------------------------------------------------
# 3. The anchor: the extrapolation is checkable
# ---------------------------------------------------------------------------


def test_at_the_observed_cap_the_fit_returns_the_published_capped_column():
    """Two numbers with no common ancestor, agreeing.

    The within-class dispersion is identified by SOI's own ``salt_limited``
    column, so evaluating it at $10,000 must return that column's value; the
    record's ``annual_cost = 25.0`` was transcribed from JCT and reaches this
    file by a different route entirely.
    """
    at_ten_thousand = salt_expenditure_billions(SaltCapBaseline.PERMANENT_10K, 2026)
    assert at_ten_thousand == pytest.approx(
        JCT_TAX_EXPENDITURES["salt"]["annual_cost"], rel=1e-3
    )
    assert salt_uncapped_expenditure_billions() == pytest.approx(
        JCT_TAX_EXPENDITURES["salt"]["annual_cost_no_cap"]
    )


def test_every_agi_class_admits_a_dispersion():
    """Every class's SALT dispersion is identified by the two published columns.

    A class that fell back to a point mass would be scored as if every return
    in it claimed the class average, which is the approximation this lane
    exists to remove.
    """
    distribution = load_capped_deduction_distribution()
    assert len(distribution.classes) == 22
    for bracket in distribution.classes:
        assert bracket.sigma is not None, bracket.agi_lower


def test_the_agi_fit_holds_wherever_a_phasedown_can_reach():
    """And falls back harmlessly where it cannot.

    A bounded Pareto on a narrow class cannot produce an arbitrary mean: on
    $5,000-$10,000 the highest mean it can reach is $6,931 and SOI publishes
    $7,777, so the class is flatter than Pareto and falls back to its own mean.
    Fifteen classes do, the $100,000-$200,000 one among them. That is not a
    defect and is not hidden: the phase-out range of every published SALT
    design lies above $250,000, so a class that falls back receives the same
    cap either way. Every class the phasedown reaches carries the fit.
    """
    distribution = load_capped_deduction_distribution()
    reachable = [c for c in distribution.classes if c.agi_lower >= 200_000]
    assert len(reachable) == 7
    for bracket in reachable:
        assert bracket.agi_alpha is not None, bracket.agi_lower
        assert len(bracket.agi_slices()) > 1
    for bracket in distribution.classes:
        if bracket.agi_alpha is None:
            assert bracket.agi_upper is not None
            assert bracket.agi_upper <= 200_000
            assert bracket.agi_slices() == ((1.0, bracket.agi_mean),)


def test_the_deductible_amount_is_monotone_in_the_cap():
    distribution = load_capped_deduction_distribution()
    levels = [
        distribution.deductible_benefit_billions(lambda _magi, c=cap: c)
        for cap in (5_000.0, 10_000.0, 20_000.0, 40_000.0, 100_000.0)
    ]
    assert levels == sorted(levels)
    assert levels[-1] < distribution.uncapped_benefit_billions()


def test_within_class_agi_dispersion_matters_at_the_phasedown_and_nowhere_else():
    """The refinement is taken because it is a step at a published boundary.

    SOI's $500,000-$1,000,000 class has a mean AGI of about $681,000, above the
    2026 phase-out completion of $606,333 -- so read at the class mean the
    whole class drops to $10,000 while the Pareto keeps part of it above.
    """
    distribution = load_capped_deduction_distribution()
    schedule = salt_cap_schedule(2026)

    def at_class_mean(bracket):
        """The same SALT dispersion, cap read once at the class's own mean AGI."""
        flat = schedule.cap_at(bracket.agi_mean)
        return bracket.deductible_benefit_billions(lambda _magi: flat)

    at_slices = distribution.deductible_benefit_billions(schedule.cap_at)
    at_means = sum(at_class_mean(b) for b in distribution.classes)
    assert at_slices > at_means
    # And only through the classes the phase-out range runs into: below
    # $500,000 the two agree exactly.
    below = [c for c in distribution.classes if c.agi_lower < 500_000]
    assert sum(
        c.deductible_benefit_billions(schedule.cap_at) for c in below
    ) == pytest.approx(sum(at_class_mean(c) for c in below))


# ---------------------------------------------------------------------------
# 4. Each benchmark scores its own document's baseline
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
    """The change in the deficit the engine books in each year."""
    result = FiscalPolicyScorer(
        start_year=APP_DEFAULT_START_YEAR, use_real_data=False
    ).score_policy(policy, dynamic=False)
    assert not any(result.behavioral_offset)
    return {
        int(year): float(effect)
        for year, effect in zip(result.years, result.final_deficit_effect, strict=True)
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
def test_each_year_books_its_own_two_costs(factory, before, after):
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
    assert sum(today.values()) == pytest.approx(1175.4, abs=0.1)


def test_the_cost_of_ending_the_cap_jumps_when_the_raised_cap_ends():
    """In 2030, and it follows CBO's incomes in the other years."""
    annual = _by_year(create_repeal_salt_cap())
    growth = {year: annual[year] / annual[year - 1] for year in annual if year > 2026}
    assert growth.pop(2030) > 1.5
    assert all(1.03 < rate < 1.07 for rate in growth.values()), growth


def test_the_enacted_cap_starts_in_2025_beside_the_joint_committees_score():
    """JCX-35-25 line 20 loses $946B over 2025 to 2034, a year before the site's window.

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
    assert scored.total_10_year_cost == pytest.approx(-957.3, abs=0.1)
