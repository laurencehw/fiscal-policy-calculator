"""The chapters of ``docs/METHODOLOGY.md`` that say only what the calculator does today.

They were rewritten on December 28, 2026, and what they said before is in
``planning/METHODOLOGY_RECORD.md``. Each figure and each list below is worked out again from the code
or read from the export, so a change that makes a sentence untrue fails here.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site_data"


@pytest.fixture(scope="module")
def document() -> str:
    return (ROOT / "docs" / "METHODOLOGY.md").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def text(document) -> str:
    """The document on one line, without the marks for bold and for a dollar sign."""
    return " ".join(document.replace("**", "").replace("\\$", "$").split())


@pytest.fixture(scope="module")
def rows() -> dict[str, dict]:
    entries = json.loads((SITE / "validation" / "scorecard.json").read_text(encoding="utf-8"))["entries"]
    return {row["policy_id"]: row for row in entries}


def page_total(preset_id: str) -> float:
    page = json.loads((SITE / "presets" / f"{preset_id}.json").read_text(encoding="utf-8"))
    return page["conventional"]["ten_year_deficit_impact"]


def presets() -> dict[str, object]:
    """Every proposal on the website, as the export builds it."""
    import api
    from fiscal_model.preset_ids import label_for_preset_id

    index = json.loads((SITE / "presets" / "index.json").read_text(encoding="utf-8"))["presets"]
    return {
        item["id"]: api._build_preset_policy(label_for_preset_id(item["id"]), start_year=2026)[0]
        for item in index
    }


def signed(value: float) -> str:
    return f"{'−' if value < 0 else '+'}${abs(value):,.1f}B"


# --- CBO's projections -------------------------------------------------------


def test_the_table_of_projections_has_the_deficits_of_the_copies(document):
    from fiscal_model.baseline import VINTAGE_SOURCING, BaselineVintage, CBOBaseline

    for label, vintage in (("January 2025", BaselineVintage.CBO_JAN_2025), ("February 2026", BaselineVintage.CBO_FEB_2026)):
        line = next(row for row in document.splitlines() if row.startswith("|") and label in row)
        amounts = [
            f"${CBOBaseline(start_year=year, vintage=vintage).generate().get_cumulative_deficit():,.1f}B"
            for year in (2025, 2026)
        ]
        assert re.findall(r"\$[\d,.]+B", line) == amounts, label
        assert set(VINTAGE_SOURCING[vintage].values()) == {"transcribed"}, label
    older = VINTAGE_SOURCING[BaselineVintage.CBO_FEB_2024]
    assert older == {"economic": "transcribed", "budget": "reconstructed"}
    assert "| February 2024 | copied | put together here | not CBO's | not CBO's |" in document


# --- The base of a surtax ----------------------------------------------------


def test_every_way_a_threshold_can_move_is_in_the_table(document):
    from fiscal_model.policies_core import THRESHOLD_INDEXATIONS

    section = document.split("#### How a threshold moves", 1)[1].split("\n#", 1)[0]
    assert tuple(re.findall(r'^\| `"(\w+)"` \|', section, re.M)) == THRESHOLD_INDEXATIONS


def test_which_pages_leave_the_default_and_which_read_agi(text):
    from fiscal_model.policies_core import THRESHOLD_INDEXATION_INCOME

    pages = presets()
    moved = {
        key: policy.threshold_indexation
        for key, policy in pages.items()
        if getattr(policy, "threshold_indexation", THRESHOLD_INDEXATION_INCOME) != THRESHOLD_INDEXATION_INCOME
    }
    assert moved == {"millionaires-surtax-act": "nominal", "working-americans-surtax": "cpi_u"}
    on_agi = {key for key, policy in pages.items() if getattr(policy, "income_measure", "") == "agi"}
    assert on_agi == {"millionaires-surtax-act", "working-americans-surtax", "ultra-millionaire-surtax-3pp"}
    assert (
        "On the website the Millionaires Surtax Act, the surtax of the Working Americans' Tax Cut Act and "
        "the 3-point surtax above $2 million read AGI, and the other two surtaxes read taxable income."
    ) in text


# --- The sign and the size of a response -------------------------------------


def test_the_sizes_of_the_responses_to_a_changed_tax_break(text):
    from fiscal_model import tax_expenditures_core as core

    pages = presets()
    ours = {key: policy for key, policy in pages.items() if isinstance(policy, core.TaxExpenditurePolicy)}
    assert set(ours) == {
        "salt-cap-repeal",
        "salt-cap-40k-permanent",
        "salt-deduction-eliminate",
        "mortgage-deduction-eliminate",
        "charitable-deduction-cap",
    }
    assert -ours["charitable-deduction-cap"].estimate_behavioral_offset(100.0) == pytest.approx(20, abs=0.5)
    assert "| A 28% limit on the benefit from gifts to charity | 20%, enlarges it |" in text
    assert f"{1 - 61.9 / 72.4:.1%}" == "14.5%"
    assert "| 14.5%, shrinks the score |" in text
    assumed = {kind.value: share for kind, share in core.BEHAVIORAL_ELASTICITIES.items()}
    assert assumed == {
        "charitable": 0.40, "mortgage_interest": 0.10, "retirement_contrib": 0.30, "employer_health": 0.20, "salt": 0.0,
    }
    assert "gifts 40%, mortgage interest 10%, retirement saving 30%" in text


# --- The deductions for state and local taxes and for mortgage interest ------


def _gap(row: dict) -> str:
    larger = abs(row["model_10yr_billions"]) > abs(row["official_10yr_billions"])
    return f"{abs(row['percent_difference']):.1f}% {'over' if larger else 'under'}"


def test_the_table_of_scores_for_state_and_local_taxes(document, text, rows):
    for label, preset_id in (
        ("End the cap (a page)", "salt-cap-repeal"),
        ("Keep the raised cap after 2029 (a page)", "salt-cap-40k-permanent"),
        ("End the deduction (a page)", "salt-deduction-eliminate"),
    ):
        assert f"| {label} | FY2026–2035 | today's law | {signed(page_total(preset_id))} |" in document
    gaps = {}
    for policy_id in (
        "salt_cap_repeal_current_law",
        "salt_deduction_repeal_current_law",
        "pl119_21_salt_cap_40k",
        "repeal_salt_cap",
        "eliminate_salt",
    ):
        (line,) = (line for line in document.splitlines() if f"(`{policy_id}`)" in line and line.startswith("|"))
        row = rows[policy_id]
        assert f"| {signed(row['model_10yr_billions'])} | {signed(row['official_10yr_billions'])} (" in line
        gaps[policy_id] = _gap(row)
    cap, deduction, *others = gaps.values()
    assert f"The two on today's law are {cap.split()[0]} and {deduction} Tax Foundation's." in text
    assert f"The other three are {others[0]}, {others[1]} and {others[2]}." in text


def test_the_score_for_mortgage_interest(text, rows):
    row = rows["eliminate_mortgage"]
    page = signed(page_total("mortgage-deduction-eliminate"))
    assert f"The page on ending the deduction has {page} over FY2026–2035." in text
    assert (
        f"calendar 2027–2036, the calculator has {signed(row['model_10yr_billions'])}, {_gap(row)} its "
        f"{signed(row['official_10yr_billions'])}."
    ) in text


def test_the_two_checks_on_all_itemized_deductions(document, rows):
    for label, policy_id in (
        ("End itemized deductions", "cbo2027_opt40_end_itemized_deductions"),
        ("Limit what they are worth to 22%", "cbo2027_opt40_itemized_worth_22pct"),
    ):
        row = rows[policy_id]
        assert (
            f"| {label} | {signed(row['model_10yr_billions'])} | {signed(row['official_10yr_billions'])} "
            f"| {_gap(row).replace('under', 'smaller').replace('over', 'larger')} |"
        ) in document


# --- Capital gains -----------------------------------------------------------


def test_the_response_and_the_base_of_capital_gains(text):
    from fiscal_model.data.capital_gains import shipped_gains
    from fiscal_model.policies import PolicyType
    from fiscal_model.policies_core import CapitalGainsPolicy

    policy = CapitalGainsPolicy(name="x", description="x", policy_type=PolicyType.CAPITAL_GAINS_TAX, rate_change=0.02)
    slope = policy.persistent_elasticity / policy.elasticity_reference_rate
    assert (policy.persistent_elasticity, policy.transitory_elasticity) == (0.72, 1.20)
    assert f"They give `b` = {slope:.2f}, and revenue peaks at a rate of {1 / slope:.1%}." in text

    gains = shipped_gains()
    assert f"net long-term gains, {gains.timing_margin_share(2023, 0.0):.1%} of the base in 2023" in text
    brackets = gains.get_brackets_above_threshold(2023, 0.0)
    for bracket in brackets:
        amount = f"${bracket.realizations_billions:,.1f}B"
        assert f"| {amount} | {bracket.effective_rate:.1%} |" in text
    assert f"| Total | ${sum(b.realizations_billions for b in brackets):,.1f}B |" in text


def test_the_gains_of_each_year_are_the_ones_that_cbo_projects(document, text):
    from fiscal_model.cbo_income_detail import series
    from fiscal_model.data.capital_gains import shipped_gains
    from fiscal_model.income_classes import gains_in, growth_on

    edition, own_line = "cbo_feb_2026", "rev_iit_taxable_capgains_divs"
    gains, line = shipped_gains(), series(edition, own_line)

    def in_year(year: int, tables: int = 2023) -> list:
        grown = gains_in(tables, growth_on(edition, tables, year))
        return gains.get_brackets_above_threshold(tables, 0.0, grown=grown)

    def total(brackets: list) -> float:
        return sum(bracket.realizations_billions for bracket in brackets)

    years = (2023, 2026, 2027, 2028, 2029, 2030, 2032, 2035)
    assert "| Year | " + " | ".join(map(str, years)) + " |" in document
    amounts = " | ".join(f"${total(in_year(year)):,.0f}B" for year in years)
    assert f"| Gains and qualified dividends at the special rates | {amounts} |" in document

    net = series(edition, "rev_iit_capital_gain_loss")
    said = "gains of ${:,.1f}B in 2022, an estimated ${:,.1f}B in 2023 and ${:,.1f}B in 2024"
    assert said.format(*(net[year] for year in (2022, 2023, 2024))) in text
    counted = {year: total(gains.get_brackets_above_threshold(year, 0.0)) for year in (2022, 2023)}
    assert f"The IRS counted ${counted[2023]:,.1f}B for 2023." in text
    below = 1 - counted[2022] / line[2022]
    assert f"the IRS's amount at the three rates is {below:.1%} below CBO's line" in text
    # It stays that much below it.
    assert total(in_year(2035)) / line[2035] == pytest.approx(1 - below, abs=1e-4)

    brackets = in_year(2026)
    timed = sum(b.realizations_billions * b.long_term_share for b in brackets) / total(brackets)
    assert f"the share is higher, {timed:.1%} in 2026" in text

    # A closed year: what the IRS counted for 2022 and 2023, CBO's line, and household wealth.
    before = total(gains.get_brackets_above_threshold(2022, 0.0))
    wealth = gains._parameters["household_net_worth_growth_rate"]
    assert f"the IRS's amount at the special rates fell by {1 - counted[2023] / before:.0%}" in text
    assert (
        f"CBO's line for the two years falls by {1 - total(in_year(2023, 2022)) / before:.0%}, "
        f"and household wealth grows by {wealth:.1%}"
    ) in text
    assert f"it rose by {wealth:.2%} a year from 1998 to 2024" in text


def test_where_the_response_of_capital_gains_comes_from(text):
    """CRS prints a coefficient of 3.25 for the Treasury, 3.1 for the Joint Committee and 4.48 for the study
    of 2015, whose authors corrected their elasticity to 0.78. The study's working paper has a coefficient
    for last year's tax rate, for this year's and for next year's."""
    from fiscal_model.policies_core import CapitalGainsPolicy

    for coefficient, elasticity in ((3.25, 0.72), (3.1, 0.68), (4.48, 0.98)):
        assert coefficient * 0.22 == pytest.approx(elasticity, abs=0.006)
    assert 0.78 / 4.48 == pytest.approx(0.17, abs=0.005)
    assert "for the average rate in its own data, about 17%" in text
    assert "moved it to 0.78, which is 0.98 at 22%" in text

    last_year, this_year, next_year = 0.053, -0.061, -0.033
    # The printed elasticities, 0.79 and 1.20, also count the decision whether to sell at all.
    assert 0.71 < -(last_year + this_year + next_year) * 17.43 < 0.79
    assert 1.06 < -this_year * 17.43 < 1.20
    per_point = CapitalGainsPolicy.transitory_elasticity / CapitalGainsPolicy.elasticity_reference_rate / 100
    assert f"that term is {last_year:.1%} of gains for each point of tax" in text
    assert f"The calculator's is {per_point:.1%}." in text


