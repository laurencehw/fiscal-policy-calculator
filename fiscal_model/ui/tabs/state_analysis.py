"""
State Analysis tab renderer.

Shows combined federal + state tax impact for a selected policy,
including SALT interaction effects and a cross-state comparison table.
"""

from __future__ import annotations

from typing import Any

from fiscal_model.dynamic_view import conventional_path
from fiscal_model.ui.charts import apply_base_layout
from fiscal_model.ui.formatting import format_money


def render_state_analysis_tab(
    st_module: Any,
    state: str,
    result_data: dict | None,
    run_id: str | None = None,
) -> None:
    """
    Render the State Analysis tab.

    Args:
        st_module: Streamlit module
        state: 2-letter state code selected by the user (e.g. "CA")
        result_data: Session results dict from the main calculation (may be None)
        run_id: Current run identifier for caching
    """
    from fiscal_model.models.state import (
        STATE_NAMES,
    )

    state_name = STATE_NAMES.get(state, state)

    st_module.subheader(f"State Analysis: {state_name} ({state})")
    st_module.caption(
        f"*{_confidence_label(state)}*  —  "
        "Local taxes (property, sales, municipal income) are not modeled. "
        "State estimates are approximate."
    )

    # ------------------------------------------------------------------
    # Load state profile
    # ------------------------------------------------------------------
    try:
        db = _load_db(st_module)
        profile = db.get_state(state)
    except Exception as exc:
        st_module.error(f"Could not load state tax data: {exc}")
        return

    # ------------------------------------------------------------------
    # State tax summary cards
    # ------------------------------------------------------------------
    col1, col2, col3 = st_module.columns(3)
    with col1:
        if profile.has_income_tax:
            if profile.flat_rate is not None:
                rate_str = f"{profile.flat_rate * 100:.2f}% flat"
            else:
                rate_str = f"Up to {profile.top_rate * 100:.1f}%"
        else:
            rate_str = "No income tax"
        st_module.metric("State Income Tax", rate_str)
    with col2:
        st_module.metric(
            "Median Household Income",
            f"${profile.median_household_income:,.0f}",
            help="Census Bureau, 2025 American Community Survey",
        )
    with col3:
        st_module.metric(
            "Avg State and Local Taxes (itemizers)",
            f"${profile.salt_paid_per_deduction:,.0f}",
            help=(
                "What returns with a SALT deduction had paid in 2022, before the "
                "limit of \\$10,000 (IRS)"
            ),
        )

    st_module.markdown("---")

    # ------------------------------------------------------------------
    # Effective rate curves (always shown, independent of a policy run)
    # ------------------------------------------------------------------
    _render_rate_curves(st_module, state, profile)

    st_module.markdown("---")

    # ------------------------------------------------------------------
    # Policy-specific analysis (requires a calculation to have been run)
    # ------------------------------------------------------------------
    if result_data is None or not result_data:
        st_module.info(
            "Run a federal calculation first to see how it affects "
            f"{state_name} taxpayers specifically."
        )
    else:
        _render_policy_impact(st_module, state, state_name, result_data, profile)
        st_module.markdown("---")

    # ------------------------------------------------------------------
    # SALT interaction analysis
    # ------------------------------------------------------------------
    _render_salt_section(st_module, state, state_name, profile)

    st_module.markdown("---")

    # ------------------------------------------------------------------
    # Cross-state comparison table (top 10)
    # ------------------------------------------------------------------
    _render_state_comparison_table(st_module, db)


# ------------------------------------------------------------------
# Sub-renderers
# ------------------------------------------------------------------

