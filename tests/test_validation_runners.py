"""
Tests for the Phase E sectoral validation runners and benchmark provenance.

Two things are under test here:

1. The five sectoral runners (international, trade, pharma, IRS enforcement,
   climate) produce one scorecard entry per registered preset, read their
   targets from ``CBO_SCORE_MAP`` rather than restating them, and carry enough
   metadata for a reader to judge the benchmark.
2. Every calibrated-tier entry carries a ``provenance`` label, and the labels
   partition the tier exactly — so "n calibrated benchmarks" can never again be
   quoted without saying how many of those targets are actually table rows.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fiscal_model.app_data import CBO_SCORE_MAP  # noqa: E402
from fiscal_model.constants import UNPUBLISHED_FIGURE_SOURCE  # noqa: E402
from fiscal_model.validation.benchmark_sources import (  # noqa: E402
    BENCHMARK_SOURCES,
    CONFIRMATION_TOLERANCE_PCT,
    provenance_for,
    source_for,
)
from fiscal_model.validation.core import _infer_benchmark_kind  # noqa: E402
from fiscal_model.validation.provenance import (  # noqa: E402
    LINE_ITEM,
    LINE_ITEM_DIFFERS,
    MODEL_ESTIMATE,
    NON_PUBLISHED_BENCHMARK_IDS,
    PROVENANCE_LEVELS,
    SECONDHAND,
    UNCLASSIFIED,
    classify_provenance,
    is_round_hundred_scale,
)
from fiscal_model.validation.scorecard import (  # noqa: E402
    DEFAULT_RUNNERS,
    GENERIC_CATEGORY,
    cached_default_scorecard,
)
from fiscal_model.validation.specialized_sectoral import (  # noqa: E402
    SECTORAL_RUNNERS,
    SECTORAL_SCENARIO_REGISTRIES,
    official_target_for,
    validate_sectoral_policy,
)
from fiscal_model.validation.target_revisions import (  # noqa: E402
    retired_target_for,
    target_was_revised,
)

SECTORAL_CATEGORIES = tuple(SECTORAL_SCENARIO_REGISTRIES)


@pytest.fixture(scope="module")
def scorecard():
    return cached_default_scorecard()


@pytest.fixture(scope="module")
def sectoral_results() -> dict[str, list]:
    """Every sectoral runner's output, run once for the module."""
    return {
        category: runner(verbose=False)
        for category, runner in SECTORAL_RUNNERS.items()
    }


# ---------------------------------------------------------------------------
# Runners
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("category", SECTORAL_CATEGORIES)
def test_runner_returns_one_result_per_preset(category, sectoral_results):
    """A runner that silently drops a scenario would shrink the tier without
    anyone noticing, so assert the counts and the ids match the registry."""
    registry = SECTORAL_SCENARIO_REGISTRIES[category]
    results = sectoral_results[category]

    assert len(results) == len(registry)
    assert {r.policy_id for r in results} == set(registry)


def test_runners_cover_the_expected_families():
    assert set(SECTORAL_RUNNERS) == {
        "International",
        "Trade",
        "Pharma",
        "Enforcement",
        "Climate",
        "Deductions",
        "Social Security",
        "Surtaxes",
        "Tax Limits",
        "Standard Deduction",
        "Stock Buybacks",
    }


#: Rows whose figure no page shows, so the scenario carries it. For most of them
#: the page moved to another design on today's law, and
#: ``tests/test_target_revisions.py`` holds the figure to the revision ledger.
#: ``medicare_negotiation_2022_law`` never had a page: it checks a method on a law
#: CBO scored.
ROWS_WITHOUT_A_PAGE = {
    "biden_gilti_reform",
    "fdii_repeal",
    "double_enforcement",
    "medicare_negotiation_2022_law",
    "universal_insulin_cap",
    "carbon_tax_25_cbo_2026",
}


@pytest.mark.parametrize("category", SECTORAL_CATEGORIES)
def test_every_scenario_points_at_a_preset_with_an_official_score(category):
    """A target a page shows is read from ``CBO_SCORE_MAP``, never restated."""
    for scenario_id, scenario in SECTORAL_SCENARIO_REGISTRIES[category].items():
        if scenario_id in ROWS_WITHOUT_A_PAGE:
            assert "preset" not in scenario, scenario_id
            assert official_target_for(scenario) == scenario["expected_10yr"]
            continue
        preset = scenario["preset"]
        assert preset in CBO_SCORE_MAP, f"{scenario_id} points at an unknown preset"
        assert "expected_10yr" not in scenario, (
            f"{scenario_id} restates a target; sectoral scenarios must read "
            "CBO_SCORE_MAP so validation and the app cannot disagree."
        )
        assert official_target_for(scenario) == float(
            CBO_SCORE_MAP[preset]["official_score"]
        )


def test_a_row_without_a_page_carries_the_figure_its_document_prints():
    """A row that was never revised has no ledger entry to hold its figure."""
    from fiscal_model.validation.published_figures import figure_is_published

    found = set()
    for registry in SECTORAL_SCENARIO_REGISTRIES.values():
        for scenario_id, scenario in registry.items():
            if "expected_10yr" in scenario:
                found.add(scenario_id)
                assert figure_is_published(scenario_id, scenario["expected_10yr"]), (
                    scenario_id
                )
    assert found == ROWS_WITHOUT_A_PAGE


