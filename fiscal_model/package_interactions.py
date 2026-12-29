"""Which of a Build package's list prices can be added, and which cannot.

The Build page quotes **published list prices** and sums them. That sum is exact
only when the selected policies do not touch each other's tax base, and the
page used to say so with one blanket sentence ("interactions are not modeled")
that read the same for a package of two unrelated items and for a package whose
two members demonstrably overlap. This module replaces the blanket sentence
with a classification of the package, and adds -- optionally, lazily -- a
measured size for the one family of overlaps the repository's CPS microsim can
actually price.

**What this module does not do.** It never changes a list price and never
changes ``sum(catalog[bid].score ...)``. Build does not call the scorer, and
nothing here lets it start. The classification is a *disclosure*; the measured
share is an *approximation shown beside the total*, never folded into it.

Three honest tiers of claim, in the order the evidence runs out:

``interacting`` (and, once measured, ``interacting_measured``)
    The pair's reforms move the same base inside ``MicroTaxCalculator`` -- an
    ordinary-rate change and a SALT / standard-deduction change are the case
    that matters (the SALT-cap reform changes taxable income, and a rate change
    is a rate on taxable income). Those can be priced jointly on the household
    file, over ten tax years with each year's own incomes and law, and the
    interaction reported as a **share** of each member's own standalone yield.
    Shares, not dollars: a page's score comes from other tables than this file, so
    a dollar interaction from it would be quoted beside a score it doesn't add up to.

``structurally_additive``
    The calculator composes the pair additively **by construction** -- an
    ordinary-rate change is added to the result *after* ``calculate`` has run,
    so it cannot see an AMT exemption or a credit schedule, and two credits'
    schedules are computed independently. That is a fact about the code, not a
    measurement, and is labelled as one: a zero from a post-hoc adder says
    nothing about whether the real provisions interact.

``additive_only_unmodelled``
    Everything else -- corporate, estate, payroll, tariffs, the TCJA
    composite, most tax expenditures, drug pricing, the ACA credit,
    enforcement. :func:`microsim_reforms` returns ``{}`` for these, so there is
    nothing to measure with. The package says so and, where
    two members share a channel (two corporate-base items, say), names the pair.

Nothing here invents a model constant. The classification table is a statement
about which channel each policy acts on; the only numbers are those the
household file gives under the laws the "Who pays" tables already state.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import combinations
from typing import Any

from fiscal_model.edition import current_edition
from fiscal_model.spending_options import CHANNEL_LABELS as _SPENDING_CHANNEL_LABELS
from fiscal_model.spending_options import SPENDING_OPTIONS as _SPENDING_OPTIONS

# ── Statuses ─────────────────────────────────────────────────────────────
STATUS_SINGLE = "single"
STATUS_NO_OVERLAP = "no_overlap"
STATUS_STRUCTURALLY_ADDITIVE = "structurally_additive"
STATUS_INTERACTING_UNMEASURED = "interacting_unmeasured"
STATUS_INTERACTING_MEASURED = "interacting_measured"
STATUS_ADDITIVE_ONLY_UNMODELLED = "additive_only_unmodelled"

#: Every value ``PackageInteractionReport.status`` can take. The first, third,
#: fifth and sixth are the four a reader of the brief expects; ``unmeasured``
#: exists because "this pair interacts and can be measured" is a different
#: sentence from "this pair was measured", and the page must not say the
#: second when only the first is true.
STATUSES: tuple[str, ...] = (
    STATUS_SINGLE,
    STATUS_NO_OVERLAP,
    STATUS_STRUCTURALLY_ADDITIVE,
    STATUS_INTERACTING_UNMEASURED,
    STATUS_INTERACTING_MEASURED,
    STATUS_ADDITIVE_ONLY_UNMODELLED,
)

# ── Pair kinds ───────────────────────────────────────────────────────────
KIND_NO_OVERLAP = "no_overlap"
KIND_STRUCTURALLY_ADDITIVE = "structurally_additive"
KIND_INTERACTING = "interacting"
KIND_UNMODELLED = "unmodelled"
KIND_INCONSISTENT_PRICE = "inconsistent_list_price"

# ── Channels ─────────────────────────────────────────────────────────────
#: Channels the household calculation can express.
ORDINARY_RATE = "ordinary_rate"
SALT_ITEMIZATION = "salt_itemization"
STD_DEDUCTION = "std_deduction"
AMT_EXEMPTION = "amt_exemption"
REFUNDABLE_CREDIT = "refundable_credit"
MICROSIM_CHANNELS: frozenset[str] = frozenset(
    {ORDINARY_RATE, SALT_ITEMIZATION, STD_DEDUCTION, AMT_EXEMPTION, REFUNDABLE_CREDIT}
)

_TCJA_COMPOSITE = frozenset(
    {
        "tcja_composite",
        ORDINARY_RATE,
        STD_DEDUCTION,
        SALT_ITEMIZATION,
        AMT_EXEMPTION,
        REFUNDABLE_CREDIT,
        "estate",
    }
)

#: ``build_id -> channels the policy acts on``. Hand-kept on purpose: it is a
#: claim about each policy's mechanism, and a test fails if a catalog id has no
#: entry, so a new Build option cannot arrive with no answer to "what does it
#: touch". A *channel* is a base or instrument, not a policy area -- the
#: mortgage deduction and the SALT cap share ``salt_itemization`` because both
#: decide who itemizes.
INTERACTION_CHANNELS: dict[str, frozenset[str]] = {
    # TCJA composites (several instruments at once; no microsim path)
    "tcja-full-extension": _TCJA_COMPOSITE,
    "tcja-extension-no-salt-cap": _TCJA_COMPOSITE,
    "tcja-rates-only": frozenset({"tcja_composite", ORDINARY_RATE}),
    # Corporate
    "corporate-28pct": frozenset({"corporate"}),
    "corporate-15pct": frozenset({"corporate"}),
    # Companies buy shares back out of what is left after the corporate income tax.
    "stock-buyback-tax-4pct": frozenset({"corporate"}),
    # Credits
    "ctc-expansion-2021": frozenset({REFUNDABLE_CREDIT}),
    "american-family-act-child-credit": frozenset({REFUNDABLE_CREDIT}),
    "ctc-extension": frozenset({REFUNDABLE_CREDIT}),
    "eitc-childless-expansion": frozenset({REFUNDABLE_CREDIT}),
    # Estate
    "estate-extend-tcja": frozenset({"estate"}),
    "estate-exemption-3-5m": frozenset({"estate"}),
    "estate-repeal": frozenset({"estate"}),
    # Payroll
    "ss-cap-90pct": frozenset({"payroll"}),
    "ss-donut-250k": frozenset({"payroll"}),
    "ss-cover-state-local": frozenset({"payroll"}),
    "ss-payroll-rate-13-4": frozenset({"payroll"}),
    "ss-chained-cpi-cola": frozenset({"social_security_benefits"}),
    "ss-retirement-age-68": frozenset({"social_security_benefits"}),
    "ss-cap-eliminate": frozenset({"payroll"}),
    "niit-expand": frozenset({"payroll"}),
    # AMT
    "amt-extend-tcja-relief": frozenset({AMT_EXEMPTION}),
    "amt-repeal-individual": frozenset({AMT_EXEMPTION}),
    "amt-repeal-corporate": frozenset({"corporate"}),
    # Health
    "aca-ptc-extend-enhanced": frozenset({"health_credit"}),
    "aca-ptc-repeal": frozenset({"health_credit"}),
    "cap-employer-health-exclusion": frozenset({"employer_health"}),
    # Itemised deductions and other tax expenditures
    "mortgage-deduction-eliminate": frozenset({SALT_ITEMIZATION}),
    "salt-cap-repeal": frozenset({SALT_ITEMIZATION}),
    "salt-cap-40k-permanent": frozenset({SALT_ITEMIZATION}),
    "salt-deduction-eliminate": frozenset({SALT_ITEMIZATION}),
    "charitable-deduction-cap": frozenset({SALT_ITEMIZATION}),
    # P.L. 119-21's temporary deductions. They reduce the same taxable income,
    # and CBO prices each alone with no combined figure, so picking two is
    # interacting and unmeasured. Each is scored alone from Treasury's claims
    # (lane BL1); the CPS tax units carry no tips, overtime or car-loan
    # interest, so the overlap has no microsim path.
    "tips-deduction-permanent": frozenset({"pl119_21_deductions"}),
    "overtime-deduction-permanent": frozenset({"pl119_21_deductions"}),
    "senior-deduction-permanent": frozenset({"pl119_21_deductions"}),
    "car-loan-interest-deduction-permanent": frozenset({"pl119_21_deductions"}),
    "step-up-basis-eliminate": frozenset({"capital_gains", "estate"}),
    # Ordinary rates
    "top-rate-39-6": frozenset({ORDINARY_RATE}),
    # A surtax on adjusted gross income, which counts capital gains
    "millionaires-surtax-act": frozenset({"income_surtax", "capital_gains"}),
    "working-americans-surtax": frozenset({"income_surtax", "capital_gains"}),
    # A limit on the income tax of people under a set income
    "working-americans-tax-cut": frozenset({"tax_limit"}),
    # A larger standard deduction, two credits and higher top rates in one bill. Most people
    # who itemize today would stop, the AMT takes part of the gain back from some couples,
    # and the 2025 law's deductions come off the same taxable income.
    "keep-your-pay-act": frozenset(
        {
            STD_DEDUCTION,
            SALT_ITEMIZATION,
            AMT_EXEMPTION,
            ORDINARY_RATE,
            REFUNDABLE_CREDIT,
            "pl119_21_deductions",
            "tax_limit",
        }
    ),
    # International (acts on the corporate base)
    "gilti-reform": frozenset({"corporate", "international"}),
    "fdii-repeal": frozenset({"corporate", "international"}),
    "pillar-two-adoption": frozenset({"corporate", "international"}),
    "international-package": frozenset({"corporate", "international"}),
    # Enforcement, drug pricing
    "irs-enforcement-ira": frozenset({"enforcement"}),
    "irs-enforcement-double": frozenset({"enforcement"}),
    "drug-negotiation-expand": frozenset({"drug_pricing"}),
    # The cap for private insurance costs the government tax through employer
    # premiums, which are not taxed. It changes no price Medicare pays.
    "insulin-cap-universal": frozenset({"employer_health"}),
    "drug-reference-pricing": frozenset({"drug_pricing"}),
    # Tariffs
    "tariffs-end-added-since-2025": frozenset({"tariff"}),
    "tariffs-end-60-economies": frozenset({"tariff"}),
    "tariffs-end-metals": frozenset({"tariff"}),
    "tariffs-end-vehicles": frozenset({"tariff"}),
    "tariff-all-imports-2pt": frozenset({"tariff"}),
    "tariff-universal-10pct": frozenset({"tariff"}),
    "tariff-china-60pct": frozenset({"tariff"}),
    "tariff-auto-25pct": frozenset({"tariff"}),
    "tariff-steel-aluminum-25pct": frozenset({"tariff"}),
    "tariff-reciprocal": frozenset({"tariff"}),
    # Climate / energy
    "ira-clean-energy-repeal": frozenset({"climate_credits"}),
    "carbon-tax-50": frozenset({"carbon_tax"}),
    "ev-credit-repeal": frozenset({"climate_credits"}),
    # CBO's spending options. Two options on the same program are interacting and
    # unmeasured: CBO prices each alone. No microsim path.
    **{option.build_id: option.channels for option in _SPENDING_OPTIONS},
}

#: What a measured member may change: a rate on ordinary income and the itemized deductions.
#: A tax credit and a surtax on all income are not in it. The first doesn't depend on
#: either, and the second is worked out on income before any deduction.
_MEASURED_LEVERS: frozenset[str] = frozenset(
    {
        "income_rate_change",
        "income_rate_change_threshold",
        "salt_cap",
        "mortgage_interest_limit",
        "charitable_value_cap",
    }
)

#: Build ids whose law, as the "Who pays" tables state it, changes only those.
#: Static so ``classify_package`` stays cheap; a test pins it to what
#: :func:`microsim_reforms` returns, so it cannot drift from the code it describes.
MICROSIM_MEASURABLE_IDS: frozenset[str] = frozenset(
    {
        "top-rate-39-6",
        "salt-cap-repeal",
        "salt-cap-40k-permanent",
        "charitable-deduction-cap",
        "salt-deduction-eliminate",
        "mortgage-deduction-eliminate",
    }
)

#: Reforms built here because the "Who pays" tables work them out another way, which this
#: must not change (lane BL3). They are the same in every year.
_OVERLAP_ONLY_REFORMS: dict[str, dict[str, Any]] = {
    "charitable-deduction-cap": {"charitable_value_cap": 0.28},
}

#: Corporate rates the Build options set, and the foreign-income options whose
#: value depends on them. The archived Biden package and Pillar Two are left out:
#: neither has a score on today's law, so Build never adds them up.
_CORPORATE_RATES: dict[str, float] = {"corporate-28pct": 0.28, "corporate-15pct": 0.15}
_FOREIGN_INCOME_IDS: frozenset[str] = frozenset({"gilti-reform", "fdii-repeal"})

#: Ending the deduction for mortgage interest is worth more or less with another limit on
#: state and local taxes beside it, because that limit decides with who itemizes. The options
#: that change it, and the ``SaltCapBaseline`` each one leaves in force. The tax returns behind
#: the scores of all of them do this.
_MORTGAGE_ID = "mortgage-deduction-eliminate"
_SALT_LIMIT_AFTER: dict[str, str] = {
    "salt-deduction-eliminate": "NO_DEDUCTION",
    "salt-cap-repeal": "LAPSED_CAP",
    "salt-cap-40k-permanent": "RAISED_CAP_PERMANENT",
}

#: Deductions and credits that come after adjusted gross income on a tax return, so a
#: surtax on adjusted gross income does not change with them. The two credits also end
#: far below its threshold.
_AFTER_ADJUSTED_GROSS_INCOME: tuple[str, ...] = (
    "salt-cap-repeal",
    "salt-cap-40k-permanent",
    "salt-deduction-eliminate",
    "mortgage-deduction-eliminate",
    "charitable-deduction-cap",
    "tips-deduction-permanent",
    "overtime-deduction-permanent",
    "senior-deduction-permanent",
    "car-loan-interest-deduction-permanent",
    "ctc-expansion-2021",
    "american-family-act-child-credit",
    "eitc-childless-expansion",
)

#: Bills that add a tax on adjusted gross income above $1 million.
_SURTAX_BILLS: tuple[str, ...] = ("millionaires-surtax-act", "working-americans-surtax")

#: Pairs the law keeps apart. The limit on the income tax in S. 4083 ends at $161,000 of
#: income, far below the top rate and the surtaxes. The senior and car-loan deductions phase out
#: completely by $250,000 of income (IRC 151(d)(5)(C), 163(h)(4)), and the
#: top-rate option starts at $400,000 of taxable income. The credit for workers
#: without children depends on earnings and adjusted gross income (IRC 32), which
#: a tax rate and the itemized deductions leave alone.
#: Nobody with a child can claim it, and the child credit needs one.
_NO_OVERLAP_BY_LAW: frozenset[frozenset[str]] = frozenset(
    {
        frozenset({"senior-deduction-permanent", "top-rate-39-6"}),
        frozenset({"car-loan-interest-deduction-permanent", "top-rate-39-6"}),
        frozenset({"eitc-childless-expansion", "top-rate-39-6"}),
        frozenset({"eitc-childless-expansion", "salt-cap-repeal"}),
        frozenset({"eitc-childless-expansion", "salt-deduction-eliminate"}),
        frozenset({"eitc-childless-expansion", "mortgage-deduction-eliminate"}),
        frozenset({"eitc-childless-expansion", "charitable-deduction-cap"}),
        frozenset({"eitc-childless-expansion", "ctc-expansion-2021"}),
        frozenset({"eitc-childless-expansion", "american-family-act-child-credit"}),
        *(
            frozenset({surtax, other})
            for surtax in _SURTAX_BILLS
            for other in (*_AFTER_ADJUSTED_GROSS_INCOME, "working-americans-tax-cut")
        ),
        frozenset({"working-americans-tax-cut", "top-rate-39-6"}),
        frozenset({"working-americans-tax-cut", "eitc-childless-expansion"}),
    }
)

#: Channel pairs the calculator composes additively *by construction* (an
#: ordinary-rate change is added after ``calculate``; two credits' schedules
#: are computed independently). Unordered.
_STRUCTURALLY_ADDITIVE: frozenset[frozenset[str]] = frozenset(
    {
        frozenset({ORDINARY_RATE}),  # two rate changes: both post-hoc adders
        frozenset({ORDINARY_RATE, AMT_EXEMPTION}),
        frozenset({ORDINARY_RATE, REFUNDABLE_CREDIT}),
        frozenset({REFUNDABLE_CREDIT}),
    }
)

#: Channel pairs that change the same base inside the calculator, so the joint
#: score is not the sum. Unordered. The first two rows carry the evidence in
#: this module's tests; the rest follow from the same mechanism (a deduction,
#: the AMT exemption and the standard deduction all enter taxable income or the
#: AMT preference add-back together).
_INTERACTING: frozenset[frozenset[str]] = frozenset(
    {
        frozenset({ORDINARY_RATE, SALT_ITEMIZATION}),
        frozenset({ORDINARY_RATE, STD_DEDUCTION}),
        frozenset({SALT_ITEMIZATION, STD_DEDUCTION}),
        frozenset({SALT_ITEMIZATION, AMT_EXEMPTION}),
        frozenset({STD_DEDUCTION, AMT_EXEMPTION}),
        frozenset({REFUNDABLE_CREDIT, STD_DEDUCTION}),
    }
)

# ── Reform families (the clash guard) ────────────────────────────────────
#: Keys one ``apply_reform`` call applies *in sequence*, so a later reform in
#: the same family silently overrides or re-bases an earlier one. Two reforms
#: touching one family are one instrument set twice, not two policies, and the
#: joint score of that is not defined -- refuse rather than return a number
#: that is just whichever reform came second.
_FAMILIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("ctc", ("ctc_", "actc_")),
    ("eitc", ("eitc_",)),
    ("rebate", ("rebate_",)),
    ("rates", ("rate_changes", "new_top_rate")),
    ("salt", ("salt_cap",)),
    ("std_deduction", ("std_deduction",)),
    ("amt", ("amt_",)),
    ("charitable", ("charitable_",)),
    ("mortgage", ("mortgage_interest_",)),
)

#: What one proposal changes: for each tax year, keys of ``apply_reform`` in its dollars.
ReformsByYear = Mapping[int, Mapping[str, Any]]

#: The one family that *is* composed rather than refused: an ordinary-rate
#: ``income_rate_change`` tranche is a linear add-on, so two of them stack as
#: separate tranches and the joint is exactly the sum.
_TRANCHE_KEYS = ("income_rate_change", "income_rate_change_threshold")


class ReformClashError(ValueError):
    """Two reforms set the same instrument, so ``apply_reform`` would let one win."""


def _family_of(key: str) -> str | None:
    for family, prefixes in _FAMILIES:
        if key.startswith(prefixes):
            return family
    return None


def _families(reform: Mapping[str, Any]) -> set[str]:
    return {f for f in (_family_of(k) for k in reform) if f is not None}


def merge_reforms(
    reforms: Sequence[Mapping[str, Any]],
) -> tuple[dict[str, Any], list[tuple[float, float]]]:
    """Merge reform dicts for one joint ``apply_reform`` call.

    Returns ``(merged, tranches)``: the merged dict (carrying at most one
    ordinary-rate tranche) and the *remaining* ``(threshold, rate)`` tranches
    to be added afterwards, exactly as the engine adds its own. Raises
    :class:`ReformClashError` when two reforms touch the same key or the same
    reform family, because ``apply_reform`` would then apply them in sequence
    and the later one would win.
    """
    merged: dict[str, Any] = {}
    claimed_families: dict[str, int] = {}
    tranches: list[tuple[float, float]] = []

    for index, reform in enumerate(reforms):
        for key, value in reform.items():
            if key in _TRANCHE_KEYS:
                continue
            if key in merged:
                raise ReformClashError(f"both reforms set {key!r}")
            merged[key] = value
        for family in _families({k: v for k, v in reform.items() if k not in _TRANCHE_KEYS}):
            owner = claimed_families.setdefault(family, index)
            if owner != index:
                raise ReformClashError(f"both reforms set the {family!r} instrument")
        if "income_rate_change" in reform:
            tranches.append(
                (
                    float(reform.get("income_rate_change_threshold", 0.0) or 0.0),
                    float(reform["income_rate_change"]),
                )
            )

    # Canonical order so the result cannot depend on argument order.
    tranches.sort()
    if tranches:
        first_threshold, first_rate = tranches[0]
        merged["income_rate_change"] = first_rate
        merged["income_rate_change_threshold"] = first_threshold
    return merged, tranches[1:]


# ── The microsim (lazy; everything below is only reached on demand) ──────
def _years() -> range:
    """The ten tax years an overlap adds up, from the first fiscal year that Build shows."""
    from fiscal_model.baseline import APP_DEFAULT_START_YEAR

    return range(APP_DEFAULT_START_YEAR, APP_DEFAULT_START_YEAR + 10)


def joint_tax_changes(packages: Sequence[Sequence[ReformsByYear]]) -> list[float]:
    """Change in final tax of each package over the years its members name, $B (+ = revenue).

    Every year has its own families and its own law (:mod:`fiscal_model.microsim.year_law`).
    A package is one ``apply_reform`` call for the merged reform plus any extra ordinary-rate
    tranches, added the way the engine adds its own. Raises :class:`ReformClashError` on a clash.
    """
    import numpy as np

    from fiscal_model.microsim.year_law import calculator_in, households_in

    totals = [0.0] * len(packages)
    for year in sorted({year for package in packages for member in package for year in member}):
        families = households_in(year)
        weights = families["weight"].to_numpy(dtype=float)
        today = calculator_in(year).calculate(families)["final_tax"].to_numpy()
        for place, package in enumerate(packages):
            merged, extra = merge_reforms([member[year] for member in package if member.get(year)])
            if not merged:
                continue
            calculator = calculator_in(year)
            result = calculator.apply_reform(families, merged)
            final_tax = result["final_tax"].to_numpy().copy()
            if extra:
                taxable = result["taxable_income"].to_numpy()
                gains = np.minimum(calculator.preferential_income(result), np.maximum(0, taxable))
                ordinary = np.maximum(0, taxable - gains)
                for threshold, rate in extra:
                    final_tax += np.maximum(0, ordinary - threshold) * rate
            totals[place] += float(((final_tax - today) * weights).sum() / 1e9)
    return totals


@dataclass(frozen=True)
class InteractionMeasurement:
    """A measured pairwise interaction on the household file.

    ``a`` and ``b`` are ordered ``a < b`` so the object is the same whichever
    way the pair was asked. ``standalone_*``, ``joint`` and ``interaction`` are
    **$B over the ten tax years, revenue convention**. They are *not* the scores
    that Build adds up, which rest on other tables, so only the shares are
    meant to be shown. ``share_of_*`` is the interaction as a
    fraction of that member's own ``abs(standalone)`` yield: negative means the
    pair raises less revenue than its two standalone scores summed.
    """

    a: str
    b: str
    #: ``None`` where only the overlap is computed (a corporate rate's own yield
    #: is the scoring module's and is not needed for the share).
    standalone_a: float | None
    standalone_b: float | None
    joint: float | None
    interaction: float
    share_of_a: float | None
    share_of_b: float | None
    #: The member the headline share is quoted against: the rate item when
    #: exactly one member is an ordinary-rate change, else the larger yield.
    reference: str
    #: ``microsim`` (CPS tax units) or ``calculator`` (the scoring formulas).
    method: str = "microsim"

    @property
    def share(self) -> float | None:
        return self.share_of_a if self.reference == self.a else self.share_of_b


def _share(interaction: float, standalone: float) -> float | None:
    if abs(standalone) < 1e-12:
        return None
    return interaction / abs(standalone)


@lru_cache(maxsize=64)
def _reforms_of(edition: str, build_id: str) -> dict[int, dict[str, Any]]:
    del edition  # the key only: the amounts in a year's dollars come from it
    if build_id in _OVERLAP_ONLY_REFORMS:
        return {year: dict(_OVERLAP_ONLY_REFORMS[build_id]) for year in _years()}
    from fiscal_model.app_data import PRESET_POLICIES
    from fiscal_model.composer.composer import _build_preset_policy
    from fiscal_model.distribution_laws import first_year_in_force, policy_to_microsim_law
    from fiscal_model.preset_ids import preset_id_for_token

    label = next(
        (k for k in PRESET_POLICIES if preset_id_for_token(k) == build_id), None
    )
    if label is None:
        return {}
    policy, _ = _build_preset_policy(label, PRESET_POLICIES[label])
    first = first_year_in_force(policy)
    found = {}
    for year in _years():
        law = policy_to_microsim_law(policy, year)
        if law is None or law.baseline or not law.reform.keys() <= _MEASURED_LEVERS:
            return {}
        if year >= first:
            found[year] = dict(law.reform)
    return found


def microsim_reforms(build_id: str) -> dict[int, dict[str, Any]]:
    """What the member changes in each of the ten tax years, in that year's dollars.

    Empty when the policy has no microsim path here (or no preset to build one from). The
    laws are the ones its "Who pays" table runs
    (:func:`fiscal_model.distribution_laws.policy_to_microsim_law`); nothing here translates
    a policy itself, except the entries of ``_OVERLAP_ONLY_REFORMS``.
    """
    return dict(_reforms_of(current_edition(), build_id))


def _measurement(
    a: str, b: str, alone_a: float, alone_b: float, joint: float, *, a_is_rate: bool, b_is_rate: bool
) -> InteractionMeasurement:
    interaction = joint - (alone_a + alone_b)
    if a_is_rate != b_is_rate:
        reference = a if a_is_rate else b
    else:
        reference = a if abs(alone_a) >= abs(alone_b) else b
    return InteractionMeasurement(
        a=a,
        b=b,
        standalone_a=alone_a,
        standalone_b=alone_b,
        joint=joint,
        interaction=interaction,
        share_of_a=_share(interaction, alone_a),
        share_of_b=_share(interaction, alone_b),
        reference=reference,
    )


def _changes_a_rate(reforms: ReformsByYear) -> bool:
    return any({"income_rate_change", "new_top_rate"} & set(law) for law in reforms.values())


def measure_reforms(
    a_id: str,
    reforms_a: ReformsByYear,
    b_id: str,
    reforms_b: ReformsByYear,
) -> InteractionMeasurement | None:
    """Measure the interaction between two explicit reforms, each given by tax year.

    ``None`` when either reform is empty (nothing to measure with) or the two
    clash (see :func:`merge_reforms`). The pair is canonicalised, so
    ``measure_reforms(a, ra, b, rb) == measure_reforms(b, rb, a, ra)``.
    """
    if not any(reforms_a.values()) or not any(reforms_b.values()):
        return None
    if b_id < a_id:
        a_id, reforms_a, b_id, reforms_b = b_id, reforms_b, a_id, reforms_a
    try:
        alone_a, alone_b, joint = joint_tax_changes(
            [[reforms_a], [reforms_b], [reforms_a, reforms_b]]
        )
    except ReformClashError:
        return None
    return _measurement(
        a_id,
        b_id,
        alone_a,
        alone_b,
        joint,
        a_is_rate=_changes_a_rate(reforms_a),
        b_is_rate=_changes_a_rate(reforms_b),
    )


def _is_mortgage_pair(a: str, b: str) -> bool:
    """True for the end of the mortgage interest deduction beside a change to the SALT one."""
    pair = {a, b}
    return _MORTGAGE_ID in pair and bool(pair & set(_SALT_LIMIT_AFTER))


def _is_formula_pair(a: str, b: str) -> bool:
    """True for a pair where one member is scored again with the other in force."""
    pair = {a, b}
    corporate = bool(pair & set(_CORPORATE_RATES)) and bool(pair & _FOREIGN_INCOME_IDS)
    return corporate or _is_mortgage_pair(a, b)


def _foreign_income_revenue(build_id: str, corporate_rate: float) -> float:
    """A foreign-income proposal's first full year at one corporate rate, $B."""
    from fiscal_model import foreign_income

    create = {
        "gilti-reform": foreign_income.create_foreign_profits_full_rate,
        "fdii-repeal": foreign_income.create_export_deduction_repeal,
    }[build_id]
    policy = create(corporate_rate=corporate_rate)
    static = policy.estimate_static_revenue_effect(0.0)
    return float(static - policy.estimate_behavioral_offset(static))


