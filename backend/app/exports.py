"""Exports of a result: CSV, XLSX and PDF for people, and the JSON hand-off file (conventions note v1.3, section 6).

All four are built from what result_view returns for the person exporting, so an everyday user's export carries no
rate or cost, in any format. The hand-off file carries none, whoever exports it.

The PDF and the XLSX share one layout (report_kit, copied from the embroidery calculator): a cover with one line per
answer linking to its section, sections that each stand alone (the question, the conditions, the answer, a visual and
its own math), then the full tables. The math comes from mathview, the same tree the page shows, so the page, the
PDF and the workbook's live formulas agree.
"""

from __future__ import annotations

import csv
import io
import json

from openpyxl import Workbook
from openpyxl.styles import Font

from . import APP_VERSION, mathview, report_kit

FORMAT_VERSION = 1
CONVENTIONS_VERSION = "1.3"
YD_TO_M = 0.9144


def _num(value: float, places: int) -> str:
    return f"{float(value):,.{places}f}"


def _int(value) -> str:
    return f"{int(round(float(value))):,}"


# ----------------------------------------------------------------------------------------------- the words
W = {
    "en": {
        "app": "Cutting room calculator", "by": "By Manuel Campos", "page": "Page {n}",
        "report": "Report", "answers": "What this report answers", "section_of": "Section {n} of {total}",
        "go_to": "Section {n}, page {page}", "conditions": "Conditions", "answer": "Answer",
        "math": "The math behind it",
        "math_lead": "Each formula names its parts; the line under it puts this run's numbers in. The numbers are "
                     "shown rounded; the calculation keeps them whole.",
        "appendix": "Appendix: full tables", "appendix_lead": "Every table the page shows, with every row.",
        "defaults": "Filled with defaults", "defaults_lead": "These order fields were left empty and took a default.",
        "no_defaults": "Every order field was entered.",
        "standalone": "Each section stands alone: it repeats the conditions it depends on.",
        "meta": "{result} · run by {by} on {at} · {profile}, settings version {version} · {units}",
        "meta_solo": "{result} · run on this computer on {at} · {profile}, settings version {version} · {units}",
        "units_us": "US units (yd, in)", "units_metric": "metric units (m, cm)",
        "preview": "not saved",
        # sections
        "hours": "Cutting hours and capacity", "layplan": "Lay plan and marker list", "materials": "Fabric and rolls",
        "cost": "Cost",
        "q_hours": "How many cutting hours does this order take with the crew of {crew}, and what does the room cut "
                   "in a week at this mix?",
        "q_layplan": "How is the order spread and cut, and which markers does the nesting team draw?",
        "q_materials": "How much fabric does the order use, and how many rolls does each fabric and color group "
                       "need?",
        "q_cost": "What does cutting this order cost, by activity, and per piece?",
        "hours_label": "Cutting hours for this order", "h": "h",
        "hours_line": "{shifts} {shift_word} of {shift} h with a crew of {crew}, set by the {by}.",
        "shift_one": "shift", "shift_many": "shifts",
        "by_crew": "crew", "by_plotters": "plotters", "by_tables": "tables",
        "fits": "Fits your {hz}-shift horizon ({hours} h).",
        "over": "Needs {extra} more cutting hours than your {hz}-shift horizon, about {n} extra shift{s}, with the "
                "crew of {crew}.",
        "capacity_line": "{pw} pieces a week at this mix · {plw} plies a week · {ph} pieces per shift hour.",
        "chart_hours": "Hours by resource", "chart_hours_caption":
            "Hours each resource needs for this order; the one with most hours per shift sets the pace.",
        "crew_h": "Crew", "plotter_h": "Plotters", "table_h": "Tables", "hours_axis": "Hours",
        "chart_minutes": "Crew minutes by activity", "chart_minutes_caption":
            "Where the crew's {total} minutes go. Printing runs on the plotters, apart from the crew.",
        "spreading": "Spreading", "roll_loading": "Roll loading", "cutting": "Cutting", "handling": "Handling",
        "plotter_handling": "Plotter handling", "marker_making": "Marker making", "printing": "Printing",
        "layplan_label": "Spreads", "spreads_unit": "spreads", "spread_unit": "spread",
        "layplan_line": "{plies} plies in all · {pieces} pieces cut for {ordered} ordered ({over} over).",
        "markers_line": "{markers} marker{s} to draw.",
        "marker_list": "Marker request list",
        "chart_lays": "Lay lengths", "chart_lays_caption": "Each marker's lay length against the table's {table} {u}.",
        "yd": "yd", "materials_label": "Fabric", "materials_line": "{ypp} {u} per piece · {rolls} roll{s}.",
        "roll_n": "{n} roll{s}",
        "tile_fabric": "Fabric", "tile_rolls": "Rolls", "tile_group": "{group}",
        "groups": "{n} fabric and color group{s}",
        "cost_label": "Cost per piece", "cost_line": "Labor {labor} + marker {marker} = {total} for the order.",
        "chart_cost": "Cost by activity", "chart_cost_caption": "Labor by activity, and the marker paper.",
        "marker_paper": "Marker paper",
        "pcs": "pieces", "pcs_week": "pieces a week", "per_piece": "per piece",
        # conditions
        "c_order": "Order", "c_lines": "{lines} line{s}, {pieces} pieces",
        "c_crew": "Crew (fixed)", "c_people": "{n} {people}", "person_one": "person", "person_many": "people", "c_plotters": "Plotters", "c_tables": "Tables",
        "legal": "legal maximum for {year}",
        "c_shift": "Shift", "c_eff": "Efficiency", "c_week": "Hours per week", "c_horizon": "Horizon",
        "c_shifts": "{n} shift{s}", "c_ticketing": "Ticketing", "per_stack": "per stack", "per_piece_t": "per piece",
        "c_optimize": "Lay plan aims for", "fewest_spreads": "fewest spreads", "shortest_lay": "shortest lays",
        "c_styles": "Keep a style family together", "c_over": "Pieces over the order allowed",
        "on": "on", "off": "off", "yes": "yes", "no": "no",
        "c_max_plies": "{fabric}: maximum plies", "c_end": "{fabric}: end allowance", "c_roll": "{fabric}: roll length",
        "c_splice": "{fabric}: splice allowance", "c_relax": "{fabric}: relaxation", "c_floor": "Preferred lowest ply height",
        "c_table": "Table length", "c_rates": "Rates", "c_paper": "Marker paper and printing",
        "estimate": "estimate", "one_run": "this run only", "sample": "published sample", "default": "default",
        # tables
        "t_lines": "Order lines", "t_markers": "Marker request list", "t_spreads": "Spreads",
        "t_minutes": "Minutes", "t_capacity": "Capacity", "t_bom": "Fabric and rolls", "t_cost": "Cost",
        "t_settings": "Settings this run used", "t_notes": "Flags and warnings",
        "row": "Row", "style": "Style", "size": "Size", "color": "Color", "fabric": "Fabric type", "marker": "Marker",
        "ordered": "Ordered", "cut": "Cut", "over_col": "Over", "splice": "Splice", "number": "No.", "group": "Group",
        "sets": "Sets", "copies": "Copies", "plies": "Plies", "length": "Marker yd", "lay": "Lay yd",
        "fabric_yd": "Fabric yd", "spread": "Spread", "items": "Items (pieces per ply)", "pieces": "Pieces",
        "item": "Item", "value": "Value", "unit": "Unit", "setting": "Setting", "source": "Source", "marks": "Marks",
        "rolls": "Rolls", "kind": "Kind", "message": "Message", "none": "None",
        "flag": "Flag", "warning": "Warning",
        "inputs_sheet": "Inputs",
        "inputs_lead": "The named cells every formula starts from. Change one and the sections recalculate.",
        "code": "Code", "formula": "Formula", "numbers": "Numbers", "step": "Step", "name": "Name", "from": "From",
        "answer_col": "Answer", "detail": "Detail", "go_to_sheet": "Go to", "section_n": "Section {n}: {sheet}",
        "summary": "Summary", "math_xlsx_lead": "Live formulas on named cells; each rounds to the places it shows.",
        "condition": "Condition",
        "src_input": "order line", "src_choice": "run choice", "src_plan": "lay plan", "src_setting": "setting",
    },
    "es": {
        "app": "Calculadora de sala de corte", "by": "Por Manuel Campos", "page": "Página {n}",
        "report": "Reporte", "answers": "Lo que responde este reporte", "section_of": "Sección {n} de {total}",
        "go_to": "Sección {n}, página {page}", "conditions": "Condiciones", "answer": "Respuesta",
        "math": "Las cuentas detrás",
        "math_lead": "Cada fórmula nombra sus partes; la línea de abajo pone los números de esta corrida. Los números "
                     "se muestran redondeados; el cálculo los usa completos.",
        "appendix": "Anexo: tablas completas", "appendix_lead": "Cada tabla de la página, con todas sus filas.",
        "defaults": "Llenado con valores por defecto",
        "defaults_lead": "Estos campos de la orden quedaron vacíos y tomaron un valor por defecto.",
        "no_defaults": "Todos los campos de la orden se capturaron.",
        "standalone": "Cada sección se sostiene sola: repite las condiciones de las que depende.",
        "meta": "{result} · calculado por {by} el {at} · {profile}, versión de configuración {version} · {units}",
        "meta_solo": "{result} · calculado en esta computadora el {at} · {profile}, versión de configuración {version} · {units}",
        "units_us": "unidades de EE. UU. (yd, in)", "units_metric": "unidades métricas (m, cm)",
        "preview": "sin guardar",
        "hours": "Horas de corte y capacidad", "layplan": "Plan de tendidos y lista de trazos",
        "materials": "Tela y rollos", "cost": "Costo",
        "q_hours": "¿Cuántas horas de corte toma esta orden con la cuadrilla de {crew}, y cuánto corta la sala en "
                   "una semana con esta mezcla?",
        "q_layplan": "¿Cómo se tiende y se corta la orden, y qué trazos dibuja el equipo de trazado?",
        "q_materials": "¿Cuánta tela usa la orden, y cuántos rollos necesita cada grupo de tela y color?",
        "q_cost": "¿Cuánto cuesta cortar esta orden, por actividad y por pieza?",
        "hours_label": "Horas de corte de esta orden", "h": "h",
        "hours_line": "{shifts} {shift_word} de {shift} h con una cuadrilla de {crew}, marcados por {by}.",
        "shift_one": "turno", "shift_many": "turnos",
        "by_crew": "la cuadrilla", "by_plotters": "los plotters", "by_tables": "las mesas",
        "fits": "Cabe en su horizonte de {hz} turno{hs} ({hours} h).",
        "over": "Necesita {extra} horas de corte más que su horizonte de {hz} turno{hs}, unos {n} turno{s} extra, con "
                "la cuadrilla de {crew}.",
        "capacity_line": "{pw} piezas por semana con esta mezcla · {plw} capas por semana · {ph} piezas por hora "
                         "de turno.",
        "chart_hours": "Horas por recurso", "chart_hours_caption":
            "Horas que necesita cada recurso para esta orden; el que más horas pide por turno marca el ritmo.",
        "crew_h": "Cuadrilla", "plotter_h": "Plotters", "table_h": "Mesas", "hours_axis": "Horas",
        "chart_minutes": "Minutos de la cuadrilla por actividad", "chart_minutes_caption":
            "En qué se van los {total} minutos de la cuadrilla. La impresión corre en los plotters, aparte.",
        "spreading": "Tendido", "roll_loading": "Carga de rollo", "cutting": "Corte", "handling": "Manejo",
        "plotter_handling": "Manejo del plotter", "marker_making": "Trazado", "printing": "Impresión",
        "layplan_label": "Tendidos", "spreads_unit": "tendidos", "spread_unit": "tendido",
        "layplan_line": "{plies} capas en total · {pieces} piezas cortadas para {ordered} pedidas ({over} de más).",
        "markers_line": "{markers} trazo{s} por dibujar.",
        "marker_list": "Lista de trazos",
        "chart_lays": "Largos de tendido", "chart_lays_caption":
            "El largo de tendido de cada trazo contra los {table} {u} de la mesa.",
        "yd": "yd", "materials_label": "Tela", "materials_line": "{ypp} {u} por pieza · {rolls} rollo{s}.",
        "roll_n": "{n} rollo{s}",
        "tile_fabric": "Tela", "tile_rolls": "Rollos", "tile_group": "{group}",
        "groups": "{n} grupo{s} de tela y color",
        "cost_label": "Costo por pieza", "cost_line": "Mano de obra {labor} + trazo {marker} = {total} por la orden.",
        "chart_cost": "Costo por actividad", "chart_cost_caption": "Mano de obra por actividad, y el papel de trazo.",
        "marker_paper": "Papel de trazo",
        "pcs": "piezas", "pcs_week": "piezas por semana", "per_piece": "por pieza",
        "c_order": "Orden", "c_lines": "{lines} línea{s}, {pieces} piezas",
        "c_crew": "Cuadrilla (fija)", "c_people": "{n} {people}", "person_one": "persona", "person_many": "personas", "c_plotters": "Plotters", "c_tables": "Mesas",
        "legal": "máximo legal de {year}",
        "c_shift": "Turno", "c_eff": "Eficiencia", "c_week": "Horas por semana", "c_horizon": "Horizonte",
        "c_shifts": "{n} turno{s}", "c_ticketing": "Etiquetado", "per_stack": "por bulto", "per_piece_t": "por pieza",
        "c_optimize": "El plan busca", "fewest_spreads": "menos tendidos", "shortest_lay": "tendidos más cortos",
        "c_styles": "Mantener juntos los estilos", "c_over": "Se permiten piezas de más",
        "on": "sí", "off": "no", "yes": "sí", "no": "no",
        "c_max_plies": "{fabric}: capas máximas", "c_end": "{fabric}: margen por extremo",
        "c_roll": "{fabric}: largo del rollo", "c_splice": "{fabric}: margen de empalme",
        "c_relax": "{fabric}: reposo", "c_floor": "Altura mínima preferida", "c_table": "Largo de la mesa",
        "c_rates": "Tarifas", "c_paper": "Papel e impresión de trazo",
        "estimate": "estimado", "one_run": "solo esta corrida", "sample": "ejemplo publicado", "default": "por defecto",
        "t_lines": "Líneas de la orden", "t_markers": "Lista de trazos", "t_spreads": "Tendidos",
        "t_minutes": "Minutos", "t_capacity": "Capacidad", "t_bom": "Tela y rollos", "t_cost": "Costo",
        "t_settings": "Ajustes que usó esta corrida", "t_notes": "Avisos y advertencias",
        "row": "Fila", "style": "Estilo", "size": "Talla", "color": "Color", "fabric": "Tipo de tela",
        "marker": "Trazo", "ordered": "Pedidas", "cut": "Cortadas", "over_col": "De más", "splice": "Empalme",
        "number": "Núm.", "group": "Grupo", "sets": "Juegos", "copies": "Copias", "plies": "Capas",
        "length": "Trazo yd", "lay": "Tendido yd", "fabric_yd": "Tela yd", "spread": "Tendido",
        "items": "Artículos (piezas por capa)", "pieces": "Piezas", "item": "Concepto", "value": "Valor",
        "unit": "Unidad", "setting": "Ajuste", "source": "Origen", "marks": "Marcas", "rolls": "Rollos",
        "kind": "Tipo", "message": "Mensaje", "none": "Ninguno", "flag": "Aviso", "warning": "Advertencia",
        "inputs_sheet": "Entradas",
        "inputs_lead": "Las celdas con nombre de donde parte cada fórmula. Cambia una y las secciones se recalculan.",
        "code": "Código", "formula": "Fórmula", "numbers": "Números", "step": "Paso", "name": "Nombre",
        "from": "Origen", "answer_col": "Respuesta", "detail": "Detalle", "go_to_sheet": "Ir a",
        "section_n": "Sección {n}: {sheet}", "summary": "Resumen",
        "math_xlsx_lead": "Fórmulas vivas sobre celdas con nombre; cada una redondea a los lugares que muestra.",
        "condition": "Condición",
        "src_input": "línea de la orden", "src_choice": "opción de la corrida", "src_plan": "plan de tendidos",
        "src_setting": "ajuste",
    },
}


