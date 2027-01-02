"""
Scenario registries for specialized validation suites.
"""

import functools
from collections.abc import Callable
from dataclasses import replace
from typing import Any, TypedDict

from ..amt import (
    AMT_MODE_CURRENT_LAW,
    AMT_MODE_DERIVED,
    create_extend_tcja_amt_relief,
    create_repeal_corporate_amt,
    create_repeal_individual_amt,
)
from ..buyback_tax import create_buyback_tax_of_the_2025_budget
from ..carbon_tax import CarbonTaxPolicy, create_carbon_tax_50
from ..climate import (
    ClimateEnergyPolicy,
    create_halve_credits_left,
    create_repeal_ev_credits,
    create_repeal_ira_credits,
)
from ..constants import UNPUBLISHED_FIGURE_SOURCE
from ..corporate import (
    create_biden_corporate_rate_only,
    create_republican_corporate_cut,
)
from ..credits import (
    create_biden_ctc_2021,
    create_biden_eitc_childless,
    create_ctc_permanent_extension,
    create_restore_2021_child_credit,
    create_restore_2021_childless_credit,
)
from ..employer_health_limit import create_employer_health_limit
from ..enforcement import (
    CBO_FEB_2024,
    create_budget_2025_irs_funding,
    create_ira_enforcement,
    create_irs_funding_restored,
)
from ..estate import (
    ESTATE_MODE_RECEIPTS,
    create_eliminate_estate_tax,
    create_for_the_99_5_percent_act,
    create_tcja_estate_extension,
)
from ..foreign_income import (
    create_export_deduction_repeal,
    create_foreign_profits_full_rate,
)
from ..international import (
    create_biden_full_international,
    create_biden_gilti_reform,
    create_fdii_repeal,
    create_pillar_two_adoption,
)
from ..keep_your_pay import create_keep_your_pay_act
from ..monthly_child_credit import create_american_family_act_credit
from ..payroll import (
    create_expand_niit,
    create_ss_cap_90_percent,
    create_ss_donut_hole,
    create_ss_eliminate_cap,
)
from ..pharma import (
    create_expand_drug_negotiation,
    create_insulin_cap_all,
    create_negotiation_2022_law,
    create_private_insulin_cap,
    create_reference_pricing,
)
from ..policies import create_gains_at_death_tax
from ..ptc import create_extend_enhanced_ptc, create_repeal_ptc
from ..salt_itemizers import RestOfLaw
from ..social_security.options import (
    create_ss_chained_cpi_cola,
    create_ss_cover_state_local,
)
from ..surtax import create_budget_lab_agi_surtax, create_working_americans_surtax
from ..tax_exemption import create_working_americans_tax_cut
from ..tax_expenditures import (
    SaltCapBaseline,
    create_cap_charitable_deduction,
    create_cap_employer_health_exclusion,
    create_eliminate_mortgage_deduction,
    create_eliminate_salt_deduction,
    create_eliminate_step_up_basis,
    create_repeal_salt_cap,
)
from ..temporary_deductions import create_keep_temporary_deduction
from ..trade import (
    TariffPolicy,
    create_all_imports_2_points,
    create_auto_tariff_25,
    create_end_july_2026_tariffs,
    create_end_metals_tariffs,
    create_end_tariffs_since_2025,
    create_end_vehicle_tariffs,
    create_reciprocal_tariffs,
    create_steel_tariff_25,
    create_trump_china_60,
    create_trump_universal_10,
)


def on_calendar_years(factory: Callable[..., Any]) -> Callable[..., Any]:
    """The policy of ``factory``, counted in whole tax years, as its document counts.

    Tax Foundation says in its Options guide that its ten years are calendar years. Its
    papers on single bills and credits don't say, and come from the same model. Without
    this mark a tax year's money moves to the fiscal years it arrives in
    (:mod:`fiscal_model.receipts_timing`).
    """

    def build(*args: Any, **kwargs: Any) -> Any:
        policy = factory(*args, **kwargs)
        policy.calendar_years = True
        return policy

    return build


def _with_any_number(factory: Callable[..., Any]) -> Callable[..., Any]:
    """The child credit of ``factory``, open to families without a Social Security number."""

    def build(*args: Any, **kwargs: Any) -> Any:
        policy = factory(*args, **kwargs)
        policy.takes_any_number = True
        return policy

    return build


def _starting_in(first_year: int, factory: Callable[..., Any]) -> Callable[..., Any]:
    """The policy of a ``factory`` that takes no first year, begun in ``first_year``."""

    def build(*args: Any, **kwargs: Any) -> Any:
        policy = factory(*args, **kwargs)
        policy.start_year = first_year
        return policy

    return build


#: The three capital-gains benchmarks. Every behavioural field is gone: the
#: three hand-set elasticity/lock-in tuples these scenarios used to carry
#: (3.2/2.8 with lock-in 1.0; 0.8/0.4 with lock-in 5.3; 0.8/0.4 with a 1.5x
#: residual-avoidance multiplier) were each chosen after seeing that case's own
#: target, and the leave-one-out donor matrix showed the 5.3x tuple was the
#: module's answer key. What is left is structural: what the policy *is* - its
#: base, its baseline rate, whether step-up survives, whether the published
#: figure covers the gains-at-death channel at all. The behaviour comes from
#: the one frozen set on ``CapitalGainsPolicy``, whose docstring names its
#: sources (owner Decision 3 of planning/MODELING_IMPROVEMENT.md).
CAPITAL_GAINS_VALIDATION_SCENARIOS = {
    "cbo_2pp_all_brackets": {
        # Withdrawn on 2026-12-28 (cbo_2pp_all_brackets.v1 in target_revisions.py),
        # because the same option is an option check on the IRS's amounts. It keeps
        # the amount and the years it had, so that its gap stays on record.
        "score_id": "cbo_capgains_2pp_all",
        "description": "Two more points on capital gains and dividends (CBO, 2018)",
        "baseline_realizations_billions": 955.0,
        "baseline_capital_gains_rate": 0.15,
        "step_up_at_death": True,
        "eliminate_step_up": False,
        "notes": (
            "CBO's option of December 2018, which is also the option check "
            "`cbo2019_opt2_ltcg_qdiv_2pp`. The response is the one used for every "
            "row on gains."
        ),
        "limitations": [
            "Withdrawn on December 28, 2026, because the option check "
            "`cbo2019_opt2_ltcg_qdiv_2pp` is the same option. That row reads the "
            "IRS's gains by tax rate on CBO's own ten years and gives $68.1B, where "
            "CBO has $69.6B.",
            "This row takes one typed-in amount of gains, $955B a year, taxed at one "
            "rate of 15%, and runs on FY2025-2034. It is 16.9% over CBO's figure.",
        ],
    },
    "pwbm_39_with_stepup": {
        "score_id": "pwbm_capgains_39_with_stepup",
        "description": "39.6% capital gains rate with step-up at death (Penn Wharton)",
        "window_first_year": 2022,
        "incomes_vintage": "cbo_feb_2021",
        "step_up_at_death": True,
        "eliminate_step_up": False,
        "notes": (
            "With step-up, holding until death escapes tax entirely. The "
            "semi-log form puts the revenue-maximizing rate at 1/b = 30.6%, so "
            "43.4% is past the peak and the rate change loses revenue - which "
            "is PWBM's own result, reached here without a lock-in multiplier."
        ),
        "limitations": [
            "Scored on the one elasticity set used for every row (0.72 at a 22% tax "
            "rate). The calculator agrees with Penn Wharton that a "
            "43.4% rate loses revenue while gains escape tax at death, and it shows "
            "a larger loss. Until September 2026 the row carried a 5.3x lock-in "
            "multiplier that had been chosen after seeing this target.",
            "Most of the gap is in the first two years, when people hold back sales "
            "that they can time. In FY2022 and FY2023 the calculator loses $91.6B "
            "and Penn Wharton $22B. In the eight years after that the calculator "
            "loses $19.2B and Penn Wharton about $12B.",
            "The published figure is a small difference between two large amounts. "
            "Over the ten years the higher rate would bring in $1,394B on unchanged "
            "sales, and people's response takes $1,505B away. So a gap of $77.8B is "
            "large in percent of Penn Wharton's $33B.",
            "Gains and dividends above $1 million in the 20% bracket are the IRS's, "
            "$638.6B in 2023. They go to the other years as CBO projected them in "
            "February 2021, two months before Penn Wharton's page. In that projection "
            "2022 has more gains than any of the nine years after it, and 2022 is the "
            "year when people hold back most. The row was 167.5% over with "
            "gains that grew 5.8% a year, as until December 2026. Before that it had a "
            "typed-in $100B a year, ran on FY2025-2034 and was 43.4% under.",
        ],
    },
    "pwbm_39_no_stepup": {
        "score_id": "pwbm_capgains_39_no_stepup",
        "description": "39.6% capital gains rate without step-up (Penn Wharton)",
        "window_first_year": 2022,
        "incomes_vintage": "cbo_feb_2021",
        "step_up_at_death": True,
        "eliminate_step_up": True,
        "step_up_exemption": 0.0,
        # The rate alone. Penn Wharton scores it under a rule that taxes gains at
        # death, and its page doesn't say whether the $113B also counts that tax.
        # A statement about scope, not a behavioural parameter.
        "score_gains_at_death": False,
        "notes": (
            "Without step-up nothing escapes by being held, so people respond "
            "less to the rate. Penn Wharton scores the rate under a rule that "
            "taxes gains at death. Its page doesn't say whether the $113B also "
            "counts that tax, and this row leaves the tax out."
        ),
        "limitations": [
            "Taxing gains at death makes waiting less attractive, and the "
            "calculator divides the elasticity by 1.44 for it. That factor is worked "
            "out from how often gains are realized and how many holders die each "
            "year. Until September 2026 the row carried a 1.5x multiplier that had "
            "been chosen after seeing this target.",
            "PWBM's own estimate embeds threshold timing and business-form "
            "shifting that survive step-up elimination; neither is modeled.",
            "From FY2024 on the calculator raises between $30.9B and $40.2B a year, "
            "and Penn Wharton between $11B and $16B. In the first two years, when "
            "people hold back sales, the calculator loses $33.8B, and Penn Wharton "
            "has a gain of $3B.",
            "Gains and dividends above $1 million in the 20% bracket are the IRS's, "
            "$638.6B in 2023. They go to the other years as CBO projected them in "
            "February 2021, two months before Penn Wharton's page. The row was 144.2% "
            "over with gains that grew 5.8% a year, as until December 2026. Before "
            "that it had a typed-in $100B a year, ran on FY2025-2034 and was 74.6% "
            "under.",
        ],
    },
}


#: Each is scored on the ten fiscal years its figure covers, from
#: ``window_first_year``, and on ``projection``: the one that CBO's figures of May 2024
#: were made on, or the next one where the ten years go past its last year, 2034.
#: Targets: ``target_revisions.tcja_*``.
TCJA_VALIDATION_SCENARIOS = {
    "tcja_full_extension": {
        "description": "Full TCJA extension (individual and estate provisions)",
        "score_id": "tcja_extension_full",
        "projection": "cbo_feb_2024",
        "window_first_year": 2025,
        "extend_all": True,
        "keep_salt_cap": True,
        "expected_10yr": 3423.0,
        "notes": (
            "CBO's rows for the individual provisions ($3,256B) and the estate and gift "
            "exemption ($167B). The $4.6 trillion usually quoted for the law also counts $605B "
            "of interest and $550B of business provisions."
        ),
    },
    "tcja_no_salt_cap": {
        "description": "TCJA extension without SALT cap",
        "score_id": None,
        "projection": "cbo_jan_2025",
        "window_first_year": 2026,
        "extend_all": True,
        "keep_salt_cap": False,
        "expected_10yr": 5100.0,
        "official_source": "Committee for a Responsible Federal Budget",
        "benchmark_date": "2024-08",
        "benchmark_url": (
            "https://www.crfb.org/blogs/salt-cap-expiration-could-be-costly-mistake"
        ),
        "notes": (
            "CRFB prints $5.1 trillion beside $3.9 trillion for the same extension with the cap."
        ),
    },
    "tcja_rates_only": {
        "description": "Extend rate cuts only (no other provisions)",
        "score_id": None,
        "projection": "cbo_feb_2024",
        "window_first_year": 2025,
        "extend_all": False,
        "extend_rates": True,
        "extend_standard_deduction": False,
        "keep_exemption_elimination": False,
        "extend_passthrough": False,
        "extend_ctc": False,
        "extend_estate": False,
        "extend_amt": False,
        "keep_salt_cap": False,
        # CRS R48286 Table 1, "Reduced Individual Tax Rates": $2,158.7B over
        # FY2025-2034 and $821.8B over FY2025-2029, from the JCT estimates
        # behind CBO publication 60114.
        "expected_10yr": 2158.7,
        "notes": "The rate cuts alone, from CRS R48286 Table 1.",
    },
}


