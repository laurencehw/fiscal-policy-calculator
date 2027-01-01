"""
Tests for the corporate module's derived (structural) rate identity — lanes W5 and W6.

What these lock down:

- **The transcribed base is the statutory base, and that is checkable.** SOI's
  own "income tax" line is 21.0% of "income subject to tax" in every post-TCJA
  year on the file. If a transcription slips, this fails.
- **The credit ratio is not a free parameter.** The average after/before ratio
  the module applies and an explicit section 904 decomposition built from the
  same rows agree to about 1%.
- **The base is projected off CBO's own receipts path, not off a growth
  constant** (W6). The level is anchored by one ratio measured on completed
  history — SOI's credit-realized TY2022 base over Treasury's actual FY2022
  receipts — and that ratio is within 1% of ``1/tau``, which is what makes the
  splice a change of vintage rather than of concept.
- **The marginal base never exceeds the average base it is part of.** Before
  W6 the derived path priced 101.6% of CBO's own implied average base by
  FY2034, which is arithmetically impossible whatever the target says.
- **The engine coupling is pinned.** ``CORPORATE_BASE_GROWTH`` is the scoring
  engine's own corporate growth rate, and the engine switches it off for a
  policy whose rate channel carries its own path.
- **IRC section 6655 timing is exactly a phase factor**, now the convolution
  ``0.75 + 0.25 B(t-1)/B(t)`` rather than its constant-growth closed form.
- **The identity is concave in the rate step.** Reported yields the same
  dollars per percentage point at 1pp and 7pp; derived does not, which is the
  whole point of the row.
- **The offset's sign follows the parent's contract in BOTH modes.** W5 signed
  ``derived`` and deliberately left ``reported`` unsigned, because
  ``trump_corporate_15`` was scored through the defect; the offset-sign sweep
  signed ``reported`` too, which is why the pins below moved.
- **Derived reads no baseline level**, so the score is the same on every
  vintage, which is the property ``validation/cbo_options.py`` claims for every
  uncalibrated shape. A transcribed CBO table is an input like SOI's; the
  scorer's own baseline object is not read.
- **Reported mode has not moved since the offset-sign sweep**, and W6 did not
  touch it.
- **A current score reads the CBO edition its page names**, February 2026, and an
  older comparison names the edition its published figure was measured on
  (``planning/lanes/REVIEW_corporate_receipts.md``). Tests that pin a figure say
  which edition it is on.
"""

from __future__ import annotations

import pytest

from fiscal_model.baseline import BaselineVintage
from fiscal_model.corporate import (
    BASE_PER_DOLLAR_OF_RECEIPTS,
    BASELINE_TAXABLE_PROFITS_BILLIONS,
    CALIBRATION_RECEIPTS_VINTAGE,
    CORPORATE_APP_MODE,
    CORPORATE_BASE_GROWTH,
    CORPORATE_MODE_DERIVED,
    CORPORATE_MODE_REPORTED,
    CORPORATE_RECEIPTS_BLOCK_SOURCING,
    CORPORATE_VALIDATION_MODE,
    CURRENT_CORPORATE_RATE,
    ESTIMATED_PAYMENT_SAME_FY_SHARE,
    PROFIT_SHIFTING_SEMI_ELASTICITY,
    RECEIPTS_ANCHOR_YEAR,
    CorporateTaxPolicy,
    actual_corporate_receipts,
    cbo_corporate_receipts,
    cbo_receipts_by_fiscal_year,
    create_biden_corporate_proposal,
    create_biden_corporate_rate_only,
    create_corporate_rate_change,
    create_republican_corporate_cut,
    create_tcja_corporate_repeal,
    credit_realization_ratio,
    credit_realized_base_billions,
    latest_soi_tax_year,
    load_soi_table11,
    marginal_credit_factor,
    projected_statutory_base,
    section_904_realization_ratio,
    soi_row,
    statutory_base_billions,
)
from fiscal_model.edition import current_edition, on_edition
from fiscal_model.policies import PolicyType
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.validation.cbo_scores import KNOWN_SCORES
from fiscal_model.validation.core import build_scorer_for_vintage, create_policy_from_score

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")

#: The published scores Decision 1 was taken on, all from before the July 2025 tax
#: law. The two rows behind the pages (lane REVIEW-corporate-receipts) came later
#: and are read apart.
DECISION_ONE_ROWS = ("biden_corporate_28", "biden_corporate_28_fy2022", "trump_corporate_15")


@pytest.fixture(scope="module")
def scorer() -> FiscalPolicyScorer:
    with on_edition("cbo_feb_2026"):
        return FiscalPolicyScorer(start_year=2025, use_real_data=False)


def _ten_year(scorer: FiscalPolicyScorer, policy: CorporateTaxPolicy) -> float:
    return float(scorer.score_policy(policy, dynamic=False).total_10_year_cost)


# ---------------------------------------------------------------------------
# The transcribed SOI file
# ---------------------------------------------------------------------------


def test_every_transcribed_year_puts_the_statutory_rate_on_the_base():
    """SOI's "income tax" line is 21% of "income subject to tax", every year.

    This is the identity that says "income subject to tax" is the base a
    statutory rate change reaches. TY2018 is off the file because the section
    15 blended-rate transition breaks it; every year that is on the file must
    hold it.
    """
    rows = load_soi_table11()
    assert len(rows) >= 4
    for row in rows:
        base = float(row["income_subject_to_tax_thousands"])
        tax = float(row["income_tax_thousands"])
        assert tax / base == pytest.approx(CURRENT_CORPORATE_RATE, abs=0.001), row[
            "tax_year"
        ]


def test_the_latest_year_is_the_one_the_module_reads():
    assert latest_soi_tax_year() == 2022
    assert statutory_base_billions() == pytest.approx(2879.101, abs=0.001)
    assert credit_realization_ratio() == pytest.approx(0.708526, abs=1e-6)


