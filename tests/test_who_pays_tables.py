"""Every "Who pays" table on the site agrees with the score on its page.

``planning/lanes/REVIEW_who_pays_tables.md``. The tables used to carry their own
totals, several started from the wrong law, two groups of pages shared one
table, and some averages counted only the people a proposal reaches.

``planning/lanes/REVIEW_distribution_sources.md``. Some split their tax change by
shares nobody could trace. Those pages now show a published table or none.

``planning/lanes/REVIEW_who_pays_year.md``. Most set the law of 2025 on the incomes of 2023.
Now a table's families have the incomes and the law of the year it shows.
"""

from __future__ import annotations

from functools import cache
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import api
from fiscal_model.cbo_income_detail import income_per_return_growth
from fiscal_model.distribution import DistributionalEngine, IncomeGroup, IncomeGroupType
from fiscal_model.distribution_core import DistributionalAnalysis, DistributionalResult
from fiscal_model.distribution_laws import (
    expired_rate_schedule,
    first_year_in_force,
    policy_to_microsim_law,
)
from fiscal_model.distribution_table import (
    MAXIMUM_TEST_NOTE,
    MORTGAGE_TEST_NOTE,
    PAYROLL_TEST_NOTE,
    SALT_DEDUCTION_TEST_NOTE,
    SALT_TEST_NOTE,
    score_year,
    table_scale,
)
from fiscal_model.microsim.engine import MicroTaxCalculator
from fiscal_model.microsim.population import load_default_population
from fiscal_model.microsim.year_law import calculator_in
from fiscal_model.policies import CapitalGainsPolicy, PolicyType, TaxPolicy
from fiscal_model.preset_ids import resolve_preset
from fiscal_model.result_views import distribution_view
from fiscal_model.tax_expenditures_core import raised_cap_schedule, salt_cap_schedule

#: The figures below were worked out on CBO's February 2026 projection.
pytestmark = pytest.mark.usefixtures("february_2026")

#: Pages whose split comes from the household file, and that file's own total
#: for the table's year, in billions. Its incomes and its law of that year are CBO's.
HOUSEHOLD_PAGES = {
    "across-the-board-rate-cut-5pp": -535.8,
    "ctc-extension": -67.6,
    "medicare-surcharge-2pp": 67.3,
    "middle-class-rate-cut-2pp": -142.6,
    "millionaire-surtax-5pp": 111.5,
    "millionaires-surtax-act": 222.4,
    "mortgage-deduction-eliminate": 37.9,
    "salt-cap-40k-permanent": -33.7,
    "salt-cap-repeal": -75.2,
    "salt-deduction-eliminate": 44.6,
    "tcja-rates-only": -319.0,
    "top-rate-39-6": 54.9,
    "top-rate-45": 129.7,
    "ultra-millionaire-surtax-3pp": 57.0,
    "working-americans-surtax": 232.4,
    "working-americans-tax-cut": -129.4,
}
#: The same for the payroll taxes. The file is weighted to the IRS's counts of pay for them
#: (``tests/test_pay_by_income.py``).
PAYROLL_PAGES = {
    "niit-expand": 30.2,
    "ss-cap-90pct": 105.7,
    "ss-cap-eliminate": 268.0,
    "ss-donut-250k": 205.8,
    "ss-payroll-rate-13-4": 122.8,
}
COUNTED_PAGES = {**HOUSEHOLD_PAGES, **PAYROLL_PAGES}
#: Pages whose score adds up families, so the table is the score itself.
#: For each: how the change divides among the five income groups, and the credit
#: in law its first note names.
SCORED_FAMILY_PAGES = {
    "american-family-act-child-credit": (
        [0.147, 0.295, 0.204, 0.216, 0.137],
        "$2,200 a child in 2026",
    ),
    "ctc-expansion-2021": ([0.189, 0.326, 0.191, 0.200, 0.094], "$2,200 a child in 2026"),
    "eitc-childless-expansion": ([0.490, 0.510, 0.0, 0.0, 0.0], "at most $664 in 2026"),
    "keep-your-pay-act": ([0.056, 0.128, 0.210, 0.349, 0.257], "today's law in 2026"),
}
#: The same for the deductions that end after 2028, which cost nothing before 2029: the shares of
#: the five groups, and the share of families that pay less.
TEMPORARY_DEDUCTION_PAGES = {
    "car-loan-interest-deduction-permanent": ([0.0, 0.121, 0.211, 0.313, 0.355], 3.0),
    "overtime-deduction-permanent": ([0.0, 0.140, 0.256, 0.353, 0.251], 13.6),
    "senior-deduction-permanent": ([0.0, 0.075, 0.225, 0.430, 0.270], 15.1),
    "tips-deduction-permanent": ([0.0, 0.167, 0.337, 0.375, 0.121], 3.3),
}
#: Pages whose split comes from IRS income classes.
BRACKET_PAGES = {"charitable-deduction-cap"}
#: Pages that show somebody else's table, and that table's own total in billions.
PUBLISHED_PAGES = {
    "corporate-15pct": -68.0,
    "corporate-28pct": 68.0,
    "tcja-extension-no-salt-cap": -517.0,
    "tcja-full-extension": -382.1,
}
PAGES = sorted(
    {
        *COUNTED_PAGES,
        *SCORED_FAMILY_PAGES,
        *TEMPORARY_DEDUCTION_PAGES,
        *BRACKET_PAGES,
        *PUBLISHED_PAGES,
    }
)
#: Pages of proposals that reach part of a tax break. Only the split of the whole
#: break is published, so they quote it and show no table.
WHOLE_BREAK_PAGES = {"cap-employer-health-exclusion", "step-up-basis-eliminate"}


