"""The public demo (CRC_DEMO=1), through the real server: every browser its own anonymous visitor, no shared setting
or site profile written, nobody able to lock the app, and the same figures as the app without the demo."""

from __future__ import annotations

import http.client
import io
import json
import os
from collections.abc import Iterator
from pathlib import Path

import openpyxl
import pytest
from fastapi import HTTPException
from sqlalchemy import func, select

from app import limits, service
from app.auth import Who
from app.main import VISITOR_COOKIE, create_app
from app.store import DemoRun, LastInputs, Profile, Result, make_sessionmaker, set_mode

from .http_client import WORKED_LINE, call, ok, profile_id
from .live_server import serving
from .pdftext import pdf_text

DEMO_HOST = "crc-demo.example"


def app_with_hosts(site: Path, name: str, demo: bool, hosts: str):
    before = os.environ.get("CRC_ALLOWED_HOSTS")
    os.environ["CRC_ALLOWED_HOSTS"] = hosts
    try:
        return create_app(site, db_path=site.parent / name, demo=demo)
    finally:
        if before is None:
            os.environ.pop("CRC_ALLOWED_HOSTS")
        else:
            os.environ["CRC_ALLOWED_HOSTS"] = before


@pytest.fixture(scope="module")
def demo(site: Path) -> Iterator[tuple[str, int]]:
    """The app with the demo switch on, its own store, and two outside host names allowed."""
    with serving(app_with_hosts(site, "demo.sqlite", True, f" {DEMO_HOST} , other.example")) as address:
        yield address


class Browser:
    """One browser: it keeps the visitor cookie the server gives it, as a browser does."""

    def __init__(self, server: tuple[str, int], host: str | None = None, https: bool = False,
                 forwarded_for: str | None = None) -> None:
        self.server, self.host, self.https, self.cookie, self.set_cookie = server, host, https, "", ""
        self.forwarded_for, self.headers = forwarded_for, {}

    def call(self, method: str, path: str, body=None, language: str | None = None):
        connection = http.client.HTTPConnection(*self.server, timeout=30)
        headers = {"Accept-Language": language} if language else {}
        if self.forwarded_for:  # what the host's proxy sends: the client's own address last
            headers["X-Forwarded-For"] = self.forwarded_for
        if self.https:  # what Render's proxy sends; uvicorn trusts it from 127.0.0.1 by default
            headers["X-Forwarded-Proto"] = "https"
        if self.host:
            headers["Host"] = self.host
        if self.cookie:
            headers["Cookie"] = self.cookie
        payload = None
        if body is not None:
            payload = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        try:
            connection.request(method, path, body=payload, headers=headers)
            response = connection.getresponse()
            raw = response.read()
            self.headers = {k.lower(): v for k, v in response.getheaders()}
            given = response.getheader("set-cookie")
            if given:
                self.set_cookie = given
                self.cookie = given.split(";", 1)[0]
            kind = response.getheader("content-type", "")
            return response.status, json.loads(raw) if kind.startswith("application/json") and raw else raw
        finally:
            connection.close()

    def ok(self, method: str, path: str, body=None, status: int = 200):
        code, data = self.call(method, path, body)
        assert code == status, (code, data)
        return data


def _pid(browser: Browser) -> int:
    return next(p["id"] for p in browser.ok("GET", "/api/profiles") if p["name"] == "Site A")


