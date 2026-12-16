"""Runs, settings versions and what each role may see. The routes in api.py call these; the engine stays pure."""

from __future__ import annotations

import copy
import math

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import Who
from .engine.calc import InputError, calculate
from .engine.settings import legal_hours_per_week, load_seed, values
from .store import LastInputs, Profile, Result, SettingsVersion, current_version

RUN_CHOICES = {"overproduction_allowed", "ticketing", "optimize", "horizon_days"}
CHOICE_DEFAULTS = {"overproduction_allowed": False, "ticketing": "stack", "optimize": "fewest_spreads", "horizon_days": 1}
LINE_FIELDS = {"item", "size", "color", "fabric_type", "quantity", "pieces_per_marker", "marker_length_yd",
               "yd_per_piece", "new_marker", "panels", "perimeter_in", "drill_holes", "allow_grouping",
               "overproduction_pct"}
NULLABLE_SITE = {"hours_per_week", "marker_making_min"}
NULLABLE_FABRIC = {"overproduction_pct"}
WHOLE_SITE = {"plan_year", "tables", "plotters"}
WHOLE_FABRIC = {"max_plies"}


def _id(value) -> int:
    """A record id from a request body; anything that isn't a whole number finds no record."""
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _profile(db: Session, profile_id: int) -> tuple[Profile, SettingsVersion]:
    prof = db.get(Profile, profile_id)
    version = current_version(db, profile_id) if prof else None
    if prof is None or version is None:
        raise HTTPException(404, "No such site profile")
    return prof, version


def seed_profile(name: str) -> dict:
    seed = load_seed()["site_profiles"]
    return next((p for p in seed if p["name"] == name), seed[0])


# ----- what a role may see -------------------------------------------------------------------------------------------

def settings_view(version: SettingsVersion, prof: Profile, person: Who) -> dict:
    data = copy.deepcopy(version.data)
    if not person.configurator:
        data["settings"] = {k: v for k, v in data["settings"].items() if not v.get("cost")}
    return {"profile": {"id": prof.id, "name": prof.name}, "version": version.number,
            "created_by": version.created_by, "created_at": version.created_at, "note": version.note,
            "editable": person.configurator, "settings": data["settings"], "fabric_types": data["fabric_types"]}


def result_view(row: Result, person: Who, profile_name: str, version_number: int) -> dict:
    output = copy.deepcopy(row.output)
    changes = row.one_run_changes
    differs = row.differs_from_default
    if not person.configurator:
        output.pop("cost", None)
        changes = [c for c in changes if not c.get("cost")]
        differs = [d for d in differs if not d.get("cost")]
    return {"id": row.id, "name": row.name, "created_at": row.created_at, "created_by": row.created_by,
            "profile": profile_name, "settings_version": version_number, "inputs": row.inputs,
            "one_run_changes": changes, "differs_from_default": differs, "output": output,
            "shows_cost": person.configurator}


# ----- runs ----------------------------------------------------------------------------------------------------------

def _check_number(name: str, value, *, nullable: bool, whole: bool, label: str) -> float | int | None:
    if value is None or value == "":
        if nullable:
            return None
        raise HTTPException(422, f"{label} is missing")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise HTTPException(422, f"{label} must be a number") from None
    if not math.isfinite(number) or number < 0:
        raise HTTPException(422, f"{label} must be zero or more")
    if whole:
        if number != int(number):
            raise HTTPException(422, f"{label} must be a whole number")
        return int(number)
    return number


def _apply_site(entries: dict, changes: dict) -> list[dict]:
    """Apply site changes to settings entries, validating them; returns what changed."""
    changed = []
    for name, value in changes.items():
        if name not in entries:
            raise HTTPException(422, f"Unknown setting: {name}")
        entry = entries[name]
        new = _check_number(name, value, nullable=name in NULLABLE_SITE, whole=name in WHOLE_SITE, label=entry["label"])
        if name in {"shift_hours", "efficiency_pct", "table_length_yd", "crew", "plotters", "tables"} and not new:
            raise HTTPException(422, f"{entry['label']} must be above zero")
        if name == "efficiency_pct" and new > 100:
            raise HTTPException(422, "Efficiency must be 100% or less")
        if new != entry["value"]:
            changed.append({"scope": "site", "name": name, "label": entry["label"], "unit": entry["unit"],
                            "from": entry["value"], "to": new, "cost": bool(entry.get("cost"))})
            entry["value"] = new
            entry["source"] = "entered"
    year = entries["plan_year"]["value"]
    hours = entries["hours_per_week"]["value"]
    if hours is not None and not 0 < hours <= legal_hours_per_week(year):
        raise HTTPException(422, f"Hours per week must be above 0 and no more than the legal maximum for {year} "
                                 f"({legal_hours_per_week(year):g} h)")
    return changed


