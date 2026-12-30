"""The 2017 tax law, worked out on tax returns (``fiscal_model/law_of_2017.py``).

``planning/lanes/REVIEW_law_of_2017_from_returns.md`` fixed the method, its checks and the range
expected for every page and comparison before the first score. These tests hold both laws beside
CBO's own tables, a family worked out by hand, the parts to their sum, and the scores to the
amounts that the plan reports. The published tables are in ``test_tcja_published_amounts.py``.
"""

from __future__ import annotations

import csv
from collections.abc import Iterator
from itertools import pairwise
from pathlib import Path

import numpy as np
import pytest

from fiscal_model import law_of_2017 as law
from fiscal_model.app_data import PRESET_POLICIES
from fiscal_model.cbo_income_detail import series
from fiscal_model.edition import on_edition
from fiscal_model.estate import create_tcja_estate_extension
from fiscal_model.law_of_2017 import (
    CBO_ORDER,
    JOINT_COMMITTEE_ORDER,
    SALT_CAP_LIFTED,
    Target,
    parts_in,
    response_to_the_rates,
    totals,
)
from fiscal_model.preset_handler import create_policy_from_preset
from fiscal_model.preset_ids import label_for_preset_id
from fiscal_model.receipts_timing import into_fiscal_years
from fiscal_model.result_views import bill_parts_view
from fiscal_model.salt_itemizers import STATUSES, Returns, both_taxes, by_group
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.tcja import (
    ESTATE_PART,
    TCJA_PARTS,
    TCJAExtensionPolicy,
    create_tcja_extension,
    create_tcja_repeal_salt_cap,
)
from fiscal_model.validation.benchmark_sources import source_for
from fiscal_model.validation.bill_parts import LIST_PATH
from fiscal_model.validation.core import _KNOWN_LIMITATIONS_BY_POLICY_ID
from fiscal_model.validation.public_limitations import PUBLIC_LIMITATIONS
from fiscal_model.validation.scenarios import AMT_VALIDATION_SCENARIOS_COMPARE

ROOT = Path(__file__).resolve().parents[1]
FEB_2024, JAN_2025, FEB_2026 = "cbo_feb_2024", "cbo_jan_2025", "cbo_feb_2026"
PAGE_YEARS = range(2026, 2036)
PUBLISHED_YEARS = range(2025, 2035)


def _only(*switches: str, start_year: int = 2026) -> TCJAExtensionPolicy:
    """These parts of the law and no other."""
    every = (
        "extend_rate_cuts",
        "extend_standard_deduction",
        "keep_exemption_elimination",
        "extend_passthrough",
        "extend_ctc",
        "extend_estate",
        "extend_amt",
        "keep_salt_cap",
    )
    assert set(switches) <= set(every)
    chosen = {switch: switch in switches for switch in every}
    return create_tcja_extension(extend_all=False, start_year=start_year, **chosen)


def _rates_only(start_year: int = 2026) -> TCJAExtensionPolicy:
    return _only("extend_rate_cuts", start_year=start_year)


# ---------------------------------------------------------------------------
# Both laws beside CBO's tables
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("edition", (FEB_2024, JAN_2025))
@pytest.mark.parametrize("year", (2025, 2026))
def test_the_tax_under_each_law_is_close_to_cbos(edition: str, year: int):
    """CBO's table has the 2017 law in 2025 and the older one in 2026.

    Here the tax is 0.4% to 1.1% over it.
    """
    here = totals(edition, year).before_credits
    assert 1.004 < here / series(edition, "rev_iit_tax_before_credits")[year] < 1.0115


def test_the_child_credits_differ_by_what_cbos_tables_say():
    """The cost of a part is the difference between two credits, and CBO's is $78B."""
    here = totals(JAN_2025, 2025).child_credit - totals(JAN_2025, 2026).child_credit
    cbo = series(JAN_2025, "rev_iit_child_tax_credit")
    assert here == pytest.approx(cbo[2025] - cbo[2026], rel=0.05)


def test_the_note_on_the_page_has_both_amounts_of_the_minimum_tax():
    """The method leaves out most of what the older minimum tax adds back, so it is low."""
    here = totals(JAN_2025, 2026).minimum_tax
    cbo = series(JAN_2025, "rev_iit_tax_amt")[2026]
    assert (
        f"In 2026 the older tax comes to ${here:.0f}B on the tax returns I use and to "
        f"${cbo:.0f}B in CBO's projection of January 2025."
    ) in TCJAExtensionPolicy.parts_note


