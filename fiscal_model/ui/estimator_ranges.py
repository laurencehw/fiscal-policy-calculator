"""Estimator-disagreement ranges — what *other* houses scored, beside our number.

A model number quoted alone reads as a consensus. Where two or more scorekeepers
have published an estimate of the same reform and they disagree, the honest
display is the spread and the model's position in it. This module builds that
object; it renders nothing and decides nothing.

Two kinds of range live here, because the record supplies two kinds:

**Converted per-point yields** (:func:`corporate_estimator_range`). Two houses
have scored a corporate statutory-rate change on the law since July 2025, over
2027-2036, and four did on CBO's February 2024 baseline over FY2025-2034. Each
published total divided by its own rate step is a dollars-per-point figure, and
multiplying that by the step of the policy at hand converts it to a comparable
ten-year total. The rows come from
``fiscal_model/data_files/validation/corporate_rate_scores.csv``. A score made
today is set beside the newer record (``planning/lanes/REVIEW_corporate_receipts.md``),
and the older one is the table in ``planning/memos/CORPORATE_PER_POINT_YIELD.md``.
Nothing here re-transcribes a source.

**Published ranges** (:func:`published_range_for`). Some benchmarks already
carry a range rather than a point, because the houses that scored them disagree
by more than an editorial midpoint can hide: ``trump_corporate_15``
[+595.0, +673.1], ``pillar_two_adoption`` [-102.6, +56.5], ``reciprocal_tariffs``
[-1,800, -1,400]. Those live in ``fiscal_model/validation/target_revisions.py``
and are read from it live, never copied.

**The metric that makes per-point dollars comparable**, and the one thing this
module computes that the CSV does not carry, is the memo's section 4 marginal
share::

    average_base_per_year = baseline_corporate_receipts_10yr / statutory_rate / 10
    marginal_share        = |per_point_billions| * 10 / average_base_per_year

the share of the average corporate base that one statutory point actually
reaches. It is what makes "$135.7B per point" and "$192.8B per point"
commensurable, and ``tests/test_corporate_estimator_range.py`` pins the four it
produces against the memo's own printed table.

**Purity.** No Streamlit import, no module-scope validation import, no clock and
no randomness. The only I/O is one cached read of a CSV that ships with the
package. ``fiscal_model.validation`` is imported lazily inside
:func:`published_range_for` and :func:`scope_verdict_for`, so nothing here is
on an import path that does not ask for it.

**That laziness buys nothing where this module actually sits, and the reason is
worth writing down**: importing *any* module under ``fiscal_model.ui`` runs
``fiscal_model/ui/__init__.py``, whose eager re-export chain pulls in the whole
of ``fiscal_model.validation`` — 22 submodules, measured, from
``fiscal_model.ui.styles`` as readily as from ``fiscal_model.ui.dependencies``.
So the lazy import is a property of this file and not of its package, and it is
kept because the file is the piece Wave C's H4 reuses. Fixing the package's
``__init__`` is a cold-start question of its own (``planning/memos/COLD_START.md``)
and belongs to whoever owns that file, not to a presentation lane.

Wave C's H4 generalises the display side of this to other policy classes; the
dataclasses are deliberately free of corporate knowledge, and only
:func:`corporate_estimator_range` and the constants above it know what a
corporate rate is.
"""

from __future__ import annotations

import csv
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import cache, lru_cache
from pathlib import Path
from typing import Any

from fiscal_model.ui.formatting import format_money

__all__ = [
    "CORPORATE_RECORD",
    "CORPORATE_RECORD_2024",
    "CORPORATE_RECORD_2026",
    "CorporateRecord",
    "EstimatorEstimate",
    "EstimatorRange",
    "PerPointYield",
    "PublishedRange",
    "calibration_for",
    "corporate_estimator_range",
    "corporate_per_point_record",
    "house_strip",
    "published_range_for",
    "scope_verdict_for",
]


# ---------------------------------------------------------------------------
# The corporate record: published scores, by the ten years they cover
# ---------------------------------------------------------------------------

#: The statutory corporate rate every row below starts from.
CORPORATE_STATUTORY_RATE = 0.21