def _plural(n) -> str:
    return "" if n == 1 else "s"


def _settings(view: dict) -> dict:
    return {(row["scope"], row["name"]): row for row in view["settings_used"]}


def _shows_cost(view: dict) -> bool:
    return bool(view.get("shows_cost")) and "cost" in view["output"]


def _tags(row: dict, w: dict) -> list[str]:
    tags = []
    if row.get("source") == "sample":
        tags.append(w["sample"])
    elif row.get("one_run"):
        tags.append(w["one_run"])
    if row.get("estimate"):
        tags.append(w["estimate"])
    return tags


# A stored unit's factor and name in metric, as the page shows them (frontend/src/lib/units.ts).
METRIC_UNITS = {"yd": (YD_TO_M, "m"), "in": (2.54, "cm"), "yd/piece": (YD_TO_M, "m/piece"),
                "min/yd": (1 / YD_TO_M, "min/m"), "min/in": (1 / 2.54, "min/cm"), "$/yd": (1 / YD_TO_M, "$/m")}


def _shown_setting(row: dict, metric: bool) -> tuple:
    """A setting's value and unit as the page shows them: converted in metric, and no unit for a count or a switch."""
    v, unit = row["value"], row.get("unit") or ""
    if unit in ("count", "on/off"):
        unit = ""
    if metric and unit in METRIC_UNITS and isinstance(v, (int, float)) and not isinstance(v, bool):
        factor, unit = METRIC_UNITS[unit]
        v = float(f"{v * factor:.6g}")
    return v, unit


