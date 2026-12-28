"""
The table of comparisons on the older app's Methodology page.
"""

from __future__ import annotations

import json
from unittest.mock import MagicMock

from fiscal_model.ui.tabs.validation_scorecard import (
    _comparisons,
    _entry_to_row,
    render_validation_scorecard_tab,
)
from fiscal_model.validation.current_evidence import EVIDENCE_PATH
from fiscal_model.validation.scorecard import ScorecardEntry, cached_default_scorecard


def _make_entry(**overrides) -> ScorecardEntry:
    base = dict(
        category="TCJA",
        policy_id="x",
        policy_name="Stub",
        official_10yr_billions=100.0,
        official_source="Stub",
        benchmark_kind="Test",
        benchmark_date="2025",
        benchmark_url="https://example.test",
        model_10yr_billions=104.0,
        difference_billions=4.0,
        percent_difference=4.0,
        abs_percent_difference=4.0,
        rating="Excellent",
        direction_match=True,
        known_limitations=[],
        notes="",
    )
    base.update(overrides)
    return ScorecardEntry(**base)


def test_a_row_gives_the_signed_gap_and_the_kind_of_check():
    row = _entry_to_row(_make_entry(percent_difference=-12.5, rating="Acceptable"))
    assert row["Gap"] == "-12.5%"
    assert row["Kind of check"] == "Tuned to match"
    worked_out = _entry_to_row(_make_entry(calibrated_to_target=False))
    assert worked_out["Kind of check"] == "Real-policy checks"
    assert _entry_to_row(_make_entry(category="Generic"))["Kind of check"] == "Option checks"


def test_a_row_carries_no_rating():
    """"Excellent" beside a figure that was tuned to match says that arithmetic works."""
    for rating in ("Excellent", "Poor"):
        cells = [str(cell) for cell in _entry_to_row(_make_entry(rating=rating)).values()]
        assert not any(rating in cell for cell in cells), cells


def test_a_gap_of_nothing_has_no_sign():
    assert _entry_to_row(_make_entry(percent_difference=-0.04))["Gap"] == "0.0%"
    assert _entry_to_row(_make_entry(percent_difference=0.0))["Gap"] == "0.0%"


def _rendered() -> MagicMock:
    """A mocked Streamlit module after the tab has been drawn on it."""
    st_mock = MagicMock()
    st_mock.columns.return_value = [st_mock.column for _ in range(4)]
    st_mock.radio.return_value = "Widest gap first"
    # Streamlit context managers: __enter__ takes no args (the protocol
    # passes no arguments since the descriptor is bound). Use MagicMocks
    # so the lambda-with-`self` mistake can't sneak back in.
    expander_mock = st_mock.expander.return_value
    expander_mock.__enter__ = MagicMock(return_value=expander_mock)
    expander_mock.__exit__ = MagicMock(return_value=None)

    render_validation_scorecard_tab(st_mock)
    return st_mock


def test_render_validation_scorecard_tab_runs_without_streamlit():
    """The renderer must work against a fully-mocked Streamlit module so it
    can be imported and exercised in CI without a Streamlit runtime."""
    st_mock = _rendered()

    assert st_mock.header.called
    assert st_mock.markdown.called
    assert st_mock.subheader.called
    assert st_mock.dataframe.called


def test_the_averages_are_given_by_kind_of_check_and_never_over_all_of_them():
    """The tab used to average every row, those tuned to match included."""
    evidence = json.loads(EVIDENCE_PATH.read_text(encoding="utf-8"))
    st_mock = _rendered()
    by_kind = {row["Kind of check"]: row for row in st_mock.dataframe.call_args_list[0].args[0]}
    expected = {
        "Option checks": evidence["out_of_sample"],
        "Real-policy checks": evidence["calibrated"]["reconstruction"],
        "Tuned to match": evidence["calibrated"]["fitted"],
    }
    assert set(by_kind) == set(expected)
    for kind, block in expected.items():
        row = by_kind[kind]
        assert row["Comparisons"] == block["n"], kind
        assert row["Average gap"] == f"{block['mean_abs_error']:.1f}%", kind
        assert row["Median gap"] == f"{block['median_abs_error']:.1f}%", kind
        assert row["Within 15%"] == block["within_15pct"], kind
        assert row["Within 25%"] == block["within_25pct"], kind
    assert not st_mock.metric.called


