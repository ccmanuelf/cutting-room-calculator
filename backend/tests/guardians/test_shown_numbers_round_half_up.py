"""Guardian: every number the app shows is rounded half up, through app/engine/rounding.py.

Python's round() and a format precision ("{x:.2f}", "{x:g}", format(x, ".1f"), "%.2f") round a float's binary value
half to even, so 22.985 (held as 22.98499999...) reads 22.98 there and 22.99 on the page, in the XLSX and in the
answer. The review of Dec 23 found that pattern in the reports' settings table, the PDF's chart labels and the
messages, after the math view had been fixed; this keeps it from being written again anywhere in the backend.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
FIXTURE = BACKEND / "tests" / "fixtures" / "display_rounding.py"
USE = "round half up with app/engine/rounding.py (half_up, places, significant or plain)"
# A precision (".2", ".15") or a float's presentation type ("f", "g", "e", "%"): either one rounds the number.
ROUNDS = re.compile(r"\.\d*|[eEfFgG%]$")
# Their results are Decimals already rounded half up: formatting one again at its own places rounds nothing.
HELPERS = {"half_up", "significant"}
# Allowed exceptions, each with its reason, by file and the code itself.
SORT_KEY = "a key that merges or orders spreads by their length to nine places; never shown"
PARTS = ("exports.shown_parts: clears floating-point noise from sums and differences of values already rounded half "
         "up to the same places, which are never a tie")
ALLOWED: dict[tuple[str, str], str] = {
    ("app/engine/rounding.py", 'f"{float(value):.15g}"'): "reads a float's 15 significant digits: the input of the "
                                                         "half-up rounding itself",
    ("app/engine/calc.py", "round(sp.marker_length_yd, 9)"): SORT_KEY,
    ("app/engine/layplan.py", "round(length, 9)"): SORT_KEY,
    ("app/engine/layplan.py", "round(max(lengths), 9)"): SORT_KEY,
    ("app/exports.py", "round(t - ra - rb, places)"): PARTS,
    ("app/exports.py", "round(ra + (d if d and to_a else 0.0), places)"): PARTS,
    ("app/exports.py", "round(rb + (d if d and not to_a else 0.0), places)"): PARTS,
}


def _spec_text(spec: ast.expr | None) -> str:
    if not isinstance(spec, ast.JoinedStr):
        return ""
    return "".join(p.value if isinstance(p, ast.Constant) else "0" for p in spec.values)


def _helper(node: ast.expr) -> bool:
    func = node.func if isinstance(node, ast.Call) else None
    name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""
    return name in HELPERS


def _rounds(node: ast.AST) -> bool:
    if isinstance(node, ast.Call):
        func = node.func
        if isinstance(func, ast.Name) and func.id == "round":
            return True
        if isinstance(func, ast.Name) and func.id == "format" and len(node.args) == 2:
            spec = node.args[1]
            return isinstance(spec, ast.Constant) and isinstance(spec.value, str) \
                and bool(ROUNDS.search(spec.value)) and not _helper(node.args[0])
        if isinstance(func, ast.Attribute) and func.attr == "format" and isinstance(func.value, ast.Constant) \
                and isinstance(func.value.value, str):
            return any(ROUNDS.search(s) for s in re.findall(r"\{[^{}]*:([^{}]*)\}", func.value.value))
    if isinstance(node, ast.FormattedValue) and node.format_spec is not None:
        return bool(ROUNDS.search(_spec_text(node.format_spec))) and not _helper(node.value)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod) and isinstance(node.left, ast.Constant) \
            and isinstance(node.left.value, str):
        return bool(re.search(r"%[-+ #0]*\d*\.\d+[eEfFgG]|%[-+ #0]*\d*[eEfFgG]", node.left.value))
    return False


def hits(path: Path, base: Path = BACKEND) -> list[str]:
    text = path.read_text(encoding="utf-8")
    place_file = path.relative_to(base).as_posix()
    found = []
    nodes = list(ast.walk(ast.parse(text)))
    joined = {id(v) for n in nodes if isinstance(n, ast.JoinedStr) for v in n.values}
    for node in nodes:
        if not _rounds(node):
            continue
        # A format spec is reported with the whole f-string it sits in, as the code reads.
        outer = next((n for n in nodes if isinstance(n, ast.JoinedStr) and id(node) in joined
                      and node in n.values), node)
        code = " ".join((ast.get_source_segment(text, outer) or ast.unparse(outer)).split())
        if (place_file, code) in ALLOWED:
            continue
        found.append(f"{place_file}:{node.lineno}: {code}: {USE}")
    return found


def scan(base: Path = BACKEND) -> list[str]:
    return [h for path in sorted((base / "app").rglob("*.py")) for h in hits(path, base)]


def test_every_shown_number_rounds_half_up():
    found = scan()
    assert found == [], "\n".join(found)


def test_every_allowed_exception_is_still_in_the_code():
    """An exception whose code is gone is removed with it, so the list never allows more than it names."""
    for file, code in ALLOWED:
        text = " ".join((BACKEND / file).read_text(encoding="utf-8").split())
        assert code in text, f"{file}: '{code}' is no longer there; remove its exception"


def test_the_guardian_still_flags_its_fixture():
    found = hits(FIXTURE)
    assert len(found) == 7, "the guardian no longer catches every form of the pattern it exists for:\n" + "\n".join(found)
