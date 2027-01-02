"""
Corporate Tax Scoring Module

Models corporate income tax rate changes, pass-through income, international
provisions (GILTI/FDII), and corporate tax reform proposals.

Key Corporate Tax Components:
1. Corporate rate (currently 21%, was 35% pre-TCJA)
2. Pass-through income (S-corps, partnerships taxed at individual rates)
3. GILTI/FDII international provisions
4. R&D expensing and amortization
5. Bonus depreciation (phasing out 2023-2027)
6. Book minimum tax (15% from IRA 2022)

References:
- CBO (2024): $450B corporate revenue baseline
- Biden FY2025: 21%→28% raises ~$1.35T/10yr
- JCT (2017): TCJA corporate cut ~$329B net

Two scoring modes
-----------------
Owner Decision 1 (``planning/MODELING_IMPROVEMENT.md`` §6.1) gives a calibrated
module a ``reported`` mode that keeps its fitted constants and a ``derived``
mode that scores from published structure instead. Here the fitted constant is
:data:`BASELINE_TAXABLE_PROFITS_BILLIONS`, whose own comment calls it
calibrated, and the structure is three published series: IRS SOI Table 11's
*income subject to tax* for the level, Treasury's actual corporate receipts for
the year that level is measured on, and CBO's own projected corporate receipts
for the path.

``planning/lanes/W5_corporate_margin.md`` carries the level's arithmetic. The
short version is that the module's reported yield is **$199.6B per percentage
point at any step**, while CBO 60557's Option 64 says 135.7 and Treasury's FY2025
Green Book says 192.8 — the two documents disagree by 42% per point, with the
*larger* rate change carrying the *larger* per-point yield, which no
concave-in-rate behavioural model can produce. Correcting the base moves this
module toward Treasury and away from CBO. That is a fact about the documents,
not a repair.

``planning/lanes/W6_corporate_base_projection.md`` carries the path's, and
``planning/memos/CORPORATE_PER_POINT_YIELD.md`` is the research behind it. W5
left the base *starting* right and *growing* wrong: SOI's TY2022 level aged at a
flat 4%/yr against a baseline whose own corporate receipts grow at 1.4%, which
by FY2034 priced **101.6%** of the average base that baseline implies exists.
W6 replaced the growth constant with CBO's own receipts path, which takes the
derived marginal share from 0.60→1.02 across the window to a flat **0.83** —
Treasury's neighbourhood, above JCT's 0.559, and the residual is a disagreement
between estimators that this module cannot close.

Which edition of CBO's receipts
-------------------------------
A current score reads the edition in use (:mod:`fiscal_model.edition`), the one
the app and the website name (``planning/lanes/REVIEW_corporate_receipts.md``). A
row that tests the calculator against an older estimate names the edition that
estimate used.
The credit factor is worked out on February 2024's, because its two estimates
were made against it.
"""

import csv
import math
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from .cbo_revenue_detail import provenance as cbo_revenue_provenance
from .cbo_revenue_detail import series as cbo_revenue_series
from .edition import current_edition, edition_label
from .policies import PolicyType, TaxPolicy

# =============================================================================
# CORPORATE TAX BASELINE DATA
# =============================================================================

# Current law parameters (2024)
CURRENT_CORPORATE_RATE = 0.21  # 21% (TCJA permanent)
PRE_TCJA_CORPORATE_RATE = 0.35  # 35% (pre-2018)

# Revenue estimates (2024 baseline)
# CBO Feb 2024: Corporate income tax ~$450-500B/year
BASELINE_CORPORATE_REVENUE_BILLIONS = 475.0

# Taxable corporate profits (2024 estimate)
# Calibrated to match CBO estimate: Biden 21%→28% raises ~$1.35T
# At 7pp increase and ~$1.35T/10yr = $135B/year average
# With ~20% behavioral offset, static = ~$168B
# Profits = $168B / 0.07 = ~$2,400B
# But CBO has other factors, so we use lower effective base
# Calibrated: $1,900B gives closer match to CBO
BASELINE_TAXABLE_PROFITS_BILLIONS = 1900.0

# Pass-through income (S-corps, partnerships)
# ~$1.4T in pass-through income (taxed at individual rates)
BASELINE_PASSTHROUGH_INCOME_BILLIONS = 1400.0

# International (GILTI/FDII)
GILTI_REVENUE_BILLIONS = 25.0  # Current GILTI revenue ~$25B/year
FDII_COST_BILLIONS = 20.0  # FDII deduction costs ~$20B/year


# =============================================================================
# SCORING MODES
# =============================================================================

#: Score the rate channel off :data:`BASELINE_TAXABLE_PROFITS_BILLIONS`, the
#: fitted profits aggregate, with the flat ``|static| x elasticity x 0.5``
#: offset. This is what the app has always done and what it still does.
CORPORATE_MODE_REPORTED = "reported"

#: Ignore the fitted aggregate and score the rate channel off CBO's own
#: projected corporate receipts path, converted to a statutory base by one
#: ratio measured on completed history (IRS SOI's credit-realized TY2022 base
#: over Treasury's actual FY2022 receipts), with a literature-frozen
#: profit-shifting semi-elasticity and IRC section 6655's estimated-payment
#: timing.
CORPORATE_MODE_DERIVED = "derived"

CORPORATE_MODES = (CORPORATE_MODE_REPORTED, CORPORATE_MODE_DERIVED)

#: What the shipped app scores. Decision 1 keeps a module on ``reported`` until
#: its derived error beats its fitted error across the benchmarks it carries.
#: Owner decision ⑤ held this at ``reported`` until H3b could re-measure once;
#: lane ``planning/lanes/R5_h3b_corporate.md`` did, on the finished tree, and
#: **``derived`` wins both of the two metrics this repository records**, so the
#: default moved on 2026-09-11. Against the three estimates published before the
#: July 2025 tax law, on the February 2024 receipts, and since 2026-12-28 on
#: those of February 2021 for the book for fiscal 2022, on its own years. Since
#: 2027-01-01 the first row has the Treasury's figure as its table prints it:
#:
#: ================================  ==========  ==========  =========  ========
#: Benchmark                         Target      Reported    Derived    Winner
#: ================================  ==========  ==========  =========  ========
#: ``biden_corporate_28``            -$1,349.9B  3.50%       29.23%     reported
#: ``biden_corporate_28_fy2022``     -$857.8B    62.88%      23.77%     derived
#: ``trump_corporate_15``            +$673.1B    77.92%      37.95%     derived
#: **mean abs**                                  **48.10%**  **30.32%** derived
#: ================================  ==========  ==========  =========  ========
#:
#: **Read that as the two-of-three-rows-won result it is.** ``derived`` wins
#: the mean by 18 points and wins the two rate-only published rows; it loses
#: ``biden_corporate_28``, whose target bundles GILTI and whose ``reported``
#: constant is **fitted** to it. Neither mode was retuned to win this comparison
#: and :data:`BASELINE_TAXABLE_PROFITS_BILLIONS` is untouched.
#:
#: The second metric is independent of any target and still points the same way
#: (``planning/lanes/HSB_h3a_corporate_range.md`` §6.3 finding 4). Four houses
#: have scored a corporate statutory-rate change on CBO's February 2024
#: baseline over FY2025-2034; converted to the **+7pp step every shipped
#: corporate preset uses**, they span -$1,349.9B to -$935.8B. ``derived`` scores
#: -$955.3B, **inside** (and near the Tax Foundation end, because Tax Foundation
#: is one of the two houses the credit factor is calibrated to); ``reported``
#: scores -$1,397.21B, $47.27B outside and larger than all four. On the
#: marginal-share metric ``derived`` reads 56.3% at +7pp against a published
#: 55.1-79.5% and ``reported`` 82.3%, above all of it.
#:
#: What this is **not** is an independent accuracy claim about JCT. The 59.74%
#: +1pp share is the mean of Tax Foundation and PWBM, two rate-only scores no
#: scorecard row targets (``planning/lanes/BET2_corporate_credit_factor.md``).
#: Treasury's FY2022 rate-only row is deliberately *not* in it: it is the target
#: of ``biden_corporate_28_fy2022``, the module's one unfitted corporate check.
#: JCT's four Options +1pp rows were held out and miss by 8.7% mean (4 of 4
#: within 15%), which is a cross-house transfer test, not an independent one. Two shipped presets moved with a Decision 6 caption
#: (``ui/tabs/results_summary.corporate_mode_flip_caption``).
CORPORATE_APP_MODE = CORPORATE_MODE_DERIVED

#: What the *uncalibrated* validation path scores.
#: ``validation/core.py``'s ``create_policy_from_score`` pins the
#: ``corporate_rate`` shape to this mode for the same reason it pins the
#: ``tax_expenditure`` shape to derived: an out-of-sample prediction must not
#: read a base fitted to a different benchmark, and
#: :data:`BASELINE_TAXABLE_PROFITS_BILLIONS` is fitted to
#: ``biden_corporate_28``.
CORPORATE_VALIDATION_MODE = CORPORATE_MODE_DERIVED