def test_each_browser_is_its_own_visitor(demo) -> None:
    a, b = Browser(demo), Browser(demo)
    a.ok("GET", "/api/session")
    b.ok("GET", "/api/session")
    assert a.cookie.startswith(f"{VISITOR_COOKIE}=") and b.cookie.startswith(f"{VISITOR_COOKIE}=")
    assert a.cookie != b.cookie
    # HttpOnly, SameSite=Lax and Secure, even on the plain-http test server: the demo is served on https only, so
    # the cookie never rests on a proxy's X-Forwarded-Proto.
    flags = a.set_cookie.lower()
    assert "httponly" in flags and "samesite=lax" in flags and "secure" in flags
    # A new visitor opens on the sample: no last inputs, no saved results.
    assert b.ok("GET", "/api/last-inputs") == {}
    assert b.ok("GET", "/api/runs") == []

    body = {"profile_id": _pid(a), "name": "Visitor A order", "lines": [WORKED_LINE]}
    mine = a.ok("POST", "/api/runs", body, status=201)
    assert [r["id"] for r in a.ok("GET", "/api/runs")] == [mine["id"]]
    assert a.ok("GET", "/api/last-inputs")["lines"][0]["quantity"] == 4800
    assert a.ok("GET", f"/api/runs/{mine['id']}")["name"] == "Visitor A order"
    a_csv = a.call("GET", f"/api/runs/{mine['id']}/export/csv")
    assert a_csv[0] == 200

    # B sees none of it: its list lacks A's run, A's id reads as missing, its exports too, and its last inputs are empty.
    assert mine["id"] not in [r["id"] for r in b.ok("GET", "/api/runs")]
    assert b.call("GET", f"/api/runs/{mine['id']}")[0] == 404
    for kind in ("csv", "xlsx", "pdf", "json"):
        assert b.call("GET", f"/api/runs/{mine['id']}/export/{kind}")[0] == 404
    assert b.ok("GET", "/api/last-inputs") == {}

    # B's own run is B's alone; A still sees only its own.
    theirs = b.ok("POST", "/api/runs", dict(body, name="Visitor B order"), status=201)
    assert [r["id"] for r in b.ok("GET", "/api/runs")] == [theirs["id"]]
    assert [r["id"] for r in a.ok("GET", "/api/runs")] == [mine["id"]]
    assert a.call("GET", f"/api/runs/{theirs['id']}")[0] == 404


def test_a_made_up_cookie_gets_a_fresh_visitor_id(demo) -> None:
    browser = Browser(demo)
    browser.cookie = f"{VISITOR_COOKIE}=short"
    browser.ok("GET", "/api/session")
    assert browser.cookie != f"{VISITOR_COOKIE}=short"
    assert len(browser.cookie.split("=", 1)[1]) == 32


def test_the_visitor_id_shows_nowhere(demo) -> None:
    browser = Browser(demo)
    me = browser.ok("GET", "/api/session")
    visitor = browser.cookie.split("=", 1)[1]
    run = browser.ok("POST", "/api/runs", {"profile_id": _pid(browser), "lines": [WORKED_LINE]}, status=201)
    shown = [json.dumps(me), json.dumps(run), json.dumps(browser.ok("GET", "/api/runs"))]
    for kind in ("csv", "json", "xlsx", "pdf"):
        code, data = browser.call("GET", f"/api/runs/{run['id']}/export/{kind}")
        assert code == 200
        shown.append(json.dumps(data) if kind == "json" else data.decode() if kind == "csv" else
                     pdf_text(data) if kind == "pdf" else _cells(data))
    assert not [text for text in shown if visitor in text]
    assert run["created_by"] == "app:demo"


def test_the_session_says_demo_and_poweruser(demo) -> None:
    me = Browser(demo).ok("GET", "/api/session")
    assert me["demo"] is True
    assert (me["mode"], me["signed_in"], me["role"], me["configurator"], me["can_run"]) == \
        ("solo", True, "PowerUser", True, True)


def test_shared_state_is_read_only(demo) -> None:
    browser = Browser(demo)
    pid = _pid(browser)
    view = browser.ok("GET", f"/api/profiles/{pid}/settings")
    # Every setting a PowerUser sees, costs included, and none of them saved from here.
    assert view["editable"] is False
    assert any(e.get("cost") for e in view["settings"].values())
    code, data = browser.call("PUT", f"/api/profiles/{pid}/settings", {"settings": {"hours_per_week": 40}})
    assert (code, data["detail"]) == (403, "The public demo keeps no shared changes: change values for your own run only")
    code, data = browser.call("PUT", f"/api/profiles/{pid}/settings", {"settings": {"hours_per_week": 40}},
                              language="es")
    assert (code, data["detail"]) == (403, "La demostración pública no guarda cambios compartidos: cambie los valores "
                                           "solo para su propio cálculo")
    assert browser.call("POST", "/api/profiles", {"name": "Visitor site", "copy_from": pid})[0] == 403
    assert [p["name"] for p in browser.ok("GET", "/api/profiles")] == ["Site A", "Site B"]
    assert browser.ok("GET", f"/api/profiles/{pid}/settings")["version"] == view["version"]


