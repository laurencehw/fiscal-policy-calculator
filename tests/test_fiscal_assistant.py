"""
Tests for the public-finance Ask assistant.

Covers:

* Tool routing through ``AssistantTools.dispatch``.
* ``fetch_url`` allowlist enforcement (positive and negative).
* BM25 search over the curated knowledge corpus (seeded files).
* End-to-end ``score_hypothetical_policy`` via the real
  ``FiscalPolicyScorer``.
* Citation post-processing: marker extraction, support detection,
  ``[citation needed]`` annotation.
* Token accounting / cost meter.
* The Anthropic stream loop, mocked: a one-tool round-trip returns the
  text it emits across two iterations.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from fiscal_model.app_data import CBO_SCORE_MAP, PRESET_POLICIES
from fiscal_model.assistant import FiscalAssistant
from fiscal_model.assistant.citations import (
    annotate_unsupported,
    extract_citation_markers,
    split_body_and_sources,
)
from fiscal_model.assistant.cost import ConversationCost
from fiscal_model.assistant.knowledge_search import KnowledgeSearcher
from fiscal_model.assistant.sources import (
    SOURCES,
    allowlisted_domain,
    web_search_allowed_domains,
)
from fiscal_model.assistant.tools import (
    TOOL_SCHEMAS,
    AssistantTools,
    web_search_tool_definition,
)
from fiscal_model.edition import LIVE_EDITION, edition_label
from fiscal_model.policies import PolicyType, SpendingPolicy, TaxPolicy
from fiscal_model.scoring import FiscalPolicyScorer

KNOWLEDGE_DIR = (
    Path(__file__).resolve().parent.parent
    / "fiscal_model"
    / "assistant"
    / "knowledge"
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def scorer() -> FiscalPolicyScorer:
    return FiscalPolicyScorer()


@pytest.fixture(scope="module")
def knowledge_searcher() -> KnowledgeSearcher:
    return KnowledgeSearcher(KNOWLEDGE_DIR)


@pytest.fixture
def tools(scorer: FiscalPolicyScorer, knowledge_searcher: KnowledgeSearcher) -> AssistantTools:
    return AssistantTools(
        scorer=scorer,
        baseline=scorer.baseline,
        cbo_score_map=CBO_SCORE_MAP,
        presets=PRESET_POLICIES,
        fred_data=None,
        knowledge_searcher=knowledge_searcher,
        policy_types=PolicyType,
        tax_policy_cls=TaxPolicy,
        spending_policy_cls=SpendingPolicy,
    )


# ---------------------------------------------------------------------------
# Sources allowlist
# ---------------------------------------------------------------------------


class TestSources:
    def test_allowlisted_domain_accepts_known_urls(self) -> None:
        assert allowlisted_domain("https://www.cbo.gov/publication/12345") == "cbo.gov"
        assert allowlisted_domain("https://www.jct.gov/publications/") == "jct.gov"
        assert (
            allowlisted_domain("https://budgetmodel.wharton.upenn.edu/issues/")
            == "budgetmodel.wharton.upenn.edu"
        )

    def test_allowlisted_domain_rejects_unknown_urls(self) -> None:
        assert allowlisted_domain("https://example.com/page") is None
        assert allowlisted_domain("https://github.com/foo") is None
        assert allowlisted_domain("not a url") is None
        assert allowlisted_domain("") is None

    def test_web_search_allowed_domains_matches_registry(self) -> None:
        configured = sorted(str(spec["domain"]) for spec in SOURCES.values())
        assert web_search_allowed_domains() == configured


# ---------------------------------------------------------------------------
# Tool dispatcher
# ---------------------------------------------------------------------------


class TestTools:
    def test_tool_schemas_have_required_fields(self) -> None:
        seen = set()
        for spec in TOOL_SCHEMAS:
            assert spec["name"] and spec["description"] and spec["input_schema"]
            assert spec["input_schema"]["type"] == "object"
            seen.add(spec["name"])
        for required in {
            "get_app_scoring_context",
            "get_cbo_baseline",
            "get_validation_scorecard",
            "list_presets",
            "score_hypothetical_policy",
            "search_knowledge",
            "fetch_url",
        }:
            assert required in seen

    def test_dispatch_unknown_tool_returns_error(self, tools: AssistantTools) -> None:
        result = tools.dispatch("does_not_exist", {})
        assert "error" in result

    def test_dispatch_records_provenance(self, tools: AssistantTools) -> None:
        tools.reset_provenance()
        tools.dispatch("list_presets", {})
        tools.dispatch("get_cbo_baseline", {})
        assert [p["tool"] for p in tools.provenance] == ["list_presets", "get_cbo_baseline"]

    def test_get_app_scoring_context_when_inactive(self, tools: AssistantTools) -> None:
        tools.set_scoring_context(None)
        result = tools.dispatch("get_app_scoring_context", {})
        assert result["status"] == "no_active_policy"

    def test_get_app_scoring_context_active(self, tools: AssistantTools) -> None:
        ctx = {"policy_name": "Test policy", "ten_year_deficit_impact_billions": -123.4}
        tools.set_scoring_context(ctx)
        result = tools.dispatch("get_app_scoring_context", {})
        assert result["status"] == "active"
        assert result["scoring"]["policy_name"] == "Test policy"

    def test_get_cbo_baseline_returns_arrays(self, tools: AssistantTools) -> None:
        result = tools.dispatch("get_cbo_baseline", {})
        assert "error" not in result
        assert isinstance(result["years"], list)
        assert len(result["years"]) >= 10
        assert isinstance(result["ten_year_cumulative_deficit_billions"], float)
        assert result["ten_year_cumulative_deficit_billions"] > 0  # deficits, not surplus

    def test_get_validation_scorecard_filter(self, tools: AssistantTools) -> None:
        all_rows = tools.dispatch("get_validation_scorecard", {})
        assert all_rows["n_rows"] > 5
        filtered = tools.dispatch("get_validation_scorecard", {"filter": "tcja"})
        assert 1 <= filtered["n_rows"] < all_rows["n_rows"]
        for row in filtered["rows"]:
            assert "tcja" in row["preset_name"].lower()

    def test_list_presets_returns_real_names(self, tools: AssistantTools) -> None:
        result = tools.dispatch("list_presets", {})
        assert result["n_presets"] > 20
        assert isinstance(result["names"], list)

    def test_get_preset_says_when_the_law_has_moved(self, tools: AssistantTools) -> None:
        """A struck-down tariff and an enacted extension must not read as open proposals."""
        struck = tools.dispatch("get_preset", {"name": "🏭 Reciprocal Tariffs (-$1.5T)"})
        assert struck["legal_status"]["status"] == "Struck down by the Supreme Court"
        assert "February 20, 2026" in struck["legal_status"]["note"]
        assert struck["legal_status"]["as_of"] == "2026-12-27"
        assert struck["official_score"]["official_score"] == -1500.0
        # A preset with no recorded status says nothing rather than guessing.
        from fiscal_model.policy_status import POLICY_STATUS_MAP

        undated = next(name for name in PRESET_POLICIES if name not in POLICY_STATUS_MAP)
        assert "legal_status" not in tools.dispatch("get_preset", {"name": undated})

    @pytest.mark.parametrize(
        "preset_id",
        [
            "aca-ptc-repeal",
            "charitable-deduction-cap",
            "pillar-two-adoption",
            "drug-negotiation-expand",
            "drug-reference-pricing",
        ],
    )
    def test_a_preset_without_a_published_score_offers_no_figure_as_its_score(
        self, tools: AssistantTools, preset_id: str
    ) -> None:
        """Quoting the app's own reference figure would credit it to somebody."""
        from fiscal_model.preset_ids import label_for_preset_id
        from fiscal_model.validation.credibility import no_published_score

        label = label_for_preset_id(preset_id)
        unscored = no_published_score(label)
        assert unscored is not None
        rows = tools.dispatch("get_validation_scorecard", {"filter": label})["rows"]
        assert [row["preset_name"] for row in rows] == [label]
        for answer in (rows[0], tools.dispatch("get_preset", {"name": label})["official_score"]):
            assert "official_score" not in answer and "official_score_billions" not in answer
            assert "source" not in answer
            assert answer["no_published_score"] == unscored.reason
            assert [f["source_url"] for f in answer["closest_published_figures"]] == [
                figure.url for figure in unscored.closest
            ]
        record = tools.provenance[-1]
        assert {figure.url for figure in unscored.closest} <= set(record["urls"])
        assert all(
            source["title"].startswith("Closest published figure to")
            for source in record["sources"]
            if source["url"]
        )

    def test_a_published_range_comes_with_both_ends(self, tools: AssistantTools) -> None:
        """The figure on file for a range is one end of it, which nobody published as a score."""
        from fiscal_model.preset_ids import label_for_preset_id

        label = label_for_preset_id("irs-enforcement-double")
        rows = tools.dispatch("get_validation_scorecard", {"filter": label})["rows"]
        assert [row["published_range_billions"] for row in rows] == [[-100.0, -200.0]]
        score = tools.dispatch("get_preset", {"name": label})["official_score"]
        assert (score["official_score"], score["published_range_billions"]) == (-100.0, [-100.0, -200.0])
        other = label_for_preset_id("salt-cap-repeal")
        assert "published_range_billions" not in tools.dispatch("get_preset", {"name": other})["official_score"]

    def test_the_scorecard_answer_says_when_rows_are_left_out(self, tools: AssistantTools) -> None:
        full = tools.dispatch("get_validation_scorecard", {})
        assert full["n_rows"] == len(CBO_SCORE_MAP)
        left_out = full["n_rows"] - len(full["rows"])
        assert left_out > 0
        assert full["note"].startswith(f"{left_out} more rows are not shown.")
        assert "note" not in tools.dispatch("get_validation_scorecard", {"filter": "tariff"})

    def test_get_preset_unknown(self, tools: AssistantTools) -> None:
        result = tools.dispatch("get_preset", {"name": "nope"})
        assert "error" in result

    def test_score_hypothetical_corporate(self, tools: AssistantTools) -> None:
        result = tools.dispatch(
            "score_hypothetical_policy",
            {
                "name": "Corporate +4pp",
                "policy_type": "corporate_tax",
                "rate_change": 0.04,
            },
        )
        assert "error" not in result, result
        # A 4pp corporate increase should be revenue-positive => negative deficit.
        assert result["ten_year_deficit_impact_billions"] < 0

    def test_score_hypothetical_corporate_uses_its_own_module(
        self, tools: AssistantTools
    ) -> None:
        """A plain TaxPolicy with the CORPORATE_TAX type priced 21% to 25% on
        individual incomes, at $4.1 trillion."""
        result = tools.dispatch(
            "score_hypothetical_policy",
            {
                "name": "Corporate 21->25",
                "policy_type": "corporate_tax",
                "rate_change": 0.04,
            },
        )
        assert "error" not in result, result
        impact = result["ten_year_deficit_impact_billions"]
        assert -1100 < impact < -500, impact
        assert "corporate" in result["scoring_path"]

    def test_score_hypothetical_income_path_states_its_average_gap(
        self, tools: AssistantTools
    ) -> None:
        result = tools.dispatch(
            "score_hypothetical_policy",
            {
                "name": "Top rate +2pp",
                "policy_type": "income_tax",
                "rate_change": 0.02,
                "affected_income_threshold": 400_000,
            },
        )
        assert "error" not in result, result
        assert "on income tax rate changes it misses published scores by" in result["scoring_path"]

    def test_score_hypothetical_unknown_type(self, tools: AssistantTools) -> None:
        result = tools.dispatch(
            "score_hypothetical_policy",
            {"name": "bogus", "policy_type": "nonsense"},
        )
        assert "error" in result

    def test_search_knowledge_finds_seeded_docs(self, tools: AssistantTools) -> None:
        result = tools.dispatch(
            "search_knowledge",
            {"query": "social security trust fund depletion", "k": 2},
        )
        files = [hit["file"] for hit in result["hits"]]
        assert "ssa_trustees_2026.md" in files

    def test_fetch_url_rejects_non_allowlisted(self, tools: AssistantTools) -> None:
        result = tools.dispatch("fetch_url", {"url": "https://example.com/x"})
        assert "error" in result
        assert "allowlist" in result["error"]


