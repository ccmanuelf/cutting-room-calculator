"""Solo mode, through the real server: the one person is Admin. Runs, saved results, settings versions, exports."""

import csv
import io
import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from openpyxl import load_workbook

from app import service, words

from .pdftext import pdf_text
from .http_client import WORKED_LINE, call, ok, profile_id, worked_profile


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
    pid = worked_profile(server, pid)
    result = ok(server, "POST", "/api/runs", {"profile_id": pid, "name": "Worked example", "lines": [WORKED_LINE]},
                status=201)
    cap, cost = result["output"]["capacity"], result["output"]["cost"]
    assert result["output"]["counts"]["spreads"] == 2
    assert cap["hours_per_week"] == 46
    assert round(cap["pieces_per_week"]) == 48846
    assert round(cap["pieces_per_hour"]) == 1062
    assert round(cost["total"], 2) == 112.79
    assert result["shows_cost"] is True


def test_a_saved_result_is_kept_and_a_rerun_adds_a_new_one(server) -> None:
    pid = profile_id(server)
    pid = worked_profile(server, pid)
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
    pid = worked_profile(server, pid)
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
    assert "Cutting crew" in versions[0]["note"]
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
    pid = worked_profile(server, pid)
    version = ok(server, "GET", f"/api/profiles/{pid}/settings")["version"]
    result = ok(server, "POST", "/api/runs", {"profile_id": pid, "lines": [WORKED_LINE],
                                              "one_run": {"site": {"hours_per_week": 40}}}, status=201)
    assert round(result["output"]["capacity"]["pieces_per_week"]) == 42475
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
    pid = worked_profile(server, pid)
    return ok(server, "POST", "/api/runs", {"profile_id": pid, "name": "Export check", "lines": [WORKED_LINE]},
              status=201)


def test_csv_export_carries_the_same_numbers_and_cost_for_an_admin(server, saved) -> None:
    code, headers, raw = call(server, "GET", f"/api/runs/{saved['id']}/export/csv")
    assert code == 200
    assert "Export-check" in headers["content-disposition"]
    rows = list(csv.reader(io.StringIO(raw.decode())))
    assert ["Pieces a week", "48846", ""] in rows
    assert ["Total", "112.79", "$"] in rows


def test_xlsx_export_has_the_report_sheets_and_live_math(server, saved) -> None:
    code, _, raw = call(server, "GET", f"/api/runs/{saved['id']}/export/xlsx")
    assert code == 200
    book = load_workbook(io.BytesIO(raw))
    # The order a cutting room plans in (the owner, Dec 22): the shift, the fabric, the markers, the people, the cost.
    assert book.sheetnames[:7] == ["Summary", "Cutting hours and capacity", "Fabric and rolls",
                                   "Marker list and lay plan", "People and crew hours", "Cost", "Inputs"]
    # The full tables follow the sections, settings and notes last; a table never takes a section's name with a
    # digit after it ("Cost1"), and every name fits a sheet's 31 characters.
    assert book.sheetnames[7:] == ["Capacity", "Fabric and rolls (table)", "Marker request list", "Spreads",
                                   "Order lines", "Minutes", "Cost (table)", "Settings this run used",
                                   "Flags and warnings"]
    spanish = load_workbook(io.BytesIO(call(server, "GET", f"/api/runs/{saved['id']}/export/xlsx?lang=es")[2]))
    assert "Trazos y tendidos" in spanish.sheetnames and "Tela y rollos (tabla)" in spanish.sheetnames
    assert not any(n[-1].isdigit() for n in spanish.sheetnames + book.sheetnames)
    assert all(len(n) <= 31 for n in spanish.sheetnames + book.sheetnames)
    assert "hours" in book.defined_names and "cost_piece" in book.defined_names
    capacity = {row[0]: row[1] for row in book["Capacity"].iter_rows(values_only=True)}
    assert capacity["Pieces a week"] == "=pieces_week"  # a formula on the Inputs sheet (test_xlsx_live works it out)


