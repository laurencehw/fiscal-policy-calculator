"""The amounts a comparison gives as reasons for its gap come from its own run.

Five comparisons moved to the years of their published figure on December 28, 2026
(``planning/lanes/REVIEW_comparison_years.md``), and their texts name the years in
which the gap arises and how large it was before. A change to the calculator moves
those amounts, so each one is worked out again here and looked up in the text.
"""

from __future__ import annotations

import dataclasses
import re

import numpy as np
import pytest

from fiscal_model import corporate
from fiscal_model.edition import COMPARISON_EDITION, on_edition
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.spending_outlays import get_outlay_profile
from fiscal_model.validation import core, specialized_capital_gains
from fiscal_model.validation.benchmark_sources import source_for
from fiscal_model.validation.cbo_scores import KNOWN_SCORES
from fiscal_model.validation.scenarios import CORPORATE_VALIDATION_SCENARIOS
from fiscal_model.validation.scorecard import row_for

GAINS_ROWS = ("pwbm_39_with_stepup", "pwbm_39_no_stepup")


def _text(policy_id: str) -> str:
    return " ".join(row_for(policy_id).known_limitations)


def _published_by_year(policy_id: str, after: str) -> list[float]:
    """The ten yearly amounts that the row's source record copies from its table."""
    tail = source_for(policy_id).note.split(after)[1]
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", tail)[:10]]


def _option_run(policy_id: str, **changes):
    score = dataclasses.replace(KNOWN_SCORES[policy_id], **changes)
    policy = core.create_policy_from_score(score)
    return core.score_built_policy(core.scorer_for(score), policy)


@pytest.fixture(scope="module")
def gains_runs():
    """The runs behind the two Penn Wharton rows, as the scorecard makes them."""
    runs = {}
    build = specialized_capital_gains.build_validation_result

    def keep(**kwargs):
        runs[kwargs["policy_id"]] = kwargs["run"]
        return build(**kwargs)

    with pytest.MonkeyPatch.context() as patch, on_edition(COMPARISON_EDITION):
        patch.setattr(specialized_capital_gains, "build_validation_result", keep)
        for policy_id in GAINS_ROWS:
            specialized_capital_gains.validate_capital_gains_policy(policy_id, verbose=False)
    for policy_id, run in runs.items():
        assert run.final_deficit_effect.sum() == pytest.approx(
            row_for(policy_id).model_10yr_billions
        )
    return runs


def test_the_gain_kept_until_death_costs_most_in_the_first_two_years(gains_runs) -> None:
    text = _text("pwbm_39_with_stepup")
    loss = gains_runs["pwbm_39_with_stepup"].final_deficit_effect
    published = -np.array(_published_by_year("pwbm_39_with_stepup", "in billions: "))
    assert (
        f"In FY2022 and FY2023 the calculator loses ${loss[:2].sum():.1f}B and Penn "
        f"Wharton ${published[:2].sum():.0f}B."
    ) in text
    assert (
        f"In the eight years after that the calculator loses ${loss[2:].sum():.1f}B and "
        f"Penn Wharton about ${published[2:].sum():.0f}B."
    ) in text
    # "Most of the gap is in the first two years."
    assert loss[:2].sum() - published[:2].sum() > (loss.sum() - published.sum()) / 2


def test_a_small_loss_is_the_difference_of_two_large_amounts(gains_runs) -> None:
    text = _text("pwbm_39_with_stepup")
    run = gains_runs["pwbm_39_with_stepup"]
    row = row_for("pwbm_39_with_stepup")
    assert f"${run.static_revenue_effect.sum():,.0f}B on unchanged sales" in text
    assert f"response takes ${run.behavioral_offset.sum():,.0f}B away" in text
    gap = row.model_10yr_billions - row.official_10yr_billions
    assert f"a gap of ${gap:.1f}B" in text


def test_the_gain_taxed_at_death_raises_more_in_every_later_year(gains_runs) -> None:
    text = _text("pwbm_39_no_stepup")
    raised = -gains_runs["pwbm_39_no_stepup"].final_deficit_effect
    published = _published_by_year("pwbm_39_no_stepup", "in billions: ")
    assert (
        f"From FY2024 on the calculator raises between ${raised[2:].min():.1f}B and "
        f"${raised[2:].max():.1f}B a year, and Penn Wharton between "
        f"${min(published[2:]):.0f}B and ${max(published[2:]):.0f}B."
    ) in text
    assert (
        f"the calculator loses ${-raised[:2].sum():.1f}B, and Penn Wharton has a gain of "
        f"${sum(published[:2]):.0f}B"
    ) in text