# =============================================================================
# DERIVED-MODE INPUTS
# =============================================================================

SOI_TABLE11_PATH = (
    Path(__file__).parent
    / "data_files"
    / "corporate"
    / "soi_table11_corporate_tax_items.csv"
)

CBO_RECEIPTS_PATH = (
    Path(__file__).parent / "data_files" / "corporate" / "cbo_corporate_receipts.csv"
)

MTS_RECEIPTS_PATH = (
    Path(__file__).parent
    / "data_files"
    / "corporate"
    / "treasury_mts_corporate_receipts.csv"
)

#: Growth rate ``ScoringEngine`` applies to a :class:`CorporateTaxPolicy`'s
#: annual static effect (``scoring_engine._growth_tax_policy_handlers``).
#: ``reported`` mode still grows on it, and so do the four non-rate channels in
#: both modes; ``tests/test_corporate_derived.py`` pins this constant to the
#: engine's. The derived *rate* channel no longer uses it — see
#: :func:`projected_statutory_base`, which reads CBO's own projected receipts
#: path instead, and lane ``planning/lanes/W6_corporate_base_projection.md`` for
#: why 4%/yr against CBO's own 1.4%/yr was an internal inconsistency rather
#: than a target problem.
CORPORATE_BASE_GROWTH = 0.04

#: The edition the credit factor's two estimates were compared with.
#: :func:`marginal_credit_factor` is worked out on it whatever
#: edition a score reads, so a new CBO baseline moves the receipts and leaves
#: the factor alone.
CALIBRATION_RECEIPTS_VINTAGE = "cbo_feb_2024"

REVENUE_TABLE_SERIES = "rev_corporate_income"

#: How each receipts edition is obtained, on
#: ``baseline.CORPORATE_RECEIPTS_SOURCING``'s own vocabulary.
#:
#: ``published_path``
#:     Every year of the projection is CBO's own published figure for that
#:     vintage, read from a CBO table.
#: ``published_base_level`` / ``vintage_estimate``
#:     Weaker grades that file does not currently contain.
#:     :func:`projected_statutory_base` **refuses** a block graded anything but
#:     ``published_path`` rather than letting a reconstruction be scored and
#:     reported as CBO's own path.
#:
#: A block with no entry here is refused for the same reason: the grade is the
#: claim, and an ungraded block is an unmade claim rather than a safe one.
CORPORATE_RECEIPTS_BLOCK_SOURCING: dict[str, str] = {
    "cbo_apr_2018": "published_path",
    "cbo_sep_2020": "published_path",
    "cbo_feb_2021": "published_path",
    "cbo_may_2022": "published_path",
    "cbo_feb_2024": "published_path",
    "cbo_feb_2026": "published_path",
}

#: The document each receipts block is transcribed from, so a report can name
#: it. The reference is the **table**; it is not a report page number, because
#: cbo.gov returns HTTP 403 to this environment and inventing one would be worse
#: than naming the table. The data file's own header carries the full note.
CORPORATE_RECEIPTS_BLOCK_DOCUMENT: dict[str, str] = {
    "cbo_apr_2018": (
        "CBO, The Budget and Economic Outlook: 2018 to 2028 (April 2018), "
        "publication 53651, Table 4-1"
    ),
    "cbo_sep_2020": (
        "CBO, An Update to the Budget Outlook: 2020 to 2030 (September 2020), "
        "publication 56517, Table 1"
    ),
    "cbo_feb_2021": (
        "CBO, The Budget and Economic Outlook: 2021 to 2031 (February 2021), "
        "publication 56970, read from CBO's archive of its projections "
        "(US-CBO/eval-projections)"
    ),
    "cbo_may_2022": (
        "CBO, The Budget and Economic Outlook: 2022 to 2032 (May 2022), "
        "publication 57950, Table 1-1"
    ),
    "cbo_feb_2024": (
        "CBO, The Budget and Economic Outlook: 2024 to 2034 (February 2024), "
        "publication 59710, Table 1-1"
    ),
    "cbo_feb_2026": (
        "CBO, Revenue Projections, by Category (February 2026), the data behind "
        "The Budget and Economic Outlook: 2026 to 2036, publication 61882"
    ),
}

#: The fiscal/tax year on which the base-to-receipts ratio is measured: the last
#: completed year covered by both IRS SOI's Table 11 and Treasury's Monthly
#: Treasury Statement. Measured once, on history, never on a projection year —
#: the rule ``payroll.covered_earnings_to_wages`` follows.
RECEIPTS_ANCHOR_YEAR = 2022

#: Semi-elasticity of reported pre-tax corporate profits with respect to the
#: statutory tax rate: a 1 percentage point higher rate reduces the reported
#: base by 0.8%. Heckemeyer & Overesch, "Multinationals' profit response to tax
#: differentials: effect size and shifting channels" (ZEW Discussion Paper
#: 13-045, 2013; *Canadian Journal of Economics* 50(4), 2017), consensus
#: estimate across 27 studies. One value, one mechanism, applied identically to
#: every case — never per benchmark (``MODELING_IMPROVEMENT.md`` §4).
#:
#: The offset it produces is ``beta x (tau_0 + delta)``, a function of the rate
#: *level*, which is what makes the derived identity concave in the rate step.
#: The module's ``reported`` offset is a flat 12.5% of the static effect, whose
#: implied semi-elasticity therefore *falls* as the rate rises (0.568 at a 1pp
#: step, 0.446 at 7pp). The literature says the opposite.
PROFIT_SHIFTING_SEMI_ELASTICITY = 0.8

#: IRC section 6655(c)(2): a calendar-year corporation pays estimated tax in
#: four instalments, due on the 15th day of the 4th, 6th, 9th and 12th months
#: of its tax year. Three of those — April, June, September — fall inside the
#: federal fiscal year that shares the tax year's number; the December
#: instalment and the settlement with the return fall in the next one. So a
#: fiscal year collects three quarters of its own tax year's liability change
#: and one quarter of the previous year's.
ESTIMATED_PAYMENT_SAME_FY_SHARE = 0.75


@lru_cache(maxsize=1)
def load_soi_table11() -> tuple[dict[str, str], ...]:
    """Read the transcribed SOI Table 11 rows, comments stripped."""
    with SOI_TABLE11_PATH.open(encoding="utf-8") as handle:
        body = (line for line in handle if not line.startswith("#"))
        return tuple(csv.DictReader(body))


@lru_cache(maxsize=1)
def latest_soi_tax_year() -> int:
    """The most recent tax year on the transcribed file."""
    return max(int(row["tax_year"]) for row in load_soi_table11())


def soi_row(tax_year: int | None = None) -> dict[str, str]:
    """One SOI Table 11 row, defaulting to the latest published tax year."""
    year = latest_soi_tax_year() if tax_year is None else tax_year
    for row in load_soi_table11():
        if int(row["tax_year"]) == year:
            return row
    raise KeyError(f"No SOI Table 11 row transcribed for tax year {year}")


def statutory_base_billions(tax_year: int | None = None) -> float:
    """
    SOI's "income subject to tax" — the base a statutory rate change reaches.

    Not "profits", and not a calibrated aggregate: SOI's own "income tax" line
    is 21.0% of this quantity to within a tenth of a percentage point in every
    post-TCJA year on the file, which is the identity that identifies it.
    """
    return float(soi_row(tax_year)["income_subject_to_tax_thousands"]) / 1e6


def credit_realization_ratio(tax_year: int | None = None) -> float:
    """
    Share of a pre-credit dollar of corporate tax that reaches receipts.

    SOI's total income tax after credits over total income tax before credits:
    0.7085 in TY2022, and between 0.67 and 0.71 in every year on the file. The
    derived path applies this *average* share to the *marginal* pre-credit
    dollar; :func:`section_904_realization_ratio` is the cross-check that the
    substitution is not wild, and the module's docstring says where it is
    weakest (section 38(c) carryforwards, which a rate rise unlocks and which
    Table 11 does not publish).
    """
    row = soi_row(tax_year)
    before = float(row["total_income_tax_before_credits_thousands"])
    after = float(row["total_income_tax_after_credits_thousands"])
    return after / before


def section_904_realization_ratio(tax_year: int | None = None) -> float:
    """
    The same share, built the other way, as a check on the average.

    The section 904 limitation scales with the statutory rate, so for a
    taxpayer in an excess-credit position the marginal US tax on foreign-source
    income is fully absorbed by the foreign tax credit. Treat the FTC as
    exactly the tax on the foreign-source share of the base at the statutory
    rate, and the remaining credits as absorbing the domestic remainder at
    their own average share. Returns 0.7012 for TY2022 against
    :func:`credit_realization_ratio`'s 0.7085 — 1.0% apart.
    """
    row = soi_row(tax_year)
    before = float(row["total_income_tax_before_credits_thousands"])
    after = float(row["total_income_tax_after_credits_thousands"])
    ftc = float(row["foreign_tax_credit_thousands"])
    base = float(row["income_subject_to_tax_thousands"])

    foreign_share = (ftc / CURRENT_CORPORATE_RATE) / base
    non_ftc_credits = (before - after) - ftc
    domestic_before = before - ftc
    return (1.0 - foreign_share) * (1.0 - non_ftc_credits / domestic_before)


