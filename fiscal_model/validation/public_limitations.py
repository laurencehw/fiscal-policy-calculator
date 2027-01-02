"""Reader-facing limitations for each Explore preset page.

The scorecard's ``known_limitations`` are a validation ledger: they name code,
record how a row moved between waves and argue with superseded targets. Until
the 6 Dec 2026 outside review (finding 1.2) the preset pages printed them, so a
reader met Python identifiers, a "locked post-2026-05-02 regression protocol"
and, on a preset with no benchmark of its own, the caveats of three other
presets. This table is what a preset page shows instead: a few plain sentences
scoped to the policy on the page. The ledger is unchanged and stays the audit
trail; the Methods page and the repository link to it.

Rules for an entry, checked by ``tests/test_public_limitations.py``:

* every preset the site exports has one;
* no code identifiers, backticks, Markdown emphasis or file paths;
* no sentence about another preset's target;
* no movement history ("moved 12.0% to 9.2%"): a page states the model as it
  is, and ``/changes`` records how it moved.
"""

from __future__ import annotations

from fiscal_model.behavioral_weight import OTHER_ELASTICITY, TOP_BRACKET_ELASTICITY
from fiscal_model.climate import (
    JOINT_COMMITTEE_2027_TO_2030,
    OLDER_ELECTRICITY_CREDITS_2027_TO_2030,
    SMALLER_STEP,
    STILL_OPEN,
    TODAYS_LAW,
    beside_the_joint_committee,
    cost_in,
)
from fiscal_model.climate import LAST_YEAR as LAST_YEAR_OF_THE_CREDITS
from fiscal_model.edition import (
    COMPARISON_EDITION,
    LIVE_EDITION,
    edition_label,
    live_first_year,
)
from fiscal_model.pharma import (
    create_expand_drug_negotiation,
    current_law_negotiated_molecules,
)
from fiscal_model.ptc import baseline_credit_cost

_NUMBER_WORDS = dict(
    enumerate(["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"], start=1)
)


def _on(edition: str, text: str, otherwise: str = "") -> str:
    """``text`` while the site is on ``edition``, for a sentence true of no other."""
    return text if edition == LIVE_EDITION else otherwise


def _fewer_years_than_cbo(opening: str, starts: int, *, of: str) -> tuple[str, ...]:
    """A sentence for a change that starts late, when this page's ten years hold less
    of it than the ten in CBO's December 2026 options. Empty once they hold as much.
    """
    first, last = live_first_year(), live_first_year() + 9
    ours, cbos = last - max(starts, first) + 1, 2036 - starts + 1
    if ours == cbos:
        return ()
    return (
        f"{opening}, so this page's ten years, fiscal {first} to {last}, hold "
        f"{_NUMBER_WORDS[ours]} years of {of}. CBO's figure counts {_NUMBER_WORDS[cbos]}.",
    )


def _last_year() -> int:
    """Last of the ten fiscal years every page covers."""
    return live_first_year() + 9


def _on_the_older_law() -> str:
    """Where a page on the law before July 2025 starts, and what it does with later years."""
    start = (
        "The law before July 2025 is in none of CBO's projections after January 2025, so the "
        "score starts from that one."
    )
    last = _last_year()
    if last == 2035:
        return start
    years, plural = ("2036", "") if last == 2036 else (f"2036 to {last}", "s")
    return f"{start} For {years}, the year{plural} after it ends, I keep the growth of 2032 to 2035."


def _tax_foundation_years() -> str:
    """How the years of Tax Foundation's 2026 estimates compare with this page's."""
    apart = 2027 - live_first_year()
    if apart == 0:
        return "Tax Foundation's estimate covers the same years as this page, 2027 to 2036."
    years = "one year" if abs(apart) == 1 else f"{_NUMBER_WORDS[abs(apart)]} years"
    return (
        f"Tax Foundation's estimate covers 2027 to 2036, {years} "
        f"{'later' if apart > 0 else 'earlier'} than this page."
    )


def _on_those_years() -> str:
    """Opens a sentence with the comparison's figure, which stays on its own projection."""
    if LIVE_EDITION == COMPARISON_EDITION:
        return "On those years"
    return f"On those years and CBO's {edition_label(COMPARISON_EDITION)} projection"


def _negotiated_drugs() -> tuple[int, int]:
    """Drugs with a negotiated price in this page's last year: the law's, the expansion's."""
    expansion = create_expand_drug_negotiation()
    return (
        current_law_negotiated_molecules(_last_year()),
        expansion.negotiated_molecules(_last_year()),
    )


#: The elasticities in words, as ``fiscal_model.behavioral_weight`` has them.
_RESPONSE_OF_OTHER_INCOME = (
    f"with an elasticity of {TOP_BRACKET_ELASTICITY:.2f} for people in the top tax bracket "
    f"and {OTHER_ELASTICITY:.2f} for everybody else"
)
_ETI = (
    f"The income people report responds to the rate {_RESPONSE_OF_OTHER_INCOME}. The Joint "
    "Committee on Taxation measured a response that small at ordinary incomes. The score "
    "leaves out income that moves between the individual and the corporate tax, and "
    "responses that take several years to appear."
)
#: The two pages that cut ordinary rates for everybody they reach. The billions are held by
#: ``tests/test_receipts_timing.py``.
_MINIMUM_TAX = (
    "The alternative minimum tax takes back part of this cut, because more people owe it "
    "when their regular tax falls. Over the ten years that comes to ${billions}B. I work it "
    "out from IRS tables of returns by income, which show almost nobody who owes the tax "
    "today. CBO expects it from about 0.6 million people, so the true amount could be larger."
)
_CREDITS_AND_A_LOWER_TAX = (
    "Some credits only lower the income tax, so a family can lose part of them when its tax "
    "falls. The score leaves that out, which makes the cost too high. In the file of families "
    "behind \"Who pays\", the child credit loses {lost}. Other credits of this kind are not in "
    "the file."
)
_THRESHOLD = (
    "The threshold is on taxable income without capital gains and dividends. CBO "
    "projects how much of that income each tax bracket holds, and IRS returns of "
    "2023 say how it is spread inside a bracket. The model reads the threshold in "
    "2023 dollars and lets it rise with incomes, so the change reaches about the "
    "same share of people every year. A threshold fixed in dollars would reach "
    "more people each year, and the estimate would be larger."
)
#: ``tests/test_bt5_bracket_income_base.py`` scores the option again and checks the amounts.
_TOP_BRACKETS_IN_2026 = (
    "CBO's volume of December 2026 has two more points on the two highest brackets "
    "raising $353B over 2027 to 2036. The calculator has $447B for the same change, 26% "
    "more. For one more point in CBO's volumes of 2018 and 2020 the two are within 2% of "
    "each other. CBO's page on the option does not say what changed. Estimates for the "
    "top brackets may be too high."
)
def _years_after_the_treasurys_list() -> tuple[int, ...]:
    """The list on the old law ends with 2034."""
    return tuple(range(2035, _last_year() + 1))


def _after_the_treasurys_list() -> str:
    years = " and ".join(map(str, _years_after_the_treasurys_list()))
    return f"The list ends with 2034, and I use its amounts for 2034 again for {years}."


def _with_nothing_after_the_list() -> str:
    """What the repeated years do to the score of ending the vehicle credits."""
    years = _years_after_the_treasurys_list()
    gain = -sum(cost_in("vehicles", year).total for year in years)
    return (
        f"With nothing in {' and '.join(map(str, years))}, ending the credits would save "
        f"${gain:.1f} billion more."
    )


def _older_electricity_credits() -> str:
    both = sum(JOINT_COMMITTEE_2027_TO_2030[f"electricity_by_{kind}"] for kind in ("output", "investment"))
    return (
        "The Treasury's amounts for electricity also hold the older credits, for plants whose building "
        "began before 2025. On the Joint Committee on Taxation's list those are "
        f"${OLDER_ELECTRICITY_CREDITS_2027_TO_2030:.0f} billion of ${both:.0f} billion over fiscal 2027 to 2030."
    )


def _credits_left_in(year: int) -> str:
    return f"${sum(cost_in(credit, year, TODAYS_LAW).total for credit in STILL_OPEN):.0f} billion in fiscal {year}"


def _on_the_other_list(parts: dict[str, float]) -> str:
    """The same step on the Joint Committee's own list of what each credit costs."""
    theirs, unpaid, with_payments = beside_the_joint_committee(parts)
    _, carbon, carbon_with_payments = beside_the_joint_committee({"stored_carbon": 1.0})
    return (
        "The Joint Committee on Taxation has a list of its own. Over fiscal 2027 to 2030 what this page "
        f"ends comes to ${theirs:.0f} billion on it. On the Treasury's it comes to ${unpaid:.0f} billion, "
        f"and to ${with_payments:.0f} billion with the payments to owners who owe no tax. By credit the "
        "two are further apart. For stored carbon the Joint Committee has "
        f"${JOINT_COMMITTEE_2027_TO_2030['stored_carbon']:.1f} billion, and the Treasury has "
        f"${carbon:.1f} billion, or ${carbon_with_payments:.1f} billion with the payments."
    )


