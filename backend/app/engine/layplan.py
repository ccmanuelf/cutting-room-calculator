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

from .rounding import plain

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
    plan: dict | None = None  # a known marker's own numbers: rows, sets, repeats, spreads, plies, splice allowance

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


def _plan_key(plan: LinePlan) -> tuple:
    return (plan.plies, plan.bites, plan.n_main, plan.rem_plies, plan.rem_bites)


def known_marker_spreads(q: int, s: int, p_max: int) -> tuple[int, int, int]:
    """Repeats, spreads and plies per spread for one known-marker line."""
    repeats = math.ceil(q / s)
    spreads = math.ceil(repeats / p_max)
    plies = math.ceil(repeats / spreads)
    return repeats, spreads, plies


def mixed_marker_spreads(quantities: list[int], sets: list[int], p_max: int) -> tuple[list[int], int, int, int]:
    """One known marker that carries several lines (a mixed marker): each line has its own sets in the marker.

    Every ply cuts each line's sets, so the marker repeats as often as its most demanding line needs:
    repeats = larger of (round up of (quantity ÷ sets)) over its lines; then spreads and plies as for one line.
    Lines whose quantity is not an exact multiple of their sets come out over, as on the floor.
    """
    each = [math.ceil(q / s) for q, s in zip(quantities, sets, strict=True)]
    repeats = max(each)
    spreads = math.ceil(repeats / p_max)
    plies = math.ceil(repeats / spreads)
    return each, repeats, spreads, plies


def _priority_key(plies: int, length: float, optimize: str, floor: int = 0) -> tuple:
    # A ply height below the preferred floor ranks after any that reaches it; a small order that can't reach it still
    # plans (a preference, not a rule). Then "fewest_spreads" fills plies first (more plies, then the shorter lay);
    # "shortest_lay" puts the shorter lay first.
    below = 1 if plies < floor else 0
    if optimize == "shortest_lay":
        return (below, round(length, 9), -plies)
    return (below, -plies, round(length, 9))