def credit_realized_base_billions(tax_year: int | None = None) -> float:
    """
    SOI's statutory base after credits: the base that, at 21%, gives receipts.

    ``income subject to tax`` times the share of a pre-credit dollar that
    reaches receipts. $2,039.92B for TY2022. This is the quantity CBO's own
    projected corporate receipts divided by the statutory rate is a projection
    *of*, which is what :data:`BASE_PER_DOLLAR_OF_RECEIPTS` measures.
    """
    return statutory_base_billions(tax_year) * credit_realization_ratio(tax_year)


@lru_cache(maxsize=1)
def _load_cbo_receipts() -> tuple[dict[str, str], ...]:
    """Read the transcribed CBO corporate-receipts projections, comments stripped."""
    with CBO_RECEIPTS_PATH.open(encoding="utf-8") as handle:
        body = (line for line in handle if not line.startswith("#"))
        return tuple(csv.DictReader(body))


def _in_revenue_table(vintage: str) -> bool:
    """Whether CBO's revenue table holds this edition under its own name.

    Those editions are read from :mod:`fiscal_model.cbo_revenue_detail`, so no
    figure is transcribed twice. February 2024 is not one of them: under that
    name the table holds CBO's June 2024 edition, the nearest one CBO publishes
    there, and :data:`CBO_RECEIPTS_PATH` holds February's own path.
    """
    return cbo_revenue_provenance().get(vintage, {}).get("match") == "exact"


def cbo_receipts_by_fiscal_year(
    vintage: str | None = None,
) -> tuple[tuple[int, float], ...]:
    """
    One edition's corporate receipts path, sorted by fiscal year.

    ``None`` is the edition in use. An edition from CBO's revenue table opens
    with the last finished fiscal year, which CBO records as an actual. The
    others hold their ten projected years only.

    A vintage with no transcribed block raises rather than falling back to
    another one's numbers: a score reported as "on the January 2025 baseline"
    when it was computed on February 2024's would be a false provenance claim,
    and the caller decides what to do about it.
    """
    return _receipts_path(vintage or current_edition())


@lru_cache(maxsize=8)
def _receipts_path(vintage: str) -> tuple[tuple[int, float], ...]:
    if _in_revenue_table(vintage):
        rows = tuple(cbo_revenue_series(vintage, REVENUE_TABLE_SERIES).items())
    else:
        rows = tuple(
            (int(row["fiscal_year"]), float(row["corporate_receipts_billions"]))
            for row in _load_cbo_receipts()
            if row["vintage"] == vintage
        )
    if len(rows) < 2:
        raise KeyError(
            f"No corporate-receipts path transcribed for vintage {vintage!r}; "
            f"the editions on file are {sorted(CORPORATE_RECEIPTS_BLOCK_SOURCING)}"
        )
    return tuple(sorted(rows))


def corporate_receipts_sourcing(vintage: str) -> str:
    """The grade of one receipts block, or ``"ungraded"`` if it has none."""
    if _in_revenue_table(vintage):
        return "published_path"
    return CORPORATE_RECEIPTS_BLOCK_SOURCING.get(vintage, "ungraded")


def corporate_receipts_document(vintage: str) -> str:
    """The CBO table one receipts block is transcribed from."""
    if vintage not in CORPORATE_RECEIPTS_BLOCK_DOCUMENT and _in_revenue_table(vintage):
        return f"CBO, Revenue Projections, by Category ({edition_label(vintage)})"
    try:
        return CORPORATE_RECEIPTS_BLOCK_DOCUMENT[vintage]
    except KeyError:
        raise KeyError(
            f"No document recorded for corporate-receipts block {vintage!r}; "
            f"the editions on file are {sorted(CORPORATE_RECEIPTS_BLOCK_DOCUMENT)}"
        ) from None


def cbo_corporate_receipts(
    fiscal_year: int, vintage: str | None = None
) -> float:
    """
    CBO's corporate income tax receipts for a fiscal year, in billions.

    Outside the tabulated window the nearest observed growth rate is continued,
    so a caller that asks for a year the vintage does not project gets an
    extrapolation rather than a silent clamp — the rule
    :func:`payroll.covered_earnings` uses on CBO's wage path from the same
    publication.
    """
    table = cbo_receipts_by_fiscal_year(vintage)
    first_year, first_value = table[0]
    last_year, last_value = table[-1]

    if fiscal_year < first_year:
        growth = (table[1][1] / first_value) - 1.0
        return first_value / ((1 + growth) ** (first_year - fiscal_year))
    if fiscal_year > last_year:
        growth = (last_value / table[-2][1]) - 1.0
        return last_value * ((1 + growth) ** (fiscal_year - last_year))
    return dict(table)[fiscal_year]


@lru_cache(maxsize=1)
def _load_actual_receipts() -> tuple[dict[str, str], ...]:
    """Read the transcribed Treasury MTS actuals, comments stripped."""
    with MTS_RECEIPTS_PATH.open(encoding="utf-8") as handle:
        body = (line for line in handle if not line.startswith("#"))
        return tuple(csv.DictReader(body))


def actual_corporate_receipts(fiscal_year: int) -> float:
    """Treasury's actual net corporate receipts for a completed fiscal year, $B."""
    for row in _load_actual_receipts():
        if int(row["fiscal_year"]) == fiscal_year:
            return float(row["net_corporate_receipts_dollars"]) / 1e9
    raise KeyError(
        f"No Treasury MTS corporate receipts transcribed for FY{fiscal_year}"
    )


@lru_cache(maxsize=1)
def base_per_dollar_of_receipts() -> float:
    """
    Statutory base per dollar of corporate receipts, measured once on history.

    SOI's credit-realized statutory base for :data:`RECEIPTS_ANCHOR_YEAR`
    divided by Treasury's actual net corporate receipts for the same year:
    ``2,039.92 / 424.865 = 4.80133``, against ``1 / 0.21 = 4.76190`` — 0.83%
    apart. Two published series, built from different data by different
    agencies, measuring the same year's base and landing within one percent of
    each other. That agreement is what makes projecting the base off CBO's
    receipts path a change of *vintage* rather than of *concept*, and it is
    asserted in ``tests/test_corporate_derived.py`` rather than described here.

    It is **not** a marginal-realization share. The total factor that would
    reproduce CBO Option 64 is 0.5785 and JCT's own steady-state marginal share
    against this baseline is 0.590; ``planning/memos/CORPORATE_PER_POINT_YIELD.md``
    §6 names both and forbids picking either, because JCT's 0.59 is its answer
    read backwards and is not separable from the behavioural term this module
    already applies. This is ``1.0083 / tau``.
    """
    return credit_realized_base_billions(RECEIPTS_ANCHOR_YEAR) / actual_corporate_receipts(
        RECEIPTS_ANCHOR_YEAR
    )


#: Module-level alias for the ratio above, for callers that want the number.
BASE_PER_DOLLAR_OF_RECEIPTS = base_per_dollar_of_receipts()


# =============================================================================
# MARGINAL CREDIT FACTOR — FITTED TO TWO HOUSES OUTSIDE THE SCORECARD, JCT HELD OUT
# =============================================================================

#: CBO February 2024 Outlook (pub. 59710) Table 1-1 printed total, the
#: denominator Tax Foundation 2024 and PWBM 2024 are normalised against.
#: Same figure ``estimator_ranges.CORPORATE_RECORD_2024`` carries.
CBO_FEB_2024_CORPORATE_RECEIPTS_10YR_BILLIONS = 5094.0

