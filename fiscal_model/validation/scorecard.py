"""
Consolidated revenue-level validation scorecard.

Aggregates every category of validation runner (specialized TCJA, corporate,
credits, estate, payroll, AMT, PTC, capital gains, tax expenditures, the five
sectoral modules, plus the generic fallback) into one scorecard with summary
statistics. Powers the ``/validation/scorecard`` API endpoint, whose exported
answer the website's Audit page and the Streamlit Validation tab show.

Each entry also carries a ``provenance`` label (:mod:`.provenance`) recording
what kind of source the *target* came from — a table row, a rounded summary,
or a model estimate with no published score behind it at all. The headline
count takes in only the rows whose figure a document prints for the policy
(:mod:`.published_figures`); the others are kept and labelled.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, field, fields
from functools import cache, lru_cache
from typing import Any, NamedTuple

from ..edition import edition_label
from .benchmark_sources import BenchmarkSource, source_for
from .core import ValidationResult, validate_all
from .provenance import (
    LINE_ITEM_DIFFERS,
    MODEL_ESTIMATE,
    PROVENANCE_LEVELS,
    classify_provenance,
)
from .published_figures import target_is_published
from .scenarios import (
    AMT_VALIDATION_SCENARIOS_COMPARE,
    CAPITAL_GAINS_VALIDATION_SCENARIOS,
    CORPORATE_VALIDATION_SCENARIOS,
    ESTATE_TAX_VALIDATION_SCENARIOS,
    PAYROLL_TAX_VALIDATION_SCENARIOS,
    PTC_VALIDATION_SCENARIOS_COMPARE,
    TAX_CREDIT_VALIDATION_SCENARIOS,
    TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE,
    TCJA_VALIDATION_SCENARIOS,
)
from .specialized import (
    validate_all_amt,
    validate_all_buyback_tax,
    validate_all_capital_gains,
    validate_all_climate,
    validate_all_corporate,
    validate_all_credits,
    validate_all_deductions,
    validate_all_enforcement,
    validate_all_estate,
    validate_all_expenditures,
    validate_all_international,
    validate_all_payroll,
    validate_all_pharma,
    validate_all_ptc,
    validate_all_social_security,
    validate_all_standard_deduction,
    validate_all_surtaxes,
    validate_all_tax_limits,
    validate_all_tcja,
    validate_all_trade,
)
from .specialized_pl119_21 import mapped_line_items, validate_all_pl119_21
from .specialized_sectoral import SECTORAL_SCENARIO_REGISTRIES
from .target_revisions import (
    live_target_for,
    retired_target_for,
    superseded_targets_for,
)

#: The out-of-sample tier's category name. Everything else is the calibrated
#: tier — the split the readiness gate and the API summary both key on.
GENERIC_CATEGORY = "Generic"

#: What each row missed by, in percent, on the day it stopped counting as a test.
#: The reports print the real-policy tier a second time with these rows put back at
#: these errors, so a reader can see how much of a change is rows leaving the tier.
#:
#: They are from 24 December 2026. Their amounts had been set by hand to reach an
#: existing figure for the policy, since replaced by another one
#: (``planning/lanes/REVIEW_older_figures.md``). A row that is worked out again is a test
#: again and leaves this list: seven on the 2017 tax law on 28 December
#: (``planning/lanes/REVIEW_law_of_2017_from_returns.md``), the limit on gifts to
#: charity on 1 January 2027 (``planning/lanes/REVIEW_gift_limit.md``) and the clean-energy
#: credits on 2 January (``planning/lanes/REVIEW_clean_energy_credits.md``).
ERROR_WHEN_LAST_TESTED: dict[str, float] = {
    "extend_enhanced_ptc": 4.498,
    "biden_gilti_reform": 38.415,
    "biden_full_international": 44.051,
}

#: What each row missed by, in percent, on the day it was withdrawn: the two drug
#: rows on 11 September 2026 (``planning/lanes/LEDGER_decisions_3_4.md``), the one
#: that repeats an option check on 28 December
#: (``planning/lanes/REVIEW_comparison_years.md``). The reports put these back for
#: the same reason. A withdrawn row is still scored, so its live gap moves whenever
#: its module does, and only this one says how much of the tier's average left with
#: it.
ERROR_WHEN_WITHDRAWN: dict[str, float] = {
    "expand_drug_negotiation": 93.301,
    "international_reference_pricing": 701.047,
    "cbo_2pp_all_brackets": 16.857,
}

# Order matters — specialized runners first (they produce calibrated results
# for the published presets), generic last (raw-parameter auto-population for
# remaining KNOWN_SCORES targets, where larger drift is expected).
#
# The five sectoral runners (International .. Climate) were added in Phase E,
# plan §5.3: those modules ship in the app with presets that carry an official
# number, and the scorecard previously ignored every one of them.
DEFAULT_RUNNERS: dict[str, Callable[..., list[ValidationResult]]] = {
    "TCJA": validate_all_tcja,
    "Corporate": validate_all_corporate,
    "Credits": validate_all_credits,
    "Estate": validate_all_estate,
    "Payroll": validate_all_payroll,
    "AMT": validate_all_amt,
    "PTC": validate_all_ptc,
    "CapitalGains": validate_all_capital_gains,
    "Expenditures": validate_all_expenditures,
    "International": validate_all_international,
    "Trade": validate_all_trade,
    "Pharma": validate_all_pharma,
    "Enforcement": validate_all_enforcement,
    "Climate": validate_all_climate,
    # Lane BL1: P.L. 119-21's temporary deductions kept after 2028, priced from
    # Treasury's filing-season counts and scored against CBO 61466.
    "Deductions": validate_all_deductions,
    # Lane BL2: OCACT's paths in dollars, scored against CBO's 2024 options.
    "Social Security": validate_all_social_security,
    # The surtax of the Millionaires Surtax Act, on the terms of the outside score
    # its sponsors quote.
    "Surtaxes": validate_all_surtaxes,
    # The tax cut of S. 4083. Its surtax is in the group above.
    "Tax Limits": validate_all_tax_limits,
    # The whole of S. 4042, most of which is a larger standard deduction.
    "Standard Deduction": validate_all_standard_deduction,
    # A 4% tax on stock buybacks, as the President's budget for 2025 proposed it.
    "Stock Buybacks": validate_all_buyback_tax,
    # Phase D, plan section 4.3: the first sourced line-item block in the
    # calibrated tier - individual rows of JCT's JCX-35-25 estimate of
    # P.L. 119-21, scored on the January 2025 baseline CBO measured the law
    # against. The AMT and SALT rows are priced by their own modules and stay
    # tests; the other six repeat CBO's 2024 amounts for a plain extension
    # (``carried_from_published``), so they are not.
    "PL119_21": validate_all_pl119_21,
    "Generic": validate_all,
}


def _table_reference(source: BenchmarkSource | None) -> str | None:
    """Human-readable ``table — row (page)`` reference for a transcribed row."""
    if source is None:
        return None
    parts = [p for p in (source.table, source.row) if p]
    if not parts:
        return None
    reference = " — ".join(parts)
    return f"{reference} ({source.page})" if source.page else reference


@dataclass
class ScorecardEntry:
    """Single policy's model-vs-official comparison."""

    category: str
    policy_id: str
    policy_name: str
    official_10yr_billions: float
    official_source: str
    benchmark_kind: str
    benchmark_date: str | None
    benchmark_url: str | None
    model_10yr_billions: float
    difference_billions: float
    percent_difference: float
    abs_percent_difference: float
    rating: str
    direction_match: bool
    known_limitations: list[str]
    notes: str
    #: The ten fiscal years the calculator was run on for this row, such as
    #: ``"FY2025-2034"``. The published figure's own years are in
    #: ``benchmark_sources`` and are not always the same ones; ``None`` when the
    #: run failed.
    scored_window: str | None = None
    #: The CBO projection that run starts from, such as ``"February 2026"``.
    scored_baseline: str | None = None
    #: Where the *target* came from: ``line_item`` / ``line_item_differs`` /
    #: ``secondhand`` / ``model_estimate`` / ``unclassified``. See
    #: :mod:`.provenance`.
    provenance: str = "unclassified"
    #: Whether a document outside this repository prints the target for this
    #: policy (:mod:`.published_figures`). Where it is ``False`` the error is a
    #: distance from a figure nobody published.
    target_is_published: bool = False
    #: Whether the module's amount was set from an existing figure for the policy:
    #: typed in or tuned by hand to reach one, or copied from a document
    #: (:attr:`carried_from_published`). It does not matter whether that figure is
    #: the target in use today or one it replaced, so a target revision never
    #: moves a row out of the fitted tier. False for a row whose amount is worked
    #: out from data or from published inputs, where a miss is a finding, and for
    #: a withdrawn target.
    calibrated_to_target: bool = True
    #: What the *runner* declared. The same as :attr:`calibrated_to_target`
    #: except on a withdrawn target, which belongs to neither tier, and on a row
    #: that is only fitted because it repeats published amounts.
    declared_calibrated_to_target: bool = True
    #: True when the module repeats an amount an agency published instead of
    #: calculating one. Such a row is fitted, because the amount came from a
    #: document and a close match says nothing about the calculator.
    carried_from_published: bool = False
    #: Table/row reference for a transcribed benchmark, e.g.
    #: ``"Option 62, alternative 1 (report p. 73; PDF p. 79)"``.
    benchmark_table: str | None = None
    #: The figure printed in the primary document. Set only for
    #: ``provenance == "line_item_differs"``. It usually differs from
    #: :attr:`official_10yr_billions`, because a sourcing pass never moves a
    #: target. The two agree when the disagreement is about scope.
    official_10yr_billions_line_item: float | None = None
    #: One line on what the transcription established (or what was searched
    #: and not found).
    sourcing_note: str = ""
    #: How the policy behind the published figure differs from the one scored,
    #: in the record's words. Empty when the two cover the same policy.
    scope_differs: str = ""
    #: What a small gap hides, where larger ones of both signs are known to cancel
    #: in it. In the record's words, and empty for almost every row.
    offsetting_gaps: str = ""
    #: ``revision_id`` of the live row in :mod:`.target_revisions` when this
    #: benchmark's target has been **moved** to a published figure, e.g.
    #: ``"extend_tcja_amt.v2"``. ``None`` for a target nobody has revised —
    #: which is most of them.
    target_revision_id: str | None = None
    #: The target this entry used to be scored against, before the revision.
    #: Kept beside the live figure so a reader can see what moved and by how
    #: much without opening the ledger.
    superseded_10yr_billions: float | None = None
    #: Why the old target was retired, quoted from the ledger's superseded row.
    target_revision_reason: str = ""
    #: True when :mod:`.target_revisions` has **withdrawn** this benchmark's
    #: target with nothing to replace it, or the whole comparison because another
    #: entry makes the same check. Distinct from a revision: there is no
    #: live figure, so :attr:`official_10yr_billions` is the *withdrawn* one,
    #: kept only so the row still prints. Its error measures nothing, which is
    #: why a retired row leaves the reconstruction tier's mean — and why the
    #: summary counts these rows and the dashboard prints the tier with them
    #: folded back at that error. A mean that fell because rows were withdrawn
    #: must be readable as such.
    target_retired: bool = False
    #: Why the target was withdrawn, quoted from the ledger's retired row.
    target_retirement_reason: str = ""
    #: Bounds of the **published range** when the live ledger row records one
    #: instead of a point — the case where the publishing agency scored the
    #: policy under several scenarios and published no single figure, so any
    #: point the repository carries is an editorial midpoint. When these are
    #: set, :attr:`percent_difference` is a distance from that midpoint and is
    #: not a measurement of accuracy; read the two fields below instead.
    published_range_low_billions: float | None = None
    published_range_high_billions: float | None = None
    #: Whether the *model's* score lies inside the published range, and how far
    #: outside it sits when it does not ($B, 0.0 when inside). ``None`` for the
    #: entries — nearly all of them — whose target is a point.
    within_published_range: bool | None = None
    distance_to_published_range_billions: float | None = None
    #: True when somebody opened the primary document and read the row, i.e.
    #: the entry has a :mod:`.benchmark_sources` record carrying the figure it
    #: found. A handful of entries are labelled ``line_item`` by *inference*
    #: instead — they cite a deep link to a real document, but nobody has
    #: transcribed the row from it — and those are deliberately not counted as
    #: transcribed. The distinction is the whole subject of plan §5.1.
    transcribed: bool = False

    @property
    def counts_as_published(self) -> bool:
        """Whether the row is one of the comparisons with a published figure.

        A comparison withdrawn because another one makes the same check has a
        published figure and is not counted a second time.
        """
        return self.target_is_published and not self.target_retired

    @property
    def set_from_older_figure(self) -> bool:
        """Whether the amount was set by hand to reach a target since replaced.

        Such a row is fitted, but its error is the distance between two outside
        figures. So a large one is not the fault it would be on a row whose
        constant was fitted to the target in use, and strict readiness lists
        these rows instead of failing on them.
        """
        return (
            self.declared_calibrated_to_target
            and self.target_revision_id is not None
            and not self.carried_from_published
            and not self.target_retired
        )

    @classmethod
    def from_result(cls, category: str, r: ValidationResult) -> ScorecardEntry:
        params = r.model_parameters or {}
        # The transcription registry is the authority on provenance: it is the
        # only place a human actually opened the document. A runner's declared
        # label is the fallback for records nobody has sourced yet.
        source = source_for(r.policy_id)
        superseded = superseded_targets_for(r.policy_id)
        live_target = live_target_for(r.policy_id)
        # A withdrawn target is no benchmark, so the row belongs to neither tier
        # (see ``target_revisions``). A *replaced* one changes nothing here: an
        # amount set by hand to reach a figure for the policy is no test of the
        # calculator, whichever figure the row is compared with today.
        retired_revision = retired_target_for(r.policy_id)
        carried = bool(params.get("carried_from_published", False))
        declared = bool(params.get("calibrated_to_target", True))
        provenance = classify_provenance(
            policy_id=r.policy_id,
            official_source=r.official_source,
            benchmark_url=r.benchmark_url,
            official_10yr=float(r.official_10yr),
            benchmark_kind=r.benchmark_kind,
            declared=(
                source.provenance if source is not None
                else params.get("provenance")
            ),
        )
        published = target_is_published(r.policy_id, float(r.official_10yr), provenance)
        return cls(
            category=category,
            policy_id=r.policy_id,
            policy_name=r.policy_name,
            official_10yr_billions=float(r.official_10yr),
            official_source=r.official_source,
            benchmark_kind=r.benchmark_kind,
            benchmark_date=(
                (source.date if source and source.date else r.benchmark_date)
                if published
                else None
            ),
            benchmark_url=(
                (source.url if source and source.url else r.benchmark_url)
                if published
                else None
            ),
            model_10yr_billions=float(r.model_10yr),
            difference_billions=float(r.difference),
            percent_difference=float(r.percent_difference),
            abs_percent_difference=float(abs(r.percent_difference)),
            rating=r.accuracy_rating,
            direction_match=bool(r.direction_match),
            known_limitations=list(r.known_limitations),
            notes=r.notes or "",
            scored_window=(
                f"{'CY' if r.scored_calendar_years else 'FY'}"
                f"{r.scored_years[0]}-{r.scored_years[1]}"
                if r.scored_years
                else None
            ),
            scored_baseline=edition_label(r.scored_edition) if r.scored_edition else None,
            provenance=provenance,
            target_is_published=published,
            calibrated_to_target=(
                (carried or declared) and retired_revision is None
            ),
            declared_calibrated_to_target=declared,
            carried_from_published=carried,
            target_revision_id=(
                live_target.revision_id if live_target is not None and superseded else None
            ),
            superseded_10yr_billions=(
                superseded[-1].official_10yr_billions if superseded else None
            ),
            target_revision_reason=(
                superseded[-1].reason if superseded else ""
            ),
            target_retired=retired_revision is not None,
            target_retirement_reason=(
                retired_revision.retired_reason
                if retired_revision is not None
                else ""
            ),
            published_range_low_billions=(
                live_target.published_low_10yr_billions
                if live_target is not None
                else None
            ),
            published_range_high_billions=(
                live_target.published_high_10yr_billions
                if live_target is not None
                else None
            ),
            within_published_range=(
                live_target.contains(float(r.model_10yr))
                if live_target is not None and live_target.is_range
                else None
            ),
            distance_to_published_range_billions=(
                live_target.distance_to_range(float(r.model_10yr))
                if live_target is not None and live_target.is_range
                else None
            ),
            benchmark_table=_table_reference(source),
            official_10yr_billions_line_item=(
                source.published_10yr_billions
                if source is not None and source.provenance == LINE_ITEM_DIFFERS
                else None
            ),
            sourcing_note=(source.note or source.searched) if source else "",
            scope_differs=source.scope_differs if source else "",
            offsetting_gaps=source.offsetting_gaps if source else "",
            transcribed=(
                source is not None and source.published_10yr_billions is not None
            ),
        )