def line_candidates(
    q: int, ypp: float, max_bites: int, p_max: int, allow_over: bool, optimize: str, ply_targets: set[int] | None = None,
    floor: int = 0,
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
        rank = (plan.spreads, over, *_priority_key(plan.plies, plan.bites * ypp, optimize, floor))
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
        rem = _remainder_shape(r, max_bites, p_max, optimize, ypp, floor)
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


def _remainder_shape(r: int, max_bites: int, p_max: int, optimize: str, ypp: float, floor: int = 0) -> tuple[int, int] | None:
    options = [
        (plies, r // plies)
        for plies in range(1, p_max + 1)
        if r % plies == 0 and r // plies <= max_bites
    ]
    if not options:
        return None
    options.sort(key=lambda o: _priority_key(o[0], o[1] * ypp, optimize, floor))
    return options[0]


def pack_segments(items: list[tuple[int, Segment]], capacity_yd: float, style_of=None) -> list[tuple[int, list[Segment]]]:
    """Pack segments of one ply count into shared spreads: longest first, first fit, until the table is full.

    With `style_of` (a segment's style, when the order keeps a style family together), a spread takes segments of one
    style only."""
    bins: list[tuple[int, list[Segment], float]] = []
    for plies, seg in sorted(items, key=lambda it: (-it[1].length_yd, it[1].line)):
        for i, (bplies, segs, used) in enumerate(bins):
            same_style = style_of is None or style_of(segs[0]) == style_of(seg)
            if bplies == plies and same_style and used + seg.length_yd <= capacity_yd + EPS:
                bins[i] = (bplies, [*segs, seg], used + seg.length_yd)
                break
        else:
            bins.append((plies, [seg], seg.length_yd))
    return [(plies, _merged(segs)) for plies, segs, _ in bins]


def _merged(segs: list[Segment]) -> list[Segment]:
    """One segment per line in a spread: two pieces of one line packed side by side are one wider bite run, so every
    row of the result, the marker list and the math names a line once (review finding, Dec 19)."""
    by_line: dict[int, Segment] = {}
    for seg in segs:
        old = by_line.get(seg.line)
        by_line[seg.line] = seg if old is None else Segment(seg.line, old.pieces_per_ply + seg.pieces_per_ply,
                                                              old.length_yd + seg.length_yd)
    return list(by_line.values())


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
    floor: int = 0,
    keep_styles: bool = False,
    work_limit: int | None = None,
) -> tuple[list[tuple[int, list[Segment]]], int, bool]:
    """Plan one shareable group (same fabric type and color, grouping allowed).

    Ranked over the whole group: fewest spreads, then least overproduction (within the group's tolerance), then the
    chosen tie-break, with the preferred ply floor ranked just before the tie-break. A local search swaps one line's plan
    at a time while the group's rank improves, from more than one starting plan. With `keep_styles`, a spread carries
    one style (item) only. `work_limit` replaces SEARCH_WORK_LIMIT for this search (the public demo's smaller one).
    Returns the packed spreads, the group's overproduction in pieces, and whether the search stopped at its work limit
    before it ran out of improvements.
    """
    capacity = table_yd - end_allowance_yd
    other = "fewest_spreads" if optimize == "shortest_lay" else "shortest_lay"
    cands: dict[int, list[LinePlan]] = {}
    starts: dict[str, dict[int, LinePlan]] = {optimize: {}, other: {}}
    for i in indexes:
        line = lines[i]
        ypp = line["yd_per_piece"]
        max_bites = math.floor(capacity / ypp + EPS)
        if max_bites < 1:
            raise PlanError(f"Row {line.get('no', i + 1)}: one piece ({plain(ypp)} yd) is longer than the table allows")
        # More bites than pieces never helps: such a plan only adds overproduction to a shape with fewer bites.
        max_bites = min(max_bites, line["quantity"])
        targets = set(range(1, p_max + 1))
        own = line_candidates(line["quantity"], ypp, max_bites, p_max, allow_over, optimize, targets, floor)
        if not own:
            raise PlanError(f"Row {line.get('no', i + 1)}: no exact plan fits {line['quantity']} pieces")
        # Both choices search the same plans: the other choice's own best few are added, so the choice only breaks
        # ties and never limits which plans are tried.
        seen = {_plan_key(plan) for plan in own}
        plans = list(own)
        alt = line_candidates(line["quantity"], ypp, max_bites, p_max, allow_over, other, targets, floor)
        for plan in alt:
            if _plan_key(plan) not in seen:
                seen.add(_plan_key(plan))
                plans.append(plan)
        for plan in plans:
            plan.line = i
        cands[i] = plans
        starts[optimize][i] = own[0]
        starts[other][i] = next(plan for plan in plans if _plan_key(plan) == _plan_key(alt[0]))

    work = {"done": 0}
    limit = SEARCH_WORK_LIMIT if work_limit is None else work_limit
    style_of = (lambda seg: lines[seg.line]["item"]) if keep_styles else None

    def score(choice: dict[int, LinePlan], rank_by: str):
        items = [seg for i, plan in choice.items() for seg in _segments_for(plan, lines[i]["yd_per_piece"])]
        packed = pack_segments(items, capacity, style_of)
        work["done"] += len(items) * len(packed)
        over = sum(plan.pieces - lines[i]["quantity"] for i, plan in choice.items())
        if over > tolerance_pieces + EPS:
            return None, packed, over
        lengths = [sum(s.length_yd for s in segs) for _, segs in packed]
        plies = [p for p, _ in packed]
        below = sum(1 for p in plies if p < floor)
        if rank_by == "shortest_lay":
            tail = (round(max(lengths), 9), -min(plies))
        else:
            tail = (-min(plies), round(max(lengths), 9))
        return (len(packed), over, below, *tail), packed, over

    def climb(choice: dict[int, LinePlan], rank_by: str):
        """Swap one line's plan at a time while the group's rank improves; returns the plan it settles on."""
        best, packed, over = score(choice, rank_by)
        if best is None:
            # Each line's own best may be within its share but not the group's; fall back to exact plans first.
            choice = {i: next((p for p in cands[i] if p.pieces == lines[i]["quantity"]), choice[i]) for i in indexes}
            best, packed, over = score(choice, rank_by)
            if best is None:
                return None
        improved = True
        while improved:
            improved = False
            for i in indexes:
                for alt in cands[i]:
                    if alt is choice[i]:
                        continue
                    if work["done"] > limit:
                        return choice, best, packed, over, True
                    trial = {**choice, i: alt}
                    rank, tpacked, tover = score(trial, rank_by)
                    if rank is not None and rank < best:
                        choice, best, packed, over = trial, rank, tpacked, tover
                        improved = True
        return choice, best, packed, over, False

    # One climb can settle on a plan that its own ranking puts below another (a local best), so the search climbs
    # from both choices' starting plans, and from where the other choice's climb settles, and keeps the best plan by
    # this run's ranking: fewest spreads, then least overproduction, then the chosen tie-break.
    results = []
    stopped = False
    for start, path in ((starts[optimize], (optimize,)), (starts[other], (optimize,)), (starts[other], (other, optimize))):
        found = None
        choice = start
        for rank_by in path:
            found = climb(choice, rank_by)
            if found is None:
                break
            choice = found[0]
            stopped = stopped or found[4]
        if found is not None:
            results.append(found)
        if stopped:
            break
    if not results:
        raise PlanError("Rows " + ", ".join(str(lines[i].get("no", i + 1)) for i in indexes) + ": no plan fits within the tolerance")
    best_found = min(results, key=lambda r: score(r[0], optimize)[0])
    _, packed, over = score(best_found[0], optimize)
    return packed, over, stopped