#: Published *rate-only* implied marginal shares that are **not** in the
#: out-of-sample battery **and are not the target of any scorecard row**. Each share is the memo's §4 metric:
#: ``|10yr| / Δτ / 10 / (vintage receipts / τ / 10)``.
#:
#: Held out: the four JCT Options +1pp rows (the ``corporate`` class). TPC's
#: 2020 −$730B row is excluded because its denominator is CBO's September 2020
#: COVID-outlier path, the same caveat the 2020 Options row already carries.
#: ``biden_corporate_28`` (Treasury FY2025, rate + GILTI) and
#: ``trump_corporate_15`` (rate cut plus an unsourced bonus-depreciation leg)
#: are not in this set. Nor is Treasury's FY2022 Green Book rate-only row
#: (−$857.817B): it is the target of ``biden_corporate_28_fy2022``, which is
#: never to be fitted, and fitting to it is why PR #254 could not merge.
#:
#: The factor this produces is a **fitted scalar**, calibrated to these two
#: houses. The §38(c) carryforward channel points this way, but nobody
#: publishes the constrained-taxpayer share that would measure it, so every
#: surface says "calibrated to Tax Foundation and PWBM", never "sourced".
#:
#: Sources, all already transcribed in ``corporate_rate_scores.csv``:
#: Tax Foundation *Biden Budget Tax Proposals* (21 June 2024) Table 4,
#: −$935.8B over FY2025–2034; PWBM *President Biden's FY2025 Budget Proposal*
#: (22 May 2024) Table 1, −$1,093B over the same window.
RATE_ONLY_CALIBRATION_SHARES: dict[str, float] = {
    "tax_foundation_fy2025_2034": (
        935.8 / 0.07 / 10.0 / (CBO_FEB_2024_CORPORATE_RECEIPTS_10YR_BILLIONS / CURRENT_CORPORATE_RATE / 10.0)
    ),
    "pwbm_fy2025_2034": (
        1093.0 / 0.07 / 10.0 / (CBO_FEB_2024_CORPORATE_RECEIPTS_10YR_BILLIONS / CURRENT_CORPORATE_RATE / 10.0)
    ),
}

RATE_ONLY_CALIBRATION_MEAN_SHARE = (
    sum(RATE_ONLY_CALIBRATION_SHARES.values()) / len(RATE_ONLY_CALIBRATION_SHARES)
)

#: The four JCT Options +1pp rows. Named so a test can fail if a calibration
#: share is ever taken from this set.
RATE_ONLY_HOLDOUT_POLICY_IDS: tuple[str, ...] = (
    "cbo2019_opt24_corporate_rate_1pp",
    "cbo2021_opt19_corporate_rate_1pp",
    "cbo2023_opt50_corporate_rate_1pp",
    "cbo_opt64_corporate_rate_1pp",
)

#: Window the calibration mean is measured against: CBO February 2024,
#: FY2025–2034. The factor is then applied on every vintage — it is a
#: realization ratio, not a receipts-path property.
_CALIBRATION_WINDOW_START_YEAR = 2025
_CALIBRATION_WINDOW_YEARS = 10


def window_marginal_share(
    rate_change: float = 0.01,
    vintage: str = CALIBRATION_RECEIPTS_VINTAGE,
    start_year: int = _CALIBRATION_WINDOW_START_YEAR,
    duration_years: int = _CALIBRATION_WINDOW_YEARS,
    credit_factor: float = 1.0,
) -> float:
    """Implied share of the vintage's average receipts-implied base.

    Net ten-year yield (after the Heckemeyer offset and IRC §6655 phase)
    divided by ``Δτ`` divided by the vintage's average ``receipts / τ``. The
    defaults are the calibration's own edition and window.
    ``credit_factor=1.0`` is the mechanical identity before extra §38(c)
    absorption; :func:`marginal_credit_factor` is the calibrated value.
    """
    new_rate = CURRENT_CORPORATE_RATE + rate_change
    net_total = 0.0
    avg_base_total = 0.0
    behavioral = 1.0 - PROFIT_SHIFTING_SEMI_ELASTICITY * new_rate
    carry = 1.0 - ESTIMATED_PAYMENT_SAME_FY_SHARE
    for offset in range(duration_years):
        year = start_year + offset
        receipts = cbo_corporate_receipts(year, vintage)
        base = receipts * BASE_PER_DOLLAR_OF_RECEIPTS * credit_factor
        static = rate_change * base
        if offset == 0:
            phase = ESTIMATED_PAYMENT_SAME_FY_SHARE
        else:
            prior = (
                cbo_corporate_receipts(year - 1, vintage)
                * BASE_PER_DOLLAR_OF_RECEIPTS
                * credit_factor
            )
            phase = ESTIMATED_PAYMENT_SAME_FY_SHARE + carry * (prior / base)
        net_total += static * behavioral * phase
        avg_base_total += receipts / CURRENT_CORPORATE_RATE
    return (net_total / rate_change) / avg_base_total


@lru_cache(maxsize=1)
def mechanical_plus_one_pp_share() -> float:
    """The derived +1pp share with average credit realization, before §38(c)."""
    return window_marginal_share(0.01, credit_factor=1.0)


@lru_cache(maxsize=1)
def marginal_credit_factor() -> float:
    """Scale the credit-realized base so a +1pp step matches the calibration mean.

    The derived path books the *average* credit realization inside
    :data:`BASE_PER_DOLLAR_OF_RECEIPTS`. A statutory rate change also unlocks
    (or, on a cut, locks) §38(c) general-business-credit carryforwards — CBO
    2018 Option 24 is the only *Options* narrative that names the channel.
    Form 3800 publishes the stock and the cap, not the constrained *tax*
    share (R5; SOI's excess-position tables stop at TY2010).

    This factor is the ratio of :data:`RATE_ONLY_CALIBRATION_MEAN_SHARE` to
    the mechanical +1pp share, both on :data:`CALIBRATION_RECEIPTS_VINTAGE`.
    The two houses' 2026 estimates are higher and do not agree on a value
    (``planning/lanes/REVIEW_corporate_receipts.md`` §2.2), so the factor was not
    reset to them. It is **not** JCT's 0.559 and it is **not**
    the 0.5785 that reproduces Option 64: those four rows are held out, and
    a test refuses a factor that lands the +1pp share within one point of
    either forbidden number. The implied extra absorption sits between the
    average GBC rate already in the receipts identity and the statutory 75%
    cap, which is the check Form 3800's Part II lines support.
    """
    return RATE_ONLY_CALIBRATION_MEAN_SHARE / mechanical_plus_one_pp_share()


def projected_statutory_base(
    fiscal_year: int, vintage: str | None = None
) -> float:
    """
    The credit-realized statutory base a rate change reaches in a fiscal year.

    CBO's own projected corporate receipts for that year, converted to a base
    at the ratio measured on the anchor year. The credit-realization ratio is
    **not** applied on top: it is inside the anchor (SOI's base is credit
    realized there) and inside the path (receipts are credit realized by
    definition), and applying it twice was the double count this construction
    exists to avoid.

    ``vintage`` names which CBO edition's receipts path to read. The default is
    the edition in use, which every factory, preset and app surface takes. The four
    Tier 1 corporate ``+1pp`` rows name the edition their own *Options* volume
    was priced against, so a target published on the April 2018 baseline is
    scored against April 2018's receipts rather than against today's.

    **One ratio, every path.** :data:`BASE_PER_DOLLAR_OF_RECEIPTS` is not
    re-anchored per vintage and must not be. It is ``1.0083 / tau`` — a wedge
    between two published measurements of *one completed year's* base, measured
    at a 21 percent statutory rate. April 2018's own completed history is FY2017
    (35 percent) and FY2018 (the IRC section 15 blended-rate transition, whose
    receipts are $204.7B against FY2017's $297.0B), and September 2020's is
    FY2019 and a pandemic FY2020; none is a year the ratio the identity needs
    could be measured on, and all four rows price a 21 percent -> 22 percent
    change. Four ratios chosen against four targets would also be a fitted
    degree of freedom per row, which ``MODELING_IMPROVEMENT.md`` section 4
    forbids. See ``planning/lanes/CORP_outlook_vintages.md`` section 1.4.

    A block this module has not graded ``published_path`` raises rather than
    being scored: the grade is a provenance claim, and a reconstruction
    reported as CBO's own path is the failure
    ``baseline.CORPORATE_RECEIPTS_SOURCING`` exists to prevent.
    """
    vintage = vintage or current_edition()
    grade = corporate_receipts_sourcing(vintage)
    if grade != "published_path":
        raise ValueError(
            f"Corporate receipts block {vintage!r} is graded {grade!r}, not "
            "'published_path'; a rate change may only be priced against a path "
            "every year of which is CBO's own published figure"
        )
    return cbo_corporate_receipts(fiscal_year, vintage) * BASE_PER_DOLLAR_OF_RECEIPTS


# =============================================================================
# CBO'S LOSS-FIRM HAIRCUT — READ, TESTED, AND DELIBERATELY NOT APPLIED
# =============================================================================

CBO_LOSS_FIRM_HAIRCUT_PATH = (
    Path(__file__).parent / "data_files" / "corporate" / "cbo_loss_firm_haircut.csv"
)

#: The commit the two constants were transcribed at, so "CBO's 0.85" can be
#: checked rather than believed. ``github.com/US-CBO/business-investment-model``;
#: the constants are ``source_code/Create_Tax_Data.prg:32-33`` and the SOI 2005
#: derivation is the comment at ``:21-27``.
CBO_BUSINESS_INVESTMENT_MODEL_COMMIT = "6cb4cea63591d82fa6c6cfe7cf5cb05e3c63732d"


