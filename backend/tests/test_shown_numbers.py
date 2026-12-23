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


# The owner's Mac sweep (Dec 23): a large order's cost line read 1,312.41 + 691.17 = 2,003.59, each part rounded alone.
# This order's parts do the same (87.98 + 25.23 beside 113.20). Every place that shows them now adds up: the cost
# line in the PDF and the workbook, and the marker paper row of the cost table in the CSV, the appendix and the
# workbook. The figures themselves stay as calculated.
COST_LINE = [{"item": "Tee", "size": "M", "color": "Navy", "fabric_type": "Body", "quantity": 3692,
              "pieces_per_marker": 39, "marker_length_yd": 8.409, "perimeter_in": 60}]


def _three(text: str) -> tuple[Decimal, Decimal, Decimal]:
    import re
    labor, marker, total = (Decimal(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\.\d\d", text)[:3])
    return labor, marker, total


@pytest.mark.parametrize("lang", ["en", "es"])
def test_the_cost_line_adds_up_on_a_large_order(server, lang):
    run = ok(server, "POST", "/api/runs", {"profile_id": profile_id(server), "lines": COST_LINE, "name": "Cost"},
             status=201)
    cost = run["output"]["cost"]
    shown = [mathview.half_up(cost[k], 2) for k in ("labor", "marker", "total")]
    assert shown[0] + shown[1] != shown[2]  # the case: each part rounded alone misses the total
    view = ok(server, "GET", f"/api/runs/{run['id']}?lang={lang}")
    # The PDF's cost line.
    report = exports.pdf_report(view, lang, "us")
    part = next(p for p in exports.layout(view, lang)[1] if p.key == "cost")
    labor, marker, total = _three(live.text_of(part.lines[0]))
    assert labor + marker == total == shown[2]
    assert abs(labor - Decimal(str(cost["labor"]))) <= Decimal("0.01")
    assert abs(marker - Decimal(str(cost["marker"]))) <= Decimal("0.01")
    assert any(s.key == "cost" for s in report.sections)
    # The cost chart labels the marker paper the same way.
    split = next(v for v in part.visuals if isinstance(v, report_kit.Split))
    assert Decimal(split.parts[-1][2].replace(",", "")) == marker
    # The CSV's cost table: the marker paper row reads the line's part, beside the same total.
    rows = list(csv.reader(io.StringIO(ok(server, "GET", f"/api/runs/{run['id']}/export/csv?lang={lang}")
                                       .decode("utf-8"))))
    table = {r[0]: r[1] for r in rows if len(r) == 3}
    assert Decimal(table[exports.W[lang]["marker_paper"]]) == marker
    assert Decimal(table["Total"]) == total


def test_the_workbooks_cost_line_adds_up_on_a_large_order(server):
    from openpyxl import load_workbook

    from .xlsx_eval import Book
    run = ok(server, "POST", "/api/runs", {"profile_id": profile_id(server), "lines": COST_LINE, "name": "Cost"},
             status=201)
    book = Book(load_workbook(io.BytesIO(ok(server, "GET", f"/api/runs/{run['id']}/export/xlsx"))))
    sheet = book.wb[exports.W["en"]["cost"]]
    lines = [book.cell(sheet.title, c.coordinate) for row in sheet.iter_rows() for c in row
             if isinstance(c.value, str) and c.value.startswith("=") and "Labor" in c.value]
    assert lines, "the cost line is a formula"
    labor, marker, total = _three(lines[0])
    assert labor + marker == total == mathview.half_up(run["output"]["cost"]["total"], 2)
