"""Lay plans: turn order lines into spreads.

Two input modes end in the same list of spreads (SPEC, *Lay plan logic*):

- known markers: the line gives pieces per marker (s) and marker length (M); repeats = ceil(Q / s),
  spreads = ceil(repeats / P_max), plies per spread = ceil(repeats / spreads).
- estimate: the line gives yards per piece; the planner searches bites (pieces placed along one ply) and plies,
  per group of fabric type and color, never mixing groups.

Nothing is rounded here. Lengths are yards, perimeters inches.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from itertools import product

EPS = 1e-9


@dataclass
class Segment:
    """One line's share of a spread: so many pieces per ply, each piece so long."""

    line: int  # index of the order line
    pieces_per_ply: int
    length_yd: float  # length along the ply, without end allowance


@dataclass
class Spread:
    group: str
    fabric_type: str
    color: str
    plies: int
    marker_length_yd: float  # printed marker, without end allowance
    end_allowance_yd: float  # both ends together
    segments: list[Segment]
    known_marker: bool
    lines_new_marker: list[int] = field(default_factory=list)

    @property
    def lay_length_yd(self) -> float:
        return self.marker_length_yd + self.end_allowance_yd


@dataclass
class LinePlan:
    """A line's own plan in estimate mode: n_main spreads of one shape, plus an optional remainder spread."""

    line: int
    plies: int
    bites: int
    n_main: int
    rem_plies: int = 0
    rem_bites: int = 0

    @property
    def spreads(self) -> int:
        return self.n_main + (1 if self.rem_bites else 0)

    @property
    def pieces(self) -> int:
        return self.n_main * self.plies * self.bites + self.rem_plies * self.rem_bites


class PlanError(ValueError):
    """A line or group that no plan fits; the message names the row and the reason."""


def known_marker_spreads(q: int, s: int, p_max: int) -> tuple[int, int, int]:
    """Repeats, spreads and plies per spread for one known-marker line."""
    repeats = math.ceil(q / s)
    spreads = math.ceil(repeats / p_max)
    plies = math.ceil(repeats / spreads)
    return repeats, spreads, plies


def _priority_key(plies: int, length: float, optimize: str) -> tuple:
    # "fewest_spreads" fills plies first (more plies, then the shorter lay); "shortest_lay" puts the shorter lay first.
    if optimize == "shortest_lay":
        return (round(length, 9), -plies)
    return (-plies, round(length, 9))


def line_candidates(
    q: int, ypp: float, max_bites: int, p_max: int, allow_over: bool, optimize: str, ply_targets: set[int] | None = None
) -> list[LinePlan]:
    """Every plan worth trying for one estimate line, best first by the line's own ranking.

    With overproduction off, a plan cuts exactly q. With it on, a plan may cut more; whether the excess is within
    tolerance is decided where the whole group is known, because the tolerance applies to the group's total.
    """
    if max_bites < 1:
        return []
    plans: list[tuple[tuple, LinePlan]] = []
    seen: set[tuple] = set()

    def add(plan: LinePlan) -> None:
        key = (plan.plies, plan.bites, plan.n_main, plan.rem_plies, plan.rem_bites)
        if key in seen:
            return
        seen.add(key)
        over = plan.pieces - q
        rank = (plan.spreads, over, *_priority_key(plan.plies, plan.bites * ypp, optimize))
        plans.append((rank, plan))

    for bites, plies in product(range(1, max_bites + 1), range(1, p_max + 1)):
        base = bites * plies
        n, r = divmod(q, base)
        if r == 0:
            add(LinePlan(0, plies, bites, n))
            continue
        if allow_over:
            add(LinePlan(0, plies, bites, n + 1))
        if n == 0:
            continue
        # The remainder goes to a second, shorter spread, cut exactly when it can be.
        rem = _remainder_shape(r, max_bites, p_max, optimize, ypp)
        if rem:
            add(LinePlan(0, plies, bites, n, rem[0], rem[1]))
        elif allow_over:
            rp = min(r, p_max)
            add(LinePlan(0, plies, bites, n, rp, math.ceil(r / rp)))
    if not plans and not allow_over:
        return []
    plans.sort(key=lambda item: item[0])
    best = [plan for _, plan in plans]
    if ply_targets is not None:
        # Keep the line's own best few, plus its best plan on each ply count another line uses, for group packing.
        kept = best[:6]
        for target in ply_targets:
            on_target = [plan for plan in best if plan.plies == target and plan not in kept]
            kept.extend(on_target[:2])
        return kept
    return best