def test_pdf_export_is_the_report(server, saved) -> None:
    code, headers, raw = call(server, "GET", f"/api/runs/{saved['id']}/export/pdf?lang=es&units=metric")
    assert code == 200
    assert headers["content-type"] == "application/pdf"
    text = pdf_text(raw)
    assert "Horas de corte y capacidad" in text and "Anexo: tablas completas" in text


@pytest.mark.parametrize("lang, title, old, footer", [
    ("en", "Marker list and lay plan", "Lay plan and marker list",
     "Made by Manuel Campos for the manufacturing industry · Page 1"),
    ("es", "Lista de trazos y plan de tendidos", "Plan de tendidos y lista de trazos",
     "Hecho por Manuel Campos para la industria manufacturera · Página 1"),
])
def test_the_pdf_titles_the_markers_first_and_its_footer_says_who_made_it(server, saved, lang, title, old,
                                                                         footer) -> None:
    """The owner's Mac recheck (Dec 23): the section shows the marker list before its lay plan, so its title names them
    in that order; and the owner's footer (Dec 23): "Made by Manuel Campos for the manufacturing industry"."""
    text = pdf_text(call(server, "GET", f"/api/runs/{saved['id']}/export/pdf?lang={lang}")[2])
    assert title in text and old not in text
    assert footer in text and "By Manuel Campos" not in text and "Por Manuel Campos" not in text


def test_the_pdf_footer_fits_its_half_of_the_page_in_both_languages() -> None:
    """The footer's right half holds the author line and the page number; the left half keeps the section's name
    (AC26). The author line with the app's name before it ran past its half, so the app's name stays on the cover."""
    from app import exports, report_kit
    pdf = report_kit._Pdf("")
    pdf.add_page()
    pdf.set_font("Sans", "", 8)
    for w in exports.W.values():
        assert pdf.get_string_width(f'{w["by"]} · {w["page"].format(n=999)}') < pdf.epw / 2


@pytest.mark.parametrize("lang, here, per_piece, one_shift", [
    ("en", "run on this computer", "m per piece", "Fits your 1-shift horizon"),
    ("es", "calculado en esta computadora", "m por pieza", "Cabe en su horizonte de 1 turno ("),
])
def test_a_metric_report_says_meters_one_shift_and_this_computer(server, saved, lang, here, per_piece, one_shift) -> None:
    """The coordinator's review of the samples, Dec 19: solo mode named its run "by solo", a metric report labelled its
    fabric per piece in yards, and Spanish said "1 turnos"."""
    text = pdf_text(call(server, "GET", f"/api/runs/{saved['id']}/export/pdf?lang={lang}&units=metric")[2])
    flat = " ".join(text.split())
    assert here in flat and "by solo" not in flat and "por solo" not in flat
    assert per_piece in flat and " yd per piece" not in flat and " yd por pieza" not in flat
    assert one_shift in flat and not re.search(r"(?<![\d.,])1 (turnos|shifts|rollos|rolls|tendidos|spreads)\b", flat)
    # Settings in the conditions show in metric too: the table's 12 yd is 10.9728 m
    assert "10.9728 m" in flat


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


def test_the_unchanged_sample_plans_at_its_own_40_plies_for_that_run_only(server) -> None:
    """Review finding, Dec 19: the gate behind the sample's 40 plies had no test of its own."""
    pid = profile_id(server)
    sample = ok(server, "GET", "/api/sample")
    version = ok(server, "GET", f"/api/profiles/{pid}/settings")["version"]
    view = ok(server, "POST", "/api/preview", {"profile_id": pid, **sample})
    assert [s["plies"] for s in view["output"]["spreads"]] == [35] * 5
    assert {(c["scope"], c["name"], c["to"]) for c in view["one_run_changes"]} == {("sample", "max_plies", 40)}
    own = ok(server, "POST", "/api/preview", {"profile_id": pid, **sample, "choices": sample["choices"] | {"sample": False}})
    assert max(s["plies"] for s in own["output"]["spreads"]) <= 32
    # A length typed in meters comes back in yards with floating-point noise: still the sample
    metric = [dict(sample["lines"][0], marker_length_yd=8 / 0.9144 * 0.9144 * 8.749 / 8)]
    assert ok(server, "POST", "/api/preview", {"profile_id": pid, **sample, "lines": metric})["one_run_changes"]
    assert ok(server, "GET", f"/api/profiles/{pid}/settings")["version"] == version