def test_the_2017_law_does_not_end_in_a_projection_made_after_july_2025():
    with pytest.raises(ValueError, match="does not end"):
        law.older_law(FEB_2026, 2026)
    with on_edition(FEB_2026):
        assert law.edition_of_the_older_law() == JAN_2025
    with on_edition(FEB_2024):
        assert law.edition_of_the_older_law() == FEB_2024


# ---------------------------------------------------------------------------
# A family by hand
# ---------------------------------------------------------------------------


def _couple(income: float) -> tuple[Returns, np.ndarray]:
    """A couple with two children, pay of ``income`` and nothing to list."""
    nothing = by_group(np.zeros(1))
    who = Returns(
        status=np.array([STATUSES.index("joint")]),
        count=by_group(np.ones(1)),
        income=by_group(np.array([income])),
        people=by_group(np.array([4.0])),
        age_amount=nothing,
        gains_share=nothing,
        business_share=nothing,
        taxes_center=nothing,
        taxes_spread=nothing,
        others_center=nothing,
        others_spread=nothing,
        gift_chance=nothing,
        gift_share=nothing,
    )
    return who, who.income


def _owed(one: law.FamilyLaw, income: float) -> tuple[float, float]:
    """``(tax before credits, child credit with its refund)`` for the couple."""
    who, earned = _couple(income)
    _, regular, minimum = both_taxes(one.tax.of(who.status), who, earned, taxes=0.0, others=0.0)
    before = np.maximum(regular, minimum)
    credit = one.child_credit
    used, refund = credit.split(
        before,
        earned,
        by_group(np.array([2.0])),
        by_group(np.zeros(1)),
        by_group(np.array(credit.phase_out)[who.status]),
    )
    return before.item(), (used + refund).item()


def test_a_couple_with_two_children_by_hand():
    """$100,000 of pay in 2026, with the amounts of CBO's table of January 2025."""
    joint = STATUSES.index("joint")
    older, kept = law.older_law(JAN_2025, 2026), law.law_of_2017(JAN_2025, 2026)

    # The older law: the standard deduction, four exemptions, then 10 and 15 percent.
    deduction, exemption = older.tax.standard_deduction[joint], older.tax.exemption
    first = older.tax.brackets[1][joint]
    taxable = 100_000.0 - deduction - 4 * exemption
    assert older.tax.rates[:2] == (0.10, 0.15)
    tax, credit = _owed(older, 100_000.0)
    assert tax == pytest.approx(0.10 * first + 0.15 * (taxable - first))
    assert credit == 2 * 1_000.0

    # The 2017 law: the larger deduction, no exemption, then 10 and 12 percent.
    deduction, first = kept.tax.standard_deduction[joint], kept.tax.brackets[1][joint]
    taxable = 100_000.0 - deduction
    assert kept.tax.exemption == 0.0
    assert kept.tax.rates[:2] == (0.10, 0.12)
    kept_tax, kept_credit = _owed(kept, 100_000.0)
    assert kept_tax == pytest.approx(0.10 * first + 0.12 * (taxable - first))
    assert kept_credit == 2 * 2_000.0

    # Most of what this family gains is the larger credit.
    assert (tax - credit) - (kept_tax - kept_credit) == pytest.approx(2_276.0, abs=1.0)


def test_a_refund_follows_earnings_and_the_older_credit_ends_at_a_lower_income():
    older, kept = law.older_law(JAN_2025, 2026), law.law_of_2017(JAN_2025, 2026)
    # With $20,000 the couple owes nothing, and 15 percent of the pay above a line comes back.
    assert _owed(older, 20_000.0) == (0.0, pytest.approx(min(0.15 * (20_000 - 3_000), 2_000.0)))
    assert _owed(kept, 20_000.0) == (0.0, pytest.approx(0.15 * (20_000 - 2_500)))
    # The older credit falls by $50 for each $1,000 above $110,000, the 2017 law's above $400,000.
    assert _owed(older, 120_000.0)[1] == pytest.approx(2_000.0 - 500.0)
    assert _owed(older, 150_000.0)[1] == 0.0
    assert _owed(kept, 400_000.0)[1] == 4_000.0
    assert _owed(kept, 420_000.0)[1] == pytest.approx(4_000.0 - 1_000.0)


