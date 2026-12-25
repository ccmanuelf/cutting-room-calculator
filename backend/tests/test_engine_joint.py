"""The joint ply-height search (ratio markers, step 2): checks run on every build.

The pass bar the owner approved with the ratio-marker analysis (Dec 19, 2026): never more spreads than the quick plan,
the published sweatshirt case at 3% gives the paper's two markers, and an order of 13 lines plans in under 30 s.
"""

import random
import time

import pytest

from app.engine.calc import Limits, calculate

from .known_answers import site_and_fabrics

EXACT = {"overproduction_allowed": False, "ticketing": "stack", "optimize": "fewest_spreads", "horizon_shifts": 1}
OVER = EXACT | {"overproduction_allowed": True}
MIX = {"keep_styles_together": False}

# A published five-size order (Fibres & Textiles in Eastern Europe 28(1), 2020,
# https://doi.org/10.5604/01.3001.0013.5851, retrieved 2026-12-17): 1 m per piece, a 20 m table, 40 plies, no end
# allowance. Its solver plan: S1 M1 L6 XL8 XXL4 at 38 plies and S3 M10 L7 at 31 plies, 1,380 pieces for 1,378.
SWEATSHIRT = [("S", 130), ("M", 348), ("L", 444), ("XL", 304), ("XXL", 152)]
METER = 1 / 0.9144


def line(item, qty, ypp, size="", color="Black", **extra):
    return {"item": item, "size": size, "color": color, "fabric_type": "Body", "quantity": qty, "yd_per_piece": ypp,
            "perimeter_in": 40} | extra


def run(lines, choices=EXACT, table=12.0, max_plies=None, end_in=None, search=True, limits=Limits(), **site):
    s, fabrics = site_and_fabrics(table_length_yd=table, **site)
    for f in fabrics.values():
        if max_plies is not None:
            f["max_plies"] = max_plies
        if end_in is not None:
            f["end_allowance_in"] = end_in
    return calculate(s, fabrics, lines, choices, limits, search)


def sweatshirt(choices, search=True):
    lines = [line("Sweatshirt", qty, METER, size=size) for size, qty in SWEATSHIRT]
    return run(lines, choices=choices, table=20 * METER, max_plies=40, end_in=0, search=search)


def plan_of(result):
    return sorted(((s["plies"], tuple(sorted((i["size"], i["pieces_per_ply"]) for i in s["items"])))
                   for s in result["spreads"]), reverse=True)


def made_up(seed):
    """A made-up order like the ones the ratio-marker analysis tried: 6 to 14 sizes of one style, 12 to 240 each."""
    rnd = random.Random(seed)
    n = rnd.randint(6, 14)
    return [line("Style", rnd.randint(12, 240), round(rnd.uniform(0.9, 1.4), 2), size=f"S{k}") for k in range(n)]


def test_the_published_sweatshirt_case_at_3_percent_gives_the_papers_two_markers():
    quick = sweatshirt(OVER, search=False)
    searched = sweatshirt(OVER)
    assert quick["counts"]["spreads"] == 3
    assert plan_of(searched) == [
        (38, (("L", 6), ("M", 1), ("S", 1), ("XL", 8), ("XXL", 4))),
        (31, (("L", 7), ("M", 10), ("S", 3))),
    ]
    assert searched["order"]["pieces_cut"] == 1380
    assert searched["bom"]["fabric_yd"] == pytest.approx(1380 * METER, abs=1e-6)
    assert searched["plan_search"] == {"state": "done", "can_improve": True, "groups": [
        {"group": "Body · Black", "quick_spreads": 3, "spreads": 2, "quick_over": 15, "over": 2, "improved": True,
         "stopped": False}]}


