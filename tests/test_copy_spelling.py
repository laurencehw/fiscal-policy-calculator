"""Keep US spelling across non-docstring Python strings that can reach the site.

Walks ``fiscal_model/`` (excluding ``fiscal_model/ui/``), ``api.py``, and the
two scripts that write the site's data with ``ast``, inspects every string constant that is not a
docstring, and fails on unambiguous British spellings from the same
conservative list used in ``web/lib/copy.test.ts``.
"""

from __future__ import annotations

import ast
import itertools
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Conservative list of unambiguous British spellings.
# Keep this list in sync with web/lib/copy.test.ts.
# Deliberately excludes words that are valid US forms or context-dependent
# ("license", "practice", "advisor", "de minimis", "cancellation", "totally", "analyses").
BRITISH_WORDS: frozenset[str] = frozenset(
    {
        # -our / -or
        "behaviour",
        "behaviours",
        "behavioural",
        "labour",
        "labours",
        "favour",
        "favours",
        "favoured",
        "favouring",
        "favourable",
        "unfavourable",
        "colour",
        "colours",
        "coloured",
        "neighbour",
        "neighbours",
        "neighbourhood",
        "neighbourhoods",
        "honour",
        "honours",
        "honoured",
        "honouring",
        "harbour",
        "harbours",
        # -ise / -ize
        "specialise",
        "specialises",
        "specialised",
        "specialising",
        "recognise",
        "recognises",
        "recognised",
        "recognising",
        "organise",
        "organises",
        "organised",
        "organising",
        "organisation",
        "organisations",
        "summarise",
        "summarises",
        "summarised",
        "summarising",
        "normalise",
        "normalises",
        "normalised",
        "normalising",
        "standardise",
        "standardises",
        "standardised",
        "standardising",
        "prioritise",
        "prioritises",
        "prioritised",
        "prioritising",
        "utilise",
        "utilises",
        "utilised",
        "utilising",
        "utilisation",
        "realise",
        "realises",
        "realised",
        "realising",
        "unrealised",
        "characterise",
        "characterises",
        "characterised",
        "characterising",
        "characterisation",
        "categorise",
        "categorises",
        "categorised",
        "categorising",
        "penalise",
        "penalises",
        "penalised",
        "penalising",
        "itemise",
        "itemises",
        "itemised",
        "itemising",
        "itemiser",
        "itemisers",
        "itemisation",
        "modernise",
        "modernises",
        "modernised",
        "modernising",
        "modernisation",
        "subsidise",
        "subsidises",
        "subsidised",
        "subsidising",
        "capitalise",
        "capitalises",
        "capitalised",
        "capitalising",
        "capitalisation",
        "authorise",
        "authorises",
        "authorised",
        "authorising",
        "parameterise",
        "parameterises",
        "parameterised",
        "parameterising",
        "parameterisation",
        "optimise",
        "optimises",
        "optimised",
        "optimising",
        "optimisation",
        "minimise",
        "minimises",
        "minimised",
        "minimising",
        "maximise",
        "maximises",
        "maximised",
        "maximising",
        "stabilise",
        "stabilises",
        "stabilised",
        "stabilising",
        "equalise",
        "equalises",
        "equalised",
        "equalising",
        "finalise",
        "finalises",
        "finalised",
        "finalising",
        # -lled / -lling / -ller
        "modelled",
        "modelling",
        "modeller",
        "modellers",
        "unmodelled",
        "labelled",
        "labelling",
        "relabelled",
        "relabelling",
        "mislabelled",
        "cancelled",
        "cancelling",
        "travelled",
        "travelling",
        "totalling",
        "totalled",
        # Other unambiguous British forms
        "centre",
        "centres",
        "centred",
        "centring",
        "licence",
        "licences",
        "defence",
        "defences",
        "programme",
        "programmes",
        "judgement",
        "judgements",
        "analyse",
        "analysed",
        "analysing",
        "ageing",
        "grey",
        "greys",
        "artefact",
        "artefacts",
        "aluminium",
        "analogue",
        "analogues",
        "enrol",
        "enrols",
        "enrolment",
        "enrolments",
    }
)

# Exact tokens that must stay in Python string constants, each with a one-line reason.
ALLOWED_TOKENS: dict[str, str] = {
    "unmodelled": "Compared pair-kind enum value in fiscal_model/package_interactions.py.",
    "additive_only_unmodelled": (
        "Compared package status constant in fiscal_model/package_interactions.py."
    ),
}

# Exact string constants that must stay unchanged, each with a one-line reason.
ALLOWED_STRINGS: dict[str, str] = {
    "Labour share (wL/Y)": (
        "Calibration dict key in fiscal_model/models/olg/calibration.py asserted by tests/test_olg.py."
    ),
}

_URL_RE = re.compile(r"https?://[^\s\"'<>)]+")
_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")


def _python_source_files() -> list[Path]:
    # The exporter and the snapshot builder write the site's data. The other
    # scripts are one-off analyses whose strings never reach a page.
    files: list[Path] = [
        ROOT / "api.py",
        ROOT / "scripts" / "export_static.py",
        ROOT / "scripts" / "site_snapshots.py",
    ]
    for path in sorted((ROOT / "fiscal_model").rglob("*.py")):
        rel = path.relative_to(ROOT)
        if rel.parts[:2] == ("fiscal_model", "ui"):
            continue
        files.append(path)
    return files


def _docstring_node_ids(tree: ast.AST) -> set[int]:
    """Return AST node ids for module/class/function docstrings and PEP 257 attribute docstrings."""
    ids: set[int] = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if not isinstance(body, list) or not body:
            continue
        if isinstance(
            node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            first = body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                ids.add(id(first.value))
        if isinstance(node, (ast.Module, ast.ClassDef)):
            for prev, curr in itertools.pairwise(body):
                if (
                    isinstance(prev, (ast.Assign, ast.AnnAssign))
                    and isinstance(curr, ast.Expr)
                    and isinstance(curr.value, ast.Constant)
                    and isinstance(curr.value.value, str)
                ):
                    ids.add(id(curr.value))
    return ids


def test_python_strings_use_us_spelling() -> None:
    files = _python_source_files()
    assert files
    failures: list[str] = []

    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=rel)
        doc_ids = _docstring_node_ids(tree)

        for node in ast.walk(tree):
            if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
                continue
            if id(node) in doc_ids:
                continue
            text = node.value
            if text in ALLOWED_STRINGS:
                continue
            cleaned = _URL_RE.sub(" ", text)
            for token in _TOKEN_RE.findall(cleaned):
                lower = token.lower()
                if lower in ALLOWED_TOKENS:
                    continue
                for part in re.split(r"[-_]+", lower):
                    if part in BRITISH_WORDS:
                        failures.append(f"{rel}:{node.lineno}: {token!r}")
                        break

    assert not failures, "British spelling(s) found in Python strings:\n" + "\n".join(failures)