def test_a_scenario_names_a_page_or_a_figure_and_not_both():
    label = next(iter(CBO_SCORE_MAP))
    assert official_target_for({"expected_10yr": -12.5}) == -12.5
    assert official_target_for({"preset": label}) == CBO_SCORE_MAP[label][
        "official_score"
    ]
    for wrong in ({}, {"preset": label, "expected_10yr": -12.5}):
        with pytest.raises(KeyError, match="either a preset or an expected_10yr"):
            official_target_for(wrong)


#: Sectoral rows where the module and its stored target disagree about
#: direction. **Empty since 2026-09-02**, and the empty set is the assertion.
#:
#: It held exactly one id — ``universal_insulin_cap`` — for as long as the
#: repository carried a -$15B *saving* for a policy CBO scores as a +$11.4B
#: deficit increase (publication 57957: +$6.566B of outlays, -$4.793B of
#: revenues over FY2022-2031). Lane L7 fixed the module half; the target half
#: was moved through ``validation/target_revisions.py``
#: (``universal_insulin_cap.v1`` -> ``.v2``), and with both halves pointing the
#: same way the exemption has nothing left to cover. It stays as a named,
#: empty set rather than being deleted so that a future row needing the same
#: licence has to be added here deliberately.
KNOWN_TARGET_SIGN_INVERSIONS: set[str] = set()


@pytest.mark.parametrize("category", SECTORAL_CATEGORIES)
def test_results_match_the_official_target_and_direction(category, sectoral_results):
    registry = SECTORAL_SCENARIO_REGISTRIES[category]
    for result in sectoral_results[category]:
        expected = official_target_for(registry[result.policy_id])
        assert result.official_10yr == expected
        if result.policy_id in KNOWN_TARGET_SIGN_INVERSIONS:
            continue
        # A sign flip would mean the module and the target disagree about what
        # the policy even does.
        assert result.direction_match, f"{result.policy_id} flipped sign"


def test_no_sectoral_row_disagrees_with_its_target_on_sign(sectoral_results):
    """No module now points the opposite way from its own benchmark.

    Three claims. (1) No sectoral row flips sign at all. (2) The insulin cap —
    the row that used to be the sole exception — scores as a deficit
    *increase*, which is the direction CBO publication 57957 scores a $35
    cost-sharing cap extended to private plans: capping a patient's liability
    moves cost onto plans and onto the federal subsidy for them. (3) Its target
    now points that way too, at CBO's own +$11.4B rather than the -$15B saving
    no CBO document produces. Any of the three regressing fails here.
    """
    flipped = {
        result.policy_id
        for results in sectoral_results.values()
        for result in results
        if not result.direction_match
    }
    assert flipped == KNOWN_TARGET_SIGN_INVERSIONS == set()

    insulin = next(
        result
        for result in sectoral_results["Pharma"]
        if result.policy_id == "universal_insulin_cap"
    )
    assert insulin.model_10yr > 0, (
        "the module must score an insulin cost-sharing cap as widening the "
        "deficit, the direction CBO publication 57957 scores it"
    )
    assert insulin.official_10yr == pytest.approx(11.4), (
        "the target must be CBO's own +$11.4B, not the superseded -$15B"
    )


@pytest.mark.parametrize("category", SECTORAL_CATEGORIES)
def test_every_result_carries_source_date_and_provenance(category, sectoral_results):
    """Source and provenance are mandatory, and so is a date unless nobody published
    the figure. A document URL is *not*: supplying one implies the number can be
    found in that document, and for these rounded headline targets it usually
    cannot. The next test makes that obligation explicit for the one label that
    does require a document."""
    registry = SECTORAL_SCENARIO_REGISTRIES[category]
    for result in sectoral_results[category]:
        scenario = registry[result.policy_id]
        assert result.official_source.strip()
        unpublished = result.official_source == UNPUBLISHED_FIGURE_SOURCE
        assert bool(result.benchmark_date) is not unpublished, result.policy_id
        assert "provenance" not in scenario, (
            f"{result.policy_id} restates its provenance in the scenario "
            "registry; provenance lives only in benchmark_sources.py"
        )
        assert provenance_for(result.policy_id) in PROVENANCE_LEVELS
        # The kind describes the outside document. Until December 2026 all 26 of
        # these said "Calibrated reconstruction", though 20 are tests.
        assert result.benchmark_kind == _infer_benchmark_kind(result.official_source)
        assert result.policy_name.strip()


def test_sectoral_urls_are_absolute_when_present(sectoral_results):
    seen_url = False
    for results in sectoral_results.values():
        for result in results:
            if result.benchmark_url:
                seen_url = True
                assert result.benchmark_url.startswith("https://")
    assert seen_url, "at least some sectoral entries should cite a document"


