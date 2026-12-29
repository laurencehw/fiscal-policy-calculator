"""The gains behind a change of the gains rates, year by year.

The IRS's tables have them for one tax year, and a score needs them for ten later ones. Each
class of income has its gains and dividends grow as CBO projects the two kinds and the shares of
the highest incomes, and all of them together have the amount of CBO's own line
(``planning/lanes/REVIEW_gains_on_cbo_path.md``, ``REVIEW_incomes_of_each_year.md``). What these
tests hold:

* all classes together have CBO's amount, on the projection that the engine scores on, and a
  closed year comes out near what the IRS counted;
* a surtax finds the same gains in the same year;
* an amount that a caller supplies is left as given, because nobody says which year it is of;
* the tax before people respond and the response rest on the same gains, so the two stay parts
  of one score;
* gains at death, how often gains are sold and the lock-in wedge do not see any of it;
* qualified dividends are in the base already.
"""

from __future__ import annotations

from dataclasses import replace

import pandas as pd
import pytest

from fiscal_model import income_classes
from fiscal_model.baseline import BaselineVintage, CBOBaseline
from fiscal_model.cbo_income_detail import series
from fiscal_model.data.capital_gains import CapitalGainsBaseline, shipped_gains
from fiscal_model.edition import current_edition
from fiscal_model.income_classes import Growth, classes_in, gains_in, growth_on
from fiscal_model.policies import CapitalGainsPolicy, PolicyType
from fiscal_model.scoring import FiscalPolicyScorer

TAX_YEAR = 2023
START = 2026
FEBRUARY_2026 = "cbo_feb_2026"
#: CBO's line for gains and dividends taxed at the special rates.
OWN_LINE = "rev_iit_taxable_capgains_divs"


def _policy(**kwargs) -> CapitalGainsPolicy:
    defaults = {
        "name": "rate channel",
        "description": "+2pp on every preferential bracket",
        "policy_type": PolicyType.CAPITAL_GAINS_TAX,
        "rate_change": 0.02,
        "affected_income_threshold": 0.0,
        "start_year": START,
        "duration_years": 10,
        "baseline_capital_gains_rate": 0.0,
        "baseline_realizations_billions": 0.0,
    }
    return CapitalGainsPolicy(**{**defaults, **kwargs})


def _score(policy: CapitalGainsPolicy, edition: str | None = None):
    baseline = (
        None
        if edition is None
        else CBOBaseline(vintage=BaselineVintage(edition), start_year=START).generate()
    )
    return FiscalPolicyScorer(
        baseline=baseline, start_year=START, use_real_data=True
    ).score_policy(policy)


def _amount(brackets) -> float:
    return sum(bracket.realizations_billions for bracket in brackets)


def _all_gains(tables: int, growth: Growth | None = None) -> float:
    grown = None if growth is None else gains_in(tables, growth)
    return _amount(shipped_gains().get_brackets_above_threshold(tables, 0.0, grown=grown))


# ---------------------------------------------------------------------------
# All gains follow CBO
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("edition", ["cbo_jan_2025", FEBRUARY_2026])
@pytest.mark.parametrize("year", [2026, 2029, 2035])
def test_all_classes_together_have_the_amount_of_cbos_own_line(edition, year):
    """As the IRS counts it: 5.3% less than CBO in 2022, the last year that CBO has as counted."""
    as_the_irs = _all_gains(2022) / series(FEBRUARY_2026, OWN_LINE)[2022]
    assert as_the_irs == pytest.approx(0.947, abs=0.0005)
    assert _all_gains(TAX_YEAR, growth_on(edition, TAX_YEAR, year)) == pytest.approx(
        as_the_irs * series(edition, OWN_LINE)[year]
    )


def test_without_that_line_the_two_kinds_give_the_total():
    """CBO's detail of June 2024 has gains and dividends, and no line for the two together."""
    edition, year = "cbo_feb_2024", 2030
    assert series(edition, OWN_LINE) == {}
    growth = growth_on(edition, TAX_YEAR, year)
    assert growth.preferential == 0.0
    kinds = list(income_classes.KINDS)
    mixes = income_classes.income_by_kind(TAX_YEAR)
    counted = {kind: sum(mix[kinds.index(kind)] for mix in mixes) for kind in kinds}
    grown = {kind: growth.kinds[kinds.index(kind)] for kind in kinds}
    both = ("qualified_dividends", "capital_gains")
    expected = sum(counted[k] * grown[k] for k in both) / sum(counted[k] for k in both)
    assert _all_gains(TAX_YEAR, growth) == pytest.approx(_all_gains(TAX_YEAR) * expected)