# The first three rows are compared with estimates published before the July 2025
# tax law, so they name the CBO receipts edition they have always been scored on,
# February 2024. The two current-law rows read the module's default edition.
CORPORATE_VALIDATION_SCENARIOS = {
    "biden_corporate_28": {
        "description": "Biden Corporate Rate to 28%",
        "score_id": "biden_corporate_28",
        "policy_factory": functools.partial(
            create_biden_corporate_rate_only, receipts_vintage="cbo_feb_2024"
        ),
        "expected_10yr": -1349.9,
        # ``BASELINE_TAXABLE_PROFITS_BILLIONS`` is still fitted so *reported*
        # hits this target. The scorecard and the app score ``derived``. A
        # constant fitted to a quantity the scorecard no longer computes is
        # not a calibration to that target — the same rule that moved
        # ``cap_charitable`` (H7) and ``trump_corporate_15`` (PR #119). No
        # constant was retuned.
        "calibrated_to_target": False,
        "notes": "Core rate increase from 21% to 28% only, without international provisions.",
        "limitations": [
            "Poor, and reclassified rather than retuned: "
            "`BASELINE_TAXABLE_PROFITS_BILLIONS` is fitted so the `reported` "
            "path lands on this target, and the scorecard / app score "
            "`derived`. The credit-factor lane moved derived 4.04% -> 29.08%; "
            "no constant was moved to close it.",
            "The target is a rate-PLUS-GILTI row scored against a rate-only "
            "shape. Treasury's FY2025 Green Book chapter (report p. 2) says "
            "'The effective global intangible low-taxed income (GILTI) rate "
            "would increase to 14 percent under the proposal', and every "
            "edition from FY2023 carries that step, while "
            "`create_biden_corporate_rate_only` sets `gilti_rate_change=0.0`. "
            "The GILTI leg's size is never printed and cannot be recovered by "
            "differencing editions, so the error measures a scope mismatch as "
            "well as a reconstruction. Recorded as `line_item_differs` by the "
            "2026-09-05 provenance pass; no constant was retuned, and the "
            "target did not move because there is nothing to move it to. See "
            "`planning/memos/CORPORATE_PER_POINT_YIELD.md` section 2.",
            "The only rate-only Green Book row is FY2022's, and it is now "
            "carried beside this one as `biden_corporate_28_fy2022` — same "
            "reform, same factory, a per-point yield 36% lower.",
        ],
    },
    # The FY2022 Green Book's corporate row, registered 2026-09-05 as the
    # module's second published corporate benchmark. It was kept out of
    # ``KNOWN_SCORES`` because the Ask assistant answered from every corporate
    # record there with a rate change. Since 2026-12-25 it answers from its own
    # list of scores of today's law (``assistant/benchmarks.py``).
    "biden_corporate_28_fy2022": {
        "description": "Biden Corporate Rate to 28% (FY2022 Green Book)",
        "score_id": None,
        # Treasury's ten years, a tax that rises for years after 2021, and the
        # last projection CBO made before Treasury's book. Until December 2026
        # the row ran on 2025-2034 and on the receipts of February 2024.
        "policy_factory": functools.partial(
            create_biden_corporate_rate_only,
            start_year=2022,
            receipts_vintage="cbo_feb_2021",
        ),
        "window_first_year": 2022,
        "expected_10yr": -857.8,
        "official_source": "U.S. Treasury, Office of Tax Analysis",
        "benchmark_date": "2021-05",
        "benchmark_url": (
            "https://home.treasury.gov/system/files/131/"
            "General-Explanations-FY2022.pdf"
        ),
        # Nothing in `corporate.py` is fitted to this figure, and nothing may
        # be: the module's one fitted constant,
        # BASELINE_TAXABLE_PROFITS_BILLIONS, is fitted to `biden_corporate_28`.
        # This row is a reconstruction, and its whole value is that a fixed
        # base cannot reproduce a 36% difference in per-point yield across two
        # vintages of the same proposal.
        "calibrated_to_target": False,
        "notes": (
            "Treasury FY2022 Green Book, 'Raise the corporate income tax rate "
            "to 28 percent', $857,817M over FY2022-2031 (report p. 104; PDF "
            "p. 110). The only rate-only corporate row any Green Book "
            "prints - the word GILTI does not appear in its two-sentence "
            "Proposal section, and the global minimum tax is a separate "
            "$533,503M row - which makes it the one published corporate "
            "target whose scope matches what this factory builds."
        ),
        "limitations": [
            "Treasury prints the rate alone here, as the calculator scores it. No "
            "constant in the corporate module is fitted to this figure.",
            "The calculator starts from what CBO expected the tax to collect in "
            "February 2021, $3,491B over FY2022-2031. That was CBO's last projection "
            "before Treasury's book of May 2021, and Treasury used the "
            "administration's own, which the book doesn't print. CBO's next one, of "
            "July 2021, is a tenth higher. On it the row would be 15.6% under "
            "instead of 23.8%.",
            "Seven more points on all the profit behind those receipts would bring "
            "in $1,164B. The calculator keeps 56% of it, after tax credits and the "
            "profit that companies would move, a share set from two 2024 estimates "
            "of a 28% rate. Treasury's figure is 74% of it.",
            "Treasury's two figures for this rate imply $1,225.5B a year of taxed "
            "profit behind a point of rate in the book for fiscal 2022 and $1,928.5B "
            "in the one for fiscal 2025, which also raises a tax on foreign profits. "
            "Reading the forecast of the day accounts for most of that difference: "
            "Treasury's second figure is 57% above its first, and the calculator's "
            "46%. See `planning/memos/CORPORATE_PER_POINT_YIELD.md` sections 4 and 7.",
            "Until December 2026 the row ran on FY2025-2034 and on CBO's projection "
            "of February 2024, and it was 11.4% over.",
        ],
    },
    "trump_corporate_15": {
        "description": "Trump Corporate Rate to 15%",
        "score_id": None,
        "policy_factory": functools.partial(
            create_republican_corporate_cut, receipts_vintage="cbo_feb_2024"
        ),
        # Superseded 2026-09-05 by the corporate/PTC provenance lane
        # (``target_revisions.trump_corporate_15.v1`` -> ``.v2``): +$1,920B was
        # this model's own output, and two houses have scored 21% -> 15% for
        # all corporations on this repository's own window. The carried figure
        # is the published range's anchor, Tax Foundation's Table 2
        # conventional estimate; PWBM's $595B is the range's low bound.
        "expected_10yr": 673.1,
        "official_source": (
            "Tax Foundation / Penn Wharton Budget Model"
        ),
        "benchmark_date": "2024-07",
        "benchmark_url": "https://taxfoundation.org/blog/trump-corporate-tax-cut/",
        # Reclassified 2026-09-05 by the offset-sign sweep
        # (``planning/lanes/SWEEP_offset_sign.md``), on the precedent
        # ``readiness.py`` itself cites and that Wave 2 L1 set for
        # ``pwbm_39_with_stepup`` and Wave 3 L8 for the two tariff rows: a
        # constant that reproduced its target only through a defect is not a
        # calibration to that target.
        #
        # ``CorporateTaxPolicy.estimate_behavioral_offset`` returned
        # ``abs(static)`` in ``reported`` mode, so this rate *cut* had 12.5% of
        # its static effect ADDED to the deficit instead of taken off it, and
        # the module's annual level had been chosen so that
        # static x (1 + offset share) landed on +$1,920B. Signing the offset in
        # this PR takes the row 0.1% -> 22.3% (+1,918.0 -> +1,491.8) with no
        # constant retuned, because retuning would re-fit the level to the
        # defect. So the row reports in the unfitted-reconstruction tier, where
        # a documented miss is a finding rather than a calibration regression.
        #
        # That provenance pass has now happened, and the target is published.
        # ``calibrated_to_target`` stays False for the original reason: the
        # module's annual was fitted through the defect, and it was not
        # retuned to the new figure either.
        "calibrated_to_target": False,
        "notes": (
            "Trump 2024 proposal to lower the corporate rate to 15%, scored "
            "against the published range [+$595.0B, +$673.1B] (PWBM Table 1; "
            "Tax Foundation Table 2, the carried anchor), both FY2025-2034 "
            "conventional."
        ),
        "limitations": [
            "A reconstruction: no constant was retuned to this figure. Until "
            "September 2026 the module's response to a rate cut had the wrong sign "
            "and a typed-in amount made up for it, so the row matched an older "
            "target by construction.",
            "The target is a published range. The September 2026 provenance pass "
            "replaced +$1,920B, which was this model's own output, with [+$595.0B, "
            "+$673.1B]: PWBM's 'Lower the corporate income tax rate to 15%' (Table "
            "1, 26 August 2024) and Tax Foundation's Table 2 conventional estimate "
            "(17 July 2024), both for 2025-2034. The figure carried is Tax "
            "Foundation's, because it scores this one change alone, while PWBM's is "
            "a row inside a campaign package.",
            "The scope has matched since 12 December 2026. Until then the scenario "
            "also extended 100% bonus depreciation, which neither published figure "
            "includes (planning/lanes/REVIEW_corporate_15_bonus_depreciation.md).",
            "The value of a point of rate is set on two estimates of a rise to 28% "
            "over the same years: Tax Foundation's $935.8B and Penn Wharton's "
            "$1,093.0B, or $133.7B and $156.1B a point. The two estimates of this cut "
            "come to $112.2B and $99.2B a point.",
            "Published scores disagree on whether a cut and a rise are worth the "
            "same. In Tax Foundation's Options 2.0 a point of cut costs 29% more "
            "than a point of increase yields ($163.2B against $126.6B). In its "
            "Options 3.0 (July 2026) a point of cut costs less ($184.1B against "
            "$201.4B). Here a point is worth the same in both directions before "
            "companies respond, and the response rises with the new rate, so a "
            "point of cut ends up costing about 13% more. See "
            "`planning/memos/CORPORATE_PER_POINT_YIELD.md` sections 4b and 5b.",
        ],
    },
    # The two proposals the app shows, on the law since July 2025
    # (planning/lanes/REVIEW_corporate_receipts.md). Tax Foundation's ten years
    # are calendar years, so both rows count ten full years of tax.
    "corporate_28_current_law": {
        "description": "Raise the corporate rate to 28%",
        "score_id": None,
        "policy_factory": functools.partial(
            create_biden_corporate_rate_only, start_year=2027, same_fiscal_year_share=1.0
        ),
        "window_first_year": 2027,
        "expected_10yr": -1410.0,
        "official_source": "Tax Foundation, Options 3.0, Option 49",
        "benchmark_date": "2026-07",
        "benchmark_url": "https://taxfoundation.org/tax-reform-guide/option/raise-the-corporate-income-tax-rate-to-28/",
        "calibrated_to_target": False,
        "notes": "The federal corporate rate rises from 21% to 28% in 2027, with no other change.",
        "limitations": [
            "How much a point of corporate rate raises is set from two 2024 estimates of a 28% rate, Tax Foundation's and the Penn Wharton Budget Model's, so this comparison is not independent of Tax Foundation's model.",
            "Tax Foundation's own estimate of a 28% rate rose from $935.8B over 2025-2034 (June 2024) to $1,410.0B over 2027-2036 (July 2026). Its guide does not say why, and CBO's projected corporate receipts fell by 6.3% over 2027-2034, the years both estimates cover.",
            "The corporate minimum tax is left out. Fewer companies would owe it at a 28% rate, which would lower the revenue.",
        ],
    },
    "corporate_15_current_law": {
        "description": "Cut the corporate rate to 15%",
        "score_id": None,
        "policy_factory": functools.partial(
            create_republican_corporate_cut, start_year=2027, same_fiscal_year_share=1.0
        ),
        "window_first_year": 2027,
        "expected_10yr": 1104.6,
        "official_source": "Tax Foundation, Options 3.0, Option 48",
        "benchmark_date": "2026-07",
        "benchmark_url": "https://taxfoundation.org/tax-reform-guide/option/lower-the-corporate-income-tax-rate-to-15/",
        "calibrated_to_target": False,
        "notes": "The federal corporate rate falls from 21% to 15% in 2027, with no other change.",
        "limitations": [
            "How much a point of corporate rate is worth is set from two 2024 estimates of a 28% rate, Tax Foundation's and the Penn Wharton Budget Model's. Before companies respond, a cut uses the same amount per point as a rise.",
            "Tax Foundation's own estimate of a 15% rate rose from $673.1B over 2025-2034 (July 2024) to $1,104.6B over 2027-2036 (July 2026). Its guide does not say why, and CBO's projected corporate receipts fell by 6.3% over 2027-2034, the years both estimates cover.",
            "The corporate minimum tax is left out. More companies would owe it at a 15% rate, which would take back part of the cut.",
        ],
    },
}


# ``biden_ctc_2021`` is the only one of these whose amount is typed in. Its -160.0
# a year is the $1,600B target divided by ten, so the row agrees because it was
# told the answer. Owner Decision 5 (plan §6, accepted 2026-09-01) was to say so
# in ``limitations`` rather than delete the row: the note travels with the
# benchmark into ``ScorecardEntry.known_limitations`` and the API payload, so a
# reader who sees the 0.0% also sees why it is not evidence. The leave-one-out
# suite works the same reform out family by family and reads no annual.
#
# The other four are worked out family by family on the survey file, so the gap
# to the published figure is a finding. ``ctc_extension`` and
# ``biden_eitc_childless`` carried their first targets divided by ten until
# 2026-12-24 (``planning/lanes/REVIEW_older_figures.md``).
TAX_CREDIT_VALIDATION_SCENARIOS = {
    "biden_ctc_2021": {
        "description": "Biden 2021 ARP-style CTC (permanent)",
        "policy_factory": _starting_in(2022, create_biden_ctc_2021),
        "expected_10yr": 1600.0,
        "source": "CBO/JCT 2021",
        "notes": "ARP CTC was 1-year ($110B). Permanent would be ~$1.6T over 10 years.",
        "limitations": [
            "TAUTOLOGICAL FITTED ROW (owner Decision 5). The module's annual for "
            "this benchmark is -$160.0B, the carried $1,600B target divided by "
            "exactly ten, so the by-construction error tests x/10 x 10 == x and "
            "nothing else. Read the leave-one-out row instead: run_loo.py derives "
            "this case per unit from the CPS microdata and never touches the "
            "annual. The row is kept rather than deleted so the tautology stays "
            "visible - deleting a benchmark to improve a tier mean is the failure "
            "mode pre-registration exists to forbid.",
            "The $1,600B is CBO's $1,597B (publication 57673, Table 1), rounded. It "
            "measures the credit on the law before P.L. 119-21, in which the 2017 "
            "credit lapsed after 2025, so it is no longer the figure beside the "
            "preset: ctc_2021_current_law is.",
        ],
    },
    "ctc_extension": {
        "description": "Extend current CTC beyond 2025",
        "policy_factory": create_ctc_permanent_extension,
        # The extension starts in 2026, and the published figure opens in 2025.
        "window_start": 2025,
        # Lane REVIEW-source-labels target revision (ctc_extension.v2). Tax
        # Policy Center, "Options to Reform the Child Tax Credit in the 2025
        # Tax Debate" (May 2025), Table 1, "TCJA CTC changes only", $692.8B
        # over FY2025-2034.
        "expected_10yr": 692.8,
        "source": "Tax Policy Center",
        # Lane REVIEW-older-figures: worked out family by family, no typed-in
        # amount.
        "calibrated_to_target": False,
        "notes": "Part of TCJA extension cost. Without extension, CTC reverts to $1,000.",
        "limitations": [
            "Both figures have nothing in FY2025, before the credit would have "
            "lapsed. In FY2026 the calculator has $35.5B and the published table "
            "$38.8B. In the eight years after that the calculator has $75.6B a "
            "year and the table $81.8B on average. On FY2026-2035, the years of "
            "the page, the calculator would come out 3.3% over.",
            "On returns with less than $25,000 of income the survey file has "
            "$12.8B of the credit of 2023, where the IRS has $13.6B.",
            "Everyone who qualifies is counted as claiming the credit, and "
            "nobody changes how much they work because of it.",
            "The $500 credit for other dependents is in neither figure. The "
            "published estimates that include it are higher, such as CBO's "
            "$735.3B (CRS R48286, Table 1).",
            "The credit of 2017 needs a Social Security number for the child, and "
            "the older one did not. The survey does not ask about it, so who has "
            "no number is worked out.",
        ],
    },
    "biden_eitc_childless": {
        "description": "Biden childless EITC expansion",
        # The budget's credit starts with tax year 2024, and its table with fiscal year 2025.
        "policy_factory": create_biden_eitc_childless,
        "window_start": 2025,
        # Wave 4 target revision (biden_eitc_childless.v2). Treasury FY2025
        # Green Book, "Restore and make permanent the American Rescue Plan
        # expansion of the earned income tax credit for workers without
        # qualifying children", $162,553M over FY2025-2034 (report p. 242).
        "expected_10yr": 162.6,
        "source": "Treasury FY2025 Green Book (report p. 242)",
        # Lane REVIEW-older-figures: worked out worker by worker, no typed-in
        # amount.
        "calibrated_to_target": False,
        "notes": "Triple max credit to ~$1,500, expand age range 19-65+.",
        "limitations": [
            "The White House counted 19 million workers and couples who would "
            "gain, by about $800 each. Here 19 million would gain in 2024, by "
            "$846 each.",
            "Full-time students under 24 are left out. The budget restores the "
            "credit of 2021, which left out most students of that age. With them "
            "22 million would gain and the figure would be $201.0B.",
            "For the credit that was paid in 2021 the calculator gives $14.7B, where the "
            "IRS paid $12.4B. One reason is that many people had unemployment pay in 2021, "
            "which lowers this credit. The file has the incomes of 2023.",
            "Everyone who qualifies is counted as claiming the credit, which "
            "makes the figure larger, and nobody changes how much they work "
            "because of it.",
        ],
    },
    "ctc_2021_current_law": {
        "description": "Restore the 2021 child credit, against today's law",
        # 17-year-olds are left out because the published estimate leaves them
        # out, and either number will do for the child and the parents because
        # its appendix says so. The proposal's own page includes 17-year-olds
        # and keeps today's rules on numbers.
        "policy_factory": on_calendar_years(
            _with_any_number(
                functools.partial(
                    create_restore_2021_child_credit, start_year=2027, include_age_17=False
                )
            )
        ),
        "expected_10yr": 553.2,
        "source": "Tax Foundation (4 December 2026), Table 1",
        "benchmark_date": "2026-12",
        "benchmark_url": "https://taxfoundation.org/blog/child-tax-credit-expansion-cost/",
        # Lane REVIEW-todays-law: worked out family by family, nothing fitted.
        "calibrated_to_target": False,
        "notes": (
            "$3,000 a child and $3,600 under six, paid in full and not indexed, "
            "against today's credit, which is $2,300 in 2027 and rises with "
            "prices. Families without a Social Security number could get it, as in "
            "the published estimate. Worked out family by family and year by year; "
            "nothing fitted."
        ),
        "limitations": [
            "In 2026 about 4% of the cost goes to families that file no tax "
            "return today.",
            "Nobody changes how much they work because of the credit, and "
            "everyone who qualifies claims it.",
            "Today's credit needs a Social Security number for the child and for "
            "one parent. The proposal's own page keeps both rules, and with them "
            "the calculator would give $514.7B here.",
            "The same table has four smaller options, which keep today's rules. "
            "Two are within 8%: $196.4B against $205.5B for paying today's credit in full "
            "to every family, and $15.9B against $14.8B for paying it from the "
            "first dollar of earnings. Two are not: $12.6B against $22.7B for "
            "removing the limit on the refundable part, and $32.0B against $42.7B "
            "for that and the first dollar together.",
        ],
    },
    "eitc_childless_2021_indexed": {
        "description": "Bring back the 2021 credit for workers without children",
        "policy_factory": on_calendar_years(
            functools.partial(create_restore_2021_childless_credit, start_year=2027)
        ),
        "expected_10yr": 143.2,
        "source": "Tax Foundation (15 December 2026), Table 1",
        "benchmark_date": "2026-12",
        "benchmark_url": (
            "https://taxfoundation.org/blog/arpa-eitc-expansion-cost-analysis/"
        ),
        # Lane REVIEW-typed-in-pages: worked out family by family, nothing fitted.
        "calibrated_to_target": False,
        "notes": (
            "The 2021 earned income credit for workers without children, with its "
            "amounts raised for prices since 2021. In 2027 the most a worker can "
            "get is $1,883, against $681 today on CBO's projection of February "
            "2026 (the IRS has since set $685). Worked out family by family and "
            "year by year; nothing fitted."
        ),
        "limitations": [
            "The law of 2021 left out students under 24 who study at least half "
            "time. The file says who studies full time, and they are left out. "
            "With them the calculator would give $207.6B. The published page "
            "does not say how it treats them.",
            "Nobody changes how much they work because of the credit, and "
            "everyone who qualifies claims it.",
            "For the credit that was paid in 2021 the calculator gives $14.7B, where the "
            "IRS paid $12.4B. One reason is that many people had unemployment pay in 2021, "
            "which lowers this credit. The file has the incomes of 2023.",
            "The same method gives $93.7B for the cheaper version in the same "
            "table, which keeps the 2021 dollar amounts until 2027. The "
            "published figure is $80.1B.",
            "Treasury has $162.6B for the same credit over fiscal 2025 to 2034, and "
            "the same method gives $170.1B there.",
        ],
    },
    "tpc2026_american_family_act": {
        "description": "Monthly child credit of the American Family Act, H.R. 2763",
        # The document takes the bill to be law since January 2025 and prints fiscal
        # years 2026 to 2035, so the first of them has a full year of payments.
        "policy_factory": functools.partial(create_american_family_act_credit, start_year=2025),
        "window_start": 2026,
        "expected_10yr": 1353.5,
        "source": "Tax Policy Center (17 December 2026), Table 1",
        "benchmark_date": "2026-12",
        "benchmark_url": (
            "https://www.urban.org/sites/default/files/2026-12/Review-of-Child-Tax-Credit-And-"
            "Earned-Income-Tax-Credit-Legislation-in-the-119th-Congress-and-a-Look-Ahead.pdf"
        ),
        # Lane REVIEW-congress-child-credit: the amounts are the bill's, nothing fitted.
        "calibrated_to_target": False,
        "notes": (
            "$300 a month for a child aged 6 to 17, a fifth more under 6 and eight times "
            "as much for the month of birth, raised with prices and paid in full, in place "
            "of today's credit. Worked out family by family and year by year; nothing "
            "fitted."
        ),
        "limitations": [
            "The survey file has $1,330.6B of today's credits for children and other "
            "dependents over the ten years, where CBO projects $1,345.2B. With CBO's amount "
            "the calculator would give $1,463.9B, 8.2% over the estimate.",
            "Today's credit needs a Social Security number for the child and for one parent, "
            "and the bill would need neither. The survey does not ask about it, so who has no "
            "number is worked out.",
            "Nobody changes how much they work because of the credit, and everyone who "
            "qualifies claims it. In 2026 about 3% of the cost goes to families that file no "
            "tax return today, and the brief does not say how many of them the center counts.",
            "The center used its model of March 2025, so its incomes and prices come from an "
            "older projection. The brief does not say how it raises the $300 with prices.",
        ],
    },
}