def _mortgage_revenue(limit_on_taxes: str) -> float:
    """The mortgage page's ten-year score under one limit on state and local taxes, $B."""
    from fiscal_model import FiscalPolicyScorer
    from fiscal_model.baseline import APP_DEFAULT_START_YEAR
    from fiscal_model.tax_expenditures import SaltCapBaseline, create_eliminate_mortgage_deduction

    policy = create_eliminate_mortgage_deduction(
        start_year=APP_DEFAULT_START_YEAR, salt_baseline=SaltCapBaseline[limit_on_taxes]
    )
    result = FiscalPolicyScorer(start_year=APP_DEFAULT_START_YEAR).score_policy(policy)
    return -float(result.final_deficit_effect.sum())


def _measure_formula_pair(a: str, b: str) -> InteractionMeasurement:
    """Overlap of two proposals, one of which is scored again with the other in force.

    A foreign-income proposal is worked out at the new corporate rate. That changes it by
    the same share in every year. The end of the mortgage interest deduction is scored under
    the limit on state and local taxes that the other proposal leaves. The share is over ten
    years, as Build's totals are.
    """
    from fiscal_model.corporate import CURRENT_CORPORATE_RATE

    if _is_mortgage_pair(a, b):
        other, reference = (a, b) if b == _MORTGAGE_ID else (b, a)
        alone = _mortgage_revenue("CURRENT_LAW")
        overlap = _mortgage_revenue(_SALT_LIMIT_AFTER[other]) - alone
    else:
        corporate, reference = (a, b) if a in _CORPORATE_RATES else (b, a)
        alone = _foreign_income_revenue(reference, CURRENT_CORPORATE_RATE)
        overlap = _foreign_income_revenue(reference, _CORPORATE_RATES[corporate]) - alone
    share = _share(overlap, alone)
    return InteractionMeasurement(
        a=a,
        b=b,
        standalone_a=alone if reference == a else None,
        standalone_b=alone if reference == b else None,
        joint=None,
        interaction=overlap,
        share_of_a=share if reference == a else None,
        share_of_b=share if reference == b else None,
        reference=reference,
        method="calculator",
    )


