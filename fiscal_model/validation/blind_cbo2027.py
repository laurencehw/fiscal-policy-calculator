"""
The CBO 2027 blind test: CBO's *Options for Reducing the Deficit: 2027 to 2036*.

Pre-registered in ``planning/lanes/REVIEW_cbo_options_2027_blind.md`` (PR #349,
merged 2026-12-07T12:42:45-05:00, three days before CBO published the volume on
2026-12-10 at 2:00 PM Eastern). That file fixes every rule this module follows;
the short version:

* Every option and reported alternative gets a verdict
  (``data_files/validation/cbo_options_2027/classification.csv``), by the
  existing runnable bar and the existing exclusion reasons. An option that needs
  a new reason is not runnable, with the reason recorded.
* No new code expresses a row: each row is a :class:`CBOScore` with fields the
  existing ``create_policy_from_score`` shapes already read.
* Rows enter with ``scoring_enabled=False`` and are switched on in a later
  commit, so the git history shows the targets were fixed before the model ran.
* Each row is scored on fiscal 2027-2036 on the February 2026 baseline, at
  engine commit :data:`ENGINE_PIN`.
* **Repeat designs and new designs are reported apart** and never averaged
  together, and neither is pooled with the 44-row pre-registered tier or the
  Tax Foundation sealed rows. These rows are not in ``KNOWN_SCORES``.
* A miss is recorded, not fixed (``sealed.py`` rule 3).

Targets are read from CBO's own option pages (``cbo.gov/budget-options/<id>``),
transcribed verbatim in ``cbo_options_2027/targets_transcribed.csv``. CBO's sign
convention there is the deficit change, so a revenue increase is negative, which
is this repository's convention too.
"""

from __future__ import annotations

import csv
import json
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

from .cbo_scores import CBOScore, ScoreSource
from .sealed import SealedCase

#: The pre-registered engine commit (lane rule 1).
ENGINE_PIN = "1b09693cb32d83e6b9e97238f6700e93fa3558db"

#: The merge commit that fixed the rules before publication.
LOCK_COMMIT = "e833bb4"

VOLUME = "CBO, Options for Reducing the Deficit: 2027 to 2036"
PUBLICATION_URL = "https://www.cbo.gov/publication/62259"
RELEASED = "2026-12-10"
READ_ON = "2026-12-11"
ENTERED = "2026-12-11"

#: Lane rule 5.
WINDOW_FIRST_YEAR = 2027
VINTAGE = "cbo_feb_2026"

#: The 22 designs already in the pre-registered tier, copied from the lane file.
#: A row whose ``reform_design`` is one of these is a repeat design.
REPEAT_DESIGNS: frozenset[str] = frozenset({
    "agi_surtax_high_threshold", "agi_surtax_low_threshold", "all_rates",
    "biden_capital_gains_39", "biden_high_income_tax", "corporate_rate",
    "employer_health_income_only", "fra_2023_discretionary_caps",
    "gains_at_death", "hi_payroll", "iija_2021_discretionary",
    "international_affairs", "ltcg_qdiv", "national_service", "new_payroll",
    "nondefense_discretionary", "pell_eligibility",
    "ssfa_wep_gpo_repeal_outlays", "state_local_grants", "top2_brackets",
    "top4_brackets", "treasury_capgains_39_plus_stepup_elim",
})

DATA_DIR = (
    Path(__file__).resolve().parent.parent
    / "data_files" / "validation" / "cbo_options_2027"
)
CLASSIFICATION_CSV = DATA_DIR / "classification.csv"

#: The original row-level result, saved from the scoring run of 2026-12-11 at
#: the engine pin. It is the blind test. Nothing recomputes it: a later run of
#: the engine is a different reading, reported under its own commit.
ARCHIVE_JSON = DATA_DIR / "blind_result_2026-12-11.json"

_WINDOW_LIMITATION = (
    "CBO states the volume's revenue options against its February 2026 "
    "baseline; the row is scored on that vintage over FY2027-2036."
)

