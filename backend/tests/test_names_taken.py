"""A shipped name reads in Spanish on the Spanish page and reports, and stays in English where a person gave another
of the same list that Spanish name (words.name), in every place a run, a settings version or the saved results' list
names it: the flags and warnings, a version's note and the list's profile, not only the settings tables. Since Dec 23
a fabric is a name typed on the order, a label that stays as typed; a fabric's name reads in Spanish only on the
untouched sample and on a run saved before then (words.fabric_names).

Second review finding (Dec 23): the flags, the version notes and the saved results' list named the shipped Body
"Cuerpo" beside a person's own "Cuerpo" fabric type, and Site A "Planta A" beside a person's own "Planta A" profile.
"""

import io
import json

from openpyxl import load_workbook

from app.sample import sample_order

from .http_client import call, ok, profile_id
from .pdftext import pdf_text

LINE = {"item": "Tee", "size": "M", "color": "Navy", "fabric_type": "Body", "quantity": 4800, "pieces_per_marker": 60,
        "marker_length_yd": 8.0, "perimeter_in": 72}
RELAXING = "El reposo está encendido (1 h por tendido)"


def spanish(server, method, path, body=None, status=200):
    code, _, data = call(server, method, path, body, language="es")
    assert code == status, (code, data)
    return data


def relaxing_profile(server, name: str) -> int:
    pid = ok(server, "POST", "/api/profiles", {"name": name, "copy_from": profile_id(server)}, status=201)["id"]
    ok(server, "PUT", f"/api/profiles/{pid}/settings", {"settings": {"relaxation_h": 1}})
    return pid


def test_a_flag_names_no_fabric_and_a_typed_fabric_stays_as_typed_beside_a_typed_cuerpo(server):
    """Since Dec 23 the site has one set of cutting values, so the relaxation flag names no fabric; a fabric is a name
    typed on the order, a label that stays as typed on the Spanish page too, Body beside "Cuerpo" included."""
    pid = relaxing_profile(server, "Relaxing")
    view = spanish(server, "POST", "/api/preview?lang=es", {"profile_id": pid, "lines": [LINE]})
    assert RELAXING in view["output"]["flags"]
    assert [g["group"] for g in view["output"]["bom"]["groups"]] == ["Body · Navy"]

    two = [LINE, dict(LINE, fabric_type="Cuerpo")]
    view = spanish(server, "POST", "/api/preview?lang=es", {"profile_id": pid, "lines": two})
    assert RELAXING in view["output"]["flags"]
    assert [g["group"] for g in view["output"]["bom"]["groups"]] == ["Body · Navy", "Cuerpo · Navy"]


def test_a_version_note_names_the_setting_of_the_one_set(server):
    pid = relaxing_profile(server, "Noted")
    assert spanish(server, "GET", f"/api/profiles/{pid}/versions")[0]["note"] == "Tiempo de reposo"


def test_the_saved_results_list_names_a_shipped_profile_as_the_result_does(server):
    for name in ("Site A", "Site B"):
        ok(server, "POST", "/api/runs", {"profile_id": profile_id(server, name), "lines": [LINE], "name": name},
           status=201)
    shown = {r["name"]: r["profile"] for r in spanish(server, "GET", "/api/runs")}
    assert shown == {"Site A": "Planta A", "Site B": "Planta B"}

    ok(server, "POST", "/api/profiles", {"name": "Planta A", "copy_from": profile_id(server)}, status=201)
    listed = spanish(server, "GET", "/api/runs")
    assert {r["name"]: r["profile"] for r in listed} == {"Site A": "Site A", "Site B": "Planta B"}
    run = next(r for r in listed if r["name"] == "Site A")
    assert spanish(server, "GET", f"/api/runs/{run['id']}?lang=es")["profile"] == "Site A"


# ----- a typed fabric name is a label as typed, in every language and export (the separate review, Dec 23) -----------

def exported_text(server, run_id: int, lang: str) -> dict[str, str]:
    """Every export of a saved run, as its text: the CSV, every cell of the XLSX, the PDF's text and the hand-off."""
    text = {}
    for kind in ("csv", "xlsx", "pdf", "json"):
        code, _, raw = call(server, "GET", f"/api/runs/{run_id}/export/{kind}?lang={lang}")
        assert code == 200, (kind, code)
        if kind == "csv":
            text[kind] = raw.decode("utf-8-sig")
        elif kind == "xlsx":
            book = load_workbook(io.BytesIO(raw))
            text[kind] = "\n".join(str(c.value) for sheet in book for row in sheet.iter_rows() for c in row
                                   if c.value is not None)
        elif kind == "pdf":
            text[kind] = pdf_text(raw)
        else:
            text[kind] = json.dumps(raw, ensure_ascii=False)
    return text


def test_a_typed_fabric_name_stays_as_typed_on_the_spanish_page_and_every_export(server):
    """Typed "Lining" read "Forro" and typed "Body" "Cuerpo" on the Spanish page and in the Spanish exports, though
    the fabric is a label as typed (settled 44 and 57)."""
    lines = [dict(LINE, fabric_type="Lining"), dict(LINE, fabric_type="Body", color="Black")]
    body = {"profile_id": profile_id(server), "lines": lines, "name": "Typed fabrics"}
    view = spanish(server, "POST", "/api/preview?lang=es", body)
    assert [ln["fabric_type"] for ln in view["output"]["lines"]] == ["Lining", "Body"]
    assert [g["group"] for g in view["output"]["bom"]["groups"]] == ["Lining · Navy", "Body · Black"]
    assert {s["group"] for s in view["output"]["spreads"]} == {"Lining · Navy", "Body · Black"}
    shown = json.dumps(view, ensure_ascii=False)
    assert "Forro" not in shown and "Cuerpo" not in shown
    run = ok(server, "POST", "/api/runs?lang=es", body, status=201)
    for kind, text in exported_text(server, run["id"], "es").items():
        assert "Lining · Navy" in text and "Body · Black" in text, kind
        assert "Forro" not in text and "Cuerpo" not in text, kind


def test_the_untouched_sample_reads_its_fabric_in_spanish_and_sends_it_in_english(server):
    body = sample_order() | {"profile_id": profile_id(server)}
    assert {ln["fabric_type"] for ln in body["lines"]} == {"Body"}
    view = spanish(server, "POST", "/api/preview?lang=es", body)
    assert {ln["fabric_type"] for ln in view["output"]["lines"]} == {"Cuerpo"}
    assert all(g["group"].startswith("Cuerpo · ") for g in view["output"]["bom"]["groups"])
    run = ok(server, "POST", "/api/runs?lang=es", body, status=201)
    text = exported_text(server, run["id"], "es")
    assert "Cuerpo · " in text["csv"] and "Body" not in text["csv"]
    assert "Fabric Body · " in text["json"] and "Cuerpo" not in text["json"]  # the hand-off stays in English
    # Any edit makes the order one's own, and its fabric is then a label as typed.
    own = dict(body, choices=dict(body["choices"], sample=False))
    view = spanish(server, "POST", "/api/preview?lang=es", own)
    assert {ln["fabric_type"] for ln in view["output"]["lines"]} == {"Body"}
