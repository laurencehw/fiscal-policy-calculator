"""The Working Americans' Tax Cut Act: what the bill says, its two pages, and their comparisons.

S. 4083 and H.R. 7937 of the 119th Congress. The method of the tax cut is in
``tests/test_tax_exemption.py``, the method of the surtax in
``tests/test_surtax_response.py``, and the reasons in
``planning/lanes/REVIEW_congress_exemption.md``.
"""

from __future__ import annotations

import math
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import api
from fiscal_model import FiscalPolicyScorer, surtax, tax_exemption
from fiscal_model import cbo_tax_parameters as cbo
from fiscal_model.app_data import CBO_SCORE_MAP
from fiscal_model.cbo_income_detail import income_per_return_growth, series
from fiscal_model.distribution_laws import first_year_in_force, todays_law_on_file_incomes
from fiscal_model.microsim.engine import IncomeTaxLimit, MicroTaxCalculator
from fiscal_model.package_interactions import KIND_NO_OVERLAP, pair_kind
from fiscal_model.policies import IncomeSurtaxPolicy
from fiscal_model.preset_ids import LABEL_BY_PRESET_ID
from fiscal_model.receipts_timing import is_on_gains
from fiscal_model.surtax import create_working_americans_surtax
from fiscal_model.tax_exemption import (
    WORKING_AMERICANS_LIMIT,
    IncomeTaxLimitPolicy,
    create_working_americans_tax_cut,
)
from fiscal_model.validation import cached_default_scorecard
from fiscal_model.validation.public_limitations import PUBLIC_LIMITATIONS

pytestmark = pytest.mark.usefixtures("february_2026")

TAX_CUT = "working-americans-tax-cut"
SURTAX = "working-americans-surtax"
FACTORIES = {TAX_CUT: create_working_americans_tax_cut, SURTAX: create_working_americans_surtax}
ROWS = {TAX_CUT: "tf2026_income_tax_limit", SURTAX: "tf2026_agi_surtax_5_10_12"}


@cache
def _scored(preset_id: str):
    policy = FACTORIES[preset_id]()
    result = FiscalPolicyScorer(start_year=2026, use_real_data=True).score_policy(
        policy, dynamic=False
    )
    return policy, result


def _by_year(preset_id: str) -> dict[int, float]:
    result = _scored(preset_id)[1]
    deficit = result.static_deficit_effect + result.behavioral_offset
    return dict(zip(map(int, result.years), map(float, deficit), strict=True))


def _ten_years(preset_id: str) -> float:
    return sum(_by_year(preset_id).values())


def _text(preset_id: str) -> str:
    return " ".join(PUBLIC_LIMITATIONS[preset_id])


def _methods_document() -> str:
    path = Path(__file__).resolve().parent.parent / "docs" / "METHODOLOGY.md"
    return " ".join(path.read_text(encoding="utf-8").replace("**", "").split())


# ---------------------------------------------------------------------------
# The bill
# ---------------------------------------------------------------------------


def test_the_surtaxs_terms_are_the_bills():
    """Section 3 of S. 4083: 5, 10 and 12 percent, from 2026, on amounts that follow the CPI-U."""
    act = create_working_americans_surtax()
    assert isinstance(act, IncomeSurtaxPolicy)
    assert act.first_taxed_year() == 2026
    assert act.income_measure == "agi"
    assert act.threshold_indexation == "cpi_u"

    steps = act.steps_in_year(2026)
    single = [(floors["single"], points) for floors, points in steps]
    joint = [floors["joint"] for floors, _ in steps]
    assert single == [
        (1_000_000, pytest.approx(0.05)),
        (2_000_000, pytest.approx(0.05)),
        (5_000_000, pytest.approx(0.02)),
    ]
    assert joint == [1_500_000, 3_000_000, 7_500_000]

    prices = cbo.price_factor("cbo_feb_2026", 2026, 2035, index=cbo.CPI_U)
    assert act.steps_in_year(2035)[0][0]["single"] == pytest.approx(1_000_000 * prices)


