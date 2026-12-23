"""A small JSON client for the real server the tests start (conftest.py)."""

from __future__ import annotations

import http.client
import json


def call(server: tuple[str, int], method: str, path: str, body=None, token: str | None = None,
         language: str | None = None):
    """Returns (status, headers, parsed JSON or raw bytes)."""
    host, port = server
    connection = http.client.HTTPConnection(host, port, timeout=30)
    headers = {"Accept-Language": language} if language else {}
    payload = None
    if body is not None:
        payload = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        connection.request(method, path, body=payload, headers=headers)
        response = connection.getresponse()
        raw = response.read()
        kind = response.getheader("content-type", "")
        data = json.loads(raw) if kind.startswith("application/json") and raw else raw
        return response.status, dict(response.getheaders()), data
    finally:
        connection.close()


def ok(server, method, path, body=None, token=None, status=200):
    code, _, data = call(server, method, path, body, token)
    assert code == status, (code, data)
    return data


WORKED_LINE = {"item": "Product 1", "size": "M", "color": "Navy", "fabric_type": "Worked", "quantity": 4800,
               "pieces_per_marker": 60, "marker_length_yd": 8.0, "perimeter_in": 72}


def profile_id(server, name="Site A", token=None) -> int:
    return next(p["id"] for p in ok(server, "GET", "/api/profiles", token=token) if p["name"] == name)


WORKED_PROFILE = "Worked example"


def worked_profile(server, pid: int, token=None) -> int:
    """The SPEC's worked example uses 40 plies maximum, which the seed's one set of cutting values does not carry
    (32): a copy of the profile with 40, made once (Dec 23: a fabric selects no value, so a fabric named "Worked" no
    longer carries its own)."""
    found = [p["id"] for p in ok(server, "GET", "/api/profiles", token=token) if p["name"] == WORKED_PROFILE]
    if found:
        return found[0]
    new = ok(server, "POST", "/api/profiles", {"name": WORKED_PROFILE, "copy_from": pid}, token=token, status=201)["id"]
    ok(server, "PUT", f"/api/profiles/{new}/settings", {"settings": {"max_plies": 40}}, token=token)
    return new