#: Where the published scores live.
CORPORATE_RECORD_PATH = (
    Path(__file__).resolve().parents[1]
    / "data_files"
    / "validation"
    / "corporate_rate_scores.csv"
)


@dataclass(frozen=True)
class CorporateRecord:
    """The published corporate-rate scores of one decade, and CBO's receipts for it.

    Rows from other decades stay in the file and are not converted beside these.
    CBO's projected receipts move from one edition to the next, so mixing decades
    would compare two forecasts where the display means to compare two methods.
    """

    #: The decade as a caption prints it.
    window: str
    #: The same decade as the file's ``window`` column spells it.
    csv_windows: tuple[str, ...]
    #: CBO's projected corporate income tax receipts over those ten years, $B.
    receipts_10yr_billions: float
    baseline_label: str
    #: The repository document that reads these rows.
    reading: str
    #: Why per-point dollars in this record do not simply compare.
    caveat: str

    @property
    def average_base_billions_per_year(self) -> float:
        """The base which, taxed at the statutory rate, gives CBO's receipts.

        It is not a measured profit level. It is the denominator that takes the
        level of the baseline out of a per-point comparison.
        """
        return self.receipts_10yr_billions / CORPORATE_STATUTORY_RATE / 10.0


#: The four scores of 2024 that ``CORPORATE_PER_POINT_YIELD.md`` section 4b
#: tabulates: JCT's Option 64, Treasury's FY2025 Green Book, PWBM's FY2025 Budget
#: analysis and Tax Foundation's June 2024 analysis. Receipts are ``The Budget and
#: Economic Outlook: 2024 to 2034`` (publication 59710), Table 1-1, and a test holds
#: them to ``scripts/corporate_yield_reconciliation.py``.
CORPORATE_RECORD_2024 = CorporateRecord(
    window="FY2025–2034",
    csv_windows=("FY2025-2034",),
    receipts_10yr_billions=5094.0,
    baseline_label="CBO's February 2024 baseline (pub. 59710, Table 1-1)",
    reading="planning/memos/CORPORATE_PER_POINT_YIELD.md",
    caveat=(
        "Per-point dollars are not comparable across rate levels or scopes, which "
        "is why this is a range and not a consensus: Treasury's row moves the GILTI "
        "effective rate with the statutory rate, a rate cut is not a rate increase "
        "run backwards (Tax Foundation's Options 2.0 prices both directions in one "
        "model, and a point of cut costs about 29% more than a point of increase "
        "yields), and a run that also extends bonus depreciation prices something "
        "none of the four does."
    ),
)

#: The scores on the law since July 2025: JCT's, in CBO's December 2026 volume, and
#: Tax Foundation's two of July 2026. Receipts are CBO's February 2026 projection for
#: fiscal years 2027 to 2036. Tax Foundation counts the same years as calendar years.
CORPORATE_RECORD_2026 = CorporateRecord(
    window="2027–2036",
    csv_windows=("FY2027-2036", "CY2027-2036"),
    receipts_10yr_billions=4976.7,
    baseline_label="CBO's February 2026 baseline (pub. 61882)",
    reading="planning/lanes/REVIEW_corporate_receipts.md",
    caveat=(
        "Per-point dollars are not comparable across rate levels or scopes, which "
        "is why this is a range and not a consensus: JCT scored a rise of two points "
        "over fiscal years, and Tax Foundation a rise of seven and a cut of six over "
        "calendar years. Both cover 2027 to 2036, and this run's own ten years are "
        "not moved to match."
    ),
)

#: What a score made today is set beside.
CORPORATE_RECORD = CORPORATE_RECORD_2026

#: How the CSV's ``scope`` column reads on screen. A row whose scope this map
#: does not know keeps its raw value rather than being silently relabelled.
_SCOPE_LABELS = {
    "rate_only": "rate only",
    "rate_plus_gilti": "rate + GILTI",
    "graduated": "graduated schedule",
}


