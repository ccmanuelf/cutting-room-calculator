"""Every test here calls the app over HTTP, the way a browser does, except the two that inspect how it is built."""

import http.client
import json
from pathlib import Path

import pytest
from fastapi.routing import APIRoute

from app.main import FRONTEND_DIST, create_app


def request(server: tuple[str, int], path: str, method: str = "GET") -> tuple[int, str, str]:
    """Sends the path exactly as written, so a test can ask for what a browser would tidy up first."""
    host, port = server
    connection = http.client.HTTPConnection(host, port, timeout=5)
    try:
        connection.putrequest(method, path, skip_accept_encoding=True)
        connection.endheaders()
        response = connection.getresponse()
        return response.status, response.getheader("content-type", ""), response.read().decode()
    finally:
        connection.close()


def test_health_answers_through_the_app(server: tuple[str, int]) -> None:
    status, content_type, body = request(server, "/api/health")
    assert status == 200
    assert content_type == "application/json"
    assert json.loads(body) == {"status": "ok"}


def test_health_only_answers_get(server: tuple[str, int]) -> None:
    status, _, _ = request(server, "/api/health", method="POST")
    assert status == 405


def test_the_built_frontend_is_served(server: tuple[str, int]) -> None:
    status, content_type, body = request(server, "/")
    assert status == 200
    assert content_type.startswith("text/html")
    assert "the page" in body

    status, _, body = request(server, "/assets/app.js")
    assert status == 200
    assert "the script" in body


# The page's own list of the routes it calls; frontend/tests/unit/api.test.ts checks each one is called.
EXPECTED_ROUTES = {tuple(pair) for pair in json.loads(
    (Path(__file__).resolve().parents[2] / "frontend" / "src" / "api-routes.json").read_text())}


def test_the_app_has_exactly_the_routes_the_page_calls(site: Path, tmp_path: Path) -> None:
    app = create_app(site, db_path=tmp_path / "routes.sqlite")
    routes = {(method, route.path) for route in api_routes(app.routes) for method in route.methods}
    assert routes == EXPECTED_ROUTES


def api_routes(routes) -> list[APIRoute]:
    """FastAPI keeps an included router as one entry; this walks into it."""
    found = []
    for route in routes:
        if isinstance(route, APIRoute):
            found.append(route)
        elif hasattr(route, "original_router"):
            found += api_routes(route.original_router.routes)
    return found


@pytest.mark.parametrize("path", ["/docs", "/docs/oauth2-redirect", "/redoc", "/openapi.json"])
def test_fastapi_documentation_routes_are_off(server: tuple[str, int], path: str) -> None:
    status, _, _ = request(server, path)
    assert status == 404


@pytest.mark.parametrize("path", ["/../secret.txt", "/%2e%2e/secret.txt", "/..%2fsecret.txt", "/assets/../../secret.txt"])
def test_a_file_outside_the_frontend_is_not_served(server: tuple[str, int], path: str) -> None:
    status, _, body = request(server, path)
    assert status == 404
    assert "outside the frontend" not in body


def test_a_missing_frontend_stops_the_server_at_startup(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="does not exist"):
        create_app(tmp_path / "not-built", db_path=tmp_path / "unused.sqlite")


def test_the_default_frontend_is_the_folder_vite_builds_into() -> None:
    backend = Path(__file__).resolve().parents[1]
    assert FRONTEND_DIST == backend.parent / "frontend" / "dist"
