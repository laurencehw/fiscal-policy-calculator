"""
GDP, wages and prices as CBO projected them on different days, and who follows them.

Plan: planning/lanes/REVIEW_older_projections.md.
"""

from __future__ import annotations

import csv
import importlib.util
import os
from pathlib import Path

import numpy as np
import pytest

from fiscal_model import cbo_income_detail
from fiscal_model import projections_by_date as by_date
from fiscal_model.baseline import BaselineVintage, CBOBaseline
from fiscal_model.edition import EDITIONS
from fiscal_model.payroll import create_new_payroll_tax
from fiscal_model.policies import PolicyType, TaxPolicy
from fiscal_model.scoring_engine import income_per_return_ratio
from fiscal_model.validation import core
from fiscal_model.validation.cbo_scores import KNOWN_SCORES
from fiscal_model.validation.preregistered import OLDER_PROJECTIONS

ROOT = Path(__file__).resolve().parent.parent
OLDER = tuple(by_date.LAST_COMPLETED_YEAR)


@pytest.fixture(scope="module")
def script():
    """The script that writes the table."""
    path = ROOT / "scripts" / "build_projections_by_date.py"
    spec = importlib.util.spec_from_file_location("build_projections_by_date", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _average_growth(path: dict[int, float], first: int, last: int) -> float:
    return ((path[last] / path[first - 1]) ** (1 / (last - first + 1)) - 1) * 100


# ---------------------------------------------------------------------------
# The table
# ---------------------------------------------------------------------------


def test_the_table_holds_the_figures_typed_from_the_reports(script):
    for (projection, variable), values in script.PRINTED.items():
        assert by_date._read(projection, variable) == values, (projection, variable)


def test_the_table_is_what_the_pinned_files_give(script):
    """Set CBO_PROJECTIONS_SOURCES_DIR to a folder with the nine files to run this."""
    folder = os.environ.get("CBO_PROJECTIONS_SOURCES_DIR")
    if not folder:
        pytest.skip("the source files are not in the repository")
    raw = {path: script.read_source(path, Path(folder)) for path in script.DIGESTS}
    table = script.build(raw)
    assert script.problems_in(table) == []
    assert script.render(table) == by_date.DATA_FILE.read_text(encoding="utf-8")


def test_the_wages_of_february_2024_match_an_earlier_transcription():
    """The ten years in the payroll module's old file were typed from CBO's workbook."""
    path = ROOT / "fiscal_model" / "data_files" / "payroll" / "covered_earnings_base.csv"
    with path.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(line for line in handle if not line.startswith("#")))
    typed = {int(r["fiscal_year"]): float(r["wages_and_salaries_billions"]) for r in rows}
    assert len(typed) == 10
    assert {year: by_date.wages("cbo_feb_2024")[year] for year in typed} == typed


def test_every_edition_has_its_share_of_earnings_below_the_maximum(script):
    """CBO's long-term projections print it, about 83% in the winter of each edition."""
    assert set(script.SHARE_BELOW_MAXIMUM) == set(EDITIONS)
    for edition, expected in (
        ("cbo_feb_2024", {2024: 0.8303, 2034: 0.8226}),
        ("cbo_jan_2025", {2025: 0.8332, 2035: 0.8247}),
        ("cbo_feb_2026", {2026: 0.8326, 2036: 0.8224}),
    ):
        shares = by_date.share_below_maximum(edition)
        assert {year: round(shares[year], 4) for year in expected} == expected
        # Thirty years, so a run that starts late still has its share.
        assert min(shares) == 2017
        assert max(shares) >= 2054


def test_growth_after_the_printed_years_meets_the_averages_the_reports_print():
    """CBO prints 2020 to 2022 alone in July 2020, then 4.2% for 2023-24 and for 2025-30."""
    then = by_date._gdp("cbo_sep_2020")
    assert _average_growth(then, 2023, 2024) == pytest.approx(4.2, abs=0.1)
    assert _average_growth(then, 2025, 2030) == pytest.approx(4.2, abs=0.1)
    # And 2021 to 2023 alone in July 2021, then 3.4% for 2024-25 and 3.7% for 2026-31.
    then = by_date._gdp("cbo_jul_2021")
    assert _average_growth(then, 2024, 2025) == pytest.approx(3.4, abs=0.1)
    assert _average_growth(then, 2026, 2031) == pytest.approx(3.7, abs=0.1)


# ---------------------------------------------------------------------------
# The factors
# ---------------------------------------------------------------------------