def test_a_saved_sample_keeps_its_english_words_and_reads_them_in_spanish_on_display(server) -> None:
    """Second review finding (Dec 23): the Spanish page sent the sample as "Sudadera / Jaspeado", so a saved run
    stored Spanish words that then showed on English pages, reports and the hand-off. The request and the store keep
    the English; the Spanish view and reports show the sample's own words in Spanish."""
    pid = profile_id(server)
    status, _, sample = call(server, "GET", "/api/sample", language="es")
    assert status == 200 and (sample["lines"][0]["item"], sample["lines"][0]["color"]) == ("Sweatshirt", "Heather")
    saved = ok(server, "POST", "/api/runs?lang=es", {"profile_id": pid, **sample}, status=201)
    assert (saved["output"]["lines"][0]["item"], saved["output"]["lines"][0]["color"]) == ("Sudadera", "Jaspeado")
    assert saved["output"]["bom"]["groups"][0]["group"] == "Cuerpo · Jaspeado"
    assert saved["output"]["markers"][0]["items"][0]["style"] == "Sudadera"
    assert (saved["inputs"]["lines"][0]["item"], saved["inputs"]["lines"][0]["color"]) == ("Sweatshirt", "Heather")
    assert (saved["name"], saved["inputs"]["product"]) == ("Orden de muestra", "Sudadera de cuello redondo, estilo S-100")
    english = ok(server, "GET", f"/api/runs/{saved['id']}")
    assert (english["name"], english["inputs"]["product"]) == ("Sample order", "Crew-neck sweatshirt, style S-100")
    # The saved results' list names it as it opens (the owner's Mac sweep, Dec 23: "Sample order" on the Spanish list).
    status, _, listed = call(server, "GET", "/api/runs", language="es")
    assert status == 200 and next(r for r in listed if r["id"] == saved["id"])["name"] == "Orden de muestra"
    status, _, listed = call(server, "GET", "/api/runs", language="en")
    assert next(r for r in listed if r["id"] == saved["id"])["name"] == "Sample order"
    assert (english["output"]["lines"][0]["item"], english["output"]["bom"]["groups"][0]["group"]) == \
        ("Sweatshirt", "Body · Heather")
    handoff = ok(server, "GET", f"/api/runs/{saved['id']}/export/json")
    assert "Sudadera" not in json.dumps(handoff) and "Jaspeado" not in json.dumps(handoff)
    # The same words on an order of a person's own stay as typed in Spanish too.
    own = ok(server, "POST", "/api/preview?lang=es", {"profile_id": pid, **sample, "choices": sample["choices"] | {"sample": False}})
    assert (own["output"]["lines"][0]["item"], own["output"]["lines"][0]["color"]) == ("Sweatshirt", "Heather")
    # Spanish words in the request are an order of the person's own, not the sample.
    spanish = [dict(sample["lines"][0], item="Sudadera", color="Jaspeado")]
    status, _, _ = call(server, "POST", "/api/preview", {"profile_id": pid, **sample, "lines": spanish})
    assert status == 422


