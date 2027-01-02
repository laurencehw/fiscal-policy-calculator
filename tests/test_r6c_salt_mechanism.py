"""The statutory AMT, the deductions drawn for the household file, and its one default population.

See planning/lanes/R6c_salt_mechanism_and_calibration_default.md for the first and the last, and
planning/lanes/REVIEW_household_file.md for the deductions.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fiscal_model.charitable_gifts import GIFTS_AT_MOST
from fiscal_model.microsim.engine import MicroTaxCalculator
from fiscal_model.microsim.population import load_filed_returns
from fiscal_model.microsim.salt_imputation import _with_ceiling, impute_salt_and_itemized
from fiscal_model.microsim.top_tail import SYNTHETIC_SOURCE_LABEL

ROOT = Path(__file__).resolve().parents[1]


def _unit(**kw) -> pd.DataFrame:
    row = {
        "id": 1, "weight": 1.0, "wages": 0.0, "interest_income": 0.0,
        "dividend_income": 0.0, "capital_gains": 0.0, "social_security": 0.0,
        "unemployment": 0.0, "children": 0, "married": 1, "age_head": 55,
        "agi": 0.0,
    }
    row.update(kw)
    return pd.DataFrame([row])


# ── AMT parameters are the transcribed statute ──────────────────────────────
def test_amt_parameters_match_the_transcribed_tables():
    from fiscal_model.amt import load_statutory_amt_parameters
    from fiscal_model.cbo_tax_parameters import parameter

    calc = MicroTaxCalculator()
    row = load_statutory_amt_parameters()["tcja"][2025]
    assert (calc.amt_exemption_single, calc.amt_exemption_married) == row.exemption[:2]
    assert (
        calc.amt_phaseout_threshold_single,
        calc.amt_phaseout_threshold_married,
    ) == row.phase_out_threshold[:2]
    assert calc.amt_phaseout_rate == row.phase_out_rate
    for status in ("mfj", "single"):
        assert calc.amt_threshold == parameter("cbo_jan_2025", f"tp_amt_bracket_2_{status}", 2025)


# ── AMT mechanics ───────────────────────────────────────────────────────────
def test_exemption_is_fully_phased_out_at_high_amti():
    calc = MicroTaxCalculator()
    # 1,252,700 + 137,000 / 0.25 = 1,800,700: exemption is gone above it.
    df = calc.calculate(_unit(agi=3_000_000.0, wages=3_000_000.0))
    base = 3_000_000.0
    expected = 239_100 * 0.26 + (base - 239_100) * 0.28
    assert df["amt_tax"].iloc[0] == pytest.approx(expected)


def test_gains_are_taxed_at_capital_gains_rates_inside_the_amt():
    """§55(b)(3): $4.5M of gains on a $5M return is taxed at 20% inside the
    AMT, not 28%. Before R6c the whole base took 26/28%: $1,395,220."""
    calc = MicroTaxCalculator()
    df = calc.calculate(
        _unit(agi=5_000_000.0, wages=500_000.0, capital_gains=4_500_000.0)
    )
    ordinary = 239_100 * 0.26 + (500_000 - 239_100) * 0.28
    # Gains stack on the $500,000 ordinary base: 15% up to $600,050, 20% above.
    gains = 100_050 * 0.15 + (4_500_000 - 100_050) * 0.20
    assert df["amt_tax"].iloc[0] == pytest.approx(ordinary + gains)


def test_amti_adds_back_salt_but_allows_other_itemized_deductions():
    calc = MicroTaxCalculator()
    pop = _unit(
        agi=400_000.0, wages=400_000.0,
        state_and_local_taxes=40_000.0, itemized_deductions=100_000.0,
    )
    df = calc.calculate(pop, salt_cap=None)
    # AMTI = 400,000 - (100,000 - 40,000) = 340,000; exemption 137,000 unphased.
    base = 340_000.0 - 137_000.0
    assert df["amt_tax"].iloc[0] == pytest.approx(base * 0.26)


def test_breakpoint_does_not_depend_on_who_else_is_in_the_frame():
    """The old engine halved the 26% band for everyone in a frame with no
    married row."""
    calc = MicroTaxCalculator()
    single = _unit(agi=2_000_000.0, wages=2_000_000.0, married=0)
    both = pd.concat([single, _unit(agi=50_000.0, wages=50_000.0, id=2)], ignore_index=True)
    alone = calc.calculate(single)["amt_tax"].iloc[0]
    mixed = calc.calculate(both)["amt_tax"].iloc[0]
    assert alone == pytest.approx(mixed)


# ── The deductions of the household file are drawn from the IRS's distributions ──
def _itemizers_of_2023() -> pd.DataFrame:
    """Who itemizes in the file under the law of 2023, by the IRS's income classes."""
    from fiscal_model.credits_current_law import calculator_for
    from fiscal_model.edition import on_edition

    returns = impute_salt_and_itemized(load_filed_returns())
    with on_edition("cbo_feb_2026"):
        calculator = calculator_for(2023)
    calculator.salt_cap = 10_000
    after = calculator.calculate(returns)
    itemizes = after["itemized_after_salt_cap"] > after["std_deduction"]
    classes = pd.cut(after["agi"], [15e3, 50e3, 75e3, 1e5, 2e5, 5e5, 1e6, np.inf], right=False)
    of_itemizers = returns["weight"] * itemizes
    columns = {
        "itemize": of_itemizers / 1e6,
        "returns": returns["weight"] / 1e6,
        "taxes": of_itemizers * returns["state_and_local_taxes"] / 1e9,
        "with_interest": of_itemizers * (returns["mortgage_interest"] > 0) / 1e6,
        "interest": of_itemizers * returns["mortgage_interest"] / 1e9,
    }
    return pd.DataFrame(columns).groupby(classes, observed=True).sum()


