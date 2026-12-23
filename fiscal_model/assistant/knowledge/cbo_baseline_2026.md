---
source: https://www.cbo.gov/publication/61882
title: The Budget and Economic Outlook 2026 to 2036 (CBO, February 2026)
org: CBO
year: 2026
keywords: [cbo, baseline, projections, deficit, debt, revenues, outlays, gdp, primary deficit, net interest, current law, fy2026, fy2035, fy2036, ten year, 10 year, debt to gdp, february 2026]
---

# CBO February 2026 baseline, as this app uses it

## Projected deficits, debt and interest, FY2026-2035

The app reads CBO's own February 2026 tables and shows **FY2026-2035**:

- **Deficits**, which the government covers by borrowing, add up to **\$23.1
  trillion**, about 6% of GDP. They go from \$1.9 trillion in FY2026 to \$2.8
  trillion in FY2035.
- **Debt held by the public** rises from **101% of GDP** at the end of
  FY2026 to **118%** at the end of FY2035.
- **Revenues** average 17.6% of GDP and **outlays** 23.7%.
- **Net interest** grows from \$1.0 trillion to \$2.0 trillion a year.

CBO's own headline covers the next window, FY2027-2036: deficits of \$24.4
trillion, and debt of 120% of GDP in 2036. Both sets come from one table.

## Assumed growth, inflation, unemployment and interest rates

Averages over 2026-2035:

- Real GDP growth: 1.8% a year.
- Inflation (the price index for consumer spending): 2.2% a year.
- Unemployment: 4.4%.
- Ten-year Treasury rate: 4.3%, rising from 4.1% to 4.4%.

## What the baseline assumes

It follows the laws in place in early 2026. The July 2025 law (Public Law
119-21) made the individual provisions of the 2017 tax law permanent, so
they continue in this baseline and extending them adds nothing to it. The
temporary deductions for tips, overtime, people over 65 and car loan
interest end after 2028.

Compared with its January 2025 projections, CBO attributed \$4.7 trillion of
larger deficits to the July 2025 law, with its economic and interest
effects, and \$3.0 trillion of smaller deficits to higher tariffs
(<https://www.cbo.gov/publication/62105>).

## What has changed since February 2026

The baseline assumed that the tariffs of November 2025 would stay. The
Supreme Court struck down many of them on February 20, 2026. In August CBO
put the effect of tariff changes since its projections at about \$0.9
trillion of larger deficits over FY2027-2036
(<https://www.cbo.gov/publication/62704>). The app's baseline does not
include that.

## Why deficits grow

1. Social Security and Medicare grow faster than the economy as the
   population ages and health costs rise.
2. Net interest rises with debt and with interest rates.
3. Revenues stay close to 17.6% of GDP while outlays rise.

> For the exact path by year, call `get_cbo_baseline`, which returns the
> figures the scoring engine uses. For a newer projection, use `web_search`
> on `cbo.gov`.
