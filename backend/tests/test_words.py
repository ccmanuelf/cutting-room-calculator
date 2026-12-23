"""Spanish everywhere the backend writes (the owner's D4, Dec 17, "Translate later", done Dec 22): every message, the
settings' labels, notes and units on the page and in the reports, and the flags and warnings a run keeps. English
comes back unchanged for every message the sweep below finds; a name the person typed (a fabric type, a profile)
stays as typed."""

import ast
import csv
import io
import json
import re
from pathlib import Path

import pytest

from app import exports, service, words
from app.auth import Who
from app.engine.settings import load_seed
from app.store import Profile, make_sessionmaker, seed_if_empty

from .http_client import call, ok, profile_id

APP = Path(__file__).resolve().parents[1] / "app"
LOCALES = Path(__file__).resolve().parents[2] / "frontend" / "src" / "locales"
ADMIN = Who("solo", "Admin", "solo")
LINE = {"item": "Tee", "size": "M", "color": "Navy", "fabric_type": "Body", "quantity": 4800, "pieces_per_marker": 60,
        "marker_length_yd": 8.0, "perimeter_in": 72}


# ----- every message the backend writes has its Spanish -----------------------------------------------------------

def _sample(node: ast.expr, file: str) -> str:
    """A message as it reads with plausible values in its holes."""
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.BinOp):
        return _sample(node.left, file) + _sample(node.right, file)
    if isinstance(node, ast.Call):  # ", ".join(the row numbers)
        return "7, 8"
    if not isinstance(node, ast.JoinedStr):
        return ""
    out = ""
    for part in node.values:
        if isinstance(part, ast.Constant):
            out += part.value
            continue
        code = ast.unparse(part.value)
        if code == "label":
            out += "quantity" if file == "calc.py" else "Efficiency"
        elif "['label']" in code or '["label"]' in code:
            out += "Plotter handling"
        elif "['name']" in code or code in ("fname", "name", "key") or "sorted(" in code:
            out += "Body"
        elif "['unit']" in code:
            out += "min/marker job"
        elif code in ("who",):
            out += "Rows 7, 8"
        elif code in ("group",):
            out += "Body · Heather"
        elif code in ("names",) or "join" in code:
            out += "7, 8"
        elif "marker'" in code:
            out += "M-1"
        else:
            out += "7"
    return out


def messages() -> list[tuple[str, str]]:
    found = []
    for path in sorted(APP.rglob("*.py")):
        if path.name == "words.py":
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            name = ast.unparse(node.func)
            if name not in ("HTTPException", "InputError", "PlanError", "warnings.append", "flags.append"):
                continue
            arg = node.args[-1] if name == "HTTPException" else node.args[0]
            if isinstance(arg, ast.Dict):  # a note kept as a code: test_every_note_code_has_its_spanish
                continue
            if ast.unparse(arg) == "str(err)":  # an engine message passed on, checked where it is written
                continue
            found.append((f"{path.name}:{node.lineno}", _sample(arg, path.name)))
    return found


def test_the_sweep_finds_the_messages():
    assert len(messages()) > 90


@pytest.mark.parametrize(("where", "text"), messages())
def test_every_message_has_its_spanish(where, text):
    assert text, where
    spanish = words.say(text, "es")
    assert spanish != text, f"{where}: no Spanish for {text!r}"
    assert words.say(text, "en") == text
    leftover = re.findall(r"\b(the|is|must|missing|than|and|or|per|Row|Rows|not)\b", spanish)
    assert not leftover, f"{where}: {spanish!r}"


def test_plural_fields_take_plural_verbs():
    assert words.say("Row 3: pieces per marker must be a whole number", "es") == \
        "Fila 3: las piezas por trazo deben ser números enteros"
    assert words.say("Row 3: quantity is missing", "es") == "Fila 3: falta la cantidad"


def test_a_name_the_person_typed_stays_as_typed():
    assert words.say("Denim: Maximum plies", "es") == "Denim: Máximo de capas"
    assert words.say("Denim · Heather", "es") == "Denim · Heather"
    assert words.say("Not Found", "es") == "Not Found"


