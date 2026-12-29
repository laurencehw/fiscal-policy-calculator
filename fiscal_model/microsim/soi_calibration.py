"""
SOI calibration: compare microsim aggregates to IRS Statistics of Income.

A microsim is only as credible as its calibration. This module computes
bracket-level aggregates from a tax-unit microdata file, compares them
against IRS SOI Table 1.1 for the same year, and reports the deltas
that will surface in downstream scoring.

Three flows are supported:

1. **Read-only comparison** — ``calibrate_to_soi`` returns a structured
   report showing, for each AGI bracket, how many returns and how much
   total AGI the microsim has vs. SOI. The report is what the validation
   tab and CI should cite.

2. **Ratio reweighting** — ``reweight_to_soi`` scales tax-unit weights
   within each bracket so the weighted sum matches SOI. This is a first-
   pass reweighter (no raking, no entropy objective); a full implementation
   would use iterative proportional fitting. Use this as scaffolding —
   the rough correction is better than nothing, but it does not match
   the precision of a full calibration suite like taxdata's.

3. **Cell calibration** — ``calibrate_cells_to_soi`` calibrates weights
   within every (AGI class x filing status) cell of IRS SOI Table 1.2 so
   that *both* the cell's return count and its AGI are hit, by an
   entropy-minimising exponential tilt. A class can also be asked for other
   numbers of returns, such as those with a child credit, and for amounts, such
   as its pensions. The household file that every page reads is matched this way
   (:func:`fiscal_model.microsim.population.match_to_returns`).
   See ``planning/lanes/R6_microdata_cell_calibration.md``,
   ``planning/lanes/REVIEW_children_on_returns.md``,
   ``planning/lanes/REVIEW_workers_without_children.md`` and
   ``planning/lanes/REVIEW_income_mix.md``.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from typing import Any, NamedTuple

import numpy as np
import pandas as pd

from fiscal_model.data.irs_soi import IRSSOIData, TaxBracketData
from fiscal_model.microsim.top_tail import SYNTHETIC_SOURCE_LABEL

logger = logging.getLogger(__name__)


# Bracket edges (lower bound) used when collapsing microdata AGI into
# buckets that approximately line up with SOI Table 1.1. Using a small,
# fixed set of buckets makes calibration comparable across years even
# when SOI re-cuts its internal reporting.
DEFAULT_CALIBRATION_BRACKETS = (
    0,
    15_000,
    30_000,
    50_000,
    75_000,
    100_000,
    200_000,
    500_000,
    1_000_000,
    10_000_000,  # informal cap; everything above lands in the top bucket
)


# ---------------------------------------------------------------------------
# Data containers
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class BracketComparison:
    """Single-bracket comparison row."""

    lower: float
    upper: float | None
    microsim_returns: float
    soi_returns: float
    microsim_agi_billions: float
    soi_agi_billions: float

    @property
    def returns_ratio(self) -> float | None:
        if self.soi_returns <= 0:
            return None
        return self.microsim_returns / self.soi_returns

    @property
    def agi_ratio(self) -> float | None:
        if self.soi_agi_billions <= 0:
            return None
        return self.microsim_agi_billions / self.soi_agi_billions


@dataclass
class CalibrationReport:
    """Full SOI calibration report for one year."""

    year: int
    brackets: list[BracketComparison] = field(default_factory=list)

    @property
    def total_microsim_returns(self) -> float:
        return sum(b.microsim_returns for b in self.brackets)

    @property
    def total_soi_returns(self) -> float:
        return sum(b.soi_returns for b in self.brackets)

    @property
    def total_microsim_agi_billions(self) -> float:
        return sum(b.microsim_agi_billions for b in self.brackets)

    @property
    def total_soi_agi_billions(self) -> float:
        return sum(b.soi_agi_billions for b in self.brackets)

    def summary(self) -> dict[str, float]:
        return {
            "year": float(self.year),
            "total_microsim_returns_millions": self.total_microsim_returns / 1e6,
            "total_soi_returns_millions": self.total_soi_returns / 1e6,
            "total_microsim_agi_trillions": self.total_microsim_agi_billions / 1000.0,
            "total_soi_agi_trillions": self.total_soi_agi_billions / 1000.0,
            "returns_coverage_pct": (
                100.0 * self.total_microsim_returns / self.total_soi_returns
                if self.total_soi_returns > 0
                else 0.0
            ),
            "agi_coverage_pct": (
                100.0 * self.total_microsim_agi_billions / self.total_soi_agi_billions
                if self.total_soi_agi_billions > 0
                else 0.0
            ),
        }

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {
                    "AGI lower": b.lower,
                    "AGI upper": b.upper,
                    "Microsim returns (M)": b.microsim_returns / 1e6,
                    "SOI returns (M)": b.soi_returns / 1e6,
                    "Returns ratio (sim/SOI)": b.returns_ratio,
                    "Microsim AGI ($B)": b.microsim_agi_billions,
                    "SOI AGI ($B)": b.soi_agi_billions,
                    "AGI ratio (sim/SOI)": b.agi_ratio,
                }
                for b in self.brackets
            ]
        )


# ---------------------------------------------------------------------------
# Core calibration / reweighting
# ---------------------------------------------------------------------------


def _in_bracket(agi: pd.Series, lower: float, upper: float | None) -> pd.Series:
    """Which incomes are in a bracket. The one that begins at zero has the losses too, as the
    IRS's class without adjusted gross income does."""
    here = agi >= lower if lower > 0.0 else pd.Series(True, index=agi.index)
    return here if upper is None else here & (agi < upper)


