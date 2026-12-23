"""Five of the assistant's notes quote this calculator, so their figures are pinned.

Ask retrieves the notes in ``fiscal_model/assistant/knowledge`` and repeats what
they say. A note does not move when a score or the baseline does. The baseline
note described law that had ended eighteen months earlier, the 2017-law note
quoted a cost the calculator no longer gives, and the foreign-income note did both.
The capital gains note quoted a score of gains at death that no page showed.
These tests read the figures back out of the text and compare them with what the app
shows.
"""

from __future__ import annotations

import math
import re
from pathlib import Path

import pytest

import fiscal_model
from fiscal_model.app_data import PRESET_POLICIES
from fiscal_model.baseline import APP_DEFAULT_START_YEAR
from fiscal_model.employer_health_limit import INCOME_TAX, published_costs
from fiscal_model.policies import CapitalGainsPolicy, PolicyType, create_gains_at_death_tax
from fiscal_model.preset_handler import create_policy_from_preset
from fiscal_model.preset_ids import label_for_preset_id
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.validation.scorecard import cached_default_scorecard
from fiscal_model.validation.specialized_sectoral import validate_sectoral_policy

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

    total, share = _figures(note, r"Deficits add up to \$([\d.]+) trillion, about (\d+)% of GDP")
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
    lasting, first_year = _figures(
        note, r"This calculator uses ([\d.]+) for the lasting response and ([\d.]+) for the"
    )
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
    (raises,) = _figures(note, rf"This calculator \({window}\): \$([\d,]+) billion, starting from JCT")
    score = _live_score("cap-employer-health-exclusion", scorer)
    assert raises == pytest.approx(-score, abs=0.5)

    # The five-year cost in the table is the sum of the yearly costs the score starts from.
    (five_years,) = _figures(
        note, r"Employer health coverage left out of taxable income \| \$([\d,]+) billion"
    )
    costs = published_costs()[INCOME_TAX]
    assert five_years == pytest.approx(sum(costs.values()), abs=0.5)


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
