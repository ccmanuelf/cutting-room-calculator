"""The calculation chain: order lines and settings in, cut plan, BOM, minutes, capacity and cost out.

Formulas are the SPEC's *Time, cost and capacity formulas*. Nothing is rounded inside the chain; rounding is for
display only. Rates and cost are computed here and removed later for roles that may not see them.
"""

from __future__ import annotations

import math
from collections import OrderedDict

from .layplan import PlanError, Segment, Spread, known_marker_spreads, plan_estimate_group
from .settings import legal_hours_per_week

INCH_PER_YD = 36.0


class InputError(ValueError):
    """A required input is missing or out of range. The message names the row and the field."""


# Limits that keep one run from holding the server for long. They are not calculation values: no real cutting order
# comes near them, and a run past one stops with a message instead of a long wait.
MAX_LINES = 200
MAX_QUANTITY = 1_000_000
MAX_SPREADS = 20_000
MAX_LAY_SHAPES = 200_000
MAX_ORDER_LAY_SHAPES = 1_000_000
TEXT_LIMIT = 120


def _number(line: dict, row: int, name: str, label: str) -> float:
    try:
        number = float(line[name])
    except (TypeError, ValueError):
        raise InputError(f"Row {row}: {label} must be a number") from None
    if not math.isfinite(number):
        raise InputError(f"Row {row}: {label} must be a number")
    return number


def _required(line: dict, row: int, name: str, label: str, positive: bool = True):
    value = line.get(name)
    if value is None or value == "":
        raise InputError(f"Row {row}: {label} is missing")
    number = _number(line, row, name, label)
    if positive and number <= 0:
        raise InputError(f"Row {row}: {label} must be above zero")
    return number


def _line_mode(line: dict, row: int) -> str:
    has_marker = line.get("pieces_per_marker") not in (None, "") or line.get("marker_length_yd") not in (None, "")
    has_ypp = line.get("yd_per_piece") not in (None, "")
    if has_marker:
        _required(line, row, "pieces_per_marker", "pieces per marker")
        _required(line, row, "marker_length_yd", "marker length")
        return "known"
    if has_ypp:
        _required(line, row, "yd_per_piece", "yards per piece")
        return "estimate"
    raise InputError(f"Row {row}: pieces per marker and marker length, or yards per piece, is missing")


def normalize_lines(lines: list[dict], fabric_types: dict[str, dict]) -> list[dict]:
    out = []
    if not lines:
        raise InputError("Add at least one order line")
    if len(lines) > MAX_LINES:
        raise InputError(f"An order has at most {MAX_LINES} lines; split it into more than one order")
    for idx, raw in enumerate(lines):
        row = idx + 1
        if not isinstance(raw, dict):
            raise InputError(f"Row {row}: the line is not readable")
        line = dict(raw)
        for name, label in (("item", "item"), ("color", "color"), ("fabric_type", "fabric type")):
            if not str(line.get(name) or "").strip():
                raise InputError(f"Row {row}: {label} is missing")
        for name, label in (("item", "item"), ("color", "color"), ("fabric_type", "fabric type"), ("size", "size")):
            if len(str(line.get(name) or "")) > TEXT_LIMIT:
                raise InputError(f"Row {row}: {label} is longer than {TEXT_LIMIT} characters")
        if line["fabric_type"] not in fabric_types:
            raise InputError(f"Row {row}: fabric type '{line['fabric_type']}' is not in the list")
        q = _required(line, row, "quantity", "quantity")
        if int(q) != q:
            raise InputError(f"Row {row}: quantity must be a whole number")
        if q > MAX_QUANTITY:
            raise InputError(f"Row {row}: quantity is more than {MAX_QUANTITY:,} pieces; split the line")
        line["quantity"] = int(q)
        line["perimeter_in"] = _required(line, row, "perimeter_in", "perimeter per piece")
        line["mode"] = _line_mode(line, row)
        if line["mode"] == "known":
            s = _number(line, row, "pieces_per_marker", "pieces per marker")
            if int(s) != s:
                raise InputError(f"Row {row}: pieces per marker must be a whole number")
            line["pieces_per_marker"] = int(s)
            line["marker_length_yd"] = _number(line, row, "marker_length_yd", "marker length")
        else:
            line["yd_per_piece"] = _number(line, row, "yd_per_piece", "yards per piece")
        for name, label, default in (("panels", "panels", 1), ("drill_holes", "drill holes", 0)):
            if line.get(name) in (None, ""):
                line[name] = default
            else:
                count = _number(line, row, name, label)
                if int(count) != count:
                    raise InputError(f"Row {row}: {label} must be a whole number")
                line[name] = int(count)
        if line["panels"] < 1 or line["drill_holes"] < 0:
            raise InputError(f"Row {row}: panels must be 1 or more and drill holes 0 or more")
        line["new_marker"] = bool(line.get("new_marker", False))
        line["allow_grouping"] = bool(line.get("allow_grouping", True))
        line["size"] = str(line.get("size") or "")
        tol = line.get("overproduction_pct")
        line["overproduction_pct"] = _number(line, row, "overproduction_pct", "overproduction tolerance") \
            if tol not in (None, "") else None
        if line["overproduction_pct"] is not None and line["overproduction_pct"] < 0:
            raise InputError(f"Row {row}: overproduction tolerance must be zero or more")
        out.append(line)
    return out