def _aggregate_microdata_by_bracket(
    microdata: pd.DataFrame,
    brackets: tuple[float, ...],
) -> list[tuple[float, float | None, float, float]]:
    """Return ``[(lower, upper_or_None, returns, agi_billions), ...]``."""
    if "agi" not in microdata.columns or "weight" not in microdata.columns:
        raise ValueError(
            "Microdata must include 'agi' and 'weight' columns. See "
            "fiscal_model/data/cps_asec.py for the required schema."
        )

    rows: list[tuple[float, float | None, float, float]] = []
    for idx, lower in enumerate(brackets):
        upper = brackets[idx + 1] if idx + 1 < len(brackets) else None
        slice_ = microdata.loc[_in_bracket(microdata["agi"], lower, upper)]
        returns = float(slice_["weight"].sum())
        agi_b = float((slice_["agi"] * slice_["weight"]).sum() / 1e9)
        rows.append((float(lower), float(upper) if upper is not None else None, returns, agi_b))
    return rows


def _aggregate_soi_by_bracket(
    soi_brackets: list[TaxBracketData],
    brackets: tuple[float, ...],
) -> list[tuple[float, float | None, float, float]]:
    """Collapse native SOI brackets into our calibration buckets."""
    # Treat each SOI bracket as its own interval; assign it to the
    # calibration bucket that contains its floor. SOI bucket edges are
    # finer than ours in most years, so this collapses correctly as long
    # as SOI buckets don't straddle calibration edges (they rarely do).
    rows: list[tuple[float, float | None, float, float]] = []
    for idx, lower in enumerate(brackets):
        upper = brackets[idx + 1] if idx + 1 < len(brackets) else None
        returns = 0.0
        agi_b = 0.0
        for bucket in soi_brackets:
            if upper is None:
                in_bucket = bucket.agi_floor >= lower
            else:
                in_bucket = lower <= bucket.agi_floor < upper
            if in_bucket:
                returns += float(bucket.num_returns)
                agi_b += float(bucket.total_agi)
        rows.append((float(lower), float(upper) if upper is not None else None, returns, agi_b))
    return rows


def calibrate_to_soi(
    microdata: pd.DataFrame,
    year: int,
    *,
    brackets: tuple[float, ...] = DEFAULT_CALIBRATION_BRACKETS,
    soi_loader: IRSSOIData | None = None,
) -> CalibrationReport:
    """
    Compare microdata to IRS SOI Table 1.1 and return a structured report.

    Args:
        microdata: Tax-unit DataFrame with ``agi`` and ``weight`` columns.
        year: SOI year to compare against.
        brackets: AGI lower bounds; the last entry becomes an implicit
            open-ended top bucket.
        soi_loader: Optional injected ``IRSSOIData`` (for tests).

    Returns:
        ``CalibrationReport`` with one row per calibration bracket.
    """
    soi_loader = soi_loader or IRSSOIData()
    try:
        soi_brackets = soi_loader.get_bracket_distribution(year)
    except Exception as exc:
        raise RuntimeError(
            f"Could not load SOI Table 1.1 for {year}: {exc}. "
            "Verify fiscal_model/data_files/irs_soi/table_1_1_<year>.csv exists."
        ) from exc

    microsim_rows = _aggregate_microdata_by_bracket(microdata, brackets)
    soi_rows = _aggregate_soi_by_bracket(soi_brackets, brackets)

    comparisons: list[BracketComparison] = []
    for (m_lower, m_upper, m_returns, m_agi), (_s_lower, _s_upper, s_returns, s_agi) in zip(
        microsim_rows, soi_rows, strict=True
    ):
        comparisons.append(
            BracketComparison(
                lower=m_lower,
                upper=m_upper,
                microsim_returns=m_returns,
                soi_returns=s_returns,
                microsim_agi_billions=m_agi,
                soi_agi_billions=s_agi,
            )
        )

    return CalibrationReport(year=year, brackets=comparisons)


