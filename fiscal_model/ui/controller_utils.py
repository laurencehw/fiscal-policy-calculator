"""
Shared utilities for UI controller modules.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from typing import Any

from fiscal_model.edition import edition_label

# Engine validation messages name internal variables; translate the common
# ones into user language (with the fix) before showing them.
_FRIENDLY_ERROR_PATTERNS: tuple[tuple[str, str], ...] = (
    (
        "phase_in_years must be >= 1",
        "The phase-in period must be at least 1 year (1 = full effect from the "
        "first year). Set 'Phase-in period' to 1 or more and recalculate.",
    ),
    (
        "duration_years must be positive",
        "The policy duration must be at least 1 year. Set 'Duration' to 1 or "
        "more and recalculate.",
    ),
)


def friendly_error_message(error: Exception) -> str:
    """Return a plain-language version of known engine validation errors."""
    message = str(error)
    for pattern, friendly in _FRIENDLY_ERROR_PATTERNS:
        if pattern in message:
            return friendly
    return message


def run_with_spinner_feedback(
    st_module: Any,
    spinner_message: str,
    success_message: str,
    error_prefix: str,
    action_fn: Callable[[], None],
) -> bool:
    """
    Execute an action with spinner, success feedback, and traceback on failure.
    """
    with st_module.spinner(spinner_message):
        try:
            action_fn()
            st_module.success(success_message)
            return True
        except Exception as e:
            import traceback

            st_module.error(f"{error_prefix}: {friendly_error_message(e)}")
            with st_module.expander("Show technical details"):
                st_module.code(traceback.format_exc())
            return False


def compute_run_id(calc_context: dict[str, Any], settings: dict[str, Any]) -> str:
    """
    Produce a stable identifier for the current configuration (inputs + settings).
    """

    def _default(o: Any) -> str:
        return str(o)

    payload = {
        "mode": calc_context.get("mode"),
        "is_spending": calc_context.get("is_spending"),
        "tax_inputs": calc_context.get("tax_inputs", {}),
        "spending_inputs": calc_context.get("spending_inputs", {}),
        "settings": settings,
    }

    raw = json.dumps(payload, sort_keys=True, default=_default).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:12]


def render_input_guardrails(st_module: Any, tax_inputs: dict[str, Any]) -> None:
    """
    Show contextual warnings for extreme parameter values.

    Checks for:
    - ETI outside typical range
    - Very high income thresholds
    - Large rate changes

    Warnings appear in sidebar near inputs, not blocking calculation.
    """
    eti = tax_inputs.get("eti", 0.25)
    threshold = tax_inputs.get("threshold", 0)
    rate_change_pct = tax_inputs.get("rate_change_pct", 0.0)

    # Check ETI values
    if eti > 1.0:
        st_module.error(
            "⚠️ ETI above 1.0 implies revenue-losing Laffer effects. "
            "Consider using a value in the 0.1–0.5 range."
        )
    elif eti > 0.5:
        st_module.warning(
            f"⚠️ ETI of {eti:.2f} is above the best long-run estimates "
            "(0.12–0.40). The default is 0.25. Results may overstate behavioral "
            "responses."
        )

    # Check income threshold. Very high thresholds don't drive the effect to
    # zero (the few filers above them have very large incomes) — the real issue
    # is that SOI coverage of the top tail is thin, so the estimate is less
    # reliable. Flag that honestly *before* the user reads the number.
    if threshold > 5_000_000:
        st_module.warning(
            f"⚠️ Above \\${threshold:,.0f} only a sliver of filers remain, where "
            "SOI sampling is sparse. Treat the scored effect as a rough top-tail "
            "estimate rather than a precise figure."
        )

    # Check rate change magnitude
    if abs(rate_change_pct) > 20.0:
        st_module.warning(
            f"⚠️ A {rate_change_pct:+.1f}pp rate change is very large — well outside "
            "the range where the linear behavioral model is calibrated. The top "
            "marginal rate is currently 37%; results are directional only."
        )
    elif abs(rate_change_pct) > 10.0:
        st_module.info(
            f"ℹ️ A {rate_change_pct:+.1f}pp rate change is large. "
            "For context, the top marginal rate is currently 37%."
        )


#: What each kind of check says about the number. Keyed to the row behind the
#: number, never to membership of ``CBO_SCORE_MAP``: a tuned 0.0% and a check that
#: misses by its whole figure are both "in the score map" and mean opposite things
#: (``planning/HIGH_STAKES_ACCURACY.md`` §1.3(d)).
_WHAT_THE_CHECK_SAYS: dict[str, str] = {
    "fitted": "The amount was set from an existing figure, so how close it comes is not a test.",
    "reconstruction": "The amount is worked out from data and then compared, so the gap says how far off it is.",
    "out_of_sample": "The option was written down, with its source, before the calculator first scored it.",
    "no_row": "Nothing published was found to compare it with.",
}


def _option_checks() -> str:
    """``the 45 option checks``, or without the count if it cannot be read.

    Read from the generated ``headline_counts.json`` rather than typed, because
    the list grows, and a typed count goes silently wrong the day a row joins.
    Read from *that* artifact rather than from
    the scorecard, because this branch is the one a **custom** policy takes, and
    ``get_validation_badge`` returns ``None`` for it without working out a
    comparison. A count is no reason to work out all of them.

    Their *gaps* are deliberately not printed: they differ from one kind of
    policy to the next, and any single number for them would be the "validated
    within X%" claim CLAUDE.md forbids.
    """
    try:
        from fiscal_model.ui.validation_headline import pinned_out_of_sample_entries

        count = pinned_out_of_sample_entries()
    except Exception:
        count = None
    return f"the {count} option checks" if count else "the option checks"


def get_confidence_context(st_module: Any, policy: Any, result: Any) -> str:
    """
    Generate a markdown string with confidence notes about the result.

    Returns:
    - What kind of check stands behind the policy, and what it can tell
    - The ETI used and the range of the best long-run estimates
    - The baseline vintage
    - The badge's own one-line note on the comparison, with the figures

    The kinds of check are never collapsed into one "validated within X%" claim
    (CLAUDE.md, "What may be said about accuracy"). The lookup shares the preset
    badge's cache, so it works out no comparison a second time.
    """
    try:
        from fiscal_model.ui.preset_validation import (
            TIER_LABELS,
            TIER_NO_ROW,
            get_validation_badge,
        )

        policy_name = getattr(policy, "name", "Unknown Policy")
        badge = get_validation_badge(policy_name)
        tier = badge["tier"] if badge else TIER_NO_ROW
        label = badge["tier_label"] if badge else TIER_LABELS[TIER_NO_ROW]

        eti = getattr(policy, "taxable_income_elasticity", 0.25)

        context = f"""
**{label}.** {_WHAT_THE_CHECK_SAYS[tier]}

- **Elasticity (ETI):** {eti:.2f} (best long-run estimates: 0.12–0.40)
- **Baseline:** CBO {edition_label(short=True)} economic assumptions
"""

        if badge:
            # This return value is rendered as markdown, so the caption's
            # currency has to be escaped here or Streamlit reads `$…$` as math.
            from fiscal_model.ui.helpers import escape_markdown_dollars

            caption = escape_markdown_dollars(badge["caption"])
            context += f"\n- **Comparison:** {caption}"
        else:
            context += (
                "\n- **Comparison:** No published score of this policy is on file, so "
                "read the figure for its direction. The closest evidence is how far off "
                f"{_option_checks()} are, which the Methodology page gives by kind of "
                "policy."
            )

        return context
    except Exception:
        # Fallback if anything fails
        return (
            "The comparison with published scores could not be read.\n\n"
            "The Methodology page has the assumptions behind a score."
        )
