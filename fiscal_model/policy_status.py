"""
Curated legal status for preset policies ("date the law, not just the data").

Every preset models a policy question that was live on some date; several
have since been enacted, superseded, or partially overtaken by events —
most importantly the July 2025 budget-reconciliation law (H.R. 1, the
"One Big Beautiful Bill Act", P.L. 119-21), which extended the individual
TCJA provisions the flagship presets score as open questions.

The map below is hand-curated. Only presets whose status is known with
confidence carry an entry; everything else renders no chip rather than a
guessed one. Notes deliberately avoid provision-level figures that would
need re-verification — they say what happened and where the preset's score
stands relative to it, not the new law's parameters.

Statuses:
- ``proposed``      — put forward (bill, Green Book, campaign, options
                      analysis) but not enacted.
- ``enacted``       — became law substantially as modeled.
- ``superseded``    — the question the preset scores was overtaken by a
                      later law; the score is a pre-enactment reconstruction.
- ``partially``     — related measures were enacted or imposed, but not the
                      schedule the preset models.
- ``in_effect``     — a version of the policy is being applied now, by
                      executive action rather than by a law that enacted it.
- ``struck_down``   — a court ended the policy.

The five tariff presets carry one more field, ``scored_against``. The site's
other scores are changes from CBO's February 2026 baseline. A tariff score is a
change from the duties collected in 2024, and that baseline already counts
the tariffs imposed since then, so a tariff score is not new revenue on top of
today's tariffs. Surfaces print ``scored_against`` in place of the baseline's
name. The IRS funding preset carries it too, because its score starts from the
law before the 2022 act that provided the money.

What the tariff notes say was read on 23 December 2026 in:

- CRS R49481, *Active Presidential Tariff Actions in 2026: Fact Sheet*
  (8 October 2026): the Supreme Court's ruling of 20 February 2026 on the
  emergency-powers law (IEEPA), the end of the Section 122 tariff on 24 July
  2026, and the Section 301 tariffs on 60 economies that followed it.
- CBO publication 62704, *CBO's Updated Budgetary Projections of Tariffs as of
  July 31, 2026* (20 August 2026): refunds, and the size of the change since the
  February baseline.
- Wiley's tariff tracker (25 November 2026) and Holland & Knight on the 8 June
  2026 metals schedule: dates and rates of the Section 232 and Section 301
  tariffs in force.

The child credit, estate tax and AMT entries were checked the same day against the
text of the bills they name: H.R. 2763 (9 April 2025), H.R. 1301 (13 February
2025) and S. 4196 (March 2026). The IRS funding entry rests on the Treasury
Inspector General for Tax Administration's report 2026-IE-R014 (1 September
2026), and the clean-energy extension on JCT JCX-35-25, chapter 5, subchapter A.
The foreign-income entries were checked against H.R. 995 and S. 409 (February
2025), and the Pillar Two one against EY's report on the agreement of 5 January
2026 (EY Tax News 2026-0115). The corporate-rate entries rest on Treasury's revenue
proposals for fiscal 2025 (March 2024) and on NY1's report of the speech of
5 September 2024 to the Economic Club of New York.

The entry for the childless earned income credit was checked against the text of
S. 1372 and H.R. 2764 (9 April 2025); the entries for gains at death and the net
investment income tax against Treasury's revenue proposals for fiscal 2025 and
JCT JCX-46-21; and the employer health and $25 carbon tax entries against CBO's
*Options for Reducing the Deficit: 2027 to 2036* (10 December 2026). The tax on
high-cost employer plans was repealed by the Further Consolidated Appropriations
Act, 2020 (20 December 2019). The $50 carbon tax entry rests on Tax Foundation's
report of 6 November 2019.

The entry for the IRS funding bill was checked against the text of S. 4298 (Stop
CHEATERS Act, 15 April 2026) and Senator Warren's one-page summary of it. A bill that
has not passed lapses when the 119th Congress ends on 3 January 2027.
"""

from __future__ import annotations

from dataclasses import dataclass

STATUS_AS_OF = "2026-11-17"

#: When the tariff entries were last checked against the sources above.
TARIFF_STATUS_AS_OF = "2026-12-23"

#: When the child credit, estate tax, AMT, foreign-income, corporate-rate, IRS
#: funding, clean-energy extension, childless earned income credit, employer
#: health, gains-at-death, investment income tax and carbon tax entries were last
#: checked.
TODAYS_LAW_STATUS_AS_OF = "2026-12-23"

