"""One rounding rule wherever a number is shown (Dec 23): half up on the number's decimal value, as the page's Intl and
the workbook round it, with its trailing zeros; parts shown beside a total add up to it. Nothing calculated changes."""

from __future__ import annotations

import csv
import io
from decimal import Decimal

import pytest

from app import exports, live, mathview, report_kit

from .http_client import ok, profile_id

ORDERS = [
    [{"item": "Shirt", "color": "Navy", "fabric_type": "Body", "quantity": q, "pieces_per_marker": s,
      "marker_length_yd": m, "perimeter_in": p}]
    for q, s, m, p in ((1378, 8, 8.749, 120), (433, 7, 6.25, 93.5), (2711, 13, 10.4, 41), (97, 3, 2.2, 150))
]


@pytest.mark.parametrize(("value", "places", "shown"), [(22.985, 2, "22.99"), (0.125, 2, "0.13"), (1.005, 2, "1.01"),
                                                        (1.0, 2, "1.00"), (2.5, 0, "3"), (1.4765625, 6, "1.476563")])
def test_the_csv_and_the_appendix_round_half_up_with_their_zeros(value, places, shown):
    plain = live.plain(live.X(value, None, places))
    assert str(plain) == shown
    assert plain == Decimal(shown)
    assert mathview.grouped(value, places) == shown


def test_a_heading_rounds_as_its_formula_does():
    assert mathview.grouped(1234.985, 2) == "1,234.99"


@pytest.mark.parametrize("lines", ORDERS)
def test_the_hours_heading_ends_on_the_formulas_value(server, lines):
    view = ok(server, "POST", "/api/preview", {"profile_id": profile_id(server), "lines": lines})
    step = next(s for s in view["math"] if s["key"] == "hours")
    last = step["formulas"][-1]
    assert last["code"] == "hours_shown" and step["result"] == f'{last["values"][-1]["text"]} h'
    # The answer, the PDF and the capacity table show the same value (one decimal).
    assert Decimal(last["values"][-1]["text"]) == mathview.half_up(view["output"]["capacity"]["cutting_hours"], 1)


@pytest.mark.parametrize("lines", ORDERS)
@pytest.mark.parametrize("support", [1, 2])
def test_the_crews_hours_add_up_in_the_capacity_table(server, lines, support):
    body = {"profile_id": profile_id(server), "lines": lines, "one_run": {"site": {"support_crew": support}},
            "name": "Parts"}
    run = ok(server, "POST", "/api/runs", body, status=201)
    rows = list(csv.reader(io.StringIO(ok(server, "GET", f"/api/runs/{run['id']}/export/csv").decode("utf-8"))))
    table = {r[0]: r[1] for r in rows if len(r) == 3}
    work = mathview.half_up(run["output"]["capacity"]["work_hours"], 2)
    assert Decimal(table["Cutting crew"]) + Decimal(table["Support crew"]) == work
    # The PDF chart labels the crews' bars the same way.
    layout = exports.pdf_report(run, "en", "us")
    hours = next(s for s in layout.sections if s.key == "hours")
    labels = hours.visuals[0].value_text
    assert Decimal(labels[0]) + Decimal(labels[1]) == work


# The second review (Dec 23) found the reports' settings table and the PDF's chart labels still rounded half to even
# on the float ("{v:g}", "{k:.1f}"), so a tie read lower than on the page. Each now rounds half up.
@pytest.mark.parametrize(("value", "text"), [(0.1234565, "0.123457"), (12.34565, "12.3457"), (8.5, "8.5"),
                                             (1000000, "1000000"), (0.0000125, "0.0000125")])
def test_a_setting_reads_half_up_in_the_reports(value, text):
    assert exports._value_text({"value": value, "unit": "count"}, exports.W["en"]) == text


@pytest.mark.parametrize(("value", "text"), [(2250, "2.3k"), (1250, "1.3k"), (2000, "2k"), (12.5, "12.5")])
def test_a_chart_axis_label_reads_half_up(value, text):
    assert report_kit._short(value) == text


# The owner's Mac sweep (Dec 23): a large order's cost line missed its total by a hundredth, each part rounded alone.
# This order's parts do the same (87.98 + 25.23 beside 113.20). The cost line, in the PDF and the workbook, now shows
# parts that add up (87.98 + 25.22). The cost table (CSV, appendix, workbook) and the cost chart show the activities
# and the marker paper, each rounded alone, as before (docs/SETTLED.md 49). The figures themselves stay as calculated.
COST_LINE = [{"item": "Tee", "size": "M", "color": "Navy", "fabric_type": "Body", "quantity": 3692,
              "pieces_per_marker": 39, "marker_length_yd": 8.409, "perimeter_in": 60}]


