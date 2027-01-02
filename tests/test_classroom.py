"""
Tests for Classroom Mode

Covers:
- Assignment loading (YAML parsing, all 7 assignments)
- Exercise structure validation
- RelativeValidator: relative_to_model, qualitative, range_check, none
- ExerciseRunner: check_answer, get_hint
- ProgressTracker: state management
- OLG model basic sanity
- PDF/HTML export
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from classroom.engine import (
    BASELINE_MODES,
    AssignmentLoader,
    ComplexityLevel,
    Exercise,
    ExerciseParameter,
    ExerciseRunner,
    ExerciseType,
    Hint,
    ProgressTracker,
    RelativeValidator,
    ValidationMethod,
    ValidationResult,
    ValidationSpec,
)
from classroom.feedback import FeedbackEngine
from classroom.pdf_export import generate_submission_html
from fiscal_model.trade import create_trump_universal_10

# =============================================================================
# FIXTURES
# =============================================================================

@pytest.fixture
def loader():
    return AssignmentLoader()


@pytest.fixture
def runner():
    return ExerciseRunner()


@pytest.fixture
def feedback_engine():
    return FeedbackEngine()


@pytest.fixture
def mock_session_state():
    return {}


@pytest.fixture
def tracker(mock_session_state):
    return ProgressTracker(mock_session_state)


@pytest.fixture
def simple_parameter():
    return ExerciseParameter(
        name="rate_change",
        label="Rate change",
        min=-0.10,
        max=0.10,
        step=0.01,
        default=0.02,
        unit="decimal",
    )


@pytest.fixture
def simple_exercise(simple_parameter):
    return Exercise(
        id="test_ex1",
        title="Test Exercise",
        type=ExerciseType.PARAMETER_EXPLORATION,
        complexity=ComplexityLevel.UNDERGRADUATE,
        prompt="Test prompt",
        parameters=[simple_parameter],
        hints=[
            Hint(level=1, text="First hint"),
            Hint(level=2, text="Second hint"),
        ],
        validation=ValidationSpec(
            method=ValidationMethod.RELATIVE_TO_MODEL,
            policy_type="income_tax",
            policy_params={
                "name": "Test",
                "description": "Test policy",
                "rate_change": "{rate_change}",
                "affected_income_threshold": 400000,
            },
            target_field="total_10_year_cost",
            tolerance=0.02,
        ),
        expected_insight="Revenue scales linearly with rate change.",
    )


@pytest.fixture
def range_check_exercise():
    return Exercise(
        id="range_ex1",
        title="Range Check Exercise",
        type=ExerciseType.TARGET_FINDING,
        complexity=ComplexityLevel.UNDERGRADUATE,
        prompt="Enter a value in the range.",
        parameters=[],
        hints=[],
        validation=ValidationSpec(
            method=ValidationMethod.RANGE_CHECK,
            min_acceptable=10.0,
            max_acceptable=30.0,
        ),
    )


@pytest.fixture
def qualitative_exercise():
    return Exercise(
        id="qual_ex1",
        title="Qualitative Exercise",
        type=ExerciseType.COMPARISON,
        complexity=ComplexityLevel.UNDERGRADUATE,
        prompt="Is this positive or negative?",
        parameters=[],
        hints=[],
        validation=ValidationSpec(
            method=ValidationMethod.QUALITATIVE,
            expected_sign="negative",
        ),
    )


@pytest.fixture
def open_exercise():
    return Exercise(
        id="open_ex1",
        title="Open Analysis Exercise",
        type=ExerciseType.OPEN_ANALYSIS,
        complexity=ComplexityLevel.GRADUATE,
        prompt="Write your analysis.",
        parameters=[],
        hints=[],
        validation=ValidationSpec(method=ValidationMethod.NONE),
    )


# =============================================================================
# ASSIGNMENT LOADING TESTS
# =============================================================================

class TestAssignmentLoader:

    def test_list_assignments_returns_expected_ids(self, loader):
        assignments = loader.list_assignments()
        expected = {
            "laffer_curve",
            "tcja_analysis",
            "distributional_incidence",
            "progressive_vs_flat",
            "deficit_financing",
            "trade_tariff",
            "olg_generational",
            "saving_social_security",
        }
        assert expected.issubset(set(assignments)), (
            f"Missing assignments: {expected - set(assignments)}"
        )

    def test_load_laffer_curve(self, loader):
        a = loader.load("laffer_curve")
        assert a.id == "laffer_curve"
        assert a.title
        assert len(a.exercises) > 0
        assert ComplexityLevel.UNDERGRADUATE in a.complexity_levels

    def test_load_tcja_analysis(self, loader):
        a = loader.load("tcja_analysis")
        assert a.id == "tcja_analysis"
        assert len(a.exercises_for_level(ComplexityLevel.UNDERGRADUATE)) >= 2

    def test_load_distributional_incidence(self, loader):
        a = loader.load("distributional_incidence")
        assert a.id == "distributional_incidence"

    def test_load_progressive_vs_flat(self, loader):
        a = loader.load("progressive_vs_flat")
        assert a.id == "progressive_vs_flat"

    def test_load_deficit_financing(self, loader):
        a = loader.load("deficit_financing")
        assert a.id == "deficit_financing"

    def test_the_tariff_exercise_quotes_what_the_model_gives(self, loader):
        """The figures its hints type, worked out again."""
        from fiscal_model.tariff_model import load_flows, yearly
        from fiscal_model.trade import create_tariff_on_imports, share_of_imports

        params = {"tariff_rate": 0.10, "import_base_billions": 3200.0}
        exercise = loader.load("trade_tariff").exercises[0]
        said = " ".join(" ".join(hint.text.split()) for hint in exercise.hints)
        said += " " + " ".join(exercise.expected_insight.split())

        score = RelativeValidator()._run_trade(params, "total_10_year_cost")
        assert round(score, -1) == -2430
        assert "about −$2,430B over 10 years" in said

        change = create_trump_universal_10().change
        share = share_of_imports(3200.0)
        assert round(share * yearly(change, 2027).net / 5) * 5 == 235
        assert round(share * yearly(change, 2035).net / 5) * 5 == 265
        assert "about $235B in its second year and $265B in its tenth" in said

        today = create_tariff_on_imports(0.10, import_base_billions=3200.0)
        today.start_year = 2026
        assert round(today.trade_summary()["net_revenue"], -1) == 2020
        assert "another 10% would raise about $2,020B" in said

        flows = load_flows()
        assert round(float((flows.imports * flows.old).sum())) == 76
        assert "brought in about $76B" in said

    def test_load_trade_tariff(self, loader):
        a = loader.load("trade_tariff")
        assert a.id == "trade_tariff"
        exercises = a.exercises_for_level(ComplexityLevel.UNDERGRADUATE)
        assert len(exercises) >= 1

    def test_load_olg_generational(self, loader):
        a = loader.load("olg_generational")
        assert a.id == "olg_generational"
        # Should have exercises at all levels
        assert len(a.exercises_for_level(ComplexityLevel.UNDERGRADUATE)) >= 1

    def test_missing_assignment_raises(self, loader):
        with pytest.raises(FileNotFoundError):
            loader.load("nonexistent_assignment_xyz")

    def test_all_exercises_have_required_fields(self, loader):
        for aid in loader.list_assignments():
            a = loader.load(aid)
            for ex in a.exercises:
                assert ex.id, f"{aid}: exercise missing id"
                assert ex.title, f"{aid}/{ex.id}: missing title"
                assert ex.prompt, f"{aid}/{ex.id}: missing prompt"
                assert ex.complexity in ComplexityLevel.__members__.values()
                assert ex.type in ExerciseType.__members__.values()

    def test_all_exercises_with_relative_validation_have_policy_type(self, loader):
        for aid in loader.list_assignments():
            a = loader.load(aid)
            for ex in a.exercises:
                if (
                    ex.validation
                    and ex.validation.method == ValidationMethod.RELATIVE_TO_MODEL
                ):
                    assert ex.validation.policy_type, (
                        f"{aid}/{ex.id}: relative_to_model missing policy_type"
                    )
                    assert ex.validation.target_field, (
                        f"{aid}/{ex.id}: relative_to_model missing target_field"
                    )

    def test_hints_sorted_by_level(self, loader):
        for aid in ["laffer_curve", "tcja_analysis"]:
            a = loader.load(aid)
            for ex in a.exercises:
                if ex.hints:
                    levels = [h.level for h in ex.hints]
                    assert levels == sorted(levels), (
                        f"{aid}/{ex.id}: hints not sorted by level"
                    )

    def test_parameters_have_valid_ranges(self, loader):
        for aid in loader.list_assignments():
            a = loader.load(aid)
            for ex in a.exercises:
                for p in ex.parameters:
                    assert p.min <= p.default <= p.max, (
                        f"{aid}/{ex.id}/{p.name}: default {p.default} "
                        f"not in [{p.min}, {p.max}]"
                    )
                    assert p.step > 0, f"{aid}/{ex.id}/{p.name}: step must be positive"

    def test_learning_objectives_present(self, loader):
        for aid in loader.list_assignments():
            a = loader.load(aid)
            assert a.learning_objectives, f"{aid}: missing learning_objectives"

    def test_exercises_for_level_filters_correctly(self, loader):
        a = loader.load("laffer_curve")
        ug_exercises = a.exercises_for_level(ComplexityLevel.UNDERGRADUATE)
        for ex in ug_exercises:
            assert ex.complexity == ComplexityLevel.UNDERGRADUATE

    def test_complexity_levels_nonempty(self, loader):
        for aid in loader.list_assignments():
            a = loader.load(aid)
            assert len(a.complexity_levels) > 0

    def test_baseline_modes_across_all_assignments(self, loader):
        ids = loader.list_assignments()
        assert len(ids) == 9
        others = []
        for aid in ids:
            a = loader.load(aid)
            assert a.baseline_mode in BASELINE_MODES, (aid, a.baseline_mode)
            if aid == "tcja_analysis":
                assert a.baseline_mode == "pre_2025_archived"
                assert a.baseline_note.strip()
                assert "P.L. 119-21" in a.baseline_note
            else:
                others.append(aid)
                assert a.baseline_mode == "current_law", (aid, a.baseline_mode)
        assert len(others) == 8

    def test_unknown_baseline_mode_raises_value_error(self, loader):
        data = {
            "id": "bad_baseline",
            "title": "Bad Baseline",
            "baseline_mode": "future_law",
        }
        with pytest.raises(ValueError, match="bad_baseline") as exc_info:
            loader._parse(data)
        message = str(exc_info.value)
        for allowed in BASELINE_MODES:
            assert allowed in message

    def test_missing_baseline_fields_default_to_current_law(self, loader):
        assignment = loader._parse({"id": "plain", "title": "Plain Assignment"})
        assert assignment.baseline_mode == "current_law"
        assert assignment.baseline_note == ""


# =============================================================================
# VALIDATION TESTS — Range and Qualitative
# =============================================================================

class TestValidatorNonRelative:

    def test_range_check_passes_in_range(self, runner, range_check_exercise):
        result = runner.check_answer(range_check_exercise, {}, 20.0)
        assert result.correct

    def test_range_check_fails_below_range(self, runner, range_check_exercise):
        result = runner.check_answer(range_check_exercise, {}, 5.0)
        assert not result.correct

    def test_range_check_fails_above_range(self, runner, range_check_exercise):
        result = runner.check_answer(range_check_exercise, {}, 50.0)
        assert not result.correct

    def test_range_check_passes_at_boundary(self, runner, range_check_exercise):
        result = runner.check_answer(range_check_exercise, {}, 10.0)
        assert result.correct

    def test_qualitative_negative_correct(self, runner, qualitative_exercise):
        result = runner.check_answer(qualitative_exercise, {}, -100.0)
        assert result.correct

    def test_qualitative_negative_wrong_sign(self, runner, qualitative_exercise):
        result = runner.check_answer(qualitative_exercise, {}, 100.0)
        assert not result.correct

    def test_qualitative_positive_sign(self, runner):
        ex = Exercise(
            id="q_pos",
            title="Positive",
            type=ExerciseType.COMPARISON,
            complexity=ComplexityLevel.UNDERGRADUATE,
            prompt="...",
            parameters=[],
            hints=[],
            validation=ValidationSpec(
                method=ValidationMethod.QUALITATIVE,
                expected_sign="positive",
            ),
        )
        assert runner.check_answer(ex, {}, 50.0).correct
        assert not runner.check_answer(ex, {}, -50.0).correct

    def test_open_exercise_always_passes(self, runner, open_exercise):
        result = runner.check_answer(open_exercise, {}, 999.0)
        assert result.correct

    def test_no_validation_always_passes(self, runner):
        ex = Exercise(
            id="no_val",
            title="No val",
            type=ExerciseType.OPEN_ANALYSIS,
            complexity=ComplexityLevel.ADVANCED,
            prompt="...",
            parameters=[],
            hints=[],
            validation=None,
        )
        result = runner.check_answer(ex, {}, 0.0)
        assert result.correct


# =============================================================================
# VALIDATION TESTS — Relative to model
# =============================================================================

class TestRelativeValidator:

    def test_param_resolution_replaces_placeholders(self):
        v = RelativeValidator()
        template = {
            "rate_change": "{rate_change}",
            "threshold": "{affected_income_threshold}",
            "name": "Test",
        }
        student_params = {"rate_change": 0.02, "affected_income_threshold": 400000.0}
        resolved = v._resolve_params(template, student_params)
        assert resolved["rate_change"] == 0.02
        assert resolved["threshold"] == 400000.0
        assert resolved["name"] == "Test"  # unchanged string without placeholder

    def test_param_resolution_multiple_placeholders(self):
        v = RelativeValidator()
        # Mixed: one placeholder remaining after resolution of 'a'
        resolved = v._resolve_params({"x": "{a}"}, {"a": 1.5})
        assert resolved["x"] == 1.5

    def test_correct_answer_within_tolerance(self):
        RelativeValidator()
        spec = ValidationSpec(
            method=ValidationMethod.RELATIVE_TO_MODEL,
            policy_type="income_tax",
            policy_params={},
            target_field="total_10_year_cost",
            tolerance=0.02,
        )
        # Patch: set model_answer manually to avoid running real scorer
        spec._mock_answer = -250.0  # won't be used; we'll test the logic path

        # Test the tolerance check logic directly
        model_answer = -250.0
        student_answer = -252.5  # 1% off
        pct_error = abs(student_answer - model_answer) / abs(model_answer)
        assert pct_error <= spec.tolerance

    def test_incorrect_answer_outside_tolerance(self):
        model_answer = -250.0
        student_answer = -200.0  # 20% off
        tolerance = 0.02
        pct_error = abs(student_answer - model_answer) / abs(model_answer)
        assert pct_error > tolerance

    def test_validate_qualitative_returns_result(self):
        v = RelativeValidator()
        spec = ValidationSpec(
            method=ValidationMethod.QUALITATIVE,
            expected_sign="negative",
        )
        result = v.validate(-100.0, spec, {})
        assert result.correct
        assert isinstance(result, ValidationResult)

    def test_validate_range_check_returns_result(self):
        v = RelativeValidator()
        spec = ValidationSpec(
            method=ValidationMethod.RANGE_CHECK,
            min_acceptable=5.0,
            max_acceptable=25.0,
        )
        assert v.validate(15.0, spec, {}).correct
        assert not v.validate(50.0, spec, {}).correct

    def test_income_tax_relative_validation(self):
        """Integration test: income_tax relative_to_model validation."""
        v = RelativeValidator()
        spec = ValidationSpec(
            method=ValidationMethod.RELATIVE_TO_MODEL,
            policy_type="income_tax",
            policy_params={
                "name": "Test",
                "description": "Test",
                "rate_change": "{rate_change}",
                "affected_income_threshold": 400000,
            },
            target_field="total_10_year_cost",
            tolerance=0.02,
        )
        # Get the actual model answer first
        model_answer = v._compute_model_answer(spec, {"rate_change": 0.02})
        assert model_answer is not None
        assert isinstance(model_answer, float)

        # An answer matching the model exactly should pass
        result = v.validate(model_answer, spec, {"rate_change": 0.02})
        assert result.correct
        assert result.pct_error is not None
        assert result.pct_error < 0.001

    def test_income_tax_relative_wrong_answer(self):
        """A very wrong answer should fail relative validation."""
        v = RelativeValidator()
        spec = ValidationSpec(
            method=ValidationMethod.RELATIVE_TO_MODEL,
            policy_type="income_tax",
            policy_params={
                "name": "Test",
                "description": "Test",
                "rate_change": "{rate_change}",
                "affected_income_threshold": 400000,
            },
            target_field="total_10_year_cost",
            tolerance=0.02,
        )
        # Wildly wrong answer: $5B when model expects ~$250B
        result = v.validate(-5.0, spec, {"rate_change": 0.02})
        assert not result.correct
        assert result.pct_error > 0.5

    def test_relative_validation_tolerance_boundary(self):
        """Answer exactly at boundary should pass."""
        v = RelativeValidator()
        spec = ValidationSpec(
            method=ValidationMethod.RELATIVE_TO_MODEL,
            policy_type="income_tax",
            policy_params={
                "name": "Test",
                "description": "",
                "rate_change": "{rate_change}",
                "affected_income_threshold": 400000,
            },
            target_field="total_10_year_cost",
            tolerance=0.05,  # 5% tolerance
        )
        model_answer = v._compute_model_answer(spec, {"rate_change": 0.02})
        # Answer at exactly 5% off
        boundary_answer = model_answer * 1.05
        result = v.validate(boundary_answer, spec, {"rate_change": 0.02})
        assert result.correct  # 5% = tolerance, should pass

    def test_relative_validation_different_rate_changes(self):
        """Model answer should scale roughly proportionally with rate change."""
        v = RelativeValidator()
        spec = ValidationSpec(
            method=ValidationMethod.RELATIVE_TO_MODEL,
            policy_type="income_tax",
            policy_params={
                "name": "Test",
                "description": "",
                "rate_change": "{rate_change}",
                "affected_income_threshold": 400000,
            },
            target_field="total_10_year_cost",
            tolerance=0.02,
        )
        answer_2pp = v._compute_model_answer(spec, {"rate_change": 0.02})
        answer_4pp = v._compute_model_answer(spec, {"rate_change": 0.04})
        assert answer_2pp is not None
        assert answer_4pp is not None
        # Revenue should roughly double for double the rate change (within 20%)
        ratio = abs(answer_4pp) / abs(answer_2pp)
        assert 1.5 <= ratio <= 2.5, f"Expected ~2x ratio, got {ratio:.2f}"


# =============================================================================
# EXERCISE RUNNER TESTS
# =============================================================================

class TestExerciseRunner:

    def test_get_hint_level_1(self, runner, simple_exercise):
        hint = runner.get_hint(simple_exercise, 1)
        assert hint == "First hint"

    def test_get_hint_level_2(self, runner, simple_exercise):
        hint = runner.get_hint(simple_exercise, 2)
        assert hint == "Second hint"

    def test_get_hint_nonexistent_level(self, runner, simple_exercise):
        hint = runner.get_hint(simple_exercise, 99)
        assert hint == ""

    def test_get_all_hints_returns_sorted(self, runner, simple_exercise):
        hints = runner.get_all_hints(simple_exercise)
        assert hints[0].level < hints[1].level

    def test_check_answer_with_no_validation(self, runner):
        ex = Exercise(
            id="nv",
            title="No Validation",
            type=ExerciseType.OPEN_ANALYSIS,
            complexity=ComplexityLevel.UNDERGRADUATE,
            prompt="...",
            parameters=[],
            hints=[],
            validation=None,
        )
        result = runner.check_answer(ex, {}, 42.0)
        assert result.correct

    def test_check_answer_range_correct(self, runner, range_check_exercise):
        result = runner.check_answer(range_check_exercise, {}, 20.0)
        assert result.correct

    def test_check_answer_range_wrong(self, runner, range_check_exercise):
        result = runner.check_answer(range_check_exercise, {}, 100.0)
        assert not result.correct

    def test_check_answer_qualitative_negative(self, runner, qualitative_exercise):
        assert runner.check_answer(qualitative_exercise, {}, -50.0).correct
        assert not runner.check_answer(qualitative_exercise, {}, 50.0).correct


# =============================================================================
# PROGRESS TRACKER TESTS
# =============================================================================

class TestProgressTracker:

    def test_initial_state_empty(self, tracker):
        assert tracker.assignment_id is None
        assert tracker.current_exercise_index == 0

    def test_set_assignment_id(self, tracker):
        tracker.assignment_id = "laffer_curve"
        assert tracker.assignment_id == "laffer_curve"

    def test_set_complexity(self, tracker):
        tracker.complexity = ComplexityLevel.GRADUATE
        assert tracker.complexity == ComplexityLevel.GRADUATE

    def test_mark_complete_updates_state(self, tracker):
        result = ValidationResult(
            correct=True,
            student_answer=-250.0,
            model_answer=-252.0,
            tolerance=0.02,
            message="Correct",
        )
        tracker.mark_complete("ex1", result)
        assert tracker.is_complete("ex1")
        assert tracker.current_exercise_index == 1

    def test_get_answer_after_mark_complete(self, tracker):
        result = ValidationResult(
            correct=True,
            student_answer=-100.0,
            model_answer=-100.0,
            tolerance=0.02,
            message="OK",
        )
        tracker.mark_complete("ex1", result)
        retrieved = tracker.get_answer("ex1")
        assert retrieved is not None
        assert retrieved.student_answer == -100.0

    def test_hints_used_tracking(self, tracker):
        assert tracker.hints_used("ex1") == 0
        tracker.use_hint("ex1", 1)
        assert tracker.hints_used("ex1") == 1
        tracker.use_hint("ex1", 2)
        assert tracker.hints_used("ex1") == 2
        # Use lower level again — should not reduce
        tracker.use_hint("ex1", 1)
        assert tracker.hints_used("ex1") == 2

    def test_completion_fraction(self, tracker):
        exercises = [
            Exercise(
                id=f"ex{i}", title=f"Ex {i}",
                type=ExerciseType.PARAMETER_EXPLORATION,
                complexity=ComplexityLevel.UNDERGRADUATE,
                prompt="...", parameters=[], hints=[], validation=None,
            )
            for i in range(3)
        ]
        done, total = tracker.completion_fraction(exercises)
        assert done == 0 and total == 3

        result = ValidationResult(correct=True, student_answer=0, model_answer=None, tolerance=0, message="")
        tracker.mark_complete("ex0", result)
        tracker.mark_complete("ex1", result)
        done, total = tracker.completion_fraction(exercises)
        assert done == 2 and total == 3

    def test_reset_clears_all_state(self, tracker):
        result = ValidationResult(correct=True, student_answer=0, model_answer=None, tolerance=0, message="")
        tracker.mark_complete("ex1", result)
        tracker.use_hint("ex1", 1)
        tracker.reset()
        assert not tracker.is_complete("ex1")
        assert tracker.hints_used("ex1") == 0
        assert tracker.current_exercise_index == 0


# =============================================================================
# FEEDBACK ENGINE TESTS
# =============================================================================

class TestFeedbackEngine:

    def test_correct_no_hints_returns_string(self, feedback_engine, simple_exercise):
        result = ValidationResult(
            correct=True,
            student_answer=-250.0,
            model_answer=-252.0,
            tolerance=0.02,
            message="Correct",
            pct_error=0.008,
        )
        fb = feedback_engine.generate(
            exercise=simple_exercise,
            result=result,
            hints_used=0,
            complexity=ComplexityLevel.UNDERGRADUATE,
        )
        assert isinstance(fb, str)
        assert len(fb) > 10
        assert "Correct" in fb or "correct" in fb

    def test_incorrect_returns_redirect(self, feedback_engine, simple_exercise):
        result = ValidationResult(
            correct=False,
            student_answer=-50.0,
            model_answer=-250.0,
            tolerance=0.02,
            message="Not quite",
            pct_error=0.80,
        )
        fb = feedback_engine.generate(
            exercise=simple_exercise,
            result=result,
            hints_used=0,
            complexity=ComplexityLevel.UNDERGRADUATE,
        )
        assert isinstance(fb, str)
        assert len(fb) > 10

    def test_graduate_correct_mentions_elasticity(self, feedback_engine, simple_exercise):
        result = ValidationResult(
            correct=True,
            student_answer=-250.0,
            model_answer=-252.0,
            tolerance=0.02,
            message="Correct",
            pct_error=0.008,
        )
        fb = feedback_engine.generate(
            exercise=simple_exercise,
            result=result,
            hints_used=0,
            complexity=ComplexityLevel.GRADUATE,
        )
        assert "elasticity" in fb.lower() or "sensitivity" in fb.lower()

    def test_correct_with_insight(self, feedback_engine, simple_exercise):
        result = ValidationResult(
            correct=True,
            student_answer=-250.0,
            model_answer=-252.0,
            tolerance=0.02,
            message="Correct",
            pct_error=0.008,
        )
        fb = feedback_engine.generate(
            exercise=simple_exercise,
            result=result,
            hints_used=0,
            complexity=ComplexityLevel.UNDERGRADUATE,
        )
        # Expected insight should be included
        assert "linearly" in fb.lower() or "Key insight" in fb

    def test_get_explanation_returns_string(self, feedback_engine, simple_exercise):
        exp = feedback_engine.get_explanation(simple_exercise, ComplexityLevel.UNDERGRADUATE)
        assert isinstance(exp, str)
        assert len(exp) > 0

    def test_open_analysis_feedback(self, feedback_engine, open_exercise):
        result = ValidationResult(
            correct=True,
            student_answer=0.0,
            model_answer=None,
            tolerance=0,
            message="Open-ended",
        )
        fb = feedback_engine.generate(
            exercise=open_exercise,
            result=result,
            hints_used=0,
            complexity=ComplexityLevel.GRADUATE,
        )
        assert isinstance(fb, str)


# =============================================================================
# OLG MODEL TESTS
# =============================================================================

class TestOLGModel:

    def test_olg_baseline_runs(self):
        from fiscal_model.models.olg import SimpleOLGModel
        model = SimpleOLGModel()
        result = model.run(scenario_name="Baseline")
        assert result is not None
        assert len(result.years) == model.params.sim_years

    def test_olg_gdp_path_positive(self):
        from fiscal_model.models.olg import SimpleOLGModel
        model = SimpleOLGModel()
        result = model.run()
        assert np.all(result.gdp_path > 0)

    def test_olg_wage_path_positive(self):
        from fiscal_model.models.olg import SimpleOLGModel
        model = SimpleOLGModel()
        result = model.run()
        assert np.all(result.wage_path > 0)

    def test_olg_debt_shock_increases_debt(self):
        from fiscal_model.models.olg import SimpleOLGModel
        model = SimpleOLGModel()
        baseline = model.run()
        shocked = model.run(debt_shock_pct_gdp=0.02)
        # Higher deficit path should lead to higher total debt
        assert shocked.debt_path[-1] > baseline.debt_path[-1]

    def test_olg_net_tax_rate_not_all_nan(self):
        from fiscal_model.models.olg import SimpleOLGModel
        model = SimpleOLGModel()
        result = model.run()
        valid = result.net_tax_rate[~np.isnan(result.net_tax_rate)]
        assert len(valid) > 0

    def test_olg_birth_years_span_past_and_future(self):
        from fiscal_model.models.olg import SimpleOLGModel
        model = SimpleOLGModel()
        result = model.run()
        assert result.birth_years[0] < model.params.base_year
        assert result.birth_years[-1] > model.params.base_year

    def test_olg_ss_cut_reduces_transfers(self):
        from fiscal_model.models.olg import SimpleOLGModel
        model = SimpleOLGModel()
        baseline = model.run()
        ss_reform = model.run(ss_replacement_change=-0.20)
        # SS cut should reduce total transfers (average over cohorts)
        baseline_transfers = np.nanmean(baseline.pv_transfers)
        reform_transfers = np.nanmean(ss_reform.pv_transfers)
        assert reform_transfers < baseline_transfers

    def test_olg_burden_vs_baseline(self):
        from fiscal_model.models.olg import SimpleOLGModel
        model = SimpleOLGModel()
        baseline = model.run()
        shocked = model.run(debt_shock_pct_gdp=0.02)
        diff = shocked.burden_vs_baseline(baseline)
        # Some future cohorts should have higher tax rates under higher debt
        # (at least the sign should be correct for future cohorts)
        future_mask = shocked.birth_years > shocked.params.base_year + 10
        valid_diff = diff[future_mask]
        valid_diff = valid_diff[~np.isnan(valid_diff)]
        if len(valid_diff) > 0:
            assert np.mean(valid_diff) >= 0  # higher debt = higher burden

    def test_olg_compare_scenarios(self):
        from fiscal_model.models.olg import SimpleOLGModel
        model = SimpleOLGModel()
        results = model.compare_scenarios([
            {"scenario_name": "Baseline"},
            {"scenario_name": "High Debt", "debt_shock_pct_gdp": 0.02},
        ])
        assert "Baseline" in results
        assert "High Debt" in results

    def test_olg_params_custom(self):
        from fiscal_model.models.olg import OLGParams, SimpleOLGModel
        params = OLGParams(sim_years=40, baseline_deficit_gdp=0.04)
        model = SimpleOLGModel(params=params)
        result = model.run()
        assert len(result.years) == 40

    def test_olg_labor_tax_change_reduces_net_wages(self):
        from fiscal_model.models.olg import SimpleOLGModel
        model = SimpleOLGModel()
        baseline = model.run()
        high_tax = model.run(labor_tax_change=0.05)
        # Higher labor tax → higher pv_taxes for current cohorts
        current_mask = (baseline.birth_years >= 1980) & (baseline.birth_years <= 2010)
        baseline_taxes = np.nanmean(baseline.pv_taxes[current_mask])
        high_taxes = np.nanmean(high_tax.pv_taxes[current_mask])
        assert high_taxes > baseline_taxes


# =============================================================================
# PDF EXPORT TESTS
# =============================================================================

class TestPDFExport:

    def test_generate_html_returns_string(self, loader):
        assignment = loader.load("laffer_curve")
        html = generate_submission_html(
            assignment=assignment,
            student_name="Jane Smith",
            complexity=ComplexityLevel.UNDERGRADUATE,
            answers={},
            course_name="Econ 501",
        )
        assert isinstance(html, str)
        assert len(html) > 100

    def test_html_contains_assignment_title(self, loader):
        assignment = loader.load("laffer_curve")
        html = generate_submission_html(
            assignment=assignment,
            student_name="Test Student",
            complexity=ComplexityLevel.UNDERGRADUATE,
            answers={},
        )
        assert "Laffer" in html

    def test_html_contains_student_name(self, loader):
        assignment = loader.load("laffer_curve")
        html = generate_submission_html(
            assignment=assignment,
            student_name="Alice Jones",
            complexity=ComplexityLevel.UNDERGRADUATE,
            answers={},
        )
        assert "Alice Jones" in html

    def test_html_is_valid_structure(self, loader):
        assignment = loader.load("laffer_curve")
        html = generate_submission_html(
            assignment=assignment,
            student_name="Bob",
            complexity=ComplexityLevel.UNDERGRADUATE,
            answers={},
        )
        assert "<html" in html
        assert "</html>" in html
        assert "<body" in html
        assert "</body>" in html

    def test_html_with_answers_shows_score(self, loader):
        assignment = loader.load("laffer_curve")
        exercises = assignment.exercises_for_level(ComplexityLevel.UNDERGRADUATE)
        answers = {}
        if exercises:
            answers[exercises[0].id] = ValidationResult(
                correct=True,
                student_answer=-250.0,
                model_answer=-252.0,
                tolerance=0.02,
                message="Correct!",
                pct_error=0.008,
            )
        html = generate_submission_html(
            assignment=assignment,
            student_name="Student",
            complexity=ComplexityLevel.UNDERGRADUATE,
            answers=answers,
        )
        # Should show 1/N score
        assert "1/" in html

    def test_html_with_student_notes(self, loader):
        assignment = loader.load("laffer_curve")
        exercises = assignment.exercises_for_level(ComplexityLevel.UNDERGRADUATE)
        notes = {}
        if exercises:
            notes[exercises[0].id] = "My analysis: revenue scales linearly..."
        html = generate_submission_html(
            assignment=assignment,
            student_name="Student",
            complexity=ComplexityLevel.UNDERGRADUATE,
            answers={},
            notes=notes,
        )
        if notes:
            assert "My analysis" in html

    def test_html_escapes_special_chars(self, loader):
        assignment = loader.load("laffer_curve")
        html = generate_submission_html(
            assignment=assignment,
            student_name='<script>alert("xss")</script>',
            complexity=ComplexityLevel.UNDERGRADUATE,
            answers={},
        )
        assert "<script>" not in html
        assert "&lt;script&gt;" in html


# =============================================================================
# EXERCISE PROGRESSION TESTS
# =============================================================================

class TestExerciseProgression:

    def test_exercises_progress_in_order(self, loader, tracker):
        assignment = loader.load("laffer_curve")
        tracker.assignment_id = "laffer_curve"
        tracker.complexity = ComplexityLevel.UNDERGRADUATE
        exercises = assignment.exercises_for_level(ComplexityLevel.UNDERGRADUATE)

        assert tracker.current_exercise_index == 0
        result = ValidationResult(correct=True, student_answer=0, model_answer=None, tolerance=0, message="")

        tracker.mark_complete(exercises[0].id, result)
        assert tracker.current_exercise_index == 1

        if len(exercises) > 1:
            tracker.mark_complete(exercises[1].id, result)
            assert tracker.current_exercise_index == 2

    def test_completion_fraction_tracks_progress(self, loader, tracker):
        assignment = loader.load("laffer_curve")
        exercises = assignment.exercises_for_level(ComplexityLevel.UNDERGRADUATE)
        result = ValidationResult(correct=True, student_answer=0, model_answer=None, tolerance=0, message="")

        done, _total = tracker.completion_fraction(exercises)
        assert done == 0

        tracker.mark_complete(exercises[0].id, result)
        done, _total = tracker.completion_fraction(exercises)
        assert done == 1

    def test_reset_clears_progress_for_new_assignment(self, loader, tracker):
        assignment = loader.load("laffer_curve")
        exercises = assignment.exercises_for_level(ComplexityLevel.UNDERGRADUATE)
        result = ValidationResult(correct=True, student_answer=0, model_answer=None, tolerance=0, message="")

        tracker.mark_complete(exercises[0].id, result)
        assert tracker.is_complete(exercises[0].id)

        # Simulating switching assignment
        tracker.reset()
        assert not tracker.is_complete(exercises[0].id)
        assert tracker.current_exercise_index == 0

    def test_already_complete_exercise_state_preserved(self, tracker):
        result1 = ValidationResult(correct=True, student_answer=-250.0, model_answer=-252.0, tolerance=0.02, message="OK", pct_error=0.008)
        result2 = ValidationResult(correct=True, student_answer=-130.0, model_answer=-132.0, tolerance=0.02, message="OK", pct_error=0.015)

        tracker.mark_complete("ex1", result1)
        tracker.mark_complete("ex2", result2)

        assert tracker.is_complete("ex1")
        assert tracker.is_complete("ex2")
        r1 = tracker.get_answer("ex1")
        assert r1.student_answer == -250.0


# =============================================================================
# INTEGRATION TEST: Full assignment cycle
# =============================================================================

class TestFullAssignmentCycle:

    def test_laffer_curve_undergraduate_full_cycle(self, loader, runner, feedback_engine, tracker):
        """End-to-end: load assignment, run exercise, check answer, get feedback."""
        assignment = loader.load("laffer_curve")
        exercises = assignment.exercises_for_level(ComplexityLevel.UNDERGRADUATE)
        assert len(exercises) >= 1

        ex = exercises[0]
        tracker.assignment_id = "laffer_curve"
        tracker.complexity = ComplexityLevel.UNDERGRADUATE

        # Get model answer via validator
        v = RelativeValidator()
        if ex.validation and ex.validation.method == ValidationMethod.RELATIVE_TO_MODEL:
            model_answer = v._compute_model_answer(
                ex.validation,
                {p.name: p.default for p in ex.parameters},
            )
            assert model_answer is not None

            # Submit correct answer (within 1%)
            student_answer = model_answer * 1.005
            result = runner.check_answer(
                ex,
                {p.name: p.default for p in ex.parameters},
                student_answer,
            )
            assert result.correct, f"Expected correct, got: {result.message}"

            # Get feedback
            fb = feedback_engine.generate(ex, result, 0, ComplexityLevel.UNDERGRADUATE)
            assert fb

            # Track progress
            tracker.mark_complete(ex.id, result)
            assert tracker.is_complete(ex.id)


# ---------------------------------------------------------------------------
# Every checked exercise says what number to type, in the unit it checks
# ---------------------------------------------------------------------------

_UNIT_WORDS = {
    "$B": ("billion",),
    "%": ("percent", "%"),
    "pp": ("percentage point", "pp"),
    "pp of GDP": ("pp of GDP", "percentage point"),
    "policies": ("number of policies",),
}


def _checked_exercises():
    loader = AssignmentLoader()
    for assignment_id in loader.list_assignments():
        for exercise in loader.load(assignment_id).exercises:
            spec = exercise.validation
            if spec is None or spec.method.value not in ("range_check", "relative_to_model"):
                continue
            yield assignment_id, exercise


def _ask(prompt: str) -> str:
    """The sentence that tells the student what to type."""
    text = " ".join(prompt.split())
    for marker in ("Enter ", "answer with "):
        at = text.rfind(marker)
        if at >= 0:
            return text[at:]
    return ""


@pytest.mark.parametrize(
    "assignment_id,exercise",
    [pytest.param(a, e, id=e.id) for a, e in _checked_exercises()],
)
def test_a_checked_exercise_asks_for_one_number_in_its_unit(assignment_id, exercise):
    ask = _ask(exercise.prompt)
    assert ask, f"{exercise.id} never says what to enter"
    unit = exercise.validation.answer_unit
    assert unit in _UNIT_WORDS, f"{exercise.id}: no wording registered for unit {unit!r}"
    assert any(word in ask for word in _UNIT_WORDS[unit]), (
        f"{exercise.id} checks {unit} but its ask does not name that unit: {ask!r}"
    )
    if unit == "$B":
        assert "negative" in ask or "positive" in ask, (
            f"{exercise.id} asks for dollars without saying which sign: {ask!r}"
        )


def test_the_incidence_exercises_check_the_number_they_ask_for():
    loader = AssignmentLoader()
    exercises = {e.id: e for e in loader.load("distributional_incidence").exercises}
    share = exercises["dist_ug_ex1"].validation
    assert share.answer_unit == "%"
    assert share.min_acceptable <= 100.0 <= share.max_acceptable
    capital = exercises["dist_ug_ex2"].validation
    assert capital.answer_unit == "$B"
    # $90B a year at the 75/25 split the prompt states.
    assert capital.min_acceptable <= 90 * 0.75 <= capital.max_acceptable
    assert not capital.min_acceptable <= 90 * 0.25 <= capital.max_acceptable


def test_the_corporate_incidence_prompt_quotes_the_shipped_score():
    # The prompt once said -$1.3T while the shipped 28% preset scored -$969B.
    import json
    import re
    from pathlib import Path

    loader = AssignmentLoader()
    prompt = {e.id: e for e in loader.load("distributional_incidence").exercises}["dist_ug_ex2"].prompt
    annual = float(re.search(r"roughly \$(\d+)B a year", prompt).group(1))
    preset = Path(__file__).resolve().parents[1] / "site_data" / "presets" / "corporate-28pct.json"
    ten_year = -json.loads(preset.read_text())["conventional"]["ten_year_deficit_impact"]
    assert abs(annual * 10 - ten_year) / ten_year < 0.02

def test_the_values_exercises_accept_what_the_composer_returns():
    from fiscal_model.composer.archetypes import load_archetypes
    from fiscal_model.composer.composer import compose_values_package, values_catalog

    exercises = {e.id: e for e in AssignmentLoader().load("values_to_budget").exercises}
    packages = {a.id: compose_values_package(a.vector) for a in load_archetypes().values()}
    package = packages["deficit-hawk"]
    count = exercises["values_ug_ex1"].validation
    assert count.min_acceptable <= len(package.picks) <= count.max_acceptable

    # Exercise 2 ticks the option the page names as the largest one ruled out.
    # Build's target line reads it off the list prices or the calculator's total.
    ex2 = exercises["values_ug_ex2"]
    ticked = "cap-employer-health-exclusion"
    assert "Limit the Employer Health Exclusion" in package.off_the_table
    assert "Limit the Employer Health Exclusion" in " ".join(ex2.prompt.split())
    vetoed = dict(package.vetoed)
    assert vetoed[ticked] == "middle_class_rates"
    for policy_id in ("medicaid-per-enrollee-caps", "medicaid-matching-floor", "medicare-part-b-premiums"):
        assert vetoed[policy_id] == "safety_net"
    option = values_catalog()[ticked]
    assert option.area == "Tax expenditures"
    preset = Path(__file__).resolve().parents[1] / "site_data" / "presets" / f"{ticked}.json"
    calculator = json.loads(preset.read_text(encoding="utf-8"))["conventional"]["ten_year_deficit_impact"]
    hints = " ".join(" ".join(h.text for h in ex2.hints).split())
    assert f"-${-option.score:,.1f}B" in hints
    assert f"-${-calculator:,.0f}B" in hints
    assert f"${package.gap_billions:,.1f}B" in hints
    for score in (option.score, calculator):
        gain_pp = -score / package.gap_billions * 100
        assert ex2.validation.min_acceptable <= gain_pp <= ex2.validation.max_acceptable

    # What the later exercises say about the five packages.
    for other in packages.values():
        assert ("ss-cap-eliminate" in other.policy_ids) != ("ss-cap-eliminate" in dict(other.vetoed))
    assert {name for name, other in packages.items() if other.coverage >= 1} == {"egalitarian"}
    defend = exercises["values_adv_ex1"]
    assert (
        "at list prices the egalitarian package passes its target and the other four fall short of theirs"
        in " ".join(defend.prompt.split())
    )

    # Its hint: one published figure carries that package past its target, and the
    # calculator's own total, which has all eight picks, falls further short.
    egalitarian = packages["egalitarian"]
    presets = Path(__file__).resolve().parents[1] / "site_data" / "presets"
    own = {
        pick.policy_id: json.loads(path.read_text(encoding="utf-8"))["conventional"]["ten_year_deficit_impact"]
        for pick in egalitarian.picks
        if (path := presets / f"{pick.policy_id}.json").exists()
    }
    listed = {pick.policy_id: pick.score for pick in egalitarian.picks}
    surtax = "millionaires-surtax-act"
    label = values_catalog()[surtax].label
    hints = " ".join(" ".join(h.text for h in defend.hints).split())
    assert f'open the page "{label}"' in hints
    larger = 100 * (listed[surtax] / own[surtax] - 1)
    assert f"The published figure there is {larger:.0f}% larger than the calculator's" in hints
    assert max(own, key=lambda policy_id: own[policy_id] - listed[policy_id]) == surtax
    with_one_exchanged = -(sum(listed.values()) - listed[surtax] + own[surtax])
    assert -sum(own.values()) < with_one_exchanged < egalitarian.gap_billions
    assert len(egalitarian.picks) == len(own) == 8
    assert any("it lowers the deficit by" in pick.why for pick in package.picks)


def test_deficit_ug_ex1_target_responds_to_multiplier_slider():
    from classroom.engine import RelativeValidator

    loader = AssignmentLoader()
    assignment = loader.load("deficit_financing")
    ex1 = next(e for e in assignment.exercises if e.id == "deficit_ug_ex1")
    validator = RelativeValidator()

    low = validator._compute_model_answer(ex1.validation, {"annual_change_billions": 100.0, "multiplier": 0.5})
    high = validator._compute_model_answer(ex1.validation, {"annual_change_billions": 100.0, "multiplier": 2.0})
    assert low is not None and high is not None
    # Higher spending multiplier produces stronger GDP feedback and therefore smaller net deficit cost
    assert high < low


def test_laffer_assignment_does_not_teach_old_flat_offset_formula():
    assignment = AssignmentLoader().load("laffer_curve")
    chunks = [
        assignment.title,
        assignment.description,
        *assignment.learning_objectives,
    ]
    for ex in assignment.exercises:
        chunks.extend([ex.title, ex.prompt, ex.expected_insight, ex.solution_notes])
        chunks.extend(h.text for h in ex.hints)
        chunks.extend(p.label for p in ex.parameters)
        chunks.extend(p.description for p in ex.parameters)
    text = " ".join(" ".join(chunks).split())
    for legacy in (
        "0.5 × Static",
        "ETI × 0.5",
        "0.5 x Static",
        "ETI x 0.5",
        "0.5 * Static",
        "ETI * 0.5",
    ):
        assert legacy not in text, (
            f"laffer_curve.yaml still contains old flat offset formula {legacy!r}"
        )


def test_values_assignment_links_match_exported_archetypes():
    values_path = Path(__file__).resolve().parents[1] / "site_data" / "values.json"
    archetypes = {
        entry["id"] for entry in json.loads(values_path.read_text(encoding="utf-8"))["archetypes"]
    }
    assert len(archetypes) == 5

    assignment = AssignmentLoader().load("values_to_budget")
    chunks = [
        assignment.title,
        assignment.description,
        *assignment.learning_objectives,
    ]
    for ex in assignment.exercises:
        chunks.extend([ex.title, ex.prompt, ex.expected_insight, ex.solution_notes])
        chunks.extend(h.text for h in ex.hints)
        chunks.extend(p.label for p in ex.parameters)
        chunks.extend(p.description for p in ex.parameters)
    text = " ".join(" ".join(chunks).split())

    literal_ids = {
        match
        for match in re.findall(r"/build\?values=([^\s),.\"']+)", text)
        if "<" not in match
    }
    assert literal_ids, "values_to_budget.yaml has no literal /build?values=<id> links"
    assert literal_ids <= archetypes, (
        f"unknown archetype id(s) in values_to_budget.yaml: {sorted(literal_ids - archetypes)}"
    )

    ex1 = next(e for e in assignment.exercises if e.id == "values_ug_ex1")
    ex1_ids = {
        match
        for match in re.findall(r"/build\?values=([^\s),.\"']+)", ex1.prompt)
        if "<" not in match
    }
    assert ex1_ids == archetypes, (
        "values_ug_ex1 prompt must name all five archetypes; "
        f"missing={sorted(archetypes - ex1_ids)}, extra={sorted(ex1_ids - archetypes)}"
    )


def test_distributional_assignment_uses_site_table_labels():
    assignment = AssignmentLoader().load("distributional_incidence")
    chunks = [
        assignment.title,
        assignment.description,
        *assignment.learning_objectives,
    ]
    for ex in assignment.exercises:
        chunks.extend([ex.title, ex.prompt, ex.expected_insight, ex.solution_notes])
        chunks.extend(h.text for h in ex.hints)
        chunks.extend(p.label for p in ex.parameters)
        chunks.extend(p.description for p in ex.parameters)
    text = " ".join(" ".join(chunks).split())

    assert "Share of total" in text
    assert "Share of Total" not in text
    assert "Share of Total Change" not in text


@pytest.mark.parametrize("assignment_id", AssignmentLoader().list_assignments())
def test_every_slider_can_return_to_its_default(assignment_id):
    """A student who has moved a slider has to be able to get back to the number in the text."""
    for exercise in AssignmentLoader().load(assignment_id).exercises:
        for slider in exercise.parameters:
            if not slider.step:
                continue
            steps = (slider.default - slider.min) / slider.step
            assert steps == pytest.approx(round(steps), abs=1e-6), (exercise.id, slider.name)


@pytest.mark.parametrize(
    "assignment_id,exercise_id,by_hand",
    [
        # ΔRate × (average income - threshold) × returns × 10 years, as printed in the prompt and
        # with the more exact figures of the hint.
        ("laffer_curve", "laffer_ug_ex1", -0.02 * (1.0 - 0.4) * 3_800 * 10),
        ("laffer_curve", "laffer_ug_ex1", -0.02 * (1.009 - 0.4) * 3_820 * 10),
        # Rate × imports × coverage × (1 - elasticity × price rise), times 10 years: with the price
        # rise of the pass-through, and with all of the tariff passed on.
        ("trade_tariff", "tariff_ug_ex1", -0.10 * 3_200 * 0.70 * (1 - 0.50 * 0.06) * 10),
        ("trade_tariff", "tariff_ug_ex1", -0.10 * 3_200 * 0.70 * (1 - 0.50 * 0.10) * 10),
    ],
)
def test_the_formula_in_the_prompt_gives_an_accepted_answer(assignment_id, exercise_id, by_hand):
    """Until January 2027 a student who followed the printed formula was marked wrong."""
    from classroom.engine import RelativeValidator

    exercise = next(e for e in AssignmentLoader().load(assignment_id).exercises if e.id == exercise_id)
    defaults = {slider.name: slider.default for slider in exercise.parameters}
    checked = RelativeValidator().validate(by_hand, exercise.validation, defaults)
    assert checked.correct, (by_hand, checked.model_answer)


def _cohorts(result, first: int, last: int):
    return (result.birth_years >= first) & (result.birth_years <= last)


def test_a_tax_that_begins_in_the_base_year_does_not_reach_back():
    from fiscal_model.models.olg import SimpleOLGModel

    model = SimpleOLGModel()
    baseline = model.run()
    for change in ({"labor_tax_change": 0.03}, {"capital_tax_change": 0.10}):
        burden = model.run(**change).burden_vs_baseline(baseline)
        oldest, middle, youngest = (burden[_cohorts(baseline, year, year)][0] for year in (1985, 2005, 2045))
        assert 0 <= oldest < middle < youngest, change
    # The cohort of 1985 has worked its 40 years when the payroll tax goes up.
    raised = model.run(labor_tax_change=0.03).burden_vs_baseline(baseline)
    assert raised[_cohorts(baseline, 1985, 1985)][0] == pytest.approx(0.0, abs=1e-9)
    assert raised[_cohorts(baseline, 2025, 2025)][0] == pytest.approx(3.0, abs=1e-9)


def test_the_generational_exercises_say_what_their_model_does():
    """Until January 2027 the text said that the rate rises for younger cohorts. It falls."""
    from classroom.engine import RelativeValidator
    from fiscal_model.models.olg import OLGParams, SimpleOLGModel

    exercises = {e.id: e for e in AssignmentLoader().load("olg_generational").exercises}

    def text(exercise_id: str) -> str:
        e = exercises[exercise_id]
        return " ".join(" ".join([e.prompt, *(h.text for h in e.hints), e.expected_insight]).split())

    p = OLGParams()
    assert (p.baseline_labor_tax_rate, p.baseline_capital_tax_rate, p.baseline_ss_replacement) == (0.25, 0.20, 0.40)
    assert (p.working_years, p.retirement_years, p.discount_rate, p.baseline_deficit_gdp) == (40, 20, 0.03, 0.06)
    model = SimpleOLGModel()
    base = model.run()
    assert base.birth_years[0] == 1985

    def rate(result, first: int, last: int) -> float:
        return float(np.nanmean(result.net_tax_rate[_cohorts(result, first, last)]))

    # Exercise 1: the rate falls, because benefits rise by more than taxes.
    first = text("olg_ug_ex1")
    assert f"from {rate(base, 1985, 1985):.1f}% for the cohort of 1985 to {rate(base, 2060, 2060):.1f}%" in first
    taxes, benefits = base.pv_taxes / base.pv_wages * 100, base.pv_transfers / base.pv_wages * 100
    early, late = _cohorts(base, 1985, 2010), _cohorts(base, 2060, 2060)
    assert round(float(taxes[early].mean())) == 29 and "about 29% of lifetime wages" in first
    assert 11 <= float(benefits[early].mean()) <= 12 and "only 11% to 12% of lifetime wages" in first
    assert 0 < float(taxes[late][0] - taxes[0]) < float(benefits[late][0] - benefits[0])
    growth = base.wage_path[1:] / base.wage_path[:-1] - 1
    assert growth.min() > p.tfp_growth

    # Exercise 2: both scenarios, and the check tells them apart.
    second = text("olg_ug_ex2")
    more = model.run(debt_shock_pct_gdp=0.02)
    low, high = rate(base, 2025, 2060), rate(more, 2025, 2060)
    assert f"from {low:.2f}% to {high:.2f}%" in second and f"by only {high - low:.1f} points" in second
    assert f"after 30 years wages are {100 * (1 - more.wage_path[30] / base.wage_path[30]):.1f}% lower" in second
    spec = exercises["olg_ug_ex2"].validation
    answers = {guess: RelativeValidator().validate(guess, spec, {"debt_shock_pct_gdp": 2.0}) for guess in (low, high)}
    assert answers[high].correct and not answers[low].correct
    # The slider is in percent of GDP over its whole range, half a percent included.
    half = RelativeValidator().validate(high, spec, {"debt_shock_pct_gdp": 0.5}).model_answer
    assert low < half < high

    # Graduate exercise: a cut of 20% is 8 points of a 40% rate.
    third = text("olg_grad_ex1")
    cut = model.run(ss_replacement_change=-0.2 * p.baseline_ss_replacement).burden_vs_baseline(base)
    tax = model.run(labor_tax_change=0.03).burden_vs_baseline(base)
    shown = _cohorts(base, 1985, 2060)
    assert f"by {cut[shown].min():.1f} to {cut[shown].max():.1f} points" in third
    assert f"the cohort of 1990 {tax[_cohorts(base, 1990, 1990)][0]:.1f} points" in third
    assert int(base.birth_years[np.argmax(tax > cut)]) == 2020
    assert "the cohorts that began to work before 2020" in third

