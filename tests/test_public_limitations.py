"""Preset pages print reader-facing limitations, not the validation ledger.

Outside review of 6 Dec 2026, finding 1.2: the Limitations block on every
Explore page opened with an audit sentence about "the locked post-2026-05-02
regression protocol", printed Python identifiers on the corporate page, a row's
movement history on the top-rate page, and on Comprehensive Drug Reform the
caveats of three *other* presets' targets.
"""

from __future__ import annotations

import dataclasses
import json
import re
from pathlib import Path

import pytest

from fiscal_model import tariff_model, trade
from fiscal_model.app_data import PRESET_POLICIES, PRESETS_BY_ID
from fiscal_model.baseline import APP_DEFAULT_START_YEAR
from fiscal_model.policies import PolicyType, TaxPolicy
from fiscal_model.policies_core import DEFAULT_THRESHOLD_INDEXATION
from fiscal_model.policy_status import get_policy_status
from fiscal_model.preset_ids import resolve_preset
from fiscal_model.receipts_timing import ITEMIZED_DEDUCTIONS
from fiscal_model.scoring import FiscalPolicyScorer
from fiscal_model.validation import public_limitations
from fiscal_model.validation.credibility import get_credibility_for_result
from fiscal_model.validation.public_limitations import PUBLIC_LIMITATIONS

REPO_ROOT = Path(__file__).resolve().parent.parent
CODE = re.compile(
    r"`|\*|\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b|\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b|"
    r"planning/|scripts/|\.py\b|PR #|\bWave\b|\bmoved\s+-?\$?[0-9.]+%?\s+to\b|->|→"
)


def test_every_exported_preset_has_an_entry():
    missing = sorted(set(PRESETS_BY_ID) - set(PUBLIC_LIMITATIONS) - {"custom-policy"})
    assert not missing, missing
    stale = sorted(set(PUBLIC_LIMITATIONS) - set(PRESETS_BY_ID))
    assert not stale, stale


@pytest.mark.parametrize("preset_id", sorted(PUBLIC_LIMITATIONS))
def test_entries_are_plain_english(preset_id):
    lines = PUBLIC_LIMITATIONS[preset_id]
    assert lines, preset_id
    for line in lines:
        assert not CODE.search(line), (preset_id, line)
        # A space at the end is the sign of a sentence that lost the one after it.
        assert line[0].isupper() and line.endswith("."), (preset_id, line)
    assert len(set(lines)) == len(lines), preset_id


def test_the_audit_boilerplate_is_gone_from_every_result():
    cred = get_credibility_for_result(
        point_estimate=-100.0, policy_name=resolve_preset("top-rate-39-6")
    )
    assert cred is not None
    assert not any("regression protocol" in line for line in cred.limitations)


def test_a_preset_without_a_row_does_not_inherit_its_neighbours_targets():
    cred = get_credibility_for_result(
        point_estimate=-75.3, policy_name=resolve_preset("drug-reform-comprehensive")
    )
    assert cred is not None
    text = " ".join(cred.limitations)
    for other in ("-$500B", "-$15B", "-$100B"):
        assert other not in text


def test_the_corporate_page_prints_no_identifier_and_no_duplicate():
    cred = get_credibility_for_result(
        point_estimate=-899.6, policy_name=resolve_preset("corporate-28pct")
    )
    assert cred is not None
    assert not any(CODE.search(line) for line in cred.limitations)
    minimum_tax = [line for line in cred.limitations if "minimum tax" in line]
    assert len(minimum_tax) == 1


def _ten_year(rate_change: float, threshold: float, indexation: str, ordinary: bool) -> float:
    policy = TaxPolicy(
        name="threshold wording",
        description="threshold wording",
        policy_type=PolicyType.INCOME_TAX,
        rate_change=rate_change,
        affected_income_threshold=threshold,
        ordinary_income_base=ordinary,
        threshold_indexation=indexation,
        start_year=APP_DEFAULT_START_YEAR,
    )
    scorer = FiscalPolicyScorer(start_year=APP_DEFAULT_START_YEAR)
    return float(sum(scorer.score_policy(policy).final_deficit_effect))


