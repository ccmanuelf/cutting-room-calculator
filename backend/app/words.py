"""Spanish for every text the backend writes: the settings' labels, notes and units, the flags and warnings a run
keeps, and every error message.

The owner's answer to D4 (Dec 17) was to translate these in a later pull request; this is it (Dec 22). The English
stays where it is written (the seed file, the engine, the routes), so nothing English changes; `say` turns any of
those texts into Spanish. The page shows the settings from its own locale files, which a test holds equal to the
Spanish here, so the page and the reports never disagree.

A text `say` does not know comes back unchanged: a fabric type's or a profile's name is the person's own and stays as
they typed it.
"""

from __future__ import annotations

import re

from .engine.settings import load_seed

# Every site setting, by its key: Spanish label and note. The English is the seed file's.
SITE = {
    "shift_hours": ("Horas por turno", ""),
    "plan_year": ("Año del plan", "Fija el máximo legal semanal cuando las horas por semana están en blanco."),
    "hours_per_week": ("Horas por semana",
                       "En blanco usa el máximo legal del año del plan (México, Ley Federal del Trabajo art. 59): "
                       "46 h en 2027, 44 en 2028, 42 en 2029, 40 desde 2030. Puede bajarse a 40 en las áreas que "
                       "trabajan 5 x 8."),
    "efficiency_pct": ("Eficiencia", "Se aplica una vez, a las horas disponibles de cuadrilla y de plotter."),
    "table_length_yd": ("Largo de la mesa", "El tendido más largo que cabe en la mesa."),
    "tables": ("Mesas", "Las horas de mesa se revisan solo cuando el relajado está encendido."),
    "crew": ("Cuadrilla de corte", "Tiende, carga los rollos y corta."),
    "support_crew": ("Cuadrilla de apoyo",
                     "Hace los bultos, los numera, los acomoda y los etiqueta, atiende el plotter y hace los trazos "
                     "nuevos. Con 0, ese trabajo pasa a la cuadrilla de corte."),
    "plotters": ("Plotters", "Estimado del propietario: dos plotters por cada seis mesas de 30 yd."),
    "plotter_min_per_yd": ("Velocidad del plotter", "Tiempo del plotter, no de la cuadrilla."),
    "plotter_handling_min": ("Manejo del plotter",
                             "Estimado hasta medirlo: elegir el archivo y ponerlo en cola, meter y sacar el papel, "
                             "llevarlo a la mesa. Se carga a la cuadrilla de apoyo."),
    "marker_making_min": ("Hechura de trazos (acomodo)",
                          "Apagado hasta que tenga un valor. Cuenta solo en las líneas marcadas como trazo nuevo."),
    "spread_fixed_min": ("Tendido, parte fija (a)", "Estimado hasta medir un tendido corto y uno largo."),
    "spread_per_yd_min": ("Tendido, por yarda (b)", "Estimado hasta medir un tendido corto y uno largo."),
    "roll_loading_min": ("Carga de rollos", "Los rollos se cuentan por grupo de tipo de tela y color."),
    "cut_min_per_in": ("Corte, por pulgada de perímetro", "Por tendido, igual con 10 que con 40 capas."),
    "drill_min_per_hole": ("Perforación", ""),
    "bundling_min": ("Bultos y clasificación", ""),
    "numbering_min": ("Numeración, capa de arriba y de abajo", ""),
    "ticket_per_piece_min": ("Etiquetado por pieza",
                             "Estimado hasta medirlo; se suma al tiempo por bulto solo cuando la orden elige etiquetar "
                             "cada pieza."),
    "racking_min": ("Acomodo en racks", ""),
    "overproduction_pct": ("Tolerancia de sobreproducción",
                           "Valor de la planta; un tipo de tela o un artículo puede llevar el suyo."),
    "ply_floor": ("Altura de capas mínima preferida",
                  "Una preferencia, no una regla: el modo estimado prefiere tendidos de al menos estas capas, y una "
                  "orden pequeña baja de ahí."),
    "rate_spreading": ("Tarifa de tendido y carga de rollos",
                       "Valor público de ejemplo, igual en todo; ponga la tarifa de su planta."),
    "rate_cutting": ("Tarifa de corte", "Valor público de ejemplo, igual en todo; ponga la tarifa de su planta."),
    "rate_handling": ("Tarifa de manejo y de manejo del plotter",
                      "Valor público de ejemplo, igual en todo; ponga la tarifa de su planta."),
    "rate_marker_making": ("Tarifa de hechura de trazos",
                           "Valor público de ejemplo, igual en todo; se usa solo cuando la hechura de trazos está "
                           "encendida."),
    "marker_cost_per_yd": ("Papel e impresión de trazos",
                           "Valor público de ejemplo, igual en todo; ponga el costo de su planta."),
}