def _fabric_value(fabric: dict, site: dict, key: str, site_key: str):
    value = fabric.get(key)
    return site[site_key] if value is None else value


def build_spreads(lines: list[dict], site: dict, fabric_types: dict[str, dict], choices: dict):
    """All spreads for the order, plus warnings and errors by row."""
    groups: OrderedDict[tuple[str, str], list[int]] = OrderedDict()
    for i, line in enumerate(lines):
        groups.setdefault((line["fabric_type"], line["color"]), []).append(i)

    spreads: list[Spread] = []
    warnings: list[str] = []
    allow_over = bool(choices.get("overproduction_allowed", False))
    optimize = choices.get("optimize", "fewest_spreads")
    table = float(site["table_length_yd"])

    shapes_total = 0
    for (ftype, color), idxs in groups.items():
        fabric = fabric_types[ftype]
        p_max = int(fabric["max_plies"])
        e_yd = 2 * float(fabric["end_allowance_in"]) / INCH_PER_YD
        group = f"{ftype} · {color}"

        known = [i for i in idxs if lines[i]["mode"] == "known"]
        estimate = [i for i in idxs if lines[i]["mode"] == "estimate"]

        for i in known:
            line = lines[i]
            _, n, plies = known_marker_spreads(line["quantity"], line["pieces_per_marker"], p_max)
            if len(spreads) + n > MAX_SPREADS:
                raise InputError(f"This order needs more than {MAX_SPREADS:,} spreads; split it into more than one order")
            m = line["marker_length_yd"]
            if m + e_yd > table + 1e-9:
                warnings.append(f"Row {i + 1}: the lay ({m + e_yd:.2f} yd) is longer than the table ({table:g} yd)")
            for k in range(n):
                spreads.append(
                    Spread(group, ftype, color, plies, m, e_yd, [Segment(i, line["pieces_per_marker"], m)], True,
                           [i] if (line["new_marker"] and k == 0) else [])
                )

        def tolerance_for(rows: list[int]) -> float:
            total = 0.0
            for r in rows:
                pct = lines[r]["overproduction_pct"]
                if pct is None:
                    pct = _fabric_value(fabric, site, "overproduction_pct", "overproduction_pct")
                total += lines[r]["quantity"] * float(pct) / 100.0
            return total if allow_over else 0.0

        shared = [i for i in estimate if lines[i]["allow_grouping"]]
        alone = [[i] for i in estimate if not lines[i]["allow_grouping"]]
        for rows in ([shared] if shared else []) + alone:
            for r in rows:
                shapes = min(math.floor((table - e_yd) / lines[r]["yd_per_piece"]), lines[r]["quantity"]) * p_max
                if shapes > MAX_LAY_SHAPES:
                    raise InputError(f"Row {r + 1}: pieces this short ({lines[r]['yd_per_piece']:g} yd) give too many "
                                     "lay shapes to search; check the yards per piece, or give a known marker")
                shapes_total += max(shapes, 0)
            if shapes_total > MAX_ORDER_LAY_SHAPES:
                raise InputError("This order has too many lay shapes to search in one run; split it into more than one "
                                 "order")
            try:
                packed, _, stopped = plan_estimate_group(lines, rows, table, e_yd, p_max, allow_over,
                                                         tolerance_for(rows), optimize)
            except PlanError as err:
                raise InputError(str(err)) from err
            if stopped:
                warnings.append(f"{group}: the lay plan search stopped at its work limit on this large group, so the "
                                "plan cuts the order but may not use the fewest spreads; splitting the order can help")
            if len(spreads) + len(packed) > MAX_SPREADS:
                raise InputError(f"This order needs more than {MAX_SPREADS:,} spreads; split it into more than one order")
            for plies, segs in packed:
                new = sorted({s.line for s in segs if lines[s.line]["new_marker"]})
                spreads.append(
                    Spread(group, ftype, color, plies, sum(s.length_yd for s in segs), e_yd, segs, False, new)
                )
    # A new marker is nested once per line, on the first spread that carries it.
    nested: set[int] = set()
    for sp in spreads:
        sp.lines_new_marker = [i for i in sp.lines_new_marker if i not in nested]
        nested.update(sp.lines_new_marker)
    return spreads, warnings


