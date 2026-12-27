"""
The published scores beside one of Ask's own runs.

``score_hypothetical_policy`` runs the calculator on a change the reader
describes, so there is often no published score of exactly that change. This
module finds the published scores that come closest, puts each on the size of the
reader's change, says how it compares, and decides which figure the answer leads
with.

The rules, stated once so they can be argued with:

1. Only scores of a change to **today's law** are used, from the two lists
   below (:data:`_CBO_OPTIONS` and :data:`_CORPORATE_RATES`). Each figure is
   read from the record the repository already keeps of it, with its link.
   Registering a benchmark for the accuracy checks does not move a figure here.
2. Like is set beside like: points on ordinary rates, points on all income
   above a level, points on capital gains, a tax on all earnings, or the
   corporate rate. Scores that move the same way as the question come first. If
   there is none, the opposite change is used with its sign turned.
3. The nearest score on either side of the question is listed. For a tax that
   starts at an income level, near means the level. For the others it means the
   number of points. Past the last published level, a score is listed only
   within :data:`MAX_INCOME_LEVEL_FACTOR` of it.
4. Each score is put in proportion to the question's number of points, up to
   :data:`MAX_SCALING` times its own size. Past that it is listed as published.
5. The answer leads with the **calculator's own figure**, the one the rest of
   the site gives for the same change. A published score leads only when the
   calculator is more than :data:`DIVERGENCE_LIMIT` away from every score put in
   proportion, which would mean that something in it is broken. A score that
   starts at a lower level is allowed to be larger by what that explains.
6. Nothing is set beside a change that lasts under ten years. The scores are all
   for changes that stay in force.

Until 2026-12-25 the published score led whenever one was on file, and it came
from the records behind the accuracy checks, which are kept on the law each
document was written under. Six points off the corporate rate was answered with
$141 billion, scaled from the net cost of every business and international
provision of the 2017 law, where the calculator gives $874 billion and Tax
Foundation $1,105 billion.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from fiscal_model import cbo_tax_parameters as schedule
from fiscal_model.baseline import APP_DEFAULT_START_YEAR
from fiscal_model.edition import current_edition
from fiscal_model.policies_core import DEFAULT_ORDINARY_INCOME_BASE
from fiscal_model.validation.cbo_scores import KNOWN_SCORES

# What a score changes. Only scores of the same kind are set beside a question.
ORDINARY_RATES = "ordinary_rates"
ALL_INCOME = "all_income"
CAPITAL_GAINS = "capital_gains"
ALL_EARNINGS = "all_earnings"
CORPORATE_RATE = "corporate_rate"

#: The kinds that can start at an income level.
_STARTS_AT_A_LEVEL = frozenset({ORDINARY_RATES, ALL_INCOME, CAPITAL_GAINS})

#: CBO's December 2026 options on these taxes, estimated by the Joint Committee
#: on Taxation against today's law, by their ids in ``blind_cbo2027``. When CBO
#: publishes a new volume, these are the ids to replace.
_CBO_OPTIONS: tuple[str, ...] = (
    "cbo2027_opt37_all_rates_2pp",
    "cbo2027_opt37_top4_brackets_2pp",
    "cbo2027_opt37_top2_brackets_2pp",
    "cbo2027_opt38_agi_surtax_low_threshold_2pp",
    "cbo2027_opt38_agi_surtax_high_threshold_2pp",
    "cbo2027_opt38_agi_surtax_300k_2pp",
    "cbo2027_opt45_ltcg_qdiv_2pp",
    "cbo2027_opt48_new_payroll_2pct",
    "cbo2027_opt51_corporate_rate_2pp",
)

#: Tax Foundation's July 2026 scores of a new corporate rate: the id in
#: ``benchmark_sources``, the rate it sets and what its page calls it.
_CORPORATE_RATES: tuple[tuple[str, float, str], ...] = (
    ("corporate_28_current_law", 0.28, "Option 49: Raise the corporate income tax rate to 28 percent"),
    ("corporate_15_current_law", 0.15, "Option 48: Lower the corporate income tax rate to 15 percent"),
)

#: Beyond this ratio the calculator and the published scores are telling
#: different stories; the redesign plan's criterion is "within ~2x, never 5x".
DIVERGENCE_LIMIT = 2.0

#: Doubling the level where a change starts cuts the income above it by about 40
#: percent, so the change raises this many times less.
LESS_PER_DOUBLING = 1.7

#: How far past the last published income level a score is still listed. At the
#: edge of this range a score is already off by :data:`LESS_PER_DOUBLING` before
#: anything else about it differs, and the guard allows for that.
MAX_INCOME_LEVEL_FACTOR = 2.0

#: A published score states one level for single filers and another for couples,
#: and a question names one. Within this factor of the average of the two, the
#: levels are called about the same: the single level that raises as much as
#: each of CBO's designs in the calculator is that close to the average.
SAME_LEVEL_FACTOR = 1.3

#: How many times its own size a published score is put in proportion. People
#: and companies respond more the further a rate moves, so revenue grows more
#: slowly than the rate: in the calculator 2.5 times the points on capital gains
#: bring in twice the revenue, and 5 times the points less than three times.
MAX_SCALING = 2.5

#: What people or companies do as a rate rises, to say why a score past
#: :data:`MAX_SCALING` is not put in proportion.
_RESPONSE_IN_WORDS: dict[str, str] = {
    ORDINARY_RATES: "people report less income as the rate rises",
    ALL_INCOME: "people report less income as the rate rises",
    CAPITAL_GAINS: "people sell less as the rate rises",
    ALL_EARNINGS: "people work and earn less as the rate rises",
    CORPORATE_RATE: "companies move more profit abroad as the rate rises",
}


def kind_of_change(
    policy_type: str | None, *, ordinary_income_base: bool = DEFAULT_ORDINARY_INCOME_BASE
) -> str | None:
    """Which published scores a change can be set beside, or ``None`` for none."""
    if policy_type == "income_tax":
        return ORDINARY_RATES if ordinary_income_base else ALL_INCOME
    return {
        "capital_gains_tax": CAPITAL_GAINS,
        "payroll_tax": ALL_EARNINGS,
        "corporate_tax": CORPORATE_RATE,
    }.get(policy_type or "")


@dataclass(frozen=True)
class PublishedScore:
    """One published ten-year score of a change to today's law."""

    policy_id: str
    kind: str
    name: str
    rate_change: float
    #: Positive adds to the deficit.
    ten_year_billions: float
    years: str
    source: str
    source_date: str
    source_url: str
    starts_single: float = 0.0
    starts_couple: float = 0.0
    #: The year whose dollars its income levels are stated in.
    levels_as_of: int | None = None

    @property
    def starts(self) -> float:
        """Its two income levels as one, to set beside the one a question names."""
        return (self.starts_single + self.starts_couple) / 2.0

    @property
    def applies_to(self) -> str:
        """Whom or what it reaches, in words."""
        if self.kind == ALL_EARNINGS:
            return "all earnings"
        if self.kind == CORPORATE_RATE:
            return "every corporation"
        if not self.starts:
            return "every taxpayer"
        return (
            f"income above ${self.starts_single:,.0f} for single filers and "
            f"${self.starts_couple:,.0f} for couples ({self.levels_as_of} amounts)"
        )


