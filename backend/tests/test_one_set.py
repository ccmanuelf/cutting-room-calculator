"""One set of cutting values (the owner, Dec 23: "Fabric list? Are your serious?"; to the plan, "Yes, send the fix").

The site keeps one set of cutting values (maximum plies, roll length, cuttable width, end allowance, relaxation, splice
allowance and the overproduction tolerance) among its settings, and no list of fabrics. A fabric is a name typed on the
order: it is a label on the order and every export, and it groups the order's lines, so two fabric names never share a
spread and each gets its own roll count ("Keep them apart"); it never selects a value. A store saved with fabric types
folds, once, into one set taken from Body (else the first in its list), and its runs keep what they used.
"""

from __future__ import annotations

import copy

import pytest

from app.engine.settings import CUTTING_KEYS, OLD_FABRIC, fold_fabric_types, load_seed
from app.store import Profile, SettingsVersion, current_version, make_sessionmaker

from .http_client import call, ok, profile_id

LINE = {"item": "Tee", "size": "M", "color": "Navy", "fabric_type": "Denim 12 oz", "quantity": 900,
        "pieces_per_marker": 6, "marker_length_yd": 5.0, "perimeter_in": 80}


def old_fabric(name: str, **values) -> dict:
    f = {"name": name, **copy.deepcopy(OLD_FABRIC)}
    for key, value in values.items():
        f[key]["value"] = value
    return f


def old_data(*fabrics) -> dict:
    settings = copy.deepcopy(load_seed()["site_profiles"][0]["settings"])
    for key in CUTTING_KEYS:
        del settings[key]
    return {"settings": settings, "fabric_types": list(fabrics)}


# ----- the fold ------------------------------------------------------------------------------------------------------

def test_the_fold_takes_body_and_reports_every_value_that_differed():
    data, report = fold_fabric_types(old_data(old_fabric("Main", max_plies=22), old_fabric("Body", max_plies=20),
                                              old_fabric("Vinyl", max_plies=8, splice_allowance=True)))
    assert "fabric_types" not in data
    assert data["settings"]["max_plies"]["value"] == 20
    assert data["settings"]["splice_allowance"]["value"] is False
    assert report == {"from": "Body", "differed": [
        {"fabric": "Main", "name": "max_plies", "value": 22, "kept": 20},
        {"fabric": "Vinyl", "name": "max_plies", "value": 8, "kept": 20},
        {"fabric": "Vinyl", "name": "splice_allowance", "value": True, "kept": False}]}


def test_the_fold_takes_the_first_fabric_type_without_body_and_its_own_tolerance_becomes_the_sites():
    data, report = fold_fabric_types(old_data(old_fabric("Shell", overproduction_pct=5, roll_length_yd=90),
                                              old_fabric("Lining")))
    assert report["from"] == "Shell"
    assert data["settings"]["roll_length_yd"]["value"] == 90
    assert data["settings"]["overproduction_pct"]["value"] == 5
    # Lining's blank tolerance meant the site's 3 %, which differs from the 5 % the set keeps.
    assert {"fabric": "Lining", "name": "overproduction_pct", "value": 3, "kept": 5} in report["differed"]


def test_the_fold_note_names_a_change_to_the_sites_tolerance():
    """The separate review (Dec 23): the chosen fabric type's own tolerance became the site's (3 to 5 %) and the note
    named only the other fabric types' differences."""
    from app import words
    from app.store import fold_codes
    _, report = fold_fabric_types(old_data(old_fabric("Shell", overproduction_pct=5), old_fabric("Pocketing")))
    assert report["site"] == {"name": "overproduction_pct", "value": 5, "was": 3}
    codes = fold_codes(report)
    assert codes[1] == {"code": "fold_site", "fabric": "Shell", "name": "overproduction_pct", "value": 5, "was": 3}
    assert words.version_note(codes, "", "en") == (
        "One set of cutting values, from fabric type Shell; Overproduction tolerance for the site: 3 %, now 5 %, from "
        "fabric type Shell; Pocketing differed: Overproduction tolerance 3 %, now 5 %")
    assert words.version_note(codes, "", "es") == (
        "Un solo juego de valores de corte, del tipo de tela Shell; Tolerancia de sobreproducción de la planta: 3 %, "
        "ahora 5 %, del tipo de tela Shell; Pocketing era distinto: Tolerancia de sobreproducción 3 %, ahora 5 %")
    # A tolerance equal to the site's, or blank (the site's), changes nothing and the note says nothing of it.
    for own in (3, None):
        _, report = fold_fabric_types(old_data(old_fabric("Body", overproduction_pct=own)))
        assert "site" not in report and all(c["code"] != "fold_site" for c in fold_codes(report))


def test_fabric_types_that_all_hold_the_same_values_fold_without_a_difference():
    data, report = fold_fabric_types(old_data(old_fabric("Body"), old_fabric("Main"), old_fabric("Lining")))
    assert report == {"from": "Body", "differed": []}
    assert {k: data["settings"][k]["value"] for k in CUTTING_KEYS} == \
        {k: OLD_FABRIC[k]["value"] for k in CUTTING_KEYS}


def test_a_version_with_no_fabric_types_is_left_as_it_is():
    data = {"settings": {"crew": {"value": 2}}}
    assert fold_fabric_types(data) == (data, None)


