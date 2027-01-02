"""
Tests for the calibrated-target supersede ledger.

The ledger's job is to make a moved Tier 2 target *auditable*: the old figure
stays in the file, the new one cites the row it was read from, and the
registries the app and the runners actually read agree with the live row. These
tests assert each of those, plus the two consequences a revision has — the
transcription stops disagreeing, and the entry leaves the fitted tier.
"""

from __future__ import annotations

import dataclasses
import itertools

import pytest

from fiscal_model.app_data import CBO_SCORE_MAP, PRESET_POLICIES
from fiscal_model.preset_ids import (
    PRESET_ID_BY_LABEL,
    SCORE_ONLY_ID_BY_LABEL,
    preset_id_for_token,
)
from fiscal_model.validation.benchmark_sources import (
    CONFIRMATION_TOLERANCE_PCT,
    source_for,
)
from fiscal_model.validation.preregistered import PREREGISTERED_CASES
from fiscal_model.validation.provenance import LINE_ITEM, LINE_ITEM_DIFFERS
from fiscal_model.validation.scorecard import (
    GENERIC_CATEGORY,
    cached_default_scorecard,
)
from fiscal_model.validation.target_revisions import (
    CALIBRATED_TARGETS,
    EXAMINED_NOT_REVISED,
    RETIRED_POLICY_IDS,
    REVISED_POLICY_IDS,
    assert_target_revisions,
    live_target_for,
    superseded_targets_for,
    target_revision_problems,
    target_was_revised,
)


@pytest.fixture(scope="module")
def scorecard():
    return cached_default_scorecard()


def test_the_ledger_is_internally_consistent():
    """Unique ids, one live row per benchmark, both halves reasoned, the
    replacement cites a document, and the figure actually moved."""
    assert target_revision_problems() == []


@pytest.mark.parametrize(
    "revision_id",
    ["extend_tcja_amt", "extend_tcja_amt.", "extend_tcja_amt.2", "extend_tcja_amt.v0"],
)
def test_a_malformed_revision_id_is_rejected(revision_id, monkeypatch):
    """The id carries the version ordering, so the suffix is checked and not
    only the prefix: a ledger whose rows do not sort cannot be read as a
    history."""
    from fiscal_model.validation import target_revisions as tr

    row = tr.CALIBRATED_TARGETS[0]
    monkeypatch.setattr(
        tr,
        "CALIBRATED_TARGETS",
        (dataclasses.replace(row, revision_id=revision_id, superseded_by=None),),
    )
    problems = tr.target_revision_problems()
    assert any("'.v<n>'" in problem for problem in problems)


def test_the_ledger_agrees_with_what_the_scorecard_scores(scorecard):
    """The check that earns the ledger its keep: it does not *supply* a target,
    so nothing stops ``scenarios.py`` or ``CBO_SCORE_MAP`` drifting away from
    it except this."""
    assert_target_revisions(scorecard.entries)


def test_a_revised_target_is_never_a_tier_1_case():
    """Tier 1 has its own manifest with its own rule. A target appearing in
    both ledgers would mean two mechanisms could move the same number."""
    tier1 = {case.policy_id for case in PREREGISTERED_CASES}
    assert REVISED_POLICY_IDS.isdisjoint(tier1)


def test_tier_1_is_untouched_by_this_pass(scorecard):
    """The out-of-sample tier must not move at all: no Generic entry has a
    revision, and none of them is even eligible for one."""
    generic = [e for e in scorecard.entries if e.category == GENERIC_CATEGORY]
    assert generic, "expected a populated out-of-sample tier"
    assert all(e.target_revision_id is None for e in generic)
    assert all(not target_was_revised(e.policy_id) for e in generic)


#: The revised rows whose module repeats the published amount itself
#: (``planning/lanes/REVIEW_typed_in_pages.md``, ``REVIEW_last_typed_amounts.md``). They
#: report with the fitted rows, because a gap against a figure you copied tests nothing.
_CARRIED_REVISIONS = frozenset({"expand_niit", "extend_enhanced_ptc"})


#: Revised rows whose amount was set by hand to reach the figure that has since
#: been replaced, and still is (``planning/lanes/REVIEW_older_figures.md``).
_SET_FROM_AN_OLDER_FIGURE = frozenset(
    {
        "biden_full_international",
        "biden_gilti_reform",
        "repeal_corporate_amt",
    }
)

#: The two revisions that only put a figure as its table prints it. The site showed the
#: document's figure in one place and the older, slightly different one in another
#: (``planning/lanes/REVIEW_second_reading.md`` §3 and §5).
_ONLY_A_ROUNDING = frozenset({"biden_corporate_28", "repeal_corporate_amt"})


@pytest.mark.parametrize("policy_id", sorted(REVISED_POLICY_IDS))
def test_a_moved_target_does_not_make_a_tuned_row_a_test(policy_id, scorecard):
    """The tier says where the calculator's amount came from, and a target can
    move without it. A row whose amount was set to reach the old figure stays
    with the tuned rows and says so. So does a module that repeats published
    amounts. Every other revised row is worked out."""
    entry = next(e for e in scorecard.entries if e.policy_id == policy_id)
    assert entry.carried_from_published is (policy_id in _CARRIED_REVISIONS)
    assert entry.set_from_older_figure is (policy_id in _SET_FROM_AN_OLDER_FIGURE)
    assert entry.calibrated_to_target is (
        entry.carried_from_published or entry.set_from_older_figure
    )
    assert entry.target_revision_id == live_target_for(policy_id).revision_id
    assert entry.superseded_10yr_billions == (
        superseded_targets_for(policy_id)[-1].official_10yr_billions
    )
    assert entry.target_revision_reason.strip()


#: Revisions that moved the target to another *point*, and revisions that
#: replaced a point with a published *range*. The two make different claims, so
#: they are held to different — but equally strict — assertions below.
_POINT_REVISIONS = sorted(
    p for p in REVISED_POLICY_IDS if not live_target_for(p).is_range
)
_RANGE_REVISIONS = sorted(
    p for p in REVISED_POLICY_IDS if live_target_for(p).is_range
)


#: Revised onto the figure the document prints, although the document scores a
#: broader reform than the calculator builds. The source record says how.
_REVISED_WITH_A_SCOPE_VERDICT = frozenset(
    {
        "biden_corporate_28",
        "biden_estate_reform",
        "carbon_tax_50",
        "extend_tcja_amt",
        "repeal_ira_credits",
        "tcja_full_extension",
    }
)


