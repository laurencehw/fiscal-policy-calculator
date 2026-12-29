"""
Regression tests for package wiring and baseline/data fallbacks.
"""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))

from components.results import render_score_surface
from fiscal_model.app_data import CBO_SCORE_MAP, PRESET_POLICIES
from fiscal_model.baseline import APP_DEFAULT_START_YEAR, CBOBaseline
from fiscal_model.data import CapitalGainsBaseline, FREDData, IRSSOIData
from fiscal_model.policies import PolicyType, SpendingPolicy, TaxPolicy
from fiscal_model.preset_handler import create_policy_from_preset
from fiscal_model.ui import (
    PRESET_POLICY_PACKAGES,
    build_app_dependencies,
    build_macro_scenario,
    build_scorable_policy_map,
    calculate_spending_policy_result,
    calculate_tax_policy_result,
    render_spending_policy_inputs,
    render_tax_policy_inputs,
    run_microsim_calculation,
)
from fiscal_model.ui.calculation_controller import (
    ensure_results_state,
    execute_calculation_if_requested,
    render_sidebar_inputs,
)
from fiscal_model.ui.controller_utils import run_with_spinner_feedback
from fiscal_model.ui.settings_controller import render_settings_tab
from fiscal_model.ui.tabs import (
    render_detailed_results_tab,
    render_distribution_tab,
    render_dynamic_scoring_tab,
    render_long_run_growth_tab,
    render_methodology_tab,
    render_policy_comparison_tab,
    render_policy_package_tab,
    render_results_summary_tab,
)
from fiscal_model.ui.tabs_controller import build_main_tabs, render_footer, render_result_tabs


def test_package_level_app_data_imports():
    assert isinstance(PRESET_POLICIES, dict)
    assert isinstance(CBO_SCORE_MAP, dict)
    assert len(PRESET_POLICIES) > 0


def test_excel_export_dependency_declared():
    repo_root = Path(__file__).parent.parent
    requirements_text = (repo_root / "requirements.txt").read_text(encoding="utf-8")
    pyproject_text = (repo_root / "pyproject.toml").read_text(encoding="utf-8")

    assert "openpyxl" in requirements_text
    assert "openpyxl" in pyproject_text


def test_biden_2025_proposal_in_tcja_dropdown():
    """Regression: Top Rate to 39.6% (Biden FY2025) must appear in the TCJA / Individual category dropdown.

    Top Rate to 39.6% (Biden FY2025) uses ui_category="TCJA / Individual" (not is_tcja=True) so it
    shows alongside TCJA extension options without routing through TCJA scoring.
    """
    from fiscal_model.ui.policy_input import _preset_category, _short_display_name

    # Collect TCJA / Individual presets
    tcja_presets = [
        n for n, d in PRESET_POLICIES.items()
        if n != "Custom Policy" and _preset_category(d) == "TCJA / Individual"
    ]
    assert "Top Rate to 39.6% (Biden FY2025)" in tcja_presets, (
        "Top Rate to 39.6% (Biden FY2025) is missing from PRESET_POLICIES TCJA / Individual category"
    )

    # Simulate the short_names dict the selectbox uses
    short_names = {_short_display_name(n): n for n in tcja_presets}
    assert "Top Rate to 39.6% (Biden FY2025)" in short_names, (
        "Top Rate to 39.6% (Biden FY2025) short display name collides with another preset and was overwritten"
    )
    assert short_names["Top Rate to 39.6% (Biden FY2025)"] == "Top Rate to 39.6% (Biden FY2025)"

    # Ensure no collisions exist for any TCJA / Individual preset
    seen: dict[str, str] = {}
    for original_name in tcja_presets:
        short = _short_display_name(original_name)
        assert short not in seen, (
            f"Collision in TCJA / Individual dropdown: '{seen[short]}' and '{original_name}' "
            f"both map to '{short}'"
        )
        seen[short] = original_name