# ---------------------------------------------------------------------------
# Knowledge search
# ---------------------------------------------------------------------------


class TestKnowledgeSearch:
    def test_index_builds_on_first_query(self, tmp_path: Path) -> None:
        # Empty dir -> no results, no crash.
        searcher = KnowledgeSearcher(tmp_path)
        assert searcher.search("anything") == []

    def test_keyword_padding_boosts_recall(self, tmp_path: Path) -> None:
        # Two docs: A mentions "TCJA" only in keywords; B mentions it only in body.
        (tmp_path / "a.md").write_text(
            "---\nsource: https://a/\ntitle: A\norg: A\nyear: 2024\n"
            "keywords: [tcja, tax cuts and jobs act]\n---\n"
            "Some unrelated body text about budgets.",
            encoding="utf-8",
        )
        (tmp_path / "b.md").write_text(
            "---\nsource: https://b/\ntitle: B\norg: B\nyear: 2024\n"
            "keywords: [other]\n---\n"
            "Body mentions tcja exactly once.",
            encoding="utf-8",
        )
        hits = KnowledgeSearcher(tmp_path).search("tcja", k=2)
        assert hits, "Expected at least one hit for 'tcja'"
        # The keyword-padded doc should score at least as high as the
        # body-only doc.
        files = [h["file"] for h in hits]
        assert "a.md" in files


