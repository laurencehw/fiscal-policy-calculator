"""
Application data for the Fiscal Policy Calculator.

Contains:
- CBO_SCORE_MAP: Official CBO/JCT scores for preset policies
- PRESET_POLICIES: Preset policy configurations
- PRESETS_BY_ID: the same preset entries, keyed by stable slug id

``PRESET_POLICIES`` stays keyed by its emoji display label and keeps its
iteration order: the sidebar, the share links, ``CBO_SCORE_MAP`` and the
validation mapping all key on those labels today. The catalog *schema* the
redesign needs — a stable ``preset_id``, ``exclusive_group(s)``/``subsumes``
overlap structure, and the five values ``tags`` — is attached onto each entry
at the bottom of this module from :mod:`fiscal_model.preset_ids`. Nothing
about the labels or their order changes.
"""

from fiscal_model.constants import UNPUBLISHED_FIGURE_SOURCE
from fiscal_model.edition import live_first_year

# =============================================================================
# CBO SCORE MAPPING - Maps preset policy names to official CBO/JCT scores
#
# An entry whose source is UNPUBLISHED_FIGURE_SOURCE holds a reference figure that
# no document prints as a score of the policy. It has no date and no link.
# =============================================================================
CBO_SCORE_MAP = {
    # TCJA Extension
    "🏛️ TCJA Full Extension (CBO: $3.42T)": {
        # Two rows of CBO's Table 2, added primary deficit: individual
        # provisions 3,256 and estate and gift exemptions 167. The 4,600 this
        # read until 2026-12-23 also counts interest and business provisions.
        "official_score": 3423.0,
        "source": "CBO",
        "source_date": "May 2024",
        "source_url": (
            "https://www.cbo.gov/system/files/2024-05/60114-Budgetary-Outcomes.pdf"
        ),
        "notes": (
            "Extend the individual and estate TCJA provisions beyond the 2025 sunset, "
            "FY2025-2034, before interest"
        ),
    },
    "🏛️ TCJA Extension (No SALT Cap)": {
        "official_score": 5100.0,
        "source": "Committee for a Responsible Federal Budget",
        "source_date": "August 2024",
        "source_url": (
            "https://www.crfb.org/blogs/salt-cap-expiration-could-be-costly-mistake"
        ),
        "notes": (
            "Extend the individual and estate provisions without the SALT cap, FY2026-2035, "
            "before interest. CRFB puts the same extension with the cap at \\$3.9 trillion."
        ),
    },
    "🏛️ TCJA Rates Only": {
        "official_score": 2158.7,
        "source": "Congressional Research Service",
        "source_date": "2025-01",
        "source_url": (
            "https://www.congress.gov/crs_external_products/R/HTML/"
            "R48286.web.html"
        ),
        "notes": (
            "The rate cuts alone, FY2025-2034, from Table 1 of CRS report R48286, which "
            "repeats the estimates of CBO and the Joint Committee on Taxation"
        ),
    },
    # Corporate
    "🏢 Raise the Corporate Rate to 28% (-$1.41T)": {
        # Lane REVIEW-corporate-receipts (2026-12-23). The list price was
        # Treasury's $1,347B of March 2024, which also counts a higher tax on
        # foreign profits. The older comparison keeps its scorecard row,
        # biden_corporate_28.
        "official_score": -1410.0,
        "source": "Tax Foundation",
        "source_date": "2026-07",
        "source_url": (
            "https://taxfoundation.org/tax-reform-guide/option/"
            "raise-the-corporate-income-tax-rate-to-28/"
        ),
        "notes": (
            "Raise the corporate rate from 21% to 28%, calendar years 2027-2036 "
            "(Options 3.0, Option 49)"
        ),
    },
    "🏢 Cut the Corporate Rate to 15% ($1.10T)": {
        # Lane REVIEW-corporate-receipts (2026-12-23). The list price was $673B,
        # Tax Foundation's estimate of July 2024 over FY2025-2034. The older
        # comparison keeps its scorecard row, trump_corporate_15.
        "official_score": 1104.6,
        "source": "Tax Foundation",
        "source_date": "2026-07",
        "source_url": (
            "https://taxfoundation.org/tax-reform-guide/option/"
            "lower-the-corporate-income-tax-rate-to-15/"
        ),
        "notes": (
            "Cut the corporate rate from 21% to 15%, calendar years 2027-2036 "
            "(Options 3.0, Option 48)"
        ),
    },
    # Tax Credits
    "4% Tax on Stock Buybacks": {
        "official_score": -79.0,
        "source": "Joint Committee on Taxation",
        "source_date": "2024-10",
        "source_url": (
            "https://www.crfb.org/sites/default/files/media/documents/CRFB_US%20Budget%20Watch%202024_"
            "The%20Fiscal%20Impact%20of%20the%20Harris%20and%20Trump%20Campaign%20Plans_Final_10062024.pdf"
        ),
        "notes": "Quoted by the Committee for a Responsible Federal Budget, note 16; FY2025-2034",
    },
    "American Family Act (Monthly Child Credit)": {
        "official_score": 1353.5,
        "source": "Tax Policy Center",
        "source_date": "2026-12",
        "source_url": (
            "https://www.urban.org/sites/default/files/2026-12/Review-of-Child-Tax-Credit-And-"
            "Earned-Income-Tax-Credit-Legislation-in-the-119th-Congress-and-a-Look-Ahead.pdf"
        ),
        "notes": "The credits of the American Family Act, H.R. 2763, fiscal years 2026-2035",
    },
    "👶 Restore the 2021 Child Tax Credit ($553B)": {
        # Lane REVIEW-todays-law (2026-12-23). The list price was \\$1.6T, a
        # 2021 figure (CBO publication 57673, \\$1,597B) measured on the law in
        # which the credit fell to \\$1,000 in 2026. P.L. 119-21 made a larger
        # credit permanent instead. Tax Foundation priced the same amounts
        # against that law on 4 December 2026: \\$553.2B over 2027-2036, not
        # indexed, children under 17 (\\$706.6B if indexed).
        "official_score": 553.2,
        "source": "Tax Foundation",
        "source_date": "2026-12",
        "source_url": "https://taxfoundation.org/blog/child-tax-credit-expansion-cost/",
        "notes": (
            "Make the 2021 credit permanent: \\$3,600 a year for a child under 6 and "
            "\\$3,000 for an older child, fully refundable and not indexed to prices. "
            "Tax Foundation's figure covers 2027-2036, leaves out 17-year-olds and "
            "counts families without a Social Security number"
        ),
    },
    "👶 CTC Extension": {
        # Lane REVIEW-source-labels target revision (ctc_extension.v2). The list
        # price was $600B, credited to CBO, which published no such figure. The
        # Tax Policy Center's Table 1 has "TCJA CTC changes only" at $692.8B
        # over FY2025-2034, without the $500 credit for other dependents.
        "official_score": 692.8,
        "source": "Tax Policy Center",
        "source_date": "2025-05",
        "source_url": (
            "https://taxpolicycenter.org/sites/default/files/2025-05/"
            "Options-to-Reform-the-Child-Tax-Credit-in-the-2025-Tax-Debate.pdf"
        ),
        "notes": (
            "Keep the 2017 law's \\$2,000 child credit after 2025, when it was due "
            "to fall to \\$1,000"
        ),
    },
    "💼 Expand the Childless EITC ($143B)": {
        # Lane REVIEW-typed-in-pages (2026-12-23). The list price was Treasury's
        # $162.6B of March 2024, on the law before P.L. 119-21. The older
        # comparison keeps its scorecard row, biden_eitc_childless.
        "official_score": 143.2,
        "source": "Tax Foundation",
        "source_date": "2026-12",
        "source_url": "https://taxfoundation.org/blog/arpa-eitc-expansion-cost-analysis/",
        "notes": (
            "Make the 2021 credit for workers without children permanent, with its "
            "amounts raised for prices since 2021. Tax Foundation's figure covers "
            "2027-2036"
        ),
    },
    # Estate Tax
    "🏠 Estate Tax: Extend TCJA (CBO: $167B)": {
        "official_score": 167.0,
        "source": "CBO",
        "source_date": "May 2024",
        "source_url": (
            "https://www.cbo.gov/system/files/2024-05/60114-Budgetary-Outcomes.pdf"
        ),
        "notes": "Maintain doubled exemption (\\$13.6M) beyond 2025",
    },
    "🏠 Lower the Estate Exemption to $3.5M (-$430B)": {
        # Lane REVIEW-todays-law (2026-12-23) moved this from a rounded
        # -\\$450B onto the total JCT printed (target_revisions
        # biden_estate_reform.v2). It is the nearest published score rather
        # than a score of this proposal: the For the 99.5 Percent Act has ten
        # sections and rates up to 65%, and JCT measured it on the law in
        # which the exemption was due to halve in 2026. No agency has scored a
        # \\$3.5M exemption against today's \\$15M one. No Biden Green Book
        # proposed it, which is why the preset no longer carries that name.
        "official_score": -429.6,
        "source": "JCT (For the 99.5 Percent Act)",
        "source_date": "March 2021",
        "source_url": "https://www.sanders.senate.gov/wp-content/uploads/For-the-99.5-Act-JCT-Score.pdf",
        "notes": (
            "Return to the 2009 estate tax: a \\$3.5M exemption and a 45% rate. JCT's "
            "figure is for a broader 2021 bill with rates up to 65%, over FY2021-2031, "
            "on a law in which the exemption was due to halve in 2026"
        ),
    },
    "🏠 Eliminate Estate Tax ($407B)": {
        # H9 target revision (eliminate_estate_tax.v2). The carried \\$350B was
        # never a target - the scenario's source field read "Model estimate".
        # The label quoted it until the 2026-09-11 label-figure lane and now
        # carries the published one. Tax Foundation, *Options for Reforming America's Tax
        # Code 3.0* (July 2026), Option 83 "Eliminate the Estate and Gift
        # Tax", table "10-Year Change in the Deficit, 2027-2036", printed
        # p. 105: +\\$407.2B conventional primary deficit on the post-P.L.
        # 119-21 baseline. Adopted over JCT's 2017 rows, which bundle repeal
        # with the exemption doubling, and over CBO/JCT's 2015 Death Tax
        # Repeal Act score, which prices a \\$5.43M-exemption tax.
        "official_score": 407.2,
        "source": "Tax Foundation (Options 3.0, Option 83)",
        "source_date": "2026-07",
        "source_url": (
            "https://taxfoundation.org/tax-reform-guide/option/"
            "eliminate-the-estate-and-gift-tax/"
        ),
        "notes": "End the federal estate and gift taxes. The published row covers 2027-2036",
    },
    # Payroll Tax
    "💰 SS Cap to 90% (CBO: -$728B)": {
        # Target revision ss_cap_90_pct.v2: the carried -\\$800B was CBO's 2018
        # figure (\\$804.9B of revenue over FY2019-2028), rounded.
        "official_score": -727.6,
        "source": "CBO, Options 2025-2034, Option 62 alternative 1",
        "source_date": "2024-12",
        "source_url": "https://www.cbo.gov/budget-options/60955",
        "notes": (
            "Raise the taxable maximum to cover 90% of earnings (\\$305,100 in "
            "2024), FY2025-2034"
        ),
    },
    "💰 SS Donut Hole $250K (-$1.43T)": {
        # H9 target revision (ss_donut_250k.v2). The credited source publishes
        # no dollars for this provision at all: SSA's Office of the Chief
        # Actuary scores E2.5 in percent of taxable payroll (+2.50%) and moves
        # depletion 2034 -> 2057, and the "\\$2.7 trillion over 10 years"
        # traces to a think-tank explainer with no report year, run number or
        # window. CBO, *Options for Reducing the Deficit: 2025 to 2034*
        # (pub. 60557), Option 62 alternative 2, "Subject earnings greater
        # than \\$250,000 to payroll taxes", report p. 73 (PDF p. 79):
        # -\\$1,426.8B over FY2025-2034, on the stub "Decrease (-) in the
        # deficit". Same design, including no benefit credit -- CBO's text
        # says "scheduled benefits would not change under this alternative".
        # The label quoted -\\$2.7T until 2026-09-11 and now carries CBO's
        # figure; the old spelling resolves through LEGACY_LABEL_ALIASES.
        "official_score": -1426.8,
        "source": "CBO, Options 2025-2034, Option 62 alternative 2",
        "source_date": "2024-12",
        "source_url": "https://www.cbo.gov/publication/60557",
        "notes": "Apply payroll tax above \\$250K (donut hole), FY2025-2034",
    },
    "💰 Eliminate SS Cap (-$1.89T)": {
        # Target revision ss_eliminate_cap.v2. The carried -\\$3,200B was
        # credited to the Trustees, who publish this provision only in percent
        # of taxable payroll. CBO scored it for the first time in December
        # 2026, on the stub with no added benefits.
        "official_score": -1893.3,
        "source": "CBO, Options 2027-2036, Option 49 (no additional benefits)",
        "source_date": "2026-12",
        "source_url": "https://www.cbo.gov/budget-options/62996",
        "notes": "Apply the tax to all wages, with no added benefits, FY2027-2036",
    },
    "💰 Social Security COLA on the Chained CPI (-$204B)": {
        "official_score": -204.2,
        "source": "CBO (pub. 60557), Option 27",
        "source_date": "2024-12",
        "source_url": "https://www.cbo.gov/budget-options/60919",
        "notes": (
            "Social Security line of CBO Option 27, FY2025-2034, starting January "
            "2026. The whole option, with other benefit programs, is -\\$278.0B."
        ),
    },
    "💰 Cover New State and Local Workers (-$149B)": {
        "official_score": -148.8,
        "source": "CBO/JCT (pub. 60557), Option 63",
        "source_date": "2024-12",
        "source_url": "https://www.cbo.gov/budget-options/60952",
        "notes": (
            "CBO Option 63, FY2025-2034, starting January 2025. Leaves out a small "
            "rise in benefits."
        ),
    },
    "💰 Expand NIIT (-$342B)": {
        # Target revised 2026-12-23 (validation/target_revisions.py,
        # expand_niit.v1 -> .v2, lane REVIEW-typed-in-pages). The figure was
        # JCT's of November 2021 (JCX-46-21, FY2022-2031), rounded and dated
        # 2024.
        "official_score": -342.2,
        "source": "CBO",
        "source_date": "2026-12",
        "source_url": "https://www.cbo.gov/budget-options/63003",
        "notes": (
            "Charge the 3.8% tax on the profits of owners who work in an S corporation "
            "or limited partnership, from 2027. CBO's figure covers FY2027-2036 "
            "(Option 56)"
        ),
    },
    # AMT
    "⚖️ AMT: Extend TCJA Relief ($1.36T)": {
        # Target revised 2026-09-02 (validation/target_revisions.py,
        # extend_tcja_amt.v1 -> .v2). The label used to read \\$450B, a
        # figure traceable to no document and 3.5% from CRS R48286 Table 1's
        # *five*-year column; the ten-year column reads \\$1,357.1B and JCT's
        # own JCX-35-25 row for the same provision reads \\$1,362.8B.
        "official_score": 1357.1,
        "source": "Congressional Research Service",
        "source_date": "2025-01",
        "source_url": (
            "https://www.congress.gov/crs_external_products/R/HTML/"
            "R48286.web.html"
        ),
        "notes": (
            "Keep the higher AMT exemption after 2025, FY2025-2034, from Table 1 of CRS "
            "report R48286, which repeats CBO's estimate"
        ),
    },
    "⚖️ Repeal Individual AMT ($271B)": {
        # Lane REVIEW-todays-law (2026-12-23). The list price was \\$450B,
        # credited to CBO with no document behind it, for the law in which the
        # 2017 exemptions lapsed after 2025. P.L. 119-21 made them permanent.
        # Tax Foundation, *Options for Reforming America's Tax Code 3.0* (July
        # 2026), Option 38: +\\$271.1B conventional primary deficit over
        # 2027-2036, printed p. 52.
        "official_score": 271.1,
        "source": "Tax Foundation (Options 3.0, Option 38)",
        "source_date": "2026-07",
        "source_url": (
            "https://taxfoundation.org/tax-reform-guide/option/"
            "eliminate-the-individual-alternative-minimum-tax/"
        ),
        "notes": "End the individual alternative minimum tax. The published row covers 2027-2036",
    },
    "⚖️ Repeal Corporate AMT (+$222B)": {
        # Sign corrected 2026-09-09. This figure read -220.0, where the
        # scorecard target (`scenarios.py`, expected_10yr 220.0 then), the benchmark
        # source (`benchmark_sources.py`, JCX-18-22 at +$222.2B) and the model
        # itself (+$220.1B) all carried a plus sign. JCT scores enacting CAMT as a
        # revenue raiser, so repealing it *costs* the deficit that amount. The
        # number is load-bearing rather than cosmetic:
        # `deficit_target.build_catalog` drives the Build page off
        # `official_score` and `BuildOption.raises_revenue` is `score < 0`, so
        # a $220B cost was checkable in Build as a $220B saving.
        #
        # The **label** was renamed to match on the same day, in H6's PR —
        # "(-$220B)" → "(+$220B)". The stable id `amt-repeal-corporate` did not
        # move, and the old spelling is in `preset_ids.LEGACY_LABEL_ALIASES`, so
        # every share link ever pasted still resolves. See
        # planning/lanes/HSA_h1_base_rule.md §10 and
        # planning/lanes/HSA_h6_no_headline_without_row.md §6.
        #
        # Until 2027-01-01 the figure was 220.0, the Joint Committee's rounded, and the
        # label said so (planning/lanes/REVIEW_second_reading.md §3).
        "official_score": 222.2,
        # JCX-18-22 scores CAMT as enacted at \\$222,248M over FY2022-2031. The
        # estimate is JCT's, not CBO's.
        "source": "JCT (JCX-18-22)",
        "source_date": "August 2022",
        "source_url": "https://www.jct.gov/getattachment/efcca154-9fc1-4e72-83c0-d78b9e7372eb/x-18-22.pdf",
        "notes": "Repeal 15% corporate book minimum tax (CAMT)",
    },
    # Premium Tax Credits
    "🏥 Restore ACA Enhanced PTCs ($350B)": {
        # Bet 3b target revision (extend_enhanced_ptc.v3): CBO/JCT, pub. 61734
        # (18 September 2025) — "increasing the deficit by $350 billion from
        # 2026 to 2035". That is the app's own window, and the enhancements
        # lapsed after 2025, so it prices the restoration this preset asks
        # about. `.v2`'s $335B (pub. 60437, June 2024) is FY2025-2034.
        "official_score": 350.0,
        "source": "CBO/JCT (pub. 61734)",
        "source_date": "2025-09",
        "source_url": "https://www.cbo.gov/system/files/2025-09/61734-Health.pdf",
        "notes": "Restore the ACA enhanced premium subsidies, which lapsed after 2025",
    },
    "🏥 Repeal ACA Premium Credits": {
        "official_score": -1100.0,
        "source": UNPUBLISHED_FIGURE_SOURCE,
        "notes": "Eliminate all ACA premium tax credits",
    },
    # Tax Expenditures
    "📋 Limit the Employer Health Exclusion (-$826B)": {
        # Lane REVIEW-typed-in-pages (2026-12-23). The page was a \\$50,000 cap,
        # which nobody has scored, beside a 2008 figure for a cap about a third
        # that size. It is now the design CBO scored in December 2026. The older
        # comparison keeps its scorecard row, cap_employer_health.
        "official_score": -825.7,
        "source": "CBO",
        "source_date": "2026-12",
        "source_url": "https://www.cbo.gov/budget-options/62988",
        "notes": (
            "Stop exempting employer health contributions above \\$12,000 (one person) "
            "or \\$29,100 (a family) from income tax, starting in 2030. CBO's figure "
            "covers FY2027-2036 (Option 41, third alternative)"
        ),
    },
    "📋 Eliminate Mortgage Deduction (-$368B)": {
        # H9 target revision (eliminate_mortgage.v2), a **range**
        # [-\\$495.0B, -\\$367.9B] whose carried anchor is Tax Foundation's
        # -\\$367.9B (*Options 3.0*, July 2026, Option 25, "10-Year Change in
        # the Deficit, 2027-2036"). The other bound is CRS IF13190 Table 2's
        # "Repeal MID \\$495" over FY2026-2035, computed on the Yale Budget
        # Lab Tax-Simulator. Wave 4 left this row on the premise that the two
        # then-known figures came from one simulator 2.4x apart; a third,
        # independent model resolves that as a BASELINE gap - Yale's \\$1.2T
        # is pre-P.L. 119-21, where the standard deduction lapses and the
        # itemising population roughly doubles. The label quoted -\\$300B
        # until 2026-09-11 and now carries the range's ANCHOR, which is the
        # convention "Reciprocal Tariffs (-\\$1.5T)" already sets for a range
        # row: the anchor in the label, the range in `notes`. It had no page
        # until 2026-12-29 (planning/lanes/REVIEW_end_two_deductions.md).
        "official_score": -367.9,
        "source": "Tax Foundation (Options 3.0, Option 25, calendar 2027-2036)",
        "source_date": "2026-07",
        "source_url": (
            "https://taxfoundation.org/tax-reform-guide/option/"
            "eliminate-the-home-mortgage-interest-deduction/"
        ),
        "notes": (
            "Repeal mortgage interest deduction. Published range "
            "[-\\$495B, -\\$367.9B]; no score of repeal by CBO or JCT was found."
        ),
    },
    "📋 Repeal SALT Cap ($916B)": {
        # Tax Foundation, *Options for Reforming America's Tax Code 3.0* (July
        # 2026), Option 28: conventional primary deficit over 2027-2036, measured
        # against the cap in force today, as the calculator's score is. Until
        # 2026-12-24 this was Penn Wharton's \\$1,169B for ending a \\$10,000 cap
        # that never expires. That figure keeps its row, ``repeal_salt_cap``
        # (planning/lanes/REVIEW_older_figures.md).
        "official_score": 916.3,
        "source": "Tax Foundation (Options 3.0, Option 28)",
        "source_date": "2026-07",
        "source_url": (
            "https://taxfoundation.org/tax-reform-guide/option/"
            "eliminate-the-state-and-local-tax-deduction-cap/"
        ),
        "notes": (
            "End the cap on the state and local tax deduction. Measured against "
            "today's law: a cap of \\$40,400 in 2026 that rises 1% a year through "
            "2029 and is \\$10,000 from 2030"
        ),
    },
    "📋 Eliminate SALT Deduction (-$207B)": {
        # The figure is on today's law, as the page's own score is. It had no
        # page until 2026-12-29 (planning/lanes/REVIEW_end_two_deductions.md).
        # Until 2026-12-23 it was
        # CBO's -\\$1,621.0B (pub. 60557, Option 49, December 2024), which
        # measures the repeal on a baseline where IRC 164(b)(6)'s cap lapsed
        # after 2025. P.L. 119-21 sec. 70120 replaced that law with a \\$40,400
        # cap in 2026, rising 1% a year through 2029 and \\$10,000 from 2030, so
        # most of what CBO's baseline deducts is already denied. Tax Foundation,
        # *Options for Reforming America's Tax Code 3.0* (July 2026), Option 27,
        # prices the repeal on that law: -\\$207.2B conventional primary deficit
        # over 2027-2036, printed p. 40.
        #
        # CBO's figure stays the target of the scorecard row `eliminate_salt`,
        # which is scored on CBO's own baseline.
        "official_score": -207.2,
        "source": "Tax Foundation (Options 3.0, Option 27, calendar 2027-2036)",
        "source_date": "2026-07",
        "source_url": (
            "https://taxfoundation.org/tax-reform-guide/option/"
            "eliminate-the-state-and-local-tax-deduction/"
        ),
        "notes": (
            "End the state and local tax deduction, measured against today's law, "
            "which already caps it (\\$40,400 in 2026 and \\$10,000 from 2030). CBO's "
            "\\$1.62T for the same step (December 2024) is measured on the law before "
            "that, in which the cap lapsed after 2025"
        ),
    },
    # Bet 3b (planning/lanes/BET3b_deduction_list_prices.md): the four
    # temporary individual deductions P.L. 119-21 enacted for 2025-2028, each
    # priced by CBO/JCT as a stand-alone extension beyond 2028. Source: CBO
    # letter to Sen. Merkley, 4 Aug 2025, publication 61466, data file Table 2
    # ("cost of extension"), conventional, January 2025 baseline,
    # FY2025-2034. CBO prints no combined figure for the four; they sum to
    # \\$384B. Read 2026-11-18 from CBO's data file. Lane BL1 (2026-12-21)
    # gave all four a mechanism (fiscal_model/temporary_deductions.py); these
    # stay the list prices and the scorecard targets.
    "📋 Keep No Tax on Tips After 2028 ($52B)": {
        "official_score": 52.0,
        "source": "CBO/JCT (pub. 61466)",
        "source_date": "2025-08",
        "source_url": "https://www.cbo.gov/publication/61466",
        "notes": (
            "Extend the deduction for qualified tips (P.L. 119-21 sec. 70201) "
            "beyond 2028. CBO's figure covers FY2025-2034, so it prices six "
            "years of extension (2029-2034)"
        ),
    },
    "📋 Keep No Tax on Overtime After 2028 ($137B)": {
        "official_score": 137.0,
        "source": "CBO/JCT (pub. 61466)",
        "source_date": "2025-08",
        "source_url": "https://www.cbo.gov/publication/61466",
        "notes": (
            "Extend the deduction for qualified overtime pay (P.L. 119-21 sec. "
            "70202) beyond 2028, FY2025-2034. Estimates differ widely: Tax "
            "Foundation puts a permanent version at \\$372B over 2027-2036"
        ),
    },
    "📋 Keep the Senior Deduction After 2028 ($129B)": {
        "official_score": 129.0,
        "source": "CBO/JCT (pub. 61466)",
        "source_date": "2025-08",
        "source_url": "https://www.cbo.gov/publication/61466",
        "notes": (
            "Extend the extra \\$6,000 deduction for people 65 and over "
            "(P.L. 119-21 sec. 70103) beyond 2028, FY2025-2034"
        ),
    },
    "📋 Keep the Car-Loan Interest Deduction After 2028 ($66B)": {
        "official_score": 66.0,
        "source": "CBO/JCT (pub. 61466)",
        "source_date": "2025-08",
        "source_url": "https://www.cbo.gov/publication/61466",
        "notes": (
            "Extend the deduction for interest on loans for new US-assembled "
            "cars (P.L. 119-21 sec. 70203) beyond 2028, FY2025-2034"
        ),
    },
    "📋 Cap Charitable Deduction": {
        "official_score": -200.0,
        # Until 2026-12-24 this was credited to the Obama and Biden budgets,
        # whose 28% limit reached every itemized deduction and several
        # exclusions (target_revisions.EXAMINED_NOT_REVISED["cap_charitable"]).
        "source": UNPUBLISHED_FIGURE_SOURCE,
        "notes": (
            "Limit the charitable deduction to 28 cents on the dollar, for "
            "charitable gifts alone"
        ),
    },
    "📋 Tax Gains at Death (-$758B)": {
        # Lane REVIEW-typed-in-pages (2026-12-23). The list price was \\$500B,
        # credited to Treasury, which has printed no such figure. The older
        # comparison keeps its scorecard row, eliminate_step_up.
        "official_score": -757.5,
        "source": "CBO",
        "source_date": "2026-12",
        "source_url": "https://www.cbo.gov/budget-options/62994",
        "notes": (
            "Tax the gains on what people own at death as if they had sold it, with no "
            "exemption. CBO's figure covers FY2027-2036 (Option 47, second alternative)"
        ),
    },
    # Income Tax
    "Top Rate to 39.6% (Biden FY2025)": {
        # Wave 4 Tier 1 revision (biden_high_income_tax.v2): the Green Book row
        # this record already cites prints $245,924M, not $252,000M.
        "official_score": -245.9,
        "source": "Treasury",
        "source_date": "March 2024",
        "source_url": "https://home.treasury.gov/system/files/131/General-Explanations-FY2025.pdf",
        # The estimate is Treasury's, on the law of March 2024. The reform the
        # preset scores is measured against today's law, so the two figures
        # answer different questions (planning/lanes/REVIEW_income_class_split.md).
        "notes": (
            "Restore 39.6% top rate for income above \\$400K, scored on 2024 law, "
            "under which the top rate was already due to return to 39.6% in 2026"
        ),
    },
    # "3-Point Surtax on Income Above $2M" used to sit here, under its older name
    # "Warren Ultra-Millionaire Surtax", with an "official_score" of -$350B
    # attributed to TPC. Lane R2 read TPC's *AGI Surtax Options* simulation in
    # full: thirteen tables, every one of them a 10 percent surtax, and one
    # revenue table (T19-0037, 23 September 2019) whose three options price 10pp
    # above $2M at $585.325B, above $2.5M at $500.635B, and above $2M married /
    # $1M other at $633.897B. No 3pp figure was found at TPC or anywhere else, and
    # Warren's own Ultra-Millionaire Tax Act is a *wealth* tax on net worth rather
    # than an income surtax, so no scored proposal has this preset's shape. An
    # official score nobody published should not be quoted in the app, so the entry
    # was removed; the preset is unchanged and still scoreable, it simply shows the
    # model's own estimate with no official comparison. See
    # fiscal_model/validation/preregistered.py
    # (warren_ultramillionaire_surtax_3pp.v1, retired).
    # "Top Rate to 45%" used to sit here with an "official_score" of -$420B
    # attributed to TPC. The Phase E provenance pass enumerated TPC's entire
    # sitemap and found no table for a 45% ordinary rate at any date, and no
    # CBO or JCT option for an +8pp top-bracket increase either. An official
    # score nobody published should not be quoted in the app, so the entry was
    # removed; the preset itself is unchanged and still scoreable, it simply
    # shows the model's own estimate with no official comparison. See
    # fiscal_model/validation/preregistered.py (top_rate_45.v1, retired).
    # "High-Earner Medicare Surcharge 2pp" used to sit here with an
    # "official_score" of -$310B attributed to Treasury's FY2025 Green Book.
    # Lane R2 read three Green Books: the proposal that volume actually carries
    # is a **1.2 percentage point** increase in each of the additional Medicare
    # tax and the NIIT above $400,000 (report pp. 76-77), and its revenue row
    # prints $403,790M over FY2025-2034 (report p. 242); the FY2024 volume
    # prints $344,371M for the same proposal and the FY2023 volume has no such
    # proposal. -$310B is none of them - the only "310,0xx" in the FY2025
    # volume is the child-credit expansion, at -$310,024M, which is a cost.
    # Quoting Treasury's own $403.8B here instead would put a 1.2pp figure
    # beside a 2pp preset, so the entry was removed rather than replaced; the
    # preset is unchanged and still scoreable, it simply shows the model's own
    # estimate with no official comparison. See
    # fiscal_model/validation/preregistered.py (medicare_surcharge_2pp.v1,
    # retired) for the restatement on Treasury's own rate.
    # International Tax
    "🌍 Tax Foreign Profits at the Full Rate (-$468B)": {
        # Lane REVIEW-foreign-income (2026-12-23). The list price was Treasury's
        # $373.9B of March 2024 for the Biden GILTI proposal, on the law before
        # P.L. 119-21. The page now shows CBO's own option, on the law since. The
        # older comparison keeps its scorecard row, biden_gilti_reform.
        "official_score": -467.6,
        "source": "CBO, Options 2027-2036, Option 52",
        "source_date": "2026-12",
        "source_url": "https://www.cbo.gov/budget-options/62999",
        "notes": (
            "Tax the profits of American companies' foreign subsidiaries at 21% and "
            "credit all foreign tax on them, FY2027-2036. Estimated by the Joint "
            "Committee on Taxation"
        ),
    },
    "🌍 End the FDII Export Deduction (-$167B)": {
        # Lane REVIEW-foreign-income (2026-12-23). The list price was Treasury's
        # $158.0B of March 2024, on the law under which the deduction was due to
        # shrink in 2026. P.L. 119-21 set it at 33.34% instead. The older
        # comparison keeps its scorecard row, fdii_repeal.
        "official_score": -166.6,
        "source": "Tax Foundation",
        "source_date": "2026-07",
        "source_url": (
            "https://taxfoundation.org/tax-reform-guide/option/"
            "eliminate-the-foreign-derived-deduction-eligible-income/"
        ),
        "notes": (
            "End the 33.34% deduction for income earned at home from foreign "
            "customers, calendar years 2027-2036 (Options 3.0, Option 64)"
        ),
    },
    "🌍 Pillar Two Adoption": {
        "official_score": -80.0,
        "source": UNPUBLISHED_FIGURE_SOURCE,
        "notes": "Adopt OECD Pillar Two 15% global minimum tax",
    },
    "🌍 Biden International Package (-$632B)": {
        # Wave 4 target revision (biden_full_international.v2): Treasury FY2025
        # Green Book, "Subtotal, Reform International Taxation", $632,200M over
        # FY2025-2034 (report p. 240). The three provisions the module carries
        # sum to $510,232M inside that subtotal, so about a fifth of the target
        # is provisions it does not model — stated, not tuned away.
        "official_score": -632.2,
        "source": "Treasury (FY2025 Green Book)",
        "source_date": "2024-03",
        "source_url": "https://home.treasury.gov/system/files/131/General-Explanations-FY2025.pdf",
        "notes": (
            "The foreign-profit proposals in the President's 2025 budget: a higher minimum "
            "tax on foreign profits, the end of the deduction for export income (FDII), a "
            "top-up tax on undertaxed profits, and smaller provisions"
        ),
    },
    # Money for the IRS. The published figures are after its cost, as the scores
    # are (planning/lanes/REVIEW_irs_funding.md).
    "🔍 IRS Funding in the 2022 Law (-$101B)": {
        "official_score": -100.8,
        "source": "CBO",
        "source_date": "2022-09",
        "source_url": "https://www.cbo.gov/system/files/2022-09/PL117-169_9-7-22.pdf",
        "notes": (
            "\\$180.4B of extra revenue less the \\$79.6B the IRS would spend, "
            "FY2022-2031"
        ),
    },
    "🔍 Restore IRS Funding": {
        "official_score": -100.0,
        "source": "Committee for a Responsible Federal Budget",
        "source_date": "2026-05",
        "source_url": (
            "https://www.crfb.org/blogs/"
            "bill-would-raise-revenue-improving-tax-compliance"
        ),
        "notes": (
            "The low end of the committee's \\$100B to \\$200B over ten years for the "
            "Stop CHEATERS Act (S. 4298)"
        ),
    },
    # The sponsors of S. 4306 quote this figure for it. The Budget Lab priced the same
    # rate and thresholds from 2026, with thresholds that rise with prices.
    "Millionaires Surtax Act (10 Points)": {
        "official_score": -1500.0,
        "source": "The Budget Lab at Yale",
        "source_date": "2025-05",
        "source_url": (
            "https://budgetlab.yale.edu/sites/default/files/2025-04/"
            "TBL-WhyNot-AGISurtax-20250505.pdf"
        ),
        "notes": (
            "10 points on adjusted gross income above \\$1 million, or \\$2 million on a "
            "joint return, from 2026, with thresholds that rise with prices"
        ),
    },
    # Tax Foundation prints the two parts of S. 4083 separately. It is the one of three
    # scores that does and that raises the bill's amounts with prices.
    "Working Americans' Tax Cut Act (Tax Cut Only)": {
        "official_score": 1563.0,
        "source": "Tax Foundation",
        "source_date": "2026-03",
        "source_url": (
            "https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/"
        ),
        "notes": "The alternative maximum tax of S. 4083, conventional, 2026-2035",
    },
    "Working Americans' Tax Cut Act (Surtax Only)": {
        "official_score": -1476.7,
        "source": "Tax Foundation",
        "source_date": "2026-03",
        "source_url": (
            "https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/"
        ),
        "notes": "The millionaire surtax of S. 4083, conventional, 2026-2035",
    },
    "Keep Your Pay Act ($75,000 Standard Deduction)": {
        "official_score": 6712.5,
        "source": "Tax Foundation",
        "source_date": "2026-03",
        "source_url": (
            "https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/"
        ),
        "notes": "All of S. 4042, conventional, 2026-2035",
    },
    # Pharmaceutical
    "💊 Expand Drug Negotiation": {
        "official_score": -500.0,
        "source": UNPUBLISHED_FIGURE_SOURCE,
        "notes": (
            "Negotiate 50 drugs a year instead of 20, without the waiting period "
            "for newer drugs"
        ),
    },
    "💊 Insulin Cap for Private Insurance ($7B)": {
        # Medicare's own \\$35 cap has been law since January 2023, so since
        # 2026-12-26 the page scores private insurance alone. CBO's July 2022
        # estimate of the Senate's INSULIN Act prints that part on two lines:
        # \\$508M of spending and \\$6,779M of lost revenue, all of it in
        # FY2023-2032. CBO's older +\\$11.4B for H.R. 6833 counted both parts
        # and stays on the scorecard as `universal_insulin_cap`.
        "official_score": 7.3,
        "source": "CBO (publication 58299, the Senate's INSULIN Act of 2022)",
        "source_date": "July 2022",
        "source_url": "https://www.cbo.gov/publication/58299",
        "notes": (
            "The private-insurance part of that bill: a \\$35 a month cap from "
            "January 2023, scored over FY2023-2032. The bill also barred rebates on "
            "the insulins it covered."
        ),
    },
    "💊 International Reference Pricing": {
        "official_score": -100.0,
        "source": UNPUBLISHED_FIGURE_SOURCE,
        "notes": "Cap Medicare drug prices at 120% of international average",
    },
    # Trade / Tariffs
    "🏭 End the Tariffs Added Since January 2025 ($1.43T)": {
        # Table of 23 November 2026, conventional, calendar 2026-2035. It is what the
        # tariffs raise, so ending them has the opposite sign.
        "official_score": 1426.1,
        "source": "Tax Foundation (tariff tracker)",
        "source_date": "2026-11",
        "source_url": "https://taxfoundation.org/research/all/federal/trump-tariffs-trade-war/",
        "notes": "Tariffs added since January 2025. The published total also counts the ones on drugs, drones, polysilicon and quartz",
    },
    "🏭 End the July 2026 Tariffs on 60 Economies ($572B)": {
        "official_score": 571.6,
        "source": "Tax Foundation (tariff tracker)",
        "source_date": "2026-11",
        "source_url": "https://taxfoundation.org/research/all/federal/trump-tariffs-trade-war/",
        "notes": "Tariffs of 10% to 12.5% over forced labor (Section 301)",
    },
    "🏭 End the Metals Tariffs Added Since 2025 ($311B)": {
        "official_score": 311.0,
        "source": "Tax Foundation (tariff tracker)",
        "source_date": "2026-11",
        "source_url": "https://taxfoundation.org/research/all/federal/trump-tariffs-trade-war/",
        "notes": "Tariffs on steel, aluminum and copper added since January 2025",
    },
    "🏭 End the Car, Truck and Parts Tariffs ($362B)": {
        "official_score": 362.0,
        "source": "Tax Foundation (tariff tracker)",
        "source_date": "2026-11",
        "source_url": "https://taxfoundation.org/research/all/federal/trump-tariffs-trade-war/",
        "notes": "Tariffs on cars, trucks, buses and parts (Section 232)",
    },
    "🏭 Raise Tariffs on All Imports by 2 Points (-$471B)": {
        "official_score": -470.7,
        "source": "CBO (Options 2027 to 2036, Option 63)",
        "source_date": "2026-12",
        "source_url": "https://www.cbo.gov/budget-options/63010",
        "notes": "2 more percentage points on every import, FY2027-2036",
    },
    "🏭 Trump Universal 10% Tariff (-$2.17T)": {
        # Wave 4 target revision (trump_universal_10.v2): Tax Foundation Fiscal
        # Fact 861, Table 3, "10 Percent Universal Tariff", \\$2,171.1B
        # conventional over 2025-2034 (report p. 4). Yale publishes no
        # standalone ten-year figure for this policy, so that half of the old
        # attribution is dropped. The same table's dynamic tier is \\$1,720.8B.
        "official_score": -2171.1,
        "source": "Tax Foundation (FF861)",
        "source_date": "2025-04",
        "source_url": "https://taxfoundation.org/wp-content/uploads/2025/04/FF861.pdf",
        "notes": "10% tariff on every imported good, from every country",
    },
    "🏭 Trump 60% China Tariff (-$650B)": {
        # H9 target revision (trump_china_60.v2). The credited publisher
        # scores this tariff only inside a bundle, so -\\$500B was obtainable
        # only as a residual. CRFB, "Options to Raise Tariff Revenue"
        # (17 December 2024), table "Tariff Scenarios and Their Net Impact on
        # Revenue", row "60% Import Tariff on Chinese Goods", conventional
        # column: -\\$650B over FY2026-2035. The adjacent row prices the same
        # tariff on top of a 10% universal baseline at -\\$575B, which is what
        # makes the \\$650B row unambiguously this preset's shape. The label
        # quoted -\\$500B until 2026-09-11.
        "official_score": -650.0,
        "source": "CRFB (Options to Raise Tariff Revenue)",
        "source_date": "2024-12",
        "source_url": "https://www.crfb.org/blogs/options-raise-tariff-revenue",
        "notes": (
            "Tariffs on Chinese goods raised to 60% in all. CRFB notes savings would run "
            "about 15% lower on an FY2025-2034 window."
        ),
    },
    "🏭 25% Auto Tariff (-$405B)": {
        # auto_tariff_25.v3: the March 2025 estimate of a 25% tariff on motor vehicles
        # and parts. The figure before it was for the tariff with its later agreements,
        # which now has a page of its own. The link is to the same copy as the metals one.
        "official_score": -404.7,
        "source": "Tax Foundation",
        "source_date": "2025-03",
        "source_url": "https://www.wita.org/?p=52233",
        "notes": "25% tariff on cars, light trucks and parts from every country, as announced",
    },
    "🏭 25% Steel/Aluminum Tariff": {
        # Lane REVIEW-source-labels target revision (steel_tariff_25.v2). The
        # list price was -$60B, which no document prints. Tax Foundation's
        # tracker of 3 March 2025 had "Expanded Steel and Aluminum Tariffs" at
        # $123.9B conventional. The link is to a copy, because the tracker has
        # since been rewritten for the 50% rate.
        "official_score": -123.9,
        "source": "Tax Foundation",
        "source_date": "2025-03",
        "source_url": "https://www.wita.org/?p=52233",
        "notes": "25% tariff on steel, aluminum and goods made of them, as it began in March 2025",
    },
    "🏭 Reciprocal Tariffs (-$1.5T)": {
        # Wave 4 target revision (reciprocal_tariffs.v2) — superseded by a
        # published *range*. CRFB's "Ten-Year Scores of Trump's Tariffs, If
        # Made Permanent" (FY2025-2034) prints three conventional estimates of
        # the same schedule: \\$1.8T (CRFB), \\$1.5T (Tax Foundation), \\$1.4T
        # (Yale Budget Lab). The honest target is [-\\$1,800B, -\\$1,400B]; the
        # anchor carried here is Tax Foundation's, the publisher the other two
        # tariff benchmarks are scored against. The superseded -\\$1,200B was
        # Tax Foundation's *dynamic* score sitting in a conventional column.
        "official_score": -1500.0,
        "source": "CRFB / Tax Foundation / Yale Budget Lab",
        "source_date": "2025-04",
        "source_url": "https://www.crfb.org/blogs/how-much-will-trumps-new-tariffs-raise",
        "notes": "The country-by-country tariffs announced on 2 April 2025",
    },
    # Climate / Energy
    "🌱 Repeal IRA Clean Energy Credits (-$851B)": {
        # H9 target revision (repeal_ira_credits.v2). The cited CBO
        # publication does not exist and -\\$783B appears in no CBO or JCT
        # document; every figure near it is a projection of what the credits
        # COST rather than a score of repealing them. William McBride,
        # "Testimony: The Inflation Reduction Act's Green Energy Tax Credits",
        # Tax Foundation, to the House Committee on Oversight and Government
        # Reform, 20 May 2025: "full repeal of the credits would reduce
        # deficits by \\$851 billion over the next decade (2025-2034)".
        # Chosen over JCT's JCX-7-23 (\\$515.1B) on scope: that total is
        # revenue-only and excludes all three clean-vehicle credits, by the
        # document's own footnotes.
        "official_score": -851.0,
        "source": "Tax Foundation (McBride, House Oversight testimony)",
        "source_date": "2025-05",
        "source_url": (
            "https://taxfoundation.org/testimony/"
            "inflation-reduction-act-ira-green-energy-tax-credits/"
        ),
        "notes": "Full repeal of IRA clean energy tax credits, FY2025-2034",
    },
    "🌱 Carbon Tax \\$50/ton (-$1.88T)": {
        # Target revised 2026-12-23 (validation/target_revisions.py,
        # carbon_tax_50.v1 -> .v2, lane REVIEW-typed-in-pages). The figure was
        # the climate module's own calibration.
        "official_score": -1877.0,
        "source": "Tax Foundation",
        "source_date": "2019-11",
        "source_url": "https://taxfoundation.org/carbon-tax/",
        "notes": (
            "\\$50 per metric ton from 2020, rising 5% a year. Tax Foundation's net "
            "figure for 2020-2029, after lower income and payroll taxes"
        ),
    },
    "🌱 Halve the Clean-Electricity Credits, End Two Others (-$124B)": {
        # The other live page on these credits ends all of them and has no published score.
        "official_score": -123.7,
        "source": "Tax Foundation (Options 3.0, Option 75)",
        "source_date": "2026-07",
        "source_url": (
            "https://taxfoundation.org/tax-reform-guide/option/reform-green-energy-tax-credits/"
        ),
        "notes": (
            "Halves the credits for clean electricity and nuclear plants, ends the ones for clean "
            "fuel and stored carbon, the extra credit for certain places and the rules on wages, "
            "2027-2036"
        ),
    },
    "🌱 Repeal EV Credits (-$190B)": {
        # Target revised 2027-01-02 (validation/target_revisions.py,
        # repeal_ev_credits.v2 -> .v3, lane REVIEW-clean-energy-credits): secs. 25E
        # (\\$7,430M), 30D (\\$77,829M) and 45W (\\$104,516M) = \\$189,775M. The Treasury's
        # list, on which the page rests, has one line for the vehicle credits.
        "official_score": -189.8,
        "source": "JCT (JCX-35-25)",
        "source_date": "July 2025",
        "source_url": "https://www.jct.gov/getattachment/eb21dc77-6439-4fc3-8f5d-fc23a8c377e0/x-35-25.pdf",
        "notes": "End the tax credits for new, used and commercial clean vehicles",
    },
}