def test_the_seed_names_read_in_spanish_and_stay_stored_in_english():
    assert words.say("Body: Maximum plies", "es") == "Cuerpo: Máximo de capas"
    assert words.group("Body · Heather", "es") == "Cuerpo · Heather"
    assert words.name("Site A", "es") == "Planta A" and words.name("Site A", "en") == "Site A"
    page = json.loads((LOCALES / "es.json").read_text(encoding="utf-8"))["names"]
    assert page == words.NAMES
    seed = load_seed()["site_profiles"]
    assert {p["name"] for p in seed} | {f["name"] for p in seed for f in p["fabric_types"]} == set(words.NAMES)


def test_every_note_code_has_its_spanish():
    values = {"name": "spread_fixed_min", "value": "0.3627", "unit": "min/ply", "fabric": "Body", "rows": "Rows 1, 2",
              "lay": "12.06", "table": "12", "group": "Body · Navy", "hours": "48", "year": "2027", "legal": "46",
              "row": "3", "n": "4"}
    for code, (english, spanish) in words.NOTE_TEXT.items():
        note = {"code": code} | {k: v for k, v in values.items() if "{" + k + "}" in english or k == "name"
                                 and code == "estimate"}
        es = words.note_text(note, "es")
        assert es != words.note_text(note, "en"), code
        assert not re.findall(r"\b(the|is|must|missing|than|and|or|per|Row|Rows|not|Body)\b", es), es
        # The English a run kept before the codes reads as the same code.
        assert words.to_code(words.note_text(note, "en")) == note, code


def test_an_older_note_reads_part_by_part_in_todays_words():
    note = "Crew; Plotters; Body: Maximum plies; Fabric type Denim added; Cutting ra"
    assert words.version_note(None, note, "es") == \
        "Cuadrilla de corte; Plotters; Cuerpo: Máximo de capas; Tipo de tela Denim agregado; Cutting ra"
    assert words.version_note(None, note, "en").startswith("Cutting crew; Plotters; Body: Maximum plies")


# ----- the settings' words, the same on the page and in the reports -----------------------------------------------

def test_every_seeded_setting_has_its_spanish_label_and_note():
    for profile in load_seed()["site_profiles"]:
        for key, entry in profile["settings"].items():
            label, note = words.SITE[key]
            assert label and words.say(entry["label"], "es") == label
            assert bool(note) == bool(entry["note"]), key
        for fabric in profile["fabric_types"]:
            for key, entry in fabric.items():
                if key == "name":
                    continue
                label, note = words.FABRIC[key]
                assert label and words.say(entry["label"], "es") == label
                assert bool(note) == bool(entry.get("note")), key


def test_the_page_shows_the_same_words_as_the_reports():
    en = json.loads((LOCALES / "en.json").read_text(encoding="utf-8"))["words"]
    es = json.loads((LOCALES / "es.json").read_text(encoding="utf-8"))["words"]
    profile = load_seed()["site_profiles"][0]
    for key, entry in profile["settings"].items():
        assert en["site"][key]["label"] == entry["label"]
        assert en["site"][key].get("note", "") == entry["note"]
        assert (es["site"][key]["label"], es["site"][key].get("note", "")) == words.SITE[key]
    for key, entry in profile["fabric_types"][0].items():
        if key == "name":
            continue
        assert en["fabric"][key]["label"] == entry["label"]
        assert en["fabric"][key].get("note", "") == entry.get("note", "")
        assert (es["fabric"][key]["label"], es["fabric"][key].get("note", "")) == words.FABRIC[key]
    slug = {u.replace("/", "_").replace(" ", "_"): u for u in words.UNITS}
    assert set(en["unit"]) == set(es["unit"]) == set(slug)
    for key, unit in slug.items():
        assert en["unit"][key] == unit
        assert es["unit"][key] == words.UNITS[unit]


def test_every_unit_that_is_a_word_has_its_spanish():
    symbols = {"h", "%", "yd", "in", "$/h", "$/yd", "min/yd", "min/in"}
    profile = load_seed()["site_profiles"][0]
    used = {e["unit"] for e in profile["settings"].values()}
    used |= {e["unit"] for k, e in profile["fabric_types"][0].items() if k != "name"}
    assert used - symbols <= set(words.UNITS)


# ----- through the app ---------------------------------------------------------------------------------------------