# ---------------------------------------------------------------------------
# Citation post-processing
# ---------------------------------------------------------------------------


class TestCitations:
    def test_extract_markers(self) -> None:
        assert extract_citation_markers("Foo[^1] and bar[^2]. Again[^1].") == [1, 2]
        assert extract_citation_markers("No markers here.") == []

    def test_split_body_and_sources(self) -> None:
        text = "Some prose[^1].\n\n## Sources\n[^1]: ...\n"
        body, sources = split_body_and_sources(text)
        assert "Sources" not in body
        assert sources and sources.startswith("[^1]")

    def test_annotate_unsupported_strips_when_no_provenance(self) -> None:
        text = "Claim[^1]. Another[^2]."
        cleaned, stripped = annotate_unsupported(text, provenance=[], web_search_citations=None)
        assert "[citation needed]" in cleaned
        assert stripped == [1, 2]

    def test_annotate_unsupported_keeps_when_tool_called(self) -> None:
        text = "Claim[^1]."
        cleaned, stripped = annotate_unsupported(
            text,
            provenance=[{"tool": "get_cbo_baseline", "args": {}}],
            web_search_citations=None,
        )
        assert "[citation needed]" not in cleaned
        assert stripped == []

    def test_annotate_strips_fabricated_url_even_with_internal_tool(self) -> None:
        # Model fabricates an external citation it never fetched; an unrelated
        # internal tool ran. The fabricated marker must still be stripped.
        text = (
            "Grounded claim[^1]. Fabricated claim[^2].\n\n"
            "## Sources\n"
            "[^1]: CBO baseline (app internal).\n"
            "[^2]: Made Up Institute (2026), https://totally-fake-source.example/x\n"
        )
        cleaned, stripped = annotate_unsupported(
            text,
            provenance=[{"tool": "get_cbo_baseline", "args": {}, "urls": []}],
            web_search_citations=None,
        )
        assert stripped == [2]
        assert "Grounded claim[^1]" in cleaned
        assert "Fabricated claim[citation needed]" in cleaned

    def test_annotate_keeps_external_url_that_was_fetched(self) -> None:
        text = (
            "Per the page[^1].\n\n## Sources\n"
            "[^1]: CBO (2026), https://www.cbo.gov/publication/12345\n"
        )
        cleaned, stripped = annotate_unsupported(
            text,
            provenance=[
                {"tool": "fetch_url", "args": {"url": "https://cbo.gov/publication/12345"}}
            ],
            web_search_citations=None,
        )
        assert stripped == []
        assert "[citation needed]" not in cleaned

    def test_annotate_keeps_url_surfaced_by_search_knowledge(self) -> None:
        # search_knowledge surfaces a snapshot source_url in its result; the
        # dispatcher records it under provenance ``urls``. A matching footnote
        # domain should be accepted.
        text = (
            "ETI is ~0.25[^1].\n\n## Sources\n"
            "[^1]: Saez et al. (2012), https://eml.berkeley.edu/~saez/x.pdf\n"
        )
        cleaned, stripped = annotate_unsupported(
            text,
            provenance=[
                {
                    "tool": "search_knowledge",
                    "args": {"query": "eti"},
                    "urls": ["https://eml.berkeley.edu/~saez/x.pdf"],
                }
            ],
            web_search_citations=None,
        )
        assert stripped == []
        assert "[citation needed]" not in cleaned

    @pytest.mark.parametrize(
        ("cited", "kept"),
        [
            ("https://www.nber.org/papers/w7512", True),
            # The same page, written the way people copy it.
            ("http://nber.org/papers/w7512/", True),
            # Another page on that site was never in front of the model.
            ("https://www.nber.org/papers/w12345", False),
        ],
    )
    def test_a_link_inside_a_passage_counts_for_that_page_only(
        self, cited: str, kept: bool
    ) -> None:
        text = f"It is 0.4[^1].\n\n## Sources\n[^1]: Gruber and Saez (2000), {cited}\n"
        _, stripped = annotate_unsupported(
            text,
            provenance=[
                {
                    "tool": "search_knowledge",
                    "args": {"query": "eti"},
                    "urls": ["https://eml.berkeley.edu/~saez/x.pdf"],
                    "pages": ["https://www.nber.org/papers/w7512"],
                }
            ],
        )
        assert stripped == ([] if kept else [1])

    def test_a_search_records_the_links_in_its_passages(self, tools: AssistantTools) -> None:
        tools.dispatch("search_knowledge", {"query": "what did Gruber and Saez find?"})
        tools.dispatch("get_cbo_baseline", {})
        search, baseline = tools.provenance[-2:]
        assert "https://www.nber.org/papers/w7512" in search["pages"]
        # Readers still see one source for each note, not every link inside it.
        assert "https://www.nber.org/papers/w7512" not in {
            source.get("url") for source in search["sources"]
        }
        assert baseline["pages"] == []


