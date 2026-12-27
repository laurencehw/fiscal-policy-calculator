"""The generic income-tax base is priced in the years being scored.

Lane ``planning/lanes/HSB_h2_base_growth.md``. Until 2026-09-09 the generic
``TaxPolicy`` path read IRS SOI Table 1.1 for its tax year and stamped that one
annual on all ten scored years, so ``yr1 == yr10`` to the cent on every shape.
These tests pin the replacement and, more importantly, pin the three things it
must **not** do: read anything fitted, reach a base the caller supplied, or
disturb the filing-status split PR #127 built.
"""

from __future__ import annotations

import numpy as np
import pytest

from fiscal_model import cbo_baseline_data as cbo_data
from fiscal_model.baseline import (
    BaselineProjection,
    BaselineVintage,
    CBOBaseline,
)
from fiscal_model.policies import PolicyType, TaxPolicy
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.ui.formatting import format_money

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")
#: First year of the ten they are for.
FIRST_YEAR = 2026

SOI_TAX_YEAR = 2023


def _scorer(start_year: int = 2025, vintage: BaselineVintage | None = None):
    if vintage is None:
        return FiscalPolicyScorer(start_year=start_year, use_real_data=True)
    baseline = CBOBaseline(
        start_year=start_year, use_real_data=True, vintage=vintage
    ).generate()
    return FiscalPolicyScorer(
        baseline=baseline, start_year=start_year, use_real_data=True
    )


def _policy(**kwargs) -> TaxPolicy:
    params = dict(
        name="generic",
        description="generic rate change",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.01,
        affected_income_threshold=0.0,
        start_year=2025,
        duration_years=10,
        taxable_income_elasticity=0.25,
    )
    params.update(kwargs)
    return TaxPolicy(**params)


# --------------------------------------------------------------------------
# The index itself
# --------------------------------------------------------------------------


def test_index_inside_the_window_is_the_vintages_own_path():
    proj = CBOBaseline(
        start_year=2025, use_real_data=True, vintage=BaselineVintage.CBO_FEB_2024
    ).generate()
    for offset, level in enumerate(proj.nominal_gdp):
        assert proj.nominal_income_index(2025 + offset) == pytest.approx(float(level))


def test_index_at_the_year_before_the_window_is_the_published_base_level():
    proj = CBOBaseline(
        start_year=2026, use_real_data=True, vintage=BaselineVintage.CBO_FEB_2026
    ).generate()
    assert proj.base_nominal_gdp > 0
    assert proj.nominal_income_index(2025) == pytest.approx(proj.base_nominal_gdp)


def test_index_ratios_are_cbos_own_published_nominal_growth():
    """The level cancels, so the index carries no FRED anchor into a score.

    Since ``planning/lanes/R1_baseline_transcription.md`` the path is CBO's own
    fiscal-year nominal GDP rather than this module's ``real_gdp_growth +
    inflation``, and the two are **not** the same series: the second adds a
    real rate to a **PCE** price index, where CBO's ``gdp_pct_change`` is the
    nominal path itself. On the February 2024 vintage's FY2026 step the
    reconstruction gave 4.392% against CBO's own 4.263%.

    So the assertion is stronger than it was: the index's year-on-year ratio is
    CBO's published growth rate, to twelve digits.
    """
    for vintage in BaselineVintage:
        published = cbo_data.nominal_gdp_table(vintage.value)
        assert published, vintage
        proj = CBOBaseline(
            start_year=2025, use_real_data=True, vintage=vintage
        ).generate()
        for year in range(2026, 2034):
            if year not in published or year - 1 not in published:
                continue
            ratio = proj.nominal_income_index(year) / proj.nominal_income_index(
                year - 1
            )
            assert ratio == pytest.approx(
                published[year] / published[year - 1], rel=1e-12
            ), (vintage, year)