@dataclass
class ScorecardSummary:
    """Aggregate accuracy statistics across all validation entries."""

    total_entries: int
    within_5pct: int
    within_10pct: int
    within_15pct: int
    within_20pct: int
    direction_match: int
    poor: int
    mean_abs_percent_difference: float
    median_abs_percent_difference: float
    ratings_breakdown: dict[str, int]
    by_category: dict[str, dict]
    #: Provenance counts across every entry, keyed by label.
    provenance_breakdown: dict[str, int] = field(default_factory=dict)
    #: Provenance counts across the calibrated (non-Generic) tier only. Sums to
    #: :attr:`calibrated_entries`.
    calibrated_provenance_breakdown: dict[str, int] = field(default_factory=dict)
    #: Calibrated-tier size, including the illustrative entries.
    calibrated_entries: int = 0
    #: Calibrated entries whose target a document prints for the policy
    #: (:mod:`.published_figures`).
    calibrated_published_entries: int = 0
    #: Calibrated entries scored against a model estimate rather than a
    #: published score. Kept as labelled illustrations, reported separately.
    calibrated_model_estimate_entries: int = 0
    #: **The headline count.** Entries across both tiers that count and whose target
    #: a document prints for the policy (:mod:`.published_figures`). This is what the
    #: footer and the README quote. ``total_entries`` also includes the rows below,
    #: which must never be counted as "policies validated against CBO/JCT".
    published_entries: int = 0
    #: The rest of ``total_entries``. Nobody published the figure for the policy (one
    #: known only secondhand, one its source does not print, or this repository's own
    #: estimate), or the comparison was withdrawn.
    unpublished_entries: int = 0
    #: Entries across both tiers scored against a model estimate, which are some
    #: of :attr:`unpublished_entries`.
    model_estimate_entries: int = 0
    #: Entries whose target was actually read out of the primary document.
    #: Strictly smaller than ``line_item + line_item_differs``: a few entries
    #: are labelled ``line_item`` because they cite a deep link, with no row
    #: transcribed from it yet.
    transcribed_entries: int = 0
    #: Entries where the transcribed row disagrees with the carried target.
    #: Each is an open owner decision; see ``docs/VALIDATION.md``.
    line_item_differs_entries: int = 0
    #: Entries whose target has been **moved** to a published figure through
    #: :mod:`.target_revisions`. A move changes the row's error and nothing
    #: else: which tier it reports in depends on how its amount was made.
    revised_target_entries: int = 0
    #: Entries whose target this repository has **withdrawn** through
    #: :mod:`.target_revisions` — the figure is not a score of anything and no
    #: published score exists to replace it. Counted here, and never merely
    #: dropped: the rows leave the reconstruction tier's mean because an error
    #: against a withdrawn figure measures nothing, and the dashboard prints
    #: that tier *with them folded back* on the adjacent line. Quoting the
    #: smaller mean alone is then a visible omission.
    retired_target_entries: int = 0
    entries: list[ScorecardEntry] = field(default_factory=list)


