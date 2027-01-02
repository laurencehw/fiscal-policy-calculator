"""
Core validation types and helpers.

This module contains the shared result model plus the generic validation
helpers used across the specialized policy validators.
"""

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from ..baseline import BaselineVintage, CBOBaseline
from ..constants import UNPUBLISHED_FIGURE_SOURCE
from ..edition import COMPARISON_EDITION, on_edition
from ..policies import (
    DEFAULT_THRESHOLD_INDEXATION,
    INCOME_MEASURE_AGI,
    INCOME_MEASURE_TAXABLE_INCOME,
    THRESHOLD_INDEXATION_NOMINAL,
    THRESHOLD_INDEXATION_PRICES,
    THRESHOLD_INDEXATION_STATUTORY,
    CapitalGainsPolicy,
    IncomeSurtaxPolicy,
    Policy,
    PolicyPackage,
    PolicyType,
    SpendingPolicy,
    SurtaxStep,
    TaxPolicy,
)
from ..scoring import FiscalPolicyScorer, ScoringResult
from ..spending_outlays import IMMEDIATE
from .cbo_scores import CBOScore, ScoreSource, get_validation_targets, validation_shape

#: Which realization-at-death design a capital-gains record carries.
#:
#: Both Treasury Green Books state six reliefs in the same paragraph as their
#: per-donor exclusion (FY2022 report p. 63, PDF p. 69; FY2025 report p. 81,
#: PDF p. 89), and one of them - deferral of the tax on a family-owned and
#: -operated business until the interest is sold - changes a score materially.
#: CBO's Option 51, alternative 2 (pub. 60557, report p. 61) states none of
#: them: its whole text is that capital gains "would be taxed as if the
#: decedent had sold the asset at death".
#:
#: So: **a realization-at-death proposal published by the Treasury in a Green
#: Book carries the reliefs that Green Book states alongside its per-donor
#: exclusion; a budget option that states none carries only what its own text
#: describes.** The key is the publisher of the document, not the size of the
#: target, and ``tests/test_capital_gains_death_channel.py`` pins that it
#: selects the same rows as the alternative key (a positive per-donor
#: exclusion), so the rule cannot quietly become a per-row switch.
#:
#: The charitable and section 121 carve-outs and the behavioural response are
#: **not** covered by this rule and apply to every design: a tax-exempt donee,
#: a statutory exclusion the proposals preserve and a price response are
#: properties of any regime that taxes gains at death.
GREEN_BOOK_DEATH_DESIGN_RULE = (
    "A capital-gains record that eliminates step-up and is sourced to a "
    "Treasury Green Book is scored with the Green Book's stated "
    "family-owned-business deferral; one sourced to a CBO or JCT budget option "
    "is not, because those documents state no such election."
)


def uses_green_book_death_design(score: CBOScore) -> bool:
    """Whether ``score``'s document states the Green Book's death-channel reliefs."""
    return bool(score.eliminate_step_up) and score.source is ScoreSource.TREASURY


#: How a per-filing-status threshold is read off a source that does not name
#: every status.
#:
#: Statutory income-tax boundaries vary by filing status, and IRS SOI Table 1.2
#: reports four: joint (with surviving spouses), separate, head of household and
#: single. Some sources print all four - the FY2025 Green Book's top-rate
#: proposal does. Others print two: CBO's Option 46 states "$20,000 for single
#: filers and $40,000 for joint filers" and says nothing about the other two.
#:
#: This rule was fixed **before** any of these records was scored on a split
#: base (``planning/lanes/W7_filing_status_split.md`` section 2.2, committed
#: ahead of the code) so that the reading is a stated convention rather than a
#: per-row choice. Its support is IRC section 1411(b), the one enacted surtax on
#: a broad income measure, which sets the joint amount for a joint return, half
#: of it for married filing separately - the single amount whenever joint is
#: twice single, as it is in both Option 46 alternatives - and the single amount
#: "in any other case", i.e. single and head of household together.
#:
#: The lane doc records what the two alternative readings would have scored:
#: they move the affected rows by under 1.5 points, and the shipped reading is
#: the middle of the three on both. It is not the flattering one.
FILING_STATUS_THRESHOLD_RULE = (
    "A record's income_threshold_by_filing_status carries only the amounts its "
    "own source prints. Every status the source does not name takes "
    "income_threshold - the source's single/unmarried amount - which for a "
    "source naming exactly two amounts means joint returns take the joint "
    "amount and separate, head-of-household and single returns take the single "
    "amount, the structure of IRC section 1411(b)."
)

#: When a record's threshold is read from CBO's own statutory schedule rather
#: than used as the fixed amount it is written as.
#:
#: The schedule exists — CBO publication 53724, three vintages, four filing
#: statuses, CY2021–CY2036 (:mod:`fiscal_model.cbo_tax_parameters`) — which
#: refutes the claim ``cbo_opt45_top4_brackets_2pp``'s own
#: ``known_limitations`` used to carry. What it does not settle is *which*
#: records may read it, and the answer is not "whichever ones have a threshold
#: that looks statutory". This rule was fixed **before** any record was edited
#: (``planning/lanes/R4_parameter_schedule.md`` section 1.3, committed ahead of
#: the code) and it is deliberately narrow. Three of the eleven generic records
#: of that time qualified, and the two on bracket 1 had to score to the cent what
#: they scored before. Records entered since then follow the same rule.
#:
#: The trap it exists to avoid is in the data. ``$20,000`` **is**
#: ``tp_bracket_2_hoh`` in CY2033 on the February 2024 vintage, so a rule that
#: matched on dollars would sweep CBO's Option 46 surtax onto a schedule its
#: own text never mentions.
STATUTORY_BRACKET_SCHEDULE_RULE = (
    "A record's threshold is read from CBO's tax-parameter schedule if and "
    "only if its own source describes the boundary as a statutory "
    "ordinary-income bracket. The bracket's INDEX (1-7) is what the record "
    "declares; the four dollar amounts per year are the schedule's, read on "
    "the record's own scoring_vintage. An amount the source states in its own "
    "words - an option's '$20,000 for single filers', a Green Book's "
    "'$400,000' - is the source's own number and stays where the source put "
    "it, however closely it happens to sit to a bracket floor. Numeric "
    "coincidence is not evidence."
)

#: Which IRS SOI income column a record's base is read from.
#:
#: ``CBOScore.agi_inclusive_base`` answers a different question - *is the
#: preferential (LTCG/QDIV) share removed?* - and the records where it is
#: ``True`` do **not** agree about the column. SOI Table 1.1 publishes both AGI and
#: taxable income by AGI size class, so a surtax stated on AGI was being priced
#: by subtracting an AGI threshold from an average of taxable income: at Option
#: 46's \$20,000 floor that is 40% of the base.
#:
#: This rule was fixed **before** any record was scored on the AGI column
#: (``planning/lanes/HSB_h2b_agi_column.md`` section 1.2, committed ahead of the
#: code) so the reading is a stated convention rather than a per-row choice. It
#: was not the flattering one: it took ``warren_ultramillionaire_surtax_3pp``
#: from 5.2% to 24.8%, and the three AGI-inclusive rows it left alone would
#: all have scored *worse* if it had moved them (68.4%, 41.6% and 39.2% against
#: 31.8%, 20.2% and 18.3%). Each was left because of what its own source says,
#: and the lane doc publishes those would-be figures so the choice can be
#: overturned by a document. Those four rows have since been withdrawn, because
#: no published score of them was found.
AGI_BASE_RULE = (
    "A record's base is read from IRS SOI's AGI column only where its own "
    "source states the reform on AGI in as many words. A source that states "
    "taxable income, or that states a base which is neither SOI column - wages "
    "plus net investment income is neither - keeps the taxable-income column, "
    "and a record with no source document is never reclassified at all."
)

#: The records :data:`AGI_BASE_RULE` moves, each with the sentence that moved it.
#:
#: The honest home for this is a field on ``CBOScore`` beside
#: ``agi_inclusive_base``; ``cbo_scores.py`` belonged to a concurrent lane when
#: this was written, so the mapping lives here and the migration is an owner
#: item. The ids would be identical either way.
_AGI_BASE_POLICY_IDS: dict[str, str] = {
    # CBO, Options for Reducing the Deficit: 2025-2034 (pub. 60557), option 46,
    # alternative 1, report p. 56.
    "cbo_opt46_agi_surtax_1pp_20k": (
        "a surtax of 1 percentage point would be imposed on AGI above $20,000 "
        "for single filers and $40,000 for joint filers"
    ),
    # The same option, alternative 2, same page.
    "cbo_opt46_agi_surtax_2pp_100k": (
        "a surtax of 2 percentage points would be imposed on AGI above "
        "$100,000 for single filers and $200,000 for joint filers"
    ),
    # CBO, Options for Reducing the Deficit: 2023 to 2032, Volume I
    # (pub. 58164), option 13, alternatives 3 and 4, report p. 72. Lane R3.
    # Both say "AGI" in CBO's own words, which is the whole of the test; that
    # their boundary is stated as a formula over statutory parameters rather
    # than as a dollar amount is a different question, answered on each record.
    "cbo2023_opt13_agi_surtax_1pp_stdded": (
        "Impose a surtax of 1 percentage point on AGI above the standard "
        "deduction and exemption"
    ),
    "cbo2023_opt13_agi_surtax_2pp_bracket4": (
        "Impose a surtax of 2 percentage points on AGI above the sum of the "
        "standard deduction, exemptions, and the threshold of the fourth "
        "ordinary income tax bracket"
    ),
    # The record's own description and note. Its target is secondhand (a
    # TPC-range figure behind a bare taxpolicycenter.org URL) and this rule does
    # not repair that - it is the row this rule makes five times worse.
    "warren_ultramillionaire_surtax_3pp": (
        "3 percentage point surtax on AGI above $2 million ... the surtax "
        "applies to AGI, which contains the preferential LTCG/QDIV portion"
    ),
}


#: How the thresholds of a surtax move after its first year. The rule was fixed
#: before any row was scored with it (``planning/lanes/REVIEW_congress_surtax.md``
#: section 3, rule 6). Until then every one of these rows let its thresholds rise
#: with incomes, which is faster than prices and is not what any source says.
SURTAX_THRESHOLD_RULE = (
    "A surtax's thresholds move the way its own source says: fixed in dollars, "
    "rising with the chained consumer price index after the policy's first year, "
    "or the sum of the standard deduction, the personal exemptions and a "
    "statutory bracket in each year. The index and the amounts are CBO's, on the "
    "projection the row is scored on. A row whose source says nothing keeps the "
    "dollar amounts fixed, and says so."
)

#: The record's word for that rule, and the indexation of
#: :class:`~fiscal_model.policies_core.TaxPolicy` that carries it out.
SURTAX_THRESHOLD_INDEXATIONS: dict[str, str] = {
    "fixed": THRESHOLD_INDEXATION_NOMINAL,
    "prices": THRESHOLD_INDEXATION_PRICES,
    "statutory_sum": THRESHOLD_INDEXATION_STATUTORY,
}


def _surtax_class_and_steps(score: CBOScore) -> tuple[type[TaxPolicy], dict[str, Any]]:
    """The class that prices a rate change, with the further steps of a surtax."""
    if not score.further_surtax_steps:
        return TaxPolicy, {}
    steps = tuple(
        SurtaxStep(rate_change=points, threshold=threshold, threshold_by_filing_status=by_status)
        for points, threshold, by_status in score.further_surtax_steps
    )
    return IncomeSurtaxPolicy, {"further_steps": steps}


def agi_base_source_sentence(score: CBOScore) -> str | None:
    """The sentence that puts this record on the AGI column, or ``None``.

    A row that declares ``income_base_column`` is read from the row alone; the
    legacy by-id map answers only for rows that predate the field.
    """
    if score.income_base_column == "taxable_income":
        return None
    if score.income_base_column == "agi":
        if not score.agi_base_source_sentence:
            raise ValueError(
                f"{score.policy_id}: income_base_column='agi' needs the source "
                "sentence in agi_base_source_sentence"
            )
        return score.agi_base_source_sentence
    if score.income_base_column is not None:
        raise ValueError(
            f"{score.policy_id}: unknown income_base_column "
            f"{score.income_base_column!r}"
        )
    return score.agi_base_source_sentence or _AGI_BASE_POLICY_IDS.get(score.policy_id)


#: Fiscal year the validation window opens on. A record may override it with
#: ``effective_start_year`` when the *source* states a later effective date.
DEFAULT_VALIDATION_START_YEAR = 2025

_SPENDING_CATEGORY_TO_POLICY_TYPE = {
    "defense": PolicyType.DISCRETIONARY_DEFENSE,
    "nondefense": PolicyType.DISCRETIONARY_NONDEFENSE,
    "mandatory": PolicyType.MANDATORY_SPENDING,
}

#: How fast each spending case's budget authority becomes an outlay.
#:
#: This is a **classification, not a fit** - the same discipline the
#: ordinary-vs-AGI-inclusive base split follows. Each case is assigned from the
#: predominant account type of the programs it funds, as the *source* describes
#: them, by this rule and no other:
#:
#: * pay, benefits, allowances, medical-care enrollment
#:       -> ``personnel_and_benefits``
#: * agency operations, force structure, O&M, across-the-board discretionary
#:   caps that fall on the whole discretionary budget
#:       -> ``operations_and_support``
#: * project and formula grants, assistance awards, student aid, foreign
#:   assistance, procurement, R&D
#:       -> ``grants_and_procurement``
#: * construction, infrastructure and other capital grants
#:       -> ``construction_and_capital``
#: * direct benefit payments, outlaid in the year they are owed
#:       -> ``mandatory_benefit``
#:
#: The *rates* behind each class come from CBO options that are not in this
#: battery (see :mod:`fiscal_model.spending_outlays` and
#: ``scripts/fit_outlay_rates.py``). No rate here is keyed to a benchmark, and
#: no assignment was chosen by the error it produced - ``ssfa_wep_gpo_repeal``
#: keeps its ~10% miss under this mapping, which is the point: its residual was
#: never a spend-out miss, and a rule that "fixed" it would be a fitted rule.
_SPENDING_OUTLAY_CLASS: dict[str, str] = {
    # Foreign assistance and State Department programs.
    "cbo_opt37_international_affairs": "grants_and_procurement",
    # AmeriCorps and related national-service grants.
    "cbo_opt38_national_service": "grants_and_procurement",
    # Discretionary Pell Grant student aid.
    "cbo_opt39_pell_eligibility": "grants_and_procurement",
    # CBO's own note names transportation and education grants.
    "cbo_opt42_nondefense_discretionary": "grants_and_procurement",
    # Infrastructure and community-development grants to states and localities.
    "cbo_opt43_state_local_grants": "construction_and_capital",
    # Social Security benefits: paid in the year owed, no authority-to-outlay lag.
    "ssfa_wep_gpo_repeal_outlays": "mandatory_benefit",
    # Caps on the whole discretionary budget, defense and nondefense together.
    "fra_2023_discretionary_caps": "operations_and_support",
    # IIJA's discretionary title is highways, transit, water and broadband
    # construction - the slowest spend-out in the federal budget.
    "iija_2021_discretionary": "construction_and_capital",
}