def test_index_reads_a_published_pre_window_year_rather_than_extrapolating():
    """R1's one extension to the rule, and the rule where CBO stops.

    A year CBO publishes is read. Outside the published table the nearest
    observed growth rate is still continued, which is the behaviour
    ``payroll.covered_earnings`` and ``corporate.cbo_corporate_receipts`` share.
    """
    proj = CBOBaseline(
        start_year=2025, use_real_data=True, vintage=BaselineVintage.CBO_FEB_2024
    ).generate()
    published = cbo_data.nominal_gdp_table("cbo_feb_2024")

    # Published: read, not rebuilt.
    assert proj.nominal_income_index(2023) == pytest.approx(published[2023])
    assert proj.nominal_income_index(2021) == pytest.approx(published[2021])

    # Past the end of CBO's table (February 2024 stops at FY2034): extrapolated.
    last_growth = proj.nominal_gdp[-1] / proj.nominal_gdp[-2] - 1.0
    assert proj.nominal_income_index(2035) == pytest.approx(
        proj.nominal_gdp[-1] * (1.0 + last_growth)
    )


def test_index_returns_zero_on_a_hand_built_projection():
    """A projection with no GDP path says so rather than guessing one."""
    assert BaselineProjection().nominal_income_index(2030) == 0.0


# --------------------------------------------------------------------------
# What the engine does with it
# --------------------------------------------------------------------------


def test_the_generic_path_is_no_longer_flat():
    result = _scorer().score_policy(_policy(), dynamic=False)
    path = result.final_deficit_effect
    assert path[0] != path[-1]
    assert abs(path[-1]) > abs(path[0])


def test_each_year_carries_its_own_factor_off_the_scored_baseline():
    scorer = _scorer(vintage=BaselineVintage.CBO_FEB_2024)
    policy = _policy()
    result = scorer.score_policy(policy, dynamic=False)
    assert policy.soi_base_tax_year == SOI_TAX_YEAR

    # The ratio the scorer applied (CBO's own income path since lane B2a).
    factors = np.array(
        [
            scorer._nominal_income_ratio(SOI_TAX_YEAR, int(year), policy.income_measure)
            for year in result.years
        ]
    )
    # Dividing each year's factor back out leaves ten identical annuals - the
    # flat path the lane replaced, reconstructed from the run itself.
    unprojected = np.asarray(result.final_deficit_effect, dtype=float) / factors
    assert unprojected == pytest.approx(np.full(len(unprojected), unprojected[0]))


def test_the_vintage_decides_the_factor():
    """Two vintages over the same window give two different projections."""
    totals = {}
    for vintage in (BaselineVintage.CBO_FEB_2024, BaselineVintage.CBO_JAN_2025):
        result = _scorer(vintage=vintage).score_policy(_policy(), dynamic=False)
        totals[vintage] = result.total_10_year_cost
    assert totals[BaselineVintage.CBO_FEB_2024] != pytest.approx(
        totals[BaselineVintage.CBO_JAN_2025]
    )


def test_a_later_window_projects_further():
    early = _scorer(start_year=2025).score_policy(
        _policy(start_year=2025), dynamic=False
    )
    late = _scorer(start_year=FIRST_YEAR).score_policy(
        _policy(start_year=FIRST_YEAR), dynamic=False
    )
    assert abs(late.total_10_year_cost) > abs(early.total_10_year_cost)


# --------------------------------------------------------------------------
# What it must not reach
# --------------------------------------------------------------------------


def test_a_caller_supplied_annual_is_used_exactly_as_given():
    policy = _policy(annual_revenue_change_billions=-100.0)
    result = _scorer().score_policy(policy, dynamic=False)
    assert policy.soi_base_tax_year is None
    static = np.asarray(result.static_revenue_effect, dtype=float)
    assert static == pytest.approx(np.full(len(static), static[0]))


def test_a_caller_supplied_population_is_used_exactly_as_given():
    """A hand-set base carries a vintage this class has no field for."""
    policy = _policy(
        affected_taxpayers_millions=5.0,
        avg_taxable_income_in_bracket=1_000_000.0,
        affected_income_threshold=400_000.0,
    )
    result = _scorer().score_policy(policy, dynamic=False)
    assert policy.soi_base_tax_year is None
    static = np.asarray(result.static_revenue_effect, dtype=float)
    assert static == pytest.approx(np.full(len(static), static[0]))


def test_soi_base_tax_year_is_none_before_the_policy_is_scored():
    assert _policy().soi_base_tax_year is None