@pytest.mark.parametrize("policy_id", _POINT_REVISIONS)
def test_a_revised_row_now_confirms_its_transcription(policy_id, scorecard):
    """A revision resolves a ``line_item_differs``: the carried target *is* the
    published figure now, so the entry must read as a confirmation and must not
    still advertise a gap. A document with a wider scope is the exception, and
    its record has to say what the calculator leaves out."""
    entry = next(e for e in scorecard.entries if e.policy_id == policy_id)
    source = source_for(policy_id)
    assert source is not None
    if policy_id in _REVISED_WITH_A_SCOPE_VERDICT:
        assert entry.provenance == LINE_ITEM_DIFFERS
        assert source.scope_differs
    else:
        assert entry.provenance == LINE_ITEM
        assert entry.official_10yr_billions_line_item is None
    published = source.published_10yr_billions
    assert published is not None
    gap = abs(published - entry.official_10yr_billions) / abs(published) * 100
    assert gap <= CONFIRMATION_TOLERANCE_PCT


@pytest.mark.parametrize("policy_id", _RANGE_REVISIONS)
def test_a_range_revision_publishes_its_bounds_and_keeps_the_gap_visible(
    policy_id, scorecard
):
    """A range revision makes the opposite claim to a point revision.

    It says the published estimates do not settle on one figure, so the point the
    registries carry is one estimate out of the range, or a round figure, and it
    stays where it is. The transcription must therefore still read
    ``line_item_differs`` and still advertise the published figure it found —
    hiding that would make the carried point look more settled than it is — while
    the entry exposes the bounds and where the model falls relative to them.
    """
    entry = next(e for e in scorecard.entries if e.policy_id == policy_id)
    live = live_target_for(policy_id)

    assert entry.published_range_low_billions == live.published_low_10yr_billions
    assert entry.published_range_high_billions == live.published_high_10yr_billions
    assert entry.within_published_range is not None
    assert entry.distance_to_published_range_billions is not None
    # The carried point must be inside what was published, or the ledger is
    # asserting a range the scorecard contradicts.
    assert live.contains(entry.official_10yr_billions)
    assert entry.official_10yr_billions_line_item is not None
    assert entry.provenance != LINE_ITEM


@pytest.mark.parametrize("policy_id", sorted(set(_POINT_REVISIONS) - _ONLY_A_ROUNDING))
def test_a_revision_moves_the_figure_by_more_than_rounding(policy_id):
    """A "revision" that restates the old number is noise. Each of these has to
    be a change a reader would care about."""
    live = live_target_for(policy_id)
    old = superseded_targets_for(policy_id)[-1]
    gap = abs(live.official_10yr_billions - old.official_10yr_billions)
    assert gap / max(abs(live.official_10yr_billions), 1e-9) * 100 > (
        CONFIRMATION_TOLERANCE_PCT
    )


@pytest.mark.parametrize("policy_id", _RANGE_REVISIONS)
def test_a_range_revision_replaces_a_point_that_was_not_a_bound(policy_id):
    """The range has to be news too: a point that already sat on a bound would
    make the revision a relabelling rather than a correction."""
    live = live_target_for(policy_id)
    old = superseded_targets_for(policy_id)[-1]
    assert not old.is_range
    assert old.official_10yr_billions is not None
    assert old.official_10yr_billions != live.published_low_10yr_billions
    assert old.official_10yr_billions != live.published_high_10yr_billions


def test_the_summary_counts_the_revisions(scorecard):
    """A moved target shrinks the fitted tier, so the count has to be visible
    next to the mean it changes."""
    assert scorecard.revised_target_entries == len(REVISED_POLICY_IDS)


#: Every revision the ledger carries, pinned as ``policy_id -> (superseded,
#: live)``. Three are the AMT/insulin and Wave 3 passes, twelve are the Wave 4
#: provenance lane, and one is the 2026-09-05 corporate/PTC lane. A ``None``
#: live figure is a range row, whose bounds are pinned separately below.
_LEDGER: dict[str, tuple[float, float | None]] = {
    # AMT / insulin pass
    "extend_tcja_amt": (450.0, 1_357.1),
    "universal_insulin_cap": (-15.0, 11.4),
    # Wave 3
    "pillar_two_adoption": (-80.0, None),
    # Wave 4 -- the twelve targets the provenance lane moved
    "auto_tariff_25": (-386.2, -404.7),
    "biden_eitc_childless": (178.0, 162.6),
    "biden_full_international": (-700.0, -632.2),
    "biden_gilti_reform": (-280.0, -373.9),
    "eliminate_salt": (-1_200.0, -1_621.0),
    "extend_enhanced_ptc": (335.0, 350.0),
    "fdii_repeal": (-200.0, -158.0),
    "reciprocal_tariffs": (-1_200.0, None),
    "repeal_ev_credits": (-182.3, -189.8),
    "repeal_salt_cap": (1_100.0, 1_169.0),
    "trump_universal_10": (-2_000.0, -2_171.1),
    # Corporate/PTC lane -- a `model_estimate` target replaced by the two
    # published conventional scores of the same reform on the same window.
    "trump_corporate_15": (1_920.0, None),
    # H9 -- the pass over the eighteen calibrated targets that were not
    # `line_item`. Five points and one range.
    "eliminate_estate_tax": (350.0, 407.2),
    "eliminate_mortgage": (-300.0, None),
    "repeal_ira_credits": (-783.0, -851.0),
    "ss_donut_250k": (-2_700.0, -1_426.8),
    "tcja_rates_only": (3_185.0, 2_158.7),
    "trump_china_60": (-500.0, -650.0),
    # REVIEW-SS-cap -- the two Social Security cap figures no publication
    # carries, moved onto CBO's own rows.
    "ss_cap_90_pct": (-800.0, -727.6),
    "ss_eliminate_cap": (-3_200.0, -1_893.3),
    # REVIEW-TCJA-scope -- the 2017-law figures moved onto the parts the
    # calculator extends: before interest, without the business provisions.
    "tcja_full_extension": (4_600.0, 3_423.0),
    "tcja_no_salt_cap": (5_700.0, 5_100.0),
    # REVIEW-todays-law -- the 2021 estate bill, from a rounded total onto the
    # one JCT printed.
    "biden_estate_reform": (-450.0, -429.6),
    # REVIEW-typed-in-pages -- a five-year-old JCT figure, rounded, onto CBO's
    # newest; and the climate module's own calibration onto the one published
    # estimate of the same tax.
    "expand_niit": (-250.0, -342.2),
    "carbon_tax_50": (-1_700.0, -1_877.0),
    # REVIEW-source-labels -- two figures no document prints, moved onto published
    # scores of the same policies.
    "steel_tariff_25": (-60.0, -123.9),
    "ctc_extension": (600.0, 692.8),
    # REVIEW-irs-funding -- the 2022 law's revenue less the money that brings it in,
    # and a figure no document prints onto the 2025 budget's own line.
    "ira_enforcement": (-180.4, -100.8),
    "double_enforcement": (-340.0, -236.7),
    # REVIEW-second-reading -- two figures onto the amount their table prints.
    "biden_corporate_28": (-1_347.0, -1_349.9),
    "repeal_corporate_amt": (220.0, 222.2),
}

