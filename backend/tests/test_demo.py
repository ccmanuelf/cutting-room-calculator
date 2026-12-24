"""The public demo (CRC_DEMO=1), through the real server: every browser its own anonymous visitor, nothing shared
written, nobody able to lock the app, and the same figures as the app without the demo."""

from __future__ import annotations

import http.client
import io
import json
import os
import socket
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import openpyxl
import pytest
import uvicorn

from app.main import VISITOR_COOKIE, create_app
from app.store import make_sessionmaker, set_mode

from .http_client import WORKED_LINE, call, ok, profile_id
from .pdftext import pdf_text

DEMO_HOST = "crc-demo.example"


@contextmanager
def serving(app) -> Iterator[tuple[str, int]]:
    """The app on a real server and port, as conftest.server starts it."""
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    port = listener.getsockname()[1]
    running = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
    thread = threading.Thread(target=running.run, kwargs={"sockets": [listener]}, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not running.started:
        assert thread.is_alive() and time.monotonic() < deadline, "the server did not start"
        time.sleep(0.01)
    try:
        yield "127.0.0.1", port
    finally:
        running.should_exit = True
        thread.join(timeout=10)
        listener.close()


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

    def __init__(self, server: tuple[str, int], host: str | None = None, https: bool = False) -> None:
        self.server, self.host, self.https, self.cookie, self.set_cookie = server, host, https, "", ""

    def call(self, method: str, path: str, body=None, language: str | None = None):
        connection = http.client.HTTPConnection(*self.server, timeout=30)
        headers = {"Accept-Language": language} if language else {}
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
    # HttpOnly and SameSite=Lax; Secure only behind https (the plain-http test server sends none).
    flags = a.set_cookie.lower()
    assert "httponly" in flags and "samesite=lax" in flags and "secure" not in flags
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


def _figures(view: dict) -> dict:
    return {k: v for k, v in view.items() if k not in ("id", "created_at", "created_by")}


def test_a_one_run_change_gives_the_figures_the_app_gives_without_the_demo(demo, server) -> None:
    one_run = {"site": {"hours_per_week": 40, "max_plies": 40}}
    browser = Browser(demo)
    body = {"profile_id": _pid(browser), "name": "One-run check", "lines": [WORKED_LINE], "one_run": one_run}
    on = browser.ok("POST", "/api/runs?lang=es&units=metric", body, status=201)
    off = ok(server, "POST", "/api/runs?lang=es&units=metric", dict(body, profile_id=profile_id(server)), status=201)
    assert {(c["scope"], c["name"]) for c in on["one_run_changes"]} == {("site", "hours_per_week"), ("site", "max_plies")}
    assert _figures(on) == _figures(off)
    assert browser.ok("POST", "/api/preview", body)["output"] == ok(server, "POST", "/api/preview",
                                                                    dict(body, profile_id=profile_id(server)))["output"]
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