def test_the_factors_are_the_ones_the_plan_worked_out_by_hand():
    income = {
        ("cbo_apr_2018", 2019): 1.004, ("cbo_apr_2018", 2023): 0.919, ("cbo_apr_2018", 2028): 0.911,
        ("cbo_sep_2020", 2021): 0.907, ("cbo_sep_2020", 2025): 0.846, ("cbo_sep_2020", 2030): 0.866,
        ("cbo_jul_2021", 2022): 0.974, ("cbo_jul_2021", 2026): 0.926, ("cbo_jul_2021", 2031): 0.926,
        ("cbo_may_2022", 2023): 0.995, ("cbo_may_2022", 2027): 0.974, ("cbo_may_2022", 2032): 0.979,
    }  # fmt: skip
    for (projection, year), expected in income.items():
        assert by_date.income_factor(projection, year) == pytest.approx(expected, abs=6e-4)

    now = by_date.wages("cbo_feb_2024")
    wages = {
        ("cbo_apr_2018", 2019): 1.009, ("cbo_apr_2018", 2023): 0.946, ("cbo_apr_2018", 2028): 0.925,
        ("cbo_sep_2020", 2021): 0.913, ("cbo_sep_2020", 2025): 0.854, ("cbo_sep_2020", 2030): 0.857,
        ("cbo_may_2022", 2023): 0.998, ("cbo_may_2022", 2027): 0.960, ("cbo_may_2022", 2032): 0.951,
    }  # fmt: skip
    for (projection, year), expected in wages.items():
        ratio = by_date.wages(projection)[year] / now[year]
        assert ratio == pytest.approx(expected, abs=6e-4)


@pytest.mark.parametrize("projection", OLDER)
def test_the_last_completed_year_is_history(projection):
    """Growth is counted from that year, so its incomes and wages are the actual ones."""
    start = by_date.LAST_COMPLETED_YEAR[projection]
    assert by_date.income_factor(projection, start) == 1.0
    if projection != "cbo_jul_2021":
        assert by_date.law_factor(projection, start + 1, start + 1) == 1.0
        history = by_date.wages("cbo_feb_2024")
        path = by_date.wages(projection)
        assert all(path[year] == history[year] for year in range(2017, start + 1))


def test_a_law_amount_read_from_another_year_is_moved_to_its_own():
    """The tables start in 2021. The floors of 2019 are those of 2021 less two years' prices."""
    prices = by_date._prices("cbo_jun_2024")
    ratio = by_date.law_factor("cbo_apr_2018", 2019, 2021) / by_date.law_factor(
        "cbo_apr_2018", 2019, 2019
    )
    assert ratio == pytest.approx(prices[2018] / prices[2020])


def test_a_projection_or_a_year_that_is_not_on_file_is_an_error():
    with pytest.raises(by_date.ProjectionError, match="cbo_jan_1999"):
        by_date.wages("cbo_jan_1999")
    with pytest.raises(by_date.ProjectionError, match="cbo_jul_2021"):
        by_date.law_factor("cbo_jul_2021", 2025, 2025)
    with pytest.raises(by_date.ProjectionError, match="2029"):
        by_date.income_factor("cbo_apr_2018", 2029)


def test_the_editions_agree_on_the_wages_of_2023():
    """The ratio of covered earnings to wages is measured there."""
    for edition in EDITIONS:
        assert 11_700 < by_date.wages_in_2023(edition) < 11_850


# ---------------------------------------------------------------------------
# The years before CBO's income detail begins
# ---------------------------------------------------------------------------


def test_incomes_before_the_tables_follow_history_and_returns_stay():
    """They were carried back at 10% a year, which left 132 million returns in 2019."""
    baseline = CBOBaseline(start_year=2019, vintage=BaselineVintage.CBO_FEB_2024).generate()
    returns = cbo_income_detail.series("cbo_feb_2024", cbo_income_detail.RETURNS)
    assert min(returns) == 2021
    for year in (2019, 2020):
        assert baseline.income_base_index(year, cbo_income_detail.RETURNS) == returns[2021]
    agi = [baseline.income_base_index(year, "rev_iit_agi") for year in (2019, 2020, 2021)]
    gdp = by_date._gdp("cbo_jun_2024")
    assert agi[0] / agi[2] == pytest.approx(gdp[2019] / gdp[2021])
    # GDP fell in 2020.
    assert agi[1] < agi[0] < agi[2]


# ---------------------------------------------------------------------------
# A run on an older projection
# ---------------------------------------------------------------------------


OLDER_2022 = "cbo_may_2022"


def _scorer(incomes_vintage: str | None = None, start_year: int = 2023):
    return core.build_scorer_for_vintage(
        BaselineVintage.CBO_FEB_2024, start_year=start_year, incomes_vintage=incomes_vintage
    )