def test_the_two_parts_never_reach_the_same_person():
    """The tax cut ends far below the first line of the surtax, so the two amounts add up."""
    highest = max(WORKING_AMERICANS_LIMIT.exemptions(2026)) * WORKING_AMERICANS_LIMIT.reach
    assert highest == pytest.approx(161_000)
    assert highest < create_working_americans_surtax().affected_income_threshold


# ---------------------------------------------------------------------------
# The pages and their comparisons
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("preset_id", "kind"), [(TAX_CUT, IncomeTaxLimitPolicy), (SURTAX, IncomeSurtaxPolicy)]
)
def test_the_page_scores_its_own_part(preset_id, kind):
    policy, _ = api._build_preset_policy(LABEL_BY_PRESET_ID[preset_id], start_year=2026)
    assert isinstance(policy, kind)
    assert policy == FACTORIES[preset_id]()


def _over_tax_years(preset_id: str) -> float:
    """Ten whole tax years, 2026 to 2035, whenever their money arrives."""
    tax_years = _scored(preset_id)[1].tax_years
    return float((tax_years.response - tax_years.static).sum())


def test_the_scores_are_those_of_the_plan():
    """The surtax: section 9 of the plan, and ``planning/lanes/REVIEW_income_tax_timing.md`` for
    its fiscal years. The tax cut: ``planning/lanes/REVIEW_who_can_claim.md``."""
    assert _over_tax_years(TAX_CUT) == pytest.approx(1_467.7, abs=0.1)
    assert _over_tax_years(SURTAX) == pytest.approx(-771.1, abs=0.05)
    assert _ten_years(TAX_CUT) == pytest.approx(1_416.4, abs=0.05)
    assert _ten_years(SURTAX) == pytest.approx(-781.3, abs=0.05)


@pytest.mark.parametrize("preset_id", [TAX_CUT, SURTAX])
def test_the_comparison_runs_the_page(preset_id):
    """On calendar years, because Tax Foundation's estimate has them."""
    row = next(
        entry
        for entry in cached_default_scorecard().entries
        if entry.policy_id == ROWS[preset_id]
    )
    assert row.scored_window == "CY2026-2035"
    assert row.model_10yr_billions == pytest.approx(_over_tax_years(preset_id), abs=0.05)
    assert row.official_10yr_billions == CBO_SCORE_MAP[LABEL_BY_PRESET_ID[preset_id]]["official_score"]
    assert not row.calibrated_to_target


def test_what_the_two_parts_come_to_together():
    """Both pages give the bill's total, which no single page can show."""
    mine = _ten_years(TAX_CUT) + _ten_years(SURTAX)
    published = sum(CBO_SCORE_MAP[LABEL_BY_PRESET_ID[i]]["official_score"] for i in (TAX_CUT, SURTAX))
    assert round(mine, -1) == 640
    for preset_id in (TAX_CUT, SURTAX):
        said = _text(preset_id)
        assert "This is one part of the bill." in said
        assert "add about $640B to the deficit" in said
        assert f"Tax Foundation has ${published:.0f}B" in said


def test_what_the_pages_say_about_single_years():
    cut, surtax_ = _by_year(TAX_CUT), _by_year(SURTAX)
    assert f"I have ${cut[2026]:.0f}B and ${cut[2027]:.0f}B" in _text(TAX_CUT)
    assert (
        f"raises ${-surtax_[2026]:.0f}B in fiscal 2026 and only ${-surtax_[2027]:.0f}B in 2027"
    ) in _text(SURTAX)
    assert f"In 2028 it raises ${-surtax_[2028]:.0f}B" in _text(SURTAX)


