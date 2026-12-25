"""The calculation chain: order lines and settings in, cut plan, BOM, minutes, capacity and cost out.

Formulas are the SPEC's *Time, cost and capacity formulas*. Nothing is rounded inside the chain; rounding is for
display only. Rates and cost are computed here and removed later for roles that may not see them.
"""

from __future__ import annotations

import math
import time
from collections import OrderedDict
from dataclasses import dataclass

from .joint import TIME_CAP_S, joint_search, lower_bound_spreads, rank_of
from .layplan import PlanError, Segment, Spread, mixed_marker_spreads, plan_estimate_group
from .rounding import places, plain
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
MARKER_LIMIT = 40
MAX_HORIZON_SHIFTS = 5


@dataclass(frozen=True)
class Limits:
    """How large an order one run plans: the limits above by default. The public demo (CRC_DEMO=1) passes smaller ones
    with `demo` on, and an order past them is refused with a message that names the demo, never planned another way:
    a search that reaches the demo's work limit stops the run instead of keeping the plan it had (no figure differs
    from the app's; an order is answered the same or refused)."""
    spreads: int = MAX_SPREADS
    search_work: int | None = None  # None: layplan.SEARCH_WORK_LIMIT
    lay_shapes: int = MAX_LAY_SHAPES
    order_lay_shapes: int = MAX_ORDER_LAY_SHAPES
    demo: bool = False


def _too_many_spreads(limits: Limits) -> InputError:
    if limits.demo:
        return InputError(f"This order needs more than {limits.spreads:,} spreads, past the public demo's limit; split "
                          "it, or run the calculator on your own computer")
    return InputError(f"This order needs more than {limits.spreads:,} spreads; split it into more than one order")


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
        # In a shared marker one line's length serves them all; a line alone must give its own.
        if line.get("marker_length_yd") not in (None, "") or not str(line.get("marker") or "").strip():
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
        # The page sends only its complete lines, each with its own line number, so messages and rows name the
        # line the person sees (review finding, Dec 19). Without one, a line is numbered by its place.
        given_no = line.pop("line_no", None)
        if given_no not in (None, ""):
            if isinstance(given_no, bool) or not isinstance(given_no, int | float) or given_no != int(given_no) \
                    or not 1 <= given_no <= MAX_LINES * 10:
                raise InputError(f"Row {row}: the line number is not readable")
            row = int(given_no)
            if any(o["no"] == row for o in out):
                raise InputError(f"Row {row}: two lines have the same line number")
        line["no"] = row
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
        line["marker"] = str(line.get("marker") or "").strip()
        if len(line["marker"]) > MARKER_LIMIT:
            raise InputError(f"Row {row}: marker is longer than {MARKER_LIMIT} characters")
        if line["mode"] == "known":
            s = _number(line, row, "pieces_per_marker", "pieces per marker")
            if int(s) != s:
                raise InputError(f"Row {row}: pieces per marker must be a whole number")
            line["pieces_per_marker"] = int(s)
            given = line.get("marker_length_yd")
            line["marker_length_yd"] = None if given in (None, "") else _number(line, row, "marker_length_yd",
                                                                                 "marker length")
        else:
            if line["marker"]:
                raise InputError(f"Row {row}: a shared marker takes pieces per marker and marker length, not yards "
                                 "per piece")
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
    _resolve_shared_markers(out)
    return out


def marker_key(line: dict, index: int) -> tuple:
    """Lines of one fabric type and color that name the same marker share it; any other known line has its own."""
    if line["marker"]:
        return (line["fabric_type"], line["color"], line["marker"].casefold())
    return (line["fabric_type"], line["color"], f"#row{index}")


