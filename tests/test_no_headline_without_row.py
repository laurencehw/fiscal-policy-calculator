"""No headline without a row — lane H6 of ``planning/HIGH_STAKES_ACCURACY.md``.

Three rules, enforced here rather than by review:

1. every preset carrying a ``CBO_SCORE_MAP`` ``official_score`` has a badge, and
   the badge names the tier its row sits in;
2. a preset with **no** scorecard row of any tier may not print a dollar figure
   in its label;
3. the confidence headline is keyed to the tier, not to ``CBO_SCORE_MAP``
   membership — the defect that gave a fitted 0.0% and a 701% reconstruction the
   same "High confidence" badge (plan §1.3(d)).

Rule 2 fails on this lane's own branch by exactly four presets. The label edits
ship in H1's PR, because both lanes would otherwise edit ``app_data.py`` and
Wave A is file-disjoint (plan §4, "Conflict notes"); H6 owns the rule.
"""

from __future__ import annotations

import re

import pytest

from fiscal_model.app_data import CBO_SCORE_MAP, PRESET_POLICIES
from fiscal_model.edition import COMPARISON_EDITION, EDITIONS, on_edition
from fiscal_model.preset_ids import (
    CATALOG_PRESET_IDS,
    label_for_preset_id,
    preset_id_for_label,
)
from fiscal_model.ui.preset_validation import (
    HEADLINE_ROW_DIVERGENCE,
    HEADLINE_ROW_TOLERANCE_PCT,
    PRESET_ID_TO_SCORECARD_ID,
    TIER_LABELS,
    WITHDRAWN_LABEL,
    badge_tier,
    get_validation_badge,
    presets_without_a_row,
    reset_scorecard_cache,
)

#: A *score* figure in a label: a parenthesised dollar amount, optionally
#: prefixed by an estimator ("(CBO: $4.6T)", "(-$450B)", "($400B)"). A dollar
#: amount that is a policy *parameter* — "SS Donut Hole $250K", "Carbon Tax
#: \\$25/ton" — is not one, which is why the pattern is anchored on the bracket.
_SCORE_FIGURE_RE = re.compile(
    r"\(\s*(?:[A-Za-z][A-Za-z/. ]*:\s*)?[-−+]?\s*\\?\$\s*[\d,.]+\s*[TBM]?\b"
)


@pytest.fixture(autouse=True)
def _clear_cache():
    reset_scorecard_cache()
    yield
    reset_scorecard_cache()


def _catalog_ids() -> tuple[str, ...]:
    return CATALOG_PRESET_IDS


def _presets_with_an_official_score() -> set[str]:
    ids = set()
    for label, entry in CBO_SCORE_MAP.items():
        if label not in PRESET_POLICIES:
            continue  # a score-only Build option, with no preset to badge
        if entry.get("official_score") is None:
            continue
        ids.add(preset_id_for_label(label))
    return ids


# ---------------------------------------------------------------------------
# Rule 1 — every official figure has a row behind it, and the badge says which
# ---------------------------------------------------------------------------


def test_every_preset_with_an_official_score_has_a_badge():
    """The rule, in the direction that matters: a figure on screen with nothing
    checking it."""
    missing = sorted(_presets_with_an_official_score() - set(PRESET_ID_TO_SCORECARD_ID))
    assert not missing, (
        "these presets print a CBO_SCORE_MAP official_score with no scorecard "
        f"row behind it: {missing}"
    )


def test_no_badge_without_an_official_score():
    """And the other direction, so the map cannot drift into a wishlist."""
    extra = sorted(set(PRESET_ID_TO_SCORECARD_ID) - _presets_with_an_official_score())
    assert not extra, (
        f"badged presets with no CBO_SCORE_MAP official_score: {extra}"
    )


