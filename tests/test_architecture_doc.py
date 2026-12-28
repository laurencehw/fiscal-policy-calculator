"""``docs/ARCHITECTURE.md`` shows what the API answers today.

The document prints two example requests with their answers. Until December
2026 they were a year of scoring changes behind: they gave -$302.2B for a
request the API answered with -$418.1B. These tests send the same two requests
and compare every number, and check that the list of endpoints is complete.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

import api as api_module
from fiscal_model import api_security

DOC = Path(__file__).resolve().parents[1] / "docs" / "ARCHITECTURE.md"

#: One printed field: a quoted name and a number.
_FIELD = re.compile(r'"(\w+)": (-?\d+(?:\.\d+)?)')


def _rest_section() -> str:
    text = DOC.read_text(encoding="utf-8")
    start = text.index("### REST API\n")
    return text[start : text.index("## Ask Assistant Architecture\n", start)]


def _examples() -> list[tuple[dict[str, Any], str]]:
    """Each printed request to ``POST /score`` with the answer below it."""
    found = re.findall(r"```\nPOST /score\n(\{.*?\})\n\n200 OK \(abridged\)\n(.*?)```", _rest_section(), re.S)
    return [(json.loads(request), answer) for request, answer in found]


@pytest.fixture(scope="module")
def client():
    api_security.configure(per_minute=100_000, burst=100_000)
    yield TestClient(api_module.app)
    api_security.configure()


def test_there_is_a_conventional_and_a_dynamic_example():
    assert [request["dynamic"] for request, _ in _examples()] == [False, True]


@pytest.mark.parametrize("index", [0, 1])
def test_the_printed_answers_are_todays(client, index):
    request, printed = _examples()[index]
    response = client.post("/score", json=request)
    assert response.status_code == 200, response.text
    answer = response.json()

    head, _, rest = printed.partition('"year_by_year": [{')
    first_year, _, tail = rest.partition("}, ...]")
    checked = 0
    top = {**answer, **(answer["dynamic_assumptions"] or {})}
    for text, source in ((head, top), (first_year, answer["year_by_year"][0]), (tail, answer["credibility"])):
        for name, value in _FIELD.findall(text):
            places = len(value.partition(".")[2])
            assert round(source[name], places) == float(value), f"{name}: the API answers {source[name]}"
            checked += 1
    assert checked >= 6

    for name in ("budget_window", "dynamic_model"):
        stated = re.search(rf'"{name}": "([^"]+)"', printed)
        if stated:
            assert answer[name] == stated.group(1)


def test_the_list_of_endpoints_is_complete():
    paths = {route.path for route in api_module.app.routes if isinstance(route, APIRoute)} - {"/"}
    listed = set(re.findall(r"`(?:POST )?(/[a-z/]+)`", _rest_section().split("the schemas are served at")[0]))
    assert listed == paths