# ---------------------------------------------------------------------------
# Cost meter
# ---------------------------------------------------------------------------


class TestCost:
    def test_record_simple_usage(self) -> None:
        cc = ConversationCost()
        usage = SimpleNamespace(
            input_tokens=1000,
            output_tokens=500,
            cache_creation_input_tokens=0,
            cache_read_input_tokens=0,
        )
        turn = cc.record(usage, "claude-sonnet-4-6")
        # Sonnet 4.6: $3 in / $15 out per 1M
        expected = 1000 * 3 / 1_000_000 + 500 * 15 / 1_000_000
        assert turn.cost_usd == pytest.approx(expected, rel=1e-3)
        assert cc.total_cost_usd == pytest.approx(expected, rel=1e-3)

    def test_record_with_cache_hits(self) -> None:
        cc = ConversationCost()
        usage = SimpleNamespace(
            input_tokens=200,
            output_tokens=100,
            cache_creation_input_tokens=4000,
            cache_read_input_tokens=4000,
        )
        cc.record(usage, "claude-sonnet-4-6")
        # cache_read should be ~10% the price of input tokens
        assert "cache-hit" in cc.summary()


# ---------------------------------------------------------------------------
# Assistant stream loop (mocked Anthropic client)
# ---------------------------------------------------------------------------


