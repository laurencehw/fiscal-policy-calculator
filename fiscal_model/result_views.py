"""The result views behind a score, as plain data: who pays, and economic effects.

The Streamlit app draws these in its Distribution and Economic Effects tabs.
The new site reads the same numbers from the nightly static export, so the
two surfaces call the same engines: ``DistributionalEngine.analyze_policy``
and :func:`fiscal_model.dynamic_view.run_dynamic_view`.

Nothing here imports Streamlit or Plotly; the engine bundle can import it.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fiscal_model.distribution import DistributionalEngine, IncomeGroupType
from fiscal_model.distribution_core import DistributionalAnalysis, DistributionalResult
from fiscal_model.distribution_laws import scored_by_family
from fiscal_model.distribution_reporting import (
    distribution_not_representable,
    generate_winners_losers_summary,
)
from fiscal_model.distribution_table import (
    ScoreYear,
    TableScale,
    counts_measured,
    own_total,
    score_year,
    table_notes,
    table_scale,
)
from fiscal_model.dynamic_view import run_dynamic_view
from fiscal_model.microsim.population import DEFAULT_CALIBRATION_YEAR
from fiscal_model.published_distributions import published_split_for, whole_tax_break_for

GROUPINGS: dict[str, IncomeGroupType] = {
    "quintile": IncomeGroupType.QUINTILE,
    "decile": IncomeGroupType.DECILE,
    "jct_dollar": IncomeGroupType.JCT_DOLLAR,
}


#: Groupings reported as equal-count quantiles rather than fixed dollar classes.
EQUAL_COUNT_KEYS = frozenset({"quintile", "decile"})


def _num(value: Any) -> float:
    return float(value or 0.0)


def _scaled(value: float | None, factor: float) -> float | None:
    """``value`` times ``factor``; a figure the table does not have stays ``None``."""
    return None if value is None else _num(value) * factor


def _rate_after(result: DistributionalResult, factor: float) -> float | None:
    """The tax rate with the change added at ``factor`` times its own size."""
    if result.baseline_etr is None or result.new_etr is None:
        return None
    before = _num(result.baseline_etr)
    return before + (_num(result.new_etr) - before) * factor


def _has_income(result: DistributionalResult) -> bool:
    """Whether the group's combined income is something a rate can divide by.

    Business losses take the lowest group of the IRS tables below zero.
    """
    return _num(result.income_group.total_agi) >= 0


def _grouping_view(
    policy: Any,
    analysis: DistributionalAnalysis,
    target: ScoreYear | None,
    scale: TableScale | None,
    income_year: int,
) -> dict[str, Any]:
    """One table: ``analysis`` on the score's dollars where ``scale`` puts it there."""
    by = scale or TableScale()
    counted = counts_measured(policy, analysis)
    summary = generate_winners_losers_summary(analysis) if counted else {}
    own = own_total(policy, analysis)
    view: dict[str, Any] = {
        "engine": analysis.engine,
        "unit": analysis.unit,
        "year": target.year if target else int(analysis.year),
        "year_basis": target.basis if target else None,
        "income_year": income_year,
        "scaled_to_score": scale is not None,
        "own_total_billions": own,
        "counts_measured": counted,
        "total_tax_change_billions": _num(analysis.total_tax_change) * by.dollars,
        "pct_with_increase": _num(summary["pct_with_increase"]) if counted else None,
        "pct_with_decrease": _num(summary["pct_with_decrease"]) if counted else None,
        "groups": [
            {
                "name": r.income_group.name,
                "floor": _num(r.income_group.floor),
                "ceiling": None if r.income_group.ceiling is None else _num(r.income_group.ceiling),
                "returns_millions": _num(r.income_group.num_returns) / 1e6 * by.returns,
                "avg_tax_change": _num(r.tax_change_avg) * by.dollars / by.returns,
                "pct_of_income": (
                    _scaled(r.tax_change_pct_income, by.dollars / by.incomes)
                    if _has_income(r)
                    else None
                ),
                "share_of_total": _num(r.share_of_total_change),
                "pct_with_increase": _num(r.pct_with_increase) if counted else None,
                "pct_with_decrease": _num(r.pct_with_decrease) if counted else None,
                "baseline_etr": _scaled(r.baseline_etr, 1.0) if _has_income(r) else None,
                "new_etr": _rate_after(r, by.dollars / by.incomes) if _has_income(r) else None,
            }
            for r in analysis.results
        ],
    }
    if analysis.published is not None:
        view["reading"] = analysis.published.readings[analysis.group_type]
    return view


