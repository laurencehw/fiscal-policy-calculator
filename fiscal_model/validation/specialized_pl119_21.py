"""
P.L. 119-21 provision-level validation runner (JCT line items).

Phase D, plan §4.3. The targets are individual rows of a published JCT table,
transcribed with page references into
``fiscal_model/data_files/validation/pl119_21_jct_line_items.csv`` by
``scripts/extract_pl119_21_line_items.py``. Its ``--pdf`` mode re-checks every
printed total against the page the row records, **sign included**, so a revenue
loss transcribed as a raiser fails rather than passing on its digits; the one
derived total JCT never prints is reported as unverifiable there and is
cross-checked against JCT's own chapter subtotal instead.

Source
------
Joint Committee on Taxation, **JCX-35-25** (1 July 2025), estimated revenue
effects of the tax provisions in Title VII of the Senate substitute - the text
enacted as P.L. 119-21 - against a present-law baseline. CBO's companion
estimate of the same law (publication 61570, 21 July 2025) is scored against
CBO's **January 2025** baseline, which is the vintage these provisions are
scored on here.

What this measures, and what it does not
----------------------------------------
Every mapped row is a test. The module that owns a provision prices it with the
law's own amounts, against the law before, and nothing in it is set from the
row it is compared with.

* Six rows are parts of the income tax for individuals. ``law_of_2025_lines.py``
  works them out on tax returns, one on top of the other
  (``planning/lanes/REVIEW_law_of_2017_from_returns.md``). The relief from the AMT
  was the last to join them, because ``amt.py`` prices it alone, as if the rest of
  the law had ended (``planning/lanes/REVIEW_minimum_tax_inside_law.md``).
* The row for the estate tax comes from CBO's receipts, through the same file.
* ``tax_expenditures.py`` prices the SALT cap and ``bonus_depreciation.py`` the
  write-off of equipment.

Tips, overtime and car-loan interest stay ``out_of_scope``: lane BL1's module
prices keeping them after 2028 but reads its fiscal-year timing off these same
JCT rows. Provisions the app cannot build - Trump accounts, cost recovery,
section 163(j), the international provisions, and every energy-credit
termination - are recorded ``out_of_scope`` in the CSV with the reason, and are
never scored. The energy terminations are excluded for
**leakage** rather than for a missing feature: the climate module's IRA-repeal
annual is documented as calibrated to reproduce the -$783B IRA-repeal target, so
routing an energy-credit repeal through it would score a constant against the
same reform that set it.

Sign convention: the CSV's ``deficit_effect_10yr_billions`` and
``ScoringResult.total_10_year_cost`` both use deficit effect (positive increases
the deficit), so targets and model output compare directly with no sign flip.
"""

from __future__ import annotations

import csv
import logging
from dataclasses import dataclass
from pathlib import Path

from ..baseline import BaselineVintage
from ..edition import COMPARISON_EDITION, on_edition
from .benchmark_sources import provenance_for
from .core import (
    ValidationResult,
    build_scorer_for_vintage,
    build_validation_result,
    calculate_percent_difference,
)
from .law_of_2025_lines import ESTATE_LINE, GIFT_FLOOR_LINE, enacted_part

logger = logging.getLogger(__name__)

#: The transcribed JCT table.
LINE_ITEMS_CSV = (
    Path(__file__).resolve().parent.parent
    / "data_files"
    / "validation"
    / "pl119_21_jct_line_items.csv"
)

#: The baseline CBO's own estimate of P.L. 119-21 is measured against
#: (publication 61570). Phase D replaced the interpolated January 2025 vintage
#: with figures transcribed from publication 61172 so this is a real choice
#: rather than a label.
PL119_21_VINTAGE = BaselineVintage.CBO_JAN_2025

#: The fiscal year JCX-35-25's own window opens on. The scorer's baseline window
#: is what the model sums over, so it must be JCT's window - **FY2025-2034** -
#: and not the year the provisions take effect. Getting this wrong silently
#: replaces JCT's zero-effect 2025 column with a tenth year of effect in 2035.
#: Every row knows its own first year. The write-off of equipment covers what was
#: acquired after January 19, 2025. The SALT cap's first year, its cap and its
#: incomes come from ``scenarios.SALT_SCORING_BASELINES``.
_SCORER_START_YEAR = 2025