def test_the_samples_own_plies_go_on_the_one_set_for_its_run_only(server) -> None:
    """Dec 23: the sample's fabric, Body, is a label that selects nothing, so the sample runs on any profile, its own
    40 plies on the site's one set of cutting values for that run, and the profile's settings stay as they are."""
    pid = ok(server, "POST", "/api/profiles", {"name": "Twenty plies", "copy_from": profile_id(server)}, status=201)["id"]
    ok(server, "PUT", f"/api/profiles/{pid}/settings", {"settings": {"max_plies": 20}})
    version = ok(server, "GET", f"/api/profiles/{pid}/settings")["version"]
    view = ok(server, "POST", "/api/preview", {"profile_id": pid, **ok(server, "GET", "/api/sample")})
    assert {s["plies"] for s in view["output"]["spreads"]} == {35}
    assert view["one_run_changes"] == [{"scope": "sample", "name": "max_plies", "label": "Maximum plies",
                                        "unit": "count", "from": 20, "to": 40, "cost": False}]
    used = {(r["scope"], r["name"]): r for r in view["settings_used"]}
    assert (used[("site", "max_plies")]["value"], used[("site", "max_plies")]["source"]) == (40, "sample")
    assert not any(scope.startswith("fabric:") for scope, _ in used)
    after = ok(server, "GET", f"/api/profiles/{pid}/settings")
    assert (after["version"], after["settings"]["max_plies"]["value"]) == (version, 20)


@pytest.mark.parametrize("change", [{"quantity": 2000}, {"marker": "M1"}, {"color": "Navy"}])
def test_an_edited_sample_is_refused_the_sample_choice(server, change) -> None:
    pid = profile_id(server)
    sample = ok(server, "GET", "/api/sample")
    lines = [dict(sample["lines"][0], **change)]
    code, _, data = call(server, "POST", "/api/preview", {"profile_id": pid, **sample, "lines": lines})
    assert (code, data["detail"]) == (422, "The order is no longer the sample: send it without the sample choice")


def test_the_hand_off_file_follows_the_conventions_note_and_carries_no_cost(server, saved) -> None:
    code, _, data = call(server, "GET", f"/api/runs/{saved['id']}/export/json")
    assert code == 200
    assert set(data) == {"format_version", "conventions_version", "calculator", "app_version", "purpose",
                         "created_at", "settings_version", "order", "work_lines", "material_lines", "capacity", "flags"}
    assert data["format_version"] == 2
    assert data["conventions_version"] == "1.4"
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


def _keys(value) -> list[str]:
    if isinstance(value, dict):
        return [k for k, v in value.items() for k in (k, *_keys(v))]
    if isinstance(value, list):
        return [k for v in value for k in _keys(v)]
    return []


def test_the_hand_off_file_carries_the_capacity_answer_the_result_shows(server, saved) -> None:
    """The capacity block (format 2, conventions note v1.4, the owner's yes of Dec 31) is the saved result's own
    capacity answer, copied, not worked out again: pieces and plies a week, pieces an hour, the hours a week used, the
    resource that sets the pace and the efficiency setting the run used. No key anywhere names a rate or a cost."""
    data = ok(server, "GET", f"/api/runs/{saved['id']}/export/json")
    cap = saved["output"]["capacity"]
    efficiency = next(s["value"] for s in saved["settings_used"] if s["scope"] == "site" and s["name"] == "efficiency_pct")
    assert data["capacity"] == {"pieces_per_week": cap["pieces_per_week"], "plies_per_week": cap["plies_per_week"],
                                "pieces_per_hour": cap["pieces_per_hour"], "hours_per_week": cap["hours_per_week"],
                                "limited_by": cap["bottleneck"], "efficiency_percent": efficiency}
    # The SPEC's worked example (AC1): 48,846 pieces and 1,062 pieces an hour on 46 hours, the cutting crew setting
    # the pace, at the seed's 80 % efficiency.
    assert (round(data["capacity"]["pieces_per_week"]), round(data["capacity"]["pieces_per_hour"])) == (48846, 1062)
    assert (data["capacity"]["hours_per_week"], data["capacity"]["limited_by"]) == (46, "crew")
    assert data["capacity"]["efficiency_percent"] == 80
    for key in _keys(data):
        assert "rate" not in key.lower() and "cost" not in key.lower(), key