def _remainder_shape(r: int, max_bites: int, p_max: int, optimize: str, ypp: float) -> tuple[int, int] | None:
    options = [
        (plies, r // plies)
        for plies in range(1, p_max + 1)
        if r % plies == 0 and r // plies <= max_bites
    ]
    if not options:
        return None
    options.sort(key=lambda o: _priority_key(o[0], o[1] * ypp, optimize))
    return options[0]


def pack_segments(items: list[tuple[int, Segment]], capacity_yd: float) -> list[tuple[int, list[Segment]]]:
    """Pack segments of one ply count into shared spreads: longest first, first fit, until the table is full."""
    bins: list[tuple[int, list[Segment], float]] = []
    for plies, seg in sorted(items, key=lambda it: (-it[1].length_yd, it[1].line)):
        for i, (bplies, segs, used) in enumerate(bins):
            if bplies == plies and used + seg.length_yd <= capacity_yd + EPS:
                bins[i] = (bplies, [*segs, seg], used + seg.length_yd)
                break
        else:
            bins.append((plies, [seg], seg.length_yd))
    return [(plies, segs) for plies, segs, _ in bins]


def _segments_for(plan: LinePlan, ypp: float) -> list[tuple[int, Segment]]:
    out = [(plan.plies, Segment(plan.line, plan.bites, plan.bites * ypp)) for _ in range(plan.n_main)]
    if plan.rem_bites:
        out.append((plan.rem_plies, Segment(plan.line, plan.rem_bites, plan.rem_bites * ypp)))
    return out


# The local search below stops after this much packing work (segments placed times spreads open), so one large group
# can't hold the server for minutes. Groups of the size the tests and the spec use finish well inside it.
SEARCH_WORK_LIMIT = 100_000_000


def plan_estimate_group(
    lines: list[dict],
    indexes: list[int],
    table_yd: float,
    end_allowance_yd: float,
    p_max: int,
    allow_over: bool,
    tolerance_pieces: float,
    optimize: str,
) -> tuple[list[tuple[int, list[Segment]]], int, bool]:
    """Plan one shareable group (same fabric type and color, grouping allowed).

    Ranked over the whole group: fewest spreads, then least overproduction (within the group's tolerance), then the
    chosen priority. A local search swaps one line's plan at a time while the group's rank improves.
    Returns the packed spreads, the group's overproduction in pieces, and whether the search stopped at its work limit
    before it ran out of improvements.
    """
    capacity = table_yd - end_allowance_yd
    cands: dict[int, list[LinePlan]] = {}
    for i in indexes:
        line = lines[i]
        ypp = line["yd_per_piece"]
        max_bites = math.floor(capacity / ypp + EPS)
        if max_bites < 1:
            raise PlanError(f"Row {i + 1}: one piece ({ypp:g} yd) is longer than the table allows")
        # More bites than pieces never helps: such a plan only adds overproduction to a shape with fewer bites.
        max_bites = min(max_bites, line["quantity"])
        plans = line_candidates(line["quantity"], ypp, max_bites, p_max, allow_over, optimize, set(range(1, p_max + 1)))
        if not plans:
            raise PlanError(f"Row {i + 1}: no exact plan fits {line['quantity']} pieces")
        for plan in plans:
            plan.line = i
        cands[i] = plans

    work = {"done": 0}

    def score(choice: dict[int, LinePlan]):
        items = [seg for i, plan in choice.items() for seg in _segments_for(plan, lines[i]["yd_per_piece"])]
        packed = pack_segments(items, capacity)
        work["done"] += len(items) * len(packed)
        over = sum(plan.pieces - lines[i]["quantity"] for i, plan in choice.items())
        if over > tolerance_pieces + EPS:
            return None, packed, over
        lengths = [sum(s.length_yd for s in segs) for _, segs in packed]
        plies = [p for p, _ in packed]
        if optimize == "shortest_lay":
            tail = (round(max(lengths), 9), -min(plies))
        else:
            tail = (-min(plies), round(max(lengths), 9))
        return (len(packed), over, *tail), packed, over

    choice = {i: cands[i][0] for i in indexes}
    best, packed, over = score(choice)
    if best is None:
        # Each line's own best may be within its share but not the group's; fall back to exact plans first.
        choice = {i: next((p for p in cands[i] if p.pieces == lines[i]["quantity"]), cands[i][0]) for i in indexes}
        best, packed, over = score(choice)
        if best is None:
            raise PlanError("Rows " + ", ".join(str(i + 1) for i in indexes) + ": no plan fits within the tolerance")
    improved = True
    stopped = False
    while improved and not stopped:
        improved = False
        for i in indexes:
            for alt in cands[i]:
                if alt is choice[i]:
                    continue
                if work["done"] > SEARCH_WORK_LIMIT:
                    stopped = True
                    break
                trial = {**choice, i: alt}
                rank, tpacked, tover = score(trial)
                if rank is not None and rank < best:
                    choice, best, packed, over = trial, rank, tpacked, tover
                    improved = True
            if stopped:
                break
    return packed, over, stopped