def _what_the_premium_credits_cost() -> str:
    years = range(live_first_year(), _last_year() + 1)
    return f"${sum(map(baseline_credit_cost, years)):.0f}B over FY{years[0]}-{years[-1]}"


def _factories_at_the_size_of_2029() -> float:
    """What keeping the credit for factories would cost more at its size before the steps."""
    made = [cost_in("factories_by_output", year).total for year in (2029, LAST_YEAR_OF_THE_CREDITS)]
    return (made[0] - made[1]) * (_last_year() - LAST_YEAR_OF_THE_CREDITS)


_NO_ROW = (
    "No published score is on file for this exact policy, so the gap to a "
    "published figure cannot be measured. How the calculator does on other "
    "policies with published scores is on the Audit page."
)
_CREDITS_FROM_BEFORE = (
    "A company that earned credits before they end and could not use them yet can still use them later. "
    "The list does not say how much that is, so I count it as saved, and the first years are too high "
    "by that amount."
)
_COMPANIES_BUILD_LESS = (
    "Without the credits companies would build less, and so they would deduct less and pay more tax. "
    "Electricity and fuel could cost more. I leave both out."
)
_IRS_OPEN_POINTS = (
    "CBO's report leaves three points of its method open, and I settled them with "
    "the report's three worked examples."
)
_IRS_OTHERS_A_LITTLE = (
    "The return on a dollar is CBO's, and it includes only a modest amount that "
    "people pay because others are audited. Some studies put that effect much "
    "higher."
)
_IRS_LATER_LAW = (
    f"The score starts from CBO's {edition_label(LIVE_EDITION)} projection of what "
    "the IRS will spend"
) + _on(
    "cbo_feb_2026",
    ", which counts laws passed by January 14, 2026. On February 3 Congress "
    "took back another $11.7B of the 2022 law's money.",
    otherwise=".",
)
_SURTAX_THRESHOLD = (
    "It reads the threshold in 2023 dollars and lets it rise with incomes. A "
    "threshold fixed in dollars would reach more people each year, and the "
    "estimate would be larger."
)
_SURTAX_INCOMES = (
    "How much income lies above the threshold comes from the IRS's classes of income for "
    "2023. The classes then follow what CBO projects for each year: every kind of income, and "
    "the share of all income that the top 1%, 5% and 10% of tax returns have. CBO has no such "
    "share for a smaller group than the top 1%, and inside a class I assume that everybody "
    "has the same growth."
)
_SURTAX = (
    "The model applies the surtax to all taxable income above the threshold, "
    "capital gains and dividends included. " + _SURTAX_THRESHOLD
)
_SURTAX_ON_AGI = (
    "The model applies the surtax to adjusted gross income above the threshold. "
    + _SURTAX_THRESHOLD
)
_SURTAX_RESPONSE = (
    "Capital gains and dividends above the threshold respond as they do to a change of "
    "the tax rates on gains, because the surtax raises the tax on a sale. Other income responds "
    f"{_RESPONSE_OF_OTHER_INCOME}. Some people sell in the year before the surtax starts "
    "and pay today's rates. The part of that tax that arrives inside the ten years is in "
    "the score. The model leaves out income that moves from the individual tax to the "
    "corporate one."
)
#: The two parts of S. 4083 are two pages, so each says what the bill comes to with both.
#: ``tests/test_working_americans_act.py`` holds the calculator's figures in these texts
#: to its scores.
_WORKING_AMERICANS_TOTAL = (
    "By my scores the two parts together add about $600B to the deficit over ten years, "
    "and Tax Foundation has $86B. Penn Wharton has the bill lowering the deficit by "
    "$264B, and the Budget Lab at Yale has it paying for itself."
)
#: ``fiscal_model/validation/household_checks.py`` works it out, and
#: ``tests/test_household_checks.py`` holds the sentence to it.
_THE_CREDIT_OF_2021 = (
    "I also worked out 2021, when families got a credit like this one. That gives "
    "$216 billion, and the IRS's early count has $212 billion. Every income group is within "
    "6% of the IRS's."
)
#: Who can claim (planning/lanes/REVIEW_who_can_claim.md). ``tests/test_work_numbers.py`` holds
#: the amounts.
_WHO_HAS_A_NUMBER = (
    "The survey does not say who has a Social Security number. I work it out from other "
    "answers, such as citizenship and the year of arrival, and from the IRS's count of returns "
    "without one."
)
_TREASURY_RULE_ON_REFUNDS = (
    "The score leaves out a Treasury rule of 23 December 2026. From tax year 2026 it ends "
    "refunds of today's child credit and earned income credit for some immigrants who have a "
    "number. The Treasury expects it to save $0.7 to $2.6 billion a year and calls that rough. "
    "Two lawsuits ask judges to block it."
)
_WORKING_AMERICANS_START = (
    "The bill starts in January 2026, and so does the score. A new version in the next "
    "Congress would start later."
)
_TARIFF_RESPONSE = (
    "Buyers respond as in the tariff model CBO publishes. They switch to other "
    "countries, buy something else or import less, and the response takes ten "
    "years to build up in full. Published models differ most on this step."
)
_TARIFF_CONVENTIONAL = (
    "The estimate counts the fall in income and payroll taxes that a tariff "
    "causes. It leaves out retaliation by other countries. It also leaves out the "
    "effect on GDP, which the scenario with economic feedback shows."
)
_TARIFF_FULL_YEARS = (
    "Like the site's other pages, this one starts in January 2026. It counts each "
    "tariff for the whole of that year, although some began later in it."
)
_TARIFF_FROM_2024 = (
    "The change is measured from the tariffs in place in 2024, before the "
    "increases of 2025 and 2026."
)


def _july_2026_tariffs_stay_off(billions: str) -> str:
    """What the page assumes about the tariffs of July 2026, and the other reading."""
    return (
        "The tariffs of July 2026 leave out goods that already pay this one. I "
        "assume they would still leave them out once it ended."
        + _on(
            "cbo_feb_2026",
            f" If they reached those goods, the ten-year cost would be ${billions} "
            "billion.",
        )
    )


_PAYROLL_BASE = (
    "The pay above today's cap is CBO's projection for each year. If high pay grows "
    "faster or slower than CBO expects, the score moves with it."
)
_PAYROLL_SPREAD = (
    "How that pay is spread above the cap comes from Social Security's table of 2025 "
    "wages. The table leaves out the self-employed, so I take their pay to be spread "
    "like wages."
)
_PAYROLL_FIRST_YEAR = (
    "Pay passes the cap late in the calendar year. I take pay to be even over the "
    "year, so a little over half of a year's tax arrives by the end of September. "
    "CBO's first year is still only about half of mine, and I found no reason for "
    "that."
)
_PAYROLL_LATER_YEARS = (
    "On CBO's own ten years, my amount is within 2% of CBO's in the second year and "
    "13% to 14% larger in the last. CBO's amounts grow more slowly than the pay does here, "
    "and CBO does not say why."
)
_SS_OPTION_BASE = (
    "Dollars are the Social Security actuaries' 2026 rates times the Trustees' "
    "taxable payroll, with scheduled benefits paid in full."
)
_RETURNS_LEFT_OUT = (
    "The tax returns I use leave out people with less than $15,000 of income, "
    "which makes the extension a little cheaper than it would be."
)
_RESPONSE_TO_THE_RATES = (
    "Only the lower tax rates change how much income people report. The other "
    "parts are scored without a behavioral response."
)
_CLAIMS = (
    "The base is what filers claimed for 2025, as the Treasury Department "
    "counted returns through the April 2026 deadline. Treasury prints those "
    "counts as minimums, so late-filed returns are missing."
)
_WHO_CLAIMS = (
    "The survey behind the score does not say who claims the deduction. The Treasury counted "
    "claims below $100,000 of income, from there to $200,000, and above. "
)
_SALT_ITEMIZERS = (
    "After 2029, when the cap falls back to $10,000, the calculator has far fewer "
    "people itemizing than CBO expects: 12.3 million in 2030 against 22.6 million. "
    "It puts the cost of today's deduction at $228B for fiscal 2026 to 2030, where "
    "the Joint Committee on Taxation has $281B, and at $94B for 2031 to 2035, where "
    "the Treasury has $123B."
)
_ITEMIZED_GIFTS = (
    "Since 2026 people who itemize may deduct only gifts to charity above 0.5% of "
    "income. The IRS counts how much they give. How unequal those gifts are is an "
    "assumption, and it moves this score by about 1% at most."
)
_SALT_RESPONSE = (
    "States might raise taxes once people can deduct more of them, and that would "
    "make the cost larger. CBO describes this response but gives no size for it, so "
    "the score counts none."
)
_CORPORATE = (
    "The score starts from the corporate taxes CBO projected in "
    f"{edition_label(LIVE_EDITION)}. "
    "The only response it counts is companies reporting more or less profit in "
    "the United States. Businesses that would change to or from the corporate "
    "form are left out."
)
_PHARMA = (
    "None of the calculator's four drug-price scores is set to match a published "
    "one. I found a published score only for the insulin cap, for a similar bill in "
    "2022, and the calculator gives about a fifth of it. Read these figures as "
    "sketches."
)
_CARBON = (
    "Only carbon dioxide from burning fuel is taxed. Other gases, a duty at the border "
    "and any use of the money, such as payments to households, are left out. So are the "
    "benefits and government purchases that cost more when prices rise.",
    "How far the tax lowers emissions comes from CBO's equations. They rest on a study of "
    "2018 with more than a dozen models of the energy system.",
    "Of a year's tax 78% counts in the same fiscal year, as in two scores that the Joint "
    "Committee on Taxation made for a tax on coal. CBO's own carbon taxes bring in less in "
    "their first year.",
)