#: The label each revised benchmark is shown under, since a label embeds the
#: official figure and so has to move with it. ``eliminate_salt`` is a
#: score-only entry: it has an official score and a Build id but no preset row.
_REVISED_LABELS: dict[str, str] = {
    "auto_tariff_25": "\U0001f3ed 25% Auto Tariff (-$405B)",
    "biden_full_international": "\U0001f30d Biden International Package (-$632B)",
    "eliminate_salt": "\U0001f4cb Eliminate SALT Deduction (-$207B)",
    "extend_enhanced_ptc": "\U0001f3e5 Restore ACA Enhanced PTCs ($350B)",
    "extend_tcja_amt": "⚖️ AMT: Extend TCJA Relief ($1.36T)",
    "pillar_two_adoption": "\U0001f30d Pillar Two Adoption",
    "reciprocal_tariffs": "\U0001f3ed Reciprocal Tariffs (-$1.5T)",
    "repeal_corporate_amt": "⚖️ Repeal Corporate AMT (+$222B)",
    "repeal_ev_credits": "\U0001f331 Repeal EV Credits (-$190B)",
    "trump_universal_10": "\U0001f3ed Trump Universal 10% Tariff (-$2.17T)",
    # H9 moved these six targets and renamed nothing; the 2026-09-11
    # label-figure lane took the five whose labels embedded a figure. See
    # `_LABELS_QUOTING_A_SUPERSEDED_FIGURE` below, now empty.
    "eliminate_estate_tax": "\U0001f3e0 Eliminate Estate Tax ($407B)",
    "eliminate_mortgage": "\U0001f4cb Eliminate Mortgage Deduction (-$368B)",
    "repeal_ira_credits": "\U0001f331 Repeal IRA Clean Energy Credits (-$851B)",
    "ss_donut_250k": "\U0001f4b0 SS Donut Hole $250K (-$1.43T)",
    "tcja_rates_only": "\U0001f3db\ufe0f TCJA Rates Only",
    "trump_china_60": "\U0001f3ed Trump 60% China Tariff (-$650B)",
    # REVIEW-SS-cap moved both targets and both labels together.
    "ss_cap_90_pct": "\U0001f4b0 SS Cap to 90% (CBO: -$728B)",
    "ss_eliminate_cap": "\U0001f4b0 Eliminate SS Cap (-$1.89T)",
    # REVIEW-TCJA-scope: one label moved with its target, the other never
    # carried a figure.
    "tcja_full_extension": "\U0001f3db\ufe0f TCJA Full Extension (CBO: $3.42T)",
    "tcja_no_salt_cap": "\U0001f3db\ufe0f TCJA Extension (No SALT Cap)",
    # REVIEW-todays-law: the name moved with the figure, because no Biden
    # budget proposed this exemption.
    "biden_estate_reform": (
        "\U0001f3e0 Lower the Estate Exemption to $3.5M (-$430B)"
    ),
    # REVIEW-typed-in-pages moved both targets and both labels together.
    "expand_niit": "\U0001f4b0 Expand NIIT (-$342B)",
    "carbon_tax_50": "\U0001f331 Carbon Tax \\$50/ton (-$1.88T)",
    # REVIEW-source-labels took the figures out of both labels before it moved
    # the targets, and put none back.
    "steel_tariff_25": "\U0001f3ed 25% Steel/Aluminum Tariff",
    "ctc_extension": "\U0001f476 CTC Extension",
    # REVIEW-irs-funding moved the figure and the label together.
    "ira_enforcement": "\U0001f50d IRS Funding in the 2022 Law (-$101B)",
}

#: Revised rows no page shows any more, so no label carries their figure. Each
#: page moved to a comparison on today's law with a row of its own (lanes REVIEW-todays-law,
#: REVIEW-foreign-income, REVIEW-corporate-receipts, REVIEW-typed-in-pages,
#: REVIEW-irs-funding, REVIEW-older-figures and REVIEW-drug-pages), and the row
#: keeps the figure for the law its document measured, in the scenario itself.
_REVISED_WITHOUT_A_PAGE = frozenset(
    {
        "biden_corporate_28",
        "biden_eitc_childless",
        "biden_gilti_reform",
        "double_enforcement",
        "fdii_repeal",
        "repeal_salt_cap",
        "trump_corporate_15",
        "universal_insulin_cap",
    }
)

#: List prices that quote another publisher on today's law while the scorecard
#: row keeps the figure for the law its own document measured. Build shows
#: ``eliminate_salt`` at Tax Foundation's figure; the row scores CBO's Option
#: 49 on CBO's baseline, in which the cap lapsed after 2025.
_LIST_PRICES_ON_TODAYS_LAW: dict[str, tuple[float, str]] = {
    "eliminate_salt": (-207.2, "Tax Foundation"),
}

#: Labels that quote a figure their target no longer carries, with the reason
#: they were not renamed.
#:
#: **Empty since 2026-09-11, and the emptiness is the assertion.** Wave B is
#: file-disjoint by design: preset labels are `CBO_SCORE_MAP` keys and
#: `planning/HIGH_STAKES_ACCURACY.md` §4 gives the label rule to H1 and H6, both
#: of which touch `app_data.py` in Wave A, so H9 moved the FIGURES and declared
#: the five labels here rather than renaming a map key under another lane's
#: feet. The label-figure lane that followed took all five --
#: `_REVISED_LABELS` above now carries the new spellings, and each old one
#: resolves through `preset_ids.LEGACY_LABEL_ALIASES`.
#:
#: The dict is kept rather than deleted because the next provenance pass will
#: need it again: a lane that cannot reach a label should declare it here, and
#: `test_the_labels_h9_left_quoting_a_superseded_figure_are_declared` will then
#: fail until someone discharges it.
_LABELS_QUOTING_A_SUPERSEDED_FIGURE: dict[str, str] = {}

