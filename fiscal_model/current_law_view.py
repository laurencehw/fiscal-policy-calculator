"""
What the pre-2025-law presets score against current law.

A score is a difference from a baseline. The site's baseline is CBO's
February 2026 Outlook (publication 61882), which already contains the July
2025 reconciliation law, P.L. 119-21. Nine presets were built for the
2024-25 question, "what does extending or repealing this cost against the law
as it stood before July 2025?". Two more, Pillar Two and the Biden
international package, start from the rules on foreign profits that the July
2025 law replaced. A twelfth scores the 2022 IRS funding against the law before
it passed. Five more are tariffs of 2024 and 2025, measured against the tariffs
of 2024. All seventeen carry ``pre_2025_law=True`` in
``fiscal_model.policy_status``, and their stored scores answer the older
question.

This module gives each of them the answer on the site's own baseline, one of
three kinds:

- ``already_law``: the reform is in current law, so the increment is $0.
  Where the enacted version is more generous than the preset (the CTC at
  $2,200 indexed, the estate exemption at $15M, the SALT cap at $40,000
  through 2029), the $0 is the extension having happened. The preset's own,
  less generous design would raise revenue against current law; that
  difference is named, not scored.
- ``same_as``: the current-law answer is another preset's score exactly.
  "Extend TCJA without the SALT cap" against a baseline that already contains
  TCJA is "repeal the SALT cap", and ``salt-cap-repeal`` is scored on the
  current-law cap path (``SaltCapBaseline.CURRENT_LAW``, PR #161).
- ``not_computed``: the calculator has not scored the reform against current
  law. The page says what changed, from a published source, and
  ``already_ended_billions`` gives the size of any part that is already law.

No score is computed here. One amount is added up from the Treasury's newest list of tax
breaks: what the clean-energy credits still cost. Line references are to
JCT JCX-35-25, transcribed in
``data_files/validation/pl119_21_jct_line_items.csv``. The IRS funding figures
are the Treasury Inspector General for Tax Administration's (TIGTA). The January
2026 agreement on Pillar Two is read from EY's report of it.

Lane: ``planning/lanes/BET1_law_baseline_switch.md``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from fiscal_model.climate import TODAYS_LAW, cost_of_all
from fiscal_model.edition import LIVE_EDITION, edition_label, live_first_year
from fiscal_model.policy_status import POLICY_STATUS_MAP

CurrentLawKind = Literal["already_law", "same_as", "not_computed"]

_FIRST = live_first_year()
_CREDITS_LEFT = cost_of_all(range(_FIRST, _FIRST + 10), TODAYS_LAW)

JCX_35_25 = "JCT JCX-35-25 (1 July 2025)"
JCX_35_25_URL = "https://www.jct.gov/publications/2025/jcx-35-25/"
TIGTA_2026 = "TIGTA report 2026-IE-R014 (1 September 2026)"
TIGTA_2026_URL = (
    "https://www.tigta.gov/sites/default/files/reports/2026-09/2026ieR014fr.pdf"
)
EY_SIDE_BY_SIDE = "EY Tax News 2026-0115 (5 January 2026)"
EY_SIDE_BY_SIDE_URL = (
    "https://taxnews.ey.com/news/2026-0115-breaking-tax-news-oecd-releases-side-by-"
    "side-arrangement-exempting-us-multinationals-from-most-pillar-two-global-"
    "minimum-tax-rules"
)
CRS_TARIFFS = "CRS R49481 (8 October 2026)"
CRS_TARIFFS_URL = (
    "https://www.everycrsreport.com/files/"
    "2026-10-08_R49481_ab4c7edd9ff7686b08fe8599738ceea629983ebf.html"
)
TREASURY_FY2028 = "Treasury, Tax Expenditures, fiscal year 2028 (December 11, 2026)"
TREASURY_FY2028_URL = (
    "https://home.treasury.gov/system/files/131/Tax-Expenditures-FY2028.pdf"
)
GREEN_BOOK_FY2025 = "Treasury, FY2025 Green Book (March 2024)"
GREEN_BOOK_FY2025_URL = (
    "https://home.treasury.gov/system/files/131/General-Explanations-FY2025.pdf"
)


@dataclass(frozen=True)
class CurrentLawAnswer:
    """One pre-2025-law preset's answer on the current-law baseline."""

    kind: CurrentLawKind
    reason: str
    source: str
    url: str
    #: For ``already_law``: always 0.0. For ``same_as`` and ``not_computed``: None
    #: (``same_as`` reads the named preset's stored score; ``not_computed`` has none).
    billions: float | None = None
    #: For ``same_as``: the preset id whose stored conventional score is the answer.
    same_as: str | None = None
    #: For ``not_computed``: the published size of the part already in current law,
    #: in this app's sign convention (positive adds to the deficit).
    already_ended_billions: float | None = None
    #: A second document that the reason quotes, with its address.
    second_source: str | None = None
    second_url: str | None = None

    def to_export(self) -> dict[str, Any]:
        exported = {
            "kind": self.kind,
            "billions": self.billions,
            "same_as": self.same_as,
            "already_ended_billions": self.already_ended_billions,
            "reason": self.reason,
            "source": self.source,
            "url": self.url,
        }
        if self.second_source:
            exported |= {"second_source": self.second_source, "second_url": self.second_url}
        return exported