@pytest.mark.parametrize(("method", "path", "body"), [
    ("POST", "/api/mode", {"mode": "team", "admin": {"username": "taker", "password": "a long password"}}),
    ("POST", "/api/mode", {"mode": "solo"}),
    ("POST", "/api/login", {"username": "taker", "password": "a long password"}),
    ("GET", "/api/users", None),
    ("POST", "/api/users", {"username": "taker", "password": "a long password", "role": "Admin"}),
    ("PATCH", "/api/users/1", {"role": "Admin"}),
])
def test_nobody_can_lock_the_demo(demo, method, path, body) -> None:
    browser = Browser(demo)
    code, data = browser.call(method, path, body)
    assert (code, data["detail"]) == (403, "The public demo has no sign-in, accounts or team mode")
    code, data = browser.call(method, path, body, language="es")
    assert (code, data["detail"]) == (403, "La demostración pública no tiene inicio de sesión, cuentas ni modo equipo")
    assert browser.ok("GET", "/api/session")["mode"] == "solo"


def test_the_demo_stays_solo_whatever_mode_the_store_holds(site: Path) -> None:
    """A store left in team mode (by the app without the demo) still opens as the demo's solo, with no sign-in."""
    path = site.parent / "team-then-demo.sqlite"
    with make_sessionmaker(path)() as db:
        set_mode(db, "team")
        db.commit()
    with serving(create_app(site, db_path=path, demo=True)) as address:
        browser = Browser(address)
        me = browser.ok("GET", "/api/session")
        assert (me["mode"], me["signed_in"], me["role"]) == ("solo", True, "PowerUser")
        browser.ok("GET", "/api/profiles")
    with serving(create_app(site, db_path=path, demo=False)) as address:
        assert Browser(address).ok("GET", "/api/session")["mode"] == "team"
        assert Browser(address).call("GET", "/api/profiles")[0] == 401


def test_the_cookie_is_secure_behind_https(demo) -> None:
    browser = Browser(demo, https=True)
    browser.ok("GET", "/api/health")
    flags = browser.set_cookie.lower()
    assert "secure" in flags and "httponly" in flags and "samesite=lax" in flags


def test_the_demo_answers_its_host_names_and_refuses_others(demo) -> None:
    assert Browser(demo, DEMO_HOST).call("GET", "/api/health")[0] == 200
    assert Browser(demo, "other.example").call("GET", "/api/health")[0] == 200
    assert Browser(demo, "localhost").call("GET", "/api/health")[0] == 200
    assert Browser(demo, "rebound.example").call("GET", "/api/health")[0] == 400


def test_without_the_demo_the_host_variable_is_not_read(site: Path) -> None:
    with serving(app_with_hosts(site, "no-demo.sqlite", False, DEMO_HOST)) as address:
        assert Browser(address, DEMO_HOST).call("GET", "/api/health")[0] == 400
        browser = Browser(address)
        assert browser.ok("GET", "/api/session")["demo"] is False
        assert browser.set_cookie == ""


def test_the_demo_switch_reads_crc_demo(site: Path, monkeypatch) -> None:
    monkeypatch.setenv("CRC_DEMO", "1")
    assert create_app(site, db_path=site.parent / "env-demo.sqlite").state.demo is True
    monkeypatch.setenv("CRC_DEMO", "0")
    assert create_app(site, db_path=site.parent / "env-demo.sqlite").state.demo is False
    monkeypatch.delenv("CRC_DEMO")
    assert create_app(site, db_path=site.parent / "env-demo.sqlite").state.demo is False


def _cells(data: bytes) -> str:
    book = openpyxl.load_workbook(io.BytesIO(data))
    return "\n".join(str(c.value) for sheet in book for row in sheet.iter_rows() for c in row if c.value is not None)


def _plan(output: dict) -> dict:
    """A run's figures without the note on the joint ply-height search, which the demo leaves out (the owner's pick,
    Dec 25: the demo plans quick only); the demo's own state is checked where these are used."""
    return {k: v for k, v in output.items() if k != "plan_search"}


