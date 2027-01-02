from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from fiscal_model.cbo_income_detail import income_per_return_growth
from fiscal_model.edition import current_edition
from fiscal_model.models.comparison import (
    PWBMScoringModel,
    TPCMicrosimModel,
    UnsupportedModelPolicyError,
    build_default_comparison_models,
    compare_policy_models,
)
from fiscal_model.policies import PolicyType, TaxPolicy
from fiscal_model.scoring import FiscalPolicyScorer


def _pilot_policy(rate_change: float = 0.02) -> TaxPolicy:
    return TaxPolicy(
        name="Pilot Top Rate",
        description="Pilot comparison policy",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=rate_change,
        affected_income_threshold=500_000,
        duration_years=3,
        phase_in_years=1,
        taxable_income_elasticity=0.25,
        data_year=2022,
    )


def test_tpc_microsim_model_scores_supported_policy():
    population = pd.DataFrame(
        [
            {
                "id": 1,
                "weight": 1.0,
                "wages": 1_000_000,
                "interest_income": 0.0,
                "dividend_income": 0.0,
                "capital_gains": 0.0,
                "social_security": 0.0,
                "unemployment": 0.0,
                "children": 0,
                "married": 0,
                "age_head": 45,
                "agi": 1_000_000,
            },
            {
                "id": 2,
                "weight": 1.0,
                "wages": 40_000,
                "interest_income": 0.0,
                "dividend_income": 0.0,
                "capital_gains": 0.0,
                "social_security": 0.0,
                "unemployment": 0.0,
                "children": 1,
                "married": 1,
                "age_head": 39,
                "agi": 40_000,
            },
        ]
    )
    model = TPCMicrosimModel(population=population)

    result = model.score(_pilot_policy())

    assert result.model_name == "TPC-Microsim Pilot"
    assert len(result.annual_effects) == 3
    assert result.ten_year_cost < 0
    assert result.distributional is not None
    assert result.metadata["annualization_assumption"] == "flat_by_year"
    assert result.metadata["reforms"]["income_rate_change"] == pytest.approx(0.02)
    # A typed threshold is in the dollars of 2023 and rises with incomes, as in the score.
    threshold = 500_000 * income_per_return_growth(current_edition(), 2023, 2025)
    assert 550_000 < threshold < 590_000
    assert result.metadata["reforms"]["income_rate_change_threshold"] == pytest.approx(threshold)
    assert result.metadata["notes"] == [
        "The rate change applies to ordinary taxable income above about "
        f"${round(threshold, -3):,.0f} in 2025."
    ]


def test_tpc_microsim_model_can_apply_top_tail_augmentation():
    population = pd.DataFrame(
        [
            {
                "id": 1,
                "weight": 1.0,
                "wages": 1_000_000,
                "interest_income": 0.0,
                "dividend_income": 0.0,
                "capital_gains": 0.0,
                "social_security": 0.0,
                "unemployment": 0.0,
                "children": 0,
                "married": 0,
                "age_head": 45,
                "agi": 1_000_000,
            }
        ]
    )

    def fake_augmenter(frame, *, year):
        augmented = pd.concat(
            [
                frame,
                pd.DataFrame(
                    [
                        {
                            "id": 2,
                            "weight": 10.0,
                            "wages": 5_000_000,
                            "interest_income": 0.0,
                            "dividend_income": 0.0,
                            "capital_gains": 0.0,
                            "social_security": 0.0,
                            "unemployment": 0.0,
                            "children": 0,
                            "married": 1,
                            "age_head": 55,
                            "agi": 5_000_000,
                        }
                    ]
                ),
            ],
            ignore_index=True,
        )
        return augmented, SimpleNamespace(year=year, synthetic_records=1)

    baseline_model = TPCMicrosimModel(population=population)
    augmented_model = TPCMicrosimModel(
        population=population,
        augment_top_tail_enabled=True,
        augmentation_year=2023,
        top_tail_augmenter=fake_augmenter,
    )

    baseline_result = baseline_model.score(_pilot_policy())
    augmented_result = augmented_model.score(_pilot_policy())

    assert augmented_result.ten_year_cost < baseline_result.ten_year_cost
    assert augmented_result.metadata["augmentation"] == {
        "year": 2023,
        "synthetic_records": 1,
    }
    assert any("top-tail augmentation" in note for note in augmented_result.metadata["notes"])