def test_a_store_saved_with_fabric_types_folds_once_at_start(tmp_path):
    path = tmp_path / "old.sqlite"
    db = make_sessionmaker(path)()
    prof = Profile(name="Before Dec 23")
    db.add(prof)
    db.flush()
    db.add(SettingsVersion(profile_id=prof.id, number=1, created_by="seed", note="",
                           data=old_data(old_fabric("Body"), old_fabric("Vinyl or upholstery", max_plies=8))))
    db.commit()
    db.close()
    for _ in range(2):  # a second start folds nothing more
        db = make_sessionmaker(path)()
        version = current_version(db, prof.id)
        db.close()
    assert (version.number, version.created_by) == (2, "app:fold")
    assert "fabric_types" not in version.data and version.data["settings"]["max_plies"]["value"] == 32
    assert version.data["note_codes"] == [
        {"code": "folded", "fabric": "Body"},
        {"code": "fold_differed", "fabric": "Vinyl or upholstery", "name": "max_plies", "value": 8, "kept": 32}]
    assert version.note == "One set of cutting values, from fabric type Body; Vinyl or upholstery differed: Maximum " \
                           "plies 8, now 32"


# ----- typed fabric names --------------------------------------------------------------------------------------------

def test_two_typed_fabric_names_never_share_a_spread_and_each_gets_its_rolls(server):
    pid = profile_id(server)
    lines = [LINE, dict(LINE, fabric_type="Pocketing"), dict(LINE, size="L")]
    view = ok(server, "POST", "/api/preview", {"profile_id": pid, "lines": lines})
    groups = view["output"]["bom"]["groups"]
    assert [g["group"] for g in groups] == ["Denim 12 oz · Navy", "Pocketing · Navy"]
    assert all(g["roll_length_yd"] == 150 for g in groups)  # the one set, for every fabric
    for spread in view["output"]["spreads"]:
        assert len({lines[item["row"] - 1]["fabric_type"] for item in spread["items"]}) == 1
    alone = ok(server, "POST", "/api/preview", {"profile_id": pid, "lines": [lines[1]]})["output"]["bom"]["groups"]
    assert groups[1]["rolls"] == alone[0]["rolls"]
    assert not any(r["scope"].startswith("fabric:") for r in view["settings_used"])


def test_a_fabric_name_selects_no_value(server):
    pid = profile_id(server)
    out = [ok(server, "POST", "/api/preview", {"profile_id": pid, "lines": [dict(LINE, fabric_type=name)]})["output"]
           for name in ("Denim 12 oz", "Vinyl or upholstery", "Body")]
    for o in out[1:]:
        assert (o["counts"], o["bom"]["rolls"], o["capacity"]["cutting_hours"]) == \
            (out[0]["counts"], out[0]["bom"]["rolls"], out[0]["capacity"]["cutting_hours"])


def test_a_fabric_that_is_not_text_is_refused(server):
    code, _, data = call(server, "POST", "/api/preview", {"profile_id": profile_id(server),
                                                          "lines": [dict(LINE, fabric_type=5)]})
    assert (code, data["detail"]) == (422, "An order line is not readable")


# ----- the one set in Settings ---------------------------------------------------------------------------------------

def test_the_settings_hold_one_set_and_no_fabric_types(server):
    view = ok(server, "GET", f"/api/profiles/{profile_id(server)}/settings")
    assert "fabric_types" not in view
    s = view["settings"]
    assert {k: s[k]["value"] for k in (*CUTTING_KEYS, "overproduction_pct")} == {
        "max_plies": 32, "roll_length_yd": 150, "width_in": 60, "end_allowance_in": 1, "relaxation_h": 0,
        "splice_allowance": False, "overproduction_pct": 3}
    assert {s[k]["group"] for k in (*CUTTING_KEYS, "overproduction_pct")} == {"cutting"}


@pytest.mark.parametrize("body", [{"fabric_types": {"Body": {"max_plies": 20}}}, {"add_fabric_types": [{"name": "X"}]},
                                  {"remove_fabric_types": ["Body"]}])
def test_a_settings_change_to_a_fabric_type_is_refused(server, body):
    code, _, data = call(server, "PUT", f"/api/profiles/{profile_id(server)}/settings", body)
    assert (code, data["detail"]) == (422, "Settings hold one set of cutting values: there are no fabric types to "
                                           "change")


@pytest.mark.parametrize("change, detail", [({"max_plies": 0}, "Maximum plies must be above zero"),
                                            ({"max_plies": 501}, "Maximum plies must be 500 or less"),
                                            ({"max_plies": 2.5}, "Maximum plies must be a whole number"),
                                            ({"roll_length_yd": 0}, "Roll length must be above zero"),
                                            ({"splice_allowance": 1}, "Splice allowance must be on or off")])
def test_a_cutting_value_is_checked_as_it_was_per_fabric(server, change, detail):
    code, _, data = call(server, "PUT", f"/api/profiles/{profile_id(server, 'Site B')}/settings", {"settings": change})
    assert (code, data["detail"]) == (422, detail)


def test_an_older_one_run_change_by_fabric_applies_to_the_one_set_unless_two_disagree(server):
    pid = profile_id(server)
    view = ok(server, "POST", "/api/preview", {"profile_id": pid, "lines": [LINE],
                                               "one_run": {"fabric_types": {"Body": {"max_plies": 20,
                                                                                    "overproduction_pct": None}}}})
    assert view["one_run_changes"] == [{"scope": "site", "name": "max_plies", "label": "Maximum plies",
                                        "unit": "count", "from": 32, "to": 20, "cost": False}]
    assert view["inputs"]["one_run"] == {"site": {"max_plies": 20}}
    code, _, data = call(server, "POST", "/api/preview?lang=es", {
        "profile_id": pid, "lines": [LINE], "one_run": {"fabric_types": {"Body": {"max_plies": 20},
                                                                         "Main": {"max_plies": 30}}}})
    assert (code, data["detail"]) == (422, "Los cambios de un solo cálculo para dos tipos de tela dan valores "
                                           "distintos a Máximo de capas; la planta tiene un solo juego de valores de "
                                           "corte")