# CBO spending options, offered on Build as score-only list prices. Figures are
# read from the transcribed tables, not retyped; see fiscal_model/spending_options.py.
from fiscal_model.spending_options import (  # noqa: E402
    score_map_entries as _spending_score_map_entries,
)

CBO_SCORE_MAP.update(_spending_score_map_entries())


# =============================================================================
# HEADLINE SURFACE - which presets a headline surface may quote as a score
# =============================================================================
# H12 (planning/lanes/HSD_h12_illustrative_group.md), owner decision 9.
#
# A preset carrying ``headline_surface = "illustrative"`` still scores, still
# resolves from a share link, and still keeps every scorecard row it has --
# nothing is removed to make a number look better. What the flag changes is
# where a *surface* puts it: Explore and Build render the flagged presets in
# their own, last, explicitly labelled group. Lane REVIEW-source-labels
# (2026-12-24) then found that only the insulin cap had a published score. The IRS
# page has one too since lane REVIEW-irs-funding changed its design to a bill, and
# stays in the group.
#
# Why these five. Measured on 2026-09-11 from the live scorecard: drug
# negotiation 93.3% from its target, international reference pricing 701.0%,
# the universal insulin cap 39.0%, double IRS enforcement 82.3%, and
# comprehensive drug reform has **no published benchmark at all**. That last
# one is why this is declared data rather than derived from the badge: a
# derivation keyed on "the badge is bad" would have silently exempted the one
# preset in the group with nothing behind its number.
#
# The flag carries no figure. Every error a surface prints is read from
# ``ui/preset_validation.get_validation_badge`` at render time, so a target
# revision or retirement underneath this flag changes what users see instead of
# leaving a stale constant behind.
HEADLINE_SURFACE_ILLUSTRATIVE = "illustrative"