ESTATE_TAX_VALIDATION_SCENARIOS = {
    "extend_tcja_exemption": {
        "description": "Extend TCJA estate exemption (~$14M)",
        "policy_factory": create_tcja_estate_extension,
        "mode": ESTATE_MODE_RECEIPTS,
        "projection": "cbo_feb_2024",
        # The exemption falls with deaths in 2026, and the published figure opens in 2025.
        "window_start": 2025,
        "expected_10yr": 167.0,
        "source": "CBO",
        # Nothing in this path is set from the published figure.
        "calibrated_to_target": False,
        "notes": (
            "Keeps the 2017 law's exemption, $13.99 million in 2025, instead of half of it "
            "from 2026 on."
        ),
        "limitations": [
            "How much wealth lies between the two exemptions comes from the Tax Policy Center's "
            "counts of taxable estates. They probably have too little between $7 million and "
            "$15 million.",
            "Trusts, gifts made before the change and the exemption that a spouse passes on are "
            "left out.",
        ],
    },
    "biden_estate_reform": {
        "description": "2021 estate tax bill ($3.5M exemption, rates of 45% to 65%)",
        # The id is older than the finding that this is no Biden proposal: no
        # Green Book (FY2022, FY2024 or FY2025) proposes a $3.5M exemption or a
        # 45% rate. The design is the "For the 99.5 Percent Act", and JCT
        # scored that bill.
        "policy_factory": create_for_the_99_5_percent_act,
        # The law of 2021, CBO's receipts under it, and the ten fiscal years
        # from the bill's effective date.
        "mode": ESTATE_MODE_RECEIPTS,
        # Target revision biden_estate_reform.v1 -> .v2: JCT's printed total in
        # place of the round number made from it.
        "expected_10yr": -429.6,
        "source": "JCT letter on the 'For the 99.5 Percent Act' (24 March 2021)",
        "benchmark_date": "2021-03",
        "benchmark_url": (
            "https://www.sanders.senate.gov/wp-content/uploads/"
            "For-the-99.5-Act-JCT-Score.pdf"
        ),
        # Lane REVIEW-todays-law: nothing in this path is fitted to a target.
        "calibrated_to_target": False,
        "notes": (
            "The bill's $3.5M exemption and its rates of 45%, 50% above $10M, "
            "55% above $50M and 65% above $1B, for deaths from 2022, on the law "
            "in force in 2021 and CBO's receipts under it. Scored over "
            "FY2022-2031; nothing fitted."
        ),
        "limitations": [
            "On the record: until 2026-12-23 this row scored -$450.0B against a "
            "-$450B target, because the module's annual amount was that target "
            "over ten. Both went in one lane (planning/lanes/"
            "REVIEW_todays_law.md); the row is a reconstruction scored for the "
            "first time, not a retuning.",
            "JCT's total covers the whole bill, which also ends the step-up for "
            "assets in some trusts, limits valuation discounts, sets a ten-year "
            "minimum term for grantor-retained annuity trusts and changes the "
            "gift and generation-skipping taxes. The calculator scores none of "
            "that, and JCT prints no line for the exemption and the rates "
            "alone. For scale, Treasury put its own package of trust rules at "
            "$83.8B and its valuation rules at $12.2B over FY2025-2034 (CRS "
            "R48183).",
            "The wealth between the two exemptions comes from the Tax Policy "
            "Center's counts of taxable estates for deaths in 2026, scaled back "
            "to each year. The unused exemption a widow or widower can take "
            "over from a spouse is left out.",
            "CBO's receipts are the January 2025 edition's, and June 2024's for "
            "FY2023. JCT used a 2021 baseline.",
        ],
    },
    "eliminate_estate_tax": {
        "description": "Eliminate the estate and gift taxes",
        "policy_factory": create_eliminate_estate_tax,
        "mode": ESTATE_MODE_RECEIPTS,
        # Repeal starts with deaths in 2026 and the tax arrives a year after
        # the death. The row covers the ten years the published figure does.
        "window_start": 2027,
        # H9 target revision (eliminate_estate_tax.v1 -> .v2). Tax Foundation,
        # *Options for Reforming America's Tax Code 3.0* (July 2026), Option
        # 83 "Eliminate the Estate and Gift Tax", printed p. 105: +$407.2B
        # conventional primary deficit over 2027-2036, on the law since
        # P.L. 119-21 ($15M/$30M exemption).
        "expected_10yr": 407.2,
        "source": "Tax Foundation, Options 3.0, Option 83",
        # Lane REVIEW-todays-law: the loss is what CBO projects the taxes will
        # bring in, which is an input and not a score of repeal.
        "calibrated_to_target": False,
        "notes": (
            "The federal government loses what CBO's February 2026 projection "
            "says the estate and gift taxes will bring in, except from people "
            "who died before the repeal."
        ),
        "limitations": [
            "On the record: until 2026-12-23 the module's annual amount was its "
            "own guess, $35.0B a year, and this row read 14.0% under. CBO's "
            "receipts by source replaced it in one lane (planning/lanes/"
            "REVIEW_todays_law.md).",
            "The row mostly compares CBO's projection of the two taxes with Tax "
            "Foundation's estimate, so a small gap says little about the "
            "calculator.",
            "Repeal starts with deaths in 2026 here and in 2027 in the "
            "published estimate. Moving the calculator to 2027 gives $367.5B, "
            "9.7% under.",
            "Ending the gift tax would let families move assets to relatives in "
            "lower income-tax brackets. That loss is left out.",
            "Two agency figures were examined and not adopted: JCT's 2017 rows "
            "bundle repeal with the exemption doubling and the 35% gift rate "
            "(-$171.5B / -$150.7B), and CBO and JCT's 2015 score of repeal "
            "($269B) prices a tax with a $5.43M exemption.",
        ],
    },
}


#: Limitations the Social Security cap rows share.
_PAY_ABOVE_MAXIMUM_LIMITATION = (
    "Base: CBO prints the share of covered earnings below the maximum for each "
    "year, with the self-employed in it. Covered earnings are CBO's wages at "
    "the ratio that Social Security counted in 2023, 1.002."
)
_SPREAD_ABOVE_MAXIMUM_LIMITATION = (
    "SSA's table of 2025 wages says how that pay is spread over the levels "
    "above the maximum. It has no self-employment, so the self-employed are "
    "taken to be spread like wage earners."
)
_SS_OFFSET_LIMITATION = (
    "Offset: employers take their half of the tax out of wages, and pay moves "
    "into untaxed benefits at an elasticity of 0.25. What other taxes lose on "
    "both comes from the tax rates of the people who pay "
    "(planning/lanes/REVIEW_payroll_offset.md). CBO's table note says an "
    "income-and-payroll offset was applied; its size is not printed."
)

PAYROLL_TAX_VALIDATION_SCENARIOS = {
    "ss_cap_90_pct": {
        "description": "SS cap to cover 90% of wages",
        # Priced, as the donut below is, on the cap path of the baseline CBO's
        # December 2024 Options volume was scored on, over FY2025-2034.
        "policy_factory": functools.partial(
            create_ss_cap_90_percent, cap_schedule_vintage="cbo_feb_2024"
        ),
        # Target revision ss_cap_90_pct.v1 -> .v2: the carried -$800B was CBO's
        # 2018 figure ($804.9B over FY2019-2028), rounded.
        "expected_10yr": -727.6,
        "source": "CBO, Options 2025-2034, Option 62 alternative 1",
        # Lane REVIEW-SS-cap: nothing in this path is fitted to a target.
        "calibrated_to_target": False,
        "notes": (
            "Raise the cap to the level that covers 90% of earnings, $305,100 "
            "in 2024 by the Joint Committee on Taxation's estimate, indexed to "
            "average wages. Priced from the pay between each year's CBO taxable "
            "maximum and the new one, net of the module's income-and-payroll "
            "offset rule; nothing fitted."
        ),
        "limitations": [
            "On the record: until 2026-12-23 this row scored -$800.0B against "
            "a -$800B target, because the module's annual (80.0) was that "
            "target over ten. Both went in one lane "
            "(planning/lanes/REVIEW_social_security_cap.md); the row is a "
            "reconstruction scored for the first time, not a retuning.",
            _PAY_ABOVE_MAXIMUM_LIMITATION,
            _SPREAD_ABOVE_MAXIMUM_LIMITATION,
            "On the record: until 2026-12-28 the table alone set the pay above the "
            "maximum, without self-employment and with the spread of 2025 in every "
            "year. This row was 13.0% over then, with less pay to tax "
            "(planning/lanes/REVIEW_pay_above_maximum.md).",
            "The tax is counted when the wages above the maximum are paid, with "
            "pay even over the year: 56% of a year's tax falls in its own fiscal "
            "year. FY2025 is $47.5B against CBO's $22.5B. FY2026 is 18% above "
            "CBO's amount and FY2034 is 41% above it.",
            "The calculator keeps 72% to 75% of the new tax after the offset. On the "
            "same pay CBO's amounts are 62.6% of it in FY2026 and 51.1% in FY2034. "
            "CBO does not say why that share falls.",
            _SS_OFFSET_LIMITATION,
            "On the record: until 2026-12-28 the offset had everybody move pay "
            "into benefits, and this row was 10.5% over. It leaves out the "
            "people above the new maximum now. They owe more than half of the "
            "tax, and their next dollar owes none of it.",
            "CBO nets out the benefits that go with higher taxed earnings, "
            "which were $19.8B of $804.9B in its 2018 volume. The module "
            "leaves them out.",
        ],
    },
    "ss_donut_250k": {
        "description": "SS tax on wages above $250K",
        # Priced on the cap path of the baseline CBO's December 2024 Options
        # volume was scored on (February 2024), on FY2025-2034.
        "policy_factory": functools.partial(
            create_ss_donut_hole, cap_schedule_vintage="cbo_feb_2024"
        ),
        # H9 target revision (ss_donut_250k.v1 -> .v2). The credited source
        # publishes no dollars: OCACT scores provision E2.5 in percent of
        # taxable payroll only, and the "$2.7 trillion over 10 years" traces
        # to a think-tank explainer with no report year, run number or window.
        # CBO, Options for Reducing the Deficit: 2025 to 2034 (pub. 60557),
        # Option 62 alternative 2, "Subject earnings greater than $250,000 to
        # payroll taxes", report p. 73 (PDF p. 79): -$1,426.8B over
        # FY2025-2034, on the stub "Decrease (-) in the deficit". Same design
        # -- CBO's own text says "The current-law taxable maximum would still
        # be used for calculating benefits, so scheduled benefits would not
        # change under this alternative", which is E2.5's "do not provide
        # benefit credit". No constant was retuned.
        "expected_10yr": -1426.8,
        "source": "CBO, Options 2025-2034, Option 62 alternative 2",
        # Lane B3: nothing in the SSA-distribution path is fitted to a target.
        "calibrated_to_target": False,
        "notes": (
            "Donut hole: tax current cap + above $250K. Priced since lane B3 "
            "(2026-11-19) from the pay above $250K, or above each year's CBO "
            "taxable maximum once that is higher, net of the module's "
            "income-and-payroll offset rule; nothing fitted."
        ),
        "limitations": [
            "On the record: from the target revision of 2026-09-11 until "
            "2026-11-19 this row scored -$2,700.0B, 89.2% from CBO, because "
            "the module's annual (270.0) was the superseded untraceable "
            "-$2,700B over ten. That 89.2% was the size of the old target's "
            "error. Lane B3 replaced the annual with a mechanism "
            "(planning/lanes/B3_ss_donut_mechanism.md); the row is a "
            "reconstruction scored for the first time, not a retuning.",
            _PAY_ABOVE_MAXIMUM_LIMITATION,
            _SPREAD_ABOVE_MAXIMUM_LIMITATION,
            "On the record: until 2026-12-28 the table alone set the pay above "
            "$250K, without self-employment and with the spread of 2025 in every "
            "year. This row was 5.9% under then: too little pay to tax hid part of "
            "what CBO takes off (planning/lanes/REVIEW_pay_above_maximum.md).",
            "The tax is counted when the wages above $250K are paid, with pay "
            "even over the year: 58% of a year's tax falls in its own fiscal "
            "year. FY2025 is $68.0B against CBO's $35.7B. FY2026 is 1% below "
            "CBO's amount and FY2034 is 13% above it.",
            "The calculator keeps 57% to 59% of the new tax after the offset. On the "
            "same pay CBO's amounts are 58.6% of it in FY2026 and 50.6% in FY2034. "
            "CBO does not say why that share falls.",
            _SS_OFFSET_LIMITATION,
        ],
    },
    "ss_eliminate_cap": {
        "description": "Eliminate SS wage cap",
        # Priced on the window and the February 2026 cap path of the volume
        # that scores it.
        "policy_factory": functools.partial(
            create_ss_eliminate_cap,
            start_year=2027,
            cap_schedule_vintage="cbo_feb_2026",
        ),
        # Target revision ss_eliminate_cap.v1 -> .v2: the carried -$3,200B is
        # in no Trustees report, and CBO scored elimination for the first time
        # in December 2026.
        "expected_10yr": -1893.3,
        "source": "CBO, Options 2027-2036, Option 49 (no additional benefits)",
        # Lane REVIEW-SS-cap: nothing in this path is fitted to a target.
        "calibrated_to_target": False,
        "notes": (
            "Tax all wages at 12.4%, with benefits still computed on earnings "
            "up to the current-law maximum. Priced from the pay above each "
            "year's CBO taxable maximum, net of the module's income-and-payroll "
            "offset rule; nothing fitted."
        ),
        "limitations": [
            "On the record: until 2026-12-23 this row scored -$3,200.0B "
            "against a -$3,200B target, because the module's annual (320.0) "
            "was that target over ten. Both went in one lane "
            "(planning/lanes/REVIEW_social_security_cap.md); the row is a "
            "reconstruction scored for the first time, not a retuning.",
            _PAY_ABOVE_MAXIMUM_LIMITATION,
            "On the record: until 2026-12-28 SSA's table of 2025 wages alone set the "
            "pay above the maximum, without self-employment and with the spread of "
            "2025 in every year. This row was 6.1% under then: too little pay to tax "
            "hid part of what CBO takes off "
            "(planning/lanes/REVIEW_pay_above_maximum.md).",
            "The tax is counted when the wages above the maximum are paid, with "
            "pay even over the year: 58% of a year's tax falls in its own fiscal "
            "year. FY2027 is $104.1B against CBO's $54.4B. FY2028 is 1% above "
            "CBO's amount and FY2036 is 14% above it.",
            "The calculator keeps 60% of the new tax after the offset. On the same "
            "pay CBO's amounts are 59.5% of it in FY2028 and 52.4% in FY2036. CBO "
            "does not say why that share falls.",
            _SS_OFFSET_LIMITATION,
            "Published scores of this design differ by far more than this "
            "row's gap: the Tax Policy Center puts it at about $2.5 trillion "
            "over 2026-2036 and the Tax Foundation at $3.2 trillion over "
            "2027-2036, against CBO's $1.9 trillion.",
        ],
    },
    "expand_niit": {
        "description": "Expand NIIT to pass-through income",
        # Priced on the window of the volume that scores it.
        "policy_factory": functools.partial(create_expand_niit, start_year=2027),
        # Target revision expand_niit.v1 -> .v2: the carried -$250B was JCT's
        # November 2021 estimate of the House-passed bill, rounded, on the law
        # before July 2025.
        "expected_10yr": -342.2,
        "source": "CBO, Options 2027-2036, Option 56",
        "benchmark_date": "2026-12",
        "benchmark_url": "https://www.cbo.gov/budget-options/63003",
        "notes": (
            "Apply the 3.8% net investment income tax to the profits of people "
            "who work in the S corporation or limited partnership they own, "
            "from January 2027."
        ),
        "limitations": [
            "The calculator repeats CBO's yearly estimate, because it cannot "
            "tell which owners work in their business. So this row is not a "
            "test.",
            "Published estimates of similar designs differ by more than a "
            "third. The Tax Foundation has $469.6 billion over calendar years "
            "2027 to 2036 for all active pass-through income.",
        ],
    },
}


