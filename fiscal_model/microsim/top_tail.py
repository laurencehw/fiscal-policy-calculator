"""Returns with very high incomes, which the Census survey misses.

The survey caps large amounts and swaps them between people, so the file made from it has 200
returns between $1 million and $1.5 million and 28 above. From $1 million up the IRS counts
0.8 million for 2023, with a sixth of all income. This module adds records in their place, and
:mod:`fiscal_model.microsim.population` puts them into the file that every page reads.

For each of the IRS's income classes from a floor up
----------------------------------------------------
1. The records stand for the IRS's returns in equal parts.
2. Their incomes are spread evenly over the class on a logarithmic scale and scaled to the
   class's own average. The class without a ceiling ends at 30 times its floor.
3. Each has the whole mix of its class, from wages to benefits, as the IRS counts it
   (:mod:`fiscal_model.microsim.income_mix`).

With ``by_status``, the way in use, couples and everybody else have records of their own
(Table 1.2). They replace what the survey has in those classes, and the floor is that of the
lowest class from which every class has fewer than ``min_cps_rows`` of the survey's records.

The records say little about their people. The filer is 55. The state is drawn from those of the
survey's families with incomes from $500,000 up, and each record has the children of one of these
families, couples and others apart. No tax at such incomes depends on the children, but they count
among those on returns. ``source`` marks the records, and adding them a second time replaces the
first ones.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd

from fiscal_model.data.irs_soi import IRSSOIData, TaxBracketData

from .income_mix import columns_of_added_records

SYNTHETIC_SOURCE_LABEL = "soi_pareto_augmented"
DEFAULT_AUGMENTATION_FLOOR = 2_000_000
DEFAULT_RECORDS_PER_BRACKET = 200

# Opt-in ``by_status`` path (see ``augment_top_tail``).
DEFAULT_RECORDS_PER_CELL = 100
# A class counts as "not covered by the survey" when it holds fewer unweighted
# CPS rows than this; the data-derived floor is the lowest class from which
# every higher class is that thin. A class's weights have to meet its returns, its
# income and the amount of each kind of income, and that takes a few hundred rows:
# the 201 between $1 million and $1.5 million would count for about 21 after it.
DEFAULT_MIN_CPS_ROWS = 300
# Household ids for synthetic rows start here, far above any CPS household id,
# so the household layer never merges a synthetic record into a CPS household.
SYNTHETIC_HOUSEHOLD_ID_BASE = 10_000_000
# Fallback state for synthetic rows on the ``by_status`` path, used only when the
# frame has no CPS rows at or above ``SYNTHETIC_STATE_REFERENCE_AGI`` to draw a
# state from (or no ``state_fips`` column). California, as R6's prototype used.
SYNTHETIC_STATE_FIPS = 6
# Synthetic rows on the ``by_status`` path draw ``state_fips`` from the weighted
# state distribution of the CPS rows at or above this AGI -- the reference R6's
# carry-over named before it was measured
# (planning/lanes/R6_microdata_cell_calibration.md section 6). Until R6b every
# synthetic record was stamped California.
SYNTHETIC_STATE_REFERENCE_AGI = 500_000
# What a record takes from one of the same families (planning/lanes/REVIEW_income_mix.md section 8).
_CHILDREN = (
    "children",
    "dependent_count",
    "dependents_under_6",
    "dependents_6_to_16",
    "dependents_age_17",
    "dependents_age_18",
    "dependents_19_and_over",
)


@dataclass(frozen=True)
class AugmentationReport:
    """Summary of what an augmentation run added to a microdata frame."""

    year: int
    floor: float
    brackets_used: int
    synthetic_records: int
    synthetic_weight: float
    synthetic_agi_billions: float


def _incomes_in_class(bracket: TaxBracketData, records: int) -> np.ndarray:
    """``records`` incomes from the floor of a class to its ceiling, scaled to its average.

    They lie evenly on a logarithmic scale. An income that the scaling takes past a limit of the
    class stays at that limit. The class without a ceiling ends at 30 times its floor.
    """
    lower = float(bracket.agi_floor)
    upper = float(bracket.agi_ceiling) if bracket.agi_ceiling is not None else lower * 30.0
    mean = bracket.total_agi * 1e9 / max(bracket.num_returns, 1)
    evenly = (np.arange(records) + 0.5) / records
    incomes = lower * (upper / lower) ** evenly
    return np.asarray(np.clip(incomes * (mean / incomes.mean()), lower, upper))


def _children_of(
    families: pd.DataFrame, married: int, records: int, order: np.ndarray
) -> list[dict[str, int]]:
    """The children of ``records`` of the ``families`` of one status, in ``order``.

    The families are lined up by their number of children and taken in even steps of their
    weight, so that luck does not decide the average.
    """
    columns = [column for column in _CHILDREN if column in families.columns]
    like = families[families["married"] == married].sort_values(columns, kind="stable")
    weight = like["weight"].to_numpy(dtype=float)
    if not weight.sum() > 0:
        return [dict.fromkeys(columns, 0) for _ in range(records)]
    evenly = (np.arange(records) + 0.5) / records
    taken = like[columns].iloc[np.searchsorted(weight.cumsum() / weight.sum(), evenly)]
    return [
        {column: int(number) for column, number in zip(columns, family, strict=True)}
        for family in taken.to_numpy()[order]
    ]


def _row_from_agi(agi: float, weight: float, record_id: int, mix: Mapping[str, float]) -> dict:
    """One record with an income of ``agi``, of which ``mix`` has each column's part."""
    return {
        "id": record_id,
        "weight": weight,
        **{column: part * agi for column, part in mix.items()},
        "unemployment": 0.0,
        "children": 0,
        "married": 1,  # top-income filers skew joint-filing per SOI
        "age_head": 55,
        "agi": agi,
    }


