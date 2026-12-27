"""How far out this number is likely to be — read off the out-of-sample tier.

A headline needs a band, and until Wave C's H4 it got one of two that carried no
information about accuracy:

* **The ETI ±0.1 sweep** (``ui/tabs/results_summary._sensitivity_band``). For a
  plain ``TaxPolicy`` the headline is ``0.875 × static`` and the sweep's width is
  ``0.8 × 0.125 × static``, so the band is **0.1 / 0.875 = 11.43% of the
  headline for every policy, every rate, every threshold** — the across-the-board 5pp cut at
  +$6,239.4B and the Medicare surcharge at −$426.6B were handed the identical
  ribbon. Where a module zeroes the behavioral offset it fell through to the
  engine's own uncertainty path, which is a second fixed fraction (38.0% for
  climate and pharma, 45.6% for estate, credits and payroll, 46.8–47.1% for
  TCJA, AMT and PTC). Both are restatements of a parameter, printed as if they
  were statements about accuracy.
* **The category ``ConfidenceBand``**, computed over ``summary.by_category``,
  which mixes fitted bookkeeping with unfitted reconstructions under one rating
  word — ``Estate n=3 4.7% "Excellent"``, ``Credits n=3 3.2% "Excellent"`` — and
  which fell back to ``Generic`` for every unmapped preset area. ``Generic``
  **is** the Tier 1 tier, so **31 of 56 shipped runs printed "±14.7% across 26
  calibrated runs"**, including every tariff, pharma, international, enforcement
  and climate preset, none of which has a single Tier 1 row behind it. The worst
  instance was on a user-facing surface: *International Reference Pricing* drew a
  ±14.7% band while its own scorecard row is **701.0%** from its target.

What replaces them is the **error distribution of the policy's own class**, read
off the **44 pre-registered option checks and nothing else**, keyed by the
same routing the CI gate uses (``validation/policy_classes.py``, imported rather
than forked). Fitted rows and reconstructions are excluded by construction:
agreement in those tiers is bookkeeping or a target's provenance, and neither is
evidence about a number the user just produced.

**Two half-widths and a measured coverage.** The inner half-width is the class's
**mean** absolute percent error — the statistic ``HIGH_STAKES_ACCURACY.md`` §2's
table, ``cold_holdout.py --max-class-mean-error``'s eight ceilings and the
documents all quote, and one that two to eleven rows can support. The outer half-width is the
class's **worst** row. The share of the class's own rows that falls inside the
inner band is **computed, not assumed**: it is not ≥ 50% everywhere. The income
surtaxes cover one row of four and the spending laws one of three, because in both
classes the mean sits below the median. Both statistics are computed on each row's
error *as reported* — rounded to one decimal, the figure ``cold_holdout.py``
prints — so the app cannot sit a tenth of a point from the published record.

**A policy whose class has no Tier 1 row gets no band and says why.** That is
most of the shipped catalog, and it is the measurement rather than a gap.
Where such a policy has a scorecard row of any tier, that row's own error and
tier print beside the absence — read from ``ui/preset_validation``, which
already knows them and shares the one ``cached_default_scorecard``
materialisation this module also uses. Nothing here recomputes the scorecard.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from functools import lru_cache
from typing import Any

from fiscal_model.validation.closest_published import (
    ClosestFigure,
    NoPublishedScore,
    no_published_score_for,
    no_published_score_for_page,
)
from fiscal_model.validation.policy_classes import (
    POLICY_CLASS_LABELS,
    POLICY_CLASS_WORDS,
    ROWS_BY_OLDER_METHOD,
    classify_policy,
    classify_policy_object,
    no_tier1_class_reason,
)

#: Minimum distinct reform designs of the same fiscal sign needed for a class error band (planning/lanes/NICHE_C_band_gate.md).
MIN_DISTINCT_DESIGNS = 3

# Map preset categories from PRESET_POLICIES (`_preset_category`) to scorecard
# categories from compute_scorecard. These no longer carry an accuracy claim —
# that moved onto the Tier 1 classes above. They still route the per-category
# **limitations** list and the holdout-availability label, which are facts about
# a category rather than about a model's error.
PRESET_AREA_TO_SCORECARD_CATEGORY: dict[str, str] = {
    "TCJA / Individual": "TCJA",
    "Corporate": "Corporate",
    "Tax Credits": "Credits",
    "Estate Tax": "Estate",
    "Payroll / SS": "Payroll",
    "AMT": "AMT",
    "ACA / Healthcare": "PTC",
    "Tax Expenditures": "Expenditures",
    "Income Tax": "Generic",
    "International Tax": "International",
    "IRS Enforcement": "Enforcement",
    "Drug Pricing": "Pharma",
    "Trade / Tariffs": "Trade",
    "Climate / Energy": "Climate",
    # H12's demoted group (`app_data.ILLUSTRATIVE_GROUP_LABEL`, spelled out
    # here rather than imported so a validation module keeps no dependency on
    # the app's preset data; `tests/test_illustrative_group.py` pins the two
    # equal). `category_for_result` resolves each member to its underlying
    # module category (`Pharma` or `Enforcement`) instead of dumping the
    # entire Generic benchmark list onto it.
    "Illustrative - unfitted reconstructions": "Illustrative",
}


# Map raw PolicyType enum values to scorecard categories. Same standing as the
# map above: limitations and holdout status, never an accuracy figure.
POLICY_TYPE_TO_SCORECARD_CATEGORY: dict[str, str] = {
    "corporate_tax": "Corporate",
    "estate_tax": "Estate",
    "payroll_tax": "Payroll",
    "tax_credit": "Credits",
    "tax_deduction": "Expenditures",
    "capital_gains_tax": "CapitalGains",
    "income_tax": "Generic",
    "excise_tax": "Generic",
    "discretionary_defense": "Generic",
    "discretionary_nondefense": "Generic",
    "mandatory_spending": "Generic",
    "infrastructure": "Generic",
    "social_security": "Payroll",
    "medicare": "Generic",
    "medicaid": "Generic",
    "unemployment": "Generic",
    "snap": "Generic",
    "other_transfer": "Generic",
}


#: Raw ``policy_type`` string -> Tier 1 class, for the one caller that has a
#: type string and no policy object: the bill tracker's LLM-extracted provisions
#: (``ui/tabs/bill_tracker._render_bill_calibration_band``). Deliberately
#: **partial**: a type with no unambiguous Tier 1 class is absent, and absence
#: means no band. ``income_tax`` resolves to the ordinary-rate class because
#: that is what ``DEFAULT_ORDINARY_INCOME_BASE`` gives a policy nobody told
#: otherwise (PR #142); an extractor cannot know a bill's statutory base.
POLICY_TYPE_TO_TIER1_CLASS: dict[str, str] = {
    "corporate_tax": "corporate",
    "payroll_tax": "payroll",
    "social_security": "payroll",
    "capital_gains_tax": "capital_gains",
    "tax_deduction": "tax_expenditure",
    "income_tax": "ordinary_rate_change",
    "discretionary_defense": "discretionary_spending",
    "discretionary_nondefense": "discretionary_spending",
}


#: Caveats every result carries. Empty since the 6 Dec 2026 review: the one
#: sentence that sat here ("holdout labels follow the locked post-2026-05-02
#: regression protocol...") was an audit note, meaningless to a reader, and it
#: opened the Limitations block of every preset page. The protocol is stated in
#: ``holdout.py``.
_ALL_RESULTS_LIMITATIONS: list[str] = []

#: What a preset with no published row of its own says about its module, in
#: place of every other row's ledger notes. Before the 6 Dec 2026 review a preset
#: with no row inherited the ``known_limitations`` of *every* row in its category,
#: so "Comprehensive Drug Reform" printed caveats about the -$500B, -$15B and
#: -$100B targets of three other presets.
_NO_OWN_ROW_LIMITATION = (
    "No published score is on file for this exact policy. How the calculator does "
    "on other policies with published scores is on the Audit page."
)


# ---------------------------------------------------------------------------
# The band
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class EmpiricalBand:
    """One policy class's observed out-of-sample error distribution.

    Every field is a count or a percentage read off the 44 pre-registered Tier 1
    rows. Nothing here is fitted, chosen, or rounded to look tidy.
    """

    policy_class: str
    class_label: str
    n: int
    #: Inner half-width: the class's mean absolute percent error.
    mean_abs_pct_error: float
    #: Carried beside the mean so a reader can see the skew. Not the band.
    median_abs_pct_error: float
    #: Outer half-width: the class's worst row.
    max_abs_pct_error: float
    #: How many of ``n`` fall inside the inner band. Computed, not assumed.
    rows_inside_mean_band: int
    worst_policy_id: str
    policy_ids: tuple[str, ...]
    #: The non-zero ``rate_change`` each of the class's rows scores, signed, as
    #: its benchmark record states it. Empty for a class whose rows are not rate
    #: changes (spending paths, a deduction cap). The band describes reforms of
    #: these sizes and says nothing about one several times larger, or of the
    #: other sign: see :func:`outside_tested_range_reason`.
    tested_rate_changes: tuple[float, ...] = ()
    #: Distinct reform designs among rows whose published score reduces (< 0)
    #: or increases (> 0) the deficit. Used by :func:`band_decision`.
    designs_deficit_reducing: int = 0
    designs_deficit_increasing: int = 0
    #: Distinct designs among the rows that change no tax rate. In a class that
    #: is mostly rate changes, these are the only rows that speak for a reform
    #: that leaves the rates alone.
    designs_without_rate_change: int = 0

    @property
    def is_single_row(self) -> bool:
        """One observation is not a distribution, and the caption must say so."""
        return self.n <= 1

    def inner_dollars(self, point_estimate: float) -> tuple[float, float]:
        half = abs(point_estimate) * (self.mean_abs_pct_error / 100.0)
        return point_estimate - half, point_estimate + half

    def outer_dollars(self, point_estimate: float) -> tuple[float, float]:
        half = abs(point_estimate) * (self.max_abs_pct_error / 100.0)
        return point_estimate - half, point_estimate + half


def _round1(value: float) -> float:
    """One decimal — the resolution ``cold_holdout.py`` reports and docs quote."""
    return round(float(value), 1)


def class_design_summary(rows: Iterable[tuple[str, float]]) -> dict[str, Any]:
    """Count distinct reform designs by fiscal sign for one class's rows.

    Each item in ``rows`` is ``(policy_id, official_10yr_billions)``.
    Negative reduces the deficit; positive increases it. Returns the counts
    and ``band_shown_for`` (signs meeting :data:`MIN_DISTINCT_DESIGNS`).
    """
    from fiscal_model.validation.current_evidence import reform_design

    all_designs: set[str] = set()
    reducing: set[str] = set()
    increasing: set[str] = set()
    for policy_id, official in rows:
        design = reform_design(policy_id)
        all_designs.add(design)
        if official < 0:
            reducing.add(design)
        elif official > 0:
            increasing.add(design)
    n_reducing = len(reducing)
    n_increasing = len(increasing)
    band_shown_for: list[str] = []
    if n_reducing >= MIN_DISTINCT_DESIGNS:
        band_shown_for.append("deficit_reducing")
    if n_increasing >= MIN_DISTINCT_DESIGNS:
        band_shown_for.append("deficit_increasing")
    return {
        "distinct_designs": len(all_designs),
        "designs_deficit_reducing": n_reducing,
        "designs_deficit_increasing": n_increasing,
        "band_shown_for": band_shown_for,
    }


@lru_cache(maxsize=1)
def tier1_class_bands() -> dict[str, EmpiricalBand]:
    """The eight bands, materialised once per process from the live scorecard.

    Reads ``cached_default_scorecard`` — the same one materialisation the
    Validation tab, the API endpoint and ``ui/preset_validation`` share — and
    keeps only the out-of-sample tier, bucketed by
    :func:`~fiscal_model.validation.policy_classes.classify_policy`.
    """
    from fiscal_model.validation import cached_default_scorecard
    from fiscal_model.validation.cbo_scores import KNOWN_SCORES
    from fiscal_model.validation.scorecard import GENERIC_CATEGORY

    summary = cached_default_scorecard()
    buckets: dict[str, list[tuple[float, str, float]]] = {}
    for entry in summary.entries:
        if entry.category != GENERIC_CATEGORY:
            continue
        slug = classify_policy(entry.policy_id)
        if slug not in POLICY_CLASS_LABELS:
            # An unclassified Tier 1 row is a gate failure, not a band. It is
            # dropped here and `cold_holdout.py --max-class-mean-error` is what
            # fails on it, so a ninth class cannot arrive un-gated by way of a
            # silently widened band.
            continue
        buckets.setdefault(slug, []).append(
            (
                _round1(entry.abs_percent_difference),
                entry.policy_id,
                float(entry.official_10yr_billions),
            )
        )

    out: dict[str, EmpiricalBand] = {}
    for slug, rows in buckets.items():
        rows.sort()
        errs = [err for err, _, _ in rows]
        mid = len(errs) // 2
        median = errs[mid] if len(errs) % 2 else (errs[mid - 1] + errs[mid]) / 2
        # Added as cold_holdout.py's class table adds them, so the two agree on
        # every Python version when an average falls on a rounding edge.
        mean = _round1(math.fsum(errs) / len(errs))
        worst = _round1(errs[-1])
        design_info = class_design_summary(
            [(policy_id, official) for _, policy_id, official in rows]
        )
        no_rate_change = class_design_summary(
            (policy_id, official)
            for _, policy_id, official in rows
            if not _rate_change(policy_id, KNOWN_SCORES)
        )
        out[slug] = EmpiricalBand(
            policy_class=slug,
            class_label=POLICY_CLASS_LABELS[slug],
            n=len(errs),
            mean_abs_pct_error=mean,
            median_abs_pct_error=_round1(median),
            max_abs_pct_error=worst,
            rows_inside_mean_band=sum(1 for err in errs if err <= mean),
            worst_policy_id=rows[-1][1],
            policy_ids=tuple(policy_id for _, policy_id, _ in rows),
            tested_rate_changes=_tested_rate_changes(
                [policy_id for _, policy_id, _ in rows], KNOWN_SCORES
            ),
            designs_deficit_reducing=design_info["designs_deficit_reducing"],
            designs_deficit_increasing=design_info["designs_deficit_increasing"],
            designs_without_rate_change=no_rate_change["distinct_designs"],
        )
    return out


def _rate_change(policy_id: str, scores: Any) -> float:
    """The rate change one benchmark row scores, zero when it scores none.

    A surtax with several steps counts with all of them added up, which is what the
    people above its highest threshold pay.
    """
    score = scores.get(policy_id)
    further = getattr(score, "further_surtax_steps", None) or ()
    return float(getattr(score, "rate_change", None) or 0.0) + sum(step[0] for step in further)


def _tested_rate_changes(policy_ids: list[str], scores: Any) -> tuple[float, ...]:
    return tuple(sorted({_rate_change(pid, scores) for pid in policy_ids} - {0.0}))


def reset_confidence_cache() -> None:
    """Clear the memoized band index. Mainly for tests."""
    cache_clear = getattr(tier1_class_bands, "cache_clear", None)
    if cache_clear is not None:
        cache_clear()


def band_for_policy_class(policy_class: str | None) -> EmpiricalBand | None:
    """The band for one Tier 1 class slug, or ``None``."""
    if not policy_class:
        return None
    try:
        return tier1_class_bands().get(policy_class)
    except Exception:  # pragma: no cover — a scorecard failure must not render
        return None


def band_for_policy_type(policy_type: str | None) -> EmpiricalBand | None:
    """The band implied by a raw ``policy_type`` string, or ``None``.

    A lookup by type label alone, with no policy object and so no check of the
    reform's size or sign. **Not for the bill tracker**: a band there would put
    the scoring engine's error on a number whose main uncertainty is the
    automated reading of the bill, which no row measures
    (:func:`band_for_bill_reading`).
    """
    if not policy_type:
        return None
    return band_for_policy_class(POLICY_TYPE_TO_TIER1_CLASS.get(policy_type))


def band_for_bill_reading(policy_type: str | None) -> None:
    """A bill-tracker reading carries no band, whatever its provision type.

    The class bands measure the scoring engine on reforms a person specified.
    A tracker figure is the engine applied to a language model's reading of
    bill text, and the reading is the larger and unmeasured source of error:
    on the night of the 23 Nov 2026 review it put a clergy housing bill at
    -$14.2 trillion. Returning ``None`` here, rather than deleting the call,
    keeps the decision in one named place.
    """
    return None


def _points(rate: float) -> str:
    size = f"{abs(rate) * 100:g}"
    return f"{size} point" if size == "1" else f"{size} points"


def _checks_that(band: EmpiricalBand, verb: str) -> str:
    """How a reason opens: "the 4 option checks on corporate rate changes test".

    "Option checks" is the website's name for the pre-registered rows
    (``web/lib/tiers.ts``), and ``verb`` is the plural form.
    """
    words = POLICY_CLASS_WORDS.get(band.policy_class, band.class_label)
    if band.is_single_row:
        return f"the one option check on {words} {verb}s"
    return f"the {band.n} option checks on {words} {verb}"


@dataclass(frozen=True)
class BandDecision:
    """Outcome of the single class-band eligibility gate."""

    band: EmpiricalBand | None
    reason_code: str | None
    reason: str
    policy_class: str | None
    class_label: str | None
    class_rows: int
    class_designs: int


def _outside_tested_range(
    policy: Any, band: EmpiricalBand | None = None
) -> tuple[str, str] | None:
    """Return ``(reason_code, reason)`` if ``policy`` is outside tested rate changes."""
    if band is None:
        band = band_for_policy_class(classify_policy_object(policy))
    if band is None or not band.tested_rate_changes:
        return None
    rate = getattr(policy, "rate_change", None)
    if not isinstance(rate, (int, float)) or isinstance(rate, bool) or not rate:
        return None
    rate += sum(step.rate_change for step in getattr(policy, "further_steps", ()))
    same_sign = [t for t in band.tested_rate_changes if (t > 0) == (rate > 0)]
    if not same_sign:
        missing, this = ("cut", "a cut") if rate < 0 else ("increase", "an increase")
        return (
            "untested_sign",
            f"{_checks_that(band, 'include')} no rate {missing}, and this one is {this}",
        )
    limit = max(abs(t) for t in same_sign)
    if abs(rate) > limit + 1e-9:
        return (
            "step_size_out_of_range",
            f"{_checks_that(band, 'test')} changes of up to {_points(limit)}, and this "
            f"one is {_points(rate)}",
        )
    return None


def outside_tested_range_reason(policy: Any) -> str | None:
    """Why a policy's class band does not apply to it, or ``None`` if it does.

    A class band is the error on that class's option checks, and those
    rows are small rate rises: the four corporate rows are each +1 point. A
    reform of the other sign, or larger than the largest row, is outside what
    the rows test. The corporate preset at 15% misses its published score by
    far more than the four +1-point rows miss theirs, which is the case this
    rule exists for (outside review, 23 Nov 2026).

    Only a policy carrying a plain non-zero ``rate_change`` is checked, against
    the rows of its own class that do too. A surtax with several steps is as large
    as all of them together. No threshold is chosen here: the range is the rows' own.
    """
    result = _outside_tested_range(policy)
    return None if result is None else result[1]


def _design_count_for_sign(
    band: EmpiricalBand, point_estimate: float | None
) -> int:
    if point_estimate is None or point_estimate == 0:
        return max(band.designs_deficit_reducing, band.designs_deficit_increasing)
    if point_estimate < 0:
        return band.designs_deficit_reducing
    return band.designs_deficit_increasing


def _too_few_without_a_rate_change(policy: Any, band: EmpiricalBand) -> str | None:
    """Why a class of rate changes gives no range to a reform that makes none.

    The capital gains rows are mostly rate changes, and one taxes gains at death.
    Their average miss says little about a tax on gains at death.
    """
    if getattr(policy, "rate_change", None) or getattr(policy, "new_rate", None) is not None:
        return None
    count = band.designs_without_rate_change
    if not band.tested_rate_changes or count >= MIN_DISTINCT_DESIGNS:
        return None
    designs = f"{count or 'no'} design that, like this one, changes"
    if count > 1:
        designs = f"{count} designs that, like this one, change"
    return (
        f"{_checks_that(band, 'include')} {designs} no tax rate, and I show a range "
        f"only when there are at least {MIN_DISTINCT_DESIGNS}"
    )


def band_decision(
    policy: Any, point_estimate: float | None = None
) -> BandDecision:
    """Single gate deciding whether ``policy`` may show a class error band."""
    older = band_for_policy_class(ROWS_BY_OLDER_METHOD.get(type(policy).__name__))
    if older is not None:
        return BandDecision(
            band=None,
            reason_code="too_few_designs",
            reason=f"{_checks_that(older, 'use')} an older method than this score",
            policy_class=older.policy_class,
            class_label=older.class_label,
            class_rows=older.n,
            class_designs=0,
        )

    slug = classify_policy_object(policy)
    band = band_for_policy_class(slug)
    if slug is None or band is None:
        return BandDecision(
            band=None,
            reason_code="no_class_rows",
            reason=no_tier1_class_reason(policy),
            policy_class=None,
            class_label=None,
            class_rows=0,
            class_designs=0,
        )

    design_count = _design_count_for_sign(band, point_estimate)

    outside = _outside_tested_range(policy, band)
    if outside is not None:
        code, reason = outside
        return BandDecision(
            band=None,
            reason_code=code,
            reason=reason,
            policy_class=band.policy_class,
            class_label=band.class_label,
            class_rows=band.n,
            class_designs=design_count,
        )

    if point_estimate is not None and point_estimate != 0 and design_count == 0:
        missing = "increases" if point_estimate > 0 else "reduces"
        return BandDecision(
            band=None,
            reason_code="untested_sign",
            reason=(
                f"{_checks_that(band, 'include')} no policy that {missing} the deficit, "
                "and this one does"
            ),
            policy_class=band.policy_class,
            class_label=band.class_label,
            class_rows=band.n,
            class_designs=0,
        )

    if design_count < MIN_DISTINCT_DESIGNS:
        designs = "distinct design" if design_count == 1 else "distinct designs"
        return BandDecision(
            band=None,
            reason_code="too_few_designs",
            reason=(
                f"{_checks_that(band, 'cover')} {design_count} {designs}, and I show a "
                f"range only when there are at least {MIN_DISTINCT_DESIGNS}"
            ),
            policy_class=band.policy_class,
            class_label=band.class_label,
            class_rows=band.n,
            class_designs=design_count,
        )

    too_few = _too_few_without_a_rate_change(policy, band)
    if too_few is not None:
        return BandDecision(
            band=None,
            reason_code="too_few_designs",
            reason=too_few,
            policy_class=band.policy_class,
            class_label=band.class_label,
            class_rows=band.n,
            class_designs=band.designs_without_rate_change,
        )

    return BandDecision(
        band=band,
        reason_code=None,
        reason="",
        policy_class=band.policy_class,
        class_label=band.class_label,
        class_rows=band.n,
        class_designs=design_count,
    )


def band_for_policy(policy: Any) -> EmpiricalBand | None:
    """The band for a live policy object, or ``None``.

    Applies the same gate as :func:`band_decision` without a point estimate
    (checking class rows, tested rate range, and :data:`MIN_DISTINCT_DESIGNS`
    against the larger design count).
    """
    return band_decision(policy, point_estimate=None).band


def _signed_billions(value: float) -> str:
    """``-$348.5B`` / ``+$12.0B``: the sign before the dollar, as the UI prints it.

    Plain text on purpose — the API and the Ask assistant return this sentence
    verbatim, so it carries no markdown escape. The UI renders it inside an HTML
    block, which the math parser does not tokenize. Digits are Python's own
    ``{:+,.1f}`` with only the sign moved (``fiscal_model.ui.formatting``'s rule,
    restated here so the validation layer does not import the UI).
    """
    text = f"{value:+,.1f}"
    return f"{text[0]}${text[1:]}B"


def _where_a_range_comes_from() -> str:
    """The sentence under every "No error range" note: what would have made one."""
    from fiscal_model.validation.preregistered import live_cases

    return (
        f"A range comes from how far the calculator has missed on {len(live_cases())} "
        "option checks, which are standard CBO, JCT and Treasury options with published "
        "scores that it was never tuned to."
    )


def format_band_caption(
    band: EmpiricalBand | None,
    *,
    point_estimate: float | None = None,
    reason: str = "",
) -> str:
    """What the error range is, or why there is none, for a reader.

    Never a "validated within X%" claim: a miss is always attached to its kind of
    policy, to how many checks it comes from, and to what those checks are.
    """
    if band is None:
        return f"No error range: {reason}. {_where_a_range_comes_from()}"

    words = POLICY_CLASS_WORDS.get(band.policy_class, band.class_label)
    mean, worst = f"{band.mean_abs_pct_error:.1f}%", f"{band.max_abs_pct_error:.1f}%"
    if band.is_single_row:
        head = (
            f"The one option check on {words} misses its published score by {mean}, and "
            "a single check says little about others."
        )
    else:
        inside = band.rows_inside_mean_band
        head = (
            f"The {band.n} option checks on {words} miss their published scores by {mean} "
            f"on average (median {band.median_abs_pct_error:.1f}%) and by {worst} at worst; "
            f"{inside} of the {band.n} {'misses' if inside == 1 else 'miss'} by no more than "
            "the average."
        )

    if point_estimate is not None:
        low, high = band.inner_dollars(point_estimate)
        outer_low, outer_high = band.outer_dollars(point_estimate)
        head += f" On this figure that is {_signed_billions(low)} to {_signed_billions(high)}"
        if band.max_abs_pct_error > band.mean_abs_pct_error:
            head += (
                f" at the average miss, and {_signed_billions(outer_low)} to "
                f"{_signed_billions(outer_high)} at the worst."
            )
        else:
            # One check, or a class whose worst check is its mean. Printing the
            # same interval twice under two labels would read as two findings.
            head += "."

    return head + (
        " Option checks are standard CBO, JCT and Treasury options that the calculator "
        "was never tuned to. The range shows how far it has missed on policies of this "
        "kind, and it is not a confidence interval."
    )


# ---------------------------------------------------------------------------
# Per-category facts that are not accuracy claims
# ---------------------------------------------------------------------------


_POLICY_CLASS_LIMITATIONS: dict[str, list[str]] = {
    "ordinary_rate_change": [
        "Thresholds are statutory taxable-income boundaries applied to IRS SOI AGI size classes; real bracket creep is not modeled.",
        "Behavioral response uses a static Elasticity of Taxable Income (ETI) formula without income-shifting or multi-year timing lags.",
    ],
    "agi_inclusive_surtax": [
        "Applies to IRS SOI AGI above the stated threshold; unindexed nominal thresholds grow implicitly with the projected base.",
        "Behavioral response uses a static Elasticity of Taxable Income (ETI) formula without multi-year timing lags.",
    ],
    "capital_gains": [
        "Capital-gains realizations are sensitive to lock-in effects and enactment-year timing; the module does not model fiscal-year receipts lags.",
    ],
    "corporate": [
        "Corporate rate changes are priced on CBO's corporate receipts path converted to a statutory base with a calibrated marginal credit-absorption factor.",
        "Corporate Alternative Minimum Tax (CAMT) interactions and firm-level carryforward constraints are not modeled separately.",
    ],
    "payroll": [
        "Payroll estimates grow covered earnings with CBO's wage path and model compensation shifting with a single ETI parameter.",
    ],
    "tax_expenditure": [
        "Tax expenditure estimates rely on aggregate IRS SOI / JCT expenditure bases rather than return-level itemization transitions.",
    ],
    "discretionary_spending": [
        "Discretionary outlay paths apply account-class spend-out profiles rather than program-specific obligation schedules.",
    ],
    "enacted_law_spending": [
        "Mandatory and enacted-law spending paths rely on simplified growth and spend-out assumptions rather than program-level microsimulation.",
    ],
}

_POLICY_CLASS_NAME_TO_CATEGORY: dict[str, str] = {
    "TariffPolicy": "Trade",
    "ClimateEnergyPolicy": "Climate",
    "InternationalTaxPolicy": "International",
    "ForeignIncomePolicy": "International",
    "DrugPricingPolicy": "Pharma",
    "IRSEnforcementPolicy": "Enforcement",
    "IncomeSurtaxPolicy": "Surtaxes",
    "IncomeTaxLimitPolicy": "Tax Limits",
    "KeepYourPayPolicy": "Standard Deduction",
    "CorporateTaxPolicy": "Corporate",
    "BonusDepreciationPolicy": "Depreciation",
    "TCJAExtensionPolicy": "TCJA",
    "TaxCreditPolicy": "Credits",
    "MonthlyChildCreditPolicy": "Credits",
    "EstateTaxPolicy": "Estate",
    "PayrollTaxPolicy": "Payroll",
    "AMTPolicy": "AMT",
    "PremiumTaxCreditPolicy": "PTC",
    "TaxExpenditurePolicy": "Expenditures",
    "EmployerHealthLimitPolicy": "Expenditures",
    "TemporaryDeductionPolicy": "Deductions",
    "SocialSecurityBenefitPolicy": "Social Security",
    "CapitalGainsPolicy": "CapitalGains",
    "CapitalGainsTaxPolicy": "CapitalGains",
}


def _sanitize_limitation(text: str) -> str | None:
    """Strip internal repo/engineering references from a limitation string.

    Scorecard ``known_limitations`` entries double as provenance notes in the
    validation ledger and often mention internal PR numbers, review waves,
    planning-lane files, or benchmark revision IDs. Those belong in the repo
    audit trail, not on public preset pages.
    """
    import re

    cleaned = text.strip()
    if not cleaned:
        return None

    # Drop whole sentences that are purely internal engineering / revision notes.
    internal_sentence_re = re.compile(
        r"\b(?:PR\s*#\d+|Wave\s+[0-9A-Z]+|lane\s+[A-Za-z0-9_-]+|"
        r"planning/[A-Za-z0-9_./-]+|scripts/[A-Za-z0-9_./-]+|tests/[A-Za-z0-9_./-]+|"
        r"loo\.py|owner Decision \d+|registered regression|Phase [A-Z])\b",
        re.IGNORECASE,
    )
    code_sentence_re = re.compile(
        r"`|\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b|\b[a-z][a-z0-9]*(?:_[a-z0-9]+){1,}\b|"
        r"\bmoved\s+-?\$?[0-9.]+[%B]?\s+(?:to|->|\u2192)|\u2192|->|"
        r"\bprovenance pass\b|\bscorecard\b|\bthe row\b|\bthis row\b|\bthe module's\b|\bthe ledger\b",
        re.IGNORECASE,
    )
    # Split on sentence boundaries (keeping decimal numbers intact).
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z(])", cleaned)
    kept: list[str] = []
    for sentence in sentences:
        if internal_sentence_re.search(sentence):
            continue
        # Remove inline revision-ID parentheticals like `(foo.v1 -> .v2)`.
        s = re.sub(r"\s*\([^()]*\.v\d+[^()]*\)", "", sentence)
        # Code identifiers (backticked names, CONSTANT_NAMES, snake_case ids) and
        # the row's own movement history ("moved 12.0% to 9.2%", "a -> b")
        # are ledger notes, not reader-facing caveats (6 Dec 2026 review 1.2).
        if code_sentence_re.search(sentence):
            continue
        # Remove leading rating labels like "Poor: " that only make sense in a scorecard table.
        s = re.sub(r"^(?:Poor|Fair|Acceptable|Good|Excellent)\b[,:]?\s*(?:and\s+[a-z ]+?:\s*)?", "", s)
        # Markdown emphasis does not render in a list item.
        s = re.sub(r"\*{1,2}([^*]+)\*{1,2}", r"\1", s)
        s = re.sub(r"\s{2,}", " ", s).strip()
        if s:
            kept.append(s)

    if not kept:
        return None
    result = " ".join(kept)
    if result and result[0].islower():
        result = result[0].upper() + result[1:]
    return result


def _category_for_preset_area(area: str | None) -> str:
    if not area:
        return "Generic"
    return PRESET_AREA_TO_SCORECARD_CATEGORY.get(area, "Generic")


def _category_for_policy_type(policy_type: str | None) -> str:
    if not policy_type:
        return "Generic"
    return POLICY_TYPE_TO_SCORECARD_CATEGORY.get(policy_type, "Generic")


def _category_for_preset_dict(preset: dict[str, Any], area_category: str) -> str:
    """Resolve an illustrative preset to its underlying module category."""
    if area_category != "Illustrative":
        return area_category
    if preset.get("is_pharma"):
        return "Pharma"
    if preset.get("is_enforcement"):
        return "Enforcement"
    if preset.get("is_trade"):
        return "Trade"
    if preset.get("is_climate"):
        return "Climate"
    if preset.get("is_international"):
        return "International"
    return area_category


def category_for_result(
    *, policy_name: str | None = None, policy: Any = None
) -> str:
    """Scorecard category for a run — for limitations and holdout status only."""
    if policy_name:
        try:
            from fiscal_model.app_data import PRESET_POLICIES
            from fiscal_model.ui.policy_input_presets import _preset_category

            preset = PRESET_POLICIES.get(policy_name)
            if preset is not None:
                area_cat = _category_for_preset_area(_preset_category(preset))
                return _category_for_preset_dict(preset, area_cat)
        except Exception:
            # Preset lookup is best-effort; fall through to policy class / type.
            pass
    if policy is not None:
        cls_cat = _POLICY_CLASS_NAME_TO_CATEGORY.get(type(policy).__name__)
        if cls_cat:
            return cls_cat
        raw = getattr(getattr(policy, "policy_type", None), "value", None)
        if raw:
            return _category_for_policy_type(raw)
    return "Generic"


def _category_entry_limitations(
    category: str,
    *,
    own_policy_id: str | None = None,
    policy_class: str | None = None,
) -> list[str]:
    """Collect user-facing limitations for a policy or its category.

    When ``own_policy_id`` matches a scorecard entry, only that entry's
    limitations are surfaced (preventing unrelated policies in the same
    category from leaking onto a preset page). Generic runs without a matching
    row use concise class-level caveats instead of concatenating all 44
    out-of-sample rows.
    """
    try:
        from fiscal_model.validation import cached_default_scorecard

        summary = cached_default_scorecard()
    except Exception:
        summary = None

    limitations: list[str] = []

    seen: set[str] = set()

    def _add(raw_items: list[str]) -> None:
        for raw in raw_items:
            cleaned = _sanitize_limitation(raw)
            if not cleaned:
                continue
            # Two ledger notes that say the same thing in nearly the same words
            # (the corporate page printed the Green Book GILTI note twice).
            key = re.sub(r"[^a-z0-9]+", " ", cleaned.lower())[:90]
            if key in seen:
                continue
            seen.add(key)
            limitations.append(cleaned)

    if summary is not None and own_policy_id:
        for entry in summary.entries:
            if entry.policy_id == own_policy_id:
                _add(list(entry.known_limitations))
                break
        if limitations:
            return limitations

    if category == "Generic":
        if policy_class and policy_class in _POLICY_CLASS_LIMITATIONS:
            return list(_POLICY_CLASS_LIMITATIONS[policy_class])
        return list(_POLICY_CLASS_LIMITATIONS["ordinary_rate_change"])

    # A preset with no row of its own does not inherit its neighbours' notes.
    return [_NO_OWN_ROW_LIMITATION]


def _category_holdout_status(category: str) -> str:
    """Return category-level holdout availability."""
    try:
        from fiscal_model.validation import cached_default_scorecard
        from fiscal_model.validation.holdout import category_holdout_status

        summary = cached_default_scorecard()
    except Exception:
        return "unknown"

    return category_holdout_status(category, list(summary.entries))


# ---------------------------------------------------------------------------
# This policy's own scorecard row, beside the class band
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OwnRow:
    """The scorecard row for the policy being scored, and which tier it sits in.

    Read from ``ui/preset_validation.get_validation_badge`` rather than
    recomputed: it already resolves a preset label *or* a stable id to a row,
    already knows the tier, and already shares the single cached scorecard.
    """

    policy_id: str
    tier: str
    tier_label: str
    abs_pct_error: float
    official_billions: float
    caption: str
    #: The model's figure on the scorecard row, which is set up to answer the
    #: published estimate's question. It can differ from the figure a page
    #: shows (e.g. FY2025-2034 vs the page's FY2026-2035), and
    #: ``abs_pct_error`` is measured against this one, not the page's.
    model_billions: float | None = None
    #: The budget window the published figure covers, as transcribed in
    #: ``benchmark_sources``; ``None`` where no transcription records one.
    window: str | None = None
    #: The ten years ``model_billions`` was run on. Most rows run on the
    #: published figure's own years and some do not, so a surface compares this
    #: with ``window`` before it says the two match.
    scored_window: str | None = None
    #: The CBO projection ``model_billions`` starts from, such as
    #: ``"February 2026"``. The page's own figure can be on a newer one.
    scored_baseline: str | None = None
    #: How the policy behind the published figure differs from the one scored,
    #: as the source record words it; ``None`` where it records no difference.
    #: A surface that says the check ran on the published terms reads it first.
    scope_differs: str | None = None
    #: Both ends of the published figure, smaller effect first, where its source
    #: prints a range and no single one. ``official_billions`` is then one end.
    range_billions: tuple[float, float] | None = None


def _published_terms(
    policy_id: str,
) -> tuple[str | None, tuple[float, float] | None, str | None]:
    """The published figure's window, its range, and how its policy differs.

    Each is ``None`` where the source record does not give one.
    """
    try:
        from fiscal_model.validation.benchmark_sources import source_for

        source = source_for(policy_id)
    except Exception:  # pragma: no cover — defensive
        return None, None, None
    if source is None:
        return None, None, None
    return (
        (source.window or "").strip() or None,
        source.published_range,
        source.scope_differs.strip() or None,
    )


def own_row_for(policy_name: str | None) -> OwnRow | None:
    """The scorecard row this preset prints against, or ``None``.

    ``None`` as well when nobody published the figure the row compares with. The
    page then gives the reason and the closest published figures instead
    (:func:`no_published_score`), and the row stays on ``/audit``.
    """
    if not policy_name:
        return None
    try:
        from fiscal_model.ui.preset_validation import get_validation_badge

        badge = get_validation_badge(policy_name)
    except Exception:  # pragma: no cover — defensive
        return None
    if not badge or not badge["target_is_published"]:
        return None
    tier = str(badge.get("tier", ""))
    tier_label = str(badge.get("tier_label", ""))
    caption = str(badge.get("caption", ""))
    if tier == "out_of_sample":
        tier_label = "Pre-registered prediction"
        if caption.startswith("Out-of-sample prediction"):
            caption = "Pre-registered prediction" + caption[len("Out-of-sample prediction"):]
    policy_id = str(badge.get("policy_id", ""))
    window, range_billions, scope_differs = _published_terms(policy_id)
    return OwnRow(
        policy_id=policy_id,
        tier=tier,
        tier_label=tier_label,
        abs_pct_error=float(badge.get("abs_pct", 0.0) or 0.0),
        official_billions=float(badge.get("official", 0.0) or 0.0),
        caption=caption,
        model_billions=None if badge.get("model") is None else float(badge["model"]),
        window=window,
        scored_window=badge.get("scored_window"),
        scored_baseline=badge.get("scored_baseline"),
        scope_differs=scope_differs,
        range_billions=range_billions,
    )


def no_published_score(policy_name: str | None) -> NoPublishedScore | None:
    """Why this preset has no published score, when a search found none."""
    from fiscal_model.preset_ids import preset_id_for_token
    from fiscal_model.ui.preset_validation import PRESET_ID_TO_SCORECARD_ID

    preset_id = preset_id_for_token(policy_name) or ""
    row_id = PRESET_ID_TO_SCORECARD_ID.get(preset_id)
    return no_published_score_for_page(preset_id) if row_id is None else no_published_score_for(row_id)


# ---------------------------------------------------------------------------
# The object every surface renders from
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ResultCredibility:
    """Machine-readable accuracy note for one scoring result."""

    category: str
    evidence_type: str
    policy_class: str | None
    class_label: str | None
    n_tier1_rows: int
    mean_abs_pct_error: float | None
    median_abs_pct_error: float | None
    max_abs_pct_error: float | None
    rows_inside_mean_band: int | None
    #: Inner band in dollars. Kept under the names the API has always used.
    uncertainty_low: float | None
    uncertainty_high: float | None
    #: Outer band in dollars — the class's worst observed row.
    outer_low: float | None
    outer_high: float | None
    no_band_reason: str
    own_row_policy_id: str | None
    own_row_tier: str | None
    own_row_tier_label: str | None
    own_row_abs_pct_error: float | None
    own_row_official_billions: float | None
    own_row_caption: str
    own_row_model_billions: float | None
    #: The window of the published figure in ``own_row_official_billions``,
    #: which can differ from the window the page's own figure is on.
    own_row_window: str | None
    #: The window ``own_row_model_billions`` was run on, which can differ from
    #: both.
    own_row_scored_window: str | None
    #: The CBO projection ``own_row_model_billions`` starts from, such as
    #: ``"February 2026"``.
    own_row_scored_baseline: str | None
    #: How the policy behind ``own_row_official_billions`` differs from the one
    #: scored, in the source record's words; ``None`` where it records none.
    own_row_scope_differs: str | None
    holdout_status: str
    limitations: list[str]
    caption: str
    band_eligible: bool = False
    no_band_reason_code: str | None = None
    withheld_class: str | None = None
    withheld_class_label: str | None = None
    withheld_class_rows: int = 0
    withheld_class_designs: int = 0
    #: Set only where the preset's row has a figure that nobody published: one
    #: sentence on why, and the published figures closest to it.
    no_score_reason: str | None = None
    closest_published: tuple[ClosestFigure, ...] = ()
    #: Set only where the published figure is a range: both ends, smaller effect
    #: first. ``own_row_official_billions`` is then the end the row compares with.
    own_row_range_billions: tuple[float, float] | None = None


def _curated_limitations(policy_name: str | None) -> list[str] | None:
    """The preset's reader-facing limitations (``public_limitations``), if it is a preset."""
    if not policy_name:
        return None
    try:
        from fiscal_model.preset_ids import preset_id_for_token
        from fiscal_model.validation.public_limitations import public_limitations_for

        return public_limitations_for(preset_id_for_token(policy_name))
    except Exception:  # pragma: no cover — defensive
        return None


