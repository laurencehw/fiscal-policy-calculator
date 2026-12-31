"""Which figure Ask leads with, and which published scores stand beside it.

The rules are stated at the top of ``fiscal_model/assistant/benchmarks.py``. The
answer leads with the calculator's own figure, the closest published scores of a
change to today's law stand beside it, and a published score takes the lead only
from a figure that is far from all of them ("within ~2x, never 5x",
``planning/redesign/REDESIGN_PLAN.md`` section 9.3).

The scorer is built as the app and the API build it, on the app's own ten years.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

import api
from fiscal_model.app_data import CBO_SCORE_MAP, PRESET_POLICIES
from fiscal_model.assistant import benchmarks
from fiscal_model.assistant.benchmarks import (
    ALL_EARNINGS,
    ALL_INCOME,
    CAPITAL_GAINS,
    CORPORATE_RATE,
    DIVERGENCE_LIMIT,
    MAX_INCOME_LEVEL_FACTOR,
    MAX_SCALING,
    ORDINARY_RATES,
    SAME_LEVEL_FACTOR,
    build_capability_gate,
    closest_scores,
    in_proportion,
    published_scores,
    rate_level_scores_nearby,
)
from fiscal_model.assistant.knowledge_search import KnowledgeSearcher
from fiscal_model.assistant.tools import AssistantTools
from fiscal_model.baseline import APP_DEFAULT_START_YEAR
from fiscal_model.corporate import CURRENT_CORPORATE_RATE
from fiscal_model.data.irs_soi import IRSSOIData
from fiscal_model.payroll import create_new_payroll_tax
from fiscal_model.policies import PolicyType, SpendingPolicy, TaxPolicy
from fiscal_model.preset_ids import label_for_preset_id
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.validation.benchmark_sources import source_for
from fiscal_model.validation.blind_cbo2027 import BLIND_CASES
from fiscal_model.validation.cbo_scores import KNOWN_SCORES, ScoreSource
from fiscal_model.validation.core import create_policy_from_score

ALL_RATES = "cbo2027_opt37_all_rates_2pp"
FOUR_HIGHEST = "cbo2027_opt37_top4_brackets_2pp"
TWO_HIGHEST = "cbo2027_opt37_top2_brackets_2pp"
SURTAX_20K = "cbo2027_opt38_agi_surtax_low_threshold_2pp"
SURTAX_100K = "cbo2027_opt38_agi_surtax_high_threshold_2pp"
SURTAX_300K = "cbo2027_opt38_agi_surtax_300k_2pp"
GAINS = "cbo2027_opt45_ltcg_qdiv_2pp"
PAYROLL = "cbo2027_opt48_new_payroll_2pct"
CORPORATE_23 = "cbo2027_opt51_corporate_rate_2pp"
CORPORATE_28 = "corporate_28_current_law"
CORPORATE_15 = "corporate_15_current_law"

SCORES = {score.policy_id: score for score in published_scores()}
KNOWLEDGE_DIR = Path(benchmarks.__file__).parent / "knowledge"


@pytest.fixture(scope="module")
def scorer() -> FiscalPolicyScorer:
    return FiscalPolicyScorer(start_year=APP_DEFAULT_START_YEAR)


@pytest.fixture(scope="module")
def tools(scorer: FiscalPolicyScorer) -> AssistantTools:
    return AssistantTools(
        scorer=scorer,
        baseline=scorer.baseline,
        cbo_score_map=CBO_SCORE_MAP,
        presets=PRESET_POLICIES,
        knowledge_searcher=KnowledgeSearcher(KNOWLEDGE_DIR),
        policy_types=PolicyType,
        tax_policy_cls=TaxPolicy,
        spending_policy_cls=SpendingPolicy,
    )


def ask(tools: AssistantTools, policy_type: str, **arguments) -> dict:
    return tools.dispatch(
        "score_hypothetical_policy",
        {"name": "A question", "policy_type": policy_type, **arguments},
    )


# ---------------------------------------------------------------------------
# The published scores on file
# ---------------------------------------------------------------------------


class TestThePublishedScores:
    def test_each_cbo_score_is_its_own_record(self):
        records = {case.case_id: case.score for case in BLIND_CASES}
        for policy_id in benchmarks._CBO_OPTIONS:
            score, record = SCORES[policy_id], records[policy_id]
            assert score.ten_year_billions == record.ten_year_cost
            assert score.rate_change == record.rate_change
            assert score.starts_single == (record.income_threshold or 0.0)
            assert score.source_url == record.source_url
            assert score.source_date == record.source_date
            assert score.years == f"fiscal years {record.budget_window.removeprefix('FY')}"
            assert record.source is ScoreSource.JCT, "the source line credits JCT"

    def test_each_corporate_rate_score_is_its_own_record(self):
        for policy_id, rate, title in benchmarks._CORPORATE_RATES:
            score, record = SCORES[policy_id], source_for(policy_id)
            assert score.ten_year_billions == record.published_10yr_billions
            assert score.rate_change == pytest.approx(rate - CURRENT_CORPORATE_RATE)
            assert score.source_url == record.url
            assert score.years == f"calendar years {record.window.removeprefix('CY')}"
            option = title.partition(":")[0]
            assert option in record.document, "the option's number is typed in the module"

    def test_every_score_is_of_todays_law(self):
        """The law of July 4, 2025 set today's rates and brackets."""
        for score in published_scores():
            assert score.source_date > "2025-07", score.policy_id

    def test_a_new_benchmark_never_changes_an_answer(self, monkeypatch):
        """Ask answered from the accuracy checks' records until 2026-12-25, so
        adding a check there could move an answer."""
        questions = (
            {"policy_type": "corporate_tax", "rate_change": 0.04, "income_threshold": 0.0},
            {"policy_type": "corporate_tax", "rate_change": -0.06, "income_threshold": 0.0},
            {"policy_type": "income_tax", "rate_change": 0.02, "income_threshold": 400_000.0},
            {"policy_type": "capital_gains_tax", "rate_change": 0.02, "income_threshold": 0.0},
        )

        def answers():
            return [
                build_capability_gate(**question, engine_estimate_billions=-300.0)
                for question in questions
            ]

        before = answers()
        for policy_type in ("corporate_tax", "income_tax", "capital_gains_tax"):
            for rate_change in (0.04, -0.06, 0.02):
                record = dataclasses.replace(
                    KNOWN_SCORES["biden_corporate_28"],
                    policy_id="made_up",
                    policy_type=policy_type,
                    rate_change=rate_change,
                    ten_year_cost=-1.0,
                )
                monkeypatch.setitem(KNOWN_SCORES, "made_up", record)
                assert answers() == before


