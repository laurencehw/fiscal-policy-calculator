"""
Curated-knowledge search.

The ``knowledge/`` directory holds hand-maintained Markdown notes on
authoritative material (CBO's baseline, the Social Security trustees'
report, the 2017 tax law, key definitions, …). Each file starts with a small
YAML-ish front matter:

    ---
    source: https://www.cbo.gov/publication/...
    title: The Budget and Economic Outlook: 2026 to 2036
    org: CBO
    year: 2026
    keywords: [deficit, baseline, primary deficit, projections, ...]
    ---

A note is searched by its sections, the parts that start with a ``## ``
heading. The first step finds the notes: each section is scored with BM25 on
its own text plus the note's title and ``keywords``, and a note ranks by its
best section, so a synonym in ``keywords`` ("primary balance") still brings
the note up. The second step picks sections inside each note found, on the
sections' own words. The best note returns up to four sections, the second up
to two and the rest one each. A section comes back whole, so the figure a
question asks about arrives with the link printed beside it.

The published proposals (``site_data/presets``) are searched beside the notes,
one summary each. The folder's ``README.md`` is for people who edit the notes,
and it isn't searched.

The index is built on the first query and rebuilt when any file changes.
"""

from __future__ import annotations

import contextlib
import math
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..preset_ids import EXCLUSIVE_GROUPS

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
_SECTION_RE = re.compile(r"(?m)^(?=## )")
_URL_RE = re.compile(r"https?://\S+")
#: A word, a word that starts with digits (``401k``) or a whole number
#: (``2036``, ``39.6``, ``25,500``). A hyphen ends a word, so "clean energy"
#: finds "clean-energy".
_TOKEN_RE = re.compile(r"\d*[a-z][a-z0-9_']+|\d+[a-z]\b|\d+(?:[.,]\d+)*")
#: ``401(k)`` is typed ``401k`` about as often.
_ACCOUNT_RE = re.compile(r"\b(\d{3})\(([a-z])\)")
#: ``$250K`` and ``$250,000`` are the same threshold. ``401k`` is an account.
_THOUSANDS_RE = re.compile(r"\b(?!401k)(\d{1,3})k\b")
#: The interest rate less the growth rate, in the ways people write it.
_R_MINUS_G_RE = re.compile(r"\br\s*(?:[-−–<>]|minus|vs\.?|versus)\s*g\b")
#: Words that carry no subject. The second group is what a question adds: left
#: in, "how much does" outweighs the word the question is about, because few
#: sections contain it.
_STOPWORDS = frozenset(
    {
        "the", "a", "an", "and", "or", "but", "if", "of", "in", "on", "for", "to",
        "is", "are", "was", "were", "be", "been", "being", "this", "that", "these",
        "those", "by", "with", "from", "as", "at", "it", "its", "into",
    }
    | {
        "what", "how", "why", "when", "where", "which", "who", "whom", "whose",
        "do", "does", "did", "doing", "done", "will", "would", "can", "could",
        "should", "may", "might", "have", "has", "had", "having", "get", "gets",
        "got", "much", "many", "more", "most", "some", "any", "such", "so", "than",
        "not", "no", "about", "there", "their", "they", "them", "he", "she", "his",
        "her", "we", "us", "our", "you", "your", "i", "my", "me",
    }
)


#: The presets that change the corporate statutory rate, the only change
#: ``fiscal_model.supply_channel`` prices.
#: The proposals whose view with economic feedback has a supply side (``supply_channel.py``).
_WITH_A_SUPPLY_SIDE = frozenset({*EXCLUSIVE_GROUPS["corporate-rate"], "bonus-depreciation-repeal"})

#: Bound on a preset summary returned to the assistant; every one fits today.
_PRESET_EXCERPT_CHARS = 2_400

#: Bound on one section of a note. ``tests/test_knowledge_search.py`` keeps every
#: section shorter than this, so nothing is cut on the way to the assistant.
_SECTION_CHARS = 1_800

#: How many sections the best note, the second and each later one may return.
_SECTIONS_BY_RANK = (4, 2, 1)

#: BM25's usual settings.
_K1, _B = 1.5, 0.75

#: Written for people who edit the notes.
_NOT_SEARCHED = frozenset({"README.md"})


def note_files(knowledge_dir: Path) -> list[Path]:
    """The notes the search reads, which is every Markdown file but the folder's guide."""
    if not knowledge_dir.exists():
        return []
    return sorted(p for p in knowledge_dir.glob("*.md") if p.name not in _NOT_SEARCHED)