def test_the_hand_off_file_follows_a_changed_efficiency(server) -> None:
    """The efficiency in the block is the one the run used: a PowerUser's one-run change shows there, and the capacity
    figures beside it are the ones that efficiency gave."""
    pid = worked_profile(server, profile_id(server))
    run = ok(server, "POST", "/api/runs", {"profile_id": pid, "name": "Efficiency check", "lines": [WORKED_LINE],
                                           "one_run": {"site": {"efficiency_pct": 60}}}, status=201)
    data = ok(server, "GET", f"/api/runs/{run['id']}/export/json")
    assert data["capacity"]["efficiency_percent"] == 60
    assert data["capacity"]["pieces_per_week"] == run["output"]["capacity"]["pieces_per_week"]
    assert round(data["capacity"]["pieces_per_week"]) < 48846


def test_the_example_hand_off_file_has_the_exporters_shape(server, saved) -> None:
    """`examples/handoff.json` (the README's example) has the same fields, at every level, as a file the app writes
    today, and the same format and conventions versions."""
    example = json.loads((Path(__file__).resolve().parents[2] / "examples" / "handoff.json").read_text("utf-8"))
    data = ok(server, "GET", f"/api/runs/{saved['id']}/export/json")
    assert set(example) == set(data)
    assert (example["format_version"], example["conventions_version"]) == (2, "1.4")
    assert set(example["capacity"]) == set(data["capacity"])
    assert set(example["order"]) == set(data["order"])
    for kind in ("work_lines", "material_lines"):
        assert {frozenset(line) for line in example[kind]} == {frozenset(line) for line in data[kind]}
    assert example["capacity"]["limited_by"] in {"crew", "support", "plotters", "tables"}
    # The README shows the example's own block, figure for figure.
    readme = (Path(__file__).resolve().parents[2] / "README.md").read_text("utf-8")
    shown = re.search(r'```json\n"capacity": (\{.*?\})\n```', readme, re.S)
    assert shown and json.loads(shown.group(1)) == example["capacity"]


def test_an_unknown_export_kind_is_not_found(server, saved) -> None:
    code, _, _ = call(server, "GET", f"/api/runs/{saved['id']}/export/docx")
    assert code == 404


# The Dec 17 review's bugs, each through the real server.

def test_run_again_keeps_the_one_run_changes(server) -> None:
    """The saved inputs carry the one-run changes, so Run again gives the same answer, not the site's."""
    pid = profile_id(server)
    pid = worked_profile(server, pid)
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


def test_a_result_saved_before_the_rebuild_opens_named_and_runs_again(server, site) -> None:
    """Results saved before Dec 19 have no marker list or cutting hours. They open with their numbers as saved and a
    flag the page names, never a server error; their exports say why they wait; Run again with their inputs works."""
    from app.store import Result, make_sessionmaker
    pid = profile_id(server)
    new = ok(server, "POST", "/api/runs", {"profile_id": pid, "lines": [dict(WORKED_LINE, fabric_type="Body")]},
             status=201)
    Session = make_sessionmaker(site.parent / "calculator.sqlite")
    with Session() as db:
        row = db.get(Result, new["id"])
        output = dict(row.output)
        output.pop("markers")
        output["capacity"] = {k: v for k, v in output["capacity"].items() if k != "cutting_hours"}
        inputs = dict(row.inputs, choices={k: v for k, v in row.inputs["choices"].items() if k != "horizon_shifts"}
                      | {"horizon_days": 1})
        old = Result(name="Saved before the rebuild", profile_id=row.profile_id,
                     settings_version_id=row.settings_version_id, inputs=inputs, one_run_changes=[],
                     differs_from_default=[], output=output, created_by="solo")
        db.add(old)
        db.commit()
        old_id = old.id
    view = ok(server, "GET", f"/api/runs/{old_id}")
    assert view["older"] is True
    assert view["math"] == []
    assert view["output"]["order"]["quantity"] == 4800
    code, _, data = call(server, "GET", f"/api/runs/{old_id}/export/pdf")
    assert code == 409
    assert data["detail"].startswith("This result was saved by an earlier version")
    # The page used to send the old key after the stepper's own, as Object.assign keeps it
    choices = {k: v for k, v in view["inputs"]["choices"].items() if k != "horizon_days"}
    again = ok(server, "POST", "/api/runs", view["inputs"] | {"choices": choices | {"horizon_shifts": 3, "horizon_days": 1}},
               status=201)
    assert again["older"] is False
    # The old horizon_days does not override the stepper's horizon_shifts (review finding 2)
    assert again["output"]["capacity"]["horizon_shifts"] == 3


