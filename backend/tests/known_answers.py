"""Shared inputs for the public known-answer checks (SPEC, *Known-answer checks*)."""

import copy

from app.engine.settings import cutting_values, load_seed, values


# Fabric names the checks type on their lines. A fabric selects no value (Dec 23): the app gives every fabric an order
# names the site's one set of cutting values, as here.
FABRIC_NAMES = ("Body", "Main", "Lining")


def site_and_fabrics(profile: str = "Site A", **overrides):
    seed = load_seed()
    prof = next(p for p in seed["site_profiles"] if p["name"] == profile)
    site = values(prof["settings"])
    fabrics = {name: cutting_values(site) for name in FABRIC_NAMES}
    site.update(overrides)
    return site, fabrics


# The SPEC's made-up worked example: 4,800 pieces, 60 per marker, 8.00 yd marker, 40 plies maximum, 72 in perimeter.
WORKED_LINE = {"item": "Product 1", "size": "M", "color": "Navy", "fabric_type": "Worked", "quantity": 4800,
               "pieces_per_marker": 60, "marker_length_yd": 8.0, "perimeter_in": 72}


def worked_example(**site_overrides):
    site, fabrics = site_and_fabrics(**site_overrides)
    fabrics["Worked"] = copy.deepcopy(fabrics["Body"]) | {"max_plies": 40}
    return site, fabrics, [dict(WORKED_LINE)]
