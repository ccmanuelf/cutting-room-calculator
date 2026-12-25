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
    # The analysis found about a fifth fewer spreads in all; on these six the search must save at least one spread
    # on half of them, with the same order cut.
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
    assert quick["output"]["plan_search"] == {"state": "quick", "can_improve": True, "groups": []}
    assert full["output"]["plan_search"]["state"] == "done"
    assert full["output"]["plan_search"]["groups"][0]["improved"] is True
    saved = ok(server, "POST", "/api/runs", body | {"name": "Joint search"}, status=201)
    assert saved["output"]["spreads"] == full["output"]["spreads"]  # a saved run is always the searched plan
    code, _, data = call(server, "POST", "/api/preview?plan=slow", body)
    assert (code, data["detail"]) == (422, "plan is quick or full")