def test_a_class_grows_with_its_own_mix_of_the_two():
    """CBO has gains grow far more than dividends to 2026, so the class with more of them does too."""
    growth = growth_on(FEBRUARY_2026, TAX_YEAR, 2026)
    kinds = list(income_classes.KINDS)
    dividends, gains = kinds.index("qualified_dividends"), kinds.index("capital_gains")
    assert growth.kinds[gains] > 1.5 * growth.kinds[dividends]

    in_year = gains_in(TAX_YEAR, growth)
    own = {}
    for limits, mix, factor in zip(
        in_year.limits, income_classes.income_by_kind(TAX_YEAR), in_year.by_class, strict=True
    ):
        if limits[0] >= 1_000_000:
            both = mix[dividends] + mix[gains]
            own[limits] = (
                (mix[dividends] * growth.kinds[dividends] + mix[gains] * growth.kinds[gains]) / both,
                factor,
            )
    # They all lie in the top 1% of returns, so CBO's shares move them alike.
    ratios = [factor / mine for mine, factor in own.values()]
    assert len(ratios) >= 4
    assert ratios == pytest.approx([ratios[0]] * len(ratios), rel=0.005)


def test_all_income_at_one_rate_moves_all_gains_at_that_rate():
    """What a baseline without CBO's lines gets."""
    grown = _all_gains(TAX_YEAR, income_classes.at_one_rate(1.3))
    assert grown == pytest.approx(1.3 * _all_gains(TAX_YEAR))


def test_a_closed_year_comes_out_near_the_irss_count():
    """2023 was a weak year: the IRS counted 16% less than in 2022, and CBO's line falls by 19%."""
    counted = _all_gains(2023) / _all_gains(2022)
    projected = _all_gains(2022, growth_on(FEBRUARY_2026, 2022, 2023)) / _all_gains(2022)
    assert counted == pytest.approx(0.84, abs=0.005)
    assert projected == pytest.approx(0.81, abs=0.005)
    # Household wealth, on which unsold gains and gains at death rest, went the other way.
    wealth = shipped_gains()._parameters["household_net_worth_growth_rate"]
    assert wealth == pytest.approx(0.058, abs=0.0005)


@pytest.mark.parametrize("year", [2026, 2030, 2035])
def test_a_surtax_finds_the_same_gains_in_the_same_year(year):
    policy = _policy()
    _score(policy, FEBRUARY_2026)
    classes = classes_in(TAX_YEAR, growth_on(FEBRUARY_2026, TAX_YEAR, year))
    assert _amount(policy.brackets_in(year)) == pytest.approx(classes.all_gains)


def test_the_part_that_people_can_time_follows_cbos_net_gains():
    """Dividends have no date that a seller picks, so the part is larger in a year with many gains."""
    source = shipped_gains()
    growth = growth_on(FEBRUARY_2026, TAX_YEAR, 2026)
    grown = gains_in(TAX_YEAR, growth)
    before = source.timing_margin_share(TAX_YEAR, 0.0)
    after = source.timing_margin_share(TAX_YEAR, 0.0, grown=grown)
    together = _all_gains(TAX_YEAR, growth) / _all_gains(TAX_YEAR)
    net_gains = growth.kinds[list(income_classes.KINDS).index("capital_gains")]
    # Long-term gains lie a little lower among the classes than all net gains do.
    assert after == pytest.approx(before * net_gains / together, rel=0.005)
    assert before == pytest.approx(0.877, abs=0.0005)
    assert after == pytest.approx(0.974, abs=0.0005)


# ---------------------------------------------------------------------------
# Which projection, and which year
# ---------------------------------------------------------------------------


def test_a_run_takes_the_projection_that_it_is_scored_on():
    policy = _policy()
    for edition in ("cbo_jan_2025", FEBRUARY_2026):
        _score(policy, edition)
        assert _amount(policy.brackets_in(2030)) == pytest.approx(
            _all_gains(TAX_YEAR, growth_on(edition, TAX_YEAR, 2030))
        )


