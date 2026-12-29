"""
Fiscal policy scoring engine.
"""

import logging
from collections.abc import Callable
from typing import Any

import numpy as np

from . import amt_on_rate_changes, cbo_income_detail, projections_by_date
from .amt import AMTPolicy
from .baseline import BaselineProjection, CBOBaseline
from .constants import (
    ASYMMETRY_HIGH,
    ASYMMETRY_LOW,
    BASE_UNCERTAINTY,
    DYNAMIC_UNCERTAINTY_FACTOR,
    SPENDING_UNCERTAINTY_FACTOR,
    TAX_UNCERTAINTY_FACTOR,
    UNCERTAINTY_GROWTH_PER_YEAR,
)
from .corporate import CorporateTaxPolicy
from .credits import TaxCreditPolicy
from .economics import DynamicEffects, EconomicModel
from .edition import current_edition
from .estate import EstateTaxPolicy
from .payroll import PayrollTaxPolicy
from .policies import (
    CapitalGainsPolicy,
    Policy,
    PolicyPackage,
    PolicyType,
    SpendingPolicy,
    TaxPolicy,
    TransferPolicy,
)
from .ptc import PremiumTaxCreditPolicy
from .receipts_timing import EarlySales, TaxYears, TimedPart
from .scoring_result import ScoringResult
from .tax_expenditures import TaxExpenditurePolicy

logger = logging.getLogger(__name__)

_INCOME_INDEX_FALLBACKS_LOGGED: set[tuple[str, str]] = set()


def _log_income_index_fallback(vintage_key: str, series: str) -> None:
    """Say, once per vintage and series, that the GDP index stood in."""
    key = (str(vintage_key), str(series))
    if key in _INCOME_INDEX_FALLBACKS_LOGGED:
        return
    _INCOME_INDEX_FALLBACKS_LOGGED.add(key)
    logger.info(
        "No CBO %s projection for baseline vintage %r; the SOI income base is "
        "projected on the vintage's nominal-GDP index instead.",
        series,
        vintage_key or "(none)",
    )


def cbo_income_ratio(
    baseline: Any, from_year: int, to_year: int, income_measure: str | None = None
) -> float:
    """CBO's own income-base growth between two years on ``baseline``, or 0.0.

    ``0.0`` means the baseline carries no CBO projection of this base (a
    hand-built projection, or a vintage with no transcribed edition), which is
    the signal :func:`income_base_ratio` falls back to the GDP index on.
    """
    income_index = getattr(baseline, "income_base_index", None)
    if income_index is None:
        return 0.0
    series = cbo_income_detail.series_for_income_measure(income_measure)
    anchor = income_index(int(from_year), series)
    scored = income_index(int(to_year), series)
    if anchor > 0 and scored > 0:
        return float(scored / anchor)
    return 0.0


def nominal_gdp_ratio(baseline: Any, from_year: int, to_year: int) -> float:
    """The vintage's nominal-GDP index between two years, or 1.0 without one."""
    anchor = baseline.nominal_income_index(int(from_year))
    if anchor <= 0:
        return 1.0
    scored = baseline.nominal_income_index(int(to_year))
    if scored <= 0:
        return 1.0
    return float(scored / anchor)


def income_base_ratio(
    baseline: Any, from_year: int, to_year: int, income_measure: str | None = None
) -> float:
    """The growth factor the scorer applies to an SOI base between two years.

    One function, so the scorer and every caption that explains its number read
    the same ratio. CBO's own projection of the base where the vintage has one
    (lane B2a), else the vintage's nominal-GDP index exactly as before, logged.

    A comparison with a score made on an older projection takes ``to_year`` as that
    projection had it. ``from_year`` is the year of the IRS tables, which is history.
    """
    ratio = cbo_income_ratio(baseline, from_year, to_year, income_measure)
    if ratio <= 0:
        _log_income_index_fallback(
            getattr(baseline, "baseline_vintage_key", ""),
            cbo_income_detail.series_for_income_measure(income_measure),
        )
        ratio = nominal_gdp_ratio(baseline, from_year, to_year)
    older = getattr(baseline, "incomes_vintage", "")
    return ratio * projections_by_date.income_factor(older, int(to_year)) if older else ratio


def income_per_return_ratio(
    baseline: Any, from_year: int, to_year: int, income_measure: str | None = None
) -> float:
    """Growth of income per return: the base's growth without the growth in returns.

    A threshold in dollars is compared with what one return reports. The number of
    returns grows too, and that part of the base's growth moves nobody across it.
    A baseline without CBO's count of returns gives the growth of the base.
    """
    total = income_base_ratio(baseline, from_year, to_year, income_measure)
    index = getattr(baseline, "income_base_index", None)
    if index is None:
        return total
    before = index(int(from_year), cbo_income_detail.RETURNS)
    after = index(int(to_year), cbo_income_detail.RETURNS)
    if before <= 0 or after <= 0:
        return total
    return float(total * before / after)