def test_the_figures_on_gains_at_death(text, rows):
    from fiscal_model.data.capital_gains import shipped_gains
    from fiscal_model.policies import PolicyType
    from fiscal_model.policies_core import CapitalGainsPolicy

    gains = shipped_gains()
    estates = gains.decedent_classes(2025)
    count = sum(estate.decedents_per_year for estate in estates)
    large = sum(estate.decedents_per_year for estate in estates if estate.net_worth_millions_usd >= 12.92)
    flow = gains.gains_at_death_billions(2025)
    assert f"which gives ${flow:,.1f} billion of gain in 2025" in text
    assert f"It is {count:,.0f} a year: {gains.death_exit_rate():.3%} of the households" in text
    assert f"The count also puts {large:,.0f} households a year above $12.92 million" in text
    assert f"It is {flow / gains.accrued_gains_stock_billions(2025):.2%} of all the gains people hold" in text

    policy = CapitalGainsPolicy(name="x", description="x", policy_type=PolicyType.CAPITAL_GAINS_TAX, rate_change=0.0)
    sold, dying = gains.realization_hazard(2023), gains.death_exit_rate()
    assert f"The response is then divided by {policy.lock_in_wedge():.2f} (" in text
    assert f"| Gains sold in a year, `h` | {sold:.2%} of all the gains people hold |" in text
    assert f"| Share that is never taxed, `ω` | {dying / (sold + dying):.0%} |" in text
    assert f"| Years until one or the other | {1 / (sold + dying):.0f} |" in text

    newer, older = rows["gains_at_death_no_exemption"], rows["cbo_opt51_gains_at_death"]
    assert f"It scores {signed(page_total('step-up-basis-eliminate'))} over FY2026–2035." in text
    assert (
        f"the calculator has {signed(newer['model_10yr_billions'])} and CBO "
        f"{signed(newer['official_10yr_billions'])}, so it reads {newer['abs_percent_difference']:.1f}% under"
    ) in text
    assert (
        f"The calculator reads {older['abs_percent_difference']:.1f}% under CBO's older option and "
        f"{newer['abs_percent_difference']:.1f}% under the newer one."
    ) in text