@cache
def _page(preset_id: str):
    """One proposal, its score and its tables, built as the export builds them."""
    policy, use_real_data = api._build_preset_policy(resolve_preset(preset_id), start_year=2026)
    start = max(policy.start_year, 2026)
    scorer = api.FiscalPolicyScorer(start_year=start, use_real_data=use_real_data)
    result = scorer.score_policy(policy, dynamic=False)
    return policy, result, distribution_view(policy, result)


def _fifths(preset_id: str) -> dict:
    return _page(preset_id)[2]["groupings"]["quintile"]


def _table(preset_id: str) -> dict:
    """The first table on a page: fifths, or income ranges where that is all there is."""
    groupings = _page(preset_id)[2]["groupings"]
    return groupings.get("quintile") or groupings["jct_dollar"]


def _returns(**columns: list[float]) -> pd.DataFrame:
    """A small file of single filers with nothing but the columns given."""
    n = len(next(iter(columns.values())))
    frame = pd.DataFrame(
        {
            name: np.zeros(n)
            for name in (
                "wages",
                "interest_income",
                "dividend_income",
                "capital_gains",
                "social_security",
                "unemployment",
                "children",
                "married",
            )
        }
    )
    frame["weight"] = 1.0
    frame["age_head"] = 45
    for name, values in columns.items():
        frame[name] = values
    frame["agi"] = frame["wages"] + frame["capital_gains"] + frame["dividend_income"]
    return frame