# ---------------------------------------------------------------------------
# Which ones stand beside a question
# ---------------------------------------------------------------------------


class TestWhichScoresAreListed:
    @pytest.mark.parametrize(
        ("kind", "rate_change", "level", "expected"),
        [
            (ORDINARY_RATES, 0.02, 0, [ALL_RATES]),
            (ORDINARY_RATES, -0.05, 0, [ALL_RATES]),
            (ORDINARY_RATES, 0.02, 20_000, [FOUR_HIGHEST, ALL_RATES]),
            (ORDINARY_RATES, 0.02, 100_000, [FOUR_HIGHEST, ALL_RATES]),
            (ORDINARY_RATES, 0.02, 200_000, [FOUR_HIGHEST, TWO_HIGHEST]),
            (ORDINARY_RATES, 0.02, 400_000, [TWO_HIGHEST]),
            (ORDINARY_RATES, 0.02, 600_000, [TWO_HIGHEST]),
            (ORDINARY_RATES, 0.02, 800_000, []),
            (ORDINARY_RATES, 0.02, 10_000_000, []),
            (ALL_INCOME, 0.02, 0, []),
            (ALL_INCOME, 0.02, 20_000, [SURTAX_20K]),
            (ALL_INCOME, 0.02, 60_000, [SURTAX_20K, SURTAX_100K]),
            (ALL_INCOME, 0.02, 200_000, [SURTAX_100K, SURTAX_300K]),
            (ALL_INCOME, 0.02, 400_000, [SURTAX_300K, SURTAX_100K]),
            (ALL_INCOME, 0.02, 1_000_000, []),
            (CAPITAL_GAINS, 0.02, 0, [GAINS]),
            (CAPITAL_GAINS, 0.02, 400_000, []),
            (ALL_EARNINGS, 0.01, 0, [PAYROLL]),
            (ALL_EARNINGS, -0.02, 0, [PAYROLL]),
            (CORPORATE_RATE, 0.01, 0, [CORPORATE_23]),
            (CORPORATE_RATE, 0.02, 0, [CORPORATE_23]),
            (CORPORATE_RATE, 0.04, 0, [CORPORATE_23, CORPORATE_28]),
            (CORPORATE_RATE, 0.07, 0, [CORPORATE_28]),
            (CORPORATE_RATE, 0.14, 0, [CORPORATE_28]),
            (CORPORATE_RATE, -0.01, 0, [CORPORATE_15]),
            (CORPORATE_RATE, -0.06, 0, [CORPORATE_15]),
            (CORPORATE_RATE, -0.21, 0, [CORPORATE_15]),
            (CORPORATE_RATE, 0.0, 0, []),
            (None, 0.02, 0, []),
        ],
    )
    def test_the_nearest_on_either_side(self, kind, rate_change, level, expected):
        assert [s.policy_id for s in closest_scores(kind, rate_change, level)] == expected

    def test_a_score_past_the_last_level_is_within_the_limit(self):
        """Treasury's 39.6 percent proposal once stood for every income above
        $203,000, $10 million included."""
        for kind in (ORDINARY_RATES, ALL_INCOME, CAPITAL_GAINS):
            for level in range(0, 2_000_000, 12_500):
                listed = closest_scores(kind, 0.02, level)
                if len(listed) == 1:
                    low, high = sorted((listed[0].starts, float(level)))
                    assert high == low or high <= low * MAX_INCOME_LEVEL_FACTOR * 1.0001

    @pytest.mark.parametrize("level", [0, 100_000, 400_000, 1_000_000])
    def test_a_rate_level_is_never_listed_as_a_check(self, level):
        """What a rate level raises depends on the law it was scored against."""
        for kind in (ORDINARY_RATES, ALL_INCOME):
            listed = {score.policy_id for score in closest_scores(kind, 0.026, level)}
            assert "biden_high_income_tax" not in listed

    def test_a_rate_level_nearby_is_reported_with_its_reason(self):
        (nearby,) = rate_level_scores_nearby(ORDINARY_RATES, 0.026, 400_000)
        assert nearby["policy_id"] == "biden_high_income_tax"
        assert nearby["published_ten_year_billions"] == -245.9
        # The two top rates are read from CBO's schedule, not typed.
        assert (
            f"39.6% in {APP_DEFAULT_START_YEAR}, where today's has 37.0%"
            in nearby["why_not_comparable"]
        )
        assert rate_level_scores_nearby(ORDINARY_RATES, 0.026, 0) == []
        assert rate_level_scores_nearby(ORDINARY_RATES, -0.026, 400_000) == []
        assert rate_level_scores_nearby(CORPORATE_RATE, 0.026, 400_000) == []


