"""The backend: the calculator's routes under /api, and the built frontend served as static files."""

import base64
import hashlib
import re
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles

from . import words
from .api import build_router
from .store import make_sessionmaker

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
# The app listens on 127.0.0.1 only. Answering only these host names keeps a web page that points its own domain at
# 127.0.0.1 (DNS rebinding) from reading or changing the data through the browser.
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "[::1]"]


def _inline_script_hashes(index: Path) -> list[str]:
    """CSP hashes of the inline scripts in the built page (the one that sets dark mode before the first paint)."""
    if not index.is_file():
        return []
    html = index.read_text(encoding="utf-8")
    bodies = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, flags=re.S)
    return [f"'sha256-{base64.b64encode(hashlib.sha256(b.encode()).digest()).decode()}'" for b in bodies if b.strip()]


def security_headers(frontend_dist: Path) -> dict[str, str]:
    scripts = " ".join(["'self'", *_inline_script_hashes(frontend_dist / "index.html")])
    # Inline style attributes are allowed: the chart and the grid set sizes and colours through them.
    csp = (f"default-src 'self'; script-src {scripts}; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
           "font-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; "
           "frame-ancestors 'none'")
    return {"Content-Security-Policy": csp, "X-Frame-Options": "DENY", "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer", "Cross-Origin-Opener-Policy": "same-origin"}


def create_app(frontend_dist: Path = FRONTEND_DIST, db_path: Path | None = None) -> FastAPI:
    # No /docs, /redoc or /openapi.json: nothing in the page calls them (no orphans).
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    headers = security_headers(frontend_dist)

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        for name, value in headers.items():
            response.headers.setdefault(name, value)
        return response

    @app.exception_handler(StarletteHTTPException)
    async def in_the_page_language(request: Request, exc: StarletteHTTPException):
        """Every message the page shows, in the page's language (the owner's D4, Dec 17)."""
        lang = words.request_language(request.query_params.get("lang"), request.headers.get("accept-language"))
        if isinstance(exc.detail, str):
            exc = StarletteHTTPException(exc.status_code, words.say(exc.detail, lang), exc.headers)
        return await http_exception_handler(request, exc)

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)
    app.include_router(build_router(make_sessionmaker(db_path)))
    # Mounted last, so it can't shadow a route. A missing folder stops the server at startup: build the frontend first.
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
    return app
