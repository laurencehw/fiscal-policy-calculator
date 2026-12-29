"""When the tax above and below the Social Security maximum is paid (REVIEW_payroll_arrival.md)."""

import csv
import itertools
import math
from pathlib import Path

import numpy as np
import pytest

import api
from fiscal_model import payroll
from fiscal_model.parameter_registry import registry_payload
from fiscal_model.payroll import (
    PAID_BY_SEPTEMBER,
    PayrollTaxPolicy,
    PayrollTaxType,
    arrival_between,
    covered_pay_above,
    create_new_payroll_tax,
    create_ss_donut_hole,
    create_ss_eliminate_cap,
    ssa_net_compensation,
    taxable_maximum,
)
from fiscal_model.policies import PolicyType
from fiscal_model.preset_ids import resolve_preset
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.validation.public_limitations import public_limitations_for
from fiscal_model.validation.scenarios import PAYROLL_TAX_VALIDATION_SCENARIOS

ROOT = Path(__file__).resolve().parents[1]
OPTIONS = ROOT / "fiscal_model" / "data_files" / "validation"

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")

PAGES = (
    "ss-cap-eliminate",
    "ss-donut-250k",
    "ss-cap-90pct",
    "ss-payroll-rate-13-4",
    "ss-cover-state-local",
)


def _page(preset_id: str):
    policy, use_real_data = api._build_preset_policy(resolve_preset(preset_id), start_year=2026)
    scorer = FiscalPolicyScorer(start_year=2026, use_real_data=use_real_data)
    return policy, scorer.score_policy(policy, dynamic=False)


# ── The shares ───────────────────────────────────────────────


def test_a_worker_passes_a_level_only_after_enough_pay(monkeypatch):
    """The share, counted worker by worker with even pay, against the function."""
    workers = [90_000, 200_000, 240_000, 300_000, 1_000_000]
    monkeypatch.setattr(
        payroll,
        "covered_pay_above",
        lambda year, level, vintage=None: sum(max(pay - level, 0.0) for pay in workers),
    )
    low, high = 184_500, 334_000

    def taxed(pay_so_far: float) -> float:
        return max(min(pay_so_far, high) - low, 0.0)

    by_september = sum(taxed(0.75 * pay) for pay in workers)
    whole_year = sum(taxed(pay) for pay in workers)
    # $200,000 and $240,000 have not reached the maximum by then, and $300,000 has.
    assert [taxed(0.75 * pay) > 0 for pay in workers] == [False, False, False, True, True]
    assert arrival_between(2026, low, high).share == pytest.approx(by_september / whole_year)


@pytest.mark.parametrize("year", [2026, 2030, 2035])
@pytest.mark.parametrize("level", [184_500, 250_000, 1_000_000])
def test_above_and_below_any_level_make_three_quarters(year, level):
    above, everything = (covered_pay_above(year, x) for x in (level, 0.0))
    paid = (
        arrival_between(year, 0.0, level).share * (everything - above)
        + arrival_between(year, level).share * above
    )
    assert paid / everything == pytest.approx(PAID_BY_SEPTEMBER)
    assert arrival_between(year, 0.0).share == pytest.approx(0.75)