#: One structural cause, shared by the four corporate rows of lane R3's
#: multi-volume battery and the 2024 row that preceded them.
#:
#: This is the sharpest thing the four editions measure, and it is worth
#: stating once rather than four times. CBO's own per-point yield for an
#: identical reform - 21% to 22% - rises **41.0%** across the four volumes
#: ($96.3B FY2019-2028, $99.3B FY2021-2030, $129.3B FY2023-2032, $135.7B
#: FY2025-2034). The model's four answers span **2.2%** (-$192.3B, -$191.8B,
#: -$192.9B, -$196.1B). PR #122 inferred that flatness from a single second
#: target on a second decade; four editions of one option measure it directly.
_CORPORATE_MULTI_VOLUME_LIMITATIONS = [
    "The module answers a 1pp corporate rate increase with a 33% spread "
    "across the four Options volumes (-$109.2B, -$89.4B, -$135.3B and "
    "-$144.9B), where CBO's own estimates for the identical reform span "
    "41.0% ($96.3B to $135.7B). The residual on any one of these rows is "
    "therefore mostly a level (the implied marginal share of the statutory "
    "base, 59.7% against JCT's 52.6-57.1% on the three non-COVID vintages), "
    "not a decade. The 59.7% is CALIBRATED: it is the mean of two published "
    "rate-only houses that are in neither this battery nor any scorecard "
    "row's target (Tax Foundation 55.1%, PWBM 64.4%); the four JCT Options "
    "rows were held out, so this class is a cross-house transfer test, not "
    "an independent one. See planning/memos/CORPORATE_PER_POINT_YIELD.md and "
    "planning/lanes/BET2_corporate_credit_factor.md.",
]

#: The second cause, which used to dominate the two rows whose decade opens
#: before February 2024's receipts path does — and which is now **closed**.
#:
#: It was larger than the first and it was measured rather than described.
#: CBO's transcribed corporate receipts path (publication 59710, February 2024)
#: begins in **FY2025** at $494.1B and rises only to $550.8B by FY2034 — about
#: 1.2%/yr — so ``cbo_corporate_receipts`` extrapolating backwards at the
#: nearest observed growth rate walked that nearly-flat line into years whose
#: *actual* receipts were far lower. Closed since
#: ``planning/lanes/CORP_outlook_vintages.md``: each corporate row now names the
#: CBO Outlook its own *Options* volume was priced against
#: (``CBOScore.corporate_receipts_vintage``) and
#: ``cbo_corporate_receipts.csv`` carries a block for each — April 2018
#: (pub. 53651 Table 4-1), September 2020 (56517 Table 1), May 2022 (57950
#: Table 1-1) and February 2024 (59710 Table 1-1).
#:
#: What the back-projection had been worth, kept because a limitation that is
#: removed should leave its size on the record rather than disappearing:
#:
#: ==========  ===========  ===========  ========  ========  ========
#: row         shipped 10y  own Outlook  ratio     was       now
#: ==========  ===========  ===========  ========  ========  ========
#: 2018        $4,982.4B    $3,846.6B    1.295x    99.7%     53.4%
#: 2020        $4,975.5B    $3,152.6B    1.578x    93.1%     21.8%
#: 2022        $5,006.1B    $4,754.9B    1.053x    49.2%     41.6%
#: 2024        $5,093.9B    $5,093.9B    1.000x    44.5%     44.5%
#: ==========  ===========  ===========  ========  ========  ========
#:
#: The first-year Treasury MTS ratios R3 published (2.218x for FY2019, 1.358x
#: for FY2021, 1.191x for FY2023) were a *diagnostic* and are not the install:
#: deflating a ten-year score by a first-year ratio over-deflates the years
#: already on the February 2024 block, and it deflates toward *actuals* where
#: JCT scored a *projection*. They stay printed by
#: ``scripts/corporate_options_vintage_gap.py`` so they cannot be quoted as the
#: install's outturn.
#:
#: What survives on all four rows is the **marginal-share level**, which is one
#: quantity read four times rather than four findings.
_CORPORATE_MARGINAL_SHARE_LEVEL = [
    "The residual on every edition of this reform is still one number, not "
    "an edition-specific mechanism. After the Outlook-vintage install the "
    "derived path reached about 80.8% of the credit-realized statutory base "
    "(CBO receipts x 4.80133, after the 17.6% profit-shifting offset and the "
    "IRC section 6655 phase). A later pass scaled that path by a "
    "marginal-credit factor calibrated to the mean implied share of two "
    "published rate-only houses that no scorecard row targets - Tax "
    "Foundation 2024 55.1% and PWBM 2024 64.4%, mean 59.7% - taking the +1pp "
    "share from 80.8% to 59.7%. That is 0.7pp from JCT's own 0.590, which is "
    "part of why the held-out rows land close; the factor is a fitted scalar "
    "and is labeled calibrated, not sourced. JCT's own implied "
    "marginal share is 52.6% on the April 2018 baseline, 57.1% on May 2022 "
    "and 55.9% on February 2024 - and 66.1% on the COVID-depressed September "
    "2020 one. Those four rows were held out of the calibration; the leftover "
    "against them is the published houses disagreeing with JCT, not a second "
    "unbooked channel. The factor is not JCT's 0.559 and is not the 0.5785 "
    "that would reproduce Option 64. Form 3800 still cannot identify the "
    "constrained-tax share (SOI's excess-position tables stop at TY2010), so "
    "the factor is not multiplied from those columns. See "
    "planning/memos/CORPORATE_PER_POINT_YIELD.md and "
    "planning/lanes/BET2_corporate_credit_factor.md.",
]

_CORPORATE_COVID_DENOMINATOR = [
    "This row's receipts path is CBO's September 2020 Outlook (publication "
    "56517, Table 1), which is the baseline JCT's estimate was priced against "
    "and is also a COVID outlier: it projects FY2021 corporate receipts at "
    "$122.8B against a Treasury MTS actual of $371.8B. So this row's error is "
    "the module's usual marginal-share level measured against a depressed "
    "denominator, not a more accurate score, and it must not be quoted without "
    "that clause. The correct path is still this one - JCT scored a "
    "projection, not realized receipts.",
]

_THE_2017_LAW_ON_TAX_RETURNS = [
    "The returns leave out people with less than $15,000 of income, which makes the extension "
    "a little cheaper than it would be.",
    "The older minimum tax is smaller on these returns than in CBO's projection, so the split "
    "between the tax rates and the minimum tax is less certain than the total.",
    "Only the lower tax rates change how much income people report. The other parts are scored "
    "without a response.",
]
_WHY_CBO_IS_HIGHER = (
    "No document found so far says why CBO's estimate is higher. The Budget Lab at Yale also works "
    "from tax returns, and its yearly totals for the income-tax parts of the law are within 4% of "
    "the calculator's from 2028 to 2032."
)



def _on_the_incomes_of(when: str) -> str:
    return (
        f"CBO priced this option on its projection of {when}. That projection's tables of "
        "incomes are not on file, so the row takes the incomes of CBO's 2024 projection and "
        "moves each year by the growth that the two have for the economy. Its totals then "
        f"follow {when}, and the way income is spread over people does not."
    )


def _on_the_wages_of(when: str) -> str:
    return (
        f"Wages are the ones CBO projected in {when}, the projection it priced this option "
        "on. The share of them that the tax covers is the one of 2023."
    )



def _split_with_employers(was_over: str) -> str:
    return (
        "Employers and employees each owe half of the increase. Employers take their half out "
        "of pay, and what income and payroll taxes lose on that is the calculator's own "
        "amount, because CBO prints none. Until December 28, 2026 the calculator had "
        f"employees owe all of it, and this row was {was_over} over."
    )



_FLOORS_BEFORE_2021 = (
    "CBO's amounts in the law (publication 53724) and its incomes by bracket start in 2021 "
    "here. For 2019 and 2020 the row takes the ones of 2021 back, the floors with consumer "
    "prices and the incomes with their own growth."
)