def _percentile(values: list[float], p: float) -> float:
    """Linear-interpolation percentile (numpy-free for trivial inputs)."""
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    rank = (p / 100.0) * (len(sorted_vals) - 1)
    lower = int(rank)
    upper = min(lower + 1, len(sorted_vals) - 1)
    weight = rank - lower
    return sorted_vals[lower] * (1 - weight) + sorted_vals[upper] * weight


def _provenance_counts(entries: list[ScorecardEntry]) -> dict[str, int]:
    """Count entries by provenance label, always emitting every label.

    Zero-filling matters: a caller reading ``breakdown["line_item"]`` should
    see 0 rather than a KeyError when no benchmark in the tier has a table
    reference, and the counts must sum to the tier size.
    """
    counts = Counter(e.provenance for e in entries)
    return {level: counts.get(level, 0) for level in PROVENANCE_LEVELS}


def _category_summary(entries: list[ScorecardEntry]) -> dict:
    """Per-category roll-up (n, mean abs % error, ratings breakdown)."""
    if not entries:
        return {
            "n": 0,
            "mean_abs_percent_difference": 0.0,
            "within_15pct": 0,
            "ratings": {},
        }
    abs_diffs = [e.abs_percent_difference for e in entries]
    return {
        "n": len(entries),
        "mean_abs_percent_difference": sum(abs_diffs) / len(abs_diffs),
        "within_15pct": sum(1 for d in abs_diffs if d <= 15.0),
        "ratings": dict(Counter(e.rating for e in entries)),
    }


