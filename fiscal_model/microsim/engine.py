
import math
from bisect import bisect_right
from collections.abc import Mapping
from copy import copy
from typing import Any, NamedTuple

import numpy as np
import pandas as pd

from ..credits_core import CTC_CURRENT_LAW, EITC_CURRENT_LAW
from .work_numbers import children_who_count, children_with_number, number_rules, without_number

#: Dependent age-band columns the credit rules read when the microdata file
#: carries them (:mod:`fiscal_model.microsim.data_builder`). When it does not
#: — a small fixture, or a file built before 2026-09 — the engine falls back to
#: the ``children`` column for both credits, which is the behaviour it had.
#: ``dependents_19_and_over`` are students to 23 and disabled children of any age.
_CTC_AGE_BANDS = ("dependents_under_6", "dependents_6_to_16")
_CTC_AGE_17_BAND = "dependents_age_17"
_EITC_AGE_BANDS = (
    "dependents_under_6",
    "dependents_6_to_16",
    "dependents_age_17",
    "dependents_age_18",
    "dependents_19_and_over",
)

#: Filing statuses. A frame without a ``head_of_household`` column has only the first two,
#: and an array that says whether a couple files is already in these codes.
SINGLE, MARRIED, HEAD_OF_HOUSEHOLD = 0, 1, 2



class IncomeTaxLimit(NamedTuple):
    """A limit on the income tax before credits, as in S. 4083.

    The tax may not exceed ``rate`` times the income above an exemption, for incomes
    below ``reach`` times the exemption.
    """

    rate: float
    reach: float
    joint: float
    head_of_household: float
    other: float


class MonthlyChildCredit(NamedTuple):
    """A child credit paid by the month, with the amounts of one year (H.R. 2763).

    ``amount`` is for a child aged 6 to 17. ``under_6`` and ``birth`` are multiples of it,
    for a child under 6 and for the month of birth. ``births`` is the number of births a
    year for each child under 6. The first phase-out leaves ``kept`` a child, and ``rate``
    is the share of the income above a threshold that a phase-out takes in a year. The bills ask
    for any taxpayer number, so every child counts, with a Social Security number or without.
    """

    amount: float
    under_6: float
    birth: float
    births: float
    kept: float
    first_married: float
    first_unmarried: float
    second_married: float
    second_unmarried: float
    rate: float

    def paid_in_the_year(self, df: pd.DataFrame) -> np.ndarray:
        """What each family gets in twelve months, in dollars."""
        under_6 = df["dependents_under_6"].to_numpy(dtype=float)
        older = df[["dependents_6_to_16", _CTC_AGE_17_BAND]].to_numpy(dtype=float).sum(axis=1)
        married = df["married"].to_numpy() == 1
        income = df["agi"].to_numpy(dtype=float)
        first = np.where(married, self.first_married, self.first_unmarried)
        second = np.where(married, self.second_married, self.second_unmarried)
        monthly_rate = self.rate / 12.0

        def month(allowance: np.ndarray) -> np.ndarray:
            down_to_the_kept_part = np.minimum(
                monthly_rate * np.minimum(np.maximum(0.0, income - first), second - first),
                allowance - self.kept * (under_6 + older),
            )
            down_to_nothing = monthly_rate * np.maximum(0.0, income - second)
            return np.asarray(
                np.maximum(0.0, allowance - down_to_the_kept_part - down_to_nothing)
            )

        allowance = self.amount * (older + self.under_6 * under_6)
        without_a_birth = month(allowance)
        with_a_birth = month(allowance + self.amount * (self.birth - self.under_6))
        return np.asarray(
            12.0 * without_a_birth + self.births * under_6 * (with_a_birth - without_a_birth)
        )


def filing_status(df: pd.DataFrame) -> np.ndarray:
    """:data:`SINGLE`, :data:`MARRIED` or :data:`HEAD_OF_HOUSEHOLD` for each return."""
    status = np.where(df['married'].to_numpy() == 1, MARRIED, SINGLE)
    if 'head_of_household' in df.columns:
        head = (df['head_of_household'].to_numpy() == 1) & (status == SINGLE)
        status = np.where(head, HEAD_OF_HOUSEHOLD, status)
    return status