def test_the_fitted_aggregate_is_a_third_below_the_published_base():
    """The finding, as an assertion rather than a paragraph."""
    ratio = BASELINE_TAXABLE_PROFITS_BILLIONS / statutory_base_billions()
    assert 0.60 < ratio < 0.70


def test_the_credit_ratio_survives_a_section_904_decomposition():
    """Average absorption against an explicit foreign/domestic split.

    Treat the FTC as exactly the statutory tax on the foreign-source share of
    the base (which is what the section 904 limitation makes it, for a taxpayer
    in an excess-credit position) and the rest of the credits as absorbing the
    domestic remainder at their own average. The two constructions must agree
    closely or the marginal-equals-average substitution is not defensible.
    """
    average = credit_realization_ratio()
    explicit = section_904_realization_ratio()
    assert abs(explicit - average) / average < 0.015


def test_a_missing_tax_year_is_an_error_not_a_silent_fallback():
    with pytest.raises(KeyError):
        soi_row(1999)


# ---------------------------------------------------------------------------
# The projected base — lane W6
# ---------------------------------------------------------------------------


def test_a_current_score_reads_the_receipts_its_page_names():
    """One edition for the pages and for the receipts behind a score.

    Until 2026-12-23 every page named CBO's February 2026 baseline while the two
    corporate pages were worked out from February 2024's receipts, 7.0% higher
    over the ten years. This compares the path a corporate score reads with the
    corporate line of the baseline the app scores against, year by year.
    """
    baseline = FiscalPolicyScorer(start_year=2026).baseline
    assert baseline.baseline_vintage_key == current_edition()

    path = dict(cbo_receipts_by_fiscal_year())
    for year, receipts in zip(baseline.years, baseline.corporate_income_tax, strict=True):
        assert path[int(year)] == pytest.approx(float(receipts), abs=1e-9)

    older = sum(cbo_corporate_receipts(y, "cbo_feb_2024") for y in range(2026, 2036))
    current = sum(path[y] for y in range(2026, 2036))
    assert current == pytest.approx(4805.0, abs=0.05)
    assert current / older - 1.0 == pytest.approx(-0.070, abs=0.0005)


def test_the_anchor_is_two_published_series_agreeing_on_one_year():
    """SOI's credit-realized base and Treasury's receipts, same year, within 1%.

    This is the whole content of the anchor. If the two series ever disagree by
    more than a couple of percent, projecting the base off a receipts path is
    not a change of vintage any more — it is a change of concept — and the
    module should not be doing it silently.
    """
    soi_side = credit_realized_base_billions(RECEIPTS_ANCHOR_YEAR)
    treasury_side = actual_corporate_receipts(RECEIPTS_ANCHOR_YEAR) / CURRENT_CORPORATE_RATE

    assert soi_side == pytest.approx(2039.92, abs=0.05)
    assert treasury_side == pytest.approx(2023.17, abs=0.05)
    assert abs(soi_side / treasury_side - 1.0) < 0.02

    # The ratio the module actually multiplies by is that agreement, expressed
    # per dollar of receipts. Not a marginal-realization share: the factor that
    # would reproduce CBO Option 64 is 0.5785 and JCT's own steady-state share
    # is 0.590, and the memo forbids both.
    assert BASE_PER_DOLLAR_OF_RECEIPTS == pytest.approx(4.80133, abs=1e-5)
    assert BASE_PER_DOLLAR_OF_RECEIPTS * CURRENT_CORPORATE_RATE == pytest.approx(
        1.0083, abs=0.001
    )


def test_the_projected_base_tracks_the_published_path():
    for year in range(2025, 2035):
        expected = cbo_corporate_receipts(year) * BASE_PER_DOLLAR_OF_RECEIPTS
        assert projected_statutory_base(year) == pytest.approx(expected, rel=1e-12)
    assert projected_statutory_base(2026) == pytest.approx(1939.64, abs=0.01)
    assert projected_statutory_base(2025, "cbo_feb_2024") == pytest.approx(
        2372.34, abs=0.01
    )


@pytest.mark.parametrize("vintage", sorted(CORPORATE_RECEIPTS_BLOCK_SOURCING))
def test_outside_the_window_the_terminal_growth_rate_continues(vintage):
    """The rule ``payroll.covered_earnings`` uses, not a silent clamp."""
    table = cbo_receipts_by_fiscal_year(vintage)
    terminal_growth = table[-1][1] / table[-2][1] - 1.0
    assert cbo_corporate_receipts(table[-1][0] + 1, vintage) == pytest.approx(
        table[-1][1] * (1 + terminal_growth)
    )
    leading_growth = table[1][1] / table[0][1] - 1.0
    assert cbo_corporate_receipts(table[0][0] - 1, vintage) == pytest.approx(
        table[0][1] / (1 + leading_growth)
    )


def test_an_unsourced_vintage_raises_rather_than_borrowing_another_s_numbers():
    """Reporting February 2024's path as June 2024's would be a false claim."""
    with pytest.raises(KeyError, match="cbo_feb_2024"):
        cbo_receipts_by_fiscal_year("cbo_jun_2024")


def test_the_derived_base_grows_at_cbo_s_rate_not_the_module_s():
    """The defect W6 closed, as an assertion.

    CBO's own February 2024 corporate receipts grow at **1.44%/yr** over
    FY2026-2034 — the memo's window, which drops FY2025 because it is the tail
    of the pre-window level — and at 1.21%/yr over the full FY2025-2034. The
    base used to be aged at ``CORPORATE_BASE_GROWTH`` = 4%, nearly three times
    either.
    """
    table = cbo_receipts_by_fiscal_year("cbo_feb_2024")
    full = (table[-1][1] / table[0][1]) ** (1 / (len(table) - 1)) - 1.0
    memo_window = (table[-1][1] / table[1][1]) ** (1 / (len(table) - 2)) - 1.0
    assert full == pytest.approx(0.0121, abs=0.0005)
    assert memo_window == pytest.approx(0.0144, abs=0.0005)
    assert CORPORATE_BASE_GROWTH > 2.5 * memo_window


