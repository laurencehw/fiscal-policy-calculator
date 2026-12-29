"""
The view with economic feedback: the one decomposition that every surface reports.

One rule holds everywhere:

* **The headline is always the conventional score**, static plus behavioral, plus where it
  adds to the deficit. It never moves when the view with economic feedback is switched on.
* **The view adds four labelled amounts and a total, and never a different headline.** All of
  them come from one run of the macro adapter that the model setting names::

      total = score - revenue feedback + interest on existing debt + interest on added debt

* **Interest is in the total.** A larger economy returns some revenue, and higher interest
  rates and more debt cost something. A total that leaves one side out says too much or too
  little.

The default adapter works through responses that CBO has published
(:mod:`fiscal_model.economic_feedback`). How much of the money is spent and how much people
work come from :mod:`fiscal_model.household_response`. Until December 2026 the default was
"FRB/US-Lite", three of whose numbers had no source and which left out what higher rates cost
on existing debt (``planning/lanes/REVIEW_economic_feedback.md``).

This module has no user interface, so the older app, the API (``POST /score`` and
``/score/preset``) and Ask compute the view with the same code. ``EconomicModel``, which
``score_policy(dynamic=True)`` runs, is a different and older path that no page uses.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)

#: Value of the "Macro model" setting that selects the simple Keynesian path.
SIMPLE_MULTIPLIER_SETTING = "Simple Multiplier"
#: The setting's default option. Surfaces with no setting (the API, Ask) run it.
DEFAULT_MACRO_MODEL_SETTING = "CBO's published responses (recommended)"
#: Display names for the two adapters (used in captions, exports and metadata).
PUBLISHED_RESPONSES_MODEL_LABEL = "CBO's published responses"
SIMPLE_MULTIPLIER_MODEL_LABEL = "Simple Keynesian Multiplier"


@dataclass(frozen=True)
class DynamicView:
    """The view with economic feedback of one scored policy, over the ten years.

    Every field is in the deficit convention (**positive increases the
    deficit**) except ``feedback``, which is revenue: extra revenue shrinks the
    deficit, so it is subtracted::

        dynamic_total = (
            conventional - feedback + interest_on_existing_debt + debt_service
        )
    """

    model_name: str
    conventional: float
    feedback: float
    #: What a change in interest rates costs on the debt that is there anyway.
    interest_on_existing_debt: float
    #: Interest on the debt that the proposal and the economy's answer add.
    debt_service: float
    dynamic_total: float

    def as_dict(self) -> dict[str, Any]:
        return {
            "model_name": self.model_name,
            "conventional": self.conventional,
            "feedback": self.feedback,
            "interest_on_existing_debt": self.interest_on_existing_debt,
            "debt_service": self.debt_service,
            "dynamic_total": self.dynamic_total,
        }


def conventional_path(result: Any) -> np.ndarray:
    """Return the year-by-year conventional deficit effect, static + behavioral.

    For a run scored with ``dynamic=False`` this equals
    ``result.final_deficit_effect``. With ``dynamic=True`` it does not: the
    engine subtracts ``EconomicModel`` feedback there.
    """
    return np.asarray(result.static_deficit_effect, dtype=float) + np.asarray(
        result.behavioral_offset, dtype=float
    )


def conventional_total(result: Any) -> float:
    """Return the conventional (static + behavioral) 10-year deficit effect.

    This is the headline number on every surface, in every mode. It is
    deliberately *not* ``result.final_deficit_effect``: with dynamic scoring on,
    the engine subtracts its internal feedback there, which pushed calibrated
    presets off their benchmark purely because a toggle was flipped.
    """
    return float(conventional_path(result).sum())


def policy_is_spending(policy: Any) -> bool:
    """Whether the macro scenario carries this policy as outlays, not receipts.

    This is the app's rule. The spending form builds a
    :class:`~fiscal_model.policies_core.SpendingPolicy` and flags the run as
    spending. Every other path (Tailor, every preset, every tax module) is a
    receipts impulse. No preset builds a ``SpendingPolicy`` today, so this and
    the preset path's hard-coded ``is_spending: False`` agree on every preset.
    ``tests/test_dynamic_view_routing.py`` fails if that ever stops being true.
    """
    from fiscal_model.policies_core import SpendingPolicy

    return isinstance(policy, SpendingPolicy)


def build_macro_scenario(
    policy: Any,
    result: Any,
    is_spending_policy: bool,
    macro_scenario_cls: Any = None,
) -> Any:
    """Build a MacroScenario from a scored policy result.

    Spending policy impacts map to outlays, while tax policies map to receipts. A
    tax policy that also spends money, such as more staff for the IRS, has both.
    """
    from fiscal_model.policies_core import TaxPolicy

    if macro_scenario_cls is None:
        from fiscal_model.models.macro_adapter import MacroScenario

        macro_scenario_cls = MacroScenario

    # behavioral_offset is deficit convention (positive = adds to deficit),
    # so the conventional deficit path is static_deficit + behavioral — the
    # same sum the scorer uses for deficit_after_behavioral. Deriving receipts
    # from static_revenue + behavioral mixed conventions (double-counting the
    # offset), and spending policies produced an all-zero scenario because
    # their impulse lives in static_spending_effect, not static_revenue_effect.
    net_deficit = result.static_deficit_effect + result.behavioral_offset
    horizon = len(net_deficit)

    receipts_change: np.ndarray
    outlays_change: np.ndarray
    if is_spending_policy:
        receipts_change = np.zeros(horizon)
        outlays_change = np.array(net_deficit)
    elif isinstance(policy, TaxPolicy) and np.any(result.static_spending_effect):
        outlays_change = np.array(result.static_spending_effect)
        receipts_change = outlays_change - net_deficit
    else:
        receipts_change = np.array(-net_deficit)
        outlays_change = np.zeros(horizon)

    from fiscal_model.economic_feedback import Proposal, economy_of, in_steps, tariff_estimate
    from fiscal_model.household_response import respond
    from fiscal_model.supply_channel import supply_path
    from fiscal_model.trade import TariffPolicy

    economy = economy_of(result.baseline)
    net = np.asarray(net_deficit, dtype=float)
    supply = supply_path(policy, result.baseline)
    response = respond(
        policy,
        net,
        np.asarray(outlays_change, dtype=float),
        [int(year) for year in result.baseline.years],
        result.baseline.baseline_vintage_key,
    )
    proposal = Proposal(
        deficit=net,
        demand=response.demand,
        hours=in_steps(response.hours),
        output=(
            np.zeros(horizon)
            if supply is None
            else 100.0 * np.asarray(supply[:horizon], dtype=float)
        ),
        own_estimate=(
            tariff_estimate(net, economy.gdp) if isinstance(policy, TariffPolicy) else None
        ),
    )
    extra: dict[str, Any] = {}
    if supply is not None:
        extra["supply_gdp_fraction"] = supply[:horizon]
        extra["baseline_nominal_gdp"] = economy.gdp[:horizon]
    return macro_scenario_cls(
        name=policy.name,
        description=f"Dynamic scoring for {policy.name}",
        start_year=int(result.baseline.years[0]),
        horizon_years=horizon,
        receipts_change=receipts_change,
        outlays_change=outlays_change,
        proposal=proposal,
        economy=economy,
        response=response,
        **extra,
    )


def resolve_macro_adapter(
    macro_model_name: str | None = None,
    published_responses_adapter_cls: Any = None,
    simple_multiplier_adapter_cls: Any = None,
) -> tuple[Any, str]:
    """Instantiate the macro adapter named by the model setting.

    Shared by the calculation pipeline, the Economic Effects tab, the API and
    Ask, so every surface runs the *same* model. That is the precondition for
    them printing the same feedback number. Any value other than
    :data:`SIMPLE_MULTIPLIER_SETTING`, ``None`` included, selects CBO's published
    responses. A link saved with the name of the engine before them does the same.
    The adapter classes are injectable for the app's dependency container and
    tests, and default to the shipped adapters.
    """
    if macro_model_name == SIMPLE_MULTIPLIER_SETTING:
        if simple_multiplier_adapter_cls is None:
            from fiscal_model.models.macro_adapter import SimpleMultiplierAdapter

            simple_multiplier_adapter_cls = SimpleMultiplierAdapter
        return simple_multiplier_adapter_cls(), SIMPLE_MULTIPLIER_MODEL_LABEL
    if published_responses_adapter_cls is None:
        from fiscal_model.models.macro_adapter import PublishedResponsesAdapter

        published_responses_adapter_cls = PublishedResponsesAdapter
    return published_responses_adapter_cls(), PUBLISHED_RESPONSES_MODEL_LABEL


def macro_setting_for_label(model_name: str | None) -> str:
    """The model setting that produces the adapter a display label names.

    ``DynamicView.model_name`` (and ``ScoredResult.macro_model``) carry the
    display label; re-running the same adapter needs the setting value.
    """
    if model_name == SIMPLE_MULTIPLIER_MODEL_LABEL:
        return SIMPLE_MULTIPLIER_SETTING
    return DEFAULT_MACRO_MODEL_SETTING


def path_with_feedback(conventional: Any, macro_result: Any) -> np.ndarray:
    """The yearly score with economic feedback, from the yearly score without it."""
    existing = macro_result.interest_on_existing_debt_billions
    return (
        np.asarray(conventional, dtype=float)
        - np.asarray(macro_result.revenue_feedback_billions, dtype=float)
        + (0.0 if existing is None else np.asarray(existing, dtype=float))
        + np.asarray(macro_result.interest_cost_billions, dtype=float)
    )


def compute_dynamic_view(result: Any, macro_result: Any, model_name: str) -> DynamicView:
    """Build the one decomposition every surface renders."""
    conventional = conventional_total(result)
    feedback = float(macro_result.cumulative_revenue_feedback)
    on_existing_debt = float(macro_result.cumulative_interest_on_existing_debt)
    debt_service = float(np.sum(macro_result.interest_cost_billions))
    return DynamicView(
        model_name=model_name,
        conventional=conventional,
        feedback=feedback,
        interest_on_existing_debt=on_existing_debt,
        debt_service=debt_service,
        dynamic_total=conventional - feedback + on_existing_debt + debt_service,
    )


def view_assumptions(macro_result: Any) -> dict[str, Any] | None:
    """What a run took for spending and for work, or ``None`` for an engine that takes neither.

    ``whose_money`` and ``work_from`` name where the two come from
    (:class:`fiscal_model.household_response.Response`). ``hours_pct`` is the change in hours
    worked in the last of the ten years, in percent, or ``None`` for a tariff.
    """
    response = getattr(macro_result, "response", None)
    hours = getattr(macro_result, "hours_pct", None)
    if response is None or hours is None:
        return None
    return {
        "whose_money": response.money,
        "share_spent": response.share_spent,
        "work_from": response.work,
        "hours_pct": float(hours[-1]) if np.isfinite(hours[-1]) else None,
    }


def run_dynamic_view(
    policy: Any,
    result: Any,
    *,
    is_spending: bool | None = None,
    macro_model_name: str | None = None,
    macro_scenario_cls: Any = None,
    published_responses_adapter_cls: Any = None,
    simple_multiplier_adapter_cls: Any = None,
    build_macro_scenario_fn: Any = None,
) -> tuple[DynamicView | None, Any]:
    """Run the macro adapter once and return ``(DynamicView, MacroResult)``.

    ``result`` needs only its conventional path, so a run scored with
    ``dynamic=False`` gives the same view as one scored with ``dynamic=True``.
    ``is_spending`` defaults to :func:`policy_is_spending`, and
    ``macro_model_name`` to CBO's published responses.

    Returns ``(None, None)`` if the adapter fails. A broken macro model must
    degrade the dynamic view, never the conventional score.
    """
    if is_spending is None:
        is_spending = policy_is_spending(policy)
    build = build_macro_scenario_fn or build_macro_scenario
    try:
        scenario = build(
            policy=policy,
            result=result,
            is_spending_policy=is_spending,
            macro_scenario_cls=macro_scenario_cls,
        )
        adapter, model_name = resolve_macro_adapter(
            macro_model_name, published_responses_adapter_cls, simple_multiplier_adapter_cls
        )
        macro_result = adapter.run(scenario)
        return compute_dynamic_view(result, macro_result, model_name), macro_result
    except Exception:
        logger.exception("Dynamic view computation failed for %r", getattr(policy, "name", "?"))
        return None, None


__all__ = [
    "DEFAULT_MACRO_MODEL_SETTING",
    "PUBLISHED_RESPONSES_MODEL_LABEL",
    "SIMPLE_MULTIPLIER_MODEL_LABEL",
    "SIMPLE_MULTIPLIER_SETTING",
    "DynamicView",
    "build_macro_scenario",
    "compute_dynamic_view",
    "conventional_path",
    "conventional_total",
    "macro_setting_for_label",
    "path_with_feedback",
    "policy_is_spending",
    "resolve_macro_adapter",
    "run_dynamic_view",
    "view_assumptions",
]
