"""
Tests for multi-model pilot capability matrix and specialized preset wiring.
"""

from __future__ import annotations

import importlib
import pkgutil
import re
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

import api
import fiscal_model
from fiscal_model import preset_ids
from fiscal_model.corporate import create_biden_corporate_rate_only
from fiscal_model.credits import create_biden_ctc_2021, create_biden_eitc_childless
from fiscal_model.distribution_effects import policy_to_microsim_reforms
from fiscal_model.distribution_laws import first_year_in_force, policy_to_microsim_law
from fiscal_model.models.capabilities import (
    CBO_ENGINE,
    FAMILY_BY_CLASS,
    TPC_ENGINE,
    comparable_across_default_pilots,
    engine_support_matrix,
    policy_family,
    support_label,
    tpc_support,
)
from fiscal_model.models.comparison import (
    UnsupportedModelPolicyError,
    compare_policy_models,
)
from fiscal_model.payroll import create_ss_donut_hole
from fiscal_model.policies import CapitalGainsPolicy, Policy, PolicyType, TaxPolicy
from fiscal_model.preset_handler import create_policy_from_preset
from fiscal_model.tax_expenditures import (
    create_cap_charitable_deduction,
    create_eliminate_mortgage_deduction,
    create_eliminate_salt_deduction,
    create_keep_raised_salt_cap,
    create_repeal_salt_cap,
)
from fiscal_model.ui.tabs import multi_model
from fiscal_model.yearly_policy import YearlyTaxPolicy


def test_income_tax_is_comparable_across_default_pilots():
    policy = TaxPolicy(
        name="Top rate +1pp",
        description="",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.01,
        affected_income_threshold=400_000,
    )
    assert policy_family(policy) == "income_tax"
    assert support_label(policy) == "CBO+TPC"
    assert comparable_across_default_pilots(policy) is True


def test_corporate_is_cbo_only_with_explicit_tpc_reason():
    policy = create_biden_corporate_rate_only()
    assert policy_family(policy) == "corporate"
    assert support_label(policy) == "CBO only"
    support = tpc_support(policy)
    assert support.supported is False
    assert support.reason.startswith("Corporations pay this tax, and the pilot")


def test_payroll_donut_is_cbo_only():
    policy = create_ss_donut_hole()
    assert policy_family(policy) == "payroll"
    assert support_label(policy) == "CBO only"
    assert tpc_support(policy).supported is False


def test_ctc_and_eitc_map_to_microsim_reforms():
    ctc = create_biden_ctc_2021()
    eitc = create_biden_eitc_childless()
    assert "ctc_amount" in policy_to_microsim_reforms(ctc)
    # A childless expansion moves the childless schedule only; it used to be
    # mapped to a single multiplier over all four child counts.
    assert "eitc_childless_max_credit" in policy_to_microsim_law(eitc, 2024).reform
    assert support_label(ctc) == "CBO+TPC"
    # Its score is already the sum over these families, so a second estimate would be the score again.
    assert support_label(eitc) == "CBO only"
    assert "this would be the score again" in tpc_support(eitc).reason


def test_a_capital_gains_rate_change_is_declined_for_want_of_a_response():
    """It has a "Who pays" table, but a ten-year figure with no response would mislead."""
    policy = CapitalGainsPolicy(
        name="gains",
        description="",
        policy_type=PolicyType.CAPITAL_GAINS_TAX,
        rate_change=0.05,
        affected_income_threshold=1_000_000,
    )
    support = tpc_support(policy)
    assert support.supported is False
    assert "how many gains people then choose to sell" in support.reason
    assert "nobody changes what they do" in support.reason


def test_ending_the_exemption_at_death_is_not_called_a_rate_change():
    """It changes no rate; the page said "A capital-gains rate change depends mostly on..."."""
    policy, _ = api._build_preset_policy(preset_ids.resolve_preset("step-up-basis-eliminate"))
    reason = tpc_support(policy).reason
    assert reason == "The household data does not record gains that people still hold when they die."


#: What only a developer would write in the table a reader sees.
JARGON = re.compile(r"\w+Policy\b|microsim|microdata|TCJA|OASDI|GILTI|FDII|NIIT|SALT|sprint|\(|/")