def test_a_store_saved_before_the_support_crew_gets_it_and_its_old_results_keep_theirs(server, site) -> None:
    """The support crew came on Dec 22. A store whose settings were saved before then shows it at the seed's 1 person,
    with the crew named the cutting crew, and runs with it; a result saved before then reads it as 0, the value its
    numbers were worked out with, so its math and its settings used still match it."""
    from app.store import Result, SettingsVersion, make_sessionmaker
    pid = profile_id(server, "Site B")
    first = ok(server, "POST", "/api/runs", {"profile_id": pid, "lines": [dict(WORKED_LINE, fabric_type="Body")],
                                             "one_run": {"site": {"support_crew": 0}}}, status=201)
    Session = make_sessionmaker(site.parent / "calculator.sqlite")
    with Session() as db:
        version = db.query(SettingsVersion).filter_by(profile_id=pid).order_by(SettingsVersion.number.desc()).first()
        data = dict(version.data)
        data["settings"] = {k: dict(v, label="Crew", note="") if k == "crew" else v
                            for k, v in data["settings"].items() if k != "support_crew"}
        version.data = data
        row = db.get(Result, first["id"])
        output = dict(row.output)
        output["capacity"] = {k: v for k, v in output["capacity"].items() if "support" not in k}
        output["minutes"] = {k: v for k, v in output["minutes"].items() if k not in ("cutting_crew", "support_crew")}
        old = Result(name="Saved before the support crew", profile_id=row.profile_id,
                     settings_version_id=row.settings_version_id, inputs=row.inputs, one_run_changes=[],
                     differs_from_default=[], output=output, created_by="solo")
        db.add(old)
        db.commit()
        old_id = old.id
    shown = ok(server, "GET", f"/api/profiles/{pid}/settings")["settings"]
    assert shown["support_crew"]["value"] == 1
    assert shown["crew"]["label"] == "Cutting crew"
    fresh = ok(server, "POST", "/api/runs", {"profile_id": pid, "lines": [dict(WORKED_LINE, fabric_type="Body")]},
               status=201)
    assert fresh["output"]["capacity"]["support_crew"] == 1
    assert fresh["output"]["capacity"]["cutting_hours"] < first["output"]["capacity"]["cutting_hours"]
    kept = ok(server, "GET", f"/api/runs/{old_id}")
    used = {(s["scope"], s["name"]): s["value"] for s in kept["settings_used"]}
    assert used[("site", "support_crew")] == 0
    hours = next(f for s in kept["math"] if s["key"] == "hours" for f in s["formulas"] if f["code"] == "hours")
    assert hours["value"] == pytest.approx(first["output"]["capacity"]["cutting_hours"])
    assert next(f for s in kept["math"] for f in s["formulas"] if f["code"] == "sup_shifts")["value"] == 0
    assert next(s for s in kept["settings_used"] if s["name"] == "support_crew")["source"] == "earlier"
    assert kept["output"]["capacity"]["support_crew"] == 0
    for kind in ("pdf", "xlsx", "csv", "json"):
        code, _, raw = call(server, "GET", f"/api/runs/{old_id}/export/{kind}")
        assert code == 200, kind
        if kind == "csv":
            saved_week = str(round(first["output"]["capacity"]["pieces_per_week"]))
            assert ["Pieces a week", saved_week, ""] in list(csv.reader(io.StringIO(raw.decode())))
    handoff = call(server, "GET", f"/api/runs/{old_id}/export/json")[2]
    assert {line["resource"] for line in handoff["work_lines"]} == {"Plotter", "Cutting crew"}