#: The evidence tiers, in the order every surface reports them. They answer
#: different questions and are never pooled into one accuracy figure.
TIER_OUT_OF_SAMPLE = "out_of_sample"
TIER_FITTED = "fitted"
TIER_RECONSTRUCTION = "reconstruction"
TIER_RETIRED = "retired"
TIERS: tuple[str, ...] = (
    TIER_OUT_OF_SAMPLE,
    TIER_FITTED,
    TIER_RECONSTRUCTION,
    TIER_RETIRED,
)


def tier_of(entry: ScorecardEntry) -> str:
    """Which evidence tier a scorecard row belongs to.

    The same partition ``scripts/cold_holdout.build_report`` prints: the
    Generic runner's rows are out-of-sample predictions; a specialized row is
    fitted when its amount was set from an existing figure for the policy,
    retired when the target was withdrawn, and a reconstruction otherwise.
    """
    if entry.category == GENERIC_CATEGORY:
        return TIER_OUT_OF_SAMPLE
    if getattr(entry, "calibrated_to_target", True):
        return TIER_FITTED
    if getattr(entry, "target_retired", False):
        return TIER_RETIRED
    return TIER_RECONSTRUCTION


def tier_summaries(entries: list[ScorecardEntry]) -> dict[str, dict]:
    """Per-tier roll-up, every tier present even when empty."""
    out: dict[str, dict] = {}
    for tier in TIERS:
        diffs = [e.abs_percent_difference for e in entries if tier_of(e) == tier]
        out[tier] = {
            "n": len(diffs),
            "mean_abs_percent_difference": (sum(diffs) / len(diffs)) if diffs else 0.0,
            "median_abs_percent_difference": _percentile(diffs, 50.0),
            "within_15pct": sum(1 for d in diffs if d <= 15.0),
        }
    return out