class MicroTaxCalculator:
    """
    Vectorized tax calculator that processes individual tax units.
    This allows for capturing complex interactions (cliffs, phase-outs, AMT, SALT cap, EITC, NIIT)
    that aggregate models miss.

    Credit parameters come from :mod:`fiscal_model.credits_core`, which holds
    the statutory schedules, rather than being restated here. They used to be
    restated and the two copies had drifted: the engine applied a single
    21.06% EITC phase-out rate to every child count (the statutory childless
    rate is 7.65% and the one-child rate 15.98%) and carried a stale vintage of
    the maxima. Reading one source makes that class of drift impossible.
    """

    #: Every scalar parameter ``apply_reform`` may change. Snapshotted and
    #: restored wholesale so a reform key cannot be added without its restore.
    _REFORMABLE_SCALARS = (
        "ctc_amount",
        "ctc_amount_under_6",
        "ctc_qualifying_age",
        "ctc_child_needs_number",
        "ctc_parent_needs_number",
        "ctc_protected_amount",
        "ctc_phaseout_start_single",
        "ctc_phaseout_start_married",
        "ctc_phaseout_start_low_single",
        "ctc_phaseout_start_low_married",
        "ctc_phaseout_start_low_head",
        "ctc_fully_refundable",
        "actc_max_per_child",
        "actc_earned_threshold",
        "actc_phasein_rate",
        "salt_cap",
        "std_deduction_single",
        "std_deduction_married",
        "std_deduction_head",
        "additional_deduction_unmarried",
        "additional_deduction_married",
        "eitc_max_0_children",
        "eitc_max_1_child",
        "eitc_max_2_children",
        "eitc_max_3plus_children",
        "eitc_phasein_0_children",
        "eitc_phaseout_rate_0_children",
        "eitc_phaseout_start_single_0_children",
        "eitc_phaseout_start_married_0_children",
        "eitc_childless_min_age",
        "eitc_childless_max_age",
        "eitc_childless_min_age_student",
        "rebate_per_person",
        "rebate_phaseout_start_single",
        "rebate_phaseout_end_single",
        "rebate_phaseout_start_married",
        "rebate_phaseout_end_married",
        "rebate_phaseout_start_head",
        "rebate_phaseout_end_head",
        "amt_exemption_single",
        "amt_exemption_married",
        "charitable_value_cap",
        "mortgage_interest_limit",
        "income_tax_limit",
        "monthly_child_credit",
        "ordinary_rate_changes",
        "gains_rate_change",
    )

    #: The most a deducted dollar of gifts may save (None: no limit). Only a reform sets it.
    charitable_value_cap: float | None = None

    #: The most home mortgage interest a return may deduct, in dollars (None: today's limit, which
    #: is on the size of the loan). Zero ends the deduction. Only a reform sets it.
    mortgage_interest_limit: float | None = None

    #: The most a family may owe before credits (None: no limit). Only a reform sets it.
    income_tax_limit: IncomeTaxLimit | None = None

    #: A credit by the month in place of the child credit (None: there is none). Only a
    #: reform sets it.
    monthly_child_credit: MonthlyChildCredit | None = None

    #: Changes of the ordinary rates by points, (threshold, points) for each, and one of the
    #: rates on gains and dividends. They are part of the regular tax, so the credits and the
    #: minimum tax come after them. Only a reform sets them.
    ordinary_rate_changes: tuple[tuple[float, float], ...] = ()
    gains_rate_change: tuple[float, float] | None = None

    #: Rules on deductions that :func:`fiscal_model.microsim.year_law.calculator_in` sets for the
    #: years that have them. Without it none applies. They are the share of income that itemized
    #: gifts have to pass before they count, the gifts that a couple and anybody else may deduct
    #: beside the standard deduction, the share of itemized deductions that the top bracket takes
    #: back, and whether people of 65 and over have the deduction of the 2025 law.
    gift_floor: float = 0.0
    gift_limits: tuple[float, float] = (0.0, 0.0)
    top_bracket_limit: float = 0.0
    has_senior_deduction: bool = False

    def __init__(self, year: int = 2025):
        self.year = year

        # 2025 tax brackets (Rev. Proc. 2024-40), the same in CBO's tax parameters. Heads of
        # household share the single filer's rates.
        self.brackets_single: list[float] = [0, 11925, 48475, 103350, 197300, 250525, 626350]
        self.rates_single =    [0.10, 0.12,  0.22,   0.24,   0.32,   0.35,   0.37]

        self.brackets_mfj: list[float] = [0, 23850, 96950, 206700, 394600, 501050, 751600]
        self.rates_mfj =    [0.10, 0.12,  0.22,   0.24,   0.32,   0.35,   0.37]

        self.brackets_head: list[float] = [0, 17000, 64850, 103350, 197300, 250500, 626350]

        # Standard Deduction (2025)
        self.std_deduction_single: float = 15000
        self.std_deduction_married: float = 30000
        self.std_deduction_head: float = 22500
        # For each filer or spouse of 65 or more. A dependent's own return gets the larger of
        # a fixed amount and earnings plus a little, up to the usual deduction.
        self.additional_deduction_unmarried: float = 2000
        self.additional_deduction_married: float = 1600
        self.dependent_deduction_floor: float = 1350
        self.dependent_deduction_above_earnings: float = 450

        # CTC Parameters (2025), from CTC_CURRENT_LAW
        self.ctc_amount = CTC_CURRENT_LAW["credit_per_child"]
        # ARP paid $3,600 for children under 6 and $3,000 for the rest. Under
        # current law the two are the same, so this is a no-op until a reform
        # sets it.
        self.ctc_amount_under_6 = CTC_CURRENT_LAW["credit_per_child"]
        # Exclusive upper age bound for a qualifying child: 17 under current
        # law (children *under* 17), 18 under the ARP.
        self.ctc_qualifying_age = int(CTC_CURRENT_LAW["qualifying_age"])
        # Whose Social Security number the credit asks for (26 U.S.C. 24(h)(7)).
        self.ctc_child_needs_number = number_rules(year)["ctc_child_needs_number"]
        self.ctc_parent_needs_number = number_rules(year)["ctc_parent_needs_number"]
        self.ctc_phaseout_start_single = CTC_CURRENT_LAW["phase_out_start_single"]
        self.ctc_phaseout_start_married = CTC_CURRENT_LAW["phase_out_start_married"]
        self.ctc_phaseout_rate = CTC_CURRENT_LAW["phase_out_rate"]  # $50 per $1000
        # The ARP left the pre-existing $2,000 alone at the high thresholds and
        # phased *only the increment* down from $75k/$150k. ``ctc_protected``
        # is the per-child amount exempt from that lower phase-out; setting it
        # equal to the credit (the default) collapses to one phase-out, which
        # is current law.
        self.ctc_protected_amount = CTC_CURRENT_LAW["credit_per_child"]
        self.ctc_phaseout_start_low_single = CTC_CURRENT_LAW["phase_out_start_single"]
        self.ctc_phaseout_start_low_married = CTC_CURRENT_LAW["phase_out_start_married"]
        self.ctc_phaseout_start_low_head = CTC_CURRENT_LAW["phase_out_start_single"]
        # Refundability: under current law the CTC is partially refundable
        # (Additional CTC, capped per child and phased in on earnings). Under the
        # 2021 ARP it was made fully refundable (reform sets ctc_fully_refundable).
        self.ctc_fully_refundable = False
        self.actc_max_per_child = CTC_CURRENT_LAW["refundable_max"]
        self.actc_earned_threshold = CTC_CURRENT_LAW["refund_threshold"]
        self.actc_phasein_rate = CTC_CURRENT_LAW["refund_rate"]

        # SALT Cap (TCJA, 2017+). None = no cap; an object with ``caps_at`` (a
        # ``SaltCapYear``) sets a limit that varies with each return's AGI.
        self.salt_cap = 10000

        # AMT parameters (2025, IRC §55 as amended by TCJA). Exemption, phase-out
        # threshold and phase-out rate are Rev. Proc. 2024-40 sec. 3.11, as
        # transcribed in data_files/amt/statutory_amt_parameters.csv; the 26%/28%
        # breakpoint is CBO publication 53724's ``tp_amt_bracket_2_*`` for
        # CY2025, the same for single and joint filers. A test pins every value
        # here to those two tables (planning/lanes/R6c_...).
        self.amt_exemption_single = 88100
        self.amt_exemption_married = 137000
        self.amt_phaseout_threshold_single = 626350
        self.amt_phaseout_threshold_married = 1252700
        self.amt_phaseout_rate = 0.25
        self.amt_rate_1 = 0.26  # 26% up to amt_threshold
        self.amt_rate_2 = 0.28  # 28% above
        self.amt_threshold = 239100

        # EITC parameters, from EITC_CURRENT_LAW — the statutory schedule of
        # Rev. Proc. 2023-34 sec. 2.06 (tax year 2024). Every value below was
        # previously restated here and three groups of them were wrong: the
        # 1/2/3+ maxima were a stale vintage, the phase-out thresholds were a
        # stale vintage, and a single 21.06% phase-out rate was applied to all
        # four child counts when the statute sets 7.65% for childless filers
        # and 15.98% for one child.
        self.eitc_phasein_0_children = EITC_CURRENT_LAW[0]["phase_in_rate"]
        self.eitc_phasein_1_child = EITC_CURRENT_LAW[1]["phase_in_rate"]
        self.eitc_phasein_2_children = EITC_CURRENT_LAW[2]["phase_in_rate"]
        self.eitc_phasein_3plus_children = EITC_CURRENT_LAW[3]["phase_in_rate"]

        self.eitc_max_0_children = EITC_CURRENT_LAW[0]["max_credit"]
        self.eitc_max_1_child = EITC_CURRENT_LAW[1]["max_credit"]
        self.eitc_max_2_children = EITC_CURRENT_LAW[2]["max_credit"]
        self.eitc_max_3plus_children = EITC_CURRENT_LAW[3]["max_credit"]

        # Phase-out rates by child count. IRC sec. 32(b)(1).
        self.eitc_phaseout_rate_0_children = EITC_CURRENT_LAW[0]["phase_out_rate"]
        self.eitc_phaseout_rate_1_child = EITC_CURRENT_LAW[1]["phase_out_rate"]
        self.eitc_phaseout_rate_2_children = EITC_CURRENT_LAW[2]["phase_out_rate"]
        self.eitc_phaseout_rate_3plus_children = EITC_CURRENT_LAW[3]["phase_out_rate"]

        # Phase-out start thresholds (single/HOH)
        self.eitc_phaseout_start_single_0_children = EITC_CURRENT_LAW[0][
            "phase_out_start_single"
        ]
        self.eitc_phaseout_start_single_with_children = EITC_CURRENT_LAW[1][
            "phase_out_start_single"
        ]

        # Phase-out start thresholds (married)
        self.eitc_phaseout_start_married_0_children = EITC_CURRENT_LAW[0][
            "phase_out_start_married"
        ]
        self.eitc_phaseout_start_married_with_children = EITC_CURRENT_LAW[1][
            "phase_out_start_married"
        ]

        # Childless EITC age test, IRC sec. 32(c)(1)(A)(ii): at least 25 and
        # under 65. The ARP suspended the upper bound and moved the lower one
        # to 19 (24 for students); a reform expresses that by moving these.
        self.eitc_childless_min_age = 25
        self.eitc_childless_max_age = 65
        self.eitc_childless_min_age_student = 25

        # Per-person recovery rebate (IRC sec. 6428B, the ARP's third payment).
        # Zero under current law; a reform sets the amount and the band. It is
        # a per-*person* credit rather than a per-child one, which is why it
        # needs the dependent headcount rather than a qualifying-child count,
        # and it phases out linearly to zero across a narrow band rather than
        # at a rate per $1,000.
        self.rebate_per_person = 0.0
        self.rebate_phaseout_start_single = 75_000.0
        self.rebate_phaseout_end_single = 80_000.0
        self.rebate_phaseout_start_married = 150_000.0
        self.rebate_phaseout_end_married = 160_000.0
        self.rebate_phaseout_start_head = 112_500.0
        self.rebate_phaseout_end_head = 120_000.0

        # Medicare Surtax (NIIT) Parameters (3.8% on investment income)
        self.niit_rate = 0.038
        self.niit_threshold_single = 200000
        self.niit_threshold_married = 250000

        # Long-term capital gains & qualified dividend brackets (2025).
        # These income types are taxed at preferential rates, NOT the ordinary
        # brackets above, and "stack" on top of ordinary taxable income.
        self.ltcg_thresholds_single = [0, 48350, 533400]   # 0% / 15% / 20%
        self.ltcg_thresholds_married = [0, 96700, 600050]
        self.ltcg_thresholds_head = [0, 64750, 566700]
        self.ltcg_rates = [0.0, 0.15, 0.20]

    def _by_status(self, status: np.ndarray, name: str) -> np.ndarray:
        """A setting for each return. A head of household without one of their own has the
        single filer's, as with the minimum tax and the tax on investment income."""
        single = getattr(self, f'{name}_single')
        married = getattr(self, f'{name}_married')
        return np.array((single, married, getattr(self, f'{name}_head', single)))[status]

    @staticmethod
    def earned_income(df: pd.DataFrame) -> np.ndarray:
        """Wages and self-employment, which a loss cannot take below zero."""
        earned = np.zeros(len(df))
        for column in ('wages', 'self_employment'):
            if column in df.columns:
                earned = earned + df[column].to_numpy(dtype=float)
        return np.maximum(0.0, earned)

    def standard_deduction(self, df: pd.DataFrame) -> np.ndarray:
        """Each return's standard deduction, with the additions for age and the smaller one
        for a dependent where the file has the columns."""
        status = filing_status(df)
        deduction = self._by_status(status, 'std_deduction').astype(float)
        if 'claimed' in df.columns:
            own = np.maximum(
                self.dependent_deduction_floor,
                self.earned_income(df) + self.dependent_deduction_above_earnings,
            )
            deduction = np.where(df['claimed'] == 1, np.minimum(deduction, own), deduction)
        if 'age_spouse' in df.columns:
            older = (df['age_head'].to_numpy() >= 65).astype(int)
            older = older + (df['age_spouse'].to_numpy() >= 65)
            each = np.where(
                status == MARRIED,
                self.additional_deduction_married,
                self.additional_deduction_unmarried,
            )
            deduction = deduction + older * each
        return deduction

    def _beside_either(self, df: pd.DataFrame) -> np.ndarray:
        """What a return deducts whether or not it itemizes, but for the one for older people.

        A file of one year has the amounts in ``deductions_beside``
        (:func:`fiscal_model.microsim.year_law.households_in`).
        """
        if 'deductions_beside' not in df.columns:
            return np.zeros(len(df))
        return np.asarray(df['deductions_beside'].to_numpy(dtype=float))

    def _senior_deduction(self, df: pd.DataFrame) -> np.ndarray:
        """The deduction for people of 65 and over, which shrinks as income rises."""
        if not self.has_senior_deduction or 'age_spouse' not in df.columns:
            return np.zeros(len(df))
        from fiscal_model.additional_deductions import for_each_older_person

        married = df['married'].to_numpy() == 1
        older = (df['age_head'].to_numpy() >= 65).astype(float)
        older = older + (married & (df['age_spouse'].to_numpy() >= 65))
        agi = df['agi'].to_numpy(dtype=float)
        return np.asarray(older * for_each_older_person(self.year, agi, married))

    def _gifts_that_count(self, df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        """Each return's gifts as an itemized deduction and beside the standard deduction."""
        if 'charitable_deductions' not in df.columns:
            nothing = np.zeros(len(df))
            return nothing, nothing
        gifts = df['charitable_deductions'].to_numpy(dtype=float)
        floor = self.gift_floor * np.maximum(df['agi'].to_numpy(dtype=float), 0.0)
        limit = np.where(df['married'].to_numpy() == 1, *self.gift_limits)
        return np.maximum(gifts - floor, 0.0), np.minimum(gifts, limit)

    def calculate(
        self,
        pop: pd.DataFrame,
        salt_cap: int | None = None,
    ) -> pd.DataFrame:
        """
        Calculate tax liability for the population.

        Args:
            pop: DataFrame with columns: agi, wages, married, children, weight, age_head
                 Optional: itemized_deductions, investment_income
            salt_cap: Override SALT cap. None = no cap, 10000 = $10K cap (TCJA),
                or an object whose ``caps_at(agi)`` returns one limit per return.
        """
        df = pop.copy()

        if salt_cap is not None:
            active_salt_cap = salt_cap
        else:
            active_salt_cap = self.salt_cap

        # 1. Determine Standard Deduction. Since 2026 some gifts count beside it.
        gifts_itemized, gifts_beside = self._gifts_that_count(df)
        df.loc[:, 'gifts_beside_standard'] = gifts_beside
        df.loc[:, 'std_deduction'] = self.standard_deduction(df) + gifts_beside
        before_deductions = df['agi'] - self._beside_either(df) - self._senior_deduction(df)

        # 2. Handle Itemized vs Standard Deduction
        # ``itemized_deductions`` is the FULL itemized total (including uncapped
        # SALT). The SALT cap disallows the portion of SALT above the cap, which
        # must be removed from the itemized total — not just clipped on its own
        # column (the previous code clipped the column but never fed the cap into
        # the deduction, so the SALT cap had no effect on tax).
        if 'itemized_deductions' in df.columns:
            if 'state_and_local_taxes' not in df.columns:
                df.loc[:, 'state_and_local_taxes'] = 0
            salt_original = df['state_and_local_taxes'].copy()
            if active_salt_cap is not None:
                limit = (
                    active_salt_cap.caps_at(df['agi'].to_numpy(dtype=float))
                    if hasattr(active_salt_cap, 'caps_at')
                    else active_salt_cap
                )
                df.loc[:, 'state_and_local_taxes'] = df['state_and_local_taxes'].clip(upper=limit)

            disallowed_salt = salt_original - df['state_and_local_taxes']
            df.loc[:, 'itemized_after_salt_cap'] = df['itemized_deductions'] - disallowed_salt
            if self.mortgage_interest_limit is not None:
                df.loc[:, 'itemized_after_salt_cap'] -= np.maximum(
                    df['mortgage_interest'] - self.mortgage_interest_limit, 0.0
                )
            if 'charitable_deductions' in df.columns:
                df.loc[:, 'itemized_after_salt_cap'] -= (
                    df['charitable_deductions'] - gifts_itemized
                )
            # The minimum tax allows them all but the state and local taxes, and without the
            # limit in the top bracket.
            df.loc[:, 'itemized_in_amt'] = np.maximum(
                0.0, df['itemized_after_salt_cap'] - df['state_and_local_taxes']
            )
            in_top_bracket = np.maximum(
                before_deductions - self._bracket_floor(filing_status(df), -1), 0.0
            )
            df.loc[:, 'share_of_deduction_lost'] = np.where(
                in_top_bracket > df['itemized_after_salt_cap'], self.top_bracket_limit, 0.0
            )
            df.loc[:, 'itemized_after_salt_cap'] -= self.top_bracket_limit * np.minimum(
                df['itemized_after_salt_cap'], in_top_bracket
            )

            # Take max of standard vs (SALT-adjusted) itemized
            df.loc[:, 'deduction'] = np.maximum(df['std_deduction'], df['itemized_after_salt_cap'])
        else:
            df.loc[:, 'deduction'] = df['std_deduction']

        # 3. Taxable Income
        df.loc[:, 'taxable_income'] = np.maximum(0, before_deductions - df['deduction'])

        # 4. Income Tax (Vectorized Progressive Calculation). A change of the rates belongs
        #    here: what comes later has to see it.
        more_on_gains = self._gains_rate_change_tax(df)
        tax = self._calculate_income_tax_vectorized(df) + more_on_gains
        if self.income_tax_limit is not None:
            tax = np.minimum(tax, self._most_owed(df, self.income_tax_limit))
        df.loc[:, 'income_tax_before_credits'] = tax

        # 5. Credits. The CTC has a non-refundable part (offsets positive tax)
        #    and a refundable part (Additional CTC, or the whole credit under
        #    ARP). EITC is fully refundable. Refundable portions can drive tax
        #    below zero — i.e. produce a refund — so they are applied AFTER the
        #    AMT floor and the final result is NOT clipped at zero.
        ctc_total = self._calculate_ctc(df)
        eitc = self._calculate_eitc(df)
        rebate = self._calculate_rebate(df)
        df.loc[:, 'ctc_value'] = ctc_total
        df.loc[:, 'eitc_value'] = eitc
        df.loc[:, 'rebate_value'] = rebate

        # 6. AMT, then gross tax = higher of regular vs AMT (both >= 0).
        amt = self._calculate_amt(df, more_on_gains)
        df.loc[:, 'amt_tax'] = amt
        gross_tax = np.maximum(df['income_tax_before_credits'].values, amt)
        if self.charitable_value_cap is not None:
            gross_tax = gross_tax + self._gift_limit_tax(pop, active_salt_cap, df, gross_tax)

        # 7. Split the CTC into non-refundable (offsets tax) and refundable.
        ctc_nonref = np.minimum(ctc_total, gross_tax)
        leftover_ctc = ctc_total - ctc_nonref
        if self.ctc_fully_refundable:
            ctc_refundable = leftover_ctc
        else:
            under_6, older = self.ctc_qualifying_children(df)
            actc_cap = self.actc_max_per_child * (under_6 + older)
            earned_based = self.actc_phasein_rate * np.maximum(
                0, self.earned_income(df) - self.actc_earned_threshold
            )
            ctc_refundable = np.minimum(leftover_ctc, np.minimum(actc_cap, earned_based))

        # 8. Non-refundable credits floor tax at 0; refundable credits then apply
        #    and may produce a net refund (negative).
        tax_after_nonref = np.maximum(0, gross_tax - ctc_nonref)
        refundable_credits = eitc + ctc_refundable + rebate
        income_tax_final = tax_after_nonref - refundable_credits
        df.loc[:, 'income_tax_after_credits'] = income_tax_final
        df.loc[:, 'income_tax_final'] = income_tax_final

        # 9. Medicare Surtax (NIIT) - on investment income
        df.loc[:, 'niit_tax'] = self._calculate_niit(df)

        # 10. Total Tax (Income + NIIT). Not clipped at 0 — refundable credits
        #     legitimately yield negative tax (a refund).
        df.loc[:, 'final_tax'] = income_tax_final + df['niit_tax'].values

        # 12. Metrics
        df.loc[:, 'effective_tax_rate'] = np.where(df['agi'] > 0, df['final_tax'] / df['agi'], 0)

        return df

    def ctc_qualifying_children(self, df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        """Split CTC qualifying children into the under-6 and older bands.

        Returns ``(under_6, older)``, without the children who fail the law's rules on
        Social Security numbers. Falls back to ``(zeros, children)`` when
        the microdata carries no dependent age bands, which reproduces the
        engine's previous single-rate behaviour exactly.
        """
        children = df["children"].values.astype(float)
        if not all(band in df.columns for band in _CTC_AGE_BANDS):
            return np.zeros(len(df)), children

        def counted(band: str) -> np.ndarray:
            return children_who_count(
                df,
                band,
                child_needs_number=self.ctc_child_needs_number,
                parent_needs_number=self.ctc_parent_needs_number,
            )

        older = counted("dependents_6_to_16")
        if self.ctc_qualifying_age > 17 and _CTC_AGE_17_BAND in df.columns:
            older = older + counted(_CTC_AGE_17_BAND)
        return counted("dependents_under_6"), older

    def eitc_qualifying_children(self, df: pd.DataFrame) -> np.ndarray:
        """Count EITC qualifying children — IRC sec. 32(c)(3).

        A qualifying child is under 19, or under 24 and a full-time student.
        The engine used ``children`` (under 17), which undercounts the
        population by about 23% on the bundled CPS file. Falls back to
        ``children`` when the age bands are absent. A child without a Social
        Security number does not count (sec. 32(c)(3)(D)).
        """
        if not all(band in df.columns for band in _EITC_AGE_BANDS):
            return df["children"].values.astype(float)
        total = np.zeros(len(df))
        for band in _EITC_AGE_BANDS:
            total = total + children_with_number(df, band)
        return total

    def preferential_income(self, df: pd.DataFrame) -> np.ndarray:
        """Income taxed at the lower rates on long-term gains and qualified dividends.

        The household file says which part of the gains that is, in ``gains_at_lower_rates``
        (:mod:`fiscal_model.microsim.income_mix`). Its dividends are the qualified ones, and
        the others are with the interest. In a frame without that column all gains count, and
        in one without gains and dividends all income is taxed like wages.
        """
        pref = np.zeros(len(df))
        gains = 'gains_at_lower_rates' if 'gains_at_lower_rates' in df.columns else 'capital_gains'
        if gains in df.columns:
            pref = pref + np.maximum(0, df[gains].values)
        if 'dividend_income' in df.columns:
            pref = pref + np.maximum(0, df['dividend_income'].values)
        return pref

    def _bracket_floor(self, status: np.ndarray, index: int) -> np.ndarray:
        """Where the bracket ``index`` starts for each return."""
        floors = self.brackets_single[index], self.brackets_mfj[index], self.brackets_head[index]
        return np.array(floors)[status]

    def _gains_floor(self, status: np.ndarray, index: int) -> np.ndarray:
        """Where the rate ``index`` on gains and dividends starts for each return."""
        floors = (
            self.ltcg_thresholds_single[index],
            self.ltcg_thresholds_married[index],
            self.ltcg_thresholds_head[index],
        )
        return np.array(floors)[status]

    def _ordinary_schedule(self, status: int) -> list[tuple[float, float, float]]:
        """The ordinary brackets of one filing status, as (floor, end, rate).

        A change of the rates adds its points to every rate above its threshold. No rate
        goes below zero.
        """
        floors = (self.brackets_single, self.brackets_mfj, self.brackets_head)[status]
        starts = sorted({*floors, *(threshold for threshold, _ in self.ordinary_rate_changes)})
        schedule = []
        for start, end in zip(starts, [*starts[1:], math.inf], strict=True):
            rate = self.rates_single[bisect_right(floors, start) - 1]
            points = [more for threshold, more in self.ordinary_rate_changes if start >= threshold]
            schedule.append((start, end, max(0.0, rate + sum(points)) if points else rate))
        return schedule

    def _ordinary_bracket_tax(self, income: np.ndarray, status: np.ndarray) -> np.ndarray:
        """Ordinary progressive tax on an income array."""
        status = np.asarray(status).astype(int)
        tax = np.zeros(len(income))
        for which in (SINGLE, MARRIED, HEAD_OF_HOUSEHOLD):
            here = status == which
            amounts = income[here]
            owed = np.zeros(len(amounts))
            for floor, end, rate in self._ordinary_schedule(which):
                owed += np.clip(amounts - floor, 0, end - floor) * rate
            tax[here] = owed
        return tax

    def _ltcg_tax(
        self, ordinary_ti: np.ndarray, pref: np.ndarray, status: np.ndarray
    ) -> np.ndarray:
        """Preferential tax on capital gains/qualified dividends, stacked on top
        of ordinary taxable income (the LTCG bracket depends on total income)."""
        status = np.asarray(status).astype(int)
        thr0, thr1 = self._gains_floor(status, 1), self._gains_floor(status, 2)
        top = ordinary_ti + pref
        # Portion of the stacked gains band falling in the 15% and 20% zones
        amt_15 = np.clip(np.minimum(top, thr1) - np.maximum(ordinary_ti, thr0), 0, None)
        amt_20 = np.clip(top - np.maximum(ordinary_ti, thr1), 0, None)
        return amt_15 * self.ltcg_rates[1] + amt_20 * self.ltcg_rates[2]

    def _gains_rate_change_tax(self, df: pd.DataFrame) -> np.ndarray:
        """Extra tax from ``gains_rate_change``, points on the gains and dividends rates.

        Gains sit on top of ordinary taxable income, so the part that counts as
        above the threshold is the part stacked above it. A cut stops at zero:
        gains already taxed at 0% cannot be cut further.
        """
        if self.gains_rate_change is None:
            return np.zeros(len(df))
        threshold, change = self.gains_rate_change
        status = filing_status(df)
        taxable = np.maximum(0, df['taxable_income'].values)
        pref = np.minimum(self.preferential_income(df), taxable)
        ordinary = taxable - pref
        floors = [self._gains_floor(status, i) for i in range(len(self.ltcg_rates))]
        extra = np.zeros(len(df))
        for i, rate in enumerate(self.ltcg_rates):
            low = np.maximum(np.maximum(ordinary, floors[i]), threshold)
            high = taxable if i + 1 == len(floors) else np.minimum(taxable, floors[i + 1])
            extra += np.clip(high - low, 0, None) * (max(0.0, rate + change) - rate)
        return extra

    def _calculate_income_tax_vectorized(self, df: pd.DataFrame) -> np.ndarray:
        """Income tax = ordinary brackets on ordinary income + preferential
        brackets on long-term capital gains and qualified dividends."""
        status = filing_status(df)
        taxable_income = df['taxable_income'].values

        # Capital gains / qualified dividends are part of taxable income (via AGI);
        # tax them at preferential rates and the remainder at ordinary brackets.
        pref = np.minimum(self.preferential_income(df), np.maximum(0, taxable_income))
        ordinary_ti = np.maximum(0, taxable_income - pref)

        return self._ordinary_bracket_tax(ordinary_ti, status) + self._ltcg_tax(
            ordinary_ti, pref, status
        )

    def _gift_limit_tax(
        self, pop: pd.DataFrame, salt_cap: Any, today: pd.DataFrame, owed: np.ndarray
    ) -> np.ndarray:
        """What the limit on the worth of gifts takes from each family that itemizes.

        It counts dollar by dollar, as :func:`fiscal_model.charitable_gifts.price_gifts` does.
        Gifts come off after the other deductions, and the part of them that takes income out of
        the brackets above the limit saves the limit's rate at most. ``today`` and ``owed`` are
        the families and their tax before credits without the limit. A family takes the standard
        deduction where that is cheaper.

        The brackets here are the ordinary ones. Where the exemption of the minimum tax shrinks a
        dollar saves 39 to 42 cents below them too. With a limit of 28% that is next to nothing,
        and with one of 35% it is a quarter of the amount, which this leaves out.
        """
        limit, more = float(self.charitable_value_cap or 0.0), np.zeros(len(pop))
        if 'itemized_after_salt_cap' not in today.columns:
            return more
        status, counted = filing_status(pop), self._gifts_that_count(pop)[0]
        if self.mortgage_interest_limit is not None:
            # A family's interest and gifts are drawn apart and can add up to more than its list.
            interest = np.maximum(pop['mortgage_interest'] - self.mortgage_interest_limit, 0.0)
            others = pop['itemized_deductions'] - pop['state_and_local_taxes']
            counted = np.clip(others - interest, 0.0, counted).to_numpy(dtype=float)
        line = np.full(len(pop), np.inf)
        for which in (SINGLE, MARRIED, HEAD_OF_HOUSEHOLD):
            above = [low for low, _, rate in self._ordinary_schedule(which) if rate > limit]
            line = np.where(status == which, min(above, default=np.inf), line)
        itemizes = (today['itemized_after_salt_cap'] > today['std_deduction']).to_numpy()
        reached = itemizes & (counted > 0.0) & (pop['agi'].to_numpy(dtype=float) > line)
        if not reached.any():
            return more

        some, gifts, line, owed = pop[reached], counted[reached], line[reached], owed[reached]
        without_limit = copy(self)
        without_limit.charitable_value_cap = None
        itemized_only = copy(without_limit)
        for name in ('single', 'married', 'head'):
            setattr(itemized_only, f'std_deduction_{name}', 0.0)
        itemized_only.additional_deduction_married = 0.0
        itemized_only.additional_deduction_unmarried = 0.0
        itemized_only.gift_limits = (0.0, 0.0)

        def tax(calculator: MicroTaxCalculator, **columns: Any) -> tuple[np.ndarray, np.ndarray]:
            """Income above the limit's brackets, and the tax before credits."""
            run = calculator.calculate(some.assign(**columns), salt_cap)
            taxable = run['taxable_income'].to_numpy(dtype=float)
            ordinary = taxable - np.minimum(self.preferential_income(run), taxable)
            return np.maximum(ordinary - line, 0.0), np.maximum(
                run['income_tax_before_credits'].to_numpy(dtype=float), run['amt_tax'].to_numpy()
            )

        so_far, above_limit = np.zeros(len(some)), np.zeros(len(some))
        in_reach, before = tax(
            itemized_only, itemized_deductions=some['itemized_deductions'] - gifts
        )
        # Twice, because in the top bracket a dollar takes off less than a dollar of income.
        for everything in (False, False, True):
            if everything:
                up_to, after = gifts, owed
            else:
                up_to = np.minimum(so_far + in_reach, gifts)
                in_reach, after = tax(
                    itemized_only, itemized_deductions=some['itemized_deductions'] - gifts + up_to
                )
            above_limit += np.maximum(before - after - limit * (up_to - so_far), 0.0)
            so_far, before = up_to, after
        _, with_standard = tax(
            without_limit, itemized_deductions=0.0, state_and_local_taxes=0.0
        )
        more[reached] = np.minimum(above_limit, np.maximum(with_standard - owed, 0.0))
        return more

    def _most_owed(self, df: pd.DataFrame, limit: IncomeTaxLimit) -> np.ndarray:
        """What the limit leaves of the income tax at most; no bound above its reach.

        Income is AGI plus the Social Security benefits that are not taxed.
        """
        from fiscal_model.tax_exemption import untaxed_benefits

        agi = df['agi'].to_numpy(dtype=float)
        married = df['married'].to_numpy() == 1
        benefits = df['social_security'].to_numpy(dtype=float)
        income = agi + untaxed_benefits(agi, benefits, couple=married)
        head = filing_status(df) == HEAD_OF_HOUSEHOLD
        exemption = np.where(
            married, limit.joint, np.where(head, limit.head_of_household, limit.other)
        )
        most = limit.rate * np.maximum(0.0, income - exemption)
        return np.asarray(np.where(income < limit.reach * exemption, most, np.inf))

    def _ctc_reduction(self, agi: np.ndarray, start: np.ndarray) -> np.ndarray:
        """Statutory $50 per $1,000 (or fraction) of income above a threshold."""
        excess = np.maximum(0, agi - start)
        return np.ceil(excess / 1000) * self.ctc_phaseout_rate * 1000

    def _calculate_ctc(self, df: pd.DataFrame) -> np.ndarray:
        """Calculate Child Tax Credit with its one or two phase-outs.

        Current law has one: $50 per $1,000 of AGI above $200k/$400k. The ARP
        design has two, because it left the pre-existing $2,000 alone at those
        thresholds and phased only the increment down from $75k/$150k. The
        second tier is inert whenever ``ctc_protected_amount`` equals the
        credit, which is the default. A monthly credit replaces all of it.
        """
        if self.monthly_child_credit is not None:
            return self.monthly_child_credit.paid_in_the_year(df)
        agi = df['agi'].values
        status = filing_status(df)
        under_6, older = self.ctc_qualifying_children(df)

        gross = under_6 * self.ctc_amount_under_6 + older * self.ctc_amount
        protected = (under_6 + older) * self.ctc_protected_amount
        protected = np.minimum(protected, gross)
        bonus = gross - protected

        bonus_after = np.maximum(
            0,
            bonus - self._ctc_reduction(agi, self._by_status(status, 'ctc_phaseout_start_low')),
        )
        protected_after = np.maximum(
            0,
            protected - self._ctc_reduction(agi, self._by_status(status, 'ctc_phaseout_start')),
        )
        return protected_after + bonus_after

    def _calculate_eitc(self, df: pd.DataFrame) -> np.ndarray:
        """Calculate Earned Income Tax Credit (refundable).

        Three things this used to get wrong, all now read off the statutory
        schedule in ``credits_core``: the phase-out rate varied by child count
        (7.65 / 15.98 / 21.06 / 21.06 percent, not 21.06 throughout), the
        qualifying-child count is the EITC's own (under 19, or under 24 and a
        student) rather than the CTC's under-17 count, and childless filers
        must be at least 25 and under 65.
        """
        children = self.eitc_qualifying_children(df)
        agi = df['agi'].values
        married = df['married'].values
        earned = self.earned_income(df)

        # Only available to workers with earned income and a Social Security number
        # (sec. 32(m)), and never on the return of somebody's dependent.
        has_earned_income = (earned > 0) & ~without_number(df)
        if 'claimed' in df.columns:
            has_earned_income &= df['claimed'].to_numpy() == 0

        # Childless filers face an age test, which one spouse of a couple has
        # to meet. Filers with a qualifying child face none.
        childless_eligible = np.zeros(len(df), dtype=bool)
        for who in ('head', 'spouse'):
            if f'age_{who}' in df.columns:
                age = df[f'age_{who}'].to_numpy()
                from_age: np.ndarray | float = self.eitc_childless_min_age
                if f'student_{who}' in df.columns:
                    from_age = np.where(
                        df[f'student_{who}'].to_numpy() == 1,
                        self.eitc_childless_min_age_student,
                        self.eitc_childless_min_age,
                    )
                childless_eligible |= (age >= from_age) & (age < self.eitc_childless_max_age)

        phase_in = np.zeros(len(df))
        max_credit = np.zeros(len(df))
        phase_out_rate = np.zeros(len(df))

        mask_0 = (children == 0) & has_earned_income & childless_eligible
        phase_in[mask_0] = self.eitc_phasein_0_children
        max_credit[mask_0] = self.eitc_max_0_children
        phase_out_rate[mask_0] = self.eitc_phaseout_rate_0_children

        mask_1 = (children == 1) & has_earned_income
        phase_in[mask_1] = self.eitc_phasein_1_child
        max_credit[mask_1] = self.eitc_max_1_child
        phase_out_rate[mask_1] = self.eitc_phaseout_rate_1_child

        mask_2 = (children == 2) & has_earned_income
        phase_in[mask_2] = self.eitc_phasein_2_children
        max_credit[mask_2] = self.eitc_max_2_children
        phase_out_rate[mask_2] = self.eitc_phaseout_rate_2_children

        mask_3plus = (children >= 3) & has_earned_income
        phase_in[mask_3plus] = self.eitc_phasein_3plus_children
        max_credit[mask_3plus] = self.eitc_max_3plus_children
        phase_out_rate[mask_3plus] = self.eitc_phaseout_rate_3plus_children

        # Phase-in credit = min(earned income * phase_in_rate, max_credit)
        phasein_credit = np.minimum(earned * phase_in, max_credit)

        # Phase-out start threshold
        phaseout_start = np.where(
            married == 1,
            np.where(
                children > 0,
                self.eitc_phaseout_start_married_with_children,
                self.eitc_phaseout_start_married_0_children
            ),
            np.where(
                children > 0,
                self.eitc_phaseout_start_single_with_children,
                self.eitc_phaseout_start_single_0_children
            )
        )

        # Excess income for phase-out
        excess = np.maximum(0, agi - phaseout_start)

        # Phase-out credit = max_credit - (excess * phase_out_rate)
        # Use the max_credit from phase-in (where they plateau)
        return np.maximum(0, phasein_credit - excess * phase_out_rate)

    def household_persons(self, df: pd.DataFrame) -> np.ndarray:
        """People a per-person credit counts: filer(s) plus dependents.

        Uses ``dependent_count`` where the file carries it — the column the
        public loader used not to expose — and falls back to the under-17
        ``children`` count, which undercounts by about 25%.
        """
        married = df['married'].values
        if 'dependent_count' in df.columns:
            dependents = df['dependent_count'].values.astype(float)
        else:
            dependents = df['children'].values.astype(float)
        return 1.0 + married + dependents

    def _calculate_rebate(self, df: pd.DataFrame) -> np.ndarray:
        """Per-person recovery rebate, phased out linearly over a band.

        Zero unless a reform sets ``rebate_per_person``. The ARP's third
        payment phased from full to nothing across $75,000-$80,000 (single)
        and $150,000-$160,000 (joint) - a cliff steep enough that a rate
        per $1,000 of the kind the CTC uses misstates it, which is why this
        is a band rather than a rate. A dependent counts on the family's return
        and gets nothing on their own.
        """
        if not self.rebate_per_person:
            return np.zeros(len(df))
        agi = df['agi'].values
        status = filing_status(df)
        start = self._by_status(status, 'rebate_phaseout_start')
        end = self._by_status(status, 'rebate_phaseout_end')
        width = np.maximum(end - start, 1.0)
        remaining = np.clip((end - agi) / width, 0.0, 1.0)
        if 'claimed' in df.columns:
            remaining = remaining * (df['claimed'].to_numpy() == 0)
        return self.rebate_per_person * self.household_persons(df) * remaining

    def _calculate_amt(self, df: pd.DataFrame, more_on_gains: np.ndarray) -> np.ndarray:
        """Tentative minimum tax under IRC §55, with this calculator's amounts.

        ``more_on_gains`` is what a change of the rates on gains adds to the regular tax.

        - AMTI (§56(b)(1)): AGI less the itemized deductions the AMT allows, for a
          return that itemizes. Those are all but state and local taxes, without the
          limit of §68. The standard deduction and the one for people of 65 and over
          are not allowed. Gifts beside the standard deduction are, and so is what
          either kind of return may deduct.
        - Exemption (§55(d)): phased out by ``amt_phaseout_rate`` of AMTI above the
          threshold, which the law of July 2025 raises from 25% to 50% in 2026.
        - Rates (§55(b)(1)): 26% up to ``amt_threshold``, 28% above.
        - §55(b)(3): net capital gain and qualified dividends are taxed at the
          capital-gains rates inside the AMT, and the result may not exceed the
          flat 26/28% schedule on the whole base. So a change of those rates moves
          this tax too, and a change of the ordinary rates does not.

        Before R6c this was 26/28% on AGI minus an unphased exemption, which
        taxed gains at 28% and so bound on every return above $1.5M in the
        cell-calibrated microdata, zeroing their SALT-cap benefit.
        """
        agi = df['agi'].values.astype(float)
        status = filing_status(df)

        allowed = df['gifts_beside_standard'].to_numpy(dtype=float)
        if 'itemized_after_salt_cap' in df.columns:
            itemizing = df['itemized_after_salt_cap'].values > df['std_deduction'].values
            allowed = np.where(itemizing, df['itemized_in_amt'].to_numpy(dtype=float), allowed)
        amti = np.maximum(0.0, agi - self._beside_either(df) - allowed)

        exemption = self._by_status(status, 'amt_exemption')
        phaseout_start = self._by_status(status, 'amt_phaseout_threshold')
        exemption = np.maximum(
            0.0, exemption - self.amt_phaseout_rate * np.maximum(0.0, amti - phaseout_start)
        )
        base = np.maximum(0.0, amti - exemption)

        def flat(x: np.ndarray) -> np.ndarray:
            return (
                np.minimum(x, self.amt_threshold) * self.amt_rate_1
                + np.maximum(0.0, x - self.amt_threshold) * self.amt_rate_2
            )

        pref = np.minimum(self.preferential_income(df), base)
        ordinary = base - pref
        with_pref_rates = flat(ordinary) + self._ltcg_tax(ordinary, pref, status) + more_on_gains
        return np.asarray(np.minimum(flat(base), with_pref_rates))

    def _calculate_niit(self, df: pd.DataFrame) -> np.ndarray:
        """Calculate Net Investment Income Tax (3.8% surtax)."""
        married = df['married'].values

        # Check if investment_income column exists
        if 'investment_income' in df.columns:
            investment_income = df['investment_income'].values
        else:
            # Estimate from interest, dividends, capital gains, etc.
            investment_income = (
                df.get('interest_income', pd.Series(0, index=df.index)).values +
                df.get('dividend_income', pd.Series(0, index=df.index)).values +
                df.get('capital_gains', pd.Series(0, index=df.index)).values
            )

        agi = df['agi'].values

        # NIIT threshold
        niit_threshold = np.where(
            married == 1,
            self.niit_threshold_married,
            self.niit_threshold_single
        )

        # NIIT applies to lesser of (1) investment income or (2) excess of AGI over threshold
        investable_income = np.maximum(0, agi - niit_threshold)
        taxable_investment = np.minimum(investment_income, investable_income)

        niit = taxable_investment * self.niit_rate

        return niit

    @staticmethod
    def _changes_of_ordinary_rates(reforms: Mapping[str, Any]) -> tuple[tuple[float, float], ...]:
        """The changes of the ordinary rates that ``reforms`` names, as (threshold, points)."""
        changes = tuple(reforms.get('ordinary_rate_changes', ()))
        if (
            'income_rate_change' in reforms
            and reforms.get('income_rate_change_base', 'ordinary') == 'ordinary'
        ):
            threshold = float(reforms.get('income_rate_change_threshold', 0.0) or 0.0)
            changes += ((threshold, float(reforms['income_rate_change'])),)
        return changes

    @staticmethod
    def _added_tax(df: pd.DataFrame, reforms: Mapping[str, Any]) -> np.ndarray:
        """The taxes in ``reforms`` that come on top of the income tax.

        They are on all taxable income or on AGI, gains and dividends included. No credit
        reduces them, and the minimum tax does not count them.
        """
        income = {
            'taxable': np.maximum(0, df['taxable_income'].values),
            'agi': np.maximum(0, df['agi'].values),
        }
        added = np.zeros(len(df))
        base = reforms.get('income_rate_change_base', 'ordinary')
        if base not in ('ordinary', *income):
            raise ValueError(f"Unknown income_rate_change_base {base!r}")
        if 'income_rate_change' in reforms and base != 'ordinary':
            threshold = float(reforms.get('income_rate_change_threshold', 0.0) or 0.0)
            added += np.maximum(0, income[base] - threshold) * float(reforms['income_rate_change'])
        for points, joint, other in reforms.get('income_surtax_steps', ()):
            floor = np.where(df['married'].values == 1, joint, other)
            added += points * np.maximum(0, income['agi'] - floor)
        return added

    def apply_reform(self, pop: pd.DataFrame, reforms: dict) -> pd.DataFrame:
        """
        Apply policy reforms and calculate.

        Args:
            pop: Population DataFrame
            reforms: Dict of parameter overrides:
                - 'rate_changes': dict of bracket_index: new_rate (single brackets)
                - 'rate_changes_mfj': dict of bracket_index: new_rate (MFJ brackets)
                - 'ctc_amount': new CTC amount
                - 'ctc_amount_under_6': separate amount for children under 6
                - 'ctc_qualifying_age': exclusive upper age bound (17 or 18)
                - 'ctc_child_needs_number' / 'ctc_parent_needs_number': whether the child
                  and the taxpayer (or one spouse) need a Social Security number
                - 'ctc_protected_amount': per-child amount exempt from the
                  lower phase-out (the ARP's two-tier design)
                - 'ctc_phaseout_start_single' / '_married': high-tier starts
                - 'ctc_phaseout_start_low_single' / '_married' / '_head': low-tier
                  starts (a head of household takes the single one if it has none)
                - 'ctc_fully_refundable': ARP-style full refundability
                - 'actc_max_per_child' / 'actc_earned_threshold' /
                  'actc_phasein_rate': the partial-refundability schedule
                - 'eitc_childless_max_credit': childless-only maximum
                - 'eitc_childless_phasein_rate' / '_phaseout_rate'
                - 'eitc_childless_phaseout_start_single' / '_married'
                - 'eitc_childless_min_age' / '_max_age': the age test
                - 'eitc_childless_min_age_student': the same for full-time students
                - 'rebate_per_person': per-person recovery rebate
                - 'rebate_phaseout_start_single' / '_end_single' and the
                  married and head pairs: the band the rebate phases out across
                - 'salt_cap': new SALT cap (None = uncapped; a ``SaltCapYear``
                  for a limit that shrinks with income)
                - 'ordinary_schedule': a whole ordinary rate schedule,
                  ``{'single': floors, 'married': floors, 'head': floors, 'rates': rates}``
                - 'std_deductions': the standard deduction, (single, married, head)
                - 'additional_deductions': more for each filer of 65 or older, (unmarried,
                  married)
                - 'std_deduction_bonus': additional std deduction
                - 'new_top_rate': override top marginal rate
                - 'income_rate_change': rate change above income_rate_change_threshold
                - 'income_rate_change_threshold': threshold for that change
                - 'income_rate_change_base': the income it applies to. 'ordinary'
                  taxable income (the default) changes the rates of the brackets. All
                  'taxable' income including gains and dividends, or 'agi', makes it an
                  added tax, which the credits and the minimum tax leave alone
                - 'ordinary_rate_changes': the changes of the ordinary rates of several
                  proposals, (threshold, points) for each
                - 'income_surtax_steps': points added on AGI above a threshold, one
                  (points, threshold of a married couple, threshold of anybody
                  else) for each step
                - 'capital_gains_rate_change' / '_threshold': change in the rates
                  on gains and dividends stacked above the threshold
                - 'eitc_expansion': multiplier for EITC amounts (e.g., 1.5)
                - 'amt_exemption_adjustment': adjustment to AMT exemption
                - 'charitable_value_cap': most a dollar of gifts may save (0.28)
                - 'mortgage_interest_limit': most home mortgage interest a return may
                  deduct, in dollars (0 ends the deduction)
                - 'income_tax_limit': an :class:`IncomeTaxLimit`
                - 'monthly_child_credit': a :class:`MonthlyChildCredit`

        Returns:
            Calculated DataFrame with reform applied
        """
        # Save original state. The bracket/rate lists are mutated in place, so
        # they are copied; every other reformable parameter is a scalar and is
        # snapshotted by name, which is what stops a new reform key from being
        # added without a matching restore.
        original_brackets_single = self.brackets_single.copy()
        original_rates_single = self.rates_single.copy()
        original_brackets_mfj = self.brackets_mfj.copy()
        original_brackets_head = self.brackets_head.copy()
        original_rates_mfj = self.rates_mfj.copy()
        original_scalars = {
            name: getattr(self, name) for name in self._REFORMABLE_SCALARS
        }

        try:
            # Apply rate changes (single)
            if 'rate_changes' in reforms:
                for idx, new_rate in reforms['rate_changes'].items():
                    if 0 <= idx < len(self.rates_single):
                        self.rates_single[idx] = new_rate

            # Apply rate changes (MFJ)
            if 'rate_changes_mfj' in reforms:
                for idx, new_rate in reforms['rate_changes_mfj'].items():
                    if 0 <= idx < len(self.rates_mfj):
                        self.rates_mfj[idx] = new_rate

            # Apply new top rate (overrides both single and MFJ)
            if 'new_top_rate' in reforms:
                self.rates_single[-1] = reforms['new_top_rate']
                self.rates_mfj[-1] = reforms['new_top_rate']

            if 'ordinary_schedule' in reforms:
                schedule = reforms['ordinary_schedule']
                self.brackets_single = list(schedule['single'])
                self.brackets_mfj = list(schedule['married'])
                self.brackets_head = list(schedule['head'])
                self.rates_single = list(schedule['rates'])
                self.rates_mfj = list(schedule['rates'])

            # Apply CTC change. ``ctc_amount`` on its own also moves the
            # under-6 amount and the protected amount, so a plain "raise the
            # credit to X" reform keeps a single-tier, single-amount CTC unless
            # the caller asks for the ARP's structure explicitly.
            if 'ctc_amount' in reforms:
                self.ctc_amount = reforms['ctc_amount']
                self.ctc_amount_under_6 = reforms['ctc_amount']
                self.ctc_protected_amount = reforms['ctc_amount']

            for key in (
                'rebate_per_person',
                'rebate_phaseout_start_single',
                'rebate_phaseout_end_single',
                'rebate_phaseout_start_married',
                'rebate_phaseout_end_married',
                'rebate_phaseout_start_head',
                'rebate_phaseout_end_head',
                'ctc_amount_under_6',
                'ctc_child_needs_number',
                'ctc_parent_needs_number',
                'ctc_protected_amount',
                'ctc_phaseout_start_single',
                'ctc_phaseout_start_married',
                'ctc_phaseout_start_low_single',
                'ctc_phaseout_start_low_married',
                'ctc_phaseout_start_low_head',
                'actc_max_per_child',
                'actc_earned_threshold',
                'actc_phasein_rate',
                'eitc_childless_min_age',
                'eitc_childless_max_age',
                'eitc_childless_min_age_student',
            ):
                if key in reforms:
                    setattr(self, key, float(reforms[key]))
            if 'ctc_phaseout_start_low_head' not in reforms:
                # A credit that names one amount for the unmarried means it for heads of
                # household too.
                self.ctc_phaseout_start_low_head = float(
                    reforms.get('ctc_phaseout_start_low_single', self.ctc_phaseout_start_low_head)
                )

            if 'ctc_qualifying_age' in reforms:
                self.ctc_qualifying_age = int(reforms['ctc_qualifying_age'])

            # Apply CTC full refundability (e.g. 2021 ARP)
            if 'ctc_fully_refundable' in reforms:
                self.ctc_fully_refundable = bool(reforms['ctc_fully_refundable'])

            # Apply SALT cap
            if 'salt_cap' in reforms:
                self.salt_cap = reforms['salt_cap']

            # Apply standard deduction bonus
            if 'std_deductions' in reforms:
                (
                    self.std_deduction_single,
                    self.std_deduction_married,
                    self.std_deduction_head,
                ) = reforms['std_deductions']
            if 'additional_deductions' in reforms:
                (
                    self.additional_deduction_unmarried,
                    self.additional_deduction_married,
                ) = reforms['additional_deductions']
            if 'std_deduction_bonus' in reforms:
                bonus = reforms['std_deduction_bonus']
                self.std_deduction_single += bonus
                self.std_deduction_married += bonus
                self.std_deduction_head += bonus

            # Apply EITC expansion (a multiplier on every child count).
            if 'eitc_expansion' in reforms:
                multiplier = reforms['eitc_expansion']
                self.eitc_max_0_children = int(self.eitc_max_0_children * multiplier)
                self.eitc_max_1_child = int(self.eitc_max_1_child * multiplier)
                self.eitc_max_2_children = int(self.eitc_max_2_children * multiplier)
                self.eitc_max_3plus_children = int(self.eitc_max_3plus_children * multiplier)

            # Childless-only EITC reform. A childless expansion is not a
            # multiple of the whole schedule — the ARP tripled the childless
            # maximum and left the with-children maxima untouched — so it gets
            # its own keys rather than being folded into ``eitc_expansion``.
            if 'eitc_childless_max_credit' in reforms:
                self.eitc_max_0_children = float(reforms['eitc_childless_max_credit'])
            if 'eitc_childless_phasein_rate' in reforms:
                self.eitc_phasein_0_children = float(
                    reforms['eitc_childless_phasein_rate']
                )
            if 'eitc_childless_phaseout_rate' in reforms:
                self.eitc_phaseout_rate_0_children = float(
                    reforms['eitc_childless_phaseout_rate']
                )
            if 'eitc_childless_phaseout_start_single' in reforms:
                self.eitc_phaseout_start_single_0_children = float(
                    reforms['eitc_childless_phaseout_start_single']
                )
            if 'eitc_childless_phaseout_start_married' in reforms:
                self.eitc_phaseout_start_married_0_children = float(
                    reforms['eitc_childless_phaseout_start_married']
                )

            # Apply AMT exemption adjustment
            if 'amt_exemption_adjustment' in reforms:
                adj = reforms['amt_exemption_adjustment']
                self.amt_exemption_single += adj
                self.amt_exemption_married += adj

            if 'charitable_value_cap' in reforms:
                self.charitable_value_cap = float(reforms['charitable_value_cap'])

            if 'mortgage_interest_limit' in reforms:
                self.mortgage_interest_limit = float(reforms['mortgage_interest_limit'])

            if 'income_tax_limit' in reforms:
                self.income_tax_limit = reforms['income_tax_limit']

            if 'monthly_child_credit' in reforms:
                self.monthly_child_credit = reforms['monthly_child_credit']

            self.ordinary_rate_changes = self._changes_of_ordinary_rates(reforms)
            if 'capital_gains_rate_change' in reforms:
                self.gains_rate_change = (
                    float(reforms.get('capital_gains_rate_change_threshold', 0.0) or 0.0),
                    float(reforms['capital_gains_rate_change']),
                )

            # Calculate with reforms
            result = self.calculate(pop, salt_cap=self.salt_cap)
            added = self._added_tax(result, reforms)
            if added.any():
                # Do NOT floor at zero: the added tax is zero below its
                # threshold, so this must not wipe out refundable-credit refunds
                # for low earners (the bug that made a $400K+ increase appear to
                # raise taxes on the bottom quintile).
                result.loc[:, 'income_tax_final'] = result['income_tax_final'].values + added
                result.loc[:, 'final_tax'] = (
                    result['income_tax_final'].values + result['niit_tax'].values
                )
                effective_tax_rate = np.zeros(len(result))
                np.divide(
                    result['final_tax'].values,
                    result['agi'].values,
                    out=effective_tax_rate,
                    where=result['agi'].values > 0,
                )
                result.loc[:, 'effective_tax_rate'] = effective_tax_rate

            return result

        finally:
            # Restore original state
            self.brackets_single = original_brackets_single
            self.rates_single = original_rates_single
            self.brackets_mfj = original_brackets_mfj
            self.brackets_head = original_brackets_head
            self.rates_mfj = original_rates_mfj
            for name, value in original_scalars.items():
                setattr(self, name, value)

    def run_reform(self, pop: pd.DataFrame, reform_func) -> pd.DataFrame:
        """
        Run the calculator with a modified parameter set (reform).
        Legacy interface - converts function to dict-based apply_reform.
        """
        # Save original state
        original_state = {
            'ctc_amount': self.ctc_amount,
            'salt_cap': self.salt_cap,
        }

        # Apply reform (function that modifies self)
        reform_func(self)

        # Calculate
        res = self.calculate(pop, salt_cap=self.salt_cap)

        # Restore state
        for key, val in original_state.items():
            setattr(self, key, val)

        return res

