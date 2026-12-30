"""
Methodology tab renderer — in-app documentation of how the calculator works.

This app is frozen and the new site documents the current methods, so the page
keeps to an outline: formulas in words, figures read from the code or from the
generated reports, and links for the rest.
"""

from __future__ import annotations

from typing import Any

from fiscal_model.edition import live_first_year
from fiscal_model.ui.helpers import TEXTBOOK_LINKS, escape_markdown_dollars
from fiscal_model.validation import current_evidence

#: The new site, which documents the methods in full.
_SITE = "https://fiscal.lwilsesamson.com"

#: The rows of the comparison tables: (policy id, label, source). The figures in
#: each row come from the generated evidence report, never from this file. They
#: were typed here once, and the sentence under the first table kept printing
#: 18.0% after PR #173 had moved the average to 15.2%.
_OPTION_CHECK_ROWS: tuple[tuple[str, str, str], ...] = (
    ("cbo_opt45_all_rates_1pp", "All ordinary rates +1pp", "CBO Options #45"),
    ("cbo_opt46_agi_surtax_2pp_100k", "AGI surtax 2pp (>\\$100K)", "CBO Options #46"),
    ("biden_high_income_tax", "Biden top rate 39.6% (\\$400K+)", "Treasury FY2025"),
    ("cbo_opt64_corporate_rate_1pp", "Corporate rate +1pp (21%→22%)", "CBO Options #64"),
)
_TUNED_ROWS: tuple[tuple[str, str, str], ...] = (
    ("biden_ctc_2021", "Biden CTC 2021", "CBO (pub. 57673)"),
    ("repeal_corporate_amt", "Repeal Corporate AMT", "JCT (JCX-18-22)"),
    ("extend_enhanced_ptc", "Restore ACA Enhanced PTCs", "CBO and JCT (pub. 61734)"),
)
_REAL_POLICY_ROWS: tuple[tuple[str, str, str], ...] = (
    ("tcja_full_extension", "TCJA Full Extension", "CBO"),
    ("ss_donut_250k", "SS Donut Hole \\$250K", "CBO (Option 62 alt 2)"),
    ("corporate_28_current_law", "Raise the corporate rate to 28%", "Tax Foundation"),
    ("biden_estate_reform", "For the 99.5 Percent Act (2021 estate bill)", "JCT"),
)


def _billions(value: float) -> str:
    """``-\\$1,185B`` — escaped, because two bare ``$`` in a string render as math."""
    sign = "-" if value < 0 else ""
    return f"{sign}\\${abs(value):,.0f}B"


def _parameter_table() -> str:
    """The parameters the new site's Methods page lists, from the same registry."""
    from fiscal_model.parameter_registry import registry_payload

    return "\n".join(
        [
            "| Parameter | Value | Source |",
            "|---|---|---|",
            *(
                f"| {row['name']} | {row['display']} | "
                f"{row['source'] or 'An assumption, with no source'} |"
                for row in registry_payload()["parameters"]
                if row["in_methods_table"]
            ),
        ]
    )


def _tcja_parts_table() -> str:
    """What each part of the 2017 law costs to extend, over the app's own years."""
    from fiscal_model.baseline import APP_DEFAULT_START_YEAR
    from fiscal_model.tcja import create_tcja_extension

    policy = create_tcja_extension(start_year=APP_DEFAULT_START_YEAR)
    parts = policy.get_component_breakdown().values()
    last_year = policy.start_year + policy.duration_years - 1
    return "\n".join(
        [
            f"| Part of the law | FY{policy.start_year}–{last_year} |",
            "|---|---:|",
            *(f"| {part['name']} | {_billions(part['ten_year_cost'])} |" for part in parts),
            f"| **Total** | **{_billions(sum(part['ten_year_cost'] for part in parts))}** |",
        ]
    )


