"""The joint ply-height search (ratio markers, step 2): ply heights and markers chosen together for one group.

The quick plan (layplan.plan_estimate_group) plans each line on its own and then lets lines on the same ply count share
a spread. This search looks at the whole group at once. For every ply height it decides how many spreads are laid at
that height and how many pieces of each line those spreads carry, so lines whose quantities never land on the same ply
count can still share a marker. That choice is a small integer program solved by HiGHS (MIT licence, runs on this
machine); the pieces are then packed into the spreads, longest first.

The quick plan is its starting point and its fallback: the program starts from the quick plan with the quick plan's
spread count as its ceiling, and its plan replaces the quick plan only when it ranks better on the group's first three
keys (fewer spreads, then fewer pieces over, then fewer spreads under the preferred ply floor). Otherwise the quick
plan stands, so no figure moves unless the ply heights do (owner's decisions, Dec 19, 2026).

The program counts a height's spreads by their yards. When the pieces it gives one height do not pack into the spreads
it counted, the program runs again with one longest piece to spare in each spread at that height, which first-fit
packing always meets (a new spread opens only when every open one has less room than the piece in hand).

The search is single-threaded with a fixed seed and stops at a node count, not at the clock, so the same order gives
the same plan on any run; a time cap only guards a very slow machine, and the result then says it stopped.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

from .layplan import EPS, Segment

# Branch-and-bound nodes for each stage of the program (fewest spreads, fewest pieces over, fewest spreads under the
# floor, least fabric); deterministic.
NODE_LIMITS = (1000, 1000, 300, 100)
NODE_LIMIT = NODE_LIMITS[0]
TIME_CAP_S = 30.0  # the owner's longest wait for the search (Dec 19); only a slow machine reaches it
REPACK_ROUNDS = 3

Packed = list[tuple[int, list[Segment]]]


@dataclass
class JointResult:
    packed: Packed  # spreads as (plies, segments), as the quick plan gives them
    over: int
    stopped: str | None  # None, or "time" when the time cap cut the search short


def rank_of(packed: Packed, over: float, floor: int) -> tuple[int, int, int]:
    """The group's first three ranking keys: spreads, pieces over, spreads under the preferred ply floor."""
    return (len(packed), _whole(over), sum(1 for plies, _ in packed if plies < floor))


def _whole(value: float) -> int:
    """A solver value as the whole number it stands for (the solver returns 3.0000000001 for 3); never a shown number."""
    return int(math.floor(value + 0.5))


def lower_bound_spreads(lines: list[dict], indexes: list[int], capacity: float, p_max: int) -> int:
    """No plan has fewer spreads than ((yards of pieces ordered) ÷ ((usable table length) × (maximum plies))), rounded
    up."""
    need = sum(int(lines[i]["quantity"]) * float(lines[i]["yd_per_piece"]) for i in indexes)
    return max(1, math.ceil(need / (capacity * p_max) - EPS))


def _new(highspy, nodes: int, time_left: float):
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("threads", 1)
    h.setOptionValue("random_seed", 0)
    h.setOptionValue("mip_rel_gap", 0.0)
    h.setOptionValue("mip_abs_gap", 1e-6)
    h.setOptionValue("mip_max_nodes", int(nodes))
    h.setOptionValue("time_limit", max(0.01, float(time_left)))
    return h


def _first_fit(counts: dict[int, int], y: dict[int, float], bins: int, capacity: float) -> list[dict[int, int]] | None:
    """Pieces of each line into at most `bins` spreads, longest first, each into the first spread it fits."""
    out: list[tuple[dict[int, int], float]] = []
    for line in sorted(counts, key=lambda i: (-y[i], i)):
        for _ in range(counts[line]):
            for k, (held, used) in enumerate(out):
                if used + y[line] <= capacity + EPS:
                    held[line] = held.get(line, 0) + 1
                    out[k] = (held, used + y[line])
                    break
            else:
                if len(out) == bins:
                    return None
                out.append(({line: 1}, y[line]))
    return [held for held, _ in out]


def _pack_exact(counts: dict[int, int], y: dict[int, float], bins: int, capacity: float, highspy,
                time_left: float) -> list[dict[int, int]] | None:
    """The same packing as a tiny program, for when first fit misses one that exists."""
    h = _new(highspy, NODE_LIMIT, time_left)
    a = {(b, i): h.addIntegral(lb=0, ub=counts[i]) for b in range(bins) for i in counts}
    for i in counts:
        h.addConstr(sum(a[b, i] for b in range(bins)) == counts[i])
    for b in range(bins):
        h.addConstr(sum(y[i] * a[b, i] for i in counts) <= capacity + EPS)
    h.run()
    if h.getInfo().primal_solution_status != 2:
        return None
    col = h.getSolution().col_value
    out = [{i: _whole(col[a[b, i].index]) for i in counts if _whole(col[a[b, i].index]) > 0} for b in range(bins)]
    return [held for held in out if held]