_KNOWN_LIMITATIONS_BY_POLICY_ID: dict[str, list[str]] = {
    # ---- Lane R3: the 2018, 2020 and 2022 Options volumes ----------------
    "cbo2019_opt24_corporate_rate_1pp": [
        *_CORPORATE_MULTI_VOLUME_LIMITATIONS,
        *_CORPORATE_MARGINAL_SHARE_LEVEL,
    ],
    "cbo2021_opt19_corporate_rate_1pp": [
        *_CORPORATE_MULTI_VOLUME_LIMITATIONS,
        *_CORPORATE_MARGINAL_SHARE_LEVEL,
        *_CORPORATE_COVID_DENOMINATOR,
    ],
    "cbo2023_opt50_corporate_rate_1pp": [
        *_CORPORATE_MULTI_VOLUME_LIMITATIONS,
        *_CORPORATE_MARGINAL_SHARE_LEVEL,
    ],
    "cbo2019_opt1_all_rates_1pp": [_on_the_incomes_of("April 2018")],
    "cbo2019_opt1_top4_brackets_1pp": [_on_the_incomes_of("April 2018"), _FLOORS_BEFORE_2021],
    "cbo2019_opt1_top2_brackets_1pp": [_on_the_incomes_of("April 2018"), _FLOORS_BEFORE_2021],
    "cbo2019_opt18_hi_payroll_1pp": [
        _split_with_employers("12.2%"),
        _on_the_wages_of("April 2018"),
        "Until December 2026 this row and the ones of 2020 and 2022 ran on the wages CBO "
        "projected in February 2024, after the inflation of 2021 to 2023. They were 20.1%, "
        "33.7% and 12.1% over, and on the wages of their own time 12.2%, 14.5% and 7.8%.",
    ],
    "cbo2019_opt18_hi_payroll_2pp": [
        _split_with_employers("12.3%"),
        _on_the_wages_of("April 2018"),
    ],
    "cbo2023_opt15_new_payroll_1pct": [_on_the_wages_of("May 2022")],
    "cbo2023_opt15_new_payroll_2pct": [_on_the_wages_of("May 2022")],
    "cbo2023_opt13_agi_surtax_1pp_stdded": [_on_the_incomes_of("May 2022")],
    "cbo2023_opt13_agi_surtax_2pp_bracket4": [_on_the_incomes_of("May 2022")],
    "cbo2023_opt13_top4_brackets_2pp": [
        "The same reform as cbo_opt45_top4_brackets_2pp, priced two years "
        "earlier, so the two rows are not independent predictions. The bracket "
        "floors are CBO's own for each year, including the change that the 2017 "
        "law's expiry would have made in 2026.",
        _on_the_incomes_of("May 2022"),
    ],
    "cbo2021_opt15_hi_payroll_1pp": [
        _split_with_employers("14.5%"),
        _on_the_wages_of("September 2020"),
        "The pandemic had lowered that projection. CBO prices this option below its own "
        "2018 edition ($877.5B against $898.3B), though the decade is two years later. On "
        "the wages of each projection the calculator falls as well, from $858.3B to "
        "$850.1B. On the wages of February 2024 it rose.",
    ],
    "cbo2021_opt15_hi_payroll_2pp": [
        _split_with_employers("15.2%"),
        _on_the_wages_of("September 2020"),
    ],
    "cbo2021_opt1_all_rates_1pp": [_on_the_incomes_of("September 2020")],
    "cbo2021_opt1_top4_brackets_1pp": [
        _on_the_incomes_of("September 2020"),
        "The pandemic had lowered that projection. CBO prices this option below its 2018 "
        "edition ($203.3B against $222.9B), though the decade is two years later. The "
        "calculator falls as well, from $237.1B to $216.8B. On the incomes of 2024 alone it "
        "would rise, and this row would be 28.0% over.",
    ],
    "cbo2021_opt1_top2_brackets_1pp": [_on_the_incomes_of("September 2020")],
    "ss_cap_90_pct": [
        "How much pay is above the maximum comes from CBO's projection, as one amount "
        "for each year. The calculator has no earnings records of single workers.",
    ],
    "ss_donut_250k": [
        "How much pay is above the maximum comes from CBO's projection, as one amount "
        "for each year. The calculator has no earnings records of single workers.",
    ],
    "ss_eliminate_cap": [
        "How much pay is above the maximum comes from CBO's projection, as one amount "
        "for each year. The calculator has no earnings records of single workers.",
    ],
    "biden_corporate_28": [
        "Corporate base-shifting, pass-through spillovers, and international interactions are simplified relative to Treasury and JCT models.",
        "The target prices a broader reform than the model builds. Treasury's "
        "FY2025 Green Book chapter (report p. 2) states 'The effective global "
        "intangible low-taxed income (GILTI) rate would increase to 14 percent "
        "under the proposal', and every edition since FY2023 carries that step "
        "inside the corporate-rate row, while the factory scored against it "
        "sets gilti_rate_change=0.0. The GILTI leg is never printed separately "
        "and cannot be differenced across editions, so the reported error "
        "measures a scope mismatch as well as a fit.",
    ],
    "trump_corporate_15": [
        "The target is a published range rather than a point: PWBM's +$595B "
        "and Tax Foundation's +$673.1B for 21% to 15% across all "
        "corporations, both FY2025-2034 conventional, with Tax Foundation's "
        "carried as the anchor. Until 2026-09-05 the target was this model's "
        "own +$1,920B.",
    ],
    "tcja_full_extension": [_WHY_CBO_IS_HIGHER, *_THE_2017_LAW_ON_TAX_RETURNS],
    "tcja_extension_full": [_WHY_CBO_IS_HIGHER, *_THE_2017_LAW_ON_TAX_RETURNS],
    "tcja_no_salt_cap": [
        *_THE_2017_LAW_ON_TAX_RETURNS,
        "What people would deduct without the SALT cap comes from the state and local taxes on "
        "the returns of 2023.",
    ],
    "tcja_rates_only": [
        "The cost of one part of the law depends on the order the parts are counted in, because "
        "they interact. The rates come first, with the older minimum tax still in place.",
        "On these returns the older minimum tax is smaller than in CBO's projection.",
    ],
    "pwbm_39_with_stepup": [
        "Capital-gains timing responses are highly sensitive to step-up basis and lock-in assumptions.",
    ],
    "pwbm_39_no_stepup": [
        "Capital-gains timing responses remain sensitive to realization elasticities and gains-at-death assumptions.",
    ],
    # -- Phase A out-of-sample promotions (uncalibrated Generic path) --------
    # These are large, documented misses. They are kept in the honest tier
    # rather than tuned away; each note states the structural reason.
    "biden_high_income_tax": [
        "Treasury scored a rate level, 39.6 percent on taxable income above "
        "$450,000 joint, $425,000 head of household, $400,000 single and "
        "$225,000 separate, on the law of early 2024. Under that law the 39.6 "
        "percent bracket came back by itself in 2026, so from then on the "
        "proposal reaches only the income between its own floors and that "
        "bracket. The row is priced that way: 2.6 points in the top bracket in "
        "2025 and none there afterwards, and 4.6 to 7.6 points in the brackets "
        "below it (planning/lanes/REVIEW_income_class_split.md section 4).",
        "It raises $178.4B against Treasury's $245.9B. Treasury's yearly figures "
        "(Budget FY2025, Table S-6) show where the gap is. In FY2025-2026 "
        "Treasury books $106.6B, because the proposal reached back to the start "
        "of tax year 2024, and the row books $61.1B, because its first tax year "
        "is 2025. In FY2027-2034 Treasury books $139.3B and the row $117.3B. The "
        "row would have $150.7B there without two things: the alternative "
        "minimum tax of that law takes back $30.5B and people's response $2.9B. "
        "Treasury prints neither.",
        "Until December 2026 the row read 1.3% from its target. A base that was "
        "too small above $400,000 was offsetting a rate change applied in all "
        "ten years.",
    ],
    # -- Four rows that crossed their targets when the base was first grown onto
    # the years being scored (planning/lanes/HSB_h2_base_growth.md sections 3.2
    # and 3.3). Lane R2 then found a document for the first target and withdrew
    # the other three, whose notes are kept as they were.
    "illustrative_1pp_all": [
        "The target is CBO publication 58164, Options for Reducing the Deficit: "
        "2023 to 2032, Volume I, Option 13 alternative 1, 'Raise all tax rates "
        "on ordinary income by 1 percentage point', -$1,081.3B over FY2023-2032 "
        "(report p. 72), 'Data source: Staff of the Joint Committee on "
        "Taxation'. In September 2026 it replaced a rule of thumb of -$960.0B "
        "that is in no JCT publication.",
        "Since December 2026 the row runs on its figure's own years, FY2023-2032, "
        "like the option's other alternatives. Until then it ran on FY2025-2034 and "
        "on the projection of February 2026. Scored that way today it would be 25.8% over.",
        _on_the_incomes_of("May 2022"),
        "In the first seven years the calculator is within 5% of CBO. After that "
        "CBO's amount grows faster. In 2032 the calculator has $118.3B and CBO "
        "$127.9B.",
        "The same reform is in four Options volumes, each with a row of its own "
        "here: -$905.4B over FY2019-2028, -$884.0B over FY2021-2030, -$1,081.3B "
        "over FY2023-2032 and -$1,185.3B over FY2025-2034. They are not four "
        "independent predictions.",
    ],
    "illustrative_top_rate_5pp": [
        "RETIRED in lane R2 (no publication prices a +5pp top rate above "
        "$1,000,000 - not TPC, and not the individual-rate option of any of "
        "the four CBO Options volumes). The row is no longer scored; the "
        "reason is the absence of a document, never the size of the error, "
        "and the searches are in preregistered.py and benchmark_sources.py. "
        "The notes below are kept so the withdrawal does not erase what the "
        "row had recorded.",
        "Illustrative TPC-range target with no source URL, and internally "
        "inconsistent with top_rate_45 from the same source (retired in Phase E "
        "for exactly that reason). Part of this row's error is target error.",
        "A registered regression of the base-growth lane: 7.4% under to 20.2% "
        "over, because the row was under-predicting by less than a decade of "
        "nominal growth is worth.",
        "The record contradicts itself about its own base, and the row is left "
        "where it is because of that. cbo_scores.py says 'TPC scores this on "
        "taxable income that includes the preferential (LTCG/QDIV) portion'; an "
        "earlier version of this note said the surtax is stated on AGI. Neither "
        "can be checked, because the target carries no source URL. AGI_BASE_RULE "
        "moves a row only where its own source says AGI in as many words, so this "
        "one keeps the taxable-income column - and the figure is published rather "
        "than buried: on the AGI column it would score -$991.2B, or 41.6%. A page "
        "reference either way moves it.",
        "A single ETI (0.25) with the standard 0.5 factor erodes a 5pp top-rate "
        "increase by only ~12.5%; published top-rate estimates assume a larger "
        "response at that rate level, which would take this row back down.",
    ],
    "illustrative_500k_2pp": [
        "RETIRED in lane R2 (no publication prices a 2pp rate cut above "
        "$500,000, and CBO's Options volumes are deficit-reduction menus that "
        "contain no rate cut at all). The row is no longer scored; the reason "
        "is the absence of a document, never the size of the error, and the "
        "searches are in preregistered.py and benchmark_sources.py. The notes "
        "below are kept so the withdrawal does not erase what the row had "
        "recorded.",
        "Illustrative TPC-range target with no source URL. A registered "
        "regression of the base-growth lane: 8.9% under to 18.3% over.",
        "The base stays TAXABLE INCOME on the record's own words - 'TPC scores "
        "this on taxable income that includes the preferential (LTCG/QDIV) "
        "portion' - which is a different statement from agi_inclusive_base=True, "
        "and is why AGI_BASE_RULE leaves it. On the AGI column it would score "
        "+$556.6B, or 39.2%. It is also a rate CUT, so the remaining terms point "
        "opposite ways here relative to the raisers in this family.",
    ],
    "medicare_surcharge_2pp": [
        "RETIRED in lane R2 (Treasury's proposal is 1.2pp and prints "
        "$403,790M; -$310.0B is in no Green Book row for it). The row is no "
        "longer scored; the reason is the absence of a document, never the "
        "size of the error, and the searches are in preregistered.py and "
        "benchmark_sources.py. The notes below are kept so the withdrawal "
        "does not erase what the row had recorded.",
        "The largest registered regression of the base-growth lane: 1.5% to 31.8%. "
        "The row was within 1.5% of Treasury's figure with a base held at its 2023 "
        "tax year for a FY2025-2034 window, which means it was carrying an "
        "offsetting over-statement of about the same size - the model prices 2pp on "
        "ALL income above $400,000 where the Green Book's surcharge reaches "
        "investment and wage income through the NIIT/Medicare base, and the "
        "published row is a net of interactions the model does not build. The 1.5% "
        "measured the cancellation, not the fit.",
        "The target is a Green Book row promoted from CBO_SCORE_MAP rather than a "
        "line item transcribed with a page reference, so part of the gap is "
        "provenance. Sizing the base difference needs the surcharge's own statutory "
        "base and is not this lane's.",
        "AGI_BASE_RULE deliberately does NOT move this row to SOI's AGI column, "
        "because its source states a base that is neither SOI column: wages plus "
        "net investment income is not AGI (which also carries proprietors' "
        "income, pensions and IRA distributions, less above-the-line deductions) "
        "and is not taxable income (which is net of the standard or itemized "
        "deduction and of QBI). On the AGI column it would score -$522.2B, or "
        "68.4%, so leaving it is ALSO the lower number, which is why the decision "
        "is recorded here rather than left implicit. What this row needs is the "
        "surcharge's own base, not a choice between two columns that are both "
        "wrong for it.",
    ],
    "warren_ultramillionaire_surtax_3pp": [
        "RETIRED in lane R2 (TPC's AGI-surtax simulation is thirteen tables "
        "and all of them are 10 percent; Warren's own proposal is a wealth "
        "tax). The row is no longer scored; the reason is the absence of a "
        "document, never the size of the error, and the searches are in "
        "preregistered.py and benchmark_sources.py. The notes below are kept "
        "so the withdrawal does not erase what the row had recorded.",
        "The base is now AGI, on the record's own description ('3 percentage "
        "point surtax on AGI above $2 million') and its own note ('the surtax "
        "applies to AGI, which contains the preferential LTCG/QDIV portion'). "
        "SOI publishes both columns and above $2,000,000 the AGI average exceeds "
        "the taxable-income average by 18.6%, so this is a REGISTERED REGRESSION "
        "and the largest single deterioration AGI_BASE_RULE produces: 5.2% to "
        "24.8% over. It is kept at the honest number, because a rule that moved "
        "a row only when the move improved it would not be a reading of the "
        "sources.",
        "Most of what is left is target error. The figure is secondhand - a "
        "TPC-range estimate behind a bare taxpolicycenter.org URL, promoted from "
        "CBO_SCORE_MAP, with no table and no page reference - on a FY2021-2030 "
        "window scored here on FY2025-2034. It is one of the four rule-of-thumb "
        "targets in this tier (planning/lanes/HSB_h2_base_growth.md finding 3), "
        "and whether it is revised, examined-and-left or retired is a target "
        "decision that belongs to the provenance ledger, not to a modeling "
        "lane.",
        "A single ETI (0.25) with the standard 0.5 factor erodes a 3pp surtax at "
        "the very top by 12.5%, and published estimates of a broad-base surtax on "
        "AGI above $2M assume a larger response at that income level, which would "
        "take this row back down. Nothing here was tuned to it.",
    ],
    "top_rate_45": [
        "The uncalibrated path applies a single ETI (0.25) with the standard 0.5 factor, "
        "so an 8pp top-rate increase erodes by only ~12.5%; published top-rate estimates "
        "assume a much larger response at that rate level.",
        "The -$420B target is secondhand (a 'TPC-range' figure with a bare taxpolicycenter.org "
        "URL) and is internally inconsistent with illustrative_top_rate_5pp from the same "
        "source (+5pp above $1M = -$700B), so part of this error is target error.",
    ],
    "biden_capital_gains_39": [
        "The target is Treasury's single row for two changes made together, the "
        "higher rate and the tax on gains at death, so the comparison cannot "
        "show which of the two is off. Nearly all of the model's score comes "
        "from the rate change, because few gains at death exceed the $5,000,000 "
        "that each donor may exclude.",
        "At +19.6 points the response of gains to the rate is evaluated far "
        "along its curve. Taxing gains at death makes waiting less attractive, "
        "which divides the coefficient by the lock-in wedge, so b = 2.27 and the "
        "revenue-maximizing rate is 44.1% against a reform rate of 43.4%. "
        "Treasury's estimate is lower, which points to a stronger response or a "
        "smaller base than the model's. The elasticity is the same published one "
        "for every row and was not set from this target.",
        "The gains are those of people above $1,000,000 in tax year 2023, with "
        "each class of income grown as CBO projected in June 2024. Incomes that "
        "grow faster than the threshold would bring more people above it, and the "
        "base leaves that out. Until December 2026 the gains grew 5.8% a year with "
        "household wealth, and the row was 15.4% over "
        "(planning/lanes/REVIEW_gains_on_cbo_path.md).",
    ],
    "treasury_capgains_39_plus_stepup_elim": [
        "The same two changes as biden_capital_gains_39, with a $1,000,000 "
        "exclusion per donor instead of $5,000,000, against Treasury's FY2022 "
        "row. It is scored on the ten fiscal years that document covers, "
        "FY2022-2031 (planning/memos/FY2022_TARGET_WINDOW.md).",
        "The proposal applies the higher rate from the day of its announcement, "
        "April 28, 2021, so nobody could sell before it. This comparison therefore "
        "leaves out the sales that people make a year early, which the calculator's "
        "own pages count. With them it would be at -$253.7B, 21.2% under. The higher "
        "rate begins in January 2022 here, eight months after Treasury's date.",
        "The yearly paths are close. Treasury books $66.0B in FY2022-2024 and $256.5B "
        "in FY2025-2031, and the model $77.4B and $255.3B.",
        "The gains are those that CBO projected in February 2021, three months "
        "before Treasury's document. They are high in 2022, the first of the ten "
        "years, and fall for the next three. Until "
        "December 2026 they grew 5.8% a year with household wealth, which gave 4% "
        "more gains over the ten years and fewer in the first of them, and the row "
        "was 11.0% under (planning/lanes/REVIEW_gains_on_cbo_path.md).",
        "Treasury's own answer for this row is not stable: $322,485M, $174,488M, "
        "$213,855M and $288,583M in four consecutive Green Books.",
        "The designs of this row and of biden_capital_gains_39 differ mainly in the "
        "exclusion. The model prices that step at less than a third of the "
        "$33.4B between the two published rows, which also cover different "
        "decades (planning/lanes/HSC_h5_decedent_headcount.md section 8). Their "
        "projections differ more: this row has $7,565B of gains above $1,000,000 in "
        "its ten years and the other one $9,874B.",
    ],
    "cbo_opt56_employer_health_income_only": [
        "CBO counts contributions to health savings, flexible spending and health "
        "reimbursement accounts toward the limits (publication 60557, p. 66). The "
        "calculator counts premiums only, which makes its figure smaller.",
        "Employers would shift some pay from coverage into wages, and those wages would "
        "owe payroll tax. CBO describes that and gives no size. The calculator leaves it "
        "out, which makes its figure smaller too.",
        "Workers who would lose job-based coverage and get subsidized insurance instead "
        "are left out, which works the other way. CBO has $12 billion of spending on them.",
        "What the exclusion costs comes from CBO's projection of June 2024, and the part "
        "of it that is income tax from the Treasury's list of November 2024. Premiums grow "
        "5% a year, as CBO projected in September 2023.",
        "Until January 2027 this comparison used a typed-in cost without a year and an "
        "assumed response. The calculator was then 12.8% under CBO.",
    ],
    "cbo2023_opt6_employer_health_income_only": [
        "CBO counts contributions to health savings, flexible spending and health "
        "reimbursement accounts toward the limits. The calculator counts premiums only, "
        "which makes its figure smaller.",
        "Employers would shift some pay from coverage into wages, and those wages would "
        "owe payroll tax. CBO describes that and gives no size. The calculator leaves it "
        "out, which makes its figure smaller too.",
        "What the exclusion costs comes from CBO's projection of June 2022, which also has "
        "premiums growing 5% a year. The part of it that is income tax comes from the "
        "Treasury's list of November 2024, the oldest on file with the rates of 2017 ending "
        "after 2025.",
        "CBO's projection of May 2022 is on file with the CPI-U only. The gap to chained CPI, "
        "which the option names, comes from the projection of February 2024.",
        "Until January 2027 this comparison used a typed-in cost without a year and an "
        "assumed response. The calculator was then 1.3% above CBO, because two errors "
        "offset each other.",
    ],
    "cbo2027_opt40_end_itemized_deductions": [
        "The first score of this option was committed before CBO's amounts were opened. The "
        "calculation has changed since, most of all in January 2027, when gifts to charity were "
        "held to 60% of a person's income, as the law says. Until then it was 3.1% under CBO's.",
        "In fiscal 2027 the calculator has 7% less than CBO, because less of a year's tax "
        "arrives in the year in which the change starts. In every other year it has 9% to 18% "
        "more.",
        "What people deduct grows with their incomes here. CBO projects that it grows faster. "
        "With CBO's amounts of itemized deductions the calculator would have $2,012.4B, 62% "
        "more than CBO's figure for this option.",
        "Homeowners are taken to sell other assets and pay down their loans, which takes 14.5% "
        "off the part on mortgage interest. No response is counted for state and local taxes "
        "or for gifts.",
    ],
    "cbo2027_opt40_itemized_worth_22pct": [
        "The first score of this option was committed before CBO's amounts were opened, and the "
        "calculation has changed since. It is 32% to 39% under CBO's in every year, and no "
        "document was found that explains it.",
        "The limit takes most from people with the highest incomes. What they deduct comes from "
        "the IRS's table for 2023 here and keeps its share of their income.",
        "Other estimates of such limits on today's law are far apart. Penn Wharton has $110.4B "
        "for a limit of 32% and $475.3B for one of 24% over fiscal 2026 to 2035, where the "
        "calculator has $80.6B and $355.5B. Tax Foundation has $169.0B for one of 28% over "
        "calendar 2027 to 2036, where the calculator has $227.7B.",
        "In Penn Wharton's table for the limit of 24% in 2027 the top 5% of incomes pay 94% of the "
        "money. They pay more than nine tenths of it in the calculator too, so the difference lies "
        "in the amount and not in who pays.",
        "What people deduct grows with their incomes here. CBO projects that it grows faster. "
        "With CBO's amounts of itemized deductions the calculator would have $642.4B.",
    ],
    # -- Phase D: enacted-law component replications -------------------------
    # Each row states whether its miss is attributable to the missing
    # budget-authority-to-outlay spend-out model (Phase B's finding), because
    # that is the single question these three cases were added to answer.
    "ssfa_wep_gpo_repeal_outlays": [
        "SpendingPolicy carries one annual level grown at 2%/yr; CBO's own path for "
        "the WEP/GPO repeal grows at about 1.1%/yr after the first full year, so the "
        "model drifts above the published path across the window.",
        "NOT a spend-out miss, and the spend-out model confirms that rather than "
        "closing it: classified 'mandatory_benefit', 99.8% of the authority outlays "
        "inside the window and the residual is unchanged. Benefit payments are "
        "outlaid in the year they are owed, so the whole miss is the growth rate.",
        "The FY2025 retroactive catch-up CBO describes ($25.0B, against a $19.7B "
        "steady state) is outside the level shape entirely; the model neither "
        "reproduces the spike nor is credited with it.",
    ],
    "fra_2023_discretionary_caps": [
        "The run starts from the budget authority that CBO prints for each year, so "
        "the row tests only how fast the money is spent. The calculator lets 54% of a "
        "year's money go out in the same year and 80% by the next. CBO's figures for "
        "2024 imply 57% in the same year.",
        "Until December 2026 the row took the cut of FY2024, $112.3B, and let it grow "
        "by 2% a year, while the law sets a larger cut for FY2025, $135.9B. That left "
        "the row 17.5% under CBO's figure on its own ten years, and 12.2% under on "
        "FY2025-2034, the years it ran on before.",
        "Only the caps component is scored. The bill's -$1.5T headline also bundles "
        "the $45B Toxic Exposures Fund appropriation, student-loan payment "
        "resumption, an IRS rescission and debt service.",
    ],
    "iija_2021_discretionary": [
        "Neither a spend-out, a level-shape nor a window miss since "
        "iija_2021_discretionary.v3. The shape is the source's own authorization "
        "schedule ($163.0B of budget authority in FY2022, then $70.1B, $68.5B, "
        "$68.1B, $66.2B and $2.08B/yr, summing to CBO's stated $446.3B), spent "
        "out on the construction_and_capital profile, and scored on FY2022-2031 "
        "- the decade CBO's own estimate covers and the record's budget_window "
        "has stated since it was entered. It returns +$414.3B against +$415.4B, "
        "0.3%.",
        "What is left is a 4.5% over-statement of the TOTAL netting against the "
        "tail the window still clips, and neither term is behavioral. Outlays "
        "across every year the policy touches are $434.1B, which is the "
        "profile's 0.9727 spend-out sum applied to the full $446.3B of "
        "authority; $19.8B of them fall in FY2032 or later, outside even this "
        "window. The two nearly cancel, so 0.3% is smaller than either term and "
        "should not be read as evidence about the spend-out profile. The honest "
        "statement is that the authority path is CBO's own and the profile "
        "reproduces its total to 4.5%. (Earlier revisions of this note said "
        "$433.2B and 4.3%; the measured total is $434.1B.)",
        "CBO's own table is headed FY2021-2031, eleven fiscal years, and a "
        "ten-year window cannot cover eleven. FY2021 is not a gap: the bill was "
        "signed on 15 November 2021, inside FY2022, and the record's own "
        "budget_window has read FY2022-2031 since it was entered - which is "
        "what FY2022_TARGET_WINDOW_RULE reads, so the window is not a per-case "
        "judgment about which eleventh year to drop.",
        "It needed a WINDOW, not a VINTAGE, and an earlier version of this note "
        "named the wrong blocker. A discretionary SpendingPolicy scores its own "
        "source-stated authority and reads no baseline LEVEL, so the "
        "CBOScore.scoring_window_first_year mechanism PR #126 built for "
        "treasury_capgains_39_plus_stepup_elim scores this bill on FY2022-2031 "
        "with no 2021 vintage in the repository. On the runner's FY2025-2034 "
        "decade v2 read 18.2%, because $92.6B of the path's outlays fall in "
        "FY2022-2024 before that window opens. The number was published in "
        "planning/memos/FY2022_TARGET_WINDOW.md section 6 before the decision "
        "was taken, so that taking it would be a visible choice.",
        "This row does NOT claim a 2021 information set. The outlay profile is "
        "the one fitted on CBO's own donor options (lane L2), and the years "
        "FY2022-2024 are priced with it today rather than forecast in 2021. "
        "What the window fixes is that the ten fiscal years scored are the ten "
        "the target covers.",
        "The superseded rows are kept in preregistered.py: v1 (a level carried "
        "forward at 2%/yr) at +$1,894B / 356% and post-spend-out +$1,621B / "
        "290%, and v2 (the authorization path on the runner's window) at "
        "+$340.0B / 18.2%. Between them the three rows separate the three "
        "defects this case surfaced - the missing spend-out model (L2), the "
        "missing authorization path (v2) and the window (v3).",
    ],
    # -- Phase B: CBO Options for Reducing the Deficit, 2025-2034 -----------
    # Out-of-sample battery. Every miss below is kept and explained; none of
    # these cases had a parameter moved to close its gap.
    "cbo_opt45_all_rates_1pp": [
        "The base is the ordinary income that CBO projected for each tax bracket in "
        "June 2024. The elasticity of taxable income is 0.25 for people in the top "
        "bracket and 0.03 for everybody else.",
        "illustrative_1pp_all scores the same reform against CBO's 2022 volume, "
        "which covers FY2023-2032. CBO's two figures are -$1,185.3B here and "
        "-$1,081.3B there, so the two rows are one reform priced twice.",
        "This row declares bracket 1 of the statutory schedule, whose floor is $0 "
        "in every year. Reading the schedule must therefore leave its score "
        "unchanged, which makes the row a check on the schedule's own arithmetic.",
    ],
    "cbo_opt45_top4_brackets_2pp": [
        "Each year and filing status has CBO's own bracket floor (publication "
        "53724, June 2024 edition), including the change in 2026 that the option "
        "keeps: 'Under both alternatives, the scheduled changes to the underlying "
        "tax brackets and rates would still take effect in 2026'. The change is "
        "not uniform: bracket 4's joint floor falls 3.5% in 2026, its single "
        "floor rises 15.9% and its head-of-household floor rises 65.5%.",
        "The base is the ordinary income that CBO projected for the four brackets in "
        "June 2024. IRS returns only say who is in the top one and responds more.",
    ],
    "cbo_opt46_agi_surtax_1pp_20k": [
        "The base is adjusted gross income, which is what the option taxes: 'a "
        "surtax of 1 percentage point would be imposed on AGI above $20,000 for "
        "single filers and $40,000 for joint filers'. It comes from the IRS's classes "
        "of income for 2023, by filing status. The classes follow CBO's projection of "
        "June 2024, for every kind of income and for the share of the top 1%, 5% and "
        "10% of returns. The thresholds rise with inflation after 2025, as the option "
        "says.",
        "Gains and dividends in the base respond as they do to a change of the rates on "
        "gains, and other income responds with the elasticity of taxable income: "
        "0.25 for people in the top bracket and 0.03 for everybody else. CBO does "
        "not print the response in its own figure.",
    ],
    "cbo_opt46_agi_surtax_2pp_100k": [
        "The base is adjusted gross income by filing status, as for the 1-point "
        "alternative, and the thresholds rise with inflation after 2025.",
        "The model's response is larger than CBO's figure leaves room for. In 2034 "
        "the model taxes $165.5B before any response and loses $21.8B on gains and "
        "$20.0B on other income, and CBO's figure for that year is $133.9B.",
    ],
    "jct2021_bbba_high_income_surcharge": [
        "The published figure includes estates and trusts, which pay from $200,000 "
        "and $500,000. The model has only people.",
        "The Joint Committee's first two years, $40.0B more in fiscal 2022 and "
        "$18.7B less in 2023, show gains that people sell in 2021, before the "
        "surcharge begins. The model has such sales too, and far fewer of them: "
        "$8.9B more and $7.8B less.",
        "The rest is mostly the response, which takes 76% of the amount in the "
        "model. The Joint Committee does not print its own.",
        "The estimate names no projection. The committee's analysis of what the same bill "
        "does to the economy counts from CBO's projection of July 2021, so since December "
        "2026 the row takes the incomes of 2024's projection and moves each year by the "
        "growth that the two have for the economy. That made the gap larger. On 2024's "
        "incomes alone the row was 34.4% under.",
    ],
    "cbo2019_opt2_ltcg_qdiv_2pp": [
        "CBO says that the estimate leaves no time between the consideration of the "
        "change and its start, so nobody can sell early (cbo.gov/budget-options/54788). "
        "This comparison therefore leaves out the sales that people make a year early, "
        "which the calculator counts elsewhere. With them it would be at -$57.6B, "
        "17.2% under.",
        "The gains are those that CBO projected in April 2018. On them CBO's figure "
        "implies a lasting elasticity of 0.71 at a 22% tax rate. The one in use is 0.72, "
        "which is the Treasury's and was not set from this figure "
        "(planning/lanes/REVIEW_gains_on_cbo_path.md).",
    ],
    "cbo2021_opt2_ltcg_qdiv_2pp": [
        "The first two years are 58% of the gap. The model takes sales out of the first "
        "year, because many people sell a year early, and loses $1.3B in FY2021-2022. "
        "CBO gains $7.8B. For the same option in 2018 CBO said that the estimate leaves "
        "no time to sell early. This volume does not say it, so the comparison counts "
        "early sales. Without them it would be at -$68.5B, 8.9% under.",
        "The gains follow CBO's report of September 2020, which prints no amounts of "
        "gains by year. News reports have its $823B for 2021, and the report says that "
        "gains return to their usual share of the economy by 2030. The straight line "
        "between the two is an assumption (planning/lanes/REVIEW_gains_on_cbo_path.md).",
    ],
    "cbo2023_opt37_ltcg_qdiv_2pp": [
        "The first two years are 59% of the gap. The model takes sales out of the first "
        "year, because many people sell a year early, and loses $3.4B in FY2023-2024. "
        "CBO gains $14.4B. For the same option in 2018 CBO said that the estimate leaves "
        "no time to sell early. This volume does not say it, so the comparison counts "
        "early sales. Without them it would be at -$87.2B, 14.6% under.",
        "The rest is the lasting response. On the gains that CBO projected in May 2022, "
        "which this comparison uses, its figure implies an elasticity of 0.66 at a 22% "
        "tax rate if nobody sells early. The model has 0.72, the one that the Treasury "
        "uses.",
        "Until December 2026 the gains grew 5.8% a year with household wealth, and the "
        "row was 16.8% under (planning/lanes/REVIEW_gains_on_cbo_path.md).",
    ],
    "cbo_opt47_ltcg_qdiv_2pp": [
        "The gains and dividends of each class of income go from the IRS's tables "
        "for 2023 to each year as CBO projected them in June 2024, $1,508B in 2025 "
        "and $1,858B in 2034 for all classes. Until December 2026 they grew 5.8% a "
        "year with household wealth. That gave 18% less in 2025, the year that "
        "takes the extra response of the first year, and more from 2029 on, and the "
        "row was 7.9% under (planning/lanes/REVIEW_gains_on_cbo_path.md).",
        "The second year is the gap. In the first year of a higher rate the model "
        "takes realizations down 15.5%, because many people sell a year early, and "
        "55% of that tax year arrives in FY2026. So the model has -$8.8B there, "
        "where CBO has +$8.3B. For FY2025 it has +$5.4B, which is the tax on the "
        "early sales less the first months of that drop, and CBO has +$2.4B. CBO's "
        "path shows no such drop, and its page says nothing about early sales. For "
        "the same option in 2018 CBO said that the estimate leaves no time for them. "
        "Without the extra response of the first year, which is an assumption, the "
        "row would be at -$102.5B, 0.8% under.",
        "The later years are a check on the elasticity. Over FY2028-2034 CBO has "
        "$84.3B and the model $81.2B. CBO's sum implies a semi-log coefficient of "
        "3.20, against the 3.27 used here (an elasticity of 0.72 at a 22% tax rate, "
        "the one the Treasury uses) and JCT's own working 3.1. CBO's amounts grow "
        "by 24% from FY2028 to FY2034, as its gains do. The model's grow by 51%, "
        "because the gains that people put off selling add to later sales.",
        "The +2pp does apply to the 0% bracket ($80.7B, 7.29% of the base), and "
        "that is the option's own design - it raises all three preferential "
        "rates. An earlier note here claimed the opposite and used it to explain "
        "an over-prediction; dropping the bracket moves the row further under, "
        "not closer.",
    ],
    "cbo_opt51_gains_at_death": [
        "The whole score is the death channel: the option changes no rate and "
        "states no per-donor exclusion, so it is the one row that tests the "
        "level of gains transferred at death rather than a design. The $54B "
        "constant an earlier note here described was deleted in Wave 2; the base "
        "is now Poterba & Weisbenner's flow carried as a share of household net "
        "worth and grown with the Financial Accounts stock, $196.2B in 2025.",
        "It under-predicts by 44%. The last eight points came in December 2026: the "
        "tax is due with the last return, in the spring after a death, so a year's "
        "tax arrives in the next fiscal year and the tenth one after the window. "
        "The other 35 were bought back deliberately. Wave 4 registered a regression "
        "from 8.4% when it stopped "
        "taxing charitable bequests and small decedents' housing gains, which no "
        "realization-at-death regime reaches; Wave 7 added a further point by "
        "integrating over a fitted size distribution, which shifts gains toward "
        "estates whose charitable share is 36% rather than 4%; and Wave C added "
        "fifteen more, pre-registered, by correcting the decedent count (below).",
        "The decedent headcount was the coarsest thing left in the channel and "
        "is now a life-table rate: 3.38 million a year against roughly 3.09 "
        "million NCHS deaths, where it was 408,532 from Poterba & Weisbenner's "
        "*dollar* flow of estates over net worth used as a headcount rate. That "
        "took this row 20.3% -> 35.5% and is a registered regression, because "
        "the count and the LEVEL come from the same PW ratio and only the count "
        "was authorized to move: spreading an unchanged $196.2B flow over 8.3 "
        "times as many decedents shrinks the gain each one carries, so the "
        "carve-outs and the statutory rate ladder reach less of it. The level is "
        "the other half of the correction and would move this row back: held "
        "against the module's own death_exit_rate, the flow implies 0.372% of "
        "the accrued-gains stock where the stock's death exit is priced at "
        "2.647%. How much of that factor of 7.1 is PW's inter-spousal exclusion "
        "and how much is the 1998 vintage is unmeasured - "
        "planning/lanes/HSC_h5_decedent_headcount.md SS7.",
        "Grading the death rate by estate size was measured and refused rather "
        "than left unexamined. The wealthy are older, so they die at a HIGHER "
        "rate: the size-graded rate at the top of the wealth distribution is "
        "2.84% against the 2.65% now used, so grading would raise the top count "
        "rather than lower it toward SOI's own return count. Both figures are "
        "emitted as CHECK-ONLY rows by scripts/build_capital_gains_data.py.",
        "No lock-in unwind: constructive realization at death removes the incentive "
        "to hold appreciated assets, which raises lifetime realizations. The module "
        "models that channel only through an elasticity multiplier that a zero rate "
        "change leaves inert.",
    ],
    "cbo_opt61_new_payroll_tax_1pct": [
        "Two fifths of the residual is the first fiscal year alone: the option takes "
        "effect in January 2025, so nine of FY2025's twelve months are inside it and "
        "the model books 0.75 of a year, where CBO's own FY2025 row is 0.48 of its "
        "FY2026 row. The volume's income-tax options run 0.77-0.85 and its other "
        "payroll options 0.29-0.31, so there is no stated convention to read off and "
        "0.75 is the calendar rather than a fitted lag.",
        "The rest is base growth. The model prices covered earnings off CBO's own "
        "February 2024 wage path, which grows 3.9%/yr; the base implied by CBO's "
        "published revenue row grows 3.45%/yr, so the model drifts from +1.4% in "
        "FY2026 to +4.9% in FY2034. Nothing in the option text says why CBO's base "
        "grows more slowly than CBO's wages.",
        "Pay moves into untaxed benefits at an elasticity of 0.25, which is an "
        "assumption, and each dollar that moves loses CBO's own rate on wages for the "
        "year. With 0.40 this row would be 4.0% under.",
    ],
    "cbo_opt61_new_payroll_tax_2pct": [
        "Same base, incidence and shifting response as the 1% alternative, so the "
        "same three residuals apply. The model is very slightly convex in the rate "
        "(the shift grows with it) where CBO's row is very slightly concave, which "
        "is why the two errors differ by half a point rather than not at all.",
    ],
    "cbo_opt73_carbon_tax_25_rising_5pct": [
        "From the second year on, CBO's amounts are 28% to 30% under the tax that the "
        "calculator finds on the emissions that are left. The calculator takes 26% off for "
        "lower income and payroll taxes. CBO also counts what higher prices add to benefits "
        "and to the government's own purchases.",
        "The emissions are CBO's, of November 2024. The energy prices are those of the Energy "
        "Information Administration's outlook of March 2023. I found no document that says "
        "which prices CBO used.",
        "Of a calendar year's tax 78% counts in the same fiscal year, as in two of the Joint "
        "Committee's scores of a tax on coal. CBO's first fiscal year holds less.",
    ],
    "cbo_opt73_carbon_tax_25_rising_2pct": [
        "Same method and inputs as the design that rises by 5% a year above inflation, so the "
        "same reasons apply.",
    ],
    "cbo_opt73_carbon_tax_15_rising_8pct": [
        "Same method and inputs as the design that starts at $25 and rises by 5% a year above "
        "inflation, so the same reasons apply.",
    ],
    "cbo2019_opt35_carbon_tax_25_rising_2pct": [
        "CBO expected in 2018 that taxed emissions would fall by about 4% in the first year and 11% "
        "in the tenth. With the sensitivities of CBO's model of December 2026 they fall by 8% and "
        "16% here. That accounts for more than four fifths of the gap.",
        "Of a calendar year's tax 78% counts in the same fiscal year, as in two of the Joint "
        "Committee's scores of a tax on coal. CBO's first fiscal year holds less.",
    ],
    "cbo2021_opt28_carbon_tax_25_rising_5pct": [
        "From the second year on, CBO's amounts are 26% under the tax that the calculator finds on "
        "the emissions that are left. The calculator takes 23% off for lower income and payroll "
        "taxes.",
        "Of a calendar year's tax 78% counts in the same fiscal year, as in two of the Joint "
        "Committee's scores of a tax on coal. CBO's first fiscal year holds less, and about a "
        "third of the gap is there.",
    ],
    "cbo2023_opt17_carbon_tax_25_rising_5pct": [
        "About as many tons are left as CBO says, 3.9 billion a year on average. CBO's amounts are "
        "34% under the tax on them, and the calculator takes 25% off for lower income and payroll "
        "taxes. CBO's page names nothing else that it takes off.",
        "The emissions and energy prices are those of the Energy Information Administration's "
        "outlook of March 2023, three months younger than CBO's volume. It is the first outlook "
        "with the law of August 2022.",
        "Of a calendar year's tax 78% counts in the same fiscal year, as in two of the Joint "
        "Committee's scores of a tax on coal. CBO's first fiscal year holds less.",
    ],
    "cbo2023_opt17_carbon_tax_25_rising_2pct": [
        "Same method and inputs as the design that rises by 5% a year above inflation, so the "
        "same reasons apply.",
    ],
    "cbo_opt64_corporate_rate_1pp": [
        "Scored in the corporate module's derived mode, so the base is not the "
        "fitted profits aggregate. Since PR #121 it is CBO's own projected "
        "corporate receipts path (publication 59710 Table 1-1) converted to a "
        "statutory base at one ratio measured on completed history - IRS SOI "
        "Table 11's credit-realized TY2022 base over Treasury's actual FY2022 "
        "receipts, 4.80133, which is 1.0083 / 0.21 - and settled on IRC "
        "section 6655's estimated-payment calendar. That base is about a "
        "quarter larger than the fitted one in the window's first year, so "
        "the derived path over-predicts this row by LESS than the fitted path "
        "did once the marginal-credit factor shipped, while the 21%->28% "
        "benchmark (a rate-plus-GILTI row) moved from 4.04% to 29.1%.",
        "The residual is an ESTIMATOR difference and a SCOPE difference, not "
        "the 42% document gap an earlier version of this note claimed. Both "
        "halves are corrected by "
        "`planning/memos/CORPORATE_PER_POINT_YIELD.md`. (1) This option is a "
        "JCT estimate that CBO publishes - every corporate-rate option in "
        "every Options volume carries 'Data source: Staff of the Joint "
        "Committee on Taxation' - so the comparison with Treasury's Green "
        "Book row is JCT against Treasury OTA, not CBO against Treasury. "
        "(2) Treasury's row is not rate-only: since the FY2023 edition it "
        "carries the GILTI effective rate up with the statutory rate, and its "
        "own chapter says so. (3) Per-point dollars are not comparable across "
        "rate levels or scopes anyway; on the implied marginal base "
        "(|total| / step / 10, as a share of the vintage's own average base) "
        "the record is four estimators clustered and one high - Tax "
        "Foundation 55.1%, JCT 55.9%, PWBM 64.4%, Treasury (rate + GILTI) "
        "79.5% - and this model reads 59.7% at +1pp and 56.3% at +7pp, inside "
        "that span at both steps, above Tax Foundation and below PWBM and "
        "Treasury. The 59.7% is calibrated to Tax Foundation and PWBM, the two "
        "rate-only houses no scorecard row targets; JCT's four Options rows "
        "were held out. "
        "There is also NOTHING in the record supporting a per-point yield "
        "that rises with the step: where one estimator prices a big step and "
        "a small one, JCT's 14-point cut from 35% and its 1-point increase "
        "from 21% imply marginal bases of $963.2B and $963.0B.",
        "Option 64 carries NO income-and-payroll-tax offset footnote, though "
        "the facing Option 63 does. An earlier version of this note called "
        "the individual-side interaction 'the largest single unmodeled "
        "channel'; JCT does not apply one here either, so that channel is "
        "refuted as an explanation of this row rather than merely "
        "unmeasured. Two channels that would push the derived score down are "
        "still named and not built, because each needs a number nobody "
        "publishes. Credit CARRYFORWARDS: section 38(c) and section 904(c) "
        "limits rise with the rate, so marginal absorption exceeds the "
        "average ratio the module applies - and CBO's 2018 Option 24, the "
        "only volume with a narrative, names exactly this channel as "
        "included in JCT's estimate ('An increase in the corporate tax rate "
        "would increase corporations' ability to use tax credits ... That use "
        "of credits would reduce revenues'). Lane R5 DID the acquisition the "
        "previous note called for and the stocks exist: IRS Publication 5108 "
        "(TY2022, PDF pp. 164 and 166) prints Form 3800's carryforward into "
        "2022 at $91.16B (Part I line 4) plus $33.31B (Part II line 34), "
        "$124.47B against $72.17B of claims, and SOI's Corporate Foreign Tax "
        "Credit Table 1 prints a $174.44B section 904 limitation - 20.7% of "
        "its own $842.41B of foreign taxable income, so the mechanism is "
        "confirmed on published columns. What is STILL missing is the share "
        "of the base held by taxpayers in the constrained position: SOI's "
        "excess-credit and excess-limitation tables were published for TY2010 "
        "only and the series was discontinued, and the aggregate columns "
        "cannot identify the split (column 19 is limitation less credit by "
        "construction). So the channel is bounded rather than priced - see "
        "`corporate.credit_absorption_bounds` and "
        "`fiscal_model/data_files/corporate/credit_carryforward_stocks.csv`. "
        "The bound is informative: the section 904 channel at its own upper "
        "bound absorbs 28.85% of a marginal pre-credit dollar against the "
        "29.15% the receipts identity already books, so the leftover channel "
        "is section 38(c). That channel is now priced as a calibrated factor "
        "(γ = 0.739 on the credit-realized base, extra absorption 18.5% of "
        "pre-credit tax, between the average GBC claim rate and the 75% cap) "
        "rather than identified from Form 3800, because the constrained-tax "
        "share is still unpublished. CAMT: for a "
        "book-minimum payer a point of regular rate raises nothing until the "
        "regular tax clears the minimum; it began in TY2023, after the last "
        "SOI year on file, and no source publishes the taxable income of "
        "CAMT-liable corporations (Treasury's JY2574 gives ~100 payers and a "
        "2.6% counterfactual effective rate; JCT's 2022 letter to Chairman "
        "Wyden gives 175-200 corporations averaging $8.2B of book income in "
        "2019 - neither is a base).",
        "CBO's own loss-firm haircut was examined by lane R5 and REFUSED. "
        "`business-investment-model/source_code/Create_Tax_Data.prg:32-33` "
        "publishes `dmyrevnfc = 0.85` and `dmyrevx = 0.80`, derived from SOI "
        "2005, and applying 0.85 would take this row to 22.8% - inside that "
        "lane's own pre-registered band. It is not applied because it "
        "multiplies a statutory RATE in a user-cost expression while this "
        "path multiplies a BASE that already nets loss firms: SOI's income "
        "subject to tax is net of a net-operating-loss deduction running "
        "8.7-11.6% of the pre-NOL base against CBO's 12.8%, and CBO itself "
        "DIVIDES by the factor at `:172-175` wherever the other input already "
        "carries it, 'to avoid double-counting'. The pair is also not "
        "financial versus nonfinancial, as this repository's own plan said: "
        "0.80 is 0.85 further reduced by the nonprofit share of "
        "nonresidential investment, and there is no sector split in the "
        "source. `tests/test_corporate_loss_firm_haircut.py` is the gate.",
        "SOI's TY2022 base is inflated by two timing items that reverse - "
        "section 174 R&D capitalization, which began that year, and the "
        "bonus-depreciation phase-down - and the memo sizes it: SOI's income "
        "subject to tax averaged 71.8% of NIPA pre-tax corporate profits over "
        "TY2019-2021 and 79.8% in TY2022, so TY2022's base is 11.1% above "
        "what the prior ratio implies. That is an upper bound, since it "
        "charges the whole ratio move to the timing items; deflating by it "
        "takes this row to about 46%, not to CBO's figure. The module anchors "
        "on the latest published complete report and does not adjust, and an "
        "earlier anchor year would score this row better - which is exactly "
        "why the year is fixed as 'latest published' rather than chosen.",
        "A fourth, smaller item: the module's section 6655 first-year factor "
        "is 0.757, where JCT's options run 0.591-0.732 first-to-second-year "
        "and Treasury's FY2022/FY2023 rows run 0.593/0.601. Treasury's is a "
        "statutory blend the module has no concept of; JCT's is unexplained, "
        "because no volume mentions payment timing anywhere.",
    ],
    "cbo_opt37_international_affairs": [
        "Foreign assistance is classified 'grants_and_procurement', a profile fitted "
        "on defense procurement options this battery does not score. What is left is "
        "the gap between that generic profile and this account's own speed.",
    ],
    "cbo_opt38_national_service": [
        "Same generic grants profile as Option 37. National-service grants spend out "
        "a little slower than the profile implies, so the model still books slightly "
        "more inside the window than CBO does.",
    ],
    "cbo_opt39_pell_eligibility": [
        "Pell spends out faster than the generic grants profile - CBO's own path is "
        "essentially complete in two years - so the model now defers past the window "
        "savings CBO books inside it. Closing this needs an account-level rate "
        "rather than an account-class one.",
        "The target is the discretionary outlay total only; CBO reports a separate "
        "-$9.2B mandatory effect that this shape cannot represent.",
    ],
    "cbo_opt42_nondefense_discretionary": [
        "A broad nondefense reduction scored on one grants profile; the option's "
        "real composition spans several account types with different speeds.",
    ],
    "cbo_opt43_state_local_grants": [
        "What remains is the level, not the lag. The 2026 budget authority "
        "(-$12.0B) is inflated by IIJA advance funding and by the option's "
        "25%-then-50% schedule, so anchoring a constant level on it over-states "
        "every later year; CBO's own path drops to -$9.3B in 2027.",
        "Infrastructure and block grants have the slowest spend-out in the battery "
        "(CBO's 2026 outlay saving is -$0.4B against -$12.0B of authority), which is "
        "why this case gained most from the spend-out model.",
    ],
}


