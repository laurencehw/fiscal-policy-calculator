"""The assistant's notes quote this calculator, so those figures are pinned.

Ask retrieves the notes in ``fiscal_model/assistant/knowledge`` and repeats what
they say. A note does not move when a score or the baseline does. The baseline
note described law that had ended eighteen months earlier, the 2017-law note
quoted a cost the calculator no longer gives, and the foreign-income note did both.
The capital gains note quoted a score of gains at death that no page showed.
These tests read the figures back out of the text and compare them with what the app
shows.
"""

from __future__ import annotations

import dataclasses
import math
import re
from pathlib import Path

import numpy as np
import pytest

import fiscal_model
from fiscal_model import tariff_model, trade
from fiscal_model.app_data import PRESET_POLICIES
from fiscal_model.assistant.knowledge_search import note_files
from fiscal_model.assistant.sources import allowlisted_domain
from fiscal_model.assistant.tools import TOOL_SCHEMAS, web_search_tool_definition
from fiscal_model.baseline import APP_DEFAULT_START_YEAR
from fiscal_model.behavioral_weight import OTHER_ELASTICITY
from fiscal_model.carbon_tax import create_carbon_tax_25, create_carbon_tax_50
from fiscal_model.climate import TODAYS_LAW, cost_of_all
from fiscal_model.corporate import CorporateTaxPolicy
from fiscal_model.economic_feedback import (
    Proposal,
    demand_weights,
    economy_of,
    feedback_per_dollar,
    output_by_quarter,
    published,
    work_through,
)
from fiscal_model.employer_health_limit import INCOME_TAX, published_costs
from fiscal_model.models.olg.parameters import OLGParameters
from fiscal_model.package_interactions import measured_interaction_share
from fiscal_model.policies import (
    CapitalGainsPolicy,
    PolicyType,
    TaxPolicy,
    create_gains_at_death_tax,
)
from fiscal_model.policy_status import get_policy_status
from fiscal_model.preset_handler import create_policy_from_preset
from fiscal_model.preset_ids import PRESET_ID_BY_LABEL, label_for_preset_id
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.validation.benchmark_sources import source_for
from fiscal_model.validation.feedback_checks import feedback_checks
from fiscal_model.validation.scorecard import cached_default_scorecard
from fiscal_model.validation.specialized_sectoral import validate_sectoral_policy
from fiscal_model.validation.specialized_tcja import validate_tcja_extension

KNOWLEDGE = Path(fiscal_model.__file__).parent / "assistant" / "knowledge"


def _note(name: str) -> str:
    """A note as one line, without Markdown bold or dollar escapes."""
    text = (KNOWLEDGE / name).read_text(encoding="utf-8")
    return " ".join(text.replace("**", "").replace("\\$", "$").split())


def _figures(text: str, pattern: str) -> tuple[float, ...]:
    match = re.search(pattern, text)
    assert match, f"the note no longer has this sentence: {pattern}"
    return tuple(float(group.replace(",", "")) for group in match.groups())


@pytest.fixture(scope="module")
def scorer() -> FiscalPolicyScorer:
    return FiscalPolicyScorer(start_year=APP_DEFAULT_START_YEAR)