def _years_in_words(window: str) -> str:
    """``FY2027-2036`` as a reader would say it."""
    for prefix, kind_of_year in (("FY", "fiscal"), ("CY", "calendar")):
        if window.startswith(prefix):
            return f"{kind_of_year} years {window.removeprefix(prefix)}"
    return window


@lru_cache(maxsize=1)
def published_scores() -> tuple[PublishedScore, ...]:
    """The published scores of changes to today's law that Ask may set beside a run."""
    from fiscal_model.corporate import CURRENT_CORPORATE_RATE
    from fiscal_model.validation.benchmark_sources import source_for
    from fiscal_model.validation.blind_cbo2027 import BLIND_CASES

    options = {case.case_id: case.score for case in BLIND_CASES}
    scores: list[PublishedScore] = []
    for case_id in _CBO_OPTIONS:
        option = options[case_id]
        single = float(option.income_threshold or 0.0)
        kind = kind_of_change(
            option.policy_type, ordinary_income_base=not option.agi_inclusive_base
        )
        assert kind is not None, case_id
        scores.append(
            PublishedScore(
                policy_id=case_id,
                kind=kind,
                name=f"{option.name.partition(':')[0]}: {option.description}",
                rate_change=float(option.rate_change or 0.0),
                ten_year_billions=float(option.ten_year_cost),
                years=_years_in_words(str(option.budget_window)),
                source="CBO, estimated by the Joint Committee on Taxation",
                source_date=str(option.source_date),
                source_url=str(option.source_url),
                starts_single=single,
                starts_couple=float(
                    (option.income_threshold_by_filing_status or {}).get("joint", single)
                ),
                levels_as_of=option.effective_start_year,
            )
        )
    for policy_id, rate, title in _CORPORATE_RATES:
        record = source_for(policy_id)
        assert record is not None and record.published_10yr_billions is not None, policy_id
        scores.append(
            PublishedScore(
                policy_id=policy_id,
                kind=CORPORATE_RATE,
                name=f"{record.publisher} 2026 {title}",
                rate_change=round(rate - CURRENT_CORPORATE_RATE, 6),
                ten_year_billions=float(record.published_10yr_billions),
                years=_years_in_words(str(record.window)),
                source=str(record.publisher),
                source_date=str(record.date),
                source_url=str(record.url),
            )
        )
    return tuple(scores)


