"""The Keep Your Pay Act: the bill's terms, its four parts, the page and the comparison.

S. 4042 of the 119th Congress. The method and its reasons are in
``planning/lanes/REVIEW_congress_keep_your_pay.md``, and the tests of the larger deduction
are in ``test_standard_deduction.py``.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from fiscal_model import FiscalPolicyScorer, standard_deduction
from fiscal_model.app_data import CBO_SCORE_MAP, PRESET_POLICIES
from fiscal_model.cbo_tax_parameters import parameter
from fiscal_model.composer.values_schema import PROTECTED_RULES
from fiscal_model.credits_current_law import (
    changes_by_family,
    families_in,
)
from fiscal_model.edition import on_edition
from fiscal_model.keep_your_pay import (
    CHILD_CREDIT,
    DEDUCTION_AND_RATES,
    KeepYourPayPolicy,
    childless_credit,
    create_keep_your_pay_act,
    higher_rates_page,
    parts_in,
)
from fiscal_model.monthly_child_credit import AMERICAN_FAMILY_ACT
from fiscal_model.package_interactions import (
    AMT_EXEMPTION,
    KIND_UNMODELLED,
    SALT_ITEMIZATION,
    classify_package,
)
from fiscal_model.preset_handler import create_policy_from_preset
from fiscal_model.preset_ids import (
    SUBSUMES,
    exclusive_groups_of,
    preset_id_for_label,
)
from fiscal_model.result_views import bill_parts_view
from fiscal_model.salt_itemizers import RestOfLaw, law_in
from fiscal_model.tax_exemption import share_of_other_credits
from fiscal_model.validation import cached_default_scorecard
from fiscal_model.validation.benchmark_sources import source_for
from fiscal_model.validation.bill_parts import published_parts
from fiscal_model.validation.public_limitations import PUBLIC_LIMITATIONS
from fiscal_model.validation.scenarios import STANDARD_DEDUCTION_VALIDATION_SCENARIOS_COMPARE
from fiscal_model.validation.scorecard import tier_of

pytestmark = pytest.mark.usefixtures("february_2026")

EDITION = "cbo_feb_2026"
LABEL = "Keep Your Pay Act ($75,000 Standard Deduction)"
PRESET_ID = "keep-your-pay-act"
ROW_ID = "tf2026_keep_your_pay_act"
YEARS = range(2026, 2036)

#: The first two fiscal years of each tax cut in Table 4 of Penn Wharton's page.
PENN_WHARTON_FIRST_YEARS = {
    "standard_deduction": (67.6, 430.9),
    "child_credit": (2.5, 140.5),
    "childless_credit": (0.8, 7.2),
}
TAX_CUTS = tuple(PENN_WHARTON_FIRST_YEARS)


@pytest.fixture(scope="module")
def result():
    # A fixture of the whole module is made before the one that sets the projection for each test.
    with on_edition(EDITION):
        return FiscalPolicyScorer(start_year=2026).score_policy(
            create_keep_your_pay_act(), dynamic=False
        )


@pytest.fixture(scope="module")
def text() -> str:
    return " ".join(PUBLIC_LIMITATIONS[PRESET_ID])


# ------------------------------------------------------------ the bill's terms


def test_the_child_credit_is_the_american_family_acts_with_later_base_years():
    terms = CHILD_CREDIT.terms.in_year(2026)
    # Section 204: $300 a month is a 2026 amount here, and a 2025 amount in the other bill.
    assert terms.amount == 300
    assert AMERICAN_FAMILY_ACT.in_year(2026).amount == 310
    later = CHILD_CREDIT.terms.in_year(2035)
    assert terms.amount < later.amount < AMERICAN_FAMILY_ACT.in_year(2035).amount


def test_the_credit_for_workers_without_children():
    credit = childless_credit()
    assert credit.max_credit_per_unit == pytest.approx(0.153 * 9_820)
    # A couple keeps the extra room before the credit falls that it has today.
    today = [parameter(EDITION, f"tp_eitc_phaseout_{who}_0", 2026) for who in ("single", "mfj")]
    room = credit.phase_out_threshold_married - credit.phase_out_threshold_single
    assert room == today[1] - today[0] > 7_000


def test_the_description_gives_the_amounts_of_the_bill_and_of_todays_law():
    said = PRESET_POLICIES[LABEL]["description"].replace("\\$", "$")
    amounts = DEDUCTION_AND_RATES.deductions(2026, EDITION)
    for status, amount in zip(("single", "mfj", "hoh"), (37_500, 75_000, 56_250), strict=True):
        assert amount in amounts
        assert f"${amount:,}" in said
        assert f"${parameter(EDITION, f'tp_std_deduction_{status}', 2026):,.0f}" in said
    assert f"${childless_credit().max_credit_per_unit:,.0f}" in said
    assert f"${parameter(EDITION, 'tp_eitc_max_credit_0', 2026):,.0f} under today's law" in said
    month = CHILD_CREDIT.terms.in_year(2026).amount
    assert f"${month:.0f} a month" in said
    assert f"${1.2 * month:.0f} for a child under 6" in said


# ------------------------------------------------------------ the score and its parts


def _over_tax_years(part: str) -> float:
    """Ten whole tax years, 2026 to 2035, whenever their money arrives."""
    return sum(getattr(parts_in(year), part) for year in YEARS)


def _whole_bill_over_tax_years() -> float:
    return sum(_over_tax_years(part) for part in (*TAX_CUTS, "rates", "response"))


def test_the_page_scores_what_the_plan_says(result):
    """The tax cuts by tax year moved a little from the bill's own plan with the household
    file of ``planning/lanes/REVIEW_household_file.md``, and again with its children
    (``planning/lanes/REVIEW_children_on_returns.md``). The credit for workers without
    children came to 74.8 by tax year until the file had as many of them as the IRS
    (``planning/lanes/REVIEW_workers_without_children.md``), to 80.7 until it asked who has a
    Social Security number (``planning/lanes/REVIEW_who_can_claim.md``), and to 78.6 until it had
    the IRS's amount of each kind of income (``planning/lanes/REVIEW_income_mix.md``). The
    deduction came to
    5,698.5 until people who itemize lost the gifts under the 2025 law's floor
    (``planning/lanes/REVIEW_gift_rules.md``). What arrives in the ten fiscal
    years, and a weaker response to the 41% rate, came with
    ``planning/lanes/REVIEW_income_tax_timing.md``. The higher rates raised 1,097.1 until
    they took CBO's income in the two brackets
    (``planning/lanes/REVIEW_income_above_threshold.md``). The score came to 5,802.4 until the
    returns had CBO's incomes of each year
    (``planning/lanes/REVIEW_incomes_of_each_year.md``), and to 5,770.9 until both credits had
    its families of each year (``planning/lanes/REVIEW_families_in_credit_scores.md``)."""
    policy = create_policy_from_preset(PRESET_POLICIES[LABEL])
    assert type(policy) is KeepYourPayPolicy
    assert preset_id_for_label(LABEL) == PRESET_ID
    by_tax_year = [_over_tax_years(part) for part in TAX_CUTS]
    assert sorted(by_tax_year) == pytest.approx([100.1, 1_388.3, 5_705.3], abs=0.1)
    assert result.total_10_year_cost == pytest.approx(5_786.0, abs=0.1)
    parts = policy.parts_over(YEARS)
    assert parts == pytest.approx(
        {
            "standard_deduction": 5_502.9,
            "child_credit": 1_389.5,
            "childless_credit": 90.8,
            "higher_rates": -1_197.2,
        },
        abs=0.1,
    )
    assert sum(parts.values()) == pytest.approx(result.total_10_year_cost)


def test_only_the_higher_rates_have_a_response(result):
    """People respond to them as on the pages about rates, and to the tax cuts not at all."""
    page = higher_rates_page()
    alone = FiscalPolicyScorer(start_year=2026).score_policy(page, dynamic=False).tax_years
    for index, year in enumerate(YEARS):
        parts, share = parts_in(year), alone.response[index] / alone.static[index]
        assert 0.15 < share < 0.25
        assert parts.response == pytest.approx(-share * parts.rates), year
        # The larger deduction comes first and leaves about 4% less income in the two brackets.
        # The rest is mostly the other credits, which a higher tax leaves more room for.
        assert 0.935 < -parts.rates / alone.static[index] < 0.945, year
    assert float(result.tax_years.response.sum()) == pytest.approx(_over_tax_years("response"))
    lost = float(np.sum(result.behavioral_offset))
    static = float(np.sum(result.static_deficit_effect))
    assert static + lost == pytest.approx(result.total_10_year_cost)


def test_the_comparison_runs_the_page():
    """On calendar years, because Tax Foundation's estimate has them."""
    summary = cached_default_scorecard()
    entry = next(row for row in summary.entries if row.policy_id == ROW_ID)
    assert entry.scored_window == "CY2026-2035"
    assert entry.model_10yr_billions == pytest.approx(_whole_bill_over_tax_years())
    assert entry.official_10yr_billions == 6712.5
    assert entry.percent_difference == pytest.approx(-11.35, abs=0.1)
    assert tier_of(entry) == "reconstruction"


