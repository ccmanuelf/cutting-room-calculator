"""The math behind every number: each formula, worked from the numbers as they are shown, lands on the number the
calculation produced, at the decimals it is shown with (visual standard rule 16). Cases run through the same service
the page and the exports use."""

from pathlib import Path

import pytest

from app import mathview, service
from app.auth import Who
from app.sample import sample_order
from app.store import Profile, make_sessionmaker, seed_if_empty

ADMIN = Who("solo", "Admin", "solo")
CREATOR = Who("creator", "Creator", "team")
TEE = {"item": "Tee", "color": "Navy", "fabric_type": "Body", "perimeter_in": 60}
CASES = {
    "the published sample": (sample_order()["lines"], {"sample": True}, {}),
    "the worked example": ([dict(TEE, size="M", quantity=4800, pieces_per_marker=60, marker_length_yd=8.0,
                                 perimeter_in=72)], {}, {}),
    "a mixed marker": ([dict(TEE, size="S", quantity=100, pieces_per_marker=2, marker_length_yd=6, marker="M1"),
                        dict(TEE, size="M", quantity=150, pieces_per_marker=3, perimeter_in=64, drill_holes=2,
                             marker="M1")], {}, {}),
    "two markers, two colors": ([dict(TEE, size="S", quantity=300, pieces_per_marker=4, marker_length_yd=5),
                                 dict(TEE, size="M", color="Red", quantity=210, pieces_per_marker=6,
                                      marker_length_yd=7.5, panels=2)], {}, {}),
    "splice allowance": ([dict(TEE, size="M", quantity=4800, pieces_per_marker=60, marker_length_yd=8.0)], {},
                         {"fabric_types": {"Body": {"splice_allowance": True}}}),
    "estimate mode, per piece tickets": ([dict(TEE, item="Pant", size="30", color="Khaki", quantity=500,
                                               yd_per_piece=0.6, perimeter_in=90),
                                          dict(TEE, item="Pant", size="32", color="Khaki", quantity=300,
                                               yd_per_piece=0.65, perimeter_in=94)], {"ticketing": "piece"}, {}),
    "past the horizon": ([dict(TEE, size="M", quantity=20000, pieces_per_marker=10, marker_length_yd=9)],
                         {"horizon_shifts": 2}, {}),
    "no support crew": ([dict(TEE, size="M", quantity=4800, pieces_per_marker=60, marker_length_yd=8.0,
                              perimeter_in=72)], {}, {"site": {"support_crew": 0}}),
    "support crew sets the pace": ([dict(TEE, size="M", quantity=4800, pieces_per_marker=60, marker_length_yd=8.0,
                                         perimeter_in=72, panels=6)], {"ticketing": "piece"},
                                   {"site": {"crew": 4}}),
    "marker making and relaxation": ([dict(TEE, size="M", quantity=900, pieces_per_marker=6, marker_length_yd=7,
                                           new_marker=True)], {},
                                     {"site": {"marker_making_min": 30},
                                      "fabric_types": {"Body": {"relaxation_h": 4}}}),
    # Labor and marker paper each round up (87.98 + 25.23) past the order's cost as shown (113.20): the owner's Mac
    # sweep (Dec 23) saw a large order's cost line miss its total by a hundredth.
    "cost parts round apart": ([dict(TEE, size="M", quantity=3692, pieces_per_marker=39, marker_length_yd=8.409,
                                     perimeter_in=60)], {}, {}),
}


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    session = make_sessionmaker(Path(tmp_path_factory.mktemp("math")) / "math.sqlite")()
    seed_if_empty(session)
    session.commit()
    yield session
    session.close()


def view_for(db, case, person=ADMIN):
    lines, choices, one_run = CASES[case]
    pid = db.query(Profile).first().id
    return service.preview_view(db, person, {"profile_id": pid, "lines": lines, "choices": choices,
                                             "one_run": one_run if person.configurator else {}})


@pytest.mark.parametrize("units", ["us", "metric"])
@pytest.mark.parametrize("case", list(CASES))
def test_every_formula_lands_on_the_calculated_number(db, case, units):
    b = mathview.build(view_for(db, case), "en", units)
    checked = 0
    for step in b.steps:
        for f in step["formulas"]:
            # The chain carries whole numbers and rounds only where it shows one (the thread calculator's test found
            # a chain of shown numbers landing 0.01 off the table), so each formula is the engine's own figure.
            assert f.value == pytest.approx(f.exact, rel=1e-9, abs=1e-9), f"{case}: {f.label} = {f.value}, calculated {f.exact}"
            checked += 1
    assert checked >= 20