def test_the_sweatshirt_case_cut_exactly_keeps_its_three_spreads():
    # Exact quantities: the search finds no plan better than the quick plan's 3 spreads, so the quick plan stands.
    quick, searched = sweatshirt(EXACT, search=False), sweatshirt(EXACT)
    assert searched["spreads"] == quick["spreads"]
    assert searched["plan_search"]["groups"][0]["improved"] is False


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("choices", [EXACT | MIX, OVER | MIX], ids=["exact", "over"])
def test_never_more_spreads_than_the_quick_plan_and_every_rule_holds(seed, choices):
    lines = made_up(seed)
    quick = run(lines, choices=choices, end_in=1, max_plies=25, search=False)
    searched = run(lines, choices=choices, end_in=1, max_plies=25)
    rank = lambda r: (r["counts"]["spreads"], r["order"]["over"],  # noqa: E731
                      sum(1 for s in r["spreads"] if s["plies"] < 16))
    assert rank(searched) <= rank(quick)
    assert all(s["plies"] <= 25 for s in searched["spreads"])
    assert all(s["lay_length_yd"] <= 12.0 + 1e-9 for s in searched["spreads"])
    if choices["overproduction_allowed"]:
        assert all(x["pieces_cut"] >= x["quantity"] for x in searched["lines"])
        assert searched["order"]["over"] <= 0.03 * searched["order"]["quantity"] + 1e-9
    else:
        assert [x["pieces_cut"] for x in searched["lines"]] == [x["quantity"] for x in searched["lines"]]


def test_the_search_finds_fewer_spreads_on_most_made_up_orders():
    # On these six made-up orders the search must save at least one spread on half of them, with the same order cut.
    fewer = 0
    for seed in range(6):
        lines = made_up(seed)
        quick = run(lines, choices=EXACT | MIX, end_in=1, max_plies=25, search=False)
        searched = run(lines, choices=EXACT | MIX, end_in=1, max_plies=25)
        fewer += searched["counts"]["spreads"] < quick["counts"]["spreads"]
    assert fewer >= 3


def test_the_same_order_gives_the_same_plan_every_time():
    lines = made_up(3)
    first = run(lines, choices=OVER | MIX, end_in=1, max_plies=25)
    again = run(lines, choices=OVER | MIX, end_in=1, max_plies=25)
    assert first["spreads"] == again["spreads"]


def test_an_order_of_13_lines_plans_in_under_30_seconds():
    lines = made_up(9)
    assert len(lines) == 13
    start = time.monotonic()
    result = run(lines, choices=OVER | MIX, end_in=1, max_plies=25)
    assert time.monotonic() - start < 30
    assert result["plan_search"]["state"] == "done"


def test_styles_kept_together_still_give_each_spread_one_style():
    lines = [line("Shirt", q, 0.9, size=f"S{k}") for k, q in enumerate((37, 81, 52))] + \
            [line("Pant", q, 1.2, size=f"P{k}") for k, q in enumerate((44, 66))]
    result = run(lines, choices=OVER, end_in=1, max_plies=25)
    for s in result["spreads"]:
        assert len({i["item"] for i in s["items"]}) == 1


def test_known_markers_are_never_searched():
    known = {"item": "P", "size": "", "color": "Black", "fabric_type": "Body", "quantity": 1378, "pieces_per_marker": 8,
             "marker_length_yd": 8.749, "perimeter_in": 120}
    result = run([known])
    assert result["plan_search"] == {"state": "done", "can_improve": False, "groups": []}


def test_the_quick_plan_says_the_search_can_still_improve_it():
    result = sweatshirt(OVER, search=False)
    assert result["plan_search"] == {"state": "quick", "can_improve": True, "groups": []}


def test_a_quick_plan_that_is_already_the_fewest_spreads_skips_the_search():
    # 200 pieces at 0.6 yd fit one 20-ply spread of 10, exactly: nothing a search could improve.
    result = run([line("P", 200, 0.6)], max_plies=20, end_in=0)
    assert result["counts"]["spreads"] == 1
    assert result["plan_search"] == {"state": "done", "can_improve": False, "groups": []}


def test_the_public_demo_plans_quick_only():
    # The owner's pick, Dec 25: the demo shows the quick plan and says the search runs on your own computer.
    lines = [line("Sweatshirt", qty, METER, size=size) for size, qty in SWEATSHIRT]
    demo = run(lines, choices=OVER, table=20 * METER, max_plies=40, end_in=0, limits=Limits(demo=True))
    quick = sweatshirt(OVER, search=False)
    assert demo["spreads"] == quick["spreads"]
    assert demo["plan_search"] == {"state": "demo", "can_improve": True, "groups": []}


TWO_SIZES = [line("Shirt", 100, 0.5, size="S", color="Navy", perimeter_in=60),
             line("Shirt", 240, 0.5, size="M", color="Navy", perimeter_in=60)]


