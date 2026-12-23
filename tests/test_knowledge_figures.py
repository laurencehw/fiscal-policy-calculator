"""Two of the assistant's notes quote this calculator, so their figures are pinned.

Ask retrieves the notes in ``fiscal_model/assistant/knowledge`` and repeats what
they say. A note does not move when a score or the baseline does. The baseline
note described law that had ended eighteen months earlier, and the 2017-law note
quoted a cost the calculator no longer gives. These tests read the
figures back out of the text and compare them with what the app shows.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import fiscal_model
from fiscal_model.app_data import PRESET_POLICIES
from fiscal_model.baseline import APP_DEFAULT_START_YEAR
from fiscal_model.preset_handler import create_policy_from_preset
from fiscal_model.preset_ids import label_for_preset_id
from fiscal_model.scoring import FiscalPolicyScorer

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
