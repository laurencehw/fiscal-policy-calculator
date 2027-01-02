"""
Transcribed primary sources for the calibrated validation benchmarks.

Phase E of ``planning/VALIDATION_EXPANSION.md`` §5.1 labelled every calibrated
target ``line_item`` / ``secondhand`` / ``model_estimate`` / ``unclassified``
but deliberately stopped short of the actual work: *promoting a* ``secondhand``
*target to* ``line_item`` *requires someone to open the document and transcribe
the row.* This module is that transcription, and it is the single place the
scorecard reads benchmark provenance from.

What a row asserts
------------------
A :class:`BenchmarkSource` with ``provenance="line_item"`` asserts that a human
(or an agent acting under instruction to quote verbatim) opened ``url``, found
``table`` / ``row`` on ``page``, and read ``published_10yr_billions`` there —
and that the figure agrees with the target the repository carries.

``provenance="line_item_differs"`` asserts the same transcription but records a
**disagreement**. Two kinds of disagreement live under this one label, and a
row says which:

* the usual kind, a transcribed *figure* that differs from the repository's
  target. The target is not silently moved: retuning a calibrated module to a
  newly transcribed number changes model output and is an owner decision, not
  a bookkeeping one. The disagreement is carried on the scorecard entry as
  ``official_10yr_billions_line_item`` and reported in ``docs/VALIDATION.md``.
* the kind ``scope_differs`` names: the figure is right and the *reform it
  prices* is not the one the module builds. ``biden_corporate_28`` is the
  case that forced the distinction — Treasury's published $1,349,941M is the
  figure this repository carries to within rounding, and since the FY2023
  edition that row has scored a GILTI effective-rate step alongside the
  statutory rate while the factory scored against it sets
  ``gilti_rate_change=0.0``. Calling that ``line_item`` would assert an
  agreement the documents do not support.

A ``line_item_differs`` row must carry at least one of the two: a figure gap
wider than :data:`CONFIRMATION_TOLERANCE_PCT`, or a filled ``scope_differs``.
``test_line_item_differs_carries_the_published_figure`` enforces it, so the
label can never mean "something is wrong here, unspecified".

``provenance="secondhand"`` after this pass means the search happened and
failed: ``searched`` records what was looked for, so the next person does not
repeat it.

``provenance="model_estimate"`` means the record's own source says there is no
published score. Those entries are illustrations and are excluded from every
headline count.

Where the line is drawn
-----------------------
"Agrees" means within :data:`CONFIRMATION_TOLERANCE_PCT` of the published
figure. Anything wider is ``line_item_differs``, however small the modelling
consequence; the point of the pass is that the gap is *stated*, not that it is
negligible. And ``line_item_differs`` is reserved for a source scoring the
**same policy definition**: where the primary document scores a materially
different instrument (a different rate, a different base, a bundle), the record
stays ``secondhand`` and ``searched`` names the nearest published row instead.
Calling a different policy's number "the line item" would be worse than having
no citation at all.

Sign convention
---------------
``published_10yr_billions`` uses the repository's convention — **positive
increases the deficit, negative reduces it** — even when the source publishes
the opposite sign (CBO's options volume tabulates savings as positive, and the
Green Book tabulates revenue gains as positive). The ``row`` text quotes the
source's own label so the flip is checkable.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .provenance import (
    LINE_ITEM,
    LINE_ITEM_DIFFERS,
    MODEL_ESTIMATE,
    PROVENANCE_LEVELS,
    SECONDHAND,
)

#: How far a transcribed figure may sit from the repository's target and still
#: count as confirming it, rather than disagreeing with it.
#:
#: 1.5% is where the observed gap distribution splits: every target that is
#: plainly its published figure rounded lands at or under 1.02% ($1,347B for a
#: published $1,349.9B; $220B for $222.2B; $322B for $322.5B; $167B for
#: $166.9B), and the nearest genuine disagreement is 2.5%. The threshold is
#: deliberately not load-bearing — ``published_10yr_billions`` records the
#: transcribed figure on *every* sourced row, confirming or not, so a reader
#: who prefers a different cut can apply it.
CONFIRMATION_TOLERANCE_PCT = 1.5


@dataclass(frozen=True)
class BenchmarkSource:
    """One benchmark's transcribed provenance.

    Attributes:
        policy_id: Scorecard entry this describes.
        provenance: One of :data:`~.provenance.PROVENANCE_LEVELS`.
        document: Full document title, as published.
        publisher: Issuing organization.
        url: Deep link to the document (required for the transcribed labels).
        date: Publication date, ``YYYY-MM`` where the document states a month.
        table: Table name/number the row sits in.
        row: The row label, quoted from the source.
        page: Page reference, e.g. ``"report p. 73; PDF p. 79"``.
        window: The budget window the published figure covers.
        published_10yr_billions: The figure as transcribed, in the repository's
            sign convention. ``None`` when nothing was locatable.
        also_printed_10yr_billions: Other amounts the same source prints for
            the same policy, such as other organizations' estimates in one
            table. A comparison may use any of them.
        prints_only_a_range: True when the document gives a range for the
            policy and no single figure. ``published_10yr_billions`` is then
            the smaller end, which the comparison uses, and
            ``also_printed_10yr_billions`` holds the larger one.
        note: What the transcription established, including any difference
            between the source's policy definition and the module's.
        searched: For ``secondhand`` rows, what was searched and not found.
        scope_differs: What the published row prices that the module's shape
            does not, or the reverse. Set on a ``line_item_differs`` row whose
            *figure* agrees with the carried target: the disagreement is in
            the reform, not the number, and without this field such a row
            would be indistinguishable from a confirmation. One sentence,
            naming the mechanism.
        offsetting_gaps: Set where a small gap is known to be the sum of larger
            ones of both signs. Whole sentences for a reader, shown beside the gap.
    """

    policy_id: str
    provenance: str
    document: str = ""
    publisher: str = ""
    url: str | None = None
    date: str | None = None
    table: str | None = None
    row: str | None = None
    page: str | None = None
    window: str | None = None
    published_10yr_billions: float | None = None
    also_printed_10yr_billions: tuple[float, ...] = ()
    prints_only_a_range: bool = False
    note: str = ""
    searched: str = ""
    scope_differs: str = ""
    offsetting_gaps: str = ""
    #: Other published figures for the same policy, kept so a reader can see
    #: the spread rather than only the one this repository happened to pick.
    alternatives: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if self.provenance not in PROVENANCE_LEVELS:
            raise ValueError(
                f"{self.policy_id}: unknown provenance {self.provenance!r}"
            )
        if self.provenance in (LINE_ITEM, LINE_ITEM_DIFFERS):
            # ``row`` is in the list deliberately: a transcription that names a
            # table but not the row inside it cannot be checked, which is the
            # whole thing this label is asserting.
            missing = [
                name
                for name in ("url", "date", "table", "row", "page")
                if not getattr(self, name)
            ]
            if missing:
                raise ValueError(
                    f"{self.policy_id}: a transcribed benchmark must cite its "
                    f"document; missing {', '.join(missing)}"
                )
            if self.published_10yr_billions is None:
                raise ValueError(
                    f"{self.policy_id}: a transcribed benchmark must record the "
                    "figure it read"
                )
        if self.prints_only_a_range:
            near, others = self.published_10yr_billions, self.also_printed_10yr_billions
            if near is None or len(others) != 1 or abs(near) >= abs(others[0]):
                raise ValueError(
                    f"{self.policy_id}: a source that prints only a range must record "
                    "both ends of it, the smaller effect as the published figure"
                )
        if self.provenance == SECONDHAND and not self.searched:
            raise ValueError(
                f"{self.policy_id}: a target left secondhand after the Phase E "
                "pass must record what was searched"
            )
        if self.scope_differs and self.provenance != LINE_ITEM_DIFFERS:
            # A confirmed line item that also declares a scope difference is
            # confirming something the module does not build, which is the one
            # thing this registry must never say quietly.
            raise ValueError(
                f"{self.policy_id}: scope_differs is only meaningful on a "
                f"{LINE_ITEM_DIFFERS} row, not on {self.provenance!r}"
            )

    @property
    def published_range(self) -> tuple[float, float] | None:
        """Both ends, smaller effect first, where a range is all the document prints.

        A surface that prints ``published_10yr_billions`` alone would show one end
        of the range as if it were somebody's score.
        """
        if not self.prints_only_a_range or self.published_10yr_billions is None:
            return None
        return self.published_10yr_billions, self.also_printed_10yr_billions[0]


def _index(sources: tuple[BenchmarkSource, ...]) -> dict[str, BenchmarkSource]:
    by_id: dict[str, BenchmarkSource] = {}
    for source in sources:
        if source.policy_id in by_id:
            raise ValueError(f"duplicate benchmark source: {source.policy_id}")
        by_id[source.policy_id] = source
    return by_id


# Shared document handles, so a URL or a page reference is written once.
_CBO_OPTIONS = "CBO, Options for Reducing the Deficit: 2025 to 2034"
_CBO_OPTIONS_URL = "https://www.cbo.gov/publication/60557"
_CBO_OPTIONS_DATE = "2024-12"
_CBO_OPTIONS_WINDOW = "FY2025-2034"

_TARIFF_TRACKER_DOCUMENT = (
    "Tax Foundation, 'Trump Tariffs: Tracking the Economic Impact of the Trump "
    "Trade War' (a page that is kept up to date; read at its version of 23 "
    "November 2026)"
)
_TARIFF_TRACKER_URL = (
    "https://taxfoundation.org/research/all/federal/trump-tariffs-trade-war/"
)
_TARIFF_TRACKER_TABLE = (
    "Table 5, 'Detailed Tariff Revenue Estimates', column 'Conventional Revenue, "
    "2026-2035 in Billions'"
)

_GREEN_BOOK_FY2025 = (
    "U.S. Treasury, General Explanations of the Administration's Fiscal Year "
    "2025 Revenue Proposals (Green Book)"
)
_GREEN_BOOK_FY2025_URL = (
    "https://home.treasury.gov/system/files/131/General-Explanations-FY2025.pdf"
)
_GREEN_BOOK_FY2022 = (
    "U.S. Treasury, General Explanations of the Administration's Fiscal Year "
    "2022 Revenue Proposals (Green Book)"
)
_GREEN_BOOK_FY2022_URL = (
    "https://home.treasury.gov/system/files/131/General-Explanations-FY2022.pdf"
)
_GREEN_BOOK_TABLE = "Table of Revenue Estimates (the volume's only table)"
_TREASURY = "U.S. Treasury, Office of Tax Analysis"

# CBO's own site is served behind a bot challenge that returns HTTP 403 to
# every non-browser client, so several CBO figures below were transcribed from
# a *published document that quotes the CBO table verbatim* — usually a CRS
# report, which names the CBO publication it is transcribing in its own source
# note. Those rows say so in their ``note``; the citation is to what was
# actually read, never to a PDF nobody opened.
_CRS_TCJA_EXTENSION = (
    "Congressional Research Service, R48286, 'Expiring Provisions of "
    "P.L. 115-97 (the Tax Cuts and Jobs Act): Economic Issues'"
)
_CRS_TCJA_EXTENSION_URL = (
    "https://www.congress.gov/crs_external_products/R/HTML/R48286.web.html"
)
_JCX_35_25 = (
    "Joint Committee on Taxation, Estimated Revenue Effects Relative to the "
    "Present Law Baseline of the Tax Provisions in 'Title VII - Finance' of the "
    "Substitute Legislation as Passed by the Senate to Provide for "
    "Reconciliation of the Fiscal Year 2025 Budget, JCX-35-25"
)
_JCX_35_25_URL = (
    "https://www.jct.gov/getattachment/eb21dc77-6439-4fc3-8f5d-fc23a8c377e0/"
    "x-35-25.pdf"
)
_JCT = "Joint Committee on Taxation"
_JCX_35_25_DATE = "2025-07"
_JCX_35_25_WINDOW = "FY2025-2034"
#: JCX-35-25 is one continuous revenue table; the chapter heading is the only
#: sub-division it prints, so it is what identifies where a row sits.
def _jcx_table(chapter: str) -> str:
    return (
        f"Estimated revenue effects table (the document's single table), "
        f"{chapter}"
    )


_CRS_TCJA_TABLE = (
    "Table 1, 'Revenue Costs of Extending the TCJA: Major Provisions "
    "(Billions of Dollars)', transcribing CBO, Budgetary Outcomes Under "
    "Alternative Assumptions About Spending and Revenues (8 May 2024, "
    "publication 60114/60271)"
)


_JCX_CH1 = (
    "Ch.1: Providing Permanent Tax Relief for Middle-Class Families and Workers"
)
_JCX_CH3 = (
    "Ch.3: Establishing Certainty and Competitiveness for American Job Creators"
)
_JCX_CH4 = "Ch.4: Investing in American Families, Communities, and Small Businesses"
#: JCT's chapter headings verbatim, as the CSV carries them since PR #76 replaced
#: the truncated "Ch.1 Permanent Tax Relief". The two are pinned to each other by
#: ``test_pl119_21_sources_match_the_transcribed_csv``.
BENCHMARK_SOURCES: tuple[BenchmarkSource, ...] = (
    # ------------------------------------------------------------------
    # Treasury Green Book rows
    # ------------------------------------------------------------------
    BenchmarkSource(
        policy_id="biden_corporate_28",
        provenance=LINE_ITEM_DIFFERS,
        document=_GREEN_BOOK_FY2025,
        publisher=_TREASURY,
        url=_GREEN_BOOK_FY2025_URL,
        date="2024-03",
        table=_GREEN_BOOK_TABLE,
        row="Raise the corporate income tax rate to 28 percent",
        page="report p. 239; PDF p. 247; chapter report p. 2",
        window="FY2025-2034",
        published_10yr_billions=-1_349.9,
        # The rate-only factory (``create_biden_corporate_rate_only``) leaves the
        # tax on foreign income as it is. Treasury's row has had both since the
        # FY2023 edition.
        scope_differs=(
            "Treasury's figure also counts what the higher rate does to the tax on "
            "companies' foreign income, whose effective rate would rise to 14 percent "
            "(report p. 2), and prints no amount without that part. The calculator scores "
            "the higher corporate rate alone."
        ),
        note=(
            "Published $1,349,941 million of revenue over FY2025-2034. The "
            "row carried -$1,347B until 2027-01-01. The "
            "FIGURE agrees and the REFORM does not — see `scope_differs`, and "
            "`planning/memos/CORPORATE_PER_POINT_YIELD.md`, which established "
            "this. The GILTI leg's size is never printed and cannot be "
            "recovered by differencing editions: FY2022 excludes it (the "
            "global minimum tax is a separate $533,503M row), FY2023 is on a "
            "Build Back Better baseline with a 20% GILTI rate, and "
            "FY2024/FY2025 route 21% -> 14% through the corporate row while a "
            "separate $373,919M international row takes 14% -> 21%. So the "
            "error this row reports is measuring a scope mismatch as well as a "
            "fit, and it cannot be split. The row is also an outlier in its "
            "own literature: on its own window Tax Foundation scores the "
            "rate increase alone at -$935.8B, 31% less revenue than Treasury, "
            "and PWBM at -$1,093.0B, 19% less "
            "(data_files/validation/corporate_rate_scores.csv), and the memo's normalized "
            "metric puts Treasury's implied marginal base at 79.5% of the "
            "average base against JCT's 55.9%. Since 2026-12-23 the 28% page is "
            "compared with `corporate_28_current_law` instead."
        ),
        alternatives=(
            "FY2024 Green Book, same row: $1,325,759M (FY2024-2033); "
            "rate + GILTI, like this one.",
            "FY2022 Green Book, same row: $857,817M (FY2022-2031) — THE ONLY "
            "RATE-ONLY Green Book row, and since 2026-09-05 a benchmark in "
            "its own right (`biden_corporate_28_fy2022`).",
            "Tax Foundation, Biden Budget Tax Proposals (21 June 2024) "
            "Table 4: -$935.8B conventional, FY2025-2034, rate only.",
            "PWBM, President Biden's FY2025 Budget Proposal (22 May 2024) "
            "Table 1: -$1,093B conventional, FY2025-2034, rate only.",
        ),
    ),
    BenchmarkSource(
        policy_id="biden_corporate_28_fy2022",
        provenance=LINE_ITEM,
        document=_GREEN_BOOK_FY2022,
        publisher=_TREASURY,
        url=_GREEN_BOOK_FY2022_URL,
        date="2021-05",
        table=_GREEN_BOOK_TABLE,
        row="Raise the corporate income tax rate to 28 percent",
        page="report p. 104; PDF p. 110; chapter report p. 3 / PDF p. 9",
        window="FY2022-2031",
        published_10yr_billions=-857.8,
        note=(
            "Published $857,817 million of revenue over FY2022-2031, read "
            "from Treasury's own PDF; the annual path is 51,127 / 86,182 / "
            "88,059 / 89,385 / 91,784 / 92,065 / 90,730 / 89,357 / 88,798 / "
            "90,330 ($M) and the five-year subtotal 405,537. **The only "
            "rate-only corporate row in any Green Book**: the chapter's "
            "Proposal section is two sentences and the word GILTI does not "
            "appear in it — the global minimum tax is a separate $533,503M "
            "row — where every edition from FY2023 carries the GILTI "
            "effective rate up with the statutory rate. That is what makes it "
            "worth registering beside `biden_corporate_28`: the same reform, "
            "the same factory, a scope that matches the module's shape, and a "
            "per-point yield 36% lower ($122.55B against $192.85B). The "
            "module cannot reproduce that difference and is not fitted to "
            "this row, which is the point. The row's limitations give the "
            "years it is scored on."
        ),
        alternatives=(
            "Tax Foundation, Evaluating Proposals to Increase the Corporate "
            "Tax Rate (24 February 2021) Table 4: -$886.3B conventional over "
            "FY2022-2031, rate only.",
            "PWBM, President Biden's $2.7 Trillion American Jobs Plan "
            "(7 April 2021) Table 1: -$891.6B conventional over FY2022-2031, "
            "rate only. The three houses agree to within 4% on this window, "
            "which they do not on FY2025-2034.",
        ),
    ),
    BenchmarkSource(
        policy_id="biden_eitc_childless",
        provenance=LINE_ITEM,
        document=_GREEN_BOOK_FY2025,
        publisher=_TREASURY,
        url=_GREEN_BOOK_FY2025_URL,
        date="2024-03",
        table=_GREEN_BOOK_TABLE,
        row=(
            "Restore and make permanent the American Rescue Plan expansion of "
            "the earned income tax credit for workers without qualifying "
            "children"
        ),
        page="report p. 242; PDF p. 250",
        window="FY2025-2034",
        published_10yr_billions=162.6,
        note=(
            "Published cost $162,553 million (footnote /3: includes the outlay "
            "effect of the refundable portion). The repository carried $178B, "
            "9.5% higher, from no stated table; the Wave 4 provenance lane "
            "adopted this figure through the ledger "
            "(`biden_eitc_childless.v1` -> `.v2`). The calculator's amount had "
            "been set to the superseded $178B. Since 2026-12-24 it is worked "
            "out worker by worker on the household file "
            "(planning/lanes/REVIEW_older_figures.md)."
        ),
    ),
    BenchmarkSource(
        policy_id="biden_gilti_reform",
        provenance=LINE_ITEM,
        document=_GREEN_BOOK_FY2025,
        publisher=_TREASURY,
        url=_GREEN_BOOK_FY2025_URL,
        date="2024-03",
        table=_GREEN_BOOK_TABLE,
        row=(
            "Revise the global minimum tax regime, limit inversions, and make "
            "related reforms"
        ),
        page="report p. 239; PDF p. 247",
        window="FY2025-2034",
        published_10yr_billions=-373.9,
        note=(
            "Published $373,919 million; the repository carried -$280B, 25% "
            "smaller, with no table behind it, and the Wave 4 provenance lane "
            "adopted this figure through the ledger "
            "(`biden_gilti_reform.v1` -> `.v2`). The proposal text (report "
            "p. 29) confirms the module's shape: QBAI exemption eliminated, "
            "rate to 21%, jurisdiction-by-jurisdiction calculation. The row "
            "title also bundles 'limit inversions, and make related reforms', "
            "which the module does not implement and Treasury does not split, "
            "so the residual is an upper bound on the module's own miss. The "
            "module's settings were chosen to come to the superseded $280B, so "
            "the row is grouped with the tuned ones "
            "(planning/lanes/REVIEW_older_figures.md). No page "
            "shows this row since 2026-12-23. The page scores today's law, "
            "through `foreign_profits_full_rate`."
        ),
        alternatives=(
            "FY2022 Green Book, 'Revise the global minimum tax regime, "
            "disallow deductions attributable to exempt income, and limit "
            "inversions': $533,503M (FY2022-2031) — this is the row title the "
            "repository's description was copied from.",
            "FY2024 Green Book, same-titled row: $493,341M (FY2024-2033).",
        ),
    ),
    BenchmarkSource(
        policy_id="fdii_repeal",
        provenance=LINE_ITEM,
        document=_GREEN_BOOK_FY2025,
        publisher=_TREASURY,
        url=_GREEN_BOOK_FY2025_URL,
        date="2024-03",
        table=_GREEN_BOOK_TABLE,
        row="Repeal the deduction for foreign-derived intangible income",
        page="report p. 239; PDF p. 247",
        window="FY2025-2034",
        published_10yr_billions=-158.0,
        note=(
            "Gross repeal raises $157,993 million, but Treasury pairs it "
            "one-for-one with 'Provide additional support for research and "
            "development expenditures' (-$157,993M), and the volume prints an "
            "explicit 'Subtotal, Repeal the deduction for foreign-derived "
            "intangible income' of $0. So the repository's -$200B matched "
            "neither the gross row (21% away) nor Treasury's net score (zero). "
            "The module scores repeal without the R&D offset, which is the "
            "gross row, and the Wave 4 provenance lane adopted it through the "
            "ledger (`fdii_repeal.v1` -> `.v2`). Not leakage: the module's "
            "repeal identity runs on FDII income inverted from Treasury OTA's "
            "*tax expenditure* for the deduction ($13.023B/yr), a different "
            "published series from this repeal row. No page shows this row since "
            "2026-12-23. The page scores today's law, through "
            "`export_deduction_repeal`."
        ),
        alternatives=(
            "FY2022 Green Book: gross $123,943M, net $0.",
            "FY2024 Green Book: gross $115,621M, net $0.",
        ),
    ),
    BenchmarkSource(
        policy_id="biden_full_international",
        provenance=LINE_ITEM,
        document=_GREEN_BOOK_FY2025,
        publisher=_TREASURY,
        url=_GREEN_BOOK_FY2025_URL,
        date="2024-03",
        table=_GREEN_BOOK_TABLE,
        row="Subtotal, Reform International Taxation",
        page="report p. 240; PDF p. 248",
        window="FY2025-2034",
        published_10yr_billions=-632.2,
        note=(
            "Published subtotal $632,200 million against the repository's old "
            "-$700B (10.7%), adopted through the ledger in Wave 4 "
            "(`biden_full_international.v1` -> `.v2`). Unlike the estate row, "
            "where the module constructs a narrow reform and the document "
            "totals a whole bill, here the *benchmark's own design is the "
            "package* and Treasury prints the package's subtotal — so the "
            "document scores what the label names and the module is what falls "
            "short of it. The three provisions the module actually implements "
            "sum to $510,232M (global minimum tax $373,919M + undertaxed "
            "profits rule $136,313M + FDII net $0), so roughly a fifth of the "
            "target is still provisions it does not carry. The 'BEAT "
            "replacement' named in the repository's old description is not in "
            "the FY2025 volume at all — SHIELD was an FY2022 row ($390,051M) "
            "that the UTPR replaced. About two thirds of the module's amount "
            "comes from the settings chosen for `biden_gilti_reform`, so this "
            "row is grouped with the tuned ones too "
            "(planning/lanes/REVIEW_older_figures.md)."
        ),
    ),
    BenchmarkSource(
        policy_id="biden_high_income_tax",
        provenance=LINE_ITEM,
        document=_GREEN_BOOK_FY2025,
        publisher=_TREASURY,
        url=_GREEN_BOOK_FY2025_URL,
        date="2024-03",
        table=_GREEN_BOOK_TABLE,
        row="Increase the top marginal income tax rate for high-income earners",
        page="report p. 242; PDF p. 250",
        window="FY2025-2034",
        published_10yr_billions=-245.9,
        note=(
            "Published $245,924 million; the repository's pre-registered "
            "target was -$252B (2.5% away). This is an out-of-sample target, so "
            "correcting it required a new manifest row rather than an edit: the "
            "Wave 4 provenance lane added ``biden_high_income_tax.v2`` and "
            "marked ``.v1`` superseded. Nothing in the model reads the target. "
            "The proposal (report p. 78) sets a rate level, 39.6% on taxable "
            "income over $450,000 married / $400,000 unmarried, with the "
            "amounts indexed after 2024, on a law that already returned the top "
            "rate to 39.6% in 2026. Since ``.v3`` the row is priced against "
            "that law instead of adding 2.6 points in every year "
            "(planning/lanes/REVIEW_income_class_split.md section 4). The "
            "target is the same."
        ),
        alternatives=(
            "FY2024 Green Book, same row: $235,263M (FY2024-2033).",
            "Budget FY2025, Table S-6, same row by year in $M: 2025 75,419; "
            "2026 31,189; 2027 13,798; 2028 14,939; 2029 15,859; 2030 16,818; "
            "2031 17,833; 2032 18,885; 2033 19,997; 2034 21,187 (sum 245,924), "
            "and 9,871 in FY2024, before the window.",
        ),
    ),
    BenchmarkSource(
        policy_id="medicare_surcharge_2pp",
        provenance=SECONDHAND,
        document=_GREEN_BOOK_FY2025,
        publisher=_TREASURY,
        url=_GREEN_BOOK_FY2025_URL,
        date="2024-03",
        window="FY2025-2034",
        searched=(
            "FY2022/FY2024/FY2025 Green Book revenue tables for a 2pp Medicare "
            "surcharge above $400,000. No row states -$310B. Treasury's "
            "proposal is a **1.2 percentage-point** increase (3.8% to 5.0%, "
            "report p. 77), split across two rows: 'Increase the net "
            "investment income tax rate and additional Medicare tax rate for "
            "high-income taxpayers' $403,790M and 'Apply the net investment "
            "income tax to pass-through business income of high-income "
            "taxpayers' $393,221M (report p. 242; PDF p. 250). The nearest "
            "figure to 310 anywhere is FY2024's pass-through NIIT row "
            "($305,944M), which is a base expansion, not a rate change. The "
            "record's Green Book URL was therefore promoting an unrelated "
            "document to a citation; demoted to secondhand. "
            "**RETIRED in lane R2.** R2 re-read all three volumes and confirms "
            "every figure above, adding two: the FY2025 volume's FY2025-29 "
            "subtotal for the proposal is $178,466M, and the only '310,0xx' "
            "anywhere in that volume is the child-credit expansion at "
            "-$310,024M - 0.008% from the carried target and a COST, the "
            "opposite sign to the raiser this row scored. Neither coincidence "
            "proves where -$310B came from; what they establish is that it is "
            "not the proposal's. The row is withdrawn because the reform it "
            "scores (2pp) is published by nobody, not because of its error: "
            "the model's 2pp figure sits 1.2% from Treasury's 1.2pp row, so "
            "adopting the document without re-shaping would have bought one of "
            "the tier's best rows with a 1.67x rate mismatch. On Treasury's "
            "own rate the model reads -$245.2B against -$403.8B, 39.3% under."
        ),
    ),
    BenchmarkSource(
        policy_id="treasury_capgains_39_plus_stepup_elim",
        provenance=LINE_ITEM,
        document=_GREEN_BOOK_FY2022,
        publisher=_TREASURY,
        url=_GREEN_BOOK_FY2022_URL,
        date="2021-05",
        table=_GREEN_BOOK_TABLE + ", American Families Plan section",
        row="Reform the taxation of capital income",
        page="report p. 105; PDF p. 111",
        window="FY2022-2031",
        published_10yr_billions=-322.5,
        note=(
            "Published $322,485 million; the repository's -$322B is that "
            "figure rounded (0.15%). One combined row: Treasury never scores "
            "the rate change and the realization-at-death change separately. "
            "Definition (report p. 62): ordinary rates on LTCG and qualified "
            "dividends above $1,000,000 of AGI, with footnote 1 stating that "
            "'a separate proposal would first increase the top ordinary "
            "individual income tax rate to 39.6 percent (43.4 percent "
            "including the net investment income tax)' — so this row's "
            "incremental rate is 23.8% to 43.4%, i.e. the +19.6pp the record "
            "already carries — plus transfers by gift or at death as "
            "realization events with a $1 million per-person exclusion. "
            "RE-OPENED 2026-09-02 to settle a flag from the capital-gains "
            "lane, which observed that the volume describes the "
            "realization-at-death change as a proposal of its own and asked "
            "whether -$322.0B is the combined figure or the rate-only one. "
            "It is combined, and the table settles it: under 'American "
            "Families Plan — Strengthen taxation of high-income taxpayers' "
            "the Table of Revenue Estimates prints exactly two rows, "
            "'Increase the top marginal income tax rate for high earners' "
            "($131,920M, and zero from 2027 on, because the 39.6% rate "
            "returns by itself when TCJA sunsets) and 'Reform the taxation "
            "of capital income' ($1,241M in 2021 rising to $45,693M in 2031, "
            "$136,263M over 2022-26 and $322,485M over 2022-31). No row "
            "anywhere in the table names transfers, gifts, death, "
            "realization or appreciated property, so the volume publishes no "
            "split of the two sub-proposals its narrative section describes "
            "under one heading. The combined reading stands and the target is "
            "unmoved."
        ),
    ),
    BenchmarkSource(
        policy_id="biden_capital_gains_39",
        provenance=LINE_ITEM,
        document=_GREEN_BOOK_FY2025,
        publisher=_TREASURY,
        url=_GREEN_BOOK_FY2025_URL,
        date="2024-03",
        table=_GREEN_BOOK_TABLE,
        row="Reform the taxation of capital income",
        page="report p. 242; PDF p. 250",
        window="FY2025-2034",
        published_10yr_billions=-288.6,
        note=(
            "Published $288,583 million. The repository previously carried "
            "-$456B, which appears in no Treasury volume; that target is "
            "superseded (see ``preregistered.py``: "
            "``biden_capital_gains_39.v1`` -> ``.v2``). The FY2025 definition "
            "(report p. 88) differs from the FY2022 one in two ways the shape "
            "record now reflects: the threshold is **taxable** income over "
            "$1,000,000 rather than AGI, and the exclusion for gains at death "
            "is **$5 million per donor** (portable, $10M per couple) rather "
            "than $1 million. Same combined row as FY2022 — rate change and "
            "realization at death are never scored apart."
        ),
        alternatives=(
            "FY2024 Green Book, same row: $213,855M (FY2024-2033).",
            "FY2022 Green Book, same row: $322,485M (FY2022-2031) — carried "
            "separately as treasury_capgains_39_plus_stepup_elim.",
        ),
    ),
    BenchmarkSource(
        policy_id="biden_estate_reform",
        provenance=LINE_ITEM_DIFFERS,
        document=(
            "Joint Committee on Taxation, letter from Thomas A. Barthold to "
            "Sen. Bernard Sanders estimating the 'For the 99.5 Percent Act' "
            "(draft GAI21423 NYM)"
        ),
        publisher="Joint Committee on Taxation",
        url=(
            "https://www.sanders.senate.gov/wp-content/uploads/"
            "For-the-99.5-Act-JCT-Score.pdf"
        ),
        date="2021-03",
        table="Estimated revenue effects, fiscal years (billions of dollars)",
        row="Total, For the 99.5 Percent Act",
        page="letter p. 5",
        window="FY2021-2031",
        published_10yr_billions=-429.6,
        scope_differs=(
            "JCT's total covers the whole bill. The bill also ends the step-up "
            "for assets in some trusts, limits valuation discounts, sets a "
            "ten-year minimum term for grantor-retained annuity trusts and "
            "changes the gift and generation-skipping taxes. The calculator "
            "scores the exemption and the rates only, and JCT prints no line "
            "for those alone."
        ),
        note=(
            "Target revised 2026-12-23 (target_revisions.biden_estate_reform.v2) "
            "from -$450B, which was this total rounded. The row builds the "
            "bill's $3.5M exemption and its four rates (45%, 50% above $10M, "
            "55% above $50M, 65% above $1B) on the law in force in 2021 and "
            "scores the ten fiscal years from its effective date, FY2022-2031. "
            "JCT's table starts a year earlier and prints $0.2B for FY2021. "
            "The design is not a Treasury proposal: no Biden Green Book "
            "(FY2022, FY2024 or FY2025) contains it, and the FY2025 'Subtotal, "
            "Modify Estate and Gift Taxation' is $97,221M of administrative and "
            "anti-abuse changes. No ten-year score of a $3.5M exemption and a "
            "45% rate on the law since July 2025 was found, so the proposal's "
            "own page has no published figure to compare with."
        ),
    ),
    # ------------------------------------------------------------------
    # TCJA extension: CBO pub 60114, and its parts via CRS R48286
    # ------------------------------------------------------------------
    BenchmarkSource(
        policy_id="tcja_full_extension",
        provenance=LINE_ITEM_DIFFERS,
        document=(
            "CBO, Budgetary Outcomes Under Alternative Assumptions About Spending and "
            "Revenues (8 May 2024, publication 60114)"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/system/files/2024-05/60114-Budgetary-Outcomes.pdf",
        date="2024-05",
        table=(
            "Table 2, 'Budgetary Effects of Selected Alternative Assumptions About Revenue "
            "Policies Related to the 2017 Tax Act'"
        ),
        row=(
            "Changes to individual income tax provisions are extended (3,256) plus higher "
            "estate and gift tax exemptions are extended (167), increase in the primary deficit"
        ),
        page="report p. 5",
        window="FY2025-2034",
        published_10yr_billions=3423.0,
        scope_differs=(
            "CBO's figure also covers a few smaller provisions for individuals that the "
            "calculator leaves out. The Congressional Research Service's table of the major "
            "parts leaves them out too, and its parts add up to $32B less."
        ),
        note=(
            "The sum of two printed rows, the individual provisions and the estate tax exemption. "
            "CBO's $4,578B for the whole table adds business provisions ($550B) and interest on "
            "the added debt ($605B), and the $4,600B carried until 2026-12-23 was that total."
        ),
    ),
    BenchmarkSource(
        policy_id="extend_tcja_exemption",
        provenance=LINE_ITEM,
        document=_CRS_TCJA_EXTENSION,
        publisher="Congressional Research Service (transcribing CBO)",
        url=_CRS_TCJA_EXTENSION_URL,
        date="2025-01",
        table=_CRS_TCJA_TABLE,
        row="Increased Estate and Gift Exemption",
        page="Table 1",
        window="FY2025-2034",
        published_10yr_billions=166.9,
        note=(
            "$166.9B over FY2025-2034 ($55.2B over FY2025-2029) against the "
            "repository's $167B — the same figure. CRS R47846 states it as "
            "'-$167 billion (FY2025-FY2034)' and attributes it to JCT as well "
            "as CBO, so the record's 'CBO' source string stands. Policy "
            "matches: keep the doubled exemption instead of the 2026 "
            "reversion."
        ),
    ),
    BenchmarkSource(
        policy_id="ctc_extension",
        provenance=LINE_ITEM,
        document=(
            "Margot Crandall-Hollick, Elaine Maag and Muskan Jha, 'Options to "
            "Reform the Child Tax Credit in the 2025 Tax Debate'"
        ),
        publisher="Tax Policy Center",
        url=(
            "https://taxpolicycenter.org/sites/default/files/2025-05/"
            "Options-to-Reform-the-Child-Tax-Credit-in-the-2025-Tax-Debate.pdf"
        ),
        date="2025-05",
        table=(
            "Table 1, Additional Budgetary Costs of Different Options to "
            "Modify the Child Tax Credit in the Context of Extending the TCJA, "
            "FY2025-34 (billions)"
        ),
        row="TCJA CTC changes only",
        page="p. 5",
        window="FY2025-2034",
        published_10yr_billions=692.8,
        note=(
            "The $2,000 credit extended on its own, with the rule that a child "
            "needs a Social Security number. The $500 credit for other "
            "dependents is a separate item in the table's notes and is not in "
            "this row, which is what the module scores too. The table credits a "
            "Joint Committee on Taxation letter of 3 April 2025 and Tax Policy "
            "Center Table T25-0134 together, and does not say which of them "
            "this row comes from. By fiscal year from 2025, in billions: 0.0, "
            "38.8, 81.0, 81.6, 81.6, 82.1, 82.0, 81.9, 82.0 and 81.8. Adopted on 24 "
            "December 2026 (``ctc_extension.v1`` -> ``.v2``) in place of a $600B "
            "credited to CBO, which published no such figure."
        ),
        alternatives=(
            "CBO, May 2024 (CRS R48286, Table 1): $735.3B over FY2025-2034, "
            "with the $500 credit for other dependents included.",
            "Tax Foundation, May 2024 (Options for Navigating the 2025 Tax Cuts "
            "and Jobs Act Expirations, Appendix Table 1): $831.4B, also with it.",
            "Penn Wharton Budget Model, May 2024: $770B, also with it.",
            "The Budget Lab at Yale, April 2024: about $780B, also with it.",
            "JCT, JCX-35-25: +$816.8B over FY2025-2034 for P.L. 119-21's $2,200 "
            "credit, which rises with prices.",
        ),
    ),
    BenchmarkSource(
        policy_id="extend_tcja_amt",
        provenance=LINE_ITEM_DIFFERS,
        document=_CRS_TCJA_EXTENSION,
        publisher="Congressional Research Service (transcribing CBO)",
        url=_CRS_TCJA_EXTENSION_URL,
        date="2025-01",
        table=_CRS_TCJA_TABLE,
        row="Increased Alternative Minimum Tax Exemption",
        page="Table 1 (FY2025-FY2034 column)",
        window="FY2025-2034",
        published_10yr_billions=1_357.1,
        scope_differs=(
            "The published figure is one part of a full extension of the 2017 law, "
            "with that law's lower tax rates in place, which push more people into "
            "the AMT. The calculator scores the AMT relief alone. On one set of tax "
            "returns, the relief comes to $415B alone and to $1,219B inside the law."
        ),
        note=(
            "The largest disagreement the sourcing pass found, and the owner "
            "decision it left open is now taken: the target was **moved** to "
            "this figure through ``validation/target_revisions.py`` "
            "(extend_tcja_amt.v1 -> .v2), so the row is a confirmation rather "
            "than a disagreement. What the pass established: the published "
            "10-year cost is $1,357.1B and the *five*-year cost in the "
            "adjacent column is $466.2B, against a carried target of $450B — "
            "3.5% from the five-year figure and 66.8% from the ten-year one, "
            "i.e. a five-year cost sitting in a ten-year column. CRS R47846 "
            "states the same 10-year figure as '-$1.4 trillion "
            "(FY2025-FY2034)'. The AMT module's annual amount had been set to "
            "the superseded $450B. Since 2026-12-24 the row is worked out from "
            "TPC's projection of who would have paid the tax and how much "
            "(planning/lanes/REVIEW_older_figures.md)."
        ),
        alternatives=(
            "JCT, JCX-35-25 (1 July 2025), AMT-exemption row of P.L. 119-21: "
            "$1,362.810B over FY2025-2034, 0.4% from this figure. Carried "
            "separately in this repository as the `pl119_21_amt_exemption` "
            "benchmark.",
            "Bipartisan Policy Center, 'The 2025 Tax Debate: The Alternative "
            "Minimum Tax in TCJA', citing JCT: 'Extending the TCJA's "
            "individual AMT changes would reduce revenues by nearly $1.4 "
            "trillion from FY2025 through FY2034.'",
            "TPC T25-0049 implies about $855B for the *standalone* "
            "post-sunset counterfactual (no accompanying rate extension), "
            "which is a different question and is not the target.",
        ),
    ),
    # ------------------------------------------------------------------
    # JCT scores read directly from jct.gov
    # ------------------------------------------------------------------
    BenchmarkSource(
        policy_id="repeal_corporate_amt",
        provenance=LINE_ITEM,
        document=(
            "Joint Committee on Taxation, JCX-18-22, 'Estimated Budget "
            "Effects of the Revenue Provisions of Title I - Committee on "
            "Finance, of an Amendment in the Nature of a Substitute to "
            "H.R. 5376 ... as Passed by the Senate on August 7, 2022'"
        ),
        publisher="Joint Committee on Taxation",
        url=(
            "https://www.jct.gov/getattachment/"
            "efcca154-9fc1-4e72-83c0-d78b9e7372eb/x-18-22.pdf"
        ),
        date="2022-08",
        table="Fiscal Years 2022 - 2031 [Millions of Dollars]",
        row=(
            "Part 1 - Corporate Tax Reform - Corporate Alternative Minimum "
            "Tax (tyba 12/31/22)"
        ),
        page="p. 1",
        window="FY2022-2031",
        # JCT scores CAMT as a $222,248M revenue *raiser*; repealing it costs
        # the deficit the same amount, which is the direction this benchmark
        # scores and the repository's sign convention makes positive.
        published_10yr_billions=222.2,
        note=(
            "$222,248 million as enacted. Until 2027-01-01 the row carried it "
            "rounded to $220B. The record's source string said 'CBO'; the "
            "estimate is JCT's and is corrected here. Until 2027-01-02 the "
            "calculator's yearly amount was set to reach it. The table has "
            "$34,679 million for fiscal 2023, and companies reported $5,387 "
            "million for tax year 2023 (IRS, Corporation Income Tax Returns "
            "Complete Report, Table 11)."
        ),
    ),
    BenchmarkSource(
        policy_id="biden_ctc_2021",
        provenance=LINE_ITEM,
        document=(
            "CBO, Budgetary Effects of Making Specified Policies in the Build "
            "Back Better Act Permanent (letter to Sen. Graham and Rep. Smith), "
            "publication 57673"
        ),
        publisher="Congressional Budget Office",
        url=(
            "https://www.cbo.gov/system/files/2021-12/"
            "57673-BBBA-GrahamSmith-Letter.pdf"
        ),
        date="2021-12",
        table=(
            "Table 1, 'Analysis of Potential Modifications to Selected "
            "Sections of H.R. 5376', column group 'Net Increase or "
            "Decrease (-) in the Deficit, 2022-2031', column 'With "
            "Modifications'"
        ),
        row=(
            "XIII. 137102 | Child tax credit | Make permanent rather than "
            "ending after 2022"
        ),
        page="p. 3 of 5",
        window="FY2022-2031",
        published_10yr_billions=1597.0,
        note=(
            "Transcribed 2026-09-09, and the target is NOT moved: $1,600B is "
            "$1,597B rounded, 0.19% apart and well inside "
            "CONFIRMATION_TOLERANCE_PCT, which is the same verdict "
            "biden_corporate_28 gets at 0.2%. The row is the child credit "
            "ALONE -- the earned income tax credit ($135B) and child care and "
            "preschool ($752B) are separate rows of the same table. What "
            "blocked every earlier attempt was a filename, not only the bot "
            "wall: the letter is `57673-BBBA-GrahamSmith-Letter.pdf`, not "
            "`57673-Graham-Smith-Letter.pdf`, and the latter returns CBO's "
            "own 'Page not Found'. cbo.gov serves DataDome to scripted "
            "clients, so Table 1 was read from the rendered PDF in a browser "
            "and the figure checked twice. ONE THING LEFT TO READ: footnote "
            "(a) on the column header was not captured, so whether $1,597B is "
            "stated net of the letter's interest and enforcement components "
            "is unconfirmed from the footnote itself; the three-component "
            "split is described for the $3.0T headline rather than for the "
            "individual rows."
        ),
    ),
    BenchmarkSource(
        policy_id="ctc_2021_current_law",
        provenance=LINE_ITEM,
        document=(
            "Andrew Lautz, 'Restoring the 2021 Child Tax Credit Expansion Could "
            "Cost Hundreds of Billions', Tax Foundation, 4 December 2026"
        ),
        publisher="Tax Foundation",
        url="https://taxfoundation.org/blog/child-tax-credit-expansion-cost/",
        date="2026-12",
        table=(
            "Table 1, 'Conventional Revenue Effects of Various Child Tax Credit "
            "(CTC) Expansion Options, 2027-2036 (Billions of Dollars)'"
        ),
        row=(
            "ARPA CTC: $3,000 per child ($3,600 under age 6), fully refundable, "
            "not indexed"
        ),
        page="web page, Table 1",
        window="2027-2036",
        published_10yr_billions=553.2,
        note=(
            "Read 2026-12-23. The table prints revenue, so -$553.2B there is "
            "+$553.2B here. Each option starts on 1 January 2027 and is "
            "measured on the law since P.L. 119-21, where the credit is $2,200 "
            "and rises with prices. The page does not say whether 2027-2036 are "
            "fiscal or calendar years. It leaves out the 2021 law's extension to "
            "17-year-olds and says the full cost would be higher, so the row "
            "leaves them out too; the proposal's own page includes them. Its "
            "appendix (Table 4, read 2026-12-29) accepts an individual taxpayer "
            "identification number for the child and the parents under this option, "
            "and so does the row; the page keeps today's rules on Social Security "
            "numbers."
        ),
        alternatives=(
            "The same row indexed to prices after 2027: +$706.6B.",
        ),
    ),
    BenchmarkSource(
        policy_id="tpc2026_american_family_act",
        provenance=LINE_ITEM,
        document=(
            "Margot Crandall-Hollick and Elaine Maag, 'Making Life More Affordable: A "
            "Review of Child Tax Credit and Earned Income Tax Credit Legislation in the "
            "119th Congress and a Look Ahead', Urban Institute, 17 December 2026"
        ),
        publisher="Tax Policy Center",
        url=(
            "https://www.urban.org/sites/default/files/2026-12/Review-of-Child-Tax-Credit-And-"
            "Earned-Income-Tax-Credit-Legislation-in-the-119th-Congress-and-a-Look-Ahead.pdf"
        ),
        date="2026-12",
        table="Table 1, from the Tax Policy Center's tables T26-0029 and T26-0031",
        row="American Family Act, impact on revenue, fiscal years 2026-2035",
        page="Table 1",
        window="FY2026-2035",
        published_10yr_billions=1353.5,
        note=(
            "Read 2026-12-27. The table prints revenue, so -$1,353.5B there is +$1,353.5B "
            "here. By year: 133.9, 127.7, 133.1, 135.3, 135.1, 134.9, 138.3, 135.6, 139.9 "
            "and 139.7. The bill is taken as in force since January 2025, so every fiscal "
            "year holds a full year of the credit, and it is compared with today's law and "
            "its $2,200 credit. The model is the center's version of March 2025."
        ),
        alternatives=(
            "The same authors for the Tax Policy Center on 1 June 2026: about $1.4 trillion "
            "over the same years.",
        ),
    ),
    BenchmarkSource(
        policy_id="eitc_childless_2021_indexed",
        provenance=LINE_ITEM,
        document=(
            "Andrew Lautz and Garrett Watson, 'Restoring the 2021 Earned Income "
            "Tax Credit Expansion Could Cost $80 to $140 Billion', Tax "
            "Foundation, 15 December 2026"
        ),
        publisher="Tax Foundation",
        url="https://taxfoundation.org/blog/arpa-eitc-expansion-cost-analysis/",
        date="2026-12",
        table=(
            "Table 1, 'Conventional Revenue Effects of Various EITC Expansion "
            "Options, 2027-2036 (Billions of Dollars)'"
        ),
        row="ARPA childless EITC, amounts indexed from 2021",
        page="web page, Table 1",
        window="2027-2036",
        published_10yr_billions=143.2,
        note=(
            "Read 2026-12-23. The table prints revenue, so -$143.2B there is "
            "+$143.2B here. By year, 2027-2036: 13.2, 13.6, 13.9, 14.2, 14.3, "
            "14.6, 14.6, 14.8, 14.9, 15.1. The credit starts on 1 January 2027 "
            "and is measured on the law since P.L. 119-21. Table 4 has the "
            "amounts for 2027: at most $1,883, reached at $12,310 of earnings, "
            "falling from $14,560 of income ($22,020 for a couple), at 15.3 "
            "percent both ways. The page does not state the ages or say whether "
            "2027-2036 are fiscal or calendar years."
        ),
        alternatives=(
            "The same table with the 2021 dollar amounts kept until 2027 and "
            "indexed afterward: +$80.1B.",
            "Treasury, FY2025 Green Book: +$162.6B over FY2025-2034, on the law "
            "before P.L. 119-21. `biden_eitc_childless` keeps it.",
        ),
    ),
    BenchmarkSource(
        policy_id="extend_enhanced_ptc",
        provenance=LINE_ITEM,
        document=(
            "CBO letter of 18 September 2025 on the budgetary effects of "
            "permanently extending the expanded premium tax credit, "
            "publication 61734"
        ),
        publisher="Congressional Budget Office / Joint Committee on Taxation",
        url="https://www.cbo.gov/system/files/2025-09/61734-Health.pdf",
        date="2025-09",
        table="Letter text",
        row="increasing the deficit by $350 billion from 2026 to 2035",
        page="letter p. 1",
        window="FY2026-2035",
        published_10yr_billions=350.0,
        note=(
            "Read on the owner's machine on 2026-11-18 (cbo.gov is refused from "
            "the cloud); the letter also puts 3.8M more people insured in "
            "2035. The enhanced credits lapsed at the end of 2025 and no law "
            "through P.L. 119-142 restored them, so on the app's FY2026-2035 "
            "window the proposal is a restoration, and the runner scores it "
            "from 2026. The Wave 4 lane had moved this row to CBO's June 2024 "
            "figure, $335B over FY2025-2034 (publication 60437), because the "
            "old record carried $350B under a FY2025-2034 label with no "
            "document; bet 3b (`extend_enhanced_ptc.v2` -> `.v3`) keeps that "
            "lane's rule, a figure on its own window from a named document, "
            "and applies it to the window the runner actually uses. Since "
            "January 2, 2027 the module repeats the amount that the letter's "
            "Table 1 (report p. 13) prints for each year, $349.8B in all, so "
            "the row is grouped with the tuned ones "
            "(planning/lanes/REVIEW_last_typed_amounts.md)."
        ),
        alternatives=(
            "CBO/JCT, publication 60437 (June 2024): $335B over FY2025-2034, "
            "net of $80B of offsetting effects ($415B gross).",
            "CBO cost estimates of H.R. 1834 ($80.6B, FY2026-2035) and S. 3385 "
            "($82.9B) price three-year extensions through 2028, not a "
            "permanent restoration.",
        ),
    ),
    BenchmarkSource(
        policy_id="repeal_ptc",
        provenance=SECONDHAND,
        document="",
        publisher="Congressional Budget Office",
        date="2024",
        window="FY2025-2034",
        searched=(
            "No published CBO or JCT score of eliminating *all* ACA premium "
            "tax credits was located. Searched: CBO budget-options volumes "
            "2018/2020/2022/2025 (no such option), CBO 'The Premium Tax Credit "
            "and Related Spending' (publication 60523, July 2024 — identified "
            "but unreadable behind cbo.gov's bot challenge), CRS R48290 and "
            "R48286, JCT's estimates of federal tax expenditures. The nearest "
            "published anchor is JCX-48-24 Table 1, 'Subsidies for insurance "
            "purchased through health benefit exchanges', $555.1B over "
            "FY2024-2028 — a baseline tax-expenditure projection with no "
            "coverage response, not a scored repeal, so it cannot stand in "
            "for this target. "
            "SEARCHED AGAIN 2026-09-05, and the carried figure now has a most "
            "likely origin, which is precisely why it is still not adopted. "
            "CBO and JCT's June 2024 baseline projections (Health Insurance "
            "and Its Federal Subsidies, publication 51298, Table 2, read from "
            "CBO's own PDF through a Wayback mirror) print, under 'Premium "
            "tax credits and related spending', $966B of outlays plus $176B "
            "of revenue reductions over FY2025-2034 — $1,142B together, 3.8% "
            "from the -$1,100B this record carries. That makes the target a "
            "BASELINE PROJECTION sitting in a repeal-score column, the same "
            "class of quantity the paragraph above already refuses and the "
            "same one `repeal_individual_amt` refuses TPC's T25-0049 for. "
            "Adopting it would make the row worse (18.5% -> 21.5%), so this "
            "is not a lane declining an improvement. No scored repeal was found "
            "to move to: CBO/JCT publication 61734 (18 September 2025) scores "
            "permanently extending the expanded credit and repealing five "
            "sections of the 2025 reconciliation act, and carries no option "
            "eliminating the credit; the 2017 AHCA/BCRA estimates bundle "
            "subsidy repeal with Medicaid on a pre-enhancement statute and a "
            "2017-2026 window. Recorded in "
            "`target_revisions.EXAMINED_NOT_REVISED` with the modeling "
            "handoff: `create_repeal_ptc` sets `coverage_elasticity=0.0`, so "
            "what the module computes IS a baseline cost, and the mismatch is "
            "in the shape as much as in the target. "
            "THE SHAPE HALF IS NOW CLOSED and the target still is not. Lane W7 "
            "(2026-09-06, `planning/lanes/W7_ptc_repeal_shape.md`) replaced the "
            "fitted $83.0B/yr - which was 1100 / (1.10 x sum of 1.04^t), this "
            "target run backwards through the engine's growth factor - with the "
            "scored vintage's own annual credit path from the table below, net "
            "of pub. 60437's published net-to-gross for a section 36B change "
            "($415B gross, $335B net, so 19.28% never reaches the deficit). "
            "The row moved 18.5% -> 29.6% with no constant retuned, and the "
            "movement is almost entirely VINTAGE: the app serves CBO's "
            "February 2026 baseline, in which the ARPA/IRA enhancement has "
            "lapsed and the credit costs $959B over FY2026-2035, against the "
            "$1,143B this June 2024 table carries over FY2025-2034. Scored on "
            "the June 2024 vintage and window with no coverage response the "
            "mechanism returns that $1,143B - 0.09% from the figure below, "
            "which is how completely a model can reproduce a baseline "
            "projection when asked to, and the sharpest available argument for "
            "not adopting one as a repeal score. "
            "RE-SEARCHED 2026-09-09 (lane H9) and nothing has been published "
            "since. CBO/JCT publication 61734 was read in full: it scores "
            "three policies -- permanently expanding the ARPA structure "
            "($350B), nullifying a June 2025 HHS rule ($40B), and repealing "
            "title VII subtitle B of the 2025 reconciliation act ($272B) -- "
            "every one an extension or a repeal of the act's RESTRICTIONS, "
            "none an elimination of the credit. CBO's cost estimates through "
            "September 2026 contain none (the nearest, H.R. 6703 of "
            "16 December 2025, is association health plans and PBM standards "
            "at -$35.6B); no 2025 or 2026 JCX scores repeal of section 36B; "
            "and the phrase 'premium tax credit' does not appear anywhere in "
            "Tax Foundation's 86-option *Options 3.0*. "
            "SEARCHED AGAIN 2026-12-24 (`planning/lanes/REVIEW_source_labels.md`). "
            "One of the 2017 estimates named above does print the credits on lines "
            "of their own: CBO's of the Obamacare Repeal Reconciliation Act, "
            "$530B over FY2017-2026 (see the alternatives). It is not this row's "
            "target. The credits end only in 2020, the same bill ends the "
            "Medicaid expansion and the mandate penalties, which changes how many "
            "people claim a credit, and it rests on a 2017 forecast."
        ),
        alternatives=(
            "CBO/JCT, publication 51298 (June 2024) Table 2: premium tax "
            "credit outlays $966B + revenue reductions $176B = $1,142B over "
            "FY2025-2034; the whole 'Premium tax credits and related "
            "spending' subtotal, which adds 1332 waivers, the Basic Health "
            "Program and risk adjustment, is $1,316B. Baseline projections, "
            "not repeal scores.",
            "CBO/JCT, publication 51298 (February 2026), the same table: $852B + "
            "$107B = $959B over FY2026-2035, after the larger credits lapsed. "
            "Also a projection.",
            "CBO, publication 52939 (19 July 2017), the Obamacare Repeal "
            "Reconciliation Act as an amendment to H.R. 1628, Table 3: the "
            "premium tax credits' lines fall by $449B of outlays and $81B of "
            "revenue, $530B together, over FY2017-2026. The credits end in 2020. "
            "The same bill cuts Medicaid spending by $842B.",
        ),
    ),
    BenchmarkSource(
        policy_id="repeal_individual_amt",
        provenance=SECONDHAND,
        document="",
        publisher="Congressional Budget Office",
        date="2024",
        window="FY2026-2035",
        searched=(
            "No CBO budget option or JCT estimate was located for repealing "
            "the individual AMT from 2026, i.e. against a baseline in which "
            "TCJA's larger exemption has already lapsed. Searched: CBO "
            "Options for Reducing the Deficit 2025-2034 (a savings volume; it "
            "would not carry a cost option), CRS R48286/R47846, jct.gov "
            "publications. The nearest primary figure is JCX-46-17 (2 November "
            "2017) p. 3, 'G. Repeal of Alternative Minimum Tax on "
            "Individuals ... -695.5' over FY2018-2027 — repeal measured "
            "against *pre-TCJA* law, a different baseline and a different "
            "decade, so not comparable. "
            "SEARCHED AGAIN 2026-09-02, in the pass that corrected "
            "`extend_tcja_amt` and `universal_insulin_cap`, and the answer is "
            "still no: TPC publishes no 'repeal the individual AMT' model "
            "estimate at any date, JCT and CBO publish no post-2025 repeal "
            "score, and the Bipartisan Policy Center's 2025 tax-debate "
            "explainer — which does quote JCT's $1.4T for *extending* the "
            "exemption and JCT's $637B for TCJA's original AMT change — has no "
            "repeal figure either. The one published quantity that fits the "
            "policy is TPC's own T25-0049 AMT-revenue column, which sums to "
            "$948.9B over 2026-2035 on exactly this baseline. It is "
            "**deliberately not adopted as the target**, for two independent "
            "reasons. (1) It is a baseline projection of what the AMT will "
            "raise, not a scored repeal — the same rule that stops JCX-48-24's "
            "exchange-subsidy projection standing in for `repeal_ptc` above. "
            "(2) It is `amt.py`'s own input: the module's derived path reads "
            "that CSV and reproduces the column year for year, so adopting it "
            "would manufacture a 0% row out of the leakage pattern `loo.py` "
            "already guards against. Two things the owner should still weigh: "
            "$450B is traceable to nothing, and it is internally incoherent "
            "with the transcribed $1,357.1B for merely extending the exemption "
            "— a full repeal cannot cost less than a partial one on the same "
            "baseline. It is left in force because `repeal_individual_amt` is "
            "a locked id in `holdout.py`'s "
            "revenue-scorecard-post-lock-2026-05-02 protocol, which has no "
            "re-registration path, and moving a locked target to an "
            "unpublished figure would fail a release gate on the strength of a "
            "number no document states. "
            "SEARCHED A THIRD TIME 2026-09-09 (lane H9) and the verdict "
            "stands. One document is new and does not qualify: Tax "
            "Foundation's *Options 3.0* (July 2026) Option 38, 'Eliminate the "
            "Individual Alternative Minimum Tax', prints +$271.1B "
            "conventional over 2027-2036 -- but it is scored against "
            "POST-P.L. 119-21 law, where TCJA's enlarged exemption is "
            "permanent, and this benchmark's stated design is repeal against "
            "a baseline in which that exemption has LAPSED. The two baselines "
            "are opposites and repeal costs far more under the second, so "
            "adopting it would score one policy against another's figure. "
            "JCT's standalone line is where Phase E left it (JCX-46-17 p. 3 "
            "row G and JCX-54-17 p. 3 row H, -$695.5B over FY2018-2027, a "
            "pre-TCJA baseline). P.L. 119-21 made the enlarged exemption "
            "permanent, so the lapsed-exemption baseline this benchmark is "
            "DEFINED on is now a counterfactual. Since 2026-12-23 the "
            "proposal's page is scored on today's law and compared with Tax "
            "Foundation's figure through a row of its own, "
            "`amt_repeal_current_law`. This row stays on the older law. "
            "SEARCHED AGAIN 2026-12-24 (`planning/lanes/REVIEW_source_labels.md`): "
            "two more published scores of repeal were read, and both are in the "
            "alternatives. Neither covers this row's years, and only the first is "
            "on its law."
        ),
        alternatives=(
            "Tax Foundation (8 June 2021), Option 60 of *Options for Reforming "
            "America's Tax Code 2.0*: $395.1B conventional over 2022-2031, on the "
            "law of that time, in which the larger exemption ends after 2025.",
            "JCT, JCX-52-17 (9 November 2017) p. 2, item I.F, 'Repeal of "
            "Alternative Minimum Tax on Individuals', from 2018: $706.7B over "
            "FY2018-2027, one part of the Senate's tax bill.",
            "Tax Foundation *Options 3.0* Option 38: +$271.1B conventional "
            "over 2027-2036, on a post-P.L. 119-21 baseline -- the opposite "
            "baseline to this benchmark's design.",
        ),
    ),
    BenchmarkSource(
        policy_id="amt_repeal_current_law",
        provenance=LINE_ITEM,
        document=(
            "Tax Foundation, 'Options for Reforming America's Tax Code 3.0: "
            "A Policymaker's Guide to Tax Reform Trade-Offs' (July 2026), "
            "Option 38, 'Eliminate the Individual Alternative Minimum Tax'"
        ),
        publisher="Tax Foundation",
        url=(
            "https://taxfoundation.org/tax-reform-guide/option/"
            "eliminate-the-individual-alternative-minimum-tax/"
        ),
        date="2026-07",
        table="Option 38, 'Topline Estimates'",
        row="Conventional Primary Deficit Change (10-Yr)",
        page="printed p. 52",
        window="CY2027-2036",
        published_10yr_billions=271.1,
        note=(
            "Read 2026-12-23. Measured on the law since P.L. 119-21, which kept "
            "the higher exemptions. The guide's 'How to use' page says its ten "
            "years are calendar years. CBO's February 2026 projection has the tax "
            "collecting $74.6B over calendar 2027-2036, so the published figure "
            "is 3.6 times what CBO expects repeal could give up. The option's "
            "page does not compare the two and gives no reason. The projection "
            "is the calculator's input and was never a candidate target. "
            "`repeal_individual_amt` is the same reform on the law before July "
            "2025, where the exemptions lapse."
        ),
        alternatives=(
            "The same option's dynamic figures: +$268.9B primary, +$324.7B total.",
        ),
    ),
    # ------------------------------------------------------------------
    # International
    # ------------------------------------------------------------------
    BenchmarkSource(
        policy_id="foreign_profits_full_rate",
        provenance=LINE_ITEM,
        document=(
            "CBO, Options for Reducing the Deficit: 2027 to 2036, "
            "publication 62259, Option 52, 'Tax Different Types of Foreign "
            "Income of U.S. Corporations More Uniformly'"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/budget-options/62999",
        date="2026-12",
        table="Option 52 table, change in the deficit, column 2027-2036",
        row="Decrease (-) in the deficit",
        page="option page 62999",
        window="FY2027-2036",
        published_10yr_billions=-467.6,
        note=(
            "Read 2026-12-23. JCT made the estimate. The option ends the "
            "deduction for foreign subsidiaries' profits and the 90 percent "
            "limit on crediting foreign tax from January 2027, and leaves the "
            "high-tax exception and the corporate minimum tax alone. By year, "
            "FY2027-2036: 22.6, 45.5, 46.3, 46.9, 47.7, 49.1, 50.6, 51.9, 53.0, "
            "54.1. From FY2028 to FY2030 that is about 1.4 times what JCT says "
            "the deduction costs (JCX-56-26, p. 23: 33.1, 33.6, 34.1), although "
            "the option also gives credits back. The page does not say why. "
            "`biden_gilti_reform` is the Biden budget's country-by-country "
            "design on the law before July 2025."
        ),
        alternatives=(
            "CBO, December 2024 volume, Option 65: -$340.0B over FY2025-2034, on "
            "the law before P.L. 119-21.",
            "Tax Foundation, Options 3.0, Option 67: a flat 15% on the same "
            "profits, -$104.5B over 2027-2036.",
        ),
    ),
    BenchmarkSource(
        policy_id="export_deduction_repeal",
        provenance=LINE_ITEM,
        document=(
            "Tax Foundation, 'Options for Reforming America's Tax Code 3.0: "
            "A Policymaker's Guide to Tax Reform Trade-Offs' (July 2026), "
            "Option 64, 'Eliminate the Foreign-Derived Deduction Eligible "
            "Income Exclusion'"
        ),
        publisher="Tax Foundation",
        url=(
            "https://taxfoundation.org/tax-reform-guide/option/"
            "eliminate-the-foreign-derived-deduction-eligible-income/"
        ),
        date="2026-07",
        table="Option 64, 'Topline Estimates'",
        row="Conventional Primary Deficit Change (10-Yr)",
        page="printed p. 83",
        window="CY2027-2036",
        published_10yr_billions=-166.6,
        note=(
            "Read 2026-12-23. Measured on the law since P.L. 119-21, which set "
            "the deduction at 33.34 percent from 2026. The guide's 'How to use' "
            "page says its ten years are calendar years. `fdii_repeal` is the "
            "same change on the law before July 2025."
        ),
        alternatives=(
            "The same option's dynamic figures: -$166.6B primary, -$200.4B "
            "total.",
            "Penn Wharton Budget Model, as printed in Clausing (Brookings, June "
            "2026), Table 3: $710B over 2030-2039. The table's note says it is "
            "counted after the plan's corporate rates of 27 percent, and 29.7 "
            "percent for the largest companies.",
        ),
    ),
    BenchmarkSource(
        policy_id="pillar_two_adoption",
        provenance=LINE_ITEM_DIFFERS,
        document=(
            "Joint Committee on Taxation, JCX-22-23, 'Possible Effects of "
            "Adopting the OECD's Pillar Two, Both Worldwide and in the "
            "United States'"
        ),
        publisher="Joint Committee on Taxation",
        url=(
            "https://www.jct.gov/getattachment/"
            "07a143e4-277b-4344-b230-c499a9c16be3/"
            "OECD-Pillar-Two-Report-June-2023.pdf"
        ),
        date="2023-06",
        table=(
            "Table 2, 'Fiscal Year Federal Tax Receipt Revenue Effects for "
            "Various Scenarios', column 2023-2033"
        ),
        row=(
            "Scenario 4: Rest of the world does not enact Pillar Two; United "
            "States enacts Pillar Two in 2025, but no U.S. UTPR"
        ),
        page="report p. 10",
        window="FY2023-2033",
        published_10yr_billions=-102.6,
        note=(
            "The repository's -$80B matches no scenario JCT publishes; the "
            "nearest revenue-raising one is $102.6B (22% away). The finding "
            "that matters is not the gap but the conditioning: JCT's "
            "raiser scenarios assume the **rest of the world does not enact**. "
            "Under Scenario 2 — the rest of the world enacts and the US enacts "
            "too, which is the state of the world — JCT scores US adoption at "
            "**-$56.5B of receipts**, i.e. a revenue *loss*, the opposite sign "
            "to this benchmark. The module's own note gave a $50-120B range "
            "until December 2026, and $102.6B is inside it. "
            "The conditioning is now recorded as a **range target** in "
            "``target_revisions.py`` (``pillar_two_adoption.v2``): Scenarios 2 "
            "and 4 are the two JCT publishes for this design — US enacts, no "
            "US UTPR — and they bracket the answer at -$102.6B and +$56.5B of "
            "deficit effect, a range containing zero. This row stays "
            "``line_item_differs`` rather than becoming a confirmation, which "
            "is the point: the carried -$80B is a round editorial figure, the "
            "gap to the nearest published scenario is real, and a range "
            "revision does not close it — it says no point closes it."
        ),
        alternatives=(
            "Scenario 1 (RoW enacts, US does not): -$122.0B of US receipts.",
            "Scenario 2 (RoW enacts, US enacts): -$56.5B of US receipts.",
            "Scenario 5 (RoW does not enact, US enacts with UTPR): +$236.5B.",
        ),
    ),
    # ------------------------------------------------------------------
    # Trade
    # ------------------------------------------------------------------
    BenchmarkSource(
        policy_id="tariffs_in_force",
        provenance=LINE_ITEM_DIFFERS,
        document=_TARIFF_TRACKER_DOCUMENT,
        publisher="Tax Foundation",
        url=_TARIFF_TRACKER_URL,
        date="2026-11",
        table=_TARIFF_TRACKER_TABLE,
        row="Total",
        page="Table 5 (2026-2035 column)",
        window="2026-2035",
        published_10yr_billions=1_426.1,
        scope_differs=(
            "The two do not cover the same tariffs. Tax Foundation's total also counts "
            "the tariffs on drugs, drones, polysilicon and quartz, and the Section 122 "
            "tariffs that ended in July 2026. In its table of duties, before anything "
            "comes off for other taxes, they are $173.0B of $2,018.1B. Without them the "
            "gap would be about 19%."
        ),
        note=(
            "$1,426.1B conventional and $1,043.9B dynamic. The page prints what the "
            "tariffs raise and the row scores ending them, so the sign is turned. By "
            "line, the total is $571.6B for the July 2026 tariffs on 60 economies, "
            "$362.0B for cars, trucks and parts, $311.0B for metals, $124.0B for the "
            "other Section 232 tariffs and quartz, $20.5B for the Section 122 tariffs, "
            "$20.8B for the tariffs on some Canadian goods and $16.1B for those on "
            "Brazil. A second table on the page gives the duties before anything comes "
            "off for other taxes, $2,018.1B. The calculator leaves out $173.0B of them: "
            "$103.3B on drugs, $28.9B on aircraft and drones, $12.0B on solar products "
            "and polysilicon, $0.6B on quartz and $28.2B under Section 122. Taking "
            "those tariffs out of the net total in proportion leaves about $1,299B. "
            "The target stays the printed total, because a comparison figure has to be "
            "one that a document prints. The page does not say whether its ten years "
            "are calendar years. Its table for 2026 is, and the row counts calendar "
            "years."
        ),
        alternatives=(
            "Tax Foundation, same row, dynamic: $1,043.9B.",
            "Yale Budget Lab, 'The State of U.S. Tariffs' (24 July 2026): about $1.9 "
            "trillion over the next ten years for the tariffs of that day, before their "
            "effect on GDP.",
        ),
    ),
    BenchmarkSource(
        policy_id="tariffs_60_economies_in_force",
        provenance=LINE_ITEM,
        document=_TARIFF_TRACKER_DOCUMENT,
        publisher="Tax Foundation",
        url=_TARIFF_TRACKER_URL,
        date="2026-11",
        table=_TARIFF_TRACKER_TABLE,
        row="Section 301 Forced Labor",
        page="Table 5 (2026-2035 column)",
        window="2026-2035",
        published_10yr_billions=571.6,
        note=(
            "$571.6B conventional and $440.5B dynamic, for the tariffs of 10% to 12.5% "
            "on 60 economies since 24 July 2026. The row scores ending them, so the "
            "sign is turned."
        ),
        alternatives=("Tax Foundation, same row, dynamic: $440.5B.",),
    ),
    BenchmarkSource(
        policy_id="tariffs_metals_in_force",
        provenance=LINE_ITEM,
        document=_TARIFF_TRACKER_DOCUMENT,
        publisher="Tax Foundation",
        url=_TARIFF_TRACKER_URL,
        date="2026-11",
        table=_TARIFF_TRACKER_TABLE,
        row="Section 232 Metals",
        page="Table 5 (2026-2035 column)",
        window="2026-2035",
        published_10yr_billions=311.0,
        note=(
            "$311.0B conventional and $213.4B dynamic, for steel, aluminum, copper and "
            "goods made of them, at 50%, 25% and 15%. The row scores ending them, so the "
            "sign is turned. Table 1 of the same page puts the imports they reach at "
            "$320B in 2026, before any response. Its table of ten years of duties has "
            "$459.2B for them, before anything comes off for other taxes."
        ),
        alternatives=("Tax Foundation, same row, dynamic: $213.4B.",),
    ),
    BenchmarkSource(
        policy_id="tariffs_vehicles_in_force",
        provenance=LINE_ITEM,
        document=_TARIFF_TRACKER_DOCUMENT,
        publisher="Tax Foundation",
        url=_TARIFF_TRACKER_URL,
        date="2026-11",
        table=_TARIFF_TRACKER_TABLE,
        row="Section 232 Autos, Trucks, and Buses",
        page="Table 5 (2026-2035 column)",
        window="2026-2035",
        published_10yr_billions=362.0,
        note=(
            "$362.0B conventional and $264.4B dynamic, with the lower rates agreed with "
            "the European Union, Japan, South Korea and the United Kingdom. The row "
            "scores ending them, so the sign is turned. The same line read $386.2B in "
            "August 2026."
        ),
        alternatives=("Tax Foundation, same row, dynamic: $264.4B.",),
    ),
    BenchmarkSource(
        policy_id="tariff_all_imports_2_points",
        provenance=LINE_ITEM,
        document=(
            "CBO, Options for Reducing the Deficit: 2027 to 2036, "
            "publication 62259, Option 63"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/budget-options/63010",
        date="2026-12",
        table="Option 63 table, change in the deficit, column 2027-2036",
        row="Increase tariff rates by 2 percentage points on all imported goods",
        page="option page 63010",
        window="FY2027-2036",
        published_10yr_billions=-470.7,
        note=(
            "Net of the offset for lower income and payroll taxes, as the row is. CBO "
            "also counts $0.4B of customs user fees that are no longer collected. It "
            "starts from the tariffs in place on 31 July 2026. The row starts from "
            "those of 27 December, which add 50% on some Canadian goods and the "
            "increases set for furniture. The figure was read before the row was "
            "written, so this is no blind test."
        ),
    ),
    BenchmarkSource(
        policy_id="trump_universal_10",
        provenance=LINE_ITEM,
        document=(
            "Erica York and Alex Durante, 'How Much Revenue Can Tariffs Really "
            "Raise for the Federal Government?', Tax Foundation Fiscal Fact "
            "861"
        ),
        publisher="Tax Foundation",
        url="https://taxfoundation.org/wp-content/uploads/2025/04/FF861.pdf",
        date="2025-04",
        table="Table 3, 'Conventional Revenue Estimates, in Billions'",
        row="10 Percent Universal Tariff, column 2025-2034",
        page="report p. 4",
        window="2025-2034",
        published_10yr_billions=-2_171.1,
        note=(
            "Conventional $2,171.1B against the repository's old -$2,000B "
            "(7.9%), adopted through the ledger in Wave 4 "
            "(`trump_universal_10.v1` -> `.v2`). The -$2T was the conventional "
            "figure rounded down, not the dynamic one, but the rounding put it "
            "close enough to Tax Foundation's dynamic $1,721B to be misread as "
            "one; the retaliation tier is $1,443B (report p. 8 and p. 1). "
            "FF861's conventional column already nets the income-and-payroll "
            "offset (averaging 26.2%). `trade.py` nets it too, at JCT's rates of "
            "about 24%, so the two measure the same thing. Nothing in the module "
            "is fitted to either figure. The record's bare "
            "budgetlab.yale.edu/research link is dropped: Yale publishes no "
            "standalone 10-year figure for a 10% universal tariff."
        ),
        alternatives=(
            "Tax Foundation, same policy, dynamic: $1,721B.",
            "Tax Foundation, dynamic with tit-for-tat retaliation: $1,443B.",
        ),
    ),
    BenchmarkSource(
        policy_id="trump_china_60",
        provenance=LINE_ITEM,
        document=(
            "Committee for a Responsible Federal Budget, 'Options to Raise "
            "Tariff Revenue' (17 December 2024)"
        ),
        publisher="Committee for a Responsible Federal Budget",
        url="https://www.crfb.org/blogs/options-raise-tariff-revenue",
        date="2024-12",
        table=(
            "'Tariff Scenarios and Their Net Impact on Revenue', section "
            "'Chinese Tariffs', column 'Conventional Impact (2026-2035)'"
        ),
        row="60% Import Tariff on Chinese Goods",
        page="the post's only revenue table",
        window="FY2026-2035",
        published_10yr_billions=-650.0,
        note=(
            "Target revised 2026-09-09 (target_revisions.trump_china_60.v2) "
            "from a -$500B that was only ever a residual from somebody else's "
            "bundle. This is the only located STANDALONE ten-year "
            "conventional estimate of a 60% tariff on Chinese goods with no "
            "other tariff alongside it, and the adjacent row -- '60% Import "
            "Tariff (Assuming 10% Universal Baseline Tariff) | $575 billion' "
            "-- is what makes the $650B row unambiguously this preset's "
            "shape. Four caveats printed on the table, carried rather than "
            "adjusted: 'these options are based on the FY 2026-2035 budget "
            "window; savings would likely be 15 percent less over the FY "
            "2025-2034 budget window'; 'Numbers are rough and rounded' (to "
            "$5B, 0.8% here); 'Conventional estimates reflect the average of "
            "scenarios where lost trade is and isn't diverted to other "
            "trading partners' and 'assume... that all gained tariff revenue "
            "would be subject to income and payroll tax revenue offsets'; and "
            "an update banner noting the December 2024 estimates predate the "
            "2025 tariffs -- which is about what has since been enacted, not "
            "about the hypothetical this benchmark scores."
        ),
        alternatives=(
            "Same table, '60% Import Tariff (Assuming 10% Universal Baseline "
            "Tariff)': $575B conventional.",
            "Same table, dynamic with retaliation: $550B.",
            "Yale Budget Lab (October 2024) Table 2 p. 6: all twelve "
            "scenarios pair 60% China with a 10% or 20% broad tariff, so none "
            "is China-only.",
        ),
        searched=(
            "Before the table above was found, the search had turned up bundles, "
            "annual figures and a range. Tax Foundation scores a 60% China tariff "
            "only bundled ('Universal 20% Tariff on All Imports Plus Additional "
            "50% Tariff on Imports from China', $3,823.9B conventional over "
            "2025-2034), and its standalone China blog gives '$200 billion' as an "
            "*annual* static figure with no budget window. Another CRFB estimate "
            "is a range spanning zero: 'as much as $300 billion in net revenue "
            "over a decade or lose as much as $50 billion'. The old -$500B target "
            "was only a residual from Tax Foundation's bundle."
        ),
    ),
    BenchmarkSource(
        policy_id="auto_tariff_25",
        provenance=LINE_ITEM,
        document=(
            "Erica York, 'Trump Tariffs: Tracking the Economic Impact of the "
            "Trump Trade War' (3 March 2025), in the copy kept by the "
            "Washington International Trade Association"
        ),
        publisher="Tax Foundation",
        url="https://www.wita.org/?p=52233",
        date="2025-03",
        table="List of 10-year conventional and dynamic revenue effects",
        row="Motor Vehicle and Parts Tariffs",
        page="web page; the list has no number",
        published_10yr_billions=-404.7,
        note=(
            "$404.7B conventional and $349.8B dynamic, for the 25% tariff as it was "
            "announced, three weeks before the order of 26 March 2025 set the "
            "details. No ``window`` is recorded because the list does not say which "
            "ten years it covers. Adopted on 27 December 2026 in place of $386.2B "
            "(``auto_tariff_25.v3``), which is Tax Foundation's estimate for the "
            "tariff after its agreements with other countries. The tariffs in force "
            "have a row of their own, ``tariffs_vehicles_in_force``. Yale's estimate "
            "of the announced tariff is about half as large again, so a small gap to "
            "this one says little."
        ),
        alternatives=(
            "Yale Budget Lab (28 March 2025), 25% auto tariffs as announced: "
            "$600-650B over 2026-35, conventional.",
            "Tax Foundation tariff tracker (August 2026), after the agreements: "
            "$386.2B conventional, 2026-2035.",
        ),
    ),
    BenchmarkSource(
        policy_id="steel_tariff_25",
        provenance=LINE_ITEM,
        document=(
            "Erica York, 'Trump Tariffs: Tracking the Economic Impact of the "
            "Trump Trade War' (3 March 2025), in the copy kept by the "
            "Washington International Trade Association"
        ),
        publisher="Tax Foundation",
        url="https://www.wita.org/?p=52233",
        date="2025-03",
        table="List of 10-year conventional and dynamic revenue effects",
        row="Expanded Steel and Aluminum Tariffs",
        page="web page; the list has no number",
        published_10yr_billions=-123.9,
        note=(
            "$123.9B conventional and $123.5B dynamic, before other countries "
            "respond. The policy is the 25% tariff on every country that began "
            "on 12 March 2025, measured from the tariffs before it: the "
            "country exemptions end, aluminum goes from 10% to 25%, and "
            "products made from the metals are added. No ``window`` is "
            "recorded because the list does not say which ten years it covers; "
            "the page's other ten-year figure, for the campaign's tariffs, is "
            "for 2025 through 2034. THE FIGURE MAY BE MISPRINTED: the reason "
            "is in ``target_revisions`` (``steel_tariff_25.v2``), with the "
            "imports each estimate counts. Adopted on 24 December 2026 in "
            "place of $60B, which no document prints. Two searches in "
            "September 2026 had missed it because the tracker was rewritten "
            "when the rate doubled to 50% on 4 June 2025. The Commerce "
            "Department's 407 added product categories are in its release of "
            "19 August 2025 (https://www.bis.gov/press-release/department-"
            "commerce-adds-407-product-categories-steel-aluminum-tariffs)."
        ),
        alternatives=(
            "Tax Foundation tariff tracker (updated 23 November 2026), Table 5, "
            "Section 232 steel, aluminum and copper, mostly at 50%: $311.0B "
            "conventional / $213.4B dynamic, 2026-2035. The row read $341.4B / "
            "$235.9B when this record was written.",
            "CRFB (1 April 2026), cutting the derivative rate 50%->25% while "
            "applying it to full product value: +$70B through FY2036, revised "
            "to -$90B once the proclamation landed.",
        ),
    ),
    BenchmarkSource(
        policy_id="reciprocal_tariffs",
        provenance=LINE_ITEM_DIFFERS,
        document=(
            "Committee for a Responsible Federal Budget, 'How Much Will "
            "Trump's New Tariffs Raise?'"
        ),
        publisher="Committee for a Responsible Federal Budget",
        url="https://www.crfb.org/blogs/how-much-will-trumps-new-tariffs-raise",
        date="2025-04",
        table=(
            "'Ten-Year Scores of Trump's Tariffs, If Made Permanent', fiscal "
            "years 2025-2034"
        ),
        row=(
            "Reciprocal Tariffs: conventional $1.8 trillion (CRFB), $1.5 "
            "trillion (Tax Foundation), $1.4 trillion (Yale Budget Lab); "
            "dynamic $1.6 / $1.2 / $1.0 trillion"
        ),
        page="the post's only table",
        window="FY2025-2034",
        published_10yr_billions=-1_800.0,
        also_printed_10yr_billions=(-1_500.0, -1_400.0),
        note=(
            "Superseded by a published *range* in Wave 4 "
            "(`reciprocal_tariffs.v1` -> `.v2`, [-$1,800B, -$1,400B]) rather "
            "than by a point, and the row stays `line_item_differs` for the "
            "same reason `pillar_two_adoption` does: the anchor the "
            "registries carry is a figure inside the range, not the "
            "transcribed one, so the gap has to stay visible. The superseded "
            "-$1.2T was a **tier** error, not a magnitude error — it is "
            "exactly Tax Foundation's *dynamic* score, in a scorecard whose "
            "every other target is conventional, and below all three published "
            "conventional estimates. The three modelers scored the same "
            "announced schedule on the same fiscal window and disagree by 29%, "
            "which is what a range asserts and a point cannot. The anchor now "
            "carried is Tax Foundation's $1.5T conventional, chosen because "
            "Tax Foundation is the publisher this repository's other two "
            "tariff benchmarks are scored against. Design caveat the range "
            "does not close: the published estimates score a 10% floor rising "
            "to 50% by halving each partner's bilateral-deficit-to-imports "
            "ratio, exempting steel, aluminum, autos and parts, copper, "
            "pharmaceuticals, semiconductors and lumber. The module applies the "
            "rates printed in the order to the goods it did not exempt, so the "
            "designs agree. Yale's separate "
            "*illustrative* reciprocal proposal (18 February 2025, '$2.7-3.5 "
            "trillion over 2026-35') is a different policy again — it matches "
            "partners' tariff *and VAT* rates across goods *and services*, "
            "'the equivalent of a 13 percentage point hike in the US effective "
            "tariff rate' — and bounds nothing here."
        ),
        alternatives=(
            "Tax Foundation, same table, conventional: $1.5T — the figure the "
            "registries now carry as the in-range anchor.",
            "Yale Budget Lab, same table, conventional: $1.4T.",
            "Dynamic tier, same table: $1.6T (CRFB), $1.2T (Tax Foundation), "
            "$1.0T (Yale Budget Lab).",
            "Yale Budget Lab's illustrative reciprocal proposal (18 February "
            "2025), a different design: $2.7-3.5T over 2026-35.",
        ),
    ),
    # ------------------------------------------------------------------
    # Drug pricing
    # ------------------------------------------------------------------
    BenchmarkSource(
        policy_id="universal_insulin_cap",
        provenance=LINE_ITEM,
        document=(
            "CBO, Estimated Budgetary Effects of H.R. 6833, the Affordable "
            "Insulin Now Act, publication 57957"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/publication/57957",
        date="2022-03",
        table="Estimated budgetary effects, by fiscal year, 2022-2031",
        row=(
            "Secs. 2 and 3, Cost-Sharing for Certain Insulin Products: "
            "estimated outlays 6,566; revenues -4,793"
        ),
        page="table p. 1",
        window="FY2022-2031",
        # Outlays +$6.566B and revenues -$4.793B both widen the deficit.
        published_10yr_billions=11.4,
        note=(
            "**Sign inversion, not a magnitude gap — and now corrected on "
            "both sides.** CBO scores a $35 insulin cap extended to private "
            "plans as *adding* about $11.4B to the deficit over FY2022-2031 "
            "($6.566B of outlays plus $4.793B of forgone revenue), because "
            "capping a patient's cost sharing reallocates cost to plans and "
            "to the federal subsidy for them. The repository used to carry it "
            "as a -$15B saving; the target was moved to this row through "
            "``validation/target_revisions.py`` "
            "(universal_insulin_cap.v1 -> .v2) on 2026-09-02, after lane L7 "
            "had fixed the module half (``pharma.py`` used to credit the whole "
            "patient-side cost of insulin to the federal budget and now scores "
            "the federal share of a cost-sharing shift, +$7.0B). The residual "
            "against this figure is ~39% and is an accuracy statement, where "
            "the old 2,869% was a direction dispute between a model and a "
            "benchmark pointing opposite ways."
        ),
        alternatives=(
            "cbo.gov returns HTTP 403 to non-browser clients; the same table "
            "is reported by InsideHealthPolicy, 'CBO: Insulin Cost Cap Hikes "
            "Spending $6.6B, Lowers Revenues $4.8B' (31 March 2022).",
        ),
    ),
    BenchmarkSource(
        policy_id="medicare_negotiation_2022_law",
        provenance=LINE_ITEM,
        document=(
            "CBO, 'Estimated Budgetary Effects of Public Law 117-169, to Provide for "
            "Reconciliation Pursuant to Title II of S. Con. Res. 14'"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/system/files/2022-09/PL117-169_9-7-22.pdf",
        date="2022-09",
        table="Table 1, title I, Committee on Finance",
        row=(
            "Sec. 11001 Providing for Lower Prices for Certain High-Priced Single "
            "Source Drugs, estimated outlays -98,521"
        ),
        page="p. 5",
        window="FY2022-2031",
        published_10yr_billions=-98.521,
        note=(
            "Read 2026-12-26. The outlays by year, in $M, are zero through 2025, then "
            "-3,728, -8,317, -17,535, -21,009, -23,416 and -24,516, which sum to the "
            "printed total. The table counts sections 11002 and 11003 in this line. "
            "CBO expected prices about 50 percent lower when it made the estimate. In "
            "July 2026 (publication 62549) it expected 25 to 50 percent, with a middle "
            "value of 37.5 percent, and more spending on the drugs that will be "
            "chosen. It printed no new total for the program."
        ),
        alternatives=(
            "CBO's estimate of an earlier version of the bill, July 8, 2022: -$101.8B.",
            "CBO's slides of February 2023 (publication 58850) put the program's saving "
            "in 2031 at $25B, $14B of it in Part D and $9B in Part B.",
        ),
    ),
    BenchmarkSource(
        policy_id="insulin_private_2022",
        provenance=LINE_ITEM_DIFFERS,
        document=(
            "CBO, 'Estimated Budgetary Effects of the Improving Needed Safeguards for "
            "Users of Lifesaving Insulin Now Act', publication 58299"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/publication/58299",
        date="2022-07",
        table=(
            "Titles I and II, Patient Protections With Respect to the Cost of Insulin"
        ),
        row=(
            "Private health insurance: increases in direct spending, outlays 508; "
            "decreases in revenues -6,779"
        ),
        page="p. 1",
        window="FY2023-2032",
        # Outlays +$0.508B and revenues -$6.779B both widen the deficit.
        published_10yr_billions=7.287,
        scope_differs=(
            "The bill did more than cap what patients pay. From 2024 it tied the cap to "
            "insulins whose prices HHS had certified and barred rebates on them, which "
            "CBO said would raise net prices and premiums. The calculator scores the "
            "cap alone."
        ),
        note=(
            "Read 2026-12-26. Two printed lines of one table, which starts in FY2022 "
            "with zeros. A footnote says they cover employment-based plans, marketplace "
            "plans and the Federal Employees Health Benefits program. The cap would "
            "have started with plan years from January 1, 2023."
        ),
        alternatives=(
            "CBO on the House bill, H.R. 6833 (publication 57957): $4.793B of lost "
            "revenue over FY2022-2031. The table puts all of the bill's outlays in one "
            "line, so what private insurance costs in all cannot be read from it.",
            "The Committee for a Responsible Federal Budget (July 27, 2022) credits CBO "
            "with $5B for private plans in the House bill and $7B in the Senate bill.",
        ),
    ),
    # ------------------------------------------------------------------
    # Money for the IRS, after its cost
    # ------------------------------------------------------------------
    BenchmarkSource(
        policy_id="ira_enforcement",
        provenance=LINE_ITEM,
        document=(
            "CBO, 'Estimated Budgetary Effects of Public Law 117-169, to Provide for "
            "Reconciliation Pursuant to Title II of S. Con. Res. 14'"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/system/files/2022-09/PL117-169_9-7-22.pdf",
        date="2022-09",
        table=(
            "Estimated budgetary effects, title I (outlays), and the memorandum on "
            "nonscorable revenue"
        ),
        row=(
            "Sec. 10301 Resources, estimated outlays 79,600; memorandum, Enhancement "
            "of Internal Revenue Service Resources, revenue 180,388"
        ),
        page="pp. 5 and 3",
        window="FY2022-2031",
        published_10yr_billions=-100.8,
        note=(
            "Two printed lines from one estimate: $180,388M of extra revenue less "
            "$79,600M of outlays. The row's target was the revenue alone until "
            "2026-12-24 (`ira_enforcement.v2` -> `.v3`), beside a score that is after "
            "the cost. CBO leaves the revenue out of its official score of the law "
            "under the budget scorekeeping guidelines and prints it as a memorandum."
        ),
        alternatives=(
            "The revenue alone: $180.4B over the same years (also CBO, publication "
            "58390, August 2022).",
            "CBO's estimate from before August 2022: $203.7B of revenue.",
        ),
    ),
    BenchmarkSource(
        policy_id="double_enforcement",
        provenance=LINE_ITEM,
        document=(
            "Office of Management and Budget, Budget of the U.S. Government, Fiscal "
            "Year 2025, summary tables"
        ),
        publisher="Office of Management and Budget",
        url=(
            "https://www.govinfo.gov/content/pkg/BUDGET-2025-BUD/pdf/"
            "BUDGET-2025-BUD-26.pdf"
        ),
        date="2024-03",
        table="Table S-6, Mandatory and Receipt Proposals",
        row="Extend investments in Internal Revenue Service (IRS)",
        page="p. 155",
        window="FY2025-2034",
        published_10yr_billions=-236.7,
        note=(
            "$236,710M after the cost of the money. The table's list of receipt "
            "effects has $341.0B for the same line, so the money is $104.3B. Until "
            "2026-12-24 this row compared $16B a year of money with a figure of -$340B "
            "that no document prints for it "
            "(`double_enforcement.v1` -> `.v2`). A footnote on p. 165 says that a "
            "fuller approach could add $353B to the savings."
        ),
        alternatives=(
            "The IRS's own FY2025 budget request (pp. IRS-2 and IRS-4) describes the "
            "same plan as $104B of money that brings in $341B.",
            "The same budget's Analytical Perspectives, Table 18-2 (p. 200, "
            "https://www.govinfo.gov/content/pkg/BUDGET-2025-PER/pdf/"
            "BUDGET-2025-PER-5-3.pdf): taking back $20.2B of the 2022 law's money loses "
            "$126.6B of receipts over FY2025-2034. CBO's February 2024 report has $20B "
            "lose $43.6B through 2034, so the Treasury's return on the same money is "
            "almost three times CBO's.",
            "U.S. Treasury, The American Families Plan Tax Compliance Agenda (May 2021, "
            "p. 18): about $320B of revenue for $80B of money, before the 2022 law and "
            "before the cost.",
        ),
    ),
    BenchmarkSource(
        policy_id="irs_money_restored",
        provenance=LINE_ITEM,
        document=(
            "Committee for a Responsible Federal Budget, 'Bill Would Raise Revenue by "
            "Improving Tax Compliance'"
        ),
        publisher="Committee for a Responsible Federal Budget",
        url=(
            "https://www.crfb.org/blogs/"
            "bill-would-raise-revenue-improving-tax-compliance"
        ),
        date="2026-05",
        table="Text",
        row=(
            "The bill would likely reduce deficits by $100 billion or more over a "
            "decade, and estimates of past bills suggest $100 billion to $200 billion"
        ),
        page="web page",
        published_10yr_billions=-100.0,
        also_printed_10yr_billions=(-200.0,),
        prints_only_a_range=True,
        note=(
            "A rough range taken from CBO's estimates of earlier bills, for S. 4298 as "
            "written, which starts in fiscal 2026. The page does not say in so many "
            "words that the range is after the cost of the money. The lower end is the "
            "amount it calls likely. No ``window`` is recorded because the page says "
            "only \"over the next decade\". The row spends each of the bill's amounts a "
            "year later, because fiscal 2026 is over."
        ),
        alternatives=(
            "The Budget Lab at Yale, letter to Senator Warren (dated 24 March 2026): "
            "about -$998B over 2026-2035, after the cost. It gives much more weight "
            "than CBO to what people pay because others are audited.",
        ),
    ),
    # ------------------------------------------------------------------
    # A surtax on all income
    # ------------------------------------------------------------------
    BenchmarkSource(
        policy_id="yale2025_agi_surtax_10pp",
        provenance=LINE_ITEM,
        document=(
            "The Budget Lab at Yale, 'Budgetary and Distributional Analysis of a "
            "Progressive AGI Surtax' (5 May 2025)"
        ),
        publisher="The Budget Lab at Yale",
        url=(
            "https://budgetlab.yale.edu/sites/default/files/2025-04/"
            "TBL-WhyNot-AGISurtax-20250505.pdf"
        ),
        date="2025-05",
        table="Text",
        row="We estimate that the proposal would raise $1.5 trillion over the next ten years",
        page="Budgetary Effects; the table beside it is headed 2026-2055",
        window="2026-2035",
        published_10yr_billions=-1500.0,
        note=(
            "A rounded figure with no yearly amounts. The document says \"the next ten "
            "years\", the tax starts in 2026 and its table runs from 2026, so the window "
            "is read as 2026-2035. It names the response of capital gains and no other. "
            "The sponsors of S. 4306 quote the figure for their bill, which starts a year "
            "later and does not raise its thresholds."
        ),
        alternatives=(
            "Tax Policy Center, 2019: about $635B over ten years, for the bill of that "
            "year, quoted by its sponsors (7 November 2019). It rests on the incomes "
            "of the time.",
        ),
    ),
    BenchmarkSource(
        policy_id="tf2026_agi_surtax_5_10_12",
        provenance=LINE_ITEM,
        document=(
            "Tax Foundation, 'Details and Analysis of the Van Hollen and Booker Tax Cut "
            "Plans' (Watson and York, 16 March 2026)"
        ),
        publisher="Tax Foundation",
        url="https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/",
        date="2026-03",
        table=(
            "10-Year Revenue Effects of Senator Van Hollen's Working Americans' Tax Cut "
            "Act, 2026-2035"
        ),
        row="Millionaire Surtax, conventional",
        page="Revenue Effects",
        window="2026-2035",
        published_10yr_billions=-1476.7,
        note=(
            "The table also has a figure with economic feedback, 1,180.6. The page does not "
            "say how much gains or other income respond. The bill also taxes estates and "
            "trusts, and the page does not say whether its figure does."
        ),
        alternatives=(
            "Penn Wharton Budget Model, 16 March 2026: -1,630.4 for fiscal 2026-2035, with "
            "thresholds that do not rise with prices.",
            "The Budget Lab at Yale, 12 March 2026: a table that is a picture, and the "
            "statement that the surtax about pays for the tax cut, which costs about "
            "$1.6 trillion.",
        ),
    ),
    BenchmarkSource(
        policy_id="tf2026_income_tax_limit",
        provenance=LINE_ITEM,
        document=(
            "Tax Foundation, 'Details and Analysis of the Van Hollen and Booker Tax Cut "
            "Plans' (Watson and York, 16 March 2026)"
        ),
        publisher="Tax Foundation",
        url="https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/",
        date="2026-03",
        table=(
            "10-Year Revenue Effects of Senator Van Hollen's Working Americans' Tax Cut "
            "Act, 2026-2035"
        ),
        row="Alternative Maximum Tax, conventional",
        page="Revenue Effects",
        window="2026-2035",
        published_10yr_billions=1563.0,
        note="The table also has a figure with economic feedback, 1,359.8.",
        alternatives=(
            "Penn Wharton Budget Model, 16 March 2026: 1,366.5 for fiscal 2026-2035. By "
            "year: 12.8, 124.5, 127.6, 136.8, 155.4, 157.8, 158.4, 162.4, 163.2, 167.6.",
            "The Budget Lab at Yale, 12 March 2026: about $1.6 trillion over the same years.",
        ),
    ),
    BenchmarkSource(
        policy_id="tf2026_keep_your_pay_act",
        provenance=LINE_ITEM,
        document=(
            "Tax Foundation, 'Details and Analysis of the Van Hollen and Booker Tax Cut "
            "Plans' (Watson and York, 16 March 2026)"
        ),
        publisher="Tax Foundation",
        url="https://taxfoundation.org/research/all/federal/van-hollen-cory-booker-tax-cut-plans/",
        date="2026-03",
        table="10-Year Revenue Effects of Senator Booker's Keep Your Pay Act, 2026-2035",
        row="Total, conventional",
        page="Revenue Effects",
        window="2026-2035",
        published_10yr_billions=6712.5,
        note=(
            "The parts: standard deduction 5,875.4, child credit 1,795.4, earned income credit "
            "111.9, higher rates -1,070.2. With economic feedback the total is 6,913.8. Taxes on "
            "companies that were announced with the bill are in neither the bill nor the total."
        ),
        alternatives=(
            "Penn Wharton Budget Model, 11 March 2026: 4,985.0 for fiscal 2026-2035. The parts: "
            "standard deduction 5,105.4, child credit 1,261.6, earned income credit 63.8, "
            "higher rates -1,445.8.",
            "The Budget Lab at Yale, 12 March 2026, corrected 17 March: about $5.4 trillion "
            "over the same years.",
        ),
    ),
    BenchmarkSource(
        policy_id="jct2024_buyback_tax_4pct",
        provenance=LINE_ITEM_DIFFERS,
        document=(
            "Committee for a Responsible Federal Budget, 'The Fiscal Impact of the Harris and "
            "Trump Campaign Plans' (October 2024), which quotes the Joint Committee"
        ),
        publisher="Joint Committee on Taxation",
        url=(
            "https://www.crfb.org/sites/default/files/media/documents/CRFB_US%20Budget%20Watch%202024_"
            "The%20Fiscal%20Impact%20of%20the%20Harris%20and%20Trump%20Campaign%20Plans_Final_10062024.pdf"
        ),
        date="2024-10",
        table="Notes",
        row="Note 16, the estimates of a tax of 4 percent on stock buybacks",
        page="p. 32",
        window="FY2025-2034",
        published_10yr_billions=-79.0,
        also_printed_10yr_billions=(-166.0, -129.0),
        scope_differs=(
            "The proposal also taxes more of the buybacks of foreign companies, the ones that run "
            "through a foreign subsidiary of their American business. The calculator scores the "
            "higher rate alone."
        ),
        note=(
            "Read 2026-12-27. No table of the Joint Committee's own was found. CBO's analysis "
            "of the President's 2025 budget (publication 60438, p. 5) says that the Joint "
            "Committee's estimate was $87B below the Administration's, which is $165,966 million "
            "for FY2025-2034, so the two documents agree on $79B. Neither says why. The "
            "proposal covers buybacks after December 31, 2023 (General Explanations, March "
            "2024, pp. 4-5). In August 2022 the Joint "
            "Committee expected today's 1% to bring $73,686 million over FY2022-2031 "
            "(JCX-18-22), and $8.6B a year over 2025-2031."
        ),
        alternatives=(
            "Treasury, General Explanations of the Administration's Fiscal Year 2025 Revenue "
            "Proposals, March 2024, p. 239: -$165,966 million for FY2025-2034. "
            "https://home.treasury.gov/system/files/131/General-Explanations-FY2025-Table.pdf",
            "Tax Foundation, June 2024: -$78.9B for 2025-2034, which leaves out a move from "
            "buybacks to dividends. "
            "https://taxfoundation.org/research/all/federal/biden-budget-2025-tax-proposals/",
            "Penn Wharton Budget Model, 22 May 2024: -$129B for FY2025-2034. "
            "https://budgetmodel.wharton.upenn.edu/p/2024-05-22-president-bidens-fy2025-budget-proposal/",
            "Penn Wharton Budget Model, 13 January 2025: -$246.4B for FY2026-2035, without a "
            "start date. https://budgetmodel.wharton.upenn.edu/estimates/"
            "2025-01-13-raise-the-excise-tax-rate-on-stock-repurchases/doc.pdf",
        ),
    ),
    BenchmarkSource(
        policy_id="jct2021_bbba_high_income_surcharge",
        provenance=LINE_ITEM_DIFFERS,
        document=(
            "Joint Committee on Taxation, 'Estimated Budget Effects of the Revenue "
            "Provisions of Title XIII - Committee on Ways and Means' of H.R. 5376, as "
            "passed by the House of Representatives (JCX-46-21, 19 November 2021)"
        ),
        publisher="Joint Committee on Taxation",
        url="https://www.jct.gov/publications/2021/jcx-46-21/",
        date="2021-11",
        table="Subtitle H, Part 2, Tax Increases for High-Income Individuals",
        row="3. Surcharge on high income individuals, estates, and trusts",
        page="p. 6",
        window="FY2022-2031",
        published_10yr_billions=-227.771,
        scope_differs=(
            "The tax also applied to estates and trusts, from $200,000 of income. The "
            "calculator reads the returns of people only."
        ),
        note=(
            "By year, FY2022-2031, in millions: 40,035, -18,667, 22,215, 23,436, "
            "24,332, 24,223, 25,465, 27,540, 28,779, 30,413. The first two years are "
            "sales brought forward into 2021, before the tax would have started. The "
            "calculator has them too, but far fewer."
        ),
    ),
    # ------------------------------------------------------------------
    # Climate / energy
    # ------------------------------------------------------------------
    BenchmarkSource(
        policy_id="halve_clean_energy_credits",
        provenance=LINE_ITEM_DIFFERS,
        document=(
            "Tax Foundation, 'Options for Reforming America's Tax Code 3.0: "
            "A Policymaker's Guide to Tax Reform Trade-Offs' (July 2026), "
            "Option 75, 'Reform Green Energy Tax Credits'"
        ),
        publisher="Tax Foundation",
        url=(
            "https://taxfoundation.org/tax-reform-guide/option/"
            "reform-green-energy-tax-credits/"
        ),
        date="2026-07",
        table="Option 75, 'Topline Estimates'",
        row="Conventional Primary Deficit Change (10-Yr)",
        page="the option's topline table",
        window="CY2027-2036",
        published_10yr_billions=-123.7,
        scope_differs=(
            "Tax Foundation also ends the extra credit for plants in certain places and the rules on "
            "wages. The calculator has no amount for either and halves the whole cost, the older "
            "credits for plants begun before 2025 included."
        ),
        note=(
            "Read 2027-01-02. The page has no yearly amounts. It does not say from when the change "
            "counts, or whether plants that already run and the older credits for electricity are in. "
            "With economic feedback its primary figure is the same, and with interest it is -$153.7B."
        ),
    ),
    BenchmarkSource(
        policy_id="repeal_ira_credits",
        provenance=LINE_ITEM_DIFFERS,
        document=(
            "William McBride, 'Testimony: The Inflation Reduction Act's Green "
            "Energy Tax Credits', Tax Foundation, submitted to the U.S. House "
            "Committee on Oversight and Government Reform"
        ),
        publisher="Tax Foundation",
        url=(
            "https://taxfoundation.org/testimony/"
            "inflation-reduction-act-ira-green-energy-tax-credits/"
        ),
        date="2025-05",
        table="Testimony text (the document states the figure in prose)",
        row=(
            "'We have estimated that full repeal of the credits would reduce "
            "deficits by $851 billion over the next decade (2025-2034).'"
        ),
        page="testimony body",
        window="2025-2034",
        published_10yr_billions=-851.0,
        scope_differs=(
            "In Tax Foundation's estimate some costs go on for up to ten years, because plants that "
            "already run keep the credit for the electricity they make. The calculator ends the "
            "credits for them too."
        ),
        note=(
            "Target revised 2026-09-09 "
            "(target_revisions.repeal_ira_credits.v2) from an untraceable "
            "-$783B. The document draws the line this benchmark had been on "
            "the wrong side of, in its own words: 'The latest tax expenditure "
            "estimates from the Treasury Department and JCT indicate the cost "
            "of the credits has grown to about $1.2 trillion over the next "
            "decade (2025-2034)' -- a cost, against $851B of deficit "
            "reduction from eliminating them. WHY NOT JCT: JCX-7-23 (26 April "
            "2023) scores Title III of H.R. 2811, captioned 'REPEAL MARKET "
            "DISTORING GREEN TAX CREDITS' [sic], at a NET TOTAL of $515,078M "
            "over FY2023-2033 -- an actual scorekeeper on actual bill text, "
            "and the first instinct is to prefer it. Two things printed on "
            "the document stop that: footnote [1], 'Estimates of outlay "
            "effects presently unavailable', is attached to eleven of its "
            "lines, so the total is revenue-only; and items 11 and 12 read "
            "'Presently Unavailable', so all three clean-vehicle credits are "
            "outside the total. An acknowledged-incomplete total is a lower "
            "bound, and adopting a lower bound as a point target would "
            "measure the missing lines. Until 2 January 2027 the climate module had the "
            "superseded $783B typed in, and the row was grouped with the tuned ones. Now it adds "
            "up what the Treasury's list of November 2024 says each credit costs, "
            "$1,157B over 2025-2034, which is also where Tax Foundation's estimate starts. "
            "Tax Foundation's article of March 2025 prints its estimate by credit: $170.2B for "
            "electricity by output, where the list has $304.1B, and $192.9B for vehicles, "
            "where it has $206.0B (planning/lanes/REVIEW_clean_energy_credits.md)."
        ),
        alternatives=(
            "JCT JCX-7-23, H.R. 2811 Title III NET TOTAL: $515.078B over "
            "FY2023-2033 (revenue-only; clean-vehicle credits excluded).",
            "CRFB's summary of CBO pub. 59102 lists 'Repeal energy tax "
            "credits and spending' at $540B over FY2024-2033 -- a different "
            "scope (credits plus spending) and a different window.",
            "Tax Foundation's March 2025 blog states the same estimate the "
            "adopted testimony does: repealing all the IRA green-energy "
            "credits raises about $851B over 2025-2034 on a conventional "
            "basis.",
        ),
        searched=(
            "The record cites 'CBO, budgetary effects of the energy-related "
            "tax provisions of P.L. 117-169 (upward revision)'. No CBO "
            "publication matching that description was located, and -$783B "
            "appears in no CBO or JCT document found. What does exist: JCT's "
            "original score, JCX-18-22, 'SUBTITLE D - ENERGY SECURITY' = "
            "-$205.2B of revenue over FY2022-2031; JCT's score of the enacted "
            "terminations in JCX-35-25 (1 July 2025) = $499.1B over "
            "FY2025-2034; and CRFB reading CBO's 2024 baseline, which gives "
            "'almost $870 billion through 2031' and 'closer to $800 billion' "
            "through 2033 absent the EPA emissions rule. That last figure is "
            "the likely origin of -783 — and it is a *projection of what the "
            "credits will cost*, not a scored repeal, which is a different "
            "quantity. The climate module's yearly amount was that figure "
            "restated until 2 January 2027, so the 0.0% error it once had was "
            "never evidence of anything."
        ),
    ),
    BenchmarkSource(
        policy_id="repeal_ev_credits",
        provenance=LINE_ITEM,
        document=(
            "Joint Committee on Taxation, JCX-35-25, estimated budget effects "
            "of the revenue provisions of H.R. 1 as passed by the Senate"
        ),
        publisher="Joint Committee on Taxation",
        url=(
            "https://www.jct.gov/getattachment/"
            "eb21dc77-6439-4fc3-8f5d-fc23a8c377e0/x-35-25.pdf"
        ),
        date="2025-07",
        table="Chapter 5, Subchapter A, fiscal years 2025-2034",
        row=(
            "Termination of previously-owned clean vehicle credit (sec. 25E) 7,430 + "
            "Termination of clean vehicle credit (sec. 30D) 77,829 + Termination of "
            "qualified commercial clean vehicles credit (sec. 45W) 104,516"
        ),
        page="p. 3 (PDF p. 5)",
        window="FY2025-2034",
        published_10yr_billions=-189.8,
        note=(
            "JCT's three rows on vehicles add to $189,775M. Until 2 January 2027 the page left "
            "out the credit for used vehicles and the figure was the other two, $182.3B "
            "(`target_revisions.repeal_ev_credits.v2` -> `.v3`). The page now rests on the "
            "Treasury's list, which has one line for the vehicle credits. The list's text "
            "names only the credit for new vehicles. It is read as all three, because nine "
            "tenths of the tax that is not paid in it is companies' tax and no other line has "
            "the other two. In fiscal 2032, the last full year, JCT's three rows add to "
            "$41.9B and the list's line, with its payments, has $41.6B. When the credits were "
            "enacted, JCX-18-22 scored the three at $12.5B over FY2022-2031."
        ),
        alternatives=(
            "Tax Foundation, March 2025, from the same list as the calculator: ending the "
            "clean vehicle credits raises $192.9B over 2025-2034.",
            "Without sec. 25E (used vehicles), JCT's rows add to $182.3B.",
        ),
    ),
    # Lane BL1: P.L. 119-21's temporary deductions kept past 2028.
    BenchmarkSource(
        policy_id="ss_chained_cpi_cola",
        provenance=LINE_ITEM,
        document="Options for Reducing the Deficit: 2025 to 2034 (publication 60557)",
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/budget-options/60919",
        date="2024-12",
        table="Option 27",
        row="Change in outlays, Social Security",
        page="35",
        window="FY2025-2034",
        published_10yr_billions=-204.2,
        note=(
            "Starts January 2026. The whole option, with other programs, is -278.0."
        ),
    ),
    BenchmarkSource(
        policy_id="ss_cover_state_local",
        provenance=LINE_ITEM,
        document="Options for Reducing the Deficit: 2025 to 2034 (publication 60557)",
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/budget-options/60952",
        date="2024-12",
        table="Option 63",
        row="Decrease in the deficit",
        page="74",
        window="FY2025-2034",
        published_10yr_billions=-148.8,
        note=(
            "Starts January 2025. Estimated by JCT, net of an income-and-payroll offset."
        ),
    ),
    BenchmarkSource(
        policy_id="keep_tips_deduction",
        provenance=LINE_ITEM,
        document=(
            "CBO letter to Senator Merkley on making temporary provisions of "
            "P.L. 119-21 permanent (publication 61466), data file"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/publication/61466",
        date="2025-08",
        table="Table 2, cost of extension",
        row="Deduction for tips (sec. 70201)",
        page="data file, Table 2",
        window="FY2025-2034",
        published_10yr_billions=52.0,
        note=(
            "Conventional cost of extending the deduction beyond 2028 on CBO's "
            "January 2025 baseline, estimated with JCT. Printed in whole billions."
        ),
    ),
    BenchmarkSource(
        policy_id="keep_overtime_deduction",
        provenance=LINE_ITEM,
        document=(
            "CBO letter to Senator Merkley on making temporary provisions of "
            "P.L. 119-21 permanent (publication 61466), data file"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/publication/61466",
        date="2025-08",
        table="Table 2, cost of extension",
        row="Deduction for overtime (sec. 70202)",
        page="data file, Table 2",
        window="FY2025-2034",
        published_10yr_billions=137.0,
        note=(
            "Conventional cost of extending the deduction beyond 2028 on CBO's "
            "January 2025 baseline, estimated with JCT. Printed in whole billions."
        ),
    ),
    BenchmarkSource(
        policy_id="keep_senior_deduction",
        provenance=LINE_ITEM,
        document=(
            "CBO letter to Senator Merkley on making temporary provisions of "
            "P.L. 119-21 permanent (publication 61466), data file"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/publication/61466",
        date="2025-08",
        table="Table 2, cost of extension",
        row="Deduction for seniors (sec. 70103)",
        page="data file, Table 2",
        window="FY2025-2034",
        published_10yr_billions=129.0,
        note=(
            "Conventional cost of extending the deduction beyond 2028 on CBO's "
            "January 2025 baseline, estimated with JCT. Printed in whole billions."
        ),
    ),
    BenchmarkSource(
        policy_id="keep_car_loan_deduction",
        provenance=LINE_ITEM,
        document=(
            "CBO letter to Senator Merkley on making temporary provisions of "
            "P.L. 119-21 permanent (publication 61466), data file"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/publication/61466",
        date="2025-08",
        table="Table 2, cost of extension",
        row="Deduction for car-loan interest (sec. 70203)",
        page="data file, Table 2",
        window="FY2025-2034",
        published_10yr_billions=66.0,
        note=(
            "Conventional cost of extending the deduction beyond 2028 on CBO's "
            "January 2025 baseline, estimated with JCT. Printed in whole billions."
        ),
    ),
    # ------------------------------------------------------------------
    # Out-of-sample targets attributed to the Tax Policy Center
    #
    # All three carry a bare taxpolicycenter.org homepage link. TPC's sitemap
    # was enumerated in full (11 sub-sitemaps, ~20,600 URLs, ~6,500
    # model-estimate pages) looking for the tables behind them. None was
    # found. ``top_rate_45`` is retired as a result (plan §5, and
    # ``preregistered.py``); the other two are recorded here as open owner
    # decisions rather than withdrawn, because the plan named only the first.
    # ------------------------------------------------------------------
    BenchmarkSource(
        policy_id="top_rate_45",
        provenance=SECONDHAND,
        document="",
        publisher="Tax Policy Center",
        date="2023",
        window="FY2024-2033",
        searched=(
            "RETIRED, not merely unsourced. TPC's full sitemap contains no "
            "table for a 45% ordinary rate at any date: the only '45 percent' "
            "slugs are the estate-tax top rate and an EITC phase-in rate, none "
            "of TPC's 82 t23-* tables is a top-rate table, and its top-rate "
            "collections are all pre-2010 (36% / 39.6% / 37.5%). CBO and JCT "
            "publish no +8pp top-bracket option; the closest CBO options are "
            "+1pp on all rates (-$1,185.3B) and +2pp on the four highest "
            "brackets (-$569.5B), both already in the battery. PWBM (May 2025, "
            "FY2026-2035) brackets the plausible range at $401.6B for "
            "reverting the top bracket to 39.6% and $222.4B for a new 39.6% "
            "bracket above $1M, which makes -$420B for +8pp above $609,350 "
            "implausibly low."
        ),
    ),
    BenchmarkSource(
        policy_id="illustrative_top_rate_5pp",
        provenance=SECONDHAND,
        document="",
        publisher="Tax Policy Center",
        date="2023-06",
        window="FY2024-2033",
        searched=(
            "Same sweep as top_rate_45, same result: no TPC table states "
            "-$700B for a +5pp top rate above $1M. The record's own name and "
            "notes call it 'Illustrative', which reads as self-declared "
            "synthetic. Kept live because the plan named only top_rate_45 for "
            "retirement and withdrawing an in-battery case is an owner "
            "decision; flagged in docs/VALIDATION.md. For scale, PWBM scores a "
            "new 39.6% bracket above $1M — a +2.6pp change on the same "
            "threshold — at $222.4B over FY2026-2035. "
            "**RETIRED in lane R2**, which added the half of the search Phase E "
            "did not run: the individual-rate option of all four CBO Options "
            "volumes (2018 pub. 54667 Option 1, 2020 pub. 56783 Option 1, 2022 "
            "pub. 58164 Option 13, 2024 pub. 60557 Option 45). Every "
            "alternative in all four is a uniform change at a bracket boundary "
            "or an AGI surtax at the standard deduction, the fourth-bracket "
            "floor, $20,000/$40,000 or $100,000/$200,000 - no scorekeeper "
            "prices a rate change at a $1,000,000 threshold at all. "
            "ROUTE_TO_8_5.md §1 R2 is the plan that names this row, so the "
            "owner decision docs/VALIDATION.md has carried since Phase E is "
            "taken rather than deferred again."
        ),
    ),
    BenchmarkSource(
        policy_id="warren_ultramillionaire_surtax_3pp",
        provenance=SECONDHAND,
        document="",
        publisher="Tax Policy Center",
        date="2020",
        window="FY2021-2030",
        searched=(
            "No TPC table states -$350B for a 3pp surtax on AGI above $2M. "
            "TPC's only AGI-surtax revenue table is T19-0037, 'Surtax on "
            "Adjusted Gross Income (AGI) Options', 23 September 2019, whose "
            "Option 1 is 'a 10 percent surtax on AGI in excess of $2 million, "
            "unindexed' at $585.3B over 2019-2029 (Option 3, with a $1M "
            "threshold for non-joint filers, $633.9B). That implies roughly "
            "$58.5B per percentage point at the $2M threshold, so a 3pp "
            "version is on the order of $175B — about half the carried target. "
            "The record's ``agi_inclusive_base=True`` flag is confirmed "
            "correct by TPC's definition (the surtax applies to AGI in excess "
            "of the threshold); the magnitude is what is unsupported. "
            "**RETIRED in lane R2.** R2 read the whole simulation rather than "
            "the one table: *AGI Surtax Options* is thirteen tables, T19-0037 "
            "through T19-0050, and every one of them is a 10 percent surtax - "
            "there is no 3pp table to find, and no CBO Options volume prices a "
            "surtax at a $2M threshold in any of its four editions. Scaling "
            "T19-0037 to 3pp would construct a target rather than read one, "
            "and CBO's own warning that large surtaxes are not proportional "
            "says the scaling would be wrong as well as inadmissible. The "
            "sharper finding is that the row's NAME is wrong: Warren's "
            "Ultra-Millionaire Tax Act is a wealth tax on net worth (2% above "
            "$50M, 3% above $1B), so the 3pp is a wealth rate on an income "
            "base and this shape matches no proposal anybody scored - which is "
            "why no search could have succeeded."
        ),
        alternatives=(
            "TPC T19-0037 Option 1: 10pp surtax on AGI over $2M = $585.3B "
            "(2019-2029), i.e. ~$58.5B per percentage point.",
        ),
    ),
    # ------------------------------------------------------------------
    # Payroll
    # ------------------------------------------------------------------
    BenchmarkSource(
        policy_id="ss_cap_90_pct",
        provenance=LINE_ITEM,
        document=(
            "CBO, Options for Reducing the Deficit: 2025 to 2034, "
            "publication 60557, Option 62, 'Increase the Maximum Taxable "
            "Earnings for the Social Security Payroll Tax'"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/budget-options/60955",
        date="2024-12",
        table=(
            "Option 62 table, stub 'Decrease (-) in the deficit', column "
            "2025-2034"
        ),
        row="Raise the taxable share to 90 percent of earnings",
        page="report p. 73 (PDF p. 79)",
        window="FY2025-2034",
        published_10yr_billions=-727.6,
        note=(
            "Target revised 2026-12-23 (target_revisions.ss_cap_90_pct.v2) "
            "from -$800B, which was the December 2018 volume's $804.9B of "
            "revenue over FY2019-2028, rounded. CBO states the design in "
            "dollars: by the Joint Committee on Taxation's estimate a maximum "
            "of $305,100 would have covered 90 percent of earnings in 2024, "
            "and it would grow with average wages. CBO's figure is net of the "
            "lower income and payroll taxes that follow from the employer "
            "half, which the module also takes off, and of higher Social "
            "Security benefits (footnote a), which it does not."
        ),
        alternatives=(
            "Same option, 2018 volume (Option 20), revenue line: $804.9B over "
            "FY2019-2028; deficit reduction $785.1B once the benefit effect "
            "is netted.",
            "Tax Foundation, Options 3.0, Option 44: $1,295.3B conventional "
            "over 2027-2036, with a maximum of $346,000 from 2027.",
        ),
    ),
    BenchmarkSource(
        policy_id="ss_donut_250k",
        provenance=LINE_ITEM,
        document=(
            "CBO, Options for Reducing the Deficit: 2025 to 2034, "
            "publication 60557, Option 62, 'Increase the Maximum Taxable "
            "Earnings for the Social Security Payroll Tax'"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/publication/60557",
        date="2024-12",
        table=(
            "Option 62 table, stub 'Decrease (-) in the deficit', column "
            "2025-2034"
        ),
        row="Subject earnings greater than $250,000 to payroll taxes",
        page="report p. 73 (PDF p. 79)",
        window="FY2025-2034",
        published_10yr_billions=-1426.8,
        note=(
            "Target revised 2026-09-09 (target_revisions.ss_donut_250k.v2) "
            "from an untraceable -$2,700B. CBO's own text matches the "
            "module's design twice: 'The second alternative would apply the "
            "12.4 percent payroll tax to earnings over $250,000 in addition "
            "to earnings below the maximum taxable amount under current "
            "law... The taxable maximum would continue to grow with average "
            "wages, but the $250,000 threshold would not change, so the gap "
            "between the two would shrink', and 'The current-law taxable "
            "maximum would still be used for calculating benefits, so "
            "scheduled benefits would not change under this alternative' -- "
            "which is OCACT E2.5's 'do not provide benefit credit'. Two "
            "wedges stated rather than adjusted: CBO's table note reads 'An "
            "offset to reflect reduced income and payroll taxes has been "
            "applied to the estimates in this table' without printing its "
            "size, and the payroll module takes off its own, worked out from "
            "the tax rates of the people who pay; and footnote 'a', 'Estimates include "
            "increased outlays for additional payments of Social Security "
            "benefits', is attached to alternative 1 ONLY, because this "
            "alternative changes no scheduled benefit. cbo.gov returns HTTP "
            "403 to scripted clients; the figure is independently in this "
            "repository, transcribed with its annual path by "
            "scripts/extract_cbo_options.py to "
            "data_files/validation/cbo_options_2025_2034_alternatives.csv "
            "(row 62.2)."
        ),
        alternatives=(
            "Same alternative, 2018 volume (Option 20), revenue line: "
            "$1,222.6B over FY2019-2028.",
            "Same alternative, 2020 volume (Option 17), revenue line: "
            "$1,024.0B over FY2021-2030.",
            "Same alternative, 2022 volume (Option 9), deficit line: "
            "$1,203.9B over FY2023-2032.",
        ),
        searched=(
            "Kept as the record of why the target moved on 2026-09-09. "
            "The record credited the Social Security Trustees, and OCACT does "
            "score this provision — E2.5, 'Apply 12.4 percent payroll tax rate "
            "on earnings above $250,000 starting in 2026...' — but **publishes "
            "no dollar figures for it at all**. Its detailed table (run 418) "
            "reports only percentages of taxable payroll and trust-fund "
            "ratios: change in the long-range actuarial balance +2.50% of "
            "payroll, reserve depletion moving 2034 to 2057. So -$2.7T cannot "
            "come from the cited source. The widely repeated '$2.7 trillion "
            "over 10 years' traces only to a Peter G. Peterson Foundation "
            "explainer that attributes it to 'the Social Security Trustees' "
            "with no report year and no run number. Published 10-year dollar "
            "figures for the same design are roughly half that: CBO (13 "
            "December 2018) $1,222.6B over FY2019-2028, and CBO's 2024 volume "
            "$1,426.8B over FY2025-2034 (Option 62 alternative 2)."
        ),
    ),
    BenchmarkSource(
        policy_id="ss_eliminate_cap",
        provenance=LINE_ITEM,
        document=(
            "CBO, Options for Reducing the Deficit: 2027 to 2036, "
            "publication 62259, Option 49, 'Subject All Earnings to the "
            "Social Security Payroll Tax'"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/budget-options/62996",
        date="2026-12",
        table="Option 49 table, change in the deficit, column 2027-2036",
        row=(
            "Subject all earnings to the tax, with no additional benefits for "
            "earnings above the taxable maximum"
        ),
        page="option page 62996",
        window="FY2027-2036",
        published_10yr_billions=-1893.3,
        note=(
            "Target revised 2026-12-23 (target_revisions.ss_eliminate_cap.v2) "
            "from an untraceable -$3,200B. This is the first time CBO has "
            "scored elimination: its 2018, 2020, 2022 and 2024 volumes offer "
            "a 90 percent taxable share and the $250,000 donut and nothing "
            "else. The tax takes effect in January 2027 and benefits are "
            "still computed on earnings up to the current-law maximum, which "
            "is the module's design. An offset for lower income and payroll "
            "taxes is included, as it is in the module."
        ),
        alternatives=(
            "Same option, benefits on all taxed earnings: $1,827.2B.",
            "Tax Foundation (24 June 2026): $3.2T conventional / $1.5T after "
            "economic effects, 2027-2036, no benefit credit.",
            "Tax Policy Center (9 July 2026): about $2.5T, 2026-2036, no "
            "benefit credit.",
            "SSA OACT, Medicare and Social Security Fair Share Act letter "
            "(11 July 2023) Table 1b.n: $3,035.1B nominal over 2023-2032 -- "
            "a $400,000 donut, not elimination.",
            "PGPF: '$3.4 trillion over 10 years (2026 to 2035)' -- with "
            "benefit credit.",
        ),
        searched=(
            "Kept as the record of why the target moved. The record credited "
            "the Social Security Trustees. OCACT does score the design (E2.1, "
            "'Eliminate the taxable maximum in years 2026 and later... Do not "
            "provide benefit credit for earnings above the current-law taxable "
            "maximum'), and only in percent of taxable payroll: run 415 gives "
            "+2.55% of payroll and moves depletion from 2034 to 2059. No "
            "Trustees document prints -$3.2T. Lane H9 searched again on "
            "2026-09-09 and left the target alone, because no CBO volume "
            "scored elimination then and because the Tax Foundation's $3.2 "
            "trillion of June 2026 equals the carried figure to the digit it "
            "states, so adopting it would have presented a constant typed in "
            "to produce -$3.2T as confirmed by a later document."
        ),
    ),
    BenchmarkSource(
        policy_id="expand_niit",
        provenance=LINE_ITEM,
        document=(
            "CBO, Options for Reducing the Deficit: 2027 to 2036, "
            "publication 62259, Option 56, 'Expand the Base of the NIIT to "
            "Include the Income of Active Participants in S Corporations and "
            "Limited Partnerships'"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/budget-options/63003",
        date="2026-12",
        table="Option 56 table, change in the deficit, column 2027-2036",
        row="Decrease (-) in the deficit",
        page="option page 63003",
        window="FY2027-2036",
        published_10yr_billions=-342.2,
        note=(
            "Target revised 2026-12-23 (target_revisions.expand_niit.v2) from "
            "-$250B, a rounding of JCT's November 2021 estimate. JCT made this "
            "one too, on the law since P.L. 119-21, with the tax starting in "
            "January 2027. By year, FY2027-2036: 17.9, 33.7, 33.5, 33.6, 33.5, "
            "34.6, 36.0, 37.8, 39.7, 41.9. The payroll module repeats that "
            "path, so the row reports with the tuned ones."
        ),
        alternatives=(
            "JCT, JCX-46-21 (November 2021), p. 6, Subtitle H, Part 2, item 1 "
            "of the House-passed Build Back Better bill: -$252.2B over "
            "FY2022-2031. The old target was this figure, rounded.",
            "CBO, December 2024 volume, Option 53: -$420.0B over FY2025-2034, "
            "on the law before P.L. 119-21.",
            "Treasury, FY2025 Green Book, 'Apply the net investment income tax "
            "to pass-through business income of high-income taxpayers': "
            "-$393.2B over FY2025-2034, limited to incomes above $400,000.",
            "Tax Foundation, Options 3.0 (July 2026), Option 12, all active "
            "pass-through income: -$469.6B over calendar years 2027-2036.",
        ),
    ),
    # ------------------------------------------------------------------
    # Tax expenditures
    # ------------------------------------------------------------------
    BenchmarkSource(
        policy_id="eliminate_salt",
        provenance=LINE_ITEM,
        document=_CBO_OPTIONS,
        publisher="Congressional Budget Office",
        url=_CBO_OPTIONS_URL,
        date=_CBO_OPTIONS_DATE,
        table="Option 49, 'Eliminate or Limit Itemized Deductions'",
        row="Eliminate state and local tax deductions",
        page="report p. 59; PDF p. 65",
        window=_CBO_OPTIONS_WINDOW,
        published_10yr_billions=-1_621.0,
        note=(
            "$1,621.0B against the repository's old -$1,200B (35%), adopted "
            "through the ledger in Wave 4 (`eliminate_salt.v1` -> `.v2`). "
            "CBO's option is the clean match to the policy label — eliminate "
            "the SALT deduction, nothing else — on the same ten-year window. The "
            "record's 'JCT estimate' attribution had no clean counterpart: "
            "JCT's nearest figure, JCX-46-17 item I.D.1, is $1,253.4B over "
            "FY2018-2027 but repeals most itemized deductions while *keeping* "
            "$10,000 of real property tax, so it is both broader and narrower "
            "than this policy. CBO measures the option on a baseline where the "
            "cap lapses after 2025, and P.L. 119-21 has since replaced that "
            "world with a $40,000 cap through 2029 reverting to $10,000 in "
            "2030. The row is priced on CBO's lapsed cap "
            "(`scenarios.SALT_SCORING_BASELINES`). Not leakage: PR #100 "
            "replaced the leaked `annual_cost_no_cap = 120.0` (the superseded "
            "target over ten) with $89.55B computed from IRS SOI Table 2.1. The "
            "factory kept an amount set to the superseded target until "
            "2026-12-24, when planning/lanes/REVIEW_older_figures.md took it "
            "out. Since 2026-12-26 the row is worked out from who would itemize "
            "(planning/lanes/REVIEW_salt_method.md)."
        ),
        alternatives=(
            "JCT JCX-46-17 (2 November 2017) item I.D.1, a broader itemized-"
            "deduction repeal retaining $10,000 of property tax: $1,253.4B "
            "over FY2018-2027.",
            "CBO Option 49, eliminate *all* itemized deductions: $3,423.5B.",
        ),
    ),
    BenchmarkSource(
        policy_id="cap_employer_health",
        provenance=SECONDHAND,
        document="",
        publisher="Congressional Budget Office",
        # The figure's most likely origin, per the search below: Budget
        # Options Volume 1 (December 2008), Option 9. It was dated 2024 until
        # the outside review of 23 Nov 2026 pointed out the mismatch.
        date="2008-12",
        window="FY2009-2018",
        searched=(
            "No CBO, JCT or Treasury score of a **$50,000 dollar cap** on the "
            "employer health exclusion exists, because no published option is "
            "designed that way: every one caps at a *percentile of premiums*, "
            "which in dollars is far below $50,000. CBO's 2013 volume caps at "
            "$6,420 individual / $15,620 family (revenues $613B, deficit "
            "-$537B, FY2014-2023); its 2016 volume gives -$429B at the 50th "
            "percentile and -$174B at the 75th (FY2017-2026); its 2022 volume "
            "gives -$893.2B / -$499.8B / -$651.4B (FY2023-2032); and its 2024 "
            "volume (Option 56) gives $965.0B / $521.0B / $697.0B "
            "(FY2025-2034). The repository's -$450B sits inside that spread "
            "but corresponds to no alternative in any volume, so nothing here "
            "can be adopted as its line item. "
            "RE-SEARCHED 2026-09-09 (lane H9), and the carried figure now has "
            "a most likely origin -- which is the reason not to adopt it. "
            "CBO's *Budget Options, Volume 1: Health Care* (December 2008), "
            "Option 9, p. 24, is the ONLY published option that states the "
            "cap in dollars: it would tax contributions 'that together "
            "exceeded $1,440 a month for family coverage or $565 a month for "
            "individual coverage', and JCT scores it at revenues of $452.1B "
            "over FY2009-2018 -- 0.5% from the figure this repository "
            "carries. But CBO derives those dollars from the 75th percentile "
            "of 2010 premiums, and $1,440 a month is $17,280 a year against "
            "the $50,000 cap this benchmark's own description states. So the "
            "target is most likely the right number for a far tighter cap, a "
            "decade early, sitting in this column -- extend_tcja_amt's "
            "five-year-cost-in-a-ten-year-column shape, with nothing to move "
            "it to. Also searched and rejected: the Senate Finance "
            "Committee's May 2009 options paper (discusses capping, publishes "
            "no estimate) and JCT's companion background paper (says the "
            "exclusion 'could be reduced by capping the dollar amount', "
            "prints no table); Urban (May 2013) 75th percentile, $264.0B over "
            "2014-2023; Tax Foundation *Options 3.0* Option 30, 80th "
            "percentile ($14,816 single / $38,185 family), -$318.5B over "
            "2027-2036. See target_revisions.EXAMINED_NOT_REVISED."
        ),
        alternatives=(
            "Nearest single figure: CBO Options 2017-2026, 50th-percentile "
            "cap, -$429B deficit effect (4.7% from the carried target, but a "
            "different cap design and an eight-year-older window).",
            "Newest: CBO Options 2027-2036, Option 41 alternative 3, limits of "
            "$12,000 for one person and $29,100 for a family from 2030: "
            "-$825.7B over FY2027-2036. Carried as "
            "`employer_health_limit_median`.",
        ),
    ),
    BenchmarkSource(
        policy_id="employer_health_limit_median",
        provenance=LINE_ITEM,
        document=(
            "CBO, Options for Reducing the Deficit: 2027 to 2036, "
            "publication 62259, Option 41, 'Limit the Tax Exclusion for "
            "Employment-Based Health Benefits'"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/budget-options/62988",
        date="2026-12",
        table=(
            "Option 41 table, 'Limit only the income tax exclusion for "
            "employment-based health insurance to the 50th percentile of "
            "premiums', column 2027-2036"
        ),
        row="Decrease (-) in the deficit",
        page="option page 62988",
        window="FY2027-2036",
        published_10yr_billions=-825.7,
        note=(
            "Read 2026-12-23. CBO and JCT made the estimate. By year, "
            "FY2027-2036: 0, 0, 0, 64.5, 96.5, 107.0, 118.9, 132.0, 145.8, "
            "161.0. The limits start in January 2030 at $12,000 for one person "
            "and $29,100 for a family, the median premiums of 2028 carried "
            "forward with chained CPI, and rise with it afterward. Contributions "
            "to health savings, flexible spending and health reimbursement "
            "accounts count toward them. What an employer pays above them still "
            "escapes payroll tax."
        ),
        alternatives=(
            "The same option limiting the income and payroll tax exclusions: "
            "-$1,206.4B at the 50th percentile and -$677.1B at the 75th.",
            "CBO, December 2024 volume, Option 56, the same design with limits "
            "that start in 2028: -$697.0B over FY2025-2034.",
            "Tax Foundation, Options 3.0 (July 2026), Option 30, a limit at the "
            "80th percentile: -$318.5B over 2027-2036.",
        ),
    ),
    BenchmarkSource(
        policy_id="cbo2027_opt40_end_itemized_deductions",
        provenance=LINE_ITEM,
        document=(
            "CBO, Options for Reducing the Deficit: 2027 to 2036, "
            "publication 62259, Option 40, 'Eliminate or Limit Itemized Deductions'"
        ),
        publisher="Joint Committee on Taxation",
        url="https://www.cbo.gov/budget-options/62987",
        date="2026-12",
        table="Option 40 table, column 2027-2036",
        row="Eliminate itemized deductions",
        page="option page 62987",
        window="FY2027-2036",
        published_10yr_billions=-1242.1,
        note=(
            "Read 2026-12-29, after the calculator's score was committed. The staff of "
            "the Joint Committee on Taxation made the estimate. By year, FY2027-2036: "
            "92.6, 130.1, 133.9, 114.5, 113.8, 120.8, 126.1, 131.1, 136.7, 142.6. It "
            "starts in January 2027."
        ),
        alternatives=(
            "The same option with an end to the deduction of state taxes that a business "
            "pays for its owners: -$1,483.5B.",
            "CBO, December 2024 volume, Option 49, an end to all itemized deductions on the "
            "law before the 2025 tax act: -$3,423.5B over FY2025-2034.",
        ),
    ),
    BenchmarkSource(
        policy_id="cbo2027_opt40_itemized_worth_22pct",
        provenance=LINE_ITEM,
        document=(
            "CBO, Options for Reducing the Deficit: 2027 to 2036, "
            "publication 62259, Option 40, 'Eliminate or Limit Itemized Deductions'"
        ),
        publisher="Joint Committee on Taxation",
        url="https://www.cbo.gov/budget-options/62987",
        date="2026-12",
        table="Option 40 table, column 2027-2036",
        row=(
            "Limit the tax benefit of itemized deductions to 22 percent of their total "
            "value"
        ),
        page="option page 62987",
        window="FY2027-2036",
        published_10yr_billions=-711.2,
        note=(
            "Read 2026-12-29, after the calculator's score was committed. The staff of "
            "the Joint Committee on Taxation made the estimate. By year, FY2027-2036: "
            "47.3, 71.9, 73.8, 68.1, 67.8, 70.7, 73.5, 76.4, 79.3, 82.4. It starts in "
            "January 2027."
        ),
        alternatives=(
            "The same option with an end to the deduction of state taxes that a business "
            "pays for its owners: -$946.9B.",
            "Penn Wharton Budget Model: -$110.4B for a limit of 32% and -$475.3B for one of "
            "24% over FY2026-2035. https://budgetmodel.wharton.upenn.edu/blog/BE2025-1/",
            "Tax Foundation, Options 3.0 (July 2026), Option 24, a limit of 28%: -$169.0B "
            "over 2027-2036.",
        ),
    ),
    BenchmarkSource(
        policy_id="eliminate_mortgage",
        provenance=LINE_ITEM_DIFFERS,
        document=(
            "Tax Foundation, 'Options for Reforming America's Tax Code 3.0: "
            "A Policymaker's Guide to Tax Reform Trade-Offs' (July 2026), "
            "Option 25, 'Eliminate the Home Mortgage Interest Deduction'"
        ),
        publisher="Tax Foundation",
        url=(
            "https://taxfoundation.org/tax-reform-guide/option/"
            "eliminate-the-home-mortgage-interest-deduction/"
        ),
        date="2026-07",
        table="Option 25, '10-Year Change in the Deficit, 2027-2036'",
        row="Conventional Primary Deficit Change",
        page="the option's topline table",
        published_10yr_billions=-495.0,
        note=(
            "Target revised 2026-09-09 to a published RANGE "
            "(target_revisions.eliminate_mortgage.v2): [-$495.0B, -$367.9B], "
            "carried anchor -$367.9B, which is this record's `document` -- "
            "Tax Foundation's Option 25, 'On a conventional basis, this "
            "option would decrease the primary deficit by $367.9 billion over "
            "the budget window', scored on the post-OBBBA baseline it names "
            "('The One Big Beautiful Bill Act made the temporary $750,000 cap "
            "permanent'). `published_10yr_billions` carries the OTHER bound, "
            "CRS IF13190 (23 March 2026) Table 2's 'Repeal MID $495' over "
            "FY2026-2035, so the 35% spread stays visible rather than an "
            "anchor looking like a consensus. Wave 4 left this row on the "
            "premise that the two figures then known 'come from the same "
            "simulator and differ by 2.4x'; the third, independent model "
            "resolves that as a BASELINE gap -- Yale's 'close to $1.2 "
            "trillion' is scored against pre-P.L. 119-21 current law, where "
            "TCJA's standard deduction lapses and the itemizing population "
            "roughly doubles. No agency has scored repeal: CBO has published "
            "no post-TCJA option, JCT publishes the tax expenditure "
            "(JCX-48-24 $382.2B FY2024-2028; JCX-45-25 $261.1B FY2025-2029), "
            "and Treasury published no FY2027 Green Book."
        ),
        window="CY2027-2036",
        searched=(
            "No CBO budget option scores outright repeal of the mortgage "
            "interest deduction post-TCJA; the 2016 volume's nearest option "
            "converts it to a 15% credit ($105.0B, FY2017-2026). JCT publishes "
            "the *tax expenditure* rather than a repeal score: JCX-48-24 Table "
            "1 gives $382.2B over FY2024-2028 and JCX-45-25 gives $261.1B over "
            "FY2025-2029 — a tax expenditure is not a repeal estimate, since "
            "it omits the behavioral and itemization response. The only "
            "located repeal figure is CRS In Focus IF13190 (23 March 2026) "
            "Table 2, 'Repeal MID $495' over FY2026-2035, which CRS itself "
            "labels its own Yale Tax-Simulator estimate and 'not considered "
            "official for revenue scoring purposes'. -$300B matches none of "
            "these. SEARCHED AGAIN 2026-09-02 (Wave 4) and the answer is "
            "unchanged; recorded in "
            "``target_revisions.EXAMINED_NOT_REVISED``. The one new fact is "
            "that the two simulator estimates that do exist disagree with each "
            "other: Yale's own June 2025 options paper puts full repeal "
            "against current law at 'close to $1.2 trillion' where CRS's "
            "IF13190 run of the same simulator gives $495B, 2.4x apart, which "
            "is itself the argument against adopting either. Two things this "
            "search did settle. The row started from `annual_cost = 25.0`, a "
            "pre-P.L.119-21 level (JCT's JCX-45-25, December 2025, puts the "
            "capped expenditure at $45.5B in FY2025 rising to $54.9B in "
            "FY2029, because raising the SALT cap to $40,000 took itemizing "
            "claimants from 11.8M to 17.8M returns). Since 2026-12-28 the "
            "cost is worked out on tax returns for each year instead "
            "(planning/lanes/REVIEW_mortgage_deduction.md). Treasury's FY2027 "
            "edition gives $23.9B falling to $14.1B on the *same* statute, "
            "and why it is so far below JCT's was not settled. Separately, "
            "the record's unsourced "
            "`annual_cost_no_limit = 100.0` is now sourced: it is Treasury "
            "OTA's last pre-TCJA projection of the deduction "
            "($1,003,230M over FY2018-2027 = $100.3B/yr, Tax Expenditures "
            "FY2019 edition, Table 1 row 59), i.e. a pre-TCJA-*law* level and "
            "not a $750,000-debt-limit counterfactual — the acquisition-debt "
            "limit alone is worth about $4B/yr (JCX-35-25, +$39,532M over "
            "FY2025-2034)."
        ),
        alternatives=(
            "The Budget Lab at Yale (June 6, 2025, https://budgetlab.yale.edu/"
            "research/mortgage-interest-deduction-options-reform), Table 2: $323B "
            "over FY2026-2035 with the 2017 law extended, and so with a $10,000 cap "
            "on state and local taxes in every year.",
            "Committee for a Responsible Federal Budget, Budget Offsets Bank "
            "(December 15, 2026, https://www.crfb.org/Offsets): $360B, rounded and "
            "marked as taken over from the bank's previous version, for 2026-2035.",
        ),
    ),
    BenchmarkSource(
        policy_id="salt_cap_repeal_current_law",
        provenance=LINE_ITEM,
        document=(
            "Tax Foundation, 'Options for Reforming America's Tax Code 3.0: "
            "A Policymaker's Guide to Tax Reform Trade-Offs' (July 2026), "
            "Option 28, 'Eliminate the State and Local Tax Deduction Cap'"
        ),
        publisher="Tax Foundation",
        url=(
            "https://taxfoundation.org/tax-reform-guide/option/"
            "eliminate-the-state-and-local-tax-deduction-cap/"
        ),
        date="2026-07",
        table="Option 28, 'Topline Estimates'",
        row="Conventional Primary Deficit Change (10-Yr)",
        page="printed p. 41",
        window="CY2027-2036",
        published_10yr_billions=916.3,
        note=(
            "Read 2026-12-24. Measured against the cap in force since P.L. "
            "119-21, which the option's page describes: $40,400 in 2026, up 1 "
            "percent a year through 2029, phased down to $10,000 above $505,000 "
            "of income, and $10,000 for everyone from 2030. The guide's 'How to "
            "use' page says its ten years are calendar years and its baseline is "
            "built from CBO's projections. `repeal_salt_cap` is the same change "
            "against a $10,000 cap that never expires."
        ),
        alternatives=(
            "The same option's dynamic figures: +$264.0B primary, +$335.9B total.",
            "JCT, JCX-35-25, chapter 1, item 20: the cap that the July 2025 law "
            "set raises $946.2B over FY2025-2034 against no cap at all. "
            "`pl119_21_salt_cap_40k` is compared with that figure.",
        ),
    ),
    BenchmarkSource(
        policy_id="salt_deduction_repeal_current_law",
        provenance=LINE_ITEM,
        document=(
            "Tax Foundation, 'Options for Reforming America's Tax Code 3.0: "
            "A Policymaker's Guide to Tax Reform Trade-Offs' (July 2026), "
            "Option 27, 'Eliminate the State and Local Tax Deduction'"
        ),
        publisher="Tax Foundation",
        url=(
            "https://taxfoundation.org/tax-reform-guide/option/"
            "eliminate-the-state-and-local-tax-deduction/"
        ),
        date="2026-07",
        table="Option 27, 'Topline Estimates'",
        row="Conventional Primary Deficit Change (10-Yr)",
        page="printed p. 40",
        window="CY2027-2036",
        published_10yr_billions=-207.2,
        note=(
            "Read 2026-12-29. Measured against the cap in force since P.L. "
            "119-21, as Option 28 on ending the cap is. The two options add up "
            "to $1,123.5B, what the deduction would cost with no cap at all. "
            "`eliminate_salt` is the same change against the law of 2024, when "
            "the cap ended after 2025."
        ),
        alternatives=(
            "Committee for a Responsible Federal Budget, Budget Offsets Bank "
            "(December 15, 2026, https://www.crfb.org/Offsets): $350B of savings "
            "over ten years, rounded, with a link to the Joint Committee's list of "
            "what each deduction costs a year (JCX-56-26). It is no separate model "
            "of the change, and the page does not say which years it covers.",
            "The same option's dynamic figures: -$23.0B primary, -$40.0B total.",
        ),
    ),
    BenchmarkSource(
        policy_id="repeal_salt_cap",
        provenance=LINE_ITEM,
        document=(
            "Penn Wharton Budget Model, Brendan Novak, 'Lifting the SALT Cap: "
            "Estimated Budgetary Effects, 2024 and Beyond'"
        ),
        publisher="Penn Wharton Budget Model",
        url=(
            "https://budgetmodel.wharton.upenn.edu/issues/2024/2/8/"
            "lifting-the-salt-cap-budget-effect"
        ),
        date="2024-02",
        table=(
            "Table 3, 'Conventional budget estimates: Policy Options for the "
            "SALT Cap Against Extended TCJA FY25-34'"
        ),
        row="Repeal SALT Cap",
        page=(
            "Table 3 (the 8 February 2024 brief as updated by its "
            "17 September 2024 addendum)"
        ),
        window="FY2025-2034, against an extended-TCJA baseline",
        published_10yr_billions=1_169.0,
        note=(
            "The Phase E search recorded that JCT has never published a "
            "standalone score for repealing the $10,000 cap, and that is still "
            "true. Wave 4 found where the repository's $1,100B actually came "
            "from: it is Penn Wharton's, rounded. PWBM's Table 2 gives "
            "-$1,116B over FY2024-2033 and its Table 3 -$1,169B over "
            "FY2025-2034, the repository's own window, adopted here through "
            "the ledger (`repeal_salt_cap.v1` -> `.v2`) — 'This proposal, to "
            "eliminate the SALT cap entirely beginning in 2025, would cost an "
            "additional $1,169 billion over the 2025 to 2034 budget window.' "
            "The **baseline is the substance**: this is a marginal, stacked "
            "estimate against a permanent TCJA extension, i.e. against a "
            "permanent $10,000 cap. The same paper's Table 1 scores the "
            "identical reform at -$197B **against current law**, because the "
            "cap was scheduled to expire after 2025 — 5.7x apart, so a target "
            "carried without its baseline is ambiguous by an order of "
            "magnitude. The row is run against the same law: the 2017 act kept "
            "after 2025, with its $10,000 cap in every year. Note that the twin "
            "benchmark `eliminate_salt` is scored on the *opposite* baseline "
            "(CBO Option 49's lapsed-cap world); both now state which, rather "
            "than hiding it."
        ),
        alternatives=(
            "PWBM, same paper, Table 1 'Against Current Law Baseline FY24-33': "
            "Repeal SALT Cap -$197B (-48 / -98 / -51, zero thereafter).",
            "PWBM, same paper, Table 2 'Against Extended TCJA FY24-33': "
            "-$1,116B.",
            "JCT JCX-35-25's row for P.L. 119-21's actual SALT provision (a "
            "$40,000 cap through 2029 reverting to $10,000 in 2030): +$946.2B "
            "over FY2025-2034 — carried separately here as "
            "`pl119_21_salt_cap_40k`. Ending the cap on today's law is "
            "`salt_cap_repeal_current_law`.",
            "JCT JCX-67-17 item I.D.1, the cost of *imposing* the cap bundled "
            "with several other itemized-deduction repeals: $668.4B over "
            "FY2018-2027.",
            "JCT JCX-46-21, an $80,000 cap rather than repeal: +$14.8B over "
            "FY2022-2031, because the near-term revenue loss reverses when the "
            "cap would have expired.",
        ),
    ),
    BenchmarkSource(
        policy_id="cap_charitable",
        provenance=SECONDHAND,
        document="",
        publisher="U.S. Treasury",
        date="2016-02",
        window="FY2017-2026",
        searched=(
            "The 28% limitation the record points at is a real Green Book "
            "proposal with a real score — 'Reduce the value of certain tax "
            "expenditures', $645,538M over FY2017-2026 in the FY2017 Green "
            "Book (report p. 268) and $584,197M over FY2013-2022 in the FY2013 "
            "one. It is not a charitable-deduction cap: the proposal text "
            "(FY2017, report p. 154) limits the value of 'all itemized "
            "deductions' *and* specified exclusions — municipal bond interest, "
            "employer health coverage, retirement contributions, HSAs, "
            "student-loan interest — to 28%. Scoring a charitable-only cap "
            "against a figure three times larger and mostly driven by other "
            "provisions would be worse than leaving it unsourced. CBO's Option "
            "50 caps charitable giving specifically, but by a 2%-of-AGI floor "
            "($347.7B) or cash-only rule ($324.3B), not a rate limitation. "
            "RE-SEARCHED 2026-09-09 (lane H9) across CBO's 2011, 2013, 2016, "
            "2018, 2020, 2022 and 2024 volumes, its May 2011 study 'Options "
            "for Changing the Tax Treatment of Charitable Giving' (eleven "
            "options, none a rate cap, and its results stated 'for tax year "
            "2006'), JCT, CRS R45922, TPC and Tax Foundation's *Options 3.0*. "
            "Still nothing charitable-only. One non-official ten-year figure "
            "for the exact design exists and is NOT adopted: CRFB, 'The Tax "
            "Break-Down: Charitable Deduction' (16 December 2013), table "
            "'Revenue Impact from Reforming the Charitable Deduction "
            "(Billions, 2014-2023)', row 'Impose a 28% limit on the value of "
            "the deduction | $75', beneath which CRFB prints 'All scores are "
            "rough estimates and may not match official CBO scores. Scores "
            "were chiefly estimated from a 2011 CBO analysis based on 2006 "
            "data.' A rough estimate off tax-year-2006 microdata on a window "
            "that closed in 2023 is not a target; adopting it would move this "
            "row from 0.3% to 167% on a figure its own publisher declines to "
            "stand behind. Recorded so the next pass does not re-find it and "
            "decide otherwise. See target_revisions.EXAMINED_NOT_REVISED. "
            "RE-SEARCHED 2027-01-01 (lane REVIEW-gift-limit), when the calculator "
            "began to work the limit out: still nothing for gifts alone. CRS "
            "R40518 (March 2010, section 'Policy Options') puts what leaving "
            "gifts out of the 28% limit proposed then would cost at about $7 "
            "billion a year, from the share of gifts in itemized deductions, "
            "which is no score. CRFB's article of 19 October 2026 names the "
            "limit without an amount. Penn Wharton's limits of 32% and 24% "
            "($110.4B and $475.3B over FY2026-2035) and Tax Foundation's of 28% "
            "($169.0B over 2027-2036) reach all itemized deductions."
        ),
        alternatives=(
            "CRFB (16 December 2013): $75B over 2014-2023 for a 28% limit -- "
            "self-labeled a rough estimate.",
            "CBO 2017-2026 volume, Option 8, 'Limit the tax benefits of "
            "itemized deductions to 28 percent of their total value': "
            "$171.5B, JCT -- all itemized deductions.",
            "Tax Foundation *Options 3.0* Option 24, tightening the OBBBA "
            "limitation 'to 28 cents on the dollar': -$169.0B over "
            "2027-2036 -- all itemized deductions.",
        ),
    ),
    BenchmarkSource(
        policy_id="eliminate_step_up",
        provenance=SECONDHAND,
        document="",
        publisher="U.S. Treasury",
        date="2021-05",
        window="FY2022-2031",
        searched=(
            "Treasury never scores step-up elimination on its own: in every "
            "Green Book it is half of the single combined 'Reform the taxation "
            "of capital income' row (FY2022 $322,485M; FY2025 $288,583M), "
            "together with the ordinary-rate change. The only standalone "
            "published score of taxing gains at death is CBO's Option 51 "
            "alternative 2, 'Include accrued capital gains in the last income "
            "tax return of decedents', $536.1B over FY2025-2034 (report p. 61; "
            "PDF p. 67) — but that alternative has **no exemption**, where "
            "this benchmark models the Biden design's $1M exclusion, so it "
            "scores a materially broader policy and is not this row's line "
            "item. It is already carried separately as the Tier 1 case "
            "cbo_opt51_gains_at_death. "
            "RE-SEARCHED 2026-09-09 (lane H9): no published estimate scores "
            "realization at death WITH an exclusion as a standalone "
            "provision, and the carried -$500B is about 2.4x every standalone "
            "figure that exists -- in the direction the design cannot "
            "explain, because an exclusion makes a repeal NARROWER, so the "
            "no-exclusion figures are an upper bound this target sits above. "
            "The STEP Act was searched specifically and JCT has not scored "
            "it: Senator Van Hollen's own one-pager describes the $1 million "
            "exclusion this benchmark models and cites only a JCT TAX "
            "EXPENDITURE, '$41.9 billion in 2021 alone'. Every estimate that "
            "does carry an exclusion is bundled: JCT's JCX-15-16 item XI.B, "
            "'Reform the Taxation of Capital Income', $248,739M FY2016-2026, "
            "is Obama's 28% rate AND gains at death with a $100,000 exclusion "
            "in one line; PWBM's American Families Plan row, $376B "
            "FY2022-2031, is three provisions in one line. See "
            "target_revisions.EXAMINED_NOT_REVISED, which also names this row "
            "as a retirement candidate for the owner. SEARCHED AGAIN 2026-12-24 "
            "with the same answer: Tax Foundation's February 2020 figure ($116B "
            "over 2020-2029) states no exemption, its May 2021 figure ($213B) "
            "includes a rate increase, and the Penn Wharton Budget Model's March "
            "2022 figures with a $1 million exclusion ($185.3B to $354.5B) include "
            "a new rate schedule."
        ),
        alternatives=(
            "CBO Option 51 alternative 1, carryover basis instead of deemed "
            "realization: $196.9B.",
            "PWBM, 'The Biden Tax Plan' (23 January 2020) Table 1, "
            "'Eliminate stepped-up basis': $204B over FY2021-2030, no "
            "exclusion.",
            "CBO Options 2021-2030, Option 6, 'Change the Tax Treatment of "
            "Capital Gains From Sales of Inherited Assets': $110.3B, JCT, "
            "carryover basis.",
            "Tax Foundation *Options 3.0* Option 15: -$206.4B over "
            "2027-2036, carryover basis, no exclusion.",
            "CBO Options 2027-2036, Option 47 alternative 2, gains taxed at "
            "death with no exemption: -$757.5B over FY2027-2036. Carried as "
            "`gains_at_death_no_exemption`.",
        ),
    ),
    BenchmarkSource(
        policy_id="gains_at_death_no_exemption",
        provenance=LINE_ITEM,
        document=(
            "CBO, Options for Reducing the Deficit: 2027 to 2036, "
            "publication 62259, Option 47, 'Change the Taxation of Assets "
            "Transferred at Death'"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/budget-options/62994",
        date="2026-12",
        table=(
            "Option 47 table, 'Include accrued capital gains in the last income "
            "tax return of decedents', column 2027-2036"
        ),
        row="Decrease (-) in the deficit",
        page="option page 62994",
        window="FY2027-2036",
        published_10yr_billions=-757.5,
        note=(
            "Read 2026-12-23. JCT made the estimate. By year, FY2027-2036: 12.4, "
            "63.9, 65.3, 68.3, 72.8, 78.5, 85.3, 93.4, 103.3, 114.5. It starts "
            "in January 2027 and has no exemption. The tax can be deducted from "
            "the estate, and heirs still take the assets at their value on the "
            "date of death. JCT also puts the income tax lost on gains at death "
            "at $77.6B for FY2026 (JCX-56-26, p. 27)."
        ),
        alternatives=(
            "CBO, December 2024 volume, Option 51, the same design: -$536.1B "
            "over FY2025-2034. The option checks already use it.",
            "Tax Foundation, Options 3.0 (July 2026), Option 15, which taxes the "
            "gain when the heir sells: -$206.4B over 2027-2036.",
        ),
    ),
    BenchmarkSource(
        policy_id="illustrative_1pp_all",
        provenance=LINE_ITEM,
        document=(
            "Options for Reducing the Deficit: 2023 to 2032, Volume I: "
            "Larger Reductions"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/publication/58164",
        date="2022-12",
        table="Option 13 — Revenues, Increase Individual Income Tax Rates",
        row="Raise all tax rates on ordinary income by 1 percentage point",
        page="report p. 72; PDF p. 76",
        window="FY2023-2032",
        published_10yr_billions=-1_081.3,
        note=(
            "Lane R2 moved this row off a rule of thumb and onto the option "
            "its own record already pointed at. Published -$1,081.3B over "
            "FY2023-2032 with the annual path -72.4 / -106.6 / -111.3 / "
            "-102.1 / -102.2 / -107.4 / -112.0 / -117.0 / -122.3 / -127.9 and "
            "a five-year subtotal of -494.6; 'Data source: Staff of the Joint "
            "Committee on Taxation', which is why the record keeps JCT as its "
            "source_name. Everything the manifest claimed for -$960B is true "
            "of this figure instead: the same reform, the same estimator, the "
            "same FY2023-2032 window, the same vintage. "
            "**The row is not a duplicate of cbo_opt45_all_rates_1pp.** That row is "
            "the identical option in the 2025-2034 volume at -$1,185.3B, and CBO's "
            "two editions differ by $104.0B (9.6%) for one unchanged reform. Until "
            "December 2026 this row ran on FY2025-2034 and on the projection of "
            "February 2026, in which most of the 2017 law continues. Lane R2 left "
            "the move to its own years, the .v3, to the owner. "
            "illustrative_1pp_all.v3 in preregistered.py makes it."
        ),
        alternatives=(
            "CBO Options 2025-2034 Option 45 alternative 1: $1,185.3B "
            "(carried as cbo_opt45_all_rates_1pp, the same reform on the "
            "model's own scoring window).",
            "CBO Options 2020 (pub. 56783) Option 1 alternative 1: $884.0B "
            "over FY2021-2030 — the same reform a third time, and the third "
            "different figure.",
        ),
    ),
    BenchmarkSource(
        policy_id="fra_2023_discretionary_caps",
        provenance=LINE_ITEM,
        document=(
            "CBO's Estimate of the Budgetary Effects of H.R. 3746, the Fiscal "
            "Responsibility Act of 2023"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/system/files/2023-05/hr3746_Letter_McCarthy.pdf",
        date="2023-05",
        table=(
            "Table 3. CBO's Projections of Discretionary Spending Under the Caps "
            "Specified in Section 101 of H.R. 3746"
        ),
        row="Changes Under H.R. 3746, Total Changes, Outlays",
        page="PDF p. 14",
        window="FY2024-2033",
        published_10yr_billions=-1_331.8,
        note=(
            "Outlays by fiscal year from 2024, in billions: -64.1, -106.7, -124.7, "
            "-133.7, -141.1, -145.1, -148.6, -152.2, -155.9 and -159.7. The run "
            "starts from the budget authority in the same table, -112.3, -135.9, "
            "-139.1, -142.4, -145.6, -149.2, -152.8, -156.5, -160.2 and -164.2, so "
            "the two sets of numbers are the question and the answer. CBO reposted "
            "the table on 31 May 2023 with a corrected title."
        ),
    ),
    # An option of CBO's and Penn Wharton's two scores of one rate. Until December
    # 2026 none of the three had a record here, so no test saw that they ran on
    # other years than their figures.
    BenchmarkSource(
        policy_id="cbo_2pp_all_brackets",
        provenance=LINE_ITEM,
        document="Options for Reducing the Deficit: 2019 to 2028",
        publisher="Congressional Budget Office, with estimates by the Joint Committee on Taxation",
        url="https://www.cbo.gov/publication/54667",
        date="2018-12",
        table="Revenues, Option 2",
        row="Raise rates on long-term capital gains and dividends by 2 percentage points",
        page="report p. 207",
        window="FY2019-2028",
        published_10yr_billions=-69.6,
        note=(
            "The first of the option's three alternatives, carried here as $70B. It is "
            "also the option check ``cbo2019_opt2_ltcg_qdiv_2pp``, so this row was "
            "withdrawn on 28 December 2026 and keeps the years that it ran on."
        ),
    ),
    BenchmarkSource(
        policy_id="pwbm_39_with_stepup",
        provenance=LINE_ITEM,
        document="Revenue Effects of President Biden's Capital Gains Tax Increase",
        publisher="Penn Wharton Budget Model",
        url=(
            "https://budgetmodel.wharton.upenn.edu/issues/2021/4/23/"
            "revenue-effects-of-president-bidens-capital-gains-tax-increase"
        ),
        date="2021-04",
        table="Table 1. Conventional Revenue Estimates",
        row="39.6% with stepped-up basis @ death",
        page="web page",
        window="FY2022-2031",
        published_10yr_billions=33.0,
        note=(
            "Revenue by fiscal year from 2022, in billions: -15, -7, -3, 0, -2, -2, "
            "-2, -1, -1 and -1. They add up to -34 and the table prints -33. Its "
            "title says 2022 to 2032, while its columns and the text stop at 2031. "
            "The rate applies to people with more than $1 million of income, on top "
            "of the 3.8% tax on net investment income. The page gives no elasticity."
        ),
    ),
    BenchmarkSource(
        policy_id="pwbm_39_no_stepup",
        provenance=LINE_ITEM,
        document="Revenue Effects of President Biden's Capital Gains Tax Increase",
        publisher="Penn Wharton Budget Model",
        url=(
            "https://budgetmodel.wharton.upenn.edu/issues/2021/4/23/"
            "revenue-effects-of-president-bidens-capital-gains-tax-increase"
        ),
        date="2021-04",
        table="Table 1. Conventional Revenue Estimates",
        row="39.6%, no stepped-up basis",
        page="web page",
        window="FY2022-2031",
        published_10yr_billions=-113.0,
        note=(
            "Revenue by fiscal year from 2022, in billions: -4, 7, 11, 14, 13, 13, "
            "14, 14, 15 and 16. The same rate as in the row above it, under a rule "
            "that taxes gains at death. The page does not say whether the amount "
            "also counts that tax."
        ),
    ),
    BenchmarkSource(
        policy_id="tcja_no_salt_cap",
        provenance=LINE_ITEM,
        document=(
            "Committee for a Responsible Federal Budget, 'SALT Cap Expiration Could Be Costly "
            "Mistake' (28 August 2024)"
        ),
        publisher="Committee for a Responsible Federal Budget",
        url="https://www.crfb.org/blogs/salt-cap-expiration-could-be-costly-mistake",
        date="2024-08",
        table="Fiscal Impact of Various TCJA Extension Scenarios",
        row="Extend except SALT cap, primary deficit impact",
        page="web page",
        window="FY2026-2035",
        published_10yr_billions=5100.0,
        note=(
            "Printed as $5.1 trillion, beside $3.9 trillion for all individual and estate "
            "provisions. Lane H9 found this row in September 2026 and left it, because the full "
            "extension was then scored against $4.6 trillion and the two bases did not match. "
            "With the full extension on CBO's individual and estate rows, they do."
        ),
        alternatives=(
            "CRS R48286 Table 1 puts all the law's changes to itemized deductions, most of them "
            "the SALT cap, at -$1,244.3B over FY2025-2034. CRFB's own difference is $1.2 "
            "trillion.",
        ),
    ),
    BenchmarkSource(
        policy_id="tcja_rates_only",
        provenance=LINE_ITEM,
        document=(
            "Congressional Research Service, R48286, 'Expiring Provisions of "
            "P.L. 115-97 (the Tax Cuts and Jobs Act): Economic Issues', "
            "transcribing CBO, Budgetary Outcomes Under Alternative "
            "Assumptions About Spending and Revenues (8 May 2024, publication "
            "60114/60271)"
        ),
        publisher="Congressional Research Service (transcribing CBO/JCT)",
        url=(
            "https://www.congress.gov/crs_external_products/R/HTML/"
            "R48286.web.html"
        ),
        date="2025-01",
        table=(
            "Table 1, 'Revenue Costs of Extending the TCJA: Major Provisions "
            "(Billions of Dollars)', FY2025-FY2034 column"
        ),
        row="Reduced Individual Tax Rates",
        page="Table 1",
        window="FY2025-2034",
        published_10yr_billions=2158.7,
        note=(
            "Target revised 2026-09-09 "
            "(target_revisions.tcja_rates_only.v2) from +$3,185B, which the "
            "scenario's own note called illustrative ('~$3.2T calibrated'). "
            "$2,158.7B over FY2025-2034 and $821.8B over FY2025-2029; CBO's "
            "own supplemental workbook labels the row '10%, 12%, 22%, 24%, "
            "32%, 35%, and 37% income tax rate brackets', estimator JCT, "
            "effective tyba 12/31/25. This is the SAME table, column and "
            "window this repository already reads extend_tcja_amt's "
            "$1,357.1B out of, so no new document was needed and no summing "
            "was involved -- PR #122's rule against constructing a target by "
            "adding rows never came into play. The standard deduction "
            "($1,251.0B), personal-exemption repeal (-$1,717.5B), child "
            "credit, QBI and AMT are separate rows, which is the scenario's "
            "own design. CRS's table note travels with the figure: 'The "
            "revenue cost depends on the order of estimation due to "
            "interactions between the provisions.' The module repeated this "
            "row from 2026-12-23 to 2026-12-28, and the comparison was no "
            "test then."
        ),
        alternatives=(
            "JCT JCX-35-25 p. 1 row 1, 'Extension and limited enhancement of "
            "reduced rates', -$2,193.4B over FY2025-2034 -- 1.6% away, and "
            "not adopted because the 'limited enhancement' is P.L. 119-21's "
            "rather than TCJA's rate structure.",
        ),
    ),
    BenchmarkSource(
        policy_id="trump_corporate_15",
        provenance=LINE_ITEM_DIFFERS,
        document=(
            "Garrett Watson and Erica York, 'A Lower Corporate Tax Rate Can "
            "Be Part of Broader Tax Reform', Tax Foundation (17 July 2024, "
            "updated 23 October 2024)"
        ),
        publisher="Tax Foundation",
        url="https://taxfoundation.org/blog/trump-corporate-tax-cut/",
        date="2024-07",
        table=(
            "Table 2, 'Revenue Effects of Reducing the Corporate Rate to 15 "
            "Percent (Billions)'"
        ),
        row="Conventional revenue effect, 2025-2034",
        page="Table 2 (the post's only revenue table)",
        window="FY2025-2034",
        published_10yr_billions=595.0,
        note=(
            "Scope now matches: until 2026-12-12 "
            "`create_republican_corporate_cut` also extended 100% bonus "
            "depreciation, which neither published estimate includes and "
            "which P.L. 119-21 had already made permanent, so the row carried "
            "a `scope_differs`. The factory is rate-only since the 12 Dec 2026 "
            "outside review (planning/lanes/"
            "REVIEW_corporate_15_bonus_depreciation.md); the remaining gap is "
            "a figure gap, not a scope one. "
            "Until 2026-09-05 this row's target was +$1,920B, provenance "
            "`model_estimate` — this repository's own output, by the "
            "scenario's own admission. The ledger "
            "(`target_revisions.trump_corporate_15.v1` -> `.v2`) superseded it "
            "with the PUBLISHED RANGE [+$595.0B, +$673.1B], the two "
            "conventional estimates of 21% -> 15% for all corporations on this "
            "repository's own window, printed side by side in CRFB's "
            "6 September 2024 post. The carried anchor is Tax Foundation's "
            "+$673.1B (this row's `table`), chosen because it is a standalone "
            "analysis of this one reform where PWBM's is a stacked row inside "
            "a whole-campaign package; the figure transcribed here is PWBM's "
            "+$595.0B, the range's other bound, so the spread stays visible. "
            "The module's constant was NOT retuned to the new figure and the "
            "row stays `calibrated_to_target=False`, where PR #119 put it. "
            "Since 2026-12-23 the 15% page is compared with "
            "`corporate_15_current_law` instead."
        ),
        alternatives=(
            "PWBM, 'The 2024 Trump Campaign Policy Proposals' (26 August "
            "2024) Table 1, 'Lower the corporate income tax rate to 15%': "
            "-$595B conventional over FY2025-2034.",
            "Tax Foundation, same Table 2: -$459.5B dynamic. PWBM publishes "
            "no dynamic dollar figure for the line.",
            "CRFB (6 September 2024) prices a DIFFERENT policy — a revived "
            "section 199 domestic-production deduction reaching a 15% "
            "effective rate for manufacturers only — at about $200B over "
            "FY2026-2035. Not a bound of the range.",
        ),
    ),
    BenchmarkSource(
        policy_id="corporate_28_current_law",
        provenance=LINE_ITEM,
        document=(
            "Tax Foundation, 'Options for Reforming America's Tax Code 3.0: "
            "A Policymaker's Guide to Tax Reform Trade-Offs' (July 2026), "
            "Option 49, 'Raise the Corporate Income Tax Rate to 28 Percent'"
        ),
        publisher="Tax Foundation",
        url=(
            "https://taxfoundation.org/tax-reform-guide/option/"
            "raise-the-corporate-income-tax-rate-to-28/"
        ),
        date="2026-07",
        table="Option 49, 'Topline Estimates'",
        row="Conventional Primary Deficit Change (10-Yr)",
        page="printed p. 66",
        window="CY2027-2036",
        published_10yr_billions=-1410.0,
        note=(
            "Read 2026-12-23. Measured on the law since P.L. 119-21, which left "
            "the rate at 21 percent. The guide's 'How to use' page says its ten "
            "years are calendar years and its baseline is built from CBO's "
            "projections. `biden_corporate_28` is Treasury's 2024 score of the "
            "same rate together with a change to the tax on foreign profits."
        ),
        alternatives=(
            "The same option's dynamic figures: -$1,006.3B primary, -$1,230.9B "
            "total.",
            "CBO, December 2026 volume, Option 51: -$309.8B over FY2027-2036 for "
            "a rise of two points, estimated by the Joint Committee on Taxation.",
            "Tax Foundation, 'Biden Budget Tax Proposals' (21 June 2024), Table "
            "4: -$935.8B over FY2025-2034.",
        ),
    ),
    BenchmarkSource(
        policy_id="corporate_15_current_law",
        provenance=LINE_ITEM,
        document=(
            "Tax Foundation, 'Options for Reforming America's Tax Code 3.0: "
            "A Policymaker's Guide to Tax Reform Trade-Offs' (July 2026), "
            "Option 48, 'Lower the Corporate Income Tax Rate to 15 Percent'"
        ),
        publisher="Tax Foundation",
        url=(
            "https://taxfoundation.org/tax-reform-guide/option/"
            "lower-the-corporate-income-tax-rate-to-15/"
        ),
        date="2026-07",
        table="Option 48, 'Topline Estimates'",
        row="Conventional Primary Deficit Change (10-Yr)",
        page="printed p. 65",
        window="CY2027-2036",
        published_10yr_billions=1104.6,
        note=(
            "Read 2026-12-23. Measured on the law since P.L. 119-21, which left "
            "the rate at 21 percent. The guide's 'How to use' page says its ten "
            "years are calendar years and its baseline is built from CBO's "
            "projections. `trump_corporate_15` compares the same rate with two "
            "estimates from 2024."
        ),
        alternatives=(
            "The same option's dynamic figures: +$744.7B primary, +$910.8B total.",
            "Tax Foundation (17 July 2024), Table 2: +$673.1B over FY2025-2034.",
            "Penn Wharton Budget Model (26 August 2024), Table 1: +$595B over "
            "FY2025-2034, as one row of a larger package.",
        ),
    ),
    BenchmarkSource(
        policy_id="eliminate_estate_tax",
        provenance=LINE_ITEM,
        document=(
            "Tax Foundation, 'Options for Reforming America's Tax Code 3.0: "
            "A Policymaker's Guide to Tax Reform Trade-Offs' (July 2026), "
            "Option 83, 'Eliminate the Estate and Gift Tax'"
        ),
        publisher="Tax Foundation",
        url=(
            "https://taxfoundation.org/tax-reform-guide/option/"
            "eliminate-the-estate-and-gift-tax/"
        ),
        date="2026-07",
        table="Option 83, '10-Year Change in the Deficit, 2027-2036'",
        row="Conventional Primary Deficit Change",
        page="printed p. 105",
        window="CY2027-2036",
        published_10yr_billions=407.2,
        note=(
            "Target revised 2026-09-09 "
            "(target_revisions.eliminate_estate_tax.v2) from +$350B, which "
            "the scenario's own source field admitted was a 'Model "
            "estimate'. 'This option repeals the estate and gift taxes', "
            "scored on the post-P.L. 119-21 baseline ($15M individual / $30M "
            "joint exemption, 40% top rate): +$407.2B conventional primary "
            "deficit, +$489.4B total. SCOPE matches since 2026-12-23: the "
            "calculator gives up CBO's projected receipts, which cover both "
            "taxes. WINDOW: the row scores FY2027-2036. NOT a target, for the "
            "reason repeal_ptc refuses publication 51298: CBO's February 2026 "
            "baseline (pub. 61882) Table 4-1 projects estate and gift receipts "
            "of $403B over FY2027-2036, which is a projection of what the taxes "
            "raise and not a score of repealing them. It is the calculator's "
            "input, so this row mostly compares CBO's projection with Tax "
            "Foundation's estimate."
        ),
        alternatives=(
            "CBO/JCT cost estimate for H.R. 1105, Death Tax Repeal Act of "
            "2015 (2 April 2015): 'reduce revenues... by about $269 billion "
            "over the 2015-2025 period' -- a $5.43M-exemption tax, a "
            "materially different instrument.",
            "JCT JCX-46-17 p. 3 row H, -$171.5B, and JCX-54-17 p. 3 row G, "
            "-$150.7B, both FY2018-2027: repeal BUNDLED with the exemption "
            "doubling and a 35% gift rate. The conference agreement "
            "(JCX-67-17) dropped repeal entirely.",
        ),
    ),
    BenchmarkSource(
        policy_id="expand_drug_negotiation",
        provenance=MODEL_ESTIMATE,
        publisher="none",
        note=(
            "CBO scored the IRA's 20 negotiated drugs (-$237B in the module's "
            "own note); extending that to 50 drugs is the repository's "
            "extrapolation, and -$500B is not a CBO score of anything."
        ),
        searched=(
            "Searched 2026-09-09 (lane H9) and again 2026-12-24 "
            "(`planning/lanes/REVIEW_source_labels.md`). No published score of an "
            "expansion to 50 drugs a year was found. The first search missed one "
            "of an expansion: the President's FY2024 Budget, Table S-6, has "
            "'Expand Medicare prescription drug price negotiation' on a line of "
            "its own, at -$160B over FY2024-2033. The budget does not say how many "
            "drugs, so the line cannot be matched to this design. CBO's December "
            "2024 Options volume contains no drug-negotiation option at all "
            "(searched in full for 'negotiat', 'drug price', 'prescription "
            "drug'). Two other published quantities are further from this "
            "policy: CBO's "
            "score of the IRA's EXISTING program -- publication PL117-169 "
            "(7 September 2022), Table 1 p. 5, sec. 11001, 'Providing for "
            "Lower Prices for Certain High-Priced Single Source Drugs', "
            "-$98,521M over FY2022-2031, which already absorbs secs. 11002 "
            "and 11003; and the FY2025 Budget's Table S-6 (report p. 143), "
            "-$200,000M over FY2025-2034 for 'Expand Medicare drug "
            "negotiation, extend inflation rebates and out-of-pocket cost "
            "caps to the commercial market, and other steps', a bundle whose "
            "negotiation leg is not separable from two commercial-market "
            "reforms the module does not build. Worth recording precisely: "
            "the phrase 'at least 50 drugs' appears NOWHERE in the FY2025 "
            "Budget -- it comes from the March 2024 State of the Union -- and "
            "H.R. 4895 / H.R. 6166, which would raise the cohort from 20 to "
            "50, have no CBO estimate. So -$500B is an extrapolation from "
            "$237B, which W4_pharma_part_d.md finding 2 established was never "
            "a negotiation score but CBO's total for the whole drug-pricing "
            "title. The owner withdrew it on 2026-09-11 "
            "(`target_revisions.expand_drug_negotiation.v1`)."
        ),
        alternatives=(
            "President's FY2024 Budget (March 2023), Table S-6, p. 140, 'Expand "
            "Medicare prescription drug price negotiation': -$160B over "
            "FY2024-2033. The number of drugs is not given.",
            "FY2025 Budget (March 2024), Table S-6: -$200B over FY2025-2034 for "
            "expanded negotiation together with rebates and out-of-pocket caps "
            "in the commercial market.",
            "CBO, publication PL117-169 (7 September 2022), Table 1, sec. 11001: "
            "-$98.5B over FY2022-2031 for the 2022 law's own program.",
        ),
    ),
    BenchmarkSource(
        policy_id="international_reference_pricing",
        provenance=MODEL_ESTIMATE,
        publisher="none",
        note=(
            "A RAND price-comparison study is a price statistic, not a budget "
            "score; -$100B is the repository's derivation from it."
        ),
        searched=(
            "Searched 2026-09-09 (lane H9). A published score of "
            "international reference pricing DOES exist and prices a "
            "materially narrower instrument on a baseline this repository "
            "cannot use. CBO's letter to Chairman Frank Pallone of 10 "
            "December 2019 (publication 55936) scores Title I of H.R. 3, the "
            "Elijah E. Cummings Lower Drug Costs Now Act -- prices for "
            "SELECTED drugs negotiated so they 'did not exceed 120 percent of "
            "the average in a reference group of six foreign countries' -- at "
            "'about $456 billion over the 2020-2029 period' of direct-"
            "spending reduction (Table 1: -455,927 million) plus $45B of "
            "revenues. Three things stop it being this row's target. SCOPE: "
            "H.R. 3 caps a selected cohort where the module prices a cap "
            "across Medicare drug spending, so the published figure is a "
            "floor on a narrower policy. BASELINE: it is scored against a "
            "PRE-IRA world with no Medicare negotiation authority at all, and "
            "the IRA has since enacted a program CBO scores at -$98.5B, so "
            "adopting the figure would double-count it. WINDOW: FY2020-2029, "
            "and this repository carries no 2019 vintage. The other published "
            "quantities are further away: CMS's Most Favored Nation interim "
            "final rule (85 FR 76180, 27 November 2020) estimates $85.5B of "
            "net Part B savings over a SEVEN-year model period and was "
            "rescinded effective 28 February 2022; and the Council of "
            "Economic Advisers' May 2026 MFN paper's '$529B in domestic "
            "savings in the next 10 years across all markets' is economy-wide "
            "across all payers rather than a federal budget effect (its only "
            "federal-scoped figure is $36.6B of Medicaid savings). So -$100B "
            "is contradicted in both directions: a fifth of CBO's figure for "
            "a NARROWER policy and an eighth of the module's own answer then. "
            "The owner withdrew it on 2026-09-11 "
            "(`target_revisions.international_reference_pricing.v1`)."
        ),
        alternatives=(
            "CBO, publication 55936 (10 December 2019), H.R. 3 title I, selected "
            "drugs at no more than 120% of the average price in six countries: "
            "about $456B over 2020-2029, against the law before 2022.",
        ),
    ),
    BenchmarkSource(
        policy_id="carbon_tax_50",
        provenance=LINE_ITEM_DIFFERS,
        document=(
            "Kyle Pomerleau and Elke Asen, 'Carbon Tax and Revenue Recycling: "
            "Revenue, Economic, and Distributional Implications', Tax "
            "Foundation (6 November 2019)"
        ),
        publisher="Tax Foundation",
        url="https://taxfoundation.org/carbon-tax/",
        date="2019-11",
        table=(
            "Revenue Effect of a $50 per Metric Ton Carbon Tax, Escalating at "
            "5 Percent Per Year, 2020-2029 (Billions of Dollars)"
        ),
        row="Net Revenue (After Excise Tax Offset)",
        page="web page; the table has no number",
        window="2020-2029",
        published_10yr_billions=-1_877.0,
        scope_differs=(
            "Tax Foundation's tax also applies at the border: imported goods pay for the "
            "carbon in them, and exported goods get a credit. Its page does not say how much "
            "of the money comes from that. The calculator leaves it out."
        ),
        note=(
            "Target revised 2026-12-23 (target_revisions.carbon_tax_50.v2) "
            "from -$1,700B, which was the climate module's own calibration. The "
            "module's response factor was set by hand to come to that total, and "
            "the row was grouped with the tuned ones "
            "(planning/lanes/REVIEW_older_figures.md). Since January 2027 the tax "
            "is worked out from emissions and energy prices, with no input from "
            "this figure, so the row is a test (planning/lanes/REVIEW_carbon_tax.md). "
            "Lane H9 searched on 2026-09-09, recorded that no published "
            "ten-year estimate of this design existed, and missed this one. "
            "It is the same design, $50 a metric ton rising 5 percent a year, "
            "on energy-related emissions. By year, 2020-2029: 181, 180, 180, 179, "
            "178, 184, 190, 195, 202, 209, each rounded, so they add to 1,878. The "
            "gross row is $2,607B. It starts at $251B, which is $50 on 5.0 billion "
            "tons, about what the United States gives off from energy in a year. So "
            "the first year holds a full year of the tax. That leaves little room for "
            "money from the border. The page does not say whether its years are calendar or fiscal "
            "years. The row counts calendar years, on the emissions and prices that "
            "the Energy Information Administration projected in January 2020."
        ),
        alternatives=(
            "Treasury, Office of Tax Analysis Working Paper 115 (January "
            "2017), p. 10: $49 a ton rising about 2 percent a year after "
            "inflation raises $2,221B net over 2019-2028.",
            "Rhodium Group for Columbia SIPA's Center on Global Energy Policy "
            "(July 2018), Table 2, report p. 50: $50 a ton rising about 2 "
            "percent a year after inflation raises $1,682B to $1,781B in 2016 "
            "dollars over 2020-2029.",
            "CBO, December 2026 volume, Option 61, alternative 1: $25 a ton "
            "rising 5 percent a year plus inflation, -$980.6B over "
            "FY2027-2036. The December 2024 volume's Option 73 has -$919.3B "
            "for $25 a ton over FY2025-2034.",
        ),
    ),
    BenchmarkSource(
        policy_id="carbon_tax_25_cbo_2026",
        provenance=LINE_ITEM,
        document=(
            "CBO, Options for Reducing the Deficit: 2027 to 2036, "
            "publication 62259, Option 61"
        ),
        publisher="Congressional Budget Office",
        url="https://www.cbo.gov/budget-options/63008",
        date="2026-12",
        table="Option 61 table, change in the deficit, column 2027-2036",
        row="Impose a tax of $25 per metric ton, rising 5 percent a year above inflation",
        page="option page 63008",
        window="FY2027-2036",
        published_10yr_billions=-980.6,
        note=(
            "From January 2027, and net of the income and payroll taxes that the tax "
            "lowers. By fiscal year: 53.2, 84.1, 88.2, 93.0, 97.6, 100.8, 105.4, 111.8, "
            "119.1 and 127.3. The figure was read before the method was chosen, so this is "
            "no blind test. The row takes the emissions, the prices and the other gases from "
            "the files of CBO's own model. What it tests is the use of that model, the "
            "share of a year that arrives in the same fiscal year, and the share lost in "
            "other taxes."
        ),
        alternatives=(
            "CBO, same option, 2 percent a year above inflation: $865.5B.",
            "CBO, same option, $15 a ton rising 8 percent a year above inflation: $689.2B.",
            "CBO, same option, $25 a ton without gasoline: $760.9B.",
        ),
    ),
    # ------------------------------------------------------------------
    # P.L. 119-21 (One Big Beautiful Bill Act) - JCX-35-25 line items
    #
    # The only block in this registry whose target *is* the transcription: the
    # runner reads each target straight out of
    # ``data_files/validation/pl119_21_jct_line_items.csv``, which
    # ``scripts/extract_pl119_21_line_items.py`` built from the PDF and checks
    # against JCT's own printed subtotals. So every row here is ``line_item`` by
    # construction, and ``test_pl119_21_sources_match_the_transcribed_csv``
    # pins these figures against that file so the two cannot drift.
    #
    # ``line_item`` labels the *target*, not the fit. Two rows test the
    # calculator: the AMT module and the tax-expenditure module price the enacted
    # design. The other six repeat what CBO and JCT published in 2024 for a plain
    # extension of the 2017 law (``specialized_pl119_21.py``).
    # ------------------------------------------------------------------
    BenchmarkSource(
        policy_id="pl119_21_rate_extension",
        provenance=LINE_ITEM,
        document=_JCX_35_25,
        publisher=_JCT,
        url=_JCX_35_25_URL,
        date=_JCX_35_25_DATE,
        table=_jcx_table(_JCX_CH1),
        row=(
            "Extension and limited enhancement of reduced rates "
            "(item 1)"
        ),
        page="PDF p. 1",
        window=_JCX_35_25_WINDOW,
        published_10yr_billions=2193.378,
        note=(
            "JCT prints -2,193,378M of revenue over FY2025-2034, which is "
            "$+2,193.378B of deficit effect in this repository's sign "
            "convention. CRS R48286 has $2,158.7B for extending the 2017 rates "
            "alone."
        ),
    ),
    BenchmarkSource(
        policy_id="pl119_21_standard_deduction",
        provenance=LINE_ITEM,
        document=_JCX_35_25,
        publisher=_JCT,
        url=_JCX_35_25_URL,
        date=_JCX_35_25_DATE,
        table=_jcx_table(_JCX_CH1),
        row=(
            "Extension and enhancement of increased standard deduction "
            "(item 2)"
        ),
        page="PDF p. 1",
        window=_JCX_35_25_WINDOW,
        published_10yr_billions=1424.682,
        note=(
            "JCT prints -1,424,682M of revenue over FY2025-2034, which is "
            "$+1,424.682B of deficit effect in this repository's sign "
            "convention. CRS R48286 has $1,251.0B for extending the 2017 "
            "deduction."
        ),
    ),
    BenchmarkSource(
        policy_id="pl119_21_personal_exemption_termination",
        provenance=LINE_ITEM,
        document=_JCX_35_25,
        publisher=_JCT,
        url=_JCX_35_25_URL,
        date=_JCX_35_25_DATE,
        table=_jcx_table(_JCX_CH1),
        row=(
            "Termination of deduction for personal exemptions other than temporary senior deduction "
            "(item 3)"
        ),
        page="PDF p. 1",
        window=_JCX_35_25_WINDOW,
        published_10yr_billions=-1807.074,
        note=(
            "JCT prints +1,807,074M of revenue over FY2025-2034, which is "
            "$-1,807.074B of deficit effect in this repository's sign "
            "convention. A revenue raiser. JCT nets the new temporary senior "
            "deduction inside this row rather than giving it a line of its "
            "own. CRS R48286 has -$1,717.5B for ending the exemptions alone."
        ),
    ),
    BenchmarkSource(
        policy_id="pl119_21_child_tax_credit",
        provenance=LINE_ITEM,
        document=_JCX_35_25,
        publisher=_JCT,
        url=_JCX_35_25_URL,
        date=_JCX_35_25_DATE,
        table=_jcx_table(_JCX_CH1),
        row=(
            "Extension and enhancement of increased child tax credit "
            "(item 4)"
        ),
        page="PDF p. 1",
        window=_JCX_35_25_WINDOW,
        published_10yr_billions=816.846,
        note=(
            "JCT prints -816,846M of revenue over FY2025-2034, which is "
            "$+816.846B of deficit effect in this repository's sign "
            "convention. P.L. 119-21 sets a $2,200 indexed credit. CRS R48286 "
            "has $735.3B for extending the 2017 credit."
        ),
    ),
    BenchmarkSource(
        policy_id="pl119_21_qbi_199a",
        provenance=LINE_ITEM_DIFFERS,
        document=_JCX_35_25,
        publisher=_JCT,
        url=_JCX_35_25_URL,
        date=_JCX_35_25_DATE,
        table=_jcx_table(_JCX_CH1),
        row=(
            "Extension and enhancement of deduction for qualified business income "
            "(item 5)"
        ),
        page="PDF p. 1",
        window=_JCX_35_25_WINDOW,
        published_10yr_billions=736.539,
        scope_differs=(
            "The law also lets the deduction phase out over a wider range of income and sets a "
            "minimum of $400. The calculator leaves both out."
        ),
        note=(
            "JCT prints -736,539M of revenue over FY2025-2034, which is "
            "$+736.539B of deficit effect in this repository's sign "
            "convention. Section 199A. CRS R48286 has $684.2B for extending the "
            "2017 deduction."
        ),
    ),
    BenchmarkSource(
        policy_id="pl119_21_estate_gift_exemption",
        provenance=LINE_ITEM,
        document=_JCX_35_25,
        publisher=_JCT,
        url=_JCX_35_25_URL,
        date=_JCX_35_25_DATE,
        table=_jcx_table(_JCX_CH1),
        row=(
            "Extension and enhancement of increased estate and gift tax exemption amounts "
            "(item 6)"
        ),
        page="PDF p. 1",
        window=_JCX_35_25_WINDOW,
        published_10yr_billions=211.725,
        note=(
            "JCT prints -211,725M of revenue over FY2025-2034, which is "
            "$+211.725B of deficit effect in this repository's sign "
            "convention. $15M per decedent from 2026, indexed. CBO publication "
            "60114 has $167B for extending the 2017 exemption."
        ),
    ),
    BenchmarkSource(
        policy_id="pl119_21_amt_exemption",
        provenance=LINE_ITEM,
        document=_JCX_35_25,
        publisher=_JCT,
        url=_JCX_35_25_URL,
        date=_JCX_35_25_DATE,
        table=_jcx_table(_JCX_CH1),
        row=(
            "Extension of increased alternative minimum tax exemption amounts, modification of phaseout thresholds, and increased threshold phaseout rate "
            "(item 7)"
        ),
        page="PDF p. 1",
        window=_JCX_35_25_WINDOW,
        published_10yr_billions=1362.81,
        note=(
            "JCT prints -1,362,810M of revenue over FY2025-2034, which is "
            "$+1,362.810B of deficit effect in this repository's sign "
            "convention. The figure is one line in the total for the whole law. "
            "From 23 to 28 December 2026 the calculator priced the relief alone "
            "here, so the record said that the two covered something different. "
            "Since then it is counted on top of the law's tax rates, like the "
            "other lines (planning/lanes/REVIEW_minimum_tax_inside_law.md)."
        ),
    ),
    BenchmarkSource(
        policy_id="pl119_21_salt_cap_40k",
        provenance=LINE_ITEM,
        document=_JCX_35_25,
        publisher=_JCT,
        url=_JCX_35_25_URL,
        date=_JCX_35_25_DATE,
        table=_jcx_table(_JCX_CH1),
        row=(
            "Limitation on individual deductions for certain State and local taxes "
            "(item 20)"
        ),
        page="PDF p. 2",
        window=_JCX_35_25_WINDOW,
        published_10yr_billions=-946.209,
        note=(
            "JCT prints +946,209M of revenue over FY2025-2034, which is "
            "$-946.209B of deficit effect in this repository's sign "
            "convention. The whole enacted cap, $40,000 with a phase-down above "
            "$500,000 of income and $10,000 from 2030, against the law before it: "
            "$10,000 in 2025 and no cap after. Scored by "
            "``tax_expenditures.create_enacted_salt_cap``."
        ),
    ),
    BenchmarkSource(
        policy_id="pl119_21_full_expensing",
        provenance=LINE_ITEM,
        document=_JCX_35_25,
        publisher=_JCT,
        url=_JCX_35_25_URL,
        date=_JCX_35_25_DATE,
        table=_jcx_table(_JCX_CH3),
        row="Full expensing for certain business property (item A.1)",
        page="PDF p. 2",
        window=_JCX_35_25_WINDOW,
        published_10yr_billions=362.650,
        note=(
            "JCT prints -362,650M of revenue over FY2025-2034, which is "
            "$+362.650B of deficit effect in this repository's sign "
            "convention. The whole price written off at once for property acquired "
            "after January 19, 2025, against the 2017 law's schedule of 40% in "
            "2025, 20% in 2026 and none after that. JCT's letter to Senator Warren "
            "of October 28, 2025 prints it as $362.7 billion in its table 13. In "
            "January 2025 the Budget Lab at Yale put a permanent full write-off from "
            "2025 at $456 billion over the same years (publication 337, table 1, "
            "option 3). Scored by ``bonus_depreciation.create_enacted_full_write_off``."
        ),
    ),
    BenchmarkSource(
        policy_id="pl119_21_gift_floor",
        provenance=LINE_ITEM,
        document=_JCX_35_25,
        publisher=_JCT,
        url=_JCX_35_25_URL,
        date=_JCX_35_25_DATE,
        table=_jcx_table(_JCX_CH4),
        row="0.5 percent floor on deduction of contributions made by individuals (item C.5)",
        page="PDF p. 4",
        window=_JCX_35_25_WINDOW,
        published_10yr_billions=-63.107,
        note=(
            "JCT prints +63,107M of revenue over FY2025-2034, which is "
            "$-63.107B of deficit effect in this repository's sign convention. By "
            "fiscal year from 2026: 1.3, 7.1, 7.2, 7.4, 7.6, 7.8, 8.0, 8.2, 8.5. The "
            "calculator's score was in the repository before this line was opened "
            "(planning/lanes/REVIEW_gift_rules.md). Scored by "
            "``validation.law_of_2025_lines.enacted_part``."
        ),
        offsetting_gaps=(
            "The small gap says less than it seems to. The calculator is 21% higher than "
            "the Joint Committee for fiscal 2026 to 2029 and 14% lower for 2030 to 2034, "
            "so errors of both signs cancel over the ten years."
        ),
    ),
)


SOURCE_BY_POLICY_ID: dict[str, BenchmarkSource] = _index(BENCHMARK_SOURCES)


def source_for(policy_id: str) -> BenchmarkSource | None:
    """Transcribed source record for a benchmark, if one exists."""
    return SOURCE_BY_POLICY_ID.get(policy_id)


def provenance_for(policy_id: str, default: str = SECONDHAND) -> str:
    """Provenance label for a benchmark, from its transcribed source record."""
    source = SOURCE_BY_POLICY_ID.get(policy_id)
    return source.provenance if source is not None else default


def sources_with_provenance(provenance: str) -> tuple[BenchmarkSource, ...]:
    """Every source record carrying one provenance label, in registry order."""
    return tuple(s for s in BENCHMARK_SOURCES if s.provenance == provenance)


def provenance_tally() -> dict[str, int]:
    """Counts by label across the transcription registry."""
    return {
        level: sum(1 for s in BENCHMARK_SOURCES if s.provenance == level)
        for level in PROVENANCE_LEVELS
    }


__all__ = [
    "BENCHMARK_SOURCES",
    "SOURCE_BY_POLICY_ID",
    "BenchmarkSource",
    "provenance_for",
    "provenance_tally",
    "source_for",
    "sources_with_provenance",
]
