"""The backend: the calculator's routes under /api, and the built frontend served as static files."""

import base64
import hashlib
import os
import re
import secrets
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles

from . import words
from .api import build_router
from .limits import PREVIEW_RATE_LIMIT, RATE_WINDOW_S, BodyCap, Heavy, RateLimit, client_key, rate_bucket, say_json
from .store import make_sessionmaker

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
# The app listens on 127.0.0.1 only (the public demo's start command binds 0.0.0.0 behind the host's proxy: README ›
# Public demo). Answering only these host names keeps a web page that points its own domain at
# 127.0.0.1 (DNS rebinding) from reading or changing the data through the browser.
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "[::1]"]
# The public demo (CRC_DEMO=1): every browser is its own anonymous visitor, named by this cookie, and the host names in
# CRC_ALLOWED_HOSTS (comma separated) are answered too. Without the demo the variable is not read.
VISITOR_COOKIE = "crc_visitor"
VISITOR_ID = re.compile(r"[A-Za-z0-9_-]{32}")


def demo_from_env() -> bool:
    return os.environ.get("CRC_DEMO") == "1"


def allowed_hosts(demo: bool) -> list[str]:
    extra = os.environ.get("CRC_ALLOWED_HOSTS", "") if demo else ""
    return ALLOWED_HOSTS + [h.strip() for h in extra.split(",") if h.strip()]


def _inline_script_hashes(index: Path) -> list[str]:
    """CSP hashes of the inline scripts in the built page (the one that sets dark mode before the first paint)."""
    if not index.is_file():
        return []
    html = index.read_text(encoding="utf-8")
    bodies = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, flags=re.S)
    return [f"'sha256-{base64.b64encode(hashlib.sha256(b.encode()).digest()).decode()}'" for b in bodies if b.strip()]


def security_headers(frontend_dist: Path, demo: bool = False) -> dict[str, str]:
    scripts = " ".join(["'self'", *_inline_script_hashes(frontend_dist / "index.html")])
    # Inline style attributes are allowed: the chart and the grid set sizes and colours through them.
    csp = (f"default-src 'self'; script-src {scripts}; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
           "font-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; "
           "frame-ancestors 'none'")
    headers = {"Content-Security-Policy": csp, "X-Frame-Options": "DENY", "X-Content-Type-Options": "nosniff",
               "Referrer-Policy": "no-referrer", "Cross-Origin-Opener-Policy": "same-origin"}
    if demo:  # the public demo is served on https only; a computer's own app on http://127.0.0.1 never says this
        headers["Strict-Transport-Security"] = "max-age=31536000"
    return headers


def create_app(frontend_dist: Path = FRONTEND_DIST, db_path: Path | None = None, demo: bool | None = None) -> FastAPI:
    # No /docs, /redoc or /openapi.json: nothing in the page calls them (no orphans).
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.state.demo = demo_from_env() if demo is None else demo
    app.state.heavy = Heavy()
    headers = security_headers(frontend_dist, app.state.demo)

    # Middleware added first runs innermost: the body cap next to the routes, the security headers outermost, so every
    # answer carries them, a refusal of a host name or a body included.
    app.add_middleware(BodyCap)
    if app.state.demo:
        app.state.rate = {"runs": RateLimit(), "preview": RateLimit(limit=PREVIEW_RATE_LIMIT)}

        @app.middleware("http")
        async def demo_rate_limit(request: Request, call_next):
            """Each client calculates, saves and exports at most RATE_LIMIT times a minute, and previews at most
            PREVIEW_RATE_LIMIT times, on a budget of its own (limits.py)."""
            key = client_key(request.headers, request.client.host if request.client else None)
            bucket = rate_bucket(request.method, request.url.path)
            if bucket and not app.state.rate[bucket].allow(key):
                lang = words.request_language(request.query_params.get("lang"), request.headers.get("accept-language"))
                return say_json(lang, 429, "Too many requests from this address; wait a minute and try again",
                                {"Retry-After": str(int(RATE_WINDOW_S))})
            return await call_next(request)

        @app.middleware("http")
        async def demo_visitor(request: Request, call_next):
            """Each browser is its own visitor, with no sign-in: a random id in an HttpOnly cookie (auth.who), always
            Secure, since the demo is served on https only."""
            visitor = request.cookies.get(VISITOR_COOKIE, "")
            fresh = not VISITOR_ID.fullmatch(visitor)
            if fresh:
                visitor = secrets.token_urlsafe(24)
            request.state.visitor = visitor
            response = await call_next(request)
            if fresh:
                response.set_cookie(VISITOR_COOKIE, visitor, httponly=True, samesite="lax", secure=True)
            return response

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts(app.state.demo))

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

    app.include_router(build_router(make_sessionmaker(db_path)))
    # Mounted last, so it can't shadow a route. A missing folder stops the server at startup: build the frontend first.
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
    return app
