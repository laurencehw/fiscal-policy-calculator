"""
Curated legal status for preset policies ("date the law, not just the data").

Every preset models a policy question that was live on some date; several
have since been enacted, superseded, or partially overtaken by events —
most importantly the July 2025 budget-reconciliation law (H.R. 1, the
"One Big Beautiful Bill Act", P.L. 119-21), which extended the individual
TCJA provisions the flagship presets score as open questions.

The map below is hand-curated, and every proposal has an entry. A design made
for this calculator says so (``hypothetical``), because a page with no line about
its status reads as if somebody had proposed it. The chip already says "Proposed,
not enacted", so a note does not repeat it.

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
- ``hypothetical``  — made for this calculator: not a bill, a budget proposal
                      or an option that an agency or a think tank analyzed.
                      The note names the closest real proposal when I found one.

The five archived tariff presets carry one more field, ``scored_against``. The
site's other scores are changes from CBO's February 2026 baseline. A tariff score
is a change from the duties collected in 2024 on those five pages, and that
baseline already counts the tariffs imposed since then, so the score is not new
revenue on top of today's tariffs. Surfaces print ``scored_against`` in place of the
baseline's name. The IRS funding preset carries it too, because its score starts from the
law before the 2022 act that provided the money.

The five live tariff presets start from the tariffs in force, which are not the ones
that baseline counts. Their field ``starts_from`` names them. Their scores are changes
from today's law all the same, so surfaces print it beside the baseline's name, and the
scores count in a package like any other.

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

The entry for the Millionaires Surtax Act was checked against the text of S. 4306 and
govinfo's status records of S. 4306 and H.R. 8294 (read on 27 December 2026). Both
bills were sent to a committee on 15 April 2026 and neither record has a later step.
The two entries for the Working Americans' Tax Cut Act were checked the same way: S. 4083
was sent to a committee on 12 March 2026 and H.R. 7937 on 16 March.

On 25 December 2026 the last sixteen proposals got an entry, and the ones for the
premium credits, the 39.6% rate, the SALT cap after 2029 and the Social Security
options were read again. What they say was checked in:

- the texts of S. 796 (corporate minimum tax, 27 February 2025), S. 1836 (SMART
  Prices Act, May 2025), S. 4189 (INSULIN Act of 2026, with the Senate health
  committee's section summary), H.R. 7577 (tips, February 2026), H.R. 7550 (the
  deduction for seniors, February 2026), S. 4083 (Working Americans' Tax Cut Act,
  March 2026) and S. 4246 (Ultra-Millionaire Tax Act, March 2026, with its one-page
  summary);
- CBO publication 61466 (4 August 2025), which prices keeping the July 2025 law's
  temporary deductions;
- KFF on state and federal limits on insulin cost sharing, CMS on the GLOBE model
  (30 September 2026) and the Commonwealth Fund on H.R. 3 (April 2020);
- the American Hospital Association on the House vote of 8 January 2026 on
  H.R. 1834, and EY on the Senate vote of 26 July 2017;
- Treasury on the budget for fiscal 2017 (9 February 2016), and CRS IN12686 on the
  limit on itemized deductions from 2026.

On 27 December 2026 the tariff entries were read again, and five were added for the
tariffs in force. Checked in: CRS R49481 (8 October 2026) for the legal basis and the
dates, the proclamation of June 2026 on metals, Proclamation 11000 on furniture and
cabinets, EY on the Section 301 notice of July 2026, and the texts of S. 5390 (14
September 2026) and H.R. 1903 (6 March 2025). I found no bill that ends only the
tariffs of one of these pages. The sources are listed in
``planning/lanes/REVIEW_tariffs_in_force.md`` section 2.

On 26 December 2026 the four drug-price entries were read again, because their pages
moved onto today's law. They are worded to stay true after the bills they name lapse.
Checked in: the texts of S. 1836 and of S. 4189 as reported; AJMC and Medical Daily on
the health package Congress passed on 20 December 2026 (H.R. 11321), which left the
insulin bill out; CMS on the negotiated prices for 2028, on the manufacturer discounts
in Part D since January 2025 and on the GLOBE model; and KFF on insulin caps
(20 November 2026).

On 29 December 2026 the entries for ending the deductions for state and local taxes and for
mortgage interest were written with their pages. Checked in: Proskauer (27 January 2025) and
BDO (23 January 2025) on the options that the House Budget Committee had circulated that
month, and CRS IF13190 (23 March 2026) on the limit for home loans. I found no bill in the
119th Congress that ends either deduction alone.
"""