def test_the_live_answer_gives_the_quick_plan_first_and_the_searched_plan_after(server):
    # The guide's example (Plan ply heights across sizes): two spreads in the quick plan, one when planned together.
    from .http_client import call, ok, profile_id
    body = {"profile_id": profile_id(server), "lines": TWO_SIZES}
    quick = ok(server, "POST", "/api/preview?plan=quick", body)
    full = ok(server, "POST", "/api/preview", body)
    assert (quick["output"]["counts"]["spreads"], full["output"]["counts"]["spreads"]) == (2, 1)
    assert sorted((sp["plies"], [(i["size"], i["pieces_per_ply"]) for i in sp["items"]])
                  for sp in quick["output"]["spreads"]) == [(25, [("S", 4)]), (30, [("M", 8)])]
    assert quick["output"]["plan_search"] == {"state": "quick", "can_improve": True, "groups": []}
    assert full["output"]["plan_search"]["state"] == "done"
    assert full["output"]["plan_search"]["groups"][0]["improved"] is True
    saved = ok(server, "POST", "/api/runs", body | {"name": "Joint search"}, status=201)
    assert saved["output"]["spreads"] == full["output"]["spreads"]  # a saved run is always the searched plan
    code, _, data = call(server, "POST", "/api/preview?plan=slow", body)
    assert (code, data["detail"]) == (422, "plan is quick or full")


def _shape(result):
    """Spreads, the lowest ply height, and marker yards in all: the keys the run's tie-break reads."""
    spreads = result["spreads"]
    return len(spreads), min(s["plies"] for s in spreads), sum(s["marker_length_yd"] for s in spreads)


@pytest.mark.parametrize(("seed", "choices"), [(10, OVER | MIX), (13, EXACT | MIX)], ids=["over", "exact"])
def test_the_search_follows_the_runs_own_tie_break(seed, choices):
    # Same spreads both ways; "fewest_spreads" leans to taller spreads, "shortest_lay" to fewer marker yards.
    lines = made_up(seed)
    tall = run(lines, choices=choices, end_in=1, max_plies=25)
    short = run(lines, choices=choices | {"optimize": "shortest_lay"}, end_in=1, max_plies=25)
    assert tall["plan_search"]["groups"][0]["improved"] and short["plan_search"]["groups"][0]["improved"]
    (n_tall, low_tall, yd_tall), (n_short, low_short, yd_short) = _shape(tall), _shape(short)
    assert n_tall == n_short
    assert low_tall >= low_short and yd_short <= yd_tall
    assert (low_tall, yd_short) != (low_short, yd_tall)


def test_a_search_cut_short_by_the_time_cap_keeps_the_quick_plan_and_says_so(monkeypatch):
    import app.engine.calc as calc
    from app.words import say
    monkeypatch.setattr(calc, "TIME_CAP_S", 0.0)
    quick = sweatshirt(OVER, search=False)
    result = sweatshirt(OVER)
    assert result["spreads"] == quick["spreads"]
    assert result["plan_search"]["groups"] == [
        {"group": "Body · Black", "quick_spreads": 3, "spreads": 3, "quick_over": 15, "over": 15, "improved": False,
         "stopped": True}]
    note = "Body · Black: the ply-height search stopped at its time limit, so the plan may not use the fewest spreads"
    assert note in result["warnings"]
    assert say(note, "es") == ("Body · Black: la búsqueda de alturas de capas llegó a su límite de tiempo, así que el "
                               "plan puede no usar los menos tendidos")


def test_a_search_a_newer_edit_replaced_stops_with_the_quick_plan_and_no_note():
    s, fabrics = site_and_fabrics(table_length_yd=20 * METER)
    for f in fabrics.values():
        f["max_plies"], f["end_allowance_in"] = 40, 0
    lines = [line("Sweatshirt", qty, METER, size=size) for size, qty in SWEATSHIRT]
    result = calculate(s, fabrics, lines, OVER, should_stop=lambda: True)
    assert result["spreads"] == sweatshirt(OVER, search=False)["spreads"]
    assert result["plan_search"]["groups"][0]["stopped"] is True
    assert not [w for w in result["warnings"] if "ply-height search" in w]


