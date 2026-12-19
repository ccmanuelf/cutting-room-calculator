"""Solo mode, through the real server: the one person is Admin. Runs, saved results, settings versions, exports."""

import csv
import io
import json

import pytest
from openpyxl import load_workbook

from .pdftext import pdf_text
from .http_client import WORKED_LINE, add_worked_fabric, call, ok, profile_id


def test_solo_mode_needs_no_sign_in_and_is_admin(server) -> None:
    info = ok(server, "GET", "/api/session")
    assert info["mode"] == "solo"
    assert info["signed_in"] is True
    assert info["role"] == "Admin"
    assert info["configurator"] is True
    assert {"year": 2027, "hours": 46.0} in info["legal_hours"]
    assert {"year": 2030, "hours": 40.0} in info["legal_hours"]


def test_two_site_profiles_are_seeded_on_first_run(server) -> None:
    names = [p["name"] for p in ok(server, "GET", "/api/profiles")]
    assert names == ["Site A", "Site B"]


def test_the_worked_example_through_the_app(server) -> None:
    pid = profile_id(server)
    add_worked_fabric(server, pid)
    result = ok(server, "POST", "/api/runs", {"profile_id": pid, "name": "Worked example", "lines": [WORKED_LINE]},
                status=201)
    cap, cost = result["output"]["capacity"], result["output"]["cost"]
    assert result["output"]["counts"]["spreads"] == 2
    assert cap["hours_per_week"] == 46
    assert round(cap["pieces_per_week"]) == 43800
    assert round(cap["pieces_per_hour"]) == 952
    assert round(cost["total"], 2) == 112.79
    assert result["shows_cost"] is True


def test_a_saved_result_is_kept_and_a_rerun_adds_a_new_one(server) -> None:
    pid = profile_id(server)
    add_worked_fabric(server, pid)
    body = {"profile_id": pid, "name": "Rerun check", "lines": [WORKED_LINE]}
    first = ok(server, "POST", "/api/runs", body, status=201)
    second = ok(server, "POST", "/api/runs", body, status=201)
    assert second["id"] != first["id"]
    again = ok(server, "GET", f"/api/runs/{first['id']}")
    assert again["output"] == first["output"]
    listed = [r["id"] for r in ok(server, "GET", "/api/runs")]
    assert first["id"] in listed and second["id"] in listed
    assert ok(server, "GET", "/api/last-inputs")["name"] == "Rerun check"


def test_a_saved_result_has_no_route_to_change_or_delete_it(server) -> None:
    pid = profile_id(server)
    add_worked_fabric(server, pid)
    rid = ok(server, "POST", "/api/runs", {"profile_id": pid, "lines": [WORKED_LINE]}, status=201)["id"]
    for method in ("PUT", "PATCH", "DELETE"):
        code, _, _ = call(server, method, f"/api/runs/{rid}", {"name": "changed"})
        assert code == 405


def test_a_settings_change_makes_a_new_version_and_old_results_keep_theirs(server) -> None:
    pid = profile_id(server, "Site B")
    before = ok(server, "GET", f"/api/profiles/{pid}/settings")
    run_before = ok(server, "POST", "/api/runs", {"profile_id": pid, "lines": [dict(WORKED_LINE, fabric_type="Body")]},
                    status=201)
    after = ok(server, "PUT", f"/api/profiles/{pid}/settings", {"settings": {"crew": 3}})
    assert after["version"] == before["version"] + 1
    assert after["settings"]["crew"]["value"] == 3
    assert after["settings"]["crew"]["source"] == "entered"
    versions = ok(server, "GET", f"/api/profiles/{pid}/versions")
    assert versions[0]["number"] == after["version"]
    assert versions[0]["created_by"] == "solo"
    assert "Crew" in versions[0]["note"]
    kept = ok(server, "GET", f"/api/runs/{run_before['id']}")
    assert kept["settings_version"] == before["version"]
    rerun = ok(server, "POST", "/api/runs", {"profile_id": pid, "lines": [dict(WORKED_LINE, fabric_type="Body")]},
               status=201)
    assert rerun["settings_version"] == after["version"]
    assert {"name": "crew", "default": 2, "value": 3} == {k: rerun["differs_from_default"][0][k]
                                                          for k in ("name", "default", "value")}