def test_the_data_year_a_caller_names_is_the_anchor():
    scorer = _scorer(vintage=BaselineVintage.CBO_FEB_2024)
    older = _policy(data_year=2021)
    newer = _policy(data_year=SOI_TAX_YEAR)
    a = scorer.score_policy(older, dynamic=False)
    b = scorer.score_policy(newer, dynamic=False)
    assert older.soi_base_tax_year == 2021
    assert newer.soi_base_tax_year == SOI_TAX_YEAR
    # A 2021 base is projected across two more years, so its factor is larger.
    baseline = scorer.baseline
    ratio = baseline.nominal_income_index(SOI_TAX_YEAR) / baseline.nominal_income_index(
        2021
    )
    assert ratio > 1.0
    # Same SOI level would give exactly that ratio; the levels differ, so only
    # the direction is asserted here and the ratio is pinned above.
    assert a.total_10_year_cost != pytest.approx(b.total_10_year_cost)


def test_module_policies_are_untouched_by_the_generic_factor():
    """Every module class returns before the generic branch is reached."""
    from fiscal_model.payroll import PayrollTaxPolicy, PayrollTaxType

    payroll = PayrollTaxPolicy(
        name="new payroll tax",
        description="1pp on covered earnings",
        policy_type=PolicyType.PAYROLL_TAX,
        payroll_tax_type=PayrollTaxType.NEW_EARNINGS_TAX,
        new_payroll_tax_rate=0.01,
        employer_share=0.0,
        effective_month=1,
        start_year=2025,
        duration_years=10,
    )
    _scorer().score_policy(payroll, dynamic=False)
    assert payroll.soi_base_tax_year is None


# --------------------------------------------------------------------------
# The filing-status split, held still
# --------------------------------------------------------------------------


def test_a_uniform_per_status_threshold_is_byte_identical_to_the_pooled_path():
    """PR #127's own invariant, re-asserted with the base growing."""
    from fiscal_model.data.irs_soi import FILING_STATUSES

    scorer = _scorer(vintage=BaselineVintage.CBO_FEB_2024)
    pooled = scorer.score_policy(
        _policy(rate_change=0.02, affected_income_threshold=100_000.0), dynamic=False
    )
    split = scorer.score_policy(
        _policy(
            rate_change=0.02,
            affected_income_threshold=100_000.0,
            threshold_by_filing_status=dict.fromkeys(FILING_STATUSES, 100_000.0),
        ),
        dynamic=False,
    )
    assert np.asarray(split.final_deficit_effect) == pytest.approx(
        np.asarray(pooled.final_deficit_effect)
    )


def test_the_split_path_grows_year_by_year_too():
    split = _scorer(vintage=BaselineVintage.CBO_FEB_2024).score_policy(
        _policy(
            rate_change=0.01,
            affected_income_threshold=20_000.0,
            threshold_by_filing_status={"joint": 40_000.0},
        ),
        dynamic=False,
    )
    path = np.asarray(split.final_deficit_effect, dtype=float)
    assert abs(path[-1]) > abs(path[0])


# --------------------------------------------------------------------------
# The Decision 6 caption
# --------------------------------------------------------------------------


def test_the_caption_reconstructs_the_figure_the_app_used_to_print():
    from fiscal_model.ui.tabs.results_summary import income_base_projection_caption

    scorer = _scorer(start_year=FIRST_YEAR)
    policy = _policy(start_year=FIRST_YEAR)
    result = scorer.score_policy(policy, dynamic=False)
    caption = income_base_projection_caption(policy, result)

    assert caption
    assert f"tax year {SOI_TAX_YEAR}" in caption
    # The ratio the scorer applied (CBO's own income path since lane B2a).
    factors = np.array(
        [
            scorer._nominal_income_ratio(SOI_TAX_YEAR, int(year), policy.income_measure)
            for year in result.years
        ]
    )
    previous = float(
        np.sum(np.asarray(result.final_deficit_effect, dtype=float) / factors)
    )
    assert format_money(previous, escape=True) in caption
    assert format_money(result.total_10_year_cost, escape=True) in caption


def test_the_caption_is_silent_where_no_number_moved():
    from fiscal_model.ui.tabs.results_summary import income_base_projection_caption

    policy = _policy(annual_revenue_change_billions=-100.0)
    result = _scorer().score_policy(policy, dynamic=False)
    assert income_base_projection_caption(policy, result) == ""