def test_every_row_is_in_one_of_the_tables():
    st_mock = _rendered()
    shown = [
        row["Policy"]
        for call in st_mock.dataframe.call_args_list[1:]
        for row in call.args[0]
    ]
    assert sorted(shown) == sorted(e.policy_name for e in _comparisons().entries)


def test_render_validation_scorecard_tab_handles_compute_failure(monkeypatch):
    """If the cached scorecard raises, the tab shows an error rather than 500ing."""
    from fiscal_model.ui.tabs import validation_scorecard as module

    def _boom(*_a, **_kw):
        raise RuntimeError("boom")

    monkeypatch.setattr(module, "_EXPORTED_ROWS", module._EXPORTED_ROWS / "nowhere")
    monkeypatch.setattr(module, "cached_default_scorecard", _boom)
    st_mock = MagicMock()
    render_validation_scorecard_tab(st_mock)
    assert st_mock.error.called


def test_the_tab_shows_the_exported_rows_and_works_none_out(monkeypatch):
    """The Methodology page would wait for every comparison if the tab worked them out."""
    from fiscal_model.ui.tabs import validation_scorecard as module

    def _no(*_a, **_kw):
        raise AssertionError("the tab worked the comparisons out")

    monkeypatch.setattr(module, "cached_default_scorecard", _no)
    assert not _rendered().error.called


def test_the_exported_rows_are_the_ones_the_code_works_out():
    def _shown(entry: ScorecardEntry) -> dict:
        return _entry_to_row(entry)

    exported = _comparisons().entries
    worked_out = cached_default_scorecard().entries
    assert [_shown(e) for e in exported] == [_shown(e) for e in worked_out]


def test_unsourced_entries_get_their_own_table():
    """An entry whose provenance was never established is in neither the
    published table nor the illustrations table. It must still be rendered,
    or a future sourcing gap would silently vanish from the tab."""
    from fiscal_model.ui.tabs.validation_scorecard import (
        _render_unsourced_table,
        unsourced_entries,
    )
    from fiscal_model.validation.scorecard import ScorecardSummary

    entry = _make_entry(policy_id="mystery", provenance="unclassified")
    summary = ScorecardSummary(
        total_entries=1,
        within_5pct=1,
        within_10pct=1,
        within_15pct=1,
        within_20pct=1,
        direction_match=1,
        poor=0,
        mean_abs_percent_difference=4.0,
        median_abs_percent_difference=4.0,
        ratings_breakdown={"Excellent": 1},
        by_category={},
        entries=[entry],
    )

    assert [e.policy_id for e in unsourced_entries(summary)] == ["mystery"]

    st_mock = MagicMock()
    _render_unsourced_table(st_mock, summary)
    assert st_mock.subheader.called
    assert st_mock.dataframe.called


def test_unsourced_table_is_skipped_when_the_bucket_is_empty():
    from fiscal_model.ui.tabs.validation_scorecard import _render_unsourced_table
    from fiscal_model.validation.scorecard import ScorecardSummary

    summary = ScorecardSummary(
        total_entries=0,
        within_5pct=0,
        within_10pct=0,
        within_15pct=0,
        within_20pct=0,
        direction_match=0,
        poor=0,
        mean_abs_percent_difference=0.0,
        median_abs_percent_difference=0.0,
        ratings_breakdown={},
        by_category={},
        entries=[_make_entry(provenance="line_item")],
    )
    st_mock = MagicMock()
    _render_unsourced_table(st_mock, summary)
    assert not st_mock.subheader.called