def test_the_families_add_up_to_the_score_before_people_respond(result):
    families = create_keep_your_pay_act().changes_by_family(2026)
    total = float((families["tax_change"] * families["weight"]).sum()) / 1e9
    first = result.tax_years
    assert total == pytest.approx(first.static[0])
    lost = parts_in(2026).response
    assert first.response[0] - first.static[0] == pytest.approx(lost - total)


# ------------------------------------------------------------ the parts beside the published ones


def test_each_published_list_of_parts_adds_up_to_its_total():
    totals = {parts.source: parts.total for parts in published_parts(PRESET_ID)}
    assert totals == pytest.approx({"Tax Foundation": 6712.5, "Penn Wharton Budget Model": 4985.0})
    assert CBO_SCORE_MAP[LABEL]["official_score"] == 6712.5
    source = source_for(ROW_ID)
    assert source.published_10yr_billions == 6712.5
    printed = " ".join((source.note, *source.alternatives))
    for parts in published_parts(PRESET_ID):
        for amount in parts.billions.values():
            assert f"{amount:,.1f}" in printed, (parts.source, amount)


def test_the_page_sets_each_part_beside_the_published_one(result):
    policy = create_keep_your_pay_act()
    view = bill_parts_view(PRESET_ID, policy, result)
    assert [source["name"] for source in view["sources"]] == [
        "Tax Foundation",
        "Penn Wharton Budget Model",
    ]
    assert sum(row["ten_year"] for row in view["rows"]) == pytest.approx(result.total_10_year_cost)
    by_name = {row["name"]: row["published"] for row in view["rows"]}
    assert by_name["Larger standard deduction"] == [5875.4, 5105.4]
    assert by_name["Higher top rates"] == [-1070.2, -1445.8]