def _log_level(value: float | None) -> float:
    """Compress income levels so $400K and $500K read as neighbors and $0 and $1M do not."""
    return math.log10(max(float(value or 0.0), 0.0) + 1.0)


def _within_level_factor(level: float | None, other: float | None) -> bool:
    distance = abs(_log_level(level) - _log_level(other))
    return distance <= math.log10(MAX_INCOME_LEVEL_FACTOR) + 1e-6


def closest_scores(
    kind: str | None, rate_change: float, income_level: float = 0.0
) -> list[PublishedScore]:
    """The published scores on either side of a question, nearest first (rules 2 and 3)."""
    if not rate_change:
        return []
    of_this_kind = [score for score in published_scores() if score.kind == kind]
    pool = [s for s in of_this_kind if s.rate_change * rate_change > 0] or of_this_kind

    by_level = kind in _STARTS_AT_A_LEVEL
    asked = float(income_level) if by_level else round(abs(rate_change), 6)

    def place(score: PublishedScore) -> float:
        return score.starts if by_level else abs(score.rate_change)

    def distance(score: PublishedScore) -> float:
        if by_level:
            return abs(_log_level(score.starts) - _log_level(asked))
        return abs(place(score) - asked)

    below = max((s for s in pool if place(s) <= asked), key=place, default=None)
    above = min((s for s in pool if place(s) >= asked), key=place, default=None)
    if below is not None and above is not None:
        return [below] if below is above else sorted((below, above), key=distance)
    return [
        score
        for score in (below, above)
        if score is not None
        and (not by_level or _within_level_factor(score.starts, asked))
    ]


def _less_because_it_starts_higher(score: PublishedScore, income_level: float) -> float:
    """How many times less a change raises than ``score`` because it starts higher."""
    if score.starts <= 0.0 or income_level <= score.starts:
        return 1.0
    return LESS_PER_DOUBLING ** math.log2(income_level / score.starts)


def in_proportion(score: PublishedScore, rate_change: float) -> float | None:
    """``score`` put on a change of ``rate_change``, or ``None`` past where that works."""
    times = rate_change / score.rate_change
    if abs(times) > MAX_SCALING + 1e-9:
        return None
    return score.ten_year_billions * times


def _points(rate_change: float) -> str:
    size = abs(rate_change) * 100.0
    return f"{size:g} point{'' if math.isclose(size, 1.0) else 's'}"


def _is_the_same_change(score: PublishedScore, rate_change: float, income_level: float) -> bool:
    return math.isclose(score.rate_change, rate_change, abs_tol=1e-6) and (
        score.kind not in _STARTS_AT_A_LEVEL
        or score.starts_single == score.starts_couple == income_level
    )


def _how_it_compares(score: PublishedScore, rate_change: float, income_level: float) -> str:
    """What sets a published score apart from the change that was asked about."""
    if _is_the_same_change(score, rate_change, income_level):
        return "This is the same change, scored over other years."

    published, asked = _points(score.rate_change), _points(rate_change)
    other_way = score.rate_change * rate_change < 0
    notes: list[str] = []
    if in_proportion(score, rate_change) is None:
        notes.append(
            f"Published for {published}{' the other way' if other_way else ''}. It is not put "
            f"in proportion to {asked}, because {_RESPONSE_IN_WORDS[score.kind]}, so revenue "
            "grows more slowly than the rate."
        )
    elif other_way and published == asked:
        notes.append(f"Published for {published} the other way, so its sign is turned.")
    elif other_way:
        notes.append(
            f"Published for {published} the other way, so its sign is turned, and it is put "
            f"in proportion to {asked}."
        )
    elif published != asked:
        notes.append(f"Published for {published} and put in proportion to {asked}.")

    if score.kind in _STARTS_AT_A_LEVEL and score.starts != income_level:
        ratio = score.starts / income_level if income_level else math.inf
        if 1.0 / SAME_LEVEL_FACTOR <= ratio <= SAME_LEVEL_FACTOR:
            notes.append("It starts at about the same income as this change.")
        elif ratio < 1.0:
            notes.append(
                "It starts at a lower income than this change, so it moves the deficit further."
            )
        else:
            notes.append(
                "It starts at a higher income than this change, so it moves the deficit less."
            )
    return " ".join(notes)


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
        score.scoring_vintage or current_edition(),
        schedule.BRACKET_COUNT,
        APP_DEFAULT_START_YEAR,
    )
    now = schedule.ordinary_rate(
        current_edition(), schedule.BRACKET_COUNT, APP_DEFAULT_START_YEAR
    )
    if math.isclose(then, now):
        return reason
    return (
        f"{reason} That law already had the top rate at {then:.1%} in "
        f"{APP_DEFAULT_START_YEAR}, where today's has {now:.1%}, so the same "
        "points added now are a different change."
    )