def test_a_question_outside_a_run_takes_the_sites_projection():
    assert _amount(_policy().brackets_in(2030)) == pytest.approx(
        _all_gains(TAX_YEAR, growth_on(current_edition(), TAX_YEAR, 2030))
    )


def test_the_starting_year_is_that_of_the_tables_and_not_the_one_asked_for():
    """Tailor asks for data year 2024, and the IRS's tables stop at 2023."""
    policy = _policy(data_year=2024)
    assert policy.tables_year() == TAX_YEAR
    assert _amount(policy.brackets_in(2030)) == pytest.approx(_amount(_policy().brackets_in(2030)))


def test_no_year_means_the_tables_own():
    """The year of the tables is another question: it gets what CBO expected for that year."""
    policy = _policy()
    assert _amount(policy.brackets_in(None)) == _amount(policy.get_brackets()) == _all_gains(TAX_YEAR)
    assert _amount(policy.brackets_in(TAX_YEAR)) == pytest.approx(
        _all_gains(TAX_YEAR, growth_on(current_edition(), TAX_YEAR, TAX_YEAR))
    )


def test_a_run_leaves_nothing_on_the_policy_that_a_shared_link_would_see():
    """The hash in a shared link goes through the policy's fields."""
    # The first question fills in the fields for today's rate and amount.
    policy = _policy()
    policy.get_brackets()
    before = repr(policy)
    _score(policy, FEBRUARY_2026)
    assert repr(policy) == before
    assert policy == replace(policy)


# ---------------------------------------------------------------------------
# An amount that a caller supplies stays as given
# ---------------------------------------------------------------------------


def test_a_supplied_amount_is_the_same_in_every_year():
    policy = _policy(baseline_realizations_billions=955.0, baseline_capital_gains_rate=0.15)
    _score(policy)
    for year in (START, START + 5, START + 9):
        assert _amount(policy.brackets_in(year)) == 955.0
        assert policy.estimate_static_revenue_effect(0.0, year=year) == pytest.approx(0.02 * 955.0)


def test_filling_in_the_fields_does_not_make_the_amount_a_supplied_one():
    """``get_brackets`` writes the IRS's amount onto the field a caller may fill in.

    So whether the caller did has to be known from the start. Otherwise every policy on the
    IRS's tables would look supplied on its second question and stop growing.
    """
    policy = _policy()
    assert policy._supplied_realizations is False
    policy.get_brackets(use_real_data=True)
    assert policy.baseline_realizations_billions > 0
    assert policy._supplied_realizations is False
    assert _amount(policy.brackets_in(START)) > 1.5 * _amount(policy.get_brackets())


# ---------------------------------------------------------------------------
# The tax before a response, and the response
# ---------------------------------------------------------------------------


def test_the_tax_before_a_response_is_the_added_rate_times_the_years_gains():
    policy = _policy()
    result = _score(policy, FEBRUARY_2026)
    for year in (START, START + 4, START + 9):
        assert float(result.tax_years.static[year - START]) == pytest.approx(
            0.02 * _amount(policy.brackets_in(year))
        )


def test_both_parts_of_the_score_rest_on_the_same_gains(monkeypatch):
    """Gains that only one of them saw would give a split that means nothing."""
    policy = _policy()
    parts = {
        "static": lambda t: policy.estimate_static_revenue_effect(0.0, year=START + t),
        "response": lambda t: policy.estimate_behavioral_offset(0.0, years_since_start=t),
    }
    before = {name: [part(t) for t in (0, 4, 9)] for name, part in parts.items()}
    early = policy.tax_on_early_sales()
    real = CapitalGainsPolicy.brackets_in

    def doubled(self, year, use_real_data=True):
        return [
            replace(bracket, realizations_billions=2.0 * bracket.realizations_billions)
            for bracket in real(self, year, use_real_data=use_real_data)
        ]

    monkeypatch.setattr(CapitalGainsPolicy, "brackets_in", doubled)
    for name, part in parts.items():
        assert [part(t) for t in (0, 4, 9)] == pytest.approx([2.0 * x for x in before[name]]), name
    assert policy.tax_on_early_sales() == pytest.approx(2.0 * early)


# ---------------------------------------------------------------------------
# What rests on household wealth
# ---------------------------------------------------------------------------