def test_the_published_parts_stay_beside_a_page_that_has_moved_a_year():
    """With CBO's next projection the page covers 2027 to 2036, and these documents do not."""
    policy = create_keep_your_pay_act()
    view = bill_parts_view(PRESET_ID, policy, FiscalPolicyScorer(start_year=2027).score_policy(policy))
    assert view["years"] == "2027-2036"
    assert [(source["years"], source["starts"]) for source in view["sources"]] == [("2026-2035", None)] * 2
    assert all(row["same_years"] == [None, None] for row in view["rows"])


def test_a_bill_without_published_parts_has_none():
    assert published_parts("top-rate-39-6") == ()


# ------------------------------------------------------------ packages


def test_what_it_replaces_in_a_package():
    assert set(exclusive_groups_of(PRESET_ID)) == {
        "child-tax-credit",
        "top-marginal-rate",
        "untaxed-income",
    }
    assert SUBSUMES[PRESET_ID] == ("eitc-childless-expansion",)
    rates = next(rule for rule in PROTECTED_RULES if rule.key == "tax_rates")
    assert PRESET_ID in rates.ids


@pytest.mark.parametrize(
    ("other", "shared"),
    [
        ("salt-cap-repeal", SALT_ITEMIZATION),
        ("charitable-deduction-cap", SALT_ITEMIZATION),
        ("amt-repeal-individual", AMT_EXEMPTION),
        ("tips-deduction-permanent", "pl119_21_deductions"),
    ],
)
def test_build_names_what_the_bill_shares_with_another_proposal(other, shared):
    """The two do not add up, and no model here scores them together."""
    (finding,) = classify_package([PRESET_ID, other]).findings
    assert finding.kind == KIND_UNMODELLED
    assert finding.shared_channels == (shared,)