#: The stable id each revised preset resolves to. Written out rather than read
#: back off the catalog, because a test that derives the id from the catalog
#: cannot notice the catalog renaming it.
_STABLE_IDS_FOR_REVISED: dict[str, str] = {
    "auto_tariff_25": "tariff-auto-25pct",
    "biden_full_international": "international-package",
    "eliminate_salt": "salt-deduction-eliminate",
    "extend_enhanced_ptc": "aca-ptc-extend-enhanced",
    "extend_tcja_amt": "amt-extend-tcja-relief",
    "ira_enforcement": "irs-enforcement-ira",
    "pillar_two_adoption": "pillar-two-adoption",
    "reciprocal_tariffs": "tariff-reciprocal",
    "repeal_corporate_amt": "amt-repeal-corporate",
    "repeal_ev_credits": "ev-credit-repeal",
    "trump_universal_10": "tariff-universal-10pct",
    "eliminate_estate_tax": "estate-repeal",
    "eliminate_mortgage": "mortgage-deduction-eliminate",
    "repeal_ira_credits": "ira-clean-energy-repeal",
    "ss_donut_250k": "ss-donut-250k",
    "tcja_rates_only": "tcja-rates-only",
    "trump_china_60": "tariff-china-60pct",
    "ss_cap_90_pct": "ss-cap-90pct",
    "ss_eliminate_cap": "ss-cap-eliminate",
    "tcja_full_extension": "tcja-full-extension",
    "tcja_no_salt_cap": "tcja-extension-no-salt-cap",
    "biden_estate_reform": "estate-exemption-3-5m",
    "expand_niit": "niit-expand",
    "carbon_tax_50": "carbon-tax-50",
    "steel_tariff_25": "tariff-steel-aluminum-25pct",
    "ctc_extension": "ctc-extension",
}

#: Policies revised more than once: (policy, revision ids oldest first).
SECOND_REVISIONS = {
    "auto_tariff_25": ("auto_tariff_25.v1", "auto_tariff_25.v2", "auto_tariff_25.v3"),
    "extend_enhanced_ptc": (
        "extend_enhanced_ptc.v1",
        "extend_enhanced_ptc.v2",
        "extend_enhanced_ptc.v3",
    ),
    "ira_enforcement": (
        "ira_enforcement.v1",
        "ira_enforcement.v2",
        "ira_enforcement.v3",
    ),
    "repeal_ev_credits": (
        "repeal_ev_credits.v1",
        "repeal_ev_credits.v2",
        "repeal_ev_credits.v3",
    ),
}

#: Live rows that replaced nothing. A range can only be stated in the ledger, so a
#: comparison that starts as a range has a row here from its first day.
FIRST_ROWS = frozenset({"irs_money_restored"})


def test_the_ledger_holds_exactly_the_revisions_these_passes_made():
    """Pin the ledger's contents. Another revision appearing without a test
    change means a target moved without anyone deciding to move it."""
    assert sorted(REVISED_POLICY_IDS) == sorted(_LEDGER)
    # Two rows per revision: a superseded one and its live replacement, plus
    # one standalone row per **retirement** — a withdrawal has no replacement
    # and no predecessor, which is what distinguishes it from a supersession.
    # Owner decision (4) added the first two, and the third repeats an option
    # check; see tests/test_target_retirement.
    assert len(REVISED_POLICY_IDS) == len(_LEDGER) == 34
    assert len(RETIRED_POLICY_IDS) == 3
    # Plus one row per *second* revision of a policy already in the ledger, which
    # adds a live row without adding a policy, and one per row that replaced
    # nothing.
    assert len(SECOND_REVISIONS) == 4
    assert (
        len(CALIBRATED_TARGETS)
        == 2 * len(_LEDGER)
        + len(RETIRED_POLICY_IDS)
        + len(SECOND_REVISIONS)
        + len(FIRST_ROWS)
        == 76
    )
    for policy_id in FIRST_ROWS:
        assert live_target_for(policy_id).is_range, policy_id
        assert not superseded_targets_for(policy_id), policy_id
    for policy_id, chain in SECOND_REVISIONS.items():
        rows = [t for t in CALIBRATED_TARGETS if t.policy_id == policy_id]
        assert [t.revision_id for t in rows] == list(chain), policy_id
        for older, newer in itertools.pairwise(chain):
            row = next(t for t in rows if t.revision_id == older)
            assert row.superseded_by == newer, older

    for policy_id, (superseded, live_point) in sorted(_LEDGER.items()):
        live = live_target_for(policy_id)
        assert superseded_targets_for(policy_id)[-1].official_10yr_billions == (
            pytest.approx(superseded)
        ), policy_id
        if live_point is None:
            assert live.is_range, policy_id
            assert live.official_10yr_billions is None, policy_id
        else:
            assert not live.is_range, policy_id
            assert live.official_10yr_billions == pytest.approx(live_point), policy_id


def test_the_range_revisions_state_the_bounds_they_were_read_from():
    """A range is the ledger's strongest claim -- that no single published
    figure exists -- so every set of bounds is pinned rather than derived."""
    pillar = live_target_for("pillar_two_adoption")
    assert (
        pillar.published_low_10yr_billions,
        pillar.published_high_10yr_billions,
    ) == (-102.6, 56.5)
    # Wave 4: three modellers scored the same announced reciprocal schedule on
    # the same fiscal window and disagree by 29%, so the target is the spread.
    reciprocal = live_target_for("reciprocal_tariffs")
    assert (
        reciprocal.published_low_10yr_billions,
        reciprocal.published_high_10yr_billions,
    ) == (-1_800.0, -1_400.0)
    # The superseded point was not merely a different magnitude: it was Tax
    # Foundation's *dynamic* score in a column of conventional ones, which is
    # why it falls outside the conventional range entirely.
    assert not reciprocal.contains(-1_200.0)
    # Corporate/PTC lane: PWBM and Tax Foundation scored 21% -> 15% for all
    # corporations on this repository's own window and landed 13% apart. The
    # superseded +$1,920B was not a third estimate -- it was this model's own
    # output -- and sits far outside both.
    trump = live_target_for("trump_corporate_15")
    assert (
        trump.published_low_10yr_billions,
        trump.published_high_10yr_billions,
    ) == (595.0, 673.1)
    assert not trump.contains(1_920.0)
    # H9: two independent models price full repeal of the mortgage interest
    # deduction on a post-P.L. 119-21 baseline and land 35% apart, and no
    # agency has scored repeal at all. The superseded -$300B matches neither
    # bound and sits outside the range entirely, which is why the anchor had
    # to move with the revision.
    mortgage = live_target_for("eliminate_mortgage")
    assert (
        mortgage.published_low_10yr_billions,
        mortgage.published_high_10yr_billions,
    ) == (-495.0, -367.9)
    assert not mortgage.contains(-300.0)
    assert mortgage.contains(-367.9)
    # REVIEW-irs-funding: the committee gives a range for the Senate's IRS bill, and
    # calls its low end likely.
    irs_money = live_target_for("irs_money_restored")
    assert (
        irs_money.published_low_10yr_billions,
        irs_money.published_high_10yr_billions,
    ) == (-200.0, -100.0)