def get_credibility_for_result(
    *,
    point_estimate: float,
    policy_name: str | None = None,
    policy: Any = None,
) -> ResultCredibility | None:
    """Build the accuracy note for one scoring result.

    Always returns an object for a scored policy: the absence of a band is
    itself the finding and has to reach the surface, which is why this no longer
    returns ``None`` when a category lookup fails.
    """
    if policy is None and not policy_name:
        return None

    decision = band_decision(policy, point_estimate)
    band = decision.band
    reason = decision.reason
    reason_code = decision.reason_code
    category = category_for_result(policy_name=policy_name, policy=policy)
    own = own_row_for(policy_name)
    unscored = no_published_score(policy_name)

    curated = _curated_limitations(policy_name)
    limitations = list(_ALL_RESULTS_LIMITATIONS)
    if curated is not None:
        # A preset page prints its own reader-facing notes, not the ledger.
        limitations.extend(curated)
    elif reason_code == "too_few_designs":
        limitations.append(
            "The option checks on this kind of policy cover too few distinct designs to "
            "describe it, so accuracy on this one has not been measured."
        )
    elif reason_code in ("untested_sign", "step_size_out_of_range"):
        limitations.append(
            "The option checks on this kind of policy test smaller changes or changes in "
            "the other direction, so accuracy on this one has not been measured."
        )
    elif band is None:
        limitations.append(
            "None of the option checks is on this kind of policy, so accuracy on this one "
            "has not been measured."
        )
    if curated is None:
        for limitation in _category_entry_limitations(
            category,
            own_policy_id=None if own is None else own.policy_id,
            policy_class=decision.policy_class,
        ):
            if limitation not in limitations:
                limitations.append(limitation)

    if band is None:
        inner = outer = (None, None)
    else:
        inner = band.inner_dollars(point_estimate)
        outer = band.outer_dollars(point_estimate)

    withheld = band is None and decision.policy_class is not None

    return ResultCredibility(
        category=category,
        evidence_type=(
            "out_of_sample_class_distribution"
            if band is not None
            else "no_out_of_sample_benchmark"
        ),
        policy_class=None if band is None else band.policy_class,
        class_label=None if band is None else band.class_label,
        n_tier1_rows=0 if band is None else band.n,
        mean_abs_pct_error=None if band is None else band.mean_abs_pct_error,
        median_abs_pct_error=None if band is None else band.median_abs_pct_error,
        max_abs_pct_error=None if band is None else band.max_abs_pct_error,
        rows_inside_mean_band=None if band is None else band.rows_inside_mean_band,
        uncertainty_low=inner[0],
        uncertainty_high=inner[1],
        outer_low=outer[0],
        outer_high=outer[1],
        no_band_reason=reason,
        own_row_policy_id=None if own is None else own.policy_id,
        own_row_tier=None if own is None else own.tier,
        own_row_tier_label=None if own is None else own.tier_label,
        own_row_abs_pct_error=None if own is None else own.abs_pct_error,
        own_row_official_billions=None if own is None else own.official_billions,
        own_row_caption="" if own is None else own.caption,
        own_row_model_billions=None if own is None else own.model_billions,
        own_row_window=None if own is None else own.window,
        own_row_scored_window=None if own is None else own.scored_window,
        own_row_scored_baseline=None if own is None else own.scored_baseline,
        own_row_scope_differs=None if own is None else own.scope_differs,
        holdout_status=_category_holdout_status(category),
        limitations=limitations,
        caption=format_band_caption(
            band,
            point_estimate=point_estimate,
            reason=reason,
        ),
        band_eligible=band is not None,
        no_band_reason_code=reason_code,
        withheld_class=decision.policy_class if withheld else None,
        withheld_class_label=decision.class_label if withheld else None,
        withheld_class_rows=decision.class_rows if withheld else 0,
        withheld_class_designs=decision.class_designs if withheld else 0,
        no_score_reason=None if unscored is None else unscored.reason,
        closest_published=() if unscored is None else unscored.closest,
        own_row_range_billions=None if own is None else own.range_billions,
    )


def credibility_to_dict(credibility: ResultCredibility | None) -> dict[str, Any] | None:
    """Serialize credibility metadata for API responses."""
    if credibility is None:
        return None
    return asdict(credibility)


__all__ = [
    "MIN_DISTINCT_DESIGNS",
    "POLICY_TYPE_TO_SCORECARD_CATEGORY",
    "POLICY_TYPE_TO_TIER1_CLASS",
    "PRESET_AREA_TO_SCORECARD_CATEGORY",
    "BandDecision",
    "EmpiricalBand",
    "OwnRow",
    "ResultCredibility",
    "band_decision",
    "band_for_bill_reading",
    "band_for_policy",
    "band_for_policy_class",
    "band_for_policy_type",
    "category_for_result",
    "class_design_summary",
    "credibility_to_dict",
    "format_band_caption",
    "get_credibility_for_result",
    "no_published_score",
    "outside_tested_range_reason",
    "own_row_for",
    "reset_confidence_cache",
    "tier1_class_bands",
]