def _render_rate_curves(
    st_module: Any,
    state: str,
    profile: Any,
) -> None:
    """Render combined federal + state effective rate curves."""
    import pandas as pd

    st_module.markdown("#### Combined Federal + State Effective Tax Rates")
    st_module.caption(
        "Effective rate = taxes paid / AGI at each income level. "
        "Federal uses 2025 law, with the larger standard deduction of July 2025."
    )

    try:
        calc = _load_calculator(st_module, state)
        curve = calc.effective_rate_curve()
    except Exception as exc:
        st_module.warning(f"Could not compute rate curves: {exc}")
        return

    # Format for display
    display_df = pd.DataFrame({
        "Income (AGI)": [f"${r['agi']:,.0f}" for _, r in curve.iterrows()],
        "Federal Rate": [f"{r['federal_rate'] * 100:.1f}%" for _, r in curve.iterrows()],
        f"{profile.state} State Rate": [
            f"{r['state_rate'] * 100:.1f}%" for _, r in curve.iterrows()
        ],
        "Combined Rate": [f"{r['combined_rate'] * 100:.1f}%" for _, r in curve.iterrows()],
    })

    st_module.dataframe(display_df, width="stretch", hide_index=True)

    # Try to render a chart
    try:
        import plotly.graph_objects as go

        fig = go.Figure()
        incomes = curve["agi"].tolist()

        fig.add_trace(go.Scatter(
            x=incomes,
            y=(curve["federal_rate"] * 100).tolist(),
            mode="lines",
            name="Federal",
            line=dict(color="#1f77b4", width=2),
        ))
        fig.add_trace(go.Scatter(
            x=incomes,
            y=(curve["state_rate"] * 100).tolist(),
            mode="lines",
            name=f"{profile.state} State",
            line=dict(color="#ff7f0e", width=2),
        ))
        fig.add_trace(go.Scatter(
            x=incomes,
            y=(curve["combined_rate"] * 100).tolist(),
            mode="lines",
            name="Combined",
            line=dict(color="#2ca02c", width=2, dash="dash"),
        ))

        apply_base_layout(
            fig,
            xaxis_title="AGI ($)",
            yaxis_title="Effective Rate (%)",
            xaxis_type="log",
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            margin=dict(l=0, r=0, t=30, b=0),
            height=340,
        )
        st_module.plotly_chart(fig, width="stretch")
    except ImportError:
        pass  # Plotly not available; table already shown


def _render_policy_impact(
    st_module: Any,
    state: str,
    state_name: str,
    result_data: dict,
    profile: Any,
) -> None:
    """Show how the scored policy affects this state's taxpayers."""
    policy = result_data.get("policy")
    # The annual effect arrays live on the scored result object, not as
    # top-level keys of the session dict (reading them there always yielded
    # 0 and rendered "$0.0B/yr" for every state and policy).
    result = result_data.get("result")
    annual_effects = None
    # The conventional path first: it is the headline in every mode.
    if (
        getattr(result, "static_deficit_effect", None) is not None
        and getattr(result, "behavioral_offset", None) is not None
    ):
        annual_effects = conventional_path(result)
    else:
        for attr in ("final_deficit_effect", "static_deficit_effect", "static_revenue_effect"):
            annual_effects = getattr(result, attr, None)
            if annual_effects is not None:
                break

    try:
        values = [float(v) for v in annual_effects] if annual_effects is not None else []
    except TypeError:
        values = [float(annual_effects)] if annual_effects else []
    annual_avg_effect = sum(values) / len(values) if values else 0.0

    # Rough state share of national income tax revenue
    state_share = _state_revenue_share(state)

    state_federal_impact = annual_avg_effect * state_share
    policy_name = getattr(policy, "name", "Selected policy")

    st_module.markdown(f"#### {policy_name} — Impact on {state_name}")

    col1, col2, col3 = st_module.columns(3)
    with col1:
        st_module.metric(
            f"Federal Impact on {state} Taxpayers",
            format_money(
                state_federal_impact, signed=state_federal_impact > 0, thousands=False
            )
            + " / yr",
            help=f"\\~{state_share * 100:.0f}% of national impact (state's share of federal income tax)",
        )
    with col2:
        st_module.metric(
            "State Tax Interaction",
            "—",
            help=(
                "Direct state revenue effects require state-level dynamic scoring "
                "(planned for v2). Federal changes can affect state conforming income."
            ),
        )
    with col3:
        st_module.metric(
            "Top State Rate",
            f"{profile.top_rate * 100:.1f}%",
            help="Existing state marginal rate; combined burden context",
        )

    if profile.has_local_tax_caveat if hasattr(profile, "has_local_tax_caveat") else False:
        st_module.caption(
            f"Note: Local income taxes in {state_name} are not modeled "
            "(e.g., NYC local tax, PA municipal wage taxes)."
        )