def test_the_two_sets_are_the_same_58_presets():
    """Pinned as a count as well as a set, so a preset added without either half
    is a failure rather than a silent shrink on both sides.

    44 until lane R2, which retired the Warren surtax's and the Medicare
    surcharge's Tier 1 rows for want of a published target and removed both
    ``CBO_SCORE_MAP`` official scores with them. Both presets still ship and
    still score; they show the model's own estimate with no official
    comparison, which is the normal case for most of the catalog. The catalog
    count is unchanged at 52, which is the point of pinning all three: the
    presets did not go anywhere, only the claims about them did. Bet 3 took
    the catalog to 53 with a preset that has no published score. Lane BL1
    added the four temporary deductions, each with a CBO figure and a row.
    Lane BL2 added four Social Security options, two with a CBO figure and a row.
    Lane REVIEW-tariffs-in-force added five tariff pages, each with a published
    figure and a row: 48 of 61 became 53 of 66. Lane REVIEW-congress-surtax added
    the Millionaires Surtax Act, with the Budget Lab's figure and a row: 54 of 67.
    Lane REVIEW-congress-exemption added the two parts of the Working Americans' Tax
    Cut Act, each with Tax Foundation's figure and a row: 56 of 69. Lane
    REVIEW-congress-child-credit added the American Family Act, with the Tax Policy
    Center's figure and a row: 57 of 70. Lane REVIEW-congress-keep-your-pay added the
    Keep Your Pay Act, with Tax Foundation's figure and a row: 58 of 71. Lane
    REVIEW-congress-bonus-depreciation added a page without a published score, whose
    method is checked on the 2025 law: 58 of 72. Lane REVIEW-congress-buyback-tax added
    the 4% tax on stock buybacks, with the Joint Committee's figure and a row: 59 of 73.
    Lane REVIEW-end-two-deductions gave a page to ending the deductions for mortgage
    interest and for state and local taxes, each with Tax Foundation's figure: 61 of 75.
    Lane REVIEW-clean-energy-left added two pages on the clean-energy credits that are left,
    one of them with Tax Foundation's figure and a row: 62 of 77.
    """
    assert len(_presets_with_an_official_score()) == 62
    assert len(PRESET_ID_TO_SCORECARD_ID) == 62
    assert len(_catalog_ids()) == 77


def test_every_badge_names_its_tier():
    for preset_id in PRESET_ID_TO_SCORECARD_ID:
        badge = get_validation_badge(preset_id)
        assert badge is not None, preset_id
        assert badge["tier"] in {"fitted", "reconstruction", "out_of_sample"}, preset_id
        if preset_id in {"drug-negotiation-expand", "drug-reference-pricing"}:
            assert badge["tier_label"] == WITHDRAWN_LABEL
        else:
            assert badge["tier_label"] == TIER_LABELS[badge["tier"]], preset_id
        assert badge["caption"], preset_id