@cache
def _category_by_row() -> dict[str, str]:
    lists: dict[str, Iterable[str]] = {
        "TCJA": TCJA_VALIDATION_SCENARIOS,
        "Corporate": CORPORATE_VALIDATION_SCENARIOS,
        "Credits": TAX_CREDIT_VALIDATION_SCENARIOS,
        "Estate": ESTATE_TAX_VALIDATION_SCENARIOS,
        "Payroll": PAYROLL_TAX_VALIDATION_SCENARIOS,
        "AMT": AMT_VALIDATION_SCENARIOS_COMPARE,
        "PTC": PTC_VALIDATION_SCENARIOS_COMPARE,
        "CapitalGains": CAPITAL_GAINS_VALIDATION_SCENARIOS,
        "Expenditures": TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE,
        **SECTORAL_SCENARIO_REGISTRIES,
        "PL119_21": [item.provision_id for item in mapped_line_items()],
    }
    return {row_id: category for category, rows in lists.items() for row_id in rows}


def category_of(policy_id: str) -> str:
    """The category a row is in, read from the runners' lists before anything is scored.

    A row on none of those lists is an option check.
    """
    return _category_by_row().get(policy_id, GENERIC_CATEGORY)


class ListedRow(NamedTuple):
    """A row as the runners' lists name it."""

    policy_id: str
    category: str