def test_hours_per_week_cannot_pass_the_legal_maximum_for_the_plan_year(server) -> None:
    pid = profile_id(server)
    code, _, data = call(server, "PUT", f"/api/profiles/{pid}/settings", {"settings": {"hours_per_week": 47}})
    assert code == 422
    assert "46" in data["detail"]
    lowered = ok(server, "PUT", f"/api/profiles/{pid}/settings", {"settings": {"hours_per_week": 40}})
    assert lowered["settings"]["hours_per_week"]["value"] == 40
    ok(server, "PUT", f"/api/profiles/{pid}/settings", {"settings": {"hours_per_week": None}})


def test_a_one_run_change_is_marked_in_the_result_and_saves_nothing(server) -> None:
    pid = profile_id(server)
    add_worked_fabric(server, pid)
    version = ok(server, "GET", f"/api/profiles/{pid}/settings")["version"]
    result = ok(server, "POST", "/api/runs", {"profile_id": pid, "lines": [WORKED_LINE],
                                              "one_run": {"site": {"hours_per_week": 40}}}, status=201)
    assert round(result["output"]["capacity"]["pieces_per_week"]) == 38087
    assert result["one_run_changes"] == [{"scope": "site", "name": "hours_per_week", "label": "Hours per week",
                                          "unit": "h", "from": None, "to": 40.0, "cost": False}]
    assert ok(server, "GET", f"/api/profiles/{pid}/settings")["version"] == version


def test_a_missing_input_stops_the_run_and_names_it(server) -> None:
    pid = profile_id(server)
    line = dict(WORKED_LINE, fabric_type="Body")
    del line["perimeter_in"]
    code, _, data = call(server, "POST", "/api/runs", {"profile_id": pid, "lines": [line]})
    assert code == 422
    assert data["detail"] == "Row 1: perimeter per piece is missing"


def test_a_new_site_profile_copies_another(server) -> None:
    source = profile_id(server, "Site A")
    made = ok(server, "POST", "/api/profiles", {"name": "Site C", "copy_from": source}, status=201)
    settings = ok(server, "GET", f"/api/profiles/{made['id']}/settings")
    assert settings["version"] == 1
    assert settings["profile"]["name"] == "Site C"


# ----- exports ---------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def saved(server):
    pid = profile_id(server)
    add_worked_fabric(server, pid)
    return ok(server, "POST", "/api/runs", {"profile_id": pid, "name": "Export check", "lines": [WORKED_LINE]},
              status=201)


def test_csv_export_carries_the_same_numbers_and_cost_for_an_admin(server, saved) -> None:
    code, headers, raw = call(server, "GET", f"/api/runs/{saved['id']}/export/csv")
    assert code == 200
    assert "Export-check" in headers["content-disposition"]
    rows = list(csv.reader(io.StringIO(raw.decode())))
    assert ["Pieces a week", "43800", ""] in rows
    assert ["Total", "112.79", "$"] in rows


def test_xlsx_export_has_the_report_sheets_and_live_math(server, saved) -> None:
    code, _, raw = call(server, "GET", f"/api/runs/{saved['id']}/export/xlsx")
    assert code == 200
    book = load_workbook(io.BytesIO(raw))
    assert book.sheetnames[:6] == ["Summary", "Cutting hours and capacity", "Lay plan and marker list",
                                   "Fabric and rolls", "Cost", "Inputs"]
    assert {"Order lines", "Marker request list", "Spreads", "Capacity", "Cost"} <= set(book.sheetnames)
    assert "hours" in book.defined_names and "cost_piece" in book.defined_names
    capacity = {row[0]: row[1] for row in book["Capacity"].iter_rows(values_only=True)}
    assert capacity["Pieces a week"] == 43800


def test_pdf_export_is_the_report(server, saved) -> None:
    code, headers, raw = call(server, "GET", f"/api/runs/{saved['id']}/export/pdf?lang=es&units=metric")
    assert code == 200
    assert headers["content-type"] == "application/pdf"
    text = pdf_text(raw)
    assert "Horas de corte y capacidad" in text and "Anexo: tablas completas" in text