# ---------------------------------------------------------------------------
# A published score on the size of the question
# ---------------------------------------------------------------------------


def _two_level_designs():
    return [
        case.score
        for case in BLIND_CASES
        if case.score.policy_type == "income_tax" and case.score.income_threshold
    ]


class TestPuttingAScoreInProportion:
    def test_by_points_and_with_its_sign_turned(self):
        two_points = SCORES[CORPORATE_23]
        assert in_proportion(two_points, 0.04) == pytest.approx(-619.6)
        assert in_proportion(two_points, 0.01) == pytest.approx(-154.9)
        assert in_proportion(SCORES[CORPORATE_15], -0.03) == pytest.approx(552.3)
        assert in_proportion(SCORES[PAYROLL], -0.02) == pytest.approx(2732.6)

    def test_only_up_to_the_limit(self):
        two_points = SCORES[GAINS]
        assert in_proportion(two_points, 0.02 * MAX_SCALING) == pytest.approx(-129.0 * MAX_SCALING)
        assert in_proportion(two_points, 0.02 * MAX_SCALING + 0.001) is None
        assert in_proportion(two_points, -0.02 * MAX_SCALING - 0.001) is None

    def test_the_limit_is_where_the_calculators_own_response_puts_it(self, tools):
        """Scaling by points overstates what a larger change raises: by about a
        quarter at the limit, and by nine tenths at twice the limit."""
        raised = {
            points: ask(tools, "capital_gains_tax", rate_change=points)[
                "raw_engine_estimate_billions"
            ]
            for points in (0.02, 0.02 * MAX_SCALING, 0.04 * MAX_SCALING)
        }
        at_the_limit = MAX_SCALING / (raised[0.02 * MAX_SCALING] / raised[0.02])
        at_twice = 2 * MAX_SCALING / (raised[0.04 * MAX_SCALING] / raised[0.02])
        assert 1.0 < at_the_limit < 1.3
        assert at_twice > 1.75

    @pytest.mark.parametrize("design", _two_level_designs(), ids=lambda score: score.policy_id)
    def test_about_the_same_income_means_about_the_same_score(self, design):
        """CBO states a level for single filers and one for couples, and a
        question names one. In the calculator, the single level that raises as
        much as CBO's two lies within SAME_LEVEL_FACTOR of their average."""
        scorer = FiscalPolicyScorer(start_year=2027)

        def ten_years(policy) -> float:
            return abs(float(scorer.score_policy(policy, dynamic=False).total_10_year_cost))

        def one_level(level: float) -> float:
            return ten_years(
                TaxPolicy(
                    name="One level",
                    description="One level for every filer",
                    policy_type=PolicyType.INCOME_TAX,
                    rate_change=design.rate_change,
                    affected_income_threshold=level,
                    ordinary_income_base=not design.agi_inclusive_base,
                    start_year=2027,
                    duration_years=10,
                )
            )

        average = SCORES[design.policy_id].starts
        own = ten_years(create_policy_from_score(design))
        assert one_level(average / SAME_LEVEL_FACTOR) >= own >= one_level(average * SAME_LEVEL_FACTOR)

    @pytest.mark.parametrize(
        ("policy_type", "rate_change", "level", "says"),
        [
            ("income_tax", 0.02, 0.0, "This is the same change, scored over other years."),
            ("income_tax", 0.05, 0.0, "Published for 2 points and put in proportion to 5 points."),
            (
                "income_tax",
                -0.02,
                0.0,
                "Published for 2 points the other way, so its sign is turned.",
            ),
            ("income_tax", 0.02, 400_000.0, "It starts at about the same income as this change."),
            (
                "income_tax",
                0.02,
                600_000.0,
                "It starts at a lower income than this change, so it moves the deficit further.",
            ),
            (
                "income_tax",
                0.02,
                100_000.0,
                "It starts at a higher income than this change, so it moves the deficit less.",
            ),
            (
                "capital_gains_tax",
                0.10,
                0.0,
                "It is not put in proportion to 10 points, because people sell less as the "
                "rate rises, so revenue grows more slowly than the rate.",
            ),
        ],
    )
    def test_each_score_says_what_sets_it_apart(self, policy_type, rate_change, level, says):
        gate = build_capability_gate(
            policy_type=policy_type,
            rate_change=rate_change,
            income_threshold=level,
            engine_estimate_billions=-400.0 if rate_change > 0 else 400.0,
        )
        assert says in gate["closest_published_scores"][0]["how_it_compares"]