def _already(reason: str, source: str = JCX_35_25, url: str = JCX_35_25_URL) -> CurrentLawAnswer:
    return CurrentLawAnswer("already_law", reason, source, url, billions=0.0)


CURRENT_LAW_VIEW: dict[str, CurrentLawAnswer] = {
    "🏛️ TCJA Full Extension (CBO: $3.42T)": _already(
        "P.L. 119-21 made the individual TCJA provisions permanent (JCX-35-25 "
        "chapter 1, items 1-7), so they are in the baseline already. Current "
        "law is more generous than this proposal on two pieces: the child tax "
        "credit is $2,200 and indexed, and the SALT cap is $40,000 through "
        "2029 before returning to $10,000. The proposal's tighter versions "
        "would raise revenue against current law; that is not scored here."
    ),
    "🏛️ TCJA Rates Only": _already(
        "P.L. 119-21 made the TCJA rate schedule permanent (JCX-35-25 "
        "chapter 1, item 1)."
    ),
    "🏠 Estate Tax: Extend TCJA (CBO: $167B)": _already(
        "P.L. 119-21 set the estate and gift exemption at $15 million from "
        "2026, indexed (JCX-35-25 chapter 1, item 6). That is more generous "
        "than the TCJA exemption this proposal extends; going back to that "
        "level would raise revenue, which is not scored here."
    ),
    "👶 CTC Extension": _already(
        "P.L. 119-21 made the child tax credit permanent at $2,200, indexed "
        "(JCX-35-25 chapter 1, item 4). That is more generous than the $2,000 "
        "this proposal extends; cutting back to $2,000 would raise revenue, "
        "which is not scored here."
    ),
    "⚖️ AMT: Extend TCJA Relief ($1.36T)": _already(
        "P.L. 119-21 made the higher AMT exemptions permanent, with new "
        "phase-out thresholds (JCX-35-25 chapter 1, item 7)."
    ),
    "🌱 Repeal EV Credits (-$190B)": _already(
        "P.L. 119-21 ended the clean-vehicle credits (secs. 30D, 25E and 45W) for "
        "vehicles acquired after September 30, 2025 (JCX-35-25 chapter 5, "
        "items A.1 to A.3). There is nothing left to repeal."
    ),
    "🏛️ TCJA Extension (No SALT Cap)": CurrentLawAnswer(
        "same_as",
        "TCJA is already permanent, so on current law this proposal is a "
        "repeal of the SALT cap. Another page, Repeal SALT Cap, scores that "
        "against the current-law cap path: $40,000 rising 1% a year through "
        "2029, then $10,000 (P.L. 119-21 sec. 70120). The figure is that page's "
        "score.",
        f"This model, on CBO's {edition_label(LIVE_EDITION)} baseline",
        "/explore/salt-cap-repeal",
        same_as="salt-cap-repeal",
    ),
    "🌱 Repeal IRA Clean Energy Credits (-$851B)": CurrentLawAnswer(
        "not_computed",
        "P.L. 119-21 already ended or cut back many of these credits. JCT "
        "puts those terminations at $542.7 billion of revenue over "
        "FY2025-2034 (JCX-35-25 chapter 5, subchapter A). The Treasury's newest "
        "list of tax breaks, on the law of July 2026, says what the same credits "
        f"still cost: ${_CREDITS_LEFT:.0f} billion over FY{_FIRST}-{_FIRST + 9}. "
        "That is their cost. Another page, End the Clean-Energy Credits That Are Left, "
        "scores ending the eight that can still be earned, from January 2027.",
        JCX_35_25,
        JCX_35_25_URL,
        already_ended_billions=-542.653,
        second_source=TREASURY_FY2028,
        second_url=TREASURY_FY2028_URL,
    ),
    "🌱 Extend IRA Credits Beyond 2032": CurrentLawAnswer(
        "not_computed",
        "P.L. 119-21 ended the credits for vehicles and homes in 2025 and 2026, and "
        "cut back the ones for electricity and manufacturing (JCX-35-25 chapter "
        "5, subchapter A). Keeping them past 2032 would first mean bringing "
        "them back, and the calculator has not scored that.",
        JCX_35_25,
        JCX_35_25_URL,
    ),
    "🔍 IRS Funding in the 2022 Law (-$101B)": CurrentLawAnswer(
        "not_computed",
        "The 2022 law gave the IRS $79.4 billion. Four later laws took back "
        "$53.5 billion, including $41.8 billion meant for enforcement. On March "
        "31, 2026, the IRS had $85 million of enforcement money left to spend. "
        "A 2026 Senate bill would give the IRS $83.7 billion again, and "
        "Restore IRS Funding scores it.",
        TIGTA_2026,
        TIGTA_2026_URL,
    ),
    "🌍 Biden International Package (-$632B)": CurrentLawAnswer(
        "not_computed",
        "Two parts of the package have their own pages, scored against today's "
        "law: taxing foreign profits at the full rate and ending the FDII export "
        "deduction. The third part is a top-up tax on groups whose profits are "
        "taxed below 15% somewhere, called the undertaxed profits rule. It is "
        "not scored against today's law, so the package has no total here.",
        GREEN_BOOK_FY2025,
        GREEN_BOOK_FY2025_URL,
    ),
    "🏭 25% Auto Tariff (-$405B)": CurrentLawAnswer(
        "not_computed",
        "A 25% tariff on cars and parts has been in force since April and May 2025, "
        "with lower rates for the European Union, Japan, South Korea and the United "
        "Kingdom. The calculator has not scored what taking those lower rates away would "
        "add. End the Car, Truck and Parts Tariffs scores what is in force.",
        CRS_TARIFFS,
        CRS_TARIFFS_URL,
    ),
    "🏭 25% Steel/Aluminum Tariff": _already(
        "The tariffs on steel and aluminum went to 25% in March 2025, and the main "
        "metals now pay 50%. End the Metals Tariffs Added Since 2025 scores what is in "
        "force.",
        CRS_TARIFFS,
        CRS_TARIFFS_URL,
    ),
    "🏭 Trump Universal 10% Tariff (-$2.17T)": CurrentLawAnswer(
        "not_computed",
        "Tariffs of 10% to 12.5% on 60 economies and higher ones on metals and vehicles "
        "are already in force, and buyers have begun to change where they buy. Ten more "
        "points on top of them would raise less than this score. Raise Tariffs on All "
        "Imports by 2 Points scores a smaller increase on top of today's tariffs.",
        CRS_TARIFFS,
        CRS_TARIFFS_URL,
    ),
    "🏭 Trump 60% China Tariff (-$650B)": CurrentLawAnswer(
        "not_computed",
        "Chinese goods have paid another 12.5% on most products since July 2026, and "
        "metals, cars and parts pay more. The calculator has not scored what going to 60% "
        "would add to that.",
        CRS_TARIFFS,
        CRS_TARIFFS_URL,
    ),
    "🏭 Reciprocal Tariffs (-$1.5T)": CurrentLawAnswer(
        "not_computed",
        "The Supreme Court struck these tariffs down in February 2026. The tariffs on 60 "
        "economies that began in July 2026 now reach many of the same goods, and End the "
        "July 2026 Tariffs on 60 Economies scores them. The calculator has not scored what "
        "the April 2025 rates would add to today's.",
        CRS_TARIFFS,
        CRS_TARIFFS_URL,
    ),
    "🌍 Pillar Two Adoption": CurrentLawAnswer(
        "not_computed",
        "The published estimates beside this score are from June 2023. Since then "
        "P.L. 119-21 has rewritten the U.S. tax on foreign profits, and in January "
        "2026 the countries in the agreement exempted American groups from its two "
        "cross-border taxes. The calculator has not scored what adopting the rules "
        "would add today.",
        EY_SIDE_BY_SIDE,
        EY_SIDE_BY_SIDE_URL,
    ),
}


def current_law_answer(label: str | None) -> CurrentLawAnswer | None:
    """The current-law answer for a pre-2025-law preset, or None."""
    if not label:
        return None
    return CURRENT_LAW_VIEW.get(label)


def pre_2025_labels() -> set[str]:
    return {label for label, status in POLICY_STATUS_MAP.items() if status.pre_2025_law}


__all__ = [
    "CURRENT_LAW_VIEW",
    "CurrentLawAnswer",
    "CurrentLawKind",
    "current_law_answer",
    "pre_2025_labels",
]