@pytest.mark.parametrize("category", SECTORAL_CATEGORIES)
def test_poor_results_are_documented(category, sectoral_results):
    """``readiness.py --strict`` hard-fails on an undocumented Poor in any
    tier, and a Poor without an explanation is useless to a reader anyway."""
    for result in sectoral_results[category]:
        if result.accuracy_rating == "Poor":
            assert result.known_limitations, (
                f"{result.policy_id} rates Poor with no known_limitations note"
            )


def test_unfitted_scenarios_are_the_ones_that_miss(sectoral_results):
    """Sanity check on the honesty of the ``calibrated_to_target`` flag: a Poor
    sectoral entry is one the module was never fitted to, or one fitted to a
    figure the revision ledger has since replaced. If a row fitted to its *live*
    target drifts to Poor, that is a regression and the readiness gate should be
    blocking on it."""
    for category, results in sectoral_results.items():
        registry = SECTORAL_SCENARIO_REGISTRIES[category]
        for result in results:
            if result.accuracy_rating == "Poor":
                assert (
                    not registry[result.policy_id]["calibrated_to_target"]
                    or target_was_revised(result.policy_id)
                ), f"{result.policy_id} is fitted to its target yet rates Poor"


def test_sectoral_scores_do_not_depend_on_the_scorer_start_year(sectoral_results):
    """The suite scores on `_SCORER_START_YEAR` (2025, matching the policies'
    own start year and the FY2025-2034 window the targets are quoted for).

    All five modules build their effect paths from the policy's start year and
    their own duration, so the scorer's baseline window does not move any of
    these numbers. Pinned rather than assumed: if a module later becomes
    window-sensitive, the error against a FY2025-2034 target would silently
    shift and this catches it.

    The deductions are the exception and by design: they are current law
    through 2028, so a window that opens a year later holds one more year of
    the extension. The Social Security options read the actuaries' calendar
    paths, so a later window holds a later stretch of the phase-in. The IRS
    rows read what the agency spends and collects in each year. The drug rows
    are scored for what they add to negotiated prices in each year. The tariff
    rows read each year's imports and how far buyers have switched by then. The
    clean-energy rows read what the credits cost in each year. The two
    foreign-income rows name their own window, FY2027-2036, because they read what
    the two deductions cost in each year.
    """
    from fiscal_model.scoring import FiscalPolicyScorer

    alt = FiscalPolicyScorer(start_year=2026, use_real_data=False)
    for category, results in sectoral_results.items():
        if category in {
            "Climate", "Deductions", "Social Security", "Enforcement", "Pharma", "Trade"
        }:
            continue
        registry = SECTORAL_SCENARIO_REGISTRIES[category]
        for result in results:
            if "window_first_year" in registry[result.policy_id]:
                continue
            policy = registry[result.policy_id]["policy_factory"]()
            rescored = alt.score_policy(policy, dynamic=False).total_10_year_cost
            assert rescored == pytest.approx(result.model_10yr, rel=1e-9), (
                f"{result.policy_id} moved when the scorer's start year changed"
            )


def test_sectoral_factories_open_on_the_validation_window():
    """Every sectoral factory must state the year its target is quoted for.

    ``validate_sectoral_policy`` pins ``policy.start_year`` to
    ``_SCORER_START_YEAR``, or to the scenario's own ``window_first_year``,
    because these factories are shared with the app and few of them name a
    year of their own — so, unpinned, the scenario would inherit whatever
    ``Policy.start_year`` defaults to, and the app is entitled to move that
    (it opens its own window on ``APP_DEFAULT_START_YEAR``). The pin is a
    no-op while this holds; when it stops holding, the failure belongs here,
    where a human reads it, and not in a scorecard row that quietly drops one
    of its ten active years.
    """
    from fiscal_model.validation.specialized_sectoral import _SCORER_START_YEAR

    off_window = []
    for category, registry in SECTORAL_SCENARIO_REGISTRIES.items():
        for scenario_id, scenario in registry.items():
            stated = int(getattr(scenario["policy_factory"](), "start_year", -1))
            expected = scenario.get("window_first_year", _SCORER_START_YEAR)
            if stated != expected:
                off_window.append(f"{category}/{scenario_id} states {stated}")

    assert not off_window, (
        "sectoral factories no longer open on the window their targets are "
        f"quoted for ({_SCORER_START_YEAR} unless named): {off_window}. Decide per row "
        "whether the target's window moved too before touching the pin."
    )


def test_a_failing_scenario_becomes_an_error_row_not_a_missing_one(monkeypatch):
    """A runner that swallowed an exception would silently shrink the
    calibrated tier and hide the failure from the readiness gate. The row must
    survive with an ``Error`` rating, which readiness hard-fails on."""

    def _boom():
        raise RuntimeError("module exploded")

    monkeypatch.setitem(
        SECTORAL_SCENARIO_REGISTRIES["Trade"]["auto_tariff_25"],
        "policy_factory",
        _boom,
    )
    results = SECTORAL_RUNNERS["Trade"](verbose=False)

    assert len(results) == len(SECTORAL_SCENARIO_REGISTRIES["Trade"])
    failed = next(r for r in results if r.policy_id == "auto_tariff_25")
    assert failed.accuracy_rating == "Error"
    assert failed.known_limitations, "an Error row still needs a note"
    assert "module exploded" in failed.notes
    # The target stays readable even when the module is broken.
    assert failed.official_10yr == official_target_for(
        SECTORAL_SCENARIO_REGISTRIES["Trade"]["auto_tariff_25"]
    )
    assert not failed.direction_match
    # A zero model score against a non-zero target is a 100% miss. Reporting
    # 0.0 would let the failure count inside every accuracy band and pull the
    # tier mean down — the opposite of surfacing it.
    assert failed.abs_percent_difference == 100.0