def _stem(word: str) -> str:
    """Drop the endings that split one word into several: taxes, taxed, taxing -> tax."""
    word = word.rstrip("'").removesuffix("'s")
    if len(word) <= 3:
        return word
    if word.endswith("ies") and len(word) > 4:
        word = word[:-3] + "y"
    elif word.endswith(("xes", "ches", "shes", "sses")):
        word = word[:-2]
    elif word.endswith("s") and not word.endswith(("ss", "us", "is")):
        word = word[:-1]
    for ending in ("ing", "ed"):
        root = word.removesuffix(ending)
        if root != word and len(root) >= 3 and re.search("[aeiouy]", root):
            # "capping" -> "cap", but "calling" -> "call".
            doubled = root[-1] == root[-2] and root[-1] not in "lsz"
            word = root[:-1] if doubled else root
            break
    # "repeal", "extend" and "eliminate" lose the same letters in every form.
    return word[:-1] if len(word) > 4 and word.endswith("e") else word


def _tokenize(text: str) -> list[str]:
    """The words and numbers a text is about, in lower case and without endings."""
    text = _URL_RE.sub(" ", text.lower())
    text = _ACCOUNT_RE.sub(r"\1\2", text)
    text = _THOUSANDS_RE.sub(r"\1,000", text)
    text = _R_MINUS_G_RE.sub(" rminusg ", text)
    return [
        _stem(token)
        for token in _TOKEN_RE.findall(text)
        if token not in _STOPWORDS and len(token) > 1
    ]


def _sections(body: str) -> list[str]:
    """A note's sections: any text under its title, then each ``## `` part."""
    parts = [part.strip() for part in _SECTION_RE.split(body)]
    return [part for part in parts if part and not (part.startswith("# ") and "\n" not in part)]


def _bounded(section: str) -> str:
    """A section, cut at the end of a line if a new note ever has one too long to return."""
    if len(section) <= _SECTION_CHARS:
        return section
    head = section[:_SECTION_CHARS]
    return head[: head.rfind("\n")].rstrip() + "\n…" if "\n" in head else head.rstrip() + "…"


def _parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Return ``(metadata, body)`` for a Markdown file with optional frontmatter."""
    match = _FRONTMATTER_RE.match(text)
    if not match:
        return {}, text
    raw = match.group(1)
    body = text[match.end():]
    meta: dict[str, Any] = {}
    for line in raw.splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        value = value.strip()
        if value.startswith("[") and value.endswith("]"):
            # Naive list parse: comma-separated.
            inner = value[1:-1]
            meta[key.strip()] = [v.strip().strip("'\"") for v in inner.split(",") if v.strip()]
        else:
            meta[key.strip()] = value.strip("'\"")
    return meta, body


class _Bm25:
    """BM25 over a list of token lists."""

    def __init__(self, token_lists: list[list[str]]) -> None:
        self._freqs = [Counter(tokens) for tokens in token_lists]
        self._lengths = [len(tokens) for tokens in token_lists]
        self._average = (sum(self._lengths) / len(self._lengths)) if self._lengths else 0.0
        self._df = Counter(term for freq in self._freqs for term in freq)

    def score(self, index: int, query: list[str]) -> float:
        n = len(self._freqs)
        freq = self._freqs[index]
        norm = 1 - _B + _B * (self._lengths[index] / self._average if self._average else 1)
        total = 0.0
        for term in query:
            tf = freq.get(term, 0)
            if tf:
                df = self._df[term]
                idf = math.log((n - df + 0.5) / (df + 0.5) + 1)
                total += idf * tf * (_K1 + 1) / (tf + _K1 * norm)
        return total


@dataclass
class _IndexedDoc:
    """One note or preset. ``sections`` is empty for a preset, which comes back whole."""

    path: Path
    metadata: dict[str, Any]
    body: str
    sections: list[str] = field(default_factory=list)


def _strip_leading_emoji(label: str) -> str:
    """Remove leading emoji / symbol prefixes from preset names."""
    return re.sub(r"^[^\w$+\-]+", "", label).strip()


def _format_signed_billions(value: float | None) -> str:
    if value is None:
        return "n/a"
    sign = "+" if value > 0 else "-" if value < 0 else ""
    mag = abs(float(value))
    if mag >= 1000:
        return f"{sign}${mag / 1000:.2f}T ({sign}${mag:,.1f}B)"
    return f"{sign}${mag:,.1f}B"


def _years_named(window: str) -> list[str]:
    """First and last year in a window's text: FY2027-2036 and CY2027-2036 name the same years."""
    return re.findall(r"(?:19|20)\d{2}", window)[:2]