class TestSiteTables:
    def test_which_pages_have_a_table(self):
        ids = [info.id for info in api.list_presets().presets]
        assert {i for i in ids if _page(i)[2]["available"]} == set(PAGES)
        reasons = {i: _page(i)[2]["reason"] for i in ids if not _page(i)[2]["available"]}
        assert {i for i, r in reasons.items() if r == "no_published_split"} == WHOLE_BREAK_PAGES

    @pytest.mark.parametrize("preset_id", sorted(WHOLE_BREAK_PAGES))
    def test_a_page_without_a_table_quotes_what_is_published(self, preset_id):
        view = _page(preset_id)[2]
        assert view["groupings"] == {}
        assert view["notes"][0].startswith("I found no published split")
        assert "Congressional Budget Office" in view["notes"][0]
        assert view["sources"][0]["url"].startswith("https://www.cbo.gov/")

    @pytest.mark.parametrize("preset_id", PAGES)
    def test_the_table_adds_up_to_the_score(self, preset_id):
        _, result, view = _page(preset_id)
        # A score that is worked out by tax year has its table for one of them, because a
        # fiscal year holds money from two.
        by_tax_year = result.tax_year_revenue_effect
        in_year = result.static_revenue_effect if by_tax_year is None else by_tax_year
        effect = {int(y): float(x) for y, x in zip(result.years, in_year, strict=True)}
        for table in view["groupings"].values():
            total = table["total_tax_change_billions"]
            assert table["scaled_to_score"] is True
            assert table["tax_year"] is (by_tax_year is not None)
            assert total == pytest.approx(effect[table["year"]])
            groups = table["groups"]
            # A published table's averages and dollars are each rounded, and the
            # Treasury's leaves families with negative income out of its groups. The others
            # count whole returns, which matters by a millionth in a group of a million.
            published = table["engine"] == "published"
            near = {"rel": 4e-3, "abs": 0.1} if published else {"rel": 2e-6, "abs": 1e-6}
            assert sum(
                g["avg_tax_change"] * g["returns_millions"] / 1e3 for g in groups
            ) == pytest.approx(total, **near)
            assert sum(g["share_of_total"] for g in groups) == pytest.approx(
                1.0, abs=2e-3 if published else 1e-6
            )
            for g in groups:
                assert g["avg_tax_change"] * g["returns_millions"] / 1e3 == pytest.approx(
                    g["share_of_total"] * total, **near
                )

    @pytest.mark.parametrize("preset_id", sorted(COUNTED_PAGES))
    def test_the_household_file_gives_the_registered_total(self, preset_id):
        table = _fifths(preset_id)
        assert table["engine"] == "microsim"
        assert table["income_year"] == table["year"] >= 2026
        assert table["own_total_billions"] == pytest.approx(COUNTED_PAGES[preset_id], abs=0.1)

    @pytest.mark.parametrize("preset_id", sorted(SCORED_FAMILY_PAGES))
    def test_a_score_built_from_families_is_its_own_table(self, preset_id):
        policy, _, view = _page(preset_id)
        assert set(view["groupings"]) == {"quintile", "decile", "jct_dollar"}
        families = policy.changes_by_family(2026)
        for table in view["groupings"].values():
            assert (table["engine"], table["unit"]) == ("score", "family")
            assert table["year"] == table["income_year"] == 2026
            assert table["own_total_billions"] is None
            assert table["counts_measured"] is True
            assert sum(g["returns_millions"] for g in table["groups"]) == pytest.approx(
                families["weight"].sum() / 1e6, abs=1e-4
            )
            for g in table["groups"]:
                assert g["pct_of_income"] is g["baseline_etr"] is g["new_etr"] is None
            # Nothing is scaled: the table's own total is the score's.
            raw = DistributionalEngine().analyze_policy(policy, year=2026)
            assert table["total_tax_change_billions"] == pytest.approx(raw.total_tax_change)
        shares, credit_in_law = SCORED_FAMILY_PAGES[preset_id]
        fifths = view["groupings"]["quintile"]["groups"]
        assert [g["share_of_total"] for g in fifths] == pytest.approx(shares, abs=0.001)
        if preset_id == "keep-your-pay-act":
            # Only the two credits are worked out family by family, and the note says so.
            law, who = view["notes"][:2]
            assert law.startswith("The score works out the two credits family by family")
        else:
            opening, law, who = view["notes"][:3]
            assert opening.startswith("The score adds up families one by one")
        assert credit_in_law in law
        assert "do not file a tax return" in who
        nothing_taxed = families["weight"][families["agi"] == 0].sum() / 1e6
        assert f"About {nothing_taxed:.0f} million of the families" in who
        # The note says that they make up about a third of the lowest fifth.
        assert nothing_taxed / fifths[0]["returns_millions"] == pytest.approx(1 / 3, abs=0.02)

    @pytest.mark.parametrize("preset_id", sorted(TEMPORARY_DEDUCTION_PAGES))
    def test_a_kept_deduction_is_split_by_its_own_families(self, preset_id):
        view = _page(preset_id)[2]
        assert set(view["groupings"]) == {"quintile", "decile", "jct_dollar"}
        for table in view["groupings"].values():
            assert (table["engine"], table["unit"]) == ("score", "family")
            assert table["year"] == table["income_year"] == 2029
            assert table["own_total_billions"] is None
            assert table["counts_measured"] is True
            assert table["pct_with_increase"] == 0.0
        shares, paying_less = TEMPORARY_DEDUCTION_PAGES[preset_id]
        fifths = view["groupings"]["quintile"]
        assert [g["share_of_total"] for g in fifths["groups"]] == pytest.approx(shares, abs=0.001)
        assert fifths["pct_with_decrease"] == pytest.approx(paying_less, abs=0.1)
        assert view["notes"][0].startswith("The score adds up families one by one")
        assert "For 2029 they have the number of people" in view["notes"][2]

    @pytest.mark.parametrize("preset_id", sorted(BRACKET_PAGES))
    def test_the_bracket_method_counts_nobody(self, preset_id):
        table = _fifths(preset_id)
        assert table["engine"] == "synthetic"
        assert table["income_year"] == 2022
        assert table["counts_measured"] is False
        assert table["pct_with_increase"] is None
        assert all(g["pct_with_decrease"] is None for g in table["groups"])

    @pytest.mark.parametrize("preset_id", sorted(PUBLISHED_PAGES))
    def test_a_published_table_is_the_sources_own(self, preset_id):
        view = _page(preset_id)[2]
        corporate = preset_id.startswith("corporate")
        assert set(view["groupings"]) == ({"jct_dollar"} if corporate else {"quintile", "decile"})
        assert all(s["url"].startswith("https://") for s in view["sources"])
        assert "I did not calculate" in view["notes"][0]
        for table in view["groupings"].values():
            assert table["engine"] == "published"
            assert table["unit"] == ("tax_unit" if corporate else "family")
            assert table["income_year"] == (2021 if corporate else 2025)
            assert table["own_total_billions"] == pytest.approx(
                PUBLISHED_PAGES[preset_id], abs=0.05
            )
            assert table["counts_measured"] is False
            assert table["reading"].endswith(".")
            for g in table["groups"]:
                assert g["pct_with_increase"] is None and g["pct_with_decrease"] is None
                assert (g["baseline_etr"] is None) is corporate
                assert (g["pct_of_income"] is None) is corporate

    def test_only_a_published_table_names_a_source_and_explains_its_groups(self):
        for preset_id in set(PAGES) - set(PUBLISHED_PAGES):
            view = _page(preset_id)[2]
            assert "sources" not in view
            assert all("reading" not in table for table in view["groupings"].values())

    def test_the_pages_on_two_deductions_say_which_published_table_they_were_checked_against(self):
        def told(note: str) -> set[str]:
            return {p for p in PAGES if note in _page(p)[2]["notes"]}

        assert told(SALT_TEST_NOTE) == {"salt-cap-repeal", "salt-cap-40k-permanent"}
        assert told(SALT_DEDUCTION_TEST_NOTE) == {"salt-deduction-eliminate"}
        assert told(MORTGAGE_TEST_NOTE) == {"mortgage-deduction-eliminate"}

    def test_the_payroll_pages_say_which_published_table_they_were_checked_against(self):
        def told(note: str) -> set[str]:
            return {p for p in PAGES if note in _page(p)[2]["notes"]}

        of_2026 = MAXIMUM_TEST_NOTE.format(low=130_000, high=300_000)
        assert told(of_2026) == {"ss-cap-90pct", "ss-cap-eliminate", "ss-donut-250k"}
        assert told(PAYROLL_TEST_NOTE) == {"ss-payroll-rate-13-4"}

    def test_every_household_table_counts_the_families_that_gain_or_lose(self):
        for preset_id in COUNTED_PAGES:
            table = _fifths(preset_id)
            assert (table["unit"], table["counts_measured"]) == ("family", True)
        # Few people pay more than today's cap, and many would pay more than $10,000.
        assert _fifths("salt-cap-repeal")["pct_with_decrease"] == pytest.approx(2.36, abs=0.05)
        kept = _fifths("salt-cap-40k-permanent")
        assert kept["pct_with_decrease"] == pytest.approx(8.64, abs=0.05)
        top_rate = _fifths("top-rate-39-6")
        assert 0 < top_rate["groups"][-1]["pct_with_increase"] < 100
        assert top_rate["groups"][0]["pct_with_increase"] == 0

    def test_no_two_pages_share_a_table(self):
        tables = {
            tuple(round(g["avg_tax_change"], 2) for g in _table(p)["groups"]) for p in PAGES
        }
        assert len(tables) == len(PAGES)

    @pytest.mark.parametrize(
        ("preset_id", "year", "basis"),
        [
            ("top-rate-39-6", 2026, "first_year"),
            ("eitc-childless-expansion", 2026, "first_year"),
            ("niit-expand", 2028, "first_full_year"),
            # The tax for the whole of 2026, though a part of it is paid in the next fiscal year.
            ("ss-donut-250k", 2026, "first_year"),
            ("ss-cap-90pct", 2026, "first_year"),
            ("ss-cap-eliminate", 2026, "first_year"),
            ("corporate-28pct", 2027, "first_full_year"),
            ("salt-cap-40k-permanent", 2030, "first_year"),
            ("tips-deduction-permanent", 2029, "first_year"),
            ("ss-payroll-rate-13-4", 2035, "phasing_in"),
        ],
    )
    def test_the_year_is_the_first_full_one(self, preset_id, year, basis):
        table = _table(preset_id)
        assert (table["year"], table["year_basis"]) == (year, basis)

    def test_payroll_taxes_are_never_negative(self):
        """Income classes that lost money had negative wages, so a tax rise cut their tax."""
        for table in _page("ss-payroll-rate-13-4")[2]["groupings"].values():
            assert all(g["avg_tax_change"] >= 0 for g in table["groups"])

    def test_a_rate_rise_lifts_effective_rates_by_its_share_of_income(self):
        table = _fifths("millionaire-surtax-5pp")
        top = table["groups"][-1]
        assert top["new_etr"] > top["baseline_etr"]
        for g in table["groups"][:-1]:
            assert g["new_etr"] == pytest.approx(g["baseline_etr"], abs=1e-6)

    def test_every_page_says_which_laws_or_which_source(self):
        plain = {"across-the-board-rate-cut-5pp", "working-americans-tax-cut"}
        for preset_id in PAGES:
            notes = _page(preset_id)[2]["notes"]
            assert bool(notes) is (preset_id not in plain), preset_id
            assert all(note.endswith(".") and "\N{EM DASH}" not in note for note in notes)

    @pytest.mark.parametrize(
        ("preset_id", "typed", "words"),
        [
            ("middle-class-rate-cut-2pp", 50_000, "$60,000"),
            ("top-rate-39-6", 400_000, "$476,000"),
            ("top-rate-45", 609_350, "$726,000"),
            ("millionaire-surtax-5pp", 1_000_000, "$1,191,000"),
        ],
    )
    def test_a_typed_threshold_is_shown_in_the_dollars_of_the_table(self, preset_id, typed, words):
        """It is typed in the dollars of 2023 and rises with incomes, as in the score."""
        policy, _, view = _page(preset_id)
        assert policy.affected_income_threshold == typed
        said = f"The threshold rises with incomes, as in the score, and is about {words} in 2026."
        assert said in view["notes"][0]
        law = policy_to_microsim_law(policy, 2026)
        growth = income_per_return_growth("cbo_feb_2026", 2023, 2026)
        assert law.reform["income_rate_change_threshold"] == pytest.approx(typed * growth)

    def test_taxes_not_paid_on_a_return_say_who_is_assumed_to_bear_them(self):
        assumed = {p for p in PAGES if any("I assume" in n for n in _page(p)[2]["notes"])}
        # Here the assumption is who claims.
        assumed -= {
            "car-loan-interest-deduction-permanent",
            "overtime-deduction-permanent",
            "tips-deduction-permanent",
        }
        assert assumed == {
            "ss-cap-90pct",
            "ss-cap-eliminate",
            "ss-donut-250k",
            "ss-payroll-rate-13-4",
        }
        for preset_id in ("corporate-15pct", "corporate-28pct"):
            assert "owners of capital" in _page(preset_id)[2]["notes"][1]

    @pytest.mark.parametrize(
        ("preset_id", "shares"),
        [
            ("ss-cap-eliminate", [0.005, 0.233, 0.248, 0.514]),
            ("ss-donut-250k", [0.0, 0.125, 0.241, 0.635]),
            ("ss-cap-90pct", [0.012, 0.518, 0.318, 0.152]),
            ("niit-expand", [0.0, 0.093, 0.159, 0.748]),
        ],
    )
    def test_who_pays_a_tax_on_high_pay(self, preset_id, shares):
        """From $100,000, $200,000, $500,000 and $1 million up. Below that nobody pays."""
        by_income = _page(preset_id)[2]["groupings"]["jct_dollar"]["groups"]
        *lower, low, middle, high, highest = by_income
        found = [g["share_of_total"] for g in (low, middle, high, highest)]
        assert found == pytest.approx(shares, abs=0.001)
        assert all(g["avg_tax_change"] == 0 for g in lower)