@lru_cache(maxsize=2)
def _measured_on_families(edition: str) -> dict[tuple[str, str], InteractionMeasurement]:
    """Every pair that the household file measures, in one pass through the ten years."""
    del edition  # the key only
    members = sorted(MICROSIM_MEASURABLE_IDS)
    pairs = [
        (a, b)
        for a, b in combinations(members, 2)
        if pair_kind(a, b) == KIND_INTERACTING and not _is_formula_pair(a, b)
    ]
    reforms = {name: microsim_reforms(name) for name in members}
    changes = joint_tax_changes(
        [[reforms[name]] for name in members] + [[reforms[a], reforms[b]] for a, b in pairs]
    )
    alone = dict(zip(members, changes, strict=False))
    return {
        (a, b): _measurement(
            a,
            b,
            alone[a],
            alone[b],
            joint,
            a_is_rate=_changes_a_rate(reforms[a]),
            b_is_rate=_changes_a_rate(reforms[b]),
        )
        for (a, b), joint in zip(pairs, changes[len(members) :], strict=True)
    }


@lru_cache(maxsize=256)
def _measured_by_formula(edition: str, a: str, b: str) -> InteractionMeasurement:
    del edition  # the key only
    return _measure_formula_pair(a, b)


def measured_interaction_share(a: str, b: str) -> InteractionMeasurement | None:
    """Score ``a``, ``b`` and ``a+b`` on the household file; interaction as shares.

    Built only from the laws of the "Who pays" tables (via :func:`microsim_reforms`) and
    ``MicroTaxCalculator.apply_reform``. Returns ``None`` -- never a guess -- when either
    member has no microsim reform or the two are settings of one instrument. Cached;
    symmetric in its arguments. The first pair on the household file takes about ten
    seconds, because all of them are measured together, and the others take none.
    """
    first, second = sorted((a, b))
    if first == second or pair_kind(first, second) != KIND_INTERACTING:
        return None
    if _is_formula_pair(first, second):
        return _measured_by_formula(current_edition(), first, second)
    return _measured_on_families(current_edition()).get((first, second))