def test_biden_2025_not_scored_as_tcja():
    """Regression: Top Rate to 39.6% (Biden FY2025) must NOT route through TCJA scoring.

    With is_tcja=True, create_policy_from_preset() returned a TCJAExtensionPolicy
    scoring ~$4,582B instead of the correct ~-$252B income tax result.
    Now is_tcja=False; the preset handler returns None and the caller uses TaxPolicy.
    """
    from fiscal_model import FiscalPolicyScorer, TaxPolicy

    preset = PRESET_POLICIES["Top Rate to 39.6% (Biden FY2025)"]

    # is_tcja must be False so the preset handler doesn't route through TCJA scoring
    assert not preset.get("is_tcja"), (
        "Top Rate to 39.6% (Biden FY2025) has is_tcja=True, which causes TCJA extension scoring. "
        "Use ui_category='TCJA / Individual' for dropdown placement instead."
    )

    # create_policy_from_preset must return None (not a TCJAExtensionPolicy)
    policy_from_preset = create_policy_from_preset(preset)
    assert policy_from_preset is None, (
        f"create_policy_from_preset returned {type(policy_from_preset).__name__} for "
        "Top Rate to 39.6% (Biden FY2025) — it should return None so the caller builds a TaxPolicy."
    )

    # Score via TaxPolicy and verify result is near -$252B (not the $4,582B TCJA score)
    from fiscal_model.policies import PolicyType
    scorer = FiscalPolicyScorer(use_real_data=True)
    policy = TaxPolicy(
        name="Top Rate to 39.6% (Biden FY2025)",
        description=preset["description"],
        policy_type=PolicyType.INCOME_TAX,
        rate_change=preset["rate_change"] / 100,
        affected_income_threshold=preset["threshold"],
    )
    result = scorer.score_policy(policy, dynamic=False)
    import numpy as np
    effect = result.final_deficit_effect
    score_b = float(np.sum(effect)) if hasattr(effect, "__len__") else float(effect)

    assert score_b < 0, f"Biden 2025 should raise revenue (negative deficit effect), got {score_b:.0f}B"
    assert score_b > -5000, (
        f"Biden 2025 10-yr score {score_b:.0f}B is implausibly large — TCJA scoring may be leaking through"
    )


def test_preset_factory_covers_flagged_presets():
    flag_keys = [
        "is_tcja",
        "is_corporate",
        "is_credit",
        "is_estate",
        "is_payroll",
        "is_amt",
        "is_ptc",
        "is_expenditure",
        "is_international",
        "is_enforcement",
        "is_pharma",
        "is_trade",
        "is_climate",
        "is_income_surtax",
        "is_income_tax_limit",
        "is_keep_your_pay",
        "is_bonus_depreciation",
        "is_buyback_tax",
    ]

    for name, preset in PRESET_POLICIES.items():
        if name == "Custom Policy":
            continue

        policy = create_policy_from_preset(preset)
        is_flagged = any(bool(preset.get(key, False)) for key in flag_keys)

        if is_flagged:
            assert policy is not None, f"Expected policy for preset: {name}"
        else:
            assert policy is None, f"Expected None for simple preset: {name}"


def test_irs_soi_loader_smoke():
    irs = IRSSOIData()
    years = irs.get_data_years_available()
    assert len(years) >= 1

    year = max(years)
    revenue = irs.get_total_revenue(year)
    assert revenue > 0

    filers = irs.get_filers_by_bracket(year=year, threshold=400_000)
    assert filers["num_filers"] > 0
    assert filers["avg_taxable_income"] >= 0


def test_capital_gains_baseline_smoke():
    baseline = CapitalGainsBaseline()
    result = baseline.get_baseline_above_threshold_with_rate_method(
        year=2024,
        threshold=400_000,
        rate_method="statutory_by_agi",
    )

    assert result["net_capital_gain_billions"] > 0
    assert 0 < result["average_effective_tax_rate"] < 1


def test_fred_data_is_available_returns_bool():
    fred = FREDData()
    assert isinstance(fred.is_available(), bool)


def test_bundled_fred_seed_has_required_gdp_series():
    seed_path = Path(__file__).resolve().parents[1] / "fiscal_model" / "data_files" / "fred_seed.json"
    payload = json.loads(seed_path.read_text(encoding="utf-8"))

    assert "GDP" in payload["series"]
    assert payload["series"]["GDP"]["values"]
    assert payload["series"]["GDP"]["updated_at"]


def test_cbo_baseline_fallback_when_data_load_fails(monkeypatch):
    def _raise_load_error(self):
        raise RuntimeError("forced load failure")

    monkeypatch.setattr(CBOBaseline, "_load_from_data_sources", _raise_load_error)

    baseline = CBOBaseline(use_real_data=True)
    projection = baseline.generate()

    assert len(projection.years) == 10
    assert projection.nominal_gdp[0] > 0