def _discover_presets_dir(knowledge_dir: Path) -> Path | None:
    """Auto-discover ``site_data/presets`` when using the repo's own knowledge dir."""
    resolved = knowledge_dir.resolve()
    if resolved.name == "knowledge" and resolved.parent.name == "assistant":
        candidate = resolved.parents[2] / "site_data" / "presets"
        if candidate.is_dir():
            return candidate
    return None


def _preset_json_to_doc(
    path: Path,
    index_meta: dict[str, Any],
) -> _IndexedDoc | None:
    """Convert one ``site_data/presets/<id>.json`` into an indexed RAG document."""
    import json

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None

    preset_id = str(data.get("id") or path.stem)
    conv = data.get("conventional") or {}
    dyn = data.get("dynamic") or {}
    cred = conv.get("credibility") or {}

    raw_name = str(conv.get("policy_name") or preset_id)
    title = _strip_leading_emoji(raw_name) or preset_id
    desc = str(conv.get("policy_description") or "").replace("\\$", "$")
    window = str(conv.get("budget_window") or "FY2026-2035")
    vintage = str(conv.get("baseline_vintage") or "")
    conv_10yr = conv.get("ten_year_deficit_impact")
    dyn_10yr = dyn.get("dynamic_adjusted_impact")

    area = str(index_meta.get("area") or cred.get("category") or "")
    cbo_source = str(index_meta.get("cbo_source") or "").strip()
    official_b = cred.get("own_row_official_billions")
    tier_label = str(cred.get("own_row_tier_label") or "").strip()
    own_window = str(cred.get("own_row_window") or "").strip()
    scored_window = str(cred.get("own_row_scored_window") or "").strip()
    abs_err = cred.get("own_row_abs_pct_error")
    status = index_meta.get("status") or {}
    # An archived or tariff score is not a change from the CBO baseline, so it
    # must not carry that baseline's name (web/lib/lawStatus.ts does the same).
    measured = status.get("scored_against") or (
        "pre-2025 law" if status.get("pre_2025_law") else None
    )
    basis = f"measured against {measured}" if measured else f"{vintage} CBO baseline"
    if not measured and status.get("starts_from"):
        basis += f", with {status['starts_from']}"

    direction = (
        "increases the deficit"
        if isinstance(conv_10yr, (int, float)) and conv_10yr > 0
        else "reduces the deficit"
        if isinstance(conv_10yr, (int, float)) and conv_10yr < 0
        else "is budget-neutral"
    )

    lines = [
        f"Preset `{preset_id}` ({title}, area: {area or 'Fiscal policy'}).",
        desc,
        (
            f"Calculator 10-year conventional estimate ({window}, {basis}): "
            f"{_format_signed_billions(conv_10yr)} ({direction})."
        ),
    ]
    if isinstance(dyn_10yr, (int, float)):
        dyn_model = str(dyn.get("dynamic_model") or "FRB/US-Lite")
        supply = "" if preset_id in _WITH_A_SUPPLY_SIDE else ", no supply-side channel"
        lines.append(
            f"Dynamic score with demand feedback and debt service ({dyn_model}{supply}): "
            f"{_format_signed_billions(dyn_10yr)}."
        )
    if cred.get("no_score_reason"):
        lines.append(cred["no_score_reason"])
        lines.extend(
            f"Closest published figure, from {figure['source']}: {figure['text']} ({figure['url']})"
            for figure in cred.get("closest_published") or []
        )
    if official_b is not None:
        ends = cred.get("own_row_range_billions")
        figure = " to ".join(_format_signed_billions(end) for end in ends or [official_b])
        bench_parts = [f"Published {'range' if ends else 'benchmark'}: {figure}"]
        if cbo_source:
            bench_parts.append(f"({cbo_source})")
        if own_window:
            bench_parts.append(f"over {own_window}")
        if tier_label and ends:
            bench_parts.append(f"[{tier_label}; compared with the smaller figure]")
        elif tier_label and isinstance(abs_err, (int, float)):
            bench_parts.append(f"[{tier_label}, {abs_err:.1f}% gap]")
        lines.append(" ".join(bench_parts) + ".")
        # Not every comparison is run on the published figure's own years.
        if own_window and scored_window and _years_named(own_window) != _years_named(scored_window):
            lines.append(
                f"That comparison ran the calculator on {scored_window} rather than on the published figure's years."
            )
        # Nor is every published figure for quite the same policy.
        if cred.get("own_row_scope_differs"):
            lines.append(str(cred["own_row_scope_differs"]).strip())
        # A comparison keeps the projection it was made on when the site's moves on.
        scored_baseline = str(cred.get("own_row_scored_baseline") or "").strip()
        if scored_baseline and not measured and scored_baseline != vintage:
            lines.append(
                f"That comparison ran the calculator on CBO's {scored_baseline} projection, "
                f"and the estimate above starts from the {vintage} one."
            )
    if status.get("note"):
        lines.append(
            f"Legal status as of {status.get('as_of')}: {status.get('label')}. {status['note']}"
        )
    lines.append(f"Preset page: https://fiscal.lwilsesamson.com/explore/{preset_id}")

    body = "\n".join(line for line in lines if line)

    # Rich synonyms so natural-language policy queries hit the preset directly.
    slug_words = preset_id.replace("-", " ")
    keywords = [preset_id, slug_words, title, area]
    lower_blob = f"{preset_id} {title} {desc}".lower()
    if "aca" in lower_blob or "ptc" in lower_blob or "premium" in lower_blob:
        keywords.extend(["ACA", "Affordable Care Act", "premium tax credits", "PTC", "Obamacare", "subsidies"])
        if "enhanced" in lower_blob or "extend" in preset_id:
            keywords.extend(["enhanced", "extend", "extending", "restore", "restoring"])
        if "repeal" in lower_blob:
            keywords.extend(["repeal", "eliminate"])
    if "tcja" in lower_blob:
        keywords.extend(["TCJA", "Tax Cuts and Jobs Act", "2017 tax cuts", "extension"])
    if "tariff" in lower_blob:
        keywords.extend(["tariff", "tariffs", "trade", "imports", "customs"])
    if "ctc" in lower_blob or "child" in lower_blob:
        keywords.extend(["CTC", "Child Tax Credit", "refundable"])
    if "eitc" in lower_blob:
        keywords.extend(["EITC", "Earned Income Tax Credit"])
    if "salt" in lower_blob:
        keywords.extend(["SALT", "state and local tax deduction"])
    if "ss-" in preset_id or "social security" in lower_blob or "payroll" in lower_blob:
        keywords.extend(["Social Security", "payroll tax", "OASDI", "taxable maximum"])

    org = f"Fiscal Policy Calculator ({cbo_source})" if cbo_source else "Fiscal Policy Calculator"
    meta: dict[str, Any] = {
        "title": f"{title} — Site Preset ({preset_id})",
        "org": org,
        "year": window,
        "source": f"https://fiscal.lwilsesamson.com/explore/{preset_id}",
        "preset_id": preset_id,
        "keywords": [k for k in keywords if k],
    }
    return _IndexedDoc(path=path, metadata=meta, body=body)


