"""
Tool implementations for the Ask assistant.

Each tool has:
1. An Anthropic tool_use schema in :data:`TOOL_SCHEMAS`.
2. A Python implementation as a method on :class:`AssistantTools`.

The dispatcher :meth:`AssistantTools.dispatch` routes a tool name to its
implementation and returns a JSON-serializable result dict. Errors are
caught and returned as ``{"error": "..."}`` so the agentic loop never
crashes on a single bad tool call.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from ..baseline import APP_DEFAULT_START_YEAR
from ..policies_core import DEFAULT_ORDINARY_INCOME_BASE
from ..policy_status import STATUS_AS_OF, get_policy_status
from ..validation import current_evidence
from .benchmarks import build_capability_gate
from .citations import links_in
from .sources import (
    SOURCES,
    allowlisted_domain,
    fetch_target_host,
    web_search_allowed_domains,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Accuracy wording for scored hypotheticals
# ---------------------------------------------------------------------------
# These figures used to be typed into the strings below and went stale when
# PR #173 moved the out-of-sample tier (the model kept being told "18.0% mean
# over 44 cases" after the tier read 15.2%). They are read from the generated
# evidence report instead, and each helper degrades to a sentence with no
# figure rather than a wrong one if the report cannot be read.


def _generic_path_note(policy: Any) -> str:
    """The generic path's accuracy, as its own class's miss — never the pooled
    mean alone, because the tier is eight classes that differ by a factor of 9."""
    from fiscal_model.validation.policy_classes import (
        POLICY_CLASS_WORDS,
        classify_policy_object,
    )

    oos = current_evidence.out_of_sample()
    slug = classify_policy_object(policy)
    cls = current_evidence.policy_class(slug)
    if cls and oos:
        return (
            f"on {POLICY_CLASS_WORDS[slug]} it misses published scores by "
            f"{cls['mean_abs_error']}% on average over {cls['n']} option checks; over "
            f"all {oos['n']} option checks, by {oos['mean_abs_error']}%"
        )
    if oos:
        return (
            "none of the option checks is on this kind of policy; over all "
            f"{oos['n']} of them the calculator misses published scores by "
            f"{oos['mean_abs_error']}% on average"
        )
    return "how far it misses published scores is on the site's Audit page"


def _corporate_path_note() -> str:
    """How far the corporate module is from the estimates it is compared with.

    The first figure is the row behind the 28% page: Tax Foundation's July 2026
    estimate of the rate alone, on the law since July 2025. Until 2026-12-23 it
    was Treasury's FY2025 Green Book row, whose scope also moves GILTI.
    """
    row = current_evidence.quoted_row("corporate_28_current_law")
    cls = current_evidence.policy_class("corporate")
    parts = []
    if row:
        parts.append(
            f"{row['abs_percent_error']}% from Tax Foundation's July 2026 estimate "
            "of a 28% rate"
        )
    if cls:
        parts.append(
            f"{cls['mean_abs_error']}% on average over {cls['n']} option checks, each a "
            "rate 1 point higher"
        )
    return "; ".join(parts) if parts else "how far it misses is on the site's Audit page"


def _tier_contrast() -> str:
    """The groups of comparisons the assistant must not merge, with their live
    figures and under the website's names (``web/lib/tiers.ts``)."""
    fitted = current_evidence.calibrated("fitted")
    worked_out = current_evidence.calibrated("reconstruction")
    oos = current_evidence.out_of_sample()
    if fitted and worked_out and oos:
        return (
            "Three groups of comparisons to keep apart. \"Tuned to match\": the amount "
            "was set from an existing figure for the policy, so the "
            f"{fitted['mean_abs_error']}% mean over {fitted['n']} of them is not a test. "
            "\"Real-policy checks\": worked out from data and compared with a published "
            f"score, {worked_out['mean_abs_error']}% mean over {worked_out['n']}. "
            "\"Option checks\": standard CBO, JCT and Treasury options the calculator was "
            f"never tuned to, {oos['mean_abs_error']}% mean over {oos['n']}, varying by "
            "kind of policy. Say which group a comparison comes from."
        )
    return (
        "\"Tuned to match\", \"real-policy checks\" and \"option checks\" are different "
        "groups of comparisons. Say which group a comparison comes from."
    )


#: How many presets one ``get_validation_scorecard`` answer carries.
_MAX_SCORECARD_ROWS = 50


def _no_published_score(preset_name: str) -> dict[str, Any] | None:
    """Why no figure can be quoted as this preset's published score, and the closest ones.

    ``None`` when the preset has a published score. The comparison figure the
    app keeps for an unscored preset is never handed to the model, which would
    have to credit it to somebody.
    """
    from ..validation.credibility import no_published_score

    unscored = no_published_score(preset_name)
    if unscored is None:
        return None
    return {
        "no_published_score": unscored.reason,
        "closest_published_figures": [
            {"source": figure.source, "figure": figure.text, "source_url": figure.url}
            for figure in unscored.closest
        ],
    }


def _published_range(preset_name: str) -> dict[str, Any]:
    """Both ends of a preset's published figure where its source prints only a range.

    Empty for every other preset. The figure the app keeps for a range is one
    end of it, and quoted alone it would read as somebody's score.
    """
    from ..preset_ids import ALL_ID_BY_LABEL
    from ..ui.preset_validation import published_range_for

    ends = published_range_for(ALL_ID_BY_LABEL.get(preset_name, ""))
    return {"published_range_billions": list(ends)} if ends else {}


#: Years in the scoring window; a hypothetical shorter than this sunsets.
SCORING_WINDOW_YEARS = 10

#: The tool's spending ``policy_type`` values and the ``SpendingPolicy``
#: category each one is. The dataclass derives ``policy_type`` from
#: ``category``, so passing the type alone would score every request as
#: nondefense.
_SPENDING_CATEGORY_BY_TYPE: dict[str, str] = {
    "discretionary_nondefense": "nondefense",
    "discretionary_defense": "defense",
    "mandatory_spending": "mandatory",
}


#: The tool's ``policy_type`` values that change a tax rate.
_RATE_CHANGE_TYPES = ("income_tax", "capital_gains_tax", "payroll_tax", "corporate_tax")

