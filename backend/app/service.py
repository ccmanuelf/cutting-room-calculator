"""Runs, settings versions and what each role may see. The routes in api.py call these; the engine stays pure."""

from __future__ import annotations

import copy
import math

from fastapi import HTTPException
from sqlalchemy import delete, literal, select
from sqlalchemy.orm import Session

from .auth import DEMO_NAME, Who, no_shared_change
from .engine.calc import InputError, Limits, calculate, planning_horizon
from .engine.rounding import plain
from .sample import apply_sample as _apply_sample
from .engine.settings import (CUTTING_KEYS, OLD_FABRIC, cutting_values, fold_fabric_types, legal_hours_per_week, load_seed,
                              values)
from .mathview import show_number
from .store import DemoRun, LastInputs, Profile, Result, SettingsVersion, current_version, fold_version
from . import limits, words

RUN_CHOICES = {"overproduction_allowed", "ticketing", "optimize", "horizon_shifts", "keep_styles_together", "sample"}
CHOICE_DEFAULTS = {"overproduction_allowed": False, "ticketing": "stack", "optimize": "fewest_spreads",
                   "horizon_shifts": 1, "keep_styles_together": True, "sample": False}
LINE_FIELDS = {"line_no", "item", "size", "color", "fabric_type", "quantity", "pieces_per_marker", "marker_length_yd",
               "yd_per_piece", "new_marker", "panels", "perimeter_in", "drill_holes", "allow_grouping",
               "overproduction_pct", "marker"}
MAX_PLIES_LIMIT = 500
NULLABLE_SITE = {"hours_per_week", "marker_making_min"}
WHOLE_SITE = {"plan_year", "tables", "plotters", "ply_floor", "support_crew", "max_plies"}
# The parts of a settings request that held fabric types until Dec 23; the site has one set of cutting values since.
OLD_FABRIC_PARTS = ("fabric_types", "add_fabric_types", "remove_fabric_types")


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
    if "fabric_types" in (version.data or {}):
        # Settings saved with fabric types after this server started (store.fold_old_fabric_types folds the rest at
        # start): folded once, into a new version, before anything reads them.
        version = fold_version(db, prof.id, version)
        db.commit()
    return prof, version


def seed_profile(name: str) -> dict:
    seed = load_seed()["site_profiles"]
    return next((p for p in seed if p["name"] == name), seed[0])


# What the seed file says about a setting besides its value: shipped wording and how it is shown. A person changes
# values alone through this app's routes (save_settings, add_profile), so an older store reads these as today's seed.
SHIPPED_FIELDS = ("label", "note", "unit", "estimate", "cost", "kind", "group")


def _refreshed(stored: dict, seed_entry: dict) -> dict:
    return {**stored, **{k: copy.deepcopy(seed_entry[k]) for k in SHIPPED_FIELDS if k in seed_entry},
            "note": seed_entry.get("note", "")}


def complete(data: dict, profile_name: str, saved_output: dict | None = None) -> dict:
    """A settings version as today's seed file shapes it, without changing a stored value: a setting the version
    lacks (the support crew came on Dec 22, a fabric type's splice allowance on Dec 19) gets the seed's entry, and
    every setting the seed knows takes the seed's label, note, unit and marks (the crew became the cutting crew on
    Dec 22). A saved run worked out before a setting existed reads it as the value its numbers were worked out with (a
    support crew of 0, the splice allowance off), marked as from before that setting, so its math and its settings used
    still match it.

    Since Dec 23 the site keeps one set of cutting values (the owner: no fabric list). Read for a run or the settings
    page, a version that still holds fabric types is folded into that set (engine.settings.fold_fabric_types). Read for
    a run saved before then, it keeps its fabric types, each with its name and values, so the run shows what it used."""
    if saved_output is None:
        data, _ = fold_fabric_types(data)
    old = "fabric_types" in data
    seed_prof = seed_profile(profile_name)
    seed = seed_prof["settings"]
    settings = data["settings"]
    out = {}
    for name, entry in seed.items():
        if name in settings:
            out[name] = _refreshed(settings[name], entry)
        elif old and name in CUTTING_KEYS:
            continue  # held by the run's fabric types
        else:
            out[name] = copy.deepcopy(entry)
            if name == "support_crew" and saved_output is not None:
                # The value the run was worked out with: its own, or 0 for a run from before the support crew.
                out[name]["value"] = saved_output.get("capacity", {}).get("support_crew", 0)
                out[name]["source"] = "earlier"
    out.update({k: v for k, v in settings.items() if k not in out})
    data["settings"] = out
    if old:
        fabrics = []
        for fabric in data["fabric_types"]:
            shaped = {"name": fabric["name"]}
            for key, entry in OLD_FABRIC.items():
                if key in fabric:
                    shaped[key] = _refreshed(fabric[key], entry)
                else:
                    shaped[key] = copy.deepcopy(entry)  # the splice allowance (Dec 19): off, as the engine read it
                    shaped[key]["source"] = "earlier"
            shaped.update({k: v for k, v in fabric.items() if k not in shaped})
            fabrics.append(shaped)
        data["fabric_types"] = fabrics
    return data


