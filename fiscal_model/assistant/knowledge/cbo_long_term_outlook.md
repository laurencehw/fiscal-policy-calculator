---
source: https://www.cbo.gov/publication/62044
title: CBO — The Long-Term Budget Outlook, 2026 to 2056
org: CBO
year: 2026
keywords: [cbo, long term, outlook, 30 year, 75 year, debt sustainability, primary deficit, fiscal gap, aging, demographics, medicare, social security, interest, debt held by public, sustainability gap]
---

# CBO Long-Term Budget Outlook

CBO's long-term outlook carries the ten-year baseline out 30 years. It is
the main source for questions about whether the debt is sustainable.

## Main projections under current law (February 2026)

- **Debt held by the public** rises from **101% of GDP** in 2026 to
  **175%** in 2056. The previous record was 106%, after World War II.
- **Net interest** grows from 3.2% of GDP in 2025 to **6.9%** in 2056.
- **Primary deficits** (deficits before interest) average **2.1% of GDP**
  over 2026-2056, so interest drives most of the rise in debt.
- **Revenues** rise from 17.2% of GDP in 2025 to **18.8%** in 2056.
- **Outlays** rise from 23.1% of GDP in 2025 to **27.9%** in 2056. Over
  those years interest adds 3.7 points, the major health programs 2.1 and
  Social Security 0.8, while other spending falls by 1.8.

The July 2025 law (Public Law 119-21) made the 2017 tax law's individual
provisions permanent, and that is part of why debt is higher than in the
March 2025 outlook, which had 156% of GDP in 2055 where this one has 172%.
These projections were finished before the Supreme Court's tariff ruling of
February 20, 2026.

Sources: <https://www.crfb.org/blogs/debt-rises-175-gdp-under-cbos-long-term-outlook>
and <https://www.cbo.gov/publication/62758>.

## The "fiscal gap" framing

CBO and academic analysts (Auerbach, Gale, et al.) often summarize the
imbalance as a **fiscal gap** — the immediate and permanent change in
primary balance needed to stabilize debt-to-GDP at its current level
over 75 years.

- 75-year fiscal gap: roughly **3–5% of GDP**, depending on which
  Social Security and Medicare scenarios are bundled in.
- That is approximately **\$1 trillion per year** at current GDP.
- Closing it requires some combination of tax increases, benefit
  changes, or growth — none of which alone are politically painless.

## Key uncertainty bands

In September 2026 CBO published two other paths
(<https://www.cbo.gov/publication/62758>):

- **Interest rates one point higher**: debt reaches 222% of GDP in 2056,
  47 points above the main projection.
- **Holding debt at its 2026 share of GDP**: primary deficits would have to
  average 0.2% of GDP, 1.9 points less than projected.

Productivity growth and mortality matter as well.

## What the app can and can't say about long-run

- The app's `BaselineProjection` is **10 years**. The `OLG` model
  (`fiscal_model/models/olg/`) and `SolowGrowthModel`
  (`fiscal_model/long_run/`) extend reasoning past the 10-year window
  for specific policies, but they are not a substitute for the CBO
  long-term framework.
- The app does report ten-year revenue feedback and debt service from
  its dynamic view (FRB/US-Lite) but does not produce a 30-year fiscal
  gap number.

> Cite the CBO Long-Term Outlook when the question is about debt
> sustainability, the fiscal gap, or scenarios beyond 10 years.