from __future__ import annotations

from dataclasses import dataclass

from fiscal_model.edition import LIVE_EDITION, edition_label, live_first_year

STATUS_AS_OF = "2026-11-17"

#: When the tariff entries were last checked against the sources above.
TARIFF_STATUS_AS_OF = "2026-12-27"

#: When the child credit, estate tax, AMT, foreign-income, corporate-rate, IRS
#: funding, clean-energy extension, childless earned income credit, employer
#: health, gains-at-death, investment income tax and carbon tax entries were last
#: checked.
TODAYS_LAW_STATUS_AS_OF = "2026-12-23"

#: When the entry for the IRS funding bill was last checked.
IRS_FUNDING_STATUS_AS_OF = "2026-12-24"

#: When the list was completed: the date of the last sixteen entries and of the ones
#: read again that day.
COMPLETE_LIST_STATUS_AS_OF = "2026-12-25"

#: When the four drug-price entries were last checked.
DRUG_STATUS_AS_OF = "2026-12-26"

#: The day the bills that the new Congress may take up again were read.
NEW_CONGRESS_STATUS_AS_OF = "2026-12-27"

#: The two live pages on the clean-energy credits.
CREDITS_LEFT_STATUS_AS_OF = "2027-01-02"

#: When the entries for ending two itemized deductions were written.
DEDUCTION_STATUS_AS_OF = "2026-12-29"

_WORKING_AMERICANS_BILL = (
    "Senator Chris Van Hollen introduced it on March 12, 2026, and Representative Don "
    "Beyer on March 16. It was sent to the tax committees and has had no vote."
)

#: What the five archived tariff scores are changes from, as a phrase that completes
#: "measured against ...". The live tariff pages start from the tariffs in force.
TARIFF_LEVEL_SCORED_AGAINST = "the tariffs in place in 2024"

#: What the five live tariff scores start from, as a phrase that completes "with ...".
#: The month is the one of ``data_files/trade/tariffs_in_force.csv``.
TARIFFS_IN_FORCE = "the tariffs in force in December 2026"

#: The same as TARIFF_LEVEL_SCORED_AGAINST for the IRS funding score, which the July 2025
#: law did not change.
LAW_BEFORE_2022_ACT = "the law before the 2022 Inflation Reduction Act"

_OBBBA_NOTE = (
    "The July 2025 law (H.R. 1, P.L. 119-21) extended what the 2017 tax law did for "
    "individuals and estates. This score is the extension measured against the law as "
    "it stood before that."
)

_GREEN_BOOK_NOTE = "Proposed in President Biden's budget for fiscal 2025."

#: CBO's *Options* volumes and the actuaries' provisions, matched in
#: ``social_security/options.py``.
_SS_CBO_OPTION_NOTE = (
    "CBO has analyzed this change in its options for reducing the deficit, and Social "
    "Security's actuaries in theirs for the program's finances."
)

_SS_ACTUARIES_OPTION_NOTE = (
    "Social Security's actuaries analyze this change among their options for the "
    "program's finances."
)

#: What the July 2025 law did with the deductions for tips, overtime, car loans and
#: people 65 and over.
_TEMPORARY_DEDUCTION_NOTE = (
    "The July 2025 law (P.L. 119-21) gives this deduction for 2025 through 2028, so "
    "keeping it would take another law."
)

_MADE_FOR_THE_CALCULATOR = "This design was made for the calculator."

#: How a note names a bill that has not become law. A bill lapses when its Congress
#: ends, so the years tell the reader whether it is still alive.
_THE_119TH = "of the 119th Congress (2025–2026)"

#: The bill closest to the two pages that end tariffs under Section 232.
_SECTION_232_BILL = (
    f"{_MADE_FOR_THE_CALCULATOR} The closest bill {_THE_119TH}, the Congressional Trade "
    "Authority Act (H.R. 1903), would end every Section 232 tariff of the nine years "
    "before it that Congress does not approve"
)