def test_what_the_page_says_about_lost_credits(monkeypatch, text):
    """No other credit is lost when all of it is paid out."""
    score = sum(parts_in(year).standard_deduction for year in YEARS)
    keeps_all = tuple(min(share, 1.0) for share in share_of_other_credits(EDITION))
    monkeypatch.setattr(standard_deduction, "refundable_share_by_class", lambda: keeps_all)
    # Past the cache, so that no other test sees these results.
    cost = sum(
        standard_deduction._priced.__wrapped__(year, DEDUCTION_AND_RATES, EDITION).cost
        for year in YEARS
    )
    assert f"the larger deduction would cost {100 * (cost / score - 1):.1f}% more" in text


def test_few_people_would_still_itemize():
    before, after = standard_deduction.priced(2026, DEDUCTION_AND_RATES).itemizers[:2]
    assert after < before / 5


# ------------------------------------------------------------ what the page says


def _on_penn_whartons_timing(part: str) -> float:
    """Ten fiscal years, when each gets the share of a tax year that it gets in its table."""
    mine = [getattr(parts_in(year), part) for year in YEARS]
    first, second = PENN_WHARTON_FIRST_YEARS[part]
    growth = mine[1] / mine[0]
    share = first / (second - (growth - 1.0) * first)
    return sum(mine) - (1.0 - share) * mine[-1]


def test_the_methods_document_gives_todays_figures():
    """The section on the larger deduction in docs/METHODOLOGY.md."""
    path = Path(__file__).resolve().parent.parent / "docs" / "METHODOLOGY.md"
    said = " ".join(path.read_text(encoding="utf-8").replace("**", "").split())
    over = create_keep_your_pay_act().parts_over(YEARS)
    score = sum(over.values())
    assert (
        f"The bill costs ${score:,.1f}B over FY2026–2035: ${over['standard_deduction']:,.1f}B for "
        f"the deduction, ${over['child_credit']:,.1f}B for the child credit and "
        f"${over['childless_credit']:.1f}B for workers without children, less "
        f"${-over['higher_rates']:,.1f}B from the higher rates."
    ) in said
    today, bill = standard_deduction.priced(2026, DEDUCTION_AND_RATES).itemizers[:2]
    assert f"{today:.1f} million itemize in 2026 under today's law and {bill:.1f} million" in said
    whole_years = _whole_bill_over_tax_years()
    assert f"Over calendar years 2026 to 2035 it costs ${whole_years:,.1f}B" in said
    first = parts_in(2026)
    assert f"takes back {-100 * first.response / first.rates:.1f}% of what they raise" in said
    moved = sum(_on_penn_whartons_timing(part) for part in TAX_CUTS)
    assert f"three tax cuts come to ${moved:,.1f}B" in said

    foundation, wharton = published_parts(PRESET_ID)
    credit = foundation.billions["child_credit"]
    assert (
        f"That is {100 * (1 - whole_years / foundation.total):.1f}% under Tax Foundation's, mostly "
        "because of the child credit, where Tax Foundation is "
        f"{100 * (credit / _over_tax_years('child_credit') - 1):.0f}% "
        f"over the calculator and {100 * (credit / wharton.billions['child_credit'] - 1):.0f}% over "
        "Penn Wharton."
    ) in said
    deduction = 100 * (
        1 - _over_tax_years("standard_deduction") / foundation.billions["standard_deduction"]
    )
    net_rates = _over_tax_years("rates") + _over_tax_years("response")
    rates = 100 * (net_rates / foundation.billions["higher_rates"] - 1)
    assert (
        f"The deduction is {deduction:.1f}% under Tax Foundation's, and the higher rates raise "
        f"{rates:.1f}% more."
    ) in said


