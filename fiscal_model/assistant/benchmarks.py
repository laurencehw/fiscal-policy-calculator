"""
Benchmark anchoring for the Ask assistant's capability gate.

``score_hypothetical_policy`` can run the app's engine on parameters nobody
ever validated. Before the redesign it returned that raw number with an
advisory string attached, which the model then quoted as if it were a score.
This module supplies the missing half: for a requested (policy family, rate
change, income threshold) it finds the **nearest officially scored
benchmark(s)** in :mod:`fiscal_model.validation.cbo_scores` and derives a
clearly-labelled linear estimate from them.

The interpolation rule, stated once so it can be argued with:

1. Only benchmarks in the same policy family are candidates, and only those
   that record the parameter (``rate_change``) the request varies.
2. Candidates whose rate change has the **same sign** as the request are
   preferred. A rate cut and a rate increase are scored off different bases
   (the 2017 corporate cut started from a 35% rate; the Biden increase starts
   from 21%), so mixing them across zero produces a worse anchor than
   scaling within one direction.
3. Where the threshold matters (individual income, capital gains), the
   candidates closest to the requested threshold win — measured on a log
   scale, because \\$400K and \\$500K are neighbours while \\$0 and \\$1M are not.
4. If two surviving anchors bracket the requested rate, interpolate linearly
   between them. Otherwise scale the single nearest anchor **through the
   origin** — a zero rate change raises zero revenue, so the origin is itself
   a valid anchor point.
5. For individual income tax, an anchor more than
   :data:`MAX_INCOME_THRESHOLD_FACTOR` away from the requested threshold is not
   used, and neither is a proposal that sets a rate *level*. A request with no
   anchor left gets the calculator's own figure, labelled as one.

Rule 5 dates from December 2026. Every request above \\$203K used to scale
Treasury's estimate for returning the top rate to 39.6 percent, whatever the
threshold: 5 points above \\$10 million was answered with \\$473 billion, a
figure for incomes above \\$400,000. And Treasury scored that proposal against
the law of early 2024, under which the rate was already due to go back to 39.6
percent in 2026, so its total is not what 2.6 points raise under today's law.

Worked example (the acceptance case in the redesign plan §9.3): a 21% -> 25%
corporate rate is ``rate_change=+0.04``. Two same-sign corporate anchors
bracket it — CBO's Option 64 (21% -> 22%) at -\\$136B and Treasury's
21% -> 28% at -\\$1,347B — so rule 4 interpolates:
``-136 + (-1347 + 136) * (0.04-0.01)/(0.07-0.01) = -$741B``. That is the number
the answer must be anchored to, rather than whatever the engine happens to
return. (Before the CBO Options battery supplied the +1pp anchor, the same
request fell back on rule 4's second clause and scaled the 28% anchor through
the origin to -\\$770B.)
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any

from fiscal_model import cbo_tax_parameters as schedule
from fiscal_model.baseline import APP_DEFAULT_START_YEAR
from fiscal_model.validation.cbo_scores import KNOWN_SCORES

# Tool ``policy_type`` -> the ``CBOScore.policy_type`` family it should be
# anchored against. Families absent from this map have no parameterised
# benchmark in the database (payroll, estate, spending): the gate says so
# rather than inventing an anchor.
_FAMILY_MAP: dict[str, str] = {
    "income_tax": "income_tax",
    "corporate_tax": "corporate_tax",
    "capital_gains_tax": "capital_gains_tax",
}

# Families where the income threshold selects between structurally different
# bases (a top-rate change is not a scaled all-filers change).
_THRESHOLD_SENSITIVE = {"income_tax", "capital_gains_tax"}

# Beyond this ratio the engine and the official anchors are telling different
# stories; the acceptance criterion is "within ~2x, never 5x".
DIVERGENCE_LIMIT = 2.0

# How far an individual-income anchor's threshold may sit from the request's.
# Doubling the threshold cuts the income above it by about 40 percent, so an
# anchor at the edge of this range is already off by about 1.7x before anything
# else about it differs, which is most of what ``DIVERGENCE_LIMIT`` allows.
#
# Capital gains is left out on purpose. The scoring tool prices a capital-gains
# rate change on the ordinary income base, which comes back 6 to 40 times the
# published scores, so there the nearest published score is the better answer at
# any distance.
MAX_INCOME_THRESHOLD_FACTOR = 2.0


@lru_cache(maxsize=1)
def retired_policy_ids() -> frozenset[str]:
    """``KNOWN_SCORES`` ids whose pre-registered target has been withdrawn.

    Derived from the pre-registration manifest (``retired_cases()``), never
    from a hand-kept list, so retiring a row in a later lane takes it out of
    the assistant's anchor set with no edit here. A policy id that also has a
    *live* manifest row (a retirement that was later replaced) is not retired.

    A retired target is one nobody could trace to a document. Anchoring a
    user-facing headline on it would present an unsourced figure as an
    "official benchmark" - the exact thing the retirement exists to stop (a
    2pp rate *cut* request was headlined at $600B off the retired
    ``illustrative_500k_2pp`` while the engine said $3,855B).
    """
    from fiscal_model.validation.preregistered import live_cases, retired_cases

    live = set(live_cases())
    return frozenset(
        case.policy_id for case in retired_cases() if case.policy_id not in live
    )


def _log_threshold(value: float | None) -> float:
    """Compress dollar thresholds so \\$400K and \\$500K read as neighbours."""
    return math.log10(max(float(value or 0.0), 0.0) + 1.0)


def _within_threshold_range(
    family: str, anchor_threshold: float | None, income_threshold: float | None
) -> bool:
    """Whether an anchor starts close enough to the request to be scaled.

    Only individual income tax has a limit; see
    :data:`MAX_INCOME_THRESHOLD_FACTOR`.
    """
    if family != "income_tax":
        return True
    distance = abs(_log_threshold(anchor_threshold) - _log_threshold(income_threshold))
    return distance <= math.log10(MAX_INCOME_THRESHOLD_FACTOR) + 1e-6


def _anchor_payload(score: Any) -> dict[str, Any]:
    return {
        "policy_id": score.policy_id,
        "name": score.name,
        "official_ten_year_billions": float(score.ten_year_cost),
        "rate_change": score.rate_change,
        "income_threshold": score.income_threshold,
        "source": score.source.value,
        "source_date": score.source_date,
        "source_url": score.source_url,
        "budget_window": score.budget_window,
    }


def candidate_anchors(
    policy_type: str,
    rate_change: float,
    income_threshold: float | None = None,
) -> list[Any]:
    """Return the ordered shortlist of ``CBOScore`` anchors for a request.

    Ordered nearest-first on rate change, after the family / sign / threshold
    filters described in the module docstring. Empty when the family has no
    parameterised benchmark.
    """
    family = _FAMILY_MAP.get(policy_type)
    if family is None or not rate_change:
        return []

    # ``assistant_anchor_eligible`` is the one filter here that is not about the
    # request. Registering a validation benchmark is otherwise, silently, an
    # edit to this shipped answer: every ``KNOWN_SCORES`` record with a matching
    # family and a non-zero rate change becomes an anchor the moment it is
    # written. PR #122 declined to register a 2021-vintage corporate target for
    # that reason and lane R3 measured what happens when one is - a 21% -> 25%
    # request moved -$741.35B -> -$542.80B on three added rows. A benchmark
    # published for a decade this deployment does not serve is a validation
    # target, not an anchor for a question asked today. Default True, so no
    # pre-existing record is affected.
    # A second, independent exclusion: a row the pre-registration manifest has
    # retired (no document behind its target) is never an anchor.
    # A third: a proposal that sets a rate *level* (``raises_rate_to``). How many
    # points it adds depends on the law it was scored against, so its total does
    # not divide into dollars per point. Read off the record, so a later
    # rate-level row is left out with no edit here.
    retired = retired_policy_ids()
    candidates = [
        score
        for score in KNOWN_SCORES.values()
        if score.policy_type == family
        and score.rate_change
        and getattr(score, "assistant_anchor_eligible", True)
        and score.policy_id not in retired
        and score.raises_rate_to is None
    ]
    if not candidates:
        return []

    same_sign = [
        score
        for score in candidates
        if (score.rate_change > 0) == (rate_change > 0)
    ]
    if same_sign:
        candidates = same_sign

    if family in _THRESHOLD_SENSITIVE:
        target = _log_threshold(income_threshold)
        distances = {
            score.policy_id: abs(_log_threshold(score.income_threshold) - target)
            for score in candidates
        }
        nearest = min(distances.values())
        candidates = [
            score
            for score in candidates
            if distances[score.policy_id] <= nearest + 1e-9
            and _within_threshold_range(family, score.income_threshold, income_threshold)
        ]

    candidates.sort(key=lambda s: abs(float(s.rate_change) - rate_change))
    return candidates


def _why_a_rate_level_does_not_compare(score: Any) -> str:
    """Why a published score of a rate level is not a check on added points.

    The two top rates come from CBO's statutory schedule for the edition the
    source was scored on and for the one this app serves, so the sentence stays
    true if either changes.
    """
    reason = (
        f"It sets the rate at {score.raises_rate_to:.1%} rather than adding "
        "points, so what it raises depends on the law it was scored against."
    )
    then = schedule.ordinary_rate(
        score.scoring_vintage or schedule.DEFAULT_BASELINE_VINTAGE,
        schedule.BRACKET_COUNT,
        APP_DEFAULT_START_YEAR,
    )
    now = schedule.ordinary_rate(
        schedule.DEFAULT_BASELINE_VINTAGE, schedule.BRACKET_COUNT, APP_DEFAULT_START_YEAR
    )
    if math.isclose(then, now):
        return reason
    return (
        f"{reason} That law already had the top rate at {then:.1%} in "
        f"{APP_DEFAULT_START_YEAR}, where today's has {now:.1%}, so the same "
        "points added now are a different change."
    )


def rate_level_scores_nearby(
    policy_type: str,
    rate_change: float,
    income_threshold: float | None = None,
) -> list[dict[str, Any]]:
    """Published scores that a reader will raise and that do not compare.

    A question about 2.6 points above \\$400,000 invites Treasury's estimate for
    returning the top rate to 39.6 percent. That figure is real, citable and
    measured against a different law, so the payload carries it with the reason
    next to it, where the alternative is an answer that quotes it as a check.
    """
    family = _FAMILY_MAP.get(policy_type)
    if family is None or not rate_change:
        return []
    retired = retired_policy_ids()
    return [
        {
            **_anchor_payload(score),
            "why_not_comparable": _why_a_rate_level_does_not_compare(score),
        }
        for score in KNOWN_SCORES.values()
        if score.policy_type == family
        and score.raises_rate_to is not None
        and score.policy_id not in retired
        and (score.rate_change or 0.0) * rate_change > 0
        and _within_threshold_range(family, score.income_threshold, income_threshold)
    ]


def interpolate_from_anchors(
    anchors: list[Any],
    rate_change: float,
) -> dict[str, Any] | None:
    """Derive a labelled linear estimate from an ordered anchor shortlist."""
    if not anchors or not rate_change:
        return None

    primary = anchors[0]
    p_rate = float(primary.rate_change)
    p_cost = float(primary.ten_year_cost)

    # Two anchors that bracket the request: interpolate between them.
    for other in anchors[1:]:
        o_rate = float(other.rate_change)
        lo, hi = sorted((p_rate, o_rate))
        if lo <= rate_change <= hi and not math.isclose(p_rate, o_rate):
            o_cost = float(other.ten_year_cost)
            weight = (rate_change - p_rate) / (o_rate - p_rate)
            estimate = p_cost + (o_cost - p_cost) * weight
            return {
                "estimate_ten_year_billions": round(estimate, 1),
                "method": (
                    f"linear interpolation between {primary.name} "
                    f"({p_rate:+.3f} -> ${p_cost:,.0f}B) and {other.name} "
                    f"({o_rate:+.3f} -> ${o_cost:,.0f}B)"
                ),
                "anchors_used": [primary.policy_id, other.policy_id],
            }

    estimate = p_cost * (rate_change / p_rate)
    return {
        "estimate_ten_year_billions": round(estimate, 1),
        "method": (
            f"linear scaling through the origin from {primary.name} "
            f"({p_rate:+.3f} -> ${p_cost:,.0f}B), applied at {rate_change:+.3f}"
        ),
        "anchors_used": [primary.policy_id],
    }


def build_capability_gate(
    *,
    policy_type: str,
    rate_change: float,
    income_threshold: float | None,
    engine_estimate_billions: float,
    calibrated: bool,
    max_anchors: int = 2,
) -> dict[str, Any]:
    """Return the benchmark-anchored payload for a hypothetical score.

    Keys returned:

    ``estimate_basis``
        ``official_benchmark_interpolation`` | ``calibrated_module`` |
        ``uncalibrated_model_only``.
    ``headline_estimate_billions``
        The number the assistant should quote.
    ``uncalibrated_model_estimate_billions``
        The raw engine run, present whenever the path is not calibrated, so it
        can be reported *alongside* the anchor rather than as the answer.
    ``official_benchmark_anchors`` / ``benchmark_interpolation``
        The official scores and the labelled arithmetic that got from them to
        the headline.
    ``published_scores_not_comparable``
        Present when a published score of a rate *level* sits near the request:
        the score and why it is not a check on the headline.
    """
    anchors = candidate_anchors(policy_type, rate_change, income_threshold)[:max_anchors]
    interpolation = interpolate_from_anchors(anchors, rate_change)
    payload: dict[str, Any] = {
        "official_benchmark_anchors": [_anchor_payload(a) for a in anchors],
        "benchmark_interpolation": interpolation,
    }

    not_comparable = rate_level_scores_nearby(policy_type, rate_change, income_threshold)
    if not_comparable:
        payload["published_scores_not_comparable"] = not_comparable

    if interpolation is None:
        payload["estimate_basis"] = (
            "calibrated_module" if calibrated else "uncalibrated_model_only"
        )
        payload["headline_estimate_billions"] = round(float(engine_estimate_billions), 1)
        if not calibrated:
            payload["uncalibrated_model_estimate_billions"] = round(
                float(engine_estimate_billions), 1
            )
            if policy_type == "income_tax" and rate_change:
                payload["capability_note"] = (
                    "No official score in the database adds points to income-tax "
                    "rates from an income level near this one, so there is "
                    "nothing to scale from. Quote the calculator's figure, say "
                    "it is a model estimate with no official score behind it, "
                    "and give the average gap for this kind of policy that "
                    "`scoring_path` states."
                )
            else:
                payload["capability_note"] = (
                    "No officially scored benchmark exists for this policy family "
                    "and parameter, so there is nothing to anchor against. Present "
                    "the number as an uncalibrated model estimate, directional "
                    "only, and say that no official score covers this case."
                )
            if not_comparable:
                payload["capability_note"] += (
                    " If you mention a score listed in "
                    "`published_scores_not_comparable`, give its "
                    "`why_not_comparable` with it."
                )
        else:
            payload["capability_note"] = (
                "Scored through a calibrated module; no parameterized official "
                "benchmark was available for a side-by-side anchor."
            )
        return payload

    anchored = float(interpolation["estimate_ten_year_billions"])
    engine = float(engine_estimate_billions)
    ratio = None
    if anchored:
        ratio = abs(engine / anchored)
        payload["engine_vs_anchor_ratio"] = round(ratio, 2)

    diverges = ratio is not None and (
        ratio > DIVERGENCE_LIMIT or ratio < 1.0 / DIVERGENCE_LIMIT
    )

    if calibrated and not diverges:
        payload["estimate_basis"] = "calibrated_module"
        payload["headline_estimate_billions"] = round(engine, 1)
        payload["capability_note"] = (
            "Scored through a calibrated module whose result agrees with the "
            "official anchor(s) within a factor of "
            f"{DIVERGENCE_LIMIT:.0f}. Quote the module figure and cite the "
            "official anchor(s) alongside it."
        )
        return payload

    payload["estimate_basis"] = "official_benchmark_interpolation"
    payload["headline_estimate_billions"] = round(anchored, 1)
    payload["uncalibrated_model_estimate_billions"] = round(engine, 1)
    if diverges:
        payload["capability_warning"] = (
            f"The engine run (${engine:,.0f}B) differs from the "
            f"benchmark-anchored estimate (${anchored:,.0f}B) by more than a "
            f"factor of {DIVERGENCE_LIMIT:.0f}. Answer from the anchors."
        )
    payload["capability_note"] = (
        "This parameterization has no validated score of its own. Answer with "
        "the benchmark-anchored estimate, name the official anchor(s) and the "
        "arithmetic used, and mention the raw engine figure only as an "
        "uncalibrated model estimate."
    )
    return payload


__all__ = [
    "DIVERGENCE_LIMIT",
    "MAX_INCOME_THRESHOLD_FACTOR",
    "build_capability_gate",
    "candidate_anchors",
    "interpolate_from_anchors",
    "rate_level_scores_nearby",
    "retired_policy_ids",
]
