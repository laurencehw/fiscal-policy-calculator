"""
Distributional analysis engine orchestration.
"""

import logging

import numpy as np
import pandas as pd

from .data.irs_soi import IRSSOIData, TaxBracketData
from .distribution_core import (
    DistributionalAnalysis,
    DistributionalResult,
    IncomeGroup,
    IncomeGroupType,
)
from .distribution_effects import dispatch_distributional_effect
from .distribution_grouping import (
    EQUAL_COUNT_GROUPS,
    aggregate_brackets_into_groups,
    aggregate_top_income_groups,
    create_groups_from_microdata,
    equal_count_thresholds_from_brackets,
    equal_count_thresholds_from_microdata,
    generate_synthetic_brackets,
    get_group_thresholds,
    in_income_group,
)
from .distribution_households import (
    HOUSEHOLD,
    SUPPORTED_UNITS,
    TAX_UNIT,
    aggregate_to_households,
    assign_people_weighted_groups,
    build_household_groups,
)
from .distribution_laws import (
    MicrosimLaw,
    first_year_in_force,
    policy_to_microsim_law,
    scored_by_family,
)
from .edition import current_edition
from .microsim.population import without_dependents
from .pay_by_income import PAY_YEAR, changes_by_return
from .payroll import PayrollTaxPolicy, average_wage_growth
from .policies import Policy
from .published_distributions import PublishedSplit, published_split_for

logger = logging.getLogger(__name__)


def tax_changes_by_record(
    policy: Policy, year: int | None = None, microdata: pd.DataFrame | None = None
) -> pd.DataFrame:
    """Every tax unit's income tax of ``year`` under the two laws ``policy`` compares.

    The household file at the incomes of ``year``, with ``final_tax`` under the law the
    policy's score starts from, ``reform_tax`` under the proposal, and ``tax_change``
    between them. The starting law is today's law of the year for all but two archived
    proposals. ``year`` is the first one that the proposal changes unless the caller names
    another. The file starts in 2023, so an earlier year is worked out on that one.
    ``microdata`` in place of the file has to be in the dollars of the year.

    A payroll tax is no part of a tax unit's income tax. Its ``reform_tax`` is
    the income tax under today's law with the payroll tax change of ``year``
    added (:mod:`fiscal_model.pay_by_income`), and ``microdata`` is not read.
    """
    from fiscal_model.microsim.salt_imputation import impute_salt_and_itemized
    from fiscal_model.microsim.year_law import (
        FILE_YEAR,
        calculator_in,
        households_in,
        raised_to,
    )

    if year is None:
        year = first_year_in_force(policy)
    table_year = max(year, FILE_YEAR)
    if isinstance(policy, PayrollTaxPolicy):
        # The tax is worked out on the pay of 2023, below limits lowered to its level.
        pay = average_wage_growth(PAY_YEAR, table_year, policy.cap_schedule_vintage)
        families = raised_to(changes_by_return(policy, year), table_year)
        returns = calculator_in(table_year).calculate(
            families.assign(tax_change=families["tax_change"] * pay)
        )
        return returns.assign(reform_tax=returns["final_tax"] + returns["tax_change"])

    pop = households_in(table_year) if microdata is None else impute_salt_and_itemized(microdata)
    law = policy_to_microsim_law(policy, table_year) or MicrosimLaw()
    baseline = calculator_in(table_year).apply_reform(pop, law.baseline)
    reform = calculator_in(table_year).apply_reform(pop, law.reform)

    merged = baseline.copy()
    merged.loc[:, "reform_tax"] = reform["final_tax"].values
    merged.loc[:, "tax_change"] = merged["reform_tax"] - merged["final_tax"]
    return merged