def _value_text(row: dict, w: dict, metric: bool = False) -> str:
    v, unit = _shown_setting(row, metric)
    if isinstance(v, bool):
        return w["on"] if v else w["off"]
    if v is None or v == "":
        return "—"
    return f"{v:g} {unit}".strip() if isinstance(v, (int, float)) else str(v)


# ----------------------------------------------------------------------------------------------- the tables
def tables(view: dict, lang: str = "en", units: str = "us") -> dict[str, list[list]]:
    """Every table the page shows, header first: the appendix of the PDF and the XLSX, and the whole CSV."""
    w = W[lang]
    out = view["output"]
    metric = units == "metric"
    lu = "m" if metric else "yd"

    def yd(value):
        return round(value * YD_TO_M, 2) if metric else round(value, 2)

    lines = [[w["row"], w["style"], w["size"], w["color"], w["fabric"], w["marker"], w["ordered"], w["splice"],
              w["cut"], w["over_col"]]]
    for ln in out["lines"]:
        lines.append([ln["row"], ln["item"], ln["size"], ln["color"], ln["fabric_type"], ln["marker"],
                      ln["quantity"], ln["splice_pieces"], ln["pieces_cut"], ln["over"]])
    markers = [[w["number"], w["group"], w["style"], w["size"], w["sets"], w["copies"], w["plies"],
                f'{w["length"].replace("yd", lu)}', f'{w["lay"].replace("yd", lu)}']]
    for m in out["markers"]:
        for k, item in enumerate(m["items"]):
            first = k == 0
            markers.append([m["number"] if first else "", m["group"] if first else "", item["style"], item["size"],
                            item["sets"], m["copies"] if first else "", m["plies"] if first else "",
                            yd(m["marker_length_yd"]) if first else "", yd(m["lay_length_yd"]) if first else ""])
    spreads = [[w["spread"], w["marker"], w["group"], w["plies"], w["lay"].replace("yd", lu),
                w["fabric_yd"].replace("yd", lu), w["items"], w["pieces"]]]
    for s in out["spreads"]:
        items = "; ".join(f'{w["row"]} {i["row"]} {i["item"]} {i["size"]}'.strip() + f' × {i["pieces_per_ply"]}'
                          for i in s["items"])
        spreads.append([s["index"], s.get("marker", ""), s["group"], s["plies"], yd(s["lay_length_yd"]),
                        yd(s["fabric_yd"]), items, s["pieces"]])
    mi = out["minutes"]
    minutes = [[w["item"], w["value"], w["unit"]]] + [
        [w[k], round(mi[k], 2), "min"] for k in ("spreading", "roll_loading", "cutting", "handling",
                                               "plotter_handling", "marker_making", "printing")]
    c = out["capacity"]
    capacity = [[w["item"], w["value"], w["unit"]],
                [W[lang]["hours_label"], round(c["cutting_hours"], 2), "h"],
                [w["c_shifts"].format(n="", s="s").strip().capitalize() if lang == "en" else "Turnos",
                 round(c["shifts"], 4), "shifts" if lang == "en" else "turnos"],
                [w["crew_h"], round(c["crew_hours"], 2), "h"], [w["plotter_h"], round(c["plotter_hours"], 2), "h"],
                [w["table_h"], round(c["table_hours"], 2), "h"],
                [w["pcs_week"].capitalize(), round(c["pieces_per_week"]), ""],
                [w["c_week"], c["hours_per_week"], "h"], [w["c_horizon"], c["horizon_shifts"], ""],
                [w["c_crew"], c["crew"], ""]]
    bom = [[w["group"], w["fabric_yd"].replace("yd", lu), w["rolls"], w["ordered"], w["cut"]]]
    for g in out["bom"]["groups"]:
        bom.append([g["group"], yd(g["fabric_yd"]), g["rolls"], g["ordered"], g["pieces"]])
    result = {w["t_lines"]: lines, w["t_markers"]: markers, w["t_spreads"]: spreads, w["t_bom"]: bom,
              w["t_minutes"]: minutes, w["t_capacity"]: capacity}
    if _shows_cost(view):
        cost = out["cost"]
        result[w["t_cost"]] = [[w["item"], w["value"], w["unit"]]] + [
            [w[k], round(v, 2), "$"] for k, v in cost["labor_by_activity"].items()] + [
            [w["marker_paper"], round(cost["marker"], 2), "$"], ["Total", round(cost["total"], 2), "$"],
            [w["per_piece"], round(cost["per_piece"], 4), "$"]]
    settings = [[w["setting"], w["value"], w["unit"], w["source"], w["marks"]]]
    for row in view["settings_used"]:
        value, unit = _shown_setting(row, metric)
        if isinstance(value, bool):
            value = w["on"] if value else w["off"]
        elif value is None or value == "":
            value = "—"
        settings.append([row["label"], value, unit, row["source"], ", ".join(_tags(row, w))])
    result[w["t_settings"]] = settings
    notes = [[w["kind"], w["message"]]] + [[w["flag"], f] for f in out.get("flags", [])] + [
        [w["warning"], x] for x in out["warnings"]]
    result[w["t_notes"]] = notes if len(notes) > 1 else notes + [[w["none"], ""]]
    return result


