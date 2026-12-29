"""
Pytest fixtures for fiscal policy calculator tests.
"""

import shutil
import sys
from pathlib import Path
from uuid import uuid4

import numpy as np
import pytest

from fiscal_model.distribution import DistributionalEngine
from fiscal_model.edition import on_edition
from fiscal_model.policies import PolicyType, TaxPolicy

TEST_OUTPUT_DIR = Path(__file__).parent.parent / "test_output"
TEST_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
(TEST_OUTPUT_DIR / "tmp").mkdir(parents=True, exist_ok=True)


@pytest.fixture
def tmp_path():
    """Repo-local replacement for pytest's temp fixture on locked-down Windows setups."""
    temp_dir = TEST_OUTPUT_DIR / "tmp" / f"tmp_{uuid4().hex}"
    temp_dir.mkdir(parents=True, exist_ok=False)
    try:
        yield temp_dir
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture(autouse=True)
def _requests_of_other_tests_do_not_count():
    """Start each test with an empty count of requests to the API.

    The limit of requests a minute is kept for the whole process, and every test
    client is the same caller to it. Without this, a test that asks the API for
    something is refused when enough other tests did so in the minute before.
    """
    security = sys.modules.get("fiscal_model.api_security")
    if security is not None:
        security.reset_limiter()


@pytest.fixture
def february_2026():
    """CBO's February 2026 projection, whatever edition the site is on.

    For a test whose expected figure was worked out on that projection. A module
    where every test is one asks for it once, with ``pytestmark``.
    """
    with on_edition("cbo_feb_2026"):
        yield


# =============================================================================
# POLICY FIXTURES
# =============================================================================

@pytest.fixture
def basic_tax_policy():
    """Basic income tax policy for testing."""
    return TaxPolicy(
        name="Test Tax Increase",
        description="2.6pp increase on income above $400K",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=0.026,
        affected_income_threshold=400_000,
    )


@pytest.fixture
def tax_cut_policy():
    """Tax cut policy for testing."""
    return TaxPolicy(
        name="Test Tax Cut",
        description="2pp cut for all income",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=-0.02,
        affected_income_threshold=0,
    )


@pytest.fixture
def middle_class_policy():
    """Middle class targeted policy."""
    return TaxPolicy(
        name="Middle Class Cut",
        description="1pp cut for income $50K-$200K",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=-0.01,
        affected_income_threshold=50_000,
    )


# =============================================================================
# ENGINE FIXTURES
# =============================================================================

@pytest.fixture
def distribution_engine():
    """Distributional analysis engine."""
    return DistributionalEngine(data_year=2022)


# =============================================================================
# DATA FIXTURES
# =============================================================================

@pytest.fixture
def sample_macro_scenario():
    """Sample macro scenario for testing."""
    from fiscal_model.models import MacroScenario

    return MacroScenario(
        name="Test Scenario",
        description="Test tax cut scenario",
        start_year=2025,
        horizon_years=10,
        receipts_change=np.array([-100.0] * 10),  # $100B/yr tax cut
        outlays_change=np.zeros(10),
    )


@pytest.fixture
def spending_scenario():
    """Sample spending scenario for testing."""
    from fiscal_model.models import MacroScenario

    return MacroScenario(
        name="Spending Increase",
        description="Test spending scenario",
        start_year=2025,
        horizon_years=10,
        receipts_change=np.zeros(10),
        outlays_change=np.array([50.0] * 10),  # $50B/yr spending increase
    )