class _FakeStream:
    """Drop-in stand-in for ``client.messages.stream`` context manager."""

    def __init__(self, text_chunks: list[str], final_message: Any) -> None:
        self._chunks = text_chunks
        self._final = final_message

    def __enter__(self) -> _FakeStream:
        return self

    def __exit__(self, *exc: Any) -> None:
        return None

    @property
    def text_stream(self):  # type: ignore[no-untyped-def]
        return iter(self._chunks)

    def get_final_message(self) -> Any:
        return self._final


class _FakeMessages:
    def __init__(self, scripted: list[tuple[list[str], Any]]) -> None:
        self._scripted = list(scripted)

    def stream(self, **kwargs: Any) -> _FakeStream:
        chunks, final = self._scripted.pop(0)
        return _FakeStream(chunks, final)


class _FakeClient:
    def __init__(self, scripted: list[tuple[list[str], Any]]) -> None:
        self.messages = _FakeMessages(scripted)


def _make_final_message(
    *,
    text: str = "",
    tool_uses: list[dict[str, Any]] | None = None,
    stop_reason: str = "end_turn",
) -> SimpleNamespace:
    content: list[Any] = []
    if text:
        content.append(SimpleNamespace(type="text", text=text))
    for tu in tool_uses or []:
        content.append(
            SimpleNamespace(
                type="tool_use",
                id=tu["id"],
                name=tu["name"],
                input=tu["input"],
            )
        )
    usage = SimpleNamespace(
        input_tokens=50,
        output_tokens=20,
        cache_creation_input_tokens=0,
        cache_read_input_tokens=0,
    )
    return SimpleNamespace(content=content, stop_reason=stop_reason, usage=usage)