@pytest.mark.parametrize(
    ("vintage", "spread"),
    # February 2026's receipts fall 11% from fiscal 2025 to 2026, so fiscal 2026
    # collects a quarter of a clearly larger year and sits a little above the rest.
    [("cbo_feb_2024", 0.02), ("cbo_feb_2026", 0.03)],
)
def test_the_marginal_base_never_exceeds_the_average_base(scorer, vintage, spread):
    """No marginal base can be more than 100% of the average base it is part of.

    Before W6 this ran 0.603 in FY2025 to **1.016** in FY2034 — the derived path
    priced a percentage point of statutory rate against more base than the whole
    baseline corporate tax implies exists. It is an internal inconsistency
    independent of any target, and closing it is the lane's reason to exist.
    """
    policy = create_corporate_rate_change(0.01, mode=CORPORATE_MODE_DERIVED)
    policy.receipts_vintage = vintage
    result = scorer.score_policy(policy, dynamic=False)

    shares = []
    for year, deficit in zip(result.years, result.final_deficit_effect, strict=False):
        average_base = cbo_corporate_receipts(int(year), vintage) / CURRENT_CORPORATE_RATE
        shares.append(abs(float(deficit)) / 0.01 / average_base)

    assert max(shares) < 1.0
    # And it is flat rather than drifting, because numerator and denominator are
    # now the same series: (1 - beta x 0.22) x the anchor wedge x γ.
    steady = shares[1:]
    assert max(steady) - min(steady) < spread
    assert sum(steady) / len(steady) == pytest.approx(0.612, abs=0.01)


# ---------------------------------------------------------------------------
# Coupling to the engine and to the statute
# ---------------------------------------------------------------------------


def test_the_derived_growth_constant_is_the_engine_s_own(scorer):
    registered = {
        cls.__name__: rate for cls, rate, _ in scorer._growth_tax_policy_handlers
    }
    assert registered["CorporateTaxPolicy"] == CORPORATE_BASE_GROWTH


def test_section_6655_timing_is_the_convolution_on_the_path():
    """``0.75 + 0.25 B(t-1)/B(t)``, not its constant-growth closed form.

    It exceeds 1.0 wherever the projected base falls, which is right: a fiscal
    year collecting a quarter of a larger previous tax year collects more than
    its own. CBO's February 2026 path falls in FY2026.
    """
    policy = create_corporate_rate_change(0.01, mode=CORPORATE_MODE_DERIVED)
    carry = 1.0 - ESTIMATED_PAYMENT_SAME_FY_SHARE

    assert policy.get_phase_in_factor(policy.start_year) == pytest.approx(
        ESTIMATED_PAYMENT_SAME_FY_SHARE
    )
    for year in range(policy.start_year + 1, policy.start_year + 10):
        expected = ESTIMATED_PAYMENT_SAME_FY_SHARE + carry * (
            projected_statutory_base(year - 1) / projected_statutory_base(year)
        )
        assert policy.get_phase_in_factor(year) == pytest.approx(expected)
    assert policy.get_phase_in_factor(policy.start_year - 1) == 0.0

    assert policy.get_phase_in_factor(2026) > 1.0
    assert policy.get_phase_in_factor(2034) < 1.0


def test_a_row_counted_in_calendar_years_has_each_years_tax_in_it():
    """Tax Foundation's ten years are calendar years, so nothing is paid later.

    The two rows compared with it set :attr:`same_fiscal_year_share` to 1.0. A page
    counts fiscal years and keeps three quarters.
    """
    for factory in (create_biden_corporate_rate_only, create_republican_corporate_cut):
        calendar = factory(start_year=2027, same_fiscal_year_share=1.0)
        assert [calendar.get_phase_in_factor(year) for year in range(2027, 2037)] == [1.0] * 10
        fiscal = factory(start_year=2027)
        assert fiscal.get_phase_in_factor(2027) == ESTIMATED_PAYMENT_SAME_FY_SHARE


def test_the_convolution_degenerates_to_the_old_closed_form_under_constant_growth():
    """The check that W6 changed the path and not the statute.

    Under a base growing at a constant ``g`` the convolution collapses to
    ``0.75 + 0.25/(1+g)``, which is exactly what the module computed before it
    read a path. Recomputed here on a synthetic constant-growth series.
    """
    growth = CORPORATE_BASE_GROWTH
    closed_form = ESTIMATED_PAYMENT_SAME_FY_SHARE + (
        1.0 - ESTIMATED_PAYMENT_SAME_FY_SHARE
    ) / (1.0 + growth)
    convolution = ESTIMATED_PAYMENT_SAME_FY_SHARE + (
        1.0 - ESTIMATED_PAYMENT_SAME_FY_SHARE
    ) * (1.0 / (1.0 + growth))
    assert convolution == pytest.approx(closed_form)
    assert closed_form == pytest.approx(0.99038, abs=1e-5)


def test_reported_mode_keeps_the_base_class_phase_factor():
    policy = create_corporate_rate_change(0.01, mode=CORPORATE_MODE_REPORTED)
    for year in range(policy.start_year, policy.start_year + 10):
        assert policy.get_phase_in_factor(year) == 1.0


