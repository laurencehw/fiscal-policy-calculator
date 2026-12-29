"""The older app's explanations, against the code they explain.

That app is frozen, so nobody rereads its texts when a constant moves. Its methods
page described formulas the engine had dropped a year earlier. Each test here takes
a figure or a link off a page and compares it with the value the code uses.
"""

from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from components.chrome import NEW_SITE_URL
from fiscal_model import constants
from fiscal_model.behavioral_weight import OTHER_ELASTICITY
from fiscal_model.corporate import create_biden_corporate_rate_only
from fiscal_model.distribution_core import QUINTILE_THRESHOLDS_2024
from fiscal_model.economic_feedback import (
    feedback_per_dollar,
    output_by_quarter,
    published,
    worked_out,
)
from fiscal_model.methods_manifest import load_methods_modules
from fiscal_model.models import SimpleMultiplierAdapter
from fiscal_model.policies import CapitalGainsPolicy, PolicyType, TaxPolicy
from fiscal_model.preset_ids import label_for_preset_id
from fiscal_model.receipts_timing import RATES
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.tax_expenditures_core import salt_cap_schedule
from fiscal_model.trade import (
    CONSUMER_SHARE,
    create_steel_tariff_25,
    create_trump_universal_10,
)
from fiscal_model.ui.tabs import (
    distribution_analysis,
    dynamic_scoring,
    methodology,
    results_summary,
    state_analysis,
    validation_scorecard,
)

ROOT = Path(__file__).resolve().parents[1]


class _Page:
    """Enough Streamlit to render a page and keep the words on it."""

    def __init__(self) -> None:
        self.parts: list[str] = []

    def __enter__(self) -> _Page:
        return self

    def __exit__(self, *_exc) -> bool:
        return False

    def columns(self, spec, **_kwargs) -> list[_Page]:
        return [self] * (spec if isinstance(spec, int) else len(spec))

    def expander(self, label, **_kwargs) -> _Page:
        self.parts.append(label)
        return self

    def metric(self, label, value, **_kwargs) -> None:
        self.parts.append(f"{label}: {value}")

    def __getattr__(self, _name):
        def write(body="", *_args, **_kwargs) -> None:
            if isinstance(body, str):
                self.parts.append(body)

        return write

    @property
    def text(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self.parts)).replace("\\$", "$")


def _figures(text: str, pattern: str) -> tuple[float, ...]:
    match = re.search(pattern, text)
    assert match, f"the page no longer says {pattern!r}"
    return tuple(float(group.replace(",", "")) for group in match.groups())


def _rate_change(threshold: float) -> TaxPolicy:
    return TaxPolicy(
        name="rate",
        description="one more point above a threshold",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.01,
        affected_income_threshold=threshold,
    )


def _ten_year_weight(threshold: float) -> float:
    """The weight over 2026 to 2035, from what a run loses of one more point."""
    policy = _rate_change(threshold)
    policy.start_year = 2026
    years = FiscalPolicyScorer(start_year=2026).score_policy(policy, dynamic=False).tax_years
    return float(years.response.sum() / years.static.sum() / policy.taxable_income_elasticity)


def _gains(**kwargs) -> CapitalGainsPolicy:
    return CapitalGainsPolicy(
        name="gains",
        description="one more point on capital gains",
        policy_type=PolicyType.CAPITAL_GAINS_TAX,
        rate_change=0.01,
        **kwargs,
    )


@pytest.fixture(scope="module")
def page() -> _Page:
    """The methods page without the scorecard tab, which has tests of its own."""
    patch = pytest.MonkeyPatch()
    patch.setattr(
        validation_scorecard, "render_validation_scorecard_tab", lambda **_kwargs: None
    )
    rendered = _Page()
    methodology.render_methodology_tab(rendered)
    patch.undo()
    return rendered


# ── The methods page ─────────────────────────────────────────────────────────


def test_the_response_to_a_rate_change(page) -> None:
    policy = _rate_change(400_000)
    weight = _ten_year_weight(400_000)

    (elasticity,) = _figures(page.text, r"\(ETI\) is \*\*([\d.]+)\*\*")
    assert elasticity == policy.taxable_income_elasticity
    (others,) = _figures(page.text, r"in the top bracket and ([\d.]+) for everybody else")
    assert others == OTHER_ELASTICITY
    (same_year,) = _figures(page.text, r"About (\d+)% of a tax year's change in rates arrives")
    assert same_year == pytest.approx(100 * RATES.share)
    everywhere, above = _figures(
        page.text, r"about ([\d.]+) for a change at every income, and ([\d.]+) above \$400,000"
    )
    assert everywhere == pytest.approx(_ten_year_weight(0), abs=0.01)
    assert above == pytest.approx(weight, abs=0.01)
    assert _figures(page.text, r"Above \$400,000 the weight \*w\* is about (\d\.\d+)") == (above,)
    assert "takes back a little under a fifth of the direct effect" in page.text
    assert 0.17 < elasticity * weight < 0.20