@lru_cache(maxsize=1)
def retired_policy_ids() -> frozenset[str]:
    """``KNOWN_SCORES`` ids whose pre-registered target has been withdrawn.

    Derived from the pre-registration manifest (``retired_cases()``), so
    retiring a row in a later lane takes it out of the assistant's answers with no
    edit here. A policy id that also has a *live* manifest row (a retirement that
    was later replaced) is not retired. A retired target is one nobody could
    trace to a document.
    """
    from fiscal_model.validation.preregistered import live_cases, retired_cases

    live = set(live_cases())
    return frozenset(
        case.policy_id for case in retired_cases() if case.policy_id not in live
    )


def rate_level_scores_nearby(
    kind: str | None, rate_change: float, income_level: float = 0.0
) -> list[dict[str, Any]]:
    """Published scores that a reader will raise and that do not compare.

    A question about 2.6 points above $400,000 invites Treasury's estimate for
    returning the top rate to 39.6 percent. That figure is real, citable and
    measured against a different law, so the payload carries it with the reason
    next to it, where the alternative is an answer that quotes it as a check.
    """
    retired = retired_policy_ids()
    return [
        {
            "policy_id": score.policy_id,
            "name": score.name,
            "published_ten_year_billions": float(score.ten_year_cost),
            "published_years": _years_in_words(score.budget_window),
            "why_not_comparable": _why_a_rate_level_does_not_compare(score),
            "source": score.source.value,
            "source_date": score.source_date,
            "source_url": score.source_url,
        }
        for score in KNOWN_SCORES.values()
        if score.raises_rate_to is not None
        and kind_of_change(score.policy_type, ordinary_income_base=not score.agi_inclusive_base)
        == kind
        and score.policy_id not in retired
        and (score.rate_change or 0.0) * rate_change > 0
        and _within_level_factor(score.income_threshold, income_level)
    ]


_LEAD_WITH_THE_CALCULATOR = (
    "Lead with `headline_estimate_billions`, which is the calculator's own figure for "
    "the fiscal years in `years`."
)


def _capability_note(
    listed: list[dict[str, Any]],
    *,
    same_change: bool,
    is_spending: bool,
    stays_in_force: bool,
) -> str:
    """What the model is to say, for the case the lists describe."""
    if is_spending:
        rest = (
            "It adds up the yearly amount given, so say what `scoring_path` says it "
            "assumes. This tool holds no published score of it."
        )
    elif not stays_in_force:
        rest = (
            "The published scores this tool holds are all for changes that stay in force, "
            "so none is set beside one that ends sooner. Say so, and give the average gap "
            "that `scoring_path` states."
        )
    elif same_change:
        rest = (
            "`closest_published_scores` holds a published score of this same change, so give "
            "the two together in the first sentence, each with its source and its ten years. "
            "They cover different years, so do not work out a percentage gap."
        )
    elif listed:
        rest = (
            "Then give what is in `closest_published_scores`: who published it, what it "
            "covers, its years, its own figure and, where there is one, "
            "`scaled_to_this_change_billions` as that figure put in proportion. None of them "
            "is a score of exactly this change, so say what `how_it_compares` says, and do "
            "not work out a percentage gap."
        )
    else:
        rest = (
            "Give the average gap that `scoring_path` states. None of the published scores "
            "this tool holds is close to this change. Say that, and do not say that nobody "
            "has scored it."
        )
    return f"{_LEAD_WITH_THE_CALCULATOR} {rest}"