def _three_tax_cuts(*years: int) -> float:
    """What the three tax cuts cost in fiscal ``years``, all of them from the first on."""
    over = create_keep_your_pay_act().parts_over(years)
    return sum(over[part] for part in TAX_CUTS)


def test_what_the_page_says_about_timing(text):
    first = _three_tax_cuts(2026)
    second = _three_tax_cuts(2026, 2027) - first
    assert f"${first:.0f}B and ${second:.0f}B" in text
    theirs = [sum(years) for years in zip(*PENN_WHARTON_FIRST_YEARS.values(), strict=True)]
    assert f"${theirs[0]:.0f}B in fiscal 2026 and ${theirs[1]:.0f}B in 2027" in text
    moved = sum(_on_penn_whartons_timing(part) for part in TAX_CUTS)
    penn = next(p for p in published_parts(PRESET_ID) if p.source.startswith("Penn"))
    cuts = sum(penn.billions[part] for part in TAX_CUTS)
    assert (
        f"my three tax cuts would come to ${moved / 1e3:.2f} trillion over the ten years, "
        f"and Penn Wharton has ${cuts / 1e3:.2f} trillion"
    ) in text
    said = " ".join(STANDARD_DEDUCTION_VALIDATION_SCENARIOS_COMPARE[ROW_ID]["limitations"])
    assert f"${moved:,.0f}B, against its ${cuts:,.0f}B" in said
    assert f"the calculator ${sum(parts_in(year).child_credit for year in YEARS):,.0f}B" in said
    # Timing is most of the distance to Penn Wharton's total for the whole bill.
    mine = create_keep_your_pay_act().parts_over(YEARS)
    distance = sum(mine.values()) - penn.total
    assert sum(mine[part] for part in TAX_CUTS) - moved > distance / 2


def test_what_the_page_says_about_the_response(text, result):
    lost = float(np.sum(result.behavioral_offset))
    assert f"takes ${lost:.0f}B off what the rates would raise" in text


def test_what_the_page_says_about_other_credits(text, monkeypatch):
    """If nobody lost a credit such as the one for child care, the deduction would cost more."""
    priced = standard_deduction._priced.__wrapped__
    years = YEARS
    now = sum(priced(year, DEDUCTION_AND_RATES, EDITION).cost for year in years)
    groups = len(standard_deduction.refundable_share_by_class())
    monkeypatch.setattr(standard_deduction, "refundable_share_by_class", lambda: (1.0,) * groups)
    kept = sum(priced(year, DEDUCTION_AND_RATES, EDITION).cost for year in years)
    assert f"the larger deduction would cost {kept / now - 1:.1%} more" in text


def test_what_the_page_says_about_the_order_of_the_parts():
    """Priced before the child credit, the deduction costs less, because today's credit shrinks."""
    first = 0.0
    for year in YEARS:
        today = law_in(year, EDITION, RestOfLaw.TODAY)
        larger = replace(today, standard_deduction=DEDUCTION_AND_RATES.deductions(year, EDITION))
        higher = replace(larger, rates=DEDUCTION_AND_RATES.rates)
        first += standard_deduction.compare_laws(
            year,
            (today, larger, higher),
            standard_deduction.RestOfTheReturn.today(year),
            child_credit_ends=False,
        ).cost
    moved = sum(parts_in(year).standard_deduction for year in YEARS) - first
    assert f"${moved:.0f}B of my deduction would move to the child credit" in KeepYourPayPolicy.parts_note


def test_the_credits_of_a_family_do_not_depend_on_the_deduction():
    """The page adds up parts, so the credits must be those of their own modules."""
    childless = changes_by_family(childless_credit(), 2026)
    # Both credits are counted on the same families.
    assert childless["weight"].equals(families_in(2026)["weight"])
    total = float((childless["tax_change"] * childless["weight"]).sum()) / 1e9
    assert total == pytest.approx(-parts_in(2026).childless_credit)
    child = CHILD_CREDIT.changes_by_family(2026)
    total = float((child["tax_change"] * child["weight"]).sum()) / 1e9
    assert total == pytest.approx(-parts_in(2026).child_credit)