# ----- what a role may see -------------------------------------------------------------------------------------------

def settings_view(version: SettingsVersion, prof: Profile, person: Who) -> dict:
    data = complete(copy.deepcopy(version.data), prof.name)
    if not person.configurator:
        data["settings"] = {k: v for k, v in data["settings"].items() if not v.get("cost")}
    return {"profile": {"id": prof.id, "name": prof.name}, "version": version.number,
            "created_by": version.created_by, "created_at": version.created_at, "note": version.note,
            # The public demo shows every setting a PowerUser sees, read-only: a change is for one run only.
            "editable": person.configurator and not person.visitor, "settings": data["settings"]}


def settings_used(data: dict, changes: list[dict], configurator: bool) -> list[dict]:
    """Every setting the run used, exact (never rounded: the Dec 17 review found 0.3627 shown as 0.36), with its
    source and whether this run changed it (the sample's own plies included). Rates and costs only for PowerUser and
    Admin. A run saved before Dec 23 lists its fabric types' settings after the site's."""
    changed = {(c["scope"], c["name"]) for c in changes}
    rows = []
    for name, entry in data["settings"].items():
        if entry.get("cost") and not configurator:
            continue
        rows.append({"scope": "site", "name": name, "label": entry["label"], "value": entry["value"],
                     "unit": entry["unit"], "source": entry["source"], "note": entry.get("note", ""),
                     "estimate": bool(entry.get("estimate")), "cost": bool(entry.get("cost")),
                     "kind": entry.get("kind", "number"),
                     "one_run": ("site", name) in changed or ("sample", name) in changed and entry["source"] == "sample"})
    for fabric in data.get("fabric_types", []):
        for name, entry in fabric.items():
            if name == "name":
                continue
            scope = f"fabric:{fabric['name']}"
            rows.append({"scope": scope, "name": name, "label": f"{fabric['name']}: {entry['label']}",
                         "value": entry["value"], "unit": entry["unit"], "source": entry["source"],
                         "note": entry.get("note", ""), "estimate": bool(entry.get("estimate")), "cost": False,
                         "kind": entry.get("kind", "number"),
                         "one_run": (scope, name) in changed or ("sample", name) in changed and entry["source"] == "sample"})
    return rows


def data_for(version: SettingsVersion, changes: list[dict], profile_name: str, output: dict) -> dict:
    """The settings a saved run used: its version with its one-run and sample changes applied again."""
    data = complete(copy.deepcopy(version.data), profile_name, output)
    fabrics = {f["name"]: f for f in data.get("fabric_types", [])}
    for c in changes:
        if c["scope"] == "site" and c["name"] in data["settings"]:
            data["settings"][c["name"]].update(value=c["to"], source="entered")
        elif c["scope"].startswith("fabric:") and c["scope"][7:] in fabrics:
            fabrics[c["scope"][7:]][c["name"]].update(value=c["to"], source="entered")
        elif c["scope"] == "sample":
            fabric = _sample_fabric(c)
            if fabric is None and c["name"] in data["settings"]:
                data["settings"][c["name"]].update(value=c["to"], source="sample")
            elif fabric in fabrics:
                fabrics[fabric][c["name"]].update(value=c["to"], source="sample")
    return data


def _sample_fabric(change: dict) -> str | None:
    """The fabric type a sample change was made on, for a run saved before Dec 23: named in the change, or (before
    that) in its label, "Body: Maximum plies". None since then, when the change is to the one set."""
    if change.get("fabric"):
        return change["fabric"]
    fabric, sep, _ = change.get("label", "").partition(": ")
    return fabric if sep else None