_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def _cell(value):
    """Text that a spreadsheet would read as a formula (an item named "=..." for example) is kept as text."""
    if isinstance(value, str) and value.startswith(_FORMULA_START):
        return "'" + value
    return value


def _safe(row: list) -> list:
    return [_cell(v) for v in row]


def to_csv(view: dict, lang: str = "en", units: str = "us") -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    for name, rows in tables(view, lang, units).items():
        writer.writerow([_cell(name)])
        writer.writerows(_safe(r) for r in rows)
        writer.writerow([])
    return buf.getvalue().encode("utf-8")


# ----------------------------------------------------------------------------------------------- the report
LAYPLAN_STEPS = {"order", "layplan"}
MATERIAL_CODES = ("fabric_marker", "fabric_group", "rolls", "fabric_all", "fabric_piece", "fabric_m")
CAPACITY_CODES = ("pieces_week", "plies_all_order", "plies_week", "pieces_hour", "pieces_all")
COST_CODES = ("cost_", "labor", "marker_cost", "order_cost", "marker_yd")


def section_of(step_key: str, code: str, costs: bool) -> str:
    """Which report section shows a formula: each section carries the math behind its own answer."""
    if code.startswith(MATERIAL_CODES):
        return "materials"
    if code.startswith(COST_CODES):
        return "cost" if costs else "hours"
    if step_key in LAYPLAN_STEPS:
        return "layplan"
    return "hours"


