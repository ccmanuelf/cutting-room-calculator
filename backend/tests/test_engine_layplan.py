"""Lay plan checks: the SPEC's stated answers, exactness and no mixing (checks run on every build).

Lay plan notes samples are tested only where the SPEC gives the inputs or they work back exactly from its stated
answers. Inputs that do not work back (sample 2; sample 3 Items 1, 4, 5 and 6) are left out, never invented.
"""

import pytest

from app.engine.calc import InputError, calculate

from .known_answers import site_and_fabrics

EXACT = {"overproduction_allowed": False, "ticketing": "stack", "optimize": "fewest_spreads", "horizon_shifts": 1}
OVER = EXACT | {"overproduction_allowed": True}
# The group rules mix styles in one spread; keeping a style family together is a preference the planner turns off.
MIX = {"keep_styles_together": False}


def line(item, qty, ypp, color="Black", fabric="Body", **extra):
    return {"item": item, "size": "", "color": color, "fabric_type": fabric, "quantity": qty, "yd_per_piece": ypp,
            "perimeter_in": 40} | extra


def run(lines, choices=EXACT, table=12.0, max_plies=None, end_in=None, search=True, **site):
    s, fabrics = site_and_fabrics(table_length_yd=table, **site)
    for f in fabrics.values():
        if max_plies is not None:
            f["max_plies"] = max_plies
        if end_in is not None:
            f["end_allowance_in"] = end_in
    return calculate(s, fabrics, lines, choices, search=search)


def test_100_pieces_at_two_per_marker_cut_exactly_100():
    # SPEC: "100 pieces at 2 per marker came out as 102" under the earlier rule; the search finds an exact plan.
    r = run([line("Product 2", 100, 0.75 / 2)])
    assert r["order"]["pieces_cut"] == 100
    assert r["counts"]["spreads"] == 1


@pytest.mark.parametrize("max_plies", range(11, 20))
def test_sample_1_220_pieces_solve_as_11_plies_of_20(max_plies):
    # Worked back from the stated answer: 0.45 yd a piece (20 per ply on a 9 yd lay), end allowance 0, a 9 yd table.
    # The maximum plies is not stated; every value from 11 to 19 gives the same answer.
    r = run([line("Product 1", 220, 0.45)], table=9.0, max_plies=max_plies, end_in=0)
    assert [(s["plies"], s["items"][0]["pieces_per_ply"]) for s in r["spreads"]] == [(11, 20)]
    assert r["spreads"][0]["lay_length_yd"] == pytest.approx(9.0)
    assert r["order"]["pieces_cut"] == 220


def test_sample_3_item_3_alone_without_overproduction():
    # Worked back: 150 pieces at 0.40 yd (10 per ply on 4.0 yd), table 20 yd, max 20 plies, end allowance 0.
    r = run([line("Item 3", 150, 0.40)], table=20.0, max_plies=20, end_in=0)
    s = r["spreads"]
    assert [(x["plies"], x["items"][0]["pieces_per_ply"]) for x in s] == [(15, 10)]
    assert s[0]["lay_length_yd"] == pytest.approx(4.0)


def test_sample_3_item_2_alone():
    # Worked back: 200 pieces at 0.45 yd (10 per ply on 4.5 yd, 20 plies).
    r = run([line("Item 2", 200, 0.45, color="Blue")], table=20.0, max_plies=20, end_in=0)
    s = r["spreads"]
    assert [(x["plies"], x["items"][0]["pieces_per_ply"]) for x in s] == [(20, 10)]
    assert s[0]["lay_length_yd"] == pytest.approx(4.5)


# A made-up group (not a lay plan notes sample) that exercises the group rules: overproduction tolerance applies to
# the group's total, and lines on the same ply count share a spread when the table allows.
MADE_UP = [line("Product A", 400, 0.30), line("Product B", 200, 0.40), line("Product C", 150, 0.40)]


def test_group_shares_one_spread_when_overproduction_is_allowed():
    r = run(MADE_UP, choices=OVER | MIX, table=20.0, max_plies=20, end_in=0)
    assert r["counts"]["spreads"] == 1
    over = r["order"]["over"]
    assert 0 < over <= 0.03 * 750


def test_group_cuts_exactly_without_overproduction():
    r = run(MADE_UP, choices=EXACT | MIX, table=20.0, max_plies=20, end_in=0)
    assert [x["over"] for x in r["lines"]] == [0, 0, 0]
    assert r["counts"]["spreads"] == 2
    assert all(s["plies"] <= 20 for s in r["spreads"])
    for s in r["spreads"]:
        assert s["lay_length_yd"] == pytest.approx(sum(
            i["pieces_per_ply"] * {1: 0.30, 2: 0.40, 3: 0.40}[i["row"]] for i in s["items"]))


def test_keeping_styles_together_gives_each_spread_one_style():
    # On by default (Dec 19): a spread carries one style; turned off, the same group shares spreads across styles.
    kept = run(MADE_UP, choices=OVER, table=20.0, max_plies=20, end_in=0)
    for s in kept["spreads"]:
        assert len({i["item"] for i in s["items"]}) == 1
    mixed = run(MADE_UP, choices=OVER | MIX, table=20.0, max_plies=20, end_in=0)
    assert mixed["counts"]["spreads"] < kept["counts"]["spreads"]


def test_sizes_of_one_style_still_share_a_spread_with_styles_kept_together():
    sizes = [line("Shirt", 120, 0.5, size="S"), line("Shirt", 120, 0.5, size="M")]
    r = run(sizes, table=12.0, max_plies=20, end_in=0)
    assert r["counts"]["spreads"] == 1
    assert {i["size"] for i in r["spreads"][0]["items"]} == {"S", "M"}