def _unit_tokens(doc: _IndexedDoc) -> list[list[str]]:
    """What the first step scores: a preset's summary, or each section of a note.

    Both carry the title and the keywords. A preset's keywords count twice, because
    they stand in for the ways people name a proposal.
    """
    title = str(doc.metadata.get("title") or "")
    keywords = " ".join(doc.metadata.get("keywords") or [])
    if not doc.sections:
        return [_tokenize(" ".join([title, *[keywords] * 2, doc.body]))]
    return [
        _tokenize(" ".join([title, keywords, *[section.splitlines()[0]] * 2, section]))
        for section in doc.sections
    ]


class KnowledgeSearcher:
    """BM25 over the notes' sections and the published presets' summaries."""

    def __init__(
        self,
        knowledge_dir: str | Path,
        presets_dir: str | Path | None = None,
    ) -> None:
        self.knowledge_dir = Path(knowledge_dir)
        self.presets_dir: Path | None = (
            Path(presets_dir)
            if presets_dir is not None
            else _discover_presets_dir(self.knowledge_dir)
        )
        self._docs: list[_IndexedDoc] = []
        #: The document and the section (or ``None``) behind each scored unit.
        self._units: list[tuple[int, int | None]] = []
        self._finder = _Bm25([])
        self._picker = _Bm25([])
        self._mtime_seen: dict[Path, float] = {}

    # ---- index management -----------------------------------------------

    def _source_files(self) -> tuple[list[Path], list[Path]]:
        md_files = note_files(self.knowledge_dir)
        preset_files: list[Path] = []
        if self.presets_dir is not None and self.presets_dir.exists():
            preset_files = sorted(
                p for p in self.presets_dir.glob("*.json") if p.name != "index.json"
            )
        return md_files, preset_files

    def _needs_rebuild(self) -> bool:
        md_files, preset_files = self._source_files()
        if not md_files and not preset_files:
            return bool(self._docs)
        current: dict[Path, float] = {}
        for path in (*md_files, *preset_files):
            try:
                current[path] = path.stat().st_mtime
            except OSError:
                continue
        if set(current) != set(self._mtime_seen):
            return True
        return any(current[p] != self._mtime_seen.get(p) for p in current)

    def _build_index(self) -> None:
        import json

        self._docs = []
        self._mtime_seen = {}
        md_files, preset_files = self._source_files()

        for path in md_files:
            try:
                text = path.read_text(encoding="utf-8")
            except OSError:
                continue
            meta, body = _parse_frontmatter(text)
            self._docs.append(
                _IndexedDoc(
                    path=path,
                    metadata=meta,
                    body=body,
                    sections=_sections(body) or [body.strip()],
                )
            )
            self._mtime_seen[path] = path.stat().st_mtime

        index_by_id: dict[str, dict[str, Any]] = {}
        if self.presets_dir is not None:
            index_path = self.presets_dir / "index.json"
            if index_path.exists():
                try:
                    raw_index = json.loads(index_path.read_text(encoding="utf-8"))
                    for row in raw_index.get("presets") or []:
                        index_by_id[str(row["id"])] = row
                except (OSError, ValueError, AttributeError, KeyError, TypeError):
                    index_by_id = {}

        for path in preset_files:
            doc = _preset_json_to_doc(path, index_by_id.get(path.stem, {}))
            if doc is None:
                continue
            self._docs.append(doc)
            with contextlib.suppress(OSError):
                self._mtime_seen[path] = path.stat().st_mtime

        self._units = []
        found_by: list[list[str]] = []
        picked_by: list[list[str]] = []
        for d, doc in enumerate(self._docs):
            for s, tokens in enumerate(_unit_tokens(doc)):
                self._units.append((d, s if doc.sections else None))
                found_by.append(tokens)
                picked_by.append(
                    _tokenize(" ".join([*[doc.sections[s].splitlines()[0]] * 2, doc.sections[s]]))
                    if doc.sections
                    else tokens
                )
        self._finder = _Bm25(found_by)
        self._picker = _Bm25(picked_by)

    # ---- search ----------------------------------------------------------

    def search(self, query: str, k: int = 4) -> list[dict[str, Any]]:
        """The ``k`` notes and presets that fit ``query`` best, with the text that fits."""
        if self._needs_rebuild():
            self._build_index()
        words = _tokenize(query)
        if not words:
            return []

        best: dict[int, float] = {}
        units: dict[int, list[int]] = {}
        for unit, (d, _) in enumerate(self._units):
            score = self._finder.score(unit, words)
            if score > 0:
                best[d] = max(score, best.get(d, 0.0))
                units.setdefault(d, []).append(unit)

        hits: list[dict[str, Any]] = []
        for rank, d in enumerate(sorted(best, key=lambda d: -best[d])[:k]):
            doc = self._docs[d]
            hit: dict[str, Any] = {
                "title": doc.metadata.get("title", doc.path.stem),
                "org": doc.metadata.get("org"),
                "year": doc.metadata.get("year"),
                "source_url": doc.metadata.get("source"),
                "file": doc.path.name,
                "score": round(best[d], 3),
            }
            if doc.sections:
                limit = _SECTIONS_BY_RANK[min(rank, len(_SECTIONS_BY_RANK) - 1)]
                hit["excerpt"] = self._best_sections(doc, units[d], words, limit)
            else:
                # A preset's summary is short (up to ~1,700 characters with a
                # legal-status note), so it comes back whole and the assistant never
                # misses the ten-year figure, the benchmark or a law that has changed.
                hit["excerpt"] = doc.body[:_PRESET_EXCERPT_CHARS].strip()
                hit["preset_id"] = doc.metadata["preset_id"]
            hits.append(hit)
        return hits

    def _best_sections(
        self, doc: _IndexedDoc, units: list[int], words: list[str], limit: int
    ) -> str:
        """The sections of one note that match on their own words, in the note's order.

        A note can be found by its keywords alone. It then returns its opening.
        """
        scored = [(self._picker.score(unit, words), -unit) for unit in units]
        chosen = sorted(-unit for score, unit in sorted(scored, reverse=True)[:limit] if score > 0)
        texts = [doc.sections[self._units[unit][1] or 0] for unit in chosen] or doc.sections[:1]
        return "\n\n".join(_bounded(text) for text in texts)


__all__ = ["KnowledgeSearcher", "note_files"]