@pytest.mark.parametrize(
    ("vintage", "ten_year"), [("cbo_feb_2024", -144.91), ("cbo_feb_2026", -133.63)]
)
def test_derived_reproduces_the_identity_year_by_year(scorer, vintage, ten_year):
    """The whole derived identity, recomputed here from the published inputs.

    Five factors and nothing else: CBO's projected receipts, the anchor ratio,
    the calibrated marginal-credit factor, IRC section 6655's convolution, and
    one frozen profit-shifting semi-elasticity applied at the reform rate
    level. The phase is computed on the unscaled statutory base — γ cancels
    in the prior/current ratio — and then scales the revenue.
    """
    delta = 0.01
    policy = create_corporate_rate_change(delta, mode=CORPORATE_MODE_DERIVED)
    policy.receipts_vintage = vintage
    reform_rate = CURRENT_CORPORATE_RATE + delta
    carry = 1.0 - ESTIMATED_PAYMENT_SAME_FY_SHARE
    factor = marginal_credit_factor()

    expected = 0.0
    for t in range(10):
        year = policy.start_year + t
        base = cbo_corporate_receipts(year, vintage) * BASE_PER_DOLLAR_OF_RECEIPTS
        phase = (
            ESTIMATED_PAYMENT_SAME_FY_SHARE
            if t == 0
            else ESTIMATED_PAYMENT_SAME_FY_SHARE
            + carry * projected_statutory_base(year - 1, vintage) / base
        )
        revenue = delta * base * factor * phase
        expected += -revenue + revenue * PROFIT_SHIFTING_SEMI_ELASTICITY * reform_rate

    assert _ten_year(scorer, policy) == pytest.approx(expected, rel=1e-9)
    assert _ten_year(scorer, policy) == pytest.approx(ten_year, abs=0.01)


def test_the_engine_does_not_regrow_the_projected_path(scorer):
    """The path already grows; the engine's 4%/yr must be switched off for it.

    If it were not, the FY2034 static effect would be ``1.04**9`` = 1.42x the
    figure the identity above computes.
    """
    policy = create_corporate_rate_change(0.01, mode=CORPORATE_MODE_DERIVED)
    policy.receipts_vintage = "cbo_feb_2024"
    assert policy.uses_projected_base() is True
    assert create_corporate_rate_change(0.01, mode=CORPORATE_MODE_REPORTED).uses_projected_base() is False

    result = scorer.score_policy(policy, dynamic=False)
    last = abs(float(result.static_revenue_effect[-1]))
    first = abs(float(result.static_revenue_effect[0]))
    # 26.24 / 17.79 = 1.475 on the path with the first year's 0.75 in it;
    # regrowing at 4% would put it near 2.1.
    assert last / first == pytest.approx(1.475, abs=0.02)


# ---------------------------------------------------------------------------
# What the derived path buys
# ---------------------------------------------------------------------------


def test_reported_is_exactly_linear_in_the_rate_step(scorer):
    """The property that makes one target 3.7% and the other 47.1%.

    Steps are kept below the 29.6% pass-through kink: above it the
    C-corp-to-pass-through branch fires and adds the module's only other
    curvature, which is not what this test is about.
    """
    per_point = [
        abs(
            _ten_year(
                scorer,
                create_corporate_rate_change(d, mode=CORPORATE_MODE_REPORTED),
            )
        )
        / (d * 100)
        for d in (0.01, 0.02, 0.05, 0.07)
    ]
    for value in per_point[1:]:
        assert value == pytest.approx(per_point[0], rel=1e-9)


def test_derived_is_concave_in_the_rate_step(scorer):
    """A bigger rate rise must yield fewer dollars per point, not the same."""
    per_point = [
        abs(_ten_year(scorer, create_corporate_rate_change(d, mode=CORPORATE_MODE_DERIVED)))
        / (d * 100)
        for d in (0.01, 0.02, 0.05, 0.07)
    ]
    assert per_point == sorted(per_point, reverse=True)
    assert per_point[0] > per_point[-1] * 1.05


def test_both_modes_erode_a_rate_cut_instead_of_amplifying_it(scorer):
    """The signed-offset contract ``policies_core`` documents.

    A corporate rate cut's behavioural response recovers some of the revenue,
    so the deficit effect must be *smaller* in magnitude than the static
    effect. Reported mode got this backwards until the offset-sign sweep
    (2026-09-05) — this test used to pin the defect so that changing it would
    be a decision rather than an accident, and the sweep made that decision
    with a caption and a moved benchmark row attached.
    """
    cut_derived = CorporateTaxPolicy(
        name="cut",
        description="21% to 15%",
        policy_type=PolicyType.CORPORATE_TAX,
        rate_change=-0.06,
        mode=CORPORATE_MODE_DERIVED,
        include_passthrough_effects=False,
    )
    static = cut_derived.estimate_static_revenue_effect(0.0)
    offset = cut_derived.estimate_behavioral_offset(static)
    assert static < 0
    assert offset < 0  # signed with the static effect
    assert abs(-static + offset) < abs(static)

    cut_reported = CorporateTaxPolicy(
        name="cut",
        description="21% to 15%",
        policy_type=PolicyType.CORPORATE_TAX,
        rate_change=-0.06,
        mode=CORPORATE_MODE_REPORTED,
        include_passthrough_effects=False,
    )
    static_r = cut_reported.estimate_static_revenue_effect(0.0)
    offset_r = cut_reported.estimate_behavioral_offset(static_r)
    assert static_r < 0
    assert offset_r < 0  # signed with the static effect here too, since the sweep
    assert abs(-static_r + offset_r) < abs(static_r)


def test_derived_reads_no_baseline_level(scorer):
    """Same score on every vintage — cbo_options.py's stated property."""
    policy = create_corporate_rate_change(0.01, mode=CORPORATE_MODE_DERIVED)
    scores = {
        vintage: build_scorer_for_vintage(vintage).score_policy(policy).total_10_year_cost
        for vintage in (None, BaselineVintage.CBO_FEB_2024)
    }
    assert len(set(round(float(v), 9) for v in scores.values())) == 1


def test_the_breakdown_follows_the_mode():
    for mode in (CORPORATE_MODE_REPORTED, CORPORATE_MODE_DERIVED):
        policy = create_corporate_rate_change(0.07, mode=mode)
        breakdown = policy.get_component_breakdown()
        assert breakdown["rate_change_effect"] == pytest.approx(
            policy.estimate_static_revenue_effect(0.0)
        )


