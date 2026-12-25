"""The real app on a real server and port, for conftest.server and the public demo's tests."""

from __future__ import annotations

import socket
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager

import uvicorn


@contextmanager
def serving(app) -> Iterator[tuple[str, int]]:
    # The port is bound here and the socket handed to uvicorn, so no other process can take it in between.
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    port = listener.getsockname()[1]
    running = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
    thread = threading.Thread(target=running.run, kwargs={"sockets": [listener]}, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not running.started:
        if not thread.is_alive():
            raise RuntimeError("The server stopped before it started: see its log above")
        if time.monotonic() > deadline:
            raise RuntimeError("The server did not start within 10 seconds")
        time.sleep(0.01)
    try:
        yield "127.0.0.1", port
    finally:
        running.should_exit = True
        thread.join(timeout=10)
        listener.close()
