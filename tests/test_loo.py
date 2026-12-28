"""
Tests for the Tier 2 leave-one-out cross-validation suite.

The guarantees these lock down:

- **Determinism.** Two runs produce byte-identical payloads.
- **No leakage.** The ``derive_*`` functions never read the held-out official
  target; monkeypatching :func:`loo.official_target` to raise proves it.
- **Coverage.** Every calibrated module with >= 3 benchmarks is classified,
  and every case carries a derivation kind.
- **Frozen capital gains.** All three cases score under one elasticity set.
- **Honest aggregation.** Non-derivable cases are reported but never folded
  into the mean/median/within-15% figures.
- **No drift.** Feeding the calibrated annual back through the LOO scoring
  harness reproduces the by-construction number exactly, so the LOO and
  by-construction paths differ in one input and nothing else.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from fiscal_model.policies import PolicyType
from fiscal_model.policies_core import CapitalGainsPolicy
from fiscal_model.tax_expenditures_core import (
    JCT_TAX_EXPENDITURES,
    TAX_EXPENDITURE_DATA_KEYS,
    TaxExpenditureType,
)
from fiscal_model.validation import loo
from fiscal_model.validation.loo import (
    DERIVATION_BOTTOM_UP,
    DERIVATION_NONE,
    DERIVATION_STRUCTURAL,
    FROZEN_CAPITAL_GAINS_PARAMS,
    LOOSuite,
    capital_gains_donor_matrix,
    derive_amt_annual,
    derive_credit_annual,
    derive_estate_annual,
    derive_expenditure_annual,
    run_leave_one_out,
)
from fiscal_model.validation.scenarios import (
    AMT_VALIDATION_SCENARIOS_COMPARE,
    CAPITAL_GAINS_VALIDATION_SCENARIOS,
    ESTATE_TAX_VALIDATION_SCENARIOS,
    PAYROLL_TAX_VALIDATION_SCENARIOS,
    TAX_CREDIT_VALIDATION_SCENARIOS,
    TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE,
)
from fiscal_model.validation.specialized_business import validate_expenditure_policy
from fiscal_model.validation.specialized_household import (
    validate_credit_policy,
    validate_estate_policy,
    validate_payroll_policy,
)
from fiscal_model.validation.target_revisions import target_was_revised

MODULES_WITH_THREE_PLUS = {
    "Payroll": PAYROLL_TAX_VALIDATION_SCENARIOS,
    "Estate": ESTATE_TAX_VALIDATION_SCENARIOS,
    "AMT": AMT_VALIDATION_SCENARIOS_COMPARE,
    "Credits": TAX_CREDIT_VALIDATION_SCENARIOS,
    "Expenditures": TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE,
    "CapitalGains": CAPITAL_GAINS_VALIDATION_SCENARIOS,
}

VALID_DERIVATIONS = {DERIVATION_STRUCTURAL, DERIVATION_BOTTOM_UP, DERIVATION_NONE}

#: The rows whose amount is still typed in, so the only ones with something to
#: take away. A row that loses its amount leaves this set and keeps its place in
#: the average.
ROWS_WITH_A_TYPED_IN_AMOUNT = {
    "biden_ctc_2021",
    "cap_charitable",
    "cap_employer_health",
    "extend_tcja_exemption",
    "repeal_individual_amt",
}


@pytest.fixture(scope="module")
def suite() -> LOOSuite:
    return run_leave_one_out()


def _table_after(document: str, header: str) -> list[list[str]]:
    """The cells of one table of a document in ``docs/``, found by its header row."""
    text = (Path(__file__).resolve().parents[1] / "docs" / document).read_text(encoding="utf-8")
    table = text.split(header, 1)[1].split("\n\n", 1)[0]
    lines = [line for line in table.splitlines() if line.startswith("| ")]
    return [[cell.strip().strip("*") for cell in line.strip("|").split("|")] for line in lines]


def test_the_documents_print_todays_average_for_each_module(suite):
    """Both tables are kept by hand. One of them had an average that was a day old."""
    average = {
        report.module: f"{report.mean_abs_percent_error:.1f}%"
        for report in suite.reports
        if report.included_cases
    }
    taken = {r.module: str(len(r.included_cases)) for r in suite.reports if r.included_cases}
    left_out = {r.module: str(len(r.excluded_cases)) for r in suite.reports if r.included_cases}

    methods = _table_after(
        "METHODOLOGY.md", "| Module | Kind | n | Not x-val | LOO mean abs error |"
    )
    assert {row[0]: row[4] for row in methods} == average
    assert {row[0]: row[2] for row in methods} == taken
    assert {row[0]: row[3] for row in methods} == left_out

    names = {"Capital gains": "CapitalGains"}
    validation = _table_after(
        "VALIDATION.md", "| Module | Kind | n derivable | Mean abs error | Cases (LOO error) |"
    )
    assert {names.get(row[0], row[0]): row[3] for row in validation} == average
    assert {names.get(row[0], row[0]): row[2] for row in validation} == taken


# ---------------------------------------------------------------------------
# Determinism
# ---------------------------------------------------------------------------


def test_suite_is_deterministic():
    """Two independent runs produce identical payloads."""
    assert run_leave_one_out().to_dict() == run_leave_one_out().to_dict()


def test_donor_matrix_is_deterministic():
    assert capital_gains_donor_matrix() == capital_gains_donor_matrix()


def test_scenario_registries_are_restored(suite):
    """The suite patches scenario registries in place; it must clean up."""
    assert suite is not None
    for registry in MODULES_WITH_THREE_PLUS.values():
        for scenario in registry.values():
            assert "policy_factory" in scenario or "score_id" in scenario
    # The frozen capital-gains parameters must not have leaked into the
    # persistent registry. Since Wave 2's L1 that registry carries no
    # behavioural fields at all, which is the stronger statement: there is
    # nothing left for the frozen set to overwrite.
    behavioural = {
        "short_run_elasticity",
        "long_run_elasticity",
        "transition_years",
        "step_up_lock_in_multiplier",
        "no_step_up_avoidance_multiplier",
        "persistent_elasticity",
        "transitory_elasticity",
        "elasticity_reference_rate",
        "realization_elasticity",
    }
    for scenario in CAPITAL_GAINS_VALIDATION_SCENARIOS.values():
        assert not behavioural & set(scenario)


# ---------------------------------------------------------------------------
# The held-out target is never read during derivation
# ---------------------------------------------------------------------------


def test_derivations_never_read_the_held_out_target(monkeypatch):
    """
    Every ``derive_*`` function must run with the target lookup disabled.

    This is the invariant that makes the leave-one-out number genuinely
    held out rather than a restatement of the answer key.
    """

    def _boom(module: str, case_id: str) -> float:
        raise AssertionError(
            f"derivation read the held-out official target for {module}/{case_id}"
        )

    monkeypatch.setattr(loo, "official_target", _boom)

    derived = []
    for case_id in ESTATE_TAX_VALIDATION_SCENARIOS:
        derived.append(derive_estate_annual(case_id))
    for case_id in AMT_VALIDATION_SCENARIOS_COMPARE:
        derived.append(derive_amt_annual(case_id))
    for case_id in TAX_CREDIT_VALIDATION_SCENARIOS:
        derived.append(derive_credit_annual(case_id))
    for case_id in TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE:
        derived.append(derive_expenditure_annual(case_id))

    # At least one real derivation came out of each module, so the test is
    # not vacuously passing on a wall of Nones. It was 13 until lane
    # REVIEW-todays-law took the constant off two estate rows.
    assert sum(1 for d in derived if d is not None) >= 11


def test_derived_annuals_are_independent_of_the_target(monkeypatch):
    """Perturbing a published target must not move its LOO derivation."""
    before = derive_credit_annual("biden_ctc_2021")
    assert before is not None
    scenario = TAX_CREDIT_VALIDATION_SCENARIOS["biden_ctc_2021"]
    monkeypatch.setitem(
        TAX_CREDIT_VALIDATION_SCENARIOS,
        "biden_ctc_2021",
        {**scenario, "expected_10yr": scenario["expected_10yr"] * 2},
    )
    assert derive_credit_annual("biden_ctc_2021") == before


# ---------------------------------------------------------------------------
# Coverage and classification
# ---------------------------------------------------------------------------


def test_every_module_with_three_benchmarks_is_classified(suite):
    covered = {report.module for report in suite.reports}
    assert covered == set(MODULES_WITH_THREE_PLUS)
    for module, registry in MODULES_WITH_THREE_PLUS.items():
        assert len(registry) >= 3, f"{module} should have >= 3 benchmarks"
        report = next(r for r in suite.reports if r.module == module)
        assert {c.case_id for c in report.cases} == set(registry)


def test_every_case_has_a_derivation_kind(suite):
    for case in suite.cases:
        assert case.derivation in VALID_DERIVATIONS
        assert case.policy_name
        assert case.official_10yr != 0


def test_non_derivable_cases_carry_a_reason(suite):
    excluded = suite.excluded_cases
    assert excluded, "expected at least one non-cross-validatable case"
    for case in excluded:
        assert case.derivation == DERIVATION_NONE
        assert case.exclusion_reason
        assert case.percent_error is None


def test_leakage_guard_excludes_target_restating_constants(suite):
    """
    Cases whose 'base data' is the published target restated are excluded.

    ``repeal_corporate_amt`` ($22B/yr vs $220B) and ``eliminate_step_up``
    ($50B/yr vs $500B) both fail this check by construction. ``expand_niit``
    is excluded by hand: it repeats the CBO estimate it is compared with.
    """
    excluded_ids = {c.case_id for c in suite.excluded_cases}
    assert {"expand_niit", "repeal_corporate_amt", "eliminate_step_up"} <= excluded_ids


def test_the_social_security_cap_rows_have_nothing_to_hold_out(suite):
    """The three cap rows are scored from the pay above the maximum, with no fitted constant.

    They were refitted from one another until lane REVIEW-SS-cap, through a
    wage table whose points had been anchored to these same three targets. The
    held-out score is now the scored one, so a fitted constant coming back on
    any of the three breaks the equality below or the empty calibration set.
    """
    report = next(r for r in suite.reports if r.module == "Payroll")
    cases = {c.case_id: c for c in report.included_cases}
    assert set(cases) == {"ss_cap_90_pct", "ss_donut_250k", "ss_eliminate_cap"}
    for case_id, case in cases.items():
        scenario = PAYROLL_TAX_VALIDATION_SCENARIOS[case_id]
        policy = scenario["policy_factory"](**scenario.get("kwargs", {}))
        assert policy.annual_revenue_change_billions is None, case_id
        assert case.derivation == DERIVATION_STRUCTURAL, case_id
        assert case.calibration_set == (), case_id
        assert case.derived_annual is None, case_id
        assert case.loo_10yr == case.calibrated_10yr, case_id
        assert case.loo_10yr == pytest.approx(
            validate_payroll_policy(case_id, verbose=False).model_10yr
        ), case_id


def test_the_receipts_estate_rows_have_nothing_to_hold_out(suite):
    """The 2021 bill and the repeal are scored from receipts and published counts.

    Both had an annual amount fitted to their target until lane
    REVIEW-todays-law. The held-out score is now the scored one.
    """
    report = next(r for r in suite.reports if r.module == "Estate")
    cases = {c.case_id: c for c in report.included_cases}
    for case_id in ("biden_estate_reform", "eliminate_estate_tax"):
        case = cases[case_id]
        assert case.derivation == DERIVATION_STRUCTURAL, case_id
        assert case.calibration_set == (), case_id
        assert case.derived_annual is None, case_id
        assert case.loo_10yr == case.calibrated_10yr, case_id
        assert case.loo_10yr == pytest.approx(
            validate_estate_policy(case_id, verbose=False).model_10yr
        ), case_id


def test_only_a_row_with_a_typed_in_amount_has_something_held_out(suite):
    """Everywhere else the held-out score is the scored one, and the report says so.

    Lane REVIEW-older-figures took the amount off six rows that each had been set
    to reach a figure since replaced: the extension of the AMT relief, two
    credits, the mortgage deduction and the two older SALT rows.
    """
    held_out = {c.case_id: c for c in suite.held_out_cases}
    assert set(held_out) == ROWS_WITH_A_TYPED_IN_AMOUNT
    for case in suite.included_cases:
        if case.case_id in held_out:
            continue
        assert case.derived_annual is None, case.case_id
        # The capital-gains rows share one published set of elasticities, and
        # each names the other two as the rows that share it.
        if case.module != "CapitalGains":
            assert case.calibration_set == (), case.case_id
        assert case.loo_10yr == pytest.approx(case.calibrated_10yr), case.case_id

    # The policy itself says whether an amount is typed in, so one that comes back
    # sends its row through the derived path again.
    for module, registry in MODULES_WITH_THREE_PLUS.items():
        if module == "CapitalGains":
            continue
        for case_id in registry:
            if case_id in {c.case_id for c in suite.included_cases}:
                typed_in = loo._calibrated_annual(registry, case_id) is not None
                assert typed_in == (case_id in held_out), case_id

    payload = suite.to_dict()
    assert payload["n_held_out"] == len(held_out)
    assert payload["held_out_mean_abs_percent_error"] == pytest.approx(
        sum(c.abs_percent_error for c in held_out.values()) / len(held_out)
    )


def test_rows_that_never_had_a_constant_stay_out_of_the_held_out_mean(suite):
    """A row with no constant to leave out would lower the mean and test nothing."""
    cases = {c.case_id: c for c in suite.cases}
    included = {c.case_id for c in suite.included_cases}
    assert loo.NEVER_FITTED_CASES == {
        "amt_repeal_current_law",
        "ctc_2021_current_law",
        "eitc_childless_2021_indexed",
        "employer_health_limit_median",
        "gains_at_death_no_exemption",
        "salt_cap_repeal_current_law",
        "tpc2026_american_family_act",
    }
    for case_id in loo.NEVER_FITTED_CASES:
        assert case_id not in included, case_id
        assert cases[case_id].derivation == DERIVATION_NONE, case_id
        assert "nothing to hold out" in cases[case_id].exclusion_reason, case_id


def test_calibration_set_excludes_the_held_out_case(suite):
    for case in suite.cases:
        assert case.case_id not in case.calibration_set


# ---------------------------------------------------------------------------
# Capital gains — frozen elasticities
# ---------------------------------------------------------------------------


def test_frozen_capital_gains_scores_every_case_that_counts(suite):
    """Two of the three. The withdrawn one repeats an option check and is in no average."""
    report = next(r for r in suite.reports if r.module == "CapitalGains")
    assert len(report.included_cases) == 2
    (withdrawn,) = report.excluded_cases
    assert withdrawn.case_id == "cbo_2pp_all_brackets"
    assert "withdrawn" in withdrawn.exclusion_reason
    for case in report.included_cases:
        assert case.loo_10yr is not None
        assert case.percent_error is not None


def test_frozen_params_are_the_dataclass_defaults():
    defaults = CapitalGainsPolicy(
        name="probe",
        description="probe",
        policy_type=PolicyType.CAPITAL_GAINS_TAX,
    )
    for field_name, value in FROZEN_CAPITAL_GAINS_PARAMS.items():
        assert getattr(defaults, field_name) == value


def test_frozen_run_matches_the_production_run_now_the_tuples_are_gone(suite):
    """The tuples this comparison existed to expose have been deleted.

    Before Wave 2's L1 the three scenarios each carried their own
    elasticity/lock-in tuple, and freezing one set changed every score - which
    is what made the LOO number informative. Now the scenarios are structural
    only, so the frozen run and the production run are the same run, and the
    whole module scores out-of-sample by construction. That equality is the
    property worth guarding: if it ever breaks, a per-case behavioural
    parameter has come back.
    """
    report = next(r for r in suite.reports if r.module == "CapitalGains")
    assert report.included_cases
    for case in report.included_cases:
        assert case.loo_10yr == pytest.approx(case.calibrated_10yr)


def test_donor_matrix_is_square_and_complete():
    matrix = capital_gains_donor_matrix()
    counted = set(CAPITAL_GAINS_VALIDATION_SCENARIOS) - {"cbo_2pp_all_brackets"}
    assert set(matrix) == counted
    for row in matrix.values():
        assert set(row) == counted


# ---------------------------------------------------------------------------
# Aggregation
# ---------------------------------------------------------------------------


def test_aggregate_excludes_non_derivable_cases(suite):
    included = suite.included_cases
    excluded = suite.excluded_cases
    assert len(included) + len(excluded) == len(suite.cases)
    assert all(c.abs_percent_error is not None for c in included)

    expected_mean = sum(c.abs_percent_error for c in included) / len(included)
    assert suite.mean_abs_percent_error == pytest.approx(expected_mean)
    assert suite.within_15pct == sum(
        1 for c in included if c.abs_percent_error <= 15.0
    )


def test_aggregate_payload_reports_both_counts(suite):
    payload = suite.to_dict()
    assert payload["tier"] == "Tier 2 (leave-one-out)"
    assert payload["n_included"] == len(suite.included_cases)
    assert payload["n_not_cross_validatable"] == len(suite.excluded_cases)


def test_loo_is_materially_worse_than_by_construction(suite):
    """
    The whole point: the held-out error must exceed the by-construction one.

    If this ever flips, either a target leaked into a derivation or the
    by-construction scorecard regressed.
    """
    included = suite.included_cases
    by_construction = [
        abs((c.calibrated_10yr - c.official_10yr) / c.official_10yr) * 100
        for c in included
    ]
    mean_by_construction = sum(by_construction) / len(by_construction)
    assert suite.mean_abs_percent_error > mean_by_construction

    # Where an amount was typed in to reach the figure its row is compared with,
    # the scored gap is bookkeeping. Two kinds of row are left out here and stay
    # in the average above: one whose target has moved since, and
    # ``cap_charitable``, whose score moved when lane H7 sourced the size of the
    # response to it.
    fitted = [
        abs((c.calibrated_10yr - c.official_10yr) / c.official_10yr) * 100
        for c in suite.held_out_cases
        if not target_was_revised(c.case_id) and c.case_id != "cap_charitable"
    ]
    assert len(fitted) == 4, [c.case_id for c in suite.held_out_cases]
    assert sum(fitted) / len(fitted) < 1.0

    # Undo two later changes and `cap_charitable`'s constant reproduces its target to
    # bookkeeping precision: the magnitude H7 sourced, and the 40% of the first year's
    # tax that arrives a year late. So the 15.6% is those two and nothing else. A
    # later lane that retunes the constant to close it fails here.
    from fiscal_model.scoring import FiscalPolicyScorer
    from fiscal_model.tax_expenditures_factory import create_cap_charitable_deduction

    cap = create_cap_charitable_deduction(start_year=2025)
    share = cap.resolved_offset_magnitude()
    result = FiscalPolicyScorer(start_year=2025).score_policy(cap, dynamic=False)
    late = float((result.tax_years.response - result.tax_years.static).sum()) - float(
        result.final_deficit_effect.sum()
    )
    charitable = [c for c in included if c.case_id == "cap_charitable"]
    assert charitable, [c.case_id for c in included]
    for case in charitable:
        assert case.calibrated_10yr == pytest.approx(float(result.final_deficit_effect.sum()))
        as_fitted = (case.calibrated_10yr + late) * (1.0 + 0.40) / (1.0 + share)
        assert abs((as_fitted - case.official_10yr) / case.official_10yr) * 100 < 1.0


# ---------------------------------------------------------------------------
# No drift between the LOO harness and the production runners
# ---------------------------------------------------------------------------


def test_harness_reproduces_the_by_construction_score():
    """
    Feeding the calibrated annual back through the LOO harness must reproduce
    the by-construction number exactly — proof that the LOO path differs from
    the scorecard path in exactly one input.
    """
    for registry, runner, case_id in (
        (TAX_CREDIT_VALIDATION_SCENARIOS, validate_credit_policy, "biden_ctc_2021"),
        (
            TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE,
            validate_expenditure_policy,
            "cap_employer_health",
        ),
    ):
        calibrated_annual = loo._calibrated_annual(registry, case_id)
        assert calibrated_annual is not None, case_id
        replayed = loo._score_with_annual(registry, runner, case_id, calibrated_annual)
        direct = runner(case_id, verbose=False)
        assert replayed.model_10yr == pytest.approx(direct.model_10yr)
        assert replayed.percent_difference == pytest.approx(direct.percent_difference)


def test_zero_derivation_is_reported_not_silently_dropped(monkeypatch):
    """
    A rule that runs and returns 0.0 is a *derivation*, not an absent one.

    Dropping it would hide the misconfiguration this suite exists to surface,
    so it must reach the aggregate as a ~100% error. Only an expenditure type
    with no JCT base-table entry at all is non-derivable.
    """
    monkeypatch.setitem(
        JCT_TAX_EXPENDITURES,
        "charitable",
        {**JCT_TAX_EXPENDITURES["charitable"], "annual_cost": 0.0},
    )
    derived = derive_expenditure_annual("cap_charitable")
    assert derived == 0.0, "a rule that ran and produced 0.0 must not return None"

    report = loo.run_tax_expenditure_loo()
    case = next(c for c in report.cases if c.case_id == "cap_charitable")
    assert case.included is True
    assert case.abs_percent_error == pytest.approx(100.0)


def test_missing_base_table_entry_is_not_cross_validatable(monkeypatch):
    """No base-table entry at all is the only non-derivable expenditure case."""
    # Drop the type -> key mapping so get_expenditure_data() falls through to
    # its "charitable" default, then drop that too, leaving an empty base.
    monkeypatch.delitem(TAX_EXPENDITURE_DATA_KEYS, TaxExpenditureType.CHARITABLE)
    monkeypatch.delitem(JCT_TAX_EXPENDITURES, "charitable")

    assert derive_expenditure_annual("cap_charitable") is None

    report = loo.run_tax_expenditure_loo()
    case = next(c for c in report.cases if c.case_id == "cap_charitable")
    assert case.included is False
    assert case.derivation == DERIVATION_NONE
    assert "base-table" in case.exclusion_reason
