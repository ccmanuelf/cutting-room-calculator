"""Figures that the reports show and the workbook recalculates.

The PDF prints each figure as text. The workbook writes the same figure as a formula on the named cells of its Inputs
sheet, so a changed input reaches every sheet: the answers, the sentences under them, the conditions, the tiles and the
full tables. Both come from one object, so the text and the formula cannot drift apart: `text` is what the PDF and the
CSV show, `excel` is the formula (without its "="), or None when nothing the figure shows depends on an input.
"""
from __future__ import annotations

import string
from dataclasses import dataclass, field

from . import mathview

EXCEL_LIMIT = 8000  # a formula's length in characters; a spreadsheet takes 8,192 at most


def _num_text(value: float, places: int | None) -> str:
    if places is None:  # a setting: up to six decimals, no trailing zeros, as the page shows it
        return mathview.show_number(float(value), 6)
    return f"{mathview.half_up(value, places):,.{places}f}"


def literal(text: str) -> str:
    return '"' + str(text).replace('"', '""') + '"'


@dataclass
class X:
    """One number: its value, the expression on named cells that gives it (None when it depends on no input), and
    the decimals it is shown with (None: up to six, as a setting)."""
    value: float
    expr: str | None = None
    places: int | None = 0
    unit: str = ""  # shown after the number, in the text and in the cell's number format

    @property
    def text(self) -> str:
        number = _num_text(self.value, self.places)
        return f"{number} {self.unit}" if self.unit else number

    def as_text_excel(self) -> str | None:
        if self.expr is None:
            return None
        number = f"ROUND({self.expr},6)&\"\"" if self.places is None else f"FIXED({self.expr},{self.places})"
        return f"{number}&{literal(' ' + self.unit)}" if self.unit else number

    def __sub__(self, other: X) -> X:
        expr = None if self.expr is None and other.expr is None else f"({self._e()})-({other._e()})"
        return X(self.value - other.value, expr, self.places)

    def _e(self) -> str:
        return self.expr if self.expr is not None else mathview.show_number(self.value)


def total(parts: list[X], places: int = 0) -> X:
    value = sum(p.value for p in parts)
    if all(p.expr is None for p in parts):
        return X(value, None, places)
    return X(value, "(" + "+".join(p._e() for p in parts) + ")", places)


@dataclass
class Pick:
    """A word chosen by a number: "1 shift" or "2 shifts"."""
    n: X
    one: object
    many: object

    @property
    def text(self) -> str:
        return text_of(self.one if self.n.value == 1 else self.many)

    def excel(self) -> str | None:
        if self.n.expr is None:
            return None
        return f"IF(({self.n.expr})=1,{excel_of(self.one)},{excel_of(self.many)})"


@dataclass
class Cond:
    """One of two texts, by a test the workbook can repeat (`test` is an expression that is true or false)."""
    test: str | None
    holds: bool
    yes: object
    no: object

    @property
    def text(self) -> str:
        return text_of(self.yes if self.holds else self.no)

    def excel(self) -> str | None:
        if self.test is None:
            return None
        return f"IF({self.test},{excel_of(self.yes)},{excel_of(self.no)})"


@dataclass
class Live:
    """A sentence with figures in it: the template's {names} are filled from `parts`."""
    template: str
    parts: dict = field(default_factory=dict)

    def __init__(self, template: str, **parts):
        self.template, self.parts = template, parts

    @property
    def text(self) -> str:
        return self.template.format(**{k: text_of(v) for k, v in self.parts.items()})

    def excel(self) -> str | None:
        if all(_static(v) for v in self.parts.values()):
            return None
        pieces = []
        for lit, name, spec, conv in string.Formatter().parse(self.template):
            if lit:
                pieces.append(literal(lit))
            if name is not None:
                assert not spec and not conv, self.template
                pieces.append(excel_of(self.parts[name]))
        return "&".join(pieces) if pieces else '""'


def _static(v) -> bool:
    if isinstance(v, X):
        return v.expr is None
    if isinstance(v, (Pick, Cond, Live)):
        return v.excel() is None
    return True


def text_of(v) -> str:
    if isinstance(v, (X, Pick, Cond, Live)):
        return v.text
    return str(v)


def excel_of(v) -> str:
    """A part as a text expression in a formula."""
    if isinstance(v, X):
        return v.as_text_excel() or literal(v.text)
    if isinstance(v, (Pick, Cond, Live)):
        return v.excel() or literal(v.text)
    return literal(v)


def formula(v) -> str | None:
    """The cell's formula, "=" included, or None when the cell is a plain value; a formula past the spreadsheet's
    length limit is written as its value."""
    if isinstance(v, X):
        body = v.expr
    elif isinstance(v, (Pick, Cond, Live)):
        body = v.excel()
    else:
        return None
    if body is None or len(body) > EXCEL_LIMIT:
        return None
    return "=" + body


def number_format(v) -> str | None:
    """A number cell's format: its places, and its unit as text after it, so the cell stays a number."""
    if not isinstance(v, X):
        return None
    base = "General" if v.places is None else ("#,##0" if v.places == 0 else "#,##0." + "0" * v.places)
    return f'{base}" {v.unit}"' if v.unit else (None if v.places is None else base)


def tidy(n: float):
    return int(n) if float(n).is_integer() else n


def plain(v):
    """What the CSV and the PDF appendix show: a number rounded half up to its places, as the page and the workbook
    round it (22.985 is 22.99, where Python's round gives 22.98), with its trailing zeros (1.00); or the text."""
    if isinstance(v, X):
        if v.places is None:
            return tidy(float(_num_text(v.value, None)))
        shown = mathview.half_up(v.value, v.places)
        return int(shown) if v.places == 0 else shown
    if isinstance(v, (Pick, Cond, Live)):
        return v.text
    return v
