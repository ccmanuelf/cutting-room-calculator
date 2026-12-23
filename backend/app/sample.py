"""The sample order a new person meets: a published sweatshirt case, kept as its own one line.

The source is kept privately and left off the page on purpose (settled decision 20); the page says only "Based on a
published case study from a European textile journal, and checked against other published examples." The sample
keeps its own published setting of 40 plies (Dec 19); once anything changes, the order is the person's own and the
site's settings apply.
"""

from __future__ import annotations

from fastapi import HTTPException

SAMPLE_LINES = [{
    "item": "Sweatshirt", "size": "", "color": "Heather", "fabric_type": "Body", "quantity": 1378,
    "pieces_per_marker": 8, "marker_length_yd": 8.749, "perimeter_in": 120, "drill_holes": 0, "panels": 1,
}]
SAMPLE_MAX_PLIES = 40
SAMPLE_CHOICES = {"ticketing": "stack", "optimize": "fewest_spreads", "overproduction_allowed": False,
                  "horizon_shifts": 1, "keep_styles_together": True}
# The sample's item and color in Spanish, for display only (words.localize, and the page's own cut.sample words): the
# request and the store keep the English above, so a saved sample reads the same in either language (Dec 23).
SAMPLE_WORDS = {"es": {"item": "Sudadera", "color": "Jaspeado", "name": "Orden de muestra",
                       "product": "Sudadera de cuello redondo, estilo S-100",
                       "description": "Producto inventado para la orden de muestra publicada"}}
SAMPLE_ABOUT = {"name": "Sample order", "product": "Crew-neck sweatshirt, style S-100",
                "description": "Made-up product for the published sample order"}
COMPARED = ("item", "size", "color", "fabric_type", "quantity", "pieces_per_marker", "marker_length_yd",
            "perimeter_in", "drill_holes", "panels")


def _same(given: dict, sample: dict) -> bool:
    for key in COMPARED:
        a, b = given.get(key, sample.get(key)), sample.get(key)
        if a in (None, "") and b in (None, "", 0):
            continue
        try:
            # A length typed in meters comes back in yards with floating-point noise; the sample is the same order.
            if abs(float(a) - float(b)) > 1e-6 * max(1.0, abs(float(b))):
                return False
        except (TypeError, ValueError):
            if str(a or "") != str(b or ""):
                return False
    return not any(given.get(k) not in (None, "", False, 0) for k in ("marker", "yd_per_piece", "overproduction_pct",
                                                                       "new_marker"))


def apply_sample(fabrics_by_name: dict, lines: list[dict]) -> list[dict]:
    """The sample's published 40 plies, for this run only, and only while the order is still the sample."""
    if len(lines) != len(SAMPLE_LINES) or not all(_same(a, b) for a, b in zip(lines, SAMPLE_LINES, strict=True)):
        raise HTTPException(422, "The order is no longer the sample: send it without the sample choice")
    fabric = fabrics_by_name.get(SAMPLE_LINES[0]["fabric_type"])
    if fabric is None:  # said plainly; this function adds no fabric type to the person's list
        raise HTTPException(422, f"The sample order uses the fabric type {SAMPLE_LINES[0]['fabric_type']}, which this "
                                 "site profile does not have")
    entry = fabric["max_plies"]
    change = {"scope": "sample", "fabric": fabric["name"], "name": "max_plies", "label": f"{fabric['name']}: {entry['label']}",
              "unit": entry["unit"], "from": entry["value"], "to": SAMPLE_MAX_PLIES, "cost": False}
    entry["value"] = SAMPLE_MAX_PLIES
    entry["source"] = "sample"
    return [change]


def sample_order() -> dict:
    """The sample as the request carries it, in English in every language: the page shows its item and color in its
    own words and sends these back."""
    return {"lines": [dict(line) for line in SAMPLE_LINES], "choices": dict(SAMPLE_CHOICES) | {"sample": True},
            **SAMPLE_ABOUT}
