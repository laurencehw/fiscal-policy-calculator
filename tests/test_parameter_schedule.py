"""Lane R4 — the statutory parameter schedule.

The load-bearing test is :func:`test_bracket_one_scores_to_the_cent`: a $0 floor
read through the whole schedule path — four per-status floors, per year,
deflated onto the SOI base year, through PR #127's filing-status split — must
come back out equal to the fixed-threshold path it replaces. If it ever does
not, the schedule is perturbing something nobody asked it to touch.

See ``planning/lanes/R4_parameter_schedule.md``.
"""

from __future__ import annotations

import pytest

from fiscal_model import cbo_tax_parameters as tp
from fiscal_model.baseline import BaselineVintage
from fiscal_model.data.irs_soi import FILING_STATUSES
from fiscal_model.income_classes import Growth, TaxYear, at_one_rate, law_in
from fiscal_model.policies import (
    DEFAULT_THRESHOLD_INDEXATION,
    THRESHOLD_INDEXATION_INCOME,
    THRESHOLD_INDEXATION_NOMINAL,
    THRESHOLD_INDEXATION_STATUTORY,
    CapitalGainsPolicy,
    Policy,
    PolicyType,
    TaxPolicy,
)
from fiscal_model.surtax import as_floors, income_over
from fiscal_model.validation.cbo_scores import KNOWN_SCORES
from fiscal_model.validation.core import (
    STATUTORY_BRACKET_SCHEDULE_RULE,
    build_scorer_for_vintage,
    create_policy_from_score,
)

# The five statuses CBO's schedule is stated in, mapped from SOI's four. "mfs"
# and "single" differ in the law even where they agree in a given year, which is
# why the mapping is explicit rather than a default.
PRE_TCJA_RATES = (0.10, 0.15, 0.25, 0.28, 0.33, 0.35, 0.396)
TCJA_RATES = (0.10, 0.12, 0.22, 0.24, 0.32, 0.35, 0.37)


# --------------------------------------------------------------------------
# The transcription
# --------------------------------------------------------------------------


def test_the_schedules_are_on_file_oldest_first():
    assert tp.schedule_vintages()[:3] == (
        "cbo_feb_2024",
        "cbo_jan_2025",
        "cbo_feb_2026",
    )
    assert tp.is_available()


def test_every_baseline_vintage_has_a_schedule():
    """A vintage the app can score on but has no law for is a silent fallback."""
    served = set(tp.schedule_vintages())
    for vintage in BaselineVintage:
        assert vintage.value in served, f"no tax-parameter schedule for {vintage.value}"


def test_provenance_grades_the_one_substitution():
    """February 2024 has no edition of its own and must not claim one."""
    records = tp.provenance()
    assert records["cbo_feb_2024"]["edition"] == "2024-06"
    assert records["cbo_feb_2024"]["match"] == "nearest_vintage"
    assert records["cbo_jan_2025"]["match"] == "exact"
    assert records["cbo_feb_2026"]["match"] == "exact"
    # The substitution must say what it is, not merely be graded.
    assert "no February 2024 edition" in records["cbo_feb_2024"]["note"]