def distribution_view(
    policy: Any, result: Any, engine: DistributionalEngine | None = None
) -> dict[str, Any]:
    """Who pays, by income group, in one year of ``result``, the policy's score.

    The dollars are the score's own, before any behavioral response. The split
    is a published table where there is one, the score's own families where it
    adds up families, and the engine's otherwise
    (:mod:`fiscal_model.distribution_table`). Income cutoffs stay in
    ``income_year`` dollars, and ``sources`` names a published table's document.

    ``available`` is False when the engine cannot represent the policy at the
    household level; an all-zero table would read as "flat" and be wrong, so
    no table is given then (the app's rule, ``distribution_not_representable``).
    It is also False for a proposal that reaches part of a tax break when only
    the whole break's split is published. The note quotes that one.
    """
    if not hasattr(policy, "rate_change"):
        return {"available": False, "reason": "not_a_tax_policy", "notes": [], "groupings": {}}
    whole_break = whole_tax_break_for(policy)
    if whole_break is not None:
        return {
            "available": False,
            "reason": "no_published_split",
            "notes": [whole_break.note],
            "sources": [asdict(whole_break.source)],
            "groupings": {},
        }
    engine = engine or DistributionalEngine(data_year=2022)
    target = score_year(result)
    # A published split and the score's own families depend on the year the page
    # shows. The engine's own tables are for the first year the proposal applies.
    split_year = None
    if target is not None and (
        scored_by_family(policy) or published_split_for(policy, target.year) is not None
    ):
        split_year = target.year
    notes: list[str] = []
    groupings: dict[str, Any] = {}
    sources: list[dict[str, str]] = []
    for key, group_type in GROUPINGS.items():
        # Quintiles and deciles hold equal counts of units, cut at the
        # population's own AGI quantiles (6 Dec 2026 review, finding 2.2: the
        # fixed-dollar "quintiles" put 35-39% of returns in the lowest group).
        equal_count = key in EQUAL_COUNT_KEYS
        analysis = engine.analyze_policy(
            policy,
            group_type=group_type,
            year=split_year,
            prefer_microsim=True,
            equal_count=equal_count,
        )
        split = analysis.published
        if not analysis.results:
            continue  # There is no table in these groups.
        if distribution_not_representable(policy, analysis):
            return {"available": False, "reason": "not_representable", "notes": [], "groupings": {}}
        if split is not None:
            income_year, table_year = split.income_year, split.year
            sources = [asdict(source) for source in split.sources]
        elif analysis.engine == "score":
            income_year = table_year = analysis.year
        else:
            income_year = table_year = (
                DEFAULT_CALIBRATION_YEAR if analysis.engine == "microsim" else engine.data_year
            )
        scale = table_scale(analysis, target, result, table_year)
        groupings[key] = {
            "equal_count": equal_count,
            **_grouping_view(policy, analysis, target, scale, income_year),
        }
        notes = table_notes(policy, analysis)
    view = {"available": True, "reason": None, "notes": notes, "groupings": groupings}
    if sources:
        view["sources"] = sources
    return view


def economic_view(policy: Any, result: Any) -> dict[str, Any]:
    """The macro paths behind the dynamic score (FRB/US-Lite, the app's default).

    ``result`` needs only its conventional path. Returns ``available: False``
    when the macro adapter fails, as the app does.
    """
    view, macro = run_dynamic_view(policy, result)
    if view is None or macro is None:
        return {"available": False}

    def series(values: Any) -> list[float]:
        return [float(v) for v in values]

    return {
        "available": True,
        "model": view.model_name,
        "conventional_billions": view.conventional,
        "revenue_feedback_billions": view.feedback,
        "debt_service_billions": view.debt_service,
        "dynamic_total_billions": view.dynamic_total,
        "gdp_percent_years": float(macro.cumulative_gdp_effect),
        "years": [int(y) for y in macro.years],
        "gdp_level_pct": series(macro.gdp_level_pct),
        "employment_millions": series(macro.employment_change_millions),
        "unemployment_rate_ppts": series(macro.unemployment_rate_ppts),
        "long_rate_ppts": series(macro.long_rate_ppts),
        "revenue_feedback_by_year": series(macro.revenue_feedback_billions),
        "debt_service_by_year": series(macro.interest_cost_billions),
    }