# Every fabric type setting, by its key.
FABRIC = {
    "max_plies": ("Máximo de capas",
                  "El tope de capas por tendido de la tela; de 1 hasta 100 o más con tela delgada o una cortadora de "
                  "cuchilla alta."),
    "roll_length_yd": ("Largo del rollo", ""),
    "width_in": ("Ancho útil", ""),
    "end_allowance_in": ("Margen en cada extremo de la capa", "1 in en cada extremo, así que 2 in por capa."),
    "overproduction_pct": ("Tolerancia de sobreproducción", "En blanco usa el de la planta."),
    "relaxation_h": ("Tiempo de relajado",
                     "0 lo apaga. La tela relaja tendida en la mesa, así que sus horas cuentan contra las horas de "
                     "mesa."),
    "splice_allowance": ("Margen de empalme",
                         "Encendido suma los juegos de un trazo en cada unión de rollos, con trazos conocidos; "
                         "apagado de inicio."),
}

# The units that are words; symbols (h, %, yd, in, $/h, min/yd, ...) read the same in Spanish.
UNITS = {
    "count": "cantidad", "people": "personas", "plies": "capas", "year": "año", "on/off": "sí o no",
    "h/spread": "h/tendido", "min/hole": "min/perforación", "min/marker job": "min/trazo impreso",
    "min/new marker": "min/trazo nuevo", "min/piece": "min/pieza", "min/ply": "min/capa", "min/roll": "min/rollo",
    "min/stack": "min/bulto", "yd/piece": "yd/pieza", "m/piece": "m/pieza",
}

# The order fields an error names, as the engine writes them, with the article a Spanish sentence needs.
FIELDS = {
    "item": "el artículo", "size": "la talla", "color": "el color", "fabric type": "el tipo de tela",
    "quantity": "la cantidad", "marker": "el trazo", "marker length": "el largo del trazo",
    "pieces per marker": "las piezas por trazo", "yards per piece": "las yardas por pieza",
    "perimeter per piece": "el perímetro por pieza", "panels": "los paneles", "drill holes": "las perforaciones",
    "overproduction tolerance": "la tolerancia de sobreproducción",
}
PLURAL = {"pieces per marker", "yards per piece", "panels", "drill holes"}
# The order's own text fields.
ABOUT = {"Order name": "Nombre de la orden", "Product or style": "Producto o estilo", "Description": "Descripción"}


def _phrases() -> dict[str, str]:
    """English label or note → Spanish, for the seed's English texts."""
    out: dict[str, str] = {}
    profile = load_seed()["site_profiles"][0]
    for key, entry in profile["settings"].items():
        label, note = SITE[key]
        out[entry["label"]] = label
        if entry.get("note"):
            out[entry["note"]] = note
    for key, entry in profile["fabric_types"][0].items():
        if key == "name":
            continue
        label, note = FABRIC[key]
        out[entry["label"]] = label
        if entry.get("note"):
            out[entry["note"]] = note
    return out


PHRASES = _phrases()

