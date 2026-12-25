"""Limits that keep one visitor from holding the server: a size cap on every request body under /api, and, on the
public demo only (CRC_DEMO=1), a rate limit per client, at most two heavy jobs at a time, smaller plan limits and a cap
on what the store keeps. None of them is a calculation value: an order inside them is answered exactly as without
them, and one past them is refused with a message (SPEC AC36, README › Public demo)."""

from __future__ import annotations

import threading
import time
from collections import OrderedDict
from contextlib import contextmanager

from fastapi import HTTPException
from fastapi.responses import JSONResponse

from . import words
from .engine.calc import Limits

# Every request body under /api, counted as it arrives (a chunked body has no Content-Length). 512 KB holds the
# largest order the engine takes: 200 lines with every text field at its limit is 181 KB in plain letters and 285 KB in
# accented Spanish (a browser sends UTF-8), so 256 KB would refuse an order the app accepts.
BODY_LIMIT = 512 * 1024
BODY_MESSAGE = f"The request is larger than the calculator takes ({BODY_LIMIT // 1024} KB); send a smaller order"

# The public demo's plan limits, each about a tenth of the app's own or less, so one run holds the demo's one CPU for
# about a second at most. Every known answer, golden case, guide example and the sample order give the same figures
# under them: the largest search they make is about 1.5 million units of work, the most spreads 63, the most lay
# shapes 2,112 for one line and 4,500 for one order.
DEMO_LIMITS = Limits(spreads=2_000, search_work=5_000_000, lay_shapes=20_000, order_lay_shapes=50_000, demo=True)

# What the demo's store keeps: each visitor's newest runs, and at most this many runs in all (oldest out).
DEMO_RUNS_PER_VISITOR = 50
DEMO_RUNS_TOTAL = 5_000

# Requests that calculate, save or export, and lists of saved runs, per client and minute on the demo. The live
# preview, which the page sends a few hundred ms after each pause in typing, has its own budget, so quick editing
# never uses up the one for saving and exporting.
RATE_LIMIT = 60
PREVIEW_RATE_LIMIT = 300
RATE_WINDOW_S = 60.0
RATE_KEYS = 10_000

# Heavy jobs at once on the demo (a plan search, a PDF or XLSX export); the rest wait up to HEAVY_WAIT_S.
HEAVY_JOBS = 2
HEAVY_WAIT_S = 30.0


def say_json(request_lang: str, status: int, text: str, headers: dict | None = None) -> JSONResponse:
    """A refusal written before the routes run, in the page's language, shaped as the routes' own errors."""
    return JSONResponse({"detail": words.say(text, request_lang)}, status_code=status, headers=headers)


def _language(scope) -> str:
    query = dict(p.split("=", 1) for p in scope.get("query_string", b"").decode("latin-1").split("&") if "=" in p)
    accept = next((v.decode("latin-1") for k, v in scope.get("headers", []) if k == b"accept-language"), None)
    return words.request_language(query.get("lang"), accept)


class BodyCap:
    """Refuses (413) a request under /api whose body is larger than BODY_LIMIT, by its Content-Length or, without one,
    by the bytes that arrive, before any route reads it; a body inside the cap reaches the route unchanged."""

    def __init__(self, app, limit: int = BODY_LIMIT) -> None:
        self.app, self.limit = app, limit

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith("/api"):
            await self.app(scope, receive, send)
            return
        length = next((v for k, v in scope["headers"] if k == b"content-length"), b"")
        if length.isdigit() and int(length) > self.limit:
            await self._refuse(scope, receive, send)
            return
        chunks, size = [], 0
        while True:
            message = await receive()
            if message["type"] != "http.request":
                return  # the client went away before its body arrived: nobody to answer
            chunks.append(message.get("body", b""))
            size += len(chunks[-1])
            if size > self.limit:
                await self._refuse(scope, receive, send)
                return
            if not message.get("more_body", False):
                break
        body, sent = b"".join(chunks), False

        async def replay():
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}

        await self.app(scope, replay, send)

    async def _refuse(self, scope, receive, send) -> None:
        response = say_json(_language(scope), 413, BODY_MESSAGE, {"Connection": "close"})
        await response(scope, receive, send)


def client_key(headers, peer: str | None) -> str:
    """The client a demo request comes from: the last address in X-Forwarded-For, the one the host's own proxy adds
    (any earlier one is what the client sent), or the socket's address without a proxy."""
    forwarded = headers.get("x-forwarded-for", "")
    last = forwarded.split(",")[-1].strip() if forwarded else ""
    return last or peer or "unknown"


class RateLimit:
    """At most `limit` requests per client in each window of `window` seconds; the table forgets idle clients and
    never holds more than `keys` of them."""

    def __init__(self, limit: int = RATE_LIMIT, window: float = RATE_WINDOW_S, keys: int = RATE_KEYS) -> None:
        self.limit, self.window, self.keys = limit, window, keys
        self.seen: OrderedDict[str, tuple[float, int]] = OrderedDict()
        self.lock = threading.Lock()

    def allow(self, key: str, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        with self.lock:
            start, count = self.seen.get(key, (now, 0))
            if now - start >= self.window:
                start, count = now, 0
            self.seen[key] = (start, count + 1)
            self.seen.move_to_end(key)
            if len(self.seen) > self.keys:
                for old in [k for k, (s, _) in self.seen.items() if now - s >= self.window]:
                    del self.seen[old]
                while len(self.seen) > self.keys:
                    self.seen.popitem(last=False)
            return count + 1 <= self.limit


def rate_bucket(method: str, path: str) -> str | None:
    """Which of the demo's budgets a request counts against: "preview" for the live preview, "runs" for the routes
    that calculate and save, export, or list the saved runs, and None for the rest, which are not limited."""
    if method == "POST" and path == "/api/preview":
        return "preview"
    if (method == "POST" and path == "/api/runs") or (method == "GET" and (
            path == "/api/runs" or (path.startswith("/api/runs/") and "/export/" in path))):
        return "runs"
    return None


class Heavy:
    """At most `jobs` heavy jobs at once; the rest wait their turn, up to `wait` seconds, and then hear that the demo is
    busy (429)."""

    def __init__(self, jobs: int = HEAVY_JOBS, wait: float = HEAVY_WAIT_S) -> None:
        self.slots, self.wait = threading.BoundedSemaphore(jobs), wait

    @contextmanager
    def turn(self, on: bool = True):
        if not on:
            yield
            return
        if not self.slots.acquire(timeout=self.wait):
            raise HTTPException(429, "The public demo is busy with other runs; try again in a moment")
        try:
            yield
        finally:
            self.slots.release()