def test_errors_come_in_the_language_the_page_asks_for(server):
    body = {"profile_id": profile_id(server), "lines": [dict(LINE, quantity="many")]}
    assert call(server, "POST", "/api/preview", body)[2]["detail"] == "Row 1: quantity must be a number"
    assert call(server, "POST", "/api/preview", body, language="es")[2]["detail"] == \
        "Fila 1: la cantidad debe ser un número"
    assert call(server, "POST", "/api/preview?lang=es", body)[2]["detail"] == "Fila 1: la cantidad debe ser un número"
    status, headers, data = call(server, "GET", "/api/runs/999", language="es")
    assert (status, data["detail"]) == (404, "No existe ese resultado guardado")


def test_a_version_note_reads_in_the_page_language(server):
    pid = profile_id(server, "Site B")
    ok(server, "PUT", f"/api/profiles/{pid}/settings", {"settings": {"crew": 3, "support_crew": 2}})
    notes = [v["note"] for v in ok(server, "GET", f"/api/profiles/{pid}/versions")]
    assert notes[0] == "Cutting crew; Support crew"
    status, _, data = call(server, "GET", f"/api/profiles/{pid}/versions", language="es")
    assert [v["note"] for v in data][:2] == ["Cuadrilla de corte; Cuadrilla de apoyo", "Cargado del archivo inicial"]


def test_the_page_view_carries_spanish_labels_flags_and_changes(server):
    body = {"profile_id": profile_id(server), "lines": [dict(LINE)],
            "one_run": {"site": {"plotter_handling_min": 4}}}
    view = ok(server, "POST", "/api/preview?lang=es", body)
    labels = {r["name"]: r["label"] for r in view["settings_used"] if r["scope"] == "site"}
    assert labels["support_crew"] == "Cuadrilla de apoyo"
    assert view["one_run_changes"][0]["label"] == "Manejo del plotter"
    assert "Manejo del plotter: estimado hasta medirlo (4 min/marker job)" not in view["output"]["flags"]
    assert any(f.startswith("Manejo del plotter: estimado") for f in view["output"]["flags"])
    english = ok(server, "POST", "/api/preview", body)
    assert english["one_run_changes"][0]["label"] == "Plotter handling"


def test_the_hand_off_file_stays_in_english_whatever_the_page_language(server):
    body = {"profile_id": profile_id(server), "lines": [dict(LINE)], "name": "Hand-off"}
    run = ok(server, "POST", "/api/runs?lang=es", body, status=201)
    english = ok(server, "GET", f"/api/runs/{run['id']}/export/json?lang=en")
    spanish = ok(server, "GET", f"/api/runs/{run['id']}/export/json?lang=es")
    assert english["flags"] and any("estimate until timed" in f for f in english["flags"])
    assert spanish == english


# ----- the reports --------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def db(tmp_path_factory):
    session = make_sessionmaker(Path(tmp_path_factory.mktemp("words")) / "words.sqlite")()
    seed_if_empty(session)
    session.commit()
    yield session
    session.close()


def test_the_spanish_reports_name_every_setting_in_spanish(db):
    pid = db.query(Profile).first().id
    view = words.localize(service.preview_view(db, ADMIN, {"profile_id": pid, "lines": [dict(LINE)]}), "es")
    rows = list(csv.reader(io.StringIO(exports.to_csv(view, "es").decode("utf-8-sig"))))
    settings = {r[0]: r for r in rows if len(r) >= 3}
    assert settings["Cuadrilla de apoyo"][1:3] == ["1", "personas"]
    assert settings["Manejo del plotter"][1:3] == ["3", "min/trazo impreso"]
    assert settings["Cuerpo: Máximo de capas"][1] == "32"
    flags = [r[1] for r in rows if r and r[0] == "Aviso"]
    assert flags and all("estimate" not in f for f in flags)
    english = {r[0] for r in rows if r}
    assert not english & {"Support crew", "Plotter handling", "Body: Maximum plies", "Body: Máximo de capas"}


def test_a_shipped_name_stays_english_where_a_person_gave_another_its_spanish_name(db):
    """Review finding (Dec 23): Body and a person's own "Cuerpo" read alike on the Spanish page and in the reports."""
    pid = db.query(Profile).first().id
    view = service.preview_view(db, ADMIN, {"profile_id": pid, "lines": [dict(LINE)]})
    view["settings_used"] = view["settings_used"] + [dict(r, scope="fabric:Cuerpo", label="Cuerpo: " +
                                                          r["label"].split(": ", 1)[1])
                                                     for r in view["settings_used"] if r["scope"] == "fabric:Body"]
    shown = words.localize(view, "es")
    scopes = [r["scope"] for r in shown["settings_used"] if r["scope"].startswith("fabric:")]
    assert "fabric:Body" in scopes and "fabric:Cuerpo" in scopes
    assert "Body: Máximo de capas" in {r["label"] for r in shown["settings_used"]}
    assert shown["output"]["bom"]["groups"][0]["group"].startswith("Body · ")
    assert words.localize(service.preview_view(db, ADMIN, {"profile_id": pid, "lines": [dict(LINE)]}),
                          "es")["output"]["bom"]["groups"][0]["group"].startswith("Cuerpo · ")


