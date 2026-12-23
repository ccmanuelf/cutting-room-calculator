"""Settings: the legal weekly hours and the seed file of placeholder defaults."""

from __future__ import annotations

import copy
import json
from pathlib import Path

SEED_FILE = Path(__file__).resolve().parents[2] / "seed" / "settings.json"

# Ley Federal del Trabajo, art. 59, second transitory of the 2026 reform: the weekly maximum from 1 January.
# https://www.diputados.gob.mx/LeyesBiblio/ref/lft/LFT_ref52_01may26.pdf (retrieved 2026-12-16)
LEGAL_HOURS = {2027: 46.0, 2028: 44.0, 2029: 42.0}
LEGAL_HOURS_FROM_2030 = 40.0
LEGAL_HOURS_BEFORE_2027 = 48.0


def legal_hours_per_week(plan_year: int) -> float:
    if plan_year >= 2030:
        return LEGAL_HOURS_FROM_2030
    if plan_year < 2027:
        return LEGAL_HOURS_BEFORE_2027
    return LEGAL_HOURS[plan_year]


def load_seed(path: Path = SEED_FILE) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def values(entries: dict) -> dict:
    """The plain values of a settings block whose entries carry value, unit, source and note."""
    return {name: entry["value"] for name, entry in entries.items()}


# ----- one set of cutting values (the owner, Dec 23: no fabric list) -----------------------------------------------
# Until Dec 23 a site kept a list of fabric types, each with these values. Since then the site keeps one set of them
# among its settings, and a fabric is a name typed on the order that groups its lines and selects no value.
CUTTING_KEYS = ("max_plies", "roll_length_yd", "width_in", "end_allowance_in", "relaxation_h", "splice_allowance")

# A fabric type's settings as the seed shipped them until Dec 23, kept so a settings version and a run saved before
# then read as they were saved (their labels, notes and what a missing setting meant).
OLD_FABRIC = {
    "max_plies": {"value": 32, "unit": "count", "label": "Maximum plies", "source": "default",
                  "note": "The fabric's cap on plies per spread; 1 up to 100 or more for thin fabric or a tall-knife "
                          "cutter.", "estimate": False, "cost": False, "group": "site"},
    "roll_length_yd": {"value": 150, "unit": "yd", "label": "Roll length", "source": "default", "note": "",
                       "estimate": False, "cost": False, "group": "site"},
    "width_in": {"value": 60, "unit": "in", "label": "Cuttable width", "source": "default", "note": "",
                 "estimate": False, "cost": False, "group": "site"},
    "end_allowance_in": {"value": 1, "unit": "in", "label": "End allowance at each end of a ply", "source": "default",
                         "note": "1 in at each end, so 2 in per ply.", "estimate": False, "cost": False,
                         "group": "site"},
    "overproduction_pct": {"value": None, "unit": "%", "label": "Overproduction tolerance", "source": "default",
                           "note": "Blank uses the site's.", "estimate": False, "cost": False, "group": "site"},
    "relaxation_h": {"value": 0, "unit": "h/spread", "label": "Relaxation time", "source": "default",
                     "note": "0 means off. Fabric relaxes spread on the table, so its hours count against table hours.",
                     "estimate": False, "cost": False, "group": "site"},
    "splice_allowance": {"value": False, "unit": "on/off", "label": "Splice allowance", "source": "default",
                         "note": "On adds one marker's sets at each roll join, for known markers; off by default.",
                         "estimate": False, "cost": False, "group": "site", "kind": "bool"},
}

# The fabric type whose values become the one set: the sample's (and the seed's first), else the list's first.
FOLD_FROM = "Body"


def _effective(fabric: dict, key: str, site_overproduction):
    """What the engine read for one fabric type: a blank tolerance is the site's, a missing splice allowance off."""
    value = fabric.get(key, {}).get("value") if isinstance(fabric.get(key), dict) else None
    if key == "overproduction_pct":
        return site_overproduction if value is None else value
    if key == "splice_allowance":
        return bool(value)
    return value


def fold_fabric_types(data: dict) -> tuple[dict, dict | None]:
    """A settings version that still holds a list of fabric types, as one set of cutting values. The set takes the
    values of the fabric type named FOLD_FROM if the list has it, else of the first in the list, so an order cut on
    that fabric works out as it did. Its own overproduction tolerance, where it had one, becomes the site's; blank, the
    site's stays. Every other fabric type's value that differs from the set is reported (fabric, setting, value, and
    the set's value), and so is a change its own tolerance makes to the site's ("site": the value, and the site's
    before), for the new version's note. A version with no list comes back as it is, with no report."""
    if "fabric_types" not in data:
        return data, None
    fabrics = [f for f in data.get("fabric_types") or [] if isinstance(f, dict)]
    out = {k: copy.deepcopy(v) for k, v in data.items() if k != "fabric_types"}
    settings = out.setdefault("settings", {})
    if not fabrics:
        return out, {"from": None, "differed": []}
    chosen = next((f for f in fabrics if f.get("name") == FOLD_FROM), fabrics[0])
    site_over = (settings.get("overproduction_pct") or {}).get("value")
    for key in CUTTING_KEYS:
        if isinstance(chosen.get(key), dict):
            settings[key] = copy.deepcopy(chosen[key])
    own = (chosen.get("overproduction_pct") or {}).get("value") if isinstance(chosen.get("overproduction_pct"), dict) \
        else None
    if own is not None and "overproduction_pct" in settings:
        settings["overproduction_pct"] = dict(settings["overproduction_pct"], value=own,
                                              source=chosen["overproduction_pct"].get("source", "entered"))
    differed = []
    for fabric in fabrics:
        if fabric is chosen:
            continue
        for key in (*CUTTING_KEYS, "overproduction_pct"):
            theirs, kept = _effective(fabric, key, site_over), _effective(chosen, key, site_over)
            if theirs != kept:
                differed.append({"fabric": str(fabric.get("name", "")), "name": key, "value": theirs, "kept": kept})
    report = {"from": str(chosen.get("name", "")), "differed": differed}
    if own is not None and "overproduction_pct" in settings and own != site_over:
        report["site"] = {"name": "overproduction_pct", "value": own, "was": site_over}
    return out, report


def cutting_values(site: dict) -> dict:
    """The one set of cutting values from a site's plain setting values: what the engine is given for every fabric an
    order names (service.plan). A fabric selects no value; its name groups its lines."""
    return {key: site[key] for key in CUTTING_KEYS}
