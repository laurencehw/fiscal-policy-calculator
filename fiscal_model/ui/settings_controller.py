"""
Settings tab rendering helpers.
"""

from __future__ import annotations

import datetime
from typing import Any

from fiscal_model.dynamic_view import DEFAULT_MACRO_MODEL_SETTING, SIMPLE_MULTIPLIER_SETTING

from .session_state import (
    KEY_SETTING_DARK_MODE,
    KEY_SETTING_DATA_YEAR,
    KEY_SETTING_MACRO_MODEL,
    KEY_SETTING_USE_MICROSIM,
    KEY_SETTING_USE_MICROSIM_DISTRIBUTION,
    KEY_SETTING_USE_REAL_DATA,
    seed_widget_default,
)

# Pre-existing widget key: share_links.py writes it and tests/test_share_links.py
# pins the literal, so it keeps the now-stale ``sidebar_`` prefix. New settings
# widgets use the ``setting_*`` namespace.
_DYNAMIC_SCORING_KEY = "sidebar_setting_dynamic_scoring"

#: Set by a page (before the chrome renders) to say "I render the dynamic
#: toggle inline beside my Score button, don't render it here". Two widgets
#: sharing one key in a single run is a Streamlit ``DuplicateWidgetID`` error;
#: the value still lives under the same key, so share links and the chrome
#: agree either way. Popped on read, so the claim lasts exactly one run.
INLINE_DYNAMIC_TOGGLE_CLAIM = "_inline_dynamic_toggle_claim"


def claim_inline_dynamic_toggle(st_module: Any) -> None:
    """Tell the next :func:`render_settings_tab` that the page owns the toggle."""
    st_module.session_state[INLINE_DYNAMIC_TOGGLE_CLAIM] = True


def _seed_widget_default(
    st_module: Any, key: str, default: Any, *, force: bool = False
) -> None:
    """Seed a widget key before instantiation (see :func:`seed_widget_default`).

    Thin alias kept because the module-private name is what the rest of this
    file reads; the cross-page mirroring lives in ``ui/session_state.py``.
    """
    seed_widget_default(st_module, key, default, force=force)


def _available_irs_data_years() -> list[int]:
    """
    Discover IRS SOI data years shipped under fiscal_model/data_files/irs_soi.

    Returns the years sorted newest-first so the selectbox defaults to the
    most recent vintage. Falls back to the historical default [2022, 2021]
    if the data directory is unreadable — this keeps the UI functional on
    a partial checkout without masking real problems loudly in the logs.
    """
    try:
        from fiscal_model.data.irs_soi import IRSSOIData

        years = IRSSOIData().get_data_years_available()
        if years:
            return sorted(years, reverse=True)
    except Exception:
        pass
    return [2022, 2021]