class TestAssistantStreamLoop:
    def test_no_tool_use_single_turn(
        self,
        scorer: FiscalPolicyScorer,
    ) -> None:
        fake = _FakeClient(
            scripted=[
                (
                    ["Hello", " world."],
                    _make_final_message(text="Hello world.", stop_reason="end_turn"),
                ),
            ]
        )
        assistant = FiscalAssistant(
            scorer=scorer,
            baseline=scorer.baseline,
            cbo_score_map=CBO_SCORE_MAP,
            presets=PRESET_POLICIES,
            policy_types=PolicyType,
            tax_policy_cls=TaxPolicy,
            spending_policy_cls=SpendingPolicy,
            anthropic_client=fake,
            enable_web_search=False,
        )
        chunks = list(assistant.stream_response("Hi", history=[]))
        joined = "".join(chunks)
        assert "Hello" in joined and "world" in joined
        assert assistant.last_usage is not None
        assert assistant.last_usage.input_tokens == 50

    def test_tool_use_round_trip(
        self,
        scorer: FiscalPolicyScorer,
    ) -> None:
        # Round 1: model asks to call get_cbo_baseline.
        round1 = _make_final_message(
            text="Let me check.",
            tool_uses=[
                {"id": "toolu_1", "name": "get_cbo_baseline", "input": {}},
            ],
            stop_reason="tool_use",
        )
        # Round 2: model emits final answer with a citation marker.
        round2 = _make_final_message(
            text="The cumulative 10-year deficit is large[^1].",
            stop_reason="end_turn",
        )
        fake = _FakeClient(
            scripted=[
                (["Let me check."], round1),
                (
                    ["The cumulative 10-year deficit is large[^1]."],
                    round2,
                ),
            ]
        )
        assistant = FiscalAssistant(
            scorer=scorer,
            baseline=scorer.baseline,
            cbo_score_map=CBO_SCORE_MAP,
            presets=PRESET_POLICIES,
            policy_types=PolicyType,
            tax_policy_cls=TaxPolicy,
            spending_policy_cls=SpendingPolicy,
            anthropic_client=fake,
            enable_web_search=False,
        )
        out = "".join(assistant.stream_response("What's the deficit?", history=[]))
        # Tool internals are no longer echoed to the user inline — sources
        # are cited via [^N] footnotes instead. So we don't check for tool
        # names in the output, only in the provenance trail.
        assert "[citation needed]" not in out
        assert any(p["tool"] == "get_cbo_baseline" for p in assistant.last_provenance)

    def test_iteration_cap_forces_final_answer(
        self,
        scorer: FiscalPolicyScorer,
    ) -> None:
        """If the model keeps asking for tools, we cap and force an answer."""
        from fiscal_model.assistant.assistant import MAX_TOOL_ITERATIONS

        # Script: every iteration up to the cap returns tool_use; the
        # forced-final call (tools disabled) returns the actual answer.
        tool_use_msg = _make_final_message(
            text="Let me check more.",
            tool_uses=[
                {"id": "toolu_x", "name": "search_knowledge", "input": {"query": "x"}},
            ],
            stop_reason="tool_use",
        )
        forced_answer = _make_final_message(
            text="Based on what I have: the deficit is large.",
            stop_reason="end_turn",
        )
        scripted: list[tuple[list[str], Any]] = []
        for _ in range(MAX_TOOL_ITERATIONS):
            scripted.append((["Let me check more."], tool_use_msg))
        # One additional call when we force the final answer.
        scripted.append((["Based on what I have: the deficit is large."], forced_answer))

        fake = _FakeClient(scripted=scripted)
        assistant = FiscalAssistant(
            scorer=scorer,
            baseline=scorer.baseline,
            cbo_score_map=CBO_SCORE_MAP,
            presets=PRESET_POLICIES,
            policy_types=PolicyType,
            tax_policy_cls=TaxPolicy,
            spending_policy_cls=SpendingPolicy,
            anthropic_client=fake,
            enable_web_search=False,
        )
        out = "".join(assistant.stream_response("?", history=[]))
        # The forced-final answer must be in the output.
        assert "the deficit is large" in out

    def test_tool_use_strips_marker_with_no_provenance(
        self,
        scorer: FiscalPolicyScorer,
    ) -> None:
        # Model emits a marker but calls no tools.
        end = _make_final_message(
            text="Some claim[^1]. Another[^2].",
            stop_reason="end_turn",
        )
        fake = _FakeClient(scripted=[(["Some claim[^1]. Another[^2]."], end)])
        assistant = FiscalAssistant(
            scorer=scorer,
            baseline=scorer.baseline,
            cbo_score_map=CBO_SCORE_MAP,
            presets=PRESET_POLICIES,
            policy_types=PolicyType,
            tax_policy_cls=TaxPolicy,
            spending_policy_cls=SpendingPolicy,
            anthropic_client=fake,
            enable_web_search=False,
        )
        list(assistant.stream_response("?", history=[]))
        assert assistant.last_stripped_markers == [1, 2]
        assert "[citation needed]" in assistant.last_full_text


# ---------------------------------------------------------------------------
# Schema serialization sanity
# ---------------------------------------------------------------------------


def test_tool_schemas_json_serialize() -> None:
    """Every tool schema must be JSON-serializable to be sent to Anthropic."""
    json.dumps(TOOL_SCHEMAS)


def test_web_search_tool_def_has_allowed_domains() -> None:
    defn = web_search_tool_definition()
    assert defn["type"].startswith("web_search_")
    assert "cbo.gov" in defn["allowed_domains"]