def _evidence_table(
    header: str,
    rows: tuple[tuple[str, str, str], ...],
    *,
    bold_error: bool = False,
) -> str:
    """A table of comparisons from the evidence report; rows it lacks are left out."""
    lines = [
        f"| {header} | Published | Calculator | Gap | Source |",
        "|--------|---------:|------:|------:|--------|",
    ]
    for policy_id, label, source in rows:
        row = current_evidence.quoted_row(policy_id)
        if row is None:
            continue
        error = f"{row['abs_percent_error']:.1f}%"
        if bold_error:
            error = f"**{error}**"
        lines.append(
            f"| {label} | {_billions(row['official_10yr_billions'])} | "
            f"{_billions(row['model_10yr_billions'])} | {error} | {source} |"
        )
    return "\n".join(lines) + "\n"


def _option_check_note() -> str:
    """The sentence under the table of option checks, from the evidence report."""
    checks = current_evidence.out_of_sample()
    span = current_evidence.class_mean_range()
    if not (checks and span):
        return "*`python scripts/cold_holdout.py` prints all of them.*\n"
    lowest, highest = span
    n = checks["n"]
    return (
        f"*These are four of {n}. All {n} miss their published scores by "
        f"{checks['mean_abs_error']}% on average, and half of them by less than "
        f"{checks['median_abs_error']}%. {checks['within_15pct']} are within 15% and "
        f"{checks['within_25pct']} within 25%. By kind of policy the average runs from "
        f"{lowest['mean_abs_error']}% ({lowest['label']}) to "
        f"{highest['mean_abs_error']}% ({highest['label']}). "
        "`python scripts/cold_holdout.py` prints all of them. None is a tax cut, and "
        "none is a policy that a reader makes up, so read those for their direction.*\n"
    )


def _distribution_test_table() -> str:
    """Published "Who pays" tables beside the calculation, from the evidence report."""
    return "\n".join(
        [
            "| Tax change | Published by | Average gap | Largest gap |",
            "|---|---|---:|---|",
            *(
                f"| {test['policy_name']} | [{test['source']}]({test['source_url']}) | "
                f"{test['average_gap_pp']:.1f} | "
                f"{test['largest_gap_pp']:+.1f}, {test['largest_gap_group']} |"
                for test in current_evidence.distribution_tests()
            ),
        ]
    )