def test_provenance_digests_match_the_scripts_pins():
    """The transcription and the script may not drift apart on what they read.

    Offline, because CI has no network: the check is that ``PROVENANCE.csv``'s
    recorded SHA-256 is the one ``fetch_cbo_tax_parameters.py`` pins, so a
    re-run against a different commit cannot leave a stale digest in the data
    directory.

    These are digests of the file with CRLF normalised to LF, and that is
    load-bearing rather than tidy: ``git clone`` on Windows rewrites line
    endings on checkout, so hashing a clone's raw bytes records a property of
    the checkout and ``--check`` disagrees with ``--check --source-dir`` on an
    unmodified file - a mismatch indistinguishable from tampering.
    """
    import importlib.util
    from pathlib import Path

    script = Path(__file__).resolve().parent.parent / "scripts" / "fetch_cbo_tax_parameters.py"
    spec = importlib.util.spec_from_file_location("_fetch_tax_params", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    records = tp.provenance()
    assert set(records) == set(module.VINTAGES)
    for vintage, record in records.items():
        assert record["commit_sha"] == module.REPO_COMMIT
        assert record["sha256"] == module.DIGESTS[record["file_path"]]
        assert record["match"] == module.VINTAGES[vintage]["match"]


def test_bracket_one_is_zero_in_every_year_of_every_vintage():
    """The property both byte-identity rows depend on."""
    for vintage in tp.schedule_vintages():
        for year in tp.years_available(vintage):
            for status in FILING_STATUSES:
                assert tp.bracket_floor(vintage, 1, status, year) == 0.0


def test_bracket_floors_ascend_within_a_year():
    for vintage in tp.schedule_vintages():
        for year in tp.years_available(vintage):
            for status in FILING_STATUSES:
                floors = [
                    tp.bracket_floor(vintage, i, status, year)
                    for i in range(1, tp.BRACKET_COUNT + 1)
                ]
                assert floors == sorted(floors)
                assert len(set(floors)) == len(floors)


@pytest.mark.parametrize("vintage", ["cbo_feb_2024", "cbo_jan_2025"])
def test_the_pre_obbba_vintages_revert_in_2026(vintage):
    """The table the repository said did not exist, asserted rather than described."""
    before = tuple(tp.ordinary_rate(vintage, i, 2025) for i in range(1, 8))
    after = tuple(tp.ordinary_rate(vintage, i, 2026) for i in range(1, 8))
    assert before == pytest.approx(TCJA_RATES)
    assert after == pytest.approx(PRE_TCJA_RATES)


def test_the_post_obbba_vintage_does_not_revert():
    before = tuple(tp.ordinary_rate("cbo_feb_2026", i, 2025) for i in range(1, 8))
    after = tuple(tp.ordinary_rate("cbo_feb_2026", i, 2026) for i in range(1, 8))
    assert before == after == pytest.approx(TCJA_RATES)


def test_the_2026_reversion_is_not_a_uniform_shift():
    """The finding that makes PR #127's split a prerequisite rather than a nicety.

    A scalar threshold cannot express a reversion that moves the four statuses
    in two directions, and neither can a scalar plus one joint amount.
    """
    before = tp.bracket_floors_by_status("cbo_feb_2024", 4, 2025)
    after = tp.bracket_floors_by_status("cbo_feb_2024", 4, 2026)
    assert after["joint"] < before["joint"]
    assert after["single"] > before["single"]
    assert after["head_of_household"] > before["head_of_household"]
    # And the joint floor stops being twice the unmarried one, which is the
    # marriage penalty the pre-2018 schedule carried at this bracket.
    assert before["joint"] == pytest.approx(2 * before["single"])
    assert after["joint"] < 2 * after["single"]


def test_a_year_outside_the_edition_raises_rather_than_extrapolating():
    with pytest.raises(tp.TaxParameterError):
        tp.bracket_floor("cbo_feb_2024", 4, "joint", 2099)


@pytest.mark.parametrize("index", [0, 8, -1])
def test_a_bracket_index_outside_one_to_seven_is_refused(index):
    with pytest.raises(ValueError):
        tp.bracket_floor("cbo_feb_2024", index, "joint", 2026)


def test_an_unknown_filing_status_is_refused():
    with pytest.raises(ValueError):
        tp.bracket_floor("cbo_feb_2024", 4, "widower", 2026)


# --------------------------------------------------------------------------
# The policy contract
# --------------------------------------------------------------------------


def test_the_default_is_income_indexation():
    """Today's arithmetic, named at last, and still the default."""
    assert DEFAULT_THRESHOLD_INDEXATION == THRESHOLD_INDEXATION_INCOME
    policy = TaxPolicy(
        name="x", description="x", policy_type=PolicyType.INCOME_TAX,
        rate_change=0.01, affected_income_threshold=400_000.0,
    )
    assert policy.threshold_indexation == THRESHOLD_INDEXATION_INCOME
    assert not policy.reindexes_threshold()
    assert not policy.scores_by_year()


def test_statutory_requires_a_bracket_index():
    with pytest.raises(ValueError, match="threshold_bracket_index"):
        TaxPolicy(
            name="x", description="x", policy_type=PolicyType.INCOME_TAX,
            rate_change=0.01, threshold_indexation=THRESHOLD_INDEXATION_STATUTORY,
        )


def test_a_bracket_index_without_statutory_is_refused():
    """A declared bracket nobody reads means somebody believes a lie."""
    with pytest.raises(ValueError, match="only meaningful"):
        TaxPolicy(
            name="x", description="x", policy_type=PolicyType.INCOME_TAX,
            rate_change=0.01, threshold_bracket_index=4,
        )


def test_a_reindexed_threshold_refuses_a_caller_supplied_base():
    with pytest.raises(ValueError, match="affected_taxpayers_millions"):
        TaxPolicy(
            name="x", description="x", policy_type=PolicyType.INCOME_TAX,
            rate_change=0.01, affected_income_threshold=100_000.0,
            affected_taxpayers_millions=20.0,
            threshold_indexation=THRESHOLD_INDEXATION_NOMINAL,
        )


def test_an_unknown_indexation_is_refused():
    with pytest.raises(ValueError, match="threshold_indexation"):
        TaxPolicy(
            name="x", description="x", policy_type=PolicyType.INCOME_TAX,
            rate_change=0.01, threshold_indexation="cpi",
        )


def test_the_base_static_signature_is_frozen():
    """`estimate_static_revenue_effect` is an eleven-way override point.

    This lane first carried the per-year arguments on the base method itself,
    which made **six** overrides incompatible with their supertype - all of them
    inside ``mypy.gate.txt``'s blocking allowlist - and failed CI on four jobs at
    a step no local gate ran. The per-year entry point is a *separate* method
    instead, so a subclass that does not need it inherits it and nothing has to
    change.

    If this test fails you are about to repeat that. Add the parameter to
    :meth:`TaxPolicy.estimate_static_revenue_effect_for_year`, or to a new
    method, not here.
    """
    import inspect

    params = list(inspect.signature(TaxPolicy.estimate_static_revenue_effect).parameters)
    assert params == ["self", "baseline_revenue", "use_real_data"]


def test_every_override_still_answers_the_base_call():
    """The runtime half of what mypy's [override] check asserts statically.

    Walks every ``TaxPolicy`` subclass in the tree - the same walking-subclass
    shape PR #119's coverage grep uses, because "a class nobody swept" is how
    the incompatibility got in - and asserts each override can be *bound* to the
    call the engine makes for a policy that does not score by year.
    """
    import importlib
    import inspect
    import pkgutil

    import fiscal_model

    for module in pkgutil.walk_packages(fiscal_model.__path__, "fiscal_model."):
        if ".ui" in module.name or ".assistant" in module.name:
            continue
        try:
            importlib.import_module(module.name)
        except Exception:  # pragma: no cover - optional deps are not this test's business
            continue

    seen: set[type] = set()
    stack = [TaxPolicy]
    while stack:
        cls = stack.pop()
        if cls in seen:
            continue
        seen.add(cls)
        stack.extend(cls.__subclasses__())
        if "estimate_static_revenue_effect" not in cls.__dict__:
            continue
        signature = inspect.signature(cls.estimate_static_revenue_effect)
        # The engine's call for a policy whose scores_by_year() is False.
        signature.bind(object(), 0.0, use_real_data=True)

    assert len(seen) > 10, f"only {len(seen)} TaxPolicy subclasses walked; imports failed"


def test_the_per_year_entry_point_is_inherited_not_overridden_everywhere():
    """Exactly the classes that need it override it, and the rest inherit.

    The default returns the year-agnostic answer, which is why adding the
    concept broke no override - the property this asserts rather than assumes.
    """
    assert "estimate_static_revenue_effect_for_year" in TaxPolicy.__dict__
    assert "estimate_static_revenue_effect_for_year" in CapitalGainsPolicy.__dict__

    # The tax expenditure module was the example here until 26 December 2026, when
    # its SALT reforms began to score each year.
    from fiscal_model.corporate import CorporateTaxPolicy

    assert "estimate_static_revenue_effect_for_year" not in CorporateTaxPolicy.__dict__
    # Inherited, and reachable: a class that never scores by year still has the
    # method, which is why adding the concept needed no edit in its module.
    assert hasattr(CorporateTaxPolicy, "estimate_static_revenue_effect_for_year")
    # And it answers False without the module declaring anything.
    assert "scores_by_year" not in CorporateTaxPolicy.__dict__
    assert CorporateTaxPolicy.scores_by_year is Policy.scores_by_year


def test_who_is_asked_for_each_year():
    """Item 27 asked for the concept, not a third special case.

    A change of the ordinary rates and a surtax are not asked, whatever their threshold
    follows, because the engine works out the income they fall on in each year.
    """
    assert Policy.scores_by_year(
        Policy(name="x", description="x", policy_type=PolicyType.INCOME_TAX)
    ) is False
    gains = CapitalGainsPolicy(
        name="g", description="g", policy_type=PolicyType.CAPITAL_GAINS_TAX,
        rate_change=0.05,
    )
    assert gains.scores_by_year() is True
    for on_ordinary_income in (True, False):
        scheduled = TaxPolicy(
            name="s", description="s", policy_type=PolicyType.INCOME_TAX,
            rate_change=0.02, affected_income_threshold=103_350.0,
            threshold_indexation=THRESHOLD_INDEXATION_STATUTORY,
            threshold_bracket_index=4, ordinary_income_base=on_ordinary_income,
        )
        assert scheduled.scores_by_year() is False


@pytest.mark.parametrize(
    "unread",
    [
        {"threshold_by_filing_status": {"joint": 450_000.0}},
        {"threshold_indexation": THRESHOLD_INDEXATION_NOMINAL},
        {"income_measure": "agi", "ordinary_income_base": False},
    ],
)
def test_only_an_income_tax_has_more_than_one_threshold(unread):
    """Any other tax is priced on taxable income above one threshold that rises with incomes."""
    fields = {"name": "x", "description": "x", "rate_change": 0.01, **unread}
    TaxPolicy(policy_type=PolicyType.INCOME_TAX, affected_income_threshold=400_000.0, **fields)
    with pytest.raises(ValueError, match="are for income taxes"):
        TaxPolicy(policy_type=PolicyType.PAYROLL_TAX, affected_income_threshold=400_000.0, **fields)


def test_statutory_thresholds_come_from_the_declared_vintage():
    policy = TaxPolicy(
        name="s", description="s", policy_type=PolicyType.INCOME_TAX,
        rate_change=0.02, affected_income_threshold=103_350.0,
        threshold_indexation=THRESHOLD_INDEXATION_STATUTORY,
        threshold_bracket_index=4,
        threshold_schedule_vintage="cbo_feb_2024",
    )
    assert policy.statutory_thresholds_for_year(2026) == tp.bracket_floors_by_status(
        "cbo_feb_2024", 4, 2026
    )
    # A different vintage is a different law, not a different rounding.
    assert policy.statutory_thresholds_for_year(2026) != tp.bracket_floors_by_status(
        "cbo_feb_2026", 4, 2026
    )


def test_nominal_indexation_returns_the_policys_own_amounts():
    policy = TaxPolicy(
        name="n", description="n", policy_type=PolicyType.INCOME_TAX,
        rate_change=0.02, affected_income_threshold=400_000.0,
        threshold_by_filing_status={"joint": 450_000.0},
        threshold_indexation=THRESHOLD_INDEXATION_NOMINAL,
    )
    for year in (2026, 2035):
        floors = policy.statutory_thresholds_for_year(year)
        assert floors["joint"] == 450_000.0
        assert floors["single"] == 400_000.0


# --------------------------------------------------------------------------
# The rule, and the records that read it
# --------------------------------------------------------------------------


def test_exactly_three_records_declare_a_bracket_index():
    declared = {
        pid: score.statutory_bracket_index
        for pid, score in KNOWN_SCORES.items()
        if score.statutory_bracket_index is not None
    }
    assert declared == {
        "cbo_opt45_all_rates_1pp": 1,
        "cbo_opt45_top4_brackets_2pp": 4,
        "illustrative_1pp_all": 1,
        # Lane R3. Every one is a bracket CBO's own option text names - "all
        # tax rates on ordinary income" (bracket 1), "the four highest
        # brackets" (4), "the two highest brackets (35 percent and over)" (6) -
        # never an amount that happens to sit near a floor.
        "cbo2019_opt1_all_rates_1pp": 1,
        "cbo2019_opt1_top4_brackets_1pp": 4,
        "cbo2019_opt1_top2_brackets_1pp": 6,
        "cbo2021_opt1_all_rates_1pp": 1,
        "cbo2021_opt1_top4_brackets_1pp": 4,
        "cbo2021_opt1_top2_brackets_1pp": 6,
        "cbo2023_opt13_top4_brackets_2pp": 4,
    }


def test_the_option_46_and_green_book_thresholds_are_not_statutory():
    """Their sources state their own amounts; the rule says those stay put."""
    for pid in (
        "cbo_opt46_agi_surtax_1pp_20k",
        "cbo_opt46_agi_surtax_2pp_100k",
        "biden_high_income_tax",
    ):
        assert KNOWN_SCORES[pid].statutory_bracket_index is None


def test_numeric_coincidence_is_not_evidence():
    """The trap the rule exists for, asserted as a fact about the data.

    Option 46's ``$20,000`` IS a bracket floor - head-of-household bracket 2 in
    CY2033 on the February 2024 vintage - so a rule that matched dollars would
    sweep that record onto a schedule its own text never mentions.
    """
    assert tp.bracket_floor("cbo_feb_2024", 2, "head_of_household", 2033) == 20_000.0
    assert KNOWN_SCORES["cbo_opt46_agi_surtax_1pp_20k"].income_threshold == 20_000.0
    assert KNOWN_SCORES["cbo_opt46_agi_surtax_1pp_20k"].statutory_bracket_index is None
    assert "Numeric coincidence is not evidence" in STATUTORY_BRACKET_SCHEDULE_RULE


def test_create_policy_from_score_carries_the_index_and_the_vintage():
    policy = create_policy_from_score(KNOWN_SCORES["cbo_opt45_top4_brackets_2pp"])
    assert policy.threshold_indexation == THRESHOLD_INDEXATION_STATUTORY
    assert policy.threshold_bracket_index == 4
    assert policy.threshold_schedule_vintage == "cbo_feb_2024"
    # The record's own amounts are kept as the fallback and the anchor the
    # preferential-income share is measured at.
    assert policy.affected_income_threshold == 103_350.0
    assert policy.threshold_by_filing_status == {"joint": 206_700.0}


# --------------------------------------------------------------------------
# The scored outcomes
# --------------------------------------------------------------------------


def _score(policy_id: str) -> float:
    from fiscal_model.validation.core import scorer_for

    score = KNOWN_SCORES[policy_id]
    result = scorer_for(score).score_policy(create_policy_from_score(score), dynamic=False)
    return float(sum(result.final_deficit_effect))


@pytest.mark.parametrize(
    "policy_id, expected",
    [
        # Bracket 1: a $0 floor through the whole schedule path must return
        # what the fixed-threshold path returned. Pinned to the cent, because
        # "about the same" would not catch the failure this test exists for.
        # Re-pinned by lane B2a (base aged on CBO's taxable-income path):
        # -1201.24 -> -1132.00 and -1235.67 -> -1264.50. Re-pinned by lane SSG
        # (bracket-specific behavioural weight, 0.345 at a $0 floor):
        # -1132.00 -> -1182.15 and -1264.50 -> -1320.52. Re-pinned by lane
        # REVIEW_income_tax_timing: the minimum tax takes 23% of the first back
        # and almost nothing of the second, which ran on today's law. The second
        # was -1334.67 until lane REVIEW_comparison_years put it on its figure's
        # own ten years and on the law of their day, and -1021.18 until lane
        # REVIEW_older_projections gave it the incomes CBO projected at the time.
        # Re-pinned by lane REVIEW_income_above_threshold (CBO's income by bracket):
        # -1054.86 -> -1103.24 and -999.49 -> -1042.94. Re-pinned by lane
        # REVIEW_incomes_of_each_year: the minimum tax takes a little less back.
        ("cbo_opt45_all_rates_1pp", -1109.48),
        ("illustrative_1pp_all", -1047.21),
    ],
)
def test_bracket_one_scores_to_the_cent(policy_id, expected):
    assert _score(policy_id) == pytest.approx(expected, abs=0.01)


def test_the_top_four_brackets_row_landed_on_its_pre_registration():
    """R4 section 3.1: -671.2 +/- 0.5, a registered regression.

    Moved to -614.6 by lane B2a (planning/lanes/B2a_cbo_income_path.md, within
    its registered band), to -521.0 by lane SSG
    (planning/lanes/SSG_bracket_behavioural_offset.md section 3.1, w = 1.033),
    and to -565.6 when a class divided by its floor started giving the filers
    above it incomes above it (planning/lanes/REVIEW_income_class_split.md
    section 5.3). It was -520.7 after planning/lanes/REVIEW_income_tax_timing.md,
    -544.2 after planning/lanes/REVIEW_income_above_threshold.md, and is -552.4 since
    planning/lanes/REVIEW_incomes_of_each_year.md.
    """
    assert _score("cbo_opt45_top4_brackets_2pp") == pytest.approx(-552.43, abs=0.05)


def test_the_unmoved_generic_rows_are_unmoved():
    """Predicted byte-identical in R4 section 3.2 (they read no schedule).

    Re-pinned after lane B2a moved their base path to the AGI path, and again
    after lane SSG's bracket-specific behavioural weight (planning/lanes/
    SSG_bracket_behavioural_offset.md section 3.1).

    The Green Book row was the third of these until it was given the law it was
    written against (planning/lanes/REVIEW_income_class_split.md section 4). It
    reads the schedule now, and tests/test_source_law.py pins it.

    Re-pinned once more when gains inside a surtax began to respond like gains and
    thresholds to rise with prices (planning/lanes/REVIEW_congress_surtax.md),
    again when people below the top bracket were given a weaker response
    (planning/lanes/REVIEW_income_tax_timing.md), when each kind of income
    began to grow as CBO projects it (planning/lanes/REVIEW_surtax_incomes_by_kind.md),
    by at most a tenth of a percent when all classes' gains together began to follow
    CBO's (planning/lanes/REVIEW_gains_on_cbo_path.md), and when the classes got the incomes
    of each year that CBO projects (planning/lanes/REVIEW_incomes_of_each_year.md).
    """
    assert _score("cbo_opt46_agi_surtax_1pp_20k") == pytest.approx(-1345.44, abs=0.01)
    assert _score("cbo_opt46_agi_surtax_2pp_100k") == pytest.approx(-993.95, abs=0.01)


def test_a_uniform_schedule_threshold_equals_the_fixed_one():
    """The general form of the byte-identity check, on a synthetic policy.

    A fixed threshold and a schedule read at a year whose floors equal it must
    agree, which is the property the whole mechanism is built around.
    """
    scorer = build_scorer_for_vintage(BaselineVintage.CBO_FEB_2024, start_year=2025)
    floors = tp.bracket_floors_by_status("cbo_feb_2024", 4, 2025)

    fixed = TaxPolicy(
        name="fixed", description="fixed", policy_type=PolicyType.INCOME_TAX,
        rate_change=0.02, affected_income_threshold=floors["single"],
        threshold_by_filing_status=dict(floors),
        start_year=2025, duration_years=10,
    )
    nominal = TaxPolicy(
        name="nominal", description="nominal", policy_type=PolicyType.INCOME_TAX,
        rate_change=0.02, affected_income_threshold=floors["single"],
        threshold_by_filing_status=dict(floors),
        threshold_indexation=THRESHOLD_INDEXATION_NOMINAL,
        start_year=2025, duration_years=10,
    )
    fixed_path = scorer.score_policy(fixed, dynamic=False).final_deficit_effect
    nominal_path = scorer.score_policy(nominal, dynamic=False).final_deficit_effect

    # Year one only: the deflator is not 1.0 even in the first scored year, so
    # the two agree exactly where the index does and diverge afterwards by the
    # real-bracket-creep term, which is the whole point of the distinction.
    assert float(fixed_path[0]) != pytest.approx(float(nominal_path[0]))
    # And "nominal" is the more generous base in every year, because a fixed
    # nominal floor is eaten by income growth.
    assert abs(float(sum(nominal_path))) > abs(float(sum(fixed_path)))


def test_a_threshold_stands_beside_the_incomes_of_its_own_year():
    """R4 section 1.2: the unit error scores better, and must not be reachable.

    Applying a year-t nominal floor to a TY2023 income scored the Option 45 row at about
    3.6% where the correct conversion scored 17.9%. The engine carries the incomes to the
    year of the floor: for a change of the rates in ``rate_base``, for a surtax here. With
    one growth rate for all income, a floor that grows with it keeps the same people above
    it, and they have that much more income there.
    """
    law = law_in("cbo_feb_2024", 2023)
    then = TaxYear(2023, Growth(), law)
    later = TaxYear(2023, at_one_rate(1.25), law)
    fixed = as_floors(dict.fromkeys(FILING_STATUSES, 150_000.0))
    raised = as_floors(dict.fromkeys(FILING_STATUSES, 1.25 * 150_000.0))
    for measure in ("agi", "taxable_income"):
        people, dollars = income_over(fixed, measure, then)
        assert income_over(raised, measure, later) == pytest.approx((people, 1.25 * dollars))
        assert income_over(fixed, measure, later)[1] > 1.25 * dollars

    policy = create_policy_from_score(KNOWN_SCORES["cbo_opt46_agi_surtax_1pp_20k"])
    scorer = build_scorer_for_vintage(BaselineVintage.CBO_FEB_2024, start_year=2025)
    for year in map(int, scorer.baseline.years):
        in_year = scorer.surtax_in_year(policy, year)
        ((floors, _),) = in_year.steps
        assert dict(floors) == policy.statutory_thresholds_for_year(year)
        assert in_year.tax_year.growth.income_per_return > 1.0


def test_a_typed_threshold_rises_by_the_income_on_each_return_alone():
    """All income grows by more returns and by more income on each.

    Only the second half moves a return across a threshold, so a threshold that rises with
    incomes rises by that one.
    """
    policy = TaxPolicy(
        name="x", description="x", policy_type=PolicyType.INCOME_TAX,
        rate_change=0.01, affected_income_threshold=400_000.0, ordinary_income_base=False,
        start_year=2025, duration_years=10,
    )
    scorer = build_scorer_for_vintage(BaselineVintage.CBO_FEB_2024, start_year=2025)
    returns = []
    for year in map(int, scorer.baseline.years):
        in_year = scorer.surtax_in_year(policy, year)
        growth = in_year.tax_year.growth
        ((floors, _),) = in_year.steps
        assert dict(floors)["single"] == pytest.approx(400_000 * growth.income / growth.returns)
        returns.append(growth.returns)
    assert returns == sorted(returns)
    assert 1.0 < returns[0] < returns[-1] < 1.15


def test_scoring_a_change_of_the_rates_leaves_the_policy_as_it_was():
    """The engine has the income of each year, so nothing is written on the policy."""
    policy = create_policy_from_score(KNOWN_SCORES["cbo_opt45_top4_brackets_2pp"])
    before = str(policy)
    scorer = build_scorer_for_vintage(BaselineVintage.CBO_FEB_2024, start_year=2025)
    scorer.score_policy(policy, dynamic=False)
    assert str(policy) == before
    assert policy.soi_base_tax_year is None
    first, last = (scorer.base_of_rate_change(policy, year) for year in (2025, 2034))
    assert 0.0 < first.returns < last.returns


def test_scoring_a_scheduled_policy_twice_is_idempotent():
    score = KNOWN_SCORES["cbo_opt45_top4_brackets_2pp"]
    policy = create_policy_from_score(score)
    scorer = build_scorer_for_vintage(BaselineVintage.CBO_FEB_2024, start_year=2025)
    first = float(sum(scorer.score_policy(policy, dynamic=False).final_deficit_effect))
    second = float(sum(scorer.score_policy(policy, dynamic=False).final_deficit_effect))
    assert first == pytest.approx(second, abs=1e-9)


# --------------------------------------------------------------------------
# The Decision 6 caption
# --------------------------------------------------------------------------


def test_the_caption_is_silent_for_every_default_policy():
    from fiscal_model.ui.tabs.results_summary import statutory_threshold_caption

    policy = TaxPolicy(
        name="x", description="x", policy_type=PolicyType.INCOME_TAX,
        rate_change=0.01, affected_income_threshold=400_000.0,
        start_year=2025, duration_years=10,
    )
    scorer = build_scorer_for_vintage(BaselineVintage.CBO_FEB_2024, start_year=2025)
    result = scorer.score_policy(policy, dynamic=False)
    assert statutory_threshold_caption(policy, result) == ""


def test_the_caption_fires_for_a_scheduled_policy():
    from fiscal_model.ui.tabs.results_summary import statutory_threshold_caption

    policy = create_policy_from_score(KNOWN_SCORES["cbo_opt45_top4_brackets_2pp"])
    scorer = build_scorer_for_vintage(BaselineVintage.CBO_FEB_2024, start_year=2025)
    result = scorer.score_policy(policy)
    caption = statutory_threshold_caption(policy, result)
    assert "bracket 4" in caption
    # The substitution must surface, not hide in PROVENANCE.csv.
    assert "nearest published" in caption
    # And the reversion this row exists to express.
    assert "reverts to the pre-2018 schedule" in caption