def reweight_to_soi(
    microdata: pd.DataFrame,
    year: int,
    *,
    brackets: tuple[float, ...] = DEFAULT_CALIBRATION_BRACKETS,
    soi_loader: IRSSOIData | None = None,
    inplace: bool = False,
) -> pd.DataFrame:
    """
    Scale tax-unit weights within each AGI bracket so the weighted returns
    count matches SOI.

    This is a single-dimension proportional reweight: it fixes the returns
    margin but does not jointly calibrate AGI, wages, or dependents. For a
    production-grade calibrator, use iterative proportional fitting or
    taxdata's entropy-based approach.

    The function is included here so the microsim test harness can fail
    loudly when a microdata file diverges from SOI beyond a tolerance,
    and so the demo microdata can be quickly aligned to SOI aggregates
    for illustration.

    Args:
        inplace: If True, mutate ``microdata`` in place. Otherwise, return
            a shallow copy.

    Returns:
        The (possibly copied) DataFrame with adjusted ``weight`` column.
    """
    if not inplace:
        microdata = microdata.copy()

    report = calibrate_to_soi(
        microdata, year, brackets=brackets, soi_loader=soi_loader
    )

    for bracket in report.brackets:
        if bracket.microsim_returns <= 0 or bracket.soi_returns <= 0:
            continue
        ratio = bracket.soi_returns / bracket.microsim_returns
        # Avoid extreme corrections that would blow up variance.
        ratio = float(np.clip(ratio, 0.1, 10.0))
        mask = _in_bracket(microdata["agi"], bracket.lower, bracket.upper)
        microdata.loc[mask, "weight"] = microdata.loc[mask, "weight"] * ratio

    return microdata


# ---------------------------------------------------------------------------
# Cell calibration (AGI class x filing status, returns AND AGI)
# ---------------------------------------------------------------------------

CELL_MODE_HIT = "count+agi"
CELL_MODE_COUNT_ONLY = "count-only"
CELL_MODE_EMPTY = "empty"
CELL_MODE_NO_TARGET = "no-target"

STATUS_MARRIED = "married"
STATUS_HOH = "hoh"
STATUS_SINGLE = "single"

# Newton tolerance (relative to the cell target) and the acceptance check the
# solved weights must pass before a cell is reported as ``count+agi``.
_TILT_TOLERANCE = 1e-9
_TILT_ACCEPT = 1e-6
_TILT_MAX_ITER = 200
_MIN_ROWS_FOR_TILT = 5
#: A number of returns is met only where at least this many rows can meet it.
_MIN_ROWS_FOR_COUNT = 20
#: The largest exponent of a tilt, so that a search without an answer does not overflow.
_LARGEST_EXPONENT = 60.0


@dataclass(frozen=True)
class CellResult:
    """One (AGI class, filing status) cell of the calibration."""

    agi_class: int
    agi_floor: float
    status: str
    rows: int
    target_returns: float
    target_agi_billions: float
    returns_before: float
    returns_after: float
    agi_billions_before: float
    agi_billions_after: float
    mode: str
    max_weight_ratio: float

    @property
    def returns_ratio_before(self) -> float | None:
        return self.returns_before / self.target_returns if self.target_returns > 0 else None

    @property
    def returns_ratio_after(self) -> float | None:
        return self.returns_after / self.target_returns if self.target_returns > 0 else None

    @property
    def agi_ratio_before(self) -> float | None:
        if self.target_agi_billions <= 0:
            return None
        return self.agi_billions_before / self.target_agi_billions

    @property
    def agi_ratio_after(self) -> float | None:
        if self.target_agi_billions <= 0:
            return None
        return self.agi_billions_after / self.target_agi_billions


class ReturnsToCount(NamedTuple):
    """A number of returns to meet in each income class, besides the ones by filing status."""

    name: str
    #: Which rows of the file count.
    rows: np.ndarray
    #: The number to meet in each of the IRS's classes.
    published: np.ndarray