def test_validate_sectoral_policy_rejects_unknown_inputs():
    with pytest.raises(ValueError, match="Unknown sectoral category"):
        validate_sectoral_policy("Nope", "whatever", verbose=False)
    with pytest.raises(ValueError, match="Unknown scenario"):
        validate_sectoral_policy("Trade", "not_a_scenario", verbose=False)


def test_official_target_for_rejects_a_preset_without_a_score():
    with pytest.raises(KeyError):
        official_target_for({"preset": "Not A Real Preset"})


# ---------------------------------------------------------------------------
# Scorecard registration
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("category", SECTORAL_CATEGORIES)
def test_runner_is_registered_in_the_scorecard(category, scorecard):
    assert DEFAULT_RUNNERS[category] is SECTORAL_RUNNERS[category]
    entries = [e for e in scorecard.entries if e.category == category]
    assert len(entries) == len(SECTORAL_SCENARIO_REGISTRIES[category])
    # Calibrated tier, not the out-of-sample one.
    assert all(e.category != GENERIC_CATEGORY for e in entries)


def test_sectoral_entries_are_in_the_calibrated_tier(scorecard):
    sectoral = [e for e in scorecard.entries if e.category in SECTORAL_CATEGORIES]
    assert len(sectoral) == sum(
        len(reg) for reg in SECTORAL_SCENARIO_REGISTRIES.values()
    )
    assert scorecard.calibrated_entries >= len(sectoral)


# ---------------------------------------------------------------------------
# Provenance
# ---------------------------------------------------------------------------


def test_every_entry_has_a_known_provenance_label(scorecard):
    for entry in scorecard.entries:
        assert entry.provenance in PROVENANCE_LEVELS


def test_provenance_counts_sum_to_the_calibrated_total(scorecard):
    """The whole point of the breakdown: it must partition the tier, so the
    headline count can never be quoted without its provenance split."""
    breakdown = scorecard.calibrated_provenance_breakdown
    assert set(breakdown) == set(PROVENANCE_LEVELS)
    assert sum(breakdown.values()) == scorecard.calibrated_entries
    assert scorecard.calibrated_entries == sum(
        1 for e in scorecard.entries if e.category != GENERIC_CATEGORY
    )


def test_the_tier_counts_published_figures_and_model_estimates_apart(scorecard):
    calibrated = [e for e in scorecard.entries if e.category != GENERIC_CATEGORY]
    assert scorecard.calibrated_published_entries == sum(
        1 for e in calibrated if e.counts_as_published
    )
    assert (
        scorecard.calibrated_model_estimate_entries
        == scorecard.calibrated_provenance_breakdown[MODEL_ESTIMATE]
    )


def test_full_provenance_breakdown_sums_to_all_entries(scorecard):
    assert sum(scorecard.provenance_breakdown.values()) == scorecard.total_entries


def test_non_published_benchmarks_are_labelled_model_estimate(scorecard):
    """Plan §5.2: these are illustrations, not benchmarks. They stay in the
    scorecard, labelled, and out of the headline calibrated count."""
    by_id = {e.policy_id: e for e in scorecard.entries}
    for policy_id in NON_PUBLISHED_BENCHMARK_IDS:
        assert policy_id in by_id, f"{policy_id} disappeared from the scorecard"
        assert by_id[policy_id].provenance == MODEL_ESTIMATE


def test_tcja_full_extension_cites_the_table_it_was_read_from(scorecard):
    """The most visible benchmark cites its table, and says what else that covers:
    CBO's May 2024 "Budgetary Outcomes Under Alternative Assumptions About
    Spending and Revenues" (publication 60114), Table 2.

    Pinned deliberately: it used to point at publication 59710, which is the
    February 2024 *Budget and Economic Outlook*, and then at the summary page
    (60271), whose $4.6 trillion also counts interest and business provisions.
    The figure includes $32 billion of smaller provisions that the calculator leaves
    out."""
    entry = next(e for e in scorecard.entries if e.policy_id == "tcja_full_extension")
    assert entry.provenance == LINE_ITEM_DIFFERS
    assert source_for("tcja_full_extension").scope_differs
    assert entry.official_10yr_billions == pytest.approx(3_423.0)
    assert entry.benchmark_url == (
        "https://www.cbo.gov/system/files/2024-05/60114-Budgetary-Outcomes.pdf"
    )