def calculate(site: dict, fabric_types: dict[str, dict], raw_lines: list[dict], choices: dict) -> dict:
    lines = normalize_lines(raw_lines, fabric_types)
    horizon = int(choices.get("horizon_days") or 1)
    if not 1 <= horizon <= 5:
        raise InputError("Planning horizon must be 1 to 5 days")
    ticketing = choices.get("ticketing", "stack")
    spreads, warnings = build_spreads(lines, site, fabric_types, choices)

    a = float(site["spread_fixed_min"])
    b = float(site["spread_per_yd_min"])
    cut = float(site["cut_min_per_in"])
    drill = float(site["drill_min_per_hole"])
    per_stack = float(site["bundling_min"]) + float(site["numbering_min"]) + float(site["racking_min"])

    # Per spread
    pieces_cut = [0] * len(lines)
    sp_rows = []
    for j, sp in enumerate(spreads):
        lay = sp.lay_length_yd
        t_spread = sp.plies * (a + b * lay)
        t_cut = sum(seg.pieces_per_ply * lines[seg.line]["perimeter_in"] * cut
                    + seg.pieces_per_ply * lines[seg.line]["drill_holes"] * drill for seg in sp.segments)
        stacks = sum(seg.pieces_per_ply * lines[seg.line]["panels"] for seg in sp.segments)
        t_handle = stacks * per_stack
        cut_here = 0
        for seg in sp.segments:
            pieces_cut[seg.line] += seg.pieces_per_ply * sp.plies
            cut_here += seg.pieces_per_ply * sp.plies
        if ticketing == "piece":
            t_handle += sum(seg.pieces_per_ply * sp.plies * lines[seg.line]["panels"] for seg in sp.segments) * float(
                site["ticket_per_piece_min"])
        sp_rows.append({
            "index": j + 1,
            "group": sp.group,
            "fabric_type": sp.fabric_type,
            "color": sp.color,
            "plies": sp.plies,
            "marker_length_yd": sp.marker_length_yd,
            "lay_length_yd": lay,
            "fabric_yd": sp.plies * lay,
            "known_marker": sp.known_marker,
            "items": [{
                "row": seg.line + 1,
                "item": lines[seg.line]["item"],
                "size": lines[seg.line]["size"],
                "pieces_per_ply": seg.pieces_per_ply,
                "pieces": seg.pieces_per_ply * sp.plies,
            } for seg in sp.segments],
            "pieces": cut_here,
            "stacks": stacks,
            "minutes": {"spreading": t_spread, "cutting": t_cut, "handling": t_handle},
            "relaxation_h": float(fabric_types[sp.fabric_type].get("relaxation_h") or 0),
        })

    # Rolls per fabric type and color group; loading spread over the group's spreads by fabric yards.
    groups: OrderedDict[str, dict] = OrderedDict()
    for row in sp_rows:
        g = groups.setdefault(row["group"], {"fabric_type": row["fabric_type"], "color": row["color"], "fabric_yd": 0.0,
                                            "marker_yd": 0.0, "pieces": 0, "rows": []})
        g["fabric_yd"] += row["fabric_yd"]
        g["marker_yd"] += row["marker_length_yd"]
        g["pieces"] += row["pieces"]
        g["rows"].append(row)
    roll_min = float(site["roll_loading_min"])
    for name, g in groups.items():
        roll_len = float(fabric_types[g["fabric_type"]]["roll_length_yd"])
        g["rolls"] = math.ceil(g["fabric_yd"] / roll_len - 1e-9)
        load = g["rolls"] * roll_min
        for row in g["rows"]:
            row["minutes"]["roll_loading"] = load * (row["fabric_yd"] / g["fabric_yd"]) if g["fabric_yd"] else 0.0

    plotter_min = float(site["plotter_min_per_yd"])
    t_print = sum(sp.marker_length_yd * plotter_min for sp in spreads)
    marker_jobs = len(spreads)
    t_plot_handle = marker_jobs * float(site["plotter_handling_min"])
    nest_value = site.get("marker_making_min")
    new_markers = sum(len(sp.lines_new_marker) for sp in spreads)
    marker_making_on = nest_value not in (None, "") and float(nest_value) > 0
    t_nest = new_markers * float(nest_value) if marker_making_on else 0.0

    t_spread = sum(r["minutes"]["spreading"] for r in sp_rows)
    t_load = sum(g["rolls"] for g in groups.values()) * roll_min
    t_cut = sum(r["minutes"]["cutting"] for r in sp_rows)
    t_handle = sum(r["minutes"]["handling"] for r in sp_rows)
    t_crew = t_spread + t_load + t_cut + t_handle + t_plot_handle

    shift = float(site["shift_hours"])
    eff = float(site["efficiency_pct"]) / 100.0
    crew = float(site["crew"])
    plotters = float(site["plotters"])
    tables = float(site["tables"])
    hours_week = site.get("hours_per_week")
    plan_year = int(site["plan_year"])
    legal = legal_hours_per_week(plan_year)
    if hours_week in (None, ""):
        hours_week = legal
    hours_week = float(hours_week)
    if hours_week > legal + 1e-9:
        warnings.append(f"Hours per week ({hours_week:g}) is above the legal maximum for {plan_year} ({legal:g})")

    crew_h_day = shift * crew * eff
    plotter_h_day = shift * plotters * eff
    table_h_day = shift * tables
    relaxation_on = any(r["relaxation_h"] > 0 for r in sp_rows)
    h_table = sum(r["relaxation_h"] + (r["minutes"]["spreading"] + r["minutes"]["roll_loading"]
                                       + r["minutes"]["cutting"]) / (60 * crew) for r in sp_rows) if relaxation_on else 0.0
    days_crew = (t_crew + t_nest) / 60 / crew_h_day
    days_plotter = t_print / 60 / plotter_h_day
    days_table = h_table / table_h_day if relaxation_on else 0.0
    days = max(days_crew, days_plotter, days_table)
    bottleneck = "crew" if days == days_crew else ("plotters" if days == days_plotter else "tables")
    crew_needed = math.ceil((t_crew + t_nest) / 60 / (shift * horizon * eff) - 1e-9)
    work_days = hours_week / shift

    n = sum(pieces_cut)
    plies_total = sum(r["plies"] for r in sp_rows)
    fabric_total = sum(g["fabric_yd"] for g in groups.values())
    marker_total = sum(sp.marker_length_yd for sp in spreads)
    pieces_week = n * work_days / days if days else 0.0
    plies_week = plies_total * work_days / days if days else 0.0

    r_spread = float(site["rate_spreading"])
    r_cut = float(site["rate_cutting"])
    r_handle = float(site["rate_handling"])
    r_marker = float(site["rate_marker_making"])
    cost = {
        "spreading": t_spread / 60 * r_spread,
        "roll_loading": t_load / 60 * r_spread,
        "cutting": t_cut / 60 * r_cut,
        "handling": t_handle / 60 * r_handle,
        "plotter_handling": t_plot_handle / 60 * r_handle,
        "marker_making": t_nest / 60 * r_marker,
    }
    labor = sum(cost.values())
    marker_cost = marker_total * float(site["marker_cost_per_yd"])

    order_q = sum(line["quantity"] for line in lines)
    line_rows = []
    for i, line in enumerate(lines):
        over = pieces_cut[i] - line["quantity"]
        line_rows.append({"row": i + 1, "item": line["item"], "size": line["size"], "color": line["color"],
                          "fabric_type": line["fabric_type"], "mode": line["mode"], "quantity": line["quantity"],
                          "pieces_cut": pieces_cut[i], "over": over, "exact": over == 0})
        if over and not choices.get("overproduction_allowed") and line["mode"] == "estimate":
            warnings.append(f"Row {i + 1}: no exact plan fits; {over} pieces over")

    return {
        "order": {"lines": len(lines), "quantity": order_q, "pieces_cut": n, "over": n - order_q},
        "lines": line_rows,
        "spreads": sp_rows,
        "bom": {
            "fabric_yd": fabric_total,
            "fabric_yd_per_piece": fabric_total / n if n else 0.0,
            "marker_yd": marker_total,
            "marker_yd_per_piece": marker_total / n if n else 0.0,
            "groups": [{"group": k, "fabric_type": g["fabric_type"], "color": g["color"], "fabric_yd": g["fabric_yd"],
                        "marker_yd": g["marker_yd"], "rolls": g["rolls"], "pieces": g["pieces"]}
                       for k, g in groups.items()],
            "rolls": sum(g["rolls"] for g in groups.values()),
        },
        "minutes": {
            "spreading": t_spread, "roll_loading": t_load, "cutting": t_cut, "handling": t_handle,
            "plotter_handling": t_plot_handle, "crew": t_crew, "printing": t_print, "marker_making": t_nest,
            "crew_and_plotter": t_crew + t_print,
        },
        "counts": {"spreads": len(spreads), "plies": plies_total, "marker_jobs": marker_jobs, "stacks":
                   sum(r["stacks"] for r in sp_rows), "new_markers": new_markers, "pieces": n},
        "capacity": {
            "hours_per_week": hours_week, "plan_year": plan_year, "legal_hours_per_week": legal,
            "working_days_per_week": work_days,
            "crew_hours_per_day": crew_h_day, "plotter_hours_per_day": plotter_h_day, "table_hours_per_day": table_h_day,
            "crew_hours": (t_crew + t_nest) / 60, "plotter_hours": t_print / 60, "table_hours": h_table,
            "days_crew": days_crew, "days_plotter": days_plotter, "days_table": days_table,
            "days": days, "bottleneck": bottleneck, "relaxation_on": relaxation_on,
            "marker_making_on": marker_making_on,
            "pieces_per_week": pieces_week, "plies_per_week": plies_week,
            "pieces_per_hour": pieces_week / hours_week, "plies_per_hour": plies_week / hours_week,
            "horizon_days": horizon, "crew_needed": crew_needed,
            "share_of_day": days, "share_of_week": days / work_days, "share_of_horizon": days / horizon,
        },
        "cost": {"labor_by_activity": cost, "labor": labor, "marker": marker_cost, "total": labor + marker_cost,
                 "per_piece": (labor + marker_cost) / n if n else 0.0},
        "warnings": warnings,
    }