def listed_in(category: str) -> list[ListedRow]:
    """One category's rows, read from the same lists. The option checks are on none of them."""
    return [ListedRow(row, name) for row, name in _category_by_row().items() if name == category]


def _run(
    category: str, runner: Callable[..., list[ValidationResult]]
) -> list[ScorecardEntry]:
    return [ScorecardEntry.from_result(category, r) for r in runner(verbose=False)]


@cache
def rows_in(category: str) -> tuple[ScorecardEntry, ...]:
    """One category's rows, worked out once per process. Empty if there is no such category.

    A page shows its own comparison and the range the option checks support, so it
    asks for those two categories here. A few of the others price a proposal family
    by family and take seconds each, and no page should wait for them.
    """
    runner = DEFAULT_RUNNERS.get(category)
    return () if runner is None else tuple(_run(category, runner))


def row_for(policy_id: str) -> ScorecardEntry | None:
    """One row, without the categories it is not in. ``None`` if there is no such row."""
    return next((r for r in rows_in(category_of(policy_id)) if r.policy_id == policy_id), None)


def compute_scorecard(
    runners: dict[str, Callable[..., list[ValidationResult]]] | None = None,
) -> ScorecardSummary:
    """Run every validation category and aggregate into a single scorecard.

    Args:
        runners: Optional override mapping ``category -> validate_all_*``
            callable. Each callable must accept ``verbose: bool`` and return
            ``list[ValidationResult]``. Defaults to :data:`DEFAULT_RUNNERS`.

    Returns:
        :class:`ScorecardSummary` with per-entry detail and aggregate
        statistics suitable for serialization.
    """
    runners = runners if runners is not None else DEFAULT_RUNNERS
    return _summarize({category: _run(category, runner) for category, runner in runners.items()})


