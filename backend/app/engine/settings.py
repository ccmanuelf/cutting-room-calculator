"""Settings: the legal weekly hours and the seed file of placeholder defaults."""

from __future__ import annotations

import json
from pathlib import Path

SEED_FILE = Path(__file__).resolve().parents[2] / "seed" / "settings.json"

# Ley Federal del Trabajo, art. 59, second transitory of the 2026 reform: the weekly maximum from 1 January.
# https://www.diputados.gob.mx/LeyesBiblio/ref/lft/LFT_ref52_01may26.pdf (retrieved 2026-12-16)
LEGAL_HOURS = {2027: 46.0, 2028: 44.0, 2029: 42.0}
LEGAL_HOURS_FROM_2030 = 40.0
LEGAL_HOURS_BEFORE_2027 = 48.0


def legal_hours_per_week(plan_year: int) -> float:
    if plan_year >= 2030:
        return LEGAL_HOURS_FROM_2030
    if plan_year < 2027:
        return LEGAL_HOURS_BEFORE_2027
    return LEGAL_HOURS[plan_year]


def load_seed(path: Path = SEED_FILE) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def values(entries: dict) -> dict:
    """The plain values of a settings block whose entries carry value, unit, source and note."""
    return {name: entry["value"] for name, entry in entries.items()}