@dataclass
class ValidationResult:
    """
    Result of validating model output against an official score.
    """

    policy_id: str
    policy_name: str

    official_10yr: float
    official_source: str
    model_10yr: float
    model_first_year: float
    difference: float
    percent_difference: float
    direction_match: bool
    accuracy_rating: str
    model_parameters: dict = field(default_factory=dict)
    notes: str = ""
    benchmark_kind: str = "Published benchmark"
    benchmark_date: str | None = None
    benchmark_url: str | None = None
    known_limitations: list[str] = field(default_factory=list)
    #: First and last fiscal year of the run behind :attr:`model_10yr`. The
    #: published estimate has years of its own
    #: (``benchmark_sources.BenchmarkSource.window``), and the two do not always
    #: match, so a page can say so only if the run records its years.
    scored_years: tuple[int, int] | None = None
    #: Whether those are calendar years, as in a few comparisons with a document
    #: that counts them.
    scored_calendar_years: bool = False
    #: Key of the CBO projection that run starts from (:func:`run_edition`).
    scored_edition: str | None = None

    @property
    def is_accurate(self) -> bool:
        """Check if estimate is within acceptable tolerance (20%)."""
        return abs(self.percent_difference) <= 20.0

    @property
    def abs_percent_difference(self) -> float:
        """Return the absolute percent error."""
        return abs(self.percent_difference)

    @property
    def needs_follow_up(self) -> bool:
        """Flag scenarios that need explicit manuscript discussion."""
        return self.abs_percent_difference >= 8.0 or bool(self.known_limitations)

    def get_summary(self) -> str:
        """Get a one-line summary."""
        direction = "✓" if self.direction_match else "✗"
        return (
            f"{self.policy_name}: "
            f"Official ${self.official_10yr:,.0f}B vs "
            f"Model ${self.model_10yr:,.0f}B "
            f"({self.percent_difference:+.1f}%) "
            f"[{self.accuracy_rating}] {direction}"
        )