def test_the_threshold_sentences_describe_what_the_model_does():
    """Six pages said the dollar threshold stays fixed while incomes grow.

    The model does the opposite: a threshold is read in the IRS data's 2023
    dollars and rises with the income base it is measured against. The pages now
    say so, and say which way a fixed threshold would move the figure.
    """
    assert DEFAULT_THRESHOLD_INDEXATION == "income"
    threshold_pages = [
        preset_id
        for preset_id, lines in PUBLIC_LIMITATIONS.items()
        if any("rise with incomes" in line for line in lines)
    ]
    assert sorted(threshold_pages) == [
        "medicare-surcharge-2pp",
        "middle-class-rate-cut-2pp",
        "millionaire-surtax-5pp",
        "top-rate-39-6",
        "top-rate-45",
        "ultra-millionaire-surtax-3pp",
    ]
    for lines in PUBLIC_LIMITATIONS.values():
        for line in lines:
            assert "stay fixed while incomes grow" not in line
            assert "is not indexed" not in line

    for preset_id in threshold_pages:
        preset = PRESET_POLICIES[resolve_preset(preset_id)]
        rate, threshold = preset["rate_change"] / 100.0, float(preset["threshold"])
        ordinary = not preset.get("agi_inclusive_base", False)
        rising = _ten_year(rate, threshold, "income", ordinary)
        fixed = _ten_year(rate, threshold, "nominal", ordinary)
        assert abs(fixed) > abs(rising), preset_id
        if preset_id == "top-rate-39-6":
            # "by about a quarter" on that page.
            assert 0.22 <= abs(fixed) / abs(rising) - 1.0 <= 0.30


def test_the_surtax_sentences_name_the_income_column_the_model_reads():
    """Only the surtax above $2 million is priced on adjusted gross income; the
    other two read taxable income, and all three pages used to say AGI."""
    for preset_id in ("millionaire-surtax-5pp", "medicare-surcharge-2pp", "ultra-millionaire-surtax-3pp"):
        on_agi = PRESET_POLICIES[resolve_preset(preset_id)].get("income_measure") == "agi"
        text = " ".join(PUBLIC_LIMITATIONS[preset_id])
        assert ("adjusted gross income above the threshold" in text) is on_agi, preset_id
        assert ("all taxable income above the threshold" in text) is not on_agi, preset_id


@pytest.mark.parametrize(
    ("preset_id", "sentence"),
    [
        ("ctc-extension", "this calculator would give ${total:.0f}B, {below:.0f}% less"),
        ("amt-extend-tcja-relief", "the calculator would give ${total:.0f}B"),
    ],
)
def test_a_page_quotes_its_own_score_on_the_published_years(preset_id, sentence, february_2026):
    """Both published figures cover FY2025-2034, a year earlier than the page."""
    from api import _build_preset_policy

    policy, use_real_data = _build_preset_policy(resolve_preset(preset_id), start_year=2026)
    scorer = FiscalPolicyScorer(start_year=2025, use_real_data=use_real_data)
    total = sum(scorer.score_policy(policy).final_deficit_effect)
    # The Tax Policy Center's figure for the credit, which its sentence names.
    text = sentence.format(total=total, below=100 * (1 - total / 692.8))
    assert text in " ".join(PUBLIC_LIMITATIONS[preset_id])


@pytest.mark.parametrize(
    ("preset_id", "create"),
    [
        ("tariffs-end-metals", trade.create_end_metals_tariffs),
        ("tariffs-end-vehicles", trade.create_end_vehicle_tariffs),
    ],
)
def test_a_tariff_page_gives_its_cost_on_the_other_reading(preset_id, create):
    """The July 2026 tariffs would reach the goods that the page frees from its own."""
    policy = create()
    policy.start_year = APP_DEFAULT_START_YEAR
    policy.change = dataclasses.replace(policy.change, july_2026_follows=True)
    cost = abs(policy.trade_summary()["net_revenue"])
    sentence = f"the ten-year cost would be ${cost:.0f} billion."
    assert any(text.endswith(sentence) for text in PUBLIC_LIMITATIONS[preset_id])


def test_the_tariff_pages_describe_what_their_method_does():
    """Each sentence with a figure from the tables of imports, rates and responses."""
    said = {preset_id: " ".join(texts) for preset_id, texts in PUBLIC_LIMITATIONS.items()}
    made_here = tariff_model.US_CONTENT_OF_CARS
    assert made_here["Canada"] == 0.5
    assert (
        f"half of a Canadian car's value and {100 * made_here['Mexico']:.0f}% of a Mexican one's"
    ) in said["tariffs-end-vehicles"]

    flows = tariff_model.load_flows()
    imports = flows.imports
    metals = tariff_model._added_rates(trade.create_end_metals_tariffs().change)
    at_50 = metals > 0.45
    assert 0.25 < imports[at_50].sum() / imports[metals > 0].sum() < 0.3
    assert 0.45 < (metals * imports)[at_50].sum() / (metals * imports).sum() < 0.5
    assert "More than a quarter of these imports pay 50%, and they owe nearly half" in (
        said["tariffs-end-metals"]
    )

    announced = tariff_model.imports_reached(trade.create_steel_tariff_25().change)
    assert f"${announced:.0f} billion of 2024 imports" in said["tariff-steel-aluminum-25pct"]

    april = trade.create_reciprocal_tariffs().change
    points = 100 * tariff_model.duty_on_2024_imports(april) / tariff_model.imports_reached(april)
    assert f"The rates average {points:.0f} points" in said["tariff-reciprocal"]

    china = tariff_model._added_rates(trade.create_trump_china_60().change)
    falls = []
    for year in (2026, 2035):
        _, left = tariff_model._duties(china, year, tariff_model.response_size(year, 2026))
        taxed = flows.imports_in(year) * (china > 0)
        falls.append(100 * (1 - (left * taxed).sum() / taxed.sum()))
    assert (
        f"falling by {falls[0]:.0f}% in the first year and by {falls[1]:.0f}% after ten"
    ) in said["tariff-china-60pct"]


