"""Who is asking: solo mode (no sign-in, the one person is Admin) or team mode (sign-in, four roles), or, on the public
demo, each browser its own anonymous visitor (a PowerUser), whatever mode the store holds."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .store import SignIn, User, get_mode

ROLES = ("Reader", "Creator", "PowerUser", "Admin")
CONFIGURATORS = ("PowerUser", "Admin")
SESSION_HOURS = 12
SCRYPT = {"n": 2**14, "r": 8, "p": 1, "dklen": 32}
# Failed sign-ins: after this many for one user name inside the window, that name waits until the window has passed.
FAILED_LIMIT = 5
FAILED_WINDOW_S = 15 * 60
_failed: dict[str, list[float]] = {}
_failed_lock = threading.Lock()
# The stored name of a public demo visitor's runs (no user name holds a colon). The visitor's own id is never shown on
# screen or in an export (test_demo.py checks the session, the run, the list and the CSV, XLSX, PDF and JSON exports).
DEMO_NAME = "app:demo"


def sign_in_blocked(username: str) -> bool:
    now = time.monotonic()
    with _failed_lock:
        recent = [t for t in _failed.get(username.lower(), []) if now - t < FAILED_WINDOW_S]
        _failed[username.lower()] = recent
        return len(recent) >= FAILED_LIMIT


def note_failed_sign_in(username: str) -> None:
    now = time.monotonic()
    with _failed_lock:
        if len(_failed) > 10_000:  # many made-up names: forget the ones whose window has passed
            for name in [n for n, ts in _failed.items() if not ts or now - ts[-1] >= FAILED_WINDOW_S]:
                del _failed[name]
        _failed.setdefault(username.lower(), []).append(now)


def clear_failed_sign_ins(username: str | None = None) -> None:
    with _failed_lock:
        if username is None:
            _failed.clear()
        else:
            _failed.pop(username.lower(), None)


@dataclass(frozen=True)
class Who:
    username: str
    role: str
    mode: str
    # The public demo's anonymous visitor (the browser's cookie), None everywhere else.
    visitor: str | None = None

    @property
    def inputs_key(self) -> str:
        """The key of this person's last inputs: the user name, or on the public demo the visitor's own."""
        return f"{DEMO_NAME}:{self.visitor}" if self.visitor else self.username

    @property
    def configurator(self) -> bool:
        return self.role in CONFIGURATORS

    @property
    def can_run(self) -> bool:
        return self.role != "Reader"


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, **SCRYPT)
    return f"scrypt${salt.hex()}${digest.hex()}"


# Checked against when the user name is unknown, so a wrong name takes as long to answer as a wrong password.
_DUMMY_HASH = f"scrypt${'00' * 16}${'00' * 32}"


def check_password(password: str, stored: str | None) -> bool:
    stored = stored or _DUMMY_HASH
    try:
        _, salt, digest = stored.split("$")
    except ValueError:
        return False
    test = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), **SCRYPT)
    return hmac.compare_digest(test.hex(), digest)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def start_session(db: Session, user: User) -> str:
    token = secrets.token_urlsafe(32)
    now = datetime.now(UTC)
    for old in db.scalars(select(SignIn).where(SignIn.expires_at < now.isoformat())).all():
        db.delete(old)
    expires = now + timedelta(hours=SESSION_HOURS)
    db.add(SignIn(token_hash=token_hash(token), user_id=user.id, expires_at=expires.isoformat()))
    db.commit()
    return token


def demo_on(request: Request) -> bool:
    return bool(getattr(request.app.state, "demo", False))


def no_accounts_in_demo(request: Request) -> None:
    """On the public demo nobody can lock the app: no sign-in, accounts or team mode."""
    if demo_on(request):
        raise HTTPException(403, "The public demo has no sign-in, accounts or team mode")


def no_shared_change(person: Who) -> None:
    """On the public demo no shared setting or site profile is saved; a value changes for one run only."""
    if person.visitor:
        raise HTTPException(403, "The public demo keeps no shared changes: change values for your own run only")


def who(db: Session, request: Request) -> Who:
    if demo_on(request):
        # Solo for every visitor, whatever mode the store holds; each browser is its own visitor (main.demo_visitor).
        return Who(DEMO_NAME, "PowerUser", "solo", request.state.visitor)
    mode = get_mode(db)
    if mode == "solo":
        return Who("solo", "Admin", mode)
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        raise HTTPException(401, "Sign in to continue")
    row = db.get(SignIn, token_hash(header[7:].strip()))
    if row is None or row.expires_at < datetime.now(UTC).isoformat():
        raise HTTPException(401, "Sign in to continue")
    user = db.get(User, row.user_id)
    if user is None or not user.active:
        raise HTTPException(401, "Sign in to continue")
    return Who(user.username, user.role, mode)


def require(person: Who, *, configurator: bool = False, admin: bool = False, run: bool = False) -> None:
    if admin and person.role != "Admin":
        raise HTTPException(403, "Only an Admin can do this")
    if configurator and not person.configurator:
        raise HTTPException(403, "Only a PowerUser or Admin can change settings")
    if run and not person.can_run:
        raise HTTPException(403, "A Reader views results; ask a Creator to run the plan")


def find_user(db: Session, username: str) -> User | None:
    return db.scalar(select(User).where(User.username == username))