class FiscalPolicyScorer:
    """
    Main scoring engine for fiscal policy analysis.
    """

    def __init__(
        self,
        baseline: BaselineProjection | None = None,
        start_year: int = 2025,
        use_real_data: bool = True,
    ):
        self.start_year = start_year
        self.use_real_data = use_real_data

        if baseline is None:
            generator = CBOBaseline(start_year=start_year, use_real_data=use_real_data)
            self.baseline = generator.generate()
        else:
            self.baseline = baseline

        self.economic_model = EconomicModel(self.baseline)
        self._policy_handlers: tuple[
            tuple[type[Policy], Callable[[Policy, int], tuple[np.ndarray, np.ndarray, np.ndarray]]],
            ...,
        ] = (
            (TaxPolicy, self._score_tax_policy_branch),
            (SpendingPolicy, self._score_spending_policy_branch),
            (TransferPolicy, self._score_transfer_policy_branch),
        )
        self._growth_tax_policy_handlers: tuple[tuple[type[TaxPolicy], float, bool], ...] = (
            (CorporateTaxPolicy, 0.04, True),
            (TaxCreditPolicy, 0.03, False),
            (EstateTaxPolicy, 0.03, False),
            (PayrollTaxPolicy, 0.04, False),
            (AMTPolicy, 0.03, False),
            (PremiumTaxCreditPolicy, 0.04, False),
            (TaxExpenditurePolicy, -1.0, False),
        )

    def _score_tax_policy_branch(
        self,
        policy: Policy,
        n_years: int,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        tax_policy = policy
        if not isinstance(tax_policy, TaxPolicy):
            raise TypeError(f"Expected TaxPolicy, got {type(policy).__name__}")
        static_revenue, behavioral = self._score_tax_policy(tax_policy)
        spending = np.zeros(n_years)
        for idx, year in enumerate(self.baseline.years):
            if tax_policy.is_active(year):
                spending[idx] = tax_policy.outlay_effect_for_year(int(year))
        return static_revenue, spending, behavioral

    def _score_spending_policy_branch(
        self,
        policy: Policy,
        n_years: int,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        spending_policy = policy
        if not isinstance(spending_policy, SpendingPolicy):
            raise TypeError(f"Expected SpendingPolicy, got {type(policy).__name__}")
        return np.zeros(n_years), self._score_spending_policy(spending_policy), np.zeros(n_years)

    def _score_transfer_policy_branch(
        self,
        policy: Policy,
        n_years: int,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        transfer_policy = policy
        if not isinstance(transfer_policy, TransferPolicy):
            raise TypeError(f"Expected TransferPolicy, got {type(policy).__name__}")
        return np.zeros(n_years), self._score_transfer_policy(transfer_policy), np.zeros(n_years)

    def _score_cost_estimate_policy_branch(
        self,
        policy: Policy,
        n_years: int,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        if not hasattr(policy, "estimate_cost_effect"):
            raise TypeError(
                f"Unsupported policy type '{type(policy).__name__}'. "
                "Expected TaxPolicy, SpendingPolicy, TransferPolicy, or a policy "
                "implementing estimate_cost_effect()."
            )

        revenue = np.zeros(n_years)
        spending = np.zeros(n_years)
        for idx, year in enumerate(self.baseline.years):
            if hasattr(policy, "is_active") and not policy.is_active(year):
                continue

            phase = 1.0
            if hasattr(policy, "get_phase_in_factor"):
                phase = policy.get_phase_in_factor(year)
            if hasattr(policy, "estimate_cost_effect_for_year"):
                # A drug policy, scored for what it adds to today's law each year.
                # What it changes in taxes is revenue, and the rest is spending.
                spending[idx] = policy.estimate_cost_effect_for_year(int(year)) * phase
                if hasattr(policy, "estimate_revenue_effect_for_year"):
                    revenue[idx] = policy.estimate_revenue_effect_for_year(int(year)) * phase
                    spending[idx] += revenue[idx]
                continue
            spending[idx] = policy.estimate_cost_effect(0.0) * phase

        return revenue, spending, np.zeros(n_years)

    def score_policy(
        self,
        policy: Policy,
        dynamic: bool = False,
        include_uncertainty: bool = True,
    ) -> ScoringResult:
        """Score a fiscal policy proposal."""
        logger.info("Scoring policy '%s' (dynamic=%s)", policy.name, dynamic)

        years = self.baseline.years
        n_years = len(years)
        static_revenue = np.zeros(n_years)
        static_spending = np.zeros(n_years)
        behavioral = np.zeros(n_years)

        handler_used = False
        for policy_cls, handler in self._policy_handlers:
            if isinstance(policy, policy_cls):
                static_revenue, static_spending, behavioral = handler(policy, n_years)
                handler_used = True
                break

        if not handler_used:
            static_revenue, static_spending, behavioral = self._score_cost_estimate_policy_branch(
                policy,
                n_years,
            )

        # An income tax change is worked out by tax year, and its money arrives over two
        # fiscal years. The result keeps both.
        tax_years = None
        if isinstance(policy, TaxPolicy):
            tax_years = self._timed(policy, static_revenue, behavioral)
        if tax_years is not None:
            static_revenue, behavioral = tax_years.fiscal_years()

        static_deficit = static_spending - static_revenue
        deficit_after_behavioral = static_deficit + behavioral

        dynamic_effects = None
        if dynamic:
            dynamic_effects = self.economic_model.calculate_effects(
                policy,
                deficit_after_behavioral,
            )
            final_deficit = deficit_after_behavioral - dynamic_effects.revenue_feedback
        else:
            final_deficit = deficit_after_behavioral

        if include_uncertainty:
            low, high = self._calculate_uncertainty(policy, final_deficit, dynamic_effects)
        else:
            low = final_deficit.copy()
            high = final_deficit.copy()

        if isinstance(policy, SpendingPolicy):
            budget_authority = self._score_spending_authority(policy)
        else:
            budget_authority = static_spending.copy()

        result = ScoringResult(
            policy=policy,
            baseline=self.baseline,
            years=years,
            static_revenue_effect=static_revenue,
            static_spending_effect=static_spending,
            static_deficit_effect=static_deficit,
            behavioral_offset=behavioral,
            budget_authority_effect=budget_authority,
            dynamic_effects=dynamic_effects,
            final_deficit_effect=final_deficit,
            low_estimate=low,
            high_estimate=high,
            tax_years=tax_years,
        )

        if np.allclose(result.total_10_year_cost, 0.0, atol=0.1):
            logger.warning(
                "Policy '%s' scored with near-zero 10-year cost (%.1fB). "
                "Check that income threshold includes affected taxpayers.",
                policy.name,
                result.total_10_year_cost,
            )

        logger.info("Policy '%s': 10yr cost $%.1fB", policy.name, result.total_10_year_cost)
        return result

    def score_package(self, package: PolicyPackage, dynamic: bool = False) -> ScoringResult:
        """Score a package of policies together.

        ``interaction_factor`` scales every policy's static effect **and** its
        behavioral offset, which is a response to that same static effect: a
        factor of 0.5 gives half the conventional score, not half the static
        score plus a full-size offset (-$49.8B against the expected -$58.1B for
        a single 1pp-above-$400K policy).
        """
        if not package.policies:
            raise ValueError("empty package: score_package needs at least one policy")
        logger.info("Scoring package with %d policies", len(package.policies))
        results = [self.score_policy(policy, dynamic=dynamic) for policy in package.policies]
        n_years = len(self.baseline.years)
        total_static_revenue = np.zeros(n_years)
        total_static_spending = np.zeros(n_years)
        total_behavioral = np.zeros(n_years)
        total_budget_authority = np.zeros(n_years)

        for result in results:
            total_static_revenue += result.static_revenue_effect
            total_static_spending += result.static_spending_effect
            total_behavioral += result.behavioral_offset
            total_budget_authority += result.budget_authority_effect

        total_static_revenue *= package.interaction_factor
        total_static_spending *= package.interaction_factor
        total_budget_authority *= package.interaction_factor
        total_behavioral *= package.interaction_factor
        static_deficit = total_static_spending - total_static_revenue
        deficit_after_behavioral = static_deficit + total_behavioral

        if dynamic:
            combined_dynamic = self._aggregate_dynamic_effects(
                results, interaction_factor=package.interaction_factor
            )
            final_deficit = deficit_after_behavioral - combined_dynamic.revenue_feedback
        else:
            combined_dynamic = None
            final_deficit = deficit_after_behavioral

        low_spread, high_spread = self._package_uncertainty_spread(package, results)
        low = final_deficit - low_spread
        high = final_deficit + high_spread

        synthetic = Policy(
            name=package.name,
            description=package.description,
            policy_type=PolicyType.MANDATORY_SPENDING,
            start_year=min(policy.start_year for policy in package.policies),
        )

        return ScoringResult(
            policy=synthetic,
            baseline=self.baseline,
            years=self.baseline.years,
            static_revenue_effect=total_static_revenue,
            static_spending_effect=total_static_spending,
            static_deficit_effect=static_deficit,
            behavioral_offset=total_behavioral,
            budget_authority_effect=total_budget_authority,
            dynamic_effects=combined_dynamic,
            final_deficit_effect=final_deficit,
            low_estimate=low,
            high_estimate=high,
        )

    def _timed(
        self, policy: TaxPolicy, static: np.ndarray, response: np.ndarray
    ) -> TaxYears | None:
        """The amounts of each tax year by when their money arrives, or None.

        None when the policy's own method answers in fiscal years already, and for a
        comparison with a figure that counts calendar years.
        """
        if getattr(policy, "calendar_years", False):
            return None
        parts: list[tuple[TimedPart, ...]] = []
        for idx, year in enumerate(self.baseline.years):
            of_year: tuple[TimedPart, ...] | None = ()
            if policy.is_active(year):
                of_year = policy.timed_parts(int(year), float(static[idx]), float(response[idx]))
            if of_year is None:
                return None
            parts.append(of_year)
        first = int(self.baseline.years[0])
        start = int(policy.first_taxed_year()) - first
        early = None
        if 0 <= start < len(parts):
            tax = policy.tax_on_early_sales(float(static[start]), self.use_real_data)
            early = EarlySales(start, tax) if tax else None
        return TaxYears(static, response, parts, policy.is_active(first - 1), early)

    def _score_tax_policy(self, policy: TaxPolicy) -> tuple[np.ndarray, np.ndarray]:
        """Static revenue effect and behavioral offset as the policy's own method has them.

        For most income tax policies these are tax years, whose money arrives over two
        fiscal years (:mod:`fiscal_model.receipts_timing`). The others answer in fiscal
        years already.
        """
        n_years = len(self.baseline.years)
        revenue = np.zeros(n_years)
        behavioral = np.zeros(n_years)

        bracket_income = self._cbo_bracket_income_by_year(policy)
        policy.incomes_vintage = getattr(self.baseline, "incomes_vintage", "")

        for idx, year in enumerate(self.baseline.years):
            if not policy.is_active(year):
                continue

            phase = policy.get_phase_in_factor(year)

            if bracket_income is not None:
                # Lane BT5, opt-in only: the static effect is the rate change
                # times CBO's own projected income in the brackets it reaches.
                # The response is the policy's usual one, on that figure.
                revenue[idx] = policy.rate_change * bracket_income[int(year)] * phase
                revenue[idx] *= self.share_after_amt(policy, year)
                behavioral[idx] = policy.estimate_behavioral_offset(revenue[idx])
                continue

            growth_scored = self._score_growth_tax_policy_year(
                policy=policy,
                year=year,
                baseline_index=idx,
                phase=phase,
            )
            if growth_scored is not None:
                revenue[idx], behavioral[idx] = growth_scored
                continue

            base_rev = self._get_baseline_revenue_for_tax_policy(policy=policy, baseline_index=idx)
            if policy.scores_by_year():
                # The answer genuinely differs by year: a realizations base that
                # is a flow off a projected stock (CapitalGainsPolicy), a
                # published year-by-year cost (TCJAExtensionPolicy), or a
                # threshold the law re-indexes against the base it is measured
                # above (a TaxPolicy with threshold_indexation != "income").
                # Asked of the policy rather than of its type since the schedule
                # lane needed a second case here - see Policy.scores_by_year()
                # and MODELING_IMPROVEMENT.md section 6.2 item 27.
                static_annual = policy.estimate_static_revenue_effect_for_year(
                    base_rev,
                    use_real_data=self.use_real_data,
                    year=year,
                    threshold_deflator=self._threshold_deflator(policy, year),
                )
            else:
                static_annual = policy.estimate_static_revenue_effect(
                    base_rev,
                    use_real_data=self.use_real_data,
                )
            # The generic base is a dated SOI aggregate and the window prices
            # ten later years, so it is projected onto the year being scored -
            # the same reason the branches above ask for a year. 1.0 for every
            # base this policy did not read from SOI, which includes every
            # capital-gains policy: that class projects its own base and never
            # sets ``soi_base_tax_year``.
            static_annual *= self._income_base_projection_factor(policy, year)
            static_annual *= self.share_after_amt(policy, year)
            revenue[idx] = static_annual * phase

            if isinstance(policy, CapitalGainsPolicy):
                years_since_start = year - policy.start_year
                if policy.eliminate_step_up:
                    # Gains transferred at death are indexed to the asset
                    # stock, so this grows across the window rather than
                    # repeating one constant.
                    step_up_revenue = policy.estimate_step_up_elimination_revenue(
                        years_since_start
                    )
                    revenue[idx] += step_up_revenue * phase
                behavioral[idx] = policy.estimate_behavioral_offset(
                    revenue[idx],
                    years_since_start,
                    use_real_data=self.use_real_data,
                    phase=phase,
                )
            else:
                behavioral[idx] = policy.estimate_behavioral_offset_for_year(revenue[idx], year)

        return revenue, behavioral

    def share_after_amt(self, policy: TaxPolicy, year: int) -> float:
        """What the alternative minimum tax leaves of a change in the ordinary rates.

        1.0 for every other policy. A proposal that is scored in several steps gets one
        share for all of them, because a return compares its two taxes only once.
        """
        if not policy.changes_ordinary_rates():
            return 1.0
        steps = getattr(policy, "steps_of_one_change", None) or (policy,)
        return amt_on_rate_changes.share_after_amt(
            self.baseline.baseline_vintage_key or current_edition(),
            int(year),
            [(step.rate_change, self._floors_in_year(step, year)) for step in steps],
        )

    def _floors_in_year(self, policy: TaxPolicy, year: int) -> dict[str, float]:
        """A rate change's floor for each filing status, in the dollars of ``year``.

        One that rises with incomes goes from the IRS tables' year to ``year`` with income
        per return.
        """
        if policy.reindexes_threshold():
            return policy.statutory_thresholds_for_year(year)
        growth = income_per_return_ratio(
            self.baseline,
            int(policy.resolve_soi_base_tax_year() or year),
            year,
            getattr(policy, "income_measure", None),
        )
        return {
            status: amount * growth
            for status, amount in policy.resolved_filing_status_thresholds().items()
        }

    def _cbo_bracket_income_by_year(self, policy: TaxPolicy) -> dict[int, float] | None:
        """CBO's ordinary taxable income in the brackets a rate change reaches.

        ``None`` - today's path, to the cent - unless the policy opts in with
        ``static_base_source="cbo_bracket_income"`` AND the scored vintage's
        edition publishes all of the brackets for every active year of the
        window. A window the series only partly covers is not patched year by
        year: the row keeps the SOI base whole (lane BT5, scope rule 2). A run on an
        older projection takes the same factor here as on the IRS tables.
        """
        if getattr(policy, "static_base_source", "soi") != "cbo_bracket_income":
            return None
        vintage_key = getattr(self.baseline, "baseline_vintage_key", None)
        if not vintage_key:
            return None
        first = int(getattr(policy, "threshold_bracket_index", None) or 1)
        levels = [
            cbo_income_detail.series(vintage_key, f"rev_iit_bracket_{k}")
            for k in range(first, 8)
        ]
        older = getattr(self.baseline, "incomes_vintage", "")
        out: dict[int, float] = {}
        for year in self.baseline.years:
            if not policy.is_active(year):
                continue
            if any(int(year) not in level for level in levels):
                return None
            total = sum(level[int(year)] for level in levels)
            factor = projections_by_date.income_factor(older, int(year)) if older else 1.0
            out[int(year)] = total * factor
        return out

    def _income_base_projection_factor(self, policy: TaxPolicy, year: int) -> float:
        """Growth of the generic income-tax base from its SOI year to ``year``.

        IRS SOI Table 1.1 reports filer counts and incomes for a **tax year**, and
        a ten-year score prices ten later years. Until September 2026 the generic
        path returned the same amount ten times.

        The factor is CBO's own projection of the base on the edition the run is
        scored on: taxable income, or AGI for a policy whose ``income_measure``
        is AGI. For taxable income it averages 1.431 over FY2026-2035 on the
        February 2026 edition, which the app uses, and 1.230 over FY2025-2034 on
        February 2024, which the CBO Options battery uses. The second is lower
        because most of the 2017 law ended after 2025 under that baseline, which
        took taxable income from 78% of AGI in 2025 to 74% in 2026. Only ratios
        of the projection are used, so its level cancels.
        :meth:`_nominal_income_ratio` has the fallback for a baseline without one.

        Returns ``1.0``, which is no projection, for every base this policy did
        not read from SOI.
        """
        soi_year = getattr(policy, "soi_base_tax_year", None)
        if soi_year is None:
            return 1.0
        return self._nominal_income_ratio(
            int(soi_year), year, getattr(policy, "income_measure", None)
        )

    def _nominal_income_ratio(
        self, from_year: int, to_year: int, income_measure: str | None = None
    ) -> float:
        """Growth of the policy's income base between two years, or 1.0.

        The one place the ratio is formed, so the base projection and the
        threshold deflator cannot drift apart - they are the two halves of one
        unit conversion and a discrepancy between them would be silent.

        Since lane B2a (``planning/lanes/B2a_cbo_income_path.md``) the ratio is
        **CBO's own projection of the base**, on the scored vintage's edition:
        ``rev_iit_taxable_income`` for a policy on taxable income (the default)
        and ``rev_iit_agi`` for one whose ``income_measure`` is AGI - see
        :meth:`fiscal_model.baseline.BaselineProjection.income_base_index`.
        Where the vintage has no such projection (a hand-built baseline), the
        vintage's nominal-GDP index is used exactly as before, and logged.
        """
        return income_base_ratio(self.baseline, from_year, to_year, income_measure)

    def _threshold_deflator(self, policy: TaxPolicy, year: int) -> float:
        """Converts a threshold stated in ``year``'s dollars into SOI-year dollars.

        The *same* ratio :meth:`_income_base_projection_factor` multiplies the
        annual by, which is what makes the pair a unit conversion rather than
        two growth terms. A threshold ``T`` in year-``t`` dollars against a base
        measured in SOI-year dollars and then grown by ``g`` is
        ``g · Σ max(0, y − T/g)``, and dropping the ``/g`` compares a 2031
        boundary to a 2023 income.

        The growth in that is of two kinds, more returns and more income on each,
        and only the second moves a return across a threshold. A surtax is
        deflated by income per return (:func:`income_per_return_ratio`). A
        statutory bracket of an ordinary rate still takes the whole ratio, which
        puts its floor too low by the growth in returns: 9% between 2023 and
        2035. That correction moves other pages and belongs to a lane of its own
        (``planning/ROADMAP.md``).

        On an older projection the law's own amounts differ as well, because prices
        rose more slowly in it, and the ratio is divided by that difference.

        Returns ``1.0`` - no deflation - for every policy whose threshold is not
        re-indexed, which is every policy by default, and for a baseline
        carrying no GDP path at all. Resolved **before** the first SOI read
        rather than after it, because the first scored year needs the ratio too.
        """
        if not policy.reindexes_threshold():
            return 1.0
        soi_year = policy.resolve_soi_base_tax_year()
        if soi_year is None:
            return 1.0
        measure = getattr(policy, "income_measure", None)
        if policy.is_surtax():
            growth = income_per_return_ratio(self.baseline, int(soi_year), year, measure)
        else:
            growth = self._nominal_income_ratio(int(soi_year), year, measure)
        older = getattr(self.baseline, "incomes_vintage", "")
        return growth / policy.threshold_factor(older, year) if older else growth

    def _score_growth_tax_policy_year(
        self,
        policy: TaxPolicy,
        year: int,
        baseline_index: int,
        phase: float,
    ) -> tuple[float, float] | None:
        if policy.scores_by_year():
            # The policy has its own figure for each year, so growing one
            # annual would be wrong. The caller asks it for the year.
            return None

        years_since_start = year - policy.start_year

        for policy_cls, growth_rate, use_corporate_base in self._growth_tax_policy_handlers:
            if not isinstance(policy, policy_cls):
                continue

            base_rev = self.baseline.corporate_income_tax[baseline_index] if use_corporate_base else 0.0

            if isinstance(policy, TaxExpenditurePolicy):
                # A cap's bite is a function of the year: the limit and the
                # quantity it limits grow at different rates, so the share of
                # the base above the limit has to be asked for in the year
                # being scored rather than once at start_year. The level still
                # grows at the expenditure's own rate below; only the share is
                # year-indexed here.
                static_annual = policy.estimate_static_revenue_effect(
                    base_rev,
                    use_real_data=self.use_real_data,
                    year=year,
                )
                growth_rate = policy.get_expenditure_data().get("growth_rate", 0.03)
            elif isinstance(policy, PayrollTaxPolicy) and policy.uses_covered_earnings_base():
                # A new flat tax on covered earnings is priced off CBO's own
                # baseline wage path, which already grows, and its first year
                # carries the share of the fiscal year the stated effective
                # month covers. So the year is asked for and the module-default
                # 4%/yr is switched off rather than compounded on top. A change
                # of the taxable maximum answers for a calendar year, and
                # timed_parts() says when that money arrives.
                static_annual = policy.estimate_static_revenue_effect(
                    base_rev,
                    use_real_data=self.use_real_data,
                    year=year,
                )
                growth_rate = 0.0
            elif (
                isinstance(policy, PremiumTaxCreditPolicy)
                and policy.uses_baseline_credit_path()
            ):
                # Repealing section 36B removes CBO's own projection of the
                # credit, which is an annual path rather than a level, and it is
                # not a smooth one: the ARPA/IRA enhancement lapsed at the end of
                # calendar 2025, so the February 2026 vintage falls from $105B in
                # FY2026 to $74B in FY2028. So the year is asked for and the
                # module-default 4%/yr is switched off rather than compounded on
                # top of a path that already carries CBO's own growth.
                static_annual = policy.estimate_static_revenue_effect(
                    base_rev,
                    use_real_data=self.use_real_data,
                    year=year,
                )
                growth_rate = 0.0
            elif isinstance(policy, CorporateTaxPolicy) and policy.uses_projected_base():
                # The derived rate channel is priced off CBO's own projected
                # corporate receipts path, which already grows — at 1.4%/yr on
                # the February 2024 vintage, against the 4%/yr the module used
                # to age SOI's base at. So the year is asked for and the
                # module-default growth is switched off rather than compounded
                # on top. The policy grows its four non-rate constants itself,
                # since they are annual levels rather than a path.
                static_annual = policy.estimate_static_revenue_effect(
                    base_rev,
                    use_real_data=self.use_real_data,
                    year=year,
                )
                growth_rate = 0.0
            else:
                static_annual = policy.estimate_static_revenue_effect(
                    base_rev,
                    use_real_data=self.use_real_data,
                )

            if isinstance(policy, TaxCreditPolicy) and policy.uses_window_average_annual():
                # Covers both a fitted annual and the derived CPS path, which
                # averages over the window itself.
                growth_rate = 0.0
            elif (
                isinstance(policy, (EstateTaxPolicy, PayrollTaxPolicy))
                and getattr(policy, "annual_revenue_change_billions", None) is not None
            ):
                # Explicit annual figures are window-average calibrations
                # (e.g. Treasury $450B / 10yr → $45B/yr for Biden estate reform;
                # Trustees $2.7T / 10yr → $270B/yr for the SS donut).
                # Growing them again was the main estate (~10%) and payroll
                # (12.2%) residual.
                growth_rate = 0.0

            if self._grows_on_baseline_path(policy, growth_rate):
                growth_factor = self._baseline_growth_factor(policy.start_year, baseline_index)
            else:
                growth_factor = (1 + growth_rate) ** years_since_start
            annual_revenue = static_annual * growth_factor * phase
            annual_behavioral = policy.estimate_behavioral_offset_for_year(annual_revenue, year)
            return annual_revenue, annual_behavioral

        return None

    @staticmethod
    def _grows_on_baseline_path(policy: TaxPolicy, growth_rate: float) -> bool:
        """Whether a module's annual level grows on the vintage's nominal path.

        Lane REVIEW-5 (``planning/lanes/REVIEW_growth_on_baseline_path.md``):
        an ``AMTPolicy`` in reported mode and a ``PremiumTaxCreditPolicy`` used
        to compound a typed 3% or 4%. AMT's derived mode keeps the flat rate,
        because ``AMTPolicy.get_phase_in_factor`` divides exactly that rate
        back out, so its scored path is the module's own either way. A level
        already set to no growth (a window average or a year-indexed base) is
        left alone.
        """
        if not growth_rate:
            return False
        if isinstance(policy, PremiumTaxCreditPolicy):
            return True
        if isinstance(policy, AMTPolicy):
            from .amt import AMT_MODE_DERIVED, AMTType

            return not (
                getattr(policy, "mode", None) == AMT_MODE_DERIVED
                and getattr(policy, "amt_type", None) == AMTType.INDIVIDUAL
            )
        return False

    def _baseline_growth_factor(self, start_year: int, baseline_index: int) -> float:
        """Nominal GDP in the scored year over nominal GDP in ``start_year``.

        Read off the scored baseline, so the growth is that vintage's. A start
        year before the window is bridged back at the window's first-year
        growth rate.
        """
        gdp = np.asarray(self.baseline.nominal_gdp, dtype=float)
        years = [int(y) for y in self.baseline.years]
        if start_year in years:
            return float(gdp[baseline_index] / gdp[years.index(start_year)])
        first_growth = float(gdp[1] / gdp[0]) if len(gdp) > 1 else 1.0
        bridge = first_growth ** (years[0] - start_year)
        return float(gdp[baseline_index] / gdp[0] * bridge)

    def _get_baseline_revenue_for_tax_policy(self, policy: TaxPolicy, baseline_index: int) -> float:
        if policy.policy_type == PolicyType.INCOME_TAX:
            return self.baseline.individual_income_tax[baseline_index]
        if policy.policy_type == PolicyType.CORPORATE_TAX:
            return self.baseline.corporate_income_tax[baseline_index]
        if policy.policy_type == PolicyType.PAYROLL_TAX:
            return self.baseline.payroll_taxes[baseline_index]
        if policy.policy_type == PolicyType.CAPITAL_GAINS_TAX:
            return 0.0
        return self.baseline.individual_income_tax[baseline_index]

    def _score_spending_policy(self, policy: SpendingPolicy) -> np.ndarray:
        """Outlays for a spending policy - the quantity that hits the deficit.

        Budget authority is spent out over the years the account's profile
        implies (:mod:`fiscal_model.spending_outlays`); under the default
        ``immediate`` class the two coincide.

        The window truncates the *tail*, not the head: authority whose outlays
        fall past the end of the projection is dropped (the within-window
        truncation official 10-year totals embed), but a policy that began
        before the window still spends its earlier authority out into it,
        because that authority is a fact about the policy and not about where
        the projection happens to start.
        """
        n_years = len(self.baseline.years)
        spending = np.zeros(n_years)

        for idx, year in enumerate(self.baseline.years):
            spending[idx] = policy.get_outlays_in_year(year)

        return spending

    def _score_spending_authority(self, policy: SpendingPolicy) -> np.ndarray:
        """Budget authority a spending policy provides or withdraws, by year."""
        n_years = len(self.baseline.years)
        authority = np.zeros(n_years)

        for idx, year in enumerate(self.baseline.years):
            authority[idx] = policy.get_budget_authority_in_year(year)

        return authority

    def _score_transfer_policy(self, policy: TransferPolicy) -> np.ndarray:
        """Calculate static cost effect for transfer policy."""
        n_years = len(self.baseline.years)
        cost = np.zeros(n_years)

        for idx, year in enumerate(self.baseline.years):
            if not policy.is_active(year):
                continue

            phase = policy.get_phase_in_factor(year)
            if hasattr(policy, "estimate_cost_effect_for_year"):
                # A Social Security option on the actuaries' year path (lane BL2).
                cost[idx] = policy.estimate_cost_effect_for_year(int(year)) * phase
                continue
            if policy.policy_type == PolicyType.SOCIAL_SECURITY:
                base_cost = self.baseline.social_security[idx]
            elif policy.policy_type == PolicyType.MEDICARE:
                base_cost = self.baseline.medicare[idx]
            elif policy.policy_type == PolicyType.MEDICAID:
                base_cost = self.baseline.medicaid[idx]
            else:
                base_cost = self.baseline.other_mandatory[idx]

            cost[idx] = policy.estimate_cost_effect(base_cost) * phase

        return cost

    def _aggregate_dynamic_effects(
        self,
        results: list[ScoringResult],
        interaction_factor: float = 1.0,
    ) -> DynamicEffects:
        """Sum the components' dynamic effects into the package's.

        Every path is summed, and every path is scaled by the package's
        ``interaction_factor``. The feedback is a response to the conventional
        effect, which the factor already scales; leaving it unscaled gave a
        package at a factor of 0.5 half the conventional score with the whole
        of the feedback. The labour, capital, investment and interest-rate
        paths used to be returned as zeros whatever the components carried
        (outside review, 23 Nov 2026). Summing treats the components' effects
        as additive, which is the same first-order assumption the conventional
        total makes.
        """
        n_years = len(self.baseline.years)
        fields = (
            "gdp_level_change",
            "gdp_percent_change",
            "employment_change",
            "hours_worked_change",
            "labor_force_change",
            "capital_stock_change",
            "investment_change",
            "interest_rate_change",
            "revenue_feedback",
        )
        totals = {name: np.zeros(n_years) for name in fields}

        for result in results:
            effects = result.dynamic_effects
            if not effects:
                continue
            for name in fields:
                totals[name] += np.asarray(getattr(effects, name), dtype=float)

        return DynamicEffects(
            years=self.baseline.years.copy(),
            **{name: path * interaction_factor for name, path in totals.items()},
        )

    def _package_uncertainty_spread(
        self,
        package: PolicyPackage,
        results: list[ScoringResult],
    ) -> tuple[np.ndarray, np.ndarray]:
        """Downward and upward spread of a package's band, from its composition.

        Each component contributes the band its own policy type would carry,
        taken around that component's share of the package's central estimate
        (static effect scaled by the package's ``interaction_factor``, as the
        package total is), and the spreads are **summed**. The package's order
        therefore cannot matter, which it used to: the band was the *first*
        policy's factor applied to the net total, so listing a tax increase
        before or after a spending increase changed the band's width by 50%
        with the total unchanged (``planning/ROUTE_TO_9.md``, defect 1).

        Summing treats the components' errors as moving together. That is the
        conservative choice, and unlike root-sum-of-squares it does not depend
        on how a package is cut into pieces: under RSS, entering a 1pp rate
        increase as two 0.5pp policies would narrow its band by √2. It also
        means offsetting components no longer shrink the band — a tax increase
        that pays for a spending increase leaves a small net total, not a small
        error — and it reduces exactly to the single-policy band whenever every
        component has the same type and sign.
        """
        n_years = len(self.baseline.years)
        low_spread = np.zeros(n_years)
        high_spread = np.zeros(n_years)
        for policy, result in zip(package.policies, results):
            central = package.interaction_factor * (
                result.static_deficit_effect + result.behavioral_offset
            )
            if result.dynamic_effects is not None:
                central = central - result.dynamic_effects.revenue_feedback
            low, high = self._calculate_uncertainty(policy, central, result.dynamic_effects)
            low_spread += central - low
            high_spread += high - central
        return low_spread, high_spread

    def _calculate_uncertainty(
        self,
        policy: Policy,
        central: np.ndarray,
        dynamic: DynamicEffects | None,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Uncertainty bounds around a deficit-effect path, ``low <= high`` every year.

        The spread is a fraction of the estimate's **magnitude**, so a
        deficit-reducing estimate gets correctly ordered bounds too. It used to
        multiply the signed estimate, which for a negative (revenue-raising)
        path put ``low`` *above* ``high`` and gave the wider side to the
        favourable outcome. ``ASYMMETRY_HIGH`` now always widens the side where
        the deficit comes in higher than estimated, which is what the constant
        documents ("costs tend higher") and what it did for positive estimates.
        """
        return uncertainty_bounds(policy, central, dynamic=dynamic is not None)


def uncertainty_bounds(
    policy: Policy,
    central: np.ndarray,
    *,
    dynamic: bool = False,
) -> tuple[np.ndarray, np.ndarray]:
    """The engine's uncertainty rule, applied to any deficit-effect path.

    ``FiscalPolicyScorer`` applies it to ``final_deficit_effect``, which on a
    ``dynamic=True`` run carries ``EconomicModel`` feedback. The app draws its
    band around the conventional path instead, the headline in every mode, so
    it calls this on that path directly.
    """
    central = np.asarray(central, dtype=float)
    n_years = len(central)
    base_uncertainty = np.array(
        [BASE_UNCERTAINTY + UNCERTAINTY_GROWTH_PER_YEAR * idx for idx in range(n_years)]
    )

    if isinstance(policy, TaxPolicy):
        policy_factor = TAX_UNCERTAINTY_FACTOR
    elif isinstance(policy, SpendingPolicy):
        policy_factor = SPENDING_UNCERTAINTY_FACTOR
    else:
        policy_factor = 1.0

    dynamic_factor = DYNAMIC_UNCERTAINTY_FACTOR if dynamic else 1.0
    total_uncertainty = base_uncertainty * policy_factor * dynamic_factor
    spread = np.abs(central) * total_uncertainty
    low = central - spread * ASYMMETRY_LOW
    high = central + spread * ASYMMETRY_HIGH
    return low, high


def quick_score(policy: Policy, dynamic: bool = False) -> ScoringResult:
    """Convenience function for quick policy scoring."""
    scorer = FiscalPolicyScorer()
    return scorer.score_policy(policy, dynamic=dynamic)
