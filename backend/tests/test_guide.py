"""The guide's worked examples are run through the calculator: every number in the guide is a checked number.

frontend/src/guide/{en,es}.md hold ```example blocks of "Label: value" inputs and "=> Name: value" expectations.
Input labels are the page's own words (frontend/src/locales, cut.field and cut.guideIn), each "Line N, <field>"; each
Name is a formula of the math view the page shows under "See the math", and its value is checked as the page shows it,
in the same language. The test reads both sides from the guide's text, so changing the guide or the code alone fails it.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from app.words import NAMES

STORED_NAME = {spanish: english for english, spanish in NAMES.items()}

from .http_client import ok, profile_id

ROOT = Path(__file__).resolve().parents[2]
GUIDE = ROOT / "frontend" / "src" / "guide"
LOCALES = ROOT / "frontend" / "src" / "locales"
TEXT_FIELDS = {"item", "size", "color", "fabric_type", "marker"}


def examples(text: str) -> list[dict]:
    found = []
    for block in re.findall(r"```example\n(.*?)```", text, flags=re.S):
        inputs, expects = [], []
        for line in block.strip().splitlines():
            expect = line.startswith("=> ")
            body = line[3:] if expect else line
            label, _, value = body.rpartition(": ")
            (expects if expect else inputs).append((label, value))
        found.append({"inputs": inputs, "expects": expects})
    return found


def guide(lang: str) -> list[dict]:
    return examples((GUIDE / f"{lang}.md").read_text(encoding="utf-8"))


def order(example: dict, lang: str) -> tuple[list[dict], int | None]:
    """The example's inputs as order lines, read by the page's own labels."""
    words = json.loads((LOCALES / f"{lang}.json").read_text(encoding="utf-8"))["cut"]
    by_name = {name: key for key, name in words["field"].items()}
    line_word, max_plies_label = words["guideIn"]["line"], words["guideIn"]["maxPlies"]
    lines: dict[int, dict] = {}
    max_plies = None
    for label, value in example["inputs"]:
        if label == max_plies_label:
            max_plies = int(value)
            continue
        head, _, field = label.partition(", ")
        assert head.startswith(line_word + " "), f"{lang}: '{label}' does not start with '{line_word} N, '"
        assert field in by_name, f"{lang}: '{field}' is not a field label on the plan screen"
        key = by_name[field]
        if key == "fabric_type":  # the Spanish guide names the seed's fabric types as the Spanish page shows them
            value = STORED_NAME.get(value, value)
        lines.setdefault(int(head[len(line_word) + 1:]), {})[key] = value if key in TEXT_FIELDS else float(value)
    return [lines[n] for n in sorted(lines)], max_plies


def shown(server, example: dict, lang: str) -> dict[str, str]:
    """Every formula the math view shows for the example, by its name: "value unit" as the page shows it."""
    lines, max_plies = order(example, lang)
    body = {"profile_id": profile_id(server), "name": "Guide example", "lines": lines, "choices": {}}
    if max_plies is not None:
        body["one_run"] = {"site": {"max_plies": max_plies}}  # on the one set of cutting values, as "Try it" sends it
    view = ok(server, "POST", f"/api/preview?lang={lang}&units=us", body)
    found = {}
    for step in view["math"]:
        for formula in step["formulas"]:
            name = formula["formula"][0]["text"]
            value = "".join(part["text"] for part in formula["values"]).rpartition(" = ")[2]
            # The guide may name the unit after the value ("5.04 h") or in the name ("Fabric, yd"), as the page does.
            found[name] = value
            found[f"{name}\t{value}"] = f"{value} {formula['unit']}".strip()
    return found


@pytest.mark.parametrize("lang", ["en", "es"])
def test_the_guide_has_its_worked_examples(lang) -> None:
    assert len(guide(lang)) == 3
    assert [len(e["expects"]) for e in guide(lang)] == [len(e["expects"]) for e in guide("en")]


@pytest.mark.parametrize("lang", ["en", "es"])
def test_every_worked_example_matches_the_calculator(server, lang) -> None:
    for example in guide(lang):
        found = shown(server, example, lang)
        for name, value in example["expects"]:
            assert name in found, f"{lang}: '{name}' is not a formula of the math view; it shows {sorted(found)}"
            shows = {found[name], found[f"{name}\t{found[name]}"]}
            assert value in shows, f"{lang}: {name} shows {found[name]}, the guide says {value}"


def test_an_altered_example_fails(server) -> None:
    """The check is real: change one number in the guide's text and the example no longer matches."""
    text = (GUIDE / "en.md").read_text(encoding="utf-8")
    altered = examples(text.replace("=> Fabric, yd, marker 1: 644.44", "=> Fabric, yd, marker 1: 644.40", 1))[0]
    name, value = next((n, v) for n, v in altered["expects"] if n == "Fabric, yd, marker 1")
    assert shown(server, altered, "en")[name] != value