# Every part of a saved run's output that a view or an export reads (after before_the_support_crew fills what a run
# from Dec 19 to 22 lacks). The lists' rows have kept their keys since the Dec 19 rebuild.
OUTPUT_KEYS = {
    "": ("order", "lines", "markers", "spreads", "counts", "bom", "minutes", "capacity", "warnings"),
    "order": ("quantity", "pieces_cut", "lines"),
    "counts": ("spreads", "plies", "stacks", "marker_jobs", "new_markers"),
    "bom": ("groups", "fabric_yd", "fabric_yd_per_piece", "rolls", "marker_yd"),
    "minutes": ("spreading", "roll_loading", "cutting", "handling", "plotter_handling", "marker_making", "printing",
                "crew", "cutting_crew", "support_crew"),
    "capacity": ("crew", "support_crew", "plotters", "tables", "shift_hours", "hours_per_week", "plan_year",
                 "horizon_shifts", "horizon_hours", "cutting_hours", "past_horizon_hours", "extra_shifts", "shifts",
                 "shifts_crew", "shifts_support", "shifts_plotter", "shifts_table", "crew_hours", "support_hours",
                 "plotter_hours", "table_hours", "work_hours", "crew_hours_per_shift", "support_hours_per_shift",
                 "plotter_hours_per_shift", "table_hours_per_shift", "bottleneck", "pieces_per_week",
                 "plies_per_week", "pieces_per_hour", "relaxation_on", "marker_making_on"),
}


def is_current(output: dict) -> bool:
    """A result whose output holds every part the views and exports read. One saved before the Dec 19 rebuild (no
    marker list, no cutting hours), or missing any other part, keeps its numbers as saved, and the page names it and
    offers Run again instead of a full view; this view works out no number again and fills in none."""
    filled = before_the_support_crew(copy.deepcopy(output))
    for section, keys in OUTPUT_KEYS.items():
        part = filled if not section else filled.get(section)
        if not isinstance(part, dict) or any(k not in part for k in keys):
            return False
    return True


def before_the_support_crew(output: dict) -> dict:
    """A run saved before the support crew (Dec 22) was worked out with one crew doing all of it: it reads as a support
    crew of 0, so every view of it gives the numbers it was saved with."""
    cap = output.get("capacity", {})
    m = output.get("minutes", {})
    if "cutting_hours" in cap and "support_crew" not in cap and "crew" in m:
        cap.update(support_crew=0, support_hours_per_shift=0.0, support_hours=0.0, shifts_support=0.0)
        m.update(cutting_crew=m["crew"] + m.get("marker_making", 0.0), support_crew=0.0)
    if "cutting_hours" in cap and "work_hours" not in cap and "crew_hours" in cap:  # before the people section
        cap["work_hours"] = cap["crew_hours"] + cap.get("support_hours", 0.0)
    return output


def _relabel(change: dict) -> dict:
    """A kept change named by today's label for its setting (labels were kept in English as they read at run time;
    the crew became the cutting crew on Dec 22). A label with no setting behind it stays as kept."""
    scope = change.get("scope")
    if scope == "sample":
        fabric = _sample_fabric(change)
        scope = f"fabric:{fabric}" if fabric else "site"
    key = change.get("name", "")
    if scope is None and "." in key:  # differs from default: "crew", or "Body.max_plies"
        fabric, _, key = key.rpartition(".")
        scope = f"fabric:{fabric}"
    scope = scope or "site"
    known = key in (words.SEED_FABRIC if scope.startswith("fabric:") else words.SEED_SITE)
    return change | {"label": words.setting_label(scope, key, "en")} if known else change


def result_view(row: Result, person: Who, profile_name: str, version_number: int, data: dict) -> dict:
    output = before_the_support_crew(copy.deepcopy(row.output))
    changes = [_relabel(c) for c in row.one_run_changes]
    differs = [_relabel(d) for d in row.differs_from_default]
    if not person.configurator:
        output.pop("cost", None)
        changes = [c for c in changes if not c.get("cost")]
        differs = [d for d in differs if not d.get("cost")]
    return {"id": row.id, "name": words.order_name(row.name, "en"), "created_at": row.created_at, "created_by": row.created_by,
            "profile": profile_name, "settings_version": version_number, "inputs": row.inputs,
            "one_run_changes": changes, "differs_from_default": differs, "output": output,
            "settings_used": settings_used(data, row.one_run_changes, person.configurator),
            "shows_cost": person.configurator, "older": not is_current(row.output)}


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


