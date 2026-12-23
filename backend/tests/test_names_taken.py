"""A shipped name reads in Spanish on the Spanish page and reports, and stays in English where a person gave another
of the same list that Spanish name (words.name), in every place a run, a settings version or the saved results' list
names it: the flags and warnings, a version's note and the list's profile, not only the settings tables.

Second review finding (Dec 23): the flags, the version notes and the saved results' list named the shipped Body
"Cuerpo" beside a person's own "Cuerpo" fabric type, and Site A "Planta A" beside a person's own "Planta A" profile.
"""

from .http_client import call, ok, profile_id

LINE = {"item": "Tee", "size": "M", "color": "Navy", "fabric_type": "Body", "quantity": 4800, "pieces_per_marker": 60,
        "marker_length_yd": 8.0, "perimeter_in": 72}
RELAXING = "{}: el reposo está encendido (1 h por tendido)"


def spanish(server, method, path, body=None, status=200):
    code, _, data = call(server, method, path, body, language="es")
    assert code == status, (code, data)
    return data


def relaxing_profile(server, name: str, own_cuerpo: bool) -> int:
    pid = ok(server, "POST", "/api/profiles", {"name": name, "copy_from": profile_id(server)}, status=201)["id"]
    body = {"fabric_types": {"Body": {"relaxation_h": 1}}}
    ok(server, "PUT", f"/api/profiles/{pid}/settings", body | ({"add_fabric_types": [{"name": "Cuerpo"}]} if own_cuerpo else {}))
    return pid


def test_a_flag_names_the_shipped_fabric_in_spanish_unless_a_person_named_theirs_so(server):
    plain = relaxing_profile(server, "Relaxing", own_cuerpo=False)
    flags = spanish(server, "POST", "/api/preview?lang=es", {"profile_id": plain, "lines": [LINE]})["output"]["flags"]
    assert RELAXING.format("Cuerpo") in flags

    own = relaxing_profile(server, "Relaxing, own Cuerpo", own_cuerpo=True)
    flags = spanish(server, "POST", "/api/preview?lang=es", {"profile_id": own, "lines": [LINE]})["output"]["flags"]
    assert RELAXING.format("Body") in flags and RELAXING.format("Cuerpo") not in flags


def test_a_version_note_names_the_shipped_fabric_as_its_settings_do(server):
    plain = relaxing_profile(server, "Noted", own_cuerpo=False)
    assert spanish(server, "GET", f"/api/profiles/{plain}/versions")[0]["note"] == "Cuerpo: Tiempo de reposo"

    own = relaxing_profile(server, "Noted, own Cuerpo", own_cuerpo=True)
    note = spanish(server, "GET", f"/api/profiles/{own}/versions")[0]["note"]
    assert note == "Body: Tiempo de reposo; Tipo de tela Cuerpo agregado"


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