def test_the_baseline_note_quotes_the_apps_own_baseline(scorer: FiscalPolicyScorer):
    note = _note("cbo_baseline_2026.md")
    baseline = scorer.baseline
    first, last = int(baseline.years[0]), int(baseline.years[-1])
    gdp = float(sum(baseline.nominal_gdp))

    assert f"shows FY{first}-{last}" in note

    total, share = _figures(
        note,
        r"Deficits, which the government covers by borrowing, add up to \$([\d.]+) trillion, "
        r"about (\d+)% of GDP",
    )
    assert total == pytest.approx(float(sum(baseline.deficit)) / 1000, abs=0.05)
    assert share == pytest.approx(100 * float(sum(baseline.deficit)) / gdp, abs=0.5)

    start, start_year, end, end_year = _figures(
        note, r"They go from \$([\d.]+) trillion in FY(\d+) to \$([\d.]+) trillion in FY(\d+)"
    )
    assert (start_year, end_year) == (first, last)
    assert start == pytest.approx(float(baseline.deficit[0]) / 1000, abs=0.05)
    assert end == pytest.approx(float(baseline.deficit[-1]) / 1000, abs=0.05)

    debt_start, debt_end = _figures(
        note, r"rises from (\d+)% of GDP at the end of FY\d+ to (\d+)% at the end of FY\d+"
    )
    debt = [
        100 * float(held) / float(output)
        for held, output in zip(baseline.debt_held_by_public, baseline.nominal_gdp, strict=True)
    ]
    assert debt_start == pytest.approx(debt[0], abs=0.5)
    assert debt_end == pytest.approx(debt[-1], abs=0.5)

    revenues, outlays = _figures(note, r"Revenues average ([\d.]+)% of GDP and outlays ([\d.]+)%")
    assert revenues == pytest.approx(100 * float(sum(baseline.total_revenues)) / gdp, abs=0.05)
    assert outlays == pytest.approx(100 * float(sum(baseline.total_outlays)) / gdp, abs=0.05)

    interest_start, interest_end = _figures(
        note, r"Net interest grows from \$([\d.]+) trillion to \$([\d.]+) trillion a year"
    )
    assert interest_start == pytest.approx(float(baseline.net_interest[0]) / 1000, abs=0.05)
    assert interest_end == pytest.approx(float(baseline.net_interest[-1]) / 1000, abs=0.05)


def test_the_2017_law_note_quotes_the_three_live_scores(scorer: FiscalPolicyScorer):
    note = _note("tcja_overview.md")
    window = f"FY{APP_DEFAULT_START_YEAR}-{APP_DEFAULT_START_YEAR + 9}"
    quoted = _figures(
        note,
        rf"This calculator \({window}\): \$([\d,]+) billion for the full extension, "
        r"\$([\d,]+) billion without the SALT cap, and \$([\d,]+) billion for the rate cuts alone",
    )
    for preset_id, figure in zip(
        ("tcja-full-extension", "tcja-extension-no-salt-cap", "tcja-rates-only"),
        quoted,
        strict=True,
    ):
        policy = create_policy_from_preset(PRESET_POLICIES[label_for_preset_id(preset_id)])
        score = scorer.score_policy(policy, dynamic=False).total_10_year_cost
        assert figure == pytest.approx(score, abs=0.5), preset_id

    below_cbo, below_committee = _figures(
        note,
        r"the full extension is (\d+)% below CBO's figure\. "
        r"Without the SALT cap it is (\d+)% below the Committee's",
    )
    for row, stated in (("tcja_full_extension", below_cbo), ("tcja_no_salt_cap", below_committee)):
        gap = validate_tcja_extension(row, verbose=False).percent_difference
        assert stated == pytest.approx(-gap, abs=0.5), row


def test_the_foreign_income_note_quotes_the_two_live_scores(scorer: FiscalPolicyScorer):
    note = _note("international_tax.md")
    window = f"FY{APP_DEFAULT_START_YEAR}-{APP_DEFAULT_START_YEAR + 9}"
    quoted = _figures(
        note,
        rf"This calculator \({window}\): \$([\d,]+) billion from taxing foreign profits "
        r"at the full rate with full credits, and \$([\d,]+) billion from ending the export",
    )
    for preset_id, figure in zip(("gilti-reform", "fdii-repeal"), quoted, strict=True):
        policy = create_policy_from_preset(PRESET_POLICIES[label_for_preset_id(preset_id)])
        score = scorer.score_policy(policy, dynamic=False).total_10_year_cost
        assert figure == pytest.approx(-score, abs=0.5), preset_id

    under, over = _figures(
        note, r"the first is (\d+)% below CBO's figure and the second is (\d+)% above Tax"
    )
    gaps = {
        row: validate_sectoral_policy("International", row, verbose=False).percent_difference
        for row in ("foreign_profits_full_rate", "export_deduction_repeal")
    }
    # The published figures are negative, so a positive gap is a score that raises less.
    assert under == pytest.approx(gaps["foreign_profits_full_rate"], abs=0.5)
    assert over == pytest.approx(-gaps["export_deduction_repeal"], abs=0.5)


def _live_score(preset_id: str, scorer: FiscalPolicyScorer) -> float:
    policy = create_policy_from_preset(PRESET_POLICIES[label_for_preset_id(preset_id)])
    return float(scorer.score_policy(policy, dynamic=False).total_10_year_cost)