# 2027 statutory bracket floors on the February 2026 schedule
# (``cbo_tax_parameters.bracket_floor('cbo_feb_2026', i, status, 2027)``).
# "The four highest brackets" of seven start at bracket 4 (24%); "the two
# highest" at bracket 6 (35%). The index is declared, so the applied floors are
# CBO's own per year and status; these amounts are the anchor.
_TOP4 = {"single": 108_400.0, "joint": 216_800.0}
_TOP2 = {"single": 262_800.0, "joint": 525_600.0}


def _case(
    case_id: str,
    *,
    option: int,
    alternative: str,
    page_id: int,
    name: str,
    description: str,
    ten_year_cost: float,
    source: ScoreSource,
    policy_type: str,
    effective_start_year: int = WINDOW_FIRST_YEAR,
    notes: str,
    limitations: tuple[str, ...] = (),
    **fields: object,
) -> SealedCase:
    page = f"https://www.cbo.gov/budget-options/{page_id}"
    score = CBOScore(
        policy_id=case_id,
        name=f"CBO 2026 Option {option}: {name}",
        description=description,
        ten_year_cost=ten_year_cost,
        source=source,
        source_date="2026-12",
        source_url=page,
        policy_type=policy_type,  # type: ignore[arg-type]
        baseline_year=2026,
        budget_window="FY2027-2036",
        effective_start_year=effective_start_year,
        scoring_window_first_year=WINDOW_FIRST_YEAR,
        scoring_vintage=VINTAGE,
        notes=f"{VOLUME} (pub. 62259), option {option}, alternative "
              f"{alternative}: {notes}",
        **fields,  # type: ignore[arg-type]
    )
    return SealedCase(
        case_id=case_id,
        score=score,
        read_from=page,
        read_on=READ_ON,
        entered_date=ENTERED,
        # Switched on in the commit after 312925f9, which entered the rows.
        scoring_enabled=True,
        limitations=(_WINDOW_LIMITATION, *limitations),
    )


_SPENDING_LIMITATION = (
    "The level is CBO's first-year budget authority grown at the module's 2% "
    "default; the target is CBO's ten-year outlay total, so the residual "
    "includes the authority-to-outlay lag."
)

