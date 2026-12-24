"""Storage: one SQLite file through SQLAlchemy, with no SQLite-only features (conventions note, section 4).

Holds the app mode, accounts and sign-in sessions, site profiles with their settings versions, saved results
(add-only) and the last inputs used. The file is never committed.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import JSON, ForeignKey, Integer, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from . import words
from .engine.settings import fold_fabric_types, load_seed

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "calculator.sqlite"


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class Base(DeclarativeBase):
    pass


class Config(Base):
    __tablename__ = "config"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(String(255))


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(16))
    active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[str] = mapped_column(String(40), default=now)


class SignIn(Base):
    __tablename__ = "sign_ins"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    expires_at: Mapped[str] = mapped_column(String(40))


class Profile(Base):
    __tablename__ = "profiles"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)


class SettingsVersion(Base):
    """A full copy of one profile's settings (and, in a version saved before Dec 23, its fabric types). Every saved
    change adds one; none is edited."""

    __tablename__ = "settings_versions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id"))
    number: Mapped[int] = mapped_column(Integer)
    data: Mapped[dict] = mapped_column(JSON)
    created_by: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[str] = mapped_column(String(40), default=now)
    note: Mapped[str] = mapped_column(String(255), default="")


class Result(Base):
    """A saved run. Add-only: a rerun makes a new one."""

    __tablename__ = "results"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id"))
    settings_version_id: Mapped[int] = mapped_column(ForeignKey("settings_versions.id"))
    inputs: Mapped[dict] = mapped_column(JSON)
    one_run_changes: Mapped[list] = mapped_column(JSON)
    differs_from_default: Mapped[list] = mapped_column(JSON)
    output: Mapped[dict] = mapped_column(JSON)
    created_by: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[str] = mapped_column(String(40), default=now)


class DemoRun(Base):
    """On the public demo, the visitor a saved run belongs to, so each visitor sees only their own. A table of its own,
    so a store without the demo is unchanged."""

    __tablename__ = "demo_runs"
    result_id: Mapped[int] = mapped_column(ForeignKey("results.id"), primary_key=True)
    visitor: Mapped[str] = mapped_column(String(64), index=True)


class LastInputs(Base):
    __tablename__ = "last_inputs"
    username: Mapped[str] = mapped_column(String(80), primary_key=True)
    inputs: Mapped[dict] = mapped_column(JSON)


def make_sessionmaker(db_path: Path | None = None) -> sessionmaker[Session]:
    path = Path(db_path or os.environ.get("CRC_DB_PATH") or DEFAULT_DB)
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(f"sqlite:///{path}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    with factory() as db:
        seed_if_empty(db)
        fold_old_fabric_types(db)
    return factory


def seed_if_empty(db: Session) -> None:
    """Load the seed file of placeholders into the settings store on first run."""
    if db.scalar(select(Profile).limit(1)) is not None:
        return
    seed = load_seed()
    for prof in seed["site_profiles"]:
        row = Profile(name=prof["name"])
        db.add(row)
        db.flush()
        db.add(SettingsVersion(profile_id=row.id, number=1, created_by="seed", note="Loaded from the seed file",
                               data={"settings": prof["settings"], "note_codes": [{"code": "seed"}]}))
    db.add(Config(key="mode", value="solo"))
    db.commit()


def fold_codes(report: dict) -> list[dict]:
    """A fold's report as the new version's note codes (words.note_text writes them in the reader's language)."""
    return [{"code": "folded", "fabric": report["from"]} if report["from"] else {"code": "folded_empty"},
            *([{"code": "fold_site", "fabric": report["from"], **report["site"]}] if report.get("site") else []),
            *({"code": "fold_differed", **d} for d in report["differed"])]


def fold_version(db: Session, profile_id: int, version: SettingsVersion) -> SettingsVersion:
    """A version that still holds a list of fabric types, folded into one set of cutting values
    (engine.settings.fold_fabric_types) as the profile's next version, its note naming the fabric type the set came
    from, a change its own tolerance made to the site's, and every value of another that differed. The caller commits. The version folded, and the saved runs that
    point at it, stay as they were saved."""
    data, report = fold_fabric_types(version.data)
    data["note_codes"] = fold_codes(report)
    folded = SettingsVersion(profile_id=profile_id, number=version.number + 1, data=data, created_by="app:fold",
                             note=words.version_note(data["note_codes"], "", "en")[:255])
    db.add(folded)
    db.flush()
    return folded


def fold_old_fabric_types(db: Session) -> None:
    """Once, at start: every profile whose current settings still hold a list of fabric types (a store written before
    Dec 23) gets its one set of cutting values as a new version (fold_version)."""
    for prof in db.scalars(select(Profile)).all():
        version = current_version(db, prof.id)
        if version is not None and "fabric_types" in (version.data or {}):
            fold_version(db, prof.id, version)
    db.commit()


def get_mode(db: Session) -> str:
    row = db.get(Config, "mode")
    return row.value if row else "solo"


def set_mode(db: Session, mode: str) -> None:
    row = db.get(Config, "mode")
    if row:
        row.value = mode
    else:
        db.add(Config(key="mode", value=mode))


def current_version(db: Session, profile_id: int) -> SettingsVersion | None:
    return db.scalar(select(SettingsVersion).where(SettingsVersion.profile_id == profile_id)
                     .order_by(SettingsVersion.number.desc()).limit(1))