def models_view(policy: Any, models: Any) -> dict[str, Any]:
    """The same policy through every default pilot backend (the app's Scoring Models tab).

    ``models`` is ``build_default_comparison_models(...)``. Backends that cannot
    represent the policy are listed with their reason rather than dropped.
    """
    from fiscal_model.feasibility import assess_model_pilot_comparison
    from fiscal_model.models.comparison import compare_policy_models

    bundle = compare_policy_models(policy, models, continue_on_error=True)
    assessment = assess_model_pilot_comparison(bundle) if bundle.results else None
    results = []
    for r in bundle.results:
        meta = r.metadata or {}
        notes = meta.get("notes") or []
        results.append(
            {
                "model": r.model_name,
                "ten_year_billions": float(r.ten_year_cost),
                "annual_billions": [float(v) for v in r.annual_effects],
                "methodology": str(meta.get("methodology", "")),
                "confidence": meta.get("confidence_label"),
                "notes": [str(n) for n in notes] if isinstance(notes, list) else [str(notes)],
            }
        )
    return {
        "results": results,
        "skipped": [
            {"model": name, "kind": bundle.error_kinds.get(name, "error"), "reason": reason}
            for name, reason in bundle.errors.items()
        ],
        "blockers": list(assessment.blockers) if assessment else [],
        "warnings": list(assessment.warnings) if assessment else [],
    }


def states_view(year: int = 2025) -> dict[str, Any]:
    """The app's State tab for the ten modelled states: parameters, rate curves, SALT cap lift.

    The SALT columns price removing the cap against current law twice: in
    ``year`` (the raised cap, with its phasedown above $500,000) and in 2030,
    when the cap returns to $10,000. Both read the same incomes, so the
    difference between them is the statute alone.
    """
    from fiscal_model.models.state import (
        FederalStateCalculator,
        StateTaxDatabase,
        compute_salt_lift,
    )
    from fiscal_model.models.state.database import STATE_NAMES, SUPPORTED_STATES
    from fiscal_model.tax_expenditures_core import (
        SALT_CAP_FLOOR,
        SALT_RAISED_CAP_LAST_YEAR,
        salt_cap_schedule,
    )

    reversion_year = SALT_RAISED_CAP_LAST_YEAR + 1

    def lift_view(result: Any) -> dict[str, float]:
        return {
            "affected_filers_millions": float(result.affected_filers),
            "avg_deduction_change": float(result.avg_deduction_change),
            "federal_revenue_change_billions": float(result.federal_revenue_change_billions),
            "effective_rate_change_ppts": float(result.effective_rate_change) * 100,
        }

    db = StateTaxDatabase(year)
    states = []
    for code in SUPPORTED_STATES:
        p = db.get_state(code)
        curve = FederalStateCalculator(code, year).effective_rate_curve()
        lift = compute_salt_lift(code, year, db=db)
        lift_reverted = compute_salt_lift(code, reversion_year, db=db)
        states.append(
            {
                "code": code,
                "name": STATE_NAMES.get(code, code),
                "has_income_tax": bool(p.has_income_tax),
                "flat_rate": None if p.flat_rate is None else float(p.flat_rate),
                "top_rate": float(p.top_rate),
                "std_ded_single": float(p.std_ded_single or 0.0),
                "effective_salt_rate": float(p.effective_salt_rate),
                "pct_itemizers": float(p.pct_itemizers),
                "avg_salt_deduction_itemizers": float(p.avg_salt_deduction_itemizers),
                "median_household_income": float(p.median_household_income),
                "notes": str(p.notes or ""),
                "rate_curve": [
                    {
                        "agi": float(row["agi"]),
                        "federal_rate": float(row["federal_rate"]),
                        "state_rate": float(row["state_rate"]),
                        "combined_rate": float(row["combined_rate"]),
                    }
                    for _, row in curve.iterrows()
                ],
                "salt_cap_lift": lift_view(lift),
                "salt_cap_lift_reverted": lift_view(lift_reverted),
            }
        )
    schedule = salt_cap_schedule(year)
    return {
        "year": year,
        "salt_cap_baseline": float(schedule.limitation_amount),
        "salt_cap_phasedown_threshold": (
            None if schedule.threshold_amount is None else float(schedule.threshold_amount)
        ),
        "salt_cap_reversion_year": reversion_year,
        "salt_cap_reverted": float(SALT_CAP_FLOOR),
        "states": states,
    }