def _rate_accuracy(percent_diff: float) -> str:
    """Rate the accuracy of an estimate."""
    abs_diff = abs(percent_diff)
    if abs_diff <= 5:
        return "Excellent"
    if abs_diff <= 10:
        return "Good"
    if abs_diff <= 20:
        return "Acceptable"
    return "Poor"


def _infer_benchmark_kind(official_source: str) -> str:
    """What kind of figure the source label names.

    This describes the outside document only. Whether the calculator's own amount
    was set to reach the figure is ``calibrated_to_target``'s to say.
    """
    if official_source == UNPUBLISHED_FIGURE_SOURCE:
        return "Reference figure"
    source = official_source.lower()

    if "user-provided" in source:
        return "User-supplied target"
    if (
        "congressional budget office" in source
        or source.startswith("cbo")
        or "transcribing cbo" in source
    ):
        return "Official budget score"
    if "joint committee on taxation" in source or source.startswith("jct"):
        return "Official budget score"
    if (
        "treasury" in source
        or "office of management and budget" in source
        or "president's budget" in source
    ):
        return "Published administration estimate"
    if "trustees" in source or "social security" in source:
        return "Published actuarial estimate"
    if any(
        name in source
        for name in (
            "tax policy center",
            "penn wharton",
            "pwbm",
            "tax foundation",
            "committee for a responsible federal budget",
            "crfb",
            "yale budget lab",
        )
    ):
        return "Published external estimate"
    if "model" in source or "estimated" in source:
        return "Illustrative target"
    return "Published benchmark"


