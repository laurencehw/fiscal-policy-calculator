"""
Start a note for the Ask assistant from a page or PDF.

Fetches the page through the same code as the assistant's ``fetch_url`` tool
and writes a Markdown file into ``fiscal_model/assistant/knowledge/`` with the
front matter filled in and the page's text below it. The text is there to be
read and replaced by a note that follows the rules in that folder's README.md.

Usage:

    python scripts/refresh_knowledge.py \\
        --url https://www.cbo.gov/publication/61116 \\
        --slug cbo_outlook_2026 \\
        --title "An Update to the Budget and Economic Outlook" \\
        --org CBO \\
        --year 2026

    # PDF works too — pdfplumber is used automatically:
    python scripts/refresh_knowledge.py \\
        --url https://www.cbo.gov/system/files/...../report.pdf \\
        --slug cbo_long_term_outlook_2025

    # Just preview the extraction without writing a file:
    python scripts/refresh_knowledge.py --url ... --slug ... --dry-run

The script enforces the same domain allowlist as the live ``fetch_url``
tool. Unknown domains are rejected.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _slugify(s: str) -> str:
    out = []
    for ch in s.strip().lower():
        if ch.isalnum():
            out.append(ch)
        elif ch in " -_/":
            out.append("_")
    slug = "".join(out).strip("_")
    while "__" in slug:
        slug = slug.replace("__", "_")
    return slug


def _frontmatter(
    *,
    source: str,
    title: str,
    org: str,
    year: str,
    keywords: list[str],
) -> str:
    kw_line = ", ".join(keywords) if keywords else ""
    return (
        "---\n"
        f"source: {source}\n"
        f"title: {title}\n"
        f"org: {org}\n"
        f"year: {year}\n"
        f"keywords: [{kw_line}]\n"
        "---\n"
    )


def _starter_body(*, title: str, source: str, extracted_text: str) -> str:
    """The page's text under a reminder to replace it with a note."""
    snippet = extracted_text.strip()
    # Cut short, so that nobody commits the page's own text as a note.
    if len(snippet) > 3000:
        snippet = snippet[:3000] + "\n\n[…truncated; full text fetched at refresh time…]"
    return (
        f"# {title}\n\n"
        "> **TODO**: replace the text below with a note that follows the rules in "
        "this folder's README.md. Put a link after every figure, and give each "
        "section a heading that says which question it answers.\n\n"
        f"Source: {source}\n\n"
        "## Raw extraction (auto-generated; replace)\n\n"
        f"```\n{snippet}\n```\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--url",
        required=True,
        help="Authoritative URL to fetch. Must be on the assistant's allowlist.",
    )
    parser.add_argument(
        "--slug",
        help="Filename stem (without .md). If omitted, derived from title or URL.",
    )
    parser.add_argument(
        "--title",
        default="",
        help="Document title. If omitted, the URL is used.",
    )
    parser.add_argument(
        "--org",
        default="",
        help="Issuing organization (e.g. CBO, JCT, PWBM). Required for the "
        "frontmatter; the script asks if not provided.",
    )
    parser.add_argument(
        "--year",
        default="",
        help="Publication year (YYYY). Required for the frontmatter.",
    )
    parser.add_argument(
        "--keywords",
        default="",
        help="Comma-separated initial keywords. The user should extend this list.",
    )
    parser.add_argument(
        "--max-chars",
        type=int,
        default=8000,
        help="Cap on extracted text length (default 8000).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print to stdout instead of writing a file.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite the destination file if it already exists.",
    )
    args = parser.parse_args()

    # Imports here so --help doesn't fail if a dep is missing.
    from fiscal_model.assistant.sources import allowlisted_domain
    from fiscal_model.assistant.tools import AssistantTools

    domain = allowlisted_domain(args.url)
    if domain is None:
        print(
            f"ERROR: URL {args.url!r} is not on the assistant's allowlist.\n"
            "Update fiscal_model/assistant/sources.py first.",
            file=sys.stderr,
        )
        return 2

    # Reuse the live tool implementation — same fetch + extraction logic
    # the assistant uses at runtime. None of the other deps matter for fetch.
    tools = AssistantTools(
        scorer=None,
        baseline=None,
        cbo_score_map={},
        presets={},
    )
    result = tools.dispatch("fetch_url", {"url": args.url, "max_chars": args.max_chars})
    if "error" in result:
        err = result["error"]
        print(f"ERROR fetching {args.url}: {err}", file=sys.stderr)
        if "403" in err or "Forbidden" in err:
            print(
                "\nHint: some sites, cbo.gov and ssa.gov among them, often answer "
                "a script this way. Open the page in a browser and write the note "
                "by hand, in the format shown in "
                "fiscal_model/assistant/knowledge/README.md.",
                file=sys.stderr,
            )
        return 1
    text = result.get("text", "")
    if not text:
        print(f"ERROR: empty extraction from {args.url}", file=sys.stderr)
        return 1

    title = args.title or args.url
    slug = args.slug or _slugify(args.title or domain + "_" + args.url.rsplit("/", 1)[-1])
    if not slug:
        slug = "snapshot"

    keywords = [k.strip() for k in args.keywords.split(",") if k.strip()]

    body = _frontmatter(
        source=args.url,
        title=title,
        org=args.org or "TODO",
        year=args.year or "TODO",
        keywords=keywords,
    ) + "\n" + _starter_body(title=title, source=args.url, extracted_text=text)

    if args.dry_run:
        print(body)
        return 0

    dest_dir = ROOT / "fiscal_model" / "assistant" / "knowledge"
    dest_dir.mkdir(parents=True, exist_ok=True)
    path = dest_dir / f"{slug}.md"
    if path.exists() and not args.overwrite:
        print(
            f"ERROR: {path} already exists. Pass --overwrite to replace, or "
            f"choose a different --slug.",
            file=sys.stderr,
        )
        return 1
    path.write_text(body, encoding="utf-8")
    print(f"Wrote {path.relative_to(ROOT)} ({len(text):,} chars extracted)")
    print()
    print("Next steps:")
    print("  1. Read the page and write the note, following the rules in")
    print("     fiscal_model/assistant/knowledge/README.md.")
    print("  2. Set 'org' and 'year' if they are still TODO, and add keywords.")
    print("  3. Add its links to fiscal_model/data_files/assistant/note_links.csv.")
    print("  4. Run tests/test_knowledge_search.py.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