def test_the_tier_composition_is_what_the_lane_registered():
    """4 fitted / 57 unfitted reconstructions / 1 out-of-sample. If this moves,
    a benchmark changed tier and the docs quoting it are stale.

    H6 registered 20 / 21 / 3; H9's provenance pass then moved five fitted
    targets onto their documents (``ss_donut_250k``, ``tcja_rates_only``,
    ``eliminate_estate_tax``, ``repeal_ira_credits``, ``eliminate_mortgage``),
    so a constant fitted to the superseded figure reports as a reconstruction.
    H7 then moved a sixth on PR #119's *other* rule: ``cap_charitable``'s
    annual reproduced -$200.0B only through an unsourced 0.40 behavioural
    magnitude, and a constant fitted through an unsourced magnitude the lane
    then sourced is not a calibration to that target either.

    Lane R2 then took out-of-sample 3 -> 1 by retiring two of the three badged
    Tier 1 rows (the Warren surtax and the Medicare surcharge, neither target
    traceable to any publication). The survivor is ``biden_high_income_tax``,
    whose target is a printed Green Book row. **A single out-of-sample badge is
    thin** and the count is pinned here so that reads as a finding rather than
    as a coincidence: R3 is the lane that widens the battery and should widen
    this alongside it.

    The corporate credit-factor lane then moved a seventh, ``corporate-28pct``
    / ``biden_corporate_28``, on the same H7 rule: ``$1,900B`` is fitted so
    *reported* hits the target, and the scorecard / app score *derived*.

    Lane BL1 added the four temporary deductions as reconstructions,
    and lane BL2 two Social Security options.

    Lane REVIEW-SS-cap took the constants off ``ss-cap-90pct`` and
    ``ss-cap-eliminate``. Both are priced from the pay above the maximum now, so
    both moved from fitted to reconstruction: 14 / 33 became 12 / 35.

    Lane REVIEW-TCJA-scope put the amounts CBO and JCT published into the 2017
    law's extension, so ``tcja-rates-only`` repeats its target and came back to
    fitted: 12 / 35 became 13 / 34.

    Lane REVIEW-todays-law scored the 2021 child credit, the $3.5M estate
    exemption and the AMT repeal with no fitted constant, against figures none of
    them was tuned to: 13 / 34 became 10 / 37.

    Lane REVIEW-typed-in-pages did the same for the employer health limit and
    the tax on gains at death, and the $50 carbon tax's target moved to a
    published figure its price constant was not set to: 10 / 37 became 7 / 40.

    Lane REVIEW-source-labels moved the child credit extension onto a published
    score, and its yearly amount had been set to the figure it replaced:
    7 / 40 became 6 / 41.

    Lane REVIEW-older-figures stopped treating a moved target as a reason to call
    a row a test. Five pages went back to the rows whose amount was set from an
    existing figure: the premium-credit extension, the $50 carbon tax, the
    clean-energy repeal, the charitable limit and the international package.
    6 / 41 became 11 / 36.

    Lane REVIEW-tariffs-in-force added five pages on today's tariffs, each compared
    with an estimate it was not set to: 11 / 36 became 11 / 41. Lane
    REVIEW-congress-surtax added one more: 11 / 42. Lane REVIEW-congress-exemption
    added two: 11 / 44. Lane REVIEW-congress-child-credit added one: 11 / 45, and
    lane REVIEW-congress-keep-your-pay one more: 11 / 46. Lane REVIEW-congress-buyback-tax
    added the tax on stock buybacks: 11 / 47. Lane REVIEW-law-of-2017-from-returns
    works out the four pages on the 2017 law, which had repeated published amounts:
    7 / 51. Lane REVIEW-end-two-deductions added two pages: 7 / 53. Lane REVIEW-carbon-tax
    works the $50 carbon tax out from emissions: 6 / 54. Lane REVIEW-gift-limit works the
    limit on gifts to charity out on tax returns: 5 / 55. Lane
    REVIEW-clean-energy-credits works ending the clean-energy credits out from what the
    Treasury says each of them costs: 4 / 56. Lane REVIEW-clean-energy-left added a page:
    4 / 57. Lane REVIEW-last-typed-amounts works ending the company minimum tax out from
    what companies reported for 2023: 3 / 58.
    """
    counts: dict[str, int] = {}
    for preset_id in PRESET_ID_TO_SCORECARD_ID:
        tier = get_validation_badge(preset_id)["tier"]
        counts[tier] = counts.get(tier, 0) + 1
    assert counts == {"fitted": 3, "reconstruction": 58, "out_of_sample": 1}


def test_the_three_tiers_are_never_collapsed_into_one_claim():
    """CLAUDE.md: never one "validated within X%" number across the tiers."""
    assert len({TIER_LABELS[t] for t in TIER_LABELS}) == len(TIER_LABELS)
    for preset_id in PRESET_ID_TO_SCORECARD_ID:
        caption = get_validation_badge(preset_id)["caption"].lower()
        assert "validated within" not in caption, preset_id
        if badge_tier(preset_id) == "fitted":
            # A fitted row's rating is arithmetic; it may not be sold as a test.
            assert "excellent" not in caption, preset_id
            assert (
                "not an independent test" in caption
                or "is not a test of the calculator" in caption
            ), preset_id


