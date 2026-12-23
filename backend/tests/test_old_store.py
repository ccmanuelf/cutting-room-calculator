"""A store an older version wrote, through the real server: its settings read in today's shape and wording without a
changed value, and every saved result opens and exports in both languages and units, or, where its output misses a
part, opens as an earlier version's result with its numbers as saved.

The shapes are copied from the seed file and the run output as they stood at 7b578cc (Dec 16: the crew named "Crew",
no support crew, no ply floor, fabric types with no splice allowance, max plies 20) and a60e343 (Dec 19: no support
crew, no work hours), and the notes, flags and labels as those versions wrote them, in English.
"""

from __future__ import annotations

import copy
import csv
import io

import pytest
from openpyxl import load_workbook

from app.engine.settings import CUTTING_KEYS, OLD_FABRIC, load_seed
from app.store import LastInputs, Profile, Result, SettingsVersion, make_sessionmaker

from .http_client import call, ok
from .pdftext import pdf_text

LINE = {"item": "Old shirt", "size": "M", "color": "Navy", "fabric_type": "Body", "quantity": 300,
        "pieces_per_marker": 6, "marker_length_yd": 5.0, "perimeter_in": 80}


def dec16_settings() -> dict:
    """Today's seed as the Dec 16 version shipped it (git show 7b578cc:backend/seed/settings.json)."""
    seed = copy.deepcopy(load_seed()["site_profiles"][0])
    settings = seed["settings"]
    del settings["support_crew"], settings["ply_floor"]
    settings["crew"].update(label="Crew", note="")
    settings["plotters"]["note"] = "Two plotters keep six 30 yd tables supplied."
    for key in CUTTING_KEYS:  # each fabric type held these until Dec 23
        del settings[key]
    fabrics = []
    for fabric, plies in (("Body", 20), ("Main", 22), ("Lining", 25)):
        f = {"name": fabric, **copy.deepcopy(OLD_FABRIC)}
        del f["splice_allowance"]
        f["max_plies"].update(value=plies, note="")
        fabrics.append(f)
    return {"settings": settings, "fabric_types": fabrics}


def worded_like_dec16() -> dict:
    """Today's values with the Dec 16 wording only: a store that differs from the seed in words, not in values."""
    data = dec16_settings()
    seed = load_seed()["site_profiles"][0]
    data["settings"]["ply_floor"] = copy.deepcopy(seed["settings"]["ply_floor"])
    data["settings"]["support_crew"] = copy.deepcopy(seed["settings"]["support_crew"])
    for f in data["fabric_types"]:  # the values the seed shipped on Dec 22
        f["max_plies"]["value"] = OLD_FABRIC["max_plies"]["value"]
        f["splice_allowance"] = copy.deepcopy(OLD_FABRIC["splice_allowance"])
    vinyl = {"name": "Vinyl or upholstery", **copy.deepcopy(OLD_FABRIC)}
    vinyl["max_plies"]["value"] = 8
    data["fabric_types"].append(vinyl)
    return data


@pytest.fixture(scope="module")
def old(server, site):
    """Writes the older rows into the store the server uses, as the older versions wrote them."""
    db = make_sessionmaker(site.parent / "calculator.sqlite")()
    prof = Profile(name="Old site")
    db.add(prof)
    db.flush()
    v1 = SettingsVersion(profile_id=prof.id, number=1, data=dec16_settings(), created_by="seed",
                         note="Loaded from the seed file")
    db.add(v1)
    db.flush()
    v2 = SettingsVersion(profile_id=prof.id, number=2, data=dec16_settings(), created_by="solo", note="Crew; Plotters")
    db.add(v2)
    worded = Profile(name="Worded")
    db.add(worded)
    db.flush()
    db.add(SettingsVersion(profile_id=worded.id, number=1, data=worded_like_dec16(), created_by="seed", note=""))
    db.commit()

    # A run worked out today, then cut back to the shape each earlier version saved.
    today = ok(server, "POST", "/api/preview", {"profile_id": 1, "lines": [LINE], "choices": {"ticketing": "piece"}})
    output = today["output"]
    output["flags"] = ["Ticketing per piece is an estimate until timed (0.014 min/piece)",
                       "Body: relaxation is on (2 h per spread)"]
    output["warnings"] = ["Row 1: the lay (12.06 yd) is longer than the table (12 yd)"]
    dec19 = copy.deepcopy(output)
    for key in ("support_crew", "support_hours", "support_hours_per_shift", "shifts_support", "work_hours"):
        del dec19["capacity"][key]
    for key in ("cutting_crew", "support_crew"):
        del dec19["minutes"][key]
    dec16 = copy.deepcopy(output)
    del dec16["markers"], dec16["capacity"]["cutting_hours"]
    no_bottleneck = copy.deepcopy(output)
    del no_bottleneck["capacity"]["bottleneck"]
    changes = [{"scope": "site", "name": "crew", "label": "Crew", "unit": "people", "from": 2, "to": 3, "cost": False}]
    differs = [{"name": "crew", "label": "Crew", "unit": "people", "default": 2, "value": 3, "cost": False}]
    inputs = {"profile_id": prof.id, "lines": [LINE], "choices": {"horizon_days": 1, "ticketing": "piece"},
              "name": "Untitled order", "one_run": {"site": {"crew": 3}}}
    ids = {}
    for key, out in (("dec19", dec19), ("dec16", dec16), ("no_bottleneck", no_bottleneck)):
        row = Result(name="Untitled order", profile_id=prof.id, settings_version_id=v2.id, inputs=inputs,
                     one_run_changes=changes, differs_from_default=differs, output=out, created_by="solo")
        db.add(row)
        db.flush()
        ids[key] = row.id
    db.merge(LastInputs(username="solo", inputs=inputs))
    db.commit()
    db.close()
    return {"profile": prof.id, "worded": worded.id, "runs": ids, "inputs": inputs}