#: The site's own proposals (stable ids) to offer where the tool has no score.
_ESTATE_PROPOSALS = ("estate-exemption-3-5m", "estate-repeal", "estate-extend-tcja")
_EARNINGS_LEVEL_PROPOSALS = (
    "ss-donut-250k",
    "ss-cap-eliminate",
    "ss-cap-90pct",
    "ss-payroll-rate-13-4",
)


def _ready_made(preset_ids: tuple[str, ...]) -> str:
    """The proposals already on the site that come closest to a declined question."""
    from ..preset_ids import display_name, label_for_preset_id

    names = "; ".join(f"'{display_name(label_for_preset_id(i))}'" for i in preset_ids)
    return f"The site has scored these proposals, and search_knowledge finds them: {names}."


def _why_no_score(
    policy_type: str,
    *,
    rate_change: float,
    income_level: float,
    spending_change_billions: float,
) -> str | None:
    """Why the tool has no score for these arguments, with what to do instead.

    ``None`` when it can score them. Until 2026-12-25 every tax except the
    corporate one was priced on individual incomes, whatever it falls on. Five
    more points on the estate tax above $3.5 million came back as $522 billion
    over ten years, where CBO expects the whole estate and gift tax to raise $388
    billion.
    """
    if policy_type in _SPENDING_CATEGORY_BY_TYPE:
        if spending_change_billions:
            return None
        return (
            "Give spending_change_billions, the change in yearly spending in billions of "
            "dollars. A cut is negative."
        )
    if policy_type == "estate_tax":
        return (
            "This tool cannot score a change to the estate tax. That tax falls on wealth at "
            "death, and the tool prices yearly incomes, earnings and profits. "
            f"{_ready_made(_ESTATE_PROPOSALS)}"
        )
    if policy_type not in _RATE_CHANGE_TYPES:
        return (
            f"This tool cannot score policy_type {policy_type!r}. It scores "
            f"{', '.join((*_RATE_CHANGE_TYPES, *_SPENDING_CATEGORY_BY_TYPE))}."
        )
    if not rate_change:
        return (
            "Give rate_change as a decimal fraction: 0.02 is 2 points more, and -0.02 is "
            "2 points less."
        )
    if abs(rate_change) >= 1.0:
        return (
            f"rate_change {rate_change:g} would be {rate_change * 100:g} points. Give it as a "
            "decimal fraction: 0.02 is 2 points more."
        )
    if income_level < 0.0:
        return "affected_income_threshold cannot be negative. 0 means everyone."
    if policy_type == "corporate_tax":
        from fiscal_model.corporate import CURRENT_CORPORATE_RATE

        if income_level:
            return (
                "A corporate rate change is priced on the profits of every corporation, so it "
                "has no income threshold. Call again without affected_income_threshold only if "
                "the question is about every corporation."
            )
        if CURRENT_CORPORATE_RATE + rate_change < 0.0:
            return (
                f"The corporate rate is {CURRENT_CORPORATE_RATE:.0%}, so it cannot fall by "
                f"{abs(rate_change) * 100:g} points."
            )
    if policy_type == "payroll_tax" and income_level:
        return (
            "This tool scores a payroll tax on all earnings, so it cannot start one at an "
            "earnings level. Call again without affected_income_threshold only if the question "
            f"is about all earnings. {_ready_made(_EARNINGS_LEVEL_PROPOSALS)}"
        )
    return None


def _income_level_note(policy: Any) -> str:
    """How the calculator reads an income level the user names."""
    from fiscal_model.data.irs_soi import IRSSOIData

    year = getattr(policy, "data_year", None) or max(IRSSOIData().get_data_years_available())
    return (
        f"The calculator reads the income level in {year} dollars and lets it rise with "
        "incomes, so the change reaches about the same share of people every year. A level "
        "fixed in dollars would reach more people each year and move the deficit further. Say "
        "so when you quote the figure."
    )


def _dynamic_view_payload(policy: Any, result: Any, *, is_spending: bool) -> dict[str, Any]:
    """The app's dynamic view of a conventional run, for a tool payload.

    One run of the macro adapter that the pages use, through the same function. Before
    2026-09-29 this tool returned the scoring engine's ``EconomicModel`` feedback instead.
    """
    from fiscal_model.dynamic_view import run_dynamic_view, view_assumptions

    view, macro = run_dynamic_view(policy, result, is_spending=is_spending)
    if view is None or macro is None:
        return {
            "dynamic_view_error": (
                "The macro model did not run on this policy, so only the "
                "conventional score is available. Say so rather than "
                "estimating feedback."
            ),
        }
    return {
        "is_dynamic": True,
        "dynamic_model": view.model_name,
        "revenue_feedback_10yr_billions": view.feedback,
        "interest_on_existing_debt_10yr_billions": view.interest_on_existing_debt,
        "debt_service_10yr_billions": view.debt_service,
        "dynamic_total_10yr_billions": view.dynamic_total,
        "gdp_effect_percent_years": float(macro.cumulative_gdp_effect),
        "assumptions": view_assumptions(macro),
        "dynamic_note": (
            f"The view with economic feedback, from {view.model_name}, the same numbers "
            "as on the pages: dynamic_total_10yr_billions = raw_engine_estimate_billions "
            "- revenue_feedback_10yr_billions + interest_on_existing_debt_10yr_billions "
            "+ debt_service_10yr_billions, positive = adds to the deficit. "
            "interest_on_existing_debt is what a change in interest rates costs on the "
            "debt that is there anyway, and debt_service is interest on the debt this "
            "proposal adds. Quote the view with its label beside the conventional figure, "
            "never as the headline. Output adds up demand that fades within five years, "
            "work, and capital that follows interest rates. In assumptions, whose_money "
            "says whose money changes, share_spent how much of it is spent, and work_from "
            "where the change in work comes from. work_from = not_counted means the "
            "calculator cannot work out that change for this proposal: say so."
        ),
    }


# ---------------------------------------------------------------------------
# Anthropic tool schemas
# ---------------------------------------------------------------------------

TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "name": "get_app_scoring_context",
        "description": (
            "Return the user's currently scored policy and its results from "
            "this Fiscal Policy Calculator session, if any. Use this any time "
            "the user asks about 'this policy', 'the current run', 'why does "
            "it widen the deficit', etc."
        ),
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "get_cbo_baseline",
        "description": (
            "Return the 10-year CBO baseline projection currently loaded in "
            "this app: years, revenues, outlays, deficits, debt, and the "
            "vintage label. Use this for questions "
            "about baseline deficit/debt path."
        ),
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "get_validation_scorecard",
        "description": (
            "Return the published ten-year score of each of this app's preset "
            "policies, with who published it (CBO, JCT, Treasury, Tax Foundation "
            "and others) and where. A row with `no_published_score` has none: say "
            "so, and give its `closest_published_figures` only as figures for "
            "other policies, with what sets each apart. Use this for the "
            "published score of a specific preset."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "string",
                    "description": "Optional substring filter on policy name (case-insensitive).",
                },
            },
            "required": [],
        },
    },
    {
        "name": "list_presets",
        "description": (
            "List the names of all preset policies available in this app. "
            "Call get_preset for what one of them does. Use this when the "
            "user asks 'what can I score' or 'show me available policies'."
        ),
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "get_preset",
        "description": (
            "Return the full configuration of a single preset policy by name, "
            "with its published score, or `no_published_score` and the closest "
            "published figures when none was found, and its legal status "
            "(proposed, already law, in effect, or struck down by a court) where "
            "one is recorded."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Exact preset name (must match list_presets output).",
                },
            },
            "required": ["name"],
        },
    },
    {
        "name": "score_hypothetical_policy",
        "description": (
            "Run the calculator on a tax or spending change the user describes. "
            "Returns the 10-year deficit impact, year-by-year effects, and "
            "(optionally) the app's dynamic view. Use this for requests like "
            "'score a 25% corporate rate' or 'what if the top marginal rate "
            "were 45%'. It scores points on ordinary income-tax rates or on all "
            "income above a level, points on the tax on long-term gains and "
            "dividends, a flat tax on all earnings, a corporate rate, and a "
            "yearly amount of spending. It cannot score the estate tax, a "
            "credit, a deduction, a tariff or a program's rules: use "
            "search_knowledge to find this site's proposals on those. "
            "IMPORTANT: lead with `headline_estimate_billions` and follow "
            "`capability_note`. `closest_published_scores` holds the published "
            "scores that come closest. Give them beside the headline, each with "
            "its source, its years and what `how_it_compares` says, and never "
            "present one as a score of the user's own change unless it says so."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Short human-readable name for the policy.",
                },
                "policy_type": {
                    "type": "string",
                    "enum": [
                        "income_tax",
                        "corporate_tax",
                        "payroll_tax",
                        "capital_gains_tax",
                        "discretionary_nondefense",
                        "discretionary_defense",
                        "mandatory_spending",
                    ],
                    "description": (
                        "What changes. income_tax: ordinary rates, or a surtax "
                        "on all income (see ordinary_income_base). "
                        "capital_gains_tax: the rates on long-term gains and "
                        "qualified dividends. payroll_tax: a flat tax on all "
                        "earnings, with no maximum. corporate_tax: the "
                        "corporate rate. The other three are yearly federal "
                        "spending."
                    ),
                },
                "rate_change": {
                    "type": "number",
                    "description": (
                        "Change in tax rate as a decimal fraction. "
                        "+2.6 percentage points = 0.026. "
                        "Use a negative value for rate cuts. "
                        "For corporate, 21%→28% is +0.07."
                    ),
                },
                "affected_income_threshold": {
                    "type": "number",
                    "description": (
                        "The income, in dollars, above which an income_tax or "
                        "capital_gains_tax change applies. 0, the default, "
                        "means everyone. Leave it out for corporate_tax and "
                        "payroll_tax."
                    ),
                },
                "spending_change_billions": {
                    "type": "number",
                    "description": (
                        "For spending policies: annual spending change in "
                        "billions of dollars (positive = more spending)."
                    ),
                },
                "duration_years": {
                    "type": "integer",
                    "description": "Years the policy is in force (default 10).",
                },
                "dynamic": {
                    "type": "boolean",
                    "description": (
                        "If true, add the view with economic feedback, worked "
                        "out from responses that CBO has published: revenue "
                        "feedback, interest on existing debt, interest on added "
                        "debt, and a total = conventional - feedback + both "
                        "kinds of interest. The headline stays the conventional "
                        "score. Default false."
                    ),
                },
                "ordinary_income_base": {
                    "type": "boolean",
                    "description": (
                        "Which income base an individual rate change is "
                        "priced on. True (the default) is the ORDINARY base: "
                        "an ordinary-bracket rate change does not reach "
                        "long-term capital gains or qualified dividends. "
                        "Set false for an AGI-INCLUSIVE surtax stated on "
                        "total income above a threshold - a Medicare-style "
                        "surcharge on wage and investment income, or a "
                        "millionaire surtax on AGI. The second reaches more "
                        "income and does not raise more in proportion, because "
                        "people sell less when gains are taxed more. Read the "
                        "base off the proposal rather than guessing from its "
                        "shape, and state which one the answer used."
                    ),
                },
            },
            "required": ["name", "policy_type"],
        },
    },
    {
        "name": "search_knowledge",
        "description": (
            "Search the site's notes on CBO, JCT, PWBM, TPC, SSA and other "
            "reports, and the proposals this site has scored. Returns up to k "
            "notes or proposals, each with the sections that fit the query. "
            "Cite the link printed beside the figure you use. If a figure has "
            "no link of its own, cite that result's source_url."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search terms; use natural-language keywords.",
                },
                "k": {
                    "type": "integer",
                    "description": "Number of notes or proposals to return (1-10, default 4).",
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "query_fred",
        "description": (
            "Fetch the recent observations of a FRED time series by ID "
            "(GDPC1, UNRATE, FEDFUNDS, GS10, CPIAUCSL, PAYEMS, etc.). "
            "Returns the most recent N points and summary statistics."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "series_id": {
                    "type": "string",
                    "description": "FRED series ID, e.g. 'GDPC1', 'UNRATE'.",
                },
                "n_recent": {
                    "type": "integer",
                    "description": "Number of most-recent observations to return (1-60, default 12).",
                },
            },
            "required": ["series_id"],
        },
    },
    {
        "name": "fetch_url",
        "description": (
            "Fetch the textual content of a single URL. Only allowlisted "
            "authoritative domains are accepted: " + ", ".join(web_search_allowed_domains()) +
            ". PDFs are parsed via pdfplumber. Returns extracted text (truncated)."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "Full HTTPS URL. Must be an allowlisted domain.",
                },
                "max_chars": {
                    "type": "integer",
                    "description": "Truncate returned text to this many characters (default 6000).",
                },
            },
            "required": ["url"],
        },
    },
]