def pdf_report(view: dict, lang: str = "en", units: str = "us") -> report_kit.Report:
    K, w = report_kit, W[lang]
    out = view["output"]
    c, mi, bom = out["capacity"], out["minutes"], out["bom"]
    st = _settings(view)
    costs = _shows_cost(view)
    choices = view["inputs"].get("choices", {})
    metric = units == "metric"
    lu = "m" if metric else "yd"

    def L(value_yd, places=1):
        return _num(value_yd * YD_TO_M if metric else value_yd, places)

    def setting(scope, name, label=None) -> K.Condition:
        row = st.get((scope, name))
        if row is None:
            return K.Condition(label or name, "—")
        return K.Condition(label or row["label"], _value_text(row, w, metric), _tags(row, w),
                           warn=bool(row.get("estimate")))

    order_q = out["order"]["quantity"]
    n_lines = out["order"]["lines"]
    order_cond = K.Condition(w["c_order"], w["c_lines"].format(lines=n_lines, s=_plural(n_lines),
                                                              pieces=_int(order_q)))
    fabrics = list(dict.fromkeys(g["fabric_type"] for g in bom["groups"]))
    crew = int(c["crew"])
    hz = c["horizon_shifts"]
    by = {"crew": w["by_crew"], "plotters": w["by_plotters"], "tables": w["by_tables"]}[c["bottleneck"]]

    # 1. Cutting hours and capacity
    if c["past_horizon_hours"] > 0:
        fit = w["over"].format(extra=_num(c["past_horizon_hours"], 1), hz=hz, hs=_plural(hz), n=c["extra_shifts"],
                               s=_plural(c["extra_shifts"]), crew=crew)
    else:
        fit = w["fits"].format(hz=hz, hs=_plural(hz), hours=_num(c["horizon_hours"], 0))
    hour_conditions = [order_cond,
                       K.Condition(w["c_crew"], w["c_people"].format(
                           n=crew, people=w["person_one"] if crew == 1 else w["person_many"])),
                       setting("site", "plotters", w["c_plotters"]), setting("site", "tables", w["c_tables"]),
                       setting("site", "shift_hours", w["c_shift"]), setting("site", "efficiency_pct", w["c_eff"]),
                       K.Condition(w["c_week"], f'{c["hours_per_week"]:g} h',
                                   [] if st[("site", "hours_per_week")]["value"] not in (None, "")
                                   else [w["legal"].format(year=c["plan_year"])]),
                       K.Condition(w["c_horizon"], w["c_shifts"].format(n=hz, s=_plural(hz))),
                       K.Condition(w["c_ticketing"], w["per_piece_t"] if choices.get("ticketing") == "piece"
                                   else w["per_stack"])]
    for name in ("spread_fixed_min", "spread_per_yd_min", "cut_min_per_in", "drill_min_per_hole", "bundling_min",
                 "numbering_min", "racking_min", "roll_loading_min", "plotter_min_per_yd", "plotter_handling_min"):
        hour_conditions.append(setting("site", name))
    for f in fabrics:
        relax = st.get((f"fabric:{f}", "relaxation_h"))
        if relax and relax["value"]:
            hour_conditions.append(setting(f"fabric:{f}", "relaxation_h", w["c_relax"].format(fabric=f)))
    hour_parts = [(w["crew_h"], c["crew_hours"], c["shifts_crew"]), (w["plotter_h"], c["plotter_hours"],
                                                                     c["shifts_plotter"])]
    if c["relaxation_on"]:
        hour_parts.append((w["table_h"], c["table_hours"], c["shifts_table"]))
    picked = max(range(len(hour_parts)), key=lambda k: hour_parts[k][2])
    crew_total = mi["crew"] + mi["marker_making"]
    activity = [(k, mi[k]) for k in ("spreading", "roll_loading", "cutting", "handling", "plotter_handling",
                                     "marker_making") if mi[k] > 0]
    colors = [K.CHART_1, K.CHART_2, "9AA2B1", "DDE1E8", "5E6779", "B0B6C2"]
    hours = K.Section(
        "hours", "clock", w["hours"], w["q_hours"].format(crew=crew), hour_conditions,
        answer=K.Answer(w["hours_label"], _num(c["cutting_hours"], 1), w["h"],
                        [w["hours_line"].format(shifts=_num(c["shifts"], 2), shift=f'{c["shift_hours"]:g}', crew=crew,
                                           shift_word=w["shift_one"] if c["shifts"] == 1 else w["shift_many"],
                                                by=by), fit,
                         w["capacity_line"].format(pw=_int(c["pieces_per_week"]), plw=_int(c["plies_per_week"]),
                                                   ph=_int(c["pieces_per_hour"]))],
                        ticks=(c["cutting_hours"], c["horizon_hours"])),
        visuals=[K.BarChart(w["chart_hours"], w["chart_hours_caption"], [p[0] for p in hour_parts],
                            [p[1] for p in hour_parts], [_num(p[1], 2) for p in hour_parts], picked, "",
                            w["hours_axis"]),
                 K.Split(w["chart_minutes"], w["chart_minutes_caption"].format(total=_num(crew_total, 1)),
                         [(w[k], v, f"{_num(v, 1)} min", colors[i % len(colors)]) for i, (k, v) in enumerate(activity)],
                         [(w["printing"], f'{_num(mi["printing"], 2)} min')])],
    )

    # 2. Lay plan and marker list
    table_len = float(st[("site", "table_length_yd")]["value"])
    n_markers = len(out["markers"])
    lay_conditions = [order_cond,
                      K.Condition(w["c_optimize"], w[choices.get("optimize", "fewest_spreads")]),
                      K.Condition(w["c_styles"], w["on"] if choices.get("keep_styles_together", True) else w["off"]),
                      K.Condition(w["c_over"], w["yes"] if choices.get("overproduction_allowed") else w["no"]),
                      setting("site", "table_length_yd", w["c_table"]),
                      setting("site", "ply_floor", w["c_floor"])]
    for f in fabrics:
        lay_conditions += [setting(f"fabric:{f}", "max_plies", w["c_max_plies"].format(fabric=f)),
                           setting(f"fabric:{f}", "end_allowance_in", w["c_end"].format(fabric=f)),
                           setting(f"fabric:{f}", "splice_allowance", w["c_splice"].format(fabric=f))]
    marker_rows = tables(view, lang, units)[w["t_markers"]]
    layplan = K.Section(
        "layplan", "table", w["layplan"], w["q_layplan"], lay_conditions,
        answer=K.Answer(w["layplan_label"], _int(out["counts"]["spreads"]),
                        w["spread_unit"] if out["counts"]["spreads"] == 1 else w["spreads_unit"],
                        [w["layplan_line"].format(plies=_int(out["counts"]["plies"]),
                                                  pieces=_int(out["order"]["pieces_cut"]), ordered=_int(order_q),
                                                  over=_int(out["order"]["over"])),
                         w["markers_line"].format(markers=n_markers, s=_plural(n_markers))]),
        visuals=[K.BarChart(w["chart_lays"],
                            w["chart_lays_caption"].format(table=f"{(table_len * YD_TO_M if metric else table_len):.4g}",
                                                           u=lu),
                            [str(m["number"]) for m in out["markers"]],
                            [m["lay_length_yd"] * (YD_TO_M if metric else 1) for m in out["markers"]],
                            [L(m["lay_length_yd"], 2) for m in out["markers"]], None, w["marker"], lu)]
        if n_markers > 1 else [],
    )
    layplan.tables = [K.Table(w["marker_list"], marker_rows[0], [[str(v) for v in r] for r in marker_rows[1:]],
                              [10, 34, 26, 14, 14, 16, 14, 20, 20], {0, 4, 5, 6, 7, 8})]

    # 3. Fabric and rolls
    groups = bom["groups"]
    mat_conditions = [order_cond]
    for f in fabrics:
        mat_conditions += [setting(f"fabric:{f}", "roll_length_yd", w["c_roll"].format(fabric=f)),
                           setting(f"fabric:{f}", "end_allowance_in", w["c_end"].format(fabric=f)),
                           setting(f"fabric:{f}", "splice_allowance", w["c_splice"].format(fabric=f))]
    tiles = [K.Tile("stack", w["tile_fabric"], f'{L(bom["fabric_yd"])} {lu}',
                    f'{L(bom["fabric_yd_per_piece"], 4)} {lu} {w["per_piece"]}'),
             K.Tile("package", w["tile_rolls"], _int(bom["rolls"]),
                    w["groups"].format(n=len(groups), s=_plural(len(groups))))]
    for g in groups:
        tiles.append(K.Tile("package", g["group"], w["roll_n"].format(n=_int(g["rolls"]), s=_plural(g["rolls"])),
                            f'{L(g["fabric_yd"])} {lu}'))
    materials = K.Section(
        "materials", "stack", w["materials"], w["q_materials"], mat_conditions,
        answer=K.Answer(w["materials_label"], L(bom["fabric_yd"]), lu,
                        [w["materials_line"].format(ypp=L(bom["fabric_yd_per_piece"], 4), u=lu, rolls=_int(bom["rolls"]),
                                                   s=_plural(bom["rolls"]))]),
        tiles=tiles,
    )

    sections = [hours, layplan, materials]
    cover = [
        K.CoverLine("clock", w["hours"], _num(c["cutting_hours"], 1), w["h"], fit, "hours"),
        K.CoverLine("table", w["layplan"], _int(out["counts"]["spreads"]),
                    w["spread_unit"] if out["counts"]["spreads"] == 1 else w["spreads_unit"],
                    w["markers_line"].format(markers=n_markers, s=_plural(n_markers)), "layplan"),
        K.CoverLine("stack", w["materials"], L(bom["fabric_yd"]), lu,
                    w["materials_line"].format(ypp=L(bom["fabric_yd_per_piece"], 4), u=lu, rolls=_int(bom["rolls"]),
                                                   s=_plural(bom["rolls"])),
                    "materials"),
    ]
    if costs:
        cost = out["cost"]
        labor = cost["labor_by_activity"]
        cost_conditions = [order_cond] + [setting("site", n) for n in ("rate_spreading", "rate_cutting",
                                                                       "rate_handling", "rate_marker_making",
                                                                       "marker_cost_per_yd")]
        parts = [(w[k], v) for k, v in labor.items() if v > 0] + [(w["marker_paper"], cost["marker"])]
        sections.append(K.Section(
            "cost", "coin", w["cost"], w["q_cost"], cost_conditions,
            answer=K.Answer(w["cost_label"], _num(cost["per_piece"], 4), "$",
                            [w["cost_line"].format(labor=_num(cost["labor"], 2), marker=_num(cost["marker"], 2),
                                                   total=_num(cost["total"], 2))]),
            visuals=[K.Split(w["chart_cost"], w["chart_cost_caption"],
                             [(lab, v, _num(v, 2), colors[i % len(colors)]) for i, (lab, v) in enumerate(parts)])],
        ))
        cover.append(K.CoverLine("coin", w["cost"], _num(cost["per_piece"], 4), "$ " + w["per_piece"],
                                 w["cost_line"].format(labor=_num(cost["labor"], 2), marker=_num(cost["marker"], 2),
                                                       total=_num(cost["total"], 2)), "cost"))

    # Each section carries its own math, from the tree the page shows.
    math = mathview.build(view, lang, units)
    by_key = {s.key: s for s in sections}
    for step in math.steps:
        groups_of: dict[str, list] = {}
        for f in step["formulas"]:
            groups_of.setdefault(section_of(step["key"], f.code, costs), []).append(f.parts(lang))
        for key, parts in groups_of.items():
            if key in by_key:
                by_key[key].math.append(K.MathStep(step["title"], step["result"], parts))

    run_at = str(view.get("created_at") or "")[:16].replace("T", " ") or w["preview"]
    # Solo mode has no accounts: the run was made by whoever uses this computer, as embroidery says it.
    meta = (w["meta_solo"] if view.get("created_by") == "solo" else w["meta"]).format(result=view["name"], by=view.get("created_by") or "—", at=run_at,
                            profile=view.get("profile", ""), version=view.get("settings_version", ""),
                            units=w["units_metric"] if metric else w["units_us"])
    words = K.Words(report=w["report"], answers=w["answers"], section_of=w["section_of"], go_to=w["go_to"],
                    conditions=w["conditions"], answer=w["answer"], math=w["math"], math_lead=w["math_lead"],
                    appendix=w["appendix"], appendix_lead=w["appendix_lead"], defaults=w["defaults"],
                    defaults_lead=w["defaults_lead"], no_defaults=w["no_defaults"], standalone=w["standalone"],
                    footer=f'{w["app"]} · {w["by"]} · {w["page"]}')
    appendix = []
    widths = {w["t_lines"]: [10, 26, 14, 18, 22, 16, 16, 14, 16, 14],
              w["t_markers"]: [10, 34, 26, 14, 14, 16, 14, 20, 20],
              w["t_spreads"]: [18, 18, 34, 12, 16, 18, 62, 16], w["t_bom"]: [50, 30, 20, 30, 30],
              w["t_settings"]: [60, 22, 20, 30, 38], w["t_notes"]: [26, 144]}
    for name, rows in tables(view, lang, units).items():
        width = widths.get(name, [70, 50, 50])
        numeric = {k for k, v in enumerate(rows[1] if len(rows) > 1 else []) if isinstance(v, (int, float))}
        appendix.append(K.Table(name, [str(v) for v in rows[0]], [[str(v) for v in r] for r in rows[1:]], width,
                                numeric))
    return K.Report(w["app"], view["name"], meta, words, cover, [], sections, appendix)


