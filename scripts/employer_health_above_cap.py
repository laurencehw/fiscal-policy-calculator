"""Lane BT2: dollars of employer health premiums above CBO's limits, by edition.

Step 1 measures, for each *Options* edition's income-tax-only alternative, where
CBO's stated limit sits in the module's own premium distribution in the first
year the limit applies, and how many premium dollars sit above it. CBO states
each limit as the 50th percentile of premiums, so the percentile the module
assigns to it is a direct reading of whether the module's premium level has
reached the right year.

Step 2 is one controlled reading: the same policy and window with ONLY the
premium level changed, so that each tier's median in the first cap year is the
limit CBO's own text calls the median. Nothing shipped reads that path; it is
printed as a non-blind diagnostic.

    python scripts/employer_health_above_cap.py [--json]
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import sys
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fiscal_model import tax_expenditure_distributions as ted
from fiscal_model.tax_expenditure_distributions import (
    PremiumDistribution,
    load_premium_distribution,
    price_index_factor,
)
from fiscal_model.tax_expenditures_core import JCT_TAX_EXPENDITURES
from fiscal_model.validation.blind_cbo2027 import blind_cases
from fiscal_model.validation.cbo_scores import KNOWN_SCORES
from fiscal_model.validation.compare import validate_policy

GROWTH = float(JCT_TAX_EXPENDITURES["employer_health"]["growth_rate"])

#: (edition label, row id, year of the premium distribution CBO's text takes the percentile from)
EDITIONS = (
    ("2022 volume (FY2023-2032)", "cbo2023_opt6_employer_health_income_only", 2024),
    ("2024 volume (FY2025-2034)", "cbo_opt56_employer_health_income_only", 2026),
    ("2026 volume (FY2027-2036)", "cbo2027_opt41_employer_health_income_only", 2028),
)


def _score(row_id: str):
    if row_id in KNOWN_SCORES:
        # The comparisons left this method in January 2027 (REVIEW_employer_health_cost.md).
        # Without the option's name a row still runs on it.
        return dataclasses.replace(KNOWN_SCORES[row_id], employer_health_option=None)
    return next(c.score for c in blind_cases() if c.case_id == row_id)


def _cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _tier_reading(tier, cap: float, year: int) -> dict[str, float]:
    mean = tier.mean_in_year(year, GROWTH)
    median = mean * math.exp(-tier.sigma**2 / 2.0)
    return {
        "limit": cap,
        "model_mean_premium": mean,
        "model_median_premium": median,
        "limit_over_model_median": cap / median,
        "percentile_of_limit_in_model": _cdf(math.log(cap / median) / tier.sigma),
        "dollars_above_limit_per_policy": tier.excess_above(cap, year, GROWTH),
    }


def _anchored(dist: PremiumDistribution, caps: dict[str, float], year: int) -> PremiumDistribution:
    """The same shape and growth, with each tier's median in ``year`` set to CBO's stated limit."""
    tiers = []
    for tier in dist.tiers:
        mean_in_year = caps[tier.tier] * math.exp(tier.sigma**2 / 2.0)
        back = mean_in_year / (1.0 + GROWTH) ** (year - tier.mean_premium_year)
        tiers.append(dataclasses.replace(tier, mean_premium=back))
    return PremiumDistribution(tiers=tuple(tiers))


def _model_total(score) -> float:
    return float(validate_policy(score).model_10yr)


def measure() -> list[dict[str, object]]:
    dist = load_premium_distribution()
    out = []
    for label, row_id, percentile_year in EDITIONS:
        score = _score(row_id)
        caps = dict(score.expenditure_caps_by_tier)
        first = int(score.effective_start_year)
        tiers = {t.tier: _tier_reading(t, caps[t.tier], first) for t in dist.tiers}
        share_first = dist.base_share_above(0.0, first, GROWTH, caps_by_tier=caps)
        last = first + 4
        share_later = dist.base_share_above(
            0.0, last, GROWTH, caps_by_tier=caps, cap_index_factor=price_index_factor(first, last)
        )
        published = float(score.ten_year_cost)
        shipped = _model_total(score)
        moved = _anchored(dist, caps, first)

        def _moved(moved: PremiumDistribution = moved) -> PremiumDistribution:
            return moved

        with mock.patch.object(ted, "load_premium_distribution", _moved), \
             mock.patch("fiscal_model.tax_expenditures_core.load_premium_distribution", _moved):
            anchored = _model_total(score)
        out.append({
            "edition": label,
            "row": row_id,
            "premium_distribution_year_in_cbo_text": percentile_year,
            "first_year_of_limit": first,
            "tiers": tiers,
            "share_of_premium_dollars_above_limit_first_year": share_first,
            "share_of_premium_dollars_above_limit_four_years_later": share_later,
            "published_10yr_billions": published,
            "model_10yr_billions": shipped,
            "gap_percent": (abs(published) - abs(shipped)) / abs(published) * 100.0,
            "controlled_reading_10yr_billions": anchored,
            "controlled_gap_percent": (abs(published) - abs(anchored)) / abs(published) * 100.0,
        })
    return out


def stated_median_growth() -> dict[str, dict[str, float]]:
    """Annual growth of CBO's own stated medians between editions (limits two years apart)."""
    rows = [_score(r) for _, r, _ in EDITIONS]
    out: dict[str, dict[str, float]] = {}
    for tier in ("single", "family"):
        caps = [float(dict(s.expenditure_caps_by_tier)[tier]) for s in rows]
        out[tier] = {
            "2022_to_2024_volume": (caps[1] / caps[0]) ** 0.5 - 1.0,
            "2024_to_2026_volume": (caps[2] / caps[1]) ** 0.5 - 1.0,
        }
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    rows, growth = measure(), stated_median_growth()
    if args.json:
        print(json.dumps({"module_premium_growth": GROWTH, "editions": rows, "stated_median_growth": growth}, indent=2))
        return 0
    print(f"Module premium growth: {GROWTH:.1%} a year from KFF 2024 means\n")
    for r in rows:
        print(f"{r['edition']}  first year {r['first_year_of_limit']}")
        for name, t in r["tiers"].items():
            print(f"  {name:6s} limit ${t['limit']:>7,.0f}  model median ${t['model_median_premium']:>7,.0f}  "
                  f"limit sits at the {t['percentile_of_limit_in_model']:.0%} point  "
                  f"${t['dollars_above_limit_per_policy']:>6,.0f} above per policy")
        print(f"  premium dollars above the limits: {r['share_of_premium_dollars_above_limit_first_year']:.1%} "
              f"(four years later {r['share_of_premium_dollars_above_limit_four_years_later']:.1%})")
        print(f"  published {r['published_10yr_billions']:,.1f}  model {r['model_10yr_billions']:,.1f} ({r['gap_percent']:+.1f}% low)  "
              f"controlled {r['controlled_reading_10yr_billions']:,.1f} ({r['controlled_gap_percent']:+.1f}% low)\n")
    for tier, g in growth.items():
        print(f"CBO's stated median, {tier}: {g['2022_to_2024_volume']:.1%} a year between the 2022 and 2024 volumes, "
              f"{g['2024_to_2026_volume']:.1%} between 2024 and 2026")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
