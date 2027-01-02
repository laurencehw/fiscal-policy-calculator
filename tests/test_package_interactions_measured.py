"""Measurements on the household file behind the Build page's interaction disclosure.

Every figure here is a **share** of a member's own standalone yield. The file's
dollars are not the scores that Build adds up, which is why
:class:`InteractionMeasurement` exposes dollars only for audit and the page
prints only the share.

A pair of Build's is measured over ten tax years. The reforms written out by hand
here are in the dollars of 2026 and measured on that year alone.
"""

from __future__ import annotations

import pytest

from fiscal_model import package_interactions as pi
from fiscal_model.credits import (
    create_restore_2021_child_credit,
    create_restore_2021_childless_credit,
)
from fiscal_model.credits_current_law import schedules
from fiscal_model.package_interactions import (
    ReformClashError,
    measure_reforms,
    measured_interaction_share,
    merge_reforms,
)

RATE_400K = {"income_rate_change": 0.026, "income_rate_change_threshold": 400_000.0}
SURTAX_1M = {"income_rate_change": 0.05, "income_rate_change_threshold": 1_000_000.0}
ALL_RATES_CUT = {"income_rate_change": -0.05}
SALT_REPEAL = {"salt_cap": None}
AMT_PLUS = {"amt_exemption_adjustment": 100_000.0}
STD_PLUS = {"std_deduction_bonus": 10_000}
CTC_3K = {"ctc_amount": 3_000.0}
EITC_CHILDLESS = {
    "eitc_childless_max_credit": 1_500.0,
    "eitc_childless_phasein_rate": 0.153,
    "eitc_childless_phaseout_rate": 0.153,
}


def _measure(a: str, reform_a: dict, b: str, reform_b: dict):
    return measure_reforms(a, {2026: reform_a}, b, {2026: reform_b})


# ---------------------------------------------------------------------------
# Exact additivity
# ---------------------------------------------------------------------------


def test_two_higher_rates_at_the_top_are_exactly_additive():
    """Nobody in the file above the second threshold owes the minimum tax."""
    m = _measure("a-rate", RATE_400K, "b-surtax", SURTAX_1M)
    assert m is not None
    assert abs(m.interaction) < 1e-9
    assert m.standalone_a != 0 and m.standalone_b != 0


def test_ctc_and_eitc_are_exactly_additive():
    m = _measure("a-ctc", CTC_3K, "b-eitc", EITC_CHILDLESS)
    assert m is not None
    assert abs(m.interaction) < 1e-9


@pytest.mark.parametrize("other", [CTC_3K, EITC_CHILDLESS])
def test_a_rate_for_the_top_adds_up_with_the_credits(other):
    """Whoever pays that rate owes far more tax than the credits come to."""
    m = _measure("a-rate", RATE_400K, "b-other", other)
    assert m is not None and abs(m.interaction) < 1e-9


def test_a_cut_of_every_rate_overlaps_with_a_larger_child_credit():
    """Part of a child credit only lowers the tax, and after the cut there is less of it.

    The rates come before the credits (planning/lanes/REVIEW_rates_before_credits.md), so
    the two together cost less than the sum of the two.
    """
    m = _measure("a-cut", ALL_RATES_CUT, "b-credit", CTC_3K)
    assert m is not None and m.joint < 0
    assert m.interaction == pytest.approx(5.62, abs=0.05)


# ---------------------------------------------------------------------------
# The interactions that matter
# ---------------------------------------------------------------------------


def test_salt_repeal_with_the_top_rate_item_is_negative_and_in_a_sane_band():
    m = measured_interaction_share("top-rate-39-6", "salt-cap-repeal")
    assert m is not None
    assert m.interaction < 0
    assert m.reference == "top-rate-39-6"  # the rate item
    assert m.share is not None and -0.30 < m.share < -0.05
    # SALT repeal costs revenue and the rate item raises it, so the sum of the
    # two overstates the joint revenue: the rate item yields less once SALT is
    # uncapped (fewer high earners' taxable income is what the rate multiplies).
    assert m.standalone_a < 0 < m.standalone_b or m.standalone_b < 0 < m.standalone_a


def test_a_higher_rate_above_one_million_loses_a_seventh_to_salt_repeal():
    m = _measure("a-surtax", SURTAX_1M, "b-salt", SALT_REPEAL)
    assert m is not None
    assert m.share is not None and -0.35 < m.share < -0.10
    # Before R6c the sum of the parts and the joint score had opposite signs;
    # that rested on a SALT repeal worth only -$25B a year, because the old AMT
    # absorbed the top tail's benefit. With the statutory AMT the repeal is
    # -$85B and both are negative.
    assert m.joint < 0


def test_a_cut_of_every_rate_and_a_larger_amt_exemption_do_much_more_together(february_2026):
    """The cut brings the minimum tax back for many families, and a larger exemption is worth
    something only to those who owe it. For a higher rate at the top it hardly matters."""
    cut = _measure("a-cut", ALL_RATES_CUT, "b-amt", AMT_PLUS)
    assert cut is not None and cut.interaction == pytest.approx(-78.7, abs=0.1)
    top = _measure("a-rate", RATE_400K, "b-amt", AMT_PLUS)
    assert top is not None and 0 < top.interaction < 0.1


@pytest.mark.parametrize(
    "pair",
    [(SALT_REPEAL, AMT_PLUS), (SALT_REPEAL, STD_PLUS)],
)
def test_deduction_and_amt_exemption_changes_do_not_add(pair):
    m = _measure("a", pair[0], "b", pair[1])
    assert m is not None and abs(m.interaction) > 0.1