def _merge_unique_strings(*groups: list[str] | tuple[str, ...]) -> list[str]:
    """Merge string lists while preserving order and removing duplicates."""
    merged: list[str] = []
    for group in groups:
        for value in group:
            cleaned = value.strip()
            if cleaned and cleaned not in merged:
                merged.append(cleaned)
    return merged


def calculate_percent_difference(model_10yr: float, official_10yr: float) -> float:
    """Return the signed percent difference between model and official scores."""
    difference = model_10yr - official_10yr
    if official_10yr != 0:
        return (difference / abs(official_10yr)) * 100
    return 0.0 if model_10yr == 0 else 100.0


def direction_matches(model_10yr: float, official_10yr: float) -> bool:
    """Check whether the model and official score move in the same direction."""
    return (
        (model_10yr > 0 and official_10yr > 0)
        or (model_10yr < 0 and official_10yr < 0)
        or (model_10yr == 0 and official_10yr == 0)
    )


def run_years(result: ScoringResult) -> tuple[int, int]:
    """The first and last fiscal year a run covers."""
    return int(result.years[0]), int(result.years[-1])


def run_edition(result: ScoringResult) -> str:
    """Key of the CBO projection a run starts from.

    The policy's own where it names one: a corporate row from an older *Options*
    volume reads the receipts that volume was priced on. Otherwise the one whose
    incomes the run follows, and otherwise the baseline's.
    """
    baseline = result.baseline
    return result.policy.own_edition() or baseline.incomes_vintage or baseline.baseline_vintage_key


def build_validation_result(
    *,
    policy_id: str,
    policy_name: str,
    official_10yr: float,
    official_source: str,
    model_10yr: float,
    model_first_year: float,
    model_parameters: dict | None = None,
    notes: str = "",
    direction_match: bool | None = None,
    benchmark_kind: str | None = None,
    benchmark_date: str | None = None,
    benchmark_url: str | None = None,
    known_limitations: list[str] | None = None,
    run: ScoringResult | None = None,
) -> ValidationResult:
    """Construct a ValidationResult from shared metrics.

    ``run`` is the scored result behind ``model_10yr``. It says which ten years
    and which CBO projection the comparison was made on.
    """
    difference = model_10yr - official_10yr
    percent_diff = calculate_percent_difference(model_10yr, official_10yr)
    if direction_match is None:
        direction_match = direction_matches(model_10yr, official_10yr)

    merged_limitations = _merge_unique_strings(
        _KNOWN_LIMITATIONS_BY_POLICY_ID.get(policy_id, []),
        known_limitations or [],
    )

    return ValidationResult(
        policy_id=policy_id,
        policy_name=policy_name,
        official_10yr=official_10yr,
        official_source=official_source,
        model_10yr=model_10yr,
        model_first_year=model_first_year,
        difference=difference,
        percent_difference=percent_diff,
        direction_match=direction_match,
        accuracy_rating=_rate_accuracy(percent_diff),
        model_parameters=model_parameters or {},
        notes=notes,
        benchmark_kind=benchmark_kind or _infer_benchmark_kind(official_source),
        benchmark_date=benchmark_date,
        benchmark_url=benchmark_url,
        known_limitations=merged_limitations,
        scored_years=None if run is None else run_years(run),
        scored_calendar_years=run is not None
        and bool(getattr(run.policy, "calendar_years", False)),
        scored_edition=None if run is None else run_edition(run),
    )


def _resolve_vintage(score: CBOScore) -> BaselineVintage | None:
    """The baseline vintage a score record asks to be scored on, if any."""
    if not score.scoring_vintage:
        return None
    try:
        return BaselineVintage(score.scoring_vintage)
    except ValueError:
        return None


def _resolve_window_start(score: CBOScore) -> int:
    """The fiscal year the validation window opens on for this record.

    A record that names ``scoring_window_first_year`` - the first year of the
    window *its own source* published its total over - is scored on that
    decade, so the ten fiscal years scored are the ten the target covers.
    Everything else keeps :data:`DEFAULT_VALIDATION_START_YEAR`.

    A **window** is not a **vintage**. No shape that carries a window today
    reads a baseline level (``CapitalGainsPolicy.estimate_static_revenue_effect``
    opens with ``_ = baseline_revenue``), so this needs no historical baseline
    and does not pretend to supply one: the model still prices those years with
    today's SOI and Financial Accounts anchors. Which window a case carries is a
    pre-registered shape input under
    ``preregistered.FY2022_TARGET_WINDOW_RULE``, never a per-case knob.
    """
    return int(score.scoring_window_first_year or DEFAULT_VALIDATION_START_YEAR)


@on_edition(COMPARISON_EDITION)
def build_scorer_for_vintage(
    vintage: BaselineVintage | None,
    *,
    start_year: int = DEFAULT_VALIDATION_START_YEAR,
    use_real_data: bool = True,
    incomes_vintage: str | None = None,
) -> FiscalPolicyScorer:
    """
    Build a scorer on a specific baseline vintage.

    ``None`` is the projection the comparisons were registered on
    (:data:`fiscal_model.edition.COMPARISON_EDITION`), whatever edition the
    site is on. A record that names one - the CBO Options battery names ``cbo_feb_2024``,
    the vintage its targets were published against - is scored against that
    baseline instead, which removes baseline drift from its error.

    ``incomes_vintage`` is an older projection whose incomes and prices the run follows
    (:mod:`fiscal_model.projections_by_date`). :func:`scorer_for` reads it from a record.
    """
    if vintage is None:
        scorer = FiscalPolicyScorer(start_year=start_year, use_real_data=use_real_data)
    else:
        baseline = CBOBaseline(
            start_year=start_year, use_real_data=use_real_data, vintage=vintage
        ).generate()
        scorer = FiscalPolicyScorer(
            baseline=baseline, start_year=start_year, use_real_data=use_real_data
        )
    if incomes_vintage:
        scorer.baseline.incomes_vintage = incomes_vintage
    return scorer


#: What decides a record's scorer: its baseline, its first year and its incomes.
ScorerKey = tuple[BaselineVintage | None, int, str | None]


def scorer_key(score: CBOScore) -> ScorerKey:
    """Records with the same key can share a scorer."""
    return _resolve_vintage(score), _resolve_window_start(score), score.incomes_vintage