def test_social_security_fairness_cites_the_right_bill():
    """The record used to point at publication 59434 — CBO's estimate of
    H.R. 3938, the Build It in America Act, which has nothing to do with
    WEP/GPO. The $196B is a rounding of the $195.65B WEP/GPO repeal component
    in CBO's 9 September 2024 estimate of H.R. 82, and the citation must say
    so. Pinned because a plausible-looking cbo.gov link is exactly the kind of
    error nothing else notices."""
    from fiscal_model.validation.cbo_scores import KNOWN_SCORES
    from fiscal_model.validation.preregistered import get_case

    record = KNOWN_SCORES["social_security_fairness_2023"]
    assert record.source_url == "https://www.cbo.gov/system/files/2024-09/hr82.pdf"
    assert record.source_date == "2024-09"
    assert record.ten_year_cost == 196.0
    assert "195.65" in record.notes

    # The manifest row and the score record must cite the same document; the
    # pre-registered target is the unrounded figure the same estimate states.
    case = get_case("ssfa_wep_gpo_repeal_outlays")
    assert case.source_url == record.source_url
    assert case.official_10yr_billions == 195.65


def test_classify_declared_provenance_wins():
    assert (
        classify_provenance(
            policy_id="x",
            official_source="Congressional Budget Office",
            benchmark_url="https://www.cbo.gov/publication/1",
            official_10yr=-100.0,
            declared=SECONDHAND,
        )
        == SECONDHAND
    )


def test_classify_rejects_an_unknown_declared_label():
    with pytest.raises(ValueError, match="Unknown provenance"):
        classify_provenance(
            policy_id="x",
            official_source="CBO",
            official_10yr=-100.0,
            declared="hearsay",
        )


def test_classify_bare_domain_is_not_a_line_item():
    """A homepage is not a citation: the Warren/top-rate TPC targets carry a
    bare taxpolicycenter.org URL and must not be promoted to ``line_item``."""
    assert (
        classify_provenance(
            policy_id="x",
            official_source="Tax Policy Center",
            benchmark_url="https://www.taxpolicycenter.org/",
            official_10yr=-350.0,
        )
        == SECONDHAND
    )


def test_classify_deep_link_is_a_line_item():
    assert (
        classify_provenance(
            policy_id="x",
            official_source="Congressional Budget Office",
            benchmark_url="https://www.cbo.gov/budget-options/54788",
            official_10yr=-70.0,
        )
        == LINE_ITEM
    )


def test_classify_model_estimate_source():
    assert (
        classify_provenance(
            policy_id="x",
            official_source="Model estimate",
            official_10yr=350.0,
        )
        == MODEL_ESTIMATE
    )


def test_classify_falls_back_to_unclassified():
    """A non-round target with no URL is not guessed at — promoting it needs
    someone to find the table."""
    assert (
        classify_provenance(
            policy_id="x",
            official_source="U.S. Treasury",
            official_10yr=-1347.0,
        )
        == UNCLASSIFIED
    )


@pytest.mark.parametrize(
    "value,expected",
    [(450.0, True), (-2700.0, True), (-1200.0, True), (1347.0, False), (167.0, False)],
)
def test_round_hundred_scale_detection(value, expected):
    assert is_round_hundred_scale(value) is expected


# ---------------------------------------------------------------------------
# Phase E provenance pass — the transcription registry
#
# The Phase E *labelling* pass could tell a rounded headline from a table row
# by inspecting the record. It could not tell whether the row exists. These
# tests guard the pass that went and looked.
# ---------------------------------------------------------------------------


def test_no_calibrated_entry_is_unclassified(scorecard):
    """``unclassified`` means "nobody has looked". After the sourcing pass no
    calibrated benchmark may be in that state: a target is either transcribed,
    or it carries a record of what was searched and not found."""
    unclassified = [
        e.policy_id
        for e in scorecard.entries
        if e.category != GENERIC_CATEGORY and e.provenance == UNCLASSIFIED
    ]
    assert unclassified == []
    assert scorecard.calibrated_provenance_breakdown[UNCLASSIFIED] == 0


#: Calibrated benchmarks still labelled ``line_item`` by *inference* — they
#: cite a deep link to a real document, and the Phase E labelling pass took
#: that as evidence of a table row, but nobody has opened the document and read
#: the row. They are the remaining backlog for the sourcing pass and the set
#: may shrink, never grow. (The CBO-options entries are excluded separately:
#: those *were* transcribed, by scripts/extract_cbo_options.py, with report and
#: PDF page numbers recorded in the CSV and the pre-registration manifest.)
CITED_BUT_NOT_TRANSCRIBED = {
    "tcja_full_extension",  # CBO pub 60271; cbo.gov blocks non-browser clients
    # Two of Phase D's three enacted-law components. Their targets are unrounded to
    # three decimals and their manifest notes quote the estimates' own outlay
    # paths, so the Phase D lane plainly read the tables — but the sourcing pass
    # could not re-read them to record a row (both deep links return HTTP 403 to
    # every non-browser client, checked again on 2026-09-01), and this registry
    # only records what was actually opened. They stay `line_item` on the
    # strength of the deep link and join the backlog. The third, the budget caps
    # of 2023, was read and recorded on 2026-12-28, and so were Penn Wharton's two.
    "ssfa_wep_gpo_repeal_outlays",  # CBO, H.R. 82 (2024-09)
    "iija_2021_discretionary",  # CBO, H.R. 3684 / S.Amdt. 2137
}


