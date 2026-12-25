"""The HTTP routes. Every route the page calls is here, and the page calls every route here (no orphans)."""

from __future__ import annotations

import re
import threading
from collections.abc import Iterator
from contextlib import nullcontext

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from . import APP_VERSION, exports, mathview, service, words
from .sample import sample_order
from .auth import (ROLES, Who, check_password, clear_failed_sign_ins, demo_on, find_user, hash_password,
                   no_accounts_in_demo, note_failed_sign_in, require, sign_in_blocked, start_session, token_hash, who)
from .engine.settings import legal_hours_per_week
from .limits import DEMO_LIMITS
from .store import LastInputs, Profile, Result, SettingsVersion, SignIn, User, current_version, get_mode, set_mode

USERNAME = re.compile(r"^[A-Za-z0-9._-]{2,40}$")
MIN_PASSWORD = 10


class LiveTurns:
    """The newest live answer each person asked for, so an older one's search can stop."""

    def __init__(self, keep: int = 10_000) -> None:
        self.turns: dict[str, int] = {}
        self.keep = keep
        self.lock = threading.Lock()

    def next(self, who: str) -> int:
        with self.lock:
            if len(self.turns) >= self.keep and who not in self.turns:
                self.turns.pop(next(iter(self.turns)))
            self.turns[who] = self.turns.get(who, 0) + 1
            return self.turns[who]

    def current(self, who: str, turn: int) -> bool:
        with self.lock:
            return self.turns.get(who) == turn


