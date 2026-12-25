"""CBO spending options offered on Build as list prices.

Sixteen options from CBO's *Options for Reducing the Deficit: 2027 to 2036*
(publication 62259, December 2026) and one from the 2024 volume (publication
60557) that the new one no longer prints. They give Build a spending side: until
the first ten arrived, a position that asked for spending cuts had almost nothing
to pick (6 Dec 2026 review, finding 6).

Every figure is CBO's own ten-year amount, read from a transcribed table and never
retyped: ``data_files/spending_options/cbo_options_2027_2036.csv`` for the new
volume, whose header states which options qualify, and
``data_files/validation/cbo_options_2025_2034_alternatives.csv`` for the old row.
CBO measured the new ones against its February 2026 baseline, which is Build's own.
These are **score-only** rows. Build quotes them as list prices, and the engine
does not run them.

The values tags are **asserted, not measured**: the distribution engine has no
outlay side. ``tag_note`` says why each was set as it is.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

TABLE_PATH = Path(__file__).parent / "data_files" / "spending_options" / "cbo_options_2027_2036.csv"
FIRST_YEAR, LAST_YEAR = 2027, 2036

SOURCE_DATE = "2026-12"
AREA = "Spending (CBO options)"

#: The row that keeps CBO's December 2024 figure.
SOURCE_2024 = "CBO, Options 2025-2034"
SOURCE_DATE_2024 = "2024-12"
SOURCE_URL_2024 = "https://www.cbo.gov/publication/60557"
BASELINE_NOTE_2024 = (
    "CBO's figure is measured against its June 2024 baseline, before the 2025 "
    "reconciliation law; that law did not change this program"
)


@dataclass(frozen=True)
class SpendingOption:
    build_id: str
    label: str
    channels: frozenset[str]
    tags: dict[str, str] = field(default_factory=dict)
    tag_note: str = ""
    #: ``(option number, alternative id)`` in the December 2024 volume, for a row
    #: the December 2026 one does not price.
    option_2024: tuple[int, str] | None = None


@dataclass(frozen=True)
class PublishedOption:
    """One row of the December 2026 table, as CBO prints it (minus lowers the deficit)."""

    option_number: int
    title: str
    #: What the alternative behind the figure does, in plain words.
    design: str
    starts: str
    #: ``outlays`` or ``deficit``: the line the figure comes from.
    measure: str
    by_year: dict[int, float]
    total_billions: float
    url: str


def _tags(base: str, progressivity: str, generational: str = "current") -> dict[str, str]:
    return {
        "direction": "cut_spending",
        "progressivity": progressivity,
        "govt_size": "shrink",
        "base": base,
        "generational": generational,
    }


_MEDICAID_NOTE = (
    "Medicaid covers people with low incomes, and CBO expects states to respond by enrolling "
    "fewer of them, dropping some services and paying providers less."
)
_NEW_BENEFICIARIES_NOTE = (
    "It spares people who are already eligible, and it leaves the trust fund stronger for those "
    "who come later, so the generations tag is mixed."
)

#: In the order Build lists them: one program after another.
SPENDING_OPTIONS: tuple[SpendingOption, ...] = (
    SpendingOption(
        "medicare-part-b-premiums",
        "✂️ Raise Medicare Part B Premiums",
        frozenset({"medicare"}),
        _tags("transfer", "regressive"),
        "A flat premium is a larger share of income for lower-income enrollees.",
    ),
    SpendingOption(
        "medicare-advantage-benchmarks",
        "✂️ Reduce Medicare Advantage Benchmarks",
        frozenset({"medicare"}),
        _tags("transfer", "neutral"),
        "Paid to insurers; how much reaches enrollees as lost extra benefits is not measured.",
    ),
    SpendingOption(
        "medicare-hospital-outpatient",
        "✂️ Cut Medicare Payments to Hospital Outpatient Departments",
        frozenset({"medicare"}),
        _tags("transfer", "neutral"),
        "Paid to hospitals; no share for households is measured.",
    ),
    SpendingOption(
        "medicare-graduate-education",
        "✂️ Limit Medicare's Payments for Graduate Medical Education",
        frozenset({"medicare"}),
        _tags("transfer", "neutral"),
        "Paid to teaching hospitals; no share for households is measured.",
    ),
    SpendingOption(
        "medicare-340b-drugs",
        "✂️ Cut Medicare Payments for 340B Hospital Drugs",
        frozenset({"medicare"}),
        _tags("transfer", "neutral"),
        "Paid to hospitals; no share for households is measured.",
    ),
    SpendingOption(
        "medicaid-per-enrollee-caps",
        "✂️ Cap Federal Medicaid Spending per Enrollee",
        frozenset({"medicaid"}),
        _tags("transfer", "regressive"),
        _MEDICAID_NOTE,
    ),
    SpendingOption(
        "medicaid-matching-floor",
        "✂️ Remove Medicaid's 50% Floor on Federal Matching",
        frozenset({"medicaid"}),
        _tags("transfer", "regressive"),
        _MEDICAID_NOTE,
    ),
    SpendingOption(
        "social-security-uniform-benefit",
        "✂️ Set a Uniform Social Security Benefit for New Beneficiaries",
        frozenset({"social_security_benefits"}),
        _tags("payroll", "progressive", "mixed"),
        "In CBO's own table, for people born in the 1970s, the average benefit at 65 rises 29 "
        "percent in the lowest fifth of lifetime earnings, and falls 33 percent in the middle "
        "fifth and 55 percent in the highest. " + _NEW_BENEFICIARIES_NOTE,
    ),
    SpendingOption(
        "social-security-high-earner-benefits",
        "✂️ Reduce Social Security Benefits for High Earners",
        frozenset({"social_security_benefits"}),
        _tags("payroll", "progressive", "mixed"),
        "In CBO's own table, for people born in the 1970s, the average benefit at 65 falls 26 "
        "percent in the highest fifth of lifetime earnings, 10 percent in the middle fifth and "
        "almost nothing in the lowest. " + _NEW_BENEFICIARIES_NOTE,
    ),
    SpendingOption(
        "social-security-retirement-age",
        "✂️ Raise the Full Retirement Age for Social Security",
        frozenset({"social_security_benefits"}),
        _tags("payroll", "regressive", "mixed"),
        "An across-the-board benefit cut weighs more on people who rely on Social Security. "
        + _NEW_BENEFICIARIES_NOTE,
    ),
    SpendingOption(
        "chained-cpi-mandatory",
        "✂️ Index Social Security and Other Benefits to Chained CPI",
        frozenset({"social_security_benefits"}),
        _tags("payroll", "regressive", "mixed"),
        "A smaller cost-of-living adjustment cuts every beneficiary's benefit by the same share. "
        "The cut builds up over years of retirement and leaves the trust fund stronger for those "
        "who come later, so the generations tag is mixed.",
    ),
    SpendingOption(
        "va-disability-means-test",
        "✂️ Means-Test VA Disability Compensation",
        frozenset({"veterans"}),
        _tags("transfer", "progressive"),
        "Means-testing removes benefits from higher-income households only.",
    ),
    SpendingOption(
        "defense-budget-cut",
        "✂️ Reduce the Defense Department's Annual Budget",
        frozenset({"defense"}),
        _tags("defense", "neutral"),
        "Government purchases, not payments to households; no household incidence is asserted.",
    ),
    SpendingOption(
        # CBO's 2024 title was "Reduce Selected Nondefense Discretionary Spending".
        # Both volumes cut the same education and transportation grants by a third.
        "nondefense-discretionary-cut",
        "✂️ Cut Education and Transportation Grants to States by a Third",
        frozenset({"nondefense_discretionary"}),
        _tags("discretionary", "neutral"),
        "Paid to governments; who bears the cut depends on how states respond.",
    ),
    SpendingOption(
        "state-local-grants",
        "✂️ Reduce Certain Grants to State and Local Governments",
        frozenset({"nondefense_discretionary"}),
        _tags("discretionary", "neutral"),
        "Paid to governments; who bears the cut depends on how states respond.",
        option_2024=(43, "43.12"),
    ),
    SpendingOption(
        "international-affairs-funding",
        "✂️ Reduce International Affairs Funding",
        frozenset({"nondefense_discretionary"}),
        _tags("discretionary", "neutral"),
        "Spending abroad; no US household incidence is asserted.",
    ),
    SpendingOption(
        "national-service-funding",
        "✂️ End Funding for National Community Service",
        frozenset({"nondefense_discretionary"}),
        _tags("discretionary", "neutral"),
        "Program funding; no household incidence is asserted.",
    ),
)

CHANNEL_LABELS: dict[str, str] = {
    "medicare": "Medicare",
    "medicaid": "Medicaid",
    "social_security_benefits": "Social Security benefits",
    "veterans": "veterans' benefits",
    "defense": "the defense budget",
    "nondefense_discretionary": "nondefense discretionary spending",
}


def _amount(cell: str) -> float:
    """CBO prints "*" for an amount too small to show."""
    return 0.0 if cell == "*" else float(cell)


@cache
def published_options() -> dict[str, PublishedOption]:
    """The December 2026 table, keyed by build id."""
    with TABLE_PATH.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(line for line in fh if not line.startswith("#")))
    return {
        row["build_id"]: PublishedOption(
            option_number=int(row["option"]),
            title=row["title"],
            design=row["design"],
            starts=row["starts"],
            measure=row["measure"],
            by_year={
                year: _amount(row[f"fy{year}"]) for year in range(FIRST_YEAR, LAST_YEAR + 1)
            },
            total_billions=float(row["total"]),
            url=f"https://www.cbo.gov/budget-options/{row['page_id']}",
        )
        for row in rows
    }


def _figure_2024(option_number: int, alternative_id: str) -> tuple[float, str]:
    """``(ten-year deficit effect, CBO's title)`` from the December 2024 volume."""
    from fiscal_model.validation.cbo_options import get_alternative, get_option

    alternative = get_alternative(alternative_id)
    if alternative is None or alternative.option_number != option_number:
        raise KeyError(f"no CBO alternative {alternative_id} for option {option_number}")
    record = get_option(option_number)
    title = record.title if record else f"CBO Option {option_number}"
    return -round(float(alternative.savings_10yr_billions), 1), title


def score_map_entry(option: SpendingOption) -> dict[str, object]:
    """One ``CBO_SCORE_MAP`` row."""
    if option.option_2024 is not None:
        number, alternative_id = option.option_2024
        figure, title = _figure_2024(number, alternative_id)
        return {
            "official_score": figure,
            "source": f"{SOURCE_2024}, Option {number}",
            "source_date": SOURCE_DATE_2024,
            "source_url": SOURCE_URL_2024,
            "notes": f"CBO Option {number}: {title}. {BASELINE_NOTE_2024}",
        }
    row = published_options()[option.build_id]
    return {
        "official_score": row.total_billions,
        "source": f"CBO, Options 2027-2036, Option {row.option_number}",
        "source_date": SOURCE_DATE,
        "source_url": row.url,
        "notes": (
            f"{row.design}. Takes effect in {row.starts}; FY{FIRST_YEAR}-{LAST_YEAR}. "
            f"CBO's title: {row.title}"
        ),
    }


def score_map_entries() -> dict[str, dict[str, object]]:
    """``CBO_SCORE_MAP`` rows for the spending options, keyed by label."""
    return {option.label: score_map_entry(option) for option in SPENDING_OPTIONS}


BY_LABEL: dict[str, SpendingOption] = {option.label: option for option in SPENDING_OPTIONS}
BY_ID: dict[str, SpendingOption] = {option.build_id: option for option in SPENDING_OPTIONS}
