# System Architecture

> Current implementation plus target architecture for the planned multi-model platform

---

## Overview

The shipped branch is still centered on a **single CBO-style scoring engine** with optional dynamic feedback, distributional analysis, and specialized modules layered around it. The pluggable multi-model system described below is the **target architecture**, not a completed feature.

Near-term reality:

- One scoring engine powers the public site, the API and the older Streamlit app
- Three pilot models (a CBO-style one, a household microsimulation and a generational one) can be shown beside it. They are experiments and carry no accuracy claim
- The "Who pays" tables run on a household file by default: the Census Bureau's March 2024 survey, matched to IRS totals for each kind of income in 2023 and given CBO's people, returns and incomes of the year a table shows. Proposals it cannot represent show a published table, or none

Target architecture:

The Fiscal Policy Calculator is intended to evolve into a **pluggable multi-model platform** where different scoring methodologies can be applied to the same policy definition (CBO-style, JCT-inspired microsimulation, TPC-style distribution, Yale Budget Lab-style macro + microsim + behavioral modules, PWBM OLG).

```
                     ┌─────────────────────────────┐
                     │      Policy Definition       │
                     │  (model-agnostic inputs)     │
                     └─────────────────────────────┘
                                   │
                                    ▼
                     ┌─────────────────────────────┐
                     │         Model Plugins        │
                     │  CBO | JCT | TPC | Yale |    │
                     │              PWBM            │
                     └─────────────────────────────┘
                                    │
                ┌───────────────────┼────────────────────┐
                ▼                   ▼                    ▼
        ┌────────────────┐  ┌────────────────┐  ┌────────────────┐
        │ Budget Results  │  │ Macro Results   │  │ Distributional  │
        │ (10yr, annual)  │  │ (GDP, rates)    │  │ + Behavioral    │
        └────────────────┘  └────────────────┘  └────────────────┘
```

---

## Current Architecture (December 2026)

### The site, the engine and the older app

```
fiscal_model/ ──▶ scripts/export_static.py ──▶ site_data/ ──▶ web/  (public site, Next.js on Vercel)
      ▲                 (also run nightly)                      │
      │                                                         │ custom runs, Generations,
      │                                                         │ classroom answers, Ask
      ├───────────────────── api.py ◀── engine/ ◀───────────────┘
      │                                (FastAPI on Vercel)
      └───────────────────── app.py    (older Streamlit app, no longer updated)
```

The public site, https://fiscal.lwilsesamson.com, is the Next.js app in `web/`. Its proposal
pages, Build, Compare, Audit and Budget read `site_data/`, a folder of JSON files that
`scripts/export_static.py` writes with the same Python code. A nightly workflow
(`.github/workflows/update-bills.yml`) runs the export again and commits what changed, and
Vercel then rebuilds the site. The site also serves the files through a read-only API under
`/api/v1`, described on its Data page.

A custom run on Tailor, the Generations page, a classroom answer and Ask need the engine. The
site's routes under `web/app/api/` check each request and pass it to `engine/`, which is this
repository's `api.py` deployed as one Python function on Vercel (`engine/README.md`).

`app.py` is the first version of the calculator. It still runs, with a banner that points to the
new site, and it is no longer updated. The next section describes it, because its page bodies
live beside the engine in `fiscal_model/ui/`.

### The older Streamlit app: pages, chrome, result object

The Streamlit app is a **multipage router**, not a tabbed monolith. `app.py`
holds the single `st.set_page_config`, runs the legacy-URL shim, and builds
`st.navigation(position="top")`. Page *bodies* stay in `fiscal_model/ui/`; the
top level holds only the frame:

```
app.py                     # Router + legacy-URL shim (Streamlit Cloud entry point)
app_pages/                 # One thin module per page
├── ask.py                 # Default page — hero, chat, doorway + example cards
├── build.py               # Values panel → policy checklist → scoreboard
├── tailor.py              # Parameterised custom policy → shared result panel
├── explore.py             # Catalog presets → shared result panel
├── tracker.py  methodology.py  classroom.py  about.py
├── social_security.py  admin.py
components/                # Page-agnostic frame
├── chrome.py              # Brand line, data-status pill popover, ⚙ settings
│                          #   popover, degraded-data banner, dark-mode CSS,
│                          #   one footer per page (was 6-7 under tabs)
├── cards.py               # Ask doorway cards + worked-example prefill cards
└── results.py             # ScoredResult, render_score_surface/render_results,
                           #   spec-hash invalidation, anchor scroll
```

**URL contract.** `/` (Ask, `?q=`), `/build` (`?values=` | `?vector=` |
`?policies=`), `/tailor` (`?type=&rate=&who=&phase=&duration=&dynamic=&run=`),
`/explore` (`?preset=<stable id>&dynamic=&run=`), plus `/tracker`,
`/methodology`, `/classroom`. Emitted links stamp `baseline=`, `spec=` (policy
hash) and `mode=`. `fiscal_model/ui/share_links.py` owns both directions,
including `rewrite_legacy_query`, which the router applies **before**
`st.navigation` so retired paths never flash "page not found".

**One result object.** A run produces one frozen
`components.results.ScoredResult` (spec hash, name, mode, window, headline,
static/behavioral/feedback/debt-service/dynamic totals, per-year path, tier,
benchmark, baseline vintage, policy status, sensitivity). Headline, Key
Metrics, charts, deep views, Copy Summary, CSV, text export and the share link
all render from it, so they cannot disagree. The panel recomputes the spec hash
each render and replaces stale numbers with "Configuration changed — score
again". Sign convention is app-wide: **positive increases the deficit**.

**Values pipeline** (the second door into Build):

```
free text ──translate.py (temperature=0)──┐
                                          ├──> ValuesVector ──> composer.select_package(vector, catalog)
archetypes.yaml (5, no LLM) ──────────────┘        │                    │
                                                   │                    ├─ tags × vector scoring
                                          values_schema.PROTECTED_RULES ─┤─ commitments rule options out
                                                                        ├─ exclusive_groups / subsumes
                                                                        └─ greedy fill to target
                                                                             ↓
                                                       [(preset id, why-sentence)] → Build checklist
```

