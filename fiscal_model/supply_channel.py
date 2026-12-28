"""The capital channel in the dynamic view.

Two kinds of policy have it: a change in the corporate rate, which falls on all capital of
corporations, and a change in how fast equipment is deducted, which falls on the property that
qualifies (:func:`own_stock_path`, at the end).

Lane SUPPLY (``planning/lanes/SUPPLY_corporate_capital_channel.md``). For a
``CorporateTaxPolicy`` with a statutory rate change, the change in output that
comes from the change in the C-corporation capital stock, as a share of GDP by
year. FRB/US-Lite adds it to its demand path.

Every input is a file or constant the repository already ships:

- ``EMTR_c``: CBO's effective marginal tax rate on C-corporation capital,
  ``tp_emtr_capital_business_c_corp`` (publication 53724, through
  ``cbo_tax_parameters``). A statutory change scales it proportionally,
  ``dEMTR = EMTR_c x dtau / tau0``. That is an approximation: CBO publishes the
  level, not the derivative.
- ``s``: the C-corporation share of the capital stock, read back from CBO's own
  capital-weighted aggregates, ``s = s_cb x s_bo`` with
  ``s_cb = (E_business - E_pass) / (E_c - E_pass)`` and
  ``s_bo = (E_overall - E_housing) / (E_business - E_housing)``.
- ``alpha``, ``delta``, ``K/Y``: ``constants.CAPITAL_SHARE`` and the OLG
  calibration's BEA targets. User cost ``c = alpha / (K/Y)``, required return
  ``rho = c - delta``.
- ``g``: the scored vintage's own mean real GDP growth over the window.

Then ``dln c = (rho / c) x dEMTR / (1 - EMTR_c)``, the long-run output effect is
``x* = -alpha / (1 - alpha) x s x dln c``, and capital closes the gap at the
Solow rate ``lambda = (1 - alpha)(g + delta)``.

Nothing here reads a scorecard target.

Bonus depreciation (``planning/lanes/REVIEW_congress_bonus_depreciation.md``, section 14) changes
the cost of some capital only. Its policy says how much of that capital there is, how fast it wears
out and how much dearer it gets (:class:`OwnCapital`), and the capital follows the same rule as a
stock of its own. With all capital in that one stock the two calculations are the same.
"""

from __future__ import annotations

from collections.abc import Sequence
from functools import lru_cache
from typing import Any, NamedTuple

import numpy as np

_EMTR_VARIABLES = (
    "tp_emtr_capital_business_c_corp",
    "tp_emtr_capital_business_passthrough",
    "tp_emtr_capital_business",
    "tp_emtr_capital_housing",
    "tp_emtr_capital_overall",
)


class OwnCapital(NamedTuple):
    """A part of the capital stock whose cost a policy changes and the rest's it does not."""

    #: The stock as a share of GDP.
    stock: float
    #: The share that wears out in a year.
    wear: float
    #: Change in the logarithm of the yearly cost of using it, for each year of the window.
    cost: np.ndarray


def _capital_calibration() -> tuple[float, float, float]:
    """``(alpha, delta, K/Y)``, the repository's own calibration."""
    from fiscal_model.constants import CAPITAL_SHARE
    from fiscal_model.models.olg.parameters import OLGParameters

    params = OLGParameters()
    return float(CAPITAL_SHARE), float(params.delta), float(_target_ky_ratio())


def _target_ky_ratio() -> float:
    import inspect

    from fiscal_model.models.olg import calibration

    default = inspect.signature(calibration.calibrate_beta).parameters["target_ky_ratio"].default
    return float(default)


def _vintage(baseline: Any) -> str | None:
    from fiscal_model import cbo_tax_parameters as ctp
    from fiscal_model.edition import current_edition

    if not ctp.is_available():
        return None
    key = str(getattr(baseline, "baseline_vintage_key", "") or "")
    vintages = ctp.schedule_vintages()
    if key in vintages:
        return key
    return current_edition() if current_edition() in vintages else None


@lru_cache(maxsize=8)
def emtr_years(vintage: str) -> tuple[int, ...]:
    """The calendar years for which this edition publishes all five EMTRs.

    CBO's schedule starts the EMTR series a year or two after the statutory
    rows, so this is narrower than ``years_available``.
    """
    from fiscal_model import cbo_tax_parameters as ctp

    out = []
    for year in ctp.years_available(vintage):
        try:
            for name in _EMTR_VARIABLES:
                ctp.parameter(vintage, name, year)
        except (KeyError, ctp.TaxParameterError):
            continue
        out.append(year)
    return tuple(out)


def _emtrs(vintage: str, year: int) -> tuple[float, ...] | None:
    """The five EMTRs for ``year``, held at the nearest published year outside."""
    from fiscal_model import cbo_tax_parameters as ctp

    years = emtr_years(vintage)
    if not years:
        return None
    y = min(max(year, years[0]), years[-1])
    return tuple(ctp.parameter(vintage, name, y) / 100.0 for name in _EMTR_VARIABLES)


def c_corp_capital_share(vintage: str, year: int) -> float | None:
    """C-corporation share of the capital stock implied by CBO's aggregates."""
    rates = _emtrs(vintage, year)
    if rates is None:
        return None
    e_c, e_pass, e_bus, e_house, e_all = rates
    if e_c == e_pass or e_bus == e_house:
        return None
    return ((e_bus - e_pass) / (e_c - e_pass)) * ((e_all - e_house) / (e_bus - e_house))