def test_every_range_revision_is_pinned_here():
    """A fifth range appearing without a set of bounds in the test above would
    be a target changing shape with nobody stating what it changed to."""
    assert set(_RANGE_REVISIONS) == {
        "pillar_two_adoption",
        "reciprocal_tariffs",
        "trump_corporate_15",
        "eliminate_mortgage",
    }


def test_a_first_row_can_carry_a_range_too():
    """`irs_money_restored` never had an older target, so it is no revision, but
    its bounds are pinned above like the others'."""
    first_ranges = {
        row.policy_id
        for row in CALIBRATED_TARGETS
        if row.is_range and row.policy_id not in REVISED_POLICY_IDS
    }
    assert first_ranges == {"irs_money_restored"} <= FIRST_ROWS


def test_the_app_labels_carry_the_revised_figures():
    """Preset labels embed the official number, so a moved target that leaves
    the label alone would show the app quoting a figure the scorecard no longer
    scores against. The label and its ``preset_ids`` twin must move together."""
    assert not set(_REVISED_LABELS) & _REVISED_WITHOUT_A_PAGE
    assert set(_REVISED_LABELS) | _REVISED_WITHOUT_A_PAGE == set(REVISED_POLICY_IDS)

    for policy_id, label in sorted(_REVISED_LABELS.items()):
        assert label in CBO_SCORE_MAP, f"{label} missing from CBO_SCORE_MAP"
        assert label in PRESET_POLICIES, f"{label} missing from PRESET_POLICIES"
        assert label in PRESET_ID_BY_LABEL, f"{label} missing from preset_ids"

        live = live_target_for(policy_id)
        carried = CBO_SCORE_MAP[label]["official_score"]
        if policy_id in _LIST_PRICES_ON_TODAYS_LAW:
            figure, publisher = _LIST_PRICES_ON_TODAYS_LAW[policy_id]
            assert carried == pytest.approx(figure), label
            assert publisher in CBO_SCORE_MAP[label]["source"], label
            assert CBO_SCORE_MAP[label]["source_url"], label
        elif live.is_range:
            # A range row carries an in-range anchor rather than a transcribed
            # point, so the assertion is containment, not equality.
            assert live.contains(carried), (label, carried)
        else:
            assert carried == pytest.approx(live.official_10yr_billions), label

    # And the superseded spellings are gone, so no share link, status map or
    # validation badge can still resolve the old figure. (H9's five labels are
    # the stated exception below: the FIGURE moved and the label did not,
    # because renaming a `CBO_SCORE_MAP` key belongs to H1/H6.)
    for stale in (
        "⚖️ AMT: Extend TCJA Relief ($450B)",
        "\U0001f48a Universal Insulin Cap (-$15B)",
        "\U0001f48a Universal Insulin Cap ($11B)",
        "\U0001f3ed 25% Auto Tariff (-$100B)",
        "\U0001f3ed 25% Auto Tariff (-$386B)",
        "\U0001f4bc EITC Childless Expansion (CBO: $178B)",
        "\U0001f30d Biden International Package (-$700B)",
        "\U0001f30d Biden GILTI Reform (-$280B)",
        "\U0001f4cb Eliminate SALT Deduction (-$1.2T)",
        "\U0001f3e5 Extend ACA Enhanced PTCs ($350B)",
        "\U0001f30d Repeal FDII (-$200B)",
        "\U0001f50d IRA Enforcement Funding (-$200B)",
        "\U0001f3ed Reciprocal Tariffs (-$1.2T)",
        "\U0001f331 Repeal EV Credits ($200B)",
        "\U0001f4cb Repeal SALT Cap ($1.1T)",
        "\U0001f3ed Trump Universal 10% Tariff (-$2T)",
        # H9's five, renamed by the 2026-09-11 label-figure lane. The old
        # spellings still RESOLVE -- see
        # `test_h9s_five_labels_were_renamed_and_the_old_spellings_still_resolve`
        # below; what must be gone is their presence as *live* keys.
        "\U0001f3e0 Eliminate Estate Tax ($350B)",
        "\U0001f4cb Eliminate Mortgage Deduction (-$300B)",
        "\U0001f331 Repeal IRA Clean Energy Credits ($783B)",
        "\U0001f4b0 SS Donut Hole $250K (-$2.7T)",
        "\U0001f3ed Trump 60% China Tariff (-$500B)",
        # REVIEW-SS-cap's pair.
        "\U0001f4b0 SS Cap to 90% (CBO: -$800B)",
        "\U0001f4b0 Eliminate SS Cap (-$3.2T)",
        # REVIEW-TCJA-scope.
        "\U0001f3db\ufe0f TCJA Full Extension (CBO: $4.6T)",
        # REVIEW-todays-law.
        "\U0001f3e0 Biden Estate Reform (-$450B)",
        "\U0001f4cb Eliminate SALT Deduction (-$1.62T)",
        # REVIEW-foreign-income.
        "\U0001f30d Biden GILTI Reform (-$374B)",
        "\U0001f30d Repeal FDII (-$158B)",
        # REVIEW-corporate-receipts.
        "\U0001f3e2 Biden Corporate 28% (Treasury: -$1.35T)",
        "\U0001f3e2 Trump Corporate 15%",
        # REVIEW-typed-in-pages.
        "\U0001f4bc EITC Childless Expansion (Treasury: $163B)",
        "\U0001f4cb Cap Employer Health Exclusion (-$450B)",
        "\U0001f4cb Eliminate Step-Up Basis (-$500B)",
        "\U0001f4b0 Expand NIIT (JCT: -$250B)",
        "\U0001f331 Carbon Tax \\$50/ton (-$1.7T)",
        # REVIEW-source-labels.
        "\U0001f3ed 25% Steel/Aluminum Tariff (-$60B)",
        "\U0001f476 CTC Extension (CBO: $600B)",
        # REVIEW-irs-funding.
        "\U0001f50d IRA Enforcement Funding (-$180B)",
        "\U0001f50d Double IRS Enforcement",
        "\U0001f50d High-Income Enforcement",
        # REVIEW-older-figures.
        "\U0001f4cb Repeal SALT Cap ($1.17T)",
        # REVIEW-clean-energy-credits.
        "\U0001f331 Repeal EV Credits (-$182B)",
    ):
        assert stale not in CBO_SCORE_MAP
        assert stale not in PRESET_POLICIES
        assert stale not in PRESET_ID_BY_LABEL
        assert stale not in SCORE_ONLY_ID_BY_LABEL