def _resolve_shared_markers(lines: list[dict]) -> None:
    """A shared marker has one length: every line in it gives that length or leaves it blank, and one line gives it."""
    shared: OrderedDict[tuple, list[int]] = OrderedDict()
    for i, line in enumerate(lines):
        if line["mode"] == "known":
            shared.setdefault(marker_key(line, i), []).append(i)
    for rows in shared.values():
        given = {lines[i]["marker_length_yd"] for i in rows if lines[i]["marker_length_yd"] is not None}
        names = ", ".join(str(lines[i]["no"]) for i in rows)
        if not given:
            raise InputError(f"Row {lines[rows[0]]['no']}: marker length is missing")
        if len(given) > 1:
            raise InputError(f"Rows {names} share marker {lines[rows[0]]['marker']} but give different marker lengths")
        length = given.pop()
        if length <= 0:
            raise InputError(f"Row {lines[rows[0]]['no']}: marker length must be above zero")
        for i in rows:
            lines[i]["marker_length_yd"] = length


def _fabric_value(fabric: dict, site: dict, key: str, site_key: str):
    value = fabric.get(key)
    return site[site_key] if value is None else value


def build_spreads(lines: list[dict], site: dict, fabric_types: dict[str, dict], choices: dict,
                  limits: Limits = Limits(), search: bool = True, report: dict | None = None,
                  should_stop=None):
    """All spreads for the order, plus warnings and errors by row.

    With `search` on (and not on the public demo, the owner's pick of Dec 25), each estimate group's quick plan is then
    handed to the joint ply-height search (joint.py), whose plan replaces it only when it ranks better. `report`, when
    given, gets what the search did: see `plan_search` in calculate's result. The order's groups share one time cap,
    the owner's 30 s (Dec 19); `should_stop` says a newer edit replaced this search (the live answer only)."""
    deadline = time.monotonic() + TIME_CAP_S
    groups: OrderedDict[tuple[str, str], list[int]] = OrderedDict()
    for i, line in enumerate(lines):
        groups.setdefault((line["fabric_type"], line["color"]), []).append(i)

    spreads: list[Spread] = []
    warnings: list[str] = []
    allow_over = bool(choices.get("overproduction_allowed", False))
    optimize = choices.get("optimize", "fewest_spreads")
    keep_styles = bool(choices.get("keep_styles_together", True))
    table = float(site["table_length_yd"])
    floor = int(site.get("ply_floor") or 0)

    shapes_total = 0
    for (ftype, color), idxs in groups.items():
        fabric = fabric_types[ftype]
        p_max = int(fabric["max_plies"])
        e_yd = 2 * float(fabric["end_allowance_in"]) / INCH_PER_YD
        group = f"{ftype} · {color}"

        known = [i for i in idxs if lines[i]["mode"] == "known"]
        estimate = [i for i in idxs if lines[i]["mode"] == "estimate"]

        markers: OrderedDict[tuple, list[int]] = OrderedDict()
        for i in known:
            markers.setdefault(marker_key(lines[i], i), []).append(i)
        splice_on = bool(fabric.get("splice_allowance"))
        roll_len = float(fabric["roll_length_yd"])
        for rows in markers.values():
            m = lines[rows[0]]["marker_length_yd"]
            sets = [lines[i]["pieces_per_marker"] for i in rows]
            quantities = [lines[i]["quantity"] for i in rows]
            splice = None
            if splice_on:
                # The owner's workbook: one marker copy is lost at each roll join, so the plan adds that many sets.
                # rolls = round up of ((repeats before the allowance × lay length) ÷ roll length); joins = rolls − 1.
                # The lay length (marker plus end allowance) is the fabric the BOM counts rolls on, so the two agree
                # (review finding, Dec 19; the workbook's end allowance was 0, where the two lengths are the same).
                _, before, _, _ = mixed_marker_spreads(quantities, sets, p_max)
                rolls = math.ceil(before * (m + e_yd) / roll_len - 1e-9)
                joins = max(0, rolls - 1)
                splice = {"repeats_before": before, "rolls": rolls, "joins": joins}
                for i, s_ in zip(rows, sets, strict=True):
                    lines[i]["splice_pieces"] = joins * s_
                quantities = [q + joins * s_ for q, s_ in zip(quantities, sets, strict=True)]
            each, repeats, n, plies = mixed_marker_spreads(quantities, sets, p_max)
            if len(spreads) + n > limits.spreads:
                raise _too_many_spreads(limits)
            if m + e_yd > table + 1e-9:
                who = f"Row {lines[rows[0]]['no']}" if len(rows) == 1 else \
                    "Rows " + ", ".join(str(lines[i]["no"]) for i in rows)
                warnings.append(f"{who}: the lay ({places(m + e_yd, 2)} yd) is longer than the table ({plain(table)} yd)")
            new_rows = [i for i in rows if lines[i]["new_marker"]]
            plan = {"rows": rows, "sets": sets, "planned": quantities, "repeats_each": each, "repeats": repeats,
                    "spreads": n, "plies": plies, "splice": splice}
            segments = [Segment(i, s_, m) for i, s_ in zip(rows, sets, strict=True)]
            for k in range(n):
                spreads.append(Spread(group, ftype, color, plies, m, e_yd, segments, True,
                                      new_rows[:1] if k == 0 else [], plan))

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
                if shapes > limits.lay_shapes and limits.demo:
                    raise InputError(f"Row {lines[r]['no']}: pieces this short ({plain(lines[r]['yd_per_piece'])} yd) "
                                     "give more lay shapes than the public demo searches; give a known marker, or run "
                                     "the calculator on your own computer")
                if shapes > limits.lay_shapes:
                    raise InputError(f"Row {lines[r]['no']}: pieces this short ({plain(lines[r]['yd_per_piece'])} yd) give too many "
                                     "lay shapes to search; check the yards per piece, or give a known marker")
                shapes_total += max(shapes, 0)
            if shapes_total > limits.order_lay_shapes and limits.demo:
                raise InputError("This order has more lay shapes than the public demo searches in one run; split it, "
                                 "or run the calculator on your own computer")
            if shapes_total > limits.order_lay_shapes:
                raise InputError("This order has too many lay shapes to search in one run; split it into more than one "
                                 "order")
            try:
                packed, over, stopped = plan_estimate_group(lines, rows, table, e_yd, p_max, allow_over,
                                                         tolerance_for(rows), optimize, floor, keep_styles,
                                                         limits.search_work)
            except PlanError as err:
                raise InputError(str(err)) from err
            if stopped and limits.demo:
                raise InputError(f"{group}: the lay plan search is larger than the public demo allows; split the "
                                 "order, or run the calculator on your own computer")
            if stopped:
                warnings.append(f"{group}: the lay plan search stopped at its work limit on this large group, so the "
                                "plan cuts the order but may not use the fewest spreads; splitting the order can help")
            # A quick plan with the fewest spreads the fabric allows, nothing over and no spread under the floor is
            # already the best the search could find, so the search is skipped.
            quick_rank = rank_of(packed, over, floor)
            searchable = quick_rank > (lower_bound_spreads(lines, rows, table - e_yd, p_max), 0, 0)
            if report is not None and searchable:
                report["can_improve"] = True
            if search and searchable and not limits.demo:
                try:
                    found = joint_search(lines, rows, table, e_yd, p_max, allow_over, tolerance_for(rows), floor,
                                         keep_styles, packed, optimize, deadline, should_stop)
                except Exception:  # the quick plan stands whatever the search met (review, Dec 25)
                    found = None
                    warnings.append(f"{group}: the ply-height search could not finish, so the quick plan stands")
                better = (found is not None and found.packed is not None
                          and rank_of(found.packed, found.over, floor) < quick_rank)
                if report is not None:
                    report["groups"].append({"group": group, "quick_spreads": len(packed),
                                             "spreads": len(found.packed) if better else len(packed),
                                             "quick_over": int(over), "over": found.over if better else int(over),
                                             "improved": better, "stopped": bool(found and found.stopped)})
                if found is not None and found.stopped == "time":
                    warnings.append(f"{group}: the ply-height search stopped at its time limit, so the plan may not use "
                                    "the fewest spreads")
                if better:
                    packed = found.packed
            if len(spreads) + len(packed) > limits.spreads:
                raise _too_many_spreads(limits)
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