@lru_cache(maxsize=1)
def load_cbo_loss_firm_haircut() -> tuple[dict[str, str], ...]:
    """Read the transcribed CBO haircut constants, comments stripped."""
    with CBO_LOSS_FIRM_HAIRCUT_PATH.open(encoding="utf-8") as handle:
        body = (line for line in handle if not line.startswith("#"))
        return tuple(csv.DictReader(body))


def cbo_loss_firm_haircut(variable: str = "dmyrevnfc") -> float:
    """
    CBO's adjustment to the *statutory rate* for loss-making firms (and nonprofits).

    ``dmyrevnfc`` is 0.85, the loss-firm adjustment for nonfinancial corporate
    business; ``dmyrevx`` is 0.80, that same factor further reduced by the
    nonprofit share of private nonresidential investment. The pair is **not**
    financial versus nonfinancial — CBO's own comment says so and there is no
    third series in the source — which matters because a sector split is the one
    thing a base-side application of it would have needed.

    Nothing in this module multiplies a score by this number, and
    :func:`loss_firm_haircut_is_redundant` is why.
    """
    for row in load_cbo_loss_firm_haircut():
        if row["variable"] == variable:
            return float(row["factor"])
    raise KeyError(
        f"No CBO haircut transcribed for {variable!r}; "
        f"{CBO_LOSS_FIRM_HAIRCUT_PATH.name} carries "
        f"{sorted(row['variable'] for row in load_cbo_loss_firm_haircut())}"
    )


def loss_firm_haircut_is_redundant(tax_year: int | None = None) -> dict[str, float]:
    """
    Measure whether the derived base already nets the losses CBO's factor prices.

    CBO's 0.85 converts an *economy-wide* marginal investment return into the
    part of it that a taxpaying firm earns: its derivation is net income on all
    active corporation returns over net income on returns with **positive** net
    income, 87.2% in SOI 2005. This module's derived path multiplies a *base*
    which is CBO's projected corporate receipts divided by the statutory rate,
    and receipts are what loss-making firms' zero tax already produces.

    The check computes the same quantity from the module's own SOI file, which
    publishes the net operating loss deduction beside the base it has already
    been subtracted from. Returns the two ratios and their gap in percentage
    points. They agree closely enough that applying CBO's factor on top would
    price the same losses twice — so it is not applied, and
    ``tests/test_corporate_loss_firm_haircut.py`` fails if it ever is.

    The residual gap is not a smaller haircut waiting to be applied. CBO's is a
    2005 *flow* of current-year losses and SOI's is a post-TCJA *stock* of
    carryforwards actually used under section 172(a)'s 80% limitation; choosing
    a number from the difference between two differently-defined ratios two
    decades apart would be asserting a share, which
    ``planning/memos/CORPORATE_PER_POINT_YIELD.md`` §7(i) forbids by name.
    """
    row = soi_row(tax_year)
    base = float(row["income_subject_to_tax_thousands"])
    nol = float(row["net_operating_loss_deduction_thousands"])
    soi_loss_share = nol / (base + nol)

    cbo_row = next(
        r for r in load_cbo_loss_firm_haircut() if r["variable"] == "dmyrevnfc"
    )
    cbo_loss_share = 1.0 - (
        float(cbo_row["soi_2005_net_income_all_active_returns_thousands"])
        / float(cbo_row["soi_2005_net_income_positive_returns_thousands"])
    )
    return {
        "soi_nol_share_of_pre_nol_base": soi_loss_share,
        "cbo_loss_share_of_positive_net_income": cbo_loss_share,
        "gap_pp": (cbo_loss_share - soi_loss_share) * 100.0,
    }


# =============================================================================
# CREDIT CARRYFORWARD STOCKS — ACQUIRED, BOUNDED, AND NOT PRICED
# =============================================================================

CREDIT_CARRYFORWARD_PATH = (
    Path(__file__).parent
    / "data_files"
    / "corporate"
    / "credit_carryforward_stocks.csv"
)

#: IRC section 38(c): the general business credit is limited to net income tax
#: less the greater of tentative minimum tax or **25%** of net regular tax
#: liability above $25,000. Post-TCJA corporate TMT is zero for the years these
#: statistics cover, so the binding cap is ``1 - 0.25 = 0.75`` of regular tax —
#: and it rises with the statutory rate, which is the whole mechanism CBO's
#: 2018 Option 24 narrative describes.
SECTION_38C_ALLOWED_SHARE_OF_REGULAR_TAX = 0.75


@lru_cache(maxsize=1)
def load_credit_carryforward_stocks() -> tuple[dict[str, str], ...]:
    """Read the transcribed Form 3800 and Form 1118 statistics, comments stripped."""
    with CREDIT_CARRYFORWARD_PATH.open(encoding="utf-8") as handle:
        body = (line for line in handle if not line.startswith("#"))
        return tuple(csv.DictReader(body))


def credit_carryforward_item(item: str) -> float:
    """One transcribed statistic, in billions of dollars."""
    for row in load_credit_carryforward_stocks():
        if row["item"] == item:
            if not row["amount_thousands"]:
                raise KeyError(f"{item!r} carries a count, not a money amount")
            return float(row["amount_thousands"]) / 1e6
    raise KeyError(f"No credit-carryforward statistic transcribed for {item!r}")


def credit_absorption_bounds(tax_year: int | None = None) -> dict[str, float]:
    """
    Bound the marginal credit absorption a statutory rate increase unlocks.

    The derived path prices a point of rate against a **credit-realized** base,
    which is the same as assuming the marginal credit absorption equals the
    average one — ``1 - credit_realization_ratio()``, 29.15% of every extra
    pre-credit dollar. Whether that substitution is generous or mean is the
    open question in ``planning/memos/CORPORATE_PER_POINT_YIELD.md`` §7(i), and
    this function bounds it from the two statutory caps that move with the rate.

    **Section 904.** The limitation is the US tax on foreign-source taxable
    income, so a rate increase raises it by ``Δτ × FSTI`` — but only an
    excess-credit taxpayer converts that into extra credit. At the upper bound
    every claimant is excess-credit, which is exactly what
    :func:`section_904_realization_ratio` already assumes, and the absorption is
    the limitation base over the statutory base.

    **Section 38(c).** The cap is 75% of regular tax and rises with the rate, so
    a carryforward holder absorbs up to
    :data:`SECTION_38C_ALLOWED_SHARE_OF_REGULAR_TAX` of the extra tax. Its own
    upper bound is therefore far above the section 904 one; its realized size
    depends on the share of the base held by taxpayers who are both capped and
    holding stock, **which is not published for any post-TCJA year** (the SOI
    excess-position tables stop at TY2010). No point estimate is returned, and
    nothing in this function multiplies one. The calibrated
    :func:`marginal_credit_factor` is a *house-mean share*, not a Form 3800
    identification, and lives on the derived rate channel rather than here.

    The reading that matters: the section 904 bound and the average substitution
    are within a third of a percentage point of each other, so the leftover
    channel is section 38(c). The extra absorption the credit factor implies
    sits between the average GBC claim rate and the statutory 75% cap, which
    is the check these lines support.
    """
    base = statutory_base_billions(tax_year)
    limitation = credit_carryforward_item("form_1118_col18_limitation")
    available = credit_carryforward_item("form_1118_col17_taxes_available_for_credit")
    claimed = credit_carryforward_item("form_1118_col2_ftc_claimed")
    gbc_stock = credit_carryforward_item(
        "form_3800_part_i_line_4_carryforward_to_2022"
    ) + credit_carryforward_item("form_3800_part_ii_line_34_carryforward_to_2022")
    # SOI suppresses this cell in some years (TY2021 is blank on the transcribed
    # file), and a blank must raise rather than become a zero that silently makes
    # the stock look infinitely large in years-of-claims.
    claimed_cell = soi_row(tax_year)["general_business_credit_thousands"]
    if not claimed_cell:
        raise KeyError(
            "SOI Table 11 publishes no general business credit for tax year "
            f"{latest_soi_tax_year() if tax_year is None else tax_year}; "
            "the section 38(c) bound cannot be measured on it"
        )
    gbc_claimed = float(claimed_cell) / 1e6

    line7 = credit_carryforward_item("form_3800_part_ii_line_7_regular_tax")
    line6 = credit_carryforward_item("form_3800_part_i_line_6_total")
    line17 = credit_carryforward_item("form_3800_part_ii_line_17_allowed_part_i")
    statutory_tax = float(soi_row(tax_year)["income_tax_thousands"]) / 1e6
    extra_absorption = credit_realization_ratio(tax_year) * (
        1.0 - marginal_credit_factor()
    )
    return {
        "average_substitution_in_use": 1.0 - credit_realization_ratio(tax_year),
        "section_904_upper_bound": (limitation / CURRENT_CORPORATE_RATE) / base,
        "section_904_lower_bound": 0.0,
        "section_904_unclaimed_foreign_taxes_billions": available - claimed,
        "section_38c_upper_bound": SECTION_38C_ALLOWED_SHARE_OF_REGULAR_TAX,
        "section_38c_carryforward_stock_billions": gbc_stock,
        "section_38c_claimed_billions": gbc_claimed,
        "section_38c_stock_in_years_of_claims": gbc_stock / gbc_claimed,
        "gbc_filers_share_of_statutory_tax": line7 / statutory_tax,
        "section_38c_part_i_unused_billions": line6 - line17,
        "extra_absorption_of_precredit_tax": extra_absorption,
    }