def test_the_capital_gains_note_quotes_the_live_scores(scorer: FiscalPolicyScorer):
    note = _note("capital_gains.md")
    window = f"FY{APP_DEFAULT_START_YEAR}-{APP_DEFAULT_START_YEAR + 9}"
    full, exempt = _figures(
        note,
        rf"This calculator \({window}\): \$([\d,]+) billion from taxing gains at death with "
        r"no exemption, and \$([\d,]+) billion if the first \$1 million",
    )
    assert full == pytest.approx(-_live_score("step-up-basis-eliminate", scorer), abs=0.5)
    with_exemption = create_gains_at_death_tax(
        exemption=1_000_000, start_year=APP_DEFAULT_START_YEAR
    )
    score = scorer.score_policy(with_exemption, dynamic=False).total_10_year_cost
    assert exempt == pytest.approx(-score, abs=0.5)

    (under,) = _figures(note, r"Over CBO's years its score is (\d+)% below CBO's")
    row = next(
        entry
        for entry in cached_default_scorecard().entries
        if entry.policy_id == "gains_at_death_no_exemption"
    )
    assert under == pytest.approx(row.percent_difference, abs=0.5)


def test_the_capital_gains_note_states_the_calculators_own_response():
    note = _note("capital_gains.md")
    policy = CapitalGainsPolicy(
        name="note",
        description="note",
        policy_type=PolicyType.CAPITAL_GAINS_TAX,
        rate_change=0.10,
    )
    (lasting,) = _figures(note, r"This calculator uses the Treasury's ([\d.]+) for the lasting response")
    (first_year,) = _figures(note, r"In the first year it adds ([\d.]+) for the sales people move")
    assert lasting == policy.persistent_elasticity
    assert first_year == policy.transitory_elasticity

    per_point = policy.persistent_elasticity / policy.elasticity_reference_rate
    points, fewer = _figures(
        note, r"A rate (\d+) points higher then cuts the gains people take by about (\d+)%"
    )
    assert fewer == pytest.approx(100 * (1 - math.exp(-per_point * points / 100)), abs=0.5)
    (best,) = _figures(note, r"Past a rate of about (\d+)%, a further increase would lose money")
    assert best == pytest.approx(100 / per_point, abs=0.5)


def test_the_tax_expenditure_note_quotes_the_live_health_score(scorer: FiscalPolicyScorer):
    note = _note("jct_tax_expenditures.md")
    window = f"FY{APP_DEFAULT_START_YEAR}-{APP_DEFAULT_START_YEAR + 9}"
    (raises,) = _figures(note, rf"This calculator \({window}\): \$([\d,]+) billion")
    score = _live_score("cap-employer-health-exclusion", scorer)
    assert raises == pytest.approx(-score, abs=0.5)

    # The one beside CBO's figure for the same limit is the comparison's.
    (beside,) = _figures(note, r"where the calculator has \$([\d,]+) billion")
    rows = {row.policy_id: row for row in cached_default_scorecard().entries}
    assert beside == pytest.approx(-rows["employer_health_limit_median"].model_10yr_billions, abs=0.5)

    # The five-year cost in the table is the sum of JCT's yearly costs, which only check the score.
    (five_years,) = _figures(
        note, r"Employer health coverage left out of taxable income \| \$([\d,]+) billion"
    )
    costs = published_costs()["jct_2026_12", INCOME_TAX]
    assert five_years == pytest.approx(sum(costs.values()), abs=0.5)


def test_the_state_and_local_note_quotes_the_live_salt_score(scorer: FiscalPolicyScorer):
    note = _note("state_local_fiscal.md")
    window = f"{APP_DEFAULT_START_YEAR}-{APP_DEFAULT_START_YEAR + 9}"
    page, on_their_years = _figures(
        note,
        rf"This calculator gives \$([\d,]+) billion for ending it over fiscal {window} "
        r"\(`salt-cap-repeal`\), and \$([\d,]+) billion over the years Tax Foundation counts",
    )
    assert page == pytest.approx(_live_score("salt-cap-repeal", scorer), abs=0.5)
    rows = {row.policy_id: row for row in cached_default_scorecard().entries}
    row = rows["salt_cap_repeal_current_law"]
    assert on_their_years == pytest.approx(row.model_10yr_billions, abs=0.5)
    assert f"${row.official_10yr_billions:,.0f} billion over 2027-2036" in note