#: The rows, in option order. Do not edit a target: supersede it.
BLIND_CASES: tuple[SealedCase, ...] = (
    # ---- Discretionary spending ------------------------------------------
    _case(
        "cbo2027_opt32_international_affairs",
        option=32, alternative="1", page_id=62979,
        name="Cut International Affairs Funding 25%",
        description="Reduce funding for international affairs programs by 25 percent",
        ten_year_cost=-106.0, source=ScoreSource.CBO, policy_type="spending",
        effective_start_year=2028,
        annual_amount_billions=-14.0, annual_growth_rate=0.02,
        spending_category="nondefense",
        # The same account class as the row's 2024 counterpart.
        outlay_account_class="grants_and_procurement",
        notes="outlays -$106B over FY2027-2036; budget authority -$14B in "
              "FY2028 rising to -$16B, effective October 2027.",
        limitations=(_SPENDING_LIMITATION,),
    ),
    _case(
        "cbo2027_opt33_national_service",
        option=33, alternative="1", page_id=62980,
        name="End National Community Service Funding",
        description="Eliminate federal funding for the Corporation for National "
                    "and Community Service except the National Service Trust",
        ten_year_cost=-10.4, source=ScoreSource.CBO, policy_type="spending",
        effective_start_year=2028,
        annual_amount_billions=-1.3, annual_growth_rate=0.02,
        spending_category="nondefense",
        # The same account class as the row's 2024 counterpart.
        outlay_account_class="grants_and_procurement",
        notes="outlays -$10.4B over FY2027-2036; budget authority -$1.3B in "
              "FY2028 rising to -$1.6B, effective October 2027.",
        limitations=(_SPENDING_LIMITATION,),
    ),
    _case(
        "cbo2027_opt34_pell_eligibility",
        option=34, alternative="1", page_id=62981,
        name="Tighten Pell Grant Eligibility",
        description="Restrict Pell grant eligibility to students eligible for "
                    "the maximum award",
        ten_year_cost=-23.3, source=ScoreSource.CBO, policy_type="spending",
        effective_start_year=2028,
        annual_amount_billions=-2.6, annual_growth_rate=0.02,
        spending_category="nondefense",
        # The same account class as the row's 2024 counterpart.
        outlay_account_class="grants_and_procurement",
        notes="discretionary outlays -$23.3B over FY2027-2036; discretionary "
              "budget authority -$2.6B in FY2028 rising to -$3.1B.",
        limitations=(
            _SPENDING_LIMITATION,
            "CBO's separate -$11.2B mandatory effect is outside this shape, as "
            "in the 2024 row.",
        ),
    ),
    _case(
        "cbo2027_opt36_nondefense_discretionary",
        option=36, alternative="1", page_id=62983,
        name="Cut Education and Transportation Grants by One-Third",
        description="Reduce certain education and transportation grants to "
                    "state and local governments by one-third",
        ten_year_cost=-353.0, source=ScoreSource.CBO, policy_type="spending",
        effective_start_year=2028,
        annual_amount_billions=-44.0, annual_growth_rate=0.02,
        spending_category="nondefense",
        # The same account class as the row's 2024 counterpart.
        outlay_account_class="grants_and_procurement",
        notes="outlays -$353B over FY2027-2036; spending authority -$44B in "
              "FY2028 rising to -$51B. The same reform as 2024 option 42.",
        limitations=(_SPENDING_LIMITATION,),
    ),
    # ---- Revenues ---------------------------------------------------------
    _case(
        "cbo2027_opt37_all_rates_2pp",
        option=37, alternative="1", page_id=62984,
        name="All Ordinary Rates +2pp",
        description="Raise tax rates on ordinary income in all tax brackets by "
                    "2 percentage points",
        ten_year_cost=-2_933.1, source=ScoreSource.JCT, policy_type="income_tax",
        income_base_column="taxable_income",
        rate_change=0.02, income_threshold=0.0, statutory_bracket_index=1,
        notes="-$2,933.1B over FY2027-2036, JCT, effective January 2027.",
    ),
    _case(
        "cbo2027_opt37_top4_brackets_2pp",
        option=37, alternative="2", page_id=62984,
        name="Top Four Brackets +2pp",
        description="Raise tax rates on ordinary income in the four highest "
                    "brackets by 2 percentage points",
        ten_year_cost=-763.5, source=ScoreSource.JCT, policy_type="income_tax",
        income_base_column="taxable_income",
        rate_change=0.02, income_threshold=_TOP4["single"],
        income_threshold_by_filing_status={"joint": _TOP4["joint"]},
        statutory_bracket_index=4,
        notes="-$763.5B over FY2027-2036, JCT, effective January 2027.",
    ),
    _case(
        "cbo2027_opt37_top2_brackets_2pp",
        option=37, alternative="3", page_id=62984,
        name="Top Two Brackets +2pp",
        description="Raise tax rates on ordinary income in the two highest "
                    "brackets by 2 percentage points",
        ten_year_cost=-353.3, source=ScoreSource.JCT, policy_type="income_tax",
        income_base_column="taxable_income",
        rate_change=0.02, income_threshold=_TOP2["single"],
        income_threshold_by_filing_status={"joint": _TOP2["joint"]},
        statutory_bracket_index=6,
        notes="-$353.3B over FY2027-2036, JCT, effective January 2027.",
    ),
    # The two AGI-surtax labels carry their design name before the rate, so
    # ``reform_design`` reads them with no new alias: the thresholds are the
    # 2024 option 46 alternatives' ($20,000/$40,000 and $100,000/$200,000).
    _case(
        "cbo2027_opt38_agi_surtax_low_threshold_2pp",
        option=38, alternative="1", page_id=62985,
        name="2pp AGI Surtax Above $20K",
        description="Impose a surtax of 2 percentage points on AGI above "
                    "$20,000 for single filers and $40,000 for joint filers",
        ten_year_cost=-3_157.7, source=ScoreSource.JCT, policy_type="income_tax",
        income_base_column="taxable_income",
        rate_change=0.02, income_threshold=20_000.0,
        income_threshold_by_filing_status={"joint": 40_000.0},
        agi_inclusive_base=True,
        notes="-$3,157.7B over FY2027-2036, JCT, effective January 2027.",
        limitations=(
            "CBO indexes the thresholds after 2027; the model holds them fixed.",
        ),
    ),
    _case(
        "cbo2027_opt38_agi_surtax_high_threshold_2pp",
        option=38, alternative="2", page_id=62985,
        name="2pp AGI Surtax Above $100K",
        description="Impose a surtax of 2 percentage points on AGI above "
                    "$100,000 for single filers and $200,000 for joint filers",
        ten_year_cost=-1_191.2, source=ScoreSource.JCT, policy_type="income_tax",
        income_base_column="taxable_income",
        rate_change=0.02, income_threshold=100_000.0,
        income_threshold_by_filing_status={"joint": 200_000.0},
        agi_inclusive_base=True,
        notes="-$1,191.2B over FY2027-2036, JCT, effective January 2027.",
        limitations=(
            "CBO indexes the thresholds after 2027; the model holds them fixed.",
        ),
    ),
    _case(
        "cbo2027_opt38_agi_surtax_300k_2pp",
        option=38, alternative="3", page_id=62985,
        name="2pp AGI Surtax Above $300K",
        description="Impose a surtax of 2 percentage points on AGI above "
                    "$300,000 for single filers and $600,000 for joint filers",
        ten_year_cost=-455.4, source=ScoreSource.JCT, policy_type="income_tax",
        income_base_column="taxable_income",
        rate_change=0.02, income_threshold=300_000.0,
        income_threshold_by_filing_status={"joint": 600_000.0},
        agi_inclusive_base=True,
        notes="-$455.4B over FY2027-2036, JCT, effective January 2027. A new "
              "design: no earlier volume carries this threshold.",
        limitations=(
            "CBO indexes the thresholds after 2027; the model holds them fixed.",
        ),
    ),
    _case(
        "cbo2027_opt41_employer_health_income_only",
        option=41, alternative="3", page_id=62988,
        name="Limit the Income-Tax Exclusion for Employer Health Benefits",
        description="Limit only the income tax exclusion for employment-based "
                    "health insurance to the 50th percentile of premiums",
        ten_year_cost=-825.7, source=ScoreSource.CBO, policy_type="tax_expenditure",
        effective_start_year=2030,
        expenditure_key="employer_health", expenditure_action="cap",
        expenditure_cap_amount=12_000.0,
        expenditure_caps_by_tier={"single": 12_000.0, "family": 29_100.0},
        notes="'Decrease (-) in the deficit' row -$825.7B over FY2027-2036 "
              "(revenue +$826.2B, outlays +$0.5B). Effective January 2030; CBO "
              "prints zeros for 2027-2029. Caps are CBO's stated $12,000 "
              "individual and $29,100 family, indexed by chained CPI-U.",
    ),
    _case(
        "cbo2027_opt45_ltcg_qdiv_2pp",
        option=45, alternative="1", page_id=62992,
        name="LTCG and Qualified Dividends +2pp",
        description="Raise the tax rates on long-term capital gains and "
                    "qualified dividends by 2 percentage points",
        ten_year_cost=-129.0, source=ScoreSource.JCT,
        policy_type="capital_gains_tax",
        rate_change=0.02, income_threshold=0.0,
        notes="-$129.0B over FY2027-2036, JCT. Every bracket, so the "
              "threshold is zero.",
    ),
    _case(
        "cbo2027_opt47_gains_at_death",
        option=47, alternative="2", page_id=62994,
        name="Tax Accrued Gains at Death",
        description="Include accrued capital gains in the last income tax "
                    "return of decedents",
        ten_year_cost=-757.5, source=ScoreSource.JCT,
        policy_type="capital_gains_tax",
        rate_change=0.0, income_threshold=0.0,
        eliminate_step_up=True, step_up_exemption=0.0,
        notes="-$757.5B over FY2027-2036, JCT, effective January 2027.",
    ),
    _case(
        "cbo2027_opt48_new_payroll_2pct",
        option=48, alternative="1", page_id=62995,
        name="New 2% Payroll Tax on All Earnings",
        description="Impose a payroll tax of 2 percent on all earnings",
        ten_year_cost=-2_732.6, source=ScoreSource.JCT, policy_type="payroll_tax",
        rate_change=0.02,
        notes="-$2,732.6B over FY2027-2036, JCT, paid entirely by employees.",
    ),
    _case(
        "cbo2027_opt51_corporate_rate_2pp",
        option=51, alternative="1", page_id=62998,
        name="Corporate Rate +2pp",
        description="Increase the corporate income tax rate by 2 percentage "
                    "points, from 21 percent to 23 percent",
        ten_year_cost=-309.8, source=ScoreSource.JCT, policy_type="corporate_tax",
        rate_change=0.02,
        notes="-$309.8B over FY2027-2036, 'Data source: Staff of the Joint "
              "Committee on Taxation', effective January 2027.",
        limitations=(
            "The corporate receipts path holds no February 2026 block at the "
            "pin, so the derived path reads the February 2024 Outlook and "
            "extends its last growth rate over FY2035-2036. Adding the 2026 "
            "block now would be a model change aimed at this row (lane rule 2).",
        ),
    ),
)


