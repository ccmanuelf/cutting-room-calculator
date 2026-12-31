"""Exports of a result: CSV, XLSX and PDF for people, and the JSON hand-off file (conventions note v1.4, section 6).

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
from dataclasses import dataclass, field
from decimal import Decimal
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from . import APP_VERSION, live, mathview, report_kit, words
from .auth import DEMO_NAME
from .engine.rounding import plain, significant

FORMAT_VERSION = 2
CONVENTIONS_VERSION = "1.4"
YD_TO_M = 0.9144


def _num(value: float, places: int) -> str:
    return f"{mathview.half_up(value, places):,.{places}f}"


def _int(value) -> str:
    return _num(value, 0)


# ----------------------------------------------------------------------------------------------- the words
W = {
    "en": {
        "app": "Cutting room calculator", "by": "Made by Manuel Campos for the manufacturing industry",
        "page": "Page {n}",
        "result": "Result", "product": "Product or style", "description": "Description",
        "product_line": "Product: {product}", "no_product": "The order names no product",
        "not_named": "not named in the order",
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
        "meta_demo": "{result} · run on the public demo on {at} · {profile}, settings version {version} · {units}",
        "units_us": "US units (yd, in)", "units_metric": "metric units (m, cm)",
        "preview": "not saved",
        # sections
        "hours": "Cutting hours and capacity", "layplan": "Marker list and lay plan", "materials": "Fabric and rolls",
        "cost": "Cost",
        "q_hours": "How many cutting hours does this order take with the crews as they are, and what does the room "
                   "cut in a week at this mix?",
        "q_layplan": "How is the order spread and cut, and which markers does the nesting team draw?",
        "q_materials": "How much fabric does the order use, and how many rolls does each fabric and color group "
                       "need?",
        "q_cost": "What does cutting this order cost, by activity, and per piece?",
        "people": "People and crew hours",
        "q_people": "Who does the work, and how many hours of work does each crew put into this order?",
        "people_label": "Crew work hours for this order",
        "people_cutting": "Cutting crew: {h} h of work for {n} {people}, who spread, load rolls and cut.",
        "people_support": "Support crew: {h} h of work for {n} {people}, who handle the stacks, the plotter and new "
                          "markers.",
        "people_none": "No support crew: the cutting crew also handles the stacks, the plotter and new markers.",
        "hours_label": "Cutting hours for this order", "h": "h",
        "hours_line": "{shifts} {shift_word} of {shift} h, set by the {by}.",
        "shift_one": "shift", "shift_many": "shifts",
        "by_crew": "cutting crew", "by_support": "support crew", "by_plotters": "plotters", "by_tables": "tables",
        "fits": "Fits your {hz}-shift horizon ({hours} h).",
        "over": "Needs {extra} more cutting hours than your {hz}-shift horizon, about {n} extra shift{s}, with the "
                "same crews.",
        "capacity_line": "{pw} pieces a week at this mix · {plw} plies a week · {ph} pieces per shift hour.",
        "chart_hours": "Hours by resource", "chart_hours_caption":
            "Hours each resource needs for this order; the one with most hours per shift sets the pace.",
        "crew_h": "Cutting crew", "support_h": "Support crew", "plotter_h": "Plotters", "table_h": "Tables",
        "hours_axis": "Hours",
        "chart_minutes": "Crew minutes by activity", "chart_minutes_caption":
            "Where the crews' {total} minutes go. Printing runs on the plotters, apart from the crews.",
        "spreading": "Spreading", "roll_loading": "Roll loading", "cutting": "Cutting", "handling": "Bundling and ticketing",
        "plotter_handling": "Plotter handling", "marker_making": "Marker making", "printing": "Marker printing",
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
        "c_crew": "Cutting crew (fixed)", "c_support": "Support crew (fixed)", "c_people": "{n} {people}", "person_one": "person", "person_many": "people", "c_plotters": "Plotters", "c_tables": "Tables",
        "legal": "legal maximum for {year}",
        "c_shift": "Shift", "c_eff": "Efficiency", "c_week": "Hours per week", "c_horizon": "Horizon",
        "c_shifts": "{n} shift{s}", "c_ticketing": "Ticketing", "per_stack": "per stack", "per_piece_t": "per piece",
        "c_optimize": "Lay plan aims for", "fewest_spreads": "fewest spreads", "shortest_lay": "shortest lays",
        "c_styles": "Keep a style family together", "c_over": "Pieces over the order allowed",
        "on": "on", "off": "off", "yes": "yes", "no": "no",
        "c_max_plies": "{fabric}: maximum plies", "c_end": "{fabric}: end allowance", "c_roll": "{fabric}: roll length",
        "c_splice": "{fabric}: splice allowance", "c_relax": "{fabric}: relaxation", "c_floor": "Preferred lowest ply height",
        "c1_max_plies": "Maximum plies", "c1_end": "End allowance", "c1_roll": "Roll length",
        "c1_splice": "Splice allowance", "c1_relax": "Relaxation",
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
        "inputs_lead": "The named cells every formula starts from. Change one and every sheet recalculates; only the "
                       "flags and warnings stay as this run found them.",
        "code": "Code", "formula": "Formula", "numbers": "Numbers", "step": "Step", "name": "Name", "from": "From",
        "answer_col": "Answer", "detail": "Detail", "go_to_sheet": "Go to", "section_n": "Section {n}: {sheet}",
        "summary": "Summary",
        "math_xlsx_lead": "Live formulas on named cells. Each keeps its whole value; only its display is rounded.",
        "condition": "Condition",
        "src_input": "order line", "src_choice": "run choice", "src_plan": "lay plan", "src_setting": "setting",
        "src_default": "default", "src_estimated": "estimated", "src_mapped": "legal maximum",
        "src_entered": "entered", "src_sample": "sample's own setting", "src_earlier": "before this setting",
    },
    "es": {
        "app": "Calculadora de sala de corte", "by": "Hecho por Manuel Campos para la industria manufacturera",
        "page": "Página {n}",
        "result": "Resultado", "product": "Producto o estilo", "description": "Descripción",
        "product_line": "Producto: {product}", "no_product": "La orden no nombra un producto",
        "not_named": "no se nombra en la orden",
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
        "meta_demo": "{result} · calculado en la demostración pública el {at} · {profile}, versión de configuración {version} · {units}",
        "units_us": "unidades de EE. UU. (yd, in)", "units_metric": "unidades métricas (m, cm)",
        "preview": "sin guardar",
        "hours": "Horas de corte y capacidad", "layplan": "Lista de trazos y plan de tendidos",
        "materials": "Tela y rollos", "cost": "Costo",
        "q_hours": "¿Cuántas horas de corte toma esta orden con las cuadrillas como están, y cuánto corta la sala en "
                   "una semana con esta mezcla?",
        "q_layplan": "¿Cómo se tiende y se corta la orden, y qué trazos dibuja el equipo de trazado?",
        "q_materials": "¿Cuánta tela usa la orden, y cuántos rollos necesita cada grupo de tela y color?",
        "q_cost": "¿Cuánto cuesta cortar esta orden, por actividad y por pieza?",
        "people": "Personas y horas de cuadrilla",
        "q_people": "¿Quién hace el trabajo, y cuántas horas de trabajo pone cada cuadrilla en esta orden?",
        "people_label": "Horas de trabajo de las cuadrillas en esta orden",
        "people_cutting": "Cuadrilla de corte: {h} h de trabajo para {n} {people}, que tienden, cargan rollos y "
                          "cortan.",
        "people_support": "Cuadrilla de apoyo: {h} h de trabajo para {n} {people}, que manejan los bultos, el plotter "
                          "y los trazos nuevos.",
        "people_none": "Sin cuadrilla de apoyo: la cuadrilla de corte también maneja los bultos, el plotter y los "
                       "trazos nuevos.",
        "hours_label": "Horas de corte de esta orden", "h": "h",
        "hours_line": "{shifts} {shift_word} de {shift} h, marcados por {by}.",
        "shift_one": "turno", "shift_many": "turnos",
        "by_crew": "la cuadrilla de corte", "by_support": "la cuadrilla de apoyo", "by_plotters": "los plotters",
        "by_tables": "las mesas",
        "fits": "Cabe en su horizonte de {hz} turno{hs} ({hours} h).",
        "over": "Necesita {extra} horas de corte más que su horizonte de {hz} turno{hs}, unos {n} turno{s} extra, con "
                "las mismas cuadrillas.",
        "capacity_line": "{pw} piezas por semana con esta mezcla · {plw} capas por semana · {ph} piezas por hora "
                         "de turno.",
        "chart_hours": "Horas por recurso", "chart_hours_caption":
            "Horas que necesita cada recurso para esta orden; el que más horas pide por turno marca el ritmo.",
        "crew_h": "Cuadrilla de corte", "support_h": "Cuadrilla de apoyo", "plotter_h": "Plotters", "table_h": "Mesas",
        "hours_axis": "Horas",
        "chart_minutes": "Minutos de las cuadrillas por actividad", "chart_minutes_caption":
            "En qué se van los {total} minutos de las cuadrillas. La impresión corre en los plotters, aparte.",
        "spreading": "Tendido", "roll_loading": "Carga de rollos", "cutting": "Corte", "handling": "Bultos y etiquetado",
        "plotter_handling": "Manejo del plotter", "marker_making": "Hechura de trazos", "printing": "Impresión de trazos",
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
        "c_crew": "Cuadrilla de corte (fija)", "c_support": "Cuadrilla de apoyo (fija)", "c_people": "{n} {people}", "person_one": "persona", "person_many": "personas", "c_plotters": "Plotters", "c_tables": "Mesas",
        "legal": "máximo legal de {year}",
        "c_shift": "Turno", "c_eff": "Eficiencia", "c_week": "Horas por semana", "c_horizon": "Horizonte",
        "c_shifts": "{n} turno{s}", "c_ticketing": "Etiquetado", "per_stack": "por bulto", "per_piece_t": "por pieza",
        "c_optimize": "El plan busca", "fewest_spreads": "menos tendidos", "shortest_lay": "tendidos más cortos",
        "c_styles": "Mantener juntos los estilos", "c_over": "Se permiten piezas de más",
        "on": "sí", "off": "no", "yes": "sí", "no": "no",
        "c_max_plies": "{fabric}: capas máximas", "c_end": "{fabric}: margen por extremo",
        "c_roll": "{fabric}: largo del rollo", "c_splice": "{fabric}: margen de empalme",
        "c_relax": "{fabric}: reposo", "c_floor": "Altura mínima preferida", "c_table": "Largo de la mesa",
        "c1_max_plies": "Capas máximas", "c1_end": "Margen por extremo", "c1_roll": "Largo del rollo",
        "c1_splice": "Margen de empalme", "c1_relax": "Reposo",
        "c_rates": "Tarifas", "c_paper": "Papel e impresión de trazos",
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
        "inputs_lead": "Las celdas con nombre de donde parte cada fórmula. Cambie una y cada hoja se recalcula; solo "
                       "los avisos y advertencias quedan como los encontró esta corrida.",
        "code": "Código", "formula": "Fórmula", "numbers": "Números", "step": "Paso", "name": "Nombre",
        "from": "Origen", "answer_col": "Respuesta", "detail": "Detalle", "go_to_sheet": "Ir a",
        "section_n": "Sección {n}: {sheet}", "summary": "Resumen",
        "math_xlsx_lead": "Fórmulas vivas sobre celdas con nombre. Cada una guarda su valor completo; solo se redondea "
                          "lo que se muestra.",
        "condition": "Condición",
        "src_input": "línea de la orden", "src_choice": "opción de la corrida", "src_plan": "plan de tendidos",
        "src_setting": "ajuste", "src_default": "predeterminado", "src_estimated": "estimado",
        "src_mapped": "máximo legal", "src_entered": "capturado", "src_sample": "ajuste propio del ejemplo",
        "src_earlier": "antes de este ajuste",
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
        v = float(significant(v * factor, 6))
    return v, unit


def _value_text(row: dict, w: dict, metric: bool = False) -> str:
    v, unit = _shown_setting(row, metric)
    if isinstance(v, bool):
        return w["on"] if v else w["off"]
    if v is None or v == "":
        return "—"
    return f"{plain(v)} {unit}".strip() if isinstance(v, (int, float)) else str(v)


# ----------------------------------------------------------------------------------------------- the figures
class Refs:
    """The workbook's named cells for one run, found by what they stand for. A figure gets a cell's name only when
    that cell holds the figure itself (checked here), so a name can never stand for a different number."""

    def __init__(self, view: dict, units: str, math=None, lang: str = "en"):
        self.math = math or mathview.build(view, "en", units)
        self.lang = lang
        self.vals = {code: q.value for code, q in self.math.inputs.items()}
        for step in self.math.steps:
            for f in step["formulas"]:
                self.vals[f.code] = f.value
        self.by_src = {q.src: code for code, q in self.math.inputs.items() if q.src}
        self.k = YD_TO_M if units == "metric" else 1.0
        self.multi = len(view["output"]["markers"]) > 1

    def has(self, code: str) -> bool:
        return code in self.vals

    def first(self, *codes: str) -> str | None:
        return next((c for c in codes if c in self.vals), None)

    def num(self, value: float, expr: str | None, places: int | None = 0, computed: float | None = None,
            unit: str = "") -> live.X:
        """`value` as the run gives it; `expr` the formula on named cells, kept only when it gives that value."""
        if expr is not None:
            got = self.vals.get(expr) if computed is None else computed
            if got is None or abs(got - value) > 1e-9 * max(1.0, abs(value)):
                expr = None
        return live.X(value, expr, places, unit)

    def code(self, value: float, code: str | None, places: int | None = 0, scale: float = 1.0, unit: str = "") -> live.X:
        """A figure that is one named cell, times `scale` (a unit's factor)."""
        if code is None or code not in self.vals:
            return live.X(value, None, places, unit)
        expr = code if scale == 1 else f"({code})*{mathview.show_number(scale)}"
        return self.num(value, expr, places, self.vals[code] * scale, unit)

    def summed(self, value: float, codes: list[str | None], places: int = 0, scale: float = 1.0) -> live.X:
        if not codes or any(c is None or c not in self.vals for c in codes):
            return live.X(value, None, places)
        body = codes[0] if len(codes) == 1 else "(" + "+".join(codes) + ")"
        expr = body if scale == 1 else f"({body})*{mathview.show_number(scale)}"
        return self.num(value, expr, places, sum(self.vals[c] for c in codes) * scale)

    def total(self, key: str) -> str | None:
        """An order total: its own formula when the order has more than one marker, else the one marker's."""
        return self.first(key, f"{key}_m1") if not self.multi else self.first(key)

    # per marker, per line and per group
    def spreads(self, k: int): return self.first(f"spreads_m{k}", f"plan_spreads_m{k}")
    def plies(self, k: int): return self.first(f"plies_m{k}", f"plan_plies_m{k}")

    def sets(self, row: int, k: int): return self.first(f"sets_{row}", f"bites_{row}_m{k}")

    def cut(self, row: int, k: int): return self.first(f"pieces_cut_{row}_m{k}" if self.multi else f"pieces_cut_{row}")

    def group(self, name: str) -> str:
        return mathview._code(name)


def setting_x(refs: Refs, row: dict, metric: bool, value=None) -> live.X | None:
    """A numeric setting as the page shows it (converted in metric), on its Inputs cell when it has one."""
    v, unit = row["value"] if value is None else value, row.get("unit") or ""
    if unit in ("count", "on/off"):
        unit = ""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    factor = 1.0
    if metric and unit in METRIC_UNITS:
        factor, unit = METRIC_UNITS[unit]
    code = refs.by_src.get(f'setting:{row["scope"]}:{row["name"]}')
    unit = words.unit(unit, refs.lang)
    scale = factor
    if code is not None and refs.vals[code] and abs(refs.vals[code] - float(v)) > 1e-12 * max(1.0, abs(float(v))):
        scale = factor * float(v) / refs.vals[code]  # a percentage kept as a decimal: efficiency 80 % is 0.8
    return refs.code(float(v) * factor, code, None, scale, unit)


def _setting_value(refs: Refs, row: dict, w: dict, metric: bool):
    x = setting_x(refs, row, metric)
    if x is not None:
        return x
    v = row["value"]
    if isinstance(v, bool):
        return w["on"] if v else w["off"]
    return "—" if v is None or v == "" else str(v)


def _source_word(row: dict, w: dict) -> str:
    return w.get(f'src_{row.get("source")}', row.get("source") or "")


def tables(view: dict, lang: str = "en", units: str = "us", live_cells: bool = False,
           refs: Refs | None = None) -> dict[str, list[list]]:
    """Every table the page shows, header first: the appendix of the PDF and the XLSX, and the whole CSV. With
    `live_cells`, each figure comes as a live.X the workbook writes as a formula on its Inputs."""
    w = W[lang]
    out = view["output"]
    metric = units == "metric"
    lu = "m" if metric else "yd"
    refs = refs or Refs(view, units, lang=lang)
    k = refs.k
    markers = {m["number"]: m for m in out["markers"]}
    rows_of_group = {}
    for m in out["markers"]:
        rows_of_group.setdefault(m["group"], [])
        for item in m["items"]:
            if item["row"] not in rows_of_group[m["group"]]:
                rows_of_group[m["group"]].append(item["row"])

    def length(value_yd, code, places=2):
        return refs.code(value_yd * k, code, places, k)

    lines = [[w["row"], w["style"], w["size"], w["color"], w["fabric"], w["marker"], w["ordered"], w["splice"],
              w["cut"], w["over_col"]]]
    for ln in out["lines"]:
        row = ln["row"]
        ordered = refs.code(ln["quantity"], f"quantity_{row}")
        cut = refs.summed(ln["pieces_cut"], [refs.cut(row, m["number"]) for m in out["markers"]
                                             if any(i["row"] == row for i in m["items"])])
        lines.append([row, ln["item"], ln["size"], ln["color"], ln["fabric_type"], ln["marker"], ordered,
                      refs.code(ln["splice_pieces"], f"splice_pieces_{row}"), cut, cut - ordered])
    mlist = [[w["number"], w["group"], w["style"], w["size"], w["sets"], w["copies"], w["plies"],
              f'{w["length"].replace("yd", lu)}', f'{w["lay"].replace("yd", lu)}']]
    for m in out["markers"]:
        n = m["number"]
        for j, item in enumerate(m["items"]):
            first = j == 0
            mlist.append([n if first else "", m["group"] if first else "", item["style"], item["size"],
                          refs.code(item["sets"], refs.sets(item["row"], n)),
                          refs.code(m["copies"], refs.spreads(n)) if first else "",
                          refs.code(m["plies"], refs.plies(n)) if first else "",
                          length(m["marker_length_yd"], f"marker_len_m{n}", 3) if first else "",
                          length(m["lay_length_yd"], f"lay_m{n}") if first else ""])
    spreads = [[w["spread"], w["marker"], w["group"], w["plies"], w["lay"].replace("yd", lu),
                w["fabric_yd"].replace("yd", lu), w["items"], w["pieces"]]]
    for s in out["spreads"]:
        items = "; ".join(f'{w["row"]} {i["row"]} {i["item"]} {i["size"]}'.strip() + f' × {i["pieces_per_ply"]}'
                          for i in s["items"])
        n = s.get("marker")
        pl, lay = (refs.plies(n), f"lay_m{n}") if n in markers else (None, None)
        plies = refs.code(s["plies"], pl)
        fabric = refs.num(s["fabric_yd"] * k, f"({pl})*({lay})*{mathview.show_number(k)}" if pl else None, 2,
                          refs.vals[pl] * refs.vals[lay] * k if pl and refs.has(lay) else None)
        per_ply = [refs.sets(i["row"], n) for i in s["items"]] if n in markers else []
        pieces = refs.num(s["pieces"], f"({pl})*(" + "+".join(per_ply) + ")" if pl and all(per_ply) else None, 0,
                          refs.vals[pl] * sum(refs.vals[c] for c in per_ply) if pl and all(per_ply) else None)
        spreads.append([s["index"], s.get("marker", ""), s["group"], plies, length(s["lay_length_yd"], lay), fabric,
                        items, pieces])
    mi = out["minutes"]
    minute_codes = {"spreading": refs.total("spreading"), "roll_loading": refs.first("roll_loading"),
                    "cutting": refs.total("cutting"), "handling": refs.total("handling"),
                    "plotter_handling": refs.total("plotter_handling"), "marker_making": refs.first("marker_making"),
                    "printing": refs.total("printing")}
    minutes = [[w["item"], w["value"], w["unit"]]] + [
        [w[key], refs.code(mi[key], minute_codes[key], 2), "min"] for key in minute_codes]
    c = out["capacity"]
    printing = minute_codes["printing"]
    capacity = [[w["item"], w["value"], w["unit"]],
                [w["hours_label"], refs.code(c["cutting_hours"], "hours", 1), "h"],
                [w["c_shifts"].format(n="", s="s").strip().capitalize() if lang == "en" else "Turnos",
                 refs.code(c["shifts"], "shifts", 2), "shifts" if lang == "en" else "turnos"],
                # The crews' hours as the tiles and the people section show them: they add up to the work hours.
                *[[w[key], part, "h"] for key, part in zip(("crew_h", "support_h"), crew_parts(refs, c), strict=True)],
                [w["plotter_h"], refs.num(c["plotter_hours"], f"({printing})/60" if printing else None, 2,
                                          refs.vals[printing] / 60 if printing else None), "h"],
                [w["table_h"], refs.code(c["table_hours"], refs.first("table_hours"), 2), "h"],
                [w["pcs_week"].capitalize(), refs.code(c["pieces_per_week"], "pieces_week"), ""],
                [w["c_week"], refs.code(c["hours_per_week"], "week", None), "h"],
                [w["c_horizon"], refs.code(c["horizon_shifts"], "horizon"), ""],
                [w["c_crew"], refs.code(c["crew"], "crew"), ""],
                [w["c_support"], refs.code(c["support_crew"], "support"), ""]]
    bom = [[w["group"], w["fabric_yd"].replace("yd", lu), w["rolls"], w["ordered"], w["cut"]]]
    for g in out["bom"]["groups"]:
        gc = refs.group(g["group"])
        mine = [m["number"] for m in out["markers"] if m["group"] == g["group"]]
        fabric_code = refs.first(f"fabric_group_{gc}") or (f"fabric_marker_m{mine[0]}" if len(mine) == 1 else None)
        rows = rows_of_group.get(g["group"], [])
        bom.append([g["group"], length(g["fabric_yd"], fabric_code, 1), refs.code(g["rolls"], f"rolls_group_{gc}"),
                    refs.summed(g["ordered"], [f"quantity_{r}" for r in rows]),
                    refs.summed(g["pieces"], [refs.cut(i["row"], n) for n in mine for i in markers[n]["items"]])])
    # The sections' order (the owner, Dec 22): the shift (hours and capacity), the fabric, the markers (the marker
    # list, its spreads and the order lines they cut), the people (minutes), then the cost; settings and notes close.
    result = {w["t_capacity"]: capacity, w["t_bom"]: bom, w["t_markers"]: mlist, w["t_spreads"]: spreads,
              w["t_lines"]: lines, w["t_minutes"]: minutes}
    if _shows_cost(view):
        cost = out["cost"]
        rate = {key: refs.by_src.get(f"setting:site:{name}") for key, name in
                (("spreading", "rate_spreading"), ("roll_loading", "rate_spreading"), ("cutting", "rate_cutting"),
                 ("handling", "rate_handling"), ("plotter_handling", "rate_handling"),
                 ("marker_making", "rate_marker_making"))}
        rows = []
        for key, v in cost["labor_by_activity"].items():
            mc, rc = minute_codes.get(key), rate.get(key)
            ok = mc is not None and rc is not None
            rows.append([w[key], refs.num(v, f"({mc})/60*({rc})" if ok else None, 2,
                                          refs.vals[mc] / 60 * refs.vals[rc] if ok else None), "$"])
        result[w["t_cost"]] = [[w["item"], w["value"], w["unit"]]] + rows + [
            [w["marker_paper"], refs.code(cost["marker"], "marker_cost", 2), "$"],
            ["Total", refs.code(cost["total"], "order_cost", 2), "$"],
            [w["per_piece"], refs.code(cost["per_piece"], "cost_piece", 4), "$"]]
    settings = [[w["setting"], w["value"], w["unit"], w["source"], w["marks"]]]
    for row in view["settings_used"]:
        mapped = row["name"] == "hours_per_week" and row["value"] in (None, "")
        x = setting_x(refs, row, metric, c["hours_per_week"] if mapped else None)
        if x is not None:
            value, unit = live.X(x.value, x.expr, None), x.unit
        else:
            value, unit = _shown_setting(row, metric)
            if isinstance(value, bool):
                value = w["on"] if value else w["off"]
            elif value is None or value == "":
                value = "—"
        settings.append([row["label"], value, words.unit(unit, lang), _source_word(row, w), ", ".join(_tags(row, w))])
    result[w["t_settings"]] = settings
    notes = [[w["kind"], w["message"]]] + [[w["flag"], words.note_text(f, lang)] for f in out.get("flags", [])] + [
        [w["warning"], words.note_text(x, lang)] for x in out["warnings"]]
    result[w["t_notes"]] = notes if len(notes) > 1 else notes + [[w["none"], ""]]
    if not live_cells:
        result = {name: [[live.plain(v) for v in r] for r in rows_] for name, rows_ in result.items()}
    return result


_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def _cell(value):
    """Text that a spreadsheet would read as a formula (an item named "=..." for example) is kept as text."""
    if isinstance(value, str) and value.startswith(_FORMULA_START):
        return "'" + value
    return value


def _safe(row: list) -> list:
    return [_cell(v) for v in row]


def about(view: dict) -> tuple[str, str]:
    """The product or style and the description the order names, as typed; a result saved before the fields existed
    names none."""
    inputs = view.get("inputs") or {}
    return (inputs.get("product") or "").strip(), (inputs.get("description") or "").strip()


def subject_line(view: dict, lang: str) -> str:
    """What the numbers are for: "Product: <product> · <description>", or a plain note that the order names none."""
    w = W[lang]
    named = " · ".join(part for part in about(view) if part)
    return w["product_line"].format(product=named) if named else w["no_product"]


def to_csv(view: dict, lang: str = "en", units: str = "us", tz: str | None = None) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    w = W[lang]
    product, description = about(view)
    writer.writerows(_safe(r) for r in ([w["result"], view["name"]],
                                        [w["product"], product or ("" if description else w["not_named"])],
                                        [w["description"], description]))
    writer.writerow([])
    for name, rows in tables(view, lang, units).items():
        writer.writerow([_cell(name)])
        writer.writerows(_safe(r) for r in rows)
        writer.writerow([])
    return buf.getvalue().encode("utf-8")


# ----------------------------------------------------------------------------------------------- the report
LAYPLAN_STEPS = {"order", "layplan"}
PLOTTER_CODES = ("printing",)  # plotter minutes: the plotters' hours, not a crew's
MATERIAL_CODES = ("fabric_marker", "fabric_group", "rolls", "fabric_all", "fabric_piece", "fabric_m")
CAPACITY_CODES = ("pieces_week", "plies_all_order", "plies_week", "pieces_hour", "pieces_all")
COST_CODES = ("cost_", "labor", "marker_cost", "order_cost", "marker_yd")


def shown_parts(total: live.X, a: live.X, b: live.X, places: int = 2) -> tuple[live.X, live.X]:
    """Two parts of a total, shown so they add up to the total as shown (the owner's Mac check, Dec 22: 6.49 + 0.49
    read 6.98 beside 6.99). Each part is rounded; when the two miss the rounded total by a hundredth, the part whose
    rounding moved it furthest the other way takes the hundredth. The figures themselves are not changed: only what
    is shown, and the workbook's cells give the same with formulas. frontend/src/lib/format.ts shownParts() is the
    same rule for the page."""
    t, ra, rb = (float(mathview.half_up(x.value, places)) for x in (total, a, b))  # as a spreadsheet's ROUND
    d = round(t - ra - rb, places)
    ka, kb = a.value - ra, b.value - rb
    to_a = (ka >= kb) if d > 0 else (ka <= kb)
    av = round(ra + (d if d and to_a else 0.0), places)
    bv = round(rb + (d if d and not to_a else 0.0), places)
    if total.expr is None or a.expr is None or b.expr is None:
        return live.X(av, None, places, a.unit), live.X(bv, None, places, b.unit)

    def r(e: str) -> str:
        return f"ROUND({e},{places})"
    gap = f"ROUND({r(total.expr)}-{r(a.expr)}-{r(b.expr)},{places})"
    ka_e, kb_e = f"(({a.expr})-{r(a.expr)})", f"(({b.expr})-{r(b.expr)})"
    a_e = f"{r(a.expr)}+IF({gap}>0,IF({ka_e}>={kb_e},{gap},0),IF({gap}<0,IF({ka_e}<={kb_e},{gap},0),0))"
    b_e = f"{r(b.expr)}+IF({gap}>0,IF({ka_e}>={kb_e},0,{gap}),IF({gap}<0,IF({ka_e}<={kb_e},0,{gap}),0))"
    return live.X(av, a_e, places, a.unit), live.X(bv, b_e, places, b.unit)


def crew_parts(refs: Refs, c: dict) -> tuple[live.X, live.X]:
    """The cutting and support crews' hours as every place shows them: each part rounded, and the two adding up to
    the crews' work hours as shown (shown_parts)."""
    crew_min, support_min = refs.first("crew_min"), refs.first("support_min")
    work = refs.code(c["work_hours"], "work_h", 2)
    crew_work = refs.num(c["crew_hours"], f"({crew_min})/60" if crew_min else None, 2,
                         refs.vals[crew_min] / 60 if crew_min else None)
    support_work = refs.num(c["support_hours"], f"({support_min})/60" if support_min else None, 2,
                            refs.vals[support_min] / 60 if support_min else None)
    return shown_parts(work, crew_work, support_work)


def cost_parts(refs: Refs, cost: dict) -> tuple[live.X, live.X]:
    """The labor and the marker paper where the two show beside the order's cost (the cost line; on the page also the
    cost tile and the minutes table's labor): each rounded, the two adding up to the cost as shown (shown_parts; the
    owner's Mac sweep, Dec 23: a large order's cost line missed its total by a hundredth). The cost table and its
    chart show the activities and the marker paper, each rounded alone. frontend/src/lib/format.ts costParts() is
    the same for the page."""
    return shown_parts(refs.code(cost["total"], "order_cost", 2), refs.code(cost["labor"], "labor", 2),
                       refs.code(cost["marker"], "marker_cost", 2))


def section_of(step_key: str, code: str, costs: bool) -> str:
    """Which report section shows a formula: each section carries the math behind its own answer."""
    if code.startswith(MATERIAL_CODES):
        return "materials"
    if code.startswith(COST_CODES):
        return "cost" if costs else "hours"
    if step_key in LAYPLAN_STEPS or code == "spreads_all":
        return "layplan"
    if step_key == "minutes" and not code.startswith(PLOTTER_CODES):
        return "people"
    return "hours"


@dataclass
class Part:
    """One section of the report with its live figures: the PDF prints their text, the workbook their formulas."""
    key: str
    icon: str
    title: str
    question: object
    conditions: list  # (label, value, tags, warn)
    label: str
    value: live.X
    unit: object
    lines: list
    tiles: list = field(default_factory=list)  # (icon, label, value, detail)
    tables: list = field(default_factory=list)  # (title, rows with a header first, widths, numeric columns)
    visuals: list = field(default_factory=list)
    ticks: tuple | None = None


@dataclass
class Cover:
    icon: str
    label: str
    value: live.X
    unit: object
    detail: object
    section: str


def layout(view: dict, lang: str = "en", units: str = "us") -> tuple[list[Cover], list[Part], Refs]:
    """Every section of the report, with each figure as a live value: the one source of the PDF and the workbook."""
    K, w = report_kit, W[lang]
    out = view["output"]
    c, mi, bom = out["capacity"], out["minutes"], out["bom"]
    st = _settings(view)
    costs = _shows_cost(view)
    choices = view["inputs"].get("choices", {})
    metric = units == "metric"
    lu = "m" if metric else "yd"
    refs = Refs(view, units, mathview.build(view, lang, units), lang)
    k = refs.k
    X, Live, Pick, Cond = live.X, live.Live, live.Pick, live.Cond

    def setting(scope, name, label=None) -> tuple:
        row = st.get((scope, name))
        if row is None:
            return (label or name, "—", [], False)
        return (label or row["label"], _setting_value(refs, row, w, metric), _tags(row, w), bool(row.get("estimate")))

    # A run saved before Dec 23 names each fabric type's own cutting values; since then the site has one set of them.
    by_fabric = any(scope.startswith("fabric:") for scope, _ in st)

    def cutting(name: str, key: str) -> list[tuple]:
        if by_fabric:
            return [setting(f"fabric:{f}", name, w[key].format(fabric=f)) for f in fabrics]
        return [setting("site", name, w["c1_" + key[2:]])]

    def plural(n: X) -> Pick:
        return Pick(n, "", "s")

    order_q = out["order"]["quantity"]
    n_lines = out["order"]["lines"]
    ordered = refs.summed(order_q, [f"quantity_{ln['row']}" for ln in out["lines"]])
    order_cond = (w["c_order"], Live(w["c_lines"], lines=n_lines, s=_plural(n_lines), pieces=ordered), [], False)
    fabrics = list(dict.fromkeys(g["fabric_type"] for g in bom["groups"]))
    crew = refs.code(int(c["crew"]), "crew")
    support = refs.code(int(c["support_crew"]), "support")
    hz = refs.code(c["horizon_shifts"], "horizon")
    shift = refs.code(c["shift_hours"], "shift", None)

    # 1. Cutting hours and capacity
    hours = refs.code(c["cutting_hours"], "hours", 1)
    past_expr = "(hours)-(horizon)*(shift)" if all(refs.has(x) for x in ("hours", "horizon", "shift")) else None
    past = refs.num(c["past_horizon_hours"], past_expr, 1,
                    refs.vals["hours"] - refs.vals["horizon"] * refs.vals["shift"] if past_expr else None) \
        if c["past_horizon_hours"] > 0 else X(c["past_horizon_hours"], past_expr, 1)
    extra = X(c["extra_shifts"], f"ROUNDUP(ROUND(({past_expr})/(shift),9),0)" if past_expr else None, 0)
    fit = Cond(f"({past_expr})>0.000000001" if past_expr else None, c["past_horizon_hours"] > 0,
               Live(w["over"], extra=past, hz=hz, hs=plural(hz), n=extra, s=plural(extra)),
               Live(w["fits"], hz=hz, hs=plural(hz),
                    hours=refs.num(c["horizon_hours"], "(horizon)*(shift)" if past_expr else None, 0,
                                   refs.vals["horizon"] * refs.vals["shift"] if past_expr else None)))
    bys = {"crew": w["by_crew"], "support": w["by_support"], "plotters": w["by_plotters"], "tables": w["by_tables"]}
    tested = all(refs.has(x) for x in ("shifts", "crew_shifts", "plot_shifts"))
    rest = Cond("(shifts)=(plot_shifts)" if tested else None, c["bottleneck"] == "plotters", bys["plotters"],
                bys["tables"])
    # Tested in the workbook even with no support crew, so a support crew entered there later can set the pace.
    rest = Cond("(shifts)=(sup_shifts)" if tested and refs.has("sup_shifts") else None,
                c["bottleneck"] == "support", bys["support"], rest)
    by = Cond("(shifts)=(crew_shifts)" if tested else None, c["bottleneck"] == "crew", bys["crew"], rest)
    shifts = refs.code(c["shifts"], "shifts", 2)
    week_row = st[("site", "hours_per_week")]
    week = refs.code(c["hours_per_week"], "week", None, unit="h")
    hour_conditions = [order_cond,
                       (w["c_crew"], Live(w["c_people"], n=crew, people=Pick(crew, w["person_one"], w["person_many"])),
                        [], False),
                       (w["c_support"], Live(w["c_people"], n=support,
                                             people=Pick(support, w["person_one"], w["person_many"])), [], False),
                       setting("site", "plotters", w["c_plotters"]), setting("site", "tables", w["c_tables"]),
                       setting("site", "shift_hours", w["c_shift"]), setting("site", "efficiency_pct", w["c_eff"]),
                       (w["c_week"], week, [] if week_row["value"] not in (None, "")
                        else [w["legal"].format(year=c["plan_year"])], False),
                       (w["c_horizon"], Live(w["c_shifts"], n=hz, s=plural(hz)), [], False),
                       (w["c_ticketing"], w["per_piece_t"] if choices.get("ticketing") == "piece" else w["per_stack"],
                        [], False)]
    for name in ("spread_fixed_min", "spread_per_yd_min", "cut_min_per_in", "drill_min_per_hole", "bundling_min",
                 "numbering_min", "racking_min", "roll_loading_min", "plotter_min_per_yd", "plotter_handling_min"):
        hour_conditions.append(setting("site", name))
    if choices.get("ticketing") == "piece":  # stack time then counts a ticket per piece too
        hour_conditions.append(setting("site", "ticket_per_piece_min"))
    relax = [f"fabric:{f}" for f in fabrics] if by_fabric else ["site"]
    for scope, cond in zip(relax, cutting("relaxation_h", "c_relax"), strict=True):
        if (st.get((scope, "relaxation_h")) or {}).get("value"):
            hour_conditions.append(cond)
    crew_shown, support_shown = crew_parts(refs, c)
    hour_parts = [(w["crew_h"], c["crew_hours"], c["shifts_crew"], crew_shown.value)]
    if c["support_crew"]:
        hour_parts.append((w["support_h"], c["support_hours"], c["shifts_support"], support_shown.value))
    hour_parts.append((w["plotter_h"], c["plotter_hours"], c["shifts_plotter"], c["plotter_hours"]))
    if c["relaxation_on"]:
        hour_parts.append((w["table_h"], c["table_hours"], c["shifts_table"], c["table_hours"]))
    picked = max(range(len(hour_parts)), key=lambda j: hour_parts[j][2])
    crew_total = mi["crew"] + mi["marker_making"]
    activity = [(key, mi[key]) for key in ("spreading", "roll_loading", "cutting", "handling", "plotter_handling",
                                           "marker_making") if mi[key] > 0]
    colors = [K.CHART_1, K.CHART_2, "9AA2B1", "DDE1E8", "5E6779", "B0B6C2"]
    hours_part = Part(
        "hours", "clock", w["hours"], w["q_hours"], hour_conditions, w["hours_label"], hours, w["h"],
        [Live(w["hours_line"], shifts=shifts, shift_word=Pick(shifts, w["shift_one"], w["shift_many"]), shift=shift,
              by=by), fit,
         Live(w["capacity_line"], pw=refs.code(c["pieces_per_week"], "pieces_week"),
              plw=refs.code(c["plies_per_week"], "plies_week"), ph=refs.code(c["pieces_per_hour"], "pieces_hour"))],
        visuals=[K.BarChart(w["chart_hours"], w["chart_hours_caption"], [p[0] for p in hour_parts],
                            [p[1] for p in hour_parts], [_num(p[3], 2) for p in hour_parts], picked, "",
                            w["hours_axis"])],
        ticks=(c["cutting_hours"], c["horizon_hours"]),
    )

    # 4. People: who does the work and how many hours each crew puts in (the owner's order, Dec 22)
    work = refs.code(c["work_hours"], "work_h", 2)
    crew_work, support_work = crew_parts(refs, c)
    people_conditions = [order_cond, hour_conditions[1], hour_conditions[2],
                         (w["c_ticketing"], w["per_piece_t"] if choices.get("ticketing") == "piece" else w["per_stack"],
                          [], False)]
    for name in ("spread_fixed_min", "spread_per_yd_min", "roll_loading_min", "cut_min_per_in", "drill_min_per_hole",
                 "bundling_min", "numbering_min", "racking_min", "plotter_handling_min"):
        people_conditions.append(setting("site", name))
    if choices.get("ticketing") == "piece":
        people_conditions.append(setting("site", "ticket_per_piece_min"))
    if c["marker_making_on"]:
        people_conditions.append(setting("site", "marker_making_min"))
    people_lines = [Live(w["people_cutting"], h=crew_work, n=crew,
                         people=Pick(crew, w["person_one"], w["person_many"]))]
    # A live choice, so the workbook's line follows a support crew changed on its Inputs sheet.
    people_lines.append(Cond("(support)>0" if refs.has("support") else None, c["support_crew"] > 0,
                             Live(w["people_support"], h=support_work, n=support,
                                  people=Pick(support, w["person_one"], w["person_many"])), w["people_none"]))
    # One tile a crew, both always there (a support crew of 0 reads 0 h), so the workbook keeps its layout when a
    # support crew is changed on its Inputs sheet.
    crew_tiles = [("users", w["crew_h"], X(crew_work.value, crew_work.expr, 2, w["h"]),
                   Live(w["c_people"], n=crew, people=Pick(crew, w["person_one"], w["person_many"]))),
                  ("users", w["support_h"], X(support_work.value, support_work.expr, 2, w["h"]),
                   Live(w["c_people"], n=support, people=Pick(support, w["person_one"], w["person_many"])))]
    people_part = Part(
        "people", "users", w["people"], w["q_people"], people_conditions, w["people_label"], work, w["h"],
        people_lines, tiles=crew_tiles,
        visuals=[K.Split(w["chart_minutes"], w["chart_minutes_caption"].format(total=_num(crew_total, 1)),
                         [(w[key], v, f"{_num(v, 1)} min", colors[i % len(colors)])
                          for i, (key, v) in enumerate(activity)],
                         [(w["printing"], f'{_num(mi["printing"], 2)} min')])],
    )

    # 2. Marker list and lay plan
    table_len = float(st[("site", "table_length_yd")]["value"])
    n_markers = len(out["markers"])
    lay_conditions = [order_cond,
                      (w["c_optimize"], w[choices.get("optimize", "fewest_spreads")], [], False),
                      (w["c_styles"], w["on"] if choices.get("keep_styles_together", True) else w["off"], [], False),
                      (w["c_over"], w["yes"] if choices.get("overproduction_allowed") else w["no"], [], False),
                      setting("site", "table_length_yd", w["c_table"]),
                      setting("site", "ply_floor", w["c_floor"])]
    for parts in zip(cutting("max_plies", "c_max_plies"), cutting("end_allowance_in", "c_end"),
                     cutting("splice_allowance", "c_splice"), strict=True):
        lay_conditions += list(parts)
    spreads = refs.code(out["counts"]["spreads"], refs.first("spreads_all") or refs.spreads(out["markers"][0]["number"])
                        if n_markers == 1 or refs.has("spreads_all") else None)
    pieces = refs.code(out["order"]["pieces_cut"], refs.first("pieces_all") or (
        refs.cut(out["markers"][0]["items"][0]["row"], out["markers"][0]["number"])
        if len(out["lines"]) == 1 and n_markers == 1 else None))
    plies = refs.code(out["counts"]["plies"], refs.first("plies_all_order") or (
        f'plies_all_m{out["markers"][0]["number"]}' if n_markers == 1 else None))
    markers_line = Live(w["markers_line"], markers=n_markers, s=_plural(n_markers))
    spreads_unit = Pick(spreads, w["spread_unit"], w["spreads_unit"])
    marker_rows = tables(view, lang, units, True, refs)[w["t_markers"]]
    layplan_part = Part(
        "layplan", "table", w["layplan"], w["q_layplan"], lay_conditions, w["layplan_label"], spreads, spreads_unit,
        [Live(w["layplan_line"], plies=plies, pieces=pieces, ordered=ordered, over=pieces - ordered), markers_line],
        tables=[(w["marker_list"], marker_rows, [10, 34, 26, 14, 14, 16, 14, 20, 20], {0, 4, 5, 6, 7, 8})],
        visuals=[K.BarChart(w["chart_lays"],
                            w["chart_lays_caption"].format(table=plain(table_len * YD_TO_M if metric else table_len, 4),
                                                           u=lu),
                            [str(m["number"]) for m in out["markers"]],
                            [m["lay_length_yd"] * k for m in out["markers"]],
                            [_num(m["lay_length_yd"] * k, 2) for m in out["markers"]], None, w["marker"], lu)]
        if n_markers > 1 else [],
    )

    # 3. Fabric and rolls
    groups = bom["groups"]
    mat_conditions = [order_cond]
    for parts in zip(cutting("roll_length_yd", "c_roll"), cutting("end_allowance_in", "c_end"),
                     cutting("splice_allowance", "c_splice"), strict=True):
        mat_conditions += list(parts)
    bom_rows = {r[0]: r for r in tables(view, lang, units, True, refs)[w["t_bom"]][1:]}
    if len(groups) == 1:
        one = bom_rows[groups[0]["group"]][1]
        fabric = X(one.value, one.expr, 1)
    else:
        fabric = refs.code(bom["fabric_yd"] * k, "fabric_all", 1, k)
    ypp = refs.code(bom["fabric_yd_per_piece"] * k, "fabric_piece", 4, k)
    rolls = refs.code(bom["rolls"], refs.first("rolls") if len(groups) > 1
                      else f'rolls_group_{refs.group(groups[0]["group"])}')
    materials_line = Live(w["materials_line"], ypp=ypp, u=lu, rolls=rolls, s=plural(rolls))
    tiles = [("stack", w["tile_fabric"], X(fabric.value, fabric.expr, 1, lu),
              Live("{v} {u} {pp}", v=ypp, u=lu, pp=w["per_piece"])),
             ("package", w["tile_rolls"], rolls, w["groups"].format(n=len(groups), s=_plural(len(groups))))]
    for g in groups:
        row = bom_rows[g["group"]]
        tiles.append(("package", g["group"], Live(w["roll_n"], n=row[2], s=plural(row[2])),
                      X(row[1].value, row[1].expr, 1, lu)))
    materials_part = Part("materials", "stack", w["materials"], w["q_materials"], mat_conditions,
                          w["materials_label"], fabric, lu, [materials_line], tiles=tiles)

    # The order a cutting room plans in (the owner, Dec 22): does it fit the shift, the fabric to issue, the markers
    # to request, the people, then the cost.
    parts = [hours_part, materials_part, layplan_part, people_part]
    cover = [Cover("clock", w["hours"], hours, w["h"], fit, "hours"),
             Cover("stack", w["materials"], fabric, lu, materials_line, "materials"),
             Cover("table", w["layplan"], spreads, spreads_unit, markers_line, "layplan"),
             Cover("users", w["people"], work, w["h"], people_lines[0], "people")]
    if costs:
        cost = out["cost"]
        labor = cost["labor_by_activity"]
        cost_conditions = [order_cond] + [setting("site", n) for n in ("rate_spreading", "rate_cutting",
                                                                       "rate_handling", "rate_marker_making",
                                                                       "marker_cost_per_yd")]
        labor_shown, marker_shown = cost_parts(refs, cost)
        # The chart's slices are the activities and the marker paper, each rounded alone like the cost table's rows;
        # the cost line, which shows the labor beside the marker paper, takes the parts that add up.
        split = [(w[key], v) for key, v in labor.items() if v > 0] + [(w["marker_paper"], cost["marker"])]
        line = Live(w["cost_line"], labor=labor_shown, marker=marker_shown,
                    total=refs.code(cost["total"], "order_cost", 2))
        per_piece = refs.code(cost["per_piece"], "cost_piece", 4)
        parts.append(Part(
            "cost", "coin", w["cost"], w["q_cost"], cost_conditions, w["cost_label"], per_piece, "$", [line],
            visuals=[K.Split(w["chart_cost"], w["chart_cost_caption"],
                             [(lab, v, _num(v, 2), colors[i % len(colors)]) for i, (lab, v) in enumerate(split)])]))
        cover.append(Cover("coin", w["cost"], per_piece, "$ " + w["per_piece"], line, "cost"))
    return cover, parts, refs


def _local_time(stamp, tz: str | None) -> str:
    """A stored time (UTC) as the reader's local time with its zone; UTC, named, when the zone is not known."""
    if not stamp:
        return ""
    when = stamp if isinstance(stamp, datetime) else datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    try:
        zone = ZoneInfo(tz) if tz else timezone.utc
    except (ZoneInfoNotFoundError, ValueError):
        zone = timezone.utc
    local = when.astimezone(zone)
    offset = local.utcoffset() or timedelta(0)
    minutes = int(offset.total_seconds() // 60)
    sign = "+" if minutes >= 0 else "−"
    return f"{local:%Y-%m-%d %H:%M} UTC{sign}{abs(minutes) // 60:02d}:{abs(minutes) % 60:02d}"


def _meta(view: dict, lang: str, units: str, tz: str | None) -> str:
    w = W[lang]
    run_at = _local_time(view.get("created_at"), tz) or w["preview"]
    # Solo mode has no accounts: the run was made by whoever uses this computer; on the public demo, by its visitor.
    template = {"solo": w["meta_solo"], DEMO_NAME: w["meta_demo"]}.get(view.get("created_by"), w["meta"])
    return template.format(result=view["name"], by=view.get("created_by") or "—", at=run_at,
                           profile=view.get("profile", ""), version=view.get("settings_version", ""),
                           units=w["units_metric"] if units == "metric" else w["units_us"])


def pdf_report(view: dict, lang: str = "en", units: str = "us", tz: str | None = None) -> report_kit.Report:
    K, w = report_kit, W[lang]
    costs = _shows_cost(view)
    cover_live, parts, refs = layout(view, lang, units)
    T = live.text_of

    sections = []
    for p in parts:
        s = K.Section(p.key, p.icon, p.title, T(p.question),
                      [K.Condition(label, T(value), tags, warn=warn) for label, value, tags, warn in p.conditions],
                      answer=K.Answer(p.label, p.value.text, T(p.unit), [T(x) for x in p.lines], ticks=p.ticks),
                      tiles=[K.Tile(icon, label, T(value), T(detail)) for icon, label, value, detail in p.tiles],
                      visuals=p.visuals)
        s.tables = [K.Table(title, [str(v) for v in rows[0]], [[T(v) for v in r] for r in rows[1:]], widths, numeric)
                    for title, rows, widths, numeric in p.tables]
        sections.append(s)
    cover = [K.CoverLine(cv.icon, cv.label, cv.value.text, T(cv.unit), T(cv.detail), cv.section) for cv in cover_live]

    # Each section carries its own math, from the tree the page shows.
    by_key = {s.key: s for s in sections}
    for step in refs.math.steps:
        groups_of: dict[str, list] = {}
        for f in step["formulas"]:
            groups_of.setdefault(section_of(step["key"], f.code, costs), []).append(f.parts(lang))
        for key, fparts in groups_of.items():
            if key in by_key:
                by_key[key].math.append(K.MathStep(step["title"], step["result"], fparts))

    words = K.Words(report=w["report"], answers=w["answers"], section_of=w["section_of"], go_to=w["go_to"],
                    conditions=w["conditions"], answer=w["answer"], math=w["math"], math_lead=w["math_lead"],
                    appendix=w["appendix"], appendix_lead=w["appendix_lead"], defaults=w["defaults"],
                    defaults_lead=w["defaults_lead"], no_defaults=w["no_defaults"], standalone=w["standalone"],
                    footer=f'{w["by"]} · {w["page"]}')
    appendix = []
    widths = {w["t_lines"]: [10, 26, 14, 18, 22, 16, 16, 14, 16, 14],
              w["t_markers"]: [10, 34, 26, 14, 14, 16, 14, 20, 20],
              w["t_spreads"]: [18, 18, 34, 12, 16, 18, 62, 16], w["t_bom"]: [50, 30, 20, 30, 30],
              w["t_settings"]: [60, 22, 20, 30, 38], w["t_notes"]: [26, 144]}
    for name, rows in tables(view, lang, units, refs=refs).items():
        width = widths.get(name, [70, 50, 50])
        numeric = {j for j, v in enumerate(rows[1] if len(rows) > 1 else []) if isinstance(v, (int, float, Decimal))}
        appendix.append(K.Table(name, [str(v) for v in rows[0]], [[str(v) for v in r] for r in rows[1:]], width,
                                numeric))
    return K.Report(w["app"], view["name"], _meta(view, lang, units, tz), words, cover, [], sections, appendix,
                    subject=subject_line(view, lang), product=about(view)[0])


def to_pdf(view: dict, lang: str = "en", units: str = "us", tz: str | None = None) -> bytes:
    return report_kit.render(pdf_report(view, lang, units, tz))


# ----------------------------------------------------------------------------------------------- the workbook
def _source(q, w: dict) -> str:
    if q.src.startswith("input:choice"):
        return w["src_choice"]
    kind = q.src.split(":", 1)[0]
    return {"input": w["src_input"], "setting": w["src_setting"], "plan": w["src_plan"]}.get(kind, "")


# Sheet names a spreadsheet takes (31 characters at most) for titles longer than that.
SHORT_SHEETS = {"Lista de trazos y plan de tendidos": "Trazos y tendidos"}
TABLE_WORD = {"en": "table", "es": "tabla"}


def sheet_name(title: str, taken: list[str], lang: str) -> str:
    """A sheet's name: its title, shortened where it is longer than a sheet name may be, and a full table that shares
    its section's title (Fabric and rolls, Cost) named as the table, never "Fabric and rolls1"."""
    name = SHORT_SHEETS.get(title, title)[:31]
    if name in taken:
        name = f"{name} ({TABLE_WORD[lang]})"[:31]
    return name


def _put(ws, row: int, col: int, value, font=None, formulas: bool = True):
    """A cell: a live figure as its formula (number format and all), anything else as its value."""
    f = live.formula(value) if formulas else None
    if f is not None:
        cell = ws.cell(row, col, f)
        fmt = live.number_format(value)
        if fmt:
            cell.number_format = fmt
    else:
        # A number keeps its whole value; its format shows the places, as a formula's would.
        shown = live.tidy(value.value) if isinstance(value, live.X) else (
            value.text if isinstance(value, (live.Live, live.Pick, live.Cond)) else value)
        cell = ws.cell(row, col, _cell(shown))
        fmt = live.number_format(value)
        if fmt:
            cell.number_format = fmt
    if font is not None:
        cell.font = font
    return cell


def to_xlsx(view: dict, lang: str = "en", units: str = "us", tz: str | None = None, formulas: bool = True) -> bytes:
    """The report as a workbook, in the PDF's order: a summary with one line per answer and a link to its sheet, a
    sheet per section (question, conditions, answer, and its math), the inputs, then the full tables. Every figure is
    a formula on the named cells of the Inputs sheet, so changing an input recalculates every sheet; only the flags
    and warnings stay as the run found them. With `formulas` off every cell holds its value instead: what the tests
    hold the formulas against."""
    from openpyxl.styles import Alignment, Border, PatternFill, Side
    from openpyxl.workbook.defined_name import DefinedName
    from openpyxl.worksheet.hyperlink import Hyperlink

    K, w = report_kit, W[lang]
    cover_live, parts, refs = layout(view, lang, units)
    math = refs.math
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

    def put(ws, row, col, value, font=None):
        return _put(ws, row, col, value, font, formulas)

    def header_row(ws, row: int, values: list, start: int = 1):
        for j, v in enumerate(values, start=start):
            cell = ws.cell(row, j, _cell(v))
            cell.font, cell.fill, cell.border = head, band, boxed

    names = {code: code for code in math.inputs}
    names.update({f.code: f.code for s in math.steps for f in s["formulas"]})

    def define(code: str, ws, row: int):
        wb.defined_names[code] = DefinedName(code, attr_text=f"'{ws.title}'!$D${row}")

    summary = wb.active
    summary.title = sheet_name(w["summary"], [], lang)
    sheets = {}
    for p in parts:
        sheets[p.key] = wb.create_sheet(sheet_name(p.title, wb.sheetnames, lang))
    inputs = wb.create_sheet(sheet_name(w["inputs_sheet"], wb.sheetnames, lang))

    inputs.cell(1, 1, _cell(w["inputs_sheet"])).font = title_font
    inputs.cell(2, 1, _cell(w["inputs_lead"])).font = muted
    header_row(inputs, 4, [w["step"], w["name"], w["code"], w["value"], w["unit"], w["from"]])
    row = 5
    for code, q in math.inputs.items():
        inputs.cell(row, 2, _cell(q.label)).font = body
        inputs.cell(row, 3, _cell(code)).font = code_font
        inputs.cell(row, 4, _cell(q.value)).font = strong
        inputs.cell(row, 6, _cell(_source(q, w))).font = muted
        define(code, inputs, row)
        row += 1
    for col, width in widths.items():
        inputs.column_dimensions[col].width = width

    total = len(parts)
    for n, p in enumerate(parts, start=1):
        ws = sheets[p.key]
        for col, width in widths.items():
            ws.column_dimensions[col].width = width
        named = f'{view["name"]} · {about(view)[0]}' if about(view)[0] else view["name"]
        ws.cell(1, 1, _cell(f'{w["section_of"].format(n=n, total=total)} · {w["app"]} · {named}')).font = muted
        ws.cell(2, 1, _cell(p.title)).font = title_font
        q = put(ws, 3, 1, p.question, Font(name=sans, size=12, color=K.INK))
        q.alignment = wrap
        ws.merge_cells(start_row=3, start_column=1, end_row=3, end_column=6)
        ws.row_dimensions[3].height = 32
        row = 5
        ws.cell(row, 1, _cell(w["conditions"])).font = heading
        row += 1
        header_row(ws, row, [w["condition"], w["value"], "", w["marks"]], start=2)
        for label, value, tags, warn in p.conditions:
            row += 1
            ws.cell(row, 2, _cell(label)).font = body
            put(ws, row, 3, value, strong).alignment = Alignment(horizontal="left")
            tag = ws.cell(row, 5, _cell(", ".join(tags)))
            tag.font = Font(name=sans, size=10, color=K.WARN if warn else K.MUTED)
            if warn:
                tag.fill = warn_fill
        row += 2
        ws.cell(row, 1, _cell(w["answer"])).font = heading
        row += 1
        for cc in range(2, 7):
            for rr in range(row, row + 2 + len(p.lines)):
                ws.cell(rr, cc).fill = answer_fill
        ws.cell(row, 2, _cell(p.label)).font = Font(name=sans, bold=True, size=11, color=K.MUTED)
        big = put(ws, row + 1, 2, p.value, Font(name=display, bold=True, size=24, color=K.INK))
        big.alignment = Alignment(horizontal="left", vertical="center")
        put(ws, row + 1, 3, p.unit, Font(name=display, bold=True, size=12, color=K.MUTED))
        ws.row_dimensions[row + 1].height = 30
        for j, text in enumerate(p.lines):
            put(ws, row + 2 + j, 2, text, Font(name=sans, bold=j == 0, size=10.5, color=K.MUTED))
        row += 3 + len(p.lines)
        for title, rows, _, _ in p.tables:
            ws.cell(row, 1, _cell(title)).font = heading
            row += 1
            header_row(ws, row, rows[0], start=2)
            for r_ in rows[1:]:
                row += 1
                for j, v in enumerate(r_, start=2):
                    put(ws, row, j, v, body)
            row += 2
        for _, label, value, detail in p.tiles:
            ws.cell(row, 2, _cell(label)).font = body
            put(ws, row, 3, value, strong).alignment = Alignment(horizontal="left")
            put(ws, row, 4, detail, muted)
            row += 1
        row += 1

        ws.cell(row, 1, _cell(w["math"])).font = heading
        row += 1
        ws.cell(row, 1, _cell(w["math_xlsx_lead"])).font = muted
        row += 1
        for i, step in enumerate(math.steps, start=1):
            mine = [f for f in step["formulas"] if section_of(step["key"], f.code, costs) == p.key]
            if not mine:
                continue
            row += 1
            ws.cell(row, 1, _cell(step["title"])).font = Font(name=display, bold=True, size=11.5, color=K.INK)
            row += 1
            header_row(ws, row, [w["step"], w["name"], w["code"], w["value"], w["unit"], w["formula"], w["numbers"]])
            row += 1
            for f in mine:
                parts_ = f.parts(lang)
                ws.cell(row, 1, i).font = muted
                ws.cell(row, 2, _cell(f.label)).font = body
                ws.cell(row, 3, _cell(f.code)).font = code_font
                value = ws.cell(row, 4, "=" + mathview.excel(f.term, names) if formulas else f.value)
                value.font = strong
                if f.decimals is not None:
                    value.number_format = "0" if f.decimals == 0 else "0." + "0" * f.decimals
                ws.cell(row, 5, _cell(f.unit)).font = muted
                ws.cell(row, 6, _cell(mathview.as_text(parts_["formula"]))).font = body
                numbers_f = mathview.excel_values(f, names, lang)
                if formulas and len(numbers_f) <= live.EXCEL_LIMIT:
                    numbers = ws.cell(row, 7, "=" + numbers_f)
                else:
                    numbers = ws.cell(row, 7, mathview.as_text(parts_["values"]))
                    numbers.data_type = "s"  # it starts with "=", and it is text to read, not a formula
                numbers.font = muted
                for col in (6, 7):
                    ws.cell(row, col).alignment = wrap
                define(f.code, ws, row)
                row += 1

    ws = summary
    ws.cell(1, 1, _cell(w["app"])).font = Font(name=display, bold=True, size=20, color=K.INK)
    ws.cell(2, 1, _cell(view["name"])).font = Font(name=display, bold=True, size=14, color=K.INK)
    ws.cell(3, 1, _cell(_meta(view, lang, units, tz))).font = muted
    ws.cell(4, 1, _cell(subject_line(view, lang))).font = Font(name=sans, bold=True, size=12, color=K.INK)
    ws.cell(5, 1, _cell(w["answers"])).font = heading
    header_row(ws, 6, [w["answer_col"], w["value"], w["unit"], w["detail"], w["go_to_sheet"]])
    keys = [p.key for p in parts]
    row = 6
    for cv in cover_live:
        row += 1
        for cc in range(1, 6):
            ws.cell(row, cc).fill = answer_fill
        ws.cell(row, 1, _cell(cv.label)).font = Font(name=sans, bold=True, size=11, color=K.MUTED)
        put(ws, row, 2, cv.value, Font(name=display, bold=True, size=16, color=K.INK))
        put(ws, row, 3, cv.unit, muted)
        put(ws, row, 4, cv.detail, muted)
        target = sheets[cv.section]
        link = ws.cell(row, 5, _cell(w["section_n"].format(n=keys.index(cv.section) + 1, sheet=target.title)))
        link.hyperlink = Hyperlink(ref=link.coordinate, location=f"'{target.title}'!A1")
        link.font = Font(name=sans, bold=True, color=K.PRIMARY, underline="single")
        ws.row_dimensions[row].height = 26
    row += 2
    ws.cell(row, 1, _cell(w["standalone"])).font = muted
    for col, width in zip("ABCDE", (34, 18, 18, 70, 34), strict=True):
        ws.column_dimensions[col].width = width

    for name, rows in tables(view, lang, units, True, refs).items():
        sheet = wb.create_sheet(sheet_name(name, wb.sheetnames, lang))
        header_row(sheet, 1, rows[0])
        for i, r_ in enumerate(rows[1:], start=2):
            for j, v in enumerate(r_, start=1):
                put(sheet, i, j, v, body)
        for j in range(len(rows[0])):
            width = max(len(live.text_of(r_[j])) if j < len(r_) else 0 for r_ in rows)
            sheet.column_dimensions[get_column_letter(j + 1)].width = min(max(12, width + 2), 70)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ----------------------------------------------------------------------------------------------- the hand-off file
def to_handoff(view: dict, lang: str = "en", units: str = "us", tz: str | None = None) -> bytes:
    """The JSON hand-off file: minutes, quantities and the capacity answer only, never rates or cost, whoever exports
    it. Always in English and US units: it is read by another app, not a person."""
    out = view["output"]
    m, counts, bom = out["minutes"], out["counts"], out["bom"]
    estimated = {row["name"] for row in view["settings_used"] if row.get("estimate") and row["scope"] == "site"}

    def src(*names):
        return "estimated" if any(n in estimated for n in names) else "default"

    def line(step, resource, driver, count, minutes, source):
        return {"area": "Cutting", "step": step, "resource": resource, "driver": driver, "count": count,
                "minutes_per_unit": minutes / count if count else 0.0, "minutes": minutes, "source": source}

    # With no support crew the cutting crew carries the support work too, as the hours were worked out.
    support = "Support crew" if out["capacity"].get("support_crew") else "Cutting crew"
    work = [
        line("Print marker", "Plotter", "marker yards", bom["marker_yd"], m["printing"], src("plotter_min_per_yd")),
        line("Plotter handling", support, "marker jobs", counts["marker_jobs"], m["plotter_handling"],
             src("plotter_handling_min")),
        line("Spread", "Cutting crew", "plies", counts["plies"], m["spreading"],
             src("spread_fixed_min", "spread_per_yd_min")),
        line("Load rolls", "Cutting crew", "rolls", bom["rolls"], m["roll_loading"], src("roll_loading_min")),
        line("Cut", "Cutting crew", "spreads", counts["spreads"], m["cutting"],
             src("cut_min_per_in", "drill_min_per_hole")),
        line("Handle stacks", support, "stacks", counts["stacks"], m["handling"],
             src("bundling_min", "numbering_min", "racking_min", "ticket_per_piece_min")),
    ]
    if out["capacity"]["marker_making_on"]:
        work.append(line("Make marker", support, "new markers", counts["new_markers"], m["marker_making"],
                         src("marker_making_min")))
    material = [{"item": f"Fabric {g['group']}", "unit": "yd", "quantity": g["fabric_yd"], "waste_percent": 0,
                 "source": "derived"} for g in bom["groups"]]
    material += [{"item": f"Fabric rolls {g['group']}", "unit": "rolls", "quantity": g["rolls"], "waste_percent": 0,
                  "source": "derived"} for g in bom["groups"]]
    material.append({"item": "Marker paper", "unit": "yd", "quantity": bom["marker_yd"], "waste_percent": 0,
                     "source": "derived"})
    # The capacity answer the page shows, copied from the saved result: no new arithmetic, no rate and no cost (format
    # 2, conventions note v1.4, the owner's yes of Dec 31). A core app that reads it may answer differently with its
    # own variables; that does not make this calculator wrong.
    cap = out["capacity"]
    efficiency = next(row["value"] for row in view["settings_used"]
                      if row["scope"] == "site" and row["name"] == "efficiency_pct")
    capacity = {"pieces_per_week": cap["pieces_per_week"], "plies_per_week": cap["plies_per_week"],
                "pieces_per_hour": cap["pieces_per_hour"], "hours_per_week": cap["hours_per_week"],
                "limited_by": cap["bottleneck"], "efficiency_percent": efficiency}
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
        "capacity": capacity,
        "flags": [words.note_text(f, "en") for f in list(out.get("flags", [])) + list(out["warnings"])],
    }
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


EXPORTS = {
    "csv": ("text/csv", to_csv),
    "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", to_xlsx),
    "pdf": ("application/pdf", to_pdf),
    "json": ("application/json", to_handoff),
}