def test_the_note_on_tax_breaks_quotes_the_scores_of_ending_two_deductions(scorer: FiscalPolicyScorer):
    note = _note("jct_tax_expenditures.md")
    window = f"{APP_DEFAULT_START_YEAR}-{APP_DEFAULT_START_YEAR + 9}"
    rows = {row.policy_id: row for row in cached_default_scorecard().entries}
    pages = {
        "mortgage-deduction-eliminate": "eliminate_mortgage",
        "salt-deduction-eliminate": "salt_deduction_repeal_current_law",
    }
    for preset_id, policy_id in pages.items():
        (raises,) = _figures(
            note, rf"This calculator gives \$([\d,]+) billion over fiscal {window} \(`{preset_id}`\)"
        )
        assert raises == pytest.approx(-_live_score(preset_id, scorer), abs=0.5)
        assert f"${-rows[policy_id].official_10yr_billions:,.0f} billion over 2027-2036" in note

    assert "-$495.0B" in source_for("eliminate_mortgage").note and "$495 billion over fiscal 2026-2035" in note
    others = " ".join(source_for("salt_deduction_repeal_current_law").alternatives)
    assert "$350B of savings over ten years" in others and "$350 billion over ten years" in note
    older = rows["eliminate_salt"].official_10yr_billions
    assert f"${-older:,.0f} billion for state and local taxes over 2025-2034" in note

    both = measured_interaction_share(*pages)
    assert both is not None and both.share_of_a is not None
    lost = abs(both.share_of_a * _live_score("mortgage-deduction-eliminate", scorer))
    alone = sum(-_live_score(preset_id, scorer) for preset_id in pages)
    assert both.a == "mortgage-deduction-eliminate"
    assert f"raise about {100 * lost / alone:.0f}% less than the sum of the two" in note


def test_no_note_still_says_the_2017_provisions_are_due_to_expire():
    """They were made permanent in July 2025. Several notes missed it."""
    stale = re.compile(
        r"TCJA expires|TCJA expiry|assumes the TCJA individual provisions expire|"
        r"scheduled to sunset|individual TCJA provisions sunset",
        re.IGNORECASE,
    )
    for path in sorted(KNOWLEDGE.glob("*.md")):
        found = stale.search(_note(path.name))
        assert not found, (path.name, found and found.group(0))


def test_the_social_security_note_quotes_the_three_live_scores(scorer: FiscalPolicyScorer):
    note = _note("ssa_trustees_2026.md")
    last = APP_DEFAULT_START_YEAR + 9
    quoted = re.findall(
        rf"This calculator: \$([\d,.]+) billion over {APP_DEFAULT_START_YEAR} to {last}", note
    )
    for preset_id, figure in zip(
        ("ss-cap-eliminate", "ss-cap-90pct", "ss-donut-250k"), quoted, strict=True
    ):
        assert float(figure.replace(",", "")) == pytest.approx(
            -_live_score(preset_id, scorer), abs=0.05
        ), preset_id


def _output_from(spending: list[float]) -> list[float]:
    """Dollars of output that demand adds each year on the proposal pages, for dollars spent."""
    spent = np.array(spending + [0.0] * (10 - len(spending)))
    nothing = np.zeros(10)
    economy = economy_of(FiscalPolicyScorer(start_year=APP_DEFAULT_START_YEAR).baseline)
    answer = work_through(economy, Proposal(spent, spent, nothing, nothing))
    return list(answer.output_from_demand / 100 * economy.gdp)