class TestFormatAnswerForDisplay:
    def test_markers_with_url_sources_become_links(self) -> None:
        from fiscal_model.assistant.citations import format_answer_for_display

        text = (
            "The deficit is large.[^1] Debt is rising.[^2]\n\n"
            "## Sources\n"
            '[^1]: CBO (2026), "Budget Outlook", https://www.cbo.gov/outlook\n'
            "[^2]: App scoring engine run\n"
        )
        body, sources = format_answer_for_display(text)
        assert "[^1]" not in body and "[^2]" not in body
        assert "[[1]](https://www.cbo.gov/outlook)" in body
        assert "[2]" in body
        assert len(sources) == 2
        assert sources[0].startswith("[1] CBO")

    def test_markers_without_sources_are_dropped_for_display(self) -> None:
        from fiscal_model.assistant.citations import format_answer_for_display

        body, sources = format_answer_for_display("A claim.[^1] Another.[^2]")
        assert "[^" not in body
        assert body == "A claim. Another."
        assert sources == []


class TestDescribeSources:
    """Reader-facing source lines behind the "Drew on N sources" expander."""

    def test_friendly_labels_and_urls(self):
        from fiscal_model.assistant.citations import describe_sources

        provenance = [
            {
                "tool": "search_knowledge",
                "args": {"query": "TCJA extension cost"},
                "urls": ["https://www.cbo.gov/publication/60271"],
            },
            {"tool": "query_fred", "args": {"series_id": "GDP"}, "urls": []},
            {
                "tool": "fetch_url",
                "args": {"url": "https://www.jct.gov/x.pdf"},
                "urls": ["https://www.jct.gov/x.pdf"],
            },
        ]
        lines = describe_sources(provenance)
        assert len(lines) == 3
        assert "Curated knowledge base" in lines[0]
        assert "TCJA extension cost" in lines[0]
        assert "cbo.gov" in lines[0]
        assert "FRED" in lines[1] and "GDP" in lines[1]
        assert "jct.gov" in lines[2]
        # No raw tool-call reprs in reader-facing lines.
        assert all("(" + "query=" not in line for line in lines)

    def test_unknown_tool_falls_back_to_readable_name(self):
        from fiscal_model.assistant.citations import describe_sources

        lines = describe_sources([{"tool": "some_new_tool", "args": {}}])
        assert lines == ["**Some new tool**"]

    def test_empty_provenance(self):
        from fiscal_model.assistant.citations import describe_sources

        assert describe_sources([]) == []


class TestTruncationNoteSurvivesDisplay:
    """The length-budget note must survive the Sources split (Bugbot #62)."""

    def test_note_after_sources_block_is_kept(self):
        from fiscal_model.assistant.citations import format_answer_for_display

        text = (
            "The extension costs $4.6T.[^1]\n\n"
            "## Sources\n"
            "[^1]: CBO (2025), https://www.cbo.gov/publication/60271\n\n"
            "> ✂️ *This answer hit its length budget and may end "
            "abruptly. Ask a follow-up for the rest.*"
        )
        body, source_lines = format_answer_for_display(text)
        assert "length budget" in body
        assert body.rstrip().endswith("*")
        assert any("cbo.gov" in line for line in source_lines)

    def test_note_before_sources_still_kept(self):
        from fiscal_model.assistant.citations import format_answer_for_display

        text = (
            "A cut-off answer with no sources heading\n\n"
            "> ✂️ *This answer hit its length budget and may end abruptly.*"
        )
        body, source_lines = format_answer_for_display(text)
        assert "length budget" in body
        assert source_lines == []

    def test_wrapped_source_entries_not_pulled_into_body(self):
        from fiscal_model.assistant.citations import format_answer_for_display

        text = (
            "Claim.[^1]\n\n"
            "## Sources\n"
            "[^1]: JCT (2024), https://www.jct.gov/x.pdf\n"
        )
        body, source_lines = format_answer_for_display(text)
        # The marker becomes a link (URL allowed); the entry line itself
        # must stay in source_lines, not be dragged into the body.
        assert "JCT (2024)" not in body
        assert ">" not in body
        assert len(source_lines) == 1
        assert "JCT (2024)" in source_lines[0]