def _scored(static: list[float], behavioral: list[float], start_year: int) -> SimpleNamespace:
    """A result with these paths, on the first years of a real projection."""
    baseline = CBOBaseline(start_year=start_year, use_real_data=False).generate()
    years = len(static)
    return SimpleNamespace(
        static_deficit_effect=np.array(static),
        static_spending_effect=np.zeros(years),
        behavioral_offset=np.array(behavioral),
        baseline=SimpleNamespace(
            **{
                name: np.asarray(getattr(baseline, name))[:years]
                for name in ("years", "nominal_gdp", "real_gdp", "debt_held_by_public", "deficit")
            },
            baseline_vintage_key=baseline.baseline_vintage_key,
        ),
    )


def test_build_macro_scenario_tax_policy_mapping():
    # The scenario carries the conventional deficit path: receipts are the
    # negated (static_deficit + behavioral) series, so the behavioral offset
    # nets against the static gain instead of double-counting it.
    policy = TaxPolicy(
        name="Test Tax Policy",
        description="",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.01,
        start_year=2025,
    )
    result = _scored([-100.0, -200.0], [10.0, -20.0], start_year=2025)

    class DummyScenario:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    scenario = build_macro_scenario(
        policy=policy,
        result=result,
        is_spending_policy=False,
        macro_scenario_cls=DummyScenario,
    )

    assert scenario.name == "Test Tax Policy"
    assert scenario.start_year == 2025
    assert scenario.receipts_change.tolist() == [90.0, 220.0]
    assert scenario.outlays_change.tolist() == [0.0, 0.0]


def test_build_macro_scenario_spending_policy_mapping():
    # Spending impulses live in static_deficit_effect (static_revenue_effect
    # is all zeros for spending policies), deficit convention: positive =
    # outlay increase.
    policy = SpendingPolicy(
        name="Test Spending Policy",
        description="",
        policy_type=PolicyType.DISCRETIONARY_NONDEFENSE,
        start_year=2027,
    )
    result = _scored([50.0, 60.0], [0.0, 5.0], start_year=2027)

    class DummyScenario:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    scenario = build_macro_scenario(
        policy=policy,
        result=result,
        is_spending_policy=True,
        macro_scenario_cls=DummyScenario,
    )

    assert scenario.name == "Test Spending Policy"
    assert scenario.start_year == 2027
    assert scenario.receipts_change.tolist() == [0.0, 0.0]
    assert scenario.outlays_change.tolist() == [50.0, 65.0]


def test_build_scorable_policy_map_categories():
    test_presets = {
        "Custom Policy": {},
        "TCJA Example": {"is_tcja": True},
        "AMT Example": {"is_amt": True},
        "Ignored Example": {"is_unknown": True},
    }
    mapped = build_scorable_policy_map(test_presets)

    assert "Custom Policy" not in mapped
    assert mapped["TCJA Example"]["category"] == "TCJA"
    assert mapped["AMT Example"]["category"] == "AMT"
    assert "Ignored Example" not in mapped


def test_preset_policy_packages_available():
    assert isinstance(PRESET_POLICY_PACKAGES, dict)
    assert "Biden FY2025 Tax Plan" in PRESET_POLICY_PACKAGES


def test_policy_package_tab_renderer_importable():
    assert callable(render_policy_package_tab)


def test_dynamic_scoring_tab_renderer_importable():
    assert callable(render_dynamic_scoring_tab)


def test_distribution_tab_renderer_importable():
    assert callable(render_distribution_tab)


def test_detailed_results_tab_renderer_importable():
    assert callable(render_detailed_results_tab)


def test_policy_comparison_tab_renderer_importable():
    assert callable(render_policy_comparison_tab)


def test_methodology_tab_renderer_importable():
    assert callable(render_methodology_tab)


def test_long_run_growth_tab_renderer_importable():
    assert callable(render_long_run_growth_tab)


def test_results_summary_tab_renderer_importable():
    assert callable(render_results_summary_tab)


def test_spending_policy_input_helpers_importable():
    # ``render_policy_workbench`` was deleted in Phase 6a; ``render_score_surface``
    # is the live score-a-policy surface both /explore and /tailor render.
    assert callable(render_score_surface)
    assert callable(build_app_dependencies)
    assert callable(render_settings_tab)
    assert callable(render_sidebar_inputs)
    assert callable(ensure_results_state)
    assert callable(execute_calculation_if_requested)
    assert callable(run_with_spinner_feedback)
    assert callable(build_main_tabs)
    assert callable(render_result_tabs)
    assert callable(render_footer)
    assert callable(render_tax_policy_inputs)
    assert callable(render_spending_policy_inputs)
    assert callable(calculate_spending_policy_result)