def olg_view(capital_tax_rate: float, payroll_tax_rate: float, replacement_rate: float) -> dict[str, Any]:
    """The app's Generational tab: a long-run OLG reform against the model's own baseline.

    The three rates are the tab's sliders, as fractions. The OLG model is
    separate from the scorer; its results are labelled wide-uncertainty.
    """
    from fiscal_model.models.olg import OLGModel, OLGParameters

    params = OLGParameters()
    baseline_rates = {
        "tau_k": params.capital_tax_rate,
        "tau_ss": params.ss_payroll_rate,
        "ss_replacement_rate": params.ss_replacement_rate,
    }
    asked = {"tau_k": capital_tax_rate, "tau_ss": payroll_tax_rate, "ss_replacement_rate": replacement_rate}
    overrides = {k: v for k, v in asked.items() if abs(v - baseline_rates[k]) > 0.001}
    common = {
        "baseline_rates": {
            "capital_tax_rate": params.capital_tax_rate,
            "payroll_tax_rate": params.ss_payroll_rate,
            "replacement_rate": params.ss_replacement_rate,
        },
        "rates": {
            "capital_tax_rate": capital_tax_rate,
            "payroll_tax_rate": payroll_tax_rate,
            "replacement_rate": replacement_rate,
        },
    }
    if not overrides:
        return {**common, "changed": False}
    r = OLGModel(params).analyze_policy(
        reform_overrides=overrides,
        policy_name="OLG reform",
        compute_gen_accounts=True,
        compute_transition=True,
        start_year=2026,
    )
    import math

    def finite(values: Any) -> list[float | None]:
        # JSON has no NaN; an unsolved year is a gap in the chart, not a zero.
        return [float(v) if math.isfinite(float(v)) else None for v in values]

    t, base = r.transition, r.baseline
    gdp_path = r.gdp_transition_pct_change()
    # The transition should settle at the reform's steady state. When it does
    # not, the path is the solver's and not the model's answer, so say so.
    path_end = float(gdp_path[-1]) if len(gdp_path) else float("nan")
    settles = math.isfinite(path_end) and abs(path_end - float(r.long_run_gdp_pct_change)) <= 1.0
    ga = r.gen_accounts
    accounts = None
    if ga is not None:
        frame = ga.to_dataframe()
        newborn_pct = ga.to_pct_lifetime_earnings(ga.newborn_burden_change)
        weighted_pct = ga.to_pct_lifetime_earnings(ga.weighted_burden_change())
        shift_pct = (
            float(newborn_pct - weighted_pct)
            if newborn_pct is not None and weighted_pct is not None
            else None
        )
        has_pct = "change_pct_earnings" in frame.columns
        accounts = {
            "newborn_burden_change": float(ga.newborn_burden_change),
            "weighted_burden_change": float(ga.weighted_burden_change()),
            "generational_imbalance": float(ga.generational_imbalance),
            "newborn_burden_change_pct": newborn_pct,
            "weighted_burden_change_pct": weighted_pct,
            "shift_to_young_pct": shift_pct,
            "by_age": [
                {
                    "age": int(row["age"]),
                    "baseline": float(row["baseline_burden"]),
                    "reform": float(row["reform_burden"]),
                    "change": float(row["burden_change"]),
                    **(
                        {
                            "baseline_pct": float(row["baseline_pct_earnings"]),
                            "reform_pct": float(row["reform_pct_earnings"]),
                            "change_pct": float(row["change_pct_earnings"]),
                        }
                        if has_pct
                        else {}
                    ),
                }
                for _, row in frame.iterrows()
            ],
        }
    return {
        **common,
        "changed": True,
        "converged": r.reform.status.value == "converged",
        "solver_status": r.reform.status.value,
        "confidence_label": r.confidence_label,
        "long_run": {
            "gdp_pct": float(r.long_run_gdp_pct_change),
            "capital_pct": float(r.long_run_capital_pct_change),
            "wage_pct": float(r.long_run_wage_pct_change),
            "interest_rate_ppts": float(r.long_run_interest_rate_change),
            "capital_output_baseline": float(r.baseline.capital_output_ratio),
            "capital_output_reform": float(r.reform.capital_output_ratio),
        },
        "year_30_gdp_pct": float(r.year_30_gdp_effect()),
        "years": [int(y) for y in t.years],
        "gdp_path_pct": finite(gdp_path),
        "path_settles": settles,
        "path_end_gdp_pct": path_end if math.isfinite(path_end) else None,
        "capital_path_pct": finite((t.K_path - base.K) / max(base.K, 1e-10) * 100.0),
        "interest_path_ppts": finite((t.r_path - base.r) * 100.0),
        "expectations": t.expectations,
        "path_converged": bool(t.converged),
        "welfare_by_birth_year": (
            None
            if t.cohort_birth_years is None or t.cohort_welfare_pct is None
            else [
                {"born": int(year), "pct": float(pct)}
                for year, pct in zip(t.cohort_birth_years, t.cohort_welfare_pct, strict=True)
                if math.isfinite(float(pct))
            ]
        ),
        "accounts": accounts,
    }


__all__ = ["GROUPINGS", "distribution_view", "economic_view", "models_view", "olg_view", "states_view"]