def render_settings_tab(
    st_module: Any, settings_tab: Any, frozen: Any = None
) -> dict[str, Any]:
    """
    Render settings panel and return selected configuration values.

    ``frozen`` is the :class:`~fiscal_model.ui.frozen_links.FrozenAssignment`
    a ``?frozen=1`` link put in force, or ``None``. When present the popover
    says so and renders the two controls the link pins — dynamic scoring and
    the macro model — disabled, and the returned mapping carries the link's
    values regardless of what is sitting in the widget keys. Disabling a
    widget is a UI affordance, not a guarantee; the override is the guarantee.
    """
    macro_model = None
    inline_claimed = bool(
        st_module.session_state.pop(INLINE_DYNAMIC_TOGGLE_CLAIM, False)
    )
    is_frozen = frozen is not None

    with settings_tab:
        if is_frozen:
            from .frozen_links import FROZEN_LABEL, frozen_summary

            st_module.caption(
                f"**{FROZEN_LABEL}** — {frozen_summary(frozen)}. "
                "The baseline, the scoring engine and dynamic scoring are set "
                "by the assignment link and cannot be changed here."
            )
        # Dark mode toggle (persisted in session state)
        if "dark_mode" not in st_module.session_state:
            st_module.session_state.dark_mode = False

        # The widget key is distinct from the ``dark_mode`` code key on purpose:
        # the block below writes ``dark_mode`` *after* the widget renders, which
        # Streamlit forbids for a key bound to an already-instantiated widget.
        _seed_widget_default(
            st_module, KEY_SETTING_DARK_MODE, bool(st_module.session_state.dark_mode)
        )
        dark_mode = st_module.checkbox(
            "🌙 Dark mode",
            key=KEY_SETTING_DARK_MODE,
            help="Toggle between light and dark theme. Persists during session.",
        )
        if dark_mode != st_module.session_state.dark_mode:
            st_module.session_state.dark_mode = dark_mode
            # Force rerun to apply CSS changes
            st_module.rerun()

        _seed_widget_default(st_module, _DYNAMIC_SCORING_KEY, False)
        if inline_claimed:
            # The page renders this control beside its Score button
            # (DECISIONS #2); read the shared key rather than duplicating it.
            dynamic_scoring = bool(st_module.session_state.get(_DYNAMIC_SCORING_KEY, False))
            if not is_frozen:
                st_module.caption(
                    "Dynamic scoring is toggled beside the Score button on this page."
                )
        else:
            dynamic_scoring = st_module.checkbox(
                "Enable dynamic scoring",
                key=_DYNAMIC_SCORING_KEY,
                disabled=is_frozen,
                help=(
                    "Add a labeled Dynamic view to the estimate. A tax cut that "
                    "boosts GDP generates some offsetting revenue; a spending "
                    "increase may crowd out private investment. Works through "
                    "the responses that CBO has published. "
                    "The headline stays the conventional score either way."
                ),
            )
        if dynamic_scoring:
            _seed_widget_default(
                st_module, KEY_SETTING_MACRO_MODEL, DEFAULT_MACRO_MODEL_SETTING
            )
            macro_model = st_module.selectbox(
                "Macro model",
                [DEFAULT_MACRO_MODEL_SETTING, SIMPLE_MULTIPLIER_SETTING],
                key=KEY_SETTING_MACRO_MODEL,
                disabled=is_frozen,
                help=(
                    "**CBO's published responses** — demand, work, interest rates and "
                    "capital, step by step, as on the main site. "
                    "**Simple Multiplier** — basic Keynesian approach."
                ),
            )

        with st_module.expander("Data & methodology"):
            _seed_widget_default(st_module, KEY_SETTING_USE_REAL_DATA, True)
            use_real_data = st_module.checkbox(
                "Use IRS income data",
                key=KEY_SETTING_USE_REAL_DATA,
                help=(
                    "When on, the app reads how many taxpayers a change reaches, "
                    "and their incomes, from CBO's projection of the income in each "
                    "tax bracket and from IRS Statistics of Income tables. When "
                    "off, it uses a rough rule based on CBO's projection of income "
                    "tax receipts."
                ),
            )

            # The option list is discovered from the shipped data files, so a
            # stored year can go stale (or start as the schema's ``None``).
            # Fall back to the newest available vintage, matching the old
            # unkeyed default of ``index=0``.
            available_years = _available_irs_data_years()
            _seed_widget_default(st_module, KEY_SETTING_DATA_YEAR, available_years[0])
            if st_module.session_state.get(KEY_SETTING_DATA_YEAR) not in available_years:
                _seed_widget_default(
                    st_module, KEY_SETTING_DATA_YEAR, available_years[0], force=True
                )
            data_year = st_module.selectbox(
                "IRS data year",
                available_years,
                key=KEY_SETTING_DATA_YEAR,
                help=(
                    "The year whose dollars an income threshold is in. For a surtax "
                    "on all income it is also the year of the IRS Statistics of "
                    "Income tables that the income comes from. Options are "
                    "discovered from fiscal_model/data_files/irs_soi/, so "
                    "dropping in a new table_1_1_<year>.csv makes it available "
                    "here without a code change."
                ),
            )

            current_year = datetime.date.today().year
            data_age = current_year - data_year
            if data_age >= 3:
                st_module.warning(
                    f"IRS data is {data_age} years old. Taxpayer distributions "
                    f"may have shifted. Consider updating to more recent data."
                )
            elif data_age >= 2:
                st_module.caption(
                    f"Note: Using {data_year} IRS data ({data_age} years old). "
                    f"This is normal — IRS SOI data has a \\~2 year publication lag."
                )

            _seed_widget_default(st_module, KEY_SETTING_USE_MICROSIM, False)
            use_microsim_general = st_module.checkbox(
                "Microsimulation mode for revenue scoring (experimental)",
                key=KEY_SETTING_USE_MICROSIM,
                help=(
                    "Score revenue on the families of the household file instead of "
                    "averages by bracket. It follows phase-outs that averages can't, and "
                    "it is slower. Leave it off for the calculation that is compared with "
                    "published scores."
                ),
            )

            _seed_widget_default(st_module, KEY_SETTING_USE_MICROSIM_DISTRIBUTION, True)
            use_microsim_distribution = st_module.checkbox(
                "Return-level microsim for distributional analysis",
                key=KEY_SETTING_USE_MICROSIM_DISTRIBUTION,
                help=(
                    "Default on. Uses return-level microsimulation for who-pays "
                    "tables (ordinary vs preferential rates, SALT, refundable "
                    "credits). Uncheck to force the synthetic bracket path."
                ),
            )

            st_module.markdown("---")
            st_module.caption(
                "**Methodology:** conventional scoring with behavioral "
                "responses (an elasticity of 0.25 for income tax rates). Data "
                "from IRS Statistics of Income and CBO's baseline projections. "
                "[Full methodology →](https://github.com/laurencehw/fiscal-policy-calculator/blob/main/docs/METHODOLOGY.md)"
            )

    if is_frozen:
        # The link is the source of truth, not the widget state a disabled
        # control happens to be holding.
        dynamic_scoring = bool(frozen.dynamic)
        if dynamic_scoring and frozen.engine_label:
            macro_model = frozen.engine_label

    return {
        "use_real_data": use_real_data,
        "dynamic_scoring": dynamic_scoring,
        "macro_model": macro_model,
        "use_microsim": use_microsim_general,
        "use_microsim_distribution": use_microsim_distribution,
        "data_year": data_year,
        "dark_mode": dark_mode,
    }