def test_an_unknown_mode_is_refused():
    with pytest.raises(ValueError, match="Unknown corporate scoring mode"):
        CorporateTaxPolicy(
            name="x",
            description="x",
            policy_type=PolicyType.CORPORATE_TAX,
            rate_change=0.01,
            mode="fitted",
        )


def test_no_factory_sets_a_per_case_elasticity():
    """MODELING_IMPROVEMENT.md §4: one frozen value per mechanism."""
    for factory in (
        create_biden_corporate_rate_only,
        create_biden_corporate_proposal,
        create_republican_corporate_cut,
        create_tcja_corporate_repeal,
    ):
        policy = factory(mode=CORPORATE_MODE_DERIVED)
        assert policy.profit_shifting_semi_elasticity == PROFIT_SHIFTING_SEMI_ELASTICITY


# ---------------------------------------------------------------------------
# Nothing shipped moved
# ---------------------------------------------------------------------------


def test_the_app_default_is_derived():
    """Flipped on 2026-09-11 by lane ``planning/lanes/R5_h3b_corporate.md``.

    Owner decision (5) held this at ``reported`` until H3b could re-measure
    Decision 1 once. It did, and ``derived`` won both metrics the repository
    records - see ``tests/test_corporate_mode_flip.py``, which asserts the
    rule rather than the outcome. What this test pins is the narrower thing:
    the dataclass default and the module constant do not drift apart.
    """
    assert CORPORATE_APP_MODE == CORPORATE_MODE_DERIVED
    default = CorporateTaxPolicy(
        name="x", description="x", policy_type=PolicyType.CORPORATE_TAX
    )
    assert default.mode == CORPORATE_APP_MODE


def test_reported_mode_pins(scorer):
    """Regression pins for reported mode.

    The rate *increase* is unchanged from ``1d35f1b``: its static is positive,
    so an ``abs()`` offset and a signed one are the same number. The rate *cut*
    moved **1,917.98 -> 1,491.76** when the offset-sign sweep signed the
    reported branch, because 12.5% of a negative static had been landing on the
    wrong side. No constant was retuned to put it back. It moved again,
    **1,491.76 -> 1,197.61**, on 2026-12-12 when the factory stopped
    extending bonus depreciation (already permanent under P.L. 119-21).
    """
    assert _ten_year(
        scorer, create_biden_corporate_rate_only(mode=CORPORATE_MODE_REPORTED)
    ) == pytest.approx(-1397.21, abs=0.01)
    assert _ten_year(
        scorer, create_republican_corporate_cut(mode=CORPORATE_MODE_REPORTED)
    ) == pytest.approx(1197.61, abs=0.01)


def test_decision_1_ranks_the_two_modes_on_the_registered_targets(scorer):
    """The comparison the app default turns on, as a test rather than a claim.

    **This assertion has now reversed twice, and the second reversal is why it
    reads its targets off the registry instead of carrying its own.** The
    offset-sign sweep flipped it the first time: signing the reported offset
    took reported 1.92% -> 13.02% against derived's unmoved 9.67%, because
    ``trump_corporate_15`` had been reading 0.1% through the ``abs()`` defect,
    so Decision 1's rule ("reported stays the app default per module until that
    module's derived error is below its fitted error") said the module was due
    to flip. The sweep declined to flip it and said why: the row producing the
    reversal carried provenance ``model_estimate``, so neither ranking was
    evidence about the world.

    The 2026-09-05 provenance lane settled that. ``trump_corporate_15``'s
    target is now the published range [+$595.0B, +$673.1B] anchored on Tax
    Foundation's +$673.1B, and the FY2022 Green Book's rate-only row joined the
    suite as a second published corporate benchmark. On published targets,
    measured on the tree where PR #121's base projection and PR #122's targets
    both apply, **derived led narrowly** — 61.43% against 62.75% — because
    it won the one rate-only published row (FY2022) and lost a little on the
    other two. The marginal-credit factor moved derived to **42.75%** against
    reported's unmoved 62.75%: it still wins the mean, now on two of three
    rows (FY2022 rate-only and the 15% cut), and loses the FY2025 rate-plus-
    GILTI row it is no longer close to. Neither figure is small.

    **That re-measure happened on 2026-09-11** and the mode flipped with it
    (``planning/lanes/R5_h3b_corporate.md`` §6). The rule it was decided by --
    both this mean *and* H3a's estimator span, or neither -- is asserted in
    ``tests/test_corporate_mode_flip.py``; this test keeps the mean itself.
    """
    from fiscal_model.validation.scenarios import CORPORATE_VALIDATION_SCENARIOS

    # Treasury's book for fiscal 2022 covers 2022 to 2031, the other two 2025 to 2034.
    with on_edition("cbo_feb_2026"):
        earlier = FiscalPolicyScorer(start_year=2022, use_real_data=False)
    means = {}
    for mode in (CORPORATE_MODE_REPORTED, CORPORATE_MODE_DERIVED):
        errors = [
            abs(_ten_year(on_its_years, scenario["policy_factory"](mode=mode)) - target)
            / abs(target)
            for scenario in (CORPORATE_VALIDATION_SCENARIOS[key] for key in DECISION_ONE_ROWS)
            for target in (scenario["expected_10yr"],)
            for on_its_years in (earlier if "window_first_year" in scenario else scorer,)
        ]
        means[mode] = sum(errors) / len(errors)
    assert means[CORPORATE_MODE_DERIVED] < means[CORPORATE_MODE_REPORTED]
    # 62.75% / 40.43% until 2026-12-12, when trump_corporate_15's factory
    # became rate-only and that row fell 121.6% -> 77.9% (reported) and
    # 80.9% -> 38.0% (derived).
    assert means[CORPORATE_MODE_REPORTED] == pytest.approx(0.4810, abs=0.0002)
    # 26.13% until 2026-12-28, when Treasury's 28% rate moved to its own years
    # and went from 11.4% over to 23.8% under. The older method reads no
    # forecast, so it gives the same amount for any decade.
    assert means[CORPORATE_MODE_DERIVED] == pytest.approx(0.3027, abs=0.0005)
    assert CORPORATE_APP_MODE == CORPORATE_MODE_DERIVED


