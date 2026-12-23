"""What the security audit found, held by tests: limits on one run, readable errors for unreadable input, the security
headers, export text that never runs as a formula, and the limit on wrong sign-in tries."""

import csv
import io

import pytest
from openpyxl import load_workbook

from app import auth
from app.engine import calc, layplan
from app.engine.calc import InputError
from app.main import security_headers

from .http_client import WORKED_LINE, call, ok, profile_id, worked_profile
from .xlsx_eval import _tokens
from .test_engine_layplan import EXACT, OVER, line, run

PASSWORD = "a-long-test-password"


@pytest.fixture(autouse=True)
def no_failed_sign_ins():
    auth.clear_failed_sign_ins()
    yield
    auth.clear_failed_sign_ins()


# ----- limits on one run ---------------------------------------------------------------------------------------------

def test_an_order_with_too_many_lines_stops_with_a_message():
    lines = [line(f"P{i}", 10, 0.5) for i in range(calc.MAX_LINES + 1)]
    with pytest.raises(InputError, match="at most 200 lines"):
        run(lines)


def test_a_quantity_past_the_limit_stops_with_a_message():
    with pytest.raises(InputError, match="Row 1: quantity is more than 1,000,000 pieces"):
        run([line("P1", calc.MAX_QUANTITY + 1, 0.5)])


def test_pieces_too_short_to_search_stop_with_a_message():
    with pytest.raises(InputError, match="Row 1: pieces this short"):
        run([line("P1", 1_000_000, 0.0001)])


def test_an_order_past_the_spread_limit_stops_with_a_message():
    known = {"item": "P1", "color": "Black", "fabric_type": "Body", "quantity": 1_000_000, "pieces_per_marker": 1,
             "marker_length_yd": 1.0, "perimeter_in": 40}
    with pytest.raises(InputError, match="more than 20,000 spreads"):
        run([known])


def test_a_group_search_that_reaches_its_work_limit_says_so(monkeypatch):
    lines = [line(f"P{i}", 37 + i, 0.5) for i in range(6)]
    full = run(lines, OVER)
    assert not [w for w in full["warnings"] if "work limit" in w]
    monkeypatch.setattr(layplan, "SEARCH_WORK_LIMIT", 1)
    stopped = run(lines, OVER)
    assert [w for w in stopped["warnings"] if "Body · Black: the lay plan search stopped at its work limit" in w]
    assert stopped["order"]["pieces_cut"] >= stopped["order"]["quantity"]


@pytest.mark.parametrize(("field", "value", "message"), [
    ("quantity", "many", "Row 1: quantity must be a number"),
    ("yd_per_piece", "long", "Row 1: yards per piece must be a number"),
    ("perimeter_in", [1], "Row 1: perimeter per piece must be a number"),
    ("drill_holes", "two", "Row 1: drill holes must be a number"),
    ("panels", 1.5, "Row 1: panels must be a whole number"),
    ("item", "x" * 121, "Row 1: item is longer than 120 characters"),
])
def test_an_unreadable_line_value_is_named(field, value, message):
    with pytest.raises(InputError, match=message):
        run([line("P1", 10, 0.5) | {field: value}], EXACT)


# ----- through the real server ---------------------------------------------------------------------------------------

def test_every_answer_carries_the_security_headers(server) -> None:
    for path in ("/", "/api/health"):
        _, headers, _ = call(server, "GET", path)
        assert "frame-ancestors 'none'" in headers["content-security-policy"]
        assert "script-src 'self'" in headers["content-security-policy"]
        assert headers["x-frame-options"] == "DENY"
        assert headers["x-content-type-options"] == "nosniff"
        assert headers["referrer-policy"] == "no-referrer"


def test_the_page_inline_script_is_allowed_by_its_hash_and_no_other(tmp_path) -> None:
    (tmp_path / "index.html").write_text("<html><head><script>document.title = 'x'</script>"
                                         '<script type="module" src="/assets/a.js"></script></head></html>')
    csp = security_headers(tmp_path)["Content-Security-Policy"]
    # sha256 of "document.title = 'x'", base64.
    assert "'sha256-" in csp and csp.count("'sha256-") == 1
    assert "'unsafe-inline'" not in csp.split("script-src")[1].split(";")[0]


@pytest.mark.parametrize("body", [
    {"profile_id": "not-a-number", "lines": [WORKED_LINE]},
    {"profile_id": [1], "lines": [WORKED_LINE]},
])
def test_an_unreadable_profile_id_finds_no_profile(server, body) -> None:
    code, _, data = call(server, "POST", "/api/runs", body)
    assert code == 404, data