def test_the_rows_without_a_page_still_carry_the_live_figure():
    """No label can hold these rows to the ledger, so this does."""
    from fiscal_model.validation.scenarios import (
        CORPORATE_VALIDATION_SCENARIOS,
        ENFORCEMENT_VALIDATION_SCENARIOS_COMPARE,
        INTERNATIONAL_VALIDATION_SCENARIOS_COMPARE,
        PHARMA_VALIDATION_SCENARIOS_COMPARE,
        TAX_CREDIT_VALIDATION_SCENARIOS,
        TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE,
    )

    scenarios = {
        **ENFORCEMENT_VALIDATION_SCENARIOS_COMPARE,
        **INTERNATIONAL_VALIDATION_SCENARIOS_COMPARE,
        **CORPORATE_VALIDATION_SCENARIOS,
        **TAX_CREDIT_VALIDATION_SCENARIOS,
        **TAX_EXPENDITURE_VALIDATION_SCENARIOS_COMPARE,
        **PHARMA_VALIDATION_SCENARIOS_COMPARE,
    }
    for policy_id in _REVISED_WITHOUT_A_PAGE:
        scenario = scenarios[policy_id]
        assert "preset" not in scenario, policy_id
        live = live_target_for(policy_id)
        if live.is_range:
            assert live.contains(scenario["expected_10yr"]), policy_id
        else:
            assert scenario["expected_10yr"] == pytest.approx(
                live.official_10yr_billions
            ), policy_id


def test_the_old_foreign_income_names_still_open_their_pages():
    """In a link somebody saved, with the old figure or without it."""
    from fiscal_model.preset_ids import preset_id_for_token

    for old, preset_id in (
        ("\U0001f30d Biden GILTI Reform (-$374B)", "gilti-reform"),
        ("Biden GILTI Reform", "gilti-reform"),
        ("\U0001f30d Repeal FDII (-$158B)", "fdii-repeal"),
        ("Repeal FDII", "fdii-repeal"),
    ):
        assert preset_id_for_token(old) == preset_id, old


def test_the_old_corporate_names_still_open_their_pages():
    """In a link somebody saved, with the old figure or without it."""
    from fiscal_model.preset_ids import preset_id_for_token

    for old, preset_id in (
        ("\U0001f3e2 Biden Corporate 28% (Treasury: -$1.35T)", "corporate-28pct"),
        ("Biden Corporate 28%", "corporate-28pct"),
        ("\U0001f3e2 Trump Corporate 15%", "corporate-15pct"),
        ("Trump Corporate 15%", "corporate-15pct"),
    ):
        assert preset_id_for_token(old) == preset_id, old


def test_the_old_typed_in_names_still_open_their_pages():
    """In a link somebody saved, with the old figure or without it."""
    from fiscal_model.preset_ids import preset_id_for_token

    for old, preset_id in (
        ("\U0001f4bc EITC Childless Expansion (CBO: $178B)", "eitc-childless-expansion"),
        (
            "\U0001f4bc EITC Childless Expansion (Treasury: $163B)",
            "eitc-childless-expansion",
        ),
        ("EITC Childless Expansion", "eitc-childless-expansion"),
        (
            "\U0001f4cb Cap Employer Health Exclusion (-$450B)",
            "cap-employer-health-exclusion",
        ),
        ("Cap Employer Health Exclusion", "cap-employer-health-exclusion"),
        ("\U0001f4cb Eliminate Step-Up Basis (-$500B)", "step-up-basis-eliminate"),
        ("Eliminate Step-Up Basis", "step-up-basis-eliminate"),
        ("\U0001f4b0 Expand NIIT (JCT: -$250B)", "niit-expand"),
        ("Expand NIIT", "niit-expand"),
        ("\U0001f331 Carbon Tax \\$50/ton (-$1.7T)", "carbon-tax-50"),
    ):
        assert preset_id_for_token(old) == preset_id, old


def test_the_old_names_of_the_vehicle_credits_still_open_their_page():
    """In a link somebody saved, with the old figure or without it."""
    from fiscal_model.preset_ids import preset_id_for_token

    for old in (
        "\U0001f331 Repeal EV Credits ($182B)",
        "\U0001f331 Repeal EV Credits (-$182B)",
        "Repeal EV Credits",
    ):
        assert preset_id_for_token(old) == "ev-credit-repeal", old


def test_the_old_irs_names_still_open_their_pages():
    """In a link somebody saved, with the old figure or without it."""
    from fiscal_model.preset_ids import preset_id_for_token

    for old, preset_id in (
        ("\U0001f50d IRA Enforcement Funding (-$180B)", "irs-enforcement-ira"),
        ("IRA Enforcement Funding", "irs-enforcement-ira"),
        ("\U0001f50d Double IRS Enforcement (-$340B)", "irs-enforcement-double"),
        ("\U0001f50d Double IRS Enforcement", "irs-enforcement-double"),
        ("Double IRS Enforcement", "irs-enforcement-double"),
        ("\U0001f50d High-Income Enforcement (-$250B)", "irs-enforcement-high-income"),
        ("\U0001f50d High-Income Enforcement", "irs-enforcement-high-income"),
        ("High-Income Enforcement", "irs-enforcement-high-income"),
    ):
        assert preset_id_for_token(old) == preset_id, old


