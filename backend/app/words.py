"""Spanish for every text the backend writes: the settings' labels, notes and units, the flags and warnings a run
keeps, and every error message.

The owner's answer to D4 (Dec 17) was to translate these in a later pull request; this is it (Dec 22). The English
stays where it is written (the seed file, the engine, the routes), so nothing English changes; `say` turns any of
those texts into Spanish. The page shows the settings from its own locale files, which a test holds equal to the
Spanish here, so the page and the reports never disagree.

A text `say` does not know comes back unchanged: a fabric's or a profile's name is the person's own and stays as
they typed it.
"""

from __future__ import annotations

import re

from .engine.rounding import plain
from .engine.settings import OLD_FABRIC, load_seed
from .sample import SAMPLE_ABOUT, SAMPLE_LINES, SAMPLE_WORDS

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
    "tables": ("Mesas", "Las horas de mesa se revisan solo cuando el reposo está encendido."),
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
    "roll_loading_min": ("Carga de rollos", "Los rollos se cuentan por grupo de tela y color."),
    "cut_min_per_in": ("Corte, por pulgada de perímetro", "Por tendido, igual con 10 que con 40 capas."),
    "drill_min_per_hole": ("Perforación", ""),
    "bundling_min": ("Bultos y clasificación", ""),
    "numbering_min": ("Numeración, capa de arriba y de abajo", ""),
    "ticket_per_piece_min": ("Etiquetado por pieza",
                             "Estimado hasta medirlo; se suma al tiempo por bulto solo cuando la orden elige etiquetar "
                             "cada pieza."),
    "racking_min": ("Acomodo en racks", ""),
    "max_plies": ("Máximo de capas",
                  "El tope de capas por tendido, para toda tela; de 1 hasta 100 o más con tela delgada o una "
                  "cortadora de cuchilla alta."),
    "roll_length_yd": ("Largo del rollo", ""),
    "width_in": ("Ancho útil", ""),
    "end_allowance_in": ("Margen en cada extremo de la capa", "1 in en cada extremo, así que 2 in por capa."),
    "relaxation_h": ("Tiempo de reposo",
                     "0 lo apaga. La tela reposa tendida en la mesa, así que sus horas cuentan contra las horas de "
                     "mesa."),
    "splice_allowance": ("Margen de empalme",
                         "Encendido suma los juegos de un trazo en cada unión de rollos, con trazos conocidos; "
                         "apagado de inicio."),
    "overproduction_pct": ("Tolerancia de sobreproducción", "Valor de la planta; un artículo puede llevar el suyo."),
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

# A fabric type's settings, by key, as versions and runs saved before Dec 23 hold them (engine.settings.OLD_FABRIC).
FABRIC = {
    "max_plies": ("Máximo de capas",
                  "El tope de capas por tendido de la tela; de 1 hasta 100 o más con tela delgada o una cortadora de "
                  "cuchilla alta."),
    "roll_length_yd": ("Largo del rollo", ""),
    "width_in": ("Ancho útil", ""),
    "end_allowance_in": ("Margen en cada extremo de la capa", "1 in en cada extremo, así que 2 in por capa."),
    "overproduction_pct": ("Tolerancia de sobreproducción", "En blanco usa el de la planta."),
    "relaxation_h": ("Tiempo de reposo",
                     "0 lo apaga. La tela reposa tendida en la mesa, así que sus horas cuentan contra las horas de "
                     "mesa."),
    "splice_allowance": ("Margen de empalme",
                         "Encendido suma los juegos de un trazo en cada unión de rollos, con trazos conocidos; "
                         "apagado de inicio."),
}

