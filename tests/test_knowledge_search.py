"""The search behind the Ask assistant's notes returns the section that answers a question.

Until 2026-12-23 a search returned about 430 characters from the start of a note,
whatever was asked, because the excerpt was centered on the first match of any word
in the question. Each question below now has to bring back its section whole.
"""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

import pytest

from fiscal_model.assistant import knowledge_search
from fiscal_model.assistant.citations import links_in
from fiscal_model.assistant.knowledge_search import KnowledgeSearcher, _tokenize, note_files

KNOWLEDGE_DIR = Path(knowledge_search.__file__).resolve().parent / "knowledge"
REPO = KNOWLEDGE_DIR.parents[2]
LINKS = REPO / "fiscal_model" / "data_files" / "assistant" / "note_links.csv"
SITE = "https://fiscal.lwilsesamson.com/"


@pytest.fixture(scope="module")
def searcher() -> KnowledgeSearcher:
    return KnowledgeSearcher(KNOWLEDGE_DIR)


#: A question a visitor might type, and the section that answers it. Where two
#: notes both answer it, either will do.
QUESTIONS: list[tuple[str, list[str]]] = [
    ("How sensitive are capital gains to tax rates?", ["How much selling responds"]),
    ("What is stepped-up basis?", ["Gains held until death"]),
    ("What interest rate does CBO assume?", ["Assumed growth, inflation"]),
    ("How much will the government borrow over the next ten years?", ["Projected deficits, debt"]),
    ("Does the baseline include the tariffs?", ["What has changed since February", "What the baseline assumes"]),
    ("How big will the debt be in 30 years?", ["Main projections under current law"]),
    ("What happens to the debt if interest rates go up a point?", ["How uncertain the projections"]),
    ("What is the fiscal gap?", ["The fiscal gap"]),
    ("What is the difference between the deficit and the debt?", ["Deficit and debt"]),
    ("Is Social Security going bankrupt?", ["Social Security running out"]),
    ("Is all my income taxed at the higher rate if I move up a bracket?", ["Marginal and average tax rates"]),
    ("What is budget authority?", ["Mandatory and discretionary spending"]),
    ("What does current policy baseline mean?", ["Current law and current policy"]),
    ("What is r minus g and why does it matter?", ["The arithmetic"]),
    ("Did Blanchard say debt is free?", ["Blanchard's argument"]),
    ("At what level does debt cause a crisis?", ["Is there a dangerous level"]),
    ("Do tax cuts pay for themselves?", ["Do tax cuts pay for themselves"]),
    ("How does crowding out work?", ["How federal borrowing feeds back"]),
    ("What is the elasticity of taxable income?", ["What studies find for the elasticity"]),
    ("What top tax rate would raise the most revenue?", ["The top rate that would raise"]),
    ("What is the fiscal multiplier for infrastructure?", ["CBO's ranges by type"]),
    ("How large are spending multipliers in a recession?", ["Multipliers in a recession"]),
    ("How are foreign profits of US companies taxed now?", ["The rules since January 2026"]),
    ("Are US companies exempt from the global minimum tax?", ["Pillar Two"]),
    ("What happened to the electric vehicle tax credit?", ["What the July 2025 law ended"]),
    ("Which clean energy credits still exist?", ["Which clean-energy credits"]),
    ("Who used the home solar credit?", ["Who claimed the credits"]),
    ("Who pays the corporate tax according to JCT?", ["Who each one assumes bears"]),
    ("What is the difference between TPC and JCT income measures?", ["How each one measures income"]),
    ("Which tax breaks cost the most?", ["The tax breaks that cost the most"]),
    ("Would repealing a tax expenditure raise the amount listed?", ["Why repealing a break"]),
    ("What would ending the mortgage interest deduction raise?", ["What ending the deduction for"]),
    ("How much would eliminating the SALT deduction raise?", ["What ending the deduction for", "The SALT cap"]),
    ("What is a refundable credit?", ["Tax terms"]),
    ("What are the 2027 tax brackets?", ["Tax brackets, deductions and"]),
    ("What is the SALT cap in 2026?", ["The SALT cap"]),
    ("Why is Medicare spending growing?", ["Why Medicare and Medicaid"]),
    ("How much does Medicare drug price negotiation save?", ["Medicare drug price negotiation"]),
    ("What would raising the Medicare eligibility age save?", ["Options to lower Medicare"]),
    ("How much would Medicaid per capita caps save?", ["Options to lower federal Medicaid"]),
    ("What does Penn Wharton say about extending the TCJA?", ["Extending the 2017 law (May 22"]),
    ("What is the 401(k) contribution limit for 2027?", ["Contribution limits for 2027"]),
    ("Who benefits from retirement tax breaks?", ["Who benefits"]),
    ("When does the Social Security trust fund run out?", ["When the trust funds run out"]),
    ("How many states expanded Medicaid?", ["Medicaid ties state"]),
    ("Do states have to balance their budgets?", ["Balanced budgets and reserves"]),
    ("Which tariffs are in effect now?", ["Which tariffs are in effect", "The tariffs in force after"]),
    ("Did the Supreme Court strike down the tariffs?", ["Which tariffs are in effect"]),
    ("What did the TCJA change?", ["What the 2017 law (TCJA)"]),
    ("What would extending the 2017 tax law cost?", ["What extending it costs"]),
    ("Who gained from the 2017 tax law?", ["Tax Policy Center, December 18"]),
]


@pytest.mark.parametrize(("question", "headings"), QUESTIONS, ids=[q for q, _ in QUESTIONS])
def test_a_question_brings_back_the_section_that_answers_it(
    searcher: KnowledgeSearcher, question: str, headings: list[str]
) -> None:
    passages = "\n".join(hit["excerpt"] for hit in searcher.search(question))
    assert any(f"## {heading}" in passages for heading in headings), [
        line for line in passages.splitlines() if line.startswith("## ")
    ]