#: Group name for the flagged presets. It names the tier, because the group's
#: whole job is to say what kind of number these are.
ILLUSTRATIVE_GROUP_LABEL = "Illustrative - unfitted reconstructions"

#: The one-sentence note a surface prints above the group.
ILLUSTRATIVE_GROUP_NOTE = (
    "**Illustrative figures.** These are rough sketches. Only two of the "
    "policies have a published score: the calculator misses the insulin cap's "
    "by a wide margin, and the one for IRS funding is a rough range. Read them "
    "for direction, and don't quote them as estimates."
)

#: Line for a flagged preset that has no scorecard row of any tier, so no
#: distance can be printed.
ILLUSTRATIVE_NO_ROW_NOTE = (
    "No published score of this policy is on file, so the calculator's own "
    "estimate is the only number shown."
)

#: Stable preset ids in the illustrative group. Kept beside the flag so a
#: reader can see the membership in one place; ``tests/test_illustrative_group``
#: pins it equal to the set of ``PRESET_POLICIES`` entries carrying the flag,
#: so the two cannot drift.
ILLUSTRATIVE_PRESET_IDS: frozenset[str] = frozenset(
    {
        "drug-negotiation-expand",
        "drug-reference-pricing",
        "drug-reform-comprehensive",
        "insulin-cap-universal",
        "irs-enforcement-double",
    }
)


