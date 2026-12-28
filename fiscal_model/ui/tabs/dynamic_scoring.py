"""
Dynamic scoring tab renderer.

The computation this tab renders lives in :mod:`fiscal_model.dynamic_view`,
which the REST API and the Ask assistant also call, so all three print the
same dynamic numbers. Phase 4 of the redesign resolved the three-way
disagreement documented in ``planning/redesign/NOTES.md`` §4.4 with one rule:

* **The headline is always the conventional score** — ``static_deficit +
  behavioral``, positive = increases the deficit. It never moves when the
  dynamic-scoring toggle is flipped, so a calibrated preset keeps matching its
  official benchmark either way.
* **Dynamic scoring adds a clearly-labeled "Dynamic view"**, never a different
  headline: revenue feedback, interest on existing and on added debt, and the total.
* **One feedback number, one model.** Every surface that prints revenue
  feedback (Results Key Metrics, the Economic Effects tab, Copy Summary, CSV,
  and since 2026-09-29 the API and Ask) reads :func:`compute_dynamic_view`,
  which is driven by the macro adapter the model setting names (CBO's published
  responses or Simple Multiplier). The engine's *internal* ``EconomicModel`` feedback
  (``ScoringResult.dynamic_effects.revenue_feedback``) is not displayed or
  returned anywhere; it stays on the result object for the validation suites
  and for library callers of ``score_policy(dynamic=True)``.
* **Interest is included in both places or neither** — here, in both. A "dynamic
  total" that leaves it out overstates what growth pays for. The old headline had
  no interest term, which is exactly how the same policy ended up with two
  different dynamic totals.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Any

import numpy as np
import plotly.graph_objects as go

# The computation lives in :mod:`fiscal_model.dynamic_view` so the API and the
# Ask assistant run the same code as this tab. Re-exported here because the
# app's modules and tests have always imported it from this one.
from fiscal_model.dynamic_view import (
    PUBLISHED_RESPONSES_MODEL_LABEL,
    SIMPLE_MULTIPLIER_MODEL_LABEL,
    SIMPLE_MULTIPLIER_SETTING,
    DynamicView,
    compute_dynamic_view,
    conventional_total,
    resolve_macro_adapter,
)
from fiscal_model.ui.a11y import (
    ChartDescription,
    format_currency_rows,
    render_accessible_chart,
)
from fiscal_model.ui.charts import apply_base_layout, horizontal_legend
from fiscal_model.ui.formatting import format_money

#: The notes under each model's results. ``tests/test_older_methods_page.py``
#: compares every figure in them with the numbers the adapter reads.
PUBLISHED_RESPONSES_NOTES = """
**CBO's published responses**