def test_itemized_deductions_beside_cbo_in_each_year() -> None:
    """Ending them raises more than CBO has after the first year. A limit of 22% raises far less."""

    def gaps(policy_id: str) -> np.ndarray:
        ours = -_option_run(policy_id).final_deficit_effect
        return ours / np.array(_published_by_year(policy_id, "FY2027-2036: ")) - 1

    ended, text = gaps("cbo2027_opt40_end_itemized_deductions"), _text(
        "cbo2027_opt40_end_itemized_deductions"
    )
    assert f"In fiscal 2027 the calculator has {-ended[0]:.0%} less than CBO" in text
    assert (
        f"In every other year it has {ended[1:].min():.0%} to {ended[1:].max():.0%} more."
    ) in text
    under = -gaps("cbo2027_opt40_itemized_worth_22pct")
    assert (
        f"It is {under.min():.0%} to {under.max():.0%} under CBO's in every year"
    ) in _text("cbo2027_opt40_itemized_worth_22pct")


PAYROLL_ROWS = {
    "2018": "cbo2019_opt18_hi_payroll_1pp",
    "2020": "cbo2021_opt15_hi_payroll_1pp",
    "2022": "cbo2023_opt15_new_payroll_1pct",
    "2024": "cbo_opt61_new_payroll_tax_1pct",
}


def _over(policy_id: str, **changes) -> float:
    model = _option_run(policy_id, **changes).total_10_year_cost
    return model / KNOWN_SCORES[policy_id].ten_year_cost - 1


def test_the_payroll_rows_read_the_wages_of_their_own_time() -> None:
    """The text keeps the gaps of the day it describes, before the later rule for payroll taxes.

    What has to hold in every version is the reason: on the wages of February 2024 the three
    older options raise more than on the wages of their own time, and the pandemic one the most.
    """
    assert (
        "They were 20.1%, 33.7% and 12.1% over, and on the wages of their own time "
        "12.2%, 14.5% and 7.8%."
    ) in _text(PAYROLL_ROWS["2018"])
    more = {
        volume: _over(policy_id, incomes_vintage=None) - _over(policy_id)
        for volume, policy_id in PAYROLL_ROWS.items()
    }
    assert more.pop("2024") == 0
    assert min(more.values()) > 0.03
    assert max(more, key=more.__getitem__) == "2020"


@pytest.mark.parametrize(
    "earlier, later, ending",
    [
        ("cbo2019_opt18_hi_payroll_1pp", "cbo2021_opt15_hi_payroll_1pp", "wages"),
        ("cbo2019_opt1_top4_brackets_1pp", "cbo2021_opt1_top4_brackets_1pp", "incomes"),
    ],
)
def test_the_calculator_falls_from_the_2018_volume_to_the_2020_one_as_cbo_does(
    earlier, later, ending
) -> None:
    def pair(kind) -> list[float]:
        return [kind(earlier), kind(later)]

    cbo = pair(lambda policy_id: -KNOWN_SCORES[policy_id].ten_year_cost)
    ours = pair(lambda policy_id: -_option_run(policy_id).total_10_year_cost)
    without = pair(lambda pid: -_option_run(pid, incomes_vintage=None).total_10_year_cost)
    assert cbo[1] < cbo[0] and ours[1] < ours[0] and without[1] > without[0], ending
    text = _text(later)
    assert f"${cbo[1]:,.1f}B against ${cbo[0]:,.1f}B" in text
    assert f"from ${ours[0]:,.1f}B to ${ours[1]:,.1f}B" in text


def test_the_2021_surcharge_names_what_its_years_and_its_projection_show() -> None:
    surcharge = "jct2021_bbba_high_income_surcharge"
    text = _text(surcharge)
    run = _option_run(surcharge)
    first, second = -run.final_deficit_effect[:2]
    assert f"${first:.1f}B more and ${-second:.1f}B less." in text
    share = run.behavioral_offset.sum() / run.static_revenue_effect.sum()
    assert f"the response, which takes {share:.0%} of the amount in the model" in text
    assert f"On 2024's incomes alone the row was {-_over(surcharge, incomes_vintage=None):.1%} under" in text


def test_one_more_point_on_every_rate_falls_behind_after_seven_years() -> None:
    text = _text("illustrative_1pp_all")
    ours = -_option_run("illustrative_1pp_all").final_deficit_effect
    published = -np.array(_published_by_year("illustrative_1pp_all", "annual path "))
    assert ours.sum() == pytest.approx(-row_for("illustrative_1pp_all").model_10yr_billions)
    assert published.sum() == pytest.approx(1081.3, abs=0.1)
    gaps = np.abs(ours / published - 1)
    assert "In the first seven years the calculator is within 5% of CBO." in text
    assert gaps[:7].max() < 0.05 < gaps[7:].min()
    assert (
        f"In 2032 the calculator has ${ours[-1]:.1f}B and CBO ${published[-1]:.1f}B." in text
    )