def _three(text: str) -> tuple[Decimal, Decimal, Decimal]:
    import re
    labor, marker, total = (Decimal(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\.\d\d", text)[:3])
    return labor, marker, total


def _alone(cost: dict) -> dict[str, Decimal]:
    """The cost table's rows as stated: each activity and the marker paper rounded alone."""
    return {**{k: mathview.half_up(v, 2) for k, v in cost["labor_by_activity"].items()},
            "marker": mathview.half_up(cost["marker"], 2)}


@pytest.mark.parametrize("lang", ["en", "es"])
def test_the_cost_line_adds_up_on_a_large_order(server, lang):
    run = ok(server, "POST", "/api/runs", {"profile_id": profile_id(server), "lines": COST_LINE, "name": "Cost"},
             status=201)
    cost = run["output"]["cost"]
    shown = [mathview.half_up(cost[k], 2) for k in ("labor", "marker", "total")]
    assert shown[0] + shown[1] != shown[2]  # the case: each part rounded alone misses the total
    view = ok(server, "GET", f"/api/runs/{run['id']}?lang={lang}")
    w = exports.W[lang]
    # The PDF's cost line adds up.
    part = next(p for p in exports.layout(view, lang)[1] if p.key == "cost")
    labor, marker, total = _three(live.text_of(part.lines[0]))
    assert labor + marker == total == shown[2]
    assert (labor, marker) == (Decimal("87.98"), Decimal("25.22"))
    # The cost chart's slices are the activities and the marker paper, each rounded alone.
    split = next(v for v in part.visuals if isinstance(v, report_kit.Split))
    alone = _alone(cost)
    assert {lab: Decimal(text.replace(",", "")) for lab, _, text, _ in split.parts} == \
        {(w["marker_paper"] if k == "marker" else w[k]): v for k, v in alone.items()
         if k == "marker" or cost["labor_by_activity"][k] > 0}
    # The CSV's cost table: every row rounded alone (the marker paper 25.23), beside the total as shown.
    rows = list(csv.reader(io.StringIO(ok(server, "GET", f"/api/runs/{run['id']}/export/csv?lang={lang}")
                                       .decode("utf-8"))))
    table = {r[0]: r[1] for r in rows if len(r) == 3}
    for k, v in alone.items():
        assert Decimal(table[w["marker_paper"] if k == "marker" else w[k]]) == v, k
    assert Decimal(table[w["marker_paper"]]) == Decimal("25.23")
    assert Decimal(table["Total"]) == total


def test_the_workbooks_cost_line_adds_up_on_a_large_order(server):
    from openpyxl import load_workbook

    from .xlsx_eval import Book
    run = ok(server, "POST", "/api/runs", {"profile_id": profile_id(server), "lines": COST_LINE, "name": "Cost"},
             status=201)
    cost = run["output"]["cost"]
    book = Book(load_workbook(io.BytesIO(ok(server, "GET", f"/api/runs/{run['id']}/export/xlsx"))))
    w = exports.W["en"]
    sheet = book.wb[w["cost"]]
    lines = [book.cell(sheet.title, c.coordinate) for row in sheet.iter_rows() for c in row
             if isinstance(c.value, str) and c.value.startswith("=") and "Labor" in c.value]
    assert lines, "the cost line is a formula"
    labor, marker, total = _three(lines[0])
    assert labor + marker == total == mathview.half_up(cost["total"], 2)
    # The cost table's cells, evaluated: each row's value as calculated, shown to two places, so each reads rounded
    # alone (the marker paper 25.23 beside the line's 25.22).
    table = book.wb[f"{w['t_cost']} (table)"]
    cells = {table[f"A{r}"].value: table[f"B{r}"] for r in range(2, table.max_row + 1)}
    for k, shown in _alone(cost).items():
        cell = cells[w["marker_paper"] if k == "marker" else w[k]]
        value = book.cell(table.title, cell.coordinate)
        exact = cost["marker"] if k == "marker" else cost["labor_by_activity"][k]
        assert abs(value - exact) < 1e-9 and cell.number_format == "#,##0.00", k
        assert mathview.half_up(value, 2) == shown, k
    assert mathview.half_up(book.cell(table.title, cells[w["marker_paper"]].coordinate), 2) == Decimal("25.23")
    assert book.cell(table.title, cells["Total"].coordinate) == pytest.approx(cost["total"])