# Whole messages that carry no value.
FIXED = {
    "Mode is solo or team": "El modo es solo o equipo",
    "Sign-in is only used in team mode": "El inicio de sesión se usa solo en modo equipo",
    "Too many wrong tries for this user name; wait 15 minutes and try again":
        "Demasiados intentos fallidos con este usuario; espere 15 minutos e intente de nuevo",
    "Wrong user name or password": "Usuario o contraseña incorrectos",
    "A user name is 2 to 40 letters, digits, dots, dashes or underscores":
        "Un usuario lleva de 2 a 40 letras, dígitos, puntos, guiones o guiones bajos",
    "Unknown role": "Rol desconocido",
    "That user name is taken": "Ese usuario ya existe",
    "No such user": "No existe ese usuario",
    "Keep at least one active Admin": "Debe quedar al menos un Admin activo",
    "Already in team mode": "Ya está en modo equipo",
    "lang is en or es; units is us or metric": "lang es en o es; units es us o metric",
    "No such saved result": "No existe ese resultado guardado",
    "Export is csv, xlsx, pdf or json": "La exportación es csv, xlsx, pdf o json",
    "tz is a time zone name, such as America/Mexico_City": "tz es el nombre de una zona horaria, como America/Mexico_City",
    "This result was saved by an earlier version of the calculator: run it again to export it":
        "Este resultado se guardó con una versión anterior de la calculadora: vuelva a calcularlo para exportarlo",
    "Sign in to continue": "Inicie sesión para continuar",
    "Only an Admin can do this": "Solo un Admin puede hacer esto",
    "Only a PowerUser or Admin can change settings": "Solo un PowerUser o Admin puede cambiar los ajustes",
    "A Reader views results; ask a Creator to run the plan":
        "Un Reader ve resultados; pida a un Creator que calcule el plan",
    "Add at least one order line": "Agregue al menos una línea a la orden",
    "Planning horizon must be a whole number of shifts, 1 to 5":
        "El horizonte de planeación es un número entero de turnos, de 1 a 5",
    "This order has too many lay shapes to search in one run; split it into more than one order":
        "Esta orden tiene demasiadas formas de tendido para buscar en un cálculo; divídala en más de una orden",
    "The order is no longer the sample: send it without the sample choice":
        "La orden ya no es la de ejemplo: envíela sin la opción de ejemplo",
    "No such site profile": "No existe ese perfil de planta",
    "Ticketing must be per stack or per piece": "El etiquetado es por bulto o por pieza",
    "Optimize must be fewest spreads or shortest lay": "La optimización es menos tendidos o tendido más corto",
    "Only a PowerUser or Admin changes a setting, even for one run":
        "Solo un PowerUser o Admin cambia un ajuste, aunque sea para un solo cálculo",
    "Keep at least one fabric type": "Debe quedar al menos un tipo de tela",
    "Nothing changed": "No cambió nada",
    "Only a PowerUser or Admin can add a site profile": "Solo un PowerUser o Admin puede agregar un perfil de planta",
    "A site profile needs a name of up to 80 characters, not already in use":
        "Un perfil de planta necesita un nombre de hasta 80 caracteres que no esté en uso",
    "Efficiency must be 100% or less": "La eficiencia es 100% o menos",
    "Marker making is off: no value has been set yet": "La hechura de trazos está apagada: aún no tiene valor",
    "An order line is not readable": "Una línea de la orden no se puede leer",
    "Only a PowerUser or Admin sets an item's overproduction tolerance":
        "Solo un PowerUser o Admin fija la tolerancia de sobreproducción de un artículo",
    "A new fabric type needs a name of up to 80 characters, not already in the list":
        "Un tipo de tela nuevo necesita un nombre de hasta 80 caracteres que no esté en la lista",
    "Loaded from the seed file": "Cargado del archivo inicial",
    "Copied from another profile": "Copiado de otro perfil",
    "Untitled order": "Orden sin nombre",
}