The LLM only ever produces the vector; selection is deterministic, so the same
vector yields a byte-identical package. Schema-invalid model output degrades to
the archetype cards. Policy identity for all of this — stable ids,
`exclusive_groups`, `subsumes`, values tags — lives in
`fiscal_model/preset_ids.py`.

### Module Structure

```
fiscal_model/
├── __init__.py           # Public API exports
├── baseline.py           # Baseline budget projections
├── policies.py           # Public policy facade
├── policies_core.py      # Core policy dataclasses and behaviors
├── policies_factory.py   # Policy construction helpers
├── rate_base.py          # The income above a threshold, for changes of the ordinary rates
├── surtax.py             # Surtaxes on all income: what gains and other income lose to people's response
├── income_classes.py     # The IRS's classes of income in a later year, each kind of income on CBO's path
├── tax_exemption.py      # A limit on what people owe, on the returns that price the SALT cap
├── additional_deductions.py  # The 2025 law's deductions beside the standard one, return by return
├── standard_deduction.py  # A larger standard deduction and other rates, on the same returns
├── keep_your_pay.py      # The Keep Your Pay Act, which adds up four parts
├── bonus_depreciation.py  # The write-off of new equipment, from what businesses buy
├── buyback_tax.py         # The tax on stock buybacks, from CBO's projection of its receipts
├── company_minimum_tax.py  # The 15% minimum tax on large companies, from the IRS's count of 2023
├── carbon_tax.py          # A tax on CO2 from energy, with the method of CBO's Carbon Price Model
├── climate.py             # The clean-energy credits of 2022, on the Treasury's lists of what each costs
├── credits_current_law.py  # Credits for families against today's, family by family
├── monthly_child_credit.py  # A child credit paid by the month, in place of today's
├── cbo_population.py     # CBO's number of children and adults by age and year
├── scoring.py            # Public scoring facade
├── scoring_engine.py     # Main scoring engine implementation
├── scoring_result.py     # Result containers and helpers
├── dynamic_view.py       # The view with economic feedback that every page, the API and Ask report
├── economic_feedback.py  # Its steps: demand, work, interest rates, capital and the budget
├── household_response.py # What each household would spend and work, for that view
├── economics.py          # A message for imports of an older engine, which is gone
├── uncertainty.py        # Uncertainty analysis
├── reporting.py          # Output formatting
├── pay_by_income.py      # People's pay by the income of their family, for "Who pays"
├── distribution.py       # Public distribution facade
├── distribution_core.py
├── distribution_grouping.py
├── distribution_effects.py
├── distribution_engine.py
├── distribution_reporting.py
├── tax_expenditures.py   # Public tax-expenditure facade
├── tax_expenditures_core.py
├── tax_expenditures_factory.py
├── salt_itemizers.py     # Who itemizes, on the IRS's returns of 2023 carried to later years
├── mortgage_interest.py  # What the deduction for mortgage interest is worth, on the same returns
├── charitable_gifts.py   # What the deduction for gifts is worth, and a limit on it, on the same returns
├── itemized_deductions.py  # An end to all itemized deductions, or a limit on what they are worth
├── yearly_policy.py      # What a change builds on when each tax year has an answer of its own
│
├── data/                 # Data integration layer
│   ├── __init__.py
│   ├── irs_soi.py        # IRS Statistics of Income
│   ├── fred_data.py      # FRED API wrapper
│   └── validation.py     # Data quality checks
│
├── preset_ids.py         # Stable preset ids, exclusive groups, values tags
│
├── composer/             # "Start from your values" (Build's opening panel)
│   ├── values_schema.py  # ValuesVector + PROTECTED_RULES
│   ├── archetypes.yaml   # 5 offline archetypes
│   ├── composer.py       # Deterministic package selector
│   └── translate.py      # Free text -> vector (temperature=0)
│
├── ui/                   # Streamlit page bodies and shared controllers
│   ├── app_controller.py       # Per-page bootstrap, data-status panel, quick start
│   ├── calculation_controller.py
│   ├── policy_input.py   # Compatibility facade
│   ├── policy_input_tax.py
│   ├── policy_input_spending.py
│   ├── policy_input_presets.py
│   ├── settings_controller.py
│   ├── runtime_logging.py
│   ├── styles.py         # Shared CSS: responsive blocks, result-card palette
│   ├── share_links.py    # URL contract both ways + legacy rewrite
│   └── tabs/             # Page bodies (deficit_target.py = Build) and result sub-views
│
├── data_files/           # Static data files
│   └── irs_soi/
│       ├── table_1_1_2021.csv
│       ├── table_1_1_2022.csv
│       └── ...
│
├── models/
│   ├── macro_adapter.py              # Public macro adapter facade
│   ├── macro_adapter_core.py
│   ├── macro_adapter_simple.py
│   ├── macro_adapter_frbus.py
│   ├── macro_adapter_conversion.py   # A message for imports of an older step, which is gone
│   ├── base.py  comparison.py        # Model interface and the three pilot models
│   ├── olg/                          # Generational model
│   └── state/
│
├── microsim/             # Household file, matched to IRS totals, and its tax calculator
├── assistant/            # Ask (see below)
├── social_security/      # Designs priced from the Chief Actuary's tables, and the trust funds
│
└── validation/           # Model validation
    ├── __init__.py
    ├── cbo_scores.py     # Known official scores
    ├── compare.py        # Compatibility facade
    ├── core.py           # Comparison framework
    ├── scenarios.py
    ├── reporting.py
    ├── specialized.py    # Compatibility facade
    └── specialized_*.py  # Category-specific validation suites
```