def test_the_preferred_ply_floor_lifts_low_spreads_to_16_plies_when_the_group_can():
    # A made-up three-size group: without the floor, the quick plan's shortest lays end with a 13-ply spread; with
    # the default floor of 16 (a preference, Dec 19) every spread reaches 16 plies, with the same number of spreads and
    # pieces. (The ply-height search plans this group in 2 spreads of 21 and 16 plies either way, AC37.)
    sizes = [line("P", 111, 0.3, size="S"), line("P", 16, 0.3, size="M"), line("P", 101, 0.6, size="L")]
    choices = EXACT | {"optimize": "shortest_lay"}
    floor = run(sizes, choices=choices, table=12.0, max_plies=32, end_in=0, search=False)
    free = run(sizes, choices=choices, table=12.0, max_plies=32, end_in=0, search=False, ply_floor=0)
    assert min(s["plies"] for s in free["spreads"]) < 16
    assert min(s["plies"] for s in floor["spreads"]) >= 16
    assert floor["counts"]["spreads"] == free["counts"]["spreads"]
    assert floor["order"]["pieces_cut"] == free["order"]["pieces_cut"] == 228


def test_a_small_order_still_plans_below_the_floor():
    r = run([line("P", 10, 0.5)], table=12.0, max_plies=32, end_in=0)
    assert r["order"]["pieces_cut"] == 10
    assert r["spreads"][0]["plies"] < 16


def test_no_spread_mixes_colors_or_fabric_types():
    lines = [line("P1", 300, 0.3), line("P2", 300, 0.3, color="Blue"), line("P3", 300, 0.3, fabric="Lining")]
    r = run(lines, choices=OVER, table=20.0)
    for s in r["spreads"]:
        rows = {i["row"] for i in s["items"]}
        assert len({(lines[k - 1]["color"], lines[k - 1]["fabric_type"]) for k in rows}) == 1


def test_a_line_that_does_not_allow_grouping_gets_its_own_spreads():
    lines = [line("P1", 200, 0.3), line("P2", 200, 0.3, allow_grouping=False)]
    r = run(lines, table=20.0, max_plies=20)
    for s in r["spreads"]:
        rows = {i["row"] for i in s["items"]}
        assert rows in ({1}, {2})


@pytest.mark.parametrize("qty", [1, 7, 97, 100, 101, 220, 733, 1000, 4801])
def test_every_line_cuts_exactly_without_overproduction(qty):
    r = run([line("P", qty, 0.37), line("Q", qty + 3, 0.52)], table=12.0)
    assert [x["pieces_cut"] for x in r["lines"]] == [qty, qty + 3]
    assert all(s["plies"] <= 32 for s in r["spreads"])
    assert all(s["lay_length_yd"] <= 12.0 + 1e-9 for s in r["spreads"])


def test_shortest_lay_priority_picks_a_shorter_lay():
    fewest = run([line("P", 200, 0.3)], table=20.0, max_plies=20)
    shortest = run([line("P", 200, 0.3)], choices=EXACT | {"optimize": "shortest_lay"}, table=20.0, max_plies=20)
    assert shortest["spreads"][0]["lay_length_yd"] <= fewest["spreads"][0]["lay_length_yd"]


@pytest.mark.parametrize("optimize", ["fewest_spreads", "shortest_lay"])
def test_both_tie_breaks_find_the_fewest_spreads(optimize):
    # A published five-size order (Fibres & Textiles in Eastern Europe 28(1), 2020, https://doi.org/10.5604/01.3001.0013.5851,
    # retrieved 2026-12-17): 1 m per piece, a 20 m table, at most 45 plies, no end allowance. A plan of 3 spreads cuts
    # it exactly; the search once stopped at 4 under one tie-break. Both choices rank spreads first, so both find 3.
    sizes = [("S", 130), ("M", 348), ("L", 444), ("XL", 304), ("XXL", 152)]
    lines = [line("Sweatshirt", qty, 1 / 0.9144, size=size) for size, qty in sizes]
    r = run(lines, choices=EXACT | {"optimize": optimize}, table=20 / 0.9144, max_plies=45, end_in=0)
    assert r["counts"]["spreads"] == 3
    assert r["order"]["pieces_cut"] == 1378
    assert r["bom"]["fabric_yd"] == pytest.approx(1378 / 0.9144, abs=1e-6)


def test_a_missing_required_input_stops_the_run_and_names_it():
    with pytest.raises(InputError, match="Row 1: quantity is missing"):
        run([line("P", None, 0.3)])
    with pytest.raises(InputError, match="Row 1: perimeter per piece is missing"):
        run([line("P", 10, 0.3, perimeter_in=None)])
    with pytest.raises(InputError, match="yards per piece, is missing"):
        run([line("P", 10, None)])


def test_a_piece_longer_than_the_table_is_named():
    with pytest.raises(InputError, match="Row 1: one piece"):
        run([line("P", 10, 30.0)])


def test_two_pieces_of_one_line_in_a_spread_are_one_row():
    """Review finding, Dec 19: a line's main and remainder runs at the same ply count can share a spread; the result
    names that line once, with its bites added, so the marker list and the math key it once."""
    from app.engine.layplan import Segment, pack_segments
    packed = pack_segments([(10, Segment(0, 4, 1.8)), (10, Segment(0, 3, 1.35)), (10, Segment(1, 2, 0.9))], 9.0)
    assert packed == [(10, [Segment(0, 7, 1.8 + 1.35), Segment(1, 2, 0.9)])]