def test_what_the_page_says_about_children(monkeypatch):
    """With 50% more children in families with one parent, the cut costs a little less."""
    in_survey = tax_exemption.survey_families
    one_parent = tax_exemption.returns_of_2023().status == tax_exemption._HEAD

    def with_more_children(year):
        shares, children = in_survey(year)
        return shares, np.where(one_parent[:, None], 1.5, 1.0) * children

    monkeypatch.setattr(tax_exemption, "survey_families", with_more_children)
    caches = (tax_exemption._tax_cut, tax_exemption.share_of_other_credits)
    for cached in caches:
        cached.cache_clear()
    with_more = tax_exemption.tax_cut(2026, WORKING_AMERICANS_LIMIT).cost
    monkeypatch.undo()
    for cached in caches:
        cached.cache_clear()
    less = tax_exemption.tax_cut(2026, WORKING_AMERICANS_LIMIT).cost - with_more
    assert f"cost about ${less:.1f}B a year less" in _text(TAX_CUT)
    assert f"the limit costs ${less:.1f}B a year less" in _methods_document()


def test_what_the_page_says_about_lost_credits(monkeypatch):
    """No other credit is lost when all of it is paid out."""
    edition = "cbo_feb_2026"
    score = _over_tax_years(TAX_CUT)
    keeps_all = tuple(min(share, 1.0) for share in tax_exemption.share_of_other_credits(edition))
    monkeypatch.setattr(tax_exemption, "refundable_share_by_class", lambda: keeps_all)
    # Past the cache, so that no other test sees these results.
    cost = sum(
        tax_exemption._tax_cut.__wrapped__(year, WORKING_AMERICANS_LIMIT, edition).cost
        for year in range(2026, 2036)
    )
    more = 100 * (cost / score - 1)
    assert f"the tax cut would cost {more:.1f}% more" in _text(TAX_CUT)
    assert f"the limit in the section above {more:.1f}% more" in _methods_document()


def test_the_methods_document_gives_todays_figures():
    """The section on the limit in docs/METHODOLOGY.md."""
    said = _methods_document()
    cut, surtax_ = _ten_years(TAX_CUT), -_ten_years(SURTAX)
    whole_years = _over_tax_years(TAX_CUT)
    assert f"The limit costs ${cut:,.1f}B over FY2026–2035" in said
    assert f"Over calendar years 2026 to 2035 it costs ${whole_years:,.1f}B" in said
    assert f"The bill's surtax raises ${surtax_:,.1f}B here" in said
    assert f"the whole bill adds ${cut - surtax_:,.1f}B to the deficit by these scores" in said

    first = tax_exemption.tax_cut(2026, WORKING_AMERICANS_LIMIT)
    assert f"it lowers the tax of {first.winners:.1f} million returns" in said
    assert (
        f"The child credit of 2026 comes to ${first.child_credit:.1f}B, "
        f"of which ${first.child_credit_refunds:.1f}B is paid as a refund"
    ) in said

    cbo_tax = series("cbo_feb_2026", "rev_iit_tax_before_credits")
    furthest = max(
        abs(sum(tax_exemption.tax_cut(year, WORKING_AMERICANS_LIMIT).tax_before_credits)
            / cbo_tax[year] - 1)
        for year in range(2026, 2036)
    )
    assert f"comes within {furthest:.1%} of CBO's projection in every year" in said

    published = CBO_SCORE_MAP[LABEL_BY_PRESET_ID[TAX_CUT]]["official_score"]
    assert f"[${published:,.1f}B](https://taxfoundation.org/" in said
    assert f"from 3.7% under it to {1 - whole_years / published:.1%}" in said


def test_what_the_surtax_raises_with_the_budget_labs_response(monkeypatch):
    """Long-term gains fall by exp(-0.62 / 0.238 x the change in their rate), other income stays.

    ``src/behavior/kg/62.R`` in the Budget Lab's Tax-Simulator repository, as in
    ``tests/test_millionaires_surtax_act.py``.
    """

    def kept(self, bracket, years_since_start):
        added = self._reform_rate(bracket) - bracket.effective_rate
        return 1 - bracket.long_term_share * (1 - math.exp(-0.62 / 0.238 * added))

    monkeypatch.setattr(surtax._GainsUnderSurtax, "_realizations_ratio", kept)
    monkeypatch.setattr(surtax._GainsUnderSurtax, "stock_ratio", lambda self, *_, **__: 1.0)
    _, result = _scored.__wrapped__(SURTAX)
    _, lost_on_gains = result.tax_years.fiscal_years(is_on_gains)
    raised = float(result.static_revenue_effect.sum() - lost_on_gains.sum())
    assert f"gives ${raised / 1_000:.2f} trillion" in _text(SURTAX)