class AmountToMeet(NamedTuple):
    """An amount to meet in each income class: dollars of one kind of income, or children."""

    name: str
    #: What each row of the file has of it.
    amounts: np.ndarray
    #: The amount to meet in each of the IRS's classes, or zero where nothing is asked for.
    published: np.ndarray


@dataclass(frozen=True)
class CountResult:
    """What became of one :class:`ReturnsToCount` in one income class."""

    name: str
    agi_class: int
    agi_floor: float
    rows: int
    target_returns: float
    #: By status and income alone.
    returns_before: float
    returns_after: float
    #: ``False`` where the class has no weights that meet it with everything else.
    met: bool


@dataclass(frozen=True)
class AmountResult:
    """What became of one :class:`AmountToMeet` in one income class."""

    name: str
    agi_class: int
    agi_floor: float
    #: The rows that have any of it.
    rows: int
    target: float
    #: By status and income alone.
    before: float
    after: float
    met: bool


@dataclass
class CellCalibrationDiagnostics:
    """What a cell calibration did, cell by cell and in aggregate.

    Coverage figures compare weighted microdata to SOI Table 1.1's totals over
    *all* AGI classes, including the "no AGI" class whose negative total
    ($-144.2B in TY2023) no non-negative microdata record can represent; that
    class is why AGI coverage after calibration sits just above 100%, not at it.
    """

    year: int
    cells: list[CellResult] = field(default_factory=list)
    counts: list[CountResult] = field(default_factory=list)
    amounts: list[AmountResult] = field(default_factory=list)
    collapse_unmarried_from_class: int | None = None
    returns_coverage_before_pct: float = 0.0
    returns_coverage_after_pct: float = 0.0
    agi_coverage_before_pct: float = 0.0
    agi_coverage_after_pct: float = 0.0
    effective_sample_size_before: float = 0.0
    effective_sample_size_after: float = 0.0
    max_weight_ratio: float = 0.0
    min_weight_ratio: float = 0.0

    @property
    def cells_hit(self) -> int:
        return sum(1 for c in self.cells if c.mode == CELL_MODE_HIT)

    @property
    def cells_count_only(self) -> int:
        return sum(1 for c in self.cells if c.mode == CELL_MODE_COUNT_ONLY)

    @property
    def cells_empty(self) -> int:
        return sum(1 for c in self.cells if c.mode == CELL_MODE_EMPTY)

    @property
    def cells_no_target(self) -> int:
        return sum(1 for c in self.cells if c.mode == CELL_MODE_NO_TARGET)

    @property
    def empty_cells(self) -> list[CellResult]:
        return [c for c in self.cells if c.mode == CELL_MODE_EMPTY]

    @property
    def count_only_cells(self) -> list[CellResult]:
        return [c for c in self.cells if c.mode == CELL_MODE_COUNT_ONLY]

    @property
    def missed_counts(self) -> list[CountResult]:
        """Numbers of returns that a class could not meet beside its statuses and income."""
        return [c for c in self.counts if not c.met]

    @property
    def missed_amounts(self) -> list[AmountResult]:
        """Amounts that a class could not meet beside everything else."""
        return [amount for amount in self.amounts if not amount.met]

    @property
    def unrepresented_returns(self) -> float:
        """SOI returns sitting in cells with no microdata record at all."""
        return sum(c.target_returns for c in self.empty_cells)

    def summary(self) -> dict[str, Any]:
        return {
            "year": self.year,
            "cells": len(self.cells),
            "cells_hit": self.cells_hit,
            "cells_count_only": self.cells_count_only,
            "cells_empty": self.cells_empty,
            "cells_no_target": self.cells_no_target,
            "counts_met": len(self.counts) - len(self.missed_counts),
            "counts_missed": len(self.missed_counts),
            "amounts_met": len(self.amounts) - len(self.missed_amounts),
            "amounts_missed": len(self.missed_amounts),
            "returns_coverage_before_pct": self.returns_coverage_before_pct,
            "returns_coverage_after_pct": self.returns_coverage_after_pct,
            "agi_coverage_before_pct": self.agi_coverage_before_pct,
            "agi_coverage_after_pct": self.agi_coverage_after_pct,
            "effective_sample_size_before": self.effective_sample_size_before,
            "effective_sample_size_after": self.effective_sample_size_after,
            "max_weight_ratio": self.max_weight_ratio,
            "min_weight_ratio": self.min_weight_ratio,
            "unrepresented_returns": self.unrepresented_returns,
            "collapse_unmarried_from_class": self.collapse_unmarried_from_class,
        }

    def to_dict(self) -> dict[str, Any]:
        out = self.summary()
        out["cell_detail"] = [
            {**asdict(c), "returns_ratio_after": c.returns_ratio_after, "agi_ratio_after": c.agi_ratio_after}
            for c in self.cells
        ]
        out["count_detail"] = [asdict(c) for c in self.counts]
        out["amount_detail"] = [asdict(amount) for amount in self.amounts]
        return out