def _render_salt_section(
    st_module: Any,
    state: str,
    state_name: str,
    profile: Any,
) -> None:
    """SALT interaction analysis subsection."""
    import pandas as pd

    from fiscal_model.models.state import STATE_NAMES, compute_salt_lift
    from fiscal_model.tax_expenditures_core import SALT_RAISED_CAP_LAST_YEAR

    # The first year in which the limit is $10,000 again.
    back_to_ten = SALT_RAISED_CAP_LAST_YEAR + 1

    st_module.markdown("#### SALT Deduction Interaction")

    col1, col2 = st_module.columns(2)
    with col1:
        st_module.markdown(
            "**With a \\$10,000 SALT cap** (the law from 2018 to 2024, and again "
            "from 2030)\n\n"
            f"- {profile.salt_deduction_share * 100:.1f}% of {state_name} returns deducted "
            "state and local taxes in 2022\n"
            f"- They had paid \\${profile.salt_paid_per_deduction:,.0f} on average"
        )

    # Compute effect of eliminating cap
    try:
        result_lift = compute_salt_lift(state, back_to_ten)
        with col2:
            st_module.markdown("**With no SALT cap** (the law before 2018)")
            st_module.markdown(
                f"- Filers above the cap: \\~{result_lift.affected_filers:.1f}M\n"
                f"- Avg deduction increase: \\${result_lift.avg_deduction_change:,.0f}\n"
                f"- Federal revenue cost: {format_money(result_lift.federal_revenue_change_billions, signed=False, escape=True, thousands=False)} / yr\n"
                f"- Effective state rate change: {result_lift.effective_rate_change * 100:+.2f}pp"
            )
    except Exception:
        pass

    st_module.caption(
        "From 2025 to 2029 the cap is about \\$40,000, and it shrinks to \\$10,000 at "
        "high incomes. This comparison does not cover those years."
    )

    # Cross-state SALT comparison
    with st_module.expander("SALT impact across all 10 states", expanded=False):
        try:
            lifts = {name: compute_salt_lift(code, back_to_ten) for code, name in STATE_NAMES.items()}
            salt_df = pd.DataFrame(
                {
                    "State Name": name,
                    "Filers above the cap (M)": round(lift.affected_filers, 2),
                    "Avg Deduction Change ($)": round(lift.avg_deduction_change),
                    "Federal Revenue Change ($B)": round(lift.federal_revenue_change_billions, 1),
                }
                for name, lift in lifts.items()
            )
            st_module.dataframe(
                salt_df.sort_values("Federal Revenue Change ($B)"),
                width="stretch",
                hide_index=True,
            )
            st_module.caption(
                "The yearly effect on federal revenue of removing a \\$10,000 cap. "
                "A minus means less revenue."
            )
        except Exception as exc:
            st_module.warning(f"Could not compute cross-state SALT comparison: {exc}")


def _render_state_comparison_table(st_module: Any, db: Any) -> None:
    """Side-by-side comparison of key tax parameters across all 10 states."""
    import pandas as pd

    from fiscal_model.models.state.database import STATE_NAMES, SUPPORTED_STATES

    st_module.markdown("#### Top 10 States: Tax Parameter Comparison")

    records = []
    for state in SUPPORTED_STATES:
        try:
            p = db.get_state(state)
            records.append({
                "State": STATE_NAMES.get(state, state),
                "Income Tax": "None" if not p.has_income_tax else (
                    f"{p.flat_rate * 100:.2f}% flat" if p.flat_rate else f"Up to {p.top_rate * 100:.1f}%"
                ),
                "Top Rate": f"{p.top_rate * 100:.1f}%",
                "Std Ded (Single)": f"${p.std_ded_single:,.0f}" if p.std_ded_single else "—",
                "SALT Deduction, 2022 (% of returns)": f"{p.salt_deduction_share * 100:.1f}%",
                "Median HH Income": f"${p.median_household_income:,.0f}",
            })
        except Exception:
            continue

    if records:
        st_module.dataframe(
            pd.DataFrame(records),
            width="stretch",
            hide_index=True,
        )
        st_module.caption(
            "Tax year 2025: Tax Foundation's tables, the Ohio Revised Code and California's "
            "Franchise Tax Board. Median incomes: Census Bureau, 2025. Returns with a SALT "
            "deduction: IRS, tax year 2022."
        )
    else:
        st_module.warning("Could not load state comparison data.")


# ------------------------------------------------------------------
# Helpers / caching
# ------------------------------------------------------------------


def _load_db(st_module: Any, year: int = 2025) -> Any:
    """Load StateTaxDatabase with st.cache_data if available."""
    try:
        return st_module.cache_data(_load_db_impl)(year)
    except Exception:
        from fiscal_model.models.state import StateTaxDatabase
        return StateTaxDatabase(year)


def _load_db_impl(year: int = 2025):
    from fiscal_model.models.state import StateTaxDatabase
    return StateTaxDatabase(year)


def _load_calculator(st_module: Any, state: str, year: int = 2025) -> Any:
    """Load FederalStateCalculator."""
    from fiscal_model.models.state import FederalStateCalculator
    return FederalStateCalculator(state, year)


def _confidence_label(state: str) -> str:
    return "Model estimate — state approximation"


def _state_revenue_share(state: str) -> float:
    """Approximate state's share of federal income tax revenue (IRS SOI)."""
    shares = {
        "CA": 0.155,
        "TX": 0.087,
        "FL": 0.067,
        "NY": 0.095,
        "PA": 0.042,
        "IL": 0.045,
        "OH": 0.033,
        "GA": 0.030,
        "NC": 0.028,
        "MI": 0.027,
    }
    return shares.get(state, 0.03)