def test_tpc_microsim_model_rejects_unsupported_policy():
    population = pd.DataFrame(
        [
            {
                "id": 1,
                "weight": 1.0,
                "wages": 50_000,
                "children": 0,
                "married": 0,
                "age_head": 35,
                "agi": 50_000,
            }
        ]
    )
    model = TPCMicrosimModel(population=population)

    with pytest.raises(UnsupportedModelPolicyError):
        model.score(_pilot_policy(rate_change=0.0))


def test_pwbm_scoring_model_combines_static_and_macro_paths():
    received = []

    class DummyMacroModel:
        name = "Dummy PWBM"

        def run(self, scenario):
            received.append(scenario)
            return SimpleNamespace(
                revenue_feedback_billions=np.full(10, 1.0),
                interest_cost_billions=np.full(10, 0.25),
                confidence_label="wide uncertainty band",
                olg_overrides={"tau_k": 0.31},
            )

    model = PWBMScoringModel(
        FiscalPolicyScorer,
        macro_model=DummyMacroModel(),
        use_real_data=False,
    )
    policy = _pilot_policy()
    score = FiscalPolicyScorer(start_year=policy.start_year, use_real_data=False).score_policy(
        policy
    )

    result = model.score(policy)

    np.testing.assert_allclose(received[0].receipts_change, -score.final_deficit_effect)
    np.testing.assert_allclose(result.annual_effects, score.final_deficit_effect - 1.0 + 0.25)
    assert result.ten_year_cost == pytest.approx(score.total_10_year_cost - 7.5)
    assert result.metadata["macro_model"] == "Dummy PWBM"
    assert result.metadata["olg_overrides"] == {"tau_k": 0.31}
    assert "confidence_label" in result.metadata


def test_default_comparison_models_exclude_experimental_pwbm():
    default_models = build_default_comparison_models(lambda **kwargs: None)
    opt_in_models = build_default_comparison_models(
        lambda **kwargs: None,
        include_experimental_pwbm=True,
    )

    assert [model.name for model in default_models] == ["CBO-Style", "TPC-Microsim Pilot"]
    assert default_models[1]._augment_top_tail_enabled is True
    assert [model.name for model in opt_in_models] == [
        "CBO-Style",
        "TPC-Microsim Pilot",
        "PWBM-OLG Pilot",
    ]


def test_compare_policy_models_collects_errors_when_requested():
    class GoodModel:
        name = "Good"

        def score(self, policy):
            return SimpleNamespace(
                model_name="Good",
                policy_name=policy.name,
                ten_year_cost=1.0,
                annual_effects=[1.0],
                uncertainty_range=None,
                distributional=None,
                metadata={"methodology": "good"},
            )

    class BadModel:
        name = "Bad"

        def score(self, policy):
            del policy
            raise UnsupportedModelPolicyError("not supported")

    bundle = compare_policy_models(_pilot_policy(), [GoodModel(), BadModel()], continue_on_error=True)

    assert len(bundle.results) == 1
    assert bundle.errors == {"Bad": "not supported"}
    assert bundle.to_dataframe().iloc[0]["Model"] == "Good"


def test_cbo_style_model_aligns_scorer_window_to_policy_start_year():
    created_start_years = []

    class WindowScorer:
        def __init__(self, start_year=2025, use_real_data=False):
            del use_real_data
            created_start_years.append(start_year)
            self.start_year = start_year

        def score_policy(self, policy, dynamic=False):
            del dynamic
            horizon = int(policy.duration_years)
            return SimpleNamespace(
                final_deficit_effect=np.array([100.0] * horizon),
                baseline=SimpleNamespace(
                    years=np.arange(self.start_year, self.start_year + horizon)
                ),
            )

    from fiscal_model.models.base import CBOStyleModel

    model = CBOStyleModel(WindowScorer, use_real_data=False)
    policy = _pilot_policy()
    policy.start_year = 2026
    policy.duration_years = 10

    result = model.score(policy)

    assert created_start_years == [2026]
    assert result.ten_year_cost == pytest.approx(1000.0)

    # Same start year reuses the cached scorer.
    model.score(policy)
    assert created_start_years == [2026]