class DistributionalEngine:
    """
    Engine for computing distributional effects of tax policies.

    ``unit`` selects the universe that is ranked and reported on:

    ``"tax_unit"`` (default)
        CPS tax units ranked by AGI into buckets cut at fixed dollar
        thresholds, averages per return. This is what the TPC and JCT
        return-level tables publish and what every app surface renders.
    ``"household"``
        CBO's universe: households ranked by income before transfers and taxes
        divided by the square root of household size, into groups holding equal
        numbers of people, averages per household. See
        :mod:`fiscal_model.distribution_households` for the published
        definitions this implements.

    The household universe needs the return-level microsimulation — the
    synthetic bracket path aggregates IRS return counts and has no household
    layer — so a household request for a policy the microsim cannot represent
    falls back to the tax-unit path and says so on
    ``DistributionalAnalysis.unit``.
    """

    def __init__(self, data_year: int = 2022, unit: str = TAX_UNIT):
        if unit not in SUPPORTED_UNITS:
            raise ValueError(
                f"Unknown distributional unit {unit!r}; expected one of "
                f"{', '.join(SUPPORTED_UNITS)}."
            )
        self.data_year = data_year
        self.unit = unit
        self._irs_data = None
        self._brackets = None
        self._total_returns = None
        self._last_changes: tuple[Policy, tuple[int, str, str], pd.DataFrame] | None = None

    def _changes_on_the_household_file(self, policy: Policy, year: int) -> pd.DataFrame:
        """:func:`tax_changes_by_record`, kept for the next question about the same policy.

        A page asks for three groupings of one proposal. The tax of each family under
        the two laws is the slow part, and it is the same in all three.
        """
        asked = (year, current_edition(), repr(policy))
        if self._last_changes is not None:
            kept, question, changes = self._last_changes
            if kept is policy and question == asked:
                return changes
        changes = tax_changes_by_record(policy, year)
        self._last_changes = (policy, asked, changes)
        return changes

    @property
    def irs_data(self) -> IRSSOIData:
        """Lazy load IRS data."""
        if self._irs_data is None:
            self._irs_data = IRSSOIData()
        return self._irs_data

    @property
    def brackets(self) -> list[TaxBracketData]:
        """Lazy load bracket data."""
        if self._brackets is None:
            try:
                self._brackets = self.irs_data.get_bracket_distribution(self.data_year)
            except FileNotFoundError:
                self._brackets = generate_synthetic_brackets(self.data_year)
        return self._brackets

    @property
    def total_returns(self) -> int:
        """Total number of tax returns."""
        if self._total_returns is None:
            self._total_returns = sum(bracket.num_returns for bracket in self.brackets)
        return self._total_returns

    def create_income_groups(
        self,
        group_type: IncomeGroupType = IncomeGroupType.QUINTILE,
        custom_brackets: list[tuple[float, float | None]] | None = None,
        equal_count: bool = False,
    ):
        """Create income groups by aggregating IRS brackets."""
        if equal_count and group_type in EQUAL_COUNT_GROUPS:
            thresholds = equal_count_thresholds_from_brackets(self.brackets, group_type)
        else:
            thresholds = get_group_thresholds(group_type, custom_brackets)
        return aggregate_brackets_into_groups(self.brackets, thresholds, self.total_returns)

    def analyze_policy(
        self,
        policy: Policy,
        group_type: IncomeGroupType = IncomeGroupType.QUINTILE,
        year: int | None = None,
        prefer_microsim: bool = True,
        unit: str | None = None,
        equal_count: bool = False,
    ) -> DistributionalAnalysis:
        """Analyze distributional effects of a tax policy.

        ``equal_count`` cuts quintiles and deciles at the population's own AGI
        quantiles, so each holds an equal count of units, instead of at fixed
        dollar thresholds. It changes nothing for the dollar groupings or the
        household universe, which already ranks people into equal groups.

        ``year`` defaults to the first year the proposal changes a tax bill.

        A proposal whose split somebody has published gets that table
        (:mod:`fiscal_model.published_distributions`), whatever the other
        arguments say, on the source's own year and units. It has no results
        for a grouping the source does not print.

        A proposal scored family by family gets the score's own families, again
        whatever the other arguments say.

        A payroll tax change is split by people's pay on the household file, by
        tax unit, whatever ``prefer_microsim`` and ``unit`` say.

        When ``prefer_microsim`` is True (default) and the policy can be
        represented as a microsimulation reform, the analysis runs through the
        return-level microsim engine (correct ordinary/preferential rate
        treatment, real SALT modeling, refundable credits), between the two laws
        :func:`~fiscal_model.distribution_laws.policy_to_microsim_law` names.
        Policies the microsim cannot yet represent — or any microsim failure —
        fall back to the synthetic bracket path, which is also used for the
        offline readiness checks.

        ``unit`` overrides the engine's universe for this call; it defaults to
        whatever the engine was constructed with. A ``"household"`` request
        that cannot reach the microsim falls back to the tax-unit synthetic
        path, and the returned analysis records ``unit="tax_unit"`` so the
        caller can tell what it actually got.
        """
        if year is None:
            year = first_year_in_force(policy)
        unit = self._resolve_unit(unit)

        split = published_split_for(policy, year)
        if split is not None:
            return self._analyze_published(policy, split, group_type)
        if scored_by_family(policy):
            return self._analyze_scored_families(policy, group_type, year, equal_count)
        if isinstance(policy, PayrollTaxPolicy):
            return self.analyze_policy_microsim(
                policy, group_type=group_type, year=year, unit=TAX_UNIT, equal_count=equal_count
            )

        if prefer_microsim:
            try:
                if policy_to_microsim_law(policy, year) is not None:
                    return self.analyze_policy_microsim(
                        policy,
                        group_type=group_type,
                        year=year,
                        unit=unit,
                        equal_count=equal_count,
                    )
            except Exception as exc:
                logger.warning(
                    "Microsim distributional path failed for '%s' (%s); "
                    "falling back to synthetic brackets.",
                    getattr(policy, "name", type(policy).__name__),
                    exc,
                )

        if unit == HOUSEHOLD:
            logger.info(
                "Household universe requested for '%s' but the policy takes the "
                "synthetic bracket path, which ranks IRS return counts and has "
                "no household layer; reporting on tax units.",
                getattr(policy, "name", type(policy).__name__),
            )
        return self._analyze_policy_synthetic(policy, group_type, year, equal_count=equal_count)

    def _analyze_published(
        self, policy: Policy, split: PublishedSplit, group_type: IncomeGroupType
    ) -> DistributionalAnalysis:
        """A published table in the form the engine's own tables take."""
        published = split.groupings.get(group_type, ())
        units = sum(group.units for group in published)
        results = [
            DistributionalResult(
                income_group=IncomeGroup(
                    name=group.name,
                    floor=group.floor,
                    ceiling=group.ceiling,
                    num_returns=int(round(group.units)),
                    population_share=group.units / units,
                ),
                tax_change_total=group.tax_change_billions,
                tax_change_avg=group.average_change,
                tax_change_pct_income=group.pct_of_after_tax_income,
                share_of_total_change=group.tax_change_billions / split.total_billions,
                pct_with_increase=None,
                pct_with_decrease=None,
                pct_unchanged=None,
                baseline_etr=group.tax_rate_before,
                new_etr=group.tax_rate_after,
                etr_change=(
                    group.tax_rate_after - group.tax_rate_before
                    if group.tax_rate_after is not None and group.tax_rate_before is not None
                    else None
                ),
            )
            for group in published
        ]
        return DistributionalAnalysis(
            policy=policy,
            year=split.year,
            group_type=group_type,
            results=results,
            total_tax_change=split.total_billions,
            engine="published",
            unit=split.unit,
            published=split,
        )

    def _analyze_scored_families(
        self, policy: Policy, group_type: IncomeGroupType, year: int, equal_count: bool
    ) -> DistributionalAnalysis:
        """The families the score adds up, grouped by their income in ``year``.

        There are no results for equal groups whose first cut is zero. More
        families have no income than that group can hold.
        """
        families = policy.changes_by_family(year)
        thresholds = (
            equal_count_thresholds_from_microdata(families, group_type)
            if equal_count and group_type in EQUAL_COUNT_GROUPS
            else get_group_thresholds(group_type)
        )
        first_cut = thresholds[0][2]
        groups = (
            create_groups_from_microdata(families, group_type, thresholds) if first_cut else []
        )
        income, weight, change = (
            families[column].to_numpy(dtype=float) for column in ("agi", "weight", "tax_change")
        )
        total = float((change * weight).sum()) / 1e9
        results = []
        for group in groups:
            inside = in_income_group(income, group.floor, group.ceiling)
            count = float(weight[inside].sum())
            # Adding zero turns a sum of -0.0 into 0.0.
            dollars = float((change * weight)[inside].sum()) + 0.0
            more = float(weight[inside & (change > 0.01)].sum()) / count * 100 if count else 0.0
            less = float(weight[inside & (change < -0.01)].sum()) / count * 100 if count else 0.0
            results.append(
                DistributionalResult(
                    income_group=group,
                    tax_change_total=dollars / 1e9,
                    tax_change_avg=dollars / count if count else 0.0,
                    tax_change_pct_income=None,
                    share_of_total_change=dollars / 1e9 / total if total else 0.0,
                    pct_with_increase=more,
                    pct_with_decrease=less,
                    pct_unchanged=100.0 - more - less,
                    baseline_etr=None,
                    new_etr=None,
                    etr_change=None,
                )
            )
        return DistributionalAnalysis(
            policy=policy,
            year=year,
            group_type=group_type,
            results=results,
            total_tax_change=total,
            total_affected_returns=int(weight[np.abs(change) > 0.01].sum()),
            engine="score",
            unit="family",
        )

    def _resolve_unit(self, unit: str | None) -> str:
        """Validate a per-call universe override, defaulting to the engine's."""
        if unit is None:
            return self.unit
        if unit not in SUPPORTED_UNITS:
            raise ValueError(
                f"Unknown distributional unit {unit!r}; expected one of "
                f"{', '.join(SUPPORTED_UNITS)}."
            )
        return unit

    def _analyze_policy_synthetic(
        self,
        policy: Policy,
        group_type: IncomeGroupType = IncomeGroupType.QUINTILE,
        year: int | None = None,
        equal_count: bool = False,
    ) -> DistributionalAnalysis:
        """Bracket-aggregate distributional analysis (synthetic population)."""
        if year is None:
            year = first_year_in_force(policy)

        logger.info(
            "Distributional analysis: policy='%s' group=%s year=%s",
            getattr(policy, "name", type(policy).__name__),
            group_type.value if hasattr(group_type, "value") else group_type,
            year,
        )

        groups = self.create_income_groups(group_type, equal_count=equal_count)
        results = []
        total_tax_change = 0.0
        total_affected = 0

        for group in groups:
            result = dispatch_distributional_effect(policy, group, brackets=self.brackets)
            results.append(result)
            total_tax_change += result.tax_change_total
            if result.pct_with_increase > 0 or result.pct_with_decrease > 0:
                total_affected += group.num_returns

        if abs(total_tax_change) > 0.001:
            for result in results:
                result.share_of_total_change = result.tax_change_total / total_tax_change

        logger.info(
            "Distributional analysis complete: total_change=$%.1fB affected=%d",
            total_tax_change,
            total_affected,
        )

        return DistributionalAnalysis(
            policy=policy,
            year=year,
            group_type=group_type,
            results=results,
            total_tax_change=total_tax_change,
            total_affected_returns=total_affected,
            engine="synthetic",
        )

    def analyze_policy_microsim(
        self,
        policy: Policy,
        microdata: pd.DataFrame | None = None,
        group_type: IncomeGroupType = IncomeGroupType.QUINTILE,
        year: int | None = None,
        unit: str | None = None,
        equal_count: bool = False,
    ) -> DistributionalAnalysis:
        """Run distributional analysis using microsimulation.

        The change is the tax bill under the proposal less the bill under the
        law its score starts from, which is not always the calculator's own
        default law.
        """
        if year is None:
            year = first_year_in_force(policy)
        unit = self._resolve_unit(unit)
        merged = (
            self._changes_on_the_household_file(policy, year)
            if microdata is None
            else tax_changes_by_record(policy, year, microdata)
        )

        if unit == HOUSEHOLD:
            return self._analyze_households(policy, merged, group_type, year)
        merged = without_dependents(merged)

        thresholds = (
            equal_count_thresholds_from_microdata(merged, group_type)
            if equal_count and group_type in EQUAL_COUNT_GROUPS
            else None
        )
        groups = (
            create_groups_from_microdata(merged, group_type, thresholds)
            if thresholds is not None
            else create_groups_from_microdata(merged, group_type)
        )
        results = []
        total_tax_change = 0.0
        total_affected = 0
        income = merged["agi"].to_numpy(dtype=float)

        for group in groups:
            group_data = merged[in_income_group(income, group.floor, group.ceiling)]

            if len(group_data) == 0:
                result = DistributionalResult(
                    income_group=group,
                    tax_change_total=0.0,
                    tax_change_avg=0.0,
                    tax_change_pct_income=0.0,
                    share_of_total_change=0.0,
                    pct_with_increase=0.0,
                    pct_with_decrease=0.0,
                    pct_unchanged=100.0,
                    baseline_etr=0.0,
                    new_etr=0.0,
                    etr_change=0.0,
                )
            else:
                # Every statistic is weighted by the tax unit's ``weight`` —
                # the dollar change, the after-tax-income denominator, the
                # share with an increase or a cut, and the ETRs — exactly as
                # ``_analyze_households`` weights by ``household_weight``. Until
                # R7 only the dollar change was weighted and the rest counted
                # rows (planning/lanes/R7_weighted_group_totals.md).
                weights = (
                    group_data["weight"].to_numpy(dtype=float)
                    if "weight" in group_data.columns
                    else np.ones(len(group_data), dtype=float)
                )
                total_weight = weights.sum()
                tax_changes = group_data["tax_change"].to_numpy(dtype=float)
                weighted_change = float((tax_changes * weights).sum())
                weighted_tax_change_total = weighted_change / 1e9
                weighted_tax_change_avg = (
                    weighted_change / total_weight if total_weight > 0 else 0
                )

                baseline_agi = group_data["agi"].to_numpy(dtype=float)
                baseline_tax = group_data["final_tax"].to_numpy(dtype=float)
                aftertax_income = np.maximum(baseline_agi - baseline_tax, 1)
                aftertax_avg = (
                    float((aftertax_income * weights).sum() / total_weight)
                    if total_weight > 0
                    else 0.0
                )
                tax_change_pct_income = (
                    (weighted_tax_change_avg / aftertax_avg) * 100
                    if aftertax_avg > 0
                    else 0
                )

                weight_increase = float(weights[tax_changes > 0.01].sum())
                weight_decrease = float(weights[tax_changes < -0.01].sum())
                if total_weight > 0:
                    pct_with_increase = weight_increase / total_weight * 100
                    pct_with_decrease = weight_decrease / total_weight * 100
                    pct_unchanged = (
                        (total_weight - weight_increase - weight_decrease)
                        / total_weight
                        * 100
                    )
                else:
                    pct_with_increase = 0.0
                    pct_with_decrease = 0.0
                    pct_unchanged = 100.0

                weighted_agi = float((baseline_agi * weights).sum())
                weighted_baseline_tax = float((baseline_tax * weights).sum())
                weighted_reform_tax = float(
                    (group_data["reform_tax"].to_numpy(dtype=float) * weights).sum()
                )
                baseline_etr = weighted_baseline_tax / weighted_agi if weighted_agi > 0 else 0
                new_etr = weighted_reform_tax / weighted_agi if weighted_agi > 0 else 0

                result = DistributionalResult(
                    income_group=group,
                    tax_change_total=weighted_tax_change_total,
                    tax_change_avg=weighted_tax_change_avg,
                    tax_change_pct_income=tax_change_pct_income,
                    share_of_total_change=0.0,
                    pct_with_increase=pct_with_increase,
                    pct_with_decrease=pct_with_decrease,
                    pct_unchanged=pct_unchanged,
                    baseline_etr=baseline_etr,
                    new_etr=new_etr,
                    etr_change=new_etr - baseline_etr,
                )

            results.append(result)
            total_tax_change += result.tax_change_total
            if result.pct_with_increase > 0 or result.pct_with_decrease > 0:
                total_affected += result.income_group.num_returns

        if abs(total_tax_change) > 0.001:
            for result in results:
                result.share_of_total_change = (
                    result.tax_change_total / total_tax_change if total_tax_change != 0 else 0.0
                )

        return DistributionalAnalysis(
            policy=policy,
            year=year,
            group_type=group_type,
            results=results,
            total_tax_change=total_tax_change,
            total_affected_returns=total_affected,
            engine="microsim",
            unit=TAX_UNIT,
        )

    def _analyze_households(
        self,
        policy: Policy,
        merged: pd.DataFrame,
        group_type: IncomeGroupType,
        year: int,
    ) -> DistributionalAnalysis:
        """Report the microsim result on CBO's household universe.

        Tax units are collapsed to households by ``household_id``, ranked by
        income before transfers and taxes divided by the square root of
        household size, and cut into groups holding equal numbers of people.
        Every dollar reported is unadjusted and per household, and the household
        weight is applied once — at the household — so an average really is an
        average over households.
        """
        households = aggregate_to_households(
            merged,
            sum_columns=("tax_change", "final_tax", "reform_tax"),
        )
        group_index = assign_people_weighted_groups(households, group_type)
        groups = build_household_groups(households, group_index, group_type)

        results: list[DistributionalResult] = []
        total_tax_change = 0.0
        total_affected = 0

        for index, group in enumerate(groups):
            members = households[group_index == index]
            if members.empty:
                results.append(
                    DistributionalResult(
                        income_group=group,
                        pct_unchanged=100.0,
                    )
                )
                continue

            weight = members["household_weight"].values
            weight_sum = weight.sum()
            change = members["tax_change"].values
            weighted_change = float((change * weight).sum())

            # Income before transfers and taxes less the household's baseline
            # federal income tax — the denominator CBO's "percent of income"
            # column is a percent of.
            after_tax = np.maximum(
                members["income_before_transfers_and_taxes"].values
                - members["final_tax"].values,
                1.0,
            )
            after_tax_avg = float((after_tax * weight).sum() / weight_sum)

            increased = float(weight[change > 0.01].sum())
            decreased = float(weight[change < -0.01].sum())
            baseline_income = float(
                (members["income_before_transfers_and_taxes"].values * weight).sum()
            )
            baseline_tax = float((members["final_tax"].values * weight).sum())
            reform_tax = float((members["reform_tax"].values * weight).sum())
            baseline_etr = baseline_tax / baseline_income if baseline_income > 0 else 0.0
            new_etr = reform_tax / baseline_income if baseline_income > 0 else 0.0

            result = DistributionalResult(
                income_group=group,
                tax_change_total=weighted_change / 1e9,
                tax_change_avg=weighted_change / weight_sum,
                tax_change_pct_income=(
                    (weighted_change / weight_sum) / after_tax_avg * 100
                    if after_tax_avg > 0
                    else 0.0
                ),
                share_of_total_change=0.0,
                pct_with_increase=increased / weight_sum * 100,
                pct_with_decrease=decreased / weight_sum * 100,
                pct_unchanged=(weight_sum - increased - decreased) / weight_sum * 100,
                baseline_etr=baseline_etr,
                new_etr=new_etr,
                etr_change=new_etr - baseline_etr,
            )
            results.append(result)
            total_tax_change += result.tax_change_total
            if result.pct_with_increase > 0 or result.pct_with_decrease > 0:
                total_affected += group.num_returns

        if abs(total_tax_change) > 0.001:
            for result in results:
                result.share_of_total_change = result.tax_change_total / total_tax_change

        return DistributionalAnalysis(
            policy=policy,
            year=year,
            group_type=group_type,
            results=results,
            total_tax_change=total_tax_change,
            total_affected_returns=total_affected,
            engine="microsim",
            unit=HOUSEHOLD,
        )

    def create_top_income_breakout(
        self,
        policy: Policy,
        year: int | None = None,
    ) -> DistributionalAnalysis:
        """Create detailed breakout for top income groups."""
        groups = aggregate_top_income_groups(self.brackets, self.total_returns)

        if year is None:
            year = first_year_in_force(policy)

        results = []
        total_tax_change = 0.0

        for group in groups:
            result = dispatch_distributional_effect(policy, group, brackets=self.brackets)
            results.append(result)
            total_tax_change += result.tax_change_total

        if abs(total_tax_change) > 0.001:
            for result in results:
                result.share_of_total_change = result.tax_change_total / total_tax_change

        return DistributionalAnalysis(
            policy=policy,
            year=year,
            group_type=IncomeGroupType.CUSTOM,
            results=results,
            total_tax_change=total_tax_change,
            total_affected_returns=sum(group.num_returns for group in groups),
        )