def test_rows_are_named_by_the_page_line_number_it_sends(server) -> None:
    """Review finding, Dec 19: the page sends only its complete lines; each carries its own line number, so a message,
    a line row and the math name the line the person sees, not its place among the lines sent."""
    pid = profile_id(server)
    line = dict(WORKED_LINE, fabric_type="Body", line_no=3)
    view = ok(server, "POST", "/api/preview", {"profile_id": pid, "lines": [line]})
    assert view["output"]["lines"][0]["row"] == 3
    assert any(f["formula"][0]["text"].endswith("line 3") for s in view["math"] for f in s["formulas"])
    bad = dict(line, perimeter_in=None)
    code, _, data = call(server, "POST", "/api/preview", {"profile_id": pid, "lines": [bad]})
    assert (code, data["detail"]) == (422, "Row 3: perimeter per piece is missing")
    a = dict(WORKED_LINE, fabric_type="Body", marker="M1", line_no=2)
    b = dict(WORKED_LINE, fabric_type="Body", marker="M1", line_no=4, marker_length_yd=None)
    code, _, data = call(server, "POST", "/api/preview", {"profile_id": pid, "lines": [dict(b)]})
    assert (code, data["detail"]) == (422, "Row 4: marker length is missing")
    assert ok(server, "POST", "/api/preview", {"profile_id": pid, "lines": [a, b]})["output"]["lines"][1]["row"] == 4


def test_the_reports_print_the_run_time_in_the_reader_s_zone(server, saved) -> None:
    """The thread calculator's test, Dec 19: PDF and XLSX times were UTC with no zone. They are the reader's local
    time, the zone named; with no zone given they say UTC."""
    stamp = datetime.fromisoformat(saved["created_at"]).astimezone(ZoneInfo("America/Mexico_City"))
    local = f"{stamp:%Y-%m-%d %H:%M} UTC−06:00"
    flat = " ".join(pdf_text(call(server, "GET", f"/api/runs/{saved['id']}/export/pdf?tz=America/Mexico_City")[2]).split())
    assert local in flat
    book = load_workbook(io.BytesIO(call(server, "GET", f"/api/runs/{saved['id']}/export/xlsx?tz=America/Mexico_City")[2]))
    assert local in book["Summary"]["A3"].value
    plain = " ".join(pdf_text(call(server, "GET", f"/api/runs/{saved['id']}/export/pdf")[2]).split())
    assert "UTC+00:00" in plain
    assert call(server, "GET", f"/api/runs/{saved['id']}/export/pdf?tz=../../etc/passwd")[0] == 422
    assert call(server, "GET", f"/api/runs/{saved['id']}/export/pdf?tz=Nowhere/Atall")[0] == 200  # unknown: UTC


def test_a_flag_shows_a_setting_without_float_noise() -> None:
    """The thread calculator's test, Dec 19: raw floats in what the reports print."""
    data = {"settings": {"spread_fixed_min": {"estimate": True, "label": "Spreading, fixed part (a)",
                                              "value": 0.1 + 0.2, "unit": "min/ply"},
                         "relaxation_h": {"value": 1 / 3}}}
    flags = [words.note_text(f, "en") for f in service._flags(data, {})]
    assert flags == ["Spreading, fixed part (a) is an estimate until timed (0.3 min/ply)",
                     "Relaxation is on (0.333333 h per spread)"]