@dataclass(frozen=True)
class PolicyStatus:
    #: "proposed" | "enacted" | "superseded" | "partially" | "in_effect" | "struck_down"
    #: | "hypothetical"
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
    #: when its score starts from something other than the law before July 2025:
    #: an older law, or the tariffs of 2024.
    scored_against: str = ""
    #: What today's law is for this score, where the CBO baseline the site names
    #: still counts something older: a phrase that completes "with ...". Only the
    #: live tariff pages have one.
    starts_from: str = ""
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
            "hypothetical": "Hypothetical",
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
            "hypothetical": "🟣",
        }.get(self.status, "⚪")


def _tariff(status: str, note: str) -> PolicyStatus:
    """A tariff scored against the tariffs in force, dated on its own."""
    return PolicyStatus(status, note, starts_from=TARIFFS_IN_FORCE, as_of=TARIFF_STATUS_AS_OF)


def _archived_tariff(status: str, note: str) -> PolicyStatus:
    """A tariff from 2024 or 2025, measured against 2024's tariffs."""
    return PolicyStatus(
        status,
        note,
        pre_2025_law=True,
        scored_against=TARIFF_LEVEL_SCORED_AGAINST,
        as_of=TARIFF_STATUS_AS_OF,
    )


def _complete_list(status: str, note: str) -> PolicyStatus:
    """An entry written or read again on the day the list was completed."""
    return PolicyStatus(status, note, as_of=COMPLETE_LIST_STATUS_AS_OF)


def _drug_prices(status: str, note: str) -> PolicyStatus:
    """A drug-price entry, dated on its own."""
    return PolicyStatus(status, note, as_of=DRUG_STATUS_AS_OF)