The policy-area modules (`corporate.py`, `credits.py`, `estate.py`, `payroll.py`, `trade.py` and
others) sit directly in `fiscal_model/` and are left out of the tree above.

Public imports remain stable through compatibility facades such as `policies.py`, `scoring.py`, `distribution.py`, `tax_expenditures.py`, `models/macro_adapter.py`, and `validation/compare.py`. The implementation has been split underneath those entry points to reduce change risk while keeping external callers unchanged.

### Core Classes

#### 1. Policy Hierarchy

```python
# policies.py

class Policy:
    """Base class for all fiscal policies"""
    name: str
    description: str
    policy_type: PolicyType
    start_year: int
    duration_years: int
    phase_in_years: int
    sunset: bool

class TaxPolicy(Policy):
    """Tax rate changes, credits, deductions"""
    rate_change: float
    affected_income_threshold: float
    affected_taxpayers_millions: float
    taxable_income_elasticity: float = 0.25

class SpendingPolicy(Policy):
    """Discretionary and mandatory spending"""
    annual_spending_change_billions: float
    annual_growth_rate: float = 0.02
    category: str = "nondefense"             # or "defense", "mandatory"
    outlay_account_class: str = "immediate"  # how fast the money is spent

class TransferPolicy(Policy):
    """Social Security, Medicare, etc."""
    benefit_change_percent: float
    new_beneficiaries_millions: float
```

#### 2. Scoring Engine

```python
# scoring_engine.py

class FiscalPolicyScorer:
    """Gives the conventional score"""

    def __init__(self, baseline=None, start_year=2025, use_real_data=True):
        self.baseline = baseline or CBOBaseline(start_year, use_real_data).generate()

    def score_policy(self, policy: Policy, dynamic: bool = False) -> ScoringResult:
        """Score a single policy. dynamic=True is refused, with the name of the view below"""
        # 1. Static effects
        static_revenue, behavioral = self._score_tax_policy(policy)

        # 2. Behavioral offset
        final_deficit = static_deficit + behavioral

        return ScoringResult(...)

class ScoringResult:
    """Container for complete scoring results"""
    policy: Policy
    baseline: BaselineProjection
    years: np.ndarray
    static_revenue_effect: np.ndarray
    static_spending_effect: np.ndarray
    behavioral_offset: np.ndarray
    final_deficit_effect: np.ndarray
    low_estimate: np.ndarray
    high_estimate: np.ndarray
```

#### 3. The View with Economic Feedback

```python
# dynamic_view.py

def run_dynamic_view(policy, result) -> tuple[DynamicView, MacroResult]:
    """What the economy's answer adds to a score, the same on every surface"""

class DynamicView:
    """Ten-year totals, in billions"""
    conventional: float               # the score
    feedback: float                   # revenue that the changed economy brings in
    interest_on_existing_debt: float  # what a change in interest rates costs on it
    debt_service: float               # interest on the debt that is added
    dynamic_total: float
```