def filing_status_cells(microdata: pd.DataFrame) -> np.ndarray:
    """Assign each tax unit to one of SOI's three calibration statuses.

    ``married`` (joint returns) when ``married > 0``; otherwise ``hoh`` when the
    file marks the unit's filer as a head of household; otherwise ``single``. A
    file without that mark counts every unmarried filer with a dependent
    (``dependent_count``, or ``children``) as one.
    """
    married = microdata["married"].to_numpy() > 0
    head = np.zeros(len(microdata), dtype=bool)
    for column in ("head_of_household", "dependent_count", "children"):
        if column in microdata.columns:
            head = microdata[column].to_numpy() > 0
            break
    return np.where(married, STATUS_MARRIED, np.where(head, STATUS_HOH, STATUS_SINGLE))


#: The IRS's filing statuses in each of the three. A married person who files separately has a
#: single filer's brackets and deduction.
IRS_STATUSES: dict[str, tuple[str, ...]] = {
    STATUS_MARRIED: ("joint",),
    STATUS_HOH: ("head_of_household",),
    STATUS_SINGLE: ("single", "separate"),
}


def returns_by_cell(
    year: int, soi_loader: IRSSOIData | None = None
) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """The floors of the IRS's income classes, and its returns in each by calibration status."""
    loader = soi_loader or IRSSOIData()
    floors = np.array([c.agi_floor for c in loader.get_bracket_distribution(year)], dtype=float)
    by_status = loader.get_bracket_distribution_by_status(year)
    returns = {
        ours: np.sum([[c.num_returns for c in by_status[s]] for s in theirs], axis=0, dtype=float)
        for ours, theirs in IRS_STATUSES.items()
    }
    return floors, returns


def _tilt_cell(
    w0: np.ndarray, x: np.ndarray, count: float, agi: float
) -> np.ndarray | None:
    """Solve ``w = w0 * exp(a + b*z)`` so ``sum(w) = count`` and ``sum(w*x) = agi``.

    Entropy-minimising calibration with a linear constraint on AGI (``z`` is
    within-cell standardised AGI). Returns ``None`` when no such tilt exists:
    too few rows, no spread, the target mean outside the cell's observed range,
    or Newton failing to converge to the target.
    """
    if x.size < _MIN_ROWS_FOR_TILT or count <= 0:
        return None
    mean = agi / count
    if not (x.min() < mean < x.max()) or float(np.ptp(x)) == 0.0:
        return None
    scale = max(float(x.std()), 1.0)
    z = (x - mean) / scale
    target = np.array([count, 0.0])
    lam = np.array([np.log(count / w0.sum()), 0.0])
    converged = False
    for _ in range(_TILT_MAX_ITER):
        e = w0 * np.exp(lam[0] + lam[1] * z)
        grad = np.array([e.sum() - count, float((e * z).sum())])
        if abs(grad[0]) < _TILT_TOLERANCE * count and abs(grad[1]) < _TILT_TOLERANCE * count:
            converged = True
            break
        hess = np.array(
            [[e.sum(), float((e * z).sum())], [float((e * z).sum()), float((e * z * z).sum())]]
        )
        step = np.linalg.solve(hess, grad)
        objective0 = e.sum() - lam @ target
        t = 1.0
        while t > 1e-6:
            trial = lam - t * step
            e2 = w0 * np.exp(trial[0] + trial[1] * z)
            if e2.sum() - trial @ target <= objective0 + 1e-12 * abs(objective0):
                break
            t /= 2.0
        lam = lam - t * step
    if not converged:
        return None
    w = np.asarray(w0 * np.exp(lam[0] + lam[1] * z), dtype=float)
    if abs(w.sum() - count) > _TILT_ACCEPT * count or abs(float((w * x).sum()) - agi) > _TILT_ACCEPT * abs(agi):
        return None
    return w