def test_the_multiplier_notes_describe_the_view_the_pages_show():
    note = _note("fiscal_multipliers.md")

    assert _figures(
        note, r"(\d+)% of benefits, and (\d+)%, (\d+)% or (\d+)% of a dollar to households in the lowest"
    ) == pytest.approx(
        [
            100 * published(f"spent_{whose}")
            for whose in ("benefits", "lowest_third", "middle_third", "top_third")
        ]
    )

    first, second, third = _figures(
        note,
        r"in the first year, adds \$([\d.]+) to output in that year, and takes away "
        r"\$([\d.]+) in the second and \$([\d.]+) in the third",
    )
    assert (first, -second, -third) == pytest.approx(_output_from([1.0])[:3], abs=0.005)

    yearly = _output_from([1.0] * 10)
    first, second, third = _figures(
        note,
        r"One extra dollar spent every year adds \$([\d.]+), \$([\d.]+) and \$([\d.]+) in "
        r"the first three fiscal years\. The effect gets smaller after two years and ends after five\.",
    )
    assert (first, second, third) == pytest.approx(yearly[:3], abs=0.005)
    # The five years run from January, so the sixth fiscal year holds the last quarter of them.
    weights = list(demand_weights())
    assert len(weights) == 5 and weights[:2] == [1.0, 1.0] and max(weights[2:]) < 1.0
    assert yearly[5] > 0.005
    assert yearly[6:] == [0.0] * 4

    first, both_years, receipts = _figures(
        _note("key_definitions.md"),
        r"\$([\d.]+) for each dollar of extra demand in the quarter it is spent and "
        r"\$([\d.]+) over two years, by numbers that CBO has published, and (\d+) cents",
    )
    path = output_by_quarter()
    assert (first, both_years) == pytest.approx((path[0], path.sum()))
    concepts = _note("dynamic_scoring_concepts.md")
    for cents in (
        receipts,
        *_figures(note, r"Each extra dollar of output brings in (\d+) cents for the federal budget"),
        *_figures(concepts, r"(\d+) cents of federal revenue for each extra"),
    ):
        assert cents == pytest.approx(100 * feedback_per_dollar(), abs=0.5)

    gaps = [100 * abs(check.lines[2].here / check.lines[2].cbo - 1) for check in feedback_checks()]
    assert _figures(concepts, r"its amounts are (\d+)% to (\d+)% off") == pytest.approx(
        (min(gaps), max(gaps)), abs=0.5
    )


def test_the_definitions_note_states_the_responses_the_scores_use():
    note = _note("key_definitions.md")
    top, others = _figures(
        note,
        r"Ordinary income: an elasticity of taxable income of ([\d.]+) for people in the top "
        r"bracket, and ([\d.]+) for everybody else\.",
    )
    assert (top, others) == (TaxPolicy.taxable_income_elasticity, OTHER_ELASTICITY)

    lasting, first_year, rate = _figures(
        note,
        r"Capital gains: ([\d.]+) for the lasting response, the one the Treasury uses, and "
        r"([\d.]+) more in the first year.*?read at a (\d+)% tax rate",
    )
    assert (lasting, first_year) == (
        CapitalGainsPolicy.persistent_elasticity,
        CapitalGainsPolicy.transitory_elasticity,
    )
    assert rate == pytest.approx(100 * CapitalGainsPolicy.elasticity_reference_rate)

    (moved,) = _figures(note, r"lowers the profits companies report in the United States by ([\d.]+)%")
    assert moved == CorporateTaxPolicy.profit_shifting_semi_elasticity

    model = OLGParameters()
    groups, youngest, oldest = _figures(note, r"uses one with (\d+) age groups, from (\d+) to (\d+)")
    assert groups == model.n_cohorts
    assert oldest - youngest + 1 == groups
    (groups,) = _figures(_note("dynamic_scoring_concepts.md"), r"long-run model with (\d+) age groups")
    assert groups == model.n_cohorts


