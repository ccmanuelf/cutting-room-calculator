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


def add_worked_fabric(server, pid: int, token=None) -> None:
    """The SPEC's worked example uses 40 plies maximum, a fabric type the seed does not carry."""
    names = [f["name"] for f in ok(server, "GET", f"/api/profiles/{pid}/settings", token=token)["fabric_types"]]
    if "Worked" not in names:
        ok(server, "PUT", f"/api/profiles/{pid}/settings",
           {"add_fabric_types": [{"name": "Worked", "max_plies": 40}]}, token=token)