def applies_to(policy: Any) -> bool:
    """Whether the channel prices this policy: a corporate statutory rate change."""
    from fiscal_model.corporate import CorporateTaxPolicy

    return isinstance(policy, CorporateTaxPolicy) and float(policy.rate_change or 0.0) != 0.0


def has_channel(policy: Any) -> bool:
    """Whether the policy changes the cost of capital in a way the module prices."""
    return applies_to(policy) or hasattr(policy, "capital_it_changes")


def corporate_supply_path(policy: Any, baseline: Any) -> np.ndarray | None:
    """Output change as a fraction of GDP, by year of ``baseline``.

    ``None`` when the channel does not apply or its data are missing.
    """
    if not applies_to(policy):
        return None
    vintage = _vintage(baseline)
    years = np.asarray(getattr(baseline, "years", []), dtype=int)
    real_gdp = np.asarray(getattr(baseline, "real_gdp", []), dtype=float)
    if vintage is None or len(years) == 0 or len(real_gdp) < 2 or np.any(real_gdp <= 0):
        return None

    alpha, delta, ky = _capital_calibration()
    user_cost = alpha / ky
    required_return = user_cost - delta
    growth = float(np.mean(real_gdp[1:] / real_gdp[:-1] - 1.0))
    speed = (1.0 - alpha) * (growth + delta)

    tau0 = float(policy.baseline_rate)
    dtau = float(policy.rate_change)
    start = int(getattr(policy, "start_year", years[0]) or years[0])
    duration = int(getattr(policy, "duration_years", len(years)) or len(years))

    path = np.zeros(len(years))
    gap = 0.0
    for t, year in enumerate(years):
        rates = _emtrs(vintage, int(year))
        share = c_corp_capital_share(vintage, int(year))
        if rates is None or share is None:
            return None
        e_c = rates[0]
        active = start <= int(year) < start + duration
        d_emtr = e_c * dtau / tau0 if active else 0.0
        d_ln_cost = (required_return / user_cost) * d_emtr / (1.0 - e_c)
        target = -alpha / (1.0 - alpha) * share * d_ln_cost
        gap += speed * (target - gap)
        path[t] = gap
    return path


def yearly_wear() -> float:
    """The share of all capital that wears out in a year."""
    return _capital_calibration()[1]


def required_return() -> float:
    """What capital has to earn in a year before tax and after wear, ``alpha / (K/Y) - delta``."""
    alpha, delta, ky = _capital_calibration()
    return alpha / ky - delta


def own_stock_path(capital: Sequence[OwnCapital], growth: float) -> np.ndarray:
    """Output change as a fraction of GDP when a policy changes the cost of ``capital`` alone.

    In a year each stock closes ``growth + wear`` of the distance between itself and output less the
    change in its own cost. All other capital, what the calibration leaves after ``capital``, only
    follows output.
    """
    alpha, delta, ky = _capital_calibration()
    income = np.array([part.stock * (required_return() + part.wear) for part in capital])
    own = np.zeros(len(capital))
    other_stock = ky - sum(part.stock for part in capital)
    other_income = alpha - float(income.sum())
    other_wear = (delta * ky - sum(part.stock * part.wear for part in capital)) / other_stock if other_stock > 0 else 0.0
    other = output = 0.0
    path = np.zeros(len(capital[0].cost))
    for t in range(len(path)):
        own = own + np.array([(growth + part.wear) * (output - part.cost[t] - k) for part, k in zip(capital, own, strict=True)])
        other += (growth + other_wear) * (output - other)
        output = float(income @ own) + other_income * other
        path[t] = output
    return path


def supply_path(policy: Any, baseline: Any) -> np.ndarray | None:
    """Output change as a fraction of GDP, by year of ``baseline``, or ``None`` without a channel."""
    if applies_to(policy):
        return corporate_supply_path(policy, baseline)
    if not hasattr(policy, "capital_it_changes"):
        return None
    real_gdp = np.asarray(baseline.real_gdp, dtype=float)
    growth = float(np.mean(real_gdp[1:] / real_gdp[:-1] - 1.0))
    return own_stock_path(policy.capital_it_changes([int(year) for year in baseline.years]), growth)


def supply_feedback_caption(macro_result: Any, policy: Any) -> str | None:
    """Decision 6 caption for a dynamic view that carries the supply channel.

    The feedback without the channel is computed from the same run (total minus
    the supply part the adapter recorded), never stored. ``None`` when the run
    had no supply channel.
    """
    from fiscal_model.ui.formatting import format_money

    supply = getattr(macro_result, "supply_revenue_feedback_billions", None)
    if supply is None:
        return None
    total = float(np.sum(macro_result.revenue_feedback_billions))
    supply_total = float(np.sum(supply))
    demand_only = total - supply_total
    if applies_to(policy):
        channel = (
            "Changed 2026-11-25: the dynamic view now includes a supply-side channel "
            "for corporate statutory rate changes, the change in the C-corporation "
            "capital stock, built from CBO's own effective marginal tax rates."
        )
    else:
        channel = (
            "This dynamic view includes a supply-side channel: the change in the stock "
            "of property that qualifies for the write-off, because deducting it later "
            "or sooner changes what it costs to use."
        )
    return (
        f"{channel} It "
        f"adds {format_money(supply_total, decimals=1, thousands=False)} of revenue "
        "feedback; on demand alone the feedback would be "
        f"{format_money(demand_only, decimals=1, thousands=False)}, against "
        f"{format_money(total, decimals=1, thousands=False)} with it. The "
        "conventional score is unchanged."
    )