def test_the_labels_h9_left_quoting_a_superseded_figure_are_declared():
    """H9 moved five figures and renamed nothing; the debt is now discharged.

    `planning/HIGH_STAKES_ACCURACY.md` §4 gives the label rule to H1 and H6,
    which own `app_data.py` in Wave A; a provenance lane renaming a map key
    under them is the collision the sequencing exists to prevent. So the labels
    that quoted a superseded figure were *declared* rather than left to be
    noticed, and the 2026-09-11 label-figure lane renamed all five.

    The test now runs in the other direction. It still accepts a declaration —
    the next provenance pass may need one — but it insists that a declared
    label genuinely still spells the old number, so an entry cannot be left
    behind after its rename lands.
    """
    for policy_id, reason in sorted(_LABELS_QUOTING_A_SUPERSEDED_FIGURE.items()):
        assert policy_id in REVISED_POLICY_IDS, policy_id
        assert reason.strip(), policy_id
        label = _REVISED_LABELS[policy_id]
        superseded = superseded_targets_for(policy_id)[-1]
        assert superseded.official_10yr_billions is not None, policy_id
        assert label in CBO_SCORE_MAP, label

    # Every revised label now carries its live figure or embeds none at all.
    undeclared = set(_REVISED_LABELS) - set(_LABELS_QUOTING_A_SUPERSEDED_FIGURE)
    assert undeclared == set(_REVISED_LABELS)
    assert "tcja_rates_only" in undeclared  # its label embeds no figure


def test_h9s_five_labels_were_renamed_and_the_old_spellings_still_resolve():
    """The discharge, asserted rather than described.

    Each of H9's five labels now spells its live figure, the old spelling is
    gone from every map, and a share link carrying the old spelling still lands
    on the same stable id. The sixth of H9's revisions, `tcja_rates_only`,
    embeds no figure in its label and so had nothing to rename.
    """
    renamed = {
        "eliminate_estate_tax": (
            "\U0001f3e0 Eliminate Estate Tax ($350B)",
            "\U0001f3e0 Eliminate Estate Tax ($407B)",
        ),
        "eliminate_mortgage": (
            "\U0001f4cb Eliminate Mortgage Deduction (-$300B)",
            "\U0001f4cb Eliminate Mortgage Deduction (-$368B)",
        ),
        "repeal_ira_credits": (
            "\U0001f331 Repeal IRA Clean Energy Credits ($783B)",
            "\U0001f331 Repeal IRA Clean Energy Credits (-$851B)",
        ),
        "ss_donut_250k": (
            "\U0001f4b0 SS Donut Hole $250K (-$2.7T)",
            "\U0001f4b0 SS Donut Hole $250K (-$1.43T)",
        ),
        "trump_china_60": (
            "\U0001f3ed Trump 60% China Tariff (-$500B)",
            "\U0001f3ed Trump 60% China Tariff (-$650B)",
        ),
    }
    _assert_renamed(renamed)

    # `tcja_rates_only`'s label never carried a figure, so it is not here.
    assert _REVISED_LABELS["tcja_rates_only"] == "\U0001f3db\ufe0f TCJA Rates Only"


def test_the_social_security_cap_labels_moved_with_their_targets():
    """Lane REVIEW-SS-cap changed two figures and both labels in one commit."""
    _assert_renamed(
        {
            "ss_cap_90_pct": (
                "\U0001f4b0 SS Cap to 90% (CBO: -$800B)",
                "\U0001f4b0 SS Cap to 90% (CBO: -$728B)",
            ),
            "ss_eliminate_cap": (
                "\U0001f4b0 Eliminate SS Cap (-$3.2T)",
                "\U0001f4b0 Eliminate SS Cap (-$1.89T)",
            ),
        }
    )


def test_the_2017_law_label_moved_with_its_target():
    """Lane REVIEW-TCJA-scope changed two figures. One label embeds its figure."""
    _assert_renamed(
        {
            "tcja_full_extension": (
                "\U0001f3db\ufe0f TCJA Full Extension (CBO: $4.6T)",
                "\U0001f3db\ufe0f TCJA Full Extension (CBO: $3.42T)",
            ),
        }
    )
    assert "$" not in _REVISED_LABELS["tcja_no_salt_cap"]


def test_the_todays_law_labels_moved_and_the_old_spellings_still_resolve():
    """Lane REVIEW-todays-law renamed two proposals that carry a revised row."""
    _assert_renamed(
        {
            "biden_estate_reform": (
                "\U0001f3e0 Biden Estate Reform (-$450B)",
                "\U0001f3e0 Lower the Estate Exemption to $3.5M (-$430B)",
            ),
            "eliminate_salt": (
                "\U0001f4cb Eliminate SALT Deduction (-$1.62T)",
                "\U0001f4cb Eliminate SALT Deduction (-$207B)",
            ),
        }
    )


def _assert_renamed(renamed: dict[str, tuple[str, str]]) -> None:
    """The new label is live, and the old one is gone but still resolves."""
    for policy_id, (old, new) in sorted(renamed.items()):
        assert _REVISED_LABELS[policy_id] == new, policy_id
        assert old not in CBO_SCORE_MAP, old
        assert old not in PRESET_POLICIES, old
        assert old not in PRESET_ID_BY_LABEL, old
        assert old not in SCORE_ONLY_ID_BY_LABEL, old
        assert new in CBO_SCORE_MAP, new
        assert preset_id_for_token(old) == _STABLE_IDS_FOR_REVISED[policy_id], old
        assert preset_id_for_token(new) == _STABLE_IDS_FOR_REVISED[policy_id], new


def test_the_preset_ids_themselves_never_move():
    """The labels moved; the ids they resolve to must not. Share links, the
    Build checklist and every saved package address a preset by id, so a
    provenance pass that renamed an id would break links already in the wild.
    """
    for policy_id, label in sorted(_REVISED_LABELS.items()):
        assert PRESET_ID_BY_LABEL[label] == _STABLE_IDS_FOR_REVISED[policy_id], policy_id