def _apply_fabric(fabric: dict, changes: dict) -> list[dict]:
    changed = []
    for name, value in changes.items():
        if name == "name" or name not in fabric:
            raise HTTPException(422, f"Unknown fabric setting: {name}")
        entry = fabric[name]
        new = _check_number(name, value, nullable=name in NULLABLE_FABRIC, whole=name in WHOLE_FABRIC,
                            label=f"{fabric['name']}: {entry['label']}")
        if name in {"max_plies", "roll_length_yd", "width_in"} and not new:
            raise HTTPException(422, f"{fabric['name']}: {entry['label']} must be above zero")
        if new != entry["value"]:
            changed.append({"scope": f"fabric:{fabric['name']}", "name": name, "label": f"{fabric['name']}: {entry['label']}",
                            "unit": entry["unit"], "from": entry["value"], "to": new, "cost": False})
            entry["value"] = new
            entry["source"] = "entered"
    return changed


def differs_from_default(data: dict, profile_name: str) -> list[dict]:
    seed = seed_profile(profile_name)
    out = []
    for name, entry in data["settings"].items():
        default = seed["settings"].get(name, {}).get("value")
        if entry["value"] != default:
            out.append({"name": name, "label": entry["label"], "unit": entry["unit"], "default": default,
                        "value": entry["value"], "cost": bool(entry.get("cost"))})
    seed_fabrics = {f["name"]: f for f in seed["fabric_types"]}
    for fabric in data["fabric_types"]:
        base = seed_fabrics.get(fabric["name"])
        for name, entry in fabric.items():
            if name == "name":
                continue
            default = base[name]["value"] if base else None
            if base is None or entry["value"] != default:
                out.append({"name": f"{fabric['name']}.{name}", "label": f"{fabric['name']}: {entry['label']}",
                            "unit": entry["unit"], "default": default, "value": entry["value"], "cost": False})
    return out


def _flags(data: dict, choices: dict) -> list[str]:
    s = data["settings"]
    flags = []
    for name, entry in s.items():
        if not entry.get("estimate"):
            continue
        if name == "marker_making_min" and entry["value"] in (None, 0):
            flags.append("Marker making is off: no value has been set yet")
            continue
        if name == "ticket_per_piece_min" and choices.get("ticketing") != "piece":
            continue
        flags.append(f"{entry['label']} is an estimate until timed ({entry['value']} {entry['unit']})")
    for fabric in data["fabric_types"]:
        if fabric["relaxation_h"]["value"]:
            flags.append(f"{fabric['name']}: relaxation is on ({fabric['relaxation_h']['value']} h per spread)")
    return flags


def run_plan(db: Session, person: Who, body: dict) -> Result:
    if not person.can_run:
        raise HTTPException(403, "A Reader views results; ask a Creator to run the plan")
    prof, version = _profile(db, _id(body.get("profile_id")))
    for key, kind in (("choices", dict), ("one_run", dict), ("lines", list)):
        if body.get(key) is not None and not isinstance(body[key], kind):
            raise HTTPException(422, f"{key} is not readable")
    choices = dict(CHOICE_DEFAULTS)
    for key, value in (body.get("choices") or {}).items():
        if key not in RUN_CHOICES:
            raise HTTPException(422, f"Unknown run choice: {key}")
        choices[key] = value
    if choices["ticketing"] not in ("stack", "piece"):
        raise HTTPException(422, "Ticketing must be per stack or per piece")
    if choices["optimize"] not in ("fewest_spreads", "shortest_lay"):
        raise HTTPException(422, "Optimize must be fewest spreads or shortest lay")
    choices["overproduction_allowed"] = bool(choices["overproduction_allowed"])

    lines = []
    for raw in body.get("lines") or []:
        if not isinstance(raw, dict):
            raise HTTPException(422, "An order line is not readable")
        unknown = set(raw) - LINE_FIELDS
        if unknown:
            raise HTTPException(422, f"Unknown order line field: {sorted(unknown)[0]}")
        if raw.get("overproduction_pct") not in (None, "") and not person.configurator:
            raise HTTPException(403, "Only a PowerUser or Admin sets an item's overproduction tolerance")
        lines.append(dict(raw))

    one_run = body.get("one_run") or {}
    for key in ("site", "fabric_types"):
        if one_run.get(key) is not None and not isinstance(one_run[key], dict):
            raise HTTPException(422, f"one_run.{key} is not readable")
    if (one_run.get("site") or one_run.get("fabric_types")) and not person.configurator:
        raise HTTPException(403, "Only a PowerUser or Admin changes a setting, even for one run")
    data = copy.deepcopy(version.data)
    changes = _apply_site(data["settings"], one_run.get("site") or {})
    fabrics_by_name = {f["name"]: f for f in data["fabric_types"]}
    for fname, fchanges in (one_run.get("fabric_types") or {}).items():
        if fname not in fabrics_by_name or not isinstance(fchanges, dict):
            raise HTTPException(422, f"Unknown fabric type: {fname}")
        changes += _apply_fabric(fabrics_by_name[fname], fchanges)

    site = values(data["settings"])
    fabrics = {f["name"]: values({k: v for k, v in f.items() if k != "name"}) for f in data["fabric_types"]}
    try:
        output = calculate(site, fabrics, lines, choices)
    except InputError as err:
        raise HTTPException(422, str(err)) from None
    output["flags"] = _flags(data, choices)

    name = str(body.get("name") or "").strip() or "Untitled order"
    inputs = {"profile_id": prof.id, "lines": lines, "choices": choices, "name": name}
    row = Result(name=name[:120], profile_id=prof.id, settings_version_id=version.id, inputs=inputs,
                 one_run_changes=changes, differs_from_default=differs_from_default(version.data, prof.name),
                 output=output, created_by=person.username)
    db.add(row)
    last = db.get(LastInputs, person.username)
    if last:
        last.inputs = inputs
    else:
        db.add(LastInputs(username=person.username, inputs=inputs))
    db.commit()
    return row