def derive_top_tail_floor(
    microdata: pd.DataFrame,
    brackets: list[TaxBracketData],
    *,
    min_cps_rows: int = DEFAULT_MIN_CPS_ROWS,
) -> float:
    """Data-derived augmentation floor: the AGI floor of the lowest SOI class
    from which *every* class has fewer than ``min_cps_rows`` unweighted CPS rows.

    Returns ``inf`` when even the top class is populated (nothing to add).
    """
    floors = np.array([b.agi_floor for b in brackets], dtype=float)
    agi = microdata["agi"].to_numpy(dtype=float)
    cls = np.maximum(np.searchsorted(floors, agi, side="right") - 1, 0)
    counts = np.bincount(cls, minlength=len(brackets))
    floor_idx = len(brackets)
    for i in range(len(brackets) - 1, -1, -1):
        if counts[i] < min_cps_rows:
            floor_idx = i
        else:
            break
    return float(floors[floor_idx]) if floor_idx < len(brackets) else float("inf")


def _augment_by_status(
    microdata: pd.DataFrame,
    year: int,
    brackets: list[TaxBracketData],
    loader: IRSSOIData,
    *,
    floor: float | None,
    records_per_cell: int,
    min_cps_rows: int,
    seed: int,
) -> tuple[pd.DataFrame, AugmentationReport]:
    """Status-aware augmentation: one synthetic block per (class, married or
    unmarried) cell of SOI Table 1.2, replacing the CPS rows in those classes."""
    if "source" in microdata.columns:
        base = microdata.loc[microdata["source"] != SYNTHETIC_SOURCE_LABEL].copy()
    else:
        base = microdata.copy()
        base["source"] = "cps"

    if floor is None:
        floor = derive_top_tail_floor(base, brackets, min_cps_rows=min_cps_rows)
    by_status = loader.get_bracket_distribution_by_status(year)
    floors = np.array([b.agi_floor for b in brackets], dtype=float)
    target_idx = [i for i, b in enumerate(brackets) if b.agi_floor >= floor]
    if not target_idx:
        return base, AugmentationReport(
            year=year, floor=floor, brackets_used=0, synthetic_records=0,
            synthetic_weight=0.0, synthetic_agi_billions=0.0,
        )

    # The synthetic cells replace whatever CPS rows sit in those classes.
    base_cls = np.maximum(np.searchsorted(floors, base["agi"].to_numpy(dtype=float), side="right") - 1, 0)
    base = base.loc[base_cls < target_idx[0]].copy()

    # Reference rows for the states and the children: the CPS rows at or above the
    # reference AGI that the synthetic cells do NOT replace. Taking them after
    # the drop keeps augmentation idempotent (a second call sees the same rows).
    reference = (
        base.loc[base["agi"].to_numpy(dtype=float) >= SYNTHETIC_STATE_REFERENCE_AGI]
        if "state_fips" in base.columns and "weight" in base.columns
        else base.iloc[0:0]
    )

    next_id = int(base["id"].max()) + 1 if not base.empty else 0
    rows: list[dict] = []
    mixes = columns_of_added_records(year)
    draws = np.random.default_rng(seed)
    order = draws.permutation(records_per_cell)
    children = {
        married: _children_of(reference, married, records_per_cell, order) for married in (1, 0)
    }
    for i in target_idx:
        bracket = brackets[i]
        joint, sep = by_status["joint"][i], by_status["separate"][i]
        hoh, single = by_status["head_of_household"][i], by_status["single"][i]
        unmarried = (hoh, single, sep)
        cells = (
            (1, joint.num_returns, joint.total_agi),
            (0, sum(c.num_returns for c in unmarried), sum(c.total_agi for c in unmarried)),
        )
        for married, n_returns, total_agi in cells:
            if n_returns <= 0:
                continue
            cell_bracket = TaxBracketData(
                year=year,
                agi_floor=bracket.agi_floor,
                agi_ceiling=bracket.agi_ceiling,
                num_returns=n_returns,
                total_agi=total_agi,
                taxable_income=0.0,
                total_tax=0.0,
            )
            weight = n_returns / records_per_cell
            incomes = _incomes_in_class(cell_bracket, records_per_cell)
            for agi, family in zip(incomes, children[married], strict=True):
                persons = 1 + married + family.get("dependent_count", 0)
                row = _row_from_agi(float(agi), weight, next_id, mixes[i])
                row.update(
                    {
                        "household_id": SYNTHETIC_HOUSEHOLD_ID_BASE + next_id,
                        "household_weight": weight,
                        "household_persons": persons,
                        "member_count": persons,
                        "investment_income": row["interest_income"]
                        + row["dividend_income"]
                        + row["capital_gains"],
                        "dependent_count": 0,
                        **family,
                        "married": married,
                        "state_fips": SYNTHETIC_STATE_FIPS,
                        "source": SYNTHETIC_SOURCE_LABEL,
                    }
                )
                rows.append(row)
                next_id += 1

    synthetic = pd.DataFrame(rows)
    reference_weight = (
        reference["weight"].to_numpy(dtype=float)
        if not reference.empty
        else np.zeros(0)
    )
    if len(synthetic) and reference_weight.sum() > 0:
        by_state = (
            pd.Series(reference_weight, index=reference["state_fips"].to_numpy())
            .groupby(level=0)
            .sum()
        )
        synthetic["state_fips"] = draws.choice(
            by_state.index.to_numpy(),
            size=len(synthetic),
            p=(by_state / by_state.sum()).to_numpy(),
        )
    for col in base.columns:
        if col not in synthetic.columns:
            synthetic[col] = 0
    synthetic = synthetic[base.columns]
    combined = pd.concat([base, synthetic], ignore_index=True)
    return combined, AugmentationReport(
        year=year,
        floor=float(floor),
        brackets_used=len(target_idx),
        synthetic_records=len(synthetic),
        synthetic_weight=float(synthetic["weight"].sum()),
        synthetic_agi_billions=float((synthetic["weight"] * synthetic["agi"]).sum() / 1e9),
    )


