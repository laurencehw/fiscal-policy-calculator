"""
Preset package definitions for the Policy Package Builder tab.

FINDING (2026-09-11, the label-figure lane, recorded and NOT acted on).
``official_total`` is a hand-kept sum of the members' ``CBO_SCORE_MAP``
``official_score``. **Seven of the twelve no longer agree with that sum**,
measured on this commit:

    Progressive Revenue Package     -4,750   vs   -3,473.8
    Biden Full International Package  -900   vs     -812.6
    TCJA + No SALT Cap                6,500   vs    5,700.0
    SS Solvency: Raise the Cap       -2,950   vs   -1,676.8
    Trump Trade Agenda               -2,500   vs   -2,821.1
    Carbon Tax + IRA Repeal            -917   vs   -2,551.0
    Drug Pricing + Enforcement         -700   vs     -680.4

Most of it is H9's provenance pass moving six targets underneath these sums.
The outlier is **Carbon Tax + IRA Repeal**, and it is a different defect: -917
is -1,700 + 783, i.e. it books repealing the IRA credits as *increasing* the
deficit by $783B. That sign error is the same one the 2026-09-11 lane took out
of the preset's label, and it was sitting here too.

Nothing is corrected, for two reasons. ``ui/tabs/package_builder.py`` is the
only reader of ``official_total`` and is dead code (Package Studio was folded
into Build's values panel), so no user sees these numbers; and rewriting twelve
list prices is a decision about figures, which a label lane may not take by
implication. The members themselves ARE live -- Build resolves each string --
so the strings are kept current.
"""

PRESET_POLICY_PACKAGES = {
    # === Deficit Reduction Packages ===
    "Biden FY2025 Tax Plan": {
        "description": "President Biden's proposed tax changes for high earners and corporations",
        "policies": [
            "🏢 Raise the Corporate Rate to 28% (-$1.41T)",
            "💰 Expand NIIT (JCT: -$250B)",
            "📋 Eliminate Step-Up Basis (-$500B)",
        ],
        "official_total": -2100,
        "source": "Treasury FY2025 Budget",
    },
    "Progressive Revenue Package": {
        "description": "Raise revenue from high earners and corporations",
        "policies": [
            "🏢 Raise the Corporate Rate to 28% (-$1.41T)",
            "💰 SS Donut Hole $250K (-$1.43T)",
            "📋 Eliminate Step-Up Basis (-$500B)",
            "📋 Cap Charitable Deduction (-$200B)",
        ],
        "official_total": -4750,
        "source": "Combined estimates",
    },
    "Biden Full International Package": {
        "description": "GILTI reform + FDII repeal + IRS enforcement",
        "policies": [
            "🌍 Biden International Package (-$632B)",
            "🔍 IRA Enforcement Funding (-$180B)",
        ],
        "official_total": -900,
        "source": "Treasury FY2025",
    },
    "Tax Expenditure Reform": {
        "description": "Limit major tax expenditures",
        "policies": [
            "📋 Cap Employer Health Exclusion (-$450B)",
            "📋 Cap Charitable Deduction (-$200B)",
            "📋 Eliminate Step-Up Basis (-$500B)",
        ],
        "official_total": -1150,
        "source": "JCT estimates",
    },

    # === TCJA Packages ===
    "TCJA Full Extension Package": {
        "description": "Extend the expiring individual and estate TCJA provisions",
        "policies": [
            "🏛️ TCJA Full Extension (CBO: $3.42T)",
        ],
        "official_total": 3423,
        "source": "CBO May 2024",
    },
    "TCJA + No SALT Cap": {
        "description": "Extend TCJA and repeal the $10K SALT deduction cap",
        "policies": [
            "🏛️ TCJA Extension (No SALT Cap)",
        ],
        "official_total": 5100,
        "source": "Committee for a Responsible Federal Budget, August 2024",
    },

    # === Social Security Reform Packages ===
    "SS Solvency: Raise the Cap": {
        "description": (
            "Address the Social Security shortfall by raising the taxable earnings cap. "
            "The 2026 Trustees project the combined trust funds to be depleted in 2034 "
            "(the retirement fund alone in 2032). The donut hole extends solvency to 2057 "
            "(SSA actuaries). The NIIT expansion is general revenue: it reduces the deficit "
            "but does not reach the Social Security trust funds."
        ),
        "policies": [
            "💰 SS Donut Hole $250K (-$1.43T)",
            "💰 Expand NIIT (JCT: -$250B)",
        ],
        "official_total": -2950,
        "source": "CBO/JCT estimates",
    },
    "SS Solvency: Eliminate the Cap": {
        "description": (
            "Eliminate the Social Security wage cap entirely — all earnings subject to SS tax. "
            "Closes more than half of the 75-year shortfall and delays depletion to 2058 "
            "if the newly taxed wages earn no benefit credit (SSA actuaries, 2026 Trustees basis)."
        ),
        "policies": [
            "💰 Eliminate SS Cap (-$1.89T)",
        ],
        "official_total": -1893,
        "source": "CBO estimate",
    },
    "SS Solvency: Moderate Reform": {
        "description": (
            "Raise the cap to cover 90% of wages (the original intent of the 1983 reforms). "
            "Closes about a fifth to a quarter of the 75-year shortfall, depending on whether "
            "the newly taxed wages earn benefit credit (SSA actuaries, 2026 Trustees basis)."
        ),
        "policies": [
            "💰 SS Cap to 90% (CBO: -$728B)",
        ],
        "official_total": -728,
        "source": "CBO estimate",
    },

    # === Trade Packages ===
    "Trump Trade Agenda": {
        "description": (
            "Universal 10% tariff + 60% China tariff. Raises significant revenue "
            "but increases consumer prices substantially."
        ),
        "policies": [
            "🏭 Trump Universal 10% Tariff (-$2.17T)",
            "🏭 Trump 60% China Tariff (-$650B)",
        ],
        "official_total": -2500,
        "source": "Tax Foundation / Yale Budget Lab",
    },

    # === Climate Packages ===
    "Carbon Tax + IRA Repeal": {
        "description": (
            "Replace IRA subsidies with a carbon tax. Revenue-positive and "
            "more economically efficient according to most economists."
        ),
        "policies": [
            "🌱 Carbon Tax \\$50/ton (-$1.7T)",
            "🌱 Repeal IRA Clean Energy Credits (-$851B)",
        ],
        "official_total": -917,
        "source": "CBO-style estimate",
    },

    # === Comprehensive Healthcare ===
    "Drug Pricing + Enforcement": {
        # H12: the only package containing a preset the illustrative demotion
        # covers. Saying so here is the whole edit -- the member string is left
        # exactly as it was, because Build resolves it.
        "description": (
            "Expand Medicare negotiation and boost IRS enforcement. "
            "Contains one **illustrative** policy (Expand Drug Negotiation): "
            "an unfitted reconstruction a long way from its published figure, "
            "so this package's total is not a validated score."
        ),
        "policies": [
            "💊 Expand Drug Negotiation (-$500B)",
            "🔍 IRA Enforcement Funding (-$180B)",
        ],
        "official_total": -700,
        "source": "CBO estimates",
    },
}