def build_capability_gate(
    *,
    policy_type: str,
    rate_change: float,
    income_threshold: float | None,
    engine_estimate_billions: float,
    ordinary_income_base: bool = DEFAULT_ORDINARY_INCOME_BASE,
    stays_in_force: bool = True,
) -> dict[str, Any]:
    """Which figure a hypothetical score leads with, and what stands beside it.

    Keys returned:

    ``headline_estimate_billions``
        The figure the answer leads with.
    ``estimate_basis``
        ``calculator_with_published_check``: the calculator's figure, with at least
        one published score on the size of this change beside it.
        ``calculator_only``: the calculator's figure, with none.
        ``published_score``: the nearest published score, because the
        calculator's figure is far from every one put in proportion.
    ``closest_published_scores``
        Up to two scores, nearest first, each with ``how_it_compares``.
    ``published_scores_not_comparable``
        Present when a published score of a rate *level* sits near the question:
        the score and why it is not a check on the headline.
    ``capability_note`` / ``capability_warning``
        What the model is to do with them.
    """
    engine = round(float(engine_estimate_billions), 1)
    level = float(income_threshold or 0.0)
    kind = kind_of_change(policy_type, ordinary_income_base=ordinary_income_base)
    nearest = closest_scores(kind, rate_change, level) if stays_in_force else []

    listed: list[dict[str, Any]] = []
    on_this_size: list[float] = []
    #: The least each score would be on the level the question starts at.
    from_this_level: list[float] = []
    for score in nearest:
        scaled = in_proportion(score, rate_change)
        if scaled is not None:
            on_this_size.append(round(scaled, 1))
            from_this_level.append(abs(scaled) / _less_because_it_starts_higher(score, level))
        listed.append(
            {
                "policy_id": score.policy_id,
                "name": score.name,
                "applies_to": score.applies_to,
                "rate_change": score.rate_change,
                "published_ten_year_billions": score.ten_year_billions,
                "published_years": score.years,
                "scaled_to_this_change_billions": None if scaled is None else round(scaled, 1),
                "how_it_compares": _how_it_compares(score, rate_change, level),
                "source": score.source,
                "source_date": score.source_date,
                "source_url": score.source_url,
            }
        )

    payload: dict[str, Any] = {
        "headline_estimate_billions": engine,
        "estimate_basis": (
            "calculator_with_published_check" if on_this_size else "calculator_only"
        ),
        "closest_published_scores": listed,
        "capability_note": _capability_note(
            listed,
            same_change=any(_is_the_same_change(s, rate_change, level) for s in nearest),
            is_spending=kind is None,
            stays_in_force=stays_in_force,
        ),
    }

    not_comparable = rate_level_scores_nearby(kind, rate_change, level) if stays_in_force else []
    if not_comparable:
        payload["published_scores_not_comparable"] = not_comparable
        payload["capability_note"] += (
            " If you mention a score listed in `published_scores_not_comparable`, give its "
            "`why_not_comparable` with it."
        )

    if on_this_size and (
        engine * on_this_size[0] <= 0
        or abs(engine) > DIVERGENCE_LIMIT * max(map(abs, on_this_size))
        or abs(engine) < min(from_this_level) / DIVERGENCE_LIMIT
    ):
        payload["headline_estimate_billions"] = on_this_size[0]
        payload["estimate_basis"] = "published_score"
        payload["capability_warning"] = (
            f"The calculator's figure (${engine:,.1f} billion) is more than a factor of "
            f"{DIVERGENCE_LIMIT:g} from every published score put in proportion, so something "
            "in it is wrong for this question. Do not quote it."
        )
        payload["capability_note"] = (
            "Lead with `headline_estimate_billions`, which is a score in "
            "`closest_published_scores` put in proportion to this change. Name its source and "
            "its years, and say what `how_it_compares` says."
        )
    return payload


__all__ = [
    "ALL_EARNINGS",
    "ALL_INCOME",
    "CAPITAL_GAINS",
    "CORPORATE_RATE",
    "DIVERGENCE_LIMIT",
    "LESS_PER_DOUBLING",
    "MAX_INCOME_LEVEL_FACTOR",
    "MAX_SCALING",
    "ORDINARY_RATES",
    "SAME_LEVEL_FACTOR",
    "PublishedScore",
    "build_capability_gate",
    "closest_scores",
    "in_proportion",
    "kind_of_change",
    "published_scores",
    "rate_level_scores_nearby",
    "retired_policy_ids",
]