def test_a_search_that_breaks_leaves_the_quick_plan_with_a_note(monkeypatch):
    import app.engine.calc as calc
    from app.words import say

    def broken(*args, **kwargs):
        raise RuntimeError("solver missing")

    monkeypatch.setattr(calc, "joint_search", broken)
    result = sweatshirt(OVER)
    assert result["spreads"] == sweatshirt(OVER, search=False)["spreads"]
    note = "Body · Black: the ply-height search could not finish, so the quick plan stands"
    assert note in result["warnings"]
    assert say(note, "es") == ("Body · Black: la búsqueda de alturas de capas no pudo terminar, así que se queda el "
                               "plan rápido")


def test_the_groups_of_one_order_share_one_time_cap(monkeypatch):
    import app.engine.calc as calc
    monkeypatch.setattr(calc, "TIME_CAP_S", 2.0)
    lines = [x | {"color": color} for color in ("Black", "Navy", "Gray") for x in made_up(9)]
    start = time.monotonic()
    run(lines, choices=OVER | MIX, end_in=1, max_plies=25, search=False)
    quick_s = time.monotonic() - start
    start = time.monotonic()
    result = run(lines, choices=OVER | MIX, end_in=1, max_plies=25)
    took = time.monotonic() - start
    # The quick plans, one 2 s cap, and one solve's last step; a cap per group would take 6 s or more here.
    assert took < quick_s + 2.0 + 2.0, took
    assert any(g["stopped"] for g in result["plan_search"]["groups"])


def test_styles_kept_together_can_still_improve_and_mixing_them_saves_more():
    # Shirts at 0.75 yd and pants at 1.0 yd, 25 plies at most: kept together, the search keeps 3 spreads but ranks
    # better; mixed, it cuts the order in 2.
    lines = [line("Shirt", q, 0.75, size=f"S{k}") for k, q in enumerate((170, 70, 70))] + \
            [line("Pant", 30, 1.0, size=f"P{k}") for k in range(2)]
    kept = run(lines, choices=EXACT, end_in=1, max_plies=25)
    mixed = run(lines, choices=EXACT | MIX, end_in=1, max_plies=25)
    group = kept["plan_search"]["groups"][0]
    assert (group["quick_spreads"], group["spreads"], group["improved"]) == (3, 3, True)
    for s in kept["spreads"]:
        assert len({i["item"] for i in s["items"]}) == 1
    assert mixed["counts"]["spreads"] == 2


def test_the_guides_example_on_the_public_demo_keeps_its_two_spreads():
    s, fabrics = site_and_fabrics()  # the shipped settings, as the guide's example uses them
    demo = calculate(s, fabrics, TWO_SIZES, EXACT, Limits(demo=True))
    assert demo["counts"]["spreads"] == 2
    assert demo["plan_search"] == {"state": "demo", "can_improve": True, "groups": []}


def test_a_newer_live_answer_stops_the_older_ones_search(server):
    # Two live answers from one page: the second one's arrival stops the first one's search, which keeps its quick plan.
    import threading

    from .http_client import ok, profile_id
    slow = {"profile_id": profile_id(server), "lines": [x | {"perimeter_in": 40} for x in made_up(9)],
            "choices": OVER | MIX}
    answers = {}

    def first():
        answers["first"] = ok(server, "POST", "/api/preview?live=page-1", slow)

    worker = threading.Thread(target=first)
    worker.start()
    time.sleep(1.0)
    ok(server, "POST", "/api/preview?plan=quick&live=page-1", {"profile_id": profile_id(server), "lines": TWO_SIZES})
    worker.join(60)
    groups = answers["first"]["output"]["plan_search"]["groups"]
    assert groups and all(g["stopped"] and not g["improved"] for g in groups)
    assert not [w for w in answers["first"]["output"]["warnings"] if "ply-height search" in w]


def test_a_single_long_line_plans_in_seconds_not_at_the_cap():
    # One line of 2,984 pieces at 2.178 yd on the shipped settings: its quick plan already has the fewest spreads a
    # ply of whole pieces allows, so there is nothing to search. Before that bound the search ran about 15 s to find
    # no better plan.
    s, fabrics = site_and_fabrics()
    one = [{"item": "X", "size": "", "color": "Black", "fabric_type": next(iter(fabrics)), "quantity": 2984,
            "yd_per_piece": 2.178, "perimeter_in": 60}]
    for choices in (EXACT, OVER):
        start = time.monotonic()
        result = calculate(s, fabrics, one, choices)
        assert time.monotonic() - start < 5
        assert result["plan_search"] == {"state": "done", "can_improve": False, "groups": []}