def build_router(factory: sessionmaker[Session]) -> APIRouter:
    live_turns = LiveTurns()
    router = APIRouter(prefix="/api")

    def db() -> Iterator[Session]:
        with factory() as session:
            yield session

    def person(request: Request, session: Session = Depends(db)) -> Who:
        return who(session, request)

    def saved(session: Session, me: Who, run_id: int) -> Result:
        """A saved result this person may read; on the public demo another visitor's reads as missing."""
        row = session.get(Result, run_id)
        if row is None or not service.owns(session, me, row):
            raise HTTPException(404, "No such saved result")
        return row

    # ----- the app and who is asking --------------------------------------------------------------------------------

    @router.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @router.get("/session")
    def session_info(request: Request, session: Session = Depends(db)) -> dict:
        demo = demo_on(request)
        mode = "solo" if demo else get_mode(session)
        legal = [{"year": y, "hours": legal_hours_per_week(y)} for y in range(2027, 2031)]
        base = {"mode": mode, "app_version": APP_VERSION, "roles": list(ROLES), "legal_hours": legal, "demo": demo}
        try:
            me = who(session, request)
        except HTTPException:
            return {**base, "signed_in": False}
        return {**base, "signed_in": True, "username": me.username, "role": me.role,
                "configurator": me.configurator, "can_run": me.can_run}

    @router.post("/login", dependencies=[Depends(no_accounts_in_demo)])
    def login(body: dict, session: Session = Depends(db)) -> dict:
        if get_mode(session) != "team":
            raise HTTPException(409, "Sign-in is only used in team mode")
        username = str(body.get("username") or "")[:80]
        if sign_in_blocked(username):
            raise HTTPException(429, "Too many wrong tries for this user name; wait 15 minutes and try again")
        user = find_user(session, username)
        password_ok = check_password(str(body.get("password") or ""), user.password_hash if user else None)
        if user is None or not user.active or not password_ok:
            note_failed_sign_in(username)
            raise HTTPException(401, "Wrong user name or password")
        clear_failed_sign_ins(username)
        return {"token": start_session(session, user), "username": user.username, "role": user.role}

    @router.post("/logout", status_code=204)
    def logout(request: Request, session: Session = Depends(db)) -> Response:
        header = request.headers.get("authorization", "")
        if header.lower().startswith("bearer "):
            row = session.get(SignIn, token_hash(header[7:].strip()))
            if row:
                session.delete(row)
                session.commit()
        return Response(status_code=204)

    # ----- team mode and accounts (Admin) ---------------------------------------------------------------------------

    def _check_new_user(username: str, password: str, role: str) -> None:
        if not USERNAME.match(username):
            raise HTTPException(422, "A user name is 2 to 40 letters, digits, dots, dashes or underscores")
        if len(password) < MIN_PASSWORD:
            raise HTTPException(422, f"A password needs at least {MIN_PASSWORD} characters")
        if role not in ROLES:
            raise HTTPException(422, "Unknown role")

    @router.post("/mode", dependencies=[Depends(no_accounts_in_demo)])
    def change_mode(body: dict, me: Who = Depends(person), session: Session = Depends(db)) -> dict:
        require(me, admin=True)
        mode = body.get("mode")
        if mode == "team":
            if get_mode(session) == "team":
                raise HTTPException(409, "Already in team mode")
            admin = body.get("admin") or {}
            username, password = str(admin.get("username") or ""), str(admin.get("password") or "")
            _check_new_user(username, password, "Admin")
            if find_user(session, username) is None:
                session.add(User(username=username, password_hash=hash_password(password), role="Admin"))
            set_mode(session, "team")
            session.commit()
            return {"mode": "team"}
        if mode == "solo":
            set_mode(session, "solo")
            for row in session.scalars(select(SignIn)).all():
                session.delete(row)
            session.commit()
            return {"mode": "solo"}
        raise HTTPException(422, "Mode is solo or team")

    @router.get("/users", dependencies=[Depends(no_accounts_in_demo)])
    def list_users(me: Who = Depends(person), session: Session = Depends(db)) -> list[dict]:
        require(me, admin=True)
        return [{"id": u.id, "username": u.username, "role": u.role, "active": u.active, "created_at": u.created_at}
                for u in session.scalars(select(User).order_by(User.username)).all()]

    @router.post("/users", status_code=201, dependencies=[Depends(no_accounts_in_demo)])
    def add_user(body: dict, me: Who = Depends(person), session: Session = Depends(db)) -> dict:
        require(me, admin=True)
        username, password, role = str(body.get("username") or ""), str(body.get("password") or ""), body.get("role")
        _check_new_user(username, password, role)
        if find_user(session, username):
            raise HTTPException(409, "That user name is taken")
        user = User(username=username, password_hash=hash_password(password), role=role)
        session.add(user)
        session.commit()
        return {"id": user.id, "username": user.username, "role": user.role, "active": user.active}

    @router.patch("/users/{user_id}", dependencies=[Depends(no_accounts_in_demo)])
    def change_user(user_id: int, body: dict, me: Who = Depends(person), session: Session = Depends(db)) -> dict:
        require(me, admin=True)
        user = session.get(User, user_id)
        if user is None:
            raise HTTPException(404, "No such user")
        if "role" in body:
            if body["role"] not in ROLES:
                raise HTTPException(422, "Unknown role")
            user.role = body["role"]
        if "active" in body:
            user.active = bool(body["active"])
        if "password" in body:
            if len(str(body["password"])) < MIN_PASSWORD:
                raise HTTPException(422, f"A password needs at least {MIN_PASSWORD} characters")
            user.password_hash = hash_password(str(body["password"]))
        admins = session.scalars(select(User).where(User.role == "Admin", User.active.is_(True))).all()
        if not admins:
            session.rollback()
            raise HTTPException(422, "Keep at least one active Admin")
        if not user.active or "password" in body:
            for row in session.scalars(select(SignIn).where(SignIn.user_id == user.id)).all():
                session.delete(row)
        session.commit()
        return {"id": user.id, "username": user.username, "role": user.role, "active": user.active}

    # ----- site profiles and settings -------------------------------------------------------------------------------

    @router.get("/profiles")
    def profiles(me: Who = Depends(person), session: Session = Depends(db)) -> list[dict]:
        out = []
        for p in session.scalars(select(Profile).order_by(Profile.id)).all():
            version = current_version(session, p.id)
            out.append({"id": p.id, "name": p.name, "version": version.number if version else 0})
        return out

    @router.post("/profiles", status_code=201)
    def new_profile(body: dict, me: Who = Depends(person), session: Session = Depends(db)) -> dict:
        row = service.add_profile(session, me, body)
        return {"id": row.id, "name": row.name, "version": 1}

    @router.get("/profiles/{profile_id}/settings")
    def settings(profile_id: int, me: Who = Depends(person), session: Session = Depends(db)) -> dict:
        prof, version = service._profile(session, profile_id)
        view = service.settings_view(version, prof, me)
        year = view["settings"]["plan_year"]["value"]
        view["legal_hours_per_week"] = legal_hours_per_week(year)
        return view

    @router.put("/profiles/{profile_id}/settings")
    def save(profile_id: int, body: dict, me: Who = Depends(person), session: Session = Depends(db)) -> dict:
        version = service.save_settings(session, me, profile_id, body)
        prof = session.get(Profile, profile_id)
        return service.settings_view(version, prof, me)

    @router.get("/profiles/{profile_id}/versions")
    def versions(profile_id: int, request: Request, me: Who = Depends(person),
                 session: Session = Depends(db)) -> list[dict]:
        lang = words.request_language(None, request.headers.get("accept-language"))
        service._profile(session, profile_id)
        rows = session.scalars(select(SettingsVersion).where(SettingsVersion.profile_id == profile_id)
                               .order_by(SettingsVersion.number.desc())).all()
        # Every fabric type the profile has held, so a note never names a shipped one like a person's own (words.name).
        taken = {f["name"] for v in rows for f in v.data.get("fabric_types", [])}
        out = []
        for v in rows:
            cost = {k for k, e in v.data["settings"].items() if e.get("cost")} | \
                {k for k, e in words.SEED_SITE.items() if e.get("cost")}

            def hidden(code: dict, cost=cost) -> bool:  # a rate or cost an everyday user does not see
                return not me.configurator and code.get("code") == "changed" and code.get("scope") == "site" \
                    and code.get("name") in cost
            # A seed version from before the codes names its note by its own English (store.seed_if_empty).
            codes = v.data.get("note_codes")
            out.append({"number": v.number, "created_by": v.created_by, "created_at": v.created_at,
                        "note": words.version_note(codes, v.note, lang, hidden, taken)})
        return out

    # ----- runs and saved results -----------------------------------------------------------------------------------

    def profile_names(session: Session) -> set[str]:
        return set(session.scalars(select(Profile.name)).all())

    def with_math(view: dict, lang: str, units: str, profiles=()) -> dict:
        """The view plus the math behind every number, in the page's language and units (mathview)."""
        if lang not in ("en", "es") or units not in ("us", "metric"):
            raise HTTPException(422, "lang is en or es; units is us or metric")
        shown = words.localize(view, lang, profiles)
        return {**shown, "math": [] if view["older"] else mathview.steps(shown, lang, units)}

    def heavy(request: Request):
        """On the public demo, a plan search or a PDF or XLSX export waits for one of its few turns (limits.Heavy)."""
        return request.app.state.heavy.turn(demo_on(request))

    @router.post("/preview")
    def preview(body: dict, request: Request, lang: str = "en", units: str = "us", plan: str = "full",
                live: str = "", me: Who = Depends(person), session: Session = Depends(db)) -> dict:
        """The live answer: worked out on every change, never saved. `plan=quick` skips the joint ply-height search, so
        the page shows the quick plan at once and asks again for the searched one (owner's decision, Dec 19)."""
        if plan not in ("quick", "full"):
            raise HTTPException(422, "plan is quick or full")
        # Each live answer replaces the one before it from the same open page (`live`, a name the page picks when it
        # opens): a search still running for an older edit stops (the separate review, Dec 25), so typing never piles
        # searches up. Another page, tab or person keeps its own. A saved run is never stopped.
        key = f"{me.inputs_key}\n{live[:40]}"
        turn = live_turns.next(key)
        with heavy(request):
            return with_math(service.preview_view(session, me, body, plan == "full",
                                                  lambda: not live_turns.current(key, turn)),
                             lang, units, profile_names(session))

    @router.get("/sample")
    def sample(me: Who = Depends(person)) -> dict:
        """The published sample order the page loads with its note, in English: the page shows its item and color in
        its own language and sends these words back."""
        return sample_order()

    @router.post("/runs", status_code=201)
    def run(body: dict, request: Request, lang: str = "en", units: str = "us", me: Who = Depends(person),
            session: Session = Depends(db)) -> dict:
        with heavy(request):
            return with_math(service.view_result(session, me, service.run_plan(session, me, body)), lang, units,
                             profile_names(session))

    @router.get("/runs")
    def runs(request: Request, me: Who = Depends(person), session: Session = Depends(db)) -> list[dict]:
        return service.list_results(session, words.request_language(None, request.headers.get("accept-language")),
                                    me.visitor)

    @router.get("/runs/{run_id}")
    def one_run(run_id: int, lang: str = "en", units: str = "us", me: Who = Depends(person),
                session: Session = Depends(db)) -> dict:
        row = saved(session, me, run_id)
        return with_math(service.view_result(session, me, row), lang, units, profile_names(session))

    @router.get("/runs/{run_id}/export/{kind}")
    def export(run_id: int, kind: str, request: Request, lang: str = "en", units: str = "us", tz: str | None = None,
               me: Who = Depends(person), session: Session = Depends(db)) -> Response:
        if kind not in exports.EXPORTS:
            raise HTTPException(404, "Export is csv, xlsx, pdf or json")
        if lang not in ("en", "es") or units not in ("us", "metric"):
            raise HTTPException(422, "lang is en or es; units is us or metric")
        if tz is not None and not re.fullmatch(r"[A-Za-z0-9_+\-/]{1,64}", tz):
            raise HTTPException(422, "tz is a time zone name, such as America/Mexico_City")
        row = saved(session, me, run_id)
        media, make = exports.EXPORTS[kind]
        view = service.view_result(session, me, row)
        if view["older"]:
            raise HTTPException(409, "This result was saved by an earlier version of the calculator: run it again to "
                                     "export it")
        big = kind in ("pdf", "xlsx")
        if big and demo_on(request) and len(view["output"]["spreads"]) > DEMO_LIMITS.spreads:
            raise HTTPException(422, f"This run has more than {DEMO_LIMITS.spreads:,} spreads, past the public demo's "
                                     "limit for a PDF or XLSX; export it as CSV or JSON, or run the calculator on your "
                                     "own computer")
        # The hand-off file is read by another app, so it stays in English whatever the page's language.
        shown = view if kind == "json" else words.localize(view, lang, profile_names(session))
        # The file is named for the order as the export names it (the hand-off file's English name, by design).
        safe = re.sub(r"[^A-Za-z0-9._-]+", "-", shown["name"]).strip("-") or ("orden" if kind != "json" and lang == "es"
                                                                             else "order")
        suffix = "handoff.json" if kind == "json" else kind
        with heavy(request) if big else nullcontext():
            content = make(shown, lang, units, tz)
        return Response(content, media_type=media,
                        headers={"Content-Disposition": f'attachment; filename="{safe}-{row.id}.{suffix}"'})

    @router.get("/last-inputs")
    def last_inputs(me: Who = Depends(person), session: Session = Depends(db)) -> dict:
        row = session.get(LastInputs, me.inputs_key)
        return row.inputs if row else {}

    return router