def test_older_settings_read_in_todays_shape_without_a_changed_value(server, old):
    view = ok(server, "GET", f"/api/profiles/{old['profile']}/settings")
    s = view["settings"]
    assert (s["crew"]["label"], s["crew"]["note"]) == ("Cutting crew", "Spreads, loads rolls and cuts.")
    assert s["plotters"]["note"] == load_seed()["site_profiles"][0]["settings"]["plotters"]["note"]
    assert s["crew"]["value"] == 2
    # Dec 23: the fabric types folded into one set of cutting values, Body's, as a new version (store.fold_version).
    assert "fabric_types" not in view and view["version"] == 3 and view["created_by"] == "app:fold"
    assert s["max_plies"]["value"] == 20  # Body's stored value
    assert s["splice_allowance"]["value"] is False  # missing, so off: what the engine read
    assert s["max_plies"]["note"].startswith("The cap on plies per spread, for every fabric")
    assert ok(server, "GET", f"/api/profiles/{old['profile']}/settings")["version"] == 3  # folded once


def test_rewording_alone_lists_no_setting_that_differs(server, old):
    view = ok(server, "POST", "/api/preview", {"profile_id": old["worded"], "lines": [LINE]})
    assert view["differs_from_default"] == []


def test_an_older_version_note_reads_in_todays_words_in_both_languages(server, old):
    assert [v["note"] for v in ok(server, "GET", f"/api/profiles/{old['profile']}/versions")] == \
        ["One set of cutting values, from fabric type Body; Main differed: Maximum plies 22, now 20; Lining differed: "
         "Maximum plies 25, now 20", "Cutting crew; Plotters", "Loaded from the seed file"]
    status, _, data = call(server, "GET", f"/api/profiles/{old['profile']}/versions", language="es")
    assert [v["note"] for v in data] == ["Un solo juego de valores de corte, del tipo de tela Cuerpo; Principal era "
                                         "distinto: Máximo de capas 22, ahora 20; Forro era distinto: Máximo de capas "
                                         "25, ahora 20", "Cuadrilla de corte; Plotters", "Cargado del archivo inicial"]


def test_a_note_longer_than_its_column_reads_whole_in_spanish(server):
    pid = ok(server, "POST", "/api/profiles", {"name": "Long note", "copy_from": 1}, status=201)["id"]
    changes = {k: 3 for k in ("tables", "plotters", "shift_hours", "spread_fixed_min", "spread_per_yd_min",
                              "roll_loading_min", "cut_min_per_in", "drill_min_per_hole", "bundling_min",
                              "numbering_min", "racking_min", "ply_floor", "plotter_min_per_yd")}
    ok(server, "PUT", f"/api/profiles/{pid}/settings", {"settings": changes})
    status, _, data = call(server, "GET", f"/api/profiles/{pid}/versions", language="es")
    note = data[0]["note"]
    assert len(note) > 255 and note.endswith("Velocidad del plotter") and "Plotters" in note
    assert data[1]["note"] == "Copiado de otro perfil"


