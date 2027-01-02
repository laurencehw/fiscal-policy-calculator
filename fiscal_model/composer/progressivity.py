"""
Who bears each proposal: the highest-income fifth's share of its cost or benefit.

``scripts/derive_policy_tags.py`` needs one number per proposal to label it
progressive, neutral or regressive, and the older package variants in
``composer.py`` rank revenue raisers by the same number. It comes from the
:class:`~fiscal_model.distribution.DistributionalEngine` behind the "Who pays"
tables, cut into the same equal fifths as the tables on the proposal pages.

Some proposals have no table by fifth there: estate taxes, foreign income,
tariffs, carbon taxes, drug prices, IRS enforcement, premium credits, energy
credits, the AMT, and three Social Security options. The published table for a
corporate rate is by income range, and no published split fits the proposals on
employer health insurance and gains at death. Rather than reading those gaps as
"nobody pays", each such proposal takes the share for its kind of tax from
:data:`INCIDENCE_FALLBACKS`, whose notes give the source.

A share means something only beside what a proportional tax would put on the
same people, which is the ``proportional_share`` each result carries.

**The typed shares are ranking inputs, not scored results.** They order
proposals for selection and summarize a composed mix; they never enter
``ScoredMix.revenue_distribution_rows``, which carries engine output only. The
composer emits a caveat naming every component that took one.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)

# Group name used by DistributionalEngine for the top quintile.
TOP_QUINTILE_GROUP = "Top Quintile"

# A tax is proportional when it takes the same percentage of everyone's after-tax
# income. Each group then bears its own share of that income, so the top fifth's
# share of after-tax income is the line a burden is compared with. It depends on
# who is ranked. The engine's own tables give theirs, about 60% of the income on
# tax returns (:func:`_proportional_share`). These two serve the shares that come
# without incomes.
#
# Households: 48% of income after transfers and taxes in 2019 (CBO, publication
# 58353, Exhibit 21, report p. 29). The Bureau of Labor Statistics' spending survey
# gives 47.3% for 2022 (Table 1101).
PROPORTIONAL_TOP_QUINTILE_SHARE = 0.48
# Families and tax returns: 56% of cash income after federal taxes in 2025
# (Treasury, January 10, 2025, Table 2; ``treasury_2025_extension.csv``).
PROPORTIONAL_TOP_QUINTILE_SHARE_FAMILIES = 0.56


@dataclass(frozen=True)
class IncidenceFallback:
    """The top fifth's share for a kind of tax the engine has no table for."""

    share: float
    note: str
    # Corporate-side raisers are flagged rather than treated as a
    # household-level quintile share (the burden reaches households
    # through capital and wages, not a line on a return).
    is_corporate: bool = False
    # False when the raiser is not a household tax at all, so its share is
    # a placeholder and must not be read as "roughly proportional".
    is_household_tax: bool = True
    # What a proportional tax would put on the top fifth of the people
    # ``share`` ranks.
    proportional_share: float = PROPORTIONAL_TOP_QUINTILE_SHARE