def test_a_run_and_a_preview_carry_the_math(server) -> None:
    pid = profile_id(server)
    view = ok(server, "POST", "/api/preview?lang=es", {"profile_id": pid, "lines": [dict(WORKED_LINE, fabric_type="Body")]})
    assert [s["key"] for s in view["math"]][:2] == ["order", "layplan"]
    assert view["math"][0]["title"] == "Orden"
    assert "id" not in view or view["id"] is None
    code, _, _ = call(server, "POST", "/api/preview?units=furlongs", {"profile_id": pid, "lines": [WORKED_LINE]})
    assert code == 422


def test_the_sample_order_is_served(server) -> None:
    sample = ok(server, "GET", "/api/sample")
    assert sample["lines"][0]["quantity"] == 1378


def test_the_hand_off_file_follows_the_conventions_note_and_carries_no_cost(server, saved) -> None:
    code, _, data = call(server, "GET", f"/api/runs/{saved['id']}/export/json")
    assert code == 200
    assert set(data) == {"format_version", "conventions_version", "calculator", "app_version", "purpose",
                         "created_at", "settings_version", "order", "work_lines", "material_lines", "flags"}
    assert data["format_version"] == 1
    assert data["conventions_version"] == "1.3"
    assert data["calculator"] == "cutting-room"
    assert data["order"] == {"name": "Export check", "quantity": 4800, "unit": "pieces"}
    steps = [w["step"] for w in data["work_lines"]]
    assert len(steps) == len(set(steps))
    minutes = saved["output"]["minutes"]
    by_step = {w["step"]: w["minutes"] for w in data["work_lines"]}
    assert by_step["Spread"] == minutes["spreading"]
    assert by_step["Cut"] == minutes["cutting"]
    assert by_step["Print marker"] == minutes["printing"]
    text = json.dumps(data).lower()
    for word in ("rate", "cost", "$", "112.79"):
        assert word not in text
    for line in data["work_lines"]:
        assert set(line) == {"area", "step", "resource", "driver", "count", "minutes_per_unit", "minutes", "source"}
    for line in data["material_lines"]:
        assert set(line) == {"item", "unit", "quantity", "waste_percent", "source"}


def test_an_unknown_export_kind_is_not_found(server, saved) -> None:
    code, _, _ = call(server, "GET", f"/api/runs/{saved['id']}/export/docx")
    assert code == 404


# The Dec 17 review's bugs, each through the real server.

def test_run_again_keeps_the_one_run_changes(server) -> None:
    """The saved inputs carry the one-run changes, so Run again gives the same answer, not the site's."""
    pid = profile_id(server)
    add_worked_fabric(server, pid)
    one_run = {"site": {"hours_per_week": 40}}
    first = ok(server, "POST", "/api/runs", {"profile_id": pid, "lines": [WORKED_LINE], "one_run": one_run}, status=201)
    saved = ok(server, "GET", f"/api/runs/{first['id']}")
    assert saved["inputs"]["one_run"] == one_run
    again = ok(server, "POST", "/api/runs", saved["inputs"], status=201)
    assert again["output"]["capacity"]["pieces_per_week"] == first["output"]["capacity"]["pieces_per_week"]
    assert again["one_run_changes"] == first["one_run_changes"]


@pytest.mark.parametrize("shifts", [0, 6, 1.5, -1, True])
def test_the_planning_horizon_takes_only_1_to_5_whole_shifts(server, shifts) -> None:
    pid = profile_id(server)
    code, _, data = call(server, "POST", "/api/runs", {"profile_id": pid, "lines": [dict(WORKED_LINE, fabric_type="Body")],
                                                       "choices": {"horizon_shifts": shifts}})
    assert code == 422
    assert data["detail"] == "Planning horizon must be a whole number of shifts, 1 to 5"


def test_the_settings_a_run_used_are_exact_not_rounded(server) -> None:
    pid = profile_id(server)
    result = ok(server, "POST", "/api/runs", {"profile_id": pid, "lines": [dict(WORKED_LINE, fabric_type="Body")]},
                status=201)
    used = {(s["scope"], s["name"]): s["value"] for s in result["settings_used"]}
    assert used[("site", "spread_fixed_min")] == 0.3627