# ---------------------------------------------------------------------------
# The parts and their sum
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("year", (2026, 2031))
def test_the_order_moves_money_between_the_parts_and_not_the_sum(year: int):
    whole = totals(JAN_2025, year, CBO_ORDER).tax - totals(JAN_2025, year).tax
    first_to_last = dict(parts_in(JAN_2025, year, CBO_ORDER))
    last_to_first = dict(parts_in(JAN_2025, year, CBO_ORDER[::-1]))
    for parts in (first_to_last, last_to_first):
        assert sum(part.static for part in parts.values()) == pytest.approx(whole)
    # Relief from the minimum tax is worth little until the regular tax is lower.
    moved = {part: first_to_last[part].static - last_to_first[part].static for part in CBO_ORDER}
    assert moved["amt_relief"] < -20.0 and moved["rate_cuts"] > 20.0, moved


def test_nothing_changes_while_the_law_is_in_force():
    for _, part in parts_in(JAN_2025, 2025, cap_lifted=True):
        assert (part.static, part.response) == (0.0, 0.0)


def test_only_the_lower_rates_have_a_response_and_it_brings_some_tax_back():
    parts = dict(parts_in(JAN_2025, 2026, cap_lifted=True))
    rates = parts.pop("rate_cuts")
    # A response has the sign of the change that it shrinks.
    assert 0.15 * rates.static < rates.response < 0
    assert -rates.response == pytest.approx(response_to_the_rates(JAN_2025, 2026))
    assert all(part.response == 0.0 for part in parts.values())


def test_a_partial_extension_stacks_only_its_own_parts():
    whole, rates = create_tcja_extension(), _rates_only()
    assert list(rates.parts_over(PAGE_YEARS)) == ["rate_cuts"]
    # The rates come first in the whole law too, so they cost the same in both.
    assert rates.parts_over(PAGE_YEARS)["rate_cuts"] == pytest.approx(
        whole.parts_over(PAGE_YEARS)["rate_cuts"]
    )
    # Without the limits on itemized deductions the cap is gone too, so nothing is added for it.
    without_limits = create_tcja_extension(extend_all=False, keep_salt_cap=False)
    parts = without_limits.parts_over(PAGE_YEARS)
    assert "itemized_limits" not in parts and SALT_CAP_LIFTED not in parts
    assert not without_limits.lifts_salt_cap


def test_lifting_the_cap_comes_last_and_leaves_the_other_parts_alone():
    whole = create_tcja_extension().parts_over(PAGE_YEARS)
    lifted = create_tcja_repeal_salt_cap().parts_over(PAGE_YEARS)
    assert list(whole) == [part.key for part in TCJA_PARTS]
    assert list(lifted) == [*whole, SALT_CAP_LIFTED]
    for part, cost in whole.items():
        assert lifted[part] == pytest.approx(cost), part