def test_the_capital_gains_method(page) -> None:
    policy = _gains()
    assert _figures(
        page.text, r"lasting elasticity is \*\*([\d.]+)\*\*, measured at a tax rate of (\d+)%"
    ) == (policy.persistent_elasticity, 100 * policy.elasticity_reference_rate)
    assert _figures(page.text, r"In the first year only, another \*\*([\d.]+)\*\*") == (
        policy.transitory_elasticity,
    )
    assert _figures(page.text, r"divides the elasticity by about ([\d.]+)\.") == (
        round(policy.lock_in_wedge(), 2),
    )


def test_the_dynamic_view(page) -> None:
    simple, path = SimpleMultiplierAdapter(), output_by_quarter()
    assert _figures(
        page.text,
        r"adds \*\*([\d.]+)\*\* of a dollar to output in the same quarter and \*\*([\d.]+)\*\* over two years",
    ) == pytest.approx((path[0], path.sum()))
    assert _figures(page.text, r"dollar of output brings in (\d+) cents") == (
        round(100 * feedback_per_dollar()),
    )
    assert _figures(
        page.text, r"simple multiplier too \(spending ([\d.]+), taxes (-[\d.]+)\)"
    ) == (simple.spending_multiplier, simple.tax_multiplier)


def test_the_low_and_high_estimates(page) -> None:
    assert _figures(
        page.text,
        r"starts at (\d+)% of the year's effect and grows by (\d+) points a year\. A tax "
        r"change gets ([\d.]+) times that share, a spending change ([\d.]+) times, and a "
        r"dynamic run ([\d.]+) times\. The side where the deficit is higher then gets "
        r"([\d.]+) times the result, and the other side ([\d.]+) times",
    ) == (
        100 * constants.BASE_UNCERTAINTY,
        100 * constants.UNCERTAINTY_GROWTH_PER_YEAR,
        constants.TAX_UNCERTAINTY_FACTOR,
        constants.SPENDING_UNCERTAINTY_FACTOR,
        constants.DYNAMIC_UNCERTAINTY_FACTOR,
        constants.ASYMMETRY_HIGH,
        constants.ASYMMETRY_LOW,
    )


def test_the_income_groups(page) -> None:
    cuts = tuple(low for low, _high in QUINTILE_THRESHOLDS_2024.values())[1:]
    assert (
        _figures(page.text, r"cut at \$([\d,]+), \$([\d,]+), \$([\d,]+) and \$([\d,]+)") == cuts
    )


def test_every_link_to_the_new_site_leads_somewhere(page) -> None:
    links = set(re.findall(re.escape(NEW_SITE_URL) + r"(/[^)\s]*)", page.text))
    assert links, "the page links to the new site under another address"
    modules = {module.id for module in load_methods_modules()}
    for link in links:
        path, _, anchor = link.partition("#")
        folder, *rest = path.strip("/").split("/")
        assert (ROOT / "web" / "app" / folder).is_dir(), link
        if folder == "explore":
            assert label_for_preset_id(rest[0]), link
            assert f'id="{anchor}"' in (
                ROOT / "web" / "app" / "explore" / "[id]" / "PresetBody.tsx"
            ).read_text(encoding="utf-8"), link
        elif anchor:
            assert anchor.removeprefix("ref-") in modules, link


@pytest.mark.parametrize(
    "dropped", ["ETI x 0.5", "short-run", "long-run elasticity", "lock-in multiplier", "TAXSIM"]
)
def test_methods_the_engine_dropped_stay_off_the_page(page, dropped) -> None:
    assert dropped not in page.text


# ── The notes under a dynamic run ────────────────────────────────────────────


def _parameters(notes: str) -> dict[str, float]:
    rows = [
        [cell.strip() for cell in line.strip("| ").split("|")]
        for line in notes.splitlines()
        if line.startswith("|")
    ]
    return {
        name: float(re.search(r"-?[\d.]+", value).group()) for name, value, *_ in rows[2:]
    }