def scorer_for(score: CBOScore) -> FiscalPolicyScorer:
    """The scorer that a record asks for."""
    vintage, start_year, incomes_vintage = scorer_key(score)
    return build_scorer_for_vintage(
        vintage, start_year=start_year, incomes_vintage=incomes_vintage
    )


@on_edition(COMPARISON_EDITION)
def create_policy_from_score(
    score: CBOScore, *, ordinary_income_base: bool | None = None
) -> Policy | PolicyPackage | None:
    """
    Build the policy object a known official score describes.

    One shape returns a :class:`PolicyPackage` instead of a single policy, so
    callers score the answer with :func:`score_built_policy`.

    Dispatch is on the record's *shape* (:func:`validation_shape`), not on a
    single hard-coded ``policy_type``:

    ``ordinary_rate``
        :class:`TaxPolicy` from rate + threshold. ``ordinary_income_base``
        defaults to True (exclude preferential LTCG/QDIV); pass False, or set
        ``score.agi_inclusive_base=True``, for AGI-inclusive surtaxes. Where the
        record's source states its boundary **per filing status**, those amounts
        are carried through as ``threshold_by_filing_status`` and the SOI base
        is split the same four ways, so each return faces its own floor rather
        than the single filer's; statuses the source does not name fall back to
        ``income_threshold`` under :data:`FILING_STATUS_THRESHOLD_RULE`.
    ``rate_level``
        For a source that sets a rate *level* ("to 39.6 percent"): a package of
        one-year :class:`TaxPolicy` changes, one set per tax year, that add up
        to the gap between that level and the statutory rates of the baseline
        law the record names (:mod:`fiscal_model.validation.source_law`,
        ``preregistered.RATE_LEVEL_SHAPE_RULE``). The base, the ordinary-income
        share and the response are the same ones ``ordinary_rate`` uses.
    ``capital_gains``
        :class:`CapitalGainsPolicy` with the **module-default** elasticity set
        (persistent 0.72, and transitory 1.2 on top of it in the first year, both
        at a 22% reference rate) and SOI auto-populated baseline
        realizations and rate. Deliberately *not* the per-case hand-set
        elasticity tuples in ``scenarios.py`` — this path is the uncalibrated
        prediction, so its behavioural parameters are frozen across cases. A
        case whose source says that nobody could sell before the change leaves
        out the first-year part (``preregistered.EARLY_SALES_RULE``). The
        death channel's *design* — whether the family-owned-business deferral
        applies — comes from the record's own document under
        :data:`GREEN_BOOK_DEATH_DESIGN_RULE`.
    ``corporate_rate``
        :class:`CorporateTaxPolicy` in the module's **derived** mode: the rate
        change applied to IRS SOI Table 11's published *income subject to tax*,
        realized at SOI's own after-credits/before-credits ratio, then scaled
        by a marginal-credit factor calibrated to three non-holdout rate-only
        houses, offset by one frozen profit-shifting semi-elasticity and
        settled on IRC section 6655's estimated-payment calendar. Deliberately
        *not* the fitted ``BASELINE_TAXABLE_PROFITS_BILLIONS`` profits
        aggregate, which the module's own comment describes as calibrated to
        reproduce ``biden_corporate_28`` - routing an out-of-sample prediction
        through it would be leakage, which is why the mode is pinned here
        rather than left to the module's ``reported`` app default.
    ``payroll_rate``
        :class:`PayrollTaxPolicy` levying the rate as a **new flat tax on
        covered earnings** - all earnings with no taxable maximum, which CBO
        states is this option's base ("the income subject to the tax would
        match that of the Medicare payroll tax"). The base is CBO's own
        baseline wage path times one covered-earnings ratio measured on
        completed history, not a receipts aggregate divided by a statutory
        rate. Who owes the tax is taken from the source (``employer_share``):
        half of the older Medicare options falls on employers, and employees owe
        the new tax of 2022 and 2024 alone.
    ``spending``
        :class:`SpendingPolicy` from the source-stated annual level, growth,
        phase-in and one-time flag.
    ``tax_expenditure``
        :class:`TaxExpenditurePolicy` in the module's **derived** mode, so the
        score is the module's yearly cost of the expenditure times the share of
        it the reform denies, never the per-benchmark annual a factory fits to a
        target. The cap is read in dollars of the excluded or deducted
        quantity, exactly as the source states it. Routing this shape through
        ``reported`` mode would be leakage, which is why the mode is pinned
        here rather than left to the module's app default. A change to all
        itemized deductions together is
        :class:`~fiscal_model.itemized_deductions.ItemizedDeductionsPolicy`,
        worked out on tax returns.

    Every shape honours ``score.effective_start_year`` - the year the *source*
    says the policy takes effect - so an option that starts in FY2026 is not
    credited with a year of effect the official estimate never scored. Failing
    that it takes :func:`_resolve_window_start`, so a case scored on its own
    published decade starts in that decade's first year rather than being
    truncated at its head.

    Returns ``None`` when the record has no constructible shape.
    """
    shape = validation_shape(score)
    if shape is None:
        return None

    window_start = _resolve_window_start(score)
    start_year = score.effective_start_year or window_start

    if shape == "rate_level":
        from .source_law import build_rate_level_package

        return build_rate_level_package(
            score,
            first_fiscal_year=start_year,
            fiscal_years=window_start + 10 - start_year,
            ordinary_income_base=(
                not score.agi_inclusive_base
                if ordinary_income_base is None
                else ordinary_income_base
            ),
        )

    if shape == "ordinary_rate":
        if ordinary_income_base is None:
            ordinary_income_base = not score.agi_inclusive_base
        # The AGI column only where the record's own source states AGI, and only
        # on the AGI-inclusive base it implies. A caller that FORCES
        # ``ordinary_income_base=True`` - which is what ``cold_holdout.py
        # --ordinary-base`` does to every generic row, in both directions - is
        # asking what the ordinary treatment gives, so it gets the ordinary
        # column too; the alternative is a contradiction TaxPolicy refuses.
        income_measure = (
            INCOME_MEASURE_AGI
            if (agi_base_source_sentence(score) is not None and not ordinary_income_base)
            else INCOME_MEASURE_TAXABLE_INCOME
        )
        # A record whose source calls the boundary a statutory bracket reads
        # the four per-status floors from CBO's own schedule for each scored
        # year, on that record's own vintage. Everything else keeps the
        # threshold it is written with, which is today's behaviour to the cent.
        # See :data:`STATUTORY_BRACKET_SCHEDULE_RULE`.
        statutory_bracket = score.statutory_bracket_index
        threshold_indexation = (
            THRESHOLD_INDEXATION_STATUTORY
            if statutory_bracket is not None
            else DEFAULT_THRESHOLD_INDEXATION
        )
        # A surtax's threshold follows its own source's words, once the row is
        # priced on all income. :data:`SURTAX_THRESHOLD_RULE`.
        if score.surtax_threshold_rule is not None and not ordinary_income_base:
            threshold_indexation = SURTAX_THRESHOLD_INDEXATIONS[score.surtax_threshold_rule]
            if score.surtax_threshold_rule == "statutory_sum":
                statutory_bracket = score.surtax_threshold_bracket
        policy_class, steps = _surtax_class_and_steps(score)
        return policy_class(
            name=f"Validation: {score.name}",
            description=score.description,
            policy_type=PolicyType.INCOME_TAX,
            rate_change=score.rate_change,
            affected_income_threshold=score.income_threshold or 0,
            # Only the amounts the record's own source prints; every other
            # status falls back to the line above. See
            # :data:`FILING_STATUS_THRESHOLD_RULE`. Kept even where the schedule
            # supplies the floors: it remains the fallback if the transcription
            # is missing, and ``income_threshold`` stays the anchor the
            # preferential-income share is measured at.
            threshold_by_filing_status=(
                dict(score.income_threshold_by_filing_status)
                if score.income_threshold_by_filing_status
                else None
            ),
            threshold_indexation=threshold_indexation,
            threshold_bracket_index=statutory_bracket,
            # The vintage the run is scored on, so the law read is the law of
            # that baseline. ``None`` where the record names none, which takes
            # the module's own default - the vintage ``CBOBaseline`` defaults to
            # and therefore the one this run is scored against.
            threshold_schedule_vintage=score.scoring_vintage,
            start_year=start_year,
            duration_years=10,
            ordinary_income_base=ordinary_income_base,
            income_measure=income_measure,
            **steps,
        )

    if shape == "capital_gains":
        return create_capital_gains_policy_from_score(
            score,
            # 0.0 leaves both fields to the SOI auto-population inside
            # CapitalGainsPolicy.estimate_static_revenue_effect().
            baseline_capital_gains_rate=0.0,
            baseline_realizations_billions=0.0,
            eliminate_step_up=score.eliminate_step_up,
            step_up_exemption=score.step_up_exemption,
            defer_family_business_gains=uses_green_book_death_design(score),
            start_year=start_year,
            **({"transitory_elasticity": 0.0} if score.no_early_sales else {}),
        )

    if shape == "corporate_rate":
        from ..corporate import (
            CALIBRATION_RECEIPTS_VINTAGE,
            CORPORATE_VALIDATION_MODE,
            CorporateTaxPolicy,
        )

        return CorporateTaxPolicy(
            name=f"Validation: {score.name}",
            description=score.description,
            policy_type=PolicyType.CORPORATE_TAX,
            rate_change=score.rate_change,
            start_year=start_year,
            duration_years=10,
            # The uncalibrated path must not read a base fitted to another
            # benchmark, and ``BASELINE_TAXABLE_PROFITS_BILLIONS`` is fitted to
            # ``biden_corporate_28`` by its own comment. Derived mode reads IRS
            # SOI's published statutory base instead. Same reasoning, and the
            # same pinning, as the ``tax_expenditure`` shape below.
            mode=CORPORATE_VALIDATION_MODE,
            # The CBO Outlook this record's own *Options* volume was priced
            # against, transcribed onto the record
            # (``planning/lanes/CORP_outlook_vintages.md``). A record that names
            # no edition keeps February 2024, the one it was entered on, so a
            # new CBO baseline does not move an older comparison.
            receipts_vintage=(
                score.corporate_receipts_vintage or CALIBRATION_RECEIPTS_VINTAGE
            ),
        )

    if shape == "payroll_rate":
        from ..payroll import PayrollTaxPolicy, PayrollTaxType

        return PayrollTaxPolicy(
            name=f"Validation: {score.name}",
            description=score.description,
            policy_type=PolicyType.PAYROLL_TAX,
            payroll_tax_type=PayrollTaxType.NEW_EARNINGS_TAX,
            new_payroll_tax_rate=score.rate_change,
            employer_share=score.employer_share,
            # CBO: "This option would take effect in January 2025."
            effective_month=1,
            start_year=start_year,
            duration_years=10,
            # The wages of the projection the estimate rests on.
            cap_schedule_vintage=score.incomes_vintage or score.scoring_vintage,
        )

    if shape == "tariff":
        from ..trade import create_tariff_on_imports

        # The same change on the same years as the page's own comparison gives the
        # same score (lane BT4, first test).
        policy = create_tariff_on_imports(
            float(score.tariff_rate_change or 0.0),
            name=f"Validation: {score.name}",
            description=score.description,
        )
        policy.start_year = start_year
        return policy

    if shape == "carbon_tax":
        from ..carbon_tax import CarbonTaxPolicy

        # CBO's options rise with consumer prices and also cover some other gases.
        return CarbonTaxPolicy(
            name=f"Validation: {score.name}",
            description=score.description,
            carbon_tax_per_ton=float(score.carbon_tax_per_ton or 0.0),
            carbon_tax_growth_rate=float(score.carbon_tax_real_growth or 0.0),
            rises_with_prices=True,
            energy=score.carbon_tax_energy,
            taxes_other_gases=True,
            start_year=start_year,
            duration_years=10,
        )

    if shape == "tax_expenditure" and score.expenditure_key == "itemized_deductions":
        from ..itemized_deductions import ItemizedDeductionsPolicy

        return ItemizedDeductionsPolicy(
            name=f"Validation: {score.name}",
            description=score.description,
            policy_type=PolicyType.TAX_DEDUCTION,
            worth_at_most=score.expenditure_worth_at_most,
            start_year=start_year,
            duration_years=10,
        )

    if shape == "tax_expenditure" and score.employer_health_option:
        from ..employer_health_limit import create_employer_health_limit

        return create_employer_health_limit(
            start_year=start_year, option=score.employer_health_option
        )

    if shape == "tax_expenditure":
        from ..tax_expenditures_core import (
            EXPENDITURE_MODE_DERIVED,
            TAX_EXPENDITURE_DATA_KEYS,
            CapUnit,
            TaxExpenditurePolicy,
        )

        expenditure_type = next(
            (
                kind
                for kind, key in TAX_EXPENDITURE_DATA_KEYS.items()
                if key == score.expenditure_key
            ),
            None,
        )
        if expenditure_type is None:
            return None
        return TaxExpenditurePolicy(
            name=f"Validation: {score.name}",
            description=score.description,
            policy_type=PolicyType.TAX_DEDUCTION,
            expenditure_type=expenditure_type,
            action=score.expenditure_action,
            cap_amount=score.expenditure_cap_amount,
            cap_unit=CapUnit.BASE_DOLLARS,
            caps_by_coverage_tier=(
                dict(score.expenditure_caps_by_tier)
                if score.expenditure_caps_by_tier
                else None
            ),
            # The uncalibrated path must not see a fitted annual, so the
            # constant is left unset and the mode pinned to ``derived``.
            annual_revenue_change_billions=None,
            mode=EXPENDITURE_MODE_DERIVED,
            start_year=start_year,
            duration_years=10,
        )

    # shape == "spending"
    return SpendingPolicy(
        name=f"Validation: {score.name}",
        description=score.description,
        policy_type=_SPENDING_CATEGORY_TO_POLICY_TYPE[score.spending_category],
        annual_spending_change_billions=float(score.annual_amount_billions or 0.0),
        # A source that states a *schedule* rather than a level gets the
        # schedule; the level and its growth rate are then unused. See
        # ``IIJA_AUTHORIZATION_PATH_RULE`` in ``preregistered.py``.
        budget_authority_path=score.annual_authority_path_billions,
        annual_growth_rate=score.annual_growth_rate,
        phase_in_years=score.phase_in_years,
        is_one_time=score.is_one_time,
        category=score.spending_category,
        outlay_account_class=(
            score.outlay_account_class or spending_outlay_class(score.policy_id)
        ),
        start_year=start_year,
        duration_years=10,
    )