def test_the_debt_notes_quote_the_apps_own_baseline(scorer: FiscalPolicyScorer):
    baseline = scorer.baseline
    years = [int(year) for year in baseline.years]
    gdp = [float(value) for value in baseline.nominal_gdp]
    debt = [float(value) for value in baseline.debt_held_by_public]
    interest = [float(value) for value in baseline.net_interest]
    rates = {years[i]: 100 * interest[i] / debt[i - 1] for i in range(1, len(years))}
    growth = {years[i]: 100 * (gdp[i] / gdp[i - 1] - 1) for i in range(1, len(years))}

    note = _note("debt_sustainability.md")
    low, first, high, last = _figures(
        note, r"divided by the debt a year earlier go from ([\d.]+)% in FY(\d+) to ([\d.]+)% in FY(\d+)"
    )
    assert (first, last) == (years[1], years[-1])
    assert (low, high) == pytest.approx((rates[years[1]], rates[years[-1]]), abs=0.05)
    fast, slow = _figures(note, r"Growth in GDP goes from ([\d.]+)% to ([\d.]+)%")
    assert (fast, slow) == pytest.approx((growth[years[1]], growth[years[-1]]), abs=0.05)
    (crossing,) = _figures(note, r"The two cross in FY(\d+)")
    assert crossing == min(year for year in rates if rates[year] > growth[year])
    (primary,) = _figures(note, rf"Primary deficits average ([\d.]+)% of GDP over FY{years[0]}-{years[-1]}")
    assert primary == pytest.approx(
        100 * float(sum(baseline.primary_deficit)) / sum(gdp), abs=0.05
    )

    (one_percent,) = _figures(
        _note("cbo_long_term_outlook.md"),
        rf"One percent of GDP is about \$(\d+) billion in fiscal year {years[0]}",
    )
    assert one_percent == pytest.approx(gdp[0] / 100, abs=0.5)


def test_the_clean_energy_note_describes_the_pages(scorer: FiscalPolicyScorer):
    note = _note("ira_clean_energy.md")
    assert "extending the credits are archived pages" in note
    for preset_id in ("ira-clean-energy-repeal", "ev-credit-repeal", "ira-clean-energy-extend"):
        status = get_policy_status(label_for_preset_id(preset_id))
        assert status is not None and status.pre_2025_law, preset_id

    everything, vehicles, keeping = _figures(
        note,
        r"ending all of them saves about \$([\d,]+) billion, ending the ones for vehicles about "
        r"\$(\d+) billion, and keeping them after 2032 costs about \$(\d+) billion",
    )
    assert everything == pytest.approx(-_live_score("ira-clean-energy-repeal", scorer), abs=0.5)
    assert vehicles == pytest.approx(-_live_score("ev-credit-repeal", scorer), abs=0.5)
    assert keeping == pytest.approx(_live_score("ira-clean-energy-extend", scorer), abs=0.5)
    ended, halved = _figures(
        note,
        r"Ending all eight from January 2027 saves about \$(\d+) billion\. A smaller step, which halves the "
        r"credits for clean electricity and nuclear plants and ends the ones for clean fuel and stored "
        r"carbon, saves about \$(\d+) billion",
    )
    assert ended == pytest.approx(-_live_score("clean-energy-credits-end", scorer), abs=0.5)
    assert halved == pytest.approx(-_live_score("clean-energy-credits-halve", scorer), abs=0.5)
    left, first, last = _figures(
        note,
        r"changed at \$(\d+) billion over fiscal years 2026-2035, with what owners without tax are "
        r"paid. For 2026 alone it has \$(\d+) billion, and for 2035 \$(\d+) billion",
    )
    assert left == pytest.approx(cost_of_all(range(2026, 2036), TODAYS_LAW), abs=0.5)
    assert first == pytest.approx(cost_of_all([2026], TODAYS_LAW), abs=0.5)
    assert last == pytest.approx(cost_of_all([2035], TODAYS_LAW), abs=0.5)

    high, low, rise = _figures(
        note, r"Its carbon taxes start at \$(\d+) and \$(\d+) a ton and rise (\d+)% a year"
    )
    for price, policy in ((high, create_carbon_tax_50()), (low, create_carbon_tax_25())):
        assert price == policy.carbon_tax_per_ton
        assert rise == pytest.approx(100 * policy.carbon_tax_growth_rate)
    (raised,) = _figures(note, r"\$50 tax raises about \$([\d.]+) trillion over ten years")
    assert raised == pytest.approx(-_live_score("carbon-tax-50", scorer) / 1000, abs=0.05)

    rows = {entry.policy_id: entry for entry in cached_default_scorecard().entries}
    below, published = _figures(
        note, r"about (\d+)% below Tax Foundation's 2019 estimate of the same design, \$([\d,]+) billion"
    )
    row = rows["carbon_tax_50"]
    assert published == pytest.approx(-row.official_10yr_billions, abs=0.5)
    assert below == pytest.approx(row.percent_difference, abs=0.5)
    here, published = _figures(
        note, r"the smaller step comes out at \$([\d.]+) billion, beside its \$([\d.]+) billion"
    )
    row = rows["halve_clean_energy_credits"]
    assert published == pytest.approx(-row.official_10yr_billions, abs=0.05)
    assert here == pytest.approx(-row.model_10yr_billions, abs=0.05)
    published, above = _figures(
        note, r"CBO has \$([\d.]+) billion over 2027-2036 .*? comes out about (\d+)% above it"
    )
    row = rows["carbon_tax_25_cbo_2026"]
    assert published == pytest.approx(-row.official_10yr_billions, abs=0.05)
    assert above == pytest.approx(-row.percent_difference, abs=0.5)


