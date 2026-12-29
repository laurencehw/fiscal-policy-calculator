"""About — what this is, who made it, how to read it (``/about``).

A static page: standard chrome, five Markdown sections, standard footer. The
only interactive element is the ``st.page_link`` to Methodology, which the
"How to read the numbers" section points at.

Two repo-wide Markdown guards apply to every string below
(``tests/test_tilde_rendering.py``, ``tests/test_dollar_rendering.py``): a
``~`` before a number must reach Streamlit as ``\\~`` or it opens a
strikethrough span, and two unescaped ``$`` in one string can be parsed as
inline math. The accuracy figures here are exact percents with no leading
tilde; the page carries no currency at all.
"""

from __future__ import annotations

from typing import Any

from components.chrome import page_link, render_chrome, render_page_footer
from fiscal_model.ui.helpers import TEXTBOOK_HOME
from fiscal_model.validation import current_evidence

PAGE_TITLE = "About"
URL_PATH = "about"

APP_URL = "https://fiscal-policy-calculator.streamlit.app"
REPO_URL = "https://github.com/laurencehw/fiscal-policy-calculator"
SA_POLICY_SPACE_URL = "https://sa-policy-space.vercel.app"
LINKEDIN_URL = "https://www.linkedin.com/in/laurence-w-764b562"
CONTACT_EMAIL = "laurence@lwilsesamson.com"

_ABOUT_THIS_CALCULATOR = """### About this calculator

This calculator estimates the ten-year budgetary and economic effects of U.S.
tax and spending proposals — what a policy costs, who bears it, and how
confident anyone should be in that number. It grew out of teaching public
economics: the official scores from CBO, JCT and Treasury are the gold
standard, but they arrive as finished verdicts, and the machinery behind them
stays out of view. This tool opens the machinery. Every result names its data
and its method and says what stands beside it: a published score that played no
part in the estimate, one that the amount was set from, or none. It is also a
companion to the *Public Economics* textbook, and, through
**Build → Start from your values**, an attempt at a bridge between public
finance as practiced and everyone who arrives thinking in commitments rather
than instruments."""

_WHO_MADE_IT = f"""### Who made it

Laurence Wilse-Samson. I am an economist (PhD, Columbia) at NYU's Wagner
School of Public Service, based in New York. This is a personal research
project; the views and the modeling choices are my own and do not represent
the positions of any employer. Also by me: [SA Policy Space]({SA_POLICY_SPACE_URL}),
a tracker of policy ideas in the South African parliament, and the
[Public Economics]({TEXTBOOK_HOME}) textbook this app accompanies."""

def _how_to_read() -> str:
    """The accuracy section, with figures read from the generated evidence report.

    The figures used to be typed here and went stale when PR #173 moved the
    option checks (this page kept printing 18.0% and "35/44" after they read
    15.2% and 36/44). They now come from
    ``fiscal_model/data_files/validation/current_evidence.json``, which a test
    recomputes; if it cannot be read the section says less rather than guess.

    Exact percents, no leading tilde: an unescaped ``~`` before a number pairs
    with the next one and strikes the paragraph through.
    """
    options = current_evidence.out_of_sample()
    tuned = current_evidence.calibrated("fitted")
    worked_out = current_evidence.calibrated("reconstruction")
    span = current_evidence.class_mean_range()
    if options and tuned and worked_out and span:
        lowest, highest = span
        tuned_clause = f" ({tuned['mean_abs_error']}% off on average over {tuned['n']})"
        worked_out_clause = (
            f" ({worked_out['mean_abs_error']}% off on average over {worked_out['n']})"
        )
        options_clause = (
            f" ({options['mean_abs_error']}% off on average and "
            f"{options['median_abs_error']}% in the middle case over {options['n']}; "
            f"{options['within_15pct']}/{options['n']} within 15%, "
            f"{options['within_25pct']}/{options['n']} within 25%; and by kind of policy "
            f"from {lowest['mean_abs_error']}% for {lowest['label']} to "
            f"{highest['mean_abs_error']}% for {highest['label']})"
        )
    else:
        tuned_clause = worked_out_clause = ""
        options_clause = " (the gap differs by kind of policy, and the Methodology page lists it)"
    return f"""### How to read the numbers

The comparisons with published scores come in three kinds that are never averaged
together. *Option checks* are standard options and parts of laws, written down with
their source before the calculator first scored them{options_clause}. Their misses
were studied to improve it, so they are a practice set and no blind test.
*Real-policy checks* are worked out from data and published inputs and then compared
with a score of the same policy{worked_out_clause}. Figures *tuned to match* take
their amount from an existing figure for the policy, so how close they come is not a
test{tuned_clause}. The **Methodology** page has the parameters, the elasticities and
the comparisons, and the data-status pill at the top of every page shows the CBO and
IRS vintages behind the current session. Treat every figure as an estimate with a
stated source. None of them is an official score."""


_HOW_TO_READ = _how_to_read()

_CONTACT_AND_LINKS = f"""### Contact and links

Email [{CONTACT_EMAIL}](mailto:{CONTACT_EMAIL}) ·
[GitHub — source code]({REPO_URL}) ·
[Public Economics textbook]({TEXTBOOK_HOME}) ·
[SA Policy Space]({SA_POLICY_SPACE_URL}) ·
[LinkedIn]({LINKEDIN_URL})"""

_LICENSE = f"""### License

Code is released under the MIT License; written content under CC BY 4.0.
Please cite the app as *Wilse-Samson, L. (2026). Fiscal Policy Impact
Calculator.* with the URL: <{APP_URL}>"""

#: The five sections, in render order. Exported so the page test can assert
#: the set of headings without re-deriving them from the rendered output.
SECTIONS: tuple[str, ...] = (
    _ABOUT_THIS_CALCULATOR,
    _WHO_MADE_IT,
    _HOW_TO_READ,
    _CONTACT_AND_LINKS,
    _LICENSE,
)


def render(st_module: Any, deps: Any, app_root: Any = None) -> None:
    """Render the About surface."""
    del app_root
    render_chrome(st_module=st_module, deps=deps)

    st_module.markdown(_ABOUT_THIS_CALCULATOR)
    st_module.markdown(_WHO_MADE_IT)
    # Built per render rather than read from the import-time constant, so the
    # figures are whatever the evidence report says now (the read is cached).
    st_module.markdown(_how_to_read())
    page_link(st_module, "methodology", label="Methodology")
    st_module.markdown(_CONTACT_AND_LINKS)
    st_module.markdown(_LICENSE)

    render_page_footer(st_module)