def test_every_proposal_the_pilot_skips_says_why_in_one_plain_sentence():
    """23 pages printed a class name: "25% Auto Tariff (TariffPolicy) does not map onto ..."."""
    skipped = 0
    for label, preset_id in preset_ids.PRESET_ID_BY_LABEL.items():
        if preset_id == "custom-policy":
            continue
        policy, _ = api._build_preset_policy(label)
        support = tpc_support(policy)
        if support.supported:
            continue
        skipped += 1
        assert support.reason.endswith("."), preset_id
        assert not JARGON.search(support.reason), f"{preset_id}: {support.reason}"
        assert "has not been set up for this" not in support.reason, preset_id
    assert skipped >= 45


def _policy_classes() -> set[type]:
    """Every kind of proposal.

    A name with a leading underscore is part of another kind's method, a class in
    ``validation/`` prices a comparison that has no page, and ``YearlyTaxPolicy`` is what
    others build on and scores nothing by itself.
    """
    for module in pkgutil.iter_modules(fiscal_model.__path__):
        if not module.ispkg:
            importlib.import_module(f"fiscal_model.{module.name}")
    importlib.import_module("fiscal_model.social_security.options")
    found: set[type] = set()
    todo = [Policy]
    while todo:
        for cls in todo.pop().__subclasses__():
            if cls.__module__.startswith("fiscal_model.") and cls not in found:
                found.add(cls)
                todo.append(cls)
    return {
        cls
        for cls in found
        if not cls.__name__.startswith("_")
        and cls is not YearlyTaxPolicy
        and not cls.__module__.startswith("fiscal_model.validation.")
    }


def test_every_policy_class_has_a_family():
    """Tariffs, climate and drug prices sat here under class names that do not exist."""
    assert {cls.__name__ for cls in _policy_classes()} == set(FAMILY_BY_CLASS)


def test_a_proposal_that_changes_nothing_in_the_pilots_year_is_declined():
    """The raised SALT cap is already law through 2029, so 2026 would read $0."""
    policy = create_keep_raised_salt_cap()
    support = tpc_support(policy, year=2026)
    assert support.supported is False
    assert support.reason == (
        "This proposal changes nothing before 2030, and the pilot looks only at 2026."
    )
    assert tpc_support(policy, year=2030, has_deductions=True).supported is True
    assert tpc_support(create_repeal_salt_cap(), year=2026, has_deductions=True).supported is True


@pytest.mark.parametrize(
    ("create", "what"),
    [
        (create_repeal_salt_cap, "state and local taxes"),
        (create_eliminate_salt_deduction, "state and local taxes"),
        (create_eliminate_mortgage_deduction, "mortgage interest"),
        (create_cap_charitable_deduction, "charitable gifts"),
    ],
)
def test_the_list_declines_what_the_pilot_itself_would_refuse(create, what):
    """The list said that both models score these, and the second one then refused to."""
    policy = create(start_year=2026)
    assert support_label(policy) == "CBO only"
    assert tpc_support(policy).reason == f"The household data does not record {what}."


def test_credits_that_end_in_2027_are_declined_because_of_the_data():
    """The start in 2027 is no reason, because no year is one the pilot could run."""
    for preset_id in ("clean-energy-credits-end", "clean-energy-credits-halve"):
        policy, _ = api._build_preset_policy(preset_ids.label_for_preset_id(preset_id), start_year=2026)
        assert first_year_in_force(policy) == 2027
        assert tpc_support(policy, year=2026).reason.startswith("These credits depend on what is built")


def test_a_payroll_tax_that_starts_later_is_declined_because_it_is_a_payroll_tax():
    """The rate of 13.4% starts to rise in 2028, and no year is one the pilot could run."""
    policy, _ = api._build_preset_policy(
        preset_ids.label_for_preset_id("ss-payroll-rate-13-4"), start_year=2026
    )
    assert first_year_in_force(policy) == 2028
    for year in (2026, 2028):
        support = tpc_support(policy, year=year)
        assert support.supported is False
        assert support.reason == (
            "This is a payroll tax, and the pilot works out only the income tax that households pay."
        )