PL119_21_BENCHMARK_KIND = "Sourced line item (JCX-35-25)"

#: The rows of ``law_of_2025_lines.py``: provision id -> the part it prices. A lookup
#: rather than an ``eval`` of the CSV's ``module_path``: the CSV tells a reader what
#: the mapping is, this dict is what the code runs, and
#: :func:`_assert_mapping_matches_csv` fails if they differ.
_ENACTED_PART: dict[str, str] = {
    "pl119_21_rate_extension": "rate_cuts",
    "pl119_21_amt_exemption": "amt_relief",
    "pl119_21_standard_deduction": "standard_deduction",
    "pl119_21_personal_exemption_termination": "exemption_elimination",
    "pl119_21_child_tax_credit": "ctc_expansion",
    "pl119_21_qbi_199a": "passthrough_deduction",
    "pl119_21_estate_gift_exemption": ESTATE_LINE,
    "pl119_21_gift_floor": GIFT_FLOOR_LINE,
}

#: The rows of other modules: provision id -> its factory.
_ENACTED_FACTORY: dict[str, str] = {
    "pl119_21_salt_cap_40k": "fiscal_model.tax_expenditures.create_enacted_salt_cap",
    "pl119_21_full_expensing": "fiscal_model.bonus_depreciation.create_enacted_full_write_off",
}

_ORDER = (
    "The parts are counted one on top of the other, and JCT's table does not say in which order. "
    "The calculator counts the larger AMT exemption right after the tax rates, because the sizes "
    "of JCT's lines in 2024 and in 2025 fit that order."
)

#: What each row leaves out. The enacted figures are from CRS R48611, *Tax
#: Provisions in P.L. 119-21*.
_LIMITATIONS: dict[str, list[str]] = {
    "pl119_21_rate_extension": [
        "The older minimum tax is still in place when the rates are counted, and it takes back "
        "part of what lower rates save. On these returns that tax is smaller than in CBO's tables.",
    ],
    "pl119_21_standard_deduction": [
        _ORDER,
        "Returns with less than $15,000 of income are left out, and CBO counts more returns than "
        "the IRS does. Both make the calculator's figure a few percent smaller.",
    ],
    "pl119_21_personal_exemption_termination": [
        _ORDER,
        "JCT's row also nets a new $6,000 deduction for people 65 and older in 2025 to 2028, and "
        "so does the calculator's.",
    ],
    "pl119_21_child_tax_credit": [
        "The calculator takes a family's income for its earnings in the rule on refunds. The "
        "number of children on the returns is the survey's for 2023, and after that it falls as "
        "fast as CBO projects.",
    ],
    "pl119_21_qbi_199a": [
        "The July 2025 law also lets the deduction phase out over a wider income range and "
        "sets a $400 minimum. The calculator leaves both out, and nobody in it turns wages into "
        "business income to get the deduction.",
    ],
    "pl119_21_estate_gift_exemption": [
        "How much wealth lies between the two exemptions comes from the Tax Policy Center's counts "
        "of taxable estates. They probably have too little between $7 million and $15 million.",
        "Trusts, gifts made before the change and the exemption that a spouse passes on are left "
        "out.",
    ],
    "pl119_21_amt_exemption": [
        _ORDER,
        "The lower rates come first and push more people into the AMT, so they make the relief "
        "worth about three times what it would be on its own.",
        "Of what the AMT adds back to income, the calculator has the standard deduction, personal "
        "exemptions, state and local taxes and work costs, and nothing else. For 2026 it gets "
        "$62B for the older AMT, where CBO projected $76B.",
    ],
    "pl119_21_salt_cap_40k": [
        "The calculator works out who would itemize with and without the cap, from 2023 "
        "tax returns by income class and filing status, on the law's other changes. It adds "
        "no response by people or states, because CBO describes one and gives no size for it.",
        "In 2025 the law lowered taxes, because a $10,000 cap was still in force before it. "
        "The calculator counts $20.9B of that loss in fiscal 2025. The Joint Committee "
        "has $5.1B in 2025 and most of the rest a year later. From 2027 to 2034 the "
        "calculator's total is 3% under the Joint Committee's.",
    ],
    "pl119_21_full_expensing": [
        "What a dollar of deductions saves in tax comes from JCT's lists of tax expenditures. "
        "Between the list of December 2024 and that of December 2025, on the old law and on the "
        "new one, the line for this write-off rises by $292.4 billion over 2026 to 2028. JCT's "
        "estimate of the provision for those three years is $187.8 billion. A calculation tied "
        "to the lists comes out near the lists. JCT says that the two are different measures, "
        "and no document was found that explains a difference of this size.",
        "Total investment stays as CBO projects it, which is JCT's rule for its estimates too.",
    ],
    "pl119_21_gift_floor": [
        "How much itemizers give comes from the IRS's table on 2023. No table was found of how "
        "unequal gifts are. The calculator takes them to be as unequal as the other deductions "
        "of the same group.",
        "Nobody gives less because of the floor.",
        "In 2030 the cap on state and local taxes goes back to $10,000 and many people stop "
        "itemizing. That lowers the calculator's amounts by a fifth. The Joint Committee's go on "
        "rising by about 3% a year.",
    ],
}