def test_cbo_style_model_tcja_ten_year_cost_matches_aligned_scorer():
    """Regression: TCJA extension starts in 2026; a scorer left on the default
    2025-2034 window silently drops 2035 and reports a nine-year sum as the
    "10-Year Cost" (the cross-tab discrepancy flagged in review)."""
    from fiscal_model import FiscalPolicyScorer, create_tcja_extension
    from fiscal_model.models.base import CBOStyleModel

    policy = create_tcja_extension(extend_all=True, keep_salt_cap=True)
    aligned_scorer = FiscalPolicyScorer(
        start_year=policy.start_year, use_real_data=False
    )
    expected = float(aligned_scorer.score_policy(policy, dynamic=False).final_deficit_effect.sum())

    model = CBOStyleModel(FiscalPolicyScorer, use_real_data=False)
    result = model.score(policy)

    assert result.ten_year_cost == pytest.approx(expected)
    # All ten window years carry effect once aligned — no truncated final year.
    annual = np.asarray(result.annual_effects, dtype=float)
    assert len(annual) == 10
    assert (annual != 0).all()


def test_compare_policy_models_labels_capability_skips_apart_from_failures():
    from fiscal_model.models.comparison import UnsupportedModelPolicyError

    class _Unsupported:
        name = "Skip"

        def score(self, policy):
            raise UnsupportedModelPolicyError("not representable here")

    class _Broken:
        name = "Broken"

        def score(self, policy):
            raise RuntimeError("boom")

    bundle = compare_policy_models(
        SimpleNamespace(name="p"), [_Unsupported(), _Broken()], continue_on_error=True
    )

    assert bundle.errors == {"Skip": "not representable here", "Broken": "boom"}
    assert bundle.error_kinds == {"Skip": "not_representable", "Broken": "error"}
    assert bundle.to_dict()["error_kinds"] == bundle.error_kinds


def _population_without_itemized_columns() -> pd.DataFrame:
    # The shipped CPS file has no ``itemized_deductions`` /
    # ``state_and_local_taxes`` columns, so the microsim's SALT cap has
    # nothing to bite on.
    return pd.DataFrame(
        [
            {
                "id": 1, "weight": 1.0, "wages": 400_000, "interest_income": 0.0,
                "dividend_income": 0.0, "capital_gains": 0.0, "social_security": 0.0,
                "unemployment": 0.0, "children": 0, "married": 1, "age_head": 50,
                "agi": 400_000,
            }
        ]
    )


def test_tpc_refuses_a_salt_reform_its_microdata_cannot_see():
    """Repeal SALT Cap scored exactly $0.0B on TPC: a fake score, not a skip.

    CBO-Style priced the same preset at +$740.3B, so the tab reported a
    ~100% "disagreement" that was really the microdata lacking the lever.
    """
    from fiscal_model.models.comparison import UnsupportedModelPolicyError
    from fiscal_model.tax_expenditures import create_repeal_salt_cap

    model = TPCMicrosimModel(population=_population_without_itemized_columns())

    with pytest.raises(UnsupportedModelPolicyError, match="does not record state and local taxes"):
        model.score(create_repeal_salt_cap())


def test_the_pilot_names_what_its_data_lacks_for_the_mortgage_deduction():
    """The law it compares with has a cap on state and local taxes too, which is not the reason."""
    from fiscal_model.models.comparison import UnsupportedModelPolicyError
    from fiscal_model.tax_expenditures import create_eliminate_mortgage_deduction

    model = TPCMicrosimModel(population=_population_without_itemized_columns())

    with pytest.raises(UnsupportedModelPolicyError, match="does not record mortgage interest"):
        model.score(create_eliminate_mortgage_deduction())


