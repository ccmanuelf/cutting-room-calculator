"""Guardian: every value written into a workbook cell goes through exports._cell, the guard that keeps text that starts
like a formula ("=", "+", "-", "@") as text.

openpyxl writes a string that starts with "=" as a formula, so a fabric type typed as "=HYPERLINK(...)" became a live
formula in the XLSX tile "{fabric type} · {color}", which was written with ws.cell and no guard (the security audit
before the public demo, Dec 25). This keeps a bare ws.cell(row, col, text) from being written again anywhere in the
backend's workbook code (every file that imports openpyxl): put() and _put() already guard their values.
"""

from __future__ import annotations

import ast
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
FIXTURE = BACKEND / "tests" / "fixtures" / "workbook_text.py"
USE = "wrap the value in exports._cell(...), or write it with put()"
# Allowed exceptions, each with its reason, by file and the value's own code.
ALLOWED: dict[tuple[str, str], str] = {
    ("app/exports.py", "f"): "live.formula's own formula on the workbook's named cells, never typed text",
    ("app/exports.py", "i"): "the step's number, a whole number",
    ("app/exports.py", '"=" + mathview.excel(f.term, names) if formulas else f.value'):
        "the report's own formula on its named cells, or the figure itself",
    ("app/exports.py", '"=" + numbers_f'): "the report's own formula on its named cells",
    ("app/exports.py", 'mathview.as_text(parts_["values"])'): "written with data_type 's' on the next line: text, "
                                                               "never a formula",
}


def _guarded(value: ast.expr) -> bool:
    if isinstance(value, ast.Constant) and not isinstance(value.value, str):
        return True
    return isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id == "_cell"


def hits(path: Path, base: Path = BACKEND) -> list[str]:
    text = path.read_text(encoding="utf-8")
    place_file = path.relative_to(base).as_posix()
    found = []
    for node in ast.walk(ast.parse(text)):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "cell"):
            continue
        value = node.args[2] if len(node.args) >= 3 else next((k.value for k in node.keywords if k.arg == "value"),
                                                              None)
        if value is None or _guarded(value):
            continue
        code = " ".join((ast.get_source_segment(text, value) or ast.unparse(value)).split())
        if (place_file, code) in ALLOWED:
            continue
        found.append(f"{place_file}:{node.lineno}: {code}: {USE}")
    return found


def writes_workbooks(path: Path) -> bool:
    """A file that builds workbooks (imports openpyxl); the PDF's own .cell (fpdf) writes no workbook."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return any(isinstance(n, ast.Import) and any(a.name.split(".")[0] == "openpyxl" for a in n.names)
               or isinstance(n, ast.ImportFrom) and (n.module or "").split(".")[0] == "openpyxl"
               for n in ast.walk(tree))


def scan(base: Path = BACKEND) -> list[str]:
    return [h for path in sorted((base / "app").rglob("*.py")) if writes_workbooks(path) for h in hits(path, base)]


def test_the_scan_reads_the_files_that_write_workbooks():
    assert [p.name for p in sorted((BACKEND / "app").rglob("*.py")) if writes_workbooks(p)] == ["exports.py"]


def test_every_workbook_cell_value_goes_through_the_formula_guard():
    found = scan()
    assert found == [], "\n".join(found)


def test_every_allowed_exception_is_still_in_the_code():
    """An exception whose code is gone is removed with it, so the list never allows more than it names."""
    for file, code in ALLOWED:
        text = " ".join((BACKEND / file).read_text(encoding="utf-8").split())
        assert code in text, f"{file}: '{code}' is no longer there; remove its exception"


def test_the_guardian_still_flags_its_fixture():
    found = hits(FIXTURE)
    assert len(found) == 4, "the guardian no longer catches every form of the pattern it exists for:\n" + "\n".join(found)