@pytest.mark.parametrize(
    ("first_year", "after_the_older_law", "tax_foundation"),
    [
        (2026, "so the score starts from that one.", "one year later than this page."),
        (
            2027,
            "For 2036, the year after it ends, I keep the growth of 2032 to 2035.",
            "the same years as this page, 2027 to 2036.",
        ),
        (
            2028,
            "For 2036 to 2037, the years after it ends, I keep the growth of 2032 to 2035.",
            "one year earlier than this page.",
        ),
    ],
)
def test_a_sentence_about_this_pages_years_follows_them(
    monkeypatch, first_year, after_the_older_law, tax_foundation
):
    monkeypatch.setattr(public_limitations, "live_first_year", lambda: first_year)
    said = public_limitations._on_the_older_law()
    assert said.startswith("The law before July 2025 is in none of CBO's projections after January")
    assert said.endswith(after_the_older_law)
    assert public_limitations._tax_foundation_years().endswith(tax_foundation)
    later = first_year - 2026
    assert public_limitations._negotiated_drugs() == (180 + 20 * later, 390 + 50 * later)


def test_the_comparisons_figure_names_its_projection_once_the_page_has_left_it(monkeypatch):
    monkeypatch.setattr(public_limitations, "LIVE_EDITION", public_limitations.COMPARISON_EDITION)
    assert public_limitations._on_those_years() == "On those years"
    monkeypatch.setattr(public_limitations, "LIVE_EDITION", "a_later_one")
    assert (
        public_limitations._on_those_years()
        == "On those years and CBO's February 2026 projection"
    )


@pytest.mark.parametrize(
    ("preset_id", "sentence"),
    [
        ("amt-repeal-individual", "individual alternative minimum tax from {year}."),
        ("estate-exemption-3-5m", "starting with deaths in {year}."),
        ("estate-repeal", "starting with deaths and gifts in {year}."),
        ("step-up-basis-eliminate", "This page starts the tax in {year}."),
        ("aca-ptc-extend-enhanced", "bringing them back for good, from {year}."),
    ],
)
def test_a_page_names_the_year_its_proposal_starts(preset_id, sentence):
    from api import _build_preset_policy

    label = resolve_preset(preset_id)
    policy, _use_real_data = _build_preset_policy(label)
    status = get_policy_status(label)
    texts = f"{PRESET_POLICIES[label]['description']} {status.note if status else ''}"
    assert sentence.format(year=policy.start_year) in texts


def test_the_clean_energy_pages_quote_the_treasurys_list():
    """Every share and year that the three pages name is the list's."""
    from fiscal_model.climate import (
        BEFORE_JULY_2025,
        CREDITS,
        LAST_YEAR,
        cost_in,
        cost_of_keeping,
        years_of,
    )

    everything, vehicles, keeping = (
        " ".join(PUBLIC_LIMITATIONS[preset_id])
        for preset_id in ("ira-clean-energy-repeal", "ev-credit-repeal", "ira-clean-energy-extend")
    )
    _, last = years_of(BEFORE_JULY_2025)
    assert LAST_YEAR == 2032
    for text in (everything, vehicles, keeping):
        assert f"The list ends with {last}, and I use its amounts for {last} again" in text

    top = cost_in("vehicles", LAST_YEAR)
    assert top.total == max(cost_in("vehicles", year).total for year in range(2024, last + 1))
    assert f"rises to ${top.total:.1f} billion in 2032" in vehicles
    assert f"They cost ${top.total:.1f} billion in 2032" in keeping
    gain = -cost_in("vehicles", 2034).total
    assert f"In 2034 they bring in ${gain:.1f} billion" in keeping
    assert f"In 2034 the line is a gain of ${gain:.1f} billion" in vehicles
    # The list's last amount, once for each year of the page that it doesn't reach.
    after = range(last + 1, APP_DEFAULT_START_YEAR + 10)
    assert (
        f"With nothing in {' and '.join(map(str, after))}, ending the credits would save "
        f"${gain * len(after):.1f} billion more"
    ) in vehicles
    steps = cost_in("factories_by_output", 2029).total - cost_in("factories_by_output", LAST_YEAR).total
    more = steps * (after[-1] - LAST_YEAR)
    assert f"about ${more:.0f} billion more by {after[-1]}" in keeping

    # Nine tenths of the unpaid tax in the vehicles line is companies' tax.
    tax = [cost_in("vehicles", year)[:2] for year in range(2025, last + 1)]
    companies = sum(one[0] for one in tax)
    assert companies / (companies + sum(one[1] for one in tax)) == pytest.approx(0.9, abs=0.025)

    # Two thirds of what it costs to keep the credits is the vehicles', on the page's years.
    kept = {
        credit: sum(cost_of_keeping(credit, year) for year in range(2026, 2036))
        for credit in CREDITS
    }
    assert kept["vehicles"] / sum(kept.values()) == pytest.approx(2 / 3, abs=0.01)
    for credit in ("electricity_by_output", "electricity_by_investment", "hydrogen", "stored_carbon"):
        assert kept[credit] == 0.0, credit


