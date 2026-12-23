"""The guide's quick-answer example is run through the calculator: every number in it is a checked number.

frontend/src/guide/{en,es}.md hold a ```quick block of "Label: value" inputs and "=> Label: value" expectations,
each label a word the quick answer shows (frontend/src/locales, "simple"). The request is the one the quick answer
sends for those inputs (frontend/src/lib/simple.ts: the typed marker and fabric name on one line per color, the due date
as the planning horizon; frontend/tests/unit/simple-guide.test.ts checks the page builds this same request), and each
expectation is checked as the page shows it, in the same language. The browser test e2e simple.spec.ts runs the same
example on the real screen.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from app.engine.rounding import half_up
from app.sample import SAMPLE_LINES

from .http_client import ok, profile_id

ROOT = Path(__file__).resolve().parents[2]
GUIDE = ROOT / "frontend" / "src" / "guide"
LOCALES = ROOT / "frontend" / "src" / "locales"


def quick_examples(text: str) -> list[dict]:
    found = []
    for block in re.findall(r"```quick\n(.*?)```", text, flags=re.S):
        inputs, expects = {}, []
        for line in block.strip().splitlines():
            expect = line.startswith("=> ")
            label, _, value = (line[3:] if expect else line).rpartition(": ")
            if expect:
                expects.append((label, value))
            else:
                inputs[label] = value
        found.append({"inputs": inputs, "expects": expects})
    return found


def words(lang: str) -> dict:
    return json.loads((LOCALES / f"{lang}.json").read_text(encoding="utf-8"))


def plural(message: str, n: int) -> str:
    """vue-i18n's choice for "one | many": the first form for 1, the second otherwise."""
    forms = [f.strip() for f in message.split("|")]
    return forms[0] if n == 1 or len(forms) == 1 else forms[1]


def shown(value: float, places: int) -> str:
    """A number as the page shows it (lib/format.ts number): rounded half up, grouped by thousands."""
    return format(half_up(value, places), ",f")


def request(example: dict, lang: str, pid: int) -> dict:
    """The quick answer's request for the example's inputs (lib/simple.ts simpleBody, for an order of one's own): the
    typed marker and fabric name on one line per color, the rest of the line from the sample's, the generic item word in
    the page's language, no name or product."""
    s = words(lang)["simple"]
    length = example["inputs"][s["markerLength"]]
    assert length.endswith(" yd"), f"{lang}: the example's marker length is in yards"
    color = example["inputs"][s["color"]]
    quantity = int(example["inputs"][s["pieces"]].replace(",", ""))
    due = example["inputs"][s["dueHead"]]
    horizon = [s["due"][f"d{n}"] for n in range(1, 6)].index(due) + 1
    line = {k: SAMPLE_LINES[0][k] for k in ("perimeter_in", "drill_holes", "panels")}
    line |= {"item": s["item"], "fabric_type": example["inputs"][s["fabricName"]].strip(), "marker_length_yd": float(length.removesuffix(" yd")),
             "pieces_per_marker": int(example["inputs"][s["perMarker"]])}
    return {"profile_id": pid, "name": "", "product": "", "description": "",
            "lines": [{**line, "color": color, "quantity": quantity, "line_no": 1}],
            "choices": {"overproduction_allowed": False, "ticketing": "stack", "optimize": "fewest_spreads",
                        "horizon_shifts": horizon, "keep_styles_together": True, "sample": False}}


def answer(server, example: dict, lang: str) -> dict[str, str]:
    """What the quick answer shows for the example, by the screen's own labels."""
    view = ok(server, "POST", f"/api/preview?lang={lang}&units=us", request(example, lang, profile_id(server)))
    w = words(lang)
    s = w["simple"]
    o = view["output"]
    plies = {sp["plies"] for sp in o["spreads"]}
    pieces, over = o["order"]["pieces_cut"], o["order"]["over"]
    if over > 0:
        cut = s["moreThan"].format(n=shown(pieces, 0), o=shown(over, 0))
    elif over < 0:
        cut = s["fewerThan"].format(n=shown(pieces, 0), o=shown(-over, 0))
    else:
        cut = s["asOrdered"].format(n=shown(pieces, 0))
    rolls = o["bom"]["rolls"]
    return {
        s["label"]: f"{shown(o['capacity']['cutting_hours'], 1)} {s['unit']}",
        s["tSpreads"]: f"{shown(o['counts']['spreads'], 0)} × {shown(next(iter(plies)), 0)}" if len(plies) == 1 else "",
        s["fabric"]: f"{shown(o['bom']['fabric_yd'], 1)} yd, "
                     + plural(w["cut"]["count"]["rolls"], rolls).replace("{n}", shown(rolls, 0)),
        s["cut"]: cut,
    }


@pytest.mark.parametrize("lang", ["en", "es"])
def test_the_guide_has_its_quick_example(lang) -> None:
    found = quick_examples((GUIDE / f"{lang}.md").read_text(encoding="utf-8"))
    assert len(found) == 1
    assert len(found[0]["expects"]) == 4


@pytest.mark.parametrize("lang", ["en", "es"])
def test_the_quick_example_matches_the_calculator(server, lang) -> None:
    example = quick_examples((GUIDE / f"{lang}.md").read_text(encoding="utf-8"))[0]
    shows = answer(server, example, lang)
    for label, value in example["expects"]:
        assert label in shows, f"{lang}: '{label}' is not a figure of the quick answer; it shows {sorted(shows)}"
        assert shows[label] == value, f"{lang}: {label} shows {shows[label]}, the guide says {value}"


def test_an_altered_quick_example_fails(server) -> None:
    """The check is real: change one number in the guide's text and the example no longer matches."""
    text = (GUIDE / "en.md").read_text(encoding="utf-8")
    altered = quick_examples(text.replace("=> Spreads × plies: 3 × 25", "=> Spreads × plies: 3 × 24", 1))[0]
    label, value = next((n, v) for n, v in altered["expects"] if n == "Spreads × plies")
    assert answer(server, altered, "en")[label] != value
    # And an input: more pieces, a different answer.
    more = quick_examples(text.replace("Pieces: 600", "Pieces: 900", 1))[0]
    hours = next(v for n, v in more["expects"] if n == "Cutting time for this order")
    assert answer(server, more, "en")["Cutting time for this order"] != hours


def test_an_altered_quick_marker_fails(server) -> None:
    """The marker the example types is the one sent: a longer marker, a different answer."""
    text = (GUIDE / "en.md").read_text(encoding="utf-8")
    longer = quick_examples(text.replace("Marker length: 8.749 yd", "Marker length: 12 yd", 1))[0]
    fabric = next(v for n, v in longer["expects"] if n == "Fabric to pull")
    assert answer(server, longer, "en")["Fabric to pull"] != fabric


@pytest.mark.parametrize("lang", ["en", "es"])
def test_the_typed_fabric_name_changes_no_figure(server, lang) -> None:
    """The fabric is a label on the order (the owner, Dec 23: "Fabric type, yes but never as a list"): the example's
    own name and the sample's give the same quick answer."""
    text = (GUIDE / f"{lang}.md").read_text(encoding="utf-8")
    example = quick_examples(text)[0]
    label = words(lang)["simple"]["fabricName"]
    assert example["inputs"][label] != SAMPLE_LINES[0]["fabric_type"]
    shows = answer(server, example, lang)
    for name in (SAMPLE_LINES[0]["fabric_type"], "Cuerpo", "Piqué ñ", "x" * 120):
        assert answer(server, {**example, "inputs": {**example["inputs"], label: name}}, lang) == shows, name