class TestPresetRagAndNarrationSuppression:
    """Flagship preset queries hit the primary RAG store and tool narration is suppressed."""

    def test_aca_ptc_query_ranks_extend_enhanced_first(self) -> None:
        from pathlib import Path

        from fiscal_model.assistant.knowledge_search import KnowledgeSearcher

        ks = KnowledgeSearcher(Path("fiscal_model/assistant/knowledge"))
        hits = ks.search(
            "What does extending the enhanced ACA premium tax credits cost over 10 years?",
            k=3,
        )
        assert hits, "Expected preset RAG hit for flagship ACA PTC query"
        assert hits[0]["file"] == "aca-ptc-extend-enhanced.json"
        assert "/explore/aca-ptc-extend-enhanced" in (hits[0].get("source_url") or "")
        assert "335" in hits[0]["excerpt"] or "ACA" in hits[0]["excerpt"]

    def test_a_preset_passage_carries_its_law_and_its_own_baseline(self) -> None:
        """The preset index is a dict with a `presets` list; read as a list it was always empty."""
        from fiscal_model.assistant.knowledge_search import KnowledgeSearcher

        index = json.loads(
            (KNOWLEDGE_DIR.parents[2] / "site_data" / "presets" / "index.json").read_text(encoding="utf-8")
        )["presets"]
        searcher = KnowledgeSearcher(KNOWLEDGE_DIR)
        searcher.search("tariffs")
        passages = {d.metadata["preset_id"]: d.body for d in searcher._docs if "preset_id" in d.metadata}
        assert set(passages) == {row["id"] for row in index}
        for row in index:
            body = passages[row["id"]]
            status = row["status"] or {}
            if status.get("note"):
                assert status["note"] in body, row["id"]
                assert status["as_of"] in body, row["id"]
            if status.get("scored_against"):
                assert f"measured against {status['scored_against']}" in body, row["id"]
            elif status.get("pre_2025_law"):
                assert "measured against pre-2025 law" in body, row["id"]
            else:
                basis = f"{edition_label(LIVE_EDITION)} CBO baseline"
                if status.get("starts_from"):
                    basis += f", with {status['starts_from']}"
                assert f"{basis})" in body, row["id"]
                continue
            # A score on another baseline never carries CBO's name.
            assert "CBO baseline)" not in body, row["id"]
        # The published figure names its publisher, which the empty index had dropped.
        assert "(Tax Foundation (FF861))" in passages["tariff-universal-10pct"]
        # Nothing is cut off on the way to the model.
        hit = searcher.search("reciprocal tariffs", k=1)[0]
        assert hit["preset_id"] == "tariff-reciprocal"
        assert hit["excerpt"] == passages["tariff-reciprocal"].strip()

    def test_extract_final_answer_drops_pre_tool_text_and_spaces_blocks(self) -> None:
        from fiscal_model.assistant.assistant import (
            _extract_final_answer_text,
            _join_answer_parts,
        )

        msg = SimpleNamespace(
            content=[
                SimpleNamespace(type="text", text="Let me search the web first."),
                SimpleNamespace(type="server_tool_use", name="web_search", input={}),
                SimpleNamespace(type="text", text="CBO estimates $335B."),
                SimpleNamespace(type="text", text="Here is the breakdown."),
            ]
        )
        final_text = _extract_final_answer_text(msg, [])
        assert "Let me search" not in final_text
        assert final_text == "CBO estimates $335B.\n\nHere is the breakdown."
        assert _join_answer_parts("estimate.", "Here") == "estimate.\n\nHere"

    def test_stream_resets_discard_tool_turn_planning_narration(
        self,
        scorer: FiscalPolicyScorer,
    ) -> None:
        round1 = _make_final_message(
            text="The knowledge base didn't return a direct hit. Let me search.",
            tool_uses=[{"id": "toolu_1", "name": "get_cbo_baseline", "input": {}}],
            stop_reason="tool_use",
        )
        round2 = _make_final_message(
            text="Baseline 10-year deficit is $23.1T[^1].",
            stop_reason="end_turn",
        )
        fake = _FakeClient(
            scripted=[
                (["The knowledge base didn't return a direct hit. Let me search."], round1),
                (["Baseline 10-year deficit is $23.1T[^1]."], round2),
            ]
        )
        assistant = FiscalAssistant(
            scorer=scorer,
            baseline=scorer.baseline,
            cbo_score_map=CBO_SCORE_MAP,
            presets=PRESET_POLICIES,
            policy_types=PolicyType,
            tax_policy_cls=TaxPolicy,
            spending_policy_cls=SpendingPolicy,
            anthropic_client=fake,
            enable_web_search=False,
        )
        list(assistant.stream_response("What is the baseline deficit?", history=[]))
        assert assistant._stream_reset_count >= 1
        assert "didn't return a direct hit" not in assistant.last_display_text
        assert "Baseline 10-year deficit" in assistant.last_display_text