def test_the_notes_under_each_dynamic_model() -> None:
    rows = {
        tuple(cell.strip() for cell in line.strip("| ").split("|"))[1:]
        for line in dynamic_scoring.PUBLISHED_RESPONSES_NOTES.splitlines()
        if line.startswith("|")
    }
    lowest, middle, top = (
        f"{100 * published(f'spent_{third}_third'):.0f}%" for third in ("lowest", "middle", "top")
    )
    assert rows == {
        ("Number", "Value"),
        ("--------", "-------"),
        (
            "Share of the money that is spent, by household income",
            f"{lowest}, {middle} and {top} in the lowest, middle and top third",
        ),
        ("Output from a dollar of demand, over two years", f"{output_by_quarter().sum():.2f}"),
        (
            "Hours for 1% more of the last dollar kept",
            f"{published('work_tenth_1')}% in the lowest tenth of earners, "
            f"{published('work_tenth_10')}% in the highest",
        ),
        (
            "Debt equal to 1% of GDP",
            f"{100 * published('normal_rate_from_debt'):.1f} basis points on short-term rates",
        ),
        (
            "Investment when the 10-year rate is one point higher",
            f"{published('investment_from_long_rate')}%",
        ),
        ("Revenue from extra output", f"{100 * feedback_per_dollar():.0f} cents per dollar"),
        ("Interest on added debt", f"{worked_out('interest_on_added_debt')}% a year"),
    }
    model = SimpleMultiplierAdapter()
    assert _parameters(dynamic_scoring.SIMPLE_MULTIPLIER_NOTES) == {
        "Spending multiplier, first year": model.spending_multiplier,
        "Tax multiplier, first year": model.tax_multiplier,
        "Part of a multiplier left a year later": model.multiplier_decay,
        "Part of the effect on output kept each year": model.monetary_offset,
        "Revenue from extra output": round(100 * model.marginal_tax_rate),
        "Interest on added debt": worked_out("interest_on_added_debt"),
    }


# ── What a result says it assumed ────────────────────────────────────────────


@pytest.mark.parametrize(
    ("policy", "behavioral", "expected"),
    [
        (_rate_change(400_000), 10.0, "- ETI: 0.25"),
        (_gains(), 10.0, "- Capital gains elasticity: 0.72 lasting, 1.2 more in the first year"),
        (create_biden_corporate_rate_only(), 10.0, "- A response rule of its own"),
        (create_biden_corporate_rate_only(), 0.0, "- No separate response"),
    ],
)
def test_a_result_names_only_the_response_it_used(policy, behavioral, expected) -> None:
    """Every tax policy inherits the ETI field, and most replace the rule that reads it."""
    page = _Page()
    scored = SimpleNamespace(
        behavioral=behavioral, baseline_vintage="CBO", window="FY2026-FY2035", mode=""
    )
    results_summary.render_assumptions_block(page, scored, {"policy": policy, "result": None})
    assert expected in page.parts
    assert ("ETI" in page.text) == ("ETI" in expected)


# ── Tariffs and states ───────────────────────────────────────────────────────


def test_the_tariff_panel_gives_no_split_it_did_not_compute() -> None:
    texts = []
    for policy in (create_trump_universal_10(), create_steel_tariff_25()):
        page = _Page()
        distribution_analysis._render_tariff_consumer_impact(page, policy)
        (share,) = _figures(
            page.text, r"assumes that (\d+)% of the duties reaches consumer prices"
        )
        assert share == pytest.approx(100 * CONSUMER_SHARE)
        assert "this app's own assumptions" in page.text
        assert "Quintile" not in page.text
        texts.append(page.text)
    assert texts[0] != texts[1]


def test_the_tariff_panel_quotes_the_checked_note() -> None:
    """Who pays is Yale's estimate, and the Ask note that carries it was checked."""
    page = _Page()
    distribution_analysis._render_tariff_consumer_impact(page, create_trump_universal_10())
    bottom, top = _figures(
        page.text, r"at ([\d.]+)% of disposable income for the second-lowest tenth of "
        r"households and ([\d.]+)% for the top tenth"
    )
    note = (
        ROOT / "fiscal_model" / "assistant" / "knowledge" / "yale_budget_lab_tariffs.md"
    ).read_text(encoding="utf-8")
    note = re.sub(r"\s+", " ", note)
    assert f"{bottom}% of disposable income. The top decile" in note
    assert f"{top}% of disposable income" in note
    assert distribution_analysis._YALE_TARIFFS_APRIL_2025 in note


def test_the_state_tab_dates_each_salt_cap() -> None:
    page = _Page()
    state_analysis._render_salt_section(
        page,
        "CA",
        "California",
        SimpleNamespace(
            pct_itemizers=0.1, avg_salt_deduction_itemizers=20_000, effective_salt_rate=0.1
        ),
        None,
    )
    assert _figures(
        page.text, r"\$10,000 SALT cap\*\* \(the law from (\d+) to (\d+), and again from (\d+)\)"
    ) == (2018, 2024, 2030)
    first, last, cap, floor = _figures(
        page.text, r"From (\d+) to (\d+) the cap is about \$([\d,]+), and it shrinks to \$([\d,]+)"
    )
    for year in range(int(first), int(last) + 1):
        schedule = salt_cap_schedule(year)
        assert schedule.cap_at(100_000) == pytest.approx(cap, rel=0.05)
        assert schedule.cap_at(1_000_000) == floor
    for year in (int(first) - 1, int(last) + 1):
        assert salt_cap_schedule(year).cap_at(100_000) == floor