def _summarize(rows: Mapping[str, Sequence[ScorecardEntry]]) -> ScorecardSummary:
    entries = [entry for category_rows in rows.values() for entry in category_rows]
    abs_diffs = [e.abs_percent_difference for e in entries]
    ratings = Counter(e.rating for e in entries)
    by_cat = {category: _category_summary(list(found)) for category, found in rows.items()}

    calibrated = [e for e in entries if e.category != GENERIC_CATEGORY]
    provenance_breakdown = _provenance_counts(entries)
    calibrated_provenance = _provenance_counts(calibrated)

    return ScorecardSummary(
        total_entries=len(entries),
        within_5pct=sum(1 for d in abs_diffs if d <= 5.0),
        within_10pct=sum(1 for d in abs_diffs if d <= 10.0),
        within_15pct=sum(1 for d in abs_diffs if d <= 15.0),
        within_20pct=sum(1 for d in abs_diffs if d <= 20.0),
        direction_match=sum(1 for e in entries if e.direction_match),
        poor=sum(1 for e in entries if e.rating == "Poor"),
        mean_abs_percent_difference=(sum(abs_diffs) / len(abs_diffs)) if abs_diffs else 0.0,
        median_abs_percent_difference=_percentile(abs_diffs, 50.0),
        ratings_breakdown=dict(ratings),
        by_category=by_cat,
        provenance_breakdown=provenance_breakdown,
        calibrated_provenance_breakdown=calibrated_provenance,
        calibrated_entries=len(calibrated),
        calibrated_published_entries=sum(1 for e in calibrated if e.counts_as_published),
        calibrated_model_estimate_entries=calibrated_provenance[MODEL_ESTIMATE],
        published_entries=sum(1 for e in entries if e.counts_as_published),
        unpublished_entries=sum(1 for e in entries if not e.counts_as_published),
        model_estimate_entries=provenance_breakdown[MODEL_ESTIMATE],
        transcribed_entries=sum(1 for e in entries if e.transcribed),
        line_item_differs_entries=provenance_breakdown[LINE_ITEM_DIFFERS],
        revised_target_entries=sum(
            1 for e in entries if e.target_revision_id is not None
        ),
        retired_target_entries=sum(1 for e in entries if e.target_retired),
        entries=entries,
    )