def test_calculate_spending_policy_result_mapping():
    class DummyPolicy:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    class DummyScorer:
        def __init__(self, baseline, start_year, use_real_data):
            self.baseline = baseline
            self.start_year = start_year
            self.use_real_data = use_real_data

        def score_policy(self, policy, dynamic):
            return SimpleNamespace(policy_name=policy.name, dynamic=dynamic)

    result = calculate_spending_policy_result(
        spending_inputs={
            "program_name": "Test Program",
            "annual_spending": 25.0,
            "spending_category": "Infrastructure",
            "duration": 5,
            "growth_rate": 0.02,
            "multiplier": 1.3,
            "is_one_time": False,
        },
        spending_policy_cls=DummyPolicy,
        policy_type_discretionary_nondefense="disc_nondefense",
        fiscal_policy_scorer_cls=DummyScorer,
        use_real_data=True,
        dynamic_scoring=False,
    )

    assert result["is_spending"] is True
    assert result["policy"].name == "Test Program"
    assert result["policy"].policy_type == "disc_nondefense"
    assert result["result"].policy_name == "Test Program"
    # Policy and scorer must open on the same year, and that year is the app's.
    # A spending policy one year behind its window is credited with nine of its
    # ten years of outlays under a "10-year" heading.
    assert result["policy"].start_year == APP_DEFAULT_START_YEAR
    assert result["scorer"].start_year == APP_DEFAULT_START_YEAR


def test_run_microsim_calculation_with_synthetic_data(tmp_path):
    import pandas as pd

    class DummyPopulation:
        def __init__(self, size):
            self.size = size

        def generate(self):
            return pd.DataFrame(
                {
                    "final_tax": [100.0, 200.0],
                    "weight": [1.0, 2.0],
                    "children": [0, 1],
                }
            )

    class DummyCalc:
        def calculate(self, population):
            return population.copy()

        def run_reform(self, population, reform_func):
            params = SimpleNamespace(ctc_amount=0)
            reform_func(params)
            assert params.ctc_amount == 4000
            reformed = population.copy()
            reformed.loc[:, "final_tax"] = reformed["final_tax"] - 10.0
            return reformed

    result = run_microsim_calculation(
        preset_choice="CTC Expansion Test",
        base_dir=tmp_path,
        micro_tax_calculator_cls=DummyCalc,
        synthetic_population_cls=DummyPopulation,
        pd_module=pd,
    )

    assert result["is_microsim"] is True
    assert "Synthetic" in result["source_msg"]
    assert "avg_tax_change" in result["distribution_kids"].columns


def test_calculate_tax_policy_result_simple_mapping():
    class DummyPolicyType:
        INCOME_TAX = "income_tax"
        CAPITAL_GAINS_TAX = "capital_gains_tax"
        CORPORATE_TAX = "corporate_tax"
        PAYROLL_TAX = "payroll_tax"

    class DummyPolicy:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)
            self.affected_taxpayers_millions = 0.0
            self.avg_taxable_income_in_bracket = 0.0

    class DummyScorer:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def score_policy(self, policy, dynamic):
            return SimpleNamespace(policy_name=policy.name, dynamic=dynamic)

    result = calculate_tax_policy_result(
        preset_policies={"Custom Policy": {"description": "custom", "rate_change": 1.0, "threshold": 0}},
        preset_choice="Custom Policy",
        create_policy_from_preset_fn=lambda _: None,
        dynamic_scoring=False,
        use_real_data=True,
        fiscal_policy_scorer_cls=DummyScorer,
        tax_policy_cls=DummyPolicy,
        capital_gains_policy_cls=DummyPolicy,
        policy_type_cls=DummyPolicyType,
        policy_type="Income Tax Rate",
        policy_name="Test Income Tax",
        rate_change_pct=1.0,
        rate_change=0.01,
        threshold=400_000,
        data_year=2022,
        duration=10,
        phase_in=0,
        eti=0.25,
        ordinary_income_base=True,
        manual_taxpayers=1.5,
        manual_avg_income=500_000,
        cg_base_year=2024,
        baseline_cg_rate=0.2,
        baseline_realizations=0.0,
        realization_elasticity=0.5,
        persistent_elasticity=0.72,
        transitory_elasticity=1.20,
        use_time_varying=True,
        eliminate_step_up=False,
        step_up_exemption=0.0,
    )

    assert result["is_spending"] is False
    assert result["policy"].name == "Test Income Tax"
    assert result["policy"].affected_taxpayers_millions == 1.5
    assert result["policy"].avg_taxable_income_in_bracket == 500_000