def joint_search(
    lines: list[dict],
    indexes: list[int],
    table_yd: float,
    end_allowance_yd: float,
    p_max: int,
    allow_over: bool,
    tolerance_pieces: float,
    floor: int,
    keep_styles: bool,
    quick: Packed,
    node_limits: tuple[int, int, int, int] = NODE_LIMITS,
    time_cap_s: float = TIME_CAP_S,
) -> JointResult | None:
    """The best plan the search finds with at most the quick plan's spreads, or None when it finds none to pack.

    Ranked as the quick plan is: fewest spreads, then fewest pieces over, then fewest spreads under the floor, and then
    the least fabric (the tie-break among plans the first three keys cannot tell apart)."""
    import highspy  # imported here, so the rest of the engine loads without it

    deadline = time.monotonic() + time_cap_s
    capacity = table_yd - end_allowance_yd
    family = {i: (lines[i]["item"] if keep_styles else "") for i in indexes}
    y = {i: float(lines[i]["yd_per_piece"]) for i in indexes}
    spare: set[tuple[int, str]] = set()
    for _ in range(REPACK_ROUNDS):
        found = _solve(lines, indexes, capacity, end_allowance_yd, p_max, allow_over, tolerance_pieces, floor, family,
                       quick, node_limits, deadline, spare, highspy)
        if found is None:
            return None
        plan, stopped = found
        packed: Packed = []
        missed = []
        for (p, f), (n, counts) in sorted(plan.items(), key=lambda kv: (-kv[0][0], kv[0][1])):
            bins = _first_fit(counts, y, n, capacity) or _pack_exact(counts, y, n, capacity, highspy,
                                                                     deadline - time.monotonic())
            if bins is None:
                missed.append((p, f))
                continue
            packed.extend((p, [Segment(i, b, b * y[i]) for i, b in sorted(held.items())]) for held in bins)
        if not missed:
            over = sum(p * s.pieces_per_ply for p, segs in packed for s in segs) - sum(
                int(lines[i]["quantity"]) for i in indexes)
            return JointResult(packed, over, stopped)
        spare.update(missed)
    return None


def _solve(lines, indexes, capacity, end_yd, p_max, allow_over, tolerance_pieces, floor, family, quick, node_limits,
           deadline, spare, highspy):
    """The program: spreads per height and family, and pieces per height and line. Returns ({(height, family):
    (spreads, {line: pieces per ply in all those spreads})}, why it stopped early), or None."""
    tol = math.floor(tolerance_pieces + EPS) if allow_over else 0
    q = {i: int(lines[i]["quantity"]) for i in indexes}
    y = {i: float(lines[i]["yd_per_piece"]) for i in indexes}
    families = sorted(set(family.values()), key=str)
    longest = {f: max(y[i] for i in indexes if family[i] == f) for f in families}
    ceiling = len(quick)
    heights = range(1, p_max + 1)

    h = _new(highspy, node_limits[0], deadline - time.monotonic())
    k = {}  # spreads laid at height p, of one family
    x = {}  # pieces of line i at height p, per ply, in all the spreads at that height together
    for p in heights:
        for f in families:
            k[p, f] = h.addIntegral(lb=0, ub=ceiling)
        for i in indexes:
            ub = (q[i] + tol) // p
            if ub >= 1:
                x[p, i] = h.addIntegral(lb=0, ub=ub)
    for (p, f), spreads_here in k.items():
        room = capacity - (longest[f] if (p, f) in spare else 0.0)
        on = [i for i in indexes if family[i] == f and (p, i) in x]
        if on:
            h.addConstr(sum(y[i] * x[p, i] for i in on) - room * spreads_here <= 0)
        else:
            h.addConstr(spreads_here <= 0)
    cut = {i: sum(p * x[p, i] for p in heights if (p, i) in x) for i in indexes}
    for i in indexes:
        h.addConstr(cut[i] >= q[i])
        h.addConstr(cut[i] <= q[i] + tol)
    if tol:
        h.addConstr(sum(cut.values()) <= sum(q.values()) + tol)
    used = sum(k.values())
    h.addConstr(used <= ceiling)
    under = sum(v for (p, _), v in k.items() if p < floor) if floor > 1 else 0
    pieces_cut = sum(cut.values())  # (pieces over) + (pieces ordered), which is fixed
    fabric = sum(p * y[i] * v for (p, i), v in x.items()) + sum(p * end_yd * v for (p, _), v in k.items())

    # The quick plan is the starting plan (with a spare piece's room it may not fit; the program then finds its own).
    start = [0.0] * h.getNumCol()
    for plies, segs in quick:
        start[k[plies, family[segs[0].line]].index] += 1
        for s in segs:
            start[x[plies, s.line].index] += s.pieces_per_ply

    def value_of(key: str, col) -> int:
        if key == "used":
            return _whole(sum(col[v.index] for v in k.values()))
        if key == "cut":
            return _whole(sum(p * col[v.index] for (p, _), v in x.items()))
        return _whole(sum(col[v.index] for (p, _), v in k.items() if p < floor))

    # The ranking's keys one at a time: each stage keeps the best the one before it found and looks for the next key's
    # best within it. The first three decide whether this plan replaces the quick plan; the fourth only picks among
    # plans they cannot tell apart.
    stopped = None
    found = False
    stages = (("used", used), ("cut", pieces_cut if tol else 0), ("under", under), ("fabric", fabric))
    for (key, objective), nodes in zip(stages, node_limits, strict=True):
        if isinstance(objective, (int, float)):  # a key no plan can change (exact quantities, say)
            continue
        left = deadline - time.monotonic()
        if left <= 0:
            stopped = "time"
            break
        h.setOptionValue("time_limit", float(left))
        h.setOptionValue("mip_max_nodes", int(nodes))
        sol = highspy.HighsSolution()
        sol.col_value = start
        sol.value_valid = True
        h.setSolution(sol)
        h.minimize(objective)
        if h.getModelStatus() == highspy.HighsModelStatus.kTimeLimit:
            stopped = "time"
        if h.getInfo().primal_solution_status != 2:
            if not found:
                return None
            break
        found = True
        start = list(h.getSolution().col_value)
        if key != "fabric":
            h.addConstr(objective <= value_of(key, start))
        if stopped:
            break
    if not found:
        return None
    plan = {}
    for (p, f), v in k.items():
        n = _whole(start[v.index])
        if n:
            counts = {i: _whole(start[x[p, i].index]) for i in indexes if family[i] == f and (p, i) in x}
            plan[p, f] = (n, {i: c for i, c in counts.items() if c})
    return plan, stopped