def _itemizers_the_irs_counts() -> pd.DataFrame:
    folder = ROOT / "fiscal_model" / "data_files" / "tax_expenditures"
    table = pd.read_csv(folder / "soi_2023_itemized_deductions_by_agi.csv", comment="#")
    classes = pd.cut(table["agi_lower"], [15e3, 50e3, 75e3, 1e5, 2e5, 5e5, 1e6, np.inf], right=False)
    names = {
        "returns": "itemize",
        "salt_amount": "taxes",
        "mortgage_interest_returns": "with_interest",
        "mortgage_interest_amount": "interest",
    }
    return table.rename(columns=names).groupby(classes, observed=True)[list(names.values())].sum() / 1e6


def test_as_many_returns_itemize_as_the_irs_counts():
    """Under the law of 2023, in every class of income. The old file had 77.7 million."""
    mine, irs = _itemizers_of_2023(), _itemizers_the_irs_counts()
    assert mine["itemize"].sum() == pytest.approx(14.9, abs=0.05)
    assert irs["itemize"].sum() == pytest.approx(14.9, abs=0.05)
    assert mine["itemize"].to_numpy() == pytest.approx(irs["itemize"].to_numpy(), rel=0.10)


def test_the_state_taxes_of_itemizers_are_close_in_every_class_but_one():
    """From $500,000 to $1 million one couple stands for 53,000 returns, and its draw was high.

    Since each class has the IRS's amount of each kind of income, a survey row with much
    interest or a large gain counts for many more returns than before
    (``planning/lanes/REVIEW_income_mix.md``, section 9).
    """
    mine, irs = _itemizers_of_2023()["taxes"], _itemizers_the_irs_counts()["taxes"]
    gaps = (mine / irs - 1).to_numpy()
    of_that_class = gaps[5]
    assert np.abs(np.delete(gaps, 5)).max() < 0.05
    assert of_that_class == pytest.approx(0.19, abs=0.01)

    returns = impute_salt_and_itemized(load_filed_returns())
    there = returns[(returns["agi"] >= 500_000) & (returns["agi"] < 1_000_000)]
    couple = there.loc[there["weight"].idxmax()]
    assert couple["married"] == 1
    text = " ".join((ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8").split())
    share = couple["state_and_local_taxes"] / couple["agi"]
    assert (
        f"One couple there stands for {couple['weight'] / 1e3:.0f},000 returns and drew a state "
        f"tax of {share:.0%} of its income, so what that class itemizes for state and local taxes "
        f"is {of_that_class:.0%} above the IRS's amount. In every other class it is within 5%."
    ) in text


def test_the_mortgage_interest_in_the_file_is_close_to_what_the_irs_counts():
    """Within a tenth in every class of income, for the amount and for who deducts it."""
    mine, irs = _itemizers_of_2023(), _itemizers_the_irs_counts()
    for column in ("with_interest", "interest"):
        assert mine[column].to_numpy() == pytest.approx(irs[column].to_numpy(), rel=0.10), column


def _alike(n: int, **columns) -> pd.DataFrame:
    row = {"weight": 1.0, "agi": 300_000.0, "married": 1, "claimed": 0}
    return pd.DataFrame({"id": np.arange(n), **{k: [v] * n for k, v in (row | columns).items()}})


def test_a_draw_belongs_to_the_return_and_not_to_the_run():
    returns = _alike(2_000)
    first = impute_salt_and_itemized(returns)
    mixed = impute_salt_and_itemized(returns.sample(frac=1.0, random_state=1)).sort_index()
    pd.testing.assert_frame_equal(first, mixed)
    # Two returns of the same class differ, as the IRS's do.
    assert first["state_and_local_taxes"].nunique() == len(first)


def test_no_return_deducts_more_gifts_than_the_law_allows():
    """60% of income is the limit, and the rest of the class makes up for what is cut."""
    returns = impute_salt_and_itemized(load_filed_returns())
    gifts = returns["charitable_deductions"] / returns["agi"]
    assert gifts.max() == pytest.approx(GIFTS_AT_MOST)
    # It binds for about 19,000 of 158 million returns, and for one in forty above $10 million.
    at_the_limit = gifts > GIFTS_AT_MOST - 1e-9
    weight, top = returns["weight"], returns["agi"] >= 10_000_000
    assert weight[at_the_limit].sum() == pytest.approx(18_700, abs=1_000)
    assert weight[at_the_limit & top].sum() / weight[top].sum() == pytest.approx(0.025, abs=0.005)


def test_a_class_keeps_its_total_when_a_draw_is_cut():
    one = np.ones(3)
    cut = _with_ceiling(np.array([0.05, 0.10, 0.85]), 0.6 * one, one)
    assert cut == pytest.approx([0.4 / 3, 0.8 / 3, 0.6])
    # Nothing changes where nothing is above the ceiling.
    below = np.array([0.05, 0.10, 0.55])
    assert _with_ceiling(below, 0.6 * one, one) is below


def test_the_luck_of_the_draw_does_not_decide_what_added_records_deduct():
    """There are 100 of them in a class and status, and one draw can be a third of all gifts."""

    def totals(source: str, first_id: int) -> list[float]:
        returns = _alike(100, agi=20e6, source=source)
        out = impute_salt_and_itemized(returns.assign(id=returns["id"] + first_id))
        amounts = out[["state_and_local_taxes", "itemized_deductions", "charitable_deductions"]]
        return [*amounts.sum(), (out["mortgage_interest"] > 0.0).sum()]

    added = [totals(SYNTHETIC_SOURCE_LABEL, first_id) for first_id in (0, 1_000, 2_000)]
    assert added[1] == pytest.approx(added[0]) and added[2] == pytest.approx(added[0])
    survey = np.array([totals("cps", first_id) for first_id in (0, 1_000, 2_000)])
    assert np.ptp(survey[:, 2]) > 0.2 * added[0][2]
    assert np.ptp(survey[:, 3]) > 0


def test_a_state_with_high_taxes_draws_more():
    """The same draw in New York (36) and in Texas (48)."""
    returns = pd.concat([_alike(500, state_fips=36), _alike(500, state_fips=48)])
    taxes = impute_salt_and_itemized(returns)["state_and_local_taxes"].to_numpy()
    more = taxes[:500] / taxes[500:]
    assert more.min() == pytest.approx(more.max())
    assert 1.5 < more[0] < 4.0


def test_low_incomes_and_the_returns_of_dependents_have_no_deductions():
    returns = pd.concat([_alike(5, agi=14_999.0), _alike(5, claimed=1), _alike(5)])
    out = impute_salt_and_itemized(returns)
    assert (out["itemized_deductions"][:10] == 0.0).all()
    assert (out["itemized_deductions"][10:] > 0.0).all()
    gifts = out["charitable_deductions"]
    assert (gifts <= out["itemized_deductions"] - out["state_and_local_taxes"] + 1e-9).all()


def test_a_file_with_deductions_keeps_them():
    returns = _alike(3, state_and_local_taxes=1.0, itemized_deductions=2.0)
    assert impute_salt_and_itemized(returns) is returns


# ── One default population, read by every microsim surface ─────────────────
@pytest.fixture(scope="module")
def default_population():
    from fiscal_model.microsim.population import load_default_population

    return load_default_population()


def test_every_reader_sees_the_same_families(default_population):
    """The credit pages leave out a dependent's own return, which Build's overlaps count."""
    from fiscal_model import credits_current_law, credits_microdata
    from fiscal_model.microsim.population import without_dependents
    from fiscal_model.microsim.year_law import households_in

    families = without_dependents(default_population)
    assert len(households_in(2026)) == len(default_population)
    assert len(credits_current_law._families()) == len(families)
    assert len(credits_microdata._base_population()) == len(families)


def test_distribution_engine_reads_the_default_population(monkeypatch, default_population):
    import fiscal_model.microsim.population as population_mod
    from fiscal_model.distribution_engine import DistributionalEngine
    from fiscal_model.microsim import families_by_year
    from fiscal_model.policies import PolicyType, TaxPolicy

    # What an earlier test left in these would hide the reads.
    families_by_year._households.cache_clear()
    families_by_year.growth_of_families.cache_clear()
    families_by_year._pay_and_car_shares.cache_clear()
    calls = []

    def spy(path=None):
        calls.append(path)
        return default_population.copy()

    monkeypatch.setattr(population_mod, "load_default_population", spy)
    policy = TaxPolicy(
        name="t", description="t", policy_type=PolicyType.INCOME_TAX,
        rate_change=0.01, affected_income_threshold=400_000,
    )
    DistributionalEngine().analyze_policy_microsim(policy)
    # Once for the families, once for how much their incomes grow, and once for what they deduct
    # for tips, overtime and car loans, each time the default file.
    assert calls == [None, None, None]