def test_engine_support_matrix_default_engines():
    policy = create_biden_corporate_rate_only()
    rows = engine_support_matrix(policy)
    by_name = {row.engine: row for row in rows}
    assert by_name[CBO_ENGINE].supported is True
    assert by_name[TPC_ENGINE].supported is False


def test_compare_corporate_collects_tpc_as_not_representable():
    class CBOStub:
        name = CBO_ENGINE

        def score(self, policy):
            return SimpleNamespace(
                model_name=self.name,
                policy_name=policy.name,
                ten_year_cost=-1350.0,
                annual_effects=[-135.0] * 10,
                metadata={"methodology": "stub", "confidence_label": "calibrated"},
            )

    class TPCStub:
        name = TPC_ENGINE

        def score(self, policy):
            support = tpc_support(policy)
            assert support.supported is False
            raise UnsupportedModelPolicyError(support.reason)

    policy = create_biden_corporate_rate_only()
    bundle = compare_policy_models(policy, [CBOStub(), TPCStub()], continue_on_error=True)
    assert len(bundle.results) == 1
    assert bundle.results[0].model_name == CBO_ENGINE
    assert TPC_ENGINE in bundle.errors
    assert bundle.errors[TPC_ENGINE].startswith("Corporations pay this tax")


@pytest.mark.parametrize(
    "preset,family",
    [
        ({"is_corporate": True, "corporate_type": "biden_28"}, "corporate"),
        ({"is_credit": True, "credit_type": "biden_ctc_2021"}, "credit"),
        ({"is_payroll": True, "payroll_type": "donut_250k"}, "payroll"),
    ],
)
def test_create_policy_from_preset_builds_specialized_families(preset, family):
    policy = create_policy_from_preset(preset)
    assert policy is not None
    assert policy_family(policy) == family


def test_multi_model_tab_labels_corporate_as_cbo_only(monkeypatch):
    st = MagicMock()
    st.selectbox.side_effect = lambda label, options, **kwargs: options[0]
    st.spinner.return_value.__enter__ = lambda *a, **k: None
    st.spinner.return_value.__exit__ = lambda *a, **k: False
    st.expander.return_value.__enter__ = lambda *a, **k: st
    st.expander.return_value.__exit__ = lambda *a, **k: False

    corporate = create_biden_corporate_rate_only()

    monkeypatch.setattr(
        multi_model,
        "_build_policy",
        lambda **kwargs: corporate,
    )
    monkeypatch.setattr(
        multi_model,
        "build_default_comparison_models",
        lambda *a, **k: [],
    )

    def fake_compare(policy, models, continue_on_error=True):
        del models, continue_on_error
        from fiscal_model.models.base import ModelResult
        from fiscal_model.models.comparison import ComparisonBundle

        bundle = ComparisonBundle(policy_name=policy.name)
        bundle.results.append(
            ModelResult(
                model_name=CBO_ENGINE,
                policy_name=policy.name,
                ten_year_cost=-1350.0,
                annual_effects=[-135.0] * 10,
                metadata={"methodology": "stub", "confidence_label": "calibrated"},
            )
        )
        bundle.errors[TPC_ENGINE] = tpc_support(policy).reason
        bundle.error_kinds[TPC_ENGINE] = "not_representable"
        return bundle

    monkeypatch.setattr(multi_model, "compare_policy_models", fake_compare)

    multi_model.render_multi_model_tab(
        st,
        is_spending=False,
        preset_policies={
            "Biden Corporate 21%→28% (CBO: -$1.35T)": {
                "is_corporate": True,
                "corporate_type": "biden_rate",
            }
        },
        tax_policy_cls=TaxPolicy,
        policy_type_income_tax=PolicyType.INCOME_TAX,
        fiscal_policy_scorer_cls=lambda **kwargs: None,
        data_year=2022,
        use_real_data=False,
    )

    select_calls = [c for c in st.selectbox.call_args_list]
    assert select_calls
    options = select_calls[0].kwargs.get("options") or select_calls[0].args[1]
    assert any("CBO only" in opt for opt in options)

    info_texts = [str(c.args[0]) for c in st.info.call_args_list]
    assert any("Only one default pilot" in text for text in info_texts)

    markdown_texts = [str(c.args[0]) for c in st.markdown.call_args_list]
    assert any("Not representable" in text for text in markdown_texts)