@pytest.mark.parametrize("case", list(CASES))
def test_the_answers_are_the_engine_s_own_figures(db, case):
    v = view_for(db, case)
    out = v["output"]
    by_code = {f.code: f.value for s in mathview.build(v, "en", "us").steps for f in s["formulas"]}
    exact = dict(rel=1e-9, abs=1e-9)
    assert by_code["hours"] == pytest.approx(out["capacity"]["cutting_hours"], **exact)
    assert by_code["shifts"] == pytest.approx(out["capacity"]["shifts"], **exact)
    assert by_code["pieces_week"] == pytest.approx(out["capacity"]["pieces_per_week"], **exact)
    assert by_code["cost_piece"] == pytest.approx(out["cost"]["per_piece"], **exact)
    assert by_code["crew_min"] == pytest.approx(out["capacity"]["crew_hours"] * 60, **exact)
    assert by_code["support_min"] == pytest.approx(out["capacity"]["support_hours"] * 60, **exact)
    assert by_code["sup_shifts"] == pytest.approx(out["capacity"]["shifts_support"], **exact)
    if not out["capacity"]["support_crew"]:
        assert by_code["support_min"] == 0 and by_code["sup_shifts"] == 0


def test_the_published_sample_reads_as_the_mock_shows_it(db):
    steps = mathview.steps(view_for(db, "the published sample"), "en", "us")
    lay = next(s for s in steps if s["key"] == "layplan")
    spreads = next(f for f in lay["formulas"] if f["code"] == "spreads_m1")
    assert mathview.as_text(spreads["formula"]) == (
        "Spreads, marker 1 = round up of (((Marker repeats, line 1) ÷ (Maximum plies, Body)))")
    assert mathview.as_text(spreads["values"]) == "= round up of (((173) ÷ (40))) = 5"
    hours = next(s for s in steps if s["key"] == "hours")
    by_code = {f["code"]: f for f in hours["formulas"]}
    assert mathview.as_text(by_code["hours"]["values"]) == "= ((0.507417) × (8)) = 4.06"
    # The step ends on the cutting hours as the answer shows them, to one decimal (second review, Dec 23).
    assert hours["formulas"][-1]["code"] == "hours_shown" and hours["result"] == "4.1 h"
    assert mathview.as_text(hours["formulas"][-1]["values"]) == "= rounded to one decimal of ((4.06)) = 4.1"


def test_a_mixed_marker_takes_the_larger_of_its_lines_repeats(db):
    steps = mathview.steps(view_for(db, "a mixed marker"), "en", "us")
    repeats = next(f for s in steps for f in s["formulas"] if f["code"] == "repeats_m1")
    assert mathview.as_text(repeats["values"]) == "= larger of ((50), (50)) = 50"


def test_the_splice_allowance_shows_its_roll_joins(db):
    steps = mathview.steps(view_for(db, "splice allowance"), "en", "us")
    joins = next(f for s in steps for f in s["formulas"] if f["code"] == "joins_m1")
    assert mathview.as_text(joins["values"]) == "= ((5) − (1)) = 4"


def test_cost_formulas_only_where_the_view_carries_costs(db):
    hidden = mathview.steps(view_for(db, "the worked example", CREATOR), "en", "us")
    text = " ".join(mathview.as_text(f["formula"]) for s in hidden for f in s["formulas"])
    assert "$" not in text and "cost" not in text.lower() and "rate" not in text.lower()
    shown = mathview.steps(view_for(db, "the worked example"), "en", "us")
    assert any(f["code"] == "cost_piece" for s in shown for f in s["formulas"])


def test_metric_adds_the_meters_line(db):
    steps = mathview.steps(view_for(db, "the worked example"), "en", "metric")
    assert any(f["code"] == "fabric_m" for s in steps for f in s["formulas"])


def test_the_spanish_names_are_spanish(db):
    steps = mathview.steps(view_for(db, "the published sample"), "es", "us")
    assert steps[0]["title"] == "Orden"
    assert mathview.as_text(steps[0]["formulas"][0]["formula"]).startswith("Repeticiones del trazo, línea 1 = ")


def test_every_name_has_both_languages():
    for key, (en, es) in mathview.N.items():
        assert en and es, key


@pytest.mark.parametrize("case", list(CASES))
def test_in_metric_every_length_the_page_shows_has_its_meters_line(db, case):
    """Review finding, Dec 19: in metric the page shows lay and marker lengths, fabric and fabric per piece in meters,
    so the math shows each of those in meters too, landing on the page's number."""
    view = view_for(db, case)
    out = view["output"]
    steps = mathview.build(view, "en", "metric").steps
    shown = {f.label: f.value for s in steps for f in s["formulas"]}
    for m in out["markers"]:
        lay = [v for k, v in shown.items() if k.startswith("Lay length, m") and k.endswith(f"marker {m['number']}")]
        assert lay and abs(lay[0] - round(m["lay_length_yd"] * 0.9144, 6)) <= 1e-6, m["number"]
    per_piece = shown["Fabric per piece, m"]
    assert abs(per_piece - round(out["bom"]["fabric_yd_per_piece"] * 0.9144, 4)) <= 1e-4