@dataclass(frozen=True)
class PL11921LineItem:
    """One row of the transcribed JCX-35-25 table."""

    provision_id: str
    chapter: str
    jct_item: str
    provision: str
    effective: str
    pdf_page: int
    revenue_effect_2025_34_millions: int
    deficit_effect_10yr_billions: float
    mapping_status: str
    module_path: str
    is_reference_row: bool
    extracted_by: str
    note: str


def _read_rows(path: Path) -> list[PL11921LineItem]:
    if not path.exists():
        logger.warning("P.L. 119-21 line-item CSV not found at %s", path)
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        lines = [line for line in handle if not line.startswith("#")]
    reader = csv.DictReader(lines)
    items: list[PL11921LineItem] = []
    for row in reader:
        items.append(
            PL11921LineItem(
                provision_id=row["provision_id"],
                chapter=row["chapter"],
                jct_item=row["jct_item"],
                provision=row["provision"],
                effective=row["effective"],
                pdf_page=int(row["pdf_page"]),
                revenue_effect_2025_34_millions=int(
                    row["revenue_effect_2025_34_millions"]
                ),
                deficit_effect_10yr_billions=float(
                    row["deficit_effect_10yr_billions"]
                ),
                mapping_status=row["mapping_status"],
                module_path=row["module_path"],
                is_reference_row=row["is_reference_row"] == "true",
                extracted_by=row["extracted_by"],
                note=row["note"],
            )
        )
    return items


#: Loaded once at import, like the CBO options battery.
PL119_21_LINE_ITEMS: tuple[PL11921LineItem, ...] = tuple(_read_rows(LINE_ITEMS_CSV))


def mapped_line_items() -> list[PL11921LineItem]:
    """Rows the app can actually build a policy for."""
    return [
        item
        for item in PL119_21_LINE_ITEMS
        if item.mapping_status == "mapped" and not item.is_reference_row
    ]


def out_of_scope_line_items() -> list[PL11921LineItem]:
    """Rows recorded with a reason and deliberately never scored."""
    return [
        item for item in PL119_21_LINE_ITEMS if item.mapping_status == "out_of_scope"
    ]


def reference_line_items() -> list[PL11921LineItem]:
    """Chapter subtotals and the net total, transcribed for cross-checking."""
    return [item for item in PL119_21_LINE_ITEMS if item.mapping_status == "reference"]


def describe_line_item_coverage() -> dict[str, object]:
    """Account for every transcribed row, so none is silently dropped."""
    mapped = mapped_line_items()
    out_of_scope = out_of_scope_line_items()
    reference = reference_line_items()
    accounted = {
        item.provision_id for item in (*mapped, *out_of_scope, *reference)
    }
    return {
        "total": len(PL119_21_LINE_ITEMS),
        "mapped": sorted(item.provision_id for item in mapped),
        "out_of_scope": sorted(item.provision_id for item in out_of_scope),
        "reference": sorted(item.provision_id for item in reference),
        "unaccounted": sorted(
            {item.provision_id for item in PL119_21_LINE_ITEMS} - accounted
        ),
    }


