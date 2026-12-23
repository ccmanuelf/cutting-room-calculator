"""The math behind every number (visual standard rule 16; conventions note v1.3, section 8).

Every result of a run is written as a named formula whose groups are all wrapped in parentheses (the outer and the
redundant ones too, every name and number in its own), so a reader never has to remember operator order. Each formula
is shown three ways from the same tree:

- on screen and in the PDF: plain-word names, then a line with this run's numbers in it and the result;
- in the XLSX: a live formula on code-style names, rounded the way the screen shows it;
- as plain text, for tests.

A result is worked out from the numbers as they are shown (rounded to their decimals), and the next formula uses that
shown result, so anyone can redo the chain by hand, line by line, and land on the same numbers. Each formula carries
the exact value the engine produced, and the tests check that the two agree at the decimals shown.

The tree code is the same as the embroidery calculator's (no shared code between the calculators: a copy).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .engine.rounding import half_up

# ---------------------------------------------------------------- the tree

@dataclass
class Q:
    """A named quantity: an input, a setting, a constant or an earlier result."""
    code: str
    label: str
    value: float
    decimals: int | None = None
    src: str = ""  # where an input comes from: "input:<row>:<name>", "setting:<scope>:<name>" or "plan"


@dataclass
class Term:
    kind: str  # "q", "group", "fn"
    op: str = ""
    terms: list = field(default_factory=list)
    q: Q | None = None


def _leaf(x) -> Term:
    if isinstance(x, Term):
        return x
    if isinstance(x, Q):
        return Term("q", q=x)
    raise TypeError(x)


def _group(op: str, terms) -> Term:
    if len(terms) < 2:
        raise ValueError(f"A {op} group needs two terms or more")
    return Term("group", op=op, terms=[_leaf(t) for t in terms])


def add(*t): return _group("+", t)
def sub(a, b): return _group("−", (a, b))
def mul(*t): return _group("×", t)
def div(a, b): return _group("÷", (a, b))
def round_up(t): return Term("fn", op="roundUp", terms=[_leaf(t)])
def to_tenth(t): return Term("fn", op="toTenth", terms=[_leaf(t)])
def larger(*t): return Term("fn", op="larger", terms=[_leaf(x) for x in t])
def total(*t): return t[0] if len(t) == 1 else add(*t)
def if_above_0(cond, then, other):
    """`then` when `cond` is above 0, else `other`: the support crew's work goes to the cutting crew at 0."""
    return Term("fn", op="ifAbove0", terms=[_leaf(cond), _leaf(then), _leaf(other)])


def shown(value: float, decimals: int | None) -> float:
    return value if decimals is None else float(half_up(value, decimals))


def grouped(value: float, decimals: int) -> str:
    """A number for a heading: rounded half up to its decimals, with a thousands separator (1,234.50)."""
    return f"{half_up(value, decimals):,.{decimals}f}"


