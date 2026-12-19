"""Known markers that carry several lines (mixed markers), the splice allowance and the marker request list."""

import pytest

from app.engine.calc import InputError, calculate

from .known_answers import site_and_fabrics, worked_example

CHOICES = {"overproduction_allowed": False, "ticketing": "stack", "optimize": "fewest_spreads", "horizon_shifts": 1}


def known(item, size, qty, sets, length, marker="M1", **extra):
    return {"item": item, "size": size, "color": "Black", "fabric_type": "Body", "quantity": qty,
            "pieces_per_marker": sets, "marker_length_yd": length, "perimeter_in": 40, "marker": marker} | extra


def run(lines, **fabric):
    site, fabrics = site_and_fabrics()
    fabrics["Body"].update(fabric)
    return calculate(site, fabrics, lines, CHOICES)


def test_a_mixed_marker_cuts_each_line_at_its_sets_times_plies():
    # Made up: S 100 at 2 sets and M 150 at 3 sets share one 6 yd marker. Each needs 50 repeats, so 2 spreads of 25.
    r = run([known("Polo", "S", 100, 2, 6.0), known("Polo", "M", 150, 3, None)], max_plies=32)
    assert r["counts"]["spreads"] == 2
    assert [s["plies"] for s in r["spreads"]] == [25, 25]
    assert [x["pieces_cut"] for x in r["lines"]] == [100, 150]
    assert {(i["size"], i["pieces_per_ply"]) for i in r["spreads"][0]["items"]} == {("S", 2), ("M", 3)}
    assert r["spreads"][0]["marker_length_yd"] == 6.0


def test_the_most_demanding_line_sets_the_repeats_and_the_others_come_out_over():
    r = run([known("Polo", "S", 100, 2, 6.0), known("Polo", "M", 160, 3, 6.0)], max_plies=32)
    # S needs 50 repeats, M 54: 54 repeats in 2 spreads of 27 plies.
    assert [s["plies"] for s in r["spreads"]] == [27, 27]
    assert [x["pieces_cut"] for x in r["lines"]] == [108, 162]
    assert [x["over"] for x in r["lines"]] == [8, 2]


def test_lines_in_a_shared_marker_give_one_length():
    with pytest.raises(InputError, match="Rows 1, 2 share marker M1 but give different marker lengths"):
        run([known("Polo", "S", 100, 2, 6.0), known("Polo", "M", 150, 3, 6.5)])
    with pytest.raises(InputError, match="Row 1: marker length is missing"):
        run([known("Polo", "S", 100, 2, None), known("Polo", "M", 150, 3, None)])


def test_a_line_alone_still_needs_its_own_length():
    with pytest.raises(InputError, match="Row 1: marker length is missing"):
        run([known("Polo", "S", 100, 2, None, marker="")])


def test_markers_are_shared_only_inside_one_fabric_type_and_color():
    lines = [known("Polo", "S", 100, 2, 6.0), known("Polo", "M", 150, 3, 6.0) | {"color": "White"}]
    r = run(lines, max_plies=32)
    for s in r["spreads"]:
        assert len(s["items"]) == 1


def test_the_splice_allowance_adds_one_marker_of_sets_at_each_roll_join():
    # The worked example's line with splice allowance on: 80 repeats × 8 yd = 640 yd on 150 yd rolls = 5 rolls, 4 joins,
    # so 4 × 60 = 240 pieces more are planned: 5,040 pieces in 84 repeats, 3 spreads of 28 plies.
    site, fabrics, lines = worked_example()
    fabrics["Worked"]["splice_allowance"] = True
    r = calculate(site, fabrics, lines, CHOICES)
    assert r["lines"][0]["splice_pieces"] == 240
    assert r["lines"][0]["pieces_cut"] == 5040
    assert r["lines"][0]["over_past_splice"] == 0
    assert [s["plies"] for s in r["spreads"]] == [28, 28, 28]
    plan = r["markers"][0]["plan"]
    assert plan["splice"] == {"repeats_before": 80, "rolls": 5, "joins": 4}


def test_the_splice_allowance_is_off_by_default():
    site, fabrics, lines = worked_example()
    r = calculate(site, fabrics, lines, CHOICES)
    assert r["lines"][0]["splice_pieces"] == 0
    assert r["markers"][0]["plan"]["splice"] is None


def test_the_marker_request_list_groups_identical_spreads_as_copies():
    site, fabrics, lines = worked_example()
    r = calculate(site, fabrics, lines, CHOICES)
    assert len(r["markers"]) == 1
    m = r["markers"][0]
    assert (m["number"], m["copies"], m["plies"], m["plies_in_all"]) == (1, 2, 40, 80)
    assert m["items"] == [{"row": 1, "style": "Product 1", "size": "M", "sets": 60, "perimeter_in": 72,
                           "drill_holes": 0, "panels": 1, "pieces": 4800}]
    assert [s["marker"] for s in r["spreads"]] == [1, 1]


def test_a_mixed_marker_is_one_marker_in_the_list():
    r = run([known("Polo", "S", 100, 2, 6.0), known("Polo", "M", 150, 3, 6.0)], max_plies=32)
    assert len(r["markers"]) == 1
    m = r["markers"][0]
    assert m["copies"] == 2
    assert [(i["style"], i["size"], i["sets"]) for i in m["items"]] == [("Polo", "S", 2), ("Polo", "M", 3)]


def test_splice_rolls_count_the_lay_length_the_fabric_rolls_are_counted_on():
    """Review finding, Dec 19: 20 repeats of a 7.45 yd marker are 149 yd of marker but 150.11 yd of lay with 1 in at
    each end, so the fabric needs 2 rolls of 150 yd: one join, and one marker of sets more. Counted on the marker
    length alone it was 1 roll and no join, while the rolls shown were 2."""
    site, fabrics, lines = worked_example()
    fabrics["Worked"].update(splice_allowance=True, end_allowance_in=1, roll_length_yd=150)
    lines[0].update(quantity=1200, pieces_per_marker=60, marker_length_yd=7.45)
    r = calculate(site, fabrics, lines, CHOICES)
    assert r["markers"][0]["plan"]["splice"] == {"repeats_before": 20, "rolls": 2, "joins": 1}
    assert r["lines"][0]["splice_pieces"] == 60