#: When the entry for the IRS funding bill was last checked.
IRS_FUNDING_STATUS_AS_OF = "2026-12-24"

#: What the five tariff scores are changes from, as a phrase that completes
#: "measured against ...".
TARIFF_LEVEL_SCORED_AGAINST = "the tariffs in place in 2024"

#: The same for the IRS funding score, which the July 2025 law did not change.
LAW_BEFORE_2022_ACT = "the law before the 2022 Inflation Reduction Act"

_OBBBA_NOTE = (
    "Individual TCJA provisions were extended by the July 2025 "
    "reconciliation law (H.R. 1, P.L. 119-21). This preset scores the "
    "extension against the law as it stood before that."
)

_GREEN_BOOK_NOTE = (
    "FY2025 Treasury Green Book proposal (Biden administration); "
    "not enacted."
)

_SS_OPTION_NOTE = (
    "Social Security solvency option from SSA/CBO options analyses; "
    "not enacted."
)


@dataclass(frozen=True)
class PolicyStatus:
    #: "proposed" | "enacted" | "superseded" | "partially" | "in_effect" | "struck_down"
    status: str
    note: str
    #: True when the preset's score is measured against law as it stood before
    #: P.L. 119-21, not against the current-law baseline the site names. Such a
    #: score answers the pre-2025 question, so surfaces must not label it with
    #: the current baseline, and Build's starting packages leave it out.
    pre_2025_law: bool = False
    #: What the score is a change from, when that is not the CBO baseline the
    #: site names: a phrase that completes "measured against ...". Empty for a
    #: score on the site's own baseline. A ``pre_2025_law`` entry fills it only
    #: when its score starts from a law older than the one before July 2025.
    scored_against: str = ""
    #: When this entry was last checked, if later than ``STATUS_AS_OF``.
    as_of: str = ""

    @property
    def label(self) -> str:
        return {
            "proposed": "Proposed — not enacted",
            "enacted": "Enacted",
            "superseded": "Superseded by later law",
            "partially": "Partly overtaken since proposed",
            "in_effect": "A version is already in effect",
            "struck_down": "Struck down by the Supreme Court",
        }.get(self.status, self.status)

    @property
    def icon(self) -> str:
        return {
            "proposed": "🔵",
            "enacted": "🟢",
            "superseded": "🟠",
            "partially": "🟡",
            "in_effect": "🟢",
            "struck_down": "🔴",
        }.get(self.status, "⚪")


def _tariff(status: str, note: str) -> PolicyStatus:
    """A tariff entry: dated on its own and measured against 2024's tariffs."""
    return PolicyStatus(
        status,
        note,
        scored_against=TARIFF_LEVEL_SCORED_AGAINST,
        as_of=TARIFF_STATUS_AS_OF,
    )