def _one_point(**changes) -> TaxPolicy:
    fields = {
        "name": "one point",
        "description": "one point more on the ordinary rates",
        "policy_type": PolicyType.INCOME_TAX,
        "rate_change": 0.01,
        "affected_income_threshold": 0,
        "ordinary_income_base": True,
        "start_year": 2023,
        "duration_years": 10,
    }
    return TaxPolicy(**{**fields, **changes})


def test_a_change_on_all_income_scales_with_the_incomes_of_each_year():
    today, _ = _scorer()._score_tax_policy(_one_point())
    then, _ = _scorer(OLDER_2022)._score_tax_policy(_one_point())
    expected = [by_date.income_factor(OLDER_2022, year) for year in range(2023, 2033)]
    np.testing.assert_allclose(then / today, expected, rtol=1e-9)
    assert max(expected) < 1.0


def test_income_per_return_follows_incomes_because_returns_do_not_change():
    now, then = _scorer().baseline, _scorer(OLDER_2022).baseline
    for year in (2023, 2028, 2032):
        ratio = income_per_return_ratio(then, 2023, year) / income_per_return_ratio(now, 2023, year)
        assert ratio == pytest.approx(by_date.income_factor(OLDER_2022, year))


def test_a_floor_in_the_law_follows_prices_and_a_fixed_one_stays():
    now, then = _scorer(), _scorer(OLDER_2022)
    in_the_law = _one_point(
        affected_income_threshold=578_125,
        threshold_indexation="statutory",
        threshold_bracket_index=7,
        threshold_schedule_vintage="cbo_feb_2024",
    )
    fixed = _one_point(affected_income_threshold=10_000_000, threshold_indexation="nominal")
    for year in (2024, 2032):
        incomes = by_date.income_factor(OLDER_2022, year)
        prices = by_date.law_factor(OLDER_2022, year, year)
        for policy, amount in ((in_the_law, prices), (fixed, 1.0)):
            ratio = then._threshold_deflator(policy, year) / now._threshold_deflator(policy, year)
            assert ratio == pytest.approx(incomes / amount)


def test_a_floor_that_rises_with_prices_from_a_later_year_has_no_older_path():
    policy = _one_point(affected_income_threshold=1_000_000, threshold_indexation="prices")
    with pytest.raises(ValueError, match="no path in an older projection"):
        _scorer(OLDER_2022)._threshold_deflator(policy, 2025)


def _surtax_responses(incomes_vintage: str | None, policy: TaxPolicy) -> dict:
    before_response, _ = _scorer(incomes_vintage)._score_tax_policy(policy)
    return {
        year: policy.surtax_response(before_response[year - 2023], year) for year in (2023, 2028)
    }


def test_the_response_to_a_surtax_follows_the_incomes_on_gains_as_well():
    """The gains inside a surtax are part of the income it taxes.

    The first run of the older rows left the response on gains where today's projection
    puts it, and one of them landed outside its registered range for that reason.
    """
    surtax = _one_point(ordinary_income_base=False, affected_income_threshold=1_000_000)
    now, then = _surtax_responses(None, surtax), _surtax_responses(OLDER_2022, surtax)
    assert now[2023].tax_on_early_sales > 0
    for year in now:
        incomes = pytest.approx(by_date.income_factor(OLDER_2022, year))
        assert then[year].gains / now[year].gains == incomes
        assert then[year].other_income / now[year].other_income == incomes
    early = then[2023].tax_on_early_sales / now[2023].tax_on_early_sales
    assert early == pytest.approx(by_date.income_factor(OLDER_2022, 2023))
    # The same policy scored afterwards on the projection in use is back where it was.
    assert _surtax_responses(None, surtax) == now


def test_fewer_gains_lie_above_a_fixed_threshold_when_incomes_are_lower():
    surtax = _one_point(
        ordinary_income_base=False,
        affected_income_threshold=10_000_000,
        threshold_indexation="nominal",
    )
    now, then = _surtax_responses(None, surtax), _surtax_responses(OLDER_2022, surtax)
    for year in now:
        assert then[year].gains < now[year].gains * by_date.income_factor(OLDER_2022, year)


def test_a_new_payroll_tax_is_levied_on_the_wages_of_the_projection_it_names():
    def receipts(projection: str) -> np.ndarray:
        policy = create_new_payroll_tax(0.01, start_year=2023)
        policy.cap_schedule_vintage = projection
        return np.array([policy._new_earnings_tax_revenue(year) for year in range(2023, 2033)])

    now, then = by_date.wages("cbo_feb_2024"), by_date.wages(OLDER_2022)
    expected = [then[year] / now[year] for year in range(2023, 2033)]
    np.testing.assert_allclose(receipts(OLDER_2022) / receipts("cbo_feb_2024"), expected)