def meet_totals(w0: np.ndarray, columns: np.ndarray, totals: np.ndarray) -> np.ndarray | None:
    """The weights nearest to ``w0``, in entropy, whose sums over ``columns`` are ``totals``.

    They are ``w0 * exp(columns @ m)`` with one number ``m`` for each column, which Newton's
    method finds. ``None`` where there are no such weights.
    """
    size = len(totals)
    close = _TILT_TOLERANCE * max(float(np.abs(totals).max()), 1.0)

    def weights(m: np.ndarray) -> np.ndarray:
        exponent = np.clip(columns @ m, -_LARGEST_EXPONENT, _LARGEST_EXPONENT)
        return np.asarray(w0 * np.exp(exponent), dtype=float)

    def distance(m: np.ndarray) -> float:
        return float(weights(m).sum() - m @ totals)

    m = np.zeros(size)
    for _ in range(_TILT_MAX_ITER):
        w = weights(m)
        gap = columns.T @ w - totals
        if float(np.abs(gap).max()) <= close:
            return w
        curvature = (columns * w[:, None]).T @ columns
        steady = 1e-10 * float(np.trace(curvature)) / size * np.eye(size)
        step = np.linalg.solve(curvature + steady, gap)
        part, before = 1.0, distance(m)
        while part > 1e-8 and not distance(m - part * step) <= before + 1e-12 * abs(before):
            part /= 2.0
        m = m - part * step
    return None


def _class_index(agi: np.ndarray, floors: np.ndarray) -> np.ndarray:
    """SOI class index of each AGI. Values below the first floor (negative AGI)
    belong to SOI's first, "no adjusted gross income" class."""
    idx = np.searchsorted(floors, agi, side="right") - 1
    return np.asarray(np.maximum(idx, 0))


def _effective_sample_size(w: np.ndarray) -> float:
    denom = float((w**2).sum())
    return float(w.sum() ** 2 / denom) if denom > 0 else 0.0


class _Cell(NamedTuple):
    """One status in one income class, once its own two targets have been tried."""

    status: str
    rows: np.ndarray
    returns: float
    agi: float
    mode: str


def _cell_result(
    agi_class: int,
    floor: float,
    cell: _Cell,
    agi: np.ndarray,
    w_before: np.ndarray,
    w_after: np.ndarray,
) -> CellResult:
    before, after, income = w_before[cell.rows], w_after[cell.rows], agi[cell.rows]
    positive = before > 0
    ratio = {CELL_MODE_NO_TARGET: 1.0, CELL_MODE_EMPTY: 0.0}.get(cell.mode)
    if ratio is None:
        ratio = float((after[positive] / before[positive]).max()) if positive.any() else 0.0
    return CellResult(
        agi_class=agi_class,
        agi_floor=floor,
        status=cell.status,
        rows=int(cell.rows.sum()),
        target_returns=cell.returns,
        target_agi_billions=cell.agi / 1e9,
        returns_before=float(before.sum()),
        returns_after=float(after.sum()),
        agi_billions_before=float((before * income).sum() / 1e9),
        agi_billions_after=float((after * income).sum() / 1e9),
        mode=cell.mode,
        max_weight_ratio=ratio,
    )


def _meet_counts(
    agi_class: int,
    floor: float,
    cells: Sequence[_Cell],
    counts: Sequence[ReturnsToCount],
    amounts: Sequence[AmountToMeet],
    agi: np.ndarray,
    weights: np.ndarray,
) -> tuple[list[CountResult], list[AmountResult]]:
    """Set the ``weights`` of one income class to ``counts`` and ``amounts`` too, in place.

    What each status of the class already meets is kept.
    """
    met = [cell for cell in cells if cell.mode in (CELL_MODE_HIT, CELL_MODE_COUNT_ONLY)]
    if not met:
        return [], []
    inside = np.logical_or.reduce([cell.rows for cell in met])
    here = np.flatnonzero(inside & (weights > 0))
    asked = [
        count
        for count in counts
        if count.published[agi_class] > 0 and count.rows[here].sum() >= _MIN_ROWS_FOR_COUNT
    ]
    sums = [
        amount
        for amount in amounts
        if amount.published[agi_class] > 0
        and (amount.amounts[here] > 0).sum() >= _MIN_ROWS_FOR_COUNT
    ]
    if not asked and not sums:
        return [], []

    columns, totals = [], []
    for cell in met:
        of_status = cell.rows[here].astype(float)
        columns.append(of_status)
        totals.append(cell.returns)
        if cell.mode == CELL_MODE_HIT:
            spread = max(float(agi[cell.rows].std()), 1.0)
            columns.append(of_status * (agi[here] - cell.agi / cell.returns) / spread)
            totals.append(0.0)
    for count in asked:
        columns.append(count.rows[here].astype(float))
        totals.append(float(count.published[agi_class]))
    returns = sum(cell.returns for cell in met)
    for amount in sums:
        # Counted in what a return has of it on average, so that this total is one of returns too.
        average = max(float(amount.published[agi_class]) / returns, 1.0)
        columns.append(amount.amounts[here] / average)
        totals.append(float(amount.published[agi_class]) / average)

    before = weights[here]
    after = meet_totals(before, np.column_stack(columns), np.array(totals))
    if after is not None:
        weights[here] = after
    counted = [
        CountResult(
            name=count.name,
            agi_class=agi_class,
            agi_floor=floor,
            rows=int(count.rows[here].sum()),
            target_returns=float(count.published[agi_class]),
            returns_before=float(before[count.rows[here]].sum()),
            returns_after=float(weights[here][count.rows[here]].sum()),
            met=after is not None,
        )
        for count in asked
    ]
    summed = [
        AmountResult(
            name=amount.name,
            agi_class=agi_class,
            agi_floor=floor,
            rows=int((amount.amounts[here] > 0).sum()),
            target=float(amount.published[agi_class]),
            before=float(before @ amount.amounts[here]),
            after=float(weights[here] @ amount.amounts[here]),
            met=after is not None,
        )
        for amount in sums
    ]
    return counted, summed