def test_tax_above_the_maximum_comes_late_and_tax_below_it_early():
    cap = taxable_maximum(2026)
    shares = {
        "above": arrival_between(2026, cap).share,
        "up to 90%": arrival_between(2026, cap, payroll.CAP_90_PCT_COVERAGE_RATIO * cap).share,
        "above 250": arrival_between(2026, 250_000).share,
        "below": arrival_between(2026, 0.0, cap).share,
    }
    assert {name: round(share, 3) for name, share in shares.items()} == {
        "above": 0.576,
        "up to 90%": 0.561,
        "above 250": 0.582,
        "below": 0.785,
    }
    text = (ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8")
    assert "57.6% for the tax above the maximum, 56.1% between" in text
    assert "58.2% above \\$250,000 in 2026" in text
    assert "| 78.5% |" in text


def test_the_share_follows_the_tables_own_power_in_its_open_class():
    """Above the last class pay thins out by a constant power, and the share is 3/4 to it."""
    low, earners, amount = ssa_net_compensation(2025)[-1]
    mean = amount / earners
    power = mean / (mean - low)
    assert arrival_between(2025, 2 * low).share == pytest.approx(0.75**power)


def test_the_parameter_list_says_what_the_shares_come_to():
    row = {row["id"]: row for row in registry_payload()["parameters"]}["arrival_wages"]
    cap = taxable_maximum(2026)
    above, below = arrival_between(2026, cap).share, arrival_between(2026, 0.0, cap).share
    assert f"{above:.0%} of a year's tax above it" in row["notes"]
    assert f"{below:.0%} of the tax below it" in row["notes"]


# ── From calendar years to fiscal years ──────────────────────────────


@pytest.mark.parametrize("preset_id", PAGES)
def test_every_calendar_years_tax_is_counted_once(preset_id):
    """The ten fiscal years and what arrives after them make the ten calendar years."""
    policy, result = _page(preset_id)
    years = result.tax_years
    assert policy.counts_calendar_years()
    last = years.parts[-1]
    after = sum((1.0 - part.arrival.share) * part.static for part in last)
    assert result.static_revenue_effect.sum() + after == pytest.approx(years.static.sum())
    owed = [
        policy.estimate_static_revenue_effect(0.0, year=year) for year in range(2026, 2036)
    ]
    assert list(years.static) == pytest.approx(owed)
    # What other taxes lose arrives with the tax it is lost on.
    for of_year in years.parts:
        for part in of_year:
            assert part.arrival.share < 1.0 and part.response * part.static >= 0.0


def test_a_later_fiscal_year_holds_part_of_the_year_before():
    _, result = _page("ss-cap-eliminate")
    share = [arrival_between(year, taxable_maximum(year)).share for year in range(2026, 2036)]
    owed = result.tax_years.static
    assert result.static_revenue_effect[0] == pytest.approx(share[0] * owed[0])
    for i in range(1, 10):
        assert result.static_revenue_effect[i] == pytest.approx(
            share[i] * owed[i] + (1.0 - share[i - 1]) * owed[i - 1]
        )


@pytest.mark.parametrize(
    ("preset_id", "high"), [("ss-payroll-rate-13-4", True), ("ss-cover-state-local", False)]
)
def test_the_actuaries_payroll_options_have_one_share_a_year(preset_id, high):
    """A higher rate stops at the maximum. New state and local workers have pay above it too."""
    policy, result = _page(preset_id)
    for year, parts in zip(range(2026, 2036), result.tax_years.parts, strict=True):
        (part,) = parts
        share = arrival_between(year, 0.0, taxable_maximum(year)).share if high else 0.75
        assert part.arrival.share == pytest.approx(share)
        assert part.static == policy.estimate_static_revenue_effect(0.0, year=year)


def test_the_donut_arrives_as_the_end_of_the_maximum_once_it_has_closed():
    shares = {
        make: [part.arrival.share for of_year in _score(make()).tax_years.parts for part in of_year]
        for make in (create_ss_donut_hole, create_ss_eliminate_cap)
    }
    donut, ended = shares.values()
    assert donut[0] > ended[0]
    assert taxable_maximum(2035) > 250_000 > taxable_maximum(2034)
    assert donut[-1] == pytest.approx(ended[-1])


def _score(policy: PayrollTaxPolicy):
    return FiscalPolicyScorer(start_year=2026, use_real_data=False).score_policy(policy)


def test_two_bands_keep_a_share_each():
    policy = PayrollTaxPolicy(
        name="90% maximum and a tax above $1 million",
        description="two bands",
        policy_type=PolicyType.PAYROLL_TAX,
        employer_share=payroll.OASDI_EMPLOYER_SHARE,
        ss_cover_90_pct=True,
        ss_donut_hole_start=1_000_000.0,
        start_year=2026,
    )
    static = policy.estimate_static_revenue_effect(0.0, year=2030)
    response = policy.estimate_behavioral_offset_for_year(static, 2030)
    lower, upper = policy.timed_parts(2030, static, response)
    assert lower.static + upper.static == pytest.approx(static)
    assert lower.response + upper.response == pytest.approx(response)
    assert upper.arrival.share == pytest.approx(arrival_between(2030, 1_000_000.0).share)
    # People above the new maximum owe a fixed amount in the lower band and do not respond to it.
    assert upper.response / upper.static > lower.response / lower.static


def test_a_tax_on_all_wages_is_in_fiscal_years_already():
    flat = create_new_payroll_tax(rate=0.01, start_year=2026)
    assert not flat.counts_calendar_years()
    assert flat.timed_parts(2026, 1.0, 0.1) is None
    result = _score(flat)
    assert result.tax_years is None
    first, second = result.static_revenue_effect[:2]
    assert first / second == pytest.approx(0.75 / 1.04, abs=0.01)


def test_a_comparison_with_calendar_years_has_twelve_months_of_the_first():
    policy = create_ss_eliminate_cap(start_year=2026)
    policy.calendar_years = True
    result = _score(policy)
    assert result.static_revenue_effect[0] == pytest.approx(0.124 * policy.newly_taxed_pay(2026))


def test_a_change_of_the_maximum_begins_in_january():
    with pytest.raises(ValueError, match="begins in January"):
        PayrollTaxPolicy(
            name="x",
            description="x",
            policy_type=PolicyType.PAYROLL_TAX,
            ss_eliminate_cap=True,
            effective_month=7,
        )
    # A new tax on all wages can start in any month.
    PayrollTaxPolicy(
        name="x",
        description="x",
        policy_type=PolicyType.PAYROLL_TAX,
        payroll_tax_type=PayrollTaxType.NEW_EARNINGS_TAX,
        new_payroll_tax_rate=0.01,
        effective_month=7,
    )


# ── Beside CBO, year by year ─────────────────────────────────


def _methods() -> str:
    return " ".join((ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8").split())


def _cbo_by_year() -> dict[str, list[float]]:
    def rows(name: str) -> list[dict[str, str]]:
        with (OPTIONS / name).open(encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(line for line in handle if not line.startswith("#")))

    older = {r["alternative_id"]: r for r in rows("cbo_options_2025_2034_alternatives.csv")}
    newer = {r["alt"]: r for r in rows("cbo_options_2027/targets_transcribed.csv")}
    return {
        "ss_cap_90_pct": [
            float(older["62.1"][f"savings_{year}_billions"]) for year in range(2025, 2035)
        ],
        "ss_donut_250k": [
            float(older["62.2"][f"savings_{year}_billions"]) for year in range(2025, 2035)
        ],
        "ss_eliminate_cap": [-float(newer["49.1"][f"y{year}"]) for year in range(2027, 2037)],
    }


@pytest.fixture(scope="module")
def years_beside_cbo() -> dict[str, tuple[np.ndarray, np.ndarray]]:
    pairs = {}
    for case, cbo in _cbo_by_year().items():
        scenario = PAYROLL_TAX_VALIDATION_SCENARIOS[case]
        policy = scenario["policy_factory"](**scenario.get("kwargs", {}))
        scorer = FiscalPolicyScorer(start_year=policy.start_year, use_real_data=False)
        ours = -scorer.score_policy(policy, dynamic=False).final_deficit_effect
        pairs[case] = (np.asarray(ours, dtype=float), np.asarray(cbo))
    return pairs


@pytest.mark.parametrize("case", ["ss_cap_90_pct", "ss_donut_250k", "ss_eliminate_cap"])
def test_the_first_year_is_nearer_to_cbos_and_still_above_it(years_beside_cbo, case):
    ours, cbo = years_beside_cbo[case]
    # Nine months of the first calendar year, which was the rule until December 28, 2026.
    nine_months = ours[0] * 0.75 / {"ss_cap_90_pct": 0.561}.get(case, 0.58)
    assert cbo[0] < ours[0] < nine_months
    # The pages say that CBO's first year is about half of the calculator's.
    assert cbo[0] / ours[0] == pytest.approx(0.5, abs=0.03)


def test_the_pages_say_how_the_later_years_compare(years_beside_cbo):
    """The second and the last of CBO's ten years, and the nine years after the first."""
    gaps = {
        case: (ours[1] / cbo[1] - 1.0, ours[-1] / cbo[-1] - 1.0, ours[1:].sum() / cbo[1:].sum() - 1.0)
        for case, (ours, cbo) in years_beside_cbo.items()
    }
    assert gaps["ss_eliminate_cap"] == pytest.approx((0.012, 0.139, 0.080), abs=0.0006)
    assert gaps["ss_donut_250k"] == pytest.approx((-0.016, 0.131, 0.067), abs=0.0006)
    assert gaps["ss_cap_90_pct"] == pytest.approx((0.174, 0.408, 0.285), abs=0.0006)
    for page in ("ss-cap-eliminate", "ss-donut-250k"):
        text = " ".join(public_limitations_for(page))
        assert "within 2% of CBO's in the second year and 13% to 14% larger in the last" in text
    assert "17% larger than CBO's in the second year and 41% larger in the last" in " ".join(
        public_limitations_for("ss-cap-90pct")
    )
    methods = _methods()
    assert (
        "In the second year the calculator is 1% above CBO for removing the maximum, 2% below for "
        "the tax above \\$250,000 and 17% above for the 90% maximum. In the tenth it is 14%, 13% "
        "and 41% above."
    ) in methods
    for case, (ours, cbo) in years_beside_cbo.items():
        assert f"\\${cbo[0]:.1f}B" in methods and f"\\${ours[0]:.1f}B" in methods, case
        note = " ".join(PAYROLL_TAX_VALIDATION_SCENARIOS[case]["limitations"])
        assert f"is ${ours[0]:.1f}B against CBO's ${cbo[0]:.1f}B." in note
        for gap in gaps[case][:2]:
            assert f"is {abs(gap):.0%} {'above' if gap > 0 else 'below'} " in note, case


def test_cbo_takes_a_growing_share_off_the_new_tax():
    """What is left of the new tax in CBO's amounts and here, on the same pay and timing.

    CBO prints no such share. These come from its yearly amounts and its projection of the
    pay above the maximum, so they are the calculator's reading of CBO.
    """
    left = {}
    for case, cbo in _cbo_by_year().items():
        scenario = PAYROLL_TAX_VALIDATION_SCENARIOS[case]
        policy = scenario["policy_factory"](**scenario.get("kwargs", {}))
        result = FiscalPolicyScorer(start_year=policy.start_year, use_real_data=False).score_policy(
            policy, dynamic=False
        )
        new_tax = np.asarray(result.static_revenue_effect, dtype=float)
        ours = -np.asarray(result.final_deficit_effect, dtype=float) / new_tax
        theirs = np.asarray(cbo) / new_tax
        assert all(a > b for a, b in itertools.pairwise(theirs[1:]))
        left[case] = (theirs[1], theirs[-1], ours[1:].min(), ours[1:].max())
        row = {
            "ss_eliminate_cap": "Remove the maximum",
            "ss_donut_250k": "Tax above \\$250,000",
            "ss_cap_90_pct": "90% maximum",
        }[case]
        shares = (theirs[1], theirs[-1], ours[1], ours[-1])
        assert f"| {row} | {' | '.join(f'{share:.1%}' for share in shares)} |" in _methods()
    assert left["ss_eliminate_cap"] == pytest.approx((0.595, 0.524, 0.597, 0.602), abs=0.0006)
    assert left["ss_donut_250k"] == pytest.approx((0.5855, 0.5065, 0.567, 0.576), abs=0.0006)
    assert left["ss_cap_90_pct"] == pytest.approx((0.626, 0.511, 0.720, 0.735), abs=0.0006)
    text = " ".join(public_limitations_for("ss-cap-90pct"))
    assert "I take off 26% to 28% of the new tax" in text
    assert "37% in the second year and 49% in the last" in text


def test_the_nine_months_of_a_flat_tax_are_cbos_own_rule():
    """The payroll tax cut of 2012: -$90,917M in fiscal 2012 and -$30,306M in fiscal 2013."""
    assert 90_917 / (90_917 + 30_306) == pytest.approx(PAID_BY_SEPTEMBER, abs=1e-4)
    assert math.isclose(PAID_BY_SEPTEMBER, 9 / 12)