# ---------------------------------------------------------------------------
# Value objects
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PerPointYield:
    """One published score, reduced to dollars per percentage point.

    ``per_point_billions`` is arithmetic on the printed total
    (``ten_year_billions / rate_change_pp``) and is never a figure the source
    itself prints — the CSV's own header says so, and says why it is not
    comparable across scopes, rate levels or windows. It is **computed here**
    rather than read from the CSV's column of the same name, which is rounded
    to three decimals: at Treasury's +7.0pp step the rounded column returns
    -1,349.943 against a printed -1,349.941, and a display that cannot
    reproduce its own source's figure to the dollar invites the reader to
    wonder what else was rounded. ``published_per_point_billions`` keeps the
    column so a test can check the two still agree.
    """

    estimator: str
    document: str
    scope: str
    published_10yr_billions: float
    published_step_pp: float
    published_per_point_billions: float
    #: CBO's average corporate base over the record's ten years, $B a year.
    average_base_billions_per_year: float

    @property
    def per_point_billions(self) -> float:
        return self.published_10yr_billions / self.published_step_pp

    @property
    def scope_label(self) -> str:
        return _SCOPE_LABELS.get(self.scope, self.scope)

    @property
    def marginal_share(self) -> float:
        """Share of the vintage's average base one statutory point reaches."""
        return abs(self.per_point_billions) * 10.0 / self.average_base_billions_per_year


@dataclass(frozen=True)
class EstimatorEstimate:
    """One estimator's figure, converted to the policy at hand.

    Kept free of corporate specifics so Wave C's H4 can build these from a
    published range, a class-level error distribution or anything else that
    yields "this house says X".
    """

    estimator: str
    document: str
    scope_label: str
    value_billions: float
    #: The published figure this was converted from, and how. Empty when the
    #: estimate *is* the published figure.
    derivation: str = ""
    marginal_share: float | None = None


@dataclass(frozen=True)
class PublishedRange:
    """A benchmark whose target is a range because its scorekeepers disagree."""

    policy_id: str
    low_billions: float
    high_billions: float
    #: The in-range point the scorecard measures error against, when the ledger
    #: carries one. ``None`` on every range row registered so far — the bounds
    #: are the record and ``source_name`` says which house anchors it.
    anchor_billions: float | None
    source_name: str
    source_document: str

    def contains(self, value: float) -> bool:
        return self.low_billions <= value <= self.high_billions

    def distance(self, value: float) -> float:
        """Distance to the nearer bound; 0.0 inside."""
        if value < self.low_billions:
            return self.low_billions - value
        if value > self.high_billions:
            return value - self.high_billions
        return 0.0


@dataclass(frozen=True)
class EstimatorRange:
    """What the houses say, what we say, and how far apart those are.

    ``estimates`` is ordered low to high by signed value, which is the order a
    reader scans. ``basis`` and ``caveat`` are carried as data rather than built
    in the caption, so a second surface — or Wave C's generalisation — renders
    the same sentences without restating them.
    """

    subject: str
    window: str
    baseline_label: str
    estimates: tuple[EstimatorEstimate, ...]
    model_billions: float
    basis: str
    caveat: str
    #: The repository document that reads the estimates, for a caption to name.
    reading: str = ""
    model_per_point_billions: float | None = None
    model_marginal_share: float | None = None
    #: Provisions this run prices that no estimator in ``estimates`` prices.
    #: Non-empty means the comparison is not like-for-like and the caption says so.
    bundled: tuple[str, ...] = field(default_factory=tuple)

    @property
    def low_billions(self) -> float:
        return min(e.value_billions for e in self.estimates)

    @property
    def high_billions(self) -> float:
        return max(e.value_billions for e in self.estimates)

    @property
    def model_position(self) -> str:
        """``"inside"``, ``"larger"`` or ``"smaller"``.

        Signed containment first, then magnitude — because every estimate here
        carries the policy's own direction, "outside" is only ever interesting
        as "prices this reform bigger than any of them" or "smaller than all of
        them", and a deficit-reduction figure below a negative bound is the
        *larger* effect.
        """
        if self.low_billions <= self.model_billions <= self.high_billions:
            return "inside"
        widest = max(abs(self.low_billions), abs(self.high_billions))
        return "larger" if abs(self.model_billions) > widest else "smaller"

    @property
    def distance_to_range_billions(self) -> float:
        """Distance from the nearer bound; 0.0 inside."""
        if self.model_billions < self.low_billions:
            return self.low_billions - self.model_billions
        if self.model_billions > self.high_billions:
            return self.model_billions - self.high_billions
        return 0.0

    @property
    def estimates_below_model_share(self) -> int:
        """How many estimators price a point at less of the base than we do.

        Counted rather than asserted: the answer depends on the record, the rate
        step and the mode, so no caption may hard-code it.
        """
        if self.model_marginal_share is None:
            return 0
        return sum(
            1
            for e in self.estimates
            if e.marginal_share is not None
            and e.marginal_share < self.model_marginal_share
        )