def calibrate_cells_to_soi(
    microdata: pd.DataFrame,
    year: int = 2023,
    *,
    soi_loader: IRSSOIData | None = None,
    collapse_unmarried_from: float | None = None,
    use_agi: bool = True,
    counts: Sequence[ReturnsToCount] = (),
    amounts: Sequence[AmountToMeet] = (),
) -> tuple[pd.DataFrame, CellCalibrationDiagnostics]:
    """Calibrate weights to IRS SOI Table 1.2 by AGI class x filing status.

    For each of SOI's 19 AGI classes and each of ``married`` (joint), ``hoh``
    and ``single`` (with the married who file separately, who have a single
    filer's brackets and deduction), the unit weights in that cell are tilted
    ``w = w0 * exp(a + b*z)`` so the cell's weighted **return count and AGI**
    both equal SOI's. Where the cell's target mean AGI lies outside the cell's
    observed AGI range (or there are fewer than five rows) the cell falls back
    to a count-only rescale and is flagged ``count-only``; a cell with SOI
    returns but no microdata rows is flagged ``empty`` and left unrepresented.
    Nothing is fitted to any benchmark.

    ``counts`` asks each class for more numbers of returns, whatever their status.
    The class is then solved once more as a whole: the tilt gets one more term for
    each number, and every status keeps the returns and the income it has. ``amounts``
    asks for dollars of one kind of income, or for children, in the same way. A number or
    an amount is asked for only where at least 20 rows can meet it. A class without an
    answer stays as it was, and the diagnostics say so.

    Pure and deterministic: no network, no randomness, input not mutated.

    Args:
        microdata: tax-unit frame with ``agi``, ``weight``, ``married`` and
            (optionally) ``dependent_count`` / ``children``.
        year: SOI year (Tables 1.1 and 1.2 must exist for it).
        soi_loader: injectable ``IRSSOIData``.
        collapse_unmarried_from: AGI floor from which ``hoh`` and ``single``
            are one cell. Synthetic top-tail records carry only married /
            unmarried, so by default this is the floor of the lowest class
            holding any ``soi_pareto_augmented`` row; ``None`` with no
            synthetic rows means no collapse.
        use_agi: ``False`` rescales to counts only (post-stratification).
        counts: numbers of returns to meet besides the ones by status.
        amounts: amounts to meet besides all income.

    Returns:
        ``(calibrated_df, diagnostics)``. ``household_weight`` is untouched.
    """
    for column in ("agi", "weight", "married"):
        if column not in microdata.columns:
            raise ValueError(f"cell calibration needs a {column!r} column")
    loader = soi_loader or IRSSOIData()
    try:
        classes = loader.get_bracket_distribution(year)
        by_status = loader.get_bracket_distribution_by_status(year)
    except Exception as exc:
        raise RuntimeError(
            f"Could not load SOI Tables 1.1/1.2 for {year}: {exc}."
        ) from exc

    floors = np.array([c.agi_floor for c in classes], dtype=float)
    n_classes = len(classes)

    out = microdata.copy()
    agi = out["agi"].to_numpy(dtype=float)
    w_before = out["weight"].to_numpy(dtype=float)
    w_after = w_before.copy()
    cls = _class_index(agi, floors)
    status = filing_status_cells(out)

    collapse_cls: int | None = None
    if collapse_unmarried_from is not None:
        collapse_cls = int(_class_index(np.array([collapse_unmarried_from]), floors)[0])
        if floors[collapse_cls] < collapse_unmarried_from:
            collapse_cls += 1
    elif "source" in out.columns:
        synthetic = (out["source"] == SYNTHETIC_SOURCE_LABEL).to_numpy()
        if synthetic.any():
            collapse_cls = int(cls[synthetic].min())
    if collapse_cls is not None:
        status = np.where((cls >= collapse_cls) & (status == STATUS_HOH), STATUS_SINGLE, status)

    def _cell_targets(i: int) -> list[tuple[str, float, float]]:
        def total(*statuses: str) -> tuple[float, float]:
            rows = [by_status[s][i] for status in statuses for s in IRS_STATUSES[status]]
            return sum(r.num_returns for r in rows), sum(r.total_agi for r in rows) * 1e9

        married = (STATUS_MARRIED, *total(STATUS_MARRIED))
        if collapse_cls is not None and i >= collapse_cls:
            return [married, (STATUS_SINGLE, *total(STATUS_HOH, STATUS_SINGLE))]
        return [
            married,
            (STATUS_HOH, *total(STATUS_HOH)),
            (STATUS_SINGLE, *total(STATUS_SINGLE)),
        ]

    cells: list[CellResult] = []
    met_counts: list[CountResult] = []
    met_amounts: list[AmountResult] = []
    for i in range(n_classes):
        solved: list[_Cell] = []
        for st, n_target, a_target in _cell_targets(i):
            mask = (cls == i) & (status == st)
            w0 = w_before[mask]
            r_before = float(w0.sum())
            if n_target <= 0:
                mode = CELL_MODE_NO_TARGET
            elif not mask.any() or r_before <= 0:
                mode = CELL_MODE_EMPTY
            else:
                tilted = (
                    _tilt_cell(w0, agi[mask], n_target, a_target)
                    if (use_agi and a_target > 0)
                    else None
                )
                mode = CELL_MODE_HIT
                if tilted is None:
                    tilted = w0 * (n_target / r_before)
                    mode = CELL_MODE_COUNT_ONLY
                w_after[mask] = tilted
            solved.append(_Cell(st, mask, float(n_target), float(a_target), mode))
        counted, summed = _meet_counts(
            i, float(floors[i]), solved, counts, amounts, agi, w_after
        )
        met_counts.extend(counted)
        met_amounts.extend(summed)
        cells.extend(
            _cell_result(i, float(floors[i]), cell, agi, w_before, w_after) for cell in solved
        )

    out["weight"] = w_after

    soi_returns = float(sum(c.num_returns for c in classes))
    soi_agi_b = float(sum(c.total_agi for c in classes))
    changed = (w_before > 0) & (w_after != w_before)
    ratios = w_after[changed] / w_before[changed] if changed.any() else np.array([1.0])
    diagnostics = CellCalibrationDiagnostics(
        year=year,
        cells=cells,
        counts=met_counts,
        amounts=met_amounts,
        collapse_unmarried_from_class=collapse_cls,
        returns_coverage_before_pct=100.0 * float(w_before.sum()) / soi_returns,
        returns_coverage_after_pct=100.0 * float(w_after.sum()) / soi_returns,
        agi_coverage_before_pct=100.0 * float((w_before * agi).sum() / 1e9) / soi_agi_b,
        agi_coverage_after_pct=100.0 * float((w_after * agi).sum() / 1e9) / soi_agi_b,
        effective_sample_size_before=_effective_sample_size(w_before),
        effective_sample_size_after=_effective_sample_size(w_after),
        max_weight_ratio=float(ratios.max()),
        min_weight_ratio=float(ratios.min()),
    )
    return out, diagnostics


__all__ = [
    "CELL_MODE_COUNT_ONLY",
    "CELL_MODE_EMPTY",
    "CELL_MODE_HIT",
    "CELL_MODE_NO_TARGET",
    "DEFAULT_CALIBRATION_BRACKETS",
    "AmountResult",
    "AmountToMeet",
    "BracketComparison",
    "CalibrationReport",
    "CellCalibrationDiagnostics",
    "CellResult",
    "CountResult",
    "ReturnsToCount",
    "calibrate_cells_to_soi",
    "calibrate_to_soi",
    "filing_status_cells",
    "meet_totals",
    "returns_by_cell",
    "reweight_to_soi",
]