def view_result(db: Session, person: Who, row: Result) -> dict:
    prof = db.get(Profile, row.profile_id)
    version = db.get(SettingsVersion, row.settings_version_id)
    return result_view(row, person, prof.name, version.number)


def list_results(db: Session) -> list[dict]:
    rows = db.scalars(select(Result).order_by(Result.id.desc())).all()
    names = {p.id: p.name for p in db.scalars(select(Profile)).all()}
    return [{"id": r.id, "name": r.name, "created_at": r.created_at, "created_by": r.created_by,
             "profile": names.get(r.profile_id, ""), "quantity": r.output["order"]["quantity"],
             "pieces_cut": r.output["order"]["pieces_cut"]} for r in rows]


# ----- settings ------------------------------------------------------------------------------------------------------

def save_settings(db: Session, person: Who, profile_id: int, body: dict) -> SettingsVersion:
    if not person.configurator:
        raise HTTPException(403, "Only a PowerUser or Admin can change settings")
    _, version = _profile(db, profile_id)
    for key, kind in (("settings", dict), ("fabric_types", dict), ("add_fabric_types", list),
                      ("remove_fabric_types", list)):
        if body.get(key) is not None and not isinstance(body[key], kind):
            raise HTTPException(422, f"{key} is not readable")
    data = copy.deepcopy(version.data)
    changed = _apply_site(data["settings"], body.get("settings") or {})
    fabrics_by_name = {f["name"]: f for f in data["fabric_types"]}
    for fname, fchanges in (body.get("fabric_types") or {}).items():
        if fname not in fabrics_by_name or not isinstance(fchanges, dict):
            raise HTTPException(422, f"Unknown fabric type: {fname}")
        changed += _apply_fabric(fabrics_by_name[fname], fchanges)
    for new in body.get("add_fabric_types") or []:
        name = str(new.get("name") or "").strip() if isinstance(new, dict) else ""
        if not name or name in fabrics_by_name or len(name) > 80:
            raise HTTPException(422, "A new fabric type needs a name of up to 80 characters, not already in the list")
        template = copy.deepcopy(seed_profile("")["fabric_types"][0])
        template["name"] = name
        changed += _apply_fabric(template, {k: v for k, v in new.items() if k != "name"})
        data["fabric_types"].append(template)
        fabrics_by_name[name] = template
        changed.append({"scope": f"fabric:{name}", "name": "name", "label": f"Fabric type {name} added",
                        "unit": "", "from": None, "to": name, "cost": False})
    for name in body.get("remove_fabric_types") or []:
        if not isinstance(name, str) or name not in fabrics_by_name:
            raise HTTPException(422, f"Unknown fabric type: {name}")
        data["fabric_types"] = [f for f in data["fabric_types"] if f["name"] != name]
        changed.append({"scope": f"fabric:{name}", "name": "name", "label": f"Fabric type {name} removed",
                        "unit": "", "from": name, "to": None, "cost": False})
    if not data["fabric_types"]:
        raise HTTPException(422, "Keep at least one fabric type")
    if not changed:
        raise HTTPException(422, "Nothing changed")
    note = "; ".join(c["label"] for c in changed)[:255]
    new_version = SettingsVersion(profile_id=profile_id, number=version.number + 1, data=data,
                                  created_by=person.username, note=note)
    db.add(new_version)
    db.commit()
    return new_version


def add_profile(db: Session, person: Who, body: dict) -> Profile:
    if not person.configurator:
        raise HTTPException(403, "Only a PowerUser or Admin can add a site profile")
    name = str(body.get("name") or "").strip()
    if not name or len(name) > 80 or db.scalar(select(Profile).where(Profile.name == name)):
        raise HTTPException(422, "A site profile needs a name of up to 80 characters, not already in use")
    _, source = _profile(db, _id(body.get("copy_from")))
    row = Profile(name=name[:80])
    db.add(row)
    db.flush()
    db.add(SettingsVersion(profile_id=row.id, number=1, data=copy.deepcopy(source.data), created_by=person.username,
                           note="Copied from another profile"))
    db.commit()
    return row