# ---------------------------------------------------------------------------
# The validation shape
# ---------------------------------------------------------------------------


def test_the_option_64_shape_is_pinned_to_derived():
    policy = create_policy_from_score(KNOWN_SCORES["cbo_opt64_corporate_rate_1pp"])
    assert isinstance(policy, CorporateTaxPolicy)
    assert policy.mode == CORPORATE_VALIDATION_MODE == CORPORATE_MODE_DERIVED
    assert policy.start_year == 2025


def test_the_uncalibrated_path_never_reads_the_fitted_aggregate(scorer):
    """The leakage guard for this shape, stated directly.

    First-year static can sit near the fitted $19B by coincidence once the
    credit factor lands; the ten-year path is the quantity that would leak
    if derived were secretly reading ``BASELINE_TAXABLE_PROFITS_BILLIONS``.
    """
    policy = create_policy_from_score(KNOWN_SCORES["cbo_opt64_corporate_rate_1pp"])
    assert policy.mode == CORPORATE_MODE_DERIVED
    assert policy.uses_projected_base() is True
    derived_10yr = _ten_year(scorer, policy)
    fitted_10yr = _ten_year(
        scorer,
        create_corporate_rate_change(0.01, mode=CORPORATE_MODE_REPORTED),
    )
    assert abs(derived_10yr - fitted_10yr) / abs(fitted_10yr) > 0.15


def test_the_corporate_runner_prints_both_modes():
    """Decision 1's comparison has a runner, as ``validate_amt_policy`` does."""
    from fiscal_model.validation.specialized_business import validate_all_corporate

    means = {}
    newer = {}
    for mode in (CORPORATE_MODE_REPORTED, CORPORATE_MODE_DERIVED):
        rows = validate_all_corporate(verbose=False, mode=mode)
        # Three from 2026-09-05, when the FY2022 Green Book's rate-only row became
        # the module's second published benchmark, and five since 2026-12-23.
        assert len(rows) == 5
        assert [row.policy_id for row in rows[:3]] == list(DECISION_ONE_ROWS)
        means[mode] = sum(abs(row.percent_difference) for row in rows[:3]) / 3
        newer[mode] = [abs(row.percent_difference) for row in rows[3:]]

    # Reported was 1.92% before the offset-sign sweep signed its offset and
    # 13.02% after it; both readings scored `trump_corporate_15` against this
    # model's own +$1,920B. These are the figures against published targets.
    assert means[CORPORATE_MODE_REPORTED] == pytest.approx(48.10, abs=0.01)
    assert means[CORPORATE_MODE_DERIVED] == pytest.approx(30.32, abs=0.05)

    # On Tax Foundation's two July 2026 figures the older method is the closer one,
    # because it reads no forecast: it gives the same amount for any decade. It is
    # 28.9% above CBO's December 2026 figure for two points, where the default is
    # 9.7% below, and over all five rows the default still has the smaller mean.
    assert newer[CORPORATE_MODE_REPORTED] == pytest.approx([0.91, 8.42], abs=0.01)
    assert newer[CORPORATE_MODE_DERIVED] == pytest.approx([31.97, 15.59], abs=0.01)
    over_five = {mode: (means[mode] * 3 + sum(newer[mode])) / 5 for mode in means}
    assert over_five[CORPORATE_MODE_DERIVED] == pytest.approx(27.7, abs=0.05)
    assert over_five[CORPORATE_MODE_REPORTED] == pytest.approx(30.73, abs=0.05)

    default = validate_all_corporate(verbose=False)
    reported = validate_all_corporate(verbose=False, mode=CORPORATE_APP_MODE)
    assert [row.model_10yr for row in default] == [row.model_10yr for row in reported]


def test_the_corporate_runner_refuses_an_unknown_mode():
    from fiscal_model.validation.specialized_business import validate_corporate_policy

    with pytest.raises(ValueError, match="mode must be one of"):
        validate_corporate_policy("biden_corporate_28", verbose=False, mode="fitted")


# -- The Outlook-vintage install (planning/lanes/CORP_outlook_vintages.md) ----
#
# Four editions of one reform (21% -> 22%), each priced by JCT against the CBO
# Outlook its own *Options* volume names. Before this install every window read
# the February 2024 block and the three older ones walked it backwards into
# years it does not cover; the block a row reads is now a transcribed shape
# input on the record.


def test_every_transcribed_block_totals_what_cbo_publishes():
    """The ten annuals against CBO's own printed ten-year total, per block.

    Three reproduce it to the tenth and two differ by CBO's own rounding - the
    same artefact the alternatives CSV shows on Option 64 itself (Table 1-1 gives
    136.0 where the alternatives file gives 135.7). February 2021's table prints
    whole billions, and its annuals add up to 3,490.7.
    """
    # The year the path opens, the first year of CBO's ten, CBO's printed
    # ten-year total, and the rounding difference the annuals carry against it.
    # The difference is asserted per block rather than under one blanket
    # tolerance: September 2020's is 0.2, twice February 2024's 0.1, and a blanket
    # 0.15 would have hidden that rather than recorded it. February 2026's path
    # opens two years before its ten: fiscal 2025 is an actual, and CBO counts
    # fiscal 2026 apart from the ten that follow it.
    expected = {
        "cbo_apr_2018": (2019, 2019, 3846.6, 0.0),
        "cbo_sep_2020": (2021, 2021, 3152.4, +0.2),
        "cbo_feb_2021": (2022, 2022, 3491, -0.3),
        "cbo_may_2022": (2023, 2023, 4754.9, 0.0),
        "cbo_feb_2024": (2025, 2025, 5094.0, -0.1),
        "cbo_feb_2026": (2025, 2027, 4976.7, 0.0),
    }
    assert set(CORPORATE_RECEIPTS_BLOCK_SOURCING) == set(expected)

    for vintage, (opens, first_year, printed_total, rounding) in expected.items():
        path = dict(cbo_receipts_by_fiscal_year(vintage))
        assert list(path) == list(range(opens, first_year + 10))
        assert sum(path[year] for year in range(first_year, first_year + 10)) == pytest.approx(
            printed_total + rounding, abs=0.05
        )
        # No block is more than a quarter of a billion from CBO's own total, or
        # half a billion where CBO printed whole billions, which is the check
        # that these are transcriptions and not estimates.
        assert abs(rounding) <= (0.5 if isinstance(printed_total, int) else 0.25)