def test_a_package_with_both_parts_is_their_sum():
    """Nobody is reached by both, so Build has no overlap to take off."""
    assert pair_kind(TAX_CUT, SURTAX) == KIND_NO_OVERLAP
    # A cut in the rates reaches the same people, and nothing here scores the two at once.
    assert pair_kind(TAX_CUT, "middle-class-rate-cut-2pp") is None


# ---------------------------------------------------------------------------
# "Who pays"
# ---------------------------------------------------------------------------


def _families(**columns: list[float]) -> pd.DataFrame:
    n = len(next(iter(columns.values())))
    names = (
        "wages", "interest_income", "dividend_income", "capital_gains",
        "social_security", "unemployment", "children", "married", "dependent_count",
    )
    frame = pd.DataFrame({name: np.zeros(n) for name in names})
    frame["weight"] = 1.0
    frame["age_head"] = 45
    for name, values in columns.items():
        frame[name] = values
    if "agi" not in columns:
        frame["agi"] = frame["wages"]
    return frame


def test_the_limit_on_each_family():
    """No tax below the exemption, 25.5% of the income above it, and no change past its reach."""
    limit = IncomeTaxLimit(
        rate=0.255, reach=1.75, joint=92_000.0, head_of_household=64_400.0, other=46_000.0
    )
    families = _families(
        wages=[46_000.0, 60_000.0, 81_000.0, 92_000.0, 100_000.0, 64_000.0],
        married=[0, 0, 0, 1, 1, 0],
        dependent_count=[0, 0, 0, 0, 0, 1],
    )
    calculator = MicroTaxCalculator(year=2026)
    today = calculator.calculate(families)["final_tax"].to_numpy()
    after = calculator.apply_reform(families, {"income_tax_limit": limit})["final_tax"].to_numpy()

    assert after[0] == after[3] == 0.0 < min(today[0], today[3])
    assert after[1] == pytest.approx(0.255 * 14_000)
    assert after[4] == pytest.approx(0.255 * 8_000)
    assert after[2] == today[2]
    assert after[5] <= today[5]


def test_untaxed_benefits_count_as_income_for_the_limit():
    """Two people with the same AGI: the one with untaxed benefits has less room below the line."""
    limit = IncomeTaxLimit(
        rate=0.255, reach=1.75, joint=92_000.0, head_of_household=64_400.0, other=46_000.0
    )
    families = _families(
        wages=[48_000.0, 48_000.0], agi=[48_000.0, 48_000.0], social_security=[0.0, 24_000.0]
    )
    most = MicroTaxCalculator(year=2026)._most_owed(families, limit)
    assert most[0] == pytest.approx(0.255 * 2_000)
    assert most[1] > most[0]


def test_todays_law_moves_to_the_files_incomes():
    """The file holds incomes of 2023, so every amount of 2026 is lowered by their growth."""
    law = todays_law_on_file_incomes(2026)
    growth = income_per_return_growth("cbo_feb_2026", 2023, 2026)
    assert growth > 1.1
    single, joint, head = law["std_deductions"]
    assert single * growth == pytest.approx(
        cbo.parameter("cbo_feb_2026", "tp_std_deduction_single", 2026)
    )
    assert joint == pytest.approx(2 * single, rel=0.01)
    assert head == pytest.approx(1.5 * single, rel=0.01)
    schedule = law["ordinary_schedule"]
    assert schedule["rates"] == sorted(schedule["rates"])
    assert len(schedule["single"]) == len(schedule["married"]) == len(schedule["rates"])
    assert schedule["single"][0] == 0.0
    assert law["ctc_amount"] * growth == pytest.approx(2_200)


@pytest.mark.parametrize("preset_id", [TAX_CUT, SURTAX])
def test_the_tables_are_for_the_first_year(preset_id):
    assert first_year_in_force(FACTORIES[preset_id]()) == 2026