def scorecard_from_rows(rows: Iterable[Mapping[str, Any]]) -> ScorecardSummary:
    """The scorecard of rows that were written out, as in ``site_data/validation/scorecard.json``."""
    names = [field.name for field in fields(ScorecardEntry)]
    by_category: dict[str, list[ScorecardEntry]] = {}
    for row in rows:
        entry = ScorecardEntry(**{name: row[name] for name in names})
        by_category.setdefault(entry.category, []).append(entry)
    return _summarize(by_category)


def scorecard_to_dict(summary: ScorecardSummary) -> dict:
    """Serialize a scorecard to a plain dict suitable for JSON / Pydantic."""
    payload = asdict(summary)
    # asdict already converts nested dataclasses; nothing else to do.
    return payload


@lru_cache(maxsize=1)
def cached_default_scorecard() -> ScorecardSummary:
    """Memoized default scorecard: every row of every runner in :data:`DEFAULT_RUNNERS`.

    It takes many seconds in a fresh process, nearly all of them in a few categories.
    A page or an API answer that needs one policy's row asks :func:`row_for`, and one
    that needs a whole category asks :func:`rows_in`. Both share their work with this.
    The result is static for the lifetime of the process: the score database, the
    runners and the engine all live in code.

    Streamlit reruns every tab body on every interaction (clicks,
    sidebar widget changes), and the API endpoint is publicly reachable,
    so calling ``compute_scorecard()`` directly on each request would
    add seconds of latency or amplify any DoS attempt against
    ``/validation/scorecard``. This cached entry point fixes both.

    Use ``compute_scorecard(runners=...)`` directly when you want a
    one-off run with stub runners (e.g., in tests).
    """
    return _summarize({category: rows_in(category) for category in DEFAULT_RUNNERS})


def reset_scorecard_cache() -> None:
    """Clear the memoized default scorecard and its categories. Mainly for tests
    that monkeypatch the underlying validators."""
    for cached in (cached_default_scorecard, rows_in):
        cache_clear = getattr(cached, "cache_clear", None)
        if cache_clear is not None:
            cache_clear()


__all__ = [
    "DEFAULT_RUNNERS",
    "ERROR_WHEN_LAST_TESTED",
    "ERROR_WHEN_WITHDRAWN",
    "GENERIC_CATEGORY",
    "ScorecardEntry",
    "ScorecardSummary",
    "cached_default_scorecard",
    "category_of",
    "compute_scorecard",
    "listed_in",
    "reset_scorecard_cache",
    "row_for",
    "rows_in",
    "scorecard_to_dict",
]