def _check_value(entry: dict, value, *, nullable: bool, whole: bool, label: str):
    """A setting's new value: on/off settings take true or false, every other setting a number."""
    if entry.get("kind") == "bool":
        if not isinstance(value, bool):
            raise HTTPException(422, f"{label} must be on or off")
        return value
    return _check_number("", value, nullable=nullable, whole=whole, label=label)


def _apply_site(entries: dict, changes: dict) -> list[dict]:
    """Apply site changes to settings entries, validating them; returns what changed."""
    changed = []
    for name, value in changes.items():
        if name not in entries:
            raise HTTPException(422, f"Unknown setting: {name}")
        entry = entries[name]
        new = _check_value(entry, value, nullable=name in NULLABLE_SITE, whole=name in WHOLE_SITE, label=entry["label"])
        if name in {"shift_hours", "efficiency_pct", "table_length_yd", "crew", "plotters", "tables", "max_plies",
                    "roll_length_yd", "width_in"} and not new:
            raise HTTPException(422, f"{entry['label']} must be above zero")
        if name == "max_plies" and new > MAX_PLIES_LIMIT:
            raise HTTPException(422, f"{entry['label']} must be {MAX_PLIES_LIMIT} or less")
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
                                 f"({plain(legal_hours_per_week(year))} h)")
    return changed


def differs_from_default(data: dict, profile_name: str) -> list[dict]:
    seed = seed_profile(profile_name)
    out = []
    for name, entry in data["settings"].items():
        default = seed["settings"].get(name, {}).get("value")
        if entry["value"] != default:
            out.append({"name": name, "label": entry["label"], "unit": entry["unit"], "default": default,
                        "value": entry["value"], "cost": bool(entry.get("cost"))})
    return out


def _shown(value) -> str:
    """A setting's value in a message: up to six decimals, no float noise (0.1 + 0.2 reads 0.3)."""
    return show_number(float(value), 6) if isinstance(value, (int, float)) and not isinstance(value, bool) else str(value)


def _flags(data: dict, choices: dict) -> list[str]:
    s = data["settings"]
    flags = []
    for name, entry in s.items():
        if not entry.get("estimate"):
            continue
        if name == "marker_making_min" and entry["value"] in (None, 0):
            flags.append({"code": "marker_making_off"})
            continue
        if name == "ticket_per_piece_min" and choices.get("ticketing") != "piece":
            continue
        flags.append({"code": "estimate", "name": name, "value": _shown(entry["value"]), "unit": entry["unit"]})
    if s["relaxation_h"]["value"]:
        flags.append({"code": "relaxation_on", "value": _shown(s["relaxation_h"]["value"])})
    return flags