def is_illustrative(preset: dict | None) -> bool:
    """True when this ``PRESET_POLICIES`` entry belongs in the demoted group."""
    if not preset:
        return False
    return preset.get("headline_surface") == HEADLINE_SURFACE_ILLUSTRATIVE


# =============================================================================
# PRESET POLICIES - Preset policy configurations for the UI
# =============================================================================
PRESET_POLICIES = {
    "Custom Policy": {
        "rate_change": -2.0,
        "threshold": 500000,
        "description": "Design your own policy",
        "is_tcja": False,
    },
    "🏛️ TCJA Full Extension (CBO: $3.42T)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Keep the 2017 tax law's individual and estate provisions after 2025, when they were "
            "due to expire. They include the rate cuts, the doubled standard deduction, the "
            "\\$10,000 cap on the deduction for state and local taxes, the 20% deduction for "
            "business income and the larger child tax credit. Business provisions and interest on "
            "the added debt are left out."
        ),
        "is_tcja": True,
        "tcja_type": "full",
    },
    "🏛️ TCJA Extension (No SALT Cap)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Keep the 2017 tax law's individual and estate provisions after 2025, but without its "
            "\\$10,000 cap on the deduction for state and local taxes. That costs more, because "
            "people in states with high taxes could deduct all of them again."
        ),
        "is_tcja": True,
        "tcja_type": "no_salt",
    },
    "🏛️ TCJA Rates Only": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Keep only the 2017 tax law's cuts in individual tax rates after 2025, and let its other "
            "individual provisions expire. Published estimate: costs \\$2,159B over FY2025-2034 (CBO "
            "and the Joint Committee on Taxation, as printed in CRS report R48286)."
        ),
        "is_tcja": True,
        "tcja_type": "rates_only",
    },
    "🏢 Raise the Corporate Rate to 28% (-$1.41T)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Raise the federal corporate income tax rate from 21% to 28%, with no other change. Published estimate: raises about \\$1,410B over 2027-2036 (Tax Foundation, Options for Reforming America's Tax Code 3.0, Option 49)."
        ),
        "is_tcja": False,
        "is_corporate": True,
        "corporate_type": "biden_28",
    },
    "🏢 Cut the Corporate Rate to 15% ($1.10T)": {
        "rate_change": 0.0,
        "threshold": 0,
        # The rate alone since 2026-12-12: P.L. 119-21 already made full
        # expensing permanent, so there is no bonus depreciation left to extend.
        "description": (
            "Cut the federal corporate income tax rate from 21% to 15% for every company, with no other change. Companies can already write off new equipment in full under the July 2025 law, so that is not part of the score. Published estimate: costs about \\$1,105B over 2027-2036 (Tax Foundation, Options for Reforming America's Tax Code 3.0, Option 48)."
        ),
        "is_tcja": False,
        "is_corporate": True,
        "corporate_type": "trump_15",
    },
    "End 100% Bonus Depreciation": {
        "is_bonus_depreciation": True,
        "description": (
            "Businesses could no longer deduct the full price of new equipment and software in "
            "the year they buy it. A business would deduct the price of new equipment over the "
            "years that the tax law sets: three for software, five for a computer or a truck and "
            "seven for office furniture. The full deduction in the first year is called bonus "
            "depreciation, and the July 2025 law made it permanent. It would end for what is put "
            "into use after December 31, 2026. What a business already uses would keep it. Most of "
            "the money comes in the first years, because the deductions only move to later ones. "
            "The separate write-offs for small businesses, research and new factories would stay."
        ),
        "is_tcja": False,
        "ui_category": "Corporate",
    },
    # S. 4796 of the 119th Congress, read from the bill's text:
    # https://www.democrats.senate.gov/imo/media/doc/stock_buyback_accountability_act.pdf
    "4% Tax on Stock Buybacks": {
        "is_buyback_tax": True,
        "description": (
            "Companies listed on a stock exchange would pay a tax of 4% on what they spend on "
            "buying back their own shares, in place of today's 1%. The 1% began in 2023. Shares "
            "that a company issues in the same year are taken off first. The higher rate would "
            "apply to buybacks from January 1, 2027. A company pays the tax for one year in the "
            "spring of the next, so this money starts to come in fiscal year 2028. Companies would "
            "pay out more in dividends instead, and the income tax on those starts in 2027. The bill also "
            "says that shares given to top executives, and to others who are paid more than "
            "\\$1 million a year, no longer come off. That part is not in the score."
        ),
        "is_tcja": False,
        "ui_category": "Corporate",
    },
    "👶 Restore the 2021 Child Tax Credit ($553B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Bring back the 2021 child tax credit for good: \\$3,600 a year for each child under 6 and \\$3,000 for each child aged 6 to 17, paid in full to families that owe little or no tax, and not indexed to prices. The score is the change from today's credit, which is \\$2,200 a child in 2026 and rises with prices. Published estimate: \\$553B over 2027-2036 (Tax Foundation, December 2026), which leaves out 17-year-olds and counts families without a Social Security number."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_credit": True,
        "credit_type": "biden_ctc_2021",
    },
    # H.R. 2763 and S. 1393 of the 119th Congress, read from the bill's text:
    # https://www.govinfo.gov/content/pkg/BILLS-119hr2763ih/html/BILLS-119hr2763ih.htm
    # The amounts for 2026 follow from its rule for prices and CBO's CPI-U.
    "American Family Act (Monthly Child Credit)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "A child credit paid every month in place of today's child tax credit. The bill "
            "sets \\$300 a month for each child aged 6 to 17, \\$360 for a child under 6 and "
            "\\$2,400 for the month of birth, and raises them with prices. In 2026 that makes "
            "\\$310, \\$372 and \\$2,480. All of it would be paid out, whatever the parents "
            "earn. It would shrink to \\$2,000 a year for each child for couples with incomes "
            "above \\$170,000 and single parents above \\$127,500, and then to nothing for "
            "incomes above \\$400,000 and \\$300,000. Today's credit is \\$2,200 a child in "
            "2026, and families that owe little tax get only part of it. It also needs a "
            "Social Security number for the child and for one parent. The bill asks for none."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_credit": True,
        "credit_type": "american_family_act",
    },
    "👶 CTC Extension": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Keep the 2017 law's child tax credit of up to \\$2,000 a child after "
            "2025, when it was due to fall to \\$1,000. Published estimate: \\$693B "
            "over FY2025-2034 (Tax Policy Center, May 2025). Neither figure includes "
            "the \\$500 credit for other dependents."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_credit": True,
        "credit_type": "ctc_extension",
    },
    "💼 Expand the Childless EITC ($143B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Bring back the larger 2021 earned income tax credit for workers without children, with its amounts raised for prices since then. The most a worker could get would be about \\$1,880 in 2027, against \\$685 under today's law, and most workers aged 19 or over could claim it, where today's credit covers ages 25 to 64. The score is the change from today's credit. Published estimate: \\$143B over 2027-2036 (Tax Foundation, December 2026)."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_credit": True,
        "credit_type": "childless_2021",
    },
    "🏠 Estate Tax: Extend TCJA (CBO: $167B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Keep the 2017 tax law's higher estate tax exemption, about \\$14 million a person, after "
            "2025, when it was due to fall by about half. Published estimate: costs \\$167B over "
            "FY2025-2034 (CBO, as printed in CRS report R48286)."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_credit": False,
        "is_estate": True,
        "estate_type": "extend_tcja",
    },
    "🏠 Lower the Estate Exemption to $3.5M (-$430B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            f"Lower the estate tax exemption to \\$3.5M a person, from \\$15M in 2026, and raise the tax rate from 40% to 45%, starting with deaths in {live_first_year()}. The closest published score is JCT's estimate that a broader 2021 bill, called \"For the 99.5 Percent Act,\" would raise \\$430B over FY2021-2031. That bill had rates up to 65%, and it was measured against a law in which the exemption was due to halve in 2026."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_credit": False,
        "is_estate": True,
        "estate_type": "biden_reform",
    },
    "🏠 Eliminate Estate Tax ($407B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            f"End the federal estate and gift taxes, starting with deaths and gifts in {live_first_year()}. Published estimate: \\$407B over 2027-2036 (Tax Foundation, Options 3.0, Option 83)."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_credit": False,
        "is_estate": True,
        "estate_type": "eliminate",
    },
    "💰 SS Cap to 90% (CBO: -$728B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Raise the cap on wages subject to the Social Security payroll tax until it covers 90% of all earnings: about \\$334K in 2026, up from \\$184,500. Published estimate: \\$728B over FY2025-2034 (CBO, Options for Reducing the Deficit: 2025 to 2034, Option 62 alternative 1). This calculator prices it from the pay above the cap in CBO's projection. On CBO's own window and baseline, it comes out about 31% higher."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_payroll": True,
        "payroll_type": "cap_90",
    },
    "💰 SS Donut Hole $250K (-$1.43T)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Apply the Social Security payroll tax to pay above \\$250,000 as well. Pay between today's maximum, \\$184,500 in 2026, and \\$250,000 stays untaxed. This gap, the donut hole, closes over time, because the maximum rises with wages and the \\$250,000 does not. Published estimate: \\$1,427B over FY2025-2034 (CBO, Options for Reducing the Deficit: 2025 to 2034, Option 62 alternative 2). This calculator prices it from the pay above the cap in CBO's projection. On CBO's own window and baseline, it comes out about 9% higher."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_payroll": True,
        "payroll_type": "donut_250k",
    },
    "💰 Eliminate SS Cap (-$1.89T)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Apply the Social Security payroll tax to all wages by removing the cap, with no added benefits for the newly taxed pay. Published estimate: \\$1,893B over FY2027-2036 (CBO, Options for Reducing the Deficit: 2027 to 2036, Option 49). This calculator prices it from the pay above the cap in CBO's projection. On CBO's own window and baseline, it comes out about 10% higher."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_payroll": True,
        "payroll_type": "eliminate_cap",
    },
    "💰 Social Security COLA on the Chained CPI (-$204B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Compute Social Security's yearly cost-of-living adjustment with a chained CPI from December 2027. It runs about 0.3 points a year below today's index. Published estimate: \\$204B over FY2025-2034, starting January 2026 (CBO Option 27, Social Security line)."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_payroll": True,
        "payroll_type": "chained_cpi",
    },
    "💰 Cover New State and Local Workers (-$149B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Bring state and local government workers hired from 2027 into Social Security. Published estimate: \\$149B over FY2025-2034, starting January 2025 (CBO Option 63)."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_payroll": True,
        "payroll_type": "cover_state_local",
    },
    "💰 Raise the Payroll Tax Rate to 13.4% by 2037": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Raise the Social Security payroll tax rate from 12.4% to 13.4%, 0.1 point a year from 2028 through 2037, split between workers and employers."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_payroll": True,
        "payroll_type": "rate_13_4",
    },
    "💰 Raise the Full Retirement Age to 68": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Raise Social Security's full retirement age from 67 to 68, 2 months a year for people turning 62 in 2027 through 2032."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_payroll": True,
        "payroll_type": "retirement_age_68",
    },
    "💰 Expand NIIT (-$342B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "From 2027, charge the 3.8% net investment income tax on high earners' profits from S corporations and limited partnerships they work in. Today those profits pay neither that tax nor the extra Medicare tax on high wages. The calculator cannot tell which owners work in their business, so this page repeats CBO's estimate year by year. Published estimate: raises \\$342B over 2027-2036 (CBO, December 2026, Option 56)."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_payroll": True,
        "payroll_type": "expand_niit",
    },
    "⚖️ AMT: Extend TCJA Relief ($1.36T)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Keep the 2017 tax law's higher exemptions from the alternative minimum tax after 2025, "
            "when they were due to fall. In 2025 they were \\$88,100 for a single person and "
            "\\$137,000 for a couple. Published estimate: costs about \\$1.36T over FY2025-2034 (CBO, "
            "as printed in CRS report R48286)."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_amt": True,
        "amt_type": "extend_tcja",
    },
    "⚖️ Repeal Individual AMT ($271B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            f"End the individual alternative minimum tax from {live_first_year()}. The July 2025 law kept the tax and made its higher exemptions permanent, so CBO projects that it will bring in only \\$7B to \\$8B a year. Published estimate: \\$271B over 2027-2036 (Tax Foundation, Options 3.0, Option 38)."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_amt": True,
        "amt_type": "repeal_individual",
    },
    "⚖️ Repeal Corporate AMT (+$222B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Repeal the 15% minimum tax on large companies' book income, enacted in 2022. This page "
            "starts from what companies reported for 2023, the only year of the tax that the IRS has "
            "counted (\\$5.4B), and lets it grow with CBO's projection of their profits. The published "
            "estimates are much larger: \\$222.2B over FY2022-2031 from the Joint Committee on Taxation "
            "(JCT) when the tax was enacted (JCX-18-22), about \\$250B over 2025-2034 from the Treasury "
            "in 2024, and \\$361B over 2027-2036 from Tax Foundation (July 2026, Option 74)."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_amt": True,
        "amt_type": "repeal_corporate",
    },
    "🏥 Restore ACA Enhanced PTCs ($350B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Bring back the larger premium tax credits that were in force from 2021 through 2025 for "
            "people who buy health insurance on the Affordable Care Act marketplaces. CBO and JCT put "
            "restoring them for good at \\$350B over FY2026-2035 (pub. 61734, September 2025), and this "
            "page uses their amount for each year."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_ptc": True,
        "ptc_type": "extend_enhanced",
    },
    "🏥 Repeal ACA Premium Credits": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "End the tax credits that lower the price of health insurance on the Affordable Care Act "
            "marketplaces. CBO's February 2026 baseline projects 13.4 million people with subsidized "
            "marketplace coverage in 2026."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_ptc": True,
        "ptc_type": "repeal",
    },
    "📋 Limit the Employer Health Exclusion (-$826B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "From 2030, charge income tax on the part of job-based health coverage that costs more than \\$12,000 a year for one person or \\$29,100 for a family. CBO set those limits at the median premium for 2028, adjusted for prices to 2030, and they keep rising with prices. Payroll taxes do not change. The score is zero until 2030. Published estimate: raises \\$826B over 2027-2036 (CBO, December 2026, Option 41)."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_expenditure": True,
        "expenditure_type": "employer_health_limit",
    },
    "📋 Repeal SALT Cap ($916B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "End the cap on the state and local tax deduction. Today's law sets it at \\$40,400 for 2026, with less for incomes above \\$505,000, raises it 1% a year through 2029 and returns it to \\$10,000 in 2030. The score is measured against that law. Published estimate: costs \\$916B over 2027-2036 (Tax Foundation, July 2026)."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_expenditure": True,
        "expenditure_type": "repeal_salt_cap",
    },
    "📋 Keep the $40K SALT Cap After 2029": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": "Keep the higher cap on the state and local tax deduction after 2029, when it is due to drop back to \\$10,000. The July 2025 law raised the cap to \\$40,000 for 2025, rising 1% a year through 2029 and phased down above \\$500K of income. This keeps the cap, its phasedown and the 1% yearly rise. It costs nothing until 2030. No published score is on file.",
        "is_tcja": False,
        "is_corporate": False,
        "is_expenditure": True,
        "expenditure_type": "keep_raised_salt_cap",
    },
    "📋 Eliminate SALT Deduction (-$207B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "End the deduction for state and local taxes for people who itemize. Today's law caps it at \\$40,400 for 2026, with less for incomes above \\$505,000, raises the cap 1% a year through 2029 and returns it to \\$10,000 in 2030. The score is measured against that law. Businesses would still deduct the taxes they pay. Published estimate: raises \\$207B over 2027-2036 (Tax Foundation, July 2026)."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_expenditure": True,
        "expenditure_type": "eliminate_salt",
    },
    "📋 Eliminate Mortgage Deduction (-$368B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "End the deduction for interest on home mortgages. Today people who itemize can deduct the interest on up to \\$750,000 of the loans on their homes. The score is measured against today's law and counts homeowners who would sell other assets to pay down their mortgage. Published estimate: raises \\$368B over 2027-2036 (Tax Foundation, July 2026)."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_expenditure": True,
        "expenditure_type": "eliminate_mortgage",
    },
    "📋 Tax Gains at Death (-$758B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            f"Tax the gains on what people own when they die as if they had sold it, with no exemption. Today that gain is never taxed as income, because heirs start from the value at the date of death. This page starts the tax in {live_first_year()}. With an exemption of \\$1 million a person, the calculator's figure would be about \\$114B. Published estimate: raises \\$758B over 2027-2036 (CBO, December 2026, Option 47)."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "is_expenditure": True,
        "expenditure_type": "gains_at_death",
    },
    "📋 Cap Charitable Deduction": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": "Limit what a deducted dollar of gifts to charity may save in income tax to 28 cents. Today it saves people in the three highest tax brackets up to 35 cents. Gifts of people who take the standard deduction keep the small deduction they have.",
        "is_tcja": False,
        "is_corporate": False,
        "is_expenditure": True,
        "expenditure_type": "cap_charitable",
    },
    "📋 Keep No Tax on Tips After 2028 ($52B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": "Keep the deduction for up to \\$25,000 of qualified tips a year after 2028, when it is due to end. The July 2025 law created it for 2025 through 2028. CBO and JCT put the cost at \\$52B over FY2025-2034 (pub. 61466). This calculator starts from what filers claimed for 2025 (Treasury: more than 7.5 million returns, averaging more than \\$7,000) and works out the tax it saves them in each later year.",
        "is_tcja": False,
        "is_corporate": False,
        "is_expenditure": True,
        "expenditure_type": "keep_temporary_deduction",
        "deduction": "tips",
    },
    "📋 Keep No Tax on Overtime After 2028 ($137B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": "Keep the deduction for the premium part of overtime pay, up to \\$12,500 a year (\\$25,000 for couples), after 2028, when it is due to end. The July 2025 law created it for 2025 through 2028. CBO and JCT put the cost at \\$137B over FY2025-2034 (pub. 61466). This calculator starts from what filers claimed for 2025 (Treasury: more than 29 million returns, averaging more than \\$3,100) and works out the tax it saves them in each later year.",
        "is_tcja": False,
        "is_corporate": False,
        "is_expenditure": True,
        "expenditure_type": "keep_temporary_deduction",
        "deduction": "overtime",
    },
    "📋 Keep the Senior Deduction After 2028 ($129B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": "Keep the extra \\$6,000 deduction for people 65 and over after 2028, when it is due to end. The July 2025 law created it for 2025 through 2028, and it phases out above \\$75,000 of income (\\$150,000 for couples). CBO and JCT put the cost at \\$129B over FY2025-2034 (pub. 61466). This calculator works out what it saves each family with someone 65 or over in each year, and raises the total by 5% to match what filers claimed for 2025 (Treasury: more than 35 million returns, averaging more than \\$7,500).",
        "is_tcja": False,
        "is_corporate": False,
        "is_expenditure": True,
        "expenditure_type": "keep_temporary_deduction",
        "deduction": "senior",
    },
    "📋 Keep the Car-Loan Interest Deduction After 2028 ($66B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": "Keep the deduction for up to \\$10,000 a year of interest on loans for new US-assembled cars after 2028, when it is due to end. The July 2025 law created it for 2025 through 2028, for loans made after 2024. CBO and JCT put the cost at \\$66B over FY2025-2034 (pub. 61466). This calculator starts from what filers claimed for 2025 (Treasury: more than 1.4 million returns, averaging more than \\$1,800), adds the loans of each later year, and works out the tax it saves.",
        "is_tcja": False,
        "is_corporate": False,
        "is_expenditure": True,
        "expenditure_type": "keep_temporary_deduction",
        "deduction": "car_loan",
    },
    "Top Rate to 39.6% (Biden FY2025)": {
        "rate_change": 2.6,
        "threshold": 400000,
        "description": (
            "Raise the tax rate on taxable income above \\$400,000 by 2.6 points, which "
            "brings the top rate back to the 39.6% in force before the 2017 tax law. "
            "Treasury's budget proposals for fiscal 2025 put this at about \\$246B over "
            "2025-2034, measured against a law under which the top rate was due to "
            "return to 39.6% in 2026 anyway. The July 2025 law made 37% permanent, so "
            "the same change raises more today."
        ),
        "is_tcja": False,
        "is_corporate": False,
        "ui_category": "TCJA / Individual",
    },
    "Progressive Millionaire Tax": {
        "rate_change": 5.0,
        "threshold": 1000000,
        # No source document exists for this preset: it has no CBO_SCORE_MAP
        # entry, no scorecard row of any tier, and no published score of the
        # reform was found. The AGI-inclusive base is therefore a **design choice
        # of the preset**, by analogy with two published kinds of surtax that state
        # their base as total income above a threshold with no bracket schedule
        # named: TPC's surtax options on AGI and Treasury's Medicare surcharge on
        # wage and investment income. The description says so, so a reader is not
        # left to assume it was read off a source.
        "agi_inclusive_base": True,
        "description": (
            "A 5-point surtax on taxable income above \\$1 million, with capital gains "
            "and qualified dividends included. No official score of it was found, so "
            "the figure shown is this calculator's own estimate. Counting gains and "
            "dividends is a design choice made here, as in the site's other income "
            "surtaxes."
        ),
        "is_tcja": False,
    },
    "2-Point Rate Cut on Income Above $50K": {
        "rate_change": -2.0,
        "threshold": 50000,
        "description": (
            "Take 2 points off the income tax rate on taxable income above \\$50,000. "
            "Higher earners have more income above that line, so most of the cut goes "
            "to them."
        ),
        "is_tcja": False,
    },
    "Across-the-Board Rate Cut (5pp)": {
        "rate_change": -5.0,
        "threshold": 0,
        "description": (
            "Lower every ordinary income tax rate by 5 points, so that the 10% bracket "
            "becomes 5% and the top bracket 32%. The rates on long-term capital gains "
            "and qualified dividends stay as they are."
        ),
        "is_tcja": False,
    },
    "3-Point Surtax on Income Above $2M": {
        "rate_change": 3.0,
        "threshold": 2_000_000,
        # The design was made for the calculator, and no score of it was found. The
        # base follows TPC's *AGI Surtax Options* (T19-0037), whose surtaxes, each
        # of them 10 percent, are stated on AGI, and AGI includes realized capital
        # gains and qualified dividends. Scored on the ordinary base until
        # 2026-09-09.
        "agi_inclusive_base": True,
        # And the base is AGI itself, not taxable income. IRS SOI Table 1.1
        # publishes both columns by AGI size class, and until 2026-09-10 this
        # preset subtracted a $2,000,000 AGI floor from an average of TAXABLE
        # income, a unit mismatch worth 18.6% of the base here. The other two
        # presets declaring an AGI-inclusive base deliberately do NOT declare a
        # measure: Treasury's Medicare surcharge reaches "investment + wage
        # income", which is neither SOI column, and the millionaire surtax has no
        # source document to read one off. See planning/lanes/HSB_h2b_agi_column.md.
        "income_measure": "agi",
        "description": (
            "A 3-point surtax on adjusted gross income above \\$2 million, with capital "
            "gains and qualified dividends included. No official score of it was found, "
            "so the figure shown is this calculator's own estimate."
        ),
        "is_tcja": False,
        "ui_category": "Income Tax",
    },
    # S. 4306 and H.R. 8294 of the 119th Congress. The rate, the income it reaches,
    # the two thresholds and the first year are read from the bill's text:
    # https://www.govinfo.gov/content/pkg/BILLS-119s4306is/xml/BILLS-119s4306is.xml
    # ``rate_change`` and ``threshold`` repeat what the policy built in
    # ``fiscal_model/surtax.py`` holds, for code that reads a preset without building it.
    "Millionaires Surtax Act (10 Points)": {
        "is_income_surtax": True,
        "surtax_type": "millionaires_surtax_act",
        "rate_change": 10.0,
        "threshold": 1_000_000,
        "agi_inclusive_base": True,
        "income_measure": "agi",
        "description": (
            "A tax of 10% on adjusted gross income above \\$1 million, or above \\$2 "
            "million for couples who file together, on top of today's income tax. It "
            "would start in 2027 and reach capital gains and dividends as well as "
            "wages. The two amounts would stay the same every year."
        ),
        "is_tcja": False,
        "ui_category": "Income Tax",
    },
    # The two parts of S. 4083 and H.R. 7937 of the 119th Congress, each on its own page.
    # Read from the bill's text:
    # https://www.govinfo.gov/content/pkg/BILLS-119s4083is/html/BILLS-119s4083is.htm
    # ``planning/lanes/REVIEW_congress_exemption.md`` section 11 has the reason for two.
    "Working Americans' Tax Cut Act (Tax Cut Only)": {
        "is_income_tax_limit": True,
        "description": (
            "No income tax on the first \\$46,000 of income, or \\$92,000 for couples who "
            "file together and \\$64,400 for heads of household. Above that untaxed amount, the "
            "income tax before credits could not be more than 25.5% of the rest. The limit would "
            "end at \\$80,500, \\$161,000 and \\$112,700, where today's tax is about as high. "
            "It would start in 2026, and the amounts would rise with prices. "
            "This is one part of the bill. The other is a surtax on incomes above \\$1 million."
        ),
        "is_tcja": False,
        "ui_category": "Income Tax",
    },
    "Working Americans' Tax Cut Act (Surtax Only)": {
        "is_income_surtax": True,
        "surtax_type": "working_americans",
        "rate_change": 5.0,
        "threshold": 1_000_000,
        "agi_inclusive_base": True,
        "income_measure": "agi",
        "description": (
            "A tax on adjusted gross income on top of today's income tax: 5% above \\$1 "
            "million, 10% above \\$2 million and 12% above \\$5 million. For couples who "
            "file together the lines are \\$1.5 million, \\$3 million and \\$7.5 million. It "
            "would start in 2026 and reach capital gains and dividends as well as wages, "
            "and the amounts would rise with prices. This is one part of the bill. The "
            "other is a tax cut for people with low and middle incomes."
        ),
        "is_tcja": False,
        "ui_category": "Income Tax",
    },
    # S. 4042 of the 119th Congress, read from the bill's text:
    # https://www.govinfo.gov/content/pkg/BILLS-119s4042is/html/BILLS-119s4042is.htm
    "Keep Your Pay Act ($75,000 Standard Deduction)": {
        "is_keep_your_pay": True,
        "description": (
            "The standard deduction would be \\$37,500 for a single person, \\$75,000 for a "
            "couple and \\$56,250 for a head of household. For 2026 the standard deduction is "
            "\\$16,100, \\$32,200 and \\$24,150. A child credit of \\$300 a month for each child "
            "aged 6 to 17 and \\$360 for a child under 6 would replace today's. Families with no "
            "income would get all of it, and it would shrink at high incomes. Workers without "
            "children would get an earned income credit of up to \\$1,502 for 2026, against "
            "\\$664 under today's law, from age 19 and with no upper age limit. The two "
            "highest income tax rates would go from 35% to 41% and from 37% to 43%, which pays "
            "for a small part. It would start in 2026. The larger deduction and the higher "
            "rates would end after 2035."
        ),
        "is_tcja": False,
        "ui_category": "Income Tax",
    },
    "Top Rate to 45%": {
        "rate_change": 8.0,
        "threshold": 609_350,
        "description": (
            "Raise the tax rate on taxable income above \\$609,350 by 8 points, from "
            "37% to 45%. That is where the 37% bracket started for a single person in "
            "2024, and the calculator uses the same line for couples, whose bracket "
            "starts higher. No official score of it was found, so the figure shown is "
            "this calculator's own estimate."
        ),
        "is_tcja": False,
        "ui_category": "Income Tax",
    },
    "High-Earner Medicare Surcharge 2pp": {
        "rate_change": 2.0,
        "threshold": 400_000,
        # Treasury's FY2025 Green Book applies its own, smaller surcharge to
        # "investment + wage income" above $400K, so the base here reaches the
        # preferentially taxed income an ordinary-bracket rate does not. Scored on
        # the ordinary base until 2026-09-09.
        "agi_inclusive_base": True,
        "description": (
            "A 2-point Medicare surcharge on wage and investment income above "
            "\\$400,000, with capital gains and qualified dividends included. President "
            "Biden's budget for fiscal 2025 proposed a smaller increase of the same "
            "kind, 1.2 points."
        ),
        "is_tcja": False,
        "ui_category": "Income Tax",
    },
    # International Tax Presets
    "🌍 Tax Foreign Profits at the Full Rate (-$468B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "End the 40% deduction for the profits of American companies' foreign subsidiaries, and let companies credit all of the foreign tax on those profits, up from 90%. The profits would face the full 21% corporate rate before credits, up from 12.6%. The tax on them used to be called GILTI. Published estimate: raises about \\$468B over FY2027-2036 (CBO, Options for Reducing the Deficit: 2027 to 2036, Option 52)."
        ),
        "is_tcja": False,
        "is_international": True,
        "international_type": "foreign_profits_full_rate",
    },
    "🌍 End the FDII Export Deduction (-$167B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "End the 33.34% deduction for what American companies earn at home from foreign customers. That income would face the full 21% corporate rate, up from 14%. The deduction used to be called FDII. Published estimate: raises about \\$167B over 2027-2036 (Tax Foundation, Options for Reforming America's Tax Code 3.0, Option 64)."
        ),
        "is_tcja": False,
        "is_international": True,
        "international_type": "export_deduction_repeal",
    },
    "🌍 Pillar Two Adoption": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Adopt the 15% global minimum tax on large multinational companies that the OECD calls "
            "Pillar Two."
        ),
        "is_tcja": False,
        "is_international": True,
        "international_type": "pillar_two",
    },
    "🌍 Biden International Package (-$632B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "The foreign-income proposals in President Biden's budget for fiscal 2025, together: a "
            "21% minimum tax on the profits of foreign subsidiaries, worked out country by country; "
            "the end of the export deduction (FDII); and the undertaxed profits rule, which takes "
            "deductions away from companies whose group pays less than 15% in some country. "
            "Published estimate: raises about \\$632B over ten years (Treasury, FY2025 Green Book "
            "subtotal)."
        ),
        "is_tcja": False,
        "is_international": True,
        "international_type": "biden_full",
    },
    # IRS Enforcement Presets
    "🔍 IRS Funding in the 2022 Law (-$101B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "The \\$80B that the Inflation Reduction Act of 2022 gave the IRS, in the years CBO expected it to be spent. The score is the extra tax collected, less the money. Published estimate: lowers the deficit by about \\$101B over FY2022-2031, from \\$180B of extra tax and \\$80B of spending (CBO, September 2022)."
        ),
        "is_tcja": False,
        "is_enforcement": True,
        "enforcement_type": "ira",
    },
    "🔍 Restore IRS Funding": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Give the IRS \\$83.7B over FY2027-2032: \\$45.6B for enforcement, \\$25.4B for technology and operations, \\$9.6B for taxpayer services and \\$3.1B for modernization. These are the amounts in the Stop CHEATERS Act (S. 4298). The bill starts in fiscal 2026, which is over, so each amount is spent a year later here. The score is the extra tax collected, less the money. Published estimate: lowers the deficit by \\$100B to \\$200B over ten years (Committee for a Responsible Federal Budget, May 2026). Illustrative: that range is rough, and it rests on CBO's estimates of earlier bills, as this score rests on CBO's method."
        ),
        "is_tcja": False,
        "is_enforcement": True,
        "enforcement_type": "restored",
        "headline_surface": HEADLINE_SURFACE_ILLUSTRATIVE,
    },
    "🔍 Add $5B a Year for IRS Audits": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Give the IRS \\$5B more a year for enforcement from FY2027, on top of what CBO projects it will have. The score is the extra tax collected, less the money. It uses CBO's method, which assumes the IRS looks mainly at people with high incomes and at corporations. The figure shown is this calculator's own estimate. The closest published ones are CBO's from July 2020: \\$20B more over 2021-2030 would lower the deficit by \\$41B, and \\$40B more by \\$63B."
        ),
        "is_tcja": False,
        "is_enforcement": True,
        "enforcement_type": "high_income",
    },
    # Pharmaceutical Presets
    "💊 Expand Drug Negotiation": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Let Medicare choose 50 drugs a year for price negotiation instead of 20, starting with "
            "the prices for 2029, and drop the waiting period for newer drugs. No published score of "
            "this design is on file, so nothing here checks the calculator's figure. Illustrative: "
            "read it as a sketch, and don't quote it as an estimate."
        ),
        "is_tcja": False,
        "is_pharma": True,
        "pharma_type": "expand_negotiation",
        "headline_surface": HEADLINE_SURFACE_ILLUSTRATIVE,
    },
    "💊 Insulin Cap for Private Insurance ($7B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "A \\$35 a month cap on what people with private insurance pay for insulin, from January "
            "2028. Medicare has had its own \\$35 cap since 2023. A cap on what patients pay moves "
            "the cost to their insurers, so premiums rise and the government collects less tax. CBO "
            "scored a similar cap in 2022 at about \\$7B over ten years, and the calculator gets "
            "about a fifth of that on the same years. Illustrative: read the calculator's figure as a "
            "sketch, and don't quote it as an estimate."
        ),
        "is_tcja": False,
        "is_pharma": True,
        "pharma_type": "insulin_cap",
        "headline_surface": HEADLINE_SURFACE_ILLUSTRATIVE,
    },
    "💊 International Reference Pricing": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Cap what Medicare pays for brand-name drugs at 120% of the average price in other OECD "
            "countries. The score counts only what the cap would save beyond the negotiated prices "
            "that are already law. No published budget score of this design is on file, so nothing "
            "here checks the calculator's figure. Illustrative: read it as a sketch, and don't quote "
            "it as an estimate."
        ),
        "is_tcja": False,
        "is_pharma": True,
        "pharma_type": "reference_pricing",
        "headline_surface": HEADLINE_SURFACE_ILLUSTRATIVE,
    },
    "💊 Drug Negotiation and Insulin Package": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Medicare negotiates 50 drugs a year from 2029, and private insurance gets a \\$35 a "
            "month insulin cap from 2028. Medicare's own insulin cap and the discounts drug makers "
            "pay in Part D are already law, so they add nothing here. No published score of the two "
            "together is on file. Illustrative: read the calculator's figure as a sketch, and don't "
            "quote it as an estimate."
        ),
        "is_tcja": False,
        "is_pharma": True,
        "pharma_type": "comprehensive",
        "headline_surface": HEADLINE_SURFACE_ILLUSTRATIVE,
    },
    # Trade / Tariff Presets
    "🏭 End the Tariffs Added Since January 2025 ($1.43T)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Ends the tariffs added since January 2025 and goes back to the rates of "
            "2024. They fall on cars, trucks and parts, wood and furniture, steel, "
            "aluminum and copper, goods from 60 economies, and some goods from Brazil and "
            "Canada: about \\$1,713B of 2024 imports, with 14.7 points added on average. "
            "The tariffs on patented drugs, certain chips, polysilicon, drones and quartz "
            "are left out, and so is the end of the duty-free rule for small parcels. "
            "Published estimate: today's tariffs raise about \\$1.43T over 2026-2035, "
            "conventional, counting those on drugs, polysilicon, drones and quartz (Tax "
            "Foundation, November 2026)."
        ),
        "is_tcja": False,
        "is_trade": True,
        "trade_type": "end_since_2025",
    },
    "🏭 End the July 2026 Tariffs on 60 Economies ($572B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Ends the tariffs of 10% to 12.5% that began on July 24, 2026 on goods from "
            "60 economies, over their rules on goods made with forced labor (Section "
            "301). They reach about \\$970B of 2024 imports. Goods that pay a "
            "national-security tariff (Section 232), goods that enter under the trade "
            "agreement with Canada and Mexico, and a long list of other goods are exempt. "
            "Published estimate: they raise about \\$572B over 2026-2035, conventional "
            "(Tax Foundation, November 2026)."
        ),
        "is_tcja": False,
        "is_trade": True,
        "trade_type": "end_july_2026",
    },
    "🏭 End the Metals Tariffs Added Since 2025 ($311B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Takes the tariffs on steel, aluminum, copper and goods made of them back to "
            "what they were in 2024. Today the main metals pay 50%, most goods made of "
            "them 25%, and some machinery and other goods 15%, on about \\$299B of 2024 "
            "imports. The 2018 tariffs on steel (25%) and aluminum (10%) stay, with their "
            "exemptions. Published estimate: today's metals tariffs raise about \\$311B "
            "over 2026-2035, conventional (Tax Foundation, November 2026)."
        ),
        "is_tcja": False,
        "is_trade": True,
        "trade_type": "end_metals",
    },
    "🏭 End the Car, Truck and Parts Tariffs ($362B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Ends the 2025 tariffs on cars, trucks, buses and parts (Section 232), which "
            "reach about \\$408B of 2024 imports. The rate is 25%, with 15% in all for "
            "the European Union, Japan and South Korea, 10% in all for cars and car parts "
            "from the United Kingdom, and 10% for buses. Cars that qualify under the "
            "trade agreement with Canada and Mexico pay on their non-U.S. content, and "
            "parts that qualify do not pay. Published estimate: they raise about \\$362B "
            "over 2026-2035, conventional (Tax Foundation, November 2026)."
        ),
        "is_tcja": False,
        "is_trade": True,
        "trade_type": "end_vehicles",
    },
    "🏭 Raise Tariffs on All Imports by 2 Points (-$471B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Adds 2 percentage points to the tariff on every imported good from every "
            "country, on top of the tariffs in force. This is Option 63 in CBO's December "
            "2026 volume of options. Published estimate: raises about \\$471B over "
            "FY2027-2036, conventional (CBO)."
        ),
        "is_tcja": False,
        "is_trade": True,
        "trade_type": "all_imports_2_points",
    },
    "🏭 Trump Universal 10% Tariff (-$2.17T)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "A tariff of 10 percentage points on every imported good from every country, "
            "on top of 2024's rates. Published estimate: raises about \\$2.17T over "
            "2025-2034, conventional (Tax Foundation, April 2025)."
        ),
        "is_tcja": False,
        "is_trade": True,
        "trade_type": "universal_10",
    },
    "🏭 Trump 60% China Tariff (-$650B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Raises the tariff on every good from China to 60% in all, up from the 11% "
            "average duty collected in 2024, on about \\$425B of imports. CRFB's *Options "
            "to Raise Tariff Revenue* scores it at \\$650B over FY2026-2035, and notes "
            "savings would run about 15% lower on FY2025-2034."
        ),
        "is_tcja": False,
        "is_trade": True,
        "trade_type": "china_60",
    },
    "🏭 25% Auto Tariff (-$405B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "A 25% tariff on cars, light trucks and parts as announced in March 2025, "
            "before the agreements that lowered it for some countries. Cars that qualify "
            "under the trade agreement with Canada and Mexico pay on their non-U.S. "
            "content, and parts that qualify do not pay. Published estimates: about "
            "\\$405B over ten years, conventional (Tax Foundation, March 2025), and "
            "\\$600-650B over 2026-2035 (Yale Budget Lab, March 2025)."
        ),
        "is_tcja": False,
        "is_trade": True,
        "trade_type": "auto_25",
    },
    "🏭 25% Steel/Aluminum Tariff": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "A 25% tariff on steel, aluminum and goods made of them, as it began in March "
            "2025, on about \\$98B of 2024 imports. It ended the exemptions that had "
            "grown up since the tariffs of 2018 and raised the aluminum rate from 10%. "
            "Published estimate: raises about \\$124B over ten years, conventional (Tax "
            "Foundation, March 2025)."
        ),
        "is_tcja": False,
        "is_trade": True,
        "trade_type": "steel_25",
    },
    "🏭 Reciprocal Tariffs (-$1.5T)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "The country-by-country tariffs announced on April 2, 2025: 10% on most "
            "trading partners and up to 50% on the others, by the size of the U.S. trade "
            "deficit with each as a share of imports from it. They average 27% on about "
            "\\$1,573B of 2024 imports. Canada, Mexico and the goods listed in the "
            "order's Annex II are left out. Published conventional estimates of the "
            "announced schedule span \\$1.4-1.8T; the published figure shown is Tax "
            "Foundation's \\$1.5T."
        ),
        "is_tcja": False,
        "is_trade": True,
        "trade_type": "reciprocal",
    },
    # Climate / Energy Presets
    "🌱 Repeal IRA Clean Energy Credits (-$851B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "End all of the clean-energy tax credits in the Inflation Reduction Act of 2022 from "
            f"January {live_first_year()}, also for plants that already run. The amounts are what the Treasury's "
            "list of tax breaks of November 2024 says the credits cost, before the law of July "
            "2025 ended many of them. Published estimate: raises about \\$851B over FY2025-2034 "
            "(Tax Foundation, House Oversight testimony, May 2025)."
        ),
        "is_tcja": False,
        "is_climate": True,
        "climate_type": "repeal_ira",
    },
    "🌱 Carbon Tax \\$50/ton (-$1.88T)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "A tax of \\$50 per metric ton of carbon dioxide from burning fuel, rising 5% a year. "
            "The figure shown is this calculator's own estimate, before any payments to "
            "households or other use of the money. The closest published estimate is Tax "
            "Foundation's, from November 2019: it raises \\$1.88T over 2020-2029, an earlier "
            "decade."
        ),
        "is_tcja": False,
        "is_climate": True,
        "climate_type": "carbon_50",
    },
    "🌱 Carbon Tax \\$25/ton": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "A tax of \\$25 per metric ton of carbon dioxide from burning fuel, rising 5% a year. "
            "The figure shown is this calculator's own estimate, before any payments to "
            "households or other use of the money. The closest published estimate is CBO's "
            "Option 61 (December 2026): it raises \\$981B over 2027-2036, for a \\$25 tax that "
            "rises 5% a year plus inflation."
        ),
        "is_tcja": False,
        "is_climate": True,
        "climate_type": "carbon_25",
    },
    "🌱 End the Clean-Energy Credits That Are Left": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "From January 2027 nobody can earn one of the eight clean-energy tax credits that the "
            "law of July 2025 left open: for electricity by output or by investment, running "
            "nuclear plants, clean fuel, hydrogen, stored carbon, and what factories make or "
            "invest. Plants and factories that already run lose theirs too. The amounts are what "
            "the Treasury's list of tax breaks of December 2026 says the credits cost. No "
            "published score of this was found, so the figure shown is this calculator's own "
            "estimate."
        ),
        "is_tcja": False,
        "is_climate": True,
        "climate_type": "end_credits_left",
    },
    "🌱 Halve the Clean-Electricity Credits, End Two Others (-$124B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "From January 2027 the tax credits for clean electricity, by output and by investment, "
            "and for running nuclear plants are cut in half, and the ones for clean fuel and "
            "stored carbon end. Plants that already run are included. The amounts are what the "
            "Treasury's list of tax breaks of December 2026 says the credits cost. Published "
            "estimate: raises \\$123.7B over 2027-2036 (Tax Foundation, Options 3.0, Option 75, "
            "July 2026)."
        ),
        "is_tcja": False,
        "is_climate": True,
        "climate_type": "halve_credits_left",
    },
    "🌱 Repeal EV Credits (-$190B)": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "End the tax credits for new, used and commercial clean vehicles (secs. 30D, 25E and "
            f"45W) from January {live_first_year()}. The amounts are what the Treasury's list of tax breaks of "
            "November 2024 says the credits cost. Published estimate: JCT put ending them after "
            "September 2025 at about \\$190B over FY2025-2034 (JCX-35-25), in its score of the "
            "July 2025 law."
        ),
        "is_tcja": False,
        "is_climate": True,
        "climate_type": "repeal_ev",
    },
    "🌱 Extend IRA Credits Beyond 2032": {
        "rate_change": 0.0,
        "threshold": 0,
        "description": (
            "Keep the clean-energy tax credits in the Inflation Reduction Act of 2022 for five more "
            "years after 2032. That changes only the credits that run out after 2032: for "
            "vehicles, charging stations, homes, running nuclear plants and factories. No official "
            "score was found: the published figures cover the credits as enacted, or their repeal. "
            "The figure shown is this calculator's own estimate."
        ),
        "is_tcja": False,
        "is_climate": True,
        "climate_type": "extend_ira",
    },
}


# =============================================================================
# CATALOG SCHEMA - stable ids, exclusivity groups, and values tags
# =============================================================================
# Attached after the literal above so the label keys and their order stay
# exactly as written. Each entry gains:
#   preset_id         stable kebab-case slug, safe for share URLs
#   exclusive_groups  tuple of "pick at most one" group ids (may be empty)
#   exclusive_group   the first of those, or None (plan §5.3 names a singular
#                     field; the plural is authoritative)
#   subsumes          ids this bundle already contains
#   tags              {direction, progressivity, govt_size, base, generational}
#   tag_sources       per-tag provenance (engine / fallback / derived / override)
#
# See fiscal_model/preset_ids.py for the registry and helpers
# (resolve_preset, conflicting_selections, ...) and
# scripts/derive_policy_tags.py for how the tags are derived.
from fiscal_model.preset_ids import attach_catalog_metadata  # noqa: E402

#: The same preset dicts as PRESET_POLICIES, keyed by stable id.
PRESETS_BY_ID: dict[str, dict] = attach_catalog_metadata(PRESET_POLICIES)
