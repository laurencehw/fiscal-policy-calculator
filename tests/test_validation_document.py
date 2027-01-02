"""``docs/VALIDATION.md`` lists every comparison once, with today's figures.

``scripts/validation_tables.py`` works the tables out and
``scripts/build_current_evidence.py`` writes them into the document. The sentences
around them are kept by hand, and the ones that state a figure are checked here.
"""

from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path

import pytest

from fiscal_model.validation.cbo_distributions import DISTRIBUTIONAL_BENCHMARKS
from fiscal_model.validation.current_evidence import load_evidence
from fiscal_model.validation.scorecard import cached_default_scorecard, tier_of
from fiscal_model.validation.sealed import SEALED_CASES, sealed_cases
from scripts.build_current_evidence import table_in_document
from scripts.validation_tables import (
    AREAS,
    DIRECTIONS,
    DOCUMENT,
    _gap,
    document_tables,
    gap_in_words,
    in_tier,
    render_directions,
)

ROOT = Path(__file__).resolve().parents[1]
REGENERATE = "python scripts/build_current_evidence.py"

#: The table that holds the rows of each kind of check.
TABLE_OF = {
    "out_of_sample": "option checks",
    "reconstruction": "real-policy checks",
    "fitted": "tuned to match",
}


@pytest.fixture(scope="module")
def entries():
    return cached_default_scorecard().entries


@pytest.fixture(scope="module")
def tables(entries) -> dict[str, str]:
    return document_tables(load_evidence())


@pytest.fixture(scope="module")
def text() -> str:
    """The document as one line, without Markdown bold."""
    return " ".join((ROOT / DOCUMENT).read_text(encoding="utf-8").replace("**", "").split())


def _section(heading: str) -> str:
    document = (ROOT / DOCUMENT).read_text(encoding="utf-8")
    return document.split(f"\n{heading}\n", 1)[1].split("\n## ", 1)[0]


def test_every_table_is_the_one_the_script_writes(tables) -> None:
    stale = [name for name, table in tables.items() if table_in_document(name) != table]
    assert not stale, f"{DOCUMENT}: not today's: {stale}. Run: {REGENERATE}"


def test_every_comparison_is_in_the_document_once(entries) -> None:
    """The document it replaced had rows for 23 of the 45 option checks."""
    printed = {
        tier: [line.split(" | ")[0].removeprefix("| ") for line in table_in_document(name).splitlines()]
        for tier, name in TABLE_OF.items()
    }
    for entry in entries:
        found = {tier: names.count(entry.policy_name) for tier, names in printed.items()}
        tier = tier_of(entry)
        assert found == {kind: int(kind == tier) for kind in TABLE_OF}, (entry.policy_id, found)


def test_every_withdrawn_comparison_has_its_reason(entries) -> None:
    section = _section("## Withdrawn comparisons")
    withdrawn = in_tier(entries, "retired")
    assert section.count("\n- **") == len(withdrawn)
    for entry in withdrawn:
        assert f"- **{entry.policy_name}.** " in section, entry.policy_id
    in_words = {3: "Three"}
    assert f"{in_words[len(withdrawn)]} comparisons have left the list." in section


def test_every_category_of_real_policy_checks_is_in_one_area(entries) -> None:
    listed = [category for _, categories in AREAS for category in categories]
    assert len(listed) == len(set(listed))
    assert set(listed) == {entry.category for entry in in_tier(entries, "reconstruction")}


def test_a_figure_for_another_policy_says_so_under_its_table(entries) -> None:
    for entry in entries:
        if entry.scope_differs and tier_of(entry) in TABLE_OF:
            note = f"- **{entry.policy_name}.** {' '.join(entry.scope_differs.split())}"
            assert note in table_in_document(TABLE_OF[tier_of(entry)]), entry.policy_id


def test_a_small_gap_made_of_larger_ones_says_so_under_its_table(entries) -> None:
    named = [entry for entry in entries if entry.offsetting_gaps]
    assert [entry.policy_id for entry in named] == ["pl119_21_gift_floor"]
    for entry in named:
        assert entry.abs_percent_difference < 15, entry.policy_id
        note = f"- **{entry.policy_name}.** {' '.join(entry.offsetting_gaps.split())}"
        assert note in table_in_document(TABLE_OF[tier_of(entry)]), entry.policy_id


@pytest.mark.parametrize(
    ("published", "calculator", "words"),
    [
        (-100.0, -84.3, "15.7% smaller"),
        (-100.0, -110.0, "10.0% larger"),
        (200.0, 300.0, "50.0% larger"),
        (100.0, 100.01, "0.0%"),
        (100.0, -20.0, "120.0%, other sign"),
    ],
)
def test_a_gap_compares_the_size_of_the_two_figures(published, calculator, words) -> None:
    assert _gap(published, calculator) == words


def test_the_words_of_a_gap_are_the_scorecards_own_gap(entries) -> None:
    for entry in entries:
        assert gap_in_words(entry).startswith(f"{entry.abs_percent_difference:.1f}%"), entry.policy_id


def test_a_row_with_a_published_range_says_where_the_calculator_is(entries) -> None:
    ranges = {
        entry.policy_id: gap_in_words(entry)
        for entry in entries
        if entry.published_range_low_billions is not None
    }
    assert ranges["pillar_two_adoption"].endswith(", inside the range")
    for policy_id in ("trump_corporate_15", "reciprocal_tariffs"):
        row = next(entry for entry in entries if entry.policy_id == policy_id)
        distance = f"${row.distance_to_published_range_billions:,.1f}B outside the range"
        assert row.distance_to_published_range_billions > 0
        assert ranges[policy_id].endswith(distance)