def plan(db: Session, person: Who, body: dict, search: bool = True, should_stop=None) -> dict:
    """Checks a run request and works it out, without saving: what both the live answer and a saved run use."""
    if not person.can_run:
        raise HTTPException(403, "A Reader views results; ask a Creator to run the plan")
    prof, version = _profile(db, _id(body.get("profile_id")))
    for key, kind in (("choices", dict), ("one_run", dict), ("lines", list)):
        if body.get(key) is not None and not isinstance(body[key], kind):
            raise HTTPException(422, f"{key} is not readable")
    choices = dict(CHOICE_DEFAULTS)
    given = body.get("choices") or {}
    for key, value in given.items():
        if key == "horizon_days":  # the name saved runs used before the horizon was counted in shifts
            if "horizon_shifts" in given:
                continue
            key = "horizon_shifts"
        if key not in RUN_CHOICES:
            raise HTTPException(422, f"Unknown run choice: {key}")
        choices[key] = value
    if choices["ticketing"] not in ("stack", "piece"):
        raise HTTPException(422, "Ticketing must be per stack or per piece")
    if choices["optimize"] not in ("fewest_spreads", "shortest_lay"):
        raise HTTPException(422, "Optimize must be fewest spreads or shortest lay")
    for key in ("overproduction_allowed", "keep_styles_together", "sample"):
        choices[key] = bool(choices[key])
    try:
        choices["horizon_shifts"] = planning_horizon(choices)
    except InputError as err:
        raise HTTPException(422, str(err)) from None

    lines = [_order_line(raw, person) for raw in body.get("lines") or []]

    one_run = body.get("one_run") or {}
    for key in ("site", "fabric_types"):
        if one_run.get(key) is not None and not isinstance(one_run[key], dict):
            raise HTTPException(422, f"one_run.{key} is not readable")
    site_changes = _one_run_site(one_run)
    if site_changes and not person.configurator:
        raise HTTPException(403, "Only a PowerUser or Admin changes a setting, even for one run")
    one_run = {"site": site_changes} if site_changes else {}
    data = complete(copy.deepcopy(version.data), prof.name)
    changes = _apply_site(data["settings"], site_changes)
    if choices["sample"]:
        changes += _apply_sample(data["settings"], lines)

    site = values(data["settings"])
    # A fabric is a name typed on the order (the owner, Dec 23): it groups its lines into their own spreads and rolls
    # and selects no value, so every fabric the order names is cut with the site's one set of cutting values.
    fabrics = {line["fabric_type"]: cutting_values(site) for line in lines if isinstance(line.get("fabric_type"), str)}
    try:
        output = calculate(site, fabrics, lines, choices, limits.DEMO_LIMITS if person.visitor else Limits(), search, should_stop)
    except InputError as err:
        raise HTTPException(422, str(err)) from None
    # Kept as codes with their values, written in the reader's language when read (words.note_text).
    output["flags"] = _flags(data, choices)
    output["warnings"] = [words.to_code(w) for w in output["warnings"]]
    # Blank is kept blank: the views name it in their language. Cut to the saved result's own column, as the page's
    # field is, so the inputs a rerun sends hold the name the result shows.
    name = str(body.get("name") or "").strip()[:MAX_NAME]
    product = _about(body, "product", "Product or style", MAX_PRODUCT)
    description = _about(body, "description", "Description", MAX_DESCRIPTION)
    # One-run changes are kept with the inputs, so a rerun repeats them (the Dec 17 review found they were dropped).
    inputs = {"profile_id": prof.id, "lines": lines, "choices": choices, "name": name, "product": product,
              "description": description, "one_run": one_run}
    return {"profile": prof, "version": version, "data": data, "inputs": inputs, "name": name, "changes": changes,
            "output": output, "base": complete(copy.deepcopy(version.data), prof.name)}


TEXT_FIELDS = {"item", "size", "color", "fabric_type", "marker"}
FLAG_FIELDS = {"new_marker", "allow_grouping"}
NUMBER_TEXT_LIMIT = 40  # a number sent as text; the page sends numbers


def _order_line(raw, person: Who) -> dict:
    """An order line as it is worked out and kept: the fields the page sends, each a plain value of its kind (text,
    a number or a number as short text, on/off), never a list or an object kept as sent. A marker is kept trimmed, as
    the engine reads it. Values are checked further, row by row, by the engine (calc.normalize_lines)."""
    if not isinstance(raw, dict):
        raise HTTPException(422, "An order line is not readable")
    unknown = set(raw) - LINE_FIELDS
    if unknown:
        raise HTTPException(422, f"Unknown order line field: {sorted(unknown)[0]}")
    line = {}
    for key, value in raw.items():
        if key in FLAG_FIELDS:
            if not isinstance(value, bool):
                raise HTTPException(422, "New marker and grouping on an order line are on or off (true or false)")
        elif key in TEXT_FIELDS:
            if value is not None and not isinstance(value, str):
                raise HTTPException(422, "An order line is not readable")  # a fabric, an item, a marker: typed text
            if key == "marker" and value is not None:
                value = value.strip()
        elif value is not None and (isinstance(value, (bool, dict, list))
                                    or isinstance(value, str) and len(value) > NUMBER_TEXT_LIMIT):
            raise HTTPException(422, "An order line is not readable")
        line[key] = value
    if line.get("overproduction_pct") not in (None, "") and not person.configurator:
        raise HTTPException(403, "Only a PowerUser or Admin sets an item's overproduction tolerance")
    return line