# --- The minimum tax and the credits -----------------------------------------


def test_the_archived_page_on_the_minimum_tax(text, rows):
    row = rows["extend_tcja_amt"]
    assert f"uses `derived` and gives {signed(page_total('amt-extend-tcja-relief'))}." in text
    assert (
        f"FY2025–2034, it gives {signed(row['model_10yr_billions'])}, {row['abs_percent_difference']:.1f}% under "
        f"CBO's ${row['official_10yr_billions']:,.1f}B."
    ) in text
    # ``tests/test_law_of_2017.py`` works out the two amounts in the row's own record.
    limits = " ".join(row["known_limitations"])
    alone, inside = re.search(r"comes to (\S+) on its own and to (\S+) inside the whole law", limits).groups()
    assert f"the relief comes to {alone} alone and to {inside} once the lower rates are in place" in text


def test_the_archived_page_on_the_child_credit(text, rows):
    row, total = rows["ctc_extension"], page_total("ctc-extension")
    published = row["official_10yr_billions"]
    assert f"it scores {signed(total)}, beside the Tax Policy Center's {signed(published)}, {total / published - 1:.1%} over." in text
    assert f"the calculator has ${row['model_10yr_billions']:,.1f}B, {row['abs_percent_difference']:.1f}% under." in text


def test_the_figures_on_ending_the_premium_credits(text):
    from fiscal_model import ptc

    share = ptc.repeal_offsetting_share(2026, 10)
    assert f"The resulting share is {share:.2%}" in text
    assert f"Ending the credits comes to {signed(page_total('aca-ptc-repeal'))} over FY2026–2035." in text
    # The letter's own lines, over its own numbers of people: an extension of ten years.
    assert math.isclose((101 + 3) / 3.5e-2, 2971.43, abs_tol=0.01)
    assert "untaxed premiums | $2,971 |" in text