def _figures(view: dict) -> dict:
    return {k: (_plan(v) if k == "output" else v) for k, v in view.items() if k not in ("id", "created_at", "created_by")}


def test_a_one_run_change_gives_the_figures_the_app_gives_without_the_demo(demo, server) -> None:
    one_run = {"site": {"hours_per_week": 40, "max_plies": 40}}
    browser = Browser(demo)
    body = {"profile_id": _pid(browser), "name": "One-run check", "lines": [WORKED_LINE], "one_run": one_run}
    on = browser.ok("POST", "/api/runs?lang=es&units=metric", body, status=201)
    off = ok(server, "POST", "/api/runs?lang=es&units=metric", dict(body, profile_id=profile_id(server)), status=201)
    assert {(c["scope"], c["name"]) for c in on["one_run_changes"]} == {("site", "hours_per_week"), ("site", "max_plies")}
    assert _figures(on) == _figures(off)
    on_preview = browser.ok("POST", "/api/preview", body)["output"]
    off_preview = ok(server, "POST", "/api/preview", dict(body, profile_id=profile_id(server)))["output"]
    assert _plan(on_preview) == _plan(off_preview)
    assert (on_preview["plan_search"]["state"], off_preview["plan_search"]["state"]) == ("demo", "done")
    # The CSV export carries the same figures, and the report says where the run was made: the public demo, not
    # this computer, in both languages.
    on_csv = browser.call("GET", f"/api/runs/{on['id']}/export/csv?lang=en")[1]
    assert on_csv == call(server, "GET", f"/api/runs/{off['id']}/export/csv?lang=en")[2]
    for lang, demo_words, solo_words in (("en", "run on the public demo", "run on this computer"),
                                         ("es", "calculado en la demostración pública", "calculado en esta computadora")):
        on_pdf = pdf_text(browser.call("GET", f"/api/runs/{on['id']}/export/pdf?lang={lang}")[1])
        off_pdf = pdf_text(call(server, "GET", f"/api/runs/{off['id']}/export/pdf?lang={lang}")[2])
        assert demo_words in on_pdf and solo_words not in on_pdf
        assert solo_words in off_pdf and demo_words not in off_pdf
        on_xlsx = _cells(browser.call("GET", f"/api/runs/{on['id']}/export/xlsx?lang={lang}")[1])
        assert demo_words in on_xlsx and solo_words not in on_xlsx


def test_the_shared_server_is_never_the_demo(server) -> None:
    """conftest.server pins the demo off, and the shell's CRC_DEMO is cleared for the run (conftest)."""
    assert "CRC_DEMO" not in os.environ
    assert ok(server, "GET", "/api/session")["demo"] is False


# ----- the demo's limits (the security audit before the deploy, Dec 25: "Audit first") ------------------------------

def test_every_demo_answer_carries_hsts_and_the_app_without_the_demo_none(demo, server) -> None:
    browser = Browser(demo)
    for path in ("/", "/api/health", "/api/runs"):
        browser.call("GET", path)
        assert browser.headers.get("strict-transport-security") == "max-age=31536000", path
    assert Browser(demo, "rebound.example").call("GET", "/api/health")[0] == 400  # a refused host name too
    refused = Browser(demo, "rebound.example")
    refused.call("GET", "/api/health")
    assert refused.headers.get("strict-transport-security") == "max-age=31536000"
    _, headers, _ = call(server, "GET", "/api/health")
    assert "strict-transport-security" not in {k.lower() for k in headers}


def test_a_client_past_sixty_runs_a_minute_hears_why_in_its_language(demo) -> None:
    # The client is the last X-Forwarded-For address, the one the host's proxy adds; an earlier one is the client's
    # own word and changes nothing.
    first = Browser(demo, forwarded_for="198.51.100.7")
    for _ in range(limits.RATE_LIMIT):
        assert first.call("GET", "/api/runs")[0] == 200
    code, data = first.call("GET", "/api/runs", language="es")
    assert code == 429, data
    assert data["detail"] == "Demasiadas solicitudes desde esta dirección; espere un minuto y vuelva a intentarlo"
    assert first.headers.get("retry-after") == "60"
    spoofed = Browser(demo, forwarded_for="203.0.113.1, 198.51.100.7")
    code, data = spoofed.call("POST", "/api/runs", {"profile_id": 1, "lines": [WORKED_LINE]})
    assert (code, data["detail"]) == (429, "Too many requests from this address; wait a minute and try again")
    assert spoofed.call("GET", "/api/runs/1/export/csv")[0] == 429
    # Routes that work nothing out stay open, and another client is counted on its own.
    assert first.call("GET", "/api/session")[0] == 200
    assert Browser(demo, forwarded_for="198.51.100.8").call("GET", "/api/runs")[0] == 200


