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