def group_totals(lines: list[dict], pieces_cut: list[int], group: dict, site: dict, fabric: dict) -> dict:
    """A fabric and color group's order, cut, extra pieces and the tolerance they are judged against."""
    index = {line["no"]: i for i, line in enumerate(lines)}
    rows = sorted({index[item["row"]] for r in group["rows"] for item in r["items"]})
    ordered = sum(lines[i]["quantity"] for i in rows)
    splice = sum(int(lines[i].get("splice_pieces", 0)) for i in rows)
    tolerance = 0.0
    for i in rows:
        pct = lines[i]["overproduction_pct"]
        if pct is None:
            pct = _fabric_value(fabric, site, "overproduction_pct", "overproduction_pct")
        tolerance += lines[i]["quantity"] * float(pct) / 100.0
    cut = sum(pieces_cut[i] for i in rows)
    return {"ordered": ordered, "splice_pieces": splice, "over": cut - ordered,
            "over_past_splice": cut - ordered - splice, "tolerance_pieces": tolerance}


def marker_list(spreads: list[Spread], sp_rows: list[dict], lines: list[dict]) -> list[dict]:
    """The marker request list: identical spreads (same group, plies, marker and sets) are one marker with copies.

    Columns follow the floor's own list: style, size, sets, copies, color and plies (Dec 19); the marker's number,
    fabric type and length head each marker so the nesting people know what to draw."""
    out: list[dict] = []
    index: dict[tuple, dict] = {}
    for sp, row in zip(spreads, sp_rows, strict=True):
        key = (sp.group, sp.plies, round(sp.marker_length_yd, 9), tuple((s.line, s.pieces_per_ply) for s in sp.segments))
        marker = index.get(key)
        if marker is None:
            marker = {
                "number": len(out) + 1, "group": sp.group, "fabric_type": sp.fabric_type, "color": sp.color,
                "known": sp.known_marker, "plies": sp.plies, "copies": 0,
                "marker_length_yd": sp.marker_length_yd, "lay_length_yd": sp.lay_length_yd,
                "end_allowance_yd": sp.end_allowance_yd,
                "items": [{"row": lines[s.line]["no"], "style": lines[s.line]["item"], "size": lines[s.line]["size"],
                           "sets": s.pieces_per_ply, "perimeter_in": lines[s.line]["perimeter_in"],
                           "drill_holes": lines[s.line]["drill_holes"], "panels": lines[s.line]["panels"]}
                          for s in sp.segments],
                "plan": sp.plan, "spread_indexes": [],
            }
            index[key] = marker
            out.append(marker)
        marker["copies"] += 1
        marker["spread_indexes"].append(row["index"])
        row["marker"] = marker["number"]
    for marker in out:
        marker["plies_in_all"] = marker["plies"] * marker["copies"]
        marker["pieces"] = sum(i["sets"] for i in marker["items"]) * marker["plies_in_all"]
        marker["fabric_yd"] = marker["plies_in_all"] * marker["lay_length_yd"]
        for item in marker["items"]:
            item["pieces"] = item["sets"] * marker["plies_in_all"]
    return out