# The units that are words; symbols (h, %, yd, in, $/h, min/yd, ...) read the same in Spanish.
UNITS = {
    "count": "cantidad", "people": "personas", "plies": "capas", "year": "año", "on/off": "encendido/apagado",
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
# The order's own text fields, as their messages name them.
ABOUT = {"Product or style": "Producto o estilo", "Description": "Descripción"}


def _phrases() -> dict[str, str]:
    """English label or note → Spanish, for the seed's English texts."""
    out: dict[str, str] = {}
    profile = load_seed()["site_profiles"][0]
    for key, entry in profile["settings"].items():
        label, note = SITE[key]
        out[entry["label"]] = label
        if entry.get("note"):
            out[entry["note"]] = note
    for key, entry in OLD_FABRIC.items():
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
    "Keep at least one active Admin": "Debe quedar al menos un Administrador activo",
    "Already in team mode": "Ya está en modo equipo",
    "lang is en or es; units is us or metric": "lang es en o es; units es us o metric",
    "plan is quick or full": "plan es quick o full",
    "No such saved result": "No existe ese resultado guardado",
    "Export is csv, xlsx, pdf or json": "La exportación es csv, xlsx, pdf o json",
    "tz is a time zone name, such as America/Mexico_City": "tz es el nombre de una zona horaria, como America/Mexico_City",
    "This result was saved by an earlier version of the calculator: run it again to export it":
        "Este resultado se guardó con una versión anterior de la calculadora: vuelva a calcularlo para exportarlo",
    "Sign in to continue": "Inicie sesión para continuar",
    "Only an Admin can do this": "Solo un Administrador puede hacer esto",
    "The public demo keeps no shared changes: change values for your own run only":
        "La demostración pública no guarda cambios compartidos: cambie los valores solo para su propio cálculo",
    "The public demo has no sign-in, accounts or team mode":
        "La demostración pública no tiene inicio de sesión, cuentas ni modo equipo",
    "Only a PowerUser or Admin can change settings":
        "Solo un Usuario avanzado o un Administrador puede cambiar los ajustes",
    "A Reader views results; ask a Creator to run the plan":
        "Un Lector ve resultados; pida a un Creador que calcule el plan",
    "Add at least one order line": "Agregue al menos una línea a la orden",
    "This order has more lay shapes than the public demo searches in one run; split it, or run the calculator on your "
    "own computer":
        "Esta orden tiene más formas de tendido de las que la demostración pública busca en un cálculo; divídala o use "
        "la calculadora en su propia computadora",
    "Planning horizon must be a whole number of shifts, 1 to 5":
        "El horizonte de planeación es un número entero de turnos, de 1 a 5",
    "This order has too many lay shapes to search in one run; split it into more than one order":
        "Esta orden tiene demasiadas formas de tendido para buscar en un cálculo; divídala en más de una orden",
    "The order is no longer the sample: send it without the sample choice":
        "La orden ya no es la de ejemplo: envíela sin la opción de ejemplo",
    "No such site profile": "No existe ese perfil del sitio",
    "Ticketing must be per stack or per piece": "El etiquetado es por bulto o por pieza",
    "Optimize must be fewest spreads or shortest lay": "La optimización es menos tendidos o tendido más corto",
    "Only a PowerUser or Admin changes a setting, even for one run":
        "Solo un Usuario avanzado o un Administrador cambia un ajuste, aunque sea para un solo cálculo",
    "Nothing changed": "No cambió nada",
    "Only a PowerUser or Admin can add a site profile":
        "Solo un Usuario avanzado o un Administrador puede agregar un perfil del sitio",
    "A site profile needs a name of up to 80 characters, not already in use":
        "Un perfil del sitio necesita un nombre de hasta 80 caracteres que no esté en uso",
    "Efficiency must be 100% or less": "La eficiencia es 100% o menos",
    "Marker making is off: no value has been set yet": "La hechura de trazos está apagada: aún no tiene valor",
    "An order line is not readable": "Una línea de la orden no se puede leer",
    "Only a PowerUser or Admin sets an item's overproduction tolerance":
        "Solo un Usuario avanzado o un Administrador fija la tolerancia de sobreproducción de un artículo",
    "Settings hold one set of cutting values: there are no fabric types to change":
        "La configuración tiene un solo juego de valores de corte: no hay tipos de tela que cambiar",
    "Loaded from the seed file": "Cargado del archivo inicial",
    "New marker and grouping on an order line are on or off (true or false)":
        "Trazo nuevo y agrupar, en una línea de la orden, se marcan o se desmarcan (true o false)",
    "Too many requests from this address; wait a minute and try again":
        "Demasiadas solicitudes desde esta dirección; espere un minuto y vuelva a intentarlo",
    "The public demo is busy with other runs; try again in a moment":
        "La demostración pública está ocupada con otros cálculos; vuelva a intentarlo en un momento",
    "Copied from another profile": "Copiado de otro perfil",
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
    (r"^Row (?P<row>\d+): fabric type '(?P<fab>.*)' is not in the list$",
     "Fila {row}: el tipo de tela '{fab}' no está en la lista"),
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
    (rf"^Row (?P<row>\d+): pieces this short \((?P<n>{_N}) yd\) give more lay shapes than the public demo searches; "
     r"give a known marker, or run the calculator on your own computer$",
     "Fila {row}: piezas así de cortas ({n} yd) dan más formas de tendido de las que busca la demostración pública; "
     "dé un trazo conocido o use la calculadora en su propia computadora"),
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
    (rf"^This order needs more than (?P<n>{_N}) spreads, past the public demo's limit; split it, or run the calculator "
     r"on your own computer$",
     "Esta orden necesita más de {n} tendidos, más de lo que admite la demostración pública; divídala o use la "
     "calculadora en su propia computadora"),
    (rf"^This run has more than (?P<n>{_N}) spreads, past the public demo's limit for a PDF or XLSX; export it as CSV "
     r"or JSON, or run the calculator on your own computer$",
     "Este cálculo tiene más de {n} tendidos, más de lo que la demostración pública exporta en PDF o XLSX; expórtelo "
     "en CSV o JSON, o use la calculadora en su propia computadora"),
    (rf"^The request is larger than the calculator takes \((?P<n>{_N}) KB\); send a smaller order$",
     "La solicitud es más grande de lo que acepta la calculadora ({n} KB); envíe una orden más pequeña"),
    (r"^(?P<g>.+): the lay plan search is larger than the public demo allows; split the order, or run the calculator "
     r"on your own computer$",
     "{g}: la búsqueda del plan de tendido es más grande de lo que admite la demostración pública; divida la orden o "
     "use la calculadora en su propia computadora"),
    (rf"^Hours per week \((?P<a>{_N})\) is above the legal maximum for (?P<y>\d+) \((?P<b>{_N})\)$",
     "Las horas por semana ({a}) pasan del máximo legal de {y} ({b})"),
    (rf"^Hours per week must be above 0 and no more than the legal maximum for (?P<y>\d+) \((?P<b>{_N}) h\)$",
     "Las horas por semana son más de 0 y no más del máximo legal de {y} ({b} h)"),
    (r"^(?P<g>.+): the lay plan search stopped at its work limit on this large group, so the plan cuts the order but "
     r"may not use the fewest spreads; splitting the order can help$",
     "{g}: la búsqueda del plan de tendido llegó a su límite de trabajo en este grupo grande, así que el plan corta "
     "la orden pero puede no usar los menos tendidos; dividir la orden puede ayudar"),
    (r"^(?P<g>.+): the ply-height search could not finish, so the quick plan stands$",
     "{g}: la búsqueda de alturas de capas no pudo terminar, así que se queda el plan rápido"),
    (r"^(?P<g>.+): the ply-height search stopped at its time limit, so the plan may not use the fewest spreads$",
     "{g}: la búsqueda de alturas de capas llegó a su límite de tiempo, así que el plan puede no usar los menos "
     "tendidos"),
    (r"^(?P<v>.+): relaxation is on \((?P<n>[^ ]+) h per spread\)$",
     "{v}: el reposo está encendido ({n} h por tendido)"),
    (r"^(?P<t_f>.+) is an estimate until timed \((?P<n>[^ ]+) (?P<t_u>.+)\)$",
     "{t_f}: estimado hasta medirlo ({n} {t_u})"),
    (r"^Fabric type (?P<v>.+) added$", "Tipo de tela {v} agregado"),
    (r"^Fabric type (?P<v>.+) removed$", "Tipo de tela {v} quitado"),
    (r"^One-run changes for two fabric types give (?P<t_f>.+) different values; the site has one set of cutting "
     r"values$",
     "Los cambios de un solo cálculo para dos tipos de tela dan valores distintos a {t_f}; la planta tiene un solo "
     "juego de valores de corte"),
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


# The names the seed file ships inside its setting values (site profiles, and until Dec 23 fabric types), read in
# Spanish on the Spanish page and reports while the stored name is still the shipped English one. Display only: the
# store keeps the name, and a name a person typed stays as typed. A fabric's name is read so only on the untouched
# sample and on a run saved before Dec 23 (fabric_names); on any other order it is a label as typed. frontend/src/locales/es.json "names" holds the same words
# (test_words.py keeps them equal).
NAMES = {"Site A": "Planta A", "Site B": "Planta B", "Body": "Cuerpo", "Main": "Principal", "Lining": "Forro",
         "Vinyl or upholstery": "Vinil o tapicería"}

# Shipped labels a later version replaced, by the setting they named (the crew became the cutting crew on Dec 22).
# A store or a saved result from before reads them in today's wording.
RETIRED_SITE_LABELS = {"Crew": "crew"}

# The blank order name, stored as "" since Dec 23; "Untitled order" is what earlier versions stored.
UNTITLED = {"en": "Untitled order", "es": "Orden sin nombre"}


def name(text, lang: str, taken=()):
    """A shipped site or fabric type name in the language; any other name as it is. A shipped name stays in English
    where a person gave another of the same list the Spanish one (`taken`), so the two never read alike."""
    if lang != "es" or not isinstance(text, str) or NAMES.get(text) in taken:
        return text
    return NAMES.get(text, text)


def group(text, lang: str, taken=(), sample=False, shipped=True):
    """A fabric and color group, "Body · Navy": the color as typed (the sample's own color in the language, on a run
    of the sample); the fabric's shipped name in the language where `shipped` says the run's fabric names are the
    shipped ones (fabric_names), else as typed."""
    if lang != "es" or not isinstance(text, str):
        return text
    fabric, sep, color = text.partition(" · ")
    return f"{name(fabric, lang, taken) if shipped else fabric}{sep}{sample_word(color, lang, sample)}"


def fabric_names(view: dict) -> bool:
    """Whether a run's fabric names are shipped words, read in the page's language: the untouched sample (its Body),
    and a run saved before Dec 23, whose fabrics were the site's fabric types (its settings name them, by scope), so it
    reads as it did. On any other order a fabric is a name the person typed, a label that stays as typed in every
    language and export (settled 44, 57)."""
    sample = bool(((view.get("inputs") or {}).get("choices") or {}).get("sample"))
    return sample or any(row["scope"].startswith("fabric:") for row in view.get("settings_used", []))


# The sample order's own words (sample.py: its item, color, name, product and description) in Spanish, on a run of the
# sample only: the request and the store keep the English, and the same words on an order of a person's own stay as
# typed. frontend/src/locales/es.json cut.sample holds the same words (test_words.py keeps them equal).
# A run of the sample an earlier version saved from the Spanish page kept its name, product and description in
# Spanish: on an English page they read in English.
SAMPLE_SPANISH = {(SAMPLE_LINES[0] | SAMPLE_ABOUT)[key]: word for key, word in SAMPLE_WORDS["es"].items()}
SAMPLE_ENGLISH = {word: english for english, word in SAMPLE_SPANISH.items()}


def sample_word(text, lang: str, sample: bool):
    if not sample or not isinstance(text, str):
        return text
    return (SAMPLE_SPANISH if lang == "es" else SAMPLE_ENGLISH).get(text, text)


def order_name(text: str, lang: str) -> str:
    return UNTITLED[lang] if text in ("", UNTITLED["en"]) else text


# ---------------------------------------------------------------- notes a run or a settings version keeps as codes
# Since Dec 23 a run keeps its flags and warnings, and a settings version its note, as a code with its values; the
# text is written when read, in the reader's language, with today's setting names. Older runs and versions kept
# English sentences: one that reads as a shipped wording is read as its code; anything else stays as written.
SEED_SITE = load_seed()["site_profiles"][0]["settings"]
SEED_FABRIC = OLD_FABRIC

NOTE_TEXT = {
    "marker_making_off": ("Marker making is off: no value has been set yet",
                          "La hechura de trazos está apagada: aún no tiene valor"),
    "estimate": ("{label} is an estimate until timed ({value} {unit})", "{label}: estimado hasta medirlo ({value} {unit})"),
    "relaxation": ("{fabric}: relaxation is on ({value} h per spread)", "{fabric}: el reposo está encendido ({value} h por tendido)"),
    "relaxation_on": ("Relaxation is on ({value} h per spread)", "El reposo está encendido ({value} h por tendido)"),
    "long_lay": ("{rows}: the lay ({lay} yd) is longer than the table ({table} yd)",
                 "{rows}: el tendido ({lay} yd) es más largo que la mesa ({table} yd)"),
    "search_limit": ("{group}: the lay plan search stopped at its work limit on this large group, so the plan cuts the "
                     "order but may not use the fewest spreads; splitting the order can help",
                     "{group}: la búsqueda del plan de tendido llegó a su límite de trabajo en este grupo grande, así "
                     "que el plan corta la orden pero puede no usar los menos tendidos; dividir la orden puede ayudar"),
    "joint_failed": ("{group}: the ply-height search could not finish, so the quick plan stands",
                     "{group}: la búsqueda de alturas de capas no pudo terminar, así que se queda el plan rápido"),
    "joint_time": ("{group}: the ply-height search stopped at its time limit, so the plan may not use the fewest "
                   "spreads",
                   "{group}: la búsqueda de alturas de capas llegó a su límite de tiempo, así que el plan puede no usar "
                   "los menos tendidos"),
    "week_above_legal": ("Hours per week ({hours}) is above the legal maximum for {year} ({legal})",
                         "Las horas por semana ({hours}) pasan del máximo legal de {year} ({legal})"),
    "over": ("Row {row}: no exact plan fits; {n} pieces over", "Fila {row}: ningún plan da la cantidad exacta; {n} piezas de más"),
    "seed": ("Loaded from the seed file", "Cargado del archivo inicial"),
    "copied": ("Copied from another profile", "Copiado de otro perfil"),
    "fabric_added": ("Fabric type {fabric} added", "Tipo de tela {fabric} agregado"),
    "fabric_removed": ("Fabric type {fabric} removed", "Tipo de tela {fabric} quitado"),
}

# The note of the one version in which a profile's fabric types became one set of cutting values (store.fold_version,
# Dec 23). Kept as codes from the start, so no older English reads back as them.
FOLD_TEXT = {
    "folded": ("One set of cutting values, from fabric type {fabric}",
               "Un solo juego de valores de corte, del tipo de tela {fabric}"),
    "folded_empty": ("One set of cutting values", "Un solo juego de valores de corte"),
    "fold_differed": ("{fabric} differed: {label} {value}, now {kept}",
                      "{fabric} era distinto: {label} {value}, ahora {kept}"),
    # The fabric type the set came from had its own tolerance, which is now the site's.
    "fold_site": ("{label} for the site: {was}, now {value}, from fabric type {fabric}",
                  "{label} de la planta: {was}, ahora {value}, del tipo de tela {fabric}"),
}

FOLD_WORDS = {"on": ("on", "encendido"), "off": ("off", "apagado"), "blank": ("blank", "en blanco")}


def _fold_value(value, key: str, lang: str) -> str:
    """A value a folded fabric type held, as its version note shows it: a number with its unit, on or off, blank."""
    i = 1 if lang == "es" else 0
    if isinstance(value, bool):
        return FOLD_WORDS["on" if value else "off"][i]
    if value is None:
        return FOLD_WORDS["blank"][i]
    shown_unit = SEED_SITE.get(key, {}).get("unit", "")
    shown_unit = "" if shown_unit in ("count", "on/off") else unit(shown_unit, lang)
    text = plain(value) if isinstance(value, (int, float)) else str(value)
    return f"{text} {shown_unit}".strip()

_NOTE_PATTERNS = [(re.compile(p), code) for p, code in [
    (r"^Marker making is off: no value has been set yet$", "marker_making_off"),
    (r"^(?P<label>.+) is an estimate until timed \((?P<value>[^ ]+) (?P<unit>.+)\)$", "estimate"),
    (r"^Relaxation is on \((?P<value>[^ ]+) h per spread\)$", "relaxation_on"),
    (r"^(?P<fabric>.+): relaxation is on \((?P<value>[^ ]+) h per spread\)$", "relaxation"),
    (rf"^(?P<rows>Rows? [\d, ]+): the lay \((?P<lay>{_N}) yd\) is longer than the table \((?P<table>{_N}) yd\)$",
     "long_lay"),
    (r"^(?P<group>.+): the lay plan search stopped at its work limit on this large group, so the plan cuts the order but "
     r"may not use the fewest spreads; splitting the order can help$", "search_limit"),
    (r"^(?P<group>.+): the ply-height search stopped at its time limit, so the plan may not use the fewest spreads$",
     "joint_time"),
    (r"^(?P<group>.+): the ply-height search could not finish, so the quick plan stands$", "joint_failed"),
    (rf"^Hours per week \((?P<hours>{_N})\) is above the legal maximum for (?P<year>\d+) \((?P<legal>{_N})\)$",
     "week_above_legal"),
    (rf"^Row (?P<row>\d+): no exact plan fits; (?P<n>{_N}) pieces over$", "over"),
    (r"^Loaded from the seed file$", "seed"),
    (r"^Copied from another profile$", "copied"),
    (r"^Fabric type (?P<fabric>.+) added$", "fabric_added"),
    (r"^Fabric type (?P<fabric>.+) removed$", "fabric_removed"),
]]


def site_key(label: str) -> str | None:
    """The site setting a shipped label names, today's or a retired one."""
    for key, entry in SEED_SITE.items():
        if entry["label"] == label:
            return key
    return RETIRED_SITE_LABELS.get(label)


def fabric_key(label: str) -> str | None:
    return next((k for k, e in SEED_FABRIC.items() if k != "name" and e["label"] == label), None)


def to_code(text):
    """A stored note as its code and values, or the text itself when it is no shipped wording."""
    if not isinstance(text, str):
        return text
    for pattern, code in _NOTE_PATTERNS:
        match = pattern.match(text)
        if match:
            values = match.groupdict()
            if code == "estimate":
                key = site_key(values.pop("label"))
                if key is None:
                    return text
                values["name"] = key
            return {"code": code, **values}
    return text


def site_label(key: str, lang: str) -> str:
    return SITE[key][0] if lang == "es" and key in SITE else SEED_SITE.get(key, {}).get("label", key)


def fabric_label(key: str, lang: str) -> str:
    return FABRIC[key][0] if lang == "es" and key in FABRIC else SEED_FABRIC.get(key, {}).get("label", key)


def setting_label(scope: str, key: str, lang: str, taken=()) -> str:
    """A setting's label from its scope and key, in the language: "Cutting crew", or "Body: Maximum plies". `taken`
    is the fabric types' names in the same list (name())."""
    if scope.startswith("fabric:"):
        return f"{name(scope[7:], lang, taken)}: {fabric_label(key, lang)}"
    return site_label(key, lang)


def note_text(note, lang: str, taken=(), shipped=True) -> str:
    """A kept note (a code with its values, or older text) as text in the language. `taken` is the fabric types'
    names in the same list, so a shipped fabric's name never reads as a person's own (name()); with `shipped` false
    a fabric's name stays as typed (fabric_names)."""
    if isinstance(note, str):
        note = to_code(note)
        if isinstance(note, str):
            return say(note, lang)
    if not isinstance(note, dict) or note.get("code") not in (*NOTE_TEXT, *FOLD_TEXT):
        return str(note)
    values = dict(note)
    code = values.pop("code")
    if code == "estimate":
        values["label"] = site_label(values.pop("name"), lang)
        values["unit"] = unit(values.get("unit", ""), lang)
    if code in ("fold_differed", "fold_site"):
        key = values.pop("name")
        other = "kept" if code == "fold_differed" else "was"
        values.update(label=site_label(key, lang), value=_fold_value(values["value"], key, lang),
                      **{other: _fold_value(values[other], key, lang)})
    if "fabric" in values and shipped:
        values["fabric"] = name(values["fabric"], lang, taken)
    if "group" in values:
        values["group"] = group(values["group"], lang, taken, shipped=shipped)
    if "rows" in values and lang == "es":
        values["rows"] = term(values["rows"])
    return (NOTE_TEXT.get(code) or FOLD_TEXT[code])[0 if lang != "es" else 1].format(**values)


def version_note(codes, note: str, lang: str, hide=lambda c: False, taken=()) -> str:
    """A settings version's note in the language: from its codes (Dec 23 on), or from the English it kept, a part at
    a time (a part that is no shipped wording stays as written). `taken` is the profile's fabric type names."""
    if codes is None:
        codes = [_note_part(part) for part in note.split("; ")] if note else []
    shown = []
    for c in codes:
        if isinstance(c, dict) and hide(c):
            continue
        if isinstance(c, dict) and c.get("code") == "changed":
            shown.append(setting_label(c["scope"], c["name"], lang, taken))
        else:
            shown.append(note_text(c, lang, taken))
    return "; ".join(shown)


def _note_part(part: str):
    """One part of an older version's note: a setting's label (today's or a retired one) as its code."""
    coded = to_code(part)
    if coded is not part:
        return coded
    key = site_key(part)
    if key is not None:
        return {"code": "changed", "scope": "site", "name": key}
    fabric, sep, rest = part.partition(": ")
    if sep and fabric_key(rest):
        return {"code": "changed", "scope": f"fabric:{fabric}", "name": fabric_key(rest)}
    return part


def term(text: str) -> str:
    """A field, setting or unit name in Spanish; a fabric type's setting keeps the fabric's own name in front."""
    for table in (FIELDS, ABOUT, PHRASES, UNITS):
        if text in table:
            return table[text]
    if re.fullmatch(r"Rows? [\d, ]+", text):
        return ("Filas " if text.startswith("Rows") else "Fila ") + text.split(" ", 1)[1]
    fabric, sep, rest = text.partition(": ")
    if sep and rest in PHRASES:
        return f"{name(fabric, 'es')}: {PHRASES[rest]}"
    return text


def say(text: str, lang: str) -> str:
    """The text in the asked language. English, and anything unknown, unchanged."""
    if lang != "es" or not isinstance(text, str):
        return text
    if text in FIXED:
        return FIXED[text]
    if text in PHRASES or text in UNITS:
        return term(text)
    known = term(text)
    if known != text:
        return known
    for pattern, es in PATTERNS:
        match = pattern.match(text)
        if match:
            groups = {k: term(v) if k.startswith("t_") else name(v, "es") if k == "fab" else v
                      for k, v in match.groupdict().items()}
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


def _scope(scope: str, lang: str, taken=()) -> str:
    return f"fabric:{name(scope[7:], lang, taken)}" if scope.startswith("fabric:") else scope


def localize(view: dict, lang: str, profiles=()) -> dict:
    """A run's view for a person (the page and the reports): its flags and warnings written from their codes, its
    settings, changes, order name and the seed's names in the language. A fabric's name is changed only where the
    run's fabric names are shipped words (fabric_names: the untouched sample, a run saved before Dec 23), and then
    everywhere the view holds it (scopes included), so every table, flag, warning, condition and formula of one report
    names a fabric the same way; on any other order it stays as typed. `profiles` is every site profile's name, for
    the same rule on the profile's own name."""
    out = dict(view)
    out["name"] = order_name(view["name"], lang)
    # The fabrics this run names (its order's lines, and a run saved before Dec 23 its fabric types' settings too): a
    # shipped name keeps its English where the person typed another fabric with its Spanish name, so in the flags,
    # warnings, settings, changes and tables of the view one name never stands for two fabrics.
    taken = {row["scope"][7:] for row in view["settings_used"] if row["scope"].startswith("fabric:")} | \
        {line["fabric_type"] for line in view["output"].get("lines", []) if isinstance(line.get("fabric_type"), str)}
    # A fabric's name is a label as typed; only the sample's and an older run's shipped names read in the language.
    shipped = fabric_names(view)
    output = dict(view["output"])
    output["warnings"] = [note_text(w, lang, taken, shipped) for w in output.get("warnings", [])]
    output["flags"] = [note_text(f, lang, taken, shipped) for f in output.get("flags", [])]
    out["output"] = output
    sample = bool(((view.get("inputs") or {}).get("choices") or {}).get("sample"))
    if sample:
        # The sample's own name in the language; a blank one reads as the blank name does on any order.
        out["name"] = order_name(sample_word(view["name"], lang, sample), lang)
        out["inputs"] = dict(view["inputs"], **{k: sample_word(view["inputs"][k], lang, sample)
                                                for k in ("product", "description") if k in view["inputs"]})
    if lang != "es":
        return out
    out["profile"] = name(view.get("profile", ""), lang, profiles)

    def label(text: str) -> str:
        fabric, sep, rest = text.partition(": ")
        if sep and fabric in taken and NAMES.get(fabric) in taken:  # say() would rename it
            return f"{fabric}: {say(rest, lang)}"
        return say(text, lang)
    out["settings_used"] = [row | {"scope": _scope(row["scope"], lang, taken), "label": label(row["label"]),
                                   "note": say(row.get("note", ""), lang)}
                            for row in view["settings_used"]]
    out["one_run_changes"] = [c | {"scope": _scope(c["scope"], lang, taken), "label": label(c["label"]),
                                   **({"fabric": name(c["fabric"], lang, taken) if shipped else c["fabric"]}
                                      if "fabric" in c else {})}
                              for c in view["one_run_changes"]]
    out["differs_from_default"] = [d | {"label": label(d["label"])} for d in view["differs_from_default"]]
    for key in ("lines", "markers", "spreads"):
        if key in output:
            output[key] = [_named(row, lang, taken, sample, shipped) for row in output[key]]
    if "bom" in output:
        output["bom"] = dict(output["bom"], groups=[_named(g, lang, taken, sample, shipped)
                                                    for g in output["bom"].get("groups", [])])
    return out


def _named(row: dict, lang: str, taken=(), sample=False, shipped=True) -> dict:
    row = dict(row)
    if "fabric_type" in row and shipped:
        row["fabric_type"] = name(row["fabric_type"], lang, taken)
    if "group" in row:
        row["group"] = group(row["group"], lang, taken, sample, shipped)
    for key in ("item", "color", "style"):
        if key in row:
            row[key] = sample_word(row[key], lang, sample)
    if sample and isinstance(row.get("items"), list):
        row["items"] = [_named(item, lang, taken, sample, shipped) for item in row["items"]]
    return row
