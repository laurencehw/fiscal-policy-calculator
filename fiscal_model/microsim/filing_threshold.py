"""Who files a federal income tax return, for the incomes of 2023.

The household file has every return that people could file, and the IRS counts those that were
filed. A return is due above an income that depends on the filing status and on age, for a
dependent above much less, and for anybody who earns $400 from work for themselves. Most
people below that who have wages file too, to get back what their employer withheld or to get
a refundable credit. Not all dependents do, and the IRS counts their returns.

The limits are in tables 1 to 3 of IRS Publication 501 for 2023
(https://www.irs.gov/pub/irs-prior/p501--2023.pdf).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

FILING_YEAR = 2023

#: Income from which a return is due, under 65.
FILING_THRESHOLDS_2023 = {
    "single": 13_850,
    "married_joint": 27_700,
    "head_of_household": 20_800,
}
#: Added for each filer or spouse of 65 or more.
MORE_AT_65_UNMARRIED = 1_850
MORE_AT_65_MARRIED = 1_500
#: A dependent owes a return above this much income that is not earned, or above earnings plus
#: the second amount.
DEPENDENT_FLOOR = 1_250
DEPENDENT_ABOVE_EARNINGS = 400
#: Net earnings from self-employment.
SELF_EMPLOYMENT_FLOOR = 400

#: The returns of 2023 without the ones that dependents file for themselves (IRS, Statistics of
#: Income, table 4.1, as printed in
#: https://taxfoundation.org/data/all/federal/who-pays-federal-income-taxes-tax-year-2023/).
RETURNS_EXCEPT_DEPENDENTS_2023 = 153_076_443


def must_file(returns: pd.DataFrame) -> np.ndarray:
    """Whether the law asks for each return of the household file."""
    income = returns["agi"].to_numpy(dtype=float)
    couple = returns["married"].to_numpy() == 1
    older = (returns["age_head"].to_numpy() >= 65).astype(int)
    limit = np.where(
        couple,
        FILING_THRESHOLDS_2023["married_joint"]
        + MORE_AT_65_MARRIED * (older + (returns["age_spouse"].to_numpy() >= 65)),
        np.where(
            returns["head_of_household"].to_numpy() == 1,
            FILING_THRESHOLDS_2023["head_of_household"],
            FILING_THRESHOLDS_2023["single"],
        )
        + MORE_AT_65_UNMARRIED * older,
    )
    own_work = returns["self_employment"].to_numpy(dtype=float)
    earned = np.maximum(0.0, returns["wages"].to_numpy(dtype=float) + own_work)
    single = float(FILING_THRESHOLDS_2023["single"])
    allowed = np.minimum(np.maximum(DEPENDENT_FLOOR, earned + DEPENDENT_ABOVE_EARNINGS), single)
    limit = np.where(returns["claimed"].to_numpy() == 1, allowed, limit)
    return np.asarray((income >= limit) | (own_work >= SELF_EMPLOYMENT_FLOOR))


def likely_files(returns: pd.DataFrame) -> np.ndarray:
    """Whether a return is due, or may be worth filing because somebody on it has wages."""
    return np.asarray(must_file(returns) | (returns["wages"].to_numpy() > 0))


__all__ = [
    "FILING_THRESHOLDS_2023",
    "FILING_YEAR",
    "RETURNS_EXCEPT_DEPENDENTS_2023",
    "likely_files",
    "must_file",
]