def test_the_live_preview_has_its_own_budget_and_save_still_works(demo) -> None:
    # The page previews a few hundred ms after each pause in typing, so a quick editor sends many: they count on their
    # own budget (PREVIEW_RATE_LIMIT a minute), and save, run and export keep theirs.
    browser = Browser(demo, forwarded_for="198.51.100.9")
    body = {"profile_id": _pid(browser), "lines": [WORKED_LINE]}
    for n in range(limits.RATE_LIMIT + 1):
        assert browser.call("POST", "/api/preview", body)[0] == 200, n
    assert browser.call("POST", "/api/runs", body)[0] == 201


def test_a_client_past_its_preview_budget_hears_why(demo) -> None:
    browser = Browser(demo, forwarded_for="198.51.100.10")
    body = {"profile_id": _pid(browser), "lines": [WORKED_LINE]}
    for _ in range(limits.PREVIEW_RATE_LIMIT):
        assert demo_preview_allowed(browser)
    code, data = browser.call("POST", "/api/preview", body, language="es")
    assert code == 429, data
    assert data["detail"] == "Demasiadas solicitudes desde esta dirección; espere un minuto y vuelva a intentarlo"
    assert browser.call("GET", "/api/runs")[0] == 200  # the other budget is untouched


def demo_preview_allowed(browser: Browser) -> bool:
    """One preview counted for this client without the work of a run: an order for no site profile is refused (404)
    after the rate limit has counted it, and 429 once the budget is spent."""
    return browser.call("POST", "/api/preview", {"profile_id": 0, "lines": []})[0] == 404


def test_without_the_demo_nothing_is_rate_limited(server) -> None:
    for _ in range(limits.RATE_LIMIT + 5):
        assert call(server, "GET", "/api/runs")[0] == 200


def test_the_rate_table_forgets_idle_clients_and_stays_bounded() -> None:
    table = limits.RateLimit(limit=2, window=60, keys=3)
    assert table.allow("a", 0) and table.allow("a", 1) and not table.allow("a", 2)
    assert table.allow("a", 61)  # a new minute
    for n, key in enumerate("bcdefg"):
        table.allow(key, 70 + n)
    assert len(table.seen) <= 3 and "g" in table.seen


def _spread_order(pid: int) -> dict:
    """Known markers of one piece on 32 plies: 80,000 pieces are 2,500 spreads, past the demo's 2,000."""
    line = {"item": "P1", "color": "Black", "fabric_type": "Body", "quantity": 80_000, "pieces_per_marker": 1,
            "marker_length_yd": 1.0, "perimeter_in": 40}
    return {"profile_id": pid, "name": "Many spreads", "lines": [line]}