# Keyed by kind of tax. Each share is a published one for that kind of tax, or
# says that it is not. None is an estimate for a particular proposal.
INCIDENCE_FALLBACKS: dict[str, IncidenceFallback] = {
    "payroll_above_cap": IncidenceFallback(
        0.98,
        "The base is wages above the Social Security cap, $184,500 in 2026. The "
        "top fifth of tax returns starts at about $120,000 of income, so nearly "
        "all of the base is in it.",
        proportional_share=PROPORTIONAL_TOP_QUINTILE_SHARE_FAMILIES,
    ),
    "niit": IncidenceFallback(
        0.99,
        "The net investment income tax starts at $200,000 of income for a "
        "single filer and $250,000 for a couple. The top fifth of tax returns "
        "starts at about $120,000.",
        proportional_share=PROPORTIONAL_TOP_QUINTILE_SHARE_FAMILIES,
    ),
    "estate": IncidenceFallback(
        0.90,
        "The tenth of earners with the highest incomes paid 90% of the estate "
        "tax in 2023 (Tax Policy Center, January 2024), so the top fifth paid "
        "at least that.",
        proportional_share=PROPORTIONAL_TOP_QUINTILE_SHARE_FAMILIES,
    ),
    "corporate": IncidenceFallback(
        0.71,
        "Corporate-side raiser. Counting down from the highest incomes in the "
        "Joint Committee on Taxation's 2031 table for a 28% rate (August 2021), "
        "the top fifth of returns bears 71% of the tax; the share is carried as "
        "a flag rather than a scored household distribution.",
        is_corporate=True,
        proportional_share=PROPORTIONAL_TOP_QUINTILE_SHARE_FAMILIES,
    ),
    "employer_health": IncidenceFallback(
        0.44,
        "CBO gives the highest-income fifth of households 44% of the income tax "
        "saved by the whole health insurance exclusion in 2019 (publication "
        "57413). No split of a limit on it is published.",
    ),
    "gains_at_death": IncidenceFallback(
        0.56,
        "CBO gives the highest-income fifth of households 56% of the benefit of "
        "leaving gains at death untaxed in 2019 (publication 57413). No split "
        "of a tax on them is published.",
    ),
    "consumption": IncidenceFallback(
        0.386,
        "Tariffs and carbon taxes are paid through prices, so the burden follows "
        "spending. The highest-income fifth of households did 38.6% of household "
        "spending in 2022 (Bureau of Labor Statistics, Consumer Expenditure "
        "Surveys, Table 1101).",
    ),
    "credit_repeal": IncidenceFallback(
        0.60,
        "The highest-income fifth of tax returns got about 60% of the clean "
        "energy credits that households claimed from 2006 to 2021 (Borenstein "
        "and Davis, NBER working paper 32688). The figure leaves out the "
        "credits that businesses claim.",
        proportional_share=PROPORTIONAL_TOP_QUINTILE_SHARE_FAMILIES,
    ),
    "compliance": IncidenceFallback(
        0.85,
        "This share is an assumption: no published split of what money for the "
        "IRS would collect was found. It lies between the 71% of a corporate tax "
        "and nearly all of a tax on high incomes, because CBO's method assumes "
        "that the IRS looks mainly at those two.",
        proportional_share=PROPORTIONAL_TOP_QUINTILE_SHARE_FAMILIES,
    ),
    "outlay_side": IncidenceFallback(
        0.50,
        "Raises money by cutting outlays (drug pricing) rather than by "
        "taxing households, so there is no household tax base to "
        "distribute; the share is a neutral placeholder for ranking only.",
        is_household_tax=False,
    ),
    "subsidy_repeal": IncidenceFallback(
        0.056,
        "The highest-income fifth of households got 5.6% of the premium tax "
        "credit in 2019, before the 2021 increase (CBO, publication 57413, "
        "Table 2).",
    ),
    "unclassified": IncidenceFallback(
        PROPORTIONAL_TOP_QUINTILE_SHARE,
        "No kind of tax matched this proposal, so it is ranked as proportional.",
    ),
}


#: Tax breaks with a documented family, by the preset's ``expenditure_type``.
_TAX_BREAK_FAMILIES = {
    "employer_health_limit": "employer_health",
    "gains_at_death": "gains_at_death",
}

#: The payroll proposals whose base is wages above the taxable maximum.
_ABOVE_THE_CAP = frozenset({"cap_90", "donut_250k", "eliminate_cap"})


@dataclass(frozen=True)
class PresetIncidence:
    """Where one revenue preset's burden lands, and how we know."""

    preset_name: str
    top_quintile_share: float
    representable: bool          # True when the engine produced a real table
    # "microsim" | "synthetic" | "published" | "score" | "fallback:<family>"
    source: str
    family: str                  # incidence family, always classified
    is_corporate: bool = False
    is_household_tax: bool = True
    # What a proportional tax would put on the top fifth of the same people.
    proportional_share: float = PROPORTIONAL_TOP_QUINTILE_SHARE
    # Engine rows, signed $B by group name (positive = tax increase for
    # that group). Empty when not representable. Displayed tables must
    # keep the sign — a group that nets a cut under a raising preset is
    # not "bearing burden"; only the *ranking* uses absolute magnitudes.
    quintile_billions: tuple[tuple[str, float], ...] = ()

    @property
    def note(self) -> str:
        """One-line explanation of where ``top_quintile_share`` came from."""
        if self.representable:
            return (
                f"Quintile table from the {self.source} distributional path."
            )
        return INCIDENCE_FALLBACKS[self.family].note


def incidence_family(preset_data: dict[str, Any]) -> str:
    """Classify a preset into a documented incidence family.

    Reads the same ``is_*`` flags ``preset_handler.create_policy_from_preset``
    routes on, so the classification cannot drift from the policy the
    composer actually builds.
    """
    if preset_data.get("is_payroll"):
        payroll_type = preset_data.get("payroll_type")
        if payroll_type == "expand_niit":
            return "niit"
        return "payroll_above_cap" if payroll_type in _ABOVE_THE_CAP else "unclassified"
    if preset_data.get("is_estate"):
        return "estate"
    if preset_data.get("is_corporate") or preset_data.get("is_international"):
        return "corporate"
    if preset_data.get("is_amt") and preset_data.get("amt_type") == "repeal_corporate":
        return "corporate"
    if preset_data.get("is_trade"):
        return "consumption"
    if preset_data.get("is_climate"):
        # A carbon tax is paid at the pump; repealing a credit is not. Only owners of plants
        # and factories claim the credits that are left on today's law.
        climate_type = str(preset_data.get("climate_type", ""))
        if climate_type.startswith("carbon"):
            return "consumption"
        return "corporate" if climate_type.endswith("credits_left") else "credit_repeal"
    if preset_data.get("is_enforcement"):
        return "compliance"
    if preset_data.get("is_pharma"):
        return "outlay_side"
    if preset_data.get("is_ptc"):
        return "subsidy_repeal"
    if preset_data.get("is_expenditure"):
        return _TAX_BREAK_FAMILIES.get(str(preset_data.get("expenditure_type")), "unclassified")
    return "unclassified"