@pytest.mark.parametrize("stored", ["", "Untitled order"])
def test_a_sample_saved_with_a_blank_name_reads_untitled_in_the_language_everywhere(server, stored) -> None:
    """The owner's Mac recheck (Dec 23): the sample saved with a blank name opened as "Untitled order" on the Spanish
    heading, PDF, XLSX, CSV and download names, while the saved list said "Orden sin nombre". A blank name is stored
    blank since Dec 23; earlier versions stored "Untitled order". Either reads in the page's language."""
    pid = profile_id(server)
    sample = ok(server, "GET", "/api/sample")
    saved = ok(server, "POST", "/api/runs?lang=es", {"profile_id": pid, **sample, "name": stored}, status=201)
    assert saved["name"] == "Orden sin nombre"
    for lang, untitled in (("es", "Orden sin nombre"), ("en", "Untitled order")):
        file = untitled.replace(" ", "-")
        assert ok(server, "GET", f"/api/runs/{saved['id']}?lang={lang}")["name"] == untitled
        preview = ok(server, "POST", f"/api/preview?lang={lang}", {"profile_id": pid, **sample, "name": stored})
        assert preview["name"] == untitled
        status, _, listed = call(server, "GET", "/api/runs", language=lang)
        assert next(r for r in listed if r["id"] == saved["id"])["name"] == untitled
        for kind in ("csv", "xlsx", "pdf"):
            status, headers, body = call(server, "GET", f"/api/runs/{saved['id']}/export/{kind}?lang={lang}")
            assert status == 200 and f'filename="{file}-{saved["id"]}.{kind}"' in headers["content-disposition"]
            if kind == "csv":
                assert next(csv.reader(io.StringIO(body.decode("utf-8-sig")))) == [
                    "Resultado" if lang == "es" else "Result", untitled]
            elif kind == "xlsx":
                assert load_workbook(io.BytesIO(body)).worksheets[0].cell(2, 1).value == untitled
            else:
                text = pdf_text(body)
                assert untitled in text and ("Untitled" not in text if lang == "es" else "sin nombre" not in text)


def test_the_plan_year_takes_no_thousands_separator_in_any_export(server) -> None:
    """The owner's Mac recheck (Dec 23) read the plan year as "2,027" on the result page (fixed on the page,
    `frontend/tests/unit/year-shown.test.ts`). The exports already read 2027; this keeps them so, in both languages
    and both units."""
    pid = profile_id(server)
    run = ok(server, "POST", "/api/runs", {"profile_id": pid, **ok(server, "GET", "/api/sample")}, status=201)
    for lang in ("en", "es"):
        for units in ("us", "metric"):
            got = {kind: call(server, "GET", f"/api/runs/{run['id']}/export/{kind}?lang={lang}&units={units}")[2]
                   for kind in ("csv", "xlsx", "pdf")}
            for text in (got["csv"].decode("utf-8-sig"), pdf_text(got["pdf"])):
                assert "2027" in text and "2,027" not in text and "2.027" not in text
            years = [c for ws in load_workbook(io.BytesIO(got["xlsx"])) for r in ws.iter_rows() for c in r
                     if c.value == 2027]
            assert years and all("," not in c.number_format and "." not in c.number_format for c in years)


def test_a_name_with_no_plain_letters_names_the_file_in_the_pages_language(server) -> None:
    """Download file names follow the page's language (the owner's Mac sweep, Dec 23); the hand-off file stays in
    English by design."""
    pid = profile_id(server)
    line = {"item": "Tee", "color": "Navy", "fabric_type": "Body", "quantity": 100, "pieces_per_marker": 4,
            "marker_length_yd": 5, "perimeter_in": 60}
    run = ok(server, "POST", "/api/runs", {"profile_id": pid, "name": "Ñ", "lines": [line]}, status=201)
    disposition = {lang: call(server, "GET", f"/api/runs/{run['id']}/export/csv?lang={lang}")[1]["content-disposition"]
                   for lang in ("en", "es")}
    assert f'filename="orden-{run["id"]}.csv"' in disposition["es"]
    assert f'filename="order-{run["id"]}.csv"' in disposition["en"]
    handoff = call(server, "GET", f"/api/runs/{run['id']}/export/json?lang=es")[1]["content-disposition"]
    assert f'filename="order-{run["id"]}.handoff.json"' in handoff