def test_the_demo_refuses_an_order_past_its_plan_limits_and_the_app_plans_it(demo, server) -> None:
    browser = Browser(demo, forwarded_for="198.51.100.20")
    code, data = browser.call("POST", "/api/preview?lang=es", _spread_order(_pid(browser)), language="es")
    assert code == 422, data
    assert data["detail"] == ("Esta orden necesita más de 2,000 tendidos, más de lo que admite la demostración pública; "
                              "divídala o use la calculadora en su propia computadora")
    assert ok(server, "POST", "/api/preview", _spread_order(profile_id(server)))["output"]["counts"]["spreads"] == 2500
    # A lay plan search past the demo's work limit is refused, never kept as a plan that may differ from the app's.
    lines = [{"item": f"P{i}", "size": "", "color": "Black", "fabric_type": "Body", "quantity": 37 + i * 7,
              "yd_per_piece": 0.5, "perimeter_in": 40} for i in range(30)]
    body = {"profile_id": _pid(browser), "lines": lines, "choices": {"overproduction_allowed": True},
            "one_run": {"site": {"table_length_yd": 12}}}
    code, data = browser.call("POST", "/api/preview", body)
    assert code == 422, data
    assert data["detail"] == ("Body · Black: the lay plan search is larger than the public demo allows; split the "
                              "order, or run the calculator on your own computer")
    # The quick plan is enough here: the app's own search of this group would run to its 30 s cap (AC37).
    app_answer = ok(server, "POST", "/api/preview?plan=quick", dict(body, profile_id=profile_id(server)))
    assert "work limit" not in str(app_answer)
    # Pieces short enough to give more lay shapes than the demo searches, on one line or in the whole order.
    short = dict(lines[0], quantity=99_000, yd_per_piece=0.01)
    code, data = browser.call("POST", "/api/preview", {"profile_id": _pid(browser), "lines": [short]}, language="es")
    assert code == 422, data
    assert data["detail"].startswith("Fila 1: piezas así de cortas (0.01 yd) dan más formas de tendido de las que "
                                     "busca la demostración pública")
    many = [dict(lines[0], item=f"S{i}", quantity=99_000 + i, yd_per_piece=0.0255) for i in range(4)]
    code, data = browser.call("POST", "/api/preview", {"profile_id": _pid(browser), "lines": many})
    assert (code, data["detail"]) == (422, "This order has more lay shapes than the public demo searches in one run; "
                                           "split it, or run the calculator on your own computer")


def test_the_sample_and_the_worked_example_give_the_same_figures_under_the_demo_limits(demo, server) -> None:
    browser = Browser(demo, forwarded_for="198.51.100.21")
    sample = browser.ok("GET", "/api/sample")
    for body in ({**sample, "profile_id": _pid(browser)}, {"profile_id": _pid(browser), "lines": [WORKED_LINE]}):
        on = browser.ok("POST", "/api/preview", body)
        off = ok(server, "POST", "/api/preview", dict(body, profile_id=profile_id(server)))
        assert _plan(on["output"]) == _plan(off["output"]) and on["math"] == off["math"]
        assert (on["output"]["plan_search"]["state"], off["output"]["plan_search"]["state"]) == ("demo", "done")


def test_the_demo_exports_no_pdf_or_xlsx_past_its_spread_limit(site: Path) -> None:
    path = site.parent / "big-export.sqlite"
    with serving(create_app(site, db_path=path, demo=False)) as address:
        run_id = ok(address, "POST", "/api/runs", _spread_order(profile_id(address)), status=201)["id"]
    visitor = "v" * 32
    factory = make_sessionmaker(path)
    with factory() as db:  # a run saved before the demo's limits, now this visitor's
        db.add(DemoRun(result_id=run_id, visitor=visitor))
        db.commit()
    with serving(create_app(site, db_path=path, demo=True)) as address:
        browser = Browser(address)
        browser.cookie = f"{VISITOR_COOKIE}={visitor}"
        for kind in ("pdf", "xlsx"):
            code, data = browser.call("GET", f"/api/runs/{run_id}/export/{kind}", language="es")
            assert code == 422, (kind, data)
            assert data["detail"].startswith("Este cálculo tiene más de 2,000 tendidos")
        assert browser.call("GET", f"/api/runs/{run_id}/export/csv")[0] == 200


def test_on_the_demo_a_heavy_job_waits_its_turn_and_hears_when_the_demo_is_busy(site: Path) -> None:
    app = create_app(site, db_path=site.parent / "busy.sqlite", demo=True)
    app.state.heavy = limits.Heavy(jobs=1, wait=0.2)
    with serving(app) as address:
        browser = Browser(address)
        body = {"profile_id": _pid(browser), "lines": [WORKED_LINE]}
        run_id = browser.ok("POST", "/api/runs", body, status=201)["id"]
        assert app.state.heavy.slots.acquire(timeout=1)  # another visitor's job holds the one turn
        try:
            for method, path, sent in (("POST", "/api/preview", body), ("POST", "/api/runs", body),
                                       ("GET", f"/api/runs/{run_id}/export/pdf", None),
                                       ("GET", f"/api/runs/{run_id}/export/xlsx", None)):
                code, data = browser.call(method, path, sent, language="es")
                assert code == 429, (path, data)
                assert data["detail"] == ("La demostración pública está ocupada con otros cálculos; vuelva a "
                                          "intentarlo en un momento")
            assert browser.call("GET", f"/api/runs/{run_id}/export/csv")[0] == 200  # light work does not wait
        finally:
            app.state.heavy.slots.release()
        assert browser.call("POST", "/api/preview", body)[0] == 200