@pytest.mark.parametrize(
    ("question", "preset"),
    [
        ("What would raising the corporate tax rate to 28% raise?", "corporate-28pct"),
        ("What does cutting the corporate rate to 15% cost?", "corporate-15pct"),
        ("What would repealing Obamacare subsidies save?", "aca-ptc-repeal"),
        ("What does eliminating the Social Security payroll tax cap raise?", "ss-cap-eliminate"),
        ("What would applying the payroll tax above $250,000 raise?", "ss-donut-250k"),
        ("What does repealing the SALT cap cost?", "salt-cap-repeal"),
        ("What does repealing the estate tax cost?", "estate-repeal"),
        ("What would a 39.6% top rate raise?", "top-rate-39-6"),
        ("How much would capping insulin prices cost?", "insulin-cap-universal"),
        ("What would taxing capital gains at death raise?", "step-up-basis-eliminate"),
    ],
)
def test_a_question_about_a_proposal_brings_back_its_page(
    searcher: KnowledgeSearcher, question: str, preset: str
) -> None:
    assert preset in [hit.get("preset_id") for hit in searcher.search(question)]


def test_no_section_of_a_note_is_cut(searcher: KnowledgeSearcher) -> None:
    """Every section fits, so a figure and the link beside it arrive together."""
    searcher.search("deficit")
    sections = [(d.path.name, s) for d in searcher._docs for s in d.sections]
    assert len(sections) > 100
    too_long = [
        (name, section.splitlines()[0], len(section))
        for name, section in sections
        if len(section) > knowledge_search._SECTION_CHARS
    ]
    assert not too_long


def test_the_folder_guide_is_not_searched(searcher: KnowledgeSearcher) -> None:
    """It explains how to add a note, and its sample front matter has a made-up address."""
    assert (KNOWLEDGE_DIR / "README.md").exists()
    assert "README.md" not in {path.name for path in note_files(KNOWLEDGE_DIR)}
    hits = searcher.search("how to add a note to the knowledge folder, front matter, keywords", k=10)
    assert "README.md" not in {hit["file"] for hit in hits}


def _write(folder: Path, name: str, body: str, keywords: str = "budget") -> None:
    (folder / name).write_text(
        f"---\nsource: https://a.gov/{name}\ntitle: Note {name}\norg: A\nyear: 2026\n"
        f"keywords: [{keywords}]\n---\n\n{body}\n",
        encoding="utf-8",
    )


def test_sections_come_back_whole_and_in_the_notes_order(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "a.md",
        "# Fruit\n\n## Apples\n\nApples and pears are sold by weight.\n\n"
        "## Grain\n\nWheat is sold by the bushel.\n\n## Pears\n\nPears, pears and more pears.",
    )
    (hit,) = KnowledgeSearcher(tmp_path).search("pears")
    assert hit["excerpt"] == (
        "## Apples\n\nApples and pears are sold by weight.\n\n## Pears\n\nPears, pears and more pears."
    )


def test_a_note_found_by_its_keywords_alone_returns_its_opening(tmp_path: Path) -> None:
    _write(tmp_path, "a.md", "# Title\n\nWhat the note is about.\n\n## Later\n\nMore.", "synonym")
    (hit,) = KnowledgeSearcher(tmp_path).search("synonym")
    assert hit["excerpt"] == "# Title\n\nWhat the note is about."


def test_a_section_too_long_to_return_is_cut_at_the_end_of_a_line(tmp_path: Path) -> None:
    line = "- One line about pears, long enough to fill the limit after a while.\n"
    _write(tmp_path, "a.md", "## Pears\n\n" + line * 60)
    (hit,) = KnowledgeSearcher(tmp_path).search("pears")
    assert len(hit["excerpt"]) <= knowledge_search._SECTION_CHARS + 2
    assert hit["excerpt"].endswith("after a while.\n…")


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("the 401(k) limit", "401k limits"),
        ("r minus g", "why r − g matters"[4:11]),
        ("above $250K", "above $250,000"),
        ("repealing taxes", "repeal the tax"),
        ("clean-energy credits", "a clean energy credit"),
        ("the states' budgets", "a state budget"),
    ],
)
def test_two_ways_of_writing_a_thing_match(one: str, other: str) -> None:
    assert _tokenize(one) == _tokenize(other)


def _links_in_the_notes() -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for path in note_files(KNOWLEDGE_DIR):
        for link in links_in(path.read_text(encoding="utf-8")):
            found.setdefault(link, set()).add(path.name)
    return found


def test_somebody_has_opened_every_link_in_the_notes() -> None:
    """Several links in the old notes were dead or led to a paper on something else."""
    with LINKS.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    listed = [row["link"] for row in rows]
    assert listed == sorted(set(listed)), "keep the list in alphabetical order, one line a link"
    for row in rows:
        assert row["title"].strip() and row["publisher"].strip(), row["link"]
        assert date.fromisoformat(row["opened"]) <= date.today(), row["link"]

    outside = {
        link: notes for link, notes in _links_in_the_notes().items() if not link.startswith(SITE)
    }
    missing = {link: notes for link, notes in outside.items() if link not in listed}
    assert not missing, f"open these, then add them to {LINKS.name}: {missing}"
    assert not set(listed) - set(outside), "no note uses these any more"


def test_every_link_to_this_site_leads_to_a_page() -> None:
    inside = [link.removeprefix(SITE) for link in _links_in_the_notes() if link.startswith(SITE)]
    assert inside
    for page in inside:
        assert (REPO / "web" / "app" / page / "page.tsx").exists() or (
            REPO / "site_data" / f"{page}.json"
        ).exists(), page