def test_the_salt_pages_quote_the_checks_of_their_method():
    """Every figure on the three pages that the calculator can move."""
    from fiscal_model.cbo_income_detail import series
    from fiscal_model.salt_itemizers import deduction_in
    from fiscal_model.tax_expenditures_core import salt_cap_schedule
    from fiscal_model.validation.scorecard import cached_default_scorecard

    rows = {entry.policy_id: entry for entry in cached_default_scorecard().entries}
    repeal = " ".join(PUBLIC_LIMITATIONS["salt-cap-repeal"])
    keep = " ".join(PUBLIC_LIMITATIONS["salt-cap-40k-permanent"])
    end = " ".join(PUBLIC_LIMITATIONS["salt-deduction-eliminate"])

    ended = rows["salt_deduction_repeal_current_law"]
    assert f"Tax Foundation has ${-ended.official_10yr_billions:,.0f}B over 2027 to 2036" in end
    assert f"for those years the calculator gives ${-ended.model_10yr_billions:,.0f}B" in end
    # JCX-56-26, Table 1, fiscal 2027 to 2030.
    assert f"has ${60.6 + 62.5 + 64.7 + 33.9:,.0f}B for fiscal 2027 to 2030 alone" in end

    today = rows["salt_cap_repeal_current_law"]
    assert f"cap at ${today.official_10yr_billions:,.0f}B over 2027 to 2036" in repeal
    assert f"For those years the calculator gives ${today.model_10yr_billions:,.0f}B" in repeal

    enacted = rows["pl119_21_salt_cap_40k"]
    calculator, joint_committee = (
        f"${-value:,.0f}B" for value in (enacted.model_10yr_billions, enacted.official_10yr_billions)
    )
    assert (
        f"it gives {calculator} and the Joint Committee on Taxation {joint_committee}" in repeal
    )
    assert f"It gives {calculator}, the Joint Committee on Taxation {joint_committee}" in keep

    older = rows["repeal_salt_cap"]
    assert (
        f"it gives ${older.model_10yr_billions:,.0f}B "
        f"and Penn Wharton ${older.official_10yr_billions:,.0f}B" in repeal
    )

    itemizers = deduction_in(2030, salt_cap_schedule(2030)).itemizers
    cbo = series("cbo_feb_2026", "rev_iit_returns_itemized")[2030]
    # Fiscal years as the scores count them.
    cost = {year: deduction_in(year, salt_cap_schedule(year)).cost for year in range(2025, 2036)}
    own = ITEMIZED_DEDUCTIONS.share
    fiscal = {year: (1 - own) * cost[year - 1] + own * cost[year] for year in range(2026, 2036)}
    first, last = (sum(fiscal[year] for year in range(start, start + 5)) for start in (2026, 2031))
    for text in (repeal, keep, end):
        assert f"{itemizers:.1f} million in 2030 against {cbo:.1f} million" in text
        assert f"at ${first:.0f}B for fiscal 2026 to 2030, where the Joint Committee" in text
        assert f"at ${last:.0f}B for 2031 to 2035, where the Treasury" in text


def test_the_five_point_cut_quotes_the_blind_tax_cut_as_it_reads_today():
    """The page gives the gap on the one tax cut among the blind tests. It said 58% until
    the income above a threshold came from CBO's own brackets."""
    sealed = json.loads((REPO_ROOT / "site_data" / "validation" / "sealed.json").read_text(encoding="utf-8"))
    cuts = [row for row in sealed["rows"] if row["direction"] == "cut"]
    assert [row["case_id"] for row in cuts] == ["tf3_opt1_top_rate_35"]
    assert cuts[0]["model_10yr_billions"] < cuts[0]["published_10yr_billions"]
    page = " ".join(PUBLIC_LIMITATIONS["across-the-board-rate-cut-5pp"])
    assert f"the calculator gives {cuts[0]['abs_percent_error']:.0f}% less than Tax Foundation" in page