def test_one_more_point_on_every_rate_was_further_off_on_other_years() -> None:
    text = _text("illustrative_1pp_all")
    before = _option_run(
        "illustrative_1pp_all",
        effective_start_year=None,
        scoring_window_first_year=None,
        scoring_vintage=None,
        incomes_vintage=None,
    )
    over = before.total_10_year_cost / KNOWN_SCORES["illustrative_1pp_all"].ten_year_cost - 1
    assert f"Scored that way today it would be {over:.1%} over." in text


def test_the_budget_caps_test_only_how_fast_money_is_spent() -> None:
    text = _text("fra_2023_discretionary_caps")
    policy = core.create_policy_from_score(KNOWN_SCORES["fra_2023_discretionary_caps"])
    first, second = get_outlay_profile(policy.outlay_account_class).shares[:2]
    assert (
        f"lets {first:.0%} of a year's money go out in the same year and "
        f"{first + second:.0%} by the next"
    ) in text
    outlays = _published_by_year("fra_2023_discretionary_caps", "in billions: ")
    authority = KNOWN_SCORES["fra_2023_discretionary_caps"].annual_authority_path_billions
    assert _published_by_year("fra_2023_discretionary_caps", "in the same table, ") == list(
        authority
    )
    assert f"2024 imply {outlays[0] / authority[0]:.0%} in the same year" in text


def test_the_budget_caps_were_further_off_on_one_amount_carried_forward() -> None:
    text = _text("fra_2023_discretionary_caps")
    target = KNOWN_SCORES["fra_2023_discretionary_caps"].ten_year_cost
    own_years = _option_run("fra_2023_discretionary_caps", annual_authority_path_billions=None)
    under = 1 - own_years.total_10_year_cost / target
    assert f"left the row {under:.1%} under CBO's figure on its own ten years" in text


def test_the_corporate_row_starts_from_the_receipts_of_its_day() -> None:
    text = _text("biden_corporate_28_fy2022")
    row = row_for("biden_corporate_28_fy2022")
    receipts = dict(corporate.cbo_receipts_by_fiscal_year("cbo_feb_2021"))
    base = sum(receipts[year] for year in range(2022, 2032))
    assert f"${base:,.0f}B over FY2022-2031" in text
    seven_points = base * 0.07 / 0.21
    assert f"would bring in ${seven_points:,.0f}B" in text
    assert f"The calculator keeps {-row.model_10yr_billions / seven_points:.0%} of it" in text
    assert f"Treasury's figure is {-row.official_10yr_billions / seven_points:.0%} of it" in text
    later = row_for("biden_corporate_28")
    assert (
        f"{later.official_10yr_billions / row.official_10yr_billions - 1:.0%} above its first, "
        f"and the calculator's {later.model_10yr_billions / row.model_10yr_billions - 1:.0%}"
    ) in text


#: CBO's corporate receipts of July 2021 for fiscal years 2022 to 2031, in billions, from
#: ``input_data/baselines.csv`` of US-CBO/eval-projections. Only the sentence held below
#: uses them. The row runs on February 2021, the last projection before Treasury's book.
JULY_2021_RECEIPTS = (317, 379, 390, 402, 401, 391, 393, 393, 393, 397)


def _forget_cached_receipts() -> None:
    for member in vars(corporate).values():
        if hasattr(member, "cache_clear"):
            member.cache_clear()


def test_the_corporate_row_would_be_nearer_on_cbo_s_next_projection(monkeypatch) -> None:
    text = _text("biden_corporate_28_fy2022")
    february = dict(corporate.cbo_receipts_by_fiscal_year("cbo_feb_2021"))
    ratio = sum(JULY_2021_RECEIPTS) / sum(february[year] for year in range(2022, 2032))
    assert "is a tenth higher" in text and ratio == pytest.approx(1.10, abs=0.01)
    read = corporate.cbo_receipts_by_fiscal_year

    def july(vintage=None):
        if vintage == "cbo_feb_2021":
            return tuple(zip(range(2022, 2032), JULY_2021_RECEIPTS, strict=True))
        return read(vintage)

    monkeypatch.setattr(corporate, "cbo_receipts_by_fiscal_year", july)
    _forget_cached_receipts()
    try:
        with on_edition(COMPARISON_EDITION):
            policy = CORPORATE_VALIDATION_SCENARIOS["biden_corporate_28_fy2022"][
                "policy_factory"
            ]()
            run = FiscalPolicyScorer(start_year=2022, use_real_data=False).score_policy(
                policy, dynamic=False
            )
    finally:
        monkeypatch.undo()
        _forget_cached_receipts()
    row = row_for("biden_corporate_28_fy2022")
    under = 1 - run.total_10_year_cost / row.official_10yr_billions
    assert f"{under:.1%} under instead of {row.abs_percent_difference:.1f}%" in text