class TestTwoLaws:
    def test_no_settings_is_the_plain_calculation(self):
        """The SALT cap and Rescue Plan tests rest on this: their starting law is empty."""
        returns = load_default_population().iloc[::20]
        calculator = MicroTaxCalculator(year=2026)
        plain = calculator.calculate(returns)
        pd.testing.assert_frame_equal(calculator.apply_reform(returns, {}), plain)

    @pytest.mark.parametrize(
        ("preset_id", "reform"),
        [
            ("salt-cap-repeal", {"salt_cap": None}),
            ("salt-deduction-eliminate", {"salt_cap": 0.0}),
            ("mortgage-deduction-eliminate", {"mortgage_interest_limit": 0.0}),
        ],
    )
    def test_the_pages_on_two_deductions_start_from_the_cap_of_the_year(self, preset_id, reform):
        """The calculator of a year has that year's cap, so the starting side is empty."""
        for year in (2026, 2030):
            law = policy_to_microsim_law(_page(preset_id)[0], year)
            assert (law.baseline, law.reform) == ({}, reform)
            assert calculator_in(year).salt_cap == salt_cap_schedule(year)
        # The cap of 2026 is $40,400 and falls with income. It is back at $10,000 in 2030.
        assert salt_cap_schedule(2026).limitation_amount == 40_400
        assert salt_cap_schedule(2030).caps_at(np.array([50_000.0])) == [10_000.0]

    def test_keeping_the_raised_salt_cap_changes_nothing_until_2030(self):
        policy = _page("salt-cap-40k-permanent")[0]
        assert first_year_in_force(policy) == 2030
        before = policy_to_microsim_law(policy, 2029)
        assert before.baseline == {}
        assert before.reform == {"salt_cap": calculator_in(2029).salt_cap}
        after = policy_to_microsim_law(policy, 2030)
        assert after.baseline == {}
        assert after.reform == {"salt_cap": raised_cap_schedule(2030)}

    @pytest.mark.parametrize(
        ("preset_id", "year", "amount"),
        [
            ("ctc-extension", 2026, 1_000),
            ("ctc-expansion-2021", 2026, 2_200),
            ("ctc-expansion-2021", 2035, 2_700),
        ],
    )
    def test_child_credits_start_from_the_credit_their_score_starts_from(
        self, preset_id, year, amount
    ):
        law = policy_to_microsim_law(_page(preset_id)[0], year)
        assert law.baseline["ctc_amount"] == amount
        assert law.reform["ctc_amount"] > amount

    def test_the_childless_credit_starts_from_the_credit_in_law(self):
        law = policy_to_microsim_law(_page("eitc-childless-expansion")[0], 2027)
        assert law.baseline["eitc_childless_max_credit"] == 681
        assert law.reform["eitc_childless_max_credit"] == 1_883
        assert (law.baseline["eitc_childless_min_age"], law.reform["eitc_childless_min_age"]) == (
            25,
            19,
        )

    def test_the_rates_only_extension_starts_from_the_expired_schedule(self):
        law = policy_to_microsim_law(_page("tcja-rates-only")[0], 2026)
        assert law.reform == {}
        schedule = law.baseline["ordinary_schedule"]
        assert schedule == expired_rate_schedule(2026)
        assert schedule["rates"] == pytest.approx([0.10, 0.15, 0.25, 0.28, 0.33, 0.35, 0.396])
        for status in ("single", "married"):
            assert schedule[status][0] == 0
            assert schedule[status] == sorted(schedule[status])
        # The whole-package extensions have no such mapping.
        assert policy_to_microsim_law(_page("tcja-full-extension")[0]) is None
        assert policy_to_microsim_law(_page("tcja-extension-no-salt-cap")[0]) is None

    @pytest.mark.parametrize(
        ("preset_id", "income"),
        [
            ("top-rate-39-6", None),
            ("millionaire-surtax-5pp", "taxable"),
            ("medicare-surcharge-2pp", "taxable"),
            ("ultra-millionaire-surtax-3pp", "agi"),
        ],
    )
    def test_an_added_rate_applies_to_the_income_its_score_uses(self, preset_id, income):
        policy = _page(preset_id)[0]
        law = policy_to_microsim_law(policy)
        assert law.reform.get("income_rate_change_base") == income
        assert policy.ordinary_income_base is (income is None)

    def test_temporary_deductions_start_after_they_expire(self):
        assert first_year_in_force(_page("tips-deduction-permanent")[0]) == 2029
        assert first_year_in_force(_page("top-rate-39-6")[0]) == 2026

    def test_a_capital_gains_rate_change_maps_and_no_change_does_not(self):
        def policy(change: float) -> CapitalGainsPolicy:
            return CapitalGainsPolicy(
                name="gains",
                description="",
                policy_type=PolicyType.CAPITAL_GAINS_TAX,
                rate_change=change,
                affected_income_threshold=1_000_000,
            )

        law = policy_to_microsim_law(policy(0.05), 2025)
        assert law.reform == {
            "capital_gains_rate_change": 0.05,
            # A million in the dollars of 2023, at the incomes of 2025.
            "capital_gains_rate_change_threshold": pytest.approx(
                1e6 * income_per_return_growth("cbo_feb_2026", 2023, 2025)
            ),
        }
        assert policy_to_microsim_law(policy(0.0)) is None