def _investor() -> pd.DataFrame:
    population = _population_without_itemized_columns()
    return population.assign(wages=1_500_000, capital_gains=1_500_000, agi=3_000_000)


@pytest.mark.parametrize(
    ("ordinary_only", "taxed", "words"),
    [
        (True, 1_500_000, "ordinary taxable income above about ${:,.0f} in 2025."),
        (False, 3_000_000, "including capital gains and dividends, above about ${:,.0f} in 2025."),
    ],
)
def test_tpc_adds_a_rate_to_the_income_the_score_uses(ordinary_only, taxed, words):
    """The three surtax pages scored a rise on gains here as if gains were exempt."""
    policy = TaxPolicy(
        name="+5pp above $1M",
        description="",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.05,
        affected_income_threshold=1_000_000,
        ordinary_income_base=ordinary_only,
        duration_years=1,
    )

    result = TPCMicrosimModel(population=_investor()).score(policy)

    threshold = 1_000_000 * income_per_return_growth(current_edition(), 2023, 2025)
    deduction = -result.ten_year_cost * 1e9 / 0.05 - (taxed - threshold)
    assert -40_000 < deduction < -25_000  # one married couple's standard deduction
    said = words.format(round(threshold, -3))
    assert any(said in note for note in result.metadata["notes"])


def test_tpc_runs_a_credit_from_the_law_its_score_starts_from():
    from fiscal_model.credits import create_biden_ctc_2021

    population = _population_without_itemized_columns().assign(
        wages=90_000, agi=90_000, children=2
    )
    policy = create_biden_ctc_2021()
    policy.start_year = 2026
    policy.duration_years = 1

    result = TPCMicrosimModel(population=population).score(policy)

    assert result.metadata["starting_law"]["ctc_amount"] == 1_000
    # Two children, each worth at least $2,000 more than the $1,000 credit.
    assert result.ten_year_cost * 1e9 >= 4_000
    assert any("$1,000 per child" in note for note in result.metadata["notes"])


def test_a_credit_page_says_which_families_are_in_the_survey():
    """Two credits are scored on the survey's families already. S. 4042 is only in part."""
    import api
    from fiscal_model import preset_ids

    pilot = TPCMicrosimModel()

    def notes(preset_id: str) -> str:
        policy, _ = api._build_preset_policy(preset_ids.resolve_preset(preset_id))
        return " ".join(pilot.score(policy).metadata["notes"])

    for preset_id in ("eitc-childless-expansion", "ctc-expansion-2021"):
        with pytest.raises(UnsupportedModelPolicyError, match="this would be the score again"):
            notes(preset_id)
    for preset_id in ("ctc-extension", "keep-your-pay-act"):
        assert "Families that file no return are in it too." in notes(preset_id)
    assert "The headline uses" not in notes("ctc-extension")
    bill = notes("keep-your-pay-act")
    assert "The headline uses this survey only for the two credits." in bill
    # Only the "Who pays" table is scaled to tax returns. This model is not.
    assert "scale" not in bill
    assert "adjusted to match the IRS's counts of returns and income for 2023" in notes(
        "top-rate-39-6"
    )


def test_tpc_notes_describe_a_threshold_zero_rate_change_as_every_bracket():
    """A threshold-0 rate change maps to the every-bracket adder, not the top rate."""
    population = _population_without_itemized_columns()
    policy = TaxPolicy(
        name="+1pp all brackets",
        description="+1pp on every ordinary bracket",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.01,
        affected_income_threshold=0,
        duration_years=3,
    )

    result = TPCMicrosimModel(population=population).score(policy)

    notes = " ".join(result.metadata["notes"])
    assert result.metadata["reforms"]["income_rate_change_threshold"] == 0.0
    assert "top-rate" not in notes
    assert notes == "The rate change applies to all ordinary taxable income."