@dataclass
class CorporateTaxPolicy(TaxPolicy):
    """
    Corporate tax policy with detailed corporate-specific parameters.

    Supports:
    - Corporate rate changes
    - Pass-through business income effects
    - International provisions (GILTI/FDII)
    - R&D and depreciation changes
    - Book minimum tax

    Behavioral response:
    - Corporate investment responds to after-tax returns
    - Elasticity of corporate tax revenue: ~0.3-0.5
    - Pass-through allocation responds to rate differentials
    """

    # Rate change (additive, e.g., +0.07 for 21%→28%)
    rate_change: float = 0.0
    baseline_rate: float = CURRENT_CORPORATE_RATE
    new_rate: float | None = None  # Alternative: specify new rate directly

    # Behavioral response
    # Corporate income elasticity is lower than individual ETI
    # CBO/JCT use ~0.2-0.3 for corporate
    corporate_elasticity: float = 0.25

    # Revenue base
    # If not provided, uses default baseline
    baseline_revenue_billions: float = BASELINE_CORPORATE_REVENUE_BILLIONS
    baseline_profits_billions: float = BASELINE_TAXABLE_PROFITS_BILLIONS

    # Pass-through income effects
    # When corporate rate changes, some income shifts to/from pass-through
    include_passthrough_effects: bool = True
    passthrough_shift_elasticity: float = 0.15  # Share of pass-through that shifts

    # International provisions
    # GILTI: Global Intangible Low-Taxed Income (anti-offshoring)
    # FDII: Foreign-Derived Intangible Income (export incentive)
    gilti_rate_change: float = 0.0  # Change in GILTI rate (currently 10.5%)
    fdii_rate_change: float = 0.0  # Change in FDII rate (currently 13.125%)
    eliminate_fdii: bool = False  # Biden proposal to repeal FDII

    # R&D expensing
    # TCJA requires R&D amortization over 5 years starting 2022
    restore_rd_expensing: bool = False  # Bipartisan proposal to restore immediate expensing

    # Bonus depreciation
    # TCJA 100% bonus depreciation phasing down: 80% (2023), 60% (2024), 40% (2025), 20% (2026), 0% (2027)
    extend_bonus_depreciation: bool = False  # Extend 100% bonus depreciation

    # Book minimum tax (IRA 2022)
    # 15% minimum on adjusted financial statement income for >$1B corps
    adjust_book_minimum: bool = False
    book_minimum_rate_change: float = 0.0  # Change in 15% rate

    # Scoring mode: "reported" (fitted profits aggregate, flat offset) or
    # "derived" (SOI statutory base, published credit ratio, semi-elastic
    # offset, IRC 6655 timing). See CORPORATE_APP_MODE for which one ships.
    mode: str = CORPORATE_APP_MODE

    # Derived-mode behavioural parameter. Frozen at the module constant; a
    # per-case value here would be exactly what MODELING_IMPROVEMENT.md §4
    # forbids, and no factory or validation shape sets it.
    profit_shifting_semi_elasticity: float = PROFIT_SHIFTING_SEMI_ELASTICITY

    # Which CBO edition's corporate receipts path the derived rate channel
    # prices against. A SHAPE INPUT, not a parameter: a validation row names the
    # edition its published figure was measured on, and every other caller takes
    # the edition in use: the four option checks name theirs through
    # `CBOScore.corporate_receipts_vintage`, and the three real-policy checks from
    # before the July 2025 tax law through their validation scenarios. Inert in
    # `reported` mode, which reads no receipts path.
    receipts_vintage: str = field(default_factory=current_edition)

    # Share of a year's corporate tax paid in the same year. A page counts fiscal
    # years, and three of the four instalments fall inside the fiscal year. A
    # source that counts calendar years, such as Tax Foundation, has the whole
    # year's tax in the year, so a row compared with it sets 1.0. Inert in
    # `reported` mode.
    same_fiscal_year_share: float = ESTIMATED_PAYMENT_SAME_FY_SHARE

    def own_edition(self) -> str | None:
        """The receipts a rate change is priced on."""
        return self.receipts_vintage

    def __post_init__(self):
        """Set policy type to corporate."""
        self.policy_type = PolicyType.CORPORATE_TAX
        if self.mode not in CORPORATE_MODES:
            raise ValueError(
                f"Unknown corporate scoring mode {self.mode!r}; "
                f"expected one of {CORPORATE_MODES}"
            )
        super().__post_init__()

    def uses_projected_base(self) -> bool:
        """
        Whether the rate channel carries its own year-indexed base path.

        True in ``derived`` mode. The scoring engine reads it to decide whether
        to ask for the year and whether to apply its own 4%/yr growth: the
        projected base already carries CBO's growth, so growing it again would
        double-count. Exactly the question
        ``PayrollTaxPolicy.uses_covered_earnings_base`` answers.
        """
        return self.mode == CORPORATE_MODE_DERIVED

    def get_phase_in_factor(self, year: int) -> float:
        """
        Phase-in factor, carrying IRC section 6655 settlement timing in derived mode.

        A tax-year liability change is not a fiscal-year receipt change. Three
        of the four estimated instalments fall inside the tax year's own fiscal
        year and one falls in the next, so
        ``FY_t = 0.75 L_t + 0.25 L_(t-1)``, with 0.75 read from
        :attr:`same_fiscal_year_share`. That convolution used to collapse to
        a constant — ``0.75 + 0.25 / (1 + g) = 0.99038`` — because ``L`` grew at
        a constant :data:`CORPORATE_BASE_GROWTH`. On a projected path it does
        not, so the factor is the convolution itself, ``0.75 + 0.25 B(t-1)/B(t)``,
        which degenerates to the old closed form under constant growth. It stays
        expressed as a phase factor so the behavioural offset (computed on the
        phased revenue) is timed with it.

        The factor **exceeds 1.0** wherever the projected base falls, which is
        not a bug: a fiscal year that collects a quarter of a larger previous
        tax year collects more than its own. CBO's February 2024 path falls in
        FY2026 and FY2027, and its February 2026 path in FY2026.

        ``reported`` mode returns the base class's factor unchanged.
        """
        base = super().get_phase_in_factor(year)
        if self.mode != CORPORATE_MODE_DERIVED or base == 0.0:
            return base
        if year <= self.start_year:
            return base * self.same_fiscal_year_share
        carry = 1.0 - self.same_fiscal_year_share
        prior_share = projected_statutory_base(
            year - 1, self.receipts_vintage
        ) / projected_statutory_base(year, self.receipts_vintage)
        return base * (self.same_fiscal_year_share + carry * prior_share)

    def _derived_rate_effect(self, year: int | None = None) -> float:
        """
        Rate-channel revenue change in a fiscal year, from published inputs.

        ``delta x`` :func:`projected_statutory_base` ``x``
        :func:`marginal_credit_factor` — CBO's own projected corporate
        receipts for that year, converted to a statutory base at the ratio
        measured on the TY2022/FY2022 anchor, then scaled from average to
        marginal credit realization. ``year=None`` returns ``start_year``'s
        figure, which is what the component breakdown prints.

        The base used to be SOI's TY2022 level aged at a flat 4%/yr, which grew
        2.8x faster than the baseline it was scored against and priced more than
        100% of that baseline's own average base by FY2034. Nothing here reads
        the baseline *object*, so the derived score is still independent of the
        vintage it is run on — the property ``validation/cbo_options.py`` claims
        for every uncalibrated shape. The path is a transcribed CBO table, an
        input like SOI's, not a level read off the scorer.
        """
        delta = self._get_reform_rate() - self.baseline_rate
        if delta == 0.0:
            return 0.0
        fiscal_year = self.start_year if year is None else year
        return (
            delta
            * projected_statutory_base(fiscal_year, self.receipts_vintage)
            * marginal_credit_factor()
        )

    def _get_reform_rate(self) -> float:
        """Get the reform corporate tax rate."""
        if self.new_rate is not None:
            return float(self.new_rate)
        return float(self.baseline_rate + self.rate_change)

    def estimate_static_revenue_effect(self, baseline_revenue: float,
                                       use_real_data: bool = True,
                                       year: int | None = None) -> float:
        """
        Estimate static revenue effect from corporate rate change.

        In ``reported`` mode the formula is
            ΔRevenue = ΔRate × Taxable_Profits
        against the fitted profits aggregate, and the engine grows the result at
        :data:`CORPORATE_BASE_GROWTH`. In ``derived`` mode it is
            ΔRevenue = ΔRate × (projected statutory base for ``year``)
        against CBO's own projected corporate receipts path — see
        :meth:`_derived_rate_effect` — and the engine applies no growth, because
        the path carries it.

        Either way this is the mechanical change before behavioral responses.
        The international, R&D, depreciation and book-minimum channels below are
        the same constants in both modes and grow at
        :data:`CORPORATE_BASE_GROWTH` in both. In ``reported`` mode the engine
        does that growing; in ``derived`` mode the engine's growth is switched
        off for the whole policy, so the four channels are grown here instead.
        The alternative — one growth rate for the whole static effect — would
        have meant either regrowing a path or freezing four annual constants,
        and neither is what this lane changed.

        Args:
            baseline_revenue: Baseline corporate revenue (can use or override)
            use_real_data: Whether to use empirical baseline data
            year: Fiscal year being scored. Read in ``derived`` mode only;
                ``None`` means ``start_year``.

        Returns:
            Static revenue change in billions (positive = revenue gain)
        """
        other_growth = 1.0
        if self.mode == CORPORATE_MODE_DERIVED:
            static_effect = self._derived_rate_effect(year)
            if year is not None:
                other_growth = (1.0 + CORPORATE_BASE_GROWTH) ** (year - self.start_year)
        else:
            # Use stored profits base or estimate from revenue
            profits = self.baseline_profits_billions
            if profits <= 0:
                # Estimate from baseline revenue and current rate
                profits = (
                    baseline_revenue / self.baseline_rate if self.baseline_rate > 0 else 0
                )

            # Core rate change effect
            rate_change = self._get_reform_rate() - self.baseline_rate
            static_effect = rate_change * profits

        other_effects = (
            # International provision effects
            self._estimate_international_effects()
            # R&D expensing effect
            + self._estimate_rd_effect()
            # Bonus depreciation effect
            + self._estimate_bonus_depreciation_effect()
            # Book minimum effect
            + self._estimate_book_minimum_effect()
        )

        return static_effect + other_effects * other_growth

    def _estimate_international_effects(self) -> float:
        """Estimate revenue from GILTI/FDII changes."""
        effect = 0.0

        # GILTI rate change (higher rate = more revenue)
        if self.gilti_rate_change != 0:
            # GILTI base ~$250B, taxed at 10.5%
            gilti_base = 250.0
            effect += self.gilti_rate_change * gilti_base

        # FDII repeal (eliminating deduction = revenue gain)
        if self.eliminate_fdii:
            # FDII costs ~$20B/year in revenue
            effect += FDII_COST_BILLIONS

        return effect

    def _estimate_rd_effect(self) -> float:
        """Estimate revenue from R&D expensing changes."""
        if not self.restore_rd_expensing:
            return 0.0

        # Restoring R&D expensing costs ~$10-15B/year
        # This is a timing difference that grows over time
        return -12.0  # Costs $12B/year on average

    def _estimate_bonus_depreciation_effect(self) -> float:
        """Estimate revenue from bonus depreciation changes."""
        if not self.extend_bonus_depreciation:
            return 0.0

        # Extending 100% bonus depreciation costs ~$25-30B/year
        # Phaseout schedule: current law raises revenue as bonus % drops
        return -28.0  # Costs $28B/year on average to extend

    def _estimate_book_minimum_effect(self) -> float:
        """Estimate revenue from book minimum tax changes."""
        if not self.adjust_book_minimum or self.book_minimum_rate_change == 0:
            return 0.0

        # Book minimum affects ~150 corporations with >$1B AFSI
        # Base: ~$100B in AFSI subject to minimum
        book_minimum_base = 100.0
        return self.book_minimum_rate_change * book_minimum_base

    def estimate_behavioral_offset(self, static_effect: float) -> float:
        """
        Estimate behavioral response to corporate tax change.

        Corporate behavioral responses include:
        1. Investment reduction (lowers profits and future revenue)
        2. Profit shifting (international tax planning)
        3. Pass-through conversion (shift to/from S-corp/partnership form)

        The offset is smaller than individual ETI because:
        - Corporate profits are less elastic than taxable income
        - Less ability to shift timing (vs individual cap gains)

        ``reported`` mode returns ``static × elasticity × 0.5``, a flat 12.5%
        of the static effect whatever the rate step. It used to return
        ``|static| × elasticity × 0.5`` — unsigned, and the sign matters.
        ``policies_core``'s contract is that the offset carries the static
        effect's sign, so the engine's ``deficit = -static + behavioral`` erodes
        a gain *and* recovers part of a cut; an absolute value instead made a
        corporate rate cut cost **more** than its own static effect. Wave 5 B
        signed the ``derived`` branch and deliberately left the ``abs()`` in
        ``reported``, because ``trump_corporate_15``'s fitted number scored
        through it and that lane shipped no caption. **The offset-sign sweep
        signed it here too** (2026-09-05): the fitted row moves from 0.1% to
        about 22%, which is a finding rather than a regression — no constant was
        retuned to put it back, because the constant had been compensating for
        the sign — and the shipped preset moves with a caption under
        Decision 6. See `planning/lanes/SWEEP_offset_sign.md`.

        ``derived`` mode returns ``static × β × (τ₀ + Δτ)``, signed the same
        way. The base falls by ``β`` per unit of statutory rate
        (:data:`PROFIT_SHIFTING_SEMI_ELASTICITY`), so the revenue lost is that
        contraction valued at the *new* rate — which makes the offset a
        function of the rate level rather than of the step, and the whole
        identity concave in the step.

        Returns:
            Behavioral offset in billions, signed with ``static_effect`` in
            both modes
        """
        if self.mode == CORPORATE_MODE_DERIVED:
            base_offset = (
                static_effect
                * self.profit_shifting_semi_elasticity
                * self._get_reform_rate()
            )
            if self.include_passthrough_effects and self.rate_change != 0:
                shift = self._estimate_passthrough_shift()
                base_offset += math.copysign(shift, static_effect or 1.0)
            return base_offset

        # Base behavioral offset
        base_offset = abs(static_effect) * self.corporate_elasticity * 0.5

        # Pass-through shift effect
        if self.include_passthrough_effects and self.rate_change != 0:
            # When corporate rate rises, some businesses convert to pass-through
            # When corporate rate falls, some pass-through converts to C-corp
            passthrough_shift = self._estimate_passthrough_shift()
            base_offset += passthrough_shift

        # Same sign as the static effect, so the offset erodes it.
        return math.copysign(base_offset, static_effect) if static_effect else 0.0

    def _estimate_passthrough_shift(self) -> float:
        """
        Estimate revenue effect from pass-through/C-corp shifting.

        When corporate rate rises relative to individual rates:
        - Some C-corps convert to S-corps/partnerships
        - Revenue shifts from corporate to individual tax

        When corporate rate falls:
        - Some pass-throughs convert to C-corps
        - Revenue shifts from individual to corporate

        The NET revenue effect depends on rate differential.
        """
        # Current individual top rate: 37% (or 29.6% with 199A deduction)
        individual_effective_rate = 0.296  # With 199A deduction
        new_corporate_rate = self._get_reform_rate()

        # Rate differential drives shifting
        rate_differential = new_corporate_rate - individual_effective_rate

        # If corporate rate exceeds individual, income shifts OUT of C-corps
        # Passthrough income is ~$1.4T; assume 5-10% is marginal
        marginal_passthrough = BASELINE_PASSTHROUGH_INCOME_BILLIONS * 0.07

        # Shift reduces corporate revenue (lost to individual side)
        # But we only count the NET effect (some is recaptured at individual rates)
        if rate_differential > 0:
            # Corporate rate > individual: income shifts to pass-through
            shift_amount = marginal_passthrough * self.passthrough_shift_elasticity
            # Net revenue loss: lose corporate tax, but gain some at individual rate
            net_loss = shift_amount * (new_corporate_rate - individual_effective_rate)
            return abs(net_loss)  # Return as positive offset (revenue lost)
        else:
            # Corporate rate < individual: income shifts TO C-corp
            # This is a revenue GAIN (offset reduces the loss)
            return 0.0  # Captured in base elasticity

    def get_component_breakdown(self) -> dict:
        """
        Get detailed breakdown of corporate tax effects.

        Returns dict with:
        - rate_change_effect: From core rate change
        - international_effect: From GILTI/FDII changes
        - rd_effect: From R&D expensing
        - depreciation_effect: From bonus depreciation
        - book_minimum_effect: From 15% minimum tax
        - behavioral_offset: From behavioral responses

        The ``rate_change_effect`` follows the policy's mode, so a breakdown
        printed beside a score always adds up to that score.
        """
        if self.mode == CORPORATE_MODE_DERIVED:
            rate_effect = self._derived_rate_effect()
        else:
            profits = self.baseline_profits_billions
            rate_change = self._get_reform_rate() - self.baseline_rate
            rate_effect = rate_change * profits
        intl_effect = self._estimate_international_effects()
        rd_effect = self._estimate_rd_effect()
        depreciation_effect = self._estimate_bonus_depreciation_effect()
        book_min_effect = self._estimate_book_minimum_effect()

        static_total = rate_effect + intl_effect + rd_effect + depreciation_effect + book_min_effect
        behavioral = self.estimate_behavioral_offset(static_total)

        return {
            "rate_change_effect": rate_effect,
            "international_effect": intl_effect,
            "rd_effect": rd_effect,
            "depreciation_effect": depreciation_effect,
            "book_minimum_effect": book_min_effect,
            "static_total": static_total,
            "behavioral_offset": behavioral,
            "net_effect": static_total - behavioral,  # Behavioral offset reduces revenue
        }