@pytest.fixture
def fine_cells(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Thirty cells of deductions on each side, where the method has eight."""
    cached = (law._rows, law._taxed, law.totals, law.response_to_the_rates, law.parts_in)

    def forget() -> None:
        for function in cached:
            function.cache_clear()

    monkeypatch.setattr(
        law, "_EDGES", np.concatenate([[-np.inf], np.linspace(-2.2, 3.0, 29), [np.inf]])
    )
    forget()
    yield
    forget()


def _costs(edition: str, year: int) -> dict[str, float]:
    """What each part adds to the deficit for one tax year."""
    return {
        name: part.response - part.static
        for name, part in parts_in(edition, year, cap_lifted=True)
    }


@pytest.fixture(scope="module")
def costs_of_2026() -> dict[str, float]:
    return _costs(JAN_2025, 2026)


def test_eight_cells_of_deductions_give_what_thirty_give(costs_of_2026, fine_cells):
    fine = _costs(JAN_2025, 2026)
    assert sum(costs_of_2026.values()) == pytest.approx(sum(fine.values()), rel=0.01)
    for name, cost in fine.items():
        assert costs_of_2026[name] == pytest.approx(cost, rel=0.02), name


def test_a_year_after_the_projection_keeps_each_parts_recent_growth():
    """The pages' ten years reach 2036 on the day CBO's next projection goes live."""
    before, last, later = (
        dict(parts_in(JAN_2025, year, cap_lifted=True)) for year in (2032, 2035, 2037)
    )
    for name, part in last.items():
        growth = (part.static / before[name].static) ** (1 / 3)
        assert later[name].static == pytest.approx(part.static * growth**2), name
        assert (later[name].response == 0.0) is (part.response == 0.0), name


def test_a_tax_years_costs_are_the_parts_before_they_are_timed():
    """"Who pays" weighs the lifted cap by these, because its tables are about one year."""
    policy = create_tcja_repeal_salt_cap()
    costs = policy.costs_of_a_tax_year(2027)
    assert list(costs) == list(policy.parts_over(PAGE_YEARS))
    income_tax = _costs(JAN_2025, 2027)
    for name, cost in costs.items():
        if name != ESTATE_PART:
            assert cost == pytest.approx(income_tax[name]), name
    # The tax on the deaths of 2027 is paid in fiscal 2028, and on those of 2035 in 2036.
    assert costs[ESTATE_PART] == pytest.approx(policy.parts_over((2028,))[ESTATE_PART])
    assert policy.costs_of_a_tax_year(2035)[ESTATE_PART] > costs[ESTATE_PART]


# ---------------------------------------------------------------------------
# The scores that the plan reports
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("preset_id", "score"),
    [
        ("tcja-full-extension", 3385.9),
        ("tcja-extension-no-salt-cap", 4737.3),
        ("tcja-rates-only", 2328.7),
        ("estate-extend-tcja", 158.3),
    ],
)
def test_the_pages_show_what_the_plan_reports(february_2026, preset_id: str, score: float):
    policy = create_policy_from_preset(
        PRESET_POLICIES[label_for_preset_id(preset_id)], start_year=2026
    )
    result = FiscalPolicyScorer(start_year=2026).score_policy(policy, dynamic=False)
    assert result.total_10_year_cost == pytest.approx(score, abs=0.1)


@pytest.mark.parametrize(
    "build", (create_tcja_extension, create_tcja_repeal_salt_cap, _rates_only)
)
def test_the_parts_beside_a_score_add_up_to_it_every_year(february_2026, build):
    policy = build()
    result = FiscalPolicyScorer(start_year=2026).score_policy(policy, dynamic=False)
    for year, scored in zip(result.years, result.final_deficit_effect, strict=True):
        assert float(scored) == pytest.approx(policy.fiscal_year_cost(int(year))), year
    breakdown = policy.get_component_breakdown()
    assert sum(part["ten_year_cost"] for part in breakdown.values()) == pytest.approx(
        result.total_10_year_cost
    )


#: The Congressional Research Service's order and years, on the projection its table used.
#: Billions of dollars for 2025-2034: the calculator, then the Service.
BESIDE_THE_SERVICE = {
    "rate_cuts": (1971.0, 2158.7),
    "ctc_expansion": (643.5, 735.3),
    "amt_relief": (1219.0, 1357.1),
    "standard_deduction": (1046.5, 1251.0),
    "itemized_limits": (-1005.2, -1244.3),
    "exemption_elimination": (-1831.7, -1717.5),
    "passthrough_deduction": (730.2, 684.2),
    ESTATE_PART: (129.7, 166.9),
}


def test_each_part_beside_the_congressional_research_service():
    """A record of the gaps, not a limit on them. The plan has the reasons that were found."""
    with on_edition(FEB_2024):
        here = create_tcja_extension(start_year=2025).parts_over(PUBLISHED_YEARS)
    assert {key: round(cost, 1) for key, cost in here.items()} == {
        key: cost for key, (cost, _) in BESIDE_THE_SERVICE.items()
    }
    published = {
        row["part"]: float(row["billions"])
        for row in _bill_parts()
        if row["preset_id"] == "tcja-full-extension"
    }
    assert sorted(published.values()) == sorted(cost for _, cost in BESIDE_THE_SERVICE.values())


#: The rows of the table in ``docs/METHODOLOGY.md``, in its order.
ROWS_OF_THE_METHODS_DOCUMENT = {
    "rate_cuts": "Lower tax rates",
    "ctc_expansion": "Larger child tax credit",
    "amt_relief": "Higher AMT exemption",
    "standard_deduction": "Larger standard deduction",
    "itemized_limits": "Limits on itemized deductions, SALT cap included",
    "exemption_elimination": "No personal exemptions",
    "passthrough_deduction": "Business income deduction",
    ESTATE_PART: "Larger estate and gift exemption",
}


def _whole(amount: float) -> str:
    return f"{'-' if amount < 0 else ''}${abs(amount):,.0f}B"


def test_the_methods_document_has_these_parts():
    """The table with both spans of years, and what it sets the total beside."""
    with on_edition(FEB_2024):
        law = create_tcja_extension(start_year=2025)
        here = law.parts_over(PUBLISHED_YEARS)
        beside_yale = sum(
            sum(cost for part, cost in law.parts_over((year,)).items() if part != ESTATE_PART)
            for year in range(2028, 2033)
        )
    page = create_tcja_extension(start_year=2026).parts_over(range(2026, 2036))
    document = (ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8")
    for part, name in ROWS_OF_THE_METHODS_DOCUMENT.items():
        row = [here[part], BESIDE_THE_SERVICE[part][1], page[part]]
        assert f"| {name} | {' | '.join(map(_whole, row))} |" in document, part
    totals_ = [sum(here.values()), sum(cost for _, cost in BESIDE_THE_SERVICE.values()), sum(page.values())]
    assert f"| **Total** | {' | '.join(f'**{_whole(total)}**' for total in totals_)} |" in document
    assert f"where this method has {_whole(beside_yale)}." in " ".join(document.split())


def test_the_minimum_tax_relief_is_worth_more_inside_the_law_than_alone():
    """The archived page prices it alone, and CBO counted it inside the law.

    The texts that say so quote both amounts, so they have to change with them.
    """
    with on_edition(FEB_2024):
        alone, after_the_rates = (
            _only(*switches, start_year=2025).parts_over(PUBLISHED_YEARS)["amt_relief"]
            for switches in (("extend_amt",), ("extend_amt", "extend_rate_cuts"))
        )
    inside, published = BESIDE_THE_SERVICE["amt_relief"]
    assert round(alone, 1) == 414.6
    # The lower rates are all of the difference.
    assert after_the_rates == pytest.approx(inside, abs=0.1)

    row = AMT_VALIDATION_SCENARIOS_COMPARE["extend_tcja_amt"]
    assert row["expected_10yr"] == published
    assert f"${alone:,.1f}B on its own and to ${inside:,.1f}B inside the whole law" in " ".join(
        row["limitations"]
    )
    record = source_for("extend_tcja_amt")
    assert record is not None
    assert f"${alone:,.0f}B alone and to ${inside:,.0f}B inside the law" in record.scope_differs
    page = " ".join(PUBLIC_LIMITATIONS["amt-extend-tcja-relief"])
    assert f"gives ${inside:,.0f}B, where CBO has ${published:,.0f}B." in page
    assert f"the relief comes to ${alone:,.0f}B on its own" in page


def _relief_of_2025(parts: tuple[str, ...]) -> float:
    """What the 2025 law's relief from the minimum tax costs over the published years."""
    by_year = [
        (dict(parts_in(JAN_2025, year, parts, Target.ACT_OF_2025))["amt_relief"],)
        for year in PUBLISHED_YEARS
    ]
    static, response = into_fiscal_years(by_year, in_force_before=False)
    return float((response - static).sum())


def test_the_relief_grows_more_between_two_projections_than_the_official_estimates_did():
    """What ``docs/METHODOLOGY.md`` says about the line of the 2025 law."""
    with on_edition(JAN_2025):
        newer = create_tcja_extension(start_year=2025).parts_over(PUBLISHED_YEARS)["amt_relief"]
        alone, line = _relief_of_2025(("amt_relief",)), _relief_of_2025(JOINT_COMMITTEE_ORDER)
    older, cbo = BESIDE_THE_SERVICE["amt_relief"]
    committee = 1362.81
    text = " ".join((ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8").split())
    assert (
        f"The relief from the minimum tax comes to ${line:,.1f}B in that order, {line / committee - 1:.1%} over "
        f"the Committee's ${committee:,.1f}B. Alone it would come to ${alone:,.1f}B."
    ) in text
    assert f"the 2017 law's relief grows by {newer / older - 1:.1%} on these returns" in text
    assert f"are {committee / cbo - 1:.1%} apart" in text


def test_the_column_on_the_services_years_stays_when_the_page_moves_a_year():
    """With CBO's next projection the page starts in 2027. The Service's figures start in 2026."""
    views = []
    for start in (2026, 2027):
        policy = create_tcja_extension(start_year=start)
        result = FiscalPolicyScorer(start_year=start).score_policy(policy)
        views.append(bill_parts_view("tcja-full-extension", policy, result))
    assert [view["years"] for view in views] == ["2026-2035", "2027-2036"]
    assert [view["sources"][0]["starts"] for view in views] == [2026, 2026]
    now, later = ({row["name"]: row["same_years"] for row in view["rows"]} for view in views)
    assert now == later
    assert sum(amount for (amount,) in now.values()) == pytest.approx(2903.1, abs=0.1)


def _bill_parts() -> list[dict[str, str]]:
    with LIST_PATH.open(encoding="utf-8") as fh:
        return list(csv.DictReader(line for line in fh if not line.startswith("#")))


def test_yales_budget_lab_gets_the_same_income_tax_from_its_own_returns():
    """Yale's table of April 12, 2024, "Full Extension: Conventional Revenue Score".

    Its rows for the income tax over fiscal 2028-2032, after the first years, when each
    model has its own delay. Its page is
    https://budgetlab.yale.edu/research/full-extension-conventional-revenue-score.
    """
    yale = {
        "rates": (218, 225, 234, 244, 254),
        "child credit": (86, 87, 89, 90, 92),
        "minimum tax": (135, 142, 149, 157, 164),
        "standard deduction": (122, 126, 132, 137, 143),
        "itemized deductions": (-120, -128, -133, -138, -145),
        "exemptions": (-209, -214, -224, -232, -241),
        "business income": (66, 67, 68, 70, 72),
    }
    with on_edition(FEB_2024):
        policy = create_tcja_extension(start_year=2025)
        for i, year in enumerate(range(2028, 2033)):
            parts = policy.parts_over((year,))
            here = sum(cost for key, cost in parts.items() if key != ESTATE_PART)
            # The page and the record of the comparison say that every year is within 4%.
            assert here == pytest.approx(sum(row[i] for row in yale.values()), rel=0.04), year
    record = " ".join(_KNOWN_LIMITATIONS_BY_POLICY_ID["tcja_full_extension"])
    assert "are within 4% of the calculator's from 2028 to 2032" in record
    assert any("within 4% of mine" in text for text in PUBLIC_LIMITATIONS["tcja-full-extension"])


# ---------------------------------------------------------------------------
# The 2025 law and the estate tax
# ---------------------------------------------------------------------------


def test_the_2025_law_keeps_the_rates_and_raises_the_deduction_and_the_credit():
    kept = dict(parts_in(JAN_2025, 2026, JOINT_COMMITTEE_ORDER))
    enacted = dict(parts_in(JAN_2025, 2026, JOINT_COMMITTEE_ORDER, Target.ACT_OF_2025))
    # Its lowest brackets rose by a year more, so its rates cost a little more.
    assert 1.0 < enacted["rate_cuts"].static / kept["rate_cuts"].static < 1.05
    assert enacted["standard_deduction"].static < kept["standard_deduction"].static
    assert enacted["ctc_expansion"].static < kept["ctc_expansion"].static
    # Its deduction for older people is on the line for the exemptions, so that line raises less.
    assert enacted["exemption_elimination"].static < kept["exemption_elimination"].static


def test_the_estate_extension_starts_a_year_late_and_follows_cbos_receipts():
    """The tax on a death in 2026 is due nine months later, in fiscal 2027."""
    with on_edition(FEB_2026):
        estate = create_tcja_estate_extension(start_year=2026)
        effects = [estate.receipts_effect(year) for year in PAGE_YEARS]
    assert effects[0] == 0.0
    assert all(later < earlier < 0 for earlier, later in pairwise(effects[1:]))
    assert -sum(effects) == pytest.approx(158.3, abs=0.1)