def _one_run_site(one_run: dict) -> dict:
    """A run's one-run setting changes, as site settings. An order saved before Dec 23 kept the cutting values it
    changed under the fabric type they were for; there is one set now, so they apply to it, unless two fabric types
    give one setting different values. A blank tolerance there meant the site's, so it changes nothing."""
    site = dict(one_run.get("site") or {})
    merged: dict = {}
    for changes in (one_run.get("fabric_types") or {}).values():
        if not isinstance(changes, dict):
            raise HTTPException(422, "one_run.fabric_types is not readable")
        for key, value in changes.items():
            if key not in OLD_FABRIC:
                raise HTTPException(422, f"Unknown setting: {key}")
            if key == "overproduction_pct" and value in (None, ""):
                continue
            if key in merged and merged[key] != value:
                label = load_seed()["site_profiles"][0]["settings"][key]["label"]
                raise HTTPException(422, f"One-run changes for two fabric types give {label} different values; the "
                                         "site has one set of cutting values")
            merged[key] = value
    return {**merged, **site}


# What the numbers are for, as the order names it (the owner, Dec 22): optional text that no calculation reads (test_product.py checks no figure changes).
MAX_PRODUCT = 120
MAX_NAME = 120  # store.Result.name
MAX_DESCRIPTION = 240


def _about(body: dict, key: str, label: str, limit: int) -> str:
    """The product or style the order is for, or a line describing it, trimmed, carried into the result and every
    report as typed. One line of text: a line break would break the PDF footer and the sheet headings."""
    value = body.get(key)
    if value is None:
        return ""
    if not isinstance(value, str) or any(ord(ch) < 32 or ord(ch) == 127 for ch in value.strip()):
        raise HTTPException(422, f"{label} is one line of text")
    value = value.strip()
    if len(value) > limit:
        raise HTTPException(422, f"{label} is longer than {limit} characters")
    return value


def preview_view(db: Session, person: Who, body: dict, search: bool = True, should_stop=None) -> dict:
    """The live answer: the same view a saved run gives, worked out on the settings as they are, not saved. With
    `search` off it is the quick plan, which the page shows at once while it asks again for the searched plan."""
    p = plan(db, person, body, search, should_stop)
    row = Result(name=p["name"][:120], profile_id=p["profile"].id, settings_version_id=p["version"].id,
                 inputs=p["inputs"], one_run_changes=p["changes"],
                 differs_from_default=differs_from_default(p["base"], p["profile"].name), output=p["output"],
                 created_by=person.username)
    return result_view(row, person, p["profile"].name, p["version"].number, p["data"])


def run_plan(db: Session, person: Who, body: dict) -> Result:
    p = plan(db, person, body)
    row = Result(name=p["name"][:120], profile_id=p["profile"].id, settings_version_id=p["version"].id,
                 inputs=p["inputs"], one_run_changes=p["changes"],
                 differs_from_default=differs_from_default(p["base"], p["profile"].name), output=p["output"],
                 created_by=person.username)
    db.add(row)
    if person.visitor:
        db.flush()
        db.add(DemoRun(result_id=row.id, visitor=person.visitor))
    last = db.get(LastInputs, person.inputs_key)
    if last:
        last.inputs = p["inputs"]
    else:
        db.add(LastInputs(username=person.inputs_key, inputs=p["inputs"]))
    if person.visitor:
        db.flush()
        trim_demo_store(db, person.visitor)
    db.commit()
    return row


def trim_demo_store(db: Session, visitor: str) -> None:
    """The public demo's store stays bounded: this visitor keeps their newest DEMO_RUNS_PER_VISITOR runs, the demo at
    most DEMO_RUNS_TOTAL runs in all, oldest out, and a visitor with no run left loses their last inputs too (so there
    are never more last inputs than runs). Without the demo nothing is removed."""
    newest_first = select(DemoRun.result_id).order_by(DemoRun.result_id.desc())
    gone = set(db.scalars(newest_first.where(DemoRun.visitor == visitor).offset(limits.DEMO_RUNS_PER_VISITOR)))
    gone |= set(db.scalars(newest_first.offset(limits.DEMO_RUNS_TOTAL)))
    if not gone:
        return
    db.execute(delete(DemoRun).where(DemoRun.result_id.in_(gone)))
    db.execute(delete(Result).where(Result.id.in_(gone)))
    kept = select(literal(f"{DEMO_NAME}:") + DemoRun.visitor)
    db.execute(delete(LastInputs).where(LastInputs.username.startswith(f"{DEMO_NAME}:"),
                                        LastInputs.username.not_in(kept)))