# ---------------------------------------------------------------------------
# Which figure leads
# ---------------------------------------------------------------------------


class TestWhichFigureLeads:
    def test_the_calculators_figure_with_a_score_beside_it(self):
        gate = build_capability_gate(
            policy_type="income_tax",
            rate_change=0.02,
            income_threshold=400_000.0,
            engine_estimate_billions=-321.6,
        )
        assert gate["estimate_basis"] == "calculator_with_published_check"
        assert gate["headline_estimate_billions"] == -321.6
        (beside,) = gate["closest_published_scores"]
        assert beside["published_ten_year_billions"] == -353.3
        assert beside["applies_to"] == (
            "income above $262,800 for single filers and $525,600 for couples (2027 amounts)"
        )
        assert "do not work out a percentage gap" in gate["capability_note"]
        assert "capability_warning" not in gate

    def test_the_calculators_figure_alone(self):
        gate = build_capability_gate(
            policy_type="income_tax",
            rate_change=0.02,
            income_threshold=1_000_000.0,
            engine_estimate_billions=-179.6,
        )
        assert gate["estimate_basis"] == "calculator_only"
        assert gate["headline_estimate_billions"] == -179.6
        assert gate["closest_published_scores"] == []
        assert "do not say that nobody has scored it" in gate["capability_note"]

    @pytest.mark.parametrize("wrong", [-4_100.0, 619.6, -100.0, 0.0])
    def test_a_figure_far_from_every_score_does_not_lead(self, wrong):
        """The old answer for 4 more points on the corporate rate was $4,100
        billion, priced on individual incomes."""
        gate = build_capability_gate(
            policy_type="corporate_tax",
            rate_change=0.04,
            income_threshold=0.0,
            engine_estimate_billions=wrong,
        )
        assert gate["estimate_basis"] == "published_score"
        assert gate["headline_estimate_billions"] == pytest.approx(-619.6)
        assert "Do not quote it" in gate["capability_warning"]

    def test_nothing_stands_beside_a_change_that_ends_early(self):
        """The scores are all for changes that stay in force for ten years."""
        gate = build_capability_gate(
            policy_type="income_tax",
            rate_change=0.02,
            income_threshold=400_000.0,
            engine_estimate_billions=-90.0,
            stays_in_force=False,
        )
        assert gate["estimate_basis"] == "calculator_only"
        assert gate["headline_estimate_billions"] == -90.0
        assert gate["closest_published_scores"] == []
        assert "published_scores_not_comparable" not in gate
        assert "none is set beside one that ends sooner" in gate["capability_note"]

    def test_the_calculator_leads_across_a_wide_range_of_questions(self, tools):
        """The guard is for something broken, so it must stay quiet here."""
        levels = (0, 20_000, 60_000, 200_000, 400_000, 800_000)
        questions = [
            ("income_tax", rate, level, ordinary)
            for rate in (-0.05, -0.01, 0.01, 0.02, 0.05)
            for level in levels
            for ordinary in (True, False)
        ]
        questions += [
            ("capital_gains_tax", rate, level, True)
            for rate in (0.02, 0.05, 0.10)
            for level in (0, 100_000, 400_000, 1_000_000)
        ]
        questions += [("payroll_tax", rate, 0, True) for rate in (-0.02, 0.01, 0.02, 0.05)]
        questions += [
            ("corporate_tax", rate, 0, True)
            for rate in (-0.21, -0.06, -0.03, -0.01, 0.01, 0.02, 0.04, 0.07, 0.14, 0.31)
        ]
        for policy_type, rate_change, level, ordinary in questions:
            answer = ask(
                tools,
                policy_type,
                rate_change=rate_change,
                affected_income_threshold=level,
                ordinary_income_base=ordinary,
            )
            question = (policy_type, rate_change, level, ordinary)
            assert "error" not in answer, (question, answer)
            assert "capability_warning" not in answer, (question, answer["capability_warning"])
            assert answer["headline_estimate_billions"] == pytest.approx(
                answer["raw_engine_estimate_billions"], abs=0.051
            )