def measure_package(selection: Iterable[str]) -> dict[tuple[str, str], InteractionMeasurement]:
    """Measure every pair in ``selection`` that is classed ``interacting``."""
    report = classify_package(selection)
    found: dict[tuple[str, str], InteractionMeasurement] = {}
    for finding in report.findings:
        if finding.kind == KIND_INTERACTING and finding.measurable:
            measurement = measured_interaction_share(finding.a, finding.b)
            if measurement is not None:
                found[(finding.a, finding.b)] = measurement
    return found


# ── Classification (pure, cheap, deterministic) ──────────────────────────
@dataclass(frozen=True)
class PairFinding:
    """One statement about one pair of selected policies. ``a < b`` always."""

    a: str
    b: str
    kind: str
    reason: str
    shared_channels: tuple[str, ...] = ()
    #: Both members have a microsim reform, so the interaction can be measured.
    measurable: bool = False
    measurement: InteractionMeasurement | None = None


@dataclass(frozen=True)
class PackageInteractionReport:
    """How far the package's summed list prices can be trusted as a joint score."""

    status: str
    #: The selection, sorted: the report is the same whichever order it was built in.
    selection: tuple[str, ...]
    findings: tuple[PairFinding, ...] = field(default_factory=tuple)
    #: Plain-English names for ids, as supplied by the caller's catalog.
    names: Mapping[str, str] = field(default_factory=dict)

    def name(self, build_id: str) -> str:
        return self.names.get(build_id, build_id)

    def pair_name(self, finding: PairFinding) -> str:
        return f"{self.name(finding.a)} × {self.name(finding.b)}"

    def of_kind(self, kind: str) -> tuple[PairFinding, ...]:
        return tuple(f for f in self.findings if f.kind == kind)

    @property
    def interacting(self) -> tuple[PairFinding, ...]:
        return self.of_kind(KIND_INTERACTING)

    @property
    def measurable(self) -> tuple[PairFinding, ...]:
        return tuple(f for f in self.interacting if f.measurable)

    @property
    def inconsistent(self) -> tuple[PairFinding, ...]:
        return self.of_kind(KIND_INCONSISTENT_PRICE)

    @property
    def has_unmeasured_measurable(self) -> bool:
        return any(f.measurement is None for f in self.measurable)

    # -- wording ----------------------------------------------------------
    def _pairs(self, findings: Sequence[PairFinding], limit: int = 3) -> str:
        names = [self.pair_name(f) for f in findings]
        if len(names) > limit:
            return "; ".join(names[:limit]) + f"; and {len(names) - limit} more"
        return "; ".join(names)

    @property
    def label(self) -> str:
        """One sentence for the subtitle, the footer and the export headers."""
        status = self.status
        if status == STATUS_SINGLE:
            return "list prices; fewer than two policies, so nothing to interact"
        if status == STATUS_NO_OVERLAP:
            return (
                "list prices summed; the selected policies act on separate "
                "parts of the tax code, so no overlap is expected"
            )
        if status == STATUS_STRUCTURALLY_ADDITIVE:
            return (
                "list prices summed; overlapping pairs "
                f"({self._pairs(self.of_kind(KIND_STRUCTURALLY_ADDITIVE))}) "
                "are additive by construction in the calculator, which is a "
                "property of the code and not a measurement"
            )
        parts: list[str] = []
        if status in (STATUS_INTERACTING_UNMEASURED, STATUS_INTERACTING_MEASURED):
            verb = "measured to interact" if status == STATUS_INTERACTING_MEASURED else "overlap and interact"
            parts.append(f"{self._pairs(self.interacting)} {verb}, so their sum is not their joint score")
        unmodelled = self.of_kind(KIND_UNMODELLED)
        if unmodelled:
            overlapping = [f for f in unmodelled if f.shared_channels]
            if overlapping:
                parts.append(
                    f"overlaps not modeled: {self._pairs(overlapping)}"
                )
            elif not parts:
                parts.append("interactions between these policies are not modeled")
        if self.inconsistent:
            parts.append(
                f"list prices not mutually consistent: {self._pairs(self.inconsistent)}"
            )
        if not parts:
            parts.append("interactions between these policies are not modeled")
        return "list prices summed; " + "; ".join(parts)

    @property
    def short_label(self) -> str:
        """The status as a few words, for a badge or a CSV column."""
        return {
            STATUS_SINGLE: "single policy",
            STATUS_NO_OVERLAP: "no overlap expected",
            STATUS_STRUCTURALLY_ADDITIVE: "additive by construction",
            STATUS_INTERACTING_UNMEASURED: "overlaps interact",
            STATUS_INTERACTING_MEASURED: "interaction measured",
            STATUS_ADDITIVE_ONLY_UNMODELLED: "additive only, interactions not modeled",
        }[self.status]