# ---------------------------------------------------------------------------
# Rule 2 — no dollar figure in the label of a preset with no row
# ---------------------------------------------------------------------------


def test_a_preset_with_no_row_may_not_print_a_dollar_figure():
    """Expected to fail on this branch by exactly four presets, and to pass once
    H1 strikes those figures (plan §1.4, §3 H6 rule 2)."""
    offenders = []
    for preset_id in presets_without_a_row():
        label = label_for_preset_id(preset_id)
        match = _SCORE_FIGURE_RE.search(label)
        if match:
            offenders.append((preset_id, match.group(0)))
    assert not offenders, (
        "these presets have no scorecard row of any tier and still print a "
        f"dollar figure in their label: {offenders}"
    )


def test_the_no_row_set_is_the_ten_the_lanes_enumerated():
    """Eight after H6; ten after lane R2 retired two Tier 1 rows whose targets
    are in no publication. Both new members keep their preset and lose only the
    comparison, and neither prints a dollar figure in its label, which is what
    the rule above actually forbids."""
    assert set(presets_without_a_row()) == {
        "millionaire-surtax-5pp",
        "middle-class-rate-cut-2pp",
        "across-the-board-rate-cut-5pp",
        "top-rate-45",
        "irs-enforcement-high-income",
        "drug-reform-comprehensive",
        "carbon-tax-25",
        "ira-clean-energy-extend",
        # Lane REVIEW-clean-energy-left: no published score of ending all that is left was found.
        "clean-energy-credits-end",
        # Lane R2: TPC prices no 3pp AGI surtax and Treasury's surcharge is
        # 1.2pp, so neither carried a traceable official score.
        "ultra-millionaire-surtax-3pp",
        "medicare-surcharge-2pp",
        # Bet 3: keeping the $40K SALT cap after 2029. No published score is
        # on file, and its label carries the policy's cap, not a score.
        "salt-cap-40k-permanent",
        # Lane BL2: OCACT prices both in percent of payroll and no scorekeeper
        # prints a ten-year dollar figure for either.
        "ss-payroll-rate-13-4",
        "ss-retirement-age-68",
        # An end to the write-off of new equipment. Two organizations scored the 2025
        # law that brought it back, and that is the check on its method.
        "bonus-depreciation-repeal",
    }


def test_the_score_figure_pattern_reads_a_score_and_not_a_parameter():
    """The rule bans a *score* in a label, not a dollar amount: "SS Donut Hole
    $250K" is the policy's own threshold and must survive."""
    assert _SCORE_FIGURE_RE.search("💰 SS Donut Hole $250K") is None
    assert _SCORE_FIGURE_RE.search("🌱 Carbon Tax \\$25/ton") is None
    assert _SCORE_FIGURE_RE.search("Top Rate to 45%") is None
    assert _SCORE_FIGURE_RE.search("🏛️ TCJA Full Extension (CBO: $4.6T)")
    assert _SCORE_FIGURE_RE.search("🏠 Lower the Estate Exemption to $3.5M (-$430B)")
    assert _SCORE_FIGURE_RE.search("🌱 Extend IRA Credits Beyond 2032 ($400B)")


# ---------------------------------------------------------------------------
# The badge has to be about the number on the screen
# ---------------------------------------------------------------------------


