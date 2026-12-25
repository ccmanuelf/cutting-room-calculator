"""What the security audit before the public demo found (Dec 25, the owner: "Audit first"), held by tests through the
real server, for every mode: a cap on every request body, order lines kept as plain values, the saved list cut to its
newest runs and its own columns, and workbook text that never runs as a formula. The demo's own limits are in
test_demo.py."""

import http.client
import io
import json

import pytest
from openpyxl import load_workbook

from app.limits import BODY_LIMIT

from .http_client import WORKED_LINE, call, ok, profile_id, worked_profile


def _raw(server, method: str, path: str, payload: bytes, headers: dict) -> tuple[int, dict]:
    connection = http.client.HTTPConnection(*server, timeout=30)
    try:
        connection.putrequest(method, path)
        for name, value in headers.items():
            connection.putheader(name, value)
        connection.endheaders()
        if headers.get("Transfer-Encoding") == "chunked":
            for start in range(0, len(payload), 64 * 1024):
                piece = payload[start:start + 64 * 1024]
                connection.send(f"{len(piece):x}\r\n".encode() + piece + b"\r\n")
            connection.send(b"0\r\n\r\n")
        else:
            connection.send(payload)
        response = connection.getresponse()
        return response.status, json.loads(response.read() or b"null")
    finally:
        connection.close()


def _largest_order(pid: int) -> dict:
    """The largest order the engine takes, as a browser sends it (UTF-8): 200 lines, every text at its limit, in
    accented Spanish."""
    def text(n: int, i: int) -> str:
        return (f"{i:03d}" + "ñ" * n)[:n]
    lines = [{"item": text(120, i), "size": text(120, i), "color": "Ñ" * 120, "fabric_type": "Ñ" * 120,
              "marker": text(40, i), "quantity": 1000, "pieces_per_marker": 10, "marker_length_yd": 9.568022747156606,
              "perimeter_in": 47.24409448818898, "drill_holes": 2, "panels": 3, "new_marker": True,
              "allow_grouping": True, "overproduction_pct": 2.5, "line_no": i + 1} for i in range(200)]
    return {"profile_id": pid, "name": "ñ" * 120, "product": "ñ" * 120, "description": "ñ" * 240, "lines": lines}


def test_a_body_past_the_cap_is_refused_even_sent_in_chunks_and_the_largest_order_fits(server) -> None:
    big = b'{"lines": "' + b"x" * BODY_LIMIT + b'"}'
    spanish = "La solicitud es más grande de lo que acepta la calculadora (512 KB); envíe una orden más pequeña"
    for headers in ({"Content-Type": "application/json", "Content-Length": str(len(big))},
                    {"Content-Type": "application/json", "Transfer-Encoding": "chunked"}):
        code, data = _raw(server, "POST", "/api/preview", big, headers | {"Accept-Language": "es"})
        assert (code, data["detail"]) == (413, spanish), headers
    code, data = _raw(server, "POST", "/api/runs?lang=en", big, {"Content-Type": "application/json",
                                                                  "Transfer-Encoding": "chunked"})
    assert (code, data["detail"]) == (413, "The request is larger than the calculator takes (512 KB); send a smaller "
                                           "order")
    largest = json.dumps(_largest_order(profile_id(server)), ensure_ascii=False).encode()
    assert len(largest) > 256 * 1024  # what a 256 KB cap would have refused
    code, data = _raw(server, "POST", "/api/preview", largest, {"Content-Type": "application/json",
                                                                 "Transfer-Encoding": "chunked"})
    assert code == 200, data
    assert data["output"]["order"]["quantity"] == 200_000


@pytest.mark.parametrize(("change", "detail"), [
    ({"new_marker": "yes"}, "New marker and grouping on an order line are on or off (true or false)"),
    ({"allow_grouping": 1}, "New marker and grouping on an order line are on or off (true or false)"),
    ({"new_marker": None}, "New marker and grouping on an order line are on or off (true or false)"),
    ({"item": {"name": "Tee"}}, "An order line is not readable"),
    ({"size": 32}, "An order line is not readable"),
    ({"drill_holes": [0] * 1000}, "An order line is not readable"),
    ({"panels": True}, "An order line is not readable"),
    ({"quantity": " " * 1000 + "4800"}, "An order line is not readable"),
])
def test_an_order_line_holds_only_plain_values_of_its_kind(server, change, detail) -> None:
    body = {"profile_id": profile_id(server), "lines": [WORKED_LINE | change]}
    code, _, data = call(server, "POST", "/api/runs", body)
    assert (code, data["detail"]) == (422, detail)


def test_a_saved_run_keeps_its_lines_normalized_and_its_name_cut_to_the_results_column(server) -> None:
    pid = profile_id(server)
    lines = [WORKED_LINE | {"marker": "  M-1  ", "new_marker": True}]
    saved = ok(server, "POST", "/api/runs", {"profile_id": pid, "name": "N" * 300, "lines": lines}, status=201)
    assert saved["inputs"]["lines"] == [WORKED_LINE | {"marker": "M-1", "new_marker": True}]
    assert saved["inputs"]["name"] == "N" * 120 == saved["name"]
    plain_run = ok(server, "POST", "/api/runs", {"profile_id": pid, "name": "Plain", "lines": [WORKED_LINE]},
                   status=201)
    assert plain_run["inputs"]["lines"] == [WORKED_LINE]  # what the page sends is kept as sent
    assert ok(server, "GET", "/api/last-inputs")["lines"] == [WORKED_LINE]


def test_the_saved_list_shows_every_run_with_only_its_own_columns(server) -> None:
    # Without the demo nothing is cut from the list (only the demo lists a visitor's newest 50, test_demo.py).
    pid = profile_id(server)
    ids = [ok(server, "POST", "/api/runs", {"profile_id": pid, "name": f"List {n}", "lines": [WORKED_LINE]},
              status=201)["id"] for n in range(52)]
    listed = ok(server, "GET", "/api/runs")
    assert set(ids) <= {r["id"] for r in listed}
    assert [r["id"] for r in listed] == sorted({r["id"] for r in listed}, reverse=True)
    newest = ok(server, "GET", f"/api/runs/{ids[-1]}")
    assert listed[0] == {"id": ids[-1], "name": "List 51", "created_at": newest["created_at"], "created_by": "solo",
                         "profile": "Site A", "quantity": 4800, "pieces_cut": newest["output"]["order"]["pieces_cut"]}
    assert ok(server, "GET", f"/api/runs/{ids[0]}")["id"] == ids[0]  # an older run still opens by its number


def test_xlsx_text_that_starts_like_a_formula_stays_text_in_every_cell(server) -> None:
    pid = worked_profile(server, profile_id(server))
    lines = [WORKED_LINE | {"fabric_type": "=1+2", "color": "Navy", "item": "-Tee"}]
    run_id = ok(server, "POST", "/api/runs", {"profile_id": pid, "lines": lines}, status=201)["id"]
    _, _, raw = call(server, "GET", f"/api/runs/{run_id}/export/xlsx")
    book = load_workbook(io.BytesIO(raw))
    cells = [c for sheet in book for row in sheet.iter_rows() for c in row if isinstance(c.value, str)]
    assert "'=1+2 · Navy" in [c.value for c in cells]  # the group's tile, its fabric type first
    typed = [c for c in cells if c.data_type == "f" and ("1+2" in c.value or "Tee" in c.value)]
    assert not typed, [(c.parent.title, c.coordinate, c.value) for c in typed]