def test_standard_deduction_and_amt_exemption_barely_interact():
    """Almost nobody who takes the standard deduction pays the minimum tax, so a larger one
    brings few people to it. The deduction alone changes taxes by $163 billion in 2026, and
    the two together by $0.5 billion more than their sum."""
    m = _measure("a", STD_PLUS, "b", AMT_PLUS)
    assert m is not None and abs(m.interaction) < 0.5 < 150 < abs(m.standalone_a)


# ---------------------------------------------------------------------------
# Symmetry, caching, refusal
# ---------------------------------------------------------------------------


def test_measurement_is_symmetric_in_its_arguments():
    ab = measured_interaction_share("top-rate-39-6", "salt-cap-repeal")
    ba = measured_interaction_share("salt-cap-repeal", "top-rate-39-6")
    assert ab == ba
    assert pi._measured_on_families.cache_info().hits >= 1
    flipped = _measure("b-salt", SALT_REPEAL, "a-rate", RATE_400K)
    straight = _measure("a-rate", RATE_400K, "b-salt", SALT_REPEAL)
    assert flipped == straight


def test_same_key_clashes_are_refused_not_silently_overridden():
    assert _measure("a", SALT_REPEAL, "b", {"salt_cap": 5_000}) is None
    assert _measure("a", STD_PLUS, "b", {"std_deduction_bonus": 5_000}) is None
    assert _measure("a", AMT_PLUS, "b", AMT_PLUS) is None
    assert _measure("a", {"new_top_rate": 0.4}, "b", {"new_top_rate": 0.45}) is None
    with pytest.raises(ReformClashError):
        merge_reforms([SALT_REPEAL, {"salt_cap": 5_000}])


def test_two_reforms_of_one_instrument_family_clash_even_with_different_keys():
    # ctc_amount sets the under-6 and protected amounts too; a later
    # ctc_amount_under_6 would silently win over it.
    with pytest.raises(ReformClashError):
        merge_reforms([CTC_3K, {"ctc_amount_under_6": 2_500.0}])
    # ...but different instruments compose, and so do two changes of the rates.
    merged = merge_reforms([CTC_3K, EITC_CHILDLESS, SURTAX_1M, RATE_400K])
    assert merged["ordinary_rate_changes"] == ((400_000.0, 0.026), (1_000_000.0, 0.05))


def test_a_surtax_keeps_its_own_income_beside_a_change_of_the_rates():
    """Both have the same keys. The surtax is on all income and comes after the income tax."""
    surtax = {**SURTAX_1M, "income_rate_change_base": "agi"}
    assert merge_reforms([surtax, ALL_RATES_CUT]) == {
        **surtax,
        "ordinary_rate_changes": ((0.0, -0.05),),
    }
    with pytest.raises(ReformClashError):
        merge_reforms([surtax, {**surtax, "income_rate_change": 0.02}])


def test_merge_is_order_invariant():
    forward = merge_reforms([RATE_400K, SURTAX_1M, SALT_REPEAL])
    backward = merge_reforms([SALT_REPEAL, SURTAX_1M, RATE_400K])
    assert forward == backward


def test_no_microsim_reform_means_no_measurement():
    assert _measure("a", {}, "b", SALT_REPEAL) is None
    assert measured_interaction_share("corporate-28pct", "top-rate-39-6") is None
    assert measured_interaction_share("top-rate-39-6", "top-rate-39-6") is None


def test_measure_package_measures_only_interacting_measurable_pairs():
    found = pi.measure_package(["top-rate-39-6", "salt-cap-repeal", "corporate-28pct"])
    assert set(found) == {("salt-cap-repeal", "top-rate-39-6")}


def _credit_law(policy) -> dict[str, float]:
    """The credit's 2026 settings, as its score uses them."""
    today, proposed = schedules(policy, 2026)
    return {name: value for name, value in proposed.items() if value != today.get(name)}


@pytest.mark.parametrize("other", ["top-rate-39-6", "salt-cap-repeal", "charitable-deduction-cap"])
def test_the_childless_credit_measures_no_overlap(other, february_2026):
    """Build says these pairs do not overlap. Here is the evidence."""
    credit = _credit_law(create_restore_2021_childless_credit())
    m = _measure("credit", credit, "other", pi.microsim_reforms(other)[2026])
    assert m is not None
    assert m.standalone_a < 0 and m.standalone_b != 0
    assert abs(m.interaction) < 1e-9


def test_the_two_2021_credits_measure_no_overlap():
    m = _measure(
        "childless",
        _credit_law(create_restore_2021_childless_credit()),
        "children",
        _credit_law(create_restore_2021_child_credit()),
    )
    assert m is not None
    assert m.standalone_a < 0 and m.standalone_b < 0
    assert abs(m.interaction) < 1e-9


def test_a_measured_report_upgrades_the_status_and_states_the_share():
    selection = ["top-rate-39-6", "salt-cap-repeal"]
    measurements = pi.measure_package(selection)
    report = pi.classify_package(selection, measurements=measurements)
    assert report.status == "interacting_measured"
    (finding,) = report.measurable
    sentence = pi.describe_measurement(report, finding)
    assert "approximate" in sentence and "share and not a dollar figure" in sentence
    assert "$" not in sentence  # shares only: the levels are not list-price scale
    assert "lower than the two alone sum to" in sentence