def test_the_caption_quotes_the_conventional_score_on_a_dynamic_run():
    """Both halves are ``static + behavioural``, never ``final``.

    ``final_deficit_effect`` carries ``revenue_feedback`` on a dynamic run, and
    feedback is a function of the deficit path's *level*: it does not scale with
    the static projection factor. Dividing it out would reconstruct a "before"
    figure this policy never printed, and the caption would disagree with the
    headline above it in both halves rather than one.
    """
    from fiscal_model.ui.tabs.results_summary import income_base_projection_caption

    scorer = _scorer(start_year=FIRST_YEAR)
    policy = _policy(start_year=FIRST_YEAR)
    dynamic = scorer.score_policy(policy, dynamic=True)

    conventional = np.asarray(dynamic.static_deficit_effect, dtype=float) + np.asarray(
        dynamic.behavioral_offset, dtype=float
    )
    # The premise: on a dynamic run the two paths genuinely differ, so this test
    # can tell them apart.
    assert not np.allclose(conventional, np.asarray(dynamic.final_deficit_effect))

    caption = income_base_projection_caption(policy, dynamic)
    assert caption

    # The ratio the scorer applied (CBO's own income path since lane B2a).
    factors = np.array(
        [
            scorer._nominal_income_ratio(SOI_TAX_YEAR, int(year), policy.income_measure)
            for year in dynamic.years
        ]
    )
    assert format_money(float(conventional.sum()), escape=True) in caption
    assert format_money(float(np.sum(conventional / factors)), escape=True) in caption
    # And the figure the dynamic run would have produced from the final path is
    # NOT what the caption says, which is the defect this pins.
    final = np.asarray(dynamic.final_deficit_effect, dtype=float)
    assert format_money(float(final.sum()), escape=True) not in caption


def test_the_caption_says_the_same_thing_static_and_dynamic():
    """The projection is a property of the base, not of the engine mode."""
    from fiscal_model.ui.tabs.results_summary import income_base_projection_caption

    scorer = _scorer(start_year=FIRST_YEAR)
    static_caption = income_base_projection_caption(
        (p := _policy(start_year=FIRST_YEAR)),
        scorer.score_policy(p, dynamic=False),
    )
    dynamic_caption = income_base_projection_caption(
        (q := _policy(start_year=FIRST_YEAR)),
        scorer.score_policy(q, dynamic=True),
    )
    assert static_caption == dynamic_caption != ""