#: Plain-English names for the channels, for sentences a reader sees.
_CHANNEL_LABELS: dict[str, str] = {
    ORDINARY_RATE: "ordinary income tax rates",
    SALT_ITEMIZATION: "itemized deductions",
    STD_DEDUCTION: "the standard deduction",
    AMT_EXEMPTION: "the individual AMT",
    REFUNDABLE_CREDIT: "refundable credits",
    "corporate": "the corporate tax base",
    "international": "international tax",
    "estate": "the estate tax",
    "capital_gains": "capital gains",
    "income_surtax": "an added tax on high incomes",
    "tax_limit": "the income tax of people under a set income",
    "payroll": "payroll taxes",
    "tariff": "tariffs",
    "health_credit": "ACA premium credits",
    "employer_health": "the employer health exclusion",
    "enforcement": "IRS enforcement",
    "drug_pricing": "drug pricing",
    "climate_credits": "clean-energy credits",
    "pl119_21_deductions": "the temporary deductions",
    "carbon_tax": "the carbon tax",
    **_SPENDING_CHANNEL_LABELS,
}


def _channel_text(channels: Iterable[str]) -> str:
    return ", ".join(_CHANNEL_LABELS.get(c, c) for c in channels)


def _channels(build_id: str) -> frozenset[str]:
    return INTERACTION_CHANNELS.get(build_id, frozenset({f"unmapped:{build_id}"}))