def test_the_row_behind_a_badge_scores_the_headline():
    """A badge asserts something about the figure the app prints, so the row
    behind it has to score the object the preset builds.

    The ones more than ``HEADLINE_ROW_TOLERANCE_PCT`` apart are declared in
    ``HEADLINE_ROW_DIVERGENCE`` with their cause; an undeclared one fails here.
    The rows stay on the projection the comparisons were made on, so each preset
    is built and scored on that one, whichever the site is on.
    """
    from fiscal_model.composer.composer import _build_preset_policy, _scorer_for

    first_year = EDITIONS[COMPARISON_EDITION].first_year
    undeclared: list[tuple[str, float]] = []
    measured: dict[str, float] = {}
    for preset_id in PRESET_ID_TO_SCORECARD_ID:
        label = label_for_preset_id(preset_id)
        with on_edition(COMPARISON_EDITION):
            policy, use_real_data = _build_preset_policy(
                label, PRESET_POLICIES[label], start_year=first_year
            )
            result = _scorer_for(policy, use_real_data).score_policy(policy, dynamic=False)
        app_total = sum(float(v) for v in result.final_deficit_effect)
        row_total = get_validation_badge(preset_id)["model"]
        gap = abs(app_total - row_total) / abs(row_total) * 100.0 if row_total else 0.0
        measured[preset_id] = gap
        if gap > HEADLINE_ROW_TOLERANCE_PCT and preset_id not in HEADLINE_ROW_DIVERGENCE:
            undeclared.append((preset_id, round(gap, 1)))

    assert not undeclared, (
        "the scorecard row behind these badges does not score the number the "
        f"app prints, and the divergence is not declared: {undeclared}"
    )

    # The structural divergences are permanent until the validation window or a
    # runner moves, so the registry cannot rot into a blanket exemption. The
    # ``base_rule`` entries are deliberately not asserted: they close when H1
    # lands its shared base default, and the entry should be deleted then.
    for preset_id, (kind, _note) in HEADLINE_ROW_DIVERGENCE.items():
        assert preset_id in PRESET_ID_TO_SCORECARD_ID, preset_id
        assert kind in {"base_rule", "runner_shape", "baseline"}, preset_id
        if kind in {"runner_shape", "baseline"}:
            assert measured[preset_id] > HEADLINE_ROW_TOLERANCE_PCT, (
                f"{preset_id} no longer diverges — delete its "
                "HEADLINE_ROW_DIVERGENCE entry"
            )


# ---------------------------------------------------------------------------
# Rule 3 — the confidence headline is keyed to the tier
# ---------------------------------------------------------------------------


class _Policy:
    taxable_income_elasticity = 0.25

    def __init__(self, name: str) -> None:
        self.name = name


class _Result:
    # The old implementation preferred this field over everything else, which is
    # how a fitted 0.0% became "High confidence".
    error_pct = 0.0


def _context(preset_id: str) -> str:
    from fiscal_model.ui.controller_utils import get_confidence_context

    return get_confidence_context(None, _Policy(label_for_preset_id(preset_id)), _Result())


def test_confidence_is_keyed_to_the_tier_not_to_score_map_membership():
    # Cap elimination until lane REVIEW-SS-cap took its constant away, the estate
    # exemption until lane REVIEW-law-of-2017-from-returns worked it out, and the company
    # minimum tax until lane REVIEW-last-typed-amounts did.
    fitted = _context("international-package")
    reconstruction = _context("stock-buyback-tax-4pct")
    # Lane R2 retired medicare-surcharge-2pp's row, so the out-of-sample
    # exemplar is now the one Tier 1 preset whose target is a printed document
    # row -- Treasury's FY2025 Green Book line for the 39.6% top rate.
    out_of_sample = _context("top-rate-39-6")
    no_row = _context("across-the-board-rate-cut-5pp")
    # Fitted when H6 wrote this test; H9 moved its target onto CBO Option 62
    # alternative 2 (a reconstruction 89.2% off), lane B3 priced it from SSA's wage
    # distribution (17.1% off), REVIEW_payroll_offset.md worked out what the tax costs in
    # other taxes, REVIEW_payroll_arrival.md when it is paid,
    # REVIEW_pay_above_maximum.md took the pay from CBO's projection, and
    # REVIEW_income_mix.md gave the people who pay it the IRS's mix of incomes.
    revised_out = _context("ss-donut-250k")

    assert "**Tuned to match.**" in fitted
    assert "is not a test of the calculator" in fitted
    assert "**Real-policy check.**" in reconstruction
    assert "115.6%" in reconstruction
    assert "**Real-policy check.**" in revised_out
    assert " 8.8%" in revised_out
    assert "**Option check.**" in out_of_sample
    assert "**No published benchmark.**" in no_row

    # All four are distinct headlines, and none of them is the old one.
    headlines = {
        text.split("\n")[1] for text in (fitted, reconstruction, out_of_sample, no_row)
    }
    assert len(headlines) == 4
    for text in (fitted, reconstruction, out_of_sample, no_row):
        assert "High confidence" not in text