def test_a_run_reports_the_projection_whose_incomes_it_follows():
    policy = _one_point()
    assert core.run_edition(_scorer().score_policy(policy)) == "cbo_feb_2024"
    assert core.run_edition(_scorer(OLDER_2022).score_policy(policy)) == OLDER_2022
    # A page has no older projection.
    assert CBOBaseline(start_year=2026).generate().incomes_vintage == ""


# ---------------------------------------------------------------------------
# Which comparisons follow one
# ---------------------------------------------------------------------------


def test_the_rows_follow_the_projection_they_were_registered_with():
    assert len(OLDER_PROJECTIONS) == 17
    assert set(OLDER_PROJECTIONS.values()) == set(OLDER)
    named = {
        policy_id: score.incomes_vintage
        for policy_id, score in KNOWN_SCORES.items()
        if score.incomes_vintage
    }
    assert named == OLDER_PROJECTIONS


#: The rows of CBO's older volumes whose base is something else, and what it is.
NOT_WAGES_OR_INCOMES = {
    "cbo2019_opt2_ltcg_qdiv_2pp": "gains",
    "cbo2021_opt2_ltcg_qdiv_2pp": "gains",
    "cbo2023_opt37_ltcg_qdiv_2pp": "gains",
    "cbo2019_opt24_corporate_rate_1pp": "corporate receipts, on that projection since September",
    "cbo2021_opt19_corporate_rate_1pp": "corporate receipts, on that projection since September",
    "cbo2023_opt50_corporate_rate_1pp": "corporate receipts, on that projection since September",
    "cbo2023_opt6_employer_health_income_only": "health insurance premiums",
}


def test_every_row_of_the_older_volumes_is_accounted_for():
    """A new row from one of them has to say which projection it follows, or why none."""
    rows = {pid for pid in KNOWN_SCORES if pid.startswith(("cbo2019_", "cbo2021_", "cbo2023_"))}
    assert rows == {
        pid for pid in (*OLDER_PROJECTIONS, *NOT_WAGES_OR_INCOMES) if pid.startswith("cbo20")
    }


def test_no_note_says_that_one_of_the_rows_runs_on_the_projection_of_2024():
    """One did, after the row had moved, with the reason that the older one was missing."""
    for policy_id in OLDER_PROJECTIONS:
        assert "February 2024" not in (KNOWN_SCORES[policy_id].notes or ""), policy_id
    assert not [pid for pid, score in KNOWN_SCORES.items() if "carries no" in (score.notes or "")]


# ---------------------------------------------------------------------------
# What the documents say about it
# ---------------------------------------------------------------------------

METHODS = " ".join((ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8").split())


def test_cbo_takes_the_same_share_off_one_more_point_in_three_volumes():
    """A check on the rule that uses CBO's tables and CBO's scores, and no response of ours.

    One more point on every rate raises 1% of ordinary taxable income before anybody
    responds. CBO's scores in its volumes of 2020, 2022 and 2024 are nearly the same share
    below that amount once each takes the incomes of its own projection.
    """
    from scripts.ordinary_base_decomposition import _bracket_income, decompose

    brackets = _bracket_income()
    below = {
        volume: decompose(policy_id, brackets)["implied_offset"]
        for volume, policy_id in {
            "2020": "cbo2021_opt1_all_rates_1pp",
            "2022": "illustrative_1pp_all",
            "2024": "cbo_opt45_all_rates_1pp",
        }.items()
    }
    assert max(below.values()) - min(below.values()) < 0.01
    assert f"score of its 2024 option is {below['2024']:.1%} below that amount" in METHODS
    assert (
        f"On the incomes of their own projections they are {below['2022']:.1%} and "
        f"{below['2020']:.1%} below"
    ) in METHODS


def test_the_methods_document_has_the_gaps_of_the_rows_that_moved_away():
    from fiscal_model.validation.scorecard import row_for

    rows = {policy_id: row_for(policy_id) for policy_id in OLDER_PROJECTIONS}
    average = np.mean([abs(row.percent_difference) for row in rows.values()])
    assert f"Their average gap went from 15.3% to 8.6%. It is {average:.1f}% today." in METHODS
    for policy_id, before in {
        "jct2021_bbba_high_income_surcharge": 40.9,
        "cbo2023_opt13_agi_surtax_2pp_bracket4": 0.6,
    }.items():
        gap = rows[policy_id].abs_percent_difference
        assert gap > before, policy_id
        assert f"({before}% to {gap:.1f}% under)" in METHODS, policy_id
    # The third moved away as well and came back with the income by tax bracket.
    gap = rows["illustrative_1pp_all"].abs_percent_difference
    assert f"(5.6% to 7.6% under, and {gap:.1f}% since the income comes from" in METHODS
