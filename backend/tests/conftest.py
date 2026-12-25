"""The real app, on a real server and port, serving a small made-up frontend."""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from app.main import create_app

from .live_server import serving


@pytest.fixture(scope="module")
def site(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A built frontend, with a file beside it that must never be served."""
    root = tmp_path_factory.mktemp("site")
    dist = root / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>the page</title>")
    (dist / "assets" / "app.js").write_text("console.log('the script')")
    (root / "secret.txt").write_text("outside the frontend")
    return dist


@pytest.fixture(autouse=True, scope="session")
def no_demo_from_the_shell() -> Iterator[None]:
    """A shell with CRC_DEMO or CRC_ALLOWED_HOSTS exported can't turn the suite into the public demo: both are cleared
    for the run and put back after it. The demo's own tests turn it on through create_app(demo=True)."""
    saved = {name: os.environ.pop(name) for name in ("CRC_DEMO", "CRC_ALLOWED_HOSTS") if name in os.environ}
    yield
    os.environ.update(saved)


@pytest.fixture(scope="module")
def server(site: Path) -> Iterator[tuple[str, int]]:
    # The demo pinned off, whatever the environment says (test_demo.py starts its own).
    with serving(create_app(site, db_path=site.parent / "calculator.sqlite", demo=False)) as address:
        yield address
