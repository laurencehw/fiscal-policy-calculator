"""CBO spending options offered on Build as list prices.

Ten options from CBO's *Options for Reducing the Deficit: 2025 to 2034*
(publication 60557, December 2024), chosen so that Build's spending side is
more than one health repeal (6 Dec 2026 review, finding 6: the "Small
government" archetype promised to close the gap on the spending side and had
almost nothing to pick).

Every figure is CBO's own ten-year deficit effect, FY2025-2034, transcribed in
``fiscal_model/data_files/validation/cbo_options_2025_2034_alternatives.csv``
and read from there (``alternative_id`` below), never retyped. These are
**score-only** rows: Build quotes them as list prices and the engine does not
run them. Two rules picked them:

* one unambiguous deficit figure. Options whose headline is a discretionary
  saving with an offsetting mandatory cost CBO prints separately (VA priority
  groups 7 and 8, federal civilian pay) are left out, because adding the
  headline would overstate the saving;
* a program P.L. 119-21 did not rewrite. CBO measured these against its June
  2024 baseline, before the 2025 reconciliation law; options in areas that law
  changed (Medicaid, SNAP, Pell, student loans, crop insurance) are left out,
  because their published figure no longer prices current law.

The values tags are **asserted, not measured**: the distribution engine has no
outlay side. ``tag_note`` says why each was set as it is.
"""

from __future__ import annotations

from dataclasses import dataclass, field

SOURCE = "CBO (pub. 60557)"
SOURCE_DATE = "2024-12"
SOURCE_URL = "https://www.cbo.gov/publication/60557"
AREA = "Spending (CBO options)"
BASELINE_NOTE = (
    "CBO's figure is measured against its June 2024 baseline, before the 2025 "
    "reconciliation law; that law did not change this program"
)


@dataclass(frozen=True)
class SpendingOption:
    build_id: str
    label: str
    option_number: int
    alternative_id: str
    channels: frozenset[str]
    tags: dict[str, str] = field(default_factory=dict)
    tag_note: str = ""


def _tags(base: str, progressivity: str) -> dict[str, str]:
    return {
        "direction": "cut_spending",
        "progressivity": progressivity,
        "govt_size": "shrink",
        "base": base,
        "generational": "current",
    }


SPENDING_OPTIONS: tuple[SpendingOption, ...] = (
    SpendingOption(
        "medicare-part-b-premiums",
        "✂️ Raise Medicare Part B Premiums (-$510B)",
        7,
        "7.1",
        frozenset({"medicare"}),
        _tags("transfer", "regressive"),
        "A flat premium is a larger share of income for lower-income enrollees.",
    ),
    SpendingOption(
        "medicare-advantage-benchmarks",
        "✂️ Reduce Medicare Advantage Benchmarks (-$489B)",
        8,
        "8.1",
        frozenset({"medicare"}),
        _tags("transfer", "neutral"),
        "Paid to insurers; how much reaches enrollees as lost extra benefits is not measured.",
    ),
    SpendingOption(
        "social-security-retirement-age",
        "✂️ Raise the Full Retirement Age for Social Security (-$95B)",
        21,
        "21.1",
        frozenset({"social_security_benefits"}),
        _tags("payroll", "regressive"),
        "An across-the-board benefit cut weighs more on people who rely on Social Security.",
    ),
    SpendingOption(
        "chained-cpi-mandatory",
        "✂️ Index Social Security and Other Benefits to Chained CPI (-$278B)",
        27,
        "27.8",
        frozenset({"social_security_benefits"}),
        _tags("payroll", "regressive"),
        "A smaller cost-of-living adjustment cuts every beneficiary's benefit by the same share.",
    ),
    SpendingOption(
        "va-disability-means-test",
        "✂️ Means-Test VA Disability Compensation (-$384B)",
        23,
        "23.1",
        frozenset({"veterans"}),
        _tags("transfer", "progressive"),
        "Means-testing removes benefits from higher-income households only.",
    ),
    SpendingOption(
        "defense-budget-cut",
        "✂️ Reduce the Defense Department's Annual Budget (-$959B)",
        28,
        "28.2",
        frozenset({"defense"}),
        _tags("defense", "neutral"),
        "Government purchases, not payments to households; no household incidence is asserted.",
    ),
    SpendingOption(
        "international-affairs-funding",
        "✂️ Reduce International Affairs Funding (-$187B)",
        37,
        "37.2",
        frozenset({"nondefense_discretionary"}),
        _tags("discretionary", "neutral"),
        "Spending abroad; no US household incidence is asserted.",
    ),
    SpendingOption(
        "national-service-funding",
        "✂️ End Funding for National Community Service (-$10B)",
        38,
        "38.2",
        frozenset({"nondefense_discretionary"}),
        _tags("discretionary", "neutral"),
        "Program funding; no household incidence is asserted.",
    ),
    SpendingOption(
        "nondefense-discretionary-cut",
        "✂️ Reduce Selected Nondefense Discretionary Spending (-$339B)",
        42,
        "42.2",
        frozenset({"nondefense_discretionary"}),
        _tags("discretionary", "neutral"),
        "Spread across many programs; no household incidence is asserted.",
    ),
    SpendingOption(
        "state-local-grants",
        "✂️ Reduce Certain Grants to State and Local Governments (-$67B)",
        43,
        "43.12",
        frozenset({"nondefense_discretionary"}),
        _tags("discretionary", "neutral"),
        "Paid to governments; who bears the cut depends on how states respond.",
    ),
)

CHANNEL_LABELS: dict[str, str] = {
    "medicare": "Medicare",
    "social_security_benefits": "Social Security benefits",
    "veterans": "veterans' benefits",
    "defense": "the defense budget",
    "nondefense_discretionary": "nondefense discretionary spending",
}


def deficit_effect_billions(option: SpendingOption) -> float:
    """CBO's ten-year figure, read from the transcribed alternatives table (deficit convention)."""
    from fiscal_model.validation.cbo_options import get_alternative

    alternative = get_alternative(option.alternative_id)
    if alternative is None or alternative.option_number != option.option_number:
        raise KeyError(f"no CBO alternative {option.alternative_id} for option {option.option_number}")
    return -round(float(alternative.savings_10yr_billions), 1)


def cbo_title(option: SpendingOption) -> str:
    """CBO's own title for the option, from the transcribed options table."""
    from fiscal_model.validation.cbo_options import get_option

    record = get_option(option.option_number)
    return record.title if record else f"CBO Option {option.option_number}"


def score_map_entries() -> dict[str, dict[str, object]]:
    """``CBO_SCORE_MAP`` rows for the spending options, keyed by label."""
    return {
        option.label: {
            "official_score": deficit_effect_billions(option),
            "source": f"{SOURCE}, Option {option.option_number}",
            "source_date": SOURCE_DATE,
            "source_url": SOURCE_URL,
            "notes": f"CBO Option {option.option_number}: {cbo_title(option)}. {BASELINE_NOTE}",
        }
        for option in SPENDING_OPTIONS
    }


BY_LABEL: dict[str, SpendingOption] = {option.label: option for option in SPENDING_OPTIONS}
BY_ID: dict[str, SpendingOption] = {option.build_id: option for option in SPENDING_OPTIONS}