def test_the_kinds_that_miss_one_way_are_tested_rows(entries) -> None:
    by_id = {entry.policy_id: entry for entry in entries}
    for name, policy_ids, _ in DIRECTIONS:
        for policy_id in policy_ids:
            assert tier_of(by_id[policy_id]) in ("out_of_sample", "reconstruction"), (name, policy_id)


def test_a_kind_that_no_longer_misses_one_way_stops_the_script(entries) -> None:
    """The reasons are kept by hand, so a change of direction has to be looked at."""
    name, (first, *_), _ = DIRECTIONS[0]
    turned = [
        replace(entry, model_10yr_billions=2 * entry.official_10yr_billions)
        if entry.policy_id == first
        else entry
        for entry in entries
    ]
    with pytest.raises(ValueError, match=name):
        render_directions(turned)


def test_every_who_pays_table_and_blind_test_is_there(tables) -> None:
    for benchmark in DISTRIBUTIONAL_BENCHMARKS:
        assert f"| {benchmark.policy_name} | " in tables["who pays"]
        assert f"#### {benchmark.policy_name}\n" in tables["who pays, group by group"]
    scored = {case.case_id for case in sealed_cases(enabled_only=True)}
    for case in SEALED_CASES:
        in_table = f"| {case.score.name} | " in tables["blind tests"]
        assert in_table is (case.case_id in scored), case.case_id


# ---------------------------------------------------------------------------
# Sentences kept by hand
# ---------------------------------------------------------------------------


def test_the_sentence_on_what_the_option_checks_are_adds_up(entries, text) -> None:
    rows = in_tier(entries, "out_of_sample")
    # December 2018, December 2020, the two volumes of December 2022, December 2024, the
    # carbon tax of each of the four, and option 40 of December 2026.
    volumes = ("54667", "56783", "58163", "58164", "60557", "54821", "56873", "58638", "60962", "62987")
    options = [row for row in rows if row.benchmark_url.rpartition("/")[2] in volumes]
    treasury = [row for row in rows if "treasury.gov" in row.benchmark_url]
    surcharge = [row for row in rows if row.policy_id == "jct2021_bbba_high_income_surcharge"]
    laws = [row for row in rows if row not in [*options, *treasury, *surcharge]]
    assert (len(treasury), len(surcharge), len(laws)) == (3, 1, 3)
    assert f"They are {len(options)} options from five editions of CBO's" in text
    assert "three Treasury proposals, a surcharge that the House passed in 2021 and parts of three" in text


def test_the_example_of_a_gap_is_right(text) -> None:
    assert '"15.7% smaller" means that the calculator has 84.3% of the published amount' in text
    assert _gap(100.0, 84.3) == "15.7% smaller"


def test_the_first_reading_of_cbos_december_2026_volume_is_the_frozen_one(text) -> None:
    from scripts.export_static import cbo2027_blind_payload

    frozen = cbo2027_blind_payload()
    assert frozen["scored_on"] == "2026-12-11" and "ran once, on December 11, 2026," in text
    entered, corrected = frozen["repeat_designs"], frozen["repeat_designs_corrected"]
    assert (
        f"Over the {entered['scored']} that repeat a design from an earlier volume the average gap "
        f"was {entered['mean_abs_error']}%, where 15% or less had been predicted."
    ) in text
    assert f"With that corrected it was {corrected['mean_abs_error']}%." in text


def test_the_rule_on_years_has_no_exception_but_two_tables_that_open_early(text) -> None:
    from tests.test_comparison_years import OTHER_YEARS_IN_NAME_ONLY, RUN_ON_OTHER_YEARS

    assert not RUN_ON_OTHER_YEARS
    assert len(OTHER_YEARS_IN_NAME_ONLY) == 2
    assert "Two published tables open with a year in which little or nothing happens yet" in text


# ---------------------------------------------------------------------------
# Links
# ---------------------------------------------------------------------------


def _anchors(path: Path) -> set[str]:
    """The addresses GitHub gives the headings of a Markdown file."""
    counted: dict[str, int] = {}
    anchors = set()
    fenced = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            fenced = not fenced
        heading = re.match(r"#{1,6} (.+)", line)
        if fenced or not heading:
            continue
        words = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading.group(1)).lower()
        slug = re.sub(r"[^\w\- ]", "", words).strip().replace(" ", "-")
        seen = counted.get(slug, 0)
        anchors.add(f"{slug}-{seen}" if seen else slug)
        counted[slug] = seen + 1
    return anchors


@pytest.mark.parametrize(
    "document",
    ["README.md", "docs/METHODOLOGY.md", "docs/VALIDATION.md", "docs/VALIDATION_NOTES.md", "planning/ROADMAP.md"],
)
def test_the_links_between_the_documents_lead_somewhere(document) -> None:
    here = ROOT / document
    lost = []
    for target in re.findall(r"\]\((?!https?:|mailto:)([^)\s]+)\)", here.read_text(encoding="utf-8")):
        name, _, anchor = target.partition("#")
        path = (here.parent / name).resolve() if name else here
        if not path.exists() or (anchor and path.suffix == ".md" and anchor not in _anchors(path)):
            lost.append(target)
    assert not lost, f"{document} links to {lost}"