def to_pdf(view: dict, lang: str = "en", units: str = "us") -> bytes:
    return report_kit.render(pdf_report(view, lang, units))


# ----------------------------------------------------------------------------------------------- the workbook
ANSWER_CODE = {"hours": "hours", "layplan": None, "materials": None, "cost": "cost_piece"}
NUMBER_FORMAT = {"hours": "#,##0.0", "layplan": "#,##0", "materials": "#,##0.0", "cost": "#,##0.0000"}


def _source(q, w: dict) -> str:
    kind = q.src.split(":", 1)[0]
    return {"input": w["src_input"], "setting": w["src_setting"], "plan": w["src_plan"]}.get(kind, "")


def to_xlsx(view: dict, lang: str = "en", units: str = "us") -> bytes:
    """The report as a workbook, in the PDF's order: a summary with one line per answer and a link to its sheet, a
    sheet per section (question, conditions, answer, and its math as live formulas on named cells), the inputs those
    formulas start from, then the full tables. Change an input on the Inputs sheet and every section recalculates."""
    from openpyxl.styles import Alignment, Border, PatternFill, Side
    from openpyxl.workbook.defined_name import DefinedName
    from openpyxl.worksheet.hyperlink import Hyperlink

    K, w = report_kit, W[lang]
    layout = pdf_report(view, lang, units)
    math = mathview.build(view, lang, units)
    costs = _shows_cost(view)
    wb = Workbook()
    sans, display, mono = "Source Sans 3", "Archivo", "Consolas"
    band = PatternFill("solid", fgColor=K.BAND)
    answer_fill = PatternFill("solid", fgColor=K.ANSWER)
    warn_fill = PatternFill("solid", fgColor=K.WARN_SOFT)
    line = Side(style="thin", color=K.BORDER)
    boxed = Border(top=line, bottom=line, left=line, right=line)
    head = Font(name=sans, bold=True, color=K.INK, size=11)
    body = Font(name=sans, color=K.INK, size=11)
    strong = Font(name=sans, bold=True, color=K.INK, size=11)
    muted = Font(name=sans, color=K.MUTED, size=10)
    heading = Font(name=display, bold=True, color=K.INK, size=13)
    title_font = Font(name=display, bold=True, color=K.INK, size=18)
    code_font = Font(name=mono, color=K.SUBTLE, size=10)
    wrap = Alignment(wrap_text=True, vertical="top")
    widths = {"A": 6, "B": 44, "C": 24, "D": 16, "E": 14, "F": 66, "G": 58}

    def header_row(ws, row: int, values: list, start: int = 1):
        for k, v in enumerate(values, start=start):
            cell = ws.cell(row, k, v)
            cell.font, cell.fill, cell.border = head, band, boxed

    names = {code: code for code in math.inputs}
    names.update({f.code: f.code for s in math.steps for f in s["formulas"]})

    def define(code: str, ws, row: int):
        wb.defined_names[code] = DefinedName(code, attr_text=f"'{ws.title}'!$D${row}")

    summary = wb.active
    summary.title = w["summary"][:31]
    sheets = {s.key: wb.create_sheet(s.title[:31]) for s in layout.sections}
    inputs = wb.create_sheet(w["inputs_sheet"][:31])

    inputs.cell(1, 1, w["inputs_sheet"]).font = title_font
    inputs.cell(2, 1, w["inputs_lead"]).font = muted
    header_row(inputs, 4, [w["step"], w["name"], w["code"], w["value"], w["unit"], w["from"]])
    row = 5
    for code, q in math.inputs.items():
        inputs.cell(row, 2, q.label).font = body
        inputs.cell(row, 3, code).font = code_font
        inputs.cell(row, 4, q.value).font = strong
        inputs.cell(row, 6, _source(q, w)).font = muted
        define(code, inputs, row)
        row += 1
    for col, width in widths.items():
        inputs.column_dimensions[col].width = width

    total = len(layout.sections)
    for n, section in enumerate(layout.sections, start=1):
        ws = sheets[section.key]
        for col, width in widths.items():
            ws.column_dimensions[col].width = width
        ws.cell(1, 1, f'{w["section_of"].format(n=n, total=total)} · {w["app"]} · {view["name"]}').font = muted
        ws.cell(2, 1, section.title).font = title_font
        q = ws.cell(3, 1, _cell(section.question))
        q.font, q.alignment = Font(name=sans, size=12, color=K.INK), wrap
        ws.merge_cells(start_row=3, start_column=1, end_row=3, end_column=6)
        ws.row_dimensions[3].height = 32
        row = 5
        ws.cell(row, 1, w["conditions"]).font = heading
        row += 1
        header_row(ws, row, [w["condition"], w["value"], "", w["marks"]], start=2)
        for cond in section.conditions:
            row += 1
            ws.cell(row, 2, cond.label).font = body
            ws.cell(row, 3, _cell(cond.value)).font = strong
            tag = ws.cell(row, 5, ", ".join(cond.tags))
            tag.font = Font(name=sans, size=10, color=K.WARN if cond.warn else K.MUTED)
            if cond.warn:
                tag.fill = warn_fill
        row += 2
        ws.cell(row, 1, w["answer"]).font = heading
        row += 1
        a = section.answer
        for cc in range(2, 7):
            for rr in range(row, row + 2 + len(a.lines)):
                ws.cell(rr, cc).fill = answer_fill
        ws.cell(row, 2, a.label).font = Font(name=sans, bold=True, size=11, color=K.MUTED)
        code = ANSWER_CODE.get(section.key)
        big = ws.cell(row + 1, 2, f"={code}" if code in names else a.value)
        big.font = Font(name=display, bold=True, size=24, color=K.INK)
        big.number_format = NUMBER_FORMAT[section.key]
        big.alignment = Alignment(horizontal="left", vertical="center")
        ws.cell(row + 1, 3, a.unit).font = Font(name=display, bold=True, size=12, color=K.MUTED)
        ws.row_dimensions[row + 1].height = 30
        for k, text in enumerate(a.lines):
            ws.cell(row + 2 + k, 2, _cell(text)).font = Font(name=sans, bold=k == 0, size=10.5, color=K.MUTED)
        row += 3 + len(a.lines)
        for table in getattr(section, "tables", []):
            ws.cell(row, 1, table.title).font = heading
            row += 1
            header_row(ws, row, table.columns, start=2)
            for r_ in table.rows:
                row += 1
                for k, v in enumerate(r_, start=2):
                    ws.cell(row, k, _cell(v)).font = body
            row += 2
        for tile in section.tiles:
            ws.cell(row, 2, tile.label).font = body
            ws.cell(row, 3, _cell(tile.value)).font = strong
            ws.cell(row, 4, _cell(tile.detail)).font = muted
            row += 1
        row += 1

        ws.cell(row, 1, w["math"]).font = heading
        row += 1
        ws.cell(row, 1, w["math_xlsx_lead"]).font = muted
        row += 1
        for i, step in enumerate(math.steps, start=1):
            mine = [f for f in step["formulas"] if section_of(step["key"], f.code, costs) == section.key]
            if not mine:
                continue
            row += 1
            ws.cell(row, 1, step["title"]).font = Font(name=display, bold=True, size=11.5, color=K.INK)
            row += 1
            header_row(ws, row, [w["step"], w["name"], w["code"], w["value"], w["unit"], w["formula"], w["numbers"]])
            row += 1
            for f in mine:
                parts_ = f.parts(lang)
                ws.cell(row, 1, i).font = muted
                ws.cell(row, 2, f.label).font = body
                ws.cell(row, 3, f.code).font = code_font
                expr = mathview.excel(f.term, names)
                ws.cell(row, 4, f"=ROUND({expr},{f.decimals})" if f.decimals is not None else f"={expr}").font = strong
                ws.cell(row, 5, f.unit).font = muted
                ws.cell(row, 6, mathview.as_text(parts_["formula"])).font = body
                numbers = ws.cell(row, 7, mathview.as_text(parts_["values"]))
                numbers.data_type = "s"  # it starts with "=", and it is text to read, not a formula
                numbers.font = muted
                for col in (6, 7):
                    ws.cell(row, col).alignment = wrap
                define(f.code, ws, row)
                row += 1

    ws = summary
    ws.cell(1, 1, w["app"]).font = Font(name=display, bold=True, size=20, color=K.INK)
    ws.cell(2, 1, _cell(view["name"])).font = Font(name=display, bold=True, size=14, color=K.INK)
    ws.cell(3, 1, _cell(layout.meta)).font = muted
    ws.cell(5, 1, w["answers"]).font = heading
    header_row(ws, 6, [w["answer_col"], w["value"], w["unit"], w["detail"], w["go_to_sheet"]])
    keys = [s.key for s in layout.sections]
    row = 6
    for cover in layout.cover:
        row += 1
        for cc in range(1, 6):
            ws.cell(row, cc).fill = answer_fill
        ws.cell(row, 1, cover.label).font = Font(name=sans, bold=True, size=11, color=K.MUTED)
        code = ANSWER_CODE.get(cover.section)
        value = ws.cell(row, 2, f"={code}" if code in names else cover.value)
        value.font = Font(name=display, bold=True, size=16, color=K.INK)
        value.number_format = NUMBER_FORMAT[cover.section]
        ws.cell(row, 3, cover.unit).font = muted
        ws.cell(row, 4, _cell(cover.detail)).font = muted
        target = sheets[cover.section]
        link = ws.cell(row, 5, w["section_n"].format(n=keys.index(cover.section) + 1, sheet=target.title))
        link.hyperlink = Hyperlink(ref=link.coordinate, location=f"'{target.title}'!A1")
        link.font = Font(name=sans, bold=True, color=K.PRIMARY, underline="single")
        ws.row_dimensions[row].height = 26
    row += 2
    ws.cell(row, 1, w["standalone"]).font = muted
    for col, width in zip("ABCDE", (34, 18, 18, 70, 34), strict=True):
        ws.column_dimensions[col].width = width

    for name, rows in tables(view, lang, units).items():
        sheet = wb.create_sheet(name[:31])
        header_row(sheet, 1, rows[0])
        for r_ in rows[1:]:
            sheet.append(_safe(r_))
        for col in sheet.columns:
            width = max(len(str(c_.value or "")) for c_ in col)
            sheet.column_dimensions[col[0].column_letter].width = min(max(10, width + 2), 70)
            for c_ in col[1:]:
                c_.font = body
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ----------------------------------------------------------------------------------------------- the hand-off file
def to_handoff(view: dict, lang: str = "en", units: str = "us") -> bytes:
    """The JSON hand-off file: minutes and quantities only, never rates or cost, whoever exports it. Always in
    English and US units: it is read by another app, not a person."""
    out = view["output"]
    m, counts, bom = out["minutes"], out["counts"], out["bom"]
    estimated = {row["name"] for row in view["settings_used"] if row.get("estimate") and row["scope"] == "site"}

    def src(*names):
        return "estimated" if any(n in estimated for n in names) else "default"

    def line(step, resource, driver, count, minutes, source):
        return {"area": "Cutting", "step": step, "resource": resource, "driver": driver, "count": count,
                "minutes_per_unit": minutes / count if count else 0.0, "minutes": minutes, "source": source}

    work = [
        line("Print marker", "Plotter", "marker yards", bom["marker_yd"], m["printing"], src("plotter_min_per_yd")),
        line("Plotter handling", "Support crew", "marker jobs", counts["marker_jobs"], m["plotter_handling"],
             src("plotter_handling_min")),
        line("Spread", "Crew", "plies", counts["plies"], m["spreading"], src("spread_fixed_min", "spread_per_yd_min")),
        line("Load rolls", "Crew", "rolls", bom["rolls"], m["roll_loading"], src("roll_loading_min")),
        line("Cut", "Crew", "spreads", counts["spreads"], m["cutting"], src("cut_min_per_in", "drill_min_per_hole")),
        line("Handle stacks", "Crew", "stacks", counts["stacks"], m["handling"],
             src("bundling_min", "numbering_min", "racking_min", "ticket_per_piece_min")),
    ]
    if out["capacity"]["marker_making_on"]:
        work.append(line("Make marker", "Marker maker", "new markers", counts["new_markers"], m["marker_making"],
                         src("marker_making_min")))
    material = [{"item": f"Fabric {g['group']}", "unit": "yd", "quantity": g["fabric_yd"], "waste_percent": 0,
                 "source": "derived"} for g in bom["groups"]]
    material += [{"item": f"Fabric rolls {g['group']}", "unit": "rolls", "quantity": g["rolls"], "waste_percent": 0,
                  "source": "derived"} for g in bom["groups"]]
    material.append({"item": "Marker paper", "unit": "yd", "quantity": bom["marker_yd"], "waste_percent": 0,
                     "source": "derived"})
    data = {
        "format_version": FORMAT_VERSION,
        "conventions_version": CONVENTIONS_VERSION,
        "calculator": "cutting-room",
        "app_version": APP_VERSION,
        "purpose": "crp",
        "created_at": view["created_at"],
        "settings_version": view["settings_version"],
        "order": {"name": view["name"], "quantity": out["order"]["quantity"], "unit": "pieces"},
        "work_lines": work,
        "material_lines": material,
        "flags": list(out.get("flags", [])) + list(out["warnings"]),
    }
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


EXPORTS = {
    "csv": ("text/csv", to_csv),
    "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", to_xlsx),
    "pdf": ("application/pdf", to_pdf),
    "json": ("application/json", to_handoff),
}