def _pair_key(a_channels: frozenset[str], b_channels: frozenset[str]) -> str:
    """Relation of two microsim-expressible channel sets: the strongest wins."""
    kinds: set[str] = set()
    for ca in a_channels & MICROSIM_CHANNELS:
        for cb in b_channels & MICROSIM_CHANNELS:
            pair = frozenset({ca, cb})
            if pair in _INTERACTING:
                kinds.add(KIND_INTERACTING)
            elif pair in _STRUCTURALLY_ADDITIVE:
                kinds.add(KIND_STRUCTURALLY_ADDITIVE)
    if KIND_INTERACTING in kinds:
        return KIND_INTERACTING
    if KIND_STRUCTURALLY_ADDITIVE in kinds:
        return KIND_STRUCTURALLY_ADDITIVE
    if a_channels & b_channels == {SALT_ITEMIZATION}:
        # Two different itemized deductions. Two settings of one instrument
        # are refused by ``merge_reforms`` and by the exclusive groups.
        return KIND_INTERACTING
    if a_channels & b_channels & MICROSIM_CHANNELS:
        # The same instrument twice (two SALT reforms): not a pair of
        # policies the calculator can score jointly.
        return KIND_UNMODELLED
    return KIND_NO_OVERLAP


def pair_kind(a: str, b: str) -> str | None:
    """How a pair relates, or ``None`` when nothing here can say.

    Nothing is said of two settings of one instrument, which Build never adds up.
    """
    if a in _SALT_LIMIT_AFTER and b in _SALT_LIMIT_AFTER:
        return None
    if frozenset({a, b}) in _NO_OVERLAP_BY_LAW:
        return KIND_NO_OVERLAP
    if _is_formula_pair(a, b):
        return KIND_INTERACTING
    if a in MICROSIM_MEASURABLE_IDS and b in MICROSIM_MEASURABLE_IDS:
        return _pair_key(_channels(a), _channels(b))
    return None