#: Rows scored on the taxable-income column although CBO states the surtax on
#: adjusted gross income. An entry error, found after scoring. The rows are
#: kept exactly as entered; the corrected entry is a second, not-blind reading
#: (:func:`corrected_entry`).
ENTERED_ON_TAXABLE_INCOME_IN_ERROR: frozenset[str] = frozenset({
    "cbo2027_opt38_agi_surtax_low_threshold_2pp",
    "cbo2027_opt38_agi_surtax_high_threshold_2pp",
    "cbo2027_opt38_agi_surtax_300k_2pp",
})

#: Rows that have left the blind battery, with the date and the reason
#: (``sealed.py`` rule 3). **One rule:** a row retires on the day its gap is
#: studied to diagnose a miss or choose a fix, whether or not a code change
#: follows. A retired row keeps its place, and its number, in the original
#: dated result (:data:`ARCHIVE_JSON`); only later readings are not blind. The
#: Audit page prints each reason, so it is a sentence for a reader; the file
#: that records the study is in :data:`STUDY_RECORD`.
RETIRED_FROM_BLIND: dict[str, tuple[str, str]] = {
    case_id: (
        "2026-12-11",
        "Its gap was read to find the income column I had entered wrongly.",
    )
    for case_id in sorted(ENTERED_ON_TAXABLE_INCOME_IN_ERROR)
}
RETIRED_FROM_BLIND["cbo2027_opt47_gains_at_death"] = (
    "2026-12-11",
    "Its gap was studied while I compared the two inputs for gains at death. "
    "That study changed no code.",
)
RETIRED_FROM_BLIND["cbo2027_opt41_employer_health_income_only"] = (
    "2026-12-11",
    "Its gap was studied while I measured how many premium dollars lie above "
    "the limits. That study changed no code.",
)
for _case_id in (
    "cbo2027_opt37_all_rates_2pp",
    "cbo2027_opt37_top4_brackets_2pp",
    "cbo2027_opt37_top2_brackets_2pp",
    "cbo2027_opt45_ltcg_qdiv_2pp",
):
    RETIRED_FROM_BLIND[_case_id] = (
        "2026-12-11",
        "Its gap was studied against CBO's figures for income by tax bracket and "
        "for taxable gains. That study changed no code.",
    )