def test_the_tariff_notes_describe_the_scores(scorer: FiscalPolicyScorer):
    note, yale = _note("tariff_scoring_methodology.md"), _note("yale_budget_lab_tariffs.md")
    ended = _live_score("tariffs-end-added-since-2025", scorer) / 1000
    for text, pattern in (
        (note, r"ending them all would lose \$([\d.]+) trillion"),
        (yale, r"added since January 2025, which loses \$([\d.]+) trillion"),
    ):
        assert _figures(text, pattern) == (pytest.approx(ended, abs=0.005),)
    (duties,) = _figures(note, r"duties on imports came to about \$(\d+) billion")
    flows = tariff_model.load_flows()
    assert duties == pytest.approx(float((flows.imports * flows.old).sum()), abs=0.5)

    policy = trade.create_trump_universal_10()
    policy.start_year = APP_DEFAULT_START_YEAR
    found = policy.trade_summary()
    said = _figures(
        note,
        r"A 10% tariff on all imports would bring in \$([\d.]+) trillion .*? takes off "
        r"\$([\d.]+) trillion .*? and \$([\d.]+) trillion .*? which leaves \$([\d.]+) trillion",
    )
    for figure, key in zip(
        said,
        ("duties_owed", "lost_to_response", "lost_in_other_taxes", "net_revenue"),
        strict=True,
    ):
        assert figure == pytest.approx(found[key] / 1000, abs=0.05), key

    rows = {entry.policy_id: entry for entry in cached_default_scorecard().entries}
    gaps = _figures(
        note, r"comes out about (\d+)% above Tax Foundation's .*? tariffs about (\d+)% above it"
    )
    for gap, row in zip(gaps, ("tariffs_in_force", "tariffs_metals_in_force"), strict=True):
        assert gap == pytest.approx(rows[row].percent_difference, abs=0.5), row

    (passed_on,) = _figures(yale, r"assume that (\d+)% of the duties reaches consumer prices")
    assert passed_on == pytest.approx(100 * trade.CONSUMER_SHARE)


def test_the_medicare_note_describes_the_drug_pages():
    """It once called the package "the three together", which it never was."""
    note = _note("medicare_medicaid_drivers.md")
    assert "a $35 insulin cap for private insurance, and wider negotiation together with that cap" in note
    cap, package = (
        create_policy_from_preset(PRESET_POLICIES[label_for_preset_id(preset_id)])
        for preset_id in ("insulin-cap-universal", "drug-reform-comprehensive")
    )
    for policy in (cap, package):
        assert policy.insulin_cap_monthly == 35
        assert policy.extend_to_private and not policy.insulin_medicare_part
    assert package.expand_negotiation and not cap.expand_negotiation
    assert not package.reference_pricing and not package.manufacturer_discount_pct


def test_every_code_name_in_a_note_exists():
    """The old notes sent the assistant to a Medicare tool that was never built."""
    tools = {schema["name"] for schema in TOOL_SCHEMAS} | {web_search_tool_definition()["name"]}
    settings = {field.name for field in dataclasses.fields(CapitalGainsPolicy)}
    known = tools | settings | {CapitalGainsPolicy.__name__} | set(PRESET_ID_BY_LABEL.values())
    unknown = {
        (path.name, name)
        for path in note_files(KNOWLEDGE)
        for name in re.findall(r"`([^`\n]+)`", path.read_text(encoding="utf-8"))
        if name.split("(")[0] not in known and allowlisted_domain(f"https://{name}/") is None
    }
    assert not unknown
