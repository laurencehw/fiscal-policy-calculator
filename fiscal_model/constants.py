"""
Constants read by more than one part of the library.

Most of them fall into three groups, and none of the groups comes from one
published table:

- the parameters of ``EconomicModel`` (``economics.py``), the library's older
  dynamic engine. It runs only under ``score_policy(dynamic=True)``. The website,
  the API and the Ask assistant report ``dynamic_view.py`` instead, whose
  parameters are in ``models/macro_adapter_frbus.py``;
- the growth rates and ratios that rebuild the budget lines of CBO's February
  2024 projection, the one edition with no transcribed budget table;
- the library's low and high estimates (``scoring_engine.uncertainty_bounds``).

Each policy module keeps its own parameters. ``parameter_registry.py`` lists the
ones behind the website's scores with their sources, and the website's
Parameters page prints that list.
"""

# =============================================================================
# EconomicModel: multipliers
# =============================================================================
# The module's own round figures for an economy close to its potential.
# EconomicModel raises them in a recession or when interest rates are at zero, and
# lowers them when debt is high or the economy is above potential. The papers it
# cites support the direction of those changes, not their size.
SPENDING_MULTIPLIER_BASE = 1.0       # Output per dollar of spending, first year
TAX_MULTIPLIER_BASE = 0.5            # Output per dollar of a tax cut, first year
TRANSFER_MULTIPLIER_BASE = 0.8       # Output per dollar of transfers, first year
SPENDING_MULTIPLIER_DECAY = 0.7      # Share of the effect left after each year

# =============================================================================
# EconomicModel: labor, capital and interest rates
# =============================================================================
# The module's own figures again. No document is cited for any of the four.
LABOR_SUPPLY_ELASTICITY = 0.15       # Percent of labor supply per point of the tax rate
CAPITAL_ELASTICITY = 0.25            # Capital stock per unit of after-tax return, after five years
CROWDING_OUT_BASE = 0.03             # Points of interest rates per $100 billion of added debt
# Investment, as a fraction, per point of interest rates. One point halves it, which
# is so strong that a lasting rise in spending ends up lowering output.
INVESTMENT_ELASTICITY = -0.5

# Employment, in thousands of jobs, that moves one for one with output: 1% of
# output is 1% of 150 million jobs. Ball, Leigh & Loungani (2017) find about half
# as much for the United States (0.54% of employment per 1% of output).
JOBS_PER_GDP_PERCENT = 150_000

# =============================================================================
# Shares of output, and revenue from extra output
# =============================================================================
LABOR_SHARE = 0.65                   # Labor's share of output (BLS); shown on the Parameters page
CAPITAL_SHARE = 0.35                 # Capital's share; also read by supply_channel.py
MARGINAL_REVENUE_RATE = 0.25         # Federal revenue per extra dollar of output; also trade.py

# =============================================================================
# CBO's February 2024 projection, rebuilt (baseline.py)
# =============================================================================
# CBO's data repository has no budget table for this edition, so its budget lines
# start from a share of GDP and grow at a flat rate. These are round figures, not
# transcribed ones. The January 2025 and February 2026 editions are CBO's own
# tables and read nothing here.
BASELINE_GROWTH = {
    "bracket_creep_premium": 0.003,   # Added to GDP growth for the individual income tax
    "corporate_profit_premium": 0.01, # Only if an edition's receipts file is missing
    "social_security": 0.05,
    "medicare": 0.06,
    "medicaid": 0.05,
    "other_mandatory": 0.03,
    "defense": 0.02,
    "nondefense": 0.01,
    "other_revenue": 0.02,
}

GDP_RATIOS = {
    "payroll_tax_to_gdp": 0.06,
    "other_revenue_to_gdp": 0.014,    # Estate and gift tax, excise taxes, customs
    "social_security_to_gdp": 0.053,
    "medicare_to_gdp": 0.032,
    "medicaid_to_gdp": 0.021,
    "other_mandatory_to_gdp": 0.032,
    "defense_to_gdp": 0.032,
    "nondefense_to_gdp": 0.026,
    "debt_to_gdp": 0.98,              # Also the starting debt in models/olg/simple.py
    "income_tax_to_gdp": 0.088,       # Only if no GDP series from FRED is on file
}

# =============================================================================
# Low and high estimates (scoring_engine.uncertainty_bounds)
# =============================================================================
# A fixed share of each year's score that grows with time. The shares are this
# library's own assumptions: they are not a method of CBO's, and the result is not
# a confidence interval. The website shows the calculator's record against
# published scores instead (validation/credibility.py).
BASE_UNCERTAINTY = 0.10              # Share of the score in the first year
UNCERTAINTY_GROWTH_PER_YEAR = 0.02   # Added to the share each year after
TAX_UNCERTAINTY_FACTOR = 1.2         # A tax policy
SPENDING_UNCERTAINTY_FACTOR = 0.8    # A spending policy
DYNAMIC_UNCERTAINTY_FACTOR = 1.5     # A dynamic run
# Both apply to the estimate's magnitude, so low <= high for costs and savings
# alike. The wider side is always the one where the deficit comes in higher.
ASYMMETRY_LOW = 0.9                  # Spread below the estimate (smaller deficit)
ASYMMETRY_HIGH = 1.1                 # Spread above the estimate (larger deficit)

# =============================================================================
# Comparison figures
# =============================================================================
# Source text for a comparison figure that no document prints as a score of the
# policy (validation/published_figures.py). Naming an organization here would
# credit it with an estimate it never made. Why there is no published score, and
# the closest ones there are, is in validation/closest_published.py.
UNPUBLISHED_FIGURE_SOURCE = "Reference figure, no published score"