AMT_VALIDATION_SCENARIOS_COMPARE = {
    "extend_tcja_amt": {
        # Target revised 2026-09-02 through
        # ``validation/target_revisions.py`` (extend_tcja_amt.v1 -> .v2).
        # The carried $450B was never traceable to a document and is 3.5%
        # from CRS R48286 Table 1's *five*-year column ($466.2B); the
        # ten-year column for the same row reads $1,357.1B.
        "expected_10yr": 1_357.1,
        "description": "Extend TCJA AMT relief",
        "policy_factory": create_extend_tcja_amt_relief,
        # The extension starts in 2026, and the published figure opens in 2025.
        "window_start": 2025,
        "source": "CRS R48286 Table 1 (transcribing CBO 60114/60271)",
        "benchmark_date": "2025-01",
        "benchmark_url": (
            "https://www.congress.gov/crs_external_products/R/HTML/"
            "R48286.web.html"
        ),
        # Lane REVIEW-older-figures: the module's yearly path on the law before
        # July 2025. Until 2026-12-24 the row ran the $45B a year that had been
        # typed in to reach the $450B it was first compared with.
        "mode": AMT_MODE_DERIVED,
        "calibrated_to_target": False,
        "notes": "Keep higher exemptions instead of sunset to pre-TCJA levels",
        "limitations": [
            "Worked out from the Tax Policy Center's projection of who would "
            "have paid the AMT, and how much, without the extension (T25-0049). "
            "On that projection the tax collects $824.7B from 2026 to 2034, so "
            "extending the relief on its own cannot cost the published "
            "$1,357.1B.",
            "CBO scores the provision inside a full extension of the 2017 law, "
            "where lower regular tax rates push more filers into the AMT. The "
            "calculator scores the higher exemptions on their own. On one set of "
            "tax returns, over the same years, the relief comes to $414.6B on its "
            "own and to $1,219.0B inside the whole law. The difference is larger "
            "than this row's whole gap, because the Tax Policy Center's "
            "projection has more of this tax than those returns have.",
            "The row stays on the relief alone because it is the only test of the "
            "archived page, which is scored that way.",
        ],
    },
    "repeal_individual_amt": {
        "description": "Repeal individual AMT (post-2025)",
        "policy_factory": create_repeal_individual_amt,
        "kwargs": {"start_year": 2026},
        "expected_10yr": 450.0,
        "source": UNPUBLISHED_FIGURE_SOURCE,
        "notes": "Eliminate all individual AMT after TCJA expires",
    },
    "repeal_corporate_amt": {
        "description": "Repeal corporate AMT (CAMT)",
        "policy_factory": functools.partial(create_repeal_corporate_amt, start_year=2022),
        "mode": AMT_MODE_CURRENT_LAW,
        # $222,248 million in the table. It was carried as $220.0B until 2027-01-01
        # (repeal_corporate_amt.v2).
        "expected_10yr": 222.2,
        "source": "Joint Committee on Taxation (JCX-18-22)",
        # Lane REVIEW-last-typed-amounts: what companies reported for 2023, carried along
        # CBO's projection of their profits. Until 2027-01-02 one yearly amount was set
        # so that ten years reached this figure.
        "calibrated_to_target": False,
        "notes": (
            "What companies reported for tax year 2023 (IRS, Table 11), kept at the same share "
            "of their profits in CBO's February 2026 projection. The tax began with 2023, "
            "so fiscal 2022 has none. Nothing fitted."
        ),
        "limitations": [
            "The published figure is what the Joint Committee expected in August 2022, before "
            "anybody had paid the tax. It has $34.7 billion for fiscal 2023. Companies reported "
            "$5.4 billion for tax year 2023.",
            "What a company pays can be taken off its regular tax in later years. The IRS has "
            "not counted such a year yet, and the calculator leaves it out.",
            "Treasury notices have eased the tax since 2022, and the July 2025 law changed "
            "companies' regular tax. Neither is in the calculation.",
        ],
    },
    "amt_repeal_current_law": {
        "description": "Repeal the individual AMT, against today's law",
        "policy_factory": on_calendar_years(create_repeal_individual_amt),
        "kwargs": {"start_year": 2027, "mode": AMT_MODE_CURRENT_LAW},
        "mode": AMT_MODE_CURRENT_LAW,
        "expected_10yr": 271.1,
        "source": "Tax Foundation, Options 3.0, Option 38",
        "benchmark_date": "2026-07",
        "benchmark_url": (
            "https://taxfoundation.org/tax-reform-guide/option/"
            "eliminate-the-individual-alternative-minimum-tax/"
        ),
        # Lane REVIEW-todays-law: the loss is what CBO projects the tax will
        # bring in, which is an input and not a score of repeal.
        "calibrated_to_target": False,
        "notes": (
            "The federal government loses what CBO's February 2026 projection "
            "says the tax will collect, $7.0B in 2027 rising to $8.5B in 2036. "
            "Nothing fitted."
        ),
        "limitations": [
            "The published figure is 3.6 times what CBO expects the tax to "
            "collect over the same ten years ($74.6B). The option's page does "
            "not explain the difference, and no third projection on the law "
            "since July 2025 was found.",
            "Credits and other rules that depend on the AMT are left out.",
        ],
    },
}


PTC_VALIDATION_SCENARIOS_COMPARE = {
    "extend_enhanced_ptc": {
        "description": "Extend enhanced PTCs (ARPA/IRA)",
        "policy_factory": create_extend_enhanced_ptc,
        # Bet 3b target revision (extend_enhanced_ptc.v3). CBO/JCT pub. 61734
        # (18 September 2025): "increasing the deficit by $350 billion from
        # 2026 to 2035". The runner scores from 2026 (the factory's default
        # start year), which is that window; `.v2`'s $335B (pub. 60437) is
        # FY2025-2034. See planning/lanes/BET3b_deduction_list_prices.md.
        "expected_10yr": 350.0,
        "source": "CBO/JCT pub. 61734 (September 2025)",
        "notes": "Restore the enhanced subsidies, which lapsed after 2025",
        "limitations": [
            "The calculator does not work this out. It repeats the amounts that "
            "CBO and JCT print for each year, so this row is not a test.",
            "CBO and JCT assumed that the larger credits would not lapse. They "
            "ended on December 31, 2025, so a law passed later would cost less "
            "at first.",
        ],
    },
    "repeal_ptc": {
        "description": "Repeal premium tax credits",
        "policy_factory": create_repeal_ptc,
        "expected_10yr": -1100.0,
        "source": UNPUBLISHED_FIGURE_SOURCE,
        # Reclassified 2026-09-05 by the offset-sign sweep
        # (``planning/lanes/SWEEP_offset_sign.md``), for the same reason and on
        # the same precedent as ``trump_corporate_15`` above.
        #
        # ``PremiumTaxCreditPolicy.estimate_behavioral_offset`` returned the
        # NEGATION of the contract, so a repeal booked 10% more saving than its
        # own static effect (``adverse_selection_factor`` stayed at its 0.1
        # default here - ``create_repeal_ptc`` zeroes ``coverage_elasticity``
        # and not this one), and the module's annual level had been chosen so
        # that static x 1.10 landed on -$1,100B. Signing the offset takes the
        # row 0.3% -> 18.5% (-1,096.2 -> -896.9) with no constant retuned.
        #
        # It rates Acceptable rather than Poor today, so it is not what trips
        # strict readiness - but it is 1.5pp from Poor, and a Poor row in the
        # fitted tier is a *hard* readiness failure rather than a warning. The
        # classification follows the finding, not the rating.
        #
        # The -$1,100B target is untraceable ``secondhand`` (it read "CBO
        # estimate" until 2026-12-24, with no publication) and is one of the twelve rows on
        # ``MODELING_IMPROVEMENT.md`` section 6.2 item 5. PR #122 identified its
        # most likely origin - CBO/JCT pub. 51298's June 2024 baseline
        # projection of the credit - and declined to adopt it, because a
        # projection of what a credit costs is not a score of repealing it.
        #
        # Lane W7 (2026-09-06) then closed the *shape* half, which is what
        # section 6.2 item 31 had been carrying: the module's static effect is
        # now the vintage's own annual credit path rather than a fitted 83.0,
        # and its behavioural offset is CBO's own published net-to-gross for a
        # section 36B change. The row moved 18.5% -> 29.6% and no constant was
        # retuned - see ``planning/lanes/W7_ptc_repeal_shape.md``.
        #
        # Lane HSD/H11 (2026-09-11) then replaced that single transferred ratio
        # with the composition CBO itemises, priced against this repeal's own
        # coverage change: 29.6% -> 23.6%, again with no constant retuned. See
        # ``planning/lanes/HSD_h11_ptc_coverage.md`` and the limitations below.
        "calibrated_to_target": False,
        "notes": "Eliminate all ACA subsidies - major coverage loss",
        "limitations": [
            "Reclassified rather than retuned: the PTC module's behavioral "
            "offset carried the opposite sign to the static effect, so this "
            "repeal booked 10% more saving than it statically raises, and the "
            "fitted annual was compensating for that. The sign was corrected "
            "2026-09-05 and the row moved 0.3% -> 18.5%; no constant was moved "
            "to close it.",
            "The -$1,100B target is an untraceable secondhand figure ('CBO "
            "estimate', no publication) on the section 6.2 item 5 list, so the "
            "residual is not a measurement against a document. The provenance "
            "pass that was queued here has since run (PR #122) and traced its "
            "likely origin to CBO/JCT pub. 51298's June 2024 baseline "
            "projection ($966B outlays + $176B revenue reductions = $1,142B "
            "over FY2025-2034), then recorded the verdict against adopting it "
            "in EXAMINED_NOT_REVISED: a baseline projection is not a repeal "
            "score. The target therefore stays, and stays unsourced.",
            "VINTAGE AND WINDOW, not model error, are most of what is left. "
            "Since lane W7 (2026-09-06) the score removes the baseline "
            "vintage's own credit path, and the app's vintage is CBO's "
            "February 2026 baseline, in which the ARPA/IRA enhancement has "
            "already lapsed: the credit's two legs are $959B over FY2026-2035 "
            "against $1,143B over FY2025-2034 on the June 2024 vintage the "
            "target came from. Scored on that vintage and window with no "
            "coverage response the same mechanism returns $1,143B, 0.09% from "
            "pub. 51298's own figure - which is the demonstration that the "
            "target is a baseline projection rather than a validation of the "
            "model.",
            "The coverage response is now PRICED CHANNEL BY CHANNEL rather "
            "than transferred as one ratio (lane HSD/H11, 2026-09-11, "
            "`planning/lanes/HSD_h11_ptc_coverage.md`), and the row moved "
            "29.6% -> 23.6% with no constant retuned. Pub. 60437's own "
            "itemization is divided by the coverage movement each line is a "
            "response to - $2,971.43 per person-year of employment-based "
            "coverage ($101B of compensation shifting plus $3B of employer "
            "penalties over a 3.5M decline), $4,200 per Medicaid/CHIP "
            "person-year, $57.97 per marketplace person-year for the Basic "
            "Health Program, section 1332 waivers and other outlays, and $0 "
            "for someone who becomes uninsured - and applied to the scored "
            "vintage's OWN subsidized marketplace enrollment from pub. 51298 "
            "Table 1 (11.06M a year over FY2026-2035, against 19.0M of "
            "uncited constant before). Handed 60437's own coverage vector the "
            "rates return its own $79B, which is the identity test. The "
            "resulting share is 12.32%, not 19.28%, and the whole of the "
            "difference is one line of arithmetic: the offsets scale with "
            "PEOPLE and the gross with DOLLARS, and a repeal's average "
            "enrollee holds an $8,671 credit where the extension's marginal "
            "enrollee holds the $5,370 pub. 60437 Table 3 prints.",
            "WHAT IS STILL TRANSFERRED is the destination split and the "
            "channel rates, because no CBO or JCT score of ending the credits on "
            "their own was found (searched by PR #122, again by lane H9, again here - pub. "
            "61734 publishes outlays, revenues and the net for the same "
            "extension on the app's own window and NO channel itemization, so "
            "the share cannot even be recomputed on FY2026-2035). Two things "
            "are known about which way the transfer errs and NEITHER is "
            "acted on, because both move the row toward the -$1,100B this "
            "repository refuses as a baseline projection. (1) Pub. 60437 "
            "Table 3 puts 3.5M of the 6.9M marginal enrollees above 400% FPL "
            "and the employment-based decline at 3.5M, and report p. 6 says "
            "that decline affects people with higher incomes - so on a vintage "
            "where the enhancement has lapsed and eligibility is capped at "
            "400% FPL, the band CBO's largest channel lives in is absent from "
            "the population a repeal reaches. Zeroing that channel gives "
            "-$996.3B, 9.4% from the target. It is not zeroed: 'most' does not "
            "license a zero and 26 U.S.C. 36B(c)(2)(C) bars only an "
            "AFFORDABLE offer. (2) A repeal also pushes people INTO Medicaid "
            "for a reason the extension has no mirror of, which CBO prices "
            "nowhere. (3) Separately, 42 U.S.C. 18051(d)(3) ties Basic Health "
            "Program funding to 95% of the credit, so a repeal ZEROES it "
            "rather than reversing 60437's +$17B - an unpriced additional "
            "saving. Sensitivity on the aggregate: the letter's footnote 4 "
            "gives $325B excluding TCJA interactions, an offsetting share of "
            "21.7% rather than 19.3%.",
        ],
    },
}


class SaltScoringBasis(TypedDict):
    """What one SALT comparison is measured on, taken from the document it is set beside."""

    #: The cap before the change: a ``SaltCapBaseline`` value.
    baseline: str
    #: CBO's edition of projected incomes and returns, by this repository's name for it.
    incomes: str
    #: The rest of the income tax: a ``salt_itemizers.RestOfLaw`` value.
    rest_of_law: str
    #: The first of the ten tax years.
    first_year: int
    #: The document, and the words in it that say so.
    document: str


#: Which **baseline SALT cap path** each SALT benchmark's own document was
#: scored on — the shape input, declared here before anything reads it.
#:
#: Why this table exists rather than a ``target_revisions.py`` row. The Tier 1
#: manifest has a rule for a shape input that moves while the target stands
#: still: a new row with ``superseded_by`` and the old one kept
#: (``iija_2021_discretionary.v2``, ``treasury_capgains_39_plus_stepup_elim.v2``).
#: The Tier 2 ledger has no such place, and its own fifth invariant forbids
#: borrowing one — ``target_revision_problems()`` fails a supersession that
#: "restates the old figure", which is exactly what a baseline re-registration
#: at an unchanged target would be. Neither of these targets moves: PWBM's
#: +$1,169.0B and CBO's -$1,621.0B are the same figures they were.
#:
#: So the two-commit discipline is transposed instead of skipped. This table is
#: entered inert — nothing reads it — and the commit after it makes it the
#: scoring input, so "the baseline was declared before the model was allowed to
#: score on it" stays checkable from the git history rather than asserted.
#: ``salt_scoring_inputs`` hands the declaration to each row's factory, and
#: ``tests/test_salt_cap_path.py`` asserts that the policy a row builds carries it.
#:
#: The values are ``SaltCapBaseline`` values
#: (``fiscal_model.tax_expenditures_core``), spelled as the strings the enum
#: carries.
#:
#: See ``planning/lanes/SALT_current_law_baseline.md`` section 1.5.
#:
#: Three more inputs joined with the method that works out who itemizes: the
#: incomes, the rest of the income tax and the first year. They were entered the
#: same way, from section 3 of ``planning/lanes/REVIEW_salt_method.md``, one
#: commit before any score was made with them.
SALT_SCORING_BASELINES: dict[str, SaltScoringBasis] = {
    "repeal_salt_cap": {
        "baseline": "permanent_10k",
        # The closest edition on file to a paper of February 2024 is June 2024's, which
        # this repository calls ``cbo_feb_2024``.
        "incomes": "cbo_feb_2024",
        "rest_of_law": "act_of_2017_stays",
        "first_year": 2025,
        "document": (
            "Penn Wharton Budget Model, 'Lifting the SALT Cap', Table 3, "
            "'Conventional budget estimates: Policy Options for the SALT Cap "
            "Against Extended TCJA FY25-34'. The table's own title states the "
            "baseline: TCJA extended, so the $10,000 cap is permanent and a "
            "repeal bites in all ten years. The same paper's Table 1 scores "
            "the identical reform at -$197B against the law as it then stood, "
            "a factor of 5.9 apart, which is what makes the baseline part of "
            "the target rather than context for it."
        ),
    },
    "eliminate_salt": {
        "baseline": "lapsed_cap",
        "incomes": "cbo_feb_2024",
        "rest_of_law": "act_of_2017_ends",
        # "All of the alternatives would take effect in January 2025": the option's page,
        # https://www.cbo.gov/budget-options/60939.
        "first_year": 2025,
        "document": (
            "CBO, Options for Reducing the Deficit: 2025 to 2034 (pub. 60557), "
            "Option 49, report p. 59: 'Beginning in 2026, deductions for state "
            "and local taxes will not be limited.' The option is measured on "
            "the February/June 2024 baseline, in which IRC 164(b)(6)'s $10,000 "
            "cap lapses after 2025 and the deduction is uncapped for nine of "
            "the ten years scored."
        ),
    },
    "salt_cap_repeal_current_law": {
        "baseline": "current_law",
        "incomes": "cbo_feb_2026",
        "rest_of_law": "today",
        "first_year": 2027,
        "document": (
            "Tax Foundation, Options for Reforming America's Tax Code 3.0 (July "
            "2026), Option 28. The option page describes the cap being repealed as "
            "today's: $40,400 in 2026, reduced to $10,000 above $505,000 of income, "
            "rising 1 percent a year through 2029 and $10,000 for everyone from "
            "2030."
        ),
    },
    "salt_deduction_repeal_current_law": {
        "baseline": "current_law",
        "incomes": "cbo_feb_2026",
        "rest_of_law": "today",
        "first_year": 2027,
        "document": (
            "Tax Foundation, Options for Reforming America's Tax Code 3.0 (July "
            "2026), Option 27. The option ends the deduction on the law since July "
            "2025, which already limits it, over calendar 2027 to 2036."
        ),
    },
    "pl119_21_salt_cap_40k": {
        "baseline": "lapsed_cap",
        "incomes": "cbo_jan_2025",
        "rest_of_law": "today_before_gift_rules",
        "first_year": 2025,
        "document": (
            "Joint Committee on Taxation, JCX-35-25 (July 1, 2025), line 20, "
            "'Limitation on individual deductions for certain State and local "
            "taxes', effective for tax years beginning after December 31, 2024, "
            "against CBO's January 2025 baseline. Before the law, the $10,000 cap "
            "ended after 2025. The table's lines add up to its total for the whole "
            "law, so this one is measured with the changes counted before it in place, "
            "the larger standard deduction among them. The two rules on gifts come in a "
            "later chapter of the table and are left out."
        ),
    },
}

#: How every SALT comparison is worked out, in the words its row prints.
SALT_METHOD_NOTE = (
    "The calculator works out who would itemize, before and after the change, from "
    "2023 tax returns by income class and filing status. Their incomes follow CBO's "
    "projection, and taxes and other deductions follow the income of each class. The "
    "calculator adds no response by people or states, because CBO describes one and "
    "gives no size for it."
)