def test_the_sample_words_are_the_same_on_the_page_and_in_the_reports():
    """The page shows the sample's words from its locales and sends the English back (frontend/src/lib/sample.ts);
    the backend shows a saved sample's words in Spanish (words.sample_word). Both read the same words."""
    from app.sample import SAMPLE_ABOUT, SAMPLE_LINES, SAMPLE_WORDS, sample_order
    page = {lang: json.loads((LOCALES / f"{lang}.json").read_text(encoding="utf-8"))["cut"]["sample"]
            for lang in ("en", "es")}
    english = SAMPLE_LINES[0] | SAMPLE_ABOUT
    assert {k: page["en"][k] for k in SAMPLE_WORDS["es"]} == {k: english[k] for k in SAMPLE_WORDS["es"]}
    assert {k: page["es"][k] for k in SAMPLE_WORDS["es"]} == SAMPLE_WORDS["es"]
    assert sample_order()["name"] == page["en"]["name"]


def test_the_reports_and_the_math_name_each_activity_as_the_page_does():
    """Second review finding (Dec 23): the reports said "Manejo" and "Impresión" where the page says "Bultos y
    etiquetado" and "Impresión de trazos"."""
    from app import mathview
    for i, lang in enumerate(("en", "es")):
        act = json.loads((LOCALES / f"{lang}.json").read_text(encoding="utf-8"))["cut"]["act"]
        for key, word in act.items():
            assert exports.W[lang][key] == word, (lang, key)
        for key in ("spreading", "cutting", "handling", "plotter_handling", "printing", "roll_loading", "marker_making"):
            assert mathview.N[key][i].startswith(act[key] + ","), (lang, key)


def test_a_sample_an_earlier_version_saved_in_spanish_reads_in_english_on_an_english_page(db):
    """Before Dec 23 the Spanish page sent the sample's name, product and description in Spanish, and a run kept
    them so. On an English page they read in English; the store keeps them as saved."""
    from app.sample import sample_order
    pid = db.query(Profile).first().id
    body = sample_order() | {"profile_id": pid}
    view = service.preview_view(db, ADMIN, body)
    view["name"] = "Orden de muestra"
    view["inputs"] = dict(view["inputs"], product="Sudadera de cuello redondo, estilo S-100")
    shown = words.localize(view, "en")
    assert (shown["name"], shown["inputs"]["product"]) == ("Sample order", "Crew-neck sweatshirt, style S-100")
    assert view["name"] == "Orden de muestra"
    own = dict(view, inputs=dict(view["inputs"], choices=dict(view["inputs"]["choices"], sample=False)))
    assert words.localize(own, "en")["name"] == "Orden de muestra"  # an order of a person's own keeps its words


def test_every_spanish_word_table_names_the_roles_in_spanish():
    """The owner's Mac recheck (Dec 23): Spanish read "PowerUser" and "Admin". Every Spanish text the backend writes
    (messages, setting labels and notes, note codes, report words) names the roles Lector, Creador, Usuario avanzado
    and Administrador, the embroidery calculator's words."""
    english = re.compile(r"\b(Reader|Creator|PowerUser|Power|Admin)\b")
    spanish = [*words.FIXED.values(), *(t for pair in (*words.SITE.values(), *words.FABRIC.values()) for t in pair),
               *(es for _en, es in words.NOTE_TEXT.values()),
               *(v for v in exports.W["es"].values() if isinstance(v, str))]
    assert [text for text in spanish if english.search(text)] == []
    assert words.say("Only a PowerUser or Admin can change settings", "es") == \
        "Solo un Usuario avanzado o un Administrador puede cambiar los ajustes"
    assert words.say("A Reader views results; ask a Creator to run the plan", "es") == \
        "Un Lector ve resultados; pida a un Creador que calcule el plan"