POLICY_STATUS_MAP: dict[str, PolicyStatus] = {
    # ── TCJA-extension family: overtaken by the July 2025 law ────────────
    "🏛️ TCJA Full Extension (CBO: $3.42T)": PolicyStatus("superseded", _OBBBA_NOTE, pre_2025_law=True),
    "🏛️ TCJA Extension (No SALT Cap)": PolicyStatus(
        "superseded",
        f"{_OBBBA_NOTE} The law kept a cap on the deduction for state and local taxes "
        "(SALT), which this version lets lapse.",
        pre_2025_law=True,
    ),
    "🏛️ TCJA Rates Only": PolicyStatus("superseded", _OBBBA_NOTE, pre_2025_law=True),
    "🏠 Estate Tax: Extend TCJA (CBO: $167B)": PolicyStatus("superseded", _OBBBA_NOTE, pre_2025_law=True),
    "👶 CTC Extension": PolicyStatus("superseded", _OBBBA_NOTE, pre_2025_law=True),
    "⚖️ AMT: Extend TCJA Relief ($1.36T)": PolicyStatus("superseded", _OBBBA_NOTE, pre_2025_law=True),
    "📋 Repeal SALT Cap ($916B)": PolicyStatus(
        "partially",
        "The July 2025 law (P.L. 119-21) raised the cap to \\$40,000 for 2025, "
        "with 1% more each year through 2029, and returns it to \\$10,000 in "
        "2030. The score ends the cap against that law.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "📋 Keep the $40K SALT Cap After 2029": _complete_list(
        "proposed",
        "The July 2025 law (P.L. 119-21) returns the cap to \\$10,000 in 2030, so "
        "keeping the higher one would take another law.",
    ),
    "📋 Eliminate SALT Deduction (-$207B)": PolicyStatus(
        "proposed",
        "An end to this deduction was among the options that the House Budget Committee "
        "circulated in January 2025. The July 2025 law (P.L. 119-21) kept the deduction and "
        "raised its cap to \\$40,000 for 2025, with 1% more each year through 2029 and "
        "\\$10,000 from 2030. The score is measured against that.",
        as_of=DEDUCTION_STATUS_AS_OF,
    ),
    "📋 Eliminate Mortgage Deduction (-$368B)": PolicyStatus(
        "proposed",
        "An end to this deduction was among the options that the House Budget Committee "
        "circulated in January 2025. The July 2025 law (P.L. 119-21) kept the deduction and "
        "made its limit permanent: the interest on up to \\$750,000 of home loans. The score "
        "is measured against that.",
        as_of=DEDUCTION_STATUS_AS_OF,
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
        "The July 2025 law (P.L. 119-21) raised today's credit to "
        "\\$2,200 a child, made it permanent and indexed it to prices, and the score "
        f"is measured against that. The closest bill {_THE_119TH}, the American Family "
        "Act (H.R. 2763), has a page of its own. It would pay more: \\$4,320 for a child "
        "under 6 and \\$3,600 for an older one, rising with prices.",
        as_of=NEW_CONGRESS_STATUS_AS_OF,
    ),
    "American Family Act (Monthly Child Credit)": PolicyStatus(
        "proposed",
        f"A bill {_THE_119TH}, H.R. 2763 and S. 1393. Representative Rosa DeLauro and Senator "
        "Michael Bennet introduced it on April 9, 2025. It was sent to the tax committees and "
        "has had no vote. It would end today's child credit, which the July 2025 law (P.L. "
        "119-21) raised to \\$2,200 a child, and the score is measured against that.",
        as_of=NEW_CONGRESS_STATUS_AS_OF,
    ),
    "💼 Expand the Childless EITC ($143B)": PolicyStatus(
        "proposed",
        "The American Rescue Plan Act expanded the credit this way for 2021 only. The "
        f"score is measured against today's credit. A bill {_THE_119TH}, the Tax Cut "
        "for Workers Act (S. 1372 and H.R. 2764), would bring back the 2021 dollar "
        "amounts without the price increases since then.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "🏠 Lower the Estate Exemption to $3.5M (-$430B)": PolicyStatus(
        "proposed",
        "The July 2025 law (P.L. 119-21) went the other way: the exemption "
        "is \\$15M a person in 2026 and rises with prices, and the score is measured "
        f"against that. The closest bill {_THE_119TH}, S. 4196, has the same exemption "
        "and rate, a \\$1M gift-tax exemption, and would start with deaths and gifts "
        "after 2026.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "🏠 Eliminate Estate Tax ($407B)": PolicyStatus(
        "proposed",
        "The July 2025 law (P.L. 119-21) kept the estate tax and raised its "
        "exemption to \\$15M a person from 2026, and the score is measured against that. "
        f"The closest bill {_THE_119TH}, the Death Tax Repeal Act (H.R. 1301), would end "
        "the estate tax but keep a gift tax with a top rate of 35%.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "⚖️ Repeal Individual AMT ($271B)": PolicyStatus(
        "proposed",
        "The July 2025 law (P.L. 119-21) kept this tax and made its higher "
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
        "The July 2025 law (P.L. 119-21) set this deduction at 40% from "
        "2026, where the earlier law would have cut it from 50% to 37.5%, and raised "
        "the share of foreign tax that can be credited from 80% to 90%. The score is "
        f"measured against that. The closest bill {_THE_119TH}, the No Tax Breaks for "
        "Outsourcing Act (H.R. 995 and S. 409), would also end the deduction and "
        "credit all foreign tax, but it works out the tax country by country.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "🌍 End the FDII Export Deduction (-$167B)": PolicyStatus(
        "proposed",
        "The July 2025 law (P.L. 119-21) set this deduction at 33.34% from "
        "2026, where the earlier law would have cut it to 21.875%, and the score is "
        f"measured against that. A bill {_THE_119TH}, the No Tax Breaks for Outsourcing "
        "Act (H.R. 995 and S. 409), would end it.",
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
        "The score is measured against the law before July 2025, and the "
        "published estimates beside it are from June 2023. Since then the July 2025 "
        "law (P.L. 119-21) has rewritten the U.S. tax on foreign profits, and in "
        "January 2026 the countries in the agreement exempted American groups from "
        "its two cross-border taxes.",
        pre_2025_law=True,
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "Top Rate to 39.6% (Biden FY2025)": _complete_list(
        "proposed",
        f"{_GREEN_BOOK_NOTE} The July 2025 law (P.L. 119-21) made the 37% top "
        "rate permanent instead, and the score is measured against that.",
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
        f"A bill {_THE_119TH}, the Stop CHEATERS Act (S. 4298 and H.R. 9736), would "
        "give the IRS these amounts, starting a year earlier.",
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
    "🌱 End the Clean-Energy Credits That Are Left": PolicyStatus(
        "hypothetical",
        f"{_MADE_FOR_THE_CALCULATOR} The July 2025 law (P.L. 119-21) ended the tax breaks for "
        "clean vehicles, charging stations, homes and commercial buildings. It left these eight "
        "credits open, some of them only for plants whose building starts by a certain date.",
        as_of=CREDITS_LEFT_STATUS_AS_OF,
    ),
    "🌱 Halve the Clean-Electricity Credits, End Two Others (-$124B)": PolicyStatus(
        "proposed",
        "An option in Tax Foundation's guide to tax reform of July 2026 (Option 75).",
        as_of=CREDITS_LEFT_STATUS_AS_OF,
    ),
    # ── Campaign / legislative proposals ─────────────────────────────────
    "4% Tax on Stock Buybacks": PolicyStatus(
        "proposed",
        f"A bill {_THE_119TH}, S. 4796, the Stock Buyback Accountability Act. Senator Chuck "
        "Schumer introduced it on June 16, 2026. It was sent to the Senate Finance Committee "
        "and has had no vote. President Biden's budget for fiscal year 2025 proposed the same rate.",
        as_of=NEW_CONGRESS_STATUS_AS_OF,
    ),
    "End 100% Bonus Depreciation": PolicyStatus(
        "hypothetical",
        f"{_MADE_FOR_THE_CALCULATOR} Representative Richard Neal, who will chair the House Ways "
        "and Means Committee, said in December 2026 that the full write-off should be rescinded. "
        "No bill with terms was found by December 27, 2026.",
        as_of=NEW_CONGRESS_STATUS_AS_OF,
    ),
    "🏢 Cut the Corporate Rate to 15% ($1.10T)": PolicyStatus(
        "proposed",
        "In September 2024, Donald Trump proposed a 15% rate for companies that "
        "make their products in the United States. This score gives it to every "
        "company. The July 2025 law (P.L. 119-21) left the rate at 21%, and the "
        "score is measured against that.",
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    "3-Point Surtax on Income Above $2M": _complete_list(
        "hypothetical",
        f"{_MADE_FOR_THE_CALCULATOR} Until December 2026 this page carried Senator "
        "Warren's name, but the senator's Ultra-Millionaire Tax Act (S. 4246, March "
        "2026) is a yearly tax on net worth above \\$50 million.",
    ),
    "Millionaires Surtax Act (10 Points)": PolicyStatus(
        "proposed",
        f"A bill {_THE_119TH}, S. 4306 and H.R. 8294, introduced on April 15, 2026 by "
        "Senator Chris Van Hollen and Representative Don Beyer. It was sent to the tax "
        "committees and has had no vote.",
        as_of=NEW_CONGRESS_STATUS_AS_OF,
    ),
    "Working Americans' Tax Cut Act (Tax Cut Only)": PolicyStatus(
        "proposed",
        f"Section 2 of a bill {_THE_119TH}, S. 4083 and H.R. 7937. {_WORKING_AMERICANS_BILL}",
        as_of=NEW_CONGRESS_STATUS_AS_OF,
    ),
    "Working Americans' Tax Cut Act (Surtax Only)": PolicyStatus(
        "proposed",
        f"Section 3 of a bill {_THE_119TH}, S. 4083 and H.R. 7937. {_WORKING_AMERICANS_BILL}",
        as_of=NEW_CONGRESS_STATUS_AS_OF,
    ),
    "Keep Your Pay Act ($75,000 Standard Deduction)": PolicyStatus(
        "proposed",
        f"A bill {_THE_119TH}, S. 4042. Senator Cory Booker introduced it on March 10, "
        "2026. It was sent to the Senate Finance Committee and has had no vote. When "
        "announcing it the senator also spoke of higher taxes on companies. They are not in "
        "the bill, and the score leaves them out.",
        as_of=NEW_CONGRESS_STATUS_AS_OF,
    ),
    # ── Social Security solvency options ─────────────────────────────────
    "💰 SS Cap to 90% (CBO: -$728B)": _complete_list("proposed", _SS_CBO_OPTION_NOTE),
    "💰 SS Donut Hole $250K (-$1.43T)": _complete_list("proposed", _SS_CBO_OPTION_NOTE),
    "💰 Eliminate SS Cap (-$1.89T)": _complete_list("proposed", _SS_CBO_OPTION_NOTE),
    "💰 Social Security COLA on the Chained CPI (-$204B)": _complete_list(
        "proposed", _SS_CBO_OPTION_NOTE
    ),
    "💰 Cover New State and Local Workers (-$149B)": _complete_list(
        "proposed", _SS_CBO_OPTION_NOTE
    ),
    "💰 Raise the Payroll Tax Rate to 13.4% by 2037": _complete_list(
        "proposed", _SS_ACTUARIES_OPTION_NOTE
    ),
    "💰 Raise the Full Retirement Age to 68": _complete_list(
        "proposed", _SS_ACTUARIES_OPTION_NOTE
    ),
    # ── Tariffs: the ones in force, and one CBO option on top of them ────
    "🏭 End the Tariffs Added Since January 2025 ($1.43T)": _tariff(
        "hypothetical",
        f"{_MADE_FOR_THE_CALCULATOR} The tariffs were in force on December 27, 2026, and the score "
        "counts the increases already set for January 2027 and January 2028. They rest on "
        "Sections 232, 301 and 338 of three trade laws. The Supreme Court's ruling of "
        "February 2026 was about the emergency-powers law, so it did not touch them.",
    ),
    "🏭 End the July 2026 Tariffs on 60 Economies ($572B)": _tariff(
        "proposed",
        f"A bill {_THE_119TH}, the End Trump's Tariff Tax Act (S. 5390), would end these "
        "tariffs and the ones on Canada, and pay back what they collected. This score leaves "
        "out Canada and the repayment. The tariffs have been in force since July 24, 2026, "
        "under Section 301. They began the day a 10% tariff on most imports under Section 122 "
        "expired. That one had replaced the emergency tariffs of 2025, which the Supreme "
        "Court struck down in February 2026.",
    ),
    "🏭 End the Metals Tariffs Added Since 2025 ($311B)": _tariff(
        "hypothetical",
        f"{_SECTION_232_BILL}, the ones on metals from 2018 included. The "
        "tariffs that this page ends began on March 12, 2025. Most "
        "rates went to 50% in June 2025, and the list of goods was rewritten on April 6 and "
        "June 8, 2026. Two groups of goods go up to 25% at the end of 2027, which the "
        "score counts.",
    ),
    "🏭 End the Car, Truck and Parts Tariffs ($362B)": _tariff(
        "hypothetical",
        f"{_SECTION_232_BILL}, the ones on metals and wood included. The tariffs that this "
        "page ends have been in force on cars since April 3, 2025, on car "
        "parts since May 3, 2025, and on heavy trucks, buses and their parts since November "
        "1, 2025.",
    ),
    "🏭 Raise Tariffs on All Imports by 2 Points (-$471B)": _tariff(
        "proposed",
        "CBO analyzes this increase in its December 2026 volume of options for reducing "
        "the deficit. The score adds it to the tariffs in force.",
    ),
    # ── Tariffs of 2024 and 2025: changed by later orders and by the Supreme Court
    "🏭 Trump Universal 10% Tariff (-$2.17T)": _archived_tariff(
        "partially",
        "No 10% tariff on all imports is in force. The 2025 tariffs that rested "
        "on emergency powers, which included one, were struck down by the "
        "Supreme Court on February 20, 2026, and the 10% tariff under Section "
        "122 that replaced them expired on July 24, 2026. Since then, tariffs "
        "of 10% or 12.5% under Section 301 have applied to goods from 60 "
        "economies, with exemptions. This score adds 10 points to the tariffs "
        "in place in 2024, so it is not revenue on top of today's tariffs.",
    ),
    "🏭 Trump 60% China Tariff (-$650B)": _archived_tariff(
        "partially",
        "No 60% tariff on all Chinese goods is in force. The 2025 tariffs on "
        "China that rested on emergency powers were struck down by the Supreme "
        "Court on February 20, 2026. Chinese goods still pay the Section 301 "
        "tariffs first imposed in 2018 (7.5% or 25% on broad groups of goods) "
        "and, since July 24, 2026, another 12.5%, with exemptions. This score "
        "raises the rate to 60% from the 11% average duty collected in 2024, "
        "so part of it overlaps with the tariffs in force now.",
    ),
    "🏭 Reciprocal Tariffs (-$1.5T)": _archived_tariff(
        "struck_down",
        "A changed version of the April 2025 schedule was in force until "
        "February 20, 2026, when the Supreme Court ruled that the "
        "emergency-powers law behind it does not authorize tariffs. Collection "
        "stopped on February 24, 2026, and CBO expects most of the money to go "
        "back to importers. This score shows what the April 2025 schedule would "
        "raise if it applied for all ten years, measured against the tariffs in "
        "place in 2024.",
    ),
    "🏭 25% Auto Tariff (-$405B)": _archived_tariff(
        "in_effect",
        "A 25% tariff on imported cars and light trucks has applied since April "
        "3, 2025, and on parts since May 3, 2025, with lower rates for the "
        "United Kingdom, the European Union, Japan and South Korea. It rests on "
        "Section 232, so the Supreme Court's February 2026 ruling did not touch "
        "it. This score applies the full 25% to every country, measured against "
        "the tariffs in place in 2024, so much of this revenue is already being "
        f"collected and is already in CBO's {edition_label(LIVE_EDITION)} baseline.",
    ),
    "🏭 25% Steel/Aluminum Tariff": _archived_tariff(
        "in_effect",
        "A 25% rate with no country exemptions applied to steel and aluminum "
        "from March 12, 2025, and most products went to 50% in June 2025. The "
        "schedule in effect since June 8, 2026 charges 50% on the main steel "
        "and aluminum articles and 25% or less on many products made from them. "
        "These tariffs rest on Section 232, so the Supreme Court's February "
        "2026 ruling did not touch them. This score measures the first step, to "
        "25% from what the same goods paid in 2024, so this revenue is already "
        "being collected.",
    ),
    # ── IRA clean-energy credits: curtailed in part by the July 2025 law ─
    "🌱 Repeal IRA Clean Energy Credits (-$851B)": PolicyStatus(
        "partially",
        "The July 2025 law (P.L. 119-21) ended or cut back most of the clean-energy "
        "credits in the Inflation Reduction Act of 2022. This score is a full repeal, "
        "measured against the law before July 2025.",
        pre_2025_law=True,
    ),
    "🌱 Repeal EV Credits (-$190B)": PolicyStatus(
        "superseded",
        "The July 2025 law (P.L. 119-21) ended the credits for new, used and commercial "
        "clean vehicles acquired after September 30, 2025. The Joint Committee on Taxation "
        "estimated that this saves $190 billion over FY2025-2034 (JCX-35-25). "
        "This score measures the repeal against the law before July 2025, under which "
        "the credits continue.",
        pre_2025_law=True,
    ),
    "🌱 Extend IRA Credits Beyond 2032": PolicyStatus(
        "partially",
        "Not enacted. The July 2025 law (P.L. 119-21) went the other way and ended or "
        "cut back most of these credits. This score extends them as the 2022 law "
        "wrote them.",
        pre_2025_law=True,
        as_of=TODAYS_LAW_STATUS_AS_OF,
    ),
    # ── ACA premium credits ──────────────────────────────────────────────
    "🏥 Restore ACA Enhanced PTCs ($350B)": _complete_list(
        "proposed",
        "The enhanced credits of the 2021 and 2022 laws ended after 2025. In January "
        "2026 the House passed a bill to bring them back for three years (H.R. 1834), "
        "which has not become law. This page scores bringing them back for good, from "
        f"{live_first_year()}.",
    ),
    "🏥 Repeal ACA Premium Credits": _complete_list(
        "proposed",
        "In July 2017 the Senate voted down, 45 to 55, a delayed repeal of the "
        "Affordable Care Act, the law that created these credits.",
    ),
    # ── The July 2025 law's temporary deductions ─────────────────────────
    "📋 Keep No Tax on Tips After 2028 ($52B)": _complete_list(
        "proposed",
        f"{_TEMPORARY_DEDUCTION_NOTE} A bill {_THE_119TH}, the TIP Improvement Act "
        "(H.R. 7577), would remove the end date and double the limit for couples.",
    ),
    "📋 Keep No Tax on Overtime After 2028 ($137B)": _complete_list(
        "proposed",
        f"{_TEMPORARY_DEDUCTION_NOTE} CBO estimated the cost of that in August 2025.",
    ),
    "📋 Keep the Senior Deduction After 2028 ($129B)": _complete_list(
        "proposed",
        f"{_TEMPORARY_DEDUCTION_NOTE} A bill {_THE_119TH}, the Permanent Tax Relief for "
        "Seniors Act (H.R. 7550), would do that.",
    ),
    "📋 Keep the Car-Loan Interest Deduction After 2028 ($66B)": _complete_list(
        "proposed",
        f"{_TEMPORARY_DEDUCTION_NOTE} CBO estimated the cost of that in August 2025.",
    ),
    # ── Taxes that later law has partly overtaken, or left alone ─────────
    "⚖️ Repeal Corporate AMT (+$222B)": _complete_list(
        "proposed",
        f"A bill {_THE_119TH}, the Book Minimum Tax Repeal Act (S. 796), would end this "
        "tax, which the Inflation Reduction Act of 2022 created.",
    ),
    "📋 Cap Charitable Deduction": _complete_list(
        "partially",
        "President Obama's budgets, the last of them for fiscal 2017, proposed a 28% "
        "limit on all itemized deductions. From 2026 the July 2025 law (P.L. 119-21) "
        "limits what those deductions save people in the top bracket to 35 cents on the "
        "dollar, and this score starts from that.",
    ),
    # ── Drug prices ──────────────────────────────────────────────────────
    "💊 Expand Drug Negotiation": _drug_prices(
        "proposed",
        "The SMART Prices Act (S. 1836), introduced in May 2025, has Medicare negotiate "
        "50 drugs a year from 2028 and shortens the wait for newer drugs to three years. "
        "This page starts with the prices for 2029, because those for 2028 are already "
        "set, and it drops the wait altogether.",
    ),
    "💊 Insulin Cap for Private Insurance ($7B)": _drug_prices(
        "proposed",
        "The INSULIN Act of 2026 (S. 4189) has a cap like this one, at \\$35 a month or "
        "a quarter of the price after rebates, whichever is lower. The Senate health "
        "committee approved it in July 2026, and the health package Congress passed that "
        "December left it out. Medicare's own cap took effect in January 2023, under the "
        "Inflation Reduction Act of 2022.",
    ),
    "💊 International Reference Pricing": _drug_prices(
        "partially",
        "No limit like this is law. From January 2027 Medicare's GLOBE model ties "
        "rebates on some drugs given in doctors' offices to prices abroad, for about a "
        "quarter of the people in traditional Medicare. H.R. 3, which passed the House "
        "in December 2019, set the same 120% limit for selected drugs only.",
    ),
    "💊 Drug Negotiation and Insulin Package": _drug_prices(
        "hypothetical",
        "This package was put together for the calculator. It leaves out two things that "
        "are already law: Medicare's own insulin cap, since January 2023, and a 10% "
        "discount from the makers of brand-name drugs in Part D, since January 2025.",
    ),
    # ── Designs made for the calculator ──────────────────────────────────
    "Progressive Millionaire Tax": _complete_list(
        "hypothetical",
        f"{_MADE_FOR_THE_CALCULATOR} A similar surtax is in the Working Americans' Tax "
        "Cut Act (S. 4083, March 2026): 5% above \\$1M, 10% above \\$2M and 12% above "
        "\\$5M, with higher limits for couples.",
    ),
    "2-Point Rate Cut on Income Above $50K": _complete_list(
        "hypothetical", _MADE_FOR_THE_CALCULATOR
    ),
    "Across-the-Board Rate Cut (5pp)": _complete_list(
        "hypothetical",
        f"{_MADE_FOR_THE_CALCULATOR} It shows what a cut in every rate costs.",
    ),
    "Top Rate to 45%": _complete_list(
        "hypothetical",
        f"{_MADE_FOR_THE_CALCULATOR} The July 2025 law (P.L. 119-21) made the 37% top "
        "rate permanent, and the score is measured against that.",
    ),
    "High-Earner Medicare Surcharge 2pp": _complete_list(
        "hypothetical",
        f"{_MADE_FOR_THE_CALCULATOR} President Biden's budget for fiscal 2025 proposed "
        "a smaller increase of the same kind, 1.2 points above \\$400,000.",
    ),
    "🔍 Add $5B a Year for IRS Audits": _complete_list(
        "hypothetical",
        "This amount was chosen for the calculator. A bill to restore the IRS's money "
        "is scored on the Restore IRS Funding page.",
    ),
}


def get_policy_status(preset_name: str | None) -> PolicyStatus | None:
    """Status for a preset, or None for a custom run, which has none."""
    if not preset_name:
        return None
    return POLICY_STATUS_MAP.get(preset_name)


__all__ = [
    "COMPLETE_LIST_STATUS_AS_OF",
    "IRS_FUNDING_STATUS_AS_OF",
    "LAW_BEFORE_2022_ACT",
    "POLICY_STATUS_MAP",
    "STATUS_AS_OF",
    "TARIFFS_IN_FORCE",
    "TARIFF_LEVEL_SCORED_AGAINST",
    "TARIFF_STATUS_AS_OF",
    "TODAYS_LAW_STATUS_AS_OF",
    "PolicyStatus",
    "get_policy_status",
]
