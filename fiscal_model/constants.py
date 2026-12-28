"""
Constants read by more than one part of the library.

Most of them fall into two groups, and neither group comes from one published
table:

- the growth rates and ratios that rebuild the budget lines of CBO's February
  2024 projection, the one edition with no transcribed budget table;
- the library's low and high estimates (``scoring_engine.uncertainty_bounds``).

Each policy module keeps its own parameters. The view with economic feedback reads
its numbers from ``data_files/economic_feedback/``. ``parameter_registry.py`` lists
the ones behind the website's scores with their sources, and the website's
Parameters page prints that list.
"""

# =============================================================================
# Shares of output
# =============================================================================
LABOR_SHARE = 0.65                   # Labor's share of output (BLS); shown on the Parameters page
CAPITAL_SHARE = 0.35                 # Capital's share; also read by supply_channel.py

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