@pytest.mark.parametrize("lang", ["en", "es"])
@pytest.mark.parametrize("units", ["us", "metric"])
def test_every_older_result_opens_and_exports(server, old, lang, units):
    runs = old["runs"]
    for key, run_id in runs.items():
        view = ok(server, "GET", f"/api/runs/{run_id}?lang={lang}&units={units}")
        assert view["older"] is (key != "dec19"), key
        assert view["name"] == ("Orden sin nombre" if lang == "es" else "Untitled order")
        for kind in ("csv", "xlsx", "pdf", "json"):
            status, _, _ = call(server, "GET", f"/api/runs/{run_id}/export/{kind}?lang={lang}&units={units}")
            assert status == (200 if key == "dec19" else 409), (key, kind)
    view = ok(server, "GET", f"/api/runs/{runs['dec19']}?lang={lang}&units={units}")
    assert view["output"]["capacity"]["support_crew"] == 0  # the value its numbers were worked out with
    assert view["math"]
    if lang == "es":
        assert view["one_run_changes"][0]["label"] == "Cuadrilla de corte"
        assert view["output"]["flags"] == ["Etiquetado por pieza: estimado hasta medirlo (0.014 min/pieza)",
                                           "Cuerpo: el reposo está encendido (2 h por tendido)"]
        assert view["output"]["warnings"] == ["Fila 1: el tendido (12.06 yd) es más largo que la mesa (12 yd)"]
        splice = {r["label"]: r for r in view["settings_used"]}["Cuerpo: Margen de empalme"]
        assert (splice["value"], splice["source"]) == (False, "earlier")
    else:
        assert view["one_run_changes"][0]["label"] == "Cutting crew"


def test_an_older_result_exports_in_spanish_with_todays_words(server, old):
    run_id = old["runs"]["dec19"]
    status, headers, raw = call(server, "GET", f"/api/runs/{run_id}/export/csv?lang=es")
    assert status == 200 and "Orden-sin-nombre" in headers["content-disposition"]
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8"))))
    text = "\n".join(",".join(r) for r in rows)
    assert "Cuerpo: Margen de empalme,no" in text
    assert "Crew" not in text and "estimate" not in text
    book = load_workbook(io.BytesIO(call(server, "GET", f"/api/runs/{run_id}/export/xlsx?lang=es")[2]))
    assert "Avisos y advertencias" in book.sheetnames
    pdf = pdf_text(call(server, "GET", f"/api/runs/{run_id}/export/pdf?lang=es")[2])
    assert "Cuadrilla de corte" in pdf and "Untitled" not in pdf
    handoff = ok(server, "GET", f"/api/runs/{run_id}/export/json?lang=es")
    assert handoff["order"]["name"] == "Untitled order"
    # The hand-off file is read by another app and stays in English by design, its file name too.
    assert 'filename="Untitled-order-' in call(server, "GET", f"/api/runs/{run_id}/export/json?lang=es")[1][
        "content-disposition"]
    assert handoff["flags"][0] == "Ticketing per piece is an estimate until timed (0.014 min/piece)"


def test_an_older_result_names_its_fabric_types_as_before(server, old):
    """A run saved before Dec 23 cut on the site's fabric types, so their shipped names read in Spanish as they did
    (words.fabric_names); a fabric on an order since then is a label as typed (the separate review, Dec 23)."""
    run_id = old["runs"]["dec19"]
    view = ok(server, "GET", f"/api/runs/{run_id}?lang=es")
    assert [g["group"] for g in view["output"]["bom"]["groups"]] == ["Cuerpo · Navy"]
    assert [ln["fabric_type"] for ln in view["output"]["lines"]] == ["Cuerpo"]
    csv_text = call(server, "GET", f"/api/runs/{run_id}/export/csv?lang=es")[2].decode("utf-8-sig")
    assert "Cuerpo · Navy" in csv_text and "Body" not in csv_text
    english = ok(server, "GET", f"/api/runs/{run_id}?lang=en")
    assert [g["group"] for g in english["output"]["bom"]["groups"]] == ["Body · Navy"]


def test_older_last_inputs_run_again(server, old):
    body = ok(server, "GET", "/api/last-inputs")
    assert body["choices"]["horizon_days"] == 1
    view = ok(server, "POST", "/api/preview", body)
    assert view["output"]["capacity"]["horizon_shifts"] == 1
    # A one-run change to a setting the older store lacked works on its backfilled entry.
    spliced = dict(body, one_run={"fabric_types": {"Body": {"splice_allowance": True}}})
    assert ok(server, "POST", "/api/preview", spliced)["one_run_changes"][0]["to"] is True


def test_the_saved_list_names_a_blank_order_in_the_page_language(server, old):
    status, _, rows = call(server, "GET", "/api/runs", language="es")
    mine = [r for r in rows if r["id"] in old["runs"].values()]
    assert {r["name"] for r in mine} == {"Orden sin nombre"}