def test_pl119_21_sources_match_the_transcribed_csv():
    """The P.L. 119-21 provenance records restate figures that live in
    ``pl119_21_jct_line_items.csv``, which is where the runner reads its
    targets. Two copies of a transcribed number is one copy too many unless
    something checks them, so this does."""
    from fiscal_model.validation.specialized_pl119_21 import (
        PL119_21_LINE_ITEMS,
        mapped_line_items,
    )

    by_id = {item.provision_id: item for item in PL119_21_LINE_ITEMS}
    mapped = {item.provision_id for item in mapped_line_items()}
    sourced = {s.policy_id for s in BENCHMARK_SOURCES if s.policy_id in by_id}
    assert sourced == mapped, (
        "every mapped JCT line item needs a provenance record, and only the "
        f"mapped ones may have one; symmetric difference {sourced ^ mapped}"
    )

    for policy_id in mapped:
        item = by_id[policy_id]
        source = source_for(policy_id)
        # The AMT row says that JCT probably scored it with the law's lower rates in place.
        assert source.provenance == (LINE_ITEM_DIFFERS if source.scope_differs else LINE_ITEM)
        assert source.published_10yr_billions == item.deficit_effect_10yr_billions
        assert source.page == f"PDF p. {item.pdf_page}"
        assert item.provision in source.row
        assert f"(item {item.jct_item})" in source.row
        assert item.chapter in source.table


def test_transcribed_entries_cite_a_document(scorecard):
    """A transcription is a claim that somebody opened a document and read a
    row. Without a URL, a date and a table reference it is unverifiable, and no
    better than the rounded headline it replaced. Where the document does not
    print the row's figure, only the source record names it."""
    for entry in scorecard.entries:
        if not entry.transcribed:
            continue
        source = source_for(entry.policy_id)
        url, date = source.url, source.date
        if entry.target_is_published:
            assert (entry.benchmark_url, entry.benchmark_date) == (url, date)
        assert url, f"{entry.policy_id}: transcribed with no URL"
        assert url.startswith("https://")
        assert date, f"{entry.policy_id}: transcribed with no date"
        assert entry.benchmark_table, (
            f"{entry.policy_id}: transcribed with no table/row reference"
        )
        assert entry.sourcing_note, f"{entry.policy_id}: transcribed with no note"


def test_untranscribed_line_items_are_a_named_backlog(scorecard):
    """``line_item`` without a transcription is the weakest thing the scorecard
    says, so the set that is in that state is enumerated rather than inferred.
    Every such entry must still carry a real document link and date."""
    inferred = {
        e.policy_id
        for e in scorecard.entries
        if e.provenance in (LINE_ITEM, LINE_ITEM_DIFFERS)
        and not e.transcribed
        and not e.policy_id.startswith("cbo_opt")
        # Lane R3's three earlier volumes, transcribed the same way by
        # scripts/extract_cbo_options_multi_volume.py: report pages and annual
        # paths in cbo_options_multi_volume_alternatives.csv, the 2020 and 2022
        # figures read from CBO's own workbooks by sheet and row, and the 2018
        # figures re-verified against their stated PDF pages.
        and not re.match(r"cbo20(19|21|23)_", e.policy_id)
    }
    assert inferred <= CITED_BUT_NOT_TRANSCRIBED, (
        f"new untranscribed line_item entries: {sorted(inferred - CITED_BUT_NOT_TRANSCRIBED)}"
    )
    by_id = {e.policy_id: e for e in scorecard.entries}
    for policy_id in inferred:
        entry = by_id[policy_id]
        assert entry.benchmark_url and entry.benchmark_url.startswith("https://")
        assert entry.benchmark_date


def test_line_item_differs_carries_the_published_figure(scorecard):
    """The point of the label: the disagreement has to be *visible*. A row that
    disagrees with its source but does not say how has hidden the one thing the
    pass was run to surface.

    Two kinds of disagreement qualify, and a row must state one of them. The
    usual kind is a *figure* gap wider than the rounding tolerance. The other
    is a *scope* gap, where the transcribed figure matches the carried target
    and the reform the document prices is not the one the module builds --
    ``biden_corporate_28``, whose Treasury row has carried a GILTI
    effective-rate step since the FY2023 edition while the factory scored
    against it sets ``gilti_rate_change=0.0``. Naming that ``line_item`` would
    assert an agreement the documents do not support; leaving it unqualified
    would let the label mean "something is wrong here, unspecified".
    """
    differs = [e for e in scorecard.entries if e.provenance == LINE_ITEM_DIFFERS]
    assert differs, "expected at least one transcription to disagree"
    figure_gaps = 0
    scope_gaps = 0
    for entry in differs:
        published = entry.official_10yr_billions_line_item
        assert published is not None
        gap = abs(published - entry.official_10yr_billions) / max(abs(published), 1e-9)
        source = source_for(entry.policy_id)
        scope = (source.scope_differs if source is not None else "").strip()
        if gap * 100 > CONFIRMATION_TOLERANCE_PCT:
            figure_gaps += 1
        else:
            scope_gaps += 1
            assert scope, (
                f"{entry.policy_id} is labelled line_item_differs, its published "
                f"figure {published} is within rounding of the carried target "
                f"{entry.official_10yr_billions}, and it names no scope "
                "difference either"
            )
    # Both kinds are live, so neither branch can rot unnoticed.
    assert figure_gaps and scope_gaps