del _case_id
RETIRED_FROM_BLIND["cbo2027_opt51_corporate_rate_2pp"] = (
    "2026-12-23",
    "Its gap was read while corporate rate changes moved to CBO's February 2026 "
    "receipts. The factor for tax credits, set earlier from two other estimates, "
    "did not change.",
)

#: The file that records the study behind each retirement, for the link on Audit.
STUDY_RECORD: dict[str, str] = {
    **dict.fromkeys(
        sorted(ENTERED_ON_TAXABLE_INCOME_IN_ERROR),
        "planning/lanes/REVIEW_cbo_options_2027_blind.md",
    ),
    "cbo2027_opt47_gains_at_death": "planning/lanes/BT1_gains_at_death_level.md",
    "cbo2027_opt41_employer_health_income_only": (
        "planning/lanes/BT2_employer_health_premium_path.md"
    ),
    "cbo2027_opt37_all_rates_2pp": "planning/lanes/BT3_top_of_distribution_base.md",
    "cbo2027_opt37_top4_brackets_2pp": "planning/lanes/BT3_top_of_distribution_base.md",
    "cbo2027_opt37_top2_brackets_2pp": "planning/lanes/BT3_top_of_distribution_base.md",
    "cbo2027_opt45_ltcg_qdiv_2pp": "planning/lanes/BT3_top_of_distribution_base.md",
    "cbo2027_opt51_corporate_rate_2pp": "planning/lanes/REVIEW_corporate_receipts.md",
}