# ---------------------------------------------------------------------------
# The record
# ---------------------------------------------------------------------------


def _read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        body = (line for line in handle if not line.startswith("#"))
        return list(csv.DictReader(body))


@cache
def corporate_per_point_record(
    record: CorporateRecord = CORPORATE_RECORD,
) -> tuple[PerPointYield, ...]:
    """The published corporate-rate scores of one record, dollars per point.

    Cached because the file ships with the package and cannot change under a
    running process. Returns an empty tuple rather than raising if the file is
    missing or malformed: a caption that cannot be built is a caption that is
    not shown, never a result surface that fails to render.
    """
    try:
        rows = _read_rows(CORPORATE_RECORD_PATH)
    except (OSError, csv.Error):  # pragma: no cover — defensive
        return ()

    out: list[PerPointYield] = []
    for row in rows:
        if row.get("window") not in record.csv_windows:
            continue
        try:
            step = float(row["rate_change_pp"])
            total = float(row["ten_year_billions"])
            per_point = float(row["per_point_billions"])
        except (KeyError, TypeError, ValueError):  # pragma: no cover — defensive
            continue
        if step == 0.0:
            continue
        out.append(
            PerPointYield(
                estimator=row.get("estimator", "").strip(),
                document=row.get("document", "").strip(),
                scope=row.get("scope", "").strip(),
                published_10yr_billions=total,
                published_step_pp=step,
                published_per_point_billions=per_point,
                average_base_billions_per_year=record.average_base_billions_per_year,
            )
        )
    out.sort(key=lambda y: abs(y.per_point_billions))
    return tuple(out)


# ---------------------------------------------------------------------------
# Corporate: the converted range
# ---------------------------------------------------------------------------

_CORPORATE_BASIS = (
    "each house's own published ten-year score divided by its own rate step, "
    "times this policy's step"
)

def _one_row_per_house(
    rows: Sequence[PerPointYield], rate_change_pp: float
) -> tuple[PerPointYield, ...]:
    """A house that scored both a rise and a cut is read in the policy's direction."""
    chosen: dict[str, PerPointYield] = {}
    for row in rows:
        same_direction = (row.published_step_pp > 0) == (rate_change_pp > 0)
        if same_direction or row.estimator not in chosen:
            chosen[row.estimator] = row
    return tuple(chosen.values())