def create_corporate_rate_change(
    rate_change: float,
    name: str = "Corporate Rate Change",
    include_behavioral: bool = True,
    include_passthrough: bool = True,
    start_year: int = 2025,
    duration_years: int = 10,
    mode: str = CORPORATE_APP_MODE,
) -> CorporateTaxPolicy:
    """
    Create a simple corporate rate change policy.

    Args:
        rate_change: Change in corporate rate (e.g., +0.07 for 21%→28%)
        name: Policy name
        include_behavioral: Include behavioral response
        include_passthrough: Include pass-through shifting
        start_year: Year policy takes effect
        duration_years: Duration of policy

    Returns:
        CorporateTaxPolicy configured for rate change
    """
    new_rate = CURRENT_CORPORATE_RATE + rate_change
    return CorporateTaxPolicy(
        name=name,
        description=f"Change corporate rate from {CURRENT_CORPORATE_RATE*100:.0f}% to {new_rate*100:.0f}%",
        policy_type=PolicyType.CORPORATE_TAX,
        rate_change=rate_change,
        baseline_rate=CURRENT_CORPORATE_RATE,
        corporate_elasticity=0.25 if include_behavioral else 0.0,
        include_passthrough_effects=include_passthrough,
        start_year=start_year,
        duration_years=duration_years,
        mode=mode,
    )