def _display_names(
    selection: Iterable[str], catalog: Mapping[str, Any] | None
) -> dict[str, str]:
    names: dict[str, str] = {}
    if catalog is None:
        return names
    from fiscal_model.ui.tabs.deficit_target import short_name

    for build_id in selection:
        option = catalog.get(build_id)
        if option is not None:
            names[build_id] = short_name(option.label)
    return names


def _groups_of(build_id: str, catalog: Mapping[str, Any] | None) -> tuple[str, ...]:
    option = (catalog or {}).get(build_id)
    if option is not None:
        return tuple(option.exclusive_groups)
    from fiscal_model.preset_ids import exclusive_groups_of

    return tuple(exclusive_groups_of(build_id))


def _subsumes_of(build_id: str, catalog: Mapping[str, Any] | None) -> tuple[str, ...]:
    option = (catalog or {}).get(build_id)
    if option is not None:
        return tuple(option.subsumes)
    from fiscal_model.preset_ids import SUBSUMES

    return tuple(SUBSUMES.get(build_id, ()))


def _inconsistent_findings(
    ordered: Sequence[str],
    catalog: Mapping[str, Any] | None,
    names: Mapping[str, str],
) -> list[PairFinding]:
    """Pairs priced against different baselines for the *same* instrument.

    A bundle (``tcja-full-extension``) subsumes a component
    (``amt-extend-tcja-relief``) and the checklist then refuses the component.
    But a *sibling* of the component -- another member of its exclusive group,
    such as ``amt-repeal-individual`` -- is not subsumed and is accepted, and
    its list price is scored against a different counterfactual for the same
    instrument the bundle has already extended. The two prices are then not
    mutually consistent: ``resolve_selection`` lets them stand together, and a
    sum of them describes no single law. Derived from the catalog's own
    ``subsumes`` and ``exclusive_groups``, never from a hand-kept list.
    """
    out: list[PairFinding] = []
    selected = set(ordered)
    for parent in ordered:
        subsumed = _subsumes_of(parent, catalog)
        for child in subsumed:
            child_groups = set(_groups_of(child, catalog))
            if not child_groups:
                continue
            for other in ordered:
                if other == parent or other in subsumed or other not in selected:
                    continue
                shared = child_groups & set(_groups_of(other, catalog))
                if not shared:
                    continue
                a, b = sorted((parent, other))
                prices = ""
                child_name = _display_names([child], catalog).get(child, child)
                if catalog is not None and child in catalog and other in catalog:
                    prices = (
                        f" (the bundle's own {child_name} is priced "
                        f"{catalog[child].score:+,.0f}B, this one "
                        f"{catalog[other].score:+,.0f}B)"
                    )
                out.append(
                    PairFinding(
                        a=a,
                        b=b,
                        kind=KIND_INCONSISTENT_PRICE,
                        reason=(
                            f"{names.get(parent, parent)} already contains "
                            f"{child_name}, which sits in the same option group "
                            f"as {names.get(other, other)}; "
                            "the two list prices are scored against different "
                            f"baselines for that instrument{prices}, so their sum "
                            "describes no single law"
                        ),
                        shared_channels=tuple(sorted(shared)),
                    )
                )
    return out


