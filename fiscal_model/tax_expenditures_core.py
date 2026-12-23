"""
Core tax expenditure types, data tables, and helper functions.

Units
-----
Every reform parameter in this module is a number with a unit, and the two
defects `planning/MODELING_IMPROVEMENT.md` section 3 L6 names were both unit
errors rather than calibration errors:

* a $50,000 cap on excludable health **premiums** was compared against
  ``avg_benefit = 1_600``, an average **tax benefit**, concluding that 0.32%
  of the base was affected;
* eliminating the SALT deduction was priced off ``annual_cost = 25.0``, the
  expenditure **with the $10,000 cap in force**, while the uncapped level sat
  unread in the same record.

:class:`CapUnit` now makes a cap say what it measures, and each expenditure
carries a distribution of that quantity (``tax_expenditure_distributions``) so
the module can answer "how much sits above the cap" instead of approximating
it. A statutory limitation is a declared object with its statute and its
expiry, not a spare field, so the ``eliminate`` and ``expand`` rules read the
level in force rather than hard-coding one.

Scoring modes
-------------
Every policy in this module carries a ``mode``. ``reported`` scores the fitted
``annual_revenue_change_billions``; ``derived`` ignores it and scores from the
base table plus the distributions. See the SCORING MODES block below for which
path each caller takes.

Indexed limits, and why the share is a function of the year
-----------------------------------------------------------
A cap's bite is not a constant. The limit and the quantity it limits grow at
different rates, so the share of the base sitting above the limit moves every
year of a window. Until Wave 4 this module evaluated that share **once**, at
``start_year``, and the scoring engine then grew the answer at the
expenditure's own rate -- which says the share never moves, and it does.

CBO's Option 56 is the case that makes it visible, because CBO writes the
indexation down (pub. 60557, report p. 66): *"To set the tax exclusion limits
in 2028 and later years, those 2026 premium percentiles would be indexed for
inflation using the chained consumer price index for all urban consumers
(chained CPI-U)."* Premiums grow with health costs -- 4%/yr in the record below
and in ``ptc.py``'s ``healthcare_growth_rate`` -- and the limit grows with
prices at about 2%/yr, so a widening slice of every premium rises above it and
CBO's own revenue path grows 14%/yr against a flat-share model's 4%.

:meth:`TaxExpenditurePolicy.estimate_static_revenue_effect` therefore takes an
optional ``year``. It defaults to ``start_year``, where the index factor is
exactly 1.0, so every existing caller is unchanged; the scoring engine, which
already loops over years, passes the year it is in. An expenditure declares
that its limit is indexed with a ``cap_indexation`` block, in the same style
as SALT's ``limitation`` -- a declared object with its source, not a spare
field -- and the rule takes no per-case input: **the cap dollars are
denominated in the policy's own start year** and are grown from there.

The rule reaches the premium path only. A deduction distribution
(``DeductionDistribution``) carries SOI class aggregates with no year
dimension, so indexing a limit against it would shrink the share on one side
of a comparison whose other side cannot move.

Which baseline a SALT reform is priced against
----------------------------------------------
Every SALT score is a difference between two worlds, and until lane
``SALT_current_law_baseline`` this module named only one of them. That is not a
small omission: PWBM prices repealing the cap at **$1,169B** against a
permanent $10,000 cap and at **$197B** against a world where it lapses, in the
same paper, and this repository's two SALT benchmarks carry one of each.

``SaltCapBaseline`` makes the other world an input. ``CURRENT_LAW`` is IRC
164(b)(6)-(7) as amended by P.L. 119-21 sec. 70120 -- a cap of $40,000 in 2025
rising 1%/yr through 2029, phased down by 30% of modified AGI above $500,000
but never below $10,000, and $10,000 flat from 2030 -- and it is the default,
so a caller who does not know about baselines gets the law. ``PERMANENT_10K``
and ``LAPSED_CAP`` are the two published counterfactuals, each attached to the
benchmark whose document uses it.

Two constants become a path, and the *shape* is the point: a window average of
``annual_cost`` and ``annual_cost_no_cap`` can say how much of a window a
limitation covers but not that the limitation is $40,404 in 2026 and $10,000 in
2030. The level under a cap comes from the two SOI Table 2.1 columns that
publish the same deduction with and without the cap in force
(``load_capped_deduction_distribution``), which identify the within-class
dispersion a cap between the class minimum and maximum lives in -- and which
return the published capped figure when evaluated at the cap they were measured
under, so the extrapolation to $40,000 is anchored rather than invented.

Which way the behavioural offset points
---------------------------------------
The engine books ``deficit = -revenue + behavioural``, so an offset carrying
the same sign as the static revenue effect **erodes** it and one carrying the
opposite sign **magnifies** it. Until lane W7 this module magnified
unconditionally, which made it the single entry in the offset-sign contract
test's ``CONVENTION_EXCEPTIONS``.

The direction is now read per reform from :data:`OFFSET_DIRECTIONS`, and the
reason it has to be per reform is in the sources rather than in the code. CBO's
Option 49 puts four alternatives over the same deductions in the same table and
its 2022 extended discussion gives them three different directions -- removing
*all* itemised deductions leaves the response with nowhere to land ("not
sensitive"), removing SALT alone or capping the benefit rate both "increase tax
revenues", and a 4%-of-AGI limit "would not affect revenues". CBO's charitable
option reverses its own verdict between a rate ceiling (magnify) and a floor
(erode), because a floor can be bunched over.

Anything the table does not name **erodes** -- the contract every other policy
class follows. Absence of a statement is not evidence of magnification.

How large the behavioural offset is
-----------------------------------
Lane W7 settled the direction and said in terms that it would not touch a
magnitude: a direction can be read off a document, a magnitude cannot be read
off the same sentence. Lane H7 asked the same question of the five magnitudes
one at a time, and **two of the five have a document**. Those two are in
:data:`OFFSET_MAGNITUDES`, keyed on the reform exactly as the directions are:
mortgage repeal on Poterba & Sinai's own pair of published figures, and the
charitable benefit-rate ceiling on an identity whose only input is a published
price elasticity of giving. The other three -- employer health, retirement and
SALT -- are still unsourced, stay in :data:`BEHAVIORAL_ELASTICITIES`, and carry
the searches that failed in ``planning/lanes/HSD_h7_expenditure_magnitudes.md``
section 1.
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Literal

import numpy as np

from .policies import PolicyType, TaxPolicy
from .tax_expenditure_distributions import (
    CAP_INDEXATION_SERIES_NOTE,
    DeductionDistribution,
    load_capped_deduction_distribution,
    load_deduction_distribution,
    load_premium_distribution,
    price_index_factor,
)


class TaxExpenditureType(Enum):
    """Categories of tax expenditures."""

    EMPLOYER_HEALTH = "employer_health"
    RETIREMENT_CONTRIBUTIONS = "retirement_contrib"
    RETIREMENT_EARNINGS = "retirement_earnings"
    MORTGAGE_INTEREST = "mortgage_interest"
    SALT = "salt"
    CHARITABLE = "charitable"
    MEDICAL_EXPENSES = "medical"
    CAPITAL_GAINS = "capital_gains"
    DIVIDENDS = "dividends"
    CHILD_TAX_CREDIT = "ctc"
    EITC = "eitc"
    STEP_UP_BASIS = "step_up"
    LIKE_KIND_EXCHANGE = "like_kind"
    PASS_THROUGH_DEDUCTION = "pass_through"


class CapUnit(Enum):
    """
    What a cap parameter measures.

    ``BASE_DOLLARS``
        Dollars of the deducted or excluded quantity, per return or per
        policy: the premium a $50,000 exclusion cap caps, the deduction a
        $500,000 mortgage cap caps. Every published cap design uses this unit.
    ``BENEFIT_RATE``
        A ceiling on the rate at which the item may be valued -- the
        Obama/Biden 28% limitation, CBO Option 49's 15% alternative.
    ``BENEFIT_DOLLARS``
        Dollars of *tax benefit* per return. Kept because a design could be
        written this way, and because naming it is what makes the old
        premiums-against-benefits comparison impossible to reintroduce by
        accident: it now has to be asked for.
    """

    BASE_DOLLARS = "base_dollars"
    BENEFIT_RATE = "benefit_rate"
    BENEFIT_DOLLARS = "benefit_dollars"


# =============================================================================
# SCORING MODES
# =============================================================================
# Owner Decision 1 (planning/MODELING_IMPROVEMENT.md section 6.1, accepted
# 2026-09-01): a calibrated module keeps its fitted annuals as a `reported`
# mode alongside a `derived` mode that scores from structure instead. L5
# implemented the pattern in `amt.py`; this is the same shape.

#: Score from the fitted ``annual_revenue_change_billions`` constant.
EXPENDITURE_MODE_REPORTED = "reported"

#: Ignore the fitted constant and score from ``JCT_TAX_EXPENDITURES`` plus the
#: distributions in ``tax_expenditure_distributions``.
EXPENDITURE_MODE_DERIVED = "derived"

EXPENDITURE_MODES = (EXPENDITURE_MODE_REPORTED, EXPENDITURE_MODE_DERIVED)

#: What the shipped app scores. Decision 1 keeps a module on ``reported``
#: until its derived error beats its fitted error, and here it does not:
#:
#: ===========================  ===========  ==========  =========  ==========
#: Benchmark                    Target       Reported    Derived    Winner
#: ===========================  ===========  ==========  =========  ==========
#: ``cap_employer_health``      -$450B       +0.1%       +93.2%     reported
#: ``eliminate_mortgage``       -$300B       -10.1%      -5.1%      derived
#: ``repeal_salt_cap``          $1,100B      +5.1%       +4.0%      derived
#: ``eliminate_salt``           -$1,200B     -5.0%       -20.4%     reported
#: ``cap_charitable``           -$200B       -0.3%       +13.1%     reported
#: ``eliminate_step_up``        -$500B       -4.7%       -20.1%     reported
#: ===========================  ===========  ==========  =========  ==========
#:
#: Mean 4.2% reported against 26.0% derived, so every preset stays on
#: ``reported`` and no shipped number changes. Read those rows with the same
#: caution as AMT's: five of the six targets are reproduced by a constant
#: fitted to them, so their near-zero errors measure bookkeeping. On the one
#: benchmark whose published line item the repository actually carries --
#: ``eliminate_salt``, $1,621.0B in CBO pub. 60557 Option 49 against the
#: -$1,200B this scorecard uses -- derived is the closer of the two, 10.9%
#: below the document against reported's 22.3%.
EXPENDITURE_APP_MODE = EXPENDITURE_MODE_REPORTED

#: What the *held-out* validation path scores. ``validation/loo.py``'s
#: ``run_tax_expenditure_loo`` builds every case in this mode, so the
#: leave-one-out number measures the base table plus the reform rules rather
#: than a scalar re-derivation of the fitted constant.
EXPENDITURE_HELD_OUT_MODE = EXPENDITURE_MODE_DERIVED


class SaltCapBaseline(Enum):
    """Which SALT cap path a reform is priced **against**.

    Every SALT score is a difference between two worlds and the repository used
    to name only one of them. Its two SALT benchmarks disagree about the other,
    and both are right: PWBM's Table 3 prices repeal against a **permanent
    $10,000 cap** (TCJA extended) while CBO's Option 49 prices elimination
    against a world where the cap **lapsed after 2025**. The same repeal is
    worth $1,169B on the first and $197B on the second -- PWBM prints both --
    so a SALT reform with no baseline attached is ambiguous by a factor of six.

    ``CURRENT_LAW``
        IRC 164(b)(6)-(7) as amended by P.L. 119-21 sec. 70120: $40,000 in
        2025, $40,400 in 2026, 101 percent of the preceding year through 2029,
        phased down by 30 percent of modified AGI above the threshold amount
        but never below $10,000, and $10,000 flat from 2030. The app's default,
        and the only one of the three that is the law.
    ``PERMANENT_10K``
        $10,000 every year, never indexed, no phasedown -- TCJA made
        permanent. The baseline PWBM's Table 3 states in its own title.
    ``LAPSED_CAP``
        $10,000 through 2025 and **no limit at all** afterwards: CBO's
        February/June 2024 baseline, which Option 49 states as "Beginning in
        2026, deductions for state and local taxes will not be limited."
    ``RAISED_CAP_PERMANENT``
        Current law through 2029, then the 2029 limitation and threshold
        carried forward at the statute's own 101 percent a year, phasedown
        included, instead of reverting to $10,000. Not a baseline anyone
        scores against: it is the path the "keep the $40K cap" reform moves
        *to* (``TaxExpenditurePolicy.salt_reform_path``, lane BET3).
    """

    CURRENT_LAW = "current_law"
    PERMANENT_10K = "permanent_10k"
    LAPSED_CAP = "lapsed_cap"
    RAISED_CAP_PERMANENT = "raised_cap_permanent"


#: The floor the phasedown may not reduce the limitation below, and the amount
#: in force outside 2025-2029. IRC 164(b)(7)(A)(i), (C).
SALT_CAP_FLOOR = 10_000.0

#: Married filing separately takes half of every figure in this block:
#: "half the applicable limitation amount in the case of a married individual
#: filing a separate return" (IRC 164(b)(6)).
SALT_MFS_FRACTION = 0.5

#: "reduced by 30 percent of the excess (if any) of the taxpayer's modified
#: adjusted gross income over the threshold amount" -- IRC 164(b)(7)(B).
SALT_PHASEDOWN_RATE = 0.30

#: "101 percent of the dollar amount in effect under this subparagraph for
#: taxable years beginning in the preceding calendar year" -- IRC
#: 164(b)(7)(A)(i)(III), applying to both the limitation and the threshold for
#: taxable years beginning after 2026 and before 2030.
SALT_CAP_INDEXATION = 0.01

#: First taxable year the raised cap applies to, and the first year it does
#: not: "in the case of a taxable year beginning in 2025" through 2029,
#: reverting to $10,000 "in the case of any taxable year beginning after
#: December 31, 2029".
SALT_RAISED_CAP_FIRST_YEAR = 2025
SALT_RAISED_CAP_LAST_YEAR = 2029

#: The statute's own two stated years, from which 2027-2029 are computed by the
#: 101 percent rule rather than transcribed: the 2027 adjustment is not yet
#: published and the rule is arithmetic, not an indexed measurement.
SALT_STATED_LIMITATION: dict[int, float] = {2025: 40_000.0, 2026: 40_400.0}
SALT_STATED_THRESHOLD: dict[int, float] = {2025: 500_000.0, 2026: 505_000.0}

#: Where the statute was read, and when.
SALT_CAP_SOURCE = (
    "IRC 164(b)(6)-(7) as amended by P.L. 119-21 sec. 70120 (One Big "
    "Beautiful Bill Act, enacted 2026-07-04), read 2026-09-11 at "
    "https://www.law.cornell.edu/uscode/text/26/164. Paragraph (6) caps the "
    "aggregate of subsection (a)(1)-(3) and (b)(5) taxes at the applicable "
    "limitation amount, 'half the applicable limitation amount in the case of "
    "a married individual filing a separate return'. Paragraph (7)(A) sets "
    "that amount at $40,000 for a taxable year beginning in 2025, $40,400 for "
    "2026, '101 percent of the dollar amount in effect under this "
    "subparagraph for taxable years beginning in the preceding calendar year' "
    "thereafter, and $10,000 for any taxable year beginning after 31 December "
    "2029. Paragraph (7)(B) reduces it by '30 percent of the excess (if any)' "
    "of modified adjusted gross income over the threshold amount -- $500,000 "
    "for 2025, $505,000 for 2026, 101 percent of the preceding year "
    "thereafter -- and (7)(C) holds it at not below $10,000. Modified AGI is "
    "AGI increased by amounts excluded under sections 911, 931 and 933."
)


@dataclass(frozen=True)
class SaltCapYear:
    """One taxable year of the statutory SALT limitation, by filing status.

    Both columns are carried because the statute states both, even though the
    base this module prices against -- IRS SOI Table 2.1's "All returns" panel
    -- has no filing-status dimension and so can only be scored on the non-MFS
    column. Transcribing a statute half-way and then discovering later which
    half was needed is how the module's original unit errors got in.
    """

    year: int
    limitation_amount: float
    threshold_amount: float | None
    """``None`` in a year the phasedown does not apply to (2030 onward)."""

    @property
    def limitation_amount_mfs(self) -> float:
        return self.limitation_amount * SALT_MFS_FRACTION

    @property
    def threshold_amount_mfs(self) -> float | None:
        if self.threshold_amount is None:
            return None
        return self.threshold_amount * SALT_MFS_FRACTION

    @property
    def floor(self) -> float:
        return SALT_CAP_FLOOR

    @property
    def phasedown_complete_at(self) -> float | None:
        """MAGI at which the phasedown has taken the cap all the way down."""
        if self.threshold_amount is None:
            return None
        return self.threshold_amount + (
            self.limitation_amount - SALT_CAP_FLOOR
        ) / SALT_PHASEDOWN_RATE

    def cap_at(self, magi: float, married_filing_separately: bool = False) -> float:
        """The applicable limitation amount for a filer with this MAGI."""
        fraction = SALT_MFS_FRACTION if married_filing_separately else 1.0
        limitation = self.limitation_amount * fraction
        floor = SALT_CAP_FLOOR * fraction
        if self.threshold_amount is None:
            return limitation
        excess = max(0.0, magi - self.threshold_amount * fraction)
        return max(floor, limitation - SALT_PHASEDOWN_RATE * excess)

    def caps_at(self, magi: np.ndarray) -> np.ndarray:
        """:meth:`cap_at` for many filers at once, married-separate returns aside."""
        if self.threshold_amount is None:
            return np.full(len(magi), self.limitation_amount)
        excess = np.maximum(0.0, magi - self.threshold_amount)
        return np.asarray(
            np.maximum(SALT_CAP_FLOOR, self.limitation_amount - SALT_PHASEDOWN_RATE * excess)
        )


def salt_cap_schedule(year: int) -> SaltCapYear:
    """The statutory SALT limitation in ``year`` under **current law**.

    Outside 2025-2029 this is the flat $10,000 of IRC 164(b)(7)(A)(i) with no
    phasedown -- which is both the pre-2025 law and the post-2029 reversion,
    because sec. 70120 wrote the reversion as a return to the same figure.
    """
    if year < SALT_RAISED_CAP_FIRST_YEAR or year > SALT_RAISED_CAP_LAST_YEAR:
        return SaltCapYear(year=year, limitation_amount=SALT_CAP_FLOOR, threshold_amount=None)
    if year in SALT_STATED_LIMITATION:
        return SaltCapYear(
            year=year,
            limitation_amount=SALT_STATED_LIMITATION[year],
            threshold_amount=SALT_STATED_THRESHOLD[year],
        )
    steps = year - max(SALT_STATED_LIMITATION)
    growth = (1.0 + SALT_CAP_INDEXATION) ** steps
    return SaltCapYear(
        year=year,
        limitation_amount=SALT_STATED_LIMITATION[max(SALT_STATED_LIMITATION)] * growth,
        threshold_amount=SALT_STATED_THRESHOLD[max(SALT_STATED_THRESHOLD)] * growth,
    )


def raised_cap_schedule(year: int) -> SaltCapYear:
    """The sec. 70120 schedule with no reversion: 2029's figures, 101%/yr after.

    Identical to :func:`salt_cap_schedule` through 2029. From 2030 the 2029
    limitation and threshold keep rising by the same 101 percent rule the
    statute applies to 2027-2029, so the reform changes one thing -- the
    reversion -- and borrows every other parameter from the law.
    """
    if year <= SALT_RAISED_CAP_LAST_YEAR:
        return salt_cap_schedule(year)
    last = salt_cap_schedule(SALT_RAISED_CAP_LAST_YEAR)
    growth = (1.0 + SALT_CAP_INDEXATION) ** (year - SALT_RAISED_CAP_LAST_YEAR)
    assert last.threshold_amount is not None
    return SaltCapYear(
        year=year,
        limitation_amount=last.limitation_amount * growth,
        threshold_amount=last.threshold_amount * growth,
    )


def salt_cap_at(
    baseline: SaltCapBaseline,
    year: int,
    magi: float,
    married_filing_separately: bool = False,
) -> float:
    """The SALT limitation a filer faces in ``year`` under ``baseline``.

    ``math.inf`` means no limitation, which is a real state of the world rather
    than a missing value: it is what CBO's Option 49 baseline says about every
    year after 2025.
    """
    fraction = SALT_MFS_FRACTION if married_filing_separately else 1.0
    if baseline is SaltCapBaseline.PERMANENT_10K:
        return SALT_CAP_FLOOR * fraction
    if baseline is SaltCapBaseline.LAPSED_CAP:
        if year <= 2025:
            return SALT_CAP_FLOOR * fraction
        return math.inf
    if baseline is SaltCapBaseline.RAISED_CAP_PERMANENT:
        return raised_cap_schedule(year).cap_at(magi, married_filing_separately)
    return salt_cap_schedule(year).cap_at(magi, married_filing_separately)


def salt_expenditure_billions(
    baseline: SaltCapBaseline, year: int, growth_factor: float = 1.0
) -> float:
    """The SALT deduction's value in ``year`` under ``baseline``, in $B.

    ``growth_factor`` ages the SOI base -- both the taxes claimed and the
    incomes the phasedown is read against -- while the statutory cap stays on
    its own schedule. The two grow at different rates by construction (1%/yr
    for the limitation against the expenditure record's 3%/yr for the base),
    so the cap's bite widens across a window without any new constant.
    """
    distribution = load_capped_deduction_distribution()
    return distribution.deductible_benefit_billions(
        lambda magi: salt_cap_at(baseline, year, magi),
        growth_factor=growth_factor,
    )


def salt_uncapped_expenditure_billions(growth_factor: float = 1.0) -> float:
    """The SALT deduction's value with no limitation at all, in $B."""
    return load_capped_deduction_distribution().uncapped_benefit_billions(growth_factor)


def uncapped_salt_expenditure_billions() -> float:
    """The SALT deduction's annual cost with **no** $10,000 cap, in $B.

    Derived, not carried. The constant this replaced -- ``annual_cost_no_cap =
    120.0`` -- was exactly the ``eliminate_salt`` benchmark's $1,200B target
    divided by ten, which is why ``loo.py``'s leakage guard reclassified the
    case as not cross-validatable the moment lane L6's ``eliminate`` rule
    started reading it: "the base constant is the answer key restated". The
    guard cannot tell "the target restated" from "a round number that happens
    to equal the target over ten", and both readings were live, because the
    module's *fitted* annual for that same benchmark is 104.7 rather than
    120.0. What was not in doubt is that 120.0 was unsourced and load-bearing.

    The replacement is the same computation the module already trusts for the
    *capped* level: IRS SOI Table 2.1's total (unlimited) state-and-local-tax
    deduction, priced AGI class by AGI class at the statutory married-joint
    ordinary rate under IRC section 1 as adjusted for 2025 (Rev. Proc.
    2024-40). Run on SOI's **limited** SALT column the identical computation
    returns $25.0B against the record's own ``annual_cost = 25.0`` -- two
    numbers with no common ancestor agreeing to a tenth of a percent, which is
    the check that the method is not made up. Run on the unlimited column it
    returns about **$89.6B**, 25% below the constant it replaces.

    Both figures are pinned in ``tests/test_tax_expenditure_units.py`` so a
    data refresh cannot move them silently. Consequences, all of them
    deliberate and none of them a retune: ``eliminate_salt`` becomes
    cross-validatable again (the derived annual is no longer the target over
    ten) and lands near +10% instead of leaving the LOO denominator, while
    ``repeal_salt_cap`` -- which is ``-(no_cap - capped)`` and was therefore
    built from the same unsourced constant -- moves from about +4% to about
    -29%. That +4% was never evidence of anything; it was the same leak under
    a different benchmark. No fitted annual changes, so no shipped preset and
    no fitted-tier row moves.

    See ``planning/lanes/L6_tax_expenditures.md`` finding 1 for the derivation
    and ``planning/lanes/PROVENANCE_wave3.md`` for the decision.
    """
    return load_deduction_distribution("salt").implied_benefit_billions


# ``annual_cost`` is the expenditure in **tax dollars** -- the revenue the
# provision costs, not the amount excluded or deducted. ``avg_benefit`` is the
# same quantity per participant. Neither is a cap-able quantity, which is what
# the employer-health bug turned on; ``base_distribution`` names the
# distribution of the quantity a dollar cap actually caps.
#
# ``limitation``, where present, is a statutory limit that already applies to
# the expenditure, with the statute that created it and the year through which
# it binds. ``annual_cost`` is then the expenditure *with* the limit in force
# and ``unlimited_cost_key`` points at the level without it.
#
# Annotated because the records are now heterogeneous — floats alongside the
# ``base_distribution`` and ``limitation`` objects — so an inferred value type
# of ``object`` would make every ``record["annual_cost"]`` a type error.
JCT_TAX_EXPENDITURES: dict[str, dict[str, Any]] = {
    "employer_health": {
        "annual_cost": 250.0,
        "affected_millions": 155.0,
        "avg_benefit": 1_600,
        # Doubles as the employer-premium growth series: the income-tax
        # expenditure is premiums times a marginal rate times enrolment, so
        # the two grow together. `ptc.py` carries the same 4% independently as
        # `healthcare_growth_rate`.
        "growth_rate": 0.04,
        "base_distribution": {"kind": "premium"},
        "cap_indexation": {
            "series": CAP_INDEXATION_SERIES_NOTE,
            "design": (
                "CBO, Options for Reducing the Deficit: 2025 to 2034 "
                "(pub. 60557, Dec 2024), Option 56, report p. 66 (PDF p. 72): "
                "'To set the tax exclusion limits in 2028 and later years, "
                "those 2026 premium percentiles would be indexed for inflation "
                "using the chained consumer price index for all urban "
                "consumers (chained CPI-U), one measure of overall price "
                "inflation.'"
            ),
        },
    },
    "retirement_401k": {
        "annual_cost": 251.0,
        "affected_millions": 70.0,
        "avg_benefit": 3_600,
        "growth_rate": 0.03,
    },
    "retirement_db": {
        "annual_cost": 122.0,
        "affected_millions": 35.0,
        "avg_benefit": 3_500,
        "growth_rate": 0.02,
    },
    "retirement_ira": {
        "annual_cost": 27.0,
        "affected_millions": 50.0,
        "avg_benefit": 540,
        "growth_rate": 0.03,
    },
    "mortgage_interest": {
        "annual_cost": 25.0,
        # SOURCED in the Wave 4 provenance lane, and the source says the name
        # is wrong. The Phase E guess was right about the shape of the number:
        # this is a *pre-TCJA-law* level, not a debt-limit counterfactual.
        # Treasury OTA, `Tax Expenditures` (FY2019 edition, 16 October 2017,
        # law as of 1 July 2017 -- so before the $750,000 acquisition-debt
        # limit existed), Table 1 row 59, "Deductibility of mortgage interest
        # on owner-occupied homes", projects $1,003,230M over FY2018-2027 =
        # **$100.32B/yr**, which is where the carried 100.0 came from (0.3%
        # away). JCT's JCX-59-23 corroborates the order of magnitude from the
        # other direction: $100.6B in FY2027, the first full year after the
        # TCJA provisions were then scheduled to expire.
        #
        # It stays **deliberately unwired**, because what it is the "no limit"
        # level *of* is the pre-TCJA regime as a whole -- the smaller standard
        # deduction and the uncapped SALT deduction, which together set how
        # many filers itemise -- and not IRC 163(h)(3)(F). The acquisition-debt
        # limit on its own is worth about $4B/yr: JCT's JCX-35-25 scores
        # "Extension of limitation on deduction for qualified residence
        # interest" at +$39,532M over FY2025-2034. So attaching a `limitation`
        # block keyed to the $750,000 cap and pointing `unlimited_cost_key`
        # here would still be wrong by an order of magnitude, and would move
        # `eliminate_mortgage` from -5.1% to about +244%.
        # https://home.treasury.gov/system/files/131/Tax-Expenditures-FY2019.pdf
        "annual_cost_no_limit": 100.3,
        "affected_millions": 20.0,
        "avg_benefit": 1_250,
        "growth_rate": 0.03,
        "base_distribution": {"kind": "deduction", "column": "mortgage_interest"},
    },
    "salt": {
        "annual_cost": 25.0,
        # Derived from SOI Table 2.1 times the statutory schedule, not carried.
        # See uncapped_salt_expenditure_billions() for what it replaced and why.
        "annual_cost_no_cap": uncapped_salt_expenditure_billions(),
        "affected_millions": 15.0,
        "avg_benefit": 1_700,
        "growth_rate": 0.03,
        "base_distribution": {"kind": "deduction", "column": "salt_limited"},
        "unlimited_base_distribution": {"kind": "deduction", "column": "salt"},
        # This block records the **pre-P.L. 119-21** statutory state, which is
        # not an anachronism: it is exactly the baseline CBO's Option 49 is
        # measured on, and `SaltCapBaseline.LAPSED_CAP` is the name this
        # module now gives it. Current law is a *path* rather than an amount
        # and a lapse date -- $40,000 in 2025 rising 1%/yr to 2029, phased
        # down above $500,000 of MAGI, $10,000 from 2030 -- so it lives in
        # `salt_cap_schedule` where a year can be asked about, and the SALT
        # `eliminate` and `expand` rules read that instead of this.
        "limitation": {
            "name": "$10,000 cap on the state-and-local-tax deduction",
            "statute": "IRC 164(b)(6), added by P.L. 115-97 sec. 11042",
            "unit": CapUnit.BASE_DOLLARS,
            "amount": 10_000.0,
            "expires_after": 2025,
            "unlimited_cost_key": "annual_cost_no_cap",
            "superseded_by": (
                "P.L. 119-21 sec. 70120; see SALT_CAP_SOURCE and "
                "salt_cap_schedule() for the path that replaced the lapse"
            ),
            "source": (
                "CBO, Options for Reducing the Deficit: 2025 to 2034 "
                "(pub. 60557, Dec 2024), Option 49, report p. 59: 'Beginning "
                "in 2026, deductions for state and local taxes will not be "
                "limited.'"
            ),
        },
    },
    "charitable": {
        "annual_cost": 70.0,
        "affected_millions": 25.0,
        "avg_benefit": 2_800,
        "growth_rate": 0.03,
        "base_distribution": {"kind": "deduction", "column": "charitable"},
    },
    "capital_gains_dividends": {
        "annual_cost": 225.0,
        "affected_millions": 25.0,
        "avg_benefit": 9_000,
        "growth_rate": 0.04,
    },
    "step_up_basis": {
        "annual_cost": 50.0,
        "affected_millions": 2.5,
        "avg_benefit": 20_000,
        "growth_rate": 0.04,
    },
    "like_kind_exchange": {
        "annual_cost": 7.0,
        "affected_millions": 0.5,
        "avg_benefit": 14_000,
        "growth_rate": 0.03,
    },
}


REFORM_ESTIMATES = {
    "cap_employer_exclusion_50k": {
        "revenue_10yr": 450.0,
        "source": "CBO",
        "notes": "Cap on excludable employer health contributions",
    },
    "eliminate_employer_exclusion": {
        "revenue_10yr": 2500.0,
        "source": "CBO estimate",
        "notes": "Would be largest base broadener but disruptive",
    },
    "cap_retirement_contrib_20k": {
        "revenue_10yr": 150.0,
        "source": "CBO",
        "notes": "Equalizes treatment across plan types",
    },
    "require_roth_high_income": {
        "revenue_10yr": 100.0,
        "source": "Biden proposal",
        "notes": "Shifts timing of revenue",
    },
    "eliminate_mortgage_deduction": {
        "revenue_10yr": 300.0,
        "source": "CBO",
        "notes": "Controversial - affects homeownership",
    },
    "cap_mortgage_500k": {
        "revenue_10yr": 30.0,
        "source": "CBO estimate",
        "notes": "Moderate reform",
    },
    "repeal_salt_cap": {
        "revenue_10yr": -1100.0,
        "source": "JCT",
        "notes": "Popular bipartisan proposal - costs money",
    },
    "eliminate_salt": {
        "revenue_10yr": 1200.0,
        "source": "JCT estimate",
        "notes": "Very controversial - affects high-tax states",
    },
    "cap_charitable_deduction": {
        "revenue_10yr": 200.0,
        "source": "Obama proposal",
        "notes": "Pease-style limit on high-income itemizers",
    },
    "eliminate_charitable_deduction": {
        "revenue_10yr": 700.0,
        "source": "Estimate",
        "notes": "Would significantly affect nonprofit sector",
    },
    "eliminate_step_up": {
        "revenue_10yr": 500.0,
        "source": "Biden proposal",
        "notes": "Tax gains at death (with $1M+ exemption)",
    },
    "eliminate_like_kind": {
        "revenue_10yr": 80.0,
        "source": "Biden proposal",
        "notes": "End 1031 exchange deferral",
    },
}


TAX_EXPENDITURE_DATA_KEYS = {
    TaxExpenditureType.EMPLOYER_HEALTH: "employer_health",
    TaxExpenditureType.RETIREMENT_CONTRIBUTIONS: "retirement_401k",
    TaxExpenditureType.MORTGAGE_INTEREST: "mortgage_interest",
    TaxExpenditureType.SALT: "salt",
    TaxExpenditureType.CHARITABLE: "charitable",
    TaxExpenditureType.CAPITAL_GAINS: "capital_gains_dividends",
    TaxExpenditureType.STEP_UP_BASIS: "step_up_basis",
    TaxExpenditureType.LIKE_KIND_EXCHANGE: "like_kind_exchange",
}


#: How large the behavioural response is, as a share of the reform's static
#: revenue effect -- the **unsourced fallback**, consulted only where
#: :data:`OFFSET_MAGNITUDES` has no rule for the reform being scored.
#:
#: Lane W7 left all five of these alone while settling the direction question,
#: and lane H7 asked each of them for a document. **Two found one and left this
#: table's reach**: ``MORTGAGE_INTEREST`` under ``eliminate`` and ``CHARITABLE``
#: under a benefit-rate ``cap`` now resolve through :data:`OFFSET_MAGNITUDES`,
#: so the 0.10 and 0.40 below are no longer read by any reform this module
#: ships. They stay because deleting them would send a *different* charitable
#: or mortgage reform -- a floor, a dollar cap -- through to the factories'
#: ``behavioral_elasticity=0.0`` and score it with no behavioural response at
#: all, and absence of a sourced magnitude is not evidence that the magnitude
#: is zero. That is the same standard W7 applied to directions.
#:
#: **Three are still unsourced and are still live**, each with the search that
#: failed recorded in ``planning/lanes/HSD_h7_expenditure_magnitudes.md``
#: section 1:
#:
#: * ``EMPLOYER_HEALTH`` 0.20 -- CBO 60557 Option 56 names two channels, ranks
#:   plan switching above coverage dropping, and quantifies neither. The offer
#:   elasticities CBO and JCT publish (-0.07 to -1.14 by firm size) price the
#:   channel CBO calls the lesser one, so they would attach a citation to the
#:   wrong half of the mechanism.
#: * ``RETIREMENT_CONTRIBUTIONS`` 0.30 -- CBO ``budget-options/2018/54799``
#:   quantifies exactly one leg ("The constraints on Roth conversions would
#:   reduce revenues by $6 billion over that period") and says the net reverses
#:   *outside* the window. Nothing scored reads this entry.
#: * ``SALT`` 0.05 -- CBO 58635 names the channel and prices nothing; Yale
#:   Budget Lab prices a different dose of a different expenditure.
#:
#: Note that this table **wins over** ``TaxExpenditurePolicy.behavioral_elasticity``
#: for any type listed in it, so the ``behavioral_elasticity=0.0`` every
#: calibrated factory passes is dead code on six of the eight factories -- all
#: but ``create_eliminate_step_up_basis`` and
#: ``create_eliminate_like_kind_exchange``, whose types are absent here. That is
#: why this module's offset is live on its benchmarks where AMT's, estate's and
#: PTC's were not (``planning/lanes/SWEEP_offset_sign.md`` section 5.2).
BEHAVIORAL_ELASTICITIES = {
    TaxExpenditureType.CHARITABLE: 0.4,
    TaxExpenditureType.MORTGAGE_INTEREST: 0.1,
    TaxExpenditureType.RETIREMENT_CONTRIBUTIONS: 0.3,
    TaxExpenditureType.EMPLOYER_HEALTH: 0.2,
    TaxExpenditureType.SALT: 0.05,
}


class OffsetDirection(Enum):
    """Which way a reform's behavioural response moves the revenue change.

    ``fiscal_model/scoring_engine.py`` books
    ``deficit_after = static_deficit + behavioral`` and hands
    ``estimate_behavioral_offset`` the year's static **revenue** effect, so an
    offset carrying the *same* sign as static erodes the score and one carrying
    the *opposite* sign magnifies it.

    ``ERODE``
        The engine's documented contract and what the other twelve policy
        classes do: the response leaks part of the mechanical revenue change
        away. **This is the default**, and a reform stays here unless a source
        says otherwise.
    ``MAGNIFY``
        A second channel rather than a haircut on the first: the source says
        the behavioural response *increases* revenue, so the offset adds to the
        static effect. Only ever set with the sentence that says so.
    """

    ERODE = "erode"
    MAGNIFY = "magnify"


#: What a reform's direction defaults to when no source says otherwise.
DEFAULT_OFFSET_DIRECTION = OffsetDirection.ERODE


@dataclass(frozen=True)
class OffsetDirectionRule:
    """One reform's behavioural direction, with the sentence that establishes it.

    ``cap_unit`` is the reason this is a record rather than a bare enum. CBO
    gives the *same* deduction opposite verdicts under different cap designs --
    a ceiling on the deduction's **value** raises revenue behaviourally
    ("an effect that would increase tax revenues", Option 49's third
    alternative) while a **floor** loses it ("smaller than it would be
    otherwise", the charitable option), because a floor can be bunched over
    and a rate ceiling cannot. A rule that did not say which design it read
    would assert more than the document does, so a rule with a ``cap_unit``
    applies only to that design and anything else falls back to the default.
    """

    direction: OffsetDirection
    source: str
    cap_unit: CapUnit | None = None


#: The direction of the behavioural response, **per reform**, each entry
#: carrying the source sentence that establishes it.
#:
#: Keyed on ``(expenditure type, action)`` rather than on the module or on the
#: expenditure, and that grain is a finding rather than a convenience. CBO's
#: Option 49 puts four alternatives over the same deductions in the same table
#: and its 2022 extended discussion (``cbo.gov/budget-options/58635``) gives
#: them three different directions: eliminating *all* itemised deductions is
#: "not sensitive" to the response, eliminating the SALT deduction alone and
#: capping the benefit rate both "increase tax revenues", and a 4%-of-AGI limit
#: "would not affect revenues". A module-wide constant cannot express that.
#:
#: A reform with no entry here -- or with an entry whose ``cap_unit`` does not
#: match the policy's -- resolves to :data:`DEFAULT_OFFSET_DIRECTION`. Absence
#: of a statement is not evidence of magnification.
#:
#: See ``planning/lanes/W7_expenditure_offset_convention.md`` section 4 for the
#: full inventory, including the five reforms that resolve to ``ERODE`` and the
#: documents behind them (Poterba & Sinai on the mortgage deduction, CBO
#: ``budget-options/54792`` on gains at death, CBO ``budget-options/2018/54799``
#: on retirement contribution limits).
OFFSET_DIRECTIONS: dict[tuple[TaxExpenditureType, str], OffsetDirectionRule] = {
    (TaxExpenditureType.EMPLOYER_HEALTH, "cap"): OffsetDirectionRule(
        direction=OffsetDirection.MAGNIFY,
        source=(
            "CBO, Options for Reducing the Deficit: 2025 to 2034 (pub. 60557), "
            "Option 56, report pp. 66-67: 'All three alternatives would reduce "
            "federal deficits by increasing tax revenues, because some workers "
            "would enroll in lower-premium plans (which would increase their "
            "taxable income) and others would remain enrolled in higher-premium "
            "plans and pay taxes on the portion that remained above the "
            "threshold. To a lesser extent, revenues would also increase "
            "because fewer workers would enroll in employment-based coverage.' "
            "Two behavioral channels, both raising revenue."
        ),
    ),
    (TaxExpenditureType.CHARITABLE, "cap"): OffsetDirectionRule(
        direction=OffsetDirection.MAGNIFY,
        source=(
            "CBO, extended discussion of Option 49 (cbo.gov/budget-options/58635), "
            "third alternative -- the identical benefit-rate ceiling design, "
            "priced at 28 percent in the 2016 volume (budget-options/2016/52254) "
            "and 15 percent in pub. 60557: 'This reduction would cause some of "
            "those taxpayers to spend less than they currently do on deductible "
            "items, an effect that would increase tax revenues.' A dollar of "
            "forgone giving is taxed at the filer's own rate instead of being "
            "subsidized at the capped one. Deliberately scoped to BENEFIT_RATE: "
            "CBO's charitable option (budget-options/54790) reaches the opposite "
            "verdict for a *floor* design -- 'Those responses make the estimated "
            "increase in revenues under either alternative smaller than it would "
            "be otherwise' -- because a floor can be bunched over."
        ),
        cap_unit=CapUnit.BENEFIT_RATE,
    ),
    (TaxExpenditureType.SALT, "eliminate"): OffsetDirectionRule(
        direction=OffsetDirection.MAGNIFY,
        source=(
            "CBO, extended discussion of Option 49 (cbo.gov/budget-options/58635), "
            "second alternative -- this same reform: 'Other affected taxpayers "
            "might continue to itemize but would also choose to reduce their "
            "spending on other deductible items; that response would affect tax "
            "revenues... That reduction would further decrease their itemized "
            "deductions and increase their tax liability.' Filers who instead "
            "drop to the standard deduction are already netted out of the base, "
            "because JCT counts an itemized deduction as a tax expenditure "
            "'only to the extent that taxpayer's total amount of itemized "
            "deductions exceeds the standard deduction' (JCX-48-24, p. 4)."
        ),
    ),
    (TaxExpenditureType.SALT, "expand"): OffsetDirectionRule(
        direction=OffsetDirection.MAGNIFY,
        source=(
            "The mirror of the elimination entry above, corroborated and priced. "
            "CBO 58635, Economic Effects: 'the deduction for state and local "
            "taxes encourages state and local governments to raise taxes and "
            "provide more services than they otherwise would if such taxes were "
            "not deductible.' Yale Budget Lab, Mortgage Interest Deduction: "
            "Options for Reform (2025): 'Raising the SALT deduction limit means "
            "more taxpayers will itemize their deductions... Some of these new "
            "itemizers will now be able to deduct mortgage interest', taking the "
            "mortgage-interest expenditure from $323B at a $10,000 limit to "
            "$497B at $20,000. Restoring the deduction enlarges the revenue loss "
            "beyond the SALT figure alone."
        ),
    ),
}


#: How a sourced magnitude is arrived at.
#:
#: ``PUBLISHED_SHARE``
#:     The source prints two revenue figures for the *same* reform, one with
#:     the behavioural response and one without, so their ratio **is** the
#:     quantity this module multiplies by and nothing has to be converted.
#: ``PRICE_ELASTICITY_ON_BENEFIT_RATE_CEILING``
#:     The source prints a *price elasticity of the deducted item*, which is a
#:     different quantity, and the identity in
#:     :meth:`~fiscal_model.tax_expenditure_distributions.DeductionDistribution.benefit_rate_ceiling_offset_share`
#:     converts it on the reform's own base distribution.
class OffsetMagnitudeKind(Enum):
    PUBLISHED_SHARE = "published_share"
    PRICE_ELASTICITY_ON_BENEFIT_RATE_CEILING = "price_elasticity_on_benefit_rate_ceiling"


@dataclass(frozen=True)
class OffsetMagnitudeRule:
    """One reform's behavioural magnitude, with the document that sizes it.

    The shape mirrors :class:`OffsetDirectionRule` deliberately, ``cap_unit``
    included and for the same reason: a magnitude derived for a rate ceiling
    says nothing about a floor or a dollar cap, and a rule that did not name
    the design it was read for would assert more than its document does.

    Exactly one of ``share`` and ``price_elasticity`` is set, according to
    ``kind``.
    """

    kind: OffsetMagnitudeKind
    source: str
    share: float | None = None
    price_elasticity: float | None = None
    cap_unit: CapUnit | None = None

    def __post_init__(self) -> None:
        if self.kind is OffsetMagnitudeKind.PUBLISHED_SHARE:
            if self.share is None or self.price_elasticity is not None:
                raise ValueError(
                    "a PUBLISHED_SHARE rule carries a share and no price elasticity"
                )
        elif self.price_elasticity is None or self.share is not None:
            raise ValueError(
                "a derived rule carries a price elasticity and no share"
            )


#: The **size** of the behavioural response, per reform, each entry carrying
#: the document that sizes it -- the magnitude half of what
#: :data:`OFFSET_DIRECTIONS` does for the sign.
#:
#: Keyed and scoped identically, and consulted first: a reform with no entry
#: here, or with an entry whose ``cap_unit`` does not match the policy's, falls
#: back to :data:`BEHAVIORAL_ELASTICITIES` and then to the policy's own
#: ``behavioral_elasticity``. Two of the module's five magnitudes are in here;
#: the other three are unsourced and say so.
#:
#: See ``planning/lanes/HSD_h7_expenditure_magnitudes.md`` section 1 for the
#: full inventory, including the three searches that failed.
OFFSET_MAGNITUDES: dict[tuple[TaxExpenditureType, str], OffsetMagnitudeRule] = {
    (TaxExpenditureType.MORTGAGE_INTEREST, "eliminate"): OffsetMagnitudeRule(
        kind=OffsetMagnitudeKind.PUBLISHED_SHARE,
        share=1.0 - 61.9 / 72.4,
        source=(
            "Poterba and Sinai, Income Tax Provisions Affecting Owner-Occupied "
            "Housing: Revenue Costs and Incentive Effects, NBER Working Paper "
            "14253 (August 2008), section 6.1 and Table 8 -- the same document "
            "OFFSET_DIRECTIONS' companion reading takes this reform's ERODE "
            "direction from. 'We estimate that in the absence of any "
            "behavioral response, eliminating the mortgage interest deduction "
            "would raise $72.4 billion'; allowing households to liquidate "
            "taxable financial assets to retire mortgage debt the same repeal "
            "raises $61.9 billion, 'about 85 percent of the tax increase when "
            "we do not consider portfolio substitution'. Both figures are "
            "revenue effects of the same repeal, so 1 - 61.9/72.4 is this "
            "module's parameter with no conversion. The ratio of the two "
            "published figures is used rather than the paper's rounded 'about "
            "85 percent', because the rounding is its presentation and the "
            "figures are its estimate. Scoped to repeal: nothing in the paper "
            "sizes the portfolio response to a cap."
        ),
    ),
    (TaxExpenditureType.CHARITABLE, "cap"): OffsetMagnitudeRule(
        kind=OffsetMagnitudeKind.PRICE_ELASTICITY_ON_BENEFIT_RATE_CEILING,
        price_elasticity=0.5,
        cap_unit=CapUnit.BENEFIT_RATE,
        source=(
            "Congressional Research Service, R40518, Charitable Contributions: "
            "The Itemized Deduction Cap and Other FY2011 Budget Options -- a "
            "whole report on this reform, a 28 percent ceiling on the value of "
            "itemized deductions. Appendix A reviews the panel literature study "
            "by study and concludes, report p. 27: 'Ultimately a center "
            "elasticity of 0.5 is used.' Table 3 (report p. 9) carries the band "
            "it was chosen from -- low 0.1, central 0.5, high 0.79. This is a "
            "PRICE elasticity of giving, not a share of a revenue effect; "
            "DeductionDistribution.benefit_rate_ceiling_offset_share converts "
            "it on the reform's own SOI base. At a 28 percent ceiling that "
            "gives 0.2208, against the 0.40 this module carried unsourced -- "
            "which inverts to a price elasticity of about 0.91, above the whole "
            "of CRS's band."
        ),
    ),
}


class ExpenditureDistributionMissing(LookupError):
    """
    A cap was asked for on an expenditure with no distribution of its base.

    Raised rather than silently approximated: the approximation this replaced
    is exactly the ``cap_employer_health`` bug, and a rule that cannot see the
    distribution of the quantity it caps has no business returning a number.
    ``validation/loo.py`` catches this and reports the case as not derivable
    with a reason.
    """


@dataclass
class TaxExpenditurePolicy(TaxPolicy):
    """
    Tax expenditure policy modeling changes to deductions, exclusions, and credits.

    Scoring modes
    -------------
    ``mode="reported"`` returns ``annual_revenue_change_billions`` when it is
    set -- the fitted constant, and what every shipped preset scores.
    ``mode="derived"`` ignores it and runs the reform rule against
    ``JCT_TAX_EXPENDITURES`` and the distributions. See the SCORING MODES block
    at the top of this module.

    Cap units
    ---------
    ``cap_amount`` is read in ``cap_unit``, which defaults to
    :attr:`CapUnit.BASE_DOLLARS`: dollars of the deducted or excluded quantity,
    per return or per policy. ``cap_rate`` is always a
    :attr:`CapUnit.BENEFIT_RATE` ceiling.
    """

    expenditure_type: TaxExpenditureType = field(default=TaxExpenditureType.CHARITABLE)
    action: Literal["eliminate", "cap", "phase_out", "convert", "expand"] = "cap"
    cap_amount: float | None = None
    cap_unit: CapUnit = CapUnit.BASE_DOLLARS
    caps_by_coverage_tier: dict[str, float] | None = None
    cap_rate: float | None = None
    mode: str = EXPENDITURE_APP_MODE
    phase_out_start: float | None = None
    phase_out_end: float | None = None
    phase_out_rate: float = 0.03
    convert_to_credit: bool = False
    credit_rate: float = 0.15
    expand_limit: float | None = None
    #: Which SALT cap path this reform is priced **against**. Read only by the
    #: SALT ``eliminate`` and ``expand`` rules; inert on every other
    #: expenditure. Defaults to current law, so a caller that does not know
    #: about baselines gets the law rather than a lapsed or a hypothetical one.
    salt_baseline: SaltCapBaseline = SaltCapBaseline.CURRENT_LAW
    #: The cap path a SALT ``expand`` reform moves **to**. ``None`` -- the
    #: default -- is no cap at all, which is cap repeal and what every SALT
    #: row priced before lane BET3 means. A path here prices a narrower
    #: reform, e.g. ``RAISED_CAP_PERMANENT`` for keeping the $40K cap after
    #: 2029, as the difference between that path and ``salt_baseline``.
    salt_reform_path: SaltCapBaseline | None = None
    behavioral_elasticity: float = 0.2
    #: Which way the behavioural response moves this reform's revenue change.
    #: ``None`` -- the default -- resolves from :data:`OFFSET_DIRECTIONS` on the
    #: reform, falling back to :data:`DEFAULT_OFFSET_DIRECTION`. Set it
    #: explicitly to state a direction a caller knows and the table does not,
    #: which is what Tailor, the composer and a raw construction need: the
    #: table is a record of documents read, not a list of reforms allowed.
    offset_direction: OffsetDirection | None = None
    participation_change: float = 0.0
    annual_revenue_change_billions: float | None = None

    def __post_init__(self):
        """Set policy type."""
        if self.policy_type == PolicyType.INCOME_TAX:
            self.policy_type = PolicyType.TAX_DEDUCTION
        if self.mode not in EXPENDITURE_MODES:
            raise ValueError(f"mode must be one of {EXPENDITURE_MODES}, got {self.mode!r}")
        if self.cap_amount is not None and self.cap_amount < 0:
            raise ValueError(f"cap_amount must not be negative, got {self.cap_amount}")
        if self.cap_rate is not None and not 0.0 <= self.cap_rate <= 1.0:
            raise ValueError(f"cap_rate must be a rate in [0, 1], got {self.cap_rate}")
        super().__post_init__()

    def get_expenditure_data(self) -> dict:
        """Get baseline data for this expenditure type."""
        key = TAX_EXPENDITURE_DATA_KEYS.get(self.expenditure_type, "charitable")
        return JCT_TAX_EXPENDITURES.get(key, {})

    # -- levels and limitations ------------------------------------------

    def limitation_years_in_window(self, data: dict) -> int:
        """
        How many years of this policy's window a declared limitation binds.

        A limitation is a separate statutory provision with its own expiry
        (SALT's $10,000 cap expires after 2025 under IRC 164(b)(6)). Reading
        it is what lets ``eliminate`` price the deduction that will actually
        be claimed instead of the one claimed under a limitation that has
        lapsed -- the ``eliminate_salt`` half of this lane.
        """
        limitation = data.get("limitation")
        if not limitation:
            return self.duration_years
        expires_after = limitation.get("expires_after")
        if expires_after is None:
            return self.duration_years
        capped = expires_after - self.start_year + 1
        return max(0, min(self.duration_years, capped))

    def benefit_level_billions(self, data: dict) -> float:
        """
        The expenditure's annual value under the baseline in force, in $B.

        With no declared limitation this is ``annual_cost``. With one, it is
        the window-average of the limited and unlimited levels, weighted by
        how many years of the window the limitation binds.
        """
        limited = data.get("annual_cost", 50.0)
        limitation = data.get("limitation")
        if not limitation:
            return limited
        unlimited = data.get(limitation["unlimited_cost_key"], limited)
        capped_years = self.limitation_years_in_window(data)
        share_capped = capped_years / self.duration_years
        return limited * share_capped + unlimited * (1.0 - share_capped)

    # -- distributions ----------------------------------------------------

    def _base_distribution_spec(self, data: dict) -> dict | None:
        """
        Which distribution describes the base a cap would apply to.

        When a limitation has lapsed over the whole window, the base is the
        unlimited one, so SALT's uncapped deduction distribution replaces its
        capped one.
        """
        if data.get("limitation") and self.limitation_years_in_window(data) == 0:
            unlimited = data.get("unlimited_base_distribution")
            if unlimited is not None:
                return unlimited
        return data.get("base_distribution")

    def rate_limited_deduction(self) -> DeductionDistribution | None:
        """IRS claims by income class, when the reform limits a deduction's tax rate."""
        if self.action != "cap" or self.cap_rate is None:
            return None
        spec = self._base_distribution_spec(self.get_expenditure_data())
        if spec is None or spec["kind"] != "deduction":
            return None
        return load_deduction_distribution(spec["column"])

    def cap_index_factor(self, data: dict, year: int) -> float:
        """
        What this policy's cap dollars are worth in ``year``.

        ``1.0`` unless the expenditure declares a ``cap_indexation`` block, and
        ``1.0`` in the policy's own ``start_year`` either way: the cap is
        stated in start-year dollars and grown from there, so nothing about a
        policy scored in a single year changes when indexation is declared.
        """
        if not data.get("cap_indexation"):
            return 1.0
        return price_index_factor(self.start_year, year)

    def _share_of_benefit_above_cap(self, data: dict, year: int | None = None) -> float:
        """
        Share of the expenditure's value denied by this policy's cap in ``year``.

        ``year`` defaults to ``start_year``. It reaches only the premium path:
        a deduction distribution is a set of SOI class aggregates with no year
        dimension, so a limit indexed against it would move while the amounts
        it is compared with could not.
        """
        year = self.start_year if year is None else year
        # A cap of zero denies the whole benefit, and an absent one is treated
        # the same way, so every unit answers a zero cap identically.
        cap_amount = float(self.cap_amount) if self.cap_amount is not None else 0.0

        if self.cap_rate is None and self.cap_unit is CapUnit.BENEFIT_DOLLARS:
            # The old rule, now reachable only by asking for it by name. It
            # needs no distribution, which is exactly why it was wrong.
            if cap_amount == 0:
                return 1.0
            avg_benefit = float(data.get("avg_benefit", 2000))
            if cap_amount >= avg_benefit:
                return 0.1 * (avg_benefit / cap_amount)
            return 0.3 + 0.4 * (1 - cap_amount / avg_benefit)

        spec = self._base_distribution_spec(data)
        if spec is None:
            raise ExpenditureDistributionMissing(
                f"no base distribution for {self.expenditure_type.value!r}; a "
                f"cap cannot be applied to a quantity the module cannot see"
            )
        if self.cap_rate is not None:
            if spec["kind"] != "deduction":
                raise ExpenditureDistributionMissing(
                    f"a rate ceiling needs a deduction distribution, but "
                    f"{self.expenditure_type.value!r} carries a "
                    f"{spec['kind']!r} distribution"
                )
            return load_deduction_distribution(spec["column"]).benefit_share_above_rate(
                self.cap_rate
            )
        if spec["kind"] == "premium":
            return load_premium_distribution().base_share_above(
                cap_amount,
                year=year,
                growth_rate=data.get("growth_rate", 0.03),
                caps_by_tier=self.caps_by_coverage_tier,
                cap_index_factor=self.cap_index_factor(data, year),
            )
        return load_deduction_distribution(spec["column"]).benefit_share_above_amount(
            cap_amount
        )

    def estimate_static_revenue_effect(
        self,
        baseline_revenue: float,
        use_real_data: bool = True,
        year: int | None = None,
    ) -> float:
        """
        Estimate static revenue effect of tax expenditure reform.

        Returns revenue change in billions where positive values raise revenue.

        In ``reported`` mode this is the fitted annual constant when one is
        set. In ``derived`` mode the constant is ignored and the answer is the
        expenditure's level under the baseline in force, times the share of it
        the reform denies -- where "the share" comes from the distribution of
        the quantity the reform's parameter is denominated in.

        ``year`` is the year being scored, and reaches the ``cap`` rule only.
        It defaults to ``start_year``, which is where the answer is *stated*:
        the cap dollars are start-year dollars and the index factor there is
        exactly 1.0. The scoring engine passes each year of the window so the
        excess share moves across it; a caller that wants the stated annual
        omits it. Every other action is a level and does not depend on it.

        Raises :class:`ExpenditureDistributionMissing` for a cap on an
        expenditure whose base has no transcribed distribution.
        """
        del baseline_revenue, use_real_data

        if (
            self.mode == EXPENDITURE_MODE_REPORTED
            and self.annual_revenue_change_billions is not None
        ):
            return self.annual_revenue_change_billions

        data = self.get_expenditure_data()
        baseline_cost = data.get("annual_cost", 50.0)

        if self.uses_salt_cap_path():
            return self._salt_static_revenue_effect(data, year)

        if self.action == "eliminate":
            # Repealing the provision raises what the provision costs under
            # the baseline in force over this policy's window, which is not
            # `annual_cost` when a declared limitation has lapsed.
            return self.benefit_level_billions(data)

        if self.action == "cap" and (self.cap_amount is not None or self.cap_rate is not None):
            return self.benefit_level_billions(data) * self._share_of_benefit_above_cap(
                data, year
            )

        if self.action == "phase_out":
            return baseline_cost * 0.20

        if self.action == "convert":
            return baseline_cost * 0.10

        if self.action == "expand":
            # Repealing a *limitation* is worth the limitation's own cost --
            # the difference between the two levels -- and is defined against
            # the baseline that contains it. That is deliberately not
            # year-indexed the way `eliminate` is, and the asymmetry is real:
            # `eliminate_salt` is scored by CBO on a 2026+ window where the
            # $10,000 cap has lapsed, while the $1,100B repeal figure
            # presupposes it binds. The contradiction is in the two sources,
            # not in this rule; see `planning/lanes/L6_tax_expenditures.md`.
            limitation = data.get("limitation")
            if limitation:
                unlimited = data.get(limitation["unlimited_cost_key"], baseline_cost)
                return -(unlimited - baseline_cost)
            return -baseline_cost * 0.20

        return 0.0

    def uses_salt_cap_path(self) -> bool:
        """Whether this reform is priced against a statutory SALT cap path.

        Repealing the SALT deduction and repealing its cap are both differences
        between two cap paths, and until this lane the module expressed them as
        differences between two *constants* -- ``annual_cost`` and
        ``annual_cost_no_cap`` -- which can only describe a cap that is either
        $10,000 or absent. P.L. 119-21 sec. 70120 made the live cap neither.

        Scoped to the two actions that are cap differences. A SALT ``cap``
        reform is a reform on top of the baseline rather than a statement about
        it, and the module ships none.
        """
        return self.expenditure_type is TaxExpenditureType.SALT and self.action in (
            "eliminate",
            "expand",
        )

    def _salt_static_revenue_effect(self, data: dict, year: int | None) -> float:
        """
        The SALT reform's annual revenue effect, priced against its baseline.

        ``eliminate`` raises what the deduction is actually worth under the cap
        path in force; ``expand`` -- repealing the cap -- costs the difference
        between the uncapped deduction and that same figure. Both are read in
        the year being scored, because under current law the cap changes in six
        of them.

        The figure returned is denominated in the policy's own ``start_year``,
        because ``scoring_engine`` multiplies whatever this returns by the
        expenditure's growth rate compounded from ``start_year``. Dividing the
        aged figure back out is what lets the *share* move across the window
        while the engine keeps owning the *level*, which is the same division
        of labour the ``cap`` rule has had since Wave 4.
        """
        year = self.start_year if year is None else int(year)
        growth_rate = float(data.get("growth_rate", 0.03))
        aging = (1.0 + growth_rate) ** (year - self.start_year)

        capped = salt_expenditure_billions(self.salt_baseline, year, aging)
        if self.action == "eliminate":
            effect = capped
        elif self.salt_reform_path is None:
            effect = -(salt_uncapped_expenditure_billions(aging) - capped)
        else:
            reformed = salt_expenditure_billions(self.salt_reform_path, year, aging)
            effect = -(reformed - capped)
        return effect / aging if aging else effect

    def offset_direction_rule(self) -> OffsetDirectionRule | None:
        """The sourced direction rule for this reform, or ``None`` if there is none.

        A rule scoped to a cap design (``cap_unit``) applies only to a policy
        written in that design; anything else falls through, because CBO gives
        the same deduction opposite verdicts under a rate ceiling and a floor
        and a rule may not assert more than its document does.
        """
        rule = OFFSET_DIRECTIONS.get((self.expenditure_type, self.action))
        if rule is None:
            return None
        if rule.cap_unit is not None and rule.cap_unit != self.cap_unit:
            return None
        return rule

    def resolved_offset_direction(self) -> OffsetDirection:
        """Which way this reform's behavioural offset points.

        An explicit ``offset_direction`` wins; otherwise the reform is looked up
        in :data:`OFFSET_DIRECTIONS`; otherwise :data:`DEFAULT_OFFSET_DIRECTION`.
        """
        if self.offset_direction is not None:
            return self.offset_direction
        rule = self.offset_direction_rule()
        if rule is not None:
            return rule.direction
        return DEFAULT_OFFSET_DIRECTION

    def offset_magnitude_rule(self) -> OffsetMagnitudeRule | None:
        """The sourced magnitude rule for this reform, or ``None`` if there is none.

        Scoped exactly as :meth:`offset_direction_rule` is: a rule naming a cap
        design applies only to a policy written in that design, because a
        magnitude derived for a rate ceiling says nothing about a floor.
        """
        rule = OFFSET_MAGNITUDES.get((self.expenditure_type, self.action))
        if rule is None:
            return None
        if rule.cap_unit is not None and rule.cap_unit != self.cap_unit:
            return None
        return rule

    def resolved_offset_magnitude(self) -> float:
        """How large this reform's behavioural offset is, as a share of static.

        Resolution order, most specific first:

        1. a sourced :data:`OFFSET_MAGNITUDES` rule for this reform;
        2. :data:`BEHAVIORAL_ELASTICITIES` for this expenditure type -- the
           unsourced fallback, three of whose five entries are still live;
        3. the policy's own ``behavioral_elasticity``, which every calibrated
           factory sets to ``0.0``.

        A derived rule is evaluated against this policy's own base
        distribution, so the answer moves with the cap rate rather than being
        a constant that happens to have been computed at 28 percent. An
        expenditure with no transcribed distribution cannot carry a derived
        rule and falls back to (2) rather than raising -- the static path is
        where a missing distribution is a hard error, because there it changes
        the score rather than a haircut on it.
        """
        rule = self.offset_magnitude_rule()
        if rule is not None:
            if rule.kind is OffsetMagnitudeKind.PUBLISHED_SHARE:
                return float(rule.share or 0.0)
            derived = self._derived_offset_magnitude(rule)
            if derived is not None:
                return derived
        return BEHAVIORAL_ELASTICITIES.get(
            self.expenditure_type,
            self.behavioral_elasticity,
        )

    def _derived_offset_magnitude(self, rule: OffsetMagnitudeRule) -> float | None:
        """Evaluate a derived magnitude rule, or ``None`` if it cannot be."""
        if self.cap_rate is None:
            return None
        spec = self._base_distribution_spec(self.get_expenditure_data())
        if spec is None or spec.get("kind") != "deduction":
            return None
        return load_deduction_distribution(spec["column"]).benefit_rate_ceiling_offset_share(
            float(self.cap_rate),
            float(rule.price_elasticity or 0.0),
        )

    def estimate_behavioral_offset(self, static_effect: float) -> float:
        """
        Estimate the behavioural response to a tax-expenditure change.

        **The direction is read from the reform, not fixed for the module.**
        The engine books ``deficit = -revenue + behavioural``, so a same-signed
        offset erodes the static effect and an opposite-signed one magnifies
        it. This module used to magnify unconditionally — one direction for
        every expenditure, every reform and both signs of static — which was
        right on some of its benchmarks and wrong on others, and lane W7
        replaced it with :data:`OFFSET_DIRECTIONS`, a per-reform table whose
        every ``MAGNIFY`` entry carries the source sentence that puts it there.
        Anything not in the table erodes, which is the contract the other
        twelve policy classes follow.

        The grain is a finding rather than a convenience: CBO's Option 49 puts
        four alternatives over the same deductions in the same table and gives
        them three different behavioural directions, and CBO's charitable
        option reverses its own verdict between a rate ceiling and a floor. See
        ``planning/lanes/W7_expenditure_offset_convention.md`` §4.1.

        **The size is now read from a source on two of the five magnitudes**,
        through :data:`OFFSET_MAGNITUDES` and
        :meth:`resolved_offset_magnitude`. The other three are still the
        unsourced :data:`BEHAVIORAL_ELASTICITIES` values W7 left alone, and
        that table's own comment records the search that failed for each. See
        ``planning/lanes/HSD_h7_expenditure_magnitudes.md`` section 1.
        """
        elasticity = self.resolved_offset_magnitude()
        magnitude = abs(static_effect) * elasticity

        if self.resolved_offset_direction() is OffsetDirection.MAGNIFY:
            return math.copysign(magnitude, -static_effect)
        return math.copysign(magnitude, static_effect)


TAX_EXPENDITURE_VALIDATION_SCENARIOS = {
    "cap_employer_health": {
        "description": "Cap employer health exclusion at $50K",
        "policy_factory": "create_cap_employer_health_exclusion",
        "expected_10yr": -450.0,
        "source": "CBO",
        "notes": "Third-largest tax expenditure",
    },
    "eliminate_mortgage": {
        "description": "Eliminate mortgage interest deduction",
        "policy_factory": "create_eliminate_mortgage_deduction",
        "expected_10yr": -300.0,
        "source": "CBO",
        "notes": "Controversial housing policy",
    },
    "repeal_salt_cap": {
        "description": "Repeal SALT $10K cap",
        "policy_factory": "create_repeal_salt_cap",
        "expected_10yr": 1100.0,
        "source": "JCT",
        "notes": "Bipartisan proposal, benefits high-tax states",
    },
    "eliminate_salt": {
        "description": "Eliminate SALT deduction entirely",
        "policy_factory": "create_eliminate_salt_deduction",
        "expected_10yr": -1200.0,
        "source": "JCT estimate",
        "notes": "Very controversial",
    },
    "cap_charitable": {
        "description": "Cap charitable deduction at 28%",
        "policy_factory": "create_cap_charitable_deduction",
        "expected_10yr": -200.0,
        "source": "Obama/Biden proposal",
        "notes": "Pease-style limitation",
    },
    "eliminate_step_up": {
        "description": "Eliminate step-up in basis",
        "policy_factory": "create_eliminate_step_up_basis",
        "expected_10yr": -500.0,
        "source": "Biden proposal",
        "notes": "Tax gains at death with $1M exemption",
    },
}


def estimate_expenditure_revenue(policy: TaxExpenditurePolicy) -> dict:
    """Estimate the total **revenue** effect of a tax expenditure policy.

    Every figure here is revenue-signed, which is the one thing about this
    helper worth stating: the engine works in **deficit** space, where
    ``deficit = -revenue + behavioural`` and a same-signed offset therefore
    erodes. In revenue space the same erosion is a **subtraction**, so
    ``net_effect = ten_year_static - ten_year_behavioral`` and a magnifying
    reform (whose offset is opposite-signed) adds through the same minus.

    That sign was ``+`` until lane W7, and it disagreed with the engine both
    before and after the module's direction was fixed — in opposite directions.
    Nothing shipped reads this helper (no preset, no scorecard row, no API
    surface), which is why the disagreement survived; the offset-sign contract
    is checked at ``estimate_behavioral_offset`` and at the engine, and this
    function sat between them unswept. See
    ``planning/lanes/W7_expenditure_offset_convention.md`` section 9.3
    finding 6.
    """
    annual_static = policy.estimate_static_revenue_effect(0)
    behavioral = policy.estimate_behavioral_offset(annual_static)
    growth_rate = policy.get_expenditure_data().get("growth_rate", 0.03)

    years = np.arange(10)
    annual_effects = annual_static * ((1 + growth_rate) ** years)
    behavioral_effects = behavioral * ((1 + growth_rate) ** years)

    ten_year_static = np.sum(annual_effects)
    ten_year_behavioral = np.sum(behavioral_effects)

    return {
        "annual_static": annual_static,
        "ten_year_static": ten_year_static,
        "behavioral_offset": ten_year_behavioral,
        # Minus, because this dict is revenue-signed and the offset is the
        # engine's deficit-space quantity. See the docstring.
        "net_effect": ten_year_static - ten_year_behavioral,
    }


def get_all_expenditure_estimates() -> dict:
    """Get summary of all tax expenditure baseline costs."""
    return {
        "Employer Health Insurance": JCT_TAX_EXPENDITURES["employer_health"]["annual_cost"],
        "401(k) and DC Plans": JCT_TAX_EXPENDITURES["retirement_401k"]["annual_cost"],
        "Defined Benefit Plans": JCT_TAX_EXPENDITURES["retirement_db"]["annual_cost"],
        "IRAs": JCT_TAX_EXPENDITURES["retirement_ira"]["annual_cost"],
        "Capital Gains/Dividends": JCT_TAX_EXPENDITURES["capital_gains_dividends"]["annual_cost"],
        "SALT (with $10K cap)": JCT_TAX_EXPENDITURES["salt"]["annual_cost"],
        "SALT (no cap)": JCT_TAX_EXPENDITURES["salt"]["annual_cost_no_cap"],
        "Mortgage Interest": JCT_TAX_EXPENDITURES["mortgage_interest"]["annual_cost"],
        "Charitable Contributions": JCT_TAX_EXPENDITURES["charitable"]["annual_cost"],
        "Step-Up Basis": JCT_TAX_EXPENDITURES["step_up_basis"]["annual_cost"],
        "Like-Kind Exchange": JCT_TAX_EXPENDITURES["like_kind_exchange"]["annual_cost"],
    }
