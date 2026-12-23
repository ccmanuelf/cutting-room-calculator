"""A shipped name reads in Spanish on the Spanish page and reports, and stays in English where a person gave another
of the same list that Spanish name (words.name), in every place a run, a settings version or the saved results' list
names it: the flags and warnings, a version's note and the list's profile, not only the settings tables. Since Dec 23
a fabric is a name typed on the order, so the list a fabric's name is checked against is the order's own fabrics.

Second review finding (Dec 23): the flags, the version notes and the saved results' list named the shipped Body
"Cuerpo" beside a person's own "Cuerpo" fabric type, and Site A "Planta A" beside a person's own "Planta A" profile.
"""

from .http_client import call, ok, profile_id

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


def test_a_flag_names_no_fabric_and_a_shipped_name_stays_english_beside_a_typed_cuerpo(server):
    """Since Dec 23 the site has one set of cutting values, so the relaxation flag names no fabric; a fabric is a name
    typed on the order, and the shipped Body keeps its English where a line types "Cuerpo"."""
    pid = relaxing_profile(server, "Relaxing")
    view = spanish(server, "POST", "/api/preview?lang=es", {"profile_id": pid, "lines": [LINE]})
    assert RELAXING in view["output"]["flags"]
    assert [g["group"] for g in view["output"]["bom"]["groups"]] == ["Cuerpo · Navy"]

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