def salt_scoring_inputs(policy_id: str) -> dict[str, Any]:
    """A SALT comparison's declared law, incomes and first year, as its factory takes them."""
    basis = SALT_SCORING_BASELINES[policy_id]
    return {
        "salt_baseline": SaltCapBaseline(basis["baseline"]),
        "salt_incomes": basis["incomes"],
        "salt_rest_of_law": RestOfLaw(basis["rest_of_law"]),
        "start_year": basis["first_year"],
    }


TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE = {
    "cap_employer_health": {
        "description": "Cap employer health exclusion at $50K",
        "policy_factory": create_cap_employer_health_exclusion,
        "expected_10yr": -450.0,
        "source": UNPUBLISHED_FIGURE_SOURCE,
        "notes": (
            "Third-largest tax expenditure. No published score of a $50,000 cap "
            "was found; the figure matches JCT's $452.1B for CBO's December 2008 "
            "Option 9, a $17,280 family cap on FY2009-2018."
        ),
    },
    "eliminate_mortgage": {
        "description": "Eliminate mortgage interest deduction",
        "policy_factory": functools.partial(
            on_calendar_years(create_eliminate_mortgage_deduction), start_year=2027
        ),
        # H9 range revision (eliminate_mortgage.v1 -> .v2), which re-opened
        # Wave 4's verdict because a document contradicted its premise. That
        # verdict rested on the two known figures coming from one simulator
        # 2.4x apart; Tax Foundation's July 2026 guide adds a third from an
        # independent model and the 2.4x resolves as a BASELINE gap. Published
        # range [-$495.0B, -$367.9B]; the carried anchor is Tax Foundation's
        # -$367.9B (*Options 3.0* Option 25, CY2027-2036), chosen because it
        # is a standalone modelled option with its own printed table where
        # CRS's -$495B is CRS transcribing the Yale simulator and labelling it
        # not official.
        "expected_10yr": -367.9,
        "source": "Tax Foundation, Options 3.0, Option 25 (range anchor)",
        # Lane REVIEW-mortgage-deduction: worked out on tax returns for each year,
        # less Poterba and Sinai's 14.5%. Before that the row started from $25.0B a
        # year, the deduction's cost in 2024, and until 2026-12-24 the factory carried
        # $26.2B a year, set to reach the $300B this row was first compared with.
        "calibrated_to_target": False,
        "notes": "From tax returns: what the deduction costs on today's law, year by year",
        "limitations": [
            "Target revised (target_revisions.eliminate_mortgage.v2) to a "
            "published RANGE [-$495.0B, -$367.9B] with Tax Foundation's "
            "-$367.9B as the carried anchor. The percentage this row reports "
            "is a distance from one modeler's point, not a measurement of "
            "accuracy; read `within_published_range` and "
            "`distance_to_published_range_billions` instead. No score of "
            "repeal by CBO or JCT was found: CBO has published no post-TCJA "
            "option, JCT publishes the tax expenditure, and there is no FY2027 "
            "Green Book.",
            "Yale's own 'close to $1.2 trillion' is not a bound: it is "
            "scored against pre-P.L. 119-21 current law, where TCJA's larger "
            "standard deduction lapses and the itemizing population roughly "
            "doubles.",
            "The calculator's yearly cost of the deduction is 23% to 27% under JCT's "
            "(JCX-56-26) for fiscal 2026 to 2029, while the cap on state and local "
            "taxes is above $40,000, and 5% under it for fiscal 2030, when the cap is "
            "$10,000 again. Treasury's FY2027 edition has costs of half of JCT's and "
            "less on the same law.",
        ],
    },
    "repeal_salt_cap": {
        "description": "Repeal SALT $10K cap",
        "policy_factory": create_repeal_salt_cap,
        # Wave 4 target revision (repeal_salt_cap.v2). Penn Wharton Budget
        # Model, "Lifting the SALT Cap", Table 3, "Repeal SALT Cap":
        # -$1,169B over FY2025-2034 against an *extended-TCJA* baseline. The
        # superseded $1,100B was PWBM's FY2024-2033 figure rounded, and the
        # rounding hid the baseline the whole magnitude depends on.
        # The law, the incomes and the first year are declared in
        # SALT_SCORING_BASELINES above.
        "kwargs": salt_scoring_inputs("repeal_salt_cap"),
        "expected_10yr": 1169.0,
        "source": "Penn Wharton Budget Model, Table 3 (Feb 2024)",
        # Lane REVIEW-older-figures: worked out from tax returns by income class,
        # as the page's own score is. Until 2026-12-24 the factory carried $96.0B
        # a year on this baseline, set to reach the $1,100B this row was first
        # compared with.
        "calibrated_to_target": False,
        "notes": (
            "Bipartisan proposal, benefits high-tax states. Scored against a "
            "permanent-cap (extended TCJA) baseline; against a baseline where "
            "the cap expires after 2025, PWBM's Table 1 scores the same "
            "repeal at $197B."
        ),
        "limitations": [
            SALT_METHOD_NOTE,
            "For 2025 Penn Wharton has $49B and the calculator $62B, because Penn "
            "Wharton counts about half of a year's change in the next fiscal year "
            "and the calculator 40%. From 2026 on the calculator is 1% to 3% over "
            "Penn Wharton in every year.",
            "Both figures end a $10,000 cap that would otherwise be permanent. "
            "P.L. 119-21 has since set the cap at $40,000 for 2025, rising 1% a "
            "year through 2029, and at $10,000 from 2030. Ending that cap is the "
            "row `salt_cap_repeal_current_law`.",
        ],
    },
    "eliminate_salt": {
        "description": "Eliminate SALT deduction entirely",
        "policy_factory": create_eliminate_salt_deduction,
        # Wave 4 target revision (eliminate_salt.v2). CBO, Options for
        # Reducing the Deficit: 2025 to 2034 (pub. 60557), Option 49, row
        # "Eliminate state and local tax deductions", $1,621.0B over
        # FY2025-2034. As on the twin above, the law, the incomes and the first
        # year are declared: CBO's cap lapses after 2025.
        "kwargs": salt_scoring_inputs("eliminate_salt"),
        "expected_10yr": -1621.0,
        "source": "CBO pub. 60557, Option 49 (report p. 59)",
        # Lane REVIEW-older-figures: worked out from tax returns by income class.
        # Until 2026-12-24 the factory carried $104.7B a year on this baseline,
        # set to reach the $1,200B this row was first compared with.
        "calibrated_to_target": False,
        "notes": "Very controversial",
        "limitations": [
            "CBO measures the option on the law as it stood in 2024, when the "
            "$10,000 cap ended after 2025, and the row runs the calculator on "
            "the same law. P.L. 119-21 has since set the cap at $40,000 through "
            "2029 and $10,000 from 2030, so neither figure prices the change on "
            "today's law.",
            SALT_METHOD_NOTE,
            "For 2025 and 2026 together CBO has $98B and the calculator $116B. "
            "From 2027 on the calculator has 2% more than CBO in all, and no year is "
            "more than 4% off.",
            "Under that older law the calculator's alternative minimum tax is a "
            "fifth to two fifths below the published amounts, which makes the "
            "deduction look worth more than it was. Deductions for work expenses, "
            "which the older law allowed, are missing, and that works the other "
            "way.",
        ],
    },
    "cap_charitable": {
        "description": "Cap charitable deduction at 28%",
        "policy_factory": create_cap_charitable_deduction,
        "expected_10yr": -200.0,
        "source": UNPUBLISHED_FIGURE_SOURCE,
        # Until January 2027 the amount was a typed-in $12.5B a year, chosen so
        # that the score landed on -$200.0B with a response of 40%. The limit is
        # worked out on tax returns now (``charitable_gifts.py``), and nothing in
        # it was set from this figure (``planning/lanes/REVIEW_gift_limit.md``).
        "calibrated_to_target": False,
        "notes": "A deducted dollar of gifts may save 28 cents at most",
        "limitations": [
            "No document was found that prints $200B for this limit. CBO expected $171.5B over "
            "FY2017-2026 from the same limit on every itemized deduction, so $200B is probably "
            "not a score of gifts alone. The gap is a distance from a figure of unknown origin.",
            "Within a class of income, gifts are the same part of everybody's list of deductions. "
            "No table was found of how unequal they are. If gifts had nothing to do with the rest "
            "of a list, the limit would raise about 6% more.",
            "Everybody in a class of income has the same share of capital gains. Somebody who "
            "lives on gains alone saves 20 cents on a dollar of gifts and would pay nothing more, "
            "so the calculator may have too much at the top.",
            "People give less when it costs them more, by 0.5% for each percent. That is the "
            "middle value of the Congressional Research Service's report R40518. With its low and "
            "high values, 0.1 and 0.79, the calculator would have $106.5B and $134.6B.",
        ],
    },
    "eliminate_step_up": {
        "description": "Eliminate step-up in basis",
        "policy_factory": create_eliminate_step_up_basis,
        "expected_10yr": -500.0,
        "source": UNPUBLISHED_FIGURE_SOURCE,
        "notes": "Tax gains at death with $1M exemption",
    },
    # Lane REVIEW-typed-in-pages: two designs CBO scored in December 2026, each
    # worked out from data and fitted to nothing. They are the comparisons for
    # the pages that used to show ``cap_employer_health`` and
    # ``eliminate_step_up``.
    "employer_health_limit_median": {
        "description": "Limit the employer health exclusion to the median premium",
        # Priced on the window of the volume that scores it.
        "policy_factory": functools.partial(create_employer_health_limit, start_year=2027),
        "expected_10yr": -825.7,
        "source": "CBO, Options 2027-2036, Option 41, third alternative",
        "benchmark_date": "2026-12",
        "benchmark_url": "https://www.cbo.gov/budget-options/62988",
        "calibrated_to_target": False,
        "notes": (
            "From January 2030, employer health contributions above $12,000 for "
            "one person or $29,100 for a family count as income for the income "
            "tax. Worked out from CBO's projection of what the exclusion costs, the "
            "Treasury's split between the two taxes and CBO's premiums; nothing fitted."
        ),
        "limitations": [
            "CBO counts contributions to health savings, flexible spending and "
            "health reimbursement accounts toward the limits. The calculator "
            "counts premiums only.",
            "Employers would shift some pay from health coverage into wages, and "
            "those wages would owe payroll tax. The calculator leaves that out.",
            "Some workers would lose job-based coverage and get subsidized "
            "insurance instead. The calculator leaves that cost out, which works "
            "the other way.",
            "The same method gives -$701.8B for the version in CBO's December "
            "2024 volume, whose limits start in 2028. The published figure is "
            "-$697.0B.",
        ],
    },
    "gains_at_death_no_exemption": {
        "description": "Tax gains at death with no exemption",
        "policy_factory": functools.partial(create_gains_at_death_tax, start_year=2027),
        "expected_10yr": -757.5,
        "source": "CBO, Options 2027-2036, Option 47, second alternative",
        "benchmark_date": "2026-12",
        "benchmark_url": "https://www.cbo.gov/budget-options/62994",
        "calibrated_to_target": False,
        "notes": (
            "From 2027, count the gains on what a person owns at death as income "
            "on the last tax return, at today's rates and with no exemption. The "
            "capital gains module's own answer; nothing fitted."
        ),
        "limitations": [
            "How much gain there is to tax is uncertain. For fiscal 2026 the "
            "Joint Committee on Taxation puts the income tax lost on gains at "
            "death at $77.6B and Treasury puts it at $40.3B. The calculator has "
            "$38.4B for deaths in 2026. The Joint Committee estimated CBO's option.",
            "People would sell more during their lives if waiting until death no "
            "longer avoided the tax. The calculator adds nothing for that.",
            "The calculator leaves out what goes to a spouse or a charity, and "
            "most gains on homes and personal belongings. CBO's page mentions no "
            "exemption.",
            "The calculator scored the same option in the blind test of 11 "
            "December 2026, at -$391.6B, so this row is a repeat. It is lower now "
            "because the tax on a death arrives in the next fiscal year.",
        ],
    },
    # Lane REVIEW-older-figures: the comparison for the SALT page, whose score is
    # the cost of ending today's cap. ``repeal_salt_cap`` prices ending a
    # permanent $10,000 cap, which has not been the law since July 2025.
    "salt_cap_repeal_current_law": {
        "description": "Repeal the SALT cap in force today",
        "policy_factory": on_calendar_years(create_repeal_salt_cap),
        "kwargs": salt_scoring_inputs("salt_cap_repeal_current_law"),
        "expected_10yr": 916.3,
        "source": "Tax Foundation, Options 3.0, Option 28",
        "benchmark_date": "2026-07",
        "benchmark_url": (
            "https://taxfoundation.org/tax-reform-guide/option/"
            "eliminate-the-state-and-local-tax-deduction-cap/"
        ),
        "calibrated_to_target": False,
        "notes": (
            "Against the law in force: a $40,400 cap in 2026 that rises 1% a year "
            "through 2029, then $10,000. Worked out from who would itemize; no "
            "input was set to reach a score."
        ),
        "limitations": [
            SALT_METHOD_NOTE,
            "How unequal itemizers' gifts to charity are is an assumption. It "
            "matters because they count only above 0.5% of income since 2026, and "
            "it moves the calculator's cost by less than 1%.",
            "The calculator is within 4% of two other published estimates of "
            "this cap: the Joint Committee on Taxation's $946.2B for what the cap "
            "of P.L. 119-21 raises over FY2025-2034 (row `pl119_21_salt_cap_40k`) "
            "and Penn Wharton's $1,169B for ending a permanent $10,000 cap (row "
            "`repeal_salt_cap`). Tax Foundation's September 2025 figure for the "
            "first is $816.5B, 14% below the Joint Committee's.",
        ],
    },
    # Lane REVIEW-end-two-deductions: the comparison for the page on ending the
    # deduction. ``eliminate_salt`` prices the same change on the law of 2024,
    # when the $10,000 cap ended after 2025.
    "salt_deduction_repeal_current_law": {
        "description": "End the SALT deduction on today's law",
        "policy_factory": on_calendar_years(create_eliminate_salt_deduction),
        "kwargs": salt_scoring_inputs("salt_deduction_repeal_current_law"),
        "expected_10yr": -207.2,
        "source": "Tax Foundation, Options 3.0, Option 27",
        "benchmark_date": "2026-07",
        "benchmark_url": (
            "https://taxfoundation.org/tax-reform-guide/option/"
            "eliminate-the-state-and-local-tax-deduction/"
        ),
        "calibrated_to_target": False,
        "notes": (
            "Against the law in force: a $40,400 cap in 2026 that rises 1% a year "
            "through 2029, then $10,000. Worked out from who would itemize; no "
            "input was set to reach a score."
        ),
        "limitations": [
            SALT_METHOD_NOTE,
            "The Joint Committee on Taxation's list of tax expenditures (JCX-56-26) "
            "puts the cost of this deduction at $221.7B for fiscal 2027 to 2030 alone, "
            "more than Tax Foundation has for ending it over calendar 2027 to 2036. The "
            "calculator is 19% under that list for fiscal 2026 to 2030. The Committee "
            "for a Responsible Federal Budget prints savings of $350B over ten years "
            "and links to the same list.",
            "In many states the owners of a partnership can have the business pay their "
            "state income tax and deduct it. That stays possible when people lose the "
            "deduction, and the calculator does not count more of them doing it.",
            "How unequal itemizers' gifts to charity are is an assumption. It "
            "matters because they count only above 0.5% of income since 2026, and "
            "it moves the calculator's score by about 1% at most.",
        ],
    },
}


# =============================================================================
# Phase E — sectoral module reconstructions (international, trade, pharma,
# IRS enforcement, climate/energy)
# =============================================================================
# Plan §5.3: 21 presets had a live module *and* an official number in
# ``CBO_SCORE_MAP`` but no ``validate_all_*`` runner, so the calibrated tier
# silently understated how much of the app is actually being scored. These
# registries close that gap for the five sectoral modules.
#
# Read this block with three things in mind:
#
# 1. **A target a page shows is read from ``fiscal_model.app_data.CBO_SCORE_MAP``**,
#    keyed by the ``preset`` field below, so these registries cannot drift away
#    from what the app shows a user. The rows no page shows any more carry
#    their figure under ``expected_10yr`` instead.
# 2. **These are reconstructions, not confirmations.** ``calibrated_to_target``
#    records whether the module's amount was typed in or set by hand to reach
#    this benchmark or an earlier figure for the same policy. Where it is
#    ``False`` the module was built from literature and agency aggregates and
#    has simply never been compared to this number, which is why several of them
#    miss badly. Nothing here was retuned to close a gap; a miss is reported
#    with a ``limitations`` note explaining it.
# 3. **Provenance is not restated here.** A target's pedigree — whether anyone
#    has opened the document it supposedly comes from — lives in
#    ``benchmark_sources.py``, which is the single place the transcription was
#    done. These registries used to carry a ``provenance`` string of their own
#    and it went stale the moment the Phase E sourcing pass ran: 13 of the 17
#    were wrong afterwards. Read it with ``provenance_for(scenario_id)``.