def classify_package(
    selection: Iterable[str],
    catalog: Mapping[str, Any] | None = None,
    *,
    measurements: Mapping[tuple[str, str], InteractionMeasurement] | None = None,
) -> PackageInteractionReport:
    """Classify a Build selection. Pure, cheap, order-invariant, deterministic.

    ``catalog`` (``build_id -> BuildOption``) is optional and used only for
    names and for the inconsistent-list-price rule's ``subsumes`` data.
    ``measurements`` carries pairs already measured (the caller keeps them; this
    function never runs the microsim) and turns a pair's ``interacting`` finding
    into a measured one.
    """
    ordered = tuple(sorted(dict.fromkeys(selection)))
    names = _display_names(ordered, catalog)
    measurements = measurements or {}

    if len(ordered) < 2:
        return PackageInteractionReport(
            status=STATUS_SINGLE, selection=ordered, names=names
        )

    findings: list[PairFinding] = []
    for a, b in combinations(ordered, 2):
        ca, cb = _channels(a), _channels(b)
        shared = tuple(sorted((ca & cb) - {"tcja_composite"}))
        kind = pair_kind(a, b)
        if kind is None:
            findings.append(
                PairFinding(
                    a=a,
                    b=b,
                    kind=KIND_UNMODELLED,
                    shared_channels=shared,
                    reason=(
                        f"both act on {_channel_text(shared)}; the repository has "
                        "no joint model for this pair"
                        if shared
                        else "no shared channel identified, but the repository has "
                        "no joint model for this pair"
                    ),
                )
            )
            continue
        reason = {
            KIND_INTERACTING: (
                "one changes the base the other's rate or credit is applied to; "
                "scored jointly the two do not add"
            ),
            KIND_STRUCTURALLY_ADDITIVE: (
                "the calculator adds one of these after the tax calculation has "
                "run (or computes the two independently), so it cannot see the "
                "other -- additive by construction, not by measurement"
            ),
            KIND_NO_OVERLAP: "they act on different parts of the tax code",
        }[kind]
        findings.append(
            PairFinding(
                a=a,
                b=b,
                kind=kind,
                reason=reason,
                shared_channels=shared,
                measurable=kind == KIND_INTERACTING,
                measurement=measurements.get((a, b)) if kind == KIND_INTERACTING else None,
            )
        )
    findings.extend(_inconsistent_findings(ordered, catalog, names))
    findings.sort(key=lambda f: (f.a, f.b, f.kind))

    kinds = {f.kind for f in findings}
    if KIND_INTERACTING in kinds:
        measured = all(
            f.measurement is not None for f in findings if f.kind == KIND_INTERACTING
        )
        status = STATUS_INTERACTING_MEASURED if measured else STATUS_INTERACTING_UNMEASURED
    elif KIND_UNMODELLED in kinds or KIND_INCONSISTENT_PRICE in kinds:
        status = STATUS_ADDITIVE_ONLY_UNMODELLED
    elif KIND_STRUCTURALLY_ADDITIVE in kinds:
        status = STATUS_STRUCTURALLY_ADDITIVE
    else:
        status = STATUS_NO_OVERLAP

    return PackageInteractionReport(
        status=status, selection=ordered, findings=tuple(findings), names=names
    )


def describe_measurement(report: PackageInteractionReport, finding: PairFinding) -> str:
    """One approximate, plainly-labelled sentence for a measured pair."""
    m = finding.measurement
    if m is None or m.share is None:
        return f"{report.pair_name(finding)}: not measured"
    ref = report.name(m.reference)
    pct = abs(m.share) * 100
    if pct < 0.05:
        effect = "no change from adding the two"
    elif m.share < 0:
        effect = (
            f"revenue comes out lower than the two alone sum to, by about "
            f"{pct:.0f}% of {ref}'s own standalone yield"
        )
    else:
        effect = (
            f"revenue comes out higher than the two alone sum to, by about "
            f"{pct:.0f}% of {ref}'s own standalone yield"
        )
    return (
        f"{report.pair_name(finding)}: scored together, {effect} "
        f"(approximate; {'CPS microsim' if m.method == 'microsim' else 'calculator formulas'}, "
        "a share and not a dollar figure)"
    )
