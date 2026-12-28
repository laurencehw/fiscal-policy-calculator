"""What is left of the library's older economic model: messages that say where to look.

Until December 2026 ``score_policy(dynamic=True)`` ran ``EconomicModel``, a second answer to
what a proposal does to the economy, with numbers of its own that had no source. No page used
it. The view of ``fiscal_model/dynamic_view.py`` is the only one now, and somebody who still
calls the older engine has to be told so, because a run that gave the score without the
economy would look like an answer.
"""

from __future__ import annotations

import importlib
import re

import numpy as np
import pytest

import fiscal_model
from fiscal_model import FiscalPolicyScorer, PolicyType, TaxPolicy, economics, models
from fiscal_model.models import macro_adapter_conversion
from fiscal_model.policies import PolicyPackage
from fiscal_model.scoring_engine import NO_DYNAMIC_RUN, quick_score

START_YEAR = 2026


def _tax() -> TaxPolicy:
    return TaxPolicy(
        name="A higher top rate",
        description="+2.6 points above $400,000",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.026,
        affected_income_threshold=400_000,
        start_year=START_YEAR,
    )


@pytest.fixture(scope="module")
def scorer() -> FiscalPolicyScorer:
    return FiscalPolicyScorer(start_year=START_YEAR)


@pytest.mark.parametrize(
    "run",
    [
        lambda scorer: scorer.score_policy(_tax(), dynamic=True),
        lambda scorer: scorer.score_package(PolicyPackage("One tax", "", [_tax()]), dynamic=True),
        lambda scorer: quick_score(_tax(), dynamic=True),
    ],
    ids=["score_policy", "score_package", "quick_score"],
)
def test_a_dynamic_run_is_refused(scorer, run) -> None:
    with pytest.raises(ValueError, match=re.escape(NO_DYNAMIC_RUN)):
        run(scorer)


def test_the_message_names_a_function_that_works(scorer) -> None:
    named = re.search(r"([\w.]+)\(policy, result\)", NO_DYNAMIC_RUN)
    assert named
    module, function = named.group(1).rsplit(".", 1)
    policy = _tax()
    result = scorer.score_policy(policy)
    view, _macro = getattr(importlib.import_module(module), function)(policy, result)
    assert view.conventional == pytest.approx(result.total_10_year_cost)
    assert view.dynamic_total != pytest.approx(result.total_10_year_cost, abs=1.0)


def test_saying_no_is_the_same_as_saying_nothing(scorer) -> None:
    """About 250 calls in this repository say ``dynamic=False``."""
    plain, said_no = scorer.score_policy(_tax()), scorer.score_policy(_tax(), dynamic=False)
    np.testing.assert_array_equal(plain.final_deficit_effect, said_no.final_deficit_effect)
    np.testing.assert_array_equal(plain.low_estimate, said_no.low_estimate)
    np.testing.assert_array_equal(plain.high_estimate, said_no.high_estimate)


def test_a_score_is_the_direct_effect_and_the_behavioral_response(scorer) -> None:
    result = scorer.score_policy(_tax())
    np.testing.assert_allclose(
        result.final_deficit_effect, result.static_deficit_effect + result.behavioral_offset
    )
    assert not hasattr(result, "dynamic_effects")
    assert not hasattr(result, "revenue_feedback_10yr")


@pytest.mark.parametrize(
    ("module", "name", "instead"),
    [
        (economics, "EconomicModel", "run_dynamic_view"),
        (economics, "DynamicEffects", "run_dynamic_view"),
        (economics, "EconomicConditions", "run_dynamic_view"),
        (macro_adapter_conversion, "policy_to_scenario", "build_macro_scenario"),
    ],
    ids=lambda value: value if isinstance(value, str) else "",
)
def test_an_old_name_says_what_to_use(module, name, instead) -> None:
    with pytest.raises(ImportError, match=rf"^{name} was removed .*dynamic_view\.{instead}\("):
        getattr(module, name)
    assert callable(getattr(importlib.import_module("fiscal_model.dynamic_view"), instead))


def test_the_message_reaches_an_import_statement() -> None:
    with pytest.raises(ImportError, match="run_dynamic_view"):
        exec("from fiscal_model.economics import EconomicModel", {})
    with pytest.raises(ImportError, match="build_macro_scenario"):
        exec("from fiscal_model.models.macro_adapter_conversion import policy_to_scenario", {})


@pytest.mark.parametrize("module", [economics, macro_adapter_conversion])
def test_any_other_name_is_simply_missing(module) -> None:
    assert not hasattr(module, "SomethingElse")


@pytest.mark.parametrize("package", [fiscal_model, models])
def test_every_name_that_a_package_offers_is_there(package) -> None:
    assert [name for name in package.__all__ if not hasattr(package, name)] == []
    assert not {*economics.REMOVED, "policy_to_scenario"} & set(package.__all__)