def corporate_estimator_range(
    *,
    rate_change_pp: float,
    model_billions: float,
    bundled: Sequence[str] = (),
    record: CorporateRecord = CORPORATE_RECORD,
) -> EstimatorRange | None:
    """The published corporate-rate scores of one record, converted to this rate step.

    ``rate_change_pp`` is signed in percentage points (+7.0 for 21% -> 28%,
    -6.0 for 21% -> 15%). ``model_billions`` is the model's own ten-year figure
    on the repository's deficit convention, so the conversion sign matches it
    without a flip: every published row is stored deficit-signed too.

    Returns ``None`` when there is no statutory rate step to price — a corporate
    policy that changes only the book minimum tax, say — because a per-point
    yield has nothing to multiply, and ``None`` when the record cannot be read.

    ``bundled`` names provisions this run prices that the published rows do not.
    When it is non-empty the model's marginal share is **suppressed**: the share
    would divide a bundled total by a rate step and report the quotient as a
    property of the rate. For the 21% -> 15% preset, when it also extended bonus
    depreciation, that was 102.5% of the vintage's average base, which reads as a
    defect in the base and is not one.
    """
    if not rate_change_pp:
        return None
    rows = _one_row_per_house(corporate_per_point_record(record), rate_change_pp)
    if not rows:
        return None

    estimates = tuple(
        sorted(
            (
                EstimatorEstimate(
                    estimator=yield_.estimator,
                    document=yield_.document,
                    scope_label=yield_.scope_label,
                    value_billions=yield_.per_point_billions * rate_change_pp,
                    derivation=(
                        f"{format_money(yield_.published_10yr_billions)} at "
                        f"{yield_.published_step_pp:+.1f}pp"
                    ),
                    marginal_share=yield_.marginal_share,
                )
                for yield_ in rows
            ),
            key=lambda e: e.value_billions,
        )
    )

    model_per_point = model_billions / rate_change_pp
    bundled = tuple(bundled)
    model_share = (
        None
        if bundled
        else abs(model_per_point) * 10.0 / record.average_base_billions_per_year
    )

    return EstimatorRange(
        subject=f"a {abs(rate_change_pp):.1f}pp corporate rate "
        f"{'increase' if rate_change_pp > 0 else 'cut'}",
        window=record.window,
        baseline_label=record.baseline_label,
        estimates=estimates,
        model_billions=model_billions,
        basis=_CORPORATE_BASIS,
        caveat=record.caveat,
        reading=record.reading,
        model_per_point_billions=model_per_point,
        model_marginal_share=model_share,
        bundled=bundled,
    )


# ---------------------------------------------------------------------------
# Published ranges and scope verdicts — read live from the registries
# ---------------------------------------------------------------------------


def published_range_for(policy_id: str) -> PublishedRange | None:
    """The live calibrated target for ``policy_id``, when it is a range.

    Policy-agnostic by construction: it answers for ``trump_corporate_15``,
    ``pillar_two_adoption`` and ``reciprocal_tariffs`` alike, which is what Wave
    C's H4 needs from it. Returns ``None`` for a point target, an unknown id, or
    a registry that will not import.
    """
    if not policy_id:
        return None
    try:
        from fiscal_model.validation.target_revisions import live_target_for

        target = live_target_for(policy_id)
    except Exception:  # pragma: no cover — defensive
        return None
    if target is None or not target.is_range:
        return None
    anchor = getattr(target, "official_10yr_billions", None)
    return PublishedRange(
        policy_id=policy_id,
        low_billions=float(target.published_low_10yr_billions),
        high_billions=float(target.published_high_10yr_billions),
        anchor_billions=None if anchor is None else float(anchor),
        source_name=str(getattr(target, "source_name", "") or ""),
        source_document=str(getattr(target, "source_document", "") or ""),
    )


def scope_verdict_for(policy_id: str) -> str:
    """``BenchmarkSource.scope_differs`` for ``policy_id``, or ``""``.

    The repository's own sentence naming what a published row prices that the
    module's shape does not — filled only where the figures agree and the
    reforms do not. Read rather than restated, so a correction to the verdict
    reaches the app without a second edit.
    """
    if not policy_id:
        return ""
    try:
        from fiscal_model.validation.benchmark_sources import source_for

        source = source_for(policy_id)
    except Exception:  # pragma: no cover — defensive
        return ""
    return str(getattr(source, "scope_differs", "") or "") if source else ""


# The same non-rate channels results_summary treats as bundled. Copied so this
# module does not import the Plotly results surface.
_BUNDLED_FIELDS: tuple[tuple[str, str], ...] = (
    ("extend_bonus_depreciation", "100% bonus depreciation"),
    ("gilti_rate_change", "a GILTI rate change"),
    ("eliminate_fdii", "FDII repeal"),
    ("fdii_rate_change", "an FDII rate change"),
    ("restore_rd_expensing", "R&D expensing"),
    ("adjust_book_minimum", "the book minimum tax"),
    ("book_minimum_rate_change", "a book-minimum rate change"),
)


def _rate_change_pp(policy: Any) -> float:
    try:
        return (float(policy._get_reform_rate()) - float(policy.baseline_rate)) * 100.0
    except Exception:
        return float(getattr(policy, "rate_change", 0.0) or 0.0) * 100.0