def web_search_tool_definition() -> dict[str, Any]:
    """Anthropic native web_search tool, restricted to allowlisted domains.

    Returned separately because it uses a server-side tool type rather than
    a custom function schema. Wired into the assistant via
    :meth:`FiscalAssistant._tool_kwargs`.
    """
    return {
        "type": "web_search_20250305",
        "name": "web_search",
        "max_uses": 5,
        "allowed_domains": web_search_allowed_domains(),
    }


# ---------------------------------------------------------------------------
# Tool implementations
# ---------------------------------------------------------------------------


def _safe_jsonable(obj: Any, *, max_depth: int = 6) -> Any:
    """Convert ``obj`` to a JSON-serializable structure (best effort)."""
    if max_depth <= 0:
        return repr(obj)
    if obj is None or isinstance(obj, (bool, int, float, str)):
        return obj
    if isinstance(obj, dict):
        return {str(k): _safe_jsonable(v, max_depth=max_depth - 1) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_safe_jsonable(v, max_depth=max_depth - 1) for v in obj]
    # numpy / pandas
    try:
        import numpy as np

        if isinstance(obj, np.ndarray):
            return [_safe_jsonable(v, max_depth=max_depth - 1) for v in obj.tolist()]
        if isinstance(obj, np.generic):
            return obj.item()
    except ImportError:
        pass
    if hasattr(obj, "isoformat"):
        try:
            return obj.isoformat()
        except Exception:
            pass
    if hasattr(obj, "value"):  # Enum-ish
        try:
            return obj.value
        except Exception:
            pass
    if hasattr(obj, "__dict__"):
        try:
            return _safe_jsonable(vars(obj), max_depth=max_depth - 1)
        except Exception:
            pass
    return repr(obj)