def spending_outlay_class(policy_id: str) -> str:
    """Account class governing how fast a spending case's authority outlays.

    Falls back to ``immediate`` for an unmapped case, so a newly added record
    scores exactly as it would have before spend-out existed until somebody
    classifies it deliberately.
    """
    return _SPENDING_OUTLAY_CLASS.get(policy_id, IMMEDIATE)


def create_capital_gains_policy_from_score(
    score: CBOScore,
    *,
    baseline_capital_gains_rate: float,
    baseline_realizations_billions: float,
    persistent_elasticity: float = 0.72,
    transitory_elasticity: float = 1.20,
    use_time_varying: bool = True,
    eliminate_step_up: bool = False,
    step_up_exemption: float | None = None,
    score_gains_at_death: bool = True,
    defer_family_business_gains: bool = False,
    start_year: int = DEFAULT_VALIDATION_START_YEAR,
) -> CapitalGainsPolicy:
    """
    Create a CapitalGainsPolicy from a score entry plus required extra inputs.

    The elasticity defaults here are the module defaults: persistent -0.72, and
    transitory -1.2 on top of it in the first year, at a 22% reference rate,
    stored as the magnitudes 0.72 and 1.20 because the sign lives in the
    ``exp(-b * delta_tau)`` response itself. :class:`CapitalGainsPolicy` says
    where they come from. There is one frozen set: no case supplies its own. A
    comparison whose source rules out sales before the change has a zero for the
    first-year part (``preregistered.EARLY_SALES_RULE``).
    """
    if score.rate_change is None:
        raise ValueError("score.rate_change is required")

    extra: dict = {}
    if step_up_exemption is not None:
        extra["step_up_exemption"] = float(step_up_exemption)

    return CapitalGainsPolicy(
        eliminate_step_up=eliminate_step_up,
        name=f"Validation: {score.name}",
        description=score.description,
        policy_type=PolicyType.CAPITAL_GAINS_TAX,
        rate_change=score.rate_change,
        affected_income_threshold=score.income_threshold or 0,
        start_year=start_year,
        duration_years=10,
        **extra,
        baseline_capital_gains_rate=float(baseline_capital_gains_rate),
        baseline_realizations_billions=float(baseline_realizations_billions),
        persistent_elasticity=float(persistent_elasticity),
        transitory_elasticity=float(transitory_elasticity),
        use_time_varying_elasticity=use_time_varying,
        score_gains_at_death=bool(score_gains_at_death),
        defer_family_business_gains=bool(defer_family_business_gains),
    )


create_capital_gains_example_from_score = create_capital_gains_policy_from_score


@on_edition(COMPARISON_EDITION)
def score_built_policy(
    scorer: FiscalPolicyScorer, built: Policy | PolicyPackage
) -> ScoringResult:
    """Score whatever :func:`create_policy_from_score` returned."""
    if isinstance(built, PolicyPackage):
        return scorer.score_package(built)
    return scorer.score_policy(built)


def _income_reached(policy: TaxPolicy, scorer: FiscalPolicyScorer | None) -> dict:
    """How many taxpayers a rate change reaches, and with how much income.

    The engine has both for each year of a change of the ordinary rates and of a surtax, and
    the report shows the first year of the change. Any other change has them on the policy.
    """
    if scorer is not None and policy.resolve_soi_base_tax_year() is not None:
        first = max(int(scorer.baseline.years[0]), policy.first_taxed_year())
        if policy.changes_ordinary_rates():
            base = scorer.base_of_rate_change(policy, first)
            return {
                "taxpayers_millions": base.returns,
                "income_above_threshold_billions": base.income,
            }
        if policy.is_surtax():
            in_year = scorer.surtax_in_year(policy, first)
            return {
                "taxpayers_millions": in_year.returns_millions,
                "income_above_threshold_billions": in_year.income,
            }
    return {
        "taxpayers_millions": policy.affected_taxpayers_millions,
        "avg_income": policy.avg_taxable_income_in_bracket,
    }


def _model_parameters_for(
    policy: Policy | PolicyPackage, scorer: FiscalPolicyScorer | None = None
) -> dict:
    """Record the parameters that actually drove a shape's score.

    Each shape reports its own drivers. In particular ``CorporateTaxPolicy``
    subclasses ``TaxPolicy`` but ignores the individual bracket fields
    (``affected_income_threshold``, ``affected_taxpayers_millions``,
    ``avg_taxable_income_in_bracket``) — it scores off the corporate revenue
    and profit bases — so reporting those would make the validation output
    look auditable while describing nothing that moved the number.
    """
    from ..carbon_tax import CarbonTaxPolicy
    from ..corporate import CorporateTaxPolicy
    from ..itemized_deductions import ItemizedDeductionsPolicy

    if isinstance(policy, ItemizedDeductionsPolicy):
        return {"worth_at_most": policy.worth_at_most}

    if isinstance(policy, CarbonTaxPolicy):
        return {
            "carbon_tax_per_ton": policy.carbon_tax_per_ton,
            "carbon_tax_growth_rate": policy.carbon_tax_growth_rate,
            "rises_with_prices": policy.rises_with_prices,
            "emissions_and_prices": policy.energy,
            "taxes_other_gases": policy.taxes_other_gases,
        }

    if isinstance(policy, PolicyPackage):
        # A rate level is a list of one-year changes, and no one of them
        # describes the score.
        return {
            "one_year_changes": [
                {
                    "fiscal_year": leg.start_year,
                    "rate_change": leg.rate_change,
                    "threshold_by_filing_status": leg.resolved_filing_status_thresholds(),
                }
                for leg in policy.policies
                if isinstance(leg, TaxPolicy)
            ]
        }

    if isinstance(policy, SpendingPolicy):
        return {
            "annual_spending_change_billions": policy.annual_spending_change_billions,
            "annual_growth_rate": policy.annual_growth_rate,
            "phase_in_years": policy.phase_in_years,
            "is_one_time": policy.is_one_time,
        }

    if isinstance(policy, CorporateTaxPolicy):
        return {
            "rate_change": policy.rate_change,
            "baseline_rate": policy.baseline_rate,
            "corporate_elasticity": policy.corporate_elasticity,
            "baseline_revenue_billions": policy.baseline_revenue_billions,
            "baseline_profits_billions": policy.baseline_profits_billions,
            "include_passthrough_effects": policy.include_passthrough_effects,
        }

    params = {
        "rate_change": policy.rate_change,
        "threshold": policy.affected_income_threshold,
        **_income_reached(policy, scorer),
    }
    resolve_status_thresholds = getattr(policy, "resolved_filing_status_thresholds", None)
    if getattr(policy, "threshold_by_filing_status", None) and resolve_status_thresholds:
        # Reported because the single "threshold" above no longer describes the
        # base once the four statuses face different floors.
        params["threshold_by_filing_status"] = resolve_status_thresholds()
    if isinstance(policy, CapitalGainsPolicy):
        params.update(
            {
                "baseline_rate": policy.baseline_capital_gains_rate,
                "baseline_realizations": policy.baseline_realizations_billions,
                "persistent_elasticity": policy.persistent_elasticity,
                "transitory_elasticity": policy.transitory_elasticity,
                "eliminate_step_up": policy.eliminate_step_up,
            }
        )
    return params


@on_edition(COMPARISON_EDITION)
def validate_policy(
    score: CBOScore,
    scorer: FiscalPolicyScorer | None = None,
) -> ValidationResult | None:
    """
    Validate model output against a known CBO score.

    Args:
        score: The official score to validate against
        scorer: Pre-initialized scorer (creates new one if None)

    Returns:
        ValidationResult or None if policy can't be replicated
    """
    policy = create_policy_from_score(score)
    if policy is None:
        return None
    if (score.budget_window or "").startswith("CY"):
        # The document counts whole tax years (fiscal_model.receipts_timing).
        policy.calendar_years = True

    if scorer is None:
        scorer = scorer_for(score)

    try:
        result = score_built_policy(scorer, policy)
    except Exception as exc:
        return ValidationResult(
            policy_id=score.policy_id,
            policy_name=score.name,
            official_10yr=score.ten_year_cost,
            official_source=score.source.value,
            model_10yr=0.0,
            model_first_year=0.0,
            difference=score.ten_year_cost,
            percent_difference=100.0,
            direction_match=False,
            accuracy_rating="Error",
            notes=f"Model error: {exc!s}",
            benchmark_kind=_infer_benchmark_kind(score.source.value),
            benchmark_date=score.source_date,
            benchmark_url=score.source_url,
            known_limitations=_merge_unique_strings(
                _KNOWN_LIMITATIONS_BY_POLICY_ID.get(score.policy_id, []),
                ["Model execution failed during this validation run."],
            ),
        )

    return build_validation_result(
        policy_id=score.policy_id,
        policy_name=score.name,
        official_10yr=score.ten_year_cost,
        official_source=score.source.value,
        model_10yr=result.total_10_year_cost,
        model_first_year=result.final_deficit_effect[0],
        run=result,
        model_parameters=_model_parameters_for(policy, scorer),
        notes=score.notes or "",
        benchmark_date=score.source_date,
        benchmark_url=score.source_url,
    )


@on_edition(COMPARISON_EDITION)
def validate_all(verbose: bool = True) -> list[ValidationResult]:
    """
    Run validation against all suitable policies in the database.
    """
    targets = get_validation_targets()

    if verbose:
        print(f"\nRunning validation against {len(targets)} policies...")
        print("=" * 70)

    # One scorer per (baseline vintage, window, older projection). Records that
    # name no vintage keep the model's current default baseline (the historical
    # behaviour); records that name one - the CBO Options battery names the Feb
    # 2024 baseline its targets were published against - are scored on it, so
    # baseline drift is not folded into their error. The window is keyed
    # alongside it because a record may name the decade its own source
    # published (:func:`_resolve_window_start`), and a scorer carries its window
    # in the baseline it was built on.
    scorers: dict[ScorerKey, FiscalPolicyScorer] = {}

    results = []
    for score in targets:
        if verbose:
            print(f"\nValidating: {score.name}...")

        key = scorer_key(score)
        if key not in scorers:
            scorers[key] = scorer_for(score)

        result = validate_policy(score, scorer=scorers[key])
        if result:
            results.append(result)
            if verbose:
                print(f"  {result.get_summary()}")

    return results


def run_validation_suite(verbose: bool = True) -> dict:
    """
    Run complete validation suite and return summary statistics.
    """
    results = validate_all(verbose=verbose)

    if not results:
        return {"error": "No policies could be validated"}

    accurate_count = sum(1 for result in results if result.is_accurate)
    direction_match_count = sum(1 for result in results if result.direction_match)
    percent_diffs = [abs(result.percent_difference) for result in results]

    summary = {
        "total_policies": len(results),
        "accurate_count": accurate_count,
        "accuracy_rate": accurate_count / len(results) * 100,
        "direction_match_count": direction_match_count,
        "direction_match_rate": direction_match_count / len(results) * 100,
        "mean_percent_error": np.mean(percent_diffs),
        "median_percent_error": np.median(percent_diffs),
        "max_percent_error": np.max(percent_diffs),
        "min_percent_error": np.min(percent_diffs),
        "ratings": {
            "Excellent": sum(1 for result in results if result.accuracy_rating == "Excellent"),
            "Good": sum(1 for result in results if result.accuracy_rating == "Good"),
            "Acceptable": sum(1 for result in results if result.accuracy_rating == "Acceptable"),
            "Poor": sum(1 for result in results if result.accuracy_rating == "Poor"),
        },
        "results": results,
    }

    if verbose:
        print("\n" + "=" * 70)
        print("VALIDATION SUMMARY")
        print("=" * 70)
        print(f"Policies tested: {summary['total_policies']}")
        print(
            f"Within 20% accuracy: {summary['accurate_count']} "
            f"({summary['accuracy_rate']:.0f}%)"
        )
        print(
            f"Direction match: {summary['direction_match_count']} "
            f"({summary['direction_match_rate']:.0f}%)"
        )
        print(f"Mean error: {summary['mean_percent_error']:.1f}%")
        print(f"Median error: {summary['median_percent_error']:.1f}%")
        print("\nRatings breakdown:")
        for rating, count in summary["ratings"].items():
            print(f"  {rating}: {count}")

    return summary


def quick_validate(
    rate_change: float,
    income_threshold: float,
    expected_10yr: float,
    policy_name: str = "Test Policy",
) -> ValidationResult:
    """
    Quick validation of a specific policy configuration.
    """
    policy = TaxPolicy(
        name=policy_name,
        description=f"{rate_change*100:+.1f}pp rate change for income ≥${income_threshold:,.0f}",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=rate_change,
        affected_income_threshold=income_threshold,
    )

    scorer = FiscalPolicyScorer(start_year=2025, use_real_data=True)
    result = scorer.score_policy(policy, dynamic=False)
    direction_match = True if expected_10yr == 0 else direction_matches(
        result.total_10_year_cost,
        expected_10yr,
    )

    return build_validation_result(
        policy_id="quick_test",
        policy_name=policy_name,
        official_10yr=expected_10yr,
        official_source="User-provided",
        model_10yr=result.total_10_year_cost,
        model_first_year=result.final_deficit_effect[0],
        run=result,
        model_parameters={
            "rate_change": rate_change,
            "threshold": income_threshold,
            **_income_reached(policy, scorer),
        },
        direction_match=direction_match,
        benchmark_kind="User-supplied target",
    )