def test_the_heavy_turns_let_two_jobs_run_at_once() -> None:
    heavy = limits.Heavy(jobs=2, wait=0.05)
    with heavy.turn(), heavy.turn():
        with pytest.raises(HTTPException) as busy, heavy.turn():
            pass
    assert busy.value.status_code == 429
    with heavy.turn(False), heavy.turn(False), heavy.turn(False):  # without the demo there is no wait
        pass


DEMO_WHO = "app:demo"


def test_the_demo_keeps_each_visitors_newest_fifty_runs_and_five_thousand_in_all(site: Path, monkeypatch) -> None:
    factory = make_sessionmaker(site.parent / "caps.sqlite")
    with factory() as db:
        pid = db.scalars(select(Profile.id).where(Profile.name == "Site A")).one()
        body = {"profile_id": pid, "lines": [WORKED_LINE]}
        a, b = Who(DEMO_WHO, "PowerUser", "solo", "a" * 32), Who(DEMO_WHO, "PowerUser", "solo", "b" * 32)
        ids = [service.run_plan(db, a, body).id for _ in range(limits.DEMO_RUNS_PER_VISITOR + 2)]
        kept = db.scalars(select(DemoRun.result_id).where(DemoRun.visitor == a.visitor)).all()
        assert sorted(kept) == ids[2:]
        assert db.get(Result, ids[0]) is None and db.get(Result, ids[1]) is None
        assert [r["id"] for r in service.list_results(db, visitor=a.visitor)] == ids[:1:-1]
        # At most DEMO_RUNS_TOTAL runs in all, oldest out; a visitor left with no run keeps no last inputs either.
        monkeypatch.setattr(limits, "DEMO_RUNS_TOTAL", 3)
        newest = [service.run_plan(db, b, body).id for _ in range(3)]
        assert sorted(db.scalars(select(DemoRun.result_id)).all()) == newest
        assert db.scalar(select(func.count()).select_from(Result)) == 3
        assert db.get(LastInputs, a.inputs_key) is None and db.get(LastInputs, b.inputs_key) is not None


def test_without_the_demo_the_saved_list_shows_every_run(site: Path) -> None:
    # Only the demo lists its visitor's newest LISTED_RUNS; a local or team user sees every run they saved (and can run
    # any of them again).
    factory = make_sessionmaker(site.parent / "list-all.sqlite")
    with factory() as db:
        pid = db.scalars(select(Profile.id).where(Profile.name == "Site A")).one()
        solo = Who("solo", "Admin", "solo")
        ids = [service.run_plan(db, solo, {"profile_id": pid, "lines": [WORKED_LINE]}).id
               for _ in range(service.LISTED_RUNS + 2)]
        assert [r["id"] for r in service.list_results(db)] == ids[::-1]
        visitor = "c" * 32
        db.add_all(DemoRun(result_id=i, visitor=visitor) for i in ids)
        db.commit()
        assert [r["id"] for r in service.list_results(db, visitor=visitor)] == ids[:1:-1]


def test_without_the_demo_every_run_is_kept(site: Path) -> None:
    factory = make_sessionmaker(site.parent / "keep-all.sqlite")
    with factory() as db:
        pid = db.scalars(select(Profile.id).where(Profile.name == "Site A")).one()
        solo = Who("solo", "Admin", "solo")
        for _ in range(limits.DEMO_RUNS_PER_VISITOR + 2):
            service.run_plan(db, solo, {"profile_id": pid, "lines": [WORKED_LINE]})
        assert db.scalar(select(func.count()).select_from(Result)) == limits.DEMO_RUNS_PER_VISITOR + 2