Five steps, each with numbers that the Congressional Budget Office has printed or
that are worked out from its data. The main site's
[Methods page](https://fiscal.lwilsesamson.com/methods) sets the result beside three
of CBO's own estimates.

| Step | Number | Value |
|------|--------|-------|
| Demand | Share of the money that is spent, by household income | 85%, 40% and 29% in the lowest, middle and top third |
| Demand | Output from a dollar of demand, over two years | 0.50 |
| Work | Hours for 1% more of the last dollar kept | 0.31% in the lowest tenth of earners, 0.22% in the highest |
| Interest rates | Debt equal to 1% of GDP | 1.5 basis points on short-term rates |
| Capital | Investment when the 10-year rate is one point higher | -4.6% |
| Budget | Revenue from extra output | 17 cents per dollar |
| Budget | Interest on added debt | 3.8% a year |

**What it leaves out:**
- Inflation, and saving that responds to lower taxes on it.
- Work under a policy whose effect on each household is not worked out.
"""

SIMPLE_MULTIPLIER_NOTES = """
**Simple Multiplier**

Round multipliers of this calculator's own. Interest rates change nothing in output and
cost nothing on existing debt. The last two numbers are CBO's:

| Parameter | Value |
|-----------|-------|
| Spending multiplier, first year | 1.0 |
| Tax multiplier, first year | -0.5 |
| Part of a multiplier left a year later | 0.7 |
| Part of the effect on output kept each year | 0.65 |
| Revenue from extra output | 17 cents per dollar |
| Interest on added debt | 3.8% a year |
"""

__all__ = [
    "PUBLISHED_RESPONSES_MODEL_LABEL",
    "SIMPLE_MULTIPLIER_MODEL_LABEL",
    "SIMPLE_MULTIPLIER_SETTING",
    "DynamicView",
    "compute_dynamic_view",
    "conventional_total",
    "render_dynamic_scoring_tab",
    "resolve_macro_adapter",
]


def render_dynamic_scoring_tab(
    st_module: Any,
    dynamic_scoring: bool,
    result_data: Any,
    macro_model_name: str | None,
    macro_scenario_cls: Any,
    published_responses_adapter_cls: Any,
    simple_multiplier_adapter_cls: Any,
    build_macro_scenario_fn: Any,
    run_id: str | None = None,
) -> None:
    """
    Render dynamic scoring analysis tab content.
    """
    st_module.header("🌍 Dynamic Scoring")

    if not dynamic_scoring:
        st_module.markdown(
            """
            <div class="info-box">
            💡 <strong>Dynamic scoring is disabled.</strong> Enable it in the ⚙ settings menu to see macroeconomic effects
            (GDP impact, employment changes, interest rates, and revenue feedback).
            </div>
            """,
            unsafe_allow_html=True,
        )

        st_module.info(
            """
            **What is Dynamic Scoring?**

            Dynamic scoring estimates how fiscal policies affect the broader economy, beyond direct budget effects:

            - **GDP Effects**: Tax cuts can stimulate growth; tax increases can slow it
            - **Employment**: Policies affect job creation and labor force participation
            - **Interest Rates**: Deficits can raise rates through crowding out
            - **Revenue Feedback**: GDP growth generates additional tax revenue

            **Enable dynamic scoring** in the settings menu to see these effects for your policy.
            """
        )
        return

    st_module.markdown(
        """
        <div class="info-box">
        💡 <strong>Macroeconomic Feedback:</strong> These estimates show how your policy affects
        GDP, employment, and generates revenue feedback through economic growth.
        </div>
        """,
        unsafe_allow_html=True,
    )

    if result_data is None:
        st_module.info("👆 Calculate a policy first to see dynamic scoring results")
        return

    policy = result_data["policy"]
    result = result_data["result"]

    try:
        is_spending_policy = result_data.get("is_spending", False)
        scenario = build_macro_scenario_fn(
            policy=policy,
            result=result,
            is_spending_policy=is_spending_policy,
            macro_scenario_cls=macro_scenario_cls,
        )

        adapter, model_name = resolve_macro_adapter(
            macro_model_name, published_responses_adapter_cls, simple_multiplier_adapter_cls
        )

        cache_key = f"macro:{run_id}:{macro_model_name}" if run_id else None
        macro_result = st_module.session_state.get(cache_key) if cache_key else None
        if macro_result is None:
            with st_module.spinner("Running macroeconomic model..."):
                macro_result = adapter.run(scenario)
            if cache_key:
                st_module.session_state[cache_key] = macro_result
        st_module.caption(f"Model: **{model_name}**")
        st_module.subheader("10-Year Macroeconomic Effects")

        col1, col2, col3, col4 = st_module.columns(4)

        with col1:
            gdp_effect = macro_result.cumulative_gdp_effect
            st_module.metric(
                "Cumulative GDP Effect",
                f"{gdp_effect:.2f}%-years",
                delta="Growth boost" if gdp_effect > 0 else "Growth drag",
                delta_color="normal" if gdp_effect > 0 else "inverse",
            )

        with col2:
            revenue_fb = macro_result.cumulative_revenue_feedback
            st_module.metric(
                "Revenue Feedback",
                format_money(revenue_fb, decimals=0, signed=False, thousands=False),
                delta="Additional revenue" if revenue_fb > 0 else "Revenue loss",
                delta_color="normal" if revenue_fb > 0 else "inverse",
            )

        with col3:
            avg_employment = float(np.mean(macro_result.employment_change_millions))
            jobs_known = bool(np.isfinite(avg_employment))
            if jobs_known:
                st_module.metric(
                    "Avg Employment Effect",
                    f"{avg_employment:+.2f}M jobs",
                    delta="Job creation" if avg_employment > 0 else "Job losses",
                )
            else:
                st_module.metric(
                    "Avg Employment Effect",
                    "Not given",
                    help="CBO's estimate for the tariffs of 2025 has no number of jobs.",
                )

        with col4:
            net_budget = macro_result.net_budget_effect
            st_module.metric(
                "Net Budget Effect",
                format_money(net_budget, decimals=0, signed=False, thousands=False),
                help="Revenue feedback minus interest on existing and on added debt",
            )

        st_module.markdown("---")
        st_module.subheader("Budget Impact with Dynamic Feedback")

        # Deficit convention throughout (positive = increases the deficit),
        # matching the Results tab headline — the previous revenue-convention
        # block made the same policy flip sign between tabs, and showed $0B
        # conventional for spending policies (their impulse is not in
        # static_revenue_effect).
        #
        # One function, one set of numbers: the Results tab's Key Metrics and
        # Copy Summary render this same DynamicView (NOTES §4.4).
        view = compute_dynamic_view(result, macro_result, model_name)
        conventional_score = view.conventional
        feedback_total = view.feedback
        existing_total = view.interest_on_existing_debt
        interest_total = view.debt_service
        dynamic_total = view.dynamic_total

        col1, col2, col3, col4, col5 = st_module.columns(5)

        with col1:
            st_module.metric(
                "Conventional Score",
                format_money(conventional_score, decimals=0, thousands=False),
                help=(
                    "Static + behavioral, before macro feedback "
                    "(positive = increases the deficit — this is the Results "
                    "tab headline, in every mode)."
                ),
            )

        with col2:
            st_module.metric(
                "Revenue Feedback",
                format_money(feedback_total, decimals=0, thousands=False),
                help=(
                    "Additional revenue from a larger economy. "
                    "Positive feedback reduces the deficit impact."
                ),
            )

        with col3:
            st_module.metric(
                "Interest on Existing Debt",
                format_money(existing_total, decimals=0, thousands=False),
                help=(
                    "What a change in interest rates costs on the debt that is "
                    "there anyway (positive = adds to the deficit)."
                ),
            )

        with col4:
            st_module.metric(
                "Interest on Added Debt",
                format_money(interest_total, decimals=0, thousands=False),
                help=(
                    "Interest cost of the added deficit (positive = adds to "
                    "the deficit)."
                ),
            )

        with col5:
            net_dynamic_delta = existing_total + interest_total - feedback_total
            st_module.metric(
                "Dynamic Score",
                format_money(dynamic_total, decimals=0, thousands=False),
                delta=(
                    f"{(net_dynamic_delta / abs(conventional_score) * 100):+.1f}% vs conventional"
                    if conventional_score != 0
                    else "N/A"
                ),
                # A positive delta means the dynamic score adds deficit
                # relative to conventional — color it as bad news.
                delta_color="inverse" if net_dynamic_delta != 0 else "off",
            )

        sign_conv = "+" if conventional_score >= 0 else "-"
        # Feedback is subtracted (it offsets the deficit) and interest is
        # added; sign each printed term so the arithmetic always matches the
        # Dynamic Score, including when a deficit-reducing policy earns
        # negative feedback or interest savings.
        sign_fb = "-" if feedback_total >= 0 else "+"
        sign_existing = "+" if existing_total >= 0 else "-"
        sign_int = "+" if interest_total >= 0 else "-"
        sign_dyn = "+" if dynamic_total >= 0 else "-"
        st_module.markdown(
            f"**Calculation:** {sign_conv}\\${abs(conventional_score):.0f}B (conventional) "
            f"{sign_fb} \\${abs(feedback_total):.0f}B (feedback) "
            f"{sign_existing} \\${abs(existing_total):.0f}B (interest on existing debt) "
            f"{sign_int} \\${abs(interest_total):.0f}B (interest on added debt) "
            f"= **{sign_dyn}\\${abs(dynamic_total):.0f}B (dynamic)** "
            f"— positive = increases the deficit"
        )
        st_module.caption(
            f"ℹ️ The Results headline stays at the conventional "
            f"{sign_conv}\\${abs(conventional_score):.0f}B in every mode — dynamic "
            f"scoring adds this view, it does not move the headline. The "
            f"feedback and interest figures above are the same numbers the "
            f"Results tab's Key Metrics, Copy Summary and CSV export print, "
            f"computed here from {model_name}."
        )
        if macro_result.gdp_from_demand_pct is None:
            st_module.caption(
                "⚠️ Demand only: GDP effects come from round multipliers that fade "
                "over the years. Nothing in this model changes work or investment, "
                "so treat its dynamic score as an illustration."
            )
        elif not jobs_known:
            st_module.caption(
                "For a tariff this view follows CBO's own estimate for the tariffs of 2025, "
                "in proportion to the money raised. Its number for the feedback already "
                "holds interest on existing debt."
            )
        else:
            st_module.caption(
                "The effect on GDP adds up demand that fades within five years, work, "
                "and capital that follows interest rates. A policy changes work here "
                "only where the calculator can work out each household's tax."
            )
        from fiscal_model.supply_channel import supply_feedback_caption

        supply_caption = supply_feedback_caption(macro_result, policy)
        if supply_caption:
            st_module.caption(f"ℹ️ {supply_caption}".replace("$", "\\$"))

        st_module.markdown("---")
        st_module.subheader("Year-by-Year Macroeconomic Effects")

        fig_gdp = go.Figure()
        fig_gdp.add_trace(
            go.Bar(
                x=macro_result.years,
                y=macro_result.gdp_level_pct,
                name="GDP Effect (%)",
                marker_color="#1f77b4",
            )
        )
        fig_gdp.add_trace(
            go.Scatter(
                x=macro_result.years,
                y=np.cumsum(macro_result.gdp_level_pct),
                name="Cumulative GDP (%-years)",
                mode="lines+markers",
                yaxis="y2",
                line=dict(color="#ff7f0e", width=2),
            )
        )
        apply_base_layout(
            fig_gdp,
            title="GDP Effects by Year",
            xaxis_title="Year",
            yaxis_title="GDP Level Effect (%)",
            yaxis2=dict(
                title="Cumulative (%-years)",
                overlaying="y",
                side="right",
            ),
            height=400,
            legend=horizontal_legend(align="center"),
            hovermode="x unified",
        )
        gdp_rows = [
            (str(int(year)), f"{level:+.2f}%")
            for year, level in zip(macro_result.years, macro_result.gdp_level_pct)
        ]
        render_accessible_chart(
            st_module,
            fig_gdp,
            ChartDescription(
                title="GDP Effects by Year",
                summary=(
                    "Combined bar and line chart: annual GDP level effect "
                    "in percent (bars) and cumulative GDP effect in "
                    "percent-years (line)."
                ),
                data_rows=gdp_rows,
            ),
        )

        col1, col2 = st_module.columns(2)
        with col1:
            fig_emp = go.Figure()
            fig_emp.add_trace(
                go.Scatter(
                    x=macro_result.years,
                    y=macro_result.employment_change_millions,
                    mode="lines+markers",
                    name="Employment Change",
                    fill="tozeroy",
                    line=dict(color="#2ca02c", width=2),
                )
            )
            apply_base_layout(
                fig_emp,
                title="Employment Effect (Millions of Jobs)",
                xaxis_title="Year",
                yaxis_title="Jobs (Millions)",
                height=350,
                hovermode="x",
            )
            emp_rows = [
                (str(int(year)), f"{jobs:+,.2f}M")
                for year, jobs in zip(
                    macro_result.years, macro_result.employment_change_millions
                )
            ]
            if jobs_known:
                render_accessible_chart(
                    st_module,
                    fig_emp,
                    ChartDescription(
                        title="Employment Effect",
                        summary=(
                            "Area chart showing the employment effect in millions "
                            "of jobs across the budget window."
                        ),
                        data_rows=emp_rows,
                    ),
                )
            else:
                st_module.caption("The estimate behind this view gives no number of jobs.")

        with col2:
            fig_rev = go.Figure()
            fig_rev.add_trace(
                go.Bar(
                    x=macro_result.years,
                    y=macro_result.revenue_feedback_billions,
                    name="Revenue Feedback",
                    marker_color="#9467bd",
                )
            )
            apply_base_layout(
                fig_rev,
                title="Revenue Feedback by Year ($B)",
                xaxis_title="Year",
                yaxis_title="Revenue Feedback ($B)",
                height=350,
                hovermode="x",
            )
            rev_rows = format_currency_rows(
                (str(int(year)), float(val))
                for year, val in zip(
                    macro_result.years, macro_result.revenue_feedback_billions
                )
            )
            render_accessible_chart(
                st_module,
                fig_rev,
                ChartDescription(
                    title="Revenue Feedback by Year",
                    summary=(
                        "Bar chart showing annual revenue feedback from "
                        "macroeconomic effects, in billions of dollars."
                    ),
                    data_rows=rev_rows,
                ),
            )

        st_module.markdown("---")
        st_module.subheader("Interest Rate Effects")

        col1, col2 = st_module.columns(2)
        with col1:
            avg_short = np.mean(macro_result.short_rate_ppts)
            st_module.metric(
                "Avg Short-Term Rate Change",
                f"{avg_short:+.2f} ppts",
                help="Federal funds rate effect (basis points)",
            )
        with col2:
            avg_long = np.mean(macro_result.long_rate_ppts)
            st_module.metric(
                "Avg Long-Term Rate Change",
                f"{avg_long:+.2f} ppts",
                help="10-year Treasury rate effect",
            )

        st_module.markdown("---")
        st_module.subheader("Detailed Year-by-Year Results")

        macro_df = macro_result.to_dataframe()
        try:
            st_module.dataframe(macro_df, width="stretch", hide_index=True)
        except TypeError:  # pragma: no cover - older Streamlit / test fakes
            st_module.dataframe(macro_df, hide_index=True)
        dynamic_meta = (
            f"# Policy: {policy.name}\n"
            f"# Export Date: {date.today().isoformat()}\n"
            f"# Model Version: 1.0.0\n"
            f"# Dynamic Model: {model_name}\n"
            f"#\n"
        )
        st_module.download_button(
            label="📊 Download Dynamic Scoring as CSV",
            data=dynamic_meta + macro_df.to_csv(index=False),
            file_name="dynamic_scoring_{}.csv".format(
                re.sub(r"[^\w\-]", "_", policy.name).strip("_").lower()
            ),
            mime="text/csv",
        )

        st_module.markdown("---")
        with st_module.expander("📖 Methodology Notes"):
            if isinstance(adapter, simple_multiplier_adapter_cls):
                st_module.markdown(SIMPLE_MULTIPLIER_NOTES)
            else:
                st_module.markdown(PUBLISHED_RESPONSES_NOTES)

    except Exception as e:
        st_module.error(f"Error running dynamic scoring: {e}")
        import traceback

        st_module.code(traceback.format_exc())