class TestHouseholdCalculator:
    """By-hand checks of the settings this lane added."""

    @pytest.mark.parametrize("change", [0.05, -0.30])
    def test_a_gains_rate_change_reaches_gains_stacked_above_the_threshold(self, change):
        returns = _returns(wages=[100_000.0, 300_000.0], capital_gains=[50_000.0, 50_000.0])
        calculator = MicroTaxCalculator(year=2025)
        before = calculator.calculate(returns)
        after = calculator.apply_reform(
            returns,
            {"capital_gains_rate_change": change, "capital_gains_rate_change_threshold": 120_000},
        )
        taxable = before["taxable_income"].to_numpy()
        # The first filer's gains straddle the threshold; the second's sit above it.
        reached = np.array([taxable[0] - 120_000, 50_000])
        # A cut cannot take the 15 percent rate below zero.
        expected = reached * max(change, -0.15)
        np.testing.assert_allclose(after["final_tax"] - before["final_tax"], expected)

    @pytest.mark.parametrize(
        ("base", "income"),
        [
            ("ordinary", lambda r: r["taxable_income"] - r["capital_gains"]),
            ("taxable", lambda r: r["taxable_income"]),
            ("agi", lambda r: r["agi"]),
        ],
    )
    def test_the_added_rate_applies_to_the_named_income(self, base, income):
        returns = _returns(wages=[400_000.0], capital_gains=[300_000.0])
        calculator = MicroTaxCalculator(year=2025)
        before = calculator.calculate(returns)
        after = calculator.apply_reform(
            returns,
            {
                "income_rate_change": 0.02,
                "income_rate_change_threshold": 100_000,
                "income_rate_change_base": base,
            },
        )
        added = float((after["final_tax"] - before["final_tax"]).iloc[0])
        assert added == pytest.approx(0.02 * (float(income(before).iloc[0]) - 100_000))

    def test_an_unknown_income_is_refused(self):
        with pytest.raises(ValueError, match="income_rate_change_base"):
            MicroTaxCalculator(year=2025).apply_reform(
                _returns(wages=[50_000.0]),
                {"income_rate_change": 0.01, "income_rate_change_base": "wages"},
            )

    @pytest.mark.parametrize("year", [2025, 2028, 2031])
    def test_the_shrinking_salt_cap_is_the_same_for_one_filer_or_many(self, year):
        schedule = salt_cap_schedule(year)
        incomes = np.array([0.0, 100_000.0, 500_000.0, 550_000.0, 600_000.0, 5_000_000.0])
        assert schedule.caps_at(incomes) == pytest.approx(
            [schedule.cap_at(income) for income in incomes]
        )