def corrected_entry(case: SealedCase) -> SealedCase | None:
    """The row as it should have been entered, or ``None`` if it was right.

    The income column changes to the one CBO's text names. Since December 27,
    2026 the thresholds also rise with prices after 2027, as the option's page
    says (https://www.cbo.gov/budget-options/62985); they rose with incomes. The
    reading this produces is not blind.
    """
    if case.case_id not in ENTERED_ON_TAXABLE_INCOME_IN_ERROR:
        return None
    score = replace(
        case.score,
        income_base_column="agi",
        agi_base_source_sentence=case.score.description,
        surtax_threshold_rule="prices",
        surtax_threshold_source=(
            "CBO's page for the option (https://www.cbo.gov/budget-options/62985) "
            "adjusts the thresholds for inflation after 2027"
        ),
    )
    return replace(case, score=score)


@lru_cache(maxsize=1)
def load_archive() -> dict:
    """The original blind result, as saved on 2026-12-11."""
    with ARCHIVE_JSON.open(encoding="utf-8") as handle:
        return json.load(handle)


def _option_63_tariff() -> CBOScore:
    """Option 63 as a tariff shape: two points on every imported good.

    CBO's text covers goods that are free of duty too. Its baseline is its February
    2026 projection adjusted for tariff policy through July 31, 2026. Since 27
    December 2026 the scorecard has this comparison as a row of its own
    (``tariff_all_imports_2_points``), and the two give the same score.
    """
    return _case(
        "cbo2027_opt63_tariff_2pp_all_goods",
        option=63, alternative="1", page_id=63010,
        name="Raise Tariffs on All Imported Goods by 2 Points",
        description="Increase tariff rates by 2 percentage points on all "
                    "imported goods from all countries",
        ten_year_cost=-470.7, source=ScoreSource.CBO, policy_type="tariff",
        tariff_rate_change=0.02,
        notes="-$470.7B over FY2027-2036, CBO; the figure includes the income "
              "and payroll tax offset and the change in customs user fees "
              "(receipts +$471.1B). Effective January 2027. Read before it was "
              "entered, so never blind.",
    ).score


def not_blind_scores() -> dict[str, CBOScore]:
    """Rows of the 2027 volume scored after their figures were read (lane BT4).

    They are never part of :data:`BLIND_CASES`, never pooled with it and never
    counted in any tier. ``scripts/bt4_not_blind_readings.py`` prints them.
    """
    score = _option_63_tariff()
    return {score.policy_id: score}


def blind_cases(*, enabled_only: bool = False) -> tuple[SealedCase, ...]:
    """The blind-test rows, optionally only those whose scoring is on."""
    if enabled_only:
        return tuple(c for c in BLIND_CASES if c.scoring_enabled)
    return BLIND_CASES


def design_group(case: SealedCase) -> str:
    """``"repeat"`` or ``"new"``, by the lane's rule 7."""
    from .current_evidence import reform_design

    return "repeat" if reform_design(case.case_id) in REPEAT_DESIGNS else "new"


@lru_cache(maxsize=1)
def load_classification() -> tuple[dict[str, str], ...]:
    """Every option and reported alternative, with its verdict and reason."""
    with CLASSIFICATION_CSV.open(encoding="utf-8") as handle:
        body = (line for line in handle if not line.startswith("#"))
        return tuple(csv.DictReader(body))


__all__ = [
    "ARCHIVE_JSON",
    "BLIND_CASES",
    "ENGINE_PIN",
    "ENTERED_ON_TAXABLE_INCOME_IN_ERROR",
    "REPEAT_DESIGNS",
    "RETIRED_FROM_BLIND",
    "STUDY_RECORD",
    "VINTAGE",
    "WINDOW_FIRST_YEAR",
    "blind_cases",
    "corrected_entry",
    "design_group",
    "load_archive",
    "load_classification",
    "not_blind_scores",
]