def render_methodology_tab(st_module: Any) -> None:
    """
    Render a comprehensive methodology page explaining the scoring approach,
    data sources, parameters, and validation results.
    """
    st_module.header("How This Calculator Works")
    st_module.markdown(
        "This calculator estimates what a tax or spending proposal would do to the "
        "federal deficit over ten years. It works in up to three steps: the direct "
        "effect, how people respond, and an optional view of the wider economy.\n\n"
        "This page is an outline. The [Methods page]"
        f"({_SITE}/methods) of the new site has the details for each kind of proposal."
    )

    # ── The comparisons (formerly a top-level tab) ────────────────────────
    with st_module.expander("Every comparison with a published score", expanded=False):
        from fiscal_model.ui.tabs.validation_scorecard import (
            render_validation_scorecard_tab,
        )

        render_validation_scorecard_tab(st_module=st_module)

    # ── Scoring overview ─────────────────────────────────────────────────
    st_module.subheader("Three steps")

    col1, col2, col3 = st_module.columns(3)
    with col1:
        st_module.markdown(
            "**1. Direct effect**\n\n"
            "What the change brings in or costs if nobody changes what they do. "
            "For an income tax rate:\n\n"
            "`Direct effect = Rate change x Income above the threshold`\n\n"
            "Only income *above* the threshold counts. A filer with \\$500K of "
            "income and a \\$400K threshold has \\$100K above it.\n\n"
            "About 70% of a tax year's change in rates arrives in the fiscal year of the "
            "same number, and the rest in the next one."
        )
    with col2:
        st_module.markdown(
            "**2. Response**\n\n"
            "People report less income when its tax rate goes up and more when it "
            "goes down, which takes back part of the direct effect. For an income "
            "tax rate:\n\n"
            "`Response = Direct effect x ETI x w`\n\n"
            "The elasticity of taxable income (ETI) is **0.25** ([Saez et al. 2012]"
            "(https://eml.berkeley.edu/~saez/saez-slemrod-giertzJEL12.pdf)) for people "
            "in the top bracket and 0.03 for everybody else ([Joint Committee on "
            "Taxation 2017](https://www.jct.gov/getattachment/a551a96e-ff70-41d2"
            "-b583-23217d5ac433/x-2-17-4967.pdf)). The "
            "weight *w* depends on the tax rate, on how far incomes reach past the "
            "threshold and on how many people are in the top bracket: about 0.15 for a "
            "change at every income, and 0.76 above \\$400,000. Other kinds of proposal "
            "have rules of their own."
        )
    with col3:
        st_module.markdown(
            "**3. The wider economy** *(optional)*\n\n"
            "A change in the deficit moves output, jobs and interest rates, and "
            "those move revenue and interest costs. The dynamic view adds this up "
            "beside the score and never replaces it.\n\n"
            "It follows responses that CBO has published."
        )

    # ── Data sources ─────────────────────────────────────────────────────
    st_module.markdown("---")
    st_module.subheader("Data sources")

    d1, d2, d3 = st_module.columns(3)
    with d1:
        try:
            from fiscal_model.data.irs_soi import IRSSOIData

            _soi_years = sorted(IRSSOIData().get_data_years_available())
            soi_years_label = ", ".join(str(y) for y in _soi_years) or "2021, 2022"
        except Exception:
            soi_years_label = "2021, 2022"
        st_module.markdown(
            "**IRS Statistics of Income**\n\n"
            "How many returns there are at each level of income, and the income, "
            "deductions, capital gains and tax on them.\n\n"
            f"*Years of the two main tables, 1.1 and 3.3:* {soi_years_label}  \n"
            "*Source:* [irs.gov/statistics](https://www.irs.gov/statistics/"
            "soi-tax-stats-individual-income-tax-statistics)"
        )
    with d2:
        st_module.markdown(
            "**CBO baseline projections**\n\n"
            "Ten years of revenue, spending, deficits and the economy under current "
            "law. Most proposals are measured against them.\n\n"
            "*Source:* [The Budget and Economic Outlook: 2026 to 2036]"
            "(https://www.cbo.gov/publication/62105)"
        )
    with d3:
        st_module.markdown(
            "**FRED**\n\n"
            "GDP and other indicators from the Federal Reserve Bank of St. Louis. "
            "They feed the Ask page and the data status panel. No score uses "
            "them.\n\n"
            "*Source:* [fred.stlouisfed.org](https://fred.stlouisfed.org)"
        )

    # ── Key parameters ───────────────────────────────────────────────────
    st_module.markdown("---")
    st_module.subheader("Key parameters and their sources")

    st_module.markdown(
        "The table names each value's source and says so where there is none. The "
        f"[Parameters page]({_SITE}/parameters) of the new site lists the rest, with "
        "notes on each."
    )
    st_module.markdown(escape_markdown_dollars(_parameter_table()))

    # ── Worked examples ──────────────────────────────────────────────────
    st_module.markdown("---")
    st_module.subheader("Worked examples")
    st_module.markdown(
        "The first example follows a rate increase through the steps above. The second "
        "is a proposal whose costs are repeated from published estimates."
    )

    # ── Example 1: income tax rate change ────────────────────────────────
    with st_module.expander("Example 1 — 2.6 more points on income above \\$400,000"):
        st_module.markdown(
            "This is how the calculator raises the top income tax rate to 39.6%. The "
            "amounts change whenever the data do, so this example gives only the "
            f"steps. The new site shows them with [the current score]"
            f"({_SITE}/explore/top-rate-39-6#math)."
        )

        st_module.markdown("#### Step 1 — Direct effect")
        st_module.markdown(
            "Only the part of each filer's income above the threshold is taxed at the "
            "higher rate:"
        )
        st_module.latex(
            r"\Delta R_{\text{direct}} = \Delta\tau \times (\bar{Y} - T) \times N"
        )
        st_module.markdown(
            r"Here $\Delta\tau$ is the rate change, $T$ is the threshold, $N$ is the "
            r"number of filers above it, and $\bar{Y}$ is their average taxable income, "
            r"without the capital gains and dividends that are taxed at lower rates. "
            r"CBO projects how much income each tax bracket holds in each year of the "
            r"window. The latest IRS returns say how that income is spread inside a bracket."
        )

        st_module.markdown("#### Step 2 — Response")
        st_module.markdown(
            "The elasticity of taxable income says how much less income people report "
            "when they keep less of each extra dollar:"
        )
        st_module.latex(
            r"\varepsilon = \frac{\partial \ln(\text{taxable income})}"
            r"{\partial \ln(1 - \tau)}"
        )
        st_module.markdown(
            "For a small rate change, the revenue lost this way is a fixed share of the "
            "direct effect ([Saez, Slemrod and Giertz 2012]"
            "(https://eml.berkeley.edu/~saez/saez-slemrod-giertzJEL12.pdf), equation 3):"
        )
        st_module.latex(
            r"\Delta R_{\text{response}} = -\varepsilon \, w \, "
            r"\Delta R_{\text{direct}}, \qquad "
            r"w = \frac{\tau}{1 - \tau} \times \frac{\bar{Y}}{\bar{Y} - T}"
        )
        st_module.markdown(
            "People below the top bracket count at 12% in *w*, because their elasticity is "
            "0.03. Above \\$400,000 the weight *w* is about 0.76. With an elasticity of 0.25, "
            "the response takes back a little under a fifth of the direct effect."
        )

        st_module.markdown("#### Step 3 — The score")
        st_module.markdown(
            "The score is the two added up over ten years. The first table under "
            "*How close the scores come to published ones* below compares the calculator "
            "with Treasury's estimate of a 39.6% top rate, on the law Treasury used."
        )

    # ── Example 2: extending the 2017 tax law ─────────────────────────────
    first = live_first_year()
    with st_module.expander(
        f"Example 2 — Extending the 2017 tax law ({first}–{first + 9})"
    ):
        st_module.markdown(
            "The Tax Cuts and Jobs Act of 2017 cut individual taxes through 2025. The "
            "July 2025 law has since made those cuts permanent, so this example measures "
            "the extension against the law as it stood before that."
        )
        st_module.markdown("#### Step 1 — Two laws on the same tax returns")
        st_module.markdown(
            "The calculator takes the IRS's tax returns of 2023, grouped by income and filing "
            "status. Their number and their incomes grow as CBO projected in January 2025, "
            "the last projection that still has the older law in it. For every tax year it "
            "works out each group's income tax under the law that would have come back, and "
            "again after each part of the 2017 law is put in place. Every return takes the "
            "larger of the standard and the itemized deductions and pays the higher of the "
            "regular and the minimum tax."
        )

        st_module.markdown("#### Step 2 — One part on top of the other")
        st_module.markdown(
            "A part costs the difference between two steps. The order is the one CBO used, as "
            "the Congressional Research Service lists it "
            "([R48286](https://www.congress.gov/crs_external_products/R/PDF/R48286/R48286.6.pdf)). "
            "Another order would split the total differently. The larger estate tax exemption "
            "comes from CBO's estate and gift receipts and the Tax Policy Center's counts of "
            "taxable estates."
        )
        st_module.markdown(_tcja_parts_table())
        st_module.markdown(
            "Only the lower rates change how much income people report, by the rule of "
            "Example 1. The other parts have no response."
        )

        st_module.markdown("#### Step 3 — When the money arrives")
        st_module.markdown(
            "A tax year's money comes in over two fiscal years. Each part has the split that "
            "the Joint Committee on Taxation's table for the 2017 law shows "
            "([JCX-67-17](https://www.jct.gov/publications/2017/jcx-67-17/))."
        )

        st_module.markdown("#### Step 4 — What is left out")
        st_module.markdown(
            "A few small provisions for individuals are missing, among them the lower limit on "
            "mortgages and the limit on business losses. The \\$4.6 trillion often quoted for "
            "this law also counts \\$605B of interest on the added debt, which no other score "
            "here includes, and \\$550B of business provisions, which this proposal does not "
            "extend."
        )

        st_module.markdown("#### Without the SALT cap")
        st_module.markdown(
            "For the version without the cap on state and local tax deductions, the returns "
            "are taxed once more with the state and local taxes of 2023 counted in full."
        )

    # ── Capital gains detail ─────────────────────────────────────────────
    st_module.markdown("---")
    with st_module.expander("Capital gains methodology"):
        st_module.markdown(
            "A capital gain is taxed only when the asset is sold, so people can wait, or "
            "sell early, when the rate changes. The calculator lets the gains people "
            "report fall as the rate rises:"
        )
        st_module.latex(
            r"G_1 = G_0 \times e^{-b\,(\tau_1 - \tau_0)}, \qquad "
            r"b = \frac{\text{elasticity}}{0.22}"
        )
        st_module.markdown(
            "- The lasting elasticity is **0.72**, measured at a tax rate of 22%.\n"
            "- In the first year only, another **1.20** applies to the gains whose "
            "timing people can choose.\n"
            "- Under current law the tax on a gain disappears when the owner dies, which "
            "rewards waiting. When a proposal taxes gains at death, the calculator "
            "divides the elasticity by about 1.44.\n\n"
            "**Sources:** The lasting elasticity is the Treasury's, as reported in "
            "[Congressional Research Service report R41364]"
            "(https://www.everycrsreport.com/reports/R41364.html), Table 1. The one for the "
            "first year is an assumption. Its size is from [Dowd, McClelland and "
            "Muthitacharoen (2015)]"
            "(https://ideas.repec.org/a/ntj/journl/v68y2015i3p511-544.html), who measure the "
            "response to a tax rate that changes for one year. The form of the equation is "
            "from [report R48562](https://www.everycrsreport.com/reports/R48562.html). The new "
            f"site has [the full method]({_SITE}/methods#ref-capital_gains)."
        )

    # ── Dynamic scoring detail ───────────────────────────────────────────
    with st_module.expander("Dynamic scoring methodology"):
        st_module.markdown(
            "The dynamic view stands beside the conventional score and never changes "
            "it. It works through responses that the Congressional Budget Office has "
            "published, step by step. "
            f"[The new site's Methods page]({_SITE}/methods) lists every number with its "
            "source and sets the result beside three of CBO's own estimates.\n\n"
            "1. Part of the money is spent, and output follows demand for a while. A dollar "
            "of extra demand adds **0.97** of a dollar to output in the same quarter and "
            "**0.50** over two years. After five years nothing of this is left.\n"
            "2. A tax that changes what people keep of their pay changes how much they work.\n"
            "3. More debt raises interest rates, and higher rates lower investment.\n"
            "4. Each extra dollar of output brings in 17 cents of revenue.\n"
            "5. Interest rates change what the debt that is there anyway costs, and added "
            "debt costs interest too. So dynamic total = conventional score - revenue "
            "feedback + interest on existing debt + interest on added debt.\n\n"
            "The settings offer a simple multiplier too (spending 1.0, taxes -0.5).\n\n"
            "**See also:** the Yale Budget Lab, which [runs FRB/US itself]"
            "(https://budgetlab.yale.edu/research/"
            "dynamic-scoring-using-frbus-macroeconomic-model)."
        )

    # ── Distributional analysis ──────────────────────────────────────────
    with st_module.expander("Distributional analysis methodology"):
        st_module.markdown(
            "The \"Who pays\" tables split a tax change across income groups.\n\n"
            "**Income groups:**\n"
            "- Five groups, cut at \\$35,000, \\$65,000, \\$105,000 and \\$170,000\n"
            "- Ten groups, cut at fixed amounts in the same way\n"
            "- The Joint Committee on Taxation's classes, from under \\$10,000 to "
            "\\$1 million and over\n"
            "- A closer look at the top, up to the highest 0.1%\n\n"
            "Fixed cuts mean that these groups do not hold equal numbers of people. The "
            "new site's fifths and tenths do.\n\n"
            "**For each group:**\n"
            "- Average tax change (\\$), and as a share of income\n"
            "- Share of the whole change\n"
            "- Share of returns that pay more or less, where returns are counted one by "
            "one\n"
            "- Change in the average tax rate (points)\n\n"
            "**Published tables:** extending the 2017 tax law uses the "
            "Treasury's table, and a corporate rate change uses the Joint "
            "Committee on Taxation's.\n\n"
            "**Validation:** the household calculation is compared with six "
            "published tables further down this page."
        )

    # ── Uncertainty ──────────────────────────────────────────────────────
    with st_module.expander("Uncertainty methodology"):
        st_module.markdown(
            "**Error range.** Beside some scores the app shows how far the calculator "
            "has been from published scores of the same kind of policy: the average gap "
            "and the largest one. Where too few comparable policies have been tested, "
            "it shows no range and says why.\n\n"
            "**Low and high estimates.** The cumulative chart and the CSV file carry a "
            "low and a high figure. The distance from the score starts at 10% of the "
            "year's effect and grows by 2 points a year. A tax change gets 1.2 times "
            "that share and a spending change 0.8 times. The side where the deficit is "
            "higher then gets 1.1 times the result, and the other side 0.9 times. A "
            "package adds up its parts. These shares are this calculator's own "
            "assumptions and do not measure accuracy.\n\n"
            "**What makes a score uncertain:**\n"
            "1. The economy may not follow CBO's projection.\n"
            "2. People may respond more or less than assumed. The best long-run "
            "estimates of the ETI run from about 0.12 to 0.40, and the calculator uses "
            "0.25.\n"
            "3. Models of the wider economy give very different answers.\n"
            "4. IRS data come out about two years late."
        )

    # ── Validation ───────────────────────────────────────────────────────
    st_module.markdown("---")
    st_module.subheader("How close the scores come to published ones")

    st_module.markdown(
        "The comparisons come in **three kinds that answer different questions**, so "
        f"they are never averaged together. The [Audit page]({_SITE}/audit) of the new "
        "site has every one of them."
    )

    st_module.markdown(
        "**Option checks.** Standard options from CBO and Treasury and parts of enacted "
        "laws, each written down with its source before the calculator first scored it. "
        "No amount was set to reach their figures. Their misses were studied to improve "
        "the calculator, so they are a practice set and no blind test."
    )
    st_module.markdown(
        _evidence_table("Option check", _OPTION_CHECK_ROWS) + "\n" + _option_check_note()
    )

    st_module.markdown(
        "**Real-policy checks.** Proposals, tariffs and laws that are worked out from "
        "data and published inputs and then compared with a published score, so the gap "
        "says something about the calculator."
    )
    st_module.markdown(
        _evidence_table("Real-policy check", _REAL_POLICY_ROWS, bold_error=True)
    )

    st_module.markdown(
        "**Tuned to match.** The amount was set from an existing figure for the policy, "
        "or repeats published amounts. How close these come *says nothing about "
        "accuracy*."
    )
    st_module.markdown(_evidence_table("Tuned to match", _TUNED_ROWS))

    # ── The "Who pays" calculation ────────────────────────────────────────
    st_module.markdown('#### The "Who pays" calculation against published tables')
    st_module.caption(
        "Each row runs the two laws a published table compares over the household "
        "file, and compares the shares of the change group by group. Gaps are in "
        "points of the whole change, and a plus gives the group too much. Groups "
        "are matched by counting down from the highest incomes. Extending the "
        "2017 tax law and changing the corporate rate show a published table as "
        "it stands, so there is nothing of the calculator's in them to test."
    )
    st_module.markdown(escape_markdown_dollars(_distribution_test_table()))

    # ── Limitations ──────────────────────────────────────────────────────
    st_module.markdown("---")
    st_module.subheader("Known limitations")

    st_module.markdown(
        "1. **Scores use grouped IRS data**, not individual tax returns, so "
        "interactions between provisions (e.g., AMT + SALT + CTC phase-outs) "
        "are approximated. The \"Who pays\" tables and the scores of the child credit "
        "and the earned income credit do use a household file.\n"
        "2. **Corporate tax** — businesses that would change to or from the "
        "corporate form are left out, and so are differences between companies.\n"
        "3. **States** — ten states are covered, without local income taxes, state "
        "credits or most state adjustments.\n"
        "4. **Tariffs** — the list of the tariffs in force is kept by hand. The "
        "archived proposals are a change from the tariffs of 2024 instead.\n"
        "5. **The wider economy** — a chain of published responses stands in for a full "
        "model. Beside three of CBO's own estimates it has the right sign each time, but "
        "it misses their size.\n"
        "6. **Data lag** — IRS data come out about two years late, so the spread of "
        "incomes may have changed since."
    )

    # ── Textbook reference ─────────────────────────────────────────────
    st_module.markdown("---")
    st_module.subheader("Textbook reference")
    st_module.markdown(
        "This calculator accompanies *Modern Public Economics: Theory, "
        "Evidence, and Policy*. Relevant chapters:\n\n"
        f"- [Optimal Taxation (Ch 16)]({TEXTBOOK_LINKS['optimal_taxation']})"
        " — theory of efficient tax design\n"
        f"- [Personal Income Tax (Ch 18)]({TEXTBOOK_LINKS['income_tax']})"
        " — income tax, labor supply, tax expenditures\n"
        f"- [Corporate Tax (Ch 19)]({TEXTBOOK_LINKS['corporate_tax']})"
        " — corporate tax incidence and reform\n"
        f"- [The Federal Budget (Ch 22)]({TEXTBOOK_LINKS['federal_budget']})"
        " — CBO scoring, reconciliation, budget process\n"
        f"- [Fiscal Sustainability (Ch 25)]"
        f"({TEXTBOOK_LINKS['fiscal_sustainability']})"
        " — deficits, multipliers, debt dynamics"
    )

    # ── References ───────────────────────────────────────────────────────
    st_module.markdown("---")
    with st_module.expander("Full references"):
        st_module.markdown(
            "1. Saez, E., Slemrod, J., & Giertz, S.H. (2012). \"The Elasticity "
            "of Taxable Income with Respect to Marginal Tax Rates: A Critical "
            "Review.\" *Journal of Economic Literature*, 50(1), 3-50.\n"
            "2. Dowd, T., McClelland, R., & Muthitacharoen, A. (2015). \"New "
            "Evidence on the Tax Elasticity of Capital Gains.\" *National Tax "
            "Journal*, 68(3), 511-544.\n"
            "3. CBO (2014). [How CBO Analyzes the Effects of Changes in Federal "
            "Fiscal Policies on the Economy](https://www.cbo.gov/publication/49494).\n"
            "4. CBO (2026). [The Budget and Economic Outlook: 2026 to 2036]"
            "(https://www.cbo.gov/publication/62105).\n"
            "5. JCT (2017). [The Joint Committee on Taxation Revenue Estimating "
            "Process](https://www.jct.gov/getattachment/"
            "be0f945b-9749-45f7-b858-7b42f5674152/"
            "Revenue-Estimating-Process-January-2017-4969.pdf).\n"
            "6. IRS Statistics of Income: [irs.gov/statistics]"
            "(https://www.irs.gov/statistics/soi-tax-stats-individual-income-tax-statistics)."
        )