def _brief_house(name: str) -> str:
    """A track label has to fit a phone. The long house name stays in the list."""
    if "Penn Wharton" in name:
        return "PWBM"
    return name


def _direct_range(published: PublishedRange) -> tuple[list[dict[str, Any]], str]:
    """The bounds of a range that is itself the published score of this reform.

    A semicolon in ``source_name`` is the ledger's way of naming two houses
    (``Tax Foundation (anchor); Penn Wharton Budget Model``). The clause marked
    anchor is the high bound. One publisher's scenario span has no second house.
    """
    raw = [part.strip() for part in published.source_name.split(";") if part.strip()]

    def clean(part: str) -> str:
        return " ".join(part.replace("(anchor)", "").split())

    if len(raw) == 2:
        if any("anchor" in part.lower() for part in raw):
            high_name = clean(next(part for part in raw if "anchor" in part.lower()))
            low_name = clean(next(part for part in raw if "anchor" not in part.lower()))
        else:
            low_name, high_name = clean(raw[0]), clean(raw[1])
        houses = [
            {
                "estimator": low_name,
                # The ledger names only the anchor's document.
                "document": "",
                "value_billions": published.low_billions,
                "fitted": False,
            },
            {
                "estimator": high_name,
                "document": published.source_document,
                "value_billions": published.high_billions,
                "fitted": False,
            },
        ]
        label = f"{_brief_house(high_name)}–{_brief_house(low_name)} range"
        return houses, label
    return [], f"{published.source_name} range"


#: The houses the corporate marginal-credit factor is calibrated to
#: (``fiscal_model.corporate.RATE_ONLY_CALIBRATION_SHARES``,
#: ``planning/lanes/BET2_corporate_credit_factor.md``). Agreement with their 2024
#: scores is partly built in, so a strip that draws those marks them, and every
#: corporate strip says so.
_CORPORATE_CALIBRATION_HOUSES = ("Tax Foundation", "Penn Wharton")

_CORPORATE_CALIBRATION_NOTE = (
    "How much a point of corporate rate raises is set here from two 2024 estimates "
    "of a 28% rate, Tax Foundation's and Penn Wharton's, so part of the agreement "
    "with those two is built in. CBO's four estimates of a one-point rise, from "
    "2018 to 2024, were not used."
)


def _calibrated_to(estimator: str, policy: Any) -> bool:
    """True when the model's corporate rate channel is fitted to this house."""
    if not _uses_corporate_credit_factor(policy):
        return False
    return any(name in estimator for name in _CORPORATE_CALIBRATION_HOUSES)


def _uses_corporate_credit_factor(policy: Any) -> bool:
    uses = getattr(policy, "uses_projected_base", None)
    return bool(callable(uses) and uses())


def calibration_for(policy: Any) -> tuple[tuple[str, ...], str]:
    """Return ``(house_names, note)`` when the calculator is calibrated to houses for ``policy``."""
    if _uses_corporate_credit_factor(policy):
        return (_CORPORATE_CALIBRATION_HOUSES, _CORPORATE_CALIBRATION_NOTE)
    return ((), "")


#: Published scores of one reform by two or more houses, read off each
#: document's own table. ``house_estimates_for`` is the only reader.
HOUSE_ESTIMATES_PATH = (
    Path(__file__).resolve().parents[1]
    / "data_files"
    / "validation"
    / "published_house_estimates.csv"
)


@dataclass(frozen=True)
class HouseEstimate:
    """One house's published ten-year score of a reform, as the CSV states it."""

    policy_id: str
    estimator: str
    document: str
    url: str
    window: str
    value_billions: float
    note: str


@lru_cache(maxsize=1)
def _house_estimates() -> tuple[HouseEstimate, ...]:
    with HOUSE_ESTIMATES_PATH.open(encoding="utf-8") as handle:
        body = (line for line in handle if not line.startswith("#"))
        return tuple(
            HouseEstimate(
                policy_id=row["policy_id"].strip(),
                estimator=row["estimator"].strip(),
                document=row["document"].strip(),
                url=row["url"].strip(),
                window=row["window"].strip(),
                value_billions=float(row["value_billions"]),
                note=row["note"].strip(),
            )
            for row in csv.DictReader(body)
        )


