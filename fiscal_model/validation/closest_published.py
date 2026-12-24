"""What the site says where a row has no published score: why, and the closest figures.

One entry for every comparison row whose figure no document prints
(:mod:`.published_figures`). The policy's page prints these sentences and links where
other pages print a published score. Each amount is also in the row's source record
(:mod:`.benchmark_sources`), and ``tests/test_closest_published.py`` checks that.

A reason says what a search did not find. It never says that nobody has scored the
policy, because no search can show that.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ClosestFigure:
    """A figure somebody published for a policy near this one."""

    #: Who published it and when, such as ``"CBO, December 2026"``.
    source: str
    url: str
    #: What the figure is, over which years, and what sets it apart.
    text: str


@dataclass(frozen=True)
class NoPublishedScore:
    """What a page says in place of a published score."""

    reason: str
    closest: tuple[ClosestFigure, ...]


_ENTRIES: dict[str, NoPublishedScore] = {
    "repeal_ptc": NoPublishedScore(
        reason="I found no published score of ending the premium tax credits on their own.",
        closest=(
            ClosestFigure(
                source="CBO and JCT, February 2026",
                url="https://www.cbo.gov/system/files/2026-02/51298-2026-02-healthinsurance.pdf",
                text=(
                    "The credits are projected to cost $959B over FY2026-2035. A score of "
                    "ending them would also count the people who move to other subsidized "
                    "coverage."
                ),
            ),
            ClosestFigure(
                source="CBO, July 2017",
                url=(
                    "https://www.cbo.gov/system/files/115th-congress-2017-2018/costestimate/"
                    "52939-hr1628amendment.pdf"
                ),
                text=(
                    "A Senate bill that ended the credits from 2020, along with the Medicaid "
                    "expansion, would have cut their cost by $530B over FY2017-2026."
                ),
            ),
        ),
    ),
    "cap_charitable": NoPublishedScore(
        reason="I found no official score of a 28% limit on the charitable deduction alone.",
        closest=(
            ClosestFigure(
                source="Committee for a Responsible Federal Budget, December 2013",
                url="https://www.crfb.org/blogs/tax-break-down-charitable-deduction",
                text=(
                    "The same limit would raise $75B over 2014-2023. The committee calls its "
                    "scores rough estimates."
                ),
            ),
            ClosestFigure(
                source="Tax Foundation, July 2026",
                url="https://taxfoundation.org/wp-content/uploads/2026/07/Options3_book_7-22.pdf",
                text=(
                    "A 28% limit on all itemized deductions would raise $169.0B over "
                    "2027-2036, compared with today's limit."
                ),
            ),
            ClosestFigure(
                source="CBO, December 2016",
                url="https://www.cbo.gov/budget-options/2016/52254",
                text="A 28% limit on all itemized deductions would raise $171.5B over FY2017-2026.",
            ),
        ),
    ),
    "double_enforcement": NoPublishedScore(
        reason=(
            "I found no published score of this much extra enforcement money on top of the "
            "2022 law."
        ),
        closest=(
            ClosestFigure(
                source="President's FY2025 budget, March 2024",
                url="https://www.govinfo.gov/content/pkg/BUDGET-2025-BUD/pdf/BUDGET-2025-BUD-26.pdf",
                text=(
                    "More money for the IRS through 2034 would lower the deficit by $236.7B over "
                    "FY2025-2034, after the cost of the money."
                ),
            ),
            ClosestFigure(
                source="IRS budget request, March 2024",
                url="https://home.treasury.gov/system/files/266/02.-IRS-FY2025-CJ.pdf",
                text="The same plan is $104B of new money that would bring in $341B.",
            ),
            ClosestFigure(
                source="CBO, August 2022",
                url="https://www.cbo.gov/publication/58390",
                text=(
                    "The $79B in the 2022 law would bring in $180.4B of revenue over "
                    "FY2022-2031, before the cost of the money."
                ),
            ),
        ),
    ),
    "pillar_two_adoption": NoPublishedScore(
        reason=(
            "JCT published several estimates, and whether they raise or lose revenue depends "
            "on what other countries do."
        ),
        closest=(
            ClosestFigure(
                source="JCT, June 2023",
                url=(
                    "https://www.jct.gov/getattachment/07a143e4-277b-4344-b230-c499a9c16be3/"
                    "OECD-Pillar-Two-Report-June-2023.pdf"
                ),
                text=(
                    "Adopting the tax would raise $102.6B over FY2023-2033 if other countries "
                    "do not adopt it, and lose $56.5B if they do."
                ),
            ),
        ),
    ),
    "expand_drug_negotiation": NoPublishedScore(
        reason=(
            "I found no published score of expanding Medicare's negotiation to 50 drugs a year."
        ),
        closest=(
            ClosestFigure(
                source="President's FY2024 budget, March 2023",
                url="https://www.govinfo.gov/content/pkg/BUDGET-2024-BUD/pdf/BUDGET-2024-BUD-26.pdf",
                text=(
                    "Expanding the negotiation would save $160B over FY2024-2033. The budget does "
                    "not say how many drugs that covers."
                ),
            ),
            ClosestFigure(
                source="President's FY2025 budget, March 2024",
                url="https://www.govinfo.gov/content/pkg/BUDGET-2025-BUD/pdf/BUDGET-2025-BUD-26.pdf",
                text=(
                    "Expanding it together with rebates and cost caps for private insurance "
                    "would save $200B over FY2025-2034."
                ),
            ),
            ClosestFigure(
                source="CBO, September 2022",
                url="https://www.cbo.gov/system/files/2022-09/PL117-169_9-7-22.pdf",
                text="The 2022 law's own negotiation program would save $98.5B over FY2022-2031.",
            ),
        ),
    ),
    "international_reference_pricing": NoPublishedScore(
        reason=(
            "I found no published score of capping every Medicare drug price at 120% of "
            "prices abroad."
        ),
        closest=(
            ClosestFigure(
                source="CBO, December 2019",
                url="https://www.cbo.gov/publication/55936",
                text=(
                    "Before the 2022 law, a cap on selected drugs at 120% of the average "
                    "price in six countries would have saved about $456B over 2020-2029."
                ),
            ),
        ),
    ),
    "repeal_individual_amt": NoPublishedScore(
        reason=(
            "I found no published score of repeal over FY2026-2035 on the law before July 2025, "
            "when the larger exemption was due to end."
        ),
        closest=(
            ClosestFigure(
                source="Tax Foundation, June 2021",
                url="https://taxfoundation.org/eliminating-the-alternative-minimum-tax/",
                text="On that law, repeal would have cost $395.1B over 2022-2031.",
            ),
            ClosestFigure(
                source="JCT, November 2017",
                url="https://www.finance.senate.gov/imo/media/doc/11.9.17%20JCT.pdf",
                text=(
                    "On the law before the 2017 act, repeal as one part of a larger tax bill would "
                    "have cost $706.7B over FY2018-2027."
                ),
            ),
            ClosestFigure(
                source="Tax Foundation, July 2026",
                url=(
                    "https://taxfoundation.org/tax-reform-guide/option/"
                    "eliminate-the-individual-alternative-minimum-tax/"
                ),
                text="Against today's law, repeal would cost $271.1B over 2027-2036.",
            ),
        ),
    ),
    "cap_employer_health": NoPublishedScore(
        reason="I found no published score of a $50,000 limit.",
        closest=(
            ClosestFigure(
                source="CBO, December 2026",
                url="https://www.cbo.gov/budget-options/62988",
                text=(
                    "Limits of $12,000 for one person and $29,100 for a family would raise "
                    "$825.7B over FY2027-2036."
                ),
            ),
        ),
    ),
    "eliminate_step_up": NoPublishedScore(
        reason=(
            "I found no separate score of taxing gains at death with a $1 million exemption."
        ),
        closest=(
            ClosestFigure(
                source="CBO, December 2026",
                url="https://www.cbo.gov/budget-options/62994",
                text="Taxing them with no exemption would raise $757.5B over FY2027-2036.",
            ),
        ),
    ),
}


def no_published_score_for(row_id: str) -> NoPublishedScore | None:
    """Why the row has no published score, or ``None`` when its figure is published."""
    return _ENTRIES.get(row_id)


__all__ = ["ClosestFigure", "NoPublishedScore", "no_published_score_for"]