def planning_horizon(choices: dict) -> int:
    """The planning horizon in shifts, 1 to 5. Saved runs from before the rename name it horizon_days."""
    raw = choices.get("horizon_shifts", choices.get("horizon_days", 1))
    if isinstance(raw, bool):
        raise InputError("Planning horizon must be a whole number of shifts, 1 to 5")
    try:
        value = float(raw)
    except (TypeError, ValueError):
        raise InputError("Planning horizon must be a whole number of shifts, 1 to 5") from None
    if not math.isfinite(value) or value != int(value) or not 1 <= value <= MAX_HORIZON_SHIFTS:
        raise InputError("Planning horizon must be a whole number of shifts, 1 to 5")
    return int(value)


def calculate(site: dict, fabric_types: dict[str, dict], raw_lines: list[dict], choices: dict,
              limits: Limits = Limits(), search: bool = True, should_stop=None) -> dict:
    """`search` off gives the quick plan only (the page's first answer while the joint search runs); `should_stop`
    stops a search a newer edit replaced."""
    lines = normalize_lines(raw_lines, fabric_types)
    horizon = planning_horizon(choices)
    ticketing = choices.get("ticketing", "stack")
    report = {"can_improve": False, "groups": []}
    spreads, warnings = build_spreads(lines, site, fabric_types, choices, limits, search, report, should_stop)
    if limits.demo:
        state = "demo"
    else:
        state = "done" if search else "quick"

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
                "row": lines[seg.line]["no"],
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
    # The cutting crew spreads, loads rolls and cuts; the support crew bundles, numbers, racks and tickets the stacks,
    # handles the plotter and makes new markers (the owner, Dec 20 and 22). With no support crew (0) the cutting crew
    # carries all of it, as before the split.
    support = float(site.get("support_crew") or 0)
    t_cutters = t_spread + t_load + t_cut
    t_support = t_handle + t_plot_handle
    if support > 0:
        t_crew_work, t_support_work = t_cutters, t_support + t_nest
    else:
        t_crew_work, t_support_work = t_crew + t_nest, 0.0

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
        warnings.append(f"Hours per week ({plain(hours_week)}) is above the legal maximum for {plan_year} ({plain(legal)})")

    crew_h_day = shift * crew * eff
    support_h_day = shift * support * eff
    plotter_h_day = shift * plotters * eff
    table_h_day = shift * tables
    relaxation_on = any(r["relaxation_h"] > 0 for r in sp_rows)
    h_table = sum(r["relaxation_h"] + (r["minutes"]["spreading"] + r["minutes"]["roll_loading"]
                                       + r["minutes"]["cutting"]) / (60 * crew) for r in sp_rows) if relaxation_on else 0.0
    # A day here is one shift of the site's shift hours. The crew is fixed (the owner's rule, Dec 19): a big order
    # takes longer hours, never more people, so the answer is the cutting hours and how far past the horizon they go.
    shifts_crew = t_crew_work / 60 / crew_h_day
    shifts_support = t_support_work / 60 / support_h_day if support > 0 else 0.0
    shifts_plotter = t_print / 60 / plotter_h_day
    shifts_table = h_table / table_h_day if relaxation_on else 0.0
    shifts = max(shifts_crew, shifts_support, shifts_plotter, shifts_table)
    bottleneck = "crew" if shifts == shifts_crew else "support" if shifts == shifts_support else \
        ("plotters" if shifts == shifts_plotter else "tables")
    cutting_hours = shifts * shift
    past_horizon = cutting_hours - horizon * shift
    past_horizon = past_horizon if past_horizon > 1e-9 else 0.0  # an order that just fits is not past the horizon
    extra_shifts = math.ceil(past_horizon / shift - 1e-9) if past_horizon > 0 else 0
    work_shifts = hours_week / shift

    n = sum(pieces_cut)
    plies_total = sum(r["plies"] for r in sp_rows)
    fabric_total = sum(g["fabric_yd"] for g in groups.values())
    marker_total = sum(sp.marker_length_yd for sp in spreads)
    pieces_week = n * work_shifts / shifts if shifts else 0.0
    plies_week = plies_total * work_shifts / shifts if shifts else 0.0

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
        splice = int(line.get("splice_pieces", 0))
        over = pieces_cut[i] - line["quantity"]
        line_rows.append({"row": line["no"], "item": line["item"], "size": line["size"], "color": line["color"],
                          "fabric_type": line["fabric_type"], "mode": line["mode"], "marker": line["marker"],
                          "quantity": line["quantity"], "perimeter_in": line["perimeter_in"],
                          "drill_holes": line["drill_holes"], "panels": line["panels"],
                          "pieces_per_marker": line.get("pieces_per_marker"),
                          "marker_length_yd": line.get("marker_length_yd"), "yd_per_piece": line.get("yd_per_piece"),
                          "splice_pieces": splice, "pieces_cut": pieces_cut[i],
                          "over": over, "over_past_splice": over - splice, "exact": over == 0})
        if over and not choices.get("overproduction_allowed") and line["mode"] == "estimate":
            warnings.append(f"Row {line['no']}: no exact plan fits; {over} pieces over")

    return {
        "order": {"lines": len(lines), "quantity": order_q, "pieces_cut": n, "over": n - order_q},
        "lines": line_rows,
        "spreads": sp_rows,
        "markers": marker_list(spreads, sp_rows, lines),
        "bom": {
            "fabric_yd": fabric_total,
            "fabric_yd_per_piece": fabric_total / n if n else 0.0,
            "marker_yd": marker_total,
            "marker_yd_per_piece": marker_total / n if n else 0.0,
            "groups": [{"group": k, "fabric_type": g["fabric_type"], "color": g["color"], "fabric_yd": g["fabric_yd"],
                        "marker_yd": g["marker_yd"], "rolls": g["rolls"], "pieces": g["pieces"],
                        "roll_length_yd": float(fabric_types[g["fabric_type"]]["roll_length_yd"]),
                        **group_totals(lines, pieces_cut, g, site, fabric_types[g["fabric_type"]])}
                       for k, g in groups.items()],
            "rolls": sum(g["rolls"] for g in groups.values()),
        },
        "minutes": {
            "spreading": t_spread, "roll_loading": t_load, "cutting": t_cut, "handling": t_handle,
            "plotter_handling": t_plot_handle, "crew": t_crew, "printing": t_print, "marker_making": t_nest,
            "cutting_crew": t_crew_work, "support_crew": t_support_work,
            "crew_and_plotter": t_crew + t_print,
        },
        "counts": {"spreads": len(spreads), "plies": plies_total, "marker_jobs": marker_jobs, "stacks":
                   sum(r["stacks"] for r in sp_rows), "new_markers": new_markers, "pieces": n},
        "capacity": {
            "hours_per_week": hours_week, "plan_year": plan_year, "legal_hours_per_week": legal,
            "shift_hours": shift, "shifts_per_week": work_shifts, "crew": crew, "support_crew": support,
            "plotters": plotters, "tables": tables,
            "crew_hours_per_shift": crew_h_day, "support_hours_per_shift": support_h_day,
            "plotter_hours_per_shift": plotter_h_day, "table_hours_per_shift": table_h_day,
            "crew_hours": t_crew_work / 60, "support_hours": t_support_work / 60, "plotter_hours": t_print / 60,
            # The crews' hours of work on the order, both crews together: the page's tile and the reports' people
            # answer both read this one figure (Dec 22).
            "work_hours": (t_crew_work + t_support_work) / 60,
            "table_hours": h_table,
            "shifts_crew": shifts_crew, "shifts_support": shifts_support, "shifts_plotter": shifts_plotter,
            "shifts_table": shifts_table,
            "shifts": shifts, "cutting_hours": cutting_hours, "bottleneck": bottleneck,
            "relaxation_on": relaxation_on, "marker_making_on": marker_making_on,
            "pieces_per_week": pieces_week, "plies_per_week": plies_week,
            "pieces_per_hour": pieces_week / hours_week, "plies_per_hour": plies_week / hours_week,
            "horizon_shifts": horizon, "horizon_hours": horizon * shift, "past_horizon_hours": past_horizon,
            "extra_shifts": extra_shifts, "share_of_horizon": shifts / horizon,
        },
        "cost": {"labor_by_activity": cost, "labor": labor, "marker": marker_cost, "total": labor + marker_cost,
                 "per_piece": (labor + marker_cost) / n if n else 0.0},
        "warnings": warnings,
        # What the joint ply-height search did: "done" (it ran on every estimate group it could improve), "quick" (the
        # quick plan only, while the page waits for the search), or "demo" (the public demo plans quick only, Dec 25).
        # can_improve says an estimate group's quick plan is not already the fewest spreads with nothing over.
        "plan_search": {"state": state, "can_improve": report["can_improve"], "groups": report["groups"]},
    }