@pytest.mark.parametrize(("extra", "detail"), [
    ({"lines": "one line"}, "lines is not readable"),
    ({"lines": ["one line"]}, "An order line is not readable"),
    ({"choices": [1]}, "choices is not readable"),
    ({"one_run": {"site": [1]}}, "one_run.site is not readable"),
])
def test_an_unreadable_run_body_is_refused_with_a_message(server, extra, detail) -> None:
    body = {"profile_id": profile_id(server), "lines": [WORKED_LINE]} | extra
    code, _, data = call(server, "POST", "/api/runs", body)
    assert code == 422, data
    assert data["detail"] == detail


@pytest.mark.parametrize("body", [
    {"settings": [1]},
    {"remove_fabric_types": [["Body"]]},
    {"add_fabric_types": ["Lining"]},
    {"add_fabric_types": [{"name": "L" * 81}]},
])
def test_an_unreadable_settings_body_is_refused(server, body) -> None:
    pid = profile_id(server)
    code, _, data = call(server, "PUT", f"/api/profiles/{pid}/settings", body)
    assert code == 422, data


def test_export_text_that_starts_like_a_formula_stays_text(server) -> None:
    pid = profile_id(server)
    pid = worked_profile(server, pid)
    lines = [WORKED_LINE | {"item": "=1+1", "color": "@Navy"},
             WORKED_LINE | {"item": 'x"&HYPERLINK("http://example.invalid")&"', "color": "Red"}]
    run_id = ok(server, "POST", "/api/runs", {"profile_id": pid, "name": "+order", "lines": lines}, status=201)["id"]

    _, _, raw = call(server, "GET", f"/api/runs/{run_id}/export/csv")
    cells = [c for row in csv.reader(io.StringIO(raw.decode())) for c in row]
    assert "'=1+1" in cells and "=1+1" not in cells
    assert "'@Navy · Worked" not in cells  # the group name starts with the fabric type, not the color

    _, _, raw = call(server, "GET", f"/api/runs/{run_id}/export/xlsx")
    book = load_workbook(io.BytesIO(raw))
    values = [c.value for sheet in book for row in sheet.iter_rows() for c in row]
    assert "'=1+1" in values
    # The only formulas are the report's own, on its named cells: typed text never becomes a formula, and inside a
    # formula it is a quoted string, its quotes doubled, so it cannot close the string and call a function.
    assert not [v for v in values if isinstance(v, str) and v in {"=1+1", "@Navy", "+order"}]
    assert not [v for v in values if isinstance(v, str) and v.startswith("@")]
    allowed = set(book.defined_names) | {"ROUND", "ROUNDUP", "MAX", "FIXED", "IF"}
    formulas = [v for v in values if isinstance(v, str) and v.startswith("=")]
    assert formulas
    for f in formulas:
        names = {text for kind, text in _tokens(f[1:]) if kind == "name"}
        assert names <= allowed, f"{sorted(names - allowed)} in {f[:120]}"
    assert 'x"&HYPERLINK("http://example.invalid")&"' in values  # kept as the text typed


def test_too_many_wrong_passwords_wait_even_with_the_right_one(server) -> None:
    ok(server, "POST", "/api/mode", {"mode": "team", "admin": {"username": "admin9", "password": PASSWORD}})
    for _ in range(auth.FAILED_LIMIT):
        code, _, _ = call(server, "POST", "/api/login", {"username": "admin9", "password": "wrong-password-here"})
        assert code == 401
    code, _, data = call(server, "POST", "/api/login", {"username": "admin9", "password": PASSWORD})
    assert code == 429, data
    code, _, data = call(server, "POST", "/api/login", {"username": "someone-else", "password": PASSWORD})
    assert code == 401, data
    auth.clear_failed_sign_ins()
    assert ok(server, "POST", "/api/login", {"username": "admin9", "password": PASSWORD})["token"]


def test_a_request_for_another_host_name_is_refused(server) -> None:
    import http.client

    host, port = server
    connection = http.client.HTTPConnection(host, port, timeout=10)
    try:
        connection.request("GET", "/api/health", headers={"Host": f"rebound.example:{port}"})
        assert connection.getresponse().status == 400
    finally:
        connection.close()
    assert ok(server, "GET", "/api/health") == {"status": "ok"}