`MacroResult` has the same by year, with output, jobs, hours worked and interest rates. The numbers
behind it are ones that CBO has published ([METHODOLOGY.md](METHODOLOGY.md#dynamic-scoring)).

#### 4. Data Layer

```python
# data/irs_soi.py

class IRSSOIData:
    """IRS Statistics of Income data loader"""
    
    def get_data_years_available(self) -> list[int]
    def get_filers_by_bracket(self, year, threshold) -> dict
    def get_total_revenue(self, year) -> float

# data/fred_data.py

class FREDData:
    """FRED API wrapper with caching"""
    
    def get_gdp(self, nominal=True) -> pd.Series
    def get_unemployment(self) -> pd.Series
    def get_interest_rate(self) -> pd.Series
```

---

## Target Architecture (Phase 3+)

### Multi-Model Structure

```
fiscal_model/
├── models/
│   ├── __init__.py
│   ├── base.py           # Abstract base model
│   ├── cbo/              # CBO-style conventional
│   │   ├── __init__.py
│   │   ├── static.py
│   │   ├── behavioral.py
│   │   └── dynamic.py
│   ├── jct/              # JCT-inspired microsimulation (official scorer; implementation replicated via public docs)
│   │   ├── __init__.py
│   │   ├── microsim.py
│   │   ├── corporate.py
│   │   └── distributional.py
│   ├── pwbm/             # Penn Wharton OLG
│   │   ├── __init__.py
│   │   ├── olg.py
│   │   ├── household.py
│   │   └── equilibrium.py
│   ├── tpc/              # Tax Policy Center style
│   │   ├── __init__.py
│   │   ├── microsim.py
│   │   └── distributional.py
│   └── yale/             # Yale Budget Lab-style modules (macro + microsim + behavioral)
│       ├── __init__.py
│       ├── macro.py              # FRB/US & USMM-style macro adapter entrypoints
│       ├── microsim.py           # Tax microsimulation integration
│       ├── behavioral.py         # Capital gains realizations, income shifting, employment effects
│       ├── depreciation.py       # Tax depreciation / cost recovery model
│       ├── vat.py                # VAT revenue + distribution
│       ├── admin_burden.py       # Time burden / compliance modeling
│       └── trade.py              # Tariff revenue/incidence (subset of Yale work)
│
├── data/
│   ├── microdata/        # CPS, synthetic returns
│   ├── trade/            # Tariff schedules
│   ├── macro/            # Macro model inputs/outputs, scenario configs, cached runs
│   ├── parameters/       # Elasticities, incidence assumptions, documentation-linked defaults
│   └── ...
│
└── comparison/           # Cross-model analysis
    ├── __init__.py
    └── compare.py
```

### Model Interface

`fiscal_model/models/base.py` and `comparison.py` hold a first version of this interface, which the
three pilot models use.

```python
# models/base.py

from abc import ABC, abstractmethod

class BaseScoringModel(ABC):
    """Abstract interface for all scoring models"""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Model name (e.g., 'CBO', 'PWBM')"""
        
    @property
    @abstractmethod
    def methodology(self) -> str:
        """Brief methodology description"""
    
    @abstractmethod
    def score(self, policy: Policy) -> ModelResult:
        """Score a policy and return results"""
    
    @abstractmethod
    def get_assumptions(self) -> dict:
        """Return all model assumptions"""

class ModelResult:
    """Standard output format for all models"""
    model_name: str
    policy: Policy
    
    # Common outputs
    ten_year_cost: float
    annual_effects: np.ndarray
    uncertainty_range: tuple[float, float]
    
    # Model-specific extras
    extras: dict
```

---

## Macro-Model Adapters (FRB/US & USMM-Style)

The site runs one adapter, `PublishedResponsesAdapter` in `fiscal_model/models/macro_adapter_published.py`. It works through responses that CBO has published, and [METHODOLOGY](METHODOLOGY.md#the-five-steps) has its steps. The older app also offers a simple multiplier. `FRBUSAdapter` can hand a scenario to a copy of the Federal Reserve's FRB/US model that somebody has installed. No surface uses it.

Yale Budget Lab’s dynamic scoring work relies on large-scale macro models (e.g., FRB/US and USMM). In our architecture, we treat those as **external macro engines** behind a stable adapter interface:

```python
class MacroModelAdapter(ABC):
    """Run macro scenarios and return standardized macro/budget feedback outputs."""

    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def run(self, scenario: "MacroScenario") -> "MacroRunResult": ...
```

**Key design choice**: the platform should support either:
- **Direct execution** (when a runnable model + license exists), or
- **Data-driven replication** via **published scenario inputs/outputs** and documented transformations (when only documentation + downloadable data is available).

---

## Yale Budget Lab Feature-Parity Checklist (Methodology → Modules → Artifacts)

This section maps Yale Budget Lab’s published methodology documentation to concrete implementation modules and the *minimum artifacts* needed to replicate results in a transparent way.

### Dynamic macroeconomic + budget feedback (FRB/US / USMM-style)

- **Source**: [Estimating Dynamic Economic and Budget Impacts of Long-Term Fiscal Policy Changes](https://budgetlab.yale.edu/research/estimating-dynamic-economic-and-budget-impacts-long-term-fiscal-policy-changes)
  - **Modules**: `models/yale/macro.py`, `data/macro/`, `models/yale/behavioral.py` (for scenario inputs that depend on behavior)
  - **Artifacts**
    - **Scenario definition**: baseline vs reform paths for receipts/outlays categories, plus fiscal rules/closure assumptions
    - **Macro outputs**: GDP level/% path, employment/unemployment, inflation, short/long rates, investment, capital stock
    - **Budget feedback**: revenue feedback decomposition and net interest dynamics assumptions
    - **Calibration/assumptions**: MPC out of interest income, debt ownership split, effective rate adjustment speed, etc. (documented defaults)

- **Source**: [Dynamic Scoring Using FRB/US Macroeconomic Model](https://budgetlab.yale.edu/research/dynamic-scoring-using-frbus-macroeconomic-model)
  - **Modules**: `models/yale/macro.py`
  - **Artifacts**
    - FRB/US scenario levers mapping (policy → model inputs)
    - Output extraction + normalization into `MacroRunResult`

### Tax microsimulation + budget estimates

- **Source**: [Tax Microsimulation (Budget Lab)](https://budgetlab.yale.edu/research/tax-microsimulation-budget-lab)
  - **Modules**: `models/yale/microsim.py`, `data/microdata/`, `data/parameters/`
  - **Artifacts**
    - Microdata schema (tax unit fields, weights) + provenance
    - Tax calculator logic versioning (current law, policy reforms)
    - Validation targets (aggregate receipts, distributional moments)

- **Source**: [Model Budget Estimates](https://budgetlab.yale.edu/research/model-budget-estimates)
  - **Modules**: `models/yale/microsim.py`, `models/yale/macro.py`, `comparison/`
  - **Artifacts**
    - Mapping: micro static estimates → dynamic macro feedback → final budget tables
    - Standard output tables (10-year totals, annual paths, definitions)

- **Source**: [Types of Budget Estimates](https://budgetlab.yale.edu/research/types-budget-estimates)
  - **Modules**: `models/base.py` (result types), `models/yale/__init__.py`
  - **Artifacts**
    - Taxonomy: conventional vs dynamic vs distributional vs long-run
    - Display contracts (what the UI/API can promise per estimate type)

### Distributional methodology

- **Source**: [Estimating Distributional Impact of Policy Reforms](https://budgetlab.yale.edu/research/estimating-distributional-impact-policy-reforms)
  - **Modules**: `models/yale/microsim.py`, `models/yale/behavioral.py`, `models/tpc/distributional.py` (shared table formats)
  - **Artifacts**
    - Income definition(s) (cash/expanded), unit of analysis, equivalence scales (if any)
    - Grouping definitions (quintiles/deciles, filers vs households)
    - Output tables: average $ change, % after-tax income change, winners/losers

### Behavioral responses

- **Source**: [Behavioral Responses: Capital Gains Realizations](https://budgetlab.yale.edu/research/behavioral-responses-capital-gains-realizations)
  - **Modules**: `models/yale/behavioral.py`, `models/cbo/behavioral.py` (shared primitives), `models/yale/microsim.py`
  - **Artifacts**
    - Realization elasticity parameterization + timing/lock-in mechanics
    - Short-run vs long-run treatment + validation targets

- **Source**: [Behavioral Responses: Income Shifting Across Business Entity Type](https://budgetlab.yale.edu/research/behavioral-responses-income-shifting-across-business-entity-type)
  - **Modules**: `models/yale/behavioral.py`, `models/yale/microsim.py`, `models/jct/corporate.py`
  - **Artifacts**
    - Entity-type classification (C-corp vs pass-through) + shifting function
    - Interaction with corporate/individual schedules

- **Source**: [Behavioral Responses: Microeconomic Employment Effects](https://budgetlab.yale.edu/research/behavioral-responses-microeconomic-employment-effects)
  - **Modules**: `models/yale/behavioral.py`, `models/yale/macro.py` (if fed into macro runs)
  - **Artifacts**
    - Employment elasticity assumptions by policy type
    - Aggregation logic (micro → macro channel, if any)

### Depreciation / cost recovery

- **Source**: [Budget Lab’s Model of Tax Depreciation](https://budgetlab.yale.edu/research/budget-labs-model-tax-depreciation)
  - **Built since, in another place**: `fiscal_model/bonus_depreciation.py` prices the write-off of
    equipment from CBO's data on investment and tax lives (`data_files/business_investment/`), and
    `supply_channel.py` turns the cost of equipment into output. It does not use the Budget Lab's
    model. Buildings and the limit on interest are not covered.
  - **Modules**: `models/yale/depreciation.py`, `models/yale/microsim.py`, `data/parameters/`
  - **Artifacts**
    - Asset classes + service lives
    - PVDA / rental price calculations (documented formula + params)
    - Policy levers: bonus depreciation, expensing, interest deductibility

### VAT revenue + distribution

- **Source**: [Modeling Revenue and Distributional Implications of a Value-Added Tax](https://budgetlab.yale.edu/research/modeling-revenue-and-distributional-implications-value-added-tax)
  - **Modules**: `models/yale/vat.py`, `models/yale/microsim.py`, `data/parameters/`
  - **Artifacts**
    - Consumption base definition + exemptions/zero-rating
    - Pass-through/incidence assumptions (consumer vs producer)
    - Distributional mapping of VAT burden to tax units

### Administrative burden / time costs

- **Source**: [Estimating Time Burden of Tax Filing](https://budgetlab.yale.edu/research/estimating-time-burden-tax-filing)
  - **Modules**: `models/yale/admin_burden.py`
  - **Artifacts**
    - Time-cost model (minutes/hours by filer type, complexity drivers)
    - Output units and aggregation (total hours, $ valuation assumptions)

### Long-run human capital impacts (children / cash assistance)

- **Source**: [Simulating Long-Term Impact of Cash Assistance to Children on Future Earnings](https://budgetlab.yale.edu/research/simulating-long-term-impact-cash-assistance-children-future-earnings)
  - **Modules**: `models/yale/behavioral.py` (or a future `models/yale/human_capital.py`)
  - **Artifacts**
    - Causal effect parameterization (earnings impacts by age/cohort)
    - Projection horizon + discounting assumptions

### Model Implementations

```python
# models/cbo/__init__.py

class CBOModel(BaseScoringModel):
    """CBO-style conventional scoring"""
    
    name = "CBO"
    methodology = "Static + ETI behavioral"
    
    def __init__(self, eti: float = 0.25):
        self.eti = eti
    
    def score(self, policy: Policy) -> ModelResult:
        scorer = FiscalPolicyScorer(use_real_data=True)
        result = scorer.score_policy(policy)
        return ModelResult(
            model_name=self.name,
            policy=policy,
            ten_year_cost=result.total_10_year_cost,
            annual_effects=result.final_deficit_effect,
            uncertainty_range=(sum(result.low_estimate), sum(result.high_estimate))
        )
```

```python
# models/pwbm/__init__.py

class PWBMModel(BaseScoringModel):
    """Penn Wharton OLG dynamic model"""
    
    name = "PWBM"
    methodology = "Overlapping generations with endogenous capital"
    
    def __init__(self, horizon: int = 30):
        self.horizon = horizon
        self.olg = OLGModel()
    
    def score(self, policy: Policy) -> ModelResult:
        steady_state = self.olg.solve_steady_state(policy)
        transition = self.olg.compute_transition(policy, T=self.horizon)
        return ModelResult(
            model_name=self.name,
            policy=policy,
            ten_year_cost=sum(transition.deficits[:10]),
            annual_effects=transition.deficits[:10],
            extras={
                'long_run_gdp': steady_state.gdp_effect,
                'generational_incidence': transition.by_cohort
            }
        )
```

```python
# models/tpc/__init__.py

class TPCModel(BaseScoringModel):
    """Tax Policy Center microsimulation"""
    
    name = "TPC"
    methodology = "Return-level microsimulation with distributional output"
    
    def score(self, policy: Policy) -> ModelResult:
        # Run microsimulation
        sim = Microsimulation(self.microdata)
        sim.apply_policy(policy)
        
        return ModelResult(
            model_name=self.name,
            policy=policy,
            ten_year_cost=sim.total_revenue_change * 10,
            extras={
                'distributional_table': sim.get_distributional_table(),
                'winners_losers': sim.get_winners_losers()
            }
        )
```

### Model Comparison

```python
# comparison/compare.py

class ModelComparison:
    """Compare results across models"""
    
    def __init__(self, models: list[BaseScoringModel]):
        self.models = models
    
    def compare(self, policy: Policy) -> ComparisonResult:
        results = {}
        for model in self.models:
            results[model.name] = model.score(policy)
        
        return ComparisonResult(
            policy=policy,
            results=results,
            divergence=self._calculate_divergence(results),
            explanation=self._explain_divergence(results)
        )
    
    def _calculate_divergence(self, results: dict) -> dict:
        """Calculate how much models disagree"""
        costs = [r.ten_year_cost for r in results.values()]
        return {
            'range': max(costs) - min(costs),
            'std': np.std(costs),
            'cv': np.std(costs) / np.mean(costs)
        }
```

---

## Data Architecture

### Current Data Flow

| Source | Read by | Used for |
|--------|---------|----------|
| IRS Statistics of Income (CSV files, 2021 to 2023) | `IRSSOIData`, `income_classes.py`, `salt_itemizers.py`, `mortgage_interest.py`, `charitable_gifts.py` | The income above a surtax's threshold, how ordinary income is spread inside a tax bracket, and who itemizes |
| American Housing Survey 2023 (pinned by SHA-256) | `mortgage_interest.py` | How unequal homeowners' mortgage interest is |
| CBO's own tables (pinned by commit and SHA-256) | `CBOBaseline`, `cbo_income_detail.py`, `cbo_revenue_detail.py`, `cbo_tax_parameters.py`, `projections_by_date.py` | Deficits, debt and GDP, the growth of incomes and receipts, tax brackets and the income in each of them |
| Census household file (March 2024 survey) | `load_tax_microdata()`, `load_default_population()`, `households_in()` | "Who pays" tables, the change in work, the second estimate, Build's overlaps, and the child credit and childless-worker credit pages |
| CBO's population projection (January 2026, pinned the same way) | `cbo_population.py` | The number of children in the two child credit pages, and of children and adults in the household file of a later year |
| Published inputs by policy area (`fiscal_model/data_files/`) | The policy modules | For example Social Security wages, the Joint Committee on Taxation's tax expenditures and Census trade data |
| FRED | `FREDData` | Budget's table of who holds the debt, and Ask's `query_fred` tool. No score uses it |

### Target Data Flow

```
                    ┌──────────────────────────────────┐
                    │         Data Warehouse           │
                    │  ┌──────┐ ┌──────┐ ┌──────┐     │
                    │  │ IRS  │ │ CPS  │ │TRADE │     │
                    │  │ SOI  │ │ ASEC │ │ DATA │     │
                    │  └──────┘ └──────┘ └──────┘     │
                    │  ┌──────┐ ┌──────┐ ┌──────┐     │
                    │  │ FRED │ │ BEA  │ │ CBO  │     │
                    │  └──────┘ └──────┘ └──────┘     │
                    └──────────────────────────────────┘
                                   │
                    ┌──────────────┼──────────────┐
                    ▼              ▼              ▼
             ┌──────────┐   ┌──────────┐   ┌──────────┐
             │Aggregate │   │ Micro-   │   │  Trade   │
             │  Data    │   │  data    │   │  Flows   │
             └──────────┘   └──────────┘   └──────────┘
                    │              │              │
                    ▼              ▼              ▼
             ┌──────────┐   ┌──────────┐   ┌──────────┐
             │CBO Model │   │TPC Model │   │Yale Model│
             └──────────┘   └──────────┘   └──────────┘
```

### The Household File

`scripts/fetch_cps_asec.py` downloads the Census Bureau's survey and checks its SHA-256, and
`python -m fiscal_model.microsim.data_builder` turns it into tax units
(`fiscal_model/microsim/tax_microdata_2024.csv`). `tax_units.py` beside it holds CBO's published
rules for who files with whom. From there:

1. `load_tax_microdata()` in `fiscal_model/data/cps_asec.py` loads the file as built. It has every
   return that the people in the survey could file, 184.6 million with those of dependents.
   `work_numbers.py` marks who may lack a Social Security number, and in step 2 a return with such
   a person becomes two, one with numbers and one without.
2. `load_default_population()` in `fiscal_model/microsim/population.py` adds the top of the income
   distribution, which a survey misses, and adjusts the weights of the returns that are filed until
   they match the IRS's returns and income for 2023 by income class and filing status. By income
   class they also match its returns with a child credit, and its workers without children who get
   the earned income credit. Families that file nothing keep their place, those with children up to
   CBO's number of children. `load_filed_returns()` leaves them out, for a comparison with IRS
   tables. `validation/household_checks.py` sets the credits of the file beside what the IRS paid.
3. `impute_salt_and_itemized()` in `fiscal_model/microsim/salt_imputation.py` draws state and local
   taxes and other deductions, which the survey does not ask about.
4. `households_in(year)` in `fiscal_model/microsim/families_by_year.py` makes the families of a
   later year, with CBO's numbers of children, adults and returns and the incomes of the returns
   behind the scores. `fiscal_model/microsim/year_law.py` makes the law of the year.
5. `MicroTaxCalculator` in `fiscal_model/microsim/engine.py` works out each unit's tax under two
   laws. The difference is the change that a table shows. `calculator_in(year)` in `year_law.py`
   gives it today's law of the year, and `distribution_laws.py` says what a proposal changes.

The scores of household credits use the families from step 4, those that file no return included,
because a refundable credit reaches them too. They need no deductions, so
`without_deductions_in` in `families_by_year.py` stops after the numbers and the incomes.

---

## API Design

### Python API

```python
from fiscal_model import PolicyType, TaxPolicy
from fiscal_model.scoring import quick_score

# Simple API — `description` and `policy_type` are required
policy = TaxPolicy(
    name="High Income Rate Increase",
    description="+2.6pp on income above $400K",
    rate_change=0.026,
    affected_income_threshold=400_000,
    policy_type=PolicyType.INCOME_TAX,
)

result = quick_score(policy)
print(f"10-year cost: ${result.total_10_year_cost:.1f}B")
```

### REST API

Shipped in `api.py` (FastAPI; `uvicorn api:app`). The endpoints are `/health`, `/readiness`,
`/summary`, `/benchmarks`, `/validation/scorecard`, `/presets`, `POST /score`,
`POST /score/views`, `POST /score/preset`, `POST /score/tariff`, `POST /olg`,
`POST /classroom/check`, `POST /ask` and `POST /ask/stream`; the schemas are served at `/docs`.
`rate_change` is a decimal fraction (`0.026` is +2.6 percentage points), and
`ten_year_deficit_impact` uses the deficit sign convention (negative reduces the deficit):

```
POST /score
{"rate_change": 0.026, "income_threshold": 400000, "dynamic": false}

200 OK (abridged)
{
    "budget_window": "FY2026-2035",
    "ten_year_deficit_impact": -513.8,
    "static_revenue_effect": 634.2,
    "behavioral_offset": 120.4,
    "year_by_year": [{"year": 2026, "final_effect": -29.9, ...}, ...],
    "credibility": {"class_label": "ordinary rate change", "n_tier1_rows": 11, ...}
}
```

The `credibility` block is the observed out-of-sample error of the policy's own class, not a
confidence interval; see `ResultCredibilityModel` in `api.py`.

With `"dynamic": true` the headline does not move. The response adds the view with economic
feedback, computed by `fiscal_model/dynamic_view.py` with responses that CBO has published. The
site's figures, Ask and the older app come from the same function:

```
POST /score
{"rate_change": 0.026, "income_threshold": 400000, "dynamic": true}

200 OK (abridged)
{
    "ten_year_deficit_impact": -513.8,
    "revenue_feedback": -39.9,
    "interest_on_existing_debt": -62.5,
    "debt_service": -100.0,
    "dynamic_adjusted_impact": -636.5,
    "dynamic_model": "CBO's published responses",
    "dynamic_assumptions": {"whose_money": "households", "share_spent": 0.29,
                            "work_from": "households", "hours_pct": -0.12},
    "gdp_effect": -0.60,
    "year_by_year": [{"year": 2026, "final_effect": -29.9, "dynamic_feedback": -2.6,
                      "interest_on_existing_debt": -0.8, "debt_service": -0.4,
                      "dynamic_effect": -28.5}, ...]
}
```

`dynamic_adjusted_impact = ten_year_deficit_impact - revenue_feedback + interest_on_existing_debt +
debt_service`, and the per-year fields sum to the ten-year ones. `debt_service` is the interest on
the debt that the proposal adds, and `gdp_effect` the sum of the ten years' changes in percent. For
a tariff `interest_on_existing_debt` is zero, because CBO's estimate holds it in the feedback.
Until 2026-09-29 these fields came from a second engine, which then put the same request at -$86.1B
and which was removed in December 2026. `tests/test_architecture_doc.py` compares the two examples
with the API's answers.

---

## Ask Assistant Architecture

The Ask assistant is a standalone subsystem layered on top of the scoring engine. It answers the site's Ask page through two FastAPI endpoints (`POST /ask` and `POST /ask/stream`), and in the older app it adds a page and a token-gated admin page. The scoring engine knows about none of these, and it has no dependency on Anthropic or on the assistant module.

### Component map

```
fiscal_model/assistant/
├── __init__.py             # public surface: FiscalAssistant, SOURCES
├── sources.py              # registry of 10 authoritative orgs + allowlist
├── system_prompt.py        # role, citation discipline, output format
├── tools.py                # 9 tools + AssistantTools dispatcher
│                           #   app-internal: get_app_scoring_context,
│                           #   get_cbo_baseline, get_validation_scorecard,
│                           #   list_presets, get_preset,
│                           #   score_hypothetical_policy
│                           #   knowledge:    search_knowledge
│                           #   live:         query_fred, web_search,
│                           #                 fetch_url (with pdfplumber)
├── benchmarks.py           # published scores set beside a reader's own
│                           # tax change, and which figure leads
├── knowledge_search.py     # BM25 over the sections of the notes and
│                           # the published proposals
├── knowledge/              # 22 hand-written notes, a link beside each
│                           # outside figure, and the rules in README.md
├── assistant.py            # FiscalAssistant — Anthropic streaming +
│                           # tool-use loop (max 4 iterations + forced
│                           # final answer fallback), prompt caching,
│                           # follow-up generation, prewarm
├── scoring_context.py      # the bounded facts the older app may attach
│                           # about the result on screen
├── citations.py            # [^N] marker post-processor; strips
│                           # markers without tool-call provenance
├── cost.py                 # token + dollar accounting with cache-hit
│                           # awareness (5-min Anthropic TTL)
├── rate_limit.py           # sqlite-backed daily cost cap, per-session
│                           # caps, cool-down, kill switch + events log
├── shared_ledger.py        # today's spending in a Redis store that
│                           # every copy of the server reads, if one is set
├── admin.py                # read-only queries powering 💼 Admin tab
└── share.py                # gzip+base64 URL-encoded Q+A payloads

fiscal_model/ui/tabs/
├── ask_assistant.py        # 💬 Ask tab — streaming chat UI, share
│                           # button, follow-up chips, dollar-sign
│                           # KaTeX safety, secret-promotion diagnostic
└── assistant_admin.py      # 💼 Admin tab (token-gated)
```

### Tool-use loop

Mirrors the standard Anthropic agentic pattern but with three notable
guards:

1. **Iteration cap (`MAX_TOOL_ITERATIONS = 4`).** Prevents
   tool-call spirals that previously wasted budget and never produced
   a final answer.
2. **Forced final answer.** When the cap is hit, the loop fires one
   more call with `tools=[]` so the model must commit to text rather
   than another tool call. The user always sees a real answer.
3. **No inline tool announcements.** Tool calls are recorded in the
   `last_provenance` list for audit but never streamed back to the
   user — readers see only the answer and `[^N]` footnotes. Deployers
   debugging tool use can set `ASSISTANT_SHOW_TOOLS=1` for a developer
   expander.

### A reader's own tax change

`score_hypothetical_policy` prices each tax with the module for what it
falls on, and declines what the calculator cannot price, with the reason.
`benchmarks.py` then looks for published scores of the same kind of change
to today's law and puts the closest on the size of the reader's change. The
answer leads with the calculator's figure. A published score leads only
when the calculator is more than a factor of two from every one of them.

### Citation enforcement

Citations are checked structurally, not heuristically. The system
prompt requires `[^N]` markers on every numerical claim, and
`citations.annotate_unsupported()` cross-references each marker
against the per-turn provenance log. A marker is supported when
either:

- The footnote gives no link and an app-internal tool was called this
  turn (whose result the model used to write the claim), OR
- The footnote gives a link the model received this turn. For a fetched
  page, a web-search result or a note's main source, any page on the
  same site passes. For a link printed inside a note's text, the page
  itself has to match, because one note links to many sites.

Unsupported markers are replaced with `[citation needed]` and the
count is reported back to the user as a defect signal.

### The notes

The 22 notes in `assistant/knowledge/*.md` are written by hand from the
sources they link to. The lines at the top give the main `source:`, its
`org:` and `year:`, and `keywords:` with other names for the subject, so
that a question about "revenue forgone" finds "tax expenditures". The
search scores each section with BM25, picks the notes with the best
sections, and returns up to four whole sections from the best note, two
from the second and one from each of the others.

`data_files/assistant/note_links.csv` lists every outside link with the
day it was last opened. `tests/test_knowledge_search.py` compares the list
with the notes and asks about fifty questions of the search.
`tests/test_knowledge_figures.py` pins the figures that come from this
calculator. The folder's `README.md` has the rules for writing a note, and
a script starts one:

```bash
python scripts/refresh_knowledge.py --url <authoritative-url> --slug <stem> ...
```

It fetches the page as the `fetch_url` tool does (allowlisted domains,
`pdfplumber` for PDFs) and writes a file with the page's text to read and
replace. cbo.gov and ssa.gov often answer a script with 403, and those
pages have to be read in a browser.

### Cost control + telemetry

`fiscal_model/assistant/rate_limit.py` owns both jobs from a single
sqlite table (`assistant_events`). Every turn writes one row capturing
session id, model, tokens, cost, elapsed, tool list, stripped-marker
count, and any error. Before each new turn:

- **Disabled?** → kill switch (`ASSISTANT_DISABLED=1`).
- **Daily cap exceeded?** → friendly "budget resets at UTC midnight".
- **Session cap exceeded?** → "clear conversation to start a new one".
- **Cool-down?** → "please wait Ns".

The Streamlit page and the FastAPI endpoints use the same limiter. Where
they run on one machine they also share the sqlite file, and with it one
daily cap. On Vercel each running copy of the engine keeps its own file
under `/tmp`, so the cap holds per copy unless a shared store is set
(`shared_ledger.py`, `engine/README.md`). The admin page (`💼 Admin`, gated by
`ASSISTANT_ADMIN_TOKEN` matching `?admin=<token>`) reads the same
table for KPIs, charts, and the recent-turn list.

### Sharing (older app)

`fiscal_model/assistant/share.py` encodes a Q+A pair (with truncated
provenance) as `gzip → base64url → query-param token`. Recipients land
on the Ask tab with the exact Q+A rendered. Storage is *in the URL*,
so share links survive Streamlit Cloud container restarts without a
backend database. SHARE_SCHEMA_VERSION carries forward-compat; a 200KB
decoded-size guard prevents decompression-bomb attacks.

### Streaming protocol

The non-streaming `POST /ask` returns the full answer plus metadata in
one JSON response. The streaming `POST /ask/stream` emits Server-Sent
Events:

```
event: token
data: <chunk-of-answer>

event: token
data: <next-chunk>

event: done
data: {"model": "...", "tool_calls": [...], "usage": {...},
       "stripped_citation_markers": [], "session_id": "...",
       "elapsed_s": 5.41}
```

Pre-stream errors return a normal HTTP 4xx/5xx. In-stream errors emit
a terminal `event: error` frame.

### Health/readiness integration

`check_health()` exposes an `assistant` component with three
sub-signals (API key present, knowledge corpus non-empty, usage db
reachable). The component is explicitly **excluded** from the overall
health/readiness verdict (`required=False`) because the assistant is
an optional layer — a deployment with no Anthropic key should still
show overall `ok` provided the scoring engine is healthy.

---

## Deployment

### Current (One Repository, Three Deployments)

| Part | Where it runs | What it does |
|------|---------------|--------------|
| `web/` | Vercel (Next.js) | The public site, built from `site_data/` |
| `engine/` | Vercel (one Python function) | `api.py`: custom runs, Generations, classroom answers, Ask |
| `app.py` | Streamlit Community Cloud | The older app, with a banner that points to the site |
| `.github/workflows/` | GitHub Actions | Tests on Python 3.10 to 3.13, the site's tests, the accuracy limits and the nightly export |

Each Vercel project builds only from `main`, and only when a file it uses has changed
(`scripts/vercel_ignored_build.sh`). `classroom_app.py` runs the older classroom pages locally.

### Future (Multi-Service)

```
┌─────────────────────────────────────────────────────────────┐
│                        Load Balancer                         │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
┌───────────────┐    ┌───────────────┐    ┌───────────────┐
│   Frontend    │    │   API Server  │    │   Worker      │
│  (Streamlit)  │    │   (FastAPI)   │    │  (Celery)     │
└───────────────┘    └───────────────┘    └───────────────┘
                              │                     │
                              ▼                     ▼
                     ┌───────────────┐    ┌───────────────┐
                     │    Redis      │    │   Postgres    │
                     │   (cache)     │    │   (results)   │
                     └───────────────┘    └───────────────┘
```

---

## Performance Considerations

### Current Performance

Rough times on a machine with four cores, December 2026:

| Operation | Time | Notes |
|-----------|------|-------|
| One score | about 0.2 seconds | The dynamic view adds almost nothing |
| First request after the engine has been idle | about 3 seconds | The data files are loaded, and the comparisons that belong to the answer are worked out, once |
| "Who pays" and the economic view of a change typed into Tailor | about 0.6 seconds | The tax of every family in the household file is worked out under two laws. The tables by income share one run |
| All comparisons with published figures | 10 to 25 seconds | In a fresh process. An answer asks only for the categories it shows (`rows_in` in `validation/scorecard.py`) |

### Future Optimization

1. **Caching**: Redis cache for common policy results
2. **Precomputation**: Pre-score common parameter combinations (the site's proposals already are, in `site_data/`)
3. **Parallel**: Multi-process for policy packages
4. **JIT**: Numba for OLG solver inner loops

---

*Last Updated: December 2026*