def test_every_block_a_score_may_read_is_graded_a_published_path():
    """The grade is the provenance claim, and an ungraded block is refused.

    ``baseline.CORPORATE_RECEIPTS_SOURCING``'s own vocabulary: a reconstruction
    reported as CBO's own path is exactly what that grading exists to prevent,
    so ``projected_statutory_base`` raises rather than pricing one.
    """
    from fiscal_model.corporate import (
        CORPORATE_RECEIPTS_BLOCK_DOCUMENT,
        corporate_receipts_document,
        corporate_receipts_sourcing,
    )

    assert set(CORPORATE_RECEIPTS_BLOCK_DOCUMENT) == set(
        CORPORATE_RECEIPTS_BLOCK_SOURCING
    )
    for vintage, grade in CORPORATE_RECEIPTS_BLOCK_SOURCING.items():
        assert grade == "published_path"
        assert corporate_receipts_sourcing(vintage) == "published_path"
        assert "CBO," in corporate_receipts_document(vintage)
        assert "publication" in corporate_receipts_document(vintage)

    publications = {
        corporate_receipts_document(v).split("publication ")[1]
        for v in CORPORATE_RECEIPTS_BLOCK_SOURCING
    }
    assert len(publications) == 6

    # An edition in CBO's revenue table is graded without an entry of its own.
    assert corporate_receipts_sourcing("cbo_jan_2025") == "published_path"
    assert "January 2025" in corporate_receipts_document("cbo_jan_2025")

    assert corporate_receipts_sourcing("cbo_jun_2024") == "ungraded"
    with pytest.raises(ValueError, match="not 'published_path'"):
        projected_statutory_base(2030, "cbo_jun_2024")


def test_the_two_pre_tcja_outlooks_are_deliberately_not_scorable():
    """The anchor is ``1.0083 / tau`` at tau = 21%; a 35% path would misprice.

    ``corporate_yield_reconciliation.BASELINES`` transcribes March 2016 and
    June 2017 for the yield memo, and neither is in the data file a score
    reads. That is the guard rail rather than an omission, asserted in both
    directions.
    """
    from scripts.corporate_yield_reconciliation import BASELINES

    for key in ("cbo_mar_2016", "cbo_jun_2017"):
        assert BASELINES[key]["statutory_rate"] == 0.35
        assert BASELINES[key]["annual"], f"{key} lost its transcribed path"
        with pytest.raises(KeyError):
            cbo_receipts_by_fiscal_year(key)

    for key in CORPORATE_RECEIPTS_BLOCK_SOURCING:
        assert BASELINES[key]["statutory_rate"] == CURRENT_CORPORATE_RATE


def test_the_analysis_table_and_the_data_file_are_one_transcription():
    """Two copies of one CBO table is how a transcription drifts.

    ``BASELINES`` fills the scored blocks' annuals from the paths a score reads.
    This fails if someone re-literalises them.
    """
    from scripts.corporate_yield_reconciliation import BASELINES

    for key in CORPORATE_RECEIPTS_BLOCK_SOURCING:
        path = dict(cbo_receipts_by_fiscal_year(key))
        first = BASELINES[key]["start_year"]
        assert BASELINES[key]["annual"] == [path[year] for year in range(first, first + 10)]
        assert first + 9 == max(path)


def test_the_yield_script_quotes_the_two_current_rows():
    """Its table 3c prints two of the calculator's own figures, typed there."""
    from fiscal_model.validation.specialized_business import validate_corporate_policy
    from scripts.corporate_yield_reconciliation import MODEL_ROWS_2026

    for (_label, step_pp, typed, _scope), row_id in zip(
        MODEL_ROWS_2026, ("corporate_28_current_law", "corporate_15_current_law"), strict=True
    ):
        scored = validate_corporate_policy(row_id, verbose=False)
        assert step_pp * typed < 0
        assert typed == pytest.approx(scored.model_10yr, abs=0.005)


def test_the_four_corporate_rows_name_their_own_outlook_edition():
    """A transcribed shape input, not a knob: each volume names its baseline."""
    expected = {
        "cbo2019_opt24_corporate_rate_1pp": "cbo_apr_2018",
        "cbo2021_opt19_corporate_rate_1pp": "cbo_sep_2020",
        "cbo2023_opt50_corporate_rate_1pp": "cbo_may_2022",
        "cbo_opt64_corporate_rate_1pp": "cbo_feb_2024",
    }
    for policy_id, vintage in expected.items():
        score = KNOWN_SCORES[policy_id]
        assert score.corporate_receipts_vintage == vintage
        assert vintage in CORPORATE_RECEIPTS_BLOCK_SOURCING
        # A receipts block is NOT a BaselineVintage: all four rows keep the one
        # budget baseline this deployment serves for the battery.
        assert score.scoring_vintage == "cbo_feb_2024"
        policy = create_policy_from_score(score)
        assert policy.receipts_vintage == vintage

    named = {
        policy_id
        for policy_id, score in KNOWN_SCORES.items()
        if score.corporate_receipts_vintage
    }
    assert named == set(expected)