PUBLIC_LIMITATIONS: dict[str, tuple[str, ...]] = {
    # --- Individual income tax -------------------------------------------
    "top-rate-39-6": (
        "Treasury scored this proposal in March 2024, when the top rate was "
        "already due to return to 39.6% in 2026. The July 2025 law made 37% "
        "permanent, so the same change now raises revenue in every year. The box "
        "above shows the calculator on Treasury's terms as well as on today's "
        "law.",
        "This page adds 2.6 points above one $400,000 threshold for everyone. "
        "Treasury's proposal used $450,000 for couples, $425,000 for heads of "
        "household, $400,000 for single filers and $225,000 for married people "
        "filing separately.",
        "The model reads the $400,000 threshold in 2023 dollars and lets it rise "
        "with incomes. Holding it at $400,000 every year would raise the estimate "
        "by about a quarter.",
        _TOP_BRACKETS_IN_2026,
        _ETI,
    ),
    "top-rate-45": (_NO_ROW, _TOP_BRACKETS_IN_2026, _THRESHOLD, _ETI),
    "across-the-board-rate-cut-5pp": (
        _NO_ROW,
        "A rate cut tests the model in the direction CBO's Options volumes never "
        "do. The one tax cut among the blind tests on the Audit page is a cut in "
        "the top rate to 35%, and there the calculator gives 50% less than Tax "
        "Foundation. Read cuts with more caution than rises.",
        _MINIMUM_TAX.format(billions="1,057"),
        _CREDITS_AND_A_LOWER_TAX.format(lost="$1.7B that way in 2026, out of a cut of $536B"),
        _ETI,
    ),
    "middle-class-rate-cut-2pp": (
        _NO_ROW,
        _THRESHOLD,
        _MINIMUM_TAX.format(billions="28"),
        _CREDITS_AND_A_LOWER_TAX.format(lost="nothing that way in 2026"),
        _ETI,
    ),
    "millionaire-surtax-5pp": (_NO_ROW, _SURTAX, _SURTAX_INCOMES, _SURTAX_RESPONSE),
    "ultra-millionaire-surtax-3pp": (
        _NO_ROW,
        "This is a surtax on income. The calculator has no model of a tax on net "
        "worth, which is what Senator Warren's Ultra-Millionaire Tax Act proposes.",
        _SURTAX_ON_AGI,
        _SURTAX_INCOMES,
        _SURTAX_RESPONSE,
    ),
    "millionaires-surtax-act": (
        "The Budget Lab at Yale has $1.5 trillion, about 60% more, for a surtax with the same "
        "rate and thresholds that starts in 2026 and raises its thresholds with prices. It lets "
        "capital gains respond less than I do, and it names no response of other income. "
        "With the response from its public code in place of mine, the calculator gives "
        "$1.59 trillion for that surtax.",
        _SURTAX_INCOMES,
        _SURTAX_RESPONSE,
        "For this bill the sales that people make early, in 2026, bring $72B of tax in fiscal "
        "2026 and 2027. The same sales are then missing in 2027.",
        "The bill also taxes estates and trusts, and it allows a deduction for interest on "
        "money borrowed to invest. The score leaves out both.",
    ),
    "working-americans-tax-cut": (
        "This is one part of the bill. The other is a surtax on incomes above $1 million, "
        "with a page of its own. " + _WORKING_AMERICANS_TOTAL,
        "The score counts nobody who would work more, or report other income, because of "
        "the tax cut. The Joint Committee on Taxation puts that response close to zero at "
        "these incomes.",
        "The returns are the IRS's of 2023, with incomes that grow as CBO projects. How "
        "many children a family has comes from a survey. With 50% more children in families "
        "with one parent, the tax cut would cost about $0.6B a year less.",
        "Today's tax already has the 2025 law's deductions for older people, tips, overtime, "
        "car loans and gifts. Treasury counts most of them in broad income bands. Within a "
        "band I spread them by income, which is an assumption.",
        "Credits such as those for education and child care are worth nothing to a family that "
        "owes no tax. I let them shrink in line with the tax that is left. If nobody lost any of "
        "them, the tax cut would cost 9.4% more.",
        "I count 70% of a year's tax cut in the same fiscal year, as the Joint Committee did "
        "for the 2017 law's lower rates, because people would have less tax taken out of "
        "their pay. Penn Wharton counts more of it in the year after. It has $13B in fiscal "
        "2026 and $125B in 2027, where I have $84B and $125B.",
        _WORKING_AMERICANS_START,
    ),
    "keep-your-pay-act": (
        "The Budget Lab at Yale has a cost of about $5.4 trillion and Penn Wharton one of "
        "$5.0 trillion, both below mine.",
        "More than half of the distance to Penn Wharton is timing. It counts nearly all of a "
        "year's tax cut in the year after, when families file: $71B in fiscal 2026 and $579B in "
        "2027 for the three tax cuts. I count 70% of the larger deduction in the same fiscal "
        "year, because people would have less tax taken out of their pay, and nine months of "
        "the monthly credit. That makes $458B and $619B. On Penn Wharton's timing my three tax "
        "cuts would come to $6.48 trillion over the ten years, and Penn Wharton has $6.43 "
        "trillion.",
        "People respond to the higher rates as on the pages about tax rates, which takes $264B "
        "off what the rates would raise. Penn Wharton names no response and has more. I count no "
        "response to the larger deduction. The Joint Committee on Taxation puts it close to zero "
        "at the incomes it reaches.",
        "Credits such as those for education and child care are worth nothing to a family that "
        "owes no tax. I let them shrink in line with the tax that is left. If nobody lost any of "
        "them, the larger deduction would cost 3.9% more.",
        "The returns behind the deduction and the rates are the IRS's of 2023, with incomes that "
        "grow as CBO projects. The two highest brackets hold the income that CBO projects for "
        "them. Returns with less than $15,000 of income are left out, and so are estates and "
        "trusts, which also pay the two highest rates.",
        "The credits are worked out for each family in the Census Bureau's survey. Over the ten "
        "years it has 1% less of today's child credit than CBO projects.",
        "Today's child credit needs a Social Security number for the child and for one parent, "
        "and the new one would not. " + _WHO_HAS_A_NUMBER,
        _TREASURY_RULE_ON_REFUNDS,
        "The bill also helps Puerto Rico and the other territories pay for credits of their own, "
        "and lets a family whose earnings fell use the year before's. Neither is in the score. "
        "The survey does not cover Puerto Rico, whose families would get the child credit.",
    ),
    "working-americans-surtax": (
        "This is one part of the bill. The other is a tax cut for people with low and "
        "middle incomes, with a page of its own. " + _WORKING_AMERICANS_TOTAL,
        "Tax Foundation, Penn Wharton and the Budget Lab at Yale each have 60% to 80% more "
        "for the surtax. The gap comes from how strongly people respond. With the response "
        "from the Budget Lab's public code in place of mine, the calculator gives $1.63 "
        "trillion for fiscal 2026 to 2035, about as much as Penn Wharton.",
        _SURTAX_INCOMES,
        _SURTAX_RESPONSE,
        "By my score the surtax raises $54B in fiscal 2026 and only $20B in 2027, because many "
        "people would sell before its first year and not in it. In 2028 it raises $86B.",
        "The bill also taxes estates and trusts, which the score leaves out.",
        _WORKING_AMERICANS_START,
    ),
    "medicare-surcharge-2pp": (
        _NO_ROW,
        "Treasury's FY2025 Green Book scores a related proposal at 1.2 points, "
        "not 2, so its figure is not a score of this policy.",
        _SURTAX,
        _SURTAX_INCOMES,
        _SURTAX_RESPONSE,
    ),
    "niit-expand": (
        "The calculator cannot tell which owners work in their business, so this "
        "page repeats CBO's yearly estimate and cannot check it.",
        *_fewer_years_than_cbo("The tax starts in January 2027", 2027, of="it"),
        "Published estimates differ. Tax Foundation has about $470 billion over "
        "2027 to 2036, for all the pass-through income that owners earn from "
        "businesses they work in.",
    ),
    # --- TCJA / pre-2025 law ---------------------------------------------
    "tcja-full-extension": (
        "This proposal belongs to the law before July 2025. Measured from today's "
        f"law, which CBO's {edition_label(LIVE_EDITION)} baseline already counts, its effect is "
        "zero.",
        _on_the_older_law(),
        "I found no document that says why CBO's estimate is higher than mine. The "
        "Budget Lab at Yale also works from tax returns, and from 2028 to 2032 its "
        "yearly totals for the income-tax parts of the law are within 4% of mine.",
        _RETURNS_LEFT_OUT,
        _RESPONSE_TO_THE_RATES,
        "Business provisions and interest on the added debt are left out. CBO's "
        "$4.6 trillion for the law counts both.",
    ),
    "tcja-extension-no-salt-cap": (
        _on_the_older_law(),
        "What people would deduct without the SALT cap comes from the state and "
        "local taxes on the returns of 2023.",
        _RETURNS_LEFT_OUT,
        _RESPONSE_TO_THE_RATES,
    ),
    "tcja-rates-only": (
        _on_the_older_law(),
        "The parts of the law affect each other, so what the rate cuts cost "
        "depends on whether they are counted before or after the other parts. "
        "Here they come first, with the older minimum tax still in place. On the "
        "returns I use, that tax is smaller than in CBO's projection, which makes "
        "the rate cuts cost a little more.",
    ),
    # --- Corporate / international ---------------------------------------
    "corporate-28pct": (
        "How much a point of corporate rate raises is set from two 2024 "
        "estimates of a 28% rate, Tax Foundation's and the Penn Wharton Budget "
        "Model's. Tax Foundation's estimate then rose by half between June 2024 "
        "and July 2026, and its guide does not say why. On the same years the "
        "calculator comes out about a third below the newer one.",
        "The corporate minimum tax is left out. Fewer companies would owe it at "
        "a 28% rate, which would lower the revenue.",
        _CORPORATE,
    ),
    "corporate-15pct": (
        "How much a point of corporate rate is worth is set from two 2024 "
        "estimates of a rise to 28%, and a cut uses the same amount. Tax "
        "Foundation's estimate of a 15% rate rose by almost two-thirds between "
        "July 2024 and July 2026, and its guide does not say why. On the same "
        "years the calculator comes out about a sixth below the newer one.",
        "The corporate minimum tax is left out. More companies would owe it at a "
        "15% rate, which would take back part of the cut.",
        _CORPORATE,
    ),
    "stock-buyback-tax-4pct": (
        "Published estimates of a 4% rate are far apart. For fiscal 2025 to 2034, with a start "
        "in January 2024, the Joint Committee on Taxation and Tax Foundation have $79B, Penn "
        "Wharton has $129B and the Treasury $166B. My method gives $170B on those terms. For "
        "2026 to 2035 Penn Wharton has $246B. The Joint Committee's figure is quoted in a paper "
        "by the Committee for a Responsible Federal Budget, which the link to the source opens. "
        "I found no table by the Joint Committee itself.",
        "None of these documents says how far companies would cut their buybacks, which can move "
        "the score a lot. One study finds that today's 1% lowered them by 5% to 10%. I take 7.5% "
        "and give each further point the same effect, so at 4% companies would buy back 21% less "
        "than they do now. That every point works like the first, and that the effect lasts, are "
        "assumptions. At 5% a point the score would be -$160B, and at 10% a point -$130B.",
        "The Joint Committee seems to expect a much stronger reaction, or fewer buybacks to begin "
        "with. Its figure for three more points comes to $7.9B a year. In 2022 it expected the "
        "first point alone to bring $8.6B a year. For my method to give its $79B, companies "
        "would have to buy back 54% less.",
        "I take about a quarter off, as CBO and the Joint Committee do for every excise tax, "
        "because money paid in this tax is no longer income that other taxes reach. The case "
        "for that is weaker here than for a tax on gasoline. Companies cannot deduct the tax, "
        "and they pay it out of profits that have been taxed already. Without this step the "
        "score would be -$184B.",
        "Some of the money that companies no longer spend on buybacks would go into dividends, "
        "which bring more income tax than buybacks do. The size is the Tax Policy Center's "
        "estimate for today's 1%, again for every point. The rest stays in the companies, and I "
        "count no tax on it.",
        "The bill's second part is not in the score. Companies could no longer subtract the "
        "shares they give to top executives and to others who are paid more than $1 million a "
        "year. I found no figure for those shares. Each $10B of them a year would add $0.4B of "
        "tax a year.",
        "I leave out buybacks that companies would move ahead of the start. I also treat every "
        "company as if its tax year were the calendar year, so fiscal 2028 comes out a little "
        "too high.",
    ),
    "bonus-depreciation-repeal": (
        "The same calculation puts the 2025 law's own write-off at $487B over "
        "2025 to 2034. That is 34% above the Joint Committee on Taxation's $363B "
        "and 7% above the $456B of the Budget Lab at Yale. If this page is too high "
        "by as much as the first of those gaps, the change would raise about $401B.",
        "What a dollar of deductions saves in tax is worked out from the Joint "
        "Committee's yearly lists of tax breaks. After the 2025 law those lists "
        "rise by more than the committee's own estimate of the write-off, and I "
        "found no document that says why.",
        "The score leaves out several things: improvements inside commercial "
        "buildings, which have the same write-off; purchases that businesses would "
        "move into 2026 to come before the end; and state income taxes that follow "
        "the federal rule. The first would raise the figure and the second would "
        "lower it.",
        "The score keeps total investment as CBO projects it, as the Joint "
        "Committee's estimates do. The view with economic feedback counts that "
        "businesses would buy less equipment.",
    ),
    "gilti-reform": (
        "The score starts from what the Joint Committee on Taxation (JCT) says "
        "today's deduction costs each year, and takes off the extra foreign tax "
        "that companies could then credit. JCT's own estimate of this proposal, "
        "which CBO published, is about 1.4 times the cost of the deduction. CBO's "
        "page does not say why.",
        "The calculator treats American companies as one, so one company's unused "
        "foreign tax credits can cover another's tax. Working the tax out for "
        "each country separately, as the Biden budgets and a 2025 bill (H.R. 995) "
        "would, raises about $422 billion over the same ten years.",
        "It assumes that companies do not move profits in response, because "
        "profits reported at home would then pay about the same tax. It also "
        "leaves out the corporate minimum tax, the minimum tax on payments abroad "
        "(BEAT) and the exception for highly taxed foreign income.",
    ),
    "fdii-repeal": (
        "The score starts from what the Joint Committee on Taxation says the "
        "deduction costs each year. Treasury's figure for 2026 to 2030 is 28% "
        "higher.",
        "Published estimates of this change are far apart. Tax Foundation has "
        "about $167 billion over 2027 to 2036. An estimate made with the Penn "
        "Wharton Budget Model has $710 billion over 2030 to 2039, as part of a "
        "plan that first raises the corporate rate to 27% or more for large "
        "companies, which makes the deduction worth more.",
        "The calculator takes 17% off for profits that companies would then report "
        "in other countries, based on a review of 27 studies. Income from patents "
        "and brands moves more easily than most, so the score may be too high. It "
        "also leaves out the corporate minimum tax and the minimum tax on payments "
        "abroad (BEAT).",
    ),
    "international-package": (
        "Most of this score is the tax on foreign subsidiaries' profits, and its "
        "settings were chosen so that this part came to about $280B, a rounded "
        "figure from before I had the Treasury's own table, which has $374B. So "
        "this page is not a test of the calculator.",
        "Against the older law, the calculator scores three of the package's "
        "provisions (GILTI, FDII and the undertaxed-profits rule) and none of "
        "its anti-inversion and base-protection rules.",
        "Its undertaxed-profits rule raises far less than Treasury's and JCT's "
        "estimates, while its FDII repeal raises more than Treasury's net row, "
        "so the two errors partly offset.",
    ),
    "pillar-two-adoption": (
        "The published estimates depend on what other countries enact. JCT's "
        "scenarios range from a revenue gain to a revenue loss, and the "
        "calculator models one of them.",
        "The calculator uses one total for all the profit taxed below 15%, and one "
        "share for the part the rules leave out because a company has workers and "
        "buildings in the country.",
    ),
    # --- AMT ---------------------------------------------------------------
    "amt-extend-tcja-relief": (
        "The calculator comes out at about half the published score. CBO counted "
        "the relief as part of extending the whole 2017 law, and that law's lower "
        "regular rates push more people into the AMT, so the relief is worth more "
        "there than on its own.",
        "The page on extending the whole law counts the relief as CBO did, on tax "
        "returns. Over the years of CBO's figure that gives $1,219B, where CBO has "
        "$1,357B. On the same returns the relief comes to $415B on its own.",
        "This page starts from the Tax Policy Center's April 2025 projection of how "
        "many people would have paid the AMT, and how much, once the relief ended. "
        "That projection has more of this tax than those returns have, so the "
        "relief costs more here than $415B.",
        "CBO's figure covers FY2025-2034, and the relief costs next to nothing in "
        "the first of those years. Over them the calculator would give $669B the "
        "way this page scores it.",
    ),
    "amt-repeal-individual": (
        "The cost is what CBO projects the AMT will collect in each year. Tax "
        "Foundation's estimate of the same repeal is more than three times as "
        "large, and its page does not say why.",
        "The calculator leaves out the other tax credits and rules that depend on "
        "the AMT, and any change in what people do once it is gone.",
    ),
    "amt-repeal-corporate": (
        "The IRS has counted one year of this tax, 2023, when companies reported "
        "$5.4 billion. I assume that it stays the same share of companies' "
        "profits, which CBO projects. Some small companies reported the tax by "
        "mistake for that year, and their amounts are in the count.",
        "What a company pays can be taken off its regular tax in later years. The "
        "IRS has not counted a year with such a credit yet, so I leave it out. "
        "For that reason ending the tax would cost less than the score.",
        "The July 2025 law lets companies write off research at once, which "
        "lowers their regular tax and can bring more of them under this one. "
        "Treasury notices of 2025 and 2026 eased it again. I count neither.",
        "The published estimates are several times as large. The Joint "
        "Committee on Taxation made its estimate in 2022 and the Treasury in "
        "2024, before these returns had been counted. Tax Foundation's page of "
        "July 2026 does not explain its amount.",
    ),
    # --- Payroll / Social Security ----------------------------------------
    "ss-cap-90pct": (
        "On CBO's own ten years, my amount is 18% larger than CBO's in the second "
        "year and 41% larger in the last. I take off 26% to 28% of the new tax for "
        "lower income and payroll taxes. CBO seems to take off 37% in the second year "
        "and 49% in the last, for those taxes and for added benefits. It does not say "
        "why that share grows.",
        _PAYROLL_FIRST_YEAR,
        "Workers who pay on more earnings would later collect somewhat higher "
        "benefits. CBO subtracts that cost, and I leave it out.",
        _PAYROLL_BASE,
        _PAYROLL_SPREAD,
    ),
    "ss-cap-eliminate": (
        _PAYROLL_BASE,
        _PAYROLL_FIRST_YEAR,
        _PAYROLL_LATER_YEARS,
        "Published estimates of this change run from CBO's $1.9 trillion to the "
        "Tax Foundation's $3.2 trillion. One thing that can separate them is the "
        "offset for lower income and payroll taxes. It takes about 40% off my "
        "estimate, CBO applies one too, and the Tax Foundation does not say "
        "whether it does.",
    ),
    "ss-donut-250k": (
        _PAYROLL_BASE,
        _PAYROLL_SPREAD,
        _PAYROLL_FIRST_YEAR,
        _PAYROLL_LATER_YEARS,
        "CBO takes something off for lower income and payroll taxes and does not "
        "print how much. I take off about 40%, from the tax rates of the people "
        "who would pay.",
    ),
    "ss-chained-cpi-cola": (
        _SS_OPTION_BASE,
        "The actuaries expect the chained index to run about 0.3 points a year "
        "below today's index. CBO expects 0.25 points.",
    ),
    "ss-cover-state-local": (
        _SS_OPTION_BASE,
        "CBO reduces its figure for lost income and payroll taxes and does not "
        "print by how much. The calculator works out its own amount, as if the "
        "new workers earned what others below the maximum earn.",
    ),
    "ss-payroll-rate-13-4": (
        _SS_OPTION_BASE,
        "The rate is still rising when the ten years end, so the first decade "
        "understates the full effect. No published ten-year score is on file.",
    ),
    "ss-retirement-age-68": (
        _SS_OPTION_BASE,
        "The age is still taking effect when the ten years end, so most of the "
        "saving comes later. No published ten-year score is on file.",
    ),
    # --- Credits -----------------------------------------------------------
    "ctc-expansion-2021": (
        "I work the credit out for each family in the Census Bureau's survey of 2023 "
        "incomes, with the number of children and adults and the incomes that CBO "
        "projects for each year.",
        "The calculator assumes that nobody works more or less because of the "
        "credit, and that every family that qualifies claims it. In 2026 about "
        "4% of the money goes to families that file no tax return today.",
        "Today's credit needs a Social Security number for the child and for one parent, and I "
        "assume that the larger credit would too. If families without one could get it, it would "
        "cost $46B more. " + _WHO_HAS_A_NUMBER,
        _THE_CREDIT_OF_2021,
        _TREASURY_RULE_ON_REFUNDS,
        "Tax Foundation's estimate leaves out 17-year-olds, who got the 2021 credit. It lets "
        "families without a Social Security number claim, and it covers 2027 to 2036. On those "
        "terms the calculator gives $559 billion, 1% above it.",
    ),
    "american-family-act-child-credit": (
        "I work the credit out for each family in the Census Bureau's survey of 2023 "
        "incomes, with the number of children and adults and the incomes that CBO projects "
        "for each year. Today's credit comes to $1,331B over the ten years this way, and CBO "
        "projects $1,345B. With CBO's amount the cost would be about $15B lower, and 8% "
        "above the Tax Policy Center's.",
        "The score assumes that nobody works more or less because of the credit, and that "
        "every family that qualifies claims it. In 2026 about 3% of the money goes to "
        "families that file no tax return today. The Tax Policy Center's brief does not "
        "say how many of them it counts.",
        _THE_CREDIT_OF_2021,
        "Some families would get less than today. The bill leaves $2,000 a child to couples "
        "and parents with high incomes. Today's credit is $2,200 in 2026 and rises with "
        "prices. In 2026 about 2.2 million families would get less, by $282 on average.",
        "The table of who pays ranks families by the income that counts for tax. The Tax "
        "Policy Center counts more kinds of income, allows for the size of the family, and "
        "puts the same number of people in each fifth. With Social Security counted and the "
        "same two rules, my figures give the lowest fifth 40% and the top fifth 2% of the "
        "money. The center has 33% and 1%.",
        "Today's credit needs a Social Security number for the child and for one parent, and "
        "the new one would not. " + _WHO_HAS_A_NUMBER,
        _TREASURY_RULE_ON_REFUNDS,
        "The survey does not cover Puerto Rico, where families would qualify. That makes my "
        "figure too low.",
        "The Tax Policy Center takes the bill to be law since January 2025. Run that way, the "
        "calculator gives $1,478.5B for the same years.",
        "The bill starts in 2025, which is over. I count from 2026, with the amounts it sets "
        "for each year. A new version in the next Congress would start later.",
    ),
    "ctc-extension": (
        "I work the credit out for each family in the Census Bureau's survey, "
        "weighted to match the IRS's 2023 tax returns. For that year the survey has "
        "3% more of today's credit than the IRS, and 5% less where income is below "
        "$25,000.",
        "The page gives every tax year the average of the ten, and the calculator assumes "
        "that nobody works more or less because of the credit.",
        "The Tax Policy Center's figure covers FY2025-2034, and the extension "
        "costs nothing in the first of those years. Over them this calculator "
        "would give $640B, 8% less than the published $692.8B.",
    ),
    "eitc-childless-expansion": (
        "I work the credit out for each family in the Census Bureau's survey of 2023 "
        "incomes, with the number of adults and the incomes that CBO projects for each "
        "year. The survey is weighted to the IRS's number of workers without children who "
        "got today's credit in 2023.",
        "The larger credit was in force in 2021, so that year is a check. I get $14.7 "
        "billion for it, and the IRS paid $12.4 billion. One reason is unemployment pay, "
        "which many people had in 2021. It counts as income and not as earnings, so it "
        "lowers this credit, and the survey's incomes are those of 2023. The cost of this "
        "proposal may be too high.",
        "The 2021 credit left out most students under 24. The survey says who "
        "studies full time, and I leave them out. Those who study half time also "
        "had to wait until 24, and I count them, which raises the cost.",
        "The credit needs a Social Security number, today and under the proposal. "
        + _WHO_HAS_A_NUMBER,
        _TREASURY_RULE_ON_REFUNDS,
        "The calculator assumes that everyone who qualifies claims the credit, and "
        "that nobody works more or less because of it.",
        f"{_tax_foundation_years()} {_on_those_years()} the calculator gives $175 "
        "billion, 22% above it.",
    ),
    "aca-ptc-extend-enhanced": (
        "I don't work this cost out from enrollment or premiums. The page repeats "
        "the amount that CBO and the Joint Committee on Taxation published for each "
        "year in September 2025, so a match with their total is not a test.",
        "CBO and the Joint Committee assumed that the larger credits would not "
        "lapse. They ended on December 31, 2025, so a law passed now would cost "
        "nothing in fiscal 2026, and its first years could cost less while people "
        "come back.",
    ),
    "aca-ptc-repeal": (
        "The calculator starts from CBO's projection of what the credits cost, "
        f"{_what_the_premium_credits_cost()}, and takes off about 12% for people who would "
        "move to other subsidized coverage.",
        "The model prices coverage effects (people moving to employer coverage, "
        "Medicaid or no coverage) per person using CBO and JCT's estimates of "
        "the enhanced credits. Those estimates may not carry over to a full repeal.",
    ),
    # --- Estate / capital gains -------------------------------------------
    "estate-repeal": (
        "The cost is what CBO projects the estate and gift taxes will collect in "
        "each year, so a close match with Tax Foundation's estimate compares two "
        "projections and says little about the calculator.",
        "Without a gift tax, people could move investments to relatives who pay "
        "less income tax on them. The calculator leaves that loss out.",
        _tax_foundation_years(),
    ),
    "estate-extend-tcja": (
        "This proposal belongs to the law before July 2025, under which the "
        "exemption was due to fall by about half in 2026.",
        _on_the_older_law(),
        "How much wealth lies between the two exemptions comes from Tax Policy "
        "Center counts, which probably miss some of it between about $7 million "
        "and $15 million, so the estimate may be low.",
        "The calculator leaves out how people would time their gifts, and the "
        "exemption a widow or widower can carry over from a spouse.",
    ),
    "estate-exemption-3-5m": (
        "The published figure is JCT's estimate of a 2021 bill that also raised the "
        "top rate to 65% and tightened rules on trusts and valuations, on a law "
        "whose exemption was due to fall by half in 2026. I found no published "
        "estimate against today's law. This page's total is close to JCT's by "
        "coincidence. When I score the 2021 bill the way JCT did, without the rules "
        "on trusts and valuations, the calculator gives $331 billion, 23% below.",
        "The estates above today's exemption come from CBO's projection of "
        "estate-tax receipts. The ones between $3.5 million and today's exemption "
        "come from Tax Policy Center counts, which probably miss some wealth "
        "between about $7 million and $15 million, so the estimate may be low.",
        "The calculator takes 11% off for estate planning and for gifts made "
        "during life, and most of that is a share I assumed. It leaves out the "
        "exemption a widow or widower can carry over from a spouse, and any "
        "change to the gift tax.",
    ),
    "step-up-basis-eliminate": (
        "The calculator estimates gains at death from the wealth of people who "
        "die and the share of that wealth held as unrealized gains. It leaves out "
        "what goes to a spouse or a charity, and most gains on homes and personal "
        "belongings.",
        "CBO's figure, which the Joint Committee on Taxation estimated, is more than "
        "twice the calculator's on the same years. The main reason is how much "
        "gain there is to tax. For fiscal 2026 the Joint Committee puts the "
        "income tax lost on gains at death at $77.6 billion and the Treasury puts "
        "it at $40.3 billion. The calculator has $38.4 billion for deaths in 2026, "
        "before it leaves anything out.",
        "People would sell more during their lives if waiting until death no "
        "longer avoided the tax. The calculator leaves that extra revenue out.",
    ),
    # --- Tax expenditures ---------------------------------------------------
    "salt-cap-repeal": (
        "The published estimates of this cap are far apart, and the calculator is "
        "above them. Tax Foundation put the cost of ending today's cap at $916B over "
        "2027 to 2036. For those years the calculator gives $1,243B, and I found no "
        "explanation for most of the difference.",
        "On two close relatives of this proposal the calculator is near a published "
        "figure. For what today's cap raises over fiscal 2025 to 2034, compared with "
        "letting the cap expire, it gives $912B and the Joint Committee on Taxation "
        "$946B, though Tax Foundation has $817B. For ending a $10,000 cap that would "
        "otherwise be permanent, it gives $1,199B and Penn Wharton $1,169B.",
        _SALT_ITEMIZERS + " If other deductions rose as CBO expects, this score "
        "would be about 5% larger.",
        _SALT_RESPONSE,
        _ITEMIZED_GIFTS,
    ),
    "salt-cap-40k-permanent": (
        _NO_ROW,
        "The same method can be checked on what today's cap raises over fiscal 2025 "
        "to 2034, compared with letting the cap expire. It gives $912B, the Joint "
        "Committee on Taxation $946B and Tax Foundation $817B.",
        _SALT_ITEMIZERS + " If other deductions rose as CBO expects, this score "
        "would be about 19% larger.",
        _SALT_RESPONSE,
        _ITEMIZED_GIFTS,
    ),
    "salt-deduction-eliminate": (
        "The published estimates for today's law are far apart, and the calculator "
        "is between them. Tax Foundation has $207B over 2027 to 2036, and for those "
        "years the calculator gives $283B. The Committee for a Responsible Federal "
        "Budget has $350B over ten years, from the Joint Committee on Taxation's list "
        "of what the deduction costs each year. That list has $222B for fiscal 2027 to "
        "2030 alone. I found no document that explains why Tax Foundation is so much "
        "lower.",
        _SALT_ITEMIZERS + " If other deductions rose as CBO expects, this score "
        "would be about 19% larger.",
        "States might move taxes from people, who could no longer deduct them, to "
        "businesses, which still could. In many states the owners of a partnership "
        "can already have the business pay their state income tax and deduct it. The "
        "score counts no such move, so it may be too high.",
        _ITEMIZED_GIFTS,
    ),
    "mortgage-deduction-eliminate": (
        "The published estimates I found for today's law are higher. Tax Foundation "
        "has $368B over 2027 to 2036, and for those years the calculator gives $316B. "
        "The Congressional Research Service has $495B over fiscal 2026 to 2035, where "
        "this page has $301B.",
        "On the law before July 2025 the calculator is close to a published figure. "
        "With the 2017 tax law extended it gives $316B for fiscal 2026 to 2035, and "
        "Yale's Budget Lab has $323B. On today's law it is low while the higher cap on "
        "state and local taxes lasts. For fiscal 2026 to 2029 it puts the cost of the "
        "deduction about a quarter below the Joint Committee on Taxation, and for 2030 "
        "5% below. I found no document that explains it.",
        "After 2029 the calculator has far fewer people itemizing than CBO expects: "
        "12.3 million in 2030 against 22.6 million. If mortgage interest and other "
        "deductions rose as CBO expects, this score would be about 42% larger.",
        "Some homeowners would use savings to pay down their loans, and those savings "
        "then earn no taxable income. The score takes 14.5% off for this, from a study "
        "of the law of 2003. It leaves out changes in house prices, in new loans and "
        "in who buys a home.",
        _ITEMIZED_GIFTS,
    ),
    "cap-employer-health-exclusion": (
        "The score counts health insurance premiums. CBO also counts what goes "
        "into health savings and flexible spending accounts, which makes its "
        "figure larger.",
        "Employers would shift some pay from health coverage into wages, and "
        "those wages would owe payroll tax. The score leaves that out, which also "
        "makes it too small.",
        "It also leaves out the workers who would lose job-based coverage and get "
        "subsidized insurance instead, which works the other way.",
        *_fewer_years_than_cbo("The limits start in 2030", 2030, of="them"),
    ),
    "charitable-deduction-cap": (
        "Within a class of income, gifts are the same part of everybody's list of deductions, "
        "because I found no table of how unequal they are. If gifts had nothing to do with the "
        "rest of a list, the limit would raise about 6% more.",
        "Everybody in a class has the same share of capital gains. Somebody who lives on gains "
        "alone saves 20 cents on a dollar of gifts and would pay nothing more, so the score may "
        "be too high.",
        "Other estimates of a limit on all itemized deductions lie on both sides of mine. On the "
        "same tax returns I have a third less than CBO for a limit of 22%, and a third more than "
        "Tax Foundation for one of 28%.",
        "People give less when it costs them more. I take the middle value of a range from the "
        "Congressional Research Service. With its low and high values the score would be $106.4B "
        "and $134.2B.",
    ),
    "tips-deduction-permanent": (
        _CLAIMS,
        f"{_WHO_CLAIMS}Inside each of these classes the chance and the size of a claim go by each "
        "earner's pay. They come from the Treasury's figures on tips in each occupation and a Census "
        "Bureau survey of pay. That people with the same pay have the same chance is an assumption. "
        "Read in other ways, the survey gives a cost from 5% lower to 10% higher.",
        "Nearly half of the claims save nothing here, because the return would owe no income tax "
        "anyway. If only people with taxable income had claimed, the cost would be about a quarter "
        "higher.",
        "The model leaves out pay relabeled as tips if the deduction became "
        "permanent, which would raise the cost.",
    ),
    "overtime-deduction-permanent": (
        _CLAIMS,
        f"{_WHO_CLAIMS}Inside each of these classes the chance and the size of a claim go by each "
        "earner's pay. They come from a Census Bureau survey that asks people paid by the hour how "
        "long they worked last week. That everybody who gets overtime pay gets it in the same share "
        "of weeks is an assumption, and people with a salary are left out. Read in other ways, the "
        "survey gives a cost from 1% lower to 4% higher.",
        "The model leaves out extra overtime hours and pay relabeled as "
        "overtime if the deduction became permanent, which would raise the cost.",
    ),
    "senior-deduction-permanent": (
        "Each person of 65 and over gets what the law allows at the family's income. For 2025 "
        "the Treasury Department counted 5% more in claims than that comes to, so I raise the "
        "cost of every year by 5%.",
        "The families come from Census survey data, where people report about 60% of the pension "
        "income that CBO counts. I give the returns with pensions more weight, until each class of "
        "income has the IRS's amount, so the saving of older filers is less certain than that of "
        "others.",
        "The $6,000 amount and its income limits are not indexed to inflation, and the "
        "proposal keeps them as they are. More older people lose part of the deduction as "
        "incomes rise, and the score counts that.",
        "Estimates by CBO, Tax Foundation and the Tax Policy Center are all lower than this "
        "one, and I found no reason for that. CBO's was made before anyone had claimed the "
        "deduction.",
    ),
    "car-loan-interest-deduction-permanent": (
        _CLAIMS,
        "Only loans made after 2024 qualify, so each year adds another year of loans. I assume "
        "that as many cars qualify every year as in 2025, and that a new loan grows with "
        "consumer prices.",
        f"{_WHO_CLAIMS}In each of these classes I give everyone who could claim it the same chance, "
        "and every claim the same size.",
        "About 1.4 million returns claimed the deduction for 2025, far fewer "
        "than the published estimate implies. That estimate was made before "
        "anyone had filed.",
    ),
    # --- Enforcement --------------------------------------------------------
    "irs-enforcement-ira": (
        "The calculator follows the method CBO described in February 2024. On the years "
        "of CBO's own estimate, FY2022-2031, it has the law bring in $187.1B of extra tax "
        "where CBO expected $180.4B.",
        f"{_IRS_OPEN_POINTS} The other choices would put this score between $118B and "
        "$128B.",
        _IRS_OTHERS_A_LITTLE,
        "CBO shows the law's money by year and not by purpose. The calculator counts nine "
        "tenths of each year's money as enforcement and its support, which is their share "
        "of the whole.",
    ),
    "irs-enforcement-double": (
        "The score rests on one figure from CBO: a dollar for enforcement brings in $6.40 "
        "of tax over several years, and less as the amounts grow. CBO based it on the "
        "IRS's own projections.",
        f"{_IRS_OPEN_POINTS} The other choices would put this score between $87B and "
        "$97B.",
        "On six earlier CBO estimates, the calculator's extra tax is 13% away on average "
        "and 27% at most.",
        "The $6.40 includes a modest amount that people pay because others are audited. "
        "The Budget Lab at Yale gives that effect much more weight, and has the bill "
        "raise about $998B over 2026-2035 after its cost.",
        _IRS_LATER_LAW
        + _on(
            "cbo_feb_2026",
            " Counting that would put this score between about $103B and $130B, "
            "depending on which years lose the money.",
        ),
        "The money ends in FY2032, so the extra tax falls from $51.5B that year to $13.8B "
        "the next.",
    ),
    "irs-enforcement-high-income": (
        _NO_ROW,
        "The closest published figures are CBO's from July 2020, when $20B over ten years "
        "would bring in $60.6B of tax and $40B would bring in $103.1B. The calculator's "
        "extra tax for those two is 19% and 27% higher. One reason is that CBO then left "
        "out what people pay because others are audited. The method it described in 2024 "
        "includes a modest amount.",
        f"{_IRS_OPEN_POINTS} The other choices would put this score between $65B and "
        "$80B.",
        "Some of the extra tax comes from work already begun. In CBO's projection the last "
        "of the 2022 law's money is spent in FY2031, and about half of what its earlier "
        "work would still bring in is then lost. The $5B a year keeps that work going, "
        "which is most of the reason why the extra tax rises from $14.4B in FY2031 to "
        "$21.4B in FY2032.",
        _IRS_LATER_LAW
        + _on(
            "cbo_feb_2026",
            " Counting that would put this score between about $91B and $101B, "
            "depending on which years lose the money.",
        ),
        "Some studies put what people pay because others are audited much higher than CBO "
        "does.",
    ),
    # --- Drug pricing -------------------------------------------------------
    "drug-negotiation-expand": (
        _PHARMA,
        "The calculator measures the expansion against the law's own schedule. By "
        f"{_last_year()} the law reaches about {_negotiated_drugs()[0]} drugs and the "
        f"expansion {_negotiated_drugs()[1]}. The expansion starts "
        "with the prices for 2029, because the ones for 2028 are already set. Medicare's "
        "list of drugs for 2029 is due by February 1, 2027, so an expansion passed after "
        "that would start later and save less.",
        "Each drug an expansion adds is taken to save 20.6 cents per dollar of spending "
        "before rebates, which is what Medicare's second and third rounds saved "
        "together. Medicare negotiates the drugs it spends the most on first, so each "
        "drug added later saves less than the one before.",
        "Spending on each drug is held at its 2023 to 2025 level, which pushes the score "
        f"down. On the curve behind the score, the {_negotiated_drugs()[1]} drugs "
        f"negotiated by {_last_year()} cost more than Medicare spent on all drugs in 2024, so the smallest drugs are priced too "
        "high, and that pushes the score up. I found no better published curve.",
        "Generic and biosimilar competitors, which take a drug out of the program, are "
        "not modeled. Neither is the wider exception for rare-disease drugs in the July "
        "2025 law, which CBO says costs $8.8B over ten years.",
        "Priced the same way, the law's own negotiation program comes to about $95B "
        "through 2031, close to CBO's $98.5B from September 2022. CBO has since lowered "
        "the price cuts it expects, so the match doesn't show that these savings are "
        "right.",
        "The President's FY2024 budget put an expansion of the negotiation at $160B "
        "over FY2024-2033, without saying how many drugs it covered. Over those years "
        "this design saves about $46B. It starts in 2029, and a law passed in 2023 could "
        "have started sooner.",
    ),
    "drug-reference-pricing": (
        _PHARMA,
        "The cap is applied to every brand-name drug in Medicare that is also sold "
        "abroad. The bill CBO scored in 2019 covered selected drugs only.",
        "What Medicare's negotiated prices save under today's law is taken off, year by "
        "year. Spending stays at its 2023 level, and it has grown since, which pushes "
        "the score down.",
        "Higher use of drugs whose prices fall is not modeled.",
    ),
    "insulin-cap-universal": (
        _PHARMA,
        "A cap on what patients pay moves the cost to insurers. Premiums rise, and "
        "because employer premiums are not taxed, the government collects less income "
        "and payroll tax. That lost tax is the whole score.",
        "The calculator has no figure for what people with private insurance would save. "
        "It takes what Medicare patients would have saved in 2020, scales it by the "
        "number of insulin users in each group, and holds it flat. Growth in insulin "
        "spending and extra use of insulin are left out.",
        "CBO's figure is for a 2022 bill that also barred rebates on the insulins it "
        "covered, which CBO said would raise premiums. Its cap was $35 or a quarter of "
        "the price after rebates, whichever was lower, and the calculator uses $35. "
        "Part of the gap comes from these differences in the policy. For the "
        "comparison the calculator starts the cap in January 2023, as that bill "
        "would have.",
        "Insulin has become cheaper for many patients since then. Makers announced cuts "
        "in list prices in 2023, and by October 2026, 29 states and the District of "
        "Columbia capped what some private plans may charge. The score does not take "
        "that out, which pushes it up.",
    ),
    "drug-reform-comprehensive": (
        _NO_ROW,
        _PHARMA,
        "This is the sum of two other pages, the expansion of drug negotiation and the "
        "insulin cap for private insurance. Their limits apply here too.",
    ),
    # --- Climate / energy ---------------------------------------------------
    "carbon-tax-50": (
        *_CARBON,
        "CBO says that for a $50 tax its equations bring in about 6% too much after ten "
        "years. I use them as they are.",
        "Tax Foundation's estimate is for 2020 to 2029. For the comparison I score the same "
        "tax from 2020, with the emissions and energy prices projected at that time.",
    ),
    "carbon-tax-25": (
        _NO_ROW,
        *_CARBON,
        "CBO's option of December 2026 rises by 5% a year on top of inflation, starts a year "
        "later and reaches some other gases. This page's tax rises by 5% a year in all. The "
        "Audit page has a comparison with CBO on CBO's own tax.",
        "That comparison takes CBO's own inputs, so it says little about whether the "
        "emissions or the response to the tax are right.",
    ),
    "ira-clean-energy-repeal": (
        "I add up what each credit costs on the Treasury's list of tax breaks of November "
        "2024. I count no change in behavior, because a credit that nobody can claim costs "
        "nothing however much is built.",
        "I end the credits for plants that already run as well. The July 2025 law let those "
        "plants keep theirs, and in Tax Foundation's estimate the credit for the electricity "
        "they make runs on for up to ten years. Ending the credits for new plants alone would "
        "save much less in the first years.",
        "Without the credits companies would build less, and so they would deduct less and pay "
        "more tax. I leave that out.",
        _CREDITS_FROM_BEFORE,
        _after_the_treasurys_list(),
    ),
    "clean-energy-credits-end": (
        _NO_ROW,
        "I add up what each of the eight credits costs on the Treasury's list of tax breaks of "
        "December 2026. I count no change in behavior, because a credit that nobody can claim "
        "costs nothing however much is built.",
        "Plants and factories that already run lose their credit as well. The list has one amount "
        "for each credit and does not say how much of it goes to them. Ending the credits for new "
        "projects alone would save far less. " + _older_electricity_credits(),
        "Under today's law most of these credits run out by themselves. So what ending them saves falls "
        f"from {_credits_left_in(2028)} to {_credits_left_in(_last_year())}.",
        _on_the_other_list(dict.fromkeys(STILL_OPEN, 1.0)) + " The credit for what factories "
        "invest is left out here, because the Joint Committee's list is without it.",
        _CREDITS_FROM_BEFORE,
        _COMPANIES_BUILD_LESS,
    ),
    "clean-energy-credits-halve": (
        "I take what the Treasury's list of tax breaks of December 2026 says these credits cost: "
        "all of it for clean fuel and stored carbon, and half of it for clean electricity and "
        "running nuclear plants. I count no change in behavior.",
        "Tax Foundation also ends the extra credit for plants in certain places and the rules on "
        "wages. The list has no amount for either, so one half of the whole cost stands for all of "
        "it.",
        "Plants that already run are included. Tax Foundation does not say whether its figure has "
        "them. For new projects alone this step would save far less. " + _older_electricity_credits(),
        _on_the_other_list(SMALLER_STEP),
        _CREDITS_FROM_BEFORE,
        _COMPANIES_BUILD_LESS,
    ),
    "ira-clean-energy-extend": (
        _NO_ROW,
        "On the Treasury's list of tax breaks of November 2024 I take what each credit that runs "
        "out after 2032 costs less from then on. This is what keeping it would cost. So I "
        "assume that the credits would go on costing what they did in 2032.",
        "The credit for what factories make shrinks in steps from 2030, to a quarter of its full "
        "size in 2032. I keep it at what it costs in 2032. At its size of 2029 it would cost about "
        f"${_factories_at_the_size_of_2029():.0f} billion more by {_last_year()}.",
        "Two thirds of the cost is the credits for vehicles. They cost "
        f"${cost_in('vehicles', LAST_YEAR_OF_THE_CREDITS).total:.1f} billion in 2032. In 2034 they bring in "
        f"${-cost_in('vehicles', 2034).total:.1f} billion, because a company takes the credit off the "
        "price that it writes off, and so deducts less later.",
        f"Electricity, hydrogen and stored carbon add nothing by {_last_year()}. The 2022 law pays "
        "the credits for electricity until power plants emit a quarter of what they did in 2022. "
        "The other two go to plants whose building starts before 2033, and are then paid for 10 "
        "or 12 years.",
        f"The extension runs through 2037, and this page ends with fiscal {_last_year()}. "
        + _after_the_treasurys_list(),
    ),
    "ev-credit-repeal": (
        "The amounts are one line of the Treasury's list of tax breaks of November 2024. Its text "
        "names only the credit for new vehicles. I read the line as the credits for new, used "
        "and commercial vehicles together. Nine tenths of the unpaid tax in it is companies' "
        "tax, and no other line has the other two credits.",
        "The list rests on the Treasury's own forecast of how many vehicles get a credit. The "
        f"cost rises to ${cost_in('vehicles', LAST_YEAR_OF_THE_CREDITS).total:.1f} billion in 2032, the last year of "
        f"the credits. In 2034 the line is a gain of ${-cost_in('vehicles', 2034).total:.1f} billion, because "
        "a company takes the credit off the price that it writes off, and so deducts less later.",
        _CREDITS_FROM_BEFORE,
        f"{_after_the_treasurys_list()} {_with_nothing_after_the_list()}",
    ),
    # --- Trade ----------------------------------------------------------------
    "tariffs-end-added-since-2025": (
        "The tariffs on patented drugs, some chips, polysilicon, drones and quartz "
        "are left out, because I found no public list of their goods good enough to "
        "price. So is the end of the exemption for small parcels.",
        _TARIFF_RESPONSE,
        "Published totals are far apart. Tax Foundation's is $1.4 trillion for 2026 "
        "to 2035, with the tariffs on drugs and a few other goods that this page "
        "leaves out. The Yale Budget Lab's is about $1.9 trillion over ten years.",
        _TARIFF_FULL_YEARS,
        _TARIFF_CONVENTIONAL,
    ),
    "tariffs-end-60-economies": (
        "The tariffs began on 24 July 2026, and the page counts them for all of "
        "2026. They took the place of tariffs of about the same size that ended the "
        "same day.",
        _TARIFF_RESPONSE,
        "How much of the trade with Canada and Mexico enters free of duty under "
        "their agreement with the United States is taken from March to August 2026.",
        _TARIFF_CONVENTIONAL,
    ),
    "tariffs-end-metals": (
        "More than a quarter of these imports pay 50%, and they owe nearly half of "
        "the duty. At a rate that high the estimate depends heavily on how far "
        "imports fall, and Tax Foundation has them falling further.",
        _TARIFF_RESPONSE,
        _july_2026_tariffs_stay_off("378"),
        "The goods and rates are those of June 2026, with the higher rates already "
        "set for two groups of goods from January 2028.",
        _TARIFF_CONVENTIONAL,
    ),
    "tariffs-end-vehicles": (
        "Cars from Canada and Mexico pay only on the part that was not made in the "
        "United States. I use CBO's averages: half of a Canadian car's value and 35% "
        "of a Mexican one's was made here.",
        _TARIFF_RESPONSE,
        _july_2026_tariffs_stay_off("198"),
        _TARIFF_CONVENTIONAL,
    ),
    "tariff-all-imports-2pt": (
        "The two points come on top of the tariffs of 27 December 2026 and also "
        "reach goods that enter free of duty today.",
        "The method is the one CBO publishes, so agreement with CBO's own estimate "
        "shows that I apply it the way CBO does. It does not show that the method is "
        "right.",
        _TARIFF_RESPONSE,
        _TARIFF_CONVENTIONAL,
    ),
    "tariff-universal-10pct": (
        _TARIFF_FROM_2024,
        _TARIFF_RESPONSE,
        _TARIFF_CONVENTIONAL,
    ),
    "tariff-china-60pct": (
        _TARIFF_FROM_2024,
        "A 60% tariff is far above the rates behind the estimates of how buyers "
        "respond. The model has imports from China falling by 35% in the first year "
        "and by 70% after ten.",
        _TARIFF_RESPONSE,
        _TARIFF_CONVENTIONAL,
    ),
    "tariff-reciprocal": (
        _TARIFF_FROM_2024,
        "Published estimates of the same rates run from $1.4 trillion to $1.8 "
        "trillion, and mine is above all of them. The rates average 27 points, and "
        "the models differ most on how buyers respond to tariffs that large.",
        _TARIFF_RESPONSE,
        _TARIFF_CONVENTIONAL,
    ),
    "tariff-auto-25pct": (
        _TARIFF_FROM_2024,
        "Two published scores of the announced tariff are far apart. Tax "
        "Foundation's is $404.7 billion, and the Yale Budget Lab's is $600 to $650 "
        "billion over 2026 to 2035. A small gap to one of them says little.",
        _TARIFF_RESPONSE,
        _TARIFF_CONVENTIONAL,
    ),
    "tariff-steel-aluminum-25pct": (
        _TARIFF_FROM_2024,
        "The goods are the ones on CBO's list for March 2025, $98 billion of 2024 "
        "imports. Tax Foundation counted $97 billion.",
        "Tax Foundation's $123.9 billion comes from a copy of a page that has since "
        "been rewritten, and it may be a misprint. It does not fit the pattern of "
        "the other tariffs in the same list, where about $143 billion would. The "
        "list does not say which ten years it covers.",
        _TARIFF_RESPONSE,
        _TARIFF_CONVENTIONAL,
    ),
}

#: For a scored run that is not a preset (Tailor, the API): nothing here, and
#: the class-level notes in ``credibility`` apply.


def public_limitations_for(preset_id: str | None) -> list[str] | None:
    """The reader-facing limitations for ``preset_id``, or ``None`` if it has none."""
    if not preset_id:
        return None
    entry = PUBLIC_LIMITATIONS.get(preset_id)
    return None if entry is None else list(entry)


__all__ = ["PUBLIC_LIMITATIONS", "public_limitations_for"]
