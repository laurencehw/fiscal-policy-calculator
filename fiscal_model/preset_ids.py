"""Stable identity, overlap structure, and values tags for the preset catalog.

``PRESET_POLICIES`` (``fiscal_model/app_data.py``) is keyed by an emoji display
label that embeds the official score, e.g.
``"\N{CLASSICAL BUILDING}\N{VARIATION SELECTOR-16} TCJA Full Extension (CBO: $3.42T)"``.
Those labels are a *display* concern: they carry emoji, punctuation and numbers
that change whenever a score is refreshed, and they are a poor thing to put in a
share URL. This module adds the three pieces of catalog schema the redesign
needs, without changing the labels or the iteration order that the rest of the
app keys on today:

1. **Stable ids** — a frozen kebab-case slug per preset (:data:`PRESET_ID_BY_LABEL`).
   Slugs are hand-curated, instrument-descriptive and party-neutral. **They never
   change once shipped**: they go into share links, so a rename breaks every link
   ever pasted. Renaming a *label* is fine; renaming an *id* is not.
2. **Overlap structure** — :data:`EXCLUSIVE_GROUPS` ("pick at most one of these")
   and :data:`SUBSUMES` ("this bundle already contains those"). Today the Budget
   Builder sums whatever is checked, so selecting all three SS-cap options
   triple-counts the same revenue. This is the data the Build UI needs to dim
   siblings.
3. **Values tags** — the five-tag schema from the redesign plan
   (``direction``/``progressivity``/``govt_size``/``base``/``generational``),
   loaded from the generated :mod:`fiscal_model.policy_tags_generated`. See
   ``scripts/derive_policy_tags.py`` for how they are derived and
   ``fiscal_model/data_files/policy_tags_overrides.yaml`` for the hand-set ones.

:func:`attach_catalog_metadata` writes all three onto the ``PRESET_POLICIES``
entries at import time (``app_data`` calls it at the bottom of the module), so
consumers can read ``preset["preset_id"]`` / ``preset["tags"]`` directly, or go
label→id→label through the functions here.

Import direction is one-way: this module never imports ``app_data``, so
``app_data`` can import it.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Mapping
from typing import Any
from urllib.parse import unquote_plus

CUSTOM_POLICY_LABEL = "Custom Policy"
CUSTOM_POLICY_ID = "custom-policy"

# ── 1. Stable ids ───────────────────────────────────────────────────────
# Order matches PRESET_POLICIES. FROZEN: ids ship in URLs and must not change.
PRESET_ID_BY_LABEL: dict[str, str] = {
    "Custom Policy": "custom-policy",
    # TCJA
    "🏛️ TCJA Full Extension (CBO: $3.42T)": "tcja-full-extension",
    "🏛️ TCJA Extension (No SALT Cap)": "tcja-extension-no-salt-cap",
    "🏛️ TCJA Rates Only": "tcja-rates-only",
    # Corporate
    "🏢 Raise the Corporate Rate to 28% (-$1.41T)": "corporate-28pct",
    "🏢 Cut the Corporate Rate to 15% ($1.10T)": "corporate-15pct",
    "End 100% Bonus Depreciation": "bonus-depreciation-repeal",
    "4% Tax on Stock Buybacks": "stock-buyback-tax-4pct",
    # Credits
    "👶 Restore the 2021 Child Tax Credit ($553B)": "ctc-expansion-2021",
    "American Family Act (Monthly Child Credit)": "american-family-act-child-credit",
    "👶 CTC Extension": "ctc-extension",
    "💼 Expand the Childless EITC ($143B)": "eitc-childless-expansion",
    # Estate
    "🏠 Estate Tax: Extend TCJA (CBO: $167B)": "estate-extend-tcja",
    "🏠 Lower the Estate Exemption to $3.5M (-$430B)": "estate-exemption-3-5m",
    "🏠 Eliminate Estate Tax ($407B)": "estate-repeal",
    # Payroll / SS
    "💰 SS Cap to 90% (CBO: -$728B)": "ss-cap-90pct",
    "💰 SS Donut Hole $250K (-$1.43T)": "ss-donut-250k",
    "💰 Eliminate SS Cap (-$1.89T)": "ss-cap-eliminate",
    "💰 Social Security COLA on the Chained CPI (-$204B)": "ss-chained-cpi-cola",
    "💰 Cover New State and Local Workers (-$149B)": "ss-cover-state-local",
    "💰 Raise the Payroll Tax Rate to 13.4% by 2037": "ss-payroll-rate-13-4",
    "💰 Raise the Full Retirement Age to 68": "ss-retirement-age-68",
    "💰 Expand NIIT (-$342B)": "niit-expand",
    # AMT
    "⚖️ AMT: Extend TCJA Relief ($1.36T)": "amt-extend-tcja-relief",
    "⚖️ Repeal Individual AMT ($271B)": "amt-repeal-individual",
    "⚖️ Repeal Corporate AMT (+$222B)": "amt-repeal-corporate",
    # ACA premium tax credits
    "🏥 Restore ACA Enhanced PTCs ($350B)": "aca-ptc-extend-enhanced",
    "🏥 Repeal ACA Premium Credits": "aca-ptc-repeal",
    # Tax expenditures
    "📋 Limit the Employer Health Exclusion (-$826B)": "cap-employer-health-exclusion",
    "📋 Repeal SALT Cap ($916B)": "salt-cap-repeal",
    "📋 Keep the $40K SALT Cap After 2029": "salt-cap-40k-permanent",
    # Score-only until planning/lanes/REVIEW_end_two_deductions.md gave both a page.
    "📋 Eliminate SALT Deduction (-$207B)": "salt-deduction-eliminate",
    "📋 Eliminate Mortgage Deduction (-$368B)": "mortgage-deduction-eliminate",
    "📋 Tax Gains at Death (-$758B)": "step-up-basis-eliminate",
    "📋 Cap Charitable Deduction": "charitable-deduction-cap",
    # Bet 3b: P.L. 119-21's temporary deductions kept past 2028 (CBO 61466);
    # score-only until lane BL1 gave them a mechanism.
    "📋 Keep No Tax on Tips After 2028 ($52B)": "tips-deduction-permanent",
    "📋 Keep No Tax on Overtime After 2028 ($137B)": "overtime-deduction-permanent",
    "📋 Keep the Senior Deduction After 2028 ($129B)": "senior-deduction-permanent",
    "📋 Keep the Car-Loan Interest Deduction After 2028 ($66B)": (
        "car-loan-interest-deduction-permanent"
    ),
    # Generic individual rate presets (no is_* flag; scored as plain TaxPolicy)
    "Top Rate to 39.6% (Biden FY2025)": "top-rate-39-6",
    "Progressive Millionaire Tax": "millionaire-surtax-5pp",
    "2-Point Rate Cut on Income Above $50K": "middle-class-rate-cut-2pp",
    "Across-the-Board Rate Cut (5pp)": "across-the-board-rate-cut-5pp",
    "3-Point Surtax on Income Above $2M": "ultra-millionaire-surtax-3pp",
    "Millionaires Surtax Act (10 Points)": "millionaires-surtax-act",
    "Working Americans' Tax Cut Act (Tax Cut Only)": "working-americans-tax-cut",
    "Working Americans' Tax Cut Act (Surtax Only)": "working-americans-surtax",
    "Keep Your Pay Act ($75,000 Standard Deduction)": "keep-your-pay-act",
    "Top Rate to 45%": "top-rate-45",
    "High-Earner Medicare Surcharge 2pp": "medicare-surcharge-2pp",
    # International
    "🌍 Tax Foreign Profits at the Full Rate (-$468B)": "gilti-reform",
    "🌍 End the FDII Export Deduction (-$167B)": "fdii-repeal",
    "🌍 Pillar Two Adoption": "pillar-two-adoption",
    "🌍 Biden International Package (-$632B)": "international-package",
    # IRS enforcement
    "🔍 IRS Funding in the 2022 Law (-$101B)": "irs-enforcement-ira",
    "🔍 Restore IRS Funding": "irs-enforcement-double",
    "🔍 Add $5B a Year for IRS Audits": "irs-enforcement-high-income",
    # Drug pricing
    "💊 Expand Drug Negotiation": "drug-negotiation-expand",
    "💊 Insulin Cap for Private Insurance ($7B)": "insulin-cap-universal",
    "💊 International Reference Pricing": "drug-reference-pricing",
    "💊 Drug Negotiation and Insulin Package": "drug-reform-comprehensive",
    # Trade / tariffs
    "🏭 End the Tariffs Added Since January 2025 ($1.43T)": "tariffs-end-added-since-2025",
    "🏭 End the July 2026 Tariffs on 60 Economies ($572B)": "tariffs-end-60-economies",
    "🏭 End the Metals Tariffs Added Since 2025 ($311B)": "tariffs-end-metals",
    "🏭 End the Car, Truck and Parts Tariffs ($362B)": "tariffs-end-vehicles",
    "🏭 Raise Tariffs on All Imports by 2 Points (-$471B)": "tariff-all-imports-2pt",
    "🏭 Trump Universal 10% Tariff (-$2.17T)": "tariff-universal-10pct",
    "🏭 Trump 60% China Tariff (-$650B)": "tariff-china-60pct",
    "🏭 25% Auto Tariff (-$405B)": "tariff-auto-25pct",
    "🏭 25% Steel/Aluminum Tariff": "tariff-steel-aluminum-25pct",
    "🏭 Reciprocal Tariffs (-$1.5T)": "tariff-reciprocal",
    # Climate / energy
    "🌱 Repeal IRA Clean Energy Credits (-$851B)": "ira-clean-energy-repeal",
    "🌱 Carbon Tax \\$50/ton (-$1.88T)": "carbon-tax-50",
    "🌱 Carbon Tax \\$25/ton": "carbon-tax-25",
    "🌱 End the Clean-Energy Credits That Are Left": "clean-energy-credits-end",
    "🌱 Halve the Clean-Electricity Credits, End Two Others (-$124B)": "clean-energy-credits-halve",
    "🌱 Repeal EV Credits (-$190B)": "ev-credit-repeal",
    "🌱 Extend IRA Credits Beyond 2032": "ira-clean-energy-extend",
}

#: Build-local ids for ``CBO_SCORE_MAP`` entries that carry an official score
#: but have **no ``PRESET_POLICIES`` row** — the scoring engine cannot run them,
#: so they are checkable in Build (which quotes official "list prices") and
#: nowhere else. Minted in ``ui/tabs/deficit_target._SCORE_ONLY_ENTRIES``;
#: promoted here in Phase 5 so they resolve in share links and can join an
#: exclusive group. Same rule as the catalog ids: **frozen once shipped**.
from fiscal_model.spending_options import SPENDING_OPTIONS as _SPENDING_OPTIONS  # noqa: E402

SCORE_ONLY_ID_BY_LABEL: dict[str, str] = {
    # CBO's spending options, score-only list prices on Build.
    **{option.label: option.build_id for option in _SPENDING_OPTIONS},
}

#: Score-map labels that are an *alternative spelling* of an instrument that
#: already has a slug: they reuse it rather than mint a second id, so a link
#: carrying either spelling lands on the same option.
#:
#: It held two entries until the Phase E provenance pass, both tariff labels
#: that ``CBO_SCORE_MAP`` spelled differently from ``PRESET_POLICIES`` ("25%
#: Steel & Aluminum Tariff (-$60B)" vs "25% Steel/Aluminum Tariff (-$15B)";
#: "Reciprocal Tariffs (~20pp) (-$1.2T)" vs "Reciprocal Tariffs (-$1.2T)"). The
#: alias made *share links* resolve, but the two dictionaries still never joined
#: on the label, so both presets showed **no official score at all** in the app.
#: The labels were reconciled and the dict was kept empty rather than deleted,
#: "the right fix if a score map ever legitimately carries a second spelling".
#:
#: The 2026-09-11 label-figure lane is its first user, and for a reason worth
#: writing down: a **score-only** label cannot go in
#: :data:`LEGACY_LABEL_ALIASES`. That map feeds ``_ALIAS_INDEX``, whose values
#: are *catalog* labels, and :func:`preset_id_for_token` finishes a hit there
#: with ``PRESET_ID_BY_LABEL[label]`` — which raises ``KeyError`` for a label
#: with no ``PRESET_POLICIES`` row. This dict is consulted by
#: ``_SCORE_ONLY_INDEX`` instead and maps straight to the id, which is what a
#: retired score-only spelling needs.
SCORE_ONLY_ALIAS_ID_BY_LABEL: dict[str, str] = {
    # 2026-12-23, lane REVIEW-starting-packages: the spending options moved onto
    # CBO's December 2026 volume and their labels stopped carrying a figure.
    "✂️ Raise Medicare Part B Premiums (-$510B)": "medicare-part-b-premiums",
    "✂️ Reduce Medicare Advantage Benchmarks (-$489B)": "medicare-advantage-benchmarks",
    "✂️ Raise the Full Retirement Age for Social Security (-$95B)": (
        "social-security-retirement-age"
    ),
    "✂️ Index Social Security and Other Benefits to Chained CPI (-$278B)": (
        "chained-cpi-mandatory"
    ),
    "✂️ Means-Test VA Disability Compensation (-$384B)": "va-disability-means-test",
    "✂️ Reduce the Defense Department's Annual Budget (-$959B)": "defense-budget-cut",
    "✂️ Reduce International Affairs Funding (-$187B)": "international-affairs-funding",
    "✂️ End Funding for National Community Service (-$10B)": "national-service-funding",
    "✂️ Reduce Selected Nondefense Discretionary Spending (-$339B)": (
        "nondefense-discretionary-cut"
    ),
    "✂️ Reduce Certain Grants to State and Local Governments (-$67B)": "state-local-grants",
}

#: Labels a preset used to carry, mapped to the label it carries now.
#:
#: Renaming a *label* is allowed and renaming an *id* is not, but a label that
#: has already shipped is in share links people pasted, and
#: :func:`resolve_preset` folds only the **score-suffix-stripped** form of the
#: current label into its index — never the old suffix itself. So a rename
#: silently breaks ``?preset=<old emoji label>`` unless the old spelling is
#: recorded here. Entries are permanent: a link does not expire.
#:
#: The four below are from 2026-09-09. Each struck a dollar figure that no
#: CBO, JCT, Treasury, CMS, CRFB, PWBM or Tax Foundation publication supports
#: (``planning/lanes/HSA_h1_base_rule.md`` §6.2 records the search for each,
#: including the one case — the \\$25/ton carbon tax — where a real CBO
#: document exists at a different figure on a different decade).
#:
#: The fifth, from the same day, is a different defect: "Repeal Corporate AMT
#: (-\\$220B)" read a *saving* where the model, the scorecard target and JCT
#: (JCX-18-22, +\\$222.2B for enacting CAMT) all read a \\$220B **cost**. Its
#: ``CBO_SCORE_MAP`` sign was corrected in H1's PR and the label followed in
#: H6's, which owns the badge map keyed on it. Nothing was struck here — the
#: figure is real and only its sign was wrong.
#:
#: The five from 2026-09-11 are the label-figure lane's. Four quote a target
#: H9's provenance pass superseded (``planning/lanes/HSB_h9_provenance.md``
#: §8.5, which declared them rather than renaming them, because Wave A's
#: file-disjointness gave ``app_data.py`` to another lane); the fifth, "Repeal
#: EV Credits (\\$182B)", quoted the right magnitude with the wrong **sign** —
#: a bare positive figure beside an ``official_score`` of −182.3 — and was one
#: of the three rows ``test_a_label_figure_never_contradicts_its_own_official_score``
#: carried in its ``handover`` set. "Repeal IRA Clean Energy Credits" was both
#: at once: its \\$783B was **the model's own output**, positive, beside a
#: target of −851.0. A score-only label cannot live here; see
#: :data:`SCORE_ONLY_ALIAS_ID_BY_LABEL`.
LEGACY_LABEL_ALIASES: dict[str, str] = {
    "🔍 High-Income Enforcement (-$250B)": "🔍 Add $5B a Year for IRS Audits",
    "💊 Comprehensive Drug Reform (-$600B)": "💊 Drug Negotiation and Insulin Package",
    "🌱 Carbon Tax \\$25/ton (-$1.0T)": "🌱 Carbon Tax \\$25/ton",
    "🌱 Extend IRA Credits Beyond 2032 ($400B)": "🌱 Extend IRA Credits Beyond 2032",
    "⚖️ Repeal Corporate AMT (-$220B)": "⚖️ Repeal Corporate AMT (+$222B)",
    # The figure as JCX-18-22 prints it, 2027-01-01.
    "⚖️ Repeal Corporate AMT (+$220B)": "⚖️ Repeal Corporate AMT (+$222B)",
    "💰 SS Donut Hole $250K (-$2.7T)": "💰 SS Donut Hole $250K (-$1.43T)",
    "🏠 Eliminate Estate Tax ($350B)": "🏠 Eliminate Estate Tax ($407B)",
    "🏭 Trump 60% China Tariff (-$500B)": "🏭 Trump 60% China Tariff (-$650B)",
    "🏭 25% Auto Tariff (-$386B)": "🏭 25% Auto Tariff (-$405B)",
    "🌱 Repeal IRA Clean Energy Credits ($783B)": (
        "🌱 Repeal IRA Clean Energy Credits (-$851B)"
    ),
    "🌱 Repeal EV Credits ($182B)": "🌱 Repeal EV Credits (-$190B)",
    # All three vehicle credits instead of two of them, 2027-01-02.
    "🌱 Repeal EV Credits (-$182B)": "🌱 Repeal EV Credits (-$190B)",
    # 2026-11-17, second external site review: "Biden 2025 Proposal" made a
    # first-time reader ask why the whole FY2025 budget moved the deficit by
    # only ~$310B. The preset is one provision of it, the top rate back to 39.6%.
    "Biden 2025 Proposal": "Top Rate to 39.6% (Biden FY2025)",
    # 2026-11-26, outside review of 23 Nov: a 5-point cut in every bracket keeps
    # the progressive schedule, so "Flat Tax Reform" misdescribed it.
    "Flat Tax Reform": "Across-the-Board Rate Cut (5pp)",
    # 2026-11-17, bet 3: the enhanced credits lapsed after 2025, so on the
    # FY2026-2035 window the proposal is a restoration, not an extension.
    "🏥 Extend ACA Enhanced PTCs ($335B)": "🏥 Restore ACA Enhanced PTCs ($350B)",
    # 2026-11-19, bet 3b: CBO's $350B (pub. 61734) is on the app's FY2026-2035
    # window; the $335B it replaces is FY2025-2034.
    "🏥 Restore ACA Enhanced PTCs ($335B)": "🏥 Restore ACA Enhanced PTCs ($350B)",
    # 2026-12-23, lane REVIEW-SS-cap: both targets moved onto CBO's own rows.
    "💰 SS Cap to 90% (CBO: -$800B)": "💰 SS Cap to 90% (CBO: -$728B)",
    "💰 Eliminate SS Cap (-$3.2T)": "💰 Eliminate SS Cap (-$1.89T)",
    # 2026-12-23, lane REVIEW-TCJA-scope: the $4.6 trillion counted interest and
    # business provisions that the calculator leaves out.
    "🏛️ TCJA Full Extension (CBO: $4.6T)": "🏛️ TCJA Full Extension (CBO: $3.42T)",
    # 2026-12-23, lane REVIEW-todays-law: three proposals that are still open
    # moved onto today's law, and the names say what each one does. The $3.5M
    # exemption was never a Biden proposal.
    "👶 Biden CTC Expansion (JCT: $1.6T)": "👶 Restore the 2021 Child Tax Credit ($553B)",
    "🏠 Biden Estate Reform (-$450B)": (
        "🏠 Lower the Estate Exemption to $3.5M (-$430B)"
    ),
    "⚖️ Repeal Individual AMT ($450B)": "⚖️ Repeal Individual AMT ($271B)",
    # 2026-12-23, lane REVIEW-foreign-income: both moved onto today's law, and
    # the first one's design became the option CBO scored.
    "🌍 Biden GILTI Reform (-$374B)": (
        "🌍 Tax Foreign Profits at the Full Rate (-$468B)"
    ),
    "🌍 Repeal FDII (-$158B)": "🌍 End the FDII Export Deduction (-$167B)",
    # 2026-12-23, lane REVIEW-corporate-receipts: both list prices moved onto Tax
    # Foundation's July 2026 estimates, and the names say what each one does.
    "🏢 Biden Corporate 28% (Treasury: -$1.35T)": (
        "🏢 Raise the Corporate Rate to 28% (-$1.41T)"
    ),
    "🏢 Trump Corporate 15%": "🏢 Cut the Corporate Rate to 15% ($1.10T)",
    # 2026-12-23, lane REVIEW-typed-in-pages: three pages became the design a
    # published estimate scored, and their names say what each one does. The two
    # others kept their design and moved onto a published figure.
    "💼 EITC Childless Expansion (CBO: $178B)": "💼 Expand the Childless EITC ($143B)",
    "💼 EITC Childless Expansion (Treasury: $163B)": (
        "💼 Expand the Childless EITC ($143B)"
    ),
    "📋 Cap Employer Health Exclusion (-$450B)": (
        "📋 Limit the Employer Health Exclusion (-$826B)"
    ),
    "📋 Eliminate Step-Up Basis (-$500B)": "📋 Tax Gains at Death (-$758B)",
    "💰 Expand NIIT (JCT: -$250B)": "💰 Expand NIIT (-$342B)",
    "🌱 Carbon Tax \\$50/ton (-$1.7T)": "🌱 Carbon Tax \\$50/ton (-$1.88T)",
    # 2026-12-24, lane REVIEW-source-labels: no document prints any of these
    # figures as a score of the policy, so the names stopped quoting them.
    "👶 CTC Extension (CBO: $600B)": "👶 CTC Extension",
    "🏥 Repeal ACA Premium Credits (-$1.1T)": "🏥 Repeal ACA Premium Credits",
    "📋 Cap Charitable Deduction (-$200B)": "📋 Cap Charitable Deduction",
    "🌍 Pillar Two Adoption (-$80B)": "🌍 Pillar Two Adoption",
    "🔍 Double IRS Enforcement (-$340B)": "🔍 Restore IRS Funding",
    "💊 Expand Drug Negotiation (-$500B)": "💊 Expand Drug Negotiation",
    "💊 International Reference Pricing (-$100B)": "💊 International Reference Pricing",
    "🏭 25% Steel/Aluminum Tariff (-$60B)": "🏭 25% Steel/Aluminum Tariff",
    # 2026-12-24, lane REVIEW-irs-funding: the first figure was the revenue before the
    # cost of the money, the second page moved to a bill in the Senate, and the third
    # never priced audits of high-income people apart from others.
    "🔍 IRA Enforcement Funding (-$180B)": "🔍 IRS Funding in the 2022 Law (-$101B)",
    "🔍 Double IRS Enforcement": "🔍 Restore IRS Funding",
    "🔍 High-Income Enforcement": "🔍 Add $5B a Year for IRS Audits",
    # 2026-12-24, lane REVIEW-older-figures: the page moved onto a published score
    # against today's cap. Both older figures repealed a $10,000 cap.
    "📋 Repeal SALT Cap ($1.1T)": "📋 Repeal SALT Cap ($916B)",
    # 2026-09-11: H9's provenance pass moved this row's target from an
    # untraceable -$300B to a published range [-$495.0B, -$367.9B] anchored on
    # Tax Foundation's -$367.9B (target_revisions.eliminate_mortgage.v2), and
    # the label followed the figure.
    "📋 Eliminate Mortgage Deduction (-$300B)": "📋 Eliminate Mortgage Deduction (-$368B)",
    # 2026-12-23, lane REVIEW-todays-law: the list price moved from CBO's figure
    # on the law before P.L. 119-21 to Tax Foundation's on today's law.
    "📋 Eliminate SALT Deduction (-$1.62T)": "📋 Eliminate SALT Deduction (-$207B)",
    "📋 Repeal SALT Cap ($1.17T)": "📋 Repeal SALT Cap ($916B)",
    # 2026-12-25, wording review: Senator Warren's bill taxes net worth, so no one
    # proposed the first of these as a surtax on income, and most of the second one's
    # tax cut goes to the highest-income fifth. The new names say what is scored.
    "Warren Ultra-Millionaire Surtax": "3-Point Surtax on Income Above $2M",
    "Middle Class Tax Cut": "2-Point Rate Cut on Income Above $50K",
    # 2026-12-26, lane REVIEW-drug-pages: Medicare's own insulin cap and the
    # discounts drug makers pay in Part D are already law, so the two pages stopped
    # counting them, and their names say what is left.
    "💊 Universal Insulin Cap ($11B)": "💊 Insulin Cap for Private Insurance ($7B)",
    "💊 Comprehensive Drug Reform": "💊 Drug Negotiation and Insulin Package",
}

#: Scorable presets first, then the Build-local score-only ids.
ALL_ID_BY_LABEL: dict[str, str] = {**PRESET_ID_BY_LABEL, **SCORE_ONLY_ID_BY_LABEL}

LABEL_BY_PRESET_ID: dict[str, str] = {
    preset_id: label for label, preset_id in ALL_ID_BY_LABEL.items()
}

#: Reverse map restricted to *scorable* presets. ``resolve_preset`` answers from
#: this one: its contract is "a key of ``PRESET_POLICIES``", and callers index
#: the catalog with what it returns.
_CATALOG_LABEL_BY_ID: dict[str, str] = {
    preset_id: label for label, preset_id in PRESET_ID_BY_LABEL.items()
}

#: Every *scorable* preset except the ``Custom Policy`` sentinel. This is the
#: set the values tagger and the distribution engine have to cover, so the
#: score-only ids are deliberately **not** in it.
CATALOG_PRESET_IDS: tuple[str, ...] = tuple(
    preset_id
    for preset_id in PRESET_ID_BY_LABEL.values()
    if preset_id != CUSTOM_POLICY_ID
)

#: Ordering for anything that has to sort a mixed selection (Build packages):
#: catalog order, then the score-only ids.
SELECTABLE_PRESET_IDS: tuple[str, ...] = tuple(
    preset_id for preset_id in LABEL_BY_PRESET_ID if preset_id != CUSTOM_POLICY_ID
)


# ── 2. Overlap structure ────────────────────────────────────────────────
#: Groups where at most one member may be selected: the members are
#: alternative settings of the *same* instrument, so summing two of them
#: double-counts the same revenue. Group ids are stable (they surface in UI
#: copy and, eventually, in share links).
EXCLUSIVE_GROUPS: dict[str, tuple[str, ...]] = {
    # Nested bundles: "no SALT cap" is full extension plus SALT repeal;
    # "rates only" is a strict subset of full extension.
    "tcja-extension": (
        "tcja-full-extension",
        "tcja-extension-no-salt-cap",
        "tcja-rates-only",
    ),
    # The no-SALT-cap bundle already repeals the cap, and eliminating the
    # deduction outright is the same instrument set the other way: summing any
    # two of these double-counts the SALT base.
    "salt-cap": (
        "tcja-extension-no-salt-cap",
        "salt-cap-repeal",
        "salt-deduction-eliminate",
        "salt-cap-40k-permanent",
    ),
    "corporate-rate": ("corporate-28pct", "corporate-15pct"),
    # The archived Biden package changes both deductions for foreign income. The
    # two live proposals change one each, so a reader may choose both, and either
    # one replaces the package.
    "foreign-profits": ("gilti-reform", "international-package"),
    "export-deduction": ("fdii-repeal", "international-package"),
    # The 2021 expansion supersedes a straight extension of the $2,000 credit. The
    # American Family Act puts a credit of its own in place of either, and the Keep Your
    # Pay Act has that credit in it.
    "child-tax-credit": (
        "ctc-expansion-2021",
        "american-family-act-child-credit",
        "keep-your-pay-act",
        "ctc-extension",
    ),
    # Two bills that would end the income tax on low and middle incomes, one with a limit
    # on the tax and one with a larger standard deduction. What one gives, the other
    # cannot give again.
    "untaxed-income": ("working-americans-tax-cut", "keep-your-pay-act"),
    "estate-regime": (
        "estate-extend-tcja",
        "estate-exemption-3-5m",
        "estate-repeal",
    ),
    "ss-wage-cap": ("ss-cap-90pct", "ss-donut-250k", "ss-cap-eliminate"),
    # Lane BL2. CBO's chained-CPI option contains the Social Security piece, and
    # its retirement-age option goes on from 68 to 70.
    "ss-cola": ("ss-chained-cpi-cola", "chained-cpi-mandatory"),
    "ss-retirement-age": ("ss-retirement-age-68", "social-security-retirement-age"),
    # Lane REVIEW-starting-packages. Each pair is two ways to change one thing: the
    # benefit formula for new beneficiaries, and what the federal government pays
    # each state for Medicaid. CBO prices them one at a time.
    "ss-benefit-formula": (
        "social-security-uniform-benefit",
        "social-security-high-earner-benefits",
    ),
    "medicaid-financing": ("medicaid-per-enrollee-caps", "medicaid-matching-floor"),
    "individual-amt": ("amt-extend-tcja-relief", "amt-repeal-individual"),
    "aca-premium-credits": ("aca-ptc-extend-enhanced", "aca-ptc-repeal"),
    # Alternative increases in the top ordinary-income rate; their bases
    # overlap almost entirely.
    "top-marginal-rate": (
        "top-rate-39-6",
        "top-rate-45",
        "millionaire-surtax-5pp",
        "ultra-millionaire-surtax-3pp",
        "millionaires-surtax-act",
        "working-americans-surtax",
        "keep-your-pay-act",
    ),
    "individual-rate-cut": (
        "middle-class-rate-cut-2pp",
        "across-the-board-rate-cut-5pp",
    ),
    "irs-enforcement": (
        "irs-enforcement-ira",
        "irs-enforcement-double",
        "irs-enforcement-high-income",
    ),
    "drug-pricing": (
        "drug-negotiation-expand",
        "drug-reference-pricing",
        "drug-reform-comprehensive",
    ),
    "carbon-tax": ("carbon-tax-50", "carbon-tax-25"),
    "ira-clean-energy": (
        "ira-clean-energy-repeal",
        "ira-clean-energy-extend",
        "clean-energy-credits-end",
        "clean-energy-credits-halve",
    ),
    # Two alternative across-the-board tariff regimes. Sectoral tariffs
    # (China/auto/steel) stack on top and stay additive, matching the curated
    # "Trump Trade Agenda" package.
    "tariff-regime": ("tariff-universal-10pct", "tariff-reciprocal"),
}

#: Containment, where mutual exclusion is the wrong shape: the parent bundle
#: already includes the children, but the children combine freely with each
#: other. Selecting a parent should dim its children, not its siblings.
SUBSUMES: dict[str, tuple[str, ...]] = {
    "tcja-full-extension": (
        "ctc-extension",
        "amt-extend-tcja-relief",
        "estate-extend-tcja",
    ),
    "tcja-extension-no-salt-cap": (
        "ctc-extension",
        "amt-extend-tcja-relief",
        "estate-extend-tcja",
    ),
    "drug-reform-comprehensive": ("insulin-cap-universal",),
    "ira-clean-energy-repeal": ("ev-credit-repeal",),
    # Section 201 of the bill is a larger credit for workers without children.
    "keep-your-pay-act": ("eitc-childless-expansion",),
    "tariffs-end-added-since-2025": (
        "tariffs-end-60-economies",
        "tariffs-end-metals",
        "tariffs-end-vehicles",
    ),
}

_GROUPS_BY_MEMBER: dict[str, tuple[str, ...]] = {}
for _group, _members in EXCLUSIVE_GROUPS.items():
    for _member in _members:
        _GROUPS_BY_MEMBER[_member] = (*_GROUPS_BY_MEMBER.get(_member, ()), _group)


# ── 3. Values tag schema ────────────────────────────────────────────────
TAG_KEYS: tuple[str, ...] = (
    "direction",
    "progressivity",
    "govt_size",
    "base",
    "generational",
)

#: Allowed values per tag, verbatim from REDESIGN_PLAN.md §5b.1.
ALLOWED_TAG_VALUES: dict[str, tuple[str, ...]] = {
    "direction": ("raise_revenue", "cut_revenue", "cut_spending", "add_spending"),
    "progressivity": (
        "strong_progressive",
        "progressive",
        "neutral",
        "regressive",
        "not_modeled",
    ),
    "govt_size": ("shrink", "grow", "neutral"),
    "base": (
        "individual",
        "corporate",
        "payroll",
        "consumption",
        "estate",
        "enforcement",
        "transfer",
        # Outlay-side bases for the CBO spending options (fiscal_model/spending_options.py).
        "defense",
        "discretionary",
    ),
    "generational": ("current", "future", "mixed"),
}


def _load_generated_tags() -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]]:
    """Import the generated tag tables, tolerating a missing/partial module.

    A stale or absent generated module must not take the app down; the
    catalog simply carries no tags and ``tests/test_policy_catalog.py``
    fails loudly instead.
    """
    try:
        from fiscal_model.policy_tags_generated import POLICY_TAGS, TAG_SOURCES
    except Exception:  # pragma: no cover - only hit if the file is broken
        return {}, {}
    return dict(POLICY_TAGS), dict(TAG_SOURCES)


POLICY_TAGS, TAG_SOURCES = _load_generated_tags()


def tags_for(token: str) -> dict[str, str]:
    """Five-tag values dict for a preset id or label. Empty if untagged."""
    preset_id = preset_id_for_token(token)
    if preset_id is None:
        return {}
    return dict(POLICY_TAGS.get(preset_id, {}))


def tag_sources_for(token: str) -> dict[str, str]:
    """Per-tag provenance (``engine:…`` / ``fallback:…`` / ``override``)."""
    preset_id = preset_id_for_token(token)
    if preset_id is None:
        return {}
    return dict(TAG_SOURCES.get(preset_id, {}))


def not_modeled_ids() -> tuple[str, ...]:
    """Catalog ids whose ``progressivity`` the app declines to assert."""
    return tuple(
        preset_id
        for preset_id in CATALOG_PRESET_IDS
        if POLICY_TAGS.get(preset_id, {}).get("progressivity") == "not_modeled"
    )


# ── Normalisation and legacy-label resolution ───────────────────────────
_VARIATION_SELECTORS = {"\ufe0e", "\ufe0f"}
_DROPPED_CATEGORIES = {"So", "Sk", "Cf"}
_TRAILING_DOLLAR_BRACKET_RE = re.compile(r"\s*\([^)]*\$[^)]*\)\s*$")


def strip_display_symbols(text: str) -> str:
    """Drop emoji/pictographs and variation selectors from a display label."""
    return "".join(
        ch
        for ch in text
        if ch not in _VARIATION_SELECTORS
        and unicodedata.category(ch) not in _DROPPED_CATEGORIES
    )


def display_name(label: str) -> str:
    """Clean preset label: no leading emoji, unescaped $, no trailing dollar bracket.

    Matches ``shortLabel(cleanLabel(label))`` in ``web/lib/format.ts``.
    """
    text = label.replace("\\$", "$")
    start = 0
    while start < len(text):
        ch = text[start]
        cat = unicodedata.category(ch)
        if ch == "$" or cat[0] in ("L", "N"):
            break
        start += 1
    cleaned = text[start:].strip()
    return _TRAILING_DOLLAR_BRACKET_RE.sub("", cleaned).strip()


def _normalize(token: str) -> str:
    """Fold a token to the form the alias index is keyed on.

    Handles the four ways a legacy label reaches us in the wild: emoji
    prefixes, the ``\\$`` escaping ``app_data`` bakes into two carbon-tax
    labels, arbitrary whitespace from URL round-trips, and case.
    """
    folded = unicodedata.normalize("NFKC", token)
    folded = strip_display_symbols(folded).replace("\\", "")
    return " ".join(folded.split()).strip().lower()


def _score_suffix_stripped(label: str) -> str:
    """Label without its trailing ``(...)`` score annotation."""
    stripped = label.rstrip()
    if not stripped.endswith(")"):
        return label
    depth = 0
    for index in range(len(stripped) - 1, -1, -1):
        if stripped[index] == ")":
            depth += 1
        elif stripped[index] == "(":
            depth -= 1
            if depth == 0:
                return stripped[:index].rstrip()
    return label


def _leading_noise_stripped(label: str) -> str:
    """Mirror ``policy_input_presets._strip_emoji_prefix``.

    That helper drops everything before the first letter or ``(``, which on
    two tariff labels also eats the rate ("25% Auto Tariff" -> "Auto
    Tariff"). Those lossy strings are what the sidebar selectbox shows and
    what old share links therefore carry, so they have to resolve. Mirrored
    rather than imported: ``ui.helpers`` imports this module, so the arrow
    only points one way.
    """
    for ch in label:
        if ch.isalpha() or ch == "(":
            return label[label.index(ch):]
    return label


def _spellings(label: str, preset_id: str) -> tuple[str, ...]:
    """Every form of one preset that a link in the wild might carry."""
    return (
        label,
        preset_id,
        preset_id.replace("-", " "),
        preset_id.replace("-", "_"),
        _score_suffix_stripped(label),
        # The two forms the sidebar actually renders, and that old share
        # links therefore carry.
        _leading_noise_stripped(label),
        _leading_noise_stripped(_score_suffix_stripped(label)),
    )


def _build_index(pairs: Mapping[str, str]) -> dict[str, str]:
    """Map every normalised spelling in ``pairs`` to its (single) target.

    Ambiguous aliases (two entries folding to the same token) are dropped
    rather than resolved arbitrarily.
    """
    candidates: dict[str, set[str]] = {}
    for label, target in pairs.items():
        # A retired label is not itself in ``ALL_ID_BY_LABEL``; its *target* is
        # the label that replaced it, so resolve the id through that before
        # falling back, or ``_spellings`` would generate id-shaped aliases out
        # of a display string.
        preset_id = ALL_ID_BY_LABEL.get(label) or ALL_ID_BY_LABEL.get(target, target)
        for alias in _spellings(label, preset_id):
            key = _normalize(alias)
            if key:
                candidates.setdefault(key, set()).add(target)
    return {
        alias: next(iter(targets))
        for alias, targets in candidates.items()
        if len(targets) == 1
    }


#: normalised spelling -> canonical *catalog* label.
#:
#: Built from every current label **and** every spelling one of them used to
#: have (:data:`LEGACY_LABEL_ALIASES`), so a share link pasted before a rename
#: lands on the same preset. A retired label that folds to the same normalised
#: token as a current one is dropped by ``_build_index``'s ambiguity rule
#: rather than resolved arbitrarily.
_ALIAS_INDEX: dict[str, str] = _build_index(
    {
        **{label: label for label in PRESET_ID_BY_LABEL},
        **LEGACY_LABEL_ALIASES,
    }
)

#: normalised spelling -> stable id, for the score-only Build options. Consulted
#: only after ``_ALIAS_INDEX`` misses, so a catalog preset always wins a clash.
_SCORE_ONLY_INDEX: dict[str, str] = _build_index(
    {**SCORE_ONLY_ID_BY_LABEL, **SCORE_ONLY_ALIAS_ID_BY_LABEL}
)


def all_preset_ids() -> tuple[str, ...]:
    """Every known id: catalog order, ``custom-policy``, then score-only ids."""
    return tuple(LABEL_BY_PRESET_ID)


def all_preset_labels() -> tuple[str, ...]:
    """Every canonical preset label, in catalog order."""
    return tuple(PRESET_ID_BY_LABEL)


def preset_id_for_label(label: str) -> str:
    """Stable id for a canonical preset label.

    Raises ``KeyError`` for an unknown label — use :func:`resolve_preset`
    when the input might be a legacy or user-supplied spelling.
    """
    return PRESET_ID_BY_LABEL[label]


def label_for_preset_id(preset_id: str) -> str:
    """Canonical display label for a stable preset id."""
    return LABEL_BY_PRESET_ID[preset_id]


def resolve_preset(token: Any) -> str | None:
    """Canonical preset label for an id *or* any legacy label spelling.

    Accepts, in order: a canonical label, a stable id, the URL-decoded form
    of either, and the emoji-stripped / score-stripped / whitespace-
    normalised / case-folded form of either. Returns ``None`` when nothing
    matches, so callers can fall through to their own default.
    """
    if token is None:
        return None
    text = str(token).strip()
    if not text:
        return None

    for candidate in (text, unquote_plus(text)):
        if candidate in PRESET_ID_BY_LABEL:
            return candidate
        if candidate in _CATALOG_LABEL_BY_ID:
            return _CATALOG_LABEL_BY_ID[candidate]

    for candidate in (text, unquote_plus(text)):
        hit = _ALIAS_INDEX.get(_normalize(candidate))
        if hit is not None:
            return hit
    return None


def preset_id_for_token(token: Any) -> str | None:
    """Stable id for an id *or* any legacy label spelling; ``None`` if unknown.

    Resolves the score-only Build options too (:data:`SCORE_ONLY_ID_BY_LABEL`),
    which :func:`resolve_preset` cannot: they have no ``PRESET_POLICIES`` row,
    so there is no catalog label to return.
    """
    label = resolve_preset(token)
    if label is not None:
        return PRESET_ID_BY_LABEL[label]
    if token is None:
        return None
    text = str(token).strip()
    if not text:
        return None
    for candidate in (text, unquote_plus(text)):
        hit = _SCORE_ONLY_INDEX.get(_normalize(candidate))
        if hit is not None:
            return hit
    return None


# ── Exclusivity helpers for the Build UI ────────────────────────────────
def exclusive_groups_for(
    labels_or_ids: Iterable[Any],
) -> dict[str, list[str]]:
    """Group id → the selected members that belong to it, in catalog order.

    Accepts labels, ids, or a mix. Unknown tokens and presets that are in no
    group are ignored. Every group the selection touches is reported, even
    when only one member is selected — the Build UI needs that to render the
    "pick one" chip *before* a second box is ticked.
    """
    selected: list[str] = []
    for token in labels_or_ids:
        preset_id = preset_id_for_token(token)
        if preset_id is not None and preset_id not in selected:
            selected.append(preset_id)

    ordered = [pid for pid in SELECTABLE_PRESET_IDS if pid in selected]
    groups: dict[str, list[str]] = {}
    for preset_id in ordered:
        for group in _GROUPS_BY_MEMBER.get(preset_id, ()):
            groups.setdefault(group, []).append(preset_id)
    return groups


def conflicting_selections(
    selected: Iterable[Any],
) -> list[tuple[str, list[str]]]:
    """Exclusive groups with two or more members selected: a live double-count.

    Returned in ``EXCLUSIVE_GROUPS`` declaration order so UI copy is stable.
    """
    groups = exclusive_groups_for(selected)
    return [
        (group, groups[group])
        for group in EXCLUSIVE_GROUPS
        if len(groups.get(group, ())) > 1
    ]


def subsumed_selections(
    selected: Iterable[Any],
) -> list[tuple[str, list[str]]]:
    """``(parent, children)`` pairs where a selected bundle contains a selected
    component — the other way a package silently double-counts."""
    selected_ids = {
        pid
        for pid in (preset_id_for_token(token) for token in selected)
        if pid is not None
    }
    conflicts: list[tuple[str, list[str]]] = []
    for parent, children in SUBSUMES.items():
        if parent not in selected_ids:
            continue
        overlap = [child for child in children if child in selected_ids]
        if overlap:
            conflicts.append((parent, overlap))
    return conflicts


def exclusive_groups_of(token: Any) -> tuple[str, ...]:
    """Every exclusive group one preset belongs to (usually zero or one)."""
    preset_id = preset_id_for_token(token)
    return () if preset_id is None else _GROUPS_BY_MEMBER.get(preset_id, ())


# ── Attachment onto the catalog ─────────────────────────────────────────
def attach_catalog_metadata(
    preset_policies: Mapping[str, dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Write ``preset_id`` / exclusivity / ``tags`` onto each preset entry.

    Mutates the entry dicts in place (they are the app's single catalog) and
    returns an id-keyed view of the same dicts. Labels and iteration order
    are untouched — other code still keys on labels.
    """
    by_id: dict[str, dict[str, Any]] = {}
    for label, entry in preset_policies.items():
        preset_id = PRESET_ID_BY_LABEL.get(label)
        if preset_id is None:  # a preset added without an id: leave it alone
            continue
        groups = _GROUPS_BY_MEMBER.get(preset_id, ())
        entry["preset_id"] = preset_id
        entry["exclusive_groups"] = groups
        # Plan §5.3 names a singular field; the plural is authoritative
        # because a few presets (the no-SALT-cap bundle) sit in two groups.
        entry["exclusive_group"] = groups[0] if groups else None
        entry["subsumes"] = SUBSUMES.get(preset_id, ())
        if preset_id in POLICY_TAGS:
            entry["tags"] = dict(POLICY_TAGS[preset_id])
            entry["tag_sources"] = dict(TAG_SOURCES.get(preset_id, {}))
        by_id[preset_id] = entry
    return by_id


__all__ = [
    "ALLOWED_TAG_VALUES",
    "ALL_ID_BY_LABEL",
    "CATALOG_PRESET_IDS",
    "CUSTOM_POLICY_ID",
    "CUSTOM_POLICY_LABEL",
    "EXCLUSIVE_GROUPS",
    "LABEL_BY_PRESET_ID",
    "LEGACY_LABEL_ALIASES",
    "POLICY_TAGS",
    "PRESET_ID_BY_LABEL",
    "SCORE_ONLY_ALIAS_ID_BY_LABEL",
    "SCORE_ONLY_ID_BY_LABEL",
    "SELECTABLE_PRESET_IDS",
    "SUBSUMES",
    "TAG_KEYS",
    "TAG_SOURCES",
    "all_preset_ids",
    "all_preset_labels",
    "attach_catalog_metadata",
    "conflicting_selections",
    "display_name",
    "exclusive_groups_for",
    "exclusive_groups_of",
    "label_for_preset_id",
    "not_modeled_ids",
    "preset_id_for_label",
    "preset_id_for_token",
    "resolve_preset",
    "strip_display_symbols",
    "subsumed_selections",
    "tag_sources_for",
    "tags_for",
]