def show_number(value: float, decimals: int | None = None) -> str:
    """As the page's showNumber: rounded to its decimals, no thousands separator, no trailing zeros."""
    if not math.isfinite(value):
        return "—"
    text = format(half_up(value, decimals if decimals is not None else 10), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def evaluate(term: Term) -> float:
    if term.kind == "q":
        return term.q.value  # whole: a number is rounded only where it is shown
    if term.op == "ifAbove0":  # only the branch taken is worked out, as a spreadsheet's IF does
        return evaluate(term.terms[1] if evaluate(term.terms[0]) > 0 else term.terms[2])
    values = [evaluate(t) for t in term.terms]
    if term.kind == "fn":
        if term.op == "roundUp":
            return float(math.ceil(values[0] - 1e-9))
        if term.op == "toTenth":
            return float(half_up(values[0], 1))
        return max(values) if term.op == "larger" else min(values)
    if term.op == "+":
        return sum(values)
    if term.op == "−":
        return values[0] - sum(values[1:])
    if term.op == "×":
        out = 1.0
        for v in values:
            out *= v
        return out
    out = values[0]
    for v in values[1:]:
        out /= v
    return out


FN_WORDS = {
    "en": {"roundUp": "round up of", "larger": "larger of", "toTenth": "rounded to one decimal of",
           "ifAbove0": ("if ", " is above 0, ", ", else ")},
    "es": {"roundUp": "redondeo hacia arriba de", "larger": "el mayor de", "toTenth": "redondeo a un decimal de",
           "ifAbove0": ("si ", " es mayor que 0, ", ", si no ")},
}


def _render(term: Term, lang: str, numbers: bool) -> list[dict]:
    if term.kind == "q":
        q = term.q
        return [{"type": "text", "text": "("},
                {"type": "number", "text": show_number(q.value, q.decimals)} if numbers else {"type": "name", "text": q.label},
                {"type": "text", "text": ")"}]
    inner = [_render(t, lang, numbers) for t in term.terms]
    if term.op == "ifAbove0":
        first, mid, last = FN_WORDS[lang]["ifAbove0"]
        return [{"type": "text", "text": "(" + first}, *inner[0], {"type": "text", "text": mid}, *inner[1],
                {"type": "text", "text": last}, *inner[2], {"type": "text", "text": ")"}]
    joiner = {"type": "text", "text": f" {term.op} " if term.kind == "group" else ", "}
    parts: list[dict] = [{"type": "text", "text": f"{FN_WORDS[lang][term.op]} (" if term.kind == "fn" else "("}]
    for i, p in enumerate(inner):
        if i:
            parts.append(dict(joiner))
        parts.extend(p)
    parts.append({"type": "text", "text": ")"})
    return parts


def _merge(parts: list[dict]) -> list[dict]:
    out: list[dict] = []
    for p in parts:
        if out and out[-1]["type"] == "text" and p["type"] == "text":
            out[-1] = {"type": "text", "text": out[-1]["text"] + p["text"]}
        else:
            out.append(dict(p))
    return out


XL_OPS = {"+": "+", "−": "-", "×": "*", "÷": "/"}


def excel(term: Term, names: dict[str, str]) -> str:
    """The same tree as a spreadsheet formula. A quantity with a code in `names` is a reference to that named cell;
    any other quantity is a constant written as its number."""
    if term.kind == "q":
        q = term.q
        return f"({names[q.code]})" if q.code in names else f"({show_number(q.value)})"
    inner = [excel(t, names) for t in term.terms]
    if term.kind == "fn":
        if term.op == "roundUp":
            return f"ROUNDUP(ROUND({inner[0]},9),0)"
        if term.op == "toTenth":
            return f"ROUND({inner[0]},1)"
        if term.op == "ifAbove0":
            return f"IF({inner[0]}>0,{inner[1]},{inner[2]})"
        return f"MAX({','.join(inner)})"
    return "(" + XL_OPS[term.op].join(inner) + ")"


def _xl_text(text: str) -> str:
    return '"' + text.replace('"', '""') + '"'


def _xl_number(q: Q, names: dict[str, str]) -> str:
    """A quantity as the text the values line shows: its named cell, rounded to its decimals, as text."""
    if q.code not in names:
        return _xl_text(show_number(q.value, q.decimals))
    return f"ROUND({names[q.code]},{q.decimals if q.decimals is not None else 10})&\"\""


def _xl_render(term: Term, lang: str, names: dict[str, str]) -> list[str]:
    if term.kind == "q":
        return [_xl_text("("), _xl_number(term.q, names), _xl_text(")")]
    if term.op == "ifAbove0":
        first, mid, last = FN_WORDS[lang]["ifAbove0"]
        a, b, c = (_xl_render(t, lang, names) for t in term.terms)
        return [_xl_text("(" + first), *a, _xl_text(mid), *b, _xl_text(last), *c, _xl_text(")")]
    joiner = _xl_text(f" {term.op} " if term.kind == "group" else ", ")
    out = [_xl_text(f"{FN_WORDS[lang][term.op]} (" if term.kind == "fn" else "(")]
    for i, t in enumerate(term.terms):
        if i:
            out.append(joiner)
        out.extend(_xl_render(t, lang, names))
    out.append(_xl_text(")"))
    return out


def excel_values(f: Formula, names: dict[str, str], lang: str) -> str:
    """The values line ("= ((175) × (8.8)) = 1540.8") as a formula, so it follows the Inputs sheet as well."""
    parts = [_xl_text("= "), *_xl_render(f.term, lang, names), _xl_text(" = "), _xl_number(f.result, names)]
    merged: list[str] = []
    for p in parts:  # join neighbouring literals, so the formula stays short
        if merged and merged[-1].startswith('"') and p.startswith('"') and merged[-1].endswith('"') \
                and not merged[-1].endswith('&""'):
            merged[-1] = merged[-1][:-1] + p[1:]
        else:
            merged.append(p)
    return "&".join(merged)


@dataclass
class Formula:
    code: str
    label: str
    term: Term
    decimals: int | None
    unit: str
    exact: float  # what the calculation itself produced, before any rounding
    value: float = 0.0  # whole, as the chain carries it; `decimals` says how it is shown

    def __post_init__(self):
        self.value = evaluate(self.term)

    @property
    def result(self) -> Q:
        return Q(self.code, self.label, self.value, self.decimals)

    def parts(self, lang: str) -> dict:
        return {
            "code": self.code,
            "formula": _merge([{"type": "name", "text": self.label}, {"type": "text", "text": " = "},
                               *_render(self.term, lang, False)]),
            "values": _merge([{"type": "text", "text": "= "}, *_render(self.term, lang, True),
                              {"type": "text", "text": " = "},
                              {"type": "number", "text": show_number(self.value, self.decimals)}]),
            "unit": self.unit,
            "value": self.value,
            "decimals": self.decimals,
            "exact": self.exact,
        }


def as_text(parts: list[dict]) -> str:
    return "".join(p["text"] for p in parts)




# ---------------------------------------------------------------- the words

# Plain-word names (English, Spanish). Code-style names are the keys; a suffix such as ", line 2" or ", marker 1" tells
# items apart, and the code takes "_2" or "_m1".
N = {
    "quantity": ("Quantity, pcs", "Cantidad, pzas"),
    "sets": ("Pieces per marker", "Piezas por trazo"),
    "splice_rolls": ("Rolls this marker needs before the allowance", "Rollos que pide el trazo antes del margen"),
    "repeats_before": ("Marker repeats before the allowance", "Repeticiones del trazo antes del margen"),
    "joins": ("Roll joins", "Uniones de rollo"),
    "one": ("1", "1"),
    "splice_pieces": ("Splice allowance, pcs", "Margen de empalme, pzas"),
    "planned": ("Pieces planned", "Piezas planeadas"),
    "repeats_line": ("Marker repeats", "Repeticiones del trazo"),
    "repeats": ("Marker repeats", "Repeticiones del trazo"),
    "max_plies": ("Maximum plies", "Capas máximas"),
    "spreads": ("Spreads", "Tendidos"),
    "plan_spreads": ("Spreads, from the lay plan search", "Tendidos, de la búsqueda del plan"),
    "plies": ("Plies per spread", "Capas por tendido"),
    "plan_plies": ("Plies per spread, from the lay plan search", "Capas por tendido, de la búsqueda del plan"),
    "plies_all": ("Plies in all", "Capas en total"),
    "pieces_cut": ("Pieces cut", "Piezas cortadas"),
    "over": ("Pieces over the order", "Piezas sobre la orden"),
    "marker_len": ("Marker length, yd", "Largo del trazo, yd"),
    "ypp": ("Fabric per piece, yd", "Tela por pieza, yd"),
    "bites": ("Pieces per ply", "Piezas por capa"),
    "end": ("End allowance per end, in", "Margen por extremo, in"),
    "two": ("2 ends", "2 extremos"),
    "in_per_yd": ("36 in per yd", "36 in por yd"),
    "lay": ("Lay length, yd", "Largo del tendido, yd"),
    "fabric_marker": ("Fabric, yd", "Tela, yd"),
    "fabric_group": ("Fabric, yd", "Tela, yd"),
    "roll_len": ("Roll length, yd", "Largo del rollo, yd"),
    "rolls_group": ("Rolls", "Rollos"),
    "rolls": ("Rolls", "Rollos"),
    "a": ("Spreading, fixed min per ply", "Tendido, min fijos por capa"),
    "b": ("Spreading, min per yd of lay", "Tendido, min por yd de tendido"),
    "cut_min": ("Cutting, min per in", "Corte, min por in"),
    "perimeter": ("Perimeter per piece, in", "Perímetro por pieza, in"),
    "holes": ("Drill holes", "Perforaciones"),
    "drill": ("Drill hole, min per hole", "Perforación, min por perforación"),
    "panels": ("Panels per piece", "Paneles por pieza"),
    "bundle": ("Bundling, min per stack", "Bultos y clasificación, min por bulto"),
    "number": ("Numbering, min per stack", "Numeración, min por bulto"),
    "rack": ("Racking, min per stack", "Acomodo en racks, min por bulto"),
    "per_piece": ("Ticketing, min per piece", "Etiquetado, min por pieza"),
    "ph": ("Plotter handling, min per marker job", "Manejo del plotter, min por trazo"),
    "plot_min": ("Plotter, min per yd", "Plotter, min por yd"),
    "roll_min": ("Roll loading, min per roll", "Carga de rollos, min por rollo"),
    "nest": ("Marker making, min per new marker", "Hechura de trazos, min por trazo nuevo"),
    "new_markers": ("New markers", "Trazos nuevos"),
    "spreading": ("Spreading, min", "Tendido, min"),
    "cut_set": ("Cutting per ply set, min", "Corte por juego de capa, min"),
    "cutting": ("Cutting, min", "Corte, min"),
    "stacks": ("Stacks", "Bultos"),
    "handling": ("Bundling and ticketing, min", "Bultos y etiquetado, min"),
    "plotter_handling": ("Plotter handling, min", "Manejo del plotter, min"),
    "printing": ("Marker printing, plotter min", "Impresión de trazos, min de plotter"),
    "roll_loading": ("Roll loading, min", "Carga de rollos, min"),
    "marker_making": ("Marker making, min", "Hechura de trazos, min"),
    "crew_min": ("Cutting crew minutes", "Minutos de la cuadrilla de corte"),
    "support_min": ("Support crew minutes", "Minutos de la cuadrilla de apoyo"),
    "work_h": ("Crew work hours", "Horas de trabajo de las cuadrillas"),
    "shift": ("Shift, h", "Turno, h"),
    "crew": ("Cutting crew, people", "Cuadrilla de corte, personas"),
    "support": ("Support crew, people", "Cuadrilla de apoyo, personas"),
    "eff": ("Efficiency, as a decimal", "Eficiencia, en decimal"),
    "plotters": ("Plotters", "Plotters"),
    "tables": ("Tables", "Mesas"),
    "sixty": ("60 min per h", "60 min por h"),
    "zero": ("0", "0"),
    "crew_h_shift": ("Cutting crew hours per shift", "Horas de la cuadrilla de corte por turno"),
    "crew_shifts": ("Cutting crew shifts", "Turnos de la cuadrilla de corte"),
    "sup_h_shift": ("Support crew hours per shift", "Horas de la cuadrilla de apoyo por turno"),
    "sup_shifts": ("Support crew shifts", "Turnos de la cuadrilla de apoyo"),
    "plot_h_shift": ("Plotter hours per shift", "Horas de plotter por turno"),
    "plot_shifts": ("Plotter shifts", "Turnos de plotter"),
    "table_hours": ("Table hours", "Horas de mesa"),
    "table_h_shift": ("Table hours per shift", "Horas de mesa por turno"),
    "table_shifts": ("Table shifts", "Turnos de mesa"),
    "shifts": ("Shifts needed", "Turnos necesarios"),
    "hours": ("Cutting hours", "Horas de corte"),
    "hours_shown": ("Cutting hours, as the answer shows them", "Horas de corte, como las muestra la respuesta"),
    "horizon": ("Horizon, shifts", "Horizonte, turnos"),
    "past": ("Cutting hours past the horizon", "Horas de corte más allá del horizonte"),
    "week": ("Hours per week", "Horas por semana"),
    "pieces_all": ("Pieces cut", "Piezas cortadas"),
    "spreads_all": ("Spreads in all", "Tendidos en total"),
    "fabric_all": ("Fabric, yd", "Tela, yd"),
    "fabric_m": ("Fabric, m", "Tela, m"),
    "marker_len_m": ("Marker length, m", "Largo del trazo, m"),
    "lay_m": ("Lay length, m", "Largo del tendido, m"),
    "fabric_marker_m": ("Fabric, m", "Tela, m"),
    "fabric_piece_m": ("Fabric per piece, m", "Tela por pieza, m"),
    "m_per_yd": ("0.9144 m per yd", "0.9144 m por yd"),
    "fabric_piece": ("Fabric per piece, yd", "Tela por pieza, yd"),
    "pieces_week": ("Pieces per week", "Piezas por semana"),
    "plies_all_order": ("Plies in all", "Capas en total"),
    "plies_week": ("Plies per week", "Capas por semana"),
    "pieces_hour": ("Pieces per shift hour", "Piezas por hora de turno"),
    "marker_yd": ("Marker paper, yd", "Papel de trazo, yd"),
    "rate_spread": ("Spreading and roll loading rate, $ per h", "Tarifa de tendido y carga de rollos, $ por h"),
    "rate_cut": ("Cutting rate, $ per h", "Tarifa de corte, $ por h"),
    "rate_handle": ("Handling rate, $ per h", "Tarifa de manejo, $ por h"),
    "rate_nest": ("Marker making rate, $ per h", "Tarifa de hechura de trazos, $ por h"),
    "paper": ("Marker paper and printing, $ per yd", "Papel e impresión de trazos, $ por yd"),
    "cost_spread": ("Spreading and roll loading cost, $", "Costo de tendido y carga de rollos, $"),
    "cost_cut": ("Cutting cost, $", "Costo de corte, $"),
    "cost_handle": ("Handling cost, $", "Costo de manejo, $"),
    "cost_nest": ("Marker making cost, $", "Costo de hechura de trazos, $"),
    "labor": ("Labor cost, $", "Costo de mano de obra, $"),
    "marker_cost": ("Marker cost, $", "Costo de trazo, $"),
    "order_cost": ("Order cost, $", "Costo de la orden, $"),
    "cost_piece": ("Cost per piece, $", "Costo por pieza, $"),
}

STEPS = {
    "order": ("Order", "Orden"),
    "layplan": ("Lay plan", "Plan de tendidos"),
    "minutes": ("Minutes", "Minutos"),
    "hours": ("Cutting hours", "Horas de corte"),
    "totals": ("The totals in the tiles", "Los totales de las fichas"),
}
SUFFIX = {"line": ("line {n}", "línea {n}"), "marker": ("marker {n}", "trazo {n}"),
          "group": ("{group}", "{group}")}


class Builder:
    """Collects the steps of one run."""

    def __init__(self, lang: str):
        self.lang = lang
        self.i = 0 if lang == "en" else 1
        self.steps: list[dict] = []
        self.inputs: dict[str, Q] = {}

    def name(self, key: str, suffix: str = "") -> str:
        base = N[key][self.i]
        return f"{base}, {suffix}" if suffix else base

    def sfx(self, kind: str, **values) -> str:
        return SUFFIX[kind][self.i].format(**values)

    def q(self, key: str, value: float, decimals: int | None = None, suffix: str = "", code: str = "",
          constant: bool = False, src: str = "") -> Q:
        quantity = Q(key + code, self.name(key, suffix), float(value), decimals, src)
        if not constant:
            self.inputs.setdefault(quantity.code, quantity)
        return quantity

    def f(self, key: str, term: Term, decimals: int | None, exact: float, suffix: str = "", code: str = "",
          unit: str = "") -> Formula:
        return Formula(key + code, self.name(key, suffix), term, decimals, unit, float(exact))

    def step(self, key: str, formulas: list[Formula], result: str):
        if not formulas:
            return
        self.steps.append({"key": key, "title": STEPS[key][self.i], "formulas": formulas, "result": result})


DM, DS, DL, DF = 4, 6, 6, 2  # decimals for minutes and yards, shifts, a lay length, fabric yards


def _settings(view: dict) -> dict:
    return {(row["scope"], row["name"]): row for row in view["settings_used"]}


def build(view: dict, lang: str = "en", units: str = "us") -> Builder:
    """Every result of one run as named formulas, in the order the calculation works them out."""
    out = view["output"]
    st = _settings(view)
    site = lambda name: st[("site", name)]["value"]  # noqa: E731
    fab = lambda fabric, name: st[(f"fabric:{fabric}", name)]["value"]  # noqa: E731
    b = Builder(lang)
    lines = {row["row"]: row for row in out["lines"]}
    choices = view["inputs"].get("choices", {})
    multi_marker = len(out["markers"]) > 1
    C = lambda key, v: b.q(key, v, constant=True)  # noqa: E731

    def in_m(f: Formula, key: str, decimals: int, suffix: str = "", code: str = "") -> list[Formula]:
        """In metric the page shows a length in meters, so the math shows that line too (review finding, Dec 19)."""
        if units != "metric":
            return []
        return [b.f(key, mul(f.result, C("m_per_yd", 0.9144)), decimals, f.exact * 0.9144, suffix, code)]

    # Settings every marker uses.
    a = b.q("a", site("spread_fixed_min"), src="setting:site:spread_fixed_min")
    bb = b.q("b", site("spread_per_yd_min"), src="setting:site:spread_per_yd_min")
    cutm = b.q("cut_min", site("cut_min_per_in"), src="setting:site:cut_min_per_in")
    drill = b.q("drill", site("drill_min_per_hole"), src="setting:site:drill_min_per_hole")
    bundle = b.q("bundle", site("bundling_min"), src="setting:site:bundling_min")
    number = b.q("number", site("numbering_min"), src="setting:site:numbering_min")
    rack = b.q("rack", site("racking_min"), src="setting:site:racking_min")
    ph = b.q("ph", site("plotter_handling_min"), src="setting:site:plotter_handling_min")
    plot_min = b.q("plot_min", site("plotter_min_per_yd"), src="setting:site:plotter_min_per_yd")
    per_piece = b.q("per_piece", site("ticket_per_piece_min"), src="setting:site:ticket_per_piece_min") \
        if choices.get("ticketing") == "piece" else None
    TWO, IPY, SIXTY = C("two", 2), C("in_per_yd", 36), C("sixty", 60)

    order_f: list[Formula] = []
    plan_f: list[Formula] = []
    min_f: list[Formula] = []
    marker_res: list[dict] = []
    line_cut: dict[int, list[Q]] = {}

    def line_q(row: int, key: str, value, decimals=None, name: str = ""):
        return b.q(key, value, decimals, b.sfx("line", n=row), f"_{row}", src=f"input:{row}:{name or key}")

    for m in out["markers"]:
        k = m["number"]
        ms, mc = b.sfx("marker", n=k), f"_m{k}"
        fabric = m["fabric_type"]
        rows = [item["row"] for item in m["items"]]
        sets = {item["row"]: line_q(item["row"], "sets", item["sets"], 0, "pieces_per_marker") if m["known"]
                else b.q("bites", item["sets"], 0, f'{b.sfx("line", n=item["row"])}, {ms}', f'_{item["row"]}{mc}',
                         src="plan")
                for item in m["items"]}
        # How many spreads and plies.
        if m["known"]:
            plan = m["plan"]
            mx = b.q("max_plies", fab(fabric, "max_plies"), 0, fabric, "_" + _code(fabric),
                     src=f"setting:fabric:{fabric}:max_plies")
            rep_lines: list[Q] = []
            for row in rows:
                q = line_q(row, "quantity", lines[row]["quantity"], 0)
                need = q
                if plan["splice"]:
                    spl = plan["splice"]
                    rl = b.q("roll_len", fab(fabric, "roll_length_yd"), None, fabric, "_" + _code(fabric),
                             src=f"setting:fabric:{fabric}:roll_length_yd")
                    ml0 = b.q("marker_len", m["marker_length_yd"], None, ms, mc, src=f"input:{row}:marker_length_yd")
                    if row == rows[0]:
                        before_parts = [round_up(div(line_q(r, "quantity", lines[r]["quantity"], 0), sets[r]))
                                        for r in rows]
                        before = b.f("repeats_before", larger(*before_parts) if len(before_parts) > 1
                                     else before_parts[0], 0, spl["repeats_before"], ms, mc)
                        end0 = b.q("end", fab(fabric, "end_allowance_in"), None, fabric, "_" + _code(fabric),
                                   src=f"setting:fabric:{fabric}:end_allowance_in")
                        lay0 = add(ml0, div(mul(TWO, end0), IPY))
                        rolls = b.f("splice_rolls", round_up(div(mul(before.result, lay0), rl)), 0, spl["rolls"], ms, mc)
                        joins = b.f("joins", sub(rolls.result, C("one", 1)), 0, spl["joins"], ms, mc)
                        order_f += [before, rolls, joins]
                    sp_pcs = b.f("splice_pieces", mul(joins.result, sets[row]), 0, lines[row]["splice_pieces"],
                                 b.sfx("line", n=row), f"_{row}")
                    need = b.f("planned", add(q, sp_pcs.result), 0, plan["planned"][rows.index(row)],
                               b.sfx("line", n=row), f"_{row}")
                    order_f += [sp_pcs, need]
                    need = need.result
                rep = b.f("repeats_line", round_up(div(need, sets[row])), 0, plan["repeats_each"][rows.index(row)],
                          b.sfx("line", n=row), f"_{row}")
                order_f.append(rep)
                rep_lines.append(rep.result)
            if len(rep_lines) > 1:
                rep_all = b.f("repeats", larger(*rep_lines), 0, plan["repeats"], ms, mc)
                plan_f.append(rep_all)
                repeats = rep_all.result
            else:
                repeats = rep_lines[0]
            spreads_f = b.f("spreads", round_up(div(repeats, mx)), 0, m["copies"], ms, mc)
            plies_f = b.f("plies", round_up(div(repeats, spreads_f.result)), 0, m["plies"], ms, mc)
            plan_f += [spreads_f, plies_f]
            spreads, plies = spreads_f.result, plies_f.result
            marker_len = b.q("marker_len", m["marker_length_yd"], None, ms, mc, src=f"input:{rows[0]}:marker_length_yd")
        else:
            spreads = b.q("plan_spreads", m["copies"], 0, ms, mc, src="plan")
            plies = b.q("plan_plies", m["plies"], 0, ms, mc, src="plan")
            ypp = {row: line_q(row, "ypp", lines[row]["yd_per_piece"], None, "yd_per_piece") for row in rows}
            ml = b.f("marker_len", total(*[mul(sets[r], ypp[r]) for r in rows]), DL, m["marker_length_yd"], ms, mc)
            plan_f += [ml, *in_m(ml, "marker_len_m", DL, ms, mc)]
            marker_len = ml.result
        plies_all = b.f("plies_all", mul(plies, spreads), 0, m["plies_in_all"], ms, mc)
        plan_f.append(plies_all)
        for row in rows:
            cut = b.f("pieces_cut", mul(sets[row], plies, spreads), 0,
                      next(i["pieces"] for i in m["items"] if i["row"] == row), b.sfx("line", n=row) if len(rows) == 1
                      else f'{b.sfx("line", n=row)}, {ms}', f"_{row}{mc}" if multi_marker else f"_{row}")
            plan_f.append(cut)
            line_cut.setdefault(row, []).append(cut.result)
        end = b.q("end", fab(fabric, "end_allowance_in"), None, fabric, "_" + _code(fabric),
                  src=f"setting:fabric:{fabric}:end_allowance_in")
        lay = b.f("lay", add(marker_len, div(mul(TWO, end), IPY)), DL, m["lay_length_yd"], ms, mc)
        fabric_m = b.f("fabric_marker", mul(plies_all.result, lay.result), DF, m["fabric_yd"], ms, mc)
        plan_f += [lay, *in_m(lay, "lay_m", DL, ms, mc), fabric_m, *in_m(fabric_m, "fabric_marker_m", DF, ms, mc)]

        # Minutes for this marker's spreads.
        spreading = b.f("spreading", mul(plies_all.result, add(a, mul(bb, lay.result))), DM,
                        sum(_spread(out, i)["minutes"]["spreading"] for i in m["spread_indexes"]), ms, mc)
        exact_cut = sum(_spread(out, i)["minutes"]["cutting"] for i in m["spread_indexes"])
        per = {row: line_q(row, "perimeter", lines[row]["perimeter_in"], None, "perimeter_in") for row in rows}
        holes = {row: line_q(row, "holes", lines[row]["drill_holes"], 0, "drill_holes") for row in rows}
        panels = {row: line_q(row, "panels", lines[row]["panels"], 0) for row in rows}
        per_set = {r: add(mul(per[r], cutm), mul(holes[r], drill)) for r in rows}
        if len(rows) == 1:
            r = rows[0]
            cutting = b.f("cutting", mul(spreads, sets[r], per_set[r]), DM, exact_cut, ms, mc)
            stacks = b.f("stacks", mul(spreads, sets[r], panels[r]), 0,
                         m["copies"] * m["items"][0]["sets"] * lines[r]["panels"], ms, mc)
            extra = []
        else:
            set_f = b.f("cut_set", add(*[mul(sets[r], per_set[r]) for r in rows]), DM, exact_cut / m["copies"], ms, mc)
            cutting = b.f("cutting", mul(spreads, set_f.result), DM, exact_cut, ms, mc)
            stacks = b.f("stacks", mul(spreads, add(*[mul(sets[r], panels[r]) for r in rows])), 0,
                         m["copies"] * sum(i["sets"] * lines[i["row"]]["panels"] for i in m["items"]), ms, mc)
            extra = [set_f]
        per_stack = add(bundle, number, rack)
        exact_handle = sum(_spread(out, i)["minutes"]["handling"] for i in m["spread_indexes"])
        if per_piece is not None:
            pcs_panels = add(*[mul(sets[r], plies, spreads, panels[r]) for r in rows]) if len(rows) > 1 \
                else mul(sets[rows[0]], plies, spreads, panels[rows[0]])
            handling = b.f("handling", add(mul(stacks.result, per_stack), mul(pcs_panels, per_piece)), DM,
                           exact_handle, ms, mc)
        else:
            handling = b.f("handling", mul(stacks.result, per_stack), DM, exact_handle, ms, mc)
        plot_h = b.f("plotter_handling", mul(spreads, ph), DM, m["copies"] * site("plotter_handling_min"), ms, mc)
        printing = b.f("printing", mul(spreads, marker_len, plot_min), DM,
                       m["copies"] * m["marker_length_yd"] * site("plotter_min_per_yd"), ms, mc)
        marker_yd = b.f("marker_yd", mul(spreads, marker_len), DM, m["copies"] * m["marker_length_yd"], ms, mc)
        min_f += [spreading, *extra, cutting, stacks, handling, plot_h, printing, marker_yd]
        marker_res.append({"m": m, "fabric": fabric_m, "spreading": spreading, "cutting": cutting,
                           "handling": handling, "plot_h": plot_h, "printing": printing, "marker_yd": marker_yd,
                           "plies_all": plies_all, "spreads": spreads})

    # Fabric and rolls per fabric and color group.
    group_rolls: list[Q] = []
    group_fabric: list[Q] = []
    for g in out["bom"]["groups"]:
        name = g["group"]
        mine = [r["fabric"].result for r in marker_res if r["m"]["group"] == name]
        gyd = b.f("fabric_group", add(*mine), DF, g["fabric_yd"], name, "_" + _code(name)) if len(mine) > 1 else None
        gq = gyd.result if gyd else Q(mine[0].code, mine[0].label, mine[0].value, mine[0].decimals)
        rl = b.q("roll_len", g["roll_length_yd"], None, g["fabric_type"], "_" + _code(g["fabric_type"]),
                 src=f'setting:fabric:{g["fabric_type"]}:roll_length_yd')
        rolls = b.f("rolls_group", round_up(div(gq, rl)), 0, g["rolls"], name, "_" + _code(name))
        plan_f += ([gyd] if gyd else []) + [rolls]
        group_rolls.append(rolls.result)
        group_fabric.append(gq)

    # Order totals.
    def summed(key: str, parts: list[Q], exact: float, decimals: int = DM) -> Q:
        if len(parts) == 1:
            return parts[0]
        f = b.f(key, add(*parts), decimals, exact)
        min_f.append(f)
        return f.result

    m_out = out["minutes"]
    t_spread = summed("spreading", [r["spreading"].result for r in marker_res], m_out["spreading"])
    t_cut = summed("cutting", [r["cutting"].result for r in marker_res], m_out["cutting"])
    t_handle = summed("handling", [r["handling"].result for r in marker_res], m_out["handling"])
    t_ph = summed("plotter_handling", [r["plot_h"].result for r in marker_res], m_out["plotter_handling"])
    t_print = summed("printing", [r["printing"].result for r in marker_res], m_out["printing"])
    t_marker_yd = summed("marker_yd", [r["marker_yd"].result for r in marker_res], out["bom"]["marker_yd"])
    rolls_all = summed("rolls", group_rolls, out["bom"]["rolls"], 0)
    load = b.f("roll_loading", mul(rolls_all, b.q("roll_min", site("roll_loading_min"),
                                                  src="setting:site:roll_loading_min")), DM, m_out["roll_loading"])
    nest = None
    cap = out["capacity"]
    if cap["marker_making_on"]:
        nest = b.f("marker_making", mul(b.q("new_markers", out["counts"]["new_markers"], 0, src="plan"),
                                        b.q("nest", site("marker_making_min"), src="setting:site:marker_making_min")),
                   DM, m_out["marker_making"])
        min_f.append(nest)
    nested = [nest.result] if nest else []
    # The cutting crew spreads, loads rolls and cuts; the support crew does the rest. With no support crew (and in
    # a run saved before it existed) the cutting crew carries it all. The test on the support crew stays in the
    # formulas, so a workbook whose support crew is changed to 0, or from 0, still gives what a run would.
    support = b.q("support", site("support_crew"), 0, src="setting:site:support_crew")
    zero = C("zero", 0)
    rest = add(t_handle, t_ph, *nested)
    crew_min = b.f("crew_min", add(t_spread, load.result, t_cut, if_above_0(support, zero, rest)), DM,
                   m_out["cutting_crew"])
    support_min = b.f("support_min", if_above_0(support, rest, zero), DM, m_out["support_crew"])
    # The crews' hours of work on the order, both crews together (the people section, Dec 22).
    work_h = b.f("work_h", div(add(crew_min.result, support_min.result), SIXTY), DM, cap["work_hours"], unit="h")
    min_f += [load, crew_min, support_min, work_h]

    # Cutting hours.
    shift = b.q("shift", site("shift_hours"), src="setting:site:shift_hours")
    eff = b.q("eff", site("efficiency_pct") / 100, src="setting:site:efficiency_pct")
    chs = b.f("crew_h_shift", mul(shift, b.q("crew", site("crew"), 0, src="setting:site:crew"), eff), DM,
              cap["crew_hours_per_shift"])
    cs = b.f("crew_shifts", div(div(crew_min.result, SIXTY), chs.result), DS, cap["shifts_crew"])
    phs = b.f("plot_h_shift", mul(shift, b.q("plotters", site("plotters"), 0, src="setting:site:plotters"), eff),
              DM, cap["plotter_hours_per_shift"])
    ps = b.f("plot_shifts", div(div(t_print, SIXTY), phs.result), DS, cap["shifts_plotter"])
    shs = b.f("sup_h_shift", mul(shift, support, eff), DM, cap["support_hours_per_shift"])
    ss = b.f("sup_shifts", if_above_0(support, div(div(support_min.result, SIXTY), shs.result), zero), DS,
             cap["shifts_support"])
    hours_f = [chs, cs, shs, ss, phs, ps]
    parts = [cs.result, ss.result, ps.result]
    if cap["relaxation_on"]:
        ths = b.f("table_h_shift", mul(shift, b.q("tables", site("tables"), 0, src="setting:site:tables")), DM,
                  cap["table_hours_per_shift"])
        ts = b.f("table_shifts", div(b.q("table_hours", cap["table_hours"], DM, src="plan"), ths.result), DS,
                 cap["shifts_table"])
        hours_f += [ths, ts]
        parts.append(ts.result)
    shifts = b.f("shifts", larger(*parts), DS, cap["shifts"])
    hours = b.f("hours", mul(shifts.result, shift), 2, cap["cutting_hours"], unit="h")
    hours_f += [shifts, hours]
    # The horizon is a run choice the workbook's sentences test against, past it or not.
    horizon = b.q("horizon", cap["horizon_shifts"], 0, src="input:choice:horizon_shifts")
    if cap["past_horizon_hours"] > 0:
        hours_f.append(b.f("past", sub(hours.result, mul(horizon, shift)), 2, cap["past_horizon_hours"], unit="h"))
    # The answer, the PDF and the capacity table show the cutting hours to one decimal: the step ends on that value.
    hours_f.append(b.f("hours_shown", to_tenth(hours.result), 1, float(half_up(cap["cutting_hours"], 1)), unit="h"))

    # The totals the tiles show.
    tot_f: list[Formula] = []
    cut_parts = [q for row in sorted(line_cut) for q in line_cut[row]]
    if len(cut_parts) > 1:
        pieces = b.f("pieces_all", add(*cut_parts), 0, out["order"]["pieces_cut"])
        tot_f.append(pieces)
        pieces = pieces.result
    else:
        pieces = cut_parts[0]
    summed_into(tot_f, b, "spreads_all", [r["spreads"] for r in marker_res], out["counts"]["spreads"], 0)
    fabric_all = summed_into(tot_f, b, "fabric_all", group_fabric, out["bom"]["fabric_yd"], DF)
    per_piece = b.f("fabric_piece", div(fabric_all, pieces), 4, out["bom"]["fabric_yd_per_piece"])
    tot_f += [per_piece, *in_m(per_piece, "fabric_piece_m", 4)]
    if units == "metric":
        tot_f.append(b.f("fabric_m", mul(fabric_all, C("m_per_yd", 0.9144)), 2, out["bom"]["fabric_yd"] * 0.9144))
    week = b.q("week", cap["hours_per_week"], src="setting:site:hours_per_week")
    pw = b.f("pieces_week", div(mul(pieces, div(week, shift)), shifts.result), 0, cap["pieces_per_week"])
    plies_parts = [r["plies_all"].result for r in marker_res]
    plies_all = summed_into(tot_f, b, "plies_all_order", plies_parts, out["counts"]["plies"], 0)
    plw = b.f("plies_week", div(mul(plies_all, div(week, shift)), shifts.result), 0, cap["plies_per_week"])
    phr = b.f("pieces_hour", div(pw.result, week), 0, cap["pieces_per_hour"])
    tot_f += [pw, plw, phr]
    if view.get("shows_cost") and "cost" in out:
        c = out["cost"]["labor_by_activity"]
        cost = []
        r_spread = b.q("rate_spread", site("rate_spreading"), src="setting:site:rate_spreading")
        cost.append(b.f("cost_spread", mul(div(add(t_spread, load.result), SIXTY), r_spread), DM,
                        c["spreading"] + c["roll_loading"]))
        cost.append(b.f("cost_cut", mul(div(t_cut, SIXTY), b.q("rate_cut", site("rate_cutting"),
                                                                src="setting:site:rate_cutting")), DM, c["cutting"]))
        cost.append(b.f("cost_handle", mul(div(add(t_handle, t_ph), SIXTY),
                                           b.q("rate_handle", site("rate_handling"), src="setting:site:rate_handling")),
                        DM, c["handling"] + c["plotter_handling"]))
        if nest:
            cost.append(b.f("cost_nest", mul(div(nest.result, SIXTY), b.q("rate_nest", site("rate_marker_making"),
                                                                           src="setting:site:rate_marker_making")),
                            DM, c["marker_making"]))
        labor = b.f("labor", add(*[f.result for f in cost]), DM, out["cost"]["labor"])
        mk = b.f("marker_cost", mul(t_marker_yd, b.q("paper", site("marker_cost_per_yd"),
                                                     src="setting:site:marker_cost_per_yd")), DM, out["cost"]["marker"])
        oc = b.f("order_cost", add(labor.result, mk.result), 2, out["cost"]["total"])
        cpp = b.f("cost_piece", div(oc.result, pieces), 4, out["cost"]["per_piece"])
        tot_f += [*cost, labor, mk, oc, cpp]

    n = out["counts"]
    pcs, pc = ("pzas", "pza") if lang == "es" else ("pcs", "pc")
    b.step("order", order_f, f'{out["order"]["quantity"]:,} {pcs}')
    # The step's summary follows the page's units, as its numbers do there.
    k, lu = (0.9144, "m") if units == "metric" else (1.0, "yd")
    # Each step's summary rounds as its formulas do (half up), so a heading never reads 22.98 over "= 22.99".
    b.step("layplan", plan_f,
           f'{n["spreads"]} · {n["plies"]:,} · {grouped(out["bom"]["fabric_yd"] * k, 1)} {lu} · {out["bom"]["rolls"]}')
    b.step("minutes", min_f, f'{grouped(m_out["crew"] + m_out["marker_making"], 2)} · {grouped(m_out["printing"], 2)}')
    b.step("hours", hours_f, f'{grouped(cap["cutting_hours"], 1)} h')
    b.step("totals", tot_f, f'{out["order"]["pieces_cut"]:,} {pcs} · {grouped(out["bom"]["fabric_yd_per_piece"] * k, 4)} '
                            f'{lu}/{pc}')
    return b


def summed_into(into: list, b: Builder, key: str, parts: list[Q], exact: float, decimals: int = DM) -> Q:
    if len(parts) == 1:
        return Q(parts[0].code, parts[0].label, parts[0].value, parts[0].decimals)
    f = b.f(key, add(*parts), decimals, exact)
    into.append(f)
    return f.result


def _spread(out: dict, index: int) -> dict:
    return out["spreads"][index - 1]


def _code(text: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in text.lower()).strip("_")


def steps(view: dict, lang: str = "en", units: str = "us") -> list[dict]:
    """The steps as the page and the PDF show them."""
    b = build(view, lang, units)
    return [{"key": s["key"], "title": s["title"], "result": s["result"],
             "formulas": [f.parts(lang) for f in s["formulas"]]} for s in b.steps]