INTERNATIONAL_VALIDATION_SCENARIOS_COMPARE = {
    # The two proposals the app shows, on the law since July 2025
    # (planning/lanes/REVIEW_foreign_income.md).
    "foreign_profits_full_rate": {
        "description": "Tax foreign profits at the full corporate rate",
        "preset": "\U0001f30d Tax Foreign Profits at the Full Rate (-$468B)",
        "policy_factory": functools.partial(
            create_foreign_profits_full_rate, start_year=2027
        ),
        "window_first_year": 2027,
        "official_source": "CBO, Options 2027-2036, Option 52 (estimated by JCT)",
        "benchmark_date": "2026-12",
        "benchmark_url": "https://www.cbo.gov/budget-options/62999",
        "calibrated_to_target": False,
        "notes": (
            "The 40% deduction for foreign subsidiaries' profits ends in January "
            "2027, and all foreign tax on them can be credited."
        ),
        "limitations": [
            "JCT puts the option at $45.5B in FY2028 and the deduction it ends at "
            "$33.1B, although the option also lets companies credit more foreign "
            "tax. CBO's page does not say why. The calculator starts from the "
            "cost of the deduction and takes the extra credits off.",
            "The credits come from one worldwide total of profits and taxes in "
            "2023, so every company shares every credit.",
            "The corporate minimum tax, the BEAT and the exception for highly "
            "taxed foreign income are left out.",
        ],
    },
    "export_deduction_repeal": {
        "description": "End the FDII export deduction",
        "preset": "\U0001f30d End the FDII Export Deduction (-$167B)",
        # Tax Foundation's ten years are calendar years, so the row counts ten
        # full years of tax.
        "policy_factory": functools.partial(
            create_export_deduction_repeal, start_year=2027, first_year_share=1.0
        ),
        "window_first_year": 2027,
        "official_source": "Tax Foundation, Options 3.0, Option 64",
        "benchmark_date": "2026-07",
        "benchmark_url": (
            "https://taxfoundation.org/tax-reform-guide/option/"
            "eliminate-the-foreign-derived-deduction-eligible-income/"
        ),
        "calibrated_to_target": False,
        "notes": (
            "The 33.34% deduction for income earned at home from foreign customers "
            "ends in 2027."
        ),
        "limitations": [
            "Published estimates are far apart: $166.6B over 2027-2036 from Tax "
            "Foundation and $710B over 2030-2039 from the Penn Wharton Budget "
            "Model, in a plan that first raises the corporate rate to 27% or more "
            "for large companies. Treasury puts the deduction's cost in "
            "FY2026-2030 28% above the JCT figures used here.",
            "One average response is applied: 0.8% less profit reported for each "
            "point of tax. Profit from patents and brands is easier to move than "
            "other profit, so the response could be larger.",
            "The corporate minimum tax and the BEAT are left out. A company that "
            "pays either would owe less of it once this deduction ends, so the "
            "change would raise less than shown.",
        ],
    },
    # The two comparisons those pages used to show, on the law before July 2025.
    "biden_gilti_reform": {
        "description": "Biden GILTI reform (country-by-country, 21%)",
        "expected_10yr": -373.9,
        "policy_factory": create_biden_gilti_reform,
        "official_source": (
            "U.S. Treasury, General Explanations of the Administration's "
            "FY2025 Revenue Proposals (Green Book)"
        ),
        "benchmark_date": "2024-03",
        "benchmark_url": (
            "https://home.treasury.gov/system/files/131/"
            "General-Explanations-FY2025.pdf"
        ),
        # Commit f3d491cb (31 March 2026) cut one constant and added another so
        # that the row reads $278B against the $280B it was first compared with
        # (planning/lanes/REVIEW_older_figures.md).
        "calibrated_to_target": True,
        "notes": "Country-by-country GILTI at 21% with QBAI eliminated.",
        "limitations": [
            "GILTI is modeled as an aggregate rate change on a single CFC income "
            "pool; the country-by-country mechanics that drive the Treasury proposal "
            "(per-jurisdiction blending, loss ring-fencing, the foreign tax credit "
            "haircut) are not represented. The jurisdictional distribution added for "
            "the base-overlap term is used for the overlap share only, not to set "
            "this level.",
            "Two of the constants behind this row describe themselves as fitted: "
            "gilti_cbc_revenue_multiplier 1.20 ('Treasury calibrated') and "
            "gilti_ftc_offset_rate 0.40 ('Calibration factor'). Treasury OTA prices "
            "the whole CFC active-income preference at $383,830M over FY2025-2034 "
            "against the module's implied $271B, which is the identity that would "
            "replace both.",
            "The target moved in Wave 4 (biden_gilti_reform.v1 -> .v2): it is "
            "now Treasury's own row, 'Revise the global minimum tax regime, "
            "limit inversions, and make related reforms', $373,919M over "
            "FY2025-2034, in place of a rounded -$280B with no table behind "
            "it. The row's proposal text matches this factory's shape "
            "(jurisdiction-by-jurisdiction, rate to 21%, QBAI eliminated) but "
            "its scope also covers the inversion and related-reform "
            "provisions the module does not implement, so the residual is an "
            "upper bound on the module's own miss. The two fitted constants "
            "above were set against the superseded figure and were "
            "deliberately not retuned.",
        ],
    },
    "fdii_repeal": {
        "description": "Repeal the FDII deduction",
        "expected_10yr": -158.0,
        "policy_factory": create_fdii_repeal,
        "official_source": (
            "U.S. Treasury, General Explanations of the Administration's "
            "FY2025 Revenue Proposals (Green Book)"
        ),
        "benchmark_date": "2024-03",
        "benchmark_url": (
            "https://home.treasury.gov/system/files/131/"
            "General-Explanations-FY2025.pdf"
        ),
        "calibrated_to_target": False,
        "notes": "Full repeal of the 37.5% FDII deduction.",
        "limitations": [
            "Scored by one base x rate identity — FDII income x the deduction rate x "
            "the statutory rate — on an income implied by Treasury OTA's own tax "
            "expenditure for the deduction ($130,230M over FY2025-2034, Tax "
            "Expenditures FY2026 Table 1 line 5). The module therefore reproduces "
            "that published cost by construction and the whole of this row's error "
            "is the distance between it and the carried target.",
            "The IRC 250(a)(3) step-down from a 37.5% to a 21.875% deduction in "
            "TY2026 is inside the published path the income base is inverted from, "
            "so the window average reflects it, but the module's scalar interface "
            "cannot say which years are which.",
            "No behavioral relocation of intangible property, and no interaction "
            "with the GILTI rate change. Treasury's own gross repeal row is "
            "$157,993M, 21% above their tax expenditure, because Green Book "
            "proposals are scored on a baseline already carrying the same volume's "
            "28% corporate rate.",
            "The target moved in Wave 4 (fdii_repeal.v1 -> .v2) from a rounded "
            "-$200B, which matched neither figure Treasury prints, to the "
            "gross row itself: $157,993M. Treasury pairs that row one-for-one "
            "with 'Provide additional support for research and development "
            "expenditures' and prints a subtotal of $0; the module scores "
            "repeal without the R&D offset, which is the gross row. Treasury "
            "scores it on a baseline that already carries the same volume's "
            "28% corporate rate, which is where its ~21% premium over the "
            "$13.023B/yr tax expenditure the module inverts comes from.",
        ],
    },
    "pillar_two_adoption": {
        "description": "Adopt OECD Pillar Two (15% global minimum)",
        "preset": "\U0001f30d Pillar Two Adoption",
        "policy_factory": create_pillar_two_adoption,
        "official_source": UNPUBLISHED_FIGURE_SOURCE,
        "benchmark_date": None,
        "benchmark_url": None,
        "calibrated_to_target": False,
        "notes": "Qualified domestic minimum top-up tax at 15%.",
        "limitations": [
            "Poor: the module tops up a $120B undertaxed-profit pool with a 60% "
            "substance carve-out. JCT's estimate additionally embeds foreign adoption "
            "timing, transitional safe harbors, and the US GILTI receipts that get "
            "reassigned abroad once other jurisdictions apply the UTPR.",
            "The published figure is a range. JCT prices this design, a U.S. minimum "
            "top-up tax with no U.S. undertaxed profits rule, at $102.6B of new "
            "revenue over FY2023-2033 if the rest of the world does not enact the "
            "minimum tax, and at a $56.5B loss if it does (JCX-22-23, Table 2, "
            "scenarios 4 and 2). The calculator's figure lies inside that range. The "
            "-$80B behind the percentage is an older round figure and is in no JCT "
            "table.",
        ],
    },
    "biden_full_international": {
        "description": "Biden international package (GILTI + FDII + UTPR)",
        "preset": "\U0001f30d Biden International Package (-$632B)",
        "policy_factory": create_biden_full_international,
        "official_source": (
            "U.S. Treasury, General Explanations of the Administration's "
            "FY2025 Revenue Proposals (Green Book)"
        ),
        "benchmark_date": "2024-03",
        "benchmark_url": (
            "https://home.treasury.gov/system/files/131/"
            "General-Explanations-FY2025.pdf"
        ),
        # 65% of the amount is the GILTI row above, which was set by hand.
        "calibrated_to_target": True,
        "notes": "Full package target; the module implements three of its provisions.",
        "limitations": [
            "About two thirds of the calculator's amount is its GILTI score, "
            "which was set by hand to reach an earlier $280B figure (see "
            "biden_gilti_reform). So most of this row is not a test.",
            "Poor: the package covers GILTI + FDII + UTPR plus anti-inversion "
            "rules and several base-protection provisions the module does not "
            "implement. It scores only the three provisions it has. The target "
            "moved in Wave 4 (biden_full_international.v1 -> .v2) from a "
            "rounded -$700B to Treasury's own 'Subtotal, Reform International "
            "Taxation' of $632,200M, of which those three provisions are "
            "$510,232M — so about a fifth of the target is still provisions "
            "the module does not carry. The 'BEAT replacement' the old record "
            "named is not in the FY2025 volume at all: SHIELD was an FY2022 "
            "row that the UTPR replaced.",
            "The residual is a level, not an interaction. The module now carries a "
            "base-overlap term, but it nets zero here: _estimate_utpr scores "
            "foreign-parented profits and _estimate_gilti_reform scores US-parented "
            "CFC income, so this package's two minimum-tax provisions do not share a "
            "base. The overlap fires only when a policy pulls the GILTI and Pillar "
            "Two levers together, which no shipped preset does.",
            "The UTPR is the package's dominant miss: the module returns $15B over "
            "ten years where Treasury's own row is $136,313M and JCT's Scenario 5 "
            "less Scenario 4 prices one at $133.9B. Closing it means re-basing the "
            "UTPR on JCT's Equation 2 — the group's global low-taxed profit allocated "
            "to the US by an employee-and-tangible-asset key rather than profits "
            "booked in the US — which needs OECD country-by-country aggregates by "
            "ultimate-parent jurisdiction.",
            "FDII repeal is booked at $130B where Treasury's printed subtotal for the "
            "same provision is $0, because they pair it with an equal-and-opposite "
            "R&D support proposal the module does not implement. That overstatement "
            "and the UTPR understatement point in opposite directions.",
        ],
    },
}


_TARIFF_TRACKER_URL = (
    "https://taxfoundation.org/research/all/federal/trump-tariffs-trade-war/"
)
_TARIFF_LIST_MARCH_2025_URL = "https://www.wita.org/?p=52233"


def _tariff_row(
    factory: Callable[[], TariffPolicy],
    *,
    first_year: int = 2025,
    from_real_start: bool = False,
    calendar_years: bool = True,
) -> Callable[[], TariffPolicy]:
    """A page's design, counted the way the document it is compared with counts.

    ``from_real_start`` counts each tariff in force from the day it began in 2026, as a
    revenue estimate of the tariffs themselves does. The pages change law in January.
    """

    def build() -> TariffPolicy:
        policy = factory()
        policy.start_year = first_year
        policy.change = replace(policy.change, from_real_start=from_real_start)
        policy.calendar_years = calendar_years
        return policy

    return build


def _in_force(factory: Callable[[], TariffPolicy]) -> Callable[[], TariffPolicy]:
    return _tariff_row(factory, first_year=2026, from_real_start=True)


_IN_FORCE_NOTES = (
    "The tariffs at the rates of 27 December 2026, with the increases already set for "
    "2027 and 2028, each from the day it began. Tax Foundation prints what a tariff "
    "raises, and this row ends it, so the sign is turned."
)
_IN_FORCE_LIMITATIONS = [
    "Tax Foundation uses one response for every good, a fall of 2% in imports for each 1% "
    "on the price, and takes 10% off for goods that avoid the tariff. The calculator "
    "follows CBO, whose response differs by industry, starts at about two-fifths of its "
    "full size in 2026 and reaches it in 2034.",
    "Tax Foundation's page does not say whether its ten years are calendar years. Its "
    "table for 2026 is, so this row counts calendar years.",
]

TRADE_VALIDATION_SCENARIOS_COMPARE = {
    "tariffs_in_force": {
        "description": "End the tariffs added since January 2025",
        "preset": "\U0001f3ed End the Tariffs Added Since January 2025 ($1.43T)",
        "policy_factory": _in_force(create_end_tariffs_since_2025),
        "window_first_year": 2026,
        "official_source": "Tax Foundation (tariff tracker, Table 5)",
        "benchmark_date": "2026-11",
        "benchmark_url": _TARIFF_TRACKER_URL,
        "calibrated_to_target": False,
        "notes": _IN_FORCE_NOTES,
        "limitations": [
            "The two do not cover the same tariffs. Tax Foundation's total also counts the "
            "tariffs on drugs, drones, polysilicon and quartz, and the Section 122 tariffs "
            "that ended in July 2026. In its table of duties, before anything comes off for "
            "other taxes, they are $173.0B of $2,018.1B. Without them the gap would be about "
            "19%.",
            "On the tariffs both count, this row has 11% more duties left after buyers "
            "respond, because of the metals tariffs. On the others the two are within 2%. It "
            "takes off 24% for other taxes, as the Joint Committee on Taxation does. Tax "
            "Foundation takes off about 30%, which also covers how tariffs act on each other.",
            *_IN_FORCE_LIMITATIONS,
        ],
    },
    "tariffs_60_economies_in_force": {
        "description": "End the July 2026 tariffs on 60 economies",
        "preset": "\U0001f3ed End the July 2026 Tariffs on 60 Economies ($572B)",
        "policy_factory": _in_force(create_end_july_2026_tariffs),
        "window_first_year": 2026,
        "official_source": "Tax Foundation (tariff tracker, Table 5)",
        "benchmark_date": "2026-11",
        "benchmark_url": _TARIFF_TRACKER_URL,
        "calibrated_to_target": False,
        "notes": _IN_FORCE_NOTES,
        "limitations": list(_IN_FORCE_LIMITATIONS),
    },
    "tariffs_metals_in_force": {
        "description": "End the metals tariffs added since 2025",
        "preset": "\U0001f3ed End the Metals Tariffs Added Since 2025 ($311B)",
        "policy_factory": _in_force(create_end_metals_tariffs),
        "window_first_year": 2026,
        "official_source": "Tax Foundation (tariff tracker, Table 5)",
        "benchmark_date": "2026-11",
        "benchmark_url": _TARIFF_TRACKER_URL,
        "calibrated_to_target": False,
        "notes": _IN_FORCE_NOTES,
        "limitations": [
            "The two count about the same imports in 2026, $320B in Tax Foundation's table and "
            "$324B here. After the response, and before the loss in other taxes, Tax Foundation "
            "has $459B of duties left over the ten years and this row $688B.",
            "Between its duties and its net revenue Tax Foundation takes off 32%, for lost "
            "income and payroll taxes and for how tariffs act on each other. This row takes "
            "off 24% for those taxes, as the Joint Committee on Taxation does.",
            *_IN_FORCE_LIMITATIONS,
        ],
    },
    "tariffs_vehicles_in_force": {
        "description": "End the car, truck and parts tariffs",
        "preset": "\U0001f3ed End the Car, Truck and Parts Tariffs ($362B)",
        "policy_factory": _in_force(create_end_vehicle_tariffs),
        "window_first_year": 2026,
        "official_source": "Tax Foundation (tariff tracker, Table 5)",
        "benchmark_date": "2026-11",
        "benchmark_url": _TARIFF_TRACKER_URL,
        "calibrated_to_target": False,
        "notes": _IN_FORCE_NOTES,
        "limitations": list(_IN_FORCE_LIMITATIONS),
    },
    "tariff_all_imports_2_points": {
        "description": "Raise tariffs on all imports by 2 points",
        "preset": "\U0001f3ed Raise Tariffs on All Imports by 2 Points (-$471B)",
        "policy_factory": _tariff_row(
            create_all_imports_2_points, first_year=2027, calendar_years=False
        ),
        "window_first_year": 2027,
        "official_source": "CBO, Options for Reducing the Deficit: 2027 to 2036, Option 63",
        "benchmark_date": "2026-12",
        "benchmark_url": "https://www.cbo.gov/budget-options/63010",
        "calibrated_to_target": False,
        "notes": (
            "CBO's own years, on top of the tariffs of 27 December 2026. The method is the "
            "one CBO publishes, so a small gap shows that it is applied as CBO applies it. "
            "It does not show that the method is right."
        ),
        "limitations": [
            "CBO starts from the tariffs in place on 31 July 2026. This row starts from those "
            "of 27 December, which add 50% on some Canadian goods and the increases set for "
            "furniture.",
        ],
    },
    "trump_universal_10": {
        "description": "10% tariff on all imports",
        "preset": "\U0001f3ed Trump Universal 10% Tariff (-$2.17T)",
        "policy_factory": _tariff_row(create_trump_universal_10),
        "official_source": "Tax Foundation (Fiscal Fact 861)",
        "benchmark_date": "2025-04",
        "benchmark_url": (
            "https://taxfoundation.org/wp-content/uploads/2025/04/FF861.pdf"
        ),
        "calibrated_to_target": False,
        "notes": "Ten points on every import from every country, on top of 2024's tariffs.",
        "limitations": [
            "Tax Foundation's report uses its own response, and the calculator follows CBO, "
            "whose response builds up over ten years.",
        ],
    },
    "trump_china_60": {
        "description": "60% tariff on China",
        "preset": "\U0001f3ed Trump 60% China Tariff (-$650B)",
        "policy_factory": _tariff_row(
            create_trump_china_60, first_year=2026, calendar_years=False
        ),
        "window_first_year": 2026,
        "official_source": "Committee for a Responsible Federal Budget",
        "benchmark_date": "2024",
        "benchmark_url": "https://www.crfb.org/blogs/options-raise-tariff-revenue",
        "calibrated_to_target": False,
        "notes": (
            "Every Chinese good raised to 60% in all, from the duty it paid in 2024 (11% on "
            "average)."
        ),
        "limitations": [
            "The two are close over ten years and may not be in each year. Here revenue "
            "falls from about $94B in 2027 to $37B in 2035 as buyers leave China, and CRFB "
            "does not print its years.",
            "The score came out above the range of $200B to $480B that was written down "
            "before it was computed.",
        ],
    },
    "auto_tariff_25": {
        "description": "25% tariff on cars and parts, as announced",
        "preset": "\U0001f3ed 25% Auto Tariff (-$405B)",
        "policy_factory": _tariff_row(create_auto_tariff_25),
        "official_source": "Tax Foundation",
        "benchmark_date": "2025-03",
        "benchmark_url": _TARIFF_LIST_MARCH_2025_URL,
        "calibrated_to_target": False,
        "notes": (
            "25% on cars, light trucks and parts from every country. Cars under the trade "
            "agreement with Canada and Mexico pay on what is not made in the United States, "
            "and parts under it do not pay."
        ),
        "limitations": [
            "The figure moved on 27 December 2026 (auto_tariff_25.v2 to v3). The one before "
            "it, $386.2B, was for the tariff after its agreements with other countries.",
            "Two published estimates of the announced tariff are far apart, $404.7B from Tax "
            "Foundation and $600-650B from the Yale Budget Lab, so a small gap to one of "
            "them says little.",
            "Tax Foundation's list is from 3 March 2025, three weeks before the order set "
            "the details, and it does not say which ten years it covers.",
        ],
    },
    "steel_tariff_25": {
        "description": "25% tariff on steel and aluminum, as announced",
        "preset": "\U0001f3ed 25% Steel/Aluminum Tariff",
        "policy_factory": _tariff_row(create_steel_tariff_25),
        "official_source": "Tax Foundation",
        "benchmark_date": "2025-03",
        "benchmark_url": _TARIFF_LIST_MARCH_2025_URL,
        "calibrated_to_target": False,
        "notes": (
            "25% on CBO's list of the goods the tariff covered in March 2025, $97.6B of 2024 "
            "imports, less the 2018 tariffs those goods already paid."
        ),
        "limitations": [
            "The two count about the same imports, $98B of 2024's here and about $97B at Tax "
            "Foundation, and differ in how far buyers respond.",
            "The published figure may be misprinted. In every other line of the same list "
            "the figure with economic feedback is 86% of the conventional one, and here the "
            "two are almost equal, $123.5B and $123.9B. If the first is right, the "
            "conventional figure would be about $143B.",
            "The list comes from a copy, and it does not say which ten years it covers.",
        ],
    },
    "reciprocal_tariffs": {
        "description": "April 2025 tariffs by country, as announced",
        "preset": "\U0001f3ed Reciprocal Tariffs (-$1.5T)",
        "policy_factory": _tariff_row(create_reciprocal_tariffs, calendar_years=False),
        "official_source": (
            "CRFB, 'How Much Will Trump's New Tariffs Raise?' (a published "
            "range across three modelers)"
        ),
        "benchmark_date": "2025-04",
        "benchmark_url": (
            "https://www.crfb.org/blogs/how-much-will-trumps-new-tariffs-raise"
        ),
        "calibrated_to_target": False,
        "notes": (
            "The rates of the order of 2 April 2025 for the goods it covered, with Canada, "
            "Mexico and the goods of its Annex II left out."
        ),
        "limitations": [
            "The score came out above the range of $1,450B to $2,150B that was written down "
            "before it was computed, and above all three published estimates ($1.4T to "
            "$1.8T).",
            "The rates average 27 points on $1,573B of 2024 imports, half of the total. The "
            "size and speed of the response matter most here, and the three modelers do not "
            "use CBO's.",
        ],
    },
}