def test_confirmed_line_items_agree_with_their_source(scorecard):
    """The mirror image: a ``line_item`` row must sit within the rounding
    tolerance of the figure transcribed for it, or the label is a quiet way of
    adopting a number the document does not support."""
    for entry in scorecard.entries:
        if entry.provenance != LINE_ITEM:
            continue
        source = source_for(entry.policy_id)
        if source is None or source.published_10yr_billions is None:
            continue
        published = source.published_10yr_billions
        gap = abs(published - entry.official_10yr_billions) / max(abs(published), 1e-9)
        assert gap * 100 <= CONFIRMATION_TOLERANCE_PCT, (
            f"{entry.policy_id}: target {entry.official_10yr_billions} is "
            f"{gap * 100:.1f}% from the transcribed {published}; that is a "
            "line_item_differs, not a confirmation"
        )


#: Rows that have had the printed figure as their target since they were added, although
#: the document covers something else too. No older figure was moved for them.
ADDED_ON_THE_PRINTED_FIGURE = {
    "halve_clean_energy_credits",
    "jct2021_bbba_high_income_surcharge",
    "jct2024_buyback_tax_4pct",
    "pl119_21_qbi_199a",
    "tariffs_in_force",
}


def test_target_values_were_not_moved_to_match_a_transcription(scorecard):
    """A sourcing pass records disagreements; it does not resolve them by
    editing a calibrated target. Every calibrated target has a module constant
    fitted to it, so moving one silently turns a 0% row into a miss that says
    nothing about the model.

    "Silently" is the load-bearing word. A target *may* be moved — through
    ``validation/target_revisions.py``, which keeps the old figure as a row
    marked ``superseded_by``, records the document the new one was read from,
    and takes the row out of the fitted tier because the constant is still
    fitted to the superseded number. What this test forbids is the other
    route: quietly setting ``official_10yr`` to a transcribed figure while the
    entry still advertises a ``line_item_differs`` gap, which would leave the
    scorecard claiming a disagreement it had already resolved.

    So a row may carry the printed figure as its target and still read
    ``line_item_differs`` only when the ledger moved it there, or it was added
    with that figure, and its source names a difference in scope, which moving
    the figure does not settle."""
    for entry in scorecard.entries:
        if entry.official_10yr_billions_line_item is None:
            continue
        if entry.official_10yr_billions != entry.official_10yr_billions_line_item:
            continue
        source = source_for(entry.policy_id)
        if entry.policy_id in ADDED_ON_THE_PRINTED_FIGURE:
            assert not entry.target_revision_id
        else:
            assert entry.target_revision_id, (
                f"{entry.policy_id}: the target equals the printed figure and no "
                "ledger row moved it there"
            )
            assert entry.superseded_10yr_billions != entry.official_10yr_billions
        # The flag says nothing about an option check, which no amount was set to match.
        assert entry.category == GENERIC_CATEGORY or not entry.calibrated_to_target
        assert source is not None and source.scope_differs.strip(), (
            f"{entry.policy_id}: the figures agree and no scope difference is "
            "named, so nothing is left to disagree about"
        )


def test_secondhand_rows_record_what_was_searched():
    """"Not located" is a finding and has to be written down, so the next
    person does not repeat the search."""
    for source in BENCHMARK_SOURCES:
        if source.provenance != SECONDHAND:
            continue
        assert len(source.searched.strip()) > 80, (
            f"{source.policy_id}: left secondhand with no real search record"
        )


def test_registry_covers_every_calibrated_benchmark(scorecard):
    """Coverage is the claim being made — "we went through all of them" — so it
    is asserted rather than counted by hand."""
    calibrated = {
        e.policy_id for e in scorecard.entries if e.category != GENERIC_CATEGORY
    }
    covered = {s.policy_id for s in BENCHMARK_SOURCES}
    uncovered = calibrated - covered - CITED_BUT_NOT_TRANSCRIBED
    assert uncovered == set(), f"not sourced: {sorted(uncovered)}"