# --- The record --------------------------------------------------------------


def test_the_old_text_is_in_the_record_and_not_in_the_document(document):
    record = (ROOT / "planning" / "METHODOLOGY_RECORD.md").read_text(encoding="utf-8")
    assert "(../planning/METHODOLOGY_RECORD.md)" in document
    for passage in (
        "Until September 2026 the generic path returned the same 2023 amount ten times.",
        "A 2026-09 sweep (PR #119) probed all fifteen implementations at the function",
        "Until Wave 2 it applied",
    ):
        assert passage in record, passage
        assert passage not in document, passage


def test_the_document_says_what_is_and_not_what_was(document):
    """A step of the past belongs in a plan or in the record. A date in a link or a table is no step."""
    history = re.compile(r"\bUntil (?:[A-Z][a-z]+ )?(?:\d{1,2}, )?20\d\d|\bWave [0-9A-Z]\b|\bPR #\d+|What (?:this|these) replaced")
    assert [line[:90] for line in document.splitlines() if history.search(line)] == []


# --- The carbon taxes ---------------------------------------------------------


def test_the_chapter_on_the_carbon_tax_has_todays_figures(text, monkeypatch) -> None:
    from fiscal_model import carbon_tax

    chapter = text[text.index("## Carbon Tax Two pages") : text.index("## IRS Enforcement Money")]
    years = range(2026, 2036)
    first, last = carbon_tax.energy_in("today", 2026), carbon_tax.energy_in("today", 2035)
    names = dict(zip(carbon_tax.GROUPS, ("Electric power", "Transportation", "Homes, offices and industry"), strict=True))
    for group, name in names.items():
        row = f"| {name} | {first[group].co2:,.0f} | {last[group].co2:,.0f} | ${first[group].price:,.0f} |"
        assert row in chapter
    total = [sum(energy.co2 for energy in case.values()) for case in (first, last)]
    assert f"| All three | {total[0]:,.0f} | {total[1]:,.0f} | |" in chapter

    fifty, twenty_five = carbon_tax.create_carbon_tax_50(), carbon_tax.create_carbon_tax_25()
    for policy in (fifty, twenty_five):
        policy.start_year = 2026

    def less_co2(policy, year: int) -> float:
        return 100 * (1 - sum(policy.co2_with_tax(year).values()) / sum(policy.co2_without_tax(year).values()))

    assert (
        f"With $50 a ton {less_co2(fifty, 2026):.1f}% less CO2 comes out in 2026 and {less_co2(fifty, 2035):.1f}% "
        f"less in 2035. With $25 it is {less_co2(twenty_five, 2026):.1f}% and {less_co2(twenty_five, 2035):.1f}%."
    ) in chapter
    left = {group: 100 * co2 / fifty.co2_without_tax(2035)[group] for group, co2 in fifty.co2_with_tax(2035).items()}
    power, transport, other = carbon_tax.GROUPS
    assert f"which has {left[power]:.0f}% of its CO2 left in 2035 with the higher tax" in chapter
    assert f"Transportation has {left[transport]:.0f}%." in chapter

    rises = {}
    for group, energy in first.items():
        price, tax = fifty._in_real_dollars(energy, 2026)
        rises[group] = 100 * tax * (1 - energy.income_tax_saved) / price
    assert f"$50 a ton is ${tax:.2f} in 2026" in chapter
    assert (
        f"raises the price of the energy by {rises[power]:.0f}% for electric power, {rises[transport]:.0f}% for "
        f"transportation and {rises[other]:.0f}% for the third group"
    ) in chapter

    now, then = fifty.sensitivity_in(2026), fifty.sensitivity_in(2035)
    assert (
        f"it goes from {now[power]:.2f} in the first year to {then[power]:.2f} in the tenth for electric power, "
        f"from {now[transport]:.2f} to {then[transport]:.2f} for transportation, and from {now[other]:.2f} to "
        f"{then[other]:.2f} for the third group"
    ) in chapter

    def raised(policy, field: str) -> float:
        return sum(getattr(policy.in_year(year), field) for year in years)

    rows = {
        "The tax on the CO2 there would be without it": "owed",
        "Less CO2": "lost_to_less_co2",
        "Lower income and payroll taxes": "lost_in_other_taxes",
        "What the tax raises": "revenue",
    }
    for name, field in rows.items():
        sign = "-" if field.startswith("lost") else ""
        assert f"| {name} | {sign}{raised(fifty, field):,.1f} | {sign}{raised(twenty_five, field):,.1f} |" in chapter

    assert f"Of it {carbon_tax.IN_THE_SAME_FISCAL_YEAR:.0%} counts in the same fiscal year" in chapter
    monkeypatch.setattr(carbon_tax, "IN_THE_SAME_FISCAL_YEAR", 0.65)
    assert f"With 65% in the same year the $50 tax would raise ${raised(fifty, 'revenue'):,.1f}B" in chapter