def _proportional_share(groups: Sequence[Any]) -> float:
    """What a proportional tax would put on the top fifth of the people in a table.

    That is their share of the table's income after income tax. The published
    tables, and the families behind two of the credit scores, carry no taxes.
    Both count families, so they take the Treasury's share.
    """
    if not any(group.baseline_tax for group in groups):
        return PROPORTIONAL_TOP_QUINTILE_SHARE_FAMILIES
    after_tax = {group.name: group.total_agi - group.baseline_tax for group in groups}
    return after_tax[TOP_QUINTILE_GROUP] / sum(after_tax.values())


def measure_incidence(
    preset_name: str,
    preset_data: dict[str, Any],
    policy: Any,
    engine: Any,
    group_type: Any,
) -> PresetIncidence:
    """Run the distribution engine for one preset, falling back when it is silent.

    ``engine`` is a :class:`DistributionalEngine` and ``group_type`` an
    ``IncomeGroupType`` — injected so the composer owns the (expensive)
    engine instance and this module stays import-light. The groups hold equal
    counts, as on the proposal pages (``result_views.distribution_view``).
    """
    family = incidence_family(preset_data)
    rows: tuple[tuple[str, float], ...] = ()
    engine_name = "synthetic"
    groups: list[Any] = []

    try:
        analysis = engine.analyze_policy(policy, group_type=group_type, equal_count=True)
        engine_name = getattr(analysis, "engine", "synthetic")
        groups = [result.income_group for result in analysis.results]
        rows = tuple(
            (result.income_group.name, float(result.tax_change_total))
            for result in analysis.results
        )
    except Exception as exc:  # engine failure is a fallback, never a crash
        logger.warning(
            "Distributional path failed for preset '%s' (%s); using the %s "
            "incidence fallback.",
            preset_name,
            exc,
            family,
        )
        rows = ()

    # The concentration *ranking* uses absolute magnitudes so a group's
    # net cut still counts as engagement with that group; the signed rows
    # themselves are preserved for display.
    total = sum(abs(value) for _, value in rows)
    if total > 0:
        top = sum(
            abs(value) for name, value in rows if name == TOP_QUINTILE_GROUP
        )
        return PresetIncidence(
            preset_name=preset_name,
            top_quintile_share=top / total,
            representable=True,
            source=engine_name,
            family=family,
            is_corporate=INCIDENCE_FALLBACKS[family].is_corporate,
            is_household_tax=INCIDENCE_FALLBACKS[family].is_household_tax,
            proportional_share=_proportional_share(groups),
            quintile_billions=rows,
        )

    fallback = INCIDENCE_FALLBACKS[family]
    return PresetIncidence(
        preset_name=preset_name,
        top_quintile_share=fallback.share,
        representable=False,
        source=f"fallback:{family}",
        family=family,
        is_corporate=fallback.is_corporate,
        is_household_tax=fallback.is_household_tax,
        proportional_share=fallback.proportional_share,
    )


def weighted_top_quintile_share(
    weighted_shares: list[tuple[float, float]],
) -> float:
    """Revenue-weighted mean top-quintile share for a set of components.

    ``weighted_shares`` is ``[(revenue_magnitude_billions, top_share), ...]``.
    Returns 0.0 for an empty or zero-weight set. This is the mix-level
    "burden concentration" number the Package Studio compares across
    variants; like its inputs it mixes engine output with documented
    fallbacks, so it is a ranking summary rather than a scored table.
    """
    total = sum(weight for weight, _ in weighted_shares)
    if total <= 0:
        return 0.0
    return sum(weight * share for weight, share in weighted_shares) / total


__all__ = [
    "INCIDENCE_FALLBACKS",
    "PROPORTIONAL_TOP_QUINTILE_SHARE",
    "PROPORTIONAL_TOP_QUINTILE_SHARE_FAMILIES",
    "TOP_QUINTILE_GROUP",
    "IncidenceFallback",
    "PresetIncidence",
    "incidence_family",
    "measure_incidence",
    "weighted_top_quintile_share",
]