def augment_top_tail(
    microdata: pd.DataFrame,
    year: int,
    *,
    floor: float | None = None,
    records_per_bracket: int = DEFAULT_RECORDS_PER_BRACKET,
    soi_loader: IRSSOIData | None = None,
    seed: int = 42,
    by_status: bool = False,
    records_per_cell: int = DEFAULT_RECORDS_PER_CELL,
    min_cps_rows: int = DEFAULT_MIN_CPS_ROWS,
) -> tuple[pd.DataFrame, AugmentationReport]:
    """
    Append SOI-derived synthetic high-income records to ``microdata``.

    Args:
        microdata: CPS-derived tax-unit frame (schema per
            :mod:`fiscal_model.data.cps_asec`).
        year: SOI year to pull bracket aggregates from.
        floor: AGI threshold below which SOI brackets are ignored. ``None``
            means :data:`DEFAULT_AUGMENTATION_FLOOR` — or, with
            ``by_status=True``, a floor derived from the data (see
            :func:`derive_top_tail_floor`).
        records_per_bracket: Synthetic records per SOI bracket.
        soi_loader: Injected for tests.
        seed: For the states of the ``by_status`` path, which are drawn, and for which record
            of a class has which children. Nothing else depends on it.
        by_status: **Opt-in.** Add one synthetic block per (AGI class,
            married / unmarried) cell of SOI Table 1.2 instead of one per
            class, drop the CPS rows in the augmented classes (the cells
            replace them), and give every synthetic record its own
            ``household_id`` and a nonzero ``household_weight`` so the
            household layer keeps it. The default path is unchanged and still
            emits married-only records with household id and weight 0.
        records_per_cell: Synthetic records per cell on the ``by_status`` path.
        min_cps_rows: Threshold for the data-derived floor.

    Returns:
        Tuple of ``(augmented_frame, report)``. The augmented frame has
        a ``source`` column distinguishing original from synthetic rows.
    """
    loader = soi_loader or IRSSOIData()
    try:
        brackets = loader.get_bracket_distribution(year)
    except Exception as exc:
        raise RuntimeError(
            f"Cannot augment top tail: IRS SOI {year} unavailable ({exc})."
        ) from exc

    if by_status:
        return _augment_by_status(
            microdata,
            year,
            brackets,
            loader,
            floor=floor,
            records_per_cell=records_per_cell,
            min_cps_rows=min_cps_rows,
            seed=seed,
        )
    if floor is None:
        floor = DEFAULT_AUGMENTATION_FLOOR

    # Strip any prior augmentation so calling this twice is idempotent.
    if "source" in microdata.columns:
        base = microdata.loc[microdata["source"] != SYNTHETIC_SOURCE_LABEL].copy()
    else:
        base = microdata.copy()
        base["source"] = "cps"

    mixes = columns_of_added_records(year)
    target_brackets = [
        (b, mix) for b, mix in zip(brackets, mixes, strict=True) if b.agi_floor >= floor
    ]
    if not target_brackets:
        return base, AugmentationReport(
            year=year,
            floor=floor,
            brackets_used=0,
            synthetic_records=0,
            synthetic_weight=0.0,
            synthetic_agi_billions=0.0,
        )

    next_id = int(base["id"].max()) + 1 if not base.empty else 0
    new_rows: list[dict] = []
    for bracket, mix in target_brackets:
        weight_per_record = bracket.num_returns / max(records_per_bracket, 1)
        agis = _incomes_in_class(bracket, records_per_bracket)
        for agi in agis:
            row = _row_from_agi(float(agi), weight_per_record, next_id, mix)
            row["source"] = SYNTHETIC_SOURCE_LABEL
            new_rows.append(row)
            next_id += 1

    augmented_df = pd.DataFrame(new_rows)
    # Preserve schema compatibility with the CPS frame.
    for col in base.columns:
        if col not in augmented_df.columns:
            augmented_df[col] = 0
    augmented_df = augmented_df[base.columns]

    combined = pd.concat([base, augmented_df], ignore_index=True)

    synth_weight = float(augmented_df["weight"].sum())
    synth_agi_b = float((augmented_df["weight"] * augmented_df["agi"]).sum() / 1e9)

    report = AugmentationReport(
        year=year,
        floor=floor,
        brackets_used=len(target_brackets),
        synthetic_records=len(augmented_df),
        synthetic_weight=synth_weight,
        synthetic_agi_billions=synth_agi_b,
    )
    return combined, report


def filter_source(
    microdata: pd.DataFrame,
    sources: Iterable[str] = ("cps", SYNTHETIC_SOURCE_LABEL),
) -> pd.DataFrame:
    """Convenience: return only rows whose ``source`` is in ``sources``."""
    if "source" not in microdata.columns:
        return microdata
    mask = microdata["source"].isin(list(sources))
    return microdata.loc[mask].copy()


__all__ = [
    "DEFAULT_AUGMENTATION_FLOOR",
    "DEFAULT_MIN_CPS_ROWS",
    "DEFAULT_RECORDS_PER_BRACKET",
    "DEFAULT_RECORDS_PER_CELL",
    "SYNTHETIC_HOUSEHOLD_ID_BASE",
    "SYNTHETIC_SOURCE_LABEL",
    "SYNTHETIC_STATE_FIPS",
    "SYNTHETIC_STATE_REFERENCE_AGI",
    "AugmentationReport",
    "augment_top_tail",
    "derive_top_tail_floor",
    "filter_source",
]
