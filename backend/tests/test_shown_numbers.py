"""One rounding rule wherever a number is shown (Dec 23): half up on the number's decimal value, as the page's Intl and
the workbook round it, with its trailing zeros; parts shown beside a total add up to it. Nothing calculated changes."""

from __future__ import annotations

import csv
import io
from decimal import Decimal

import pytest

from app import exports, live, mathview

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
    hours = next(f for f in step["formulas"] if f["code"] == "hours")
    assert step["result"] == f'{hours["values"][-1]["text"]} h'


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