def test_the_two_captions_are_a_2x2_and_it_closes():
    """H1's base caption and this lane's project caption, read together.

    They are **not** a chain: each holds the *other* attribute at today's value,
    so H1's counterfactual is the ordinary base on a *projected* run and this
    one's is the AGI base on a *flat* one. The wave's history — the shipped
    figure before H1, after H1, and after this lane — is the diagonal of the
    box, and it must close from the shipped number times two quantities the two
    lanes own separately: the preferential share and the window-mean index.

    Pinned on 3-Point Surtax on Income Above $2M, the preset both captions fire on.
    Since H2b that preset is read from SOI's **AGI** column, a third axis with
    its own caption. The base caption reports on the taxable column it was made
    on, the projection caption on the AGI column the score is made on, and the
    column caption is the step between them — so every figure any of the three
    prints is a corner of one box.
    """
    from fiscal_model.app_data import PRESET_POLICIES
    from fiscal_model.composer.composer import _build_preset_policy, _scorer_for
    from fiscal_model.ui.tabs.results_summary import (
        _agi_marginal_ratio,
        agi_inclusive_base_caption,
        agi_income_column_caption,
        income_base_projection_caption,
    )

    label = "3-Point Surtax on Income Above $2M"
    policy, use_real = _build_preset_policy(label, PRESET_POLICIES[label], start_year=FIRST_YEAR)
    scorer = _scorer_for(policy, use_real)
    result = scorer.score_policy(policy, dynamic=False)

    shipped = float(
        np.sum(result.static_deficit_effect) + np.sum(result.behavioral_offset)
    )
    column_ratio = _agi_marginal_ratio(policy)
    assert column_ratio is not None and column_ratio > 1.0
    pref = policy.preferential_share_of_base(base_dollars=policy.marginal_income_dollars())
    factors = np.array(
        [
            scorer._nominal_income_ratio(
                int(policy.soi_base_tax_year), int(y), policy.income_measure
            )
            for y in result.years
        ]
    )
    path = np.asarray(result.static_deficit_effect, dtype=float) + np.asarray(
        result.behavioral_offset, dtype=float
    )
    flat_agi_column = float(np.sum(path / factors))

    # The corners, on the taxable column...
    agi_projected = shipped / column_ratio
    agi_flat = flat_agi_column / column_ratio
    ordinary_projected = agi_projected * (1.0 - pref)
    ordinary_flat = ordinary_projected * (agi_flat / agi_projected)

    # The projected corners moved +3.02% in lane B2a (the base is aged on CBO's
    # own AGI path, planning/lanes/B2a_cbo_income_path.md); the flat corners do
    # not depend on the projection and did not move. Lane SSG then moved every
    # corner by (1 - 0.25w)/0.875, w = 0.847 on this preset's AGI column
    # (planning/lanes/SSG_bracket_behavioural_offset.md).
    assert shipped == pytest.approx(-435.8271, abs=5e-4)
    assert agi_projected == pytest.approx(-367.36157, abs=5e-4)
    assert agi_flat == pytest.approx(-255.3938, abs=5e-4)
    assert ordinary_projected == pytest.approx(-174.45081, abs=5e-4)
    assert ordinary_flat == pytest.approx(-121.2801, abs=5e-4)

    # The flat/projected ratio is exactly this lane's window-mean index inverted.
    assert agi_projected / agi_flat == pytest.approx(float(factors.mean()), rel=1e-9)

    # ...and each caption names its own corner, not the pre-wave figure.
    base_caption = agi_inclusive_base_caption(policy, result)
    proj_caption = income_base_projection_caption(policy, result)
    column_caption = agi_income_column_caption(policy, result)
    assert format_money(ordinary_projected, escape=True) in base_caption
    assert format_money(agi_projected, escape=True) in base_caption
    assert format_money(flat_agi_column, escape=True) in proj_caption
    assert format_money(shipped, escape=True) in proj_caption
    # Since lane B2a the column also selects the projection series, so the
    # column caption's corner is the taxable column aged on CBO's taxable-income
    # path - one step off agi_projected by exactly the series ratio.
    swap = np.array(
        [
            scorer._nominal_income_ratio(int(policy.soi_base_tax_year), int(y), "taxable_income")
            / scorer._nominal_income_ratio(int(policy.soi_base_tax_year), int(y), "agi")
            for y in result.years
        ]
    )
    taxable_column = float(np.sum(path * swap)) / column_ratio
    # Since lane SSG the behavioural weight is read on the policy's own column,
    # so the column caption also undoes the AGI column's weight.
    from fiscal_model.ui.tabs.results_summary import _column_erosion_factor

    erosion = _column_erosion_factor(policy)
    # The AGI column's larger z_m gives a smaller weight, so the taxable
    # column eroded more and printed a smaller figure.
    assert erosion < 1.0
    assert agi_projected / taxable_column == pytest.approx(
        float(np.sum(path)) / float(np.sum(path * swap)), rel=1e-9
    )
    assert format_money(taxable_column * erosion, escape=True) in column_caption
    assert format_money(shipped, escape=True) in column_caption
    for caption in (base_caption, proj_caption, column_caption):
        assert format_money(ordinary_flat, escape=True) not in caption


def test_the_static_caption_is_unchanged_by_the_conventional_path():
    """On a static run the two arrays are the same, so nothing moved."""
    from fiscal_model.ui.tabs.results_summary import income_base_projection_caption

    scorer = _scorer(start_year=FIRST_YEAR)
    policy = _policy(start_year=FIRST_YEAR)
    result = scorer.score_policy(policy, dynamic=False)
    conventional = np.asarray(result.static_deficit_effect, dtype=float) + np.asarray(
        result.behavioral_offset, dtype=float
    )
    assert conventional == pytest.approx(
        np.asarray(result.final_deficit_effect, dtype=float)
    )
    assert format_money(float(result.total_10_year_cost), escape=True) in income_base_projection_caption(
        policy, result
    )
