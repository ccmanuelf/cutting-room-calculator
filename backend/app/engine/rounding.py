"""How a shown number is rounded: half up on its exact decimal value, as the page's Intl and a spreadsheet's ROUND do
(22.985 reads 22.99, 0.125 reads 0.13). Display only: no calculation reads these, and no stored value changes.

Python's round() and an f-string's precision round a float's binary value half to even, so 22.985 (held as
22.98499999...) reads 22.98 there; every shown number goes through this module instead
(tests/guardians/test_shown_numbers_round_half_up.py keeps it so).
"""

from __future__ import annotations

import math
from decimal import ROUND_HALF_UP, Decimal


def _exact(value: float) -> Decimal:
    """The number as a person reads it: its first 15 significant digits, the digits a float holds exactly."""
    return Decimal(f"{float(value):.15g}")


def half_up(value: float, decimals: int) -> Decimal:
    """Rounded to `decimals` places, half away from zero, so 0.125 is 0.13 and 1134 ÷ 60 ÷ 12.8 (1.4765625, held as
    1.47656249999...) is 1.476563 to six places."""
    return _exact(value).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)


def places(value: float, decimals: int) -> str:
    """Rounded half up to `decimals` places, with its zeros: 22.985 to two places reads "22.99", 4 reads "4.00"."""
    return str(half_up(value, decimals))


def significant(value: float, digits: int = 6) -> Decimal:
    """Rounded half up to `digits` significant digits (what an f-string's "g" keeps, rounded the shown way)."""
    exact = _exact(value)
    if exact == 0:
        return Decimal(0)
    return exact.quantize(Decimal(1).scaleb(exact.adjusted() - digits + 1), rounding=ROUND_HALF_UP)


def plain(value: float, digits: int = 6) -> str:
    """A number for a sentence or a settings table: at most `digits` significant digits, rounded half up, with no
    trailing zeros and no exponent (8.5, 1000000, 0.00001)."""
    if not math.isfinite(float(value)):
        return str(value)
    text = format(significant(value, digits), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text