PHARMA_VALIDATION_SCENARIOS_COMPARE = {
    "medicare_negotiation_2022_law": {
        "description": "Medicare drug negotiation in the 2022 law",
        "policy_factory": create_negotiation_2022_law,
        "expected_10yr": -98.5,
        "window_first_year": 2022,
        "official_source": "CBO, estimate of Public Law 117-169 (September 2022)",
        "benchmark_date": "2022-09",
        "benchmark_url": (
            "https://www.cbo.gov/system/files/2022-09/PL117-169_9-7-22.pdf"
        ),
        "calibrated_to_target": False,
        "notes": (
            "The law's own negotiated prices, against no negotiation. This is not a "
            "blind test: the method and its result were worked out before the row was "
            "added."
        ),
        "limitations": [
            "A small gap here says little about whether the savings are right. CBO made "
            "this estimate when it expected negotiation to lower prices by about 50%. In "
            "July 2026 it expected 25% to 50%, with 37.5% in the middle, and more "
            "spending on the drugs that will be chosen. It gave no new total.",
            "The first three rounds are counted as Medicare published them. Every later "
            "drug saves what rounds two and three saved together, 20.6 cents per dollar "
            "of spending before rebates.",
            "Medicare does not say whether the first round's $6.0B already leaves out "
            "the manufacturer discounts it no longer gets on a negotiated drug. If it "
            "does not, the program saves less than this.",
            "Spending on later drugs comes from a curve fitted to the three rounds, in "
            "2023 to 2025 dollars. Generic and biosimilar competitors, which take a drug "
            "out of the program, are not modeled.",
        ],
    },
    "insulin_private_2022": {
        "description": "A $35 insulin cap for private insurance, as in the Senate's 2022 bill",
        "policy_factory": functools.partial(
            create_private_insulin_cap, first_year=2023, start_year=2023
        ),
        "preset": "\U0001f48a Insulin Cap for Private Insurance ($7B)",
        "window_first_year": 2023,
        "official_source": "CBO, estimate of the Senate's INSULIN Act of 2022 (July 2022)",
        "benchmark_date": "2022-07",
        "benchmark_url": "https://www.cbo.gov/publication/58299",
        "calibrated_to_target": False,
        "notes": (
            "CBO's lines for private insurance: $508M of spending and $6,779M of lost "
            "revenue, all of it in FY2023-2032."
        ),
        "limitations": [
            "The bill also certified insulins and barred rebates on them, which CBO said "
            "would raise premiums, and its cap was $35 or 25% of the price after "
            "rebates, whichever was lower. The calculator scores a $35 cap alone, so "
            "part of the gap is a difference in the policy.",
            "The calculator has no figure for what a cap would save people with private "
            "insurance. It takes the $734M that Medicare patients would have saved in "
            "2020 and scales it by the number of insulin users in each group. It then "
            "holds the amount flat, so more use of insulin and higher spending are left "
            "out.",
        ],
    },
    "expand_drug_negotiation": {
        "description": "Expand Medicare drug negotiation to 50 drugs",
        "preset": "\U0001f48a Expand Drug Negotiation",
        "policy_factory": create_expand_drug_negotiation,
        "official_source": UNPUBLISHED_FIGURE_SOURCE,
        "benchmark_date": None,
        "benchmark_url": None,
        "calibrated_to_target": False,
        "notes": "50 negotiated drugs plus removal of the exclusivity delay.",
        "limitations": [
            "The -$500B target is not a CBO score of this policy: the record's own "
            "source string read 'CBO/Estimate' until December 2026. The published CBO figure for the "
            "negotiation program itself is about -$98.5B over FY2022-2031; the -$237B "
            "the module used to divide by a drug count is CBO's score of the IRA's "
            "ENTIRE drug-pricing title, negotiation plus inflation rebates plus the "
            "Part D redesign.",
            "The figure has been corrected twice, neither time to reach the target. It "
            "was -$371.5B until September 2026 and -$33.5B until December 2026. The "
            "first correction measured an expansion against the 2022 law's own schedule "
            "(10 drugs from 2026, 15 more from 2027, 15 more from 2028 and 20 more each "
            "year after that, 160 by 2034) and against Medicare's own spending on the "
            "drugs chosen so far. The second scored it year by year, with nothing before "
            "2029, and gave each added drug what rounds two and three saved together: "
            "20.6 cents per dollar of spending before rebates, where the first round "
            "saved 10.7.",
            "The check that matters is not the -$500B. The same method scores the 2022 "
            "law's own program in a row of its own, beside CBO's estimate of that law.",
            "Not modeled: the exclusivity delay's effect on WHICH molecules are "
            "negotiated. Under a statutory cap on selections per year the 7/11-year "
            "eligibility bar changes the composition of the negotiated set, not its "
            "size, and no published figure prices that shift. The flag now governs "
            "only whether an expansion beyond the statutory annual cap is feasible "
            "at all.",
        ],
    },
    "universal_insulin_cap": {
        "description": (
            "A $35 insulin cap for Medicare and private insurance, as in the House's "
            "2022 bill"
        ),
        # CBO's table has its first amounts in fiscal year 2023.
        "policy_factory": _starting_in(
            2022, functools.partial(create_insulin_cap_all, first_year=2023)
        ),
        "window_first_year": 2022,
        "expected_10yr": 11.4,
        "official_source": "CBO, estimate of H.R. 6833 (March 2022)",
        "benchmark_date": "2022-03",
        "benchmark_url": "https://www.cbo.gov/publication/57957",
        "calibrated_to_target": False,
        "notes": (
            "$35/month cap extended from Medicare to private insurance. No page has "
            "scored this design since December 2026, because Medicare's part is law."
        ),
        "limitations": [
            "CBO scores a $35 cap extended to private plans at +$6.566B of outlays "
            "and -$4.793B of revenues over FY2022-2031, about $11.4B added to the "
            "deficit (publication 57957). That estimate came before the August 2022 "
            "law, which capped what Medicare patients pay, so CBO's figure and the "
            "calculator's both count a part that is law today.",
            "The calculator leaves out two things that would raise its figure: "
            "induced utilization, which is people using more insulin when it costs "
            "them less, and growth in insulin costs and enrollment. ASPE's $734M of "
            "Part D out-of-pocket relief is a single 2020 figure held flat.",
            "A cap on what patients pay moves cost to their plan rather than lowering "
            "the price of the drug. The federal share is Medicare's 74.5% subsidy of "
            "basic benefits for Part D plans, plus the tax lost when private premiums "
            "rise, at CBO's 32% income-and-payroll offset.",
        ],
    },
    "international_reference_pricing": {
        "description": "International reference pricing for Medicare drugs",
        "preset": "\U0001f48a International Reference Pricing",
        "policy_factory": create_reference_pricing,
        "official_source": UNPUBLISHED_FIGURE_SOURCE,
        "benchmark_date": None,
        "benchmark_url": None,
        "calibrated_to_target": False,
        "notes": "Cap Medicare drug prices at 120% of the OECD average.",
        "limitations": [
            "The -$100B target is a RAND-derived illustrative figure "
            "('RAND/Estimate' in the record until December 2026), not a scored "
            "legislative proposal, "
            "and it is far below what any published score of a policy like this "
            "carries: CBO scored H.R. 3's cap at 120% of the average "
            "international market price — which reached a limited set of drugs, "
            "not the whole Medicare book — at about $456B over 2020-2029 "
            "(publication 55936). Most of this row's remaining error is the "
            "target, not the module.",
            "The amount is RAND's net brand price ratio (3.08 times the comparison "
            "countries' prices, RR-A788-3 p. 19) applied to brand-only Part D spending "
            "net of rebates and to Part B drugs at average sales prices, and it books "
            "only the federal share of each. Until September 2026 it applied the "
            "all-drug ratio at list prices (2.56) to all $275B of Medicare drug "
            "spending, generics included, although generics are already 33% cheaper in "
            "the US than in the comparison countries.",
            "The implied cut in net brand prices, about 61%, is close to the "
            "roughly 55% average net-price reduction CBO estimated for H.R. 3's "
            "first negotiated group, so the residual is a base question rather "
            "than a price question.",
            "The figure has been corrected twice since. In September 2026 it went from "
            "-$746.2B to -$801.0B, on four changes. Limiting the base to the 87.1% of US "
            "brand sales that RAND's index reaches (its Tables A.4 p. 36, A.6 p. 38 and "
            "2.2 p. 12) took it to -$649.8B. A federal share built from the three ways "
            "Medicare pays for Part D, on the 2025 benefit (0.776 against 0.763), took "
            "it to -$658.1B. CBO's own allowance for drugs that never launch, 3.83% in "
            "place of an unsourced 5%, added $9.7B. And gross Part D spending of $281B "
            "in 2023, which CMS's own statement implies ($56.2B being 'about 20 percent "
            "of total Part D gross spending in 2023'), in place of an unsourced $220B, "
            "added $136.3B.",
            "In December 2026 the savings that negotiated prices already bring were taken "
            "off, year by year, because they are law today. The base stays at its 2023 "
            "level.",
            "Still missing: no utilization response. A 61% cut in brand prices "
            "should raise the quantity dispensed. Lane W4 looked for CBO's "
            "assumption and found no published price elasticity of demand for "
            "prescription drugs; the one published CBO utilization parameter "
            "runs the other way and against a base this module does not have "
            "(a 1% rise in prescriptions cuts spending on other medical "
            "services by ~0.2%, publication 43741). No term was invented.",
        ],
    },
}


# Money for the IRS, after its cost (planning/lanes/REVIEW_irs_funding.md). The
# calculator follows the method CBO described in 2024, so a small gap to CBO says that
# the method was applied as CBO applies it, and says little about whether CBO is right.
SURTAX_VALIDATION_SCENARIOS_COMPARE = {
    "yale2025_agi_surtax_10pp": {
        "description": "10% surtax on income above $1 million, as the Budget Lab priced it",
        "preset": "Millionaires Surtax Act (10 Points)",
        "policy_factory": create_budget_lab_agi_surtax,
        "window_first_year": 2026,
        "official_source": "The Budget Lab at Yale",
        "benchmark_date": "2025-05",
        "benchmark_url": (
            "https://budgetlab.yale.edu/sites/default/files/2025-04/"
            "TBL-WhyNot-AGISurtax-20250505.pdf"
        ),
        "calibrated_to_target": False,
        "notes": (
            "10 points on adjusted gross income above $1M, or $2M on a joint return, from "
            "2026, with thresholds that rise with prices. The Millionaires Surtax Act "
            "starts in 2027 and its thresholds stay the same."
        ),
        "limitations": [
            "How much people respond accounts for all of the gap and more. The calculator "
            "lets capital gains respond as they do to a change of the tax rates on gains, and "
            "other income as on every page that changes a rate. The Budget Lab names a weaker "
            "response of gains and none of other income. With the response from its public "
            "code in place of the calculator's, the score is -$1,587B.",
            "The Budget Lab prints one rounded figure. It gives no yearly amounts and does "
            "not say what the tax would raise before anybody responds.",
        ],
    },
    "tf2026_agi_surtax_5_10_12": {
        "description": "Surtax of 5% to 12% on income above $1 million, S. 4083",
        "preset": "Working Americans' Tax Cut Act (Surtax Only)",
        "policy_factory": on_calendar_years(create_working_americans_surtax),
        "window_first_year": 2026,
        "official_source": "Tax Foundation",
        "benchmark_date": "2026-03",
        "benchmark_url": (
            "https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/"
        ),
        "calibrated_to_target": False,
        "notes": (
            "Section 3 of S. 4083: 5% of adjusted gross income above $1M, 10% above $2M and "
            "12% above $5M, with lines half as high again on a joint return, from 2026 and "
            "rising with prices."
        ),
        "limitations": [
            "How much people respond accounts for all of the gap and more, as for the surtax "
            "of the Budget Lab at Yale. With the response of gains that the Budget Lab "
            "publishes and none of other income, the calculator gives -$1,692B for calendar "
            "2026 to 2035.",
            "Penn Wharton Budget Model has -$1,630.4B for fiscal 2026 to 2035, with "
            "thresholds that do not rise with prices.",
        ],
    },
}

#: A limit on the income tax before credits, from a bill of 2026.
TAX_LIMIT_VALIDATION_SCENARIOS_COMPARE = {
    "tf2026_income_tax_limit": {
        "description": "No income tax below $46,000 and a limit above it, S. 4083",
        "preset": "Working Americans' Tax Cut Act (Tax Cut Only)",
        "policy_factory": on_calendar_years(create_working_americans_tax_cut),
        "window_first_year": 2026,
        "official_source": "Tax Foundation",
        "benchmark_date": "2026-03",
        "benchmark_url": (
            "https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/"
        ),
        "calibrated_to_target": False,
        "notes": (
            "Section 2 of S. 4083: the income tax before credits may not exceed 25.5% of "
            "income above $46,000 for one person, $92,000 for couples and $64,400 for heads "
            "of household, for incomes up to 175% of those amounts, from 2026."
        ),
        "limitations": [
            "Penn Wharton Budget Model has $1,366.5B for the ten fiscal years from 2026 "
            "to 2035, where the calculator's page has $1,522.8B. The Budget Lab at Yale "
            "has about $1.6T.",
        ],
    },
}

#: A larger standard deduction, in a bill of 2026 with credits and higher rates beside it.
STANDARD_DEDUCTION_VALIDATION_SCENARIOS_COMPARE = {
    "tf2026_keep_your_pay_act": {
        "description": "$75,000 standard deduction, larger credits and higher top rates, S. 4042",
        "preset": "Keep Your Pay Act ($75,000 Standard Deduction)",
        "policy_factory": on_calendar_years(create_keep_your_pay_act),
        "window_first_year": 2026,
        "official_source": "Tax Foundation",
        "benchmark_date": "2026-03",
        "benchmark_url": (
            "https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/"
        ),
        "calibrated_to_target": False,
        "notes": (
            "S. 4042 from 2026: a standard deduction of $37,500 for one person and $75,000 for "
            "a couple, a monthly child credit that is paid out in full, a credit of 15.3% for "
            "workers without children, and rates of 41% and 43% in place of 35% and 37%."
        ),
        "limitations": [
            "Most of the gap is the child credit. Tax Foundation has $1,795B for it, the "
            "calculator $1,388B and Penn Wharton Budget Model $1,262B.",
            "Penn Wharton has $4,985B for the whole bill. It counts most of a year's tax cut in "
            "the next fiscal year. On that timing the calculator's three tax cuts would come to "
            "$6,476B, against its $6,431B. The Budget Lab at Yale has about $5.4T for the bill.",
        ],
    },
}

