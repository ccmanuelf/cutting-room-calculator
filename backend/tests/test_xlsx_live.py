"""The workbook follows its Inputs sheet everywhere. The thread calculator's hands-on test (Dec 19) found parts of its
workbook typed in as values: chart data, full tables, detail columns and the lines under the answers kept this run's
numbers when an input changed. Here every figure is a formula, and two tests hold it to that:

1. As written, each formula shows exactly what the report shows: the workbook with formulas, worked out, equals the
   same workbook written as values.
2. Changed on the Inputs sheet, an input moves every sheet to what a run with that input shows: the workbook with one
   input changed, worked out, equals the workbook of that run, cell by cell.
"""
import io
from copy import deepcopy

import pytest
from openpyxl import load_workbook

from app import exports
from tests.test_mathview import ADMIN, CASES, db, view_for  # noqa: F401  (db is a fixture)
from tests.xlsx_eval import Book, shown

pytestmark = pytest.mark.filterwarnings("ignore::UserWarning")


def books(view, lang="en", units="us"):
    live = Book(load_workbook(io.BytesIO(exports.to_xlsx(view, lang, units))))
    plain = load_workbook(io.BytesIO(exports.to_xlsx(view, lang, units, formulas=False)))
    return live, plain


def same(a, b) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return abs(a - b) <= 1e-9 * max(1.0, abs(b))
    return a == b


# What may differ between the changed workbook and the run's: the line naming when and how the run was made, the
# flags and warnings (what the run found, said so on the Inputs sheet), and the columns that mark where a setting
# came from ("this run only" in the run made with the change).
SKIP_SHEETS = {"Flags and warnings"}


def skipped(sheet, coord: str) -> bool:
    if sheet.title in SKIP_SHEETS or (sheet.title == "Summary" and coord == "A3"):
        return True
    col = "".join(ch for ch in coord if ch.isalpha())
    if sheet.title == "Settings this run used":
        return col in ("D", "E")
    if sheet.title == "Inputs":
        return col == "F"
    return col == "E" and sheet.title in ("Cutting hours and capacity", "Lay plan and marker list",
                                          "Fabric and rolls", "People and crew hours", "Cost")


@pytest.mark.parametrize("units", ["us", "metric"])
@pytest.mark.parametrize("case", list(CASES))
def test_each_formula_shows_what_the_report_shows(db, case, units):
    view = view_for(db, case)
    live, plain = books(view, "en", units)
    checked = 0
    for sheet in plain.worksheets:
        got = shown(live, live.wb[sheet.title])
        for row in sheet.iter_rows():
            for c in row:
                if c.value is None:
                    continue
                assert same(got[c.coordinate], c.value), f"{case}: {sheet.title}!{c.coordinate} shows " \
                                                         f"{got[c.coordinate]!r}, the report {c.value!r}"
                checked += 1
    assert checked > 200


def test_the_spanish_workbook_works_out_too(db):
    view = view_for(db, "two markers, two colors")
    live, plain = books(view, "es", "metric")
    for sheet in plain.worksheets:
        got = shown(live, live.wb[sheet.title])
        for row in sheet.iter_rows():
            for c in row:
                if c.value is not None:
                    assert same(got[c.coordinate], c.value), f"{sheet.title}!{c.coordinate}"


def changed_view(db, case, change):
    """The run with one input changed, as the page would send it: a setting for this run only, or an order line."""
    lines, choices, one_run = deepcopy(CASES[case])
    kind, key, value = change
    if kind == "site":
        one_run.setdefault("site", {})[key] = value
    elif kind == "fabric":
        one_run.setdefault("fabric_types", {}).setdefault("Body", {})[key] = value
    else:
        lines[0][key] = value
    CASES["_changed"] = (lines, choices, one_run)
    try:
        return view_for(db, "_changed")
    finally:
        del CASES["_changed"]


# (case, the change the run gets, the Inputs cell and the value it takes there)
CHANGES = [
    ("the worked example", ("site", "shift_hours", 10), "shift", 10),
    ("the worked example", ("site", "crew", 3), "crew", 3),
    ("the worked example", ("site", "support_crew", 2), "support", 2),
    ("the worked example", ("site", "support_crew", 0), "support", 0),
    ("no support crew", ("site", "support_crew", 1), "support", 1),
    ("support crew sets the pace", ("site", "support_crew", 2), "support", 2),
    ("the worked example", ("site", "efficiency_pct", 90), "eff", 0.9),
    ("the worked example", ("site", "rate_cutting", 15), "rate_cut", 15),
    ("the worked example", ("site", "spread_fixed_min", 0.5), "a", 0.5),
    ("the worked example", ("line", "quantity", 5000), "quantity_1", 5000),
    ("the worked example", ("line", "perimeter_in", 80), "perimeter_1", 80),
    ("two markers, two colors", ("fabric", "roll_length_yd", 100), "roll_len_body", 100),
    ("two markers, two colors", ("line", "marker_length_yd", 5.5), "marker_len_m1", 5.5),
    ("a mixed marker", ("site", "cut_min_per_in", 0.05), "cut_min", 0.05),
    ("past the horizon", ("site", "shift_hours", 9), "shift", 9),
    ("estimate mode, per piece tickets", ("site", "plotter_min_per_yd", 3), "plot_min", 3),
]


@pytest.mark.parametrize("units", ["us", "metric"])
@pytest.mark.parametrize("case, change, name, value", CHANGES, ids=[f"{c[0]}: {c[2]}" for c in CHANGES])
def test_a_changed_input_moves_every_sheet(db, case, change, name, value, units):
    live, _ = books(view_for(db, case), "en", units)
    live.set(name, value)
    _, after = books(changed_view(db, case, change), "en", units)
    moved = 0
    for sheet in after.worksheets:
        got = shown(live, live.wb[sheet.title])
        for row in sheet.iter_rows():
            for c in row:
                if c.value is None or skipped(sheet, c.coordinate):
                    continue
                assert c.coordinate in got, f"{sheet.title}!{c.coordinate} is missing"
                assert same(got[c.coordinate], c.value), \
                    f"{case}, {name} = {value}: {sheet.title}!{c.coordinate} shows {got[c.coordinate]!r}, " \
                    f"the run {c.value!r}"
                moved += 1
    assert moved > 200


def test_no_number_is_stored_as_text(db):
    """Review finding from the thread calculator: numbers written as text ("5", "1,540.8") do not add up."""
    view = view_for(db, "two markers, two colors")
    _, plain = books(view)
    names = ("Capacity", "Fabric and rolls (table)", "Marker request list", "Spreads", "Order lines", "Minutes",
             "Cost (table)")
    assert set(names) <= set(plain.sheetnames)
    for name in names:
        for row in plain[name].iter_rows(min_row=2):
            for c in row:
                if isinstance(c.value, str):
                    assert not c.value.replace(",", "").replace(".", "").strip().isdigit(), f"{name}!{c.coordinate}"