def _assert_mapping_matches_csv() -> list[str]:
    """Return every disagreement between the CSV and what the runner builds."""
    problems: list[str] = []
    mapped = {item.provision_id: item for item in mapped_line_items()}
    for provision_id, item in mapped.items():
        if provision_id in _ENACTED_PART:
            named = f"enacted_part('{_ENACTED_PART[provision_id]}')"
        elif provision_id in _ENACTED_FACTORY:
            named = _ENACTED_FACTORY[provision_id]
        else:
            problems.append(
                f"{provision_id} is 'mapped' in the CSV but has no runner mapping"
            )
            continue
        if named not in item.module_path:
            problems.append(
                f"{provision_id}: CSV module_path {item.module_path!r} does not name "
                f"what the runner uses ({named})"
            )
    problems.extend(
        f"{provision_id} has a runner mapping but is not 'mapped' in the CSV"
        for provision_id in (*_ENACTED_PART, *_ENACTED_FACTORY)
        if provision_id not in mapped
    )
    return problems


@on_edition(COMPARISON_EDITION)
def build_provision_policy(provision_id: str):
    """Build the policy a mapped line item describes."""
    if provision_id == "pl119_21_salt_cap_40k":
        from ..tax_expenditures import create_enacted_salt_cap
        from .scenarios import salt_scoring_inputs

        policy = create_enacted_salt_cap(**salt_scoring_inputs(provision_id))
    elif provision_id == "pl119_21_full_expensing":
        from ..bonus_depreciation import create_enacted_full_write_off

        policy = create_enacted_full_write_off(edition=PL119_21_VINTAGE.value)
    elif provision_id in _ENACTED_PART:
        policy = enacted_part(_ENACTED_PART[provision_id])
    else:
        raise ValueError(f"No module path for P.L. 119-21 provision {provision_id!r}")
    policy.name = f"P.L. 119-21: {provision_id}"
    return policy


@on_edition(COMPARISON_EDITION)
def validate_pl119_21_provision(
    provision_id: str, verbose: bool = True
) -> ValidationResult:
    """Score one mapped provision against its JCT line item."""
    by_id = {item.provision_id: item for item in PL119_21_LINE_ITEMS}
    if provision_id not in by_id:
        raise ValueError(
            f"Unknown P.L. 119-21 provision: {provision_id}. "
            f"Available: {sorted(item.provision_id for item in mapped_line_items())}"
        )
    item = by_id[provision_id]
    if item.mapping_status != "mapped":
        raise ValueError(
            f"{provision_id} is {item.mapping_status!r}, not 'mapped'; it has no "
            "module path and must not be scored."
        )

    policy = build_provision_policy(provision_id)
    # Baseline window = JCT's window (FY2025-2034). Every policy knows its own first year.
    scorer = build_scorer_for_vintage(
        PL119_21_VINTAGE, start_year=_SCORER_START_YEAR, use_real_data=False
    )
    result = scorer.score_policy(policy, dynamic=False)

    validation_result = build_validation_result(
        policy_id=provision_id,
        policy_name=f"P.L. 119-21: {item.provision}",
        official_10yr=item.deficit_effect_10yr_billions,
        official_source="Joint Committee on Taxation",
        model_10yr=result.total_10_year_cost,
        model_first_year=result.final_deficit_effect[0],
        run=result,
        model_parameters={
            # Provenance is not restated here. ``benchmark_sources.py`` is the
            # single authority on where a target came from, and it carries a
            # transcribed record for every row of this block; a runner that
            # asserted its own label could only ever disagree with it.
            "provenance": provenance_for(provision_id),
            "calibrated_to_target": False,
            "jct_document": "JCX-35-25",
            "jct_item": item.jct_item,
            "jct_pdf_page": item.pdf_page,
            "module_path": item.module_path,
            "scoring_vintage": PL119_21_VINTAGE.value,
            "scoring_window": f"FY{_SCORER_START_YEAR}-{_SCORER_START_YEAR + 9}",
            "policy_effective_year": policy.start_year,
        },
        notes=item.note,
        benchmark_date="2025-07",
        benchmark_url="https://www.jct.gov/publications/2025/jcx-35-25/",
        benchmark_kind=PL119_21_BENCHMARK_KIND,
        known_limitations=_LIMITATIONS.get(provision_id),
    )

    if verbose:
        print(f"\n{'=' * 70}")
        print(f"P.L. 119-21 line item: {item.provision}")
        print(f"{'=' * 70}")
        print(f"JCX-35-25 item {item.jct_item} (PDF p. {item.pdf_page})")
        print(
            f"JCT: {item.revenue_effect_2025_34_millions:+,}M revenue "
            f"= ${item.deficit_effect_10yr_billions:+,.1f}B deficit"
        )
        print(f"Model estimate: ${validation_result.model_10yr:+,.1f}B")
        print(
            f"Difference: ${validation_result.difference:+,.1f}B "
            f"({validation_result.percent_difference:+.1f}%)"
        )
        print(f"Rating: {validation_result.accuracy_rating}")
        for limitation in validation_result.known_limitations:
            print(f"  - {limitation}")

    return validation_result