def _no_gains_of_a_year(self, year, use_real_data=True):
    raise AssertionError("this may not ask for the gains of a year")


def test_gains_at_death_do_not_read_them(monkeypatch):
    policy = _policy(rate_change=0.0, eliminate_step_up=True, step_up_exemption=0.0)
    before = [policy.estimate_step_up_elimination_revenue(t) for t in range(10)]
    monkeypatch.setattr(CapitalGainsPolicy, "brackets_in", _no_gains_of_a_year)
    after = [policy.estimate_step_up_elimination_revenue(t) for t in range(10)]
    assert after == pytest.approx(before)


def test_how_often_gains_are_sold_is_read_in_the_tables_year(monkeypatch):
    """It is sales over the stock of one year. Moving only the sales would change it."""
    policy = _policy(eliminate_step_up=True)
    hazard = policy._realization_hazard()
    wedge = policy.lock_in_wedge()
    monkeypatch.setattr(CapitalGainsPolicy, "brackets_in", _no_gains_of_a_year)
    assert policy._realization_hazard() == pytest.approx(hazard)
    assert policy.lock_in_wedge() == pytest.approx(wedge)


def test_a_change_of_no_rate_has_nothing_to_tax_here():
    """CBO's option to tax gains at death: no rate moves."""
    policy = _policy(rate_change=0.0, eliminate_step_up=True, step_up_exemption=0.0)
    for t in (0, 9):
        static = policy.estimate_static_revenue_effect(0.0, year=START + t)
        assert static == pytest.approx(0.0)
        assert policy.estimate_behavioral_offset(static, years_since_start=t) == pytest.approx(0.0)


# ---------------------------------------------------------------------------
# Qualified dividends are in the base already
# ---------------------------------------------------------------------------


def test_the_preferential_base_exceeds_the_years_realized_gains():
    """Which a base holding only capital gains cannot do.

    This is the whole of the qualified-dividends question: SOI Table 3.5's
    preferential columns are what the capital-gains schedule taxed, which is
    adjusted net capital gain *plus* qualified dividends, so adding a
    qualified-dividends column would double-count $313-336B of base.
    """
    source = CapitalGainsBaseline()
    coverage = pd.read_csv(
        source.data_dir / "soi_preferential_base_coverage.csv", comment="#"
    )
    assert len(coverage) == 2
    assert (coverage["base_over_gains_only"] > 1.0).all()
    assert coverage["base_over_gains_plus_qualified_dividends"].between(0.80, 0.90).all()
    assert (coverage["qualified_dividends_billions"] > 300.0).all()


def test_the_coverage_file_is_carried_and_never_read():
    """It is evidence, not an input, and nothing may start scoring through it."""
    source = CapitalGainsBaseline()
    names = {
        value
        for key, value in vars(CapitalGainsBaseline).items()
        if key.endswith("_FILE") and isinstance(value, str)
    }
    assert "soi_preferential_base_coverage.csv" not in names
    assert (source.data_dir / "soi_preferential_base_coverage.csv").exists()


# ---------------------------------------------------------------------------
# The line under a score in the older app
# ---------------------------------------------------------------------------


def test_the_line_names_the_tables_year_and_the_gains_of_both_ends():
    """Worked out from the policy's own gains, so it cannot drift from the score above it."""
    from fiscal_model.ui.tabs.results_summary import realizations_projection_caption

    policy = _policy(data_year=2024)
    caption = realizations_projection_caption(policy, _score(policy)).replace("\\", "")
    assert f"${_all_gains(TAX_YEAR):,.0f}B in the IRS's tables for 2023" in caption
    for year in (START, START + 9):
        assert f"${_amount(policy.brackets_in(year)):,.0f}B in {year}" in caption
    assert "as CBO projects them" in caption


def test_no_line_where_no_rate_changes_on_the_irss_gains():
    from fiscal_model.ui.tabs.results_summary import realizations_projection_caption

    supplied = _policy(
        baseline_realizations_billions=955.0, baseline_capital_gains_rate=0.15
    )
    assert realizations_projection_caption(supplied, _score(supplied)) == ""
    death_only = _policy(
        rate_change=0.0, eliminate_step_up=True, step_up_exemption=0.0
    )
    assert realizations_projection_caption(death_only, _score(death_only)) == ""
    assert realizations_projection_caption(object(), None) == ""