def test_headline_counts_exclude_the_figures_nobody_published(scorecard):
    """``published_entries`` is what the footer, the README and the docs quote;
    ``total_entries`` additionally includes rows compared with a figure that no
    document prints for the policy.

    A figure known only secondhand is one of those, and so is a row nobody has
    looked into: if a future benchmark lands ``unclassified``, the headline
    shrinks until someone sources it. A withdrawn comparison is not in the headline
    either, although the figure of one withdrawn as a repeat is published.
    """
    assert (
        scorecard.published_entries + scorecard.unpublished_entries
        == scorecard.total_entries
    )
    assert scorecard.unpublished_entries > 0
    assert scorecard.published_entries == sum(
        1 for e in scorecard.entries if e.counts_as_published
    )
    for entry in scorecard.entries:
        if entry.target_is_published:
            assert entry.provenance in (LINE_ITEM, LINE_ITEM_DIFFERS), entry.policy_id
            withdrawn = retired_target_for(entry.policy_id)
            assert withdrawn is None or withdrawn.repeats, entry.policy_id
            assert entry.counts_as_published is (withdrawn is None), entry.policy_id
    for policy_id in NON_PUBLISHED_BENCHMARK_IDS:
        entry = next(e for e in scorecard.entries if e.policy_id == policy_id)
        assert entry.provenance == MODEL_ESTIMATE


def test_ui_tables_partition_the_scorecard_the_same_way_the_counts_do(scorecard):
    """The Validation tab's accessors must slice the scorecard exactly the way
    :class:`ScorecardSummary` counts it.

    The tab's ``published_entries`` used to exclude only ``model_estimate``,
    so an ``unclassified`` row would have been rendered inside the table
    captioned "against a published figure" while the count printed beside it
    excluded that row — the metrics and their own caption would have been
    describing different sets. Pinned row-for-row, not merely by count.
    """
    from fiscal_model.ui.tabs.validation_scorecard import (
        illustration_entries,
        published_entries,
        unsourced_entries,
    )

    buckets = {
        "published": published_entries(scorecard),
        "illustrations": illustration_entries(scorecard),
        "unsourced": unsourced_entries(scorecard),
    }

    assert len(buckets["published"]) == scorecard.published_entries
    assert (
        len(buckets["illustrations"]) + len(buckets["unsourced"])
        == scorecard.unpublished_entries
    )
    assert len(buckets["unsourced"]) == scorecard.provenance_breakdown[UNCLASSIFIED]
    assert sum(len(g) for g in buckets.values()) == scorecard.total_entries

    for entry in scorecard.entries:
        hits = [
            name
            for name, group in buckets.items()
            if any(e is entry for e in group)
        ]
        assert hits == [
            "published"
            if entry.counts_as_published
            else "unsourced"
            if entry.provenance == UNCLASSIFIED
            else "illustrations"
        ], f"{entry.policy_id} ({entry.provenance}) landed in {hits}"


def test_transcribed_rows_name_the_row_not_just_the_table(scorecard):
    """A table reference without the row inside it is not checkable, which is
    exactly what the ``line_item`` label claims to be."""
    for source in BENCHMARK_SOURCES:
        if source.provenance not in (LINE_ITEM, LINE_ITEM_DIFFERS):
            continue
        assert source.row and source.row.strip(), (
            f"{source.policy_id}: transcribed with a table but no row label"
        )


def test_transcribed_and_differs_counts_match_the_entries(scorecard):
    assert scorecard.transcribed_entries == sum(
        1 for e in scorecard.entries if e.transcribed
    )
    assert scorecard.line_item_differs_entries == sum(
        1 for e in scorecard.entries if e.provenance == LINE_ITEM_DIFFERS
    )
    # Transcribed is deliberately the stricter count: it is a subset of the
    # rows labelled line_item / line_item_differs, because a deep link is a
    # document and not a row.
    labelled = sum(
        1 for e in scorecard.entries if e.provenance in (LINE_ITEM, LINE_ITEM_DIFFERS)
    )
    assert scorecard.transcribed_entries < labelled


def test_tariff_presets_join_their_official_score():
    """Two ``CBO_SCORE_MAP`` keys were spelled differently from their
    ``PRESET_POLICIES`` counterparts, so the app showed no official score for
    either preset. Pinned here because the join is by label string and nothing
    else would notice it breaking again."""
    from fiscal_model.app_data import PRESET_POLICIES
    from fiscal_model.preset_ids import PRESET_ID_BY_LABEL

    for label in (
        "\U0001f3ed 25% Steel/Aluminum Tariff",
        "\U0001f3ed Reciprocal Tariffs (-$1.5T)",
    ):
        assert label in CBO_SCORE_MAP, f"{label} lost its official score"
        assert label in PRESET_POLICIES, f"{label} lost its preset row"
        assert label in PRESET_ID_BY_LABEL


def test_no_score_map_key_shadows_a_preset_under_another_spelling():
    """The general form of the same bug: every ``CBO_SCORE_MAP`` label that
    resolves to a catalog preset id must *be* that preset's own label."""
    from fiscal_model.app_data import PRESET_POLICIES
    from fiscal_model.preset_ids import PRESET_ID_BY_LABEL

    label_by_id = {pid: label for label, pid in PRESET_ID_BY_LABEL.items()}
    for label in CBO_SCORE_MAP:
        preset_id = PRESET_ID_BY_LABEL.get(label)
        if preset_id is None:
            continue
        assert label_by_id[preset_id] == label
        assert label in PRESET_POLICIES