def house_estimates_for(policy_id: str) -> tuple[HouseEstimate, ...]:
    """The published scores of ``policy_id``, or ``()`` when fewer than two.

    One house is a target, not a spread, so a single row draws nothing.
    """
    rows = tuple(row for row in _house_estimates() if row.policy_id == policy_id)
    return rows if len(rows) >= 2 else ()


def house_strip(
    *,
    policy_id: str,
    policy: Any,
    model_billions: float,
    fitted_target_billions: float | None = None,
) -> dict[str, Any] | None:
    """One proposal's place among the houses that scored it, as JSON.

    A published range is a direct score of this reform, so it is drawn as that
    range and — when the ledger names two houses — those two bounds. The
    per-point conversion of a different rate step is not drawn beside it: that
    put Tax Foundation's scaled 28% yield and Tax Foundation's own 15% score
    on one strip. A statutory-rate change with no such range still gets the
    converted record. ``None`` when neither exists, so the page draws nothing.
    """
    estimates: list[dict[str, Any]] = []
    subject = ""
    window = ""
    basis = ""
    caveat = ""
    published = published_range_for(policy_id)
    span = None
    if published is not None:
        houses, label = _direct_range(published)
        for house in houses:
            house["calibrated"] = _calibrated_to(house["estimator"], policy)
        estimates = houses
        subject = "Published scores of this reform"
        span = {
            "low_billions": published.low_billions,
            "high_billions": published.high_billions,
            "source_name": published.source_name,
            "source_document": published.source_document,
            "label": label,
        }
    elif houses_published := house_estimates_for(policy_id):
        subject = "Published scores of this reform"
        windows = sorted({row.window.removeprefix("FY") for row in houses_published})
        basis = "conventional ten-year scores, as each house printed them"
        caveat = " ".join(
            f"{row.estimator}: {row.note}" for row in houses_published if row.note
        )
        if len(windows) == 1:
            window = f"FY{windows[0]}"
        else:
            priced = "; ".join(
                f"{row.estimator} FY{row.window.removeprefix('FY')}"
                for row in houses_published
            )
            caveat = (
                f"The houses price different ten-year windows ({priced}), and "
                f"the figures are not adjusted to one. {caveat}"
            ).strip()
        for row in houses_published:
            estimates.append(
                {
                    "estimator": row.estimator,
                    "document": row.document,
                    "url": row.url,
                    "window": row.window,
                    "value_billions": row.value_billions,
                    "fitted": (
                        fitted_target_billions is not None
                        and abs(row.value_billions - fitted_target_billions) < 5.0
                    ),
                    "calibrated": False,
                }
            )
    else:
        rate = _rate_change_pp(policy)
        if rate:
            bundled = tuple(
                label
                for attribute, label in _BUNDLED_FIELDS
                if getattr(policy, attribute, None)
            )
            converted = corporate_estimator_range(
                rate_change_pp=rate, model_billions=model_billions, bundled=bundled
            )
            if converted is not None:
                subject = converted.subject
                window = converted.window
                basis = converted.basis
                caveat = converted.caveat
                for estimate in converted.estimates:
                    # The scorecard rounds a published total (Treasury's
                    # -$1,349.9B is carried as -$1,347B). A few billion still
                    # names that house.
                    fitted = (
                        fitted_target_billions is not None
                        and abs(estimate.value_billions - fitted_target_billions) < 5.0
                    )
                    estimates.append(
                        {
                            "estimator": estimate.estimator,
                            "document": estimate.document,
                            "value_billions": estimate.value_billions,
                            "fitted": fitted,
                            # The credit factor is set from these houses' 2024
                            # scores, and this record holds their newer ones.
                            "calibrated": False,
                        }
                    )
    if not estimates and span is None:
        return None
    if _uses_corporate_credit_factor(policy):
        caveat = f"{_CORPORATE_CALIBRATION_NOTE} {caveat}".strip()
    return {
        "policy_id": policy_id,
        "model_billions": model_billions,
        "subject": subject,
        "window": window,
        "basis": basis,
        "caveat": caveat,
        "estimates": estimates,
        "range": span,
    }