class AssistantTools:
    """Bundle of injected app dependencies + per-turn session state.

    Each public method corresponds to a tool name in :data:`TOOL_SCHEMAS`.
    """

    def __init__(
        self,
        *,
        scorer: Any,
        baseline: Any,
        cbo_score_map: dict[str, dict[str, Any]],
        presets: dict[str, dict[str, Any]],
        fred_data: Any = None,
        knowledge_searcher: Any = None,
        policy_types: Any = None,
        tax_policy_cls: Any = None,
        spending_policy_cls: Any = None,
    ) -> None:
        self._scorer = scorer
        self._baseline = baseline
        self._cbo_score_map = cbo_score_map
        self._presets = presets
        self._fred_data = fred_data
        self._knowledge_searcher = knowledge_searcher
        self._policy_types = policy_types
        self._tax_policy_cls = tax_policy_cls
        self._spending_policy_cls = spending_policy_cls
        # Per-turn scoring context, set by the assistant before dispatch.
        self._scoring_context: dict[str, Any] | None = None
        # Provenance trail of every successful tool call this turn.
        self.provenance: list[dict[str, Any]] = []

    def spawn(self) -> AssistantTools:
        """A copy for one request: same scorer/baseline/knowledge, fresh turn state."""
        import copy

        clone = copy.copy(self)
        clone._scoring_context = None
        clone.provenance = []
        return clone

    # ---- per-turn hooks --------------------------------------------------

    def set_scoring_context(self, ctx: dict[str, Any] | None) -> None:
        self._scoring_context = ctx

    def reset_provenance(self) -> None:
        self.provenance = []

    # ---- dispatcher ------------------------------------------------------

    def dispatch(self, tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
        """Run a tool by name. Always returns a dict (never raises)."""
        impl = getattr(self, f"tool_{tool_name}", None)
        if impl is None:
            return {"error": f"unknown tool {tool_name!r}"}
        try:
            result = impl(**(args or {}))
        except TypeError as exc:
            return {"error": f"bad arguments to {tool_name}: {exc}"}
        except Exception as exc:
            logger.exception("Tool %s failed", tool_name)
            return {"error": f"{type(exc).__name__}: {exc}"}
        # Record provenance for citation post-processing. ``urls`` captures the
        # source URLs this tool actually surfaced (knowledge snapshots, FRED
        # series, fetched pages) so the citation checker can verify each
        # footnote against the grounded set rather than trusting all-or-nothing.
        # ``pages`` holds the links printed inside the passages a knowledge
        # search returned, which is where most figures in the notes are sourced.
        self.provenance.append(
            {
                "tool": tool_name,
                "args": args,
                "result_summary": _summarize(result),
                "urls": _collect_urls(result),
                "pages": _collect_pages(result) if tool_name == "search_knowledge" else [],
                # Reader-facing source records (title / publisher / date /
                # URL) so the Ask tab can render a real numbered "Sources"
                # row instead of a tool-name dump.
                "sources": collect_source_records(tool_name, args or {}, result),
            }
        )
        return _safe_jsonable(result)

    # ---- app-internal tools ---------------------------------------------

    def tool_get_app_scoring_context(self) -> dict[str, Any]:
        if not self._scoring_context:
            return {
                "status": "no_active_policy",
                "message": (
                    "User has not scored a policy in this session. Use "
                    "score_hypothetical_policy or list_presets if relevant."
                ),
            }
        return {"status": "active", "scoring": self._scoring_context}

    def tool_get_cbo_baseline(self) -> dict[str, Any]:
        proj = self._baseline
        if proj is None:
            return {"error": "baseline not available"}
        # ``BaselineProjection`` exposes per-category arrays plus computed
        # totals as properties. Pull what we need; fall back gracefully if
        # the object is some other baseline-like shape.
        try:
            years = list(proj.years)
            revenues = list(proj.total_revenues)
            outlays = list(proj.total_outlays)
            deficits = list(proj.deficit)
            debt = list(getattr(proj, "debt_held_by_public", []))
            nominal_gdp = list(getattr(proj, "nominal_gdp", []))
        except Exception as exc:
            return {"error": f"could not read baseline: {exc}"}

        ten_year_deficit = float(sum(deficits)) if deficits else None
        end_debt = float(debt[-1]) if debt else None
        end_gdp = float(nominal_gdp[-1]) if nominal_gdp else None
        debt_to_gdp_end = (
            round(end_debt / end_gdp * 100, 1) if end_debt and end_gdp else None
        )
        return {
            "vintage": "CBO baseline as loaded by this app (see app settings)",
            "years": years,
            "revenues_billions": revenues,
            "outlays_billions": outlays,
            "deficits_billions": deficits,
            "debt_held_by_public_billions": debt,
            "nominal_gdp_billions": nominal_gdp,
            "ten_year_cumulative_deficit_billions": ten_year_deficit,
            "end_of_window_debt_to_gdp_pct": debt_to_gdp_end,
            "source": (
                "Internal BaselineProjection. Underlying figures come from "
                "the CBO Budget and Economic Outlook (see app's baseline "
                "vintage). For the precise CBO publication URL, the assistant "
                "should search_knowledge for 'CBO baseline' or fetch the "
                "current outlook page directly."
            ),
        }

    def tool_get_validation_scorecard(self, filter: str = "") -> dict[str, Any]:
        rows: list[dict[str, Any]] = []
        f = (filter or "").lower().strip()
        for name, info in self._cbo_score_map.items():
            if f and f not in name.lower():
                continue
            rows.append(
                {
                    "preset_name": name,
                    **(
                        _no_published_score(name)
                        or {
                            "official_score_billions": info.get("official_score"),
                            "source": info.get("source"),
                            "source_date": info.get("source_date"),
                            "source_url": info.get("source_url"),
                            "notes": info.get("notes"),
                            **_published_range(name),
                        }
                    ),
                }
            )
        answer: dict[str, Any] = {"n_rows": len(rows), "rows": rows[:_MAX_SCORECARD_ROWS]}
        if len(rows) > _MAX_SCORECARD_ROWS:
            answer["note"] = (
                f"{len(rows) - _MAX_SCORECARD_ROWS} more rows are not shown. "
                "Pass a filter to find one by name."
            )
        return answer

    def tool_list_presets(self) -> dict[str, Any]:
        names = list(self._presets.keys())
        return {
            "n_presets": len(names),
            "names": names,
        }

    def tool_get_preset(self, name: str) -> dict[str, Any]:
        resolved_name = name
        spec = self._presets.get(resolved_name)
        if spec is None:
            try:
                from fiscal_model.preset_ids import resolve_preset

                canonical = resolve_preset(name)
                if canonical and canonical in self._presets:
                    resolved_name = canonical
                    spec = self._presets[canonical]
            except Exception:
                pass
        if spec is None:
            needle = name.strip().lower()
            if needle:
                for label, candidate in self._presets.items():
                    if needle in label.lower():
                        resolved_name = label
                        spec = candidate
                        break
        if spec is None:
            return {"error": f"preset {name!r} not found"}
        score = _no_published_score(resolved_name) or {
            **self._cbo_score_map.get(resolved_name, {}),
            **_published_range(resolved_name),
        }
        answer = {"name": resolved_name, "config": spec, "official_score": score}
        status = get_policy_status(resolved_name)
        if status is not None:
            # Several presets are already law, and a court struck one down; the
            # score alone does not say so.
            answer["legal_status"] = {
                "status": status.label,
                "note": status.note,
                "as_of": status.as_of or STATUS_AS_OF,
            }
        return answer

    def tool_score_hypothetical_policy(
        self,
        *,
        name: str,
        policy_type: str,
        rate_change: float = 0.0,
        affected_income_threshold: float = 0.0,
        spending_change_billions: float = 0.0,
        duration_years: int = 10,
        dynamic: bool = False,
        ordinary_income_base: bool = DEFAULT_ORDINARY_INCOME_BASE,
    ) -> dict[str, Any]:
        if self._scorer is None or self._policy_types is None:
            return {"error": "scoring engine not available"}

        try:
            pt = self._policy_types(policy_type)
        except ValueError:
            return {"error": f"unknown policy_type {policy_type!r}"}

        rate_change = float(rate_change or 0.0)
        income_level = float(affected_income_threshold or 0.0)
        no_score = _why_no_score(
            policy_type,
            rate_change=rate_change,
            income_level=income_level,
            spending_change_billions=float(spending_change_billions or 0.0),
        )
        if no_score is not None:
            return {"error": no_score}

        is_spending = policy_type in _SPENDING_CATEGORY_BY_TYPE

        # Open the hypothetical on the same year the scorer's window does.
        # Left to the dataclass default it would start a year before the
        # window and be scored one year further into its own phase-in and
        # growth path than the window it is reported over.
        start_year = int(getattr(self._scorer, "start_year", APP_DEFAULT_START_YEAR))

        # ``Policy`` only honours ``duration_years`` when ``sunset=True``;
        # without it a "3-year" policy is scored as a ten-year one and the
        # argument is a silent no-op. A duration that covers the whole window
        # needs no sunset (and keeps every full-window score byte-identical).
        try:
            duration_years = int(duration_years)
        except (TypeError, ValueError):
            return {"error": f"duration_years must be an integer, got {duration_years!r}"}
        sunset = duration_years < SCORING_WINDOW_YEARS

        # Each tax is priced by the module for what it falls on. Until
        # 2026-12-25 only the corporate rate was, and every other type was a
        # plain ``TaxPolicy``: two more points on capital gains was priced on
        # ordinary income, at $2,911 billion where CBO has $129 billion.
        common: dict[str, Any] = {
            "name": name,
            "description": f"Assistant hypothetical: {name}",
            "policy_type": pt,
            "start_year": start_year,
            "duration_years": duration_years,
            "sunset": sunset,
        }
        try:
            if is_spending:
                # ``SpendingPolicy`` names the amount
                # ``annual_spending_change_billions`` and re-derives
                # ``policy_type`` from ``category``. Until 2026-09-29 this
                # passed ``spending_change_billions``, which the dataclass
                # rejects, so every spending hypothetical came back as "could
                # not construct policy".
                policy = self._spending_policy_cls(
                    **common,
                    annual_spending_change_billions=spending_change_billions,
                    category=_SPENDING_CATEGORY_BY_TYPE[policy_type],
                )
                scoring_path = (
                    "spending path: the yearly amount given, growing "
                    f"{policy.annual_growth_rate:.0%} a year and spent in the year it is "
                    "provided"
                )
            elif policy_type == "corporate_tax":
                from fiscal_model.corporate import CorporateTaxPolicy

                policy = CorporateTaxPolicy(**common, rate_change=rate_change)
                scoring_path = f"corporate-tax module ({_corporate_path_note()})"
            elif policy_type == "capital_gains_tax":
                # Built as ``POST /score`` builds it: 0.0 leaves the rate and
                # the gains above this income to the IRS data, and the response
                # is the module's own.
                from fiscal_model.policies import CapitalGainsPolicy

                policy = CapitalGainsPolicy(
                    **common,
                    rate_change=rate_change,
                    affected_income_threshold=income_level,
                    baseline_capital_gains_rate=0.0,
                    baseline_realizations_billions=0.0,
                )
                scoring_path = (
                    "capital-gains module, on long-term gains and qualified dividends "
                    f"({_generic_path_note(policy)})"
                )
            elif policy_type == "payroll_tax":
                # The design of CBO's payroll option: one rate on all earnings,
                # from January, paid by employees.
                from fiscal_model.payroll import PayrollTaxPolicy, PayrollTaxType

                policy = PayrollTaxPolicy(
                    **common,
                    payroll_tax_type=PayrollTaxType.NEW_EARNINGS_TAX,
                    new_payroll_tax_rate=rate_change,
                    employer_share=0.0,
                    effective_month=1,
                )
                scoring_path = (
                    "payroll module, as a flat tax on all earnings with no maximum, paid by "
                    f"employees ({_generic_path_note(policy)}). A change to the Social "
                    "Security rate would stop at the taxable maximum and move the deficit less"
                )
            else:
                # The base is an attribute of the policy, never this call
                # site's opinion. Left unpassed it takes the same default
                # Tailor's checkbox starts on and the composer gives a preset
                # that declares nothing, so Ask and Tailor agree by
                # construction rather than by coincidence. Until 2026-09-09
                # this took the dataclass literal ``False`` while Tailor took
                # ``True``, and the same question answered here and there
                # differed by 1.89x.
                policy = self._tax_policy_cls(
                    **common,
                    rate_change=rate_change,
                    affected_income_threshold=income_level,
                    ordinary_income_base=bool(ordinary_income_base),
                )
                scoring_path = f"income-tax path ({_generic_path_note(policy)})"
        except Exception as exc:
            return {"error": f"could not construct policy: {exc}"}

        try:
            # Always a conventional run. A dynamic request adds the app's own
            # dynamic view below; ``score_policy(dynamic=True)`` would run
            # ``EconomicModel``, a different model from the app's view.
            result = self._scorer.score_policy(policy, dynamic=False)
        except Exception as exc:
            error = f"scoring failed: {exc}"
            if policy_type == "capital_gains_tax" and rate_change < 0.0:
                error += (
                    " The lowest rate on gains is already 0%, so ask which income level the "
                    "cut should start above."
                )
            return {"error": error}

        engine_estimate = float(getattr(result, "total_10_year_cost", 0.0))

        # ---- capability gate -------------------------------------------
        # The calculator's figure leads. The gate puts the closest published
        # scores beside it, and takes the lead away from a figure that is far
        # from all of them.
        gate = build_capability_gate(
            policy_type=policy_type,
            rate_change=rate_change,
            income_threshold=income_level,
            engine_estimate_billions=engine_estimate,
            ordinary_income_base=bool(ordinary_income_base),
            stays_in_force=not sunset,
        )

        payload: dict[str, Any] = {
            "name": name,
            "policy_type": policy_type,
            "ten_year_deficit_impact_billions": gate["headline_estimate_billions"],
            "raw_engine_estimate_billions": engine_estimate,
            "static_deficit_total_billions": float(getattr(result, "total_static_cost", 0.0)),
            "revenue_feedback_10yr_billions": 0.0,
            "is_dynamic": False,
            "years": getattr(result, "years", None),
            "final_deficit_by_year": getattr(result, "final_deficit_effect", None),
            "scoring_path": scoring_path,
            "source": (
                f"Run of FiscalPolicyScorer (this app) via the {scoring_path}. "
                f"{_tier_contrast()}"
            ),
        }
        # Say which income base produced the number, so the assistant can say
        # it too. Only an individual rate change has one: the corporate module
        # prices profits and a spending path has no income base at all.
        base_flag = getattr(policy, "ordinary_income_base", None)
        if base_flag is not None and policy_type == "income_tax":
            payload["income_base"] = "ordinary" if base_flag else "agi_inclusive"
            payload["income_base_note"] = (
                "Priced on the ORDINARY income base: the rate change is applied "
                "to marginal income net of long-term capital gains and qualified "
                "dividends, which an ordinary-bracket rate does not reach. Say so "
                "when you quote the figure. A surtax on all income above the same "
                "threshold is a different policy. At $400,000 it reaches roughly 1.3x "
                "this income, but people sell less when gains are taxed more, so a few "
                "points raise about a tenth less than here and ten points about a quarter "
                "less. Re-run with ordinary_income_base=false if that is what was asked."
                if base_flag
                else "Priced on the AGI-INCLUSIVE base: the rate applies to all "
                "income above the threshold, capital gains and qualified "
                "dividends included, which is how a Medicare-style surcharge or "
                "an AGI surtax is scored. Say so when you quote the figure. Gains and "
                "dividends respond here as they do to a change in the capital gains "
                "rate, which takes back most of what the surtax would raise on them. An "
                "ordinary-bracket rate change at the same threshold is a different "
                "policy: at $400,000 it reaches roughly three quarters of this income, "
                "and a few points raise about a tenth more."
            )
        if income_level and not is_spending:
            payload["income_level_note"] = _income_level_note(policy)

        if dynamic:
            payload.update(
                _dynamic_view_payload(policy, result, is_spending=is_spending)
            )

        payload.update(gate)
        return payload

    # ---- knowledge -------------------------------------------------------

    def tool_search_knowledge(self, *, query: str, k: int = 4) -> dict[str, Any]:
        if self._knowledge_searcher is None:
            return {"hits": [], "note": "knowledge corpus not initialized"}
        k = max(1, min(int(k), 10))
        try:
            hits = self._knowledge_searcher.search(query, k=k)
        except Exception as exc:
            return {"error": f"knowledge search failed: {exc}"}
        return {"query": query, "n_hits": len(hits), "hits": hits}

    # ---- live external ---------------------------------------------------

    def tool_query_fred(self, *, series_id: str, n_recent: int = 12) -> dict[str, Any]:
        n_recent = max(1, min(int(n_recent), 60))
        if self._fred_data is None:
            return {"error": "FRED client not configured"}
        try:
            # Prefer raw fetch via the underlying fredapi client if available.
            fred_client = getattr(self._fred_data, "_fred", None)
            if fred_client is None or not getattr(self._fred_data, "is_available", lambda: False)():
                return {
                    "error": (
                        "Live FRED unavailable in this environment "
                        "(missing FRED_API_KEY or network)."
                    )
                }
            series = fred_client.get_series(series_id)
            tail = series.tail(n_recent)
            obs = [
                {"date": str(idx.date() if hasattr(idx, "date") else idx), "value": float(v)}
                for idx, v in tail.items()
                if v == v  # filter NaN
            ]
            return {
                "series_id": series_id,
                "n_observations": len(obs),
                "observations": obs,
                "latest": obs[-1] if obs else None,
                "source_url": f"https://fred.stlouisfed.org/series/{series_id}",
            }
        except Exception as exc:
            return {"error": f"FRED query failed: {exc}"}

    def tool_fetch_url(self, *, url: str, max_chars: int = 6000) -> dict[str, Any]:
        domain = allowlisted_domain(url)
        if domain is None:
            return {
                "error": (
                    f"URL not on allowlist. Permitted domains: "
                    f"{sorted(SOURCES[k]['domain'] for k in SOURCES)}"
                ),
            }
        max_chars = max(500, min(int(max_chars), 30_000))

        try:
            import requests
        except ImportError:
            return {"error": "requests not installed"}

        # Honest User-Agent identifying the tool and contact URL. Some
        # government sites (CBO, SSA) hard-block any non-browser UA; for
        # those, the model should prefer `web_search` (Anthropic server-
        # side) or the curated `knowledge/*.md` snapshots.
        headers = {
            "User-Agent": (
                "FiscalPolicyCalculatorBot/1.0 "
                "(+https://fiscal-policy-calculator.streamlit.app; "
                "research/citation use)"
            ),
            "Accept": "text/html,application/xhtml+xml,application/pdf",
        }
        try:
            resp, body, final_url = _safe_get(requests, url, headers)
        except FetchRefused as exc:
            return {"error": f"fetch refused: {exc}"}
        except Exception as exc:
            return {
                "error": (
                    f"fetch failed: {exc}. "
                    "If this domain blocks bot fetches (CBO/SSA commonly do), "
                    "try web_search instead or rely on search_knowledge."
                )
            }

        content_type = resp.headers.get("Content-Type", "").lower()
        is_pdf = (
            final_url.lower().split("?", 1)[0].endswith(".pdf")
            or "application/pdf" in content_type
        )

        text: str
        if is_pdf:
            text = _extract_pdf_text(body) or ""
            kind = "pdf"
        else:
            encoding = getattr(resp, "encoding", None) or "utf-8"
            try:
                html = body.decode(encoding, errors="replace")
            except LookupError:
                html = body.decode("utf-8", errors="replace")
            text = _extract_html_text(html)
            kind = "html"

        if not text:
            return {"error": "no text extracted", "kind": kind, "url": url}

        return {
            "url": url,
            "domain": domain,
            "kind": kind,
            "n_chars": len(text),
            "text": text[:max_chars],
            "truncated": len(text) > max_chars,
        }


# ---------------------------------------------------------------------------
# SSRF-safe fetching
# ---------------------------------------------------------------------------

#: Redirect hops ``fetch_url`` will follow, each re-validated on its own.
MAX_FETCH_REDIRECTS = 3
#: Hard cap on bytes read from one response.
MAX_FETCH_BYTES = 5 * 1024 * 1024


class FetchRefused(Exception):
    """A fetch (or one of its redirect hops) failed the safety checks."""


def _refuse_non_public_host(host: str) -> None:
    """Raise :class:`FetchRefused` if ``host`` resolves to a non-public address.

    A name that does not resolve here is left for the request itself to fail
    on (behind an egress proxy the proxy may be the one resolving). Note this
    is a pre-flight check, not a pin: it narrows, and does not close, DNS
    rebinding between this lookup and the connection.
    """
    import ipaddress
    import socket

    try:
        infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except OSError:
        return
    for info in infos:
        addr = str(info[4][0]).split("%", 1)[0]
        try:
            ip = ipaddress.ip_address(addr)
        except ValueError:
            continue
        if not ip.is_global:
            raise FetchRefused(f"{host} resolves to a non-public address ({ip})")


def _safe_get(requests_mod: Any, url: str, headers: dict[str, str]) -> tuple[Any, bytes, str]:
    """GET ``url`` following at most :data:`MAX_FETCH_REDIRECTS` validated hops.

    Every hop's host is derived from the URL that will really be sent and must
    be on the allowlist; redirects are never followed by ``requests`` itself,
    so a 302 from cbo.gov to ``http://127.0.0.1/`` is refused rather than
    followed. The body is read with a byte cap. Returns
    ``(response, body_bytes, final_url)``.
    """
    from urllib.parse import urljoin

    current = url
    for _hop in range(MAX_FETCH_REDIRECTS + 1):
        host = fetch_target_host(current)
        if host is None or allowlisted_domain(current) is None:
            raise FetchRefused("URL is not an allowlisted http(s) address")
        _refuse_non_public_host(host)
        resp = requests_mod.get(
            current, timeout=15, headers=headers, allow_redirects=False, stream=True
        )
        try:
            status = int(getattr(resp, "status_code", 200))
            if 300 <= status < 400 and status != 304:
                location = resp.headers.get("Location")
                if not location:
                    raise FetchRefused(f"HTTP {status} redirect with no Location")
                current = urljoin(current, location)
                continue
            resp.raise_for_status()
            declared = resp.headers.get("Content-Length")
            if declared and declared.isdigit() and int(declared) > MAX_FETCH_BYTES:
                raise FetchRefused(f"response larger than {MAX_FETCH_BYTES} bytes")
            chunks: list[bytes] = []
            total = 0
            for chunk in resp.iter_content(chunk_size=65_536):
                total += len(chunk)
                if total > MAX_FETCH_BYTES:
                    raise FetchRefused(f"response larger than {MAX_FETCH_BYTES} bytes")
                chunks.append(chunk)
            return resp, b"".join(chunks), current
        finally:
            close = getattr(resp, "close", None)
            if callable(close):
                close()
    raise FetchRefused(f"more than {MAX_FETCH_REDIRECTS} redirects")


# ---------------------------------------------------------------------------
# Extraction helpers
# ---------------------------------------------------------------------------


def _extract_html_text(html: str) -> str:
    try:
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        text = soup.get_text(separator="\n", strip=True)
        # Collapse runs of blank lines.
        lines = [ln for ln in (line.strip() for line in text.splitlines()) if ln]
        return "\n".join(lines)
    except ImportError:
        # Fallback: crude tag stripping.
        import re

        cleaned = re.sub(r"<[^>]+>", " ", html)
        cleaned = re.sub(r"\s+", " ", cleaned)
        return cleaned.strip()


def _extract_pdf_text(pdf_bytes: bytes) -> str | None:
    try:
        import io

        import pdfplumber

        out: list[str] = []
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            # Cap at first 20 pages to keep latency bounded; tables get
            # text-extracted alongside running prose.
            for page in pdf.pages[:20]:
                try:
                    page_text = page.extract_text() or ""
                except Exception:
                    page_text = ""
                out.append(page_text)
        return "\n\n".join(s for s in out if s.strip())
    except ImportError:
        logger.warning("pdfplumber not installed; cannot parse PDF")
        return None
    except Exception:
        logger.exception("PDF extraction failed")
        return None


def _summarize(result: Any) -> str:
    """Compact one-line summary of a tool result for the provenance trail."""
    try:
        s = json.dumps(_safe_jsonable(result), default=str)
    except Exception:
        s = repr(result)
    return s[:240] + ("…" if len(s) > 240 else "")


# Tool -> the reader-facing name of the thing it consulted. Used when a tool
# result carries no bibliographic detail of its own (the app's own engine,
# baseline and preset library have no external URL to cite).
_INTERNAL_SOURCE_TITLES: dict[str, str] = {
    "get_app_scoring_context": "Your current scored policy (this app)",
    "get_cbo_baseline": "CBO baseline as loaded by this app",
    "get_validation_scorecard": "This app's CBO/JCT validation scorecard",
    "list_presets": "This app's preset policy library",
    "get_preset": "This app's preset policy library",
    "score_hypothetical_policy": "This app's scoring engine",
}


def collect_source_records(
    tool_name: str,
    args: dict[str, Any],
    result: Any,
) -> list[dict[str, Any]]:
    """Extract citable source records from one tool result.

    Each record is ``{"title", "publisher", "date", "url"}`` with any field
    possibly ``None``. The Ask tab renders these as the numbered "Sources (N)"
    row under an answer, so they must be things a reader can recognise and
    (where a URL exists) follow — not tool names.
    """
    if not isinstance(result, dict) or "error" in result:
        return []

    records: list[dict[str, Any]] = []

    def _add(
        title: Any,
        *,
        publisher: Any = None,
        date: Any = None,
        url: Any = None,
    ) -> None:
        text = str(title).strip() if title else ""
        if not text:
            return
        record = {
            "title": text,
            "publisher": str(publisher).strip() if publisher else None,
            "date": str(date).strip() if date else None,
            "url": str(url).strip() if url else None,
        }
        if record not in records:
            records.append(record)

    if tool_name == "search_knowledge":
        for hit in result.get("hits") or []:
            if isinstance(hit, dict):
                _add(
                    hit.get("title"),
                    publisher=hit.get("org"),
                    date=hit.get("year"),
                    url=hit.get("source_url"),
                )
    elif tool_name == "query_fred":
        series = result.get("series_id")
        latest = result.get("latest") or {}
        _add(
            f"FRED series {series}" if series else "FRED series",
            publisher="Federal Reserve Bank of St. Louis",
            date=latest.get("date") if isinstance(latest, dict) else None,
            url=result.get("source_url"),
        )
    elif tool_name == "fetch_url":
        _add(
            result.get("url"),
            publisher=result.get("domain"),
            url=result.get("url"),
        )
    elif tool_name == "get_validation_scorecard":
        for row in (result.get("rows") or [])[:5]:
            if isinstance(row, dict) and row.get("source"):
                _add(
                    row.get("preset_name"),
                    publisher=row.get("source"),
                    date=row.get("source_date"),
                    url=row.get("source_url"),
                )
    elif tool_name == "get_preset":
        official = result.get("official_score") or {}
        if isinstance(official, dict) and official.get("source"):
            _add(
                result.get("name"),
                publisher=official.get("source"),
                date=official.get("source_date"),
                url=official.get("source_url"),
            )
        else:
            for figure in official.get("closest_published_figures") or []:
                _add(
                    f"Closest published figure to {result.get('name')}",
                    publisher=figure.get("source"),
                    url=figure.get("source_url"),
                )
            _add(_INTERNAL_SOURCE_TITLES.get(tool_name))
    elif tool_name == "score_hypothetical_policy":
        for anchor in [
            *(result.get("closest_published_scores") or []),
            *(result.get("published_scores_not_comparable") or []),
        ]:
            if isinstance(anchor, dict):
                _add(
                    anchor.get("name"),
                    publisher=anchor.get("source"),
                    date=anchor.get("source_date"),
                    url=anchor.get("source_url"),
                )
        _add(_INTERNAL_SOURCE_TITLES.get(tool_name))
    else:
        _add(_INTERNAL_SOURCE_TITLES.get(tool_name))

    return records


def _collect_urls(result: Any) -> list[str]:
    """Recursively pull every ``url``/``source_url`` value out of a tool result.

    These are the URLs the model was actually *given* this turn (knowledge
    snapshot sources, FRED series pages, fetched pages). The citation
    post-processor matches each ``[^N]`` footnote against this grounded set,
    so a fabricated external URL the model never received can be stripped even
    when other (legitimate) tools ran in the same turn.
    """
    found: list[str] = []

    def _walk(node: Any) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key in ("url", "source_url") and isinstance(value, str) and value.strip():
                    found.append(value.strip())
                else:
                    _walk(value)
        elif isinstance(node, (list, tuple)):
            for item in node:
                _walk(item)

    _walk(result)
    return found


def _collect_pages(result: Any) -> list[str]:
    """Links printed inside the passages of one ``search_knowledge`` result."""
    hits = result.get("hits") if isinstance(result, dict) else None
    return links_in("\n".join(str(hit.get("excerpt") or "") for hit in hits or []))


__all__ = [
    "TOOL_SCHEMAS",
    "AssistantTools",
    "collect_source_records",
    "web_search_tool_definition",
]