def _error_result(item: PL11921LineItem, exc: Exception) -> ValidationResult:
    """Placeholder row for a provision that failed to score.

    A zero model score against a non-zero target is a 100% miss, not a perfect
    match; reporting 0.0 would let a broken runner sit inside every accuracy
    band.
    """
    official = item.deficit_effect_10yr_billions
    return ValidationResult(
        policy_id=item.provision_id,
        policy_name=f"P.L. 119-21: {item.provision}",
        official_10yr=official,
        official_source="Joint Committee on Taxation",
        model_10yr=0.0,
        model_first_year=0.0,
        difference=-official,
        percent_difference=calculate_percent_difference(0.0, official),
        direction_match=False,
        accuracy_rating="Error",
        model_parameters={
            "provenance": provenance_for(item.provision_id),
            "calibrated_to_target": False,
        },
        notes=f"Model error: {exc!s}",
        benchmark_kind=PL119_21_BENCHMARK_KIND,
        benchmark_date="2025-07",
        benchmark_url="https://www.jct.gov/publications/2025/jcx-35-25/",
        known_limitations=["Model execution failed during this validation run."],
    )


def validate_all_pl119_21(verbose: bool = True) -> list[ValidationResult]:
    """Score every mapped P.L. 119-21 line item."""
    mismatches = _assert_mapping_matches_csv()
    if mismatches:
        raise AssertionError(
            "P.L. 119-21 CSV and runner mapping disagree:\n  - "
            + "\n  - ".join(mismatches)
        )

    if verbose:
        print("\n" + "=" * 70)
        print("P.L. 119-21 PROVISION-LEVEL VALIDATION (JCX-35-25 line items)")
        print("=" * 70)

    results: list[ValidationResult] = []
    for item in mapped_line_items():
        try:
            results.append(
                validate_pl119_21_provision(item.provision_id, verbose=verbose)
            )
        except Exception as exc:  # pragma: no cover - defensive
            logger.exception("P.L. 119-21 provision failed: %s", item.provision_id)
            results.append(_error_result(item, exc))

    if verbose and results:
        errors = [abs(r.percent_difference) for r in results]
        print("\n" + "-" * 70)
        print(f"{len(results)} rows | mean abs error {sum(errors) / len(errors):.1f}%")
        out_of_scope = out_of_scope_line_items()
        print(
            f"{len(out_of_scope)} further provisions recorded out of scope with a "
            "reason and not scored."
        )

    return results


__all__ = [
    "PL119_21_LINE_ITEMS",
    "PL119_21_VINTAGE",
    "PL11921LineItem",
    "build_provision_policy",
    "describe_line_item_coverage",
    "mapped_line_items",
    "out_of_scope_line_items",
    "reference_line_items",
    "validate_all_pl119_21",
    "validate_pl119_21_provision",
]