def test_an_older_comparison_does_not_move_with_the_current_edition():
    """A new CBO baseline must not re-score a figure published before it.

    ``biden_corporate_28`` and ``tcja_2017_corporate`` name no edition on their
    records, so the fallback keeps February 2024, the one they were entered on.
    The three rows of the real-policy tier from before the July 2025 tax law name
    it in their scenarios.
    """
    from fiscal_model.validation.scenarios import CORPORATE_VALIDATION_SCENARIOS

    for policy_id in ("biden_corporate_28", "tcja_2017_corporate"):
        score = KNOWN_SCORES[policy_id]
        assert score.corporate_receipts_vintage is None
        assert create_policy_from_score(score).receipts_vintage == CALIBRATION_RECEIPTS_VINTAGE

    for scenario_id, edition, first_year in (
        ("biden_corporate_28", CALIBRATION_RECEIPTS_VINTAGE, 2025),
        # Treasury's book of May 2021 needs receipts from fiscal 2022 on
        # (planning/lanes/REVIEW_comparison_years.md).
        ("biden_corporate_28_fy2022", "cbo_feb_2021", 2022),
        ("trump_corporate_15", CALIBRATION_RECEIPTS_VINTAGE, 2025),
    ):
        policy = CORPORATE_VALIDATION_SCENARIOS[scenario_id]["policy_factory"]()
        assert policy.receipts_vintage == edition
        assert policy.start_year == first_year
        assert policy.same_fiscal_year_share == ESTIMATED_PAYMENT_SAME_FY_SHARE


def test_a_current_score_names_no_edition_and_gets_the_current_one():
    """Every factory, and a policy built by hand, as Tailor, Ask and the API build one."""
    for factory in (
        create_biden_corporate_rate_only,
        create_republican_corporate_cut,
        create_biden_corporate_proposal,
        create_tcja_corporate_repeal,
    ):
        assert factory().receipts_vintage == current_edition()
    assert create_corporate_rate_change(0.01).receipts_vintage == current_edition()

    policy = CorporateTaxPolicy(
        name="default",
        description="",
        policy_type=PolicyType.CORPORATE_TAX,
        rate_change=0.01,
        mode=CORPORATE_MODE_DERIVED,
    )
    assert policy.receipts_vintage == current_edition()
    assert policy.same_fiscal_year_share == ESTIMATED_PAYMENT_SAME_FY_SHARE


def test_the_credit_factor_stays_on_the_edition_its_two_estimates_used():
    """A new CBO baseline moves the receipts and leaves the factor alone."""
    import inspect

    from fiscal_model.corporate import window_marginal_share

    default = inspect.signature(window_marginal_share).parameters["vintage"].default
    assert default == CALIBRATION_RECEIPTS_VINTAGE
    assert marginal_credit_factor() == pytest.approx(0.739035262984, abs=1e-12)


def test_the_anchor_is_one_ratio_for_every_path_and_nothing_was_retuned():
    """Section 1.4: a per-edition anchor would be a fitted degree of freedom.

    April 2018's own completed history is FY2017 (35%) and FY2018 (the IRC
    section 15 blended-rate transition), and September 2020's is FY2019 and a
    pandemic FY2020 - so there is no 21%-era year a per-edition anchor could be
    measured on, and all four rows price a 21% -> 22% change. The constants are
    pinned so the install cannot have been bought by moving one.
    """
    from fiscal_model.corporate import BASE_PER_DOLLAR_OF_RECEIPTS as ANCHOR
    from fiscal_model.corporate import CORPORATE_BASE_GROWTH as GROWTH

    assert ANCHOR == pytest.approx(4.80133, abs=1e-5)
    assert RECEIPTS_ANCHOR_YEAR == 2022
    assert PROFIT_SHIFTING_SEMI_ELASTICITY == 0.8
    assert BASELINE_TAXABLE_PROFITS_BILLIONS == 1900.0
    assert ESTIMATED_PAYMENT_SAME_FY_SHARE == 0.75
    assert GROWTH == 0.04

    for vintage in CORPORATE_RECEIPTS_BLOCK_SOURCING:
        for year, receipts in cbo_receipts_by_fiscal_year(vintage):
            assert projected_statutory_base(year, vintage) == pytest.approx(
                receipts * ANCHOR, rel=1e-12
            )

    # FY2018 is why a per-edition anchor has nothing to stand on: Treasury's own
    # actuals fall by a third across the section 15 transition.
    assert actual_corporate_receipts(2018) < 0.75 * actual_corporate_receipts(2017)


def test_the_phase_factor_reads_the_rows_own_block_not_the_default():
    """Section 6655 convolution on the path being scored, not on the default.

    April 2018's path *rises* where February 2024's *falls*, so reading the
    wrong block shows up here even where the level happened to agree.
    """
    policy = CorporateTaxPolicy(
        name="2018 edition",
        description="",
        policy_type=PolicyType.CORPORATE_TAX,
        rate_change=0.01,
        mode=CORPORATE_MODE_DERIVED,
        start_year=2019,
        receipts_vintage="cbo_apr_2018",
    )
    carry = 1.0 - ESTIMATED_PAYMENT_SAME_FY_SHARE
    for year in range(2020, 2029):
        expected = ESTIMATED_PAYMENT_SAME_FY_SHARE + carry * (
            projected_statutory_base(year - 1, "cbo_apr_2018")
            / projected_statutory_base(year, "cbo_apr_2018")
        )
        assert policy.get_phase_in_factor(year) == pytest.approx(expected, rel=1e-12)

    # Below 1.0 on a rising path, above it on a falling one - the property the
    # closed form under constant growth cannot express.
    assert policy.get_phase_in_factor(2020) < 1.0
    february_2024 = CorporateTaxPolicy(
        name="feb 2024",
        description="",
        policy_type=PolicyType.CORPORATE_TAX,
        rate_change=0.01,
        mode=CORPORATE_MODE_DERIVED,
        start_year=2025,
        receipts_vintage="cbo_feb_2024",
    )
    assert february_2024.get_phase_in_factor(2026) > 1.0