def view_result(db: Session, person: Who, row: Result) -> dict:
    prof = db.get(Profile, row.profile_id)
    version = db.get(SettingsVersion, row.settings_version_id)
    return result_view(row, person, prof.name, version.number, data_for(version, row.one_run_changes, prof.name, row.output))


def owns(db: Session, person: Who, row: Result) -> bool:
    """Whether this person may read a saved run: everyone, except on the public demo, where only its own visitor."""
    if not person.visitor:
        return True
    owner = db.get(DemoRun, row.id)
    return owner is not None and owner.visitor == person.visitor


LISTED_RUNS = 50


def list_results(db: Session, lang: str = "en", visitor: str | None = None) -> list[dict]:
    """The saved results, newest first, with only the columns the list shows: the saved output and inputs stay unread
    (a run's own route reads them). On the public demo, the visitor's newest LISTED_RUNS; local and team list every
    run, so each one can be opened and run again."""
    query = select(Result.id, Result.name, Result.created_at, Result.created_by, Result.profile_id,
                   Result.output[("order", "quantity")].label("quantity"),
                   Result.output[("order", "pieces_cut")].label("pieces_cut"),
                   Result.inputs[("choices", "sample")].label("sample")).order_by(Result.id.desc())
    if visitor:
        query = query.where(Result.id.in_(select(DemoRun.result_id).where(DemoRun.visitor == visitor)))
        query = query.limit(LISTED_RUNS)
    rows = db.execute(query).all()
    names = {p.id: p.name for p in db.scalars(select(Profile)).all()}
    # A run of the sample lists its own name in the language, as it opens (words.sample_word, Dec 23 sweep).
    return [{"id": r.id, "name": words.sample_word(words.order_name(r.name, lang), lang, bool(r.sample)),
             "created_at": r.created_at,
             "created_by": r.created_by, "profile": words.name(names.get(r.profile_id, ""), lang, set(names.values())),
             "quantity": r.quantity, "pieces_cut": r.pieces_cut} for r in rows]


# ----- settings ------------------------------------------------------------------------------------------------------

def save_settings(db: Session, person: Who, profile_id: int, body: dict) -> SettingsVersion:
    no_shared_change(person)
    if not person.configurator:
        raise HTTPException(403, "Only a PowerUser or Admin can change settings")
    prof, version = _profile(db, profile_id)
    if body.get("settings") is not None and not isinstance(body["settings"], dict):
        raise HTTPException(422, "settings is not readable")
    if any(body.get(key) is not None for key in OLD_FABRIC_PARTS):
        raise HTTPException(422, "Settings hold one set of cutting values: there are no fabric types to change")
    data = complete(copy.deepcopy(version.data), prof.name)
    changed = _apply_site(data["settings"], body.get("settings") or {})
    if not changed:
        raise HTTPException(422, "Nothing changed")
    note = "; ".join(c["label"] for c in changed)[:255]
    # The note as codes, written in the reader's language when read; `note` keeps the English, cut to its column.
    data["note_codes"] = [{"code": "changed", "scope": c["scope"], "name": c["name"]} for c in changed]
    new_version = SettingsVersion(profile_id=profile_id, number=version.number + 1, data=data,
                                  created_by=person.username, note=note)
    db.add(new_version)
    db.commit()
    return new_version


def add_profile(db: Session, person: Who, body: dict) -> Profile:
    no_shared_change(person)
    if not person.configurator:
        raise HTTPException(403, "Only a PowerUser or Admin can add a site profile")
    name = str(body.get("name") or "").strip()
    if not name or len(name) > 80 or db.scalar(select(Profile).where(Profile.name == name)):
        raise HTTPException(422, "A site profile needs a name of up to 80 characters, not already in use")
    source_prof, source = _profile(db, _id(body.get("copy_from")))
    row = Profile(name=name[:80])
    db.add(row)
    db.flush()
    data = complete(copy.deepcopy(source.data), source_prof.name)
    data["note_codes"] = [{"code": "copied"}]
    db.add(SettingsVersion(profile_id=row.id, number=1, data=data,
                           created_by=person.username,
                           note="Copied from another profile"))
    db.commit()
    return row
