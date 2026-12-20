"""A small evaluator for the formulas the workbook writes, so a test can change an input and read what every sheet
then shows, as a spreadsheet would: names, + − × ÷, comparisons, & to join text, and ROUND, ROUNDUP, MAX, FIXED and
IF. It reads the workbook with openpyxl and follows each defined name to its cell."""
from __future__ import annotations

import math
import re

from app.mathview import half_up

TOKEN = re.compile(r'\s*(?:(?P<num>\d+(?:\.\d+)?)|(?P<str>"(?:[^"]|"")*")|(?P<name>[A-Za-z_][A-Za-z0-9_.]*)'
                   r'|(?P<op><>|<=|>=|[-+*/&=<>(),]))')


def _tokens(text: str) -> list[tuple[str, str]]:
    out, pos = [], 0
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m or m.end() == pos:
            if text[pos:].strip() == "":
                break
            raise ValueError(f"cannot read {text[pos:pos + 30]!r} in {text[:80]!r}")
        kind = m.lastgroup
        out.append((kind, m.group(kind)))
        pos = m.end()
    return out


def general(v: float) -> str:
    """A number joined to text, as a spreadsheet writes it in its General format."""
    if float(v).is_integer():
        return str(int(v))
    return f"{v:.15g}"


class Book:
    def __init__(self, wb):
        self.wb = wb
        self.names = {}
        for name, dn in wb.defined_names.items():
            sheet, cell = dn.attr_text.split("!")
            self.names[name] = (sheet.strip("'"), cell.replace("$", ""))
        self.cache: dict = {}

    def set(self, name: str, value: float):
        sheet, cell = self.names[name]
        self.wb[sheet][cell].value = value
        self.cache.clear()

    def name(self, name: str):
        sheet, cell = self.names[name]
        return self.cell(sheet, cell)

    def cell(self, sheet: str, coord: str):
        key = (sheet, coord)
        if key not in self.cache:
            value = self.wb[sheet][coord].value
            self.cache[key] = self.value(value)
        return self.cache[key]

    def value(self, raw):
        if isinstance(raw, str) and raw.startswith("="):
            return self.formula(raw[1:])
        return raw

    def formula(self, text: str):
        return Parser(self, text).run()


class Parser:
    def __init__(self, book: Book, text: str):
        self.book, self.text, self.toks, self.i = book, text, _tokens(text), 0

    def run(self):
        out = self.compare()
        if self.i != len(self.toks):
            raise ValueError(f"left over in {self.text[:80]!r}")
        return out

    def name(self, name: str):
        return self.book.name(name)

    # grammar: compare > join (&) > add > mul > unary > atom
    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else (None, None)

    def take(self, op=None):
        tok = self.toks[self.i]
        if op is not None and tok[1] != op:
            raise ValueError(f"expected {op}, got {tok}")
        self.i += 1
        return tok

    def compare(self):
        left = self.join()
        while self.peek()[1] in ("=", "<>", "<", ">", "<=", ">="):
            op = self.take()[1]
            right = self.join()
            left = {"=": left == right, "<>": left != right, "<": left < right, ">": left > right,
                    "<=": left <= right, ">=": left >= right}[op]
        return left

    def join(self):
        left = self.add()
        while self.peek()[1] == "&":
            self.take()
            right = self.add()
            left = self.as_text(left) + self.as_text(right)
        return left

    @staticmethod
    def as_text(v) -> str:
        if isinstance(v, bool):
            return "TRUE" if v else "FALSE"
        if isinstance(v, (int, float)):
            return general(v)
        return "" if v is None else str(v)

    def add(self):
        left = self.mul()
        while self.peek()[1] in ("+", "-"):
            op = self.take()[1]
            right = self.mul()
            left = left + right if op == "+" else left - right
        return left

    def mul(self):
        left = self.unary()
        while self.peek()[1] in ("*", "/"):
            op = self.take()[1]
            right = self.unary()
            left = left * right if op == "*" else left / right
        return left

    def unary(self):
        if self.peek()[1] == "-":
            self.take()
            return -self.unary()
        return self.atom()

    def args(self) -> list:
        self.take("(")
        out = []
        if self.peek()[1] != ")":
            out.append(self.compare())
            while self.peek()[1] == ",":
                self.take()
                out.append(self.compare())
        self.take(")")
        return out

    def atom(self):
        kind, text = self.take()
        if kind == "num":
            return float(text)
        if kind == "str":
            return text[1:-1].replace('""', '"')
        if text == "(":
            v = self.compare()
            self.take(")")
            return v
        if kind == "name":
            if self.peek()[1] == "(":
                if text == "IF":  # only the branch the test picks is worked out, as a spreadsheet does
                    self.take("(")
                    test = self.compare()
                    self.take(",")
                    yes = self.compare() if test else self.skip()
                    self.take(",")
                    no = self.compare() if not test else self.skip()
                    self.take(")")
                    return yes if test else no
                a = self.args()
                return FUNCTIONS[text](*a)
            return self.name(text)
        raise ValueError(f"unexpected {text!r}")

    def skip(self):
        depth = 0
        while True:
            _, text = self.peek()
            if text is None:
                raise ValueError("unclosed")
            if depth == 0 and text in (",", ")"):
                return None
            if text == "(":
                depth += 1
            elif text == ")":
                depth -= 1
            self.i += 1


def _fixed(v, places=2, no_commas=False):
    return f"{half_up(v, int(places)):{'' if no_commas else ','}.{int(places)}f}"


FUNCTIONS = {
    "ROUND": lambda v, d: float(half_up(v, int(d))),
    "ROUNDUP": lambda v, d: math.ceil(v * 10 ** int(d)) / 10 ** int(d) if v >= 0
    else -math.ceil(-v * 10 ** int(d)) / 10 ** int(d),
    "MAX": lambda *a: max(a),
    "FIXED": _fixed,
}


def shown(book: Book, sheet) -> dict:
    """Every cell of a sheet as the spreadsheet shows its value (a formula's result, or the value)."""
    out = {}
    for row in sheet.iter_rows():
        for c in row:
            if c.value is not None:
                out[c.coordinate] = book.cell(sheet.title, c.coordinate)
    return out