#: A higher rate for the tax on stock buybacks, as the President's 2025 budget had it.
BUYBACK_TAX_VALIDATION_SCENARIOS_COMPARE = {
    "jct2024_buyback_tax_4pct": {
        "description": "Tax on stock buybacks from 1% to 4%, in the 2025 budget",
        "preset": "4% Tax on Stock Buybacks",
        "policy_factory": create_buyback_tax_of_the_2025_budget,
        "window_first_year": 2025,
        "official_source": "Joint Committee on Taxation",
        "benchmark_date": "2024-10",
        "benchmark_url": (
            "https://www.crfb.org/sites/default/files/media/documents/CRFB_US%20Budget%20Watch%202024_"
            "The%20Fiscal%20Impact%20of%20the%20Harris%20and%20Trump%20Campaign%20Plans_Final_10062024.pdf"
        ),
        "calibrated_to_target": False,
        "notes": (
            "4% on buybacks after December 31, 2023, as the President's budget for fiscal "
            "year 2025 proposed. S. 4796, the bill behind the page, has the same rate and "
            "would start in 2027."
        ),
        "limitations": [
            "The Joint Committee's figure for three more points of tax comes to $7.9B a year. "
            "In 2022 it expected the first point alone to bring $8.6B a year over 2025-2031 "
            "(JCX-18-22). So it seems to expect companies to buy back far less at a rate of 4%, "
            "or to start from fewer buybacks than in 2022. It does not say which.",
            "The calculator lets companies buy back 21% less. For it to give $79B they would "
            "have to buy back 54% less.",
            "Other estimates of the same proposal over the same years are far apart: Treasury "
            "has $166.0B, Penn Wharton Budget Model $129B and Tax Foundation $78.9B, which "
            "leaves out a move from buybacks to dividends.",
            "The figure is second hand. The Committee for a Responsible Federal Budget prints "
            "it, and CBO says that it was $87B below the Treasury's.",
        ],
    },
}

ENFORCEMENT_VALIDATION_SCENARIOS_COMPARE = {
    "ira_enforcement": {
        "description": "The 2022 law's $80B for the IRS",
        "preset": "\U0001f50d IRS Funding in the 2022 Law (-$101B)",
        "policy_factory": functools.partial(
            create_ira_enforcement, edition=CBO_FEB_2024, start_year=2022
        ),
        "window_first_year": 2022,
        "official_source": "CBO, estimate of Public Law 117-169 (September 2022)",
        "benchmark_date": "2022-09",
        "benchmark_url": (
            "https://www.cbo.gov/system/files/2022-09/PL117-169_9-7-22.pdf"
        ),
        "calibrated_to_target": False,
        "notes": (
            "The $79.6B CBO expected the IRS to spend over FY2022-2031, and the tax "
            "it would collect."
        ),
        "limitations": [
            "The calculator follows CBO's account of its method from February 2024. CBO "
            "made this estimate 17 months earlier, with an older version.",
            "Nine tenths of the money counts as enforcement and operations support in "
            "every year, which is their share of the law's total. CBO's table gives one "
            "amount a year for all of the IRS.",
            "The return on a dollar includes only a modest amount that people pay "
            "because others are audited, as in CBO's 2024 report.",
        ],
    },
    "double_enforcement": {
        "description": "The 2025 budget's extra money for the IRS",
        "policy_factory": create_budget_2025_irs_funding,
        "expected_10yr": -236.7,
        "official_source": "President's budget for fiscal 2025, Table S-6",
        "benchmark_date": "2024-03",
        "benchmark_url": (
            "https://www.govinfo.gov/content/pkg/BUDGET-2025-BUD/pdf/"
            "BUDGET-2025-BUD-26.pdf"
        ),
        "calibrated_to_target": False,
        "notes": "$104.3B over FY2025-2034, to carry on from the 2022 law's money.",
        "limitations": [
            "The Treasury made this estimate and the calculator follows CBO, which "
            "expects less tax from each dollar. The same budget has taking back $20.2B "
            "of the 2022 law's money lose $126.6B of tax through 2034, where CBO had "
            "$20B lose $43.6B. On the plan's own $104.3B the budget expects $3.27 of "
            "tax for each dollar and the calculator $2.59.",
            "The budget does not say here what the money is for. The calculator counts "
            "it as taxpayer services and modernization until FY2030, because it brings "
            "in no tax before FY2029, and nine tenths of it as enforcement and support "
            "after that.",
        ],
    },
    "irs_money_restored": {
        "description": "Give the IRS $83.7B again, over FY2027-2032",
        "preset": "\U0001f50d Restore IRS Funding",
        "policy_factory": create_irs_funding_restored,
        "window_first_year": 2026,
        "official_source": "Committee for a Responsible Federal Budget",
        "benchmark_date": "2026-05",
        "benchmark_url": (
            "https://www.crfb.org/blogs/bill-would-raise-revenue-improving-tax-"
            "compliance"
        ),
        "calibrated_to_target": False,
        "notes": (
            "The amounts in the Stop CHEATERS Act (S. 4298), each spent a year later "
            "than the bill says."
        ),
        "limitations": [
            "The committee says the bill would likely lower deficits by $100B or more, "
            "and that past estimates suggest $100B to $200B. Those estimates are CBO's, "
            "and the calculator uses CBO's method, so the two are not independent.",
            "The Budget Lab at Yale puts the same bill at about $998B after its cost. It "
            "gives much more weight than CBO to what people pay because others are "
            "audited.",
            "The score starts from CBO's February 2026 projection of IRS money, which "
            "counts laws passed by 14 January 2026. The appropriations of 3 February "
            "2026 took back another $11.7B. Counting that would put the score between "
            "about -$103B and -$130B, depending on which years lose the money.",
        ],
    },
}


_DEDUCTION_LIMITATION = (
    "Claims are Treasury's counts of returns through the April 2026 deadline, "
    "printed as lower bounds. Late-filed returns, take-up growth and pay "
    "relabeled as tips or overtime are left out."
)


def _deduction_scenario(
    deduction: str, description: str, preset: str, *limitations: str
) -> dict:
    plans = "planning/lanes/REVIEW_temporary_deductions.md"
    if deduction in ("tips", "overtime"):
        plans += " and planning/lanes/REVIEW_who_claims_tips_and_overtime.md"
    return {
        "description": description,
        "preset": preset,
        "policy_factory": functools.partial(create_keep_temporary_deduction, deduction),
        "official_source": "CBO/JCT (pub. 61466, cost of extension)",
        "benchmark_date": "2025-08",
        "benchmark_url": "https://www.cbo.gov/publication/61466",
        "calibrated_to_target": False,
        "notes": (
            f"Worked out family by family from the claims for tax year 2025; {plans}."
        ),
        "limitations": [*limitations, _DEDUCTION_LIMITATION],
    }


DEDUCTION_VALIDATION_SCENARIOS_COMPARE = {
    "keep_tips_deduction": _deduction_scenario(
        "tips",
        "Keep the tips deduction after 2028",
        "\U0001f4cb Keep No Tax on Tips After 2028 ($52B)",
        "CBO's August 2025 figure predates the first filing season.",
    ),
    "keep_overtime_deduction": _deduction_scenario(
        "overtime",
        "Keep the overtime deduction after 2028",
        "\U0001f4cb Keep No Tax on Overtime After 2028 ($137B)",
        "CBO's August 2025 figure predates the first filing season.",
    ),
    "keep_senior_deduction": _deduction_scenario(
        "senior",
        "Keep the senior deduction after 2028",
        "\U0001f4cb Keep the Senior Deduction After 2028 ($129B)",
        "CBO's August 2025 figure predates the first filing season. The cost of "
        "every year is raised by 5%, so that 2025 matches the claims of about 35 "
        "million returns.",
        "Later estimates by Tax Foundation and the Tax Policy Center are also "
        "below the calculator's.",
    ),
    "keep_car_loan_deduction": _deduction_scenario(
        "car_loan",
        "Keep the car-loan interest deduction after 2028",
        "\U0001f4cb Keep the Car-Loan Interest Deduction After 2028 ($66B)",
        "Claims grow because each year adds another year of loans made after "
        "2024, and a new loan grows with prices. About 1.4 million returns claimed "
        "the deduction for 2025, "
        "far fewer than CBO and JCT's 2025 estimates imply.",
    ),
}


_SS_OPTION_LIMITATION = (
    "Dollars are the Social Security actuaries' 2026 rates times the Trustees' "
    "taxable payroll. CBO's figure rests on its 2024 projections."
)

SOCIAL_SECURITY_VALIDATION_SCENARIOS_COMPARE = {
    "ss_chained_cpi_cola": {
        "description": "Social Security COLA on the chained CPI",
        "preset": "\U0001f4b0 Social Security COLA on the Chained CPI (-$204B)",
        # CBO's option starts in January 2026, OCACT's in December 2027.
        "policy_factory": functools.partial(create_ss_chained_cpi_cola, years_early=2),
        "official_source": "CBO (pub. 60557), Option 27, Social Security line",
        "benchmark_date": "2024-12",
        "benchmark_url": "https://www.cbo.gov/budget-options/60919",
        "calibrated_to_target": False,
        "notes": (
            "OCACT provision A3 started two years early; planning/lanes/"
            "BL2_social_security_options.md."
        ),
        "limitations": [
            "The actuaries expect the chained index to run about 0.3 points a year "
            "below today's index. CBO expects 0.25 points.",
            "The calculator nets out lost income tax on benefits. CBO's line is "
            "benefits alone.",
            _SS_OPTION_LIMITATION,
        ],
    },
    "ss_cover_state_local": {
        "description": "Cover newly hired state and local workers",
        "preset": "\U0001f4b0 Cover New State and Local Workers (-$149B)",
        # CBO's option starts in January 2025, OCACT's in 2027.
        "policy_factory": functools.partial(create_ss_cover_state_local, years_early=2),
        "official_source": "CBO/JCT (pub. 60557), Option 63",
        "benchmark_date": "2024-12",
        "benchmark_url": "https://www.cbo.gov/budget-options/60952",
        "calibrated_to_target": False,
        "notes": (
            "OCACT provision F1 started two years early; planning/lanes/"
            "BL2_social_security_options.md."
        ),
        "limitations": [
            "What other taxes lose on lower pay is worked out here, as if the new "
            "workers earned what others below the maximum earn. CBO takes such an "
            "amount off and does not print its size.",
            _SS_OPTION_LIMITATION,
        ],
    },
}


def _carbon_tax_50_of_2019() -> CarbonTaxPolicy:
    """The page's tax from 2020, on the emissions and prices that EIA projected then."""
    policy = create_carbon_tax_50()
    policy.start_year = 2020
    policy.energy = "eia_2020"
    policy.calendar_years = True
    return policy


def _carbon_tax_of_cbos_option_61() -> CarbonTaxPolicy:
    """$25 a ton from January 2027, on the inputs of CBO's own model."""
    return CarbonTaxPolicy(
        name="Carbon tax of $25 a ton, rising 5% a year above inflation",
        description="CBO, Options for Reducing the Deficit: 2027 to 2036, Option 61",
        carbon_tax_per_ton=25.0,
        carbon_tax_growth_rate=0.05,
        rises_with_prices=True,
        energy="cbo_2026",
        taxes_other_gases=True,
        start_year=2027,
    )


def _vehicle_credits_ended_in_2025() -> ClimateEnergyPolicy:
    """The law of July 2025: no credit for a vehicle bought after September 30, 2025."""
    policy = create_repeal_ev_credits()
    policy.ended_from = 2026
    return policy


def _smaller_step_from_2027() -> ClimateEnergyPolicy:
    """Tax Foundation's Option 75 over its own ten years, which begin with 2027."""
    policy = create_halve_credits_left()
    policy.start_year = 2027
    return policy


CLIMATE_VALIDATION_SCENARIOS_COMPARE = {
    "halve_clean_energy_credits": {
        "description": "Halve the clean-electricity credits, end the ones for clean fuel and stored carbon",
        "preset": "\U0001f331 Halve the Clean-Electricity Credits, End Two Others (-$124B)",
        "policy_factory": on_calendar_years(_smaller_step_from_2027),
        "window_first_year": 2027,
        "official_source": "Tax Foundation, Options 3.0, Option 75",
        "benchmark_date": "2026-07",
        "benchmark_url": (
            "https://taxfoundation.org/tax-reform-guide/option/reform-green-energy-tax-credits/"
        ),
        "calibrated_to_target": False,
        "notes": (
            "From January 2027, half of what the Treasury's list of December 2026 has for clean "
            "electricity and running nuclear plants, and all of it for clean fuel and stored carbon."
        ),
        "limitations": [
            "Tax Foundation also ends the extra credit for plants in certain places and the rules on "
            "wages. The Treasury's list has no amount for either, so half of the whole cost stands "
            "for all of it.",
            "Its page does not say whether plants that already run lose a part of their credit, or "
            "whether the older credits for electricity are in. The calculator counts both.",
            "Tax Foundation's ten years are calendar years. This row counts the credits of the tax "
            "years 2027 to 2036, whenever the money moves.",
        ],
    },
    "repeal_ira_credits": {
        "description": "Repeal IRA clean-energy tax credits",
        "preset": "\U0001f331 Repeal IRA Clean Energy Credits (-$851B)",
        "policy_factory": create_repeal_ira_credits,
        "official_source": "Tax Foundation (May 2025 testimony)",
        "benchmark_date": "2025-05",
        "benchmark_url": (
            "https://taxfoundation.org/testimony/"
            "inflation-reduction-act-ira-green-energy-tax-credits/"
        ),
        "calibrated_to_target": False,
        "notes": (
            "Every credit of the 2022 law, at what the Treasury's list of November 2024 says it "
            "costs each year. Nobody earns one from January 2025."
        ),
        "limitations": [
            "The calculator also ends the credits for plants that already run. In Tax Foundation's "
            "estimate some costs go on for up to ten years, because those plants keep the credit "
            "for the electricity they make.",
            "Tax Foundation starts from the same list, so the two share their base. The gap shows "
            "what its model and the plants that keep their credit take off.",
            "Tax Foundation names no date from which the credits end. Its first year, 2025, "
            "already saves $53B, so this row ends them with January 2025.",
        ],
    },
    "carbon_tax_50": {
        "description": "Carbon tax at $50/ton with a 5% escalator",
        "preset": "\U0001f331 Carbon Tax \\$50/ton (-$1.88T)",
        "policy_factory": _carbon_tax_50_of_2019,
        "window_first_year": 2020,
        "official_source": "Tax Foundation (November 2019)",
        "benchmark_date": "2019-11",
        "benchmark_url": "https://taxfoundation.org/carbon-tax/",
        "calibrated_to_target": False,
        "notes": (
            "$50 a ton on CO2 from energy from 2020, rising 5% a year, on the emissions and "
            "prices that the Energy Information Administration projected in January 2020."
        ),
        "limitations": [
            "Tax Foundation has 80% of the emissions left in the first five years and 75% in "
            "the next five. The calculator works the response out from CBO's sensitivities.",
            "Tax Foundation takes 26% to 30% off for lower income and payroll taxes. The "
            "calculator takes off 21.6% to 24.5%, the shares for these years that the Joint "
            "Committee on Taxation published in February 2020.",
            "The page does not say whether its years are calendar or fiscal years. Its first "
            "year has a full year of the tax, so this row counts full calendar years.",
        ],
    },
    "carbon_tax_25_cbo_2026": {
        "description": "Carbon tax of $25 a ton from 2027, rising 5% a year above inflation",
        "expected_10yr": -980.6,
        "policy_factory": _carbon_tax_of_cbos_option_61,
        "window_first_year": 2027,
        "official_source": "CBO, Options for Reducing the Deficit: 2027 to 2036, Option 61",
        "benchmark_date": "2026-12",
        "benchmark_url": "https://www.cbo.gov/budget-options/63008",
        "calibrated_to_target": False,
        "notes": (
            "CBO's own tax, years and inputs. It rises faster than the tax on the $25 page, starts "
            "a year later and also covers some other gases. CBO works out with the same model "
            "how much CO2 is left, so a small gap shows that the model is used as CBO uses "
            "it. It does not show that the method is right."
        ),
        "limitations": [
            "The part of the tax that lower income and payroll taxes take back, and the part "
            "of a year that is paid in the same fiscal year, are the calculator's and not "
            "CBO's.",
        ],
    },
    "repeal_ev_credits": {
        "description": "End the credits for new, used and commercial clean vehicles",
        "preset": "\U0001f331 Repeal EV Credits (-$190B)",
        "policy_factory": _vehicle_credits_ended_in_2025,
        # Re-attributed in Phase E: the published score of terminating the
        # clean-vehicle credits is JCT's (JCX-35-25), not CBO's.
        "official_source": "Joint Committee on Taxation (JCX-35-25)",
        "benchmark_date": "2025-07",
        "benchmark_url": (
            "https://www.jct.gov/getattachment/"
            "eb21dc77-6439-4fc3-8f5d-fc23a8c377e0/x-35-25.pdf"
        ),
        "calibrated_to_target": False,
        "notes": (
            "The three credits for vehicles end (secs. 30D, 25E and 45W), and the other credits of "
            "the 2022 law stay. The amounts are the Treasury's, from its list of November 2024."
        ),
        "limitations": [
            "The Treasury's list has one line for vehicles, and its text names only the credit for "
            "new ones. The calculator reads the line as all three credits, which is an assumption.",
            "The law ended the credits for vehicles bought after September 30, 2025, and fiscal "
            "2026 began the next day. The calculator takes three quarters of the list's amount "
            "for that year, as on the page. The other quarter is $5.2 billion.",
            "The published figure is the sum of three JCT rows over FY2025-2034: sec. 25E "
            "($7,430M), sec. 30D ($77,829M) and sec. 45W ($104,516M). When the credits were "
            "enacted, JCT scored the three at $12.5B over FY2022-2031 (JCX-18-22).",
        ],
    },
}