def test_confidence_no_longer_quotes_a_single_out_of_sample_number():
    """The old text promised "mean out-of-sample error on such policies is ~8%".
    The option checks come in eight kinds of policy with a gap of their own, and one
    number would stand for none of them."""
    for preset_id in ("ss-donut-250k", "across-the-board-rate-cut-5pp"):
        assert "~8%" not in _context(preset_id)
        assert "\\~8%" not in _context(preset_id)


def _comparison_line(preset_id: str) -> str:
    for line in _context(preset_id).splitlines():
        if line.startswith("- **Comparison:**"):
            return line
    raise AssertionError(f"no line on the comparison for {preset_id}")


def test_the_unvalidated_fallback_carries_no_hard_coded_error_figure():
    """It used to read "spans 1.5% to 49.8% across 26 cases" — three numbers
    that go stale the moment the battery moves, and two of them the kind of
    collapsed claim the tiers exist to prevent. A percentage here is the defect,
    whatever its value."""
    line = _comparison_line("across-the-board-rate-cut-5pp")
    assert not re.search(r"\d+(\.\d+)?\s*%", line), line
    assert "1.5%" not in line and "49.8%" not in line


def test_the_number_of_option_checks_is_derived_and_not_typed():
    """The one number it does carry is how many there are, read from the
    generated artifact, so a lane that registers a case moves this text too."""
    from fiscal_model.ui.validation_headline import pinned_out_of_sample_entries

    count = pinned_out_of_sample_entries()
    assert isinstance(count, int) and count > 0
    assert f"the {count} option checks" in _comparison_line("across-the-board-rate-cut-5pp")


def test_the_pinned_tier_size_is_the_scorecard_tier_size():
    """And the artifact is not typed either: it is the count of ``Generic``
    scorecard rows, which is what ``cold_holdout.py`` reports as Tier 1."""
    from fiscal_model.ui.validation_headline import (
        GENERIC_CATEGORY,
        pinned_out_of_sample_entries,
    )
    from fiscal_model.validation import cached_default_scorecard

    live = sum(
        1
        for e in cached_default_scorecard().entries
        if e.category == GENERIC_CATEGORY
    )
    assert pinned_out_of_sample_entries() == live


def test_the_fallback_survives_a_missing_artifact(monkeypatch):
    """A missing count is left out, and "0 option checks" is never printed: the
    sentence has to stay true when the file cannot be read."""
    from fiscal_model.ui import validation_headline as vh

    monkeypatch.setattr(vh, "pinned_out_of_sample_entries", lambda: None)
    line = _comparison_line("across-the-board-rate-cut-5pp")
    assert "how far off the option checks are" in line
    assert not re.search(r"\d", line), line


def test_confidence_survives_an_unknown_policy_name():
    from fiscal_model.ui.controller_utils import get_confidence_context

    text = get_confidence_context(None, _Policy("Some custom thing"), _Result())
    assert "**No published benchmark.**" in text
    assert "Elasticity (ETI)" in text