class TestScoreYear:
    @staticmethod
    def _score(*effects: float) -> SimpleNamespace:
        return SimpleNamespace(
            years=np.arange(2026, 2026 + len(effects)), static_revenue_effect=np.array(effects)
        )

    @pytest.mark.parametrize(
        ("effects", "expected"),
        [
            ((10.0, 10.5, 11.0), (2026, "first_year", 10.0)),
            ((-10.0, -10.5, -11.0), (2026, "first_year", -10.0)),
            ((7.0, 10.0, 10.5), (2027, "first_full_year", 10.0)),
            ((0.0, 0.0, 7.0, 10.0, 10.5), (2029, "first_full_year", 10.0)),
            ((0.0, 0.0, 10.0, 10.5), (2028, "first_year", 10.0)),
            ((1.0, 2.0, 3.0, 4.0), (2029, "phasing_in", 4.0)),
            ((0.0, 0.0, 5.0), (2028, "first_year", 5.0)),
        ],
    )
    def test_rule(self, effects, expected):
        found = score_year(self._score(*effects))
        assert (found.year, found.basis, found.billions) == expected

    def test_a_score_with_no_effect_has_no_year(self):
        assert score_year(self._score(0.0, 0.0, 0.01)) is None


class TestScaling:
    """One factor puts a table on its score, or nothing does."""

    @staticmethod
    def _analysis(*changes: float) -> DistributionalAnalysis:
        policy = _page("top-rate-39-6")[0]
        results = [
            DistributionalResult(
                income_group=IncomeGroup(
                    name=f"group {i}", floor=0, ceiling=None, num_returns=1_000_000
                ),
                tax_change_total=change,
                tax_change_avg=change * 1e3,
                tax_change_pct_income=0.0,
                share_of_total_change=change / sum(changes),
                pct_with_increase=0.0,
                pct_with_decrease=0.0,
                pct_unchanged=100.0,
                baseline_etr=0.1,
                new_etr=0.1,
            )
            for i, change in enumerate(changes)
        ]
        return DistributionalAnalysis(
            policy=policy,
            year=2026,
            group_type=IncomeGroupType.QUINTILE,
            results=results,
            total_tax_change=sum(changes),
            engine="microsim",
        )

    def _view(self, *changes: float) -> dict:
        policy, result, _ = _page("top-rate-39-6")
        engine = SimpleNamespace(
            data_year=2022, analyze_policy=lambda *args, **kwargs: self._analysis(*changes)
        )
        return distribution_view(policy, result, engine)["groupings"]["quintile"]

    def test_groups_that_move_together_are_scaled(self):
        table = self._view(1.0, 3.0)
        score = score_year(_page("top-rate-39-6")[1])
        assert table["scaled_to_score"] is True
        assert table["total_tax_change_billions"] == pytest.approx(score.billions)
        assert table["own_total_billions"] == pytest.approx(4.0)

    def test_a_table_that_adds_up_keeps_its_dollars_whichever_way_its_groups_go(self):
        score = score_year(_page("top-rate-39-6")[1]).billions
        table = self._view(-0.5 * score, 1.5 * score)
        assert table["scaled_to_score"] is True
        assert table["total_tax_change_billions"] == pytest.approx(score)
        assert [g["share_of_total"] for g in table["groups"]] == pytest.approx([-0.5, 1.5])

    @pytest.mark.parametrize(
        "changes", [(-1.0, 5.0), (-1.0, -3.0)], ids=["some gain", "wrong direction"]
    )
    def test_otherwise_the_method_keeps_its_own_dollars(self, changes):
        table = self._view(*changes)
        assert table["scaled_to_score"] is False
        assert table["total_tax_change_billions"] == pytest.approx(sum(changes))
        assert [g["avg_tax_change"] for g in table["groups"]] == pytest.approx(
            [c * 1e3 for c in changes]
        )
        assert [g["returns_millions"] for g in table["groups"]] == [1.0, 1.0]

    def test_a_group_whose_combined_income_is_below_zero_has_no_rate(self):
        """Business losses do this to the lowest tenth of the IRS tables. It paid tax all the same."""
        analysis = self._analysis(1.0, 3.0)
        analysis.results[0].income_group.total_agi = -100.0
        analysis.results[1].income_group.total_agi = 500.0
        policy, result, _ = _page("top-rate-39-6")
        engine = SimpleNamespace(data_year=2022, analyze_policy=lambda *args, **kwargs: analysis)
        first, second = distribution_view(policy, result, engine)["groupings"]["quintile"]["groups"]
        assert (first["pct_of_income"], first["baseline_etr"], first["new_etr"]) == (None,) * 3
        assert first["avg_tax_change"] > 0
        assert first["share_of_total"] == pytest.approx(0.25)
        assert second["baseline_etr"] == pytest.approx(0.1)
        assert second["new_etr"] is not None

    def test_returns_and_incomes_grow_with_the_scores_own_projection(self):
        _, result, _ = _page("top-rate-39-6")
        scale = table_scale(self._analysis(1.0, 3.0), score_year(result), result, 2023)
        assert 1.0 < scale.returns < scale.incomes
        same_year = table_scale(self._analysis(1.0, 3.0), score_year(result), result, 2026)
        assert (same_year.returns, same_year.incomes) == (1.0, 1.0)


def test_a_proposal_that_is_not_a_tax_has_no_table():
    view = distribution_view(SimpleNamespace(name="spending"), result=None)
    assert view == {"available": False, "reason": "not_a_tax_policy", "notes": [], "groupings": {}}


def test_averages_count_every_return_in_the_bracket_method():
    """A surtax above $1M reaches few returns in its class; the average is over all of them."""
    engine = DistributionalEngine(data_year=2022)
    policy = TaxPolicy(
        name="surtax",
        description="",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.05,
        affected_income_threshold=1_000_000,
    )
    analysis = engine.analyze_policy(policy, prefer_microsim=False)
    for r in analysis.results:
        assert r.tax_change_avg * r.income_group.num_returns / 1e9 == pytest.approx(
            r.tax_change_total
        )
