"""The caption under a Social Security cap score (lane REVIEW-SS-cap).

Three shipped designs stopped printing a flat annual set to a target and are
priced from SSA's wage distribution. Each prints a sentence saying why its
number moved. The sentence reads a pinned record of what the page used to say,
so the load-bearing test here is the **drift test**: it re-scores each row and
fails if a pinned figure stops matching.

This file tested the fitted-target caption (lane H13) until that caption lost
its last fitted target.
"""

from __future__ import annotations

import inspect
from types import SimpleNamespace

import pytest

from fiscal_model.payroll import (
    OASDI_EMPLOYER_SHARE,
    PayrollTaxPolicy,
    create_expand_niit,
    create_ss_cap_90_percent,
    create_ss_donut_hole,
    create_ss_eliminate_cap,
    create_ss_rate_increase,
)
from fiscal_model.policies import PolicyType, TaxPolicy
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.ui.tabs.results_summary import (
    _SS_CAP_RECORDS,
    render_headline_block,
    ss_wage_distribution_caption,
)
from fiscal_model.validation.specialized_household import validate_payroll_policy
from fiscal_model.validation.target_revisions import superseded_targets_for

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")

FACTORIES = {
    "ss_donut_250k": create_ss_donut_hole,
    "ss_cap_90_pct": create_ss_cap_90_percent,
    "ss_eliminate_cap": create_ss_eliminate_cap,
}


def _caption(policy) -> str:
    result = FiscalPolicyScorer(start_year=policy.start_year).score_policy(policy)
    return ss_wage_distribution_caption(policy, result)


# ---------------------------------------------------------------------------
# The drift test: the reason pinned figures are allowed at all
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("case_id", sorted(_SS_CAP_RECORDS))
def test_the_pinned_record_matches_the_scorecard_and_the_ledger(case_id):
    record = _SS_CAP_RECORDS[case_id]
    row = validate_payroll_policy(case_id, verbose=False)
    assert row.model_10yr == pytest.approx(record.battery_10yr, abs=0.05)
    assert row.official_10yr == pytest.approx(record.cbo_10yr, abs=0.05)
    superseded = superseded_targets_for(case_id)[-1]
    assert superseded.official_10yr_billions == pytest.approx(record.superseded_10yr)


# ---------------------------------------------------------------------------
# What each caption says, on a real scored run
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("case_id", "phrases"),
    [
        (
            "ss_donut_250k",
            (r"until 2026-11-19 this preset printed -\$2,700.0B", r"wages above \$250,000"),
        ),
        (
            "ss_cap_90_pct",
            (
                r"until 2026-12-23 this preset printed -\$800.0B",
                "CBO's estimate from 2018",
                r"between the taxable maximum (\$191,100 that year) and the new one (\$345,816)",
                r"\$727.6B over FY2025-2034",
                "10.5% higher",
            ),
        ),
        (
            "ss_eliminate_cap",
            (
                r"until 2026-12-23 this preset printed -\$3,200.0B",
                "an unpublished figure",
                r"wages above the taxable maximum (\$191,100 that year)",
                r"\$1,893.3B over FY2027-2036",
                "10.9% higher",
            ),
        ),
    ],
)
def test_the_caption_says_what_the_page_printed_and_what_cbo_prints(case_id, phrases):
    caption = _caption(FACTORIES[case_id](start_year=2026))
    for phrase in phrases:
        assert phrase in caption, (phrase, caption)


@pytest.mark.parametrize("case_id", ["ss_cap_90_pct", "ss_eliminate_cap"])
def test_the_figures_in_the_caption_come_from_the_run(case_id):
    policy = FACTORIES[case_id](start_year=2026)
    result = FiscalPolicyScorer(start_year=2026).score_policy(policy)
    caption = ss_wage_distribution_caption(policy, result)
    gross = float(result.static_revenue_effect.sum())
    net = -float(result.total_10_year_cost)
    first_full, last = float(result.static_revenue_effect[1]), float(
        result.static_revenue_effect[-1]
    )
    for figure in (gross, net, first_full, last):
        assert rf"\${figure:,.0f}B" in caption, (figure, caption)
    assert "In 20" not in caption  # only a donut closes


@pytest.mark.parametrize("case_id", sorted(FACTORIES))
def test_every_dollar_sign_is_escaped(case_id):
    """An unescaped ``$`` in a ``st.caption`` renders as a KaTeX math span."""
    caption = _caption(FACTORIES[case_id](start_year=2026))
    assert caption
    for index, char in enumerate(caption):
        if char == "$":
            assert index and caption[index - 1] == "\\", caption[max(0, index - 40) : index + 10]


# ---------------------------------------------------------------------------
# When it must not fire: the sentence names one shipped design
# ---------------------------------------------------------------------------


def _probe(**changes) -> PayrollTaxPolicy:
    return PayrollTaxPolicy(
        name="probe",
        description="probe",
        policy_type=PolicyType.PAYROLL_TAX,
        employer_share=OASDI_EMPLOYER_SHARE,
        **changes,
    )


@pytest.mark.parametrize(
    "policy",
    [
        create_ss_donut_hole(400_000),
        create_expand_niit(),
        create_ss_rate_increase(0.01),
        _probe(ss_new_cap=300_000.0),
        _probe(ss_cap_change=50_000.0),
        _probe(ss_cover_90_pct=True, ss_donut_hole_start=400_000.0),
        _probe(ss_eliminate_cap=True, ss_rate_change=0.01),
    ],
    ids=["donut-400k", "niit", "rate", "new-cap", "cap-change", "cap-and-donut", "cap-and-rate"],
)
def test_no_caption_for_any_other_payroll_policy(policy):
    assert _caption(policy) == ""


def test_no_caption_when_a_flat_annual_prices_the_policy():
    policy = create_ss_eliminate_cap()
    policy.annual_revenue_change_billions = 320.0
    assert _caption(policy) == ""


def test_no_caption_for_a_non_payroll_policy():
    policy = TaxPolicy(
        name="Not payroll",
        description="+1pp above $400K",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.01,
        affected_income_threshold=400_000,
    )
    assert _caption(policy) == ""
    assert ss_wage_distribution_caption(object(), SimpleNamespace()) == ""


# ---------------------------------------------------------------------------
# The caption is wired into the headline block
# ---------------------------------------------------------------------------


def test_caption_is_rendered_under_the_headline():
    source = inspect.getsource(render_headline_block)
    assert "ss_wage_distribution_caption(policy, result)" in source