# ---------------------------------------------------------------------------
# What the tool returns
# ---------------------------------------------------------------------------


class TestTheTool:
    def test_every_score_carries_the_gate(self, tools):
        answer = ask(tools, "income_tax", rate_change=0.02, affected_income_threshold=400_000)
        for key in (
            "estimate_basis",
            "headline_estimate_billions",
            "closest_published_scores",
            "capability_note",
            "raw_engine_estimate_billions",
        ):
            assert key in answer, f"missing gate key {key!r}"
        assert answer["ten_year_deficit_impact_billions"] == answer["headline_estimate_billions"]

    def test_a_25_percent_corporate_rate_is_within_2x_of_the_published_scores(self, tools):
        """The redesign plan's own case (section 9.3)."""
        answer = ask(tools, "corporate_tax", rate_change=0.04)
        beside = [s["scaled_to_this_change_billions"] for s in answer["closest_published_scores"]]
        assert beside == [-619.6, -805.7]
        for published in beside:
            ratio = answer["headline_estimate_billions"] / published
            assert 1 / DIVERGENCE_LIMIT <= ratio <= DIVERGENCE_LIMIT

    @pytest.mark.parametrize(
        ("preset_id", "arguments"),
        [
            ("corporate-15pct", {"policy_type": "corporate_tax", "rate_change": -0.06}),
            ("corporate-28pct", {"policy_type": "corporate_tax", "rate_change": 0.07}),
            ("across-the-board-rate-cut-5pp", {"policy_type": "income_tax", "rate_change": -0.05}),
            (
                "middle-class-rate-cut-2pp",
                {
                    "policy_type": "income_tax",
                    "rate_change": -0.02,
                    "affected_income_threshold": 50_000,
                },
            ),
            (
                "top-rate-39-6",
                {
                    "policy_type": "income_tax",
                    "rate_change": 0.026,
                    "affected_income_threshold": 400_000,
                },
            ),
            (
                "medicare-surcharge-2pp",
                {
                    "policy_type": "income_tax",
                    "rate_change": 0.02,
                    "affected_income_threshold": 400_000,
                    "ordinary_income_base": False,
                },
            ),
        ],
    )
    def test_the_answer_is_the_figure_on_the_sites_own_page(
        self, tools, scorer, preset_id, arguments
    ):
        """Six points off the corporate rate came back as $141 billion where the
        site's page for the same proposal has $874 billion."""
        policy, _ = api._build_preset_policy(label_for_preset_id(preset_id))
        page = float(scorer.score_policy(policy, dynamic=False).total_10_year_cost)
        assert ask(tools, **arguments)["headline_estimate_billions"] == pytest.approx(
            page, abs=0.051
        )

    @pytest.mark.parametrize(
        ("policy_type", "rate_change", "level"),
        [("capital_gains_tax", 0.02, 0.0), ("capital_gains_tax", 0.05, 400_000.0)],
    )
    def test_gains_are_priced_as_the_api_prices_them(
        self, tools, scorer, policy_type, rate_change, level
    ):
        """Two more points on gains was priced on ordinary income, at $2,911
        billion. The whole tax on gains raises less than that."""
        request = api.ScorePolicyRequest(
            name="Gains",
            policy_type=policy_type,
            rate_change=rate_change,
            income_threshold=level,
        )
        policy = api._build_custom_policy(request, PolicyType(policy_type))
        expected = float(scorer.score_policy(policy, dynamic=False).total_10_year_cost)
        answer = ask(
            tools, policy_type, rate_change=rate_change, affected_income_threshold=level
        )
        assert answer["raw_engine_estimate_billions"] == pytest.approx(expected)
        assert "capital-gains module" in answer["scoring_path"]

    @pytest.mark.parametrize("rate_change", [0.02, -0.01])
    def test_a_payroll_tax_is_priced_on_all_earnings(self, tools, scorer, rate_change):
        policy = create_new_payroll_tax(rate_change, start_year=APP_DEFAULT_START_YEAR)
        expected = float(scorer.score_policy(policy, dynamic=False).total_10_year_cost)
        answer = ask(tools, "payroll_tax", rate_change=rate_change)
        assert answer["raw_engine_estimate_billions"] == pytest.approx(expected)
        assert [s["policy_id"] for s in answer["closest_published_scores"]] == [PAYROLL]

    @pytest.mark.parametrize(
        ("arguments", "says"),
        [
            ({"policy_type": "estate_tax", "rate_change": 0.05}, "cannot score a change to the estate tax"),
            ({"policy_type": "trade_tariff", "rate_change": 0.1}, "trade_tariff"),
            ({"policy_type": "income_tax"}, "Give rate_change"),
            ({"policy_type": "income_tax", "rate_change": 2}, "200 points"),
            (
                {
                    "policy_type": "income_tax",
                    "rate_change": 0.02,
                    "affected_income_threshold": -5,
                },
                "cannot be negative",
            ),
            (
                {
                    "policy_type": "corporate_tax",
                    "rate_change": 0.02,
                    "affected_income_threshold": 400_000,
                },
                "it has no income threshold",
            ),
            ({"policy_type": "corporate_tax", "rate_change": -0.25}, "cannot fall by 25 points"),
            (
                {
                    "policy_type": "payroll_tax",
                    "rate_change": 0.02,
                    "affected_income_threshold": 250_000,
                },
                "cannot start one at an earnings level",
            ),
            ({"policy_type": "capital_gains_tax", "rate_change": -0.02}, "already 0%"),
            ({"policy_type": "mandatory_spending"}, "Give spending_change_billions"),
        ],
    )
    def test_a_question_it_cannot_price_is_declined_with_the_reason(self, tools, arguments, says):
        """Five more points on the estate tax above $3.5 million was priced on
        individual incomes, at $522 billion."""
        answer = ask(tools, **arguments)
        assert says in answer["error"], answer
        assert "headline_estimate_billions" not in answer

    def test_a_declined_question_names_proposals_that_search_finds(self, tools):
        for policy_type, level in (("estate_tax", 0), ("payroll_tax", 250_000)):
            error = ask(
                tools, policy_type, rate_change=0.02, affected_income_threshold=level
            )["error"]
            names = error.partition("finds them: ")[2].rstrip(".").split("; ")
            assert names
            for name in (quoted.strip("'") for quoted in names):
                found = tools.dispatch("search_knowledge", {"query": name})["hits"][0]
                assert found["title"].startswith(name), found["title"]

    def test_an_income_level_is_explained(self, tools):
        note = ask(tools, "income_tax", rate_change=0.02, affected_income_threshold=400_000)[
            "income_level_note"
        ]
        assert f"in {max(IRSSOIData().get_data_years_available())} dollars" in note
        assert "income_level_note" not in ask(tools, "income_tax", rate_change=0.02)

    def test_a_high_income_question_leads_with_the_calculator(self, tools):
        """2.6 points above $400,000 under today's law is not Treasury's 2024
        proposal, so Treasury's figure is listed with the reason they differ."""
        tools.reset_provenance()
        answer = ask(tools, "income_tax", rate_change=0.026, affected_income_threshold=400_000)
        assert answer["headline_estimate_billions"] == pytest.approx(
            answer["raw_engine_estimate_billions"], abs=0.051
        )
        (treasury,) = answer["published_scores_not_comparable"]
        assert treasury["published_ten_year_billions"] == -245.9
        # An answer may cite Treasury's figure, so its source is on record.
        assert any(
            record["publisher"] == "U.S. Treasury" for record in tools.provenance[-1]["sources"]
        )

    @pytest.mark.parametrize("ordinary", [True, False])
    def test_the_stated_gap_between_the_two_bases_is_the_models_own(self, tools, ordinary):
        """At $400,000 a surtax on all income reaches about half as much income again as
        an ordinary-rate change does. A few points raise slightly more on all income,
        and ten points about an eighth less."""

        def raised(rate: float, base: bool) -> dict:
            return ask(
                tools,
                "income_tax",
                rate_change=rate,
                affected_income_threshold=400_000,
                ordinary_income_base=base,
            )

        reached = {}
        for base in (True, False):
            policy = TaxPolicy(
                name="2 points",
                description="2 points above $400,000",
                policy_type=PolicyType.INCOME_TAX,
                rate_change=0.02,
                affected_income_threshold=400_000,
                ordinary_income_base=base,
                start_year=2026,
            )
            scored = FiscalPolicyScorer(start_year=2026).score_policy(policy)
            reached[base] = float(scored.static_revenue_effect.sum())
        assert reached[False] / reached[True] == pytest.approx(1.48, abs=0.03)

        figure = "raw_engine_estimate_billions"
        answers = {base: raised(0.02, base) for base in (True, False)}
        assert answers[False][figure] / answers[True][figure] == pytest.approx(1.04, abs=0.02)
        assert raised(0.10, False)[figure] / raised(0.10, True)[figure] == pytest.approx(0.88, abs=0.03)
        note = answers[ordinary]["income_base_note"]
        assert ("about half as much income again" if ordinary else "roughly two thirds") in note
        assert ("only slightly more than here" if ordinary else "only slightly less") in note

    def test_a_short_change_has_no_published_score_beside_it(self, tools):
        answer = ask(tools, "income_tax", rate_change=0.02, duration_years=3)
        assert answer["closest_published_scores"] == []
        assert answer["estimate_basis"] == "calculator_only"

    def test_the_published_scores_can_be_cited(self, tools):
        tools.reset_provenance()
        ask(tools, "corporate_tax", rate_change=0.04)
        sources = tools.provenance[-1]["sources"]
        urls = {record["url"] for record in sources}
        assert {SCORES[CORPORATE_23].source_url, SCORES[CORPORATE_28].source_url} <= urls
        assert all(record["publisher"] for record in sources if record["url"])