def create_biden_corporate_rate_only(
    mode: str = CORPORATE_APP_MODE,
    *,
    start_year: int = 2025,
    receipts_vintage: str | None = None,
    same_fiscal_year_share: float = ESTIMATED_PAYMENT_SAME_FY_SHARE,
) -> CorporateTaxPolicy:
    """
    Raise the corporate rate from 21% to 28%, rate change only.

    Named for the Biden budgets that proposed it. Since the FY2023 budget,
    Treasury's figure for the proposal has also counted a higher tax on foreign
    profits, which this leaves out.

    Args:
        mode: Scoring mode, as in :class:`CorporateTaxPolicy`.
        start_year: First year at the new rate.
        receipts_vintage: CBO edition to price against. A row compared with an
            older estimate names that estimate's edition.
        same_fiscal_year_share: 1.0 for a row that counts calendar years.
    """
    return CorporateTaxPolicy(
        name="Raise the Corporate Rate to 28%",
        description="Raise the corporate tax rate from 21% to 28%",
        policy_type=PolicyType.CORPORATE_TAX,
        rate_change=0.07,  # 21% → 28%
        baseline_rate=CURRENT_CORPORATE_RATE,
        corporate_elasticity=0.25,
        include_passthrough_effects=True,
        # No international changes - just rate
        gilti_rate_change=0.0,
        eliminate_fdii=False,
        start_year=start_year,
        duration_years=10,
        mode=mode,
        receipts_vintage=receipts_vintage or current_edition(),
        same_fiscal_year_share=same_fiscal_year_share,
    )


def create_biden_corporate_proposal(
    mode: str = CORPORATE_APP_MODE,
) -> CorporateTaxPolicy:
    """
    Create Biden's full FY2025 corporate tax proposal.

    Key components:
    - Raise corporate rate from 21% to 28% (~$1.35T)
    - Increase GILTI rate from 10.5% to 21% (~$300B)
    - Eliminate FDII deduction (~$200B)
    - Other international changes

    Full package estimate: ~$1.8-2.0T over 10 years
    """
    return CorporateTaxPolicy(
        name="Biden Corporate Package (FY2025)",
        description="Biden FY2025 corporate proposals: 28% rate + GILTI increase + FDII repeal",
        policy_type=PolicyType.CORPORATE_TAX,
        rate_change=0.07,  # 21% → 28%
        baseline_rate=CURRENT_CORPORATE_RATE,
        corporate_elasticity=0.25,
        include_passthrough_effects=True,
        # International provisions
        gilti_rate_change=0.105,  # 10.5% → 21% (double the rate)
        eliminate_fdii=True,
        start_year=2025,
        duration_years=10,
        mode=mode,
    )


def create_tcja_corporate_repeal(
    mode: str = CORPORATE_APP_MODE,
) -> CorporateTaxPolicy:
    """
    Create policy to repeal TCJA corporate rate cut (restore 35%).

    This would raise corporate rate from 21% back to 35%.
    Revenue estimate: ~$1.7-2.0T over 10 years (larger than Biden due to higher rate)
    """
    return CorporateTaxPolicy(
        name="Repeal TCJA Corporate Cut",
        description="Restore corporate rate to pre-TCJA 35%",
        policy_type=PolicyType.CORPORATE_TAX,
        rate_change=0.14,  # 21% → 35%
        baseline_rate=CURRENT_CORPORATE_RATE,
        corporate_elasticity=0.30,  # Higher elasticity for larger change
        include_passthrough_effects=True,
        start_year=2025,
        duration_years=10,
        mode=mode,
    )


def create_republican_corporate_cut(
    mode: str = CORPORATE_APP_MODE,
    *,
    start_year: int = 2025,
    receipts_vintage: str | None = None,
    same_fiscal_year_share: float = ESTIMATED_PAYMENT_SAME_FY_SHARE,
) -> CorporateTaxPolicy:
    """
    Cut the corporate rate from 21% to 15%, rate change only.

    Donald Trump proposed it in the 2024 campaign. The arguments are those of
    :func:`create_biden_corporate_rate_only`.

    Until 2026-12-12 this factory also set ``extend_bonus_depreciation=True``,
    which booked an unsourced -$28B a year (about +$288.5B over the window).
    P.L. 119-21 sec. 70301 already made 100% expensing permanent
    (JCX-35-25 ch. 3 A.1, -$362,650M), so on current law there is nothing
    left to extend, and neither published estimate of this reform (PWBM
    +$595B, Tax Foundation +$673.1B) includes it. Owner decision, 12 Dec
    2026; see planning/lanes/REVIEW_corporate_15_bonus_depreciation.md.
    """
    return CorporateTaxPolicy(
        name="Cut the Corporate Rate to 15%",
        description="Cut the corporate tax rate from 21% to 15%",
        policy_type=PolicyType.CORPORATE_TAX,
        rate_change=-0.06,  # 21% → 15%
        baseline_rate=CURRENT_CORPORATE_RATE,
        corporate_elasticity=0.25,
        include_passthrough_effects=True,
        start_year=start_year,
        duration_years=10,
        mode=mode,
        receipts_vintage=receipts_vintage or current_edition(),
        same_fiscal_year_share=same_fiscal_year_share,
    )


def estimate_corporate_rate_revenue(
    rate_change: float,
    include_behavioral: bool = True,
) -> dict:
    """
    Quick estimate of corporate rate change revenue.

    Args:
        rate_change: Change in rate (e.g., +0.07)
        include_behavioral: Include behavioral response

    Returns:
        Dict with 10-year estimate and component breakdown
    """
    policy = create_corporate_rate_change(
        rate_change=rate_change,
        include_behavioral=include_behavioral,
    )

    # Get annual effects
    static = policy.estimate_static_revenue_effect(BASELINE_CORPORATE_REVENUE_BILLIONS)
    behavioral = policy.estimate_behavioral_offset(static) if include_behavioral else 0.0

    # 10-year projection with growth
    annual_net = static - behavioral  # Behavioral reduces revenue
    growth_rate = 0.04  # ~4% annual growth in corporate profits

    ten_year_total = 0.0
    annual_effects = []
    for year in range(10):
        year_effect = annual_net * ((1 + growth_rate) ** year)
        annual_effects.append(year_effect)
        ten_year_total += year_effect

    return {
        "rate_change": rate_change,
        "new_rate": CURRENT_CORPORATE_RATE + rate_change,
        "static_annual": static,
        "behavioral_annual": behavioral,
        "net_annual": annual_net,
        "ten_year_total": ten_year_total,
        "annual_effects": annual_effects,
        "breakdown": policy.get_component_breakdown(),
    }