POLICY_STATUS_MAP: dict[str, PolicyStatus] = {
    # ── TCJA-extension family: overtaken by the July 2025 law ────────────
    "🏛️ TCJA Full Extension (CBO: $3.42T)": PolicyStatus("superseded", _OBBBA_NOTE, pre_2025_law=True),
    "🏛️ TCJA Extension (No SALT Cap)": PolicyStatus(
        "superseded",
        _OBBBA_NOTE + " The July 2025 law also modified the SALT cap, so the "
        "no-cap variant modeled here differs from what was enacted.",
        pre_2025_law=True,
    ),
    "🏛️ TCJA Rates Only": PolicyStatus("superseded", _OBBBA_NOTE, pre_2025_law=True),
    "🏠 Estate Tax: Extend TCJA (CBO: $167B)": PolicyStatus("superseded", _OBBBA_NOTE, pre_2025_law=True),
    "👶 CTC Extension": PolicyStatus("superseded", _OBBBA_NOTE, pre_2025_law=True),
    "⚖️ AMT: Extend TCJA Relief ($1.36T)": PolicyStatus("superseded", _OBBBA_NOTE, pre_2025_law=True),
    "📋 Repeal SALT Cap ($1.17T)": PolicyStatus(
        "partially",
        "The July 2025 reconciliation law (P.L. 119-21) raised the SALT cap "
        "to \\$40,000 in 2025, rising 1% a year through 2029 and reverting to "
        "\\$10,000 in 2030. This "
        "preset scores full repeal against that current-law path; the "
        "published figure in its label prices repeal of a permanent \\$10K cap.",
    ),
    "📋 Keep the $40K SALT Cap After 2029": PolicyStatus(
        "proposed",
        "Under P.L. 119-21 the raised cap reverts to \\$10,000 in 2030. "
        "Keeping it is a proposal; not enacted.",
    ),
    # ── Biden-administration FY2025 Green Book proposals ─────────────────
    "🏢 Raise the Corporate Rate to 28% (-$1.41T)": PolicyStatus(
        "proposed",
        "Proposed in President Biden's budgets, most recently the one for fiscal "
        "2025. The July 2025 law (P.L. 119-21) left the rate at 21%, and the score "
        "is measured against that.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "👶 Restore the 2021 Child Tax Credit ($553B)": PolicyStatus(
        "proposed",
        "Not enacted. The July 2025 law (P.L. 119-21) raised today's credit to "
        "\\$2,200 a child, made it permanent and indexed it to prices, and the score "
        "is measured against that. The closest bill, the American Family Act (H.R. "
        "2763, April 2025), would pay more: \\$4,320 for a child under 6 and \\$3,600 "
        "for an older one, rising with prices.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "💼 Expand the Childless EITC ($143B)": PolicyStatus(
        "proposed",
        "The American Rescue Plan Act expanded the credit this way for 2021 only. The "
        "score is measured against today's credit. A bill in Congress, the Tax Cut for "
        "Workers Act (S. 1372 and H.R. 2764, April 2025), would bring back the 2021 "
        "dollar amounts without the price increases since then.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "🏠 Lower the Estate Exemption to $3.5M (-$430B)": PolicyStatus(
        "proposed",
        "Not enacted. The July 2025 law (P.L. 119-21) went the other way: the exemption "
        "is \\$15M a person in 2026 and rises with prices, and the score is measured "
        "against that. The closest bill, S. 4196 (March 2026), has the same exemption and "
        "rate, a \\$1M gift-tax exemption, and would start with deaths and gifts after "
        "2026.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "🏠 Eliminate Estate Tax ($407B)": PolicyStatus(
        "proposed",
        "Not enacted. The July 2025 law (P.L. 119-21) kept the estate tax and raised its "
        "exemption to \\$15M a person from 2026, and the score is measured against that. "
        "The closest bill, the Death Tax Repeal Act (H.R. 1301, February 2025), would end "
        "the estate tax but keep a gift tax with a top rate of 35%.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "⚖️ Repeal Individual AMT ($271B)": PolicyStatus(
        "proposed",
        "Not enacted. The July 2025 law (P.L. 119-21) kept this tax and made its higher "
        "exemptions permanent, so few people pay it. The score is measured against that "
        "law.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "📋 Tax Gains at Death (-$758B)": PolicyStatus(
        "proposed",
        "President Biden's budget for fiscal 2025 proposed taxing gains at death with "
        "an exemption of \\$5 million a person. This score has no exemption, as in "
        "CBO's option of December 2026.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "💰 Expand NIIT (-$342B)": PolicyStatus(
        "proposed",
        "President Biden's budget for fiscal 2025 proposed a similar change for people "
        "with income above \\$400,000, and the House passed one in November 2021 as "
        "part of the Build Back Better bill (H.R. 5376).",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "🌍 Tax Foreign Profits at the Full Rate (-$468B)": PolicyStatus(
        "proposed",
        "Not enacted. The July 2025 law (P.L. 119-21) set this deduction at 40% from "
        "2026, where the earlier law would have cut it from 50% to 37.5%, and raised "
        "the share of foreign tax that can be credited from 80% to 90%. The score is "
        "measured against that. The closest bill, the No Tax Breaks for Outsourcing "
        "Act (H.R. 995 and S. 409, February 2025), would also end the deduction and "
        "credit all foreign tax, but it works out the tax country by country.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "🌍 End the FDII Export Deduction (-$167B)": PolicyStatus(
        "proposed",
        "Not enacted. The July 2025 law (P.L. 119-21) set this deduction at 33.34% from "
        "2026, where the earlier law would have cut it to 21.875%, and the score is "
        "measured against that. The No Tax Breaks for Outsourcing Act (H.R. 995 and "
        "S. 409, February 2025) would end it.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "🌍 Biden International Package (-$632B)": PolicyStatus(
        "proposed",
        f"{_GREEN_BOOK_NOTE} The July 2025 law (P.L. 119-21) has since changed the "
        "two deductions the package starts from, and the score is measured against "
        "the rules before it.",
        pre_2025_law=True,
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "🌍 Pillar Two Adoption": PolicyStatus(
        "proposed",
        "Not enacted. The score is measured against the law before July 2025, and the "
        "published estimates beside it are from June 2023. Since then the July 2025 "
        "law (P.L. 119-21) has rewritten the U.S. tax on foreign profits, and in "
        "January 2026 the countries in the agreement exempted American groups from "
        "its two cross-border taxes.",
        pre_2025_law=True,
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "Top Rate to 39.6% (Biden FY2025)": PolicyStatus(
        "proposed",
        f"{_GREEN_BOOK_NOTE} The July 2025 law (P.L. 119-21) made the 37% top "
        "rate permanent instead.",
    ),
    # ── Enacted, then mostly taken back ──────────────────────────────────
    "🔍 IRS Funding in the 2022 Law (-$101B)": PolicyStatus(
        "partially",
        "Enacted in the Inflation Reduction Act of August 2022, and later laws took "
        "most of the money back. This score starts from the law before that act, so it "
        "is not new revenue on top of today's law.",
        pre_2025_law=True,
        scored_against=LAW_BEFORE_2022_ACT,
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "🔍 Restore IRS Funding": PolicyStatus(
        "proposed",
        "Not enacted. The Stop CHEATERS Act (S. 4298, April 2026) would give the IRS "
        "these amounts, starting a year earlier. The House version is H.R. 9736.",
        as_of=IRS_FUNDING_STATUS_AS_OF,
    ),
    # ── Deficit options and analytic designs ─────────────────────────────
    "📋 Limit the Employer Health Exclusion (-$826B)": PolicyStatus(
        "proposed",
        "CBO analyzes this limit in its December 2026 volume of options for reducing "
        "the deficit. The Affordable Care Act included a 40% tax on high-cost employer "
        "plans, which Congress repealed in December 2019 before it took effect.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "🌱 Carbon Tax \\$50/ton (-$1.88T)": PolicyStatus(
        "proposed",
        "A design that Tax Foundation analyzed in November 2019.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "🌱 Carbon Tax \\$25/ton": PolicyStatus(
        "proposed",
        "CBO has included a \\$25 carbon tax in its options for reducing the "
        "deficit, most recently in December 2026.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    # ── Campaign / legislative proposals ─────────────────────────────────
    "🏢 Cut the Corporate Rate to 15% ($1.10T)": PolicyStatus(
        "proposed",
        "In September 2024, Donald Trump proposed a 15% rate for companies that "
        "make their products in the United States. This score gives it to every "
        "company. The July 2025 law (P.L. 119-21) left the rate at 21%, and the "
        "score is measured against that.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "Warren Ultra-Millionaire Surtax": PolicyStatus(
        "proposed", "Senate proposal; not enacted."
    ),
    # ── Social Security solvency options ─────────────────────────────────
    "💰 SS Cap to 90% (CBO: -$728B)": PolicyStatus("proposed", _SS_OPTION_NOTE),
    "💰 SS Donut Hole $250K (-$1.43T)": PolicyStatus("proposed", _SS_OPTION_NOTE),
    "💰 Eliminate SS Cap (-$1.89T)": PolicyStatus("proposed", _SS_OPTION_NOTE),
    "💰 Social Security COLA on the Chained CPI (-$204B)": PolicyStatus("proposed", _SS_OPTION_NOTE),
    "💰 Cover New State and Local Workers (-$149B)": PolicyStatus("proposed", _SS_OPTION_NOTE),
    "💰 Raise the Payroll Tax Rate to 13.4% by 2037": PolicyStatus("proposed", _SS_OPTION_NOTE),
    "💰 Raise the Full Retirement Age to 68": PolicyStatus("proposed", _SS_OPTION_NOTE),
    # ── Tariffs: changed by executive order and by the Supreme Court ─────
    "🏭 Trump Universal 10% Tariff (-$2.17T)": _tariff(
        "partially",
        "No 10% tariff on all imports is in force. The 2025 tariffs that rested "
        "on emergency powers, which included one, were struck down by the "
        "Supreme Court on February 20, 2026, and the 10% tariff under Section "
        "122 that replaced them expired on July 24, 2026. Since then, tariffs "
        "of 10% or 12.5% under Section 301 have applied to goods from 60 "
        "economies, with exemptions. This score adds 10 points to the tariffs "
        "in place in 2024, so it is not revenue on top of today's tariffs.",
    ),
    "🏭 Trump 60% China Tariff (-$650B)": _tariff(
        "partially",
        "No 60% tariff on all Chinese goods is in force. The 2025 tariffs on "
        "China that rested on emergency powers were struck down by the Supreme "
        "Court on February 20, 2026. Chinese goods still pay the Section 301 "
        "tariffs first imposed in 2018 (7.5% or 25% on broad groups of goods) "
        "and, since July 24, 2026, another 12.5%, with exemptions. This score "
        "raises the rate to 60% from the 10.9% average duty collected in 2024, "
        "so part of it overlaps with the tariffs in force now.",
    ),
    "🏭 Reciprocal Tariffs (-$1.5T)": _tariff(
        "struck_down",
        "A changed version of the April 2025 schedule was in force until "
        "February 20, 2026, when the Supreme Court ruled that the "
        "emergency-powers law behind it does not authorize tariffs. Collection "
        "stopped on February 24, 2026, and CBO expects most of the money to go "
        "back to importers. This score shows what the April 2025 schedule would "
        "raise if it applied for all ten years, measured against the tariffs in "
        "place in 2024.",
    ),
    "🏭 25% Auto Tariff (-$386B)": _tariff(
        "in_effect",
        "A 25% tariff on imported cars and light trucks has applied since April "
        "3, 2025, and on parts since May 3, 2025, with lower rates for the "
        "United Kingdom, the European Union, Japan and South Korea. It rests on "
        "Section 232, so the Supreme Court's February 2026 ruling did not touch "
        "it. This score applies the full 25% to every country, measured against "
        "the tariffs in place in 2024, so much of this revenue is already being "
        "collected and is already in CBO's February 2026 baseline.",
    ),
    "🏭 25% Steel/Aluminum Tariff": _tariff(
        "in_effect",
        "A 25% rate with no country exemptions applied to steel and aluminum "
        "from March 12, 2025, and most products went to 50% in June 2025. The "
        "schedule in effect since June 8, 2026 charges 50% on the main steel "
        "and aluminum articles and 25% or less on many products made from them. "
        "These tariffs rest on Section 232, so the Supreme Court's February "
        "2026 ruling did not touch them. This score measures the first step, to "
        "25% from the average duty of about 4% collected in 2024, so this "
        "revenue is already being collected.",
    ),
    # ── IRA clean-energy credits: curtailed in part by the July 2025 law ─
    "🌱 Repeal IRA Clean Energy Credits (-$851B)": PolicyStatus(
        "partially",
        "The July 2025 reconciliation law curtailed several IRA "
        "clean-energy credits. This preset models full repeal as scored "
        "before that law.",
        pre_2025_law=True,
    ),
    "🌱 Repeal EV Credits (-$182B)": PolicyStatus(
        "superseded",
        "The July 2025 reconciliation law (P.L. 119-21) ended the clean-vehicle "
        "credits (secs. 30D and 45W) for vehicles acquired after 30 September "
        "2025; JCT's estimate of that law (JCX-35-25) is the published figure "
        "in this preset's label. This preset scores repeal against pre-2025 "
        "law, where the credits continue.",
        pre_2025_law=True,
    ),
    "🌱 Extend IRA Credits Beyond 2032": PolicyStatus(
        "partially",
        "Not enacted. The July 2025 law (P.L. 119-21) went the other way and ended or "
        "cut back most of these credits. This preset extends them as the 2022 law "
        "wrote them.",
        pre_2025_law=True,
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    # ── ACA premium credits ──────────────────────────────────────────────
    "🏥 Restore ACA Enhanced PTCs ($350B)": PolicyStatus(
        "proposed",
        "The enhanced credits from the 2021 and 2022 laws lapsed at the end "
        "of 2025. This preset scores restoring them from 2026; not enacted.",
    ),
    "🏥 Repeal ACA Premium Credits": PolicyStatus(
        "proposed", "Legislative proposal; not enacted."
    ),
}


def get_policy_status(preset_name: str | None) -> PolicyStatus | None:
    """Status for a preset, or None when no confident curation exists."""
    if not preset_name:
        return None
    return POLICY_STATUS_MAP.get(preset_name)


__all__ = [
    "IRS_FUNDING_STATUS_AS_OF",
    "LAW_BEFORE_2022_ACT",
    "POLICY_STATUS_MAP",
    "STATUS_AS_OF",
    "TARIFF_LEVEL_SCORED_AGAINST",
    "TARIFF_STATUS_AS_OF",
    "TODAYS_LAW_STATUS_AS_OF",
    "PolicyStatus",
    "get_policy_status",
]