# Messages with values, most specific first. A group named t_… is a field or setting name and is translated too;
# every other group is copied as it is.
_N = r"[\d.,]+"
PATTERNS = [(re.compile(p), es) for p, es in [
    (rf"^Row (?P<row>\d+): pieces per marker and marker length, or yards per piece, is missing$",
     "Fila {row}: faltan las piezas por trazo y el largo del trazo, o las yardas por pieza"),
    (r"^Row (?P<row>\d+): a shared marker takes pieces per marker and marker length, not yards per piece$",
     "Fila {row}: un trazo compartido lleva piezas por trazo y largo del trazo, no yardas por pieza"),
    (r"^Row (?P<row>\d+): the line is not readable$", "Fila {row}: la línea no se puede leer"),
    (r"^Row (?P<row>\d+): the line number is not readable$", "Fila {row}: el número de línea no se puede leer"),
    (r"^Row (?P<row>\d+): two lines have the same line number$", "Fila {row}: dos líneas tienen el mismo número"),
    (r"^Row (?P<row>\d+): fabric type '(?P<v>.*)' is not in the list$",
     "Fila {row}: el tipo de tela '{v}' no está en la lista"),
    (rf"^Row (?P<row>\d+): quantity is more than (?P<n>{_N}) pieces; split the line$",
     "Fila {row}: la cantidad pasa de {n} piezas; divida la línea"),
    (r"^Row (?P<row>\d+): panels must be 1 or more and drill holes 0 or more$",
     "Fila {row}: los paneles son 1 o más y las perforaciones 0 o más"),
    (r"^Row (?P<row>\d+): overproduction tolerance must be zero or more$",
     "Fila {row}: la tolerancia de sobreproducción es cero o más"),
    (rf"^Row (?P<row>\d+): no exact plan fits; (?P<n>{_N}) pieces over$",
     "Fila {row}: ningún plan da la cantidad exacta; {n} piezas de más"),
    (rf"^Row (?P<row>\d+): no exact plan fits (?P<n>{_N}) pieces$",
     "Fila {row}: ningún plan da exactamente {n} piezas"),
    (rf"^Row (?P<row>\d+): one piece \((?P<n>{_N}) yd\) is longer than the table allows$",
     "Fila {row}: una pieza ({n} yd) es más larga de lo que permite la mesa"),
    (rf"^Row (?P<row>\d+): pieces this short \((?P<n>{_N}) yd\) give too many lay shapes to search; check the yards "
     r"per piece, or give a known marker$",
     "Fila {row}: piezas así de cortas ({n} yd) dan demasiadas formas de tendido para buscar; revise las yardas por "
     "pieza o dé un trazo conocido"),
    (r"^Rows (?P<rows>[\d, ]+): no plan fits within the tolerance$",
     "Filas {rows}: ningún plan cabe en la tolerancia"),
    (r"^Rows (?P<rows>[\d, ]+) share marker (?P<v>.*) but give different marker lengths$",
     "Las filas {rows} comparten el trazo {v} pero dan largos distintos"),
    (rf"^(?P<t_w>Rows? [\d, ]+): the lay \((?P<a>{_N}) yd\) is longer than the table \((?P<b>{_N}) yd\)$",
     "{t_w}: el tendido ({a} yd) es más largo que la mesa ({b} yd)"),
    (r"^Row (?P<row>\d+): (?P<t_f>.+) is missing$", "Fila {row}: {falta} {t_f}"),
    (r"^Row (?P<row>\d+): (?P<t_f>.+) must be a number$", "Fila {row}: {t_f} {debe} ser {number}"),
    (r"^Row (?P<row>\d+): (?P<t_f>.+) must be above zero$", "Fila {row}: {t_f} {debe} ser mayor que cero"),
    (r"^Row (?P<row>\d+): (?P<t_f>.+) must be a whole number$", "Fila {row}: {t_f} {debe} ser {whole}"),
    (rf"^Row (?P<row>\d+): (?P<t_f>.+) is longer than (?P<n>{_N}) characters$",
     "Fila {row}: {t_f} {pasa} de {n} caracteres"),
    (rf"^An order has at most (?P<n>{_N}) lines; split it into more than one order$",
     "Una orden tiene como máximo {n} líneas; divídala en más de una orden"),
    (rf"^This order needs more than (?P<n>{_N}) spreads; split it into more than one order$",
     "Esta orden necesita más de {n} tendidos; divídala en más de una orden"),
    (rf"^Hours per week \((?P<a>{_N})\) is above the legal maximum for (?P<y>\d+) \((?P<b>{_N})\)$",
     "Las horas por semana ({a}) pasan del máximo legal de {y} ({b})"),
    (rf"^Hours per week must be above 0 and no more than the legal maximum for (?P<y>\d+) \((?P<b>{_N}) h\)$",
     "Las horas por semana son más de 0 y no más del máximo legal de {y} ({b} h)"),
    (r"^(?P<g>.+): the lay plan search stopped at its work limit on this large group, so the plan cuts the order but "
     r"may not use the fewest spreads; splitting the order can help$",
     "{g}: la búsqueda del plan de tendido llegó a su límite de trabajo en este grupo grande, así que el plan corta "
     "la orden pero puede no usar los menos tendidos; dividir la orden puede ayudar"),
    (r"^(?P<v>.+): relaxation is on \((?P<n>[^ ]+) h per spread\)$",
     "{v}: el relajado está encendido ({n} h por tendido)"),
    (r"^(?P<t_f>.+) is an estimate until timed \((?P<n>[^ ]+) (?P<t_u>.+)\)$",
     "{t_f}: estimado hasta medirlo ({n} {t_u})"),
    (r"^Fabric type (?P<v>.+) added$", "Tipo de tela {v} agregado"),
    (r"^Fabric type (?P<v>.+) removed$", "Tipo de tela {v} quitado"),
    (r"^Unknown fabric type: (?P<v>.*)$", "Tipo de tela desconocido: {v}"),
    (r"^Unknown fabric setting: (?P<v>.*)$", "Ajuste de tela desconocido: {v}"),
    (r"^Unknown setting: (?P<v>.*)$", "Ajuste desconocido: {v}"),
    (r"^Unknown run choice: (?P<v>.*)$", "Opción de cálculo desconocida: {v}"),
    (r"^Unknown order line field: (?P<v>.*)$", "Campo de línea desconocido: {v}"),
    (rf"^A password needs at least (?P<n>{_N}) characters$", "La contraseña necesita al menos {n} caracteres"),
    (r"^(?P<v>[\w.]+) is not readable$", "{v} no se puede leer"),
    (r"^(?P<t_f>.+) is one line of text$", "“{t_f}” es una sola línea de texto"),
    (rf"^(?P<t_f>.+) is longer than (?P<n>{_N}) characters$", "“{t_f}” pasa de {n} caracteres"),
    (r"^(?P<t_f>.+) is missing$", "Falta “{t_f}”"),
    (r"^(?P<t_f>.+) must be a number$", "“{t_f}” debe ser un número"),
    (r"^(?P<t_f>.+) must be zero or more$", "“{t_f}” debe ser cero o más"),
    (r"^(?P<t_f>.+) must be a whole number$", "“{t_f}” debe ser un número entero"),
    (r"^(?P<t_f>.+) must be on or off$", "“{t_f}” debe estar encendido o apagado"),
    (r"^(?P<t_f>.+) must be above zero$", "“{t_f}” debe ser mayor que cero"),
    (rf"^(?P<t_f>.+) must be (?P<n>{_N}) or less$", "“{t_f}” debe ser {n} o menos"),
]]