def test_repeal_individual_amt_was_left_alone_with_the_search_recorded():
    """The third target this pass looked at, and the one it could not correct.

    The row prices a repeal on the law in which the 2017 exemptions lapsed after
    2025, and no one has published a score of that. The only published quantity
    that fits is TPC T25-0049's revenue column, which is the file the AMT
    module's derived path reads. Adopting it would manufacture a 0% row out of
    leakage, so the target stays and the search is written down instead. Tax
    Foundation's score of the repeal on today's law has its own row,
    ``amt_repeal_current_law``. This test pins the *absence* of a revision,
    because "we chose not to move it" and "we forgot" look identical in a diff.
    """
    assert not target_was_revised("repeal_individual_amt")
    source = source_for("repeal_individual_amt")
    assert source is not None
    assert "SEARCHED AGAIN 2026-09-02" in source.searched
    assert "T25-0049" in source.searched


def test_a_range_row_rejects_a_carried_figure_outside_its_bounds():
    """The containment check is the range row's version of "the ledger and the
    registry must agree", and it has to actually fail when they do not."""
    from fiscal_model.validation import target_revisions as tr

    live = live_target_for("pillar_two_adoption")
    outside = live.published_low_10yr_billions - 10.0
    entry = dataclasses.replace(
        next(
            e
            for e in cached_default_scorecard().entries
            if e.policy_id == "pillar_two_adoption"
        ),
        official_10yr_billions=outside,
    )
    problems = tr.target_revision_problems([entry])
    assert any("outside the published range" in p for p in problems)


def test_a_half_stated_range_is_rejected(monkeypatch):
    """One bound says nothing. A row that states a low without a high is a
    typo, not a range, and must not pass as one."""
    from fiscal_model.validation import target_revisions as tr

    broken = dataclasses.replace(
        live_target_for("pillar_two_adoption"), published_high_10yr_billions=None
    )
    monkeypatch.setattr(
        tr,
        "CALIBRATED_TARGETS",
        tuple(
            broken if t.revision_id == broken.revision_id else t
            for t in CALIBRATED_TARGETS
        ),
    )
    problems = tr.target_revision_problems()
    assert any("needs both bounds" in p for p in problems)


def test_an_examined_target_that_stayed_says_why():
    """A "checked this and decided against" verdict has to be stated, not prose.

    Without the registry, a benchmark whose published figure disagrees with the
    carried one is indistinguishable from one nobody has opened, and the
    question gets re-opened every pass. The premium tax credits are the case: the
    published total is a projection of what they cost, and no document scores
    ending them on their own, so the target stayed where it was.
    """
    assert "repeal_ptc" in EXAMINED_NOT_REVISED
    reason = EXAMINED_NOT_REVISED["repeal_ptc"]
    assert "$1,142B" in reason
    assert "BASELINE PROJECTION" in reason
    # Examined-and-left is the opposite of revised, and the ledger says so.
    assert not target_was_revised("repeal_ptc")


def test_the_two_irs_rows_compare_net_with_net(scorecard):
    """Lane REVIEW-irs-funding. One target was revenue before the cost of the money,
    and the other was a figure no document prints. Both now come after the cost, as
    the calculator's score does.
    """
    assert "double_enforcement" not in EXAMINED_NOT_REVISED
    entries = {e.policy_id: e for e in scorecard.entries}
    for policy_id, net in (("ira_enforcement", 79.6 - 180.388), ("double_enforcement", 104.3 - 341.0)):
        live = live_target_for(policy_id)
        assert live.official_10yr_billions == pytest.approx(net, abs=0.05), policy_id
        entry = entries[policy_id]
        assert entry.target_is_published and not entry.calibrated_to_target, policy_id


def test_a_comparison_that_starts_as_a_range_reports_the_range(scorecard):
    """The scorecard used to read the ledger only for rows whose target had moved."""
    entry = next(e for e in scorecard.entries if e.policy_id == "irs_money_restored")
    assert (entry.published_range_low_billions, entry.published_range_high_billions) == (
        -200.0,
        -100.0,
    )
    assert entry.within_published_range
    assert entry.distance_to_published_range_billions == 0.0
    # It replaced nothing, so it is not a revision.
    assert entry.target_revision_id is None and entry.superseded_10yr_billions is None


@pytest.mark.parametrize(
    ("policy_id", "published", "document", "left_behind"),
    [
        ("ctc_extension", 692.8, "Options to Reform the Child Tax Credit", 600.0),
        ("steel_tariff_25", -123.9, "Tracking the Economic Impact", -60.0),
    ],
)
def test_two_rows_left_in_place_moved_when_a_score_of_the_policy_was_found(
    scorecard, policy_id, published, document, left_behind
):
    """Lane REVIEW-source-labels. Wave 4 left both because no document it had
    opened scored the policy. Neither module constant moved with the target."""
    assert policy_id not in EXAMINED_NOT_REVISED
    live = live_target_for(policy_id)
    assert live.official_10yr_billions == pytest.approx(published)
    assert document in live.source_document
    assert [t.official_10yr_billions for t in superseded_targets_for(policy_id)] == [left_behind]
    assert source_for(policy_id).published_10yr_billions == pytest.approx(published)
    entry = next(e for e in scorecard.entries if e.policy_id == policy_id)
    assert entry.official_10yr_billions == pytest.approx(published)
    assert entry.target_is_published and not entry.calibrated_to_target


def test_the_estate_row_moved_onto_the_bill_it_now_builds(scorecard):
    """Wave 4 left this target; lane REVIEW-todays-law moved it, and this is why.

    The module used to build one rate and one exemption against a ten-section
    bill. The row now builds the bill's exemption and all four of its rates, on
    the law and the years JCT scored, so the total JCT printed is the figure to
    measure it by. What JCT's total still counts and the module does not is on
    the source record.
    """
    assert "biden_estate_reform" not in EXAMINED_NOT_REVISED
    live = live_target_for("biden_estate_reform")
    assert live.official_10yr_billions == pytest.approx(-429.6)
    source = source_for("biden_estate_reform")
    assert source is not None
    assert source.published_10yr_billions == pytest.approx(-429.6)
    assert "valuation discounts" in source.scope_differs
    entry = next(e for e in scorecard.entries if e.policy_id == "biden_estate_reform")
    assert not entry.calibrated_to_target


def test_examined_and_revised_are_mutually_exclusive(monkeypatch):
    """A target is either moved or left. Claiming both hides which happened."""
    from fiscal_model.validation import target_revisions as tr

    monkeypatch.setattr(
        tr,
        "EXAMINED_NOT_REVISED",
        {**EXAMINED_NOT_REVISED, "pillar_two_adoption": "contradiction"},
    )
    problems = tr.target_revision_problems()
    assert any("examined-and-left AND carries a ledger row" in p for p in problems)