def term(text: str) -> str:
    """A field, setting or unit name in Spanish; a fabric type's setting keeps the fabric's own name in front."""
    for table in (FIELDS, ABOUT, PHRASES, UNITS):
        if text in table:
            return table[text]
    if re.fullmatch(r"Rows? [\d, ]+", text):
        return ("Filas " if text.startswith("Rows") else "Fila ") + text.split(" ", 1)[1]
    fabric, sep, rest = text.partition(": ")
    if sep and rest in PHRASES:
        return f"{fabric}: {PHRASES[rest]}"
    return text


def say(text: str, lang: str) -> str:
    """The text in the asked language. English, and anything unknown, unchanged."""
    if lang != "es" or not isinstance(text, str):
        return text
    if text in FIXED:
        return FIXED[text]
    if text in PHRASES or text in UNITS:
        return term(text)
    if "; " in text:  # a settings version's note lists what changed
        parts = text.split("; ")
        if all(say(p, "es") != p for p in parts):
            return "; ".join(say(p, "es") for p in parts)
    known = term(text)
    if known != text:
        return known
    for pattern, es in PATTERNS:
        match = pattern.match(text)
        if match:
            groups = {k: term(v) if k.startswith("t_") else v for k, v in match.groupdict().items()}
            many = match.groupdict().get("t_f") in PLURAL
            verbs = {"debe": "deben", "falta": "faltan", "pasa": "pasan", "number": "números",
                     "whole": "números enteros"} if many else \
                {"debe": "debe", "falta": "falta", "pasa": "pasa", "number": "un número", "whole": "un número entero"}
            return es.format(**groups, **verbs)
    return text


def unit(text: str, lang: str) -> str:
    return UNITS.get(text, text) if lang == "es" else text


def request_language(query_lang: str | None, accept: str | None) -> str:
    """The page sends its language as ?lang= on the run routes and as Accept-Language on every call."""
    if query_lang in ("en", "es"):
        return query_lang
    return "es" if (accept or "").strip().lower().startswith("es") else "en"


def localize(view: dict, lang: str) -> dict:
    """A saved run's view with its settings, changes, flags and warnings in the language (for the reports)."""
    if lang != "es":
        return view
    out = dict(view)
    out["settings_used"] = [row | {"label": say(row["label"], lang), "note": say(row.get("note", ""), lang)}
                            for row in view["settings_used"]]
    out["one_run_changes"] = [c | {"label": say(c["label"], lang)} for c in view["one_run_changes"]]
    out["differs_from_default"] = [d | {"label": say(d["label"], lang)} for d in view["differs_from_default"]]
    output = dict(view["output"])
    output["warnings"] = [say(w, lang) for w in output.get("warnings", [])]
    output["flags"] = [say(f, lang) for f in output.get("flags", [])]
    out["output"] = output
    return out
